"""Offline two-rail reaction measurements. There is no serial or motor path."""
import math
from itertools import product
from .fixtures import RIGHT

BOXES=('P11','P11-2','P11-3','P11-4')
TESTS=('100g','200g','300g')
BOARDS=tuple('B99-'+k for k in RIGHT)
NAMES=(*BOXES,*TESTS,*BOARDS,'C6')
ARM={'P1':(30.,16.),'B99':(42.,51.)}
LIMIT=2.
TARE=dict(zip(NAMES,[133.508,155.138,176.769,198.4,100.343,101.527,102.712,81.850,81.850,102.285]))

def reaction(arm,left,right,e,position_error):
    if min(left,right)<=e:raise ValueError('两端须分别承重，检查去皮和接触')
    values=[arm*(b-a)/(b+a)for a,b in product((left-e,left+e),(right-e,right+e))]
    return {'span_mm':arm*2,'minus_g':left,'plus_g':right,'sum_g':left+right,
            'estimate_mm':arm*(right-left)/(left+right),
            'range_mm':[min(values)-position_error,max(values)+position_error]}
def count_load(setup):
    if setup not in NAMES:raise ValueError('未登记该装配')
    return 2*(TESTS.index(setup)+1) if setup in TESTS else 6 if setup=='C6' else 1

def payload(setup,gross,load,error_g):
    count=count_load(setup)
    if len(load)!=count:raise ValueError(f'{setup} 需要 {count} 项净重')
    if any(type(v)not in (int,float)or not math.isfinite(v)or abs(v)>1.e5 for v in (*load,gross,error_g)):
        raise ValueError('只接受有限的克数')
    if min(load)<0 or gross<=0 or error_g<=0:raise ValueError('称量值不符')
    if sum(load)>=gross:raise ValueError('总重须包含整副工装及所有紧固件')
    reasons=[];notes=[]
    if setup in TESTS:
        for i,m in enumerate(load):
            if m-error_g<49.95-1.e-9 or m+error_g>50.+1.e-9:reasons.append(f'第 {i+1} 条 P14 含误差超出单条质量窗')
    elif setup=='C6':
        if max(load)<=error_g:reasons.append('C6 至少一槽须有载荷')
        for i,m in enumerate(load,1):
            if m and (m<=error_g or m+error_g>50.+1.e-9):reasons.append(f'第 {i} 槽含误差须在 0 至 50 g 内，空槽填 0')
        count=sum(v>0 for v in load)
    elif (setup!='P11'and load[0]<=error_g):
        reasons.append('该配置不可按空件搬运')
    if sum(load)+count*error_g>300.+1.e-9:reasons.append('净重含误差超过 300 g')
    if gross+error_g>409.3+1.e-9:reasons.append('总重含误差超过原校核质量 409.3 g')
    tare=gross-sum(load)
    if abs(tare-TARE[setup])>TARE[setup]*.05:
        notes.append('工装实重偏离 CAD 估重超过 5%，复查配置、称量和额外附件')
    return tare,reasons,notes

def calculate(setup,gross,load,x,y,error_g,error_mm):
    count=count_load(setup)
    if len(load)!=count or len(x)!=2 or len(y)!=2:
        raise ValueError(f'{setup} 需要 {count} 项净重及两对读数')
    values=(*x,*y,gross,*load,error_g,error_mm)
    if any(type(v)not in (float,int)or not math.isfinite(v)or abs(v)>1.e5 for v in values):
        raise ValueError('只接受有限的克数或毫米值')
    if min(load)<0 or gross<=0 or error_g<=0 or error_mm<=0:
        raise ValueError('质量非负，总重和误差界必须大于零')
    if sum(load)>=gross:raise ValueError('总重须包含整副工装及所有紧固件')
    family='B99' if setup in BOARDS or setup=='C6' else 'P1'
    reasons=[];notes=[]
    r={k:reaction(d,*pair,error_g,error_mm)for k,d,pair in zip('XY',ARM[family],(x,y))}
    totals=[gross-error_g,gross+error_g]
    for k,v in r.items():
        totals=[max(totals[0],v['sum_g']-2*error_g),min(totals[1],v['sum_g']+2*error_g)]
        if max(map(abs,v['range_mm']))>LIMIT:reasons.append(f'{k} 重心含误差超过 ±{LIMIT:g} mm')
    if totals[0]>totals[1]+1.e-8:reasons.append('两次支承和独立总重不相容，检查去皮、台面、量程和读数')
    tare,alerts,notes=payload(setup,gross,load,error_g)
    reasons.extend(alerts)
    status='repeat' if reasons or notes else 'within_screen'
    return dict(mode='offline_measurement',setup=setup,status=status,enable_motion=False,
         gross_g=gross,load_g=list(load),net_g=round(sum(load),6),tare_g=round(tare,6),
         model_tare_g=TARE[setup],per_reading_error_g=error_g,support_error_mm=error_mm,
         reaction={k:{q:[round(n,6)for n in v]if isinstance(v,list)else round(v,6)
                      for q,v in d.items()}for k,d in r.items()},
         issues=reasons,review=notes,
         limit='离机配平初筛。未测量 Z 重心、动态摩擦、断能保持或防护。此结果不能发起动作。')

def command(commands):
    d=commands.add_parser('balance',help='离机称重，两副等高支点测量托片重心')
    d.add_argument('setup',choices=NAMES)
    d.add_argument('--gross',type=float,required=True,help='独立实测总重，g')
    d.add_argument('--load',type=float,nargs='+',required=True,help='净重，试重时按层列每条 P14 的实测克数，C6 沿 -Y 到 +Y 报六槽，空槽 0')
    for name in ('x','y'):
        d.add_argument('--'+name,type=float,nargs=2,metavar=('MINUS','PLUS'),required=True,help='先负向、后正向，分别去皮后的克数')
    d.add_argument('--error-g',type=float,required=True,help='每次称量绝对误差上界，g')
    d.add_argument('--error-mm',type=float,required=True,help='支点相对提手中心的总误差上界，mm')
    d.add_argument('--save')
