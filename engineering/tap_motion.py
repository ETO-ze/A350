"""Conservative separation from the fixed Y11 work volume at 10 ms frames.

P1, P0 and M1 share a tail and are handled separately. Only the installation
E position of the lighting/camera pair is used. T1 has the C6 carrier.
"""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from a350 import reach,fan,flex
from a350.dress import apply
from a350.vision import write
from .c6_motion import scenario,version
from .c6_optics import redraw
from .integrated import geometry,ids
from .geometry import move,bbox
from .strand_shell import dist_box,pieces
from .tap_base import P,components,save
from .tap_y11 import leads
from .tap_lead import floor
from a350.spec import ROOT
TEMP=ROOT/'build'/'tap-study'
LOW=np.array([-91.01,-141.01,-.01]);HIGH=np.array([3.15,-41.70,56.01])
def stamp():
    return hashlib.sha256(version().encode()+b''.join(p.read_bytes()for p in
        (Path(__file__),P/'Knots.csv',P/'K17Y.step',P/'K17Z.step',P/'Y11-Installed.step',
         ROOT/'engineering'/'tap_y11.py',ROOT/'engineering'/'tap_base.py'))).hexdigest()
def initial():
    TEMP.mkdir(parents=True,exist_ok=True)
    for k,s,_ in components():
        a,b=bbox(s)
        assert np.all(a>=LOW) and np.all(b<=HIGH),k
    for k,w in leads().items():
        v=pieces(w).reshape(-1,3)
        assert np.all(v.min(0)-w.outer>=LOW) and np.all(v.max(0)+w.outer<=HIGH),k
    A=geometry('C6');out={}
    for k,o in A.items.items():
        if o.group=='0':continue
        a,b=bbox(move(o.part.solid,o.T))
        out.setdefault(o.group,[]).append([ids(k,'C6'),((a+b)*.5).tolist(),((b-a)*.5+.0001).tolist()])
    assert sum(map(len,out.values()))==305
    write(TEMP/'boxes.json',dict(id=stamp(),bounds=out))
def rack(loc):
    tags=[];ctr=[];rad=[]
    for j,rows in loc.items():
        names,p,t=zip(*rows)
        tags.extend(names)
        ctr.append(np.array(p));rad.append(np.array(t))
    return tags,ctr,rad
def sweep(i):
    raw=json.loads((TEMP/'boxes.json').read_bytes())
    token=raw['id']
    assert stamp()==token
    rackmap=raw['bounds']
    names,c,w=rack(rackmap)
    j=scenario(i)
    src=reach.paths if i==5 else flex.paths
    rigid=(1.e6,);wire=(1.e6,)
    fs={};known=set()
    for idx,s in enumerate(j.frames):
        F=s.group_frames(j.pick,j.drop,j.angles)
        ab=[];hw=[]
        for n,group in enumerate(rackmap):
            T=F[group]
            ab.append(c[n]@T[:3,:3].T+T[:3,3])
            hw.append(w[n]@abs(T[:3,:3]).T)
        v=np.concatenate(ab);h=np.concatenate(hw)
        sep=dist_box(LOW,HIGH,v-h,v+h);a=int(sep.argmin())
        val=(float(sep[a]-.0001),names[a],int(s.tick))
        rigid=min(rigid,val)
        if val[0]<=0:raise ValueError((i,'rigid',val))
        # Cache only exactly identical joint and tool configurations.
        key=tuple(s.q)+tuple(F['T1'][:3].ravel())
        if key not in known:
            known.add(key)
            curves=fan.overlay(src(s.q,F,n=10),n=10)
            if not fs:curves=redraw(curves)
            for k,t in curves.items():
                if k in ('P0','M1','P1'):continue
                if t.frame=='0'and k in fs:continue
                q=apply(F[t.frame],t.p)
                m=q.min(axis=0);M=q.max(axis=0)
                r=t.radius/np.cos(np.pi/12)+.001
                if t.frame=='0':fs[k]=[m.tolist(),M.tolist()]
                if np.any(np.maximum(LOW-M,m-HIGH)>wire[0]+r):continue
                g=dist_box(LOW,HIGH,np.minimum(q[:-1],q[1:]),np.maximum(q[:-1],q[1:]))-r
                a=int(g.argmin())
                wire=min(wire,(float(g[a]),k,int(s.tick),a))
                if wire[0]<=0.:raise ValueError((i,'bundle',wire))
            assert len(curves)==30 and len(fs)==4
        if idx%5000==0:print(i,idx,len(j.frames),rigid,wire,flush=True)
    assert stamp()==token
    data=dict(signature=token,case=i,frames=len(j.frames),distinct=len(known),
        rigid_mm=floor(rigid[0]),part=rigid[1],part_tick=rigid[2],
        cord_mm=floor(wire[0]),route=wire[1],route_tick=wire[2],route_chord=wire[3])
    print('pass',i,data,flush=True)
    write(TEMP/f'pose-{i}.json',data)
def join():
    data=[json.loads((TEMP/f'pose-{i}.json').read_bytes())for i in range(6)]
    assert all(r['signature']==stamp()and i==r['case']for i,r in enumerate(data))
    assert sum(r['frames']for r in data)==78702
    cols=list(data[0])[1:]
    save('PoseScreen','轨迹编号 帧数 独立姿态 刚件下界_mm 位号 采样号 线束下界_mm 线段 采样号2 弦号',[[r[c]for c in cols]for r in data])
    write(P/'Motion.json',dict(revision=stamp(),low_mm=LOW.tolist(),high_mm=HIGH.tolist(),frames=78702,
        moving_bodies=305,other_routes=27,rigid_lower_mm=min(v['rigid_mm']for v in data),
        route_lower_mm=min(v['cord_mm']for v in data),dt_s=.01,
        scope='Per frame new fixed Y11 station box vs Q1-C moving parts (C6 carrier) and drawn cable polylines. P0, P1 and M1 checked separately. No interpolation or physical test.'))
    print('pass 78702')
if __name__=='__main__':
    if 'join'in sys.argv:join()
    else:
        if 'initial'in sys.argv:initial()
        for value in sys.argv[1:]:
            if value.isdigit():sweep(int(value))
