"""Single external wire kit. The on-arm trims replace the corresponding Q1-C blanks."""
from collections import defaultdict
import json,math
from .tap_bill import one,issue,BASIS,plus,detail,lengths,read_runs,D,read,TOP,save,floor
from .tap_fourth import four,increments
from .drive_cell import DEST as P,MODS,trunk
from .tap_y22 import POWER,label
from .cabinet_runs import drops,ceil5
from .dynamics import EXTRA
from .tap_length import refs
from a350.vision import write
SERVICE=('EM','SL7','SL8','AH3','AH4','AH5','AHLOCK','AHUNLOCK')
def wrist(a):
    x=lengths('Y22');z=lengths('Y21')
    p=read_runs();g=increments()
    for k in POWER:
        yield detail(k,'',a[k].measured+x[label(k)],p0=p[k].length(),growth=g[k],flex=1)
    for h in 'HL':
        yield detail('C02-B',h,a['C02-B'].measured,z['Y21-B-'+h]+x['Y22-A-'+h],2,g['C02-B'],flex=1)
        yield detail('C02-C',h,x['C02-C'],x['Y22-B-'+h],1)
        yield detail('C02-S2',h,x['C02-S2'],x['Y22-S-'+h],1)
def slip():
    # No credit for smaller travel. Report the updated change on P2/P3,
    # retaining Q1-C excursions as a floor including the fixed entry zones.
    ref=refs()
    prev={r[0]:r for r in read(D/'Travel.csv')[1:]}
    moves={}
    for folder in ('Bus1','Y21'):
        for r in read(TOP/folder/'Growth.csv')[1:]:
            tag,k=r[:2]
            if k=='C01':k='C01-C'
            elif k=='C02':k='C02-A'
            assert (tag,k)not in moves
            moves[tag,k]=r
    sweep=defaultdict(float)
    extra=defaultdict(float)
    for tag,k,lo,hi,width in read(D/'Allowance.csv')[1:]:
        u=moves.pop((tag,k),None)
        add=float(hi)
        if u:
            width=max(float(width),float(u[8]))
            if k in SERVICE:
                # Allow 0.1 mm beyond the positive offset for the numerical
                # envelope, including the rounded source lengths.
                add=max(add,float(u[6])-ref[tag].L+.10)
        extra[k]+=max(0.,add)
        sweep[k]+=float(width)
    assert not moves,moves
    tr=[];service=[];aux={}
    for k,(name,tags,base,excursion,target)in prev.items():
        travel=plus(max(float(excursion),sweep[k]))
        # The installed C01-B now stops on P1. Still retain the older P2
        # excursion in the conservative numerical budget, not in its route.
        path='P1'if k=='C01-B'else tags
        tr.append([k,path,float(excursion),travel,int(target),max(int(target),ceil5(travel+3.))])
        if k not in SERVICE:continue
        b=BASIS[k]
        orig=float(b[6])
        diff=plus(max(extra[k]-orig,0.))
        need=plus(float(b[11])+diff)
        blank=int(b[13])
        assert blank>=need,(k,blank,need)
        service.append([k,orig,round(orig+diff,4),diff,need,blank,floor(blank-need,4)])
        aux[k]=diff
    assert set(aux)==set(SERVICE)
    save('Travel','线名 所经区段 Q1C行程_mm 各段取大累计_mm Q1C退让_mm 冷样退让目标_mm',tr,P)
    save('Uncut','线名 原正偏置_mm 复算正偏置_mm 追加预算_mm 修正总需_mm 保留料长_mm 其余_mm',service,P)
    return aux
def stubs():
    rows=[]
    for key,tap,pair in [('C01-S1','Y11','M1'),('C01-S2','Y12','M2D'),
                             ('C02-S1','Y21','M4'),('C02-S2','Y22','M6')]:
        q=lengths(tap)
        a,b=(q[tap+'-S-'+k]for k in 'HL')
        c=q[key]
        # Measure from splice centre, not the cut end buried in the sleeve.
        longest=plus(7.+max(a,b)+c)
        rows.append([key,tap,pair,7,a,b,c,longest,floor(300.-longest,3)])
    assert all(r[-1]>0. for r in rows)
    save('Spurs','支线 分接 尾套 压点到护套口_mm 单芯H_mm 单芯L_mm 成对段_mm 外部较长_mm 至300的余量_mm',rows,P)
def power(cuts):
    results=drops(cuts)
    old={int(r[0]):r for r in read(D/'BranchPower.csv')[1:]}
    for r in results:
        assert int(cuts['48-'+str(r[0])][8])==round(r[2]*1000)
        r[8]=float(old[r[0]][5])
    save('BranchPower','轴 电机 单程备料_m 预算_A 候选熔体_A 往返压降_V 线损_W 占48V百分比 Q1C压降_V',results,P)
def mass(lines,aux):
    # The 18 g placeholder in Q1-C is replaced. Value estimates for the sleeve,
    # new supports, sealed splices and hardware are kept separate from wire.
    from .tap_base import reference
    from .geometry import props
    lengths_={}
    for r in lines:
        k=r[1]
        mm=0. if k in ('AX-01','AX-02','C01-A','C01-S1')else sum(r[5:10])
        lengths_[k]=max(lengths_.get(k,0.),mm)
    rows=[]
    for k,group,L,rate,m in read(D/'Moving.csv')[1:]:
        if group=='tap':continue
        q=max(float(L)+aux.get(k,0.),lengths_.pop(k,0.))
        rows.append([k,group,plus(q),float(rate),plus(q*float(rate)*.001),'沿用较大预算'])
    assert not lengths_,lengths_
    for k in ('Y12','Y22'):
        cover=json.loads((TOP/k/'Cradle.json').read_bytes())['added_PA12_g']
        rows.append([k,'PA12',0.,0.,plus(cover),'相对原夹座增加'])
    for tag in ('Y11','Y21'):
        for r in read(TOP/tag/'Printed.csv')[1:]:
            if r[0]=='K17Y':continue
            n=2 if tag=='Y11'else 1
            rows.append([r[0],'PA12',0.,0.,plus(n*float(r[8])),f'{n} 件随动'])
    # Two caps each with one complete fastener set. Deliberately budget
    # the sealed splice envelope as solid copper in addition to the wire.
    g=sum(props(s)[0] for k,s,_ in reference()if k[-1].isdigit())*.0079*2
    rows.extend([['Y12 Y22','fasteners',0.,0.,plus(g),'共四组，按 CAD 实体和 7.9 g/cm³ 估算'],
       ['Y12 Y21 Y22','sealed',0.,0.,plus(6.*math.pi*2.65**2*14*.00896),'六个实心铜等体积占位，已另留导线'],
       ['Y12 Y21 Y22','soft',0.,0.,9.,'每处分给软衬和扎带 3 g，待称重']])
    used=plus(sum(r[4]for r in rows))
    limit=round(sum(m for k,m,*_ in EXTRA if k.isdigit())*1000,3)
    assert used<limit,(used,limit)
    save('Moving','对象 组别 随动预算_mm 每米估算_g 预算_g 口径',rows,P)
    return dict(moving_estimate_g=used,lumped_g=limit,remaining_g=floor(limit-used,3))
def main():
    P.mkdir(exist_ok=True,parents=True)
    a=trunk(MODS)
    lines=[*one(a),*four(a),*wrist(a)]
    assert len(lines)==32
    cuts=issue(lines,P,all_items=True)
    assert len(cuts)==140
    steps={r[0]for r in lines}
    written=[]
    for k,r in cuts.items():
        why='Budget'if k in steps else 'Uncut'if k in SERVICE else 'Q1C'
        note='按导线展开较长芯配作'if why=='Budget'else r[10]
        written.append([*r[:5],r[7],r[8],r[9],why,note,r[11]])
    save('Cut','下料号 起点 终点 根或芯数 规格 维修预留_mm 每根或每对毛坯_mm 形式 依据 说明 备注',written,P)
    source=read(P.parent/'Q1C'/'Lines.csv')[1:]
    for before,r in zip(source,read(P/'Lines.csv')[1:],strict=True):
        if r[4]in steps:
            assert r[:5]+r[6:]==before[:5]+before[6:] and int(r[5])==cuts[r[4]][8],r
        else:
            assert r==before
            if r[4]in cuts:assert r[5]in (str(cuts[r[4]][8]),'现场'),r
    records=read(P.parent/'Q1C'/'CutRecord.csv')[1:]
    assert {r[0]for r in records}==cuts.keys()
    for r in records:
        assert not any(r[5:])
        r[1]=cuts[r[0]][8]
    template=P/'CutRecord.csv'
    if template.exists()and any(any(r[5:])for r in read(template)[1:]):
        raise FileExistsError('已填写的下料记录须单独存档。')
    save('CutRecord','下料号 Drive毛坯_mm 形式 使用该料的线号或管号 引用行数非数量 实物料号 实际下料规格和根数 实测路径_mm 端部余量 签收日期',records,P)
    power(cuts)
    stubs()
    aux=slip()
    summary=mass(lines,aux)
    q=json.loads((P/'Stock.json').read_bytes())
    q.update(**summary,cut_identifiers=len(cuts),lines=len(read(P/'Lines.csv'))-1,stocks=len(read(P/'Stock.csv'))-1,
            basis='Main kit follows the larger of each Q1-C blank and the recomputed centre paths rounded up to 5 mm. No cut-length credit for shortened paths. Moving mass checks the total allocation, not distribution or torque.')
    write(P/'Stock.json',q)
    print(q)
if __name__=='__main__':main()
