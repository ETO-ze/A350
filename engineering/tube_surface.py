"""Long-wire STEP surfaces.

Avoid kernel sweep approximations on multi-metre, tightly returning curves.
Use one cubic Hermite rail and two transverse vector fields. Each transverse
section is the affine image of a rational unit circle. Bound radius variation
and skew from Bernstein controls over whole spline intervals.
"""
from math import comb,pi
import numpy as np
from OCP.gp import gp_Pnt
from OCP.Geom import Geom_BSplineSurface
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.TColStd import TColStd_Array2OfReal,TColStd_Array1OfReal,TColStd_Array1OfInteger
from OCP.TopoDS import TopoDS
from OCP.BRepLib import BRepLib
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeWire,
  BRepBuilderAPI_MakeEdge,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid)
from .comb_step import polygon
from .strand_path import unit,mag,travel

def prod(P,Q):
    """Control values of the dot product of two vector Bezier curves."""
    n=P.shape[1]-1;m=Q.shape[1]-1
    c=np.zeros((len(P),n+m+1))
    for i in range(n+1):
        for j in range(m+1):
            c[:,i+j]+=comb(n,i)*comb(m,j)/comb(n+m,i+j)*np.einsum('ni,ni->n',P[:,i],Q[:,j])
    return c

def fields(cs,div):
    x=cs.x
    t=np.r_[(x[:-1,None]+np.diff(x)[:,None]*np.arange(div)/div).ravel(),x[-1]]
    d=cs(t,1);v=unit(d)
    u=np.zeros_like(d)
    u[0]=unit(np.cross(v[0],np.eye(3)[abs(v[0]).argmin()]))
    for j in range(1,len(v)):u[j]=travel(u[j-1],v[j-1],v[j])
    assert mag(v[1:]-v[:-1]).max()<.43 and max(abs(mag(u)-1.))<1.e-9
    a=t[:-1];b=t[1:]
    h=(b-a)[:,None]
    mid=(a+b)/2.
    am=cs(mid,2);adj=cs(mid,3)*h*.5
    def cubic(y,lo,hi):
        return np.stack([y[:-1],y[:-1]+lo*(h/3.),y[1:]-hi*(h/3.),y[1:]],axis=1)
    def plane(U):
        def deriv(ax,y,acc):
            return -ax*np.sum(y*acc,axis=1)[:,None]/np.sum(ax*ax,axis=1)[:,None]
        return cubic(U,deriv(d[:-1],U[:-1],am-adj),deriv(d[1:],U[1:],am+adj))
    C=cubic(cs(t),d[:-1],d[1:])
    E=plane(u);F=plane(np.cross(v,u))
    G=np.diff(C,axis=1)*3./h[:,None,:]
    err=np.abs(prod(E,F))+np.maximum(abs(prod(E,E)-1.),abs(prod(F,F)-1.))
    delta=err.max()
    assert delta<.01
    loss=delta/(1.+np.sqrt(1.-delta))
    vmin=np.min(np.einsum('nij,nj->ni',G,unit(C[:,-1]-C[:,0])))
    assert vmin>.95
    skew=np.sqrt(prod(E,G)**2+prod(F,G)**2).max()/vmin
    # Positive orientation on the swept disk. Project the centre tangent
    # out of the transverse plane using its Gram eigenvalue bounds. Bound
    # every disk-point velocity by the two derivative control nets.
    dE=3.*np.diff(E,axis=1)/h[:,None,:];dF=3.*np.diff(F,axis=1)/h[:,None,:]
    angular=float(np.hypot(mag(dE),mag(dF)).max())
    normal_speed=vmin*np.sqrt(1.-skew**2/(1.-delta))
    # Integral over the elliptical swept disks. The odd terms over the disk
    # vanish. Degree 8 on every interval, so five Gauss nodes suffice.
    z,w=np.polynomial.legendre.leggauss(5)
    area=0.
    for a0,wt in zip(.5*(1+z),.5*w):
        coeff=lambda n:np.array([comb(n,i)*a0**i*(1.-a0)**(n-i)for i in range(n+1)])
        s=coeff(3);r=coeff(2)
        dot=lambda u,v:np.einsum('nij,i->nj',u,v)
        area+=wt*np.sum(np.cross(dot(E,s),dot(F,s))*dot(G,r)*h)
    def flatten(z):return np.vstack((z[:,:3,:].reshape((-1,3)),z[-1,-1]))
    return t,*map(flatten,(C,E,F)),float(loss),float(skew),float(area),float(normal_speed),angular

def make(cs,r,debug=False):
    for step in (1,2,3,4):
        t,C,E,F,err,skew,area,vmin,rot=fields(cs,step)
        if max(err,skew)*r<.0004:break
    else:raise ValueError(('tube resolution',err,skew))
    assert vmin-r*rot>.70
    if debug:print('net',step,len(t),len(C),err*r,skew*r,area,flush=True)
    poles=TColgp_Array2OfPnt(1,len(C),1,9)
    weights=TColStd_Array2OfReal(1,len(C),1,9)
    ring=[(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1),(1,0)]
    for j,(u,v)in enumerate(ring,1):
        w=1./np.hypot(u,v)
        for i,p in enumerate(C+r*(u*E+v*F),1):
            poles.SetValue(i,j,gp_Pnt(*p));weights.SetValue(i,j,w)
    def real(v):return polygon(v,TColStd_Array1OfReal)
    def integer(v):return polygon(v,TColStd_Array1OfInteger)
    geom=Geom_BSplineSurface(poles,weights,real(t),real([0.,1.,2.,3.,4.]),
         integer([4]+[3]*(len(t)-2)+[4]),integer([3,2,2,2,3]),3,2)
    assert geom.IsVClosed()
    if debug:print('geometry',geom.Bounds(),flush=True)
    body=BRepBuilderAPI_MakeFace(geom,1e-7)
    if not body.IsDone():raise ValueError('surface')
    join=BRepBuilderAPI_Sewing(1.e-6)
    join.Add(body.Face())
    for x in (t[0],t[-1]):
        circle=geom.UIso(x)
        w=BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(circle).Edge()).Wire()
        join.Add(BRepBuilderAPI_MakeFace(w,True).Face())
    join.Perform()
    assert join.NbFreeEdges()==join.NbMultipleEdges()==0
    shell=TopoDS.Shell_s(join.SewedShape())
    solid=BRepBuilderAPI_MakeSolid(shell).Solid()
    assert BRepLib.OrientClosedSolid_s(solid)
    if debug:print('solid',flush=True)
    return solid,dict(radius_dev_mm=round(err*r,8),axial_dev_mm=round(skew*r,8),
         exact_volume_mm3=area*pi*r*r,knots=len(t),normal_speed_min=round(vmin-r*rot,7))
