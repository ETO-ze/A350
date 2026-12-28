"""Consolidate one freestanding F + H + CP workcell. Standard library only.

The quantities are *alternatives* including common permanent instruments. Never
sum the configuration columns. KIT equips one cell and one carrier per family,
with one WB1 pair for the PCB and cassette. P14 bars move between two trays.
"""
from collections import Counter, defaultdict
import csv,hashlib,json,re
from decimal import Decimal as D
from pathlib import Path
from a350.spec import ROOT
from a350.quote import fingerprint,FIELDS,VARIANTS
OUT=ROOT/'procurement'
CP='wiring/Cabinet/'
ARM='mechanical/'
DR='mechanical/Drawings/Index.csv'
RACK='wiring/Rack/Parts.csv'
VB='mechanical/Options/VariantBOM.csv'
B99='mechanical/B99/Parts.csv'
F='support/Parts.csv'
H='wiring/Transfer/Parts.csv'
COST='wiring/Harness-BOM.csv'
P1=('P11','P11-2','P11-3','P11-4','100g','200g','300g')
BOARD=('B99-S2','B99-FIO')
PLANS=(*P1,*BOARD,'C6','KIT')
C6=ARM+'C6/Parts.csv'
Q1=ARM+'Interface/Changes.csv'
QW='wiring/Wrist/'
LV='wiring/Light/'
def rows(p,table=False):
    with (ROOT/p).open(encoding='utf-8-sig',newline='') as f:
        if table:
            r=list(csv.reader(f))
            assert all(len(x)==len(r[0]) for x in r[1:]),p
            return r[1:]
        data=list(csv.DictReader(f))
        assert all(None not in x and None not in x.values() for x in data),p
        return data
def protect(path):
    if not path.exists():return
    with path.open(encoding='utf-8-sig',newline='')as f:
        head,*lines=csv.reader(f)
    if head[-len(FIELDS):]!=list(FIELDS) or any(len(r)!=len(head)or any(r[-len(FIELDS):]) for r in lines):
        raise FileExistsError('请先将人工填写的报价文件另存到 build/。不覆盖原件。')
def save(p,h,rs):
    lines=list(rs)
    assert all(len(r)==len(h)for r in lines),p
    with (OUT/p).open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(h);w.writerows(lines)
def file_check(path):
    if path:
        p=ROOT/path
        assert p.is_file() and p.stat().st_size>0,path
    return path
def fmt(x):
    q=D(str(x))
    assert q>=0
    return format(q.normalize(),'f')
def fixed(q):return dict.fromkeys(PLANS,q)
def only(q,configs):return {k:q for k in (*configs,'KIT')}
def joint(key):
    found=re.fullmatch(r'SH([0-9.]+)-(\d+)',key)
    if found:
        return 'ISO 4762 M'+'×'.join(found.groups())
def sha(path):
    with (ROOT/path).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
class Buy:
    def __init__(self):
        self.meta={};self.count=defaultdict(Counter);self.origin=[];self.traces=[]
        self.work=[];self.chips=[];self.money=[];self.audit={}
        self.blue={r['零件']:r for r in rows(DR)}
    def add(self,sku,group,kind,title,unit,qty,path,ref,note='',*,doc='',where='',net=None):
        file_check(path);file_check(doc)
        if not isinstance(qty,dict):qty=fixed(qty)
        if net is None:net=qty
        elif not isinstance(net,dict):net=fixed(net)
        assert set(qty)<=set(PLANS) and 'KIT'in qty
        assert all(0<=D(str(net.get(k,0)))<=D(str(qty.get(k,0))) for k in PLANS),(sku,net,qty)
        if not any(qty.values()):return
        desc=(group,kind,title,unit)
        if sku in self.meta:assert self.meta[sku]==desc,(sku,desc,self.meta[sku])
        else:self.meta[sku]=desc
        for k,n in qty.items():
            assert unit=='m' or int(n)==n,(sku,n)
            self.count[sku][k]+=D(str(n))
        self.origin.append([sku,where,path,ref,note,doc,fmt(net['KIT']),*[fmt(qty.get(k,0))for k in PLANS]])
    def bolt(self,key,qty,path,ref,where):
        spec=joint(key)
        assert spec,key
        # Do not combine safety-critical 12.9 interface screws with other M5x16 hardware.
        self.add('ISO-'+key,'紧固件','选配',spec,'件',qty,path,ref,
                 '逐处核对强度等级、表面、实测长度及扭矩。M02 的八颗 M5×16 单列。',where=where)
    def make(self,k,name,mat,source,n,path,doc,where,note,hold=False):
        if k in self.blue:
            v=self.blue[k]
            assert sha(v['单件STEP']).lower()==v['SHA256'].lower(),k
            pages=v['起页']+('–'+v['末页']if v['起页']!=v['末页']else'')
            note='主图 '+pages+'。'+note
        file_check(doc)
        self.add('MAKE-'+k,'加工件','配作' if hold else '按图询价',k+' '+name+' · '+mat+' · '+source,
                 '件',n,path,k,note,where=where,doc=doc)
    def station(self):
        src=ARM+'Parts.csv';items={r[0]:r for r in rows(src,True)}
        for r in rows(ARM+'Options/Parts.csv',True):items[r[0]]=r
        base=Counter({r[0]:int(r[2])for r in rows(src,True)})
        transforms=rows(ARM+'Transforms.csv')
        assert len(transforms)==462 and Counter(x['part']for x in transforms)==base
        load=Counter(x['part']for x in transforms if x['frame']=='loadT1')
        assert load==Counter({'P01':1,'P02':1,'P11':1,'P12':1,'SH3-8':2,'SH3-18':4})
        base.subtract(load)
        assert base['SH4-22']==8 and base['W11']==2 and base['W03']==4
        # T2 nests stay in place, T1 slot tags are purchased together with each set of seats.
        base['W03']=2;base['W11']=0
        choices={k:Counter()for k in P1}
        for r in rows(VB):
            choices[r['variant']].update({r['part']:int(r['qty'])})
        self.audit['station_reference']=len(transforms)
        self.audit['station_per_configuration']={k:sum(base.values())+4+sum(v.values())for k,v in choices.items()}
        self.audit['station_per_configuration'].update({k:sum(base.values())-8+35+q for k,q in zip(BOARD,(367,145))})
        expected=self.audit['station_per_configuration']
        # C6 list shares eight M4x22 with every fixture. All setups receive
        # the E mast instead of the original, and ten added camera parts.
        cassette={r[0]:r for r in rows(C6,True)}
        extra={'V07','V08','SH4-35','V09','V10','SH4-14'}
        nc=sum(int(r[2])for k,r in cassette.items()if k not in extra|{'SH4-22','V02E','V03E'})
        light=sum(int(cassette[k][2])for k in extra)
        wrist=sum(int(r[1])for r in rows(Q1,True)if r[0]!='A62Q')
        assert (nc,light,wrist)==(35,10,12)
        expected['C6']=sum(base.values())+nc
        assert [expected[k]for k in PLANS[:-1]]==[468,470,472,474,464,466,468,842,620,483],expected
        self.audit['geometry_increments']=dict(Q1=wrist,SQ_pairs=2,V=light,T13_example=2)
        self.audit['reference_before_changes']=expected.copy()
        for k in expected:expected[k]+=sum(self.audit['geometry_increments'].values())
        assert expected['C6']==509
        superseded={'A62':'A62Q','W01':'W01E','V02':'V02E','V03':'V03E'}
        for r in rows(src,True):
            k,title,_,method,mat=r[:5];q=base[k]
            if not q:continue
            if k in superseded:
                self.traces.append([src,k,q,'改领 '+superseded[k]+'，不重复加工'])
                continue
            if k.startswith('SH'):
                if k=='SH5-16':
                    self.add('ATI-M5-16','快换','配作','ISO 4762 M5×16 12.9 级 · M02 专用','件',8,
                            ARM+'Purchase-QC11.md',k,'两环各四。逐支核伸出 7.50–8.00，确认供货范围。')
                    q-=8
                self.bolt(k,q,src,k,'上部常装')
            elif method=='随件'or method=='管线'or k in ('M8-W','M01','MP-GH2'):
                cause={'M8-W':'按 EM、ET、ET2 拆成三条成品或配作线',
                       'M01':'随 QC-M 一起询价。请勿单订或加工','MP-GH2':'已拆为胶壳和端子'}.get(k)
                self.traces.append([src,k,q,cause or ('按柜装配管统一裁切' if method=='管线'else '随原厂总成，确认随件')])
            elif k=='W03':
                self.add('MARK-W03T2','标识','按图询价','W03 · T2 标记 32、22 各一','件',2,src,k,
                         '厚度 0.20 含胶。参照 vision/A350-Targets.pdf',doc=self.blue[k]['单件STEP'])
            elif k=='QC-M':
                self.add('ATI-'+k,'快换','待认可','ATI QC-11 主盘 9120-011M-000-000-SQ-yyyy，含 M01、SIP 和双 PNP','套',q,
                     ARM+'Purchase-QC11.md',k,'yyyy 由原厂指定。安装侧到分离面 39.90，要求带公差图和装好接头的模型。')
            elif k in ('QC-T','M8M','M8T'):
                self.add('ATI-'+k,'快换','待认可','ATI '+title,'套',q,ARM+'Purchase-QC11.md',k,r[11])
            elif k in self.blue:
                self.make(k,title,mat,method,q,src,self.blue[k]['单件STEP'],'上部常装',r[11],
                          k in ('A61','A62','M02','M03','T11','T21','D01','D02','D03','W01','T12','A33'))
            elif k.startswith('RS')and k.endswith('-S'):
                model=k.split('-')[0]
                self.add('ACT-'+model,'关节','核版','RobStride '+model+' · CAN 2.0 完整关节','台',q,src,k,
                         '含驱动与输出盘。核型号版本、安装止口、线序及热条件。',doc='verification/ActuatorFits.csv',where=r[10])
                self.money.append(['ACT-'+model,'USD',{'RS00':125,'RS03':225,'RS06':210,'RS05':110}[model],
                    '官网零售参考，未含运费、税、配套线与国内渠道差异','https://www.robstride.com/'])
            elif k in ('RU85-O','RU42-O'):
                self.add(k,'轴承','核版','THK '+title.split()[0]+' 整套','套',q,src,k,'含内外圈，游隙和接口同图核对')
            else:
                assert method in ('外购','紧固件'),(k,method)
                group=('视觉'if k in ('CAM','OPT','LDR')else '线端'if k.startswith('MP-')else '末端')
                self.add('OEM-'+k,group,'核版',title,'件',q,src,k,r[11],where=r[10])
        self.make('W01E','带外圈试位的基准台面','6061-T6','CNC',1,ARM+'Reach/Holes.csv',ARM+'Reach/W01E.step',
                  '上部常装','W01 的 66 项特征外，追加 67–70 四处 M4。生产位与 R350 试验位共用入料座。',True)
        for k,n,title,method,mat,*r in rows(Q1,True):
            if joint(k):self.bolt(k,int(n),Q1,k,'腕端')
            elif k=='QN3':
                self.add('BOX-N03','控制盒','核版','M3 六角螺母 · 钢','件',int(n),Q1,k,r[-1],where='腕端')
            else:
                self.make(k,title,mat,method,int(n),Q1,ARM+'Interface/STEP/'+k+'.step','腕端',r[-1],True)
        for k in ('V02E','V03E','V07','V08','SH4-35','V09','V10','SH4-14'):
            _,title,q,source,method,mat,*r=cassette[k]
            if joint(k):self.bolt(k,int(q),C6,k,'光学支架')
            else:
                filename={'C6':ARM+'C6/STEP/','Light':LV,'P1':ARM+'STEP/'}[source]+k+'.step'
                self.make(k,title,mat,method,int(q),C6,filename,'光学支架',r[-1],k.endswith('E'))
        self.add('TIE-V','装配辅料','配作','V09 和 V10 可松式束带及 V07、V08 软衬','套',1,LV+'Saddles.csv',
                 'V07–V10','两条约 4.8×1.2×140。开槽支承 2 处，立柱 3 对 6 处，按实测护套配衬。',doc=LV+'A350-Light.pdf')
        for k in sorted(set().union(*choices.values())):
            ns={p:v[k]for p,v in choices.items()};ns['KIT']=max(ns.values())
            if k=='P14':
                ns['C6']=int(cassette[k][2])
                assert ns['C6']==ns['KIT']==6
            if joint(k):self.bolt(k,ns,VB,k,'P01 换装')
            else:
                r=items[k]
                self.make(k,r[1],r[4],r[3],ns,VB,self.blue[k]['单件STEP'],'小件 / 试重',r[11],k=='P02')
        self.make('W11',items['W11'][1],items['W11'][4],'CNC',only(2,P1),src,
                  self.blue['W11']['单件STEP'],'小件 / 试重','入料和出料各一件')
        self.add('MARK-W03T1','标识','按图询价','W03 · T1 标记 31、21 各一','件',only(2,P1),
                 src,'W03','厚度 0.20 含胶',doc=self.blue['W03']['单件STEP'])
        self.add('MARK-ID11','标识','按图询价','11 号托片哑光贴','枚',only(1,P1),
                 'vision/A350-Targets.pdf','11','贴于 P01，试重与小件共用')
        self.add('MARK-ID12','标识','按图询价','12 号试片哑光贴','枚',1,
                 'vision/A350-Targets.pdf','12','贴于 P03，避开两个吸盘面')
        self.add('SHIM-T13','加工件','实测选配','T13 薄垫片 · 按实测厚度选配','件',2,
                 ARM+'Grip/Setting.csv','T13','估价上限两片。可不装。左右各一整片，不按七档累加。',doc=ARM+'Grip/T13.dxf',net=0)
        self.traces.extend([[src,'P01 P02 P11 P12 SH3-8×2 SH3-18×4',10,'先移除旧 loadT1，再按 VariantBOM 配套'],
                      [src,'W11 W03×2',4,'按 T1 载具族配入。M4×22 保留 8 颗']])
        for k,title,q,method,mat,*r in rows(B99,True):
            ns=only(int(q),BOARD)
            if k in ('W03','WB1'):
                ns['C6']=int(cassette[k][2])
                assert ns['C6']==ns['KIT']==2
            if k=='SH4-22':self.traces.append([B99,k,q,'共用上部的八颗'])
            elif joint(k):self.bolt(k,ns,B99,k,'B99 独立托框')
            elif k=='W03':
                self.add('MARK-W03B','标识','按图询价','W03 · 宽口座标记 33、23 各一','件',ns,
                    B99,k,'厚度 0.20 含胶',doc=self.blue[k]['单件STEP'])
            elif k=='PB4':
                for n,plans in [(13,BOARD),(14,BOARD[:1]),(15,BOARD[1:])]:
                    self.add('PB4-'+str(n),'标识','按图询价','PB4 · 标记 '+str(n),'枚',only(1,plans),B99,k,
                         '左右各一。换板识别号随板种更换，重复装卸另备。',doc=ARM+'B99/A350-B99-Labels.pdf')
            elif k=='PN3':
                self.add('PN3','紧固件','核版','Ettinger 003.10.030 · '+title,'件',ns,B99,k,r[-1])
            else:self.make(k,title,mat,method,ns,B99,ARM+'B99/STEP/'+k+'.step','B99 / 共用宽口座' if k=='WB1'else'B99',r[-1],k=='PB3')
        # Two independent full frames in KIT. No second WB1 pair.
        common={r[0]:r for r in rows(B99,True)}
        for k,(_,title,q,source,method,mat,*r)in cassette.items():
            if k in extra|{'V02E','V03E','P14','WB1','W03','SH4-22'}:continue
            ns=only(int(q),('C6',))
            if joint(k):self.bolt(k,ns,C6,k,'C6 独立托框')
            elif k=='PB4':
                for n in (13,16):
                    self.add('PB4-'+str(n),'标识','按图询价','PB4 · 标记 '+str(n),'枚',only(1,('C6',)),C6,k,
                        'C6 只配 13 和 16。四片盖签另列 C63。',doc=ARM+'C6/A350-C6-Labels.pdf')
            elif k=='PN3':
                self.add('PN3','紧固件','核版','Ettinger 003.10.030 · '+common[k][1],'件',ns,C6,k,r[-1])
            elif k in ('PB1','PB3'):
                assert common[k][1:5]==[title,q,method,mat]
                self.make(k,title,mat,method,ns,C6,ARM+'B99/STEP/'+k+'.step','C6 独立托框',r[-1],k=='PB3')
            else:
                assert k in ('PB2L','C61','C62','C63')
                doc={'C61':'Stock/C61M.step','C63':'A350-C6-Labels.pdf'}.get(k,'STEP/'+k+'.step')
                self.make(k,title,mat,method,ns,C6,ARM+'C6/'+doc,'六槽盒',r[-1],k in ('PB2L','C61'))
    def panels(self):
        raw=rows(RACK,True)
        assert sum(int(r[2])for r in raw)==190
        rail={}
        for r in raw:
            k,title,q,method,mat=r[:5];q=int(q)
            if k in ('S2-PCB','FIO-PCB','R01'):
                self.traces.append([RACK,k,q,'改为 R01-V' if k=='R01'else'按 PCB 裸板和装配料清点'])
            elif k in ('R02','R03'):
                rail[k]=int(float(r[5]))
                assert '0801681'in r[-1]
                self.traces.append([RACK,k,q,'在 CR1 至 CR6 同一根余料中取，另钻底板孔'])
            elif joint(k):self.bolt(k,q,RACK,k,'接线板')
            elif k in ('PT15','PTE','PTC'):
                self.add('PHX-'+title.split()[-1],'配电','核版','Phoenix Contact '+title,'件',q,RACK,k,r[-1],where='双盒')
            elif k in self.blue and k!='W03':
                self.make(k,title,mat,method,q,RACK,self.blue[k]['单件STEP'],'双盒',r[11])
            else:
                assert method in ('外购','紧固件'),k
                self.add('BOX-'+k,'控制盒','核版',title+' · '+mat,'件',q,RACK,k,
                         '此处 W03 是五金垫圈，勿与台面同号标记片混淆。'if k=='W03'else r[-1])
        assert rail=={'R02':270,'R03':202}
        for k,title,q,mat,*rest in rows(CP+'Fabricate.csv',True):
            if k in ('CR7','CP01','CP02','R01-V')or k.startswith('CA'):
                self.make(k,title,mat,'机加工',int(q),CP+'Fabricate.csv',CP+'STEP/'+k+'.step','柜装',
                    '已含原接线板孔位' if k=='R01-V'else '柜装图及现场安装基准配作',True)
        dims={r['件号']:int(float(r['长度_mm'])) for r in rows(CP+'Linear.csv')}
        dims.update(rail)
        rods=[];cut=[];check=Counter()
        for idx,r in enumerate(rows(CP+'Purchase.csv',True),1):
            g,title,spec,n,unit,ref,note=r;q=int(n);src=CP+'Purchase.csv'
            if g=='螺钉':
                size=spec.split()[-1]
                self.bolt('SH'+size[1:].replace('×','-'),q,src,ref,'柜装')
                check[size]+=q
            elif g=='定尺':
                sku='PHX-'+spec.split()[-1]
                self.add(sku,'型材','核版',spec,unit,q,src,ref,'同一批排料见 Rails.csv，集成双盒后的 NS35 余量 263 mm。'if 'NS 35'in title else note)
                pos=10
                for k in ref.split()+(['R02','R03']if'NS 35'in title else[]):
                    end=pos+dims[k];cut.append(k)
                    assert end+3<=2000
                    path=self.blue[k]['单件STEP']if k in rail else CP+'STEP/'+k+'.step'
                    rods.append([sku,title,k,pos,end,dims[k],3,2000-end-3,file_check(path)])
                    pos=end+3
            else:
                if spec.startswith('Phoenix Contact '):
                    sku='PHX-'+spec.split()[-1]
                elif 'Festo 'in spec:
                    sku='FES-'+spec.split()[-1]
                elif g=='待核':sku='FUSE-'+spec.split()[-1].replace('/','-')
                else:sku='CP-'+ref.split()[0].replace('.','-')
                grp='配气' if g in ('气接','配气')else '配电'
                kind='待定型' if g=='待核'else '核版'
                self.add(sku,grp,kind,spec,unit,q,src,ref,title+'。'+note,where=g)
        assert set(cut)==set(dims) and len(cut)==len(dims)==18
        assert check==Counter(r['规格']for r in rows(CP+'Panel-Screws.csv'))and sum(check.values())==109
        assert [self.count['PHX-'+code]['KIT']for code in ('3208100','3208142','3022276')]==[62,7,28]
        self.audit['CP_screws']=sum(check.values());self.audit['rail_left_mm']=next(r[-2]for r in rods if r[2]=='R03')
        assert self.audit['rail_left_mm']==263
        contact={a['器件']:a['料号'].split()[-1]for a in rows(CP+'DIN.csv')if a['代号']=='PLC'}
        assert contact=={'KY1':'2966171','KY2':'2966171','K8':'2966171','KX':'2966171','K4':'2966171'}
        assert all(self.count['PHX-'+code]['KIT']==n for code,n in Counter(contact.values()).items())
        self.work=rods
    def frame(self):
        stock=rows('support/Stock.csv')
        pipes=Counter(int(r['净长_mm'])for r in stock)
        raw={r['锯切号'].split('-')[0]:int(r['母材_mm']) for r in stock}
        assert Counter(raw.values())=={6000:3,600:1}and sum(pipes.elements())==18019
        for size,n in Counter(raw.values()).items():
            self.add('SHS-'+str(size),'型材','按图询价',f'方管 40×40×3 · S355J2H · 长 {size}','根',n,
                 'support/Stock.csv',' '.join(k for k,v in raw.items()if v==size),'按端损 20 和每锯 4。600 可用合格余料。')
        for r in rows(F,True):
            k,title,n,method,mat=r[:5];n=int(n)
            if method=='采购':
                self.add('FIX-'+k,'紧固件','核版',title+' · '+mat,'件',n,F,k,'按台架图配套。带等级要求，单独备料。')
            elif method=='锯切钻孔':
                pipes[int(float(r[5]))]-=n
                self.traces.append([F,k,n,'拆为方管母料与切割钻孔工序，随台架焊接报价'])
            else:
                note='反面另做 H 版 20 处 M4 盲孔。先装理线件。'if k=='W30-F'else'详见台架装焊和支承图'
                self.make(k,title,mat,method,n,F,'support/STEP/'+k+'.step','F 支承',note,True)
        assert not any(pipes.values())
        self.add('LAB-F','工序','按图询价','22 件方管下料钻孔、工装装焊、找平、涂装及检验','批',1,
                 'support/A350-Support.pdf','F01–F18','型材、零件、板件用料另计。地脚锚固另行核定。')
        for r in rows(H,True):
            k,title,n,mat,method=r[:5];n=int(n)
            if method=='采购':self.add('FIX-'+k,'紧固件','核版',title+' · '+r[-1],'件',n,H,k,'H 版背面导向件')
            else:self.make(k,title,mat,method,n,H,'wiring/Transfer/STEP/'+k+'.step','H 走线',r[-1])
        for k in ('G-P0','G-D','G-V'):
            v=self.blue[k]
            self.make(k,v['图名'],v['材料'],v['工序'],int(v['数量']),DR,v['单件STEP'],'上部穿台','保留原 4 个开口护套')
        self.bolt('SH8-25',12,'support/README.md','S8-01..12','台下入 W21')
        self.traces.append([DR,'W30',1,'已改为 W30-F，下表面见 H 02'])
        assert [sum(int(r[2]) for r in rows(p,True))for p in (F,H)]==[173,74]
        self.audit.update(support=173,transfer=74,frame_stock_mm=sum(raw.values()),frame_net_mm=18019)
    def boards(self):
        article=defaultdict(Counter);cash={};chips=Counter()
        paths={'S2':'RoboBridge-G4-S2','FIO':'A350-FIO1'}
        for name,board_name in paths.items():
            s2=name=='S2'
            prefix='hardware/'+name+'/';d=prefix+'Assembly/'
            placement=rows(d+'Placement.csv');P={v['Designator']:v for v in placement}
            refs=set();budget=D(0)
            pcb='PCB-'+name
            self.add(pcb,'裸板','按图询价',board_name+' · 99×99×1.6 mm · '+('六层绿油' if s2 else '两层，红油为设计选色'),
                     '片',1,prefix+'Fabrication/'+board_name+'-Gerber.zip',pcb,'计净用量。各工艺最小投板数、工程费和券按订单确认。')
            article[pcb][name]=1
            src=d+('BOM-All.csv'if s2 else 'BOM.csv')
            for r in rows(src):
                if s2:
                    labels,mpn,brand,lsc,n,proc,desc,pkg,price,total,_,url,_=r.values()
                else:
                    _,mpn,brand,lsc,pkg,proc,labels,n,desc,price,total,url=r.values()
                ds=labels.replace(',',' ').split();q=int(n)
                assert len(ds)==len(set(ds))==q and not set(ds)&refs,(name,lsc,labels)
                for ref in ds:
                    p=P[ref]
                    assert p['MPN']==mpn and p['LCSC']==lsc and p['Footprint']==pkg,(ref,p,mpn,pkg)
                refs.update(ds)
                assert D(price)*q==D(total),(name,lsc,total,D(price)*q)
                assert lsc or (name,mpn)==('FIO','EEUFR1H470')
                key='IC-'+(lsc or mpn)
                chips[key]+=q;article[key][name]+=q
                self.add(key,'板上元件','按料号',mpn+(' · '+lsc if lsc else ' · Panasonic'),'件',q,src,labels,
                         brand+' / '+proc+' · '+pkg+' · '+desc,where=name,doc=d+'Placement.csv')
                self.chips.append([key,name,mpn,brand,lsc,pkg,proc,labels,q,price,total,url])
                budget+=D(total)
            assert refs==set(P) and len(placement)==len(refs)==(366 if s2 else 144)
            cash[name]=fmt(budget)
            lab='LAB-'+name
            self.add(lab,'工序','询价',board_name+' · 钢网、贴装、手插件焊接及首检','套',1,
                     d+'Placement.csv',name,'包工不包料。计一次开线费时填批费，包价项目分项填随附。')
            article[lab][name]=1
        assert cash=={'S2':'351.165','FIO':'84.6'} and sum(chips.values())==510
        self.article=article
        self.audit.update(installed_PCB_components=510,distinct_board_MPN=len(chips),
            shared_board_SKUs=sum(len(article[k])==2 for k in chips),reference_PCB_CNY=cash)
    def leads(self):
        # T1 carries four separate insulated junctions locally. Other contacts
        # and jumpers live in the overmoulded branch or terminal hardware.
        self.add('SPLICE-T1','线端','配作','T1 尾线绝缘压接，两处三芯、两处两芯','处',4,CP+'WireList.csv','YT+ YT- YTC YTO','按实际线径与间距错开，核手指行程和应力释放。')
        self.add('ATI-CLOSURE','快换','待认可','QC-11 闲置气道用原厂配套封口 · M5×0.8','口',12,ARM+'Purchase-QC11.md','MC / T1 / T2','按 3、5、4 口询价，由原厂确认封闭方式与伸出。随件不重计。')
        r=rows('wiring/Conductors.csv')
        routes={a['线号']:a for a in r}
        by_type=Counter()
        handled=set()
        for k,a in routes.items():
            t=a['首件毛坯_mm']
            if t=='总线表':
                handled.add(k)
            else:by_type[(a['AWG']+' AWG',a['颜色'])]+=int(t)
        assert len(routes)==65 and len(handled)==6
        for i,(code,desc,n,spare,unit) in enumerate(rows(COST,True),1):
            if unit=='m':
                c=desc.split('，')[0]
                assert by_type.pop((code,c))==1000*D(n)
                sku='LEAD-'+code.split()[0]+'-'+str(i)
                group='盒内线';title=code+' · '+desc
            elif code=='双端线标':
                self.traces.append([COST,code,n,'整柜统一印 522 张。不重复备 130 张'])
                continue
            else:
                sku='JST-'+code if i<=10 else 'PAD-'+str(i)
                group='线端' if i<=10 else '装配辅料';title=code+' · '+desc
            self.add(sku,group,'含余量',title,unit,D(spare),COST,code,'按线束表的含备件数备料。',net=D(n))
        assert not by_type
        cuts={x['下料号']:x for x in rows(QW+'Cut.csv')}
        assert len(cuts)==140
        allocated=Counter()
        for j,(sku,name,count,mm,m,old,inc,refs,note) in enumerate(rows(QW+'Stock.csv',True),1):
            assert sku==f'LINE-{j:02d}' and D(m)-D(old)==D(inc)
            if j in (24,25):name+=' · 动态单芯外径 ≤2.30 mm'
            if j in (18,21):name+=' · 对外径 ≤'+('2.10'if j==18 else'2.60')+' mm'
            ids=refs.split()
            assert len(ids)==int(count)
            allocated.update(ids)
            assert sum(int(cuts[r]['Q1C每根备料_mm']) for r in ids)==int(mm)
            self.add(sku,'气管' if name.startswith('PUN-')else'现场线','含余量',name,'m',
                     D(m),QW+'Stock.csv',refs,note,net=D(mm)/1000,doc=QW+'Cut.csv')
        completed={'EM','SL7','SL8','ET','DSC','DSO','D1','D2','CAM-USB','LDR-24','ET2'}
        assert set(cuts)-set(allocated)==completed
        assert {k:n for k,n in allocated.items()if n!=1}=={'48-'+str(i):2 for i in range(1,7)}
        for k in sorted(completed):
            a=cuts[k]
            if k in ('DSC','DSO','D1','D2'):
                self.traces.append([QW+'Cut.csv',k,1,'原有开关自带线。勿计入单芯采购。'])
                continue
            size=a['Q1C每根备料_mm']
            spec={'EM':'M8 8 芯母头直出 · CF98.PLUS.01.08 配作候选 5 m','ET':'M8 8 芯公头柔性尾线，毛坯至少 195 mm',
                  'ET2':'M8 8 芯公头密封编码插头，按 3–4 桥接图配作',
                  'SL7':'SQ 含配对端 · CF98.PLUS.01.03 配作候选 5 m','SL8':'SQ 含配对端 · CF98.PLUS.01.03 配作候选 5 m',
                  'CAM-USB':'Basler 2200000621 · 3 m USB 3 Micro B 锁紧至 A，仅固定安装',
                  'LDR-24':'CCS FCB-2 · 2 m 延长线'}[k]
            assert size=={'CAM-USB':'3000','LDR-24':'2300','ET2':'配作','ET':'195'}.get(k,'5000')
            label='SQ' if k in ('SL7','SL8')else k
            group='视觉' if k in ('CAM-USB','LDR-24')else'快换'
            self.add('TAIL-'+label,group,'核版'if group=='视觉'else'待认可',spec,'套',1,QW+'Cut.csv',k,
                     a['说明']+'。'+a['备注'],doc=LV+'A350-Light.pdf'if group=='视觉'else QW+'README.md')
        self.money.extend([['OEM-CAM','EUR',929,'欧站净目录价，订单号 107209','https://www.baslerweb.com/en/shop/aca2440-35uc/'],
            ['TAIL-CAM-USB','EUR',20,'欧站静态线。限固定相机，固定弯曲半径至少 28 mm','https://www.baslerweb.com/en/shop/cable-usb-3-0-micro-b-sl-a-s-3-m/'],
            ['OEM-OPT','EUR',239,'欧站净目录价，订单号 2200002369','https://www.baslerweb.com/en/shop/basler-lens-c23-1228-16m-f12mm/']])
        for code,label,n,net in [('GHR-02V-S','GH 1.25 胶壳 2P',2,1),('SSHL-002T-P0.2','GH 1.25 端子',4,2)]:
            self.add('JST-'+code,'线端','含余量',code+' · '+label,'件',n,'wiring/Cell/README.md','M2D','配 26 AWG，对插版次确认',net=net)
        self.add('SPLICE-Y','线端','配作','柔性 CAN 压接分支及独立绝缘 · 分 H 和 L','处',8,'wiring/Cell/README.md',
                 'Y11 Y12 Y21 Y22','含 24 / 26 AWG 混接，按截面及受力核实压接工法。')
        self.add('CAN-TERM','配电','实测选配','CAN 远端 120 Ω','只',2,'wiring/Cell/README.md','M3 M5',
                 '预算上限两只。若对应关节内置，勿重复并联。',net=0)
        tags=rows(CP+'TagData.csv')
        pairs=Counter((a['介质'],a['线号'])for a in tags)
        assert len(pairs)==265 and set(pairs.values())=={2}
        assert {r['机内别名']for r in tags if r['机内别名']}==handled
        assert {k for media,k in pairs if media=='E'}>=set(routes)-handled
        assert all((s,b,a)in {(r['线号'],r['本端'],r['去向'])for r in tags}
                   for s,a,b in [(r['线号'],r['本端'],r['去向'])for r in tags])
        for key,label,qty in [('E','电线双端标记',472),('P','气管双端标记',58)]:
            assert sum(a['介质']==key for a in tags)==qty
            self.add('TAG-'+key,'标识','按图询价',label,'张',qty,CP+'TagData.csv',key,
                '柜装版共 265 对。按线径选旗签或热缩形式。',doc=CP+'A350-Cabinet-Tags.pdf')
        self.audit.update(local_conductors=65,local_cut=59,can_in_cabinet=6,CP_cut_ids=140,CP_bulk_ids=len(allocated),
                          CP_tail_ids=len(completed),CP_tag_pairs=len(pairs),cut_file=QW+'Cut.csv',mast='V02E + V03E')
    def packages(self):
        self.add('OPT-PD4','视觉','核版','CCS PD4-6024-2-E 独立控制器','套',1,
               'wiring/Station/README.md','PD4','含配对触发插座，核对电源线并按 RW4 图量测触发。灯具与延长线单独领。')
        self.add('TIE-CA3','装配辅料','含余量','CA3 扎带，按实际线束与支座相配','根',15,CP+'Purchase.csv','CA3','每处一根，另备四根。固定护套，禁止压扁气管。',net=11)
        self.add('LABEL-CAL','标识','按图询价','镜头标定棋盘及尺寸复核','套',1,'vision/A350-Targets.pdf','checker',
                 '另含平整基板。按打印标尺复核，软件用实际节距。工位标贴按各件含印刷计算。')
        self.add('LINK-P04','通信','核版','3.3 V USB 转 UART 及至主机的 USB 连接','套',1,'wiring/Conductors.csv',
                 'P04','配线端对接件。不引 VCC。核实工作参考与隔离，禁止接 5 V 或 RS-232。')
        self.add('LINK-SWD','调试','可复用','SWD 探针与 S2 J2 配对试制线','套',1,'hardware/S2/Assembly/Mates.csv',
                 'J2','含 SHR-05V-S 与 5 个 SSH-003T-P0.2-H，按探针引脚核对 VTref。')
        self.add('LINK-CAN','调试','可复用','CAN 2.0 诊断适配器和关节原厂参数工具','套',1,
                 'firmware/README.md','CAN1 CAN2','可逐路复用，核终端，调试设备不留在工作总线上。')
        self.add('LAB-PATCH','工序','询价','线束成端、打标、转接、穿管、理线及逐芯核对','批',1,
                 CP+'Continuity.csv','双盒及柜装','不含材料。含成端实样、压接、路径核定与逐根验收记录。')
        self.add('LAB-ASSEMBLY','工序','询价','机构、台架及柜板装配、配磨、计量与复测','批',1,
                 'assembly/README.md','总装','不含上游保护和现场安全验证，由集成方另报。')
        local=[
         ('GUARD','围护与防坠','围护、门锁、夹点隔离、工具和工件承接、防护空间及检修通道','独立设计装配及验证。包含断电、失压、工具意外释放情形。','support/README.md'),
         ('HOLD','重力支承','重力轴独立保持、受控停止与检修支撑','按最不利姿态、掉电和解除装配力设计。无随附制动器承诺。','mechanical/Grip/Loads/README.md'),
         ('STOP','保护功能','硬件急停、防意外重启、门锁、监控、许可 KQ 与 KOK 状态反馈','功能触点与安全功能分开，按现场风险和当地标准独立设计。',CP+'README.md'),
         ('PWR','直流保护','PROT、48 V 预充和受监控切断、回馈与残压处置','含故障电流与线束温升校验。DSR、RD、熔座和候选熔芯另列。',CP+'README.md'),
         ('AC','上游配电','机柜外壳、隔离、配电保护、散热风道、照明及主机供电','PS48、PS24、DDR 和 PD4 分项。现场电源入口和检修方式由集成方设计。',CP+'README.md'),
         ('PE','联结','保护导体、端子、软跨接、连接点和实测','含额外暴露金属件。柜内阀及开关自带的保护芯已计入多芯电缆。',CP+'Bonding.csv'),
         ('AIR','现场气源','洁净气源、AV0、FR、PG、超压保护、隔离进排气和 AA01–04','含四段现场 Ø8 管、合规接头、监控和排气区。核供气流量、保压、失压和余压。',CP+'TubeList.csv'),
         ('ANCHOR','地脚','地面承载、锚固与调平','八孔位按现场基材、载荷与边距复核，配锚栓、调平件。','support/Anchors.csv'),
         ('PC','主机','工业主机或测试计算机，含 USB 3 相机带宽和串口','可用现有设备，另评估实际端口与线长。','vision/README.md'),
         ('WIRE','配线辅材','压接套、封护、热缩、线束护套、应力释放、动段固定及端子标牌','扣除单列领料。按认可电缆外径配齐。核每段允许弯曲和拖动寿命。','wiring/Cell/README.md'),
         ('SHOP','装配工具','紧固、压接、拔出和配平工装，秤、等高测头及校准，防静电工具','含 M03 起拔所需 M2 配件、独立托持、首件量具。实有则标自备。','assembly/README.md'),
         ('TEST','测量与验证','保护功能、压力与泄漏、静态承托、热、寿命及精度试验','实物验收需另立记录，含真实现场标定及方案调整。','verification/README.md'),
         ('CONSUME','工艺材料','指定螺纹处理、防松、封护、防腐与辅助消耗','按逐件工艺采购。处理好与塑料、气阀和真空回路的相容性。','assembly/README.md'),
         ('LOGISTICS','包装物流','周转、防静电包装、运费与运输吊装','重型台架分批估算。含税口径统一，不再叠加分项已含的运费。','support/README.md')]
        for tag,short,label,note,src in local:
            self.add('SITE-'+tag,'现场范围','集成报价',label,'项',1,src,short,note)
    def output(self):
        OUT.mkdir(parents=True,exist_ok=True)
        keys=sorted(self.meta,key=lambda k:(self.meta[k][0],self.meta[k][1],k))
        assert all(self.count[k]['KIT']>=max(self.count[k].values())>0 for k in keys)
        for sku in keys:assert re.fullmatch(r'[a-zA-Z0-9._+\-]+',sku),sku
        assert PLANS==VARIANTS
        protect(OUT/'RFQ.csv')
        save('Variants.csv',['SKU','分类','条件','名称或规格','单位',*PLANS,'加一块S2样板','加一块FIO样板'],
            [[key,*self.meta[key],*[fmt(self.count[key][p])for p in PLANS],self.article[key]['S2'],self.article[key]['FIO']]for key in keys])
        save('Trace.csv',['SKU','分组','源表','位号或图号','说明','几何或补充依据','KIT净用量',*PLANS],
            sorted(self.origin,key=lambda r:r[0]))
        save('Rails.csv','SKU 母料 锯切号 起点_mm 终点_mm 净长_mm 锯缝_mm 余长_mm 零件文件'.split(),self.work)
        save('Replaced.csv','原表 原件 引用数量 处理'.split(),self.traces)
        save('Boards.csv','SKU 板 MPN 品牌 立创编号 封装 工序 位号 数量 预算单价_元 预算小计_元 链接'.split(),self.chips)
        save('Catalogue.csv','SKU 币种 参考单价 口径 目录'.split(),self.money)
        dirs=defaultdict(list)
        for sku,_,src,ref,_,doc,*_ in self.origin:
            for file in (src,doc):
                if file:dirs[sku].append(file)
        ids={v[0]:fingerprint(v)for v in rows('procurement/Variants.csv',True)}
        save('RFQ.csv',['SKU','分类','名称或规格','单位','条件','KIT备料','依据','用量版号',*FIELDS],
            [[k,self.meta[k][0],self.meta[k][2],self.meta[k][3],self.meta[k][1],
              fmt(self.count[k]['KIT']),next((p for p in dirs[k]if p.lower().endswith(('.step','.dxf','.zip'))),dirs[k][0]),
              ids[k],*['']*len(FIELDS)]for k in keys])
        total=Counter()
        for k,ccy,value,*_ in self.money:total[ccy]+=self.count[k]['KIT']*value
        self.audit.update(scope='One F+H+CP workcell with Q1-C, W01E and the V02E head. Commissioning scopes included as lump sum lines. No sales offer, order or physical validation.',
            lines_by_setup={p:sum(self.count[k][p]>0 for k in keys)for p in PLANS},
            listed_items_only={k:fmt(v)for k,v in total.items()})
        assert total=={'USD':920,'EUR':1188}
        (OUT/'Check.json').write_text(json.dumps(self.audit,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
        print(self.audit,flush=True)
def main():
    b=Buy();b.station();b.panels();b.frame();b.boards();b.leads();b.packages();b.output()
if __name__=='__main__':main()
