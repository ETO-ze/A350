"""Full-size witness drawings for the fit-up rest, with verifiable split registration."""
import json
from pathlib import Path

import fitz

from .paper import Sheet,BK,T,WT,R,V,B,L,G,PB,GR,LG,U,fmt,audit
from .j45_book import D,SET,DR,base_plan,footview,tick,profile,tip_slices,sha
from .j45_model import contour,FORK

A4=(297.,210.)
A3=(297.,420.)
SMALL=D/'A350-J45-Scale-A4.pdf'
BIG=D/'A350-J45-Scale-A3.pdf'
X0=28.5
RULER='227650'
MIDDLE=141.
PINS=(28.,120.,188.)
DIM='按实际大小打印，关闭适应纸张。先核两条 100 mm 标尺。仅供辨向及外形比对。'


def header(q,title,detail):
    if q.num:
        q.c.showPage()
    q.num+=1
    q.pages.append(title)
    q.c.bookmarkPage('f'+str(q.num))
    q.c.addOutlineEntry(title,'f'+str(q.num))
    q.rect(9.,9.,28.,12.,R)
    q.text(23.,17.5,'J45',17.,WT,'Mono','C')
    q.text(42.,16.3,title,14.5,BK,'Bold',maxw=123.)
    q.text(42.,22.,detail,8.6,T,maxw=127.)
    for vertical in [False,True]:
        x=14 if vertical else 180
        y=46 if vertical else 16
        dx,dy=(0.,1.)if vertical else(1.,0.)
        q.line(x,y,x+dx*100,y+dy*100,RULER,.35)
        for t in range(0,101,5):
            w=2.6 if t in (0,50,100)else 1.6 if t%10==0 else .85
            u=x+t*dx
            v=y+t*dy
            q.line(u-w*dy,v-w*dx,u+w*dy,v+w*dx,RULER,.21)
        q.text(x-2.4 if vertical else x+50,y+50 if vertical else y+6.,'100 mm',9.2,V,'Mono','C',rot=90 if vertical else 0.)
    q.line(9,26.,288,26.,BK,.36)
    q.line(9,q.H-19,288,q.H-19,BK,.36)
    q.text(9,q.H-12.8,DIM,9.3,T,'Cn')
    q.text(288,q.H-12.6,'A350    /    '+('A4' if q.H==210 else'A3')+'     1:1     '+f'{q.num:02}',10.6,R,'Mono','R')


def top(q,half):
    y=181.+125.*half
    detail='本张为上半，保留重叠区。' if half else '本张为下半，用三个靶心与上半对齐。'
    header(q,'J45-01    /    '+('上半板   2 / 2'if half else'下半板   1 / 2'),
           detail+'  两张 Y125 至 Y150 重合。')
    q.c.saveState()
    path=q.c.beginPath()
    path.rect(22.*U,(q.H-181.)*U,254.*U,150.*U)
    q.c.clipPath(path,stroke=0)
    base_plan(q,X0,y,1.,template=True)
    q.c.restoreState()
    h=y-MIDDLE
    q.line(X0-5,h,X0+245,h,L,.2,(4.,2.))
    for u in PINS:
        q.circle(X0+u,h,3.5,'',V,.25)
        tick(q,X0+u,h,5.3,V)
    q.text(274,h+1.3,'Y141',8.4,V,'Mono')
    q.text(29,187.2,'局部 XY     /     蓝圈为六处柱头沉孔，W 编号对应 W01E。红圈按孔表攻 M5。',9.3,BK)
    q.text(268,187.2,'240 × 275    /    R10',9.2,R,'Bold','R')


def master(q):
    header(q,'J45-01    /    完整安装板','240 × 275 × 14    /    +Z 面，左下为局部零点，未镜像。')
    y=316.
    base_plan(q,X0,y,1.,template=True)
    tick(q,X0,y,3,R)
    q.text(32,323,'0,0     /     X 向右，Y 向上',10.3,R,'Bold')
    q.text(268,323,'W13、W14、W15、W18、W19、W20 为 W01E 原孔号',10.,B,'Cn','R')
    q.band(24,334,249,'叠图记录','孔与沉孔深度按图册第 04 页')
    q.para(24,352,'外角 R10。三个窗口 R9。红色为螺纹底孔，成品以螺纹检具复核。纸张伸缩会影响长距离比对，标尺不符时停止使用本张。',249,10.45,6.5,T,end=367)
    q.text(24,376,'横尺 _________ mm      纵尺 _________ mm      板号 ___________________    操作人 ___________________    日期 ___________________',10.7,BK,'Bold')
    q.text(24,388,'复查项目 __________________________________________________________________________________________',10.5,T)


def foot(q):
    header(q,'02、03、04    /    柱脚与螺钉','柱脚和垫片共用柱轴基准。按头下长度辨别两种 M5 螺钉。')
    footview(q,67,62,1.)
    footview(q,171,62,1.,True)
    for x,t in [(67,'02    /    58 × 32'),(178,'03    /    72 × 32'),(253,'04    /    Ø24')]:
        q.text(x,36,t,10.6,BK,'Bold','C')
    q.circle(253,62,12,LG,BK,.28)
    q.circle(253,62,2.3,WT,B,.2)
    tick(q,253,62,4.,B)
    q.text(67,86,'红圈表示底部沉孔',9.3,R,'Bold','C')
    q.text(178,86,'长边向外伸出 14',9.3,G,'Bold','C')
    q.text(253,86,'高度 40',9.3,B,'Bold','C')
    q.band(27,96,246,'内六角圆柱头    /    长度对照','完整杆径，螺纹未画出')
    for i,(m,l,d,n,tag)in enumerate([(3,16,5.5,8,'叉耳'),(4,60,7.,6,'底板'),(5,16,8.5,8,'柱脚底部'),(5,30,8.5,8,'柱脚外侧')]):
        y=119+18*i
        x=111.
        q.text(32,y+1.5,f'M{m} × {l}',11.,R,'Bold')
        q.text(69,y+1.5,tag,10.3,BK,'Cn')
        q.rect(x-m,y-d/2,m,d,PB,BK,.23)
        q.rect(x,y-m/2,l,m,LG,BK,.23)
        q.line(x,y-6,x,y+6,R,.2)
        q.line(x+l,y-5,x+l,y+5,B,.2)
        q.text(188,y+1.5,str(n)+' 颗',10.,B,'Bold')
    q.rect(232,129,40,24,LG,BK,.28)
    for h in [138.7,143.3]:
        q.line(232,h,272,h,B,.23,(2.,1.))
    q.text(252,162,'隔套侧面',10.2,BK,'Bold','C')
    q.text(27,186,'将头下靠到红线，螺钉端部对到蓝线。以实际量具确认长度、螺纹、头高和头径。',9.7,T)


def posts(q):
    header(q,'11、12    /    150 与 170 长立柱','原点为立柱底面中心。每组上图为 XZ，下图为 YZ，长度沿纸面朝右。')
    for row,L in enumerate([150.,170.]):
        y=57+78*row
        x=55.
        q.text(25,y-18,'J45-'+str(row+11)+'     /     L'+str(int(L)),11.4,R,'Bold')
        q.rect(x,y-11,L,22,LG,BK,.30)
        q.rect(x+L-18,y-FORK/2,18.,FORK,WT,B,.23)
        q.line(x-4,y,x+L+3,y,L_COLOR,.16,(3.,1.,1.,1.))
        q.rect(x,y+17,L,24,LG,BK,.30)
        for j in (-1,1):
            u=x+L-9
            v=y+29+j*6
            q.circle(u,v,3.25,'',R,.21)
            q.circle(u,v,1.7,WT,BK,.20)
            tick(q,u,v,3.8,B)
            for a in (-1,1):
                q.line(x,v+2.1*a,x+16,v+2.1*a,B,.15,(2.,1.))
        q.text(29,y+1.5,'XZ',11.4,B,'Mono')
        q.text(29,y+30.6,'YZ',11.4,B,'Mono')
        q.text(259,y-8,'底孔',9.8,B,'Bold','C')
        q.rect(248,y+2,22.,24.,PB,BK,.26)
        for j in (-1,1):
            q.circle(259,y+14+j*6,2.1,WT,B,.2)
        q.text(259,y+35,'2 × M5',10,BK,'Mono','C')
    q.text(26,185,'叉口深 18。近耳沉孔 Ø6.5，远耳同位 M3，离顶面 9。L170 只用于 N3。',9.7,T)


L_COLOR=L


def tips(q):
    header(q,'22 至 25    /    托块轮廓','按 +X 侧观察，Y 向右、Z 向上。N2 是整块料分四段取截面。')
    for i,s in enumerate(SET):
        x=52+65*i
        y=104.
        profile(q,s,x,y,1.,labels=False)
        q.text(x,y+6,s.id+'   /   '+s.pad,9.5,R,'Bold','C')
        q.text(x,y+12,'H '+fmt(s.height,3)+'    '+fmt(s.angle)+'°',8.85,BK,'Bold','C')
    q.line(24,121,280,121,GR,.27)
    for i,(name,a,b,_,_)in enumerate(tip_slices(SET[0])[1:],1):
        x=52+(i-1)*65
        # Use the same Z0 even for the two partial slices.
        profile(q,SET[0],x,178,1.,i,False,fill=PB)
        q.text(x,185,'N2-'+name[1]+'   X '+fmt(a)+' ~ '+fmt(b),9.2,B,'Bold','C')
    q.para(216,132,'上排 N2 对照 A 段。下排的 B、C、D 段与它相连。C、D 的轮廓从 Z21 才开始。\\n检查托块方向、斜面两端和叉底中心。量测以坐标表为准。'.replace('\\n','\n'),65,9.6,5.4,T,end=184)


def verify(path,dim):
    pages=audit(path,dim)
    doc=fitz.open(path)
    n=0
    tests=0
    scales=[]
    def same(b,t):
        return max(abs(x-y)for x,y in zip(b,t))<.004
    for i,p in enumerate(doc):
        ds=p.get_drawings(extended=True)
        boxes=[tuple(v/U for v in d['rect'])for d in ds if 'rect'in d and d['type']!='clip']
        for end in [(180.,16.,280.,16.),(14.,46.,14.,146.)]:
            assert any(same(bb,end)for bb in boxes),(i,end)
            scales.append(end)
        expected=[]
        if i==0 and dim==A3 or dim==A4 and i<2:
            baseY=316. if dim==A3 else 181.+125*i
            for r in DR[:14]:
                x=X0+float(r['X'])
                y=baseY-float(r['Y'])
                if dim==A4 and not 31<=y<=181:
                    continue
                expected.append((x,y,float(r['pilot_or_clear'])/2))
                if r['cb_D']:
                    expected.append((x,y,float(r['cb_D'])/2))
            if dim==A4:
                expected.extend((X0+u,baseY-MIDDLE,3.5) for u in PINS)
        elif i==2:
            expected=[(253,62,12),(253,62,2.3)]+[(67+k*21,62,2.8)for k in (-1,1)]+[(171+k*21,62,3.)for k in (-1,1)]
        elif i==3:
            for k,L in enumerate((150.,170.)):
                for a in (-1,1):
                    expected.extend((55+L-9,57+78*k+29+6*a,r)for r in (3.25,1.7))
        elif i==4:
            for j,s in enumerate(SET):
                expected.extend((52+j*65+k*6,95,1.8)for k in (-1,1))
                v=contour(s)
                bb=(52+65*j-11.9,104-max(m for _,m in v),52+65*j+11.9,104)
                assert any(same(t,bb)for t in boxes)
                tests+=1
        for x,y,r in expected:
            assert any(same(t,(x-r,y-r,x+r,y+r))for t in boxes),(path,i,x,y)
            n+=1
    return dict(file=path.name,pages=pages,rulers=len(scales),circles=n,tip_boxes=tests,sha256=sha(path))


def build():
    q=Sheet(BIG,'J45 / 整板尺寸核对','J45',A3)
    master(q)
    q.save()
    q=Sheet(SMALL,'J45 / 工装尺寸核对','J45',A4)
    top(q,0)
    top(q,1)
    foot(q)
    posts(q)
    tips(q)
    q.save()
    result=[verify(p,d)for p,d in [(BIG,A3),(SMALL,A4)]]
    print(result)
    (D/'Scale.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    build()
