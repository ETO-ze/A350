"""Regression harness for host builds. Hardware is never opened."""
from .plant import *
from firmware import build
from a350.transport import Receiver,seal,ERRORS
from a350.recipe import Recipe,NAMES
from a350 import spec
import json,random
import numpy as np

def compare(lib):
    lib.point.argtypes=[C.c_uint,C.c_uint,C.c_float,C.POINTER(C.c_int16),C.POINTER(C.c_float)]
    lib.point.restype=C.c_int
    cases=[Recipe(k)for k in NAMES]+[Recipe(3,(102,-235,439,-75,410,-280,119,-50,125,348))]
    stats=[]
    for item in cases:
        j=item.job()
        coords=(C.c_int16*10)(*item.values)
        out=(C.c_float*6)()
        qs=[];pts=[]
        for stage,move in enumerate(j.stages[2:]):
            row=BOOK[item.index,stage]
            a,b=move["start"],move["end"]
            ticks=int(row["ticks10ms"])
            assert row["action"]==move["action"].split("_T")[0]
            assert int(row["outputs"])==move["outputs"]
            for ix in range(1,ticks+1):
                assert lib.point(item.index,stage,ix/ticks,coords,out)
                qs.append(list(out))
                # A fixed tick table on the MCU may stretch a corrected path
                # differently than the desktop planner. Compare equal phase.
                f=a+ix/ticks*(b-a)
                l=math.floor(f)
                if l==b:pts.append(j.frames[b].q)
                else:pts.append(np.array(j.frames[l].q)*(1-f+l)+np.array(j.frames[l+1].q)*(f-l))
        delta=abs(np.asarray(qs)-pts)
        worst=float(delta.max())
        assert worst<(.0001 if not any(item.values)else .002),worst
        stats.append(dict(recipe=item.index,offsets=item.values,samples=len(qs),max_abs_deg=round(worst,7)))
    return stats

def verify():
    dest,tag=build.host()
    l=C.CDLL(str(dest))
    rng=random.Random(350)
    new=lambda:Plant(l,tag)
    examples=[];trips={}
    for k in [1,2,3,3]:
        v=(0,)*10 if len(examples)<3 else (80,-45,715,310,390,-288,-237,199,240,320)
        job=Recipe(k,v)
        p=new();p.go(k,v);result=p.reach()
        assert len([n for m,n in BOOK if m==k])==result["stages"]
        for _ in range(35):p.advance()
        assert p.r.mode==Mode.HOLD and p.r.outputs==0
        assert all(m.on for m in p.m)
        p.send(Op.VERIFY)
        for _ in range(20):p.advance()
        assert p.r.mode==Mode.HOLD and p.r.outputs==8
        p.send(Op.DARK);p.advance()
        assert not p.r.outputs
        p.send(Op.VERIFY)
        for _ in range(401):p.advance()
        assert p.r.mode==Mode.HOLD and not p.r.outputs
        p.send(Op.STOP)
        for _ in range(6):p.advance(refresh=False)
        assert p.r.fault=="STOP"and not any(m.on for m in p.m)and p.stops==36
        examples.append(dict(recipe=k,offsets=v,**result))
    print("nominal and corrected cycles",examples,flush=True)
    def expect(p,name,fault,axis=None):
        r=p.info()
        assert r.mode==Mode.TRIPPED and r.fault==fault and not r.outputs,(name,r)
        if axis is not None:assert r.axis==axis,(name,r)
        for _ in range(6):p.advance(refresh=False)
        assert not any(m.on for m in p.m)
        p.send(Op.PHOTO)
        assert p.r.mode==Mode.TRIPPED and p.r.fault==fault
        trips[name]=dict(fault=r.fault,axis=r.axis,tick=r.tick,
                        previous=Mode(r.origin).name,stage=r.stage)
    # All bad first frames must keep the machine inert, with no drive commands.
    for key in ("not_ready","stale_tag","bad_crc","seq","run_first","no_cookie"):
        p=new()
        if key!="not_ready":
            for _ in range(51):p.advance()
        x=request(Op.RUN if key=="run_first"else Op.PHOTO,0 if key=="no_cookie"else p.cookie,
                  int(key=="seq"),tag+int(key=="stale_tag"))
        l.cmd(x[:-1]+bytes([x[-1]^int(key=="bad_crc")]))
        p.advance()
        assert p.r.mode==Mode.IDLE and not p.r.outputs and not p.acks
    for name,kwargs,fault in [
        ("IO echo break",dict(flags=2),"FIO"),("DC fault",dict(flags=1),"POWER"),
        ("local stop",dict(flags=7),"STOP"),("pressure switch",dict(d=11),"AIR"),
        ("outside guard",dict(d=7),"PERMIT"),("seat 2 cable",dict(d=13),"STAND"),
        ("empty master has code",dict(f=5),"INPUT")]:
        p=new();p.go();p.advance(**kwargs);expect(p,name,fault)
    for a in range(6):
        p=new();p.go()
        p.advance(change=lambda i,b,f:(b,None if i==a else f))
        p.advance()
        expect(p,f"missing J{a+1}","FEEDBACK",a+1)
    for name,fault in [("wrong_bus","CAN"),("bad_mode","DRIVE"),("hot","HEAT"),
                     ("encoder","DRIVE"),("overload","TORQUE"),("speed","RATE"),
                     ("position","TRACK"),("fault_frame","DRIVE"),("unasked","REPLY")]:
        def inject(i,b,f):
            if i==4:
                if name=="wrong_bus":return 1-b,f
                if name=="bad_mode":f.id^=1<<23
                if name=="hot":f.data[6:8]=struct.pack(">H",750)
                if name=="encoder":f.id|=1<<19
                if name=="overload":f.data[4:6]=b"\xff\x00"
                if name=="speed":f.data[2:4]=b"\x60\x20"
                if name=="position":f.data[:2]=b"\x97\xea"
                if name=="fault_frame":f.id=(21<<24)|(f.id&65535)
                if name=="unasked":f.id=(17<<24)|(f.id&65535)
            return b,f
        p=new();p.go();p.advance(change=inject)
        expect(p,name,fault,0 if name=="wrong_bus"else 5)
    for recipe,values,how in [(0,[0]*10,"mask"),(1,[0]*3+[2]+[0]*6,"unused"),
            (1,[480,0,320]+[0]*7,"corner"),(3,[-32768]+[0]*9,"signed_min"),
            (2,[0]*5+[801]+[0]*4,"yaw"),(3,[0]*8+[250,315],"drop")]:
        try:Recipe(recipe,tuple(values))
        except ValueError:pass
        else:raise AssertionError(how)
        p=new();p.ready();p.send(Op.RUN,recipe,values);expect(p,how,"RANGE")
    for name in ["watchdog","sequence","session","crc","explicit_stop","start_twice","duplicate"]:
        p=new();p.go()
        if name=="watchdog":
            for _ in range(20):p.advance(refresh=False)
        elif name=="sequence":p.seq+=1;p.send(Op.PING)
        elif name=="session":p.cookie+=1;p.send(Op.PING)
        elif name=="crc":
            msg=request(Op.PING,p.cookie,p.seq,tag)
            l.cmd(msg[:15]+bytes([msg[15]^4])+msg[16:])
        elif name=="explicit_stop":p.send(Op.STOP)
        elif name=="start_twice":p.send(Op.RUN,3)
        else:l.cmd(p.send(Op.PING))
        expect(p,name,{"watchdog":"LINK","crc":"COMMAND","explicit_stop":"STOP",
                       "start_twice":"COMMAND"}.get(name,"STALE"))
    for action,recipe,f,d,how,fault,delay in [
        ("unlock_empty",1,1,None,"unlock stuck","TIMEOUT",210),
        ("uncouple",1,None,14,"missing stand on return","STAND",2),
        ("insert",2,3,None,"lock air still high","INPUT",2),
        ("confirm_id",1,137,None,"wrong tool","INPUT",2),
        ("confirm_id",1,157,None,"both tools","INPUT",2),
        ("seat",2,1,None,"no lock ball","TIMEOUT",220),
        ("seat",2,9,None,"id precedes lock ball","INPUT",220),
        ("capture",1,149,None,"gripper closed early","INPUT",2),
        ("proof_lift",1,None,15,"seat stuck","TIMEOUT",450),
        ("touch",2,169,None,"vacuum too early","INPUT",2),
        ("vac_on",2,137,None,"vacuum timeout","TIMEOUT",230),
        ("test_lift",2,137,None,"cup leak","INPUT",2),
        ("place",1,21,None,"lock lost","INPUT",2),
        ("release",1,213,None,"jaw contradiction","INPUT",2),
        ("vent",2,169,None,"vacuum stuck","TIMEOUT",210)]:
        p=new();p.go(recipe);p.reach(action)
        # First tick still verifies the preceding state before switching a valve.
        if BOOK[recipe,p.r.stage]['path']=='wait' and delay>50:p.advance(lag=6)
        for _ in range(delay):
            p.advance(f=f,d=d)
            if p.r.mode==Mode.TRIPPED:break
        expect(p,how,fault)
    p=new();p.ready()
    for _ in range(2010):p.advance()
    expect(p,"photo expired","CAMERA")
    p=new();p.m[2].pos+=.03
    for _ in range(45):p.advance()
    p.send(Op.PHOTO);p.advance();expect(p,"not in support","POSITION",3)
    for reg,how,fault in [(0x701c,"bad voltage","POWER"),(0x700b,"bad limit","CONFIG"),
                         (0x7019,"nan position","POSITION")]:
        def bad(a,b,f):
            if a==1 and f.id>>24==17 and bytes(f.data[:2])==struct.pack("<H",reg):
                f.data[4:]=real(float("nan"))
            return b,f
        p=new();p.ready();p.send(Op.RUN,1)
        for _ in range(20):
            p.advance(change=bad)
            if p.r.mode==Mode.TRIPPED:break
        expect(p,how,fault,2)
    # Measured records for all three paths and a nonzero registration.
    coords=compare(l)
    # Recover after arbitrary chunks, extra noise and a bad packet.
    r=Receiver();msg=bytes(p.buf.raw);badmsg=msg[:8]+b"!"+msg[9:]
    data=b"xyz"+badmsg+msg*10
    got=[]
    while data:
        n=rng.randint(1,51);got.extend(r.feed(data[:n]));data=data[n:]
    assert r.bad==1 and len(got)==10
    return {"scope":"virtual G4 control core and simulated six-motor plant only",
            "cycles":examples,"kinematics":coords,"startup_inhibit_cases":6,
            "fault_count":len(trips),"faults":trips,"serial_recovery_reports":len(got)}

if __name__=="__main__":
    d=verify()
    (spec.ROOT/"verification"/"Controller.json").write_text(json.dumps(d,indent=2)+"\n",encoding="utf8",newline="\n")
    print("latched cases",len(d["faults"]),"maximum angle difference",
          max(x["max_abs_deg"]for x in d["kinematics"]))
