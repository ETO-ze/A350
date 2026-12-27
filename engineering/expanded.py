"""External clearance of T1 over its full jaw stroke for every trajectory.

Use a solid prism in the tool frame covering both hook fingers, shims,
slides and screw heads at every permitted opening. Check the two handles
and the jaw/body interface separately with engineering.grip. All the other
attachments, including the tool plates, remain in the external test.
"""
import json,sys,time
from collections import defaultdict
import fcl
import numpy as np
from a350.dress import apply,routes
from a350.vision import write
from a350.job import Job
from a350 import spec as s
from .production_paths import TESTS
from .b99_motion import union
from .balance_motion import bounds
from .station import build_station
from .grip import G
from .dress_test import bvh,geometry

# Tool axes. In shoulder coordinates this is +/-21 by +/-5.01,
# from Z=-4.01 to Z=31.71. The widest head is at 16.45+4.45+0.04.
HALF=np.array([21.,17.86,5.01])
CENTER=np.array([0.,s.TCP['T1']-13.85,0.])
def make():
    B=union()
    P=build_station();bounds(P)
    P.items={k:i for k,i in P.items.items()if i.group=='loadT1' or k.startswith('Nest-T1-')}
    added=geometry(P);del P
    for k,a in B.items.items():
        if a.group in ('L','R'):
            from .geometry import move,bbox
            lo,hi=bbox(move(a.part.solid,a.T))
            shift=np.array([4.49,0.,0.])
            assert (np.maximum(abs(lo-CENTER),abs(hi-CENTER))+shift<=HALF).all(),k
    g=geometry(B)
    for k,v in added.items():g[k].extend(v)
    out={};n=0
    for k,v in g.items():
        if k in ('L','R'):continue
        kept=[t for t in v if t[0]not in ('MH16','P02')]
        if not kept:continue
        out[k]=bvh(kept);n+=len(kept)
    print('External envelope',n,'pieces',list(out),flush=True)
    return out,n
def air_gap(f,F,jaw_center):
    # Circumscribed polygon radius also bounds all triangles between rings.
    # Enclose each centreline segment in its own AABB and expand by that radius.
    h=np.abs(F['T1'][:3,:3])@HALF
    bundle=routes(f.q,F,n=9)
    assert len(bundle)==29
    p=[];margin=[];keys=[]
    for k,path in bundle.items():
        pts=apply(F[path.frame],path.p)
        p.append(pts)
        margin.extend([path.radius/np.cos(np.pi/12)]*(len(pts)-1)+[-1.e8])
        keys.extend([k]*len(pts))
    u=np.vstack(p)-jaw_center
    d=np.maximum(np.minimum(u[:-1],u[1:]),-np.maximum(u[:-1],u[1:]))-h
    sep=d.max(axis=1)-np.asarray(margin[:-1])
    t=int(sep.argmin())
    if sep[t]<=0:raise ValueError(('segment box unresolved',f.tick,keys[t],sep[t]))
    return float(sep[t]),keys[t]
def run(j,g):
    jaw=fcl.CollisionObject(fcl.Box(*(HALF*2)))
    last={};checked=0;last_q=None;air=0;best=(1.e5,'',0)
    for f in j.frames:
        F=f.group_frames(j.pick,j.drop,j.angles)
        T=F['T1'];R=T[:3,:3];c=apply(T,CENTER)
        jaw.setTransform(fcl.Transform(R,c))
        for k,(obj,keys)in g.items():
            H=F[k]
            rel=(R.T@(H[:3,3]-c)).tobytes()+(R.T@H[:3,:3]).tobytes()
            if last.get(k)==rel:continue
            last[k]=rel
            obj.setTransform(fcl.Transform(H[:3,:3],H[:3,3]))
            result=fcl.CollisionResult()
            hit=fcl.collide(jaw,obj,fcl.CollisionRequest(enable_contact=True,num_max_contacts=4),result)
            checked+=1
            if hit:
                raise ValueError(('external interference',f.tick,f.action,k,[(p.b1,p.b2,keys[max(p.b1,p.b2)]) for p in result.contacts]))
        key=(f.q,f.tool,T.tobytes(),F['T2'].tobytes())
        if key!=last_q:
            best=min(best,(*air_gap(f,F,c),f.tick))
            air+=1;last_q=key
        if f.tick%2000==0:print('sample',f.tick,checked,round(best[0],3),flush=True)
    return dict(poses=len(j.frames),rigid_group_checks=checked,route_poses=air,
        min_route_box_gap_mm=round(best[0],4),path=best[1],tick=best[2],other_hits=[])
def main():
    folder=s.ROOT/'build'/'jaw-clearance'
    folder.mkdir(exist_ok=True,parents=True)
    g,n=make();data=[]
    for i,case in enumerate([*TESTS,None]):
        path=folder/f'case-{i}.json'
        if '--resume'in sys.argv and path.is_file():
            data.append(json.loads(path.read_text(encoding='utf8')))
            continue
        j=case.job(controller_scale=2)if case else Job()
        t=time.perf_counter()
        r=run(j,g)
        r.update(program=case.index if case else 'film',correction=case.values if case else None)
        print(i,round(time.perf_counter()-t,2),r,flush=True)
        write(path,r);data.append(r)
    assert sum(k['poses']for k in data)==71481
    write(G/'Travel.json',dict(note='Both jaws combined, filled box covering the full stroke at each 10 ms pose. Nominal external rigid triangles and circumscribed twelve-sided cable segment bounds. P02, PB3 and MH16 checked separately in Fit.json. No compliance, stopping or intersample motion.',
          external_instances_including_alternatives=n,half_mm=HALF.tolist(),center_mm=CENTER.tolist(),runs=data))
if __name__=='__main__':main()
