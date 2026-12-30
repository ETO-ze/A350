"""Q26 offline measurements in mm. No bus, serial port or release path.

Direct indicator readings use the stated absolute error in U. LO/HI
dimensions and maximum departures are *bounds after metrology error*
and must include form, temperature, setup and repeatability.
"""
from __future__ import annotations
from decimal import Decimal as D
from pathlib import Path
import csv,hashlib,json,math,re
from .spec import ROOT
from .dockfit import face,numbers

BASE=ROOT/'mechanical/Interface/Q26'
HEAD=['ID','测量项','单位','设计参考','实测或包络','备注及来源']
TOOLS=('T1','T2')
TM=('TM1','TM2','TM3','TM4')
ZEROS=('R1','R2','R3')
POINTS=(*TM,'TD',*ZEROS)
SCOPE='仅核散件几何和来料上、下界。接合靶距按刚体估算，须另测信号、偏心及弹性位移。结果不授权采购、加压、运动或承载。'
SCHEMA='Q26-1'


def identity():
    h=hashlib.sha256(SCHEMA.encode())
    for k in ('Gauge/Q26J.step','Gauge/Q26V.step','Gauge/Probe.csv','STEP/Q26A.step',
              'STEP/Q26B.step','STEP/Q26C.step','STEP/Q26D.step','RFQ/Stations.csv','RFQ/Stroke.csv'):
        b=(BASE/k).read_bytes().replace(b'\r\n',b'\n')
        if k.endswith('.step'):b=b.split(b'\nDATA;\n',1)[-1]
        h.update(b)
    return h.hexdigest()[:18]


def form():
    def r(k,name,ref='',unit='mm'):return [k,name,unit,ref,'','']
    yield r('LOT','批次、日期与两副配对号',SCHEMA+'-'+identity(),'文本')
    yield r('METER','量具编号及校准依据','','文本')
    yield r('U','H 减深度的绝对误差上界，含支承、重复定位和温差','0 < U ≤ 0.03')
    for k in POINTS:yield r('H.'+k,'环的局部标定高度','10.00')
    for j in TOOLS:
        for k in ZEROS:yield r(j+'.'+k,'环上表面至 Q26A 的基准复零深度','10.00')
        for k in TM:yield r(j+'.'+k,'环上表面至单颗已托紧的螺钉端部，按最终配对号','2.25')
        yield r(j+'.TD','环上表面至压装后销端中心','7.00')
        for key,name,nom in (
          ('SEAT','成品止口有效内径','50.10'),
          ('FACE','桥厚，从装滑板的平面到工具盘贴面','14.80'),
          ('LIP','外缘止口从工具盘贴面凸起高度','1.50'),
          ('PIN','配合销圆柱段直径，成品','2.995'),
          ('SLIDE','成品滑板厚度','8.00'),
          ('BD','两只 Q26D 有效外径','5.990'),
          ('BL','两只 Q26D 肩下长度','11.00'),
          ('BF','两只 Q26D 凸缘厚度','1.50'),
          ('BS','Q26A 上排两导孔直径','6.017'),
          ('BH','两上孔平底有效深度','3.40'),
          ('SL','滑板左孔直径和右槽宽的共同包络','6.017'),
          ('TOP','上排两只 M3×18 头下实长','18.00'),
          ('LOW','下排两只 M3×14 头下实长','14.00'),
          ('FLAG','钢靶厚度，含表面防护','1.00'),
          ('FSC','两只靶螺钉 M2×6 头下实长','6.00'),
          ('GAP','静置测靶面到 D04 距离，含两次落座和倾斜','0.90')):
            for z,t in (('LO','下界'),('HI','上界')):yield r(j+'.'+key+'.'+z,name+t,nom)
        for k,t,x in (
          ('BORE','桥中心孔全长可通过直径下界','26.60'),
          ('SHIFT','两定位孔系最不利错位，左孔径向和右槽横向，含垂直度','≤0.012'),
          ('AX','右槽两端对配衬套的最小纵向余量','≥0.25'),
          ('EXIT','两 M4 内螺纹全长最小通径下界','≥3.20'),
          ('ERR','上排 M3 对衬套通径的径向偏差上界','≤0.07'),
          ('M3','上排 M3 最大外径或光杆直径上界','3.00'),
          ('TIP','靶孔从沉位起最小可旋入深度下界','≥5.30'),
          ('PITCH','两座肩面高度差上界','≤0.02')):
            yield r(j+'.'+k,t,x)
    yield r('DOC','原厂认可图号、版次及检修意见依据','','文本')
    for k,t,w in (
      ('MC.LO','A61 至分离面总高下界','39.90'),('MC.HI','A61 至分离面总高上界','39.90'),
      ('STEM','主盘朝工具最远突出量上界','12.50')):
        yield r(k,t,w)
    for j in TOOLS:
        for k,t,x in (
          ('OD.LO','外缘有效直径下界，含形状及表面处理','49.96 … 50.03'),
          ('OD.HI','外缘有效直径上界，含形状及表面处理','49.96 … 50.03'),
          ('ECC','外缘对单销装配基准的径向总误差上界，含双方与装夹',''),
          ('LAND0','外缘有效圆柱开始位置最远值，自贴面量','≤0.25'),
          ('LAND1','外缘有效圆柱结束位置最近值，自贴面量','≥1.35'),
          ('SKIRT','凸缘容许进入深度下界，计入模块、口、盖及变形',''),
          ('LOSS','四孔最不利无效啮合量上界，按供方定义计入两端倒角等',''),
          ('FREE','螺孔实测最大允许旋入深度的保守下界，含端部','8.00'),
          ('DDEPTH','供方销孔可用深度下界','5.00'),
          ('DIA.LO','销孔有效内径下界','3.000'),('DIA.HI','销孔有效内径上界','3.010'),
          ('QC.LO','工具盘厚度下界','20.60'),('QC.HI','工具盘厚度上界','20.60'),
          ('TC.LO','分离面到 D02 承托面的投影下界','43.40'),
          ('TC.HI','分离面到 D02 承托面的投影上界','43.40'),
          ('PRE.LO','预接合位 A61 至座肩最小距离','83.80'),
          ('PRE.HI','预接合位 A61 至座肩最大距离','83.80'),
          ('OUT','退出位置 A61 至座肩最小距离','99.30'),
          ('SIDE','中心在 u、v 两方向平移绝对值的较大上界','≤0.20'),
          ('TILT','两端面法线合角上界','≤0.20'),
          ('YAW','绕接合轴的扭角绝对值上界','≤0.25')):
            yield r(j+'.'+k,t,x,'°'if k in ('TILT','YAW')else'mm')


def template(p):
    p=Path(p)
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('x',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([HEAD,*form()])


def parse(p,bench=False):
    p=Path(p)
    if p.stat().st_size>240000:raise ValueError('请核对文件')
    with p.open(encoding='utf-8-sig',newline='')as f:
        try:rows=list(csv.reader(f,strict=True))
        except csv.Error as e:raise ValueError('CSV 格式错误')from e
    master={r[0]:r for r in form()}
    if not rows or rows[0]!=HEAD:raise ValueError('表头与设计版次不符')
    raw={}
    for row in rows[1:]:
        if len(row)!=6 or row[0]not in master or row[0]in raw or row[:4]!=master[row[0]][:4]:
            raise ValueError('模板版次、设计输入列或 ID 不符')
        raw[row[0]]=row[4].strip()
    if raw.keys()!=master.keys():raise ValueError('缺行')
    values={}
    for k,r in master.items():
        if bench and k=='DOC':break
        x=raw[k]
        if r[2]=='文本':
            if not 2<=len(x)<=132 or x.upper()in ('TBD','NA','N/A','NONE','未填','待定','示例','待确认')or any(ord(c)<32 for c in x):
                raise ValueError('未填依据 '+k)
            values[k]=x
        else:
            if not re.fullmatch(r'(?:\d{1,3}(?:\.\d{1,6})?|\.\d{1,6})',x,re.ASCII):raise ValueError('尺寸缺失或格式异常 '+k)
            values[k]=D(x)
    return values

def review(v,bench=False):
    problems=[]
    d=dict(stage='loose_and_rack'if bench else'supplier_and_loose',serial=v['LOT'],meter=v['METER'],
        tools={},issues=problems,template=identity(),scope=SCOPE,order=False,motion=False,offline=True)
    def need(ok,key,msg):
        if not ok:problems.append([key,msg])
    def rng(k,a,b):
        x,y=v[k+'.LO'],v[k+'.HI']
        if not 0<x<=y:raise ValueError('区间无效 '+k)
        need(D(a)<=x<=y<=D(b),k,'包络超出试配图控制范围')
        return x,y
    u=v['U']
    if u<=0:raise ValueError('U 需包含非零误差')
    need(u<=D('.03'),'U','绝对误差上界超过 0.03')
    for p in POINTS:need(D('9.98')<=v['H.'+p]<=D('10.02'),'H.'+p,'检查测量环高度和校准状态')
    for j in TOOLS:
        r=d['tools'][j]={}
        def key(k):return j+'.'+k
        def f(k):return v[key(k)]
        def size(k,a,b):return rng(key(k),a,b)
        def must(ok,k,msg):need(ok,key(k),msg)
        p={a:v['H.'+a]-f(a)for a in POINTS}
        r['zero_error']=max(abs(p[q])for q in ZEROS)
        must(r['zero_error']<=min(D('.010'),u),'R','基准读数偏大。检查端面和测量环贴合')
        r['projection']={a:[p[a]-u,p[a]+u]for a in (*TM,'TD')}
        for k in TM:
            lo,hi=r['projection'][k]
            must(lo>=D('7.50')and hi<8,k,'M5 实配伸出超界，需逐颗配对')
        pin=r['projection']['TD']
        must(D('2.95')<=pin[0]and pin[1]<=D('3.05'),'TD','核销肩、根部沉入量及贴合')
        seat=size('SEAT','50.085','50.115')
        a=size('FACE','14.78','14.82')
        lip=size('LIP','1.47','1.53')
        qdp=size('PIN','2.992','2.998')
        t=size('SLIDE','7.975','8.025')
        outer=size('BD','5.985','5.995')
        gl=size('BL','10.98','11.02')
        flange=size('BF','1.48','1.52')
        bush=size('BS','6.010','6.025')
        depth=size('BH','3.37','3.43')
        tongue=size('SL','6.010','6.025')
        top=size('TOP','17.88','18.08')
        low=size('LOW','13.88','14.08')
        flag=size('FLAG','.97','1.03')
        m2=size('FSC','5.89','6.04')
        gap=size('GAP','.65','1.15')
        r['D04_rest_mm']=gap
        r['J_min_radial']=(seat[0]-D('49.73'))/2
        must(D('26.55')<=f('BORE')<=D('26.65'),'BORE','中心通道超出图样，另核拆除滑板后的完整路径')
        must(f('PITCH')<=D('.02'),'PITCH','两侧座肩需修配等高')
        # Two clearance lands on one sleeve. Offsets are combined errors
        # registered in the actual assembled frame at the two ends.
        r['bush_radial_remaining']=(bush[0]+tongue[0])/2-outer[1]-f('SHIFT')
        must(r['bush_radial_remaining']>=D('.003')and f('SHIFT')<=D('.012'),'SHIFT','圆孔或槽的横向余量不足，需合镗复测')
        must(D('.25')<=f('AX')<=D('.50'),'AX','右槽纵向余量异常')
        r['bush_end_mm']=[depth[0]+t[0]-gl[1],depth[1]+t[1]-gl[0]]
        must(r['bush_end_mm'][0]>=D('.30')and r['bush_end_mm'][1]<=D('.50'),'BH','套筒可能抵底或导向不足')
        r['M3_radial']=(f('EXIT')-f('M3'))/2-f('ERR')
        must(D('3.20')<=f('EXIT')<=D('3.46')and D('2.8')<=f('M3')<=3 and f('ERR')<=D('.07') and
             r['M3_radial']>=D('.03'),'EXIT','M3 穿 M4 处余量不足，检查毛刺、配钻位置和全长通径')
        r['M3_upper']=[top[0]-flange[1]-t[1]-depth[1],top[1]-flange[0]-t[0]-depth[0]]
        r['M3_lower']=[low[0]-t[1],low[1]-t[0]]
        r['M2_flag']=[m2[0]-flag[1],m2[1]-flag[0]]
        must(D('4.85')<=r['M3_upper'][0]and r['M3_upper'][1]<=6,'TOP','上排旋入长度不符')
        must(D('5.8')<=r['M3_lower'][0]and r['M3_lower'][1]<=7,'LOW','下排旋入长度不符')
        must(D('5.30')<=f('TIP')<=D('6.20') and r['M2_flag'][0]>=D('4.8') and
             f('TIP')-r['M2_flag'][1]>=D('.20')and r['M2_flag'][1]<=D('5.1'),'TIP','固定靶片的 M2 余深不足')
        if bench:continue
        d['basis']=v['DOC']
        mc=rng('MC','39.75','40.05')
        od=size('OD','49.96','50.03')
        fit=size('DIA','3','3.010')
        qc=size('QC','20.45','20.75')
        tool=size('TC','43.1','43.7')
        pre=size('PRE','83.4','84.4')
        r['register_mm']=[(seat[0]-od[1])/2-f('ECC'),(seat[1]-od[0])/2+f('ECC')]
        r['pin_radial_mm']=(fit[0]-qdp[1])/2
        must(r['pin_radial_mm']>=D('.001') and r['register_mm'][0]>0 and r['register_mm'][1]<=D('.105'),
             'ECC','外缘与单销可能互顶，或最大游隙偏大。按实物拟合，禁强拉')
        must(f('LAND0')<=D('.25')and D('1.35')<=f('LAND1')<=f('SKIRT')<=qc[0]and f('SKIRT')-lip[1]>=D('.10'),
             'LAND','外缘有效长度或轴向余隙不足')
        r['M5_effective']=min(r['projection'][k][0]for k in TM)-f('LOSS')
        r['M5_tail']=f('FREE')-max(r['projection'][k][1]for k in TM)
        must(r['M5_effective']>=D('7.5')and f('FREE')<=8 and r['M5_tail']>=D('.05'),
             'THREAD','按供方定义的有效啮合或最差余深不足。复核 M5，不可加力补偿')
        must(pin[1]+D('.25')<=f('DDEPTH')<=5,'DDEPTH','定位销余深不足')
        envelope=[qc[0]+a[0]+D('7.98'),qc[1]+a[1]+D('8.02')]
        r['face_stack']=envelope
        must(envelope[0]<=tool[1] and envelope[1]>=tool[0],'TC','三个配合面的尺寸链与装后实测区间不相交')
        if f('TILT')>90 or f('YAW')>180:raise ValueError(key('TILT/YAW'))
        must(f('TILT')<=D('.20')and f('SIDE')<=D('.20')and f('YAW')<=D('.25'),
             'POSE','机侧偏差超过本项目试排边界')
        r['prelock_mm']=face(mc,tool,pre,f('TILT'))
        for zone,(x,y)in r['prelock_mm'].items():
            must(x>0 and y<=D('1.50'),'PRE.'+zone,'按角度外推后可能提前接触或超出预接合距离')
        # During seat + confirm_id the PLC still requires rack presence.
        # Project a standard 8x8 target around (46,14) with 1 mm in-plane
        # registration allowance. sqrt(51^2+19^2) < 55. Use outward rounding.
        # This geometry cannot bound real compliance or switching delay.
        dz=D(math.ceil(55*math.sin(math.radians(float(f('TILT'))))*1e6))/10**6
        lift=r['prelock_mm']['centre'][1]+dz
        upper=gap[1]+max(D(0),lift)
        r['D04_seat_mm']={'radius':55,'lift_hi':lift,'gap_hi':upper,'remaining':D('1.60')-upper}
        must(upper<=D('1.60'),'D04','锁紧时钢靶可能超出 1.60 设定区。重核预接合高度、倾斜和探头位置，实测全程信号')
        r['withdrawn_stem_mm']=f('OUT')-mc[1]-tool[1]-v['STEM']-(
            r['prelock_mm']['centre'][0]-r['prelock_mm']['disk_R25'][0])
        must(D('12.50')<=v['STEM']<16 and r['withdrawn_stem_mm']>0 and D('98.90')<=f('OUT')<=D('99.70'),
             'OUT','退出位置或中心突出余量不符')
    d['status']='hold'if problems else'bench_review'if bench else'manual_review'
    return numbers(d)


def summary():
    def read(k):
        with (BASE/k).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
    rows=read('RFQ/Stroke.csv')
    if len(rows)!=8 or any(int(r['unseparated'])for r in rows):raise ValueError('退离数据不完整')
    return dict(status='design_only',scope=SCOPE,template=identity(),rows=len(list(form())),
       nominal_mm=dict(centre=26.60,register=50.10,ear_step=8,probe_depth=2.25,bolt=7.75,side_slide=320.,flag_gap=.90),
       trial_bounds_mm={r['tool']:float(r['lower_mm'])for r in rows if r['case']=='trial'},
       movement=False,order=False,motion=False,offline=True)


def command(cmd):
    p=cmd.add_parser('fit-q26',help='Q26 散件、定位、回件尺寸复核。仅离线。')
    sel=p.add_mutually_exclusive_group()
    sel.add_argument('--blank',type=Path,help='生成新测量表')
    sel.add_argument('--read',type=Path,help='只读一份测量记录')
    p.add_argument('--bench',action='store_true',help='只读 DOC 之前的散件及座肩、靶距部分')
    p.add_argument('--json',action='store_true',help='含所有计算值')


def run(a):
    try:
        if a.bench and not a.read:raise ValueError('--bench 需配合 --read')
        if a.blank:
            template(a.blank)
            d={**summary(),'saved':str(a.blank)}
        elif a.read:d=review(parse(a.read,a.bench),a.bench)
        else:d=summary()
    except (ValueError,OSError)as e:
        print(str(e));return 2
    if a.json:print(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False))
    elif a.read:
        print(d['serial'],d['meter'],d['status'])
        for k,t in d['issues']:print(k,t)
        print(SCOPE)
    else:
        print('Q26',d['template'],'   记录项',d['rows'])
        print('空表  '+str(a.blank)if a.blank else '静态试排   M5 伸出 7.75 mm   止口 Ø50.10   通道 Ø26.60')
        print(SCOPE)
    return 3 if d['status']=='hold'else 0
