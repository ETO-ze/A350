"""FF01..25. Roll issue, trial lengths, witness pairs and physical WG templates."""
from collections import defaultdict, Counter
import math
import csv
import json
import numpy as np
import fitz
from a350.precut import Kit, TRIAL, ROOT, table
from .paper import (Sheet, W, H, U, BK, T, B, L, GR, V, G, PB, R, WT, LG, WR,
                    fmt, audit, width)
from .wg_shape import route, footprint, KEYS, OUT
from .wg_plates import SETUPS, PLATES, NAMES, transform as arrange
from .b99_book import link

BOOK = TRIAL / 'A350-Drive-FirstFit.pdf'
SCALE = OUT / 'A350-Wrist-Scale.pdf'
PICTURES = ROOT / 'build/blender/WG/cards'
NAME = 'A350    /    Drive    线束首件与腕部托架'
FOOT = '单位 mm    /    离机断能试配    /    另留的两端试配段不计入装机长度    /    按图号领料，端头用实样核定'
COLD = 'F1    ·    C6'
COL = ('B07624','9B6612','AF5712','107468','AC3E2E','273945','425D7C','28426A')
RANGE = [(1,4),(5,10),(11,16),(17,21),(22,23),(24,25)]
NAMES_CN = {'AH3':'负压 A','AH4':'负压 B','AH5':'开爪','AHLOCK':'锁紧','AHUNLOCK':'解锁',
            'EM':'工具电气主线','SL7':'传感器延长线 7','SL8':'传感器延长线 8'}
ISSUE = {f'LINE-{n:02d}':3+j for j,(a,b) in enumerate(RANGE) for n in range(a,b+1)}
BED = {i:(p,angle,x,y) for p,seq in SETUPS.items() for i,angle,x,y in seq}
IDXS = {k:i+17 for i,k in enumerate(KEYS)}


def image(q, name, x, y, w, h):
    return q.img(PICTURES / (name+'.png'), x, y, w, h)


def ref(q,x,y,n,suffix='',color=B,w=22):
    q.text(x,y,f'FF{n:02d}'+suffix,9.6,color,'Bold',maxw=w)
    link(q,x-1,y-5,x+w,y+1.8,n)


def start(q, kind, title, detail, num):
    q.begin(kind,title,detail,FOOT,COLD)
    assert q.num == num
    link(q,13,11,45,26,1)
    link(q,335,11,407,26,1 if num==25 else num+1)


def call(q,x,y,w,h,index,title,desc):
    q.rect(x,y,w,h,LG)
    q.rect(x,y,21,h,R if index in (2,15) else BK)
    q.text(x+10.5,y+h/2+1.8,f'{index:02d}',15,WT,'Mono','C')
    q.text(x+26,y+7.8,title,12.3,BK,'Bold',maxw=w-30)
    q.text(x+26,y+15.8,desc,9.5,T,maxw=w-30)
    link(q,x,y,x+w,y+h,index)


def index(q):
    start(q,'首件  /  从这里开始','先量连续段，接头试好再定尺',
          'Drive 01 配套补页。原装配册的接线页码以 P 开头，左上角 A350 返回本页，右上角翻到下一页。',1)
    image(q,'Eight',13,38,235,132.2)
    q.text(13,179,'WG01 至 WG08    /    每次只放一路',13.4,BK,'Bold')
    q.para(13,186,'编号在箭头侧。金线标起点与终点，按高度托住腕侧的一段。线管颜色只用来分辨示意件。装机必须复核实物料号、端点和线标。',226,10.7,6.4,T,end=200)
    q.line(13,202,248,202,GR,.3)
    for i,(n,t,small) in enumerate([('25','种散料','按连续卷核算'),('135','段卷料','一对线只领一段'),('37','项实测','整对同时登记'),('94','个托点','见逐路中心高度')]):
        x=13+59*i
        q.text(x,217,n,21,R,'Mono')
        q.text(x,225,t,10.5,BK,'Bold')
        q.text(x,232,small,9.4,T)
    q.notice(13,242,235,31,'想先做一处，可从 C02-B 开始',
             '这对短线连接 Y21 和 Y22。原图毛坯 245，按两端各 25 试配，首件暂取 295。用 FF11 对照外形，按 FF13 记录实量。',size=10.5)
    for i,(key,title,body) in enumerate([
       (2,'准备卷料','25 组账面余量与分卷判断'),
       (3,'按卷领用','FF03 至 FF08，含护套、双绞对、红黑单芯与气管'),
       (9,'分开领成品与尾线','7 件成品、3 件尾线、1 处插头内配作'),
       (10,'核对 CAN 两芯','看 A 端、B 端和长芯，再查 FF11 原尺寸短样'),
       (12,'核对动力与气管','红黑配对，五根气管各自整根到底'),
       (13,'填实测记录','FF13 与 FF14 对应 Fit.csv，复核后再修剪'),
       (15,'在工作台试配','先看端面、托口和抽出方向，再选打印盘'),
       (16,'选托架打印件','三盘 3MF 或八个独立 STL，逐件见 FF17 至 FF24'),
       (25,'回到 K26 装配','辨认出口截面，恢复正式直段并复核实际干涉')]):
        call(q,258,38+i*26.1,149,22,key,title,body)


def stock(q,a):
    start(q,'卷料  /  概览','按一台 Drive 备料','长度均为 mm。试配段从原有损耗预算支出。账余还要负担废头、切损、试件和返工，不能跨物料借用。',2)
    rows=[]
    for m in a.stock:
        x=a.plan(m)
        rows.append([m,x['material'],x['pieces'],x['nominal_mm'],x['tail_total_mm'],
                     x['first_mm'],x['buy_mm'],x['budget_left_mm'],'FF%02d'%ISSUE[m]])
    cols=[28,90,22,39,41,42,44,50,38]
    q.tbl(13,37,cols,['料号','规格','段数','原图合计','试配另留','试配合计','账面备料','账余未扣损耗','卷内顺序'],rows,
          h=8.05,size=10,em=(0,5,8),align=(2,3,4,5,6,7,8))
    for i,r in enumerate(rows):
        y=37+(1+i)*8.05
        link(q,370,y,407,y+8.05,ISSUE[r[0]])
    q.notice(13,252,191,21,'算例    /    同样是 8 m，能裁出的段不同',
        'LINE-21 最长试样 3,025。即使共 8,000，若三卷各 2,900、2,900 和 2,200，仍缺一根连续段。',size=9.6)
    q.notice(208,252,199,21,'实卷核算    /    把 Reels.csv 复制一份',
        '每个连续段单列一行，扣两端废段、试件和每段切损。未填写的组不会参与实卷核算。',co=B,bg=PB,size=9.6)


def issue(q,a,page,lo,hi,seq):
    rows=[r for r in seq if lo<=int(r['LINE'][-2:])<=hi]
    start(q,'按卷领料  /  %02d 至 %02d'%(lo,hi),'LINE-%02d 至 LINE-%02d    /    %d 段'%(lo,hi,len(rows)),
          '每个物料号单独从整卷起算，先长后短。账余按每一段取出后计算，不含实测废头、试件、切损或重做。',page)
    q.text(13,39,'工单与卷号  ____________________________________________',10.4,BK)
    q.text(202,39,'领用  _____________________         复测  _____________________         日期  __________________',10.4,BK)
    labels=['物料号','序','物料','件号','连接号','原图','已含维修','每端暂加','试配','账余','图纸','实取','领']
    cols=[24,11,70,33,44,23,23,24,24,24,43,38,13]
    cells=[]
    for r in rows:
        m=r['LINE']
        cells.append([m,r['卷内序号'],a.stock[m]['物料'],r['件号'],r['连接号'],r['原图毛坯_mm'],r['已含维修_mm'],
                      r['每端暂加_mm'],r['试配_mm'],r['账余未扣损耗_mm'],r['下料页']+' / '+r['连接页'],'________',''])
    height=min(10.7,212./(1+len(cells)))
    y=q.tbl(13,44,cols,labels,cells,h=height,size=9.6,box=True,em=(3,8),align=(1,5,6,7,8,9,10,11),pad=1.6)
    x=13+sum(cols[:8])
    for i,r in enumerate(rows):
        y0=44+(i+1)*height
        if i and r['LINE']!=rows[i-1]['LINE']:
            q.line(13,y0,407,y0,T,.26)
        if int(r['每端暂加_mm']):
            p=10 if r['件号'].startswith('C0') else 12
            link(q,x,y0,x+cols[8],y0+height,p)
        if r['下料号'] in IDXS:
            link(q,13+sum(cols[:3]),y0,13+sum(cols[:4]),y0+height,IDXS[r['下料号']])
    if page==8:
        q.band(13,y+11,188,'一组配两根，实测取长','每轴独立')
        q.para(13,y+26,'R 是 LINE-24 红色正线，B 是 LINE-25 黑色回线。每轴两根分别来自两卷，同一组按较长需求配作。两端保留 AX 号，禁止把多个关节合并为一根共用回线。',184,11.2,7,T,end=y+52)
        q.band(211,y+11,196,'暂加段只供首件试配','看 FF12 和 FF14')
        q.para(211,y+26,'先用实样核准端子占用和尾套方向。在真实装配路线上核活动余量、弯曲与退让。任何超出原图的改动都要复核运动范围、随动质量和供电压降。',193,11.2,7,T,end=y+52)
    note={3:'图纸栏先列下料页，再列接线页。按 P 册端标复查，同色线仍要逐根编号。',
          4:'标记端点后再束扎。同色线可能经过不同通道，不能单凭绝缘颜色判断去向。',
          5:'柜内 18 AWG 与关节柔性动力卷分开，线规相同也不互换。',
          6:'双绞对的 H、L 只领一段。3G 护套三芯也只领一段，其中 EQ 黄绿芯交由现场保护设计和独立检验。',
          7:'五根 AH 气管在 LINE-22 内与另外 14 段一起计量。每根一路到底，先用实接头量插入深度。',
          8:'按轴号匹配两卷。这里只增加每端 50 的临时试配段，原维修预留已包含在图纸毛坯里。'}[page]
    q.notice(13,259,394,17,'卷内核对',note,size=9.4)


def separate(q,a):
    start(q,'单独领用  /  11 项','成品、专用尾线与插头内接桥',
          '这 11 项都不从 LINE-01 至 LINE-25 扣料。5 m 主线和延长线整件核对，不按托架长度剪断。',9)
    rows=[]
    for k,d in a.keep.items():
        rows.append([k,d['type'],d['length'],d['start'],d['end'],d['cut_page'],d['note'],''])
    q.tbl(13,40,[33,28,25,42,51,21,181,13],['编号','领用','原图值','A 端','B 端','页码','配作提示','核'],rows,
          h=11.1,size=10.2,em=(0,2),align=(2,5),box=True)
    for i,n in enumerate(('EM','SL7','SL8')):
        link(q,13,51.1+i*11.1,46,62.2+i*11.1,IDXS[n])
    q.band(13,184,191,'先认成品端，再认外护套','按实物核对端标')
    q.para(13,199,'EM、SL7、SL8 的腕侧段分别用 WG06、WG07、WG08 托架。SL7 和 SL8 是延长线。快换开关自带的两根原尾线 QSL7、QSL8 另算。禁止拿这里的自由长度作下料数。',189,10.8,6.6,T,end=225)
    q.band(211,184,196,'插头内和尾线','按端子实样核对')
    q.para(211,199,'ET、DSC、DSO 采用各自的配套尾线。量好尾套、开关出线与分接位置，分别留足实配余量。ET2 只在 T2 的插头内配作，另核密封与端号。',191,10.8,6.6,T,end=225)
    q.notice(13,238,394,33,'临时退让不会增加切长',
             'H08 台下 130 和 H09 腕部 80 是安装工具的临时通道。装配后按原路线恢复。实样发生擦压、拉紧、相邻夹口滑移不足或转弯过急时，记录位置再改图。',size=10.8)


def legs(a,can):
    return [(d,z) for d,z in a.checks.values() if (d['code'].startswith('C0') == can)]


def budget(q,a,can):
    if can:
        start(q,'试配  /  CAN','十对总线与短支线    /    一对只取一段',
              'H 与 L 已含原三通和分出段预算。同对取长，短芯不能用来补长芯。以单独三通的实配位置核对错开量。',10)
    else:
        start(q,'试配  /  单芯与管','六组动力线和五根连续气管',
              '关节红黑线各取一根，两色取长配对。气管按本路实测插入量核准。基准、正差、修形、维修都已计入本芯预算。',12)
    rows=[]
    data=legs(a,can)
    for d,v in data:
        nominal=d['nominal_mm']
        rows.append([d['item'],d['line'][-2:],v['wire'],v['sign'],v['start'],v['end'],
                     f"{v['reference_mm']:.3f}",f"{v['motion_mm']:.3f}",fmt(v['shape_mm']),
                     v['service_mm'],f"{v['need_mm']:.4f}",nominal,
                     f"{nominal-v['need_mm']:.3f}",d['first_mm']])
    cols=[34,18,30,12,33,37,34,29,21,22,36,29,30,29]
    assert sum(cols)==394
    hh=9.35 if can else 10.5
    q.tbl(13,37,cols,['件号','LINE','连接号','芯','A 端','B 端','基准','正差','修形','维修','本芯预算','图纸','图纸余','试配'],
          rows,h=hh,size=10.1,em=(0,10,13),align=(1,3,6,7,8,9,10,11,12,13),pad=1.75)
    for i,(d,z) in enumerate(data):
        y=37+hh*(i+1)
        if i and d['code']!=data[i-1][0]['code']:
            q.line(13,y,407,y,GR,.33)
        link(q,13,y,47,y+hh,ISSUE[d['line']])
        if d['code'] in IDXS:
            link(q,343,y,407,y+hh,IDXS[d['code']])
    if can:
        q.notice(13,240,194,32,'同长，线规不同    /    C01-S2 与 C02-S1',
                 '两者图纸均为 195，首件均为 245。到 M2D 的 C01-S2 领 LINE-18。到 M4 的 C02-S1 领 LINE-21。先贴端标再分开存放。',size=10.3)
        q.notice(211,240,196,32,'短支线按成形后复测    /    另查 P23',
                 '四段 S 支线每路要核从三通到收发器的实际路径，含插头和板内走线，按原目标小于 300。别把试配用的临时尾段装进机械臂。',size=10.3,co=B,bg=PB)
    else:
        q.notice(13,234,194,38,'AX-01 至 AX-12    /    每轴各一红一黑',
                 'R 取 LINE-24，B 取 LINE-25。按端点和极性逐芯检查。实测样号按轴填，两芯另列实有毛坯。线路设计外径上限 2.30，须另核真实动态线规格。',size=10.6)
        q.notice(211,234,196,38,'锁紧、解锁、负压与开爪    /    LINE-22',
                 'AH5 修形已计 20，其余四路已计 10。气管两端插入量需要合并到实量基准里。不可把试配另留的 50 当成插入深度。',size=10.6,co=B,bg=PB)


SHORTS=('C01-S1','C01-S2','C02-B','C02-S1','C02-S2','C02-C')
def ruler(q,x,y,n=100,v=False):
    def pt(u,w):
        return (x+w,y+u) if v else (x+u,y+w)
    q.line(*pt(0,0),*pt(n,0),BK,.22)
    for i in range(n+1):
        d=5 if i%10==0 else 3.1 if i%5==0 else 1.55
        q.line(*pt(i,0),*pt(i,-d),BK,.14 if i%5 else .22)
    for i in range(0,n+1,10):
        u,w=pt(i,4.5)
        q.text(u,w+(.9 if v else 0),str(i),7.8,T,'Mono','L' if v else 'C')


def sample_scale(q,a):
    start(q,'原寸  /  A3 横向','六段 CAN 短样    /    按 100% 打印',
          '先用钢尺复核横、纵两个 100 mm 标距。不要勾选适合纸张。色条只对照直放的轴向料长，不标端子、绞距、剥线或剪断位置。',11)
    ruler(q,68,43)
    ruler(q,393,88,100,True)
    for col,x,title in [(WR,185,'暂留 25'),(B,238,'原图毛坯'),(BK,294,'试配整长')]:
        q.rect(x,38.4,10,5.4,col,G if col==WR else col,.2)
        q.text(x+14,43,title,10.2,T,'Bold')
    q.text(379,43,'mm',11,R,'Mono','R')
    for i,k in enumerate(SHORTS):
        d=a.items[k]
        n=d['nominal_mm'];length=d['first_mm']
        y=60+i*33.
        x=66.
        tone=R if d['line']=='LINE-18' else B
        q.rect(13,y-6,45,23,WR if tone==R else PB)
        q.text(17,y+1,k,13,tone,'Mono')
        q.text(17,y+9,d['line']+'    '+('26' if tone==R else '24')+' AWG',10,BK,'Bold',maxw=38)
        q.text(x,y,f"{d['start']}   →   {d['end']}     /    {'    '.join(d['refs'])}",10.4,BK,'Bold',maxw=130)
        q.text(x+length,y,f'试配 {length}',11,tone,'Bold','R')
        q.rect(x,y+4,length,5.8,WR,G,.22)
        q.rect(x+25,y+4,n,5.8,tone)
        q.text(x+25+n*.5,y+8.35,str(n),10.7,WT,'Mono','C')
        for i0 in (12.5,length-12.5):
            q.text(x+i0,y+8.25,'25',10.3,G,'Mono','C')
        for i0,s in [(0,'0'),(25,'25'),(length-25,str(length-25)),(length,str(length))]:
            q.line(x+i0,y+2.7,x+i0,y+11.5,BK,.24)
            q.text(x+i0,y+16.3,s,9.3,BK,'Mono','C')
        q.line(13,y+22,382,y+22,GR,.21)
    q.notice(13,251,394,22,'识别短样    /    端标朝外，分开放置',
             'C01-S2 单独用 26 AWG，设计对径不超过 2.10。其余五段用 24 AWG，设计对径不超过 2.60。实际卷料须另核线径、绝缘、柔性和阻抗。',size=10.1)


def witnesses(q,a,can):
    num=13 if can else 14
    start(q,'首件实量  /  '+('CAN' if can else '动力与气管'),
        '实量记录    /    '+('双绞对按芯登记' if can else '红黑线和连续气管'),
        '对应 Fit.csv。先填试配样号，再填四个实量字段。不可把示例代入实测。测量不明时留空，已开始的同组两芯须填全。',num)
    data=legs(a,can)
    q.text(13,39,'工单  ____________________________         批次  ____________________________         复测人  ____________________________         日期  ______________________',10.1,BK)
    cols=[33,29,13,21,23,47,52,40,39,40,57]
    assert sum(cols)==394
    cells=[[d['item'],z['wire'],z['sign'],d['line'][-2:],d['nominal_mm'],'','','','','','']for d,z in data]
    h=8.93 if can else 10.42
    q.tbl(13,44,cols,['件号','线号','芯','LINE','原图','试配样号','实量基准含端部','正向运动增量','单侧总上差','实有毛坯','备注或异常位置'],
          cells,h=h,size=9.9,em=(0,),align=(2,3,4),pad=1.5)
    for i in range(1,len(cells)):
        if data[i-1][0]['code'] != data[i][0]['code']:
            q.line(13,44+h*(i+1),407,44+h*(i+1),L,.21)
    for j in range(5,len(cols)):
        x=13+sum(cols[:j])
        q.line(x,44+h,x,44+h*(len(cells)+1),GR,.16)
    q.notice(13,238,193,35,'基准含端部    /    按整根原料的轴向长度',
          '以原参考姿态量两端间的料长，计入实际尾套、端头或接头占用，不重复计入运动、修形、维修和两端试配段。双绞对须换算成未分叉原料长度。',size=10.1)
    q.notice(210,238,197,35,'正差、总上差与实有毛坯',
          '填相对基准最大正向增量及量测总上差。上差须大于零。实有毛坯填这根可用总长。'+('H、L 用同一样号和实有长度。'if can else '红黑同组用同一样号，分别填实有长度。'),size=10.1,co=B,bg=PB)


def bench(q):
    start(q,'试配  /  顺序','让线自然落在槽口上',
          '编号端朝 K26，沿箭头到接口。托架给出中心高度和方向。若实物只能靠强压或拉紧到位，取出样件并记录。',15)
    notes=[('Open','01    /    认两道横线','入口金线对 K26 出口基准，另一道横线对模型端点。用 FF17 至 FF24 的点号查高度。'),
           ('Gauge','02    /    向下放试样','用两手承托两端，从上方放入。灰柱是 Ø18 × 35 的空间占位，黑色入口段长 65，均不列入切长。'),
           ('Seat08','03    /    找出顶住的位置','示例为 WG03 的第 8 托点。取出时先向上抬离所有槽口。记录管壁压痕、回弹和尾套碰撞。')]
    for i,(name,caption,note) in enumerate(notes):
        x=13+133*i
        image(q,name,x,38,127,71.44)
        q.text(x,118,caption,12.4,R,'Bold')
        q.para(x,126,note,126,10.4,6.1,T,end=150)
    q.band(13,156,191,'先确认来源，再量端部','整条试样')
    q.para(13,171,'五根气管见 FF12，另量实接头的插入段。EM、SL7 和 SL8 取配套成品。把入口的短直段、标记和尾套实物一并比对。确认物料弯曲要求后再试摆，不要把线管加热定型或绑死在托架上。',189,10.6,6.6,T,end=199)
    q.band(211,156,196,'记录最大偏差','单路试配')
    q.para(211,171,'横线之间只量腕部自由段，全长要从真实上游端算起。在各托点轻托后松手，记录 A、B 两端偏移、最大翘起位置、能否取出。各路独立贴合也要再核 K26 合束与真实运动空间。',194,10.6,6.6,T,end=199)
    q.notice(13,208,394,29,'为什么槽底留缝',
        'V 槽壁按局部弯曲退让。设计中心线悬在槽口内，实样落座时中心会下移。用支承面到线管中心的高度复核。不能要求各点同时触底，也不能用槽底高度反推加工公差。',size=10.8)
    q.text(13,248,'样号  _____________________       托架号  ___________       最紧位置  ___________       翘起  ___________       A 端偏移  ___________       B 端偏移  ___________',10.8,BK)
    q.text(13,263,'取出情况及压痕  ____________________________________________________________________________________________       复测人  ___________________',10.7,BK)


def screen(v,z,xy):
    return np.asarray(v)[:,:2] * np.array([z,-z]) + xy


def bed(q):
    start(q,'打印  /  三盘','一盘一个用途    /    220 × 220',
        '盘图缩小一半。打开 Beds 内的 3MF 选一盘，或取 Print 中独立的 STL。保留毫米和底板朝下，先在自己的切片器检查。',16)
    layouts=json.loads((PLATES/'Layouts.json').read_bytes())
    for j,(n,z) in enumerate(SETUPS.items()):
        x=13+133*j
        info=layouts[j]
        q.text(x,42,['A    /    负压与开爪','B    /    快换锁紧与解锁','C    /    成品电气线'][j],12.6,R,'Bold')
        X=x+7.5
        q.rect(X,48,110,110,LG,L,.28)
        for i0 in np.arange(5,110,5):
            q.line(X+i0,48,X+i0,158,GR,.105)
            q.line(X,48+i0,X+110,48+i0,GR,.105)
        for i,ang,h,k in z:
            g=route(KEYS[i-1]);f=footprint(g)
            t=arrange(ang,h,k)
            def fit(a):
                pts=np.array(a)[:,:2]@t[:2,:2]+t[3,:2]
                return screen(pts,.5,[X,158])
            q.lines(fit(f.exterior.coords).tolist(),R,.18,True,'F0D6D9')
            for inner in f.interiors:q.lines(fit(inner.coords).tolist(),R,.15,True,LG)
            q.lines(fit(g.points[::4]).tolist(),R,.51)
            for m in g.seats:
                u,v=fit([m.p])[0]
                q.circle(u,v,.64,R)
            u,v=fit([g.inlet+[-5.,0.,0.]])[0]
            q.circle(u,v,3.7,BK)
            q.text(u,v+1.04,str(i),9.4,WT,'Mono','C')
        q.text(x,168,info['file'],11.9,BK,'Mono')
        q.text(x,175,'件间 ≥ %.2f    /    离边 ≥ %.2f'%(math.floor(info['gap_mm']*100)/100,math.floor(info['edge_mm']*100)/100),10.1,T)
        for index0,(i,*_) in enumerate(z):
            y=186+index0*11
            key=KEYS[i-1]
            ref(q,x,y,i+16)
            q.text(x+20,y,f'WG{i:02d}    {key}',10.3,BK,'Mono')
            q.text(x+124,y,NAMES_CN[key],9.9,T,'Cn','R',50)
            q.line(x,y+2.9,x+124,y+2.9,GR,.2)
    q.notice(13,220,191,50,'首次打印    /    先试单件 WG03',
        '底板厚 3.2，立柱厚 4，槽缘圆角 R0.55。可先用 PETG、0.4 喷嘴、0.2 层高试片。检查底面翘曲、立柱方向与槽沿毛刺。红色本体和金色标记是展示配色，单色也有凸字。',size=10.7)
    q.notice(210,220,197,50,'几何排盘    /    无机型参数',
        '盘内尚未计入裙边、擦嘴、禁布区、支撑或机头运动范围。按整层同时打印排布，勿照此直接逐件顺序打印。打印平台受限时拆成单件。Reference 的 STEP 含样线，不能送切片。',co=B,bg=PB,size=10.7)


def plan(q,g,centre):
    """Plot the true sole from +Z. Paper coordinates increase down the sheet."""
    f=footprint(g)
    bb=np.array(f.bounds).reshape(2,2)
    xy=np.array(centre)-bb.mean(axis=0)*[1.,-1.]
    def point(a):
        return np.asarray(a)[:2]*[1.,-1.]+xy
    def line2(points,co,sw,close=False,bg=''):
        q.lines([list(point(z)) for z in points],co,sw,close,bg)
    line2(f.exterior.coords,BK,.29,True,LG)
    for inner in f.interiors:line2(inner.coords,BK,.22,True,WT)
    for u in (-12.,12.):
        x,y=point(g.inlet+[-13.,u,0.])
        q.circle(x,y,2.1,WT,BK,.23)
        q.line(x-3,y,x+3,y,L,.13);q.line(x,y-3,x,y+3,L,.13)
    for s in g.seats:
        poly=[[i*2.,h*s.width] for i,h in [(-1,-1),(-1,1),(1,1),(1,-1)]]
        poly=np.array(poly)@s.pose[:2,:2].T+s.p[:2]
        line2(poly,T,.17,True,GR)
    line2(np.vstack([g.points[::3],g.tip]),G if g.key not in ('EM','SL7','SL8') else B,.64)
    for loc,s,n,c in [(g.inlet,g.seats[0],-1,V),(g.tip,g.seats[-1],1,R)]:
        d=s.pose[:2,1]*(9 if n<0 else 8.8)
        line2([loc[:2]-d,loc[:2]+d],c,.6)
        x,y=point(loc[:2]+6.25*n*s.t[:2])
        q.circle(x,y,2.9,c)
        q.text(x,y+1.,'A'if n<0 else 'B',9,WT,'Bold','C')
    centres=[]
    for s in g.seats:
        x,y=point(s.p)
        centres.append((x,y))
        q.circle(x,y,3.07,BK)
        q.text(x,y+.99,str(s.number),9.2,WT,'Mono','C')
    return xy, centres


def calibrate(q,x,y):
    q.line(x,y,x+50,y,BK,.21)
    q.line(x,y,x,y-50,BK,.21)
    for d in (0,10,20,30,40,50):
        r=2 if d in (0,50) else 1.
        q.line(x+d,y-r,x+d,y+r,BK,.21)
        q.line(x-r,y-d,x+r,y-d,BK,.21)
    q.text(x+25,y-2.7,'50 mm',8.7,BK,'Mono','C')
    q.text(x-2.8,y-25,'50 mm',8.7,BK,'Mono','C',rot=90)


def chart(q,g,x,y,w,h):
    q.text(x,y-6,'台面到中心的高度 Z    /    横向按弧长展开',10.4,BK,'Bold')
    q.text(x+w,y-6,'纵轴 0 至 60',9.1,T,'Cn','R')
    z=lambda s:y+h-h*s/60.
    u=lambda s:x+w*s/g.L
    q.rect(x,y,w,h,LG)
    for n in range(0,61,15):
        q.line(x,z(n),x+w,z(n),GR,.18)
        q.text(x-1.4,z(n)+1.,str(n),8.2,T,'Mono','R')
    cum=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(g.dense,axis=0),axis=1))]
    q.lines([(u(b),z(c))for b,c in zip(cum[::8],g.dense[::8,2])]+[(u(g.L),z(g.tip[2]))],R,.51)
    for s in g.seats:
        X=u(s.s)
        q.line(X,z(0),X,z(s.p[2]),L,.17)
        q.circle(X,z(s.p[2]),1.22,R)
        q.text(X,z(0)+5.,str(s.number),8.6,BK,'Mono','C')


def one_guide(q,g,i,record):
    n=i+16
    code=g.code
    hue=COL[i-1]
    bed_id=BED[i][0]
    start(q,'托架  /  '+code+'   '+bed_id+' 盘',code+'    '+g.key+'    /    '+NAMES_CN[g.key],
          '正投影按原寸绘制。看向承托台面，右为 +u，上为 −v。A 以夹口为零，B 为腕侧端点。高度 Z 从底板下表面起算。',n)
    q.band(13,38,182,'俯视    /    打印 100%','横纵各复核 50')
    plan(q,g,(105,154))
    calibrate(q,21,258)
    q.text(13,272,'A   K26',10.1,V,'Bold')
    q.text(47,272,'B   腕侧端点',10.1,R,'Bold')
    q.text(98,272,'数字为托号，细线为中心轨迹',9.9,T,maxw=95)
    q.band(204,38,103,'中心位置','mm')
    rows=[[s.number,fmt(s.s,2),*[fmt(j,2)for j in s.p]]for s in g.seats]
    h=min(11.5,153/(len(rows)+1))
    edge=q.tbl(204,49,[13,22,22,23,23],['号','弧长','X','Y','Z'],rows,
               h=h,size=9.5,font='Mono',align=(0,1,2,3,4),em=(0,4),pad=1.)
    if edge<183:
        q.text(204,edge+9,'实测异常点  ____________________________',9.7,T)
        if edge<160:q.text(204,edge+19,'表面压痕或翘起  ________________________',9.7,T)
    q.band(315,38,92,'名义试配','单路')
    image(q,g.key,315,49,92,68.15)
    d=record
    val=[('线管外径',fmt(g.r*2)),('A 至 B 自由段',fmt(g.L,3)),('托点数量',len(g.seats)),
         ('最小模型间隙',fmt(d['step_min_mm'],4)),('底板外框', ' × '.join(fmt(t,1) for t in d['box_mm'][:2])),
         ('总高',fmt(d['box_mm'][2],2))]
    for j,(label,value) in enumerate(val):
        y=126.+9*j
        q.text(315,y,label,10.2,T)
        q.text(407,y,value,10.6,hue,'Bold','R',46)
        q.line(315,y+2.3,407,y+2.3,GR,.18)
    q.rect(315,179,92,23,PB)
    if i<6:
        q.text(319,187,'气管插入量另按接头实测',10.1,BK,'Bold')
        ref(q,319,196,12,'   查全长预算',w=68)
    else:
        q.text(319,187,'整件备 5 m，不在这里剪断',10.1,BK,'Bold')
        ref(q,319,196,9,'   查成品端标',w=68)
    chart(q,g,211,222,196,43)


def a4(q,g,i):
    if q.num:q.c.showPage()
    q.num=i
    title=g.code+'    '+g.key+'    /    '+NAMES_CN[g.key]
    q.pages.append(title)
    tag='page'+str(i)
    q.c.bookmarkPage(tag);q.c.addOutlineEntry(title,tag)
    q.rect(12,10,28,13,R)
    q.text(26,19,'A350',18,WT,'Mono','C')
    q.text(45,18.5,title,15.2,BK,'Bold',maxw=112)
    q.text(198,18,g.code+'    1 : 1',12.6,R,'Mono','R')
    q.line(12,27,198,27,BK,.31)
    q.text(12,34,'A 对 K26 出口，B 对腕侧端点。数字为托号，图上方为 −v，右为 +u。',9.5,T)
    xy,p=plan(q,g,(105,146))
    calibrate(q,18,253)
    q.text(77,253,'核对横纵标距 50 mm，按实际大小打印。',9.8,BK,'Bold',maxw=120)
    q.line(12,259,198,259,BK,.26)
    q.text(12,266,'A 至 B 自由长 '+fmt(g.L,3)+' mm     /     单路对照，完整毛坯另查下料表。',10.1,BK,'Bold',maxw=174)
    q.text(12,274,'线管外径 '+fmt(g.r*2)+' mm    ·    中心高度与三维坐标见 FF%02d    ·    实物偏差须复核。'%(16+i),9.5,T)
    q.text(12,284,'A350    /    DRIVE 01    /    K26   ·   %s 盘'%BED[i][0],9.4,T,'Cn')
    q.text(198,284,'WG    %02d / 08'%i,10.3,R,'Mono','R')
    return xy,p


def mouth(q):
    start(q,'合束  /  K26','合束前先核出口方向',
          '从 +u 一侧看向夹口，右为 +d，上为 +v。图中数字对应 WG 后两位。色彩只作辨认，端标、线号及实际管色按接线表核实。',25)
    image(q,'Wrist',13,38,166,93.38)
    q.text(13,139,'单独的 K26 末段样件    /    41 实体',11.3,BK,'Bold')
    image(q,'Mouth',13,147,166,93.38)
    q.text(13,248,'K26 夹口与 L26 两半试衬',11.3,BK,'Bold')
    q.text(13,256,'STEP 在 assembly/Q1C/Bench/K26-Curved.step',9.8,T)
    q.text(13,266,'图中为试配样件，不和整机重复装入。',10.1,T)
    cx,cy,scale=247.,104.,5.7
    q.circle(cx,cy,9.90*scale,GR,BK,.32)
    q.circle(cx,cy,9.10*scale,WT,G,.4)
    q.circle(cx,cy,8.40*scale,'',T,.23)
    q.line(cx-60,cy,cx+60,cy,L,.18,(1,2))
    q.line(cx,cy-60,cx,cy+60,L,.18,(1,2))
    q.text(cx,40,'+v',10,R,'Mono','C')
    q.text(cx+60,cy-3,'+d',10,R,'Mono','C')
    rows=[]
    for i,k in enumerate(KEYS,1):
        g=route(k)
        d=g.inlet[2]-21
        v=89.-g.inlet[1]
        x=cx+d*scale
        y=cy-v*scale
        q.circle(x,y,g.r*scale,COL[i-1],WT,.21)
        q.text(x,y+1.64,f'{i:02d}',14.5,WT,'Mono','C')
        rows.append([f'{i:02d}',k,fmt(d,3),fmt(v,3)])
    q.tbl(313,49,[13,39,21,21],['号','线管','Δd','Δv'], rows,h=11.4,size=10.1,em=(0,),align=(0,2,3),pad=1.25)
    for i,k in enumerate(KEYS):
        y=49+(i+1)*11.4
        link(q,313,y,407,y+11.4,IDXS[k])
    q.text(313,160,'相对孔心，单位 mm',9.8,T)
    q.text(cx,169,'示意放大 5.7 倍',9.5,T,'Cn','C')
    q.band(186,178,221,'从托架移到夹口','按 H09 核工具通道')
    q.para(186,192,'孔心取 (u, d, v) = (0, 97, −89)。合孔 Ø19.8，图中内圈为 Ø16.8 设计束径，金圈为试衬的 Ø18.2 直孔。图示的是截面分配，未加入公差、包覆偏心或受压变形。',218,10.6,6.5,T,end=215)
    q.para(186,217,'装配阶段按 H09 临时直出 80。紧固件就位、工具退出后恢复各路正式的 10 直段。量清衬件、护套、线标、端头占用与退让空间，再核整束在真实姿态中的滑移、拉紧和擦碰。',218,10.6,6.5,T,end=236)
    q.notice(186,245,221,27,'保留实样记录',
             '分路托架只核几何。锁止、夹持、防坠、气密、通流和反复弯曲寿命仍需试验。未知状态不得进入通电或带载调试。',size=10.2)


def build():
    q=Sheet(BOOK,NAME,'FF')
    a=Kit()
    index(q)
    stock(q,a)
    seq=table(TRIAL/'Sequence.csv')
    for i,(lo,hi) in enumerate(RANGE):
        issue(q,a,3+i,lo,hi,seq)
    separate(q,a)
    budget(q,a,True)
    sample_scale(q,a)
    budget(q,a,False)
    witnesses(q,a,True)
    witnesses(q,a,False)
    bench(q)
    bed(q)
    data=json.loads((OUT/'Verification.json').read_bytes())
    sm=Sheet(SCALE,'A350    /    K26 单路试配原寸对照','WG',(210.,297.))
    for i,k in enumerate(KEYS,1):
        g=route(k)
        record=data['templates'][i-1]
        assert g.key==record['service'] and g.code==record['code']
        one_guide(q,g,i,record)
        a4(sm,g,i)
    mouth(q)
    sm.save()
    q.save()
    assert audit(SCALE,(210.,297.))==8 and audit(BOOK)==25


if __name__=='__main__':
    build()
