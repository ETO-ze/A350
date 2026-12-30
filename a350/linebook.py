"""Physical path lookup. There is no serial or electrical I/O in this command.

Read the existing source tables, keep fluid ports separate, and count each
CAN pair once when referring to cut stock. Stop at fuse terminals, devices,
tool couplers and external bonding interfaces. Lengths are not additive.
"""
from pathlib import Path
from collections import Counter,defaultdict
import csv
import re
from .spec import ROOT

W=ROOT/'wiring'
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.reader(f,strict=True))
    if len(rows)<2 or any(len(r)!=len(rows[0])for r in rows[1:]):raise ValueError('column count '+path.name)
    return rows[1:]
def index(rows):
    t={r[0]:r for r in rows}
    if len(t)!=len(rows):raise ValueError('duplicate ID')
    return t
def require(ok,why):
    if not ok:raise ValueError('wire table mismatch: '+str(why))

def records(src=W):
    cp=src/'Cabinet';q=src/'Wrist'
    cut=index(read(q/'Cut.csv'))
    cpwire=index(read(cp/'WireList.csv'))
    local=index(read(src/'Conductors.csv'))
    ports=index(read(src/'Terminals.csv'))
    air=index(read(cp/'TubeList.csv'))
    continuity=index(read(cp/'Continuity.csv'))
    bond=read(cp/'Bonding.csv')
    earth=index([r for r in bond if r[0]!='现场补充'])
    require(len(bond)-len(earth)==7,'site bonding tasks')
    members=defaultdict(set)
    require([len(d) for d in (cut,cpwire,local,ports,air,continuity,earth)]==[140,177,65,44,37,162,15],'counts')
    require(not (earth.keys()&continuity.keys()) and cpwire.keys()==earth.keys()|continuity.keys(),'bonding')
    term={r[3]:r for r in read(q/'Termination.csv')}
    require(len(term)==14,'wrist')
    lines=[]
    used=defaultdict(set)
    for key,(_,group,a,b,tag,color,_,duct,note) in cpwire.items():
        joined='';end_mark=''
        for x in (a,b):
            require(x not in used['cabinet'],x)
            used['cabinet'].add(x)
        if key in earth:
            require(earth[key][1:3]==[b,a],key)
            role='PE';note=earth[key][3]+'，不得作 0 V 回线'
        else:
            require(continuity[key][1:4]==[a,b,tag],key)
            role='CP'
        if key in term:
            line,device,pin,_,applied,orig,field,mpn,slot,signal,*_=term[key]
            require({device+'.'+pin,field}=={a,b} and line==tag and color==orig and slot==duct,key)
            color='延长 '+applied;end_mark=orig
            note=signal
        if tag=='实配':
            require(key in earth,key);length='现场';form='实配'
        else:
            members[tag].add(key)
            length,form=cut[tag][8:10]
        if key in earth:length='现场'
        lines.append([key,role,a,b,tag,length,form,color,end_mark,duct,note,joined])
    ids=index(lines)
    for row in read(cp/'X51.csv'):
        k,_,c,cf,f,jacket,_,ff,g=row
        require(all(lead in ids for lead in (c,f,g)),k+' unknown wire in '+c+' '+f+' '+g)
        require({k+'I',cf}==set(ids[c][2:4])and{k+'F',ff}==set(ids[f][2:4]),k)
        require(ids[g][1]=='PE' and ids[g][4]==ids[f][4]==jacket,k+' PE')
    for k,(_,label,a,net,color,awg,_,route,b,desc,_,length,note)in local.items():
        require(a not in used['local'] and b not in used['local'],k)
        used['local'].update((a,b))
        if length=='总线表':
            m=[r for r in lines if r[2]==a and r[0].startswith('CN-')]
            require(len(m)==1 and k[:3]==m[0][4][:3],k)
            m[0][11]=k
            continue
        if b.startswith('X'):
            t=ports[b]
            require(t[1:6]==[k,a,net,color,desc],k+' terminal')
            require((b in used['cabinet'])==('外侧不接'not in note),b)
        lines.append([k,'IN',a,b,k,length,'盒内',awg+' AWG '+color,'',route,label+' / '+net+' / '+note,''])
    require(sum(r[11]!=''for r in lines)==6,'CAN roots')
    shared=used['cabinet']&used['local']
    expect={f'S2.J{j}.{p}'for j in (14,16)for p in (1,2,3)}|{'REF1','REF2'}
    require(len(shared)==44 and shared-ports.keys()==expect,'36 through terminals, six CAN pins, REF1 and REF2')
    for key,(_,a,b,od,upper,lower,radius,blank,stock,note)in air.items():
        if key in cut:
            require([a,b]==cut[key][1:3],key)
            members[key].add(key)
            length,form=cut[key][8:10];tag=key
        else:
            require(key.startswith(('AA0','EX'))and blank=='—',key)
            tag='实配';length='—';form=stock
        lines.append([key,'AIR',a,b,tag,length,form,'OD '+od if od!='—'else '—','','',note,''])
    require(members.keys()==cut.keys(),'cut coverage')
    index(lines)
    expected=Counter()
    for k,g,a,b,tag,mm,form,color,mark,duct,note,alias in lines:
        if k.startswith('EX')and g=='AIR':continue
        for start,end in [(a,b),(b,a)]:expected['P'if g=='AIR'else'E',k,alias,start,end]+=1
    require(expected==Counter(map(tuple,read(cp/'TagData.csv'))),'pair of end labels')
    require(sum(expected.values())==530,'label total')
    for r in read(q/'Trim.csv'):
        require(cut[r[1]][8]==r[13] and float(r[11])<=float(r[13]),r[0]+' trim')
    for r in read(q/'Stock.csv'):
        group=r[7].split()
        require(len(group)==int(r[2]) and sum(float(cut[k][8])for k in group)==float(r[3]),r[0]+' stock')
    counts=Counter(r[1]for r in lines)
    require(counts==dict(IN=59,CP=162,PE=15,AIR=37),'paths')
    return lines,cut,members

def net(lines,links,hits):
    # A row is a conductor, a connector factory assembly or a hose. Never
    # bridge pneumatic ports, a bonding lead, fuse or the two quick-change faces.
    edges=defaultdict(set)
    for row in lines:
        if row[1] in ('IN','CP'):
            a,b=row[2:4]
            edges[a].add(b);edges[b].add(a)
    jump=[]
    for a,b in links:
        if a.startswith(('FU','FM')):continue
        edges[a].add(b);edges[b].add(a)
        jump.append((a,b))
    todo=[v for r in hits if r[1] in ('IN','CP')for v in r[2:4]];seen=set()
    while todo:
        k=todo.pop()
        if k not in seen:
            seen.add(k);todo.extend(edges[k]-seen)
    found=[r for r in lines if r in hits or r[1]in ('IN','CP')and r[2]in seen]
    return found,[(a,b)for a,b in jump if a in seen]

FIELDS='id family a b stock blank_mm form conductor original_mark duct note same_wire'.split()
def drive_records(src=W):
    """Join mechanically revised cuts to the original electrical topology by ID."""
    lines,stock,members=records(src)
    dst=src.parent/'assembly'/'Drive'
    actual=index(read(dst/'Cut.csv'))
    live=index(read(dst/'Lines.csv'))
    require(actual.keys()==stock.keys()and live.keys()==index(lines).keys(),'Drive coverage')
    for k,row in stock.items():
        new=actual[k]
        require(row[:5]==new[:5] and row[7]==new[5] and row[9]==new[7],k)
        if row[8]!=new[6]:
            require(new[8]=='Budget'and int(new[6])>int(row[8]),k)
        row[8]=new[6];row[10]=new[9]
    for r in lines:
        k=r[4]
        if k in stock and r[1]!='PE':r[5]=stock[k][8]
        require(live[r[0]][:12]==r,'Drive '+r[0])
    enrol=Counter()
    for row in read(dst/'Budget.csv'):
        k=row[0]
        enrol[k]+=1
        require(stock[k][8]==row[13] and float(row[11])<=float(row[13]),k+' Drive budget')
    require(set(enrol)=={k for k,v in actual.items()if v[8]=='Budget'}and set(enrol.values())=={2},'Drive kit')
    for r in read(dst/'Stock.csv'):
        require(sum(int(stock[k][8])for k in r[7].split())==int(r[3]),r[0]+' Drive stock')
    return lines,stock,members

def trace(key,*,direct=False,family=None,src=W,drive=False):
    term=key.strip().upper()
    if not term:raise ValueError('empty identifier')
    lines,stock,members=drive_records(src)if drive else records(src)
    def match(r):
        if family and family!=r[1]:return False
        return any(x.upper()==term or x.upper().startswith(term+'.') or (
                re.fullmatch(r'X51\.\d\d',term)and x in (term+'I',term+'F'))for x in (r[0],r[2],r[3],r[4],r[11]))
    hits=[r for r in lines if match(r)]
    cautions=read(src/'Cabinet'/'Unused.csv')
    limits={k:note for k,note in cautions if k.upper()==term or k.split(' / ')[0].upper()==term}
    if not hits and (not limits or family in ('AIR','PE')):raise ValueError('未找到线号、设备端点或下料号 '+term)
    out,links=(hits,[])if direct else net(lines,read(src/'Cabinet'/'Links.csv'),hits)
    unused=limits|{k:note for k,note in cautions if any(k.split(' / ')[0]in row[2:4]for row in out if row[1]!='AIR')}
    items={r[4] for r in out if r[4]in stock}
    sheet='assembly/Drive/Cut.csv'if drive else 'Wrist/Cut.csv'
    return dict(source='Drive'if drive else 'Q1-C',query=key,found=[r[0]for r in hits],links=links,unused=unused,
        routes=[dict(zip(FIELDS,r))for r in out],
        cut_references=[dict(id=k,from_end=r[1],to_end=r[2],cores_or_count=r[3],
                           spec=r[4],mm=r[8],form=r[9],note=r[10],members=sorted(members[k]))
                        for k,r in stock.items()if k in items],
        boundary=f'仅查表。气路和电气分开，电路到熔断器、设备、快换界面即止。相同下料号只按 {sheet} 领一次。PE 由现场独立核定。')
def command(commands):
    p=commands.add_parser('wire',help='离线查线号、端点、配气口、芯色和下料引用，新制加 --q26')
    p.add_argument('key',help='如 SL7、LS7.4、X51.11、C01-B、S2.J14 或 AHLOCK')
    g=p.add_mutually_exclusive_group()
    g.add_argument('--drive',action='store_true',help='按 assembly/Drive 旧版下料')
    g.add_argument('--q26',action='store_true',help='Q26 当前版，含低位线束、YT1 板端和工具侧编号')
    p.add_argument('--direct',action='store_true',help='只列直接命中的记录')
    p.add_argument('--family',choices=('IN','CP','PE','AIR'),help='限定直接查找，消除阀口与同名电气端子歧义')
