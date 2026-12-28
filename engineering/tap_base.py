"""K17Y fixed cradle. Local origin = mounting centre of K17-2, on W01.
Cable parts stay in station coordinates. Units mm. No order-specific seals.
"""
from .geometry import *
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
from OCP.gp import gp_Ax2,gp_Dir,gp_Pnt
from .export import export_stl,export_step,writecsv,silent
from a350.spec import ROOT
from a350.vision import write
from itertools import combinations
TOP=ROOT/'wiring'/'Taps'
P=TOP/'Y11'
RED="9B1B34"
MOUNT=(-83.,-117.,0.)
O=offset(*MOUNT)
HUB=34.;MID=1.7;SPLIT=40.25
BAY=(MID-3.4,MID+3.4)
WAYS={'H':(HUB-2.4,BAY[0],SPLIT),'L':(HUB+2.4,BAY[1],SPLIT)}
BOLTS=(-16.5,16.5)
KEY_Y=-10.25;KEY_H=3.60;KEY_R=1.4;RELIEF=1.75
RACE=2.95
LID=SPLIT+4.4
BASE=33.
FLOOR=34.8
WASH=.55
def save(name,head,rows,here=P):
    writecsv(here/(name+'.csv'),head.split(),rows)

def hexagon(AF,x,y,a,b):
    pts=circle(AF/np.sqrt(3.),6,30.,x,y)
    return path(pts[0],pts[1:],a,b)
def parts():
    # Preserve the K17 gate, the 26 mm opening, foot and full-length holes.
    hole=move(cyl(13.,-10.,10.),offset(z=56.)@ry(90))
    body=cut(rect(-8.,8.,-24.,24.,3.,0.,56.),hole,
             move(rect(-12.,12.,7.,36.,6.,-10.,10.),XP))
    low=rect(30.,38.,-21.,21.,2.7,BASE,SPLIT)
    high=rect(30.,38.,-21.,21.,2.7,SPLIT,LID)
    shelf=move(path((7.8,36.1),[(8.,36.1),(8.,33.95),(30.25,33.95),
        (30.25,36.75),(16.,36.75),(11.,38.6),(7.8,38.6)],-14.8,14.8),YP)
    # Two cheeks meet the solid columns flanking the side window.
    ribs=[]
    for sign in (-1.,1.):
        lo,hi=sorted([sign*12.15,sign*14.8])
        ribs.append(move(path((7.75,18.),[(30.35,33.8),(30.35,37.),(7.75,37.)],-hi,-lo),YP))
    body=join(body,shelf,*ribs,low)
    assert RACE*2+.85<=BAY[1]-BAY[0]
    for y in BAY:
        # The two half bores meet exactly at SPLIT.
        relief=move(cyl(RACE,27.8,39.5),offset(y=y,z=SPLIT)@XP)
        body=cut(body,relief);high=cut(high,relief)
    for y in BOLTS:
        body=cut(body,cyl(1.7,31.,42.,HUB,y),hexagon(5.85,HUB,y,32.8,FLOOR))
        high=cut(high,cyl(1.7,40.,47.,HUB,y))
    # The groove centres are not symmetric about the mounting holes.
    # Stop a reversed lid above both splice envelopes, before any clamping.
    stem=cyl(KEY_R,SPLIT-.5,SPLIT+KEY_H-.45,HUB,KEY_Y)
    ax=gp_Ax2(gp_Pnt(HUB,KEY_Y,SPLIT+KEY_H-.45),gp_Dir(0.,0.,1.))
    point=BRepPrimAPI_MakeCone(ax,KEY_R,KEY_R-.45,.45).Shape()
    body=join(body,stem,point)
    high=cut(high,cyl(RELIEF,SPLIT-.5,LID+.5,HUB,KEY_Y))
    a=Part('K17Y','底座入线架下座，带 Y11 双槽',body,'PA12',GRAPHITE,'SLS',
           '替换 K17-2。支座座面、上盖和螺柱不移动。精整槽口。')
    a.drill([(0.,-19.),(0.,19.)],4.6)
    b=Part('K17Z','Y11 两极分接上盖',high,'PA12',RED,'SLS',
           '分型面向下。H 槽在负 Y 侧，L 槽在正 Y 侧。')
    return a,b

def reference():
    # Visible volumes for the locked nut, washer, full shank and socket.
    f=socket(3,16)
    head=join(f.solid,cyl(1.50,-16.,.02))
    nut=cut(hexagon(5.5,0.,0.,-4.,0.),cyl(1.515,-4.1,.1))
    for j,y in enumerate(BOLTS,1):
        for name,s,z,c in [('Y11-M3',head,LID+WASH,EDGE),('Y11-N3',nut,FLOOR,EDGE),
                    ('Y11-W3',tube(3.5,1.6,0.,WASH),LID,STEEL)]:
            yield f'{name}-{j}',move(s,O@offset(HUB,y,z)),c
    for pole,v in WAYS.items():
        yield 'Y11-'+pole,move(cyl(2.65,-7.,7.),O@offset(*v)@XP),BRASS if pole=='H'else BLUE
def components():
    a,b=parts()
    return [(i.code,move(i.solid,O),i.color) for i in (a,b)]+list(reference())
def measure():
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from .strand_shell import bodies,dist_box
    from .geometry import op
    silent()
    A=bodies()
    old,=[s for s in A if s.tag=='K17-2']
    parts3=components()
    a,b=parts3[0][1],parts3[1][1]
    # An identical seated volume below the new shelf rules out a shifted clamp.
    common=props(op(BRepAlgoAPI_Common,old.shape,a))[0]
    shared=props(old.shape)[0]
    assert abs(common-shared)<.001
    def dist(s,t):
        m=BRepExtrema_DistShapeShape(s,t)
        assert m.IsDone()
        return m.Value()
    close=[]
    def compare(i,s,k,t):
        if dist_box(*bbox(s),*bbox(t))>=3.:return
        d=dist(s,t)
        if d<3.:
            v=0.
            if d<.0001:
                v=props(op(BRepAlgoAPI_Common,s,t))[0]
                assert abs(v)<.0001,(i,k,d,v)
            close.append([i,k,round(d,6),round(v,7)])
    # New rigid-to-rigid pairs. Include the existing cap and mounting bolts.
    for (k,s,_),(j,t,_)in combinations(parts3,2):compare(k,s,j,t)
    for k,s,_ in parts3:
        lo,hi=bbox(s)
        for r in A:
            if r.tag!='K17-2' and dist_box(lo,hi,r.lo,r.hi)<3.:
                compare(k,s,r.tag,r.shape)
    # Projection of a 6 mm tool along the socket axes, 85 mm above the heads.
    for j,y in enumerate(BOLTS,1):
        reach=cyl(3.,LID+WASH+3.,LID+WASH+88.,MOUNT[0]+HUB,MOUNT[1]+y)
        tool_min,tool_max=bbox(reach)
        for r in A:
            if r.tag!='K17-2'and dist_box(tool_min,tool_max,r.lo,r.hi)<3.:
                assert dist(reach,r.shape)>.9,r.tag
    # Try 180 deg. The two screw axes would still mate. The key must
    # hit a flat face while the sleeves still have a positive air gap.
    centre=offset(x=MOUNT[0]+HUB,y=MOUNT[1])
    wrong=move(b,centre@rz(180.)@np.linalg.inv(centre))
    count=0
    for lift in (0.,KEY_H-.10,KEY_H,KEY_H+.20):
        pose=move(wrong,offset(z=lift))
        volume=props(op(BRepAlgoAPI_Common,a,pose))[0]
        if lift<KEY_H:assert volume>.1,(lift,volume)
        else:
            assert abs(volume)<.0001 and abs(dist(a,pose)-(lift-KEY_H))<.00001
            count+=1
        if lift==KEY_H:
            assert min(dist(pose,s)for k,s,_ in parts3 if k in ('Y11-H','Y11-L'))>=.949
    assert count==2
    return close,shared
def main():
    P.mkdir(parents=True,exist_ok=True)
    step=[];printout=[]
    for f in parts():
        p=P/(f.code+'.step')
        step.append(export_step([(f.code,f.solid,f.color)],p))
        n,v=export_stl(f,p.with_suffix('.stl'))
        printout.append([f.code,*bbox(f.solid).ravel(),round(f.data[0],3),round(f.data[-1]*1000,3),n,round(v,3)])
        print('made',printout[-1],flush=True)
    step.append(export_step(components(),P/'Y11-Cradle.step'))
    close,shared=measure()
    save('CradleStep','name instances solids CAD_mm3 STEP_mm3 status',step)
    save('ClearRigid','物项A 物项B 距离_mm 共体积_mm3',close)
    save('Printed','零件 X1 Y1 Z1 X2 Y2 Z2 实体_mm3 估重_g STL面数 STL_mm3',printout)
    write(P/'Cradle.json',dict(origin_mm=MOUNT,in_place_of='K17-2',K17_contained_mm3=round(shared,4),
        key_mm=dict(x=HUB,y=KEY_Y,diameter=KEY_R*2,height=KEY_H,lid_hole=RELIEF*2),
        reversed_lid_stop_mm=KEY_H,reversed_nominal_gap_mm=round(KEY_H-2.65,3),
        slot_dim_mm=[5.90,8.],slot_pitch_mm=6.8,axis_offset_mm=4.8,dia_max_mm=5.30,
        fasteners='M3x16 + 3.2/7 x 0.55 + 5.5 AF x 4 lock nut',stations=2,
        nominal_protrusion_mm=round(FLOOR-4.-(LID+WASH-16.),3),
        pairs_against_fixed=5110,internal_pairs=45,
        tool_check='6 mm diameter over 85 mm above each socket head, reference position.',
        limits='Two 5.30 x 14 mm splice envelopes only. No measured crimp, liner or adhesive. Thread and nylon insert omitted.'))
    print('PASS',len(close),shared)
if __name__=='__main__':main()
