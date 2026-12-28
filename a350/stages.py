"""C6 workstation finder. Standard library only. Never accesses a serial port."""
import csv,hashlib,io,json,re
from collections import defaultdict
from pathlib import Path
from .screw import verify,image
from .spec import ROOT
STORE=ROOT/'assembly'/'Drive'/'Stages'
SCOPE='Drive C6 / DR1 名义工序。按工位独立支承、断能并卸压。供方认可图、扭矩、实配和动态检验另行确认。'
def require(test,msg):
    if not test:raise ValueError('装配卡 | '+msg)
def select(r,*fields):return {k:r[k]for k in fields}
FILES='Cards Details Operations Bags Fasteners Stages Access Rests Trial Shift Clearance Separation Callouts Fixtures RouteEnds'.split()
def load(folder):
    manifest=json.loads((folder/'Checks.json').read_bytes())
    required={k+'.csv'for k in FILES}
    src={'Screws/'+k+'.csv'for k in ('Bags','Places','Hits')}
    require(set(manifest['inputs'])==required and set(manifest['sources'])==src,'资料表不全，核对同版文件')
    ret={}
    for name in src|required:
        local=name in required
        data=((folder if local else folder.parent)/name).read_bytes()
        digest=manifest['inputs' if local else 'sources'][name]
        require(hashlib.sha256(data).hexdigest()==digest,name+' 与本版索引不符，请恢复成套文件')
        if local:ret[name[:-4]]=list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'),newline='')))
    return ret
def index(db,name,key,n):
    a=db[name];d={r[key].upper():r for r in a}
    require(len(a)==len(d)==n and ''not in d,name+' 条数或主键不符')
    return d
class Stages:
    def __init__(self,db=None):
        if db is None:db=load(STORE)
        self.card=index(db,'Cards','卡号',34);self.op=index(db,'Operations','工序',114)
        self.details=index(db,'Details','详图',10)
        self.bag=index(db,'Bags','袋号',111);self.place=index(db,'Fasteners','位号',519)
        self.body=index(db,'Stages','STEP',2054)
        self.contacts=defaultdict(list);self.bybody=defaultdict(set)
        self.motion=defaultdict(list);self.gauge={};self.bolt=defaultdict(list)
        self.up={};self.members=defaultdict(list);self.qr={};self.anchor=defaultdict(set)
        require(len(set(self.card)|set(self.op)|set(self.bag)|set(self.place)|set(self.body))==2832,'检索号冲突')
        for k,r in self.body.items():
            w=r['工序'];require(w in self.op and self.op[w]['卡号']==r['卡号'],'零件工序不符')
            self.members[w].append(r['STEP'])
        joined=set();takes=set()
        for i,(k,r)in enumerate(self.op.items(),1):
            require(int(r['序号'])==i and r['卡号']in self.card and len(self.members[k])==int(r['新增实体']),'工步号或实体数不符')
            self.up[k]=set()
            for z in r['前序'].split():
                require(z in self.up and z!=k and z not in joined and self.op[z]['移交']==k,'前序重复或缺失')
                joined.add(z);self.up[k].update(self.up[z]|{z})
            require(sum(len(self.members[z]) for z in self.up[k]|{k})==int(r['合并后实体']),'工序合并错误')
            for b in r['袋号'].split():
                require(b in self.bag and b not in takes and self.bag[b]['工序']==k,'领用次序错误')
                takes.add(b)
        require(self.up['END']==joined==set(self.op)-{'END'} and takes==set(self.bag),'移交数据不完整')
        for k,r in self.card.items():
            require([s for s,w in self.op.items()if w['卡号']==k]==r['工序'].split(),'卡片工序不一致')
        for k,r in self.details.items():
            require(set(r['关联卡'].split())<=self.card.keys()and set(r['工序'].split())<=self.op.keys()and int(r['场景'])==int(k[1:])+3,'详图或工序不符')
        for k,r in self.place.items():
            tag=r['工序'];b=r['袋号']
            require(b in self.bag and self.bag[b]['工序']==tag and r['条件']==self.bag[b]['条件'],'螺钉袋或条件错误')
            member=self.body[r['STEP'].upper()]
            require(member['工序']==tag and member['位号']==r['位号'] and member['袋号']==b,'螺钉实例不匹配')
            for f in ['入口件STEP','接收件STEP']:
                name=r[f].upper()
                require(self.body[name]['工序']in self.up[tag]|{tag},'工序缺件')
                self.anchor[name].add(k)
            self.bolt[b].append(k)
        for k,r in self.bag.items():
            require(len(self.bolt[k])==int(r['数量'])and {z.upper()for z in r['螺钉位号'].split()}==set(self.bolt[k]),'袋内孔位错误')
            require(verify(self.bag,r['二维码'])==k,'袋签与袋号不符')
            self.qr[r['二维码']]=k
        require(len(db['Access'])==654,'退让表不全')
        for r in db['Access']:
            key=r['位号'].upper();body=r['占道件'].upper()
            require(r['工序']==self.place[key]['工序']and self.body[body]['工序']==r['隶属工序'],'挡件工序错误')
            self.contacts[key].append(select(r,'形体','占道件','分类','处理','隶属工序','隶属页'))
            self.bybody[body].add(key)
        probes=db['Clearance']
        require(len(probes)==len({(r['位号'],r['探针'])for r in probes})==60,'临时直段表不完整')
        for r in probes:
            require(r['探针']in ('tool','head','gauge')and not r['占道物']and float(r['线至探针_mm'])>0,'临时直段占道')
            if r['探针']=='gauge':
                self.gauge[r['位号'].upper()]=select(r,'加大圆柱直径','加大圆柱行程','最近路径','线至探针_mm')
        for r in db['Shift']:
            key=r['位号'].upper()
            self.motion[key].append(r['暂放物'])
        for k,r in self.place.items():
            c=self.contacts.get(k,[])
            require(len(c)==int(r['终态占道数'])and int(r['暂让数'])==len(self.motion.get(k,[])),'遮挡数不符')
            if self.motion.get(k):
                require(k in self.gauge and sorted(self.motion[k])==sorted(t['占道件']for t in c if t['分类']=='PARK'),'暂放物不符')
        require(len(self.qr)==111,'袋签条数不符')
        require(len(self.gauge)==20 and len(self.motion)==10,'暂放状态不全')

    def lookup(self,value):
        if value is None:return '总览',''
        s=value.strip().upper()
        if s.startswith('A350/'):return '袋号',verify(self.bag,value.strip())
        if s.startswith('OP-'):
            s=s[3:]
            require(s in self.op,'工序号不符')
        if re.fullmatch('O?[0-9]{1,2}',s):s=f"O{int(s.lstrip('O')):02}"
        for kind,d in [('详图',self.details),('卡号',self.card),('工序',self.op),('袋号',self.bag),('位号',self.place),('STEP',self.body)]:
            if s in d:return kind,s
        raise ValueError('未找到 Drive C6 装配项，试用 O27、FA、S110、CP02-7、04/C88 或完整袋签')
    def summary(self,k):
        return select(self.op[k],'序号','卡号','工序','名称')
    def station(self,k):
        w=self.op[k];b=w['袋号'].split()
        return {**self.summary(k),'前序':[self.summary(t)for t in w['前序'].split()],
            '操作':w['操作'],'核对':w['核对'],'待快换认可图':w['待快换认可图'].split(),
            '领用':[select(self.bag[u],'袋号','规格','数量','工具','配件','袋图页','条件')for u in b],
            '移交':[self.summary(t)for t in w['移交'].split()]}
    def screw(self,k):
        r=self.place[k]
        obj=select(r,'位号','袋号','规格','工具','配件','条件','STEP','入口件STEP','接收件STEP','随钉件STEP')
        if k in self.contacts:obj['终态占道']=self.contacts[k]
        if k in self.gauge:
            arm=r['工序']in ('LK','LQ')
            obj['临时摆放']={'穿线页':'H09'if arm else'H08',
                '参考直段':'K26 沿 +u 直出 80 mm，复位后正式直段 10 mm'if arm else'台下从 Z = −126 直下 130 mm',
                '限制':'只核算直段。保持自由端另行承托，禁止加到切长。','让开':sorted(set(self.motion.get(k,[]))),
                **self.gauge[k]}
        return obj
    def query(self,value=None,parts=False):
        typ,k=self.lookup(value);obj={'适用':SCOPE}
        if typ=='总览':
            return {**obj,'装配卡':len(self.card),'工序':len(self.op),'螺钉袋':len(self.bag),'孔位':len(self.place),'模型实体':len(self.body),
                '例子':['O27','FA','OP-F5','S110','CP02-7','H-D1-2','04/C88','--image bag.png'],
                '目录':[select(a,'卡号','作业','工序')for a in self.card.values()],'局部详图':list(self.details.values())}
        if typ=='详图':
            t=self.details[k]
            return {**obj,'装配册':'assembly/Drive/Stages/A350-Drive-Stages.pdf#page='+str(int(k[1:])),
                 '局部详图':t,'相关工序':[self.summary(s)for s in t['工序'].split()]}
        if typ=='卡号':
            card=k;ops=self.card[k]['工序'].split()
        else:
            w=k if typ=='工序'else {'袋号':self.bag,'位号':self.place,'STEP':self.body}[typ][k]['工序']
            card=self.op[w]['卡号'];ops=[w]
        obj.update({'装配册':'assembly/Drive/Stages/A350-Drive-Stages.pdf#page='+str(int(card[1:])),
            '卡片':self.card[card],'局部详图':[i for i in self.details.values()if card in i['关联卡'].split()],
            '工序说明':[self.station(t)for t in ops]})
        if parts:obj['实体']={t:self.members[t]for t in ops}
        if typ=='STEP':
            item=self.body[k];obj['实体记录']=item
            if self.anchor.get(k):obj['关联螺钉']=sorted(self.place[t]['位号']for t in self.anchor[k])
            if self.bybody.get(k):obj['成机后挡住']=sorted(self.place[t]['位号']for t in self.bybody[k])
            if item['位号']:typ,k='位号',item['位号'].upper()
        if typ=='位号':obj['螺钉']=self.screw(k);obj['领料明细']=self.bag[self.place[k]['袋号']]
        if typ=='袋号':obj['领料明细']=self.bag[k];obj['全部位号']=[self.screw(t)for t in self.bolt[k]]
        return obj

def command(cmd):
    sub=cmd.add_parser('stage',help='离线查 C6 装配卡、前后工序、孔位、零件与临时线位')
    opts=sub.add_mutually_exclusive_group()
    opts.add_argument('key',nargs='?',help='O27、FA、S110、H-D1-2、04/C88 或完整袋签')
    opts.add_argument('--image',type=Path,help='本地裁好的单个袋签二维码图片')
    sub.add_argument('--parts',action='store_true',help='列出本工序新增的 STEP 实体')
def run(a):
    val=image(a.image)if a.image is not None else a.key
    require(val or not a.parts,'列零件时请指定装配卡或工序')
    return Stages().query(val,a.parts)
