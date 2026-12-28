"""Individual centre curves in P1 through P5. Units mm and degrees.

Rebuild true lines and fillets from the n=10 carrying-pose control setting
used in the assembly. The two rolling pieces use their analytic cylindrical
centre instead of the short biarcs in the envelope STEP. No tees, branch
lead-outs, fixings, insulation distortion, or new wire cuts are implied.
"""
from dataclasses import dataclass
import math
import numpy as np
from a350 import flex,spec,fan,reach
from a350.kinematics import frames,ik_vertical
from a350.dress import apply
from .flex_pack import profile,P5_START,P5_BLEND,D,read,save
from .flex_slip import blend
from .span_shape import MARKS
from .wrist_throat import ARC
from .comb import read_runs

TM=spec.ROOT/'build'/'strands'
TAGS=('P1','P2','P3','P4','P5')
CLOCK={k:(float(p),float(q))for k,p,q in read(D/'Reclock.csv')[1:]}
STOPS={'P2':{'AX-03':77.5,'AX-04':77.5},'P3':{'AX-05':130.5,'AX-06':130.5,'C01':130.5,
                                              'AX-07':349.,'AX-08':349.}}
TAPS={'P2':('C01',98.7),'P3':('C02',349.)}
PI=math.pi
def mag(v):return np.linalg.norm(v,axis=-1)
def unit(v):return v/mag(v)[...,None]
def rot(x):return np.cos(x)[...,None],np.sin(x)[...,None]
def travel(n,a,b):
    """Transport normal n over a planar turn from tangent a to b."""
    return n-(np.sum(n*b,axis=-1)/(1.+np.sum(a*b,axis=-1)))[...,None]*(a+b)
def carrying():
    return ik_vertical(np.array(spec.PICK['T1'])+[0.,0.,spec.TCP['T1']+32.])
def key(k,tag,s):
    if k=='C01':return 'C01-B'if(tag=='P1'or tag=='P2'and s<98.7)else 'C01-C'
    if k=='C02':return 'C02-B'if tag=='P3'and s>=349. else 'C02-A'
    return k

class Bend:
    """A fixed sequence of planar fillets with rotation-minimizing frames."""
    def __init__(self,path,n):
        p=path.p
        d=p[1::n]-p[::n]
        v=unit(d)
        angles=np.arccos((v[1:]*v[:-1]).sum(1).clip(-1,1))
        radii=.5*mag(p[n::n]-p[1:-1:n])/np.sin(.5*angles)
        assert abs(min(radii)-path.bend)<1.e-6
        u=unit(v[1:]-np.cos(angles)[:,None]*v[:-1])
        points=[];normals=[];tangents=[];sides=[];radius=[]
        walk=[];N=np.array([0.,0.,1.])
        for i,a in enumerate(v):
            assert abs(a@N)<1.e-8
            points.append(p[i*n]);normals.append(N);tangents.append(a)
            sides.append(np.zeros(3));radius.append(0.);walk.append(mag(d[i]))
            if i<len(angles):
                points.append(p[i*n+1]);normals.append(N);tangents.append(a)
                sides.append(u[i]);radius.append(radii[i]);walk.append(radii[i]*angles[i])
                N=travel(N,a,v[i+1])
        self.lengths=np.cumsum([0.,*walk])
        self.start,self.forward,self.side,self.r,self.normal=map(np.asarray,(points,tangents,sides,radius,normals))
        # Return to every control point, including interior points of arcs.
        s=np.r_[0.,np.concatenate([np.linspace(a,b,n) for a,b in zip(self.lengths[1:-1:2],self.lengths[2::2])]),self.lengths[-1]]
        assert mag(p-self.location(s)[0]).max()<1.e-7
    def location(self,s):
        j=np.searchsorted(self.lengths[1:-1],s,side='right')
        x=s-self.lengths[j]
        r=self.r[j];t=self.forward[j];b=self.side[j];n=self.normal[j]
        c,h=rot(x/np.where(r>0.,r,1.))
        y=np.where((r>0.)[:,None],r[:,None]*(t*h+b*(1.-c)),x[:,None]*t)
        a=np.where((r>0.)[:,None],t*c+b*h,t)
        return self.start[j]+y,a,travel(n,t,a)

class Roll:
    def __init__(self,tag,q):
        self.swap=tag=='P5'
        if self.swap:
            self.r,self.b,self.z,self.first=89.,29.,39.,np.radians(135.)
            self.apex=np.radians(207.+q*.5);self.exit=np.radians(q)
        else:
            self.r,self.b,self.z,self.first=117.,55.,56.,0.
            self.apex=np.radians(95.-q*.5);self.exit=np.radians(-q)
        self.lengths=np.cumsum([0.,self.r*(self.apex-self.first),self.b*PI,self.r*(self.apex-self.exit)])
        assert np.all(np.diff(self.lengths)>0.)
    def location(self,s):
        l0,l1=self.lengths[1:3]
        v=np.clip((s-l0)/self.b,0.,PI)
        cv,sv=rot(v)
        phi=self.apex+(np.minimum(0.,s-l0)-np.maximum(0.,s-l1)+self.b*np.sin(v))/self.r
        c,h=rot(phi)
        z=c*0.
        radial=np.concatenate((h,-c,z),axis=1)
        forward=np.concatenate((c,h,z),axis=1)
        Z=np.array([0.,0.,1.])
        p=self.r*radial+(self.z+self.b*(1.-cv))*Z
        t=forward*cv+Z*sv
        # Connection integral in the reversal, zero at both ends.
        twist=self.b/(2.*self.r)*sv*sv
        n=(Z*cv-forward*sv)*np.cos(twist)-radial*np.sin(twist)
        if self.swap:
            p,t,n=[a[:,[0,2,1]]*[-1.,1.,1.]for a in (p,t,n)]
        return p,t,n
class Span:
    def __init__(self,tag,q,F,path,n):
        self.tag=tag
        idx=TAGS.index(tag)
        self.F=F[int(path.frame)]
        self.end_frame=F[(1,2,4,5,6)[idx]]
        self.bend=path.bend
        self.pre,self.post=profile((0,1,2,4,5)[idx]),profile((1,2,3,5,6)[idx])
        self.start,self.blend=(210.,95.)if tag=='P2'else(P5_START,P5_BLEND)
        if idx in (0,4):
            self.axis=Roll(tag,q[5]if idx==4 else q[0])
            s=np.concatenate([np.linspace(a,b,4*n)[:-1]for a,b in zip(self.axis.lengths,self.axis.lengths[1:])])
            s=np.r_[s,self.axis.lengths[-1]]
            assert mag(self.axis.location(s)[0]-path.p).max()<1.e-7
        else:self.axis=Bend(path,n)
        self.L=float(self.axis.lengths[-1])
        self.twist=self.L-(ARC if tag=='P5'else 0.)
        end=F[(1,2,4,5,6)[idx]][:3,(2,2,2,1,1)[idx]]@self.F[:3,:3]
        P,T,N=self.axis.location(np.array([self.L]))
        assert abs(T[0]@end)<1.e-8
        roll=math.degrees(math.atan2(T[0]@np.cross(N[0],end),N[0]@end))
        self.residual=(roll-MARKS[tag]+180.)%360.-180.
        self.stops=STOPS.get(tag,{})
        self.rad=path.radius
        self.events=sorted(set([*self.axis.lengths,self.twist,
            *( [self.start,self.start+self.blend]if tag in ('P2','P3','P5')else []),
            *self.stops.values(),*([TAPS[tag][1]]if tag in TAPS else [])]))
        assert 0.==self.events[0] and self.L==self.events[-1]
    def frame(self,s):
        s=np.atleast_1d(s).astype(float)
        assert min(s)>=-1.e-7 and max(s)<=self.L+1.e-6
        p,t,n=self.axis.location(s)
        h=np.cross(n,t)
        phase=CLOCK[self.tag][0]+self.residual*np.minimum(1.,s/self.twist)
        c,g=rot(np.radians(phase))
        U,V=h*c+n*g,n*c-h*g
        M=self.F[:3,:3].T
        return apply(self.F,p),t@M,U@M,V@M
    def local(self,k,s):
        data=self.pre[k]
        a=np.array(data[:2]);b=np.array(self.post.get(k,data)[:2])
        return a+blend(np.atleast_1d(s).astype(float),self.start,self.blend)[:,None]*(b-a)
    def coords(self,k,s):
        p,t,u,v=self.frame(s)
        h,g=self.local(k,s).T
        return p+h[:,None]*u+g[:,None]*v
    def grid(self,step,lo=0.,hi=None):
        if hi is None:hi=self.L
        e=[lo]+[s for s in self.events if lo+1.e-7<s<hi-1.e-7]+[hi]
        return np.r_[np.concatenate([np.linspace(a,b,max(1,math.ceil((b-a)/step))+1)[:-1] for a,b in zip(e,e[1:])]),hi]
    def sample(self,step):
        s=self.grid(step)
        p,t,u,v=self.frame(s)
        out={}
        for k,a in self.pre.items():
            keep=s<=self.stops.get(k,self.L)+1e-7
            h,g=self.local(k,s[keep]).T
            out[k]=(s[keep],p[keep]+h[:,None]*u[keep]+g[:,None]*v[keep])
        return out

def spans(q=None,n=10,r350=False):
    if q is None:q=carrying()
    f=frames(q)
    route=reach.paths if r350 else flex.paths
    data=route(q,only=set(TAGS),n=n)
    spans={k:Span(k,q,f,data[k],n)for k in TAGS}
    return spans

def seams(a):
    x=[]
    def check(k,left,right,u,v):
        x.append([k,left,right,round(float(mag(u-v)),9)])
    for k,r in read_runs().items():
        if r.end==424:check(k,'P0','P1',r.pos(424.)[0],a['P1'].coords(k,0.)[0])
    for i,j in zip(TAGS,TAGS[1:]):
        left=a[i];right=a[j]
        taken={'C02','AX-09','AX-10','AX-11','AX-12'}if i=='P3'else set()
        assert set(right.pre)==set(left.pre)-set(left.stops)-taken
        for k in right.pre:
            check(k,i,j,left.coords(k,left.L)[0],right.coords(k,0.)[0])
    s=a['P5']
    for k,g in fan.guides().items():
        check(k,'P5','P6',s.coords(k,s.L)[0],apply(s.end_frame,g.anchor))
    return x

@dataclass
class Leg:
    span:Span
    line:str
    a:float
    b:float
    @property
    def diam(self):return self.span.pre[self.line][2]
    def xyz(self,x):return self.span.coords(self.line,x)
    def velocity(self,x):
        # Symmetric high-order finite difference inside a smooth element.
        x=np.asarray(x).reshape(-1)
        h=.00016
        a,b,c,d=self.xyz(np.r_[x-2*h,x-h,x+h,x+2*h]).reshape(4,-1,3)
        return (a-8*b+8*c-d)/(12*h)
    def nodes(self,h):
        x=self.span.grid(h,self.a,self.b)
        # Limit smoothing around tangency changes and the clamp joins.
        a,b=x[:-1],x[1:]
        before=np.isin(a,self.span.events) & (b-a>2.1)
        after=np.isin(b,self.span.events) & (b-a>2.1)
        x=np.sort(np.r_[x,a[before]+.80,b[after]-.80])
        # Integrate by stations, so that interpolation uses arclength
        # rather than the different speeds on either side of a fillet.
        delta=np.diff(x)
        assert delta.min()>.08,(self.span.tag,self.line,delta.min())
        w,u=np.polynomial.legendre.leggauss(9)
        rates=self.velocity((x[:-1,None]+delta[:,None]*(w[None,:]+1.)/2.).ravel())
        L=delta*.5*(mag(rates.reshape(-1,9,3))@u)
        a=x[:-1];b=x[1:]
        def side(s,h):
            return unit((-3.*self.xyz(s)+4.*self.xyz(s+h)-self.xyz(s+2*h))/(2*h))
        return self.xyz(x),side(a,.0004),side(b,-.0004),L,x
def legs(g):
    parts={}
    for tag,s in g.items():
        for k in s.pre:
            cuts=[0.,s.stops.get(k,s.L)]
            if tag in TAPS and k==TAPS[tag][0]:cuts.insert(1,TAPS[tag][1])
            for a,b in zip(cuts,cuts[1:]):
                dest=key(k,tag,a)
                parts.setdefault(dest,[]).append(Leg(s,k,a,b))
    assert len(parts)==22 and sum(map(len,parts.values()))==76
    return parts
