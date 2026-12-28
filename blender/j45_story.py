"""Shot plan, in mm. Each clip starts with all loads independently held.
A cut omits any hand tools and operations such as turning a screw.
"""
from math import sqrt
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'assembly/Drive/Jig45'
DATA=json.loads((SOURCE/'Story.json').read_bytes())
LOC=ROOT/'build/blender/Jig45'
FILE=ROOT/'blender/A350-J45.blend'
SIZE=(1600,900)
# name, first, mode, stage, stand digits, target, camera direction, width at target, moving key
SHOTS=(
 ('Rest',       1,'still','F4','2345', (0,180,167), (1.23,.79,.60), 765,''),
 ('Deck',      56,'still','H1','',     (0,185,32),  (.57,.70,1.4), 528,''),
 ('H3',       106,'slide','H3','',     (71,82,247), (1.09,-1.,.43), 543,'H3'),
 ('Cheek',    166,'still','H3','2',    (28,94,245), (1.,-.65,.20), 151,''),
 ('Elbow',    221,'still','H4','23',   (12,169,239),(1.,.57,.29), 414,''),
 ('R5',       271,'slide','R5','23',   (-75,228,281),(-1.05,-1.,.79),451,'R5'),
 ('Roll',     331,'still','R6','234',  (-16,286,255),(-1.04,.78,.25),239,''),
 ('R7',       376,'slide','R7','234',  (76,317,292),(1.,1.,.47), 397,'R7'),
 ('F4',       436,'slide','F4','234',  (55,324,254),(.82,1.,.06), 465,'F4'),
 ('Plug',     511,'still','F4','234',  (-29,372,287),(-.55,1.,.35),159,''),
 ('Nose',     566,'still','F4','2345', (27,321,246),(1.2,-.38,.08),162,''),
 ('Complete', 616,'still','F4','2345', (8,213,170), (1.,.32,.38), 748,''),
 ('Feet',     671,'still','F4','2345', (30,318,68), (.87,1.,.55), 171,''),
 ('Tab',      721,'pull','F4','2345',  (88,319,67), (.32,1.,.55),268,'5'),
 ('Drop',     776,'drop','F4','2345',  (33,325,254),(1.,.012,.048),100,'5'),
 ('Right',    826,'out','F4','2345',   (63,321,168),(.83,1.,.18),443,'5'),
 ('Left',     886,'liftout','F4','234',(-76,319,168),(-.64,1.,.19),451,'4'),
 ('Upper',    951,'liftout','F4','23', (59,224,180),(.56,.89,.44),546,'3'),
 ('Lower',   1016,'liftout','F4','2',  (46,104,163),(.79,-1.,.33),507,'2'),
 ('Exit',    1081,'deck','F4','',      (0,295,124), (1.3,-.22,.77),844,''),
 ('Clear',   1156,'clear','F4','',     (0,176,164), (1.23,.79,.60),765,''))
LAST=1225

TITLES=(
 ('断能定位','隔离并核实电源、气源和储能。各轴、立柱另有独立支承，图中省略。'),
 ('H1 临时底板','以 W01E 原孔架高 40 mm。确认六根隔套，暂不装上料座。'),
 ('H3 肩部合装','保持 J2 为 45°，沿 X 正侧送入已预装的上臂。'),
 ('N2 肩托','先对 A21 下缘，再核正 X 侧挡边。不可用螺钉强拉到位。'),
 ('H4 肘部','N3 用唯一的 170 mm 立柱。斜面贴 A31，避开 A32。'),
 ('R5 滚转组件','从 X 负侧平移接入 A31。保持 J4 零位并单独约束。'),
 ('R6 腕背梁','N4 单独向 X 负侧抽出。让开 J5 定子和 A42 安装孔。'),
 ('R7 腕俯仰','从 X 正侧对准 A42。插头留在核定方向，另托转子。'),
 ('F4 末轴合装','J5 保持 −55°。连同 A51 平移对孔，避免转动 J6 子装配。'),
 ('J5 插头','复查 J5 插头 M5 和 A53、A54。带线后另行试装。'),
 ('N5 腕托','A52 下缘为 −70°。托块中心比柱中心向前偏 6 mm。'),
 ('四点复查','确认各轴另有支承。此处停止合装，不带夹具运行。'),
 ('先卸载','接管腕部与柱重，卸下柱脚两颗 M5×30，底部两颗不动。'),
 ('抽出落差垫','紧固件已取出。向 X 正侧平拉 8 mm 厚金色垫片。'),
 ('受控下降','支承立柱缓降 7 mm。检查托面已分离，柱脚离板 1 mm。'),
 ('移出 N5','保持高度，向 X 正侧移出 152 mm，移交独立支承。'),
 ('移出 N4','卸载、卸两钉、抽垫后，下降 7 mm，从 X 负侧移出。'),
 ('移出 N3','先拆两钉和垫片。单独承托肘部，立柱向 X 正侧移出。'),
 ('移出 N2','肩部和回转轴另有约束。挡边脱开后才横移。'),
 ('撤出底板','卸六颗 M4×60。底板先升 10 mm，再沿 Y 正向退出。'),
 ('清点移交','取走隔套，清点 53 件。确认台面无遗留，再继续法兰和线束装配。'))

CARD={s[0]:s[1] for s in SHOTS}
CARD.update(H3=152,R5=317,R7=422,F4=497,Tab=762,Drop=813,Right=869,Left=935,
            Upper=1001,Lower=1066,Exit=1140)


def take(i):
    return next(t for t in reversed(SHOTS)if t[1]<=i)


def ease(t):
    r=min(1.,max(0.,t))
    return r*r*r*(10.+r*(6.*r-15.))


def pose(frame):
    """Return visible references and world-space translation for every moving body."""
    name,start,mode,stage,digits,_,_,_,token=take(frame)
    t=frame-start
    trip=DATA['travel']
    visible=set(DATA['frames'][stage])
    shift={}
    if mode!='clear':
        visible.update(DATA['deck'])
    for ch in digits:
        visible.update(DATA['slots']['N'+ch]['items'])
    if mode=='slide':
        sub=DATA['cuts'][stage]
        finished={'H3':46,'R5':46,'R7':46,'F4':61}[stage]
        delta=sub['sign']*trip['slide']*(1.-ease((t-7)/(finished-7)))
        if t<finished+5:
            visible.difference_update(sub['screws'])
        shift.update({k:(delta,0.,0.)for k in sub['moving']})
    if mode in ('pull','drop','out','liftout'):
        key='N'+token
        entry=DATA['slots'][key]
        xyz=entry['sign']*trip['side']
        post=set(entry['items'])
        shim=key+'-Shim'
        release={key+'-Foot.03',key+'-Foot.04'}
        visible.difference_update(release)
        post.difference_update(release|{shim})
        if mode=='pull':
            shift[shim]=(xyz*ease((t-7)/34),0.,0.)
        else:
            visible.remove(shim)
            vertical=trip['down']*{'drop':ease((t-8)/28),'out':1.,'liftout':ease((t-4)/16)}[mode]
            lateral=xyz*{'drop':0.,'out':ease((t-6)/36),'liftout':ease((t-22)/33)}[mode]
            shift.update({k:(lateral,0.,-vertical)for k in post})
    if mode=='deck':
        visible.difference_update(k for k in DATA['deck']if k.startswith('J45-01.'))
        shift['J45-01']=(0.,trip['deck']*ease((t-25)/37),trip['lift']*ease((t-6)/16))
    assert set(shift)<=visible
    return visible,shift


def frames():
    """A repeated still frame is encoded at its true time, rendered once."""
    last=None
    ref=0
    for f in range(1,LAST+1):
        shot=take(f)
        visible,delta=pose(f)
        token=(shot[0],visible,delta)
        if token!=last:
            ref=f
        yield f,ref,shot,visible,delta
        last=token
