"""Offline Drive harness scale check, no connection to the motion controller."""
from pathlib import Path
from decimal import Decimal as D,ROUND_FLOOR,ROUND_CEILING
import csv,hashlib,re
from . import spec as s

DRESS=s.ROOT/'assembly'/'Drive'
FOLDER=DRESS/'Loads'
AXES=tuple('J'+str(i)for i in range(1,7))
PATHS=('T1','T2','pair','corrected','studio','R350')
HEAD=['编号','记录项','单位','设计参照','样长_mm','长度误差上界_mm','称重_g或文本','质量误差上界_g','说明']
def rows(file):
    try:
        with Path(file).open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f,strict=True))
    except csv.Error as e:raise ValueError('无法读取 CSV 表格')from e
def stamp():
    h=hashlib.sha256(b'A350-Dress-1')
    for name in ('Batches.csv','Responses.csv','Torque.csv','../Moving.csv'):
        h.update((FOLDER/name).read_bytes().replace(b'\r\n',b'\n'))
    return h.hexdigest()[:20]
def batches():
    r=rows(FOLDER/'Batches.csv')[1:]
    if len(r)!=24 or len({v[0]for v in r})!=24:raise ValueError('称量方案不完整')
    result={k:(label,unit,D(rate),D(mass))for k,label,unit,rate,mass in r}
    if sum(v[3]for v in result.values())!=D('636.5851'):raise ValueError('称量版本不一致')
    return result
def form():
    base=[['LOT','批次与日期','文本','Drive-'+stamp()],['CAL','量具编号和校准记录','文本','']]
    base.extend([k,v,u,str(r)]for k,(v,u,r,_)in batches().items())
    return [HEAD,*[x+['']*5 for x in base]]
def blank(path):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('x',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows(form())
def number(v,where):
    # Reject formulae, infinities, scientific notation and ambiguous
    # separators copied from locale-specific worksheets.
    if not re.fullmatch(r'[0-9]{1,8}(?:\.[0-9]{1,10})?',v.strip()):
        raise ValueError(where+' 应填十进制正数')
    x=D(v.strip())
    if x<=0:raise ValueError(where+' 应填正数，误差含分辨率')
    return x
def parse(path):
    if Path(path).stat().st_size>160000:raise ValueError('称量表超过合理大小')
    r=rows(path);base=form()
    if len(r)!=len(base)or r[0]!=HEAD:raise ValueError('请重新导出完整称量表')
    out={}
    for row,ref in zip(r[1:],base[1:],strict=True):
        k,v,u,a=ref[:4]
        if len(row)!=len(HEAD)or row[:4]!=ref[:4]:raise ValueError(k+' 固定列、顺序或版本不符')
        length,dl,m,dm,_=row[4:]
        if u=='文本':
            if length or dl or dm or not m.strip()or m.lstrip()[0]in '=+-@'or len(m)>200:raise ValueError(k+' 需要批次或量具文本')
            out[k]=m.strip()
            continue
        val=number(m,k+' 称重');tol=number(dm,k+' 质量误差')
        if val<=tol:raise ValueError(k+' 扣除误差后质量须为正')
        lo,hi=val-tol,val+tol
        if u=='g/m':
            x=number(length,k+' 样长');y=number(dl,k+' 长度误差')
            if x<=y:raise ValueError(k+' 扣除误差后样长须为正')
            lo,hi=lo*1000/(x+y),hi*1000/(x-y)
        elif length or dl:raise ValueError(k+' 按件称重，长度两栏应为空')
        out[k]=(lo,hi)
    return out
def responses():
    data=rows(FOLDER/'Responses.csv')
    if data[0]!=['path','id',*AXES]:raise ValueError('响应系数坐标错误')
    result={p:{}for p in PATHS}
    for p,k,*v in data[1:]:
        if p not in result or k in result[p]or len(v)!=6:raise ValueError('响应系数重复或缺失')
        a=list(map(D,v))
        if not all(x.is_finite()and x>=0 for x in a):raise ValueError('响应系数无效')
        result[p][k]=a
    keys=batches().keys()
    if any(d.keys()!=keys for d in result.values()):raise ValueError('响应列不全')
    return result
def extent(x,up=True):
    return float(x.quantize(D('.000001'),rounding=ROUND_CEILING if up else ROUND_FLOOR))
def band(records):
    lo=hi=D(0);factors={};dev={}
    for k,(_,unit,rate,mass)in batches().items():
        l,h=(rate,rate)if records is None else records[k]
        l=l/rate;h=h/rate
        lo+=l*mass;hi+=h*mass
        factors[k]=max(abs(1-l),abs(h-1))
        dev[k]=max(abs(1-l),abs(h-1))*mass
    extra={p:[sum(factors[k]*v[i]for k,v in a.items())for i in range(6)]
           for p,a in responses().items()}
    return lo,hi,extra,dev
def screen(records=None,fixture=None):
    lo,hi,extra,dev=band(records)
    data=rows(FOLDER/'Torque.csv')
    limits={};count=0;seen=set()
    for raw in data[1:]:
        if len(raw)!=len(data[0]):raise ValueError('扭矩表无效')
        r=dict(zip(data[0],raw))
        if r['model']!='Drive':continue
        p=r['path'];f=r['rig'];a=r['axis'];i=AXES.index(a)
        key=(p,f,r['setup'],a)
        if key in seen or D(r['ref_Nm'])!=D(str(s.REFERENCE_NM[i])):raise ValueError('工况或选型版本错误')
        seen.add(key)
        if fixture and f!=fixture and not (fixture=='C6'and f=='C6-offset'):continue
        count+=1
        region='stress'if f=='C6-offset'else'R350'if p=='R350'else'workcell'
        nominal=D(r['peak_Nm'])
        top=nominal+extra[p][i]+D('0.0000001')
        scaled=top*D('1.4')
        ratio=scaled/D(r['ref_Nm'])
        if region not in limits or limits[region][0]<ratio:
            limits[region]=(ratio,dict(path=p,fixture=f,setup=r['setup'],axis=a,
                model_Nm=float(nominal),max_change_Nm=extent(extra[p][i]),upper_Nm=extent(top),
                upper_x1_4_Nm=extent(scaled),reference_Nm=float(r['ref_Nm']),
                min_reference_gap_Nm=extent(D(r['ref_Nm'])-scaled,False)))
    if len(seen)!=606 or count==0 or count%6:raise ValueError('工况表缺行')
    reasons=[]
    if hi>D(690):reasons.append('随动质量上界超出原 690 g 预算')
    for k,(ratio,_)in limits.items():
        if ratio>=1:reasons.append(k+' 不能排除乘 1.4 后超出选型参考')
    return dict(status='design_only'if records is None else'hold'if reasons else'within_model',
        motion=False,order=False,lot=None if records is None else records['LOT'],stamp=stamp(),
        fixture=fixture or'all',cases=count//6,mass_g=[extent(lo,False),extent(hi)],
        remaining_g=extent(D(690)-hi,False),reasons=reasons,
        top_changes_g={k:extent(dev[k])for k in sorted(dev,key=dev.get,reverse=True)[:5]if dev[k]},
        highest_fraction={k:v for k,(_,v)in limits.items()},
        note='逐批只改质量比例，按每条路径各批的最大响应叠加上界。未知分布、尺寸变化、附加件或牵引力须另算。无动作许可。')
def command(sub):
    p=sub.add_parser('fit-mass',help='Drive 线材与随动小件称量，离线复核力矩变化上界')
    m=p.add_mutually_exclusive_group(required=True)
    m.add_argument('--design',action='store_true')
    m.add_argument('--batch',type=Path,metavar='CSV',help='已填写的称量表')
    m.add_argument('--blank',type=Path,metavar='CSV',help='新建一份空表，不覆盖已有文件')
    p.add_argument('--fixture',choices=('P1','B99','C6','T2'),help='筛选装载组，C6 另列偏载算例')
def run(a):
    if a.blank:
        if a.fixture:raise ValueError('空表包含整臂 24 组，请省略 --fixture')
        blank(a.blank)
        return dict(status='blank',path=str(a.blank),batches=24)
    return screen(parse(a.batch)if a.batch else None,a.fixture)
