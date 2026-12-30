"""Screen the external rigid station and unchanged distal links.

Enclose *added material* in a shoulder-centred ball, with further separating
slabs for the non-spherical cap. A21B and K11B are purely subtractive.
Use exact part AABBs in their parent frames over the actual 100 Hz jobs.
"""
from collections import defaultdict
import math
import sys
import numpy as np
from .c6_rise import fitted
from .c6_motion import scenario
from .drive_load import read_arrays
from .drive_virtual import NAMES
from .assist_model import (D,build,armset,ZC,BY,BZ,AR,AX,EXTRA)
from .assist_load import n,rows,read
from .assist_sweep import save
from .assist_skin import PLATE,OPEN,RING
from .geometry import bbox,move
from a350.job import DT

LIMIT=166.
ORIGIN=np.array([0.,0.,ZC])
SLAB=122.
BOX=np.array([
    [[-6.5,-61.,-72.],[78.,63.7,64.]],   # cheek, stops, posts, lower shoe
    [[72.,-61.,-71.],[85.,97.,137.]],  # bezel, clear shell and vented fascia
    [[26.,-16.,-55.],[69.,100.,120.]],  # gas spring, upper cleat & fasteners
    [[34.,-27.,1.90],[46.,136.,157.]], # new upper arm skin with cutouts
])


ZONES=[(-71.,-14.,64.),(-14.,31.,91.),(31.,56.,91.),(56.,67.,94.5),
       (67.,83.,97.),(83.,108.,93.5),(108.,137.,76.5)]


def shoulders():
    from .assist_skin import shroud
    from .geometry import Assembly,op,BRepAlgoAPI_Common,box,sub
    a=Assembly()
    shroud(a)
    checks=[]
    for z0,z1,y in ZONES:
        high=-1.e3
        for x in a.items.values():
            shape=move(x.part.solid,x.T)
            b=bbox(shape)
            if b[1,2]<ZC+z0 or b[0,2]>ZC+z1:continue
            q=op(BRepAlgoAPI_Common,shape,box(72.,100.,-80.,120.,ZC+z0,ZC+z1))
            if list(sub(q)):high=max(high,bbox(q)[1,1])
        assert high<y and high>0.,(z0,z1,high,y)
        checks.append([z0,z1,y,n(high)])
    return checks


def reach():
    # Cover radius is bounded by the maximum corner norm since all outer
    # radii at the extreme corners round inward. Reflex radii are remote.
    r=max(math.hypot(u,v)for u,v in PLATE)
    frame=math.hypot(r,78.)
    open_r=max(math.hypot(u,v)for u,v in OPEN)+9.6
    trim=math.hypot(open_r,81.7)
    fast=math.hypot(max(math.hypot(u,v)for u,v in RING)+2.75,84.7)
    moving=math.hypot(155.,22.9,45.5)
    ram=math.hypot(AR,AX)+18.5
    terms={'frame':frame,'trim':trim,'fasteners':fast,'moving':moving,'ram':ram}
    assert max(terms.values())<LIMIT
    return terms


def source():
    a=fitted()
    t=defaultdict(list)
    for k,x in a.items.items():
        if x.group in ('1','2'):continue
        b=bbox(move(x.part.solid,x.T))
        if x.group=='0' and b[1,2]<=SLAB:continue
        t[x.group].append((k,b))
    return t


def obs(data,o,g,F,A,threshold=5.,verbose=True):
    labels,b=zip(*data)
    b=np.array(b)
    r=[]
    # Nearest point in the part's enclosing box in group coordinates.
    for i in range(0,len(o),500):
        rel=o[i:i+500,None,:]
        lo=b[:,0,:]
        hi=b[:,1,:]
        gap=np.maximum(lo-rel,rel-hi)
        r.append(np.linalg.norm(gap.clip(min=0.),axis=2))
    v=np.vstack(r)
    margins=v-LIMIT
    for j in np.flatnonzero(margins.min(axis=0)<threshold):
        ids=np.flatnonzero(margins[:,j]<threshold)
        rot=F[ids]
        c=b[j].mean(axis=0)
        e=(b[j,1]-b[j,0])*.5
        center=np.einsum('jik,jk->ji',rot,c-o[ids])
        extend=abs(rot)@e
        lo=center-extend
        hi=center+extend
        gaps=np.maximum(lo[:,None,:]-BOX[:,1,:],BOX[:,0,:]-hi[:,None,:])
        dist=np.max(gaps,axis=2)
        # Split the tapered window into height bands. The shoulder sensors
        # pass the right edge at about mid-window height.
        zones=ZONES
        side=np.array([np.maximum.reduce((z0-hi[:,2],lo[:,2]-z1,lo[:,1]-ymax))
                     for z0,z1,ymax in zones]).min(axis=0)
        dist[:,1]=np.maximum(dist[:,1],side)
        # Transform the far-end envelope to the rotating G2 frame. This
        # keeps the empty triangular space below the upper beam available.
        b2=rot.copy()
        r=A[ids,None,1]
        s=np.sin(r)
        z=np.cos(r)
        b2[:,1]=z*rot[:,1]+s*rot[:,2]
        b2[:,2]=-s*rot[:,1]+z*rot[:,2]
        ctr=np.einsum('jik,jk->ji',b2,c-o[ids])
        ext=abs(b2)@e
        cap=np.maximum(np.array([34.,33.,-22.9])-ctr-ext,ctr-ext-[46.,155.,22.9])
        dist[:,3]=np.maximum(dist[:,3],cap.max(axis=1))
        shoe=np.maximum(np.array([26.,85.,-13.])-ctr-ext,ctr-ext-[54.,117.,13.])
        # Both gas endpoints live between X=43.5 and 68.5. Their y extrema
        # follow the upper anchor. The pivoted casing radius never exceeds 6.5.
        y=AR*z[:,0]
        limit=np.column_stack([np.zeros(len(y))+68.5,np.maximum(41.,y)+6.5,AR*s[:,0]+6.5])
        lower=np.column_stack([np.zeros(len(y))+43.5,np.minimum(41.,y)-6.5,np.zeros(len(y))-54.5])
        ram=np.maximum(lower-hi,lo-limit)
        dist[:,2]=np.maximum(dist[:,2],np.minimum(shoe.max(axis=1),ram.max(axis=1)))
        sep=dist.min(axis=1)
        if verbose and sep.min()<=0:
            u=sep.argmin()
            print('detail',g,labels[j],ids[u],np.round([*lo[u],*hi[u],*dist[u]],2),flush=True)
        margins[ids,j]=np.maximum(sep,margins[ids,j])
    ii=margins.argmin(axis=0)
    return [(labels[j],int(i),n(min(v[:,j])),n(margins[i,j]))for j,i in enumerate(ii)]


def screen(t):
    report=[]
    info=[]
    for i,name in enumerate(NAMES):
        job=scenario(i)
        q=np.radians([x.q for x in job.frames])
        assert np.array_equal(q,read_arrays(name,'fine')['angles'])
        poses=defaultdict(list)
        axes=defaultdict(list)
        for x in job.frames:
            frame=x.group_frames(job.pick,job.drop,job.angles)
            for g in t:
                f=frame[g]
                axes[g].append(frame['1'][:3,:3].T@f[:3,:3])
                poses[g].append(f[:3,:3].T@(ORIGIN-f[:3,3]))
        for g,b in sorted(t.items()):
            tests=obs(b,np.array(poses[g]),g,np.array(axes[g]),q)
            for k,f,r,margin in tests:
                report.append(dict(path=name,group=g,id=k,time_s=n(f*DT,2),samples=len(q),
                                   centre_distance_mm=r,margin_mm=margin))
            k,f,r,d=min(tests,key=lambda v:v[-1])
            info.append(dict(path=name,group=g,parts=len(b),samples=len(q),id=k,time_s=n(f*DT,2),
                             min_distance_mm=r,margin_mm=d))
        print(name,len(q),sorted([(v['id'],v['margin_mm'])for v in info if v['path']==name],
                      key=lambda v:v[1])[:4],flush=True)
    rows('External',info)
    rows('ExternalParts',report)
    return report


def main():
    terms=reach()
    t=source()
    print(terms,{k:len(v)for k,v in t.items()},flush=True)
    a=screen(t)
    bad=[r for r in a if r['margin_mm']<=0.]
    worst=min(a,key=lambda r:r['margin_mm'])
    result=dict(window_sections=shoulders(),volume_boxes_mm=BOX.tolist(),bounds_mm=terms,limit_mm=LIMIT,parts=sum(len(v)for v in t.values()),
            total=sum(r['samples']for r in a),nearest=worst,unresolved=bad)
    save('External',result)
    print(len(bad),worst,flush=True)
    assert not bad


if __name__=='__main__':main()
