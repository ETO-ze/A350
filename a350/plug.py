"""Offline A350 Drive pin location, terminal hand-off and cutting references.

All XY pairs are in millimetres. Input board coordinates have +Y up and
are transformed to the installed open-tray view before a housing is turned.
These drawings do not define a terminal's key orientation or crimp settings.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
from .linebook import ROOT, read, index, require, drive_records
from pathlib import Path
import re, math

DR=ROOT/'assembly'/'Drive'
OUT=DR/'Pins'
BUNDLES=[['H01'],['H02','H03'],['P01','P02'],['P03','P04'],['C01','C02'],['S01','S02'],
         ['I01','I02'],['I03','I04'],['I05','I06'],['I07','I08'],['Y01','Y02'],['Y03','Y04']]
CARDS={k:i for i,p in enumerate(BUNDLES,4)for k in p}
# JST catalogues SH p2, PH p2 and XH p3. AWG numbers are reversed in size.
LIMITS={
    'SSH-003T-P0.2-H':('SH',28,32,.40,.80),
    'SPH-004T-P0.5S':('PH',28,32,.50,.90),
    'SPH-002T-P0.5S':('PH',24,30,.80,1.50),
    'SXH-001T-P0.6':('XH',22,28,.90,1.90),
}
TARGET={28:(.70,.75),24:(1.05,1.14)}
PAGES=[
    ('桥线与板间通信',['H01-','H02-','H03-','P04-']),
    ('板端供电与开关',['P01-','P02-','P03-','S01-','S02-','Y01-','Y02-','Y03-','Y04-']),
    ('板端传感输入',[f'I{i:02}-'for i in range(1,9)]),
    ('关节独立供回线',['AX-']),('两条 CAN',['CN-']),('电机侧直流',['DC-']),
    ('入座与控制电源',['DI-','LV-']),('光源、相机与工具侧',['LT-','TC-']),
    ('气动侧电缆',['SA']),('柜侧输出与输入',[f'TX-{i:02}'for i in range(1,19)]),
    ('柜侧传感与腕部',[f'TX-{i:02}'for i in range(19,37)]),('阀、许可与工具信号',['VL-']),
    ('保护联结接口',['EQ-']),('气源、阀后与反馈',['AA','AE','AP','AV']),('腕部、工具和排气口',['AH','AT','EX'])]
def leaf(k):
    p,=[j for j,(_,prefixes)in enumerate(PAGES,19)if k.startswith(tuple(prefixes))]
    return p
def rowno(k):return 17 if k=='X41'or k.startswith('X41.')else 16
def ns(v):return round(float(v),5)
def xy(m,x,y):
    return tuple(ns(m[i]*x+m[i+1]*y+m[i+3])for i in (0,4))
def direction(p):
    dx=ns(p[-1][0]-p[0][0]);dy=ns(p[-1][1]-p[0][1])
    require((dx==0) != (dy==0),'non-axial connector')
    return '右' if dx>0 else '左' if dx<0 else '上' if dy>0 else '下'

@dataclass(frozen=True)
class Pad:
    socket:str
    pin:int
    net:str
    board:tuple
    tray:tuple
    lead:str
    hue:str
    @property
    def name(self):return self.socket+'.'+str(self.pin)

@dataclass(frozen=True)
class Header:
    socket:str
    cable:str
    mpn:str
    housing:str
    contact:str
    awg:int
    family:str
    pitch:float
    center:tuple
    dims:tuple
    pads:tuple
    @property
    def order(self):return direction([p.tray for p in self.pads])
    @property
    def face(self):
        # Rotate the loose housing around installed +Y, keeping its +Y edge at the top.
        if not self.contact:return None
        return direction([(-p.tray[0],p.tray[1])for p in self.pads])
    def details(self):
        return dict(socket=self.socket,cable=self.cable,page=CARDS[self.cable],header=self.mpn,
            housing=self.housing or None,contact=self.contact or None,awg=self.awg,pitch_mm=self.pitch,
            pads_towards=self.order,entry_towards=self.order if self.contact else None,mating_towards=self.face,
            pads=[dict(id=p.name,net=p.net,lead=p.lead,color=p.hue,local_pad_xy=p.board,tray_pad_xy=p.tray)for p in self.pads])
def descriptors(root,local,aliases,cables,matrices):
    h=root/'hardware';pl={};pads={};body={};anchors=[]
    for b,tab in [('S2','Pads'),('FIO','Pin-Net')]:
        mounts=index(read(h/b/'Assembly'/'Placement.csv'))
        shapes=index(read(h/b/'Mechanical'/'Envelope.csv'))
        for r in read(h/b/'Documents'/(tab+'.csv')):
            n,k,net,x,y=r[:5]
            if not re.fullmatch('J[0-9]+',n)or not k.isnumeric():continue
            socket=b+'.'+n
            if b=='S2' and r[8]=='HOLD':
                anchors.append(socket+'.'+k)
                continue
            p=ns(x),ns(float(y)if b=='S2'else 99-float(y))
            t=socket+'.'+k
            require(t not in pads,t)
            pads[t]=net,p,xy(matrices[b],*p)
            pl[socket]=mounts[n]
            body[socket]=shapes[n]
    require({k for k in anchors if k.startswith(('S2.J7.','S2.J9.'))}==
            {'S2.J7.4','S2.J7.5','S2.J9.7','S2.J9.8'},'SH mounting tabs')
    mates={r[1]:r for r in read(root/'wiring'/'Mates.csv')}
    bom={r[0]:int(r[2])for r in read(root/'wiring'/'Harness-BOM.csv')if r[-1]=='件'}
    used=Counter();groups=defaultdict(list);cable_map={}
    for k,_,a,net,c,awg,d,_,b,other,*rest in local.values():
        line=aliases.get(k,k)
        for pt,signal in [(a,net),(b,other)]:
            if not pt.startswith(('S2.','FIO.')):continue
            n,number=pt.rsplit('.',1)
            actual,u,v=pads[pt]
            require(actual==signal,pt+' network')
            groups[n].append(Pad(n,int(number),actual,u,v,line,c))
            require(cable_map.setdefault(n,k[:3])==k[:3],pt+' bundle')
            if n in mates:require((int(awg),ns(d))==(int(mates[n][5]),ns(mates[n][6])),pt+' insulation')
    result={}
    for n,points in groups.items():
        p=tuple(sorted(points,key=lambda x:x.pin))
        b=n.split('.')[0];k=cable_map[n];w=cables[k]
        a=pl[n];s=body[n]
        require(a[7]==s[8]=='Top'and a[4] and p[0].pin==1 and p[0].board==(ns(a[11]),ns(a[12])) and p[0].net==a[13],n)
        require([j.pin for j in p]==list(range(1,int(w[4])+1))and
                {z.name for z in p}=={z for z in pads if z.startswith(n+'.')},n+' pad count')
        center=xy(matrices[b],ns(s[1]),ns(s[2]))
        dims=(ns(s[4]),ns(s[3])) if b=='S2'else(ns(s[3]),ns(s[4]))
        awg=int(w[5]);housing=term='';family='KF'
        if n in mates:
            ck,_,housing,term,qty,aw,od,x,y=mates[n]
            require(term in LIMITS,n+' not a listed crimp contact '+term)
            family,small,large,mind,maxd=LIMITS[term]
            lo,hi=TARGET[awg]
            require(ck==k and len(p)==int(qty)and awg==int(aw)and small<=awg<=large,n+' contact')
            require(mind<=lo<=hi<=maxd and hi==ns(od)==ns(w[6]),n+' OD')
            require(center==(ns(x),ns(y)),n+' housing')
            require((family,housing,term)=={
                'SH':('SH',f'SHR-{len(p):02}V-S','SSH-003T-P0.2-H'),
                'PH':('PH',f'PHR-{len(p)}','SPH-004T-P0.5S' if k=='H01' else 'SPH-002T-P0.5S'),
                'XH':('XH',f'XHP-{len(p)}','SXH-001T-P0.6')}[family],n+' series')
            require({'PH':f'B{len(p)}B-PH-', 'SH':f'BM{len(p):02}B-SRSS-', 'XH':f'B{len(p)}B-XH-'}[family]in a[4],n+' header')
            used[housing]+=1;used[term]+=len(p)
        else:require(a[4]==f'KF350-3.5-{len(p)}P'and w[3]=='KF350',n)
        pitch={'PH':2.,'SH':1.,'XH':2.5,'KF':3.5}[family]
        d=[(ns(q.tray[0]-t.tray[0]),ns(q.tray[1]-t.tray[1]))for t,q in zip(p,p[1:])]
        require(len(set(d))==1 and math.hypot(*d[0])==pitch and all(
            abs(z.tray[i]-center[i])<=dims[i]/2+(.32501 if family=='SH' and d[0][i]==0 else .001)
            for z in p for i in range(2)),n+' pitch')
        result[n]=Header(n,k,a[4],housing,term,awg,family,pitch,center,dims,p)
    for board in ('S2','FIO'):
        spec=read(h/board/'Documents'/'Connector-Pinout.csv')
        checked=set()
        for line in spec:
            socket=board+'.'+line[0]
            if socket not in result:continue
            key=socket+'.'+line[3]
            if board=='S2' and line[6]=='固定':
                require(key in anchors,key+' anchor')
                continue
            item=result[socket]
            current={p.name:p for p in item.pads}
            require(key in current and key not in checked,key+' pinout')
            pin=current[key]
            if board=='S2':
                order=direction([p.board for p in item.pads])
                require(line[5]==pin.net and line[2]=={'右':'自左向右','下':'自上而下'}[order],key+' face')
            else:
                require(line[4]==pin.net and line[1]==item.mpn and tuple(map(ns,line[5:7]))==item.pads[0].board,key+' pin 1')
            checked.add(key)
        require(checked=={p.name for o in result.values()if o.socket.startswith(board+'.')for p in o.pads},board+' coverage')
    require(len(result)==26 and len(mates)==21 and len(set(cable_map.values()))==23,'installed headers')
    require(used==bom and sum(used[t]for t in LIMITS)==65 and sum(len(t.pads)for t in result.values())==77,'terminal count')
    return result

class Kit:
    def __init__(self,root=ROOT):
        w=root/'wiring';cp=w/'Cabinet';dr=root/'assembly'/'Drive'
        observed,_,members=drive_records(w)
        self.lines=index(read(dr/'Lines.csv'));self.cuts=index(read(dr/'Cut.csv'))
        self.members={k:[r[0] for r in self.lines.values()if r[4]==k]for k in self.cuts}
        self.local=index(read(w/'Conductors.csv'));self.cables=index(read(w/'Cables.csv'))
        self.tags={}
        labels=read(cp/'TagData.csv')
        for i,(a,b)in enumerate(zip(labels[::2],labels[1::2],strict=True)):
            k=a[1];l=self.lines[k]
            require(k not in self.tags and a[3:5]==l[2:4]and b==a[:3]+a[4:2:-1],k+' tag direction')
            self.tags[k]=f'{i//81+1}-{i%81//3+1:02}{"ABC"[i%3]}'
        require(len(self.tags)==265 and set(self.lines)-set(self.tags)=={f'EX{i}'for i in range(1,9)},'tag locations')
        self.alias={r[11]:r[0]for r in observed if r[11]}
        self.stock=index(read(dr/'Stock.csv'))
        self.reels=defaultdict(list)
        for ref,r in self.stock.items():
            for k in r[7].split():self.reels[k].append(ref)
        require(len(self.reels)==129 and len(self.stock)==25 and set(self.cuts)-set(self.reels)==
            set('EM SL7 SL8 ET DSC DSO D1 D2 CAM-USB LDR-24 ET2'.split()),'cut types')
        require({k for k,v in self.reels.items()if len(v)>1}=={f'48-{n}'for n in range(1,7)},'paired stock')
        record=index(read(dr/'CutRecord.csv'))
        require(list(record)==list(self.cuts),'cut order')
        for row in record.values():
            k,size,form,leads,qty=row[:5]
            require(self.cuts[k][6:8]==[size,form]and int(qty)==len(members[k])and
                    members[k]==set(leads.split())==set(self.members[k]),k+' cut sheet')
        self.rack=index(read(w/'Rack'/'Transforms.csv'))
        self.m={b:tuple(map(float,self.rack[b][4:]))for b in ('S2','FIO')}
        enc=index(read(root/'enclosure'/'Transforms.csv'))
        require(all(enc[k]==self.rack[k]for k in self.m)and
            self.m['S2']==(0,-1,0,-14.5,1,0,0,-49.5,0,0,1,14)and
            self.m['FIO']==(1,0,0,14.5,0,1,0,-49.5,0,0,1,14),'tray placement')
        self.headers=descriptors(root,self.local,self.alias,self.cables,self.m)
        self.ports={p.name:p for h in self.headers.values()for p in h.pads}
        self.groups={k:[n for n,h in self.headers.items()if h.cable==k]for k in CARDS}
        for k,t in self.cables.items():
            expect=[t[2]]+([t[8]] if k.startswith('H')else[])
            require(self.groups[k]==expect,k+' ends')
            for n in expect:
                for p in self.headers[n].pads:
                    l=self.lines[p.lead]
                    require(p.name in l[2:4]and p.lead==self.alias.get(k+'-'+str(p.pin),k+'-'+str(p.pin)),p.name+' line')
                    if not k.startswith('C'):require(l[5]==t[11]and l[6]=='盒内',k+' length')
        self.x51=index(read(cp/'X51.csv'))
        loc=index(read(cp/'Terminals.csv'))
        panel={r[1]:r for r in read(cp/'Panel-Items.csv')if r[0]=='CP01'}
        links=read(cp/'Links.csv')
        for k,(_,u,inner,a,outer,stock,mark,b,pe)in self.x51.items():
            part=panel[k]
            require([k+'I',k+'F']in links and ns((float(part[4])+float(part[5]))/2)==ns(u),k+' through')
            require(self.lines[pe][4]==stock and self.lines[outer][7]==mark,k+' sheath')
            for side,wire,far in [('I',inner,a),('F',outer,b)]:
                r=loc[k+side]
                require(r[1:3]==[wire,far]and ns(r[5])==ns(u)and set(self.lines[wire][2:4])=={k+side,far},k+side+' location')
        self.spare=dict(read(cp/'Unused.csv'))
        self.rail=index(read(w/'Terminals.csv'))
        self.tx={r[2]:r for r in self.lines.values()if r[0].startswith('TX-')}
        require(len(self.tx)==36 and len(self.x51)==16,'rail count')
        self.jumps={}
        for k,r in self.rail.items():
            require(self.rack[k][1]=='PT15'and[ns(self.rack[k][i])for i in [7,11]]==list(map(ns,r[6:8])),k+' pitch')
            require(self.lines[r[1]][2:4]==[r[2],k],k+' lead')
            if k in self.tx:
                t=self.tx[k];b=t[3]
                if b!=r[5]:
                    require(b.endswith('I') and b[:-1]in self.x51,k+' field hand-off')
                    bridge=self.x51[b[:-1]]
                    require(bridge[2:4]==[t[0],k]and bridge[7]==r[5],k+' final port')
                    self.jumps[k]=bridge
            else:require(k in self.spare and self.lines[r[1]][12]==self.spare[k],k+' spare')
        require(len(self.jumps)==8 and len(self.rail)==44,'rail branches')
        self.line_pages={r:leaf(r)for r in self.lines}
        self.cut_pages={r:34+i//20 for i,r in enumerate(self.cuts)}
        self.by_card={p.lead:h.cable for h in self.headers.values()for p in h.pads}
        require(len(self.by_card)==65,'unique leads')
        self.catalog=defaultdict(set)
        for name,row in self.lines.items():
            for k in [name,row[2],row[3],row[4],row[11]]:
                if k and k!='实配':
                    self.catalog[k].add(name)
                    parts=k.split('.')
                    for end in range(1,len(parts)):self.catalog['.'.join(parts[:end])].add(name)
                    if k.startswith('X51.'):self.catalog[k[:-1]].add(name)
            if name in self.by_card:self.catalog[self.by_card[name]].add(name)
        for k,v in self.reels.items():
            for j in v:
                rows=self.members[k]
                if k.startswith('48-'):
                    color={'LINE-24':'红','LINE-25':'黑'}[j]
                    rows=[r for r in rows if self.lines[r][7].endswith(color)]
                    require(len(rows)==1,k+' color')
                self.catalog[j].update(rows)
        for name,j in self.tags.items():self.catalog['TAG-'+j].add(name)
        for k in list(self.catalog):
            if k.upper()!=k:self.catalog[k.upper()].update(self.catalog.pop(k))
    def bridge(self,k):
        t=self.rail[k];out=self.tx.get(k);b=self.jumps.get(k)
        return dict(rail=k,inner=t[1],pin=t[2],net=t[3],outer=out[0]if out else None,
            goes_to=out[3]if out else None,crossover=b[0]if b else None,field=b[4]if b else None,
            device=t[5]if out else None,unused=self.spare.get(k),page=rowno(k))
    def find(self,key,role=None):
        term=key.strip().upper()
        wanted=self.catalog.get(term,set())
        hits=[k for k,r in self.lines.items()if k in wanted and (not role or r[1]==role)]
        if not hits:raise ValueError('查无线号或端口 '+term+'，板口请加 S2. 或 FIO. 前缀')
        cards={self.by_card[k]for k in hits if k in self.by_card}
        rails={x for k in hits for x in self.lines[k][2:4]if x in self.rail}
        bridge={k for k,r in self.x51.items()if {r[2],r[4],r[8]}&set(hits)}
        rails.update(k for k,t in self.jumps.items()if t[0]in bridge)
        bridge.update(t[0]for k,t in self.jumps.items()if k in rails)
        headers=[h for h in self.headers.values()if h.cable in cards or any(self.rail[k][2].startswith(h.socket+'.')for k in rails)]
        pages={CARDS[h.cable]for h in headers}|{self.line_pages[x]for x in hits}|{rowno(k)for k in rails}
        if bridge:pages.add(18)
        related=set()
        for k in rails:
            related.add(self.rail[k][1])
            if k in self.tx:related.add(self.tx[k][0])
        for k in bridge:related.update(self.x51[k][j]for j in (2,4))
        related.difference_update(hits)
        if role:related={k for k in related if self.lines[k][1]==role}
        pages.update(2 if h.socket.startswith('S2')else 3 for h in headers)
        if term in self.stock:pages.add(41)
        entries=[]
        for k in hits+sorted(related):
            r=self.lines[k];cp=self.cut_pages.get(r[4])
            pages.add(self.line_pages[k])
            if cp:pages.add(cp)
            entries.append(dict(id=k,domain=r[1],a=r[2],b=r[3],cut=r[4],length=r[5],form=r[6],color=r[7],
                original_mark=r[8],path=r[9],note=r[10],alias=r[11],reserved=r[12],
                tag=self.tags.get(k),wire_page=self.line_pages[k],cut_page=cp))
        media={('P'if self.lines[k][1]=='AIR'else'E')for k in hits}
        return dict(query=term,book='assembly/Drive/Pins/A350-Drive-Pins.pdf',pages=sorted(pages),
            default_page=(18 if term.startswith('X51') else rowno(term) if term in self.rail or term in ('X11','X12','X21','X22','X31','X41') else
                          41 if term in self.stock else 2 if term=='S2' else 3 if term=='FIO' else
                          min(CARDS[q]for q in cards)if cards else self.cut_pages[term]if term in self.cuts and term not in self.lines else
                          self.line_pages[hits[0]]),
            mixed_media=len(media)>1,leads=entries[:len(hits)],related=entries[len(hits):],headers=[h.details()for h in headers],
            through=[self.bridge(k)for k in self.rail if k in rails],
            x51=[dict(id=k,i=r[2],from_end=r[3],f=r[4],jacket=r[5],to_end=r[7],pe=r[8])for k,r in self.x51.items()if k in bridge],
            boundary='俯看开盖托盘，+Y 朝上。胶壳靠线端与板端同向，沿 +Y 轴翻转后查看对插面。方向为针号增加方向。端标按页-行列查柜版，左 A 右 B。气口 P、电端 E 分查。按下料号领一次，保护接口须独立核定。')
def command(commands):
    p=commands.add_parser('pin',help='Drive 板端针序、端子排、柜版线标及对应图册页码')
    p.add_argument('key',help='如 S2.J9、X41.01、X51.09F、H01、TX-20、TAG-1-01A、LINE-25')
    p.add_argument('--family',choices=['IN','CP','PE','AIR'],help='只查指定域')
    p.add_argument('--image',type=Path,help='另存查询结果的图页 PNG，使用新文件名')
    p.add_argument('--page',type=int,help='指定命中的一页，默认按板口、端子或下料号选图')
def run(a):
    result=Kit().find(a.key,a.family)
    if a.page is not None and not a.image:raise ValueError('--page 需配合 --image')
    if a.image:
        import fitz
        idx=result['default_page']if a.page is None else a.page
        path=a.image
        if idx not in result['pages']or path.suffix.lower()!='.png':raise ValueError('只支持命中的页和 .png 文件')
        with fitz.open(ROOT/result['book'])as pdf:
            data=pdf[idx-1].get_pixmap(dpi=170,alpha=False).tobytes('png')
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb')as f:f.write(data)
        result['image']=dict(page=idx,path=str(path))
    return result
