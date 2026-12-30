"""Extra axial checks for fit-loom. No CAD kernel and no device access.

Consume issued station-distance bounds. All lengths are in mm. A CAN
pair is one line. Where a pair changes at a Y, charge the largest error
of every applicable cut on that span. Do not screen a splice as a cable.
"""
from collections import defaultdict
import itertools,math
from . import fan
def require(ok,message):
    if not ok:raise ValueError('主束数据不符 '+message)
def physical(ods):
    d={k:v for k,v in ods.items()if k!='C02'}
    for k,diam,*_ in fan.table('CombCheck'):
        if k in ('C01','C02'):continue
        d.setdefault(k,float(diam))
        require(d[k]==float(diam),k)
    d.update({k:2.6 for k in ('C01-A','C01-B','C01-C','C02-A','C02-B')})
    require(len(d)==27,'需 27 条独立尺寸')
    return dict(sorted(d.items()))

def pairs(keys):return {frozenset(x)for x in itertools.combinations(keys,2)}
def bound(v):
    x=float(v)
    require(math.isfinite(x)and x>0.,'名义下界')
    # Also debit the rounding of the old five-decimal comb table.
    return x-.00001

def extend(excess,cover,base,add,*,q26=False):
    full=base is not None
    if q26:require(full,'Q26 需要全束数据')
    d={k:{}for k in ('P1','P2','P3','P3x','P4','P5','P6')}
    for name,k,u,v,diam,*_ in fan.table('Sections'):
        if name in d:
            require(k not in d[name],name+' 重复 '+k)
            d[name][k]=tuple(map(float,(u,v,diam)))
    require([len(x)for x in d.values()]==[20,20,18,13,8,8,8],'截面数')
    require(d['P1']==d['P2'] and d['P3x'].keys()<=d['P3'].keys()<=d['P2'].keys(),'前后三段')
    span={k:set(d[k])for k in ('P1','P2','P3','P4','P5')}
    span.update({'P1-P2':span['P2'],'P2-P3':span['P3'],'P3-P4':set(d['P3x']),'P4-P5':span['P5']})
    def eff(k,where):
        if not full:return excess[k],k
        if k=='C01':
            refs={'U0-P0':'A','P0':'A' if q26 else 'AB','P0-P1':'B','P1':'B','P1-P2':'B',
                  'P2':'BC','P2-P3':'C','P3':'C'}[where]
        elif k=='C02':
            refs='AB'if where=='P3'else 'B'if where in ('P3x','P3-P4')else 'A'
        else:return excess[k],k
        return max((excess[k+'-'+i],k+'-'+i)for i in refs)
    def gap(t,a,b,v):
        x,l=eff(a,t);y,r=eff(b,t)
        return bound(v)-x-y,[l,r]
    if full:
        # Only P0 uses the stationary wrap. The same physical core later
        # passes through a thinner envelope with moving restraints.
        comb={};wall=[]
        for k,dia,end,flat,growth,length,delta,R,edge,*_ in fan.table('CombCheck'):
            require(k not in comb,'P0 '+k)
            comb[k]=float(dia)
            err,name=eff(k,'P0')
            wall.append((bound(edge)-err-base,[name]))
        require(comb.keys()==span['P1']|{'AX-01','AX-02'},'P0 名单')
        if q26:
            from . import pzero26
            low,new_pairs,outlet=pzero26.low(comb)
            wall=[]
            for k in comb:
                err,name=eff(k,'P0')
                wall.append((bound(low[name]['edge_mm'])-err-base,[name]))
        add('P0-wall',wall)
        for name,r in [('P1',11.),('P2',10.2),('P3',9.6)]:
            wall=[]
            for k,(x,y,diam) in d[name].items():
                require(diam==comb[k] and math.isfinite(x+y),k)
                err,label=eff(k,name)
                wall.append((r-math.hypot(x,y)-diam/2-err-cover,[label]))
            add(name+'-wall',wall)
        span.update({'P0':set(comb),'U0-P0':set(comb),'P0-P1':span['P1']})
    want={k:pairs(s)for k,s in span.items()}
    extra=d['P3x'].keys()-d['P4'].keys()
    want['P3-P4']-=pairs(extra)
    cases=defaultdict(list)
    def ingest(t,a,b,v):
        key=frozenset((a,b))
        require(t in want and key in want[t],f'{t} {a} {b}')
        want[t].remove(key)
        if not full and (t not in ('P3','P3-P4','P4','P4-P5','P5') or not key<=d['P3x'].keys()):return
        cases[t].append(gap(t,a,b,v))
    for t,a,b,v,*_ in fan.table('SpanPairs'):ingest(t,a,b,v)
    if full:
        for t,a,b,v,*_ in fan.table('SpanDesk'):
            if q26 and t=='P0-P1' and 'C01'in(a,b):
                v=outlet[b if a=='C01'else a]
            ingest(t,a,b,v)
        if q26:
            for row in new_pairs:
                ingest('P0',row['wire_a'],row['wire_b'],row['lower_mm'])
        else:
            for a,b,v,*_ in fan.table('CombPairs'):ingest('P0',a,b,v)
    require(not any(want.values()),'线间距漏项')
    for t,values in cases.items():add(t+'-space',values)
    require(sum(map(len,cases.values()))==(1680 if full else 230),'空间检查数量')
