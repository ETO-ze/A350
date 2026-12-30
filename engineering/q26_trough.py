"""Low run under T1. Re-route the fixed part of P0 without touching P1.

s on the new curve is the old comb parameter (mm), not the new arclength.
Transport each centre along the normal of a common C2 height profile.
Share the original 90 degree rise, the inlet, and all terminals downstream.
"""
import math
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
import json,sys,hashlib,csv
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial import cKDTree
from .comb import read_runs,rgb,requirement
from .tap_y11 import incoming
from .export import writecsv
from a350.spec import ROOT

HERE=ROOT/'mechanical/Interface/Q26/Low'
CACHE=ROOT/'build/Q26/q-motion'
Y0=-117.
Z0=56.
Z1=18.5
START,DOWN,RISE,END=-412.,-312.,-251.,-162.
DX=1.50
TRACK=(START,DOWN,RISE,END)


def report(name,r):
    (HERE/(name+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


def put(name,cols,rows):
    writecsv(HERE/(name+'.csv'),cols.split(),rows)


def smooth(t):
    s=np.clip(t,0.,1.)
    return np.array([s**3*(10.+s*(-15.+6.*s)),30.*(s-s*s)**2,60.*s*(1.-s)*(1.-2.*s)])


def nominal(x):
    def change(a,b):
        return smooth((x-a)/(b-a))/np.array([1.,b-a,(b-a)**2])[:,None]
    H=(Z1-Z0)*(change(START,DOWN)-change(RISE,END))
    H[0]+=Z0
    return H


def xyz(run,s):
    x=s-424.
    z,k,b=nominal(x)
    c=1./np.hypot(k,1.)
    h=c*k
    w=b*c*c
    dv,dz=run.cs(s).T
    dy,dq=run.cs(s,1).T
    p=np.column_stack([x-h*dz,Y0+dv,z+c*dz])
    d=np.column_stack([1.-h*dq-w*c*dz,dy,k+c*dq-w*h*dz])
    return p,d


def original():
    a=read_runs()
    a['C01']=incoming()
    return a


@dataclass
class Lead:
    name:str
    diam:float
    end:float
    tail:float
    u:float
    v:float
    cs:object
    growth:float
    def pos(self,s,nu=0):return self.cs(np.atleast_1d(s),nu)
    def length(self,n=18):return length(self.cs,n)


def length(cs,n=18):
    x,w=np.polynomial.legendre.leggauss(n)
    s=cs.x
    t=np.diff(s)[:,None]*.5
    q=cs(s[:-1,None]+t*(x+1.),1)
    return float(np.sum(w*t*np.linalg.norm(q,axis=2)))


def lowered(run):
    s=np.unique(np.r_[run.cs.x,*[np.linspace(a,b,1+math.ceil((b-a)/DX))+424.
                               for a,b in ((START,DOWN),(RISE,END))]])
    x,w=xyz(run,s)
    cs=CubicHermiteSpline(s,x,w,extrapolate=False)
    # Unchanged areas are original cubics split exactly at the new knots.
    samples=np.array([0.,START+424.,DOWN+424.,RISE+424.,END+424.,run.end])
    assert np.max(abs(run.pos(samples,1)-cs(samples,1)))<1.e-7
    a=cs(samples)
    a[2:4,2]+=Z0-Z1
    assert np.max(abs(run.pos(samples)-a))<1.e-7
    diff=length(cs,28)-run.length(n=24)
    assert abs(length(cs)-length(cs,28))<1.e-8
    return Lead(run.name,run.diam,run.end,run.tail,run.u,run.v,cs,diff)


def runs():return {k:lowered(x)for k,x in original().items()}


def bounds(c,pitch=.10):
    """On each cubic segment a quadratic velocity is in the hull of
    its three Bezier controls. Norm upper by their norms, lower by projection
    onto the first tangent. |a|/|v|² bounds curvature, including profile error.
    """
    t=np.unique(np.r_[c.x,np.linspace(0.,c.x[-1],1+math.ceil(c.x[-1]/pitch))])
    # Each subcell belongs to a single cubic, even at a change of curvature.
    d=c(t,1)
    a0=c(t[:-1],2)
    h=np.diff(t)[:,None]
    vm=d[:-1]+.5*h*a0
    a1=2*(d[1:]-vm)/h
    v=np.stack([d[:-1],vm,d[1:]])
    speed=np.linalg.norm(v,axis=2)
    axial=(v*(d[:-1]/speed[0,:,None])).sum(2)
    assert axial.min()>.47 and v[:,:,0].min()>.47
    amax=np.linalg.norm(np.stack([a0,a1]),axis=2).max(0)
    rad=axial.min(0)**2/np.maximum(amax,1.e-15)
    return float(rad.min()),float(speed.max()),float(t[rad.argmin()])


def proof(step=.032):
    HERE.mkdir(parents=True,exist_ok=True)
    source=original()
    bundle=runs()
    margin={}
    pts={}
    sample={}
    trees={}
    speed={}
    meta={}
    table=[]
    for k,t in bundle.items():
        rad,m,u=bounds(t.cs)
        print(k,'R',round(rad,3),'growth',round(t.growth,3),flush=True)
        speed[k]=m
        s=np.linspace(0.,t.end,1+math.ceil(t.end/step))
        p=t.pos(s)
        pts[k]=p
        sample[k]=s
        trees[k]=cKDTree(p)
        z=nominal(s-424)[0]
        ctr=np.column_stack((s-424,np.full(len(s),Y0),z))
        d=np.linalg.norm(p-ctr,axis=1)
        # At intermediate s use the Lipschitz sum of the two speeds.
        center_speed=math.hypot(1.,1.875*(Z0-Z1)/min(DOWN-START,END-RISE))
        wall=11.5-t.diam*.5-d.max()-.5*step*(center_speed+m)
        lo=float(np.min(p[:,2])-t.diam*.5-.5*step*m)
        assert lo>6. and wall>.10 and rad>requirement(k)+3.,(lo,wall,k,rad)
        err=np.linalg.norm(p-xyz(source[k],s)[0],axis=1)
        gap=float(np.max(err))
        assert gap<.01,(k,gap)
        margin[k]=(100.,None,None)
        meta[k]=[t.diam,t.end,t.tail,source[k].length(),t.length(),t.growth,rad,u,m,wall,lo,gap]
        for a,pt,tan in zip(t.cs.x,t.pos(t.cs.x),t.pos(t.cs.x,1)):
            table.append([k,round(float(a),9),*pt.round(10),*tan.round(11)])
    pairs=[]
    for i,j in combinations(pts,2):
        radii=(bundle[i].diam+bundle[j].diam)*.5
        dst,idx=trees[i].query(pts[j],distance_upper_bound=radii+3.)
        n=dst.argmin()
        x=y=None
        if np.isfinite(dst[n]):
            x=sample[i][idx[n]]
            y=sample[j][n]
            v=dst[n]-radii
        else:v=3.
        bound=v-.5*step*(speed[i]+speed[j])-.00001
        for a,b,s in ((i,j,x),(j,i,y)):
            if bound<margin[a][0]:margin[a]=(float(bound),b,s)
        pairs.append([i,j,round(float(bound),6),*[round(float(a),6)if a is not None else ''for a in (x,y)]])
    assert len(pairs)==231
    brief=[[k,*np.round(v,6),round(margin[k][0],6),margin[k][1],round(float(margin[k][2]),6)]for k,v in meta.items()]
    minpair=min(pairs,key=lambda r:r[2])
    print('worst pair',minpair)
    assert minpair[2]>.12
    put('Comb','wire s_old X Y Z dX_ds dY_ds dZ_ds',table)
    put('Pairs','wire_a wire_b lower_mm at_a at_b',pairs)
    put('Runs','wire OD_mm end_s tail_mm old_mm new_mm growth_mm radius_lower_mm at_s '
        'speed_upper wall_lower_mm deck_lower_mm interpolation_mm pair_lower_mm nearest nearest_at_s',brief)
    report('Shape',dict(poses='Fixed on W01 only',start=START,down=DOWN,rise=RISE,end=END,
            centre_y=Y0,centre_z=[Z0,Z1,Z0],chords_mm=DX,pairs=len(pairs),wires=len(brief),station_step_mm=step,
            minimum_radius_mm=min(float(v[6])for v in meta.values()),minimum_wall_mm=min(float(v[9])for v in meta.values()),
            minimum_deck_mm=min(float(v[10])for v in meta.values()),closest_pair=minpair,
            extra_range_mm=[min(t.growth for t in bundle.values()),max(t.growth for t in bundle.values())],
            scope='Flat run between nominal s=0 and end of each P0 wire. Check curvature by derivative hulls, separation and containment with speed bounds. All 22 centres follow the surface normal through two eased bends. The vertical feed and first 90 degrees stay original. CAD pipe and production tolerances separate.'))


if __name__=='__main__':proof()
