"""Flip99 assembly illustration. Absolute frames start at 1. mm, +Y stays north."""
from math import pi,cos,sin

SIZE = (1440,960)
LAST = 650
TURNS = (223,440)
# shot, start, board, pose, outward vector, target, ortho width
SHOTS = (
    ('Kit',1,'S2','explode',(.90,-1.25,.84),(0,0,43),278.),
    ('Low',51,'S2','low',(.19,-.47,1.48),(0,0,21),251.),
    ('C65',101,'S2','low',(.45,-.4,1.15),(-41.,-42.,22.5),34.),
    ('J7',141,'S2','low',(-.28,-.5,1.12),(45.,41.,24.),39.),
    ('S2',181,'S2','front',(.55,-.95,1.68),(0,0,27.5),291.),
    ('TurnS',223,'S2','turn',(.55,-1.,.87),(0,0,53),340.),
    ('RearS',308,'S2','rear',(.045,-.24,1.55),(0,0,28.),248.),
    ('Slot',353,'S2','rear',(.22,-.52,1.17),(-19.5,44.,36.),29.),
    ('FIO',393,'FIO','front',(.33,-.9,1.1),(0,0,27.),267.),
    ('TurnF',440,'FIO','turn',(-.41,-1.,.79),(0,0,53),342.),
    ('RearF',525,'FIO','rear',(.105,-.3,1.35),(0,0,28.),253.),
    ('Q1',570,'FIO','rear',(-.18,-.55,1.18),(37.75,-36.5,36.),37.),
    ('Edge',611,'FIO','rear',(.28,-1.,.11),(0,0,26.),195.))
CLOSE = {'C65','J7','Slot','Q1'}
TITLES=(
 ('F99 叠装','F99  /  上下框同形。分解图只示装配层次。'),
 ('S2 单框','先留底框，核正面贴片位置。'),
 ('C65','C65 旁只留矮头螺钉。'),
 ('J7','J7 的 5 号固定脚也在框角。'),
 ('S2 双框','正面用长柱。翻面前固定所有松件。'),
 ('S2 翻面','离台后绕南北方向翻面。手部省略。'),
 ('S2 背面','北端仍在上，板上左右互换。'),
 ('J6 屏蔽脚','J6 有四个长槽，注意两种长度。'),
 ('FIO1 正面','同一套支架也适配 FIO1。'),
 ('FIO1 翻面','手动扶稳两框。保持元件远离台面。'),
 ('FIO1 背面','FIO1 背面有 108 个通孔焊盘。'),
 ('Q1','从背面看，Q1 的 1 脚在右。'),
 ('台面间隙','先复测脚垫和最高元件的净空。'))


def shot(n):
    return next(x for x in reversed(SHOTS) if n>=x[1])


def flow(t):
    v=min(1.,max(0.,t))
    return v*v*v*(10+v*(-15+6*v))


def motion(frame):
    _,first,_,mode,*_=shot(frame)
    if mode=='turn':
        i=frame-first
        return 27.9+58.*(flow(i/20.)-flow((i-64)/20.)), pi*flow((i-20)/44.)
    return 27.9, pi if mode=='rear' else 0.


def visible(name,board,kind,f):
    _,_,b,m,*_=shot(f)
    if board:
        if board!=b:
            return False
        if kind=='Board':
            return True
        return m!='explode' and (m!='low' or kind=='SMT')
    return m!='low' or not name.startswith(('T-Frame','T-Leg','T-Foot','T-Mark'))


def shift(tag,f):
    mode=shot(f)[3]
    if not tag.startswith('T-'):
        return 0.
    if mode=='explode':
        return {'Leg':9.,'Screw':39.,'Frame':24.,'Foot':24.,'Mark':24.,'Washer':0.}[tag.split('-')[1]]
    if mode=='low' and tag.startswith('T-Screw'):
        return -28.
    return 0.


def world(position,frame):
    height,angle=motion(frame)
    x,y,z=position[0]-49.5,position[1]-49.5,position[2]-7.3
    return x*cos(angle)+z*sin(angle),y,height-x*sin(angle)+z*cos(angle)
