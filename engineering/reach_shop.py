"""W01E optional hole set and moved nest. No duplicate station or hardware."""
from types import SimpleNamespace
import math
import ezdxf
import numpy as np
from .reach_motion import D,HOLES,refit,nominal,build_station,Reach,PICK,s
from .pcb_carrier import change
from .validation import internal,bolt_check
from .wrist_parts import contacts,distance
from .geometry import move,bbox,props
from .export import export_step,writecsv
from a350.vision import write

def plate(p):
    hp=[]
    change=p.holes[-4:]
    for j,h in enumerate(p.holes,1):
        assert h.normal in ((0.,0.,1.),(0.,0.,-1.))
        hp.append([j,'R350' if j>len(p.holes)-4 else 'W01',*np.round(h.p,5),'+Z' if h.normal[2]>0 else '-Z',
                 h.diameter,h.depth,h.tap,h.cb,h.cb_depth,h.note])
    writecsv(D/'Holes.csv','index set X_mm Y_mm Z_mm entry drill_mm depth_mm tap_M cbore_mm cbdepth_mm purpose'.split(),hp)
    doc=ezdxf.new('R2013',units=ezdxf.units.MM)
    doc.layers.add('R350-4xM4',color=1)
    for h in change:
        assert h.tap==4 and h.through and h.diameter==3.3
        doc.modelspace().add_circle(h.p[:2],h.diameter/2,dxfattribs={'layer':'R350-4xM4'})
    doc.saveas(D/'W01E-extra.dxf')
    a=ezdxf.readfile(D/'W01E-extra.dxf')
    assert not a.audit().errors and a.units==ezdxf.units.MM
    assert [(tuple(w.dxf.center)[:2],w.dxf.radius)for w in a.modelspace().query('CIRCLE')]==[(q,1.65)for q in HOLES]
    g=[]
    for i,h in enumerate(change):
        for j,q in enumerate(p.holes):
            if q is h:continue
            land=math.dist(q.p[:2],h.p[:2])-.5*(max(q.cb,q.diameter,q.tap)+4.)
            g.append([round(land,3),i+1,j+1])
    assert min(g)[0]>10
    rr=export_step([('W01E',p.solid,p.color)],D/'W01E.step')
    writecsv(D/'StepReadback.csv','file items solids CAD_mm3 STEP_mm3 status'.split(),[rr])
    return min(g)

def fit(a,j,base):
    F=j.frames[0].group_frames(j.pick,j.drop,j.angles)
    original=props(a.items['W01'].part.solid)[0]
    changed=refit(a)
    p=a.items['W01'].part
    if base:assert not internal(SimpleNamespace(parts={p.code:p}))
    removed=original-props(p.solid)[0]
    assert abs(removed-4*math.pi*(3.30/2)**2*16)<.002
    receivers=bolt_check(a,F)
    pins=[r for r in receivers if r['id']in changed]
    assert len(pins)==4
    assert len({b['receiving_hole']for b in pins})==4
    assert min(b['receiving_hole']for b in pins)==len(p.holes)-3
    loaded=[];fixed=[]
    for name,i in a.items.items():
        # Check mating at the relocated nest with the actual board stack.
        if i.group not in ('0','loadT1'):continue
        m=move(i.part.solid,i.world(F))
        if name in changed or i.group=='loadT1':loaded.append((name,m))
        else:fixed.append((name,m))
    bad=contacts(loaded,fixed)
    for n in range(len(loaded)):bad.extend(contacts([loaded[n]],loaded[n+1:]))
    assert not bad,bad
    own=dict(loaded)
    m=own['Nest-T1-1']
    adj=[]
    for name,r in fixed:
        b,c=bbox(m);e,f=bbox(r)
        bound=max(np.maximum(b-f,e-c))
        if name!='W01'and bound<35.:
            adj.append([round(distance(m,r),5),name])
    assert min(adj)[0]>4.,min(adj)
    details=dict(holes=len(p.holes),removed_mm3=round(removed,5),screws=pins,new_parts=0,
                 nearest_separate=sorted(adj)[:5],moved=changed,loaded_vs_fixed_contacts=bad)
    if base:details['min_land_mm_local_receiving_pair']=plate(p)
    return details
def main():
    D.mkdir(exist_ok=True,parents=True)
    j=Reach()
    out={}
    for name in ('W11','S2','FIO'):
        a=build_station()
        if name!='W11':a=change(a,name)
        a=nominal(a)
        out[name]=fit(a,j,name=='W11')
        print(name,out[name]['nearest_separate'],flush=True)
        del a
    # Check axial seating of both nest options. The moved pocket and the
    # corresponding handle frame are centred, with no yaw correction.
    b=1.e9
    for t in j.frames:
        L=t.group_frames(j.pick,j.drop,j.angles)['loadT1']
        assert np.allclose(L[:3,:3],np.eye(3))
        g=L[2,3]-40.
        if g<3.:assert min(math.dist(L[:2,3],v[:2]) for v in (PICK,s.DROP['T1']))<1.e-6
        b=min(b,g)
    assert abs(b)<1.e-5
    write(D/'Install.json',dict(centre=PICK,radius=math.hypot(*PICK[:2]),fixture=out))
if __name__=='__main__':main()
