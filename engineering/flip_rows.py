"""Shared positions for the rear inspection card and the offline pad locator."""
from collections import defaultdict
from .flip_cam import data, LABELS

ROSTER = {
    'S2': ['J14 J16 J18 J27 J28','J6 J26 J25','J1 C1 J20 J21 J22 J23 J24',
           'J63 J61 J53 J51 J43 J41 J33 J31'],
    'FIO':['J8 J7 J6 J5 J4 J3 J2 J1','U8 U7 U6 U5 U4 U3 U2 U1','J9 J11 J10',
           'C3 U13 U12 U11 U10','Q4 Q3 Q2 Q1','J16 J15 J14 J13 J12']}
ZONES={'S2':'西 北 东 南'.split(),'FIO':'北 输入 逻辑 输出 功率 南'.split()}
MAP = {'S2':6,'FIO':7}
QC = {'S2':10,'FIO':12}


def groups(key):
    d=data(key)
    collect=defaultdict(list)
    for p in d.pads.values():
        if p.drill:
            collect[p.ref].append(p)
    order=[ref for batch in ROSTER[key] for ref in batch.split()]
    assert set(order)==set(collect) and len(order)==len(collect)
    jobs=[]
    for name,batch in zip(ZONES[key],ROSTER[key]):
        for ref in batch.split():
            ps=sorted(collect[ref],key=lambda p:int(p.pin))
            assert [int(p.pin)for p in ps]==list(range(13,17) if ps[0].slot else range(1,len(ps)+1))
            jobs.append((name,ref,ps))
    return jobs


def lists(key):
    import itertools
    jobs=groups(key)
    counts=[0]
    for _,_,ps in jobs:
        counts.append(len(ps)+counts[-1])
    assert counts[-1]==len(data(key).holes)
    def score(cuts):
        s=[counts[end]-counts[start] for start,end in zip(cuts,cuts[1:])]
        return max(s),sum((v-counts[-1]/4)**2 for v in s)
    choices=[(0,*c,len(jobs)) for c in itertools.combinations(range(1,len(jobs)),3)]
    pick=min(choices,key=score)
    assert score(pick)[0]<=30
    return [[p for _,_,ps in jobs[start:end]for p in ps]for start,end in zip(pick,pick[1:])]


def schedule():
    table=[]
    for key in LABELS:
        for j,batch in enumerate(lists(key)):
            for k,p in enumerate(batch,1):
                table.append([key,p.id,MAP[key],QC[key]+j//2,('左','右')[j%2],k])
    assert len(table)==len({(r[0],r[1])for r in table})==187
    return table
