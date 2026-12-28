"""F99 plates, assembly stack, two complete reverse pin maps and cold fit checks."""
import json
from .flip_rows import MAP, QC, groups, lists
from math import cos,sin,radians

from .paper import Sheet,U,BK,T,WT,LG,PB,V,G,R,L,B,GR,WR,P,fmt,audit,width
from .flip_cam import F,LABELS,HOLES,CORNERS,project,data,read,sha
from .flip_frame import rings,path2,FLAT,CUT,ASSY,segments
from .flip_scale import profile,cross,GOLD,PINK,MINT,INK,shape
from a350.spec import ROOT

BOOK = F/'A350-Flip99.pdf'
CARDS = ROOT/'build/blender/Flip99/cards'
ACCESS = F/'Access'
FNOTE = '单位 mm    /    冷态试装。所有线缆断开，板卡断电。放入加热工序前先取下工装。'
CN = {'S2':'S2','FIO':'FIO1'}
A = json.loads((ASSY/'Checks.json').read_bytes())
M = json.loads((ACCESS/'Checks.json').read_bytes())
BL = json.loads((ASSY/'Blender.json').read_bytes())
POST = {k:{r['焊盘']:r for r in read(ACCESS/k/'Approach.csv')} for k in LABELS}
PAGES = ['使用与备料','加工框板','叠装剖面','S2 单框','双框翻面','S2 背视','FIO1 背视','细部检查','试装记录']
def page(q,i,section,title,sub):
    q.begin(section,title,sub,FNOTE)
    assert q.num==i


def link(q,x,y,w,h,n):
    q.c.linkRect('',f'page{n}',(x*U,(q.H-y-h)*U,(x+w)*U,(q.H-y)*U),relative=0,thickness=0)


def bar(q):
    u=13.
    for n,text in enumerate(PAGES+['S2 逐脚','FIO1 逐脚']):
        num= n+1 if n<10 else 12
        sel=q.num==num or (num in (10,12) and q.num==num+1)
        w=34 if n else 39
        q.rect(u,268,w,8,INK if sel else LG)
        q.text(u+w/2,273.55,text,9.3,WT if sel else B,'Bold','C',w-2)
        link(q,u,268,w,8,num)
        u+=w+1.5


def image(q,name,x,y,w,h):
    q.img(CARDS/(name+'.png'),x,y,w,h)


def note(q,x,y,w,k,t,desc,co=V):
    q.rect(x,y,12,10,co)
    q.text(x+6,y+7.15,k,13,WT,'Mono','C')
    q.text(x+16,y+6.8,t,12,co,'Bold',maxw=w-17)
    q.para(x+16,y+14,desc,w-17,10.4,5.75,T,end=y+26.5)


def front(q):
    page(q,1,'01    /    共用装配工装','Flip99    /    让两块板都能翻面检查',
         '适配 RoboBridge-G4 S2 主控板与 A350-FIO1 接口板。每次装入一块。四个孔借用原板安装孔，板上不增加孔位。')
    image(q,'Kit',13,37,216,144)
    q.text(13,187,'分解图    /    正面朝上，浅色垫圈分列 PCB 两面。实物按第 3 页叠装。',9.8,T)
    x=237
    q.band(x,37,170,'一套 34 件，两种装法','F99    /    试制版',R)
    q.text(x,58,'138 × 138 × 55.8',23,BK,'Mono')
    q.text(x+170,58,'双框外包络   /   mm',10,T,'Cn','R')
    note(q,x,66,170,'01','先试单框','只装下框和短柱。用上框的四颗螺钉从正面轻压垫圈。先核板角、手指空间和元件方向。')
    note(q,x,96,170,'02','再装长柱和上框','长柱的外牙向下。换柱时托住板，保留两片垫圈。不要用柱子强行校平翘板。')
    note(q,x,126,170,'03','固定好松件再翻面','拔掉线缆，检查插装件不会脱出。手持两框抬离桌面，绕南北方向翻转。两面都让脚垫落在平整台面。')
    q.notice(x,157,170,29,'先拿空板或等厚样片试装',
             '成形件、螺纹、脚垫和真实焊具仍需实测。使用防静电工作台，支架不提供带电防护。',size=10.1)
    rows=read(ASSY/'Parts.csv')
    assert sum(int(r['双框总用量']) for r in rows)==34 and sum(int(r['单框借用量']) for r in rows)==25
    q.tbl(13,193,[28,65,21,21,73,104,68,14],['图号','零件','单框','双框','参考件','名义尺寸','装配位置','核'],
          [(r['图号'],r['名称'],r['单框借用量'],r['双框总用量'],r['参考件'],r['规格_mm'],p,'')for r,p in zip(rows,
           ('两件同图，外侧贴脚垫','PCB 背面 / 贯穿内牙','PCB 正面 / 外牙朝下','板上、下各四片','先压板，后移至框外','每框外侧各四枚'))],
          h=9.65,size=10.3,box=True,em=(0,3),align=(2,3,7))
    bar(q)


def arrow(q,x,y,a,co=B,l=2.2):
    t=radians(a)
    u,v=l*cos(t),l*sin(t)
    q.lines([(x,y),(x-u+.2*v,y-v-.2*u),(x-u-.2*v,y-v+.2*u)],'',.05,True,co)


def dim(q,x,y,X,Y,label,v=False):
    co=B
    q.line(x,y,X,Y,co,.17)
    arrow(q,x,y,270 if v else 180)
    arrow(q,X,Y,90 if v else 0)
    x0,y0=(x+X)/2,(y+Y)/2
    w=width(label,10.4,'Mono')+3
    if v:
        q.rect(x0-2.3,y0-w/2,4.6,w,WT)
        q.text(x0+1.25,y0,label,10.4,co,'Mono','C',rot=90)
    else:
        q.rect(x0-w/2,y0-2.3,w,4.6,WT)
        q.text(x0,y0+1.25,label,10.4,co,'Mono','C')


def fab(q):
    page(q,2,'02    /    F99-01    ×    2','开窗框板    /    两件共用一张图',
         '框板俯视。所有给定尺寸均为成品名义值。左下外缘理论交点为原点，X 向右，Y 向上。以 Frame 目录的毫米制矢量轮廓加工。')
    x0,y0,k=34.,245.,1.39
    def xy(x,y):
        return x0+k*x,y0-k*y
    x1,y1=xy(138,138)
    profile(q,xy,outer=INK,bg=PB,sw=.36)
    rows=read(CUT/'Stations.csv')
    for r in rows:
        a,b=xy(float(r['孔心X']),float(r['孔心Y']))
        q.circle(a,b,k*1.8,WT,INK,.3)
        cross(q,a,b,6.3,B)
        q.text(a+(10 if a<120 else -10),b+1.2,r['角位'],9.5,T,'Mono','C')
    for x in (x0,x1):
        q.line(x,y1+11,x,40,B,.14)
    dim(q,x0,42,x1,42,'138')
    for y in (y0,y1):
        q.line(20,y,x0+11,y,B,.14)
    dim(q,22,y1,22,y0,'138',True)
    sw,ne=xy(23.1,23.1),xy(114.9,114.9)
    for x in (sw[0],ne[0]):
        q.line(x,sw[1]+4,x,262,B,.14)
    for y in (sw[1],ne[1]):
        q.line(ne[0]+5,y,241,y,B,.14)
    dim(q,sw[0],259,ne[0],259,'91.8')
    dim(q,238,ne[1],238,sw[1],'91.8',True)
    q.line(x0,y0-10,x0,262,B,.14)
    dim(q,x0,259,sw[0],259,'23.1')
    q.line(x1-10,y0,241,y0,B,.14)
    dim(q,238,sw[1],238,y0,'23.1',True)
    dim(q,*xy(14,60),*xy(124,60),'110')
    dim(q,*xy(40,124),*xy(40,14),'110',True)
    dim(q,*xy(0,69),*xy(14,69),'14')
    q.text(*xy(69,85),'F99-01',18,INK,'Mono','C')
    q.text(*xy(69,79),'4 × Ø3.6   通孔',11,R,'Bold','C')
    q.text(*xy(69,73),'中心距 91.8 × 91.8',9.7,T,'Cn','C')
    q.text(*xy(69,35),'板厚 3.0    /    窗口四角有耳',10.2,INK,'Bold','C')
    q.text(*xy(69,30),'四边等宽，图示比例仅供阅读',9.3,T,'Cn','C')
    q.text(88,63,'4 × R10',10,INK,'Bold')
    tip=xy(2.928932,135.071068)
    q.lines([tip,(52,62),(85,62)],INK,.21)
    q.circle(*tip,.65,INK)
    q.band(250,38,157,'东北角    /    其余三角绕中心复制','局部放大',V)
    def detail(p):
        return 322+3.75*(p[0]-45.9),87-3.75*(p[1]-45.9)
    arc=list(segments(rings(True)))
    from .flip_frame import at
    coords=[(detail(arc[0][0])[0],106)]
    for a,b,c,r,t in arc[:5]:
        coords.extend([detail(at(a,c,r,t*i/70))for i in range(70)] if c else [detail(a)])
    coords.extend([detail(arc[4][1]),(300,detail(arc[4][1])[1])])
    q.lines([(366,106),*coords,(300,49),(366,49)],'',.2,True,PB)
    q.lines(coords,INK,.38)
    q.circle(322,87,1.8*3.75,WT,INK,.35)
    cross(q,322,87,11)
    for j,lab,x,y in ((4,'8 × R2.5',255,66),(2,'4 × R3.4',255,98),(0,'4 × Ø3.6',381,68)):
        a,b,c,r,t=arc[j]
        start=detail(at(a,c,r,t*.5)) if j else (322+6.75*.707,87-6.75*.707)
        end=(x+23 if j else x-3,y-1)
        mid=[(296,65)] if j==4 else ([(296,97)] if j else [(345,67)])
        q.lines([start,*mid,end],V,.22)
        q.circle(*start,.57,V)
        q.text(x,y,lab,10.1,V,'Bold')
    q.text(250,119,'耳弧与通孔同心。两条 45° 直段分别与 R2.5 和 R3.4 相切。',9.8,T,maxw=157)
    q.tbl(250,125,[20,32,32,36,37],['孔','X','Y','贴垫 X','贴垫 Y'],
          [(r['角位'],r['孔心X'],r['孔心Y'],r['外面脚垫X'],r['外面脚垫Y']) for r in rows],
          h=8.15,size=10.2,font='Mono',em=(0,))
    q.band(250,172,157,'首件加工建议','尺寸以表面处理后为准',R)
    q.para(250,187,'采用 6061-T6 铝板，两面去毛刺。建议深红阳极氧化，金色字另作转印。脚垫定位圆和 Mark 目录中的图形均不切割。',157,10.4,5.65,T,end=202)
    q.para(250,207,'建议板厚 3.00 ±0.10，孔径 3.60 至 3.70，孔心相对理论中心的径向偏差不超过 0.10。其余轮廓偏差控制在 ±0.15 内。平放不翘动。',157,10.4,5.65,T,end=223)
    q.notice(250,229,157,32,'最窄名义孔边为 1.60，保留完整耳部',
             '优先用小直径铣刀精加工内圆角。先试一件与四根隔离柱自由对孔，再配第二件。图示公差为试制目标，需与加工方确认。',size=9.9)
    bar(q)


def section(q,x,full):
    k=3.32
    y=lambda z:182-z*k
    def block(lo,hi,diam,bg,edge=INK):
        q.rect(x-diam*k/2,y(hi),diam*k,k*(hi-lo),bg,edge,.18)
    def call(z,text,n=None,co=INK):
        v=y(z)
        w=y(n) if n is not None else v
        q.lines([(x+5,v),(x+23,w),(x+28,w)],co,.16)
        q.circle(x+5,v,.38,co)
        q.text(x+30,w+1.2,text,9.5,co,'Bold',maxw=59)
    block(-15.5,-12.5,11,R)
    block(-15.5,-12.5,3.6,WT)
    block(-12.5,-.5,5.5,GOLD)
    block(-12.5,-.5,3,WT)
    block(-17.15,-15.5,5.7,'B9C8CE')
    block(-15.5,-7.5,3,'B9C8CE')
    block(0,1.6,11,V)
    block(0,1.6,3.2,WT)
    for a in (-.5,1.6):
        block(a,a+.5,6,'DFE4EE')
        block(a,a+.5,3.2,WT)
    if full:
        block(27.1,30.1,11,R)
        block(27.1,30.1,3.6,WT)
        block(2.1,27.1,5.5,GOLD)
        block(-3.9,2.1,3,GOLD)
        block(20.1,27.1,3,WT)
        block(22.1,30.1,3,'B9C8CE')
        block(30.1,31.75,5.7,'B9C8CE')
        dim(q,x-24,y(27.1),x-24,y(2.1),'25',True)
        call(30.9,'上螺钉  M3 × 8',31.6)
        call(28.6,'上框  3.0',28.5,R)
        call(24.6,'旋入 5.0',24.9,B)
        call(21.1,'余 2.0',21.2,R)
        call(13.5,'25 柱    /    外牙向下',13.5,G)
        call(-2.2,'外牙旋入 3.4',-3.7,B)
        call(-5.7,'余 3.6',-6.8,R)
    else:
        block(-5.9,2.1,3,'B9C8CE')
        block(2.1,3.75,5.7,'B9C8CE')
        call(2.94,'借上螺钉  M3 × 8',7.9)
        call(-3.2,'压板螺钉旋入 5.4',-4.1,B)
        call(-6.7,'余 1.6',-7,R)
    q.line(x,y(32 if full else 6),x,y(-19),T,.16,(3,1,.5,1))
    dim(q,x-24,y(-.5),x-24,y(-12.5),'12',True)
    call(1.85,'正面垫圈  0.5',4)
    call(.8,'PCB  1.6',1.4,V)
    call(-.25,'背面垫圈  0.5',-1.25)
    call(-10,'下螺钉旋入 5.0',-10.1,B)
    call(-14,'底框  3.0',-14,R)
    call(-16.25,'下螺钉  M3 × 8',-17.5)


def stack(q):
    page(q,3,'03    /    轴向尺寸','每个角都用两片垫圈    /    两个阶段共用螺钉',
         '沿任一安装孔轴线剖开。以 PCB 背面为 Z = 0，正面为 Z = 1.6。示意图只表示名义占位，省略螺牙、倒角、脚垫和螺钉圆弧。')
    q.band(13,38,117,'A    /    单框','25 件',R)
    q.band(137,38,117,'B    /    双框','34 件',R)
    q.band(263,38,144,'按顺序装入','四角受力均匀',V)
    section(q,44,False)
    section(q,168,True)
    q.notice(13,54,117,47,'单框先把正面空出来',
             '从上面装入四颗 M3 × 8 试夹。螺钉直接压在正面垫圈上。下方 12 柱的两端共用一个贯穿内孔，先验两颗螺钉都能落座。',size=10.2)
    q.notice(13,107,117,36,'换成双框时',
             '托住下框和板，逐角取下压板螺钉，逐角换上 25 柱。保留垫圈，再装顶框。',co=V,bg=LG,size=10.2)
    q.text(13,258,'12 柱两端名义间隙为 12 − 5 − 5.4 = 1.6。',10,T)
    q.text(137,258,'12 柱两端名义间隙为 12 − 5 − 3.4 = 3.6。',10,T)
    for i,(t,d) in enumerate((
        ('底框朝外一面贴脚垫','从外侧穿入 M3 × 8，内侧装双内牙短柱。先保持可微调。'),
        ('背面放垫圈，落板','托住板的边缘，让四孔自然对齐。检查垫圈不压焊锡、引脚或附近元件。'),
        ('正面放垫圈，装压板螺钉','对角逐次贴合。先走完单框检查，再拆压板螺钉。禁止借螺纹硬拉板孔对正。'),
        ('改长柱，装上框','6 mm 外牙穿过两垫圈和 PCB，共穿过 2.6。内牙端向上，长柱贴合后再放上框和螺钉。'))):
        note(q,263,52+i*29,144,f'{i+1:02d}',t,d)
    q.tbl(263,173,[22,46,33,43],['阶段','旋入位置','旋入量','共孔或盲孔余量'],
          [('A','下螺钉 / 12 柱','5.0','共余 1.6'),('A','压板钉 / 12 柱','5.4','同上'),
           ('B','下螺钉 / 12 柱','5.0','共余 3.6'),('B','外牙 / 12 柱','3.4','同上'),
           ('B','上螺钉 / 25 柱','5.0','余 2.0')],h=8.3,size=9.9,em=(0,2))
    q.notice(263,230,144,32,'名义旋入量与有效啮合长度有差别',
             '螺纹起止、垫圈压缩和板厚偏差都会改变结果。用实际螺钉和柱空配，排除顶底和互顶。未给紧固扭矩。',size=9.8)
    bar(q)


def low(q):
    page(q,4,'04    /    A  单框','S2    /    先留出两个板角的操作空间',
         '从正面看，北边在上。下图放大图采用 Blender 装配模型。右侧表中的数值只比较工装与理想垂直量规。')
    image(q,'Low',13,37,197,131.3)
    for i,(pic,name) in enumerate([('C65','西南    /    C65.1'),('J7','东北    /    J7.5')]):
        x=215+i*98
        image(q,pic,x,37,94,62.67)
        q.text(x,107,name,11,V,'Bold')
    q.text(13,176,'单框朝上    /    图中省略后装的直插件。角上仍有螺钉和垫圈。',9.6,T)
    rows=[r for r in read(ACCESS/'S2/Pads.csv') if float(r['双框直上余量_mm'])<.1]
    assert len(rows)==5
    q.tbl(215,114,[32,32,32,32,32,32],['位置','网络','正面 X','正面 Y','双框余量','单框余量'],
          [(r['位号']+'.'+r['针'] if r['位号'] else r['针'],r['网络'],r['正视X'],r['正视Y'],
            r['双框直上余量_mm'],r['工装余量_mm']) for r in rows],
          h=8.6,size=10.5,font='Mono',em=(0,4))
    q.text(215,176,'负值表示量规会碰支架。@5 和 @6 是独立开窗，不在装件清单内。',9.6,T)
    note(q,13,186,193,'01','西南检查 C65.1    /    5VS','电容一脚中心距板左边 7.35、下边 6.75。先核对实际工具能否绕开压板螺钉和相邻贴片。')
    note(q,13,218,193,'02','东北检查 J7.5    /    GND','J7 是三针 UART2 座，4、5 号均为接地固定焊脚。双框下 4 号脚余量也仅 0.00468，视同无余量。两脚均按单框复核。')
    q.notice(215,186,192,31,'量规范围',
             '仅对头部直径 1、长 3，后段直径 5、延伸至 45 的理想直杆与工装作比较。该项未判断已装元器件、真实焊具或人的手。',co=V,bg=LG)
    q.notice(215,223,192,38,'高温工序另做支承',
             '热风、加热台或整板回流前先卸下本工装。J6 兼有贴片脚和四个长槽，U10 为底部焊盘封装。分别按原厂工艺核查焊点，不凭正面外观判断底部接合。')
    q.text(13,257,'定位册    /    A350-Flip99-Populate.pdf      先查位号，再核芯片方向。',9.8,B,'Bold')
    bar(q)


def turn(q):
    page(q,5,'05    /    B  双框','双框    /    离开台面再换方向',
         '双手同时扶住两框。下图为动画关键状态，图中省略手部和工作台上的临时支承。每次只装一块板。')
    for i,(pic,top,txt) in enumerate((
        ('S2','01    固定','逐件确认没有未固定的插座、垫圈和管脚。'),
        ('Lift','02    抬起','绕南北向轴翻面，左右交换，北端保持不变。'),
        ('RearS','03    落下','让脚垫先接触平面，确认没有压到元器件。'))):
        x=13+133*i
        image(q,pic,x,37,128,85.3)
        q.text(x,130,top,12,V,'Bold')
        q.text(x,137,txt,9.9,T,maxw=128)
    image(q,'FIO',13,145,121.5,81)
    image(q,'RearF',139,145,121.5,81)
    q.text(13,233,'FIO1    /    先在正面核插座和 MOSFET 的方向。',9.6,T)
    q.text(139,233,'FIO1    /    翻面后北排从左至右为 J8 至 J1。',9.6,T)
    q.notice(13,241,247.5,20,'模型只演示翻面动作','动画先抬高 58，再旋转 180°。按外包络计算，转动时离平面最少约 11.47。实际操作另留手部空间。',co=V,bg=LG,size=9.6)
    q.band(268,145,139,'平放与试转分开核对','名义间隙',R)
    q.tbl(268,157,[71,34,34],['静态项目','S2','FIO1'],
          [('已装件至角柱最小水平距','0.953','0.673'),('最靠近框板的元件投影','0.728','0.448'),
           ('翻面后元件至台面','19.9','11.4'),('支架脚垫比螺钉头高','3.45','3.45')],h=9.4,size=10,em=(0,))
    q.notice(268,211,139,50,'停止条件',
             '脚垫松动、螺钉先碰桌、板角翘起、松件能脱落，或翻面时插座受力，都要先卸板排查。\n模型未计实际焊锡、线缆、胶层压缩和装配偏斜。',size=10.2)
    bar(q)


def labelpos(key,ref,ps):
    x=99-sum(p.x for p in ps)/len(ps)
    y=sum(p.y for p in ps)/len(ps)
    if key=='S2':
        if ref=='J6':
            return x,y
        if ref in ('J25','J26'):
            return x,92.35
        if y<14:
            return x,6.4
        return (10.5 if x<50 else 89.6),y
    if ref.startswith('U'):
        return x,y
    if ref.startswith('Q'):
        return x,17.45
    n=int(ref[1:])
    if ref=='C3':
        return 8.,20.
    if n<9:
        return x,88.8
    if n==9:
        return 83.7,y
    if n<12:
        return x,48.4
    return x,8.2


def map_page(q,key):
    name=CN[key]
    d=data(key)
    seq=groups(key)
    check_pages={p.ref:QC[key]+i//2 for i,band in enumerate(lists(key)) for p in band}
    page(q,MAP[key],f'{name}    /    {len(seq)} 个位号    /    {len(d.holes)} 脚',name+'    /    背面看通孔编号',
         '北边保持在上。左图是背面编号示意，孔标放大。右表从首个通孔按脚号递增列出网络，X、Y 是首孔的背视坐标。蓝色核查页码可直接跳转。')
    z=2.12
    left,base=14,251
    def xy(x,y):
        return left+z*x,base-z*y
    q.rect(left,base-99*z,99*z,99*z,LG,INK,.28)
    for i in range(10,99,10):
        q.line(*xy(i,0),*xy(i,99),GR,.1)
        q.line(*xy(0,i),*xy(99,i),GR,.1)
        q.text(xy(i,0)[0],base+4,i,7.2,T,'Mono','C')
    for i,site in enumerate(HOLES):
        x,y=xy(*project(site,'Bottom'))
        q.circle(x,y,1.6*z,WT,L,.2)
        cross(q,x,y,1.35,L)
    for p in d.pads.values():
        if p.face=='Bottom':
            shape(q,p.rear,lambda u,v:xy(99-u,v),'CAD5D6')
    rows=[]
    labels=[]
    markers=[]
    for group,ref,ps in seq:
        first=ps[0]
        nums='13-16' if first.slot else f'1-{len(ps)}'
        names='  '.join(p.net for p in ps)
        rows.append((group,ref,nums,names,fmt(99-first.x),fmt(first.y),''))
        x,y=xy(*labelpos(key,ref,ps))
        labels.append((x,y,ref))
        for p in ps:
            px,py=xy(*project(p.site,'Bottom'))
            markers.append((px,py,p.id))
            q.circle(px,py,1.77,R if p.pin=='1' else G if p.slot else V)
            q.text(px,py+.87,p.pin,7.6 if not p.slot else 6.7,WT,'Mono','C')
    for x,y,ref in labels:
        assert min(max(abs(x-px)-4.54,abs(y-py)-2.22)for px,py,_ in markers)>1.7,ref
        q.rect(x-4.54,y-2.22,9.08,4.44,INK)
        q.text(x,y+1.06,ref,9,WT,'Mono','C')
        link(q,x-4.54,y-2.22,9.08,4.44,check_pages[ref])
    q.text(left,262,'红色为 1 脚。' + ('金色为 J6 的四个固定槽，浅灰块为背面电阻焊盘。' if key=='S2'
                                else 'U1 至 U8 和 U10 至 U13 的 1 脚位于背视左上。'),9,T)
    x=231
    cols=[15,15,16,74,19,19,18]
    h=7.85 if key=='S2' else 6.2
    y=q.tbl(x,39,cols,['位置','位号','脚号','网络    /    按脚号递增','首 X','首 Y','核查'],rows,h=h,
            size=9.5 if key=='S2' else 9.15,font='Mono',align=(6,),em=(1,),pad=1.25)
    for i,(_,ref,_) in enumerate(seq):
        n=check_pages[ref]
        yy=39+h*(i+1)
        q.text(398,yy+h/2+1.1,f'F99 {n}',9.15,B,'Mono','C')
        link(q,388,yy,19,h,n)
    if key=='S2':
        q.notice(x,y+6,176,260-y-6,'从右往左读南侧插座',
                 '背视右侧为 X 轴，左侧为 A 轴。J31 到 J63 各排的 1 脚都在该排右端。J6 的 1 至 12 脚在正面，本页只标出 13 至 16 脚。',co=V,bg=LG,size=9.8)
    else:
        q.text(x,261,'J9 背视 1 脚在上。0VF、GND 和 RET1 至 RET4 按原图分开核查。',9.15,T)
    bar(q)


def details(q):
    page(q,8,'08    /    对照细部','四个长槽与三只管脚    /    先认方向，再看间隙',
         '从背面看。红色表示 1 脚。青色箭头由理想触点指向假想手柄在板面上的投影，图示箭头长度不代表路径。')
    for i,(pic,key,ref,head) in enumerate((
        ('Slot','S2','J6','S2    /    J6 屏蔽脚'),
        ('Q1','FIO','Q1','FIO1    /    Q1  功率管'))):
        x=13+200*i
        q.band(x,38,194,head,'从背面看    /    北向上',R if i==0 else V)
        image(q,pic,x,50,96,64)
        q.rect(x+99,50,95,64,LG)
        d=data(key)
        pts=next(ps for g,r,ps in groups(key) if ref==r)
        xx,yy=(30.,94.8) if not i else (87.25,13.)
        def xy(u,v):
            return x+146.5+(u-xx)*7.65,82-(v-yy)*7.65
        line=[]
        for p in pts:
            v=POST[key][p.id]
            shape(q,d.copper['Bottom'][p.site],lambda a,b:xy(99-a,b),GOLD,G,.12)
            shape(q,p.bore(),lambda a,b:xy(99-a,b),WT,INK,.17)
            u,z=xy(99-p.x,p.y)
            q.text(u,z+1.1,p.pin,9.5,R if p.pin=='1' else INK,'Mono','C',maxw=4.2)
            a=radians(float(v['朝手柄方位_deg']))
            X,Y=xy(float(v['触点背视X']),float(v['触点背视Y']))
            L=6.7
            end=(X+L*cos(a),Y-L*sin(a))
            q.circle(X,Y,.765,V)
            q.line(X,Y,*end,V,.35)
            arrow(q,*end,-float(v['朝手柄方位_deg']),V)
            line.append((p.id,p.net,fmt(99-p.x),fmt(p.y),fmt(p.drill),fmt(p.slot) if p.slot else '圆孔',v['朝手柄方位_deg']))
        q.text(x,120,'Blender 局部视图',9.2,T)
        q.text(x+99,120,'正投影    /    按铜面与孔位绘制',9.2,T)
        q.tbl(x,125,[26,31,27,27,26,28,29],['焊脚','网络','背 X','背 Y','孔宽','总长','方位 °'],line,
              h=8.35,size=10.15,em=(0,),font='Mono')
    q.text(13,173,'四脚均接地。另有两只 Ø0.6 非金属定位孔，不焊。',9.8,T)
    q.text(213,173,'背面从右往左依次为 GATE1、RET1、0VF。按实物核印字和背板方向。',9.8,T)
    q.notice(13,182,194,31,'J6 是最紧的位置',
             '理想触点距可用铜边余 0.018，距引脚等障碍余 0.028。两项均小于常见的手动定位误差。先拿实际连接器、样板和工具试走，不能据此判断能焊。',size=10.1)
    q.notice(213,182,194,31,'核 Q1 至 Q4 的脚距与高度',
             '图中脚位来自 CAM，管脚露出长度未按实物测量。背面放平前先验正面最高点和脚垫高度。外壳、金属背板和引脚应与周围零件保持间隔。',size=10.1,co=V,bg=LG)
    image(q,'Edge',13,217,68,45.33)
    q.text(86,227,'FIO1    /    翻面平放',11,V,'Bold')
    q.para(86,236,'模型中的板底离台 35.2，最高元件达到 Z = 23.8，名义间隙为 11.4。检查时包含实际突起、焊脚、胶和板翘。',118,10,5.6,T,end=259)
    q.text(213,225,'逐脚记录中的方位怎么读',11,V,'Bold')
    q.para(213,234,'从背面看，手柄在触点右侧为 0°，上侧为 90°，左侧为 180°。轴线离法线 24°。表中 X、Y 为孔心，箭头的起点是环形焊盘上的试探点。两者分别列在 Pads.csv 和 Approach.csv 中。',194,10.1,5.7,T,end=258)
    bar(q)


def record(q):
    page(q,9,'09    /    每套工装单独留存','首件试装记录    /    空表',
         '记录实测值或故障现象。留空表示未测。图纸数值仅作对照，不能在实测栏内预填。紧固、静电和热工艺由现场另行确认。')
    for i,word in enumerate(('工装编号','PCB 版本','板卡序号','日期','操作者')):
        x=13+i*79.5
        q.text(x,45,word,10.7,T,'Bold')
        q.line(x+23,46,x+74,46,L,.2)
    rows=[
        ('01','框板外形与厚度','138 × 138 × 3','上下框平放，去毛刺，四角无翘动'),
        ('02','四孔和孔距','Ø3.6  /  91.8','同一组柱能对准两件，不硬拉对齐'),
        ('03','实际 PCB','99 × 99 × 1.6','四个 Ø3.2 孔，邻近无焊锡堆积'),
        ('04','上下脚垫','Ø11.2  /  5.1','外侧共八个，螺钉头不先接触台面'),
        ('05','短柱与长柱','12  /  25  /  对边 5.5','通牙贯穿、外牙 6、内牙 7，逐一空配'),
        ('06','两片 PN3','每孔 0.5 × 2','垫圈贴合，无压件、移位或明显压缩'),
        ('07','单框内孔','中央空隙 1.6','两颗螺钉不互顶，PCB 未被拉弯'),
        ('08','双框螺纹','中央 3.6  /  上端 2.0','柱肩和螺钉头均可贴合，松件已清点'),
        ('09','角柱至元件','S2  0.953  /  FIO1  0.673','核实际角柱外形和四周元件'),
        ('10','单框直杆','S2  C65.1  /  J7.4、5','实物工具冷态试走，检查相邻器件'),
        ('11','背面露脚','计算时取不超过 10','以最长一脚为准，超出时需重查空间'),
        ('12','试转前','所有线缆断开','检查状态、线束、垫圈和临时固定'),
        ('13','翻面后离台','S2  19.9  /  FIO1  11.4','含真实焊点、管脚、相邻突起和脚垫压缩'),
        ('14','背面窄位','S2  J6  /  FIO1  Q1','按第 8 页核脚号，实际量规逐脚复测')]
    q.tbl(13,53,[17,46,64,105,59,60,25,18],
          ['号','检查位置','名义值或位置','试装要点','实测 A','实测 B','复核人','核'],
          [(*v,'','','','')for v in rows],h=11.28,size=10.3,box=True,em=(0,1))
    q.text(13,232,'异常位置与处理',10.7,V,'Bold')
    q.line(48,233,407,233,L)
    q.line(13,246,407,246,L)
    q.text(13,258,'复测日期',10.5,V,'Bold')
    q.line(35,259,119,259,L)
    q.text(130,258,'复测结果与记录编号',10.5,V,'Bold')
    q.line(168,259,407,259,L)
    bar(q)


def audit_sheet(q,key,side):
    seq=lists(key)
    cards=seq[side*2:side*2+2]
    title=CN[key]+'    /    背面逐脚核对    '+str(side+1)+'  ·  2'
    count=sum(map(len,cards))
    page(q,QC[key]+side,f'背视图见第 {MAP[key]} 页    /    本页 {count} 脚',title,
         'X、Y 为背面所见孔心。孔栏为直径或槽宽 × 总长。方位从背面向右起，逆时针读至手柄。箭头只表示这个方位，计算轴线离垂直 24°。')
    for i,ps in enumerate(cards):
        x=13+i*200
        h=9.35 if key=='S2' else 7.1
        rows=[]
        for p in ps:
            r=POST[key][p.id]
            assert r['网络']==p.net and float(r['离垂直_deg'])==24
            hole=fmt(p.drill)+('×'+fmt(p.slot) if p.slot else '')
            rows.append([p.id,p.net,fmt(99-p.x),fmt(p.y),hole,r['朝手柄方位_deg'],'',
                         fmt(float(r['触点边距_mm']),3),fmt(float(r['空间余量_mm']),3),''])
        cols=[23,25,21,21,22,18,10,21,21,12]
        q.tbl(x,39,cols,['编号','网络','X','Y','孔','方位 °','向','边余','障余','核'],rows,h=h,
              size=9.6 if key=='S2' else 9.2,em=(0,),font='Mono',pad=1.25,box=True)
        for j,p in enumerate(ps):
            cy=39+(j+1.5)*h
            cx=x+135
            a=float(POST[key][p.id]['朝手柄方位_deg'])
            u,v=2.18*cos(radians(a)),2.18*sin(radians(a))
            q.line(cx-u,cy+v,cx+u,cy-v,V,.32)
            arrow(q,cx+u,cy-v,-a,V,1.8)
            link(q,x,cy-h*.5,23,h,MAP[key])
            if j and ps[j-1].ref!=p.ref:
                q.line(x,cy-h*.5,x+194,cy-h*.5,L,.16)
    q.text(13,255,'边余扣除了触点半径，障余为到引脚和周围障碍的最小余量。计算均额外扣除 0.002。假设所有露脚不超过 10，模型未包含热变形和手柄 45 以上部分。',9.45,T,maxw=390)
    q.text(13,262,'小于 0.1 的计算余量尤其需要实物核查。箭头只辅助冷态试探，不能据此确定焊接工具、工艺和强度。点红色编号返回背面图。',9.45,R,'Bold')
    for pos,n,desc in [(351,QC[key],'第 1 张'),(381,QC[key]+1,'第 2 张')]:
        q.text(pos,262,desc,9.6,B,'Bold')
        link(q,pos,257,24,6,n)
    bar(q)


def build():
    for p,h in A['artifacts'].items():
        assert sha(F/p)==h
    assert BL['sha256']==sha(ROOT/'blender/A350-Flip99.blend')
    for key in LABELS:
        d=data(key)
        assert d.source==M['boards'][key]['source']
        c=M['boards'][key]['clearance']
        assert c['through_access']==len(POST[key])
        assert c['mounted_min_to_table']==(19.9 if key=='S2' else 11.4)
    q=Sheet(BOOK,'A350    /    双面装配和核对','F99')
    front(q)
    fab(q)
    stack(q)
    low(q)
    turn(q)
    for key in LABELS:
        map_page(q,key)
    details(q)
    record(q)
    for key in LABELS:
        for i in range(2):
            audit_sheet(q,key,i)
    q.save()
    assert audit(q.path)==13


if __name__=='__main__':
    build()
