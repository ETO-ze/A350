"""A13 / K19Y. Shoulder breakout on frame 1. All routing knots in G1."""
import numpy as np
from .geometry import offset,rx,rz,move,cyl,rect,join,Part,cut,valid,props,YP
from .tap_base import TOP,RED,save
from .tap_body import seat,standard,drivers,inspect,common,print_part,coupon
from .strand_path import carrying
from .strand_shell import Rigid,bodies
from .export import export_step
from a350.kinematics import frames
from a350.vision import write
P=TOP/'Y12'
T=offset(-16.3,-135.65,170.2)@rz(180.)@rx(-90.)
F=frames(carrying())[1]
LOC=offset(21.,-115.,166.)
def original():
    solid=cut(rect(-139.,-91.,0.,10.,2.,0.,17.),
            move(cyl(13.6,-1.,11.,-115.,0.),offset(y=10.)@YP))
    a=Part('K19','随动支座上盖',solid,'PA12',RED,'SLS')
    a.drill([(-134.,5.),(-96.,5.)],4.5)
    return move(a.solid,offset(26.,0.,166.)@rz(90.))
def bracket():
    # A short tee-section reaches behind the draw-out. The arm bridges over
    # the H conductor, clear of both captive nut pockets and the M4 tool.
    saddle=move(seat(),T)
    root=original()
    rib=rect(-12.75,16.7,-135.35,-129.85,.48,178.35,180.85)
    web=rect(-12.75,16.7,-133.80,-131.55,.35,174.65,182.30)
    flange=rect(9.0,16.95,-137.9,-129.75,.7,174.65,182.30)
    raw=join(root,flange,rib,web,saddle)
    assert valid(raw)
    return Part('K19Y','肩部分接支座与随动夹盖',move(raw,np.linalg.inv(LOC)),'PA12',RED,'SLS',
                '替换 K19，原两根 M4×25 与 A13 保留。配 K17Z。')
def placed():
    part=bracket()
    return [(part.code,move(part.solid,F@LOC),RED),*standard('Y12',F@T)]
def main():
    P.mkdir(exist_ok=True,parents=True)
    a=bracket()
    step,rec=print_part(a,P)
    print(step,flush=True)
    things=placed()
    items=[Rigid(k,k,s)for k,s,_ in things]
    site=bodies();old,=[s for s in site if s.tag=='K19']
    v=props(old.shape)[0]
    assert abs(common(items[0].shape,old.shape)-v)<.00001
    site.remove(old)
    stats=inspect(items,site,tools(),P)
    print(stats,flush=True)
    report=export_step(things,P/'Y12-Cradle.step')
    save('CradleStep','name instances solids CAD_mm3 STEP_mm3 status',[rec,report],P)
    save('Printed','零件 X1 Y1 Z1 X2 Y2 Z2 实体_mm3 估重_g STL面数 STL_mm3',[step],P)
    write(P/'Cradle.json',dict(instead='K19',same_mounting_volume_mm3=round(v,5),
          added_PA12_g=round((a.data[0]-v)*.00102,4),local_to_G1=LOC.tolist(),
          cap_in_G1=T.round(8).tolist(),centres_G1_mm={p:coupon(T,p)[:3,3].round(8).tolist()for p in 'HL'},
          G1_to_W01=F.round(11).tolist(),tools='two M3, D6 x 85 in -Y. Two M4, D7 x 85 in +Z.',**stats))
def label(name):return 'M2-'+name

GROUP='G1'
MIN_POWER=24.
MIN_PAIR=24.
REMOVED=('K19',)
def single(k):return 1.00 if k.startswith('Y12-S-')else 1.20
def bus(k):
    assert k=='C01-S2'
    return 2.10
def tools():
    tools=list(drivers('Y12',F@T))
    for i,y in enumerate([-134.,-96.],1):
        tools.append(Rigid('K19Y-bit-'+str(i),'D7',move(cyl(3.5,187.,272.,21.,y),F)))
    return tools
def outlet(k):
    d=k=='C01-S2'
    p=(-44.,-48.3,200.89)if d else(-44.45,-54.3,187.09)
    return F[:3,:3]@p+F[:3,3],F[:3,1],'M2D'if d else'M2V',2.15 if d else 3.25
def joins():
    out=[('AX-03','M2-AX-03'),('AX-04','M2-AX-04')]
    for pole in 'HL':
        out.extend([('C01-B','Y12-A-'+pole),('Y12-B-'+pole,'C01-C'),('Y12-S-'+pole,'C01-S2')])
    return out
def replace(g):
    from .tap_paths import trim,chain
    return {'AX-03':trim(g['AX-03'],0,124),'AX-04':trim(g['AX-04'],0,124),
            'C01-B':trim(g['C01-B'],0,116),'C01-C':chain(trim(g['C01-B'],129),g['C01-C'])}

if __name__=='__main__':
    import sys
    from .tap_paths import design
    if len(sys.argv)==1 or 'bracket'in sys.argv:main()
    if 'write'in sys.argv or 'check'in sys.argv:design(sys.modules[__name__],'write'in sys.argv)
