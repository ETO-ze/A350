"""Q1-C. Eight individual services from K26, two factory sensor leads.

J6 local axes (u, d, v). The guide coordinate is the first end of each
path except the two SQ pigtails. All geometry is passive, in mm. No IO.
"""
from dataclasses import dataclass
from functools import lru_cache
import csv,math
import numpy as np
from . import spec as s,wrist,dress

D=s.ROOT/'wiring'/'Wrist'
AIRS={'AH3':-65.,'AH4':65.,'AH5':90.,'AHLOCK':25.,'AHUNLOCK':-25.}
PIGTAIL_R=17.
# Refit of the MC-5 free form for the alternative d offset. These are
# control-point shifts, not a machining allowance or supplier dimensions.
MC5_ALT=np.array([[0.,0.,0.]]*4+[
   [.063375,-.073495,.394562],[-.046259,.600486,1.253305],
   [-.024139,2.214222,2.078638],[.060791,3.466069,2.721472],
   [-.032454,4.885234,2.279041],[-.072523,5.636701,.701086],[0.,5.5,0.]])
X=np.array([1.,0.,0.]);Z=np.array([0.,0.,1.])
def port(k,*,side=0.,port5=wrist.PORT5):
    # Tangent points from the free run toward the fitting.
    if k=='EM':return np.array([side,s.SEAM-8.6,-103.9]),Z,11.
    if k.startswith('SL'):
        lead=next(v for v in wrist.LEADS if v.tag==k)
        return np.array([wrist.PLUG_U,lead.plug_d,wrist.PLUG_LO]),Z,7.
    a=math.radians(AIRS[k]);u=np.array([math.sin(a),0.,math.cos(a)])
    gap=5. if 'LOCK'in k else (port5 if k=='AH5'else 10.5)
    return 38.2*u+[0.,s.SEAM-gap,0.],-u,11.
def sensor(k,n=13):
    lead=next(v for v in wrist.LEADS if v.tag==k)
    p=(*lead.nodes[:4],(wrist.PLUG_U,lead.plug_d,wrist.PLUG_HI))
    a,r=dress.round_path(p,PIGTAIL_R,n=n)
    assert r>=PIGTAIL_R-1.e-6
    return a

def table(name):
    with (D/(name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.reader(f))[1:]
@dataclass
class Guide:
    name:str
    dia:float
    h:float
    anchor:np.ndarray
    plug:np.ndarray
    axes:np.ndarray
    points:np.ndarray
    slopes:np.ndarray
    def sample(self,n=12):
        t=np.linspace(0.,1.,n+1)[:-1,None,None]
        t2=t*t;t3=t2*t
        p=self.points;v=self.slopes
        a=((1.-3*t2+2*t3)*p[:-1]+(3*t2-2*t3)*p[1:]+
            self.h*((t-2*t2+t3)*v[:-1]+(t3-t2)*v[1:]))
        q=a.transpose(1,0,2).reshape(-1,3)
        return np.vstack([self.anchor,q,p[-1],self.plug])
    def route(self,n):
        return dress.Path(self.name,self.sample(n),self.dia/2,0.,'6',
               'Rubber' if self.name not in AIRS else 'Ash','K26 ↔ '+self.name)
@lru_cache(maxsize=16)
def guides(side=0.,port5=wrist.PORT5):
    theta=math.radians(float(table('Reclock')[-1][2]))
    co,si=math.cos(theta),math.sin(theta)
    basis={k:(np.array([0.,97.+float(u)*si+float(v)*co,-89.-float(u)*co+float(v)*si]),float(d))
        for seg,k,u,v,d,*_ in table('Sections')if seg=='P6'}
    grid=table('FanControl')
    assert len(basis)==8 and set(x[0]for x in grid)==set(basis)
    lines={}
    for key,(anchor,dia) in basis.items():
        rows=np.array([list(map(float,r[1:]))for r in grid if r[0]==key])
        h=rows[0,1]
        assert np.isfinite(rows).all()and np.array_equal(rows[:,0],np.arange(len(rows)))and np.ptp(rows[:,1])==0
        p=rows[:,2:].copy()
        endpoint,t,straight=port(key,side=side,port5=port5)
        e0,t0,d0=port(key)
        assert np.linalg.norm(p[0]-anchor-10*X)<1.e-5 and np.linalg.norm(p[-1]-e0+t0*d0)<1.e-5
        p[0]=anchor+10*X
        # Separate geometric probes only. A changed master must be rechecked
        # as a whole, including the port fittings, sensors and dock.
        if key=='AH5':
            p+=MC5_ALT*((wrist.PORT5-port5)/5.5)
        if key=='EM':
            blend=np.linspace(0.,1.,len(p))[:,None]
            p+=blend*blend*(3-2*blend)*(endpoint-e0)
        p[-1]=endpoint-straight*t
        # Uniform, clamped cubic spline with specified unit end tangents.
        m=len(p)-2
        A=4*np.eye(m)+np.eye(m,k=1)+np.eye(m,k=-1)
        w=3*(p[2:]-p[:-2])/h
        w[0]-=X;w[-1]-=t
        slopes=np.vstack((X,np.linalg.solve(A,w),t))
        lines[key]=Guide(key,dia,h,anchor,endpoint,t,p,slopes)
    return lines

@lru_cache(maxsize=16)
def fixed(n=12,side=0.,port5=wrist.PORT5):
    items={k:g.route(n)for k,g in guides(side,port5).items()}
    for k in ('SL7','SL8'):
        items['Q'+k]=dress.Path('Q'+k,sensor(k,n),2.25,PIGTAIL_R,'6','Rubber',k+' sensor ↔ plug')
    return items

def overlay(rows,n=12,side=0.,port5=wrist.PORT5):
    rows=dict(rows)
    del rows['P6']
    rows.update(fixed(n,side,port5))
    return rows
