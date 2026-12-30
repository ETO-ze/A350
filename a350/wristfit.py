"""Cold geometry screening of a measured prototype harness, never a machine permit.

Use upper ODs and absolute bounds. The tabulated centre distances are retained.
Diametral errors contribute half their value, independent placement errors add.
"""
from pathlib import Path
import itertools,math,hashlib,json
from . import fan,fancheck,trunk as spans,pzero26

FILES=('Sections','FanControl','FanGap','FanShape','FanJig','Reclock','Ring',
       'K26Marks','K26Gaps','K26Join','SpanPairs','SpanDesk','CombCheck','CombPairs','SpanAxes',
       'P0','Comb','SpanMin','Envelope')
D=fan.D
VERSION='Q1-C / K26-3'
TRUNK='Q1-C / P0-K26-1'
def check(ok,msg):
    if not ok:raise ValueError('K26 线束数据不符 '+msg)
def tag():
    # Bind the blank form to this particular revision of the drawings.
    h=hashlib.sha256()
    for name in FILES:
        h.update(name.encode()+b'\0'+(D/(name+'.csv')).read_text(encoding='utf-8-sig').encode())
    return h.hexdigest()
def groups():
    d={t:{} for t in ('P3x','P4','P5','P6')}
    for name,k,u,v,diam,*_ in fan.table('Sections'):
        if name in d:
            check(k not in d[name],k)
            x,y,r=map(float,(u,v,diam))
            check(all(map(math.isfinite,(x,y,r)))and r>0.,k)
            d[name][k]=(x,y,r)
    check([len(v)for v in d.values()]==[13,8,8,8],'截面行数')
    check(d['P4']==d['P5'] and d['P6'].keys()==d['P4'].keys(),'线序')
    incoming={k:w[2]for k,w in d['P3x'].items()}
    for k,c in fan.fixed().items():
        check(k.startswith('QSL') or d['P6'][k][2]==incoming[k]==2*c.radius,k)
        incoming[k]=2*c.radius
    check(len(incoming)==15,'来料数')
    return d,incoming
def form(nominal=False,*,trunk=False,q26=False):
    trunk=trunk or q26
    _,ods=groups()
    if trunk:ods=spans.physical(ods)
    return dict(version=pzero26.CODE if q26 else TRUNK if trunk else VERSION,
        drawing_id=pzero26.tag(tag(),pzero26.CODE)if q26 else tag(),
        **({'low':pzero26.form(nominal)}if q26 else {}),job='DESIGN' if nominal else '',
        radial_cover_max_mm=0. if nominal else None,
        **({'stationary_cover_max_mm':0. if nominal else None}if trunk else {}),
        items={k:dict(od_max_reading_mm=v if nominal else None,od_uncertainty_mm=0. if nominal else None,
           centre_error_mm=0. if nominal else None) for k,v in ods.items()})
def load(path):
    def unique(pairs):
        v=dict(pairs)
        check(len(v)==len(pairs),'重复键')
        return v
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),object_pairs_hook=unique)
def number(a,reason,positive=False):
    check(type(a)in (int,float)and 0.<=a<=100. and math.isfinite(a) and (not positive or a>0.),reason)
    return float(a)
def screen(data=None,*,trunk=False,q26=False):
    trunk=trunk or q26
    nominal=data is None
    template=form(nominal,trunk=trunk,q26=q26)
    if nominal:data=template
    check(type(data)is dict and data.keys()==template.keys(),'表头')
    check(data['version']==template['version'] and data['drawing_id']==template['drawing_id'],'请取同一版本的空表')
    job=data['job']
    check(type(job)is str and 0<len(job.strip())<=120 and (nominal or job.strip().upper()!='DESIGN'),'样件号')
    check(type(data['items'])is dict and data['items'].keys()==template['items'].keys(),'应有 27 路'if trunk else'应有 15 路')
    cover=number(data['radial_cover_max_mm'],'外包层')
    base=number(data['stationary_cover_max_mm'],'穿台包覆层')if trunk else None
    fancheck.validate()
    d,od=groups()
    nominal_od=spans.physical(od)if trunk else od
    excess={};issues=[]
    for k,rec in data['items'].items():
        check(type(rec)is dict and rec.keys()==template['items'][k].keys(),k)
        diameter=number(rec['od_max_reading_mm'],k,True)
        plus=number(rec['od_uncertainty_mm'],k,not nominal)
        dev=number(rec['centre_error_mm'],k,not nominal)
        if diameter+plus>nominal_od[k]+1.e-10:issues.append(k+' 含测量不确定度后的外径超出原曲线模型')
        # Include both possible eccentricity and ovality at worst OD, no cancellation.
        excess[k]=(diameter+plus-nominal_od[k])/2.+dev
    if trunk:excess['C02']=excess['C02-B']
    result={}
    def add(name,rows):
        gap,keys=min(rows)
        result[name]=dict(pair=keys,margin_mm=math.floor(gap*1.e6)/1.e6,counts=len(rows))
        if gap<=1.e-6:issues.append(name+' 无正余量 '+' / '.join(keys))
    for key,v in d.items():
        edge=[];pairs=[]
        for k,(x,y,a)in v.items():
            outer=9.6 if key=='P3x'else 8.4
            edge.append((outer-a/2.-math.hypot(x,y)-excess[k]-cover,[k]))
        for i,j in itertools.combinations(v,2):
            g=math.dist(v[i][:2],v[j][:2])-(od[i]+od[j])*.5
            pairs.append((g-excess[i]-excess[j],[i,j]))
        add(key+'-wall',edge);add(key+'-pair',pairs)
    # K26Join includes the same eight runs across the plane with their
    # immediate contiguous joint excluded. Debit 0.00001 for CSV rounding.
    for name,column in [('K26Gaps',4),('K26Join',2),('FanGap',2)]:
        table=fan.table(name)
        a=set(d['P6']);b=a|{'QSL7','QSL8'}
        ordered=name=='K26Join'
        want=set(itertools.product(a,b)) if ordered else {frozenset(t)for t in itertools.combinations(b if name=='FanGap'else a,2)}
        seen=set();cases=[]
        for r in table:
            i,j=r[:2];p=(i,j)if ordered else frozenset((i,j))
            check(p in want and p not in seen,name+' 线名')
            seen.add(p)
            v=float(r[column]);check(math.isfinite(v)and v>0.,name)
            cases.append((v-excess[i]-excess[j]-.00001,[i,j]))
        check(seen==want,name+' 行数')
        add(name,cases)
    spans.extend(excess,cover,base,add,q26=q26)
    if q26:pzero26.extra(data['low'],nominal,number,add)
    low=min(result,key=lambda x:result[x]['margin_mm'])
    return dict(version=template['version'],drawing_id=template['drawing_id'],job=job,
        status='hold'if issues else 'design_only'if nominal else 'geometry_only',
        line_count=len(nominal_od),limiting=low,minimum_mm=result[low]['margin_mm'],sections=result,issues=issues,
        scope=('Q26 低位 P0 从 X −424 起，含测径、固定弯道和 L/M 槽。Y11 接续另查 fit-tap --q26。'if q26 else '')+('P0 到 K26 和出夹段。CAN 分段分别输入。'if trunk else'P3x 至 K26 及出夹段。')+'P3x 的 C02 指 Y21 到 Y22 的 C02-B。只在原线序和原曲线成立时适用。护层计在束外，单线的附加层须计入实测外径。未覆盖实际弯曲寿命、压力、接头、外部障碍、运动载荷及安装误差来源，不能据此上电或放行。')
def command(commands):
    p=commands.add_parser('fit-loom',help='核对腕部 15 路或全主束 27 路尺寸和空间余量，离线')
    t=p.add_mutually_exclusive_group()
    t.add_argument('--trunk',action='store_true',help='旧 Q1-C 全主束 27 路')
    t.add_argument('--q26',action='store_true',help='当前 27 路，含 P0 低位穿槽、静弯与 Y11 入口')
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--design',action='store_true',help='只看名义几何，无测量输入')
    g.add_argument('--batch',type=Path,help='填写后的 Batch.json 或 TrunkBatch.json')
    g.add_argument('--blank',type=Path,help='另存空白样件表，拒绝覆盖已有文件')
