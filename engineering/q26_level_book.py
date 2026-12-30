"""Service supplement with dimensioned views, height equation, hard-copy
records and measured-vs-simulated signal boundaries. A3 landscape."""
import json
from functools import lru_cache
from .paper import Sheet,BK,R,G,B,V,T,WT,LG,L,GR,audit
from .assist_sheets import View,tick,witness,arrow,dim,go,url
from .projection import model
from .qc_request import sha
from .q26_stockcheck import data,PATH
from a350.level26 import BASE as OUT,tag
C=PATH/'Control'
PDF=OUT/'A350-Q26-Level.pdf'
SEA='E5F2F1'
ICE='E6EFF5'
ROSE='FAE8E8'
SIL='C6CED2'
STEEL='BAC3CD'
PALE='D6E5ED'
SEC=['调高桥','非金属片','空座调高','带靶复测','静态记录','换具时序','实测留档','异常处理']
SENSOR='https://www.ia.omron.com/products/family/3203/specification.html'
CAT='https://www.ia.omron.com/data_pdf/cat/e2b_d116-e1_1_6_csm1012652.pdf?id=3203#page=20'


def page(q,n,title,desc):
    q.begin('Q26    /    '+SEC[n-1],title,desc,
        '单位 mm    /    试制参考    /    装拆量具前隔离能源，独立支承    /    不用于带压或带载操作','Z.1')
    assert q.num==n
    for j,label in enumerate(SEC,1):
        x=13+49.25*(j-1)
        q.rect(x,268,48.1,8,BK if n==j else LG)
        q.text(x+24,273.65,f'{j:02d}   '+label,9.6,WT if n==j else B,'Bold','C',46)
        go(q,x,268,48,8,j)


@lru_cache(None)
def catalog(k):
    return model(OUT/(k+'.step'))['views']


def note(q,x,y,w,h,title,msg,c=B,bg=ICE):
    q.notice(x,y,w,h,title,msg,co=c,bg=bg,size=10.05)


def name(q,x,y,s,c=BK,w=100):
    q.text(x,y,s,11,c,'Bold',maxw=w)


def desk(q):
    page(q,1,'Q26Z    两座共用的检测头调高桥','选配工位件，做一件。从两支 D02 的座肩量到 D04 端面，工具、腕部和工件均移开。零件外形与孔位由 STEP 投影。')
    m=View(q,'Q26Z','T',147,122,2.,True,catalog).ext(True,True,12,10)
    assert max(abs(m.dims-[114.,68.]))<.001
    for u in (-46.,46.):
        x,y=m.xy((u,0.))
        q.line(x,67,x,144,B,.16,(4,1,1,1))
        for v in (0.,24.):
            p,t=m.xy((u,v));tick(q,p,t,7.,B)
        witness(q,x,y,x,166)
    q.line(42,122,253,122,B,.15,(4,1,1,1))
    q.line(42,74,253,74,B,.15,(4,1,1,1))
    dim(q,55,163,239,163,'92 ±0.03')
    dim(q,83,74,83,122,'24 ±0.03')
    dim(q,239,177,261,177,'11')
    name(q,93,101,'L / R    测头侧    /    Ø5 穿孔 ×2',B,122)
    name(q,70,137,'B    左圆孔    Ø5.50',V,76)
    name(q,171,137,'C    右长孔    7.50 × 5.50',V,86)
    q.text(147,185,'俯视    2∶1      +Y 朝测孔一侧     原点位于 B、C 中间',9.65,T,'Cn','C',154)
    View(q,'Q26Z','F',147,219.,2.,True,catalog).ext(None,True,12.,fy='10.00 ±0.02')
    q.line(30,229,261,229,V,.68)
    q.text(30,238,'基准 A    /    贴两支 D02 的底面。上、下端面研平，标记仅做在侧面。',10.4,V,'Bold')
    q.text(30,250,'加工采用 Q26Z.step 及本页。DXF 以 mm 给出五条闭合轮廓，禁止按图面放大倍数加工。',9.9,T)
    q.tbl(277,39,[19,21,19,71],['特征','X','Y','成品通孔'],[
        ('L','−46','24','Ø5.00  +0.10 / 0'),
        ('R','+46','24','Ø5.00  +0.10 / 0'),
        ('B','−46','0','Ø5.50  +0.05 / 0'),
        ('C','+46','0','总长 7.50，宽同 B，平行 X')],h=11.,size=10.2,em=(0,))
    note(q,277,101,130,47,'01   坯件与基准',
        '7075-T6，外形 114 × 68，四角 R3。成品约 215 g。未注长度 ±0.10。B 作定位，槽中心受 92 控制，两测孔相对各自导向孔的 X 差 ≤0.03。',V,SEA)
    note(q,277,153,130,49,'02   准确度来自局部校准',
        '两面平面度各 0.01，上面对 A 平行度 0.01，Ra 1.6。去毛刺，孔口倒钝 ≤0.15。实测各孔旁厚度 H，分别留档。量具的精度须覆盖装配误差预算。')
    note(q,277,207,130,52,'03   区分图面标记',
        '左座 T1 取 L，右座 T2 取 R。两测孔靠近 +Y 边。先核两肩等高、柱距、无突出物。量桥不夹紧，禁止留在设备上。',R,ROSE)


def leaf(q):
    page(q,2,'Q26R7 与 Q26R9    单层 PET 复核片','两件共用同一切割轮廓，厚度不同。用于观察是否有明显偏差。传感器容易被硬质刃口损伤，装拆前都要独立托住工具。')
    v=View(q,'Q26R7','T',62.,147.,2.,True,catalog).ext(True,True,11.,10.)
    assert max(abs(v.dims-[20.,88.]))<.001
    x,h=v.xy((0.,80.));tick(q,x,h,6.)
    witness(q,62,h,100,h);witness(q,82,59,100,59);dim(q,97,59,97,h,'8')
    witness(q,55,235,55,247);witness(q,69,235,69,247);dim(q,55,245,69,245,'7')
    witness(q,69,147,104,147);witness(q,69,235,104,235);dim(q,99,147,99,235,'44')
    q.line(73,144,109,108,B,.18);arrow(q,73,144,-1,1,B)
    q.text(109,105,'45°',10.,B,'Bold','R')
    q.text(61,259,'轮廓    2∶1',10.,T,'Bold','C')
    q.tbl(119,39,[39,32,33,51,133],['编号','张数','片厚','仅柄部标色','口部的使用方式'],[
        ('Q26R7','1','0.70 ±0.02','青','仅从 +Y 一侧沿 −Y 轻送，遇阻退回。'),
        ('Q26R9','1','0.90 ±0.02','橙','只做比较。禁止强塞、推顶工具或用作斜楔。')],h=11.5,size=10.2,em=(0,))
    note(q,119,80,138,55,'共用轮廓    PET 片材各切一张',
        '总长 88，柄宽 20，上角 R3。挂孔 Ø5，中心距柄顶 8，居中。舌宽 7，等宽段到尖端 44，两端角 R1。柄和舌关于长轴对称。刀切外形 ±0.10，舌面不得切线、刻字或上胶。',B,ICE)
    note(q,119,140,138,55,'厚度和表面',
        '片厚按实测选料。测量段多点取最大与最小，清除翘曲和毛刺。选一整片，避免叠片、涂层、导电填充或带胶标签。柄部写编号、方向与实测厚度。磨损、卷曲或划伤时换片。',V,SEA)
    note(q,119,200,138,58,'插入深度与判读',
        '量片尖端跨过检测头中心约 5 即止。0.70 松过且 0.90 未进入，符合初调方向。厚片同样松过，或薄片被阻挡，都应回到页 03、04 复核。片材弯曲、头面翘斜和局部障碍会影响手感。',R,ROSE)
    q.rect(267,80,140,178,LG)
    name(q,273,91,'实尺对照    /    A3 以实际大小打印',V,126)
    for k,x,c in [('Q26R7',306.,V),('Q26R9',368.,G)]:
        v=View(q,k,'T',x,151.,1.,False,catalog)
        q.rect(x-8.,121.,16.,9.,c)
        q.text(x,127.,k[4:],10.6,WT,'Bold','C')
        q.text(x,204,k,10.8,c,'Bold','C')
    dim(q,287,226,387,226,'100.00   校尺')
    q.text(337,241,'只作外形核对。片厚必须另测。',10.,T,'Cn','C',128)


def block(q,x,y,w,h,c,txt='',ink=BK):
    q.rect(x,y,w,h,c,BK,.27)
    if txt:q.text(x+w*.5,y+h*.5+1.36,txt,10.4,ink,'Bold','C',w-2)


def bridge_section(q):
    page(q,3,'先量空座    从支承肩面量到检测头','在台面单独放置工具座。+Y 朝向检测头，去掉工具。下图沿柱与检测头轴线剖示，省略主盘、紧固细节与线束。')
    # Scale 5.5. D02 centre at y=0, D04 centre at y=24.
    s=5.5;x0=66.;y0=122.
    def x(a):return x0+s*a
    def z(a):return y0-s*a
    def b(a,j,d,t,c,label=''):block(q,x(a),z(j+t),d*s,t*s,c,label)
    # Local broken plate on both edges.
    b(-9.5,0,6.75,10.,PALE)
    b(2.75,0,18.75,10.,PALE,'Q26Z')
    b(26.5,0,7.5,10.,PALE)
    b(-9.5,-22.,19.5,22.,STEEL,'D02')
    q.lines([(x(-2.5),y0),(x(-2.5),z(3.5)),(x(-1.15),z(6.5)),(x(1.15),z(6.5)),(x(2.5),z(3.5)),(x(2.5),y0)],BK,.2,True,STEEL)
    b(15.,-15.7,4.75,8.,SIL)
    b(28.25,-15.7,4.75,8.,SIL)
    b(20.,-23.5,8.,22.2,'EDF1EE')
    name(q,179.,204.,'D04',BK,16)
    for x1 in (17.5,28.):
        b(x1,-7.7,2.5,4.,'E7CC9F')
        b(x1,-21.0,2.5,4.,'E7CC9F')
    for x1 in (16.,28.):
        b(x1,-17.,4.,1.30,'DBB0AC')
    b(22.5,-1.3,3.,15.8,'A4D6D0')
    q.line(x(-9.5),y0,x(34.5),y0,V,.2,(3,1.5))
    q.line(x(24),z(14.5),x(24),z(-23.5),B,.18,(3,1,1,1))
    for u in (0.,24.):witness(q,x(u),z(10.),x(u),z(14.1))
    dim(q,x(0.),z(13.4),x(24.),z(13.4),'24')
    dim(q,x(6.5),z(10.),x(6.5),y0,'H')
    witness(q,x(26.5),z(10.),261.,z(10.))
    witness(q,x(28.),z(-1.3),261.,z(-1.3))
    dim(q,260.,z(10.),260.,z(-1.3),'D')
    q.text(71.,147.,'肩面',10.,V,'Bold','C')
    q.text(71.,154.,'Z 121.70',9.,V,'Bold','C')
    q.line(148.,185.,154.,185.,BK,.18)
    arrow(q,154.,185.,1.,0.,BK)
    q.text(139.,186.,'D03',10.,BK,'Bold','C')
    q.text(139.,226.,'随附齿垫',9.8,R,'Bold','C')
    q.line(149.,223.,162.,z(-16.35),R,.26)
    arrow(q,162.,z(-16.35),13.,-10.,R)
    q.text(13,259,'示意    测杆外径 ≤3。齿垫按 Ø16 × 1.30 上限试排在支架下方，实物按原厂要求另核。',10.1,T)
    note(q,273,38,134,48,'1   确认不干涉',
         '量具清洁，导柱无毛刺，空座有独立支承。先确认检测头低于两肩。两孔顺着导柱垂直放下，不用螺钉拉紧。确认量桥在两个肩面同时落稳。',V,SEA)
    note(q,273,91,134,49,'2   取深度 D 与标定厚度 H',
         '取左或右测孔。用已校准的非接触测头，或与树脂端面相容的低测力量具。孔径 5，测尖对正。避免侧载。每次重落桥，读三次，勿转动有尾线的开关。')
    note(q,273,145,134,52,'3   根据钢片突出量 P 调整',
         '空座低差 B = D − H，实际静距 g = B − P。图样 H 为 10，P 为 0.40。D 为 11.30 时 g 为 0.90。以 g 为 0.80 初调时，若 P 仍为 0.40，则 D 约 11.20。',V,SEA)
    note(q,273,202,134,57,'4   拿走量桥后复测',
         '实物螺母并紧方法和扭矩依到货资料。先取下量桥再调整。锁固后重测 D。两座都拆去量具，核方向、尾线无扭转和传感器壳体无损，再独立承托装靶工具。',R,ROSE)

def gap(q):
    page(q,4,'装靶复核    钢片、两颗螺钉与检测头','只限无能源、工具独立支承、确认两肩贴合的静止散件。图示为钢片处局部剖面及向下看的插片方向。')
    # Sensor mouth section. 9 mm / scale. Z 121.30 is 89 mm on page.
    x=129.;y=85.;s=9.
    def b(a,t,w,h,c,txt=''):block(q,x+a*s,y-t*s,w*s,h*s,c,txt)
    b(-10.2,4.,20.4,3.,PALE,'Q26B   /   Q26C')
    b(-10.2,1.,20.4,1.,'E1C186','Q26E')
    for a in (-7,7):
        b(a-1.9,0.,3.8,2.,STEEL,'M2')
        b(a-1.,3.6,2.,3.6,STEEL)
        q.line(x+a*s,y-34.,x+a*s,y+3.,BK,.13,(2,1))
    b(-4.,-.90,8.,5.9,'DBE2E4')
    b(-6.5,-3.30,2.5,3.,'ECD2A5')
    b(4.,-3.30,2.5,3.,'ECD2A5')
    b(-3.5,-.10,7.,.70,'54AAA4')
    q.text(x,122,'D04',12.,BK,'Bold','C')
    q.text(x,129,'M8 × 1',10.,BK,'Bold','C')
    dim(q,66,43,192,43,'14')
    for a in (66,192):witness(q,a,43,a,51)
    witness(q,165.,93.1,173.,93.1)
    witness(q,211.,93.1,234.,93.1)
    witness(q,220.8,85.,234.,85.)
    dim(q,233,85,233,93.1,'g')
    q.text(x,155,'钢片下表面到检测端面    图样 g = 0.90    插片后禁止移动工具',10.1,T,'Cn','C')
    # Footprint: X left/right, +Y up. Show 8 mm patch with hole clearance.
    x0=76.;y0=215.;s=4.8
    q.rect(x0-10.2*s,y0-6*s,20.4*s,12*s,'F3DBAB',G,.25,2*s)
    for a in (-7,7):
        q.circle(x0+a*s,y0,1.9*s,SIL,BK,.3)
        tick(q,x0+a*s,y0,4.)
    q.rect(x0-4*s,y0-4*s,8*s,8*s,WT,B,.25)
    q.circle(x0,y0,4*s,ICE,B,.3)
    q.rect(x0-3.5*s,y0-45.,7*s,45.+5*s,'80C3BF',V,.25,2)
    q.line(x0,y0-53,x0,y0+3*s,V,.6)
    arrow(q,x0,y0+3*s,0.,1.,V,4.)
    q.text(x0+23.,171.,'+Y',10.2,V,'Bold')
    q.text(x0,255,'从 +Y 向 −Y 轻送',10.6,BK,'Bold','C')
    q.para(137,181,'D04 轴线在左座 X = −313，右座 X = 313，两处 Y = −46。青色为量片。钢片长边平行 X。停靠时从 +Y 一侧接近。',109,10.05,6.,T,end=207.)
    q.para(137,221,'设计尺寸下薄片沿中心面通过。若遇到螺帽、探头或打弯，立即退回。禁止绕过障碍换角度强塞。',109,10.05,6.,R,end=257.)
    note(q,257,38,150,60,'A   钢靶和两肩的实际关系',
        '工具独立托稳后，以接触 D02 的两处平面为共同基准，在 D04 的目标中心测钢片向下的突出 P。包含贴合、涂层、毛刺和翘曲。重复装夹三次。两肩未同时落稳或导柱偏顶时，先排查装配。')
    note(q,257,103,150,52,'B   从最大、最小值计算静距',
        '下界取 D 最小 − H − P 最大 − U。上界取 D 最大 − H − P 最小 + U。U 是额外绝对误差上界。两侧都应位于 0.65 至 1.15。初调争取 0.75 至 0.85，给接合抬升留空间。',V,SEA)
    note(q,257,160,150,54,'C   留出接合抬升量',
        'D04 在接合和验身份时应持续有效。静距上限加中心抬升和倾角项后要在 1.60 以内。以预接合 0.50、倾角 0.20° 为例，未计其它误差时，静距上限只剩约 0.908。实物须复核钢靶偏心与结构弹性。',R,ROSE)
    note(q,257,219,150,40,'D   样本依据    /    点击查看',
        '欧姆龙 E2B 规格表，M8 屏蔽式倍距型。以低碳钢 8 × 8 × 1 参照，实际动作距离与释放点要在成套支架上测。',B,ICE)
    url(q,257,219,150,40,SENSOR)


def log(q):
    page(q,5,'静态记录    两件一组，表内只填实测值','一副支架对应一把工具。左侧 T1，右侧 T2。新装、靶更换或锁母调整后另开一张，保留旧读数。')
    q.tbl(13,40,[110,92,99,93],['日期与配对批号    LOT','计量编号与依据    REF','操作与复核','页次与原始记录号'],[['']*4],h=11.2,size=10.)
    docs=[('H','两处测孔局部标定厚度'),('D1','第一次检测头深度'),('P1','第一次钢片突出量'),
          ('D2','第二次检测头深度'),('P2','第二次钢片突出量'),('D3','第三次检测头深度'),
          ('P3','第三次钢片突出量'),('U','合并误差绝对上界，取正值'),
          ('A','钢靶中心到最近横向边或遮挡'),('B','钢靶中心到最近纵向边或遮挡'),
          ('DX','检测头对靶最大 X 偏差'),('DY','检测头对靶最大 Y 偏差'),('YAW','参考方区相对钢靶最大转角 °'),
          ('HW','检测头实测最大半径'),('HR','轴线到最近凸头边缘的最小距离'),
          ('HT','上锁母和凸头的最小竖向间隙')]
    q.tbl(13,70,[23,91,44,44,37],['编号','数据项','T1','T2','依据页'],
       [(k,t,'','','')for k,t in docs],h=10.7,em=(0,),size=10.1)
    note(q,259,70,148,54,'读数取界',
        'H 在 L、R 附近标定，D 和 P 各三次。U 覆盖标定、测头、受力、温差及其余误差。A 至 HT 已包含实际偏移与测量误差。A、B 取最小的净半宽、净半长。DX、DY、转角取非负上界。',B,ICE)
    note(q,259,129,148,47,'复核覆盖与净距',
        '以钢片中心为原点，核对 8 × 8 参考方区含偏差后仍无缺口或螺帽。另核 HR > HW，HT > 0.15。它们只检相关的局部间隙。感应及回差不能由几何算出。',V,SEA)
    note(q,259,181,148,39,'CSV    /    Level/Record.csv',
        '只填第 5、6 列，表格软件按文本导入。level-q26 可将两个间隙区间写入新的 fit-q26 表。核对配对号后继续实测。')
    q.text(259,231,'空白表版次    '+tag(),10.,T,'Mono')
    q.text(259,243,'量片实厚、手感、复查意见',10.,BK,'Bold')
    q.line(259,251,407,251,L,.22)
    q.line(259,260,407,260,L,.22)


def pulse(q,x,y,step,name):
    rows=[r for r in data(C/'ModelEdges.csv')if int(r['stage'])==step]
    assert rows[0]['tick_in_step']=='0'
    t0=int(rows[0]['tick_10ms'])
    lanes=[('解锁命令','do',1),('解锁确认','fio',2),('锁紧压力','fio',1),
           ('锁球 LS8','fio',128),('K8 常开','k8_NO',1),('KX 常闭','kx_NC',1),
           ('BT 正电','bt_high',1),('T1 编码','fio',4),('闭爪','fio',16),
           ('T1 停靠','di',1)]
    q.rect(x,y,191,157,LG)
    q.text(x+4,y+8.6,name,11.,BK,'Bold')
    q.text(x+186,y+8.6,'虚拟时间    ms',9.9,R,'Bold','R')
    start=x+40
    w=8.7
    for j in range(0,17,2):
        p=start+j*w
        q.line(p,y+18,p,y+150,GR,.15)
        q.text(p,y+16,str(j*10),9.,T,'Mono','C')
    for j,(s,key,bit) in enumerate(lanes):
        color=R if key=='bt_high'else V if key=='di'else B
        h=y+28.+13*j
        q.text(x+4,h,s,9.8,color,'Bold',maxw=33.)
        xy=[];pre=None
        for row in rows:
            t=int(row['tick_10ms'])-t0
            z=h+1.5-7.*bool(int(row[key])&bit)
            if pre!=z:
                if pre is not None:xy.append((start+w*t,pre))
                xy.append((start+w*t,z))
            pre=z
        xy.append((start+w*16,pre))
        q.lines(xy,color,.55)
        q.line(start,h+3.2,start+16*w,h+3.2,GR,.14)
    return rows


def timing(q):
    page(q,6,'接合和归还    先看信号顺序','图取自同一套控制 C 代码和虚拟工位。高电平画在上侧。继电器延时、检测距离及气压变化都是模型假设，时长不可用作现场设定。')
    pulse(q,13,38,5,'01   T1 落座接合')
    pulse(q,216,38,31,'02   T1 归还解锁')
    note(q,13,201,125,58,'左图    检测靶仍需在位',
       '两只 D04 持续有效。锁紧压力与 LS8 分别到位，K8 接通后才应有工具编码。若同时读到开爪与闭爪、两个工具码，或锁球未确认先看到编码，须停止查线。',B,ICE)
    note(q,143,201,128,58,'右图    解锁前先有支承',
       '模型中 KX 打开，工具回路失电，再进入完全解锁。K8 与 KX 的主触点及 BT 电压均无独立输入。曲线反映假设，不证明触头没有粘连、抖动或残压。',R,ROSE)
    note(q,276,201,131,58,'与接线表对照',
       'MT.1、.3、.5 共用受控供电。需分别核实每个正电、返回线及其它可能反灌的针脚。实测接点是否断电必须引用原厂限值及同步测量。两路真空开关串接，只能读到合成结果。',V,SEA)

def scope(q):
    page(q,7,'原厂认可后留档    与工具在位同步记录','这一页只记录独立试验的实测结果。试验顺序、接触判据、负载、外部支承和隔离由负责方按认可图确定。不能从本页推断允许启动。')
    q.tbl(13,38,[85,118,111,80],['日期、工位、配对号','原厂文件、版次、页码','校准、方法、采样与时基误差','人员与记录号'],[['']*4],h=11.3)
    lines=[('靶距','静置上限、接合到验码期间实测最大值与误差','mm'),
           ('在位','接合至验码是否全程成立，释放与回程边沿各几次','次数'),
           ('锁紧','压力合格、LS8 成立的时间范围和先后','ms'),
           ('接合','原厂确认的最后触点稳定闭合，计入接点抖动','ms'),
           ('送电','最早出现电压或电流超过原厂断电限值','ms'),
           ('编码','仅对应工具码，记录首个和最终稳定时刻','ms'),
           ('归还','两肩真实落稳及两只 D04 持续有效的证据','ms'),
           ('断电','所有针脚均低于原厂限值的最晚时刻，含反灌','ms'),
           ('退出','原厂确认的第一个触点开始分离，含抖动','ms'),
           ('解锁','LS7 和 PS2 同时成立，解锁后编码是否残留','ms'),
           ('工件','T1 夹持与抗滑。T2 两杯分别测压降与保压','记录'),
           ('异常','失电、失压、传感器异常时，下落及防护实证','记录')]
    q.tbl(13,67,[29,144,25,62,62,72],['项','同一时间基准，时刻取上下界','单位','T1','T2','原始波形或记录页'],
       [(k,t,u,'','','')for k,t,u in lines],h=10.45,size=10.15,em=(0,))
    note(q,13,209,129,50,'接合次序',
       '取最早送电下界，减最后稳定闭合上界。再扣时基不同步及其它未入界误差。结果须为正且达到认可文件所需余量。任一证据缺失则待核。',V,SEA)
    note(q,147,209,128,50,'归还次序',
       '取第一个触点分离下界，减所有电路断电上界。扣除未计入的误差，再与原厂要求比较。用 KX 线圈、LS7 或串口报文代替触点测量会漏掉残压。')
    note(q,280,209,127,50,'版本与边界',
       '保留各针峰值、阈值出处、余量及异常波形。安全回路和机械保持另做验证。工具编码无法证明工具锁紧，靶距合格也不能确认承载。',R,ROSE)


def faults(q):
    tests=json.loads((C/'Tests.json').read_bytes())
    assert tests['trips']==51 and tests['hardware']is False
    page(q,8,'信号异常怎么排查','来自 51 组虚拟异常的典型结果。先隔离、独立支撑并防止意外再启动。故障锁存不代表真实关节能保持位置。')
    rows=data(C/'Injected.csv')
    lookup={r['name']:r for r in rows}
    cases=[
       ('T1.both_pressures','解锁确认时仍读到锁紧压力','核对压力开关、解锁串联输入、阀组和排气'),
       ('T1.id_before_LS8','接合时编码早于 LS8','核对 K8、KX、BT 和共地回流，记录真实电压'),
       ('T2.two_ids','两种工具码同时成立','隔离编码插头，按 MT 针号复测通断'),
       ('T1.lift_above_setting','接合抬升使靶距失效','测静距与接合峰值。保留 D04 停靠条件'),
       ('T2.detector_returned_on_lift','起升时已离座又重新在位','核检周围金属、感应回差、线束与机械晃动'),
       ('T1.sensor_stuck_on','起升后一直在位','检查短接、检测头方向及可能靠近的金属件'),
       ('T2.lost_before_unlock','归还时有一座信号丢失','先固定两件工具，再核实两肩、检测靶及线序'),
       ('T1.lost_closure','钩指试提前闭爪信号消失','查左右捕获、传感器位置和线缆应变'),
       ('T2.one_cup_not_reached','未收到两杯合成负压信号','逐杯查位置、接触面、泄漏与堵塞假真空'),
       ('T2.leak','试提时真空信号丢失','独立承托，检查两个吸具分支和保压记录'),
       ('T1.permit_open','外部许可丢失','保留故障状态，由负责方检查独立保护回路')]
    q.tbl(13,39,[20,52,39,111,172],['步骤','动作','故障','注入情况','静止后的排查方向'],
       [(lookup[k]['step'],lookup[k]['action'],lookup[k]['fault'],msg,fix)for k,msg,fix in cases],h=11.75,size=10.4,em=(2,))
    note(q,13,187,128,71,'01    文件坐标',
       '零件、试装与调高记录在 Level 目录。只加工 Q26Z、Q26R7 和 Q26R9，装配 STEP 中的量杆和齿垫只作空间校验。Z 与 R 系列仅用于这套调高方案，单独备料一次，不并入整机。',V,SEA)
    note(q,146,187,128,71,'02    离线回放',
       'Control/ModelEdges.csv 为模型边沿，Injected.csv 为异常和控制器响应。Tests.json 记录主机与合成图像测试。真实波形和试验记录应另存。模型用 10 ms 采样，不能替代实物测量。')
    note(q,279,187,128,71,'03    数据来源    /    点击查看',
       '欧姆龙 E2B 样本第 20 页，M8 倍距屏蔽型周围金属条件。复核到货部件、垫片、支架和邻近金属。钢靶尺寸、涂层、邻近螺钉与材料会影响开关响应，以实测为准。',R,ROSE)
    url(q,279,187,128,71,CAT)


def main():
    q=Sheet(PDF,'A350   /   停靠检测与复核','Q26')
    for page_fn in (desk,leaf,bridge_section,gap,log,timing,scope,faults):page_fn(q)
    q.save()
    audit(PDF)
    import fitz
    with fitz.open(PDF)as doc:
        links=[a for page in doc for a in page.get_links()]
        assert len(links)==66 and len(doc.get_toc())==8
        for p in doc:
            assert len({a['page']for a in p.get_links()if 'page'in a})==8
        text=' '.join(p.get_text()for p in doc)
        assert all(key in text for key in ('Q26Z','Q26R7','Q26R9','1.60','51','10.00','HT','K8','KX'))
    all_files=[PDF,*OUT.glob('*.step'),*OUT.glob('*.dxf'),OUT/'Tests.json',OUT/'Fit.json',OUT/'Record.csv',
               C/'ModelEdges.csv',C/'Tests.json',C/'Injected.csv']
    report=dict(book=PDF.name,pages=8,links=66,sha256={p.relative_to(PATH).as_posix():sha(p)for p in all_files})
    (OUT/'Book.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':main()
