"""Check the MP-XT22 fitted to J5 against the F4 tail as J5 rotates.

All distances in the coordinate system of J4. To cover J6 at any phase, bound
J6R by the entire cylinder including the projecting dowels. There is no distal
tool in this test. Geometry derived from the purchased-part reference proxies.
"""
import json
import math

import numpy as np

from a350.flex import DOMAIN
from a350.spec import ROOT, FORE
from a350.kinematics import rx
from .export import writecsv
from .geometry import cyl, move, bbox, offset
from .wrist_parts import common, distance
from .j45_model import D, POSE, job, read, sha

PITCH=.5
NUMERIC=.001
CYCLE=ROOT/'simulation/data/cycle.csv'


def lower(a,b):
    return float(np.linalg.norm(np.maximum(0.,np.maximum(b[0]-a[1],a[0]-b[1]))))


def tail():
    v={i.name:move(i.part.solid,i.T) for i in job() if int(i.group)>=5 or i.name=='M5'}
    p=v.pop('M5')
    j=v.pop('J6R')
    assert [i.name for i in job() if int(i.group)==6]==['J6R']
    r=move(cyl(15.,82.1,91.3),rx(-90.))
    assert common(j,r)>0
    from .geometry import props
    assert abs(common(j,r)-props(j)[0])<1e-4
    v['J6R_Ø30']=r
    return p,v


def run():
    p,v=tail()
    B=bbox(p)
    R=math.hypot(max(abs(B[:,1]-FORE)),max(abs(B[:,2])))+.00001
    delta=2*R*math.sin(math.radians(PITCH)/4)
    def scan(a):
        U=offset(y=FORE)@rx(float(a))
        t={k:move(w,U) for k,w in v.items()}
        cand=sorted((lower(bbox(w),B),k)for k,w in t.items())
        d=1e8
        n=None
        count=0
        for bound,key in cand:
            if bound>d+NUMERIC:
                break
            g=distance(p,t[key])
            count+=1
            if g<d:
                d=g
                n=key
        return dict(angle=float(a),near=n,gap=float(d),n=count)
    fail={}
    for k,w in v.items():
        g=move(w,offset(y=FORE)@rx(-30.))
        if lower(bbox(g),B)<NUMERIC:
            vol=common(p,g)
            if vol>1e-5:
                fail[k]=round(vol,5)
    assert 'A53' in fail
    values=np.arange(DOMAIN[0],DOMAIN[1]+.1*PITCH,PITCH)
    assert values[-1]==DOMAIN[1] and max(np.diff(values))<=PITCH+1e-10
    pts=[scan(x)for x in values]
    cycle=[float(r['J5'])for r in read(CYCLE)]
    assert min(cycle)>=DOMAIN[0] and max(cycle)<=DOMAIN[1]
    peak=min(pts,key=lambda t:t['gap'])
    asm=next(t for t in pts if t['angle']==POSE[4])
    low=math.floor((peak['gap']-delta-NUMERIC)*1000)/1000
    assert low>0
    writecsv(D/'Plug.csv',['J5_deg','near_M5','distance_mm','checked_BRep'],
             [[r['angle'],r['near'],round(r['gap'],6),r['n']]for r in pts])
    data=dict(pair='M5 MP-XT22 × F4 downstream 5/6 only, no tools or harness',
              downstream=list(v),q6='envelope Ø30 on y5=82.1 to 91.3',
              rejected_at_minus30_mm3=fail,assembly=asm,
              file=str(CYCLE.relative_to(ROOT).as_posix()),sha256=sha(CYCLE),
              rows=len(cycle),cycle_range=[min(cycle),max(cycle)],
              grid_deg=PITCH,domain=DOMAIN,count=len(pts),
              radius_upper_mm=R,chord_mm=delta,roundoff_mm=NUMERIC,
              closest_sample=peak,continuous_nominal_lower_mm=low)
    (D/'Plug.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('J5',peak,asm,'lower',low,'rejected',fail,'cycle',len(cycle))


if __name__=='__main__':
    run()
