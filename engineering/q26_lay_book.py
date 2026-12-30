"""A4 1:1 overlay and stationing workbook. Unit mm."""
import json,math,hashlib
import fitz
import numpy as np
from .q26_lay import DIR,REF,NUMS,NAMES,read,at
from .q26_trough import nominal
from .paper import Sheet,fmt,U,BK,T,B,V,R,G,L,PB,LG,WT,audit
DIMS=(297.,210.)
OUT=DIR/'A350-Q26-P0.pdf'
ICE='E8F2F7';MINT='E2F4ED';PINK='F8E9EB';GOLD='83591D';GRAY='6C7A82'
NAV=['下沉','回升','平截面','斜截面','打点','端点','托座','记录']
M=read('Layout/Marks')
P=read('Layout/Planes')
RA=read('Layout/Radius')
X=dict(zip(NAMES,[v-424 for v in REF]))
assert len(P)==282 and len(M)==len(RA)==22


def page(p,n,title,sub):
    if p.num:p.c.showPage()
    assert n==p.num+1
    p.num=n;p.pages.append(title)
    p.c.bookmarkPage('q'+str(n))
    p.c.addOutlineEntry(title,'q'+str(n))
    p.rect(12,10,23,10,R)
    p.text(23.5,17.25,'P0',15,WT,'Mono','C')
    p.text(40,17.35,title,16,BK,'Bold',maxw=183)
    p.text(285,17.1,'A350   /   C6     +     Q26.1',10,B,'Mono','R')
    p.line(12,24,285,24,BK,.32)
    p.text(12,31.15,sub,10.4,T,maxw=273)
    p.line(12,186,285,186,BK,.3)
    p.text(285,196.3,f'P0     {n:02d}  /  08',10.5,BK,'Mono','R')
    for k,name in enumerate(NAV,1):
        x=12+27*(k-1)
        p.rect(x,190,25.8,8,R if k==n else LG)
        p.text(x+12.9,195.58,f'{k:02d}  '+name,9.7,WT if k==n else B,'Bold','C')
        p.c.linkRect('',f'q{k}',(x*U,12*U,(x+25.8)*U,20*U),relative=0,thickness=0)


def note(p,x,y,w,head,items,color=B):
    p.rect(x,y,w,7.7,color)
    p.text(x+3,y+5.55,head,10.05,WT,'Bold',maxw=w-6)
    for j,s in enumerate(items):
        p.text(x+2.5,y+14.6+6.2*j,s,9.65,T,maxw=w-5)


def scale(p,x,y,w):
    p.line(x,y,x+w,y,BK,.29)
    for i in range(0,w+1,5):
        h=4 if i%50==0 else 2.8 if i%10==0 else 1.6
        p.line(x+i,y-h,x+i,y+.55,BK,.2)
        if i%50==0:p.text(x+i,y+5,str(i),8.6,BK,'Mono','C')
    p.text(x+w/2,y-4.8,'X   /   '+str(w)+' mm',9,BK,'Mono','C')


def profile(p,n):
    if n==1:
        page(p,n,'P0 低位主束    /    入口至回升末端',
            'A4 横向原大打印，选择实际大小。沿 −Y 侧观察，+X 向右，+Z 向上。先量 X 向 100 和 Z 向 50，再对齐台面与 O 点。')
        x0,x1=-424.,-162.
        origin=16.-x0
        keys='OABCDEFG'
    else:
        page(p,n,'P0 低位主束    /    第二张搭接样板',
            '用第 1 页和第 2 页的 E、G 两个十字中心对准，搭接 89。H 以后的 C01 分接及 I 以后的第一轴动力线改看 Y11 图册。')
        x0,x1=-251.,0.
        origin=23.-x0
        keys='EFGHIJ'
    bottom=127.
    xs=np.linspace(x0,x1,int((x1-x0)*5+1))
    z,k,_=nominal(xs)
    cs=1./np.hypot(1.,k)
    upper=list(zip(origin+xs-k*cs*11.5,bottom-z-cs*11.5))
    lower=list(zip(origin+xs+k*cs*11.5,bottom-z+cs*11.5))
    p.lines(upper+lower[::-1],B,.22,True,ICE)
    if n==1:
        xx=origin-309.
        p.rect(xx,bottom-34.5,30.,3.5,PINK,R,.25)
        p.rect(xx,bottom-6.,30.,5.2,'E0E6E9',BK,.25)
        p.line(xx,bottom-18.5,xx+30.,bottom-18.5,R,.27)
        p.text(xx+15,88.7,'Q26M   /   30',9,R,'Mono','C')
        p.text(xx+15,134.4,'Q26L',9,BK,'Mono','C')
    for j in (0,18.5,56.):
        p.line(12,bottom-j,285,bottom-j,GRAY,.18,(2,1.5)if j else ())
    p.lines(list(zip(origin+xs,bottom-z)),R,.32)
    for key in keys:
        x=X[key];dx=x+origin
        zz,sl,_=nominal(np.array([x]))[:,0]
        yy=bottom-zz
        m=14./math.hypot(1.,sl)
        p.line(dx-sl*m,yy-m,dx+sl*m,yy+m,V,.21,(1,1))
        p.line(dx,yy-2.,dx,yy+2.,BK,.24)
        p.line(dx-2.,yy,dx+2.,yy,BK,.24)
        p.circle(dx,yy,1.,'',BK,.18)
        p.line(dx,51.,dx,yy-3.,GRAY,.185,(1.1,1.1))
        p.circle(dx,40.35,3.65,BK)
        p.text(dx,41.7,key,10.7,WT,'Mono','C')
        p.text(dx,49.,fmt(x),9,BK,'Mono','C')
    p.text(284,134.3,'W01   /   Z 0',9,GRAY,'Mono','R')
    if n==1:
        p.text(132,66.2,'入口与出口 Z 56',9.6,B,'Bold','C')
        p.text(171,116.0,'Z 18.50',9,B,'Mono','C')
        p.text(15,134.4,'X = -424',9,B,'Mono')
        scale(p,18,153,100)
        p.text(16,169,'红线为共用中线，蓝带按半径 11.50 画。',9.7,BK,'Bold')
        p.text(16,176.2,'单根打点要按第 5 页从 O 沿本线量。',9.7,T)
        note(p,137,142,148,'先看净空，再排管线',[
            '入口 O 至 A 保持原高。A 至 C 下沉 37.50，C 至 E 平放，D 对准线托中心。',
            'E 至 G 回升。线盖前后端在 X −309 和 −279。按第 7 页复核端部倒圆。',
            '样板是几何对照。只在无能量、无压的散件上比对，不能用纸样定加工尺寸。'])
    else:
        p.text(148,97,'上下间隔 23.00。请勿照此把外径压至 23。',9.7,B,'Bold','C')
        p.text(122,117.8,'蓝带代表允许布置的截面范围',9.6,B,'Bold','C')
        p.text(21,134.4,'E     +     G',9,B,'Mono')
        scale(p,18,153,100)
        p.text(16,169,'H、I、J 是三种结束截面。',9.7,BK,'Bold')
        p.text(16,176.2,'接到对应端点后停止读本表。',9.7,T)
        note(p,137,142,148,'从左边工具座到固定分支',[
            'H    X −74，C01-A 双绞对由此分出。进入 Y11 的 H、L 芯另计引线。',
            'I     X −54，AX-01 与 AX-02 各自引向 M1。保留原线号和供电极性。',
            'J     X 0，另外 19 路进入 P1。C01-B 从接续处加入。P1 合计 20 路。'])
    xx=14. if n==2 else 284.
    y=71
    p.line(xx,y,xx,y+50,BK,.28)
    for j in range(0,51,5):
        a=2.4 if j in (0,50)else 1.25
        p.line(xx-a,y+j,xx+.45,y+j,BK,.26)
    p.text(xx-1.8 if n==1 else xx+3.5,y+25,'50',8.7,BK,'Mono','C',rot=90)


def color(n):return V if n<=5 else R if n<=17 else GOLD if n<=20 else B


def section(p,x,y,code,scale=3.25):
    rings=[r for r in P if r['section']==code]
    p.text(x,41.2,'%s     X %s     /     Z %s'%(code,fmt(X[code]),fmt(float(rings[0]['ref_z']))),10.4,BK,'Mono','C')
    dr=11.50*scale
    p.circle(x,y,dr,LG,GRAY,.29)
    p.line(x-dr-2,y,x+dr+2,y,'9CA8A9',.19,(1,1))
    p.line(x,y-dr-2,x,y+dr+2,'9CA8A9',.19,(1,1))
    for r in rings:
        n=int(r['no']);rad=float(r['OD_mm'])*scale*.5
        u=x+float(r['delta_Y'])*scale
        v=y-float(r['delta_U'])*scale
        p.circle(u,v,rad,color(n))
        p.text(u,v+1.15,f'{n:02d}',9.6,WT,'Mono','C',maxw=rad*1.75)
    p.text(x,129.6,'+Y   >        U ^     /     '+fmt(float(rings[0]['incline_deg']))+' deg',9.4,B,'Mono','C')
    x1=x-27.
    p.circle(x1,150.6,11.5,WT,GRAY,.16)
    for r in rings:
        n=int(r['no'])
        p.circle(x1+float(r['delta_Y']),150.6-float(r['delta_U']),float(r['OD_mm'])/2,color(n))
    p.text(x-11,147.9,'左图 1∶1',9.6,T,'Bold')
    p.text(x-11,155.2,'上图 3.25∶1',9.6,T)


def sections(p,n,names):
    page(p,n,'线序截面    /    '+('入口、托座和出口'if n==3 else'下坡、上坡与第一处分路'),
        '站在机械臂一侧朝来线方向看。右为 +Y，上为局部法向 U。斜坡按截面法线看。圆表示来料外径上限和中心位置，实际斜穿投影有差异。')
    for x,k in zip((57.,148.5,240.),names):section(p,x,86.5,k)
    for x,n,label in [(12,1,'01 AH5     02 AHLOCK     03 AHUNLOCK     04 AH3     05 AH4'),
                       (132,6,'06–17     AX-01 至 AX-12，号码顺排'),
                       (212,18,'18 SL7     19 SL8     20 EM')]:
        p.rect(x,168,3.5,3.5,color(n))
        p.text(x+5.6,171.25,label,9.3,BK,'Bold',maxw=112 if x<100 else 69 if x<200 else 66)
    p.rect(12,176,3.5,3.5,color(21));p.text(17.6,179.25,'21 C01-A     22 C02-A',9.3,BK,'Bold')
    p.text(77,179.3,'21 到 H 截止。工作台下穿板和台面上的固定段使用不同视向。中心位置见 Planes.csv。',9.45,T)


def marks(p,n):
    if n==5:
        page(p,n,'按本线长度打点    /    O 点起算',
             '各行是本线从 O 截面累计的弧长，单位 mm。先给 22 路分别做零位标记。放松线束再量，每一列都从同一起点量，不能逐列相加。')
        names='ABCLDREFG'
        h=['序','线号','外径上限','起坡 A','中坡 B','落平 C','托入口 L','托中 D','托出口 R','回升 E','中坡 F','回平 G']
        widths=[11,26,20,21,21,23,25,26,25,25,25,25]
        rows=[[f"{int(r['no']):02d}",r['line'],r['OD_mm'],*[f'{float(r[j]):.2f}'for j in names]]for r in M]
        em=(1,7)
        message='L 和 R 对应线托两端。A 至 G 各处的零位、视向和高度见第 1 页。数值显示至 0.01 便于查表，不表示加工公差或真人打点精度。'
    else:
        page(p,n,'本段终点    /    曲率与预裁',
            'H、I、J 分别截止于 X −74、−54、0。参照第 2 页。曲率半径下界只覆盖 O 到本段终点。备料键对应整条线路，分路时还要按图另留引线。')
        h=['序','线号','备料键','终点','O 起累计','增加量','弯曲半径下界','筛选假设','名义径向余量','实物复核']
        widths=[12,28,30,18,27,27,35,29,39,28]
        runs={at(r['wire']):r for r in read('Runs')}
        rows=[]
        for r,t in zip(M,RA):
            k=r['line']
            j=next(j for j in 'JIH'if r[j])
            rows.append([f"{int(r['no']):02d}",k,r['cut'],j,f'{float(r[j]):.2f}',
                         f"{float(runs[k]['growth_mm']):.2f}",f"{math.floor(float(t['curve_mm'])*100)/100:.2f}",
                         t['assumed_static_mm'],f"{math.floor(float(t['edge_mm'])*1000)/1000:.3f}",''])
        em=(1,3)
        message='假设值须换成真实供方的最小固定弯曲半径。径向余量为外径取上限时距 R11.50 边界的下界，尚未扣包覆和定位误差。'
    assert sum(widths)==273
    p.tbl(12,37,widths,h,rows,h=5.88,head_h=8.5,size=9.2,font='Mono',em=em,align=set(range(len(h))),pad=1.5)
    p.text(12,181,message,9.6,B,'Bold',maxw=273)


def seat(p):
    page(p,7,'Q26L 和 Q26M    /    一对配镗',
       '上方俯视，+X 向右，+Y 向上。下图用于装配找孔。加工参照 Q26 主册第 17、18 页和实际单件图。所有定位坐标都用 W01 基准。')
    ox=54.;oy=111.;r=1.50
    p.rect(ox-r*11.5,oy-r*42.5,77*r,26.5*r,'D0DCE1',BK,.33,6.5*r)
    p.rect(ox-r*15,oy-r*22,30*r,44*r,PINK,R,.35,2.5*r)
    p.rect(ox-r*15,oy-r*12.5,30*r,25*r,ICE)
    for d in (-12.5,12.5):
        p.line(ox-26,oy+r*d,ox+26,oy+r*d,B,.25,(1,1))
    p.line(15,oy,146,oy,B,.24,(2,1))
    p.line(ox,41,ox,151,GRAY,.25,(2,1))
    for j,v in enumerate(read('Bolts')):
        x=ox+(float(v['X'])+294)*r;y=oy-(float(v['Y'])+117)*r
        a=4.25 if j<2 else 3.25
        p.circle(x,y,a*r,WT,BK,.32)
        p.text(x,y+1.2,'B'+str(j+1)if j<2 else 'M'+str(j-1),9.5,BK,'Mono','C')
    p.text(96,60.5,'64',10,BK,'Mono','C')
    p.text(109,76,'D01   /   Y -81',9.9,BK,'Mono','C')
    p.text(55,104.5,'P0    Ø25',10.3,B,'Bold','C')
    p.text(90,106.5,'X  -294          Y  -117',9.6,BK,'Mono')
    p.text(86,138.5,'M1–M4 为本页孔序。',9.4,GRAY)
    p.text(86,145,'请勿与关节编号混用。',9.4,GRAY)
    p.text(21,156,'孔位示意   /   1.5∶1',9.7,GRAY,'Bold')
    note(p,156,40,129,'B1 和 B2   /   下托与 D01 共用两孔',[
        'W01 上 X −299 和 −235，Y 同为 −81。下托搭在 D01 上。',
        '这两处换 M5×25，夹持 16，名义伸入 9。另两颗保持 M5×16。',
        '下托底部与台面名义留 0.80。整座不得因搭耳翘起。'])
    note(p,156,83,129,'M1 至 M4   /   线盖与线托',[
        'X −303、−285，Y −134.5、−99.5。Q26M 朝上。',
        'M3×20，夹持 12.50，名义伸入 7.50。按对角顺序检查贴合。',
        '合镗孔 Ø25，中心高 18.50，端部 R0.50，槽面抛光去毛刺。'],R)
    note(p,156,126,129,'试配时观察',[
        '先核下托定位，再按第 3 页 D 截面排线。外皮、气管与分缝分开。',
        '无压合盖，确认接合面自行贴合。不要靠拧紧螺钉把线束挤进槽。',
        '实测合孔、错边和包覆，复核气管无压扁，线缆没有白痕、擦伤。'],V)
    p.text(12,173,'检查顺序    断开全部能源并独立承托     /     清洁、合孔与基面     /     低位试排     /     抽检滑移与两端余量',10.1,BK,'Bold')
    p.text(12,180.3,'左侧低位线束靠近工具检修空间。测量及检查前先用独立工装支撑工具和可动部件。严禁带压拆盖。',9.7,T)


def record(p):
    page(p,8,'首件记录    /    低位穿槽',
        '本页记录定位和包覆。各线的读数及误差另填 fit-loom 的全束表。首次换料、改变走向、维修或更改测量方法后重新记录，保留原件。')
    p.text(12,41,'样件号                                      量具编号                                     图号与批次                                        检测人                                日期',10.4,BK,'Bold')
    p.line(12,49,285,49,L,.3)
    rows=[
        ['水平尺实际长度','100.00','纸样第 1、2 页分别量',''],
        ['竖直尺实际长度','50.00','与水平尺独立复核',''],
        ['E 与 G 两点线位','X 差 89.00','两点套准后再核曲线',''],
        ['D 位轴线与台面的关系','高 18.50','X −294，Y −117，核两个端面',''],
        ['合孔有效内接直径下界','25.00','扣除错边、毛刺、椭圆和量测误差',''],
        ['轴线 YZ 偏差上界','按实物','计入全长倾斜与基准误差',''],
        ['左右端 X 偏差上界','按实物','两端取较大值，计入量测误差',''],
        ['低位段最大外包层','按实物','径向单边。叠层和搭接处取最大值',''],
        ['全束最低点离台面','按实物','含管线实际下垂和支座误差',''],
        ['装配与分缝状态','贴合','无压扁、磨痕、扭转、夹入分缝','']]
    p.tbl(12,55,[66,45,91,71],['项目','名义参考 / mm','测量方法','实测范围或证据'],rows,h=8.1,head_h=8.6,size=9.6,em=(0,))
    p.text(12,153.6,'python -m a350 fit-loom --q26 --blank records/Low.json',10.1,B,'Mono')
    p.text(12,161.3,'python -m a350 fit-tap --q26 --blank records/Y11.json',10.1,B,'Mono')
    p.text(12,170,'完整工程中用 --batch 读实测表。第一个命令复核 27 路主束，第二个命令复核首处分接的封护与剩余预裁量。',9.6,BK,'Bold')
    p.text(12,178,'这些检查只覆盖名义曲线与给定偏差。另行校验实际材料的弯曲寿命、力、电气、密封和运动全程，不能据本页批准上机。',9.6,T)


def main():
    p=Sheet(OUT,'A350   /   Q26 低位线束实尺样板','P0',DIMS)
    profile(p,1);profile(p,2)
    sections(p,3,'ODG');sections(p,4,'BFH')
    marks(p,5);marks(p,6);seat(p);record(p)
    p.save()
    audit(OUT,DIMS)
    count=0
    with fitz.open(OUT)as f:
        for page in f:
            nav=page.get_links()
            assert len(nav)==8 and {int(k['page'])-1 if isinstance(k['page'],str)else k['page']for k in nav}==set(range(8))
            if page.number<2:
                lines=[p for a in page.get_drawings()for p in a['items']if p[0]=='l']
                for dx,dy in ((100,0),(0,50)):
                    assert any(abs(abs(q.x-r.x)/U-dx)<.001 and abs(abs(q.y-r.y)/U-dy)<.001 for _,q,r in lines)
                    count+=1
    report={'pages':8,'navigation':64,'reference_lines_verified':count,
            'mm':DIMS,'sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),
            'overlay_mm':89,'real_paper_measured':False}
    (DIR/'Paper.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
    print('Read back',count,'reference lines, 64 links')


if __name__=='__main__':main()
