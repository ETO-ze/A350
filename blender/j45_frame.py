"""Fit the entire translated silhouette in the shot, with subtitle clearance."""
from j45_story import *
import numpy as np

CONTROL={
    'Rest':['A','B0','K02','J','M','N','SP'],
    'Complete':['A','B0','K02','J','M','N','SP'],
    'Clear':['A','B0','K02','J','M'],
    'Deck':['J45','SP'],
    'H3':['J2','A11'],'R5':['A31'],'R7':['A42'],'F4':['J5','M5','N4-Tip'],
    'Elbow':['J3','A21','A31','N2-Tip','N3-Tip'],
    'Feet':['N5-Foot','N5-Shim'],
    'Tab':['N5-Foot','N5-Shim'],
    'Right':['N5-'],'Left':['N4-'],'Upper':['N3-'],'Lower':['N2-'],
    'Exit':['J45-01','SP','A11','A21','A54','J2','J3']
}


def framing(shot,points):
    name,start,mode,stage,digits,ctr,way,width,token=shot
    focal=78. if width>300 else 92.
    d=np.asarray(way,float)
    d/=np.linalg.norm(d)
    u=np.cross([0.,0.,1.],d)
    u/=np.linalg.norm(u)
    v=np.cross(d,u)
    if name not in CONTROL:
        return ctr,d,width,focal
    times=([start]if mode=='still'else [start,start+15,start+21,start+61 if name in ['Exit','F4']else start+40])
    times.append(next((s[1]-1 for s in SHOTS if s[1]>start),LAST))
    visited=set()
    cloud=[]
    for t in times:
        visible,delta=pose(t)
        for key in sorted(visible):
            if key.startswith(tuple(CONTROL[name])) or (mode=='slide'and key in DATA['cuts'][token]['moving']):
                shift=delta.get(key,(0.,0.,0.))
                if (key,shift)in visited:
                    continue
                visited.add((key,shift))
                row=DATA['parts'][key]
                T=np.array(row['T'])
                cloud.append(points[row['ref']]@T[:3,:3].T+T[:3,3]+shift)
    xyz=(np.vstack(cloud)-ctr)@np.column_stack((u,v,d))
    solve=[]
    for col,l,r in [(xyz[:,0],.45,.45),(xyz[:,1],.395*9/16,.435*9/16)]:
        a=max(col+r*xyz[:,2]*36./focal)
        b=min(col-l*xyz[:,2]*36./focal)
        width=max(width,(a-b)/(l+r))
        solve.append((a,b,l,r))
    center=np.array(ctr,dtype=float)
    for (a,b,l,r),axis in zip(solve,[u,v]):
        center+=np.clip(0.,a-r*width,b+l*width)*axis
    return center,d,width,focal
