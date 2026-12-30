"""Recompute the published P1..P5 neutral shapes and both moving taps.

One curve per distinct commanded angle, in local axes. The natural keyed
manifolds use J3 and J4 as a pair. Never infer J4 from J3. The R350 plate
uses the separate W01E elbow-approach path for P2.
"""
import sys
import numpy as np
from a350 import flex,reach
from a350.dress import round_path
from .q26_travel import read,AM,NAMES,save,digest
from .strand_path import carrying
from .tap_section import Loop
from .drive_pose import models

CASES=[('P1',(0,)),('P2',(1,)),('P3',(2,3)),('P4',(4,)),('P5',(5,))]
SIZE={'P1':11.,'P2':10.2,'P3':9.6,'P4':8.4,'P5':8.4}
N=10


def cases(tag):
    parts=[read(j)[1][:,dict(CASES)[tag]]for j in range(6)]
    if tag=='P2':
        parts=[np.column_stack((p,np.full(len(p),float(i==5))))for i,p in enumerate(parts)]
    return parts


def control(tag,angles):
    # Curved run positions use exactly the same ten-point fillet solves
    # as Strand.Span, including the dynamic length-control station.
    q=carrying().copy()
    def single(a):
        if tag=='P2':
            if a[1]==1.:return round_path(reach.shoulder(a[0]),35.,N)[0]
            q[1]=a[0]
        elif tag=='P3':q[2:4]=a
        elif tag=='P4':return flex.profile(a[0],N).p
        else:raise ValueError(tag)
        return flex.paths(q,only={tag},n=N)[tag].p
    points=[]
    for i,t in enumerate(angles):
        if i%3000==0:print(tag,i,'/',len(angles),flush=True)
        points.append(single(t))
    return np.array(points)


def branch(v,p):
    four=models()[0]
    aset=list(four.flex)
    out={k:[]for k in ['R','O',*aset]}
    for i in range(0,len(v),300):
        frame=Loop(v[i:i+300],p[i:i+300])
        ctrl,_=four.form(frame)
        for name,d in dict(R=frame.R,O=frame.O,**ctrl).items():out[name].append(d)
    return {k:np.concatenate(x)for k,x in out.items()}


def sixth(v):
    six=models()[1]
    out={k:[]for k in six.flex}
    for i in range(0,len(v),300):
        for name,d in six.form(v[i:i+300,0]).items():out[name].append(d)
    return {k:np.concatenate(x)for k,x in out.items()}


def precision(p):
    # Each interior section is a circular fillet. Sampling at the nodes
    # makes the covering radius for a segment the exact circular sag.
    starts=p[:,::N];ends=p[:,1::N]
    tang=ends-starts
    tang/=np.linalg.norm(tang,axis=-1)[:,:,None]
    angle=np.arccos(np.sum(tang[:,:-1]*tang[:,1:],axis=-1).clip(-1.,1.))
    radius=.5*np.linalg.norm(starts[:,1:]-ends[:,:-1],axis=-1)/np.sin(angle*.5)
    sag=radius*(1.-np.cos(angle/(2*(N-1))))
    assert np.isfinite(sag).all() and radius.min()>10. and angle.max()<np.pi
    return float(sag.max()),float(radius.min())


def generate(tag):
    values=cases(tag)
    x,idx=np.unique(np.vstack(values),axis=0,return_inverse=True)
    idx=idx.ravel()
    marks=np.cumsum([0]+list(map(len,values)))
    unique={f'i{j}':idx[a:b].astype(np.int32)for j,(a,b) in enumerate(zip(marks,marks[1:]))}
    for j,v in enumerate(values):assert np.array_equal(x[unique[f'i{j}']],v)
    payload={'angles':x,**unique}
    spec=dict(name=tag,distinct=len(x),poses=int(marks[-1]),radius_mm=SIZE[tag])
    if tag in ('P2','P3','P4'):
        p=control(tag,x)
        sag,minimum=precision(p)
        spec.update(max_sag_mm=sag,min_fillet_mm=minimum)
        payload['points']=p
        if tag=='P3':payload.update(branch(x,p))
        if tag=='P4':payload.update(sixth(x))
    file=AM/(tag+'.npz')
    np.savez_compressed(file,**payload)
    spec.update(cache_sha256=digest(file),arrays={k:v.shape for k,v in payload.items()})
    save(AM/(tag+'.json'),spec)
    print(tag,spec['distinct'],spec.get('max_sag_mm'),file,flush=True)


if __name__=='__main__':
    for tag in sys.argv[1:]or ('P3','P4','P2','P1','P5'):generate(tag)
