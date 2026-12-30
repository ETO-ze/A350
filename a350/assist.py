"""A350 S48. Offline document lookup and incoming force-envelope screening.

Python standard library only. No communication, motion or file writes.
The envelope is a procurement target. An in-range record is not a release.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
HOME=HERE if (HERE/'mechanical').is_dir()else HERE.parent
D=HOME/'mechanical/Assist'
SCOPE='仅离线选型。未授权装机、通电、加压或带动关节。实物须独立承托和防坠。'
HASHES={'BOM.csv': 'a68b2a25a261311f58829a8acfe322117b99422d6693fee8152680b1be7df01e',
        'Drill.csv': '7aa81660e7fd5ed51343de945b397e83f700a87d66193df29fe348d15b66963c',
        'Work.csv': '415dbced251d102fdf56292a9ef8fd8bdc4795a3ebcd39f0db67432a495014d5',
        'Torque.csv': 'b54bac08142bd231a8d3e34d45262ad6a556d5ef1f1cf55cd1300d097e317edb',
        'Buckets.csv': '185aaa1eb9873ab223fd15b474992b858fa16accec3f22c0af56b08936a5d174',
        'Input/CurveExample.json': 'b000a860e2619fa21e78f4d70871d4fe92b381c54fcabb5eeaadfce80f1b8c52',
        'Input/FixtureExample.json': '06b70e36466967b042ab3a8e126eaac31c23f2a26de3ce096a05a950855fc243'}
PATHS=('T1','T2','pair','corrected','studio','R350')
TYPE='S48-1'
MODEL='GS-12-50 / C3.5 / C3.5'
KEYS=('format','record','model','serial','reference','free_mm','stroke_mm','length_error_mm',
      'F1_N','F1_error_N','low_C','high_C','speed_mm_s','force_error_N','intervals')
COLS=('from_mm','to_mm','min_N','max_N')
GATE='S48-fixture-1'
VER=('format','record','id','reference','serial','low_deg','high_deg','angle_error_deg',
     'upper_offset_mm','lower_offset_mm','offset_error_mm','upper_flex_mm','lower_flex_mm',
     'end_tilt_deg','tilt_error_deg',
     'service_deg','service_error_deg','free_mm','free_error_mm')


def archive(k):
    raw=(D/k).read_bytes()
    if k not in HASHES or hashlib.sha256(raw).hexdigest()!=HASHES[k]:
        raise ValueError('设计表版本不一致 '+k)
    return raw


def table(k):
    with io.StringIO(archive(k+'.csv').decode('utf-8-sig'),newline='')as fp:
        return list(csv.DictReader(fp,strict=True))


def unique(pairs):
    ans={}
    for k,v in pairs:
        if k in ans:raise ValueError('字段重复 '+k)
        ans[k]=v
    return ans


def invalid(s):
    raise ValueError('需要有限数值 '+s)


def obj(raw):
    if len(raw)>96000:raise ValueError('记录超过 96 kB')
    return json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique,parse_constant=invalid)


def exact(o,keys):
    if not isinstance(o,dict) or set(o)!=set(keys):
        raise ValueError('字段需与空表完全一致')


def ident(v,k):
    if not isinstance(v,str) or not 1<=len(v)<=160 or v.strip()!=v or not v.isprintable():
        raise ValueError('填写完整可见的 '+k)


def val(x,k,zero=True):
    if type(x)not in (float,int) or abs(x)>1.e6 or not math.isfinite(x):
        raise ValueError(k+' 要求有限数字')
    if not zero and x<=0.:raise ValueError(k+' 必须为正数')
    return float(x)


def title(data,key):
    fixture=key==GATE
    exact(data,VER if fixture else KEYS)
    if data['format']!=key or data['record']not in ('example','supplier' if not fixture else 'measurement'):
        raise ValueError('记录类型或版本不符')
    ident(data['reference'],'reference')
    ident(data['id'if fixture else 'serial'],'id'if fixture else 'serial')
    if fixture:ident(data['serial'],'serial')
    if not fixture and data['model']!=MODEL:raise ValueError('零件或端头不匹配')
    if data['record']!='example':
        fields=(data['reference'],data['id' if fixture else 'serial'],data['serial'])
        if any(s.casefold().startswith(('demo','example','样例','示例'))for s in fields):
            raise ValueError('样例标识不能用在实测记录')


def nominal(angle):
    t=math.radians(angle)
    gap=math.hypot(109.*math.cos(t)-41.,109.*math.sin(t)+48.)
    return gap,109.*(48.*math.cos(t)+41.*math.sin(t))/gap


def at(length):
    r=math.hypot(41.,48.)
    h=(length**2-r**2-109.**2)/(218.*r)
    if not -1<=h<=1:return None
    return math.degrees(math.asin(h)+math.atan2(41.,48.))


def pretty(x):return round(x,5)if x is not None else None


def roof(d):
    # Sorted target, F1=80..90. Include a 5 N unmodelled term, and allow
    # up to 25 N retraction drag. Both endpoints decrease with length.
    return (80.*.966*(1.+.20*(165.5-d)/50.5)-5.,
            90.*1.051*(1.+.35*(170.5-d)/49.5)+30.)


def reading(data,kind,issues,**computed):
    return dict(status='outside'if issues else 'within_model',
        kind=kind,record=data['record'],example=data['record']=='example',
        reference=data['reference'],issues=issues,**computed,release=False,scope=SCOPE)


def fixture(data):
    title(data,GATE)
    for k in VER[5:]:
        v=val(data[k],k,k.endswith('_deg')or k.endswith('_offset_mm'))
        if v<0. or ('error'in k and v<=0.):raise ValueError(k+' 取值无效')
    faults=[]
    err=data['angle_error_deg']
    lo=data['low_deg']-err
    hi=data['high_deg']+err
    if not(0.<lo<hi<125.):raise ValueError('限位角范围错误')
    if lo<39. or lo+2.*err>40.:faults.append('低限位含误差应在 39.0 至 40.0°')
    if hi>91. or hi-2.*err<90.:faults.append('高限位含误差应在 90.0 至 91.0°')
    # A cold unpowered measurement does not include compliance. Reserve
    # the independently supplied in-service bound including the plate,
    # lug, stud, joint slip and other deflections before using the budget.
    cu=data['upper_offset_mm']+data['offset_error_mm']
    cv=data['lower_offset_mm']+data['offset_error_mm']
    su,sv=data['upper_flex_mm'],data['lower_flex_mm']
    if su<.040 or sv<.060:faults.append('变形预留低于本版支座计算取整值，上座 0.040、下座 0.060 mm')
    du,dv=cu+su,cv+sv
    if du>.1500000001 or dv>.1500000001:faults.append('单端球心三维偏差含误差超过 0.15 mm')
    if data['end_tilt_deg']+data['tilt_error_deg']>3.:faults.append('端头偏转超过首件目标 3°')
    free=data['free_mm']
    eps=data['free_error_mm']
    if free-eps<165.5 or free+eps>170.5:faults.append('自由球心距超出配选范围')
    c=nominal(lo)[0]-du-dv-(170.5-49.5)
    e=165.5-nominal(hi)[0]-du-dv
    if c<3.:faults.append('压缩侧余量小于 3 mm')
    if e<2.4:faults.append('伸出侧余量小于 2.4 mm')
    test=data['service_deg']
    tol=data['service_error_deg']
    if not 96.<=test-tol<=test+tol<=116.5:faults.append('空架定位角超出拟验范围')
    a=nominal(test-tol)[0]-cu-cv
    b=nominal(test+tol)[0]+cu+cv
    if free+eps<a or free-eps>b:faults.append('空架球心距与自由长度区间不相交')
    if free+eps+cu+cv>109.+math.hypot(41.,48.):faults.append('自由长度超过机构可达范围')
    return reading(data,'fixture',faults,id=data['id'],serial=data['serial'],compression_margin_mm=pretty(c),
             extension_margin_mm=pretty(e),service_reference_deg=pretty(at(free)),
             upper_budget_mm=pretty(du),lower_budget_mm=pretty(dv),
             detail='装拆角仅用于无弹簧空架测量的几何对照，严禁作为伺服目标或据此带预压装拆。')


def envelope(data):
    title(data,TYPE)
    for k in KEYS[5:-1]:val(data[k],k,k.endswith('_C'))
    issues=[]
    L,S,dL=data['free_mm'],data['stroke_mm'],data['length_error_mm']
    f,df=data['F1_N'],data['F1_error_N']
    uncertainty=data['force_error_N']
    if L-dL<165.5 or L+dL>170.5:issues.append('两端自由球心距含误差超 165.5 至 170.5 mm')
    if S-dL<49.5 or S+dL>50.5:issues.append('行程含误差超 49.5 至 50.5 mm')
    if S>=L:raise ValueError('行程必须小于自由球心距')
    if f-df<80. or f+df>90.:issues.append('20 °C 的 F1 含误差超 80 至 90 N')
    if data['low_C']>10. or data['high_C']<35.:
        issues.append('供方包络未覆盖 10 至 35 °C')
    if data['speed_mm_s']<16.:issues.append('供方包络未覆盖双向 0 至 16 mm/s 及停留')
    curves=data['intervals']
    if type(curves)is not list or not 1<=len(curves)<=256:raise ValueError('需要 1 至 256 段连续包络')
    bounds=[]
    for j,row in enumerate(curves,1):
        exact(row,COLS)
        a,b,p,q=(val(row[k],k,False)for k in COLS)
        if not a<b or q<p or p<=uncertainty:raise ValueError('第 %d 段区间、力值或误差无效'%j)
        if bounds and a!=bounds[-1][1]:raise ValueError('第 %d 段有缺口、重复或逆序'%j)
        if a-dL<L-S+2*dL or b+dL>L-dL:issues.append('第 %d 段超出记录行程'%j)
        p-=uncertainty
        q+=uncertainty
        if p<roof(a-dL)[0]or q>roof(b+dL)[1]:issues.append('第 %d 段的双向力界超出筛选范围'%j)
        bounds.append((a,b,p,q))
    # No extrapolation. A supplier interval is an inclusive bound across
    # forces, directions, temperature, speed and dwell, not a test point.
    lo=nominal(39.)[0]-.30
    hi=nominal(91.)[0]+.30
    if bounds[0][0]+dL>lo or bounds[-1][1]-dL<hi:
        issues.append('区间未覆盖两挡之间的整个长度范围')
        return reading(data,'curve',issues,serial=data['serial'],minimum_Nm=None,peak_Nm=None)
    low=1.e9
    high=-1.e9
    counts=0
    for item in table('Buckets'):
        a=float(item['min_mm'])-.300001
        b=float(item['max_mm'])+.300001
        involved=[(p,q)for x,y,p,q in bounds if x-dL<=b and y+dL>=a]
        if not involved:raise ValueError('工况缺数据')
        c=float(item['low_Nm'])-1.e-6-max(x[1]for x in involved)*(float(item['max_arm_mm'])+.450001)*.001
        e=float(item['high_Nm'])+1.e-6-min(x[0]for x in involved)*(float(item['min_arm_mm'])-.450001)*.001
        if c<low:low,s0=c,item['path']
        if e>high:high,s1=e,item['path']
        counts+=int(item['samples'])
    if low<.50:issues.append('六组工况剩余正向力矩下界低于筛选目标 0.50 N·m')
    if high>9.:issues.append('六组工况力矩上界超过筛选目标 9.00 N·m')
    return reading(data,'curve',issues,serial=data['serial'],buckets_samples=counts,
            minimum_Nm=pretty(low),minimum_path=s0,peak_Nm=pretty(high),peak_path=s1,
            scaled_peak_Nm=pretty(1.4*max(abs(low),abs(high))),
            detail='按路径分箱取极端值，供方需确认每个整段，非单点插值。不含掉压、卡死、冲击和实物热性能。')


def query(path,setup):
    target=setup or ('sheet'if path=='T2'else '6xP14')
    options=[x for x in table('Torque')if x['path']==path]
    v=next((x for x in options if x['setup']==target),None)
    if not v:raise ValueError('此工况可用的 setup 为 '+' / '.join(x['setup']for x in options))
    record={k:float(v[k])if v[k]else None for k in ('net_g','orig_Nm','no_gas_Nm','peak_Nm','weak_max_Nm',
          'strong_min_Nm','slow_weak_Nm','unselected_min_Nm','peak_t_s','peak_q_deg','peak_rpm')}
    work=next(z for z in table('Work')if z['path']==path)
    return dict(status='estimate',path=path,rig=v['rig'],setup=target,**record,
        reduction_pct=pretty((1-record['peak_Nm']/record['orig_Nm'])*100.),
        min_deg=float(work['min_deg']),max_deg=float(work['max_deg']),
        stroke_total_mm=float(work['travel_mm']),release=False,scope=SCOPE)


def part(code):
    bill=table('BOM')
    k=code.upper()
    v=next((x for x in bill if x['code'].upper()==k),None)
    if not v:raise ValueError('可查件号 '+' / '.join(x['code']for x in bill))
    holes=[x for x in table('Drill')if x['part']==v['code']]
    return dict(status='part',part=v,bores=holes,release=False,scope=SCOPE)


def matched(g,j):
    a,b=envelope(g),fixture(j)
    errors=[f'推力曲线 · {v}'for v in a['issues']]+[f'空架 · {v}'for v in b['issues']]
    if a['serial']!=b['serial']:errors.append('力表与空架单使用了不同的总成序列号')
    if a['example']!=b['example']:errors.append('样例不可与来料记录配套')
    if abs(g['free_mm']-j['free_mm'])>g['length_error_mm']+j['free_error_mm']+1.e-10:
        errors.append('两次自由球心距计量结果不相容')
    return reading(g,'set',errors,serial=a['serial'],id=b['id'],curve=a,fixture=b)


def command(parent):
    p=parent.add_parser('assist',allow_abbrev=False,help='S48 助力选件 · 工况、图号、来料曲线和限位检查（离线）')
    p.add_argument('--path',choices=PATHS,help='查询 J2 力矩，默认 R350')
    p.add_argument('--setup',help='工装组合，默认 6xP14，T2 默认 sheet')
    p.add_argument('--part',help='备件或图号，如 S48-L、A11B')
    p.add_argument('--example',action='store_true',help='联查两份合成样例')
    p.add_argument('--curve',type=Path,help='供应商保证的整段推力范围 JSON')
    p.add_argument('--fixture',type=Path,help='空架几何记录 JSON。可与 --curve 一起核对')
    p.add_argument('--json',action='store_true',help='输出 JSON，始终 release=false')
    return p


def loadfile(path):
    if not path.is_file():raise ValueError('找不到记录文件 '+str(path))
    with path.open('rb')as fp:return obj(fp.read(96001))


def choose(a):
    if sum((a.part is not None,a.path is not None or a.setup is not None,a.example,
            a.curve is not None or a.fixture is not None))>1:
        raise ValueError('请分开使用工况查询、零件查询、样例和来料核对')
    if a.part is not None:return part(a.part)
    if a.example:return matched(obj(archive('Input/CurveExample.json')),obj(archive('Input/FixtureExample.json')))
    if a.curve and a.fixture:return matched(loadfile(a.curve),loadfile(a.fixture))
    if a.curve:return envelope(loadfile(a.curve))
    if a.fixture:return fixture(loadfile(a.fixture))
    if a.setup=='':raise ValueError('工装代号为空')
    return query(a.path or 'R350',a.setup)


def describe(r):
    status=r['status']
    if status=='estimate':
        print(f"{r['path']}  /  {r['rig']}  /  {r['setup']}   净载 {r['net_g']} g")
        print(f"J2 峰值   原 {r['orig_Nm']:.3f}    助力 {r['peak_Nm']:.3f}    降幅 {r['reduction_pct']:.1f}%")
        print(f"筛选包络   {r['strong_min_Nm']:.3f} 至 {r['weak_max_Nm']:.3f} N·m    失去助力 {r['no_gas_Nm']:.3f} N·m")
        print(f"未筛选的最低值 {r['unselected_min_Nm']:.3f} N·m。行程累计 {r['stroke_total_mm']:.2f} mm")
        print(f"路径角度 {r['min_deg']:.3f} 至 {r['max_deg']:.3f}°。这些是模型估计。")
    elif status=='part':
        b=r['part']
        print(f"{b['code']}   {b['name']}   {b['process']} × {b['order_qty']}   {b['material']}")
        print(b['note'])
        for h in r['bores']:
            print(f"  {h['index']:>2}  {h['face']:2}   U {h['u_mm']:>8}   V {h['v_mm']:>8}   N {h['n_mm']:>7}   {h['feature']}  深 {h['depth_mm']}  {h['detail']}")
    else:
        print(('合成样例  /  ' if r['example'] else '待复核的记录  /  ')+r['serial']+'   '+
              ('超出计算边界'if r['issues']else '落在模型筛选范围内'))
        for m in ([r['curve'],r['fixture']]if r['kind']=='set'else [r]):
            if m['kind']=='curve' and m['peak_Nm']is not None:
                print(f"  J2 分箱保守区间 {m['minimum_Nm']:.3f} 至 {m['peak_Nm']:.3f} N·m，累计 {m['buckets_samples']} 个样点")
            if m['kind']=='fixture':
                print(f"  空架 {m['id']}    压缩端余量 {m['compression_margin_mm']} mm    伸出端余量 {m['extension_margin_mm']} mm")
            print('  '+m.get('detail','缺少可计算的完整区间。'))
        for item in r['issues']:print('  × '+item)
    print(SCOPE)


def execute(a):
    try:r=choose(a)
    except (OSError,ValueError,KeyError,UnicodeError,RecursionError,csv.Error)as exc:
        if a.json:print(json.dumps(dict(status='invalid',error=str(exc),release=False,scope=SCOPE),ensure_ascii=False))
        else:print('S48 输入错误  '+str(exc),file=sys.stderr)
        return 2
    if a.json:print(json.dumps(r,ensure_ascii=False,allow_nan=False,indent=2))
    else:describe(r)
    return 3 if r['status']=='outside'else 0


if __name__=='__main__':
    cli=argparse.ArgumentParser(description='A350 S48 离线核对')
    command(cli.add_subparsers(dest='action',required=True))
    sys.exit(execute(cli.parse_args(['assist',*sys.argv[1:]])))
