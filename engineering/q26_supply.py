"""One replenishment ledger for the two Q26 workstations and shared jigs.

Count purchases, not STEP solids. Keep the old Drive/C6 revision immutable.
A T13 pair is provisional. A gas spring and a complete jaw each count once.
"""
from decimal import Decimal as D
import csv,hashlib,json
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
SRC=ROOT/'procurement/Drive'
PATH=ROOT/'mechanical/Interface/Q26'
OUT=ROOT/'procurement/Q26'
S48=ROOT/'mechanical/Assist'
SH=ROOT/'assembly/Drive/Screws'
SELECTIONS=('Drive','S48','托架','量具')
DROP=('MAKE-M02','MAKE-M03','MAKE-T11','MAKE-T21','MAKE-D05','OEM-AS','TAIL-ET','SPLICE-T1')
OPT=('A11','A21','K11','K12')
RATING='按原厂等级、有效啮合、余深及扭矩复核'
HELP='替换肩部组件，旧图位置名称以 S48 专册和本版件号为准'
QDIR=PATH.relative_to(ROOT).as_posix()+'/'

def read(p):
    with Path(p).open(encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f))


def out(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        for r in rows:
            assert list(r)==w.fieldnames
            w.writerow(r)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def n(x):return int(x)if x==int(x)else float(x)


class Stock:
    def __init__(self):
        self.items={}
        self.change=[]
        self.bags=[]
        self.places=[]
        self.orig={r['SKU']:r for r in read(SRC/'Variants.csv')if D(r['C6'])}
        sources={r['SKU']:r['依据'] for r in read(SRC/'RFQ.csv')}
        assert len(self.orig)==451
        for k,r in self.orig.items():
            self.put(k,r['分类'],r['名称或规格'],r['单位'],n(D(r['C6'])),r['条件'],sources[k],note='沿用 C6 基线')
        for k in DROP:
            for mode in SELECTIONS[:2]:self.adjust(k,mode,-self.items[k][mode],'旧桥、滑板、开关、尾缆或压接中接停用')
        for k in OPT:self.adjust('MAKE-'+k,'S48',-1,HELP)

    def put(self,k,kind,name,unit,num,cond,src,modes=SELECTIONS[:2],note=''):
        assert k not in self.items and num>0,k
        if isinstance(src,Path):
            assert src.is_file()
            src=src.relative_to(ROOT).as_posix()
        self.items[k]={'SKU':k,'分类':kind,'名称或规格':name,'单位':unit,**{m:(num if m in modes else 0)for m in SELECTIONS},'条件':cond,'依据':src,'配套说明':note}

    def adjust(self,k,mode,diff,reason):
        if not diff:return
        row=self.items[k];old=row[mode];new=old+diff
        assert new>=0,(k,old,new)
        row[mode]=new
        self.change.append(dict(SKU=k,配置=mode,原数量=old,调整=diff,结果=new,原因=reason))
        if row['配套说明']=='沿用 C6 基线':row['配套说明']=reason

    def note(self,k,name,fn,src):
        assert src.is_file()
        row=self.items[k]
        if name:row['名称或规格']=name
        row['依据']=src.relative_to(ROOT).as_posix()
        row['配套说明']=fn

    def mech(self):
        for r in read(PATH/'Parts.csv')+read(PATH/'Low/Parts.csv'):
            k=r['code'];modes=('托架',)if k in ('Q26P','Q26S','Q26U')else SELECTIONS[:2]
            self.put('MAKE-'+k,'加工件',k+' '+r['description']+' · '+r['stock']+' · '+r['process'],'件',int(r['qty']),'按图试制',PATH/('Low'if k in ('Q26L','Q26M')else'STEP')/(k+'.step'),modes,r['detail'])
        self.note('OEM-QDP','QDP 双径销 Ø3×8 · C45，按实测配磨','根端与工作端分开控制，见 Q26 图册 11。',PATH/'Drawing/QDP.step')
        self.note('SHIM-T13',None,'暂按 0.35 每侧一片，确认钩指余量后才确定厚度。',PATH/'Station/Drive-Index.csv')
        self.note('ATI-M5-16','ISO 4762 M5×16 12.9 级 · Q26A 专用','8 颗与每孔配对。'+RATING,PATH/'RFQ/Return.csv')
        for k in ['ATI-M8M','ATI-M8T','ATI-CLOSURE','ATI-QC-M','ATI-QC-T']:
            self.note(k,None,'客户侧试配条件。Q26 外缘方案与订货号待供方回签。',PATH/'RFQ/Return.csv')
        self.note('OEM-D04',None,'随座对 Q26E 靶面。0.90 名义，按 Q26 图册 30 实试。',PATH/'A350-Q26.pdf')
        self.note('OEM-MH16',None,'按到货槽形试配两只 D-M9PV。包含两滑块。',PATH/'A350-Q26.pdf')
        self.put('ZP-N','末端','ZP-N 调节螺母 M5 对边 8 厚 4','件',4,'核随件',PATH/'Installation.csv',note='每吸盘两颗，若 ZP16 已含则计作随附。')
        self.put('Q26N','紧固件','M2 螺母 AF4 × 1.6','件',9,'试配',PATH/'Installation.csv',note='配四只板钉、两只压盖钉和三只定形壳钉。')
        self.put('ET-L','装配辅料','ET 开缝弹性管衬，长 9，内径 5.10 外径 6.00','件',1,'试配',PATH/'Installation.csv',note='软料，按护套受压重新选择。')
        for r in read(PATH/'Gauge/Parts.csv'):
            k=r['part']
            self.put('MAKE-'+k,'量检具',k+' '+r['description']+' · '+r['material'],'件',int(r['qty']),'按图试制',PATH/'Gauge'/(k+'.step'),('量具',),r['note'])
        self.put('MAKE-JG4','量检具','JG4 平端顶杆 POM-C','件',1,'复用优先',PATH.parent/'Dock/STEP/JG4.step',('量具',),'只用一件。原有 Dock 工装的顶杆可复用。')
        for r in read(S48/'BOM.csv'):
            k=r['code']
            if k.startswith('SH')or not int(r['order_qty']):continue
            shop=S48/'STEP'/(k+'.step')
            made=shop.is_file()
            self.put(('MAKE-'if made else '')+k,'加工件'if made else '助力',k+' '+r['name']+' · '+r['material'],'件',int(r['order_qty']),'需实测',shop if made else S48/'BOM.csv',('S48',),r['note'])

    def wire(self):
        # Point all final cable quantities at the current list.
        for k in ('TAIL-EM','TAIL-SQ','TAIL-CAM-USB','TAIL-LDR-24'):
            self.note(k,None,'以 Q26 下料表为准，保留成品线端，余长另核。',PATH/'Build/Cut.csv')
        self.note('OEM-D04',None,'每只随附两只薄螺母及齿垫，钢靶另计。按实际开关外形与回差核对。',PATH/'Level/A350-Q26-Level.pdf')
        yt=ROOT/'hardware/YT1'
        self.put('PCB-YT1','裸板','YT1 · 34 × 30 × 1.6 双层工具板','块',1,'首件',yt/'Fabrication/A350-YT1-Gerber.zip',note='仅 T1。绿色或其他可选阻焊色按实物报价。')
        self.put('LAB-YT1','工序','YT1 手工焊接与 4 组无源测试','项',1,'首件',yt/'Wiring/A350-YT1.pdf')
        for r in read(yt/'Assembly/BOM.csv'):
            self.put('YT1-'+r['Ref'],'板上元件',r['Manufacturer']+' '+r['MPN'],'件',int(r['Qty']),'按料号',yt/'Assembly/BOM.csv',note=r['Note'])
        for r in read(yt/'Wiring/Kit.csv'):
            k=r['part']
            if k=='ET2':
                assert self.items['TAIL-ET2']['Drive']==int(r['qty'])
                self.note('TAIL-ET2',None,'仅 T2，3 跨 4，余芯各自绝缘。',yt/'Wiring/Kit.csv')
                continue
            self.put('TOOL-'+k,'末端'if k=='D-M9PV'else'线端',r['manufacturer']+' '+k,'件',int(r['qty']),'核版',yt/'Wiring/Kit.csv',note=r['refs']+' · '+r['note'])
        for r in read(PATH/'Build/Stock.csv'):
            k=r['行']
            for m in SELECTIONS[:2]:
                assert self.items[k][m]==float(r['Drive采购_m'])
                self.adjust(k,m,n(D(r['比Drive增购_m'])),'低位 P0 路径重排')
                assert self.items[k][m]==float(r['含损耗备料_m'])
            self.note(k,None,'按整站下料合并，含损耗。',PATH/'Build/Stock.csv')
        lines=read(PATH/'Build/Lines.csv')
        for k,gas in [('TAG-E',False),('TAG-P',True)]:
            count=2*sum((r['域']=='AIR')==gas and not r['线号'].startswith('EX') for r in lines)
            assert count==(58 if gas else 478)
            for m in SELECTIONS[:2]:self.adjust(k,m,count-self.items[k][m],'按实际线号更新双端标识')
            self.note(k,None,'不含 8 处直接排气。微型接头在线束上做组标，分芯号留记录。',PATH/'Build/Lines.csv')

    def bag(self,key,title,sku,desc,entries,modes,src,accessories='',ref=''):
        count=len(entries)
        qty={m:(count if m in modes else 0)for m in SELECTIONS}
        self.bags.append(dict(袋号=key,项目=title,SKU=sku,**qty,配件=accessories,说明=desc,参照=ref,位号=' '.join(r[0]for r in entries)))
        self.places.extend(dict(袋号=key,SKU=sku,位号=r[0],入口=r[1],接收=r[2],夹持_mm=r[3],旋入或螺母高_mm=r[4],附注=r[5],数据表=src)for r in entries)

    def screws(self):
        both=SELECTIONS[:2]
        broad=read(SH/'Bags.csv')
        places=read(SH/'Places.csv')
        for r in broad:
            if r['区号']=='6':continue
            key=r['袋号']
            rows=[]
            for t in places:
                if t['袋号']!=key:continue
                rows.append((t['位号'],t['入口实例'],t['接收实例'],t['夹持_mm'],t['名义旋入或螺母高_mm'],t['配件']))
            assert len(rows)==int(r['数量'])
            scope=r['装配提示']
            if set(r['图号'].split())&set(OPT):scope='S48 对应换 B 后缀。'+scope
            self.bag(key,r['作业'],r['SKU'],scope,rows,both,'assembly/Drive/Screws/Places.csv',r['配件'],'Drive '+r['图页'])
        assert len(self.places)==477
        rows=read(PATH/'Fasteners.csv')
        index=[
         ('工具盘与桥 A','T1-S. T2-S.',''),('B/C 负 v 排','T11.01 T11.02 T21.01 T21.02',''),('B/C 正 v 排','T1-clamp T2-clamp',''),
         ('钢靶片','T1-flag. T2-flag.',''),('常闭气爪','T11.06 T11.07',''),('钩指','hook-','T13 ×2'),
         ('线座 F','Q26F.',''),('YT1','YT1.','Q26N ×4'),('压盖 G','Q26G.','Q26N ×2'),('定形壳 H/K','Q26H.','Q26N ×3'),
         ('双柱','T21.06 T21.07',''),('横梁','T23.',''),('停靠柱','T1-stand.05 T1-stand.06 T2-stand.05 T2-stand.06',''),
         ('传感座','T1-stand.09 T1-stand.10 T2-stand.07 T2-stand.08','')]
        done=set()
        for i,(title,starts,extra) in enumerate(index,1):
            a=[r for r in rows if r['id'].startswith(tuple(starts.split()))]
            assert a and len(set(r['part']for r in a))==1 and all(r['id']not in done for r in a)
            done.update(r['id']for r in a)
            sk='ATI-M5-16'if i==1 else'ISO-'+a[0]['part']
            note={1:RATING,2:'两颗随当次滑板临时转用',3:'穿套筒锁入桥',4:'有效净深 ≥5.30',7:'有效净深 ≥7.30'}.get(i,'按实际长度复核')
            e=[(r['id'],r['base'],r['target'],r['grip'],r['engagement'],extra)for r in a]
            self.bag('Q%02d'%i,title,sk,note,e,both,QDIR+'Fasteners.csv',extra,'Q26 25')
        assert len(done)==len(rows)==49
        e=[(f'T{i}-stand.{j:02d}','D01','W01E','4.6','11.4','左前两颗另见 Q16')for i in [1,2]for j in range(1,5)if i==2 or j%2==0]
        self.bag('Q15','停靠座','ISO-SH5-16','左后两颗，右四颗',e,both,'assembly/Drive/Screws/Places.csv','','Q26 25')
        for i,key,note in [(16,'SH5-25','搭耳与左座共用两颗'),(17,'SH3-20','合缝不得挤线')]:
            e=[(r['id'],'Q26L'if i==16 else'Q26M',r['target'],r['grip_mm'],r['engagement_mm'],'')for r in read(PATH/'Low/Bolts.csv')if r['part']==key]
            self.bag(f'Q{i}','线托'if i==16 else'上盖','ISO-'+key,note,e,both,QDIR+'Low/Bolts.csv','','Q26 25')
        for i,key in [(18,'SH4-14'),(19,'SH6-16')]:
            e=[(r['id'],r['base'],r['target'],r['grip'],r['engagement'],'')for r in read(PATH/'RestFasteners.csv')if r['screw']==key and r['tool']=='T1']
            assert len(e)==4
            self.bag(f'Q{i}','检修托架','ISO-'+key,'仅检修时装',e,('托架',),QDIR+'RestFasteners.csv','','Q26 25')
        a=read(S48/'Screws.csv')
        for i,code in enumerate(sorted({r['part']for r in a}),1):
            extra={'SH4-14':'S48-D ×1','SH4-12':'S48-D ×1','SH6-40':'S48-N6 ×2 + S48-W6 ×2'}.get(code,'')
            e=[(r['id'],r['id'].split('.')[0],r['target'],r['grip_mm'],r['engagement_mm'],r['note'])for r in a if r['part']==code]
            self.bag('H%02d'%i,'肩部选件','ISO-'+code,'仅 S48 使用',e,('S48',),'mechanical/Assist/Screws.csv',extra,'S48')
        for key in sorted(set(b['SKU'] for b in self.bags)):
            for m in SELECTIONS:
                count=sum(b[m]for b in self.bags if b['SKU']==key)
                if key not in self.items and count:
                    assert key.startswith('ISO-SH')
                    name='ISO 4762 M'+key[6:].replace('-','×')
                    self.put(key,'紧固件',name,'件',count,'试配','procurement/Q26/Bags.csv',(m,),'按头下长检查。M5 另有专用锁固件。')
                elif key in self.items:
                    self.adjust(key,m,count-self.items[key][m],'按装机、选件和工装的袋号重新分配')
        assert len({r['袋号']for r in self.bags})==len(self.bags)
        for m in SELECTIONS[:2]:
            count=sum(r[m] for r in self.bags)
            assert count==538+(21 if m=='S48'else 0),(m,count)
            keys={r['袋号']for r in self.bags if r[m]}
            fitted={r['key'] for r in read(PATH/('Station/'+m+'-Index.csv'))}
            for r in self.places:
                if r['袋号']in keys and r['袋号'][0]in 'QH':
                    code=r['SKU'][4:]if r['SKU'].startswith('ISO-')else 'SH5-16'
                    assert r['位号']+'_'+code in fitted,(m,r)

    def make(self):
        self.mech();self.wire();self.screws()
        live=[r for k,r in self.items.items()if any(r[m]for m in SELECTIONS)]
        self.live=sorted(live,key=lambda r:(r['分类'],r['SKU']))
        self.changes=[]
        for k,r in self.items.items():
            old=n(D(self.orig[k]['C6']))if k in self.orig else 0
            if old and [r[m]for m in SELECTIONS]==[old,old,0,0]and r['配套说明']=='沿用 C6 基线':continue
            self.changes.append(dict(SKU=k,基线C6=old,**{m:r[m]for m in SELECTIONS},说明=r['配套说明']))
        assert set(k for k in self.orig if k not in {r['SKU']for r in live})==set(DROP)
        return self


def run():
    OUT.mkdir(exist_ok=True,parents=True)
    c=Stock().make()
    for name,rows in [('Variants',c.live),('Delta',c.changes),('Bags',c.bags),('Places',c.places)]:out(OUT/(name+'.csv'),rows)
    report=dict(revision='Q26.1',scope='C6 carrier only. Hardware boards S2 + FIO1 + YT1. Excludes diagnostic boards and the optional Q26N/Q26R height tools.',
                active={m:sum(bool(r[m])for r in c.live)for m in SELECTIONS},
                bags={m:sum(bool(r[m])for r in c.bags)for m in SELECTIONS},
                pieces={m:sum(r[m]for r in c.bags)for m in SELECTIONS},
                sku=len(c.live),places=len(c.places),removed=DROP,rows=len(c.changes))
    (OUT/'Supply.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(report['active'],report['bags'],report['pieces'],report['sku'])


if __name__=='__main__':run()
