"""A4 vector dossier for the Q26.1 offline snapshot. No rendering dependency
on the mechanical scene, no raster backgrounds, no external services.
"""
from pathlib import Path
import json, csv, math, os
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from .final_verify import validate_counts, hold, negative, V, Q

PW,PH=A4
X=39.;W=PW-2*X;RIGHT=X+W
INK='#142838';SOFT='#476071';MUTED='#597080'
RED='#A22740';BLUSH='#FAEDF0';AMBER='#985923';SAND='#FBF1E2'
TEAL='#006B6D';MINT='#E4F3F1';GRAY='#F1F5F7';RUL='#D3DFE5';WHITE='#FFFFFF'
PALE='#B2C9D4'
FONTS={'C':'msyh.ttc','B':'msyhbd.ttc','N':'arial.ttf','D':'arialbd.ttf','M':'consola.ttf'}
def load(s):return json.loads((V/(s+'.json')).read_bytes())
def sheet(s):
    p=s if isinstance(s,Path) else V/(s+'.csv')
    with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def require(ok,*why):
    if not ok:raise ValueError(why)
def fontsetup():
    folder=Path(os.environ.get('A350_REPORT_FONTS','C:/Windows/Fonts'))
    for k,path in FONTS.items():pm.registerFont(TTFont(k,str(folder/path)))
def width(s,f,z):return pm.stringWidth(s,f,z)
def box(x,t,w,h,color):
    g.setFillColor(HexColor(color));g.rect(x,PH-t-h,w,h,stroke=0,fill=1)
def rule(x,t,b,end=None,color=RUL,lw=.6,dash=False):
    g.setStrokeColor(HexColor(color));g.setLineWidth(lw)
    if dash:g.setDash([3,2])
    g.line(x,PH-t,b,PH-(t if end is None else end))
    if dash:g.setDash([])
def point(x,t,r,col):
    g.setFillColor(HexColor(col));g.circle(x,PH-t,r,stroke=0,fill=1)
def txt(x,y,s,z=10,f='C',color=INK,limit=None,align='l'):
    s=str(s)
    actual=width(s,f,z)
    if limit is not None:require(actual<=limit+.06,'overwide',PN,round(actual,1),round(limit,1),s)
    left=x-(actual if align=='r'else actual/2 if align=='c'else 0)
    require(left>=X-.1 and left+actual<=RIGHT+.1 and 8<y<PH-8,'page edge',PN,x,y,s)
    require(all(ord(c) in pm.getFont(f).face.charWidths for c in s),'missing glyph',PN,f,s)
    g.setFont(f,z);g.setFillColor(HexColor(color));g.drawString(left,PH-y,s)
    return actual
def end(x,y,s,z=10,f='C',color=INK,limit=None):return txt(x,y,s,z,f,color,limit,'r')
def mid(x,y,s,z=10,f='C',color=INK,limit=None):return txt(x,y,s,z,f,color,limit,'c')
def lines(x,y,rows,w=W,z=10.5,dy=17,col=INK,f='C'):
    for i,t in enumerate(rows):txt(x,y+i*dy,t,z,f,col,w)
def head(y,title,unit=''):
    a=txt(X,y,title,13,'B')
    if unit:end(RIGHT,y,unit,8.7,'C',SOFT,W-a-10)
def flag(x,t,title,bg=BLUSH,fg=RED,w=90):
    box(x,t,w,20,bg);mid(x+w/2,t+13.9,title,9,'B',fg,w-8)
def link(rect,dest):
    x,y,right,bottom=rect
    target=(x,PH-bottom,right,PH-y)
    if isinstance(dest,int):g.linkRect('',str(dest),target,relative=0,thickness=0)
    else:g.linkURL(dest,target,relative=0,thickness=0)
def source(y,caption,url=None):
    w=txt(X,y,caption,8.25,'C',TEAL if url else MUTED,W)
    if url:link((X,y-9,X+w,y+3),url)
def note(y,rows,w=W,z=9.65,leading=15,color=SOFT):
    lines(X,y,rows,w,z,leading,color)
def bar(t,title,rows,risk=True):
    h=35+len(rows)*15
    box(X,t,W,h,BLUSH if risk else MINT);color=RED if risk else TEAL
    box(X,t,2.3,h,color);txt(X+12,t+17,title,10.8,'B',color,W-23)
    lines(X+12,t+33,rows,W-24,9.8,15,INK)
def begin(n,topic,title,sub):
    global PN
    PN=n
    g.bookmarkPage(str(n));g.addOutlineEntry(title,str(n),level=0,closed=False)
    box(X,28,8,8,RED);txt(X+15,35.5,'A350',11.3,'D')
    txt(X+53,35.3,'/   Q26.1     C6',9,'M',SOFT)
    end(RIGHT,35.5,topic,9,'B',SOFT)
    rule(X,47,RIGHT,lw=.85)
    txt(X,84,title,23.5,'B',INK,W)
    txt(X,106,sub,10.3,'C',SOFT,W)
def finish():
    rule(X,792,RIGHT,lw=.85)
    txt(X,811,'HOLD',9.5,'D',RED)
    txt(X+38,811,'整机暂不放行',8.7,'B',RED)
    mid(X+W/2,811,'离线验证    /    2027-01-01',8.7,'C',SOFT)
    end(RIGHT,811,f'{PN:02d}    /    09',9.15,'M',INK)
    link((X,796,X+113,817),1)
    g.showPage()
def grid(top,headers,widths,rows,h=27,fontsize=9.65,mark=None,align=()):
    widths=widths+[W-sum(widths)]
    require(len(headers)==len(widths)and all(w>20 for w in widths),'widths',PN)
    for i,r in enumerate([headers]+list(rows)):
        require(len(r)==len(widths),'row',PN,r)
        y=top+i*h
        box(X,y,W,h,INK if i==0 else GRAY if i%2==1 else WHITE)
        x=X
        for j,(w,val)in enumerate(zip(widths,r)):
            col=WHITE if not i else INK
            if i and mark and (i-1,j) in mark:col=mark[i-1,j]
            pos='r'if j in align else 'l'
            txt(x+w-8 if pos=='r'else x+8,y+h/2+3.32,val,9.1 if not i else fontsize,
              'B' if not i or (i and col!=INK)else 'C',col,w-15,pos)
            x+=w
    rule(X,top+h*(len(rows)+1),RIGHT)
def tag(x,y,name,value,unit,desc,w,color=INK):
    txt(x,y,name,9.7,'C',SOFT,w)
    a=txt(x,y+26,value,21,'D',color,w)
    if unit:txt(x+a+5,y+25,unit,9.2,'C',SOFT,w-a-5)
    txt(x,y+44,desc,8.65,'C',SOFT,w)
def pathline(arr,color,stroke=1.2):
    p=g.beginPath();p.moveTo(arr[0][0],PH-arr[0][1])
    for x,y in arr[1:]:p.lineTo(x,PH-y)
    g.setStrokeColor(HexColor(color));g.setLineWidth(stroke);g.setLineJoin(1);g.drawPath(p)
def first():
    begin(1,'01   /   决策摘要','A350 六轴机械臂整机验证','对象为 C6 六槽盒、双吸工具与 Q26.1 换具工位。实物测量和现场保护尚未验收。')
    box(X,129,W,92,INK)
    txt(X+15,162,'暂不放行',21,'B',WHITE)
    txt(X+15,185,'允许继续核图、询价和准备量测。暂停定制接口定版及带动力自动作业。',10.8,'C',WHITE,W-28)
    txt(X+15,205,'仿真发现的停机、吸附和定位问题需在首件上闭环。未经验证，不能承诺额定负载。',9.2,'C',PALE,W-28)
    end(RIGHT-16,161,'HOLD',17.5,'D','#F5B6C2')
    tag(X,249,'六条运动轨迹','78,702','点','采样间隔 10 ms',123)
    tag(X+134,249,'两种肩部配置','1,272','条','轴载荷对照记录',120)
    tag(X+269,249,'C 控制器回放','208','段','4 套作业均到保持态',119)
    tag(X+397,249,'实物验收','0','项','待验清单共 21 项',W-397,RED)
    rule(X,313,RIGHT)
    head(341,'决定是否进入实机阶段的五项证据','点选行可跳至对应页')
    items=[
      ('01','停机命令可能未送达','在特定回包时序下，五轮停机后 J3、J6 仍未收到指令。','30 次请求，20 次上总线。实机需逐轴确认停止与独立防坠。',5),
      ('02','吸附正常信号可掩盖失吸','支路堵塞或接点粘连时，吸盘丢失负压仍可能显示正常。','28 个故障例中 4 个未检出。盒盖识别也无法确认装料重量。',6),
      ('03','换具和合爪均需对中','两个工具座均超过项目横向限值。取料位也受变形影响。','内圈合爪偏移约 1.06 mm，超过 0.65 mm 单侧间隙。',4),
      ('04','放置误差可能耗尽侧隙','保持实际抓取偏差且叠加搬运误差时，7 / 10 次放置余量不正。','视觉修正还存在整数舍入越界，候选补丁仅做隔离对照。',3),
      ('05','电源回馈和温升待测','标称泄放条件下，最小能量余量约 0.091 J。','要实测关节温升、母线峰值和保护动作，不能由力矩代替。',8)]
    for i,(num_,topic,a,b,pn)in enumerate(items):
        y=359+65*i
        rule(X,y,RIGHT)
        txt(X,y+25,num_,11,'M',RED);txt(X+26,y+25,topic,10.4,'B',INK,142)
        lines(X+172,y+23,[a,b],W-172,9.35,17,SOFT)
        txt(X+26,y+42,'见第 '+str(pn)+' 页',8.6,'C',TEAL)
        link((X,y,RIGHT,y+63),pn)
    rule(X,684,RIGHT)
    txt(X,715,'使用范围',11.4,'B')
    note(737,['本报告记录的是数字样机与离线软件。HOLD 代表整机暂不放行，固件中的同名状态代表位置保持。',
              '所有故障案例均按预设条件生成，计数不代表现场故障率。实测请使用第 9 页所列原始表副本。'])
    source(775,'依据    verification/Final/Status.json   ·   Records/FirstArticle.csv   ·   完整计算说明见 Methods.md')
    finish()

def shoulder():
    reach=load('Dynamics/Reach');kin=load('Dynamics/Summary')
    begin(2,'02   /   运动与驱动','350 mm 能伸到哪里','外圈试验使用单独工位。300 g 指盒内净装料，含盒 402.3 g，T1 工具质量另计。')
    head(140,'肩轴扭矩随时间的变化','R350 满盒    /    7,221 个采样点    /    N·m')
    q=sheet(Q/'Rated.csv')
    x0=X+27;x1=RIGHT-13;bottom=293
    def xx(v):return x0+(x1-x0)*v/72.2
    def yy(v):return bottom-v*8.05
    for y in [0,5,10,15]:
        rule(x0,yy(y),x1);end(x0-7,yy(y)+3,str(y),8.4,'N',SOFT)
    for x in (0,12,24,36,48,60,72):
        mid(xx(x),bottom+14,str(x),8.3,'N',SOFT)
    rule(x0,yy(20/1.4),x1,color=RED,dash=True,lw=.9)
    txt(x0,160,'20 ÷ 1.4 = 14.29 N·m   项目参考线',8.8,'C',RED)
    for name,col in [('J2',INK),('S48_assist',TEAL)]:
        pathline([(xx(float(s['t_s'])),yy(float(s[name])))for s in q],col,1.4)
    for name,col,at in [('J2',INK,32.96),('S48_assist',TEAL,34.47)]:
        peak=max(q,key=lambda r:float(r[name]));t=float(peak['t_s'])
        point(xx(t),yy(float(peak[name])),2.7,col)
    for x,text_,col in [(X+11,'Drive    13.18 N·m',INK),(X+153,'S48    7.72 N·m',TEAL)]:
        rule(x,326,x+18,color=col,lw=2.1);txt(x+23,329,text_,9.4,'B',col)
    end(RIGHT,329,'横轴为时间，单位 s',8.7,'C',SOFT)
    head(365,'各关节最不利计算值','Drive    /    全部工况，峰值时刻可不同')
    x=X+226;length=158.
    box(X,379,W,22,GRAY)
    for t,at in [('轴 / 关节',X+7),('峰值 N·m',X+90),('参考 N·m',X+159),('峰值 × 1.4 / 参考值',x)]:
        txt(at,394,t,8.9,'B',SOFT)
    end(RIGHT-8,394,'剩余 N·m',8.9,'B',SOFT)
    for i,r in enumerate([x for x in kin['worst_by_axis']if x['model']=='Q26']):
        y=418+21*i
        c=RED if i==1 else INK if i==2 else TEAL
        txt(X+7,y,r['axis']+'  /  '+r['motor'],9.6,'D')
        end(X+130,y,f"{r['peak_Nm']:.3f}",9.4,'M')
        end(X+195,y,f"{r['ref_Nm']:.1f}",9.4,'M')
        box(x,y-7.5,length,6,RUL);box(x,y-7.5,length*r['fraction'],6,c)
        end(x+length+42,y,f"{r['fraction']*100:.1f}%",9.4,'D',c)
        end(RIGHT-9,y,f"{r['margin_Nm']:.3f}",9.4,'M',c)
    rule(X,535,RIGHT)
    note(554,['偏心替代体总重 409.3 g，J2 在 32.96 s 达到 13.216 N·m。若刚体质量和惯量同时增加 10%，',
              '筛选余量降到 −0.229 N·m。仅靠减速无法消除静载。低速保持、散热和持续工作能力仍需实测。'])
    head(604,'腕心高度限定水平半径','垂直工具，固定航向，未计干涉与线束')
    grid(618,['工况','腕心高度','水平半径','适用条件'],[130,105,102],[
        ('外圈路径','303–326 mm','350.0 mm','仅 (−210, 280) mm 方向'),
        ('外圈几何上界',f"{reach['kinematic_ceiling_at_R350_mm']:.2f} mm",'350.0 mm','肘轴限位约束，不含裕量'),
        ('高位几何上界','438.0 mm',f"{reach['radius_at_wrist438_mm']:.2f} mm",'外圈须先回撤再升高')],h=25)
    note(739,['核算覆盖 60,900 个半径与高度组合、2,520 个方位样本。仅以几何可达性筛选，不能据此扩展配方。',
              'S48 标称助力降低 J2 需求，满盒失助时回到约 13.22 N·m，不能用于安全制动。'],z=9.35)
    source(776,'数据    Dynamics/Inverse.csv  ·  Dynamics/Reach.json  ·  Q26/Rated.csv     |     参考    RobStride 产品资料',
           'https://github.com/RobStride/Product_Information')
    finish()

def deformation():
    begin(3,'03   /   结构与换具','结构变形对换具和落座的影响','Drive 六块承力板的螺栓区按理想固支估算自由变形。未引入轴承、关节、接触与工位支承柔度。')
    z=load('Structure/Summary')
    tag(X,141,'最大合成末端位移',f"{z['fine_worst']['max_combined_mm']:.3f}",'mm','R350 偏心载荷，44.84 s',163,RED)
    tag(X+182,141,'两档网格最大位移差',f"{z['max_mesh_difference_mm']:.4f}",'mm','仅表征本次网格敏感性',156)
    tag(X+355,141,'细网格积分点峰值','24.44','MPa','A21 局部应力还需复核',W-355)
    rule(X,205,RIGHT)
    head(232,'换具前的横向对中偏差','空腕接合前    /    未做逐座标定    /    mm')
    a=load('Structure/Dock')['bare_before_lock']
    x=X+50;dx=347.;y=265
    for i,r in enumerate(a):
        v=r['max_side_mm'];b=y+33*i
        txt(X,b+4,r['tool'],11.5,'D');box(x,b-7,dx,13,GRAY)
        box(x,b-7,dx*v/.50,13,RED)
        end(RIGHT,b+4,f'{v:.3f} mm',10.4,'D',RED)
    pos=x+dx*.2/.5;rule(pos,251,pos,310,color=INK,lw=1.3,dash=True)
    mid(pos,324,'项目上限 0.20',8.9,'B',INK)
    note(348,['10 次接合涉及两个工位。在粗、细网格上，现有量规程序均报位姿超界。T1 端面合角约 0.207°，',
              '略超 0.20°。理想局部标定可消除固定项，但若六轴各残余 ±0.02°，D04 在座距离可能超界。'])
    head(403,'同样十次放置，传递假设改变结果','细网格    /    平面最小侧隙')
    rows=sheet('Structure/DeliverySummary')
    right=[r for r in rows if r['mesh']=='fine']
    lookup={'rigid':'理想刚体','centered_on_tool':'工件重新居中','fixed_from_pick':'保持拾取时的偏差','empty_site_reference':'理想逐站空载校准'}
    grid(417,['定位假设','不加搬运误差','叠加误差后','叠加后最小侧隙'],[155,115,108],
         [(lookup[r['assumption']],r['nonpositive_without_extra']+' / 10',r['nonpositive_with_extra']+' / 10',
         f"{float(r['min_screen_mm']):+.3f} mm".replace('-','−'))for r in right],h=27,
         mark={(i,j):RED for i in [1,2]for j in [2,3]},align=(1,2,3))
    note(572,['表内计数为侧隙小于或等于零的次数。附加量按 X、Y 各 ±0.36 mm 和偏航 ±0.4°。它可能与变形',
              '部分重叠。负值用于提示复测，不能直接解释为穿透量。接触时的支承反力未计入。'])
    bar(610,'首件重点测量',['先量空腕对两座的中心、倾角、扭角及端面，再量带工具和带载状态。记录重复性和量具误差。',
            '同步核对在座信号与锁紧次序。模型中的理想校准没有写入控制器，禁止直接套用挠度值。'])
    note(701,['14 套网格共 346,646 个二次四面体。材料按 E = 69 GPa、ν = 0.33。每档检查 85,923 个受力状态。',
              '位移收敛不能替代接触、预紧、局部应力、疲劳或寿命验证。S48 支架另验。',
              '底座处随动刚体引起的最大弯矩为 12.26 N·m。未计支架自重、线束、冲击和刹停，锚固另验。'],z=9.4)
    source(754,'数据    Structure/DockGauge.csv  ·  DeliverySummary.csv  ·  StressPeak.csv  ·  InterfaceLoads.csv')
    source(774,'外部参考    ATI 9610-20-2254 第 36 页表 4.1    /    实际验收还需定制接口认可图。',
           'https://www.ati-ia.com/app_content/Documents/9610-20-2254.pdf#page=36')
    finish()

def pickup():
    begin(4,'04   /   取料截面','钩指合拢前，盒柄还在原位吗','以内圈 T1 夹取为例。按同一比例截取左钩指和盒柄中心面，比较名义闭合与自由变形后的强制闭合。')
    a=load('Grip/Sections')
    head(141,'T12 与 PB3 的加工实体截面','Y = 0 mm    /    红色为重合区域')
    scale=11.4
    for i,k in enumerate(a['sections']):
        left=X+i*265
        box(left,157,W-265,232,GRAY)
        mid(left+125,178,['理想对准','未标定，盒柄固定'][i],10.4,'B')
        x0=left+35;top=190
        xmin,zmin,xmax,zmax=a['field_xz_mm']
        def sx(x):return x0+(x-xmin)*scale
        def sy(z):return top+(zmax-z)*scale
        for key,col in [('PB2L','#A5BBC7'),('PB3','#EAC578'),('T12',TEAL),('overlap',RED)]:
            for poly in k['traces'][key]:
                g.setFillColor(HexColor(col))
                p=g.beginPath()
                for j,(x,z)in enumerate(poly):
                    if not j:p.moveTo(sx(x),PH-sy(z))
                    else:p.lineTo(sx(x),PH-sy(z))
                p.close();g.drawPath(p,stroke=0,fill=1)
        mid(sx(-10.4+i),sy(2),'T12',10.2,'D',WHITE)
        mid(sx(-2.45),sy(2),'PB3',10.2,'D',INK)
        mid(sx(-10.),sy(-8.3),'PB2L',7.5,'D',INK)
        col=RED if i else TEAL;xx=sx(-4.10 if i else -4.625)
        point(xx,sy(-3.0),1.9,col)
        rule(xx,sy(-3.0),xx,366,color=col,lw=.95)
        mid(left+125,380,['单侧净空 0.650 mm','横向偏移 1.060 mm，存在重叠'][i],9.4,'B',col)
    note(410,['在支架自由变形模型下，六个载荷与路径组合都出现左指提前接触。内圈自由偏移约 1.06 mm，',
              '外圈约 0.77 mm。若把零件固定在给定位置，内圈两实体的布尔交集约为 27.27 mm³。'])
    bar(445,'先检查合拢，再试提',['理想校准后，96 组角点的最小侧隙为 0.212 mm。未校准且盒子可动时，按五档假设摩擦计算，',
          '居中内圈盒滑移约 0.002–0.345 mm。应同步测夹爪力、盒位与 A21、A31 变形。'])
    head(546,'T2 吸盘与试片标签','名义平面投影    /    单位 mm')
    cx=X+103;cy=643;r=2.8
    def xy(x,y):return (cx+x*r,cy-y*r)
    g.setFillColor(HexColor('#EAF0F4'));g.setStrokeColor(HexColor(MUTED));g.setLineWidth(.7)
    g.roundRect(cx-32*r,PH-cy-26*r,64*r,52*r,3*r,stroke=1,fill=1)
    box(*xy(-8,23),16*r,16*r,'#EAC578')
    mid(cx,cy-15*r+3,'ID 12',8.2,'D')
    for sgn in [-1.,1.]:
        point(cx+sgn*15*r,cy,8*r,TEAL)
        mid(cx+sgn*15*r,cy+3,'Ø16',9.7,'D',WHITE)
    mid(cx,cy+20*r,'P03     64 × 52',9.1,'C',SOFT)
    lips=load('Grip/Lips')
    x=X+227
    txt(x,581,'吸盘外缘到白色标签的计算下界',9.9,'B',INK)
    txt(x,608,f"{lips['minimum_sticker_mm']:.3f} mm",18,'D',TEAL)
    lines(x,635,['按试片平整、标签居中，附加位置误差各 ±0.36 mm、',
               '偏航 ±0.4° 计算。杯缘到板边至少约 7.48 mm。',
               '两杯中心高度差最大约 0.099 mm。应测唇口高度、',
               '实际贴合、试片翘曲及材料台阶，不能由投影判定气密。'],W-227,9.6,17,SOFT)
    note(743,['截面从 STEP 相交求得，圆弧以折线显示。体积来自三维布尔运算，不能解释为实物压入量。'],z=9.15)
    source(766,'依据    Grip/SolidCapture.csv  ·  SolidCorners.csv  ·  Sections.json  ·  Lips.csv  ·  Structure/AtClosure.csv')
    finish()

def controls():
    begin(5,'05   /   控制与停机','控制器发出停机请求后，哪几轴收到','双路经典 CAN，各 1 Mbit/s。以下时序来自真实 C 控制逻辑与虚拟驱动，未接入实物总线。')
    head(142,'目标程序写出的停机请求','Cortex-M4 指令仿真    /    按帧内容计算时长')
    x=X+61;dw=(W-90)/600
    for i in range(5):
        mid(x+dw*150*i,169,str(i*150),8.9,'M',SOFT)
        rule(x+dw*150*i,174,x+dw*150*i,252,color=RUL,dash=True)
    end(RIGHT,169,'μs',8.8,'C',SOFT)
    seq=[r for r in sheet('Control/WireEvents')if r['case']=='slot_50' and r['round']=='1']
    losses=[]
    for k in range(2):
        t=182+k*37
        txt(X,t+17,'总线 '+str(k+1),9.5,'B')
        for row in (r for r in seq if int(r['bus'])==k+1):
            left=x+dw*int(row['start_us']);w=dw*int(row['slot_bits'])
            request=row['source']=='Q'
            box(left+1,t,w-2,26,INK if request else TEAL)
            mid(left+w/2,t+17.3,('请求' if request else '应答')+'  J'+row['axis'],9.8,'B',WHITE)
            if row['cancelled_axis']:
                losses.append(int(row['start_us']))
                rule(left,t-5,left,t+27,color=RED,lw=2)
                point(left,t+28,2.6,RED)
    require(losses==[294,299],'arbitration')
    mid(X+W/2,273,'294 μs 和 299 μs    /    J3、J6 的请求分别在各自总线上竞争失败，模型按 DAR 取消',9.35,'B',RED,W)
    note(298,['两路时间分别从本路首帧算起。假设每路已排队三个请求，第一帧结束后 50 μs 产生优先级更高的回复。',
              '若连续五轮均出现该时序，且已停节点继续应答，J3、J6 均没有收到停机命令。'])
    head(348,'从上电状态重跑的对照','21 组目标程序测试    /    另有 303 组主机时序测试')
    grid(362,['回包假设','进入执行态','停机帧送达','观察结果'],[191,79,87],[
        ('全程 50 μs','否','未发起','观察阶段缺少反馈'),
        ('250 → 50 μs，持续五轮','是','20 / 30','J3、J6 未收到'),
        ('仅停机首轮改为 50 μs','是','28 / 30','后续轮次补达'),
        ('停机后已停节点静默','是','28 / 30','后续轮次补达')],h=26,
        mark={(1,2):RED,(1,3):RED})
    note(514,['程序从首个到第三个发送请求执行了 246 条指令。指令数不能直接换成处理器耗时或真实总线间隔。',
              '实际入队、响应、取消、看门狗和机械停止均须实测。表中各行只作条件对照，不能当成概率。'])
    head(570,'失能后，必须有独立支承','末端自由下降    /    50 ms')
    items=[r for r in sheet('Forward/Unpowered') if r['path']=='R350'and float(r['elapsed_ms'])==50 and float(r['step_ms'])==.125]
    require(len(items)==3,'free descent')
    for i,r in enumerate(items):
        at=X+174*i;val=float(r['tip_down_mm'])
        box(at,586,166,54,GRAY)
        txt(at+10,605,['Drive','S48 有助力','S48 失助'][i],9.2,'B',SOFT)
        txt(at+10,628,f'{val:.2f} mm',15.6,'D',RED)
    note(658,['R350 在提起约 22 mm 后从静止起算。假定无制动、无摩擦并冻结线束力。该下降量不能当作停止距离。'],z=9.25)
    bar(676,'实机验收必须看到驱动和机构的最终状态',['逐轴对齐请求、仲裁取消、总线报文、驱动反馈与机械停止。单独测试防坠、制动和防意外重启。',
                '停机时不能仅以主机日志、输出关断或 CAN 平均占用率判定安全。'])
    source(756,'数据    Control/WireEvents.csv  ·  Wire.csv  ·  ColdTrace.csv  ·  Forward/Unpowered.csv')
    source(775,'规则依据    ST RM0440，第 1963 页    /    DAR 关闭自动重发后的发送取消条件。',
           'https://www.st.com/resource/en/reference_manual/rm0440-stm32g4-series-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=1963')
    finish()

def workholding():
    begin(6,'06   /   工件与感知','夹爪位置、真空与实物在位','输入信号各自证明的内容不同。控制器读数正常时，吸盘仍可能漏气，盒子也可能缺料。')
    head(140,'T1 双钩托盒','91 个案例    /    3,834,040 个接触积分步')
    tag(X,168,'预期搬运','80 / 80','','双钩承载并放回',155,TEAL)
    tag(X+174,168,'未合拢对照','2 / 2','','均未完成搬运',150)
    tag(X+348,168,'单钩峰值','3.03','N','计入偏载和偏心试验',W-348)
    note(237,['以上结果以夹爪对准为前提。另做 9 个摩擦案例，5 个失败。系数 0.035 时滑移，0.040 时保持。',
             '另用可滑动载具做 150 次合爪模拟，未延伸至提起。真实摩擦、磨损与未抓牢的检出能力待测。'])
    rule(X,271,RIGHT)
    head(298,'T2 支路真空故障','两只压力开关串联，共用一个 IN6 信号')
    vac=load('Control/Vacuum')['counts']
    ps=[('first_bad_sample','首次异常即报错',TEAL),('no_pick','取件超时',SOFT),
        ('late_vent_only','泄压才报错',AMBER),('masked','失吸未检出',RED)]
    run=X
    for j,(k,t,col)in enumerate(ps):
        n=vac[k];w=W*n/28
        box(run,316,w-1,22,col)
        mid(run+w/2,331,str(n),10.2,'D',WHITE);run+=w
        y=361;box(X+j*132,y-7,7,7,col);txt(X+11+j*132,y,t,9.25,'C',INK,112)
    note(387,['60 g 试片使用两只直径 16 mm 的吸盘。按四分之一有效面积与水平提升系数 4 估算，要求压差',
              '约 32.29 kPa。仅一杯时，最小压力中心偏移约 9.62 mm，已经超过 8 mm 半径。'])
    bar(420,'信号相同，工件状态可能不同',['四个漏检例涉及上游口堵塞或开关触点粘连，吸盘唇口已失吸。软件与运算无法区分相同读数。',
               '两根空闲线复用 T1 输入时，六次测试均被现有固件拒绝。需要独立在位和掉件后果控制。'])
    head(520,'视觉到整数命令的边界','W12 口袋，单位 mm')
    grid(535,['输入','换算结果','理论侧隙','原版本','隔离候选'],[117,112,102,83],[
        ('观测 Y','0.7286','+0.000218','接受','拒绝'),
        ('命令 Y','729 μm','−0.000182','接受','拒绝')],h=25,mark={(1,2):RED,(1,3):RED})
    note(633,['同一组 5,202 个边界输入中，原程序接受 196 个余量非正的情况。隔离候选降至 0 个，但最小正余量',
              '仅 0.000818 mm。候选未部署。还要把量具、实际放置误差和加工能力纳入验收。'])
    note(679,['18 个合成盒盖识别例中，5 个缺料或配重变化案例仍获接受。外观合格不能代替称重和抓取证明。'])
    rule(X,701,RIGHT)
    note(723,['输入穷举覆盖 61,032 个执行时刻，每个时刻测试 4,096 组输入，另做 427,224 次标志异常检查。',
              '规定的单步联锁条件未见违规。单步结果不涵盖整条故障历史，也无法识别传感器未反映的失效。'],z=9.25)
    source(759,'数据    Grip/Trials.csv  ·  Control/VacuumFaults.csv  ·  Inputs.json  ·  Candidate/Guard.json')
    source(777,'选型对照    SMC 真空吸盘水平提升估算，实际有效面积和负压须另测。',
           'https://ca01.smcworld.com/catalog/BEST-Guide-en/pdf/6-4-p0002-0048-sinku_en.pdf#page=4')
    finish()

def landing():
    begin(7,'07   /   连续搬运','平面侧隙为正，盒子也可能搭边',
          '从张爪接近到释放离开，始终让载具自由运动。六块承力板的柔度随姿态变化，夹爪和承载盒通过接触传力。')
    head(141,'放下后，检查托框与定位座的接触位置','加工实体剖面    /    Y–Z 平面，单位 mm')
    src=load('Grip/Landing')
    x0,y0,x1,y1=src['view_yz_mm']
    for i,(k,title)in enumerate([('nominal','基准位置    /    已落到底面'),('ring','偏置算例    /    一侧搭在上沿')]):
        u=X+i*(W/2+7);wd=W/2-7;scale=16.4
        box(u,160,wd,175,GRAY)
        mid(u+wd/2,179,title,10,'B',TEAL if not i else RED,wd-12)
        def tr(x,y):return u+wd/2+scale*(x-(x0+x1)/2),190+scale*(y1-y)
        for name,tone in [('WB1',INK),('PB1',TEAL if not i else RED)]:
            for poly in src['diagrams'][k][name]:
                p=g.beginPath()
                for j,(a,b)in enumerate(poly):
                    x,y=tr(a,b)
                    (p.lineTo if j else p.moveTo)(x,PH-y)
                p.close();g.setFillColor(HexColor(tone));g.drawPath(p,stroke=0,fill=1)
        a,b=tr(53.3 if i else 51,14.24 if not i else 17.16)
        mid(a,b+3,'PB1',9.6,'D',WHITE)
        a,b=tr(57,14.5)
        mid(a,b+3,'WB1',8.7,'D',WHITE)
        a,b=tr(55.5,16.)
        if i:
            g.setStrokeColor(HexColor('#F09B48'));g.setLineWidth(1.75);g.circle(a,PH-b,9.5,stroke=1,fill=0)
        else:
            z=tr(54,16.)[0]
            rule(z,b-10,a,color=TEAL,lw=1.15)
            for l in (z,a):rule(l,b-14,l,b-6,color=TEAL,lw=1.)
            mid((z+a)/2,b-16,'1.50',9.1,'D',TEAL)
    note(354,['右图从 X −0.36 mm、Y +0.36 mm、偏航 −0.40° 起步。按水平姿态算还有 0.309 mm 侧隙。',
            '模拟终态倾斜 1.60°，盒柄高 1.50 mm。外框一侧触底，另一侧搭在 3 mm 高的上沿。'])
    head(405,'合爪信号出现时，工件是否已经离座','内圈标称算例    /    高度变化 mm')
    vals=[r for r in sheet('Grip/TransferSeries')if r['path']=='T1'and r['study']=='nominal'and 0<=int(r['relative_ms'])<=600]
    require(len(vals)==61,'T1 time history')
    ax=X+28;ex=X+311
    xp=lambda t:ax+t*(ex-ax)/600
    yp=lambda v:556-v*54
    for h in (0,.5,1.,1.5,2.):
        y=yp(h);end(ax-6,y+3,f'{h:.1f}',8.35,'M',MUTED)
        rule(ax,y,ex,color=RUL,lw=.55,dash=h==.5)
    for t in (0,200,400,600):mid(xp(t),572,str(t),8.35,'M',MUTED)
    for col,n,label,c in [('nominal_z_mm',0,'指令高度',SOFT),('box_z_mm',1,'盒柄高度',TEAL)]:
        a=ax+n*97
        rule(a,431,a+16,color=c,lw=1.8)
        txt(a+22,434,label,8.6,'C',c)
        pathline([(xp(float(r['relative_ms'])),yp(float(r[col])))for r in vals],c,1.7)
    rule(xp(407),yp(.5),xp(407),556,color=RED,lw=.9,dash=True)
    point(xp(407),yp(.5),3.3,RED)
    mid((ax+ex)/2,587,'自夹爪确认阶段结束起算    /    ms',8.6,'C',SOFT)
    tag(X+346,448,'内圈 T1','407','ms','盒柄抬高 0.5 mm 并离座',W-346,RED)
    tag(X+346,529,'外圈 R350','327','ms','同一阈值，按外圈轨迹计算',W-346,RED)
    note(613,['6 组标称算例在夹爪确认结束时均仍触底，随后完成试提并落座。闭合反馈只能证明开关状态。',
              '50 组闭合试验有 4 组末端未落平，含同一低摩擦工况的两档步长。另 2 组张爪对照均未搬起。'])
    bar(650,'把“已闭合”“已离座”和“已落平”分别记录',['应独立记录实际工件在位、两侧承托与释放后高度。接触模型的摩擦、驱动力和阻尼均未实测。',
            '外圈低摩擦下，步长减半后搭边方向翻转，平面余量变动约 0.42 mm。不能据此设定定位补偿。'])
    source(754,'数据    Grip/Transfer.csv  ·  Stages.csv  ·  TransferSeries.csv  ·  Landing.csv  ·  Landing.json')
    source(774,'剖面    PB1、WB1 取自原 STEP。右图取环框近似接触模型的终态，将其位姿代回加工实体。')
    finish()

def electrical():
    begin(8,'08   /   制造与电气','三板连通性与供电余量','制造资料回读覆盖 S2 六层主控、FIO 现场输入和 YT1 夹爪分线板。未进行实板通电、绝缘或温升试验。')
    head(141,'板卡设计与制造层对照','原生工具 4.1.128.eafc08c8')
    cs=sheet('Electrical/Layers')
    rows=[];z=load('Electrical/Native')['source'];d=load('Electrical/Copper')['results']
    for board in ['S2','FIO','YT1']:
        n=z[board];r=next(p for p in d if p['board']==board)
        c=[x for x in cs if x['board']==board]
        w=min(float(x['thinnest_track_mm'])for x in c if x['thinnest_track_mm'])
        h=min(float(x['min_distinct_mm'])for x in c if x['min_distinct_mm'])
        rows.append((board,str(len(c)),str(r['signal_and_power_nets']),
          f"{n['sch']['count']} / {n['copper']['count']} / {n['ratlines']}",
          f'{w:.3f} / {h:.3f}','未检出'))
    grid(157,['板卡','铜层','网络','原理图 / PCB / 飞线','线宽 / 间距  mm','开短路'],[56,48,52,134,123],rows,h=25)
    note(278,['按输出铜层和 IPC-D-356 回读 350 个信号及电源网络。表中线宽取最细绘线，间距取异网铜面最小值。',
              'S2 模板名称仍带双层字样，制板须核实六个铜层。通用规则记录共 2,569 个错误条目、7 个警告。',
              '未连接脚、异面投影、覆铜和孔径等已分类。槽孔、封装外形和厂商工艺须按实际订单复审。'],z=9.45)
    head(350,'48 V 回馈能量筛查','六条轨迹    /    机械能折算    /    余量 J')
    curve=load('Services/Reservoir')['summary']
    cases=['documented_bleed','cap_low','supply_high','sole_cap']
    labels=['标称泄放','电容降低 20%','电源升高 5%','仅靠母线电容']
    tmp=[next(q for q in curve if q['case']==key)for key in cases]
    grid(366,['模型假设','最差能量余量','外圈试验位余量','达到阈值的轨迹'],[131,121,128],
         [(labels[i],f"{q['remaining_J']:+.3f}".replace('-','−'),f"{q['worst_r350_J']:+.3f}".replace('-','−'),str(q['reaches'])+' / 6')for i,q in enumerate(tmp)],
         h=25,align=(1,2,3),mark={(i,1):RED for i in [1,2,3]})
    note(512,['以 8.8 mF 从 48 V 到 53 V 计算，理想可接收 2.222 J。表中负值表示模型所需的额外耗能，',
              '不能用于推算实际过压幅度。必须结合实际电源、吸收装置、温度和示波器记录判定。'])
    head(563,'配线和散件需保留的首件检查')
    note(588,['六路动力支线按合计 8 A 和导体 65 °C 估算。J3 最大压降约 0.398 V，支路合计损耗约 2.17 W。',
              '未计主干和连接器。276 行接线记录中核对 223 条应通或隔离路径。保留维修量后，最紧的',
              'C02-B/L 只余 0.382 mm。若走线路径增加 1%，40 个分支中有 15 个无法保留全部预留量。'])
    bar(646,'加工回读范围',['186 个单实体 STEP 和 1 张垫片 DXF，核对 1,177 项圆柱、开放轮廓和图面特征。',
              '供应商止口、定位销、工作气压、安装栈高、螺纹啮合与真实插拔空间仍需首件检验。'],False)
    source(743,'数据    Electrical/Native.json  ·  Copper.json  ·  Regression/Diagnostics.csv  ·  Fabrication/Bores.csv')
    source(760,'供电    Services/Reservoir.csv  ·  Branches.csv  ·  Electrical/CutMargins.csv')
    source(777,'工艺对照    JLCPCB 公开工艺能力    /    当前订单的层叠和制造公差需单独确认。',
           'https://jlcpcb.com/capabilities/Capabilities')
    finish()
def handover():
    begin(9,'09   /   首件与复验','从计算记录到实物验收','请在独立机号目录填写副本。原有 14 份表单共 1,289 行关注字段为空，本轮未代填任何实测值。')
    head(140,'首件验收顺序','记录包    Records/BenchKit.zip')
    items=[
        ('01–03','图纸与来料','固定版本与肩部配置。确认 ATI 配对认可图、止口、销和栈高。'),
        ('04–06','支承与装配','检验基座固定、紧固、低位管线、工位姿态、退出行程和检修空间。'),
        ('07–08','电气与配线','隔离夹具上验证三板、极性、保护、线序、动态弯曲和维修余量。'),
        ('09–11','防护与供电','独立防坠与保护停止。记录失能后果、母线瞬态和连续工作温升。'),
        ('12–14','驱动与快换','校准六轴并记录停止送达。核对锁紧、工具编码、触点和在座信号。'),
        ('15–16','抓取与在位','分别验证空抓、偏载、吸盘单路丢失、压力误报与工件保留。'),
        ('17–19','视觉与位置','实拍留出点、误差与重复定位。确认整数边界及全部治具侧隙。'),
        ('20–21','联合试验','受防护条件下逐级验证实际载荷。S48 另核助力、支承和支架。')]
    grid(157,['编号','项目','需要留下的证据'],[57,94],items,h=27.5,fontsize=9.4)
    note(426,['每项均需保留机号、物料与固件版次、量具和条件、原始文件、结果、见证与偏差处置。',
              '本报告不授权带电调试、采购或量产。停机和防坠须由具备条件的人员结合现场防护验证。'])
    head(479,'复核本地存档','Python 3.11 以上    /    在 A350 根目录执行')
    box(X,494,W,57,INK)
    txt(X+14,516,'py -B -S -m engineering.final_verify',10.3,'M',WHITE)
    txt(X+14,537,'py -B -S -m engineering.final_verify --require-release',10.3,'M',WHITE)
    note(574,['第一条返回 0 表示文件与关键结果一致。第二条本版返回 2 表示未放行。返回 1 表示证据发生变化。',
              '核对程序为只读。复算请另用副本并按 Methods.md 操作。记录包含总表、14 份原表和 9 份补充表。'])
    from .final_repeat import results
    count=len(list(results()))
    head(625,'回归范围')
    note(649,['原有 73 项工程、板级和数值任务完成。另 9 项通用诊断中 5 项返回非零，共 77 / 82 项退出 0。',
             f'143 份原有输出和 {count} 份新增结果文件分别与独立复算逐字节一致。核对保留了失效样例。'])
    bar(686,'结论仍为 HOLD',['候选补丁只在临时副本测试。没有刷写运动固件、连接执行器或完成实物安全验收。',
             '优先取得双路停机与独立支承证据，再处理吸附、换具、落座和工艺节拍。'])
    source(775,'风险评估参考    OSHA Technical Manual，工业机器人系统及验证。具体防护要求由实际使用条件决定。',
            'https://www.osha.gov/otm/section-4-safety-hazards/chapter-4')
    finish()
def main():
    global g,PN
    validate_counts();hold();negative();fontsetup()
    out=V/'A350-Q26-Verification.pdf'
    from io import BytesIO
    b=BytesIO()
    g=Canvas(b,pagesize=A4,pageCompression=1,invariant=1,lang='zh-CN')
    g.setTitle('A350 六轴机械臂整机验证 | C6 · Q26.1')
    g.setAuthor('A350 / Engineering')
    g.setSubject('离线复核、待解决问题与首件验收')
    for render in (first,shoulder,deformation,pickup,controls,workholding,landing,electrical,handover):render()
    g.save()
    out.write_bytes(b.getvalue())
    print(out.name,PN,len(b.getvalue()))
if __name__=='__main__':main()
