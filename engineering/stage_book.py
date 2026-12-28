"""Print 34 Drive operation cards. PDF links join prior and subsequent subassemblies."""
from .paper import *
from .station_order import OUT,DR,SC,TMP,read,write,digest,load
from .b99_book import link
from .stage_feed import compress
from collections import defaultdict
from . import stage_leads as lead,stage_detail as detail
import fitz,json,math
BOOK=OUT/'A350-Drive-Stages.pdf'
FOOT='断能、卸压并独立支承    /    识别图不表示装入路径    /    CS 查螺钉位置，红字条件须等快换认可图    /    未给扭矩，按到货件与装配工艺实配'
def draw(q,pg,lines):
    x,y,w,h=q.img(TMP/'plates'/f'{lead.scene(pg):02}.png',lead.X,lead.Y,lead.W,lead.H)
    assert abs(x-lead.X)+abs(y-lead.Y)+abs(w-lead.W)+abs(h-lead.H)<1e-4
    for n,tag,k,side,start,base,u,v,margin in lines:
        if int(n)!=pg:continue
        start,base,u,v=map(float,(start,base,u,v))
        left=side=='-1'
        a=13 if left else 225
        b=32 if left else 225
        path=[(b,base),(start,base),(u,v)]
        for co,width_ in [(WT,.94),(R,.315)]:q.lines(path,co,width_)
        q.circle(u,v,1.03,R,WT,.32)
        q.rect(a,base-3.55,19.,7.1,WT,GR,.23,.85)
        q.text(a+9.5,base+1.27,tag,10.7,BK,'Mono','C',17.)
def dest(k):
    return k[:-2]+' '+k[-2:]
def portal(nav,q,k,where,ref):
    x,y,X,Y=where
    nav.append([q.num,k,ref,round(x,3),round(y,3),round(X,3),round(Y,3)])
def local(q,nav,bounds,num):
    if num!=q.num:
        link(q,*bounds,num)
        portal(nav,q,'O',bounds,f'O{num:02}')
def special(q,pg):
    labels={28:[('断能确认','两板、主回路、气路与外接负载隔离。手持工具与端头独立支承。'),
        ('原始记录','对接前核线规、长度、方向及同名端号。MT4 只接隔离的散线试样。'),
        ('分路确认','未查项分端隔开，保留线槽和盒盖开口。不得跨接保护回路进行演示。')],
        34:[('随件交付','卡片 O01–34，工位、扭矩工艺与实测原始记录。逐项签收，未试项留空。'),
        ('拆分存放','单独收齐两套工具件、量板、配重、标定板和导柱，禁止实物照图悬挂。'),
        ('后续验证','先确认锁止和防坠，再由现场人员安排保护试验和分级试载。')]}
    q.band(13,194,231,'离线交接','无新增螺钉袋')
    for j,(t,v)in enumerate(labels[pg]):
        b=206+j*18
        q.rect(13,b,231,17,LG if j!=1 else WT)
        q.text(16,b+10.1,t,10.6,R,'Bold')
        q.text(44,b+10.1,v,10.2,BK,maxw=185)
        q.rect(236,b+6.5,3.7,3.7,WT,L,.2)
    q.text(13,269,'机号',10.8,T,'Bold')
    q.line(26,270,110,270,L,.22)
    q.text(123,269,'未决项记录单号',10.8,T,'Bold')
    q.line(154,270,244,270,L,.22)
def schedule(q,p,pg,nav):
    group=p.cards[pg]
    rows=[(w,p.bags[b])for w in group for b in w.bags]
    if not rows:
        special(q,pg);return
    held=sum(1 for _,r in rows if '认可图'in r[12])
    total=sum(int(r[9])for _,r in rows)
    q.band(13,194,231,f'本组用料    /    {len(rows)} 袋    ·    {total} 颗',f'{held} 袋待快换认可图'if held else '按单台领用    /    逐孔记录另见 CS')
    h=min(10.25,69.2/(len(rows)+1),8.35 if len(rows)==4 else 6.95 if len(rows)==5 else 12)
    cols=[17,19,23,26,14,30,57,32,13]
    data=[[w.key,r[0],'CS '+r[1].zfill(2),r[8],r[9],r[10],r[11]or'—','待认可图'if '认可图'in r[12]else'试配',''] for w,r in rows]
    end=q.tbl(13,205,cols,['工序','袋号','详图','规格','数量','工具','随钉件','条件','验'],data,h,10 if h>8 else 9.5,em=(1,2),box=True,pad=2)
    for j,(w,r)in enumerate(rows):
        y=205+h*(j+1)
        if '认可图'in r[12]:q.rect(13+sum(cols[:7])+.2,y+1,.75,h-2,R)
        portal(nav,q,'CS',(13+cols[0],y,13+sum(cols[:3]),y+h),'CS'+r[1].zfill(2))
    if len(rows)>5:return
    y=end+3.5
    for _,r in rows:
        if not r[16]:continue
        q.text(13,y+2.65,r[0],10.2,R,'Mono')
        q.text(29,y+2.65,r[16],9.65,T,maxw=215)
        assert y+2.65<275
        y+=5.36 if len(rows)==5 else 6.2
    if y<256:
        q.text(13,268,'实装编号',10.35,T,'Bold')
        q.line(34,269,105,269,L,.2)
        q.text(115,268,'缺件与未决项',10.35,T,'Bold')
        q.line(144,269,244,269,L,.2)
def tasks(q,p,pg,nav):
    items=p.cards[pg]
    x=253;w=154;n=len(items);h=199/n;two=n<=3
    q.band(x,37,w,'工序与接合条件','前序按钮可回查')
    for idx,r in enumerate(items):
        top=47+idx*h
        q.rect(x,top,w,9,PB)
        q.rect(x,top,17,9,R if r.hold else BK)
        q.text(x+8.5,top+5.95,r.key,12,WT,'Mono','C',15)
        q.text(x+20,top+6,r.title,11.85 if not two else 12.5,BK,'Bold',maxw=min(88,131-max(1,len(r.needs))*15))
        if r.needs:
            for j,t in enumerate(r.needs):
                a=x+w-15*(len(r.needs)-j)
                to=p.steps[t].card
                q.rect(a+.35,top+.9,13.8,7.2,WT,'',0,.7)
                q.text(a+7.25,top+5.7,t,10,B if to!=pg else T,'Mono','C',12.8)
                local(q,nav,(a,top,a+14.5,top+8.9),to)
        else:q.text(x+w-3,top+5.65,'单独准备',9.6,T,'Cn','R')
        size=11.25 if n==2 else 10.9 if two else 10.6
        q.text(x,top+15.9,'装',size,R,'Bold')
        b=q.para(x+9,top+15.9,r.notes,w-10,size,5.8,BK,end=top+22.1)
        y=max(b+1,top+29.2)if n==5 else max(b+2.,top+31.)
        q.text(x,y,'核',size,V,'Bold')
        c=q.para(x+9,y,r.check,w-10,size,5.8,T,end=top+h-3.6)
        if n<5:
            y=top+h-5.5
            assert y-c>=-.4,(pg,r.key,y,c)
            q.text(x,y,'料',10,T,'Bold')
            q.text(x+9,y,'    '.join(r.bags)or'不另领螺钉',10.4,R if r.hold else T,'Mono',maxw=100)
            if p.links[r.key]:
                to=p.steps[p.links[r.key][0]]
                q.text(x+w-23,y,'移交',9.75,T,'Cn','R')
                q.text(x+w-2,y,to.key,11,B if to.card!=pg else T,'Mono','R')
                local(q,nav,(x+w-34,y-5,x+w,y+2),to.card)
            else:q.text(x+w-2,y,'结束',10.4,T,'Cn','R')
        if n==2:
            y=top+53
            if r.bags:
                for bag in r.bags:
                    mat=p.bags[bag]
                    text=mat[14]
                    q.text(x,y,bag,9.9,G,'Mono')
                    y=q.para(x+14,y,text,w-15,9.9,5.2,T,'Mono',end=top+h-15)+1.5
            else:
                q.text(x,y,'实测记录',10.25,G,'Bold');q.line(x+22,y+.6,x+w,y+.6,L,.2)
                q.line(x,y+14,x+w,y+14,L,.2)
    title,refs,notice=p.pages[pg]
    q.rect(x,247,w,28,WR)
    q.text(x+4,254.2,'交接前',11.35,R,'Bold')
    for j,t in enumerate(refs):
        a=x+57+32*j
        q.text(a+14.6,254.2,dest(t),11.15,R,'Mono','C',30)
        portal(nav,q,'REF',(a,248,a+31,257),t)
    q.para(x+4,261.4,notice,w-8,10.7,5.9,BK,end=271)

def build(pages=None):
    p=load()
    path=TMP/'prototypes.pdf'if pages else BOOK
    q=Sheet(path,'Drive    /    整站装配卡','O');nav=[]
    lines=read(OUT/'Leaders.csv')
    for pg in p.pages:
        title=p.pages[pg][0]
        group=p.cards[pg];a,b=group[0].index,group[-1].index
        caption=detail.CAPTIONS.get(pg,'本图按零件识别方向拆分。仅画本组主要部件。')
        q.begin(f'工序    {a:03} – {b:03}    /    114',f'{pg:02}    /    '+title,
            caption+'    蓝色工序可跳页，深红工序含待快换认可图的料袋。装入顺序见右栏。',FOOT,'C6    /    DR1')
        if pages and pg not in pages:continue
        draw(q,pg,lines);schedule(q,p,pg,nav);tasks(q,p,pg,nav)
        links=[k for k,r in detail.EXTRA.items()if pg in r[1]]
        for j,k in enumerate(links):
            u=239+27*j
            q.rect(u,14,25.3,7.7,PB,'',0,.55)
            q.text(u+12.65,19.2,f'详图 O{k}',10.2,B,'Bold','C')
            local(q,nav,(u,13.5,u+26,22.5),k)
    for pg in detail.EXTRA:
        if pages and pg not in pages:q.begin('','');continue
        detail.make(q,p,pg,nav,draw,lines,portal,local,dest)
    q.save()
    if pages:return
    compress(BOOK)
    assert audit(BOOK)==44
    assert sum(t[1]=='CS'for t in nav)==111
    assert sum(t[1]=='REF'for t in nav)==132
    with fitz.open(BOOK)as d:
        for i in range(1,45):
            items=p.cards.get(i,[])
            page=d[i-1];text=page.get_text()
            assert len(page.get_images())==1 and tuple(page.get_images()[0][2:4])==(2000,1600)
            assert len(page.get_links())==sum(t[0]==i and t[1]=='O'for t in nav)
            flat=lambda s:''.join(s.split())
            for t in items:
                for field in (t.title,t.notes,t.check,*t.bags):
                    assert flat(field)in flat(text),(i,t.key,field)
    write('Nav','图页 类别 目标 左 上 右 下',nav)
    info={f.name:digest(f)for f in (BOOK,OUT/'A350-Drive-Feed.pdf',OUT/'A350-Stage-Scale.pdf',OUT/'Leaders.csv',OUT/'Nav.csv')}
    rec=dict(sha256=info,stage_pages=34,details=10,feed_pages=10,a4=2,operations=114,render_width=2000,render_height=1600,leaders=len(lines),
        targets=Counter(t[1]for t in nav),note='O links in the card book. CS and REF targets in the merged Bench edition only.')
    (OUT/'Paper.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf8',newline='\n')
    print('Ready',rec['targets'])
if __name__=='__main__':build()
