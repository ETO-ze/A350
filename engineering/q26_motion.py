"""C6, T13 at 0.35 mm, same six discrete jobs, with Q26 on both tools.

The rigid screen includes the formed ET and the two tails. Cable contact
with the wrist bundle and the S48 option are separate questions.
"""
from pathlib import Path
from hashlib import sha256
import sys,time,json
import numpy as np
import fcl
from .q26 import KITS,DEST,BUILD,complete,mounted,bbox,move
from .q26_tail import FORMER,LEADS
from .c6_rise import fitted
from .c6_motion import scenario,refit,version
from .drive_virtual import NAMES
from .sweep import sweep
from .dress_test import bvh
from .wrist_parts import distance,common
from .export import triangles,writecsv

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8',newline='\n')

def tag():
    files=[Path(__file__).with_name(n+'.py')for n in ['q26','q26_motion','q26_tail','q26_path','sweep']]
    return sha256(version().encode()+b''.join(f.read_bytes()for f in files)).hexdigest()

def assembly():
    return mounted(fitted(),complete()[0])

class Base:
    def __init__(self,a):
        self.a=a
        self.aux=FORMER+LEADS+('Q26F','Q26G','Q26G.01','Q26G.02','YT1','YJ1')
        self.shell=[k for k,i in a.items.items() if i.group=='0'and k.startswith(('B0','K0','J1S','J1C'))]
        assert {'K01','K02','B03','B02-2'}<=set(self.shell)
        def path(n):
            i=a.items[n]
            vs,fs=triangles(i.part.solid,.015,.120)
            return n,vs.astype(float)@i.T[:3,:3].T+i.T[:3,3],fs
        self.pack,self.index=bvh([path(n)for n in self.aux])
        self.base,self.ids=bvh([path(n)for n in self.shell])

    def check(self,job):
        req=fcl.DistanceRequest(enable_nearest_points=True)
        mind=np.inf
        count=tested=0
        last=None
        for snap in job.frames:
            if snap.tool!='T1':continue
            F=snap.group_frames(job.pick,job.drop,job.angles)
            H=F['T1']
            count+=1
            if last is not None and np.max(abs(H-last))<1.e-10:continue
            last=H
            tested+=1
            self.pack.setTransform(fcl.Transform(H[:3,:3],H[:3,3]))
            c=fcl.DistanceResult()
            x=fcl.distance(self.pack,self.base,req,c)
            if x<mind:
                mind=float(x)
                near=(snap.tick,self.index[c.b1],self.ids[c.b2],H.copy(),snap.action)
        if count==0:return None
        tick,p,q,f,act=near
        a,b=[self.a.items[n]for n in (p,q)]
        s=move(a.part.solid,f@a.T)
        t=move(b.part.solid,b.T)
        d=distance(s,t)
        assert abs(d-mind)<.065 and d>3.9,(d,mind,p,q)
        return dict(held_samples=count,successive_tests=tested,time_s=round(tick*.01,2),
                    tick=int(tick),action=act,body=p,obstacle=q,mesh_mm=round(mind,6),
                    cad_at_tick_mm=round(d,6))

def main(indices):
    start=tag()
    a=assembly()
    assert len(a.items)==554,len(a.items)
    c=Base(a)
    for i in sorted(indices):
        t=time.perf_counter()
        if i==5:refit(a)
        j=scenario(i)
        print(NAMES[i],len(j.frames),len(a.items),flush=True)
        x=sweep(a,j,first_only=True)
        assert not x['other_contacts']
        near=c.check(j)
        print('screen',NAMES[i],near,round(time.perf_counter()-t,1),flush=True)
        assert tag()==start
        save(BUILD/f'rigid-{i}.json',dict(tag=start,path=NAMES[i],bodies=len(a.items),**x,
             tail_against_base=near,base_labels=c.shell,tool_labels=c.aux))

def report():
    runs=[json.loads((BUILD/f'rigid-{i}.json').read_bytes())for i in range(6)]
    assert all(r['tag']==tag()for r in runs)
    total=sum(r['sample_count']for r in runs)
    assert total==78702
    near=[r['tail_against_base']['cad_at_tick_mm']for r in runs if r['tail_against_base']]
    save(DEST/'Motion.json',dict(samples=total,runs=runs,minimum_at_nearest_sample_mm=min(near),
        scope='C6, T13 0.35 both sides. T1 rigid ET former. All six trajectories at 10 ms. R350 uses W01E. No portable rest. Nominal meshes, nearest mesh configuration vs labelled base solids rechecked on BRep. Excludes S48, flexible lines outside the carried tools, deflection, between-step contact and real hardware.'))
    print('samples',total,'base',min(near))

if __name__=='__main__':
    if 'report'not in sys.argv:main(list(map(int,sys.argv[1:]))or range(6))
    if not sys.argv[1:] or 'report'in sys.argv:report()
