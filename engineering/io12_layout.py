"""A350 IO12 test stand. Right-handed world X right, +Y away from operator, +Z up.
S2 and FIO1 are vertical, their populated faces look along -Y. All PCB coordinates
are local component-view SW XYZ, PCB bottom z=0 and top z=1.6.
"""
import math
import numpy as np
import json
from functools import lru_cache
from dataclasses import dataclass
from .geometry import (offset,rx,ry,rz,move,bake,box,cyl,rect,cut,tube,join,valid,props,bbox,path,
                       circle,XP,YP,I,reduced)
from .flip_cam import ROOT,HOLES,read,sha,by,data
from .flip_build import units,hole
from OCP.gp import gp_Pnt,gp_Vec
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism

OUT=ROOT/'hardware'/'IO12'
DOC=OUT/'Documents'
STAND=OUT/'Bench'
CACHE=ROOT/'build'/'io12'/'stand'
RED,GOLD,INK,STEEL,BLACK,WHITE='9B142A','D6A958','222B35','B4B9BE','17191E','EEE6D6'
RUBBER='323238'
BACK=161.60   # back of 4 mm upright
PC=4.
FRONT=BACK-PC-12-1.6
FLOOR=4.
FACE=FLOOR+30+1.6
SHELF=61.
MINX=-128.
MAXX=122.
MINY=-30.
MAXY=196.
HEIGHT=166.
BRACES=(-111.,6.)
BRACE_LENGTH=86.
GUIDES=(25.,76.)
COLS=(16.50,38.50,60.50,82.50)
RAIL_X=(11.,88.)
FEET=((-115.,-17.),(109.,-17.),(-115.,183.),(109.,183.))
DATUM={b:offset(x,FRONT+1.6,SHELF)@YP for b,x in [('S2',-117.),('FIO',0.)]}
DATUM['IO12']=offset(0.,0.,FACE-1.6)
assert abs(FRONT-144)<1e-6 and FACE==35.6
@dataclass(frozen=True)
class Piece:
    name:str
    s:object
    color:str
    stage:str
    code:str
    frame:object=None
    def bounds(self):return bbox(self.s)

def piece(name,color,stage,code,s,frame=None):
    return Piece(name,s if frame is None else move(s,frame),color,stage,code,frame)

def point(m,v):
    return np.round((m@np.array((*v,1.),float))[:3],6)

def boardref(q):return q.split('.',1)

@lru_cache
def actual():
    bodies={};pins={}
    for label in ('S2','FIO'):
        d=data(label)
        for r,b in d.bodies.items():
            bodies[label+'.'+r]=(b.x,b.y,b.w,b.h,b.low,b.high)
        for r,p in d.pads.items():
            pins[label+'.'+r]=(p.net,p.x,p.y)
    for row in read(OUT/'Assembly/Placement.csv'):
        x,y,w,h,z=[float(row[p])for p in ('BodyX_mm','BodyY_mm','W_mm','H_mm','Z_mm')]
        bodies['IO12.'+row['Ref']]=(x,y,w,h,1.6,round(1.6+z,4))
    for r in read(DOC/'Pads.csv'):
        pins['IO12.'+r['Pad']]=(r['Net'],float(r['X_from_left_mm']),round(99-float(r['Y_from_top_mm']),6))
    assert len(bodies)==631
    return bodies,pins

def pcb_io():
    positions={q:3.2 for q in HOLES}
    for record in read(DOC/'Pads.csv'):
        d=float(record['PTH_mm'])
        if d:
            k=(float(record['X_from_left_mm']),round(99-float(record['Y_from_top_mm']),6))
            assert k not in positions
            positions[k]=d
    assert len(positions)==114
    p=BRepBuilderAPI_MakePolygon()
    for x,y in [(0,0),(99,0),(99,99),(0,99)]:p.Add(gp_Pnt(x,y,0.))
    p.Close()
    face=BRepBuilderAPI_MakeFace(p.Wire(),True)
    for (x,y),d in positions.items():face.Add(hole(x,y,d))
    s=BRepPrimAPI_MakePrism(face.Face(),gp_Vec(0,0,1.6)).Shape()
    expected=1.6*(99**2-sum(math.pi*d*d/4 for d in positions.values()))
    assert valid(s) and abs(props(s)[0]-expected)<.0001
    return s

def io_units():
    yield 'IO12-PCB',pcb_io(),RED
    for name,(x,y,w,h,a,b)in actual()[0].items():
        if not name.startswith('IO12.'):continue
        ref=name.split('.')[1];code=ref[0]
        tint={'S':INK,'R':BLACK,'C':'C29450','D':BLACK,'U':BLACK,'J':WHITE}[code]
        if ref=='J16':tint='308967'
        if ref in {f'D{i}'for i in (1,2,3,4,5,6,7,8,26)}:tint='FFC144'
        if ref in {f'D{i}'for i in (17,18,19,20)}:tint='50C77F'
        if code=='S':
            # KSA0 envelope only. No hard stop or printed key extension.
            yield name.replace('.','-'),rect(x-w/2,x+w/2,y-h/2,y+h/2,.5,a,a+2.6),tint
            yield 'IO12-Key'+ref[1:],cyl(1.5,a+2.6,b,x,y),'379464'
        else:
            yield name.replace('.','-'),box(x-w/2,x+w/2,y-h/2,y+h/2,a,b),tint

def electronics():
    for label,stage in (('S2','04'),('FIO','05'),('IO12','07')):
        group=io_units()if label=='IO12'else units(label)
        for name,shape,color in group:
            if name in ('S2-J1','FIO-J16'):color='308967'
            if label=='FIO'and name.startswith('FIO-D'):
                n=int(name[5:])
                if 9<=n<=16 or n==35:color='50C77F'
                if 29<=n<=32:color='FFC144'
            yield piece(name,color,stage,label,shape,DATUM[label])

# Connector entries are mated-envelope allowances, mm from PCB surface.
# Nominal family envelopes XH 9.8, PH 8.0 and SH 6.25. Reserve axial strain relief.
FAMILY={'XH':(11.5,'XHP-{}','SXH-001T-P0.6',24,1.14),
        'PH':(10.,'PHR-{}','SPH-002T-P0.5S',24,1.14),
        'SH':(8.,'SHR-{:02d}V-S','SSH-003T-P0.2-H',28,.75)}
FAMILIES={
    **{f'{b}.J{j}':'XH3'for b in ('IO12','FIO')for j in range(1,9)},
    **{f'{b}.J{j}':'PH3'for b in ('IO12','FIO')for j in (10,11)},
    **{f'{b}.J{j}':'PH2'for b in ('IO12','FIO')for j in (12,13,14,15)},
    'IO12.J9':'XH6','FIO.J9':'PH6','S2.J9':'SH6','S2.J7':'SH3','S2.J25':'PH3','S2.J26':'PH3'}
def contact(ref):
    tag=FAMILIES[ref]
    n=int(tag[-1])
    h,housing,pin,awg,diam=FAMILY[tag[:2]]
    if ref=='FIO.J9':pin,awg,diam='SPH-004T-P0.5S',28,.75
    return housing.format(n),pin,awg,diam,n,h

def outlet(ref,branch=0):
    b,j=boardref(ref);pos=actual()[0][ref]
    x,y,w,h,lo,hi=pos
    if ref in FAMILIES:
        if branch:
            assert ref=='IO12.J9' and branch in (1,2)
            y+=(-3.75 if branch==1 else 3.75)
        return point(DATUM[b],(x,y,1.6+contact(ref)[-1]))
    if ref=='S2.J1':return point(DATUM[b],(x-w/2,y,6.0))
    if ref=='FIO.J16':return point(DATUM[b],(x,y-h/2,6.1))
    if ref=='IO12.J16':return point(DATUM[b],(x+w/2,y,6.1))
    raise ValueError(ref)
def plug(ref,stage):
    b,j=boardref(ref)
    x,y,w,h,lo,hi=actual()[0][ref]
    top=contact(ref)[-1]+1.6
    assert top>hi
    return piece('PLUG-'+b+'-'+j,WHITE,stage,contact(ref)[0],
        rect(x-w/2,x+w/2,y-h/2,y+h/2,.34,hi,top),DATUM[b])

if __name__=='__main__':
    for r in ['S2.J1','S2.J7','S2.J9','S2.J25','FIO.J9','FIO.J10','FIO.J12','FIO.J16','IO12.J9','IO12.J16']:
        print(r,outlet(r))
    print('solids',len(list(electronics())))
