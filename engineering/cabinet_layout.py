"""Nominal installation coordinates in front view.

U right, V down, N outward, all in mm from the upper-left exposed face.
N is positive towards the installer. Local STEP X=U, Y=-V, Z=N.
"""
from pathlib import Path
from dataclasses import dataclass,replace
import math,csv
import numpy as np
from a350.spec import ROOT
from a350.kinematics import rx,rz,offset
DEST=ROOT/'wiring'/'Cabinet'
TRANS={'CP01':offset(-540,25,-150)@rx(90),'CP02':offset(-310,580,-150)@rz(-90)@rx(90)}
PANEL={'CP01':(1080.,600.,6.),'CP02':(480.,600.,6.)}
PATCH=(540.,300.,23.)
DRILL_V=[(x,y)for x in (-136.,136.)for y in (-94.,94.)]
def xyz(panel,u,v,n):
    return (TRANS[panel]@np.array([u,-v,n,1.]))[:3]
def xy(panel,p):
    q=(np.linalg.inv(TRANS[panel])@np.r_[p,1])[:3];q[1]*=-1;return q
def read(file):
    with (ROOT/file).open(encoding='utf-8-sig')as f:return list(csv.reader(f))[1:]
def fmt(x):
    return f'{x:.3f}'.rstrip('0').rstrip('.')
def write(name,heads,rows):
    target=DEST/name;target.parent.mkdir(exist_ok=True,parents=True)
    with target.open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([heads.split(),*rows])
# E uses rail center. U and V for custom parts are defined in mechanical drawings.
# Rail stock NS35/7.5 unperforated. Holes are from the left end.
RAILS={
    'CR1':(79.,321.,127.,[12.,121.,230.]),
    'CR2':(79.,321.,277.,[12.,121.,230.]),
    'CR3':(216.,312.,483.,[12.,84.]),
    'CR4':(759.,1031.,127.,[12.,136.,260.]),
    'CR5':(759.,1031.,277.,[12.,136.,260.]),
    'CR6':(768.,875.,483.,[12.,95.])}
# Slotted CD 25x60 and 40x60. Length measured to saw-cut including lid. 25 mm pitch.
# Key: axis, center u,v, cut length, usage.
DUCTS={
 'C81':('U',400,49,650,'传感器与 CAN'),
 'C82':('U',896,49,250,'工具与状态'),
 'C83':('U',200,199,225,'48 V 分配支路'),
 'C84':('U',896,199,250,'继电器与控制'),
 'C85':('U',200,357,225,'48 V 配电'),
 'C86':('U',896,357,250,'24 V 配电'),
 'C87':('U',540,549,350,'X11 至 X31 柜侧'),
 'C88':('V',44,207,325,'48 V 六对动力'),
 'C89':('V',345,299,450,'信号与参考'),
 'C90':('V',735,299,450,'阀与控制')}
LACE=[(113.,171.),(214.,171.),(306.,171.)]
def duct_width(k):return 25 if k in ('C83','C84','C85','C86')else 40
def dpts(length):
    d=length-25
    m=int(math.ceil(d/175.))
    return [12.5+round(d/25.*j/m)*25 for j in range(m+1)]
# Stock modules. DIN positions use a small free span at each run end. Snap on
# the stops only after confirming the assembled bank width against real stock.
@dataclass(frozen=True)
class Item:
    product:str
    title:str
    w:float
    h:float
    n:float                       # from panel face, includes rail
    kind:str
    color:str
T={
 'PT6':Item('Phoenix Contact PTFIX 6X2,5-NS35 BK 3273014','六点分线块',28.6,58.1,32.4,'block','3D4B52'),
 'PT13+':Item('Phoenix Contact PTFIX 6/12X2,5-NS35 RD 3273092','正端分配',28.6,58.1,32.4,'block','A62032'),
 'PT13-':Item('Phoenix Contact PTFIX 6/12X2,5-NS35 BK 3273102','回线分配',28.6,58.1,32.4,'block','334049'),
 'REF':Item('Phoenix Contact PT 1,5/S 3208100','直通端子',3.5,45.,32.,'ref','A6B0B5'),
 'END':Item('Phoenix Contact D-PT 1,5/S 3208142','端盖',2.2,45.,32.,'end','758388'),
 'STOP':Item('Phoenix Contact CLIPFIX 35-5 3022276','端挡',5.2,48.6,37.1,'stop','393D40'),
 'PLC':Item('Phoenix Contact PLC-RSC-24DC/21 2966171','24 V 中间继电器',6.2,80.,104.,'relay','738088'),
 'PS48':Item('PULS CP20.481','关节供电 48 V',48.,124.,134.5,'power','95ADBC'),
 'PS24':Item('PULS CP5.241','控制供电 24 V',32.,124.,109.5,'power','95ADBC'),
 'DC12':Item('Mean Well DDR-15G-12','触发用 12 V',17.5,90.,66.,'power','697C88'),
 'CF':Item('Eaton Bussmann CHM1DCU','10×38 直流熔断座',17.5,90.,88.,'fuse','C4CDD0')}
# nested runs separate adjacent banks for access and electrical partition.
BANKS=[
 ('CR1',150.,[('BD1','PT6'),('BD2','PT6'),('BD','PT13+'),('B0','PT13-')]),
 ('CR1',266.,[('X51.'+str(i).zfill(2),'REF')for i in range(1,17)]+[('REF1','REF'),('REF2','REF'),('RF-E','END')]),
 ('CR2',200.,[('FM0','CF'),('VM+','PT13+'),('VM0','PT13-')]+[('FM'+str(i),'CF')for i in range(1,7)]),
 ('CR3',264.,[('PS48','PS48')]),
 ('CR4',842.,[(n,'PT6')for n in ['BU+','BU-','B8','BT']]),
 ('CR4',977.,[(n,'PLC')for n in ['KY1','KY2','K8','KX','K4']]),
 ('CR5',837.,[('BP','PT13+')]+[('FU'+str(i),'CF')for i in range(1,6)]),
 ('CR5',976.,[('DC12','DC12')]),
 ('CR6',821.5,[('PS24','PS24')])]
FUSES={'FM0':12,'FM1':3,'FM2':5,'FM3':5,'FM4':3,'FM5':3,'FM6':2,'FU1':1,'FU2':.5,'FU3':1,'FU4':.5,'FU5':.5}
def din():
    out={}
    for i,(r,mid,stock)in enumerate(BANKS,1):
        if len(stock)==1 and stock[0][1]in('PS48','PS24','DC12'):parts=stock
        else:parts=[(f'CS{i}L','STOP')]+stock+[(f'CS{i}R','STOP')]
        lo,hi,v,_=RAILS[r]
        x=mid-.5*sum(T[a].w for _,a in parts)
        for name,part in parts:
            assert name not in out
            w=T[part].w
            assert x>=lo and x+w<=hi,(r,x,w)
            out[name]=(r,part,round(x+w/2,3),v)
            x+=w
    return out
DIN=din()
# 'PLC' is the common mechanical envelope (6.2 x 80, plus DIN and clearance).
# Order the two different contact types by circuit, not by the STEP envelope.
SIGNAL={'K8','KX','K4'}
def ordered(n,k):
    if k!='PLC':return T[k]
    if n in SIGNAL:
        return replace(T[k],product='Phoenix Contact PLC-RSC-24DC/21AU 2966265',title='24 V 镀金信号触点')
    assert n in ('KY1','KY2')
    return replace(T[k],title='24 V 功率触点')
def write_din():
    data=[]
    for n,(r,k,x,v)in DIN.items():
        p=ordered(n,k)
        data.append([n,r,k,p.product,p.title,x,v,p.w,p.h,p.n,FUSES.get(n,'')])
    write('DIN.csv','器件 导轨 代号 料号 标称用途 中线U_mm 轨中V_mm 宽_mm 预留高_mm 预留深_mm 熔芯候选_A',data)
# DSR coordinates refer to its envelope center. Slot layout is asymmetric.
DSR=(122.,482.)
RD=(41.,468.)
def dsrx():
    return [(DSR[0]-51.5+u,DSR[1]+v)for u in (12.,88.8)for v in (-87.,87.)]
# RH005 left lower, right upper. Two through mounting ears.
def rdx():return [(RD[0]+s*11.28/2,RD[1]-s*12.45/2)for s in (-1,1)]
# Reserved interface volumes for external protection. No generic relay substitutes.
PROVIDERS={
 'KQ / KOK':('CP01',959.,477.,128.,159.,145.,'供应商低压许可端口或竖向线道'),
 'PROT':('CP01',315.,551.,0.,0.,0.,'带预充与受监测断能，柜外安装'),
 'PG':('CP02',60.,74.,0.,0.,0.,'经现场设计的气源保护，独立安装')}
# 8.5 mm panel clearance holes. Common 20 mm frame margin, no rating implied.
def mount(p):
    w,h,t=PANEL[p]
    return [(u,v)for v in (16.,h-16.)for u in (16.,w*.5,w-16.)]+[(u,300.)for u in (16.,w-16.)]

# Pneumatic side. Reference points chosen for easy caliper checks.
# Valves are viewed from the mounting-hole side, pilot coil to the left.
# Origin = left edge of the 30.6 mm coil extension and bottom of body.
VALVES={'V1':(68.,222.,141.2),'V2':(68.,364.,110.7),'V3':(68.,506.,110.7)}
# Pressure switches: centerline of the threaded end and bottom face.
PRESS={'PS0':(233.,109.),'PS1':(300.,115.),'PS2':(380.,115.),
       'PS6A':(215.,395.),'PS6B':(215.,543.)}
# P inlet is at top. U=center axis and V=supply face. Exhaust downward.
EJECT={'EJ3':(268.,295.),'EJ4':(268.,482.)}
# Filters. Left end of the tube socket and centerline. Flow toward the ejector.
FILTER={'FL3':(333.,330.),'FL4':(333.,517.)}
# All four G1/8 ports face front, PS0 at right end. Bottom row sealed.
MAN=(67.,49.)
# QSTs are in-line, not mounting points for pipes.
TEES={'TL':(300.,192.,4.),'TU':(380.,192.,4.),'TE':(241.,574.,6.),
      'TV3':(420.,330.,4.),'TV4':(420.,517.,4.)}
# Rotation from the +U, -U, +V basic orientation in the STEP XY plane.
TEE_N={'TL':15.,'TU':15.,'TE':91.75,'TV3':20.,'TV4':20.}
TEE_R={'TL':90.,'TU':90.,'TE':180.,'TV3':0.,'TV4':0.}
def tee_end(d):return 17.2 if d==4 else 20.1
def pneumatic_pins():
    out={}
    for tag in ['V1','V2','V3','PS0','PS1','PS2','PS6A','PS6B']:
        for pin in ('1','2'if tag.startswith('V')else'3'):
            out[tag+'.'+pin]='X51.'+str(len(out)+1).zfill(2)
    return out
PIN51=pneumatic_pins()
# Ties are for cable jackets only. No compressive clamping on PU tubing.
STRAPS=[(29,v)for v in (124.,257.,399.,537.)]+[(454,v)for v in (72.,192.,333.,503.)]
# The port-to-endpoint transformations below are installation envelopes, not
# thread definitions. Use the number cast on a real valve even if rotated.
def nipples():
    # entry u,v,n at the BODY face | direction (view) | extension | diameter | catalog
    u,v=MAN
    yield 'MAN.IN',u,v+20,15,'L',15.9,23,'186100'
    yield 'MAN.1',u+91.5,v+20,30,'F',15.3,15,'186095'
    for i in range(4):
        x=u+22.5+23*i
        yield 'MAN.PL'+str(i+1),x,v+40,15,'D',5,15,'3568'
        if i<3:yield 'MAN.'+str(4-i),x,v+20,30,'F',16.4,15,'186096'
    for tag,(x,b,L)in VALVES.items():
        # Festo L20. Front in the drawing shows mounting through holes.
        # Working outlets on one edge. Verify 2 and 4 from the valve marks.
        x+=30.6
        i=tag=='V1'
        yield tag+'.1',x+56.9,b-40.4,10.55,'U',16.4,15,'186096'
        yield tag+'.3',x+36.9,b-40.4,10.55,'U',30.4,15.2,'2307'
        if i:yield tag+'.5',x+76.9,b-40.4,10.55,'U',30.4,15.2,'2307'
        if i:yield tag+'.4',x+45.6,b,10.55,'D',15.3,15,'186095'
        yield tag+'.2',x+(68.1 if i else 45.6),b,10.55,'D',15.3 if tag!='V3'else 16.4,15,'186095'if tag!='V3'else'186096'
    for tag,(x,b)in PRESS.items():
        vac=tag.startswith('PS6')
        yield tag+'.P',x,b,15,'D',15.3 if vac else 30,15 if vac else 21,'186095'if vac else'3577+186095'
    for tag,(x,b)in EJECT.items():
        yield tag+'.1',x,b,20,'U',16.4,15.,'186096'
        yield tag+'.2',x+23.4,b+35.,20,'R',15.3,15.,'186095'
