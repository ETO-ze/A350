"""Q1-B and R350. Gauge offsets by physical cable, split at each CAN tap.

Every min / max is per section. Summed excursions are conservative for the
sampled shapes, since their extrema do not necessarily occur together.
"""
from collections import defaultdict
import math
import numpy as np
from a350 import reach,flex
from .flex_slip import D,read,save,tests,track,CLOCK,AXES,one
from .flex_pack import profile

def route_cases(tag):
    # Unmodified spans are already covered. Use a one-degree grid plus the
    # actual 100 ms poses of the outer path and every stage endpoint.
    k=2 if tag=='P3'else 1
    x=reach.Reach()
    ticks=sorted({t['end']for t in x.stages}|set(range(0,len(x.frames),10)))
    step=(-106,-48)if tag=='P3'else(43,88)
    a,b=step
    points={float(t)for t in range(a,b+1)}|{x.frames[t].q[k]for t in ticks}
    return [(v,0.)for v in sorted(points)]
def key(tag,k):
    if k=='C01':return 'C01-B'if tag=='P1' else 'C01-C'
    if k=='C02':return 'C02-A'
    return k
def compute():
    clocks=read(D/'Reclock.csv')[1:]
    phase=math.radians(float(clocks[0][1]))
    taps={'P2':('C01',98.7),'P3':('C02',349.)}
    arcs=defaultdict(list)
    for t,k,lo,hi,*_ in read(D/'Slip.csv')[1:]:
        if k!=taps.get(t,('',0.))[0]:arcs[t,key(t,k)].extend((float(lo),float(hi)))
    angular=[]
    for tag in taps:
        ix=int(tag[1])-1
        keys=list(profile(ix));i=keys.index(taps[tag][0])
        nk=keys[:i]+keys[i+1:]+(['C01-B','C01-C']if tag=='P2'else['C02-A','C02-B'])
        for setup,g in [('inner',list(tests(tag))),('R350',route_cases(tag))]:
            route=flex.paths if setup=='inner'else reach.paths
            data=[];delta=[]
            def row(q,r,n):
                t=one(tag,q,r,phase,n,route=route)[1]
                v=one(tag,q,r,phase,n,tap=taps[tag],route=route)
                assert abs(sum(v)-t[i])<1.e-6
                return np.r_[t[:i],t[i+1:],v]
            for q,r in g:
                data.append(row(q,r,24))
                delta.append(track(tag,q,r,24,route=route)[-1])
            vals=np.array(data)
            check=sorted(set([*vals.argmax(0),*vals.argmin(0),0,len(g)-1]))
            err=max(float(np.max(abs(row(*g[j],48)-vals[j])))for j in check)
            assert err<.10
            for k,p in zip(nk,vals.T,strict=True):
                arcs[tag,key(tag,k)].extend((float(p.min()),float(p.max())))
            residual=max(abs(v)for v in delta)*1000/CLOCK[tag][0]
            angular.append([tag,setup,len(g),round(min(delta),4),round(max(delta),4),round(residual,3),round(err,5)])
            print(angular[-1],flush=True)
    save('Range','区段 工况 数量 残差下界_deg 残差上界_deg 等分估值_deg_m 加密误差_mm',angular)
    rows=[]
    for (tag,k),v in sorted(arcs.items()):
        rows.append([tag,k,round(min(v),4),round(max(v),4),round(max(v)-min(v),4)])
    save('Allowance','区段 下料键 最小_mm 最大_mm 所需滑移_mm',rows)
    keys={r[1]for r in rows}
    lines=[]
    for k in sorted(keys):
        records=[r for r in rows if r[1]==k]
        travel=sum(r[4]for r in records)
        # A separate mark allowance is used on either side of the span.
        extra=sum(max(0.,r[3])for r in records)
        lines.append([k,' '.join(r[0]for r in records),round(extra,3),round(travel,3),
                      max(5,5*math.ceil((travel+3.)/5.))])
    save('Travel','下料键 所经区段 正偏置合计_mm 最坏累加行程_mm 试装退让目标_mm',lines)
    print('max',max(lines,key=lambda r:r[3]),max(lines,key=lambda r:r[2]))
if __name__=='__main__':compute()
