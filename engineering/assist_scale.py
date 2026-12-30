"""A4 at 100% for cold comparison only. Actual STEP outlines, no screenshots."""
import math
import fitz
import numpy as np
from .assist_sheets import (Sheet,D,JOB,PARTS,DRILL,U,R,G,BK,B,V,PB,T,L,GR,
                     WT,LG,ICE,BLUSH,MINT,GOLD,WR,View,lines,load,dim,tick,arrow,audit)
from .paper import fmt

PAPER=D/'A350-S48-Scale.pdf'
MEDIA=(210.,297.)
MARKS=[]


def start(q,i,title,small):
    if q.num:q.c.showPage()
    assert q.num+1==i
    q.num=i
    q.pages.append(title)
    q.c.bookmarkPage('a'+str(i))
    q.c.addOutlineEntry(title,'a'+str(i))
    q.rect(12,10,25,12,R)
    q.text(24.5,18.1,'S48',16,WT,'Mono','C')
    q.text(41,18.2,title,15.3,BK,'Bold',maxw=130)
    q.text(198,17.8,'1 : 1   /   %02d'%i,10.7,B,'Mono','R',27)
    q.line(12,26,198,26,BK,.38)
    q.text(12,32.4,small,9.65,T,maxw=186)
    # Independent X and Y print checks. All are vector paths in the PDF.
    q.line(11,84,11,184,V,.2)
    q.line(47,265,147,265,V,.2)
    for a in range(101):
        b=2.6 if a%10==0 else 1.55 if a%5==0 else .7
        q.line(11,84+a,11+b,84+a,V,.16)
        q.line(47+a,265,47+a,265-b,V,.16)
    q.text(12,80,'100',8.6,V,'Mono','C')
    q.text(12,189,'mm',8.6,V,'Mono','C')
    q.text(11.5,265.4,'校准两轴',9.6,V,'Bold')
    q.text(152,265.4,'100 mm',9.6,V,'Bold')
    q.text(198,265.4,'A350    /    P1',8.3,T,'Mono','R')
    q.line(12,270,198,270,L,.25)
    q.text(12,276.4,'打印选实际大小，关闭适合纸张。横、竖校准线应各长 100 mm。',10.05,R,'Bold')
    q.text(12,283,'仅作孔群、走向及摆位粗检。禁止以纸样加工、验收公差、扭紧、装压或设伺服限位。',9.15,T,maxw=186)


def dots(q,k,xy,ext=(17.,197.),color=None):
    count=0
    for r in DRILL[k]:
        if not r['face'].endswith('N'):continue
        x,y=xy((float(r['u_mm']),float(r['v_mm'])))
        if not ext[0]<=x<=ext[1]:continue
        c=color or (V if r['face']=='-N'else R if r['tap_M']else B)
        tick(q,x,y,1.35,c)
        MARKS.append((q.num,k,int(r['index']),x,y))
        count+=1
    return count


def legend(q,y,s):
    q.text(18,y,s,9.85,BK,'Bold',maxw=178)


def plate(q):
    start(q,1,'立座和三根隔柱   /   A11B','由 +N 侧看。U 向右，V 向上。先核 J2 中心和底边，再看两挡柱与下座孔。')
    v=View(q,'A11B','T',105,116,1.,False).datum(0,0)
    assert dots(q,'A11B',v.xy)==22
    for r in DRILL['A11B']:
        i=int(r['index'])
        if i<22:continue
        x,y=v.xy((float(r['u_mm']),float(r['v_mm'])))
        q.circle(x,y,8 if i<24 else 5.774,'',R if i<24 else GOLD,.3)
        q.text(x+15 if i==22 else x,y-10 if i!=22 else y-3,['低挡','高挡','T1','T2','T3'][i-22],9.1,R if i<24 else GOLD,'Bold','C')
    legend(q,195,'红圆为挡柱工作段，金圆为六角隔柱绕轴旋转的扫掠外圆。')
    View(q,'A11B','F',105,213,1.,False)
    q.text(18,227,'底面   /   由 −V 看。四孔为 M5，底孔深 18，有效牙深 15。',10.,T)
    q.notice(17,233,180,21,'正面第 21 孔是盲孔','Ø3 H7 定位孔深 5。避免将立座钻穿。下座四个 M4 孔分列在盲孔两侧。',co=R,bg=WR,size=9.6)


def beam(q,side):
    i=2+side
    start(q,i,'上臂梁拼图   /   '+('肘端'if side else '肩端'),
          'A21B 正视。两页均由 +N 看。对齐四个青色十字。接缝重叠区内的孔只计一次。')
    u0=48.-116.*side
    v0=103.
    xy=lambda p:(p[0]+u0,v0-p[1])
    # Clip all projected paths including the split apertures.
    q.c.saveState()
    p=q.c.beginPath()
    p.rect(17*U,(297.-157)*U,179*U,108*U)
    q.c.clipPath(p,stroke=0)
    draw=lines('A21B')['T']
    for tag,c,w in [('g',T,.14),('s',BK,.25)]:
        for pt in draw[tag]:
            if len(pt)>1:q.lines([xy(z)for z in pt],c,w)
    q.line(17,v0,196,v0,B,.16,(7.,1.,1.,1.))
    q.c.restoreState()
    dots(q,'A21B',xy,(17,196))
    for v in (-56,56):
        for u in (94.,117.):
            x,y=xy((u,v))
            tick(q,x,y,3.,V)
            q.circle(x,y,1.72,'',V,.18)
            q.text(x,y+(-4.3 if v>0 else 6.6),'U'+str(int(u)),8.15,V,'Mono','C')
    x,y=xy((210*side,0))
    q.circle(x,y,2.,WT,B,.2)
    tick(q,x,y,4.,B)
    q.text(x,y+8.4,'J3'if side else'J2',9.8,B,'Mono','C')
    q.line(20 if side else 193,50,20 if side else 193,156,L,.13,(1.,.75))
    item='K12B'if side else'K11B'
    legend(q,176,item+('   /   红罩，两端孔组相同。三缝端朝肩。'if side else '   /   金边，朝下的缺口给 N2 留位置。'))
    f=View(q,item,'T',107,206,1.,False)
    assert dots(q,item,f.xy)==4
    q.text(18,239,'两端轴距 210。核对 U94 上的两处 M4 通牙和中间 Ø3 H7 盲孔。',10.,BK,'Bold')
    q.text(18,247,'上部拼图在单件局部坐标对齐。下部护甲另行居中，安装方向一致。',9.7,T)


def seats(q):
    start(q,4,'耳座与车件   /   L   U   P   T   S','实线为投影外形，绿色十字是背面销孔。座面打印只帮助识别方向与孔组。')
    for j,k in enumerate(['S48-L','S48-U']):
        x=61+j*88
        q.text(x,45,k+('   下座' if not j else '   上座'),11,B,'Bold','C')
        a=View(q,k,'T',x,69,1.,True)
        dots(q,k,a.xy)
        View(q,k,'F',x,111,1.,True)
        q.text(x,140,('座高 37.5  /  夹厚 6'if not j else '座高 19.5  /  夹厚 6'),10.05,BK,'Bold','C')
    q.line(18,149,196,149,L,.25)
    legend(q,156,'S48-P    /    两挡柱相同。肩面应贴紧，圆柱段不得突出背面。')
    View(q,'S48-P','T',49,179,1.,False)
    View(q,'S48-P','F',91,179,1.,True)
    q.text(130,176,'Ø10 定位段长 9.7',10,B)
    q.text(130,185,'Ø16 工作段长 17.5',10,B)
    q.line(18,198,196,198,L,.25)
    q.text(18,206,'S48-T / 隔柱   ×3',10.6,BK,'Bold')
    q.text(144,206,'S48-S / 套   ×10',10.6,BK,'Bold')
    # Front view U/N, rotate only in the sheet so the long standoff lies flat.
    for tag,c,d,w in [('h',L,(1.,.55),.13),('s',BK,(),.25)]:
        for p in lines('S48-T')['F'][tag]:
            if len(p)>1:q.lines([(47.+a[1],221.-a[0])for a in p],c,w,dash=d)
    View(q,'S48-T','T',26,221,1.,False)
    for j in range(10):
        x=148+9*(j%5)
        y=217+9*(j//5)
        q.circle(x,y,2.15,'',B,.18)
        q.circle(x,y,1.6,'',B,.15)
    q.text(18,241,'隔柱成品长 56，另有 8 长外牙。外牙在模型中简化。',10.1,T)
    q.text(18,249,'右侧十个圈用于清点十个限高套。按实测透片厚度配磨，不能用纸验收套高。',9.8,R,'Bold')


def hood(q):
    start(q,5,'观察窗承框   /   S48-F','+N 朝向操作者。沉孔在外。先对左侧两柱，再确认下方 .03 与第三柱。')
    v=View(q,'S48-F','T',106,142,1.,False)
    assert dots(q,'S48-F',v.xy)==13
    for r in DRILL['S48-F'][:3]:
        x,y=v.xy((float(r['u_mm']),float(r['v_mm'])))
        q.circle(x,y,5.7,'',B,.28)
        if r['index']=='3':q.text(x-8,y+1.1,'.03',10.2,B,'Mono','R')
        else:q.text(x+8,y+1.1,'.0'+r['index'],10.2,B,'Mono')
    q.text(18,254,'蓝圈三处 M4 固定，红十字十处安装压圈。先合装片和压圈，再整窗上机。',9.75,T)


def veneer(q):
    start(q,6,'透片与金边   /   S48-V、S48-G','同一底图叠合。外缘相同，套在透片孔内，金边压在套端面。仅供粗检。')
    v=View(q,'S48-V','T',106,115,1.,False)
    assert dots(q,'S48-V',v.xy)==10
    for a,b in zip(DRILL['S48-V'],DRILL['S48-G']):
        assert (a['u_mm'],a['v_mm'])==(b['u_mm'],b['v_mm'])
        x,y=v.xy((float(a['u_mm']),float(a['v_mm'])))
        q.circle(x,y,float(b['bore_mm'])/2,'',GOLD,.22)
    for group in ['s','g']:
        for s in lines('S48-G')['T'][group]:
            if len(s)>1:q.lines(v.xy(s).tolist(),GOLD,.16,dash=(1.4,.9))
    q.tbl(17,193,[44,32,37,67],['层次','板厚','成品孔','核对重点'],[
       ['S48-F 承框','6','M3','先除屑再试配'],
       ['S48-V 透明片','2','Ø5.4','周向保留移动余量'],
       ['S48-S 限高套','按实配','Ø3.2','外径 4.3，十孔各一'],
       ['S48-G 金边','1.5','Ø'+fmt(float(DRILL['S48-G'][0]['bore_mm'])),'M3×8 交错就位']],8.85,9.8,em=[0])
    q.text(18,248,'十孔销套中心应对准同一张图。承框对应 04 至 13 号螺孔。',10.,R,'Bold')


def gauge(q):
    start(q,7,'两端中心距   /   H3 无压样规','沿 +X 端看，右方为 +Y。只把无储能样规平放在纸面上。固定端 B 的十字对准下端。')
    p=lambda u,v:(91+u,159-v)
    a=lambda t:p(109.*math.cos(math.radians(t)),109.*math.sin(math.radians(t)))
    b=p(41,-48)
    q.line(25,159,194,159,L,.18)
    q.line(91,43,91,212,L,.18)
    q.lines([a(t)for t in np.linspace(39.,116.,180)],T,.35)
    for t in np.arange(40,116,1):
        r=math.radians(t)
        q.line(*a(t),*p((109.-(3. if t%5==0 else 1.7))*math.cos(r),
                    (109.-(3. if t%5==0 else 1.7))*math.sin(r)),B,.18)
    q.circle(*p(0,0),5,'',BK,.25)
    tick(q,*p(0,0),2,BK)
    q.text(82,156,'J2',10.6,T,'Mono','R')
    q.text(189,156,'+Y',9,T,'Mono','R')
    targets=[(39.5,R,'低挡 39.5°',(160,83)),(90.5,B,'高挡 90.5°',(91,42)),
         (97.3712552,GOLD,'165.5',(76,43)),(104.3995798,V,'168.0',(59,46)),(114.1397886,GOLD,'170.5',(32,54))]
    for t,c,label,(x,y)in targets:
        end=a(t)
        q.line(*b,*end,c,.35 if c==V else .23,()if c==V else(2,1.5))
        q.circle(*end,2.1,WT,c,.22)
        tick(q,*end,1.25,c)
        q.text(x,y,label,9.2,c,'Bold')
        if c==V:q.circle(*end,6.5,'',c,.24)
        if c in (R,B):q.line(91,159,*end,c,.21,(5.,1.,1.,1.))
        if c in (GOLD,V):assert abs(math.dist(b,end)-float(label))<.001
    q.circle(*b,6.5,WT,V,.25)
    q.circle(*b,2.1,'',V,.25)
    tick(q,*b,1.3,V)
    q.text(142,209,'B   下端',10.,V,'Bold')
    q.text(27,191,'H3 空架独立支承。',10.,R,'Bold')
    q.text(27,199,'仅无压件。',10.,R,'Bold')
    q.text(27,207,'禁作角度指令。',10.,R,'Bold')
    q.notice(17,223,180,30,'单独核长度，再核装配角','上端沿半径 109 的弧线移动。绿色为 168 的名义自由距。金色为两端选配界。另用量具确认直径、球销对中、自由长和行程。',co=V,bg=MINT,size=9.9)


def tools(q):
    start(q,8,'工具空间   /   承框 .03 与球销薄螺母','轮廓给出最大允许的外形和进件方向。实际短端应从尖端量至背部最外面，不能量到杆中心。')
    z=load('Key')
    assert not z['blocked'] and z['min_mm']>=1. and z['min_cable_mm']>=1.2
    x,y=27.,69.
    h,t,r=z['short_leg_max_mm'],z['minimum_straight_mm'],z['working_radius_mm']
    rad=z['shaft_envelope_mm']/2
    ts=z['tip_radius_mm']
    q.text(18,43,'01   窗下螺钉    /    直头朝下',11.8,B,'Bold')
    q.lines([(x-ts,y),(x+ts,y),(x+ts,y-t),(x+r,y-t),(x+r,y-h),(x-rad,y-h),
                (x-rad,y-t),(x-ts,y-t)],B,.24,True,ICE)
    q.line(x,y+2,x,y-h-2,BK,.17,(2.,.7))
    q.line(x-5,y,x+5,y,V,.21)
    q.line(x-5,y-t,x+5,y-t,V,.21)
    dim(q,x,53,x+r,53,'最大半径 76',B,9.5)
    dim(q,x+r+5,y-h,x+r+5,y,'10.2',B,9)
    q.text(18,79,'绿线间直段至少 3.45，尖端外圆不超 Ø3.56。',9.45,T)
    q.para(116,51,'目录候选 DW0300。短边 10，长边 71，内六角对边 3。',80,10.,5.55,BK,end=60)
    q.para(116,67,'弯后杆含端部限 Ø4.8。另测直段、短边最高点和握柄空间。',80,9.9,5.55,T,end=82)
    q.line(18,86,196,86,L,.2)
    q.text(18,94,'02   换向    /    最多每 60° 重新入孔',11.,B,'Bold')
    a,b=25.,167.
    ray=lambda v,e:(a+e*math.cos(math.radians(v)),b-e*math.sin(math.radians(v)))
    q.lines([(a,b),*[ray(d,r)for d in np.linspace(-11,51,91)]],V,.26,True,MINT)
    for v in [-11,0,20,51]:
        q.line(a,b,*ray(v,r),V if v else BK,.25)
        xx,yy=ray(v,r+3.)
        q.text(xx,yy+1.25,str(v)+'°',8.8,V,'Bold')
    q.circle(a,b,3.5,WT,BK,.22)
    tick(q,a,b,1.4)
    q.text(18,174,'.03',10.,B,'Mono')
    q.text(117,104,'随 G1 转动的参考坐标',10.2,BK,'Bold')
    q.para(117,114,'手柄沿 +Y 摆在 0°。退出螺钉过程中，工具最外边始终限制在 X96.60 内。',78,10.,5.75,T,end=127)
    q.para(117,137,'头端退至 X86.40，再沿 +Y 移到 Y175，转向 +X 取出。直退太远会碰立架。',78,10.,5.75,T,end=154)
    q.para(117,162,'螺钉与扳手分开退出。螺钉头和孔槽深度用实物复查。',78,10.,5.75,R,end=181)
    q.line(18,189,196,189,L,.2)
    q.text(18,198,'03   球销螺母    /    AF7 薄开口',11.,B,'Bold')
    x,y=32.,216.
    q.rect(x,y-3.,50.85,6.,MINT,V,.18)
    q.circle(x,y,6.55,WT,V,.2)
    q.circle(x,y,4.1,'',BK,.2)
    tick(q,x,y,1.3)
    dim(q,x,y+14,x+51,y+14,'最大半径 51',B,9)
    q.para(98,210,'头部外径不超 13.1，厚度不超 2.5。柄宽最大 6，摆动时含角点的半径不超 51。',97,10.,5.65,BK,end=224)
    q.para(98,229,'仅表示允许边界。不能照图切出扳手，也没有验证加力能力。',97,10.,5.65,R,end=243)
    q.text(18,252,'另量螺钉槽深、伸出与锁紧空间。具体力矩按供方程序确定。',10.15,R,'Bold')


def verify():
    assert audit(PAPER,dim=MEDIA)==8
    with fitz.open(PAPER)as doc:
        assert len(doc.get_toc())==8
        centres={}
        for p in doc:
            paths=[t[1:]for d in p.get_drawings()for t in d['items']if t[0]=='l']
            words={(round(a.x/U,2),round(a.y/U,2),round(b.x/U,2),round(b.y/U,2))for a,b in paths}
            assert {(11.,84.,11.,184.),(47.,265.,147.,265.)}<=words
            for page_,part,i,x,y in MARKS:
                if page_!=p.number+1:continue
                assert (round(x-1.35,2),round(y,2),round(x+1.35,2),round(y,2))in words or any(
                    max(abs(a.x/U-x+1.35),abs(a.y/U-y),abs(b.x/U-x-1.35),abs(b.y/U-y))<.001 for a,b in paths)
                centres.setdefault((part,i),[]).append([x,y])
        for i in range(1,28):
            group=centres['A21B',i]
            if len(group)==2:assert np.allclose(np.subtract(*group),[116.,0.])
        print(len(MARKS),'crosses',len(centres),'distinct centres, 16 calibration lines')


def main():
    MARKS.clear()
    q=Sheet(PAPER,'A350 / 核对纸','S48',dim=MEDIA)
    plate(q)
    beam(q,0)
    beam(q,1)
    seats(q)
    hood(q)
    veneer(q)
    gauge(q)
    tools(q)
    q.save()
    verify()


if __name__=='__main__':main()
