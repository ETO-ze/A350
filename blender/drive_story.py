"""One unretimed 25 fps cut through the complete C6 and suction cycle.
The camera is baked inside the native .blend. Lengths in this table are mm.
"""
import numpy as np
from math import sin,cos,radians
# First tick, name, lens, position, look-at, azimuth travel, final push, follower.
TAKES=[
 (0,'Cell',33,(-2050,-3215,1174),(0,97,-56),4,.06,''),
 (244,'Y21',57,(-320,176,559),(-94,98,458),-7,.07,'S21'),
 (576,'Park',59,(1280,-1350,764),(0,66,256),-8,.05,''),
 (976,'Y12',54,(106,-487,342),(23,-121,175),-6,.06,'Y12'),
 (1320,'Approach',56,(-1210,-1360,904),(-96,60,225),6,.12,''),
 (1760,'T1Seat',60,(-533,-364,267),(-267,-60,155),-7,.12,''),
 (2216,'T1Out',51,(-1022,-1017,702),(-89,38,242),9,-.095,''),
 (2608,'WristLoop',59,(-494,143,342),(-69,209,266),4,.06,'6'),
 (2920,'Fingers',51,(-321,28,204),(-56,217,78),6,.04,''),
 (3240,'Clasp',65,(-295,330,118),(-56,217,64),-5,-.065,''),
 (3488,'Carry',63,(-1790,-740,840),(-14,115,227),2,.018,''),
 (3900,'Land',43,(-601,321,196),(-214,155,95),-8,.04,''),
 (4340,'T1Return',50,(-1260,-811,642),(-98,34,261),7,.075,''),
 (4840,'T1Release',55,(-660,-234,286),(-267,-60,152),8,.10,''),
 (5300,'Withdraw',51,(-1010,-936,491),(-105,50,237),-8,-.12,''),
 (5820,'Yaw',56,(128,-693,335),(-4,-26,113),9,.07,''),
 (6180,'Turn',65,(1502,-1325,1056),(90,64,234),-6,.1,''),
 (6680,'T2Seat',64,(565,-395,240),(267,-60,160),-6,.045,''),
 (7104,'T2Out',57,(1346,-931,772),(74,48,241),-10,-.08,''),
 (7580,'Y22',61,(-358,328,531),(-105,178,337),-7,.075,'L22'),
 (7948,'Cups',67,(323,502,149),(55,239,59),7,.09,''),
 (8400,'Transfer',65,(1990,404,824),(68,105,239),5,.02,''),
 (8976,'Vent',57,(576,311,170),(214,155,71),9,.05,''),
 (9352,'T2Return',51,(1690,545,785),(110,60,236),-9,.04,''),
 (9872,'T2Release',62,(551,-481,177),(267,-60,155),-6,.065,''),
 (10440,'Whole',32,(-1476,-3500,1110),(0,101,-53),5,-.05,'')]
END=10900
FPS=25
def shot(t):
    j=max(i for i,s in enumerate(TAKES)if t>=s[0])
    e=TAKES[j+1][0]if j+1<len(TAKES)else END
    return j,e
def spin(a,p):
    x,y,z=p;c,s=cos(radians(a)),sin(radians(a))
    return np.array([x*c-y*s,x*s+y*c,z])
REF={'S21':[-89.4,97.,462.2],'L22':[-93.,172.3,347.7],'6':[-56.,217.,335.]}
def shot_at(t,Q,T):
    j,e=shot(t)
    s,name,lens,p,a,turn,push,follow=TAKES[j]
    f=(t-s)/(e-4-s)
    f=f*f*(3.-2.*f)
    angle=0.;a=np.asarray(a,float);delta=np.asarray(p)-a
    if follow:
        angle=-Q[t,0]-14.4702941
        if follow=='Y12':a=spin(angle,a)
        else:a=T[follow][t,:3,3]+spin(angle,a-np.asarray(REF[follow]))
    pos=a+spin(angle+f*turn,delta)*(1.-f*push)
    return j+1,name,pos,a,lens
def cut(sc,track,refs,parent):
    from core import camera,V
    from arm_scene import key
    q=np.asarray([x[1] for x in track])
    t=np.arange(0,len(q),4)
    assert len(t)==sc.frame_end and t[-1]+4==END
    v=[shot_at(i,q,refs)for i in t]
    cam=camera('Drive   /   Full cycle',v[0][2],v[0][3],parent,v[0][4])
    cam.rotation_mode='QUATERNION'
    p=np.array([V(x[2])for x in v])
    r=np.array([(V(x[3])-V(x[2])).to_track_quat('-Z','Y')for x in v])
    for i in range(1,len(r)):
        if r[i-1]@r[i]<0:r[i]*=-1.
    for j in range(3):key(cam,'location',j,t/4+1,p[:,j])
    for j in range(4):key(cam,'rotation_quaternion',j,t/4+1,r[:,j])
    from drive_scene import scalar
    scalar(cam.data,'lens',np.repeat([x[4]for x in v],4)[:len(q)])
    cam['timing']='Each integer frame is the original 100 Hz motion at tick (frame - 1) x 4. No time remap.'
    return cam
