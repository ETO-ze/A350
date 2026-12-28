"""Kit list for the CP01+CP02 option. One-to-one link to the shop traveller.
This supplements the machine, tool and R01 wiring lists. It replaces R01 itself.
"""
from .cabinet_runs import *
def purchases():
    data=[]
    def add(g,item,prod,refs,note='',qty=None,unit='件'):
        data.append([g,item,prod,len(refs)if qty is None else qty,unit,' '.join(refs),note])
    for k,t in T.items():
        refs=[n for n,(_,code,*_)in DIN.items()if code==k]
        assert len(refs)>0
        text={'PLC':'KY1、KY2 切阀支路。K8、KX 需 RW8，K4 需 RW4。核直流开断与最小负载。',
              'TG':'RW8 上侧 24 V 许可后，RW4 上侧独立触发。只用配阻的 P-CO，禁短接。',
              'TGE':'断开端子开口侧各装一片，核实 84 mm 型。'}.get(k,'仅接口外廓，验收实物再定位')
        add('导轨',t.title,t.product,refs,text)
    add('导轨','元件插头','Phoenix Contact P-CO 3036796',['RP8','RP4'],'两组独立装。只插入各自匹配的电阻，严禁接通片。')
    add('导轨','工具并载 1.50 kΩ 1% 1 W','Vishay PR01000101501FA100',['RR8'],'轴向 0.58 引线，装 RP8 至 RW8。核实单只散热。')
    add('导轨','触发并载 1.00 kΩ 1% 1 W','Vishay PR01000101001FA100',['RR4'],'轴向 0.58 引线，装 RP4 至 RW4。与工具回路隔开。')
    for v in sorted(set(FUSES.values())):
        part='KLM-1/2'if v==.5 else 'KLM-'+str(v)
        add('待核','补充保护候选','Eaton Bussmann '+part,
            [n for n,i in FUSES.items()if i==v],'10×38，依据实测故障电流、熔断曲线与配合复选')
    add('直流','制动耗能模块','maxon DSR 70/30 · 235811',['DSR'],'核槽孔、散热和限压整定')
    add('直流','残压泄放','Vishay Dale RH005 2K2 1% 5 W',['RD'],'按底板散热降额，核绝缘和引线防护')
    add('辅料','螺钉扎线座','CA3 · 15×18×4 · M3',
        [r[1]for r in read(DEST/'Panel-Items.csv')if r[2]=='CA3'],'底座规格上限，按到货底厚改钉长')
    for k,n,num in [('NS 35','Phoenix Contact NS 35/7.5 UNPERF 2 m','0801681'),
                    ('CD 25','Phoenix Contact CD 25×60 BU 2 m','3240303'),
                    ('CD 40','Phoenix Contact CD 40×60 BU 2 m','3240310')]:
        pieces=[r for r in read(DEST/'Linear.csv')if r[1].startswith(k)]
        bars=[]
        for row in sorted(pieces,key=lambda r:-float(r[5])):
            l=float(row[5])+3.
            if not any(t[0]>=l for t in bars):bars.append([1990.,[]])
            slot=next(t for t in bars if t[0]>=l);slot[0]-=l;slot[1].append(row[0])
        for i,b in enumerate(bars):
            add('定尺',k+' / '+str(i+1),n+' · '+num,b[1],f'已计端损 10 和每锯 3，余 {fmt(b[0])} mm。线槽含盖',1,'根')
    for tag,prod,refs,remark in [
        ('分气块','Festo FR-8-1/8 · 2077',['MAN'],'第二 G3/8 口含堵头，四个闲置 G1/8 口另堵'),
        ('锁紧解锁阀','Festo VUVS-L20-M52 · 575264',['V1'],'24 V DC 机械弹簧，口 2 锁口 4 解'),
        ('夹爪、真空阀','Festo VUVS-L20-M32 · 575274',['V2','V3'],'24 V DC 常闭，核 2 口'),
        ('阀插座','Festo MSSD-EB-M12 · 539712',['V1','V2','V3'],'C 型，非 M12 圆形接头，含密封'),
        ('正压检测','Festo PEV-1/4-B · 10773',['PS0','PS1','PS2'],'含原厂 A 型 3+PE 插座，核线封和备用气口'),
        ('真空检测','Festo VPEV-1/8 · 150261',['PS6A','PS6B'],'含原厂插座，接底口，核备用气口'),
        ('真空发生器','Festo VN-07-H-T3-PI4-VI4-RO1 · 193508',['EJ3','EJ4'],'含消声排气，核两口螺纹'),
        ('真空过滤器','SMC ZFC53-B',['FL3','FL4'],'每只含一个支架，核实快插 Ø4 及气流方向')]:
        add('配气',tag,prod,refs,remark)
    fittings=defaultdict(list)
    for name,*_,part in nipples():
        for k in part.split('+'):fittings[k].append(name)
    for n,(u,v,d)in TEES.items():fittings['153128'if d==4 else'153129'].append(n)
    for code,refs in sorted(fittings.items()):
        title,desc={'153128':('三通','QST-4'),'153129':('三通','QST-6'),
            '3577':('转接','D-1/8I-1/4A'),'3568':('堵头','B-1/8'),'2307':('消声器','U-1/8'),
            '186095':('直通','QS-G1/8-4'),'186096':('直通','QS-G1/8-6'),'186100':('直通','QS-G3/8-8')}[code]
        add('气接',title,'Festo '+desc+' · '+code,refs,'核密封和厂家扭矩，禁堵排气口')
    byspec=defaultdict(list)
    for panel,tag,part,x,y,size,*_ in read(DEST/'Panel-Screws.csv'):byspec[size].append(tag)
    for k,refs in byspec.items():
        add('螺钉','内六角圆柱头','ISO 4762 '+k,refs,
            '可用 M4×35 修长至 32 并修牙'if k=='M4×32'else'依夹持和到货螺孔复选。均未含框架连接件')
    assert sum(map(len,byspec.values()))==109
    write('Purchase.csv','分组 用途 选型或规格 数量 单位 位号或锯切分组 说明',data)
    return data

def stock():
    # Length includes individual cut allowances. Extra 10% inventory,
    # rounded upward to 0.5 m, is separate. No rounding of supplier leads.
    rolls=defaultdict(list)
    for k,src,dst,cores,s,upper,lower,add,length,t,note,comment in read(DEST/'Cut.csv'):
        if k in FANOUT or k in USERLINK or k in ('ET','ET2','DSC','DSO'):
            continue
        if k.startswith('48-'):
            for sign in ['红','黑']:rolls['关节 18 AWG '+sign].append((int(length),k))
            continue
        if k.startswith('C0')and '26'not in s and not k.endswith('-R'):s='CAN 120 Ω 柔性双绞对 24 AWG'
        if k.startswith('C0')and k.endswith('-R'):s='24 AWG 黑'
        if k.startswith('HA-'):s+=' · '+('1119003'if k.startswith('HA-V')else'0027591')
        rolls[s].append((int(length),k))
    totals=[]
    for k,w in sorted(rolls.items()):
        total=sum(a for a,b in w)
        note='每对按一根双绞线采购'if '对'in k else '一端实量后再修整'
        totals.append([k,len(w),total,math.ceil(total*1.1/500.)/2,' '.join(b for a,b in w),note])
    write('Stock.csv','规格 根数或段数 毛坯共_mm 含损耗备料_m 明细 说明',totals)
    return totals
def terminals():
    main=read(DEST/'WireList.csv')
    grounded=[r for r in main if r[1]=='EQ']
    assert len(grounded)==15
    ends=read(ST/'Spare.csv')
    active={e for r in main for e in r[2:4]}
    assert all(k not in active for k,z in ends)
    passive={e for e,z in ends}
    for k,w,*_ in inventory():
        if w=='空'and k not in passive:ends.append([k,'分线块备用孔，可能有电，同块同电位，封护'])
    for k in ['REF1','REF2']:ends.append([k+' / OUT','柜侧参考测试点，外侧封护，禁止跨接或供电'])
    write('Unused.csv','端点 处理',ends)
    continuity=read(ST/'Links.csv')+LOAD_LINKS+[[e+'I',e+'F']for e in PIN51.values()]
    write('Links.csv','网络端1 网络端2',continuity)
    from .installation import Net,verify as check_panels
    net=Net()
    for w,g,a,b,t,s,c,op,remark in main:net.add(g,a,b,t,s,remark,w)
    for end,reason in ends:net.park(end,reason)
    net.jump=[tuple(r)for r in continuity]
    n=check_panels(net,DEST)
    assert read(DEST/'ContactTest.csv')==read(ST/'ContactTest.csv')
    spare={r[0]for r in read(ST/'Spare.csv')}
    assert all(k in active or k in spare for k in FAN)
    # Black-box comparison at the old field terminals, irrespective of the
    # newly inserted X51 labels. No source or device energized in this test.
    old=Net();old.rows=ELECTRIC;old.jump=read(ST/'Links.csv')
    p=old.groups();q=net.groups()
    ports=sorted({s for r in ELECTRIC for s in r[2:4]})
    pairs=0
    for a,b in combinations(ports,2):
        assert (p(a)==p(b))==(q(a)==q(b)),(a,b)
        pairs+=1
    summary=dict(old_links=len(old.rows),links=len(main),ports=len(ports),
                 static_pairs=pairs,topology_changes=0,contact_cases=n,added_X51_poles=16,
                 loads_disconnected=True,load_stations=['RW8','RW4'],added_conductors=4,note='Net and contact model only. Physical checks remain open.')
    print(summary)
    (DEST/'NetTest.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8',newline='\n')
    live=Counter(e for r in main for e in r[2:4])
    assert all(live[n]==1 for n in active)
    assert not any(w.endswith('.2')and pin(w)in PRESS for w in active)
    assert all(live[f'MT.{j}']==1 for j in range(1,9))
    assert len(set(PIN51.values()))==16
    # Tests defined here are topology checks with components unplugged,
    # no source, no device coils, no pressure and no mechanical load.
    tests=[]
    for r in main:
        if r[1]=='EQ':continue
        tests.append([r[0],r[2],r[3],r[4],'□ 通  □ 隔离  □ 拉检','',''])
    write('Continuity.csv','线号 A B 下料号 工序 实测 人员日期',tests)
    write('Bonding.csv','接口 设备 保护端 责任范围 记录',[
        [r[0],r[3],r[2],'现场设计与独立检验','']for r in grounded]+[
        ['现场补充',p,'由保护设计定义','开孔与表面处理待确认','']
        for p in ['CP01','CP02','CR1–CR6','PS24','PS48','灯控及主机','金属门、围护、线槽支架及其他外露金属件']])
    # All wire ends, including the 8 valve/switch protective cores, are
    # included once. Harness conductors marked C0 are canonical CN entries.
    assert len(read(DEST/'TagData.csv'))==530
def kit():
    write_din()
    p=purchases();r=stock();terminals()
    print('purchase lines',len(p),'roll groups',len(r),'verified')
if __name__=='__main__':kit()
