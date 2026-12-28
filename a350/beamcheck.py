"""Hand-operated, single-scale centre-of-mass measurement, never a motion gate."""
from pathlib import Path
from decimal import Decimal as D, ROUND_CEILING, ROUND_FLOOR
import csv,hashlib,json,re
from . import spec as s
from .balance import NAMES,TESTS,BOXES,LIMIT,TARE,count_load,payload
OUT=s.ROOT/'mechanical'/'Beam'
HEAD=['编号','记录项','单位','设计参照','实测或文本','加载后_g','卸下后_g','依据或备注']
ARMS=D(120)
REFS={'A':(-60,-32),'B':(-60,32),'C':(60,-32),'D':(60,32)}
SENSE=('X+','X-','Y+','Y-')
def stamp():
    h=hashlib.sha256(b'A350-Beam-r2')
    for file in ['Parts.csv','Drill.csv','Pads.csv','Reactions.csv']:
        h.update((OUT/file).read_bytes().replace(b'\r\n',b'\n'))
    return h.hexdigest()[:18]
def tray(setup):
    if setup not in NAMES:raise ValueError('装配号不符')
    return 'GB3'if setup in TESTS or setup in BOXES else'GB2'
def form(k):
    start=[['LOT','样件编号与日期','文本','GB-'+stamp()+' / '+k+' / '+tray(k)],
        ['CAL','秤、独立量具、校准记录和参考件编号','文本',''],
        ['CAP','秤的有效量程上限，含全部预载','g','实秤'],
        ['UG','总重、空重及每项净重的单次误差上界','g','正数'],
        ['UR','右秤一次读数的绝对误差上界','g','含分辨率'],
        ['UA','差值额外误差，含调平、挠度与复位','g','正数'],
        ['UP','每条有效支线相对 ±120 的误差上界','mm','正数'],
        ['UC','提手相对量座轴线最大投影误差，含转角','mm','正数'],
        ['REF','独立核定的参考质量，底面不大于 Ø38','g','100 至 400'],
        ['U_REF','参考质量绝对误差上界','g','正数'],
        ['U_X','参考件质心沿桥板 X 的定位误差上界','mm','正数'],
        ['TARE','组装完毕的空托具，含盖和紧固件','g',str(TARE[k])],
        ['GROSS','独立总重，含净件与空托具','g','≤409.3']]
    for i in range(count_load(k)):
        name='第 '+str(i+1)+' 槽净重，空槽填 0'if k=='C6'else(
             '第 '+str(i+1)+' 条 P14 实重'if k in TESTS else'工件净重，含附加件')
        start.append(['N'+str(i+1),name,'g','−Y 至 +Y'if k=='C6'else''])
    for name,(x,y) in REFS.items():
        start.append(['REF-'+name,f'裸桥放参考件，位置 ({x}, {y})','三读数','空 / 放 / 空'])
    for code in SENSE:
        start.append([code,'该向朝秤，空座 / 加托具 / 空座','三读数','复位后读'])
    return [HEAD,*[r+['']*4 for r in start]]
def blank(path,k):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('x',encoding='utf-8-sig',newline='')as f:csv.writer(f,lineterminator='\n').writerows(form(k))
def val(token,where,zero=False):
    text=token.strip()
    if not re.fullmatch(r'(?:[0-9]{1,6}(?:\.[0-9]{1,8})?|\.[0-9]{1,8})',text):
        raise ValueError(where+' 需要十进制数字')
    x=D(text)
    if not 0<=x<=100000 or (not x and not zero):raise ValueError(where+' 需要有效正数')
    return x
def parse(path,k,raw=None):
    path=Path(path)
    if path.stat().st_size>120000:raise ValueError('称量表过大')
    try:
        with path.open(encoding='utf-8-sig',newline='')as f:data=list(csv.reader(f,strict=True))
    except csv.Error as e:raise ValueError('CSV 格式错误')from e
    expected=form(k)
    if len(data)!=len(expected)or data[0]!=HEAD:raise ValueError('请使用完整的对应版本表格')
    if raw is not None:raw.update({row[0]:row[4:]for row in data[1:]if row})
    result={}
    for a,b in zip(data[1:],expected[1:],strict=True):
        code=b[0]
        if len(a)!=len(HEAD)or a[:4]!=b[:4]:raise ValueError(code+' 列数、装配、行序或版本不符')
        if b[2]=='三读数':
            result[code]=[val(t,code)for t in a[4:7]]
            continue
        if a[5]or a[6]:raise ValueError(code+' 只填实测或文本列')
        if b[2]=='文本':
            x=a[4].strip()
            if not x or x[0]in '=+-@'or len(x)>250:raise ValueError('请填写 '+code+' 的文本')
            result[code]=x
        else:result[code]=val(a[4],code,code.startswith('N'))
    return result
def interval(v):
    return [float(d.quantize(D('.000001'),rounding=rule))for d,rule in
        zip(v,(ROUND_FLOOR,ROUND_CEILING),strict=True)]
def inv(r,weight,ug,ur,ua,up):
    low,high=min(r[0],r[2]),max(r[0],r[2])
    left=r[1]-high-2*ur-ua
    right=r[1]-low+2*ur+ua
    if not (0<left<=right<weight-ug and 0<weight-ug):
        raise ValueError('扣除误差后应有 0 < 右侧净反力 < 独立总重')
    # x = R / W * xR + (1-R/W) * xL. The two weights sum to 1.
    # Hence an up bound on both support positions enters exactly once.
    lo=2*ARMS*left/(weight+ug)-ARMS-up
    hi=2*ARMS*right/(weight-ug)-ARMS+up
    estimate=ARMS*((2*r[1]-r[0]-r[2])/weight-1)
    return (lo,hi),estimate,(left,right)
def calculate(k,data):
    ug,ur,ua,up,uc=[data[i]for i in ('UG','UR','UA','UP','UC')]
    gross=data['GROSS'];tare=data['TARE'];mass=data['REF']
    if not 100<=mass<=400 or data['U_REF']>=mass:raise ValueError('须使用适用范围内的已核定参考件')
    if min(tare,gross)<=ug or up>=ARMS:raise ValueError('误差与实测范围不相容')
    loads=[data['N'+str(j+1)]for j in range(count_load(k))]
    _,reasons,notes=payload(k,float(gross),list(map(float,loads)),float(ug))
    if any(0<v<=ug for v in loads):reasons.append('非空载荷扣除误差后须大于零')
    massdelta=gross-tare-sum(loads)
    totalerr=ug*(2+sum(v>0 for v in loads))
    if abs(massdelta)>totalerr:reasons.append('独立空重与净件之和与总重不相容')
    if abs(tare-D(str(TARE[k])))>D(str(TARE[k]))*D('.05'):notes.append('空托具实测偏离设计值超过 5%')
    probes={};axes={};meas={};peak=D(0)
    for code in [*('REF-'+x for x in REFS),*SENSE]:
        r=data[code]
        peak=max(peak,max(r))
        if max(r)+ur>=data['CAP']:reasons.append(code+' 量程不足，须核对实际预载')
        if abs(r[2]-r[0])>2*ur+ua:reasons.append(code+' 空载未复位')
        ref=code.startswith('REF')
        try:
            (lo,hi),centre,delta=inv(r,mass if ref else gross,data['U_REF']if ref else ug,ur,ua,up)
        except ValueError as e:raise ValueError(code+' '+str(e))from e
        if ref:
            x=D(REFS[code[-1]][0]);r0=data['U_X']
            if lo>x+r0 or hi<x-r0:reasons.append(code+' 参考读数不相容')
            if max(abs(lo-x),abs(hi-x))+r0>D(str(LIMIT)):
                reasons.append(code+' 参考定位与误差不足以区分 ±2 mm')
        else:
            if code[-1]=='-':lo,hi,centre=-hi,-lo,-centre
            lo-=uc;hi+=uc
            meas[code]=(lo,hi,centre)
        probes[code]=dict(load_change_g=interval(delta),signed_mm=interval((lo,hi)),estimate_mm=round(float(centre),6))
    for axis in 'XY':
        a,b=[meas[axis+k]for k in '+-']
        lo=min(a[0],b[0]);hi=max(a[1],b[1])
        if max(a[0],b[0])>min(a[1],b[1]):reasons.append(axis+' 正反两次区间不相交')
        if max(abs(lo),abs(hi))>D(str(LIMIT)):reasons.append(axis+' 两次读数的合并范围超出 ±2 mm')
        axes[axis]=dict(mid_mm=round(float((a[2]+b[2])/2),6),range_mm=interval((lo,hi)))
    notes=list(dict.fromkeys(notes))
    return dict(status='hold'if reasons or notes else'within_screen',enable_motion=False,lot=data['LOT'],
        setup=k,tray=tray(k),stamp=stamp(),gross_g=float(gross),net_g=float(sum(loads)),
        mass_closure_g=round(float(massdelta),6),maximum_indication_g=float(peak),
        axes=axes,observations=probes,reasons=reasons,notes=notes,
        scope='单秤离线筛选。量程按含预载原始读数检查，正反合并取外包络。无高度重心、夹持或运动许可。')
def command(sub):
    p=sub.add_parser('weigh',help='单秤翻向称量桥，记录参考件和四个方向的三次原始读数')
    p.add_argument('setup',choices=NAMES)
    m=p.add_mutually_exclusive_group(required=True)
    m.add_argument('--design',action='store_true')
    m.add_argument('--blank',type=Path,metavar='CSV')
    m.add_argument('--batch',type=Path,metavar='CSV')
    p.add_argument('--save',type=Path,metavar='JSON',help='保存新的离线记录，不覆盖已有文件')
def run(a):
    if a.save and not a.batch:raise ValueError('--save 与 --batch 同用')
    if a.blank:
        blank(a.blank,a.setup)
        return dict(status='blank',setup=a.setup,path=str(a.blank),enable_motion=False)
    if a.batch:
        raw={}
        obj=calculate(a.setup,parse(a.batch,a.setup,raw))
        obj['raw']=raw
        if a.save:
            a.save.parent.mkdir(exist_ok=True,parents=True)
            with a.save.open('x',encoding='utf8',newline='\n')as f:f.write(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
        return obj
    return dict(status='design_only',enable_motion=False,setup=a.setup,seat=tray(a.setup),stamp=stamp(),
        span_mm=240,orientations=SENSE,tare_estimate_g=TARE[a.setup],references=REFS,
        model=json.loads((OUT/'Fit.json').read_bytes())['reactions'],
        note='单秤原始读数不可代入两秤 balance。量程按包含承片和整桥预载的最大示值核对。')
