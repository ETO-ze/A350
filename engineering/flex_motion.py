"""Incremental sweep for revised P4. The Q1 run covers all unchanged pairs.

10 ms against the union of all rigid parts, 100 ms against every branch.
The angular residual is measured in a rotation-minimising frame. It is not a
bound on local strain in a frictional bundle or a guarantee of service life.
"""
import sys,time,json,hashlib
import numpy as np
from scipy.spatial.distance import cdist
from .wrist_motion import SEQ,combine,stamp,TMP,Job,s,DT
from .dress_test import apply,bvh,tube,splice,check,fcl
from .export import writecsv
from a350 import flex,wrist
from a350.kinematics import rx
from a350.vision import write

OUT=s.ROOT/'wiring'/'Wrist'
# Span, upstream and downstream frames and local normal references.
REF=[('P1',0,1,2,2),('P2',1,2,2,2),('P3',2,4,2,2),('P4',4,5,2,1),('P5',5,6,1,1)]
def digest():
    return hashlib.sha256((stamp()+''.join((s.ROOT/file).read_text(encoding='utf8') for file in
        ('a350/flex.py','engineering/flex_motion.py'))).encode('utf8')).hexdigest()

def samples(c,F):
    p=apply(F[c.frame],c.p)
    u=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    w=np.linspace(0,u[-1],int(np.ceil(u[-1]))+1)
    return w,np.column_stack([np.interp(w,u,x)for x in p.T])
def distances(R,F):
    p4=R['P4'];x,a=samples(p4,F);p=a.min(axis=0);q=a.max(axis=0)
    d=[]
    for k,c in R.items():
        if k=='P4':continue
        b=apply(F[c.frame],c.p)
        r=c.radius+p4.radius
        if np.any((b.min(axis=0)-q)>r+20.)or np.any((p-b.max(axis=0))>r+20.):continue
        y,m=samples(c,F)
        dist=cdist(a,m)
        if k=='P5':mask=splice('P4',k,x[-1],y[-1],x[:,None],y[None,:])
        else:mask=splice(k,'P4',y[-1],x[-1],y[None,:],x[:,None])
        dist[np.broadcast_to(mask,dist.shape)]=1.e9
        d.append((float(dist.min()-r),k))
    return min(d)

def relative(R,F):
    data=[]
    for tag,a,b,n,m in REF:
        z=R[tag];t=np.diff(z.p,axis=0)
        # Round fillets are planar. Transport using actual straight tangents.
        if tag in ('P2','P3','P4'):
            t=t[::(len(z.p)-2)//{'P2':4,'P3':5,'P4':3}[tag]]
            assert len(t)=={'P2':5,'P3':6,'P4':4}[tag]
        data.append(flex.roll(t,np.eye(3)[n],F[str(a)][:3,:3].T@F[str(b)][:3,m]))
    return data

def shadow(j,step):
    values=[];near=(1e3,'',-1)
    indices=sorted(set(range(0,len(j.frames),step))|{a['end'] for a in j.stages})
    for tick in indices:
        snap=j.frames[tick];F=snap.group_frames(j.pick,j.drop,j.angles)
        paths=flex.paths(snap.q,F,n=12)
        now=relative(paths,F)
        edge=distances(paths,F)
        if edge[0]<near[0]:near=(*edge,int(tick))
        before=wrist.paths(snap.q,F,only=['P4'],n=12)['P4']
        old=flex.roll(np.diff(before.p,axis=0)[::12],[0,0,1],rx(snap.q[4])[:3,1])
        values.append([*now,old,paths['P4'].bend])
    v=np.array(values)
    for i in (0,4):v[:,i]%=360.
    assert near[0]>1.25 and v[:,6].min()>26.,(near,v[:,6].min())
    return dict(branch_samples=len(indices),branch_step_mm=1.,branch_time_s=DT*step,
           closest_branch=near[1],closest_tick=near[2],surface_mm=round(near[0],4),
           angles=['P1','P2','P3','P4','P5','P4-old'],R4_mm=round(float(v[:,6].min()),5),
           extremes=np.stack((v[:,:6].min(axis=0),v[:,:6].max(axis=0)),axis=1).round(6).tolist())

def path_test(indices):
    source=digest();TMP.mkdir(exist_ok=True,parents=True)
    a,b,geos,_=combine()
    del a,b
    for i in indices:
        case=SEQ[i]
        j=case.job(controller_scale=2) if case else Job()
        now=time.perf_counter()
        q=np.array([a.q[4]for a in j.frames])
        print('flex',i,len(q),q.min(),q.max(),flush=True)
        if q.min()<flex.DOMAIN[0]or q.max()>flex.DOMAIN[1]:raise ValueError('unqualified J5')
        d=check(1,parts=geos,only={'P4'},job=j,route_fn=flex.paths)
        if d:raise ValueError(d)
        data=shadow(j,10)
        data.update(job=i,samples=len(q),contacts=d,tag=source,interval_s=DT,
                    q5=[float(q.min()),float(q.max())])
        if source!=digest():raise ValueError('source changed')
        print('flex',i,round(time.perf_counter()-now,1),data,flush=True)
        write(TMP/f'flex-{i}.json',data)
        del j

def grid():
    # Densely sample beyond recorded extremes. The axial and radial
    # residuals are independent of the orientation of earlier links.
    vals=[];jig=[]
    for i,e in enumerate(np.linspace(*flex.DOMAIN,1101)):
        p=flex.solve(e);u,r,a,t=flex.trim(p,flex.FORM)
        e0=np.array([0.,0.,1.]);end=rx(e)[:3,1]
        angle=flex.roll(t,e0,end)
        length=u.sum()+r@a
        assert abs(length-flex.LENGTH)<.00002 and min(u)>1. and min(r)>26. and min(u[[0,3]])>6.
        q=[0.,70.,-70.,0.,e,0.]
        legacy=wrist.paths(q,only=['P4'],n=10)['P4']
        old=flex.roll(np.diff(legacy.p,axis=0)[::10],e0,end)
        vals.append([e,min(r),angle,old,length])
        if not i%20 or i==1100:
            route=flex.profile(e,19)
            # Centre marks at 0, 25, 50, 75, 100 percent of *arc length*.
            x=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(route.p,axis=0),axis=1))]
            marks=np.array([np.interp(np.linspace(0.,x[-1],5),x,v)for v in route.p.T]).T
            for j,m in enumerate(marks):
                jig.append([float(e),j,j*25,*np.round(m,3),round(min(r),4),round(angle,4)])
    v=np.array(vals)
    writecsv(OUT/'Form.csv','J5_deg mark along_pct X4_mm Y4_mm Z4_mm minR_mm roll_deg'.split(),jig)
    writecsv(OUT/'Profile.csv','J5_deg R4_mm Q1_deg initial_deg L4_mm'.split(),v.round(6))
    return v

def summary():
    out=[json.loads((TMP/f'flex-{i}.json').read_text(encoding='utf8'))for i in range(len(SEQ))]
    assert all(d['tag']==digest()and not d['contacts'] for d in out)
    assert sum(d['samples']for d in out)==71481
    grid()
    u=np.array([d['extremes']for d in out])
    start=u[:,:,0].min(axis=0);end=u[:,:,1].max(axis=0)
    rows=[];mark=0.
    for k,L,m,M in zip(out[0]['angles'],[560.63,357.99,473.99,flex.LENGTH,524.15,141.],start,end,strict=True):
        mid=(m+M)*.5
        if k!='P4-old':mark=(mark-mid+180.)%360.-180.
        rows.append([k,L,*np.round([m,M,mid,(M-m)/2,(M-m)*500/L],4),
                     round(float(mark),4)if k!='P4-old'else''])
    assert max(t[6]for t in rows[:-1])<60 and rows[-1][6]>170
    writecsv(OUT/'Clocking.csv','span L_mm min_deg max_deg centre_deg half_deg half_per_m end_clock_deg'.split(),rows)
    write(OUT/'Flex.json',dict(scope='Q1-B. Changed P4 vs all bodies at 10 ms. Rechecked branch pairs at 100 ms. Rotation of clamp reference normals relative to parallel transport, estimated equal distribution by length. Not an elastic or service limit.',runs=out))
    print(rows)
if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    if sys.argv[1:]==['join']:summary()
    elif sys.argv[1:]==['grid']:print(grid().min(axis=0))
    elif sys.argv[1:]:path_test(list(map(int,sys.argv[1:])))
    else:path_test(range(len(SEQ)));summary()
