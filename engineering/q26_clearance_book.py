"""Three A4 views of the limiting base edge, with explicit exclusions."""
import json,math,csv,hashlib
import numpy as np
from .paper import Sheet,BK,B,T,V,R,G,LG,WT,L,U,audit
from .q26_clearance import D,PATH,NT,NY,NZ
from .assist_sheets import arrow
DIMS=(297.,210.)
PDF=D/'A350-Q26-Clearance.pdf'
META=json.loads((D/'Summary.json').read_bytes())
HOST=json.loads((D/'Float.json').read_bytes())
M=json.loads((PATH/'Motion.json').read_bytes())
with (D/'Tilt.csv').open(encoding='utf-8-sig')as f:A=list(csv.DictReader(f))
assert META['segments']==96 and HOST['cases']==327 and HOST['samples']==198380
assert 4.3941<M['minimum_at_nearest_sample_mm']<4.3942
assert 3.5435<META['screen_lower_mm']<3.54355
assert HOST['attached_worst_mm']<.00020
ICE='E3F0F7';MINT='E0F2E9';PINK='F8E8EA';STEEL='5A727F';PALE='A7BEC7'
ZONE={'PICK':'拾取','DROP':'放置','HIGH':'高位转运','DOCK':'换具座'}


def begin(p,n,title,subtitle):
    if p.num:p.c.showPage()
    assert p.num==n-1
    p.num=n;p.pages.append(title)
    p.c.bookmarkPage('c'+str(n));p.c.addOutlineEntry(title,'c'+str(n))
    p.rect(12,10,27,10,R)
    p.text(25.5,17.18,'Q26',15,WT,'Mono','C')
    p.text(44,17.45,title,16,BK,'Bold',maxw=170)
    p.text(285,17.,'A350     /     C6      ·      Q26.1',10,B,'Mono','R')
    p.line(12,24,285,24,BK,.3)
    p.text(12,31.4,subtitle,10.4,T,maxw=273)
    p.line(12,188,285,188,BK,.3)
    p.text(12,196,'尺寸 mm    /    理想指令曲线与静态包络    /    不含实机误差、防护和制动距离    /    不作为通电或动作许可',9,T)
    p.text(285,196,'BASE     /    %02d    03'%n,10.3,BK,'Mono','R')


def block(p,x,y,w,title,rows,ink=B):
    p.rect(x,y,w,7.7,ink)
    p.text(x+2.6,y+5.65,title,10.1,WT,'Bold',maxw=w-5)
    for i,s in enumerate(rows):p.text(x+2.5,y+14.9+i*6.2,s,9.8,T,maxw=w-5)


def side(p):
    begin(p,1,'夹爪降到取料点时，哪里最靠近底座',
       '重点看 T1 的 ET 线弯定形壳 Q26H、Q26K，以及回转支承座 B03 的上边。以下为沿 X 方向的支承线示意，省略圆角和与这条边无关的部件。')
    p.rect(12,38,136,126,'F7F9F9')
    p.text(16,45,'Y–Z    /    X 向投影    /    非加工图',9.3,STEEL,'Bold')
    x0=66.;y0=98.;z=4.4
    def point(y,h):return x0+(y-70)*z,y0-(h-92)*z
    def fixed(u,h,top,co,name):
        x,y=point(u,top)
        p.rect(16,y,x-16,z*h,co)
        p.text((16+x)/2,y+h*z/2+1.35,name,11.3,WT,'Bold','C')
    fixed(70,12,92,STEEL,'B03')
    fixed(71,1.8,79.4,PALE,'')
    p.text(30,159.3,'K02',8.8,BK,'Bold','C')
    p.line(16,y0,142,y0,'95BAC9',.19,(1.4,1.4))
    p.line(x0,54,x0,y0,BK,.28,(1.2,1.1))
    p.text(x0-3,56,'Y 70',9.6,STEEL,'Mono','R')
    p.text(17,94.8,'Z 92',9.6,STEEL,'Mono')
    # Full outer tangent (constant offset). Zoom does not extend to the arc.
    g=(33.*9.+35.5)/NT-32.35
    assert abs(g-4.3684824199)<1.e-8
    def at(d,h):
        v=(d*NT+92.-h)/9.+70.
        return point(v,h)
    def fill(a,b,color):
        p.lines([at(a,101),at(b,101),at(b,79),at(a,79)],'',.1,True,color)
    def line(d,ink,w=.29,dash=()):p.lines([at(d,101),at(d,79)],ink,w,dash=dash)
    # Section through the nominal outer hull of the split tube and a wire.
    fill(g,g+8.7,PINK)
    fill(g+1.53,g+7.17,WT)
    fill(g+1.8,g+6.9,ICE)
    line(g,R,.4);line(g+8.7,R,.4)
    line(g+1.53,STEEL);line(g+7.17,STEEL)
    line(g+4.35,B,.27,(3.,1.))
    line(META['screen_lower_mm'],R,.25,(1.3,1.))
    p.text(102,51.5,'ET     /     H + K',10.6,R,'Mono','C')
    p.line(102,54,*at(g+4.35,101),R,.22)
    p.circle(x0,y0,.84,BK)
    d=META['screen_lower_mm']
    a=np.array([x0,y0]);vec=np.array([NY,-NZ])*d*z
    b=a+vec
    p.lines([a,b],BK,.25)
    arrow(p,*a,*(-vec),BK,2.1);arrow(p,*b,*vec,BK,2.1)
    p.lines([a+.54*vec,(67.,76.),(35.,76.)],BK,.18)
    p.text(35,72,'3.54',14,BK,'Mono')
    p.text(16,82.3,'含定位修正的下界',9.4,BK,'Bold')
    p.text(116,115,'ET',9.4,B,'Mono')
    p.line(113,113,*at(g+4.35,88.),B,.21)
    p.line(16,171.5,26,171.5,R,.46)
    p.text(30,172.7,'外壳名义切线',9.2,T)
    p.line(78,171.5,88,171.5,R,.31,(1.3,1.))
    p.text(92,172.7,'修正后的保守边界',9.2,T)
    p.text(13,181,'侧视图按包络画。真实底座在角部收圆，实体间距要结合三维坐标读。',9.3,T,maxw=132)
    block(p,155,38,130,'01    为什么有三个距离',[
        '4.394    名义轨迹最近采样姿态，重新读 CAD 得到的距离。',
        '4.368    用支承线代替底座圆角，在理想拾取位置算下界。',
        '3.543    再计入目标位置、转角修正和 0.005 数值扣量。',
        '这些值的条件不同。实测间隙还会受装配、跟随和受力影响。'])
    block(p,155,87,130,'02    核对位置',[
        'T1 在左后方拾取位置，腕心 X −56，Y 217，最低 Z 303。',
        '沿单位向量 (0, 9, 1) / √82 投影，B03 取 Y 70、Z 92。',
        '线弯两端中心的投影相同，半径 28 加上 PA12 外形 4.35。',
        '摄像机估计的平移与转角按独立最大值一起扣除。'],V)
    block(p,155,136,130,'03    实物还要核什么',[
        '底座相对定位、支承座边口、工具实际外廓、线弯回弹。',
        '运输时的角度误差会被腕心到外壳的距离放大。量具误差、',
        '安装偏心和运动误差都需另留余量。第 2 页给出灵敏度。',
        '不要把现场间隙当成允许手部进入的安全距离。'],R)


def table(p):
    begin(p,2,'整段运动的余量与转角敏感性',
        '每个区域比较固定底座的 32 件与 T1 的 86 件或 T2 的 38 件。按最大开爪向两侧扩展。角度列另加腕心姿态误差，用于比较剩余空间。')
    labels=['工具','区域','移动端','固定端','零附加角','0.10°','0.20°','0.50°','0.75°','1.00°']
    rows=[]
    for u in A:
        v=[float(u[k])for k in ('0_deg_mm','0.1_deg_mm','0.2_deg_mm','0.5_deg_mm','0.75_deg_mm','1_deg_mm')]
        rows.append([u['tool'],ZONE[u['zone']],u['moving'],u['fixed'],*[f'{math.floor(a*100)/100:.2f}'for a in v]])
    p.tbl(12,39,[17,29,40,25,29,26,26,26,27,28],labels,rows,h=8.4,size=9.8,em=(4,8),align=set(range(10)))
    p.text(12,121.4,'出现负数表示这个估算方法无法保证余量为正。是否实际接触，需要按真实形状和误差方向测量。移动端与固定端为零附加角时的限制组合。',9.45,R,'Bold',maxw=273)
    block(p,12,129,132,'怎样覆盖两个采样点之间',[
        '对照三条工位程序中 96 个带工具步骤。换具、取料、',
        '放料段横坐标固定，沿竖直方向取该段最低位置。',
        '圆弧转运段腕心保持 Z 438，以竖直分离量覆盖整段。',
        '不依赖影片帧率。工作半径 350 的独立验证工位另算。',
        '程序取料修正 0.75 mm 与 0.80°，放料平移 0.40 mm。'])
    block(p,151,129,134,'怎样看附加误差',[
        'ρ 是一个零件的最远包络点到腕心的上界。转角为 θ 时，',
        '该点最多移动 2ρ sin(θ/2)。逐件扣除后重新选最小值。',
        '示例    0.20° 时 T1 拾取余量约 2.49 mm，尚未扣直线',
        '位移、装配、柔性变形和量测误差。不能用作允许角度。',
        '不覆盖工件、其他附件、外部防护、人员或制动轨迹。'],R)


def log(p):
    begin(p,3,'来料和装配记录    /    基座与腕端',
        '本页只记录尺寸证据。用独立支承和无能量散件核形。真实运动误差应从有防护与独立测量的试验取得，禁止在机械臂运动时伸手测量。')
    p.text(12,41,'机号与批次                                     量测基准与温度                                    工具序号                               人员                              日期',10.3,BK,'Bold')
    p.line(12,49,285,49,L,.25)
    rows=[
       ('底座基准','W01 与 B03 的真实位置、平行度、边口和紧固件'),
       ('H / K 两半壳','实际外形、装配分缝、座位、ET 护套和固定状态'),
       ('工具对中与空回','快换装配偏心、重复性和随工具换向的角度误差'),
       ('姿态误差','绕腕心的附加空间转角上界，另计测量不确定度'),
       ('平移误差','注册、关节零偏与跟随误差引起的腕心偏移上界'),
       ('受力与弹性','托盒偏载、外伸线缆、工具挠曲和温漂引起的位移'),
       ('现场复核','真实最小间隙、独立制动与防坠记录的文件号')]
    p.tbl(12,55,[49,115,53,56],['条目','待核对内容','上界与单位','证据编号'],[[a,b,'','']for a,b in rows],h=9.5,size=9.8,em=(0,))
    block(p,12,140,132,'已做的主机运算对照',[
        '对 C 语言目标函数运行 327 套位置修正，共 198,380 点。',
        '其中 136,032 点对应带工具阶段。按 301 mm 力臂换算，',
        '样点位置与转角折算差小于 0.00020 mm。',
        '这是数值对照。没有读电机、编码器或现场误差。'])
    block(p,151,140,134,'尚无实物结论',[
        '按实际角度与误差方向另算。将尚未覆盖的位移和尺寸',
        '上界逐项扣除，避免重复扣同一项或把独立项相抵。',
        '逐轴跟随门限不等于整机空间误差限值。即使记录了',
        '正间隙，也必须单独检查全臂、线束、工件和周边。'],R)


def run():
    p=Sheet(PDF,'A350  /  C6 固定底座净空','GAP',DIMS)
    side(p);table(p);log(p);p.save()
    audit(PDF,DIMS)
    print('book',hashlib.sha256(PDF.read_bytes()).hexdigest()[:16])


if __name__=='__main__':run()
