"""Finite pose-set clearance of the external M4 motor lines. Dimensions in mm."""
from itertools import combinations
from time import perf_counter
import numpy as np
from scipy.spatial.distance import cdist
from .tap_forms import Fourth,Loop,mag,PIN,blocks,floor,save
from .tap_y21 import P
from .tap_length import refs
from .tap_sweep import batch
from a350.vision import write

LIMIT=.48
def distance(a,b,stop):
    # Associate only points of the same physical pose. The two AABB tests
    # use the entire pose tile. They do not interpolate between frames.
    x=np.maximum(a.lo-b.top,b.bot-a.hi)
    z=mag(np.maximum(x,0.))<stop
    if not z.any():return None
    u=np.maximum(b.lo-a.top,a.bot-b.hi)
    y=mag(np.maximum(u,0.))<stop
    if not y.any():return None
    ia=np.flatnonzero(z)
    ib=np.flatnonzero(y)
    pad=a.pad[z,None]+b.pad[y]+stop
    i,j=np.where(cdist(a.c[z],b.c[y])<pad)
    if len(i)==0:return None
    i=ia[i];j=ib[j]
    d=mag(np.maximum(0.,np.maximum(a.lo[i]-b.hi[j],b.lo[j]-a.hi[i])))
    k=d<stop
    if not k.any():return None
    i=i[k];j=j[k]
    best=(stop**2,-1,0,0)
    for l in range(0,len(i),480):
        h=i[l:l+480];q=j[l:l+480]
        delta=a.x[:,h]-b.x[:,q]
        r=np.einsum('...i,...i->...',delta,delta)
        v=r.argmin()
        m,t=divmod(int(v),len(h))
        if r[m,t]<best[0]:best=float(r[m,t]),m,int(h[t]),int(q[t])
    return None if best[1]==-1 else best

class Cloud:
    def __init__(self,k,x,r,h=0.,slack=0.):
        self.k=k;self.x=x;self.r=r;self.h=h;self.slack=slack
        self.lo=x.min(0);self.hi=x.max(0)
        self.bot=self.lo.min(0);self.top=self.hi.max(0)
        self.c=.5*(self.lo+self.hi)
        self.pad=mag(self.hi-self.lo)*.5
    def reduced(self,first):
        # Ignore only the immediate split-face neighborhood of the parent
        # cable on the mating side. All other combinations keep both ends.
        m=mag(np.diff(self.x,axis=1)).max(axis=0)
        k=int(np.searchsorted(np.cumsum(m[::1 if first else -1]),4.2))
        return Cloud(self.k,self.x[:,k:]if first else self.x[:,:-k],self.r,self.h,self.slack)
def cubic(name,pol,r):
    x=np.concatenate([pol[:,:,0],pol[:,[-1],-1]],axis=1)
    g=np.diff(x,axis=1)
    h=mag(g).max()
    a=mag(pol[:,:,1]-pol[:,:,0]-g/3.).max()
    b=mag(pol[:,:,2]-pol[:,:,3]+g/3.).max()
    return Cloud(name,x,r,h,.75*max(a,b)+.0002)
def gap(A,B,limit=LIMIT):
    # For two line segments, sample their four endpoint combinations.
    # At the minimizer, independent endpoint selections with the same
    # linear weights have expectation equal to each closest point. The
    # sum of their variances is at most (hA^2+hB^2)/4. Thus subtract it
    # from the squared minimum sampled distance before the two sag terms.
    z=.25*(A.h**2+B.h**2)
    loss=A.r+B.r+A.slack+B.slack+.00001
    stop=np.sqrt((limit+loss)**2+z)
    g=distance(A,B,stop)
    if g is None:return limit,None
    return float(np.sqrt(max(0.,g[0]-z))-loss),g[1:]
def groups4(v,p,n=192):
    # Use short angle ranges for the broadphase, all members for the minimum.
    tab=np.where(v[:,1]==0.,v[:,0],v[:,1]+150.)
    order=np.argsort(tab,kind='stable')
    for j in range(0,len(tab),n):
        a=order[j:j+n]
        while len(a):
            m=np.searchsorted(tab[a],tab[a[0]]+1.05)
            yield Loop(v[a[:m]],p[a[:m]])
            a=a[m:]
def fixture(m,f,c):
    n=len(f.v)
    wires={}
    for k,w in c.items():
        r=.60 if k.startswith('Y')else 1.15 if k.startswith('AX')else 1.30
        wires[k]=cubic('M4-'+k if k.startswith('AX-')else k,m.flex[k].sections(w,.27 if k.startswith('Y')else .42),r)
    for k,cs in m.fixed.items():
        grid=np.linspace(0.,cs.x[-1],1+int(cs.x[-1]/.17))
        p=cs(grid)
        # Conservative maximum interpolation error from the second derivative.
        t=grid[1];acc=mag(cs(cs.x,2)).max()
        wires[k]=Cloud(k,np.broadcast_to(p,(1,len(p),3)),.6,mag(np.diff(p,axis=0)).max(),t*t*acc/8.+.0002)
    return wires
def main_cloud(f,d):
    # Here we check the P3 neighborhood around the tap, not the full arm.
    # Stay within .102 mm of every point along each ideal packed centre.
    # Axis speed 1, section radius <=8.4, curvature <=1/37, twist <=.001,
    # transverse blend <.06 mm per mm, so speed is below 1.3.
    step=.155
    s=np.linspace(253.,408.,1+int(np.ceil(155./step)))
    frame=f.space(s)
    ref=refs()['P3']
    for k,info in ref.pre.items():
        if k in ('C02','AX-05','AX-06','C01'):continue
        part=s if k not in PIN else s[s<PIN[k]]
        p,t=f.core(k,s,frame)
        assert mag(t).max()<1.30
        if len(part)!=len(s):
            tail=f.pin(k)[0]
            p=np.concatenate([p[:,:len(part)],tail[:,None]],axis=1)
        yield Cloud(k,p,info[2]/2.,0.,.102)
    for k,u,first in [('C02-A',0,True),('C02-B',1,False)]:
        pts=PIN[k]+d[:,u]
        s=np.linspace(253.,pts,1+int(np.ceil((pts.max()-253.)/step))).T if first else np.linspace(pts,408.,1+int(np.ceil((408.-pts.min())/step))).T
        p,t=f.core(k,s)
        assert mag(t).max()<1.30
        yield Cloud(k,p,1.30,0.,.102)
def test(downsample=1):
    m=Fourth()
    v,p=blocks('P3')
    if downsample>1:
        idx=np.flatnonzero((np.arange(len(v))%downsample==0)|(v[:,1]!=0))
        v,p=v[idx],p[idx]
    pairs={};n=0;started=perf_counter()
    def check(a,b,mark=''):
        g,h=gap(a,b)
        k=(a.k,b.k,mark)
        if k not in pairs or g<pairs[k][0]:
            pairs[k]=(g,*(f.v[h[0],:2].round(7).tolist()if h is not None else ['','']))
    for f in groups4(v,p):
        c,d=m.form(f)
        branches=fixture(m,f,c)
        for a,b in combinations(branches.values(),2):
            if a.k=='C02-S1'and b.k.startswith('Y21-S-'):
                check(a.reduced(True),b,'接面后移≤4.2')
            else:check(a,b)
        for a in main_cloud(f,d):
            for k,b in branches.items():
                if b.k=='M4-'+a.k or (a.k=='C02-A' and k.startswith('Y21-A-')):
                    check(a.reduced(False),b,'接面前移≤4.2')
                elif a.k=='C02-B' and k.startswith('Y21-B-'):
                    check(a.reduced(True),b,'接面后移≤4.2')
                else:check(a,b)
        n+=len(f.v)
        if n%1800<len(f.v)or n==len(v):
            print(n,round(perf_counter()-started,1),min((g,k)for k,g in pairs.items()),flush=True)
    rows=[[a,b,c,floor(g),x,y]for (a,b,c),(g,x,y)in pairs.items()]
    rows.sort(key=lambda w:w[3])
    print(rows[:6],flush=True)
    if downsample==1:
        save('FlexPairs','外部段 近邻段 接面排除 余量下界至0.48mm J3_deg J4_deg',rows,P)
        write(P/'FlexPairs.json',dict(poses=len(p),batch_sha=batch()[3],pairs=len(rows),min_mm=rows[0][3],
           scope='Seven constant length leads, two fixed Y21 singles and 16 distinct P3 parent spans, from 253 to 408 mm only. Immediate butt-face exclusions recorded in CSV. No crimp internals, tolerance, wear or dynamic physical validation.'))
    assert n==len(v)and len(rows)==180 and rows[0][3]>.01,(n,len(v),len(rows),rows[:1])
if __name__=='__main__':
    import sys
    test(int(sys.argv[1])if len(sys.argv)>1 else 1)
