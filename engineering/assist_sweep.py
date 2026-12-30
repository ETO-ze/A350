"""Interframe collision screens for the optional shoulder module.

Angles in deg. The two temporary stops, two X-axis ball pivots and sliding
fit are treated individually, not by suppressing entire links. .02 mm is
a tessellation setting, not proof of exact clearance between sampled poses.
"""
import itertools
import json
import sys
import math
from collections import defaultdict

import fcl
import numpy as np
from a350.kinematics import frames,offset,rx,rz
from a350.dress import apply
from .assist_model import (D,CACHE,armset,build,coordinates,LOW,HIGH,ZC,FIXED,XP,REPLACED,
                          STOP,LAND,axis,service,AR,BY,BZ,ROD,BARREL,SEAT,AX)
from .assist_load import n,read,rows,L0,L1,DN
from .geometry import bbox,move,sub
from .export import triangles,writecsv
from .dress_test import bvh
from .wrist_parts import common,distance

Q0=(0.,45.,-60.,0.,-55.,0.)


def sample(th):
    return (0.,float(th),*Q0[2:])


def save(tag,rec):
    (D/(tag+'.json')).write_text(json.dumps(rec,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')


def units(a):
    cache={}
    out={}
    for k,x in a.items.items():
        if x.group not in ('1','2','L','U'):continue
        p=x.part
        if p.code not in cache:
            cache[p.code]=triangles(p.solid,.02,.148)
        w,t=cache[p.code]
        out[k]=(k,apply(x.T,w.astype(float)),t)
    return out


def clearance(g,h):
    key=fcl.DistanceResult()
    m=fcl.distance(g[0],h[0],fcl.DistanceRequest(enable_nearest_points=True),key)
    if m<=0.:
        o=fcl.CollisionResult()
        fcl.collide(g[0],h[0],fcl.CollisionRequest(enable_contact=True),o)
        if o.contacts:
            return (0.,g[1][o.contacts[0].b1],h[1][o.contacts[0].b2])
    return (float(m),g[1][key.b1],h[1][key.b2])


def shoulder(A):
    alln=units(A)
    extra=set(armset(A))
    results=[]
    checks=0
    contacts=[]
    for mode in ('work','service'):
        # The cap, upper stop and its entire screw pack are absent during
        # the extension-only installation. No forearm or loom is fitted.
        dry=mode=='service'
        tables=defaultdict(list)
        for k,unit in alln.items():
            item=A.items[k]
            if dry and item.stage in ('H3e','L3s','F4s'):continue
            if k.startswith('P-')and '.'not in k:key=k
            elif k=='A21B':key=k
            elif k=='S48-L':key='base-lug'
            elif k=='S48-U':key='beam-lug'
            elif k not in extra:key='O'+item.group
            else:key='S'+item.group
            tables[key].append(unit)
        # Windowed beam/fixed plate need only one moving group transform.
        chart={k:A.items[t[0][0]].group for k,t in tables.items()}
        buckets={k:bvh(t) for k,t in tables.items()}
        pairs=[]
        for u,v in itertools.combinations(sorted(tables),2):
            if chart[u]==chart[v] or (u,v)==('O1','O2'):continue
            if ('A21B'in (u,v) and (u.startswith('P-')or v.startswith('P-'))):continue
            if {u,v}in ({'SL','base-lug'},{'SU','beam-lug'},{'SL','SU'}):continue
            pairs.append((u,v))
        amin=65. if dry else LOW
        amax=service(L1+DN)if dry else HIGH
        grid=np.linspace(amin,amax,1+int(math.ceil((amax-amin)*10)))
        best={k:(1.e4,)for k in pairs}
        for pos,angle in enumerate(grid):
            f=coordinates(sample(angle))
            for k in tables:
                M=f[chart[k]]
                buckets[k][0].setTransform(fcl.Transform(M[:3,:3],M[:3,3]))
            for k in pairs:
                u,v=k
                record=(*clearance(buckets[u],buckets[v]),angle)
                if record<best[k]:best[k]=record
                checks+=1
            if pos%100==0:print(mode,pos,len(grid),checks,min(best.values()),flush=True)
        for (u,v),(d,i,j,t)in best.items():
            F=coordinates(sample(t))
            def obj(key):
                x=A.items[key]
                return move(x.part.solid,x.world(F))
            x,y=obj(i),obj(j)
            exact=distance(x,y)
            vol=common(x,y)if exact<.000001 else 0.
            row=dict(stage=mode,a=u,b=v,samples=len(grid),gap_mesh_mm=n(d),
                first=i,other=j,J2_deg=n(t),gap_mm=n(exact),volume_mm3=n(vol))
            if d<=0. or exact<1e-6:contacts.append(row)
            results.append(row)
    rows('Pitch',results)
    for r in contacts:print('touch',r,flush=True)
    return dict(checks=checks,pairs=len(results),contacts=contacts,
         min_pair=min(results,key=lambda v:v['gap_mm']))


def intentional(A):
    fixed=[]
    # Exact BRep distances at the tangencies and after an inward motion.
    # The mathematical extension beyond a stop is only a contact witness.
    for tag,ang,sign in (('LO',LOW,1.),('HI',HIGH,-1.)):
        k='P-'+tag
        pivot=A.items[k]
        arm=A.items['A21B']
        t=coordinates(sample(ang))
        center=np.linalg.inv(t['2'])@pivot.world(t)
        lever=LAND[int(tag=='HI')]
        expected=(16.,lever,-32.*sign)
        assert np.allclose(center[:3,3],expected)
        for da in (-.05,0.,.05,.5,1.,3.):
            q=ang+sign*da
            f=coordinates(sample(q))
            u=move(pivot.part.solid,pivot.world(f))
            v=move(arm.part.solid,arm.world(f))
            gap=distance(u,v)
            vol=common(u,v)
            predicted=lever*math.sin(math.radians(da))+32.*(math.cos(math.radians(da))-1.)
            print(tag,da,gap,predicted,vol,flush=True)
            # Include the entry chamfer from U=0,V=±30 to U=44,V=±24.
            along=lever*math.cos(math.radians(da))-32.*math.sin(math.radians(da))
            h=predicted+8.
            slope=6./44.
            if along-h*slope<44.:
                predicted=min(predicted,(h+slope*(along-44.))/math.hypot(1.,slope)-8.)
            assert abs(gap-max(0.,predicted))<1e-5
            assert (vol<.00001)==(da>=0.)
            fixed.append([tag,da,n(q),n(predicted),n(gap),n(vol)])
    writecsv(D/'Stops.csv','post inboard_deg J2_deg signed_mm exact_mm volume_mm3'.split(),fixed)
    balls=[]
    for q in (LOW,45.,65.,87.25,HIGH,service(168.)):
        f=coordinates(sample(q))
        for u,v in (('GS-L','S48-L'),('GS-U','S48-U'),('GS-R','GS-B')):
            x,y=[move(A.items[k].part.solid,A.items[k].world(f))for k in (u,v)]
            gap=distance(x,y)
            vol=common(x,y)
            assert vol<1.e-5
            if u!='GS-R':assert gap<1.e-5
            else:assert gap>=.09999
            balls.append([u,v,n(q),n(gap),n(vol)])
    writecsv(D/'Pivots.csv','a b J2_deg gap_mm common_mm3'.split(),balls)
    return dict(contacts=len(fixed),pivots=len(balls))


def main():
    a=build()
    r=intentional(a)
    result=shoulder(a)
    save('Pitch',{**result,**{'fit':r}})
    print(result,flush=True)
    assert not result['contacts']


if __name__=='__main__':main()
