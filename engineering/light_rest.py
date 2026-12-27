"""Two open saddles for the fixed USB camera and the lamp's own pigtail.
V09 follows the USB tangent. V10 sits on the underside of the same beam.
All extrusions are in local stock axes. Do not pre-thread finished cables.
"""
from .geometry import *
from dataclasses import replace
from a350 import dress
from .validation import internal
from .wrist_parts import get,contacts,distance
import math

US={'V09':[(0.,-16.),(0.,16.)],'V10':[(-32.,0.),(-15.5,0.)]}
ROOTS={'V09':(95.,0.),'V10':(35.75,-120.)}  # saddle along +Y, extra CCW rotation
HEIGHTS={'V02D':660.,'V02E':667.}
RESTS=[k+suffix for k in US for suffix in ('','.01','.02')]
def support(k):
    h,spin=ROOTS[k]
    base=(plate(21.,45.,6.,3.5)if k=='V09'else rect(-39.,9.,-10.,10.,3.,0.,6.))
    # 16 mm column with tapered root and head rounded on all four sides.
    post=cyl(7.0,5.,h-9.)
    root=BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0.,0.,5.5),gp_Dir(0.,0.,1.)),9.,7.,6.).Shape()
    crown=plate(16.,14.,13.,3.,z=h-13.)
    body=join(base,root,post,move(crown,rz(spin)))
    # Longitudinal open notch R3.9 and transverse through-slot for a
    # releasable lined tie. Avoid leaving a knife edge or an enclosed void.
    channel=move(cyl(3.9,-13.,13.),offset(z=h)@rz(spin)@YP)
    through=move(rect(-3.15,3.15,h-10.,h-6.8,1.1,-13.,13.),rz(spin)@XP)
    body=cut(body,channel,through)
    t='相机线拱顶承座'if k=='V09'else'灯尾承座'
    p=Part(k,t,body,'PA12',GRAPHITE,'SLS','黑色 PA12，去粉并圆滑槽口。装衬带。扎带横穿槽，不压端子或插头。')
    p.drill(US[k],4.6,start=6.,depth=6.,through=True)
    return p
def mounts(ext):
    sh,dz=(-22.5,12.)if ext else(0.,0.)
    out={}
    for k,knots,arc,leg,y in [
        ('V09',dress.camera_nodes(sh,dz),42.,1,319.),
        ('V10',dress.lamp_nodes(sh,dz),36.,1,361.5)]:
        p,r=dress.round_path(knots,arc)
        v,w=p[10*leg],p[10*leg+1]
        mid=(y-v[1])/(w[1]-v[1])
        tip=v+mid*(w-v)
        u=(w-v)/np.linalg.norm(w-v)
        ang=math.degrees(math.atan2(u[1],u[0]))
        if k=='V09':T=rz(ang-90.)
        else:T=rz(ang-30.)@rx(180.)
        h,spin=ROOTS[k]
        on=T[:3,2]
        centre=tip-on*h
        assert abs(centre[2]-(780.+dz+20.*on[2]))<1.e-5
        T=offset(*centre)@T
        direction=(T@rz(spin))[:3,1]
        assert abs(abs(direction@u)-1.)<1.e-6
        end=min(np.linalg.norm(v-tip),np.linalg.norm(w-tip))-7.
        assert end>2.
        out[k]=(T,tip,ang,end)
    return out
def prepare(p):
    ext=p.code=='V03E'
    if not ext:
        assert p.code=='V03'
        p.code='V03D'
        p.desc='原高相机悬梁增装承座'
    assert len(p.holes)==12
    p.note+=' 增装 V09 和 V10 开口承座。13/14 从 +Y，15/16 从 −Y。'
    for k,(M,_,_,_)in mounts(ext).items():
        # Local +X coincides with world +X, local +Z toward the camera.
        centres=[]
        for a,b in US[k]:
            x,y,z=(M@offset(a,b))[:3,3]
            centres.append((float(x),390.-float(y)))
        p.drill(centres,tap=4,face='+Y'if k=='V09'else'-Y',depth=13.,
            note=f'{k} 固定孔，有效牙 11')
    return p
def install(A):
    ext=A.items['V02'].part.code=='V02E'
    if not ext:
        v=A.parts.pop('V03')
        b=prepare(replace(v,holes=list(v.holes)))
        A.parts[b.code]=b;A.items['V03'].part=b
    assert len(A.items['V03'].part.holes)==16
    for k,(T,_,_,_)in mounts(ext).items():
        a=A.put(support(k),0,T,k)
        A.bolts(a,range(2),4,14,'V03',limit=11.,note='装线前锁紧，牙长按实件核准')

def fast():
    from . import c6_optics as o
    from .station import camera
    from .arm_loom import reference
    from dataclasses import replace
    from .light_kit import attach
    from .validation import overlap,state,bolt_check
    for ext in (False,True):
        A=Assembly();camera(A)
        if ext:o.place(A)
        else:attach(A)
        print(len(A.items),internal(A))
        p=A.items['V03'].part
        print(p.code,[h.p for h in p.holes[12:]],flush=True)
        A.screws=[d for d in A.screws if d['target']!='W01']
        bolt_check(A,state())
        assert not overlap(A,state(),min_volume=.0001)
        def both(q,F):
            x=dress.routes(q,F)
            if ext:x=o.redraw(x)
            return {k:x[k]for k in ('V1','V2')}
        _,t,_=reference(both)
        print('bodies',contacts(t,[(k,get(A,k))for k in A.items]))
        print('radius gap',[distance(get(A,k),t[i][1])for i,k in enumerate(US)],flush=True)
if __name__=='__main__':fast()
