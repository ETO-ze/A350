"""Q1-C smooth paths. Independent arc lengths, bend and clearance bounds."""
from functools import lru_cache
import itertools
import math
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial import cKDTree
from numpy.polynomial.legendre import leggauss
from a350 import fan
from .flex_pack import read,save,D,requirement
from a350.vision import write

def norm(x):
    return np.linalg.norm(x,axis=-1)
def length(c):
    return float(norm(np.diff(c,axis=0)).sum())
class Form:
    def __init__(self,g):
        self.g=g
        t=np.arange(len(g.points))*g.h
        self.cs=CubicHermiteSpline(t,g.points,g.slopes,extrapolate=False)
        self.pos=lambda t,n=0:self.cs(np.atleast_1d(t),n)
        self.end=t[-1]
        assert np.max(abs(self.pos(np.linspace(0,self.end,(len(t)-1)*12+1))-g.sample()[1:-1]))<1.e-8
    def measure(self,n=16):
        t=self.cs.x
        z,w=leggauss(n)
        pts=t[:-1,None]+self.g.h*.5*(z+1.)
        return float((norm(self.cs(pts,1))@w).sum()*.5*self.g.h+10.+norm(self.g.points[-1]-self.g.plug))
    def bound(self,parts=180):
        # On each small interval acceleration is affine and velocity is a
        # quadratic Bezier. Bound curvature by |v × a| / |v|^3. Endpoint
        # derivatives are C2 within the spline, G1 at the straight tails.
        t=np.linspace(0,self.end,parts*(len(self.cs.x)-1)+1)
        h=t[1]-t[0]
        v=self.cs(t,1);a=self.cs(t,2)
        mid=self.cs(t[:-1]+h*.5,1)
        vctrl=np.stack((v[:-1],v[:-1]+h*.5*a[:-1],v[1:]))
        # Maximum projection bound from the convex hull of velocity
        # controls. The scalar projection also gives a lower speed bound.
        speed=float(norm(vctrl).max())
        low=np.sum(vctrl*mid,axis=2).min(axis=0)/norm(mid)
        curv=np.maximum(norm(np.cross(vctrl,a[:-1])),norm(np.cross(vctrl,a[1:]))).max(axis=0)/low**3
        assert low.min()>.25
        return float(1./curv.max()),speed
def dense(p,step):
    x=np.r_[0.,np.cumsum(norm(np.diff(p,axis=0)))]
    t=np.linspace(0.,x[-1],int(np.ceil(x[-1]/step))+1)
    return np.column_stack([np.interp(t,x,a)for a in p.T])
def measure(step=.08,side=0.,port5=fan.wrist.PORT5):
    out=[];pts={};rad={};L={};stations=[]
    for k,g in fan.guides(side,port5).items():
        c=Form(g)
        l=c.measure()
        assert abs(l-c.measure(23))<1.e-6
        r,v=c.bound()
        direct=norm(g.anchor-g.points[0]),norm(g.plug-g.points[-1])
        out.append([k,g.dia,l,r,requirement(k),r-requirement(k),*direct])
        mid=c.pos(np.linspace(0,c.end,int(np.ceil(c.end*v/step))+1))
        pts[k]=np.vstack((dense(np.array([g.anchor,g.points[0]]),step)[:-1],mid,
                     dense(np.array([g.points[-1],g.plug]),step)[1:]))
        assert np.max(norm(np.diff(pts[k],axis=0)))<step+1.e-7
        L[k]=l;rad[k]=g.dia/2
    for k in ('SL7','SL8'):
        p=fan.sensor(k,401)
        r='Q'+k
        pts[r]=dense(p,step)
        L[r]=length(p)
        rad[r]=2.25
        out.append([r,4.5,L[r],fan.PIGTAIL_R,13.5,fan.PIGTAIL_R-13.5,norm(p[1]-p[0]),norm(p[-1]-p[-2])])
    # The largest chord deviation on the SQ elbows at 400 segments over
    # 90 degrees is below 0.00004. Deduct an extra 0.0002 for both traces.
    pairs=[]
    tree={k:cKDTree(p)for k,p in pts.items()}
    for i,j in itertools.combinations(pts,2):
        lim=rad[i]+rad[j]
        s,ix=tree[i].query(pts[j],distance_upper_bound=lim+6.)
        m=s.argmin()
        lower=min(s[m]-lim,6.)-step-.0002
        point=list(pts[j][m].round(4))if np.isfinite(s[m])else['','','']
        pairs.append([i,j,round(lower,5),*point])
    for k,p in pts.items():
        x=np.r_[0.,np.cumsum(norm(np.diff(p,axis=0)))]
        assert abs(x[-1]-L[k])<.002
        for s in np.r_[np.arange(0.,L[k]-.25,10.),L[k]]:
            stations.append([k,round(s,4),*[round(float(np.interp(s,x,a)),4)for a in p.T]])
    return out,pairs,stations
def main():
    out,pairs,stations=measure(.035)
    print([(k,round(l,3),round(r,3))for k,_,l,r,*_ in out])
    print('pairs',len(pairs),min(pairs,key=lambda v:v[2]))
    assert min(t[5]for t in out)>2. and min(t[2]for t in pairs)>.35
    save('FanShape','线名 OD_mm 自由长度_mm R下界_mm 选型目标_mm R余量_mm 起点直段_mm 终点直段_mm',[[k,*np.round(v,4)]for k,*v in out])
    save('FanGap','线1 线2 表面间隙下界_mm 线2近点u 线2近点d 线2近点v',pairs)
    save('FanJig','线名 弧长_mm u_mm d_mm v_mm',stations)
    probes=[]
    for side,gap in [(-10.,10.5),(-5.,10.5),(0.,5.),(0.,10.5),(5.,10.5),(10.,10.5)]:
        out,pairs,_=measure(.075,side,gap)
        r={k:v for k,*v in out}
        wave=min(pairs,key=lambda v:v[2])
        passed=min(v[5]for v in out)>0. and wave[2]>=0.
        probes.append([side,gap,round(r['EM'][2],3),round(r['AH5'][2],3),*wave[:3],
                       '满足本项' if passed else '重排'])
    save('FanProbe','M8横移_mm 5号口退距_mm EM弯曲R下界 AH5弯曲R下界 线1 线2 间隙下界_mm 仅限弯曲与线间',probes)
    print(probes)
if __name__=='__main__':main()
