"""V03E. V02E with stock V01, V04, V05, V06, V07, V08, camera and ring."""
from dataclasses import replace
import numpy as np
from .geometry import plate,Part,pairs,offset,GRAPHITE,Assembly
from .cassette import station,bolt_check,internal,state,overlap,D,s
from .optics import BOSS
from .light_kit import attach,pole
from .light_rest import prepare
from a350 import fan,flex,dress
from a350.vision import write
SHIFT=-22.5
RISE=12.
NEW_EYE=(SHIFT,230.,750.+RISE)
WIDTH=74.
CX=-16.5
def beam():
    p=Part('V03E','左偏 22.5 相机悬梁',plate(WIDTH,40.,136.5,3.,cx=CX),
        '6061-T6',GRAPHITE,'CNC','原点在立柱安装面中心，光轴偏左 22.5，灯与相机同移。')
    p.drill(pairs(11,11),tap=5,face='-Z',depth=20,note='有效牙 17')
    p.drill(pairs(24,11,SHIFT),tap=4,face='+Z',depth=15,note='有效牙 13')
    p.drill([(u+SHIFT,160.-y)for u,y in BOSS],tap=4,face='-Y',depth=13.,note='V06 隔柱，有效 11')
    return prepare(p)
def mast():
    from .optics import LEVELS,CAP
    p=Part('V02E','加高立柱',plate(40.,40.,788.+RISE,2.),'6061-T6',GRAPHITE,'CNC',
        '40 实心方料。保持下端螺孔和两夹孔位，顶部四孔上移 12。')
    p.drill(pairs(12,12),tap=6,face='-Z',depth=22,note='有效牙 18')
    p.drill(pairs(11,11,0,768.+RISE),5.5,face='+Y')
    p.drill([(u,z-12.)for z in LEVELS for u,_ in CAP],tap=4,face='+Y',depth=14.,note='V07 尾线夹，有效 11')
    return pole(p)
def moved(k):
    return k in ('CAM','OPT','LDR','V04','V05')or k.startswith(('V04.','V05.','V06-'))
def place(A):
    old=A.parts.pop('V03')
    p=beam()
    A.parts[p.code]=p
    A.items['V03'].part=p
    A.parts.pop('V02')
    n=mast()
    A.parts[n.code]=n
    A.items['V02'].part=n
    for k,i in A.items.items():
        if moved(k):i.T=offset(SHIFT,0.,RISE)@i.T
        if k=='V03'or k.startswith('V02.'):i.T=offset(z=RISE)@i.T
    attach(A)
    assert abs(A.items['CAM'].T[0,3]-SHIFT)<.0001
    return old
def redraw(routes,n=10):
    d=dict(routes)
    for k,nodes,radius in [
        ('V1',dress.camera_nodes(SHIFT,RISE),42.),
        ('V2',dress.lamp_nodes(SHIFT,RISE),dress.LAMP_BEND)]:
        v,r=dress.round_path(nodes,radius,n)
        d[k]=replace(routes[k],p=v,bend=r)
        assert np.linalg.norm(v[-1]-routes[k].p[-1])<1e-7
    return d
def altered(A):
    return [k for k in A.items if k in ('V02','V03')or k.startswith('V02.')or moved(k)]
def unit(A,only=False):
    B=Assembly()
    B.items={k:v for k,v in A.items.items()if (k in altered(A)if only else v.stage=='13')}
    B.parts={v.part.code:v.part for v in B.items.values()}
    B.screws=[v for v in A.screws if v['id']in B.items]
    return B
def paths():
    from a350.job import Job
    f=Job().frames[0]
    return fan.overlay(flex.paths(f.q,state()))
def check():
    A=station();f=state()
    old=place(A);B=unit(A)
    print('changed',len(altered(A)),len(B.items),'dm g',round((beam().data[3]-old.data[3])*1000,3),flush=True)
    print('bolts',len(bolt_check(A,f)),'holes',internal(B),'static',overlap(B,f,min_volume=.0001),flush=True)
    r=paths();q=redraw(r)
    for k in ('V1','V2'):
        print(k,r[k].length,q[k].length,r[k].bend,q[k].bend)
if __name__=='__main__':check()
