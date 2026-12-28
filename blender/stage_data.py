"""Prepare fixed orthographic projections for Blender and the ID buffer."""
from pathlib import Path
import numpy as np
import json
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'build'/'stages'
def pin(t):
    x,y,z,i,j,k,h,d=t
    axis=np.array([i,j,k]);start=np.array([x,y,z]);m=48
    u=np.array([0.,1.,0.]);v=np.cross(axis,u)
    angles=np.arange(m)*2*np.pi/m
    rows=(np.outer(np.cos(angles),u)+np.outer(np.sin(angles),v))*d*.5+start
    xyz=np.concatenate([rows,rows+axis*h])
    f=[]
    for a in range(m):
        b=(a+1)%m
        f.extend([(a,b,b+m),(a,b+m,a+m)])
        if 1<=a<m-1:f.extend([(0,b,a),(m,a+m,b+m)])
    return xyz.astype('f'),np.array(f,dtype=np.int32)
def unit(a):
    return np.asarray(a)/np.linalg.norm(a)
def camera(eye):
    n=unit(eye);u=unit(np.cross([0.,0.,1.],n));up=unit(np.cross(n,u))
    return np.array([u,up,n])
def field(view,geo,fit):
    P=camera(view['eye'])
    lo=np.full(3,np.inf);hi=-lo
    for group in view['groups']:
        delta=np.array(group['xyz'])if not fit else np.zeros(3)
        for k in group['bodies']:
            pts=(geo[k][0]+delta)@P.T
            lo=np.minimum(lo,pts.min(axis=0));hi=np.maximum(hi,pts.max(axis=0))
    dx,dy,dz=hi-lo
    scale=max(dx,dy*1.25)*1.106
    center=P.T@((lo+hi)*.5)
    return P,scale,center
def get():
    data=json.loads((DIR/'views.json').read_bytes())
    with np.load(ROOT/'build/screws/c6-station.npz',allow_pickle=False)as src:
        assert data['step']==src['step'].item()
        v=src['v'];f=src['f'];n=src['names'].tolist();a=src['b1'];b=src['b2']
        geo={k:(v[a[j]:a[j+1]],f[b[j]:b[j+1]])for j,k in enumerate(n)if k in data['colors']}
    geo.update({k:pin(t)for k,t in data['probes'].items()})
    assert geo.keys()==data['colors'].keys()
    return data,geo
