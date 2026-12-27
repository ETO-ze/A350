"""Independent 10 ms discrete plant. Never opens serial or CAN hardware."""
import ctypes as C,math,struct
from pathlib import Path
from a350.transport import request,Op,Mode,report,stage_book
from a350.kinematics import ik_vertical
from a350.spec import PARK
from firmware.build import virtual

BOOK=stage_book()
AX=virtual()["axes"]
ZERO=[z["zero_rad"]for z in AX]
SIGN=[z["sign"]for z in AX]
SPEED=(33,20,50,33,33,50)
TORQUE=(14,60,36,14,14,5.5)
HOME=tuple(ik_vertical(PARK))
def real(x):return struct.pack("<f",x)
def encode(x,limit):
    return min(65535,max(0,int((x/limit+1)*32767.5+.5)))
class Frame(C.Structure):
    _fields_=[("id",C.c_uint32),("data",C.c_uint8*8)]
    @classmethod
    def new(cls,i,b):
        assert len(b)==8
        return cls(i,(C.c_uint8*8)(*b))

class Motor:
    def __init__(self,a):
        self.a=a
        self.pos=ZERO[a]+SIGN[a]*math.radians(HOME[a])
        self.on=False;self.reg={0x701c:real(48)}
        self.torque=0.;self.heat=285;self.fault=0
        self.gets=[];self.writes=[];self.velocity=0.
    def answer(self,f):
        i=self.a;a=i+1
        assert f.id&0xffffff==0xfd00+a
        op=f.id>>24; b=bytes(f.data);reg,pad=struct.unpack("<2H",b[:4])
        assert op in (17,18,3,4) and pad==0
        dest=(a<<8)+0xfd
        if op==17:
            assert b[4:]==bytes(4)
            self.gets.append(reg)
            dat=real(self.pos)if reg==0x7019 else self.reg[reg]
            return Frame.new((17<<24)+dest,b[:4]+dat)
        self.velocity=0
        if op==4:
            assert b==bytes(8)
            self.on=False
        if op==3:
            assert b==bytes(8) and self.reg[0x7005]==b"\x05\x00\x00\x00"
            assert self.reg[0x7028]==struct.pack("<I",2000)
            assert abs(struct.unpack("<f",self.reg[0x7016])[0]-self.pos)<.0013
            assert all(r in self.gets for r in [0x7005,0x700b,0x7017,0x7018,0x701c])
            self.on=True
        if op==18:
            assert reg in [0x7005,0x700b,0x7016,0x7017,0x7018,0x7028]
            self.reg[reg]=b[4:];self.writes.append(reg)
            if reg==0x7016 and self.on:
                x=struct.unpack("<f",b[4:])[0]
                assert math.isfinite(x)and abs(x)<12
                # Small velocity error and one-sample lag under a first-order model.
                self.velocity=100*(x-self.pos)*.91
                self.pos+=self.velocity*.01
        info=(2<<24)+dest+(int(self.on)<<23)+(self.fault<<16)
        data=struct.pack(">4H",encode(self.pos,12.57),encode(self.velocity,SPEED[i]),
            encode(self.torque,TORQUE[i]),self.heat)
        return Frame.new(info,data)

def inputs(r,lag=0,old=None):
    if r.mode!=Mode.EXECUTE:return 1,15
    row=BOOK[r.recipe,r.stage]
    wrist=int(row["on_wrist"]); s=int(row["station"])
    cmd=row["action"];bits=int(row["outputs"])
    if cmd=="seat":wrist=s
    if bits&1:f=2
    elif wrist==1:f=133+(64 if bits&2 else 16)
    elif wrist==2:f=137+(32 if bits&4 else 0)
    else:f=1
    d=15
    if wrist and cmd not in ("seat","confirm_id","check_stand","uncouple"):
        d-=s
        if cmd=="proof_lift"and r.subtick<105:d=15
        if cmd=="lower_stand"and r.subtick>int(row["ticks10ms"])*2-65:d=15
    if lag and r.subtick<lag and row["path"]=="wait"and old is not None:f=old
    return f,d

class Plant:
    def __init__(self,lib,tag):
        self.lib=lib;self.tag=tag;self.cookie=0x481974ad;self.seq=0
        self.m=[Motor(a)for a in range(6)]
        self.lib.start()
        self.buf=C.create_string_buffer(72)
        self.tx=Frame()
        self.acks=0;self.stops=0;self.enables=0
        self.last=1
        self.r=self.info();self.action=""
    def info(self):
        self.lib.info(self.buf)
        return report(self.buf.raw)
    def send(self,op,recipe=0,v=(0,)*10):
        payload=request(op,self.cookie,self.seq,self.tag,recipe,v)
        self.lib.cmd(payload)
        self.seq=(self.seq+1)&65535;self.r=self.info()
        return payload
    def advance(self,*,f=None,d=None,flags=3,change=None,refresh=True,lag=0):
        r=self.r
        if refresh and r.mode in (Mode.CONFIGURE,Mode.EXECUTE,Mode.HOLD,Mode.PHOTO)and r.tick%5==4:
            self.send(Op.PING)
        fi,di=inputs(r,lag,self.last)
        fi=f if f is not None else fi
        self.last=fi
        self.lib.step(fi,d if d is not None else di,flags)
        for a,m in enumerate(self.m):
            self.lib.read_request(a,C.byref(self.tx))
            if not self.tx.id:continue
            ty=self.tx.id>>24
            if ty==4:self.stops+=1
            if ty==3:self.enables+=1
            rx=m.answer(self.tx)
            bus=a//3
            if change is not None:bus,rx=change(a,bus,rx)
            if rx is not None:
                self.acks+=1
                self.lib.reply(bus,C.byref(rx))
        self.r=self.info()
        return self.r
    def ready(self):
        for _ in range(45):self.advance()
        assert self.r.mode==Mode.IDLE and self.r.ready
        self.send(Op.PHOTO)
        for _ in range(45):self.advance()
        assert self.r.mode==Mode.PHOTO and self.r.ready and self.r.outputs==8,self.r
    def go(self,recipe=3,v=(0,)*10):
        self.ready()
        self.send(Op.RUN,recipe,v)
        for _ in range(18):self.advance()
        assert self.r.mode==Mode.EXECUTE and self.enables==6,self.r
    def reach(self,action=None,lag=6):
        stages={};bits=0
        for _ in range(25100):
            r=self.r
            if r.mode!=Mode.EXECUTE:
                assert r.mode==Mode.HOLD and action is None,(r,self.action)
                break
            row=BOOK[r.recipe,r.stage]
            self.action=row["action"]
            if self.action==action:return
            stages[r.stage]=self.action;bits|=r.outputs
            if r.outputs&1:
                assert r.di==15 and self.action in ("insert","uncouple","withdraw","unlock_empty","reset_lock","seat"),r
            self.advance(lag=lag)
        else:raise RuntimeError("timeout")
        assert not self.r.outputs and self.r.fault=="OK" and self.r.ack==63
        assert max(abs(x-y)for x,y in zip(self.r.measured,HOME))<.05
        assert bits==(1|2*(r.recipe&1)|2*(r.recipe&2)),(bits,r.recipe)
        return dict(stages=len(stages),exchanges=self.acks,ticks=self.r.tick,
                    end=self.r.mode.name,outputs_used=bits)
