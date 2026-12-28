"""Build the full-size reversible service guide drawings and bench links."""
from .paper import *
from .stand_book import dim,vdim,cell,cross,leader,n,pointer
from .export import writecsv
from a350.bench import PASS
from a350.transfer_spec import GROUPS
import json
D=ROOT/'wiring'/'Transfer'
FOOT='单位 mm    /    F 台面穿台接线    /    工程样机    /    按实物复核外径、接头、载流和弯曲半径。断能后配作'
def data(key):return read(D/(key+'.csv'))
def begin(q,title,sub):
    q.begin('穿台接线    /    '+str(q.num+1).zfill(2),title,sub,FOOT,getattr(q,'edition','P1-H'))
def fig(q,name,x,y,w,h):
    path=IM/(name+'.png')
    if not path.exists():raise FileNotFoundError(path)
    return q.img(path,x,y,w,h)
def intro(q):
    begin(q,'台面以下，直到柜内和机侧预留口','H 与 F 版台面、CP01 直流板和 CP02 气路板配套。穿台处保持线管连续，段与段的坐标交点只用于定位。')
    fig(q,'HRoute',13,36,207,155)
    q.band(13,198,207,'三册对照使用','F   /   H   /   CP')
    for j,(t,a)in enumerate([
        ('加工前','F 11 给出台面通孔，H 02 单列底部盲孔，H 03–04 为分体件。穿台护套按 Cell/Bench 制作。'),
        ('接线前','按 H 05 排束，H 06–07 落槽，H 08–09 按芯复算。逐点接线和压接依 Cabinet 的端位表与 CP 接线册。'),
        ('关盖前','H 10 按次序装配和检查。防松、线缆固定、软管防拔、接头净空和实际弯曲半径均须在实物复验。')]):
        cell(q,13,209+22*j,207,j+1,t,a,22)
    x=229;w=178
    q.band(x,38,w,'H 新增领料','合计 74 件')
    records=data('Parts')
    assert sum(int(r[2])for r in records)==74
    q.tbl(x,50,[18,50,16,23,21,50],['代号','名称','数量','材料','工序','外包 X × Y × Z'],
       [[i,b,k,m,c,' × '.join(map(n,(u,v,z)))if i[1].isdigit()else note]for i,b,k,m,c,u,v,z,_,note in records],10.5,9.7,em=(0,2))
    q.notice(x,184,w,39,'导向与承托',
        '十二件 POM-C 零件配十四个半衬。每颗螺钉配一只平垫。线束的轴向固定由两端另设的应变消除承担，H 导向块不能承受牵拉。软衬装上后应能检查外皮并单独更换。',size=10.4)
    q.notice(x,229,w,43,'下料按同一份清单',
        'H 模型的 21 段线取自 Cabinet/Cut.csv。不要再加一次长度。五条气管、八条柜间线束按 CP 表领。带插头的成品先查插头能否过未装护套的板孔，不得剪去原厂端。',co=B,bg=PB,size=10.4)
def bottom(q):
    begin(q,'W30-F    /    20 个反面螺孔','本图和 W30-F-BACK.dxf 都按俯视世界坐标。只给出反面底孔，正面通孔模板见 F 11。翻面装夹后须以基准孔确认机床的变换。')
    probes=data('Taps')
    X=lambda x:17+(float(x)+600)*.2
    Y=lambda y:55+(630-float(y))*.2
    q.text(17,45,'俯视  1∶5    /    穿透显示反面红点    /    +Y 向台后',11,R,'Bold')
    q.rect(17,55,240,192,LG,BK,.3,3.2)
    q.line(X(-350),Y(0),X(350),Y(0),L,.17,(3,1))
    q.line(X(0),Y(-290),X(0),Y(455),L,.17,(3,1))
    for id,x,y,d,*_ in read(ROOT/'support'/'W30-F.csv'):
        q.circle(X(x),Y(y),float(d)/10,WT,L,.23)
    for cod,x,y,*_ in probes:
        q.circle(X(x),Y(y),.7,R)
    for tag,(x,y,*_)in PASS.items():
        u,v=X(x),Y(y)
        if tag=='P0':leader(q,[(u+4,v+3),(u+12,v+13),(u+28,v+13)],'P0')
        if tag=='D1':leader(q,[(u,v-2),(u,v-13),(u+6,v-13)],'D1')
        if tag=='D2':leader(q,[(u+3,v),(u+13,v-7),(u+29,v-7)],'D2')
        if tag=='V':leader(q,[(u-4.5,v),(u-15,v+6),(u-23,v+6)],'V')
    cross(q,X(0),Y(0),3,R)
    q.text(X(0)+5,Y(0)+6,'J1   /   0, 0',9.8,R,'Mono')
    for tag,part,x,y,z,a,b,h in data('Hangers'):
        u,v=X(x),Y(y)
        if tag=='V1':leader(q,[(u+1,v),(u+11,v-5),(u+19,v-5)],tag)
        else:leader(q,[(u-1,v+3),(u-1,v+10),(u+7,v+10)],tag)
    q.notice(58,110,158,48,'底面入口 Z = −98    /    向 +Z 进刀',
        'Ø3.3 直壁深 8。M4 × 0.7–6H 有效牙深目标 6.5。台面厚 12，直壁到底余厚 4，钻尖另计。配作时控制最大总深，严禁穿出。沉口和不完整牙不得削减旋入长度。',size=10.5)
    q.text(17,257,'台面左前角  (−600, −330)    /    右后角  (600, 630)    /    通孔仅作定位参照',10.8,BK,'Bold')
    q.para(17,265,'每孔按 Taps.csv 记录实测牙深、螺纹量规结果和紧固状态。DXF 内无台面轮廓，禁止单独居中或将底孔文件叠加为通切层。',240,10,5.7,T,end=275)
    q.tbl(267,39,[32,32,32,28,16],['孔位','世界 X','世界 Y','净边距','验'],
       [[a,n(x),n(y),d,'']for a,x,y,_,_,_,_,_,_,d,*r in probes],9.53,10.,em=(0,),box=True)
    q.para(267,248,'净边距按相邻底孔或通孔的理论圆计算，攻丝外径、倒角和装夹误差另核。加工位置以 DXF 及 Taps.csv 为准。图中红点已放大。',140,10.3,5.7,T,end=274)
def blocks(q):
    begin(q,'H01–03 导向块与 H11–13 半衬','图示为一个半件。每组各取两件，第二件绕 Z 旋转 180°。相同孔距，两半均朝台面一侧沉避。V 一组配两对半衬。')
    def half(x,y,g,s):
        w,dx,r,xs,od=GROUPS[g];rad=od/2+(.1+2+.15 if g=='P0'else .1+1.8+.15)
        left=x-w*s/2
        q.rect(left,y-18*s,w*s,17.75*s,PB,BK,.32,s*2.5)
        def arc(u,r,c,fill,stroke=.3):
            a=math.asin(.25/r)
            q.lines([(u+r*s*math.cos(t),y-r*s*math.sin(t))for t in (a+(math.pi-2*a)*i/80 for i in range(81))],c,stroke,False,fill)
        arc(x,r,G,WR)
        for u in xs:arc(x+u*s,rad,BK,WT)
        for u in xs:
            cross(q,x+u*s,y,3,B)
            q.line(x+u*s,y-19*s,x+u*s,y+5,L,.13,(3,1))
        for d in (-dx,dx):
            q.circle(x+d*s,y-10*s,2.25*s,WT,BK,.26);cross(q,x+d*s,y-10*s,6)
        q.line(left-2,y,left+w*s+2,y,T,.18,(3,1,.5,1))
        dim(q,x-dx*s,x+dx*s,y-10*s,-12*s,n(2*dx))
        q.text(x,y+8,'宽 '+n(w)+'    /    孔距 '+n(dx*2)+'    /    沉避 Ø'+n(2*r),10.4,T,'Bold','C')
    for j,(g,label,n0)in enumerate([('P0','H01   /   P0','2 PCS'),('D','H02   /   D1 + D2','4 PCS'),('V','H03   /   V','2 PCS')]):
        a=38+j*79
        q.band(13,a,151,label,n0);half(88,a+63,g,2.)
    q.band(175,38,232,'俯视 2∶1    /    取理论缝中心为 X0、Y0','POM-C')
    q.tbl(175,50,[25,30,34,43,35,30,35],['块','衬','槽心 X','槽直径','衬内径','衬外径','肩直径'],
       [[k,l,u,n(r),n(i),n(e),n(f)]for g,k,l,w,b,s,u,d,r,i,e,f in data('Profile')],9.85,10.2,em=(0,1))
    q.para(175,98,'每块外形 Y = +0.25 至 +18，四角 R2.5，厚 14。安装孔 2 × Ø4.5 通，中心 X 对称、Y = 10。槽心 Y = 0。上口沉避与理论缝同心，取 X = 0，自台面侧去深 2。',232,10.6,6,T,end=114)
    q.band(175,119,232,'半衬局部纵剖    /    径向取 H11，轴向共用','5∶1',B)
    # X in this diagram measures distance from the axis. Z = 0 is the block underside.
    x=184;y=205;s=5
    def rect(a,z,b,Z,c):q.rect(x+a*s,y-Z*s,(b-a)*s,(Z-z)*s,c,BK,.21)
    rect(13.75,0,22.5,12,PB);rect(22.5,0,25,14,PB)
    q.lines([(x+r*s,y-z*s)for r,z in [(11.6,-1.2),(14.55,-1.2),(14.55,-.1),(13.6,-.1),(13.6,12.1),(14.55,12.1),(14.55,12.8),(11.6,12.8)]],BK,.24,True,'DDB567')
    q.line(x,y-73,x,y+11,T,.2,(3,1,.5,1));q.text(x+3,y-56,'轴线',9,B,'Bold')
    q.line(x-4,y,x+133,y,T,.17,(3,1))
    q.text(x+4,y-2,'Z = 0',9,T,'Mono')
    vdim(q,y-70,y,x+125,8,'14')
    vdim(q,y-60,y,x+112.5,-9,'12')
    leader(q,[(x+69,y-62),(x+60,y-68),(x+47,y-68)],'Z 12.8')
    leader(q,[(x+70,y+4),(x+55,y+11),(x+44,y+11)],'Z −1.2')
    leader(q,[(x+60,y-16),(x+39,y-24),(x+23,y-24)],'TPU',G)
    q.para(347,142,'衬筒外径段上下肩之间净距 12.2。下肩 Z = −1.2 至 −0.1，上肩 Z = 12.1 至 12.8。衬套取 Y ≥ 0.2 的半环。',60,10.3,5.85,T,end=207)
    q.notice(175,228,232,44,'配作顺序',
        '先试打一对衬，清除毛刺并检查层间结合。用实物检查护套尾缘、外皮、接头与分缝。块间留 0.5，半衬间留 0.4。装在 Z = −112 至 −98，法兰向外可靠落座，螺钉旋入台面名义 5.2。按实测总外径修订内衬，禁止用螺钉强拉合缝。',size=10.4)
def hang(q):
    begin(q,'V1 与 V2    /    视觉线中段吊夹','沿局部 +Y 看。局部 +Y 顺着线缆向机侧预留点，+Z 指向台面。局部 +X 与世界 +X 的俯视夹角以逆时针为正。')
    q.band(13,38,137,'H04 正视    /    H05 缩短 52','1.5∶1')
    s=1.5;x=84;y=256
    def box(a,b,c,d,m=PB):q.rect(x+a*s,y-d*s,(c-a)*s,(d-b)*s,m,BK,.25)
    box(-33,114,33,128)
    box(-16,.25,16,114)
    box(-16,-10,16,.25,WR)
    q.rect(x-6.75*s,y-.25*s,13.5*s,.5*s,WT,BK,.16)
    q.circle(x,y,5.2*s,WT,BK,.27);q.circle(x,y,5.05*s,'D7A546');q.circle(x,y,3.25*s,WT,BK,.23)
    q.line(x-41,y,x+41,y,T,.17,(3,1));cross(q,x,y,4)
    for d in (-25,25):
        for off in (-2.25,2.25):q.line(x+(d+off)*s,y-128*s,x+(d+off)*s,y-114*s,T,.18,(1.8,1))
        q.line(x+s*d,y-130*s,x+s*d,y-110*s,L,.16,(3,1,.5,1))
    for d in (-10,10):
        for off in (-1,1):
            q.line(x+(d+off*2.25)*s,y+10*s,x+(d+off*2.25)*s,y-.25*s,T,.18,(1.8,1))
            q.line(x+(d+off*1.65)*s,y-.25*s,x+(d+off*1.65)*s,y-13.25*s,T,.18,(1.8,1))
        q.line(x+(d-1.65)*s,y-13.25*s,x+(d+1.65)*s,y-13.25*s,T,.18,(1.8,1))
    dim(q,x-25*s,x+25*s,y-128*s,-11,'50')
    vdim(q,y-128*s,y,x-33*s,-11,'128   /   76')
    vdim(q,y-128*s,y-114*s,x+33*s,7,'14')
    dim(q,x-16*s,x+16*s,y-22*s,-12,'32')
    q.text(x,y-97,'H04',13,BK,'Mono','C')
    q.text(x,y-88,'H05',13,BK,'Mono','C')
    leader(q,[(x+6,y-4),(x+29,y-21),(x+40,y-21)],'H13',G)
    leader(q,[(x+21,y+11),(x+29,y+6),(x+40,y+6)],'H06')
    fig(q,'HVideo',155,36,146,102)
    for i,(code,title,body)in enumerate([
      (1,'上座','总宽 66，沿 Y 厚 12，俯视四角 R2。两孔 X = ±25，Y = 0，Ø4.5 通。'),
      (2,'竖臂','宽 32，沿 Y 厚 12，底面 Z = +0.25。孔 X = ±10。自下攻 M4 × 0.7，底孔 Ø3.3 深 13，有效牙深至少 10.5。')]):
        cell(q,307,38+i*46,100,code,title,body,45)
    q.tbl(155,142,[19,23,26,28,28,42,43,43],['线口','上件','中心 X','中心 Y','中心 Z','局部 X 方位角','线缆方位角','台底至线心'],
        [[a,b,n(x),n(y),n(z),n(r)+'°',n(u)+'°',n(v)]for a,b,x,y,z,r,u,v in data('Hangers')],9.5,10.,em=(0,1,7))
    q.band(155,178,252,'H06    /    两只相同   ·   POM-C','配 H13 两半')
    q.para(155,193,'下盖外形 32 × 12 × 10.25。以线心为原点，底面 Z = −10，贴合面 Z = +0.25。中间宽 13.5 去深 0.50，左右各留下 9.25 宽的支承面。两孔 X = ±10，Y = 0，Ø4.5 通。上件与下盖前后齐平，槽径均为 Ø10.4，轴线沿局部 Y 方向贯穿。',252,10.6,6,T,end=216)
    q.notice(155,220,252,52,'先装上件，再侧放线和衬，最后装下盖',
        '每条线用一对 H13，衬套两肩跨过 12 厚的座体。两侧支承面贴合后，中间分缝仍保留 0.5。每组上下各两枚 HS4 和 HW4，名义旋入台面 5.2，旋入吊夹 8.95。POM 件先试配螺纹并做保持力试验，选定紧固与防松工艺，禁止沿用钢件拧紧扭矩。',size=10.6)
def color(t):
    if t.startswith('AX-'):return 'B91E34'if int(t[-2:])%2 else '222630'
    return {'SL7':'596777','SL8':'6B829A','EM':'242735','C01-A':'286DAA','C02-A':V,
      'AH3':'628696','AH4':'475C6A','AHLOCK':'D69826','AHUNLOCK':'BD263E','AH5':'267CB6',
      'D1':G,'D2':G,'CAM-USB':BK,'LDR-24':'766644'}.get(t,'354C5B')
def short(t):
    return {'AH3':'3','AH4':'4','AH5':'5','AHLOCK':'LOCK','AHUNLOCK':'UNLOCK','C01-A':'C01','C02-A':'C02'}.get(t,t.removeprefix('AX-'))
def pack(q,records=None):
    begin(q,'主束 P0    /    出口截面与分线','从台上向下看。截面中心 (−510, −117, −126)。图中上方为世界 +Y，右方为世界 +X。表内给出各自中心相对截面中心的偏移。')
    if records is None:records=data('P0')
    fill=100*sum(float(t[6])**2 for t in records)/23**2
    neighbour=min(float(t[9])for t in records);outside=min(float(t[7])for t in records)
    x=113;y=147;s=8
    q.band(13,38,201,'俯视 8∶1    /    Ø23 名义束径','22 个截面')
    q.circle(x,y,11.5*s,LG,BK,.42)
    for tag,group,a,b,u,v,d,g,near,l in records:
        X=x+float(u)*s;Y=y-float(v)*s
        r=float(d)*s/2
        q.circle(X,Y,r,color(tag))
        q.circle(X,Y,r-1.13,'',WT,.18)
        q.text(X,Y+1.6,short(tag),15 if len(short(tag))<=3 else 12.6,WT if tag!='AHLOCK'else BK,'Mono','C',r*1.65)
    q.text(20,63,'+Y',11,T,'Mono')
    q.line(23,82,23,67,T,.26);pointer(q,23,67,0,-1)
    q.line(23,82,38,82,T,.26);pointer(q,38,82,1,0)
    q.text(40,83.3,'+X',11,T,'Mono')
    q.para(13,250,'两排动力从 01 到 12，奇数为正、偶数为回线。中排从左到右为负压 B、负压 A、解锁、锁定、开爪。CAN 按整对画一个截面，颜色仅用于分组。',201,10.6,5.8,T,end=275)
    q.tbl(222,38,[34,28,29,25,34,35],['线管号','偏移 X','偏移 Y','外径','至外包络','相邻净距'],
       [[k,n(u),n(v),n(d),n(g),n(f)]for k,t,a,b,u,v,d,g,h,f in sorted(records,key=lambda r:(-float(r[5]),float(r[4])))],7.92,9.85,em=(0,))
    q.notice(222,227,185,46,'装配前试束',
        f'圆截面面积占比 {fill:.2f}%，理论最小邻距 {neighbour:g}，至外缘最小 {outside:g}。实测含护套、屏蔽与包扎的束径。若不能自由装入，调整衬套和夹具并重查几何，不能压扁管子或解开双绞。',size=10.2)
def ends(q,a=None):
    begin(q,'21 段走线    /    从 Z = −126 至槽口或现场','从 H 05 的标记点开始辨认。坐标 X、Y、Z 采用世界坐标，U、V、N 采用 CP01 柜板图。R 为图中中心线半径，实体外径和实物允许弯曲半径需另核。')
    if a is None:a=data('Leads')
    q.tbl(13,38,[25,24,18,20,21,21,23,23,21,17,17,17,18,15,22],
       ['轨迹','下料号','起','终','起 X','起 Y','止 X','止 Y','止 Z','U','V','N','外径','R','段长'],
       [[*t[:4],*['—' if t[i]=='—'else n(t[i])for i in (4,5,7,8,9,10,11,12,13,14,15)]]for t in a],9.58,9.8,em=(0,3,14),pad=1.8)
    q.para(13,259,'路径还原见 Paths.csv。LINE 用两端点，ARC3 用首点、弧上中点、终点。段长由直线和圆弧算出。SITE 为预留坐标，落实设备位置后用原厂线核对余量。',302,10.25,5.85,T,end=275)
    x=325;w=82
    for i,(title,body)in enumerate([
      ('P0 → C88','动力按轴成对，分两排落在竖槽上口。布好动力回线，逐对检查正负与独立保护。'),
      ('P0 和 D → C81','两对 CAN、EM、SL7、SL8 和 D1、D2 自上面进横槽。柜间八根线同在这一侧。'),
      ('V1 → PC','黑色为相机成品线。经 H04，下垂到机侧预留点后连续接 PC。保留两端插拔空间。'),
      ('V2 → PD4','灯线经 H05。包含 300 自带线与拟用 2 m 延长线。在端口附近另固定接头，避开折弯。')]):
        cell(q,x,38+47*i,w,i+1,title,body,46)
    q.notice(x,229,w,44,'与电磁阀区分',
        '这里的 V1、V2 是穿线轨迹。气路阀线编号以 HA- 开头。',size=10.3)
def entry(q,leads=None):
    begin(q,'C81 与 C88    /    进槽落点','从台面向下看。柜板贴合面 N = 0，向前为 +N，向右为 +U。画出进线外包与目标位置。图示槽壁按无齿外包处理，须按实物槽齿配作。')
    records=[(i[0],i[3],float(i[10]),float(i[12]),float(i[13]))for i in (leads if leads is not None else data('Leads'))if i[3]!='SITE']
    d={k:float(od)for k,od,*r in read(ROOT/'wiring/Cabinet/TubeGeometry.csv')}
    end={k:(float(x)+540.,25.-float(y))for k,_,_,_,_,_,_,x,y,z in read(ROOT/'wiring/Cabinet/TubePath.csv')if k.startswith('HA-')}
    records.extend((k,'C81',u,v,d[k])for k,(u,v)in end.items())
    assert len(records)==27
    q.band(13,38,281,'C81   /   U = 75 至 725，图示起端   ·   V = 29','俯视 2∶1',B)
    q.band(304,38,103,'C88   /   V = 44.5','2.5∶1')
    for k,a,top,s,lo,hi in [('C81',13,56,2,75,215),('C88',305,56,2.5,24,64)]:
        wd=s*(hi-lo)
        q.rect(a,top,wd,60*s,LG,T,.34)
        q.line(a,top+53*s,a+wd,top+53*s,G,.25,(4,1))
        for u in range(math.ceil(lo/10)*10,int(hi),10):
            x=a+s*(u-lo);q.line(x,top,x,top+60*s,GR,.18,(3,1))
            q.text(x,top-2.3,u,9.7,T,'Mono','C')
        for v in (10,20,30,40,50):
            y=top+s*v
            q.line(a,y,a+wd,y,GR,.18,(3,1))
            q.text(a+1.5,y-1,v,9,T,'Mono')
        p=sorted([r for r in records if r[1]==k],key=lambda r:(r[2],r[3]))
        for i,(id,_,u,v,d)in enumerate(p):
            x=a+(u-lo)*s;y=top+v*s
            q.circle(x,y,s*d/2,color(id))
            if k=='C88':
                q.text(x,y+1,short(id),8.6,WT,'Mono','C')
                if v==37.:
                    q.line(x,y-s*d/2-.8,x,top+s*27,T,.16)
                    q.text(x+1,top+s*27-1,n(u),8.7,BK,'Mono',rot=90)
            else:
                if id=='D1':
                    q.line(x-2,y-3,x-9,y-12,T,.2)
                    q.text(x-10,y-12,'D1',9.5,G,'Bold','R')
                    continue
                upward=(v<=31)
                stop=top+s*(19 if upward else 57)
                dx=(i%2*2-1)*3 if u<126 else 0
                q.line(x,y+(-1 if upward else 1)*s*d/2,x+dx,stop,T,.18)
                q.text(x+dx,stop+(-2 if upward else 5),id,9.3,color(id),'Bold','C',15)
                if upward:q.text(x+dx,stop-7,n(u),9.1,T,'Mono','C')
    q.para(13,185,'标号 HA 开头为柜间线。上沿数字为 U，左列为 N，单位 mm。C81 前排 N = 48，D1、D2 分列 N = 38、37。柜间线 N = 30。',281,10.5,5.8,T,end=203)
    q.para(305,216,'奇数 N = 37，偶数 N = 42。标号只显示 AX- 后两位。两侧槽壁、齿根、盖扣和实际直径均需试配。',101,10.3,5.9,T,end=246)
    q.notice(13,207,132,65,'C81 从侧壁入线',
       '按实物选用相邻开口，去必要的分隔齿，保留槽底和端部支承。修圆、护边，试盖后复核弯曲和线号可读性。不要按图中的小圆逐根钻孔。',size=10.4)
    fig(q,'HPower',150,199,145,76)
    q.para(305,251,('严禁用槽盖压线定位。实装改位后再核 H 08–09 的长度及分芯空间。'if leads is None else '勿用槽盖压线。改动入槽位置后须复测分芯空间，按 Drive 的备料键重新核长。'),101,10.2,5.8,T,end=274)
def cores(q,i):
    begin(q,'逐芯核长    /    '+('六轴供电、CAN 与视觉'if i==0 else '限位、末端和工具架'),
       '线号和两端取自柜板版 WireList.csv。台下列从截面到槽口，槽内为转接估值。表中备料为共享下料组原有长度。多芯线、双绞与成品只按组领一次。')
    reserve={r[0]:r for r in data('Reserve')}
    records=[]
    for r in data('Cores'):
        id,key,group,A,Z,lane,up,bore,h,to,total,stock,rest=r
        isA=key.startswith(('AX-','C01','C02','CAM','LDR'))
        if isA!=bool(1-i):continue
        slack=reserve[key][7]
        extra=float(rest)-float(slack)
        records.append([id,key,group,A,Z,lane,*map(n,[up,bore,h,to,total,stock,slack,rest,extra]),''])
    records.sort(key=lambda v:(v[1],v[0]))
    assert len(records)==18+2*i
    widths=[23,24,25,32,33,36,24,21,21,22,24,21,19,25,24,13]
    q.tbl(13,38,widths,['线号','轨迹','下料','A 端','B 端','槽位','台上','穿台','台下','槽内','合计','备料','保留','总余','净余','验'],
       records,9.27,9.7,em=(0,2,14),box=True,pad=1.68)
    if i==0:
        q.notice(13,224,194,48,'先用引线试走第六轴正极',
           'AX-11 至端合计 2993.77。原备料 3210，扣除 205 预留后约余 11.23。实测端口、活动段、压接、标记和检修弯的总需求。若不足就重新定长备料，不能靠牵拉或拼接补足。',size=10.25)
        q.notice(213,224,194,48,'同组两芯取长边',
           '每路红黑各一根。C01-A、C02-A 保持双绞至分岔，实物外径与屏蔽层单独核实。LT-04 与 LT-05 模型到 SITE 为止，后段就地布置到控制器和 PC，禁裁线。',co=B,bg=PB,size=10.25)
    else:
        q.notice(13,240,394,32,'接线前复核',
           '合计与分项分别取整，净余为总余减去原预留。同组以需求最长芯为准。三线传感器逐一核对电源、回线和信号。成品线多出的部分在静止区域按弯曲要求固定，避免回贴到活动段。校对结果签在 Cabinet/Continuity.csv。',size=10.3)
def order(q,tools=None):
    begin(q,'装入顺序和工具空间','断开、隔离并确认无残余危险能量。先独立支撑各重物和机械臂，确认气源隔离、残压释放和工具承托。由有资质人员制定现场操作方法。')
    w=179
    for i,(t,a)in enumerate([
      ('台面与底钉','先配作反面盲孔，再按 F 册安装台面和上部。拧好 S8-01 至 12。两块柜板此时不挂入。'),
      ('穿台与护边','先用实物接头试过孔，全程保护锐边。按组穿好，装护口并检查开缝。P0 的管与线在标记处分开，确认没有扭绞。'),
      ('合上导向块','装半衬、两侧导向块和吊夹，复核 V1、V2 不交错。线管暂时放在背板轨迹外，不准悬挂牵扯接口。'),
      ('装柜板','按 F 13–14 安装并托住柜板，先处理受遮挡的螺钉，再做接头和槽内分芯。检修反向进行，先拆掉关联线管。'),
      ('按组终接','核对端子和压接工装。单独标记两端。气管依 CP 表连续走到主盘，确认锁和解锁口。复核静止段固定。'),
      ('交验','逐点查对线号与回线，按工艺验证绝缘、联结和防护。气密、弯曲和动态净空另验。未验收保持断能。')]):
        cell(q,13,38+i*38.8,w,i+1,t,a,38)
    x=200
    fig(q,'HGuide',x,37,102,77);fig(q,'FSlot',306,37,101,77)
    hits=[r for r in (tools if tools is not None else data('Tools'))if r[-2]]
    assert len(hits)==9
    q.band(x,120,207,'已接线后有遮挡的 9 个位置','外径 9.2   /   深 118')
    q.tbl(x,132,[31,160,16],['螺钉','模型中的遮挡物','验'],[[r[0],r[-2],'']for r in hits],8.7,9.45,box=True,em=(0,))
    q.para(x,227,'表中九处先装。H-D1-1 和 H-D1-2 均须让开 AHLOCK。工具按同轴圆柱检查，未计入手柄、手、真实插头和软管移动。',207,10.3,5.9,T,end=244)
    for y,labels in [(252,['试装编号','复核人']),(268,['遗留项','日期'])]:
        for u,t in zip([200,308],labels):
            q.text(u,y,t,10.8,R,'Bold');q.line(u+24,y+.7,u+96,y+.7,T,.2)
def main():
    import fitz
    q=Sheet(D/'A350-Transfer.pdf','A350    /    穿台、导向件与柜端接线','H')
    for f in (intro,bottom,blocks,hang,pack,ends,entry):f(q)
    cores(q,0);cores(q,1);order(q)
    q.save()
    tmp=ROOT/'build'/'transfer-compressed.pdf';tmp.parent.mkdir(parents=True,exist_ok=True)
    with fitz.open(q.path)as raw:
        raw.rewrite_images(dpi_threshold=5000,dpi_target=4600,quality=95)
        raw.save(tmp,garbage=4,deflate=True,no_new_id=True)
    with fitz.open(q.path)as src,fitz.open(tmp)as p:
        assert len(src)==len(p)==len(p.get_toc())==10
        for a,b in zip(src,p):assert a.get_text()==b.get_text()
    tmp.replace(q.path)
    audit(q.path)
    writecsv(D/'Pages.csv',['页码','内容'],[[f'H {i:02}',s]for i,s in enumerate(q.pages,1)])
if __name__=='__main__':main()
