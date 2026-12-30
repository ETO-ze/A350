"""Paired marker, route and cut-stock index for the exact Q26 cable revision."""
import json,fitz
from a350.loom26 import records,reference,digest,ROOT,B as STORE
from .q26_stockcheck import data
from .paper import Sheet,U,BK,R,T,B,V,GR,LG,WT,WR,audit
from .assist_sheets import go
from .qc_request import write,sha
from .q26_labels import TOOL

PDF=STORE/'A350-Q26-Wires.pdf'
ICE='E6EFF5'
SEA='E2F2F0'
FAMILY={'IN':'盒内','CP':'柜端与外线','TOOL':'工具端','PE':'保护连接','AIR':'气路','CUT':'集中备料','PARK':'留空与测试','LINK':'连接点'}
NAMES={'IN':'盒内短线按本页长度备料，与盒外下料表分开。端子号表示实接端，不据此把保护地与 0 V 跨接。',
       'CP':'按线号配线。相同备料键只领一次。别名是同一根导线。点蓝色备料键查看配对、护套和维修余量。',
       'TOOL':'按实物针号配线，点蓝色备料键查看首件要求。P1、P2、P3 为线壳。此页使用第 8 页的分格卡，无需在端子上贴签。',
       'PE':'现场核定保护连接及截面。与其它芯共护套时备料键指整根电缆，不能再多裁一根。保护连接不得用作信号回线。',
       'AIR':'阀上的同名接线和气口分开查找。EX 为排气，不封堵、不接电、不贴线签。按供方要求处理消声、背压和余口。'}


def group_rows(rows,size):
    for a in range(0,len(rows),size):yield rows[a:a+size]


def overview():
    lines,cut,members,links,blank,m8=records()
    tag={r['线号']:r for r in data(STORE/'TagIndex.csv')}
    assert len(tag)==268
    pages=[]
    def add(kind,rows):
        pg=len(pages)+2
        pages.append((pg,kind,rows))
    for group in NAMES:
        rows=[r for r in lines if ('TOOL'if r[4]in TOOL else r[1])==group]
        for part in group_rows(rows,16):add(group,part)
    for part in group_rows(list(cut.values()),14):add('CUT',part)
    for part in group_rows(list(blank.items()),40):add('PARK',part)
    for part in group_rows(links,60):add('LINK',part)
    wire={r[0]:p for p,k,g in pages if k in NAMES for r in g}
    cuts={r[0]:p for p,k,g in pages if k=='CUT'for r in g}
    assert len(wire)==276 and len(cuts)==140
    return tag,pages,wire,cuts,members,m8


def begin(q,n,kind,title,desc,nav):
    q.begin('Q26    /    '+FAMILY.get(kind,'工位目录'),title,desc,
        '离线查线    /    长度 mm    /    标签位置为另册页码与对号    /    隔离能源后作业    /    不作上机认可','1')
    assert q.num==n
    sec=[('HOME','目录'),*FAMILY.items()]
    s=394/len(sec)
    for j,(k,label)in enumerate(sec):
        x=13+s*j
        q.rect(x,268,s-1.2,8,BK if kind==k else LG)
        q.text(x+(s-1.2)*.5,273.7,label,9.65,WT if kind==k else B,'Bold','C',s-4)
        go(q,x,268,s-1.2,8,nav.get(k,1))


def panel(q,x,y,w,title,content,c=V,bg=SEA):
    q.notice(x,y,w,48,title,content,co=c,bg=bg,size=10.1)


def beginning(q,pages,nav,m8):
    begin(q,1,'HOME','配线与下料    从端点查到备料键',
          '适用 Q26 版的 Drive 与 S48。276 条路径，140 个盒外备料键。另有 59 条盒内记录。点页脚分区、表内蓝色键或线号可跳转。',nav)
    reg=[]
    for k,s in FAMILY.items():
        chunks=[(p,g)for p,c,g in pages if c==k]
        reg.append([s,sum(len(r)for p,r in chunks),str(chunks[0][0])+'  –  '+str(chunks[-1][0])if len(chunks)>1 else str(chunks[0][0])])
    q.tbl(13,39,[65,28,36],['分区','条数','页码'],reg,h=11.5,size=10.4,em=(0,),align={1,2})
    for i,k in enumerate(FAMILY):go(q,13,50.5+11.5*i,129,11.5,nav[k])
    q.tbl(149,39,[14,24,32,34,47,45,62],['MT','ET 色','柜侧线','端子','T1 焊盘','T1 网络','T2 侧'],
      [(r[0],r[2],r[3],r[4],r[8],r[9],r[11])for r in m8],h=11.5,em=(0,),size=10.2)
    q.text(149,151.,'表按针号对应。两个工具互斥。MT、MT1、MT2 在查线时各自截止。表中颜色只适用于 ET。',10.2,B,'Bold',maxw=255)
    panel(q,13,158,125,'01    查线、下料、贴标',
          '例 CN-01 与 C01-1 为同一芯。C01-A 是整对双绞线的备料键。点键查长度，再按签位在 A350-Q26-Tags.pdf 找同一对。不要把两芯长度相加。')
    panel(q,144,158,125,'02    工具线有新版端接',
          '保留八根 ET。3 和 4 进各自的独立焊盘，禁止短接，3 可能带电。闭爪接 P2，开爪接 P3，P3.4 空。T2 仅在尾插内桥接 3 和 4，其余各自绝缘。',R,WR)
    panel(q,275,158,132,'03    先复核接插面',
          '板侧、线侧和插合面视角不同。用实物针号、端子表和已隔离的无源测试确认。所有开关、主控、驱动和供电均需与被测件断开。',B,ICE)
    panel(q,13,212,125,'04    Q26 的 P0 低位段',
          '按本册或 Build/Cut.csv 下料。22 条管线经左工具座下方。旧版 Drive 分支长度不可直接使用。按 Build/Change.csv 复查增加量。',B,ICE)
    panel(q,144,212,125,'05    首件线与预留',
          '成品数值为候选订长。维修预留已在毛坯预算内。ET、DSC、DSO 从成品端反量，试装后再定。不得把 CAD 芯线长度当作剪裁长度。',V,SEA)
    panel(q,275,212,132,'06    有些端点刻意留空',
          '通道列给走线区域。保护连接、排气、封帽和空腔分别按图处理。工具端电源经 K8 和 KX 控制。线束通断不能证明实际插拔时没有残压。',R,WR)


def head(q,widths,labels,x,y):
    q.rect(x,y,sum(widths),10.5,BK)
    for d,s in zip(widths,labels,strict=True):
        q.text(x+2,y+6.5,s,10.,WT,'Bold',maxw=d-4)
        x+=d


def linepage(q,p,k,g,tag,cuts,nav):
    begin(q,p,k,f"{FAMILY[k]}    {g[0][0]}   —   {g[-1][0]}",NAMES[k],nav)
    widths=[30,42,42,32,29,57,53,85,24]
    x=13.
    assert sum(widths)==394
    head(q,widths,['线号','A 端','B 端','备料键','长度','规格或芯色','通道','用途与空位处理','签位'],x,38.)
    for j,r in enumerate(g):
        key,fam,a,b,s,mm,typ,wire,mark,via,desc,al,warn=r
        y=48.5+j*13.14
        if j%2==0:q.rect(13,y,394,13.14,LG)
        pos=tag.get(key)
        if pos:
            assert pos['A端']==a and pos['B端']==b
            addr=f"{int(pos['页码']):02d}/{int(pos['对号']):02d}"
        else:
            assert key.startswith('EX')
            addr='—'
        first=(key,a,b,s,mm,wire,via,desc,addr)
        lower=(al,'','',str(cuts[s])+' 页'if s in cuts else '盒内'if fam=='IN'else'',typ,mark,'',warn,'')
        x=13.
        for i,(part,sub,w)in enumerate(zip(first,lower,widths,strict=True)):
            if part:
                co=R if i==0 else B if i==3 and s in cuts else BK
                q.text(x+1.6,y+(5.05 if sub else 8.),part,10.05,co,'Bold'if i in (0,3)else'Cn',maxw=w-3.2)
            if sub:q.text(x+1.6,y+10.53,sub,9.2,R if i==7 else T,'Cn',maxw=w-3.2)
            if i==3 and s in cuts:go(q,x,y,w,13.14,cuts[s])
            x+=w
        q.line(13.,y+13.14,407.,y+13.14,GR,.14)


def batchpage(q,p,g,members,wire,nav):
    begin(q,p,'CUT','一键一份    '+g[0][0]+'   —   '+g[-1][0],
          '根 / 芯按规格解释，双绞对和成品多芯线只计相应电缆。长度单位 mm。预留已含。蓝色线号返回接线页。',nav)
    widths=[33,42,72,17,27,26,100,77]
    assert sum(widths)==394
    head(q,widths,['备料键','起点 / 终点','规格与形式','根芯','长度','预留','说明与备注','关联线号'],13.,38.)
    for j,(k,a,b,n,part,spare,mm,kind,src,note,caution)in enumerate(g):
        h=15.
        y=48.5+h*j
        if j%2==0:q.rect(13,y,394,h,LG)
        x=13.
        primary=(k,a,part,n,mm,spare,note)
        secondary=('',b,kind,'','','',caution)
        for i,(s,t,w)in enumerate(zip(primary,secondary,widths[:-1],strict=True)):
            q.text(x+1.5,y+(5.8 if t else 9.),s,10.15,R if i==0 else BK,'Bold'if i in (0,4)else'Cn',maxw=w-3)
            if t:q.text(x+1.5,y+12.,t,9.4,T,'Cn',maxw=w-3)
            x+=w
        group=sorted(members[k])
        assert len(group)<=8
        ncols=4 if len(group)>6 else min(3,len(group))
        d=widths[-1]/ncols
        for i,k0 in enumerate(group):
            p0=x+d*(i%ncols)
            top=y+(i//ncols)*6.6
            q.text(p0+1.,top+5.7,k0,9.45,B,'Bold',maxw=d-2.)
            go(q,p0,top,d,6.6,wire[k0])
        q.line(13.,y+h,407.,y+h,GR,.15)


def detail(q,p,k,g,nav):
    unused=k=='PARK'
    msg=('留空端子同样可能带电。独立绝缘并做记录。MT1.3 与 MT1.4 按本页，旧版封尾说明停用。'if unused else
         '每一行是一条独立连接关系。列出了实际铜箔、插壳、端子分线和跨柜同点，不跨熔断器、继电器或快换的分离面。')
    begin(q,p,k,FAMILY[k]+'    '+g[0][0]+'   —   '+g[-1][0],msg,nav)
    for n,group in enumerate(group_rows(g,20)):
        x=13.+(201. if unused else 134.)*n
        cols=[41.,152.]if unused else [62.,64.]
        q.tbl(x,38.,cols,['端点','处理']if unused else['网络端 1','网络端 2'],group,
              h=10.5,size=10.,em=(0,),pad=1.65)


def main():
    tag,pages,wire,cuts,members,m8=overview()
    nav={k:min(i for i,name,g in pages if name==k)for k in FAMILY}
    q=Sheet(PDF,'A350    /    Q26 配线与下料','WIRING')
    beginning(q,pages,nav,m8)
    locations=[]
    for p,k,g in pages:
        if k in NAMES:
            linepage(q,p,k,g,tag,cuts,nav)
            for r in g:
                key=r[0];entry=tag.get(key,{})
                locations.append([key,r[1],r[2],r[3],r[4],p,cuts.get(r[4],''),entry.get('页码',''),entry.get('对号','')])
        elif k=='CUT':batchpage(q,p,g,members,wire,nav)
        else:detail(q,p,k,g,nav)
    q.save()
    audit(PDF)
    write(STORE/'PageIndex.csv','线号 域 A端 B端 备料键 接线页 备料页 线签页 对号'.split(),locations)
    with fitz.open(PDF)as doc:
        text=['']+[p.get_text()for p in doc]
        refs={p.xref:p.number+1 for p in doc}
        # Check actual PDF page objects. Named /Fit links may report a
        # 1-based string or a 0-based number depending on the reader.
        dest=[{refs[int(doc.xref_get_key(d['xref'],'Dest')[1][1:].split()[0])]
               for d in p.get_links()}for p in doc]
        links=sum(len(p.get_links())for p in doc)
        for key,_,a,b,item,i,j,_,_ in locations:
            assert all(t in text[i] for t in (key,a,b)),(key,i)
            if j:
                assert j in dest[i-1] and i in dest[j-1]and key in text[j] and item in text[j],(key,i,j)
        assert len(doc)==len(pages)+1
        print(PDF.name,len(doc),'sheets',links,'links')
    with fitz.open(STORE/'A350-Q26-Tags.pdf')as doc:
        for r in tag.values():
            text=doc[int(r['页码'])-1].get_text()
            assert all(text.count(r[key])>=2 for key in ('线号','A端','B端')),r
    bound=[PDF,STORE/'PageIndex.csv',STORE/'TagIndex.csv',STORE/'A350-Q26-Tags.pdf',STORE/'Lookup.json']
    doc=dict(pages=len(pages)+1,links=links,labels=536,wires=len(wire),cuts=len(cuts),nav=nav,
      sha256={p.name:sha(p)for p in bound},sha256_lf={p.relative_to(ROOT).as_posix():digest(p)for p in reference()})
    (STORE/'Wires.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8',newline='\n')


if __name__=='__main__':main()
