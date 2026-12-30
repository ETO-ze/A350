"""Read, select and locally export a consistent C6/Q26 parts list."""
from decimal import Decimal as D
from pathlib import Path
from collections import Counter
import argparse,csv,hashlib,io,json,sys,zipfile

ROOT=Path(__file__).resolve().parent.parent
SRC=ROOT/'procurement/Q26'
MODES=('Drive','S48','托架','量具')


def count(x):
    if isinstance(x,bool)or not str(x).isascii()or not str(x).isdigit()or len(str(x))>3 or not 0<=int(x)<=100:
        raise argparse.ArgumentTypeError('请输入 0 至 100 的整数')
    return int(x)


def parse(sections):
    if len(sections)!=4:raise ValueError('选择项不完整')
    a,b,c,e=[count(i)for i in sections]
    if not a+b+c+e or a*b:raise ValueError('两款整机二选一，或仅选择工装。不能全为零。')
    return dict(zip(MODES,[a,b,c,e]))


def qty(row,sel):
    value=sum(D(str(row[k]))*n for k,n in sel.items())
    return int(value)if value==int(value)else float(value)


def db():
    meta=json.loads((SRC/'Selection.json').read_bytes())
    if meta['model']!='Q26.1':raise ValueError('选择表版次异常')
    tables={}
    for k,sig in meta['sources'].items():
        p=(ROOT/k).resolve()
        if not p.is_relative_to(ROOT.resolve())or p.suffix!='.csv' or p.stem in tables:
            raise ValueError('选择表路径异常')
        binary=p.read_bytes()
        if hashlib.sha256(binary).hexdigest()!=sig:raise ValueError('文件已变更，请分开保留实填表，复核版本 '+k)
        tables[p.stem]=list(csv.DictReader(io.StringIO(binary.decode('utf-8-sig'),newline='')))
    if set(tables)!=set('Allowance Variants Places Bags Delta Cut Stock Lines'.split()):raise ValueError('表不完整')
    return meta,tables


def choose(sel,source=None):
    meta,tables=source if source else db()
    materials=[]
    for r in tables['Variants']:
        n=qty(r,sel)
        if not n:continue
        materials.append({'SKU':r['SKU'],'类别':r['分类'],'物料':r['名称或规格'],'单位':r['单位'],'总需求':n,
                  '库存':'','采购或随件':'','人民币单价':'','起订':'','包装':'','凭据':'','条件':r['条件'],'说明':r['配套说明'],'来源':r['依据']})
    bags=[dict(袋号=r['袋号'],SKU=r['SKU'],合计=qty(r,sel),单套位置=r['位号'],单套配件=r['配件'],工序=r['项目'],说明=r['说明'],参照=r['参照'],领料='',复核='')
          for r in tables['Bags']if qty(r,sel)]
    keys={r['袋号']for r in bags}
    places=[r for r in tables['Places']if r['袋号']in keys]
    ids={r['SKU']:r['总需求']for r in materials}
    if len(ids)!=len(materials)or len(keys)!=len(bags):raise ValueError('采购号或袋号重复')
    totals=Counter()
    for r in bags:totals[r['SKU']]+=r['合计']
    if any(ids[k]!=n for k,n in totals.items()):raise ValueError('领料袋与总量不符')
    rows=[]
    for r in tables['Allowance']:
        num=qty(r,sel)
        if not num:continue
        v=[D(str(num))*D(str(r[k]))for k in ('较低费率','较高费率')]
        rows.append(dict(项目=r['预算项目'],基数=num,单位=r['基数单位'],低档元=v[0],高档元=v[1],依据=r['说明']))
    costs=[sum(r[k]for r in rows)for k in ('低档元','高档元')]
    for i,n in enumerate(costs):
        if n!=sum(D(str(meta['scenario'][k][i]))*v for k,v in sel.items()):raise ValueError('预算与基数不符')
    summary=dict(revision=meta['model'],selected=sel,sku=len(ids),bags=len(keys),fasteners=sum(totals.values()),
         low_cny=float(costs[0]),high_cny=float(costs[1]),basis=meta['basis'],order=False,motion=False)
    deliver={'Material.csv':materials,'Bags.csv':bags,'Places.csv':places,'Allowance.csv':rows}
    if sel['Drive']+sel['S48']:
        deliver.update({k+'-per-unit.csv':tables[k]for k in ('Cut','Lines','Stock')})
    return summary,deliver


def save(target,summary,deliver):
    dest=Path(target)
    if dest.suffix.lower()!='.zip':raise ValueError('请使用新的 .zip 文件名')
    dest.parent.mkdir(parents=True,exist_ok=True)
    files={'Choice.json':(json.dumps(summary,indent=2,ensure_ascii=False)+'\n').encode('utf8')}
    for name,rows in deliver.items():
        if not rows:continue
        s=io.StringIO(newline='')
        w=csv.DictWriter(s,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
        files[name]=s.getvalue().encode('utf-8-sig')
    note='A350 Q26.1   /   备料选择\n\n'+str(summary['selected'])+'\n\n'
    note+='Material.csv 和 Bags.csv 为本批合计。Places.csv 一个位置只列一遍。配件按每套给出，多台按整机分开领。\n'
    note+='文件名含 per-unit 的下料、线号、原料表只适用于一台。装配手册、图纸和供应商认可资料另取。\n'
    note+='可复用及随附件先核库存和装箱单。现场安全、试制误差、快速接插与断能保持需实物核验。\n'
    note+=summary['basis']+'\n'
    files['00-Start.txt']=note.encode('utf-8-sig')
    files['SHA256.txt']=''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n'for k,v in sorted(files.items())).encode('utf-8')
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',8)as z:
        for key,v in files.items():z.writestr(key,v)
    with zipfile.ZipFile(stream)as z:
        if any(z.read(k)!=v for k,v in files.items()):raise ValueError('归档校验失败')
    with dest.open('xb')as f:f.write(stream.getvalue())
    return dest.stat().st_size


def command(cmd):
    p=cmd.add_parser('supply-q26',help='Q26 两种整机、检修托架及量具的本地备料选择')
    p.add_argument('model',choices=['Drive','S48','Tools'])
    p.add_argument('--stations',type=count,default=None,help='整机台数，Tools 时只允许 0')
    p.add_argument('--rests',type=count,default=None,help='共享检修架套数，Tools 默认 1，整机默认 0')
    p.add_argument('--gauges',type=count,default=None,help='共享量具套数，Tools 默认 1，整机默认 0')
    p.add_argument('--out',type=Path,help='导出一份本地 ZIP，不覆盖已有文件')
    p.add_argument('--json',action='store_true')


def run(a):
    try:
        tools=a.model=='Tools'
        number=int(not tools)if a.stations is None else a.stations
        if tools!=(number==0):raise ValueError('Tools 不含整机。Drive 和 S48 至少一台。')
        sel=parse([number if a.model==k else 0 for k in MODES[:2]]+
           [int(tools)if x is None else x for x in (a.rests,a.gauges)])
        data,files=choose(sel)
        if a.out:data['bytes']=save(a.out,data,files);data['file']=str(a.out)
        if a.json:print(json.dumps(data,ensure_ascii=False,indent=2))
        else:
            print('    '.join(f'{k} × {v}'for k,v in sel.items()if v))
            print(data['sku'],'个采购号   ',data['bags'],'个袋号   ',data['fasteners'],'枚主紧固件')
            print(f"预算假设 {data['low_cny']:,.3f} 至 {data['high_cny']:,.3f} 元。"+data['basis'])
            if a.out:print(a.out)
        return 0
    except (OSError,ValueError,ArithmeticError,KeyError,csv.Error)as e:
        print(str(e),file=sys.stderr);return 2
