"""IO12 25 fps service sequence. Animation is a visual assembly aid, not a safety proof."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'hardware'/'IO12'/'Bench'
LOC=ROOT/'build'/'io12'/'stand'
FILE=ROOT/'blender'/'A350-IO12.blend'
SIZE=(1600,900)
LAST=1400
# Name, first frame, assembly stage, centre (mm), view direction, horizontal field at centre (mm), lens.
SHOTS=(
 ('Stand',1,13,(-2.8,89.6,72.3),(.69,-1.36,1.04),651.,78),
 ('Bare',51,-1,(49.5,49.5,35.),(.01,-.24,1.7),199.,89),
 ('SMT',101,-2,(49.5,49.5,36.),(.01,-.24,1.7),199.,89),
 ('Keys',151,-3,(49.5,49.5,40.),(.58,-1.,1.72),240.,81),
 ('Plate',201,2,(-1.6,87.1,62.4),(.85,-1.2,.96),623.,79),
 ('Posts',251,3,(-3.3,88.5,61.2),(.35,-1.33,.94),577.,82),
 ('Logic',301,4,(-66,131,110.),(-.25,-1.44,.53),266.,78),
 ('Field',351,5,(47.5,133,111.),(.34,-1.55,.41),270.,76),
 ('Lanes',401,6,(48.,17.,22.),(1.3,-.59,1.52),376.,81),
 ('Hold',451,6,(50.,28.,17.),(.09,-.5,.92),134.,87),
 ('Seat',501,7,(49.,48.,45.),(.49,-1.,1.2),258.,79),
 ('Loads',551,7,(48.,3.,51.),(.26,-1.,.49),182.,88),
 ('Split',601,8,(-35,88,98.),(-.42,-1.2,.86),389.,79),
 ('SPI',651,9,(-18.,122.,121.),(.46,-1.,.81),172.,80),
 ('Pilot',701,10,(48.,85.,72.),(.68,-1.3,.86),374.,81),
 ('Inputs',751,11,(50.,105.,101.),(.36,-1.08,.51),303.,85),
 ('UART',801,12,(-40.,121.,143.),(.44,-1.35,.69),146.,77),
 ('Bench',851,13,(-3.6,90.2,69.3),(-.53,-1.22,.96),642.,78),
 ('KeyRead',901,13,(66.,81.,103.),(.105,-1.,1.08),349.,125),
 ('LoopRead',1156,13,(65.,51.,45.),(.10,-.65,1.45),245.,75),
 ('Card',1276,13,(-66.8,44.8,4.8),(.05,-.25,1.33),209.,82),
 ('Done',1326,13,(-2.8,89.6,72.3),(.69,-1.36,1.04),651.,78))
TITLES=(
 ('台架总装','A350  /  IO12　独立台架，执行器、气源与两路 CAN 均已移除'),
 ('裸板','99 × 99 × 1.6 mm　从方焊盘认 1 脚'),
 ('贴片','先装 89 个贴片件，核对灯珠与二极管的极性'),
 ('直插','再装 32 个直插件。S1 至 S12 均焊四脚，只用对角触点'),
 ('底座','B03 两翼螺钉沿长度错开 14 mm，先校正直角再紧固'),
 ('隔离柱','后板用 12 mm 柱，底板用 30 mm 柱'),
 ('控制板','S2 的 J13、J15、J17、J19 关闭。J20 至 J22 留空'),
 ('现场板','FIO1 装在右侧，J16 从下方进线。电源线另一端保持断开'),
 ('下穿','K12 至 K15 从按键板下方通过，先理顺四槽'),
 ('压条','装 B05 前确认导线都在槽内，盖条不得挤压绝缘层'),
 ('入位','将四个散端暂放前方，放下 IO12 后固定四角'),
 ('模拟负载','K12 至 K15 接同号 PH2。四路均不用真实阀或灯'),
 ('分线','K09 从 IO12 的 J9 分到 S2 的 J25 和 J26'),
 ('移位线','H01 单独连接 S2 和 FIO1 的 J9，六芯直序'),
 ('先导','K10、K11 对接 FIO1 同号先导口。禁止并接 S2 输出'),
 ('上排输入','八条 XH3 线逐列对接，不交叉。换线前切断全部电源'),
 ('只接收','S2 J7　1 接 GND　2 到 3.3 V 串口 RX　3 留空'),
 ('复核','复核 DC1、DC2、DC3 极性和保护，先完成断电逐芯测量'),
 ('上排仿真','虚拟只读记录　S1 至 S8 逐个按下并松开，观察 FIO1 对应绿灯'),
 ('下排仿真','虚拟只读记录　S9 至 S12 依次回到 S2 的四路 DI'),
 ('速查','铭牌列出两组 J9、回读掩码及 J7 线序'),
 ('完成','台架序列只验证采样路径。载流、停机和实机性能须另测'))
CARD={name:t+(39 if name in ('Logic','Field','Seat')else 19 if name in ('KeyRead','LoopRead')else 0)for name,t,*_ in SHOTS}
CARD.update(KeyRead=927,LoopRead=1165)
FIRST=901
def select(t):return next(s for s in reversed(SHOTS)if t>=s[1])
def visible(name,stage,board,kind,t):
    shot,_,s=select(t)[:3]
    if s<0:
        if board!='IO12':return False
        return kind=='PCB' or (s<=-2 and kind=='SMT')or s==-3
    if stage>s:return False
    if name.startswith('PARK-'):return 401<=t<551
    if 401<=t<551 and name.startswith(('LOOM-K1','PLUG-IO12-J1')):return False
    if shot=='Card'and (name.startswith(('LOOM-','PLUG-')) or name.startswith('IO12')):return False
    if shot=='Lanes'and name.startswith(('B05-', 'G1-','G2-','G3-','G4-')):return False
    if shot in ('Logic','Field','Seat'):
        event={'Logic':'S2','Field':'FIO','Seat':'IO12'}[shot]
        if name.startswith(event+'-M') and name.endswith(('-TW','-TS'))and t<select(t)[1]+37:return False
        if name=='LOOM-'+{'Logic':'DC1','Field':'DC2','Seat':'DC3'}[shot]and t<select(t)[1]+37:return False
    return True
def drop(board,t):
    shot,first=select(t)[:2]
    if (board,shot) not in (('S2','Logic'),('FIO','Field'),('IO12','Seat')):return 0.
    v=max(0.,min(1.,(t-first-5)/29))
    return round((1.-v*v*(3-2*v))*23.,5)
def signal(t,buffer):
    sample=t-FIRST
    if not 0<=sample<375:return -1
    fio,di,tick=buffer[sample]
    assert tick==4*(sample+1)
    v=fio|(di<<8)
    assert v.bit_count()<=1
    return v.bit_length()
def press(n,t):
    t0=FIRST+15+30*(n-1)
    if t0<=t<t0+15:return -.50
    if t in (t0-1,t0+15):return -.32
    if t in (t0-2,t0+16):return -.08
    return 0.
def lit(board,n,q):
    if q<0:return False
    if board=='S2':return n in (3,4)
    if board=='IO12':return n<=8 or n==26 or (q>=9 and n==8+q)
    if board=='FIO':return n==35 or (0<q<=8 and n==8+q) or (q>=9 and n==20+q)
    return False
def legend(q):
    a=1<<(q-1)if q else 0
    return ('S%02d'%q if q else'IDLE',f'FIO    {a&255:02X}',f'DI       {a>>8:02X}')
def frames(buffer):
    seen={}
    for t in range(1,LAST+1):
        shot=select(t)
        q=signal(t,buffer)
        descent=[drop(b,t)for b in ('S2','FIO','IO12')]
        state=(shot[0],q,*descent,*[press(i,t)for i in range(1,13)],shot[0] in ('Logic','Field','Seat')and t-shot[1]>=37)
        yield t,seen.setdefault(state,t),shot,q,descent
