"""Wire protocol v1 for S2 / J7. Transport functions never open a port."""
from dataclasses import dataclass,asdict
from enum import IntEnum
from struct import pack,unpack_from
from binascii import crc_hqx
from pathlib import Path
import csv

class Mode(IntEnum):
    BENCH=0;IDLE=1;PHOTO=2;CONFIGURE=3;EXECUTE=4;HOLD=5;TRIPPED=6
class Op(IntEnum):
    PHOTO=0x11;RUN=0x12;PING=0x13;STOP=0x14;VERIFY=0x15;DARK=0x16

ERRORS=("OK","STOP","POWER","FIO","AIR","PERMIT","LINK","COMMAND","CAMERA",
        "RANGE","CAN","REPLY","DRIVE","FEEDBACK","TRACK","HEAT","RATE","INPUT",
        "STAND","TIMEOUT","MATH","STALE","UART","TIMING","CLOCK","CONFIG","POSITION","TORQUE")
INPUTS="lock_air unlocked id1 id2 closed vacuum open locked".split()
DI="seat1 seat2 air permit".split()
DO="unlock open vacuum lamp".split()
FLAGS="echo power ready active local_stop".split()
def decode(names,value):
    return [n for i,n in enumerate(names)if value&(1<<i)]
def seal(b):
    return b+pack("<H",crc_hqx(b,65535))
def request(op,cookie,seq,tag,recipe=0,offsets=(0,)*10):
    return seal(pack("<2sBBIHHI10hH",b"\xa5\x35",1,op,cookie,seq,recipe,tag,*offsets,0))
def stage_book():
    src=Path(__file__).resolve().parents[1]/"firmware"/"Recipe.csv"
    with src.open(encoding="utf-8-sig")as f:
        return {(int(row["recipe"]),int(row["stage"])):row for row in csv.DictReader(f)}
@dataclass(slots=True,frozen=True)
class Report:
    mode:Mode
    cookie:int
    sequence:int
    error:int
    axis:int
    tag:int
    tick:int
    stage:int
    recipe:int
    fio:int
    di:int
    outputs:int
    flags:int
    ack:int
    origin:int
    subtick:int
    rejected:int
    measured:tuple
    target:tuple
    nm:tuple
    setup:int
    hot:int
    @property
    def fault(self):return ERRORS[self.error]if self.error<len(ERRORS)else f"unknown-{self.error}"
    @property
    def ready(self):return bool(self.flags&4)
    @property
    def active(self):return bool(self.flags&8)
    def fields(self):
        return {**asdict(self),"mode":self.mode.name,"fault":self.fault,
            "status":decode(FLAGS,self.flags),"sensors":decode(INPUTS,self.fio),
            "external":decode(DI,self.di),"requests":decode(DO,self.outputs),
            "measured_frame":"robot" if self.active else "passive_motor"}
def report(b):
    if len(b)!=72 or b[:3]!=b"\xa6\x35\x01" or seal(b[:-2])!=b:raise ValueError("report header/CRC")
    d=unpack_from("<IHBBII8BHH",b,4)
    scale=100 if b[25]&8 else 10
    def six(offset,k=100):return tuple(v/k for v in unpack_from("<6h",b,offset))
    return Report(Mode(b[3]),*d,six(32,scale),six(44),six(56),b[68],b[69])

class Receiver:
    def __init__(self):
        self.data=bytearray();self.bad=0
    def feed(self,part):
        self.data.extend(part)
        while len(self.data)>=72:
            i=self.data.find(b"\xa65\x01")
            if i<0:
                del self.data[:-2]
                return
            if i:del self.data[:i]
            if len(self.data)<72:return
            try:r=report(self.data[:72])
            except ValueError:
                self.bad+=1;del self.data[:1]
            else:
                del self.data[:72];yield r
