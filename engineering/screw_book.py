"""C6 individual fastener maps. Register every image and table row to the same STEP ID."""
from collections import defaultdict,Counter
from pathlib import Path
import json,sys,math,fitz
import numpy as np
from .screw_list import OUT,ROOT,DR,num,sha,rows,write
from .screw_groups import Station,grouped,ORDER
from .screw_packs import drive,from_to,aux,labelno,page,SKIP
from .screw_records import caution
from .screw_order import ACCESS
from .screw_labels import WIDTH,HEIGHT,LABEL,DIR
from .paper import Sheet,U,R,PB,BK,WT,L,G,B,T,V,WR,LG,GR,width,audit
from .b99_book import link

BOOK=OUT/'A350-Drive-Screws.pdf'
TITLE='A350    /    C6    紧固定位册'
FOOT='仅供首件断能试配    /    隔离电、气并泄压，另行承托    /    不含扭矩规范    /    图中尺寸单位 mm'
def jsonfile(p):return json.loads(p.read_bytes())
def unit_label(n):
    def side(v,k):
        if abs(v)<.0001:return ''
        return ('+'if v>0 else'−')+k if abs(abs(v)-1)<.0001 else('+'if v>0 else'−')+f'{abs(v):.3f}'+k
    return ' '.join(x for i,k in enumerate('XYZ')if (x:=side(n[i],k))!='')
def idxpage(k):return 5+(k-1)//28
def start(q,section,title,sub,index=1):
    q.begin(section,title,sub,FOOT,'DR1    /    C6')
    link(q,13,11,45,26,1);link(q,317,10,407,28,index)
def locate(q,b,v,loc):
    x=13;y=47
    box=q.img(DIR/(b.code+'P.png'),x,y,WIDTH,HEIGHT)
    assert np.max(np.abs(np.array(box)-[x,y,WIDTH,HEIGHT]))<.0001
    q.rect(x,y,WIDTH,HEIGHT,'',GR,.18)
    p=np.array(loc['centres'])+[x,y];c=np.array(loc['labels'])+[x,y]
    for j,(spot,mark)in enumerate(zip(p,c),1):
        direction=(mark-spot)/np.linalg.norm(mark-spot)
        tip=spot+direction*(loc['radius']+.15)
        q.line(*tip,*mark,WT,1.1);q.line(*tip,*mark,R,.36)
        q.circle(*tip,.48,R,WT,.19)
        q.circle(*mark,LABEL,R,WT,.45)
        q.text(mark[0],mark[1]+1.34,f'{j:02}',11,WT,'Mono','C')
    q.rect(13,190.7,214,9.6,PB)
    q.text(16,197,'图右    '+unit_label(v['right']),9.45,T,'Bold',maxw=99)
    q.text(122,197,'图上    '+unit_label(v['up']),9.45,T,'Bold',maxw=99)

def badges(q,b,notice):
    x=235;w=172
    q.rect(x,47,w,12.5,BK)
    q.text(x+3.5,55.5,b.sku,13,WT,'Mono')
    q.text(x+77,55.4,b.label,12.8,WT,'Bold','C')
    q.text(x+114,55.3,'× '+str(b.quantity),13,WT,'Bold','C')
    q.text(403.5,55.3,drive(b.first),11.5,WT,'Bold','R',39)
    q.img(DIR/(b.code+'I.png'),x+6,60,160,89)
    q.band(x,150,w,'配套与试装','标签第 '+str(labelno(b))+' 页',color=B)
    q.text(x,163.3,aux(b)or ('本组关联   '+from_to(b)),10.2,BK,'Bold',maxw=w)
    condition='待原厂快换认可图'if b.notice else'试配首件'
    mark='图号    '+('  '.join(b.codes)or '外购件或电路板')
    q.text(x,170.2,mark,9.65,T,'Mono',maxw=113)
    q.text(x+w,170.2,condition,10.2,R if b.notice else V,'Bold','R',54)
    route=ACCESS.get(b.index)
    if b.index==60:route='T21.06 和 .07 的直杆与 M03 名义仅隔 0.0066。先离机把双柱锁在 T21 背面，再合工具盘。'
    if b.index==86:route='H-D1-1 抽钉与锁管名义仅隔 0.0086。直径 9.2 的工具在 H-D1-1、2 均碰 AHLOCK，先松线让开，再固定。'
    if route and b.index not in (31,32,33,34,66,90,91,92,93,94,95,102,106):notice=(notice+' 'if notice else'')+route
    if not notice:
        notice='按图中入口侧放入。记录实测夹厚、旋入和端部退让。确认紧固等级、防松和工具设定后再紧固。'
    q.rect(x,174,w,26,WR if b.notice else LG)
    q.rect(x,174,.85,26,R if b.notice else B)
    q.para(x+4,181.,notice,w-8,10.45,6.1,BK,end=198.)

def summary(t,a):
    fields=[]
    for k in ('tool','head'):
        v=a.get((t.step,k))
        fields.append('待算'if v is None else('挡 '+str(v['contacts'])if int(v['contacts'])else'无'))
    return fields
def item(q,b,v,loc,a):
    title=f'{b.code}     {b.title}'
    start(q,f'{b.sector:02}    /    {b.name}',title,
        b.op+'     ·     从钉头向内看，图中仅显示局部件组。右图沿轴线移出螺钉，仅示意配对关系。',idxpage(b.index))
    q.band(13,36,214,'定位    /    编号对应下表','工具侧    '+unit_label(b.n))
    q.band(235,36,172,'配对    /    局部分解','同袋同料号')
    locate(q,b,v,loc)
    badges(q,b,caution(b))
    cols=[12,39,47,47,19,17,17,17,21,21,46,44,47]
    assert sum(cols)==394
    lines=[]
    for t in b.screws:
        ax=lambda x:'   '.join(f'{t.seat[i]:.2f}'for i in x)
        lines.append([f'{t.item:02}',t.ref,t.start,t.target,t.bore,num(t.grip),num(t.thread),num(t.tail),
                      *summary(t,a),ax((0,1)),num(round(float(t.seat[2]),3)),t.test])
    head=['项','位号','入口实例','接收实例','孔','夹持','入牙','露端','杆 75','抽钉','帽下 X    Y','帽下 Z','位置依据']
    h=min(9.4,65.4/len(lines))
    y=q.tbl(13,203,cols,head,lines,h=h,size=9.35,font='Mono',em=(0,1),pad=1.3,head_h=7.3,
            align=(0,4,5,6,7,8,9,10,11,12))
    if y<263:
        q.text(13,y+8,'螺母连接的入牙栏为螺母高度。杆 75 与抽钉栏为此姿态的受挡实体数，按位号查 Blockers.csv。',9.45,T)
        q.text(407,y+8,'袋号定位    '+b.code+'    /    目录    '+f'{idxpage(b.index):03}',9.5,B,'Bold','R',82)
    if y<249:
        q.line(13,257,407,257,L,.2)
        q.text(13,266,'机号   ___________________      批次与等级   ___________________      紧固依据   ___________________      复核   ___________________',10.1,T)
    if y<235:
        q.text(13,248,'记录位置    /    Record.csv     ·     头下基准在 W01 世界坐标系，未注额定扭矩。装配先后按整站及各子装配工序。',9.5,T)
    link(q,13,280,115,290,2)
    if b.index<111:link(q,370,281,407,290,page(b)+1)

def resources(test=False):
    bags=grouped(Station().run())
    views=jsonfile(DIR/'main.json');labels=jsonfile(DIR/'leaders.json')
    assert len(bags)==len(views)==len(labels)==111
    assert [b.code for b in bags]==[k['bin']for k in views]
    probes={}
    if not test or (OUT/'Probes.csv').is_file():
        probes={(r['step'],r['shape']):r for r in rows(OUT/'Probes.csv')}
        assert len(probes)==1038
    return bags,views,labels,probes
def trial(path,subset):
    q=Sheet(path,TITLE,'CS')
    bags,views,marks,probes=resources(True)
    for i in subset:
        b=bags[i-1];item(q,b,views[i-1],marks[b.code],probes)
    for i in range(q.num+1,120):q.c.bookmarkPage(f'page{i}')
    q.save()
    audit(path)

def cover(q,bags):
    start(q,'使用说明    /    总索引','紧固件分袋与孔位','A350 Drive    ·    一台 C6 整站    ·    T1 在取料位上方 32 mm    ·    仅含整站 STEP 中明确建模的紧固件。')
    q.band(13,38,211,'从标签找到装配孔','C6    /    金属件与尼龙垫')
    q.img('DriveHero.png',13,50,211,126)
    for n,(count,what)in enumerate([(519,'螺钉和穿栓'),(128,'垫圈与螺母'),(111,'分袋'),(51,'采购料号')]):
        x=13+53.5*n
        q.rect(x,181,50.5,25,PB)
        q.text(x+4,194,str(count),21,R,'Mono')
        q.text(x+4,202,what,10.2,T,'Bold')
    q.notice(13,214,211,30,'先核配置，再配实物','整站固定件按 C6 筛选。袋号用于找图，实际装配须按部件与工具进出顺序。快换机体、传感器、真实螺纹和活动线的实物间隙仍待确认。',size=10.8)
    for i,(p,s)in enumerate([(2,'读图与易错点'),(3,'按料号配袋'),(5,'按工位找图')]):
        x=13+71.4*i
        q.rect(x,251,68.2,19,BK if i else R)
        q.text(x+4,263.4,f'{p:02d}',15,WT,'Mono')
        q.text(x+19,263,s,11.4,WT,'Bold')
        link(q,x,251,x+68.2,270,p)
    x=233
    q.band(x,38,174,'分区查找','点击任一行进入首袋')
    for i,(n,ops)in enumerate(ORDER,1):
        bb=[b for b in bags if b.sector==i]
        a,e=bb[0],bb[-1]
        y=49+(i-1)*18
        q.rect(x,y,174,17,LG if i%2 else WT)
        q.text(x+3,y+10.7,f'{i:02}',11.3,R,'Mono')
        q.text(x+15,y+10.7,n,11.1,BK,'Bold',maxw=46)
        q.text(x+66,y+10.6,a.code+' - '+e.code,10.4,T,'Mono')
        q.text(x+127,y+10.7,str(sum(b.quantity for b in bb))+' 颗',10.2,T,'Cn','R')
        q.text(x+171,y+10.7,f'{page(a):03} - {page(e):03}',11,B,'Mono','R')
        link(q,x,y,x+174,y+17,page(a))
    q.line(x,248,407,248,L)
    q.para(x,256,'每张图右上角可回分袋目录。左上角回首页，左下回读图说明，右下进入下一袋。另册 A350-Drive-Bags.pdf 含 8 页可裁切标签。',174,10.25,6.1,T,end=273)

def rules(q,prob):
    start(q,'使用说明    /    装配','读图、分袋与试装记录','先隔离电、气并泄压，独立托住机构、工件和各子装配。确认各外购件、紧固件和工具的实际尺寸与等级。')
    q.band(13,38,190,'怎样读一张定位图','图上序号只在本袋有效')
    if prob:
        tt=[{k for (k,s),r in prob.items()if s==shape and int(r['contacts'])}for shape in ('tool','head')]
        counts=f'杆受挡 {len(tt[0])} 处，抽钉受挡 {len(tt[1])} 处，两项至少一项受挡 {len(set.union(*tt))} 处。'
    else:counts='此处待计算。'
    for j,(name,desc)in enumerate([
        ('01    /    先认入口，再看接收件','左图从钉头看向工件。图右、图上和工具侧均按整站坐标。右图为局部拆分，已隐去部分邻件，线槽盖和滤芯也可隐去。按项号在表中找位号、入口和接收孔。'),
        ('02    /    夹持、入牙和露端','帽下座面到第一牙口为夹持。入牙是名义旋入长度，螺母连接按螺母高度计。三栏相加等于头下长度。真实有效牙、底孔过渡、压紧后垫厚和端部余隙须实测。'),
        ('03    /    位置依据','342 处按图孔，22 处按螺母座面，155 处只比对装配矩阵。后者不能证明实物有该孔、牙型或深度正确。遇到红头标签先等快换认可图，未涉及的件仍需做首件。'),
        ('04    /    杆 75 与抽钉','从头顶外 0.01 开始，杆按内六角外接圆加直径 0.10，外六角按外径 20 的套筒，向外量 75。抽钉按钉头外包圆加直径 0.10，向外量一个头下长度。'),
        ('05    /    挡件只看本姿态',counts+'“挡”后是相交实体数。“无”仅表示探查柱内没有超出阈值的交叠。手柄、反扳手、实际走线及活动路径须单查。'),
        ('06    /    留下首件数据','复制 Record.csv，按机号、袋号与位号记实测、来料等级、防松方式、紧固依据、工具设定和复核结果。扭矩须由设计和供方按真实材料、螺纹、润滑工况确定。')]):
        y=54+36.5*j
        q.text(13,y,name,11.7,BK,'Bold')
        q.para(13,y+7.7,desc,190,10.7,6.2,T,end=y+28)
    x=213
    q.band(x,38,194,'容易混装的部位','点击行看定位图',color=B)
    cases=[
      (4,'W21 上下端','上端 M8×30。下端从 W30-F 底面穿入，用 S005 的 M8×25。'),
      (31,'末轴预装','离机先装 A62Q 再上 A61。D61 临时量具及其四颗螺钉须全部退出。'),
      (34,'M01 快换主盘','仅标轴向范围，待认可图。安装路径、传感器和孔位须另核。'),
      (47,'三组分接','下座预放自锁螺母，头下放平垫。核对分极、压接和防反柱。'),
      (54,'M5×16 工具盘','S054 和 S059 用 12.9 级 ATI 专料。与停放座的 12 颗分开。'),
      (56,'T13 左右垫片','0.35 仅为单侧示例。按 R1 实配后重算入牙和夹指行程。'),
      (67,'C6 压盖','四个 PN3 单独配齐。盒体、盖板和垫片叠好后复测夹持。'),
      (80,'控制盒托盘','四根长钉已替换对应短钉。另核电路板下方焊脚的退让。'),
      (89,'吊夹下盖','10.25 的硬止挡加 0.8 垫圈。分缝中心上方 0.25 为牙口。'),
      (100,'CP01 第七孔','只用外径 12 的 FW6N，避开 C88。其余七处用外径 18 的 FW6。'),
      (105,'EJ3 与 EJ4','成品 M4×32。若用 35 改制，计一次用量并修整螺纹。'),
      (110,'CP02 第五孔','背面先装 CA7。挂装后锁 CP02-5，再装 TE 和相接的气路件。')]
    for i,(k,name,desc)in enumerate(cases):
        y=48.4+i*16.9
        if i%2==0:q.rect(x,y,194,16.8,LG)
        q.text(x+2.2,y+6.4,f'S{k:03}',10.8,R,'Mono')
        q.text(x+21,y+6.35,name,10.5,BK,'Bold')
        q.text(x+191,y+6.35,f'P {k+8:03}',10.2,B,'Mono','R')
        q.text(x+21,y+13,desc,9.8,T,'Cn',maxw=170)
        link(q,x,y,x+194,y+16.8,k+SKIP)
    q.para(x,259,'请按 Places.csv 的 STEP 实例号查 Hits.csv。体交叠超过 0.0001 立方毫米计入。工具从帽侧轴向试探，紧固顺序与完整拆装路径需结合子装配确认。',194,10,5.95,T,end=273)

def picking(q,bags):
    lines=rows(OUT/'Picking.csv')
    assert len(lines)==51
    for j,portion in enumerate((lines[:26],lines[26:]),1):
        start(q,f'配料表    /    {j}   共 2 页','按料号配袋    /    '+str(j),
              '每台 C6 合计 647 件，含 519 颗螺钉与 128 件配套件。袋号后为本料号数量。点击袋号找图，最后两栏供实点和复核。',5)
        rr=[[r[k]for k in ('SKU','采购规格','C6数量','袋数')]+['','','']for r in portion]
        sizes=[42,98,16,16,171,24,27]
        assert sum(sizes)==394
        q.tbl(13,37,sizes,['料号','采购规格','总数','袋数','袋号 × 数量','实发','复核'],rr,h=8.4,size=10.25,font='Mono',em=(0,2),pad=1.8,align=(2,3,5,6))
        for i,r in enumerate(portion):
            s=r['袋号与数量'].split('  ');assert len(s)<=9
            for a,k in enumerate(s):
                n,qty=k.split('×')
                b=bags[int(n[1:])-1]
                assert b.code==n and b.stock[r['SKU']]==int(qty)
                x=13+sum(sizes[:4])+a*19;y=37+8.4*(i+1)
                q.text(x+9.5,y+5.5,k,9.3,B,'Bold','C',17.7)
                link(q,x+.1,y+.1,x+18.9,y+8.3,page(b))
        q.text(13,273,'同规格分不同料号时按各自用途与等级领用。实际包装、备件和损耗另计。',10.1,T)
        q.text(407,273,'分袋目录    /    P 005',10.6,B,'Bold','R')
        link(q,325,266,407,277,5)

def contents(q,bags):
    sizes=[18,17,17,37,30,68,40,28,15,31,56,37]
    assert sum(sizes)==394,sum(sizes)
    for i in range(4):
        bb=bags[i*28:(i+1)*28]
        start(q,f'分袋目录    /    {i+1}   共 4 页',
              f'{bb[0].code}    至    {bb[-1].code}     /     按工位找图',
              '点击任一行到对应图页。标签页为 A350-Drive-Bags.pdf 的页码。工位编号沿用子装配，零件版号和数量按 Drive C6。',3)
        rr=[]
        for b in bb:
            c='待快换图'if b.notice else'首件试配'
            rr.append([b.code,f'{page(b):03}',str(labelno(b)),b.name,b.op,b.title,b.sku,b.label,
                       str(b.quantity),drive(b.first),from_to(b),c])
        q.tbl(13,37,sizes,['袋号','图页','标签页','区域','工位','作业','料号','规格','颗数','工具','入口 > 接收','条件'],
              rr,h=7.9,size=9.8,font='Mono',em=(0,1,8),pad=1.55,align=(0,1,2,7,8,9,11))
        for j,b in enumerate(bb):
            y=37+7.9*(1+j)
            link(q,13,y+.04,407,y+7.84,page(b))
        for j in range(4):
            x=13+59.5*j
            q.text(x,274,bags[28*j].code+'  -  '+bags[min(110,28*j+27)].code,10.8,R if i==j else B,'Mono')
            link(q,x,268,x+51,276,j+5)
        q.text(407,274,'按料号配袋    /    P 003',10.45,B,'Bold','R')
        link(q,330,268,407,276,3)
def first(q,bags,prob):
    cover(q,bags)
    rules(q,prob)
    picking(q,bags)
    contents(q,bags)
    assert q.num==SKIP

def proof(path):
    q=Sheet(path,TITLE,'CS')
    bags,views,marks,probes=resources(True)
    first(q,bags,probes)
    for i in range(q.num+1,120):q.c.bookmarkPage(f'page{i}')
    q.save()
    audit(path)

def validate(path=BOOK):
    assert audit(path)==119
    bags=grouped(Station().run())
    items=rows(OUT/'Places.csv');per={r['袋号']:r for r in rows(OUT/'Bags.csv')}
    picking=rows(OUT/'Picking.csv')
    probes={(r['step'],r['shape']):r for r in rows(OUT/'Probes.csv')}
    assert len(probes)==1038
    hits=0;links=0;pictures=0;textrows=0
    with fitz.open(path)as f:
        assert [p for _,_,p in f.get_toc()]==list(range(1,120))
        for j,p in enumerate(f,1):
            # MuPDF uses string page labels for named internal destinations.
            targets=[int(x['page']) if isinstance(x['page'],str)else x['page']+1 for x in p.get_links()]
            assert all(1<=t<=119 for t in targets)
            links+=len(targets)
            msg=p.get_text()
            assert '待算'not in msg and '待计算'not in msg and 'A350'in msg
            if j<=2:assert len(targets)==(16 if j==1 else 14)
            elif j<=4:
                group=picking[:26]if j==3 else picking[26:]
                assert len(targets)==3+sum(int(k['袋数'])for k in group)
                assert all(r['SKU']in msg for r in group)
                expected=[int(v[1:4])+SKIP for r in group for v in r['袋号与数量'].split('  ')]
                assert targets[2:-1]==expected
            elif j<=8:
                group=bags[(j-5)*28:(j-4)*28]
                assert targets[2:2+len(group)]==[page(b)for b in group]and len(targets)==7+len(group)
                assert all(b.code in msg and b.sku in msg for b in group)
            else:
                b=bags[j-9];r=per[b.code]
                assert targets==[1,idxpage(b.index),2]+([j+1] if j<119 else[])
                assert int(r['图页'])==j and b.code in msg and b.sku in msg and b.label in msg
                assert len(p.get_images())==2
                pictures+=2
                assert len([a for a in items if a['袋号']==b.code])==b.quantity
                for t in b.screws:
                    assert t.ref in msg and t.start in msg and t.target in msg,(j,t.ref,t.start,t.target)
                    hits+=1
                    box=p.search_for(t.ref)
                    assert len(box)>0,(j,t.ref)
                    line=box[-1]
                    y=.5*(line.y0+line.y1)
                    table=' '.join(w[4]for w in p.get_text('words')if abs((w[1]+w[3])/2-y)<3)
                    assert t.ref in table and t.test in table,(j,t.ref,table)
                    tool,head=summary(t,probes)
                    assert tool in table and head in table,(b.code,table,tool,head)
                    textrows+=1
        assert hits==textrows==519
    result=dict(file=path.name,sha256=sha(path),sheets=119,outlines=119,links=links,fastener_rows=textrows,local_views=pictures,
                input_step=jsonfile(OUT/'Inventory.json')['input_step'],locator_bags=len(bags),sheet_mm=[420,297],
                caption='C6 only, nominal access screens, no torque or release authority.')
    (OUT/'Book.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(result)
def run():
    bags,views,marks,probes=resources()
    q=Sheet(BOOK,TITLE,'CS')
    first(q,bags,probes)
    for b,v in zip(bags,views,strict=True):
        assert b.ids==list(v['coverage'])==list(v['exploded'])
        item(q,b,v,marks[b.code],probes)
        assert q.num==page(b)
        if b.index%30==0:print('sheet',q.num,flush=True)
    q.save()
    validate()
if __name__=='__main__':
    if '--check'in sys.argv:validate()
    else:run()
