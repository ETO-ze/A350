"""Stationary strand-to-rigid interference screen, Q1-C reference pose.

Each swept cubic lies inside its control hull dilated by the conservative
read-back radial envelope. Compare hull boxes to rigid boxes. Resolve close
calls with a nested enclosing-ball test and Open Cascade distances. Keep a
numerical allowance; these are design-screen bounds, not assembly tolerances.
"""
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
import numpy as np
from .geometry import bbox,move
from .integrated import geometry,carrying,ids
from .strand_cad import make_all
from .strand_path import D,save,mag
from .flex_pack import read
from .strand_check import check_step
from a350.vision import write

LIMIT=1.80
EPS=.0001
def dist_box(x,y,u,v):
    return mag(np.maximum(np.maximum(u-y,x-v),0.))
def boxes(a):
    return a.min(axis=-2),a.max(axis=-2)

def halves(p):
    a,b,c,d=p
    u=(a+b)*.5;v=(b+c)*.5;w=(c+d)*.5
    x=(u+v)*.5;y=(v+w)*.5;z=(x+y)*.5
    return np.array([a,u,x,z]),np.array([z,y,w,d])

class Rigid:
    def __init__(self,k,code,shape):
        self.tag=k;self.part=code;self.shape=shape
        self.lo,self.hi=bbox(shape)
        self.alg=None
    def dist(self,p):
        if self.alg is None:
            self.alg=BRepExtrema_DistShapeShape()
            self.alg.SetDeflection(1.e-7)
            self.alg.LoadS1(self.shape)
        a=self.alg
        a.LoadS2(BRepBuilderAPI_MakeVertex(gp_Pnt(*p)).Vertex())
        assert a.Perform() and a.IsDone() and a.NbSolution()>0
        return 0. if a.InnerSolution() else a.Value()
def bodies():
    A=geometry('C6');F=carrying()
    p={r[0]:(r[1],np.array(r[5:],float).reshape(3,4))for r in read(D.parents[1]/'assembly'/'Q1C'/'Placement.csv')[1:]}
    assert len(A.items)==len(p)==512
    out=[]
    for k,i in A.items.items():
        k=ids(k,'C6');code,T=p[k];W=i.world(F)
        assert code==i.part.code and np.max(abs(W[:3]-T))<1.e-5,k
        out.append(Rigid(k,code,move(i.part.solid,W)))
    return out
def pieces(w):
    cs=w.cs
    a=cs.x[:-1];b=cs.x[1:]
    h=(b-a)[:,None]/3.
    return np.stack((cs(a),cs(a)+h*cs(a,1),cs(b)-h*cs(b,1),cs(b)),axis=1)

def test(S,P,t,r,limit=LIMIT):
    lows,highs=boxes(P)
    x=lows.min(axis=0);y=highs.max(axis=0)
    b=dist_box(x,y,np.array([s.lo for s in S]),np.array([s.hi for s in S]))-r-EPS
    for j in np.flatnonzero(b<limit):
        item=S[j]
        box=dist_box(lows,highs,item.lo,item.hi)-r-EPS
        keep=np.flatnonzero(box<limit)
        if not len(keep):continue
        low=limit;calls=0;where=''
        def search(p,a,b,depth):
            nonlocal calls,low,where
            d=dist_box(*boxes(p),item.lo,item.hi)-r-EPS
            if d>=low:return
            m=(p[0]+p[-1])*.5
            dev=mag(p-m).max()
            calls+=1
            raw=item.dist(m)-r-EPS
            val=max(float(d),raw-dev)
            if val>=low:return
            if dev<.01 or depth>16:
                low=val;where=round(float((a+b)/2.),5)
            else:
                x,y=halves(p)
                search(x,a,(a+b)/2.,depth+1)
                search(y,(a+b)/2.,b,depth+1)
        for k in keep:search(P[k],t[k],t[k+1],0)
        yield [item.tag,item.part,len(keep),calls,round(float(np.floor(low*1.e6)/1.e6),6),where]
def nearby(w,item,k,low):
    # Independent upper witness. Evaluate a point on the actual STEP
    # surface at the selected interval, then ask for the nearest rigid point.
    from scipy.optimize import minimize_scalar
    p=w.cs(k);d=item.dist(p)
    assert d>0.
    q=np.array(item.alg.PointOnShape1(1).Coord())
    a,b,u,v=w.skin.Bounds()
    assert a<=k<=b
    def skin(t):return np.array(w.skin.Value(k,float(t)).Coord())
    angles=np.linspace(u,v,33)
    scan=[mag(skin(j)-q)for j in angles]
    n=int(np.argmin(scan))
    r=minimize_scalar(lambda x:mag(skin(x)-q),method='bounded',
        bounds=(angles[max(0,n-1)],angles[min(32,n+1)]))
    surf=skin(r.x)
    hi=item.dist(surf)
    rigid=np.array(item.alg.PointOnShape1(1).Coord())
    assert abs(mag(surf-rigid)-hi)<1.e-6
    assert low<=hi<low+.035,(w.name,item.tag,low,hi)
    # Round the witness clearance up. Coordinates are for location only.
    return [w.name,item.tag,item.part,k,low,round(float(np.ceil((hi+EPS)*1.e6)*1.e-6),6),
            *surf.round(5),*rigid.round(5)]

def selftest():
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere
    s=Rigid('ball','ball',BRepPrimAPI_MakeSphere(4.).Shape())
    assert s.dist([1.,0.,0.])==0. and abs(s.dist([3.,4.,0.])-1.)<1.e-7
    for y in (0.,4.3,5.13,7.5):
        P=np.array([[[-6.,y,0.],[-2.,y,0.],[2.,y,0.],[6.,y,0.]]])
        out=list(test([s],P,[0.,12.],1.))
        if y==7.5:assert not out
        else:
            val=out[0][4]
            assert abs(val-max(-1.,y-5.))<.012 and (val>0.)==(y>5.)
def main():
    selftest()
    _,_,wires=make_all()
    check_step(wires)
    S=bodies()
    print('bodies',len(S),flush=True)
    rows=[]
    for name,w in wires.items():
        q=[[name,*r] for r in test(S,pieces(w),w.cs.x,w.outer)]
        rows.extend(q)
        print(name,len(q),sum(x[4]for x in q),min(q,key=lambda x:x[5],default=None),flush=True)
    rows.sort(key=lambda row:(row[5],row[0],row[1]))
    worst=rows[0]
    print('min',worst,'total',len(rows),sum(x[4]for x in rows),flush=True)
    assert worst[5]>.0
    save('StrandShell','段名 位号 零件号 待查区间数 CAD测距数 净距下界截至1.8mm 小区间中点参数_mm',rows)
    refs={s.tag:s for s in S}
    close=[nearby(wires[k],refs[name],a,low)for k,name,_,_,_,low,a in rows if low<LIMIT]
    save('StrandTight','段名 位号 零件号 线弧参数_mm 下界_mm 见证点距上限_mm 外皮X 外皮Y 外皮Z 刚件X 刚件Y 刚件Z',close)
    print('bracket',close[0],flush=True)
    write(D/'StrandShell.json',dict(scope='C6 at T1 lift 32, rigid Q1-C Placement versus the 22 STEP strand solids only. M01 is only an axial marker. No missing fittings, tap, sleeve, other harnesses, dynamics or installation variations.',
        pairs=len(S)*len(wires),envelopes=len(rows),CAD_queries=sum(r[4]for r in rows),
        lower_capped_mm=LIMIT,numerical_debit_mm=EPS,smallest_reported_mm=worst[5],
        witness_upper_mm=min(r[5]for r in close),below_cap=sum(r[5]<LIMIT for r in rows)))
if __name__=='__main__':main()
