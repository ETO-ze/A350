"""First order sliding demand for each constituent of a bent service loop.

A normal transported along the axis avoids adding twist from coordinates.
For offset p, first variation of length is -integral(p dot dt). A raised
cosine interpolates all three local pack changes. A separate sampled-space
length check quantifies the neglected terms. No traction/friction model.
"""
import math
import numpy as np
from .flex_pack import profile,D,read,save,P5_START,P5_BLEND
from a350 import flex,dress
from a350.kinematics import rx,ry,rz
from a350.vision import write

CLOCK={r[0]:[float(v)for v in r[1:]] for r in read(D/'Clocking.csv')[1:] if r[0]!='P4-old'}
AXES={'P1':(2,2),'P2':(2,2),'P3':(2,2),'P4':(2,1),'P5':(1,1)}
def tests(tag):
    # Cover and slightly exceed the recorded elevations. Only the film
    # combines J3 and J4. Only the actual combinations are considered.
    if tag=='P3':
        from a350.job import Job
        for q in np.linspace(-106,-53,54):yield q,0.
        film=Job()
        ticks=sorted(set(range(0,len(film.frames),10))|{a['end'] for a in film.stages})
        yield from sorted({tuple(film.frames[t].q[2:4])for t in ticks})
        return
    a,b={'P1':(-103,116),'P2':(61,88),'P4':flex.DOMAIN,'P5':(-116,103)}[tag]
    for q in np.linspace(a,b,int(b-a)+1):yield q,0.
def normal(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-12)
def track(tag,q,r,n,*,route=flex.paths):
    x=[0.,70.,-70.,0.,-79.,0.]
    x[{'P1':0,'P2':1,'P3':2,'P4':4,'P5':5}[tag]]=q
    x[3]=r
    p=route(x,only={tag},n=n)[tag].p
    dp=np.diff(p,axis=0)
    s=np.r_[0.,np.cumsum(np.linalg.norm(dp,axis=1))]
    T=normal(dp)
    tang=normal(np.vstack((T[0],T[1:]+T[:-1],T[-1])))
    if tag in ('P2','P3','P4'):
        # Exact tangent on both sides of every straight.
        tang[::n]=T[::n]
        tang[1::n]=T[::n]
    if tag=='P1':M=rz(-q)[:3,:3];tang[0]=[1.,0.,0.];tang[-1]=-M[:,0]
    if tag in ('P2','P3','P4'):M=(rx(q)@ry(r))[:3,:3]
    if tag=='P5':
        M=ry(q)[:3,:3]
        tang[0]=[math.sqrt(.5),0.,math.sqrt(.5)];tang[-1]=M[:,0]
    N=np.empty_like(tang)
    i,j=AXES[tag];N[0]=np.eye(3)[i]
    assert abs(N[0]@tang[0])<1.e-8 and abs(M[:,j]@tang[-1])<1.e-8
    for k,(a,b)in enumerate(zip(tang,tang[1:])):
        N[k+1]=N[k]-(np.dot(N[k],b)/(1.+np.dot(a,b)))*(a+b)
    H=np.cross(N,tang)
    err=math.degrees(math.atan2(-H[-1]@M[:,j],N[-1]@M[:,j]))
    mid=CLOCK[tag][3]
    residual=(err-mid+180)%360-180
    # Keep the last 205 mm co-clocked with the K26 trial piece.
    fraction=np.minimum(1.,s/(s[-1]-(205. if tag=='P5'else 0.)))
    phase=math.radians(CLOCK[tag][-1]+mid)+np.radians(residual)*fraction
    # Positive angle rotates H to N in this right-handed transverse frame.
    ca,sa=np.cos(phase)[:,None],np.sin(phase)[:,None]
    U,V=H*ca+N*sa,N*ca-H*sa
    assert np.max(abs(np.linalg.norm(V,axis=1)-1.))<1e-7
    assert np.allclose(M[:,j]*math.cos(math.radians(CLOCK[tag][-1]))-
           np.cross(M[:,j],tang[-1])*math.sin(math.radians(CLOCK[tag][-1])),V[-1],atol=2.e-6)
    return p,s,tang,U,V,residual
def blend(x,start,length=95.):
    return .5-.5*np.cos(math.pi*np.clip((x-start)/length,0.,1.))
def one(tag,q,r,phase=None,n=24,*,tap=None,route=flex.paths):
    p,s,t,U,V,res=track(tag,q,r,n,route=route)
    ix={'P1':0,'P2':1,'P3':2,'P4':4,'P5':5}[tag]
    pre=profile(ix);post=profile(ix+1)
    uv0=np.array([e[:2]for e in pre.values()])
    ds=np.array([np.asarray(post.get(k,v)[:2])-v[:2]for k,v in pre.items()])
    b=blend(s,P5_START,P5_BLEND) if tag=='P5' else blend(s,210. if tag=='P2'else 360.)
    uv=uv0[None,:,:]+b[:,None,None]*ds[None,:,:]
    stop={('P2','AX-03'):77.5,('P2','AX-04'):77.5,
          ('P3','AX-05'):130.5,('P3','AX-06'):130.5,('P3','C01'):130.5,
          ('P3','AX-07'):349.,('P3','AX-08'):349.}
    # Contribution near a breakout is included only up to its projection.
    limit=np.array([stop.get((tag,x),s[-1])for x in pre])
    kappa=np.diff(t,axis=0)
    dot=lambda h:(kappa*(h[1:]+h[:-1])*.5).sum(axis=1)
    fac=np.clip((limit[None,:]-s[:-1,None])/np.diff(s)[:,None],0.,1.)
    a=np.column_stack((dot(U),dot(V)))
    v=(uv[:-1]+uv[1:])*.5
    term=lambda w:-(fac*(w*a[:,None,:]).sum(axis=2)).sum(axis=0)
    sc=np.stack([term(v),term(v[:,:,[1,0]]*[-1.,1.])])
    if phase is None:return list(pre),sc,res
    co,si=np.cos(phase),np.sin(phase)
    du=uv[:,:,0]*co-uv[:,:,1]*si
    dv=uv[:,:,1]*co+uv[:,:,0]*si
    x=p[:,None,:]+U[:,None,:]*du[:,:,None]+V[:,None,:]*dv[:,:,None]
    increments=np.linalg.norm(np.diff(x,axis=0),axis=2)-np.diff(s)[:,None]
    if tap:
        i=list(pre).index(tap[0])
        u=np.minimum(fac[:,i],np.clip((tap[1]-s[:-1])/np.diff(s),0.,1.))
        return np.array([u,fac[:,i]-u])@increments[:,i]
    full=np.sum(fac*increments,axis=0)
    theory=co*sc[0]+si*sc[1]
    return float(np.max(abs(theory-full))),full
def screen():
    # Negative test. Independent joint bounds do not imply an acceptable
    # harness. Record every additional grid failure without using the
    # hypothetical poses to choose the installation mark.
    misses=[]
    for q in range(-106,-52):
        for r in range(-12,21,4):
            try:track('P3',q,r,20)
            except ValueError as e:
                if e.args!=(('insufficient slack','P3'),):raise
                misses.append([q,r,'outside P3 free-control range'])
    assert [-53,20,'outside P3 free-control range']in misses
    save('Reject','J3_deg J4_deg reason',misses)
    return len(misses)
def leverage():
    cases={};est={};names={};angle={}
    phases=np.arange(-180.,180.,1.)
    basis=np.stack([np.cos(np.radians(phases)),np.sin(np.radians(phases))],axis=1)
    for tag in AXES:
        cases[tag]=list(tests(tag))
        obs=[one(tag,q,r)for q,r in cases[tag]]
        names[tag]=obs[0][0];est[tag]=np.stack([v[1]for v in obs])
        angle[tag]=[min(t[2]for t in obs),max(t[2] for t in obs)]
    # All spans share one additional clock angle. Minimize worst single-span
    # travel, then the sum of worst excursions per span as a weak tie breaker.
    def metric(i):
        vals=[np.ptp(basis[i]@p,axis=0).max()for p in est.values()]
        return float(max(vals)+.003*sum(vals))
    idx=min(range(len(phases)),key=metric)
    phase=np.radians(phases[idx])
    values=[];summary=[];marks=[]
    for tag,g in cases.items():
        baseline=basis[idx]@est[tag]
        checks=[one(tag,q,r,phase)for q,r in g]
        exact=np.array([v[1]for v in checks])
        assert abs(baseline-exact).max()<.6
        # Cross-check all predicted extrema at twice the sampling density.
        ticks=sorted(set([0,len(g)-1,*exact.argmin(0),*exact.argmax(0)]))
        err=max(np.max(abs(one(tag,*g[i],phase,n=48)[1]-exact[i]))for i in ticks)
        assert err<.18,(tag,err)
        m=np.ptp(exact,axis=0)
        j=m.argmax()
        L=CLOCK[tag][0]
        for i,k in enumerate(names[tag]):
            a=g[exact[:,i].argmin()];b=g[exact[:,i].argmax()]
            values.append([tag,k,*np.round([exact[:,i].min(),exact[:,i].max(),m[i]],4),*a,*b])
        v=(CLOCK[tag][-1]+phases[idx]+180.)%360.-180.
        marks.append([tag,round((v+CLOCK[tag][3]+180)%360-180,3),round(v,3)])
        summary.append([tag,len(g),names[tag][j],round(m[j],4),round(err,4),
          round(abs(baseline-exact).max(),4),round(np.ptp(est[tag][:,0],axis=0).max(),4),
          round(max(abs(t)for t in angle[tag])*1000/L,3)])
        print(tag,summary[-1],flush=True)
    save('Slip','区段 路径 最短相对量_mm 最长相对量_mm 往返差_mm 最短角_deg 最短J4_deg 最长角_deg 最长J4_deg',values)
    save('Reclock','区段 入口角_deg 出口角_deg',marks)
    save('Takeup','区段 检查数 最大路径 所需滑移_mm 加密差_mm 线性近似误差_mm 原位最大估计_mm 等分扭角_deg_m',summary)
    write(D/'Slip.json',dict(extra_grid_failures=screen(),phase_deg=float(phases[idx]),score=round(metric(idx),6),
       remarks='Local parallel offsets, mm relative to centre chord. Jacket mobility, friction, wear, interference between layers, tolerances, loose ends, non-uniform twist or branch freedom not established. Not a cut-length credit.',
       observed=list(map(lambda x:round(float(x[3]),4),summary))))
    print('datum',phases[idx],flush=True)
if __name__=='__main__':leverage()
