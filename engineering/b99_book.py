"""P1 B99 shop drawings, assembly sequence, measurements. Millimetre geometry."""
from .paper import *
from .stand_book import cell,dim,vdim,leader,cross,n,pointer
from .export import writecsv
from a350.fixtures import TAG_X,RIGHT
from a350 import spec
from pathlib import Path
import numpy as np
import json
D=ROOT/'mechanical'/'B99'
PAPER=D/'A350-B99.pdf'
FOOT='图面单位 mm   /   首件配作   /   形状与孔表同 STEP 核用   /   断能装配，未验证前不得自动运行'
def begin(q,title,sub):
    q.begin('电路板载具    /    '+str(q.num+1).zfill(2),title,sub,FOOT,'P1-B')
def rows(name):return read(D/(name+'.csv'))
def link(q,a,b,c,d,i):
    q.c.linkRect('',f'page{i}',(a*U,(H-d)*U,c*U,(H-b)*U),relative=0,thickness=0)
def heading(q):
    begin(q,'B99    /    把板装进托框，再由提手受力','适用于 99 × 99 × 1.6 的 S2 或 FIO1 样板。每次搬运一块，保持断电、无连接线。工作台上的两块运行板另计。')
    q.img('BoardPick.png',13,38,221,160)
    q.img('B99S2.png',13,202,108,72)
    q.img('B99FIO.png',126,202,108,72)
    x=244;w=163
    q.band(x,38,w,'何时选用 B99','与标准 T1 托片互换')
    q.para(x,54,'同一把 T1 气爪抓提手两侧的肩，夹指不压元件。WB1 一进一出替换 W11，沿用 W01 的 8 个孔。T2 工序、腕端、电控和气路不改。两种样板只换标签和方向。',w,10.7,5.9,end=77)
    q.band(x,82,w,'按页找工序','点击行跳转')
    contents=[
      ('02','领料、装配关系、螺钉与工具'),('03','PB1 托框和四角支承'),
      ('04','PB2 横梁、沉孔与 PB4 贴片'),('05','PB3 提手与侧槽'),
      ('06','WB1 定位座、空槽码与台面坐标'),('07','装配截面、螺钉旋入量与公差'),
      ('08','两种装板方向与元件限高'),('09','装、拆、断能复查'),
      ('10','两种板的示教、抓取与拒绝条件'),('11','首件记录    /    板和载具各自编号')]
    q.tbl(x,95,[26,137],['页码','工作内容'],contents,10.7,10.7,em=(0,))
    for k,(a,_)in enumerate(contents):link(q,x,105.7+10.7*k,x+w,116.4+10.7*k,int(a))
    q.notice(x,220,w,53,'先用断电的等尺寸样板核对','B99 是工装选件。300 g 是含元件的单板设计上限，称量只解决质量这一项。重心、弯曲、握持、防掉落、急停与失压状态均待实物验证。夹带电池、软排线、外插模块或翘曲件时，另核包络。',size=10.4)
def stock(q):
    begin(q,'配一套载具和两个座','数表以一个在途托框为准。两种板型可换同一托框，重复配套时只增加随行件。工作台、原工具、量具和测试板另领。')
    d=rows('Parts');assert sum(int(r[2])for r in d)==35
    move=[a for a in d if a[0]not in ('WB1','W03','SH4-22')]
    fixed=[a for a in d if a not in move]
    assert sum(int(a[2])for a in move)==23
    items=[]
    for c,t,k,src,m,x,y,z,s,total,note in move+fixed:
        items.append([c,t,k,src,m,' × '.join(map(n,[x,y,z])),total,'随行'if c in [a[0]for a in move]else '座上'])
    q.tbl(13,38,[28,61,15,22,24,54,23,23],['图号','件名 / 规格','数','来源','材料','实体外包','重 g','去向'],items,9.6,9.9,em=(0,2))
    x=273;w=134
    for j,(title,text)in enumerate([
     ('一副随行件','23 件名义 81.850 g，含识别贴片和紧固件。再加一块实测装好元件的板。切勿把表中的 FR4 估重当成板重。'),
     ('两座固定件','WB1 × 2 配 W03 × 2。拆下 W11 的八颗 M4×22 可复用，量螺纹长度和头高，检查磨损与锁固残留。'),
     ('两套同时备料','若要快速换型，单独再配 23 件随行件。左 13 印两枚，右贴不同的板型码。装载区只允许出现一副。')]):
        cell(q,x,38+39*j,w,1+j,title,text,38)
    q.band(13,162,394,'紧固件均从支承面算长度','批头外径与直段长度按 Tools.csv 检查')
    q.tbl(13,174,[50,40,27,55,25,25,25,32,50,65],
       ['工序','螺钉','件数','去向','夹厚','旋入','限深','内六角','工具圆柱','装配面'],[
       ['空座就位','M4 × 22',8,'WB1 → W01','8.5','13.5','16','3','Ø8 × 112','由上，经沉孔'],
       ['预装提手','M3 × 8',2,'PB2 → PB3','1.4','6.6','7.5','2.5','Ø5.9 × 85','从横梁下侧拧入提手'],
       ['夹紧 PCB','M3 × 6',4,'PN3 / 板 → PB1','2.6','3.4','4.5','2.5','Ø6 × 85','由上，装横梁前完成'],
       ['固定横梁','M2.5 × 10',4,'PB2 → PB1','4.6','5.4','6.5','2','Ø5 × 85','由上，左右交替']],10.8,10.2,em=(0,1))
    q.notice(13,237,193,36,'PN3 使用小外径绝缘垫圈','名义 3.2 × 6 × 0.5，Ettinger 003.10.030。测来料厚度并配成四对。更换外径、厚度或材质，须重查元件、螺纹与板弯。',co=B,bg=LG)
    q.notice(214,237,193,36,'扭矩与防松按实物样件验证','工具直段只检查空间。旋入量未扣螺纹倒角和收尾。试验需考虑 PA66、POM-C 压缩和松弛，按四种连接分别记录扭矩与复检周期。')

class Plan:
    def __init__(self,q,x,y,k):
        self.q=q;self.x=x;self.y=y;self.k=k
    def __call__(self,x,y):return self.x+self.k*x,self.y-self.k*y
    def rect(self,x,y,w,h,r,fill=LG,border=BK,th=.35):
        self.q.rect(*self(x-w*.5,y+h*.5),w*self.k,h*self.k,fill,border,th,r*self.k)
    def center(self,w,h):
        self.q.line(*self(-w,0),*self(w,0),L,.14,(4,1,1,1))
        self.q.line(*self(0,-h),*self(0,h),L,.14,(4,1,1,1))
    def circle(self,x,y,d,bg=WT,co=BK,w=.27):
        self.q.circle(*self(x,y),d*self.k*.5,bg,co,w)
    def drill(self,c,lab,dist=4.6):
        for (code,i,x,y,z,a,b,w,d,dp,t,k,cb,cd,note)in rows('Drilling'):
            if code!=c:continue
            x,y=float(x),float(y)
            if cb:self.circle(x,y,float(cb),PB)
            self.circle(x,y,float(d))
            if t:self.circle(x,y,float(t[1:]),'',R,.16)
            X,Y=self(x,y);cross(self.q,X,Y,2.9)
            dx,dy=lab(x,y)
            if dx or dy:self.q.text(X+dx,Y+dy,str(i).zfill(2),9.5,R,'Mono','C')
    def h(self,x,X,y,d,msg):
        a,b=self(x,y)
        dim(self.q,a,self(X,y)[0],b,d,msg)
    def v(self,y,Y,x,d,msg):
        a,b=self(x,y)
        vdim(self.q,b,self(x,Y)[1],a,d,msg)
def panel(q,y,labels,x=254,w=153,dy=39):
    for i,(a,b)in enumerate(labels):cell(q,x,y+i*dy,w,i+1,a,b,dy-1)
def holegrid(q,c,x,y,cols,kind=''):
    groups={}
    for code,i,a,b,z,dx,dy,f,d,length,t,thru,cb,cd,m in rows('Drilling'):
        if code!=c:continue
        key=('+'if float(f)>0 else'−',z,d,length,t,thru,cb,cd)
        groups.setdefault(key,[]).append((int(i),float(a),float(b)))
    out=[]
    for key,values in groups.items():
        sign,z,d,depth,t,thru,cb,cd=key
        def coord(vals):
            u=sorted(set(vals))
            if u==[0.]:return '0'
            assert len(u)==2 and u[0]==-u[1]
            return '±'+n(u[1])
        i,a,b=zip(*values)
        result=f'Ø{d}  '+(t if t else '')+(' 通'if thru=='通' else ' 深 '+depth)
        out.append([f'{min(i):02}–{max(i):02}',coord(a),coord(b),sign+'Z',result.strip()])
    return q.tbl(x,y,cols,['孔序','X','Y','入口','底孔或通孔'],out,10.7,9.8,em=(0,))
def base(q):
    begin(q,'PB1    /    薄底双立柱托框','6061-T6  整体加工  ·  红色阳极氧化  ·  数量 1  ·  外形中心为 XY 零位，落座底面为 Z0；图示 +Y 向上，+X 向右。')
    p=Plan(q,124,151,1.65)
    p.rect(0,0,111,108,6,'F6E7E8')
    p.rect(0,0,97,97,20,WT)
    for x in (-45.9,45.9):
        for y in (-45.9,45.9):p.circle(x,y,7.2,'E0AAB1',R)
    for x in (-53,53):p.rect(x,0,5,26,1,'C96A79',R)
    p.center(58,56)
    p.drill('PB1',lambda x,y:((-10 if x>0 else 10),1.3))
    p.h(-55.5,55.5,54,-16,'111')
    p.v(54,-54,-55.5,-13,'108')
    p.h(-45.9,45.9,-45.9,24,'91.8   /   4 × M3')
    p.v(45.9,-45.9,45.9,27,'91.8')
    p.h(-48.5,48.5,21,-15,'97   /   贯穿')
    p.v(48.5,-48.5,21,15,'97')
    leader(q,[p(-42.64,42.64),(70,92),(84,92)],'R20   × 4')
    leader(q,[p(53.75,52.25),(197,70),(180,70)],'R6   × 4')
    leader(q,[p(-53,-12),(55,187),(73,187)],'5 × 26    R1')
    leader(q,[p(43.36,-43.36),(179,203),(161,203)],'Ø7.2')
    q.text(124,146,'PB1',22,R,'Mono','C')
    q.text(124,161,'Z = 2.5     底框',10,T,'Bold','C')
    q.text(124,169,'Z = 4.5     四个台面',10,T,'Bold','C')
    q.text(124,177,'Z = 15      双柱',10,T,'Bold','C')
    q.text(124,273,'俯视   /   孔序对照右表，独立 Z 值从底面向上量',10,T,'Bold','C')
    x=254;w=153
    q.band(x,38,w,'孔组与控制面','以成品尺寸验收')
    holegrid(q,'PB1',x,51,[25,23,21,23,61])
    panel(q,91,[
      ('先做四个支承面','从厚料留下左右两根 5 × 26 立柱，中心 X = ±53、Y = 0。柱外角 R1。四个 Ø7.2 同轴台面比底框高 2。内窗与外形同心。'),
      ('钻攻到各自的平面','01–04 从 Z4.5 攻穿。05–08 从 Z15 用 Ø2.05 钻至整径深 8，M2.5 × 0.45 有效牙至少 6.5。不能把钻尖计入。'),
      ('减小薄壁变形','先粗后精，底框两面分次对称去料，释放装夹后复测。支承台与立柱端面不留刀脊。处理后通规查牙，螺孔遮蔽。'),
      ('单件验收目标','底面平面度 0.08，四角支承共面度 0.04，两柱顶等高差 ≤ 0.04。用板框样片查直装间隙。其余要求见 07 页。')],dy=40)
    q.text(x,265,'文件    STEP/PB1.step     ·     Drilling.csv    01–08',10,B,'Bold')
def bridge(q):
    begin(q,'PB2    /    横梁与下沉螺钉','7075-T6  整体加工  ·  香槟金阳极氧化  ·  数量 1  ·  图示从 +Z 看。沉孔开在反面。PB4 分两张贴在正面，禁止包覆提手。')
    p=Plan(q,133,92,1.95)
    p.rect(0,0,111,26,2,'FFF2D9')
    p.rect(0,0,13.4,26,1.5,'E4C382',G,.23)
    p.center(57,16)
    for x in TAG_X:
        p.rect(x,0,16,16,1.8,WT,T,.22)
        p.rect(x,0,12,12,0,'',L,.18)
    for y in (-7,7):p.circle(0,y,6.2,'',G,.21)
    p.drill('PB2',lambda x,y:((8 if x<=0 else -8),1))
    p.h(-55.5,55.5,13,-20,'111')
    p.h(-53,53,-8,27,'106')
    p.v(13,-13,-55.5,-9,'26')
    p.v(8,-8,53,15,'16')
    for x,txt in zip(TAG_X,('13','14 / 15')):
        q.text(*p(x,-.9),txt,10.1,R,'Bold','C')
    q.text(133,145,'正面    /    阴影为提手接触范围，外圈为背面沉孔投影',9.7,T,'Bold','C')
    x=263;w=144
    q.band(x,38,w,'钻孔与方向')
    holegrid(q,'PB2',x,51,[24,22,18,21,59])
    q.notice(x,90,w,54,'05–06    先沉孔后装提手','从下表面 Z0 加工 Ø6.2 深 3.2 平底沉孔。保留 1.4 实体，螺钉头不得凸出。01–04 从上面 Z4.6 穿透，用 M2.5 螺钉锁在 PB1 的两柱。')
    q.band(13,157,233,'经孔轴的局部断面','同一横梁，放大比例不同')
    z=232;k=8.
    a=78
    q.rect(a-43,z-4.6*k,86,4.6*k,'FFF2D9',BK,.36)
    for i in (-1,1):
        u=a+i*1.7*k;v=a+i*3.1*k
        q.lines([(u,z-4.6*k),(u,z-3.2*k),(v,z-3.2*k),(v,z)],BK,.33)
    q.rect(a-1.7*k,z-4.6*k-.3,3.4*k,1.4*k+.45,WT)
    q.rect(a-3.1*k,z-3.2*k+.18,6.2*k,3.2*k+.13,WT)
    q.line(a,180,a,239,L,.15,(3,1))
    dim(q,a-1.7*k,a+1.7*k,z-4.6*k,-9,'Ø3.4')
    dim(q,a-3.1*k,a+3.1*k,z,10,'Ø6.2')
    vdim(q,z-4.6*k,z,a-43,-10,'4.6')
    vdim(q,z-3.2*k,z,a+43,9,'3.2')
    q.text(a,255,'05、06    下方入钉',10.8,R,'Bold','C')
    a=195
    for x0 in (a-39,a+1.45*k):q.rect(x0,z-4.6*k,39-1.45*k,4.6*k,'FFF2D9',BK,.36)
    q.line(a,180,a,239,L,.15,(3,1))
    dim(q,a-1.45*k,a+1.45*k,z-4.6*k,-9,'Ø2.9')
    vdim(q,z-4.6*k,z,a+39,9,'4.6')
    q.text(a,255,'01–04    上方入钉',10.8,R,'Bold','C')
    q.text(129,270,'外角 R2 × 4     /     贴标前检查螺钉头低于反面，检查横梁下表面无弯曲毛刺',10,T,'Bold','C')
    panel(q,157,[
      ('PB4 两枚','16 × 16，角 R1.8，白色哑光 PETG。含胶 0.20。黑框 12。中心 (−19, 0)、(+29, 0)，中心距 48。印刷面 Z4.8。'),
      ('先贴后装','用 A350-B99-Labels.pdf 第 2 页对齐端孔。两个码字头同向。左 13，右 S2 用 14，FIO1 用 15。贴片和螺钉不能接触。'),
      ('外观与复测','两面保持平行，板厚 4.60 ±0.03。左端可刻板型，离贴片边缘 ≥ 2。完工后测黑框中心和朝向。')],x,w,39)
def handle(q):
    begin(q,'PB3    /    开底提手','7075-T6  整体加工  ·  香槟金阳极氧化  ·  数量 1  ·  两侧各一条向下贯通的指槽。承力面在底面以上 7.4，不得上下倒置。')
    p=Plan(q,103,116,5.35)
    p.rect(0,6.2,26,12.4,0,'FFF2D9')
    # +X elevation. The cutter extends below the blank. Only the upper R1.5 pair remain.
    x,y=p(-8,7.4);s=p.k
    q.rect(x,y,16*s,9*s,'F6D89B',R,.33,1.5*s)
    q.rect(x-.24,116+.17,16*s+.48,12,WT)
    q.line(x,116,x+16*s,116,R,.33)
    p.h(-13,13,12.4,-10,'26')
    p.h(-8,8,0,16,'16')
    p.v(12.4,0,-13,-13,'12.4')
    p.v(7.4,0,13,12,'7.4')
    leader(q,[p(-7.56,6.96),(68,65),(84,65)],'R1.5')
    q.text(103,103,'切深 2.4',11,R,'Bold','C')
    q.text(103,145,'从 +X 看    /    另一侧镜像',10,T,'Bold','C')
    v=Plan(q,262,116,5.35)
    v.rect(0,6.2,13.4,12.4,0,'FFF2D9')
    for i in (-1,1):
        v.rect(i*5.5,3.7,2.4,7.4,0,WT,WT,.0)
        q.lines([v(i*6.7,7.4),v(i*4.3,7.4),v(i*4.3,0)],R,.37)
    for i in (-1,1):
        q.lines([v(i*6.7,7.4),v(i*6.7,7.85),v(i*6.25,7.4)],WT,.45,True,WT)
        q.line(*v(i*6.7,7.85),*v(i*6.25,7.4),R,.34)
    leader(q,[v(-6.47,7.62),(215,61),(195,61)],'C0.45')
    v.h(-6.7,6.7,12.4,-10,'13.4')
    v.h(-4.3,4.3,0,16,'8.6')
    v.v(12.4,7.4,6.7,12,'5')
    q.text(262,145,'在 Y = 0 剖开，沿 +Y 看',10,T,'Bold','C')
    v=Plan(q,365,82,3.3)
    v.rect(0,0,13.4,26,1.5,'FFF2D9')
    for y in (-7,7):
        v.circle(0,y,2.5);v.circle(0,y,3,'',R,.16)
        cross(q,*v(0,y),5.9)
    v.v(7,-7,6.7,11,'14')
    q.text(365,145,'底面    /    4 × R1.5',10,T,'Bold','C')
    q.band(13,158,190,'底面钻攻','XY 中心为零，Z0 贴横梁')
    holegrid(q,'PB3',13,172,[31,30,30,26,73])
    q.notice(13,201,190,38,'有效牙 7.5，整径深 9','从底面沿 +Z 加工。两孔同在 X0，Y = ±7。钻尖和攻丝排屑另留空间，禁止钻透顶面。配 M3 × 8，名义旋入 6.6。')
    q.para(13,252,'装后从 WB1 槽底到台肩 27。两只钩指的承力面同时贴肩，抓取前用独立支承和塞尺核对双侧，不得靠驱动挤合。',189,10.6,6.1,end=270)
    panel(q,159,[
      ('加工承力肩','沿 ±X 进刀，槽中心 Y0，宽 16。槽底在 X = ±4.3。槽顶两角 R1.5，承力直边长 13，下沿贯出。双肩外棱 0.45 × 45°，详见 Grip/A350-Grip.pdf。'),
      ('首件配对','总宽 13.40 ±0.03、颈宽 8.60 ±0.04，肩高 7.40 ±0.03。双方肩高差 ≤ 0.02。氧化后测，检查接触痕和实际承压面积。'),
      ('受力路径','两钩 → 提手双肩 → 两颗 M3 → 横梁 → 四颗 M2.5 → 托框。夹指不能先碰贴纸、板件或元件。紧固件端部不得顶到盲孔底。')],218,189,39)
def bed(q):
    begin(q,'WB1    /    一进一出两只定位座','POM-C  深灰  ·  数量 2  ·  毛料先调平，槽底为托框落座面。四孔与原 W11 共用。图示从 +Z 看，+Y 向立柱。')
    p=Plan(q,122,151,1.53)
    p.rect(0,0,117.6,116,6,'AFBBC2')
    p.rect(0,0,114,111,3,LG)
    p.rect(0,0,17,17,2,'F7DFAB',G)
    p.drill('WB1',lambda x,y:((-12 if x>0 else 12),1.15))
    p.center(62,60)
    p.h(-58.8,58.8,58,-16,'117.6')
    p.v(58,-58,-58.8,-12,'116')
    p.h(-49,49,-37,45,'98')
    p.v(37,-37,49,31,'74')
    p.h(-57,57,11,-21,'114    /   R3 × 4')
    p.v(55.5,-55.5,26,11,'111')
    leader(q,[p(-8.1,8.1),(93,126),(74,126)],'17 × 17   R2')
    leader(q,[p(-49,-37),(65,187),(84,187)],'Ø8.4  深 4.5')
    leader(q,[p(57.04,56.25),(180,79),(166,79)],'R6')
    q.text(122,271,'托框入槽后名义单边余量 1.5。入料与出料均按同一方向安装。',10,T,'Bold','C')
    x=247;w=160
    q.band(x,38,w,'平底槽与通孔','底面 Z0')
    holegrid(q,'WB1',x,50,[24,23,20,22,71])
    q.tbl(x,78,[73,43,44],['从顶面向下','加工深度','终面 Z'],[
        ['外框顶面','0','16'],
        ['114 × 111 口袋','3','13'],
        ['17 × 17 标记槽','再下 0.25','12.75'],
        ['4 × Ø8.4 平底沉孔','从 Z13 下 4.5','8.5']],9.4,9.9,em=(2,))
    q.para(x,136,'沉孔从口袋底计深。螺钉头与口袋底须留间隙。W03 居中黏贴，成品上表面 Z12.95，不能顶起托框。外侧薄边严禁夹扁。',w,10.5,5.9,end=152)
    q.band(x,163,w,'W01 上的全局位置','中心孔口投影')
    pts=[(33,spec.PICK['T1']),(23,spec.DROP['T1'])]
    data=[]
    for i,(a,b,z)in pts:
        data.append([str(i),n(a)+', '+n(b),n(a-49)+' / '+n(a+49),n(b-37)+' / '+n(b+37)])
    q.tbl(x,175,[24,44,48,44],['W03','座中心 X, Y','孔 X','孔 Y'],data,10.2,10.4,em=(0,))
    q.notice(x,216,w,58,'检查定位座与相邻件','四孔交叉组合。更换前支承好机构，隔离动力电源和气源，拆下两只 W11 并移走 31、21。两只 WB1 经空槽干装，确认 T2 邻座、入料区和相机立柱均无遮挡。复核 W01 下侧无穿出。')
def stack(q):
    begin(q,'轴向装配关系与首件尺寸','剖切示意沿 X 贯穿提手中心。标注 Z 从 W01 上表面量，方位与安装一致。中间图把实际位于四角的压紧件独立放大。')
    q.band(13,38,244,'A   /   横梁中面  Y = 0','固定件与随行件分色')
    p=Plan(q,135,173,1.92)
    def box(a,b,z,Z,fill,border=BK):
        p.rect((a+b)/2,(z+Z)/2,b-a,Z-z,0,fill,border,.24)
    box(-61,61,-4,0,'B7C3CA')
    box(-58.8,58.8,0,12.75,'C7CFD0')
    for i in (-1,1):
        def rx(a,b,z,Z,bg):box(*sorted([i*a,i*b]),z,Z,bg)
        rx(8.5,58.8,12.75,13,'C7CFD0')
        rx(57,58.8,13,16,'C7CFD0')
        rx(48.5,55.5,13,15.5,'B83B4F')
        rx(50.5,55.5,15.5,28,'B83B4F')
    box(-8,8,12.75,12.95,'FFFFFF',T)
    box(-49.5,49.5,18,19.6,'72B096')
    box(-55.5,55.5,28,32.6,'F4CF73')
    for a in TAG_X:box(a-8,a+8,32.6,32.8,WT,G)
    box(-4.3,4.3,32.6,40,'F4CF73');box(-6.7,6.7,40,45.,'F4CF73')
    leader(q,[p(-6.7,40),(108,79),(76,79)],'双肩 40')
    leader(q,[p(0,45),(149,70),(181,70)],'提手顶面 45')
    leader(q,[p(29,32.8),(213,89),(225,89)],'32.8')
    leader(q,[p(-44,28),(75,129),(93,129)],'梁底 28')
    q.text(135,166,'WB1   ·   Z0 – 16',10.5,BK,'Bold','C')
    q.text(135,190,'红色为托框，绿色为板基材。图中略去元件和紧固件。',10,T,'Bold','C')
    q.band(270,38,137,'B   /   板角压紧','单边完整叠层')
    g=Plan(q,311,194,11)
    def piece(w,a,b,co):
        g.rect(0,(a+b)/2-13,w,b-a,0,co,BK,.22)
    piece(7.2,13,17.5,'DD8790')
    piece(6,17.5,18,'F9EFC4');piece(6.9,18,19.6,'72B096');piece(6,19.6,20.1,'F9EFC4')
    piece(3,14.1,20.1,'A2AFBB');piece(5.5,20.1,23.1,'A2AFBB')
    q.line(311,75,311,197,T,.15,(3,1))
    for z,label,y in [(23.1,'23.1  螺钉头顶',76),(20.1,'20.1  头下支承',105),(19.6,'19.6  板顶',117),(18,'18.0  板底',133),(17.5,'17.5  支承顶',145),(14.1,'14.1  螺钉尖',180),(13,'13.0  落座面',194)]:
        a,b=g(1.5 if z==14.1 else 2.65,z-13)
        q.lines([(a,b),(352,b),(358,y),(362,y)],T,.18)
        q.text(364,y+1.22,label,10,BK,'Bold')
    q.text(312,61,'M3 × 6     /     两片 PN3',11.8,R,'Bold','C')
    q.band(13,204,394,'成品尺寸目标','现场首轮配作采用的设计值')
    for j,(a,b)in enumerate([
     ('常规尺寸','铝件线性 ±0.08、孔中心 X/Y 各 ±0.04；POM-C 线性 ±0.12、孔中心各 ±0.06。各页另注优先。锐边去毛刺，不破坏支承肩。'),
     ('螺纹与配合','M3 × 0.5、M2.5 × 0.45，内牙 6H。铝件处理后核孔、通规和止规。座槽深 3 ±0.05，标签凹位深 0.25 ±0.02。贴片不得高于槽底。'),
     ('板件要实测','板角中心 91.8 × 91.8，Ø3.2。四角用光杆试定位，若偏紧不能强压或扩 PCB 孔。查板厚、平面度、垫圈压缩及锁后翘曲。'),
     ('Z 高的复核','测横梁底到最高元件的实际净距，并检查从上方装梁的全程。横梁两柱处 Z28，提手双肩目标 Z40，沿用 T1 抓取中心。')]):
        cell(q,13+j*100,216,94,j+1,a,b,57)
def silhouette(q,kind,cx,cy):
    p=Plan(q,cx,cy,1.52)
    isgreen=kind=='S2'
    fill='EFF6F2'if isgreen else 'F9EBEC'
    p.rect(0,0,111,108,6,'F3DCDF',R)
    p.rect(0,0,99,99,0,fill,BK)
    bounds=[]
    for k,ref,adj,gap,*vals in rows('ComponentSpace'):
        if k!=kind:continue
        x,y,z,a,b,c=map(float,vals)
        colr=B if z<18 else R if float(gap)<1.25 else G if adj=='PB2'and float(gap)<2.5 else '7E9C97' if isgreen else 'AB898A'
        p.rect((x+a)/2,(y+b)/2,a-x,b-y,0,colr,WT,.05)
        bounds.append(c)
    for x in (-45.9,45.9):
        for y in (-45.9,45.9):
            p.circle(x,y,6,WT,R);p.circle(x,y,3.2,PB,R,.15)
    for x in (-53,53):p.rect(x,0,5,26,1,'AF344C',R)
    a,b=p(-55.5,13)
    q.rect(a,b,111*p.k,26*p.k,'',G,.32)
    for i in [-13,13]:q.line(*p(-49.5,i),*p(49.5,i),G,.3,(2,.7))
    # Mark original SW of the unrotated board with a flag outside the seating area.
    s=1 if isgreen else -1
    a,b=p(49.5*s,-49.5)
    q.lines([(a,b),(a-7*s,b+12),(a-28*s,b+12)],B,.36)
    q.text(a-30*s,b+13.1,'原点 SW',10.6,B,'Bold','R'if isgreen else'L')
    return len(bounds),max(bounds)

def boards(q):
    begin(q,'方向与限高    /    只装无外线的独立样板','从元件面俯看，SW 是电路板原始左下角。金框为横梁投影。色块按坐标表画包络，蓝色为背面件，红色强调接近垫圈的器件。')
    for j,kind in enumerate(('S2','FIO')):
        x=13+201*j;w=193
        title='S2    /    逆时针 90°'if not j else 'FIO1    /    原方向 0°'
        q.band(x,38,w,title,'左 13     右 '+str(RIGHT[kind]))
        num,top=silhouette(q,kind,x+w/2,139)
        assert num==(366 if not j else 144)
        q.tbl(x,239,[28,45,60,60],['位号数','最高 Z','横梁下最紧一处','垫圈最近处'],[
          [num,n(top),'J25     1.40'if not j else 'J10     2.40','J7     1.13'if not j else 'J1 / J8     0.85']],9.4,10.2,em=(0,2,3))
        q.text(x,268,('背面低点 Z17.3。量焊锡与引脚到框底、台面、W03 的间隙。'if not j else'Q1–Q4 顶到 Z41.8，位于横梁外。检查朝向与弯脚后的高度。'),10.5,T,'Bold',maxw=w)
def assembly(q):
    begin(q,'从空座到装板    /    先把提手锁在横梁上','断能并独立支承机构，防止轴下坠和夹爪闭合。在防静电工作台完成载具装配。各处螺钉长度、内六角和工具外径见 02 页。')
    q.img('B99Stack.png',13,38,172,187)
    q.notice(13,232,172,41,'拆板顺序','承托红框，先拆两柱上的四颗 M2.5。整套向上移开横梁。再取四颗 M3 × 6 和上垫圈，竖直取板。下垫圈收齐。',co=B,bg=LG)
    x=198;w=209
    for j,(k,msg)in enumerate([
     ('换两只空座','拆下两个 W11 和原码。用 8 颗 M4 × 22 把两只 WB1 装回原位。交叉锁紧，量槽底和中心。贴 33、23。'),
     ('预装横梁','先以孔定位 PB2 和 PB3。从 PB2 的下侧用 2 颗 M3 × 8 拧入 PB3。测头顶未突出、双肩共面，再贴 13 和 14 或 15。'),
     ('检查下支承','把 PB1 放在平整工装上，清洁四个圆台，量相对高度。每角放一片 PN3-A。四角同一批厚度配对。'),
     ('放板，禁止硬压','按 08 页转对 SW 方向，板保持水平，沿 −Z 直放。不得斜插连接器。托框和防静电防护均须与现场工艺相容。'),
     ('压紧板角','每角再放一片 PN3-B。四颗 M3 × 6 先手旋定位，再分级交叉锁紧。检查头未碰邻件，板无弯曲，螺纹端不低于框底。'),
     ('装上横梁组件','两端落在 PB1 的柱顶，四颗 M2.5 × 10 分步交叉拧入。塞尺核对最紧插座。不得只靠螺钉拉正倾斜的梁。'),
     ('称重、试放、复检','测总重和重心，用独立支承把成品放入两只 WB1。查卡边、晃动、翘起和取出路径。清走工具及余料，按 11 页记录。')]):
        cell(q,x,38+33.9*j,w,j+1,k,msg,32.7)
def process(q):
    begin(q,'复核抓取和识别    /    两种样板分别建档','控制器沿用 P1。配置名 B99-S2、B99-FIO 分开保存。换板、换标、换相机或改焦距后，重新做对应参考与独立验证。')
    for j,(src,header,code)in enumerate([
      ('BoardEye','合爪','抓住两侧台肩'),('BoardCarry','托起','只有载具随行'),('BoardDrop','落座','坐稳后卸载')]):
        x=13+j*133.6
        q.img(src+'.png',x,38,126.8,96)
        q.band(x,139,126.8,header,code)
    for j,(a,b)in enumerate([
      ('断能配合','在独立防坠工装内检查提手配合。名义张开位最小间距 1.25，肩下 1 处合拢的最小间距 0.65。先核手指行程、肩下空间及两侧同时接触。'),
      ('两种夹具，三类图','校准时两槽空，显示 33 和 23。到位时由 13 与右码共同确定 T1。T2 的 12、32、22 保留。双码看不到时禁止猜测。'),
      ('四组独立参考','进料和出料各拍装板、空框。空框要装回横梁与双码，移去松动件。各组至少 3 张，再取独立样本核查位置与角度。'),
      ('离线复演','用出料槽中精确摆正的工件示教，进料图复演，出料图核对。每帧需同时满足标签、承载区四处板面和另一槽空位。'),
      ('异常必须复位','发现遮挡、空框、错板、放歪、板弯、姿态超限或标识不符，保持停机。仅凭图案不能检查焊点、螺钉、实际夹力或有无通电。'),
      ('换回通用版','卸下两只 WB1，恢复 W11 与 31、21。换标准 T1 托片及 ID 11。切回 P1 后重新建站和示教，保留独立记录。')]):
        cell(q,13+(j%3)*133.6,158+(j//3)*51.5,127,j+1,a,b,49)
    q.text(13,271,'未完成机械防护、外部急停与隔离、掉件防护、失压制动及实物验收前，禁止通电动作。图为运动学模拟。',11,R,'Bold')
ITEMS=[
 ('01','来料','板号、板重和实测板厚','板 ≤ 300 g，厚按实测复核'),
 ('02','空座','入料、出料槽底及标记面 Z','13 / 12.95，标记低于座面'),
 ('03','托框','落座平面与四个垫台','平面度 0.08，四台共面度 0.04'),
 ('04','压板','四对 PN3、板厚与端部','等厚配对，无弯曲、压件或穿出'),
 ('05','净距','梁底与元件、垫圈与邻件','记录最小值，对照 08 页后评定'),
 ('06','提手','双肩高度 Z，左右差','目标 40，两肩差 ≤ 0.02'),
 ('07','紧固','4 种连接拧紧值和复测时间','填工艺卡编号与实测，查蠕变'),
 ('08','进出','两座手动垂直放入和取出','测四边及底部，修正例最小侧隙 0.825 仅供对照'),
 ('09','受力','总重、偏心及防掉落工装','记录实测与静态、动态试验编号'),
 ('10','抓取','开口、合拢、承力及失压','需专项验收，记录独立支承条件'),
 ('11','标签','左码 / 右码 / 两个空槽码','13 / 14 或 15 / 33 和 23'),
 ('12','定位','两工具两工位独立测量','每组 ≥ 3，≤ 0.16 mm、0.22°'),
 ('13','拒绝','空框、错板、遮挡、缺码','各工位均拒绝，保存原图与结果'),
 ('14','外部条件','隔离、防护、制动、停止试验','按整站验收另立记录，注明编号')]
def record(q):
    begin(q,'首件实测记录    /    一板一框一个编号','空白值表示未验证。记录量具、工艺卡与原始照片编号。实测合格需按相应图纸和整站验收条件评定。')
    q.tbl(13,38,[37,77,39,76,50,115],['板型','板号 / 工单','托框号','座号 / 工位','相机 / 配置名','测量日期 / 操作者'],[['','','','','','']],12,10)
    q.tbl(13,70,[15,28,72,95,89,42,53],['序','类别','对象','名义值或检查方法','实测 / 量具编号','结论','记录 / 签名'],[
        [*x,'','','']for x in ITEMS],11.25,10.1,em=(0,1))
    q.text(13,252,'异常与处置',10.8,R,'Bold');q.line(40,253,407,253,L)
    q.text(13,270,'机械复核',10.8,R,'Bold');q.line(38,271,139,271,L)
    q.text(149,270,'视觉复核',10.8,R,'Bold');q.line(173,271,274,271,L)
    q.text(284,270,'风险项 / 附件',10.8,R,'Bold');q.line(315,271,407,271,L)
    if (D/'Record.csv').is_file():return
    writecsv(D/'Record.csv',['板型','板号','框号','日期','序','分类','测点','要求或方法','实测','量具编号','结论','记录与签名'],
             [['','','','',*r,'','','','']for r in ITEMS])
def main():
    assert len(rows('Drilling'))==20 and len(rows('Fasteners'))==18 and len(rows('Tools'))==36
    assert len(rows('ComponentSpace'))==510 and all(r[-1]=='PASS'for r in rows('Readback'))
    q=Sheet(PAPER,'B99   ·   载板工装与装配','B99')
    for fn in [heading,stock,base,bridge,handle,bed,stack,boards,assembly,process,record]:fn(q)
    q.save()
    from .paper_images import pack
    pack(q.path)
    assert audit(q.path)==11
    import fitz
    with fitz.open(q.path)as doc:
        dest=[r['page']for r in doc[0].get_links()]
        assert [int(v)if isinstance(v,str)else v+1 for v in dest]==list(range(2,12))
if __name__=='__main__':main()
