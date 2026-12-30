"""Lookup for the actual Q26 station, including protected board contacts.

Do not join master to tool. A contact correlation is printed separately from
the physical nets. Only the cable housings and verified YT1 PCB are linked.
No electrical I/O, no activation of equipment, no live continuity suggestion.
"""
from collections import Counter,defaultdict
import csv,hashlib,json,re

from . import linebook as book,q26
from .spec import ROOT
B=ROOT/'mechanical/Interface/Q26/Build'
J=ROOT/'hardware/YT1/Wiring'
SOURCE=('Lines.csv','Cut.csv','Links.csv','Unused.csv','TagData.csv')
BOUNDARY=('按已接到 YT1 的静态线序查表。MT、MT1、MT2 各自截止，cross_face 仅对针号。'
          '熔断器、开关、线圈、气口和 PE 不作跨接。相同备料键只领一次。成品长度和几何长度不能用作裁线值。')
EXCLUDE=('YT+.','YT-.','YTC.','YTO.')


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def reference():
    return [*(B/x for x in SOURCE),*(J/x for x in ('M8.csv','Conductors.csv','Jackets.csv'))]


def validate():
    meta=json.loads((B/'Lookup.json').read_bytes())
    book.require(meta['rev']=='Q26.1'and meta['links_live']is False,'Q26 revision')
    book.require(meta['files']=={p.relative_to(ROOT).as_posix():digest(p)for p in reference()},
                 'Q26 线表内容与归档版次不符')
    return meta


def terminal(r):
    return {k:v for k,v in zip(book.FIELDS+['caution'],r)}


def board_links():
    """Replace six retired splice jumps with 14 housings plus actual copper."""
    pads=q26.board()
    nets=defaultdict(list)
    for k,label in pads.items():nets[label].append('YT1.'+k)
    edges=[]
    for group in nets.values():
        edges.extend((group[0],other)for other in group[1:])
    leads={r[0]:r for r in book.read(J/'Conductors.csv')}
    book.require(len(leads)==14,'YT1 lead count')
    for key,v in leads.items():
        p,j=v[5:7]
        book.require(j=='J'+p[1:]and p.startswith('P')and j in pads and j!='J3.4',key)
        book.require(v[7]==pads[j]or (v[7]=='NC'and pads[j].startswith('isolated-')),key)
        edges.append((p,'YT1.'+j))
    book.require(len(edges)==21,'YT1 housings and copper')
    return edges,leads


def sources():
    raw=book.read(book.W/'Cabinet/Links.csv')
    retained=[(p,q)for p,q in raw if not p.startswith(EXCLUDE)and not q.startswith(EXCLUDE)]
    book.require(len(retained)+6==len(raw),'expected retired splices')
    retained=[(a,b)for a,b in retained if not a.startswith(('FU','FM'))]
    new,_=board_links()
    caution=dict(book.read(book.W/'Cabinet/Unused.csv'))
    for i in (3,4):
        k='MT1.'+str(i)
        book.require(k in caution,k)
        caution[k]=f'保留 ET-{i} 至 P1.{i}，J1.{i} 仅为孤立焊盘，禁止并线。'+(
                   '许可后此针可能带电。'if i==3 else'')
    for i in (1,2,5,6,7,8):
        k='MT2.'+str(i)
        book.require(k in caution,k)
        caution[k]='T2 此针单独绝缘。'+('许可后此针可能带电。'if i in (1,5)else'')
    caution['P3.4']='四位线壳第 4 腔空置，无端子、无芯线。'
    caution['YT1.J3.4']='板端备用孤立焊盘，P3.4 不装端子。'
    return retained+new,caution


def records(*,verify=True):
    if verify:validate()
    lines=book.read(B/'Lines.csv')
    stock=book.index(book.read(B/'Cut.csv'))
    labels=book.read(B/'TagData.csv')
    links=book.read(B/'Links.csv')
    blanks=dict(book.read(B/'Unused.csv'))
    expected,notes=sources()
    book.require(blanks==notes and expected==list(map(tuple,links)),'Q26 links and unoccupied contacts')
    book.require(len(lines)==len(book.index(lines))==276 and len(stock)==140,'line count')
    book.require(Counter(r[1]for r in lines)==dict(IN=59,CP=165,AIR=37,PE=15),'domain')
    tags=[]
    members=defaultdict(set)
    _,leads=board_links()
    for r in lines:
        k,f,a,b,item,length,style,color,mark,duct,note,alias,caution=r
        book.require(not a.startswith(EXCLUDE)and not b.startswith(EXCLUDE),k)
        if k in leads:
            lead=leads[k]
            book.require((a,b,item,mark)==(lead[2],lead[5],lead[1],lead[3])and length=='首件配作',k)
        if item in stock:
            c=stock[item]
            book.require(style==c[7] and (length==c[6]if f!='PE'else length=='现场'),k+' length')
            members[item].add(k)
        elif f=='IN':
            book.require(item==k and length.isdecimal()and style=='盒内',k)
        else:book.require(item=='实配'and f in ('PE','AIR'),k)
        if f=='AIR'and k.startswith('EX'):continue
        for p,q in ((a,b),(b,a)):tags.append(('P'if f=='AIR'else'PE'if f=='PE'else'E',k,alias,p,q))
    book.require(len(tags)==536 and Counter(tags)==Counter(map(tuple,labels)),'Q26 labels')
    book.require(members.keys()==stock.keys(),'Q26 stock coverage')
    handoff=book.read(J/'M8.csv')
    live=book.index(lines)
    book.require({a[0]for a in handoff}==set('12345678')and len(handoff)==8,'M8 map')
    for r in handoff:
        pin=r[0]
        book.require(set(live[r[3]][2:4])=={r[4],'MT.'+pin},'M8 '+pin)
        book.require(live['ET-'+pin][8]==r[1]and r[8]=='J1.'+pin,'ET '+pin)
    return lines,stock,members,links,blanks,handoff


def query(key,*,family=None,direct=False,source=None):
    term=key.strip().upper()
    if not term:raise ValueError('请输入明确的端点、线号或下料号')
    if family not in (None,'IN','CP','AIR','PE'):raise ValueError('未知介质')
    lines,stock,members,jumps,cautions,handoff=records()if source is None else source

    def same(x):
        return (x.upper()==term or x.upper().startswith(term+'.')or
                bool(re.fullmatch(r'X51\.\d\d',term)and x.upper()in(term+'I',term+'F')))
    mates={p for p,q in jumps if q.startswith('YT1.')and p.startswith('P')and same(q)}
    hits=[r for r in lines if (not family or r[1]==family)and
          (any(same(r[i])for i in (0,2,3,4,11))or r[2]in mates or r[3]in mates)]
    unused={k:v for k,v in cautions.items()if same(k.split(' / ')[0])}if family not in ('AIR','PE')else{}
    if not hits and not unused:raise ValueError('Q26 未找到端点、线号或下料号 '+term)
    routes,links=(hits,[])if direct else book.net(lines,jumps,hits)
    terminals={v for r in routes if r[1]in ('CP','IN')for v in r[2:4]}
    unused.update({k:v for k,v in cautions.items()if k.split(' / ')[0]in terminals})
    chosen={r[4]for r in routes}
    cuts=[dict(id=k,from_end=c[1],to_end=c[2],cores_or_count=c[3],spec=c[4],
               reserve_mm=c[5],mm=c[6],form=c[7],source=c[8],note=c[9],caution=c[10],
               members=sorted(members[k]))for k,c in stock.items()if k in chosen]
    local=[dict(id=r[0],mm=r[5],wire=r[7],source='Build/Lines.csv')for r in routes if r[1]=='IN']
    pairs=[]
    for r in handoff:
        pin=r[0]
        names={q+'.'+pin for q in ('MT','MT1','MT2')}
        if not names.intersection(set(unused)|terminals):continue
        pairs.append(dict(pin=pin,master=r[3],terminal=r[4],purpose=r[7],T1='ET-'+pin,
              board='YT1.'+r[8],net=r[9],also=r[10],T2=r[11]))
    return dict(source='Q26.1',query=key,found=[r[0]for r in hits],links=links,unused=unused,
        routes=list(map(terminal,routes)),cut_references=cuts,in_box=local,cross_face=pairs,
        boundary=BOUNDARY,offline=True,order=False,motion=False)
