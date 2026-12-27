"""Explicit cylindrical keep-out for P5 in G6 over the full J6 interval.

Instead of relying on the orientation of one shot, bound the entire sector
occupied by each arc and by the translating turnaround. The latter's sector
is evaluated at regular polar steps with the geometric chord loss deducted.
"""
from .fan_geometry import Form,fan,D,dense,norm,save
from a350.loom import LIMITS
import math
import numpy as np
from a350.vision import write

R=89.;B=29.
def ring(p,lo,hi,d):
    # In the J6 frame azimuth a has (u,v)=(-R*sin(a),-R*cos(a)).
    # Each sector is at most 265 degrees wide.
    m=(lo+hi)*.5
    q=np.arctan2(-p[:,0],-p[:,2])
    phi=np.maximum(0.,abs((q-m+np.pi)%(2*np.pi)-np.pi)-(hi-lo)*.5)
    r=np.hypot(p[:,0],p[:,2])
    return np.sqrt((r-R)**2+2.*R*r*(1.-np.cos(phi))+(p[:,1]-d)**2)
def check(side,port5,n=440):
    x0,x1=LIMITS[5]
    lo,hi=np.radians([207.-x1*.5,207.-x0*.5])
    # Bound all centreline points of the continuous free runs by samples.
    # 0.01 mm extra per trace covers the cubic sample chord error.
    groups=fan.fixed(100,side,port5)
    step=.24
    pts={k:dense(v.p,step)for k,v in groups.items()}
    lens=[len(p)for p in pts.values()]
    loc=np.vstack(list(pts.values()))
    g0=ring(loc,math.radians(135.-x1),hi,39.)
    g1=ring(loc,18./R,hi,97.)
    g2=ring(loc,0.,18./R,97.)
    g3=np.full(len(loc),999.)
    # A fixed point on the return has velocity wrt polar parameter at
    # most B, since B²(sin²+cos²)=B². The union is Lipschitz as well.
    # Points whose radial or axial projection already gives a larger
    # distance than both straight sectors cannot control separation.
    for start in range(0,len(loc),1200):
        p=loc[start:start+1200]
        q=np.linspace(0.,np.pi,n+1)[:,None]
        delta=B/R*np.sin(q)
        g3[start:start+len(p)]=np.min(ring(p,lo+delta,hi+delta,68.-B*np.cos(q)),axis=0)-B*np.pi/(2*n)
    out=[];idx=0
    for k,p in pts.items():
        it=slice(idx,idx+len(p));idx+=len(p)
        # Exclude only the common K26 run-in, not the returning cylinder.
        cut=g2[it].copy()
        if not k.startswith('Q'):
            # Chord-length indexing may include one more sample. Cutting
            # at 17.5 keeps the remaining arc more conservative than 18.
            mask=np.r_[0.,np.cumsum(norm(np.diff(p,axis=0)))]<17.5
            cut[mask]=999.
        free=np.minimum(g1[it],cut)
        dist=np.minimum(np.minimum(g0[it],g3[it]),free)
        pad=8.4+groups[k].radius+.5*step+.01
        out.append([side,port5,k,*np.round(np.array([min(g0[it]),min(g3[it]),min(free),min(dist)])-pad,4),
                   *p[dist.argmin()].round(3)])
    return out

def main():
    records=[]
    for side,port5 in [(0.,10.5),(0.,5.),(-10.,10.5),(10.,10.5)]:
        group=check(side,port5)
        print(side,port5,min(group,key=lambda x:x[6]),flush=True)
        assert min(r[6]for r in group)>1.
        records.extend(group)
    save('Ring','M8偏移 5号口退距 线号 入口圆弧下界_mm 回转端下界_mm 出口圆弧下界_mm 最小下界_mm 近点u 近点d 近点v',records)

if __name__=='__main__':main()
