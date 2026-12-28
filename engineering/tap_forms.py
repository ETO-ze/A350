"""Replay bend shapes with fixed endpoint tangents and fixed lead length.

The issued controls are cubic B-splines. Knots.csv also gives the tangents and
points of the reference CAD shape. Keep these independent so we can check that
the fit reproduces the actual STEP jig rather than a different reference.
"""
from functools import lru_cache
import numpy as np
from scipy.interpolate import BSpline,CubicSpline
from .tap_lead import tables,length,floor
from .tap_y21 import P
from .tap_section import Loop,V0,PIN
from .strand_path import mag,unit
from .flex_pack import read
from .tap_sweep import blocks
from .tap_base import save

class Model:
    def __init__(self,cs):
        s=cs.x
        self.cs=cs
        self.s=s
        self.basis=BSpline(np.r_[[s[0]]*3,s,[s[-1]]*3],np.eye(len(s)+2),3)
        self.nominal=length(cs)
        self.vel,self.coeff=self.gauss(7)
        self.check,self.confirm=self.gauss(13)
    def gauss(self,n):
        x,w=np.polynomial.legendre.leggauss(n)
        a=self.s[:-1,None];h=np.diff(self.s)[:,None]*.5
        return self.basis((a+(x+1.)*h).ravel(),1),(h*w).ravel()
    def freeze(self,ctrl):
        """Length control in the interior poles. The four end poles are never moved."""
        for i in range(6):
            g=self.vel@ctrl
            speed=mag(g)
            error=speed@self.coeff-self.nominal
            if max(abs(error))<.000001:break
            ids=abs(error)>1.e-7
            grad=self.vel[:,2:-2].T@(g[ids]*(self.coeff[None,:]/speed[ids])[:,:,None])
            step=error[ids]/np.einsum('bik,bik->b',grad,grad)
            ctrl[ids,2:-2]-=step[:,None,None]*grad
        return ctrl
    def sections(self,ctrl,h=.80):
        # Cubic Bernstein control hull and an independent curvature bound.
        m=np.maximum(1,np.ceil(np.diff(self.s)/h).astype(int))
        t=np.r_[np.concatenate([np.linspace(a,b,n,endpoint=False)for n,a,b in zip(m,self.s,self.s[1:])]),self.s[-1]]
        p=self.basis(t)@ctrl;v=self.basis(t,1)@ctrl
        step=np.diff(t)[:,None]
        points=np.stack([p[:,:-1],p[:,:-1]+step*v[:,:-1]/3.,p[:,1:]-step*v[:,1:]/3.,p[:,1:]],axis=2)
        return points
    @lru_cache(None)
    def derivative(self,h):
        m=np.maximum(1,np.ceil(np.diff(self.s)/h).astype(int))
        t=np.r_[np.concatenate([np.linspace(a,b,n,endpoint=False)for n,a,b in zip(m,self.s,self.s[1:])]),self.s[-1]]
        return self.basis(t,1),self.basis(t,2),np.diff(t)[:,None]
    def radius(self,ctrl,h=.44):
        # Subdivide exact polynomial intervals. Derivative is quadratic,
        # cross product of velocity and acceleration is at most quadratic.
        d1,d2,step=self.derivative(h)
        v=d1@ctrl;a=d2@ctrl
        v0=v[:,:-1];v2=v[:,1:]
        a0=a[:,:-1];a1=a[:,1:]
        v1=v0+.5*step*a0
        n=unit(v0+v1+v2)
        z=lambda v:(v*n).sum(2)
        speed=np.minimum(np.minimum(z(v0),z(v2)),z(v1))
        assert speed.min()>.58,speed.min()
        b0=np.cross(v0,a0)
        b2=np.cross(v2,a1)
        b1=b0+.5*np.cross(v0,a1-a0)
        numerator=np.maximum(np.maximum(mag(b0),mag(b1)),mag(b2))
        return (speed**3/np.maximum(numerator,1.e-10)).min(1)
def interpolate(folder,tables_,charts,bc_type='not-a-knot'):
    # Each chart has a single varying angle. No extrapolation to unrelated
    # independent J3/J4 settings, and no wrapping across skipped positions.
    controls=read(folder/'Profiles.csv')[1:]
    lut={}
    for key,k,j,x,y,z in controls:
        pts=lut.setdefault((key,k),[])
        assert len(pts)==int(j)
        pts.append([float(x),float(y),float(z)])
    vals=read(folder/'Attitudes.csv')[1:]
    out={}
    for letter,col in charts.items():
        rows=[v for v in vals if v[0].startswith(letter)]
        theta=np.array([r[col]for r in rows],float)
        out[letter]={k:CubicSpline(theta,np.asarray([lut[r[0],k]for r in rows]),bc_type=bc_type,extrapolate=False)for k in tables_}
        if len(rows[0])>3:
            out[letter]['slide']=CubicSpline(theta,np.array([r[3:]for r in rows],float),extrapolate=False)
    return out

def align(c,first,p,t):
    i,j=(0,1)if first else (-1,-2)
    speed=mag(c[:,j]-c[:,i])[:,None]
    c[:,i]=p
    c[:,j]=p+t*speed*(1. if first else -1.)
def split(f,k,d):
    start=k.startswith('Y21-A')
    pin='C02-A'if start else'C02-B'
    station=(PIN[pin]+d[:,0 if start else 1])[:,None]
    xyz,v=f.core(pin,station)
    u=unit(v[:,0])
    y=unit([0.,1.,0.]-u[:,[1]]*u)
    return xyz[:,0]+y*(.646 if k.endswith('L')else -.646),u

class Fourth:
    def __init__(self):
        self.data=tables(P/'Knots.csv')
        self.fixed={k:w for k,w in self.data.items()if k.startswith('Y21-S-')}
        self.flex={k:Model(w)for k,w in self.data.items()if k not in self.fixed}
        self.charts=interpolate(P,self.flex,{'a':1,'b':2})
        self.bracket=float(next(v[1]for v in read(P/'Attitudes.csv')[1:]if v[0].startswith('b')))
    def form(self,f):
        v=f.v
        moving=v[:,1]!=0.
        assert np.max(np.abs(v[moving,0]-self.bracket),initial=0.)<1.e-9
        def calc(k):
            arr=self.charts['a'][k](v[:,0])
            arr[moving]=self.charts['b'][k](v[moving,1])
            assert np.isfinite(arr).all()
            return arr
        return self.project(f,calc)
    def project(self,f,calc):
        # Endpoint and constant-length constraints shared with the virtual-work test.
        d=calc('slide')
        out={}
        for k,m in self.flex.items():
            c=calc(k)
            if k.startswith('Y21-'):
                first=k.startswith('Y21-A')
                align(c,first,*split(f,k,d))
                idx=-1 if first else 0
                a=m.cs(m.s[idx]);t=unit(m.cs(m.s[idx],1))
                align(c,not first,a,t)
            else:
                if k=='C02-S1':
                    align(c,True,m.cs(0.),unit(m.cs(0.,1)))
                else:align(c,True,*f.pin(k))
                s=m.s[-1]
                align(c,False,f.known(m.cs(s)[None,:])[:,0],
                    f.shell@unit(m.cs(s,1)))
            out[k]=m.freeze(c)
        return out,d
def groups(v,p,n=360):
    for i in range(0,len(p),n):
        group=slice(i,i+n)
        yield group,Loop(v[group],p[group])
def fit(folder,model,v,p):
    data={};delta=[]
    for m,f in groups(v,p):
        a,d=model.form(f)
        for k,t in model.flex.items():
            c=a[k]
            h=abs(mag(t.check@c)@t.confirm-t.nominal)
            r=t.radius(c)
            data.setdefault(k,[]).append(np.column_stack([h,r]))
        delta.append(d)
    coords=np.vstack(delta)
    rows=[]
    for k,vals in data.items():
        q=np.vstack(vals);i=q[:,1].argmin()
        rows.append([k,len(p),round(model.flex[k].nominal,6),-floor(-q[:,0].max(),9),floor(q[i,1]),*v[i,:2].round(7)])
    print(rows,flush=True)
    save('ShapeRange','路径 姿态数 定长_mm 最大长度差_mm 最小弯曲半径下界_mm J3_deg J4_deg',rows,folder)
    print('trunk transitions',coords.min(0),coords.max(0),flush=True)
    save('Shift','段 最小站_mm 最大站_mm 最大移动_mm',[
        [k,floor(PIN[k]+x.min()),-floor(-PIN[k]-x.max()),-floor(-np.ptp(x))]
        for k,x in zip(('C02-A','C02-B'),coords.T)],folder)
    return rows
def reference(model):
    from .tap_section import build
    a,d=model.form(build(V0))
    for key,ctrl in a.items():
        m=model.flex[key]
        t=np.linspace(0,m.s[-1],100)
        assert mag(m.basis(t)@ctrl[0]-m.cs(t)).max()<1.e-5,key
    assert abs(d).max()<1.e-6
def main():
    m=Fourth();reference(m)
    v,p=blocks('P3')
    stats=fit(P,m,v,p)
    assert all(x[3]<1.e-5 and x[4]>(8. if x[0].startswith('Y')else 20.)for x in stats)
if __name__=='__main__':main()
