"""A4 YT1 assembly and test sheets. Projection of the installed cable in RFQ Y/v."""
import csv
import math
from pathlib import Path
import fitz
import numpy as np
from .paper import Sheet,ROOT,U,fmt,BK,T,L,R,G,B,V,GR,LG,PB,WR,WT,width,audit
from a350 import q26 as q
DOC=q.YT/'Wiring'
PDF=DOC/'A350-YT1.pdf'
DIMS=(210.,297.)
ICE='ECF4F9'
BLUSH='FBEDEE'
GOLD='855517'
MINT='E0F4EA'
INKS=dict(zip([*q.COLOR,'BK'],['FAF7EE','774424','0B795D','EDC44A','78828F','DC6A8E','1A64A3','B41D30','171F23']))


def read(name):
    with (DOC/(name+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f,strict=True))


PINS=read('Conductors')
MAP=read('M8')
RNG=read('Jackets')


def start(p,n,title,small,code):
    if p.num:p.c.showPage()
    assert n==p.num+1
    p.num=n;p.pages.append(title)
    p.c.bookmarkPage('w'+str(n))
    p.c.addOutlineEntry(title,'w'+str(n))
    p.rect(12,10,24,11.3,R)
    p.text(24,17.95,'YT1',15,WT,'Mono','C')
    p.text(40,18.2,title,15.5,BK,'Bold',maxw=112)
    p.text(198,17.7,'Q26  /  '+code,10.,B,'Mono','R',42)
    p.line(12,25.4,198,25.4,BK,.3)
    p.text(12,32.2,small,10.2,T,maxw=186)
    p.line(12,272,198,272,BK,.28)
    for j,label in enumerate(['板端','柜端','走线','压接','板','线','插合','吸具'],1):
        x=12+(j-1)*17.7
        p.rect(x,276,16.8,7.6,BK if j==n else LG)
        p.text(x+8.4,281.3,label,9.4,WT if n==j else B,'Bold','C')
        p.c.linkRect('','w'+str(j),(x*U,13.4*U,(x+16.8)*U,21.*U),relative=0,thickness=0)
    p.text(198,281.4,'A350   /   %02d'%n,11,R,'Mono','R')


def chip(p,x,y,s,r=2.2):
    p.circle(x,y,r,INKS[s],T,.16)


def label(p,x,y,s,c=B):
    p.text(x,y,s,10.,c,'Bold')


def first(p):
    start(p,1,'夹爪分线板与线壳方向','从元件面看，8 针 J1 在上。板长 34，宽 30，厚 1.60。插针 1 均为方焊盘。','J1 - J3')
    # Show the end of each conductor next to its actual pad. Top.png is
    # the registered, unmirrored Gerber view. Left/right reverse on solder face.
    x0=12.;y0=53.5;w=102.
    x,y,b,h=p.img(q.YT/'Documents/Top.png',x0,y0,w,90.)
    assert abs(b-102.)<.05 and abs(h-90.)<.05
    for host,yy,d in [(1,8.2,-1),(2,21.8,1),(3,21.8,1)]:
        for r in [f for f in PINS if f['pad'].startswith('J'+str(host)+'.')]:
            a=x+(17+float(r['pad_u']))*3
            t=y+yy*3
            col=r['color']
            p.line(a,t+2.8*d,a,t+27.7*d,WT,1.31)
            p.line(a,t+2.8*d,a,t+27.7*d,BK,.95)
            p.line(a,t+2.8*d,a,t+27.7*d,INKS[col],.63)
            chip(p,a,t+28.7*d,col,2.2)
            p.text(a,t+34.*d+1.,r['pad'][-1],9.8,BK,'Mono','C')
    p.text(89.4,153.9,'4',9.8,R,'Mono','C')
    p.line(89.4,121.5,89.4,143.5,WT,.36,(1.,1.))
    p.line(89.4,143.5,89.4,147.4,R,.3,(1.,1.))
    p.circle(89.4,148.,2.,WT,R,.26)
    p.text(12,45.7,'J1',11.4,R,'Mono')
    p.text(114,45.5,'P1',11,B,'Mono','R')
    label(p,12,156.5,'闭爪')
    label(p,114-10.,156.5,'张爪')
    p.band(120,40,78,'P1    /    主线 ET',color=B)
    for i,r in enumerate(MAP):
        h=55.+i*8.2
        p.text(120,h,r['pin'],10.8,BK,'Mono')
        chip(p,128,h-1.2,r['color'])
        p.text(133,h,r['zh']+'  '+r['color'],9.8,T,'Cn')
        p.text(152,h,r['T1_net'],10.2,R if i in (4,7)else BK,'Mono')
        p.text(198,h,r['T1_also'],9.5,T,'Cn','R',29)
    p.notice(120,122,78,34,'第 3 脚也要压端子','它到 J1.3 后单独隔离。柜端经许可可送电。J1.4 单独隔离，不得与 3 连通。',co=R,bg=WR,size=9.7)
    p.band(12,164,186,'P2 靠左接闭爪，P3 靠右接张爪','按位号，不靠线色猜方向',B)
    p.tbl(12,175,[27,27,33,33,33,33],'位置 线壳 针1 针2 针3 针4'.split(),
         [['J2 / P2','3 位','蓝   TS0','黑   CLOSE','棕   TS24','无此针'],
          ['J3 / P3','4 位','蓝   TS0','黑   OPEN','棕   TS24','位空，无端子']],h=9.2,size=10.,em=(0,3))
    p.img(q.YT/'Documents/Bottom.png',12,210,63,55.6)
    p.text(82,215.2,'翻看焊接面',11.5,BK,'Bold')
    p.para(82,223,'沿左右方向翻板。焊接面朝上时，J1 从左到右为 1 至 8，下面左侧是 J3，右侧是 J2。',115,10.1,5.8,end=235)
    p.para(82,241,'先核对六个塑胶定位柱，再放平三个卧式直插座。插口朝板外。先焊两端，复核贴平与插合，再焊其余引脚。',115,10.1,5.8,end=254)
    p.text(82,263,'断开全部外线和电源，再按第 5 页查板。',10.15,R,'Bold')


def cabinet(p):
    start(p,2,'从工具端追到控制盒','MT 为腕端。MT1、MT2 为两种工具尾插。模块按针号直通，M8 插合面和焊接面左右会反转。','EM   /   ET')
    p.band(12,40,186,'8 芯 M8 A 型   /   与柜端线号核对','按壳体孔号，表格不表示空间位置',B)
    rows=[]
    for v in MAP:
        rows.append([v['pin'],v['zh']+' '+v['color'],v['line'],v['handoff'],v['inside'],v['source'],
                     ['供 T1 码','IN3','供 T2 码','IN4','开关 +','IN5','IN7','0VF'][int(v['pin'])-1]])
    p.tbl(12,51,[17,22,24,29,29,34,31],'针 芯色 腕侧线号 端子 内侧线号 柜内端 用途'.split(),rows,h=9.2,size=10.2,em=(0,6))
    p.notice(12,140,186,22,'红线 8 为 0VF，灰线 5 才接开关正电源','白 1、绿 3、灰 5 在柜内由 BT 分配。不得在工具侧并接这三针。电缆芯色以实物与逐针测量为准。',size=9.9)
    p.band(12,170,186,'仅一处编码   /   两件互斥','定位开关和锁紧反馈另有回路',V)
    for j,(k,a,b,tx)in enumerate([('T1',1,2,'YT1 上的 J1.1 与 J1.2 相连。ET 裸线不得另短接。'),
                                  ('T2',3,4,'密封尾插内 3 与 4 相连。其余六针各自绝缘。')]):
        y=188+j*26.
        p.text(12,y+4.2,k,11.5,R,'Mono')
        p.line(28+(a-1)*8.5,y-2.,28+(b-1)*8.5,y-2.,R,.9)
        for i in range(1,9):
            x=28+(i-1)*8.5
            c=R if i in (a,b)else L
            p.circle(x,y-2.,2.7,WT,c,.35)
            p.text(x,y+5.9,str(i),9.9,c if c==R else T,'Mono','C')
        p.para(98,y-1.,tx,100,10.,5.9,BK,'Bold',y+7.)
    p.line(12,226,198,226,L,.2)
    p.para(12,233,'T1 的 ET 一端为 Phoenix Contact 1404178 成品公头，另一端为 8 位 JST 线壳。T2 为定制无源尾插，安装后外露最大参考包络 Ø14 × 34，含锁套。两者均须核对销位和退插空间。',186,10.,5.75,end=248)
    p.para(12,255,'本表只用于追线。第 5 至 8 页只允许检查独立拆下的无源散件。禁止连接电源、开关、FIO、驱动或腕端模块测量。工具编码不能代替机械锁紧确认。',186,10.,5.75,R,'Bold',267)


def projections(element):
    """Use the exact three-point arc and endpoints in the Y/v plane."""
    out=[]
    for r in read('Stations'):
        if r['element']!=element:continue
        a,b=[np.array([float(r['y'+n]),float(r['v'+n])])for n in ('0','1')]
        if not out:out.append(a)
        assert np.linalg.norm(out[-1]-a)<.00001
        if r['type']=='arc3':
            m=np.array([float(r['ym']),float(r['vm'])])
            u=np.array([m-a,b-a])
            center=np.linalg.solve(u,(u*u).sum(axis=1)/2)+a
            R=np.linalg.norm(a-center)
            assert abs(R-float(r['R_mm']))<.001
            angles=np.unwrap([math.atan2(*(z-center)[::-1])for z in (a,m,b)])
            assert min(angles[0],angles[2])<angles[1]<max(angles[0],angles[2])
            seq=np.linspace(angles[0],angles[-1],101)[1:-1]
            out.extend(center+R*np.array([np.cos(seq),np.sin(seq)]).T)
        out.append(b)
    xy=np.array(out)
    target=float(next(r for r in RNG if r['loom']==element)['geometry_mm'])
    assert abs(target-np.linalg.norm(np.diff(xy,axis=0),axis=1).sum())<.004
    return xy


def side(p):
    start(p,3,'护套成形纸样   /   侧视 1 比 1','沿 −u 看，Y 向右，v 向上。三条线不在同一平面。选实际大小打印，两条标尺都应长 100 mm。','A4   /   1-1')
    a,b=20.,40.
    def proj(y,v):return np.array([a+y,b-v])
    def rect(y0,y1,v0,v1,c=PB):
        p.rect(*proj(y0,v1),y1-y0,v1-v0,c,T,.18)
    # PCB, the three headers as projected side envelopes and a reserved M8 nose.
    rect(153.65,155.25,-79.5,-49.5,R)
    rect(155.25,162.95,-79.5,-67.8,WR)
    rect(155.25,162.95,-61.2,-49.5,WR)
    rect(42.5,54.5,-108.9,-69.9,PB)
    p.text(69.8,129.4,'M8',9.5,BK,'Mono','C',0,90)
    p.text(170,106.5,'YT1',9.5,BK,'Mono','C',0,90)
    p.text(179,114.3,'J1',8.7,R,'Mono','C')
    p.text(179,97.2,'2/3',8.7,R,'Mono','C')
    p.text(35,49,'从传感器出线点起算',9.9,B,'Bold')
    p.line(35,52.5,106.4,52.5,B,.22)
    p.line(106.4,52.5,106.4,57.4,B,.22)
    p.text(35,65.6,'DSC   闭爪侧    u −5.8',9.5,V,'Bold')
    p.text(35,73.5,'DSO   张爪侧    u +5.8',9.5,B,'Bold')
    p.text(35,86,'中线 R18',10.5,BK,'Bold')
    p.text(35,94,'参考下限 R17',9.6,T)
    for k,c,od in [('ET',R,5.1),('DSC',V,2.6),('DSO',B,2.6)]:
        xy=projections(k)
        arr=[proj(*z)for z in xy]
        if k!='DSO':
            p.lines(arr,GR,od)
        p.lines(arr,c,.46,False,'',(1.32,.71)if k=='DSO'else())
        for x,y in (arr[0],arr[-1]):
            p.circle(x,y,.91,WT,c,.3)
    for y,v in [(76.5,-114.),(130.5,-108.)]:
        x,z=proj(y,v)
        p.line(x-1.6,z,x+1.6,z,R,.15)
        p.line(x,z-1.6,x,z+1.6,R,.15)
    p.text(122,127,'ET    /    R28 固定弯',10.7,R,'Bold','C')
    p.text(122,136,'护套到分芯口  158.897',10.1,T,'Cn','C')
    p.text(122,144,'Q26H 与 Q26K 合壳固定',9.7,BK,'Cn','C')
    p.text(124,173,'u = 0',9.,R,'Mono','C')
    p.text(37,105,'锁套与出线点待复测',9.6,T)
    p.text(184.,86.,'分芯',8.9,B,'Bold')
    p.text(184.,139.,'分芯',8.9,R,'Bold')
    for i in range(101):
        w=2.66 if i%10==0 else 1.65 if i%5==0 else .75
        p.line(15.,65+i,15.+w,65+i,B,.16)
        p.line(43+i,196.,43+i,196.-w,B,.16)
    p.line(15,65,15,165,B,.22)
    p.text(16,61,'100',9.5,B,'Mono','C')
    p.text(16,171,'mm',9.5,B,'Mono','C')
    p.line(43,196,143,196,B,.22)
    p.text(148,196.8,'100 mm',10,B,'Mono')
    p.tbl(12,203,[25,40,37,46,38],['段','护套外径','净长','设计 R','参考 R'],
          [[z['loom'],z['OD_nom_mm'],fmt(float(z['geometry_mm'])),z['R_design_mm'],z['R_reference_mm']]for z in RNG],h=8.1,size=10.,em=(0,))
    p.notice(12,242,186,25,'仅供外形粗核。不可按图剪线。','弧形中线不含端子、分芯和压接余量。ET 使用固定装法，退出时两头一起承托。若护套在弯壳两端或运动中反复弯曲，立即退回重选。R28 不能用于动态弯折。',size=9.95)


def terminate(p):
    start(p,4,'分芯、压接与首件记录','P1、P2、P3 分别用 PAP-08V-S、PAP-03V-S、PAP-04V-S。JST PA 2.00 mm，SPHD-002T-P0.5 共 14 只。','P1  P2  P3')
    p.band(12,39.7,186,'按线壳孔号入位','净长均至壳体背面，单位 mm',B)
    lines=[[r['core'],r['source'],r['zh']+' '+r['color'],r['housing'],r['net'],
            '%.2f'%float(r['fan_mm']),'%.2f'%float(r['geometry_mm']),'']for r in PINS]
    p.tbl(12,50,[24,23,22,21,22,21,24,29],['分芯','芯线标识','线色','线壳','网络','分芯长','总净长','实配记录'],lines,
          h=8.1,size=9.85,em=(3,))
    for i,r in enumerate(PINS):chip(p,75.,62.1+8.1*i,r['color'],1.66)
    p.text(12,179.5,'T1-C 与 T1-O 的 .1、.3、.4 沿用线图功能号。实物为三芯引线。第 3 页和本表只给几何净长。',9.65,T,maxw=186)
    p.notice(12,186,186,26,'先试片，后定长','按实际接线端子压接规范选择剥皮和压模。确认铜丝、绝缘压接高度、抽检拉力和卡扣保持，再记录每芯的实裁尺寸。保留插拔余量，护套不能把拉力传到针脚。',size=9.9)
    for i,labels in enumerate((('样件号','压模与工位','端子批次'),('芯线批次','剥皮与压高记录','拉力报告号'),('外壳插合','卡扣与应变','检验与日期'))):
        for j,k in enumerate(labels):
            x=12+63.3*j;y=221+i*16.6
            p.text(x,y,k,9.6,B,'Bold')
            p.line(x,y+8.7,x+58.3,y+8.7,L,.24)


def grid(p,i,stage):
    nets=q.graph(stage)
    touch=q.pairs(stage)
    tags=list(nets)
    n=len(tags)
    test,=[u for u in ('board','cable','joined','t2')if u==stage]
    start(p,5+i,['单板检查','ET 主线检查','ET 与 YT1 插合检查','T2 编码尾插检查'][i],
          q.STAGES[stage]+'。只测无源散件，断开全部电源和电子设备。',test.upper())
    p.text(12,42.8,f'{len(touch)} 对      应通 {sum(touch.values())}      应断 {len(touch)-sum(touch.values())}',11,BK,'Bold')
    p.text(198,42.8,test+'.csv',10.3,B,'Mono','R')
    dx=min(18.,166./n)
    dy=min(13.,142./n)
    top=61.;left=31.
    grid_end=left+n*dx
    p.rect(left,top,n*dx,n*dy,LG)
    for j,k in enumerate(tags):
        x=left+dx*(j+.5)
        y=top+dy*(j+.5)
        p.text(x,top-2.7,k,8.9 if n>10 else 10.,B,'Mono','C',dx-.3)
        p.text(left-2.,y+1.2,k,10.1,T,'Mono','R',16)
        p.rect(x-dx/2,y-dy/2,dx,dy,GR)
        for b in range(j+1,n):
            v=tags[b]
            closed=touch[k,v]
            pos=left+dx*b
            p.rect(pos,y-dy/2,dx,dy,MINT if closed else WT,L,.18)
            p.text(pos+dx*.5,y+1.15,'通'if closed else '·',10.7 if closed else 14.8,V if closed else T,'Bold','C')
    p.line(12,top-9.,grid_end,top-9.,L,.22)
    p.line(12,top+n*dy,grid_end,top+n*dy,L,.22)
    # Labels on the empty side of the triangle never intersect a test cell.
    last=top+n*dy
    p.text(left+3,last-24,'通    应接通',10.3,V,'Bold')
    p.text(left+3,last-16,'·      应断开',10.3,T,'Bold')
    p.text(left+3,last-7,'灰格略过',9.55,T)
    if stage=='t2':
        p.notice(12,174,186,26,'只有 MT2.3 与 MT2.4 互通','MT2.1、MT2.2、MT2.5 至 MT2.8 各自绝缘。不要插到夹爪分线板。封装前和封装后用不同样件记录号复测并保留关联。',co=R,bg=WR,size=10.)
    p.text(12,211.1,['J1.3、J1.4、J3.4 各自悬空。J1.1 与 J1.2 在板上连接。','ET 应逐芯直通，芯间全断。P1 接上 J1 后会改变 1 和 2 的关系。',
            '先分别做第 5、6 页。只做本页无法区分已在板上相连的两根芯线。','此页只对无源尾插有效。未指示插头空间方向。'][i],10.,R,'Bold',maxw=186)
    p.para(12,220,'点号表示断路。按上三角逐对填写另附 CSV，保留误差。项目初筛为通路测值加误差不大于 2 Ω，断路测值减误差不小于 1 MΩ。使用合适的对插治具，禁止粗探针撑开端子。',186,9.85,5.7,T,end=234)
    p.text(12,243,'本页列出预期关系。实际结果以另附原始记录为准。',10.,BK,'Bold')
    for j,k in enumerate(('样件号','仪表号','记录文件号','检验与日期')):
        x=12+j*47.4
        p.text(x,253,k,9.45,B,'Bold')
        p.line(x,263,x+43.,263,L,.24)


def run():
    p=Sheet(PDF,'Q26 夹爪分线与无源检测','YT1',DIMS)
    first(p);cabinet(p);side(p);terminate(p)
    for i,k in enumerate(q.STAGES):grid(p,i,k)
    p.save()
    assert audit(PDF,DIMS)==8
    with fitz.open(PDF)as doc:
        assert len(doc.get_toc())==8
        for j,page in enumerate(doc):
            assert {int(l['page'])-1 if isinstance(l['page'],str)else l['page']for l in page.get_links()}==set(range(8))
            if j>3:
                s=page.get_text()
                stage=list(q.STAGES)[j-4]
                assert stage+'.csv'in s
                # Exact quantities, excluding the key printed over the lower triangle.
                marks=[t[4]for t in page.get_text('words')if 60<t[1]/U<204 and t[0]/U>=31]
                assert sum(t=='通'for t in marks)==sum(q.pairs(stage).values())+1
                assert sum(t=='·'for t in marks)==len(q.pairs(stage))-sum(q.pairs(stage).values())+1
        edges=[r for d in doc[2].get_drawings()for r in d['items']if r[0]=='l'and abs(abs(r[1]-r[2])/U-100)<.001]
        assert len(edges)>=2
    print('YT1 / 358 cells, navigation and print scales')


if __name__=='__main__':run()
