"""Illustrated shop cards and register for the installed Drive wiring.
    python -m engineering.pin_book
All graphics are vector projections of the two actual PCB pad lists / case
transforms, or symbolic connector and cable drawings. No live equipment.
"""
from collections import defaultdict,Counter
import json,csv,hashlib,re
import fitz
from a350.plug import Kit,OUT,DR,BUNDLES,CARDS,PAGES,TARGET,LIMITS,ROOT,leaf,rowno,xy,ns
from .paper import Sheet,U,R,PB,BK,WT,L,G,B,T,V,WR,LG,GR,OR,P,width,audit,read,fmt
from .b99_book import link

BOOK=OUT/'A350-Drive-Pins.pdf'
CARD=OUT/'A350-Tray.pdf'
FOOT='断能查线    /    单位 mm    /    隔离电气和气源、泄压，另行承托    /    仅用于核对图号、端点与排布'
HUE={'红':'BE3240','黑':'212630','橙':'DF7330','黄':'EBBC38','蓝':'2878B0','棕':'88523C','白':'FFFFFF','灰':'979B9C','绿':'148456','粉':'E891B0'}
DIRS={'上':(0,-1),'下':(0,1),'左':(-1,0),'右':(1,0)}
def save(name,header,rows):
    with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header)
        for r in rows:
            if len(r)!=len(header):raise ValueError(r)
            w.writerow(r)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def start(q,title,sub,banner):
    q.begin(banner,title,sub,FOOT,'C6    /    DRIVE')
    link(q,13,11,45,26,1)
    link(q,321,10,407,27,q.num%41+1)
def dot(q,x,y,h,r=1.85):
    q.circle(x,y,r,HUE[h],T,.2)
def button(q,x,y,w,label,page,color=R,h=9):
    q.rect(x,y,w,h,color)
    q.text(x+w/2,y+h/2+1.4,label,10.3,WT,'Bold','C',w-3)
    link(q,x,y,x+w,y+h,page)
def arrow(q,x,y,u,v,co=R,th=.44,size=1.45):
    import math
    dx,dy=u-x,v-y;d=math.hypot(dx,dy)
    a,b=dx/d*size,dy/d*size
    q.line(x,y,u-a,v-b,co,th)
    q.lines([(u,v),(u-2.2*a+b,v-2.2*b-a),(u-2.2*a-b,v-2.2*b+a)],'',0,True,co)
def chain(q,x,y,labels,weights,gap=8):
    for i,((heading,sub,pg),w)in enumerate(zip(labels,weights,strict=True)):
        if i:arrow(q,x-gap+1.1,y+9.5,x-1.3,y+9.5,G,.5,1.5)
        q.rect(x,y,w,19,LG,GR)
        q.text(x+w/2,y+7.8,heading,13.5,R if pg else BK,'Mono','C',w-3)
        q.text(x+w/2,y+14.8,sub,10.1,T,'Cn','C',w-3)
        if pg:link(q,x,y,x+w,y+19,pg)
        x+=w+gap
def front(q,a):
    start(q,'开盖查线    /    从板脚到柜端','以托盘 R01-V 的开盖面为准。手边有胶壳查 04 至 15 页，有端子号查 16 至 18 页，有线标查 19 至 33 页。','使用顺序')
    q.img('PatchPlan.png',13,37,133,162)
    q.band(13,204,133,'线号与标签位置','示例    1-05A')
    q.para(13,219,'只印柜装版 A350-Cabinet-Tags.pdf。1-05A 指第 1 页第 5 行左边一对。A、B、C 三列从左向右。每对左签贴在线表的 A 端，右签贴在 B 端。',133,10.8,6,end=240)
    q.notice(13,247,133,26,'先辨介质，再认线号','V2.2 既有线圈端子又有气口。E 对电线，P 对气管。排气口 EX1 至 EX8 不贴签。',size=10.2)
    x=155
    q.band(x,37,252,'从工作台上的编号直接跳转','左上角回到此页')
    for j,(t,desc,i)in enumerate([
        ('S2 · 逆时针 90°','10 个接线口',2),('FIO · 原方向','16 个接线口',3),
        ('H01 · 双端针序','SH 6 转 PH 6',4),('H02 / H03','两束短桥线',5),
        ('P01 / P02','逻辑与先导电源',6),('P03 / P04','现场电源和串口',7),
        ('C01 / C02','两路 CAN 引出',8),('S01 / S02','入座与许可',9),
        ('I01 至 I08','传感器输入',10),('Y01 至 Y04','电磁阀和光源',14),
        ('X11 至 X31','供电和开关',16),('X41','24 位传感输入',17),
        ('X51 · I 和 F','柜侧到气动侧',18),('273 条逐芯连接','按线号与标签',19),
        ('140 个下料号','整束、成品及管路',34),('线材与胶壳','25 项散料和端子',41)]):
        u=x+(j%2)*129;y=49+(j//2)*13.3
        q.rect(u,y,123,12.35,LG if j//2%2==0 else PB)
        q.text(u+3,y+7.9,f'{i:02}',13,R,'Mono')
        q.text(u+16,y+7.8,t,10.65,BK,'Bold',maxw=57)
        q.text(u+120,y+7.8,desc,9.6,T,'Cn','R',44)
        link(q,u,y,u+123,y+12.35,i)
    q.band(x,161,252,'跟一根线    /    锁紧压力开关供电','各段独立编号')
    chain(q,x,173,[('FIO.J1.1','I01-1    ·    140',10),('X41.01','TX-20    ·    700',17),
                   ('X51.09','SA09    ·    芯 1',18),('PS1.1','HA-PS1    ·    865',35)],[57]*4)
    q.para(x,201,'先从 FIO 插座找 1 脚。棕色 I01-1 到 X41.01 内侧，外侧另接 TX-20，再由 X51.09I 转到同位 F 端。SA09 和 SA10 共用一根护套，另有黄绿芯 EQ-04。不得把三行当三根护套下料。',252,11,6.3,end=221)
    q.notice(x,229,252,44,'实际装配前核对插头键位、样线和标号','S2 转过 90°，请对照第 2 页。胶壳翻面图以正对板座的姿态起始，保持 +Y 标记朝上再左右翻转。针序来自板上焊盘。图形不规定插头外形、键位尺寸或压线工艺。\n柜版原图的长度仅供历史复查。当前采用 Drive 下料及这里的 59 条盒内线。请将实测记入空表副本。',size=10.9)

def board(q,a,b,ox,oy,scale):
    # ox,oy is the top-left corner of the installed 99 mm board.
    left=-113.5 if b=='S2'else 14.5
    def at(vals):return ox+scale*(vals[0]-left),oy+scale*(49.5-vals[1])
    def rect(vals,dims,co,edge='',sw=.1):
        cx,cy=at(vals);w,h=[n*scale for n in dims]
        q.rect(cx-w/2,cy-h/2,w,h,co,edge,sw)
    q.rect(ox,oy,99*scale,99*scale,'EAF0EF',BK,.4,2.*scale)
    for r in read(ROOT/'hardware'/b/'Mechanical'/'Envelope.csv'):
        if r[8]!='Top'or b+'.'+r[0]in a.headers:continue
        dims=[ns(v)for v in r[3:5]]
        rect(xy(a.m[b],*map(float,r[1:3])),dims[::-1]if b=='S2'else dims,'D3DEDD','C6D2D1',.09)
    for n in range(1,5):
        t=a.rack[f'{b}.{n:02}']
        cx,cy=at([ns(t[7]),ns(t[11])])
        q.circle(cx,cy,1.6*scale,WT,T,.18)
        q.line(cx-scale,cy,cx+scale,cy,L,.1)
        q.line(cx,cy-scale,cx,cy+scale,L,.1)
    for n,h in a.headers.items():
        if not n.startswith(b+'.'):continue
        rect(h.center,h.dims,WT,R,.34 if scale>1 else .2)
        for pad in h.pads:
            x,y=at(pad.tray);d=.54*min(1.6,h.pitch)*scale
            if pad.pin==1:q.rect(x-d*.74,y-d*.74,d*1.48,d*1.48,R)
            else:q.circle(x,y,d*.5,BK)
        x,y=at(h.center)
        if h.cable.startswith('I')or h.cable in ('C01','C02','P04'):
            u,v=x,y+scale*(h.dims[1]/2+4)
        elif h.cable in ('S01','S02','H01'):u,v=x+scale*(h.dims[0]/2+5),y
        else:u,v=x,y-scale*(h.dims[1]/2+4)
        if h.cable=='P02':u-=scale
        r=8 if scale>1 else 3.5
        q.rect(u-r,v-r*.5,2*r,r,R)
        q.text(u,v+r*.19,h.cable,11 if scale>1 else 6.6,WT,'Mono','C',r*1.9)
        if scale>1:
            link(q,u-r,v-r*.5,u+r,v+r*.5,CARDS[h.cable])
            w,d=h.dims
            link(q,x-w*scale/2,y-d*scale/2,x+w*scale/2,y+d*scale/2,CARDS[h.cable])
def panel(q,a,b):
    ss=b=='S2'
    start(q,b+'    /    '+('主控板    ·    逆时针转 90°' if ss else '现场接口板    ·    保持原方向'),
          '装盒后从元件面俯看。红方块为 1 脚，黑点为余下信号或电源焊盘。点束号进入接线卡。板图仅保留本机使用的接口。','板座定位')
    q.band(13,37,200,'安装方向    /    +Y 在上','2 倍示意')
    board(q,a,b,14,50,2)
    q.text(14,257,'前排    /    −Y',10.6,R,'Bold')
    q.text(212,257,'+X 向右',10,T,'Bold','R')
    q.text(14,269,'红框是接插件外形估计，灰色为其他顶面元件。坐标取焊盘中心，不据此加工。',9.6,T,maxw=198)
    x=222;w=185
    q.band(x,37,w,'从 1 脚向哪里数','坐标为托盘 X、Y')
    groups=sorted((h for h in a.headers.values()if h.socket.startswith(b+'.')),key=lambda h:int(h.socket.split('J')[-1]))
    data=[]
    for h in groups:
        k=h.cable;p=h.pads[0]
        data.append([h.socket.split('.')[1],k,h.family,h.order,len(h.pads),p.net,*[fmt(n)for n in p.tray],f'{CARDS[k]:02}'])
    cols=[16,17,14,13,11,35,31,30,18]
    height=10
    y=q.tbl(x,49,cols,['板座','束号','系列','向','位','首脚网络','X1','Y1','页'],data,
            h=height,size=10.4,font='Mono',pad=1.6,em=(1,8),align=(2,3,4,8))
    for i,h in enumerate(groups):
        v=49+(i+1)*height
        link(q,x,v,407,v+height,CARDS[h.cable])
    if ss:
        q.band(x,y+10,w,'先标出原板的左、右边','装盒后改变方向')
        q.para(x,y+26,'原板左沿在前排，J1、J20 接两路输入。原板右沿在后排，J14 和 J16 分别接第一、第二条 CAN。原板上沿现在靠左，J25 和 J26 都从下往上数。',w,11,6.4,end=209)
        msg='J7、J9 的两片大焊片仅用作固定，不能计入针数。这里用红方块表示 1 脚焊盘。SH 的焊盘中心在胶壳轮廓外侧。'
    else:
        msg='J9 由上至下数，J10 与 J11 均从左往右。J1 至 J8 的外观相似，先核束号和端子编号。J16 单独接现场电源。'
    q.notice(x,235,w,37,'插头方向核对',msg,size=10.7)
def tray(a):
    q=Sheet(CARD,'两板落位纸样','TR',(297.,210.))
    q.pages.append('开盖俯视')
    q.text(14,17,'A350    /    S2 + FIO',17,R,'Mono')
    q.text(283,17,'开盖后从元件面看    /    A4 横向    /    原寸打印',11,BK,'Bold','R')
    q.line(14,22,283,22,BK,.44)
    for b,x in [('S2',35),('FIO',163)]:
        q.text(x,38,b+'     /     '+('逆时针 90°' if b=='S2'else'不旋转'),12,R,'Bold')
        q.text(x+99,38,'后排   +Y',10,T,'Bold','R')
        board(q,a,b,x,43,1)
        q.text(x,150,'前排   −Y',9.5,T,'Bold')
        q.text(x+99,150,'99 × 99',10,BK,'Mono','R')
    q.text(148.5,93,'+Y',10,R,'Mono','C')
    arrow(q,148.5,87,148.5,71)
    q.text(148.5,109,'+X',10,R,'Mono','C')
    arrow(q,142,102,155,102)
    q.line(14,159,283,159,BK,.3)
    q.para(14,169,'红方块标出 1 脚，数字顺序见接线册第 02、03 页。纸样单独放在绝缘工作台比对，不夹进板下。这里只画使用的板口，其余元件以浅灰轮廓示意。',170,10.6,6.2,end=187)
    q.text(14,197,'100% 印刷，取消适应页面。核对横、竖两条 50 mm 刻度。尺寸失准时仅查编号。',9.5,R,'Bold',maxw=191)
    for i in range(11):
        d=3 if i in (0,10)else 1.3
        q.line(222+5*i,188-d,222+5*i,188+d,BK,.19)
        q.line(276-d,68+5*i,276+d,68+5*i,BK,.19)
    q.line(222,188,272,188,BK,.28);q.line(276,68,276,118,BK,.28)
    q.text(247,181,'50 mm',11,BK,'Mono','C');q.text(276,63,'50',9,BK,'Mono','C')
    q.save();audit(CARD,(297,210))

def block(q,h,x,y,w,d,face=False):
    # Use a constant, readable pitch in the diagrams. Turning around tray Y
    # reverses horizontal sequences, never top-bottom ones.
    heading=('对插面' if face else '线入口')if h.contact else '板座俯视'
    trend=h.face if face else h.order
    dx,dy=DIRS[trend]
    count=len(h.pads)
    gap=min(10,(w-11)/(count-1)if dx else (d-28)/(count-1))
    span=(count-1)*gap
    u=x+w/2;v=y+d/2+2
    q.rect(x,y,w,d,LG,GR)
    q.text(u,y+6,heading,10.4,T,'Bold','C')
    q.text(u,y+d-3.3,'从 1 向'+trend,9.2,R,'Bold','C')
    q.rect(u-4.8-abs(dx)*span/2,v-4.8-abs(dy)*span/2,9.6+span*abs(dx),9.6+span*abs(dy),WT,T,.34,1.1)
    for j,p in enumerate(h.pads):
        t=gap*(j-(count-1)*.5)
        cx=u+t*dx;cy=v+t*dy
        r=min(3.35,gap*.422)
        if p.pin==1:q.rect(cx-r,cy-r,2*r,2*r,R)
        else:q.circle(cx,cy,r,BK)
        q.text(cx,cy+1.32,p.pin,11.2,WT,'Mono','C')
        if dy:dot(q,cx+8.4,cy,p.hue,r*.61)
        else:dot(q,cx,cy-8.4,p.hue,r*.61)
def shell(q,h,x,y,w,d,full=False):
    q.rect(x,y,w,d,WT,GR,.25)
    q.rect(x,y,w,10,PB)
    pg=2 if h.socket.startswith('S2')else 3
    q.text(x+3,y+6.9,h.socket,12.6,R,'Mono')
    q.text(x+w-3,y+6.9,h.family+'   /   '+fmt(h.pitch)+' mm',10.2,BK,'Mono','R')
    link(q,x,y,x+w,y+10,pg)
    q.text(x+3,y+16.6,h.mpn,10,BK,'Mono',maxw=w-6)
    z=d-37 if h.contact else d-30
    if h.contact:
        block(q,h,x+2.7,y+20,(w-8)/2,z)
        block(q,h,x+w/2+1.3,y+20,(w-8)/2,z,True)
        if full:
            q.text(x+3,y+d-9.7,'胶壳   '+h.housing,10.1,T,'Bold')
            q.text(x+3,y+d-3.8,'端子   '+h.contact,10.1,BK,'Bold',maxw=w-6)
        else:
            q.text(x+3,y+d-9.5,h.housing,10.5,T,'Mono')
            q.text(x+3,y+d-3.5,h.contact,10.5,BK,'Mono',maxw=w-6)
    else:
        block(q,h,x+3,y+20,w-6,z)
        q.text(x+3,y+d-3.4,'螺钉端子   /   无胶壳',9.6,T,'Bold',maxw=w-6)
def arrangement(t,h):
    k=h.cable
    if k.startswith('H'):return '两端使用相同针号。不同板上的网络名称可不同。'
    if k.startswith('C'):return 'H、L 双绞对只领一对。3 脚为柜内参考点，外端绝缘。'
    if k.startswith('Y'):return '黑芯为开关回路。不要接到公共负极。'
    if k.startswith('I'):return '端子未外接的位置仍有板内线，按表封护。'
    if k=='P04':return '隔离转换器仅接 3.3 V TTL 侧，TX 对 RX，VCC 留空。'
    if k=='P01':return '接逻辑电源，电机 48 V 禁止进入控制盒。'
    if k=='P02':return '接先导回路电源，正端与 J1 分开。'
    if k=='P03':return '现场侧 24 V 入口，经 FU3。'
    return '先核端子外侧占用，留空位不另加跳线。'
def bridge6(q,a):
    start(q,'H01    /    六芯板间通信','两块板都叫 J9。对照下图，从板上方看左、右两座。散胶壳按插合位置对正，再保持上边朝上左右翻面。','板间短线')
    h,g=(a.headers[z]for z in a.groups['H01'])
    shell(q,h,13,37,145,123,True)
    shell(q,g,262,37,145,123,True)
    for x,s,v in [(166,'S2',2),(215,'FIO',3)]:button(q,x,37,39,s+' 板图',v)
    mid=210
    q.text(mid,63,'同号直连',15,R,'Bold','C')
    for i,p in enumerate(h.pads):
        y=74+i*10.3
        q.text(172,y+1.45,str(p.pin),12,BK,'Mono','C')
        q.text(248,y+1.45,str(p.pin),12,BK,'Mono','C')
        q.line(179,y,241,y,T,1.75)
        q.line(179,y,241,y,HUE[p.hue],1.24)
        q.rect(204,y-3.7,12,7.4,WT)
        q.text(mid,y+1.4,p.hue,10.4,BK,'Bold','C')
    q.text(mid,142,'28 AWG   /   0.70–0.75',11,BK,'Bold','C')
    q.text(mid,152,'毛坯每芯 145    ·    成品 ≤ 150',10.4,T,'Bold','C')
    rows=[]
    for p,v in zip(h.pads,g.pads,strict=True):
        assert p.lead==v.lead
        rows.append([p.lead,p.hue,p.name,p.net,v.name,v.net,a.tags[p.lead],''])
    end=q.tbl(13,168,[43,30,59,64,59,64,45,30],
              ['线号','芯色','主控脚','主控网络','现场板脚','现场网络','线标','核对'],rows,
              h=10.3,size=11.4,em=(0,4),font='Mono',box=True)
    q.notice(13,end+6,394,25,'两端胶壳、压接端子均不同，不能互换',
       'S2 端另有两片接地固定焊片，不参与线序。FIO 端使用适合 28 AWG 的 SPH-004。以实物锁扣、孔号和样线复核，两端离开板座后再逐芯核线。')
def small(q,a,k,y):
    row=a.cables[k];nodes=a.groups[k]
    h=a.headers[nodes[0]];both=len(nodes)==2
    q.rect(13,y,394,12,BK)
    q.text(17,y+8.25,k,15.1,WT,'Mono')
    q.text(38,y+8.1,row[1],12.5,WT,'Bold',maxw=112)
    q.text(158,y+7.9,' / '.join(nodes),11.2,WT,'Mono',maxw=80)
    size=text_size(k,h,row[11])
    q.text(403,y+7.9,size,10.9,WT,'Bold','R',155)
    shell(q,h,13,y+16,77,96)
    if both:shell(q,a.headers[nodes[1]],330,y+16,77,96)
    x=95;w=230 if both else 312
    q.band(x,y+17,w,'逐芯接线    /    标号方向从 1 脚起','变换方向见图')
    cells=[]
    for p in h.pads:
        t=a.lines[p.lead];end=t[3]
        assert p.name==t[2]
        if both:
            info=[p.name,p.net,end,a.ports[end].net]
        elif end in a.rail:
            d=a.bridge(end)
            info=[p.name,p.net,end,d['outer'] or '留空',d['goes_to'] or d['unused'],d['device']if d['field']else'']
        else:
            info=[p.name,p.net,end,t[4],t[5]+' mm',t[11]or'']
        cells.append([p.lead,p.hue,*info,a.tags[p.lead],''])
    if both:
        head=['线号','芯色','A 端','A 网络','B 端','B 网络','线标','核']
        cols=[27,17,36,36,36,37,28,13]
    else:
        head=['线号','芯色','板脚','板端网络','B 端']
        head+=(['外侧线','接至或封护','经 X51 后']if h.pads[0].lead in a.local and h.cable!='P04'else['备料键','长度','别名'])+['线标','核']
        cols=[27,19,37,35,41,31,50,31,27,14]
    assert sum(cols)==w,(k,cols)
    q.tbl(x,y+29,cols,head,cells,h=11.25,size=10.65,em=(0,4),font='Mono',pad=1.55,box=True)
    for j,p in enumerate(h.pads):
        v=y+29+(j+1)*11.25
        link(q,x,v,x+cols[0],v+11.2,leaf(p.lead))
        e=a.lines[p.lead][3];u=x+sum(cols[:4])
        if e in a.rail:link(q,u,v,u+cols[4],v+11.2,rowno(e))
    q.text(x,y+84,'出口    '+row[7],11.2,BK,'Bold',maxw=w*.47)
    q.text(x+w,y+84,'只在完全脱离设备的线束上查通断',9.6,T,'Cn','R',w*.5)
    q.notice(x,y+90,w,22,'装配提示',arrangement(row,h),size=10)
def text_size(k,h,mm):
    if k.startswith('C'):return '24 AWG    /    分别取双绞对和一根参考线    /    长度见下'
    dia='1.05–1.14'if h.awg==24 else '0.70–0.75'if h.awg==28 else '≤ 1.76'
    return f'{h.awg} AWG    /    绝缘外径 {dia}    /    每芯毛坯 '+mm
def pair(q,a,keys):
    title='      /      '.join(keys)+'     ·     '+('板间先导'if keys[0]=='H02' else '板端接线卡')
    start(q,title,'保持散胶壳与板座对正，从出线侧看线入口。保持 +Y 朝上，沿竖轴翻转后看对插面。圆点为芯色，红方块为一脚。点击线号查逐芯表。','逐束查线')
    small(q,a,keys[0],37);small(q,a,keys[1],160)

def rail(q,a,pg):
    sp=pg==17
    start(q,'X41    /    传感端子排'if sp else'X11 至 X31    /    供电与开关端子排',
          '从托盘开盖面看，各排按 X 从小到大编号。板内、外侧和 X51 后分别用独立线号。表中未外接位置保留内侧线。','端子转接')
    targets=[k for k in a.rail if rowno(k)==pg]
    rows=[]
    for k in targets:
        r=a.bridge(k)
        rows.append([k,a.rail[k][6],r['inner'],r['pin'],r['net'],r['outer']or'留空',
            r['goes_to']or r['unused'],r['field']or'',r['device']if r['field']else'',
            a.tags.get(r['outer'],''),f'{CARDS[r["inner"][:3]]:02}',''])
    cols=[30,27,28,42,32,28,62,29,41,35,19,21]
    assert sum(cols)==394
    h=8.2 if sp else 9.48
    q.tbl(13,60,cols,['端子','中心 X','内侧','板脚','网络','外侧','外接点或留空处理','F 端线','过 X51 后','外侧线标','卡','核'],
          rows,h=h,size=10.65,font='Mono',pad=1.55,em=(0,2,7,10),box=True)
    # Separate contiguous groups visually. Rear X31 is on another rail.
    n=len(targets);span=394/n
    for j,k in enumerate(targets):
        f=a.bridge(k);v=60+h*(j+1)
        co=(R if k in a.jumps else B if k in a.tx else G)
        x=13+j*span
        q.rect(x+.35,38,span-.7,15,co)
        q.text(x+span/2,44.4,k.split('.')[0],9.4,WT,'Mono','C')
        q.text(x+span/2,50.3,k.split('.')[1],12.7,WT,'Mono','C')
        link(q,x,38,x+span,53,CARDS[f['inner'][:3]])
        q.rect(13,v,.88,h,co)
        for i,p in [(2,leaf(f['inner'])),(10,CARDS[f['inner'][:3]]),
                    (5,leaf(f['outer'])if f['outer']else 0),(7,18 if f['field']else 0)]:
            if p:
                u=13+sum(cols[:i])
                link(q,u,v,u+cols[i],v+h,p)
    q.text(13,273,'红色    经 X51     /     蓝色    不经 X51     /     金色    外侧留空',10.2,T,'Bold')
    q.text(407,273,'X41 全排在后侧    Y = +136'if sp else'X11、X12、X21、X22    Y = −136     /     X31    Y = +136',10.2,T,'Bold','R')
def via(q,a):
    start(q,'X51    /    柜内 I 端与气动 F 端','在 CP01 元件面观察。I、F 是同一端子的两个接线位置。U 为柜板本地坐标，不能套用上页托盘坐标。','端子转接')
    cells=[]
    for i,(k,r)in enumerate(a.x51.items(),1):
        _,u,ti,v,f,b,m,t,pe=r
        cells.append([k,u,ti,v,a.tags[ti],f,t,a.tags[f],b,m,a.cuts[b][6],pe,''])
    cols=[26,27,32,36,33,22,37,28,38,42,27,27,19]
    assert sum(cols)==394
    q.band(13,37,394,'线束交接    /    相邻两行共用一根三芯护套','保护芯按联结设计直达，不能接入 I 或 F 位')
    q.tbl(13,49,cols,['端位','U','I 端线','另一端','I 线标','F 端线','另一端','F 线标','护套号','芯及截面','护套长','保护芯','核'],cells,
          h=9.5,size=10.3,font='Mono',pad=1.5,em=(0,2,5,8),box=True)
    for i,r in enumerate(cells):
        y=49+(i+1)*9.5
        if i%2==0:q.line(13,y,407,y,B,.22)
        for k,p in [(2,leaf(r[2])),(5,leaf(r[5])),(8,a.cut_pages[r[8]]),(11,31)]:
            x=13+sum(cols[:k]);link(q,x,y,x+cols[k],y+9.5,p)
    q.band(13,219,394,'14 至 15 位的跨接    /    VL-18 只做一根','两只真空开关之间')
    chain(q,13,232,[('PS6A.3','SA14   /   F',27),('X51.14I','同一端位',0),('VL-18','145 mm',30),
                    ('X51.15I','同一端位',0),('PS6B.1','SA15    /    F',27)],
           [68,75,76,75,68])
    q.text(13,263,'每个护套号只领一根。HA-PS6A 与 HA-PS6B 分开编号，黄绿芯分别交给 EQ-06、EQ-07。两芯的用线长度须留出实际分叉。',10.8,T)
    q.text(13,273,'保护联结独立检查。点 I 端线、F 端线和护套号可转到逐芯和备料页。',10,T)
def references(a,k):
    r=a.lines[k]
    if k in a.by_card:return CARDS[a.by_card[k]]
    if r[2] in a.rail:return rowno(r[2])
    if any(v.startswith('X51.')for v in r[2:4]):return 18
    return a.cut_pages.get(r[4])
def record(q,a,num):
    title=PAGES[num-19][0]
    which=[t for k,t in a.lines.items()if leaf(k)==num]
    start(q,title+'    /    '+str(len(which))+' 条连接',
        '线标按柜版 PDF 的页、行、列定位，左签对应 A 端。点线号打开接线卡或备料页。单号重复时不重复领料。','逐芯连接')
    rows=[]
    for k,role,x,y,cut,size,method,mark,orig,duct,info,alias,spare in which:
        pg=references(a,k)
        note=info or spare
        if k in a.reels and not note:note=a.cuts[k][-1]
        if role=='PE':note='保护联结独立核定，不作工作回线'
        if method=='排气留空':note='排气留空，按器件手册核实消声器'
        if spare and role=='IN':note=spare
        if alias:note=alias+' / '+('参考点封护，禁止跨接或供电' if spare else '同一根线')
        if k.startswith('Y0')and k.endswith('-2'):note=info.split(' / ')[1]+' 开关负端，禁止接地'
        rows.append([k,{'IN':'盒内','PE':'保护','CP':'电线','AIR':'气路'}[role],x,y,cut,
            size,mark,orig,duct,note,a.tags.get(k,'无签'),f'{pg:02}'if pg else'',''])
    cols=[25,16,37,38,27,19,37,26,46,71,25,13,14]
    assert sum(cols)==394
    h=min(12.5,209/(len(rows)+1))
    q.tbl(13,38,cols,['线号','域','A 端','B 端','备料键','长度','线材或管径','原端标','出口与通道','功能或留空处理','线标','转页','核'],
          rows,h=h,size=10.15,pad=1.35,font='Mono',em=(0,4,10),box=True)
    for i,r in enumerate(rows):
        k=r[0];pg=references(a,k)
        y=38+h*(i+1)
        if pg:
            link(q,13,y,13+cols[0],y+h,pg)
            link(q,407-cols[-2]-cols[-1],y,407-cols[-1],y+h,pg)
        if r[4]in a.cut_pages:link(q,129,y,156,y+h,a.cut_pages[r[4]])
    msg={
        22:'48-1 至 48-6 各领红、黑各一根。六根回线在装接前分别核对，不能在关节处共用。',
        23:'H、L 按同一个下料号取一对。两条总线远端分别在 M3 和 M5，M6 为支线。',
        25:'MT、MT1、MT2 处中止追线。两套工具之间不加跨接。MT1 的 3、4 脚及 MT2 的 1、2、5 至 8 脚单独封尾。',
        27:'核对 X51 的 I、F 侧。每根护套含同组两条工作线和一条独立核定的保护芯。',
        31:'另核 CP01、CP02、CR1 至 CR6、电源、主机及围护等七项现场补充，详见 Bonding.csv。',
        33:'EX1 至 EX8 保留排气或呼吸功能，不下料、不贴签。V2.2 等气口不可与电气端子混查。'
    }.get(num,'端点是外部连接，不表示设备内部已导通。带护套成品线须先认针号、查实物端标，禁止照颜色猜针。')
    q.notice(13,252,394,23,'长度列按备料键查毛坯或成品长度，单位 mm。保护芯按现场核定。',msg,size=10.2)
def cut_form(r):
    key=r[0]
    if key.startswith('48-'):return '红黑各 1'
    if r[7]=='成品':return '成品 1'
    if r[7]=='插头内':return '插头内'
    if key.startswith('HA-'):return '护套 1'
    if key.startswith(('C01-','C02-'))and not key.endswith('-R'):return '双绞 1 对'
    if key in ('DSC','DSO','ET'):return '尾线 1'
    return '单根 1'
def material(q,a,num):
    keys=[k for k in a.cuts if a.cut_pages[k]==num]
    start(q,'按号领料    /    '+keys[0]+' 至 '+keys[-1],
          '适用 Drive 工位，电线每芯、双绞每对、护套每根计长。成品留整，ET2 为插头内配作。此处不含 59 条控制盒内短线。','备料与下料')
    cells=[]
    for k in keys:
        r=a.cuts[k]
        mat='/'.join(i[5:]for i in a.reels.get(k,[]))or'配套'
        ids=a.members[k]
        cells.append([k,mat,cut_form(r),r[6],r[5],r[1],r[2],r[4],' '.join(ids),''])
    cols=[29,24,31,22,20,38,44,72,96,18]
    assert sum(cols)==394
    q.tbl(13,38,cols,['备料键','LINE','领用','每根','预留','起点','终点','材料或成品','对应线号    /    按左栏数量领取','核'],
          cells,h=9.92,size=10.6,font='Mono',pad=1.45,em=(0,3),box=True)
    for i,k in enumerate(keys):
        y=38+9.92*(i+1)
        link(q,13,y,42,y+9.92,leaf(a.members[k][0]))
        link(q,42,y,66,y+9.92,41)
    detail={
        34:'C02-B 整对 245，理论余量仅约 0.38。先做一件足量样线，根据实际压点、绞合和弯曲量确定下料长度。五处修订见 Change.csv。',
        35:'ET、DSC、DSO 随器件取尾线，核实装配余量后配作。黄绿芯长度按实际保护端复核。成品线以原端口料号和实测为准。',
        39:'AA01 至 AA04 由供气站按安装位置配作。所有管长须结合两端实测插入深度修整。',
        40:'AT1、AT3、AT4 属于可换工具，AH 系列止于腕端。核对接口和活动段余量后再定长，排气端不在此表。'
    }.get(num,'跨接时按每个编号分别领料。检查原端子、线槽、入口、维修余量与压后长度。保护联结和实际配线由现场独立确定。')
    q.notice(13,252,394,23,'预留已在长度中，禁止重复相加。点击备料键查第一条连接，点击 LINE 查卷料。',detail,size=10.1)

def stock(q,a):
    start(q,'备料汇总    /    线材、管路和端子','左侧按 LINE 领整卷或定尺，右侧单独核对盒内 JST 物料。清单中的净用量已计入主采购表，不能重复加购。','材料对照')
    cols=[27,89,19,27,32,24]
    q.tbl(13,37,cols,['LINE','材料','件数','净长 mm','备料 m','核'],
          [[r[0][5:],*r[1:5],'']for r in a.stock.values()],h=9.05,size=10.2,em=(0,4),pad=1.9,box=True)
    for i,r in enumerate(a.stock.values()):
        y=37+9.05*(i+1)
        link(q,13,y,231,y+9.05,min(a.cut_pages[k]for k in r[7].split()))
    x=240;w=167
    q.band(x,37,w,'JST 线端胶壳与端子','21 只胶壳，65 颗端子')
    parts=read(ROOT/'wiring'/'Harness-BOM.csv')
    r=[s[:4]+['']for s in parts if s[-1]=='件']
    q.tbl(x,49,[55,41,24,28,19],['料号','项目','净用','含备件','核'],r,
          h=9.35,size=10.7,font='Mono',pad=1.5,box=True)
    q.band(x,150,w,'选线    /    绝缘外径','两端均须符合压接条件')
    rows=[]
    for k,(series,lo,hi,u,v)in LIMITS.items():
        awgs={h.awg for h in a.headers.values()if h.contact==k}
        awg,=awgs
        rows.append([k,str(awg),f'{u:.2f}–{v:.2f}','–'.join(f'{z:.2f}' for z in TARGET[awg])])
    q.tbl(x,162,[60,29,39,39],['端子','本机 AWG','端子范围','本机选线'],rows,h=8.5,size=10.1,font='Mono',pad=1.5)
    q.para(x,214,'依据 JST 的 SH、PH 和 XH 目录。H01 的 PH 端使用 SPH-004，另一端配 SSH-003。其余 PH 使用 SPH-002。按厂商压接图另核剥线、压高、拉力和防退。',w,10.25,5.8,end=236)
    q.notice(x,244,w,28,'不要重复剪线','盒内短线按第 19 至 21 页。六根 CAN 引出已经计入 Drive。LINE 不含成品线和工具自带的三条尾线。',size=9.8)

def exports(a):
    pins=[]
    for k,nodes in a.groups.items():
        for key in nodes:
            h=a.headers[key]
            for p in h.pads:
                r=a.lines[p.lead]
                pins.append([k,key,p.pin,p.net,p.lead,r[11],p.hue,*p.board,*p.tray,h.order,
                             h.order if h.contact else '',h.face or'',h.mpn,h.housing,h.contact,h.awg,
                             *TARGET.get(h.awg,('','1.76')),a.tags[p.lead],CARDS[k],leaf(p.lead)])
    save('Pins',['束号','板口','针','网络','线号','同线别名','芯色','板面X','板面Y','托盘X','托盘Y','板座递增方向',
                 '线入口递增方向','保持Y翻面对插递增方向','座子','胶壳','端子','AWG','绝缘下限_mm','绝缘上限_mm','柜版线标','卡页','逐芯页'],pins)
    save('Through',['端子','内侧线号','板脚','板端网络','外侧线号','实际下一端','X51位','F端线号','设备端','留空处理','端子页'],
         [list(a.bridge(k).values())for k in a.rail])
    save('Index',['线号','域','A端','B端','同线别名','柜版双端标签页行列','备料键','长度_mm','形式','逐芯页','接线卡或转页','下料页'],
         [[k,r[1],r[2],r[3],r[11],a.tags.get(k),r[4],r[5],r[6],leaf(k),references(a,k),a.cut_pages.get(r[4])]for k,r in a.lines.items()])
    save('Cut',['下料号','领用','形式','长度_mm','维修预留已计_mm','LINE','连接号','下料页','对应连接页'],
         [[k,cut_form(r),r[7],r[6],r[5],' '.join(a.reels.get(k,[])),' '.join(a.members[k]),a.cut_pages[k],
           ' '.join(map(str,sorted({leaf(i)for i in a.members[k]})))]for k,r in a.cuts.items()])
    save('Bench',['束号','板端','对端或去向','线号','芯色','每芯毛坯_mm','装入端子或直入端','另一端','标签位置','线材批号','工装与工艺卡',
         '实际长度_mm','针序复核','通断与分离记录','拉力或报告','日期人员'],
         [[k,p.name,a.lines[p.lead][3],p.lead,p.hue,a.lines[p.lead][5],a.headers[nodes[0]].contact or '板上螺钉端子',
           a.headers[nodes[1]].contact if len(nodes)>1 else a.lines[p.lead][3],a.tags[p.lead],*['']*7]
          for k,nodes in a.groups.items()if not k.startswith('C')for p in a.headers[nodes[0]].pads])

def check(a):
    assert audit(BOOK)==41
    labels=ROOT/'wiring'/'Cabinet'/'A350-Cabinet-Tags.pdf'
    # Read actual printed tag regions, including the terminal direction on each half.
    with fitz.open(labels)as d:
        assert len(d)==4
        for k,location in a.tags.items():
            part,which=location.split('-')
            i=int(which[:2])-1;j='ABC'.index(which[-1])
            pg=d[int(part)-1]
            r=a.lines[k]
            for side in [0,1]:
                x=10+j*64+side*31;y=26+9.15*i
                s=pg.get_text('text',clip=fitz.Rect(x,y,x+31,y+8.65)*U)
                words=[k,r[2+side],'P'if r[1]=='AIR'else'E']+([r[11]]if r[11]else[])+['>',r[3-side]]
                assert s.split()==words,(location,side,s,words)
    with fitz.open(BOOK)as d:
        assert len(d.get_toc())==41
        pages=[page.get_text()for page in d]
        links=[link for page in d for link in page.get_links()]
        destinations={d.page_xref(i):i for i in range(len(d))}
        reached=set()
        for t in links:
            ty,value=d.xref_get_key(t['xref'],'Dest')
            m=re.fullmatch(r'\[\s*(\d+) 0 R\s*/Fit\s*\]',value)
            assert ty=='array'and m,value
            reached.add(destinations[int(m[1])])
        assert reached==set(range(41))
        for h in a.headers.values():
            t=pages[CARDS[h.cable]-1]
            assert h.mpn in t and h.socket in t and h.housing in t and h.contact in t
            for pad in h.pads:
                assert all(s in t for s in (pad.name,pad.net,pad.lead,a.tags[pad.lead]))
        for k,(_,_,inner,_,outer,stock,_,_,pe)in a.x51.items():
            assert all(s in pages[17]for s in (k,inner,outer,stock,pe))
        for k,r in a.rail.items():
            assert all(s in pages[rowno(k)-1]for s in (k,r[1],r[2]))
        for i in range(19,34):
            rows=[r for k,r in a.lines.items()if leaf(k)==i]
            h=min(12.5,209/(len(rows)+1))
            for j,r in enumerate(rows):
                y=38+h*(j+1)
                s=d[i-1].get_text(clip=fitz.Rect(13,y,407,y+h)*U)
                assert all(x in s for x in [r[0],r[2],r[3],r[4],r[5],a.tags.get(r[0],'无签')]),(i,s,r[0])
        for j,(k,r)in enumerate(a.cuts.items()):
            y=38+9.92*(j%20+1)
            s=d[a.cut_pages[k]-1].get_text(clip=fitz.Rect(13,y,407,y+9.92)*U)
            assert all(x in s for x in [k,r[6],*a.members[k]]),(k,s)
        tiny=min(t['size']for p in d for b in p.get_text('dict',flags=0)['blocks']for l in b.get('lines',[])for t in l['spans'])
        assert tiny>8.25,tiny
    with fitz.open(CARD)as d:
        assert len(d)==1
        art=d[0].get_drawings()
        boards=[op['rect']for op in art if op['width'] and abs(op['rect'].width/U-99)<.003 and abs(op['rect'].height/U-99)<.003]
        assert len(boards)==2 and abs((boards[1].x0-boards[0].x0)/U-128)<.003
        def match(fill):return all(abs(x-y/255)<1e-4 for x,y in zip(fill or [0]*3,bytes.fromhex(R)))
        dots=[v['rect']for v in art if match(v['fill'])and v['rect'].width/U<2]
        assert len(dots)==26,len(dots)
        for h in a.headers.values():
            u,v=h.pads[0].tray
            assert sum(abs((r.x0+r.x1)/(2*U)-148.5-u)<.002 and abs((r.y0+r.y1)/(2*U)-92.5+v)<.002 for r in dots)==1
    for k,count in [('Pins',77),('Through',44),('Bench',59),('Index',273),('Cut',140)]:assert len(read(OUT/(k+'.csv')))==count
    info=dict(pages=41,links=len(links),min_type_pt=round(tiny,3),boards=2,headers=26,pins=len(a.ports),
              crimp_contacts=sum(len(h.pads)for h in a.headers.values()if h.contact),internal_leads=59,
              uses_X51_after_tray=sorted(a.jumps),tray_rails=len(a.rail),x51=len(a.x51),wire_rows=len(a.lines),
              blank_ids=len(a.cuts),label_regions_read=2*len(a.tags),queries=len(a.catalog),
              scope='Cold assembly reference. No physical keying, crimp, continuity or safety result.',
              sha256={p.name:sha(p)for p in [BOOK,CARD,labels,*sorted(OUT.glob('*.csv'))]})
    (OUT/'Checks.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print(info)
def main():
    a=Kit();OUT.mkdir(exist_ok=True,parents=True)
    tray(a)
    q=Sheet(BOOK,'Drive    /    接线与端标','P')
    front(q,a);panel(q,a,'S2');panel(q,a,'FIO');bridge6(q,a)
    for data in BUNDLES[1:]:pair(q,a,data)
    for i in (16,17):rail(q,a,i)
    via(q,a)
    for i in range(19,34):record(q,a,i)
    for i in range(34,41):material(q,a,i)
    stock(q,a);q.save();exports(a);check(a)
if __name__=='__main__':main()
