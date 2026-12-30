"""Independent continuity and mounting constraints, measured from upper left."""
import math
from collections import Counter
PINOUT={
    'J1':('ID1','ID1','NC','NC','TS24','CLOSE','OPEN','TS0'),
    'J2':('TS0','CLOSE','TS24'),
    'J3':('TS0','OPEN','TS24','NC')}
COORDS={'J1':(24.,8.2,-2.),'J2':(9.2,21.8,2.),'J3':(19.8,21.8,2.)}
BOSS={'J1':((8.5,6.1),(25.5,6.1)),'J2':((7.7,23.9),(14.7,23.9)),'J3':((18.3,23.9),(27.3,23.9))}
def verify(parts,pads,choices,tracks,vias,mounts):
    from board import BOSSES
    assert len(tracks)==7 and not vias
    assert len(pads)==15 and set(parts)==set(PINOUT) and len(BOSSES)==6
    assert set(mounts)=={(3.,4.),(31.,4.),(3.,26.),(31.,26.)}
    expected={}
    for ref,seq in PINOUT.items():
        assert choices[ref]=='PA'+str(len(seq))
        assert parts[ref]['pins']=={str(i):v for i,v in enumerate(seq,1)}
        x,y,d=COORDS[ref]
        for j,n in enumerate(seq):
            key=ref+'.'+str(j+1)
            assert pads[key]==(round(x+d*j,5),y,1.4,1.4,.75,n)
            if n!='NC':expected.setdefault(n,[]).append(key)
        assert {p[1:]for p in BOSSES if p[0]==ref}==set(BOSS[ref])
    assert {a for a,_,_,_ in tracks}==set(expected)
    result=[]
    for name,ns in expected.items():
        ls=[0.,0.];steps=0
        for net,layer,width,ps in tracks:
            if net!=name:continue
            assert width>=.40 and layer in (1,2)
            for a,b in zip(ps,ps[1:]):
                dx,dy=(abs(round(u-v,6))for u,v in zip(a,b))
                assert max(dx,dy)>0 and (not dx or not dy or dx==dy)
                ls[layer-1]+=math.dist(a,b)
                steps+=1
        result.append([name,len(ns),' '.join(ns),steps,*[round(v,4)for v in ls]])
    assert sum(r[3]for r in result)==20
    return result
