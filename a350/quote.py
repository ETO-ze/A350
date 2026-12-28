"""Offline RFQ calculation. No supplier access, no orders and no motion.

RFQ.csv and a UTF-8 CSV exported from the quotation worksheet have the same
editable columns. Join on SKU and the generated configuration fingerprint,
never by row position, and recompute all amounts from the checked-in schedule.
"""
from collections import Counter
from decimal import Decimal as D,ROUND_CEILING,ROUND_HALF_UP
from pathlib import Path
import argparse,csv,hashlib,json,re,sys
from .spec import ROOT

BASE=ROOT/'procurement'
VARIANTS=('P11','P11-2','P11-3','P11-4','100g','200g','300g','B99-S2','B99-FIO','C6','KIT')
SAMPLES={'none':(0,0),'S2':(1,0),'FIO':(0,1),'both':(1,1)}
EXTRA=('加一块S2样板','加一块FIO样板')
FIELDS=('可用库存','处理','人民币单价','起订量','包装倍数','一次费','报价或库存凭据')
KEY=('SKU','用量版号','单位')
CHOICES=('待询价','报价','自备','随附')
def fingerprint(row):
    # Semantic revision of the line (not a supplier approval or a drawing checksum).
    text=json.dumps([str(i) for i in row],ensure_ascii=False,separators=(',',':'))
    return 'V'+hashlib.sha256(text.encode()).hexdigest()[:12].upper()
def money(x):
    return format(x.quantize(D('.01'),rounding=ROUND_HALF_UP),'f')
def num(x):
    return format(x.normalize(),'f')
def read(path):
    with Path(path).open(encoding='utf-8-sig',newline='')as f:
        try:return list(csv.reader(f,strict=True))
        except (UnicodeError,csv.Error)as e:raise ValueError('请提供 UTF-8 逗号分隔文件。')from e
def master(*,drive=False):
    folder=BASE/'Drive'if drive else BASE
    head,*lines=read(folder/'Variants.csv')
    if head!=['SKU','分类','条件','名称或规格','单位',*VARIANTS,*EXTRA]:
        raise ValueError('配置字段有误')
    info={}
    for line in lines:
        if len(line)!=len(head) or not line[0] or line[0]in info:raise ValueError('配置行缺列或料号重复')
        r=dict(zip(head,line))
        r['用量版号']=fingerprint(line)
        for field in (*VARIANTS,*EXTRA):
            r[field]=quantity(r[field],r['单位'])
        info[line[0]]=r
    return info
def price_file(path,items):
    rows=read(path)
    # Also accept the quotation sheet saved as UTF-8 CSV with its title rows.
    found=[i for i,r in enumerate(rows[:10])if all(x in r for x in (*KEY,*FIELDS))]
    if len(found)!=1:raise ValueError('请保留料号、用量版号、单位和七个报价列。')
    h=rows[found[0]]
    if any(h.count(k)!=1 for k in (*KEY,*FIELDS)):raise ValueError('报价列重名')
    info={}
    for line in rows[found[0]+1:]:
        if not any(v.strip()for v in line):continue
        if len(line)!=len(h):raise ValueError('请保留全部报价列。')
        r=dict(zip(h,map(str.strip,line)))
        k=r['SKU']
        if k not in items or k in info:raise ValueError('未知或重复料号 '+k)
        if any(r[col]!=items[k][col]for col in KEY):raise ValueError(k+' 用量版号或单位变更')
        info[k]=r
    missing=items.keys()-info.keys()
    if missing:raise ValueError('未传入整张报价表。缺少 '+', '.join(sorted(missing)[:4]))
    return info

def decimal(s,places):
    # Excel may group thousands when saving to CSV. Never accept malformed separators.
    if not re.fullmatch(r'(?:[0-9]{1,9}|[0-9]{1,3}(?:,[0-9]{3}){1,2})(?:\.[0-9]{1,'+str(places)+r'})?',s):
        raise ValueError('用量或金额格式有误，须为非负十进制数')
    return D(s.replace(',',''))
def quantity(s,unit):
    value=decimal(s,3)
    if unit!='m'and value!=int(value):raise ValueError('只有米数可用小数')
    return value
def line_cost(p,unit,need):
    stock,state,rate,minimum,pack,fee,proof=(p[k]for k in FIELDS)
    state=state or '待询价'
    if state not in CHOICES:raise ValueError('处理方式有误')
    if proof.startswith(('=','+','-','@'))or any(ord(ch)<32 for ch in proof):
        raise ValueError('凭据仅限单行文本，请用单号或名称开头')
    s=quantity(stock or '0',unit)
    net=max(need-s,D(0))
    if state=='待询价':
        if any((rate,minimum,pack,fee)):raise ValueError('已填金额或包装，请选择报价')
        return '待询价',s,net,None,None
    if not proof:raise ValueError('缺报价号、库存凭据或随附说明')
    if state in ('随附','自备'):
        if any((rate,minimum,pack,fee)):raise ValueError('自备或随附请清空单价、起订量、包装倍数、一次费')
        if state=='随附' and s:raise ValueError('随附请清空库存')
        if state=='自备'and net:raise ValueError('自备库存不足，部分备料请按差额报价')
        return state,s,net,D(0),D(0)
    if not rate or decimal(rate,4)<=0:raise ValueError('请填正单价，最多四位小数')
    if not net:raise ValueError('库存已覆盖需求，请选择自备')
    order=max(net,quantity(minimum or '0',unit))
    if pack:
        multiple=quantity(pack,unit)
        if multiple<=0:raise ValueError('包装倍数须大于零，散卖请留空')
        order=(order/multiple).to_integral_value(rounding=ROUND_CEILING)*multiple
    cost=order*decimal(rate,4)+decimal(fee or '0',2)
    return '已计价',s,net,order,D(money(cost))
def calculate(plan='KIT',cells=1,samples='none',prices=None,*,out=None,drive=False):
    if plan not in VARIANTS or samples not in SAMPLES:raise ValueError('未知配置或样板')
    if type(cells)!=int or not 1<=cells<=999:raise ValueError('台数须为 1 至 999 的整数')
    folder=BASE/'Drive'if drive else BASE
    data=master(drive=drive)
    terms=price_file(prices or folder/'RFQ.csv',data)
    counts=Counter()
    active=[];total=D(0);unpriced=[];issues=[]
    add=SAMPLES[samples]
    for k,r in data.items():
        need=(r[plan]+sum(r[f]*n for f,n in zip(EXTRA,add)))*cells
        if not need:continue
        p=terms[k]
        try:state,stock,net,order,cost=line_cost(p,r['单位'],need)
        except ValueError as e:
            issues.append(f'{k} {e}');continue
        counts[state]+=1
        if cost is None:unpriced.append(k)
        else:total+=cost
        active.append([k,r['用量版号'],r['分类'],r['名称或规格'],r['单位'],num(need),num(stock),num(net),
                       ''if order is None else num(order),state,''if cost is None else money(cost),r['条件']])
    if issues:raise ValueError(f'{len(issues)} 行输入有误\n'+'\n'.join(issues[:12]))
    if not active:raise ValueError('无有效用量')
    supplied=counts['自备']+counts['随附']
    report=dict(configuration=plan,workcells=cells,samples_per_cell=samples,part_lines=len(active),
                quoted=counts['已计价'],covered=supplied,on_hand=counts['自备'],included=counts['随附'],
                open_lines=len(unpriced),subtotal_CNY=money(total)if supplied+counts['已计价']else None,
                total_CNY=None if unpriced else money(total),
                status='incomplete'if unpriced else 'priced_only',
                limits='备料估价。报价覆盖不代表供应商技术认可、采购、制造放行或允许上电。')
    if drive:report['harness']='Drive'
    if out:
        folder=Path(out)
        folder.mkdir(parents=True,exist_ok=False)
        with (folder/'Materials.csv').open('x',encoding='utf-8-sig',newline='')as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('SKU 用量版号 分类 名称或规格 单位 本次备料 可用库存 库存后差额 采购量 计价情况 金额_元 条件'.split())
            w.writerows(active)
        (folder/'Summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    return report
def command(parent):
    p=parent.add_parser('quote',help='整站用量、库存和询价汇总。默认无报价。')
    options(p)
def options(p):
    p.add_argument('plan',choices=VARIANTS)
    p.add_argument('--drive',action='store_true',help='使用六轴分接清单及其配套报价表。省略时仍按 Q1-C。')
    p.add_argument('--samples',choices=tuple(SAMPLES),default='none',help='每台另备的搬运样板，均不含运行控制板。')
    p.add_argument('--cells',type=int,default=1)
    p.add_argument('--prices',type=Path,help='RFQ 副本或工作簿报价页导出的 UTF-8 CSV。')
    p.add_argument('--out',type=Path,help='新建目录。已有路径不覆盖。')
def run(a):
    return calculate(a.plan,a.cells,a.samples,a.prices,out=a.out,drive=getattr(a,'drive',False))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    options(p)
    try:print(json.dumps(run(p.parse_args()),indent=2,ensure_ascii=False))
    except (ValueError,KeyError,OSError)as e:p.error(str(e))
