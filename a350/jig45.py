"""J45 dry assembly fit-up. No motion, device, network or write operations."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
HOME=HERE if (HERE/'assembly').is_dir()else HERE.parent
D=HOME/'assembly/Drive/Jig45'
HASH='df64631b4702791caa4929f67fff165a73fa75d535d42d5c7c9745e1469df0dd'
HEADER=['id','mode','ref_X','ref_Y','ref_Z','ref_gap','meas_X','meas_Y','meas_Z','meas_gap']
SCOPE='仅供空载检具复测。等效角差是偏差分析值，禁止下发关节或据此解除支承。'
LABELS=('N2','N3','N4','N5','N2-X')


def source():
    b=(D/'Survey.json').read_bytes()
    if hashlib.sha256(b).hexdigest()!=HASH:
        raise ValueError('Survey.json 版本不符')
    return json.loads(b)


def fields(p):
    p.add_argument('stand',nargs='?',help='N2、N3、N4 或 N5，可省略')
    g=p.add_mutually_exclusive_group()
    g.add_argument('--fit',type=Path,metavar='CSV',help='核对另存的 37 行完整实测记录')
    g.add_argument('--example',action='store_true',help='合成的复测反例，未使用任何实物记录')
    p.add_argument('--json',action='store_true')


def command(parent):
    fields(parent.add_parser('jig45',help='查断能试装架的柱脚定位和 37 点空载复测'))


def number(v,k):
    s=v.strip()
    if len(s)>25 or not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)',s):
        raise ValueError(k+' 应填写十进制毫米数')
    a=float(s)
    if not math.isfinite(a)or abs(a)>1500.:
        raise ValueError(k+' 超出本表量程，请核对单位')
    return a


def solve(A,b):
    # Partial pivoting. The model matrix is pinned to the as-exported revision.
    m=[list(row)+[y]for row,y in zip(A,b)]
    for i in range(5):
        j=max(range(i,5),key=lambda j:abs(m[j][i]))
        m[i],m[j]=m[j],m[i]
        r=m[i][i]
        if abs(r)<1e-8:
            raise ValueError('定位面方程不可解')
        m[i]=[x/r for x in m[i]]
        for k in range(5):
            if k!=i:
                m[k]=[x-m[k][i]*y for x,y in zip(m[k],m[i])]
    return [r[5]for r in m]


def lookup(index,code=None):
    code=code.upper().strip()if code else''
    deck=index['summary']
    if code and code not in deck:
        raise ValueError('输入 N2、N3、N4 或 N5')
    return dict(revision=index['revision'],status='lookup',scope=SCOPE,
                stands={k:v for k,v in deck.items()if not code or code==k},
                points=[v for v in index['rows']if not code or v['id'].startswith(code)],
                limits_mm=index['limits_mm'])


def sheet(index,raw):
    if len(raw)>64000:
        raise ValueError('记录太长，应使用 37 行空表')
    it=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    if next(it,None)!=HEADER:
        raise ValueError('表头或版本错误，须用随附的 Blank.csv')
    known={row['id']:row for row in index['rows']}
    values={}
    for row in it:
        if len(row)!=len(HEADER):
            raise ValueError(f'第 {it.line_num} 行列数错误')
        key,mode,*items=row
        if key not in known or key in values:
            raise ValueError('重复或未知的测点 '+key)
        ref=known[key]
        if ref['mode']!=mode:
            raise ValueError(key+' 测量方法错误')
        for i,x in enumerate(ref['ref']):
            if x is None:
                if items[i].strip():
                    raise ValueError(key+' 多余基准')
            elif abs(number(items[i],key)-x)>.000001:
                raise ValueError(key+' 标称值已变更')
        if mode=='GAP':
            if any(t.strip()for t in items[4:7]):
                raise ValueError(key+' 只填 meas_gap')
            v=number(items[7],key)
            if not 0<v<350.:
                raise ValueError(key+' 到边距离超出范围')
            values[key]=[v]
        else:
            if items[7].strip():
                raise ValueError(key+' 只填三个实测坐标')
            values[key]=[number(x,key)for x in items[4:7]]
    if values.keys()!=known.keys():
        raise ValueError('缺测 '+', '.join(sorted(known.keys()-values.keys())))
    return values


def example(index):
    out={}
    for row in index['rows']:
        k=row['id']
        out[k]=row['ref'][:3]if row['mode']=='XYZ'else[row['ref'][3]]
    out['N5.YL'][0]+=.19
    out['N5.C'][1]+=.19
    return out


def assess(index,values):
    errors=[]
    results={}
    readings={}
    def compare(label,val,limit):
        if abs(val)>limit+1e-7:
            errors.append(dict(point=label,delta=round(val,6),limit=limit))
    lim=index['limits_mm']
    for row in index['rows']:
        k=row['id']
        val=values[k]
        if row['mode']=='GAP':
            d=val[0]-row['ref'][3]
            compare(k,d,lim['gap'])
            results[k]=dict(gap_error_mm=round(d,6))
        else:
            e=[a-b for a,b in zip(val,row['ref'])]
            d=sum(x*y for x,y in zip(e,row['n']))
            t=math.sqrt(sum((x-d*y)**2 for x,y in zip(e,row['n'])))
            compare(k+'.n',d,lim['normal'])
            compare(k+'.uv',t,lim['tangent'])
            results[k]=dict(normal_mm=round(d,6),lateral_mm=round(t,6))
        readings[k]=d
    for k in LABELS[:-1]:
        compare(k+'.skew',readings[k+'.YR']-readings[k+'.YL'],lim['skew'])
    for k in LABELS:
        span=[readings[k+'.'+c]for c in 'CABDE']
        compare(k+'.range',max(span)-min(span),lim['range'])
    centres=[readings[k+'.C']for k in LABELS]
    # A misplaced probe or a gross error invalidates the first-order model.
    degrees=None
    if not errors:
        degrees=[round(math.degrees(v),6)for v in solve(index['matrix_mm_per_rad'],centres)]
        if max(abs(v)for v in degrees)>.3:
            errors.append(dict(point='J1-J5 equivalent',delta=max(map(abs,degrees)),limit=.3,unit='deg'))
    return dict(revision=index['revision'],status='remeasure' if errors else 'screened',scope=SCOPE,
                count=len(results),deviations=errors,centre_offsets_mm=[round(d,6)for d in centres],
                equivalent_deg=degrees,measurements=results)


def summary(item):
    if item['status']=='lookup':
        lines=['J45   |   W01E 台面坐标   |   mm']
        for key,v in item['stands'].items():
            lines.append(f"{key}  {v['after']} 后装  {v['part']}  {v['tip']}  L{v['length']:g}  "
                         f"柱心 ({v['x']:g}, {v['y']:g})  斜面中点 Y{v['rim_y']:g} / Z{v['z']:.3f}  "
                         f"柱脚量至 {v['edge_x']} 为 {v['gap_x']:g}，至 {v['edge_y']} 为 {v['gap_y']:g}")
        lines+=['量柱脚外侧，到临时安装板对应直边。不要量金色垫片。',SCOPE]
    else:
        lines=[('合成反例   |   ' if item.get('synthetic')else'')+
               ('需要复测' if item['deviations']else'未触发这一组复测阈值'),SCOPE]
        lines.append('N2 / N3 / N4 / N5 / N2-X 法向中心偏差 mm   '+'   '.join(f'{d:+.4f}' for d in item['centre_offsets_mm']))
        if item['equivalent_deg']:
            lines.append('J1 至 J5 的一阶等效偏差 °   '+'   '.join(f'{d:+.4f}'for d in item['equivalent_deg']))
        for r in item['deviations']:
            lines.append(f"{r['point']}   {r['delta']:+.4f}   限值 {r['limit']:g} "+r.get('unit','mm'))
    return '\n'.join(lines)


def execute(a):
    try:
        index=source()
        if a.stand and (a.fit or a.example):
            raise ValueError('复测按整套 37 点输入，不能指定单根立柱')
        if a.fit:
            with a.fit.open('rb')as f:
                raw=f.read(64001)
            item=assess(index,sheet(index,raw))
            item['measured_sha256']=hashlib.sha256(raw).hexdigest()
        elif a.example:
            item=assess(index,example(index))
            item['synthetic']=True
        else:
            item=lookup(index,a.stand)
        print(json.dumps(item,ensure_ascii=False,indent=2,allow_nan=False)if a.json else summary(item))
        return 3 if a.fit and item['status']=='remeasure'else 0
    except (OSError,ValueError,csv.Error,KeyError,ArithmeticError)as exc:
        print(json.dumps(dict(status='error',error=str(exc)),ensure_ascii=False)if a.json else 'J45 | '+str(exc),file=sys.stderr)
        return 2


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=SCOPE)
    fields(parser)
    sys.exit(execute(parser.parse_args()))
