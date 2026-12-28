"""Derive the Drive purchasing schedule from the unmodified Q1-C programme."""
from collections import Counter,defaultdict
from decimal import Decimal as D
import csv,json
from .procurement import protect,fmt
from a350.quote import BASE,VARIANTS,FIELDS,read,fingerprint,master,calculate
from a350.spec import ROOT
from a350.vision import write
OUT=BASE/'Drive'
KIT=ROOT/'assembly'/'Drive'
TAB='assembly/Drive/'
TAPS='wiring/Taps/'
COMMON=('Y11','Y12','Y22')
def save(folder,name,head,rows):
    with (folder/(name+'.csv')).open('w',encoding='utf-8-sig',newline='')as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow(head)
        for row in rows:
            assert len(row)==len(head),(name,row)
            w.writerow(row)
def detail():
    # Changes per station apply equally to every fixture. No additional PCB.
    changes=[]
    def add(k,n,u,category,condition,desc,part,src):
        assert (ROOT/src).is_file(),src
        changes.append([k,n,u,category,condition,desc,part,src])
    for old,tag,y,label in [('K17','K17-2','Y11','底座下座'),('K19','K19','Y12','肩部线夹外盖'),
                            ('K16','K16','Y22','前臂外半夹')]:
        add('MAKE-'+old,-1,'件','加工件','减去',tag+' 原座',y,'mechanical/STEP/'+old+'.step')
        add('MAKE-'+old+'Y',1,'件','加工件','按图询价',old+'Y '+label+' · PA12 · SLS',y,TAPS+y+'/'+old+'Y.step')
    for k,n in [('K23A','双槽座'),('K23B','上盖'),('K23C','护瓦')]:
        add('MAKE-'+k,1,'件','加工件','按图询价',k+' '+n+' · PA12 · SLS','Y21',TAPS+'Y21/'+k+'.step')
    add('MAKE-K17Z',3,'件','加工件','按图询价','K17Z 防反上盖 · PA12 · SLS',' '.join(COMMON),TAPS+'Y11/K17Z.step')
    def aux(k,n,unit,desc,tag='Y11 Y12 Y21 Y22',cat='线端',state='样件',src='Y11'):
        add(k,n,unit,cat,state,desc,tag,TAPS+src+'/Extras.csv')
    for k,desc in [('ISO-SH3-16','ISO 4762 M3×16'),('Y11-W3','DIN 125 A，3.2/7 × 0.55，A2'),
                   ('Y11-N3','DIN 985，M3 对边 5.5，高 4，自锁，A2')]:
        aux(k,6,'件',desc,' '.join(COMMON),'紧固件','选配')
    aux('SPL-41975',8,'压点','TE 41975 候选 · 每个三通的两极分别压接，核实线规组合与模具')
    aux('TF-309-10160',8,'段','TF21 入端增厚，剪前实量，不能越过封护边界')
    aux('TA-318-40400',8,'段','TA42 外封，缩后含胶外包络 Ø5.3 × 14 内，试缩确定下料')
    aux('Y11-LINER',6,'套','封护软衬，每极上下对合一套，按样件配作',' '.join(COMMON),'装配辅料')
    aux('Y21-FIT',1,'套','主束软衬及两处封护衬片，按实物配作','Y21','装配辅料',src='Y21')
    aux('BAND-118-00137',2,'条','T18LOS-AS 候选 · 装后核带头与带尾','Y21','装配辅料',src='Y21')
    return changes
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    protect(OUT/'RFQ.csv')
    extra=detail()
    vh,*base=read(BASE/'Variants.csv')
    th,*m=read(BASE/'Trace.csv')
    rh,*qr=read(BASE/'RFQ.csv')
    lh,*lr=read(BASE/'Lots.csv')
    stock={r[0]:r for r in read(KIT/'Stock.csv')[1:]}
    assert all(float(s[6])==0. for s in stock.values())
    v={r[0]:r.copy()for r in base};sources={r[0]:r[6]for r in qr}
    old={r[0]:D(r[vh.index('KIT')])for r in base}
    total=len(VARIANTS)
    change={r[0]:r[1]for r in extra}
    assert len(change)==len(extra)
    audit=[]
    for k,n,u,cat,term,name,tag,src in extra:
        if k not in v:
            assert n>0
            v[k]=[k,cat,term,name,u,*['0']*(total+2)]
            sources[k]=src
        else:assert (v[k][1],v[k][4])==(cat,u)
        for j in range(5,5+total):
            v[k][j]=str(int(v[k][j])+n)
            assert int(v[k][j])>=0
        vals=v[k][5:5+total]
        audit.append([k,tag,u,old.get(k,0),n,vals[-1],vals[-2],name,src])
        if not int(vals[-1]):
            assert set(vals)=={'0'}
            del v[k]
        if n>0:
            m.append([k,'随线分接',TAB+'Extras.csv',tag,name,src,n,*[n]*total])
    # Only the unmodified K17-1 remains. Remove all other replaced entries.
    for r in m:
        k=r[0]
        if k=='MAKE-K17':
            r[3:]=['K17-1','仅保留一只原件，K17-2 改为 K17Y',r[5],1,*[1]*total]
        if k=='SITE-WIRE':
            v[k][3]='未单列的封护与应力释放、护套、线号、加工和试制损耗'
            r[4]='扣除分接套、八处热缩、衬片及两条扎带。工装与样品耗损另核。'
        if k in stock:
            r[6]=fmt(D(stock[k][3])/1000)
        for col in [2,5]:r[col]=r[col].replace('wiring/Wrist/Cut.csv',TAB+'Cut.csv').replace('wiring/Wrist/Stock.csv',TAB+'Stock.csv')
    trace=sorted([r for r in m if r[0]in v],key=lambda x:x[0])
    for k in v:sources[k]=sources[k].replace('wiring/Wrist/Cut.csv',TAB+'Cut.csv').replace('wiring/Wrist/Stock.csv',TAB+'Stock.csv')
    rows=sorted(v.values(),key=lambda r:(r[1],r[2],r[0]))
    save(KIT,'Extras','SKU 使用处 单位 原KIT 差额 新KIT 新C6 说明 依据'.split(),audit)
    save(OUT,'Variants',vh,rows)
    save(OUT,'Trace',th,trace)
    save(OUT,'RFQ',rh,[[k,cat,name,u,term,amount[total-1],sources[k],fingerprint(v[k]),*['']*len(FIELDS)]for k,cat,term,name,u,*amount in rows])
    lot=[]
    for group,k,name,u,qty,term,src in lr:
        if k not in v:continue
        if k in change:
            assert group.startswith('07')
            qty=str(int(qty)+change[k])
        if k=='SITE-WIRE':name=v[k][3]
        lot.append([group,k,name,u,qty,term,sources[k]if 'wiring/Wrist/'in src else src])
    for k,n,u,cat,term,name,tag,src in extra:
        if k not in old:lot.append(['07 其余物料和工序',k,name,u,n,term,src])
    save(OUT,'Lots',lh,sorted(lot,key=lambda r:(r[0],r[1])))
    counts=defaultdict(Counter)
    for r in trace:
        for key,val in zip(VARIANTS,r[7:],strict=True):counts[r[0]][key]+=D(val)
    sums=Counter()
    for _,k,_,_,qty,_,src in lot:
        assert (ROOT/src).is_file(),src
        sums[k]+=D(qty)
    data=master(drive=True)
    assert data.keys()==v.keys()==counts.keys()==sums.keys()
    for k,r in data.items():
        assert (ROOT/sources[k]).is_file(),(k,sources[k])
        assert all(counts[k][plan]==r[plan]for plan in VARIANTS),k
        assert r['KIT']==sums[k] and min(r[plan]for plan in VARIANTS)>=0
        assert r['KIT']==old.get(k,0)+change.get(k,0)
    summary={}
    for plan in VARIANTS:
        note=calculate(plan,drive=True)
        assert note['total_CNY']is None and note['open_lines']==note['part_lines']
        summary[plan]=note['open_lines']
    out=dict(lines_by_setup=summary,extra_rows=len(extra),stock_metres_changed=False,
       base_folder='procurement',assembly='assembly/Drive',check='All quantities reconciled to source allocations and the phased KIT. M01 and field items still require confirmation.')
    write(OUT/'Check.json',out)
    print(out)
if __name__=='__main__':main()
