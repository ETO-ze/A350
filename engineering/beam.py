"""Single-pan bench instrument for the existing loose A350 work carriers.

Bench coordinates in mm, z=0 underside of GB1. Right-hand pan at x=120.
With GB2 or GB3 at X+, the loose carrier has the same axes as loadT1.
The axis under test is turned toward the right. Re-seat without a load.
"""
from functools import lru_cache
from dataclasses import dataclass
import numpy as np
from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.gp import gp_Pnt
from a350.spec import ROOT
from a350.beammarks import CORNERS,FIXED
from .geometry import (I,Part,plate,cyl,box,path,rect,cut,join,op,move,offset,rz,pairs,
                       STEEL,GRAPHITE,props,bbox,valid)
from . import pcb_carrier as pb,cassette,cal_block
from .assembly import assembly
from .qc_request import write
from .export import export_step

OUT=ROOT/'mechanical'/'Beam'
WORK=OUT/'STEP'
POSES={'X+':0,'X-':180,'Y+':-90,'Y-':90}
PAN=50.
BASE=-(PAN+16.)
AXIS=120.
LATERAL=48.
SEATS={'GB2':(111.,108.,42.,51.),'GB3':(80.,60.,30.,16.)}
FEET=[(-AXIS,-LATERAL),(-AXIS,LATERAL),(AXIS,0.)]
PINS=pairs(60.,60.)
REFERENCE=pairs(60.,32.)
INSET=.60
DATUM={'GB2':30.,'GB3':17.}
TIP_X=22.
def rim(key):
    # A facing pair at -X sets yaw, then one stop at -Y sets translation.
    # Blend tangentially into the relieved background with R3.5 returns,
    # so the three convex R6 contact zones are accessible from above.
    w,h,*_=SEATS[key]
    x=w/2+INSET;y=h/2+INSET
    r=3.5;R=6.
    width=np.sqrt(2.*(R+r)*INSET-INSET**2)
    half=.5*np.arccos(1.-INSET/(R+r))
    u=width-r*np.sin(half);v=r*(1.-np.cos(half))
    a=width*R/(r+R);b=INSET*r/(r+R)
    t=r*(1.-np.sqrt(.5))
    edges=[]
    def bump(f):
        edges.extend([f(-width,0.),(*f(-u,v),*f(-a,b)),(*f(0.,INSET),*f(a,b)),
                      (*f(u,v),*f(width,0.))])
    bump(lambda along,z:(TIP_X+along,-y+z))
    edges.extend([(x-r,-y),(x-t,-y+t,x,-y+r),(x,y-r),(x-t,y-t,x-r,y),
                  (-x+r,y),(-x+t,y-t,-x,y-r)])
    for k in (1.,-1.):
        bump(lambda along,z:(-x+z,k*DATUM[key]-along))
    edges.extend([(-x,-y+r),(-x+t,-y+t,-x+r,-y)])
    return path((-x+r,-y),edges,5.,9.)
RED='A41B31'
GOLD='BB873C'
def carriage():
    # Keep the central 152 x 152 area and the left pairs intact.
    # The cut-outs are through features outside all label and index lands.
    blank=plate(276.,152.,8.,10.)
    blank=cut(blank,rect(-108.,-81.,-54.,54.,7.,-1.,9.),
                   rect(81.,108.,-54.,54.,7.,-1.,9.))
    p=Part('GB1','三点称量桥板',blank,'6061-T6',RED,'CNC','上表面 Z8。三处支脚从下装。阳极氧化后复测端面和孔径。')
    p.drill((0.,0.),48.10,note='回转中心，实配 GB2 / GB3 下凸台')
    for pt in PINS:
        # A radial slot accepts the single pin without over-constraining the pilot.
        x,y=pt
        angle=np.degrees(np.arctan2(y,x))
        slot=join(box(-1.5,1.5,-3.11,3.11,-1.,9.),
            cyl(3.11,-1.,9.,-1.5),cyl(3.11,-1.,9.,1.5))
        p.raw=cut(p.raw,move(slot,offset(x,y)@rz(angle)))
    p.drill(FEET,tap=5,face='-Z',note='三只 GB4，从底面拧入，检查靠肩')
    return p
def seat(code):
    w,h,a,b=SEATS[code];x=w/2+INSET;y=h/2+INSET
    raw=plate(144.,144.,8.10,6.)
    cavity=rim(code)
    # Front and rear thumb relief, four extra cutter clearances around
    # the wide support lands. Restore only the isolated contact posts.
    slots=[cyl(10.5,5.,9.,0.,k*y) for k in (-1.,1.)]
    if code=='GB2':slots+=[cyl(5.,5.,9.,u,v)for u,v in pairs(a,y)]
    raw=cut(raw,cavity,*slots)
    raw=join(raw,*[cyl(1.5,4.6,6.5,u,v)for u,v in pairs(a,b)])
    raw=join(raw,cyl(23.99,-2.6,.5),cyl(3.,-2.6,.5,60.,-60.))
    return Part(code,'宽托框量座'if code=='GB2'else'小托片量座',raw,'POM-C',GRAPHITE,'CNC',
        '四点余高 1.50，左二下一圆弧定位。定位台与单销一体。')
def foot():
    # Bottom spherical crown R50, apex -10. The flats start above
    # the spherical cap. Threads are represented at clearance diameter.
    ball=BRepPrimAPI_MakeSphere(gp_Pnt(0.,0.,40.),50.).Shape()
    shoe=op(BRepAlgoAPI_Common,cyl(7.,-11.,0.),ball)
    shoe=cut(shoe,box(-8.,8.,6.,8.,-8.,1.),box(-8.,8.,-8.,-6.,-8.,1.))
    return Part('GB4','球面支脚',join(shoe,cyl(2.075,-2.,6.)),'钢','9CA9B3','车铣',
        '外螺纹 M5×0.8 有效旋入 6，模型小径示意。支脚顶肩配齐，三件球冠匹配研磨。')
def pedestal(h=PAN):
    # Pan height h measured under the working dead load. Counterbores
    # place the upper surface of each GB6 6 mm above the reference.
    if not 20.<=h<=90.:raise ValueError('supply measured pan height for this range')
    p=Part('GB5','左侧定高座',cut(plate(58.,148.,h+.8,6.),plate(37.,46.,h+3.,5.,z=-1.)),
          '6061-T6',GOLD,'CNC','高度按实秤承载后配作。H+0.8，凹座深 0.80。不可直接沿用 H50。')
    p.drill([(0.,-LATERAL),(0.,LATERAL)],40.6,start=h+.8,depth=.8,note='平底圆窝，放 GB6')
    return p
@lru_cache(None)
def details():
    objects=[carriage(),*(seat(k)for k in SEATS),foot(),pedestal(),
        Part('GB6','支脚承片',cyl(20.,0.,6.),'钢','A4B1BC','车铣','两片落左座，一片落秤盘中心。两面研平，配组三件。')]
    for p in objects:assert valid(p.solid),p.code
    return {p.code:p for p in objects}
@dataclass
class Obj:
    key:str
    part:Part
    base:np.ndarray
    group:str
    def shape(self):return move(self.part.solid,self.base)
    def mass(self):
        _,c,_,m=self.part.data
        return m*1000,self.base[:3,:3]@c+self.base[:3,3]
def scales():
    # Generic keep-out only, no supplier product model or electronics.
    body=Part('PAN','秤体参考外廓',plate(156.,236.,39.,11.,cy=-32.),'ABS','364754','占位',weight=0.)
    pan=Part('PLATE','秤盘参考外廓',plate(108.,108.,6.,8.),'钢',STEEL,'占位',weight=0.)
    stub=Part('STEM','受力轴参考外廓',cyl(20.,0.,5.),'钢',GRAPHITE,'占位',weight=0.)
    return [Obj(p.code,p,offset(AXIS,0.,BASE+z),'scale')for p,z in ((body,0.),(stub,39.),(pan,44.))]
@lru_cache(None)
def kit(k):
    if k in ('S2','FIO'):return pb.carrier(k)
    if k=='Open':return cassette.carrier(6)
    if k.startswith('C6'):return cassette.carrier(int(k[-1]))
    return cal_block.variant(parent(),k)
@lru_cache(None)
def parent():return assembly()
def mode(kind):return 'GB2'if kind in ('S2','FIO','Open')or kind.startswith('C6')else'GB3'
def carrier(kind,pose='X+'):
    # All of the issued carriers have their bottom 27 below the handle datum.
    Q=rz(POSES[pose])@offset(z=8.+6.5+27.)
    return [Obj('Sample-'+k,item.part,Q@item.T,'carrier')for k,item in kit(kind).items.items()
        if kind!='Open'or item.part.code in ('PB1','C61','P14')]
def bench(kind='C66',pose='X+',loaded=True,markers=True):
    parts=details()
    objs=scales()
    objs.append(Obj('GB5',parts['GB5'],offset(-AXIS,0,BASE),'static'))
    for i,(x,y)in enumerate(FEET,1):
        objs.append(Obj('GB6-'+str(i),parts['GB6'],offset(x,y,-16.),'pan'if i==3 else'static'))
        objs.append(Obj('GB4-'+str(i),parts['GB4'],offset(x,y),'beam'))
    objs.append(Obj('GB1',parts['GB1'],I,'beam'))
    tile=Part('GB7','光学标记含胶',plate(15.,15.,.15,.6),'PETG','F6F6F5','切割','黑方 11.2，外形 15。固定两枚，每量座四枚。')
    if markers:
        for i,(x,y)in enumerate(FIXED,1):
            objs.append(Obj('GB7-F'+str(i),tile,offset(x,y,8.),'beam'))
    if kind is None:return objs
    key=mode(kind)
    T=offset(z=8.)@rz(POSES[pose])
    objs.append(Obj(key,parts[key],T,'seat'))
    if markers:
        for i,(x,y)in enumerate(CORNERS,1):
            objs.append(Obj('GB7-'+str(i),tile,T@offset(x,y,8.1),'seat'))
    if loaded:objs+=carrier(kind,pose)
    return objs
def placed(items):return [(a.key,a.shape(),a.part.color)for a in items]
def support(objs):
    # Reactions in grams equivalent in the three nominal vertices.
    M=np.array([[1.,x,y]for x,y in FEET]).T
    w=np.array([m*np.r_[1.,p[:2]]for m,p in (a.mass()for a in objs)])
    return np.linalg.solve(M,w.sum(0))
def write_files():
    OUT.mkdir(exist_ok=True,parents=True)
    steps=[];bom=[];holes=[]
    for code,p in details().items():
        steps.append(export_step([(code,p.solid,p.color)],WORK/(code+'.step')))
        _,_,bounds,kg=p.data
        bom.append([code,p.desc,3 if code in ('GB4','GB6')else 1,p.material,p.method,
                    *(bounds[1]-bounds[0]).round(3),round(kg*1000,5),p.note])
        for i,h in enumerate(p.holes,1):
            holes.append([code,i,*h.p,*h.normal,h.diameter,h.depth,h.tap,h.note])
    for k,p in [('C66','X+'),('300g','Y+'),('Open','X+'),(None,'X+')]:
        label='Empty'if k is None else'P1'if k=='300g'else'C6'if k=='C66'else k
        objs=bench(k,p)
        steps.append(export_step(placed(objs),WORK/('Beam-'+label+'.step')))
    bom.append(['GB7','光学标记含胶',10,'白色哑面','印刷切割',15.,15.,.15,.042842,'GB1 两枚，GB2 与 GB3 各四枚，按所选座领料。'])
    write(OUT/'Parts.csv','编号 名称 数量 材料 工艺 X Y Z 单重估计_g 说明'.split(),bom)
    write(OUT/'Drill.csv','part index x y z nx ny nz d depth thread note'.split(),holes)
    write(OUT/'Readback.csv','file items solids volume reread status'.split(),steps)
    print('steps',len(steps),steps[-4:],flush=True)
if __name__=='__main__':write_files()
