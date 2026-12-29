"""Actual-size plates, terminal directions, ferrule schedules, labels and empty workshop forms."""
from functools import lru_cache
import json
from pathlib import Path
import math
import fitz
from .paper import Sheet,U,BK,T,WT,LG,PB,V,G,R,L,B,GR,WR,P,fmt,audit,width,col
from .io12_layout import OUT,ROOT,CACHE,STAND,DOC,read,by,actual,FAMILIES,HOLES,sha
from .io12_stand import stock,COLS,FEET
from .io12_loom import cables
from .io12_links import W
from .io12_export import save
from a350.io12 import route
from collections import Counter
SCALE=OUT/'A350-IO12-Scale.pdf'
WIRE=OUT/'A350-IO12-Wire.pdf'
A4=(210.,297.)
INK='18242F';GOLD='966215';CY='E2F2F0';ROSE='F9ECEE';OCEAN='E5F1F8'
colors={'红':'A92639','黑':'26323E','白':'EAF0F3','蓝':'21628B','棕':'845B35','黄':'E3AD2A','橙':'D27B32'}
WCOL={'K01':R,'K02':INK,'K03':R,'K04':INK,'K05':R,'K06':INK,'K07':R,'K08':INK,
    'K10':GOLD,'K11':GOLD,'RX':V,'H01':V,'K09A':B,'K09B':INK,'K09':B,
    'K12':INK,'K13':B,'K14':INK,'K15':B,'DC1':R,'DC2':R,'DC3':R}
CUT=read(W/'Lengths.csv')
CORES=read(W/'Cores.csv')
LIVE={s['Board_ref']:s for s in read(W/'Plugs.csv')}
ACTIVE=set(LIVE)|{'S2.J1','FIO.J16','IO12.J16'}
SHEET={p.code:p for p in stock()}
TYPES={'S2':'S2','FIO':'FIO1','IO12':'IO12'}
def marks(q,x,y,d=1.5,co=T):
    q.line(x-d,y,x+d,y,co,.12)
    q.line(x,y-d,x,y+d,co,.12)
def xy(q,x,y,s=1):
    q.line(x,y,x+100*s,y,BK,.24);q.line(x+100*s,y,x+100*s,y+50*s,BK,.24)
    for i in range(11):q.line(x+10*i*s,y,x+10*i*s,y-3.5 if i%5==0 else y-1.7)
    for i in range(6):q.line(x+100*s,y+10*i*s,x+100*s+(3.5 if i%5==0 else 1.7),y+10*i*s)
    q.text(x+50*s,y+6,'X    100.00 mm',9,BK,'Mono','C')
    q.text(x+97*s,y+31,'Y    50.00 mm',9,BK,'Mono','R')
def center(q,x,y,d,ink=BK,t=1.7):
    q.circle(x,y,d/2,WT,ink,.18)
    marks(q,x,y,d/2+t,ink)
def rectangle(q,x,y,a,b,c,r=0,f=''):
    q.rect(x,y,a,b,f,c,.2,r)
def face(q,p,x,y,k=1.,view='',numbers=False):
    w,h,z=p.dims
    def xy(u,v):return x+k*u,y+k*(h-v)
    rectangle(q,x,y,w*k,h*k,INK,p.radius*k)
    if p.code=='B04':
        for c in COLS:
            q.rect(x+k*(c-9.5),y,k*5,k*8,CY,V,.14)
            marks(q,x+(c-7)*k,y+4*k,.9,V)
    for i,(u,v,d,t) in enumerate([h for h in p.holes if not view or h[-1]==view],1):
        a,b=xy(u,v);co=R if d>4 else B if t=='guide'else BK
        center(q,a,b,d*k,co,1.)
        if numbers:q.text(a+3.7,b-2.7,f'{i:02}',9,co,'Mono')
    return xy
def section(q,x,y,k):
    # B03 outer corner at bottom left. Exact 90-degree tangent arc on the inside.
    p=q.c.beginPath()
    def pt(a,b):return ((x+a*k)*U,(q.H-y-(25-b)*k)*U)
    p.moveTo(*pt(0,0))
    for a,b in ((25,0),(25,3),(5.5,3)):p.lineTo(*pt(a,b))
    h=2.5*4/3*math.tan(math.pi/8)
    p.curveTo(*pt(5.5-h,3),*pt(3,5.5-h),*pt(3,5.5))
    p.lineTo(*pt(3,25));p.lineTo(*pt(0,25));p.close()
    q.stroke(BK,.22);q.fill(WR)
    q.c.drawPath(p,fill=True)
def guide(q,x,y,k):
    pts=[(0,0),(85,0),(85,15)]
    for x1 in reversed(COLS):
        a=x1-7
        pts.extend([(a+2.5,15),(a+2.5,11),(a-2.5,11),(a-2.5,15)])
    pts.extend([(0,15)])
    q.lines([(x+u*k,y+(15-v)*k)for u,v in pts],BK,.22,True,LG)
    for a in (4,81):
        for off in (-1.75,1.75):q.line(x+k*(a+off),y,x+k*(a+off),y+15*k,T,.15,(1,.7))
def axis(q,x,y,s=12):
    for a,b,tag in [(s,0,'X'),(0,-s,'Y')]:
        q.line(x,y,x+a,y+b,R,.27)
        q.text(x+a+(2.5 if a else -2),y+b+1,tag,9.5,R,'Mono','C')
    q.circle(x,y,.75,R)
def plug_pins(n):
    pads=actual()[1]
    qty=int(LIVE[n]['Cavities'])if n in LIVE else 2
    return [pads[n+'.'+str(k)]for k in range(1,qty+1)]
def conn(n):
    return n.replace('FIO.','FIO1.')
def label(q,x,y,ref,k=1.,allbodies=False):
    boxes,pins=actual()
    q.rect(x,y,k*99,k*99,WT,BK,.21)
    def xy(a,b):return x+k*a,y+(99-b)*k
    for a,b in HOLES:center(q,*xy(a,b),3.2*k,INK,.75)
    for name,(a,b,w,h,lo,hi)in sorted(boxes.items(),key=lambda pair:pair[0]in ACTIVE):
        if not name.startswith(ref+'.'):continue
        i,j=xy(a-w*.5,b+h*.5)
        if name not in ACTIVE:
            if allbodies:
                q.rect(i,j,k*w,k*h,'F3F6F7',GR,.1)
                if ref=='IO12'and name.split('.')[1].startswith('S'):
                    q.text(i+k*w/2,j+k*h*.5+1.1,name.split('.')[1],min(11,8.2*k),BK,'Mono','C',k*w-.2)
            continue
        title=name.split('.')[1]
        ps=plug_pins(name)
        c=R if name.endswith('.J9')else B if name in LIVE else GOLD
        q.rect(i,j,k*w,k*h,ROSE if c==R else OCEAN if c==B else WR,c,.16)
        for idx,(net,a1,b1)in enumerate(ps):
            xx,yy=xy(a1,b1)
            rad=k*min(.49,.32*math.dist(ps[0][1:],ps[1][1:]))
            if idx==0:q.rect(xx-rad,yy-rad,2*rad,2*rad,c)
            elif name=='S2.J7'and idx==2:
                q.line(xx-rad,yy-rad,xx+rad,yy+rad,R,.22);q.line(xx+rad,yy-rad,xx-rad,yy+rad,R,.22)
            else:q.circle(xx,yy,rad,WT,c,.15)
        tx,ty,al=i+w*k*.5,j-.9,'C'
        if b>87. or name in ('S2.J9','FIO.J10','FIO.J11'):ty=j+k*h+3.0
        if name in ('IO12.J9','IO12.J10','FIO.J9'):tx,ty,al=i+k*w+1,j+k*h*.5+1,'L'
        if name in ('IO12.J11','IO12.J16'):tx,ty,al=i-1,j+k*h*.5+1,'R'
        size=min(12,8.5*k)
        wt=width(title,size,'Mono')
        q.rect(tx-{'C':.5,'L':0,'R':1}[al]*wt-.25,ty-size*.31,wt+.5,size*.365,WT)
        q.text(tx,ty,title,size,c,'Mono',al)
def scale():
    q=Sheet(SCALE,'IO12   /   等大孔位核对','IO12')
    for tag,heading in [('B01','底板 · 从上看，操作边在下'),('B02','立板 · 从前看，靠底板的一边在下')]:
        p=SHEET[tag];a,h,t=p.dims
        q.begin('1 : 1     /     '+tag,heading,'按实际尺寸打印，禁止适应页面。两向量尺误差超过 0.5 mm 则重印。纸样仅校核，钻孔使用 DXF 及坐标表。','单位 mm    /    A3 横向原大    /    裁切线为外边实线，淡线为装配投影')
        x,y=21.,42.+(226-h)/2
        tr=face(q,p,x,y)
        if tag=='B01':
            for u,v in FEET:q.circle(*tr(128+u,30+v),9,'',L,.2)
            q.rect(*tr(12,121),98,90,'',L,.22,3)
            q.text(*tr(61,77),'L01',14,T,'Mono','C')
            q.rect(*tr(128,129),99,99,'',L,.2)
            q.text(*tr(177.5,78),'IO12',14,T,'Mono','C')
            for yy in (59,110):q.rect(*tr(135,yy),85,8,'',L,.15)
            q.line(*tr(0,191.6),*tr(250,191.6),R,.18,(2,2))
            q.line(*tr(0,187.6),*tr(250,187.6),R,.18,(2,2))
            q.text(*tr(125,211),'B02',11,R,'Mono','C')
        else:
            for n,u in [('S2',11),('FIO1',128)]:
                q.rect(*tr(u,156),99,99,'',L,.18)
                q.text(*tr(u+49.5,107),n,14,T,'Mono','C')
        axis(q,x,y+h,10)
        q.text(150,y+h+6,'操作侧'if tag=='B01'else'下边与 B01 顶面相贴',10,R,'Bold','C')
        q.band(288,43,119,tag+'    '+p.title,'1 件')
        q.text(288,60,p.material+f'    {a:g} × {h:g} × {t:g}    R{p.radius:g}',12,BK,'Bold')
        q.tbl(288,68,[29,28,30,32],['用途','X','Y','孔径'],[[{'guide':'线槽','post':'隔离柱','angle':'角铝','FIO':'FIO1'}.get(v,v),fmt(x0),fmt(y0),'Ø'+fmt(d)]for x0,y0,d,v in p.holes],8.25,9.5,em=(0,))
        q.para(288,186,'以外框左下理论尖角为原点。十字为通孔，不沉头。红色为角铝孔。装配后确认四只脚垫都着地。' if tag=='B01'else'从正面读图。两块电路板的器件均朝操作者。红色为角铝孔。不要按背面透视图左右互换。',118,10.3,5.75,end=202)
        xy(q,294,218)
    q.begin('1 : 1     /     B03 – B05','角铝、走线条和盖条','每种两件。两根角铝方向相同，开孔从同一左端量。下方三板均按元件面，方点为 1 脚。','A3 横向原大   /   每个蓝色插座按板端焊盘定位，红色 J9 的用途因板而异')
    for j,(s,cap)in enumerate([('Z','B03-Z    底翼俯视'),('Y','B03-Y    立翼正视')]):
        x=16+j*101
        q.text(x,44,cap,11,R,'Bold')
        face(q,SHEET['B03'],x,50,view=s)
        q.text(x,82,'基准左端    X '+('10、62'if not j else'24、76')+'    Y 12.5',9.3,T)
    q.text(222,44,'端面',11,R,'Bold')
    section(q,222,50,1)
    q.text(222,82,'R2.5',10,BK,'Mono')
    q.text(16,97,'B04    俯视 / 正视',11,R,'Bold')
    face(q,SHEET['B04'],16,102)
    guide(q,16,117,1)
    q.text(117,97,'B05    俯视',11,R,'Bold')
    face(q,SHEET['B05'],117,102)
    q.para(117,120,'B04 的浅色位置铣宽 5、深 4 的通槽。B05 只开两端 Ø3.5 通孔。',97,9.2,5.3,end=131)
    xy(q,285,51)
    q.para(284,116,'X、Y 各核一次，偏差大于 0.5 mm 时重印。孔心按十字读，端子位置按下图实物对照。',116,9.6,5.3,end=130)
    for j,k in enumerate(('S2','FIO','IO12')):
        x=18+j*134
        q.band(x,144,116,TYPES[k],'元件面')
        label(q,x+5,158,k,1,True)
        q.text(x+55,267,('SH3 只装 1 和 2，3 留空','J16 下方进线','J16 右侧进线')[j],10,BK,'Bold','C')
    q.save()
    assert audit(SCALE)==3

def page(q,title,tip,tab,ft='核线时只接低压表。线束两端与电源、板卡及适配器全部分开。'):
    if q.num:q.c.showPage()
    q.num+=1
    q.pages.append(title)
    key='p'+str(q.num)
    q.c.bookmarkPage(key);q.c.addOutlineEntry(title,key)
    q.rect(12,11,25,11,R)
    q.text(24.5,18.6,'A350',16,WT,'Mono','C')
    q.text(42,18.4,title,14.5,BK,'Bold',maxw=118)
    q.text(198,18.3,tab,11,R,'Mono','R',35)
    q.para(12,29,tip,186,9.5,5.2,T,end=35)
    q.line(12,38,198,38,BK,.34)
    q.line(12,279,198,279,BK,.28)
    q.text(12,285,ft,8.4,T,maxw=155)
    q.text(198,285,'IO12   W'+f'{q.num:02d}',10,R,'Mono','R')
def core_cards(q,end):
    page(q,'单芯端签   /   '+end+' 端','每格 45 × 12 mm，按行从左向右裁。A、B 页同一格对应同一根线。先夹在分拣板两端，压接后按板端脚号复核。纸签不上机，不贴端子或弯曲段。','58   /   '+end)
    for i,r in enumerate(CORES):
        j=i%4;k=i//4
        x,y=15+45*j,44+12*k
        co=WCOL[r['Harness']]
        q.rect(x,y,45,12,WT,L,.16)
        q.rect(x+1.05,y+1.25,.7,9.5,co)
        q.text(x+3,y+4.8,r['ID'],10,co,'Mono',maxw=18)
        q.text(x+3,y+9.6,conn(r[end]),8.8,BK,'Mono',maxw=25)
        q.circle(x+39,y+3.4,1.5,colors[r['Colour']],T,.13)
        q.text(x+34.7,y+4.5,r['Colour'],8.5,BK,'Bold','R')
        q.text(x+42,y+9.6,r[end+'_net'],8.,T,'Mono','R',13.7)
    q.band(15,231,180,'同号对读，先找板名再找 J 号','每芯两端核对')
    q.para(15,247,'K09A、K09B 的蓝线各有独立端子。A 端分别在 S2 J25.3 与 J26.3，B 端在 IO12 J9.3 与 J9.6。RX 的 J7.3 无端子。DC 正负先核对，再做独立绝缘保护。',180,10,5.6,end=261)
    q.line(15,271,115,271,BK,.25)
    for i in range(11):q.line(15+10*i,271,15+10*i,268 if i%5 else 266.5)
    q.text(120,272,'100 mm     /     100% 打印',9,BK,'Bold')
def leads():
    rows=[]
    for r in CUT:
        k=r['Harness']
        rows.append((k,conn(r['A'])))
        if k=='K09A':rows.append(('K09','IO12.J9'))
        elif k!='K09B':rows.append((k,conn(r['B'])))
    assert len(rows)==41 and len(set(rows))==41
    return rows
def flags(q):
    page(q,'线束端标   /   41 处','A4 原大打印至绝缘合成纸。端标沿长边留 16 mm 环绕区，把两端对贴。粗线或空间不足时改用分线夹号牌。留出插拔直段和全部弯曲半径。','01 – 41')
    for i,(k,side)in enumerate(leads()):
        x=14+93*(i%2);y=43+9.5*(i//2);co=WCOL[k]
        q.rect(x,y,89,9.5,WT,L,.18)
        q.rect(x+36.5,y+.3,16,8.9,LG)
        for j in (36.5,52.5):q.line(x+j,y+.3,x+j,y+9.2,L,.13,(1,1))
        for dx in (1,53.5):
            q.rect(x+dx,y+1.25,12,7,co)
            q.text(x+dx+6,y+6.1,k,9.8,WT,'Mono','C',10)
            q.text(x+dx+14,y+6.1,side,9.7,BK,'Mono','L',20)
    q.para(14,251,'K09 分支端贴 A 或 B，XHP-6 公共端只贴一张 K09。H01 是两块后板之间的线。标牌不得进入 B04 槽口、盖条下方或接触弹片。短线可保留在治具旁。',182,9.5,5.7,end=263)
    q.text(14,272,'请先裁一张试贴。文字必须在核线、插拔和拆机后仍可辨认。',9.6,R,'Bold')
def meter_form(q,group,rows):
    page(q,group+'   /   离板逐芯检查','低压万用表先校表笔与量程。C 填去除表笔电阻后的 Ω，范围 0 至 1.0。I 填 Ω 数值，至少 1 000 000。确认量程足够且开路对照正常后才可填 OL。',f'{len(rows)} TESTS')
    q.text(12,46,'样件 __________________     操作 _____________     日期 ______________    表号 ______________',9.5,BK,'Bold')
    tr=lambda r:[r['ID'],r['Type'],conn(r['A']),conn(r['B']),'','']
    end=q.tbl(12,51,[26,11,48,48,34,19],['编号','类','表笔 1','表笔 2','实测 Ω','复核'],list(map(tr,rows)),
        7.45,9.1,'Mono',em=(0,1),box=True,align=(1,),pad=1.7)
    q.para(12,end+8,'先查每根的 A 到 B，再查同一线束内全部芯对。发现开路、错位或短接，返工后整条复测。不允许接板测 I。只用低压表，禁用兆欧表或耐压仪。',186,9.5,5.4,end=257)
    if len(rows)<18:
        q.band(12,177,186,'三路供电线与临时串口线的目检')
        for j,s in enumerate(['DC1 只进 S2 J1，DC2 只进 FIO1 J16，DC3 只进 IO12 J16。三路 1 正 2 负。','适配器侧只留 GND 和兼容 3.3 V 逻辑的 UART RX，拔掉供电、TX 和握手线。','SHR-03V-S 的第 3 腔必须为空。检查端子无退出，裸线不外露，外端独立绝缘。','确认保护、限流和回路分区。端头处理按实际端子规格执行。']):
            q.rect(12,190+13*j,4,4,WT,BK)
            q.text(20,193.5+13*j,s,9.4,T,maxw=178)
    q.line(12,261,198,261,L)
    q.text(12,269,'表笔零值 ________ Ω      开路对照 _________     核对人 __________      结果 ______________',9.3,BK)
def observations(q):
    page(q,'静态检查   /   首件空表','记录工作温度、测试电压与仪表编号。任何换线或改测点先断开三路供电并确认无残余电压。分别用浮地表测量，不用共地探头跨域。','P1  /  DC','工程假设须现场核实。异常时断电复查，保留原始记录。')
    q.text(12,46,'样件 __________________     环境 __________ °C     日期 ______________    表号 ______________',9.3,BK,'Bold')
    q.band(12,54,186,'01    外部保护与实测电源','V / mA')
    q.tbl(12,65,[39,28,29,31,29,30],['工况','端子 V','限流 mA','外部熔断','稳态 mA','回路 / 地'],
          [[t,'','','','','']for t in ['DC1 单板 12 V','DC1 工作电压','DC2 FIO1','DC3 IO12']],9.5,9.5)
    q.tbl(12,118,[36,30,30,30,30,30],['板上电压','S2 5V','S2 3V3','J9 VEX','P24','T24'],
        [[t,'','','','','']for t in ['全松','S1..8 最差','S9..12 最差']],9.4,9.5)
    q.band(12,165,186,'02    只装模拟负载','参考点见接线册')
    q.tbl(12,176,[21,23,22,25,26,23,24,22],['按键','VGS','VDS','U 的 VCE','R 串压降','DI 回读','壳温 °C','时间 s'],
        [[f'S{i+9}','','','','','','','']for i in range(4)],9.6,8.8,pad=1.1)
    q.para(12,232,'VGS、VDS 均在 FIO1 对本路源极测。U 的 VCE 量 IO12 U1 至 U4 的 4、3 脚之间。串阻依次为 IO12 R38、R45、R52、R59。DI 填 J7 的十六进制字节。记最热电阻及测温方法。',186,9.4,5.5,end=248)
    q.text(12,259,'测温方法 _______________________    测点 ______________   复测原因 ____________________',9.3,BK)
    q.text(12,271,'异常与处置 _________________________________________________________________',9.4,BK)
    page(q,'按键检查   /   J7 只读记录','先全松，再按 S1 到 S12。每次只按一个，等提示后松开。采样时只接试验负载，禁止连接阀、气源、外部驱动或 CAN。','P1  /  J7','回读正确只说明本次采样与顺序相符。实际站的运动与外部保护另行测试。')
    q.text(12,47,'样件 _______________    .j7 文件 _________________________     日期 ____________________',9.4,BK,'Bold')
    q.tbl(12,53,[19,36,29,25,25,27,25],['按键','模拟功能','预期 F / D','实测 F','实测 D','灯号','全松'],
        [[r['key'],r['function'],f"{r['fio']:02X}  /  {r['di']:02X}",'','','',''] for r in map(route,range(1,13))],
        10.7,9.6,em=(0,2),box=True)
    q.band(12,201,186,'03    清点并退出','全松应为 00 / 00')
    for i,s in enumerate(['三路电源均断开并验证，拔除 RX 和全部测试线。','移除临时标牌与检测夹。先核对机器接线图再恢复正式线束。','本页与原始 J7 记录一同归档。出现异常时不放行，记录测点和返工内容。']):
        q.rect(12,214+i*10,4,4,WT,BK)
        q.text(20,217.5+i*10,s,9.4,T,maxw=177)
    q.text(12,253,'记录 ________________________________________________________________________',9.4,BK)
    q.text(12,269,'操作人 ___________________     复测 ___________________       归档 ___________________',9.4,BK)
def forms():
    q=Sheet(WIRE,'IO12    /    核线与端标','IO12',dim=A4)
    for end in ('A','B'):core_cards(q,end)
    flags(q)
    data=read(W/'Meter-blank.csv')
    groups=[('K01 – K04',[f'K{i:02}'for i in range(1,5)]),('K05 – K08',[f'K{i:02}'for i in range(5,9)]),('H01',['H01']),('K09 A + B',['K09']),('K10 – K15',[f'K{i}'for i in range(10,16)]),('RX · DC',['RX','DC1','DC2','DC3'])]
    seen=[]
    for title,subset in groups:
        items=[r for r in data if r['Harness']in subset]
        assert 0<len(items)<=24
        meter_form(q,title,items);seen.extend(items)
    assert len(seen)==126 and seen==data
    observations(q)
    q.save()
    assert audit(WIRE,A4)==11
    with fitz.open(WIRE)as f:
        text=[p.get_text()for p in f]
        for k in (0,1):
            assert all(r['ID']in text[k] and conn(r['AB'[k]])in text[k]for r in CORES)
        for r in data:
            assert r['ID']in ''.join(text[3:9])
    return dict(sheets=11,core_tags=116,harness_flags=len(leads()),measurement_rows=len(seen))
def build():
    scale()
    marks=forms()
    save(STAND/'Print.json',dict(dimensions={'A3':[420,297],'A4':[210,297]},calibration_mm=[100,50],scale_sheets=3,wire=marks,
        files={k.relative_to(OUT).as_posix():sha(k)for k in (SCALE,WIRE,STAND/'L01-A4.pdf')}))
if __name__=='__main__':build()
