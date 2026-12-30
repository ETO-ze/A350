"""Current 22 low paths, independent of the Y11 splice and of the moving P1."""
from __future__ import annotations
import csv,hashlib,math
from itertools import combinations
from .spec import ROOT

BASE=ROOT/'mechanical/Interface/Q26'
LAY=BASE/'Low/Layout'
CODE='Q26.1 / P0-L / K26-3'
YCODE='Q26.1 / Y11'
RECORDS=(LAY/'Radius.csv',LAY/'Planes.csv',LAY/'Marks.csv',BASE/'Low/Pairs.csv',
    BASE/'Low/Comb.csv',BASE/'Low/Runs.csv',BASE/'Low/Holes.csv',BASE/'Build/Budget.csv',
    BASE/'Build/Cut.csv',ROOT/'wiring/Taps/Y11/Entry.csv')


def require(test,why):
    if not test:raise ValueError('Q26 低位线束 '+why)


def tag(old,code):
    h=hashlib.sha256((code+old).encode())
    for p in RECORDS:
        h.update(p.relative_to(ROOT).as_posix().encode()+b'\0'+p.read_bytes().replace(b'\r\n',b'\n'))
    return h.hexdigest()


def read(p):
    with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f,strict=True))


def wire(key):
    return key+'-A'if key in ('C01','C02')else key


def low(physical):
    lines=read(LAY/'Radius.csv')
    by={r['line']:r for r in lines}
    want={wire(k)for k in physical}
    require(len(lines)==len(want)==22 and set(by)==want,'线名')
    pair_data=read(BASE/'Low/Pairs.csv')
    keys={frozenset(v)for v in combinations(physical,2)}
    for r in pair_data:
        k=frozenset((r['wire_a'],r['wire_b']))
        require(k in keys and 0<float(r['lower_mm'])<4,'重号或无效间距')
        keys.remove(k)
    require(not keys,'缺少线对')
    outlet={}
    with RECORDS[-1].open(encoding='utf-8-sig',newline='')as f:
        for old,new,kind,gap,*_ in list(csv.reader(f,strict=True))[1:]:
            if old=='C01-B'and not kind:
                require(new not in outlet and 0<float(gap)<=1,'Y11 的入口')
                outlet[new]=gap
    require(set(outlet)==set(physical)-{'C01','AX-01','AX-02'},'Y11 与 P1 接口')
    for k,d in physical.items():
        v=by[wire(k)]
        require(float(v['OD_limit_mm'])==d and 0<float(v['edge_mm'])<11.5 and
            0<float(v['assumed_static_mm'])<float(v['curve_mm'])<200,k)
    return by,pair_data,outlet


def form(nominal):
    return dict(bore_inscribed_min_mm=25. if nominal else None,
        axis_yz_error_max_mm=0. if nominal else None,
        end_x_error_max_mm=0. if nominal else None,
        bends={r['line']:dict(required_static_radius_mm=float(r['assumed_static_mm'])if nominal else None,
            radius_reduction_max_mm=0. if nominal else None)for r in read(LAY/'Radius.csv')})


def extra(config,nominal,number,add):
    want=form(False)
    require(type(config)is dict and config.keys()==want.keys(),'低位量测输入')
    bends=config['bends']
    require(type(bends)is dict and bends.keys()==want['bends'].keys(),'弯曲数据线名')
    cases=[]
    for r in read(LAY/'Radius.csv'):
        k=r['line'];v=bends[k]
        require(type(v)is dict and v.keys()==want['bends'][k].keys(),k)
        required=number(v['required_static_radius_mm'],k,True)
        loss=number(v['radius_reduction_max_mm'],k,not nominal)
        cases.append((float(r['curve_mm'])-required-loss-.00001,[k]))
    add('P0-static-radius',cases)
    through=number(config['bore_inscribed_min_mm'],'最小内接直径',True)
    e=number(config['axis_yz_error_max_mm'],'槽和束心基准偏差',not nominal)
    dx=number(config['end_x_error_max_mm'],'槽端轴向误差',not nominal)
    # Reference balls of radius 11.5 at the issued stations contain all
    # conductors incl. cover, conditional on a positive P0-wall result.
    # Only centers within this X expansion can touch either bore edge.
    def z(u):
        u=min(1.,max(0.,u))
        return 37.5*u**3*(10-15*u+6*u**2)
    over=max(z((-312.-(-309.-dx-11.5))/100.),z(((-279.+dx+11.5)-(-251.))/89.))
    add('P0-LM-bore',[(through/2.-11.5-e-over-.00001,['Q26L','Q26M'])])


def remaining():
    groups={k:[]for k in ('48-1','C01-A','C01-B','C01-S1')}
    raw={r['下料号']:float(r['每根或每对毛坯_mm'])for r in read(BASE/'Build/Cut.csv')
         if r['下料号']in groups}
    for r in read(BASE/'Build/Budget.csv'):
        k=r['备料键']
        if k not in groups:continue
        n=float(r['Q26毛坯_mm']);g=float(r['余量_mm'])
        require(n==raw[k]and abs(n-float(r['Q26总需含预留_mm'])-g)<.000005,k+' 下料')
        groups[k].append(g)
    require(all(len(v)==2 for v in groups.values()),'Y11 预留条数')
    return {k:min(v)for k,v in groups.items()}
