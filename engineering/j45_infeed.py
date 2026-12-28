"""Side approach at the fixed unpowered pose, prior to installing the next rest.

A rigid 200 mm slide along X only. AABB pairs that can overlap in volume
are resolved with interval bounds on exact solid distance. The W01E staging
sequence is from Stages.csv. Existing bolts for the current operation are
introduced only after seating. Each move assumes independent external support.
"""
import math
import json
from collections import defaultdict

import numpy as np

from .geometry import move, bbox, offset
from .export import writecsv
from .j45_model import D, POSE, SET, GROUPS, parts, model, job, pieces, steps
from .wrist_parts import distance

SLIDE=200.
EPS=.001
HAND=(1,1,-1,-1,1,1)
PREV=('H1','H3','H4','R5','R6','R7')


def infeed():
    order=steps('F4')
    previous=[]
    for op,prior,hand in zip(GROUPS,PREV,HAND):
        old=parts(prior)
        ids=[k for k,v in parts(op).items()if k not in old and(v!=op or '.'not in k)]
        bolts=[k for k,v in parts(op).items()if v==op and '.'in k]
        tools=[k for k in model().items if k.startswith(('SP','J45'))or k[:2] in previous]
        assert set(parts(op))==set(ids+bolts+list(old))
        assert [k for k in old if k not in parts(op)]==[]
        assert order.index(prior)<order.index(op)
        yield op,ids,list(old)+tools,bolts,hand,prior
        previous.extend(s.id for s in SET if s.stage==op)


def resolve(item,fixture,span,hand,target=1.48):
    """Distance to a fixed solid is 1-Lipschitz under translation.

    The bound per subinterval is the centre distance minus its half-width.
    """
    tests=[]
    def sample(u):
        d=distance(move(item,offset(x=hand*u)),fixture)
        tests.append((u,d))
        return d
    def cover(s,t):
        u=(s+t)*.5
        d=sample(u)
        b=d-(t-s)*.5-EPS
        if b>=target:
            return b
        if d<=target+EPS or t-s<.002:
            raise ValueError((s,t,d,'insufficient sweep margin'))
        return min(cover(s,u),cover(u,t))
    sample(0.)
    sample(span)
    low=cover(0.,span)
    a,d=min(tests,key=lambda x:x[1])
    return len(tests),a,d,math.floor(low*1000)/1000


def run():
    arm=pieces(job())
    rest=pieces(model().items.values())
    g={k:v for k,v,_ in arm+rest}
    B={k:bbox(v) for k,v in g.items()}
    table=[]
    seq=[]
    for op,ids,fixed,bolts,hand,prior in infeed():
        hits=0
        checks=0
        for i in ids:
            t=B[i].copy()
            t[int(hand>0),0]+=hand*SLIDE
            for j in fixed:
                # Optimal B-rep boxes include the limits of the rigid slide.
                # A shared boundary is allowed at designed mating faces.
                if np.max(np.maximum(B[j][0]-t[1],t[0]-B[j][1]))>=-1e-6:
                    continue
                n,a,d,m=resolve(g[i],g[j],SLIDE,hand,
                                4.4 if (i,j)==('A54','M5') else 1.48)
                hits+=1
                checks+=n
                table.append([op,i,j,hand,n,round(a,5),round(d,6),m])
        seq.append(dict(stage=op,previous=prior,start_x=hand*SLIDE,moving=ids,
                        insert_last=bolts,fixed_count=len(fixed),pairs=len(ids)*len(fixed),
                        boxes_requiring_distance=hits,exact_samples=checks))
        print(op,len(ids),len(fixed),hits,checks,flush=True)
    assert sum(a['boxes_requiring_distance'] for a in seq)==len(table)
    writecsv(D/'Infeed.csv',['stage','moving','fixed','approach_side','samples','closest_sample_at_abs_X_offset_mm',
                             'closest_sample_mm','interval_lower_mm'],table)
    data=dict(pose=POSE,travel_mm=SLIDE,box_overlap_tolerance_mm=1e-6,
              distance_margin_mm=EPS,stages=seq)
    (D/'Infeed.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    run()
