"""Q1 motion on the replay trajectory and four controller jobs.

Rerun rigid motion independently for the two different nest sets. Dress is
tested against the union of the two obstacle sets in each frame. It is not
necessary to test the two nests against one another. Nominal module centre
and a provisional MC-5 offset are used. Lateral probes are separate.
"""
from .wrist import nominal,s,w
from .balance_motion import bounds
from .b99_motion import union,floor
from .station import build_station
from .production_paths import TESTS,sweep,check,geometry
from a350.job import Job,DT
from a350.vision import write
import sys,time,json,hashlib

OUT=s.ROOT/'mechanical'/'Interface'
TMP=s.ROOT/'build'/'q1-sweep'
SEQ=[*TESTS,None]

def combine():
    # No counterweight on B99. Seven alternatives are bounded by the row
    # guards added to the small tray. Use the large washer for B99.
    p=nominal(build_station());inside=bounds(p)
    b=nominal(union())
    parts=geometry(b)
    for g,items in geometry(p).items():
        if g in ('loadT1','0'):
            parts[g].extend([('P1-'+k,v,f) for k,v,f in items if g=='loadT1'or k.startswith('Nest-T1-')or k in ('Mark31','Mark21')])
    return p,b,parts,inside

def stamp():
    files=['a350/wrist.py','a350/dress.py','a350/job.py','a350/recipe.py','a350/kinematics.py','a350/spec.py',
      *('engineering/'+k+'.py' for k in ('wrist_motion','wrist','qc11','utility','tooling','dress_test','station',
         'sweep','production_paths','b99_motion','pcb_carrier','balance_motion','guide','geometry','arm'))]
    return hashlib.sha256(b''.join((s.ROOT/f).read_bytes() for f in files)).hexdigest()

def run(which):
    source=stamp()
    TMP.mkdir(parents=True,exist_ok=True)
    p,b,geometry_all,c=combine()
    for i in which:
        case=SEQ[i]
        j=case.job(controller_scale=2) if case else Job()
        print('start',i,len(j.frames),flush=True)
        clock=time.perf_counter()
        result=dict(tag=source,program=case.index if case else 'film',correction=case.values if case else None,
                 samples=len(j.frames),step_s=DT,seat=floor(j),extra=c)
        for k,A in [('W11',p),('WB1',b)]:
            r=sweep(A,j)
            print(k,'rigid',i,round(time.perf_counter()-clock,1),r,flush=True)
            if r['other_contacts']:raise ValueError((i,k,'motion',r))
            result[k]=r
        # The 10 ms body test is unchanged. Check branch pairs at 100 ms
        # intervals on the nominal route; assembly tolerances are separate.
        d=check(1,parts=geometry_all,job=j,route_fn=w.paths,mates={'SL7':'QS-LS7','SL8':'QS-LS8'})
        if d:raise ValueError((i,'dress',d))
        result.update(dress=d,branch_interval_s=DT*10)
        if source!=stamp():raise ValueError('source changed during motion run')
        write(TMP/f'case-{i}.json',result)
        print('done',i,round(time.perf_counter()-clock,1),flush=True)
        del j

def join_results():
    source=stamp()
    items=[json.loads((TMP/f'case-{i}.json').read_text(encoding='utf8')) for i in range(len(SEQ))]
    assert all(a['tag']==source and not a['dress'] and not any(a[k]['other_contacts']for k in ('W11','WB1'))for a in items)
    n=sum(a['samples'] for a in items)
    assert n==71481
    OUT.mkdir(exist_ok=True,parents=True)
    write(OUT/'Motion.json',dict(samples=n,
      limits='Nominal Q1 at side=0 mm, master port 5 offset 10.5 mm. W11 with P11 plus 2 guard rows, WB1 with S2 + FIO envelopes. No sag, tolerance, forces, clamp retention, pneumatic operating states or between-sample proof.',
      runs=items))
if __name__=='__main__':
    if sys.argv[1:]==['join']:join_results()
    elif sys.argv[1:]:run(list(map(int,sys.argv[1:])))
    else:run(range(len(SEQ)));join_results()
