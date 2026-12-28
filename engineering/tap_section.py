"""Exact P3 stations in the co-moving Y21 coordinate system."""
import numpy as np
from .tap_y21 import S,THETA,POSE,F,CUTS
from .tap_length import phase,refs,split,angles,travel,unit
from .tap_sweep import N
from .strand_path import mag,carrying
from a350 import flex,spec
from a350.dress import apply

V0=carrying()[2:4]
HUB=np.linalg.inv(POSE[3])@F
PIN={'C02-A':294.227079,'C02-B':356.3333333333,'AX-07':335.86950569,'AX-08':335.86950569}
def build(q):
    vals=np.atleast_2d(q)
    j=carrying()
    def path(a):
        j[2:4]=a[:2]
        return flex.paths(j,only={'P3'},n=N)['P3'].p
    return Loop(vals,np.stack([path(a)for a in vals]))
def dot(a,b):return (a*b).sum(axis=-1)
class Loop:
    def __init__(self,v,p):
        self.v=v;self.p=p
        t,r,A,L=split(p)
        self.L=L;self.t=t;self.r=r
        self.origins=np.column_stack([np.zeros(len(p)),L[:,:-1]])
        self.node=p[:,np.r_[np.arange(0,5*N, N)[:,None]+np.array([0,1]),[[5*N,5*N+1]]].ravel()[:-1]]
        self.kappa=unit(t[:,1:]-t[:,:-1]*np.cos(A[:,:,None]))
        n=np.zeros_like(t)
        n[:,0,2]=1.
        for i in range(5):n[:,i+1]=travel(n[:,i],t[:,i],t[:,i+1])
        self.n=n
        assert np.all(L[:,5]<S-7.5)and np.all(L[:,6]>S+7.5)
        x=t[:,3]
        self.delta=angles('P3',v,t)
        phi=phase('P3',S,L[:,-1],self.delta)[0]+np.radians(THETA)
        z=np.cos(phi[:,None])*np.cross(n[:,3],x)+np.sin(phi[:,None])*n[:,3]
        y=np.cross(z,x)
        self.R=np.stack([x,y,z],axis=-1)
        self.O=p[:,3*N]+x*(S-L[:,5])[:,None]
        c=np.cos(np.radians(v[:,0]));s=np.sin(np.radians(v[:,0]))
        Q=np.repeat(np.eye(3)[None],len(p),axis=0)
        Q[:,1,1]=c;Q[:,2,2]=c;Q[:,1,2]=-s;Q[:,2,1]=s
        # M maps S21 directions into G3, G is the position of the clamp.
        self.M=Q.transpose(0,2,1)@self.R
        self.G=((self.O-[0.,spec.ARM,0.])[:,None,:]@Q)[:,0]
        self.shell=self.M.transpose(0,2,1)@HUB[:3,:3]
    def g3(self,a):
        return (a-self.G[:,None,:])@self.M
    def known(self,a):
        return self.g3(apply(HUB,a))
    def space(self,s):
        s=np.broadcast_to(np.asarray(s), (len(self.v),np.shape(s)[-1]))
        assert s.min()>=0. and np.min(self.L[:,[-1]]-s)>-1.e-6
        j=(s[:,:,None]>self.L[:,None,:-1]).sum(2)
        b=np.arange(len(s))[:,None]
        d=s-self.origins[b,j]
        i=j//2
        r=self.r[b,np.minimum(4,i)];side=self.kappa[b,np.minimum(4,i)]
        a=self.t[b,i]
        n=self.n[b,i]
        phi=(d/r*(j%2))[:,:,None]
        si,co=np.sin(phi),np.cos(phi)
        t=a*co+side*si
        P=self.node[b,j]+(r[:,:,None]*(a*si+side*(1.-co)))+(d*(1-j%2))[:,:,None]*a
        kd=(side*co-a*si)*((j%2)/r)[:,:,None]
        n=travel(n,a,t)
        h=np.cross(n,t)
        ang,rate=phase('P3',s,self.L[:,[-1]],self.delta[:,None])
        ca,sa=np.cos(ang[:,:,None]),np.sin(ang[:,:,None])
        u,v=h*ca+n*sa,n*ca-h*sa
        return ((P-self.O[:,None,:])@self.R,t@self.R,u@self.R,v@self.R,dot(kd,u),dot(kd,v),rate)
    def core(self,k,s,frame=None):
        g=refs()['P3']
        name='C02'if k.startswith('C02')else k
        p,t,u,v,a,b,rate=self.space(s)if frame is None else frame
        x,y=g.pre[name][:2]
        dx,dy=np.array(g.post.get(name,g.pre[name])[:2])-[x,y]
        phi=np.pi*np.clip((np.asarray(s)-g.start)/g.blend,0.,1.)
        blend=.5-.5*np.cos(phi)
        x=x+dx*blend;y=y+dy*blend
        h=.5*np.pi/g.blend*np.sin(phi)
        derivative=t*(1.-a*x-b*y)[:,:,None]+u*(dx*h-y*rate)[:,:,None]+v*(dy*h+x*rate)[:,:,None]
        return p+u*x[...,None]+v*y[...,None],derivative
    def pin(self,k):
        P,T=self.core(k,np.array([PIN[k]]))
        return P[:,0],unit(T[:,0])
def validate():
    from .tap_paths import source
    a=build(V0)
    assert mag(a.G[0]-HUB[:3,3])<1.e-6 and np.max(abs(a.M[0]-HUB[:3,:3]))<1.e-6
    for k,i in CUTS.items():
        c=source()[k]
        p,t=a.pin(k)
        error=mag(p[0]-apply(np.linalg.inv(F),c(c.x[i])))
        turn=mag(t[0]-F[:3,:3].T@unit(c(c.x[i],1)))
        print(k,error,turn)
        assert error<1.e-5 and turn<1.e-6
    s=np.arange(.7,473.,.7)
    for k in ('AX-07','C02-A','AHLOCK'):
        raw=refs()['P3'].coords(k[:3]if k=='C02-A'else k,s)
        assert mag(apply(np.linalg.inv(F),raw)-a.core(k,s)[0][0]).max()<1.e-6
    for q in ([[ -106.,0.],[-48.,0.]], [[-101.89571,-12.],[-101.89571,20.]]):
        a=build(q)
        x=np.array([PIN[k]for k in CUTS])
        for k in ('AX-07','C02-A','AHLOCK'):
            t=a.core(k,x)[1]
            h=.0001
            d=(a.core(k,x+h)[0]-a.core(k,x-h)[0])/(2*h)
            assert mag(t-d).max()<1.e-6
    print('P3 and S21 agree at the reference knots and analytic velocities on both excursions.')
if __name__=='__main__':validate()
