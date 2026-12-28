"""A350 | J45 dimensioned shop drawings and cold fit-up record. A3 landscape."""
from functools import lru_cache
import json
import math
from pathlib import Path

import fitz

from .j45_model import (D,SET,MOUNTS,BASE,SIZE,DECK,STRIP,HALF,FORK,RECESS,CORE,
                        CUTS,POSE,ROOT,FR,board_holes,contour,model,read,sha)
from .j45_export import tip_slices
from .paper import Sheet,U,BK,T,WT,LG,PB,V,G,R,L,B,GR,WR,P,fmt,audit,width

BOOK=D/'A350-J45.pdf'
FOLDER=ROOT/'build/blender/Jig45'
CARDS=FOLDER/'cards'
STA='断能工装   /   各轴与立柱另有支承   /   图面单位 mm   /   禁止带架上电或通气'
SECTIONS=((1,'起点'),(2,'材料'),(3,'对位'),(4,'底板'),(5,'柱脚'),(6,'立柱'),
          (7,'N2'),(8,'N3'),(9,'N4'),(10,'N5'),(11,'挡边'),(12,'螺钉'),
          (13,'合装'),(16,'末轴'),(17,'拆除'),(19,'计算'),(20,'复测'),(23,'移交'))
GOLD='985F0F'
MINT='DDF3EE'
FOG='E7F1F8'
ROSE='FAECF0'
INDEX=json.loads((D/'Survey.json').read_bytes())
LABELS={s.id:s for s in SET}
HW=read(D/'Fasten.csv')
BOM=read(D/'BOM.csv')
DR=read(D/'Drill.csv')
BL=json.loads((D/'Blender.json').read_bytes())


def go(q,x,y,w,h,n):
    q.c.linkRect('',f'page{n}',(x*U,(q.H-y-h)*U,(x+w)*U,(q.H-y)*U),relative=0,thickness=0)


def bookmark(q,i,k,title,subtitle):
    q.begin(f'J45    /    {k}',title,subtitle,STA,'F4.1')
    assert q.num==i
    current=max(a for a,_ in SECTIONS if i>=a)
    dx=395/len(SECTIONS)
    for j,(n,text)in enumerate(SECTIONS):
        x=13+j*dx
        w=dx-1
        on=n==current
        q.rect(x,268,w,8,BK if on else LG)
        q.text(x+w/2,273.6,text,9.3,WT if on else B,'Bold','C',w-2)
        go(q,x,268,w,8,n)


def pic(q,name,x,y,w):
    return q.img(CARDS/(name+'.png'),x,y,w,w*9/16)


def step(q,x,y,w,k,heading,body,c=R):
    q.rect(x,y,12,10,c)
    q.text(x+6,y+7.35,k,13.,WT,'Mono','C')
    q.text(x+16,y+7.,heading,12.3,c,'Bold',maxw=w-17)
    q.para(x+16,y+15,body,w-17,10.5,5.7,T,end=y+28)


def tick(q,x,y,r=2,c=R):
    q.line(x-r,y,x+r,y,c,.16)
    q.line(x,y-r,x,y+r,c,.16)


def arrow(q,x,y,dx,dy,c=B,l=2.4):
    q.lines([(x,y),(x-dx*l-dy*l*.30,y-dy*l+dx*l*.30),
             (x-dx*l+dy*l*.30,y-dy*l-dx*l*.30)],'',0,True,c)


def dim(q,x,y,X,Y,label,c=B):
    assert abs(x-X)<.001 or abs(y-Y)<.001
    vert=abs(x-X)<.001
    if vert:
        y,Y=sorted((y,Y))
    else:
        x,X=sorted((x,X))
    dx,dy=(0,1)if vert else(1,0)
    a=X-x+Y-y
    q.line(x,y,X,Y,c,.22)
    for u,v,sign in [(x,y,-1),(X,Y,1)]:
        q.line(u-dy*1.6,v-dx*1.6,u+dy*1.6,v+dx*1.6,c,.18)
        arrow(q,u,v,dx*sign,dy*sign,c,min(a*.25,2.15))
    if vert:
        q.text(x-1.9,(y+Y)/2,label,10.,c,'Bold','C',max(17,a-4),90.)
    else:
        q.text((x+X)/2,y-1.8,label,10.,c,'Bold','C',max(15,a-4))


def lead(q,x,y,X,Y,tag,c=B,side='L',sz=9.):
    q.circle(x,y,.72,c)
    q.line(x,y,X,Y,c,.22)
    s=1 if side=='L'else -1
    q.line(X,Y,X+3*s,Y,c,.22)
    q.text(X+4.3*s,Y+1.25,tag,sz,c,'Bold',side)


def profile(q,s,x,y,k,detail=0,labels=True,holes=True,fill=FOG,foot=False):
    # x,y maps the shape's (Y,Z)=(0,0) to a page location.
    _,a,b,r,z=tip_slices(s)[detail]
    points=contour(s,r,z)
    pts=[(x+u*k,y-v*k)for u,v in points]
    q.lines(pts,BK,.34,True,fill)
    q.lines(pts[-3:-1],GOLD if detail==3 else R,.90)
    if not z and holes:
        for u in (-6.,6.):
            q.circle(x+u*k,y-9*k,1.8*k,WT,BK,.30)
            tick(q,x+u*k,y-9*k,1.8*k+1.25)
    if labels:
        q.line(x,y+2,x,y-k*(s.height+8),L,.18,(4,1,1,1))
        for n,(u,v)in enumerate(pts,1):
            a=-1 if n==1 or n>=len(pts)-1 else 1
            q.circle(u,v,.75,GOLD)
            q.text(u+a*2.35,v+1.1,'P'+str(n),8.6,GOLD,'Mono','L' if a>0 else'R')
    return pts


def cover(q):
    bookmark(q,1,'试装架','四点定位架    /    先把腕部装进去，再把工装退出来',
             '用于 Drive 版 W01E 台面，穿插在 H1 至 F4 之间。肩、肘、腕背梁、腕侧板各有一块可替换的 POM-C 托块。')
    pic(q,'Rest',13,37,251)
    q.rect(13,181,251,22,BK)
    for j,(num,name)in enumerate([('53','工装件'),('243','F4 主机件'),('6','借用原孔')]):
        u=19+77*j
        q.text(u,196,num,23,WT,'Mono')
        q.text(u+25,195,name,11.3,'D9C595','Bold')
    q.band(274,37,133,'使用顺序','页码可点击')
    data=[('01','加工并独立复测','先空装。记录台面基准、柱脚边距及五个接触面的实测点。',2),
          ('02','按工序插入定位架','每装好一段，再放相应托柱。严禁以机械臂压入或校正柱脚。',13),
          ('03','退出后再继续总装','F4 停下。按 N5、N4、N3、N2 顺序撤柱，再卸底板、隔套。',17),
          ('04','核对全部 53 件','确认原孔空出，之后按整站工序装后续法兰、线束和入料座。',23)]
    for j,(tag,title,body,p)in enumerate(data):
        y=50+37.9*j
        step(q,274,y,130,tag,title,body,V if j%2 else R)
        q.text(406,y+6.8,f'{p:02}',10,B,'Mono','R')
        go(q,274,y,133,33,p)
    q.notice(13,211,251,46,'先接管重力，再接近工装',
             '由现场负责人隔离并核实电源和气源，释放或可靠约束储能，并独立保持各关节和机件。清空夹挤区。位置变化、阻力异常、支承不明或任一隔离失效都应停止操作。\\n本架只作冷态定位。没有防坠、起吊、制动、人员保护或负载额定能力。图中未画独立支承及手工具。'.replace('\\n','\n'),size=11)
    q.notice(274,211,133,46,'装配角    /    仅作检具基准',
             '按 J1 至 J6 顺序\\n0°   /   45°   /   −60°   /   0°   /   −55°   /   0°\\n不写入示教点，也不下发控制器。'.replace('\\n','\n'),co=B,bg=FOG,size=11)


def stock(q):
    bookmark(q,2,'备料','十种加工件与四种螺钉','数量按一整套。所有尺寸在去毛刺和表面处理后验收。复用的 W01E 及主机零件不计入本表。')
    rows=[]
    for r in BOM:
        d=' × '.join(fmt(float(r['d'+j]))for j in 'XYZ')
        k=r['code']
        if k=='J45-04':
            d='Ø24 × 40'
        elif k.startswith('SH'):
            d='按头下长度选型'
        ref={'01':'04','02':'05','03':'05','04':'05','11':'06','12':'06','22':'07 / 11','23':'08','24':'09','25':'10'}
        rows.append([k,r['description'],r['material'],r['qty'],d,r['total_g'],ref[k[-2:]]if k.startswith('J')else'12'])
    q.tbl(13,38,[31,54,30,16,62,29,24],['代号','名称','用料','件','外形包络','总重 g','详图'],rows,10.5,10.3,em=(0,),align=(3,6))
    for i,r in enumerate(rows):
        go(q,235,48.5+i*10.5,24,10.5,int(r[-1][:2]))
    total=sum(float(r['total_g'])for r in BOM)
    q.text(13,205,'合计    23 件加工件    +    30 颗螺钉',14,BK,'Bold')
    q.text(259,205,f'{total/1000:.3f} kg    /    模型估算',12,R,'Bold','R')
    q.notice(13,216,246,43,'加工基准与表面',
             '铝件可用深灰、酒红和金色标识。定位面、配合面及内螺纹禁止堆积涂层。POM-C 取稳定料，分粗精加工并在相同温度下复测。尖边轻去毛刺，五个接触面不贴胶、不刻字。重量按几何净体积估算，螺钉螺纹外形简化。',size=10.6)
    q.band(270,38,137,'首件加工目标','图内标注优先')
    rules=[('一般外形','±0.10'),('孔中心 X、Y 各向','±0.05'),('通孔与沉孔直径','+0.10 / 0'),('沉孔深','+0.05 / 0'),('板厚、柱脚厚','±0.03'),('垫厚、立柱长、槽深','±0.02'),('六根隔套长度极差','≤0.02'),('板两面平行度','≤0.05 / 全板'),('斜面法向轮廓','±0.04'),('螺纹底孔与深度','见 Drill.csv')]
    q.tbl(270,50,[78,59],['项目','目标 mm'],rules,9.4,10.15)
    q.notice(270,163,137,39,'螺纹加工',
             '内螺纹按公制粗牙，按配套螺钉复核通止规。盲孔有效牙深和钻深分开。螺钉等级、防松与扭矩由现场按实际连接副核定。',co=V,bg=MINT)
    q.notice(270,208,137,51,'按 STEP 配合试制',
             '优先使用单件三维实体和孔表。DXF 各层供投影核对，沉孔、叉口和攻牙不能一次切透。紧配尺寸先做单件，合格后复制。实测超差先复测配合链，禁止以拧紧消差。',size=10.3)

def base_plan(q,x,y,k,world=False,template=False):
    # x and y at SW, X to the right, Y upwards.
    X=lambda u:x+u*k
    Y=lambda v:y-v*k
    q.rect(x,Y(275),240*k,275*k,WT if template else LG,BK,.32,10*k)
    for i,(l,r,b,t,a)in enumerate(CUTS):
        q.rect(X(l+120),Y(t-75),(r-l)*k,(t-b)*k,WT,T,.24,a*k)
        if not template:
            q.text(X((l+r)/2+120),Y((t+b)/2-75)+1.4,'W'+str(i+1),9.5,L,'Mono','C')
    for i,h in enumerate(DR[:14]):
        u,v=float(h['X']),float(h['Y'])
        P,Q=X(u),Y(v)
        if template and q.H==210 and not 31<=Q<=181:
            continue
        if i<6:
            q.circle(P,Q,4.25*k,FOG if not template else'',B,.23)
        q.circle(P,Q,float(h['pilot_or_clear'])*k/2,WT,R if i>=6 else BK,.22)
        tick(q,P,Q,2.8*k,B if i<6 else R)
        if not world:
            q.text(P,Q-5.7*k,(f'W{MOUNTS[i]}'if i<6 and template else f'{i+1:02}'),
                   8.4,B if i<6 else R,'Mono','C')
        elif i<6:
            q.text(P,Q-5.7*k,'#'+str(MOUNTS[i]),8.8,B,'Mono','C')
    if not world:
        return
    for s in SET:
        u=s.x+120
        v=s.y-s.dy-75
        q.rect(X(u-(29 if s.hand>0 else 43)),Y(v+16),72*k,32*k,'',GOLD,.39,3*k)
        q.rect(X(u-29),Y(v+16),58*k,32*k,'',BK,.22,3*k)
        q.rect(X(u-11),Y(v+12),22*k,24*k,ROSE,R,.2)
        q.text(X(u),Y(v)+1.25,s.id,11.6,R,'Mono','C')
        q.line(X(u+31*s.hand),Y(v),X(u+50*s.hand),Y(v),GOLD,.38)
        arrow(q,X(u+51*s.hand),Y(v),s.hand,0,GOLD,3.)
    q.line(X(120),Y(-1),X(120),Y(278),L,.2,(6,1.4,1.,1.4))
    q.text(X(120),Y(282),'X = 0',9.6,T,'Mono','C')


def location(q):
    bookmark(q,3,'装配坐标','W01E 台面上的四根立柱','朝 +Z 观察，X 向右、Y 向上。以 J1 轴线与台面上表面的交点为原点。立柱居中，托面只沿 N5 偏移。')
    base_plan(q,17,245,.707,world=True)
    q.text(17,256,'临时安装板西南角  (−120, 75, 40)     /     金线指示抽垫方向',10.2,T,'Bold')
    q.band(199,37,208,'柱心与接触面','Z0 为 W01E 上表面')
    q.tbl(199,48,[20,21,27,26,26,30,28,30],['编号','工序','柱心 X','柱心 Y','接触 Y','接触 Z','倾角','抽出'],
          [[s.id,s.stage,fmt(s.x),fmt(s.y-s.dy),fmt(s.y),fmt(s.z),fmt(s.angle)+'°','+X'if s.hand>0 else'−X']for s in SET],
          10,10.6,em=(0,7))
    q.band(199,107,208,'沿 X 方向的安装姿态','主机长度单位 mm')
    q.tbl(199,118,[27,40,31,39,35,36],['编号','接触零件','立柱 L','叉槽底 Z','柱脚底 Z','柱脚顶 Z'],
          [[s.id,s.arm,fmt(s.leg),fmt(s.seat),'62','72']for s in SET],8.9,10.1,em=(0,1))
    q.band(199,173,208,'用板边找正黑色柱脚','紧固后复核')
    rows=[]
    for k,v in INDEX['summary'].items():
        rows.append([k,v['edge_x'],fmt(v['gap_x']),v['edge_y'],fmt(v['gap_y']),'量两端'if k!='N3'else'装 N5 前量'])
    q.tbl(199,184,[24,28,35,28,36,57],['编号','X 边','距离','Y 边','距离','时点'],rows,8.35,10.1,em=(0,2,4))
    q.notice(199,232,208,29,'不要量金色拉片',
             'Z67 位置取黑色柱脚外直边。Y 两点相隔 36，X 测点在边中心。核对板边平直、找正平面，记录实测值。N4 将立柱和垫片绕 Z 转半圈，托块方向保持。',co=B,bg=FOG)


def plate(q):
    bookmark(q,4,'J45-01','临时安装板    /    240 × 275 × 14','6061-T6 铝合金，一件。局部 XY 零点在毛坯精加工后外轮廓左下理论交点。所有孔从 +Z 入刀。')
    x,y,k=29,250,.705
    base_plan(q,x,y,k)
    dim(q,x,48,x+240*k,48,'240')
    dim(q,20,y,20,y-275*k,'275')
    tick(q,x,y,3.,R)
    q.text(x+3.,y+6.6,'0,0    /    R10 × 4',9.3,R,'Bold')
    q.text(x+240*k,y+6.6,'红色 M5 贯通    /    蓝色 M4 沉孔',9.4,T,'Bold','R')
    rows=[]
    for i,h in enumerate(DR[:14]):
        wx=float(h['X'])-120
        wy=float(h['Y'])+75
        rows.append([f'{i+1:02}',fmt(float(h['X'])),fmt(float(h['Y'])),
                     'Ø4.6 / Ø8.5 深 4.5'if i<6 else'M5 贯通',
                     f'W01E #{MOUNTS[i]}' if i<6 else f'N{2+(i-6)//2}',fmt(wx),fmt(wy)])
    q.tbl(209,38,[16,24,24,51,35,24,24],['孔','局部 X','局部 Y','通孔 / 沉孔','对应','台面 X','台面 Y'],rows,
          8.1,9.8,em=(0,4))
    q.band(209,168,198,'三处贯通减重窗','坐标框为圆角外包线')
    q.tbl(209,179,[23,37,37,37,37,27],['窗','左 X','右 X','下 Y','上 Y','圆角 R'],
          [[f'W{j+1}',fmt(a+120),fmt(b+120),fmt(c-75),fmt(d-75),fmt(r)]for j,(a,b,c,d,r)in enumerate(CUTS)],8.4,10.)
    q.notice(209,219,198,41,'六个蓝孔与八个红孔用途不同',
             '蓝孔装 M4×60，螺钉头部低于上表面 0.50。红孔按 Ø4.2 底孔攻 M5，贯通后清理出口。安装板底面不贴垫，支在六根等长隔套上。图面缩放，取数用孔表，1∶1 叠图单独提供。',size=10.45)


def footview(q,x,y,k,shim=False):
    edge=43 if shim else 29
    q.rect(x-29*k,y-16*k,(edge+29)*k,32*k,WR if shim else FOG,BK,.34,3*k)
    if shim:
        q.line(x+29*k,y-16*k,x+29*k,y+16*k,GOLD,.22,(2,1))
    for i in [-1,1]:
        q.circle(x+i*21*k,y,(3 if shim else 2.8)*k,WT,B,.28)
        tick(q,x+i*21*k,y,3.8*k,B)
        if not shim:
            q.circle(x,y+i*6*k,4.75*k,ROSE,R,.24)
            q.circle(x,y+i*6*k,2.75*k,WT,R,.23)
            tick(q,x,y+i*6*k,3.7*k,R)
    q.line(x-30*k,y,x+(edge+1)*k,y,L,.14,(4,1,1,1))
    q.line(x,y-17*k,x,y+17*k,L,.14,(4,1,1,1))
    tick(q,x,y,1.6,BK)


def feet(q):
    bookmark(q,5,'J45-02 ～ 04','柱脚、落差垫、隔套','柱脚 4 件、垫片 4 件、等长隔套 6 件。柱脚与垫片以立柱轴线为原点，X 向右，Y 向上。')
    q.band(13,37,179,'02    柱脚    /    t10','局部 XY 投影')
    footview(q,94,97,2.23)
    dim(q,94-29*2.23,54,94+29*2.23,54,'58')
    dim(q,20,97-16*2.23,20,97+16*2.23,'32')
    dim(q,94-21*2.23,142,94+21*2.23,142,'42')
    dim(q,119,97-6*2.23,119,97+6*2.23,'12',R)
    q.tbl(13,150,[25,35,38,81],['方向','孔心 X','孔心 Y','孔与沉孔'],[['−Z','0','±6','2 × Ø5.5 / Ø9.5 深 5.5'],['+Z','±21','0','2 × Ø5.6 通']],9.3,10.,em=(0,))
    q.band(13,188,179,'04    隔套    /    车铣','端面垂直于孔轴')
    q.rect(30,204,28.8,48.,PB,BK,.27)
    for sign in (-1,1):
        q.line(44.4+sign*2.76,204,44.4+sign*2.76,252,B,.21,(2,1))
    dim(q,23,204,23,252,'40')
    dim(q,30,259,58.8,259,'Ø24')
    q.circle(85,229,14.4,LG,BK,.35)
    q.circle(85,229,2.76,WT,B,.3)
    tick(q,85,229,5)
    q.para(108,210,'Ø4.6 贯通。六件同批配车，长度 40 ±0.02。配组极差不大于 0.02。\\n同一根 M4×60 依次穿过安装板和隔套，旋入 W01E。'.replace('\\n','\n'),81,10.4,6.,T,end=256)
    q.band(205,37,202,'03    落差垫    /    t8','长端伸出柱脚 14')
    footview(q,289,97,2.23,True)
    dim(q,289-29*2.23,54,289+43*2.23,54,'72')
    dim(q,216,97-16*2.23,216,97+16*2.23,'32')
    dim(q,289-21*2.23,142,289+21*2.23,142,'42')
    dim(q,289+29*2.23,142,289+43*2.23,142,'14',GOLD)
    q.tbl(205,150,[38,35,38,91],['方向','孔心 X','孔心 Y','孔与外角'],[['+Z','±21','0','2 × Ø6 通，四角 R3']],9.3,10.,em=(0,))
    q.text(205,179,'柱脚同为 R3。沉孔在柱脚下表面。俯视投影用红圈标出其位置。',10.,T)
    q.notice(205,188,202,31,'先在台外放平检查',
             '柱脚底部两颗 M5×16 须低于底面，头部名义低 0.50。柱脚不能压住垫片边缘或卷屑。四片垫同厚 8 ±0.02，工作面不得贴标。',co=B,bg=FOG)
    q.notice(205,225,202,36,'严禁省去落差垫后沿用 M5×30',
             '厚 8 的落差垫是抽出空间的一部分。漏装会改变托架高程和螺钉伸出量。两颗 M5×30 完全退出后才能向外抽垫，另托柱重，避免手伸到柱脚下面。',size=10.3)

def fork_detail(q,x,y,k):
    # XZ at local Y=+6. y on page is the top of the fork.
    e,b,h=11*k,FORK*k/2,9*k
    for a in [-1,1]:
        q.rect(x-e if a<0 else x+b,y,e-b,18*k,PB,BK,.32)
    q.rect(x-e,y+18*k,2*e,4.6*k,PB,BK,.32)
    q.line(x-b,y+18*k,x+b,y+18*k,BK,.37)
    q.rect(x-e,y+h-1.25*k,e-b,2.5*k,WT,B,.2)
    q.rect(x+b,y+h-1.7*k,e-b,3.4*k,WT,B,.2)
    q.rect(x+e-RECESS*k,y+h-3.25*k,RECESS*k,6.5*k,WT,R,.28)
    q.line(x-e-3,y+h,x+e+3,y+h,L,.16,(3.,1,1,1))
    q.line(x-e-3,y+22.6*k,x+e+3,y+22.6*k,BK,.22)
    dim(q,x-b,y-5.5,x+b,y-5.5,'7.15')
    dim(q,x+e+6.,y,x+e+6.,y+18*k,'18')
    dim(q,x-e,y+27*k,x+e,y+27*k,'22')


def post(q):
    bookmark(q,6,'J45-11 / 12','两种长度，共用一套叉口与底孔','局部 +X 为沉孔入刀面。N4 安装时铝柱旋转 180°，故整机上从 −X 上螺钉。远耳从外侧攻 M3 通牙。')
    q.band(13,37,122,'立柱    /    以 L150 为例','XZ 与 YZ')
    k=1.1
    y=236.
    for x,a in [(45.,11.),(101.,12.)]:
        q.rect(x-a*k,y-150*k,a*2*k,150*k,LG,BK,.32)
        if a==11:
            q.rect(x-FORK*k/2,y-150*k-.14,FORK*k,18*k+.14,WT,BK,.23)
            dim(q,x-a*k,y+8,x+a*k,y+8,'22')
            dim(q,23,y-150*k,23,y,'L = 150 或 170')
        else:
            for v in [-6.,6.]:
                X=x+v*k
                q.circle(X,y-141*k,3.25*k,ROSE,R,.24)
                q.circle(X,y-141*k,1.7*k,WT,B,.19)
                tick(q,X,y-141*k,4.,B)
                for t in [-1.,1.]:
                    q.line(X+2.1*t*k,y-16*k,X+2.1*t*k,y,B,.16,(2.,1.))
            dim(q,x-a*k,y+8,x+a*k,y+8,'24')
            dim(q,x-6*k,y-150*k-6,x+6*k,y-150*k-6,'12')
            dim(q,127,y-150*k,127,y-141*k,'9')
        q.line(x,y+2,x,y-142*k,L,.18,(3.,1.,1.,1.))
        q.text(x,257,'XZ' if a==11 else 'YZ',11.6,BK,'Mono','C')
    q.band(145,37,110,'叉口剖面    /    Y = +6','Z 向上')
    fork_detail(q,199,60,3.95)
    q.text(147,176,'−X    M3 通牙',9.5,B,'Bold')
    q.text(252,176,'Ø6.5 沉孔    +X',9.5,R,'Bold','R')
    q.band(145,186,110,'底面孔心    /    XY 投影')
    x=200.
    q.rect(x-25.3,199.,50.6,55.2,LG,BK,.31)
    for v in [-1,1]:
        q.circle(x,226.6+v*13.8,4.83,WT,B,.25)
        tick(q,x,226.6+v*13.8,6.,B)
    dim(q,163,212.8,163,240.4,'12')
    q.text(x,261,'X0   /   Y ±6',9.8,B,'Mono','C')
    q.band(267,37,140,'先确定长度，再以顶面定位横孔')
    q.tbl(267,49,[35,22,23,26,34],['零件','L','数量','孔心 Z','所在柱'],[['J45-11','150','3','141','N2/4/5'],['J45-12','170','1','161','N3']],9.7,10.4,em=(0,))
    notes=[('01','底孔从 −Z 钻入','两处 Ø4.2 深 16，M5 有效牙 13。底面与柱身轴线的垂直偏差目标不大于 0.03 / 100。'),
           ('02','叉槽沿 Y 贯通','宽 7.15 +0.05 / 0，居中。深 18 ±0.02。槽底两角清根，托块要能落到基面。'),
           ('03','横孔以槽底为基准','Y = ±6，离槽底 9。近耳 Ø3.4 通，沉孔 Ø6.5 深 3.35。远耳同轴 Ø2.5 底孔，攻 M3 通。'),
           ('04','检查托块侧隙','托块舌宽 7，单侧名义间隙 0.075。先轻配，再查螺钉头不凸出。不可拧弯叉耳夹紧塑料。')]
    for i,(k,t,s)in enumerate(notes):
        step(q,267,87+i*37,140,k,t,s,B if i<2 else R)
    q.text(267,253,'横孔贯穿单耳 7.425。螺钉为 M3×16。',10.7,R,'Bold')


def tip(q,s):
    n=s.axis+5
    key=s.id
    image={2:'Cheek',3:'Elbow',4:'Roll',5:'Nose'}[s.axis]
    bookmark(q,n,s.pad,key+'    /    '+s.arm+' 斜面托块',
             'POM-C 一件。局部坐标轴与台面同向，原点在叉槽底中心。观察 +X 侧，图面 Y 向右、Z 向上。坐标比尺上读数优先。')
    k=2.53
    x=67
    y=237.
    q.band(13,37,111,'YZ 轮廓','接触面用红线')
    profile(q,s,x,y,k)
    dim(q,17,y,17,y-s.height*k,fmt(s.height))
    dim(q,x-STRIP*k,y+10,x+STRIP*k,y+10,'23.8')
    q.text(x,259,'斜面中点高 H    /    非毛坯最高点',9.8,T,'Bold','C')
    q.band(134,37,101,'轮廓点    /    mm','闭合')
    pts=contour(s)
    q.tbl(134,49,[22,40,39],['点号','Y','Z'],
          [[f'P{i+1}',fmt(u,5),fmt(v,5)]for i,(u,v)in enumerate(pts)],9.4,10.4,em=(0,))
    q.tbl(134,124,[52,49],['尺寸项','标称值'],
          [['接触斜面角',fmt(s.angle)+'°'],['斜面中心 Y',fmt(s.dy)],['斜面长度','13'],['舌厚 X','7   +0 / −0.03'],
           ['孔心 Y','±6'],['孔心 Z','9'],['通孔','2 × Ø3.6'],['立柱编号',s.column]],9.,10.,em=(1,))
    q.notice(134,213,101,47,'叉槽底为基面',
             'Z0 处应完全落座。两个孔都从局部 +X 穿通 7 厚舌部。孔心公差目标 ±0.03，防止螺钉代替槽底承托。',co=B,bg=FOG)
    pic(q,image,245,38,162.)
    q.text(245,137,s.arm+'    /    '+s.stage+' 后就位',12,R,'Bold')
    q.text(407,137,'装配视角',9.7,T,'Cn','R')
    q.tbl(245,144,[65,48,49],['W01E 基准','柱轴线','接触中点'],
          [['X',fmt(s.x),fmt(s.x-.75 if s.axis==2 else s.x)],['Y',fmt(s.y-s.dy),fmt(s.y)],
           ['Z  槽底与接触面',fmt(s.seat),fmt(s.z,5)]],9.3,10.2,em=(2,))
    messages={
      2:('外侧带挡边，必须另看第 11 页','本页是主托面的 A 段。X = −3.5 至 +2。其余三个截面共同形成退刀槽与右侧定位唇，四段连成一体。先核对 A21 线夹孔，避免顶住螺纹边缘。'),
      3:('辨认 170 长柱','与 N4 同为 −15°，但高度和位置不同。柱心 Y239，斜面高 63.183。检查 A32 的邻近侧面，模型间隙 2.021。'),
      4:('转柱不转托块','N4 抽垫方向为 −X。铝柱和带拉片的垫片旋转 180°，托块仍按图放置。装 J5 前复核转子方向以及外壳净空。'),
      5:('柱心 Y319，托面 Y325','唯一偏心 6 的斜托块。斜面较陡，先查两端高度，再检查与 A53 和螺钉的空隙。退出时竖降 7，只产生约 2.39 的法向分离。')}
    title,body=messages[s.axis]
    q.notice(245,190,162,49,title,body,size=10.5)
    q.text(245,250,'CNC 取数    /    STEP/'+s.pad+'.step',10.4,B,'Bold')
    q.text(245,258,'孔表与截面坐标    /    Drill.csv    ·    Vertices.csv',9.4,T)
    if s.axis==2:
        go(q,245,190,162,49,11)


def lips(q):
    s=SET[0]
    bookmark(q,11,'J45-22','N2 侧挡边    /    一件料上的四段截面',
             '挡边朝整机 +X。共同坐标系不变。沿 X 分段加工，B、C 连接成宽 2 的避角。A 到 D 是单件的不同位置。')
    for i,(name,a,b,r,z)in enumerate(tip_slices(s)):
        x=13+i*99.
        q.band(x,37,94,name[1]+'    /    X '+fmt(a)+' 至 '+fmt(b),color=R if i in (0,3)else B)
        profile(q,s,x+47,149,1.47,detail=i,labels=False,fill=FOG if i<3 else WR)
        q.text(x+47,158,'Z 底 '+fmt(z)+'     /     n '+('+' if r>0 else'')+fmt(r),10.3,T,'Bold','C')
    q.band(13,168,190,'沿接触面法线的剖面','斜面中心 U = 0')
    x,y,k=82,204,10.4
    run=[(-3.5,-4.5),(-3.5,0),(2,0),(2,-1.4),(4,-1.4),(4,3.4),(7.5,3.4),(7.5,-4.5)]
    q.lines([(x+u*k,y-v*k*.55)for u,v in run],BK,.35,True,FOG)
    q.rect(x-4*k,y-3.9*k*.55,8*k,3.9*k*.55,ROSE,R,.28)
    q.text(x,y-8,'A21    /    8',12.,R,'Bold','C')
    q.line(x,y-24,x,y+29,L,.19,(3.,1.,1.,1.))
    dim(q,x-3.5*k,237,x+2*k,237,'5.5')
    dim(q,x+2*k,237,x+4*k,237,'2')
    dim(q,x+4*k,237,x+7.5*k,237,'3.5')
    q.text(13,249,'右肩高 3.4，退刀槽低 1.4。X 向与法向示意采用不同比例。',10.2,BK,'Bold')
    q.text(13,258,'舌顶 Z18 以下 X 宽 7，外伸段从 Z21 起，与叉口顶部相距 3。',10.,T)
    q.band(212,168,195,'其余顶边坐标    /    YZ','下段沿用第 07 页')
    rows=[]
    for key,i in [('B / C',1),('D',3)]:
        _,_,_,r,z=tip_slices(s)[i]
        for j,(u,h) in enumerate(contour(s,r,z)[3:-1],4):
            rows.append([key,'P'+str(j),fmt(u,5),fmt(h,5),'台阶点' if i==3 and j==4 else '斜面端点'])
    q.tbl(212,179,[36,24,41,44,50],['截面','点','Y','Z','说明'],rows,8.3,10.,em=(0,1))
    q.notice(212,235,195,26,'避开 A21 两个 M3 线夹孔',
             '挡边沿面长 13，设计检查区 44.2 mm²。孔中心在局部 U99 和 U117。靠近斜面最窄处用小刀分层清根，不能削短 D 段的台阶。',size=9.9)

def tools(q):
    bookmark(q,12,'工具与紧固','六段合装    /    一共 59 个进刀位置','工装 30 处，主机新增或操作的螺钉 29 处。下表方向为螺钉头所在侧，沿轴线向内装入。入牙为几何进入量。')
    q.band(13,37,394,'工装    /    先分四组预装柱脚、立柱和托块','明细见 Fasten.csv')
    head=['位置','代号示例','规格','数量','头侧','内六角','夹持厚','入牙','可用深','要点']
    rows=[['临时安装板','J45-01.01','M4×60','6','+Z','3','49.5','10.5','16','用原 W01E 孔，配 40 高隔套'],
          ['柱脚底部','N2-Foot.01','M5×16','8','−Z','4','4.5','11.5','13','先从底部装入，确认头下沉'],
          ['叉口侧面','N2-Leg.03','M3×16','8','±X','2.5','11.225','4.775','7.425','仅 N4 从 −X 插入，限位用'],
          ['柱脚外侧','N2-Foot.03','M5×30','8','+Z','4','18','12','14','垫片完全就位后再装两颗']]
    q.tbl(13,48,[47,48,32,22,25,25,29,23,27,116],head,rows,9.25,10.2,em=(2,7))
    q.band(13,103,394,'主机    /    最后阶段的轴向进刀','按原工序安装，不重复申购')
    access=read(D/'Access.csv')[30:]
    unique=list(dict.fromkeys(x['stage']for x in access))
    moves=json.loads((D/'Infeed.json').read_bytes())['stages']
    out=[]
    for name,stepdata in zip(unique,moves):
        s=[r for r in access if r['stage']==name]
        a=s[0]
        out.append([name,a['screw']+' ~ '+s[-1]['screw'][-2:],a['into'],'M'+a['M']+'×'+a['L'],len(s),
                    '+X'if stepdata['start_x']>0 else'−X','+X'if float(a['dir_X'])>0 else'−X',a['key_AF'],a['engaged'],
                    'Ø'+fmt(float(a['shaft_D']))])
    q.tbl(13,114,[31,68,44,45,25,42,38,34,34,33],
          ['工序','紧固件代号','拧入','规格','颗','组件进入侧','进刀侧','内六角','入牙','杆包络'],out,9.5,10.4,em=(0,5,6))
    q.notice(13,190,191,36,'进件和进刀并不总是同向',
             'R5 滚转子装配从 −X 接入，但 A31.08 至 .11 要在 +X 上螺钉。R7 则从 +X 接入，紧固从 −X 进行。装前保留两侧各 200 的平移空间，并另留支承和手工具空间。')
    q.notice(211,190,196,36,'直杆工具包络',
             '按直轴检查。M5 配 Ø7 杆，M3、M4 配 Ø6 杆。手柄模型 Ø18、长 50，柄前端距螺钉承压面 75。实物批头、套筒和扭矩扳手转动空间另核。',co=B,bg=FOG)
    q.notice(13,232,394,29,'按编号测量',
             '安装前量螺钉的头下长度、头高和接收件实际有效牙深。旋合不顺或底孔先触底时立即停下。先确认两面贴合和沉孔朝向，再按现场核定的紧固规范执行。带垫圈、带胶或替代头型都需重算长度与工具空间。',co=V,bg=MINT,size=10.6)


GUIDES=[
 ('H1 立基准与 H3 装肩','先独立空装并测量，撤下各柱，保留底板。冷态托住 H2 总成，确保肩轴与肘轴角度受控。',
  [('Deck','H1','架高与避让','六根隔套对入原台面孔。放入底板，依孔号装六颗 M4×60，逐根核实压实。','W22-4 到板底名义 3.2，K02 到边 4。原台面不得另行扩孔。'),
   ('H3','H3','上臂从 +X 送入','装入 A12。独立托住 H2 子装配，沿 X 负向平移至肩输出面。','从 +X 装 A21 的六颗 M4×25。A21 从肩向肘上扬 45°。')],
  ('N2 就位','以外部支承保持姿态。从 +X 送入已组装的 N2，先低 7 经过侧缘，再提至名义位置，拉片从 +X 插入。完全就位后才装两颗 M5×30。挡边避让见第 11 页。')),
 ('H4 定肘与 R5 接滚转组件','H3 上方装入 N2 后进入本页。H4 至 R5 保留 N2、N3，其余柱位空出。J4 子装配在独立工位完成 R1 至 R4。',
  [('Elbow','H4','肘输出与侧板','J3 相对角 −60°，A31 的轴线朝前下倾 15°。A22 和 A31 从 +X 就位。','从 +X 装六颗 M4×20，确认 A31 留出接滚转座的横孔。按第 08 页放入 N3。'),
   ('R5','R5','前臂内侧平移','按 −X 侧预留 200 的平移空间。靠向 A31 前检查 M4 插头与底座方向。','从相反的 +X 侧装四颗 M4×12。核 A32 与 N3 托块的实际间隙。')],
  ('单独保持 J4','此时还没有 N4。滚转轴的计算残余力矩约 0.173 N·mm。不要假定小力矩意味着关节不会转动，保持独立约束直到该阶段结束并完成交接。')),
 ('R6 定腕背梁与 R7 装 J5','本页采用 N4 反向安装。N5 尚未加入。两侧需留出承托、松脱和检查余量。',
  [('Roll','R6','A42 从 −X 进入','从 −X 向 A41 侧面接近，先装靠近滚转端的三颗 M4×12。','放入 N4 前辨别柱和托块的方向。沿 −X 侧送入，下端拉片留在 −X 侧。'),
   ('R7','R7','J5 定侧朝向','独立保持 J5 输出，RS00 从 +X 进入。确认 M5 插头方向后从 −X 紧固。','用 A42 其余四孔装四颗 M3×8。不要把 M5 插头编号误读为螺纹规格。')],
  ('留出插头和腕托的空间','J5 定侧与 N4 托块的标称最小空隙 2.310。实物有变形、额外接头或尾线干涉时，应退出重新定位。确认前不将 F1 至 F3 的总成推入。')),
 ('F4 腕部合装与插头避让','F1 至 F3 在台外完成，J6 有独立承托。A51 与装好的末轴总成一起从 +X 进入。J5 保持 −55°。',
  [('F4','F4','整体对准后平移','检查 A51、A52、A53 的定向和六孔相位。沿 X 负向送入，不以插头或末轴转子作支点。','用 +X 侧的六颗 M3×12 贯穿 A51 装到 J5R，核实有效牙深。'),
   ('Plug','M5','金色为插头模型','在装配角下，M5 与 A53 最近点约 6.057。送入途中还需检查 A54。','F4 的直线行程中，A54 对 M5 的 45 次计算里最近一次出现在距终点约 24.61 处。')],
  ('最后放入 N5','N5 的斜面角为 −70°，不得把这一个数当成 J5 相对角。柱轴 Y319，接触中点 Y325。保持独立支承，复查四个托面和 N2 侧挡边，按本册先撤工装再继续装法兰。'))]


def guides(q):
    for n,(title,sub,clips,tail)in enumerate(GUIDES,13):
        bookmark(q,n,'合装顺序',title,sub)
        for j,(img,key,what,text,notes)in enumerate(clips):
            x=13+j*200
            pic(q,img,x,37,194.)
            q.rect(x,146.2,194,12,BK)
            q.text(x+4,154.6,key,14,'E2B65D','Mono')
            q.text(x+21,154.5,what,12.4,WT,'Bold')
            q.para(x,169,text,190,11.15,6.45,T,end=182)
            q.para(x,190,notes,190,10.95,6.3,BK,end=208)
        q.notice(13,218,394,40,tail[0],tail[1],size=11.6)


def takeout(q):
    bookmark(q,17,'卸载与退出','拆下第一根柱    /    以 N5 为例','F4 之后停下。外部支承独立接管各关节、子装配和柱重。所有操作在夹挤区外完成。工具与独立支承在图中省略。')
    items=[('Feet','01','柱脚卸钉','只卸 N5-Foot.03 和 .04 两颗 M5×30，两颗底部 M5×16 随柱走。确认柱重和臂重都已接管。'),
           ('Tab','02','抽出金色垫片','沿 +X 退出 152。两颗紧固螺钉必须取净。保护垫片两面，不撬动主机。'),
           ('Drop','03','再降 7','确认垫片离开。用外部支承控制下降，切勿自由落下。检查腕托与 A52 分离。'),
           ('Right','04','离板 1，移出 152','柱脚保留 1 的理论净空。保持竖直沿 +X 退出。间隙不足先停下，不能磨着板面抽出。')]
    for i,(im,key,t,s)in enumerate(items):
        x=13+200*(i%2)
        y=38+92*(i//2)
        pic(q,im,x,y,117.)
        c=R if i in (0,2)else V
        q.text(x+123,y+8,key,18,c,'Mono')
        q.text(x+123,y+19,t,11.5,BK,'Bold',maxw=69)
        q.para(x+123,y+28,s,71,10.6,6.,T,end=y+69)
        q.line(x,y+78,x+194,y+78,GR,.3)
    q.notice(13,221,394,39,'保留独立支承，禁止以抽垫代替卸载',
             'N5 是最陡的托面。竖直下降 7 产生约 2.39 的法向间隙，夹角和误差都会影响实际可用距离。空载接近或装入时按相反路径操作。确认两个落差垫孔对准后才能安装紧固螺钉。',size=11.6)
    bookmark(q,18,'撤架','逆序退柱与移出底板','每根柱都要重复第 17 页的四步。本页的立柱移出图中，外侧两颗 M5×30 和金色垫片已取走。')
    for i,(tag,k,side,key,msg)in enumerate([('Left','N4','−X','A42','先看 J5 定侧是否已经离开托面。'),
              ('Upper','N3','+X','A31','独立保持前臂与滚转，避开 A32。'),
              ('Lower','N2','+X','A21','侧挡唇让过下缘，留意回转与肩轴。')]):
        x=13+133*i
        pic(q,tag,x,38,128.)
        q.text(x,120,k+'    /    '+key+'    /    '+side,12.3,R,'Bold')
        q.para(x,128,msg,127,10.3,5.6,T,end=136)
    pic(q,'Exit',13,145,195.)
    q.band(216,145,191,'撤板    /    两段操作')
    step(q,216,158,190,'01','先托住安装板','取净六颗 M4×60，确认隔套全部留在台面。整板向上移 10，保持下表面 Z50。',R)
    step(q,216,192,190,'02','沿 +Y 退出 390','沿工作台前方移出，提前布置独立承接。每根隔套先提 46，再向 +Y 取出。',B)
    q.notice(216,226,191,33,'停在第 23 页的清点表',
             '确认六个借用孔空出且完好。清点后再移交法兰工序。真实工作台边缘、承托和邻近障碍需现场核实。',size=10.3)

def verify(q):
    bookmark(q,19,'计算范围','接触反力与最小空隙    /    仅为首件检查选点',
             '零摩擦点接触。只列 J2 及以远构件的质量，按受力面中心法向解静力平衡。现场有独立支承时，实际分担载荷会不同。')
    phases=json.loads((D/'Loads.json').read_bytes())['stages']
    q.band(13,38,222,'分阶段反力    /    N','末列为单侧定位唇')
    rows=[]
    for a in phases:
        d=dict(zip(a['labels'],a['centre_N']))
        rows.append([a['stage'],a['arm_count'],f"{a['moving_kg']:.3f}"]+[f'{d[k]:.3f}'if k in d else'—'for k in ('N2','N3','N4','N5','N2-X')])
    q.tbl(13,49,[23,23,28,28,28,28,28,36],['工序','件','kg','N2','N3','N4','N5','N2-X'],rows,8.2,10.,em=(0,7))
    q.band(13,116,222,'F4 偏差情形    /    N','不作为承载额定数据')
    rows=[]
    for r in read(D/'Loads.csv')[-5:]:
        rows.append([r['stand']]+[fmt(float(r[k]),3)for k in ('mass_lo_N','mass_hi_N','cases_lo_N','cases_hi_N')]+[r['cases_negative']])
    q.tbl(13,127,[29,35,36,38,38,46],['托面','质量下界','质量上界','合并最低','合并最高','出现负值组数'],rows,8.2,10.,em=(0,3))
    q.para(13,185,'各件质量独立变化 ±10%。测算每一姿态时，四个接触中心沿面内两轴各移 ±1，侧挡沿斜面移 ±1、沿高度移 ±0.6。F4 共 1,024 组角点。范围只覆盖所列假设和角点。',221,10.4,6,T,end=205)
    q.notice(13,209,222,49,'为何仍要支承',
             '未包含冲击、磁阻、减速器摩擦、操作力、紧固预载、塑料蠕变和台面变形。N2 处在 F4 的柱脚附加弯矩约 2.76 N·m，不能依靠松放的垫片来抵住。剩余自由度要独立约束。',size=10.65)
    q.band(245,38,162,'名义净距    /    mm','不含 W01E 配合面')
    close=sorted([(float(r['distance_mm']),r['host'],r['stand'])for r in read(D/'Near.csv')if float(r['distance_mm'])>.0001])
    q.tbl(245,49,[53,68,41],['主机','工装','空隙'],[[h,k,fmt(d,4)]for d,h,k in close],8.25,10.1,em=(2,))
    q.band(245,132,162,'J5 插头对尾座','只查 MP-XT22 代理模型')
    q.para(245,147,'装配角 −55° 处对 A53 为 6.057。旧候选 −30° 处与 A53 重叠 210.106 mm³，弃用。F4 水平送入行程中 A54 对插头的连续下界为 4.437。',161,10.4,6.,T,end=169)
    q.para(245,175,'另查 J5 在 −106° 至 −51° 的 111 个角度。扣除插值位移和数值余量，所查插头与末轴刚体组的名义下界为 3.163。线束、应力消除套和工具另核。',161,10.4,6.,T,end=198)
    q.notice(245,209,162,49,'首件需要实物验证',
             'F4 单姿态核查 43,660 对实体。六段沿 X 送入共 14,636 对，17 对需按区间再查。退出的 80 个分段包络只代表所示路径。模型不能保证现场安全。',co=B,bg=FOG,size=10.6)


def witness(q):
    bookmark(q,20,'复测方法','空载测量    /    12 个柱脚边距和 25 个托面点',
             '测量时不装机械臂，按 W01E 坐标找正。用测量端球心已补偿的表面坐标或光学坐标。装回后按工序复核边距和实际接触。')
    q.band(13,38,181,'每个面取五点','C 为中点，点表见第 22 页')
    x,y=103,94
    q.rect(x-65,y-35,130,70,FOG,BK,.32)
    q.line(x-72,y,x+72,y,L,.2,(3.,1.))
    q.line(x,y-40,x,y+40,L,.2,(3.,1.))
    for k,i,j in [('C',0,0),('A',-1,-1),('B',1,-1),('D',-1,1),('E',1,1)]:
        u=x+i*45
        v=y-j*25
        q.circle(u,v,2.,WT,R,.38)
        tick(q,u,v,2.75,R)
        q.text(u+4,v-1.7,k,11.5,R,'Mono')
    q.line(x-54,y+28,x-38,y+28,B,.28)
    arrow(q,x-38,y+28,1,0,B)
    q.text(x-36,y+29.3,'+U',9.4,B,'Mono')
    q.line(x-58,y-18,x-58,y-29,B,.28)
    arrow(q,x-58,y-29,0,-1,B)
    q.text(x-60,y-22,'+V',9.4,B,'Mono','R')
    q.para(13,142,'沿斜面前进方向为 +U，主托面上 +V 取台面 +X，N2-X 侧面上 +V 指向斜面上法向。四角 U 为 ±4.5。V 的半跨度在 N2 为 1.8，在 N3 至 N5 为 2.5，在 N2-X 为 1。',180,10.35,6.,T,end=164)
    q.band(13,174,181,'建议复测门限','设计目标')
    limits=[['柱脚三处边距各自偏差','±0.10 mm'],['同脚 Y 两端差的绝对值','0.10 mm'],['接触点法向偏差','±0.10 mm'],['测点切向漂移上限','0.25 mm'],['同一面五点法向极差','0.06 mm'],['一阶等效角差上限','0.30°']]
    q.tbl(13,185,[120,61],['项目','超过即复测'],limits,10.12,10.6,em=(1,))
    q.band(204,38,203,'工作台旁的检查顺序','无需连接主机')
    flow=[('01','定位安装板','复测板边与台面基准。记录测温、仪器和样件编号。N3 的两处 Y 边距在装入 N5 之前量。'),
          ('02','只改最后四列实测栏','复制 Blank.csv。GAP 行只填 meas_gap，XYZ 行只填 meas_X、meas_Y、meas_Z。保留参考列，单位 mm，UTF-8。'),
          ('03','查原因，再复测','先查脚边距，再查五点极差和面中心。若 N5 的 Y 方向偏 0.10，法向就会变化约 0.094。不要把实测 Z 差直接当成法向误差。')]
    for i,(n,t,s)in enumerate(flow):
        step(q,204,52+i*38,203,n,t,s,B if i==1 else R)
    q.rect(204,167,203,38,BK)
    for i,t in enumerate(['python -m a350 jig45 N5','python -m a350 jig45 --fit Run01.csv','python jig45.py --example']):
        q.text(210,177+i*9.5,t,11.9,WT if i<2 else 'EAC987','Mono')
    q.notice(204,212,203,46,'第三行命令在离线包根目录使用',
             '近似计算把五个面中心的法向偏差换算成 J1 至 J5 等效角差，只为定位误差来源。J6 不受该工装限制。缺项、重复、标称值被改或出现越界时请重新测量，不以脚本输出代替实物验收。',size=10.7)


def fields(q):
    q.text(13,43,'样件号 __________________     操作人 __________________     日期 __________________     仪器编号 __________________     温度 ______ °C     坐标系 __________________',11.2,BK,'Bold',maxw=394)


def records(q):
    bookmark(q,21,'实测记录 1 / 2','柱脚边距与连接面','表中 XYZ 为测点所在的柱脚边。GAP 记录到相应安装板边缘的正距离。对面量取会造成误判。')
    fields(q)
    rows=[]
    for r in INDEX['rows'][:12]:
        rows.append([r['id'],r['edge'],*map(fmt,r['ref']),'','','',''])
    q.tbl(13,52,[36,27,30,30,30,37,47,46,84,27],
          ['点号','板边','X','Y','Z','标称距','实测距','复测距','备注','核对'],rows,9.6,10.3,em=(0,5),box=True)
    q.band(13,186,394,'装入前逐柱记录','紧固和独立承托由现场负责人确认')
    q.tbl(13,197,[32,51,50,62,72,100,27],
          ['柱号','槽底 Z','两叉净距','托块舌厚','扣合与头部凹入量','实际使用的紧固工艺与验收记录','核对'],
          [[s.id,'','','','','',''] for s in SET],10,10.3,box=True)
    q.text(13,257,'X 测点在柱脚端面中心。YL、YR 取柱轴线左、右各 18 的同一条 Y 边。单位 mm。',10.3,T)
    bookmark(q,22,'实测记录 2 / 2','托面坐标记录    /    每面五点',
             '按 W01E 绝对坐标记录。前三列尺寸为标称接触点。N2-X 在 A21 的 +X 侧，测量前校核探球半径与可达性。')
    fields(q)
    rows=[]
    for r in INDEX['rows'][12:]:
        rows.append([r['id'],*[f'{x:.4f}'for x in r['ref'][:3]],'','','','',''])
    q.tbl(13,49,[40,37,40,40,56,56,56,46,23],
          ['测点','X','Y','Z','实测 X','实测 Y','实测 Z','复测','签'],rows,7.75,9.8,em=(0,),box=True)
    q.text(13,259,'C、A、B、D、E 的方向见第 20 页。录入电子版时不要将四舍五入的标称值覆盖原表。',10.1,T)


def transfer(q):
    bookmark(q,23,'撤架清点','F4 交接    /    退回 53 件并复核六个原孔','按分组放回收纳盒，记录实际数。工装全部撤下、受力状态确认后，再按原装配文件继续。')
    pic(q,'Clear',13,37,204)
    q.band(13,160,204,'交接条件','逐项确认')
    rows=[['各轴、末端和主机有独立支承，动力与气源隔离仍然有效',''],
          ['工装清点完毕，W01E 孔 13、14、15、18、19、20 完好',''],
          ['A21、A31、A42、A52 接触边无挤伤、涂层脱落或碎屑',''],
          ['插头方向及各轴装配状态已记录，台面孔内无异物',''],
          ['后续法兰、腕部线束和托盘不会与临时工装共存','']]
    q.tbl(13,171,[185,19],['现场检查','核对'],rows,10.1,10.6,box=True)
    q.text(13,246,'接收人 ________________________    日期 ________________________',10.9,BK,'Bold')
    q.text(13,257,'现场记录或不合格项编号 _____________________________________',10.6,T)
    rows=[[r['code'],r['description'],r['qty'],'','']for r in BOM]
    q.tbl(228,37,[36,65,21,37,20],['代号','名称','应有','实收','核对'],rows,10.3,9.8,em=(0,2),box=True)
    q.notice(228,200,179,30,'主机接收位置',
             '使用 Stages 工序卡 O09、O10 核对 F4 至 F6。J45 只在合装途中使用，不计入运行负载。',co=V,bg=MINT)
    q.text(228,240,'风险参考    /    点击查看原文',10.3,T,'Bold')
    links=[('OSHA   ·   机器人意外运动与夹挤','https://www.osha.gov/otm/section-4-safety-hazards/chapter-4'),
           ('OSHA   ·   能量隔离与储能约束','https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147')]
    for j,(t,href)in enumerate(links):
        y=249+8*j
        q.text(228,y,t,10.3,B,'Bold')
        q.c.linkURL(href,(228*U,(q.H-y-2)*U,391*U,(q.H-y+5)*U),relative=0,thickness=0)


def finalize(src,out,count):
    with fitz.open(src)as doc:
        assert len(doc)==count
        doc.rewrite_images(quality=93)
        doc.save(out,garbage=4,deflate=True,no_new_id=True)
    assert audit(out)==count
    with fitz.open(out)as doc:
        pages=[(p.number+1,p.get_links())for p in doc]
        assert all(len(v)>=len(SECTIONS)for _,v in pages)
        for n,links in pages:
            for i,u in enumerate(links):
                if u['kind']==fitz.LINK_URI:
                    assert n==count and u['uri'].startswith('https://www.osha.gov/')
                    continue
                if u['kind']==fitz.LINK_NAMED and u.get('view')=='Fit':
                    target=int(u['page'])
                    assert f"{doc[target-1].xref} 0 R /Fit" in doc.xref_object(u['xref'])
                else:
                    assert u['kind']==fitz.LINK_GOTO
                    target=1+u['page']
                assert 1<=target<=count
                if i<len(SECTIONS):
                    assert SECTIONS[i][0]==target
        assert len(doc.get_toc())==count
        print('links',sum(len(v)for _,v in pages),'MB',round(out.stat().st_size/1.e6,2))


def build():
    src=FOLDER/'J45-F4.pdf'
    q=Sheet(src,'A350   /   四点定位架','J45')
    cover(q)
    stock(q)
    location(q)
    plate(q)
    feet(q)
    post(q)
    for s in SET:
        tip(q,s)
    lips(q)
    tools(q)
    guides(q)
    takeout(q)
    verify(q)
    witness(q)
    records(q)
    transfer(q)
    q.save()
    finalize(src,BOOK,23)


if __name__=='__main__':
    build()
