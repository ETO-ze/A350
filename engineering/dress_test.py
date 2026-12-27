"""Test varying cable envelopes against the mesh of each rigid body.

Meshes are circumscribed and capped with flat discs. This does not test gravity
sag, whipping, torsion, in-service cable-to-cable chafe, or between samples.
"""
import time,sys,json
from collections import defaultdict
import numpy as np
import fcl
from a350.dress import routes,apply
from a350.job import Job
from a350 import spec as s
from .station import build_station
from .export import triangles,writecsv

FIXED={'P0','M1','M2V','M2D','M3','M4','M5','P6','EM','V1','V2','D1','D2','AHLOCK','AHUNLOCK','AH3','AH4','AH5','SL7','SL8','ET','DSC','DSO'}
MATES={**{'AH'+k:'MC-'+k for k in ['3','4','5','LOCK','UNLOCK']},'ET':'T1-M8-tail','DSC':'T1-C','DSO':'T1-O','D1':'T1-SEN','D2':'T2-SEN','V1':'CAM','V2':'LDR','EM':'M8-cable-main'}
def geometry(A=None):
    if A is None:A=build_station()
    library={}
    parts=defaultdict(list)
    for k,i in A.items.items():
        code=i.part.code
        if not code in library:library[code]=triangles(i.part.solid,.045,.205)
        verts,fs=library[code]
        parts[i.group].append((k,apply(i.T,verts),fs))
    return parts
def tube(p,r,n=12):
    # Same number of rings for all poses. Make the orthogonal frame follow
    # the curve by the shortest incremental turn, including near-pole motion.
    d=np.diff(p,axis=0);d/=np.maximum(np.linalg.norm(d,axis=1)[:,None],1.e-10)
    u=np.vstack((d[0],.5*(d[:-1]+d[1:]),d[-1]))
    u/=np.maximum(np.linalg.norm(u,axis=1)[:,None],1.e-10)
    v=np.empty_like(u)
    a=np.eye(3)[np.argmin(abs(u[0]))]
    for i,row in enumerate(u):
        b=a-row*np.dot(a,row)
        v[i]=a=b/np.linalg.norm(b)
    w=np.cross(u,v)
    angle=np.arange(n)*2*np.pi/n
    points=p[:,None,:]+r/np.cos(np.pi/n)*(v[:,None,:]*np.cos(angle)[None,:,None]
                  +w[:,None,:]*np.sin(angle)[None,:,None])
    i=np.arange((len(p)-1)*n)
    k=np.where((i+1)%n==0,i-n+1,i+1)
    c=np.arange(n)
    tri=np.vstack([np.column_stack([i,k,k+n]),np.column_stack([i,k+n,i+n]),
        np.column_stack((c*0,(c+1)%n,c))[1:-1],np.column_stack((c*0,c,(c+1)%n))[1:-1]+len(i)])
    return points.reshape(-1,3),tri
def bvh(shapes):
    p=[];f=[];names=[];idx=0
    for k,x,t in shapes:
        p.append(x)
        f.append(t+idx)
        idx+=len(x)
        names.extend([k]*len(t))
    b=fcl.BVHModel()
    b.beginModel(len(names),idx)
    b.addSubModel(np.vstack(p),np.vstack(f).astype(np.int32))
    b.endModel()
    return fcl.CollisionObject(b),names
def splice(a,b,la,lb,u,v):
    """The only overlapping centres permitted are at splice windows.
    u,v are distances along individual branches, not frame coordinates."""
    if (a,b) in (('P0','P1'),('P1','P2'),('P2','P3'),('P3','P4'),('P4','P5'),('P5','P6')):
        return (u>=la-27)&(v<=27)
    if a=='P0' and b=='M1':return (u>=la-75)&(v>=lb-52)
    if a=='P2' and b in ('M2V','M2D'):return (u>=47)&(u<=121)&(v>=lb-34)
    if a=='P3' and b=='M3':return (u>=98)&(u<=162)&(v>=lb-32)
    if a=='P3' and b=='M4':return (u>=317)&(u<=383)&(v>=lb-22)
    if a in ('P3','M5','M6') and b in ('M5','M6','P4'):
        return (u>=la-25)&((v<=25)if b=='P4'else(v>=lb-25))
    if a=='P6' and b in ('EM','SL7','SL8'):return (u>=39)&(u<=111)&(v>=lb-25)
    if (a=='P6'or a.startswith('AH')) and b.startswith('AH'):
        return (u>=la-34)&(v>=lb-34)
    if a in ('ET','DSC') and b in ('DSC','DSO'):return (u>=la-15)&(v>=lb-15)
    return np.zeros_like(u,dtype=bool)

def crossings(R,F):
    from scipy.spatial.distance import cdist
    from itertools import combinations
    def samples(c):
        p=apply(F[c.frame],c.p)
        s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        u=np.linspace(0.,s[-1],1+math.ceil(s[-1]/2.))
        v=np.column_stack([np.interp(u,s,a) for a in p.T])
        return u,v,v.min(axis=0),v.max(axis=0)
    import math
    bundle={k:samples(c)for k,c in R.items()}
    for a,b in combinations(R,2):
        x,m,p,r=bundle[a];y,l,q,t=bundle[b]
        size=R[a].radius+R[b].radius
        if np.any(p-t>size)or np.any(q-r>size):continue
        i,j=np.nonzero(cdist(m,l)<size)
        if len(i) and not np.all(splice(a,b,x[-1],y[-1],x[i],y[j])):yield a+' / '+b

def check(stride=60,parts=None,only=None,pad=0.,write=False,job=None,*,route_fn=None,mates=None,branch_stride=10):
    dispatch=route_fn or routes
    accepted={**MATES,**(mates or {})}
    if branch_stride<1:raise ValueError('branch_stride')
    if parts is None:parts=geometry()
    if job is None:job=Job()
    g={k:bvh(v) for k,v in parts.items()}
    stats=defaultdict(list);bad={};cache={}
    ticks=sorted({x['end'] for x in job.stages}|set(range(0,len(job.frames),stride)))
    t=time.perf_counter();seen=set()
    pairs=0
    for tick in ticks:
        snap=job.frames[tick]
        F=snap.group_frames(job.pick,job.drop,job.angles)
        for k,(b,_) in g.items():b.setTransform(fcl.Transform(F[k][:3,:3],F[k][:3,3]))
        rts=dispatch(snap.q,F,only=only,n=9)
        if tick%branch_stride==0 or tick==ticks[-1]:
            pairs+=1
            for k in crossings(rts,F):
                bad.setdefault(k,[tick,tick])[1]=tick
        for id,c in rts.items():
            stats[id].append([c.length,c.bend])
            if id in FIXED and id in cache:obj,ix=cache[id]
            else:
                obj,ix=cache[id]=bvh([(id,*tube(c.p,c.radius+pad))])
            H=F[c.frame]
            obj.setTransform(fcl.Transform(H[:3,:3],H[:3,3]))
            for k,(target,names)in g.items():
                if id in FIXED and (id,k)in seen and k==c.frame:continue
                seen.add((id,k))
                result=fcl.CollisionResult()
                count=fcl.collide(obj,target,fcl.CollisionRequest(enable_contact=True,num_max_contacts=100),result)
                if count:
                    for contact in result.contacts:
                        name=names[contact.b2]
                        if name == accepted.get(id,id):continue
                        tag=id+' / '+name
                        if tag not in bad:bad[tag]=[tick,tick]
                        else:bad[tag][1]=tick
        if tick%1000==0:print('t',tick,flush=True)
    rows=[]
    for id,z in stats.items():
        x,y=np.array(z).T
        rows.append([id,*np.round([x.min(),x.max(),np.ptp(x),y.min()],3).tolist()])
    print('dress samples',len(ticks),'s',round(time.perf_counter()-t,2),
        'hits',bad,'span',*(row for row in rows if row[3]>.001),flush=True)
    if write:
        writecsv(s.ROOT/'verification'/'Dress.csv','tag min_mm max_mm span_mm minR_mm_or_999'.split(),rows)
        (s.ROOT/'verification'/'Dress.json').write_text(json.dumps({'samples':len(ticks),'stride':stride,'branch_scan_count':pairs,'max_branch_segment_mm':2,
        'contact':bad,'allowance_mm':pad,'sides':12,'path':sorted(stats)},indent=2)+'\n',encoding='utf8')
    return bad
if __name__=='__main__':
    stride=int(sys.argv[1])if len(sys.argv)>1 else 1
    if check(stride,write=stride==1):raise ValueError('verify dress')
