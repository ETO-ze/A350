"""Q1-C incremental sweep. Replace P6 and eight branch envelopes.

All ten new runs are rigid with J6. Check vs every other moving/stationary
group in G6, and separately vs all earlier services, camera and T1 tails.
Use OCP in fan_step for same-group solids and fan_geometry for local pairs.
"""
import sys,time,hashlib,json
from functools import lru_cache
import numpy as np
from scipy.spatial import cKDTree
from a350 import fan,flex,reach
from a350.vision import write
from a350.kinematics import frames
from .dress_test import apply,bvh,tube,fcl
from .wrist_motion import combine,SEQ,Job,TMP,s
from .reach_motion import combined,signature
from .fan_geometry import D,dense
from .flex_pack import save

def verify_id():
    return hashlib.sha256(signature().encode()+b''.join((s.ROOT/k).read_bytes()for k in
            ('a350/fan.py','engineering/fan_motion.py','engineering/fan_geometry.py',
             'wiring/Wrist/Sections.csv','wiring/Wrist/Reclock.csv','wiring/Wrist/FanControl.csv'))).hexdigest()
def bounds(data):
    v=np.concatenate([p for _,p,_ in data])
    lo=v.min(axis=0);hi=v.max(axis=0)
    return (lo+hi)*.5,(hi-lo)*.5

def surfaces(parts):
    # Circumscribe circular cross-sections with a 16-gon.
    arms=[(k,*tube(d.p,d.radius,16))for k,d in fan.fixed(11).items()]
    x,r=bounds(arms)
    rigid,names=bvh(arms)
    out=[]
    for group,items in parts.items():
        if group=='6':continue
        (p,r0)=bounds(items);geom,labels=bvh(items)
        out.append((group,p,r0,geom,labels))
    return x,r,rigid,names,out
def rigid_test(j,P):
    x,r,rigid,names,out=P
    last={};checked=0
    for snap in j.frames:
        mats=snap.group_frames(j.pick,j.drop,j.angles)
        R=mats['6'][:3,:3].T;t=mats['6'][:3,3]
        for group,c,w,obj,labels in out:
            h=mats[group]
            T=R@h[:3,:3]
            v=R@(h[:3,3]-t)
            if np.any(abs(T@c+v-x)>r+abs(T)@w+.002):continue
            key=(np.round(T,10).tobytes(),np.round(v,8).tobytes())
            if last.get(group)==key:continue
            last[group]=key
            checked+=1
            obj.setTransform(fcl.Transform(T,v))
            result=fcl.CollisionResult()
            if fcl.collide(rigid,obj,fcl.CollisionRequest(enable_contact=True,num_max_contacts=10),result):
                raise ValueError(('Q1-C',snap.tick,group,[(names[k.b1],labels[k.b2])for k in result.contacts]))
    return checked

def branch_test(j,fn):
    fs={}
    for k,c in fan.fixed(30).items():
        a=dense(c.p,.65)
        # The common plane at K26 joins the end of P5 and the beginning
        # of eight wires. Exempt only the first / last 18 mm of that join.
        reduced=a[np.r_[0.,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]>18.]if not k.startswith('Q')else a
        fs[k]=(a.min(0),a.max(0),c.radius,cKDTree(a),cKDTree(reduced))
    ticks=sorted({a['end']for a in j.stages}|set(range(0,len(j.frames),10)))
    near=(50.,);cnt=0
    for tick in ticks:
        snap=j.frames[tick]
        F=snap.group_frames(j.pick,j.drop,j.angles)
        M=np.linalg.inv(F['6'])
        rows=fn(snap.q,F,n=14)
        for k,c in rows.items():
            if k in fs or k=='P6':continue
            q=apply(M@F[c.frame],c.p)
            lo,hi=q.min(0),q.max(0)
            u=None
            for key,(a,b,r,idx,inside)in fs.items():
                rad=r+c.radius
                if np.any(np.maximum(lo-b,a-hi)>rad+near[0]):continue
                if u is None:u=dense(q,.65)
                if k=='P5'and not key.startswith('Q'):
                    cut=u[:-29]
                    d=min(idx.query(cut,distance_upper_bound=rad+near[0])[0].min(),
                          inside.query(u[-29:],distance_upper_bound=rad+near[0])[0].min())
                else:d=idx.query(u,distance_upper_bound=rad+near[0])[0].min()
                cnt+=1
                if d-rad<near[0]:near=(float(d-rad),key,k,int(tick))
        if tick%2000==0:print('service',tick,near,flush=True)
    assert near[0]>1.,near
    return dict(scans=len(ticks),comparisons=cnt,sample_gap_mm=round(near[0],4),nearest=near[1:])

def run(items):
    sig=verify_id()
    TMP.mkdir(exist_ok=True,parents=True)
    params=None
    for i in items:
        if i==5:
            a,b,p=combined()
            j=reach.Reach();fn=reach.paths
            params=surfaces(p)
            del a,b,p
        else:
            if params is None:
                a,b,p,_=combine()
                params=surfaces(p);del a,b,p
            j=SEQ[i].job(controller_scale=2)if SEQ[i]else Job()
            fn=flex.paths
        t=time.perf_counter()
        n=rigid_test(j,params)
        print('rigid',i,len(j.frames),n,round(time.perf_counter()-t,2),flush=True)
        v=branch_test(j,fn)
        assert sig==verify_id()
        print('pass',i,v,round(time.perf_counter()-t,2),flush=True)
        write(TMP/f'fan-{i}.json',dict(signature=sig,case=i,ticks=len(j.frames),narrow=n,**v))
        if i==5:params=None
def join():
    out=[json.loads((TMP/f'fan-{i}.json').read_text(encoding='utf8'))for i in range(6)]
    assert all(a['signature']==verify_id()and a['case']==i for i,a in enumerate(out))
    n=sum(a['ticks']for a in out)
    assert n==78702
    write(D/'FanMotion.json',dict(scope='Nominal Q1-C. P6 conductors vs non-G6 solids at 10 ms, earlier leads at 100 ms plus endpoints (0.65 mm centre samples). Includes R350. Same-frame mating and individual gaps separately. No elasticity, tolerance, sag, connector play or continuity between samples.',samples=n,runs=out))
    print('all',n)
if __name__=='__main__':
    if sys.argv[1:]==['join']:join()
    elif sys.argv[1:]:run(list(map(int,sys.argv[1:])))
    else:run(range(6));join()
