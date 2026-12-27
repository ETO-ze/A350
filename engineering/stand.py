"""A350 F / optional welded subframe. Dimensions in mm, origin at J1.
The STEP omits weld metal, finishes, foundations and protection equipment.
The companion checks solve fit and access only, not weld design or anchorage.
"""
import csv,math,json,itertools
from dataclasses import dataclass
from functools import lru_cache
from collections import Counter,defaultdict
import numpy as np
from a350.spec import ROOT
from a350.kinematics import rx,ry,rz,offset
from a350.bench import BOLT,PASS
from a350.transfer_spec import machine
from .geometry import (I,XP,YP,Part,box,rect,path,plate,cut,join,cyl,tube,bbox,move,
                       sub,props,circle,socket,valid,op,BRepAlgoAPI_Common)
from .cabinet_layout import TRANS,mount,xyz,fmt
from .bench import board,DEST as BENCH
from .export import silent,export_step,writecsv
from .projection import read_step
DEST=ROOT/'support'
INK='293340';SHADOW='202831';RED='991a28';GOLD='c69654';STEEL='87919a'
XTOP=(-410,-135,135,410)
YTOP=(-154,48,255,461)
CLAMP=[(x,y)for y in (-295,606)for x in XTOP]+[(x,y)for x in (-570,570)for y in YTOP]
ANCHOR=[(x,y)for x in (-504,504)for y in (-248,-166,476,558)]
# Length along local X. Z- becomes +X for vertical tubes.
RUN={'X':I,'Y':rz(90),'Z':ry(-90)}
ELBOW=[(0,0),(133,0),(140,7),(140,33),(133,40),(52,40),(40,52),(40,133),(33,140),(7,140),(0,133)]
GUS=[(0,10),(10,0),(95,0),(95,8),(8,95),(0,95)]
@dataclass
class Placed:
    name:str
    part:Part
    A:np.ndarray
    kind:str
    axis:str=''
    def __post_init__(self):
        self.shape=move(self.part.solid,self.A)
        self.extent=bbox(self.shape)
    def row(self):return (self.name,self.shape,self.part.color)

def prism(points,t):return path(points[0],points[1:],0,t)
def shs(L):
    p=cut(rect(-20,20,-20,20,6,0,L),rect(-17,17,-17,17,3,-1,L+1))
    return move(p,XP)
@lru_cache(None)
def beam(code,L,vents,holes):
    p=Part(code,'方管 '+str(L),shs(L),'钢',INK,'锯切钻孔','S355J2H / SHS 40×40×3')
    for x in vents:p.drill((x,0),6,face='-Z',start=-20,depth=3,through=True,note='排气孔 单壁')
    for x in holes:p.drill((x,0),16.2,note='压套 双壁')
    return p
def mach(code,desc,shape,c=SHADOW,method='切割',mat='S355J2+N'):
    return Part(code,desc,shape,'钢',c,method,mat)
@lru_cache(None)
def misc():
    foot=mach('F10','地脚板',plate(120,184,12,7))
    foot.drill([(-36,-12),(-36,70)],14,note='锚固方案待核')
    rib=mach('F11','角撑',prism(GUS,5),RED)
    tie=mach('F12','横梁端接板',plate(40,80,5))
    link=mach('F17','下框连接端板',plate(40,100,5))
    elbow=mach('F18','入口补强板',prism(ELBOW,5),RED)
    cap=mach('F13','端封板',plate(40,40,4,6))
    strap=mach('F14','侧向连接板',plate(56,68,5),RED)
    boss=mach('F15','安装板螺纹座',cyl(12,0,12),GOLD,'车铣','S355J2+N 可焊圆钢')
    boss.drill((0,0),tap=6,note='M6×1-6H 通')
    sleeve=mach('F16','台面压套',tube(8,4.5,0,40),STEEL,'车铣','S355J2+N 可焊圆钢')
    w6=mach('FW6','ISO 7093-1 6.4×18×1.6',tube(9,3.2,0,1.6),STEEL,'采购','200 HV')
    w6n=mach('FW6N','ISO 7089 6.4×12×1.6',tube(6,3.2,0,1.6),STEEL,'采购','200 HV')
    w8=mach('FW8','ISO 7093-1 8.4×24×2',tube(12,4.2,0,2),STEEL,'采购','200 HV')
    nut=mach('FN8','ISO 4032 M8×1.25-6H',cut(prism(circle(13/math.sqrt(3),6,30),6.8),cyl(4.025,-1,8)),STEEL,'采购','8 级')
    s6=mach('FS6','ISO 4762 M6×16',join(socket(6,16).solid,cyl(3,-7.6,0)),INK,'采购','8.8 级')
    s8=mach('FS8','ISO 4014 M8×65',join(prism(circle(13/math.sqrt(3),6,30),5.3),cyl(4,-65,0)),INK,'采购','8.8 级')
    return {p.code:p for p in [foot,rib,tie,cap,strap,boss,sleeve,link,elbow,w6,w6n,w8,nut,s6,s8]}
def tabletop():
    p=board();p.code='W30-F';p.desc='机架版工装台面';p.note='6061-T6'
    p.drill(CLAMP,9,note='机架夹紧')
    return machine(p)

def build():
    parts=[];m=misc()
    def bar(name,code,d,a,b,v=(),h=()):
        L=round(math.dist(a,b))
        A=offset(*a)@RUN[d]
        assert np.allclose((A@np.array([L,0,0,1]))[:3],b)
        parts.append(Placed(name,beam(code,L,tuple(v),tuple(h)),A,'SHS',d))
    def add(ref,key,A,kind='plate'):parts.append(Placed(ref,m[key],A,kind))
    for s,x in zip(('L','R'),(-570,570)):
        bar('Top-'+s,'F01','Y',(x,-315,-118),(x,626,-118),(235,677),[y+315 for y in YTOP])
        bar('Low-'+s,'F03','Y',(x,-275,-800),(x,586,-800),(110,751))
        bar('Spine-'+s,'F03','Y',(x/570*272,-275,-118),(x/570*272,586,-118),(110,751))
        for j,y in zip(('F','B'),(-295,606)):
            q=s+j
            bar('Leg-'+q,'F04','Z',(x,y,-888),(x,y,-138),(140,617))
            fd=(ry(180) if s=='L' else I)@(rx(180) if j=='B' else I)
            add('Foot-'+q,'F10',offset(np.sign(x)*540,-236 if j=='F'else 546,-900 if fd[2,2]>0 else -888)@fd)
            # u goes towards centre, v goes down; centred on the beam web.
            if j=='B':
                add('Knee-X-'+q,'F11',offset(np.sign(x)*550,y,-138)@rz(0 if s=='L' else 180)@rx(-90)@offset(z=-2.5))
                add('Seal-'+q,'F13',offset(x,626,-118)@rx(-90))
            else:
                add('Flange-X-'+q,'F18',offset(np.sign(x)*590,-315,-98)@rz(0 if s=='L'else 180)@rx(-90)@offset(z=-5 if s=='L'else 0))
            if s=='R':
                add('Knee-Y-'+q,'F11',offset(x,-275 if j=='F'else 586,-138)@rz(90 if j=='F'else -90)@rx(-90)@offset(z=-2.5))
            else:
                add('Flange-Y-'+q,'F18',offset(-590,-315 if j=='F'else 626,-98)@rz(90 if j=='F'else -90)@rx(-90)@offset(z=0 if j=='F'else -5))
        bar('DC-post-'+s,'F05','Z',(np.sign(x)*524,63,-714),(np.sign(x)*524,63,-186),(83,445))
        add('DC-link-'+s,'F17',offset(545*np.sign(x),63,-767)@rz(180 if s=='L'else 0)@XP)
        add('DC-end-'+s,'F12',offset(545*np.sign(x),63,-146)@rz(180 if s=='L'else 0)@XP)
    for j,y in zip(('F','B'),(-295,606)):
        bar('Top-'+j,'F02','X',(-550,y,-118),(550,y,-118),(109,991),[x+550 for x in XTOP])
        bar('Low-'+j,'F06','X',(-550,y,-800),(550,y,-800),(150,950))
    bar('DC-top','F07','X',(-545,63,-166),(545,63,-166),(135,955))
    bar('DC-low','F07','X',(-545,63,-734),(545,63,-734),(135,955))
    bar('Air-top','F08','Y',(-272,83,-166),(-272,586,-166),(110,393))
    bar('Air-low','F09','Y',(-272,83,-734),(-272,581,-734),(110,388))
    add('Air-link','F17',offset(-272,581,-767)@rx(-90))
    for j,y,y1 in [('F',116,160),('B',561,510)]:
        bar('Air-post-'+j,'F05','Z',(-272,y,-714),(-272,y,-186),(83,445))
        add('Air-tie-'+j,'F14',offset(-252,y1,-142)@XP)
    add('Air-cap','F13',offset(-272,586,-166)@rx(-90))
    parts.append(Placed('W30-F',tabletop(),I,'top'))
    for i,(x,y)in enumerate(CLAMP,1):
        k=f'T{i:02d}'
        add(k+'-sleeve','F16',offset(x,y,-138),'sleeve')
        add(k+'-upper','FW8',offset(x,y,-86),'clamp')
        add(k+'-lower','FW8',offset(x,y,-140),'clamp')
        add(k+'-nut','FN8',offset(x,y,-84),'clamp')
        add(k+'-bolt','FS8',offset(x,y,-140)@rx(180),'clamp')
    for p in TRANS:
        for i,(u,v)in enumerate(mount(p),1):
            k=f'{p}-{i}';A=TRANS[p]@offset(u,-v)
            add(k+'-post','F15',A@offset(z=-18),'boss')
            add(k+'-face','FW6N'if k=='CP01-7'else 'FW6',A,'panel')
            add(k+'-bolt','FS6',A@offset(z=1.6),'panel')
    assert len({e.name for e in parts})==len(parts)
    return parts
