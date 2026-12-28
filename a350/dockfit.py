"""Cold measurement of loose M02/M03 and the two dock stacks. No hardware access."""
from __future__ import annotations
from pathlib import Path
from decimal import Decimal as D
import csv,hashlib,math,re
from . import spec as s

BASE=s.ROOT/'mechanical'/'Interface'/'Dock'
VERSION='DR1'
TOOLS=('T1','T2')
BOLTS=('TM1','TM2','TM3','TM4')
PILOT=('P1','P2','P3','P4')
ZEROS=('R1','R2','R3')
READS=(*BOLTS,'TD',*PILOT,*ZEROS)
HEAD=['项目','记录项','单位','设计参考','实测或包络','备注或依据']
def stamp():
    h=hashlib.sha256(VERSION.encode())
    for f in (BASE/'STEP'/'JG1.step',BASE/'Probe.csv',BASE.parent/'RFQ'/'Stations.csv',
              BASE.parents[1]/'STEP'/'M02.step',BASE.parents[1]/'STEP'/'M03.step'):
        data=f.read_bytes().replace(b'\r\n',b'\n')
        # OCC timestamps belong to the container, not the geometry.
        if f.suffix=='.step':data=data.split(b'\nDATA;\n',1)[1]
        h.update(data)
    return h.hexdigest()[:20]

def records():
    def put(key,text,ref='',unit='mm'):return [key,text,unit,ref,'','']
    yield put('LOT','样件批次与日期',VERSION+'-'+stamp(),'文本')
    yield put('REF','量具编号及校准记录','','文本')
    yield put('U','每项 H 减深度的合成误差绝对上界，含支承及重复性')
    yield put('CENTRE','JG1 对两副 M03 的最大实测偏心上界，含装夹与测量误差','≤0.13')
    for k in READS:yield put('H.'+k,'测量桥在本孔的标定高度','10.00')
    for j in TOOLS:
        for step in ('S','P'):
            for k in ZEROS:yield put(j+'.'+step+'.'+k,('托座测螺钉' if step=='S'else'平板测套')+'，复核平面深度','10.00')
        for k in BOLTS:yield put(j+'.'+k,'从桥顶量到单颗已托紧的螺钉端部','2.25')
        yield put(j+'.TD','从桥顶量到定位销端部','7.00')
        for k in PILOT:yield put(j+'.'+k,'平板托底，量至套端平环','7.80')
        for k in ('EX1','EX2'):yield put(j+'.'+k,'M2 穿过 JG2 后的实测伸出，误差计入 U','3.50')
    yield put('DOC','原厂订单图号、版次与现场基准记录','','文本')
    yield put('MC.LO','A61 至分离面的最短总高','39.90')
    yield put('MC.HI','A61 至分离面的最长总高','39.90')
    yield put('STEM','主盘朝工具最远突出上界，含解锁运动','12.50')
    for j in TOOLS:
        for k,t,ref in (
          ('LOSS','四孔最不利无效啮合长度上界，按厂方定义合并两端倒角等',''),
          ('THREAD','四孔最小允许旋入深度下界','8.00'),
          ('PIN','定位销孔最小无阻深度下界','5.00'),
          ('STOP.LO','装配后两端限位面间距下界','14.80'),
          ('STOP.HI','装配后两端限位面间距上界','14.80'),
          ('SH.LO','M03 实际肩长下界','14.72'),
          ('SH.HI','M03 实际肩长上界','14.72'),
          ('BACK','后限位相对 M02 背面最大沉入量，若共面填 0','0'),
          ('FREE','原厂确认环带最小净空深度，含盖及变形',''),
          ('TC.LO','分离面到托板实际落座面的距离下界','43.40'),
          ('TC.HI','分离面到托板实际落座面的距离上界','43.40'),
          ('DOCK.LO','预接合点 A61 到座承托面的最小距离','83.80'),
          ('DOCK.HI','预接合点 A61 到座承托面的最大距离','83.80'),
          ('OUT','退出终点 A61 到座承托面的最小距离','99.30'),
          ('SIDE','分离面中心在 X、Z 各轴的绝对偏移最大值','≤0.20'),
          ('TILT','两端面法线间的最大合角','≤0.20'),
          ('YAW','绕接合轴的最大绝对扭角','≤0.25')):
            yield put(j+'.'+k,t,ref,'°' if k in ('TILT','YAW')else'mm')

def blank(path):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([HEAD,*records()])

def parse(path,bench=False):
    def bad(k):raise ValueError('测量表缺项或数据异常 '+k)
    if Path(path).stat().st_size>300000:bad('CSV')
    with Path(path).open(encoding='utf-8-sig',newline='')as f:
        try:rows=list(csv.reader(f,strict=True))
        except csv.Error:bad('CSV')
    if not rows or rows[0]!=HEAD:bad('列名')
    source={v[0]:v for v in records()}
    data={}
    for row in rows[1:]:
        if len(row)!=len(HEAD)or row[0]not in source or row[0]in data or row[:4]!=source[row[0]][:4]:
            bad('ID、参考值或模板版本')
        data[row[0]]=row[4].strip()
    if data.keys()!=source.keys():bad('ID')
    values={}
    for key,r in source.items():
        if bench and key=='DOC':break
        v=data[key]
        if r[2]=='文本':
            if (not 1<=len(v)<=128 or v.upper()in ('NONE','N/A','TBD','-','无','待定','示例','未填') or
                any(ord(c)<32 for c in v)):bad(key)
            values[key]=v
        else:
            if not re.fullmatch(r'\d{1,3}(?:\.\d{1,6})?',v,re.ASCII):bad(key)
            values[key]=D(v)
    return values

def numbers(x):
    if isinstance(x,D):return float(x)
    if isinstance(x,dict):return {k:numbers(v)for k,v in x.items()}
    if isinstance(x,(list,tuple)):return list(map(numbers,x))
    return x

def face(master,tool,dock,tilt):
    """Projected along rack normal. The translated intervals use actual axial
    projections for dock and tool. Master is an axial distance before
    projection. Tilt expands each edge about the centre by R*sin(theta).
    """
    lo=dock[0]-master[1]-tool[1];hi=dock[1]-master[0]-tool[0]
    angle=math.radians(float(tilt))
    hi+=D(math.ceil(float(master[0])*2*math.sin(angle/2)**2*1e6))/10**6
    def edge(r):
        # Round out to the next micrometre/1000, including near zeros.
        d=D(math.ceil(r*math.sin(angle)*1e6))/10**6
        return [lo-d,hi+d]
    return dict(centre=[lo,hi],disk_R25=edge(25.),outer_reference_R70=edge(70.))

def measure(v,bench=False):
    issues=[]
    result=dict(status='',offline=True,motion=False,order=False,scope='loose_parts' if bench else'cold_review',
                lot=v['LOT'],gauge=v['REF'],template=stamp(),tools={},issues=issues)
    def need(ok,k,desc):
        if not ok:issues.append([k,desc])
    def pair(k,low,high):
        a,b=v[k+'.LO'],v[k+'.HI']
        if not D(low)<=a<=b<=D(high):raise ValueError(k+' 范围颠倒或基准错误')
        return a,b
    u=v['U']
    if u<=0:raise ValueError('U 须含非零测量误差')
    need(u<=D('.10'),'U','误差预算过大，请改量法')
    need(v['CENTRE']<=D('.13'),'CENTRE','检查台阶与套的同心、卡滞和倒角')
    for k in READS:need(D('9.97')<=v['H.'+k]<=D('10.03'),'H.'+k,'标定高度超出图样')
    for j in TOOLS:
        row=result['tools'][j]={}
        f=lambda k:v[j+'.'+k]
        tag=lambda k:j+'.'+k
        heights={k:v['H.'+k]-f(k)for k in (*BOLTS,'TD',*PILOT)}
        zeros=[v['H.'+k]-f(step+'.'+k)for step in ('S','P')for k in ZEROS]
        row['datum_error_mm']=max(map(abs,zeros))
        need(row['datum_error_mm']<=min(D('.03'),u),tag('R'),'复查桥底贴合、清洁、顶杆偏载及零位')
        row['screws_mm']={k:[heights[k]-u,heights[k]+u] for k in BOLTS}
        for k,(lo,hi) in row['screws_mm'].items():
            need(lo>=D('7.50')and hi<=8,tag(k),'伸出区间超限，单独选配')
        row['pin_mm']=[heights['TD']-u,heights['TD']+u]
        need(row['pin_mm'][0]>=D('2.9')and row['pin_mm'][1]<=D('3.1'),tag('TD'),'销伸出偏离 3.00 ± 0.10 试配值')
        flat=[heights[k]for k in PILOT]
        lo,hi=min(flat)-u,max(flat)+u
        row['pilot_flush_mm']=[lo,hi]
        need(lo>=D('2.1')and hi<=D('2.3') and max(flat)-min(flat)<=D('.04'),tag('P'),'平板定位套伸出或四点差异超出试配值')
        for k in ('EX1','EX2'):
            need(D('3.0')<=f(k)-u<=f(k)+u<=D('3.8'),tag(k),'复查手提片 M2 有效伸入，逐颗确认不触底')
        if bench:continue
        result['basis']=v['DOC']
        master=pair('MC',20,65)
        need(0<f('THREAD')<=8 and f('LOSS')<8,tag('THREAD'),'确认螺孔深度与无效牙长度')
        row['effective_min_mm']=min(x[0]for x in row['screws_mm'].values())-f('LOSS')
        row['bottom_free_mm']=f('THREAD')-max(x[1]for x in row['screws_mm'].values())
        need(row['effective_min_mm']>=D('7.50'),tag('LOSS'),'扣除倒角等后有效啮合不足')
        need(row['bottom_free_mm']>0,tag('THREAD'),'保守深度下可能触底')
        need(row['pin_mm'][1]<f('PIN')<=5,tag('PIN'),'销可能触底或供应商孔深与设计不同')
        stop=pair(tag('STOP'),13,16);sh=pair(tag('SH'),13,16)
        travel=[stop[0]-sh[1],stop[1]-sh[0]]
        row['pilot_float_mm']=travel
        row['pilot_farthest_mm']=hi+travel[1]
        row['pilot_min_mm']=lo-f('BACK')
        row['cover_free_mm']=f('FREE')-row['pilot_farthest_mm']
        need(travel[0]>=0 and travel[1]<=D('.15') and f('BACK')<=travel[1],tag('STOP'),'肩部可能顶住或定位套游隙偏大')
        need(row['pilot_min_mm']>0 and 0<f('FREE')<=5 and row['cover_free_mm']>0,tag('FREE'),'套可能失去导向或顶住盖，查原厂环带净空')
        tool=pair(tag('TC'),22,65);dock=pair(tag('DOCK'),50,120)
        if f('TILT')>90 or f('YAW')>180:raise ValueError(tag('TILT/YAW'))
        need(f('SIDE')<=D('.20')and f('TILT')<=D('.20')and f('YAW')<=D('.25'),tag('POSE'),'偏差超过本机试排范围')
        row['prelock_mm']=face(master,tool,dock,f('TILT'))
        for key,(low,high) in row['prelock_mm'].items():
            need(low>0 and high<=D('1.50'),tag('DOCK.'+key),'预接合外缘可能接触或间隙偏大，复核站高与倾角')
        released=f('OUT')-master[1]-tool[1]
        row['retracted_min_mm']=released
        row['stem_free_mm']=released-v['STEM']-(row['prelock_mm']['centre'][0]-row['prelock_mm']['disk_R25'][0])
        need(D('12.5')<=v['STEM']<16 and row['stem_free_mm']>0 and f('OUT')<=120,tag('OUT'),'退离余量不足或突出量与图样不符')
    result['status']='hold' if issues else 'bench_review' if bench else 'manual_review'
    return numbers(result)

def design():
    def values(path):
        with path.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
    data=values(BASE/'Stroke.csv')
    if {(r['case'],r['tool'])for r in data}!={(a,t)for a in ('aligned','teach','trial','stress')for t in TOOLS}:
        raise ValueError('查不到完整退离数据')
    seam=round(s.SEAM-s.HUB,6)
    tool=round(s.GRIP-s.SEAM,6)
    return dict(status='nominal_only',motion=False,order=False,template=stamp(),
                A61_to_interface_mm=seam,tool_to_seat_mm=tool,
                prelock_distance_mm=round(seam+tool+s.LOCK_GAP,6),
                M5_mm=round(16-(14.8-6.55),5),pilot_mm=[round(17-14.8,5),round(17-14.72,5)],
                R25_gap_mm=numbers(face([D('39.90')]*2,[D('43.40')]*2,[D('83.80')]*2,D('.20'))['disk_R25']),
                customer_lower_mm={j:{r['case']:float(r['lower_mm'])for r in data if r['tool']==j}for j in TOOLS},
                scope='只读设计条件。M01、盖板环带净空和有效牙长待原厂确认。两工具的 0–16 mm 外部间隙取自归档计算。')
def command(sub):
    p=sub.add_parser('fit-dock',help='离线检查工具盘螺钉、定位套、落座高度与偏斜')
    m=p.add_mutually_exclusive_group(required=True)
    m.add_argument('--design',action='store_true',help='显示设计值和退离包络')
    m.add_argument('--blank',type=Path,metavar='CSV',help='生成空白测量表，不覆盖已有文件')
    m.add_argument('--batch',type=Path,metavar='CSV',help='读取已填的两副试件')
    p.add_argument('--bench',action='store_true',help='随 --batch 使用，仅处理 DOC 之前的台架散件记录')
def run(a):
    if a.bench and not a.batch:raise ValueError('--bench 需配合 --batch')
    if a.blank:
        blank(a.blank)
        return dict(status='blank',path=str(a.blank),input_count=len(list(records())))
    if a.batch:return measure(parse(a.batch,a.bench),a.bench)
    return design()
