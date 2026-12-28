"""J45 removable locating rest. W01E view from +Z. No active motion planned.

Use the existing deck tapped holes before the nests. Profiles are drawn in
local YZ at the centre of each fork. mm, W01 top at z=0.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import csv
import hashlib
import math

import numpy as np

from a350.kinematics import frames, offset, rz
from a350.spec import ROOT
from .geometry import (XP, Part, Assembly, path, box, plate, cut, join, move, bbox,
                       rect, reduced, cyl, I)

D=ROOT/'assembly/Drive/Jig45'
CACHE=ROOT/'build/Jig45'
ST=D.parent/'Stages'
ARM=ROOT/'mechanical'
POSE=(0.,45.,-60.,0.,-55.,0.)
FR=frames(POSE)
GROUPS=('H3','H4','R5','R6','R7','F4')
START=('H3','H4','R6','F4')
MOUNTS=(13,14,15,18,19,20)
LIFT=40.
BASE=(-120.,75.,LIFT)
SIZE=(240.,275.,14.)
END=(93.34,239.,318.,325.)
LENS=(150.,170.,150.,150.)
CORE=('A21','A31','A42','A52')
LATERAL=(30.,43.,-30.,33.1)
RIM=(-24.,-30.,-29.,-27.)
HALF=6.5
GAP=8.
FOOT=10.
DECK=LIFT+SIZE[2]
ROOT_Z=DECK+GAP+FOOT
WEB=7.
FORK=7.15
RECESS=3.35
STRIP=11.9
CUTS=((-79.,79.,134.,162.,9.),(-79.,-32.,260.,286.,9.),(32.,79.,260.,286.,9.))
RED, DARK, GOLD, BONE, BRUSH, STEEL='941E36','28323B','CD9D4A','E7DEC7','9DA6AC','A7B5BD'


def read(p):
    with Path(p).open(encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f,strict=True))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def place(f,p):
    return FR[f][:3,:3]@p+FR[f][:3,3]


def board_holes():
    origin=read(ARM/'Reach/Holes.csv')
    ans=[]
    for n in MOUNTS:
        a=origin[n-1]
        assert int(a['index'])==n and float(a['tap_M'])==4 and float(a['depth_mm'])==16 and a['entry']=='+Z'
        ans.append((float(a['X_mm']),float(a['Y_mm'])))
    return ans


def outside(f):
    return -1 if f==4 else 1


@dataclass(frozen=True)
class Stand:
    axis:int
    arm:str
    x:float
    y:float
    z:float
    land:float
    depth:float
    angle:float
    stage:str

    @property
    def leg(self):
        return LENS[self.axis-2]

    @property
    def id(self):
        return 'N'+str(self.axis)

    @property
    def hand(self):
        return outside(self.axis)

    @property
    def seat(self):
        return ROOT_Z+self.leg-18.

    @property
    def height(self):
        return self.z-self.seat

    @property
    def dy(self):
        return 6. if self.axis==5 else 0.

    @property
    def local(self):
        return offset(self.x,self.y-self.dy)

    @property
    def ct(self):
        return np.array([self.x,self.y,self.z])

    @property
    def normal(self):
        return FR[self.axis][:3,2]

    def surface(self,x=0.,u=0.,n=0.):
        return self.ct+FR[self.axis][:3,:3]@np.array([x,u,n])

    @property
    def pad(self):
        return 'J45-'+str(20+self.axis)

    @property
    def column(self):
        return 'J45-'+str({150.:11,170.:12}[self.leg])


def points():
    result=[]
    for i,name in enumerate(CORE):
        f=i+2
        F=FR[f]
        y=END[i]
        n=RIM[i]
        t=(y-F[1,3]-F[1,2]*n)/F[1,1]
        x=LATERAL[i]
        p=place(f,[x,t,n])
        assert abs(p[0]-x)<1e-9 and abs(p[1]-y)<1e-9
        a=math.degrees(math.atan2(F[2,1],F[1,1]))
        b=Stand(f,name,x,y,float(p[2]),t,n,round(a,6),START[i])
        assert 48<b.height<69 and abs(b.surface()[2]-p[2])<1e-6
        result.append(b)
    return result


SET=points()


def xz(profile,x0,x1):
    return move(path(profile[0],profile[1:],x0,x1),XP)


def contour(s,rise=0.,bottom=0.,u=HALF):
    """YZ outline of the shaped nose. Width along the face is 13 mm."""
    h=s.height
    a=math.radians(s.angle)
    def tip(t,n=rise):
        return (s.dy+t*math.cos(a)-n*math.sin(a), h+t*math.sin(a)+n*math.cos(a))
    # Complete the far edge of the cheek. A direct bevel to the fork flank
    # clips the +U corner of the nominal 13 × 3.4 mm yaw patch.
    corner=[tip(u,-1.4)] if rise>0 else []
    return [(-STRIP,bottom),(STRIP,bottom),(STRIP,h-26),*corner,tip(u),tip(-u),(-STRIP,h-26)]


def cap(s):
    h=s.height
    if s.axis!=2:
        raw=xz(contour(s),-WEB/2,WEB/2)
    else:
        # Outer cheek on the +X face of A21. A small relieved strip clears
        # the sharp stock edge. It locates yaw in one direction only.
        a=xz(contour(s),-3.5,2.)
        b=xz(contour(s,-1.4),2.,3.5)
        c=xz(contour(s,-1.4,21.),3.5,4.)
        e=xz(contour(s,3.4,21.),4.,7.5)
        raw=join(a,b,c,e)
    p=Part(s.pad,s.arm+' 斜面托块',raw,'POM-C',BONE,
           note='以槽底为高程零点。上斜面和两侧边去毛刺，定位面不贴胶。')
    p.drill([(i,9.)for i in (-6.,6.)],3.6,face='+X',start=3.5,depth=7.,through=True)
    return p


def leg(s):
    length=s.leg
    raw=cut(box(-11,11,-12,12,0,length),box(-FORK/2,FORK/2,-13,13,length-18,length+1))
    p=Part(s.column,'叉口立柱 '+str(int(length)),raw,'6061-T6',RED,
           note='叉槽沿 Y 贯通，两侧开口。深 18，宽 7.15。底部有效螺纹 13。')
    p.drill([(0.,i)for i in (-6.,6.)],tap=5,face='-Z',depth=16.)
    through=[(i,length-9) for i in (-6.,6.)]
    p.drill(through,3.4,face='+X',start=11.,depth=11-FORK/2,through=True,cb=6.5,cd=RECESS)
    p.drill(through,tap=3,face='-X',start=-11.,depth=11-FORK/2,through=True)
    return p


def feet():
    f=Part('J45-02','通用柱脚',plate(58.,32.,FOOT,3.),'6061-T6',DARK,
           note='中央两孔从底面沉孔。螺钉头不得突出底面。')
    f.drill([(0.,i)for i in (-6.,6.)],5.5,face='-Z',cb=9.5,cd=5.5)
    f.drill([(i,0.)for i in (-21.,21.)],5.6)
    # 14 mm tab projects on the extraction side. The two screws are
    # completely removed before withdrawal, so there is no open slot.
    shim=Part('J45-03','带拉片的落差垫',rect(-29.,43.,-16.,16.,3.,0.,GAP),'6061-T6',GOLD,
              note='长端朝外。工作厚度 8。两颗 M5×30 均卸下才能完整抽出。')
    shim.drill([(i,0.)for i in (-21.,21.)],6.)
    return f,shim


def base():
    # Drawing zero for this part is the SW of its own blank, not the J1 origin.
    u,v,_=BASE
    w,h,t=SIZE
    raw=rect(0.,w,0.,h,10.,0.,t)
    for a,b,c,d,r in CUTS:
        raw=cut(raw,rect(a-u,b-u,c-v,d-v,r,-.5,t+.5))
    p=Part('J45-01','临时安装板',raw,'6061-T6',DARK,
           note='沉孔朝上。W01E 孔号 13、14、15、18、19、20。拆净后才装入料座。')
    p.drill([(x-u,y-v) for x,y in board_holes()],4.6,cb=8.5,cd=4.5)
    p.drill([(s.x-u+i,s.y-s.dy-v) for s in SET for i in (-21.,21.)],tap=5)
    return p


@lru_cache(None)
def model():
    a=Assembly()
    a.stage='H1'
    tray=a.put(base(),0,offset(*BASE))
    riser=Part('J45-04','隔套',cyl(12.,0.,LIFT),'6061-T6',BRUSH,'车铣',note='六根配车等长，避开 W22。')
    riser.drill((0.,0.),4.6)
    for n,(x,y) in zip(MOUNTS,board_holes()):
        a.put(riser,0,offset(x,y),f'SP{n}')
    a.bolts(tray,range(6),4,60,'W01E',grip=LIFT+SIZE[2]-4.5,limit=16.,note='按原孔号装入隔套')
    foot,shim=feet()
    for s in SET:
        a.stage=s.stage
        u=s.local
        side=I if s.hand>0 else rz(180)
        body=a.put(leg(s),0,u@side@offset(z=ROOT_Z),s.id+'-Leg')
        a.put(cap(s),0,u@offset(z=s.seat),s.id+'-Tip')
        a.put(shim,0,u@side@offset(z=DECK),s.id+'-Shim')
        bottom=a.put(foot,0,u@offset(z=DECK+GAP),s.id+'-Foot')
        a.bolts(bottom,[0,1],5,16,body.name,limit=13.,note='柱脚底面沉孔，装入立柱')
        a.bolts(body,[2,3],3,16,body.name,grip=11+FORK/2-RECESS,limit=11-FORK/2,note='穿近耳和托块，旋入远耳')
        a.bolts(bottom,[2,3],5,30,tray.name,grip=FOOT+GAP,limit=SIZE[2],note='仅在落差垫完全就位后装')
    assert len(a.items)==53 and len(a.screws)==30
    return a


@lru_cache(None)
def work():
    from .arm import build
    from .station import shroud,plate_station
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    reader=STEPControl_Reader()
    assert reader.ReadFile(str(ARM/'Reach/W01E.step'))==IFSelect_RetDone
    assert reader.TransferRoots()
    w=reduced(reader.OneShape())
    a=build()
    shroud(a)
    plate_station(a)
    a.put(Part('W01E','原台面',w,'6061-T6','444B53'),0)
    return a


def steps(end):
    u=[r['工序']for r in read(ST/'Operations.csv')]
    return u[:u.index(end)+1]


def parts(stage='F4'):
    table=read(ST/'Stages.csv')
    seq=steps(stage)
    out={'W01E':'W1'}
    for r in table:
        if r['工序'] not in seq or not r['STEP'].startswith('01/'):
            continue
        key=r['STEP'][3:].split('_')[0]
        if key=='W01':
            continue
        assert key not in out,key
        out[key]=r['工序']
    return out


def job(stage='F4'):
    a=work()
    return [a.items[key] for key in parts(stage)]


def located(i):
    return FR[int(i.group)]@i.T


def pieces(rows):
    return [(i.name,move(i.part.solid,located(i)),i.part.color) for i in rows]


if __name__=='__main__':
    for s in SET:
        print(s.id,round(s.land,4),s.z,round(s.height,4))
    print('rest',len(model().items),len(pieces(model().items.values())))
    a=work()
    print('host',set(parts())-a.items.keys(),len(parts()))
    print(len(pieces(job())))
