"""Extract length, curvature, twist and return-distance limits from the P1-P5 axes.

One row per distinct joint setting, not a periodicity assumption. n picks the
slack-control solution, not a polyline used for conductor separation. Rebuild
the underlying circular arclengths, including the rolling reversal. No IO.
"""
from math import pi,ceil
import hashlib,json,sys,time
import numpy as np
from scipy.spatial.distance import pdist
from a350 import flex,reach,spec
from a350.kinematics import rx,ry
from a350.job import Job
from a350.vision import write
from .production_paths import TESTS
from .flex_pack import D,read,save

N=44
FAR=34.
TAGS=('P1','P2','P3','P4','P5')
RADS=(11.,10.2,9.6,8.4,8.4)
CACHE=spec.ROOT/'build'/'span-replay'
MARKS={k:float(a)-float(b)for k,a,b in read(D/'Reclock.csv')[1:]}
def digest():
    h=hashlib.sha256()
    for p in ['a350/'+k+'.py' for k in ('dress','wrist','flex','reach','kinematics','spec','job')]+[
            'engineering/span_shape.py','engineering/production_paths.py','wiring/Wrist/Reclock.csv','wiring/Wrist/Clocking.csv']:
        h.update((spec.ROOT/p).read_text(encoding='utf-8-sig').encode())
    return h.hexdigest()

def length(v):return np.linalg.norm(v,axis=-1)
def rounded(tag,q,r,route,n=N):
    """Short arcs between straight segments. Use endpoint directions exactly."""
    j=[0.,70.,-70.,0.,-79.,0.]
    j[{'P2':1,'P3':2,'P4':4}[tag]]=q
    j[3]=r
    a=route(j,only={tag},n=n)[tag]
    p=a.p
    v=p[1::n]-p[::n]
    z=length(v)
    t=v/z[:,None]
    angle=np.arccos(np.einsum('ij,ij->i',t[:-1],t[1:]).clip(-1,1))
    assert min(angle)>1e-6 and max(angle)<pi-1e-6
    radius=.5*length(p[n::n]-p[1:-1:n])/np.sin(angle*.5)
    assert abs(radius.min()-a.bend)<1.e-5
    M=(rx(q)@ry(r))[:3,:3]
    b=M[:,1 if tag=='P4' else 2]
    assert abs(t[0,2])+abs(b@t[-1])<1.e-7
    roll=flex.roll(t,[0.,0.,1.],b)
    s=length(np.diff(p,axis=0))
    s[:-1].reshape(-1,n)[:,1:]=(angle*radius/(n-1))[:,None]
    # All unfilled regular pieces are arcs. Only subdivide long straights.
    ex=np.flatnonzero(z>3.)
    if len(ex):
        stations=np.cumsum(np.r_[0.,s])
        more=[];abscissa=[]
        for i in ex:
            w=np.arange(1,ceil(z[i]/3.))/ceil(z[i]/3.)
            more.append(p[i*n]+v[i]*w[:,None])
            abscissa.append(stations[i*n]+z[i]*w)
            s[i*n]=z[i]/ceil(z[i]/3.)
        p=np.vstack([p,*more])
        stations=np.concatenate([stations,*abscissa])
    else:
        stations=np.cumsum(np.r_[0.,s])
    return p,stations,float(s.max()),a.bend,roll

def rolling(tag,q,n=N):
    """Use φ, v and φ as parameters for the two arcs and their U bend.

    In the reversal the azimuthal and axial tangent components are cos(v),
    sin(v). Speed wrt v is b. The spin connection of the azimuth-radial
    reference frame is ±(b/R)sin(v)cos(v), of zero integral over [0,π].
    Hence an initial axial normal exits reversed for either rolling loop.
    """
    initial=tag=='P1'
    a,b,R,c,base=(-q,55.,117.,95.,0.)if initial else(q,29.,89.,207.,135.)
    apex=a*.5+c
    assert apex>base and apex>a
    steps=np.array([R*np.radians(apex-base),b*pi,R*np.radians(apex-a)])/(4*n-1)
    p,m=flex.dress.rolling(a,R if initial else -R,56 if initial else 39,
                            166 if initial else 97,base=base,c=c,n=4*n)
    s=np.cumsum(np.r_[0.,np.repeat(steps,4*n-1)])
    assert len(s)==len(p)and abs(m-b/np.hypot(1.,b/R))<1.e-7
    return p,s,float(steps.max()),m,180.

def one(tag,q,r,alt,n=N):
    p,s,h,rho,a=(rolling(tag,q,n)if tag in ('P1','P5')else
                 rounded(tag,q,r,reach.paths if alt else flex.paths,n))
    assert 0<h<=3.01
    # Any point lies within h/2 (in arclength) of one retained node. This
    # subtracts h twice in different places, first to include all candidate
    # arcs, then in Euclidean distance to account for unobserved interiors.
    l=float(s.max())
    far=pdist(p)[pdist(s[:,None])>=FAR-h-1.e-8].min()-h
    assert far>2.*RADS[TAGS.index(tag)]+.15,(tag,q,r,far)
    # Use the actual marked ends of this issue, not the unconstrained mark.
    ref=MARKS[tag]
    delta=(a-ref+180.)%360.-180.
    return l,rho,abs(delta),abs(delta)*1000/l,float(far),h

def points():
    # Each joint loop only depends on the listed scalar(s). P2 switches
    # its free control at the external nest. P3 there is still the P3 law.
    groups={k:set()for k in TAGS};frames=[];batch=hashlib.sha256()
    for i,t in enumerate([*TESTS,None,reach.Reach]):
        j=t.job(controller_scale=2)if i<len(TESTS)else t()if t else Job()
        q=np.array([f.q for f in j.frames],dtype='<f8')
        assert q.shape[1]==6 and np.isfinite(q).all()
        frames.append(len(q));batch.update(q.tobytes())
        for tag,k in zip(TAGS,[0,1,2,4,5]):
            groups[tag].update((float(x[k]),float(x[3])if tag=='P3'else 0.,i==5 and tag=='P2')for x in q)
    assert sum(frames)==78702
    sizes={t:len(g)for t,g in groups.items()}
    for tag,a,b,alt in [('P1',-103,116,False),('P2',61,88,False),('P2',43,88,True),
              ('P3',-106,-48,False),('P4',-106,-51,False),('P5',-116,103,False)]:
        groups[tag].update((float(x),0.,alt)for x in range(a,b+1))
    return [(k,sorted(v))for k,v in groups.items()],sizes,frames,batch.hexdigest()

def limits(tag,g):
    data=np.array([one(tag,*x)for x in g])
    values=[data[:,0].argmin(),data[:,1].argmin(),data[:,2].argmax(),data[:,3].argmax(),
            data[:,4].argmin(),data[:,5].argmax()]
    out=dict(count=len(g))
    for k,i,v in zip(('min_length_mm','min_radius_mm','residual_deg','twist_deg_m','nonlocal_axis_mm','mesh_step_mm'),
                 values,data.T,strict=True):
        out[k]=round(float(v[i]),8)
        out[k+'_at']=list(g[i])
    refined=[]
    for i in sorted(set(values)):
        v=one(tag,*g[i],n=N*2)
        refined.append([*g[i],*map(lambda x:round(x,8),v)])
        assert abs(v[0]-data[i,0])<.16 and abs(v[1]-data[i,1])<.08 and abs(v[2]-data[i,2])<.15
    out['refined']=refined
    return out

def main(tags):
    CACHE.mkdir(exist_ok=True,parents=True)
    test=tags==['probe']
    start=digest()
    groups,sizes,frames,sig=points()
    print(sizes,frames,flush=True)
    for tag,g in groups:
        if tags and not test and tag not in tags:continue
        if test:g=sorted(set(g[::max(1,len(g)//83)]+[g[-1]]))
        t=time.perf_counter()
        output=limits(tag,g)
        print(tag,len(g),[(k,v)for k,v in output.items()if isinstance(v,float)],round(time.perf_counter()-t,2),flush=True)
        if not test:
            assert start==digest()
            write(CACHE/(tag+'.json'),dict(tag=start,frames=sig,**output))
    if test or tags and tags!=['join']:return
    data={}
    for k,g in groups:
        row=json.loads((CACHE/(k+'.json')).read_bytes())
        assert row.pop('tag')==start and row.pop('frames')==sig and row['count']==len(g)
        data[k]=row
    write(D/'SpanAxes.json',dict(description='P1-P5 axes at every replay frame plus integer grid. Exact lines and circular fillets for n=44 slack solutions. Rolling reversals on cylinders. Adjacent spans and branch bodies not included here.',
        inputs=start,frame_sha256=sig,frames=frames,distinct_replay_settings=sizes,far_mm=FAR,n=N,routes=data))
    save('SpanAxes','段 不同帧姿态 含整度姿态 最短中线_mm 最小弯曲R_mm 端面残角上界_deg 等分扭角最大_deg_m 远段中线距下界_mm 远段站距起点_mm',
        [[k,sizes[k],v['count'],v['min_length_mm'],v['min_radius_mm'],v['residual_deg'],v['twist_deg_m'],v['nonlocal_axis_mm'],FAR] for k,v in data.items()])
if __name__=='__main__':main(sys.argv[1:])
