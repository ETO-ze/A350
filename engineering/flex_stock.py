"""Q1-C. Single-table cut list for both cell layouts. No live connection.

Do not credit inner-radius shortening or consume the original crimp/repair
allowance. For active spans, sum the largest *positive* offset per span.
The special lengths of SL7 and SL8 start at the far backshell of the M8
pairs, not at the switches. The OEM pigtails are part of the master.
"""
from collections import defaultdict,Counter
import math
from .comb import read_runs
from .cabinet_runs import drops,ceil5
from .flex_pack import D,read,save
from a350.vision import write
from .dynamics import EXTRA
from a350 import spec as s
C=D.parent/'Cabinet'

def issue():
    nominal=read(C/'Cut.csv')[1:]
    assert len(nominal)==136
    base={k[0]:k for k in nominal}
    assert len(base)==136
    dist={r[0]:float(r[4])for r in read(D/'Route.csv')[1:]}
    reserve={r[0]:r for r in read(D/'Reserve.csv')[1:]}
    slip={k:(float(v),float(u),int(need))for k,_,v,u,need in read(D/'Travel.csv')[1:]}
    fan={r[0]:float(r[2])for r in read(D/'FanShape.csv')[1:]}
    comb=read_runs()
    to_clamp=sum(dist['P'+str(i)]for i in range(6))
    assert abs(to_clamp-2482.73)<.005
    ids=[k for k in base if k.startswith(('48-','C0','AH'))and not k.endswith('-R')]+['EM','SL7','SL8','ET']
    assert len(ids)==25
    device={'SL7':'接头 LS7 远端','SL8':'接头 LS8 远端'}
    mmg={'power':14.,'bus':12.,'thin':8.,'AH':8.5,'EM':45.,'SL':20.}
    mass=[];det=[];consumed=set()
    def one(k,core,row):
        upper=float(row[5]);under=float(row[6])
        if core in reserve:under=float(reserve[core][5])
        feed=core if core in comb else k[:3]if k in ('C01-A','C01-B','C02-A')else None
        m=v=0.
        if feed:
            wire=comb[feed]
            if k=='C01-B':m=wire.length(370.)-54.
            else:
                m=wire.length(0.,370.)-370. if k=='C01-A'else wire.length()-wire.end
                v=wire.tail-237.96
        if k in fan:upper=to_clamp+fan[k]
        elif k=='ET':upper=dist['ET']
        elif k in ('C01-A','C02-A'):assert k==core
        off,travel,need=slip.get(core,(0.,0.,0))
        if core in slip:consumed.add(core)
        added=m+off+max(v,0.)
        # 10 mm for forming/cut accuracy. Extra 10 for motor fan-out or
        # local CAN tails, or the 5 mm alternative MC-5 offset. No allowance
        # is a permission to leave a coil on a moving joint.
        branch=10 if k.startswith(('C0','48-'))or k=='AH5'else 0
        trim=10+branch
        spare=int(row[7]);orig=int(row[8])
        want=upper+under+added+spare+trim
        qty=max(orig,ceil5(want))
        if row[9]=='成品':assert qty==orig
        if k.startswith('48-'):name='power'
        elif k.startswith('C0'):name='thin' if k=='C01-S2'else 'bus'
        else:name=k[:2]
        moving=upper+off+branch
        if k in ('48-1','C01-A','C01-S1'):moving=0.
        elif k=='C01-B':moving-=54.
        elif feed:moving-=424.
        if k!='ET':mass.append([core,name,round(moving,4),mmg[name],round(moving*mmg[name]/1000,5)])
        det.append([core,k,upper,under,round(m,3),round(v,3),off,travel,need,trim,spare,
                    round(want,3),orig,qty])
        return [qty,upper,under,added,trim,spare]
    cuts={};change=[]
    for row in nominal:
        k=row[0];z=row.copy();cuts[k]=z
        if k not in ids:continue
        names=[i for i,v in reserve.items()if v[1]==k] if k.startswith('48-')else[k]
        assert len(names)==(2 if k.startswith('48-')else 1)
        data=[one(k,core,row)for core in names]
        # Red and black are kitted as a pair cut to the longer budget.
        qty,upper,under,extra,trim,spare=map(max,zip(*data))
        required=upper+under+extra+trim+spare
        qty=max(qty,ceil5(required))
        if k in device:z[2]=device[k]
        if k in ('EM','SL7','SL8'):
            z[4]='CF98.PLUS.01.08 成品候选'if k=='EM'else'CF98.PLUS.01.03 成品候选'
            z[10]='量至活动线末端出胶处，计柜内最长芯'
            z[11]='5 m 为插头护套以外的线长。按针号通断，不靠颜色猜。'
        if k=='ET':z[10]='T1 工具侧，加 10 mm 修形。最终按实配出线位置复切'
        if k.startswith('48-'):z[4]+='，动态外径 ≤2.30'
        if k.startswith('C0'):z[4]+='，对外径 ≤'+('2.10'if k=='C01-S2'else'2.60')
        z[5:9]=[round(upper,2),round(under,2),int(spare),qty]
        z.extend([round(extra,3),trim,round(qty-(upper+under+extra+trim+spare),3)])
        change.append([k,row[8],qty,qty-int(row[8]),z[5],z[6],z[12],trim,spare,z[14]])
    # Use the larger E head on every new build. D is a separate legacy retrofit.
    fixed={v[1]:v for v in read(D.parent/'Light'/'Route.csv')[1:]if v[0]=='V02E'}
    for k,id,spec in [('CAM-USB','V1','Basler 2200000621 USB 3 固定锁紧线'),('LDR-24','V2','CCS 灯尾 300 和 FCB-2 延长线')]:
        z=cuts[k]
        z[4]=spec
        z[5]=float(fixed[id][5])
        z[10]='V02E '+id+' 穿台 → 机侧预留点'
        free=int(z[8])-z[5]-float(z[6])-int(z[7])
        assert free>0 and z[5]>float(base[k][5])
        z.extend([0,0,round(free,3)])
    for k,z in cuts.items():
        if len(z)==12:z.extend([0,0,''])
        if k.startswith('48-'):assert int(z[8])==z[8]
        for row in det:
            if row[1]==k:
                row[13]=z[8]
                assert row[13]>=row[11]
    assert consumed==set(slip)
    save('Cut','下料号 起点 终点 根或芯数 规格 上部基线_mm 柜侧含穿台基线_mm 原预留_mm Q1C每根备料_mm 形式 说明 备注 正偏置预算_mm 另留修形_mm 其余_mm',cuts.values())
    save('Compare','下料号 原每根_mm 现每根_mm 增购毛坯_mm 上部基线 柜侧基线 正偏置 修形 原预留 其余',change)
    save('Trim','线名 下料号 上部基线 柜侧基线 P0平段差 P0穿台差 臂段正差 最大累加行程 退让目标 修形 原预留 计算长度 原备料 成对或成品备料',det)
    save('BranchPower','轴 电机 单程备料_m 预算_A 候选熔体_A 往返压降_V 线损_W 占母线百分比 原基线压降_V',drops(cuts))
    stock=[];allocated=Counter()
    for i,(desc,n,total,bought,keys,note)in enumerate(read(C/'Stock.csv')[1:],1):
        assert int(total)==sum(int(base[k][8]) for k in keys.split())
        allocated.update(keys.split())
        mm=sum(int(cuts[k][8])for k in keys.split())
        use=max(float(bought),math.ceil(2*mm*.0011)/2)
        stock.append([f'LINE-{i:02d}',desc,n,mm,use,bought,round(use-float(bought),3),keys,note])
    assert len(stock)==25 and sum(t for t in allocated.values())==131
    assert all(allocated[k]==(2 if k.startswith('48-')else 1)for k in ids if k not in ('SL7','SL8','EM','ET'))
    save('Stock','采购行 规格 根或段数 毛坯共_mm 含损耗备料_m 原采购_m 增购_m 下料号 说明',stock)
    gas=[]
    for k,od,ID,_,_,_ in read(C/'Volumes.csv')[1:]:
        p=cuts[k]
        upper=float(p[5])+float(p[6])+float(p[12])
        gas.append([k,od,ID,round(upper,2),p[8],round(upper*math.pi*float(ID)**2/4000,3)])
    save('AirVolume','管号 OD_mm ID_mm 基线加正偏置_mm 备料_mm 估算_mL',gas)
    # Add separately the two short switch leads and a per-metre allowance
    # for a textile sleeve. Plug pairs already have mass in the Q1 assembly.
    for k in ('QSL7','QSL8'):
        mass.append([k,'SQ',fan[k],20.,round(fan[k]*.020,5)])
    L=to_clamp-424.
    mass.append(['P1-P5','sleeve',round(L,3),35.,round(L*.035,5)])
    mass.append(['Y12 Y21 Y22','tap',0.,0.,18.])
    save('Moving','对象 组别 随动预算_mm 估计每米_g 材料预算_g',mass)
    used=sum(r[4]for r in mass)
    allowance=sum(1000*v for k,v,*_ in EXTRA if k.isdigit())
    assert used<allowance
    summary=dict(scope='T1 and T2 tool-local dress excluded from moving mass. Positive span offsets, 10 mm per motor / tap route, P0 excluded, M8 pairs in CAD. Estimates are provisional mass targets. No connector or abrasion proof. Check mass distribution separately.',
        vision_mast='V02E',fixed_vision_paths=2,altered_paths=len(change),physical_legs=len(det),total_lines=len(cuts),
        raw_changes=sum(1 for t in change if t[3]),stock_increments=[r[:7]for r in stock if r[6]],
        moving_g=round(used,4),lumped_g=allowance,remaining_g=round(allowance-used,4))
    write(D/'Stock.json',summary)
    print(summary)
if __name__=='__main__':issue()
