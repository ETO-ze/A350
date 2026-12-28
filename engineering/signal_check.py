"""Q1-C cabinet contact loads. A passive drawing and steady-state calculation.

No command to any instrument or field device. Small-signal contact and power
contact ratings must never be combined. 6 A is NOT a permissible board load.
"""
from itertools import product
from math import isfinite
import csv,json
from a350.spec import ROOT
from .installation import Net
from .cabinet_layout import write,DEST as C
def rows(path):
    with (ROOT/path).open(encoding='utf-8-sig',newline='')as stream:
        return list(csv.DictReader(stream))

def check():
    d={x['器件']:x for x in rows(C/'DIN.csv')if x['导轨']=='CR4'}
    expect=dict.fromkeys(('KY1','KY2','K8','KX','K4'),'2966171')
    assert {k:x['料号'].split()[-1]for k,x in d.items() if x['代号']=='PLC'}==expect
    assert [float(d[k]['中线U_mm'])for k in expect]==[964.6,970.8,977.,983.2,989.4]
    issued={}
    for x in rows(C/'Purchase.csv'):
        ids=x['位号或锯切分组'].split()
        if x['选型或规格'].startswith('Phoenix Contact ') or 'RR4' in ids or 'RR8' in ids:
            if x['单位']!='件':continue
            assert len(ids)==int(x['数量']) and not issued.keys()&set(ids)
            issued.update(dict.fromkeys(ids,x['选型或规格'].split()[-1]))
    for k,code in expect.items():assert issued[k]==code
    for i,ref,u in [('4','PR01000101001FA100',941.4),('8','PR01000101501FA100',917.4)]:
        assert issued['RW'+i]=='3210208' and issued['RE'+i]=='3038590'
        assert issued['RP'+i]=='3036796' and issued['RR'+i]==ref
        assert float(d['RW'+i]['中线U_mm'])==u
    def center(k):return float(d[k]['中线U_mm'])
    def width(k):return float(d[k]['宽_mm'])
    bank=['CS5R','CS10L','CS10R','CS11L','CS11R','CS6L']
    gaps=[round(center(b)-center(a)-(width(a)+width(b))*.5,3)for a,b in zip(bank[::2],bank[1::2])]
    assert gaps==[5.2,6.2,4.9],gaps
    field={r['线号']:(r['A端'],r['B端']) for r in rows(C/'WireList.csv')}
    assert len(field)==177
    pairs=set(field.values())
    assert {('KQ.14','KY1.11'),('KY1.14','KY2.11'),('KY2.14','BU+.1'),
            ('X41.07','K8.11'),('K8.14','KX.11'),('KX.12','BT.1'),
            ('X22.01','FU3.2'),('X22.02','B0.3'),('PS24.-','B0.IN'),
            ('MT1.1','MT1.2'),('MT2.3','MT2.4')}<=pairs
    assert {k:field[k]for k in ('VL-19','VL-20','LT-01','LT-02','LT-03','LT-06','LT-07')}=={
         'VL-19':('BT.5','RW8.P1'),'VL-20':('RW8.M1','B0.11'),
         'LT-01':('DC12.OUT+','K4.11'),'LT-02':('K4.14','RW4.P1'),'LT-03':('DC12.OUT-','RW4.M1'),
         'LT-06':('RW4.P2','PD4.T1+'),'LT-07':('RW4.M2','PD4.T1-')}
    for j in range(3):assert (f'BT.{j+2}',f'MT.{1+2*j}')in pairs
    pins={(r['Ref'],int(r['Pin'])):r['Net'] for r in rows('hardware/FIO/Documents/Pin-Net.csv')}
    value={r['Designator']:r['MPN']for r in rows('hardware/FIO/Assembly/Placement.csv')}
    assert pins['J16',1]==pins['D33',2]=='RAW24' and pins['D33',1]==pins['J3',1]=='P24'
    assert pins['J16',2]=='0VF' and value['D33']=='SS56-SMC'
    for n in range(1,9):
        if n in (3,4,5,7):
            assert (f'X41.{n*3-1:02}','MT.'+str({3:2,4:4,5:6,7:7}[n]))in pairs
        base='IN'+str(n);split='IS'+str(n);led='IA'+str(n)
        assert pins['J'+str(n),2]==base
        for j,a,b in [(1,base,split),(2,split,led)]:
            r='R'+str((n-1)*5+j)
            assert value[r]=='1206W4F1501T5E'
            assert (pins[r,1],pins[r,2])==(a,b)
    return field,[tuple(r.values())for r in rows(C/'Links.csv')],gaps

def topology(field,bridges):
    """Compare both switching functions in every state, both returns included."""
    net=Net()
    for k,(a,b) in field.items():net.add(k[:2],a,b,'','','',k)
    net.jump=bridges
    states=[]
    for k8,kx,k4 in product(range(2),repeat=3):
        h=net.groups(('K8.11','K8.'+('14'if k8 else'12')),
                     ('KX.11','KX.'+('14'if kx else'12')),
                     ('K4.11','K4.'+('14'if k4 else'12')))
        for terminal in ('BT.1','BT.5','MT.1','MT.3','MT.5','RW8.P1','RW8.P2'):
            assert h(terminal)==h('BT.1')
            assert (h(terminal)==h('X41.07'))==bool(k8 and not kx)
        for x in ('RW8.M1','RW8.M2','B0.11','PS24.-','X22.02'):assert h(x)==h('B0.IN')
        for x in ('RW4.P1','RW4.P2','PD4.T1+'):
            assert h(x)==h('K4.14')
            assert (h(x)==h('DC12.OUT+'))==bool(k4)
        for x in ('RW4.M1','RW4.M2','PD4.T1-'):assert h(x)==h('DC12.OUT-')
        # Neither an internal through-link nor a jumper may connect the two
        # polarities of either load or share the isolated output return.
        groups=[{'BT.1','X41.07'},{'B0.IN'},{'DC12.OUT+','PD4.T1+'},{'DC12.OUT-'}]
        for j,a in enumerate(groups):
            for b in groups[:j]:assert {h(x)for x in a}.isdisjoint(h(x)for x in b)
        states.append([k8,kx,k4,int(k8 and not kx),k4])
    return states

def inspect_sample(x,expected):
    # The engineering check includes meter uncertainty. Room-temperature
    # incoming 1% selection is tighter than the ±10% working allowance.
    if type(x) is not list or len(x)!=2:return False
    a,e=x
    if not all(type(v)in (int,float) and isfinite(v) for v in x) or e<=0:return False
    return a-e>=.99*expected and a+e<=1.01*expected

def negatives(field,bridges):
    failed=[]
    def reject(name,leads,links):
        try:topology(leads,links)
        except (AssertionError,ValueError):failed.append(name)
        else:raise ValueError('missed '+name)
    for k in ('VL-19','VL-20','LT-02','LT-03','LT-06','LT-07','TX-25','VL-12','VL-13','LT-01'):
        reject('open '+k,{w:v for w,v in field.items()if k!=w},bridges)
    for k in ['RW8','RW4']:
        reject('short '+k,field,bridges+[(k+'.P1',k+'.M1')])
        for s in ('P','M'):
            pair=(k+'.'+s+'1',k+'.'+s+'2')
            reject('split '+k+'.'+s,field,[x for x in bridges if x!=pair])
    for n,a,b in [('shared return','RW8.M1','RW4.M1'),('cross feed','BT.5','RW4.P1'),
                  ('bypass K8','K8.11','K8.14'),('bypass KX','KX.11','KX.12'),
                  ('bypass K4','K4.11','K4.14')]:
        reject(n,field,bridges+[(a,b)])
    for name,nom,other in [('RW8',1500,1000),('RW4',1000,1500)]:
        assert inspect_sample([nom,1],nom)
        for what,p in [('empty',None),('swapped',[other,1]),('short',[0,1]),('ambiguous',[nom,20]),
                       ('drift high',[1.01*nom,1]),('drift low',[.99*nom,1]),('missing error',[nom,0]),
                       ('open',[float('inf'),1]),('nan',[float('nan'),1])]:
            assert not inspect_sample(p,nom)
            failed.append(name+' '+what)
    return failed

def bounds(r,vmin,vmax):
    power=vmax**2/(r*.90)
    imax=1000*vmax/(r*.90)
    imin=1000*vmin/(r*1.10)
    assert 12<=vmin<=vmax and imin>10 and power<.5
    return dict(nominal_ohms=r,voltage_range_V=[vmin,vmax],resistance_range_ohms=[r*.9,round(r*1.1)],
        min_mA=round(imin,6),max_mA=round(imax,6),max_W=round(power,6),over_10_mA=round(imin-10,6))
def witness(states):
    """Export blank, serial-specific records only. No instrument or IO access."""
    rows=[
        ('断能离机','CR4','核对料号、端盖和止挡','五只 2966171。两个电阻插头单装。无短接片'),
        ('断能离机','RR8','阻值和测量误差 Ω','常温测量区间完全在 1485 至 1515'),
        ('断能离机','RR4','阻值和测量误差 Ω','常温测量区间完全在 990 至 1010'),
        ('断能离机','RW8 / RW4','先取下插头、脱开电子件后查线','各自 P1 通 P2、M1 通 M2。P 与 M 不直通。两回路隔离'),
        ('断能离机','RP8 / RP4','安装方向、端头压接、拉检、插合、相邻间隙','与本机料号及原厂图对应'),
        ('断能离机','C82 / C84','26 处转弯、插深、端部固定、盖合','按到货线径和允许弯曲半径另记实测'),
    ]
    for a,b,c,t,g in states:
        rows.append(('独立触点试验',f'K8={a} KX={b} K4={c}','断开执行器，按独立计划验证通路',
                     f'工具允许={t}，触发允许={g}。只代表理想逻辑'))
    rows.extend([
        ('专项记录','FIO1','输入电压、八路电流和总电流','22.8 至 25.2 V。单独复核器件、线束和熔断限值'),
        ('专项记录','LS8 / K8','带载输出、线圈吸合与释放电流、温度','按实际传感器额定值和余量复核'),
        ('专项记录','RW8','端电压和电阻支路电流','带载 20.4 至 25.2 V，记录最低切换电流'),
        ('专项记录','RW4','端电压和电阻支路电流','带载 12.0 至 13.0 V，记录最低切换电流'),
        ('专项记录','PD4','输入电流、极性、脉宽、抖动','独立记录触发输入电流，排除并联电阻'),
        ('专项记录','K8 / KX / K4','峰值、持续时间、重复频率与保护配合','附各路波形，含接通瞬间与断开'),
        ('专项记录','KY1 / KY2','V1 和 KX 的感性开断、抑制与释放延迟','附阀线圈、余压和切换时序'),
        ('专项记录','RP8 / RP4','柜内环境温度、稳态温升、相邻端子温度','按实装降额曲线复核并附图'),
        ('专项记录','快换','MT.5 与 MT.8 电位差、机械分离时刻','同步记录锁到、解锁、气压及断电时序'),
        ('专项记录','外部保护','失电、触点粘连、插头脱落与意外重启','由现场专业人员独立评定。本表不放行设备')]
    )
    assert len(rows)==24
    write('CR4-Witness.csv','序号 类别 对象 记录项 对照或附件要求 机号 仪表与校准 测量值与单位 不确定度 证据编号 结论 人员 日期',
          [[f'R{i:02}',*row,*['']*8]for i,row in enumerate(rows,1)])

def main():
    if not __debug__:raise RuntimeError('run without -O')
    field,bridges,clearance=check()
    state=topology(field,bridges)
    errors=negatives(field,bridges)
    witness(state)
    wr8=bounds(1500,20.4,25.2)
    wr4=bounds(1000,12.,13.)
    # 25.2 V is a ceiling, not the required minimum at the tool. Ignore
    # forward drops when bounding input current. This is not a surge model.
    channel=25.2/(2*1500*.99)*1000
    data=[]
    for name,signals,fixed,result in [
        ('T0 空盘',0,0,'RW8 仍有电流，不能据此确认有工具'),
        ('T2 仅编码',1,0,'编码输入'),
        ('T1 仅编码',1,20,'两只 D-M9P 均供电，均无输出'),
        ('T1 单端反馈',2,20,'编码加单端闭或开'),
        ('T1 开闭同时',3,20,'互斥异常，控制器拒绝'),
        ('双编码及双反馈',4,20,'异常组合，不能据此推断短路或浪涌电流')]:
        total=channel*signals+fixed
        data.append(['K8 / KX',name,signals,fixed,round(total,3),round(wr8['max_mA'],3),
                     round(total+wr8['max_mA'],3),result])
    assert 55<data[3][6]<56 and 72<data[5][6]<73
    data.extend([['K4','PD4 触发','','','实测',round(wr4['max_mA'],3),'另加触发','12.0–13.0 V 在 RW4 两端测，含实际设备与电缆'],
                 ['KY1 / KY2','V1 与 KX','','','另核','无','另核','另验直流感性开断和释放时间']])
    write('Signal.csv','触点 工况 有效输入数 D-M9P上界_mA 原负载上界_mA 并载上界_mA 合计估算上界_mA 说明',data)
    write('CR4-States.csv','K8得电 KX得电 K4得电 BT工具供电 PD4触发电压',state)
    budget=8*channel+20+wr8['max_mA']+15+2*20
    assert budget<240
    values=dict(scope='Drawing only. Assumes in-range on-state voltage, no broken lead and working shunts. Values are steady bounds and allocations, not a safety rating, surge or short-circuit protection.',
        contact='Phoenix Contact 2966171',minimum_reference='10 mA at 12 V, verify switching at actual load',
        rails_clearance_mm=clearance,RW8=wr8,RW4=wr4,PD4_input_mA=None,inputs_max_mA=round(8*channel,6),
        assumed_mA=dict(K8_coil=15,LS7_supply=20,LS8_supply=20,D_M9P_pair=20),
        LS8_output_budget_mA=round(15+channel,6),sensor_budget_mA=round(budget,6),
        sensor_margin_mA=round(240-budget,6),conditional_on_supplier_and_measurement=True,
        states=len(state),faults_rejected=len(errors),synthetic_only=errors)
    (C/'CR4.json').write_text(json.dumps(values,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print('CR4 states',len(state),'faults',len(errors),'tool mA',data[5][6],'sensor allowance mA',round(budget,4))
if __name__=='__main__':main()
