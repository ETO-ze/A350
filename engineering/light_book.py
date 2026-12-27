"""Serviceable camera harness. Cold geometry, measured check forms and assembly order."""
from .paper import *
from .qc_drawing import hlr_view,vector,within,axis,Plan
from .stand_book import dim,vdim,cross,pointer,leader,cell
from .b99_book import link
from .export import writecsv
import json
import numpy as np
D=ROOT/'wiring'/'Light'
PAPER=D/'A350-Light.pdf'
ALT=ROOT/'mechanical'/'C6'/'STEP'
FOOT='mm    /    相机与照明仅固定安装    /    D、E 二选一    /    检验插接点、实际衬层、固定弯曲及出线方向'
USB='206989';LAMP='A64A12'
def begin(q,title,note):
    q.begin('视觉线束    /    '+str(q.num+1).zfill(2),title,note,FOOT,'Q1-C')
def rows(name):return read(D/(name+'.csv'))
def results():return json.loads((D/'Light.json').read_text(encoding='utf8'))['cases']
def model(q,key,view,x,y,s,h=False):
    folder=ALT if key in ('V02E','V03E')else D
    vector(q,hlr_view(key,view,folder),x,y,s,hidden=h,sw=.24)
    return Plan(q,x,y,s)
def near(q,v,x,y,w,h):
    # Local clipping only; all curves in both views derive from the final assembly STEP.
    c=q.c;c.saveState()
    rect=c.beginPath();rect.rect(x*U,(H-y-h)*U,w*U,h*U)
    c.clipPath(rect,stroke=0)
    left,bottom,right,top=(159,535,467,928)if v=='R'else(-92,159,70,465)
    z=min(w/(right-left),h/(top-bottom))
    ox=x+w/2-(right+left)*z/2;oy=y+h/2+(top+bottom)*z/2
    p=model(q,'Light-E',v,ox,oy,z)
    for k,col in [('V1',USB),('V2',LAMP)]:
        path=[list(map(float,r[3:]))for r in rows('Centreline')if r[:2]==['V02E',k]]
        uv=[p(*(u[1:]if v=='R'else u[:2]))for u in path]
        q.lines(uv,col,.63)
    c.restoreState()
    return p
def label(q,k,x,y,point,c):
    a,b=point;d=x+5 if a>x else x-5
    q.line(d,y,a,b,c,.32)
    q.circle(x,y,5.4,c)
    q.text(x,y+1.35,k,10.,WT,'Mono','C')
def intro(q):
    begin(q,'相机与灯    /    两条固定尾线从哪里走','E 型悬梁总成。投影中的蓝、棕线均为线芯路径中心，不表示芯线颜色。D 型高度较低，安装步骤相同。图中省略柔性衬带、扎带和现场上位机。')
    q.band(13,38,164,'从 +X 看','+Y 向右，+Z 向上')
    q.band(187,38,94,'从 +Z 看','+Y 向上')
    p=near(q,'R',13,52,164,209)
    t=near(q,'T',187,52,94,209)
    for k,x,y,aim,c in [
        ('V1',31,64,(236.9,863.),USB),('V09',73,84,(319,897),R),
        ('V2',36,174,(290,736.25),LAMP),('V10',99,163,(361.5,742.),R),
        ('SM',126,214,(449,626.97),LAMP),('03',101,196,(449,667.),BK),
        ('02',119,244,(449,568.),BK)]:
        label(q,k,x,y,p(*aim),c)
    q.text(95,271,'01 号夹在下方 Z 172，图中截去。',9.55,T,'Cn','C')
    q.text(234,271,'只示意上部走势。',9.55,T,'Cn','C')
    x=290;w=117
    q.tbl(x,38,[56,29,32],['项目','D 原高','E 加高'],[
      ['立柱 / 悬梁','02D/03D','02E/03E'],['柱长','788','800'],['光心 X','0','−22.50'],
      ['镜头法兰 Z','755','767'],['第三夹 Z','660','667'],['V1 顶部 Z','895','907'],
      ['V2 灯尾 Z','724.25','736.25']],10.35,9.7,em=(0,))
    for j,(a,b,c)in enumerate([('V1    /    CAM-USB','固定相机至上位机。选用 3 m 螺钉锁紧线。穿 V09，沿立柱左槽到穿台孔。',USB),
        ('V2    /    LDR-24','随灯尾线穿 V10，沿右槽下行。SM 插头在 02 和 03 号夹之间，经延长线接 PD4。',LAMP)]):
        y=130+j*38
        q.band(x,y,w,a,color=c);q.para(x,y+14,b,w,9.85,5.48,end=y+34)
    q.tbl(x,209,[18,99],['页','本册按工序查阅'],[[2,'立柱与悬梁孔系'],[3,'承线座与扎带孔'],[4,'两个接头的空间'],[5,'布线与备长'],[6,'装配和现场记录']],10.75,9.75,em=(0,))
    for i in range(5):link(q,x,219.75+10.75*i,x+w,230.5+10.75*i,i+2)
def beams(q):
    begin(q,'V02D / E  与  V03D / E    /    夹线安装孔','若已有 V02、V03，D 型各追加两孔与四孔。E 型改动柱长与悬梁外形，必须按新图制件。孔深为整径深，除通孔外另计钻尖并查剩余壁厚。')
    q.band(13,38,239,'悬梁    /    局部 +X 向右，+Z 向上','蓝圈在 +Y 面，其余在 −Y 面')
    for name,ox in [('V03D',68.),('V03E',211.)]:
        p=model(q,name,'F',ox,230.,1.18,True)
        for k,i,x,y,z,nx,ny,nz,*rest in rows('Drill'):
            if name!=k or int(i)<9:continue
            X,Y=p(float(x),float(z));i=int(i)
            co=B if float(ny)>0 else LAMP if i>14 else T
            q.circle(X,Y,1.94,'',co,.32)
            dx=-7 if i in (9,11,13,15)else 7
            if k=='V03E'and i==14:dx=-7
            if k=='V03D'and i==13:dx=7
            q.text(X+dx,Y+1.18,f'{i:02}',9.45,co,'Mono','C')
        left,right=(-31.,31.)if name=='V03D'else(-53.5,20.5)
        dim(q,p(left,0)[0],p(right,0)[0],p(0,136.5)[1],-11.,fmt(right-left))
        vdim(q,p(0,136.5)[1],p(0,0)[1],p(left,0)[0],-9.,'136.5')
        q.text((p(left,0)[0]+p(right,0)[0])*.5,238,name+'    /    端面厚 40',10.1,BK,'Bold','C')
    q.para(13,250,'悬梁原点在与立柱贴合的端面上，对准立柱中心。局部 +Y 指向全站 +Z，局部 +Z 指向全站 −Y。D 型外形 X −31 至 +31，E 型 −53.5 至 +20.5。四棱 R3。13、14 装 V09，15、16 装 V10。',239,10.,5.7,end=275)
    x=262;w=145
    q.band(x,38,w,'承座新孔    /    M4 底孔 Ø3.30 深 13')
    q.tbl(x,50,[28,19,34,24,40],['件号','孔','X','Y','Z'],[
       [k,i,fmt(float(a)),fmt(float(b)),fmt(float(c))]for k,i,a,b,c,*r in rows('Drill')if k.startswith('V03')and int(i)>12],9.,9.65,em=(0,1))
    q.para(x,141,'有效牙 11，旋入 8。01 至 12 按 Drill.csv。立柱端 4×M5，前端 4×M4，下侧 V06 隔柱 4×M4。',w,9.75,5.45,end=154)
    q.band(x,161,w,'立柱    /    局部中心在底面，40 方料 R2')
    q.tbl(x,173,[25,33,40,47],['孔','X / Y','D 局部 Z','E 局部 Z'],[
       ['01–04','±12 / ±12','0','0'],['05–08','±11 / 20','757、779','769、791'],
       ['09–12','±14 / 20','160、556','160、556'],['13、14','±14 / 20','648','655']],9.6,9.7,em=(0,))
    q.para(x,232,'底面四处 M6，底孔 Ø5 深 22，有效牙 18。05–08 为 Ø5.5 通。09–14 从 +Y 侧钻 Ø3.3 深 14，攻 M4 有效 11。夹线位置按局部 Z 加 12。孔位按 STEP 和孔表配作，上下两面勿镜像。',w,10,5.55,end=271)
def seats(q):
    begin(q,'V09 / V10    /    开口承线座','黑色 SLS PA12，两种高度各一件。打印后清除槽内残粉，复核孔径，接触电缆处圆滑处理。底面放平，底座厚 6。先固定承座再放入整根成品线。')
    for name,x,w,title in [('V09',13,128,'相机承座    /    开口朝上'),('V10',150,127,'灯尾承座    /    开口朝下')]:
        q.band(x,38,w,name+'    '+title)
        within(q,name,'I',x+10,52,w-20,90,folder=D)
        t=within(q,name,'T',x+9,156,w-18,75,folder=D,hidden=True)
        holes=[(float(a),float(b))for k,i,a,b,*r in rows('Drill')if k==name]
        for a,b in holes:cross(q,*t(a,b),4,L)
        if name=='V09':
            vdim(q,t(0,16)[1],t(0,-16)[1],t(-10.5,0)[0],-12,'32')
            dim(q,t(-10.5,0)[0],t(10.5,0)[0],t(0,-22.5)[1],9,'21')
            text='21 × 45，轴高 95。两孔 X 0、Y ±16。承线槽平行局部 Y。方向以装入后的弦线为准。'
        else:
            dim(q,t(-32.,0)[0],t(-15.5,0)[0],t(0,-10)[1],10,'16.50')
            vdim(q,t(0,10)[1],t(0,-10)[1],t(-39,0)[0],-6.,'20')
            text='X −39 至 +9，轴高 35.75。两孔 X −32、−15.5，Y 0。槽轴相对局部 +X 顺转 30°。'
        q.para(x,254,text,w,10.,5.55,end=274)
    x=286;w=121
    q.band(x,38,w,'承线端局部剖面    /    沿缆轴')
    g=Plan(q,346,72,5.6)
    path=[g(-8.,-13.),g(-8.,0.)]
    path+=[g(3.9*np.cos(v),3.9*np.sin(v))for v in np.linspace(-np.pi,0.,49)]
    path.extend([g(8.,0.),g(8.,-13.)])
    q.lines(path,BK,.32,True,PB)
    g.circle(0.,0.,6.30,USB,BK,.24)
    # The band passes transverse to the wire. This is an axial projection.
    g.rect(0,-8.4,16.,3.2,0.,WT,T,.15)
    g.rect(0,-8.4,15.6,1.5,0.,G,'',.1)
    q.text(346,73.1,'Ø6.3',9.2,WT,'Bold','C')
    q.text(346,106,'槽底下方    /    扎带横穿',9.4,BK,'Cn','C')
    dim(q,g(-8,0)[0],g(8,0)[0],g(0,-13)[1],9,'16')
    q.para(x,166,'上图为横穿槽的投影。头部 16 × 14，圆角 R3。线槽 R3.9，中心位于端面。横槽截面 6.3 × 3.2，内角 R1.1，中心距端面 8.4。',w,9.9,5.6,end=196)
    q.band(x,201,w,'工装与衬带')
    q.para(x,215,'每件底孔 Ø4.60 通两处。用 2×M4×14 固定。横槽须能让 5 × 1.5 通规通过。每处选一条可松式软扎带，建议宽 4.8、厚不大于 1.5。贴软衬后再合拢，不得勒扁护套。衬厚按实线外径与实测槽径试配。',w,10.,5.5,end=270)

def ports(q):
    begin(q,'装配余量    /    插头独立核对','位置按厂商相机图与本机安装方向换算。矩形为设计预留外形。首件应拿成品线确认接头、锁扣、尾套、退针和扳手余量。')
    q.band(13,38,180,'相机后视    /    从上看，+Y 朝安装面','V04 在上方')
    p=Plan(q,97,116.,3.97)
    p.rect(0,16.,29,3.,0,PB,T,.26)
    p.rect(0,0,29,29,1.8,WT)
    p.rect(0,6.9,27,13.5,1.4,'DFEFF6',USB,.29)
    for x in (-9.,9.):
        p.circle(x,6.9,2.,WT,T,.25)
        cross(q,*p(x,6.9),5,L)
    p.circle(0,6.9,6.3,USB,USB,.35)
    p.circle(-6.2,-7.7,13.9,PB,T,.27)
    q.text(*p(-6.2,-8.),'I/O',11,BK,'Mono','C')
    q.text(*p(6,-9.),'未接',9.6,R,'Bold','C')
    q.text(*p(0,6.57),'V1',10.7,WT,'Mono','C')
    dim(q,p(-14.5,0)[0],p(14.5,0)[0],p(0,-14.5)[1],10,'29')
    vdim(q,p(0,14.5)[1],p(0,6.9)[1],p(14.5,0)[0],11,'7.6')
    vdim(q,p(0,6.9)[1],p(0,-14.5)[1],p(14.5,0)[0],11,'21.4')
    axis(q,25,174,'+X','+Y',9,14)
    q.tbl(13,193,[51,43,40,46],['相对光轴','X / Y','外形','Z 向预留'],[
        ['USB 包络','0 / +6.9','27 × 13.5','48'],
        ['I/O 未接','−6.2 / −7.7','Ø13.9','6.9'],
        ['锁紧中心','±9 / +6.9','M2','以实物为准']],9.4,9.7,em=(0,))
    q.para(13,242,'总装坐标 Y 236.90。先留 56.70 直段再向后折。模型的 USB 包络离 V04 约 0.85，离 I/O 约 0.90。不得把这个余量当作供方公差。若接入 I/O，需要另做出线校核。',180,10.,5.7,end=272)
    x=202;w=205
    q.band(x,38,w,'灯线 SM 接头    /    从立柱正面投影','X 向右，Z 向上')
    for j,r in enumerate(results()):
        u=253+j*100
        z=r['centre_xyz'][-1]
        g=Plan(q,u,104.,.90)
        g.rect(0,0,40,115,0.,LG,GR,.18)
        for h,t in zip(r['levels'][1:],[2,3]):
            g.rect(0,h-z,36,10,1.4,PB,T,.28)
            for a in (-14,14):g.circle(a,h-z,7.,BK)
            q.text(u+22,g(0,h-z)[1]+1.2,str(int(h)),9.5,T,'Mono')
        for a,c in [(-6.5,USB),(6.5,LAMP)]:
            g.rect(a,0,6.30,114,0.,c,'')
        g.rect(6.5,0,16,56,1.5,'FBEAD0',G,.26)
        g.rect(6.5,0,16,36,1.5,LAMP,'')
        q.text(*g(6.5,-1.35),'SM',10.,WT,'Mono','C')
        q.text(u-25,105.,r['mast'],10.2,BK,'Mono','R')
        q.text(u+16,105.,f'{z:.2f}',9.55,BK,'Mono')
    q.tbl(x,163,[47,39,39,38,42],['配置','上方余量','下方余量','USB 间距','上夹至弯'],[
        [v['mast'],*[f'{a:.2f}'for a in (*v['gap_to_clips_mm'],v['USB_to_SM_mm'],v['upper_clip_to_bend_mm'])]]for v in results()],10.6,9.8,em=(0,))
    q.notice(x,204,w,69,'接头只在两夹之间的直线段内','按灯尾出线后 300 处为插接中心，壳体预留 16 × 16 × 36。浅色区沿 Z 两端各再加 10，表内已扣掉这部分。300 的测量起点及锁扣方向以到货线为准。接头不可压在线夹里。\n装配先打开两夹，给直线拔插留行程，接合后再分段合夹。保持两条护套互不摩擦，锁扣朝外。插接点偏出预留区或侧向空间不足时停止并重定线位。',co=B,bg=LG)
def paths(q):
    begin(q,'端到端    /    固定线、支承与路径表','电气图线号分别为 CAM-USB 与 LDR-24。V1、V2 是模型中的线名。电磁阀的电气连接按 HA-V1、HA-V2 查柜内端子表。')
    q.band(13,38,394,'两根成品线    /    指定支架到台后转接坐标，再到台下机侧预留点','含 150 检修预留，单位 mm')
    cuts=[]
    for k,m,conn,fr,od,L,r,*rest in rows('Route'):
        u=m=='V1';a=883.04 if u else 789.47;b=3000 if u else 2300
        cuts.append([k,m,'CAM-USB'if u else'LDR-24',conn.replace('↔','至'),f'{float(L):.2f}',f'{a:.2f}',150,b,f'{b-a-150-float(L):.2f}',fmt(float(r)),'28'if u else '28.8'])
    q.tbl(13,50,[30,21,45,51,37,35,29,27,39,41,39],['立柱','线','下料号','接口','台上','台下','检修','备长','余长','台上 R','固定参考 R'],cuts,9.7,9.7,em=(0,2,8))
    q.para(13,108,'V1 选 Basler 2200000621，仅固定安装，标称 3 m。V2 为随灯 300 和 CCS FCB-2 延长线 2 m。表中参考 R 对 V2 仅指延长线。随灯线、直线尾段、最小半径和插拔条件还须实测或向原厂确认。',394,10.,5.45,end=118)
    q.band(13,125,394,'V09 / V10 锚点    /    全站坐标，角度从 +X 逆时针量至走线方向','净余量为两端直段中较小者')
    q.tbl(13,137,[35,36,42,39,38,42,39,44,79],['立柱','承座','线名','X','Y','Z','方向 °','净余量','次序'],[
        [k,n,t,fmt(float(x)),fmt(float(y)),fmt(float(z)),fmt(float(ang)),fmt(float(g)),('先装立座，再放相机线'if t=='V1'else'先装吊座，再固定灯尾')]for k,n,t,x,y,z,ang,g in rows('Saddles')],9.4,9.8,em=(0,1))
    for j,(name,txt,c)in enumerate([
        ('V1    /    左槽','锁紧 Micro-B 接相机。A 端到上位机 USB 3 口。护套外径上限 5.7。台上按 Ø6.3 留位。顶段 R42，穿台 R50，台下走线 R44。多余部分在机侧放成宽弧。',USB),
        ('V2    /    右槽','SM 两半在接头区接合。延长线另端接 PD4 的 CH1。台上 R36，穿台 R42，台下走线 R35。不可从控制板直接给灯供电。',LAMP),
        ('两路交接    /    先穿插头','两路经后侧线孔 V，在 Y 496 交给穿台段。先过完整端头，再侧装护圈和下导向块。V1 经 H04，V2 经 H05。检修前先打开夹具，手持壳体拔插。',R)]):
        x=13+133*j
        q.band(x,197,128,name,color=c);q.para(x,212,txt,128,10.1,5.6,end=252)
    q.text(13,268,'路径定位    /    Centreline.csv 为离散中心线。Lamp.csv 按 L 直段、B 弧段列出灯线切点及沿线距离。下方穿台与机侧预留点见 Transfer 图册。',9.9,T)
ITEMS=[
    ['定位','选 D 或 E，核对两件后缀。确认 14 个柱孔、16 个梁孔。清屑，复查深度。'],
    ['装两座','按各自槽向安装 V09、V10。四颗 M4×14 旋入名义 8，固定后复测。'],
    ['顺序','支承悬梁，装好主支架和相机、灯架。保留后部插头与调焦空间。'],
    ['接 V1','确认实线型号、壳体朝向和锁紧深度。拱顶有支承，接头不承重。'],
    ['接 V2','不剪断灯尾。确认 SM 锁止、直段中心位置和上下余量。'],
    ['衬带','槽口光滑。检查两承座的横槽、扎带和三对线夹各自的内衬厚度。'],
    ['线夹','每处 V07 + V08 + 两颗 M4×35。名义旋入 9。无松脱，无夹扁，无端壳受压。'],
    ['过孔','复查穿台、下导向、吊夹、台下备长和检修路径。禁止把余线塞到手腕。'],
    ['实测','量最小弯曲、两线距离、USB 与支架间隙、插拔余量及防擦情况。'],
    ['运行前','确认固定无误，复核数据链路、曝光、频闪、成像方向及视野。重新标定和复验。']]
def record(q):
    begin(q,'装配核对    /    每套一页','断能装配。实测结果、返工内容和见证照片另存。这里列出机械和走线任务，电气验收与安全试验另走现场程序。')
    for x,w,k in [(13,70,'支架号'),(87,103,'相机序列号'),(196,84,'线材批次'),(285,60,'日期'),(350,57,'记录人')]:
        q.text(x,43,k,10,R,'Bold');q.line(x+width(k,10,'Bold')+2,44,x+w,44,L)
    q.tbl(13,54,[15,33,177,97,42,30],['序','工序','操作及核对','实测 / 附件','结论','复核'],[
        [f'{i:02}',k,t,'','','']for i,(k,t)in enumerate(ITEMS,1)],14.9,9.75,em=(0,1))
    q.notice(13,230,195,43,'试配后再包覆或合夹','内衬单边起算值为 (7.8 − 实测护套外径) / 2。实际厚度按压缩、摩擦和夹具偏差配作。不同外径不得使用同一厚度强行锁紧。',co=B,bg=LG)
    q.notice(214,230,193,43,'更新装机资料','保留两条线的型号、弯曲要求、实测值与安装照片。超出包络时重排并重算。发生振动、过热、信号中断或接头晃动时停止使用。')
    if not(D/'Record.csv').is_file():
        writecsv(D/'Record.csv','支架号 相机序列号 线材批次 日期 记录人 序 工序 操作及核对 实测 附件 结论 复核'.split(),
                 [['']*5+[i,*t]+['']*4 for i,t in enumerate(ITEMS,1)])
def main():
    q=Sheet(PAPER,'视觉支架与固定尾线','V')
    for f in (intro,beams,seats,ports,paths,record):f(q)
    q.save();assert audit(q.path)==6
    import fitz
    with fitz.open(q.path)as doc:
        links=[d['page']for d in doc[0].get_links()]
        assert [int(v)if isinstance(v,str)else v+1 for v in links]==list(range(2,7))
if __name__=='__main__':main()
