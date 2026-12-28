"""Recheck the 499-part cell on the Q1-C path, including R350.
Only the moving carrier changed relative to the Q1-C dress calculation.
"""
import numpy as np
import hashlib,json,sys,time
from .cassette import D,station,s,ROWS,FLOOR,CASE_Z
from .wrist_motion import SEQ,Job,DT
from .reach_motion import refit,signature
from .sweep import sweep
from .reactions import fit
from a350 import reach,fan,flex
from a350.vision import write
from a350.dress import apply
from .geometry import bbox,move

TMP=s.ROOT/'build'/'c6-runs'
def version():
    return hashlib.sha256(signature().encode()+b''.join((s.ROOT/f).read_bytes() for f in (
        'engineering/cassette.py','engineering/c6_motion.py','engineering/reactions.py',
        'a350/c6marks.py','a350/fan.py','a350/fixtures.py','a350/seating.py',
        'wiring/Wrist/Sections.csv','wiring/Wrist/Reclock.csv','wiring/Wrist/FanControl.csv'))).hexdigest()

def scenario(i):
    if i==5:return reach.Reach()
    return SEQ[i].job(controller_scale=2)if SEQ[i]else Job()

def extrema(A):
    a=np.stack([bbox(move(v.part.solid,v.T))for v in A.items.values()if v.group=='loadT1'])
    box=np.array([a[:,0].min(0),a[:,1].max(0)])
    assert np.max(abs(box-[[-55.5,-54.,-27.],[55.5,54.,5.]]))<.001,box
    return box

def screens(i,j,box):
    near=(1.e6,'',0);seat=0;low=100.;side=20.;branches=set();count=0
    mark=[np.array(c['T1'][:2])for c in (j.pick,j.drop)]
    for snap in j.frames:
        F=snap.group_frames(j.pick,j.drop,j.angles)
        f=F['loadT1']
        assert abs(f[2,2]-1.)<1.e-7
        if f[2,3]-27.<=16.01:
            seat+=1
            p=f[:2,3];q=min(mark,key=lambda x:np.linalg.norm(p-x))
            inner=np.abs(p-q)+np.abs(f[:2,:2])@np.array([49.5,48.])
            side=min(side,*(np.array([54.,52.5])-inner-3.))
            low=min(low,f[2,3]-40.)
        # Bound the entire bundle against the circumscribing carrier box:
        # a segment lies inside its own AABB. Expand by 1/cos(pi/12)
        # times its radius, covering the circumscribed 12-sided sweep too.
        src=reach.paths if i==5 else flex.paths
        curves=fan.overlay(src(snap.q,F,n=9),n=12)
        if not branches:branches=set(curves)
        assert set(curves)==branches
        count+=len(curves)
        inv=np.eye(4);inv[:3,:3]=f[:3,:3].T;inv[:3,3]=-f[:3,:3].T@f[:3,3]
        for key,c in curves.items():
            v=apply(inv@F[c.frame],c.p)
            r=c.radius/np.cos(np.pi/12)
            if any(v.min(axis=0)-box[1]>near[0]+r)or any(box[0]-v.max(axis=0)>near[0]+r):continue
            a,b=v[:-1],v[1:]
            gap=np.maximum(0.,np.maximum(box[0]-np.maximum(a,b),np.minimum(a,b)-box[1]))
            d=float(np.linalg.norm(gap,axis=1).min()-r)
            if d<near[0]:near=(d,key,snap.tick)
        if snap.tick%5000==0:print('dress',i,snap.tick,near,flush=True)
    assert low>=-1.e-6 and seat and side>.35 and near[0]>.1,(i,seat,low,side,near)
    return dict(nest_samples=seat,nest_side_mm=round(side,6),nest_floor_mm=round(low,6),
          branches=sorted(branches),branch_tests=count,nearest_bundle=near[1],tick=int(near[2]),
          bundle_box_lower_mm=round(near[0],5))
def run(indices):
    start=version()
    TMP.mkdir(exist_ok=True,parents=True)
    for i in indices:
        A=station();fit(A,.35)
        if i==5:refit(A)
        box=extrema(A)
        j=scenario(i)
        t=time.perf_counter()
        print('start',i,len(j.frames),len(A.items),flush=True)
        x=sweep(A,j,first_only=True)
        assert not x['other_contacts']
        print('rigid',i,round(time.perf_counter()-t,1),x,flush=True)
        y=screens(i,j,box)
        assert start==version()
        write(TMP/f'{i}.json',dict(tag=start,sequence=i,bodies=len(A.items),box_mm=box.round(4).tolist(),
            program=SEQ[i].index if i<4 else ('offline_R350'if i==5 else 'studio'),
            correction=SEQ[i].values if i<4 else None,**x,**y))
        print('end',i,round(time.perf_counter()-t,1),y,flush=True)
        del A,j
def join():
    runs=[json.loads((TMP/f'{i}.json').read_text(encoding='utf8'))for i in range(6)]
    assert all(c['tag']==version()for c in runs)
    n=sum(c['sample_count']for c in runs)
    assert n==78702
    write(D/'Motion.json',dict(note='Nominal WB1 C6 Q1-C with paired 0.35 T13 shims. R350 requires the W01E location. 10 ms discrete rigid sweep and separate segment envelopes for cable vs carrier only. No manufacturing variation, deflection, slip, interpolation or physical acceptance.',samples=n,runs=runs))
if __name__=='__main__':
    if sys.argv[1:]==['join']:join()
    elif sys.argv[1:]:run(list(map(int,sys.argv[1:])))
    else:run(range(6));join()
