"""Generalised cable loads for the six Drive jobs. SI point-mass virtual work.

The published cable shapes occupy two intersecting charts at the elbow.
The torque on a stationary coordinate needs an off-path derivative even
when that coordinate does no work. See elbow() in drive_material and the
inactive-coordinate sensitivity output. This is not a cable force solver.
"""
import json,sys,time
import numpy as np
from scipy.interpolate import CubicSpline
from .drive_material import (AT,Material,TOTAL,LUMPED,EXTRA,frames,models)
from .c6_motion import scenario
from .dynamics import grad
from a350 import spec as s
from a350.job import DT

CACHE=s.ROOT/'build'/'drive_mass'
NAMES=('T1','T2','pair','corrected','studio','R350')
GRAV=9.80665
DOMAIN=((-104.,117.),(42.,88.),(-106.,-48.),(-12.,20.),(-105.,-52.),(-117.,104.))
# Explicit stress trial at the middle of one wrist sensor strain relief.
TIP=np.array([95.,124.2,-51.])
METHODS={'fine':(9.,.25,.015),'survey':(18.,.50,.03),'tight':(4.5,.125,.0075)}
def interp(x,y):return CubicSpline(np.radians(x),np.array(y),extrapolate=False)
def chart(m,key,j,step,delta,r350=False):
    lo,hi=DOMAIN[j]
    samples=np.linspace(lo,hi,1+round((hi-lo)/step))
    elbow=key=='P3'
    if j==2:samples=np.unique(np.r_[samples,models()[0].bracket])
    if j==3:samples=np.unique(np.r_[samples,0.])
    def shape(x,d=0.):
        q=m.standard.copy()
        q[j]=x
        if j==3:q[2]=models()[0].bracket
        if elbow:q[5-j]+=d
        return m.pose(key,q,nearby=d!=0.,r350=r350)*.001
    curve=interp(samples,[shape(x)for x in samples])
    cross=None
    if elbow:
        test=[(shape(x,delta)-shape(x,-delta))/np.radians(2.*delta) for x in samples]
        cross=interp(samples,test)
    def measure(x):
        return float(np.linalg.norm(curve(np.radians(x))-shape(x),axis=1).max()*1000)
    check=max(measure(t)for t in ((samples[1:]+samples[:-1])*.5))
    print(key,j+1,len(samples),'knots, max positional midpoint difference mm',round(check,6),flush=True)
    return curve,cross,dict(route=key+('-W01E'if r350 else''),axis=j+1,samples=len(samples),tested=len(samples)-1,mid_mm=round(check,9))

class Field:
    def __init__(self,m,key,step,delta,r350=False):
        self.key=key
        self.mass=m.weights[key]
        self.index=AT[key] if key in AT else int(key[-1])
        self.reference=m.reference[key]*.001
        self.charts={}
        if key in AT:
            for j in ([2,3]if key=='P3'else [self.index]):
                self.charts[j]=chart(m,key,j,step,delta,r350)
    def local(self,q):
        if not self.charts:return self.reference[None],{}
        j=self.index
        if self.key!='P3':
            f=self.charts[j][0];r=f(q[:,j])
            return r,{j:f(q[:,j],1)}
        turn=q[:,3]!=0.0
        if turn.any() and abs(q[turn,2]-np.radians(models()[0].bracket)).max()>1e-9:
            raise ValueError('off-chart combined J3+J4 travel')
        data=np.empty((len(q),len(self.mass),3))
        J={k:np.empty_like(data)for k in (2,3)}
        for k,mask in ((2,~turn),(3,turn)):
            if mask.any():
                f,c,_=self.charts[k]
                t=q[mask,k]
                data[mask]=f(t)
                J[k][mask]=f(t,1)
                J[5-k][mask]=c(t)
        return data,J
class Rigid:
    def __init__(self,n,mass,pos):
        self.mass=np.array([mass])
        self.index=n
        self.r=np.array(pos,dtype=float)[None,None,:]*.001
        self.key='rigid'
    def local(self,q):return self.r,{}

class Sequence:
    def __init__(self,job):
        qd=np.array([f.q for f in job.frames])
        self.q=np.radians(qd)
        self.speed=grad(self.q);self.n=len(qd)
        F=np.array([frames(x)for x in qd])
        self.R=F[:,:,:3,:3].copy()
        self.o=F[:,:,:3,3].copy()*.001
        self.axes=np.stack([-self.R[:,1,:,2],self.R[:,2,:,0],self.R[:,3,:,0],
                            self.R[:,4,:,1],self.R[:,5,:,0],self.R[:,6,:,1]],axis=1)
        self.changes=[]
    def trace(self,g):
        # 0:6 torque (gravity plus inertia), 6:12 gravity only,
        # 12 kinetic, 13 potential, 14 total instantaneous material power,
        # 15:17 the local J3,J4 virtual-work contributions (for diagnosis).
        xp=np.zeros((self.n,17))
        k=g.index
        size=min(512,max(36,80000//len(g.mass)))
        for first in range(0,self.n,size):
            end=min(first+size,self.n)
            l=max(0,first-3);r=min(end+3,self.n)
            choose=slice(first-l,end-l);q=self.q[l:r]
            out=xp[first:end]
            rot=self.R[l:r,k]
            loc,jac=g.local(q)
            p=loc@rot.transpose(0,2,1)+self.o[l:r,k,None,:]
            v=grad(p)
            acc=grad(v)[choose];v=v[choose];p=p[choose]
            force=acc*g.mass[None,:,None]
            force[:,:,2]+=g.mass[None,:]*GRAV
            out[:,12]=.5*np.einsum('bni,bni,n->b',v,v,g.mass)
            out[:,13]=GRAV*(p[:,:,2]@g.mass)
            out[:,14]=np.einsum('bni,bni->b',v,force)
            if k:
                # All prior joints rigidly carry the parent frame. Shift the
                # aggregate moment to each joint, then project on its axis.
                ax=self.axes[first:end,:k]
                origin=self.o[first:end,1:k+1,:]
                f=force.sum(axis=1)
                P=np.cross(p,force).sum(axis=1)
                W=GRAV*np.einsum('bni,n->bi',p,g.mass)
                total=np.array([0.,0.,GRAV*sum(g.mass)])
                mom=P[:,None,:]-np.cross(origin,f[:,None,:])
                gt=np.cross(W[:,None,:]-origin*total[2],np.array([0.,0.,1.]))
                out[:,:k]=np.einsum('bji,bji->bj',ax,mom)
                out[:,6:6+k]=np.einsum('bji,bji->bj',ax,gt)
            for j,der in jac.items():
                u=der[choose]@rot[choose].transpose(0,2,1)
                out[:,j]=np.einsum('bni,bni->b',u,force)
                out[:,j+6]=GRAV*(u[:,:,2]@g.mass)
                if g.key=='P3':out[:,j+13]=out[:,j]
        if not np.isfinite(xp).all():raise ValueError((k,g.key,'trajectory outside charts'))
        return xp

def residual(x,seq):
    q_power=np.sum(x[:,:6]*seq.speed,axis=1)
    W=float(np.trapezoid(q_power,dx=DT))
    h=x[:,12]+x[:,13]
    return dict(energy_error_J=round(float(W-(h[-1]-h[0])),10),
                max_power_error_W=round(float(np.max(abs(q_power-x[:,14]))),9))
def loads(grade,jobs):
    CACHE.mkdir(exist_ok=True,parents=True)
    pitch,deg,diff=METHODS[grade]
    m=Material(pitch)
    sequences={name:Sequence(scenario(NAMES.index(name)))for name in jobs}
    result={name:{} for name in jobs}
    info=dict(pitch=pitch,degree=deg,virtual_step_deg=diff,points=sum(m.count.values()),
              pieces=len(m.items),g=TOTAL,charts=[],jobs={})
    for k in list(m.reference):
        started=time.time()
        group=Field(m,k,deg,diff)
        info['charts'].extend(r for _,_,r in group.charts.values())
        for name,seq in sequences.items():
            if k=='P2'and name=='R350':
                wide=Field(m,k,deg,diff,r350=True)
                info['charts'].append(wide.charts[1][2])
                result[name][k]=seq.trace(wide)
                del wide
            else:result[name][k]=seq.trace(group)
        del group
        print(k,round(time.time()-started,2),flush=True)
    for name,seq in sequences.items():
        r=result[name]
        x=sum(r.values())
        report=dict(samples=seq.n,**residual(x,seq))
        info['jobs'][name]=report
        r['new']=x
        r['extra']=seq.trace(Rigid(6,(LUMPED-TOTAL)*.001,TIP))
        r['old']=sum(seq.trace(Rigid(int(k),kg,pos))for k,kg,pos,_ in EXTRA if k.isdigit())
        r['angles']=seq.q
        # J1 has a vertical axis. Only the winding cable P1 can do work
        # against gravity on it. All rigidly following groups must cancel.
        assert max(abs(x[:,6]-r['P1'][:,6]))<1.e-9
        assert max(abs(r['old'][:,6]))<1.e-9
        report['J1_lift_Nm']=[round(float(f(r['P1'][:,6])),8)for f in (min,max)]
        print(name,report,'Nm new',np.round(abs(x[:,:6]).max(axis=0),4),flush=True)
        np.savez(CACHE/(grade+'-'+name+'.npz'),**r)
    (CACHE/(grade+'.json')).write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
    grade=sys.argv[1] if sys.argv[1:]else'survey'
    loads(grade,sys.argv[2:]or NAMES)
