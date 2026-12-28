"""Drive / D series. Illustrated cold assembly traveller with original STEP projections."""
from collections import defaultdict
from pathlib import Path
import csv,json,math
import fitz
import numpy as np
from .paper import Sheet,ROOT,U,R,WT,BK,B,V,LG,L,T,GR,PB,WR,G,P,read,audit,fmt
from .b99_book import link
from .stand_book import dim,vdim,cross,cell
from .qc_drawing import vector,hlr_view,within,axis

D=ROOT/'assembly'/'Drive'
W=ROOT/'wiring'/'Taps'
BOOK=D/'A350-Drive.pdf'
COUNT=16
FOOT='断能试配    /    隔离电气和气源，泄压，独立支撑各轴    /    尺寸 mm    /    禁止按纸面量取尺寸'
def rows(name,base=D):return read(base/(name+'.csv'))
def data(name,base=D):return json.loads((base/(name+'.json')).read_bytes())
def group(name):return {x[0]:x for x in rows(name)}
WIRE=group('Lines')
CHANGE=group('Change')
CUT=group('Cut')
def page(q,title,sub,section):
    q.begin(section,title,sub,FOOT,'DRIVE   /   C6')
    link(q,13,11,45,26,1);link(q,319,11,407,27,q.num%COUNT+1)
def tag(q,x,y,n,w=35.,c=R):
    q.rect(x,y,w,8,c)
    q.text(x+w/2,y+5.5,f'转到第 {n:02} 页',10.1,WT,'Bold','C')
    link(q,x,y,x+w,y+8,n)
def photo(q,k,x,y,w,h):
    return q.img('Drive'+k+'.png',x,y,w,h)
def notes(q,x,y,w,msgs,dy=28.):
    for i,(title,body)in enumerate(msgs):
        cell(q,x,y+i*dy,w,i+1,title,body,dy-1.)
def f(v,n=2):return fmt(float(v),n)
def cover(q):
    page(q,'六轴接线与整站试装','从台下端子一直查到腕部。适用钢架工位、E 版相机架、S2 和 FIO，图中为 T1 提起 C6 的瞬间。','使用顺序   /   01')
    photo(q,'Hero',13,37,253,151)
    q.rect(13,189,253,13,BK)
    for x,t in [(18,'A350    /    DRIVE'),(100,'M1 — M6    ·    2 CAN'),(191,'C6   +   T2')]:
        q.text(x,197.4,t,12,WT,'Mono')
    q.band(13,209,253,'适用于断能首件和询价','从柜端到末端')
    q.para(13,225,'以整站装配 A350-Drive.step.zip 和 Drive 目录的表为准。Q1-C 的机架、控制盒和托具工序仍可复用。旧下料表有五项偏短，禁止混版切线。各分接件已经装入整站，无需二次叠加。',253,11,6.5,end=243)
    q.notice(13,247,253,26,'快换 M01 只给轴线和占位，T13 每侧 0.35 为试算值。',
        '接口图、压接截面、负载保持、现场防护和保护回路待确认。本册不提供实机上电步骤。',size=10.35)
    x=275
    q.band(x,37,132,'按工序查找','点击行可跳转')
    for i,(a,b)in enumerate([
        ('核对两路 CAN','拓扑、支线和终端'),('逐芯认线','34 行端点'),('裁剪预算','16 个下料号'),
        ('备齐零件','夹座、上盖与附件'),('Y11 底座','M1 和穿台入口'),('Y12 肩部','K19Y 与分体插头'),
        ('M3 肘部','三条尾线和 RT1'),('Y21 随动夹','K23 三件与带槽'),('Y21 放样','S21 五组姿态'),
        ('Y22 前臂','K16Y 和 RT2'),('Y22 放样','M6 三根活动线'),('收放和退让','五段逐芯复核'),
        ('整站和穿台','柜内、台面与腕端'),('实测记录','封护、压接和线长'),('交接记录','试摆与返工记录')],2):
        y=49+(i-2)*13.25
        if i%2==0:q.rect(x,y,132,13.25,LG)
        q.text(x+2,y+8.5,str(i).zfill(2),12.8,R,'Mono')
        q.text(x+16,y+8.45,a,11.4,BK,'Bold')
        q.text(404,y+8.4,b,10.2,T,'Cn','R',62)
        link(q,x,y,407,y+13.15,i)
    q.para(x,258,'左上角回本页，右上角翻页。借助线号查询 Lines.csv，备料和实测分别查 Cut.csv 与 CutRecord.csv。',132,10,5.8,end=275)
def diagram(q,y,num):
    one=num==1
    j='J14'if one else'J16';ref=f'REF{num}'
    ids=['Y11','Y12','M1','M2D','M3']if one else['Y21','Y22','M4','M6','M5']
    head=f'C0{num}'
    q.band(13,y,245,f'{head}    /    S2.{j}   到   '+ids[4],f'远端 RT{num} 在 '+ids[4])
    y+=30
    for x in (13,224):
        q.rect(x,y-9,34,38,PB,BK,.28)
    q.text(30,y-2,'S2.'+j,11.6,BK,'Mono','C')
    q.text(241,y-2,ids[4],11.6,BK,'Mono','C')
    q.text(241,y+24,'RT'+str(num),10.4,R,'Mono','C')
    q.text(30,y+24,'3   REF'+str(num),9.8,T,'Mono','C')
    for x,n in zip((99,169),ids):
        q.rect(x-10.5,y-1.5,21,23,WR)
        q.text(x,y-5,n,12,R,'Mono','C')
    for a,b,s in [(47,99,'A'),(99,169,'B'),(169,224,'C')]:
        q.text((a+b)*.5,y+1.,head+'-'+s,11,BK,'Mono','C')
    for k,(dy,mark,c)in enumerate([(6,'H',V),(15,'L',B)],1):
        q.text(43,y+dy+1.3,f'{k}    {mark}',10.6,c,'Mono','R')
        q.line(47,y+dy,224,y+dy,c,.72)
        q.line(224,y+dy,247,y+dy,c,.37)
        q.text(229,y+dy-1.25,mark,10.6,c,'Mono')
        for x in (47,224):q.circle(x,y+dy,1.02,WT,c,.38)
        for x in (99,169):
            xx=x+(-4 if k==1 else 4)
            q.circle(xx,y+dy,1.38,c)
            if k==1:
                q.line(xx,y+dy,xx,y+15-1.8,c,.65)
                q.line(xx,y+15+1.8,xx,y+46,c,.65)
                # A crossover, no connection to L.
                curve=[(xx-1.8*math.sin(t),y+15-1.8*math.cos(t))for t in np.linspace(0,math.pi,17)]
                q.lines(curve,WT,1.65);q.lines(curve,c,.65)
            else:q.line(xx,y+dy,xx,y+46,c,.65)
    for x,m,s in zip((99,169),ids[2:],('S1','S2')):
        q.rect(x-15,y+46,30,13,BK)
        q.text(x,y+54.5,m,12,WT,'Mono','C')
        q.text(x+8,y+34,head+'-'+s,10.8,T,'Mono')
        q.text(x+8,y+40,CHANGE[head+'-'+s][2]+' mm',10.2,R,'Mono')
    q.line(37,y+26.2,37,y+41,T,.34)
    q.circle(37,y+41,1.7,WT,T,.52)
    q.text(37,y+49,ref,11,T,'Mono','C')
    q.text(37,y+55,'柜内绝缘',9.2,T,'Cn','C')
    q.circle(247,y+6,.69,V);q.circle(247,y+15,.69,B)
    q.line(247,y+6,247,y+15,T,.34);q.rect(245.6,y+7.3,2.8,6.4,WT,T,.35)
    q.text(135,y+68,'实心点为压点，跨线拱桥不相接。仅表示电气关系，脚位朝向按实物图。',10.1,T,'Cn','C',237)
def topology(q):
    page(q,'先确定干线，再找支线','绿色线代表 H，蓝色线代表 L。实际配色和针号见第 03 页。图上每个 Y 位都有两个互相绝缘的三线压点。','总线   /   02')
    diagram(q,37,1);diagram(q,153,2)
    q.band(269,37,138,'四条支线','压点到尾套')
    q.tbl(269,50,[34,23,22,29,30],['备料键','分接','接至','外部长','剩余'],
        [[a,b,c,f(r[-2]),f(r[-1])]for a,b,c,*r in rows('Spurs')],h=10.5,size=10.3,em=[0,4])
    q.para(269,112,'本设计把压点到收发器的支线限制在 300 以内。剩余值须覆盖尾套内端子、电机内部走线及工艺偏差。外部长按两芯中较长的一根计。',138,10.4,5.75,end=137)
    q.notice(269,142,138,36,'第二路的末端在 M5',
        'M6 由 Y22 分接。先查 M5 和 M6 内置终端，再决定 RT2 如何装配。避免在 M6 重复装终端。',size=10.4)
    notes(q,269,186,138,[('先对 H / L，再认插头','J14、J16 都按 .1 为 H、.2 为 L 追线。第三脚在柜内独立封护，核查 VM0 参考路径。'),
        ('远端电阻按实物确认','核清板端及远端内置配置。两端各有 120 Ω 且无其他并联时，隔离断能实测 H 与 L 间应接近 60 Ω。'),
        ('保留记录和测点','记录插头朝向、实际终端和单芯通断。波形、误码和现场保护另计验证。')],29.)
def trace(q):
    page(q,'六轴动力与两条 CAN 逐芯接线表','以线号查端点，以备料键合并下料。蓝白表示这一版的芯线选色，来料和关节转接头按实际针号验线。','逐点接线   /   03')
    for i,x in enumerate((13,214)):
        n=i*3+1;j=14+2*i
        q.band(x,38,193,f'第 {n} 至 {n+2} 轴   /   J{j}',f'FM{n} 至 FM{n+2}')
        ids=[f'AX-{k:02}'for k in range(1+i*6,7+i*6)]+[f'CN-{k:02}'for k in range(1+i*11,12+i*11)]
        def row(k):
            r=WIRE[k]
            color=('红'if int(k[-2:])%2 else'黑')if k.startswith('AX')else(
                '参考'if r[3].startswith('REF')else '白'if ('H.'in r[3]or r[3].endswith('.H'))else'蓝')
            return [k,r[2],r[3],r[4],r[5],color,'']
        q.tbl(x,51,[22,41,46,28,22,19,15],['线号','起点','终点','备料键','毛坯','选色','核'],[row(k)for k in ids],h=10.42,size=10.65,font='Mono',em=[0],box=True)
    q.notice(13,248,193,25,'M2V 接电源，M2D 接通信','M2D 的 C01-S2 选 26 AWG。H、L 各自从 Y12 的对应压点引出。',size=10.15)
    q.notice(214,248,193,25,'分接位号的 .1、.2、.3 分别表示来线、去线、支线','同色三根芯在同一个压点连接。H 与 L 分开制作、检查和封护。',size=10.15,co=B,bg=PB)
def cutting(q):
    page(q,'按备料键核长，先试一套','表内数字为换算后的单根或单对毛坯，包含列出的维修预留。H 与 L 共用一对，不按两根重复领用。','下料   /   04')
    q.band(13,38,247,'电机与 CAN 的 16 个改算项','加长项见差额列')
    rr=[]
    for k in CUT:
        if k not in CHANGE:continue
        a,b=CUT[k],CHANGE[k]
        assert a[6]==b[2]
        rr.append([k,a[1],a[2],'2 根'if k.startswith('48')else'1 对',a[5],b[1],a[6],
            '+'+b[3]if b[3]!='0'else'—',f(b[-1])])
    assert len(rr)==16
    q.tbl(13,50,[27,40,26,20,25,27,28,24,30],['下料号','起点','终点','数量','维修','旧长','现用','差额','净余'],
        rr,10.5,10.3,em=[0,6,7],align=[3,4,5,6,7,8])
    q.notice(13,236,247,37,'净余在计入维修、修形、运动和封护占用后计算。',
        'C02-B 的净余仅约 0.38。先核实尾套、绞入、压接与热缩占用。修形 10 只计一次，压点试算值不能用作剥线长度。短缺时回到预算表重算，禁止拉紧线芯补差。',size=10.4)
    q.band(270,38,137,'本次加长的五对线','单对 mm')
    for i,(k,old,new,plus,*_)in enumerate([v for v in CHANGE.values()if int(v[3])]):
        y=51+i*16.
        q.text(270,y+4,k,11.6,BK,'Mono')
        x=297
        q.rect(x,y,70*int(new)/585.,5,R)
        q.rect(x,y,70*int(old)/585.,5,'B1BFC3')
        q.text(405,y+4.4,f'{old} 到 {new}',10.4,R,'Bold','R')
    q.band(270,140,137,'柜内独立参考线','另领，黑色单芯')
    q.tbl(270,152,[33,39,33,32],['下料号','从','至','现用'],[[k,r[1],r[2],r[6]]for k,r in CUT.items()if k in ('C01-R','C02-R')],10,10.5,em=[3])
    notes(q,270,190,137,[('动力线','18 AWG 红、黑成组。动态外径按每芯不大于 2.30 试排，端子和线规须实配。'),
        ('成对段','C01-S2 的外径上限为 2.10，其他对为 2.60。支线实长从压点量到收发器。'),
        ('全机下料','本页只列电机和 CAN。整站共 140 个备料号，余项在同版 Cut.csv。')],28.)
def hardware(q):
    page(q,'七种打印件和分接附件','按毫米导入 STEP 或 STL。表内尺寸为零件坐标轴的外包尺寸，已包含支架和定位柱。成形后去粉，修顺线口。','备料   /   05')
    q.band(13,37,225,'PA12    /    SLS','一台用量')
    extra=group('Extras')
    out=[]
    for site in ('Y11','Y12','Y21','Y22'):
        for k,*a in rows('Printed',W/site):
            dims=[float(a[3+i])-float(a[i])for i in range(3)]
            n=extra['MAKE-'+k][6]
            out.append([k,site if k!='K17Z'else'通用',n,*[f(x,3)for x in dims],a[7]])
    assert len(out)==7 and sum(int(x[2])for x in out)==9
    q.tbl(13,49,[36,29,20,36,36,36,32],['零件','目录','件','X','Y','Z','单件 g'],out,10.6,10.8,em=[0,2])
    q.band(13,144,225,'装机替换关系','旧夹件不重复安装')
    q.tbl(13,156,[29,40,39,117],['位置','旧件','新件','保留或新增'],[
        ['Y11','K17-2','K17Y','保留 K17-1、K18-2 和上盖衬片'],
        ['Y12','K19','K19Y','保留 A13 与两枚 M4×25'],
        ['Y21','新增','K23 A B C','两道固定带和主束软衬，复查带头高度'],
        ['Y22','K16','K16Y','保留 K15 与两枚 M3×30']],11,10.7,em=[2])
    q.notice(13,222,225,51,'蓝图、切片和实件使用同一组位号',
        '四处按套备料，每处有两根三通封护件。Y11、Y12、Y22 共用 K17Z，各一件。Y21 的 K23B 自成上盖，无需另加 K17Z。压点、封护和专用工装均按首件试验另计。采购工作簿的 C6 和 KIT 已含这些增量。',size=10.6)
    q.band(248,37,159,'按新增量备件','不含原安装件')
    q.tbl(248,49,[65,22,72],['物料','数量','说明'],[
        ['ISO 4762 M3×16','6','三个压盖各两枚'],
        ['DIN 125 A','6','3.2 / 7 × 0.55 平垫'],
        ['DIN 985 M3','6','对边 5.5，高 4'],
        ['TE 41975 候选','8','每极单独压接'],
        ['TF21 增厚段','8','按试缩件配长'],
        ['TA42 封护段','8','外径和溢胶见第 15 页'],
        ['上、下衬片','6 套','三个固定座各两极'],
        ['Y21-FIT','1 套','主束和两极封护'],
        ['T18LOS-AS 候选','2 条','外齿带，量实物与带头']],10.25,10.35,em=[1])
    q.band(248,164,159,'共用上盖 K17Z','STEP 等轴投影')
    within(q,'K17Z','I',251,179,92,88,folder=W/'Y11')
    q.para(348,191,'槽距 6.80\n槽径 5.90\n厚 4.40\n两孔中心距 33\n定位孔直径 3.50\n防反柱直径 2.80\n柱高 3.60',58,10.5,10.3,T,end=267)
def face_table(q,x,y,w,site,lab,filter_at=None):
    record=[r for r in rows('SolidFaces',W/site)if (r[1].startswith('M')and (not filter_at or r[1]==filter_at))]
    q.band(x,y,w,'尾套面的中心线位置',lab)
    batch=[[a,b,*[f(t,3)for t in r[:3]]]for a,b,*r in record]
    return q.tbl(x,y+11,[.28*w,.14*w,.19*w,.20*w,.19*w],['线名','面','X','Y','Z'],batch,9.7,10.2,em=[0])
def limits(q,x,y,w,site,lab,omit=False):
    q.band(x,y,w,'分线的几何参考值',lab)
    a=rows('Lengths',W/site)
    if omit:a=[r for r in a if not r[0].startswith('Y')]
    return q.tbl(x,y+11,[w*.32,w*.18,w*.26,w*.24],['线名','外径','弧长','弯曲 R 下界'],
        [[k,d,f(v,3),f(r,3)]for k,d,v,r,t in a],9.3,10,em=[0])
def pedestal(q):
    page(q,'Y11   /   固定下座和第一处分接','穿台段沿原槽送入。C01-A 在 X = −74 处由成对段分为两芯。先把 H、L 分开封护，再合主束。','底座   /   06')
    photo(q,'Base',13,37,201,123.5)
    q.text(13,168,'K17Y 的双槽位于主束下方。固定端不随腰部转动。',10.8,R,'Bold')
    face_table(q,13,177,201,'Y11','W01   /   +32 mm 参考装配')
    q.notice(13,234,201,39,'保留另一只下座和原上盖安装件。',
        '从底面先装防松螺母，确认就位。防反柱对准 K17Z 的孔，分两边交替贴合。确认没有夹到白蓝芯线，再放入动力线和其余主束。',size=10.1)
    limits(q,224,37,183,'Y11','固定形状，单位 mm')
    notes(q,224,159,183,[('H 和 L 分开压接','H 为 CN-01、02、04，L 为 CN-06、07、09。A 由 S2 进入，B 通往 Y12，S1 进 M1。'),
        ('单极成品限制','含外封和胶层在直径 5.30、长度 14 内。两端无锐边和硬折，软衬实配。检查防松件啮合，螺纹伸出须实量。'),
        ('从 P0 向 P1 交接','动力线 AX-01、02 不进腰部。C01-B 经 P1 在肩侧分开。余下线束按整站基准复核。详细下座图见 A350-Y11.pdf。')],34.)
    tag(q,372,265,15)
def orth(q,site,name,view,x,y,w,h,txt):
    q.band(x,y,w,txt,'零件坐标')
    p=hlr_view(name,view,W/site)
    (a,b),(c,d)=p['bounds']
    s=min((w-27)/(c-a),(h-36)/(d-b))
    u=x+w/2-(a+c)/2*s;v=y+12+(h-24)/2+(b+d)/2*s
    vector(q,p,u,v,s,hidden=True,sw=.29)
    dim(q,u+s*a,u+s*c,v-b*s,8,f(c-a,3))
    vdim(q,v-d*s,v-b*s,u+a*s,-8,f(d-b,3))
def shoulder(q):
    page(q,'Y12   /   第二轴电源与通信分开','K19Y 带一条伸到肩后方的承托臂。端面坐标采用 G1，打印图使用 K19Y 局部原点。两者相差平移 (21, −115, 166)。','肩部   /   07')
    photo(q,'Shoulder',13,37,187,121.4)
    face_table(q,13,165,187,'Y12','G1')
    q.notice(13,223,187,50,'M2D 一侧要另做混合线规样件。',
        'H、L 每极各用两根 24 AWG 和一根 26 AWG 候选线。C01-S2 单芯绝缘外径按 1.00 排布。核对连接器型号、触头、压接模具与关节实物后再定。',size=10.25)
    orth(q,'Y12','K19Y','T',210,37,100,113,'K19Y   /   XY')
    q.band(316,37,91,'等轴图')
    within(q,'K19Y','I',318,56,88,80,folder=W/'Y12')
    notes(q,210,152,197,[('先放两只防松螺母，再装到 A13','原主束夹口和衬垫保留。原两孔直径 4.50，孔距 38。M4 从 G1 的 +Z 操作，小盖 M3 从 −Y 操作，另留手柄空间。'),
        ('在承托臂端排好两极','H 中心 (−13.9, −135.65, 171.9)，L 中心 (−18.7, −135.65, 165.1)。带防反柱侧对 K17Z 识别孔。'),
        ('留出 P2 的入弯距离','C01-C 在 P2 距入口 43.146 处并回主束。至首弯计算最小余距约 5.03。尾线不要跨过活动侧夹缝，成束状态下再复核弯曲。')],39.)
def chart(q,x,y,w,h,paths,axes,bounds,step=10,mark=4):
    a,b=axes
    u,v,r,z=bounds
    k=min((w-21)/(r-u),(h-17)/(z-v))
    X=x+(w+6)/2-(u+r)/2*k;Y=y+(h-2)/2+(v+z)/2*k
    f0=lambda m:X+k*m
    f1=lambda m:Y-k*m
    q.rect(f0(u),f1(z),k*(r-u),k*(z-v),LG)
    for i in range(u,r+1,step):
        q.line(f0(i),f1(z),f0(i),f1(v),L if not i else GR,.22)
        q.text(f0(i),f1(v)+5,str(i),9.6,T,'Mono','C')
    for i in range(v,z+1,step):
        q.line(f0(u),f1(i),f0(r),f1(i),L if not i else GR,.22)
        q.text(f0(u)-2,f1(i)+1.1,str(i),9.6,T,'Mono','R')
    q.text(f0(r)+4,f1(v)+1.2,'XYZ'[a],11,B,'Mono')
    q.text(f0(u),f1(z)-2.3,'XYZ'[b],11,B,'Mono','C')
    for co,xyz in paths:
        dots=[(f0(p[a]),f1(p[b]))for p in xyz]
        assert all(u-.001<=p[a]<=r+.001 and v-.001<=p[b]<=z+.001 for p in xyz)
        q.lines(dots,WT,1.15);q.lines(dots,co,.55)
        for j in range(0,len(dots)-1,mark):q.circle(*dots[j],.92,WT,co,.34)
        q.circle(*dots[-1],1.2,co,WT,.22)
def legend(q,x,y,pairs,d):
    for i,(c,t)in enumerate(pairs):
        q.line(x+i*d,y,x+i*d+7.,y,c,.83)
        q.text(x+i*d+9,y+1.4,t,10.7,c,'Mono')
def elbow(q):
    page(q,'M3   /   肘部收尾，第一条 CAN 在此终止','上臂固定侧 G2。三条尾线从主束分出，视图按 Shape.csv 绘制。沿曲线每 20 mm 标一空心点，实心点为尾套面。','肘部   /   08')
    shape=rows('Shape',W/'M3')
    paths=[];colors=[(R,'AX-05'),(BK,'AX-06'),(V,'C01-C')]
    for co,k in colors:
        a=[list(map(float,r[3:6]))for r in shape if r[0]=='M3-'+k]
        paths.append((co,a))
    q.band(13,37,234,'G2    /    两向投影','坐标单位 mm')
    chart(q,13,52,129,136,paths,(1,2),(150,10,220,100))
    chart(q,145,52,102,136,paths,(0,2),(-40,10,0,100))
    legend(q,24,197,colors,77)
    face_table(q,13,212,234,'M3','G2   /   插头处')
    q.text(13,271,'表中坐标为外护套中心。内部针位须用接插件端面图核对。',10.4,T)
    limits(q,257,37,150,'M3','G2')
    notes(q,257,98,150,[
        ('从 P3 固定段引出','动力线在主束站位 65.696 左右引出，成对段在 69.222 左右引出。首段截面角保持区长度按 91.2，后接 24 平滑过渡。'),
        ('四芯分别标记','AX-05 去 M3.VBAT+，AX-06 去 M3.GND。C01-C 的两芯 CN-03 和 CN-08 分别去 M3.H、M3.L。'),
        ('先查内置终端','M3 是第一路最远端。核对原装终端及板端开关，再决定是否需要外配 RT1。此处没有另接的第四轴支路。')],42.)
    q.notice(257,231,150,42,'关注肘部入弯和回摆',
        'P3 活动包络对这三段的计算余量下界约 0.285。按实际成束外径、固定点和护套形状复测。不可用本图判断全行程无干涉。',size=10.25)
def pod(q):
    page(q,'Y21   /   第四轴分线夹随主束移动','在 K14 侧从 P3 中心线起点量到 324.68。局部 +X 沿主线前行，+Z 指向封护槽，参考截面相对 U 转 −60.52°。','前臂翻转   /   09')
    photo(q,'Roll',13,37,196,126.5)
    face_table(q,13,171,196,'Y21','S21')
    q.notice(13,228,196,45,'三件对合，先确认两道带都不会压住支线。',
        'K23C 从主束背面托住。K23A 合到 Z = 0，放两极后 K23B 合到 Z = 14.40。带中心在 X = ±3.12，带头朝盖外。带宽 2.5，试排厚度上限 1.14，头部空间 5.44 × 6.50 × 5.15。',size=10.2)
    q.band(220,37,187,'K23 右视图   /   沿 X 看向夹座','三件共用 S21')
    x=282;y=143;s=3.65
    for name,color,dy in [('K23A',BK,0.),('K23B',R,-12.),('K23C',B,11.)]:
        vector(q,hlr_view(name,'R',W/'Y21'),x,y+dy,s,color,hidden=True,sw=.34)
        at={'K23A':125,'K23B':67,'K23C':177}[name]
        q.text(343,at,name,14,color,'Mono')
        q.text(343,at+6.5,{'K23A':'双槽座','K23B':'上盖','K23C':'护瓦'}[name],10.8,T)
        q.line(332,at-1,340,at-1,color,.36)
    dim(q,x-s*12.3,x+s*12.3,y+12.3*s+11.,7.,'24.60')
    for off,a in [(-3.4,'H'),(3.4,'L')]:
        cross(q,x+s*off,y-14.4*s,2.,V)
        q.text(x+s*off,y-14.4*s-4.5,a,10,BK,'Mono','C')
    axis(q,226,198,'Y','Z',9,9,B)
    q.line(220,217,407,217,GR,.45)
    q.para(220,226,'主孔直径 19.96，主束直径按 19.20 预排。单边 0.38 留给软衬和形位偏差。双槽直径 5.90。封护中心 H (−2.40, −3.40, 14.40)，L (2.40, 3.40, 14.40)。来线从 −X 侧进入，去线贴近主束，支线靠近盖。',187,10.55,6.05,end=251)
    q.text(220,266,'图示沿 Z 拉开，合拢时不留图示间隔。',10.6,R,'Bold')
    tag(q,372,261,10)
def jig(q,tag):
    fourth=tag=='Y21'
    origin='S21'if fourth else'L22'
    bus='C02-S1'if fourth else'C02-S2'
    station='M4'if fourth else'M6'
    page(q,tag+'   /   '+station+' 活动尾线五姿态放样',
        '以 '+origin+' 为局部坐标，五条曲线均表示同一根 '+bus+' 在不同姿态下的形状。圈点按弧长每 20 标记，末端实心点到尾套面。',
        '放样   /   '+('10'if fourth else'12'))
    dat=rows('Jig',W/tag)
    ids=[x[0]for x in rows('Datums',W/tag)]if fourth else sorted({x[0]for x in dat},key=float)
    cset=[BK,G,B,V,R]
    def lookup(j,k):return np.array([r[4:7]for r in dat if r[0]==j and r[1]==k],float)
    paths=[(c,lookup(j,bus))for j,c in zip(ids,cset,strict=True)]
    assert len(paths)==5
    q.band(13,37,201,origin+'   /   '+bus+' 成对段','台外工装')
    legend(q,14,54,[(c,j if fourth else f(j,2))for j,c in zip(ids,cset)],40.)
    bounds=[(0,-50,60,10),(0,-70,60,20)]if fourth else[(10,-10,100,40),(10,-60,100,30)]
    for i,(idx,y,h)in enumerate([(1,60,94),(2,158,115)]):
        chart(q,13,y,201,h,paths,(0,idx),bounds[i])
    q.band(222,37,185,'活动段尾套坐标','同一根线依次试摆')
    if fourth:
        values=[[a,f(j,3),f(b),*[f(u)for u in lookup(a,bus)[-1]]]for a,j,b,*_ in rows('Datums',W/tag)]
        head=['组','J3 °','J4 °','X','Y','Z'];widths=[22,37,27,33,33,33]
    else:
        values=[[f(k,4),*[f(u)for u in lookup(k,bus)[-1]]]for k in ids]
        head=['J5 °','X','Y','Z'];widths=[50,45,45,45]
    q.tbl(222,49,widths,head,values,9.8,10.35,em=[0])
    q.band(222,117,185,'活动段定长与最紧处','单位 mm、°')
    r=rows('ShapeRange',W/tag)
    entries=[[a,f(c,3),f(d,3),' / '.join(f(t,2)for t in e)]for a,_,c,_,d,*e in r]
    stop=q.tbl(222,129,[44,42,42,57],['线号','段长','R 下界','J3 / J4'if fourth else'J5'],entries,9.,10.25,em=[0])
    if fourth:
        q.para(222,stop+9,'来线 C02-A 的分开处约在 292.50 至 296.70，去线 C02-B 并回主束处约在 354.57 至 357.08。AX-07 和 AX-08 约在 335.870 引出。夹座与两端弯曲处保留间距，不能束死滑动段。',185,10.45,5.7,end=232)
    else:
        q.para(222,stop+9,'用同一套 AX-11、AX-12 和 C02-S2 做五组姿态。活动端紧邻 A54 和主束。重点检查 J5 在 −53° 附近的成对段与斜臂，以及 −55° 附近的主束与外侧螺母。',185,10.45,5.7,end=200)
        q.para(222,201,'按 27,186 组 J5 设定估算，局部刚件检查中距 A54 的余量下界约 1.13，距 P5 的余量下界约 2.40。近尾套端另核。若有压痕、翘起或擦碰，停下修改。',185,10.45,5.65,end=230)
    q.notice(222,237,185,36,'R 下界来自模型，需同线材厂的动态允许值核对。',
        'Jig.csv 按每 5 mm 弧长给出三维位置和切向，最后一段不足 5 时以端面为准。图中投影重叠处按三维坐标分层。',size=10.3)
def wrist(q):
    page(q,'Y22   /   固定端到 M5，活动端到 M6','以 L22 为装配坐标，+X 沿前臂，+Y 朝外。定位至 G4 时绕 Z 转 90°，再平移 (−47, 164, 0)。下方投影用 K16Y 打印原点。','手腕   /   11')
    photo(q,'Wrist',13,37,189,120.)
    orth(q,'Y22','K16Y','T',13,165,98,108,'K16Y   /   XY')
    q.band(117,165,85,'等轴图')
    within(q,'K16Y','I',119,179,81,87,folder=W/'Y22')
    face_table(q,212,37,195,'Y22','L22   /   参考姿态')
    notes(q,212,124,195,[('拆外半夹，保留内半夹','K16Y 代替 K16，保留 K15 和两枚 M3×30。两通孔直径 3.50，中心距 45。两半夹主孔合拢直径 20.8，先配衬层，确保气管通畅。'),
        ('放入 H、L 并对准防反柱','H 中心 (29.6, 10.3, 25)，L 中心 (34.4, 17.1, 25)。来线在低 X 侧。去线和支线分开排，高侧到 M5，低侧到 M6。'),
        ('先固定 M5，再调 M6','AX-09、10 与 C02-C 去 M5，核实 RT2。AX-11、12 与 C02-S2 绕外侧去 M6。不要让开口夹在螺钉、支架或弯曲处。')],37.)
    q.notice(212,238,195,35,'外形、针号和动态弯曲半径分开核。',
        '尾套表含 M6 的一个参考姿态。换姿态后尾套位置会变，形状与接口复核用第 12 页和 Jig.csv。',size=10.5)
def allowance(q):
    page(q,'活动线如何退让','下方按主线编号列出活动段。累计取该路径各段行程的较大预算，退让是线芯可收放的空间，切料后不在关节外另绕线圈。','活动检查   /   13')
    q.band(13,37,201,'22 条主线的冷样目标','mm')
    paths=rows('Travel')
    assert len(paths)==22
    q.tbl(13,49,[33,63,27,27,24,27],['线名','区段','原行程','累计','原退让','试装目标'],
        [[k,a,f(b),f(c),d,e]for k,a,b,c,d,e in paths],9.13,10.4,em=[0,5],align=[2,3,4,5])
    q.text(13,270,'C01-B 实际止于 P1。计算保留了旧版 P2 的余量，备料不扣减。',10.5,T)
    photo(q,'Route',223,37,184,187.8)
    q.notice(223,232,184,41,'AX-12 和 C01-C 的退让均从 10 调到 15。',
        '以 K14、Y21 和前臂半夹为对照点，在线材上做可拆标识。支撑状态下试摆，记录最大移量及回位。发现留量被吃尽、压痕、抽动或擦碰时停止试配。',size=10.4)
def transfer(q):
    page(q,'台下、穿台和工具端对接','W01 上表面与 J1 轴线交点为原点。+X 向右，+Y 向后，+Z 向上。整站和分件放在同一坐标系里。','整站   /   14')
    photo(q,'Station',13,37,187,210.1)
    bb=np.diff(np.array(data('Readback')['BB_mm']),axis=0)[0]
    q.rect(13,247.5,187,12.5,BK)
    q.text(17,255.8,'参考姿态外包    '+' × '.join(f(x)for x in bb)+' mm',11.2,WT,'Bold')
    q.text(13,269,'外包未含作业空间、维护通道、防护设施和现场接线。',10.45,R,'Bold')
    q.band(211,37,196,'STEP   /   2,054 实体','分组定位')
    q.tbl(211,49,[67,129],['组号','内容'],[
        ['D-01、02','机构、上部保留的外部连接'],
        ['D-03 至 07','台架、柜板、配气、电柜连线和外部件'],
        ['D-08、09','穿台过渡和 P0 剩余 21 条线'],
        ['D-10、12、13','主线共 22 条，实段直接相接'],
        ['D-11、14、15','Y11 含 C01 入口、Y12、M3'],
        ['D-16、17','Y21 随动夹和 Y22 腕部分线']],h=9.6,size=10.55,em=[0])
    notes(q,211,126,196,[
        ('台下先固定，再穿台','先按 H 穿台图安装导向。Z = −126 是台下模型交接面，P0 至 P6 各段的分界是坐标参照，不在这里剪断导线。柜端与穿台路径已计入备料。'),
        ('机上控制线和气管','P5 后保留通向腕部的 EM、AH3、AH4、AH5、AHLOCK、AHUNLOCK、SL7 和 SL8。查 K26 附近的收放及接头。气管逐路识别，两端标记，保持通畅。'),
        ('两种工具与视觉','T1 钩指搬运带盖盒，T2 吸取平整试片。两处停靠座、照明与相机按 E 版定位。确认工具、工件和线束不会遮挡定位标记，六槽盒在合盖前清点、复称。'),
        ('首次对接前先核文件','查快换 RFQ、配合尺寸、接口高度、尾套方向和允许插入量。M01 实物未核对时，不能把占位体作为承载件，也不能据此加工受其约束的接合面。')],37.)
def blanks(q,y,cols,head,labels,h=12.5):
    return q.tbl(13,y,cols,head,[list(r)+['']*(len(cols)-len(r))for r in labels],h,10.6,em=[0],align=[0],box=True)
def header(q):
    for x,s,w in [(13,'样件号',61),(95,'图号 / 版本',63),(189,'线材料号与批次',88),(319,'日期',64)]:
        q.text(x,42,s,10.5,BK,'Bold')
        q.line(x+len(s)*4.4+2.,43,x+len(s)*4.4+2.+w,43,L,.26)
def witness(q):
    page(q,'试制记录   /   三通、线材与毛坯','留作首件实测。填写实际压接件、适配组合、模具和报告号，尺寸取样品不利处。允许值以实际线材和端子工艺为准。','冷样记录   /   15')
    header(q)
    q.band(13,50,394,'每极各一行','有偏差填写第 16 页')
    labels=[]
    for name,i in [('Y11',0),('Y12',0),('Y21',11),('Y22',11)]:
        a,b,c=(1,2,4)if name[-1]=='1'else(2,3,5)
        for pole,j in [('H',i),('L',i+5)]:
            k=[f'CN-{n+j:02}'for n in (a,b,c)]
            assert all(any(name+pole in name_ for name_ in WIRE[x][2:4])for x in k)
            labels.append((name+' '+pole,'   '.join(k)))
    blanks(q,61,[30,65,46,46,44,44,51,47,21],
        ['工位','线号','截面合计 mm²','压接高度','封护直径','封护长度','拉脱记录','切片记录','核'],labels,10.7)
    q.text(13,165,'每极外径上限 5.30，长度上限 14，含胶和增厚。Y12 含 26 AWG 支线，压接组合单独确认。缺工装、露铜、胶口未封或伤芯时停止装入。',10.4,R,'Bold',maxw=393)
    q.band(13,173,394,'五处改长项实测','整机其余条目填 CutRecord.csv 副本')
    blanks(q,184,[32,31,47,46,46,46,46,79,21],
        ['下料号','毛坯','实际切长','芯长 H','芯长 L','尾量','自留余量','绞合、封护、端接说明','核'],
        [(a,c)for a,b,c,d,*_ in CHANGE.values()if int(d)],10.7)
    for i,txt in enumerate(('压接件 / 工装','试制人 / 记录人')):
        q.text(13,258+i*12,txt,10.8,BK,'Bold');q.line(52,259+i*12,407,259+i*12,L,.3)
def checklist(q):
    page(q,'试装交接   /   留项与返工','仅记录本套断能样件。出现不符时写明位号、照片和复测结果。任意未确认项目留空。此表不签发通电、负载或生产许可。','交接记录   /   16')
    header(q)
    items=[
        ('01','能量隔离','断能、卸压、卸载，重力轴和末端均有独立支撑。'),
        ('02','端点和参考线','查 34 个线号和实际针号。REF1、REF2 柜内隔离，独立回路未误接。'),
        ('03','终端和支线','M3、M5 内置终端和板端配置，四根支线至收发器的实长。'),
        ('04','夹口、封护和工具通路','H、L 各在本槽。无溢胶、夹线、锐边，螺母固定且防松段啮合。'),
        ('05','Y11 和 Y12','第一只下座保留。M2V、M2D 分开，肩侧入弯有余量。'),
        ('06','M3 和 Y21','肘部固定侧三条线无牵拉。随动护瓦处两道带不压支线，主线能收放。'),
        ('07','Y22 和 M6','M5 固定端、M6 活动端分清。五组放样点均有记录，定长段无压痕。'),
        ('08','主线与气管','测最小弯曲半径、收放量和复位。无磨擦、折痕、挤扁、绞紧或内衬松动。'),
        ('09','穿台与控制盒','穿台护口、端接应力释放、柜内隔离和保护联结均有记录。'),
        ('10','快换与工件','已核型号、收件图、接口及支座高度。工具与工件分别称量并核重心。'),
        ('11','逐芯与试件记录','导通、绝缘、线材评级、接头保持和未解决项有对应证据。')]
    blanks(q,53,[20,66,167,67,53,21],['项','对象','检查内容','实测 / 证据号','复核人','核'],items,11.65)
    q.band(13,202,394,'返工和未完成项','另附实测照片、图样与复测报告')
    for i,txt in enumerate(('项目、位置与原因','改版与复测结果','交接人 / 接收人')):
        y=222+i*17
        q.text(13,y,txt,10.9,BK,'Bold');q.line(60,y+.7,407,y+.7,L,.28)
    q.text(13,271,'实测数据单独保存。后续验证按本机防护、保持、制动和负载方案另行安排。',10.9,R,'Bold')
def main():
    q=Sheet(BOOK,'六轴接线与整站试装','D')
    for fn in (cover,topology,trace,cutting,hardware,pedestal,shoulder,elbow,pod,
            lambda q:jig(q,'Y21'),wrist,lambda q:jig(q,'Y22'),allowance,transfer,witness,checklist):
        fn(q)
    q.save()
    with fitz.open(BOOK)as d:
        d.rewrite_images(quality=93)
        buf=d.tobytes(garbage=4,deflate=True,no_new_id=True)
    BOOK.write_bytes(buf)
    assert audit(BOOK)==COUNT
    with fitz.open(BOOK)as d:
        assert len(d.get_toc())==COUNT
        for i,p in enumerate(d):
            loc={int(l['page'])-1 if isinstance(l['page'],str)else l['page'] for l in p.get_links()}
            assert 0 in loc and (i+1)%COUNT in loc and loc<=set(range(COUNT))
            if not i:assert loc==set(range(COUNT))
        names=[x for x in WIRE if x.startswith(('AX-','CN-'))]
        assert len(names)==34
        text=d[2].get_text()
        for k in names:assert all(x in text for x in [k,*WIRE[k][2:6]]),(k,WIRE[k][2:6])
        for k,r in CHANGE.items():assert k in d[3].get_text()and r[2]in d[3].get_text()
        for site,n in (('Y21',9),('Y22',11)):
            for z in rows('ShapeRange',W/site):assert z[0]in d[n].get_text()and f(z[2],3)in d[n].get_text()
        for r in rows('Travel'):assert r[0]in d[12].get_text()
    print('Checked all pages, wire IDs, terminal text, blank lengths, profile IDs and navigation')
if __name__=='__main__':main()
