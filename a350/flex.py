"""Q1-B, wrist flex loop between the forearm clamp and A54.

One admissible constant-length dress path per pose, not a prediction of the
shape taken by an elastic strand. Use as a cold jig reference. Re-measure the
real loop before energising. The pose domain is narrower than J5 hard limits.
"""
import math
import numpy as np
from . import wrist, dress, spec as s
from .kinematics import rx

DOMAIN=(-106.,-51.)
LENGTH=141.10
LUG=32.
RUNOUT=28.
FORM=33.
def trim(p,form):
    # Same sequential sharing of tangent distances as dress.round_path.
    # Use arc lengths here. The sample count must not change the setting.
    diff=np.diff(p,axis=0)
    lens=np.linalg.norm(diff,axis=1)
    u=diff/lens[:,None]
    a=np.arccos(np.clip((u[1:]*u[:-1]).sum(1),-1.,1.))
    h=np.tan(.5*a)
    d=h*form
    for i,z in enumerate(lens):
        section=slice(max(i-1,0),i+1)
        d[section]*=min(1.,.975*z/d[section].sum())
    st=lens.copy()
    st[1:]-=d;st[:-1]-=d
    return st,d/h,a,u

def elbow(angle):
    """G4 frame. End is at the rotating guide centre in G5."""
    e=float(angle)
    if not DOMAIN[0]<=e<=DOMAIN[1]:raise ValueError('J5 outside Q1-B dressing range')
    M=rx(e)[:3,:3]
    p=np.array([-89.,0.,89.])/math.sqrt(2.)+[0.,39.,0.]
    v=np.array([1.,0.,1.])/math.sqrt(2.)
    k=e+79.
    return np.array([[-47.,164.,0.],[-47.,164.+LUG,0.],[-102.,209.+.4*k,.5+.74*k],
           M@(p-RUNOUT*v)+[0.,s.FORE,0.],M@p+[0.,s.FORE,0.]])

def solve(angle):
    p=elbow(angle)
    def at(x):
        p[2,0]=x
        st,r,a,_=trim(p,FORM)
        return st.sum()+r@a-LENGTH
    lo,hi=-116.,-88.
    left,right=at(lo),at(hi)
    if left<0 or right>0:raise ValueError(('slack',angle,left,right))
    for i in range(18):
        x=lo+(hi-lo)*np.clip(left/(left-right),.035,.965)
        err=at(x)
        if abs(err)<.00002:return p
        if err>0:lo,left=x,err
        else:hi,right=x,err
    raise ValueError(('length',err))

def profile(e,n=10):
    p,r=dress.round_path(solve(e),FORM,n)
    return dress.Path('P4',p,8.4,r,'4','Rubber','K16 ↔ A54 / Q1-B')

def paths(q,F=None,*,only=None,n=10,**opts):
    if only and set(only)=={'P4'}:return {'P4':profile(q[4],n)}
    data=wrist.paths(q,F,only=only,n=n,**opts)
    if 'P4'in data:data['P4']=profile(q[4],n)
    return data

def unit(p):
    return p/np.linalg.norm(p,axis=-1,keepdims=True)

def roll(tangents,start,end):
    """Endpoint residual angle after discrete parallel transport, degrees.

    Each round bend lies in one plane, so its net transport is precisely the
    shortest rotation between its tangents. Rotate from transported start
    normal to the specified end mark, positive about the final tangent.
    """
    def transverse(t,n):return unit(n-np.dot(t,n)*t)
    z=unit(np.array(tangents,float))
    v=transverse(z[0],start)
    q=transverse(z[-1],end)
    for a,b in zip(z,z[1:]):
        c=1.+np.dot(a,b)
        if c<1.e-9:raise ValueError('parallel transport needs intermediate tangent')
        v=v-(np.dot(v,b)/c)*(a+b)
    return math.degrees(math.atan2(np.dot(z[-1],np.cross(v,q)),np.dot(v,q)))
