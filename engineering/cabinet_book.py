"""A3 shop traveller for the direct-current and air backplates."""
from .paper import *
from .cabinet_layout import PANEL,DEST,T as CATALOG,RAILS,BANKS,DIN,TRANS,PATCH,DUCTS,TEES,TEE_N,write
from .cabinet_air import hoses,cables,HOSE
from .cabinet_bom import kit
from .cabinet_runs import WIRES
from collections import defaultdict
from itertools import combinations
import numpy as np,json,re
def rows(n):return read(DEST/(n+'.csv'))
def panelrows(n,p):return [r[1:]for r in rows(n)if r[0]==p]
FOOT='尺寸与线长均为 mm    /    断能、卸压并独立托住载荷    /    机柜选件，按到货件配作'
def begin(q,section,title,note):q.begin(section,title,note,FOOT,'CP')
def cell(q,x,y,w,i,title,s,h=37.,size=10.4):
    q.line(x,y,x+w,y,GR,.4)
    q.text(x+1,y+8,i,14,R,'Mono')
    q.text(x+18,y+8,title,12.5,BK,'Bold',maxw=w-20)
    q.para(x+18,y+15,s,w-19,size,5.8,T,end=y+h-1)
def title(q,drive=False):
    begin(q,'01   /   柜装方案','机座下方的控制与配气','Drive 六轴整站。逐芯与下料采用同一套 Drive 数据。长度已计入每个下料号，配合 P 册核对板座和标签。' if drive else
          '接线盒、直流分配、气路与台面共用一套装配坐标。Q1-C 取本册线号、Wrist/Cut.csv 线长。')
    q.img('CabinetPair.png',13,36,256,178)
    x=277.;w=130.
    q.band(x,38,w,'工作范围','CP01  +  CP02')
    for i,(title,s)in enumerate([
        ('正面检修','CP01 正面朝操作者。左区负责关节 48 V，中间安装双盒，右区分配 24 V 和触发用 12 V。'),
        ('左侧检修','CP02 设在台下左侧。三只阀、三只正压开关与两条独立负压支路从这一侧更换。'),
        ('按实物装配','先核接口，再加工。安装板、垫块和孔位由 STEP 与孔表定义。外购件按最大实测外廓检查。'),
        ('另行集成','现场提供承重和围护、保护接地、上游供电、受控断能、失电承托与安全气源。')]):
        cell(q,x,51+i*42,w,'%02d'%(i+1),title,s,41)
    q.tbl(13,217,[55,50,46,50,52],['背板','面板孔','安装螺钉','背面装入','成套后有挡件'],[
        [p,len(panelrows('Panel-Holes',p)),len(panelrows('Panel-Screws',p)),
         sum(t[1]=='背面'for t in panelrows('Access',p)),sum(bool(t[5]or t[6])for t in panelrows('Access',p))]for p in PANEL],8.7,10.3,em=(0,))
    q.notice(13,248,394,26,'图纸状态    /    工程样机',
        '装配图用于核对位置与接线。供应商保护单元和配电边界仍需独立设计。禁止以继电器、控制程序或仿真结果代替防护。未完成实体检查、联锁验证和签字前，保持断能。',size=10.3)
def grid(q,p,x,y,z,step=100,pale=True,labels=True):
    W,H,_=PANEL[p];w=W*z;h=H*z
    q.rect(x,y,w,h,LG if pale else WT,BK,.38,r=8*z)
    for u in range(0,int(W),step):
        a=x+u*z
        if u:q.line(a,y+1,a,y+h-1,GR,.18,dash=(1.55,1.))
        if not labels:continue
        q.line(a,y-1,a,y-3.25,T,.22)
        q.text(a,y-4.6,str(u),8.4,T,'Mono','C')
    for v in range(step,int(H),step):
        b=y+v*z
        q.line(x+1,b,x+w-1,b,GR,.18,dash=(1.55,1.))
        q.line(x-1,b,x-3.15,b,T,.24)
        q.text(x-4,b+1.1,str(v),8.4,T,'Mono','R')
    if labels:q.text(x+w,y-4.6,'U '+str(int(W)),9.1,R,'Mono','R')
    q.text(x-1,y+h+5.4,'V '+str(int(H)),9.1,R,'Mono','R')
    q.circle(x,y,1.2,R)
    return w,h
def holedrawing(q,p,x,y,z):
    W,H=grid(q,p,x,y,z,100,False)
    info=panelrows('Panel-Holes',p);point=[];taken=[];leads=[]
    for i,n,s,t,d,a in info:
        u=x+float(s)*z;v=y+float(t)*z;r=round(float(a[1:])if a!='THRU'else float(d),3)*z/2
        inks=B if a=='THRU'else R
        q.circle(u,v,r,WT,inks,.32)
        q.line(u-r-1.02,v,u+r+1.02,v,inks,.15)
        q.line(u,v-r-1.02,u,v+r+1.02,inks,.15)
        point.append((u,v,i,inks))
    for u,v,i,ink in point:
        opts=[]
        for d in (7.,9.,11.,14.,18.,21.,28.):
            for theta in (-45,45,-135,135,0,180,90,-90):
                a=math.radians(theta);hx,hy=math.cos(a),math.sin(a)
                U,V=u+d*hx,v+d*hy
                if not (x+3<U<x+W-3 and y+3<V<y+H-3):continue
                if any(math.hypot(U-k,V-l)<5.3 for k,l,*t in point):continue
                if any(math.hypot(U-k,V-l)<6.6 for k,l in taken):continue
                if any(abs((k-u)*hy-(l-v)*hx)<2.9 and 0<(k-u)*hx+(l-v)*hy<d for k,l in taken):continue
                if any(abs((k-u)*hy-(l-v)*hx)<1.55 and 0<(k-u)*hx+(l-v)*hy<d for k,l,*t in point):continue
                if any(abs((U-k)*h-(V-l)*f)<3.15 and 0<(U-k)*f+(V-l)*h<dist for k,l,f,h,dist in leads):continue
                opts.append((U,V,hx,hy,d))
            if opts:break
        assert opts,(p,i)
        U,V,hx,hy,d=opts[0];taken.append((U,V));leads.append((u,v,hx,hy,d))
        q.line(u+hx,v+hy,U-hx*2.65,V-hy*2.65,ink,.22)
        q.circle(U,V,2.7,ink)
        q.text(U,V+1.,i,8.05,WT,'Mono','C')
def drilling(q,p):
    begin(q,'02   /   基准','CP01   /   直流安装板孔位','正面图。左上理论尖角为原点，U 向右，V 向下。蓝色为通孔，红色为攻牙。以孔表中的绝对坐标为准。')
    holedrawing(q,p,31,48,1./3.)
    q.tbl(13,258,[40,77,40,41,63,69,64],['编号','外形','材料','角半径','贯穿孔','攻牙','定位图层'],[
      [p,'1080 × 600 × 6','6061-T6','R8','8 × Ø8.5','M2 / M3 / M4','DXF 1∶1，Y = −V']],8.1,9.6,em=(0,))
def hole_rows(p):
    screws={a[0]:a for a in panelrows('Panel-Screws',p)}
    result=[]
    for i,n,u,v,d,a in panelrows('Panel-Holes',p):
        f=screws.get(n)
        result.append([i,n,fmt(float(u)),fmt(float(v)),('Ø'+fmt(float(d)))if a=='THRU'else a+' / '+d,
                       (f[4] if f else'框架'),('背'if n.startswith(('CA7-','PS'))else'正')if f else'—',''])
    return result
def hole_table(q,p):
    begin(q,'02   /   基准',p+'   /   孔表与螺钉方向','按编号逐行检验。通孔标公称直径。螺纹栏先列牙型，再列模型底孔。攻牙参数由加工方按刀具与材料核实。')
    data=hole_rows(p)
    m=(len(data)+1)//2
    h=6.28 if p=='CP01'else 7.6
    for j,A in enumerate([data[:m],data[m:]]):
        q.tbl(13+j*200,37,[14,39,27,29,28,29,14,14],['孔','对象','U','V','孔 / 牙','钉长','面','检'],A,
            h,9.15,em=(0,1),box=True,pad=2)
    if p=='CP02':
        q.notice(13,248,394,25,'背面装入    /    挂板之前完成',
          'PS0、PS1、PS2、PS6A 与 PS6B 的螺钉从板背穿过开关，旋入正面 CA4。先从背面固定 CA7 的 2、4 孔。挂板锁好 CP02-5 后才装 TE，正面 1、3 孔不穿板。')
    else:q.text(13,276,'正、背均以面向器件为准。外框孔供承重框架使用，框架、连接和紧固另核。4 颗 R01-V 安装螺钉对应 #68–71。',9.8,T)
def air_drilling(q):
    begin(q,'02   /   基准','CP02   /   配气侧板孔位','面向接头看。左上理论尖角为原点。此图非背面镜像，背装孔按同一坐标加工。')
    holedrawing(q,'CP02',32,47,.36)
    x=217
    q.band(x,38,190,'侧板定位','480 × 600 × 6    /    R8')
    q.tbl(x,50,[47,36,107],['特征','数量','装配依据'],[
      ['框架通孔','8','Ø8.5。固定后为背面螺钉保留拆装通道'],
      ['压力开关','10','Ø4.8。背面 M4×40 旋入 CA4'],
      ['分气块','2','M6。CA1 位于分气块和安装板之间'],
      ['三个阀体','6','M4。先检查厂家槽孔、供气与排气方向'],
      ['真空发生器','4','M4。配 CA2，螺钉净长 32'],
      ['过滤器支架','4','M4。先紧支架，再卡入滤芯'],
      ['小三通','8','M3。TL、TU 立放，TV3、TV4 横放'],
      ['大三通支座','2','Ø3.4。从背面装 CA7'],
      ['扎带底座','8','M3。按实物胶座底厚选长']],9.7,10.,em=(0,))
    q.notice(x,154,190,38,'材料和表面',
        '6061-T6，正反面去毛刺。螺孔、定位面、热接触面和保护联结面保持功能。颜色仅作识别，覆盖层厚度不计入标称夹持。',size=10.4)
    q.notice(x,198,190,37,'压条方向',
        'CA4 长边横装。孔中心距上边 2.75。用带插头的到货件实测前壳台阶及开关承压面，压条不得压插头或塑料密封边。',co=B,bg=PB,size=10.4)
    q.notice(x,241,190,32,'工件确认','检验员                         日期                         板号\n签字前核对孔数 52、正反面及 DXF 中 Y = −V。',co=V,bg=LG,size=10.)
def details(q):
    begin(q,'03   /   配作','接线板、隔套与气路垫块','无公差的尺寸为试制名义值。定位孔建议按 ±0.10 配作，轴向夹持按成套试装定。切料前先核外购件。')
    q.band(13,37,176,'R01-V   /   替代 R01','正面看，标新增孔')
    x,y,z=99.,128.,.389
    q.rect(x-144*z,y-180*z,288*z,360*z,LG,BK,.38,r=2.)
    q.line(x-70,y,x+70,y,L,.18,dash=(3,1));q.line(x,y-80,x,y+80,L,.18,dash=(3,1))
    for i,(u,v)in enumerate([(-136,-94),(-136,94),(136,-94),(136,94)]):
        a=x+u*z;b=y-v*z
        q.circle(a,b,1.05,WT,R,.43)
        q.text(a-math.copysign(11,u),b+1.4,str(i+68),11,R,'Mono','C')
    q.rect(x-47,y-22,94,44,PB,L,.3)
    q.text(x,y-8,'E01     /     S2 + FIO1',11.5,T,'Mono','C')
    q.text(x,y+2,'原有 10 孔全部保留',12.,BK,'Bold','C')
    q.text(x,y+12,'中心原点   ·   XY 向右、向上',10,T,'Cn','C')
    q.text(x,211,'288 × 360 × 4     /     4 × Ø4.5     /     X ±136    Y ±94',10.5,BK,'Bold','C')
    q.notice(13,220,176,53,'安装层次    /    CP01 正面 N = 0',
        'CP01 → CR7 隔套 11 → R01-V 厚 4 → M4×20。接线板正面 N = 15，中心 U540、V300。禁止叠装第二块 R01。隔套外径 10、内径 4.5，四处各一件。\n电缆不能穿过隔套压紧面。',size=10.5)
    q.band(198,37,209,'垫块与三通支承','按 CAD 局部 XY 中心量取')
    q.tbl(198,49,[21,23,64,101],['图号','用量','X × Y × Z','孔心与孔型'],[
        ['CA1',1,'114 × 40 × 1.5','(−50, −13) 与 (50, 13)，Ø6.6'],
        ['CA2',2,'26.2 × 51 × 13','X −7.7，Y ±10，Ø4.5'],
        ['CA4',5,'29.8 × 12 × 8','X ±10，Y +3.25，M4 贯穿'],
        ['CA5',2,'26 × 13 × 9.8','X ±6.5，Y 0，Ø3.4'],
        ['CA6',2,'26 × 13 × 14.8','X ±6.5，Y 0，Ø3.4'],
        ['CA7',1,'30 × 16 × 85','X ±8，Y 0，两端 M3 底孔深 12']],10.,10.35,em=(0,))
    q.para(198,127,'CA4 用 304。其余为 6061-T6。垫块四角 R1。CA7 两组盲孔投影重合，DXF 的 TAP_M3_BOTH_D12 层只画一组孔心。两面分别加工，禁止贯穿。',209.,10.6,5.65,end=143)
    q.band(198,149,209,'轴向装配','示意，未按比例')
    for j,(name,parts)in enumerate([
        ('压力开关',[('M4×40',23,R),('CP02',24,T),('开关 30',81,B),('CA4',28,G)]),
        ('小三通',[('CP02',24,T),('CA5 / CA6',50,B),('三通 10.4',43,V),('M3×25 / 30',39,R)]),
        ('大三通',[('M3×14',21,R),('CP02',22,T),('CA7    85',54,B),('13.5',22,V),('M3×20',37,R)])]):
        y0=165+21*j;a=243.
        q.text(198,y0+7.7,name,10.6,BK,'Bold')
        for s,w,col in parts:
            q.rect(a,y0,w-.55,11.7,col)
            q.text(a+w/2,y0+7.3,s,10,WT,'Bold','C',w-2)
            a+=w
        q.line(243.,y0+13.55,a-1.,y0+13.55,L,.2)
    q.notice(198,231,209,42,'CA7 与 TE    /    两面装钉',
        '挂板前，后钉 M3×14 穿板，名义旋入 8。锁好 CP02-5 后用前钉 M3×20 穿三通，名义旋入 6.5。按入口倒角、丝锥不完整牙和实际凸台高度确认有效牙深。底孔深度和有效牙长要分别检验。',co=B,bg=PB)
def linear(q):
    begin(q,'03   /   配作','导轨和线槽的定尺开料','从左端或上端量至孔中心。U、V 是型材的起端中线。所有底部通孔设计值 Ø4.5，使用实物底面冲孔时必须重新复核。')
    data=rows('Linear')
    q.tbl(13,38,[25,62,24,36,34,31,104,52,26],['位号','型材','方向','起点 U','起点 V','净长','孔位，从左 / 上端测量','螺钉','检'],[
        [r[0],r[1],r[2],r[3],r[4],fmt(float(r[5])),r[6],str(len(r[6].split()))+' × M4×6','']for r in data],9.,10.3,em=(0,5),box=True)
    for i,r in enumerate([s for s in rows('Purchase')if s[0]=='定尺']):
        y=199+i*16
        x=72.;q.text(13,y+7.7,r[1],11,BK,'Bold')
        q.rect(x,y,300,10.6,PB)
        for name in r[5].split():
            size=float(next(e[5]for e in data if e[0]==name))
            w=size*.15
            q.rect(x,y,w-.31,10.6,R if name.startswith('CR')else B)
            q.text(x+w/2,y+6.83,name,10,WT,'Mono','C',w-1)
            x+=w+.45
        remain=r[6].split('余 ')[-1].split(' mm')[0]
        q.text(405,y+7.7,'余 '+remain,10.,T,'Bold','R')
    q.text(13,271,'每排按原材 2 m 计算，预留端损 10、每锯 3。槽底和盖同长，编号成对。导轨锯后修边并恢复防腐。原厂连续冲孔先校样。',10.3,T)
def operations(q,p):
    dc=p=='CP01'
    begin(q,'04   /   总装',p+('   /   正面配电'if dc else'   /   侧面配气'),'顺序遵循工具进出和接头操作空间。背板平放并设软垫支承。由合格人员先隔离各类能源，完成锁定、验明与承托。')
    pic='CabinetDC.png'if dc else'CabinetAir.png'
    left=231 if dc else 206
    q.img(pic,13,37,left,135 if dc else 193)
    if dc:
        q.band(13,179,left,'配电分区','面向双控制盒')
        q.tbl(13,190,[43,88,100],['位置','器件','布线规则'],[
          ['左侧','FM0、FM1–6、VM+、VM0','各轴成对返回，不串联回线'],
          ['左下','PS48、DSR、RD','保留散热，耗能器在保护下游'],
          ['中间','R01-V、S2、FIO1','开盖前独立支撑，预留直出空间'],
          ['上排','BD、B0、X51、REF1/2','传感和 CAN 分开成束'],
          ['右侧','PS24、BP、FU1–5、DC12','12 V 仅用作独立触发'],
          ['右下','KQ / KOK 预留','外部许可接口，禁止短接']],10.45,10.1,em=(0,))
    else:q.notice(13,233,206,39,'正面朝工作台左侧','维护前留出正面拔管和侧向取出空间。中央喷射器排气端朝下，阀口上的铜色件为排气消声器，禁止用胶带、管夹或外壳遮挡。')
    acts=[
      ('固定导轨与线槽底','按孔表锁 CR1–6、C81–90 的底面。卡装件和槽盖最后装。三处 CA3L 用于固定控制芯线。'),
      ('固定耗能模块','先量 DSR 槽厚，再量 RD 的两个安装耳。检查头部压边、端部余量、散热面和引线绝缘。'),
      ('装上接线板','按 AS 册 E 组装双盒。预穿绑带，换用 R01-V。托稳后以四只 CR7 架空，逐对角锁紧。'),
      ('卡装 DIN 组件','按排位表由左至右装入。直通块最后一片装端盖。核对外露金属、散热间距和端挡。'),
      ('引出柜线','按下料号裁毛坯，套上两端线标。先穿贴近背板的线，再走顶层。保护电路独立交接验收。'),
      ('检验后盖槽','先验每端、逐芯导通与相邻绝缘，记录未接端。暂不装候选熔芯。确认无挤线再盖槽。')]if dc else[
      ('背装压力开关','五块 CA4 横装。先将后钉穿过 CP02 和开关，再锁进压条。实测插座间隙。固定 CA7。'),
      ('固定分气与阀组','装 CA1、MAN 与三只阀。锁紧线圈插头，按本体铸字逐口核对。四个备用出口堵住。'),
      ('准备真空支路','先装过滤器支架。喷射器、短管、滤芯和三通在样板上预配，按箭头区分进出口。'),
      ('安装支路','分两路装 CA2 和 CA6 及预装件，再卡紧滤芯。装 CA5、TL 与 TU。大三通 TE 和三根软管暂留。'),
      ('挂板前复核','核背钉、排气、堵头和压条。先试内侧短管，保持柜端松弛，TE 与 HA-V3 暂不进位。'),
      ('挂板后接入','锁好 CP02-5 才装 TE 和 AE1、AE3、AE4。锁好 CP02-7 再接 HA-V3。核实管端插深及拆卸余量。')]
    x=24+left
    for i,(a,b)in enumerate(acts,1):cell(q,x,38+39.5*(i-1),407-x,('D'if dc else'A')+str(i),a,b,39.,10.22)
def din(q,drive=False):
    begin(q,'04   /   总装','六根导轨的排位','正面观察，U 从左到右。排位数值为器件外廓中心，不可按数值在壳体上开孔。CS 是端挡，RF-E 是端盖。')
    data=rows('DIN');n=0
    for i in range(6):
        k='CR'+str(i+1)
        items=[r for r in data if r[1]==k];n+=len(items)
        u,w,v,_=RAILS[k]
        y=37.5+i*39.7
        q.text(13,y+5.4,k,12.,R,'Mono')
        q.text(13,y+12.4,'V '+fmt(v),9.4,T,'Mono')
        q.text(13,y+19.3,str(len(items))+' 件',9,T)
        def X(t):return 43+350*(t-u)/(w-u)
        q.rect(43,y+1.5,350,14.8,PB,L,.2)
        for t in items:
            a,part=t[0],t[2]
            x=X(float(t[5]));l=X(float(t[7])+u)-43
            color=R if part=='CF'else V if part in ('REF','END','TGE')else T if part=='STOP'else G if part=='TG'else T if part=='PLC'else B
            q.rect(x-l/2+.13,y,l-.26,17.,color)
            tag=a.split('.')[-1]if a.startswith('X51')else a
            q.text(x,y+8.35 if l<13. else y+10.1,tag,9.8 if l>13 else 8.0,WT,'Mono','C',l-.5 if l>13 else 15.,rot=90 if l<13 else 0)
        if k=='CR1':
            q.text(43,y+23.4,'X51.01–16 按 3.5 等距，首个中心 U235.15，末个 U287.65。REF1 与 REF2 独立，外侧不接。',10.25,BK)
            items=[r for r in items if not r[0].startswith('X51.')]
        if k=='CR4':
            q.text(43,y+23.4,'五只继电器同用 2966171。RW8 靠 BT，装 1.50 kΩ。RW4 靠 KY1，装 1.00 kΩ。两块不可短接，详见 CP 33。',10.25,BK)
        if drive:items=sorted(items,key=lambda r:float(r[5]))
        groups=[items[:10],items[10:]]if drive and k=='CR4'else[items]
        for j,group in enumerate(groups):
            s='   '.join(r[0]+'  '+fmt(float(r[5]))for r in group)
            q.text(43,y+(28.4+4.77*j if len(groups)>1 else 30.1),s,9.4,T,'Mono',maxw=361)
        q.line(13,y+35.1,407,y+35.1,GR,.21)
    assert n==len(data)
def panel_map(q,h,keys):
    x,y,z=23.,56.,.328
    W,H=grid(q,'CP02',x,y,z,100,labels=False)
    right=x+W
    names=[]
    for tag,code,kind,*r in panelrows('Panel-Items','CP02'):
        if kind=='fastener'or tag=='CP02':continue
        u,U,v,B1,n,N=map(float,r)
        cx=x+u*z;cy=y+v*z;w=(U-u)*z;hh=(B1-v)*z
        obj=tag.startswith(('CA','PORT','PLUG'))
        sec=tag.startswith(('PLUG','CA','PORT'))or tag.endswith('-B')
        q.rect(cx,cy,w,hh,'E4E8E9'if sec else'EDF1F4',L if sec else T,.17,r=min(w*.4,hh*.4,.64))
        if not sec and tag!='MAN-CAP':
            if tag.startswith('PS'):names.append((cx+w/2,cy+hh*.55,tag,90))
            elif tag.startswith('EJ'):names.append((cx+w/2,cy+hh*.40,tag,90))
            elif tag.startswith('V'):names.append((cx+w*.5,cy+hh/2,tag,0))
            else:names.append((cx+w/2,cy+hh/2,tag,0))
    # Projection is orthographic. Preserve height changes via the TubePath
    # table. White line breaks distinguish overlaps without implying a tee.
    palette=[R,B,V,G,P,'315673','52675D','9B452B','4C798A']
    if keys[0].startswith('AH'):palette=[G,R,B,'677B85','38474F']
    for i,k in enumerate(keys):
        pts=h[k].points
        # Cable runs continue over the top edge. The print terminates at
        # U=506. The rightward section to C81/P0 is in the full 3D model.
        pts=pts[pts[:,0]<=506.]
        coord=[(x+u*z,y+v*z)for u,v,n in pts]
        d=h[k].diam*z
        q.lines(coord,WT,d+.72);q.lines(coord,palette[i],d)
        for u,v in ([coord[0]] if k.startswith(('AH','HA-'))else [coord[0],coord[-1]]):q.circle(u,v,1.12,WT,palette[i],.56)
    for xx,yy,label,rot in names:
        q.text(xx+1.18 if rot else xx,yy if rot else yy+.98,label,8.05,BK,'Mono','C',12.,rot=rot)
    q.text(13,268,'按正面投影    /    圆点为连接端，交叠处不接通    /    离板高度 N 见 TubePath.csv',8.8,T)
    return palette
def fluid(q,blanks=None):
    h=hoses()|cables()
    parts=[
      ('供气与双作用锁盘','AA05 AA06 AA07 AA08 AP1A AP1B AP2A AP2B',
       ['MAN.IN 接供气站调压及保护后的 Ø8 管。MAN.1 正面右起，.2、.3、.4 依次向左。下排四口全堵。禁止把 MAN 与上游减压器 FR 混淆。',
        '正压开关 PS0/1/2 的 G1/4 口先装转接再装 Ø4 接头。核实 V1 壳体铸号，工作口 2 通锁紧支路，口 4 通解锁支路。阀体方向与手册一致后才放行。']),
      ('真空发生与双路检测','AE1 AE3 AE4 AV3A AV3F AV3B AV4A AV4F AV4B',
       ['气源经 V3、TE 同时送两只喷射器。负压端相互隔开。吸入气流由工具到 TV，经过 FL 的 IN → OUT 才到 EJ.2。两支负压开关在滤芯的工具一侧取压。',
        'AV3F 与 AV4F 的外露直段仅 15.9。先在台上对位，短管、滤芯与三通作为一组拆装。别靠拉伸软管补偿孔距。EJ.3 与阀排气口保持敞通。']),
      ('经 P0 到腕部','AHLOCK AHUNLOCK AH5 AH3 AH4',
       ['右侧五根在 P0 束内连续穿台。上部路径、余量与两端修整已计入毛坯。柜内这张投影在 U506 截断。过台孔处为同一护套，禁止二次切断。',
        '管端插深按实物划线后插到底，做轻拉检查。黄色锁、红色解锁、蓝色开爪、灰色 3 与 4 分别吸附。四毫米管在 P0 收束处管间名义 0.5，实装不得压扁。']),
      ('八条气动电缆','HA-V1 HA-V2 HA-V3 HA-PS0 HA-PS1 HA-PS2 HA-PS6A HA-PS6B',
       ['C81 上边出线至各插头，图在 U506 截断。压力开关用随件 A 型 3+PE 插座并核实编号，1 公共、3 常开、2 空置。电磁阀用 C 型插座。两种插头均要复核密封、插针与压线范围。',
        '线缆实配插头外径与静态弯曲半径。柜端分芯，标 SA01–16 后接入 X51。黄绿芯直达保护端。检修环留在固定区，线夹夹护套，不能把电缆重量挂在插头上。'])]
    cut={r[0]:r for r in rows('Cut')}
    if blanks is not None:
        for k in h:cut[k][8]=blanks[k][6]
    cases={r[0]:r for r in rows('TubeGeometry')}
    assert len({k for _,s,_ in parts for k in s.split()})==len(h)==30
    for j,(head,items,notes)in enumerate(parts):
        keys=items.split();air=j!=3
        begin(q,'05   /   接管与出线','CP02   /   '+head,
            '图中路径到接头口面。轴长是本段中心线净长，含完整转弯。毛坯包含修整余量。' + ('AH 长管另含臂上及穿台段。'if air else'HA 毛坯另含柜内接线段。'))
        pal=panel_map(q,h,keys)
        headers=['','编号','起点','终点','外径','轴长','端直段','R','毛坯']
        body=[]
        for k in keys:
            r=cut[k];s=cases[k];a,b=(r[1:3]if air else [k[3:],'C81'])
            body.append(['',k,a,b,fmt(float(s[1])),fmt(float(s[2]),1),fmt(float(s[4]),1),'直'if s[3]=='999'else s[3],r[8]])
        x=202.;w=205.
        q.tbl(x,39,[10,32,31,35,16,22,22,15,22],headers,body,10.2,9.4,em=(1,8),pad=1.45)
        for i,k in enumerate(keys):
            y=39+(1.5+i)*10.2
            q.line(x+2,y,x+8,y,pal[i],1.47)
        if j==2:
            q.band(x,105,w,'P0 收束截面','按 CP02 的 N 从小到大')
            for i,k in enumerate(sorted(keys,key=lambda k:h[k].cps[-1][2])):
                a=x+i*41.+20.
                q.circle(a,122,4.1,WT,pal[keys.index(k)],1.55)
                q.text(a,133,k,9.4,BK,'Mono','C')
                q.text(a,139,'N '+fmt(h[k].cps[-1][2]),9.3,T,'Mono','C')
        for i,n in enumerate(notes):
            cell(q,x,147+41*i,w,'0'+str(i+1),('接法'if i==0 else '检查'),n,40,10.25)
        desc=[
          'AA01–04 四段气源管按保护组件与现场布置另量。AA05 只承担压力检测。不可把压力检测管当作总进气管。',
          '三通 TE 支座高 85。两只滤芯轴线离板 20。CA2 厚 13，喷射器口 2 对准滤器 OUT，滤器两侧不得承受侧向拉力。',
          ('AH5 整根取 '+cut['AH5'][8]+'。五根管连续穿台，须另测接头插深、动态余量、末端阀响应、压降和真空建立时间。' if blanks is not None else
           '最长 AH5 的柜装版毛坯为 4370。五根长管轴线段各约 20–22 mL，需复测末端阀响应、压降和真空建立时间。'),
          'V1–3 按外径 5.1，R25。压力开关按外径 7，R33。检查线槽开口净宽。更换供货规格时重新核对夹紧和路径。'][j]
        q.notice(x,231,w,40,'实装提醒',desc,co=B,bg=PB,size=10.3)
def x51(q):
    begin(q,'06   /   逐芯接线','X51   /   配气板的插接边界','CR1 从左向右编号。I 是柜内侧朝下，F 是气动侧朝上。同编号上下两端内部相通，不同编号禁止桥接。')
    q.tbl(13,37,[35,29,38,46,37,46,64,42,39],['端子','中心 U','柜内线','另一端','气动线','护套','芯号 / 截面','设备脚','保护另走'],rows('X51'),9.7,10.55,em=(0,4,7))
    q.notice(13,210,190,59,'例一   /   解锁支路',
        '从 BU+.2 走 VL-06 到 X51.01I。X51.01F 经 SA01 到 V1.1。回线由 V1.2 经 SA02、X51.02、VL-08 回 BU−.2。\n同一根 HA-V1 内另有黄绿芯 EQ-08。表内两行引用同一保护芯，不要另裁第二根。')
    q.notice(211,210,196,59,'例二   /   负压确认串联',
        'X41.16 经 TX-30 到 X51.13I。PS6A 的返回端在 X51.14I，经 VL-18 接到 X51.15I。PS6B 的返回端是 X51.16I，经 TX-31 回 X41.17。\n只有两路触点都闭合才有确认信号，无法单独判断哪侧失压。',co=V,bg=PB)
def wirepages(q,drive_rows=None):
    data=rows('WireList')if drive_rows is None else drive_rows
    layout=[
       ('TX','双盒引出','X11、X12、X21、X22、X31、X41 一端一线。端子内侧依控制盒表，外侧按本页。'),
       ('LV DI','24 V 配电与入座','DC12 输入由 FU5 支路提供，输出只接独立灯控触发回路。'),
       ('VL LT','阀、工具许可与灯控','RW8 和 RW4 的并载见 CP 33。PD4.T1+、T1− 为功能名，核实针号。普通触点只作功能联锁。'),
       ('DC AX','48 V 关节支路','FM0 经保护与预充后分至六轴。每根正线和相应回线同长同路，禁止借用 PE。'),
       ('CN','双路 CAN','网内 H 与 L 按对绞合。两路各自末端匹配，REF1 和 REF2 的空侧不得接成动力回线。'),
       ('SA TC','配气电缆与工具尾线','同一 HA 的 SA01–16 是独立芯号。ET、ET2 只在工具 M8 尾套内部接续。'),
       ('EQ','保护端交接','接口编号不定义线径与接地制式。保护联结由现场专业方设计、验收。黄绿芯不得充当设备工作回线。')]
    seen=set()
    for groups,title,notes in layout:
        selected=[r for r in data if r[1] in groups.split()]
        n=math.ceil(len(selected)/28);m=math.ceil(len(selected)/n)
        for j in range(n):
            block=selected[j*m:(j+1)*m]
            begin(q,'06   /   逐芯接线',groups+'   /   '+title+(f'    {j+1} / {n}'if n>1 else''),notes)
            desc=[]
            for k,g,a,b,c,s,d,op,rem in block:
                assert k not in seen;seen.add(k)
                detail=rem.split('，')[0].split('。')[0]
                if g=='EQ':detail='依独立保护设计验收'
                if g=='SA':detail='插座核脚位，另接保护芯'
                if len(detail)>23:detail=detail[:22]+'…'
                desc.append([k,a,b,c,s,d,op,detail,''])
            h=min(10.4,211./(len(block)+1))
            y=q.tbl(13,37,[27,40,41,36,55,29,61,89,16],['线号','A','B','下料号','芯线','毛坯','路径','现场核对','验'],desc,h,9.9,em=(0,3),box=True,pad=2.)
            if groups=='EQ':
                q.para(13,y+10,'上表沿用原 15 个保护接口。新增 CP01、CP02、导轨、箱门、两只电源和控制器等按 Bonding.csv 另行确认。不能只靠装配螺钉或带涂层的接触面。',394,11.0)
            q.notice(13,253,394,21,'填写方法',
             '芯线栏同时有两种标记时先列延长芯色，再列原端标。按下料号领一次，先查针号和端子再核对两端。用 Continuity.csv 和 Bonding.csv 留档。' if drive_rows is not None else
             '新制 Q1-C 的长度改用 Wrist/Cut.csv。本页长度仅旧腕 P1 用。核对两端、导通、相邻隔离和夹持后打勾。记录见 Continuity.csv。',co=B,bg=PB,size=9.75)
    assert len(seen)==len(data)
def channels(q,drive=False):
    begin(q,'06   /   逐芯接线','CP01   /   线槽分配与电源支路','N 为离板深度，线路从正面进槽。机箱侧到达点与附加余量可在 Terminals.csv 查询。线槽内按线号查 Runs.csv。')
    q.band(13,38,198,'通道占用','按整槽内全部编号上界合计')
    ductdata=[r[:5]+[fmt(float(r[5]),1),r[7]+' %']for r in (read(ROOT/'wiring'/'Wrist'/'Duct-Fill.csv')if drive else rows('Duct-Fill'))]
    q.tbl(13,50,[19,55,24,22,22,29,27],['编号','分组','长','宽','根数','mm²','占比'],ductdata,9.55,10.1,em=(0,6))
    q.notice(13,163,198,46,'槽内余量',
     '线槽标称高度 60，计算高度取 51。25 宽按 918 mm²，40 宽按 1683 mm²。每束在经过的每个槽内计整根外径。实际槽口、转弯、绑扎、环境温度与额外保护布线须复核。',co=B,bg=PB)
    q.notice(13,216,198,54,'分离走向',
     'C83、C85、C88 走关节动力线。C81、C89 走传感与总线。LACE 为 CR1 下方绑扎区。BOND 是 VM0.8 到 B0.10 的单点工作参考。\nPE 单独布置。任何新增接地通路先核系统回流，不以 PE 代替信号参考。')
    x=220.
    q.band(x,38,187,'六轴馈线','48 V    /    直流估算')
    q.tbl(x,50,[15,25,28,27,30,34,28],['轴','电机','单程 m','预算 A','候选 A','压降 V','损耗 W'],[r[:7]for r in (read(ROOT/'assembly'/'Drive'/'BranchPower.csv')if drive else rows('BranchPower'))],10.2,10.,em=(0,5))
    q.para(x,131,'按 18 AWG、20 °C 时每米 24 mΩ、铜温 65 °C 计算来回两芯。未计电源、保护座、接触器、连接器与端子损耗。DC 预算总和 8 A，实际以动态峰值和温升为准。',187,10.5,6,end=154)
    for i,(s,t)in enumerate([
        ('关节','PS48 经 FM0 到外部 PROT，预充和受监控断能之后到 VM+。各轴独立熔断，回线直达 VM0。DSR 和 RD 并接保护下游。'),
        ('控制','PS24 经 BP 到 FU1–5。两只控制盒用前三路，第四路供 BD，第五路供 DC12。DC12 输出仅接 K4 与灯控触发。'),
        ('保护','熔体为比选候选。按最弱导线、电子限流、可用短路电流和直流开断能力验证保护配合，不得靠额定安数判定。')]):
        cell(q,x,158+39*i,187,'0'+str(i+1),s,t,39.,10.2)
def edition(q,drive=False):
    begin(q,'01   /   柜装方案','拿到这套资料后先看这里','一台机器只能使用一套下料版本。CP 的前提为固定两块安装板，坐标取自工作台，不用于随意分置的独立柜。')
    q.img('CabinetControl.png',13,39,190,138)
    q.tbl(13,183,[42,86,62],['坐标','安装面左上原点 XYZ','U / V / N 方向'],[
        ['CP01','−540，25，−150','+X / −Z / −Y'],
        ['CP02','−310，580，−150','−Y / −Z / −X'],
        ['板内','DXF   X = U，Y = −V','Z = N']],10.7,10.,em=(0,))
    q.notice(13,234,190,39,'共同原点','A350-Station、A350-Bench、A350-DC、A350-Air、A350-Field、A350-Tubing 与 A350-Dress 都保留世界坐标。导入时关闭逐个归中。',co=B,bg=PB)
    info=[
        ('保留原装配','按 AS 册装手臂和控制盒。柜装时把 R01 替换成 R01-V，沿用其余接线板零件。DC 模型包含整套控制盒与接线板，禁止叠加旧 Patch。'),
        ('保留盒内接线','S2 与 FIO1 的 59 个独立内部回路沿用 Conductors.csv。CAN 还有 6 个同线别名，已并入本册 CN，不再按盒内表单独下料。'),
        ('改用柜装下料','新制 Q1-C 用 Wrist/Cut.csv。仅旧腕 P1 用本册备料值。按整束号领料，勿按 WireList 芯号重复。'),
        ('改用柜装线标','只印 A350-Cabinet-Tags.pdf。上排为本端，下排为对端。每对左右各一张。必须对上柜内端 I 与气动端 F。'),
        ('备齐外部交接','确认台面承载、柜体、散热、地线、上游防护、锁定隔离与整机失能策略。工具托座、手动干预位置和清场空间都由实体确认。'),
        ('准备记录','带上面板孔表、Panel-Screws、Cut、Continuity、Unused、Bonding 及 1:1 线标。模型检查值不得填入实测栏。')]
    if drive:
        info[0]=('整站安装','只取 Drive 整站、E 光学架和 R01-V 接线托盘。双仓板件按 P 册开盖视图装入。先装台下导向和背面件，按 F 册挂装。')
        info[2]=('Drive 整束备料','备料只用 Drive/Cut.csv。每个号只领一次。长管按第 14 页贯通到腕部，不在 P0 重切。第 26 至 31 页记录首件实长。')
    for j,(s,t)in enumerate(info):cell(q,213,38+j*39.6,194,'%02d'%(j+1),s,t,39.6,10.12)
def cuts(q):
    data=rows('Cut')
    assert len(data)==140
    for i in range(6):
        block=data[i*23+min(i,2):(i+1)*23+min(i+1,2)]
        begin(q,'07   /   备料','裁线与裁管记录    '+str(i+1)+' / 6','长度仅供旧腕 P1。新制 Q1-C 改用 Wrist/Cut.csv。实长指完成插入、压接与修整后的单根长度。')
        body=[]
        for k,a,b,n,s,d,e,f,g,t,desc,note in block:
            unit='×2'if k.startswith('48-')else'1 束'if n!='1'else'1 根'
            body.append([k,a,b,unit,s,fmt(float(d),1),fmt(float(e),1),f,g,t,'',''])
        q.tbl(13,37,[30,41,41,22,66,26,34,23,28,23,40,20],
            ['编号','端点 A','端点 B','领用','规格','上部','柜侧','余量','备料','类型','实长','验'],body,8.42,10.,em=(0,8),box=True,pad=1.94)
        tip=['48 线对按红黑各一根。CAN 按双绞对。EM、SL7 和 SL8 扎在腕部中性层，预制端不得扭转或硬折。',
             'D1、D2 使用入座开关自带线。ET 与 DSC、DSO 在工具内接续。HA 每根三芯，含一根保护芯。',
             'TX 仅对应接线板外侧，芯线不从控制板直接跨越端子排。B0、VM0、屏蔽、PE 按不同功能处理。',
             '柜内过渡线在两端贴同一线号，再按分组走槽。留出器件拆装长度，分束时不要将多根线硬塞进一个夹位。',
             '直流动力与盘内信号分开整理。若实际外部 PROT 或 KQ 远于预留点，必须加长并重算线损。',
             '快插端垂直切断并标插深。直段优先用样板比量。上部包含参考姿态线长，柜侧包含穿台段，不再叠加原 650 或 700。'][i]
        q.notice(13,252,394,22,'领用记录    /    作业人                          日期                          机号',tip,co=B,bg=PB,size=9.65)
def signoff(q):
    begin(q,'08   /   记录','装配与交接    /    空白见证页','使用实际测量记录。缺项不能按通过对待。本页不替代整机风险评估、独立电气与气动检验或安全功能验证。')
    checks=[
        ('01','安装姿态','坐标、框架、机械承托、安装板方向、柜门及检修空间'),
        ('02','金属加工','123 孔逐项合格，CA4 方向及 CA7 前后两组底孔实测'),
        ('03','背面紧固','五只压力开关与大三通支承共 12 颗后钉，压条不干涉'),
        ('04','正面紧固','头部压边、实际夹持、有效牙深、紧固要求和复检标识'),
        ('05','分线','套管、插头朝向、线槽弯曲、带盖净空、压接与轻拉'),
        ('06','柜内接线','无源且已隔离，按 Continuity 逐芯核对，完成 CP 33–35 的负载检查'),
        ('07','端子与插针','两面 X51、接线板 44 位、空置端、工具 ID 和极性'),
        ('08','总线','CAN1、CAN2 独立检查端接、支线、线序和参考点'),
        ('09','气路','逐口查铸号、密封、插深与气流方向，检查排气区域净空'),
        ('10','活动段','独立支撑后逐姿态慢速手检，不扯管、不压管、不夹线'),
        ('11','能源保护','现场负责人验收保护接地、隔离、预充、断能与泄压'),
        ('12','重力与真空','停机、失气与残余能量下的手臂和工件分别有独立承接'),
        ('13','总装试验移交','保护措施与验证计划已签字，未发放运动使能和自动运行许可')]
    q.tbl(13,38,[15,48,170,78,47,36],['项','检查','内容','实测 / 记录号','日期','签字'],[(*r,'','','')for r in checks],
       13.,10.52,em=(0,1))
    q.notice(13,232,394,40,'需另附的实测数据',
        '记录保护导体连续性、配合与温升，供气和吸附压力、回差与到位响应，夹具载荷保持、实际碰撞净空、关节热状态、制动与安全停止、工具盘锁紧及标定数据。尚未完成时保持断能，禁止跨接许可或用本册代签。\n现场负责人                                        设备编号                                        版次                                        日期',size=10.3)
def main():
    kit()
    q=Sheet(DEST/'A350-Cabinet.pdf','A350    /    安装板、接线与配气','CP')
    title(q);edition(q);drilling(q,'CP01');hole_table(q,'CP01');air_drilling(q);hole_table(q,'CP02')
    details(q);linear(q);operations(q,'CP01');operations(q,'CP02');din(q)
    fluid(q);channels(q);x51(q);wirepages(q);cuts(q);signoff(q)
    from .contact_book import append
    assert q.num==32
    append(q)
    assert q.num==35
    q.save()
    import fitz
    tmp=ROOT/'build'/'cabinet-drawings.pdf';tmp.parent.mkdir(exist_ok=True,parents=True)
    with fitz.open(q.path)as raw:
        raw.rewrite_images(dpi_threshold=5000,dpi_target=4600,quality=96)
        raw.save(tmp,garbage=4,deflate=True,no_new_id=True)
    with fitz.open(q.path)as raw,fitz.open(tmp)as pdf:
        assert len(raw)==len(pdf)==len(pdf.get_toc())==len(q.pages)
        for a,b in zip(raw,pdf):
            assert a.get_text()==b.get_text()
            assert [x[2:4]for x in a.get_images()]==[x[2:4]for x in b.get_images()]
    tmp.replace(q.path)
    audit(q.path)
    write('CabinetPages.csv','页码 内容',[[f'CP {i:02}',a]for i,a in enumerate(q.pages,1)])
if __name__=='__main__':main()
