"""A3 shop wiring book, pneumatic routes, physical strip map and printable line markers."""
from .paper import *
from .installation import OUT,CAB
from a350.wiring import terminals
D=CAB/'Cell'
class Book(Sheet):
    def __init__(self):
        super().__init__(OUT/'A350-Wiring.pdf','A350   /   现场接线与气动安装','EW')
    def node(self,x,y,w,label,detail='',co=BK,h=15):
        self.rect(x-w/2,y-h/2,w,h,WT,co,.34,1)
        self.text(x,y-.15 if detail else y+1.3,label,10,co,'Bold','C',w-3)
        if detail:self.text(x,y+4.6,detail,8.9,T,'Cn','C',w-3)
    def dot(self,x,y,co=BK):self.circle(x,y,.84,co)
    def arrow(self,x,y,X,Y,co=T,w=.4):
        d=math.hypot(X-x,Y-y)
        if d<3:raise ValueError((x,y,X,Y))
        u,v=(X-x)/d,(Y-y)/d
        self.line(x,y,X-u,Y-v,co,w)
        self.lines([(X,Y),(X-u*2.5+v*1.25,Y-v*2.5-u*1.25),(X-u*2.5-v*1.25,Y-v*2.5+u*1.25)],'',0,True,co)
    def link(self,a,b,y,s='',co=T):
        self.arrow(a,y,b,y,co,.36)
        if s:self.text((a+b)/2,y-2.4,s,9.2,co,'Bold','C',b-a-1)
    def contact(self,x,y,tag,numbers='13   14',nc=False,co=BK):
        for u in [x-5.5,x+5.5]:self.circle(u,y,.71,WT,co,.29)
        if nc:self.line(x-5.5,y,x+6.65,y,co,.47);self.line(x+4,y-2.4,x+7,y+2.4,co,.37)
        else:self.line(x-5.5,y,x+4.8,y-3.65,co,.43)
        self.text(x,y-5.6,tag,10.8,co,'Bold','C',34)
        self.text(x,y+5.35,numbers,9,T,'Mono','C',37)
    def unit(self,x,y,tag,s='',color=B):
        self.rect(x-12,y-4.6,24,9.2,WT,color,.38)
        self.text(x,y+1.5,tag,10.2,color,'Bold','C',21)
        if s:self.text(x,y+9.1,s,9.1,T,'Cn','C',59)
    def branch(self,x,y,coords,co=T):
        self.lines([(x,y)]+coords,co,.39);self.dot(x,y,co)
    def sign(self,y=270):
        for x,k in [(13,'装配'),(94,'复核'),(175,'工位编号'),(264,'日期'),(346,'缺陷记录')]:
            self.text(x,y,k,9.5,T,'Bold');self.line(x+17,y+1,x+61,y+1,L)
    def cover(self):
        self.begin('使用顺序     /     01','装配工位接线图册','低压直流侧、两路 CAN、气动快换、工具识别、双路真空与照明')
        self.img('Patch.png',13,37,214,167)
        self.band(237,40,170,'先识别端子，再核回路','P1    /    端子外侧')
        rows=[['01','控制盒内','H01–03 先做短线。电源分三路进板。'],
              ['02','线束引出','按前、后排安装。贴签后再穿护口。'],
              ['03','电源隔离','先接无电源端，最后接保险后的源端。'],
              ['04','机外配线','沿 TX 行接至柜内器件，按同名端子追踪。'],
              ['05','阀与管','先接排气和回路，最后接受控气源。'],
              ['06','低压验证','假负载、状态、继电器和互锁逐个验证。']]
        self.tbl(237,53,[16,34,120],['序','工序','要点'],rows,11.5,10.1,em=(0,))
        self.notice(237,140,170,55,'安全边界   /   试制阶段',
            '图册覆盖直流柜、工作台与低压执行器接口。保护系统、交流侧、关节抱闸、防坠和围挡须单独完成并验证。\n隔离电源和气源前先支撑机械臂和工具。阀断电会使夹爪合拢并丢失吸力。禁止进入可能坠落或夹持的空间。',size=11)
        self.band(13,204,394,'线标怎么读','同一线号，从两端查')
        for i,(tag,title,sub)in enumerate([('I02-2','板内线','FIO J2.2 至 X41.05 内侧'),('TX-23','端子外侧','X41.05 到 PS2 的 3 号常开端'),('VL-17','机柜内','LS7 的 4 号输出至 PS2 的 1 号端'),('AHUNLOCK','随臂管','TU 分流至主盘解锁口')]):
            x=13+i*99.5
            self.text(x,228,tag,18,R,'Mono');self.text(x,237,title,11.5,BK,'Bold')
            self.text(x,245,sub,9.4,T,maxw=92)
            if i<3:self.line(x+94,218,x+94,247,GR,.3)
        self.sign()
    def rail(self):
        self.begin('布线基准     /     R01','控制盒与端子排','从正面上方看，右为 +X，上为后排。图中接线为板侧。每位外侧只接一根线。')
        self.img('PatchPlan.png',13,35,172,214)
        self.text(99,256,'朝向操作者    /    FRONT    −Y',10,R,'Bold','C')
        self.band(193,39,214,'六组端子标号','一排内沿 +X 递增')
        self.tbl(193,51,[26,28,35,125],['编号','位置','范围','按小号到大号'],[
            ['X11','前','01–04','S2 逻辑电源、先导电源，各正、负'],
            ['X12','前','01–03','T1、T2 入座输出，DI_COM'],
            ['X21','前','01–08','解锁、张爪、真空、灯控，各正、开关负'],
            ['X22','前','01–02','FIO 现场正、负'],
            ['X31','后','01–03','气源、保护许可、DI_COM 绝缘测试位'],
            ['X41','后','01–24','1 至 8 路，每路三个端子，见下表']],9.5,10,em=(0,))
        self.band(193,128,214,'X41 的 24 位','每三位对应一个 J')
        labels=read(CAB/'Terminals.csv');w={r[0]:r[5] for r in labels}
        xx=[]
        for j,task in enumerate(['锁气压','解锁位置和气压','T1 编码','T2 编码','爪闭','双真空','爪开','机械锁紧'],1):
            a=[3*j+i for i in (-2,-1,0)]
            vals=[w['X41.%02d'%i]for i in a]
            xx.append(['J'+str(j),task,*['%02d   '%k+('封'if v.startswith('PARK')else v)for k,v in zip(a,vals)]])
        self.tbl(193,140,[23,49,47,47,48],['FIO','用途','正电','输入','现场 0 V'],xx,9.8,10.2,em=(0,3))
        self.text(193,238,'封  =  外端不接并加护盖。X41.10、.13、.19 仍可能带电。',10.7,R,'Bold')
        self.text(193,247,'X41.07 只经 K8、KX 给工具供电。X41.21 回 K8.A2。',10.4,T)
        self.sign()
    def dc(self):
        self.begin('电气原理     /     PWR','两路直流电源与回流','只画直流侧。额定值与器件保护配合须按台架实测确认。黑线为工作回路，保护地另接。')
        self.band(13,39,185,'控制与传感    /    24 V','PS24    5 A')
        self.band(213,39,194,'关节侧    /    48 V','PS48    10 A')
        for x,tag,co in [(24,'BP',R),(187,'B0',B),(224,'VM+',R),(396,'VM0',B)]:
            self.text(x,62,tag,11,co,'Mono','C')
            self.line(x,66,x,200,co,.65)
        for j,(f,func,route)in enumerate([('1 A','S2 J1','X11.01   .02'),('0.5 A','S2 J20','X11.03   .04'),
            ('1 A','FIO J16','X22.01   .02'),('0.5 A','BD','入座、气压、保护反馈'),('0.5 A','DC12','12 V 灯触发')],1):
            y=54+j*24
            self.line(24,y,187,y,T,.35)
            for x,co in [(24,R),(187,B)]:self.dot(x,y,co)
            self.node(56,y,40,'FU'+str(j),f,R)
            self.node(130,y,83,func,route,B)
        self.text(105,193,'BP 接 PS24 正端，B0 接负端',10.1,T,'Bold','C')
        self.text(310,61,'PS48+  →  FM0  →  PROT  →  VM+     /    PS48−  →  VM0',9.7,BK,'Bold','C',139)
        for j,(f,m) in enumerate(zip([3,5,5,3,3,2],['M1','M2V','M3','M4','M5','M6']),1):
            y=59+j*16.6
            self.line(224,y,396,y,T,.34)
            for x,co in [(224,R),(396,B)]:self.dot(x,y,co)
            self.node(257,y,45,f'FM{j}     {f} A',co=R,h=10)
            self.node(331,y,50,f'J{j}    /    {m}',co=BK,h=10)
            self.text(292.7,y-2,'48-'+str(j),9.2,T,'Mono','C')
        for y,txt in [(177,'DSR      4   +         再生能量         −   5'),(194,'RD      2.2 kΩ     /     5 W      泄放')]:
            self.line(224,y,396,y,T,.32)
            for x,co in [(224,R),(396,B)]:self.dot(x,y,co)
            self.node(310,y,112,txt,co=V,h=10)
        self.line(187,200,187,207,B,.4);self.line(396,200,396,207,B,.4);self.line(187,207,396,207,B,.4)
        self.node(291.5,207,84,'B0.10    单点参考    VM0.8',co=B,h=8)
        self.notice(13,219,185,38,'上电顺序','先隔离 48 V 和阀，给 S2 做单板限流首检。板间信号经 H01。H02、H03 传递先导。FU2 与 FU3 不得在板端短接。板端 24 V 电源只能供现场与逻辑负载。')
        self.notice(213,219,194,38,'储能与急停','DSR 在关节侧并接。电容残压须实测。RD 仅泄放。PROT 代表独立受监控断能、制动配合与预充接口。切断 48 V 会失去主动保持。禁止短接保护单元。')
        self.sign()
    def can(self):
        self.begin('双 CAN     /     C01 + C02','动力各自回柜，总线沿干线分接','主站在一端。每个分叉处分别做 H、L 两个三通。图中为信号线，48 V 供电另见电源图。')
        for y,j,code,place,lead,pin in [(38,1,'C01','回转、肩、肘',('M1   /   J1','M2D   /   J2','M3   /   J3'),[111,85]),(141,2,'C02','前臂、腕、末轴',('M4   /   J4','M6   /   J6','M5   /   J5'),[86,147])]:
            self.band(13,y,394,'CAN '+str(j)+'     '+place,'1 Mbit/s    ·    扩展帧')
            t=y+34
            self.node(36,t,42,'S2   J'+str(12+2*j),'1 H   /   2 L',BK,23)
            for q,c in [(-4,OR),(4,B)]:
                self.line(57,t+q,362,t+q,c,.5)
                self.text(62,t+q-1.1,'H' if q<0 else 'L',9,c,'Mono')
                for x in (146,256):
                    self.line(x+q,t+q,x+q,t+34,c,.35)
                    self.dot(x+q,t+q,c)
            for x,k in [(74,'J'+str(13+2*j)),(348,'RT'+str(j))]:
                self.rect(x-2,t-4,4,8,WT,BK,.4)
                self.text(x,t+12,k,10,R,'Mono','C')
                self.text(x,t+17,'120 Ω',9,BK,'Bold','C')
            for i,x in enumerate([110,201,312]):
                self.text(x,t-9,code+'-'+chr(65+i),10,BK,'Mono','C')
            for i,x in enumerate([146,256]):
                self.text(x,t-9,'Y'+str(j)+str(i+1),10,R,'Mono','C')
                self.text(x+9,t+19,code+'-S'+str(1+i),9,BK,'Mono')
                self.text(x+9,t+25,'约 '+str(pin[i])+' mm',9,T)
                self.node(x,t+42,67,lead[i],'短支线，末端不加电阻',V,16)
            self.node(384,t,44,lead[2],'干线末端',BK,23)
            self.text(36,t+26,'3    REF'+str(j),10,T,'Mono','C')
            self.text(36,t+32,'柜内绝缘测试柱',9.1,T,'Cn','C')
            self.text(317,t+31,'白   CAN_H',10,OR,'Bold')
            self.text(317,t+39,'蓝   CAN_L',10,B,'Bold')
            self.text(317,t+47,'黑   0 V 参考',10,T,'Bold')
        self.notice(13,236,192,36,'末端电阻','断电后分别测两路 H 到 L，目标约 60 Ω。关节或调试器如已有终端，需计入总数。每条总线只在两个物理端点接入终端电阻。')
        self.notice(214,236,193,36,'线序与分支','肩轴 M2V 与 M2D 为不同插头。M6 先用供应商针号图验证。分支标长为模型外露长度，装上尾套后须实测。每支含插头与板内段小于 300 mm。')
    def valves(self):
        self.begin('输出与工具     /     Y01–04','解锁、张爪、真空和照明','触点常态按线圈未得电。RET1–4 为低侧开关，直接接地会绕过软件。外部 KQ 的三个常开触点须由独立许可回路驱动。')
        self.band(13,38,394,'现场电源来自 FIO P24','低侧命令电路')
        def horizontal(y,src,dst,cuts,sink,note,start=44,end=364):
            self.text(start-4,y+1.4,src,10.3,R,'Mono','R')
            self.text(end+4,y+1.4,dst,10.3,B,'Mono')
            left=start
            for x,tag,k,closed in cuts:
                self.line(left,y,x-5.5,y,BK,.32);left=x+5.5
                self.contact(x,y,tag,k,closed)
            self.line(left,y,277,y,BK,.32)
            self.unit(289,y,sink,note)
            self.line(301,y,end,y,B,.36)
            for x,c in [(start,R),(end,B)]:self.circle(x,y,.9,WT,c,.32)
        for j,tag,note,y in [(1,'V1','5/2   解锁',62),(2,'V2','3/2   张爪',105),(3,'V3','3/2   真空',131),(4,'K4','24 V   灯使能',157)]:
            cuts=[] if j==4 else [(94,'KQ',f'{j}3    {j}4',False)]
            if j==1:cuts.extend([(149,'KY1','11    14',False),(204,'KY2','11    14',False)])
            horizontal(y,'X21.%02d'%(2*j-1),'X21.%02d'%(2*j),cuts,tag,note)
            self.text(331,y-3,'RET'+str(j),8.9,B,'Mono','C')
            self.text(57,y-3,'P24',9.2,R,'Mono','C')
        self.branch(246,62,[(246,82),(277,82)])
        self.branch(333,62,[(333,82),(301,82)],B)
        self.text(246,58,'BU+',9.1,T,'Mono','C');self.text(334,70,'BU−',9.1,T,'Bold','C')
        self.unit(289,82,'KX','并联 V1',R)
        self.text(49,84,'KY1、KY2 分别跟随左、右工具座的到位输出。',10.4,T)
        self.band(13,174,394,'触点电源与灯触发','硬件联锁')
        self.text(37,198,'X41.07',10.2,R,'Mono','R')
        self.line(41,196,84.5,196,R,.37);self.contact(90,196,'K8','11    14')
        self.line(95.5,196,139.5,196,R,.37);self.contact(145,196,'KX','11    12',True)
        self.line(150.5,196,199,196,R,.37);self.node(215,196,32,'BT','分电',R)
        for j in range(3):
            y=186+10*j
            self.lines([(231,196),(246,196),(246,y),(273,y)],R,.34)
            self.text(277,y+1.3,'MT.'+str(2*j+1),10,R,'Mono')
            self.text(299,y+1.3,['T1 编码','T2 编码','爪位传感器'][j],9,T)
        self.dot(246,196,R)
        self.text(40,222,'DC12 +',10.2,R,'Mono','R')
        self.line(42,220,84.5,220,R,.37);self.contact(90,220,'K4','11    14')
        self.line(95.5,220,190,220,R,.37);self.node(226,220,72,'PD4     TRIG 1','＋   12 V 输入   −',P)
        self.line(262,220,337,220,B,.34);self.text(341,221.5,'DC12 −',10.2,B,'Bold')
        self.notice(13,236,191,36,'禁止跨接','KQ 为保护系统的输出触点。两座同时到位不能证明机械臂已经对准。解锁还须处于本次对接窗口，腕部无载，确认主盘与工具均被支撑。')
        self.notice(213,236,194,36,'触点切换','锁到位且无解锁命令才供工具电。K8 由机械锁信号驱动。KX 得电时切断 MT 供电。灯的电力由 PD4 输出，FIO 只驱动 K4 继电器。')
    def sense(self):
        self.begin('传感与工具     /     I01–08','从柜外端子查传感信号','正电由 FIO 供给。无源触点用常开端，PNP 信号输出与 0 V 分开。主盘 MT 的分电由上页 K8 和 KX 控制。')
        self.band(13,39,231,'X41 端子与反馈','输入 1 至 8')
        for k,title in enumerate(['锁紧气压','解锁双确认','T1 编码','T2 编码','夹爪闭合','双吸盘真空','夹爪张开','机械锁定']):
            y=61+23.6*k
            self.text(13,y+1,'I%02d'%(k+1),10.4,R,'Mono')
            self.text(25,y+1,title,9.3,BK,'Bold')
            start=58;stop=206
            names=['.01','.04','BT','BT','BT','.16','BT','.22']
            src=names[k]
            self.text(start+10,y-3.4,src if src=='BT'else 'X41'+src,9.3,R,'Mono','C')
            self.text(stop+3,y+1.2,'X41.%02d'%(3*k+2),9.8,B,'Mono')
            self.circle(start,y,.85,WT,R,.34)
            self.circle(stop,y,.85,WT,B,.34)
            if k in (0,1,5):
                if k==5:
                    self.line(start+.85,y,102.5,y,R,.32);self.contact(108,y,'PS6A','1     3')
                elif k==1:
                    self.line(start+.85,y,96,y,R,.34);self.unit(108,y,'LS7','1 / 4     3 → .06')
                else:self.line(start+.85,y,113.5,y,R,.34)
                self.line(113.5 if k!=1 else 120,y,154.5,y,R,.33)
                self.contact(160,y,{0:'PS1',1:'PS2',5:'PS6B'}[k],'1     3')
                self.line(165.5,y,stop-.85,y,B,.34)
            elif k==7:
                self.line(start+.85,y,96,y,R,.33);self.unit(108,y,'LS8','1 / 4     3 → .24')
                self.line(120,y,stop-.85,y,B,.35)
                self.branch(145,y,[(145,y+19),(159,y+19)],B)
                self.text(145,y-3.8,'B8',9,T,'Mono','C')
                self.unit(171,y+19,'K8','24 V')
                self.line(183,y+19,206,y+19,B,.36)
                self.text(209,y+20.3,'X41.21',9.8,B,'Mono')
            else:
                self.line(start+.85,y,stop-.85,y,B,.34)
                part={2:('MT1','1 → 2   短接'),3:('MT2','3 → 4   短接'),4:('T1-C','5 → 6    8 回线'),6:('T1-O','5 → 7    8 回线')}[k]
                self.node(132,y,61,*part,V)
        self.band(258,39,149,'插合面交叉核线','依原厂针号')
        self.tbl(258,51,[19,47,45,38],['MT','主盘侧','MT1 夹爪','MT2 吸具'],[
            ['1','BT.2','短接 2','封'],['2','X41.08','短接 1','封'],['3','BT.3','封','短接 4'],['4','X41.11','封','短接 3'],
            ['5','BT.4','两只棕线','封'],['6','X41.14','闭爪黑线','封'],['7','X41.20','张爪黑线','封'],['8','X41.15','两只蓝线','封']],9.2,9.4,em=(0,))
        self.band(258,144,149,'S2 独立反馈','J25 与 J26')
        self.tbl(258,156,[28,31,90],['端子','输入','来源'],[
            ['X12.01','DI1','D04-T1 → BD1，另接 KY1'],['X12.02','DI2','D04-T2 → BD2，另接 KY2'],['X12.03','COM','B0.4，共用负端'],
            ['X31.01','DI3','总气压 PS0 常开'],['X31.02','DI4','保护许可 KOK 常开'],['X31.03','COM','只作测试端，外部留空']],9.3,9.4,em=(0,))
        self.notice(258,229,149,43,'分清空锁和带工具',
            '只有实际到位、有效压力、唯一工具编码和正确离座反馈才能表明提走了目标工具。空锁的 LS8 状态要用实物确认。拔下线束不应产生到位信号。')
        self.text(13,270,'触点 1 为公共端，3 为常开。LS 与 D04 用 1 棕、3 蓝、4 黑。',10,T)
    def pneumatic(self):
        self.begin('气路     /     PN','气源、快换和两路独立吸附','箭头表示接续方向。吸附气流朝喷射器。1 为供气，2 或 4 为工作口。ATM 表示按厂商要求排气或呼吸。')
        self.band(13,38,394,'气源与保护','目标 0.55 MPa 表压')
        for x,note,tag in [(32,'洁净干燥','SHOP'),(108,'上锁排气','AV0'),(188,'过滤减压','FR'),(268,'受控供排气','PG'),(347,'分配歧管','MAN')]:
            self.node(x,63,38,tag,note,B)
        for j,(x,X)in enumerate([(51,89),(127,169),(207,249),(287,328)]):
            self.link(x,X,63,'AA0'+str(j+1)+'   Ø8',B)
        self.link(366,389,63,'AA05',B);self.text(390,64,'PS0',10.5,B,'Mono')
        self.lines([(347,70.5),(347,79),(31,79),(31,191)],B,.47)
        for j,y in enumerate([102,147,191],6):
            self.dot(31,y,B);self.link(31,69,y,'AA0'+str(j)+'  Ø6',co=B)
        for y,s,t in [(102,'V1    5/2','复位 → 锁'),(147,'V2    3/2','得电 → 开'),(191,'V3    3/2','得电 → 抽')]:
            self.node(89,y,40,s,t,BK,19)
        for y,port,d,hose,k,to,co in [(96,2,'TL','AHLOCK','锁紧','PS1',G),(110,4,'TU','AHUNLOCK','解锁','PS2',R)]:
            self.link(109,158,y,'口 '+str(port),co)
            self.node(170,y,24,d,co=co,h=9)
            self.link(182,277,y,hose+'   Ø4',co)
            self.node(303,y,52,'MC-'+hose[2:],co=co,h=10)
            side=-1 if port==2 else 1
            self.lines([(170,y+side*4.5),(170,y+side*10),(191,y+side*10)],co,.33)
            self.text(193,y+side*10+1.3,to,9.7,co,'Mono')
        self.text(344,98,'无电锁紧',10.1,G,'Bold');self.text(344,112,'得电解锁',10.1,R,'Bold')
        self.link(109,192,147,'口 2   /   AH5   Ø4',B)
        self.node(226,147,68,'MC-5    /    T1-5','工作盘贯通气口',B)
        self.link(260,333,147,'AT1   Ø4',B);self.node(369,147,72,'MHZ2-16C','开爪口，呼吸口畅通',B)
        self.link(109,132,191,'AE1',B);self.node(141,191,18,'TE',co=B,h=10)
        for k,side in [(3,-1),(4,1)]:
            y=191+side*16;color=V if k==3 else P
            self.lines([(150,191),(156,191),(156,y)],B,.35);self.link(156,174,y,'Ø6',B)
            self.node(194,y,40,'EJ'+str(k),'1 → 2',color)
            self.link(214,234,y,'过滤',color);self.node(246,y,24,'TV'+str(k),co=color,h=9)
            self.link(258,302,y,'AH'+str(k)+'   Ø4',color)
            self.node(320,y,36,'MC-'+str(k),'T2-'+str(k),color)
            self.link(338,376,y,'AT'+str(k),color)
            self.node(391,y,30,'ZP'+str(k),co=color,h=10)
            self.lines([(246,y-4.5*side),(246,y-10*side),(258,y-10*side)],color,.34)
            self.text(260,y-10*side+1.2,'PS6'+('A' if k==3 else 'B'),9.3,color,'Mono')
        self.notice(13,229,193,42,'先固定工具再试气','三只阀的 1 口独立供气。3、5 和先导排气口按厂商图保留。查看止回、节流和排气方向。主盘未装原厂接口板、密封和支撑时禁止供气。')
        self.notice(214,229,193,42,'不能把两条真空侧并联','TE 分配的是压缩空气。两只喷射器各抽一个吸盘，压力开关串联反馈。逐路做漏气、堵塞和释放测试，验证提起和放下。')
    def paths(self):
        self.begin('机体布线     /     P0–P6','线束分段和导槽','以 X −424、Y −117、Z 56 为尺上零点。蓝色竖线是位置标记，分段处不切断电线或气管。')
        path=read(D/'Route.csv');part={r[0]:r for r in path}
        off=0;scale=386./2621.
        self.img('Guide.png',13,39,128,91);self.img('Dress.png',145,39,128,91);self.img('Dock.png',277,39,130,91)
        for x,t in [(13,'01    K17 / K18 夹持，K21 导槽支承'),(145,'02    肘部先出 M3，再出 M4'),(277,'03    进工具前标明气管与传感器')]:
            self.text(x+2,137,t,10.5,R,'Bold',maxw=125)
        self.band(13,148,394,'沿主线束的累计长度','分支定位    /    mm')
        for i in range(7):
            key='P'+str(i);c=part[key];length=float(c[4]);x=17.+off*scale;w=length*scale
            self.rect(x,171,w,12,PB if i%2 else GR)
            self.line(x,167,x,186,B,.4);self.text(x,165,str(round(off)),9.4,B,'Mono','C')
            self.text(x+w/2,178.5,key+'   Ø'+fmt(float(c[3])),10,BK,'Bold','C',w-2)
            off+=length
        x=17.+off*scale
        self.line(x,167,x,186,B,.4);self.text(x,165,str(round(off)),9.4,B,'Mono','C')
        for j,(p,name)in enumerate([(370,'M1'),(1062,'M2V'),(1084,'M2D'),(1473,'M3'),(1692,'M4'),(1817,'M5 / M6'),(2554,'SQ / EM'),(2621,'五气管')]):
            x=17+p*scale;y=190+10*(j%2)
            self.line(x,183,x,y,R,.26)
            self.text(x if j!=7 else x-5,y+4.3,name,9.7,R,'Bold','C')
        self.notice(13,218,126,45,'余量留在固定端','P0 从零点向下穿过台面，累计约 238。柜端共预留 650。按落点修整，不能从回转段抽线。')
        self.notice(147,218,126,45,'腕部最紧弯','P5 中心线最小半径 27.57，束内侧约 19.17。不可用厂家静态安装半径替代动态选型。')
        self.notice(281,218,126,45,'活动检查','先在机械支撑下逐姿态试摆。验线夹防滑、管壁回弹和出线方向。供气后重测弯曲和端部拉力。')
        self.sign(273)
    def bench(self):
        self.begin('台面布局     /     W30','工装台固定孔与引线孔','俯视图。此页缩放示意，切削与放样请用 Bench/W30.dxf 和坐标表。台架顶面 Z −86，参考实厚 12。')
        k=.202;x=142;y=173
        def p(X,Y):return x+k*X,y-k*Y
        self.rect(*p(-600,630),k*1200,k*960,LG,BK,.45,k*16)
        self.rect(*p(-400,450),800*k,600*k,WT,T,.36)
        self.line(*p(-550,0),*p(550,0),L,.23,(3,2))
        self.line(*p(0,-293),*p(0,580),L,.23,(3,2))
        self.circle(x,y,k*78,'',R,.38);self.text(x,y-3,'J1',11,R,'Mono','C')
        self.text(x,y+5,'0, 0',8,T,'Mono','C')
        self.text(x+8,y-103,'+Y',11,T,'Mono');self.text(x+100,y-4,'+X',11,T,'Mono')
        self.text(x,y+53,'操作者侧     −Y',11,T,'Bold','C')
        self.text(x+36,y-78,'W01    800 × 600',10,T,'Bold','C')
        self.text(x,y-119,'W30    1200 × 960',10,T,'Bold','C')
        holes=read(D/'Bench'/'W30.csv')
        for j,(ref,u,v,d)in enumerate(holes):
            X,Y=p(float(u),float(v));self.circle(X,Y,k*float(d)/2.,WR,R,.34)
            if j<12:
                self.text(X+(4 if j<6 else -4),Y+1.2,'%02d'%(j+1),9,R,'Mono','L'if j<6 else'R')
            else:
                dx,dy=[(-6,13),(-7,-10),(11,10),(18,-5)][j-12]
                self.line(X,Y,X+dx,Y+dy,G,.32)
                self.text(X+dx,Y+dy+(-1.6 if dy<0 else 4),ref,10.2,G,'Mono','C')
        self.band(279,40,128,'孔中心坐标','mm')
        self.tbl(279,51,[39,31,31,27],['图号','X','Y','Ø'],[[q,fmt(float(u)),fmt(float(v)),fmt(float(d))]for q,u,v,d in holes],8.65,9.8,em=(0,))
        self.para(279,207,'P0、V 分别为主束与视觉线穿过处。D1、D2 为两只入座传感器。先过插头再装开口护圈。',128,10.2)
        self.para(279,229,'十二颗 M8×25 由下向上紧固。名义伸入 13。若台架厚度改变，按实际厚度另选长度。',128,10.2)
        self.text(22,249,'支脚中心间距 X 方向 740，Y 沿两侧依次为 120、120、120、120、60。',10,T)
        self.sign(270)
    def grid(self,group,title,sub,fields,widths,rows,per=26,em=(0,),fontsize=10.2):
        num=math.ceil(len(rows)/per)
        for j in range(num):
            head=title if num==1 else title+'    '+str(j+1)+' / '+str(num)
            self.begin(group,head,sub)
            batch=rows[j*per:(j+1)*per]
            H=min(11.,219/(len(batch)+1))
            scale=(394.-15.)/sum(widths)
            self.tbl(13,39,[v*scale for v in widths]+[15],[*fields,'验'],[list(r)+['']for r in batch],H,fontsize,em=em,box=True)
            self.sign()
    def register(self):
        self.grid('板端     /     H','板端线束与插座','芯径按 AWG，OD 与长度用 mm。机内线端安装时插针号优先。CAN 的柜外长度见活动段下料表。',
            '线束 用途 板端 接头 芯 AWG OD 出口 去向 备料 要求'.split(),[19,47,30,37,12,17,18,44,26,26,102],
            [[*r[:9],*r[-2:]] for r in read(CAB/'Cables.csv')],per=23)
        self.grid('板内侧     /     CN','控制盒逐芯接线','控制盒内芯线从板脚接到另一块板、端子排或直出。端子外侧另按 TX 线号接入。',
           '线号 起点 网络 颜色 AWG 到达 外侧功能 毛坯_mm 备注'.split(),[24,44,38,18,20,44,55,28,99],
           [[r[0],r[2],*r[3:6],r[8],r[9],r[11],r[-1]]for r in read(CAB/'Conductors.csv')],per=22,em=(0,1,5))
        self.grid('柜外     /     TX','现场连接与端接','每行一条连接记录。CN 起点与前表 C01、C02 指同一根线。EQ 组为保护连接接口，按实物与当地要求验收。',
           '线号 组 端点_A 端点_B 回路 规格 功能及限制'.split(),[25,15,52,52,45,57,133],read(OUT/'Wires.csv'),per=27,em=(0,2,3),fontsize=10.)
        self.grid('随臂     /     CUT','线缆、气管与成品线备料','每根按最右备料值备料。成品按整根订购。现场剪裁须另核实柜端实际走向，分支长度包含在相应整根线中。',
           '编号 起点 终点 根或芯 规格 净长 固定端 修整 备料 类型 要求'.split(),[34,38,34,19,50,23,20,18,24,19,128],read(D/'Cut.csv'),18,(0,8),9.5)
        self.grid('气动     /     PN','压缩空气与吸附管接续','口号按气路定义。V1 至 V3 的电磁阀电气针号见接线表。管径和备料以 mm 计。排气须保证畅通。',
           '管号 起口 终口 外径 用途 备料'.split(),[39,53,55,25,170,37],read(OUT/'Air.csv'),18,(0,1,2))
        self.grid('绝缘     /     NC','不接线的端点','预留、测试或未用的触点需要单独做绝缘检查。调试结束复装端子防护，不得飞线跨接。',
           ['端点','处理方式'],[85,294],read(OUT/'Spare.csv'),32,(0,),9.8)
        self.grid('静态检查     /     IO','触点组合检查记录','触发为 1。T0 为空盘。仅作理想通路检查。PNP、继电器与压力开关需用匹配的测试设备验证。',
           ['回路','端点 A','端点 B','条件','理论通路','实测与备注'],[47,43,51,112,36,90],
           [[*r[:-1],'通'if r[-1]=='1'else'断','']for r in read(OUT/'ContactTest.csv')],17,(0,4))
    def run(self):
        self.cover();self.rail();self.dc();self.can();self.valves();self.sense();self.pneumatic();self.paths();self.bench();self.register()
        self.save();audit(self.path)
if __name__=='__main__':Book().run()
