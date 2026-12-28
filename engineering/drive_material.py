"""Drive mass distribution, built from the issued centreline geometry (mm, g).

One material station is a little cross-section, not a point fixed in space.
On each segment the same fraction of neutral-axis parameter stays associated
with a mass once the arm moves. The total per stock item never changes.
"""
from collections import defaultdict
from functools import lru_cache
from dataclasses import dataclass
import json
import numpy as np
from scipy.interpolate import CubicSpline
from a350 import flex,fan,reach
from a350.kinematics import frames
from .drive_pose import AT,Span,local,starts,section_name,carrying,models,mag,fourth_frame
from .tap_paths import tables
from . import tap_y12,tap_m3,tap_y21,tap_y22
from .drive_cell import DEST as DRIVE
from .qc_request import read,write
from .geometry import props
from .dynamics import EXTRA

OUT=DRIVE/'Loads'
SLEEVE='P1-P5'
SPLICE={'Y12':('C01-B','C01-C','C01-S2'),'Y21':('C02-A','C02-B','C02-S1'),
        'Y22':('C02-B','C02-C','C02-S2')}
FIXED={'M3':'G2','Y12':'G1','Y21':'P3','Y22':'G4'}
# Labels in Moving.csv repeat for a few different categories.
def budgets():
    data={}
    for key,category,_,_,m,_ in read(DRIVE/'Moving.csv')[1:]:
        if float(m)==0:continue
        key=key if ' 'not in key else category
        if key in data:raise ValueError(key)
        data[key]=float(m)
    return data
GRAMS=budgets()
TOTAL=round(sum(GRAMS.values()),6)
LUMPED=round(1000*sum(m for k,m,*_ in EXTRA if k.isdigit()),4)
assert abs(TOTAL-json.loads((DRIVE/'Stock.json').read_bytes())['moving_estimate_g'])<1e-6
def transform(p,F):return p@F[:3,:3].T+F[:3,3]

@dataclass
class Item:
    key:str
    name:str
    group:str
    weights:np.ndarray
    label:str
    start:int
    end:int
    @property
    def cut(self):return slice(self.start,self.end)

def conductor(tag,k):
    if k.startswith('Y'):
        a,b,c=k.split('-')
        assert a==tag and c in 'HL'
        return SPLICE[tag]['ABS'.index(b)],.5
    return k,1.

@lru_cache(None)
def brackets(tag):
    # All new seats retain the old K16 or K19. Only the added volume
    # contributes here, avoiding duplication of installed clamp mass.
    mod={'Y12':tap_y12,'Y21':tap_y21,'Y22':tap_y22}[tag]
    masses=[];origin=np.linalg.inv(mod.F)
    for name,o,_ in mod.placed():
        vol,c=props(o)
        c=transform(c,origin)
        if name in ('K16Y','K19Y'):
            pre,x=props(mod.original())
            c=(c*vol-x*pre)/(vol-pre);vol-=pre
            assert abs(vol*.00102-GRAMS[tag])<.001
            key=tag
        elif 'K17Z'in name:key='K17Z'
        elif name.startswith('K23'):key=name
        elif name.endswith(('-H','-L')):key='sealed'
        elif 'Wrap'in name:continue
        else:key='fasteners'
        masses.append((name,key,vol,c))
    z=[c for _,k,_,c in masses if k=='sealed']
    assert len(z)==2
    masses.append((tag+'-soft','soft',1.,np.mean(z,axis=0)))
    return masses

@lru_cache(None)
def branch_fixed(tag):
    m={'Y12':tap_y12,'M3':tap_m3,'Y21':tap_y21,'Y22':tap_y22}[tag]
    if tag=='Y21':return models()[0].fixed
    if tag=='Y22':return models()[1].fixed
    return tables(m.P/'Knots.csv')

def elbow(v,nearby=False):
    m=models()[0];t=fourth_frame(v)
    if not nearby:
        data,slip=m.form(t)
    else:
        # Only for the virtual displacement of the joint which is not
        # travelling. Both published branches meet exactly at (bracket,0).
        # Do not extrapolate an actual simultaneous J3/J4 trajectory.
        a,b=m.charts['a'],m.charts['b']
        def blend(k):
            out=a[k](v[0])+b[k](v[1])-b[k](0.)
            assert np.isfinite(out).all()
            return out[None]
        data,slip=m.project(t,blend)
    F=np.eye(4)
    F[:3,:3]=t.R[0];F[:3,3]=t.O[0]
    return F,data,slip[0]

class Material:
    def __init__(self,pitch=18.):
        self.pitch=pitch
        self.items={};self.weights={};self.reference={}
        self.standard=carrying().copy()
        self.count=defaultdict(int)
        for tag in AT:self.reference[tag]=self.pose(tag,self.standard,record=True)
        self.fixed()
        sums=defaultdict(float)
        for h in self.items.values():sums[h.key]+=sum(h.weights)
        if set(sums)!=set(GRAMS):raise ValueError((sums.keys()-GRAMS.keys(),GRAMS.keys()-sums.keys()))
        for k,n in self.count.items():self.weights[k]=np.zeros(n)
        for h in self.items.values():
            self.weights[h.group][h.cut]=h.weights*(GRAMS[h.key]/sums[h.key])*.001
        assert abs(sum(np.sum(v)for v in self.weights.values())-TOTAL*.001)<1.e-9
        for key,h in self.reference.items():
            assert np.isfinite(h).all() and h.shape==(self.count[key],3),key

    def put(self,name,key,group,weights,unit):
        if name in self.items:raise ValueError(name)
        a=self.count[group]
        assert min(weights)>0 and np.isfinite(weights).all()
        self.count[group]+=len(weights)
        self.items[name]=Item(key,name,group,weights,unit,a,self.count[group])

    def wire(self,name,key,group,evaluate,L,record,factor=1.):
        # The centre stations are fixed fractions of parameter. The mass
        # per cell follows its measured reference arclength, not the chord
        # between moving clamp centres. Four sub-chords per cell.
        if record:
            n=max(3,int(np.ceil(L/self.pitch)))
            u=np.linspace(0.,1.,4*n+1)
            pts=evaluate(u*L)
            d=mag(np.diff(pts,axis=0)).reshape(n,4).sum(axis=1)
            self.put(name,key,group,d*factor,'mm'if factor==1. else'half-mm')
            return pts[2::4]
        h=self.items[name]
        assert h.group==group and h.key==key
        n=len(h.weights)
        return evaluate((np.arange(n)+.5)*(L/n))

    def hardware(self,tag,group,M,record):
        points=[]
        for k,key,vol,p in brackets(tag):
            if record:self.put(tag+'/'+k,key,group,np.array([vol]),'mm3'if key!='soft'else'share')
            points.append(transform(p,M))
        return np.array(points)
    def static(self,tag,group,M,record):
        out=[]
        for name,c in branch_fixed(tag).items():
            key,factor=conductor(tag,name)
            data=self.wire(tag+'/'+name,key,group,c,c.x[-1],record,factor)
            out.append(transform(data,M))
        if tag!='M3':out.append(self.hardware(tag,group,M,record))
        return np.vstack(out)
    def fixed(self):
        for tag in ('Y12','M3','Y22'):
            group=FIXED[tag]
            self.reference[group]=self.static(tag,group,tap_y22.C if tag=='Y22'else np.eye(4),True)
        # Fan coordinates are already in the J6 parent frame, before the TCP.
        tail=[]
        for k,item in sorted(fan.fixed(160).items()):
            p=item.p
            s=np.r_[0.,np.cumsum(mag(np.diff(p,axis=0)))]
            assert min(np.diff(s))>0
            tail.append(self.wire('G6/'+k,k,'G6',CubicSpline(s,p),s[-1],True))
        self.reference['G6']=np.vstack(tail)
    def active(self,tag,grp,M,data,model,record):
        out=[]
        for k,obj in model.flex.items():
            key,factor=conductor(tag,k)
            def curve(x):return obj.basis(x)@data[k][0]
            v=self.wire(tag+'/'+k,key,grp,curve,obj.s[-1],record,factor)
            out.append(transform(v,M))
        return np.vstack(out)
    def pose(self,tag,q,record=False,nearby=False,r350=False):
        F=frames(q)
        route=reach.paths if r350 and tag=='P2' else flex.paths
        span=Span(tag,q,F,route(q,only={tag},n=10)[tag],10)
        out=[];d=np.zeros(2)
        if tag=='P3':
            M,c,d=elbow(q[2:4],nearby)
            out.append(self.static('Y21',tag,M,record))
            out.append(self.active('Y21',tag,M,c,models()[0],record))
        if tag=='P4':
            mod=models()[1]
            out.append(self.active('Y22',tag,tap_y22.C,mod.form(q[4]),mod,record))
        for k in span.pre:
            for a,b in starts(tag,k,span.L,d):
                key=section_name(tag,k,a)
                def fn(s):return local(span,k,a+s)
                out.append(self.wire(tag+'/'+key,key,tag,fn,b-a,record))
        out.append(self.wire(tag+'/jacket',SLEEVE,tag,lambda x:span.axis.location(x)[0],span.L,record))
        return np.vstack(out)
    def inventory(self):
        rows=[]
        for h in self.items.values():
            g=h.group
            points=self.reference[g][h.cut]
            mass=self.weights[g][h.cut]*1.e3
            centre=np.average(points,weights=mass,axis=0)
            rows.append([h.key,h.name,g,AT[g]if g in AT else int(g[1:]),len(points),
                         h.label,round(sum(h.weights),6),round(sum(mass),8),*centre.round(6)])
        return rows

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    m=Material(9.)
    for k,v in m.reference.items():
        print(k,len(v),round(sum(m.weights[k])*1000,6),np.round(np.average(v,axis=0,weights=m.weights[k]),4))
    rows=m.inventory()
    print(len(rows),TOTAL,LUMPED)
    write(OUT/'Stations.csv','stock piece group parent points weight_basis reference g x_mm y_mm z_mm'.split(),rows)
if __name__=='__main__':main()
