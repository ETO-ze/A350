"""Optional S48 passive shoulder module. No changes to the standard Drive.

Lengths in mm. U,V,N run along Y,Z,X from the shoulder, with Z=194.
CAD uses the *shaft centres* of both C3.5 fittings. Nominal outside envelopes
are not vendor solid models. They must be confirmed against a sample.
"""
from dataclasses import replace
from pathlib import Path
from functools import lru_cache
from math import radians, degrees, sin, cos, atan2, hypot, asin, sqrt
from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere

from a350 import spec
from a350.kinematics import frames
from .geometry import *
from .armor import sheet, octagon, loft, FIX
from .arm import build as standard

D=spec.ROOT/'mechanical/Assist'
CACHE=spec.ROOT/'build/Assist'
RED, DARK, GOLD, BONE, BRUSH, IRON='990D26','293343','CE9F4B','DDDADC','B7BDC4','485161'
LOW,HIGH=39.5,90.5
EXTEND=168.
TRAVEL=50.
ROD=4.
BARREL=12.
FITTING=18.
STUD=8.5
LUG=5.
BODY=EXTEND-2*FITTING-TRAVEL
AR=109.
BY,BZ=41.,-48.
AX=62.
ZC=194.
SEAT=AX-STUD
LAND=(45.75,48.)
C0=32.
FIXED=offset(z=ZC)@XP
REPLACED=('A11','A21','K11','K12')
POSTS=((-50.,-4.),(-49.,33.),(37.5,-63.))
LOWER=[(u,v)for u in (29.,52.75)for v in (-49.5,-30.5)]
UPPER=[(94.,v)for v in (-8.75,8.75)]
PILOTS=[(41.,-44.),(94.,0.)]
W=(0.,70.,-86.,0.,-74.,0.)
# Plate datum in the mounting plane. The post bears on the flat edge,
# not the oblique transition starting at arm coordinate 44.
STOP=[(u*cos(radians(a))-v*sin(radians(a)),u*sin(radians(a))+v*cos(radians(a)))
      for u,(a,v) in zip(LAND,((LOW,-C0),(HIGH,C0)))]
EXTRA=('A11B','A21B','K11B','K12B')
STORE=('GS-R','GS-B','GS-L','GS-U')


def axis(q):
    a=radians(q)
    p=AR*cos(a)-BY
    s=AR*sin(a)-BZ
    length=hypot(p,s)
    return length,AR*(BY*sin(a)-BZ*cos(a))/length,degrees(atan2(-p,s))


def service(length):
    r=hypot(BZ,BY)
    return degrees(asin((length**2-AR**2-r**2)/(2*AR*r))+atan2(BY,-BZ))


def coordinates(q):
    f={str(i):a for i,a in enumerate(frames(q,check=False))}
    length,_,roll=axis(q[1])
    f['L']=f['1']@offset(x=AX,y=BY,z=BZ+ZC)@rx(roll)
    f['U']=f['2']@offset(x=AX,y=AR)@rx(roll-q[1])
    assert np.allclose(f['U'],f['L']@offset(z=length))
    return f


def changed(A,i,name,raw,note):
    src=A.items[i].part
    p=replace(src,raw=raw,code=name,desc=src.desc+' · S48',note=note,holes=src.holes.copy(),
              _solid=None,_data=None)
    # Preserve upstream bolt IDs so the unmodified bag list remains usable.
    A.parts.pop(i)
    T=A.items.pop(i)
    A.put(p,T.group,T.T,name)
    for row in A.screws:
        if row['target']==i:row['target']=name
        if row['base']==i:row['base']=name
    return p


def cheek(A):
    A.stage='B7'
    blank=path((-57.,-72.),[(57.,-72.),(63.5,-31.),(63.5,10.),(43.36,37.),
        (0.,60.,-39.,63.),(-59.,44.),(-59.,-34.)],0.,10.)
    p=changed(A,'A11','A11B',blank,
        '先做底面及肩孔，保留 B06、J2、A13 原孔群。两止挡孔联镗。底面距轴线 72，垂直度 0.02/100。')
    p.drill(LOWER,tap=4,note='S48-L 贴靠面，通牙')
    p.drill(PILOTS[0],3.,depth=5.,note='Ø3 H7 下座定位，盲孔平底')
    p.drill(STOP,10.,note='Ø10 H7 与 S48-P 配合。肩面口去锐边 0.2')
    p.drill(POSTS,tap=4,note='S48-T 隔柱通牙')
    return p


def beam(A):
    A.stage='H2'
    p=changed(A,'A21','A21B',A.parts['A21'].raw,
        '保留两端轴距 210 ±0.03 及 K13/K14 背孔。U=44 至 70 处两条止挡接触边 V=±24，直线度 0.02。')
    p.drill(UPPER,tap=4,note='S48-U，窗间腹板通牙')
    p.drill(PILOTS[1],3.,depth=5.,note='Ø3 H7 上座定位，盲孔平底')
    return p


def skins(A):
    A.stage='H2s'
    # Recess on the negative V side allows the J45-N2 cheek to touch the
    # parent metal. Large open window enables independent servicing of S48-U.
    notch=rect(92.,124.,-29.,-18.3,2.5,-1.,13.)
    base=cut(A.parts['K11'].raw,notch)
    changed(A,'K11','K11B',base,'朝负 V 一侧给 J45 留口。开口倒钝，底面校平。')
    shell=cut(sheet(octagon(33.,155.,22.9,5.5,9.5),0.,3.),notch,
              rect(82.,121.,-14.7,14.7,3.0,-1.,4.))
    for x,y in ((35.,81.),(122.,153.)):
        def outline(b,w):return octagon(x+b,y-b,w,5.,6.)
        cap=loft((2.8,outline(0.,14.8)),(6.,outline(1.2,13.6)),(10.,outline(4.,10.8)))
        hollow=loft((-1.,outline(2.75,11.9)),(4.,outline(3.25,11.4)),(7.65,outline(5.9,8.45)))
        shell=cut(join(shell,cap),hollow)
    for u in (48.,56.,64.,135.,143.):
        shell=cut(shell,move(rect(-1.55,1.55,-6.1,6.1,1.50,6.,12.),offset(x=u)@rz(-22.)))
    changed(A,'K12','K12B',shell,
            'SLS 逐层清粉。三缝端朝肩，两缝端朝肘。与 K11B 在安装上座之前提前合装。')


def pilot(A,tag,g,t):
    p=Part('S48-D','定位圆柱销 Ø3×8',cyl(1.5,-4.5,3.5),'钢',BRUSH,'外购',
           '两对 H7/h6 试配滑入，双盲孔防退出。销长 8，基座侧图示 4.5，允许在孔内浮动。')
    A.put(p,g,t,'D-'+tag)


def outline_hex(af,z0,z1,hole=0.):
    pts=circle(af/sqrt(3),6,30.)
    a=path(pts[0],pts[1:],z0,z1)
    return cut(a,cyl(hole/2,z0-1,z1+1)) if hole else a


def nuts(A,tag,g,t):
    # Stud length 10. Seat thickness 5. Full M4 hex nut 3.2.
    nut=Part('S48-N4','M4 球销六角螺母',outline_hex(7.,-3.2,0.,4.1),'钢',IRON,
             '随件','图示对边 7、厚 3.2，复核实际球销根部退刀及防松要求。')
    prev=A.stage
    A.stage='H3d'
    A.put(nut,g,t,'N4-'+tag)
    A.stage=prev


def brackets(A):
    A.stage='H1s'
    # The lower web is cut in X,V through the block along U. Both inside
    # corners have R2. Leave a full seat below the stem for the stud nut.
    foot=move(rect(24.,57.,-56.,-24.5,3.,0.,6.),XP)
    rib=move(path((5.,-41.),[(6.,-41.),(6.585786438,-39.585786438,8.,-39.),
        (30.5,-39.),(31.914213562,-39.585786438,32.5,-41.),(32.5,-55.5),(37.5,-55.5),
        (37.5,-27.),(8.,-27.),(6.585786438,-26.414213562,6.,-25.),(5.,-25.)],
        -47.5,-34.5),YP)
    ear=move(rect(33.5,48.5,-55.5,-27.,2.5,32.5,37.5),XP)
    # Remove the portion of the central rib in the corners of the rounded ear.
    rib=cut(rib,box(32.5,38.,30.,51.,-58.,-27.))
    p=Part('S48-L','下球销支座',move(join(foot,rib,ear),np.linalg.inv(XP)),
           '7075-T6',DARK,'CNC','随立座转动。基准 N0 在 A11B 外面，耳背 N32.5。肋根 R2，两侧精铣。')
    p.drill(LOWER,4.5,start=6.,depth=6.,through=True)
    p.drill(PILOTS[0],3.,face='-Z',start=0.,depth=4.5,note='Ø3 H7，平底')
    p.drill((BY,BZ),4.2,depth=LUG,through=True,note='C3.5 M4 球销，孔朝外')
    a=A.put(p,1,offset(x=16,z=ZC)@XP)
    A.bolts(a,range(4),4,14,'A11B',limit=10)
    pilot(A,'L',1,a.T@offset(*PILOTS[0]))
    nuts(A,'L',1,a.T@offset(BY,BZ,32.5))

    A.stage='H2s'
    foot=move(rect(85.,103.,-12.9,12.9,2.5,0.,6.),XP)
    rib=path((5.,85.75),[(6.,85.75),(6.585786438,87.164213562,8.,87.75),
        (19.5,87.75),(19.5,117.),(14.5,117.),(14.5,101.),
        (13.914213562,99.585786438,12.5,99.),(8.,99.),
        (6.585786438,99.585786438,6.,101.),(5.,101.)],-7.5,7.5)
    p=Part('S48-U','上球销支座',move(join(foot,rib),np.linalg.inv(XP)),
           '7075-T6',GOLD,'CNC','肋根 R2。自外方铣两处开放式头部让位至 N6，耳背 N14.5。')
    for u,v in UPPER:
        p.raw=cut(p.raw,cyl(4.6,6.,22.,u,v))
    p.drill(UPPER,4.5,start=6.,depth=6.,through=True,note='头部 Ø9.2 开口槽已建在毛形上')
    p.drill(PILOTS[1],3.,face='-Z',start=0.,depth=4.5,note='Ø3 H7，平底')
    p.drill((AR,0.),4.2,depth=LUG,through=True,note='C3.5 M4 球销，孔朝外')
    a=A.put(p,2,offset(x=34)@XP)
    A.bolts(a,range(2),4,12,'A21B',limit=8.)
    pilot(A,'U',2,a.T@offset(*PILOTS[1]))
    nuts(A,'U',2,a.T@offset(AR,0.,14.5))

def stops(A):
    # Fit the shoulder from the beam side. A continuous unthreaded register
    # carries lateral load. Keep the washer clamped to the *plate*, not the pilot.
    p=Part('S48-P','肩轴限位柱',join(cyl(5.,-9.7,0.),cyl(8.,0.,17.5)),
           'C45',BRUSH,'车铣','Ø10 g6 定位。Ø16 外圆与定位外圆同轴 0.01，端面平行 0.01。')
    p.drill((0.,0.),6.6)
    washer=Part('S48-W6','平垫 Ø6.4×12×1.6',tube(6.,3.2,-1.6,0.),'钢',BRUSH,'外购')
    nut=Part('S48-N6','M6 防松螺母',outline_hex(10.,-6.,0.,6.2),'钢',IRON,'外购',
             '对边 10，厚度包络 6。用全金属防松型，须核有效啮合与干涉。')
    for tag,(u,v) in zip(('LO','HI'),STOP):
        A.stage='H1s' if tag=='LO' else 'H3e'
        seat=offset(x=16.,y=u,z=ZC+v)@XP
        a=A.put(p,1,seat,'P-'+tag)
        A.bolts(a,0,6,40,'N6-'+tag,grip=29.1,note='背面夹平垫和全金属锁紧螺母。余量按总长列出。')
        A.put(washer,1,seat@offset(z=-10.),'W6-'+tag)
        A.put(nut,1,seat@offset(z=-11.6),'N6-'+tag)


def spring(A):
    # One envelope body per ball fitting. The axial stud does not translate
    # relative to its lug. Round shoulders permit rotation about +X.
    A.stage='H3d'
    ball=BRepPrimAPI_MakeSphere(6.5).Shape()
    peg=move(join(cyl(4.,-8.5,-7.15),cyl(2.8,-7.15,-3.),cyl(2.,-18.5,-8.5)),XP)
    socket=join(ball,peg,cyl(4.,4.5,FITTING))
    for tag in ('L','U'):
        p=Part('GS-'+tag,'C3.5 '+('杆端' if tag=='L' else '缸端')+'球接头',
               socket,'成品',BRUSH,'随件','随整支订购。球头内件、螺纹、油封均为外形占位。',.012)
        A.put(p,tag,I if tag=='L'else rx(180.))
    # The rod remains a full solid even when hidden inside the cylinder.
    A.put(Part('GS-R','Ø4 活塞杆包络',cyl(ROD/2,FITTING,FITTING+TRAVEL),'成品',BRUSH,'随件',
               '全长建模，随下端转，质量暂分配 6 g。',.006),'L')
    can=cut(cyl(BARREL/2,-FITTING-BODY,-FITTING),
            cyl(ROD/2+.1,-FITTING-BODY-.1,-FITTING-BODY+TRAVEL+1.))
    A.put(Part('GS-B','GS-12-50 筒身包络',can,'成品','343A42','外购',
               '筒长按名义尺寸差建模。订整支含两端接头，指定供方匹配推力，勿按散件拼装。',.0325),'U')


def build(cover=True):
    A=standard()
    cheek(A)
    beam(A)
    skins(A)
    brackets(A)
    stops(A)
    spring(A)
    if cover:
        from .assist_skin import shroud
        shroud(A)
    return A


def armset(A):
    return {k:a for k,a in A.items.items()if a.part.code in EXTRA or
        a.part.code.startswith('S48-') or k.startswith(('S48-','P-HI','P-LO','GS-'))}


def placed(A,q=W,names=None):
    f=coordinates(q)
    return {k:move(a.part.solid,a.world(f))for k,a in A.items.items()if names is None or k in names}


if __name__=='__main__':
    a=build(False)
    print('pin centres',STOP,'service',service(EXTEND))
    seen=set()
    for k,x in armset(a).items():
        p=x.part
        if p.code in seen:continue
        print(k,p.code,len(p.holes),round(p.data[3]*1000,3),p.data[2].round(2).ravel())
        seen.add(p.code)
