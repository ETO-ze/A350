"""Sample in each moving parent frame for Blender. No playback code in the .blend."""
from functools import lru_cache
from dataclasses import dataclass
import numpy as np
from .tap_section import build as fourth_frame,PIN
from .tap_wrist import Sixth
from .tap_forms import Fourth
from .tap_length import phase,clock
from .strand_path import Span,mag,carrying,CLOCK
from a350 import flex
from a350.dress import apply
from a350.kinematics import frames

# Station distances along the neutral axis, before applying clocking.
AT={'P1':0,'P2':1,'P3':2,'P4':4,'P5':5}
AXIS=AT
BACK=9.956606677
INLET=43.145865136
GATE2=19.175940067
GATE3=65.69586544
CAN3=69.221618662

@lru_cache(None)
def models():return Fourth(),Sixth()
def section_name(tag,k,s=0.):
    if k=='C01':return 'C01-B'if tag=='P1'else'C01-C'
    if k=='C02':return 'C02-B'if tag=='P3'and s>0 else'C02-A'
    return k

def starts(tag,k,L,d):
    if tag=='P1'and k=='C01':return [(0.,L-BACK)]
    if tag=='P2':
        if k in ('AX-03','AX-04'):return [(0.,GATE2)]
        if k=='C01':return [(INLET,L)]
    if tag=='P3':
        if k in ('AX-05','AX-06'):return [(0.,GATE3)]
        if k=='C01':return [(0.,CAN3)]
        if k in ('AX-07','AX-08'):return [(0.,PIN[k])]
        if k=='C02':return [(0.,PIN['C02-A']+d[0]),(PIN['C02-B']+d[1],L)]
    return [(0.,L)]
def local(span,k,s):
    p,t,n=span.axis.location(s)
    h=np.cross(n,t)
    if span.tag in ('P2','P3'):
        theta=phase(span.tag,s,span.L,span.residual)[0]
    else:theta=np.radians(CLOCK[span.tag][0]+span.residual*np.minimum(1.,s/span.twist))
    a,b=np.cos(theta)[:,None],np.sin(theta)[:,None]
    x,y=span.local(k,s).T
    return p+(h*a+n*b)*x[:,None]+(n*a-h*b)*y[:,None]

def controls(p,l,r):
    return np.stack([p,np.vstack([p[0],l]),np.vstack([r,p[-1]])],axis=1)
def exact(cs):
    p=cs(cs.x);v=cs(cs.x,1);h=np.diff(cs.x)[:,None]/3.
    return controls(p,p[1:]-h*v[1:],p[:-1]+h*v[:-1])
def deform(m,ctrl):
    p=m.basis(m.s)@ctrl
    v=m.basis(m.s,1)@ctrl
    h=np.diff(m.s)[:,None]/3.
    return controls(p,p[1:]-h*v[1:],p[:-1]+h*v[:-1])
def evaluate(t,x):
    f=x*(len(t)-1)
    ix=np.clip(np.floor(f).astype(int),0,len(t)-2)
    a=(f-ix)[:,None];b=1.-a
    return b**3*t[ix,0]+3*b*b*a*t[ix,2]+3*b*a*a*t[ix+1,1]+a**3*t[ix+1,0]

def edges(s,k,a,b):
    # One Bezier topology per moving object. Keep every arc boundary as a
    # knot, even if it travels. Only the sliding CAN ends cross an arc
    # boundary. Preserve a 3 micron, nondegenerate terminal segment when
    # its corresponding bend is outside the cropped parent section.
    x=s.axis.lengths
    if s.tag=='P1':
        knots=[a,x[1],x[2],b];counts=[22,21,23]
    if s.tag=='P5':
        knots=[*x[:-1],s.twist,s.start,s.start+s.blend,b];counts=[14,13,15,4,7,6]
    if s.tag=='P2':
        _,c,r=clock(s.tag)
        if b==GATE2:knots=[a,b];counts=[2]
        else:
            knots=[a,c,x[1],c+r,*x[2:5],s.start,*x[5:8],s.start+s.blend,x[8],b]
            counts=[4,2,2,6,4,6,4,4,6,4,1,6,1]
    if s.tag=='P3':
        _,c,r=clock(s.tag)
        knots=[0.,x[1],x[2],c,x[3],c+r,x[4],x[5],x[6],x[7],s.start,x[8],x[9],s.start+s.blend,x[10],x[11]]
        counts=[2,6,3,3,3,9,8,9,6,3,5,5,4,1,2]
        if b in (GATE3,CAN3):knots=knots[:3]+[b];counts=counts[:2]+[1]
        elif k in ('AX-07','AX-08'):knots=knots[:9]+[b];counts=counts[:8]+[4]
        elif k=='C02':
            if a==0.:
                knots=knots[:8]+[min(b-.003,x[6]),b];counts=counts[:7]+[9,1]
            else:
                knots=[a,max(a+.003,x[7])]+knots[10:];counts=[1,1]+counts[10:]
    if s.tag=='P4':knots=x;counts=[2,6,2,8,2,6,2]
    assert a==knots[0] and b==knots[-1] and np.all(np.diff(knots)>0.),(k,knots,a,b)
    return np.r_[np.concatenate([np.linspace(u,v,n,endpoint=False)
        for u,v,n in zip(knots[:-1],knots[1:],counts,strict=True)]),b]
def samples(knots,n):
    return np.r_[(knots[:-1,None]+np.diff(knots)[:,None]*(np.arange(n)/n)).ravel(),knots[-1]]
def axis_controls(s,k,knots):
    # Fit by exact 1/3 and 2/3 interior values. Each end is shared by both
    # adjacent spans. The drawing and checks still use the engineering splines.
    x=samples(knots,3)
    p=local(s,k,x)
    y=p[::3]
    q1=27.*p[1::3]-8.*y[:-1]-y[1:]
    q2=27.*p[2::3]-y[:-1]-8.*y[1:]
    return controls(y,(2.*q2-q1)/18.,(2.*q1-q2)/18.)

@dataclass
class Form:
    bank:dict
    frame:np.ndarray|None
    seam:dict
    error:float

def layer(tag,theta,turn=0.,check=False):
    q=carrying();q[AXIS[tag]]=theta;q[3]=turn
    F=frames(q)
    s=Span(tag,q,F,flex.paths(q,only={tag},n=10)[tag],10)
    assert abs(F[AT[tag]]-s.F).max()<1.e-8
    active={};anchor=None;d=np.zeros(2)
    if tag=='P3':
        m=models()[0]
        f=fourth_frame(q[2:4])
        anchor=np.eye(4);anchor[:3,:3]=f.R[0];anchor[:3,3]=f.O[0]
        c,slip=m.form(f);d=slip[0]
        active={'Y21/'+k:deform(m.flex[k],v[0])for k,v in c.items()}
    if tag=='P4':
        m=models()[1]
        c=m.form(theta)
        active={'Y22/'+k:deform(m.flex[k],v[0])for k,v in c.items()}
    seam={};error=0.
    for k in s.pre:
        for a,b in starts(tag,k,s.L,d):
            key=section_name(tag,k,a)
            knots=edges(s,k,a,b)
            t=axis_controls(s,k,knots)
            if check:
                x=np.linspace(0.,1.,(len(knots)-1)*7+1)
                error=max(error,float(mag(evaluate(t,x)-local(s,k,samples(knots,7))).max()))
            name=tag+'/'+key
            active[name]=t
            seam[name]=apply(F[AT[tag]],t[[0,-1],0])
    return Form(active,anchor,seam,error)

def reference():
    # Independent check on reference station choices against the installed
    # path ends, including the branch that starts on P2 rather than P1.
    from .drive_cell import MODS,trunk
    q=carrying()
    a=trunk(MODS)
    ends={};worst=0.
    for tag in AT:
        j=layer(tag,q[AXIS[tag]],check=True)
        for k,x in j.seam.items():ends.setdefault(k.split('/')[1],[]).append(x)
        worst=max(worst,j.error)
    assert set(ends)==set(a)
    max_end=0.
    for k,pts in ends.items():
        w=a[k]
        turns=[mag(b[0]-c[1])for c,b in zip(pts,pts[1:])]
        diff=[mag(pts[0][0]-w.cs(0.)),mag(pts[-1][-1]-w.cs(w.end))]
        max_end=max(max_end,*diff,*turns)
        assert max_end<2.e-5,(k,turns,diff)
    print('bank',len(ends),sum(map(len,ends.values())),max_end,worst,flush=True)
    return float(max_end),float(worst)
if __name__=='__main__':reference()
