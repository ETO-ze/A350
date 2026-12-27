"""Camera lighting, drop cable supports and alignment to the camera optical axis."""
from .geometry import *
from a350 import spec as s
LEVELS=(172.,568.)
BOSS=[(u,y)for y in (68.,106.) for u in (-17.5,17.5)]
CAP=[(-14.,0.),(14.,0.)]
def add(A,beam,mast):
    mast.drill([(u,z-12.)for z in LEVELS for u,_ in CAP],tap=4,face='+Y',depth=14.,note='V07 尾线夹，有效 11')
    beam.drill([(u,160.-y)for u,y in BOSS],tap=4,face='-Y',depth=13.,note='V06 隔柱，有效 11')
    # LDR2-120SW2: 4-M3, 4 mm engagement into 5 mm deep holes per CCS print.
    mounting=circle(45.,4,45.)
    frame=Part('V05','环形光源支架',cut(join(cyl(53.5,0.,6.),
               rect(-26.,26.,29.,114.,6.,0.,6.)),cyl(26.,-1.,7.)),
               '6061-T6',GRAPHITE,'CNC','光轴过圆心。先接灯具，后与悬梁连接。出线侧朝立柱。')
    frame.drill(mounting,3.5)
    frame.drill(BOSS,4.6,face='-Z')
    top=offset(0,s.CAMERA[1],740.)
    x=A.put(frame,0,top)
    post=Part('V06','照明隔柱',tube(6.,2.3,0.,14.),'6061-T6',ALU,'车铣','四件等高差 0.03')
    for j,(a,b)in enumerate(BOSS):A.put(post,0,top@offset(a,b,6.),'V06-'+str(j+1))
    A.bolts(x,range(4,8),4,30,'V03',grip=20.,limit=11.,note='贯穿 V06')
    lamp=Part('LDR','CCS LDR2-120SW2 白光环形灯',tube(60.,28.,-31.5,0.),'成品',GRAPHITE,'外购',
        '灯珠最小通光筒 Ø56。PD4 控制器供电，严禁直接接 FIO。',.500)
    lamp.drill(mounting,tap=3,depth=5.)
    A.put(lamp,0,top)
    A.bolts(x,range(4),3,10,'LDR',limit=5.,note='实测露牙 4，禁止顶底')
    # Clip seam at Y449. V1 (-X) is USB3, V2 (+X) lighting.
    for i in (0,1):
        l,h=(0.,19.)if not i else(19.,26.)
        raw=cut(rect(-18.,18.,l,h,2.,-5.,5.),
            *[cyl(3.9,-6.,6.,v,19.) for v in (-6.5,6.5)])
        clip=Part('V0'+str(7+i),'立柱双线夹'+('压盖'if i else'内座'),raw,'PA12',GRAPHITE if not i else ORANGE,
             'SLS','合孔 Ø7.8。套柔性衬带。左 USB 右灯线，禁止夹住接插件。')
        clip.drill(CAP,4.5,face='+Y')
        for ix,z in enumerate(LEVELS):
            a=A.put(clip,0,offset(y=430.,z=z),clip.code+'-'+str(ix+1))
            if i:A.bolts(a,range(2),4,35,'V02',grip=26.,limit=11.,note='穿 V07')
