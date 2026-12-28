"""Y22 on the existing wrist clamp K16. +X follows the forearm, +Y is outboard."""
import numpy as np
from .geometry import offset,rx,ry,rz,XP,move,cyl,rect,join,Part,cut,valid,props
from .tap_base import TOP,RED,save
from .tap_body import seat,standard,drivers,inspect,common,print_part,coupon
from .tap_paths import F as POSE,design
from .strand_shell import Rigid,bodies
from .export import export_step
from a350.dress import apply
from a350.vision import write
P=TOP/'Y22'
GROUP='G4-L22'
C=offset(-47.,164.,0.)@rz(90.)
F=POSE[4]@C
T=offset(32.,12.,25.)
LOC=np.linalg.inv(C)@offset(x=-34.,y=154.)@XP
M5=np.array([-19.693,243.1,.57])
M6=np.array([-38.5,51.57,-.09])
MIN_POWER=21.
MIN_PAIR=24.
REMOVED=('K16',)
POWER=('AX-09','AX-10','AX-11','AX-12')
MOVING=('AX-11','AX-12','C02-S2')

def original():
    hole=move(cyl(10.4,-7.,7.),offset(z=-13.)@ry(90))
    raw=cut(rect(-6.,6.,-26.,26.,3.,-26.,-13.),hole)
    root=Part('K16','前臂分体线夹外半',raw,'PA12',RED,'SLS')
    root.drill([(0.,-22.5),(0.,22.5)],3.5,face='-Z')
    return move(root.solid,LOC)

def bracket():
    # Keep the existing clamp split and its through holes intact. The key is
    # beside the inboard nut. The slender rib passes below the two incoming cores.
    root=original()
    flange=rect(-7.55,2.6,.4,10.75,1.1,16.5,25.2)
    web=rect(-1.9,29.25,1.7,3.9,.52,17.95,24.25)
    skin=rect(-1.9,29.25,-.1,5.32,.68,19.60,22.35)
    raw=join(root,flange,web,skin,move(seat(),T))
    assert valid(raw)
    return Part('K16Y','前臂分接支座与线夹外半',move(raw,np.linalg.inv(LOC)),'PA12',RED,'SLS',
                '替换 K16，保留 K15 与原两根 M3×30。配 K17Z。')
def placed():
    a=bracket()
    return [(a.code,move(a.solid,F@LOC),RED),*standard('Y22',F@T)]
def tools():
    u=list(drivers('Y22',F@T))
    for i,z in enumerate([-22.5,22.5],1):
        s=move(cyl(3.,16.,101.),F@offset(-10.,0.,z)@rx(-90.))
        u.append(Rigid('K16Y-bit-'+str(i),'D6',s))
    return u
def main():
    P.mkdir(exist_ok=True,parents=True)
    a=bracket()
    step,rec=print_part(a,P)
    print(step,flush=True)
    things=placed()
    items=[Rigid(k,k,s)for k,s,_ in things]
    site=bodies()
    old,=[s for s in site if s.tag=='K16']
    v=props(old.shape)[0]
    assert abs(common(items[0].shape,old.shape)-v)<.00001
    site.remove(old)
    stats=inspect(items,site,tools(),P)
    print(stats,flush=True)
    report=export_step(things,P/'Y22-Cradle.step')
    save('CradleStep','name instances solids CAD_mm3 STEP_mm3 status',[rec,report],P)
    save('Printed','零件 X1 Y1 Z1 X2 Y2 Z2 实体_mm3 估重_g STL面数 STL_mm3',[step],P)
    write(P/'Cradle.json',dict(instead='K16',same_mounting_volume_mm3=round(v,5),
          added_PA12_g=round((a.data[0]-v)*.00102,4),K16Y_to_L22=LOC.round(9).tolist(),
          L22_to_G4=C.round(10).tolist(),cap_in_L22=T.tolist(),
          centres_L22_mm={p:coupon(T,p)[:3,3].round(8).tolist()for p in 'HL'},
          L22_to_W01=F.round(11).tolist(),tools='2 × D6 × 85 in +Z, 2 × D6 × 85 in +Y.',**stats))
def label(k):
    assert k in POWER
    return ('M5-'if k in POWER[:2]else'M6-')+k
def single(k):return 1.20
def bus(k):
    assert k in ('C02-C','C02-S2')
    return 2.60
def outlet(k):
    if k.startswith('M6-')or k=='C02-S2':
        return apply(POSE[5],M6),POSE[5][:3,0],'M6',3.25
    return apply(POSE[4],M5),-POSE[4][:3,1],'M5',3.25
def joins():
    out=[(k,label(k))for k in POWER]
    for pole in 'HL':
        out.extend([('C02-B','Y22-A-'+pole),('Y22-B-'+pole,'C02-C'),('Y22-S-'+pole,'C02-S2')])
    return out
def replace(g):return {}
if __name__=='__main__':
    import sys
    if len(sys.argv)==1 or 'bracket'in sys.argv:main()
    if 'write'in sys.argv or 'check'in sys.argv:design(sys.modules[__name__],'write'in sys.argv)
