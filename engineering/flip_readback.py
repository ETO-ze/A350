"""Read back the actual printed vectors, face coordinates and linked through-pin rows."""
import json
import math
from collections import Counter
import fitz
from .paper import U,WT,PB,V,R,B,G,fmt
from .flip_cam import LABELS,HOLES,F,data,read,sha,project
from .flip_scale import SCALE,INK,HINT,PINK,GOLD,MINT,SCENES,SAMPLES
from .flip_book import BOOK,ACCESS,MAP,QC,groups,POST,lists
from .flip_populate import check as check_atlas
from a350.pad import Catalog


def color(values):
    return bytes(round(v*255) for v in values).hex().upper() if values else ''


def center(r):
    return (r.x0+r.x1)/2/U,(r.y0+r.y1)/2/U


def dims(r):
    return r.width/U,r.height/U


def xyrect(r):
    return (*center(r),*dims(r))


def limits(nearest,point,cap):
    err,idx=min((max(abs(a-b) for a,b in zip(q,point,strict=True)),i) for i,q in enumerate(nearest))
    assert err<cap,(err,point,nearest[idx])
    nearest.pop(idx)
    return err


def mask_page(p,items,label,face):
    d=data(label)
    box=lambda pt:(55.5+project(pt,face)[0],162.5-pt[1])
    colors=Counter()
    def vec(c):
        return [xyrect(u['rect']) for u in items if color(u['color'])==c[0] and color(u['fill'])==c[1]]
    masks=vec((HINT,PB))
    bores=vec((INK,WT))
    vias=[v for v in vec(('',HINT)) if v[1]>60]
    land={k:[v for v in vec(('',k)) if 61<v[1]<164] for k in (PINK,MINT,B,GOLD)}
    counts=dict(mask=len(masks),bore=len(bores),via=len(vias),metal=sum(len(v)for v in land.values()))
    assert len(masks)==len(d.masks[face])
    assert len(vias)==len(d.vias)
    assert len(bores)==len(d.holes)+len(d.npth)
    def target(xy,poly):
        a,b,c,e=poly.bounds
        return *box(xy),c-a,e-b
    at={p.site:p for p in [*d.pads.values(),*d.misc] if p.window(face)}
    def locate(pts,r):
        err=math.inf
        # Compare extrema. Flattened curves may shift by less than one micron.
        for i,t in enumerate(pts):
            if abs(t[0]-r[0])<.003 and abs(t[1]-r[1])<.003:
                err=max(abs(a-b)for a,b in zip(r,t,strict=True))
                pts.pop(i)
                break
        assert err<.0021,(r,err)
        return err
    errors=[]
    for xy,poly in d.masks[face].items():
        errors.append(locate(masks,target(xy,poly)))
        if xy in d.npth:
            continue
        u=at[xy]
        co=B if not u.ref else PINK if u.pin=='1' else MINT if u.drill else GOLD
        colors[co]+=1
        errors.append(locate(land[co],target(xy,d.copper[face][xy].intersection(poly))))
        if u.drill:
            errors.append(locate(bores,(*box(xy),u.drill,u.slot or u.drill)))
    for xy,dia in d.npth.items():
        errors.append(locate(bores,(*box(xy),dia,dia)))
    for xy,dia in d.vias.items():
        errors.append(locate(vias,(*box(xy),dia,dia)))
    assert not (masks or bores or vias or any(land.values()))
    for j,name in enumerate(SAMPLES[label,face]):
        u=d.pads[name]
        coords=[fmt(a)for a in project(u.site,face)]
        text=p.get_text(clip=fitz.Rect(13*U,(217+(j+1)*9.35)*U,197*U,(217+(j+2)*9.35)*U)).split()
        assert text[:4]==[name,u.net,*coords],(name,text)
    return dict(board=label,face=face,**counts,pin1=colors[PINK],max_vector_delta_mm=round(max(errors),7))


def scale():
    doc=fitz.open(SCALE)
    assert len(doc)==len(doc.get_toc())==len(SCENES)
    report=[]
    rulers=[]
    for (key,side),pg in zip(SCENES,doc):
        items=pg.get_drawings()
        for x,y,w,h in [(105,196,100,0),(17,112,0,100)]:
            marks=[xyrect(u['rect'])for u in items if color(u['color'])==INK and len(u['items'])==1]
            rulers.append(limits(marks,(x,y,w,h),.0001))
        if key:
            report.append(mask_page(pg,items,key,side))
            continue
        eg=[u['rect'] for u in items if color(u['color'])==INK and len(u['items'])>100]
        assert len(eg)==2
        for r,n in zip(eg,(138,110)):
            assert limits([xyrect(r)],(105.,113.,n,n),.0001)<.0001
        for co,dia in [(R,3.6),(V,11.2)]:
            found=[xyrect(u['rect'])for u in items if color(u['color'])==co and len(u['items'])==4]
            assert len(found)==4
            for r in read(F/'Frame/Stations.csv'):
                k='孔心' if co==R else '外面脚垫'
                limits(found,(36+float(r[k+'X']),182-float(r[k+'Y']),dia,dia),.0001)
    return dict(pages=len(doc),bars=len(rulers),max_rule_delta_mm=round(max(rulers),7),
                frame_and_feet=8,sheets=report,sha256=sha(SCALE))


def dest(a):
    assert a['kind'] in (1,4)
    return int(a['page'])+(a['kind']==1)


def book():
    q=fitz.open(BOOK)
    assert len(q)==len(q.get_toc())==13
    links=0
    for p in q:
        assert all(1<=dest(v)<=13 for v in p.get_links())
        links+=len(p.get_links())
    assert links==13*11+56*2+187+4*2
    measures=[]
    lookup=set()
    for label in LABELS:
        card=Catalog(label)
        p=q[MAP[label]-1]
        markers=[(center(v['rect']),color(v['fill'])) for v in p.get_drawings() if
                 len(v['items'])==4 and v['items'][0][0]=='c' and color(v['fill'])in (G,V,R)]
        assert len(markers)==len(POST[label])
        clicks=p.get_links()
        seq=groups(label)
        for i,(_,ref,ps) in enumerate(seq):
            r=card.pad(ps[0].id)['rear_card']
            assert dest(clicks[i])==dest(clicks[len(seq)+i])==r['page']
            assert p.get_text(clip=clicks[i]['from']).strip()==ref
            for u in ps:
                target=14+(99-u.x)*2.12,251-u.y*2.12
                err,j=min((math.dist(target,xy),n)for n,(xy,co)in enumerate(markers))
                xy,co=markers.pop(j)
                assert err<.00015 and co==(R if u.pin=='1' else G if u.slot else V)
                measures.append(err/2.12)
                a,b=xy
                rect=fitz.Rect((a-1.7)*U,(b-1.78)*U,(a+1.7)*U,(b+1.78)*U)
                assert p.get_text(clip=rect).strip()==u.pin,(u.id,p.get_text(clip=rect))
        assert not markers
        for j,batch in enumerate(lists(label)):
            h=9.35 if label=='S2' else 7.1
            left=13+200*(j%2)
            f=q[QC[label]+j//2-1]
            hits=f.get_links()
            for line,pad in enumerate(batch,1):
                v=card.pad(pad.id)
                spec=POST[label][pad.id]
                r=v['rear_card']
                assert r==dict(page=f.number+1,column=('左','右')[j%2],row=line,map_page=MAP[label])
                y=39+h*line
                txt=f.get_text(clip=fitz.Rect(left*U,y*U,(left+194)*U,(y+h)*U)).split()
                hole=fmt(pad.drill)+('×'+fmt(pad.slot)if pad.slot else '')
                assert txt==[pad.id,pad.net,fmt(99-pad.x),fmt(pad.y),hole,spec['朝手柄方位_deg'],
                             fmt(float(spec['触点边距_mm'])),fmt(float(spec['空间余量_mm']))],txt
                lnk,=[a for a in hits if a['from'].contains(fitz.Point((left+6)*U,(y+h/2)*U))]
                assert dest(lnk)==MAP[label]
                lookup.add((label,pad.id))
    assert len(lookup)==len(measures)==187
    return dict(pages=len(q),jumps=links,through=len(lookup),max_map_delta_mm=round(max(measures),8),
                through_index=sha(ACCESS/'Through.csv'),sha256=sha(BOOK))


def main():
    check_atlas()
    result=dict(scale=scale(),assembly=book())
    (ACCESS/'Readback.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    print(result)


if __name__=='__main__':
    main()
