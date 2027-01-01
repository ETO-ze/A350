"""Collect the Q26.1 generated BReps, paths and virtual cable work for a separate solver.

Only this extraction requires OCCT and the local Drive cable result cache.
The exported data is numeric, in SI apart from labelled millimetre/degree columns.
"""
from pathlib import Path
import json,hashlib,csv
import numpy as np
from a350 import spec as s
from .q26_load import complete, mounted, fitted, body_data, assist, corrected, scenario, NAMES, read_arrays, DT
from .drive_load import plans
from .assist_load import AR,AX,BY,BZ,ZC
from .geometry import bbox,move

DIR=s.ROOT/'verification/Final/Inputs'
BASE=s.ROOT/'mechanical/Interface/Q26'

def sha(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()

def item(b):
    m,c,J=b
    c=np.asarray(c);J=np.asarray(J)
    if m<=0 or not np.isfinite(c).all() or not np.allclose(J,J.T,atol=1e-12):
        raise ValueError('invalid rigid-body mass properties')
    v=np.linalg.eigvalsh(J)
    if v[0]<=0 or v[2]>v[0]+v[1]+1e-10:raise ValueError(('invalid principal moments',v))
    return dict(kg=float(m),com_m=c.tolist(),inertia_kgm2=J.tolist())

def generate():
    DIR.mkdir(exist_ok=True,parents=True)
    A=mounted(fitted(),complete()[0])
    bodies=body_data(A,t1=0.,arm_wiring=False)
    links={k:item(b)for k,b in bodies.items()if not k.startswith('load')}
    extra=[dict(frame=k,sgn=int(np.sign(m)),**item((abs(m),c,I*np.sign(m))))for k,m,c,I in assist()]
    payload={lbl:dict(rig=fam,net_g=None if net is None else float(net),**item(b))for fam,lbl,net,b in plans()}
    payload['6x50g']=dict(rig='C6',net_g=300.,**item(corrected()[1]))
    payload['sheet']=dict(rig='T2',net_g=60.,**item(bodies['loadT2']))
    assert len(payload)==22
    assert abs(bodies['loadT1'][0]-payload['6xP14']['kg'])<1e-9
    axes=[[0,0,-1],[1,0,0],[1,0,0],[0,1,0],[1,0,0],[0,1,0]]
    offsets=[[0,0,0],[0,0,s.SHOULDER_Z],[0,s.ARM,0],[0,0,0],[0,s.FORE,0],[0,0,0]]
    d=dict(revision='Q26.1',links=links,extra=extra,loads=payload,axis=axes,offset_mm=offsets,
           tcp_mm=s.TCP,seam_mm=s.SEAM,limits_deg=s.LIMITS,rate_deg_s=s.SPEED,accel_deg_s2=s.ACCEL,
           reference_Nm=s.REFERENCE_NM,actuators=s.MODELS,step_s=DT,shoulder_mm=[AX,BY,BZ,ZC,AR],
           sockets_mm=s.DOCKS,lock_gap_mm=s.LOCK_GAP,radius_mm=s.RADIUS,paths={})
    contacts=[]
    for n,t in A.items.items():
        if t.group not in ('L','R','loadT1','loadT2','T2'):continue
        box=bbox(move(t.part.solid,t.T))
        contacts.append(dict(id=n,part=t.part.code,group=t.group,box_mm=box.round(6).tolist()))
    d['envelopes']=contacts
    print('links, S48 mass changes, payloads',len(links),len(extra),len(payload),flush=True)
    for i,name in enumerate(NAMES):
        j=scenario(i)
        seq=j.frames
        q=np.radians([x.q for x in seq])
        fine=read_arrays(name,'fine')
        assert np.array_equal(q,fine['angles'])
        assert np.isfinite(fine['new']).all()
        assert [x.tick for x in seq]==list(range(len(seq)))
        assert all(x.held=='none'or x.held==x.tool for x in seq)
        events=list(dict.fromkeys(r.action for r in seq))
        state=[('none','T1','T2').index(r.tool)+2*int(r.held!='none')for r in seq]
        sample=dict(q=q,wrist_mm=np.array([r.p for r in seq]),yaw_deg=np.array([r.yaw for r in seq]),
                    jaw_mm=np.asarray([r.jaw for r in seq]),state=np.array(state,np.uint8),
                    action=np.array([events.index(r.action)for r in seq],np.uint8),
                    signals=np.asarray([r.outputs for r in seq],np.uint8),
                    cable=fine['new'][:,:12].astype('f'))
        assert np.max(abs(sample['cable']-fine['new'][:,:12]))<2e-7
        f=DIR/(name+'.npz')
        np.savez_compressed(f,**sample)
        d['paths'][name]={'frames':len(seq),'actions':events,'sha256':sha(f),
                         'pick':{k:list(v)for k,v in j.pick.items()},
                         'drop':{k:list(v)for k,v in j.drop.items()}}
        print(name,len(seq),f.stat().st_size,flush=True)
    ref=[BASE/(k+'.csv')for k in ('Mass','Torque','Shoulder','Rated','Grip300','QC300')]
    ref+=[s.ROOT/k for k in ('a350/spec.py','a350/job.py','a350/kinematics.py','a350/reach.py',
            'engineering/q26.py','engineering/q26_load.py','engineering/assist_load.py','engineering/drive_virtual.py',
            'mechanical/Assist/Mass.csv','simulation/data/cycle.csv')]
    d['inputs']={p.relative_to(s.ROOT).as_posix():sha(p)for p in ref}
    (DIR/'Bodies.json').write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')

if __name__=='__main__':generate()
