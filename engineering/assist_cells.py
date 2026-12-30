"""Control hulls of the supplied STEP sweep surfaces.

A rational B-spline with positive weights lives in the convex hull of its
active poles. Every cross-section span along the nonperiodic direction has
at most degree+1 neighbouring rows of poles. Use their boxes for culling.
No meshing of a multi-metre, 1555-pole surface for a 1 mm proximity test.
"""
from functools import lru_cache
from collections import Counter
import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_BSplineSurface
from .geometry import TopoDS,TopAbs_FACE,sub,bbox,box
from .wrist_parts import distance
from OCP.TopAbs import TopAbs_VERTEX
from OCP.BRep import BRep_Tool


def ranges(shape):
    for obj in sub(shape,TopAbs_FACE):
        face=TopoDS.Face_s(obj)
        a=BRepAdaptor_Surface(face)
        if a.GetType()!=GeomAbs_BSplineSurface:
            yield bbox(obj)[None,:,:]
            continue
        p=a.BSpline()
        n,m=p.NbUPoles(),p.NbVPoles()
        if (p.IsUPeriodic()or n<=16)and(p.IsVPeriodic()or m<=16):
            yield bbox(obj)[None,:,:]
            continue
        t=(a.FirstUParameter()+a.LastUParameter())*.5
        w=(a.FirstVParameter()+a.LastVParameter())*.5
        assert p.Value(t,w).Distance(a.Value(t,w))<.000001
        poles=np.array([[p.Pole(i,j).Coord()for j in range(1,m+1)]for i in range(1,n+1)])
        if p.IsURational()or p.IsVRational():
            assert min(p.Weight(i,j)for j in range(1,m+1)for i in range(1,n+1))>0.
        if p.IsUPeriodic()or (not p.IsVPeriodic()and n<m):
            poles=poles.swapaxes(0,1)
            d=p.VDegree()
        else:d=p.UDegree()
        b=np.stack((poles.min(axis=1),poles.max(axis=1)),axis=1)
        sliding=np.lib.stride_tricks.sliding_window_view(b,d+1,axis=0)
        low=sliding[:,0].min(axis=-1)
        high=sliding[:,1].max(axis=-1)
        yield np.stack([low,high],axis=1)


def cells(shape):
    return np.concatenate(list(ranges(shape)))+np.array([[-.0001]*3,[.0001]*3])


def lower_bounds(b,c):
    return np.linalg.norm(np.maximum(c[:,0]-b[1],b[0]-c[:,1]).clip(min=0.),axis=1)


def outside(shape,c):
    # A single point of A with a ray to infinity missing every boundary
    # box of B rules out A inside B. Necessary for long returning hoses:
    # many arm parts fit inside the hose's AABB but outside its material.
    for k,v in enumerate(sub(shape,TopAbs_VERTEX)):
        p=np.array(BRep_Tool.Pnt_s(TopoDS.Vertex_s(v)).Coord())
        meet=(p>=c[:,0])&(p<=c[:,1])
        for j in range(3):
            slice_=meet[:,(j+1)%3]&meet[:,(j+2)%3]
            if not np.any(slice_&(c[:,1,j]>=p[j]))or not np.any(slice_&(c[:,0,j]<=p[j])):return True
        if k>24:break
    return False


def grid(shape,other,outer,c,at=1.):
    """Return a non-negative lower bound or None when a further check is needed.

    Subboxes cover the whole other boundary. A reverse containment possibility
    (other encloses shape) is excluded by a witness ray or an AABB.
    """
    if np.all(outer[0]>=other[0])and np.all(outer[1]<=other[1])and not outside(shape,c):
        return None
    lower=lower_bounds(outer,c)
    v=lower.min()
    if v>at:return float(v),0
    m=0
    for j in np.flatnonzero(lower<=at):
        t=box(*c[j].T.ravel())
        d=distance(t,shape)
        m+=1
        if d<=at:return None
        lower[j]=d
    return float(lower.min()),m
