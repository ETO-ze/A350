"""Y11 | seven A3 sheets. Projected station coordinates, keyed subassembly, paper traveller."""
import json
import fitz
from .paper import Sheet,ROOT,U,R,WT,BK,B,V,LG,L,T,GR,PB,WR,read,audit
from .b99_book import link
from .stand_book import dim,vdim,cross,leader,cell
from .qc_drawing import vector,hlr_view,within,axis
from .tap_base import P
BOOK=P/'A350-Y11.pdf'
SUB='首件试装    /    电气、气源隔离并锁定，卸压，支稳重力部件    /    尺寸 mm    /    禁止按纸面量取尺寸'
META=json.loads((ROOT/'blender'/'A350-Y11-Checks.json').read_bytes())
WIRE={a[0]:a for a in read(ROOT/'assembly'/'Q1C'/'Lines.csv')}
def rows(k):return read(P/(k+'.csv'))
def page(q,n,title,text):
    q.begin('底座分线   /   '+str(n).zfill(2),title,text,SUB,'Q1-C   /   Y11-1')
    link(q,13,11,45,26,1)
    link(q,316,11,407,27,n%7+1)
def view(q,k,x,y,w,h,info=()):
    key='Y11'+k
    a,b,c,d=q.img(key+'.png',x,y,w,h)
    for i,label,dx,dy in info:
        u,v=META['projected_marks'][key][i]
        p=a+u*c;r=b+v*d;X=p+dx;Y=r+dy
        assert x+4<X<x+w-4 and y+4<Y<y+h-4,(key,i,X,Y)
        q.line(p,r,X,Y,WT,1.08);q.line(p,r,X,Y,R,.5)
        q.circle(p,r,1.5,WT,R,.42);q.circle(p,r,.53,R)
        q.circle(X,Y,4.15,R,WT,.32);q.text(X,Y+1.4,label,10.5,WT,'Mono','C',6.)
def intro(q):
    page(q,1,'底座第一轴分线与压盖','把进入主臂的 C01 总线和通往 M1 的支线安放在固定座上。K17Y 替换第二只下座，台面和原上盖不改孔。')
    view(q,'Separate',13,37,241,202,[('lid','1',32,-9),('washer','2',27,-4),('screw','3',-20,-4),
        ('nut','4',25,10),('key','5',-27,-9)])
    q.rect(13,241,241,12,BK)
    for x,text in [(18,'1   K17Z'),(56,'2   平垫'),(100,'3   M3×16'),(149,'4   自锁螺母'),(208,'5   定位柱')]:
        q.text(x,249,text,10.8,WT,'Bold')
    q.para(13,262,'图中为分解状态。两只黑色圆柱表示封护外形上限，内部压接和胶层以样件为准。工件配色用于识别。左上角返回本页，右上角翻到下一页。',240,10.4,5.6,end=275)
    x=263;w=144
    q.band(x,37,w,'按工序找图','点击下列任一行')
    items=[('配作零件','安装孔、双槽、偏心定位柱'),('按线号接线','两处压接及 M1 供电'),
        ('试做分接','压接、增厚、封护和衬片'),('预裁与成形','四组毛坯和八条芯线'),
        ('装入台面','先合压盖，再合主束盖'),('记录实测','首件尺寸、功能和停工项')]
    for i,(title,text)in enumerate(items,2):
        y=49+(i-2)*18
        q.rect(x,y,w,16,LG);q.text(x+4,y+10.65,f'{i:02}',15,R,'Mono')
        q.text(x+18,y+10.45,title,11.6,BK,'Bold')
        q.text(x+w-3,y+10.25,text,9.9,T,'Cn','R',85)
        link(q,x,y,x+w,y+16,i)
    q.band(x,164,w,'替换位置','W01 坐标系',B)
    q.para(x,181,'在 Q1-C 中隐藏 K17-2 下座、M1 软线束包络、P0 内 C01 实体。保持 M1 插头、K03、K18-2、两根 M4×80、P0 其余线路不动。按原点置入 Y11-Installed.step。使用 Routing 整站时跳过本操作。',w,10.5,5.8,T,end=205)
    q.notice(x,212,w,59,'只做一套冷态首件',
             '新件和紧固件按 Extras.csv 增减。压接和封护计入线束试制，需另询价。不得把 Cradle 和 Installed 两个装配重复装入。\n线材、尾套、端接样件与衬层均待实测。首件合格前保留原下座，不批量下料。',size=10.4)

def detail(q):
    page(q,2,'K17Y 支座与 K17Z 压盖','两零件共用坐标。局部原点为 K17-2 的安装中心，位于 W01 的 (−83, −117, 0)。各轴平行。按 STEP 加工，首件以合装复测。')
    q.band(13,37,123,'K17Y 顶视','+Z 看向原点')
    q.band(147,37,121,'K17Y 右视','+X 看向原点',B)
    q.band(280,37,127,'K17Y 立体','PA12 选区激光烧结',V)
    x,y,s=42.,106.,2.06
    vector(q,hlr_view('K17Y','T',P),x,y,s,hidden=True)
    dim(q,x-8*s,x+38*s,y+24*s,10,'46')
    dim(q,x,x+34*s,y-24*s,-6,'34',B)
    vdim(q,y-24*s,y+24*s,x-8*s,-8,'48')
    vdim(q,y-19*s,y+19*s,x+8*s,7,'38',B)
    for u,t in [(0.,19.),(0.,-19.),(34.,16.5),(34.,-16.5),(34.,-10.25)]:cross(q,x+s*u,y-s*t,2.3,B)
    axis(q,x,y,'X','Y',10,11,B)
    x,y=205.,170.
    vector(q,hlr_view('K17Y','R',P),x,y,s,hidden=True)
    dim(q,x-24*s,x+24*s,y,7,'48')
    vdim(q,y-56*s,y,x-24*s,-7,'56')
    vdim(q,y-40.25*s,y,x+24*s,9,'40.25',B)
    leader(q,[(x,y-43*s),(x+13,y-41*s),(x+23,y-41*s)],'D26',B)
    axis(q,x,y-4,'Y','Z',10,10,B)
    within(q,'K17Y','I',281,48,124,120,folder=P)
    q.line(13,183,407,183,GR,.42)
    q.band(13,187,172,'K17Z 右视与顶视','厚 4.40，分型面在 Z 40.25')
    z=3.35;cx=97.;cy=220.
    vector(q,hlr_view('K17Z','R',P),cx,cy+40.25*z,z,hidden=True)
    dim(q,cx-21*z,cx+21*z,cy,6.6,'42')
    vdim(q,cy-4.4*z,cy,cx-21*z,-7,'4.4',B)
    for pos,mark,c in [(-1.70,'H',R),(5.10,'L',B)]:
        q.text(cx+pos*z,cy-1.,mark,10.5,c,'Mono','C')
    q.text(16,241,'+Y',9,B,'Mono')
    x=97.;y=266.
    curves=hlr_view('K17Z','T',P)
    curves={k:[[(v,-u)for u,v in r] for r in curves[k]]for k in 'shg'}
    vector(q,curves,x,y-38*z,z,hidden=True)
    for p in (-16.50,-10.25,16.50):cross(q,x+p*z,y-4*z,3.,B)
    dim(q,x-16.5*z,x+16.5*z,y,6,'33')
    vdim(q,y-8*z,y,x+21*z,7,'8',B)
    q.text(15,260,'+X',9,B,'Mono')
    q.band(194,187,213,'配合尺寸','印件去粉、平整合面、抛顺线槽',B)
    q.tbl(194,198,[42,85,86],['部位','局部坐标或范围','要求'],[
       ['主束','X −8 至 8，Y 0，Z 56','与 K18 合孔 D26'],
       ['底脚','X 0，Y ±19','2 × D4.60 通孔，保留原孔'],
       ['紧固','X 34，Y ±16.50','两半 D3.40，底面六角对边 5.85 深 1.80'],
       ['双槽','Y −1.70 / +5.10，Z 40.25','沿 +X，D5.90，长 8，节距 6.80'],
       ['定位','X 34，Y −10.25','柱 D2.80 高 3.60，盖孔 D3.50'],
       ['边界','薄筋与槽口须无破损','位置误差与实际外径一起核算']],h=9.9,size=10,em=(0,))
    q.text(194,274,'压盖顶视图向右为 +Y，向下为 +X。D 表示直径。K17Z 导入切片软件时单独落台。',9.7,T,maxw=213)

def connect(q):
    page(q,3,'从主控到第一轴插头','本页只画穿过 Y11 的两条信号和 M1 的独立电源。端点沿用 Q1-C 的 Lines.csv。H 与 L 各用一处三线压接。')
    q.band(13,37,232,'分接关系','按端点号，不按颜色猜测')
    q.rect(13,48,232,111,LG)
    x=116.
    for y,co,ends,a,b in [(65,R,'H','01','02'),(111,B,'L','06','07')]:
        j=1 if ends=='H'else 2
        br='04'if j==1 else'09'
        q.line(51,y,192,y,co,.87)
        q.lines([(x,y),(x+13,y+18),(192,y+18)],co,.87)
        q.circle(x,y,2.14,co)
        q.text(x,y-6,'Y11'+ends,11.7,co,'Mono','C')
        for u,v,text in [(33,y,'J14.'+str(j)),(215,y,'Y12'+ends+'.1'),(215,y+18,'M1.'+ends)]:
            q.rect(u-18,v-6,36,12,WT,co,.4,1.8)
            if u>100:q.line(192,v,u-18,v,co,.87)
            q.text(u,v+1.3,text,11.4,BK,'Mono','C')
        for u,v,code in [(75,y,a),(157,y,b),(157,y+18,br)]:q.text(u,v-2,'CN-'+code,11.4,co,'Mono','C')
    q.text(19,151,'A 侧单入。右侧各两芯，上层 B 继续去 Y12，下层 S1 到 M1。H、L 互相绝缘。',10.5,T)
    q.band(13,167,232,'装好插头后按功能校线','M1 配套尾套轮廓为占位',B)
    view(q,'Wire',13,178,126,94,[('M1','1',-20,12),('mouth','2',-23,-8)])
    q.para(146,187,'1   M1 插头\nAX-01 对 VBAT+，AX-02 对 GND。CN-04 对 H，CN-09 对 L。按实际插座视图和针号逐端确认，不把尾套出口当针位图。\n\n2   K03 软线口\n软线口朝下开槽。插头和线先配好，再将引线从槽侧放入。',98,10.5,6.25,T,end=273)
    x=254;w=153
    q.band(x,37,w,'逐芯追线','下料号见第 5 页',B)
    keys=['CN-01','CN-06','CN-02','CN-07','CN-04','CN-09','AX-01','AX-02','CN-11']
    q.tbl(x,48,[26,41,42,31,13],['编号','起点','终点','下料','核'],[[k,*WIRE[k][2:5],'']for k in keys],
        h=10.3,size=10.4,font='Mono',box=True,em=(0,))
    q.notice(x,158,w,43,'单独核对 CN-11','S2.J14.3 只到柜内绝缘测试柱 REF1，另一端封护。没有第三个信号分接点。不得跨接、供电或代替电机回流导线。',size=10.4)
    q.band(x,208,w,'核对总线端点','按整机配置查终端',V)
    q.para(x,225,'本轴为支线。C01 从 S2 的 J14 出发，依次经过 Y11 和 Y12，主干末端到 M3。Y12 另分支到 M2D。核查 S2 的 J15 及 M3 端终端，M1 处不另加。\n断电复核 H、L、对电源及对机壳隔离。终端启用后再测总线，约 60 Ω 只反映两只 120 Ω 并联的预期。',w,10.6,6.1,T,end=273)

def coupon(q):
    page(q,4,'先做两只三线压接样件','白色 H 与蓝色 L 分开压接、检查、绝缘。A 为来线，B 为去肩部主干，S 是通往 M1 的短支。样件以最终胶层和凸起计外形。')
    view(q,'Seat',13,37,207,145,[('H','H',-27,15),('L','L',21,-23),('key','K',-17,20)])
    q.band(13,189,207,'两处封护中心的局部定位','俯视，+Y 向上',B)
    x=81.;y=235.;z=4.5
    q.rect(x-4*z,y-7.2*z,8*z,11.5*z,PB)
    for Y,X,k,c in [(-1.7,-2.4,'H',R),(5.10,2.4,'L',B)]:
        X=x+X*z;Y=y-Y*z
        q.rect(X-7*z,Y-2.65*z,14*z,5.30*z,WT,c,.36,1.6)
        q.line(18,Y,145,Y,c,.23,(1.4,1.0));cross(q,X,Y,2.35,c)
        q.text(X-21,Y-2,k,11.5,c,'Mono')
        q.text(18,Y-2,'A',10.3,c,'Mono');q.text(151,Y-2,'B + S',10.3,c,'Mono','R')
    dim(q,x-2.4*z,x+2.4*z,y+4.35*z,11,'4.80')
    vdim(q,y-5.1*z,y+1.7*z,x+9.4*z,6,'6.80',B)
    q.para(154,209,'各极外形上限\nD5.30 × 14\n\nH  在负 Y 侧\n中心 X 31.60\nL  在正 Y 侧\n中心 X 36.40\n\n两者中心高度 40.25',65,10.1,5.8,T,end=274)
    x=228;w=179
    q.band(x,37,w,'试制工序','材料与依据见同目录 README')
    for j,(title,text)in enumerate([
        ('同批线材先做样条','两极分别汇集三根 24 AWG。按实际铜截面核对 TE 41975 的合计范围 0.51 至 1.50 mm²。先从 A 端预穿外封套和增厚套，留出作业长度。'),
        ('由线束厂按适配模具压接','采用裸铜导体。剥线长度先以实际金属件全长加 1.14 至 2.16 试配。多线不预绞，铜丝全穿过压区，绝缘不入压区。查供应商图设定高度，确认横截面与拉脱。'),
        ('单线端先增厚','TF21 309-10160 试配底材外径 0.96 至 1.44。只包 A 侧的绝缘段，增厚后放进成品封护范围。检查与线材绝缘的耐热兼容性。'),
        ('两端和金属区均要复测','TA42 318-40400 对底材外径给出 1.60 至 3.40。核实单入端、双出端、压点最宽处和两线之间的胶填充。按试缩结果裁套，最终两端均覆盖完好绝缘。'),
        ('装衬片、量最大外形','成品含胶装入 D5.90 双槽。两半衬片按实测选配，不越槽边，不以过盈硬压护套。确认夹持无印痕、热缩无开裂、压点不受拉且不窜动。')],1):
        cell(q,x,49+(j-1)*37,w,j,title,text,h=36)
    q.notice(x,237,w,36,'K  标记定位柱','柱靠近 H 槽。若压盖不能自由落下，先核对方向、定位柱、衬片和护套外形。禁止借螺钉强拉。未满足材料窗口时换封护方案并重做样件。',size=10.4)

def prep(q):
    page(q,5,'先留毛坯，后按首件复切','按 Wrist/Cut.csv 原四组备料。长度沿线芯中心线量取，含原有预留与 10 mm 修形。双绞线的两芯跟同一组毛坯。')
    h=['下料号','组内线芯','原局部','整线或绞对','分开的芯线','护套内暂计','新局部','扣正差','含预留总需量','每根毛坯','剩余']
    data=[]
    for a in rows('Budget'):
        k,name,p,*v=a
        data.append([k,p or name,*[f'{float(u):.3f}'if i!=7 else u for i,u in enumerate(v)]])
    q.tbl(13,37,[34,34,31,38,38,38,33,30,48,37,33],h,data,h=9.45,size=10.6,font='Mono',em=(0,1,9,10),align=tuple(range(2,11)))
    q.notice(13,127,394,29,'最紧的一芯为 C01-A 的 L，剩余约 1.05。C01-B 的两处端接共用一份余量。','局部较短不抵扣另一段较长。护套端面到压点中心暂按 7，中心到铜线头另计 4.20。两数只供估长，不是剥线尺寸。实测节距、剥线、分叉和入端占用后，若长度不足，整根加长重裁。',size=10.5)
    q.band(13,162,184,'固定区的十段曲线','外径与曲率半径下界',B)
    q.tbl(13,173,[53,32,49,50],['线号','最大外径','成形弧长','R 下界'],
        [[k,od,f'{float(a):.3f}',b]for k,od,a,b,_ in rows('Lengths')],h=8.95,size=10.1,font='Mono',align=(1,2,3),em=(0,))
    x=205;w=202
    q.band(x,162,w,'机台坐标中的交接面','W01，取三位小数',V)
    groups={}
    for k,j,m,*v in rows('Shape'):groups.setdefault(k,[]).append(v[:3])
    entry=[(float(a)+float(b))/2 for a,b in zip(groups['Y11-A-H'][0],groups['Y11-A-L'][0])]
    pts=[('A  两芯中心','P0  350',entry),
         ('B  两芯汇合','去 P1',groups['C01-B'][0]),('B  入口','P1  0',groups['C01-B'][-1]),
         ('S  两芯汇合','去 M1',groups['C01-S1'][0])]
    pts.extend([(k,m,t[:3])for k,m,*t in rows('SolidFaces')if m=='M1'])
    q.tbl(x,173,[48,36,39,40,39],['交接','通往','X','Y','Z'],[[k,i,*[f'{float(a):.3f}'for a in p]]for k,i,p in pts],
          h=8.95,size=10.1,font='Mono',align=(1,2,3,4),em=(0,))
    q.para(x,253,'Shape.csv 从各段起点按实弧长每 5 取点，并保留端点。A 侧从 s 350 分芯，动力线到 s 370 才分出。核实线材能承受表列半径，尤其是 B 开口附近。活动区另查主线试配册。',w,10.3,5.7,T,end=273)

def fitting(q):
    page(q,6,'从压盖到主束，按顺序装入','先装双槽，再铺其余主线。动画中切换视图时隐藏的零件需按实际装配顺序放入。以下为断能试配步骤。')
    for i,(key,title,notes)in enumerate([
        ('Key','落盖前看定位柱','螺母从下装入，扳平面卡入对边 5.85 的六角窝。托住下方，放两极与衬片。对准偏置孔，手放压盖。'),
        ('Thread','出口一分为二','沿 +X 看分线方向。B 向上回到主干，S 向下转到 M1。两芯均不可被合缝或胶边切伤。'),
        ('Lid','两边交替紧固','每边装一片平垫和一颗 M3×16。用 2.5 内六角。名义螺尾伸出 1.60。按样件核定夹紧量和止退，检查 PA12 不受挤裂。')]):
        x=13+133*i
        view(q,key,x,37,128,85)
        q.text(x,131,str(i+1).zfill(2),13.5,R,'Mono');q.text(x+12,131,title,12.1,BK,'Bold')
        q.para(x,138,notes,127,10.2,5.75,T,end=158)
    view(q,'Placed',13,163,155,112,[('M4','A',-19,11),('key','B',-17,16),('mouth','C',6,18),('M1','D',1,-17)])
    x=175;w=232
    q.band(x,164,w,'合装后复核','M1 的实际针脚和尾套另核',B)
    q.tbl(x,175,[17,48,167],['图','物项','核对要点'],[
      ['A','K18-2','先铺好主线与衬片，再用原两颗 M4×80 合上盖。锁紧后不得压伤或窜动。'],
      ['B','K17Y / K17Z','H 靠定位柱。检查两侧护套、螺钉头上方的线及拧紧工具通路。'],
      ['C','K03','线从下方槽口放入。检查运动牵引是否传到固定分接点。'],
      ['D','M1','对清正负与 H、L 后查插头锁止、弯曲半径和松弛量。']],h=10.65,size=10.4,em=(0,1))
    q.notice(x,235,w,39,'空间核算的边界','固定区动力线 AX-01 至盖的净距下界 0.824。分开的 H、L 两芯之间最小约 0.090。主干入口 C01-B 与 SL7 约 0.369。数模未计实际束带、胶边、手指、工具摆动、线束窜动与制造公差。任何擦伤、受拉或弯折过紧均停装。',size=10.3)

def witness(q):
    page(q,7,'首件记录    /    一套一张','填写实际尺寸范围和报告号。每个线厂、线材批次或压接工具变更时重新核实。空白项不得按已确认处理。')
    for x,t in [(13,'样件号'),(96,'线材批号'),(179,'工装或模具'),(262,'量具及误差界'),(345,'日期')]:
        w=q.text(x,44,t,10.8,BK,'Bold');q.line(x+w+2,45,min(407,x+78),45,L,.25)
    q.band(13,53,189,'两极分别记录','尺寸含凸起、胶边')
    rows0=[('合计铜截面','0.51 至 1.50 mm²'),('金属件全长','按来料实测'),('剥线长度','见第 4 页'),('底材最小与最大','1.60 至 3.40'),
         ('最终外径','最大 5.30'),('封护长度','全长不大于 14'),('芯线头至中心','含偏差不大于 4.20'),('上下衬片单边厚','测最大与最小'),('槽口 / 筋宽','名义 5.90 / 0.90'),
         ('金属件轴向误差','核实槽面覆盖'),('压接与拉脱报告','按线材及模具'),('绝缘和逐芯通断','接线页第 3 页')]
    q.tbl(13,64,[46,61,41,41],['项目','依据','H  实测','L  实测'],[[a,b,'__________','__________']for a,b in rows0],h=11.25,size=10,em=(0,))
    q.notice(13,217,189,55,'测量表及配套文件','运行 python -m a350 fit-tap --blank build/y11.json 后按 README 填入实测上下界，使用 --batch 读取该表。截面、拉脱、绝缘和线束动态另附原始记录。\n试样照片号 _________________    报告号 _________________',co=B,bg=PB,size=10.3)
    x=211;w=196
    q.band(x,53,w,'整件复测','每项核对后勾选',B)
    data=[('单芯 / 线对 / 动力线外径','不超过 1.20 / 2.60 / 2.30'),
          ('定位柱入孔、反向止挡','空件试，禁止带线强压'),('端口止移和轴向位置','动段往复，分接点不承拉'),
          ('两侧螺尾伸出量','螺母防松部位完全啮合'),('四组剩余量','实测均为正，B 留出 Y12'),
          ('Y11 到 M1 收发器','含端接和板线，小于 300'),('校线与信号参考','按针号，REF1 柜内封护'),
          ('总线端点和终端','复核实际终端，支线无额外终端'),('线口、孔边、胶口、衬层','无割线、滑移和局部挤扁'),
          ('动力线和总线实际半径','不低于各线材许用值'),('隔离、卸压、支撑状态','确认后才做冷态装配')]
    q.tbl(x,64,[58,76,48,14],['项目','条件','记录','核'],[[a,b,'____________','']for a,b in data],h=11.15,size=10.05,box=True)
    for i,tx in enumerate(['不符项与返工记录','复测与照片索引','装配人 / 复核人']):
        y=212+i*17
        q.text(x,y,tx,10.6,BK,'Bold')
        q.line(x+41,y+1,407,y+1,L,.25)
    q.text(x,268,'仅记录断能样件。各项实测记录不自动构成上电、承载或生产许可。',10.4,R,'Bold')
def main():
    assert META['drawing_id']==json.loads((P/'Regression.json').read_bytes())['revision']
    q=Sheet(BOOK,'Q1-C   /   Y11 分接与底座配装','YT')
    for fn in (intro,detail,connect,coupon,prep,fitting,witness):fn(q)
    q.save()
    with fitz.open(BOOK)as d:
        d.rewrite_images(quality=93)
        buf=d.tobytes(garbage=4,deflate=True,no_new_id=True)
    BOOK.write_bytes(buf)
    assert audit(BOOK)==7
    with fitz.open(BOOK)as d:
        assert len(d.get_toc())==7
        for i,p in enumerate(d):
            links={int(x['page'])-1 if isinstance(x['page'],str)else x['page']for x in p.get_links()}
            assert 0 in links and (i+1)%7 in links and min(links)>=0 and max(links)<7
            if i==0:assert links==set(range(7))
        for k in ['CN-01','CN-02','CN-04','CN-06','CN-07','CN-09','CN-11','AX-01','AX-02']:
            assert all(t in d[2].get_text()for t in [k,*WIRE[k][2:5]])
        for k,_,_,v,_ in rows('Lengths'):assert k in d[4].get_text() and v in d[4].get_text()
        print('YT checked 7 pages, links, 9 wire numbers, 10 bends')
if __name__=='__main__':main()
