"""Changed-workpiece sweep for both board builds using identical robot trajectories.

Duplicate only the component envelopes inside loadT1: the swept set contains
the two alternatives. No board-to-board test is made; fit each carrier separately.
"""
from .pcb_carrier import change,build_station,D,carrier,s,cyl
from .production_paths import TESTS
from .sweep import sweep
from .dress_test import geometry,check
from a350.job import Job
import numpy as np
import json,time,sys

def union():
    A=change(build_station(),'S2')
    # Retain a conservative 7 mm swept washer even though the released
    # fastener stack uses the 6 mm OD ISO 7092 part. Same bore and thickness.
    pn=A.parts['PN3'];pn.raw=cyl(3.5,0,.5);pn._solid=pn._data=None
    other=carrier('FIO')
    # Bare outline, holes, tray and marker blanks in machine coordinates agree.
    # Both alternatives travel in exactly the same rigid frame.
    for k,i in other.items.items():
        if k.startswith('Test-')and k!='Test-PCB':
            A.items['FIO-'+k]=i
            # Distinguish C1 etc in the per-part mesh cache.
            i.part.code='FIO-'+i.part.code
    assert len(A.items)==986
    return A
def floor(j):
    best=5.;dz=1.e3;seat=0
    for snap in j.frames:
        F=snap.group_frames(j.pick,j.drop,j.angles)['loadT1']
        assert abs(F[2,2]-1)<1.e-7
        base=F[2,3]-27.
        if base>16.01:continue
        dz=min(dz,base-13.)
        # A 111 x 108 rectangle includes the radiused corners. A straight
        # part of the pocket wall ends at half-width minus the 3 mm corner.
        q=F[:2,3]
        c=min((np.array(v[:2])for v in (s.PICK['T1'],s.DROP['T1'])),key=lambda w:np.linalg.norm(w-q))
        # The nominal carrier R6 leaves a circular margin to the R3 pocket.
        # Compare the rotated rectangle inset by 6 to the pocket inset by 3.
        inner=np.abs(q-c)+np.abs(F[:2,:2])@np.array([49.5,48.])
        gap=np.array([54.,52.5])-inner-3.
        best=min(best,*gap)
        seat+=1
    assert dz>=-1.e-6 and best>.35 and seat
    return dict(in_or_at_pocket=seat,min_side_margin_mm=round(float(best),5),min_z_mm=round(abs(float(dz)),5))
def main():
    dst=s.ROOT/'build'/'b99-r1-motion'
    dst.mkdir(parents=True,exist_ok=True)
    D.mkdir(parents=True,exist_ok=True)
    A=union();parts=geometry(A)
    out=[]
    for i,case in enumerate([*TESTS,None]):
        path=dst/f'case-{i}.json'
        if '--resume'in sys.argv and path.is_file():
            out.append(json.loads(path.read_text(encoding='utf8')))
            continue
        j=case.job(controller_scale=2)if case else Job()
        print('start',i,len(j.frames),flush=True)
        v=floor(j);print('clearance',v,flush=True)
        t=time.perf_counter()
        r=sweep(A,j)
        print('rigid',i,round(time.perf_counter()-t,1),r,flush=True)
        assert not r['other_contacts']
        d=check(1,parts=parts,job=j)
        assert not d
        r.update(dress=d,seat=v,program=case.index if case else 'film',correction=case.values if case else None)
        path.write_text(json.dumps(r,indent=2)+'\n',encoding='utf8')
        out.append(r)
    assert sum(k['sample_count']for k in out)==60584+10897
    (D/'Motion.json').write_text(json.dumps(dict(
        note='R1 shoulder finish. Mechanical union of S2 and FIO components. OD 7 conservative washer envelope for PN3. P01 = PB1 frame, P02 = PB3 handle. 10 ms discrete checks, not a continuous bound or a hardware result.',
        bodies=len(A.items),runs=out),indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
