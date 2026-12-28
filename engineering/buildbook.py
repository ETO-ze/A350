"""Printable assembly traveler. Dimensions read from actual assembly instances.
Use 'python -m engineering.buildbook --proof' first with low-resolution views.
"""
import sys,json,csv,math,collections
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from .paper import *
from .illustrate import BUILD,OUT,Plan
PROOF='--proof'in sys.argv
DEST=(BUILD if PROOF else OUT)/'A350-Assembly.pdf'
PLATES=BUILD/'proofs'if PROOF else OUT/'Plates'
CAD=ROOT/'mechanical'/'Drawings'
PAGES=json.loads((OUT/'Views.json').read_text(encoding='utf8'))
P={'arm':Plan('arm'),'patch':Plan('panel')}
TEXT=[
('支架先就位','W30 是台架孔位示例。图中下层板的 12 处台下紧固件单列。先确认台架与背面净空，再按 W30.dxf 放样。'),
('先露出所有安装孔','B04 和 RU85 均在上盖以内。B02、B03 和 B04 分开配作，定位时按已记录的关节零角与端口方位。'),
('T1 左侧','D01 的 07、08 不用。图中四颗向下的台面螺钉在下一张 D3 才安装。D04 同样留到 D3 调整。'),
('T2 右侧','D01 的 09、10 不用。左右座一起按 W01 装好。安装取放工具前，将两路 D04 分别引至 D1、D2 过线孔。'),
('分体罩必须先装','若先把 B01 固定到台面，W22 和地脚钉会挡住 K01、K02 侧移。检修时先独立承接，再按工序反向离台。'),
('两种夹持长度','B06 下表面有两级。09、10 孔的夹持长度为 9.6，11、12 孔为 7.6。先把 A11 与 B06 连成一体。'),
('先设独立支承','在工作台上用专用支承固定 J2 与 J3 所在部件。先定位，后交叉紧固。不要让未锁紧的关节承受悬臂重量。'),
('先内后外','A34 的紧固孔将被支承遮住。压装及受力面按轴承原厂图核实。A33 的支承面不能跨接内外圈。'),
('留好拆修余量','A31 的 08 至 11 孔给滚转座。M4 指第 4 轴电机插头。不要把线尾夹进 A32 横向螺孔或背梁接缝。'),
('定侧先就位','A54 与 K24 合拢后夹住管束保护层。此时先固定 A54，暂不压盖。用软支具托起 J6，避免伤及插头。'),
('等待供方认可图','M01 及其定位销按 ATI 配作。A61 的四个 M4 盲孔先核全牙深与底厚。未确认 SQ、模块及出线包络前停止该支路。'),
('线束先穿后合','沿 P0 起量。A54／K24 处约 1958，A62／K26 处约 2483。把 P5 做成自然弯，先压夹，图中 M8 留至 L2。'),
('支路依次引出','P2 段分出 M2V、M2D。P3 段分出 M3、M4、M5 和 M6。以端点为准调整分支，固定前记录每处实测曲率。'),
('导槽内不可锁死','P1 在尺上约为 424 至 985。高端固定在 A13 与 K19，低端在 K17 与 K18。保持转弯可滚动，检查槽口衬带。'),
('按标记判断空槽','W02 为台面基准。W03 贴在槽底的凹口。先核打印比例与标记方向，再做空槽、遮挡及错料试验。'),
('先确认位置','图中 V07、V08 用于看清两个出线位置。先完成 V1 至 V3，安装相机和灯后再按下一张的 V8 理线。'),
('分开相机与环光','先用 V04、V05 分别独立预装。两组线从上张图中的夹具引出，避免线头受力。实际焦距、工作距离与视场须实测。'),
('保留呼吸和检修通道','AT1 从 5 口向 +X 绕。裸露参考长度 114.4，管外径 4。切管时另加两端插入深度。留出磁性开关的调节空间。'),
('两路独立检查','AT3 与 AT4 的裸露参考长度各 96.39，外径 4。以接头插深补足管长。两只吸盘分别检漏，再做双路真空反馈试验。'),
('两种载具配置','P11 留用时左侧用 P16 平衡。分级试重时整组卸下，换两叠 P14 和压板 P15。详见 Options。P03 标记 12 避开吸盘。'),
('背面观察','这里只放 8 根短柱和 4 根长柱。孔 05、07、14、16 留给下一步 R01 的四颗长钉。先将 12 根扎带穿入板底。'),
('回看下层','E01 的 4 根外侧长柱通过 R01 和 R04 一起固定。台面支承不压导轨螺母，检查露出的螺尾、脚垫与过线路径。'),
('先接低处和内侧插头','S2 在左，FIO 在右。图中护套只示意安装位置。每根出箱线先贴双端号，逐芯测通后再扣护套和扎带。'),
('逐仓直落','先查电源极性、终端与短接件，拍清两板插头和线号。合盖时不得侧推压线。确认独立承接和保护后才可移交调试。')]
assert len(TEXT)==len(PAGES)
def fasteners(v):
    p=P[v['kit']];d=collections.defaultdict(list)
    for a in p.audit:
        if a[0][3:]not in v['steps']:continue
        row=p.b[a[1]]
        # Separate unlike receivers, even when both use the same screws.
        spec='M'+row['m']+'×'+row['length']
        d[(a[0][3:],a[2],p.tf[a[3]]['part'],spec,*map(float,a[5:10]))].append(a[1])
    return [(k,s)for k,s in d.items()]
def anchor(m,j,opaque):
    # choose a visible patch close to the outer silhouette of its group
    a=(m==j).astype(np.uint8)
    y,x=np.where(a);assert len(y),(j,'no visible pixels')
    gap=cv2.distanceTransform(a,cv2.DIST_L2,5)[y,x]
    side=-1 if x.mean()<m.shape[1]/2 else 1
    u=np.argmax(gap/gap.max()+side*.51*x/m.shape[1]+opaque[y,x]*2.)
    if not PROOF and not opaque[y[u],x[u]]:raise ValueError(('anchor',j))
    return (x[u]+.5)/m.shape[1],(y[u]+.5)/m.shape[0],side,len(y)
def place(s,v):
    x,y,w,h=s.img(PLATES/(v['no']+'.png'),34,38,188,150.4)
    m=np.load(BUILD/('mask'+v['no']+'.npz'))['mask']
    alpha=cv2.imdecode(np.fromfile(PLATES/(v['no']+'.png'),np.uint8),cv2.IMREAD_UNCHANGED)[:,:,3]
    iy,ix=np.indices(m.shape)
    opaque=alpha[np.rint((iy+.5)*alpha.shape[0]/m.shape[0]).astype(int),np.rint((ix+.5)*alpha.shape[1]/m.shape[1]).astype(int)]>244
    arrows=[];boxes=[];logs=[]
    for side in (-1,1):
        keys=[]
        for j,g in enumerate(v['groups'],1):
            if g['tag']:
                X,Y,k,n=anchor(m,j,opaque)
                if k==side:keys.append((x+X*w,y+Y*h,g['tag'],j,n))
        if not keys:continue
        keys.sort(key=lambda a:a[1])
        ys=np.array([a[1]for a in keys]);N=len(keys)
        # Spread close labels while keeping the average ordinate.
        zz=ys-np.arange(N)*14.
        for step in range(64):
            for i in range(1,N):
                if zz[i]<zz[i-1]:zz[i-1:i+1]=zz[i-1:i+1].mean()
        yy=np.clip(zz,47,180.-(N-1)*14.)+np.arange(N)*14.
        ex=33 if side<0 else 223;xx=13 if side<0 else 225
        cost=np.array([[math.hypot(ex-a,Y-b)for Y in yy]for a,b,_,_,_ in keys])
        for i,k in zip(*linear_sum_assignment(cost)):
            a,b,tag,j,count=keys[i];Y=yy[k]
            arrows.append([(xx+(18 if side<0 else 0),Y),(ex,Y),(a,b)])
            boxes.append((xx,Y,tag))
            logs.append([v['no'],j,tag,round(a,3),round(b,3),count])
    for path in arrows:s.lines(path,WT,1.25)
    for path in arrows:s.lines(path,R,.32)
    for path in arrows:s.circle(*path[-1],1.01,R,WT,.41)
    for a,b,t in boxes:
        s.rect(a,b-4.16,18,8.32,BK,r=1)
        s.text(a+9,b+1.48,t,11,WT,'Mono','C',16)
    return logs

def rowspec(s):
    k,ids=s;op,a,b,spec,hexaf,grip,eng,depth,proj=k
    return [op,a,b,spec,len(ids),fmt(hexaf),fmt(grip),fmt(eng),fmt(depth),fmt(proj)if proj else '—','']
IMAGES=['Cell','','Dock','Dock','Guide','Guide','','','Arm','','','Dress','Dress','Guide','Pickup','Vision','','','','','Inside','','Loom','Console']
def plate(s,v):
    j=int(v['no']);tool=fasteners(v);p=P[v['kit']]
    steps=[p.nodes[a]for a in v['steps']]
    count=sum(len(ids)for _,ids in tool)
    assert count==sum(len(n.bolts)for n in steps)
    seq='   /   '.join(n.code for n in steps)
    s.begin('装配图    /    '+v['no']+'   ·   24',v['no']+'    '+v['title'],seq,
            '左图只作零件辨认。按右栏的工序和前置子装配操作。机组号 _____________      日期 _____________')
    s.line(247,36,247,275,GR,.3)
    tags=place(s,v)
    s.band(13,193,230,'紧固件    ·    '+str(count)+' 颗','夹持、旋入和限深均为名义值')
    h=min(11.2,55./len(tool))
    bottom=s.tbl(13,203,[19,26,25,25,17,18,19,19,19,19,24],
        ['工序','入口件','接收件','螺钉','件数','对边','夹持','旋入','限深','露端','复核'],
        [rowspec(t)for t in tool],h,10.1,em=[3],align=list(range(11)),box=True,head_h=8.2,pad=1.2)
    if bottom<255:
        ids=list(dict.fromkeys(p.tf[n]['part']for w in steps for n in w.new))
        pages={r[0]:r[2]for r in read(CAD/'Index.csv')}
        r=sorted((k for k in ids if k in pages),key=lambda k:int(pages[k]))
        for first in range(0,len(r),7):
            refs='    /    '.join(k+' · '+pages[k] for k in r[first:first+7])
            s.text(13,bottom+7+first,'加工图页码      '+refs,9.7,T,'Bold',maxw=229)
    s.text(13,275,'编号、孔位与拆卸挡件见 '+p.name+'-tools.csv。卷末按上表行次记录实际螺钉和紧固条件。',9.6,T,maxw=228)
    x=253;w=154
    s.band(x,37,w,'按序装配','右上角为前置工序')
    n=len(steps);step_h=min(49,194/n)
    pt=11.3 if n<5 else 10.1
    leading=5.9 if n<5 else 5.
    y=49
    for a in steps:
        s.rect(x,y,23,7.5,R,r=.7)
        s.text(x+11.5,y+5.36,a.code,11,WT,'Mono','C',20.5)
        s.text(x+26.3,y+5.55,a.title,12.1,BK,'Bold',maxw=70)
        s.text(407,y+5.24,' + '.join(a.prev)or'独立预装',9.8,T,'Bold','R',56)
        z=s.para(x,y+13.6,a.note,w,pt,leading,BK)
        mark=z-2.98
        z=s.para(x+6.7,z+.45,'核对    '+a.check,w-7,pt-.45,leading,V,'Cn',end=y+step_h-1.)
        s.rect(x+.32,mark,3.74,3.74,WT,V,.32)
        y+=step_h
    image=IMAGES[j-1]
    if image and y<210:
        s.img(image+'.png',x,y-3,w,240.-y)
        s.text(407,241,'合装位置参考',8.6,T,'Cn','R')
    elif y<233:
        s.line(x,234,407,234,GR,.22)
        s.text(x,241,'本组实测记录     ___________________________________________',9.6,T,maxw=w)
    s.notice(x,246,w,29,*TEXT[j-1],co=G if j not in(5,11,20)else R,size=10.3)
    return tags
def cover(s):
    s.begin('车间图册    /    目录','A350    ·    六轴分拣工作站装配','P1   /   首件试制      从台架、六轴到工具端，再到相机和接线托板。按图号进入对应工序。','本册与零件加工图、接线图及实物供应商资料配套使用。未完成通电或实物承载验收。')
    s.img('Station.png',13,36,211,135)
    s.band(13,178,211,'装配前','02    /    作业准备与读图')
    s.para(13,194,'先隔离动力与气源，确认储能已释放。准备与安装位置匹配的独立承接工装。磁性、弹簧和重力载荷应保持受控。分支预装可分别进行，合并前须完成标出的前置工序。',209,11.5,6.6,BK)
    s.band(13,219,211,'装配后','27–30    /    逐组记录      31    /    交接')
    s.para(13,234,'图册收录 73 道工序、322 颗装配螺钉和 76 组紧固记录。台下承重框架、外部防护、供方整机内的紧固件和支承夹具另计。每页可单独打印，复核后归档。',210,11.4,6.6,BK)
    s.rect(13,257,211,17,PB)
    s.text(18,267.6,'机组号  __________________      装配  __________      复核  __________',11,BK,'Bold',maxw=201)
    index=[]
    for n,v in enumerate(PAGES):
        tags=v['steps']
        index.append([v['no'],v['title'],tags[0]+(' – '+tags[-1]if len(tags)>1 else''),str(n+3).zfill(2)])
    s.tbl(235,37,[17,94,41,20],['图号','装配分组','工序','页'],index,9.48,10.25,em=[0],align=[0,3])
    for j in range(len(index)):
        y=37+(j+1)*9.48
        s.c.linkRect('page',f'page{j+3}',(235*U,(s.H-y-9.48)*U,407*U,(s.H-y)*U),relative=0,thickness=0)
def prep(s):
    s.begin('开工    /    02','作业准备与读图','先完成实物接口核对与安全布置。分解图中部件的摆开位置只为看清相互关系。','参考坐标以 W01 上表面 J1 中心为原点。    编号相同的零件按实例号、方向和孔号对应。')
    s.band(13,38,186,'装配台','检查后打勾')
    a=[
    ('01   支承与断能','断开并隔离电源、气源，验明无危险能量。按断能后会下落、夹爪会合拢、吸盘会失压布置承接和防夹工装。'),
    ('02   材料与接口','按加工图索引核对图号和版本。遇到暂缓件先完成来料测量或供方确认。查 M01、快换盘、轴承与关节输出接口。'),
    ('03   组对与工具','配磨件整组编号。备平台、软爪、表架、同轴工装、深度规、螺纹规和经校准的扭矩工具。记录各工具量程与校准日期。'),
    ('04   线束先行','按 A350-Wiring.pdf 预制线，双端贴 A350-Tags.pdf 线号。先核对穿孔方向和插头通过性，再压接并逐芯测通。'),
    ('05   现场尺寸','台下从 W01 的 Z −16 至 W30 上面 Z −86。示例台板厚 12，12 颗 M8×25 从下面接 W21，名义伸入 13。变更时另算。'),
    ('06   外部设备','机柜、耗能件、气源处理和独立安全保护必须由对应专业人员实施。先确定柜位、台架、围挡和线缆进出方向。')]
    for j,(t,b)in enumerate(a):
        y=52+j*34
        s.rect(13,y,5,5,WT,R,.3)
        s.text(22,y+4.6,t,12.3,R,'Bold')
        s.para(22,y+12,b,176,10.9,6.1,BK,end=y+26)
        s.line(13,y+29.5,199,y+29.5,GR,.2)
    s.text(13,271,'准备人  ______________    日期  ______________    机组号  ______________',10,T,maxw=186)
    x=212
    s.band(x,38,195,'图纸的四种标识','A3 横向    /    mm')
    s.tbl(x,50,[34,161],['标识','在本册中的读法'],[
        ['图号 04','第 4 组图，见本册第 6 页。图号可在 Blender 中选择同名场景。'],
        ['OP-D3','把两座装到 W01。前置 W2、D1 和 D2 分别是三个已装好的子件。'],
        ['D01','零件代号。T1-stand 与 T2-stand 指对应的两个实例。'],
        ['T1-stand.05','入口件 T1-stand 上 05 孔的螺钉。接收件及其孔号见工具表。']],10.6,10.5,em=[0])
    s.band(x,115,195,'紧固件如何读数','卷末留有记录页')
    s.para(x,130,'以 B06 的 09 孔为例。M5×20 表示公称直径和头下长度。对边 4，夹持 9.6，旋入 10.4，接收件标称限深 15。孔中的有效牙长还要扣除导入口和不完整牙。',194,11.1,6.45,BK)
    s.rect(x,152,195,24,PB)
    s.text(x+6,161.5,'头下长度    =    夹持长度    +    旋入长度    +    露出长度',12.6,BK,'Bold',maxw=182)
    s.text(x+6,170.6,'露端列为通孔或螺母外的余量。无露端时用横线表示。',10.4,T)
    s.para(x,187,'先取同批螺钉、垫片、实际零件和实际接收件测量。核对末端不触底，背面有净空，啮合长度够用。依厂家扭矩、摩擦和防松条件分轮对角紧固，做见证线。',194,11.1,6.45,BK)
    s.notice(x,209,195,33,'维护时先承接，再反向拆开对应支路','完整装配状态下有 113 颗螺钉的取出路径被邻件占用。拆卸前查 Access 表的挡件，再查 Approach 表的退出方向和行程。',size=10.9)
    s.text(x,254,'原始表与配套图册',11.9,BK,'Bold')
    s.text(x,264,'assembly/*-steps.csv     /     *-tools.csv     /     *-instances.csv',10.7,T,'Mono')
    s.text(x,271,'mechanical/Drawings/A350-Parts.pdf     +     wiring/Station/A350-Wiring.pdf',10.7,T,'Mono',maxw=194)

def ranges(ids):
    a=collections.defaultdict(list)
    for item in ids:
        name,n=item.rsplit('.',1);a[name].append(int(n))
    pattern=[]
    for name,ns in a.items():
        ordered=sorted(ns);chunks=[]
        for i in ordered:
            if chunks and i==chunks[-1][1]+1:chunks[-1][1]=i
            else:chunks.append([i,i])
        t=','.join(str(l).zfill(2)+('–'+str(r).zfill(2)if r!=l else'')for l,r in chunks)
        pattern.append((name,t))
    terms=collections.defaultdict(list)
    for r,t in pattern:terms[t].append(r)
    return '   '.join('/'.join(values)+'  '+k for k,values in terms.items())

def logtable(s):
    rows=[];actual=[]
    for v in PAGES:
        p=P[v['kit']]
        for (k,ids)in fasteners(v):
            op,a,b,spec,af,grip,eng,depth,proj=k;serial=f'S{len(rows)+1:02d}'
            rows.append([serial,v['no']+' / '+op,ranges(ids),b,spec,str(len(ids)),fmt(eng),'','','','','','',''])
            for n in ids:
                d=p.b[n]
                actual.append([serial,v['no'],'OP-'+op,n,d['target'],d['receiving_hole'],a,b,spec,fmt(af),fmt(grip),fmt(eng),fmt(depth),fmt(proj)]+['']*13)
    assert len(rows)==76 and len(actual)==322 and len({a[3]for a in actual})==len(actual)
    fields=['组号','图号','工序','螺钉位号','接收实例','接收孔','入口件','接收件','规格','内六角对边','夹持','名义旋入','名义限深','名义露端','机组号','螺钉批次和等级','实际旋入_mm','实测限深_mm','实际露端_mm','润滑与防松','扭矩依据及版本','目标_Nm','实测_Nm','工具号','见证与复核','日期','异常处置']
    assert len(fields)==len(actual[0])
    if not PROOF:
        with (OUT/'Fastener-Record.csv').open('w',encoding='utf-8-sig',newline='')as f:
            csv.writer(f,lineterminator='\n').writerows([fields]+actual)
    for j in range(4):
        s.begin(f'首件记录    /    {j+1}   ·   4','紧固条件与实测记录    '+str(j+1).zfill(2),
          '同组应使用相同的紧固条件。逐钉数值另记入 Fastener-Record.csv，纸面实测填本组最小至最大值。',
          '实深填接收件实测允许深度。扭矩单位 N·m。以供方和试验文件为准。组内条件不同则拆组复印，不共用记录。')
        s.text(13,41,'机组号  ________________     图版  ________     日期  ____________     工具号及校准有效期  ______________________      记录人  _____________     复核  _____________',11,BK,'Bold',maxw=391)
        cols=[14,24,83,23,23,13,17,19,20,41,36,24,30,27]
        yy=s.tbl(13,47,cols,['组号','图 / 工序','入口实例与孔号','接收件','规格','数','旋入','实深','实入','批号、等级及防松','扭矩依据','目标','实测范围','签认'],
              rows[19*j:19*j+19],10.35,10.1,align=[0,1,3,4,5,6],em=[0],pad=1.3)
        x=13
        for c in cols[:-1]:x+=c;s.line(x,57.35,x,yy,GR,.18)
        s.text(13,264,'扭矩文件编号及版本  ___________________________________________________      润滑状态  ____________________      见证线  ____________________',10.6,T,maxw=391)
        s.text(13,274,'异常及返工记录  _____________________________________________________________________________________________________________________',10.6,T,maxw=391)
    return rows

def delivery(s):
    s.begin('移交    /    31','从机械装配到现场接线','本页记录断能状态的移交。动力与压力试验需另按现场保护设计、供方程序和接线图执行。','机组号 ____________________       记录人 _______________      复核 _______________      日期 _______________')
    s.band(13,38,394,'接口检查','待办项逐项关闭后再移交')
    a=[
       ['01','支架和台面','W30 及 12 处 W21 下端紧固。核对台架承载、实测支承面、螺钉长度与防松见证。','Cell/Bench/W30.csv'],
       ['02','关节与支承','按 J1 到 J6 记序号、零位、方向、插头和支承状态。记录 RU85、RU42 组装前后间隙。','arm-steps.csv'],
       ['03','快换','核对 M01 供方认可图、密封和插头。工具座的实体承接、靶片、接近开关与定位孔一致。','Purchase-QC11.md'],
       ['04','夹具','常闭爪与双吸盘按实物核对通道。确认防夹、防坠、独立接料和释放工装均有效。','Cell/ToolTubes.csv'],
       ['05','主束','从 P0 走到 P6，按尺位查分支、插头与夹点。对照实物弯曲半径及应力释放条件。','Cell/Breakouts.csv'],
       ['06','相机','立柱紧固，环光有独立支承。检查 10 个标记的大小、朝向、平面高度与粘贴位置。','A350-Targets.pdf'],
       ['07','控制盒','复核双面板底部净空、12 根扎带、12 个护套、21 个插头，记录合盖前的两仓照片。','A350-Wiring.pdf'],
       ['08','端子排','复核 X11 至 X41、短接件、端挡及 216 组电线号。两端脱离设备后测通断。','Station/TagData.csv'],
       ['09','气路','复核 27 组管号、阀口、五路过腕管、排气方向与排残压措施。不得用未认可的接口试压。','Station/Air.csv'],
       ['10','现场保护','逐项移交机械承接、围挡、独立保护、急停和复位方案。不得短接 PROT、KQ、PG 或 KOK。','Station/README.md']]
    s.tbl(13,50,[14,37,191,57,75,20],['项','位置','断能检查','依据','实测或待办编号','完成'],[r+['','']for r in a],13.1,10.5,box=True,em=[1],pad=2.)
    s.band(13,207,188,'补充记录','单列台架及现场件')
    s.para(13,223,'台下螺钉规格  ____________    数量  _____    实际伸入  ________ mm\n扭矩依据  _______________________    实测范围  ____________ N·m\n支具和承接位置  ___________________________________________\n照片与实测数据  ___________________________________________',188,11.1,13,BK)
    s.notice(213,207,194,32,'以下文件必须与图册一同移交','供应商认可图、现场吊装和防护设计、实际电源与气源规格、线束实测记录、相机标定、关节零位与软件版本。',size=10.9)
    s.notice(213,244,194,32,'尚未验证的状态需明确挂牌','断电可能引起关节下落、气爪合拢和真空丢失。本表仅供装配交接使用。工作半径、负载、速度和断能状态须在有保护的现场验证。',co=B,bg=PB,size=10.9)
def main():
    s=Sheet(DEST,'六轴分拣工作站    /    装配与紧固记录','AS')
    cover(s);prep(s);anchors=[]
    for v in PAGES:anchors.extend(plate(s,v))
    rows=logtable(s);delivery(s);s.save()
    if not PROOF:
        import fitz
        # Recompress the embedded streams for transport. Keep every native
        # image pixel and verify those dimensions and all text after reopening.
        path=BUILD/'book-packed.pdf'
        with fitz.open(DEST)as f:
            f.rewrite_images(dpi_threshold=5000,dpi_target=4600,quality=96)
            f.save(path,garbage=4,deflate=True,no_new_id=True)
        with fitz.open(DEST)as src,fitz.open(path)as doc:
            assert len(src)==len(doc)==len(doc.get_toc())==31
            assert len(doc[0].get_links())==24
            for i,(title,note)in enumerate(TEXT,2):
                printed="".join(doc[i].get_text().split())
                assert all("".join(s.split())in printed for s in (title,note)),(i+1,title)
            for a,b in zip(src,doc):
                assert a.get_text()==b.get_text()
                assert sorted(t[2:4]for t in a.get_images())==sorted(t[2:4]for t in b.get_images())
        path.replace(DEST)
    assert audit(DEST)==31
    if not PROOF:
        with (OUT/'Callouts.csv').open('w',newline='',encoding='utf-8-sig')as f:
            csv.writer(f,lineterminator='\n').writerows([['view','group','label','x_mm','y_mm','visible_samples']]+anchors)
    print(len(anchors),'callouts',len(rows),'fastener groups')
if __name__=='__main__':main()
