"""Shop traveller for Q1-C. All line IDs and lengths come from the released records."""
import math,json,csv
import numpy as np
from .paper import *
from .qc_drawing import hlr_view,within,vector,axis,Plan
from .stand_book import dim,vdim,cross,pointer,leader
from .b99_book import link
from .q1_lines import D
from a350 import fan,linebook
from a350.fancheck import validate
from .comb import read_runs
WIR=ROOT/'wiring'/'Wrist'
CP=ROOT/'wiring'/'Cabinet'
QC=ROOT/'mechanical'/'Interface'
BN=D/'Bench'
BOOK=D/'A350-Q1C.pdf'
FOOT='单位 mm    /    冷态样件    /    M01 外形与接口待订单图确认    /    隔离电气和气动能量，支稳所有重力件'
def rows(k,d=WIR):return read(d/(k+'.csv'))
def db(k,d=WIR):return {r[0]:r for r in rows(k,d)}
def results(k,d=WIR):return json.loads((d/(k+'.json')).read_text(encoding='utf-8-sig'))
def begin(q,title,note,sub='装配',foot=FOOT):
    q.begin(sub+'    /    '+str(q.num+1).zfill(2),title,note,foot,'Q1-C')
    link(q,13,11,45,26,1)
def dot(q,t,x,y,point,c=R,side=4.35):
    u,v=point
    q.line(x,y,u,v,c,.26);q.circle(u,v,.65,c);q.circle(x,y,side,c)
    q.text(x,y+1.2,t,9.3,WT,'Mono','C',side*1.64)
def chip(q,x,y,t,c=R,w=23):
    q.rect(x,y,w,6.8,c,r=1)
    q.text(x+w*.5,y+4.54,t,9.5,WT,'Mono','C',w-2)
def view(q,key,side,x,y,s,h=False,folder=None):
    vector(q,hlr_view(key,side,folder),x,y,s,hidden=h)
    return Plan(q,x,y,s)
def tick(n):return str(n).zfill(2)
def guide(q,x,y,w,text,n=1):
    for i,(k,v)in enumerate(text,n):
        c=R if i%2 else B
        q.circle(x+4,y+2.6,3.7,c)
        q.text(x+4,y+3.7,tick(i),9.35,WT,'Mono','C')
        q.text(x+12,y+3.9,k,11.5,BK,'Bold',maxw=w-14)
        y=q.para(x+12,y+11.,v,w-14,10.1,5.6,T)+4.9
    return y
def start(q):
    begin(q,'腕部装配与整站线表','适用于 W01E、E 版相机、Q1-C、F 台架和 CP 双柜。适配 C6、B99 和 P11。图号 QW，页首 A350 返回目录。','工序导航')
    q.img('Q1Fan.png',13,39,215,145)
    q.img('Q1Comb.png',13,190,104,78)
    q.img('Q1Camera.png',122,190,106,78)
    x=239;w=168
    q.band(x,38,w,'从离机试装开始','按行跳转')
    entries=[(2,'看分解顺序与合装姿态'),(3,'核 A62Q 加工面、根部螺钉和电缆夹'),
        (4,'试装 Q61、Q62、Q63 与两只插头'),(5,'按 13 道工序试合，核对工具空间'),
        (6,'台下穿线，分出 M1 和第一只 CAN 三通'),(7,'按 P1 至 P5 截面排布和标线'),
        (8,'前臂退让、J5 形状与见证线'),(9,'K26 夹口八路，进夹弧和试衬见 33–34 页'),
        (10,'十条曲线长度、弯曲和三维端点'),(11,'11 至 14 页，按原比例核对投影与深度'),
        (15,'备动力线与 CAN 线，识别分支和终端'),(16,'腕端三束 14 芯、接头与柜端'),
        (17,'工具内接线、无源编码与五条气管'),(18,'冷态检查记录、资料与未决事项'),
        (19,'逐点表，盒内、柜装、保护、气路'),(35,'CR4 两组负载、触点回路和 26 处进线')]
    for i,(p,t)in enumerate(entries):
        y=50+i*10.85
        if i%2==0:q.rect(x,y,w,10.85,LG)
        chip(q,x+2,y+2.3,tick(p),B if i>=9 else R,14)
        q.text(x+20,y+7.15,t,10.5,BK,'Cn',maxw=w-25)
        link(q,x,y,x+w,y+10.85,p)
    q.notice(x,230,w,41,'新版图纸如何配套','柜内仍用 CP 电路、线标与管口，光学支承看 Light。裁料只按 Wrist/Cut.csv。同一备料键在逐点表出现多次时不能重复领料。先量实物与核批次，再做批量件。',size=10.3)
def parts(q):
    begin(q,'先试合支架，再安排快换盘','图示为独立样件。A61 作本次基准。移除电机、承压件、工具和软线，用两个 Ø12 × 48 假插头、一根 Ø16.8 × 38 直量棒试排。')
    q.band(13,38,256,'离机试装件','Bench / Q1-Exploded.step')
    within(q,'Q1-Exploded','I',15,51,250,150,folder=BN)
    x=280;w=127
    q.band(x,38,w,'装好后从 −d 看','J6 局部')
    within(q,'Q1-Fit','F',x+9,53,w-18,111,folder=BN)
    axis(q,x+11,158,'u','v',11,11)
    q.tbl(x,170,[28,16,83],['图号','件数','核对物料与用途'],[
        ['A61','1','末轴法兰，沿用件'],['A62Q','1','7075-T6，替换原 A62'],['K26','1','沿用半夹盖，成对试合'],
        ['Q61','1','PA12 随动座，先装'],['Q62','1','PA12 压盖，后装'],['Q63','4','TPU 半环，每口两片'],
        ['QN3','2','对边 5.5，名义厚度 2.4'],['螺钉','8','四组两颗，详见 05 页'],
        ['量样','3','占位件，装机前取出']],9.8,10.1,em=(0,),align=(1,))
    q.band(13,209,256,'插头的定位顺序','图示位移只为分清零件')
    for j,(code,t,co)in enumerate([('Q61','托座',BK),('2 / 4','内衬',V),('LS7 / 8','假插头',B),('1 / 3','外衬',V),('Q62','压盖',R),('M3','螺母与螺钉',G)]):
        xx=14+43*j
        chip(q,xx,225,code,co,36)
        q.text(xx+18,239.4,t,10.1,BK,'Bold','C',35)
        if j<5:q.line(xx+36.7,228.4,xx+41.7,228.4,L,.37);pointer(q,xx+41.7,228.4,1,0,T)
    q.notice(13,249,256,23,'量样是离机试合用的外形参考','安装前拆除全部量样。真实插头及锁紧套按最大实测外形重查夹持和插拔。Q63 编号为装配位号后缀。',size=10.05)
def root_part(q):
    begin(q,'A62Q    /    两个新增通螺纹和三组紧固面','采用 J6 局部坐标，u = X，d = Y，v = Z。对接确认包用 A61 端面作零点，换算时仅 d 减 99。孔深从表列入口沿法向的反向量。')
    q.band(13,38,96,'从 −d 看','u、v')
    p=view(q,'A62Q','F',62,5,2.2,True)
    for j,(u,v)in enumerate([(-7,-27.8),(7,-27.8),(0,-102.45),(0,-75.55),(0,-43),(0,-59)],1):
        a,b=p(u,v);cross(q,a,b,1.7,R)
        dot(q,j,23 if j in (1,3,4)else 101,b+(-3 if j<=2 else 0),(a,b),R if j>=5 else B)
    dim(q,*[p(t,0)[0]for t in (-7,7)],p(0,-24.5)[1],-7,'14')
    dim(q,*[p(t,0)[0]for t in (-12,12)],p(0,-105.9)[1],10,'24')
    axis(q,30,266,'u','v',12,11)
    q.band(115,38,89,'从 +u 看','d、v')
    p=view(q,'A62Q','R',-40,5,2.2,True)
    x1,y1=p(78.5,-24.5);x2,y2=p(97,-105.9)
    dim(q,x1,x2,y2,10,'18.50')
    vdim(q,y1,y2,x2,15,'81.40')
    y3=p(86,-43)[1];y4=p(86,-59)[1]
    vdim(q,y3,y4,x1,-10,'16.00',R)
    a,b=p(97,-89);cross(q,a,b,4.8,B)
    q.text(156,260,'轴心 d 97 / v −89',10.2,B,'Bold','C')
    x=214;w=193
    q.band(x,38,w,'图号 A62Q    /    孔表','STEP 为形状依据')
    names=[]
    for k,j,u,d,v,i,a,b,o,z,t,th,desc in rows('Drill',QC):
        if k!='A62Q':continue
        names.append([j,u,d,v,'+d'if float(a)>0 else '−d',('Ø'+o if not t else t),z,th])
    q.tbl(x,50,[15,23,27,29,22,27,25,25],['号','u','d','v','入口','成孔','深度','类型'],names,10.2,10.4,em=(0,),align=(0,1,2,3,4,5,6,7))
    within(q,'A62Q','I',x+4,133,48,105,folder=QC/'STEP')
    guide(q,x+62,132,131,[
        ('01、02 从 −d 装','A62.01 与 .02 由后侧穿 Ø3.4，配 A61 的 16、17 孔。定位面和夹口避开厚涂层。'),
        ('03、04 配 K26','底孔 Ø2.5 深 11，有效牙 9。两力臂贴合后查 Ø19.8 合孔、边缘和夹紧方向。'),
        ('05、06 新增','从 +d 面加工 M3 通牙，底孔 Ø2.5，料厚 7.5。先复测 16 孔距和贴合面。')])
    q.notice(x,245,w,26,'改造旧件须核对实际版本','新件只加工 A62Q。旧件须核材料、孔位、厚度、边距及表面处理。不得在主盘、传感器或压力壁上加工。')

def support(q):
    begin(q,'Q61 支座、Q62 压盖与 Q63 软衬','两口分配给 LS7 与 LS8。以插头锁合后的最大包络试样。圆柱试合不检验电缆密封、原装插头或接触可靠性。')
    q.band(13,38,246,'从 +v 看    /    两半拆开','Q62 向右移开示意')
    fac=1.97
    p=view(q,'Q61','T',35,343,fac,True)
    pp=view(q,'Q62','T',61,343,fac,True)
    for i,d in enumerate((108.7,124.2)):
        x,y=p(95,d)
        xx=pp(95,d)[0]
        q.line(x-12,y,xx+11,y,B,.19,(4,1,1,1))
        q.text((x+xx)/2,y-1.45,'LS'+str(i+7),10.6,B,'Mono','C')
    for d in (97.,135.9):
        x,y=p(95,d)
        xx=pp(95,d)[0]
        q.line(x-25,y,xx+24,y,R,.18,(3,1,1,1))
        q.text((x+xx)/2,y-1.58,'M3',9.5,R,'Mono','C')
    dim(q,p(0,92)[0],p(95,92)[0],p(0,86)[1],10,'95 至对合面')
    axis(q,24,96,'u','d',12,12)
    chip(q,81,98,'Q61',R)
    chip(q,231,54,'Q62',B)
    vdim(q,p(0,135.9)[1],p(0,97)[1],p(85.5,97)[0],-12,'38.90')
    vdim(q,p(0,124.2)[1],p(0,108.7)[1],p(85.5,97)[0],-25,'15.50',B)
    q.band(13,195,246,'实配接口    /    同一加工基准','通孔直径 3.5')
    q.tbl(13,206,[23,20,27,27,27,19,22,81],['件号','孔号','u','d','v','从','厚','对应位置'],[
        [k,j,u,d,v,'+u' if a=='1' else '+d',z,'A62Q 新牙 '+str(4+int(j)) if k=='Q61' and int(j)<3 else 'Q62 按 d 定位，背面配 QN3']
        for k,j,u,d,v,a,b,c,o,z,*_ in rows('Drill',QC) if k in ('Q61','Q62')],9.15,10,em=(0,),align=tuple(range(1,7)))
    x=269;w=138
    q.band(x,38,w,'每个插头两片 Q63','从 +v 看')
    xy=(337.5,100.8)
    scale=6.25
    q.circle(*xy,scale*6.95,LG,BK,.36)
    q.circle(*xy,scale*6,PB,B,.26)
    for sg in (-1,1):vector(q,hlr_view('Q63','T'),*xy,scale*sg,V,sw=.34)
    cross(q,*xy,4.7,T)
    q.text(xy[0],xy[1]-6.4,'Ø12 假插头',10.6,B,'Bold','C')
    q.text(xy[0],xy[1]+10,'d 108.7 / 124.2',10.,BK,'Mono','C')
    q.text(276,101.8,'−u',10,BK,'Bold')
    q.text(400,101.8,'+u',10,BK,'Bold','R')
    dim(q,xy[0]-scale*6.95,xy[0]+scale*6.95,xy[1],54,'合孔 13.90')
    q.tbl(x,164,[40,42,56],['尺寸','名义值','实测'],[
        ['软衬内圆','R 6.03',''],['软衬外圆','R 6.90',''],['u 向两片分缝','0.30',''],['沿 v 高度','17.60',''],
        ['插头直身','Ø12 × 48',''],['螺母对边','5.5','']],9.05,10.2,em=(0,))
    q.notice(x,235,w,37,'确认插拔行程，勿夹转动部位','名义半径差仅 0.03 和 0.05，软衬图形无预压。按实测材料、外径和外形调整，复查分缝、插拔、压痕和防脱。独立核对锁紧套。')
def fit(q):
    begin(q,'离机试装    /    从 A61 到两枚压盖螺钉','“从”表示零件进入的位置。例如从 +d 装入，移动方向为 −d。行程为离机试样的计算起点，不是拆卸空间要求。')
    o=results('Bench',BN)
    q.band(13,38,155,'合装参考    /    双假插头','名义几何')
    within(q,'Q1-Fit','I',16,49,151,114,folder=BN)
    q.tbl(13,168,[30,36,23,24,42],['配件','每组两枚','夹厚','旋入','接收件'],[
        ['A62Q','M3 × 16','11','5','A61'],
        ['Q61','M3 × 12','6','6','A62Q'],
        ['K26','M3 × 22','14','8','A62Q'],
        ['Q62','M3 × 22','19','2.4','螺母，露 0.6']],9.2,10.15,em=(0,))
    q.notice(13,221,155,50,'试装工具与检查边界',
        '检查 Ø6.5 × 90 直杆和 11 宽、2.55 厚的薄扳手位置。螺栓按简化形状，未含人手、旋转工具、牙型和软材变形。扭矩、防松及塑料面压按材料和实件确定。试合后取出全部量样。')
    x=178;w=229
    q.band(x,38,w,'依次试装    /    冷态','实际无干涉再打钩')
    notes=['A62Q 靠住 A61','两颗 M3 × 16 依次试合','Q61 的根部两孔对正','先验直杆入口，再装两颗 M3 × 12',
        '试放直量棒，居中穿过合孔轴线','K26 盖住量棒，确认无台阶','装两颗 M3 × 22，不强压量棒',
        '两口各试一片内衬，位号 2、4','LS7 与 LS8 假插头直身居中','各扣一片外衬，位号 1、3',
        '合上 Q62，不夹住尾线','两颗 QN3 从上方贴靠 Q61','薄扳手扶稳，试两颗 M3 × 22']
    items=rows('Approach',BN)
    assert len(notes)==o['steps']==len(items)
    q.tbl(x,50,[15,45,18,19,119,13],['序','试装位号','从','行程','实际动作','检'],[
        [tick(int(j)),ids.translate({32:' / '}),side,fmt(float(t)),msg,'']for (j,k,ids,side,t,*_),msg in zip(items,notes)],9.25,9.8,em=(0,),align=(2,3),box=True)
    q.text(x,186.5,f"离机几何检查   {o['stations']} 个位置，{o['exact_pairs']} 对实体求交，工具 {o['tool_positions']} 处。超 0.001 mm³ 的冲突 {o['conflicts']} 处。",9.35,T,maxw=w)
    q.band(x,193,w,'回到实机，依次插入这些工序','与基础装配册合用')
    for i,(code,title,txt)in enumerate([
        ('F5–F6','先 A62Q，再 A61','先离机装根部两颗，从 J6 侧核止口，快换盘未装时锁 A61 六颗。'),
        ('F7 前','先装 Q61','两颗 M3 × 12 装完再交原厂配作。M8M 装后直杆入口被遮挡。'),
        ('F7–F8','按订单图配作','未核准 M01 外形与压力接口时停在端面，勿改主盘或气路。'),
        ('L1','K26 先穿再合','先理活动束和护层，压盖前不接 M8。确认管线向两端可退。'),
        ('LS7 / 8','先接插，再装衬','核对接头、直段和线标，最后扣 Q62。固定气路前查折弯。')]):
        y=205+i*13.25
        if i%2==0:q.rect(x,y,w,12.8,LG)
        chip(q,x+2,y+3,code,B if i<2 else R,26)
        q.text(x+32,y+7.6,title,10.1,BK,'Bold',maxw=39)
        q.text(x+73,y+7.6,txt,9.9,T,maxw=w-75)

def classcol(k):
    if k.startswith('AX'):return R if int(k[-2:])%2 else BK
    if k.startswith('C0'):return P
    if k.startswith('AH'):return V
    return B if k!='EM' else '405875'
def label(k):
    if k.startswith('AX-'):return k[3:]
    if k.startswith('C0'):return 'C'+k[2]
    return {'AHLOCK':'LK','AHUNLOCK':'UL','AH3':'A3','AH4':'A4','AH5':'A5'}.get(k,k)
def section(q,x,y,d,sc,data,names=('u','v'),number=9.5):
    p=Plan(q,x,y,sc)
    p.circle(0,0,d,LG,BK,.35)
    p.center(.53*d,.53*d)
    for k,a,b,od in data:
        a,b,od=map(float,(a,b,od));u,v=p(a,b)
        co=classcol(k)
        p.circle(a,b,od,co,co,.14)
        q.text(u,v+.116*number,label(k),number,WT,'Mono','C',od*sc-.75)
    if names:
        q.text(x+d*sc*.535+1,y+1.25,'+'+names[0],9.55,BK,'Mono')
        q.text(x,y-d*sc*.535-1.,'+'+names[1],9.55,BK,'Mono','C')
    return p
def key(q,x,y,wd):
    for j,(k,s)in enumerate([('AX-01','奇号动力正'),('AX-02','偶号回线'),('C01','双绞对'),('EM','工具八芯'),('SL7','锁位反馈'),('AH3','气管')]):
        xx=x+j*wd/6
        q.circle(xx+4,y+3.5,3.8,classcol(k))
        q.text(xx+4,y+4.44,label(k),8.7,WT,'Mono','C')
        q.text(xx+10,y+4.57,s,9.85,T,'Cn',maxw=wd/6-12)
def base(q):
    begin(q,'P0 穿台    /    先排 22 路，再从左侧转向基座','图左从台上往下看，右侧两图从 +X 向 −X 看。色块代表线组，数字 01 至 12 对应 AX 动力线号。所有截面均为放大图。','成形')
    q.band(13,38,156,'穿孔分配    /    Ø23','Z = −126')
    o=rows('P0');rr=read_runs();b=rows('CombCheck')
    assert len(o)==len(rr)==len(b)==22
    section(q,90,131,23,6.25,[(k,u,v,t)for k,_,a,c,u,v,t,*_ in o],('X','Y'),12.3)
    q.text(90,214,'孔中心 (−510, −117, −126)    /    通道占位',10.4,BK,'Bold','C')
    q.tbl(13,221,[47,29,34,46],['分配','通道 Ø','平段 Ø','根 / 对'],[
        ['AX 01–12','2.65','2.30','12 根单芯'],['C1、C2','3.20','2.60','2 对，均为 A 段'],
        ['EM、SL7、SL8','按外径','6.5 / 4.5','3 根成品'],
        ['A3–5、LK、UL','4.00','4.00','5 根气管']],10,10.05,em=(0,),align=(1,2))
    xx=181;w=226
    for i,st in enumerate([370.,424.]):
        x=xx+i*117.
        q.band(x,38,109,'s = '+fmt(st)+'    /    '+('分出 M1'if not i else '接 P1'),'X = '+fmt(st-424))
        dat=[(k,*t.cs(st),t.diam) for k,t in rr.items()if t.end>=st]
        section(q,x+52,101,22 if i else 23,3.98,dat,('Y','Z'),9.5)
    key(q,181,155,w)
    q.band(xx,169,w,'R70 转弯后，用实测外径核对余量','Comb.csv / CombCheck.csv')
    text=[('到折弯点','从 Z −126 直上至 −14，围绕 X −440、Z −14 的轴转 90°。孔中偏移 (a, b) 在平段变为 (b, −a)。从 X −440 再向 +X 走 16。'),
        ('过渡与分支','从 (−424, −117, 56) 向 +X 量 s。370 处分出 AX-01、02，C1 的 Y11 分支去 M1。C1 主干与其余 19 路到 424，保持 P1 标线 −45°。')]
    guide(q,xx,183,w,text)
    q.notice(xx,237,w,34,'预留空间不代表允许线径',
        f'平段计算最小线间距 {min(float(i[10])for i in b):.3f}，距外包络 {min(float(i[8])for i in b):.3f}，全段弯曲半径下界 {min(float(i[7])for i in b):.2f}。须另核护套、压接和分岔处的实际尺寸。颜色仅用于读图，不能直接凭色接线。')
def path(q):
    begin(q,'P1 到 P5    /    依次分出六个关节','u × v 指向从基座到腕部的前进切向。图面为垂直于该切向的局部截面，观察者位于下游。P3x 为 P3 后段。P4、P5 前段为同一八路排布，P5 后段按 33 页过渡。','成形')
    env=db('Envelope');names=['P1','P2','P3','P3x','P4','P5']
    r=rows('Sections')
    for i,seg in enumerate(names[:4]+['P4']):
        x=13+79.7*i
        d=float(env[seg][1])
        q.band(x,38,75.2,(seg if i<4 else 'P4 / P5')+'   '+env[seg][2]+' 路','Ø'+fmt(d))
        data=[(k,u,v,t)for s,k,u,v,t,*_ in r if s==seg]
        assert len(data)==int(env[seg][2])
        section(q,x+35,86.8,d,63/d,data)
        q.text(x+36.4,126.,['基座上行','向肩部','跨肘前段','跨肘后段','到腕部'][i],10.7,BK,'Bold','C')
        q.text(x+36.4,133.2,'最小边厚 '+env[seg][4],9.8,T,'Cn','C')
    q.line(13,139,407,139,L,.24)
    key(q,16,143,392)
    q.band(13,158,196,'用 +v 标记安装角    /    按右手定则','Reclock.csv')
    e=db('Reclock')
    q.tbl(13,169,[20,29,32,39,39,37],['分段','入口 °','出口 °','参考轴入口','参考轴出口','线间距'],[
        [s,*e[s][1:],a,b,env[s][5]]for s,a,b in [('P1','+Z','+Z'),('P2','+Z','+Z'),('P3','+Z','+Z'),('P4','+Z','+Y'),('P5','+Y','+Y')]],
        10.1,10.4,em=(0,),align=(1,2,3,4,5))
    q.notice(13,236,196,35,'先理顺，再合夹','参考轴取各自关节架。角度用来定位两端截面，不能直接相减当作施加的扭转。截面坐标见 Sections.csv，禁止在夹口堆叠标贴或强扭成束。')
    q.band(219,158,188,'分支去向    /    详见第 15 页','从大束中理出')
    q.tbl(219,169,[22,36,34,54,42],['关节','支线','红 / 黑','双绞对','支路直径'],[
        ['J1','M1','01 / 02','C01-S1','6.4'],['J2','M2V / M2D','03 / 04','C01-S2','5.4 / 3.6'],
        ['J3','M3','05 / 06','C01-C 末端','6.4'],['J4','M4','07 / 08','C02-S1','6.4'],
        ['J5','M5','09 / 10','C02-C 末端','6.4'],['J6','M6','11 / 12','C02-S2','6.4']],10.1,10.25,em=(0,),align=(2,4))
    q.para(219,250,'A3 至 A5 是三条工作气路。LK 为 AHLOCK，UL 为 AHUNLOCK。C1、C2 分别代表 C01、C02。J6 取第二路短支线，主干末端为 J5。P3x 继续带 09 至 12 和 C2。',188,10,5.62,T,end=272)
def slides(q):
    begin(q,'P4 腕前回环    /    五点成形与全程退让','左表取关节架 4 的本地坐标。P4 中线长 141.10，标位按弧长量。三组形状只供冷态比对，完整角度每度一组。严禁在通电设备上徒手测量。','成形')
    q.band(13,38,196,'三组五点    /    Form.csv','位置百分比按弧长')
    f=[r for r in rows('Form')if float(r[0])in (-106.,-79.,-51.)]
    assert len(f)==15
    q.tbl(13,50,[22,22,24,30,31,31,36],['J5 °','标记','位置 %','X4','Y4','Z4','中线最小 R'],[
        [fmt(float(deg))if i=='0'else'',i,t,x,y,z,rad if i=='0'else'']for deg,i,t,x,y,z,rad,ang in f],8.8,10.25,em=(0,1),align=tuple(range(7)))
    q.band(13,199,196,'SL8 示范    /    两个极位差的绝对值','Allowance.csv')
    sl=[r for r in rows('Allowance')if r[1]=='SL8']
    q.tbl(13,210,[23,32,32,31,36,42],['段','最小偏置','最大偏置','滑移量','实测往','实测返'],[
        [s,a,b,c,'','']for s,k,a,b,c in sl],9.85,10.0,em=(0,),align=(1,2,3))
    x=218;w=189
    q.band(x,38,w,'全程退让目标    /    已含外圈工况','Travel.csv')
    a=db('Travel')
    assert len(a)==22
    axs=sorted(a)
    q.tbl(x,50,[35,31,27,35,31,30],['线号','累计差','先留','线号','累计差','先留'],[
        [k,*a[k][3:],u,*a[u][3:]]for k,u in zip(axs[:11],axs[11:])],9.7,10.2,em=(0,3),align=(1,2,4,5))
    q.text(x,174.2,'累计差为各段最坏滑移量相加。先留列是可活动的行程，不再加到备料长度。',9.95,T,maxw=w)
    q.band(x,181,w,'双标记法    /    在独立承托和断能条件下','软束可退让')
    for xx,k in ((x+19,'固定一侧'),(x+133,'移动一侧')):
        q.rect(xx-5,201,10,12,GR,BK,.25)
        q.text(xx,198,k,10.1,T,'Bold','C')
    q.line(x+3,207,x+184,207,B,.76)
    for xx in [x+31,x+141,x+171]:q.line(xx,203.5,xx,210.5,R,.95)
    dim(q,x+141,x+171,211,8,'SL8   25',R)
    q.text(x+27,219,'见证线保持清晰，禁止用胶封死',10.05,BK,'Bold')
    q.notice(x,229.5,w,41.5,'先确认起止姿态，再看两条见证线的偏移',
        f"每段一端固定，另一端观察往返退让及复位。SL8 单段以 {max(sl, key=lambda row: float(row[4]))[0]} 最紧，约需 {max(float(row[4]) for row in sl):.2f}。各段相加约 {float(a['SL8'][3]):.2f}，先留 {a['SL8'][4]}。出现绷紧、折瘪、松脱或转动阻力突变时停止，重新核对路径和夹紧。")

def end(q):
    begin(q,'从 K26 向外    /    先定八路相位，再放开分线','从 +u 向 −u 看。J6 零点沿 d 到 97、沿 v 到 −89 是束心。图中已套用 +56.175° 标线，坐标与右表都是 J6 局部值，勿重复转角。','成形')
    q.band(13,38,206,'合孔 Ø19.8    /    束径 Ø16.8','中心 u = 0')
    groups=fan.guides()
    check=validate()
    assert len(groups)==8
    p=Plan(q,116,154,10.0)
    p.circle(0,0,19.8,PB,BK,.33)
    dat=[(k,r.anchor[1]-97.,r.anchor[2]+89.,r.dia)for k,r in groups.items()]
    section(q,116,154,16.8,10,dat,None,16.7)
    axis(q,24,253,'d','v',15,14)
    for a,b in check['pairs']:
        first,second=(groups[m] for m in [a,b])
        u,d,v=first.anchor+(second.anchor-first.anchor)*(first.dia/(first.dia+second.dia))
        x,y=p(d-97.,v+89.)
        q.circle(x,y,5.5,'','F3B827',.92)
        q.circle(x,y,4.3,'',WT,.42)
        q.circle(x,y,6.5,'',R,.29)
    q.text(116,265,'灰圈为护层可用位置。金圈标出两处最紧点。',10.5,T,'Bold','C')
    x=229;w=178
    q.band(x,38,w,'各路中心    /    起点同为 u = 0','直行 10 再弯')
    q.tbl(x,50,[34,23,28,33,32,28],['组号','简记','OD','d','v','实测'],[
        [k,label(k),str(r.dia),*['%.3f'%i for i in r.anchor[1:]],'']for k,r in groups.items()],9.9,10.4,em=(0,),align=(1,2,3,4))
    q.notice(x,147,w,39,'两对重点实测    /    EM 与 SL7、SL8',
        f"夹口名义截面间距 {db('Envelope')['P6'][5]}，出夹后空间曲线保守下界 {check['tabulated_min_gap_mm']:.5f}。来料公差、护套、弯曲椭圆度与偏心均可能吃完余量。按来料最大外径排样，禁止靠压扁线管闭合夹口。")
    guide(q,x,195,w,[
        ('先对相位和护层','用软质护层补合孔和束径之差，贴合后量管腔和退出量。线标移到束外。护套、接缝、护边与防脱须试验。'),
        ('再比对回转扫过区',f"J6 −116° 至 +103°，扣除共用过渡区后，{check['near_P5']} 到 P5 回转端下界 {check['tabulated_min_P5_mm']:.4f}。另查实际下垂、扭转、插头、支承和磨耗。"),
        ('遇到偏差先停下','记下弯形和外径，重排后再查间隙、运动和长度。')])
    q.text(x+11,270,'转到第 33 页，查看进夹方向和可选防磨试衬',10.6,B,'Bold')
    link(q,x,263,406,277,33)
PAIRS=[('AHLOCK','AHUNLOCK'),('AH3','AH4'),('AH5','EM'),('SL7','SL8','QSL7','QSL8')]
def fan_size(q):
    begin(q,'分线段    /    从哪一点量到哪一点','起点与终点写为 (u, d, v)。中线自由长不含另配的接头插入量。直段属于自由长，禁止重复叠加。末两根短尾随原开关交付，不现场截短。','成形')
    out=[];shape=db('FanShape');routes=fan.fixed(130)
    pt=lambda p:' / '.join(fmt(float(a))for a in p)
    for j,keys in enumerate(PAIRS):
        for k in keys:
            p=routes[k].p
            out.append([str(j+11),k,*shape[k][1:4],*shape[k][4:],pt(p[0]),pt(p[-1])])
    assert len(out)==10
    q.tbl(13,39,[16,33,19,31,27,26,26,24,24,83,85],['图页','线名','OD','自由长','R 下界','R 目标','R 余量','先直走','末直段','从   u / d / v','到   u / d / v'],out,11.4,10.3,em=(1,),align=(0,2,3,4,5,6,7,8))
    q.band(13,173,219,'LS7、LS8 的两段量到同一个插头的两侧','未按比例')
    for j,dd in enumerate([108.7,124.2]):
        y=196+j*26
        q.text(14,y-7.6,f'd = {dd:.2f}',9.3,T,'Mono')
        q.text(14,y+1.4,'K26',11.1,BK,'Mono')
        q.text(230,y+1.4,'SQ',11.1,BK,'Mono','R')
        for a,b,t,co in [(27,95,'SL'+str(j+7),R),(220,151,'QSL'+str(j+7),B)]:
            q.line(a,y,b,y,co,.58)
            pointer(q,b,y,b-a,0,co,3.8)
            q.text((a+b)/2,y-2.25,t,10.3,co,'Mono','C')
        q.rect(96,y-6.2,54,12.4,PB,BK,.25,1.8)
        q.text(123,y+1.4,'LS'+str(j+7)+'   48',11.1,BK,'Mono','C')
        q.text(96,y+11,'v −78',9.9,T,'Bold','C')
        q.text(150,y+11,'v −30',9.9,T,'Bold','C')
    q.notice(13,241,219,30,'两端直段与到货插头配作','48 为对接总长占位，两边 u 均为 95。核对实际密封尾套长度。起点标记靠固定护套，保持直线段再进入弯曲。')
    q.band(244,173,163,'如何使用后四张图','每 10 标一点')
    guide(q,244,187,163,[
        ('横坐标都为 v','上图以 u 为竖轴，下图以 d 为竖轴。使用同一弧长的两点读三维坐标。投影相交时必须核对深度。'),
        ('核准打印比例','横向 A3，实际大小 100%，关闭适应纸面和边距缩放。用图上两段标尺复核，若变形按数字表。'),
        ('按弧长读，不拉直套图','FanJig.csv 给出 209 处标位。曲线图只用来检查中心线，不是下料轮廓，也不能直接压在平面内定型。')])
def projection(q,axes,lines):
    depth=axes=='d'
    if depth:Y,lo,hi=360,87,139
    else:Y,lo,hi=145,-65,100
    x1,x2=22,267
    y1,y2=Y-hi,Y-lo
    q.rect(x1,y1,x2-x1,y2-y1,LG)
    for a in range(-150,91,10):
        x=177+a
        q.line(x,y1,x,y2,L if a%50==0 else GR,.2 if a%50==0 else .13)
        if a%20==0:q.text(x,y2+4.6,a,8.55,T,'Mono','C')
    q.text(x1,y2+4.6,'v',9.6,R,'Mono','C')
    for a in range(math.ceil(lo/10.)*10,hi+1,10):
        y=Y-a
        q.line(x1,y,x2,y,L if a%50==0 else GR,.2 if a%50==0 else .13)
        if depth or a%20==0:q.text(x1-1.65,y+.99,a,8.55,T,'Mono','R')
    q.text(x1-3,y1-2.6,axes,11.5,R,'Mono','C')
    q.rect(x1,y1,x2-x1,y2-y1,'',L,.19)
    for k,co,curve,samples in lines:
        if k=='QSL8' and not depth:continue
        dotp=lambda pt:(177.+pt[2],Y-pt[int(depth)])
        pts=[dotp(r)for r in curve]
        assert all(x1<x<x2 and y1<y<y2 for x,y in pts),(axes,k)
        q.lines(pts,WT,1.25)
        q.lines(pts,co,.53)
        for t,r in samples[1:-1]:
            big=(t%50==0)
            q.circle(*dotp(r),1.03 if big else .64,co if big else WT,co,.33)
        x,y=pts[0];q.rect(x-1.17,y-1.17,2.34,2.34,co,WT,.22)
        x,y=pts[-1];q.circle(x,y,1.38,WT,co,.64)
def plots(q):
    shape=db('FanShape')
    jig=rows('FanJig')
    keys=fan.fixed(130)
    for j,pair in enumerate(PAIRS):
        begin(q,['锁合与解锁气管','两路负压管','开爪气管与主电缆','延长线与 SQ 原线'][j]+'    /    1∶1 投影',
            'J6 局部坐标。上图标 u、v，下图标 d、v。方块是起点，空心大圆为末端。每 10 mm 空心点，每 50 mm 实心点。纵横坐标单位均为 mm。','实长比对')
        assert q.num==j+11
        a=[]
        for k,co in zip(pair,[R,B,V,P]):
            a.append((k,co,keys[k].p,[(float(t),np.array([u,d,v],float))for m,t,u,d,v in jig if k==m]))
        projection(q,'u',a);projection(q,'d',a)
        x=278;w=129
        q.band(x,38,w,'按线名找同色曲线','弧长从 0 起算')
        for n,(k,co,ps,ds)in enumerate(a):
            y=50+n*25
            q.rect(x,y,w,21.5,LG)
            chip(q,x+2,y+3,k,co,28)
            q.text(x+34,y+7.7,'自由长 '+shape[k][2]+'    /    R ≥ '+shape[k][3],10.6,BK,'Bold',maxw=w-36)
            q.text(x+3,y+16.5,'Ø'+shape[k][1]+'   ·   入口 '+shape[k][6]+'   ·   末端 '+shape[k][7]+'   ·   '+str(len(ds))+' 点',10,T,'Cn',maxw=w-6)
        if len(pair)<3:
            sample=[]
            for k,co,ps,ds in a:
                n=round((len(ds)-1)/2)
                s,(u,d,v)=ds[n]
                sample.append([k,fmt(s),*[fmt(i,2)for i in (u,d,v)]])
            q.tbl(x,104,[32,20,25,26,26],['示例','弧长','u','d','v'],sample,11.4,10.05,em=(0,),align=(1,2,3,4))
        q.notice(x,154,w,42,['锁紧与解锁不能互换','分开核对两个吸盘','EM 与 AH5 单独读图','SQ 两条原线在上图重合'][j],[
            '黄环 AHLOCK 走向 MC-LOCK。红环 AHUNLOCK 走向 MC-UNLOCK，两端气口 d 相同。先以实际阀口与原厂图逐一认管。',
            'AH3、AH4 分别到 MC-3 和 MC-4。下图的气口终点重合，上图 u 为负的到 3，为正的到 4。分开做两端标记。',
            '电缆 EM 对接 M8，气管 AH5 接蓝环 MC-5。图纸以 5 号接头退距 10.5 为基准。实物不同须重算。',
            '上图仅画一条共同轨迹，下图分开画。QSL7 与 QSL8 从原开关向插头量，另两条从夹口向插头量。插头占位不计入。'][j])
        q.band(x,204,w,'先量标尺，再量线形','A3  /  100%')
        x0=x+8;y0=267.
        for index in (0,1):
            m=50 if index else 100
            q.line(x0,y0,x0+(not index)*m,y0-index*m,BK,.32)
            for i in range(0,m+1,5):
                d=3.6 if i%10==0 else 2.
                xx=x0+(not index)*i;yy=y0-index*i
                q.line(xx,yy,xx-index*d,yy-(not index)*d,BK,.3)
        q.text(x0+51,y0+5.,'100 mm',10,BK,'Mono','C')
        q.text(x0+6.,y0-24,'50 mm',10,BK,'Mono','C',rot=90)
        q.text(x0+15,225,'横向实测                            mm',10,T)
        q.text(x0+15,239,'纵向实测                            mm',10,T)
        for y in (225,239):q.line(x0+34,y+1,x0+55,y+1,L,.25)
        q.text(x0+15,255,'两向失准时，使用三维标位表。',9.85,R,'Bold')

def stock(q):
    begin(q,'六关节配线    /    独立回线与两条 CAN','按备料键领料，数值为每根或每对的总毛坯长，含预留。3 根主干、2 根短支线构成每一条总线。两路各有一根只留在柜内的参考线。','端接')
    cuts=db('Cut');links=db('Lines',D);pp=db('BranchPower')
    q.band(13,38,394,'六对红黑动力线    /    每个长度各取一红一黑','18 AWG，活动部位外径不超过 2.30')
    data=[]
    for i in range(1,7):
        h='AX-'+tick(i*2-1);t='AX-'+tick(i*2);k='48-'+str(i)
        plus,minus=links[h],links[t]
        assert plus[4]==minus[4]==k
        data.append(['J'+str(i),pp[str(i)][1],k,h,*plus[2:4],t,*minus[2:4],cuts[k][8],plus[9],''])
    q.tbl(13,49,[24,29,30,32,33,47,32,33,47,33,38,16],['轴','型号','料键','红线','起点','电机正端','黑线','回线点','电机负端','各取','经槽','检'],data,9.7,10.25,em=(0,2,9),align=(9,),box=True)
    for j,jj in enumerate(('C01','C02')):
        x=13+j*201;w=193
        q.band(x,126,w,'CAN'+str(j+1)+'    /    '+('J1、J2、J3'if not j else 'J4、J6、J5'),'末端 '+('M3' if not j else 'M5'))
        tab=[]
        for k in ('A','B','C','S1','S2','R'):
            id=jj+'-'+k
            _,a,b,_,_,*_=cuts[id]
            z=[i[0] for i in links.values()if i[4]==id]
            tab.append([id,a,b,' / '.join(z),cuts[id][8],''])
        q.tbl(x,137,[32,32,32,53,29,15],['备料键','起点','终点','线号  H / L 或参考','长度','检'],tab,9.35,10.3,em=(0,4),align=(4,),box=True)
        codes=['S2.J14','Y11','Y12','M3','M1','M2D'] if not j else ['S2.J16','Y21','Y22','M5','M4','M6']
        pts=[(x+t,218)for t in (19,67,123,173)]
        q.line(*pts[0],*pts[3],B,.64)
        for c,(m,n)in zip(codes[:4],pts):chip(q,m-14,n-3.4,c,BK if c[0]!='Y'else B,28)
        for c,(m,n)in zip(codes[4:],pts[1:3]):
            q.line(m,n+3,m,n+14,R,.6)
            chip(q,m-14,n+11.4,c,R,28)
        for p,t in enumerate('ABC'):q.text(.5*(pts[p][0]+pts[p+1][0]),216,t,9.85,B,'Mono','C')
    q.notice(13,244,394,27,'先确认总线两端终端配置，查实原装端阻，避免重复并接',
        '每对 H 白、L 蓝，Y 点分开压接并错位绝缘。M2D 用 26 AWG 对线，外径 ≤2.10，其余对线 ≤2.60。短支线从三通量到收发器，含接头和板内，设计要求小于 300。REF1、REF2 分别封护，不能当动力回线或并接。')
def terminal(q):
    begin(q,'腕端三条成品线    /    对照针号验 14 芯','EM 八芯，SL7 和 SL8 各三芯。每束按成品供货一次，备料均为 5 m，长度不含插头壳。原端标与延长芯色分列。柜内端接需按实际线类和端子说明试做。','端接')
    cols=[20,22,16,26,29,35,32,33,41,73,25,20,22]
    data=rows('Termination')
    assert sum(cols)==394 and len(data)==14
    q.tbl(13,39,cols,['束号','设备','针','线号','延长芯色','原端标','柜端','端子号','经槽','用途 / 另一侧','实物色','通断','隔离'],data,10.3,10.05,em=(0,3,6),align=(2,4))
    q.band(13,202,195,'LS7.4    /    解锁到位送至压力开关','跨 X51')
    q.band(218,202,189,'LS8.4    /    锁合反馈分配','B8 处分开')
    for x,names,ids,co in [(13,['LS7.4','X51.11I','X51.11F','PS2.1'],['VL-17','贯通','SA11'],R),(218,['LS8.4','B8.2','B8.3','K8.A1'],['VL-10','分配','VL-11'],B)]:
        q.line(x+15,226,x+168,226,co,.44)
        for i,k in enumerate(names):
            ux=x+51.5*i
            chip(q,ux,222.6,k,co,31)
            if i<len(ids):q.text(ux+41.25,219,ids[i],9.75,co,'Bold','C',26)
    q.notice(13,239,195,32,'不得看延长线颜色猜针位','SQ 端棕、蓝、黑对应 1、3、4。延长端为棕、白、绿。先断开所有电子装置，逐针记录通断和相邻绝缘。按实物核对插合面与接线面方向。')
    q.notice(218,239,189,32,'柜端连接示意只画一条支路','B8 的其他分支查逐点表。0.14 mm² 软线先按端子资料做样，开簧、复查夹住导体和拉力。未核芯线、保护和负载前不通电。')
def tool(q):
    begin(q,'工具侧编码与五条工作管    /    防止同名误接','插接前分别量两面。T1 仅在 1 与 2 针之间跨接，T2 仅在 3 与 4 针之间跨接。工具尾线留在各自一侧。排气、供气和电气使用独立标识。','端接')
    data=rows('Lines',D)
    t=[(k,a,b,tag,z,cl,note,'')for k,g,a,b,tag,z,f,cl,m,t,note,*_ in data if k.startswith('TC-')]
    tubes={k:(k,a,b,co,z,note,'')for k,g,a,b,tag,z,f,co,m,t,note,*_ in data if g=='AIR'}
    assert len(t)==12
    q.band(13,38,206,'TC-01 至 TC-12    /    断开逐针测','ET 只取一根 195')
    q.tbl(13,49,[21,28,28,19,20,31,47,12],['线号','A','B','料键','长度','端标','功能','检'],t,9.5,9.65,em=(0,),box=True)
    q.band(13,182,206,'T1 和 T2 的工具识别','隔离后查连接')
    for i,(code,lead,l,txt)in enumerate([('T1','MT1',1,'1 与 2 桥接，3、4 各自绝缘。5 和 8 给两路开关供电。6 回闭合信号，7 回张开信号。'),
       ('T2','MT2',3,'仅在本头内桥接 3 与 4，封到尾套内。其余脚独立封护。按针位查，不凭颜色猜。')]):
        y=198+i*23.
        chip(q,13,y,code,R if not i else B,17)
        q.rect(43,y,51,6.8,PB)
        q.text(68.5,y+4.5,f'{lead}.{l}    —    {lead}.{l+1}',10.25,BK,'Bold','C',48)
        q.para(100,y+3.7,txt,119,9.85,5.45,T,end=y+17)
    q.notice(13,244,206,27,'空位独立封护，禁止互借编码','电气界面不可带电试插。检查两种编码互斥、开闭反馈互斥。软件拦截不能替代触点保护。')
    x=229;w=178
    q.band(x,38,w,'气管按端口从阀到工具','工作管 Ø4')
    order='AHLOCK AHUNLOCK AH5 AH3 AH4 AT1 AT3 AT4'.split()
    q.tbl(x,49,[30,25,33,17,20,41,12],['管号','A','B','外径','备料','用途','检'],[tubes[k]for k in order],10.55,9.8,em=(0,),box=True)
    q.band(x,153,w,'接头实测    /    两端留标','一条长管到底')
    guide(q,x,166,w,[
        ('分别认口','AHLOCK 到锁紧，AHUNLOCK 到解锁，AH5 到开爪。AH3 与 AH4 是两路真空，分别到工具端 3、4。确认未用各口处理。'),
        ('成形后再修端','一端留足修形长度。按实物确定插入深度并先画标线。垂直方切，复查切口与插入标记，插到底后拉检。短管不得靠强拉就位。'),
        ('检查可能的残压和掉件','先独立托住关节、工具和负载。隔离并确认所有支路无残余能量，约束弹簧。排气口和必要消声器另核，不能封死。')])
    q.notice(x,245,w,26,'同名端点要选对域','如 V1.1 有电线端和气口两种含义。查电线用 wire V1.1 --family CP，查阀口改用 --family AIR。')
def record(q):
    begin(q,'冷态记录    /    先留实测，再决定下一步','工位、版本、人员和异常记录按实填写。空白代表尚未完成。所有页均为工程样机的离线文件，不能作为上电、带压、起吊或人员进入的许可。','试装记录')
    x=13;w=255
    q.band(x,38,w,'样件编号与实物版本','另附照片和仪器记录')
    for i,(four,name)in enumerate([(0,'样件号'),(1,'日期'),(0,'原厂图号'),(1,'操作与复核')]):
        a=x+four*129;y=56+11*(i//2)
        q.text(a,y,name,10.4,T,'Bold')
        q.line(a+25,y+1,a+124,y+1,L,.22)
    q.tbl(x,76,[14,113,58,47,23],['项','要量或要核对的项目','实测 / 记录号','异常 / 处理','人员'],[
        [tick(i),k,'','','']for i,k in enumerate([
        'A61、A62Q、K26 合孔和新增两孔，配对号与材料',
        '两假插头、直量棒试装记录，退回三件量样',
        '原厂接口、止口、螺钉露长和工具通道',
        '实际插头锁后包络、Q63 压痕、分缝和防脱',
        '穿台 22 路，M1 分岔和 Y11 实物，实测线径',
        '夹口八路、护套、最紧两组线距和自然弯形',
        '五个标位、见证线、往返退让、管径与回转区',
        '14 芯、T1 / T2、未用端、两路 CAN 和终端配置',
        '五条长管、三条工具短管、接头插入量与排气',
        '点表端点、双端标识、X51、端子夹持及槽盖复装',
        '独立保护联结、接地和现场补充项的设计与检验',
        '触点负载、浪涌、断能支承与独立防护试验计划'],1)],12.,10.15,em=(0,))
    q.notice(x,240,w,31,'另存现场记录，勿直接覆盖设计底稿','加工前复制 CutRecord.csv，逐条填实际规格、根数和余量。逐点检查用 PointCheck.csv 的 273 行，气路密封、保护联结及绝缘试验填写独立报告号。任何缺项或不一致均应保留记录，停止相关步骤。')
    x=278;w=129
    q.band(x,38,w,'从第 19 页查线','点击页码')
    for j,(code,a,b,name,n)in enumerate([('IN',19,21,'控制盒内部',59),('CP',22,29,'柜装电气',162),('PE',30,30,'保护联结',15),('AIR',31,32,'气管和排气',37)]):
        y=50+13*j
        q.rect(x,y,w,12,LG);chip(q,x+2,y+2.55,code,B if j<2 else R,20)
        q.text(x+26,y+7.45,name,10.8,BK,'Bold')
        q.text(x+72,y+7.45,str(n)+' 条',10.4,T)
        q.text(x+w-4,y+7.45,str(a)+('–'+str(b)if a!=b else ''),11.2,R,'Mono','R')
        link(q,x,y,x+w,y+12,a)
    q.band(x,110,w,'同一条线只领一次','六条别名')
    q.para(x,125,'CAN 的 C01-1 至 3、C02-1 至 3 是 CN 线号的盒内旧名，详见别名栏。带相同料键的多芯成品、电缆、双绞对和红黑动力对按各自根数取料。',w,10.1,5.8,T)
    q.band(x,155,w,'查表命令    /    仅离线读取')
    for j,k in enumerate(['wire LS7.4','wire X51.11 --direct','wire S2.J14.1','wire AHLOCK']):
        q.text(x+1,172+j*8,'python -m a350 '+k,10.75,B,'Mono')
    q.notice(x,204,w,67,'未解决前不得据图试动',
        'M01 快换主盘待原厂订单图。J6 实物插头及线管、RS05 安装、继电器触点电流与浪涌仍需确认。防坠、围护、急停、断能保持、制动、地脚与整机载荷须另行设计或验证。名义过盈检查、软件联锁和影片都不能代替现场验证。')

def lists(q):
    data=rows('Lines',D)
    orig,_,_=linebook.records()
    assert sorted(r[:12]for r in data)==sorted(orig)
    checks=rows('PointCheck',D)
    assert len(checks)==len(data) and all(r[:5]==s[:5]for r,s in zip(data,checks))
    for lo,hi,fam,name,note in [(19,21,'IN','盒内','控制盒内独立线。CAN 别名 6 条在柜装页。X31 与 X41 有 8 位外侧不接，按本页标注处理。'),
        (22,29,'CP','柜装','长度按备料键查每根或每束。共用料键不可按行累加。X51 的 I 是柜内侧，F 是配气侧。原端标与延长芯色分别核对。'),
        (30,30,'PE','保护联结','表中含 8 根电缆内的保护芯。端点、截面、长度和表面处理由现场保护设计确定，另做独立检验，不得用来代替回流芯。'),
        (31,32,'AIR','气路和排气','OD 是管外径。排气 EX1 至 EX8 单列，严禁封堵。气源入口四段按现场组件配作，与同名电气端分开查。')]:
        part=[r for r in data if r[1]==fam]
        per_sheet=21 if fam=='CP' else 20
        assert (len(part)+per_sheet-1)//per_sheet==hi-lo+1 and q.num==lo-1
        counts=[len(part)//(hi-lo+1)+int(j<len(part)%(hi-lo+1))for j in range(hi-lo+1)]
        for j,size in enumerate(counts):
            i=sum(counts[:j])
            subset=part[i:i+size]
            begin(q,name+'逐点表    /    '+subset[0][0]+'  至  '+subset[-1][0],note,'逐点表    '+fam)
            q.text(13,40,f'第 {i+1} 至 {i+len(subset)} 条，共 {len(part)} 条     /     核对端点、线标、位置和记录号',10.3,T,'Bold')
            q.text(407,40,'检查人                                         日期                                      工位                          ',10.3,BK,'Cn','R')
            table=[]
            for k,_,a,b,tag,z,form,c,orig,duct,note1,alias,unused in subset:
                last='  ·  '.join(r for r in (note1,unused)if r)
                table.append([k,a,b,tag,z,form,c,orig or alias,duct,last,''])
            y=q.tbl(13,45,[26,29,33,26,18,23,33,24,44,127,11],['编号','A 端','B 端','备料键','mm','形式','规格 / 芯色','原端 / 别名','参考路径','功能、空位处理及注意事项','检'],table,
                9.18 if size==21 else 9.6,9.96,em=(0,),box=True,align=(4,))
            if fam=='PE':
                add=[r[1]for r in rows('Bonding',CP)if r[0]=='现场补充']
                assert len(add)==7
                q.band(13,y+5,394,'补充范围    /    开孔、接地点、防松与表面处理另行确定','仅列对象，没有预设连线')
                for j,name2 in enumerate(add):
                    xx=13+98*(j%4);yy=y+17+11*(j//4)
                    if j<6:q.rect(xx,yy,95,9.6,LG)
                    else:q.rect(xx,yy,193,9.6,LG)
                    q.rect(xx+2.5,yy+2.7,4,4,WT,L)
                    q.text(xx+10,yy+6.3,name2,10.2,BK,'Bold')
            if fam!='PE':
                q.text(13,256,'不符项或记录编号',10.1,R,'Bold')
                q.line(51,256.6,406,256.6,L,.23)
            q.text(13,270,'点击返回查线说明和工况记录',10.2,B,'Bold')
            link(q,13,261,79,274,18)
            q.text(407,270,'每条留底 PointCheck.csv    /    下料只取 Wrist/Cut.csv    /    键相同，核根数，不叠加',10,T,'Cn','R')
def inner(q):
    begin(q,'K26 夹口前 205    /    沿各线从夹口回量','上排沿 P5 到 K26 的方向读。用与第 07 页相同的局部横、竖坐标比较线序。各路先按夹口对齐，再沿自己的弧长回量。3D 坐标见 K26Marks.csv。','夹口附图')
    data=rows('K26Marks')
    r=results('K26')
    assert len(data)==56 and len(rows('K26Join'))==80
    dia={k:float(d) for k,d,*_ in rows('K26Arc')}
    for j,idx in enumerate(range(1,6)):
        base=[row for row in data if int(row[1])==idx]
        assert len(base)==8
        x=13.+79.6*j
        q.band(x,38,75.,'标位 '+str(idx),'s '+fmt(float(base[0][2]),2))
        section(q,x+35,87,16.8,3.75,[(row[0],row[5],row[6],dia[row[0]])for row in base],('u','v'),10.6)
        q.text(x+36,125.6,'中线回量  '+fmt(float(base[0][3]),2),10.,T,'Bold','C')
    x=13;w=255
    q.band(x,135,w,'从 K26 回量到标位    /    实际线身弧长','先做标位 5，再倒序向前')
    wt=[]
    for k in dia:
        u=sorted((int(r[1]),float(r[4]))for r in data if r[0]==k)
        assert u[-1]==(6,0.) and u[0][0]==0
        wt.append([k,*['%.2f'%a for _,a in u[-2::-1]],''])
    q.tbl(x,147,[38,32,32,32,32,32,38,19],['线名','5','4','3','2','1','0 参考端','检'],wt,9.85,10.55,em=(0,),align=(1,2,3,4,5,6),box=True)
    q.notice(x,243,w,28,'205 是整束中线的参考长度，不另裁一段',
        '表内 0 点在夹口前 205。P5 全长按 R89 中线约 524.49。只在 s = 360 到 455 之间用半余弦渐变，横移最大 1.49。标位 5 至夹口均按新排布。')
    x=278;w=129
    q.band(x,135,w,'只查这段可用余量','设计计算')
    q.tbl(x,147,[74,55],['条件','值'],[
        ['末轴角度比对','220 个整度'],
        ['最短出口圆弧',fmt(r['final_arc_min_mm'],3)],
        ['同弧 28 对下界',fmt(r['gap_mm'],5)],
        ['跨口 80 组下界',fmt(r['join_gap_mm'],5)],
        ['末 205 弯曲半径下界',fmt(r['R_min_mm'],2)],
        ['不加内衬，孔中径向余量',fmt(r['radial_room_mm'],3)]],10.25,10.4,em=(1,))
    q.notice(x,226,w,30,'仍在上游检查到紧邻位置',
        '标位 1 前仍用紧凑截面，先按到货最大外径排样。相邻线管不得挤扁。管线带标记后复查。')
    q.text(x,268,'回第 09 页夹口',10.3,B,'Bold');link(q,x,260,x+56,274,9)
    q.text(x+w,268,'下一页选配试衬',10.3,R,'Bold','R');link(q,x+60,260,x+w,274,34)
def liner(q):
    begin(q,'L26    /    夹口防磨衬，选做冷态样件','仅用于离机配作，用一只圆坯沿直径剖成两半，第二片绕 u 转 180°。试件列入现场护套样品。未经保持、摩擦、耐磨和夹紧验证不得装入运行机构。','夹口附图')
    q.band(13,38,98,'半片视图    /    从 +u 看','以孔心为零')
    p=view(q,'L26-Trial','R',43,118,5.42,True,BN)
    q.line(43,54,43,182,L,.19,(3,1,1,1))
    cross(q,43,118,3.,T)
    q.text(40,119.4,'O',10.6,T,'Mono','R')
    leader(q,[(43+9.1*5.42,118),(83,118),(64,118)],'R9.10',B)
    q.text(61,190,'切口到轴 0.15',10.,T,'Bold','C')
    q.band(117,38,111,'轴向剖面    /    整圈后切','上半详图')
    profile=[(float(u),float(r))for u,r in rows('L26Turn',BN)]
    p=Plan(q,171,175,6.5)
    q.lines([p(u,r)for u,r in profile],BK,.34,True,PB)
    q.lines([p(u,-r)for u,r in profile],T,.22,True,LG)
    q.line(118,175,225,175,L,.2,(5,1,1,1))
    a,y=p(-7.2,10.60);b=p(7.2,10.60)[0]
    dim(q,a,b,y,-35,'14.40')
    dim(q,p(-5.8,10.60)[0],p(5.8,10.60)[0],y,-16,'槽宽 11.60',B)
    leader(q,[p(0.,9.10),(165,134),(156,134)],'Ø18.20',B)
    leader(q,[p(0.,9.78),(184,123),(193,123)],'Ø19.56',R)
    leader(q,[p(6.3,-10.60),(196,255),(185,255)],'凸缘 Ø21.20',B)
    q.text(171,190,'穿过 Ø16.8 包络',10.7,T,'Bold','C')
    within(q,'L26-Trial','I',18,198,86,70,folder=BN)
    x=237;w=170
    q.band(x,38,w,'图样名义值    /    两片配对使用','POM-C 试样')
    q.tbl(x,49,[68,58,44],['项目','名义值','实测'],[r+[''] for r in [
        ['对开后分缝','0.30'],['合孔 / 衬外径','19.80 / 19.56'],
        ['夹座宽 / 槽宽','11.20 / 11.60'],['衬内径 / 最大束径','18.20 / 16.80'],
        ['单侧凸缘宽度','1.40'],['入口内角 / 轴端外角','0.35 / 0.18 × 45°'],
        ['半件体积','355.70 mm³']]],9.6,10.3,em=(0,))
    guide(q,x,133,w,[
        ('先测配作基准','先合拢空夹口，量最小有效通径、槽宽、同轴差和圆角。按 L26Turn.csv 的轴向和半径车整件后剖开，去毛刺并清除碎屑。'),
        ('只作离机试装','依次放入内半衬、直量棒、外半衬和 K26。槽口前后凸缘均须完全越过夹座。再用实际弯形和护套试穿，查滑移、防脱、切口与最大压痕。'),
        ('留给实测的空间','名义轴向总游隙 0.40，径向游隙 0.12。居中不偏斜的圆束过两端时径向余量下界约 0.378，偏斜、材料变化和偏心另扣。')])
    q.notice(x,233,w,38,'整站模型不含这一副试衬',
        'K26-Curved.step 是独立样件，含两半衬和八条弯入段。它替换了离机直量棒，不能再与旧样件叠加。两半衬若可游脱或擦管，停止试装并重定配合。')
    q.text(13,275,'返回第 33 页',9.8,B,'Bold');link(q,13,268,62,278,33)
def main():
    q=Sheet(BOOK,'A350   /   腕部装配与整站线表','QW')
    for fn in (start,parts,root_part,support,fit,base,path,slides,end,fan_size,plots,stock,terminal,tool,record,lists,inner,liner):fn(q)
    from .contact_book import append
    append(q)
    assert q.num==37
    q.save()
    import fitz
    # JPEG for the three photographic cover views only. The dimensions,
    # grids, projections, text and hyperlinks remain vector data.
    with fitz.open(BOOK) as doc:
        if hasattr(doc,'rewrite_images'):
            doc.rewrite_images(quality=93)
            buf=doc.tobytes(garbage=4,deflate=True,no_new_id=True)
        else:buf=None
    if buf:BOOK.write_bytes(buf)
    audit(BOOK)
    with fitz.open(BOOK)as doc:
        assert len(doc.get_toc())==len(doc)==37
        for j,p in enumerate(doc):
            links={int(x['page'])-1 if isinstance(x['page'],str) else x['page'] for x in p.get_links()}
            assert 0 in links and min(links)>=0 and max(links)<len(doc)
            if j==0:assert {1,2,3,4,5,6,7,8,9,10,14,15,16,17,18,34}<=links
            if j==17:assert {18,21,29,30}<=links
            if 18<=j<32:assert 17 in links
            if j==8:assert 32 in links
            if j==32:assert 33 in links
            if 34<=j<=36:assert (j+1 if j<36 else 34) in links
        for p in doc[10:14]:
            lines=[(a[1],a[2]) for d in p.get_drawings()for a in d['items']if a[0]=='l'and abs(a[1].x/U-286.)<.01 and abs(a[1].y/U-267.)<.01]
            for x,y in ((100,0),(0,-50)):
                assert any(max(abs((b.x-a.x)/U-x),abs((b.y-a.y)/U-y))<.001 for a,b in lines)
        # Independent IDs at the left edge of the list pages, in order.
        obs=[word[4] for p in list(doc)[18:32]for word in p.get_text('words')
            if abs(word[0]/U-15.4)<.12 and 53.5<word[1]/U<246.]
        expected=[r[0]for r in rows('Lines',D)]
        assert expected==obs,(len(obs),set(expected)-set(obs),set(obs)-set(expected))
        print('QW checked 37 page targets, 8 scale bars and',len(obs),'identifiers')
if __name__=='__main__':main()
