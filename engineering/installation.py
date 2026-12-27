"""Field-side schedule. Each physical conductor has two unique landing points.
Terminals and split sleeves are represented by one landing per wire. See Station/README.md.
"""
from collections import Counter
from itertools import product
from .field import D,source
from .export import writecsv
from a350.wiring import terminals
from a350 import spec as s

OUT=D.parent/'Station'
CAB=s.ROOT/'wiring'
class Net:
    def __init__(self):
        self.rows=[];self.used={};self.reserved=[];self.jump=[];self.no=Counter()
    def add(self,group,a,b,cable,style,note='',wire=''):
        self.no[group]+=1
        n=wire or (group+'-%02d'%self.no[group])
        for x in (a,b):
            if x in self.used:raise ValueError((x,self.used[x],n))
            self.used[x]=n
        self.rows.append([n,group,a,b,cable,style,note])
    def block(self,*ports):
        self.jump.extend([(ports[0],p)for p in ports[1:]])
    def park(self,k,text):
        if k in self.used:raise ValueError(k)
        self.used[k]='OPEN';self.reserved.append([k,text])
    def groups(self,*links):
        n={}
        def find(x):
            if x not in n:n[x]=x
            if n[x]!=x:n[x]=find(n[x])
            return n[x]
        for a,b in ([(r[2],r[3])for r in self.rows]+self.jump+list(links)):n[find(a)]=find(b)
        return find

def console(n):
    tabs={t['ref']:t for t in terminals().values()}
    stock={r['端子号']:r for r in source('Terminals.csv',CAB)}
    assert len(stock)==44
    for k,t in sorted(tabs.items()):
        p=t['name'];z=stock[k]
        assert z['外侧落点']==p
        if p.startswith('PARK') or k=='X31.03':
            n.park(k,'0V 测试，平时盖住'if k=='X31.03'else '预留绝缘，勿桥接 '+z['板端网络']);continue
        cable='柜线';style='0.34 mm² '+z['颜色']
        if p.startswith('MT.'):cable='EM';style='8 芯按针号'
        if p.startswith('LS'):cable='SL'+p[2];style='SQ '+z['颜色']
        if p.startswith(('KQ','V1.','V2.','V3.','K4.')):cable='阀与灯控'
        n.add('TX',k,p,cable,style,'内侧 '+z['线号']+' / '+z['板上引脚'])
    assert len(n.rows)==36 and len(n.reserved)==8
    # Inlet terminals of a factory wired DC cabinet. AC side not on this harness.
    def dc(a,b,style='0.5 mm² 红',note=''):n.add('LV',a,b,'24 V 柜内',style,note)
    dc('PS24.+','BP.IN','1.5 mm² 红');dc('PS24.-','B0.IN','1.5 mm² 黑')
    for j,r in enumerate(['1','0.5','1','0.5','0.5'],1):
        dc('BP.'+str(j),f'FU{j}.1','0.5 mm² 红','支路候选 '+r+' A，实测冲击并校核配合')
        n.block('FU%d.1'%j,'FU%d.2'%j)
    dc('FU4.2','BD.IN')
    for j,p in enumerate(['PS0.1','KOK.13','D04-T1.1','D04-T2.1'],1):
        n.add('DI',f'BD.{j}',p,'D'+str(j-2) if j>2 else 'DI 柜内','棕' if j>2 else '0.34 mm² 红')
    for j in (1,2):
        n.add('DI',f'D04-T{j}.3',f'B0.{4+j}','D'+str(j),'蓝')
        n.add('DI',f'D04-T{j}.4',f'BD{j}.2','D'+str(j),'黑','入座输出')
        n.add('DI',f'BD{j}.3',f'KY{j}.A1','DI 柜内','0.34 mm² 棕')
        n.add('DI',f'KY{j}.A2',f'B0.{6+j}','DI 柜内','0.34 mm² 黑')
    for a,b in [('KQ.14','KY1.11'),('KY1.14','KY2.11'),('KY2.14','BU+.1'),
                ('KQ.24','V2.1'),('KQ.34','V3.1')]:
        n.add('VL',a,b,'阀联锁','0.34 mm² 红','常开，禁止跨接')
    # KX is fed downstream of both dock switches, in parallel with the unlock coil.
    # De-energize the entire MT module on release and before either half moves apart.
    for pole,wire,letter,col in [('+','1','A1','红'),('-','2','A2','黑')]:
        n.block(*['BU'+pole+'.'+str(i)for i in range(1,4)])
        n.add('VL','BU'+pole+'.2','V1.'+wire,'解锁阀','0.34 mm² '+col)
        n.add('VL','BU'+pole+'.3','KX.'+letter,'触点隔离','0.34 mm² '+col)
    n.add('VL','LS8.4','B8.2','SL8','SQ 黑','锁到位信号分配')
    n.add('VL','B8.3','K8.A1','触点隔离','0.34 mm² 黑','锁到位才使能电气模块')
    n.add('VL','K8.14','KX.11','触点隔离','0.34 mm² 棕','到位继电器常开')
    n.add('VL','KX.12','BT.1','触点隔离','0.34 mm² 棕','解锁继电器常闭')
    for i,k in enumerate(['1','3','5'],2):
        n.add('VL','BT.'+str(i),'MT.'+k,'EM','8 芯按针号','经联锁的工具电源')
    n.block('B8.1','B8.2','B8.3')
    n.block('BT.1','BT.2','BT.3','BT.4')
    n.add('VL','LS7.4','PS2.1','SL7','SQ 黑','解锁到位且有压')
    n.add('VL','PS6A.3','PS6B.1','PS6','0.34 mm² 黑','两路负压确认串联')
    dc('FU5.2','DC12.IN+');dc('B0.9','DC12.IN-','0.5 mm² 黑')
    for a,b,color in [('DC12.OUT+','K4.11','橙'),('K4.14','PD4.T1+','橙'),('DC12.OUT-','PD4.T1-','蓝')]:
        n.add('LT',a,b,'12 V 触发','0.34 mm² '+color,'T1+/− 为通道 1 输入逻辑极性，按实物端子定义')
    for p in ('KY1.12','KY2.12','KX.14','K8.12','K4.12','PS0.2','PS1.2','PS2.2','PS6A.2','PS6B.2'):
        n.park(p,'空置并防接触，另一触点动作时可能有电')
    n.add('LT','PD4.CH1','LDR.IN','LDR-24','原装 3P 成品','FCB-2，另一通道空置')
    n.add('LT','PC.USB3','CAM.USB3','CAM-USB','原装 USB3','锁紧螺钉，穿台后固定')
    for bank,count in [('BP',5),('BD',4),('B0',10),('BD1',3),('BD2',3)]:
        p=[bank+'.'+str(j+1) for j in range(count)]
        if bank not in ('BD1','BD2'):p.append(bank+'.IN')
        n.block(*p)

def tools(n):
    n.add('TC','MT1.1','MT1.2','ET','1–2 对接','T1 无源编码')
    n.add('TC','MT2.3','MT2.4','ET2','3–4 对接','T2 无源编码，密封至尾套内')
    for j in [3,4]:n.park('MT1.'+str(j),'T1 编码未用，独立封尾')
    for j in [1,2,5,6,7,8]:n.park('MT2.'+str(j),'T2 独立封尾，5 可能带电')
    for pin,sink in [(5,'YT+.1'),(8,'YT-.1'),(6,'YTC.1'),(7,'YTO.1')]:
        n.add('TC',f'MT1.{pin}',sink,'ET','8 芯按针号','仅在 T1 尾线内接续')
    for j,act in enumerate(('C','O'),2):
        for pin,col,dst in [(1,'棕',f'YT+.{j}'),(3,'蓝',f'YT-.{j}'),(4,'黑','YT'+act+'.2')]:
            n.add('TC','T1-'+act+'.'+str(pin),dst,'DS'+act,'D-M9P '+col,'闭爪'if act=='C'else'张爪')
    n.block('YT+.1','YT+.2','YT+.3');n.block('YT-.1','YT-.2','YT-.3')
    n.block('YTC.1','YTC.2');n.block('YTO.1','YTO.2')

def motors(n):
    # Live distribution and shunt sit on the drive side of the independent protective assembly.
    n.block('FM0.1','FM0.2')
    for a,b,d,col in [('PS48.+','FM0.1','2.5','红'),('FM0.2','PROT.IN+','2.5','红'),
                  ('PROT.OUT+','VM+.IN','2.5','红'),('PS48.-','VM0.IN','2.5','黑'),
                  ('VM+.7','DSR.4','1.5','红'),('VM0.7','DSR.5','1.5','黑'),
                  ('VM0.8','B0.10','1.5','黑')]:
        n.add('DC',a,b,'直流柜内',d+' mm² '+col,'单点参考联结'if b=='B0.10'else'')
    for a,b,col in [('VM+.8','RD.1','红'),('VM0.9','RD.2','黑')]:
        n.add('DC',a,b,'残压泄放','0.5 mm² '+col,'2.2 kΩ 5 W 防护散热，不能当作无压证明')
    for j,m in enumerate(s.MODELS,1):
        tag='M2V'if j==2 else 'M'+str(j)
        n.add('DC',f'VM+.{j}',f'FM{j}.1','48 V 分配','1.0 mm² 红','待核保险配合')
        n.block(f'FM{j}.1',f'FM{j}.2')
        n.add('AX',f'FM{j}.2',tag+'.VBAT+','48-'+str(j),'18 AWG 红',m+' 电源正')
        n.add('AX',f'VM0.{j}',tag+'.GND','48-'+str(j),'18 AWG 黑',m+' 电源负')
    n.block('VM+.IN',*['VM+.'+str(i)for i in range(1,9)])
    n.block('VM0.IN',*['VM0.'+str(i)for i in range(1,10)])
    n.park('DSR.1','不外接电阻，不得接地')
    for j in (2,6,7,9,10):n.park('DSR.'+str(j),'不外接，防接触')
    for j in [1,2]:
        bus='C0'+str(j);port='S2.J'+str(12+2*j)
        y='Y'+str(j)
        m,l,t=('M1','M2D','M3')if j==1 else('M4','M6','M5')
        for sig,pin,col in [('H',1,'白'),('L',2,'蓝')]:
            a=y+'1'+sig;b=y+'2'+sig
            n.add('CN',port+'.'+str(pin),a+'.1',bus+'-A','24 AWG '+col,'对应 '+bus+'-'+str(pin)+' 的同一根')
            n.add('CN',a+'.2',b+'.1',bus+'-B','24 AWG '+col,'120 Ω')
            n.add('CN',b+'.2',t+'.'+sig,bus+'-C','24 AWG '+col,'末端在此插头内并 RT'+str(j))
            n.add('CN',a+'.3',m+'.'+sig,bus+'-S1','24 AWG '+col)
            n.add('CN',b+'.3',l+'.'+sig,bus+'-S2',('26'if j==1 else'24')+' AWG '+col)
            for c in [a,b]:n.block(*[c+'.'+k for k in '123'])
        n.add('CN',port+'.3','REF'+str(j),bus+'-R','24 AWG 黑','柜内绝缘测试柱，电机参考经 VM0 单点')
    for k in ['DSR.3','DSR.8','PS0.4','PS1.4','PS2.4','PS6A.4','PS6B.4',
              'V1.PE','V2.PE','V3.PE','E01.BOND','R01.BOND','FRAME.BOND','W30.BOND','W01.BOND']:
        n.add('EQ','PE.'+str(n.no['EQ']+1).zfill(2),k,'等电位接口','黄绿，按保护设计','接口清单，导体和连接按现场保护设计，禁止接 0V 端')
def verify(n,folder=OUT):
    g=n.groups()
    for j,x in enumerate(['M1','M2V','M3','M4','M5','M6'],1):
        assert g(x+'.VBAT+')==g('VM+.IN')==g('RD.1')==g('DSR.4')
        assert g(x+'.GND')==g('VM0.IN')==g('RD.2')==g('DSR.5')!=g('VM+.IN')
    for j,chain in enumerate([('M1','M2D','M3'),('M4','M5','M6')],1):
        port='S2.J'+str(12+2*j)
        for p in chain:
            for i,l in enumerate('HL',1):
                assert g(p+'.'+l)==g(port+'.'+str(i))
    assert len({g(x)for x in ['VM+.IN','VM0.IN','BP.IN','S2.J14.1','S2.J14.2','S2.J16.1','S2.J16.2','DC12.OUT+','DC12.OUT-']})==9
    # Prove the logical contact networks on the field side alone, all input combinations.
    tests=[]
    for name,src,sink,links in [
        ('UNLOCK','X21.01','V1.1',[('KQ.13','KQ.14'),('KY1.11','KY1.14'),('KY2.11','KY2.14')]),
        ('OPEN','X21.03','V2.1',[('KQ.23','KQ.24')]),
        ('VAC','X21.05','V3.1',[('KQ.33','KQ.34')]),
        ('VAC_OK','X41.16','X41.17',[('PS6A.1','PS6A.3'),('PS6B.1','PS6B.3')]),
        ('UNLOCK_OK','X41.04','X41.05',[('LS7.1','LS7.4'),('PS2.1','PS2.3')]),
        ('LOCK_OK','X41.22','X41.23',[('LS8.1','LS8.4')]),
        ('LOCK_AIR','X41.01','X41.02',[('PS1.1','PS1.3')])]:
        for on in product([0,1],repeat=len(links)):
            find=n.groups(*(link for enabled,link in zip(on,links)if enabled))
            assert (find(src)==find(sink))==all(on)
            tests.append([name,src,sink,' '.join(a+'='+str(o) for o,(a,b)in zip(on,links)),int(all(on))])
    for lock,release in product([0,1],repeat=2):
        links=[('K8.11','K8.14')] if lock else []
        if not release:links.append(('KX.11','KX.12'))
        g=n.groups(*links)
        for pin in (1,3,5):
            assert (g('X41.07')==g('MT.'+str(pin)))==(lock and not release)
        assert g('K8.A1')==g('LS8.4') and g('KX.A1')==g('V1.1') and g('KX.A2')==g('V1.2')
        tests.append(['MT_POWER','X41.07','MT.1/3/5',f'LS8={lock} V1={release}',int(lock and not release)])
    for tool in (0,1,2):
        find=n.groups(('K8.11','K8.14'),('KX.11','KX.12'),*([(f'MT.{i}',f'MT{tool}.{i}')for i in range(1,9)]if tool else []))
        for j,(a,b)in enumerate([('X41.07','X41.08'),('X41.07','X41.11')],1):
            assert (find(a)==find(b))==(j==tool)
            tests.append(['ID'+str(j),a,b,'T'+str(tool),int(j==tool)])
        for signal,dst in [('X41.07','T1-O.1'),('X41.14','T1-C.4'),('X41.20','T1-O.4'),('X41.15','T1-C.3')]:
            assert (find(signal)==find(dst))==(tool==1)
    for j in range(1,4):
        assert g('V%d.2'%j)==g('X21.%02d'%(j*2))
    assert g('K4.A1')==g('X21.07') and g('K4.A2')==g('X21.08')
    for i in range(1,3):
        assert g('D04-T%d.4'%i)==g('KY%d.A1'%i)==g('X12.%02d'%i)
        assert g('D04-T%d.3'%i)==g('KY%d.A2'%i)==g('B0.IN')
    assert g('PS48.+')==g('PROT.IN+')!=g('PROT.OUT+')
    assert len(set(x[0]for x in n.rows))==len(n.rows)
    for r in source('Terminals.csv',CAB):assert r['端子号'] in n.used
    writecsv(folder/'ContactTest.csv',['回路','A','B','合闸或触发状态','逻辑接通'],tests)
    return len(tests)
def main():
    n=Net();console(n);tools(n);motors(n)
    count=verify(n)
    writecsv(OUT/'Wires.csv','线号 分组 端点A 端点B 线束或去向 规格 说明'.split(),n.rows)
    writecsv(OUT/'Spare.csv',['端点','处理'],n.reserved)
    writecsv(OUT/'Links.csv',['内部连通1','内部连通2'],n.jump)
    print(len(n.rows),'field links',dict(n.no),'spare',len(n.reserved),'checks',count)
if __name__=='__main__':main()
