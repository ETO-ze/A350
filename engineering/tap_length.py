"""Length at a fixed moving-axis station. Do not count the old coarse motor stub twice."""
from functools import lru_cache
import numpy as np
from .tap_sweep import blocks,split,angles,FIX,RAMP
from .tap_shoulder import FIX as LOCK2,RAMP as R2
from .strand_path import spans,unit,travel,CLOCK,Leg,carrying
from .tap_base import TOP,save
from .tap_lead import floor
from a350 import flex

@lru_cache(None)
def refs():return spans()
def clock(tag):
    a=refs()[tag]
    lock,ramp={'P2':(LOCK2,R2),'P3':(FIX,RAMP)}[tag]
    return a.residual/a.L,lock,ramp

def phase(tag,s,L,res):
    a,lock,ramp=clock(tag)
    q=np.clip((s-lock)/ramp,0.,1.)
    f=.5*ramp*q*q+np.maximum(s-lock-ramp,0.)
    slope=(res-a*L)/(L-lock-.5*ramp)
    return np.radians(CLOCK[tag][0]+a*s+slope*f),np.radians(a+slope*q)
def offsets(tag,keys):
    ref=refs()[tag]
    left=np.array([ref.pre[k][:2] for k in keys])
    return left,np.array([ref.post.get(k,ref.pre[k])[:2]for k in keys])-left

def bending(t,r,A):
    n=np.zeros_like(t[:,0]);n[:,2]=1.
    M=np.zeros((len(t),t.shape[1]*2-1,2))
    for i in range(t.shape[1]-1):
        a,b=t[:,i:i+2].transpose(1,0,2)
        h=np.cross(n,a)
        kd=unit(b-a*np.cos(A[:,i,None]))/r[:,i,None]
        M[:,i*2+1,0]=(h*kd).sum(1)
        M[:,i*2+1,1]=(n*kd).sum(1)
        n=travel(n,a,b)
    return M

def integral(tag,keys,v,p,lo=0.,hi=None,n=8):
    t,r,A,S=split(p)
    M=bending(t,r,A)
    delta=angles(tag,v,t)
    L=S[:,-1]
    ref=refs()[tag]
    blend,duration=ref.start,ref.blend
    start,shift=offsets(tag,keys)
    w,z=np.polynomial.legendre.leggauss(n)
    a,b,c=clock(tag)
    assert min(L)>blend+duration
    if hi is not None:assert min(L)>np.max(hi)>np.max(lo)
    cuts=np.sort(np.hstack([S,np.tile([0.,b,b+c,blend,blend+duration],(len(p),1))]),axis=1)
    cuts=np.clip(cuts,lo,hi)
    mid=(cuts[:,1:]+cuts[:,:-1])*.5
    half=(cuts[:,1:]-cuts[:,:-1])*.5
    idx=np.sum(mid[:,:,None]>S[:,None,:-1],axis=-1)
    K=M[np.arange(len(p))[:,None],idx]
    # In an untwisted moving frame H and N only have axial derivatives.
    # Axial velocity = 1 - curvature dot offset. Orthogonal velocity is
    # the section blend rate plus the instantaneous clocking contribution.
    val=np.zeros((len(p),len(keys)))
    for u,weight in zip(w,z):
        s=mid+u*half
        ang,rate=phase(tag,s,L[:,None],delta[:,None])
        ca,sa=np.cos(ang),np.sin(ang)
        ku=(K[:,:,0]*ca+K[:,:,1]*sa)[:,:,None]
        kv=(K[:,:,1]*ca-K[:,:,0]*sa)[:,:,None]
        angle=np.clip((s-blend)/duration,0.,1.)*np.pi
        x,y=(start+(.5-.5*np.cos(angle))[:,:,None,None]*shift).transpose(3,0,1,2)
        dx,dy=((.5*np.pi/duration*np.sin(angle))[:,:,None,None]*shift).transpose(3,0,1,2)
        velocity=np.sqrt((1.-ku*x-kv*y)**2+(dx-rate[:,:,None]*y)**2+(dy+rate[:,:,None]*x)**2)
        val+=np.einsum('...i,...ij->...j',half*weight,velocity)
    return val

def ranges(tag,keys,lo=0.,hi=None,shift=None):
    v,p=blocks(tag)
    ref=refs()[tag];q=carrying()
    setting=np.array([[q[1 if tag=='P2'else 2],q[3],0.]])
    pts=flex.paths(q,only={tag})[tag].p[None,:,:]
    witness=integral(tag,keys,setting,pts,lo,hi,12)[0]
    other=np.array([Leg(ref,k,lo,ref.L if hi is None else hi).nodes(4.)[3].sum()for k in keys])
    assert abs(witness-other).max()<1.e-5,(tag,keys,witness,other)
    def calc(i,n):
        x,y=lo,hi
        if shift is not None:
            assert len(shift)==len(p) and (hi is None or lo==0.)
            if hi is None:x=lo+shift[i,None]
            else:y=hi+shift[i,None]
        return integral(tag,keys,v[i],p[i],x,y,n)
    vals=np.vstack([calc(slice(j,j+640),8)for j in range(0,len(p),640)])
    i=np.unique(np.r_[vals.argmin(0),vals.argmax(0),np.arange(0,len(p),211)])
    tight=calc(i,16)
    err=abs(tight-vals[i]).max()
    assert err<.00001,(tag,err)
    print(tag,len(p),keys,'refinement',float(err),flush=True)
    rows=[]
    for k,base,m in zip(keys,witness,vals.T,strict=True):
        j,h=m.argmin(),m.argmax()
        rows.append([tag,k,lo,hi if hi is not None else 'end',round(base,6),floor(m[j]),-floor(-m[h]),
            -floor(-max(0.,m[h]-base)),-floor(-(m[h]-m[j])),*v[h].round(6),*v[j].round(6)])
    return rows

HEAD='区段 线名 起站_mm 末站_mm 参考长_mm 最短_mm 最长_mm 增长_mm 变化_mm 最长角 最长J4 最长用R350 最短角 最短J4 最短用R350'
def main():
    where=TOP/'Bus1'
    where.mkdir(exist_ok=True)
    z=ranges('P2',['C01','AX-05','AX-06'])
    save('Growth',HEAD,z,where)
    print(z,flush=True)
if __name__=='__main__':main()
