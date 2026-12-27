"""Field input rows, serial bridge, pilot and protected 24 V MOSFET rows."""
from fio import *
import fio
for i,x in enumerate(SENSE):
    fio.region=f'SENSE {i+1}'
    j=i+1;k=5*i+1
    si,mid,an,bit,ledn=[v+str(j)for v in ('IN','IS','IA','S','IL')]
    con(j,'PNP',[F,si,Z],x,5.9,note=['锁紧气压','解锁气压','T1 编码','T2 编码','夹爪闭合','真空达标','夹爪张开','独立锁定确认'][i])
    res(k,'1k5',si,mid,x-2.53,11.94)
    res(k+1,'1k5',mid,an,x+2.53,11.94)
    res(k+2,'4k7',Z,an,x,15.10)
    diode(j,'4148WS',an,Z,x,17.80,180)
    put(f'U{j}','EL816C',[an,Z,G,bit],EL,x,24.4,270,names='A K E C',R=[4,3])
    res(k+3,'4k7',V,bit,x,31.16)
    res(k+4,'1k',V,ledn,x-2.08,34.02)
    led(j+8,'Green',ledn,bit,x+2.08,34.02)
fio.region='LOGIC'
con(9,'Serial',[G,V,'PL_N','CLOCK','SER','Q7'],8.7,44.5,270,'S2 J9 短线，6 芯逐针对应')
# E,F,G,H = S4,S3,S2,S1. Load, read H down to A before each rising edge.
put('U9','74HCS165',['LOAD','CLK','S4','S3','S2','S1','NC',G,'QH','DATA','S8','S7','S6','S5',G,V],
    SO,49.5,44.42,names='SH_LD CLK E F G H QH_N GND QH SER A B C D INH VCC',
    L=[6,5,4,3,14,13,12,11],R=[16,1,2,10,9,7,15,8])
cap(1,'100n',V,G,52.23,37.55,0)
cap(2,'4u7',V,G,13.5,40.1,90)
res(41,'100R','PL_N','LOAD',17.9,43.5)
res(42,'100R','CLOCK','CLK',17.9,46.15)
res(43,'100R','SER','DATA',17.9,48.8)
res(44,'100R','Q7','QH',48.45,51.42)
res(45,'10k',V,'LOAD',22.28,42.1)
res(46,'10k',G,'CLK',22.28,46.15,180)
res(47,'10k',G,'DATA',22.28,48.8,180)
for n in range(2):
    fio.region='S2 DO'+str(n+1)
    x=round((DRIVE[n*2]+DRIVE[n*2+1])/2,2)
    con(10+n,'Pilot',[L1 if n==0 else L2,'DO'+str(2*n+1),'DO'+str(2*n+2)],x,54.6,note='接 S2 J'+str(n+21)+'，仅 24 V')
for i,x in enumerate(DRIVE):
    fio.region=f'LOAD {i+1}'
    j=i+1;k=48+6*i
    vl=L1 if i<2 else L2
    mid,an,kat,drive,gate,out,ind=[v+str(j) for v in ('DS','DA','DO','DRV','GATE','RET','OL')]
    # Pilot sinks are galvanically separate from the board output stages.
    res(k,'1k5',vl,mid,x-2.53,55.40)
    res(k+1,'1k5',mid,an,x+2.53,55.40)
    res(k+2,'4k7',kat,an,x,58.60)
    diode(17+i,'4148WS',an,kat,x,61.33,180)
    put('U'+str(j+9),'EL816C',[an,kat,drive,F],EL,x,68.15,270,names='A K E C',R=[4,3])
    res(k+3,'6k8',drive,gate,x-3.13,75.15,180)
    res(k+4,'10k',gate,Z,x-3.13,78.10)
    diode(21+i,'Z10',gate,Z,x-6.55,79.16,270)
    put(f'Q{j}','Q60',[gate,out,Z],TO,x-1.25,86.,0,names='G D S',L=[1],R=[2,3])
    diode(25+i,'SS36',F,out,x-1.25,90.10)
    res(k+5,'18k',F,ind,x+6.27,91.68,90)
    led(29+i,'Amber',ind,out,x+6.27,86.99,90)
    con(j+11,'Load',[F,out],x-1.25,95.06,note=['解锁电磁阀','张爪电磁阀','真空阀','光源使能'][i])
fio.region='24V SUPPLY'
con(16,'DC',['RAW24',Z],86.0,94.78,note='外接保险，24 V ±5%')
diode(33,'SS56',F,'RAW24',82.4,84.,270)
diode(34,'TVS28',F,Z,91.32,84.,270)
cap(3,'47u',F,Z,91.02,74.30)
cap(4,'100n',F,Z,91.02,68.65)
res(72,'18k',F,'PILOT',85.70,64.7)
led(35,'Green','PILOT',Z,91.02,64.7)
def circuit():
    return {'name':PRJ,'schematic':'FieldIO','sheet':'Control','sheets':1,'sheetNames':['Control'],
      'board':{'width':mil(W),'height':mil(H),'layers':2},'parts':list(parts.values()),
      'powers':{G:'down',V:'up',F:'up',Z:'down'},
      'expect':{'decoupling':True},
      'pcb':{'mode':'routed','place':{k:[mil(x),mil(H-y),a]for k,(x,y,a) in place.items()},
          'tracks':[],'vias':[],'rules':{'clearance':7.5,'trackWidth':7.5,'minDrill':11.8,
          'minRing':5.85,'minAngle':45,'edgeClearance':15}}}
def engine(*args):
    e=Path(os.environ['EPRJ3_ENGINE'])/'scripts'/'build.js'
    return subprocess.run(['node',str(e),*map(str,args)],capture_output=True,encoding='utf8',cwd=WORK)
def geometry(d):
    dump(WORK/'circuit.json',d)
    q=engine('--design','circuit.json','--dir',WORK/'geo','--geometry')
    if q.returncode:raise ValueError(q.stderr[:900]+q.stdout[-300:])
    g=json.loads(q.stdout)
    dump(WORK/'geometry.json',g)
    return g
def statistics():
    print(len(parts),'parts',len(pads),'pads',len(set(p[-1]for p in pads.values())-{'NC'}),'nets',
          'estimate RMB',round(sum(stock[v][-1]for v in choices.values()),2))
if __name__=='__main__':
    statistics()
    g=geometry(circuit())
    print(str(g)[:255])
