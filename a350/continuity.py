"""Manual resistance log for an isolated, passive loom. No device APIs or motion authority."""
from dataclasses import dataclass
from pathlib import Path
from decimal import Decimal as D
from itertools import combinations
from collections import defaultdict, Counter
import re, csv, io, json, hashlib
from .spec import ROOT
from .linebook import index,read

BOARD=ROOT/'hardware'/'MT4'
TABLE=ROOT/'assembly'/'Drive'/'Lines.csv'
CASES={'bare':(), 'rt1':(14,), 'rt2':(16,), 'both':(14,16)}
OPTIONS=('loose',*CASES,'A','B','AB')
HEADER=['编号','表笔一或记录项','表笔二','表端一','表端二','预期','原始读数或文本','备注']
BANDS={'wire':'通','open':'分离','rt1':'RT1','rt2':'RT2'}
SCOPE='仅断开全部设备与能源的无源样束，使用万用表电阻档。结果只筛查导通关系，不能授权接电或运动。'
def need(ok,msg):
    if not ok:raise ValueError('MT4  |  '+msg)
@dataclass(frozen=True)
class Tip:
    name:str
    probe:str
    root:str
    lines:tuple=()

def paths():
    # Independent terminal lettering from the connector drawings.
    pinmap=read(BOARD/'Documents'/'Networks.csv')
    board={r[1]:tuple(r[2:4])for r in pinmap}
    expect={'A_POS':('J1.1','X1.1'),'A_NEG':('J1.2','X1.2'),'A_H':('J1.4','X1.3'),'A_L':('J1.3','X1.4'),
            'B_POS':('J2.1','X2.1'),'B_NEG':('J2.2','X2.2'),'B_H':('J3.1','X2.3'),'B_L':('J3.2','X2.4')}
    need(len(pinmap)==8 and board==expect,'测点定义与针位图不一致')
    allrows=index(read(TABLE))
    wires={r:t for r,t in allrows.items()if r.startswith(('AX-','CN-'))}
    need(len(wires)==34 and len(allrows)==273,'Drive 连接表版本有误')
    ends={}
    for n,x in wires.items():
        a,b=x[2:4]
        need(b not in ends and x[1]=='CP',n+' 端点重复')
        ends[b]=(a,n,int(x[5]))
    used=set();rows=[]
    def connect(label,probe,root):
        pos=label;links=[]
        while pos in ends:
            a,n,d=ends[pos]
            need(n not in links and d>0,n+' 分支或长度错误')
            links.append(n);used.add(n)
            # Each crimp joins positions 1/2/3 of that one leg, never H to L.
            pos=re.sub(r'^(Y[12][12][HL])\.[23]$',r'\1.1',a)
        need(pos==root and links,label+' 实际来自 '+pos+'，应从 '+root+' 出发')
        rows.append(Tip(label,probe,root,tuple(reversed(links))))
    for j in range(1,7):
        m='M'+str(j);zone='B'if j==2 else'A'
        port=m+('V'if j==2 else'')
        bus='S2.J14.'if j<4 else'S2.J16.'
        for index_,(pin,net,first)in enumerate([
            ('VBAT+','POS',f'FM{j}.2'),('GND','NEG',f'VM0.{j}'),('H','H',bus+'1'),('L','L',bus+'2')]):
            name=(port if index_<2 else m+('D'if j==2 else''))+'.'+pin
            connect(name,m+'/'+board[zone+'_'+net][1],first)
    for n in (1,2):connect('REF'+str(n),'REF'+str(n),'S2.J'+str(12+2*n)+'.3')
    need(used==set(wires)and len({q.root for q in rows})==18,'有未覆盖的线号')
    return rows

def loose():
    # Staged pairs remain physically separate during pre-splice inspection.
    groups=defaultdict(list);rows=[]
    for n,_,a,b,cut,*_ in read(TABLE):
        if n.startswith(('AX-','CN-')):
            groups[cut].append(a)
            rows.append(Tip(b,n+'/B',a,(n,)))
    need(Counter(map(len,groups.values()))=={2:16,1:2},'线对分组必须为 16 对及 2 根参考线')
    need(len({k for r in rows for k in (r.root,r.name)})==68,'分接压合前线端应分别标识')
    return rows,[tuple(v) for v in groups.values()if len(v)==2]
def contacts(mode):
    need(mode in OPTIONS,'未知组合')
    if mode=='loose':
        tails,_=loose()
        return [Tip(t.root,t.lines[0]+'/A',t.root)for t in tails],tails
    if mode in CASES:tails=paths()
    else:
        paths()
        edges=read(BOARD/'Documents'/'Networks.csv')
        tails=[Tip(r[2],r[2],r[3])for r in edges if r[0]in mode]
    roots=[Tip(k,k,k)for k in dict.fromkeys(t.root for t in tails)]
    return roots,tails
def target(a,b,mode):
    if a.root==b.root:return 'wire'
    for bus in CASES.get(mode,()):
        if {a.root,b.root}=={f'S2.J{bus}.1',f'S2.J{bus}.2'}:
            return 'rt1'if bus==14 else'rt2'
    return 'open'
def plan(mode,full=False):
    roots,tails=contacts(mode)
    byname={t.name:t for t in roots}
    pairs=list(combinations(roots+tails,2)) if full else (
         [(byname[t.root],t)for t in tails]+list(combinations(roots,2)))
    if mode=='loose' and not full:
        pairs=pairs[:len(tails)]+[(byname[a],byname[b])for a,b in loose()[1]]
    return [(f'P{i:03}',a,b,target(a,b,mode))for i,(a,b)in enumerate(pairs,1)]
def stamp(mode,full):
    m=hashlib.sha256(b'MT4-01-log-v2')
    for file in [TABLE,BOARD/'Documents'/'Networks.csv',BOARD/'Fabrication'/'A350-MT4-Gerber.zip']:
        m.update(file.read_bytes())
    return mode+('-full-'if full else'-base-')+m.hexdigest()[:14]
def form(mode,full=False):
    def msg(k,item,unit,desc):return [k,item,unit,'','',desc,'','']
    pre=[HEADER,msg('LOT','样件、日期和操作人','文本',stamp(mode,full)),
        msg('DMM','表号、校准依据与量程','文本','电阻档，原始值'),
        msg('SAFE','整束脱开，确认无能量','确认填 YES','无电机、驱动、柜体或电源'),
        msg('FIX','独立核实夹具与插合面','确认填 YES','含终端实装与针位'),
        msg('ZERO0','测前短接表笔','Ω','0 至 0.50'),
        msg('OPEN0','测前分开表笔','电阻档','OL'),
        msg('U1','低阻总误差上界','Ω','含表笔、接触及零点，≤0.20'),
        msg('U2','120 Ω 档总误差上界','Ω','含零点，≤2.00'),
        msg('OLMIN','当前高阻档 OL 的保证下界','Ω','查本表手册，至少 100000'),
        msg('U3','高阻读数总误差上界','Ω','仅用于有限的高阻读数'),
        msg('STD','独立已知参考电阻','Ω','118.8 至 121.2'),
        msg('CHECK0','测前量参考电阻','Ω','含表笔阻值')]
    post=[msg('CHECK1','测后复量参考电阻','Ω','含表笔阻值'),msg('ZERO1','测后短接表笔','Ω','0 至 0.50'),
        msg('OPEN1','测后分开表笔','电阻档','OL')]
    return pre+[[n,a.name,b.name,a.probe,b.probe,BANDS[k],'','']for n,a,b,k in plan(mode,full)]+post
def blank(mode,full,file):
    file=Path(file);file.parent.mkdir(exist_ok=True,parents=True)
    with file.open('x',encoding='utf-8-sig',newline='')as s:
        csv.writer(s,lineterminator='\n').writerows(form(mode,full))
def sample(mode,full=False):
    cfg=dict(LOT='SYNTHETIC',DMM='DEMO',SAFE='YES',FIX='YES',ZERO0='.10',ZERO1='.12',OPEN0='OL',OPEN1='OL',
             U1='.09',U2='.8',OLMIN='1000000',U3='12000',STD='120.05',CHECK0='120.19',CHECK1='120.12')
    rows=form(mode,full)
    for row in rows[1:]:
        if row[0]in cfg:row[6]=cfg[row[0]]
        else:row[6]={'通':'.38','分离':'OL','RT1':'120.52','RT2':'120.65'}[row[5]]
    return rows
def value(token,key):
    s=token.strip()
    need(re.fullmatch(r'(?:\d{1,11}(?:\.\d{1,7})?|\.\d{1,7})',s,flags=re.ASCII),key+' 需用 Ω 十进制数，超量程只填 OL')
    return D(s)
def analyse(rows,mode,full=False,*,demo=False):
    ref=form(mode,full)
    need(len(rows)==len(ref)and rows[0]==ref[0],'行数、表头或选项不符')
    fields={};notes={}
    for r,o in zip(rows[1:],ref[1:]):
        need(len(r)==len(HEADER)and r[:6]==o[:6],o[0]+' 固定列、行序或版本不符')
        fields[r[0]]=r[6].strip()
        if r[7].strip():notes[r[0]]=r[7].strip()
    missing=[k for k,x in fields.items() if not x]
    base=dict(scope=SCOPE,mode=mode,record=stamp(mode,full),full=full,enable_motion=False,enable_power=False,synthetic=demo)
    if missing:return dict(base,status='hold',missing=missing,count=len(missing),raw_incomplete=fields,notes=notes)
    need(demo or (fields['LOT']!='SYNTHETIC'and fields['DMM']!='DEMO'),'演示样本不能作为实测')
    faults=[];results=[]
    def flag(k,why):faults.append(dict(id=k,reason=why))
    def x(k):return value(fields[k],k)
    for k,v in [('SAFE','YES'),('FIX','YES'),('OPEN0','OL'),('OPEN1','OL')]:
        if fields[k]!=v:flag(k,'隔离、夹具或仪表检查未确认')
    z0,z1=x('ZERO0'),x('ZERO1')
    lo,hi=min(z0,z1),max(z0,z1)
    if hi>D('.50')or hi-lo>D('.10'):flag('ZERO','表笔底值或漂移偏大')
    u1,u2,u3=x('U1'),x('U2'),x('U3')
    for k,u,limit in [('U1',u1,D('.20')),('U2',u2,D('2')),('U3',u3,D('99999.999'))]:
        if not D(0)<u<=limit:flag(k,'误差上界无效或分辨能力不足')
    if x('OLMIN')<100000:flag('OLMIN','高阻档超限下界不足')
    if not D('118.8')<=x('STD')<=D('121.2'):flag('STD','参考电阻不在指定范围')
    for k in ('CHECK0','CHECK1'):
        if max(abs(x(k)-x('STD')-z)for z in (z0,z1))>u2:flag(k,'参考电阻超出声明误差')
    checks=plan(mode,full)
    for n,a,b,kind in checks:
        val=fields[n]
        if val=='OL':
            passed=kind=='open'and x('OLMIN')>=100000
            bounds=[float(x('OLMIN')),None]
        else:
            raw=x(n)
            u=u3 if kind=='open'else(u1 if kind=='wire'else u2)
            lower,upper=raw-hi-u,raw-lo+u
            bounds=[float(lower),float(upper)]
            if kind=='wire':passed=upper>=0 and upper<=1
            elif kind=='open':passed=lower>=100000
            else:passed=lower>=115 and upper<=125
        info=dict(id=n,points=[a.name,b.name],touch=[a.probe,b.probe],expected=kind,
                  lines=list(dict.fromkeys(a.lines+b.lines)),reading=val,interval_ohm=bounds,match=bool(passed))
        results.append(info)
        if not passed:
            why='导通不符，复核接触、断线及错位'if kind=='wire'else(
                    '应分离，检查并接、错位或残留终端'if kind=='open'else'检查远端电阻、误并或漏装')
            flag(n,why)
            faults[-1].update(info)
    return dict(base,status='hold'if faults else ('synthetic'if demo else'pattern_only'),
        count=len(checks),expected=dict(Counter(r[-1]for r in checks)),faults=faults,
        setup={k:v for k,v in fields.items()if not k.startswith('P')},notes=notes,measurements=results)
def command(sub):
    p=sub.add_parser('loom-check',help='MT4 脱机断电核线，记录表按 Ω 填写，不能授权运动')
    p.add_argument('mode',choices=OPTIONS,help='分接前单线、裸束、只装 RT1、只装 RT2、均装或独立核线板 A/B/AB')
    p.add_argument('--full',action='store_true',help='所有可达端子逐对测量')
    q=p.add_mutually_exclusive_group(required=True)
    q.add_argument('--design',action='store_true')
    q.add_argument('--example',action='store_true')
    q.add_argument('--blank',type=Path)
    q.add_argument('--batch',type=Path)
    p.add_argument('--save',type=Path,help='将原始记录和判定一并另存为新 JSON')
def run(a):
    m,f=a.mode,a.full
    if a.save and not(a.batch or a.example):raise ValueError('保存记录需要 --batch 或 --example')
    if a.blank:
        blank(m,f,a.blank)
        return dict(status='blank',file=str(a.blank),pairs=len(plan(m,f)),enable_motion=False,scope=SCOPE)
    if a.design:
        roots,ends=contacts(m)
        return dict(status='design_only',mode=m,record=stamp(m,f),terminals=len(roots)+len(ends),
            pairs=len(plan(m,f)),expected=dict(Counter(r[-1]for r in plan(m,f))),
            destinations=[dict(label=t.name,probe=t.probe,start=t.root,wires=t.lines)for t in ends],enable_motion=False,scope=SCOPE)
    if a.batch:
        data=a.batch.read_bytes()
        need(len(data)<2_000_000,'表格过大')
        try:rows=list(csv.reader(io.StringIO(data.decode('utf-8-sig'),newline=''),strict=True))
        except csv.Error as exc:raise ValueError('CSV 格式错误')from exc
        out=analyse(rows,m,f)
        out['source_sha256']=hashlib.sha256(data).hexdigest()
    else:out=analyse(sample(m,f),m,f,demo=True)
    if a.save:
        a.save.parent.mkdir(exist_ok=True,parents=True)
        with a.save.open('x',encoding='utf8',newline='\n')as dest:dest.write(json.dumps(out,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
        out['saved']=str(a.save)
    return {k:v for k,v in out.items()if k not in ('measurements','notes','setup','raw_incomplete')}
