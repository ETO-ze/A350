"""Light split sleeve on the common straight of P3. Frame S21 follows its tangent."""
import math
import numpy as np
from .geometry import cut,join,op,box,move,path,cyl,rect,offset,XP,GRAPHITE,EDGE,Part,valid
from .tap_base import TOP,RED,save,BRASS,BLUE
from .tap_body import coupon,print_part,inspect
from .tap_length import refs
from .strand_shell import Rigid,bodies
from .export import export_step
from .tap_paths import F as POSE,trim
from a350.dress import apply
from a350.vision import write
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
P=TOP/'Y21'
GROUP='S21'
S=324.68
THETA=-60.52
def support():
    p,x,u,v=refs()['P3'].frame([S])
    a=math.radians(THETA)
    z=math.cos(a)*u[0]+math.sin(a)*v[0]
    y=np.cross(z,x[0])
    T=np.eye(4)
    T[:3,:3]=np.column_stack([x[0],y,z])
    T[:3,3]=p[0]
    assert abs(np.linalg.det(T)-1.)<1.e-10
    return T
F=support()
T=offset(0.,-1.70,14.40)
H=14.40
R=11.6
BORE=9.98
W=7.50
SHELF=5.95
BAND=3.12
RACE=2.95
RIB=.70
TOPH=19.10
THICK=1.14
def outer(delta,lo,hi):
    """A full semicircular back and two tangent cheeks with R2.2 returns."""
    y,z,r=7.25,16.90,2.20
    a=math.atan2(z,y)-math.acos((R-r)/math.hypot(y,z))
    c,h=math.cos(a),math.sin(a)
    mid=.5*(a+.5*math.pi)
    u,v=math.cos(mid),math.sin(mid)
    A=R+delta
    B=r+delta
    q=path((A*c,A*h),[(y+B*c,z+B*h),(y+B*u,z+B*v,y,z+B),(-y,z+B),
        (-y-B*u,z+B*v,-y-B*c,z+B*h),(-A*c,A*h),(0.,-A,A*c,A*h)],lo,hi)
    return move(q,XP)

def parts():
    # Limiting shoulders stand 0.7 proud. No sharp ledge inside the cable bore.
    f=join(outer(0.,-W,W),outer(RIB,-W,-SHELF),outer(RIB,SHELF,W))
    f=cut(f,move(cyl(BORE,-W-1,W+1),XP))
    for y in [-3.4,3.4]:
        f=cut(f,move(cyl(RACE,-W-1,W+1,y,H),XP))
    data=[('A','随动双槽座',0.,H,GRAPHITE),('B','双槽上盖',H,23.,RED),('C','下半圆护瓦',-15.,0.,GRAPHITE)]
    out=[]
    for letter,label,z0,z1,col in data:
        piece=op(BRepAlgoAPI_Common,f,box(-10.,10.,-15.,15.,z0,z1))
        assert valid(piece)
        out.append(Part('K23'+letter,label,piece,'PA12',col,'SLS',
            '同一局部原点。成组去粉和磨圆边口。抛顺各半圆槽，配软衬。'))
    return out

def ties():
    # Outside locking heads face away from the trunk. These are measured
    # envelope limits for receiving inspection, not vendor toothed surfaces.
    for i,x in enumerate([-BAND,BAND],1):
        ring=cut(outer(THICK,x-1.25,x+1.25),outer(0.,x-1.5,x+1.5))
        head=rect(x-2.72,x+2.72,-3.25,3.25,.42,TOPH+.64,TOPH+5.15)
        shape=join(ring,head)
        assert valid(shape)
        yield 'Y21-Wrap-'+str(i),shape,EDGE
def placed():
    items=[(p.code,p.solid,p.color)for p in parts()]+list(ties())
    for pole in 'HL':
        shape=move(cyl(2.65,-7.,7.),coupon(T,pole)@XP)
        items.append(('Y21-'+pole,shape,BRASS if pole=='H'else BLUE))
    return [(k,move(shape,F),color)for k,shape,color in items]
def bracket():
    P.mkdir(parents=True,exist_ok=True)
    rows=[];rec=[]
    for part in parts():
        row,chk=print_part(part,P);rows.append(row);rec.append(chk)
        print(row,flush=True)
    save('Printed','零件 X1 Y1 Z1 X2 Y2 Z2 实体_mm3 估重_g STL面数 STL_mm3',rows,P)
    assembly=placed()
    rec.append(export_step(assembly,P/'Y21-Cradle.step'))
    save('CradleStep','name instances solids CAD_mm3 STEP_mm3 status',rec,P)
    shapes=[Rigid(k,k,s)for k,s,c in assembly]
    stats=inspect(shapes,bodies(),[],P)
    write(P/'Cradle.json',dict(S21_to_W01=F.round(11).tolist(),s_mm=S,angle_deg=THETA,
            x_width_mm=2.*W,main_diameter_mm=2.*BORE,unloaded_liner_radial_mm=round(BORE-9.6,4),
            printed_g=round(sum(u[8]for u in rows),4),band_capacity_mm=[2.5,THICK],
            head_limit_mm=[5.44,6.50,5.15],band_centres_mm=[-BAND,BAND],
            H_S21_mm=coupon(T,'H')[:3,3].round(6).tolist(),L_S21_mm=coupon(T,'L')[:3,3].round(6).tolist(),**stats))
    print(stats,flush=True)

MIN_POWER=23.
MIN_PAIR=25.
REMOVED=()
def label(k):return 'M4-'+k
def single(k):return 1.20
def bus(k):
    assert k=='C02-S1'
    return 2.60
def tools():return []
def outlet(k):
    return apply(POSE[3],np.array([.59,59.307,43.2])),-POSE[3][:3,2],'M4',3.25
def joins():
    out=[('AX-07','M4-AX-07'),('AX-08','M4-AX-08')]
    for pole in 'HL':
        out.extend([('C02-A','Y21-A-'+pole),('Y21-B-'+pole,'C02-B'),('Y21-S-'+pole,'C02-S1')])
    return out
CUTS={'AX-07':-7,'AX-08':-7,'C02-A':-18,'C02-B':3}
def replace(g):
    return {k:trim(g[k],j)if k=='C02-B'else trim(g[k],0,j)for k,j in CUTS.items()}
if __name__=='__main__':
    import sys
    from .tap_paths import design
    if len(sys.argv)==1 or 'bracket'in sys.argv:bracket()
    if 'write'in sys.argv or 'check'in sys.argv:design(sys.modules[__name__],'write'in sys.argv)
