"""Stable shelf index, board views and physical face convention for the 99 mm cards."""
from collections import defaultdict,Counter
import math
from functools import lru_cache
import json
import re
from .flip_cam import H,F,data,project,read,LABELS,sha
from .export import writecsv
OUT=F/'Access'
GUIDE=F/'A350-Flip99-Populate.pdf'
PANELS=F/'A350-Flip99-Scale.pdf'
FIRST=2


def natural(k):
    a=re.fullmatch(r'([A-Z]+)(\d+)',k)
    assert a,k
    return a.group(1),int(a.group(2))


def uv(b):
    return project((b.x,b.y),b.side)


def span(d,items):
    ends=[]
    for b in items:
        x,y=uv(b)
        ends.extend([(x-b.w/2,y-b.h/2),(x+b.w/2,y+b.h/2)])
        for p in pads(d.key,b.ref):
            x,y=project(p.site,b.side)
            g=p.window(b.side)
            w=(g.bounds[2]-g.bounds[0])/2
            h=(g.bounds[3]-g.bounds[1])/2
            ends.extend([(x-w,y-h),(x+w,y+h)])
    u,v=zip(*ends)
    return min(u),min(v),max(u),max(v)


@lru_cache(None)
def pads(label,ref):
    return sorted([p for p in data(label).pads.values() if p.ref==ref],key=lambda p:int(p.pin))


def divide(d,items,n):
    if n==1:
        return [sorted(items,key=lambda b:(-round(uv(b)[1],1),round(uv(b)[0],1),natural(b.ref)))]
    # Use the axis that stations the largest group most compactly, then
    # prefer a cut that runs between bodies. Never divide a package.
    a=n//2
    b=n-a
    best=None
    for j in range(2):
        row=sorted(items,key=lambda o:(uv(o)[j]*(1 if j==0 else -1),natural(o.ref)))
        for cut in range(max(1,len(items)-21*b,round(len(items)*a/n)-2),min(len(items),21*a+1,round(len(items)*a/n)+3)):
            parts=(row[:cut],row[cut:])
            score=0.
            for units,goal in zip(parts,(a,b)):
                l,r,t,h=span(d,units)
                w,v=t-l,h-r
                score+=max(w,v)+.22*min(w,v)+abs(len(units)/goal-len(items)/n)*2.7
            if best is None or score<best[0]:
                best=score,parts
    left,right=best[1]
    return divide(d,left,a)+divide(d,right,b)


@lru_cache(None)
def lists():
    out=[]
    for label in LABELS:
        d=data(label)
        bodies=list(d.bodies.values())
        for category,n in [('Top',16 if label=='S2' else 6),('Bottom',2 if label=='S2' else 0),('Through',2)]:
            vals=[b for b in bodies if ('Through' if b.process=='THT' else b.side)==category]
            if not n:
                assert not vals
                continue
            if category=='Bottom':
                series=sorted([b for b in vals if b.value=='4.7k'],key=lambda b:uv(b)[0])
                pull=sorted([b for b in vals if b.value=='10k'],key=lambda b:-uv(b)[1])
                assert len(series)==20 and len(pull)==8 and len(vals)==28
                rows=[series,pull]
            else:
                rows=divide(d,vals,n)
            for seq,pieces in enumerate(rows,1):
                assert 8<=len(pieces)<=21, (label,category,len(pieces))
                out.append((FIRST+len(out),label,category,seq,n,pieces))
    assert len(out)==28 and sum(len(q[-1])for q in out)==510
    return out


@lru_cache(None)
def registry():
    ids={}
    for page,label,stage,_,_,pieces in lists():
        for i,b in enumerate(pieces,1):
            assert (label,b.ref) not in ids
            ids[label,b.ref]=(page,stage,i)
    assert len(ids)==510
    return ids


def build():
    groups=lists()
    by_site=registry()
    index=[]
    info=json.loads((OUT/'Checks.json').read_bytes())
    for label in LABELS:
        d=data(label)
        assert info['boards'][label]['source']==d.source
        for ref in sorted(d.pnp,key=natural):
            b=d.bodies[ref]
            p=d.pnp[ref]
            r=d.pads[ref+'.1']
            x,y=project(r.site,b.side)
            num,group,order=by_site[label,ref]
            index.append([label,ref,p['Value'],p['MPN'],p['LCSC'],p['Footprint'],p['Process'],b.side,
                          r.net,round(x,5),round(y,5),p['Assembly_hint'],group,num,order])
    writecsv(OUT/'Index.csv','板 位号 参数 MPN 料号 封装 工艺 装件面 一脚网络 一脚装件面X 一脚装件面Y 原图提示 分组 图页 行号'.split(),index)
    from .flip_rows import schedule
    writecsv(OUT/'Through.csv','板 焊盘 背视图 逐脚图 列 行'.split(),schedule())
    files=['Checks.json','Index.csv','Through.csv']+[f'{k}/{a}.csv' for k in LABELS for a in ['Pads','Components','Approach','Openings']]
    checks={k:sha(OUT/k)for k in files}
    (OUT/'Files.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf8',newline='\n')
    print(sha(OUT/'Files.json'))
    for page,label,group,n,_,pieces in groups:
        x,y,t,u=span(data(label),pieces)
        size=min(204/(t-x+2.),201/(u-y+2.))
        print(page,label,group,n,len(pieces),round(size,1),
              [o.ref for o in pieces if size*min(o.w,o.h)<3 or size*max(o.w,o.h)<5.8][:6])


if __name__=='__main__':
    build()
