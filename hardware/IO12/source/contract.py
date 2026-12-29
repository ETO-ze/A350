"""Functional pin contract. Independent of the coordinate generator and of CAD propagation."""
from collections import Counter,defaultdict
import math

def verify(parts,pads,choices,tracks,vias,mounts):
    pinmap={};inventory={}
    def check(ref,value,*pins):
        assert ref not in inventory
        assert choices[ref]==value,(ref,choices[ref],value)
        inventory[ref]=value
        assert list(parts[ref]['pins'].values())==list(pins),(ref,parts[ref]['pins'],pins)
        for n,p in enumerate(pins):pinmap[f'{ref}.{n+1}']=p
    def parallel(k,m,a,b):
        for i in range(k,k+m):check('R'+str(i),'3k3',a,b)
    for j in range(1,9):
        k=4*j-3
        check(f'J{j}','PNP',f'P{j}',f'I{j}',f'Z{j}')
        check(f'R{k}','18k',f'P{j}',f'IND{j}')
        check(f'D{j}','Amber',f'IND{j}',f'Z{j}')
        check(f'D{8+j}','4148WS',f'IND{j}',f'Z{j}')
        parallel(k+1,3,f'P{j}',f'KEY{j}')
        check(f'S{j}','KSA',f'KEY{j}','NC',f'I{j}','NC')
    check('J9','Split','DI1','DI2','T0','DI3','DI4','T0')
    check('J10','Pilot','T24','LOW1','LOW2')
    check('J11','Pilot','T24','LOW3','LOW4')
    for i in range(1,5):
        k=7*i+26
        parallel(k,3,f'LOW{i}',f'K{i}')
        check(f'S{i+8}','KSA','T0','NC',f'K{i}','NC')
        parallel(k+3,2,'T24',f'C{i}')
        check(f'U{i}','EL817C',f'OA{i}',f'RET{i}',f'DI{i}',f'C{i}')
        check(f'J{i+11}','Load',f'F{i}',f'RET{i}')
        check(f'R{k+5}','3k3',f'F{i}',f'LA{i}')
        check(f'R{k+6}','3k3',f'F{i}',f'RET{i}')
        check(f'D{i+16}','Green',f'LA{i}',f'OA{i}')
        check(f'D{i+20}','4148WS',f'LA{i}',f'RET{i}')
    check('J16','DC','RAW','T0')
    check('D25','SS36','T24','RAW')
    check('C1','100n','T24','T0')
    check('R61','18k','T24','READY')
    check('D26','Amber','READY','T0')
    check('D27','4148WS','READY','T0')
    assert pinmap=={p:d[-1]for p,d in pads.items()}
    assert set(parts)==set(inventory)==set(choices)
    assert len(inventory)==121 and len(pinmap)==288
    assert Counter(n for n in pinmap.values())['NC']==24
    assert sum(1 for *_,d,n in pads.values()if d)==110
    for j in range(1,13):
        x,y=pads[f'S{j}.1'][:2]
        for i,(dx,dy)in enumerate(((0,0),(5.08,0),(5.08,7.62),(0,7.62)),1):
            u,v,w,h,d,n=pads[f'S{j}.{i}']
            assert abs(x+dx-u)<1e-6 and abs(y+dy-v)<1e-6
            assert (w,h,d)==(1.8,1.8,.95)
    assert sorted(mounts)==[(3.6,3.6),(3.6,95.4),(95.4,3.6),(95.4,95.4)]
    assert len(tracks)==102 and not vias
    assert all(p['polarity']=={'1':'+','2':'-'}for r,p in parts.items() if choices[r] in ('Amber','Green'))
    assert all(p['polarity']=={'1':'-','2':'+'}for r,p in parts.items() if choices[r] in ('4148WS','SS36'))
    nets=defaultdict(list)
    for k,n in pinmap.items():
        if n!='NC':nets[n].append(k)
    assert len(nets)==76
    lengths=defaultdict(float)
    paths=defaultdict(int)
    seen=set()
    for n,l,w,p in tracks:
        assert n in nets and w>=.32 and l in (1,2)
        for a,b in zip(p,p[1:]):
            u,v=abs(a[0]-b[0]),abs(a[1]-b[1])
            assert max(u,v)>0 and (min(u,v)<1e-6 or abs(u-v)<1e-6)
            identity=l,*sorted((a,b))
            assert identity not in seen
            seen.add(identity)
            lengths[n,l]+=math.dist(a,b)
            paths[n]+=1
    assert len(seen)==331
    return [[n,len(nets[n]),' '.join(sorted(nets[n])),paths[n],round(lengths[n,1],5),round(lengths[n,2],5)]
            for n in sorted(nets)]
