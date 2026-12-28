"""A3 Drive inlet manual and A4 comparison sheets. Measures from Drive routes.
Compare against a scale-checked print only. The dots are not drilled holes.
"""
from .paper import *
from .station_order import OUT,DR,TMP,read,write
from . import transfer_book as ht
from .transfer_book import color,short
from .b99_book import link
from pathlib import Path
import json,fitz
D=ROOT/'wiring'/'Wrist'
BOOK=OUT/'A350-Drive-Feed.pdf'
GAUGE=OUT/'A350-Stage-Scale.pdf'
def src(n):return read(D/(n+'.csv'))
def tab(n):return read(OUT/(n+'.csv'))
def photo(q,j,x,y,w,h):q.img(TMP/'plates'/f'{j:02}.png',x,y,w,h)
def intro(q):
    ht.begin(q,'穿台和腕端    /    先留出工具位置','Drive    ·    W30-F、W01E 与 CP01、CP02。先确认断能、卸压和独立支承。所有图均为设计或计算结果。')
    q.img('DriveRoute.png',13,38,194,124)
    q.band(13,173,194,'从工位向下追线','H    /    DRIVE')
    for j,(k,t)in enumerate([
        ('先开口','底部 20 个盲孔由反面配作。先看 02 页的朝向，确认上下两面和 4 处过线口。'),
        ('切线前','按 Drive 下料号，穿台处不断线。H05 排截面，H06 的段长只覆盖台下，不能直接按这个长度裁线。'),
        ('试摆时','柜端散线未进槽。H08 先直垂，H09 先沿夹口直出。螺钉落座、工具撤出后，再按正式路径分线。')]):
        a=192+j*27
        q.text(13,a,k,11.9,R,'Bold');q.para(41,a,t,165,10.8,5.9,BK,end=a+18)
    x=222;q.band(x,38,185,'按图号翻页','点击任意一行')
    for j,(a,b)in enumerate([
        ('台面反面','20 个盲孔与孔深'),('对合导向','H01–H03、H11–H13'),('视觉吊夹','H04、H05、H06'),
        ('P0 主束','22 路，含五条连续气管'),('台下坐标','21 路到线槽或机侧'),('柜端入口','C81、C88 与柜间八路'),
        ('台下暂放','26 路直垂，16 个进刀点'),('腕端暂放','K26 直段，K24 与 K26'),('装配复核','接好后需退让的位置')],2):
        y=52+(j-2)*15.2
        if j%2==0:q.rect(x,y,185,15.2,LG)
        q.text(x+4,y+9.9,f'H{j:02}',12.1,R,'Mono')
        q.text(x+23,y+9.8,a,11.3,BK,'Bold');q.text(x+77,y+9.8,b,10.8,T,maxw=106)
        link(q,x,y,x+185,y+15,j)
    q.notice(x,198,185,39,'两处尺寸要分开用',
        'P0 用 2.65 和 3.20 的预留通道。活动段按全线最严处选材，动力单芯外径上限 2.30，CAN 一对上限 2.60，M2D 一对上限 2.10。',size=10.5)
    q.notice(x,241,185,32,'附 A4 原寸对照页',
        '打印 A350-Stage-Scale.pdf，用直尺先核两轴校验线。俯视图和仰视图分列，不要沿圆点钻孔。',co=B,bg=PB,size=10.35)
def evidence(q,k,x,y,w):
    rows=[r for r in tab('Clearance')if r[0]in k and r[3]=='gauge']
    data=[[a[2],a[1],a[8][3:],format(float(a[9]),'.2f'),'']for a in rows]
    return q.tbl(x,y,[w-114,24,42,32,16],['位号','袋号','最近直段','净距','验'],data,8.37,10.2,em=(0,3),box=True)
def under(q):
    ht.begin(q,'穿台先留直段    /    柜板还未挂上','H01、H02、H03 的入刀侧在台下。图中青绿圆柱为工具检查空间。右栏净距是直段外皮到 Ø9.2 × 118 检查圆柱的最近距离。')
    q.band(13,38,197,'底座与两停放座','P0    D1    D2')
    q.band(219,38,188,'导向半块 16 处','不含相机吊夹')
    photo(q,35,13,51,124,105);photo(q,36,141,51,69,105)
    q.text(72,161,'P0 在后方    /    中间 D1，右侧 D2',9.8,T,'Bold','C',114)
    q.text(175,161,'V    /    相机和环光',9.8,T,'Bold','C',67)
    q.band(13,171,197,'从 Z = −126 到 −256','台面在上')
    for j,(k,v)in enumerate([
        ('01','先核 P0 的 22 个位置。另从 D1、D2 各穿一根，V 口左右分别穿相机、灯线。'),
        ('02','26 路从 Z = −126 的截面朝正下方暂留 130。出口至截面为已穿入部分，图中省去。另一人或夹具独立托住散端，不靠接头承重。'),
        ('03','在当前状态下试装 H-P0、H-D1、H-D2、H-V 两半。确认工具撤回后再按 H06 放弯，接着装吊夹，最后挂两块柜板。')]):
        b=190+28.7*j
        q.text(13,b,k,12.5,R,'Mono');q.para(27,b,v,182.,10.9,5.78,BK,end=b+18)
    evidence(q,('HP0','HD','HV'),219,52,188)
    q.notice(219,203,188,37,'先拿一根线试放，禁止在台面剪断',
        '130 只用于临时摆放。它占用未固定的自由端，不能叠加到毛坯。柜端的接头、操作者手和托具须在工具通道之外。',size=10.3)
    q.notice(219,244,188,31,'复位后回查第 10 页',
        '若需返工，先隔离和支承，移开关联管线和柜板。不得靠螺杆压开线束。',co=V,bg=PB,size=10.2)
def arm(q):
    ht.begin(q,'手腕先沿夹口直出    /    再分成八路','图为 Drive 存档姿态。K26 中心 (−56, 128, 239)，出口 +u 沿世界 +X。右栏净距只在直段与 Ø6.5 × 90 检查圆柱之间计算。')
    q.band(13,38,184,'夹口内侧 K24，出口 K26','M8 主线不接')
    photo(q,37,13,50,184,119)
    q.band(210,38,197,'夹口横截面与恢复长度','沿末轴局部 +u')
    jigs={a[0]:a for a in src('FanShape')}
    cells=[]
    for a in tab('Rests'):
        if a[0]!='K26':continue
        k=a[1][3:];z=jigs[k]
        assert float(z[2])>=float(a[8])and float(z[1])==float(a[9])
        cells.append([k,f'{float(a[3])-128:+.3f}',f'{float(a[4])-239:+.3f}',a[9],z[2],z[6],''])
    q.tbl(210,52,[37,28,28,21,36,31,16],['线管','相对 Y','相对 Z','外径','分线弧长','复位直段','验'],cells,9.4,10.3,em=(0,5),box=True)
    q.para(210,144,'先留 80 直段，改回正式路径后，各路从中心向外只有 10 直段。弧长含正式路径两端直段。对应 QW 11–14 的放样图。',197,10.4,5.6,T,end=158)
    q.band(210,164,197,'两夹各两颗','青绿为临时探针')
    evidence(q,('LK','LQ'),210,176,197)
    q.notice(210,226,197,46,'先让出 K24.02 和 K26.02，再核整颗撤出',
       'K24.02 原会碰 AH3，K26.02 原会碰 EM。ET、两把工具和 M8 主线都留在外面。核完 K26 的夹口、抽钉和线标后，按 QW 的顺序定位 SQ，再接 M8。',size=10.6)
    q.band(13,178,184,'对应装配卡第 15 组','LK    LQ    Q2    LM')
    for j,t in enumerate([
        '支住腕架，试衬后放八路。K26 的出线保持平行，沿 +u 从夹口中心暂留 80。余线与端头另设支承。',
        'K24 与 K26 两半夹分别就位，确认直杆与退钉通道，再试合。撤去工具，按正式扇出重新放样。',
        '分线段沿实际中心线测量。80 不可当作切长或成品直段。实物若不允许复弯，改用样段试装后再定工艺。']):
        b=195+j*27
        q.text(13,b,f'{j+1:02}',12.5,R,'Mono');q.para(26,b,t,171,10.6,5.75,BK,end=b+18)

def compress(path):
    """Preserve the dimensions of raster overlays and the graphics and links."""
    TMP.mkdir(exist_ok=True,parents=True)
    tmp=TMP/('tmp-'+path.name)
    with fitz.open(path)as raw:
        raw.rewrite_images(dpi_threshold=5000,dpi_target=4600,quality=96)
        raw.save(tmp,garbage=4,deflate=True,no_new_id=True)
    with fitz.open(path)as raw,fitz.open(tmp)as dst:
        def sizes(pg):return sorted((r[2],r[3])for r in pg.get_images())
        assert len(raw)==len(dst)
        for a,b in zip(raw,dst):
            assert sizes(a)==sizes(b)and a.get_text()==b.get_text()
            assert len(a.get_links())==len(b.get_links())
    tmp.replace(path)
def scale_page(q,reverse):
    if q.num:q.c.showPage()
    q.num+=1
    title='台下仰视'if reverse else '台上俯视'
    q.pages.append(title)
    q.c.bookmarkPage('page'+str(q.num))
    co=R if reverse else B
    q.rect(11,10.5,1.6,11,co)
    q.text(16,16.4,'A350    /    '+title+'    ·    穿线对照',16.4,BK,'Bold')
    q.text(16,22.1,'由 −Z 向 +Z 看    /    右是 +X，下是 +Y'if reverse else'由 +Z 向 −Z 看    /    右是 +X，上是 +Y',9.9,co,'Bold')
    q.text(286,16,'A4    /    100%    /    '+('02'if reverse else '01'),13,co,'Mono','R')
    q.text(286,22,'不用适应页面。不沿图钻孔。图中数字、方向和颜色用于辨认。',9.6,T,'Cn','R')
    q.line(11,26,286,26,BK,.32)
    q.text(12,32,'P0    D1    D2     /     1∶1',10.6,BK,'Bold')
    q.text(142,32,'同一坐标系',9.3,T,'Cn','R')
    q.line(147,29,147,181,GR,.25)
    q.text(153,32,'K26     /     从 +X 看夹口    ·    右是 +Y，上是 +Z',10.5,BK,'Bold')
    sgn=1 if reverse else -1
    origin=(561.,176.5 if reverse else 13.5)
    centers={'P0':(-510,-117),'D1':(-496,-46),'D2':(-451,-46),'V':(0,556)}
    def point(k,x,y):
        if k=='V':return 187.+x,156.+sgn*(y-556)
        return origin[0]+x,origin[1]+sgn*y
    circles=[]
    def mark(x,y,d,c):
        circles.append((x,y,d))
        q.circle(x,y,d/2,c)
    q.text(153,132,'V    /    独立移位    ·    1∶1',10.45,BK,'Bold')
    for k,ctr in centers.items():
        x,y=point(k,*ctr)
        w=ht.GROUPS[k if k[0]!='D'else'D'][0]
        for a in (y-18,y+.25):
            q.rect(x-w/2,a,w,17.75,LG,L,.17,2.5)
        q.line(x-w/2-1,y,x+w/2+1,y,L,.13,(2,.5))
        if k=='P0':q.circle(x,y,11.5,WT,BK,.18)
        else:
            for off in ([-6.5,6.5]if k=='V'else[0]):
                q.circle(x+off,y,5 if k=='V'else 3.7,WT,T,.14)
        if k!='V':q.text(x,y-(13.5 if k=='P0'else 12),k,9.8,BK,'Mono','C')
    refs=[r for r in read(DR/'Screws'/'Places.csv')if r[3].startswith('H-')]
    assert len(refs)==16
    for r in refs:
        _,k,n=r[3].split('-')
        x,y=point(k,float(r[20]),float(r[21]))
        q.circle(x,y,4.6,'',V,.17)
        circles.append((x,y,9.2))
        q.line(x-1,y,x+1,y,V,.18);q.line(x,y-1,x,y+1,V,.18)
        q.text(x,y-1.6,n,7.6,V,'Mono','C')
    for k,ref,X,Y,Z,*_,od in tab('Rests'):
        name=ref[3:]
        if k=='K26':continue
        x,y=point(k,float(X),float(Y))
        mark(x,y,float(od),color(name))
        if k=='V':q.text(x,y+11,'CAM'if name=='CAM-USB'else'LDR',8.0,T,'Mono','C')
    for s,u,v in [(1,168,59),(5,232,87)]:
        q.circle(u,v,9.9*s,PB,T,.21)
        q.circle(u,v,8.4*s,WT,BK,.17)
        circles.extend([(u,v,19.8*s),(u,v,16.8*s)])
        for k,ref,X,Y,Z,*_,od in tab('Rests'):
            if k!='K26':continue
            x,y=u+(float(Y)-128.)*s,v-(float(Z)-239.)*s
            name=ref[3:];d=float(od)*s
            mark(x,y,d,color(name))
            if s==5:
                q.circle(x,y,d/2-.76,'',WT,.14)
                q.text(x,y+1.16,short(name),11,WT if name!='AHLOCK'else BK,'Mono','C',d*.84)
    q.text(168,45,'1∶1',10,co,'Bold','C')
    q.text(168,76,'孔 Ø19.8',8.8,BK,'Cn','C')
    q.text(168,81,'束 Ø16.8',8.8,BK,'Cn','C')
    q.text(284,40,'5∶1',11,co,'Bold','R')
    q.para(153,93,'腕端两页朝向一致。对准夹口再分线。',26,9.45,5,T,end=120)
    q.text(225,146,'绿色圈为螺钉入刀区',10.3,V,'Bold')
    q.para(225,153,'编号接在组名后。例如 P0 的 3 对应 H-P0-3。V 左侧为相机线，右侧为环光线。',60,9.45,5.05,T,end=175)
    cx=22;cy=95
    for dx,dy,lab in [(12,0,'+X'),(0,sgn*10,'+Y')]:
        u=cx+dx;v=cy+dy
        q.line(cx,cy,u,v,co,.25)
        ht.pointer(q,u,v,int(dx!=0),sgn*int(dy!=0))
        q.text(u+(4 if dx else 0),v+(1.1 if dx else sgn*3+1),lab,8.8,co,'Mono','C')
    for x,y,dx,dy in [(17.,171.,1,0),(141.,70.,0,1)]:
        q.line(x,y,x+50*dx,y+50*dy,BK,.17)
        for i in range(51):
            l=2.4 if i%10==0 else 1.5 if i%5==0 else .75
            q.line(x+dx*i,y+dy*i,x+dx*i-dy*l,y+dy*i-dx*l,BK,.13)
    q.text(42,176.4,'X   /   50 mm',9.6,BK,'Mono','C')
    q.text(136.4,95,'Y   /   50 mm',9.6,BK,'Mono','C',0,90)
    q.text(74,170.4,'实测两轴后再对照',10.0,co,'Bold')
    q.text(74,176.4,'两轴均应为 50 mm',9.6,T)
    q.line(11,183,286,183,BK,.3)
    q.text(11,190,'翻面方式',10.3,co,'Bold')
    q.text(32,190,'沿水平 X 轴翻转，仅主图和 V 口上下互换。K26 保持出口视角。图示圆为名义线管截面或预留通道。',9.8,BK)
    q.text(11,197,'装配依据',10.3,co,'Bold')
    q.text(32,197,'A350-Drive-Feed    /    H02–05、H08–10    ·    孔径和沉避见零件图，裁线见 Drive 下料表。断能试装并实量复核。',9.7,BK)
    return circles

def gauge():
    q=Sheet(GAUGE,'Drive    /    A4 穿线对照','HA',(297,210))
    dots=[scale_page(q,b)for b in [False,True]]
    q.save()
    assert audit(GAUGE,(297,210))==2
    with fitz.open(GAUGE)as src:
        for pg,pts in zip(src,dots):
            drawn=pg.get_drawings()
            def bounds_ok(bounds):
                return any(max(abs(a/U-b)for a,b in zip(o['rect'],bounds))<.002 for o in drawn)
            for x,y,d in pts:
                assert bounds_ok((x-d/2,y-d/2,x+d/2,y+d/2)),(pg.number,x,y,d)
            assert len(pts)==62 and bounds_ok((17,171,67,171)) and bounds_ok((141,70,141,120))
    print('Readback 124 circles and 4 calibration lines')
def main():
    q=Sheet(BOOK,'Drive    /    穿台与腕端装入','H')
    q.edition='DRIVE'
    intro(q);ht.bottom(q);ht.blocks(q);ht.hang(q)
    ht.pack(q,src('P0'));ht.ends(q,src('Leads'));ht.entry(q,src('Leads'))
    under(q);arm(q);ht.order(q,src('Tools'))
    q.save()
    compress(BOOK)
    assert audit(BOOK)==10
    with fitz.open(BOOK)as pdf:
        assert len(pdf[0].get_links())==9
        assert '50.57%'in pdf[4].get_text()
        for r in tab('Clearance'):
            if r[3]=='gauge':
                pg=8 if r[0]in ('LK','LQ')else 7
                assert r[2]in pdf[pg].get_text()and format(float(r[9]),'.2f')in pdf[pg].get_text()
    gauge()
if __name__=='__main__':main()
