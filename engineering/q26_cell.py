"""Mobile Q26 heads on the S48 arm, plus the real low P0 path.

Cache changes only. The CAD source of each pose is independent of the
Blender data. Original cabinets, shoulders and hose loops are left alone.
"""
import math
import json
from pathlib import Path
import numpy as np
import trimesh
from a350 import spec as s
from .assembly import carrying
from .q26_trough import HERE as L,runs,rgb
from .q26_station import C,BASE
from .q26_travel import read
from .q26_motion import save,assembly
from .q26_floor import hardware
from .q26_visual import sha,LIB,ROOT
from .q26_stock import read as table
from .export import triangles
from .geometry import bbox,move
from .q26_path import KITS

HERE=LIB/'cell'
OLD=LIB.parent
PRIMARY=ROOT/'blender/A350-S48.blend'


def curve(t):
    """Return [Knot, Incoming, Outgoing]. Quarter arc in 8 cubics."""
    r=70.-t.u
    y=-117.+t.v
    p0=np.array([-510.+t.u,y,-126.])
    a=np.linspace(0.,np.pi*.5,9)
    co=np.column_stack((-440.-r*np.cos(a),np.full(len(a),y),-14.+r*np.sin(a)))
    dp=np.column_stack((r*np.sin(a),np.zeros(len(a)),r*np.cos(a)))*(4./3.*np.tan(a[1]/4.))
    x=t.cs.x
    p=t.pos(x);v=t.pos(x,1)
    v0=np.r_[0.,np.diff(x)][:,None]*v/3.
    v1=np.r_[np.diff(x),0.][:,None]*v/3.
    ctrl=np.concatenate((np.array([[p0,p0,p0]]),np.stack((co,co-dp,co+dp),1),np.stack((p,p-v0,p+v1),1)))
    def straight(i):
        step=(ctrl[i+1,0]-ctrl[i,0])/3.
        ctrl[i,2]=ctrl[i,0]+step
        ctrl[i+1,1]=ctrl[i+1,0]-step
    straight(0)
    straight(9)
    # Independent mid-interval and tangent comparisons to the CAD path.
    pts=np.column_stack([np.linspace(0.,1.,65)]*3)
    steps=ctrl[1:-1,0]
    dx=ctrl[1:-1,2]-steps
    dy=steps-ctrl[1:-1,1]
    assert np.max(np.linalg.norm(np.cross(dx,dy),axis=1))<1.e-7
    assert np.min((dx*dy).sum(1))>0.
    err=0.
    for z in pts[:,0]:
        w=1.-z
        q=w**3*ctrl[:-1,0]+3*w*w*z*ctrl[:-1,2]+3*w*z*z*ctrl[1:,1]+z**3*ctrl[1:,0]
        err=max(err,float(np.max(abs(np.linalg.norm(q[1:9,:][:,[0,2]]-[-440.,-14.],axis=1)-r))))
        assert np.max(abs(q[10:]-t.pos(x[:-1]+z*np.diff(x))))<1.e-8
    assert err<.00002
    return ctrl,err


def main():
    HERE.mkdir(parents=True,exist_ok=True)
    old=json.loads((ROOT/'mechanical/Assist/Blender.json').read_bytes())
    assert old['sha256']==sha(PRIMARY)
    ref=json.loads((C/'S48.json').read_bytes())
    for k,file in [('P0',L/'P0-Low.step'),('Saddle',L/'P0-Saddle.step'),('Q26',C/'W01-Tools.step')]:
        assert ref['inputs'][k]==sha(file)
    index={(v['group'],v['key']):np.array([float(v[k])for k in 'xmin ymin zmin xmax ymax zmax'.split()])
          for v in table(C,'S48-Index')}
    stat=carrying()
    kit=json.loads((LIB/'kit.json').read_bytes())
    a=assembly()
    actors={}
    keep={}
    for k,v in a.items.items():
        if v.group in KITS:
            r=kit['frames'][v.group]['actors'][k]
            q=np.array(r['local'])
            q[1,3]+=s.HUB
            assert r['ref']==v.part.code and np.max(abs(q-v.T))<1.e-7,k
            installed=index['Q26',k+'_'+v.part.code]
            err=np.max(abs(bbox(move(v.part.solid,v.world(stat))).ravel()-installed))
            assert err<.0001
            actors[k]=dict(part=v.part.code,group=v.group,T=v.T.tolist())
        if v.group in ('L','R'):
            keep[k]=dict(part=v.part.code,group=v.group,T=v.T.tolist())
    assert len(actors)==114 and len(keep)>=6
    fixed={}
    npz={}
    for k,p,m in hardware():
        code=p.code
        if 'v'+code not in npz:
            v,f=triangles(p.solid,.015,.146)
            surf=trimesh.Trimesh(v,f,process=False)
            surf.merge_vertices(digits_vertex=5)
            npz['v'+code]=np.asarray(surf.vertices,dtype=np.float32)
            npz['f'+code]=np.asarray(surf.faces,dtype=np.int32)
        assert np.max(abs(bbox(move(p.solid,m)).ravel()-index['Saddle',k+'_'+code]))<.0001
        fixed[k]=dict(part=code,T=m.tolist(),desc=p.desc,mass=1000.*p.data[3],finish={
            'Q26L':'Basalt','Q26M':'Ruby'}.get(code,'Nickel'))
    wiring={}
    for k,t in runs().items():
        ctrl,err=curve(t)
        npz[k]=ctrl
        wiring[k]=dict(OD=t.diam,hex=rgb(k),mm=t.length()+t.tail,arc_error=err,knots=len(ctrl))
        assert abs((t.u-510.)-ctrl[0,0,0])<1.e-6
    F,q=read(4)
    assert len(q)==10897
    for k in (*KITS,'6','1','2'):npz['F'+k]=F[k]
    npz['q']=q
    # Nominal W01 C6 inspection pose has T1 on +32 and T2 still parked.
    d=np.linalg.norm(F['T1'][:,:,3]-stat['T1'][:3,3],axis=1)
    near=int(d.argmin())
    # Trajectory samples may straddle the inspection height.
    assert d[near]<1. and np.max(abs(F['T2'][near]-stat['T2'][:3]))<1.e-6
    store=HERE/'cell.npz'
    np.savez_compressed(store,**npz)
    sources=[PRIMARY,C/'S48.json',C/'S48-Index.csv',C/'Switch.json',LIB/'kit.json',LIB/'mesh.npz',store,
             L/'Comb.csv',L/'P0-Low.step',L/'P0-Saddle.step',C/'W01-Tools.step']
    save(HERE/'ref.json',dict(actors=actors,jaws=keep,fixed=fixed,runs=wiring,nearest=near,
        dz=float(d[near]),hub=s.HUB,station=ref['step_sha256'],
        sources={f.relative_to(ROOT).as_posix():sha(f)for f in sources}))
    print('Q26 cell',len(actors),len(keep),len(fixed),len(wiring),near,d[near],max(v['arc_error']for v in wiring.values()),flush=True)


if __name__=='__main__':main()
