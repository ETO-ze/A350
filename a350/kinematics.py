"""Rigid-body transformations for A350. Millimetres, degrees, right-handed axes.

All vectors are columns. Global X is right, Y points towards the pick tray.
Joint order is -Z, X, X, Y, X, Y in successive local frames. The chosen
elbow-down branch has q3 < 0. TCP is along the wrist's +Y axis.
"""
import math
import numpy as np
from . import spec as s

def transform(R=None, p=(0.,0.,0.)):
    T = np.eye(4)
    if R is not None:
        T[:3,:3] = R
    T[:3,3] = p
    return T

def offset(x=0.,y=0.,z=0.):
    return transform(p=(x,y,z))

def _cs(q):
    a = math.radians(q)
    return math.cos(a), math.sin(a)

def rx(q):
    c,k = _cs(q)
    return transform(((1,0,0),(0,c,-k),(0,k,c)))

def ry(q):
    c,k = _cs(q)
    return transform(((c,0,k),(0,1,0),(-k,0,c)))

def rz(q):
    c,k = _cs(q)
    return transform(((c,-k,0),(k,c,0),(0,0,1)))

def check_axes(q):
    if len(q)!=6 or not np.all(np.isfinite(q)):
        raise ValueError("expected six finite joint angles")
    for n,(v,(lo,hi)) in enumerate(zip(q,s.LIMITS),1):
        if not lo-1e-7 <= v <= hi+1e-7:
            raise ValueError(f"J{n} = {v:.3f} deg outside [{lo:g},{hi:g}]")
    return np.asarray(q,dtype=float)

def frames(q, *, check=True):
    if check: check_axes(q)
    a,b,c,d,e,f = q
    F0 = np.eye(4)
    F1 = rz(-a)
    F2 = F1 @ offset(z=s.SHOULDER_Z) @ rx(b)
    F3 = F2 @ offset(y=s.ARM) @ rx(c)
    F4 = F3 @ ry(d)
    F5 = F4 @ offset(y=s.FORE) @ rx(e)
    return (F0,F1,F2,F3,F4,F5,F5 @ ry(f))

def fk(q,tool="T1"):
    return frames(q)[6] @ offset(y=s.TCP[tool])

def vertical(p,yaw=0.):
    """Pose whose +Y axis points down. Positive yaw turns X towards -Y."""
    return transform(p=p) @ rz(-yaw) @ rx(-90.)

def _position(w):
    x,y,h = map(float,w)
    r = math.hypot(x,y)
    h -= s.SHOULDER_Z
    if not math.isfinite(r+h) or r<1e-5 or r>s.RADIUS+1e-6:
        raise ValueError("wrist outside the permitted horizontal annulus")
    d = (r*r+h*h-s.ARM**2-s.FORE**2)/(2*s.ARM*s.FORE)
    if abs(d)>1+1e-10: raise ValueError("unreachable wrist point")
    c = -math.acos(min(1.,max(-1.,d)))
    b = math.atan2(h,r)-math.atan2(s.FORE*math.sin(c),s.ARM+s.FORE*math.cos(c))
    return math.degrees(math.atan2(x,y)),math.degrees(b),math.degrees(c)

def ik_vertical(w,yaw=0.):
    """Analytic zero-roll wrist solution from wrist centre, including straight-wrist passage."""
    a,b,c = _position(w)
    return check_axes((a,b,c,0.,-90.-b-c,yaw-a))

def solve(pose,tool="T1",seed=None):
    """Solve a general six-DOF TCP pose, choosing the nearest valid wrist branch."""
    T=np.asarray(pose,float)
    if T.shape!=(4,4) or not np.all(np.isfinite(T)): raise ValueError("invalid target")
    R=T[:3,:3]
    if not (np.max(np.abs(R.T@R-np.eye(3)))<1e-7 and abs(np.linalg.det(R)-1)<1e-7
            and np.max(np.abs(T[3]-[0,0,0,1]))<1e-7):
        raise ValueError("target is not a proper rigid transform")
    if math.hypot(*T[:2,3])>s.RADIUS+1e-6: raise ValueError("TCP exceeds design radius")
    a,b,c=_position(T[:3,3]-s.TCP[tool]*R[:,1])
    U=(rz(-a)@rx(b+c))[:3,:3].T @ R
    angle=math.acos(max(-1.,min(1.,float(U[1,1]))))
    ref=np.array((a,b,c,0.,-60.,-a)) if seed is None else check_axes(seed)
    paths=[]
    for e in (-angle,angle):
        k=math.sin(e)
        if abs(k)<1e-8:
            if U[1,1]<0: continue
            d=math.radians(ref[3])
            f=math.atan2(U[0,2],U[0,0])-d
        else:
            d=math.atan2(U[0,1]/k,U[2,1]/k)
            f=math.atan2(U[1,0]/k,-U[1,2]/k)
        for turns in (-1,0,1):
            try:
                q=check_axes((a,b,c,math.degrees(d),math.degrees(e),math.degrees(f)+360*turns))
            except ValueError:continue
            if np.max(np.abs(fk(q,tool)-T))<1e-5:paths.append(q)
    if not paths:raise ValueError("no wrist branch satisfies limits")
    return min(paths,key=lambda q:np.linalg.norm(q-ref))

def point(q,tool="T1"):
    return fk(q,tool)[:3,3]

def jacobian(q,tool="T1"):
    F=frames(q)
    dst=(F[6]@offset(y=s.TCP[tool]))[:3,3]
    axes=[-F[1][:3,2],F[2][:3,0],F[3][:3,0],F[4][:3,1],F[5][:3,0],F[6][:3,1]]
    return np.array([np.r_[np.cross(u,dst-f[:3,3]),u] for u,f in zip(axes,F[1:])]).T
