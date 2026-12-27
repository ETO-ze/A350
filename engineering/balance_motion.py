"""Guard both rows of optional counterplates with the largest rectangular envelopes.

Nominal P1 box and fasteners stay in the sweep. Although the P14 test bars
substitute for the box, a union encloses all seven alternatives. Within-load
interfaces are checked on each actual alternative in engineering.cal_block.
"""
from .cal_block import *
from .station import build_station
from .production_paths import TESTS,sweep,check,geometry
from a350.job import Job
from .sight import cast,bvh,tube,layout,poses
from .validation import state
from a350 import spec as s
from a350.dress import apply,routes
import sys,time

def bounds(A):
    pts=[]
    for label in VARIANTS:
        b=variant(A,label)
        for i in b.items.values():
            if i.name in A.items:continue
            limits=bbox(move(i.part.solid,i.T))
            if i.T[1,3]<0:limits[:,1]=(-limits[::-1,1]).copy()
            assert np.all(limits[0]>=[-36.0001,16.9999,-26.0001]),(label,i.name,limits)
            assert np.all(limits[1]<=[36.0001,29.0001,7.0001]),(label,i.name,limits)
            pts.append(limits)
    p=Part('Envelope-rows','平衡片和试重包络',box(-36,36,-6.,6.,-26.,7.),'包络',STEEL,'检验','非物料',0.)
    for y in (-23.,23.):A.put(p,'loadT1',offset(y=y),f'Row-{y:+g}')
    print('Enclosed',len(pts),'instances',flush=True)
    return len(pts)
def view(parts,route_fn=routes):
    F=state();snap=Job().frames[0]
    assert all(np.allclose(F[k],v)for k,v in snap.group_frames().items())
    dress=route_fn(snap.q,F)
    report=[]
    for after in (False,True):
        if after:
            for k in s.DROP:F['load'+k]=offset(*s.DROP[k])
        shapes=[]
        for g,v in parts.items():
            for k,points,f in v:
                if k!='OPT':shapes.append((k,apply(F[g],points),f))
        for k,c in dress.items():
            p,f=tube(c.p,c.radius)
            shapes.append((k,apply(F[c.frame],p),f))
        obj,names=bvh(shapes)
        tags=layout(poses(s.DROP if after else s.PICK),after)
        for eye in ([0.,230.,750.],[2.,229.,750.]):
            r=cast(obj,names,tags,after,eye);r.update(pupil=eye)
            report.append(r)
        del obj,names,shapes
    print('Casts',sum(r['casts']for r in report),[r['blocked']for r in report],flush=True)
    assert not any(r['blocked']for r in report)
    return report
def main():
    store=s.ROOT/'build'/'balance-motion-r1'
    store.mkdir(exist_ok=True,parents=True)
    A=build_station();n=bounds(A);g=geometry(A)
    report=view(g)
    out=[]
    for i,case in enumerate([*TESTS,None]):
        file=store/f'case-{i}.json'
        if '--resume'in sys.argv and file.is_file():
            out.append(json.loads(file.read_text(encoding='utf8')))
            continue
        j=case.job(controller_scale=2)if case else Job()
        t=time.perf_counter()
        print('Start',i,len(j.frames),flush=True)
        r=sweep(A,j)
        print('Rigid',round(time.perf_counter()-t,1),r,flush=True)
        assert not r['other_contacts']
        d=check(1,parts=g,job=j)
        assert not d
        r.update(dress=d,program=case.index if case else 'film',correction=case.values if case else None)
        write(file,r);out.append(r)
    assert sum(r['sample_count']for r in out)==71481
    write(D/'Motion.json',dict(note='P1 with original P11 box plus two 72 x 12 x 33 keep-in volumes at (0,+/-23,-9.5) in loadT1. Seven alternatives, held frames rigid. R1 finish, T13 fitted to nominal closed position. 10 ms discrete checks. Open stroke tolerances evaluated separately at the handle.',inside=n,visibility=report,runs=out))
if __name__=='__main__':main()
