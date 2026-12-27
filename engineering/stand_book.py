"""A3 drawings of option F. All locations and drill points taken from the solid build."""
from .paper import *
from .stand import DEST,GUS,ELBOW
from .export import writecsv
import numpy as np
import json
def rows(stub):return read(DEST/(stub+'.csv'))
FOOT='单位 mm    /    F 可选台架    /    仅供首件配作与核对    /    焊接、地脚与现场受力另行确认'
def begin(q,title,sub):
    q.begin('台架    /    '+str(q.num+1).zfill(2),title,sub,FOOT,'P1-F')
def n(x):return fmt(float(x))
def cell(q,x,y,w,i,k,msg,h=37):
    q.line(x,y,x+w,y,GR,.38)
    q.text(x+1,y+7.3,f'{i:02}',13,R,'Mono')
    q.text(x+14,y+7.35,k,12,BK,'Bold',maxw=w-15)
    q.para(x+14,y+14.1,msg,w-16,10.1,5.53,T,end=y+h)
def cross(q,x,y,r=1.9,c=T):
    q.line(x-r,y,x+r,y,c,.17);q.line(x,y-r,x,y+r,c,.17)
def pointer(q,x,y,a,b,c=T,sz=2.5):
    u=math.hypot(a,b);a=a/u*sz;b=b/u*sz
    q.lines([(x,y),(x-a+b*.18,y-b-a*.18),(x-a-b*.18,y-b+a*.18)],'',0,True,c)
def dim(q,x1,x2,y,off,value,c=T):
    yy=y+off;s=1 if off>0 else -1
    for x in (x1,x2):q.line(x,y+s*.75,x,yy+2*s,c,.16)
    q.line(x1,yy,x2,yy,c,.2)
    pointer(q,x1,yy,-1,0,c);pointer(q,x2,yy,1,0,c)
    q.text((x1+x2)/2,yy-1.3,value,9.7,c,'Bold','C',abs(x1-x2)+3)
def vdim(q,y1,y2,x,off,value,c=T):
    xx=x+off;s=1 if off>0 else -1
    for y in (y1,y2):q.line(x+s*.75,y,xx+2*s,y,c,.16)
    q.line(xx,y1,xx,y2,c,.2);pointer(q,xx,y1,0,-1,c);pointer(q,xx,y2,0,1,c)
    q.text(xx-1.25,(y1+y2)/2,value,9.6,c,'Bold','C',abs(y2-y1)+3,rot=90)
def leader(q,points,msg,c=R):
    q.lines(points,c,.23)
    (x,y),(u,v)=points[:2];pointer(q,x,y,x-u,y-v,c)
    a,b=points[-1]
    q.text(a,b-1.25,msg,9.7,c,'Bold','R'if a<points[-2][0]else'L')
def title(q):
    begin(q,'整站、支架和装配入口','F 选件把桌上机构、双控制盒、直流分配和气路放在同一工作台。已有合适的承重桌时，可只配作 W30 模板与自有挂架。')
    q.img('Workcell.png',13,36,220,237)
    x=244;w=163
    q.band(x,38,w,'先确认选件边界','P1    +    CP    +    F')
    for j,(k,s)in enumerate([
      ('已有桌面','按 Bench/W30.dxf 的孔位核对台面。原十二根 W21 与穿台护套不变。桌面和支承结构另验。'),
      ('采用本册台架','W30-F 替代 W30，另带十六个压紧点。前取 CP01，左取 CP02。整站 STEP 只导入一次。'),
      ('进场前','测量地面、通道和撤板空间。确认载荷、焊接工艺、地脚、保护联结、外部隔离与防护。')]):
        cell(q,x,51+j*34.2,w,j+1,k,s,33)
    q.tbl(x,155,[34,129],['页码','内容'],[
      ['02–04','领料、上框与下框、地脚定位'],['05–07','定尺锯切、管壁钻孔、空间坐标'],
      ['08–10','平板轮廓、装焊定位、M6 支座'],['11–12','W30-F 孔图与 M8 压套剖面'],
      ['13–15','安装顺序、检修路径、首件记录']],8.9,10.25,em=(0,))
    q.notice(x,216,w,57,'工程样机    /    只用于断能配作',
        '模型不含焊肉、地脚紧固件、环境围护和安全系统。不得仅据模型布置或干涉检查判定承载、抗倾覆和防护可用。装配前核对零件版本与到货尺寸。未完成验收时保持断能，机械独立支承。',size=10.4)
def materials(q):
    begin(q,'领料与版本核对','表内重量按名义实体体积计算。锯切余料、焊肉、涂层、锚固件、工装和柜内设备另计。')
    data=rows('Parts')
    q.tbl(13,38,[23,57,17,29,54,67,33],['图号','件名或采购规格','件数','工序','材料或等级','图形尺寸  X × Y × Z','合计 kg'],
          [[c,t,k,a,b,' × '.join(map(n,(x,y,z))),f'{float(kg):.3f}']for c,t,k,a,b,x,y,z,_,kg in data],8.94,9.5,em=(0,2))
    x=303;w=104
    for j,(k,d)in enumerate([
        ('原管','F01–09 共 22 段，40 × 40 × 3，按 20 °C 配作。成形圆角、壁厚和焊缝位置验收后再定座面。'),
        ('切割板与圆钢','F10–18 合计 54 件。16 只 F16 属可拆件。每个压套按对应横梁的成品高度修整、编号。'),
        ('紧固件','FS8 与 FN8 从相反面装。FW6N 只配正面左中孔。锁紧方法及扭矩由装配工艺确定。'),
        ('另表领用','W21、底部 S8-01 至 12、护套 G-P0 / G-D / G-V 从上部和穿台清单领，勿重复。')]):
        cell(q,x,38+j*44,w,j+1,k,d,43)
    wt=sum(float(r[-1])for r in data)
    q.notice(x,218,w,52,'本表    /    '+str(sum(int(r[2])for r in data))+' 件',
        f'F 项几何重量共约 {wt:.2f} kg，其中 W30-F 为 37.15 kg。组合重量、重心与吊点须另核，禁止按表中数值选吊具。')
def levels(q):
    begin(q,'上框、下框与基准高度','从正面看，X 向右，Y 向后，Z 向上。原点取旋转底座轴线与 W01 工作面的交点。机架图号与零件号见 F 07。')
    q.img('Weldment.png',13,36,235,199)
    q.notice(13,237,235,35,'装入方向','前边与左边用外贴 F18。右边和后边保留 F11 内撑。若在四边都加内撑，整块背板将无法沿设计路径进出。')
    x=258;w=149
    q.band(x,38,w,'Z 向基准','地面为 −900')
    q.tbl(x,50,[67,42,40],['位置','Z 坐标','离地高度'],[
      ['静止模型最高点','868.15','1768.15'],['W01 上表面','0','900'],
      ['W30-F 上表面','−86','814'],['W30-F 下表面','−98','802'],['F01–03 上层中心','−118','782'],
      ['CP01 / CP02 顶边','−150','750'],['上安装梁中心','−166','734'],['下安装梁中心','−734','166'],
      ['两背板底边','−750','150'],['下框中心','−800','100'],['地脚上面','−888','12'],
      ['名义地面','−900','0']],8.45,10.1,em=(1,))
    q.band(x,170,w,'台面与检修空间','不含操作与防护区',B)
    for j,(k,d)in enumerate([
      ('外包尺寸','台面 1200 × 960。后地脚至 Y = 638，比板边多 8。静止模型包络为 1200 × 968 × 1768.15。'),
      ('拆装方向','CP01 向前 550，CP02 向左 530。以上只表示平移行程。还要为托板、搬运、线缆弯曲和人员留位置。'),
      ('定位方式','以地脚和台面实测平面找正，板与框不得靠紧固力拉平。标定相机前复测平面及基座姿态。')]):
        cell(q,x,182+30*j,w,j+1,k,d,30)
def floor(q):
    begin(q,'地脚板和预留孔位','俯视 1∶5。以下为钢板预留口。基础类型、锚固规格和板上最终孔位由现场结构设计决定。')
    x,y,s=27,55,.2
    X=lambda t:x+(t+600)*s
    Y=lambda t:y+(638-t)*s
    q.rect(x,Y(630),1200*s,960*s,'',L,.22,3)
    for v in (-295,606):
        q.rect(X(-550),Y(v+20),220,8,PB,L,.18)
    for a in (-570,570):q.rect(X(a-20),Y(586),8,861*s,PB,L,.18)
    for r in rows('Locations'):
        if r[1]!='F10':continue
        b,c,_,d,e,_=map(float,r[2:])
        q.rect(X(b),Y(e),24,36.8,'f9e8ca',G,.32,1.4)
        cx=(b+d)/2;cy=(c+e)/2;xx=math.copysign(570,cx);yy=-295 if cy<0 else 606
        q.rect(X(xx-20),Y(yy+20),8,8,WT,BK,.32,1)
        q.rect(X(xx-17),Y(yy+17),6.8,6.8,GR,T,.16,.58)
        q.text(X(xx),Y(cy)+1.1,r[0][-2:],9.5,BK,'Mono','C')
    for a,b,c,*_ in rows('Anchors'):
        b=float(b);c=float(c)
        u=X(b);v=Y(c);q.circle(u,v,1.4,WT,R,.36);cross(q,u,v)
        q.text(u+(9 if b<0 else -9),v+1,a,10,R,'Mono','L'if b<0 else'R')
    q.line(X(-581),Y(0),X(581),Y(0),T,.17,(4,1.5,.4,1.5));q.line(X(0),Y(610),X(0),Y(-295),T,.17,(4,1.5,.4,1.5))
    u,v=X(0),Y(0)
    q.circle(u,v,2.5,WT,R,.42);cross(q,u,v,4,R)
    q.text(u+8,v-4,'J1   /   0, 0',11,R,'Mono')
    q.line(u-20,v-24,u+20,v-24,B,.26);pointer(q,u+20,v-24,1,0,B)
    q.text(u+23,v-23,'+X',10,B,'Mono')
    q.line(u-20,v-24,u-20,v-52,B,.26);pointer(q,u-20,v-52,0,-1,B)
    q.text(u-20,v-55,'+Y',10,B,'Mono','C')
    dim(q,x,x+240,y,-10,'1200')
    vdim(q,y,Y(-330),x,-9,'968')
    dim(q,X(-504),X(504),Y(-330),10,'1008')
    q.text(X(0),269,'前方    /    正面拆装 CP01',11,R,'Bold','C')
    q.text(X(-530),Y(150),'左侧拆装 CP02',10.4,B,'Bold','C',rot=90)
    x=278;w=129
    q.tbl(x,39,[22,29,27,22,29],['孔号','X','Y','孔径','板上面 Z'],[[r[0],r[1],r[2],r[3],'−888']for r in rows('Anchors')],8.8,10,em=(0,))
    for j,(k,d)in enumerate([
      ('板内位置','四块 F10 厚 12。成对孔中心距 82，朝内侧。板按前后、左右翻转放置。按孔表复核，勿将板外轮廓当成地面钻孔模板。'),
      ('工具空间','装背板前检查地脚上方。模型留有直径 40、高 415 的圆柱空间。实际套筒与锚具的行程、边距和埋深另验。'),
      ('保护与接地','预留实测等电位连接点。不得从带漆的承重螺栓推定连续性。检查接地与机械承载后才可加装柜板和上部。')]):
        cell(q,x,128+42*j,w,j+1,k,d,40)
    q.text(x+1,269,'现场确认编号    _____________________',10.2,R,'Bold')

def cutting(q):
    begin(q,'方管配料与锯切顺序','40 × 40 × 3 统一截面。净长共 18 019。取 3 根 6000 定尺及一段同材质 600 余料，若无余料可请供应商单切 F09。')
    s=rows('Stock');lookup={r[0]:r[2]for r in rows('SHS')}
    for i in range(4):
        y=40+i*16;k=f'L{i+1}'
        lines=[r for r in s if r[0].startswith(k)]
        L=int(lines[0][2])
        q.text(13,y+6,k,13.4,BK,'Mono')
        z=333/6000
        q.rect(28,y,L*z,9,GR)
        for j,a in enumerate(lines):
            x=28+float(a[3])*z;w=float(a[5])*z
            q.rect(x,y,w,9,R if i==3 else BK if not j%2 else B)
            q.text(x+w/2,y+5.7,a[0]+'    '+lookup[a[0]]+'  /  '+a[5],9.2,WT,'Mono','C',w-2)
        q.text(405,y+6,'余 '+lines[-1][-1],10.1,T,'Bold','R')
    q.text(70,94,'每根先修端 20，之后一刀留 4。纵距均从未修端的原料端头量。各段按锯号移植钢印或耐热标记。',10.1,T)
    for i,group in enumerate([s[:11],s[11:]]):
        x=13+201*i
        q.tbl(x,107,[21,41,17,27,24,22,22,19],['锯号','实物编号','图号','原料起点','终点','净长','余料','确认'],
              [[a[0],a[1],lookup[a[0]],a[3],a[4],a[5],a[7],'']for a in group],10.65,10.15,em=(0,5),box=True)
    q.notice(13,244,394,28,'复测锯缝与修端量','先按锯机实际损耗重新核对每根管的余量。L1 / L2 / L3 / L4 计划余量分别为 113 / 99 / 123 / 78。方管端头均为直切。1100 的 F02 要做压套孔，同长 F06 只做通气孔。',size=10.25)
def drills(q):
    begin(q,'方管孔图与翻面','局部 x 从 F 07 表中的起点向终点量。本页孔均居中，孔轴垂直平壁。两种孔径分别计数，切勿把通气孔钻穿第二壁。')
    x=29;y=56
    q.band(13,37,257,'两张展开图    /    F01 示范','沿管 1∶4',B)
    def strip(y,pts,D,c,lab):
        L=941*.25
        q.rect(x,y,L,10,LG,BK,.27)
        q.line(x-4,y+5,x+L+4,y+5,L_NEUTRAL,.18,(4,1,.5,1))
        for a in pts:
            xx=x+a*.25;q.circle(xx,y+5,D/8,WT,c,.32)
            cross(q,xx,y+5,D/8+1.1,c)
            q.text(xx,y-2.4,str(a),9.6,c,'Mono','C')
        q.text(x-4,y+6.4,lab,10.4,c,'Bold','R')
    L_NEUTRAL=L
    strip(y,[161,363,570,776],16.2,R,'A')
    strip(y+31,[235,677],6,B,'B')
    dim(q,x,x+235.25,y+41,11,'941')
    for xx,c,a,desc in [(294,R,'A','双壁'),(365,B,'B','单壁')]:
        # Geometric section of the corresponding tube.
        q.rect(xx-20,54,40,40,GR,BK,.3,6);q.rect(xx-17,57,34,34,WT,BK,.28,3)
        for v in ([54,91]if a=='A'else[91]):
            r=8.1 if a=='A'else 3
            q.rect(xx-r,v-.35,2*r,3.7,WT)
            for dx in (-r,r):q.line(xx+dx,v,xx+dx,v+3,c,.33)
        q.line(xx,48,xx,102,c,.19,(4,1,.6,1))
        direction=1 if a=='A'else -1
        pointer(q,xx,74+direction*4,0,direction,c,3.3)
        q.text(xx,44,a+'    '+desc+'  Ø'+('16.2'if a=='A'else'6'),10.7,c,'Bold','C')
        q.text(xx,108,'上面进刀'if a=='A'else'下方或 +X 面',9.9,c,'Bold','C')
    by={}
    for item in rows('SHS'):
        _,_,code,d,*v=item
        prev=by.get(code,(0,d,v[-3:]))
        assert prev[2]==v[-3:]
        by[code]=(prev[0]+1,d,v[-3:])
    q.tbl(13,120,[22,22,24,25,65,61,58],['图号','段数','方向','净长','A   Ø16.2 双壁','B   Ø6 单壁','B 孔朝向'],
          [[code,c,d,L0,a or '—',b,'+X 面'if d=='Z'else '下表面 −Z']for code,(c,d,(L0,b,a))in sorted(by.items())],11.8,10.5,em=(0,4))
    q.notice(13,246,277,27,'成品复测','等框架冷却、找平后复核 A 孔同轴性与座面。F16 必须能顺畅穿过两壁，完成防护后再试装。焊道不得侵入螺栓、压套或套筒的工作范围。')
    for j,(k,d)in enumerate([
        ('材料截面','图示外 R6、内 R3，按实际管材核对。壁厚和圆角影响支座贴合。截面图 1∶1。'),
        ('双壁压套','16 处共 32 个壁孔。两壁共轴夹持钻铰。先用一处试装，余孔依据装后模板配作。'),
        ('空腔排气','22 段各 2 孔。加热前确认所有空腔始终畅通，禁止焊封积气空间。孔径和排气方案由工艺人员复核。')]):
        cell(q,301,120+j*50,106,j+1,k,d,47)
def axes(q):
    begin(q,'定位表    /    22 根方管','起点、终点均取截面中心。按本页定义正向，所有长度和管壁钻孔均从起点向终点量。')
    data=sorted(rows('SHS'),key=lambda t:(t[2],t[1]))
    q.tbl(13,38,[39,25,20,20,28,28,28,28,28,28,23,28,24,19],
          ['实物编号','锯号','图号','方向','X0','Y0','Z0','X1','Y1','Z1','净长','孔型','数量','确认'],
          [[i,k,c,a,*map(n,v[:6]),v[6],'A + B'if v[-1]else'B','4 + 2'if v[-1]else'2','']for k,i,c,a,*v in data],
          8.8,10.35,em=(0,2,10),box=True)
    q.notice(13,247,195,27,'坐标与左右','从前方看，L 为左，R 为右。F 表示前排，B 表示后排。上框两条 Spine 纵梁以 X = ±272 让开管线。')
    q.notice(215,247,192,27,'立柱与挂架','Air-post-B 中心 Y = 561，其座孔中心 Y = 564。请按 F 10 的座面表配孔，不可直接照立柱中心攻牙。',co=B,bg=PB)

def plates(q):
    begin(q,'切割件    /    各 1∶2','DXF 单位 mm，比例 1∶1。F10 单独排厚 12，F13 厚 4，其余本页板件厚 5。型材、圆钢和 W30-F 另列。')
    q.band(13,39,120,'F10    /    地脚板','4 件')
    x=33;y=61
    q.rect(x,y,60,92,PB,BK,.33,3.5)
    for a in [11,52]:
        q.circle(x+12,y+a,3.5,WT,R,.37);cross(q,x+12,y+a,6)
    dim(q,x,x+60,y,-9,'120');vdim(q,y,y+92,x,-10,'184')
    dim(q,x,x+12,y+92,8,'24',R);vdim(q,y+11,y+52,x+60,8,'82',R)
    vdim(q,y,y+11,x+60,8,'22',R)
    q.text(x+32,y+47,'2 × Ø14',11,R,'Bold')
    q.text(x+32,y+54,'4 × R7',10.1,BK,'Bold')
    q.text(x+30,y+65,'O   /   0, 0',9,B,'Mono','C');cross(q,x+30,y+46,3,B)
    q.text(13,175,'孔心 (−36, 70) 与 (−36, −12)。图示为右前脚。',10.2,T)
    q.band(146,39,119,'F11    /    内侧角撑','4 件')
    q.band(278,39,129,'F18    /    外贴补强板','4 件')
    for x1,pp,dx,dy,L0 in [(166,GUS,95,95,146),(296,ELBOW,140,140,278)]:
        y1=62
        points=[(x1+.5*u,y1+.5*(dy-v))for u,v in pp]
        q.lines(points,BK,.36,True,'f7e9e8')
        dim(q,x1,x1+dx*.5,y1,-9,str(dx));vdim(q,y1,y1+dy*.5,x1,-10,str(dy))
        cross(q,x1,y1+dy*.5,2.4,R)
        q.text(x1-1,y1+dy*.5+6,'O',9,R,'Mono','C')
        if pp==GUS:
            q.text(L0,129,'脚根退 10，斜边两端各留直边 8。',10.2,BK,'Bold')
            q.para(L0,138,'从局部左下角 O 逐点闭合。\n'+'  '.join(f'({a}, {b})'for a,b in pp),117,10.2,6,T,end=176)
        else:
            q.text(x1+35,y1+62,'切角 7 × 7',9.9,BK,'Bold')
            q.text(x1+35,y1+14,'内角 12 × 12',9.9,BK,'Bold')
            q.para(L0,147,'左下 O 为局部原点，两个臂宽均为 40。\n'+'\n'.join('  '.join(f'({a}, {b})'for a,b in group)for group in (pp[:5],pp[5:])),126,10.15,6,T,end=176)
    q.line(13,183,407,183,L,.25)
    for x,code,w,h,r,t,count in [(13,'F12',40,80,0,5,2),(110,'F13',40,40,6,4,3),(208,'F14',56,68,0,5,2),(305,'F17',40,100,0,5,3)]:
        y=195
        q.text(x,y,code,14,R,'Mono')
        q.text(x+17,y,f'{count} 件    /    厚 {t}',10.5,BK,'Bold')
        a=x+26;b=210
        q.rect(a,b,w*.5,h*.5,PB,BK,.32,r*.5);cross(q,a+w*.25,b+h*.25)
        dim(q,a,a+w*.5,b,-8,str(w));vdim(q,b,b+h*.5,a,-9,str(h))
        q.text(x+58,y+27,'4 × R6'if r else'直角',10,T,'Bold')
        q.text(x+58,y+34,str(w)+' × '+str(h),10,T)
    q.text(13,271,'去切渣并倒钝锐边，平板先校平。F12 / F13 / F14 / F17 均以几何中心为轮廓原点，F10 按现场锚固方案确认后加工。',10,R,'Bold')
def welded(q):
    begin(q,'钢件装焊位置    /    22 片','各板外包范围含理论尖角。按表装夹，利用相邻件与接触表复核朝向。板件形状与厚度查 F 08。')
    info=sorted(rows('Locations'),key=lambda a:(a[1],a[0]))
    q.tbl(13,38,[39,18,25,25,25,25,25,25,16],['实物编号','图号','X 小','X 大','Y 小','Y 大','Z 小','Z 大','核对'],
          [[r[0],r[1],*[n(r[j])for j in [2,5,3,6,4,7]],'']for r in info],8.5,9.9,em=(1,),box=True)
    q.img('FClamp.png',245,38,162,102)
    q.text(326,146,'左前角    /    两块 F18 保持入口净空，前片兼作管端封板',9.75,BK,'Bold','C')
    for j,(k,d)in enumerate([
        ('先排气与装夹','四根腿连地脚，配上框和下框，找方、定位。空腔先留排气，焊接过程中保持畅通。检查后方可加封板。'),
        ('再校核面板','对正两根直流横梁和配气纵梁。F12 在上，F17 在下。F14 从 +X 侧跨接气路上梁与左纵梁。'),
        ('焊后再加工','按焊接工艺控制顺序、热输入与变形。复查 44 个孔口，找平座面与框顶。涂装前后各完成一次面板试装。')]):
        cell(q,248,154+j*30,159,j+1,k,d,29)
    q.notice(13,245,394,28,'85 处贴合界面    /    Interfaces.csv',
        '用 0.02 微移求名义贴合位置，便于定位与查漏。接触面积不等于有效焊缝截面。焊脚、长度、坡口、补强、检验与热处理由有资质的制造方按实际载荷和母材确定。',size=10.15)
def section(q,x,y,k=4):
    # View from the side; outward normal points upwards on the page.
    def bar(x0,x1,z0,z1,co,b=T):
        q.rect(x+x0*k,y-z1*k,(x1-x0)*k,(z1-z0)*k,co,b,.22)
    for s in (-1,1):
        def band(u,v,z,Z,color):
            bar(min(u*s,v*s),max(u*s,v*s),z,Z,color)
        band(0,15,-21,-18,PB)
        band(2.5,12,-18,-6,'f5dcab')
        band(4.25,18,-6,0,'ccdeea')
        band(3.2,9,0,1.6,GR)
    bar(-2.95,2.95,-14.4,1.6,'9ba9b1')
    bar(-5,5,1.6,7.6,'788994');bar(-2.5,2.5,4.6,7.65,WT)
    q.line(x,y-43,x,y+91,BK,.17,(4,1,.6,1))
    dim(q,x-12*k,x+12*k,y+21*k,9,'Ø24')
    vdim(q,y+6*k,y+18*k,x+12*k,18,'12')
    vdim(q,y,y+6*k,x+18*k,11,'6')
    leader(q,[(x-4*k,y-5*k),(x-7*k,y-10*k),(x-42,y-10*k)],'FS6   M6 × 16',R)
    q.text(x+27,y-14,'FW6   /   1.6',9.8,BK,'Bold')
    q.text(x+22,y+14,'CP01 / CP02',9,B,'Bold')
    q.text(x+16,y+48,'F15',11,BK,'Bold')
    q.text(x-34,y+80,'SHS',9.75,T,'Mono')
    vdim(q,y+6*k,y+14.4*k,x-12*k,-12,'8.4',R)
    q.text(x-76,y+104,'F15 剖面    /    4∶1    /    牙型和焊道简化',10.4,R,'Bold')
def seats(q):
    begin(q,'F15    /    面板螺纹座','右表为座面中心世界坐标。CP01 座面 Y = 31，螺钉向 +Y 装入。CP02 座面 X = −304，向 +X 装入。')
    section(q,103,84)
    q.tbl(204,38,[30,23,23,27,26,26,24,24],['孔位','U','V','X','Y','Z','垫圈','确认'],
          [[r[0],*map(n,r[3:8]),r[8],'']for r in rows('Seats')],8.7,10,em=(0,6),box=True)
    q.band(13,194,190,'螺纹座    /    16 件','F15')
    q.band(213,194,194,'装配口与检修','FS6    +    FW6 / FW6N',B)
    entries=[
     ('机加工','圆钢 Ø24，长度 12。钻 Ø5，攻通 M6 × 1–6H，座面垂直轴线。两端去毛刺，留校面余量。通止检验在焊后复做。'),
     ('配作','用定位样板找正，控制 8 点共面。避免焊肉或涂层侵入板背。保证装后 8.4 名义旋入，留 3.6 底余，实测有效牙另记。'),
     ('左中孔例外','CP01-7 紧邻 C88。采用 FW6N 外径 12，另十五孔用 FW6 外径 18。检查实际偏心和完整承压环，不得拿大垫圈硬塞。'),
     ('下中孔例外','CP02-5 与 TE 的工具通道重合。先装背面 CA7，锁好 FS6 后再从正面装 TE 两钉和三条软管。检修按相反次序。')]
    for j,(k,d)in enumerate(entries):cell(q,13+200*(j//2),205+(j%2)*35,192,j+1,k,d,34)

def tabletop(q):
    begin(q,'W30-F    /    1200 × 960 × 12 铝台面','俯视 1∶5。本图为 32 个通孔，轮廓四角 R16。01–12 对应上部支柱。反面另加 20 个 M4 盲孔，详见穿台接线册 H 02。')
    X=lambda t:27+(t+600)*.2
    Y=lambda t:54+(630-t)*.2
    q.rect(27,54,240,192,LG,BK,.29,3.2)
    q.line(X(0),Y(-307),X(0),Y(510),L,.16,(4,1,.5,1))
    q.line(X(-314),Y(0),X(308),Y(0),L,.16,(4,1,.5,1))
    q.circle(X(0),Y(0),2.4,WT,BK,.24);cross(q,X(0),Y(0),4)
    q.text(X(0)+6,Y(0)-2,'J1   /   0, 0',10,T,'Mono')
    for k,x,y,d,*_ in rows('W30-F'):
        d=float(d);x,y=float(x),float(y);a=X(x);b=Y(y)
        c=R if k[0]=='T'else B if k.startswith('W21')else V
        q.circle(a,b,d*.1,WT,c,.25);cross(q,a,b,d*.1+1.2,c)
        if k.startswith('W21'):q.text(a+(5 if x<0 else -5),b+1,k[-2:],10,B,'Mono','L'if x<0 else'R')
        elif k[0]=='T':
            if abs(x)>540:q.text(a+(4 if x<0 else -4),b+1,k,10,R,'Mono','L'if x<0 else'R')
            else:q.text(a,b+(6 if y>0 else -4),k,10,R,'Mono','C')
        elif k.startswith('D'):
            q.text(a,b-5,k,10,V,'Mono','C')
        else:q.text(a+8,b+1,k,10.4,V,'Mono')
    dim(q,27,267,54,-10,'1200')
    vdim(q,54,246,27,-9,'960')
    dim(q,X(-370),X(370),246,11,'740')
    q.text(147,268,'前边    Y = −330    /    DXF 取中心线坐标，不自动居中',10,BK,'Bold','C')
    x=278;w=129
    q.band(x,38,w,'四个管线孔','PASS',V)
    q.tbl(x,49,[24,25,23,21,36],['口','X','Y','孔径','护套'],
       [[r[0],n(r[1]),n(r[2]),n(r[3]),'G-D'if r[0].startswith('D')else'G-'+r[0]]for r in rows('W30-F')[12:16]],8.6,10.4,em=(0,))
    q.band(x,101,w,'十二个 W21 柱孔    /    Ø9','STAND',B)
    q.tbl(x,112,[25,31,25,27,21],['孔号','X','孔号','X','共用 Y'],
       [[f'{i+1:02}','−370',f'{i+7:02}','370',n(a[2])]for i,a in enumerate(rows('W30-F')[:6])],8.55,10.15,em=(0,2))
    q.band(x,182,w,'十六个台架孔    /    Ø9','CLAMP',R)
    q.para(x,198,'T01–16 坐标见下一页。台架钻完后配对验证压套与台面。W30-F 取代 W30。反面的理线夹螺孔必须按 H 02 单独加工，禁止钻通。',w,10.35,5.8,T,end=220)
    q.notice(x,221,w,52,'加工基准    /    6061-T6',
       '理论左前角为 (−600, −330)，向右 X 增大，向后 Y 增大。上表面 Z = −86。穿台孔倒钝，试套后确认护唇完整。检查 12 处支柱全部贴合后再装背板。')
def clamp(q):
    begin(q,'F16    /    穿管压套和台面紧固','外六角 M8 从下向上穿入，螺母在台面上方。套筒和扳手对边均为 13。装后确保头部不占用面板拆装净空。')
    x=94;y=84;k=2.5
    def rect1(a,b,z,t,co):
        q.rect(x+k*a,y-k*t,k*(b-a),k*(t-z),co,T,.23)
    for s in (-1,1):
        def bar(a,b,z,t,co):rect1(min(s*a,s*b),max(s*a,s*b),z,t,co)
        bar(4.5,22,-12,0,'ccdeea')
        bar(4.5,8,-52,-12,'f4d8a0')
        bar(8.1,20,-15,-12,PB)
        bar(8.1,20,-52,-49,PB)
        bar(17,20,-49,-15,PB)
        bar(4.2,12,0,2,GR)
        bar(4.2,12,-54,-52,GR)
        bar(4,6.5,2,8.8,'95a3ac')
    rect1(-4,4,-54,11,'8498a3')
    rect1(-6.5,6.5,-59.3,-54,'74808c')
    q.line(x,48,x,245,BK,.2,(4,1,.5,1))
    vdim(q,y,y+30,x+55,13,'12',B)
    vdim(q,y+30,y+130,x+50,18,'40',R)
    vdim(q,y-27.5,y+135,x-55,-12,'65')
    q.text(x+15,y-28,'FN8',10.3,T,'Mono')
    q.text(x+16,y+14,'W30-F',11.5,B,'Mono')
    q.text(x-42,y+63,'F01',11,T,'Mono');q.text(x-42,y+70,'F02',11,T,'Mono')
    q.text(x+16,y+87,'F16   /   Ø16 × Ø9',10.3,R,'Bold',rot=90)
    q.text(x+20,y+148,'FS8   /   +Z',11,T,'Mono')
    q.text(91,255,'压紧剖面    /    2.5∶1',11.25,R,'Bold','C')
    q.text(91,263,'螺纹与型材圆角按示意表达',10.3,T,'Cn','C')
    for z,j in [(1,-16),(-53,12)]:
        leader(q,[(x+27,y-z*k),(x+40,y-z*k+j),(x+48,y-z*k+j)],'FW8',G)
    x=184;w=223
    q.tbl(x,38,[22,26,25,30,10,22,27,27,34],['孔号','X','Y','压套长','','孔号','X','Y','压套长'],
        [[a[0],a[1],a[2],'40 *','',b[0],b[1],b[2],'40 *']for a,b in zip(rows('Fasteners')[:8],rows('Fasteners')[8:])],8.9,10.15,em=(0,5))
    q.band(x,128,w,'* 逐孔配作    /    以实测管高为准','16 组')
    for j,(name,d)in enumerate([
        ('压套与座面','管壁成品孔 Ø16.2，套外 Ø16，内 Ø9，名义长 40。按座面实际高度配磨并分号，两侧齐平。套为可拆件，不能靠管壁凹陷补偿。'),
        ('由下向上','依次穿 FS8、FW8、F16、W30-F，再装 FW8 和 FN8。两侧垫圈外径 24，厚 2。先全数穿孔再按对角线分级紧固并记录。'),
        ('螺栓与螺母','夹持 56，FS8 长 65，FN8 按高 6.8，名义露出 2.2。检查螺纹收尾与有效啮合。未定防松方案时不能以设置扭矩代替工艺确认。'),
        ('净空复查','底面一侧六角头高 5.3，端面标高 −145.3。禁止任意对调方向、换高头螺钉或增加底面垫片。面板进入前用实物沿全程复查。')]):
        cell(q,x,140+j*33,w,j+1,name,d,31)
def install(q):
    begin(q,'总装次序    /    从钢架到肩部','先在外部平台完成两个背板的预装，以及必须从背面操作的紧固。就位前按独立吊装与支承方案处理长臂，工具和载荷单独固定。')
    q.img('Chassis.png',13,37,192,148)
    q.img('FSlot.png',212,37,195,148)
    q.text(109,191,'控制与配气就位    /    上部机构和穿台主束隐藏',10,T,'Bold','C')
    q.text(310,191,'左前角    /    检查先导管、线槽和螺钉下方的净空',10,T,'Bold','C')
    notes=[
     ('钢架就位','按 F 04 复核地脚、平面与锚固。支承验收后，逐孔实配 F16，锁 W30-F 和 T01–16。'),
     ('上部支柱','先装十二根 W21。托住上板，从下方锁 S8-01 至 12。板下进刀路径会被柜内元件挡住。'),
     ('穿台预留','按装配册装底座与上部。先套护口并装 H 导向块。留足柜端长度，将未接线头移出柜板的装入路径。'),
     ('装 CP01 与 CP02','从正面、左面分开托入。背板各锁八颗 FS6。C88 侧用小垫圈。TE 留到气路板下中孔紧固之后。'),
     ('接线与配管','对照 CP 图册、线标和 Cut 表。关节线成对回柜。先铺管再放电缆。对点确认后再装槽盖。'),
     ('恢复与记录','槽盖及两控制盒盖就位后，复核保护联结、线管弯曲、检修口和防夹。空载、失压与失电测试另验。')]
    for i,(name,d) in enumerate(notes):cell(q,13+134*(i%3),199+38*(i//3),126,i+1,name,d,36)
def service(q):
    begin(q,'检修空间    /    十一处前置操作','断电、卸压、上锁，确认残能消失并机械支承载荷。移动整板前解除所有外接管线，保护每个开口。表中仅列碰到工具检查圆柱的物件。')
    q.img('FFront.png',13,37,179,115)
    q.img('FSide.png',214,37,182,115)
    q.text(102,157,'CP01    /    −Y 直退 550    /    名义下界 4.70',10.35,B,'Bold','C')
    q.text(305,157,'CP02    /    −X 直退 530    /    名义下界 4.24',10.35,V,'Bold','C')
    rr=[r for r in rows('Service') if r[-2]]
    assert len(rr)==11
    q.tbl(13,164,[33,45,30,34,79],['孔与工序','检查动作','圆柱直径','检查深度','先移除或让开'],
          [[r[0],r[1],n(r[-4]),n(r[-3]),r[-2].replace('CP01/','').replace('CP02/','')]for r in rr],9.,9.9,em=(0,4))
    x=244;w=163
    for i,(t,s)in enumerate([
      ('TE 的两颗螺钉','拆 AE1、AE3、AE4，释放 TE-01 / 02 两颗 M3 × 20。移开 AV4B 后再用 5 mm 内六角工具。CA7 留在板上。'),
      ('支柱服务必须承托','S8 涉及上板支承。先对机构采取独立支承，再处理表中所列占位。深孔工具的手柄和扳手转角另核。'),
      ('复核实测净空','按每个零件的外包盒对固定实体计算。未计涂层、焊缝、挠度、工装或槽外散线。受阻立即停止，禁止撬拉柜板。')]):
        cell(q,x,165+36*i,w,i+1,t,s,34)
def record(q):
    begin(q,'首件配作记录    /    F + CP','由制造与集成人员现场填写。模型核查不构成放行。任一关键值或许可缺失时，保持断能并隔离该工位。')
    q.text(13,45,'台号    ___________________       图纸版次    ________________       来料批号    ___________________       施工单    ____________________       日期    ___________________',10.3,BK,'Bold')
    q.tbl(13,53,[23,53,161,66,44,47],['项次','检查位置','现场测量或提交内容','实测值 / 记录编号','责任人','复核人'],
       [[f'{i:02d}',k,t,'','','']for i,(k,t)in enumerate([
        ('地面与受力','核上部、背板和工装质量，查动态力矩、基础、地脚、重心、吊装与抗倾覆。'),
        ('材质与焊接','钢号和批号可追溯。实测圆角、壁厚、装焊顺序、工艺评定和检验报告。'),
        ('框架对角与水平','测顶框两对角、四角高度差、支承面共面及 W01 基面。超差整修后再测。'),
        ('地脚板','8 处按现场设计核对。定位、边距、埋深、紧固及检验分别记录。'),
        ('F15 与背板','座面位置、共面、螺纹、旋入、承压、防松和两处例外。另填 PanelRecord.csv。'),
        ('通气与清理','44 处排气口无堵塞，所有空腔按焊接及表处工艺核实，清除切屑、毛刺与残液。'),
        ('F16 与 W30-F','记录各压套实长、螺栓伸出、座面、锁紧方法和复核结果。另填 Fasteners.csv。'),
        ('W21 与护套','十二根支柱贴合，四只护套可靠。检查板孔、线材外皮和保护环。'),
        ('CP 进出轨迹','用实物与托具核对两条路径，测前、左净空。核对控制盒盖沿面板法线取出 85。'),
        ('柜间与穿台','端接到位，签收逐芯对点表、回线、阀号、先导口、排气、线槽和标记。'),
        ('独立保护与接地','等电位实测、急停、隔离、失电失压承托及重启防护，交集成负责人签收。'),
        ('标定与试验','机构零位、台面平面、视觉、试重与运动限制记录。保留未关闭事项。')],1)],13.,10,em=(0,1))
    q.rect(13,229,394,43,WR);q.rect(13,229,1,43,R)
    q.text(18,236,'待处理事项与记录索引',11.4,R,'Bold')
    for y in (245,254):q.line(18,y,401,y,L,.21)
    for x,t in [(18,'装配人'),(114,'品质复核'),(210,'现场集成负责人'),(306,'日期')]:
        q.text(x,266,t,10.2,BK,'Bold');q.line(x+30,266.7,x+89,266.7,T,.22)
def main():
    import fitz
    q=Sheet(DEST/'A350-Support.pdf','A350    /    机架、台面与安装接口','F')
    for page in (title,materials,levels,floor,cutting,drills,axes,plates,welded,seats,tabletop,clamp,install,service,record):page(q)
    q.save()
    tmp=ROOT/'build'/'support-compressed.pdf';tmp.parent.mkdir(parents=True,exist_ok=True)
    with fitz.open(q.path)as raw:
        raw.rewrite_images(dpi_threshold=5000,dpi_target=4600,quality=95)
        raw.save(tmp,garbage=4,deflate=True,no_new_id=True)
    with fitz.open(q.path)as src,fitz.open(tmp)as pdf:
        assert len(src)==len(pdf)==len(pdf.get_toc())==15
        for a,b in zip(src,pdf):assert a.get_text()==b.get_text()
    tmp.replace(q.path)
    audit(q.path)
    writecsv(DEST/'Pages.csv',['页码','内容'],[[f'F {i:02}',s]for i,s in enumerate(q.pages,1)])
if __name__=='__main__':main()
