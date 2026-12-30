"""S48 bench film, 25 fps. The telescope in part II is an inert length gauge."""
import math
from pathlib import Path
import os,hashlib
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'mechanical/Assist'
FILE=ROOT/'blender/A350-S48-Fit.blend'
LOC=Path(os.environ.get('A350_FRAME_CACHE',ROOT/'build'))/'S48-fit'
SIZE=(1600,900)
LAST=1450
CUT=600
KINDS=('01   |   S48   /   Window','02   |   S48   /   Cold fit')
# Local camera coordinates relative to G1. Use identical lenses across
# intervals of a compound move to avoid false changes in direction.
EYE=[(1335,-730,715),(0.,92.,245.),57.]
OPEN=[(553.,-411.,356.),(45.,16.,222.),62.]
CLEAR=[(741.,-642.,448.),(90.,11.,275.),51.]
STRIP=[(1165.,-260.,373.),(10.,22.,227.),52.]
SIDE=[(485.,-487.,344.),(47.,-4.,227.),58.]
SHOTS=(
 ('Station',1,*EYE),
 ('Window',76,(669.,-241.,433.),(35.,13.,226.),64.),
 ('Short key',151,(192.,270.,109.),(79.,62.,136.),69.),
 ('Two screws',225,(484.,-305.,381.),(72.,-36.,208.),77.),
 ('Break away',300,*OPEN),
 ('Raise',375,*CLEAR),
 ('Withdraw',450,*CLEAR),
 ('Posts',525,*OPEN),
 ('H3',600,*STRIP),
 ('Free length',675,*STRIP),
 ('Mockup',750,*SIDE),
 ('Upper nut',825,(26.,-190.,340.),(46.,-33.,296.),92.),
 ('Lower nut',900,(34.,205.,75.),(46.,48.,143.),88.),
 ('Close',975,(860.,-255.,336.),(20.,-10.,234.),62.),
 ('Register',1050,(360.,-191.,316.),(26.,-26.,240.),76.),
 ('Lock',1125,(-95.,-180.,379.),(14.,-31.,242.),60.),
 ('J45',1200,*STRIP),
 ('Pitch',1275,*STRIP),
 ('Angle',1375,(609.,-172.,290.),(45.,17.,226.),56.))
TITLES=(
 ('W01 · 参考姿态','S48 肩轴助力选件。全程为几何模拟，实物另需隔离、独立承托与防坠。'),
 ('01 · 离机合装','承框、透明片、十只限高套和金色压圈一同取出。此窗不承担人员防护。'),
 ('02 · 下固定点','第三颗螺钉用对边 3 mm 的特短工具。先轴向，后沿正 Y 取出。'),
 ('03 · 其余两处','承托窗框后，从正 X 面退出另外两颗螺钉。三根隔柱留在立座上。'),
 ('04 · 外移 6 mm','随底座的局部坐标。先沿正 X 平移 6 mm，让开三根隔柱。'),
 ('05 · 上提 100 mm','再沿正 Z 抬高 100 mm。避开底部主束，留意上方随动线。'),
 ('06 · 侧出 125 mm','在抬高位置继续沿正 X 退出 125 mm。基准姿态下无需拔主束。'),
 ('07 · 先柱后线','隔柱在 HP 布线之前安装。布线后，长套筒会与底部主束相撞。'),
 ('08 · H3 空架','切到另一装配阶段。无前臂、无腕、无主束、无高位挡柱。独立支承省略。'),
 ('09 · 空架量距','只用无压样规校对。168 mm 对应约 104.4°，不可把此角发给伺服。'),
 ('10 · 自由长度','下端为杆侧。样规只验证进件空间，实际气弹簧禁止带预压装拆。'),
 ('11 · 上座背面','上座薄螺母从梁的正 V 侧送入，避开红色护甲。'),
 ('12 · 下座背面','下座从局部负 32° 方向送入。螺纹起扣和防松须按供方图复核。'),
 ('13 · 样规回转','无压样规随两个球心回转。缸筒和活塞杆均为定长实体。'),
 ('14 · 高位挡柱','70° 空架校对高位挡柱。直径 10 mm 定位段进入肩座孔。'),
 ('15 · 反侧锁紧','后侧平垫与螺母，正侧 M6 螺钉。未模拟牙型、预紧力和冲击。'),
 ('16 · 接入支架','回到 J45 的 45° 参考姿态。装配架退出、布线完成后才能装窗框。'),
 ('17 · 伸缩示意','只看空架长度变化。原轨迹使用的肩角约为 43.2° 到 87.3°。'),
 ('18 · 条件','弹簧不能代替制动。失压、过强反推、停机和负载工况须另行验证。'))
assert len(SHOTS)==len(TITLES)
FIXED=('S48-F.01','S48-F.02','S48-F.03')
SPRING=('GS-R','GS-B','GS-L','GS-U')
HIGH=('P-HI','P-HI.01','W6-HI','N6-HI')
START=104.39957976889288
STD=(0.,0.,0.)


def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()


def interp(i,a,b):
    x=max(0.,min(1.,(i-a)/(b-a)))
    return x*x*(3.-2.*x)


def position(i):
    # G1 coordinates except tube insertion along +X and nuts in the
    # moving part frame. All data stored on object action channels.
    slots={}
    base=(6.*interp(i,317,354)+125.*interp(i,456,506),0.,100.*interp(i,384,436))
    for k in FIXED[:2]:
        slots[k]=(i<288,(125.*interp(i,234,287),0.,0.))
    slots[FIXED[2]]=(i<218,(16.4*interp(i,157,183),137.*interp(i,184,217),0.))
    q=45.+(START-45.)*interp(i,690,740)+(70.-START)*interp(i,985,1039)
    q-=25.*interp(i,1210,1262)
    q+=(87.2519344-45.)*interp(i,1283,1362)
    for k in SPRING:slots[k]=(i>=755,(125.*(1.-interp(i,755,810)),0.,0.))
    for k,f,ang in [('N4-U',832,90.),('N4-L',907,-32.)]:
        y=48.*(1.-interp(i,f,f+27))
        slots[k]=(i>=f,(-5.4*(1.-interp(i,f+28,f+54)),y*math.cos(math.radians(ang)),y*math.sin(math.radians(ang))))
    for k,f,dx in [('P-HI',1060,115.),('P-HI.01',1165,82.),('W6-HI',1128,-85.),('N6-HI',1147,-86.)]:
        slots[k]=(i>=f,(dx*(1.-interp(i,f,f+(52 if k=='P-HI'else 16 if dx<0 else 27))),0.,0.))
    return round(q,9),tuple(round(v,7)for v in base),{k:(on,tuple(round(v,7)for v in shift))for k,(on,shift)in slots.items()}


def frames():
    prev=None
    for i in range(1,LAST+1):
        shot=next(r for r in reversed(SHOTS)if i>=r[1])
        q,cap,slots=position(i)
        key=shot[0],q,cap,i<515,tuple((k,xyz)for k,(on,xyz)in slots.items()if on and ((k in FIXED)==(i<CUT)))
        if prev!=key:ref=i
        prev=key
        yield i,ref,shot,q,cap,slots
