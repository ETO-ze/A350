"""Offline R350 test stand. W01E is a selectable retrofit of W01."""
import numpy as np
import hashlib,json
from a350.reach import Reach,PICK,paths,LOW,s
from a350.kinematics import offset
from a350.vision import write
from a350 import loom
from .geometry import pairs
from .wrist import nominal
from .flex_motion import digest
from .balance_motion import bounds
from .b99_motion import union
from .station import build_station
from .sweep import sweep
from .dress_test import check,geometry

D=s.ROOT/'mechanical'/'Reach'
HOLES=pairs(49.,37.,*PICK[:2])
def signature():
    files=['a350/reach.py','engineering/reach_motion.py']
    return hashlib.sha256(digest().encode()+b''.join((s.ROOT/f).read_bytes()for f in files)).hexdigest()
def refit(a):
    plate=a.parts.pop('W01')
    plate.code='W01E'
    plate.desc='工位基准台面，附 R350 试验位'
    plate.drill(HOLES,tap=4,note='R350 试验位，复用左入料座')
    a.parts[plate.code]=plate
    T=offset(*np.subtract(PICK,s.PICK['T1']))
    names=[]
    for k,v in a.items.items():
        if k.startswith('Nest-T1-1') or k in ('Mark31','Mark33'):
            v.T=T@v.T
            names.append(k)
    assert len(names)==6
    return names
def combined():
    a=nominal(build_station());bounds(a);refit(a)
    b=nominal(union());refit(b)
    parts=geometry(b)
    for g,items in geometry(a).items():
        if g in ('loadT1','0'):
            parts[g].extend([('P1-'+k,v,f) for k,v,f in items if g=='loadT1'or k.startswith('Nest-T1-')or k in ('Mark31','Mark21')])
    return a,b,parts
def main():
    start=signature()
    D.mkdir(exist_ok=True,parents=True)
    a,b,p=combined()
    j=Reach()
    q=np.array([t.q for t in j.frames])
    x=np.array([t.p for t in j.frames])
    assert len(x)==7221 and q[:,1].min()>43 and q[:,2].max()<-48.3 and not q[:,3].any()
    r=np.linalg.norm(x[:,:2],axis=1)
    assert r.max()==350. and np.max(x[r>349.999999,2])<LOW+.001
    h=loom.bounds(*q[:,2:4].T,74.,9)-474.
    assert h.min()>1.8
    report=dict(samples=len(q),signature=start,domain_deg=[q.min(0).tolist(),q.max(0).tolist()],
      max_deg_s=j.vmax.tolist(),max_deg_s2=j.amax.tolist(),P3_n9_margin_mm=float(h.min()),
      pick=j.pick['T1'],drop=j.drop['T1'],max_radius=float(r.max()),height_before_retract=LOW,
      scope='Offline W01E proof, not a live recipe. Two T1 fixtures separately, Q1 wrist, extended shoulder loop. Rigid and loom vs parts at 10 ms, branch pairs at 100 ms. Nominal discrete geometry. No sag, tolerances, sample interpolation, safety claim or load certification.')
    for k,e in [('W11',a),('WB1',b)]:
        c=sweep(e,j,first_only=True)
        print(k,c,flush=True)
        assert c['sample_count']==len(x) and not c['other_contacts']
        report[k]=c
    report['dress']=check(1,parts=p,job=j,route_fn=paths,mates={'SL7':'QS-LS7','SL8':'QS-LS8'})
    assert not report['dress']
    assert start==signature()
    j.write(D/'Offline')
    write(D/'Motion.json',report)
if __name__=='__main__':main()
