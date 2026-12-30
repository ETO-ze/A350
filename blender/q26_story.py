"""Shot cuts, views and local translations for the Q26 unpowered bench.
All moving parts are supported independently. At a cut, omit the interrupted
work (hose isolation, moving loose screws, changing fixture location).
"""
from pathlib import Path
import json,math
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
LOC=ROOT/'build/blender/Q26'
KIT=json.loads((LOC/'kit.json').read_bytes())
FILE=ROOT/'blender/A350-Q26.blend'
SIZE=(1600,900)
LAST=1325
# Detail shots rotate the complete tool so the service face is up.
# Upright cutaways retain world height above W01. In both views lengths
# and movements remain exactly 1:1 as represented in the customer STEP.
SHOTS=(
 ('Pair',         1, 'pair',     (0,-20,87),    (.82,-1.6,.56), 444, 76),
 ('Cartridge',   76, 'inverse',  (0,45,102),   (1.,-.66,.65), 343, 85),
 ('Artwork',    151, 'pcb',      (0,64.5,155), (.02,-.26,1.), 68, 92),
 ('Contacts',   201, 'pcb',      (0,64,160),   (.37,-.56,1.), 78, 90),
 ('Sensors',    256, 'inverse',  (0,50,146),   (1.,-.33,.92),136, 86),
 ('Cap',        321, 'inverse',  (0,96,163),   (.88,-.78,.88),137,87),
 ('U-turn',     401, 'inverse',  (-40,85,104),(.94,-.55,.47),390,84),
 ('Clamps',     491, 'inverse',  (0,0,97),     (.50,.60,1.), 198,88),
 ('Locators',   556, 'inverse',  (0,-17,93),   (.28,-1.2,.84),146,74),
 ('Breakaway',  621, 'upright',  (0,0,113),    (1.,-.44,.31),259,86),
 ('Slide',      671, 'upright',  (0,134,97),   (1.,-.15,.51),555,72),
 ('Lift',       746, 'upright',  (0,340,139),  (1.,-.6,.52), 537,85),
 ('Rest',       837, 'upright',  (-3,413,71),  (.63,.55,.34),416, 90),
 ('Bore',       906, 'inverse',  (0,0,69),     (0.,-.075,1.), 152,95),
 ('Vacuum',     966, 'inverse2', (0,-5,96),    (-.64,-1.,.78),247,90),
 ('Travel',    1041, 'upright2', (0,147,99),   (-1.,-.15,.54),544,81),
 ('Pilots',    1106, 'upright2', (0,367,143),  (-1.,-.60,.47),534,87),
 ('Park',      1196, 'upright2', (3,427,71),   (-.68,.60,.4),405,83),
 ('Ready',     1261, 'pair',     (0,-24,90),   (.76,1.61,.57),475,88))
STILLS={'Pair':33,'Cartridge':115,'Artwork':180,'Contacts':251,'Sensors':290,'Cap':371,
        'U-turn':449,'Clamps':530,'Locators':603,'Breakaway':661,'Slide':709,
        'Lift':789,'Rest':895,'Bore':931,'Vacuum':984,'Travel':1075,'Pilots':1148,
        'Park':1252,'Ready':1300}
def shot(i):
    return next(s for s in reversed(SHOTS)if s[1]<=i)
def mix(i,a,b):
    u=min(1.,max(0.,float(i-a)/(b-a)))
    return u*u*u*(10.+u*(6.*u-15.))
def t(x=0.,y=0.,z=0.):
    b=np.eye(4);b[:3,3]=(x,y,z)
    return b
def detail(label):
    return label.startswith('inverse')or label=='pcb'
def mount(k,label):
    # RFQ XYZ to display XYZ. These transforms are rigid, including the
    # complete switch from back-face inspection to the upright cradle.
    m=np.array(KIT['frames'][k]['mount'])
    m[0,3]=m[1,3]=0.
    if label=='pair':m[0,3]=(-89. if k=='T1'else 89.)
    if detail(label):
        m[1:3]*=-1
        m[2,3]=0.
    return m

def track(i,k,g):
    seq=KIT['frames'][k]['path']
    def between(a,b,j):
        w=mix(i,a,b)
        return (1.-w)*np.array(seq[j])+w*np.array(seq[j+1])
    times=(627,641,642,731,753,776,777,802,803,832)if k=='T1'else (1042,1051,1052,1102,1113,1135,1136,1162,1163,1190)
    times=list(times);times[2]=max(times[2],times[1]+1.)
    res=np.zeros(3)
    for j,(a,b)in enumerate(zip(times[::2],times[1::2])):
        if i<a:break
        res=between(a,b,j)
    return res

def state(i,k,n,r):
    phase=shot(i)[2]
    M=mount(k,phase)
    L=np.asarray(r['local'])
    g=r['kind']
    x=np.zeros(3)
    on=(k==('T2'if phase.endswith('2')else'T1'))
    if phase=='pair':return g!='rest',M@L
    if phase=='pcb':
        on=k=='T1'and (n=='YT1'or (n.startswith('YJ')and i>=201))
        if n.startswith('YJ'):x[1]=12.*(1.-mix(i,202,243))
        return on,M@t(*x)@L
    if detail(phase)and g in ('rest','rack'):on=False
    if (837<=i<=905 or 1196<=i<=1260)and g in ('rack','fixed','reference'):on=False
    if i>=321 and g=='hose':on=False
    if k=='T1':
        if g=='capbolt':
            x[1]=KIT['cap']*mix(i,331,351)
            on&=i<=354
        if g=='cap':
            x[1]=KIT['cap']*mix(i,356,374)
            x[0]=KIT['pull'][-1][0]*mix(i,375,397)
            on&=i<=399
        if g=='lead':
            points=np.array(KIT['pull'])
            for j,(a,b)in enumerate([(407,426),(427,435),(436,453),(454,483)]):
                x+=(points[j+1]-points[j])*mix(i,a,b)
            on&=i<=486
        if 906<=i<=965:
            return g in ('fixed','reference'),M@L
    if g in ('clamp','low'):
        p,q=(500,543)if k=='T1'else(972,997)
        x[1]=KIT['bolt']*mix(i,p,q)
        parked=(837<=i<=905 if k=='T1'else 1196<=i<=1260)
        if g=='low' and parked:
            u,v=(840,879)if k=='T1'else (1198,1237)
            M0=np.array(KIT['frames'][k]['mount'])
            P=np.array(KIT['frames'][k]['parking'][n])
            return on,M@t(0.,-KIT['bolt']*(1.-mix(i,u,v)),0.)@np.linalg.inv(M0)@P
        on&=i<=q+4
    if g=='pilot':
        p,q=(564,604) if k=='T1'else(1004,1031)
        x[1]=KIT['bush']*mix(i,p,q)
        on&=i<=q+5
    if g=='slide':
        x=track(i,k,g)
    return on,M@t(*x)@L

def data():
    for k,info in KIT['frames'].items():
        for n,r in info['actors'].items():yield k,n,r
def keys():
    return [(s[0],s[1],e[1]-1)for s,e in zip(SHOTS,(*SHOTS[1:],(None,LAST+1)))]

import os,hashlib
SOURCE=ROOT/'mechanical/Interface/Q26'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def directory():
    return Path(os.environ.get('A350_FRAME_CACHE',ROOT/'build'))/'Q26'/sha(FILE)[:14]
TITLES=(
 ('工具对照','左为夹爪，右为双吸盘。仅演示隔离后的台架试配。'),
 ('夹爪背面','翻看夹爪，红色弯壳把 M8 尾线固定成形。'),
 ('YT1','34 × 30 mm 分线板，正面朝上。'),
 ('防误插','8 针接主线，3 针接闭爪，4 针接张爪。'),
 ('检测线','两路开关线各自回弯，沿负 v 方向入板。'),
 ('尾线压盖','示意已断能、已卸管并独立承托。取下压盖。'),
 ('整根拔出','两头解锁后同步退出，弯壳和尾线一起移开。'),
 ('夹紧螺钉','承托滑板后退出四颗 M3，分开保管两种长度。'),
 ('圆孔和短槽','取出两只自由滑套，保留停靠桥。'),
 ('工作方向','回到台面方向。移动前核实靶片和检测头的间隙。'),
 ('平移','沿正 v 平移，避开传感器和停靠柱。'),
 ('跨过托柱','先抬高，再平移，对齐四根托柱后下降。'),
 ('暂存','两颗短螺钉把夹爪滑板固定在检修托架上。'),
 ('中心净孔','从滑板一侧看，固定桥中心孔为 26.60 mm。'),
 ('真空工具','托架移到右侧。吸具已断气卸管，单独支承。'),
 ('移出吸具','定位套取出后，靶片随吸具滑板一起移开。'),
 ('导向柱','带销的两根托柱先对位，吸盘横梁从中间通过。'),
 ('固定吸具','检查四点落座和横梁间隙，装回两颗短螺钉。'),
 ('装配背面','原厂快换件仍需按认可图核实。请勿照此带压操作。'))
