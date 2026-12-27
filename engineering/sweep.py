"""Collision checks for every planned configuration using the actual CAD tessellation.

Surface crossings are tested with FCL. Independent CAD-volume tests cover
the assembled bodies and the seated contact states. Intended contact pairs are
split out *by individual part*, never by deleting an entire moving link.
"""
from collections import defaultdict
from itertools import combinations
import json,sys,time
import numpy as np
import fcl
from .station import build_station
from .export import triangles
from .validation import overlap,bolt_check,internal
from a350.job import Job,DT
from a350 import spec as s

CONTACT=set()
def permit(a,b):
    CONTACT.add(tuple(sorted((a,b))))
for k in ["T1","T2"]:
    for n in range(2):
        permit(f"{k}-pin{n}",k+"1")
        permit(f"Nest-{k}-{n+1}","P01" if k=="T1" else "P03")
    permit("QC-M",k+"-QC")
    for u in range(1,5):permit(f"QC-M.{u}",k+"-QC")
for hand in ["L","R"]:
    permit("MH16","slide-"+hand)
    permit("hook-"+hand,"P02")
for n in (1,2):
    permit("pad-"+str(n),"P03")
SPLIT={v for pair in CONTACT for v in pair}

def build_bvh(A):
    library={};allshapes=defaultdict(list)
    for name,i in A.items.items():
        if i.part.code not in library:library[i.part.code]=triangles(i.part.solid,.028,.185)
        vs,fs=library[i.part.code]
        pts=vs.astype(np.float64)@i.T[:3,:3].T+i.T[:3,3]
        allshapes[(i.group,name if name in SPLIT else "")].append((name,pts,fs))
    out=[]
    for (g,label),shapes in allshapes.items():
        vs=[];fs=[];n=0;indices=[]
        for name,p,f in shapes:
            vs.append(p);fs.append(f+n);n+=len(p)
            indices.extend([name]*len(f))
        p=np.concatenate(vs);f=np.concatenate(fs)
        b=fcl.BVHModel()
        b.beginModel(len(f),len(p));b.addSubModel(p,f);b.endModel()
        lo=p.min(axis=0);hi=p.max(axis=0)
        out.append((g,label,b,indices,(lo+hi)*.5,(hi-lo)*.5))
    return out

def sweep(A,j,step=1,*,first_only=False):
    group=build_bvh(A)
    shapes=[fcl.CollisionObject(a[2]) for a in group]
    labels=[a[1] for a in group];gs=[a[0] for a in group]
    center=np.array([a[4] for a in group])
    half=np.array([a[5] for a in group])
    pairs=[(u,v)for u,v in combinations(range(len(gs)),2)if gs[u]!=gs[v]]
    ui,vi=np.array(pairs).T
    intended=[tuple(sorted((labels[i],labels[k]))) in CONTACT for i,k in pairs]
    last={};narrow=0;contacts=set();cross={};ticks=0
    for snap in j.frames[::step]:
        F=snap.group_frames(j.pick,j.drop,j.angles)
        M=np.asarray([F[u] for u in gs])
        c=np.einsum("ijk,ik->ij",M[:,:3,:3],center)+M[:,:3,3]
        r=np.einsum("ijk,ik->ij",abs(M[:,:3,:3]),half)
        gap=abs(c[ui]-c[vi])-r[ui]-r[vi]
        candidates=np.flatnonzero(np.all(gap<1e-6,axis=1))
        moved=set()
        for idx in candidates:
            i,k=pairs[idx]
            loc=M[i,:3,:3].T@(M[k,:3]-np.column_stack((np.zeros((3,3)),M[i,:3,3])))
            key=np.rint(loc*1e7).astype(np.int64).tobytes()
            if last.get(idx)==key:continue
            last[idx]=key
            for a in [i,k]:
                if a not in moved:
                    shapes[a].setTransform(fcl.Transform(M[a,:3,:3],M[a,:3,3]))
                    moved.add(a)
            narrow+=1
            result=fcl.CollisionResult()
            hits=fcl.collide(shapes[i],shapes[k],fcl.CollisionRequest(enable_contact=True,num_max_contacts=2),result)
            if not hits:continue
            for contact in result.contacts:
                u,v=group[i][3][contact.b1],group[k][3][contact.b2]
                z=" / ".join(sorted((u,v)))
                if intended[idx]:
                    contacts.add(z)
                    continue
                if z not in cross:
                    cross[z]=[snap.tick,snap.tick,snap.action]
                    print("check",snap.tick,snap.action,z,flush=True)
                cross[z][1]=snap.tick
            if first_only and cross:raise ValueError(cross)
        ticks+=1
    return {"timestep_s":DT*step,"sample_count":ticks,"triangles":sum(len(u[3]) for u in group),
         "groups":len(group),"narrow_phase":narrow,"accepted_interfaces":sorted(contacts),
         "other_contacts":cross}

def run(step=1):
    t=time.perf_counter()
    A=build_station();j=Job()
    report=sweep(A,j,step)
    print(json.dumps(report,ensure_ascii=False)[:900],round(time.perf_counter()-t,2),"s")
    dest=s.ROOT/"verification" if step==1 else s.ROOT/"build"
    dest.mkdir(exist_ok=True,parents=True)
    (dest/"sweep.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    if report["other_contacts"]:raise ValueError("Investigate contact pairs above")

if __name__=="__main__":run(int(sys.argv[1]) if len(sys.argv)>1 else 1)
