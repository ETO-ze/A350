"""Consolidated view over individual, already exported make-part packets."""
from pathlib import Path
import csv,re,math,hashlib
from dataclasses import dataclass
from collections import defaultdict
import numpy as np
from a350.spec import ROOT
from a350.bench import PASS
from .projection import parts,model
from .export import OUT,writecsv
BOOK=OUT/'Drawings'
def read(path):
    with open(path,encoding='utf-8-sig')as f:return list(csv.reader(f))[1:]
@dataclass
class Bore:
    id:int
    position:np.ndarray
    normal:np.ndarray
    d:float
    depth:float
    tap:str
    kind:str
    cb:float
    cd:float
    note:str
    @classmethod
    def parse(cls,r):
        return cls(int(r[1]),np.array(r[2:5],float),np.array(r[5:8],float),float(r[8]),float(r[9]),
                   r[10],r[11],float(r[12]or 0),float(r[13]or 0),r[14])
    @property
    def face(self):
        i=np.argmax(abs(self.normal))
        if abs(abs(self.normal[i])-1.)>.000001:raise ValueError(self.normal)
        return ('+'if self.normal[i]>0 else'-')+'XYZ'[i]
    @property
    def thread(self):
        if not self.tap:return None
        if self.kind=='通':return self.depth
        m=re.search(r'有效[牙]?\s*([.\d]+)',self.note)
        if m:return float(m.group(1))
        raise ValueError(self)
    @property
    def dia(self):return float(self.tap[1:])if self.tap else self.d
    @property
    def view(self):
        return {'X':'R','Y':'F','Z':'T'}[self.face[-1]]
@dataclass
class Item:
    code:str
    desc:str
    count:int
    process:str
    metal:str
    mass:float
    note:str
    file:Path
    bores:list
    data:dict
    @property
    def limits(self):return np.asarray(self.data['limits'])
    @property
    def size(self):return np.ptp(self.limits,axis=0)
    @property
    def group(self):
        return ('选配工装'if self.code in ('P14','P15','P16')else'台架接口'if 'Bench'in self.file.parts
               else'控制盒'if self.code.startswith('E')else'底板与导轨'if self.code.startswith('R')
               else'工位与视觉'if self.code.startswith(('W','V'))else'工具与物料'if self.code[0]in 'MTPD'
               else'线夹与外覆件'if self.code.startswith('K')else'基座'if self.code.startswith('B')else'机械臂')
    @property
    def key(self):
        return hashlib.sha256(self.file.read_bytes()).hexdigest()
    @property
    def rel(self):return self.file.relative_to(ROOT).as_posix()
def bench(f,m):
    if f.stem=='W30':
        specs=read(f.with_suffix('.csv'))
        holes=[Bore(j+1,np.array([float(x),float(y),-86.]),np.array([0.,0.,1.]),
                float(d),12.,'','通',0.,0.,loc)for j,(loc,x,y,d)in enumerate(specs)]
        return Item(f.stem,'承重台接口样板',1,'模板','6061-T6',m['vol']*.00270,
          '参考板厚 12，四角 R16。图示为 J1 世界坐标，+Z 顶面。台架结构、桌下避让与承载按现场另核。',f,holes,m)
    k=f.stem[2:];x,y,d,h,l=PASS['D1'if k=='D'else k]
    return Item(f.stem,'开口桌面护套 '+k,2 if k=='D'else 1,'FDM','TPU',m['vol']*.00120,
      f'95A，台孔 Ø{d:g}。内孔 Ø{h:g}，身部 Ø{d-.35:g}，唇 Ø{l:g} 厚 2。侧缝 0.6。试装检查回弹和防脱。',f,[],m)
def catalog(only=()):
    seen={}
    for f in parts():
        if only and f.stem not in only:continue
        m=model(f)
        if 'Bench'in f.parts:p=bench(f,m)
        else:
            folder=f.parent.parent
            row,=[r for r in read(folder/'Parts.csv')if r[0]==f.stem]
            holes=[Bore.parse(r)for r in read(folder/'Drilling.csv')if r[0]==f.stem]
            p=Item(row[0],row[1],int(row[2]),row[3],row[4],float(row[8]),row[11],f,holes,m)
            if max(abs(p.size-np.array(row[5:8],float)))>.00011:raise ValueError((f,p.size,row))
        if p.code in seen:raise ValueError(p.code)
        assert [q.id for q in p.bores]==list(range(1,len(p.bores)+1))
        for h in p.bores:
            assert h.face and h.kind in('通','盲')and h.d>0 and 0<=(h.thread or 0)<=h.depth+1.e-5
        seen[p.code]=p
    if only:assert not set(only)-seen.keys()
    return seen
if __name__=='__main__':
    d=catalog()
    print(len(d),'unique',sum(p.count for p in d.values()),'total',sum(len(p.bores)for p in d.values()),'holes')
