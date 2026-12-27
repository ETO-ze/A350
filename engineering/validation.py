"""Check shop geometry, coaxiality, thread length and static solid intersections."""
import csv,sys
from itertools import combinations
from pathlib import Path
import numpy as np
from .geometry import *
from a350 import spec as s
from a350.kinematics import frames,ik_vertical,offset,vertical

def state(q=None,tool="none",jaw=0.,pickup=None,**kw):
    if q is None:q=ik_vertical(s.PARK)
    F={str(i):a for i,a in enumerate(frames(q))}
    for k,p in s.DOCKS.items():
        F[k]=F["6"] if tool==k else vertical(p)
    for i,sign in [("L",-1),("R",1)]:
        F[i]=F["T1"]@offset(x=sign*jaw)
    for k,p in s.PICK.items():
        F["load"+k]=offset(*p)
    return F

def bolt_check(A,F,allowed_exit=None):
    checks=[]
    for b in A.screws:
        a=A.items[b["id"]]
        t=A.items[b["target"]]
        L=np.linalg.inv(t.world(F)) @ a.world(F)
        pop=L[:3,3]-L[:3,2]*b["grip"]
        rec=[]
        for k,h in enumerate(t.part.holes,1):
            if h.tap!=b["m"]:continue
            if np.dot(h.normal,L[:3,2])<.999999:continue
            delta=pop-h.p
            rec.append((np.linalg.norm(delta),k,h.depth))
        if not rec:raise ValueError(("receiver",b["id"],t.name,pop,L[:3,2]))
        err,k,depth=min(rec)
        over=(allowed_exit if allowed_exit is not None else getattr(A,'allowed_exit',{})).get(t.name,0.)
        if over and not t.part.holes[k-1].through:raise ValueError('blind thread cannot project')
        if err>.025 or b["engagement"]>depth+over+.0001:
            raise ValueError((b["id"],t.name,k,err,depth,b,pop))
        row={**b,"receiving_hole":k,"axis_delta_mm":round(err,6)}
        if hasattr(A,'allowed_exit'):
            row["projection_mm"]=round(max(b['engagement']-depth,0.),5)
            row["engagement"]=min(b['engagement'],depth)
            row["max_depth"]=min(depth,b["max_depth"]) if b['max_depth'] else depth
        checks.append(row)
    return checks

def overlap(A,F,min_volume=.001,fixed=True,groups=None,verbose=True):
    """Exact common volume on nominal solid models. Touching planes are permitted."""
    objects=[]
    for name,a in A.items.items():
        if groups and a.group not in groups: continue
        w=a.world(F)
        p=move(a.part.solid,w)
        bb=bbox(p)
        objects.append((name,a.group,p,bb))
    problems=[];n=0
    for (u,gu,pu,bu),(v,gv,pv,bv) in combinations(objects,2):
        if not fixed and gu==gv:continue
        if np.any((bu[1]-bv[0])<1e-5) or np.any((bv[1]-bu[0])<1e-5):continue
        n+=1
        alg=BRepAlgoAPI_Common(pu,pv)
        if not alg.IsDone():raise ValueError("boolean failed "+u+" "+v)
        inter=alg.Shape()
        vol=abs(props(inter)[0])
        if vol>min_volume:
            problems.append((u,v,round(vol,5)))
            if verbose:print(u,v,round(vol,5),"mm3",flush=True)
    if verbose:print(f"Checked {len(objects)} shapes, {n} BRep pairs, {len(problems)} interferences",flush=True)
    return problems

def internal(A):
    failures=[]
    for p in A.parts.values():
        if not p.custom:continue
        sh=p.raw;v=props(sh)[0]
        for i,h in enumerate(p.holes,1):
            out=cut(sh,h.shape())
            vnew=props(out)[0]
            vmin=math.pi/4*(h.diameter**2*(h.depth-h.cb_depth)+h.cb**2*h.cb_depth)
            if abs(v-vnew-vmin)>max(.005,vmin*.0005):
                failures.append((p.code,i,round(v-vnew,3),round(vmin,3)))
            sh=out;v=vnew
        _=p.data
    return failures
if __name__=="__main__":
    from .arm import build
    a=build();F=state()
    try:print("bolts",len(bolt_check(a,F)),flush=True)
    except Exception as e:print(e,flush=True)
    print("drilling volume",internal(a)[:20],flush=True)
    result=overlap(a,F)
    sys.exit(bool(result))
