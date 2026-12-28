"""Derive station make items directly from the Drive order and delivered CAD.
No dependence on files belonging to the outgoing variants. Local millimetres.
"""
import csv,math,json,hashlib
from collections import defaultdict, Counter
from dataclasses import dataclass,field
from functools import lru_cache
from pathlib import Path
import numpy as np
from a350.spec import ROOT
from .part_data import Item,Bore,read,catalog
from .projection import model
from .shop import ORDER,HOLD,CRIT,state,spec,SPECS,clean,main_note
from .qc_request import sha,write

OUT=ROOT/'fabrication'/'Drive'
BUY=ROOT/'procurement'/'Drive'
TR=ROOT/'wiring'/'Transfer'
P=ROOT/'mechanical'
CAB=ROOT/'wiring'/'Cabinet'
SUP=ROOT/'support'
DRAWS=P/'Drawings'
VARS=('P11','P11-2','P11-3','P11-4','100g','200g','300g','B99-S2','B99-FIO','C6','KIT')
GROUPS={
    '01':'关节、支承和法兰','02':'外覆与随动支承','03':'工具和停放座','04':'工件与载具',
    '05':'台面、定位与相机','06':'控制盒与接线板','07':'柜板和气路支承','08':'穿台和线夹',
    '09':'机架板件和压套','10':'方管、导轨与线槽'}
PROFILE=tuple(['F%02d'%i for i in range(1,10)]+['R02','R03']+['CR%d'%i for i in range(1,7)]+['C%d'%i for i in range(81,91)])
FOLDERS={
    'CNC':'CNC','车铣':'Turn','机加工':'CNC','SLS':'SLS','MJF':'MJF','FDM':'FDM','切割':'Flat',
    '实配':'Shim','方管':'Tube','导轨':'Rail','线槽':'Duct'}
EXCLUDE={'A62','K16','K19','W01','W03','V02','V03','R01','W30'}
VENDOR=HOLD|set('W01E A62Q Q61 Q62 Q63'.split())
QUALITY=dict(SPECS, J=('留量毛坯','C61M 清粉后按 C61 成品加工。先核四耳留量与贴合，位置从同一组基准转移。'),
             X=('机架配作','先核定承重、锚固、排气与焊接工艺。孔位与贴面按实际钢架成组配作，涂装后复量。'),
             U=('线槽截料','底槽同盖配切。先核实货槽宽、冲孔、扣合与端部空间。孔仅限底壁，盖板另放。'))
@lru_cache(None)
def table(file):
    return read(ROOT/file)
def volume(g):
    return float(g['vol'])
def hh(idx,x,y,z,d,h,side='+Z',thread='',note='',blind=False,cb=0.,cd=0.):
    v=np.eye(3)['XYZ'.index(side[-1])]*(1 if side[0]=='+'else -1)
    return Bore(idx,np.array([x,y,z],float),v,float(d),float(h),thread,'盲'if blind else'通',float(cb),float(cd),note)
def feature(k,p):
    out=[]
    def add(*a,**kw):out.append(hh(len(out)+1,*a,**kw))
    if k=='T13':
        z=p['limits'][1][2]
        for y in (-3.5,3.5):add(0,y,z,3.5,z,note='平面共用，厚度实选')
    if k in ('K17Y','K17Z'):
        if k=='K17Y':
            for y in (-19,19):add(0,y,56,4.6,56)
            for y in (-16.5,16.5):add(34,y,40.25,3.4,5.45,note='至反面六角窝底')
        else:
            for y in (-16.5,16.5):add(34,y,44.65,3.4,4.4)
            add(34,-10.25,44.65,3.5,4.4,note='防反键孔')
    if k=='K16Y':
        for y in (-22.5,22.5):add(0,y,-26,3.5,13,'-Z')
        for z in (-41.5,-8.5):add(42,25,z,3.4,5.45,'+Y',note='至反面六角窝底')
    if k=='K19Y':
        for y in (-19,19):add(0,y,17,4.5,17)
        for z in (-12.3,20.7):add(-37.3,-20.65,z,3.4,5.45,'-Y',note='至反面六角窝底')
    if k=='W01E':
        for seq,group,x,y,z,face,d,h,t,c,u,msg in table('mechanical/Reach/Holes.csv'):
            add(x,y,z,d,h,face,'M'+t if int(t)else'',msg.replace('K17 K18','K17 / Y11、K18'),cb=c,cd=u)
            assert int(seq)==len(out)
    if k=='W30-F':
        for n,x,y,d,h,key in table('support/W30-F.csv'):
            assert key=='THRU'
            add(x,y,-86,d,h,note=n)
        for n,x,y,z,way,d,h,t,*_ in table('wiring/Transfer/Taps.csv'):
            assert way=='+Z'and t.startswith('M4')
            add(x,y,z,d,h,'-Z','M4',n+' 反面，实配有效旋入 5.2',True)
    if k in ('C61','C62','PB2L','V02E','V03E','PB1','PB2','PB3','WB1'):
        f='mechanical/'+('B99'if k in ('PB1','PB2','PB3','WB1')else'C6')+'/Drilling.csv'
        out=[Bore.parse(r)for r in table(f)if r[0]==k]
    if k=='PB3':
        for h in out:h.note='有效牙 7.5'
    if k in ('A62Q','Q61','Q62','V09','V10'):
        f='wiring/Light/Drill.csv'if k[0]=='V'else'mechanical/Interface/Drill.csv'
        out=[Bore.parse(r[:12]+['','',r[-1]])for r in table(f)if r[0]==k]
    if k in ('CP01','CP02'):
        for code,seq,n,u,v,d,t in table('wiring/Cabinet/Panel-Holes.csv'):
            if k==code:
                add(u,-float(v),0,d,6,thread=''if t=='THRU'else t,note=n)
                assert len(out)==int(seq)
    if k in ('CA1','CA2','CA4','CA5','CA6','CA7','R01-V'):
        import ezdxf
        if k=='R01-V':out=[Bore.parse(r)for r in table('wiring/Rack/Drilling.csv')if r[0]=='R01']
        plate=ezdxf.readfile(CAB/'DXF'/(k+'.dxf'))
        assert plate.units==4
        z=p['limits'][1][2]
        for e in plate.modelspace().query('CIRCLE'):
            x,y=tuple(e.dxf.center)[:2];d=e.dxf.radius*2
            old=[h for h in out if np.linalg.norm(h.position[:2]-[x,y])<1.e-4]
            if old:
                assert k=='R01-V'and abs(d-old[0].d)<1.e-4
                continue
            if k=='CA7':
                assert e.dxf.layer=='TAP_M3_BOTH_D12'
                for face,H in [('+Z',z),('-Z',0.)]:
                    add(x,y,H,d,12,face,'M3','各端盲孔，有效牙按实物螺钉核定',True)
            elif k=='CA4':
                assert e.dxf.layer=='TAP_M4'
                add(x,y,0,d,z,'-Z','M4')
            else:
                assert e.dxf.layer=='THRU'
                add(x,y,z,d,z)
    if k=='CR7':add(0,0,11,4.5,11)
    if k in ('H01','H02','H03'):
        from a350.transfer_spec import GROUPS as splits
        b=splits[{'H01':'P0','H02':'D','H03':'V'}[k]][1]
        for x in (-b,b):add(x,10,14,4.5,14)
    if k in ('H04','H05'):
        z=p['limits'][1][2]
        for x in (-25,25):add(x,0,z,4.5,14)
        for x in (-10,10):add(x,0,.25,3.3,13,'-Z','M4','实牙至少 10.5',True)
    if k=='H06':
        for x in (-10,10):add(x,0,.25,4.5,10.25)
    if k=='F10':
        for y in (-12,70):add(-36,y,12,14,12,note='预留，先核地脚')
    if k=='F15':add(0,0,12,5,12,thread='M6',note='M6×1–6H')
    if k=='F16':add(0,0,40,9,40)
    if k in PROFILE and k.startswith('F'):
        cuts={tuple(r[-2:])for r in table('support/SHS.csv')if k==r[2]}
        (vents,thru),=cuts
        for x in vents.split(' / '):add(x,0,-20,6,3,'-Z',note='排气，仅穿近壁')
        if thru:
            for x in thru.split(' / '):add(x,0,20,16.2,40,note='压套，贯穿两壁')
    if k in ('R02','R03'):
        out=[Bore.parse(r)for r in table('wiring/Rack/Drilling.csv')if r[0]==k]
    if k in PROFILE and k.startswith('C'):
        row,=[r for r in table('wiring/Cabinet/Linear.csv')if r[0]==k]
        h=1 if k.startswith('CR')else 2
        for x in row[6].split():add(x,0,h,row[7],h,note='只穿底壁')
    return out

def group(k):
    if k in PROFILE:return '10'
    if k[0]=='F'or k=='W30-F':return '09'
    if k[0:2]=='G-'or k[0]=='H':return '08'
    if k.startswith(('CA','CR','CP')):return '07'
    if k[0]in 'ER':return '06'
    if k[0]in 'WV':return '05'
    if k[0]in 'PC':return '04'
    if k[0]in 'MTD':return '03'
    if k[0]in 'KQ':return '02'
    if k[0]in 'AB':return '01'
    raise ValueError(k)
@dataclass
class Record:
    item:Item
    sku:str
    quantities:tuple
    kind:str
    guide:str
    original:bool=False
    assets:list=field(default_factory=list)
    @property
    def zone(self):return group(self.item.code)
    @property
    def lot(self):return FOLDERS[self.item.process]
    @property
    def qclass(self):
        p=self.item;k=p.code
        if k in PROFILE:return 'X' if k[0]=='F'else'D' if p.process=='导轨'else'U'
        if k=='W30-F':return 'H'
        if k[0]=='F':return 'X'
        if k in ('W01E','A62Q','PB1','PB2L','PB2','PB3','V02E','V03E'):return 'P'
        if k in ('C62','C63','T13'):return 'L'
        if k=='C61':return 'J'
        return spec(p)
    @property
    def status(self):
        k=self.item.code
        if k in VENDOR:return '待快换认可图'
        if k in ('T13',):return '实测选厚'
        if k in PROFILE:return '按母料截取'
        if self.zone=='09':return '核台架后配作'
        if self.original:return state(self.item)
        return '试配首件'if self.kind!='配作'else '配对首件'
    @property
    def master(self):
        if self.item.code=='T13':return 'mechanical/Grip/T13.dxf'
        return self.item.rel
    def sort(self):
        k=self.item.code
        return (self.zone,PROFILE.index(k)if k in PROFILE else 0,k)
    def add(self,role,f):
        f=Path(f)
        path=f.relative_to(ROOT).as_posix()if f.is_absolute()else f.as_posix()
        if role!='正反面同图':assert (ROOT/path).is_file(),(self.sku,role,path)
        assert all(v[1]!=path for v in self.assets)
        self.assets.append((role,path))
def assets(r):
    k=r.item.code
    if k=='T13':
        r.add('平面轮廓',r.master)
        r.add('选配表','mechanical/Grip/Setting.csv')
        # Do not release a default thickness to the cutting shop.
        return
    r.add('成品模型'if k not in PROFILE else '锯切参考',r.master)
    if k=='C61':
        r.add('打印毛坯','mechanical/C6/Stock/C61M.step')
        r.add('打印网格','mechanical/C6/Stock/C61M.stl')
    if r.lot in ('SLS','FDM'):
        src=ROOT/r.master
        stl=src.with_suffix('.stl')
        if not stl.exists():stl=src.parent.parent/'STL'/(k+'.stl')
        if not stl.exists():stl=src.parent/'STL'/(k+'.stl')
        r.add('打印网格',stl)
    from .profiles import SHEET,MILL
    if k in SHEET|MILL:
        r.add('平面轮廓',P/'Profiles'/('Sheet'if k in SHEET else'Turn')/(k+'.dxf'))
    elif k in ('W01E','W30-F'):r.add('正反面同图',OUT/'DXF'/(k+'-XY.dxf'))
    else:
        opt=r.item.file.parent.parent/'DXF'/(k+'.dxf')
        if opt.is_file():r.add('配套平面',opt)
    if k=='C63':r.add('盖板图案','mechanical/C6/A350-C6-Labels.pdf')
def make(only=()):
    v=table('procurement/Drive/Variants.csv')
    trace=defaultdict(list)
    for r in table('procurement/Drive/Trace.csv'):trace[r[0]].append(r)
    with (BUY/'Variants.csv').open(encoding='utf-8-sig')as f:
        assert tuple(next(csv.reader(f))[5:16])==VARS
    orders={a[0].split('-',1)[1]:a for a in v if a[1]=='加工件'}
    library={r[0]:r for r in table('mechanical/Drawings/Index.csv')}
    common=set(library)&set(orders)
    if only:common&=set(only)
    old=catalog(common)if common else {}
    assert not EXCLUDE&orders.keys()
    if not only:assert set(library)-common==EXCLUDE|{'R02','R03'}
    result=[]
    for k,r in orders.items():
        if only and k not in only:continue
        sku=r[0];desc=r[3].split(' · ')
        assert desc[0].startswith(k+' ')and r[4]=='件'
        label=desc[0][len(k)+1:]
        q=tuple(map(int,r[5:16]))
        evidence=trace[sku]
        src=evidence[0][5]
        note=evidence[0][4]
        if k=='T13':
            name=ROOT/'mechanical/Grip/T13-350.step'
            mat,method='SUS304','实配'
            assert sum(int(line[6])for line in evidence)==0 and q==(2,)*len(VARS)
        else:
            mat,method=desc[1:]
            assert all(sum(int(row[7+i])for row in evidence)==qty for i,qty in enumerate(q)),(k,q)
            assert all(a[5]==src for a in evidence)
            name=P/'C6'/'STEP'/(k+'.step')if k in ('C61','C63')else ROOT/src
        if k in common:
            p=old[k]
            assert p.file==name and p.key==library[k][-1],(k,p.rel,src)
            assert p.metal==mat and p.process==method,(k,p.metal,mat,p.process,method)
            p.count=q[-1]
        else:
            m=model(name)
            p=Item(k,label,q[-1],method,mat,0.,note,name,feature(k,m),m)
        for h in p.bores:
            h.note=h.note.replace('K15/K16','K15/K16Y').replace('A62 有效','A62Q 有效')
        result.append(Record(p,sku,q,r[2],note,k in common))
    shs=table('support/SHS.csv')
    stock={r[0]:r for r in table('support/Stock.csv')}
    rails={r[2]:r for r in table('procurement/Rails.csv')}
    for k in PROFILE:
        if only and k not in only:continue
        if k[0]=='F':
            f=SUP/'STEP'/(k+'.step')
            row,=[r for r in table('support/Parts.csv')if r[0]==k]
            batch=[a for a in shs if a[2]==k]
            assert len(batch)==int(row[2])
            sku='/'.join(sorted({'SHS-'+stock[a[0]][2]for a in batch}))
            label=row[1];mat='S355J2H'
            method='方管';n=len(batch)
            msg='锯号  '+'、'.join(a[0]for a in batch)+'。40×40×3。'
        else:
            row=rails[k];sku=row[0];f=ROOT/row[-1]
            n=1
            method='线槽' if k[1].isdigit()and k[0]=='C'else'导轨'
            mat='PVC' if method=='线槽'else'钢'
            label=row[1].split(' /')[0]+'    '+method+' '+row[5]
            msg=f'母料 {row[1]}。截取 {row[3]} 至 {row[4]}，净长 {row[5]}。'
        m=model(f)
        p=Item(k,label,n,method,mat,0.,msg,f,feature(k,m),m)
        result.append(Record(p,sku,(n,)*len(VARS),'截取',msg))
    result.sort(key=Record.sort)
    codes={r.item.code for r in result}
    assert len(codes)==len(result)
    if only:assert codes==set(only)
    else:assert len(codes)==170
    for r in result:
        p=r.item
        assert [h.id for h in p.bores]==list(range(1,len(p.bores)+1)),p.code
        assert all(h.face and h.d>0 and 0<=h.cd<h.depth and h.kind in ('通','盲')for h in p.bores)
        assets(r)
    return result
