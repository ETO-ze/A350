"""Static continuity against IPC pins and Q26 cut tables, including the
tool, valves, proof switches, selected contact states and the FIO read order.
Graphs contain explicitly listed edges only. No claims of real continuity,
contact thresholds, bus timing, isolation, shielding, SIL level or PE safety.
"""
from .final_model import *
from .final_copper import ipc
from .final_vac_faults import series
import itertools
from collections import Counter,defaultdict,deque

P=Q/'Build'
files=[P/(k+'.csv')for k in ('Lines','Links','Budget','Cut','Unused')]+[ROOT/'wiring/Conductors.csv',
        ROOT/'hardware/FIO/Assembly/BOM.csv',ROOT/'firmware/board.c',ROOT/'firmware/robot.c']
ipcs={k:next((ROOT/'hardware'/k/'Fabrication').glob('*.ipc'))for k in ('S2','FIO','YT1')}

def collect():
    pins={}
    for board,src in ipcs.items():
        for p in ipc(src):
            if not p['ref'].startswith(('J','U','R')):continue
            ref=board+'.'+p['ref'];name='N/C'if p['nc']else p['net']
            check(pins.setdefault(ref,name)==name,'ambiguous pin',ref)
    return pins

def graph(edges):
    g=defaultdict(set)
    for a,b in edges:
        check(a and b and a!=b,'bad edge',a,b)
        g[a].add(b);g[b].add(a)
    return g

def route(g,a,b):
    paths={a:[a]};q=deque([a])
    while q:
        node=q.popleft()
        if node==b:return paths[node]
        for y in sorted(g.get(node,())):
            if y not in paths:paths[y]=paths[node]+[y];q.append(y)
    return []

def pair(row):return row['A端'],row['B端']
def inspect():
    lines,links,budget,cut,unused,wires,bom=map(read,files[:7])
    cutby={x['下料号']:x for x in cut}
    keys={x['线号']:x for x in wires}
    check(len(keys)==65 and len(cut)==len(cutby)==140 and len(lines)==len({x['线号']for x in lines})==276 and
          len(links)==108 and len(budget)==40 and len(unused)==77,'sheet count')
    pin=collect()
    for z in wires:
        check(pin[z['起点']]==z['起点网络'],'board origin',z)
        if z['接入'].startswith('FIO.'):check(pin[z['接入']]==z['对侧功能'],'destination',z)
    edge=[];air=[];tail=[];used=set();nodes=set()
    for z in lines:
        name=z['线号'];kind=z['域'];L=z['按键查长度_mm'];k=z['备料键'];a,b=pair(z)
        for pt in (a,b):
            check((pt,kind)not in nodes,'duplicate wire landing in domain',pt,kind)
            nodes.add((pt,kind))
            if pt.startswith(('S2.','FIO.','YT1.')):check(pt in pin,'unmapped board pin',pt)
        if kind=='AIR':air.append((a,b))
        elif kind=='PE':tail.append((a,b))
        else:edge.append((a,b))
        if kind=='IN':
            w=keys[name]
            check(pair(z)==(w['起点'],w['接入'])and L==w['首件毛坯_mm'] and float(L)>=float(w['路径_mm']),'inside',name)
        elif k in cutby:
            used.add(k)
            if kind!='PE':check(L==cutby[k]['每根或每对毛坯_mm'],'cut',name)
            else:check(L=='现场'and z['形式']=='毛坯','PE allowance')
        else:check(k=='实配'and kind in ('AIR','PE'),'unresolved',z)
    check(len(tail)==15 and len(air)==37 and len(edge)==224 and used==set(cutby),'coverage')
    reserve=[]
    for z in budget:
        k=z['备料键'];L=float(z['Q26毛坯_mm'])
        spare=L-float(z['Q26总需含预留_mm']);service=float(z['其中维修预留_mm'])
        check(abs(float(z['余量_mm'])-spare)<1.e-4 and L==float(cutby[k]['每根或每对毛坯_mm'])and spare>=0,'budget',z)
        reserve.append(dict(key=k,run=z['线名'],leg=z['极性'],blank_mm=L,service_mm=service,
               extra_after_service_mm=num(spare),extra_at_1pct_growth_mm=num(spare-.01*(L-spare-service))))
    table('Electrical/CutMargins.csv',reserve)
    for z in links:edge.append((z['设备端1'],z['设备端2']))
    # Only X-terminal connections may cross the two wire domains on a literal label.
    for a,domain in nodes:
        if domain=='IN' and (a,'CP')in nodes:check(a.startswith('X'),'inner crossing',a)
    for z in unused:
        name=z['端点']
        if name in ('MT1.3','MT1.4'):
            # The manufactured eight-core lead remains populated at the
            # two intentionally isolated YT1 lands. No electrical jumpers.
            pad='YT1.J1.'+name[-1];lead='P1.'+name[-1]
            check(pin[pad]=='N/C' and graph(edge)[pad]=={lead} and graph(edge)[lead]=={pad,name}
                  and graph(edge)[name]=={lead} and '保留'in z['处理'],'unisolated NC',name)
        else:
            check((name,'CP')not in nodes,'connected park outside',name)
    report=[]
    def require(group,g,a,b,expect=True):
        u=route(g,a,b);connected=bool(u)
        check(connected==bool(expect),group,a,b,u)
        report.append(dict(group=group,point_1=a,point_2=b,connected=int(connected),
               path=' > '.join(u),source_pin=pin.get(a,''),destination_pin=pin.get(b,'')))
    g=graph(edge)
    # J14 and J16 are separate. Include the split connector at axis 2.
    for i,(j,ends)in enumerate([(14,('M1','M2D','M3')),(16,('M4','M5','M6'))],1):
        for idx,c in enumerate('HL',1):
            a=f'S2.J{j}.{idx}'
            check(pin[a]==f'CAN{i}{c}','CAN header')
            for motor in ('M1','M2D','M3','M4','M5','M6'):
                for lane in 'HL':require('CAN',g,a,motor+'.'+lane,motor in ends and lane==c)
        require('CAN-REF',g,f'S2.J{j}.3','REF'+str(i))
    check(pin['S2.J14.3']==pin['S2.J16.3']=='GND','CAN ref')
    for j,y in enumerate(('M1','M2V','M3','M4','M5','M6'),1):
        for k in range(1,7):require('48V',g,'FM%d.2'%k,y+'.VBAT+',k==j)
        require('48V',g,'PS48.-',y+'.GND')
        require('48V',g,'PS48.-',y+'.VBAT+',False)
        require('48V',g,'PROT.OUT+','FM%d.1'%j)
    for a,b in [('PS48.+','FM0.1'),('FM0.2','PROT.IN+'),('PROT.OUT+','DSR.4'),('PS48.-','DSR.5'),
          ('FU1.2','S2.J1.1'),('FU2.2','S2.J20.1'),('FU3.2','FIO.J16.1'),
          ('D04-T1.4','S2.J25.1'),('D04-T2.4','S2.J25.2'),('PS0.3','S2.J26.1'),('KOK.14','S2.J26.2'),
          ('LS8.4','FIO.J8.2'),('LS7.4','PS2.1'),('PS2.3','FIO.J2.2'),('PS1.3','FIO.J1.2'),
          ('S2.J7.2','USB-UART.RX'),('S2.J7.3','USB-UART.TX')]:
        require('proof',g,a,b)
    for j in range(1,5):
        a='FIO.J%d.2'%(11+j);target='V%d.2'%j if j<4 else 'K4.A2'
        check(pin[a]==f'RET{j}','output net')
        require('coil',g,a,target)
    for kq,ky1,ky2 in itertools.product([0,1],repeat=3):
        extra=[]
        if kq:extra.extend([('KQ.13','KQ.14'),('KQ.23','KQ.24'),('KQ.33','KQ.34')])
        if ky1:extra.append(('KY1.11','KY1.14'))
        if ky2:extra.append(('KY2.11','KY2.14'))
        ag=graph(edge+extra)
        for j in (1,2,3):
            require('coil_KQ%d_KY%d%d'%(kq,ky1,ky2),ag,'FIO.J%d.1'%(11+j),'V%d.1'%j,kq and (j>1 or (ky1 and ky2)))
    for k8,kx,tool in itertools.product([0,1],[0,1],[0,1,2]):
        extra=[]
        if k8:extra.append(('K8.11','K8.14'))
        if not kx:extra.append(('KX.11','KX.12'))
        if tool:extra.extend(('MT.%d'%a,'MT%d.%d'%(tool,a))for a in range(1,9))
        ag=graph(edge+extra)
        typ='tool_%d_K8%d_KX%d'%(tool,k8,kx)
        for j in (1,2):
            require(typ,ag,'FIO.J3.1','FIO.J%d.2'%(2+j),k8 and not kx and tool==j)
        if tool==1:
            for end,bit in [('T1-C',5),('T1-O',7)]:
                require(typ,ag,'FIO.J3.1',end+'.1',k8 and not kx)
                require(typ,ag,'FIO.J%d.2'%bit,end+'.4')
                require(typ,ag,'FIO.J5.3',end+'.3')
        if tool==2:
            for code,bit in [(6,5),(7,7)]:
                require(typ,ag,'FIO.J%d.2'%bit,'MT2.%d'%code)
    for a,b in itertools.product([0,1],repeat=2):
        extra=[]
        if a:extra.append(('PS6A.1','PS6A.3'))
        if b:extra.append(('PS6B.1','PS6B.3'))
        require('vacuum_%d%d'%(a,b),graph(edge+extra),'FIO.J6.1','FIO.J6.2',series(a,b))
    # Separate pneumatic domain. Assume pass-through at the two filters and
    # reference ports on each tee. Guard against a crossed air switch line.
    for j in '34':
        air.extend([(f'MC-{j}',f'T2-{j}'),(f'TV{j}.IN',f'TV{j}.A'),(f'TV{j}.IN',f'TV{j}.B'),(f'FL{j}.IN',f'FL{j}.OUT')])
    air.extend([('MC-5','T1-5'),('TL.IN','TL.A'),('TL.IN','TL.B'),('TU.IN','TU.A'),('TU.IN','TU.B')])
    ag=graph(air)
    for j in '34':
        for k,ps in zip('34','AB'):
            require('vacuum_air',ag,'EJ'+j+'.2','ZP'+k,j==k)
            require('vacuum_air',ag,'EJ'+j+'.2','PS6'+ps+'.P',j==k)
    for a,b in [('V2.2','MH16.A'),('V1.2','PS1.P'),('V1.4','PS2.P'),('V1.2','MC-LOCK'),('V1.4','MC-UNLOCK')]:
        require('valve_air',ag,a,b)
    require('valve_air',ag,'MC-LOCK','MC-UNLOCK',False)
    spi=read_order(pin,bom)
    table('Electrical/Paths.csv',report)
    terminal=dict(lines=len(lines),domains=dict(Counter(x['域']for x in lines)),links=len(links),unused=len(unused),
         conductor_ledger=len(wires),stock_keys=len(used),allowances=len(reserve),
         field_lengths=dict(Counter(z['按键查长度_mm']for z in lines if not z['按键查长度_mm'].isdigit())),
         shortest_after_reserved=min(reserve,key=lambda z:z['extra_after_service_mm']),
         negative_after_1pct=[z['key']+'/'+z['leg']for z in reserve if z['extra_at_1pct_growth_mm']<0],
         paths=len(report),isolated=sum(1-y['connected']for y in report),serial=spi,
         spare_T2={'MT2.6':'FIO.J5.2 / T1 CLOSED','MT2.7':'FIO.J7.2 / T1 OPEN','S2.J28.1':pin['S2.J28.1'],'S2.J28.2':pin['S2.J28.2']},
         sources={x.relative_to(ROOT).as_posix():filehash(x)for x in files+list(ipcs.values())},
         limitations='No fabricated harness, PE impedance, diode/coil mechanics, driver terminations, shield, ADC or leakage measurements. MT2 unused pins are on existing T1 proof channels. Current firmware rejects T1 proofs with ID2.')
    data('Electrical/Network.json',terminal)
    print(len(report),terminal['isolated'],terminal['negative_after_1pct'],spi['normal_combinations'])

def read_order(pin,bom):
    vals={r:k for k in bom for r in k['Designators'].split()}
    def net(ref):return pin['FIO.'+ref]
    check(vals['U9']['MPN']=='SN74HCS165DR','register')
    for j,(src,dst,signal,port)in enumerate([('PL_N','LOAD','CS3_N',1),('CLOCK','CLK','SCK3',2),
                        ('SER','DATA','MOSI3',10),('Q7','QH','MISO3',9)],3):
        check(net(f'J9.{j}')==net('R%d.1'%(38+j))==src and net('R%d.2'%(38+j))==net(f'U9.{port}')==dst
          and pin[f'S2.J9.{j}']==signal,'serial wire',j)
    seq=[]
    for i,port in enumerate([6,5,4,3,14,13,12,11],1):
        rs=[5*(i-1)+j for j in (1,2,3,4)]
        check([vals[f'R{j}']['Value']for j in rs]==['1k5','1k5','4k7','4k7'],'bias',i)
        check(net(f'J{i}.1')=='P24' and net(f'J{i}.2')==net(f'R{rs[0]}.1')==f'IN{i}'
             and net(f'R{rs[0]}.2')==net(f'R{rs[1]}.1')==f'IS{i}'
             and net(f'R{rs[1]}.2')==net(f'R{rs[2]}.2')==net(f'U{i}.1')==f'IA{i}'
             and net(f'J{i}.3')==net(f'R{rs[2]}.1')==net(f'U{i}.2')=='0VF'
             and net(f'U{i}.3')=='GND' and net(f'R{rs[3]}.1')=='VEX'
             and net(f'R{rs[3]}.2')==net(f'U{i}.4')==net(f'U9.{port}')==f'S{i}','input',i)
        seq.append(dict(FIO='J%d.2'%i,net=f'IN{i}',opto=f'U{i}',U9_pin=port,
                 register='HGFEDCBA'[i-1],MCU_bit=i-1,mask_hex='0x%02X'%(1<<(i-1))))
    table('Electrical/Serial.csv',seq)
    src=(ROOT/'firmware/board.c').read_text(encoding='utf-8')
    for marker in ('challenge^=255','(!get(RB_MISO3))<<i','echo==challenge','challenge=0x5a'):
        check(marker in src,'read order changed',marker)
    cnt=bad=0
    for w,ch in itertools.product(range(256),(0x5a,0xa5)):
        bits=[1-((w>>(int(net('U9.'+str(y['U9_pin']))[1:])-1))&1)for y in seq]
        capture=[]
        for j in range(16):
            capture.append(bits.pop(0))
            bits.append((ch>>(7-j))&1 if j<8 else 0)
        result=sum((1-x)<<j for j,x in enumerate(capture[:8]))
        echo=sum(x<<(7-j)for j,x in enumerate(capture[8:]))
        check((result,echo)==(w,ch),'shift mismatch')
        # The echo will also pass if a parallel sensor is stuck. Model one
        # reversed sensor bit independently of the serial challenge.
        for j in range(8):
            if echo==ch and w!=(result^(1<<j)):bad+=1
        cnt+=1
    return dict(U9=vals['U9']['MPN'],normal_combinations=cnt,parallel_bit_errors_invisible_to_echo=bad,
        note='SPI echo only. A disagreeing parallel input may separately trip the recipe state machine.',
        IN6_switch_mA_at_24V_led_1p2V=num(1000*(24-1.2)/3000),
        resistor_W_at_25p2V_led_1V_Rminus1pct=num(((25.2-1.)/(3000*.99))**2*1500*.99))

if __name__=='__main__':inspect()
