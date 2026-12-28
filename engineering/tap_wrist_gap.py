"""Moving M6 cables, neighbouring branches and the P4 core bundle. All units mm."""
from itertools import combinations
from time import perf_counter
import numpy as np
from .tap_wrist import Sixth,P,MOVING,E0,g5
from .tap_y22 import C,F
from .tap_clear import Cloud,gap,cubic
from .tap_sweep import split,angles,blocks,batch,cloud
from .tap_length import refs
from .strand_path import mag,unit,travel,CLOCK
from .tap_base import save
from .tap_lead import floor
from a350.dress import apply
from a350.vision import write

INV=np.linalg.inv(C)
TO=32.
def groups(v,p,n=154):
    ids=np.argsort(v[:,0],kind='stable')
    for j in range(0,len(ids),n):
        a=ids[j:j+n]
        while len(a):
            i=np.searchsorted(v[a,0],v[a[0],0]+1.05)
            yield v[a[:i]],p[a[:i]]
            a=a[i:]
def radius(k):return .6 if k.startswith('Y')else 1.15 if k.startswith('AX-')else 1.30
def fixed(m):
    out={}
    for k,c in m.fixed.items():
        s=np.linspace(0.,c.x[-1],2+int(c.x[-1]/.20))
        x=c(s)
        loss=s[1]**2*mag(c(c.x,2)).max()/8.+.0002
        out[k]=Cloud(k,x[None],radius(k),mag(np.diff(x,axis=0)).max(),loss)
    return out
def moving(m,e):
    return {k:cubic(k,m.flex[k].sections(c,.32),radius(k))for k,c in m.form(e).items()}

def through(v,p):
    # From the exit to station 32 the only bend is the first circular fillet.
    # Reproduce the eight inner centre paths individually up to this station.
    t,r,A,L=split(p)
    ref=refs()['P4']
    assert L[:,1].min()>TO and r.min()>26. and L[:,-1].min()>141.09
    delta=angles('P4',v,t)
    assert abs(delta).max()<3.3 and L[:,-1].max()<ref.start
    assert np.max(abs(p[:,0]-C[:3,3]))<1.e-8
    assert np.max(abs(t[:,0]-C[:3,0]))<1.e-8
    start=L[:,0:1,None]
    s=np.sort(np.column_stack([np.broadcast_to(np.linspace(0.,TO,121),(len(p),121)),start[:,0,0]]),axis=1)[:,:,None]
    side=(unit(t[:,1]-t[:,0]*np.cos(A[:,0:1]))@C[:3,:3])[:,None]
    a=np.array([1.,0.,0.])
    b=np.array([0.,0.,1.])
    R=r[:,0:1,None]
    theta=np.maximum(0.,s-start)/R
    co,si=np.cos(theta),np.sin(theta)
    origin=np.minimum(s,start)*a+R*(a*si+side*(1.-co))
    axis=a*co+side*si
    n=travel(b,a,axis)
    h=np.cross(n,axis)
    w=np.radians(CLOCK['P4'][0]+s*delta[:,None,None]/L[:,[-1],None])
    ca,sa=np.cos(w),np.sin(w)
    u,g=h*ca+n*sa,n*ca-h*sa
    for k,(x,y,d)in ref.pre.items():
        assert ref.post[k]==ref.pre[k]and np.hypot(x,y)+d*.5<8.4
        pts=origin+u*x+g*y
        # Radius from neutral axis <= 6.11, twist rate < 0.00041 rad/mm,
        # bend curvature <= 1/26. Thus speed <= 1.25 and acceleration
        # <= 0.05 in each interval. Always split at the change of curvature.
        yield Cloud('P4-'+k,pts,d*.5,1.26*TO/120.,.001)
    tail=apply(INV,cloud(p,t,r,A,L,TO,141.09997,.46))
    yield Cloud('P4-end',tail,8.4,.46,.0012)

def verify():
    from .strand_path import carrying,spans
    for e in [-106.,E0,-51.]:
        q=carrying();q[4]=e
        from a350 import flex
        path=flex.paths(q,only={'P4'},n=10)['P4']
        a=spans(q)['P4']
        for x in through(np.array([[e,0.,0.]]),path.p[None]):
            if x.k=='P4-end':continue
            s=np.sort(np.r_[np.linspace(0.,TO,121),a.axis.lengths[1]])
            diff=mag(a.coords(x.k[3:],s)-apply(F if e==E0 else a.F@C,x.x[0]))
            assert diff.max()<1.e-6
def main(step=1):
    verify()
    m=Sixth()
    w=fixed(m)
    v,p=blocks('P4')
    keys=np.unique(np.r_[np.arange(len(v))[::step],v[:,0].argmin(),v[:,0].argmax()])
    n=0;result={};start=perf_counter()
    def check(a,b,note=''):
        g,h=gap(a,b)
        key=(a.k,b.k,note)
        if key not in result or g<result[key][0]:
            result[key]=(g,float(e[h[0],0])if h is not None else '')
    for e,j in groups(v[keys],p[keys]):
        flex=moving(m,e[:,0])
        for a,b in combinations(flex.values(),2):check(a,b)
        for a in flex.values():
            for b in w.values():
                if a.k=='C02-S2'and b.k.startswith('Y22-S-'):
                    check(a.reduced(True),b,'接面后移≤4.2')
                else:check(a,b)
        for a in through(e,j):
            for b in (*flex.values(),*w.values()):check(a,b)
        n+=len(e)
        if n%2500<len(e)or n==len(keys):
            print(n,round(perf_counter()-start,2),min((q,k)for k,q in result.items()),flush=True)
    rows=sorted([[*k,floor(h),x]for k,(h,x)in result.items()],key=lambda row:row[3])
    print(len(rows),rows[:5],flush=True)
    assert n==len(keys)and len(rows)==138 and rows[0][3]>.028
    if step==1:
        save('FlexPairs','段A 段B 接面排除 余量下界至0.48mm J5_deg',rows,P)
        write(P/'FlexPairs.json',dict(poses=n,batch_sha=batch()[3],pairs=len(rows),min_mm=rows[0][3],
          scope='Three moving M6 leads against the nine other Y22 routes and each other. All 12 against eight cores on P4 s=0..32 and R8.4 parent thereafter. Immediate split-face exclusions recorded in CSV. Does not test crimp internals, cable tolerance, abrasion, force, flex life or unlisted poses.'))
if __name__=='__main__':
    import sys
    main(int(sys.argv[1])if len(sys.argv)>1 else 1)
