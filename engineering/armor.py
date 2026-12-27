"""Replaceable cable guards and split saddles for the moving bundle."""
from .geometry import *
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon

# local (u,v) along A21
FIX=[(u,v)for u in (46.,141.) for v in (-19.5,19.5)]
SEATS=[99.,117.]
FEET=[(x,y) for x in (-370,370) for y in (-120,0,120,240,360,420)]
CLEATS=[-151.,-83.]
def cleats(A,w):
    # Vertical pedestals also take through-bolts from the supporting bench.
    p=Part("W21","台下等高支柱",cyl(18.,0.,70.),"6061-T6",GRAPHITE,"车铣",
        "十二件同批精车配磨，高度差 0.02 内。下端须与承重台架穿螺栓紧固，留 70 净高。")
    for face in ("+Z","-Z"):p.drill((0.,0.),tap=8,depth=22.,face=face,note="有效牙 18")
    for ix,(u,v) in enumerate(FEET):
        x=A.put(p,0,offset(x=u,y=v,z=-86),f"W21-{ix+1:02}")
        A.bolts(w,32+ix,8,30,x.name,limit=18.)
    bore=move(cyl(13.,-10.,10.),offset(z=56.)@ry(90))
    for i in (0,1):
        a,b=(0.,56.) if i==0 else (56.,72.)
        shp=cut(rect(-8.,8.,-24.,24.,3.,a,b),bore)
        if not i:shp=cut(shp,move(rect(-12.,12.,7.,36.,6.,-10.,10.),XP))
        p=Part('K1'+str(7+i),'底座入线架'+('下座'if not i else'上盖'),shp,'PA12',
            GRAPHITE if not i else RED,'SLS','合孔 Ø26。表面抛顺，装 EPDM 衬片。先穿线，后扣盖。')
        p.drill([(0.,-19.),(0.,19.)],4.6)
        for n,u in enumerate(CLEATS):
            x=A.put(p,0,offset(x=u,y=-117.),p.code+'-'+str(n+1))
            if i:A.bolts(x,range(2),4,80,'W01',grip=72.,limit=16.,note='长杆通螺钉，夹紧后不压扁气管')
def wrist_clip(A):
    bore=move(cyl(10.4,-7.,7.),offset(z=-13.)@ry(90))
    for n in (0,1):
        a,b=(-13.,0.) if not n else (-26.,-13.)
        raw=cut(rect(-6.,6.,-26.,26.,3.,a,b),bore)
        p=Part('K1'+str(5+n),'前臂分体线夹'+('内半' if not n else '外半'),raw,'PA12',
            GRAPHITE if not n else RED,'SLS','合孔 Ø20.8。按实束配衬，排气后方可开夹。')
        p.drill([(0.,-22.5),(0.,22.5)],3.5,face="-Z")
        x=A.put(p,4,offset(x=-34.,y=154.)@XP)
        if n:A.bolts(x,range(2),3,30,'A42',grip=26.,limit=8.,note='穿 K15')

SHOULDER=[(-49.,-50.),(-49.,-35.),(-33.,-50.)]
def brace(A):
    # Concentric with the outside run of the reverse-bend pack (R 117)
    center=-115.
    lower=cut(sheet([(-140.,-28.),(-140.,-46.),(-129.,-57.),(-30.,-57.),(-26.,-53.),
                      (-26.,-44.),(-43.,-28.)],0.,10.),cyl(13.6,-1.,11.,center,-28.))
    low=Part('A13','回转线束随动支座',lower,'6061-T6',GRAPHITE,'CNC',
       '沿口倒圆 1。与 K19 配合，压紧后复查回转行程，按实束加衬。')
    low.drill(SHOULDER,4.5)
    low.drill([(center+d,5.)for d in (-19.,19.)],tap=4,face='+Y',depth=14.,note='有效 11')
    frame=offset(x=16,z=194.)@XP
    x=A.put(low,1,frame)
    A.bolts(x,range(3),4,16,'A11',limit=10.)
    cap=Part('K19','随动支座上盖',cut(rect(-139.,-91.,0.,10.,2.,0.,17.),
             move(cyl(13.6,-1.,11.,-115.,0.),offset(y=10.)@YP)),'PA12',RED,'SLS',
              '与 A13 配对。曲面入口通磨，按实际软束配衬。')
    cap.drill([(center+d,5.) for d in (-19.,19.)],4.5)
    x=A.put(cap,1,frame@offset(y=-28.,z=10.)@rx(-90))
    A.bolts(x,range(2),4,25,'A13',limit=11.)
CLAMP=[(u,v)for u in SEATS for v in (-19.5,19.5)]
RED='aa091b'; GOLD='d7ab5b'
def loft(*slices):
    w=BRepOffsetAPI_ThruSections(True,True,1e-7)
    w.CheckCompatibility(False)
    for z,polygon in slices:
        line=BRepBuilderAPI_MakePolygon()
        for u,v in polygon:line.Add(gp_Pnt(*xyz(u,v,z)))
        line.Close()
        w.AddWire(line.Wire())
    w.Build()
    if not w.IsDone():raise ValueError("loft")
    return w.Shape()
def octagon(x0,x1,w,k,a=None):
    a=k if a is None else a
    return [(x0+a,-w),(x1-a,-w),(x1,-w+k),(x1,w-k),(x1-a,w),(x0+a,w),(x0,w-k),(x0,-w+k)]
def sheet(points,z0,z1):return path(points[0],points[1:],z0,z1)
def armor(A):
    A.stage="02"
    # Gold edging with a relief around the two existing windows.
    base=cut(sheet(octagon(32.,156.,23.4,6.,10.),0.,1.5),rect(35.,153.,-14.,14.,9.,-1.,2.))
    bezel=Part('K11','上臂护甲金边',base,'6061-T6',GOLD,'切割',
        '板厚 1.5，切边倒钝 0.2，涂装后校平。夹在 A21 和 K12 之间。')
    bezel.drill(FIX,3.6)
    A.put(bezel,2,offset(x=34)@XP)
    shell=sheet(octagon(33.,155.,22.9,5.5,9.5),0.,3.)
    nose=loft((2.8,octagon(34.,154.,14.8,6.5,12.)),
              (6.,octagon(36.,152.,13.8,5.5,11.)),
              (10.,octagon(41.,147.,10.8,5.,10.)))
    inner=loft((-1.,octagon(37.,151.,12.4,5.,10.)),
               (4.,octagon(39.,149.,11.8,4.8,9.)),
               (7.6,octagon(43.,145.,8.6,4.2,8.)))
    hood=cut(join(shell,nose),inner)
    # Vents are set back from the corners. No edge in the cable bore.
    for x in (53.,60.,67.,121.,128.,135.):
        slot=rect(-1.6,1.6,-6.7,6.7,1.58,6.,12.)
        hood=cut(hood,move(slot,offset(x=x)@rz(-22.)))
    # Raised lettering bed. Mask separately. No adhesives near a moving harness.
    hood=join(hood,sheet(octagon(73.,115.,7.,3.2,5.6),9.8,10.8))
    crown=Part('K12','上臂导风护甲',hood,'PA12',RED,'SLS',
        '外侧高台二次遮喷金色。螺钉头下垫面保留本色。两端各 3 条斜透风口；装配前清粉。')
    crown.drill(FIX,3.6,start=3.,depth=3.,through=True)
    a=A.put(crown,2,offset(x=35.5)@XP)
    A.bolts(a,range(4),3,10,'A21',grip=4.5,limit=8.,note='下垫 K11，限扭防压溃')
    # Matching halves. The clamp seam is at x=11; no nut or cable gland is buried.
    # Bore 24.8; pack down with an EPDM liner sized to actual OD.
    slot=move(cyl(12.4,-9.,9.),offset(z=-15)@ry(90))
    for n in (0,1):
        a0,a1=(-15.,0.) if n==0 else (-30.,-15.)
        cutout=cut(rect(-6.,6.,-23.,23.,3.,a0,a1),slot)
        p=Part('K1'+str(3+n),'上臂分体线夹'+('内半'if not n else'外半'),cutout,'PA12',
            GRAPHITE if not n else RED,'SLS','合孔 Ø24.8，半圆中心距梁背面 15。接缝消锐，按实束贴 EPDM 内衬。')
        p.drill([(0.,-19.5),(0.,19.5)],3.5,face='-Z')
        for i,u in enumerate(SEATS):
            obj=A.put(p,2,offset(x=26,y=u)@XP,p.code+'-'+str(i+1))
            if n:A.bolts(obj,range(2),3,35,'A21',grip=30.,limit=8.,note='穿 K13，量内衬，夹紧后不压扁气管')
