"""A350 Q26 / YT1. Offline checks of passive, isolated assemblies only.

No I/O to instruments, no permission to apply power. Standard library only.
The expected graph comes from the archived IPC plus a separate pin contract.
Every N/C is its own vertex, even for identical IPC net names.
"""
import argparse
import csv
import hashlib
import io
import itertools
import json
import re
import sys
from decimal import Decimal, localcontext
from pathlib import Path

HERE=Path(__file__).resolve().parent
HOME=HERE if (HERE/'hardware').is_dir()else HERE.parent
YT=HOME/'hardware/YT1'
IPC=YT/'Fabrication/A350-YT1.ipc'
REV='YT1-1'
IPC_SHA='5a60f5b097440407f90b40fe69ccc889c5e60229d4b9c1a156e26b5ba55cbdeb'
PADS_SHA='0ce96d831f2d268931e4ba599df353565ca1be3cd9bcc5b476733d3fcd5725d8'
SCOPE='只核对已独立拆下、与全部设备隔离、无源、无电的散件。禁止带开关、FIO、驱动器或电源测量。结果不授权上电或动作。'
STAGES={'board':'仅 YT1，J1、J2、J3 全部悬空',
        'cable':'仅 ET，M8 公头和 8 位 P1 线壳两端均悬空',
        'joined':'仅 ET 与 YT1，P1 接 J1，M8、J2、J3 悬空',
        't2':'仅 T2 无源编码尾插，M8 断开'}
PINS={'J1':('ID1','ID1','NC','NC','TS24','CLOSE','OPEN','TS0'),
      'J2':('TS0','CLOSE','TS24'),'J3':('TS0','OPEN','TS24','NC')}
COLOR=('WH','BN','GN','YE','GY','PK','BU','RD')
COLS=('rev','stage','serial','meter','a','b','ohm','error_ohm')
MAX_CLOSED=Decimal(2)
MIN_OPEN=Decimal(1000000)


def need(ok,why):
    if not ok:raise ValueError(why)


def board(ipc=None,table=None):
    # These hashes bind the release to the native job and exact placement table.
    raw=(IPC if ipc is None else ipc).read_bytes()
    pins=(YT/'Documents/Pads.csv' if table is None else table).read_bytes()
    need(hashlib.sha256(raw).hexdigest()==IPC_SHA,'IPC 版本不符')
    need(hashlib.sha256(pins).hexdigest()==PADS_SHA,'焊盘表版本不符')
    return reconcile(raw,pins)


def reconcile(raw,pins):
    expected={f'{j}.{i}':net for j,order in PINS.items()for i,net in enumerate(order,1)}
    seen={}
    xy={}
    for line in raw.decode('utf-8-sig').splitlines():
        if line.startswith('327'):raise ValueError('不应有贴片焊盘')
        if not line.startswith('317'):continue
        k=line[20:26].strip()+'.'+line[27:31].strip()
        net=line[3:17].strip()
        need(k not in seen,k+' 重复')
        seen[k]='NC'if net=='N/C'else net
        m=re.search(r'D0295PA00X\s*(\d+)Y\s*(\d+)',line)
        need(m,k+' 缺孔径或坐标')
        x,y=map(int,m.groups())
        xy[k]=(x*.00254,30-y*.00254)
    need(seen==expected,'IPC 网络与针脚约定不同')
    done=set()
    for row in csv.DictReader(io.StringIO(pins.decode('utf-8-sig')),strict=True):
        k=row['Pad']
        need(k not in done and k in seen and row['Net']==seen[k],'焊盘网络错误 '+k)
        x,y=xy[k]
        need(abs(x-float(row['X_from_left_mm']))<.002 and abs(y-float(row['Y_from_top_mm']))<.002 and
             row['PTH_mm']=='0.75',k+' 坐标或孔径错误')
        done.add(k)
    need(done==set(seen),'焊盘表不完整')
    return {k:net if net!='NC' else 'isolated-'+k for k,net in expected.items()}


def graph(stage):
    need(stage in STAGES,'工序错误')
    nets=board()
    if stage=='board':return nets
    if stage=='cable':return {f'{j}.{i}':f'core-{i}' for j in ('MT1','P1')for i in range(1,9)}
    if stage=='joined':return {k.replace('J1.','MT1.'):v for k,v in nets.items()}
    return {f'MT2.{i}':('ID2' if i in (3,4) else f'isolated-MT2.{i}')for i in range(1,9)}


def pairs(stage):
    nets=graph(stage)
    return {(x,y):nets[x]==nets[y]for x,y in itertools.combinations(nets,2)}


def identity(v):
    need(isinstance(v,str)and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,47}',v)and
         v.upper()not in ('NONE','NAN','NULL','UNKNOWN','TBD'),'请填写样件号和仪表号，仅限英文、数字、点、横线、下划线')
    return v


def template(stage,serial='',meter=''):
    if serial or meter:identity(serial);identity(meter)
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(COLS)
    for a,b in pairs(stage):w.writerow([REV,stage,serial,meter,a,b,'',''])
    return buf.getvalue().encode('utf-8-sig')


def number(t):
    need(isinstance(t,str)and re.fullmatch(r'(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,9})?',t),
         '电阻和绝对误差必须用欧姆十进制数填写，禁空值、指数、负值或单位')
    return Decimal(t)


def check(stage,raw,serial=None,meter=None,closed='2',opened='1000000',example=False):
    need(0<len(raw)<100000,'空表或记录过长')
    hi,lo=number(closed),number(opened)
    need(0<hi<=MAX_CLOSED and lo>=MIN_OPEN,'只能收紧项目初筛界限')
    want=pairs(stage)
    order={frozenset(k):k for k in want}
    lines=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    need(tuple(next(lines,[]))==COLS,'列名或顺序错误')
    done=set()
    faults=[]
    with localcontext() as ctx:
        ctx.prec=38
        for i,row in enumerate(lines,2):
            need(len(row)==len(COLS),f'{i} 行列数错误')
            rev,step,sn,dev,a,b,val,err=row
            need((REV,stage)==(rev,step),f'{i} 行版本或工序不符')
            need(example or (sn.upper()!='SYNTHETIC' and dev.upper()!='EXAMPLE'),'请勿用演示样件或仪表号作现场记录')
            if serial is None:serial=sn
            if meter is None:meter=dev
            need(identity(sn)==serial and identity(dev)==meter,f'{i} 行样件或仪表混用')
            p=order.get(frozenset((a,b)))
            need(p is not None and p not in done,f'{i} 行测点未知、相同或重复')
            done.add(p)
            lower=val.startswith('>')
            try:v=number(val[1:] if lower else val);u=number(err)
            except ValueError as e:raise ValueError(f'{i} 行 {a} / {b}  '+str(e))from e
            # v is a reading or a documented lower bound. Do not interpret
            # OL, a beeper indication or overscale as an infinite resistance.
            ok=(not lower and v+u<=hi)if want[p]else v-u>=lo
            if not ok:
                faults.append(dict(row=i,a=a,b=b,expected='closed'if want[p]else 'open',
                                   ohm=val,error_ohm=err))
    need(len(want)==len(done),'记录缺测 '+str(len(want)-len(done))+' 对')
    return dict(stage=stage,fixture=STAGES[stage],serial=serial,meter=meter,example=example,
                status='hold'if faults else ('simulated' if example else 'within_screen'),
                release=False,scope=SCOPE,rev=REV,ipc_sha256=IPC_SHA,record_sha256=hashlib.sha256(raw).hexdigest(),
                pairs=len(want),closed=sum(want.values()),open=len(want)-sum(want.values()),
                closed_max_ohm=closed,open_min_ohm=opened,faults=faults)


def demonstration(stage):
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(COLS)
    for (a,b),c in pairs(stage).items():
        w.writerow([REV,stage,'SYNTHETIC','EXAMPLE',a,b,'0.35'if c else '>2000000','0.1'if c else '20000'])
    return check(stage,buf.getvalue().encode(),example=True)


def command(commands):
    d=commands.add_parser('q26',help='Q26 四组选定无源散件的离线测线表',description=SCOPE,
                          formatter_class=argparse.RawDescriptionHelpFormatter,
                          epilog='\n'.join(k+'    '+v for k,v in STAGES.items()))
    d.add_argument('stage',choices=tuple(STAGES))
    g=d.add_mutually_exclusive_group()
    g.add_argument('--blank',type=Path,help='新建空表，需 --serial 和 --meter，不覆盖旧文件')
    g.add_argument('--check',type=Path,help='读取测量 CSV，检查全对矩阵')
    g.add_argument('--demo',action='store_true',help='内存中用合成数据演示')
    d.add_argument('--serial',help='指定样件号')
    d.add_argument('--meter',help='指定仪表号')
    d.add_argument('--closed-max-ohm',default='2',help='通路测值加误差上界，默认 2 Ω，只能收紧')
    d.add_argument('--open-min-ohm',default='1000000',help='断路测值减误差下界，默认 1 MΩ，只能收紧')
    d.add_argument('--json',action='store_true')


def run(a):
    stage=a.stage
    if a.check:
        with a.check.open('rb')as f:raw=f.read(100000)
        return check(stage,raw,a.serial,a.meter,a.closed_max_ohm,a.open_min_ohm)
    need((a.closed_max_ohm,a.open_min_ohm)==('2','1000000'),'限值只用于 --check')
    if not a.blank:need(a.serial is None and a.meter is None,'样件号和仪表号用于 --blank 或 --check')
    if a.demo:return demonstration(stage)
    want=pairs(stage)
    obj=dict(status='map',stage=stage,fixture=STAGES[stage],release=False,scope=SCOPE,rev=REV,
             pairs=len(want),closed=sum(want.values()),open=len(want)-sum(want.values()),
             nets=graph(stage),ipc_sha256=IPC_SHA)
    if a.blank:
        sn,dev=identity(a.serial),identity(a.meter)
        need(sn.upper()!='SYNTHETIC'and dev.upper()!='EXAMPLE','请换用实物样件和仪表号')
        raw=template(stage,sn,dev)
        a.blank.parent.mkdir(exist_ok=True,parents=True)
        with a.blank.open('xb')as f:f.write(raw)
        obj.update(status='blank',saved=str(a.blank),serial=sn,meter=dev)
    return obj


def execute(a):
    try:r=run(a)
    except (ValueError,OSError,KeyError,csv.Error)as exc:
        if a.json:print(json.dumps(dict(status='invalid',release=False,scope=SCOPE,error=str(exc)),ensure_ascii=False))
        else:print('Q26  输入错误  '+str(exc),file=sys.stderr)
        return 2
    if a.json:print(json.dumps(r,ensure_ascii=False,allow_nan=False,indent=2))
    else:
        print(f"{r['stage']}   {r['fixture']}\n{r['pairs']} 对   应通 {r['closed']}   应断 {r['open']}")
        if r['status']=='map':
            for pin,net in r['nets'].items():print(f'  {pin:9} {net}')
        elif 'saved'in r:print('新建空表  '+r['saved'])
        else:
            print(('合成演示  'if r['example']else '离线记录  ')+r['serial']+'    '+r['meter'])
            print(f"通路测值加误差 ≤ {r['closed_max_ohm']} Ω   断路测值减误差 ≥ {r['open_min_ohm']} Ω")
            for f in r['faults']:
                print(f"  × {f['row']:3}  {f['a']:7} {f['b']:7}  应"+('通'if f['expected']=='closed'else'断')+
                      f"    {f['ohm']} Ω   误差 {f['error_ohm']} Ω")
            print(f"超出范围 {len(r['faults'])} 对"if r['faults']else'记录在项目筛选范围内')
        print(SCOPE)
    return 3 if r['status']=='hold'else 0


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    command(cli.add_subparsers(dest='action',required=True))
    sys.exit(execute(cli.parse_args(['q26',*sys.argv[1:]])))
