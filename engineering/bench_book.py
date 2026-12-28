"""Assemble the C6 workshop manual using original vector pages and remapped links."""
from .paper import *
from .station_order import DR,read,digest
from .b99_book import link
from pathlib import Path
from collections import defaultdict
import csv,json,re,fitz,time
BENCH=DR/'Bench'
TMP=ROOT/'build/release/Bench'
OUT=TMP/'A350-C6-Bench.pdf'
SECTIONS=[
    ('O','assembly/Drive/Stages/A350-Drive-Stages.pdf','装配工序与局部图',44),
    ('H','assembly/Drive/Stages/A350-Drive-Feed.pdf','穿台与自由端暂放',10),
    ('D','assembly/Drive/A350-Drive.pdf','整机线束与六轴分接',16),
    ('CS','assembly/Drive/Screws/A350-Drive-Screws.pdf','领料与逐孔紧固',119),
    ('P','assembly/Drive/Pins/A350-Drive-Pins.pdf','接线卡、逐芯与下料',41),
    ('CP','assembly/Drive/Panel/A350-Drive-Panel.pdf','配电板与配气板',35),
    ('F','support/A350-Support.pdf','钢架、台面与支承',15),
    ('QW','assembly/Q1C/A350-Q1C.pdf','腕架与末端分线',[2,3,4,5,6,9,10,11,12,13,14,16,17,33,34]),
    ('YT','wiring/Taps/Y11/A350-Y11.pdf','第一轴分接样件',[2,4,6,7]),
    ('D61','mechanical/Datum/A350-D61.pdf','关节零位和测量板',9),
    ('DQ','mechanical/Datum/Wrist/F6-D61.pdf','支架保留时的量测',3),
    ('QC11','mechanical/Interface/RFQ/A350-QC11.pdf','快换接口与供方确认',6),
    ('DCK','mechanical/Interface/Dock/A350-Dock.pdf','换具座和量具',10),
    ('R1','mechanical/Grip/A350-Grip.pdf','钩指和提手配合',[2,3,4,5,11]),
    ('C6','mechanical/C6/A350-C6.pdf','六槽盒与 E 版相机架',[1,2,3,4,5,6,7,8,9,10,11,12,13,15,16]),
    ('V','wiring/Light/A350-Light.pdf','相机与环光布线',6),
    ('GB','mechanical/Beam/A350-Beam.pdf','装料与四向称量',14),
    ('MT4','hardware/MT4/A350-MT4.pdf','隔离散线检测板',8),
    ('LD','assembly/Drive/Loads/A350-Drive-Loads.pdf','负载与实测记录',4),
    ('DM','fabrication/Drive/A350-Drive-Make.pdf','单台加工与孔图',197),
]
FRONT=['工位总目录','按工序找图','按袋号找孔','从线号到下料']
SHOPS=DR/'Stages'
PIN=DR/'Pins'
# Numeric suffix of the original folio. An original section page keeps its
# number even where the previous build's splice lengths have been removed.
def folio(t,n):return t+f'{n:02}'
def target(doc,entry,byxref):
    kind,value=doc.xref_get_key(entry['xref'],'Dest')
    m=re.fullmatch(r'\[(\d+) 0 R\s*/Fit\]',value)
    assert kind=='array'and m,(kind,value)
    return byxref[int(m.group(1))]
def row_indices(sheet):
    return {a.xref:a.number+1 for a in sheet}
def record(name,cols,rows):
    BENCH.mkdir(exist_ok=True,parents=True)
    with (BENCH/(name+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([cols.split(),*rows])
def flat(t):return ''.join(t.split())
class Manual:
    def __init__(self):
        TMP.mkdir(exist_ok=True,parents=True)
        self.page={};self.local={};self.source={};self.title={}
        self.chapters=[];self.info={};self.docs={};self.orig={}
        self.byxref={};self.tags={};self.nav=defaultdict(list);self.plan=defaultdict(list)
        self.actions=Counter();self.note=[]
        for t,file,title,list_ in SECTIONS:
            doc=fitz.open(ROOT/file)
            self.docs[t]=doc;self.title[t]=title;self.source[t]=file
            self.byxref[t]=row_indices(doc)
            if isinstance(list_,int):
                assert len(doc)==list_
                list_=list(range(1,list_+1))
            assert sorted(set(list_))==list_ and list_
            start=len(self.local)+5
            titles={v[2]:v[1]for v in doc.get_toc()if v[0]==1}
            for p in list_:
                pg=doc[p-1]
                assert npair((pg.rect.width/U,pg.rect.height/U),(420,297))
                i=len(self.local)+5
                ref=folio(t,p)
                assert ref not in self.page
                self.local[i]=(t,p);self.page[ref]=i
                self.tags[i]=' '.join(titles.get(p,pg.get_text().splitlines()[1]).split())
            last=len(self.local)+4
            self.chapters.append((t,title,start,last))
            self.info[t]=(start,last,len(doc)!=len(list_))
        assert len(self.local)==576 and len(self.chapters)==20
        self.count=len(self.local)+4
        for i,kind,to,*a in read(SHOPS/'Nav.csv'):
            assert to in self.page,to
            if kind!='O':self.nav[int(i)].append([to,kind,*map(float,a)])
        self.bags=sorted(read(SHOPS/'Bags.csv'),key=lambda a:a[3])
        self.shop={int(a[11]):a[1] for a in self.bags}
        assert set(self.shop)==set(range(9,120))
        self.q=Sheet(TMP/'navigation.pdf','A350    /    C6 装配、接线与加工','B')
        self.q.c.setTitle('A350   |   C6 装配、接线与加工   ·   Drive 01')
    def hit(self,x,y,X,Y,idx,role='索引'):
        if isinstance(idx,str):idx=self.page[idx]
        assert 0<x<X<420 and 0<y<Y<297 and 1<=idx<=self.count,(idx,self.q.num,x,y,X,Y)
        link(self.q,x,y,X,Y,idx)
        self.plan[self.q.num].append(((x,y,X,Y),idx,role))
        self.actions[role]+=1
    def start(self,page,sub):
        q=self.q
        q.begin('工位索引   /   '+str(page).zfill(2),FRONT[page-1],sub,
            'A3 横向    /    资料更新以整套版本为准    /    先断能、卸压并独立承托各轴、载荷与工具    /    试配记录留给实物填写','C6   /   DR1')
        for j,lab in enumerate(('总目录','工序','袋号','线号'),1):
            a=210+27*j
            q.rect(a,14,24,8.5,BK if page==j else PB,'',0,.55)
            q.text(a+12,19.65,lab,10.1,WT if page==j else B,'Bold','C')
            self.hit(a,14,a+24,22.5,j)
        return q
    def cover(self):
        q=self.start(1,'按一台 C6 配置。目录和每页页眉均可点击，保留原图号和分册页码。')
        q.rect(13,38,171,35,BK)
        q.rect(13,38,2,35,G)
        q.text(20,53,'A350    /    DRIVE',28.8,WT,'Mono')
        q.text(20,66,'桌面六轴视觉分拣工作站',15.3,WT,'Bold')
        q.text(177,65.6,'C6    ·    01',13.6,'E7BE79','Bold','R')
        q.img('DriveHero.png',13,73,171,113)
        for j,(pg,label,tip)in enumerate([(2,'从工序开始','34 张装配卡'),(3,'已有袋签','111 袋'),(4,'沿线查找','273 条连接')]):
            a=13+j*58
            q.rect(a,191,55,20,PB)
            q.text(a+3,198.5,label,11.4,B,'Bold')
            q.text(a+3,206.4,tip,9.7,T)
            q.text(a+52,204.5,f'{pg:02}',15.7,R,'Mono','R')
            self.hit(a,191,a+55,211,pg)
        q.notice(13,217,171,32,'首件试配与询价    /    实物尚未验证',
            '350 mm 处 300 g 为 T1 的净工件目标。快换订单图、锁止和跌落防护、结构承载及各轴低速温升仍待确认。禁止据此直接送能。',size=10.05)
        q.para(13,258,'只收录当前装配所需的分册或选页。下料以 P34–40 为准。标签和原寸页放在离线包中，按各自纸张 100% 打印。',171,10.15,5.7,T,end=276)
        q.band(196,38,211,'二十个分册','B 为整册连续页码')
        for j,(code,t,start,end)in enumerate(self.chapters):
            y=49+j*11.21
            if j%2==0:q.rect(196,y,211,11.21,LG)
            q.text(199,y+7.45,code,11.45,R,'Mono')
            q.text(226,y+7.3,t,11.1,BK,'Bold')
            if self.info[code][2]:q.text(331,y+7.35,'选页',9.8,T)
            q.text(367,y+7.35,'B '+str(start).zfill(3),11.3,B,'Mono','R')
            q.text(404,y+7.35,'至    '+str(end).zfill(3),10.25,T,'Cn','R')
            self.hit(196,y,407,y+11.15,start)
    def operations(self):
        q=self.start(2,'每行打开对应图页。工序前后的蓝色编号可以来回查阅。独立预装后，在后续工序合并。')
        cards=read(SHOPS/'Cards.csv');dt=read(SHOPS/'Details.csv')
        assert len(cards)==34 and len(dt)==10
        for j,(key,name,ops,see,s)in enumerate(cards):
            x=13+201*(j//17);y=49+(j%17)*9.85
            if not j%17:q.band(x,38,193,'O    /    '+('从机架到 E 版悬梁'if j==0 else'从视觉、柜板到整机交接'),'工序编号')
            if j%17%2==0:q.rect(x,y,193,9.85,LG)
            q.text(x+2,y+6.35,key,11.1,R,'Mono')
            q.text(x+21,y+6.35,name,10.95,BK,'Bold',maxw=97)
            q.text(x+190,y+6.35,ops.replace(' ','  '),10.45,B,'Mono','R',73)
            self.hit(x,y,x+193,y+9.8,key)
        q.band(13,222,394,'十张局部图','分解与复位    /    Blender 场景 38–47',B)
        for j,(key,name,*rest)in enumerate(dt):
            x=13+(j%5)*79.5;y=233+21*(j//5)
            q.rect(x,y,76,18.8,PB)
            q.text(x+3,y+6.55,key,10.9,B,'Mono')
            q.text(x+73,y+6.55,'场景 '+rest[-1],9.45,T,'Cn','R')
            q.text(x+3,y+14.5,name,10.75,BK,'Bold',maxw=70)
            self.hit(x,y,x+76,y+19,key)
    def bags_index(self):
        q=self.start(3,'点袋号、规格、数量查 CS 逐孔图。点蓝色 O 号回装配工序。标记“待”的袋签涉及快换认可图。')
        for i,r in enumerate(self.bags):
            j,a=divmod(i,28)
            x=13+99.6*j;y=48+a*8.04
            if not a:
                q.rect(x,37.8,95.2,9.3,BK)
                for u,t in [(2,'袋号'),(23,'规格'),(48,'颗'),(59,'条件'),(78,'工序')]:
                    q.text(x+u,43.9,t,9.8,WT,'Bold')
            if a%2==0:q.rect(x,y,95.2,8.04,LG)
            q.text(x+2,y+5.42,r[3],10.3,R,'Mono')
            q.text(x+23,y+5.4,r[5],9.95,BK,'Bold')
            q.text(x+51,y+5.42,r[6],10.1,T,'Mono','C')
            if '认可图'in r[9]:q.text(x+62,y+5.4,'待',9.55,R,'Bold','C')
            q.text(x+78,y+5.42,r[1],10.4,B,'Mono')
            self.hit(x,y,x+73,y+8,folio('CS',int(r[11])),'袋图')
            self.hit(x+73,y,x+95.2,y+8,r[1],'领料回查')

    def wires(self):
        q=self.start(4,'按工作步骤分别查端子、芯线和毛坯。线号范围只列各组首尾。按下料号合并领用，按连接号逐端核对。')
        q.band(13,38,193,'逐芯与气路    /    273 条','每行打开 P 图')
        q.band(214,38,193,'按整根、整对或成品领用','140 个下料号')
        for count,(name,key,first,x)in enumerate([('Index',9,19,13),('Cut',7,34,214)]):
            groups=defaultdict(list)
            for r in read(PIN/(name+'.csv')):groups[int(r[key])].append(r)
            assert set(groups)==set(range(first,41 if count else 34))
            for i,list_ in sorted(groups.items()):
                y=49+(i-first)*12
                if i%2==0:q.rect(x,y,193,12,LG)
                tag=folio('P',i);page=self.page[tag]
                q.text(x+3,y+7.92,tag,11.55,R,'Mono')
                title=self.tags[page].split('/')[0].strip() if count==0 else f'下料第 {20*(i-first)+1}–{20*(i-first)+20} 项'
                q.text(x+23,y+7.9,title,10.7,BK,'Bold',maxw=70)
                q.text(x+96,y+7.9,list_[0][0]+'    至    '+list_[-1][0],10.15,T,'Cn',maxw=72)
                q.text(x+190,y+7.92,str(len(list_))+' 条',10.35,B,'Bold','R')
                self.hit(x,y,x+193,y+11.95,page,'查线')
        for j,(key,title,desc)in enumerate([
            ('P02','S2 板座','从 J 号到针号'),('P03','FIO 板座','两侧插座'),('P16','X11–X31','现场端子排'),('P17','X41','控制盒两侧'),
            ('P18','X51','两块板之间'),('P41','备料汇总','避免重复裁切'),('O39','腕端 14 芯','原端与延长色'),('O42','柜间八路','工作芯与 EQ'),
            ('O44','两路 CAN','M3 与 M5'),('H08','台下 26 路','临时摆放'),('H09','腕端八路','先直出再分线'),('MT407','MT4','离线通断')]):
            x=214+(j%3)*65.4;y=142+(j//3)*23
            q.rect(x,y,62.2,20.3,PB)
            q.text(x+3,y+7.6,title,10.85,BK,'Bold')
            q.text(x+59,y+7.6,key if key!='MT407'else'MT4 07',10.55,B,'Mono','R')
            q.text(x+3,y+15.4,desc,9.9,T)
            self.hit(x,y,x+62.2,y+20.3,key,'查线')
        q.notice(13,238,193,35,'59 条盒内短线另领',
            '上面 273 条按连接计数。盒内短线按 P19–21，随件尾线、现场保护和气路也有各自的备料方式。每个下料号只领一次，不能用连接数推算用料。')
        q.notice(214,238,193,35,'五对新线长    /    以 Drive 为准',
            'C01-S2 取 195，C01-C 取 585，C02-S1 取 195，C02-B 取 245，C02-S2 取 210。维修预留已含在毛坯。按实物复测后定长。',co=B,bg=PB)
    def use(self,doc,src,kind,i,sub):
        """Recreate source links as direct Fit destinations, independent of viewer."""
        for e in src.get_links():
            bounds=e['from']
            x,y,X,Y=[a/U for a in bounds]
            if e['kind']==fitz.LINK_URI:
                url=e['uri']
                assert kind=='LD'and url.startswith('https://github.com/RobStride/Product_Information/')
                self.q.c.linkURL(url,(x*U,(297-Y)*U,X*U,(297-y)*U),relative=0,thickness=0)
                self.plan[i].append(((x,y,X,Y),url,'厂商'))
                self.actions['厂商']+=1
                continue
            n=target(doc,e,self.byxref[kind])
            local=folio(kind,n)
            if local not in self.page:
                # Otherwise an old Y11 link would offer the previous trim chart.
                alt={'QW01':1,'C614':'LD01','YT01':'O37','YT03':'P23','YT05':'P34'}[local]
                self.note.append([i,folio(kind,sub),local,alt])
                self.hit(x,y,X,Y,alt,'换页')
            else:self.hit(x,y,X,Y,local,'原图')
    def ribbon(self,i,t,p,prev,nxt):
        q=self.q
        x=13
        def tab(x,dx,title,num,color=B):
            q.rect(x,3.65,dx,5.6,LG)
            q.text(x+.5*dx,7.63,title,8.8,color,'Bold','C',dx-1.3)
            if num!=i:self.hit(x,3.3,x+dx,9.5,num,'页眉')
        for j,n in enumerate(['目录','工序','袋号','线号'],1):
            tab(x,20,n,j)
            x+=21
        if t=='CS'and p>=9:tab(x,34,'回工序 '+self.shop[p],self.shop[p],R)
        elif t=='DM':tab(x,34,'加工索引','DM04',R)
        elif t=='P':tab(x,34,'领料汇总','P41',R)
        elif t=='CP':tab(x,34,'八路柜线','O42',R)
        elif t=='H':tab(x,34,'穿台紧固','O19',R)
        elif t=='O':tab(x,34,'穿台与腕部','H01',R)
        else:tab(x,34,'总装工序','O01',R)
        q.text(141,7.75,t+' '+str(p).zfill(2),9.6,R,'Mono',maxw=23)
        q.text(164,7.68,self.title[t],9.1,BK,'Bold',maxw=85)
        if self.info[t][2]:q.text(243,7.58,'选页',8.45,G,'Bold')
        tab(261,23,'本章',self.info[t][0])
        tab(285,23,'上一章',prev)
        tab(309,23,'下一章',nxt)
        q.text(407,7.75,f'B  {i:03}   /   {self.count:03}',10.2,BK,'Mono','R')
    def draw(self):
        self.cover();self.operations();self.bags_index();self.wires()
        q=self.q
        for j,(tag,title,first,last)in enumerate(self.chapters):
            prev=1 if j==0 else self.chapters[j-1][2]
            nxt=1 if j==len(self.chapters)-1 else self.chapters[j+1][2]
            for i in range(first,last+1):
                t,p=self.local[i];doc=self.docs[t];src=doc[p-1]
                assert t==tag
                q.c.showPage();q.num+=1;assert q.num==i
                q.pages.append(self.tags[i]);q.c.bookmarkPage(f'page{i}')
                self.ribbon(i,t,p,prev,nxt)
                self.use(doc,src,t,i,p)
                if t=='O':
                    for to,kind,x,y,X,Y in self.nav[p]:
                        self.hit(x,y,X,Y,to,'跨册'+kind)
        q.save()
        assert self.actions['跨册CS']==111 and self.actions['跨册REF']==132 and self.actions['厂商']==4
        print('draw',dict(self.actions),flush=True)
    def toc(self):
        rows=[[1,FRONT[0],1]]+[[2,t,j]for j,t in enumerate(FRONT[1:],2)]
        for k,title,start,end in self.chapters:
            rows.append([1,k+'    '+title,start])
            for i in range(start,end+1):
                tag,n=self.local[i]
                rows.append([2,f'{k} {n:02}    {self.tags[i]}',i])
        return rows
    def join(self):
        out=fitz.open(self.q.path)
        assert len(out)==self.count
        for i,(tag,n)in self.local.items():
            pg=out[i-1];src=self.docs[tag]
            pg.show_pdf_page(pg.rect,src,n-1,overlay=False)
        toc=self.toc();out.set_toc(toc,collapse=1)
        out.set_metadata(dict(title='A350   |   C6 六轴工作站   ·   现场装配、接线与加工',author='ETO-ze',
            subject='Drive 01    ·    设计原型    ·    A3 横向',keywords='A350, Drive, C6, workshop, assembly'))
        tmp=TMP/'joined.pdf'
        out.save(tmp,garbage=3,deflate=True,no_new_id=True)
        out.close();tmp.replace(OUT)
        print('saved',OUT.name,OUT.stat().st_size,flush=True)

    def check(self):
        pages=[];seen=set();numbers=Counter();compared=0
        with fitz.open(OUT)as d:
            assert len(d)==self.count
            toc=d.get_toc()
            assert len(toc)==len(self.toc())and all((a[0],flat(a[1]),a[2])==(b[0],flat(b[1]),b[2])for a,b in zip(toc,self.toc()))
            refs=row_indices(d)
            for i,pg in enumerate(d,1):
                assert npair((pg.rect.width/U,pg.rect.height/U),(420,297))
                found=pg.get_links()
                items=self.plan[i]
                assert len(found)==len(items),(i,len(found),len(items))
                for (bounds,to,role),actual in zip(items,found):
                    assert max(abs(a-b/U)for a,b in zip(bounds,actual['from']))<.003,(i,role,bounds,actual['from'])
                    if role=='厂商':assert to==actual['uri']
                    else:
                        assert to==target(d,actual,refs),(i,to,actual)
                        seen.add(to)
                    numbers[role]+=1
                if i<5:
                    pages.append([i,'B',i,FRONT[i-1],'',len(found)])
                    continue
                kind,p=self.local[i];src=self.docs[kind][p-1]
                pages.append([i,kind,p,self.tags[i],self.source[kind],len(found)])
                strip=fitz.Rect(0,0,pg.rect.width,10*U);body=fitz.Rect(0,10*U,pg.rect.width,pg.rect.height)
                assert min(src.get_pixmap(clip=strip).samples)==255,(i,'intrusion')
                assert src.get_text()==pg.get_text(clip=body),(i,'text')
                assert len(src.get_images())==len(pg.get_images()),(i,'images')
                def snap(x):return x.get_pixmap(clip=body,matrix=fitz.Matrix(.66,.66),alpha=False).digest
                assert snap(src)==snap(pg),(i,kind,p,'render')
                compared+=1
                if i%100==0:print('Bench checked',i,flush=True)
        assert compared==576 and numbers==self.actions
        assert set(range(1,5))<=seen and all(self.page['CS'+str(i).zfill(2)]in seen for i in range(9,120))
        # Each spread must be accessible by its bookmark, even on viewers
        # that do not honor links in the top margin.
        assert {r[2]for r in self.toc()}==set(range(1,self.count+1))
        record('Pages','整册页 分册 原页 标题 路径 链接数',pages)
        record('Redirect','整册页 本页 原目标 当前目标',self.note)
        def weight(n):return int(n.stat().st_size)
        doc=dict(file=OUT.name,sha256=digest(OUT),bytes=weight(OUT),pages=self.count,chapters=len(self.chapters),
                 original_pages=compared,text_and_body_raster_matches=compared,bookmarks=len(self.toc()),
                 links=sum(numbers.values()),by_function=dict(numbers),source_sha256={f:digest(ROOT/f)for f in self.source.values()})
        (BENCH/'Checks.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
        print('Bench',doc['pages'],'links',doc['links'],doc['sha256'],flush=True)
    def close(self):
        for z in self.docs.values():z.close()
def main():
    import sys
    book=Manual()
    try:
        book.draw()
        if '--verify-only'not in sys.argv:book.join()
        book.check()
    finally:book.close()
if __name__=='__main__':main()
