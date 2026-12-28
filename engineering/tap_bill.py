"""Reconcile the new trunk, finished motor runs and split single cores against Q1-C.

Reference geometry sets the minimum need, then add positive changes of each
active span, tip allowance, forming stock and repair reserve. Keep longer
previous blanks. Neither an arc length nor a printed length is a strip length.
"""
from collections import defaultdict
from math import ceil
from .flex_pack import D,read
from .tap_base import TOP,save
from .tap_drive import trunk
from .tap_stock import HALF,TIP
from .tap_y11 import incoming
from .tap_lead import floor
from .comb import read_runs
from .cabinet_runs import ceil5
from a350.vision import write
from a350 import spec
P=TOP/'Bus1'
TAKE=HALF+TIP
BASIS={r[0]:r for r in read(D/'Trim.csv')[1:]}
def lengths(group):
    return {k:float(a)for k,d,a,*_ in read(TOP/group/'Lengths.csv')[1:]}
def plus(x):return -floor(-x,4)
def detail(k,pole,route,opened=0.,ntips=0,growth=0.,p0=0.,flex=0.):
    r=BASIS[k];cab=float(r[3])+max(float(r[5]),0.)
    if cab==0.:assert not p0 or k=='C01-B'
    old=int(r[13]);spare=int(r[10])
    assert int(r[9])==20
    d=ntips*TAKE
    # Keep an additional millimetre on any moving main segment for small
    # numerical, clock and pose-to-curve differences. Never subtract stock.
    add=growth+float(flex)
    req=cab+p0+route+opened+d+add+10.+spare
    return [r[1],k,pole,*[plus(x)for x in (cab,p0,route,opened,d,add)],10,spare,plus(req),old]
def one(a):
    u=lengths('Y11');v=lengths('Y12');z=lengths('M3')
    p=read_runs();delta={k:float(r[5])for _,k,*r in read(P/'Growth.csv')[1:]}
    assert set(delta)=={'C01','AX-05','AX-06'} and 4.<delta['C01']<5.
    for j in range(1,7):
        k=f'AX-{j:02d}'
        body=u[k] if j<3 else a[k].measured+(v['M2-'+k]if j<5 else z['M3-'+k])
        yield detail(k,'',body,p0=p[k].length(),growth=delta.get(k,0.),flex=int(j>2))
    for h in 'HL':
        yield detail('C01-A',h,0.,u['Y11-A-'+h],1,p0=incoming().length())
        yield detail('C01-S1',h,u['C01-S1'],u['Y11-S-'+h],1)
        yield detail('C01-B',h,a['C01-B'].measured,u['Y11-B-'+h]+v['Y12-A-'+h],2,p0=u['C01-B'],flex=1)
        yield detail('C01-S2',h,v['C01-S2'],v['Y12-S-'+h],1)
        yield detail('C01-C',h,a['C01-C'].measured+z['M3-C01-C'],v['Y12-B-'+h],1,growth=delta['C01'],flex=1)

def issue(lines,here,all_items=False):
    head,*base=read(D/'Cut.csv')
    cuts={r[0]:r.copy() for r in base}
    bag=defaultdict(list)
    for row in lines:bag[row[0]].append(row)
    assert len(bag)*2==len(lines) and all(len(z)==2 for z in bag.values())
    diff=[]
    for k,items in bag.items():
        was=int(cuts[k][8])
        need=max(a[11]for a in items)
        now=max(ceil5(need),was)
        crit=max(items,key=lambda x:x[11])
        for b in items:
            assert b[12]==was
            b.extend([now,floor(now-b[11],4)])
        diff.append([k,was,now,now-was,crit[1]+crit[2],need,floor(now-need,4)])
        cuts[k][8]=now
        cuts[k][10]='按材料展开表较长一芯备料'
    save('Budget','下料号 线名 极性 柜侧含穿台_mm P0段_mm 臂或支路成束段_mm 分出单芯_mm 分接内_mm 运动增加含余量_mm 修形_mm 维修预留_mm 需量_mm Q1C毛坯_mm 新毛坯_mm 其余_mm',lines,here)
    save('Change','下料号 Q1C每根_mm 新每根_mm 每根增量_mm 决定芯 需量_mm 毛坯余量_mm',diff,here)
    live=[]
    lh,*wire=read(spec.ROOT/'assembly'/'Q1C'/'Lines.csv')
    for row in wire:
        if row[4] in bag:
            assert int(row[5])==int(next(a[8]for a in base if a[0]==row[4]))
            row[5]=cuts[row[4]][8]
            live.append(row)
        elif all_items:live.append(row)
    assert len(live)==(273 if all_items else len(lines))
    save('Lines',' '.join(lh),live,here)
    sh,*stock=read(D/'Stock.csv')
    amounts=[]
    for k,name,n,mm,qty,_,__,parts,note in stock:
        if not all_items and not set(parts.split()).intersection(bag):continue
        net=sum(int(cuts[i][8])for i in parts.split())
        new=max(float(qty),ceil(net*22/10000.)/2)
        amounts.append([k,name,n,net,new,float(qty),round(new-float(qty),2),parts,note])
    save('Stock','行 物料 件数 本整机需求_mm 含损耗备料_m Q1C采购_m 比Q1C增购_m 对应下料 说明',amounts,here)
    note=dict(key_count=len(bag),piece_count=len(lines),altered=[r[0]for r in diff if r[3]],
          affected_boards=0,tip_trial_mm=TIP,opaque_half_mm=HALF,
          changed_stock_metres={r[0]:r[6]for r in amounts if r[6]},reference='Q1-C | wiring/Wrist/Cut.csv',
          scope='Keep longer previous blanks. Measure terminals, twist, actual stock, strain relief, pigtails and service movement on cold samples. No automatic cutting.')
    write(here/'Stock.json',note)
    print(note,flush=True)
    return cuts
def main():
    a=trunk()
    lines=list(one(a))
    issue(lines,P)
    h,*ext=read(TOP/'Y11'/'Extras.csv')
    rows=ext.copy()
    rows.extend([['MAKE-K19',-1,'件','MAKE-K19','保留 K19.01 与 .02 两根 M4×25'],
                 ['MAKE-K19Y',1,'件','新增','PA12 SLS，肩部用 K19Y.step']])
    for k,n,u,v,f in ext[2:]:
        rows.append([k,n,u,'Y12 · '+v,f])
    save('Extras',' '.join(h),rows,P)
if __name__=='__main__':main()
