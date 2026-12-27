"""Nominal PARK, E mast, Q1-C with full undeformed master envelope.

These rays check only the printed marker footprints. B99 population windows
use simulated images. Separate C6 measurements also test the lid and screws.
"""
from .integrated import NAMES,geometry,routes,build_station,state,offset
from .dress_test import geometry as meshes,tube,bvh
from .b99_vision import markers,LAYOUTS,poses
from .sight import cast
from .c6_optics import NEW_EYE
from a350.dress import apply
from a350.vision import write,s
from a350.job import Job
import numpy as np
import sys,gc

EYES=[NEW_EYE,(-20.5,229.,762.)]
def check(profile,master):
    A=geometry(profile)
    A.items['M01'].part=master
    parts=meshes(A)
    F=state();snap=Job().frames[0]
    assert all(np.allclose(F[k],x)for k,x in snap.group_frames().items())
    fixed=routes(snap.q,F)
    data=[]
    layout=LAYOUTS.get(profile,LAYOUTS['P1'])
    for mode in ('pick','drop','empty'):
        after=mode=='drop'
        source=s.DROP if after else s.PICK
        for k in source:F['load'+k]=offset(*source[k])
        shapes=[(k,apply(F[g],p),f) for g,rows in parts.items()
                if mode!='empty'or not g.startswith('load') for k,p,f in rows if k!='OPT']
        for k,c in fixed.items():
            p,f=tube(c.p,c.radius)
            shapes.append((k,apply(F[c.frame],p),f))
        obj,names=bvh(shapes)
        tags=markers(layout,{} if mode=='empty'else poses(source),after)
        for eye in EYES:
            row=cast(obj,names,tags,after,eye)
            row.update(mode=mode,eye=eye,ids=[k for k,_ in tags])
            assert not row['blocked'],(profile,row)
            data.append(row)
        del obj,names,shapes
    print('sight',profile,len(data),sum(r['casts'] for r in data),flush=True)
    return data

def main(names):
    master=build_station().items['M01'].part
    data={}
    for k in names or NAMES:
        data[k]=check(k,master)
        gc.collect()
    n=sum(r['casts']for rows in data.values()for r in rows)
    if tuple(data)==NAMES:
        write(s.ROOT/'verification'/'Q1Sight.json',dict(
            scope='Geometric PARK, E optical axis. 9x9 grid per marker including border. Nominal and one displaced pupil. Unmodified M01 external proxy for occlusion only. Excludes OPT. No lens model, off-angle cases, real manufacturing or sag.',
            samples=n,fixtures=data))
    print('total',n,flush=True)
if __name__=='__main__':main(sys.argv[1:])
