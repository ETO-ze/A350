"""Join tree for a single Drive C6 workcell. Angles are the archived STEP pose.
The order tests 75 mm bit and axial screw-head corridors only. A corridor
occupied outside the active subassembly will not be present at fastening.
The exceptions are explicit and identified by both body and screw.
"""
from dataclasses import dataclass,field
from collections import Counter,defaultdict
import csv,json,hashlib,re
from pathlib import Path
from a350.spec import ROOT
from .station_steps import CARDS

ST=ROOT/'assembly'
DR=ST/'Drive'
SC=DR/'Screws'
OUT=DR/'Stages'
TMP=ROOT/'build'/'stages'
def read(path):
    with path.open(encoding='utf-8-sig')as f:return list(csv.reader(f))[1:]
def write(name,fields,rows):
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([fields.split(),*rows])
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def ns(k):return re.split('([0-9]+)',k)
def step_id(k):return k.split('_',1)[0]
def name(k):return step_id(k.split('/',1)[1]).removeprefix('Patch-')
def words(s):return []if s=='-'else s.split()

@dataclass
class Work:
    key:str
    needs:list
    bags:list
    title:str
    notes:str
    check:str
    card:int
    index:int
    upstream:set=field(default_factory=set)
    new:list=field(default_factory=list)
    current:set=field(default_factory=set)
    stops:list=field(default_factory=list)
    hold:list=field(default_factory=list)
    bolts:list=field(default_factory=list)

class Plan:
    def __init__(self):
        original=read(ST/'arm-steps.csv')+read(ST/'panel-steps.csv')
        self.old={r[0][3:]:r for r in original}
        self.bags={v[0]:v for v in read(SC/'Bags.csv')}
        self.screws={v[19]:v for v in read(SC/'Places.csv')}
        self.hits=read(SC/'Hits.csv')
        self.pages={};self.cards=defaultdict(list)
        self.bybag={};self.byref={};self.steps={};self.assigned={}
        self.links=defaultdict(list)
        for line in CARDS.splitlines():
            if not line:continue
            if line[0]=='#':
                label,refs,special=[s.strip() for s in line[1:].split('|')]
                no,title=label.split(' ',1);pg=int(no)
                assert pg==len(self.pages)+1
                self.pages[pg]=(title,refs.split(),special)
                continue
            k,prev,bags,*vals=line.split('|')
            if not vals:
                r=self.old[k]
                vals=[r[1],r[5],r[6]]
            w=Work(k,words(prev),[f'S{int(t):03d}'for t in words(bags)],*vals,pg,len(self.steps)+1)
            assert k not in self.steps
            for h in w.needs:
                assert h in self.steps
                w.upstream.update(self.steps[h].upstream|{h})
                self.links[h].append(k)
            for b in w.bags:
                assert b in self.bags and b not in self.bybag
                self.bybag[b]=k
                if '认可图'in self.bags[b][12]:w.hold.append(b)
            self.steps[k]=w
            self.cards[pg].append(w)
        assert set(self.bags)==set(self.bybag) and len(self.bybag)==111
        assert len(self.screws)==519 and len(self.steps)==114 and len(self.pages)==34
        assert self.steps['END'].upstream==set(self.steps)-{'END'}
        # A free assembly cannot be in two places. Each output is consumed once.
        assert set(self.links)==set(self.steps)-{'END'} and all(len(t)==1 for t in self.links.values())
        for k,r in self.screws.items():
            self.steps[self.bybag[r[0]]].bolts.append(k)
            assert r[3]not in self.byref
            self.byref[r[3]]=self.bybag[r[0]]
        assert all(sum(int(self.bags[b][9])for b in w.bags)==len(w.bolts)for w in self.steps.values())
        self.arm={n:k for k,r in self.old.items()if k[0]!='E'for n in r[3].split()}
        self.box={n:k for k,r in self.old.items()if k[0]=='E'for n in r[3].split()}

    def subject(self,k):
        if k in self.screws:return self.bybag[self.screws[k][0]]
        group=int(k[:2]);body=k[3:];n=name(k)
        if group==1:
            if body.startswith(('USB_CLEARANCE','SM_CLEARANCE','IO_UNUSED')):return 'V8'
            if n.startswith(('Mark33','Mark23')):return 'N2'
            if n in ('K17-1','K18-1','K18-2'):return 'YL'
            if n=='K24':return 'LK'
            if n=='K26':return 'LQ'
            if n=='M8-cable-main':return 'LM'
            if n=='P03':return 'UT'
            if n.startswith(('T13-','hook-')):return 'G3'
            if n.startswith(('V07-','V08-','V09','V10')):return 'V8'
            if n=='Q61':return 'Q1'
            if n.startswith(('Q62','Q63','QN3','QS-LS')):return 'Q2'
            if n in ('PB2L','PB3'):return 'CH'
            if n in ('ID13','ID16'):return 'CT'
            if n in ('PB1','C61')or n.startswith('P14-'):return 'CL'
            if n=='C62'or n.startswith(('PN3-','C63-')):return 'CG'
            return self.arm[n]
        if group==2:
            if n in ('V1','V2'):return 'V8'
            if n in ('QSL7','QSL8'):return 'Q2'
            if n in ('ET','DSC','DSO'):return 'G5'
            return 'HP'
        if group==3:
            if n=='W30-F'or re.match('T[0-9]',n):return 'FT'
            if n.startswith('CP'):return 'FS0'if n.endswith('post')else ('FD'if n.startswith('CP01')else 'FA')
            if n.startswith('Through-V'):return 'V8'
            if n.startswith(('G-','Through-')):return 'HP'
            return 'FS0'
        if group==4:
            if body.startswith('Patch-'):
                if n in self.box:return self.box[n]
                if n.startswith(('S2-','FIO-')):return 'E5'
                if n.startswith('Tie-'):return 'E1'
                if re.match('^(?:[HPYISC][0-9]{2}|Plug-)',n):return 'E6'
                raise ValueError(k)
            if n=='CP01'or re.fullmatch('CR[1-6]',n):return 'PR'
            if re.fullmatch('C[89][0-9]',n):return 'PD'
            if n.startswith('CA3-')or n in ('DSR','RD'):return 'PF'
            if n.startswith('CR7-'):return 'PE'
            if n=='R01-V':return 'E2'
            return 'PN'
        if group==5:
            if n.startswith(('PS','CA4','CA7','CP02')):return 'AB'
            if n.startswith(('PLUG-','PORT-')):return 'AV'
            if n.startswith(('CA1','MAN')):return 'AM'
            if n.startswith('V'):return 'AV'
            if n.startswith(('CA2','EJ')):return 'AJ'
            if n.startswith('FL'):return 'AF'if n.endswith('-B')else 'AT'
            if n=='TE':return 'FN'
            if n.startswith(('T','CA5','CA6')):return 'AT'
            if n.startswith('CA3'):return 'AC'
            raise ValueError(k)
        if group==6:return 'FI'
        if group==7:return 'FC'
        if group==8:
            if n.startswith(('Guide-P0','H-P0')):return 'HP0'
            if n.startswith(('Guide-D','H-D')):return 'HD'
            if n.startswith(('Guide-V','H-V')):return 'HV'
            if n.startswith(('J-V','V1-','V2-')):return 'HJ'
            if n in ('LDR-24','CAM-USB'):return 'V8'
            return 'HP'
        if group in (9,10,12,13):return 'HP'
        if group==11:
            if n=='K17Y':return 'YL'
            if n=='P0-C01-A':return 'HP'
            return 'YA'
        if group==14:return 'YS'if n=='K19Y'else 'YB'
        if group==15:return 'YB'
        if group==16:return 'YC'
        if group==17:return 'L2'if n=='K16Y'else 'YE'
        raise ValueError(k)

    def schedule(self,names):
        assert len(names)==len(set(names))==2054 and set(self.screws)<=set(names)
        for k in names:
            tag=self.subject(k)
            self.assigned[k]=tag
            self.steps[tag].new.append(k)
        for w in self.steps.values():
            members=set(w.new)
            for pre in w.needs:
                assert members.isdisjoint(self.steps[pre].current)
                members.update(self.steps[pre].current)
            w.current=members
            assert set(w.bolts)<=w.current
        assert set(names)==self.steps['END'].current
        return self

def load():
    import numpy as np
    with np.load(ROOT/'build'/'screws'/'c6-station.npz',allow_pickle=False)as a:
        assert str(a['step'])==json.loads((DR/'Readback.json').read_bytes())['step_sha256']
        return Plan().schedule(a['names'].tolist())

if __name__=='__main__':
    p=load()
    print(len(p.steps),len(p.assigned))
    for w in p.steps.values():
        group=Counter(body for bolt,_,body,_ in p.hits if bolt in w.bolts and body in w.current)
        if group:print(w.key,group)
