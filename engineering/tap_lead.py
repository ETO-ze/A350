"""Curved round leads derived from explicit Hermite CAD stations.

The knot abscissa is a parameter in approximate mm. Use quadrature for
length. A second parametrization preserves the cubic pieces exactly.
"""
from scipy.interpolate import CubicHermiteSpline
from collections import defaultdict
from math import ceil
import numpy as np
from .strand_path import mag,unit
from .strand_check import lower,V
from .tube_surface import make,fields
from .flex_pack import read
from .geometry import valid,sub
from .export import silent,adaptive_volume
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool

def tables(path):
    data=defaultdict(list)
    for k,j,*values in read(path)[1:]:
        assert int(j)==len(data[k])
        data[k].append(list(map(float,values)))
    return {k:CubicHermiteSpline(a[:,0],a[:,1:4],a[:,4:])for k,v in data.items()for a in (np.asarray(v),)}
def dense(cs,step):
    # Insert extra knots without changing the original cubic.
    a=cs.x[:-1];b=cs.x[1:]
    t=np.r_[np.concatenate([np.linspace(x,y,max(1,ceil((y-x)/step)),endpoint=False)for x,y in zip(a,b)]),b[-1]]
    return CubicHermiteSpline(t,cs(t),cs(t,1))
def length(cs):
    x,w=np.polynomial.legendre.leggauss(10)
    a=cs.x[:-1];h=np.diff(cs.x)
    v=mag(cs(a[:,None]+h[:,None]*(1.+x)*.5,1))
    return float(h@(v@w)*.5)
def floor(d,n=6):return round(float(np.floor(d*(10**n))/(10**n)),n)

def limits(cs):
    # Project the derivative hull onto its chord. The cubic controls
    # of velocity cross acceleration bound the curvature numerator.
    s=cs.x;h=np.diff(s)[:,None]
    v0=cs(s[:-1],1);v2=cs(s[1:],1)
    v1=3.*np.diff(cs(s),axis=0)/h-v0-v2
    proj=np.einsum('ijk,jk->ij',np.stack([v0,v1,v2]),unit(np.diff(cs(s),axis=0))).min(axis=0)
    a0=2.*(v1-v0)/h;a1=2.*(v2-v1)/h
    assert proj.min()>.70
    cross=np.stack([np.cross(v0,a0),(2.*np.cross(v1,a0)+np.cross(v0,a1))/3.,
                    (np.cross(v2,a0)+2.*np.cross(v1,a1))/3.,np.cross(v2,a1)])
    lower=proj**3/np.maximum(1.e-12,mag(cross).max(axis=0))
    i=int(lower.argmin())
    return float(lower[i]),float(s[i]),float(proj.min())

class Lead:
    def __init__(self,name,diam,cs,tone,step=.7):
        self.name=name;self.diam=diam;self.col=tone
        self.cs=dense(cs,step)
        self.measured=length(self.cs)
        self.end=self.cs.x[-1];self.rad,self.critical,self.minrate=limits(dense(self.cs,.05))
        self.outer=diam/2.+.00015
        self.sol=None
    def solid(self):
        if self.sol is None:
            self.sol,self.notes=make(self.cs,self.diam/2.)
            assert valid(self.sol)and self.notes['knots']==len(self.cs.x)
            assert self.notes['radius_dev_mm']<.00012
        return self.sol
    def axes(self,head):
        i=self.cs.x[0 if head else -1]
        return self.cs(i),unit(self.cs(i,1))
    def verify(self,s):
        assert valid(s)
        faces=[BRep_Tool.Surface_s(TopoDS.Face_s(face))for face in sub(s,TopAbs_FACE)]
        g,=[f for f in faces if hasattr(f,'NbVPoles')]
        assert len(faces)==3 and g.IsVPeriodic() and g.UDegree()==3 and g.VDegree()==2
        t,A,E,F,err,skew,area,*_=fields(self.cs,1)
        assert (g.NbUKnots(),g.NbUPoles(),g.NbVKnots(),g.NbVPoles())==(len(t),len(A),5,8)
        assert max(abs(g.UKnot(k+1)-u)for k,u in enumerate(t))<1.e-8
        assert [g.UMultiplicity(k+1)for k in range(len(t))]==[4]+[3]*(len(t)-2)+[4]
        assert [g.VMultiplicity(j+1)for j in range(5)]==[2]*5
        poles=np.array([[g.Pole(k+1,i+1).Coord()for i in range(8)]for k in range(len(A))])
        weights=np.array([[g.Weight(k+1,i+1)for i in range(8)]for k in range(len(A))])
        assert abs(weights-1./mag(V)).max()<1.e-11
        r=self.diam/2.
        expected=A[:,None,:]+r*(E[:,None,:]*V[None,:,0,None]+F[:,None,:]*V[None,:,1,None])
        diff=mag(poles-expected).max()
        assert diff<2.e-8 and self.outer>r*(1.+err)+.00001
        ppm=abs(adaptive_volume(s)/(np.pi*r*r*area)-1.)*1.e6
        assert ppm<4.
        self.rings=poles
        return [self.name,len(poles)*8,round(float(diff),11),round(float(ppm),5),
            round(float(err*r),8),round(float(skew*r),8)]
def back(path):
    silent()
    r=STEPControl_Reader()
    assert r.ReadFile(str(path))==IFSelect_RetDone
    r.TransferRoots()
    return list(sub(r.OneShape()))
def separation(p,q,limit,span=0.):
    data=p.tree.sparse_distance_matrix(q.tree,p.extent+q.extent+limit+.0001,output_type='ndarray')
    i,j=data['i'],data['j']
    if span:
        assert span>0
        # A proven plane covers the adjacent pieces up to this parameter.
        keep=(p.lo[i]<=p.wire.end-span)|(q.hi[j]>=q.wire.cs.x[0]+span)
        i,j=i[keep],j[keep]
    if len(i)==0:return limit,'',''
    v=lower(p.p[i],q.p[j])-p.wire.outer-q.wire.outer-1.e-6
    a=v.argmin()
    if v[a]>=limit:return limit,'',''
    return floor(v[a]),round(float(p.lo[i[a]]),6),round(float(q.lo[j[a]]),6)
def mating(a,b,span=7.):
    p,u=a.axes(False);q,v=b.axes(True)
    assert mag(u-v)<1.e-6 and abs((p-q)@u)<1.e-6
    ecc=mag(q-p);inside=abs(a.diam-b.diam)/2.-ecc
    assert inside>-1.e-6
    for t,incoming in [(a,True),(b,False)]:
        if hasattr(t,'rings'):
            if incoming:
                off=max(0,np.searchsorted(t.cs.x,t.end-span)-1)
                pol=t.rings[3*off:]
            else:
                stop=np.searchsorted(t.cs.x,t.cs.x[0]+span)
                pol=t.rings[:3*stop+1]
            assert ((pol-p)@u*(1. if incoming else -1.)).max()<1.e-5
        else:
            # Only for the reference flat P0 centre curves. The tangent
            # and all projected control points must advance through the cut.
            cs=t.cs
            k=np.flatnonzero(cs.x[1:]>=t.end-span) if incoming else np.flatnonzero(cs.x[:-1]<=cs.x[0]+span)
            lo=cs.x[k];hi=cs.x[k+1]
            d0=cs(lo,1);d2=cs(hi,1)
            d1=3.*(cs(hi)-cs(lo))/(hi-lo)[:,None]-d0-d2
            m=np.min(np.vstack([d0,d1,d2])@u)
            bend=np.max(mag(np.vstack([(d1-d0)/(hi-lo)[:,None],(d2-d1)/(hi-lo)[:,None]])))*2.
            assert m>0. and m-t.outer*bend/m>0.
    return [a.name,b.name,round(float(ecc),8),round(float(inside),8),span]
