"""P0, from the table gland to stationary tap Y11 and the entry of P1.

Comb.csv supplies cubic Hermite control stations for the cold assembly.
Y and Z are offsets from (-424+s,-117,56). The bore exit offsets (u,v)
become (v,-u) by parallel transport around a 90-degree shoulder of R70.
This module never inserts a hard comb into the moving cable assembly.
"""
from dataclasses import dataclass
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial import cKDTree
from numpy.polynomial.legendre import leggauss
import numpy as np
import math,itertools
from .flex_pack import D,save,read,profile,requirement
from a350.vision import write

COL={'SL7':'606876','SL8':'8097ab','C01':'2c6eb9','C02':'238e82','EM':'1b2734','AHLOCK':'deb656',
     'AHUNLOCK':'bb2838','AH3':'8e99ac','AH4':'617894','AH5':'3582c7'}
def rgb(key):
    if key.startswith('AX-'):return 'b3172e'if int(key[-2:])%2 else '24272a'
    return COL[key]
@dataclass
class Run:
    name:str
    diam:float
    u:float
    v:float
    cs:object
    end:float
    @property
    def tail(self):return 128.+math.pi/2*(70.-self.u)
    def pos(self,s,nu=0):
        x=np.atleast_1d(s)
        p=np.c_[x-424 if nu==0 else np.full(len(x),int(nu==1)),self.cs(x,nu)]
        if nu==0:p-=[0,117,-56]
        return p
    def length(self,start=0.,stop=None,n=16):
        z=self.cs.x
        stop=self.end if stop is None else stop
        assert 0<=start<stop<=self.end
        pts=np.r_[start,z[(z>start)&(z<stop)],stop]
        L=pts[:-1,None];R=pts[1:,None]
        x,w=leggauss(n)
        p=self.cs(((R+L)+(R-L)*x[None,:])*.5,1)
        return float(np.sum((R-L)*np.sqrt(1+(p*p).sum(2))*.5*w[None,:]))

def read_runs():
    G={r[0].replace('-A',''):list(map(float,r[4:7]))for r in read(D/'P0.csv')[1:]}
    records=read(D/'Comb.csv')[1:]
    A=profile(0)
    angle=math.radians(float(read(D/'Reclock.csv')[1][1]))
    c,h=math.cos(angle),math.sin(angle)
    rot=np.array([[c,-h],[h,c]])
    assert set(r[0]for r in records)==set(G)==set(A)|{'AX-01','AX-02'}
    runs={}
    for k,(u,v,diameter) in G.items():
        data=np.array([list(map(float,r[1:]))for r in records if r[0]==k])
        d,x,y,z,a,b=data.T
        assert np.ptp(d)==0
        assert d[0]<=diameter
        cs=CubicHermiteSpline(x,np.c_[y,z],np.c_[a,b],extrapolate=False)
        assert np.allclose(cs(0.),[v,-u])and not np.any(cs(0.,1))
        t=Run(k,float(d[0]),u,v,cs,x[-1])
        if k in A:
            assert t.end==424 and t.diam==A[k][2]
            assert np.allclose(cs(t.end),rot@A[k][:2],atol=2.e-7)
            assert max(abs(cs(t.end,1)))<1.e-7
        else:assert t.end==370 and t.diam==2.30
        runs[k]=t
    return runs
def limits(runs,step=.05):
    # The two derivative components on each interval are quadratic. Their
    # Bezier controls bound the vector norm by the convex hull property.
    # The second derivative is affine: check both ends of every piece.
    pts={};trees={};speed={};measures={};nearest={}
    for k,r in runs.items():
        cs=r.cs;t=cs.x
        slope=cs(t,1)
        acc=np.stack((2*cs.c[1],2*cs.c[1]+6*np.diff(t)[:,None]*cs.c[0]))
        vmax=np.max(np.linalg.norm(np.vstack((slope,slope[:-1]+.5*acc[0]*np.diff(t)[:,None])),axis=1))
        speed[k]=np.hypot(1.,vmax)
        R=min(70.-r.u,1./np.max(np.linalg.norm(acc,axis=2)))
        assert R>requirement(k)+4.5,(k,R)
        p=r.pos(np.linspace(0.,r.end,int(round(r.end/step))+1))
        pts[k]=p
        wall=11.5-r.diam*.5-np.max(np.linalg.norm(p[:,1:]-[-117.,56.],axis=1))-.5*step*vmax
        assert wall>.24,(k,wall)
        assert abs(r.length()-r.length(n=24))<1.e-6
        measures[k]=[round(v,5)for v in (r.diam,r.end,r.length(),r.length()-r.end,r.tail,r.tail-237.96,R,wall)]
        nearest[k]=(100.,'',None,None)
        trees[k]=cKDTree(p)
    pairs=[]
    for i,j in itertools.combinations(pts,2):
        radii=(runs[i].diam+runs[j].diam)/2
        dist,n=trees[i].query(pts[j],distance_upper_bound=radii+3.)
        k=dist.argmin()
        if np.isfinite(dist[k]):
            gap=dist[k]-radii
            u,v=n[k]*step,k*step
        else:gap,u,v=3.,None,None
        bound=gap-.5*step*(speed[i]+speed[j])
        assert bound>.14,(i,j,bound)
        for a,b,x,y in [(i,j,u,v),(j,i,v,u)]:
            if bound<nearest[a][0]:nearest[a]=(bound,b,x,y)
        pairs.append([i,j,round(bound,5),*[round(m,3)if m is not None else ''for m in (u,v)]])
    assert len(pairs)==231
    # When an adjacent line or arc is in the 90 degree bend, the centre
    # clearance is bounded by the radial and axial offset differences.
    elbow=min(math.hypot(r.u-t.u,r.v-t.v)-.5*(r.diam+t.diam)for r,t in itertools.combinations(runs.values(),2))
    assert elbow>.25
    out=[]
    for k,v in measures.items():
        g,b,x,y=nearest[k]
        out.append([k,*v,b,round(g,5),round(x,2),round(y,2)])
    save('CombCheck','线名 OD_mm s终_mm P0平段_mm 平段增量_mm 穿台_mm 弯段增量_mm R下界_mm 外壁下界_mm 最邻近 对线间隙下界_mm s本线 s邻线',out)
    save('CombPairs','线1 线2 表面间隙下界_mm s1样点 s2样点',pairs)
    value=dict(step_mm=step,lead_count=len(pts),pairs=len(pairs),outer_radius_mm=11.5,ELBOW_pair_mm=round(elbow,5),
           P0_min_pair_mm=min(x[2]for x in pairs),P0_min_wall_mm=min(x[7]for x in measures.values()),
           min_radius_mm=min(x[6]for x in measures.values()),max_growth_mm=max(x[3]for x in measures.values()),
           limits='Separate 90 degree elbow and straight envelope to s370 (AX-01,02) or s424. Fixed cold gauge only. Excludes M1 emergence after s370, splice body, installation tolerances, deformation, friction and connectors.')
    write(D/'Comb.json',value)
    print(value,flush=True)
    return value

if __name__=='__main__':limits(read_runs())
