"""A350 IO12, unpowered keys and optically coupled feedback. Component view, mm, +Y down."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
SUPPORT=ROOT.parent/'FIO'/'source'
HERE=Path(os.getenv('IO12_ROOT',ROOT.parents[1]/'build'/'io12')).resolve()
assert HERE!=ROOT and not HERE.is_relative_to(ROOT)
os.environ['EV_A350']=str(HERE)
sys.path.insert(1,str(SUPPORT))
import fio
from fio import *
PARENT=ROOT
PRJ='A350-IO12'
V=G=F=Z=None # No planes. Keep the field islands separate on the board.
VT='T24';GT='T0'
COLS=[16.5,38.5,60.5,82.5]
stock.update({
 'SS36':('SS36(SMA)','C7428237','NH','60 V 串联防反接，1 K / 2 A',.50),
 'DC':('KF350-3.5-2P','C474892','Cixi Kefa Elec','3.5 mm 螺钉端子，导线从右侧进入',1.4),
 '3k3':('PS06W2F3301T5E','C2785667','UNI-ROYAL','3.30 kΩ 1% 1/2 W',.16),
 'KSA':('KSA0M312 LFS','','C&K / Littelfuse','Y33A31215FP 直插常开 1.325 N 银触点',6.0),
 'EL817C':('EL817(C)-G','C160821','Everlight','DIP-4 光耦，1 A / 2 K / 3 E / 4 C',1.4),
 'Split':('B6B-XH-A(LF)(SN)','C144397','JST','XH 2.50 mm 6P 立式，分接两组 DI',2.5)})
datasheets.update({
 'KSA':'https://www.ckswitches.com/media/1456/ksa_ksl_mk2.pdf',
 'EL817C':'https://en.everlight.com/wp-content/plugins/ItemRelationship/product_files/pdf/EL817-G.pdf',
 'Split':datasheets['PNP']})
KSA=('KSA_P508_762',[(1,-2.54,-3.81,1.8,1.8,.95),(2,2.54,-3.81,1.8,1.8,.95),
    (3,2.54,3.81,1.8,1.8,.95),(4,-2.54,3.81,1.8,1.8,.95)],6.2,6.2,4.7,0.,0.)
XH6=('J_Split',[(i+1,(i-2.5)*2.5,0,1.75,1.75,.95) for i in range(6)],17.4,5.75,7.,0.,.4)
# PS06 maximum body per manufacturer, same pads as generic 1206.
PS06=chip('R1206',2.95,1.32,1.8,3.25,1.70,.65)
def limit(i,a,b,x,y,ang=0):
    put('R'+str(i),'3k3',[a,b],PS06,x,y,ang,symbol='RES')
def key(i,a,b,x,y):
    # Local pad IDs clockwise from NW. Use only opposite corners. 2,4 are soldered and left unrouted.
    put('S'+str(i),'KSA',[a,'NC',b,'NC'],KSA,x,y,names='A DUP B DUP',L=[1,2],R=[3,4],
        note='本板脚号从左上顺时针。仅用对角 1、3。2、4 焊接但不接线，内部有并脚。')
for i,x in enumerate(SENSE):
    j=i+1;k=4*i+1
    fio.region=f'INPUT {j}'
    p,s,z,t,indicator=(v+str(j)for v in ('P','I','Z','KEY','IND'))
    con(j,'PNP',[p,s,z],x,5.9,note=f'接 FIO1 J{j}，仅台架模拟')
    res(k,'18k',p,indicator,x-1.565,10.8)
    led(j,'Amber',indicator,z,x+.41,13.3)
    diode(j+8,'4148WS',indicator,z,x+.585,15.56)
    for h in range(3):limit(k+1+h,p,t,x-1.065,18.20+h*2.75)
    key(j,t,s,x,32.)
fio.region='RETURN'
put('J9','Split',['DI1','DI2',GT,'DI3','DI4',GT],XH6,5.,68.,90,note='分支到 S2 J25、J26。不要接 S2 J9。')
for i,x in enumerate([5.,94.]):
    con(10+i,'Pilot',[VT,'LOW'+str(1+2*i),'LOW'+str(2+2*i)],x,47.,90 if i==0 else 270,note=f'接 FIO1 J{10+i}。先拆下 S2 驱动线。')
for i,x in enumerate(COLS):
    j=i+1;k=33+7*i
    fio.region=f'PILOT {j}'
    low,press,em,coll,p,r,ledn,an=(v+str(j)for v in ('LOW','K','DI','C','F','RET','LA','OA'))
    key(j+8,GT,press,x,47.)
    for h in range(3):limit(k+h,low,press,x+1.065,54.7+h*2.65)
    for h in range(2):limit(k+3+h,VT,coll,x-1.27-2.80*h,65.8,270)
    put('U'+str(j),'EL817C',[an,r,em,coll],EL,x,74.3,90,names='A K E C',R=[4,3])
    fio.region=f'LOAD {j}'
    led(j+16,'Green',ledn,an,x,81.85)
    diode(j+20,'4148WS',ledn,r,x+.175,84.7)
    limit(k+5,p,ledn,x-4.25,85.5,90)
    limit(k+6,p,r,x,88.65)
    con(j+11,'Load',[p,r],x,94.15,note=f'接 FIO1 J{j+11}，只接小电流模拟负载')
fio.region='TEST SUPPLY'
con(16,'DC',['RAW',GT],93.5,57.5,90,note='外部独立熔断和限流，24 V ±5%')
diode(25,'SS36',VT,'RAW',93.5,65.6,90)
cap(1,'100n',VT,GT,93.5,70.45,0)
res(61,'18k',VT,'READY',93.5,73.45,0)
led(26,'Amber','READY',GT,93.5,76.25)
diode(27,'4148WS','READY',GT,93.675,78.9)
def circuit():
    return {'name':PRJ,'schematic':'IO12','sheet':'Loopback','sheets':1,'sheetNames':['Loopback'],
      'board':{'width':mil(W),'height':mil(H),'layers':2},'parts':list(parts.values()),
      'powers':{},
      'expect':{'decoupling':True},
      'pcb':{'mode':'routed','place':{k:[mil(x),mil(H-y),a]for k,(x,y,a) in place.items()},
          'tracks':[],'vias':[],'rules':{'clearance':7.5,'trackWidth':8,'minDrill':11.8,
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
