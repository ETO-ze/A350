"""One supervised cycle, or passive serial diagnostics. No implicit hardware operations."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json,sys,time,secrets
from pathlib import Path
from .camera import open_camera
from .vision import inspect
from .teaching import replay,check_live,audit_captures,fresh_burst
from .recipe import Recipe
from .loom import check_job
from .transport import Mode,Op,Receiver,request,stage_book

@contextmanager
def port(name):
    import serial
    # J7 has no hardware flow-control, power or auto-reset lines.
    with serial.Serial(name,115200,timeout=.018,write_timeout=.030,
                       parity="N",stopbits=1,bytesize=8,rtscts=False,dsrdtr=False)as p:
        p.reset_input_buffer()
        yield p
def watch(name,n=10):
    if n<=0:raise ValueError("positive report count")
    with port(name)as p:
        rx=Receiver();done=0;stop=time.monotonic()+n*.10+1
        while done<n:
            if time.monotonic()>stop:raise TimeoutError("S2 status timeout")
            for r in rx.feed(p.read(min(288,max(1,p.in_waiting)))):
                yield r.fields()
                done+=1
                if done==n:break

class Session:
    """One command per received report. A separate camera worker never writes UART."""
    def __init__(self,tag,*,cookie=None):
        if not 0<tag<2**32:raise ValueError("unit tag")
        self.tag=tag;self.cookie=cookie or (secrets.randbits(32)or 1)
        self.seq=0;self.action="idle";self.plan=None;self.last_tick=None;self.arm_time=None
        self.light_at=None;self.end_status=None
    def message(self,op,recipe=None):
        index=recipe.index if recipe else 0
        x=request(op,self.cookie,self.seq,self.tag,index,recipe.values if recipe else (0,)*10)
        self.seq=(self.seq+1)&65535
        return x
    def stop(self):return self.message(Op.STOP)
    def advance(self,r,analysis=None,*,released=False):
        if r.mode==Mode.TRIPPED:raise RuntimeError(f"S2 latched {r.fault} axis={r.axis}")
        if not r.active or r.tag!=self.tag:raise ValueError("wrong device profile or firmware")
        if self.last_tick is not None and not 0<((r.tick-self.last_tick)&0xffffffff)<=13:
            raise RuntimeError("stale controller report")
        self.last_tick=r.tick
        if self.action=="idle":
            if r.mode!=Mode.IDLE:raise RuntimeError("fresh, inactive controller required")
            if not r.ready:return None
            self.action="prepare";self.arm_time=r.tick
            return self.message(Op.PHOTO)
        if r.mode==Mode.IDLE and self.action=="prepare":
            if ((r.tick-self.arm_time)&0xffffffff)>12:raise RuntimeError("prepare rejected")
            return None
        if r.cookie!=self.cookie:raise RuntimeError("wrong command session")
        if ((self.seq-r.sequence)&65535)not in (1,2):raise RuntimeError("command acknowledgement late")
        if r.mode==Mode.PHOTO:
            if self.action=="prepare"and r.ready:self.action="capture"
            if self.action=="capture"and analysis is not None:
                if analysis.get("status")!="ready":raise ValueError("no confirmed work")
                d=analysis["recipe"];self.plan=Recipe(d["index"],tuple(d["values"]))
                self.action="started"
                return self.message(Op.RUN,self.plan)
            if self.action not in ("prepare","capture","started"):raise RuntimeError("unexpected photo")
        elif r.mode in (Mode.CONFIGURE,Mode.EXECUTE):
            if self.action not in ("started","busy")or r.recipe!=self.plan.index:
                raise RuntimeError("wrong active program")
            self.action="busy"
        elif r.mode==Mode.HOLD:
            if not self.plan or r.recipe!=self.plan.index:raise RuntimeError("wrong final program")
            if self.action=="busy":
                self.action="light";self.light_at=r.tick
                return self.message(Op.VERIFY)
            if self.action=="light":
                if ((r.tick-self.light_at)&0xffffffff)>70 and r.outputs!=8:
                    self.action="supported";self.end_status={"status":"failed","reason":"light not acknowledged"}
                    return self.message(Op.DARK)
                if r.outputs==8 and ((r.tick-self.light_at)&0xffffffff)>=35:self.action="verify"
            if self.action=="verify" and analysis is not None:
                self.action="supported"
                self.end_status=analysis
                return self.message(Op.DARK)
            if self.action=="supported" and released and not r.outputs:
                self.action="stopping";return self.stop()
            if self.action not in ("light","verify","supported","stopping"):
                raise RuntimeError("unexpected hold")
        else:raise RuntimeError("unexpected state")
        return self.message(Op.PING)

def supported():
    """Typed operator statement after external support has been applied."""
    if sys.platform=="win32":
        import msvcrt
        if not msvcrt.kbhit():return False
        key=msvcrt.getwch()
        if key=="\x03":raise KeyboardInterrupt()
        if key in ("\x00","\xe0"):
            msvcrt.getwch();return False
        return key=="S"
    import select
    return bool(select.select([sys.stdin],[],[],0)[0])and sys.stdin.readline().strip()=="S"

def plan_cycle(cal,taught,images,scale):
    """One planning path for both the bench plant and the host worker."""
    report,cycle=replay(cal,taught,images,scale)
    if cycle is not None:
        report['dress']=check_job(cycle)
        if report['dress']['rejected']:report['status']='hold'
    return report

def operate(p,cam,cal,taught,profile,logfile,notify=print):
    checks=check_live(cal,taught,cam.meta())
    if profile.get("profile")!="unit"or not 2<=profile.get("scale",0)<=8:
        raise ValueError("use the .json record of the deployed unit image")
    session=Session(int(profile["recipe_tag"],16))
    names=stage_book()
    seen=audit_captures(cal,taught)
    def prepare():
        return plan_cycle(cal,taught,fresh_burst(cam,cal,seen),profile["scale"])
    def verify():
        return inspect(cal,fresh_burst(cam,cal,seen),checks,after=session.plan.index)
    def send(frame):
        if frame is not None and p.write(frame)!=len(frame):raise IOError("short serial write")
    rx=Receiver();last=time.monotonic();stage=None;analysis=None;prompt=False
    job=None;start=last
    path=Path(logfile);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("x",encoding="utf-8",buffering=1)as log,ThreadPoolExecutor(1)as worker:
        def logrow(data):
            log.write(json.dumps(data,ensure_ascii=False,allow_nan=False)+"\n")
        def status(s):
            notify(s,flush=True)
        try:
            while True:
                block=p.read(min(512,max(1,p.in_waiting)))
                if time.monotonic()-last>(1.5 if not session.seq and session.action=="idle"else .145):
                    raise TimeoutError("no fresh S2 status")
                for r in rx.feed(block):
                    if rx.bad:raise RuntimeError("serial CRC failure")
                    last=time.monotonic();logrow(r.fields())
                    if session.action=="stopping":
                        if r.mode==Mode.TRIPPED and r.fault=="STOP":
                            return session.end_status
                        if r.mode!=Mode.HOLD:raise RuntimeError("unexpected state after STOP")
                        continue
                    if session.action=="idle" and last-start>30:raise TimeoutError("insufficient ready conditions")
                    if (r.mode,r.stage)!=stage:
                        stage=(r.mode,r.stage)
                        status(f"{r.tick*.01:7.2f}  {r.mode.name}  {names.get((r.recipe,r.stage),{}).get('action','')}")
                    analysis=None
                    if job and job.done():
                        try:analysis=job.result()
                        except Exception as e:
                            if session.action!="verify":raise
                            analysis={"status":"failed","reason":str(e)}
                        job=None
                        logrow({"analysis":analysis})
                    cmd=session.advance(r,analysis,released=prompt and supported())
                    send(cmd)
                    if session.action=="capture" and job is None:job=worker.submit(prepare)
                    if session.action=="verify" and job is None:job=worker.submit(verify)
                    if session.action=="supported"and not prompt:
                        prompt=True
                        status("复查结果 "+str(session.end_status))
                        if sys.platform=="win32":
                            import msvcrt
                            while msvcrt.kbhit():msvcrt.getwch()
                        else:
                            import termios
                            termios.tcflush(sys.stdin.fileno(),termios.TCIFLUSH)
                        status("当前保持观察位。仅在独立防坠承托已到位并确认可以卸力后，输入大写 S 停止。")
        finally:
            if session.action not in ("idle","stopping"):
                try:send(session.stop())
                except Exception:pass  # External hardware must cover actual loss of communication.
def run(name,cal,taught,profile,path):
    if not sys.stdin.isatty():raise ValueError("supervised terminal required")
    check_live(cal,taught,cal.get('camera',{}))
    with open_camera(cal["serial"])as cam,port(name)as link:
        return operate(link,cam,cal,taught,profile,path)
