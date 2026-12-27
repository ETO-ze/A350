"""C6. A six-bay insert for the two wide rests and the PB1/PB3 carrier.

The workpiece is located by each small cell individually. Supplied P14
blocks are a repeatable surrogate, not a payload allowance in addition.
"""
from .geometry import *
from . import pcb_carrier as pb
from .cal_block import pieces
from .validation import internal,overlap,bolt_check,state
from a350 import spec as s
from a350.fixtures import TAG_X,C6_TAG
from a350.c6marks import CENTRES
D=s.ROOT/'mechanical'/'C6'
ROWS=(-36.,-21.6,-7.2,7.2,21.6,36.)
FLOOR=1.55
RIM=10.20
LID=1.
YMAX=44.
CASE_Z=14.8
MASK=C6_TAG
def bridge():
    # Two blind pockets on -Z, 1.3 roof. Preserve continuous rail strips
    # and all six holes of the baseline bridge.
    b=pb.crosspiece()
    b.code='PB2L';b.desc='减重提手横梁'
    b.raw=cut(b.raw,*[plate(40.,20.,4.3,3.,cx=x,z=-1.)for x in (-28.5,28.5)])
    b.note='仅背面铣两处减重盲腔，余厚 1.30。提手沉孔也从背面加工。替换 PB2。'
    b._data=b._solid=None
    return b

def tray():
    base=plate(73.6,YMAX*2,RIM,2.1)
    for sx in (-1.,1.):
        for sy in (-1.,1.):
            base=join(base,plate(16.5,11.,7.5,3.5,41.25*sx,44.*sy,2.7))
    base=cut(base,*[plate(70.,12.8,11.,1.75,cy=y,z=FLOOR)for y in ROWS])
    t=Part('C61','六槽承料盒',base,'PA12','31373A','MJF',
        'PA12-HP，清粉后配钻。座面与上口复平，四耳着座，底部悬空。复核六槽净空。')
    t.drill(pb.BOARD,3.6,start=RIM,depth=7.5,through=True,note='按 PB1 实配')
    return t

def lid():
    # The side scallops expose the two posts and provide finger purchase.
    t=math.sqrt(.5)
    a=path((-45.9,49.5),[
        (45.9,49.5),(45.9+3.6*t,45.9+3.6*t,49.5,45.9),(49.5,42.),
        (46.+3.5*t,42.-3.5*t,46.,38.5),(41.5,38.5),
        (41.5-3.5*t,35.+3.5*t,38.,35.),(38.,-35.),
        (41.5-3.5*t,-35.-3.5*t,41.5,-38.5),(46.,-38.5),
        (46.+3.5*t,-42.+3.5*t,49.5,-42.),(49.5,-45.9),
        (45.9+3.6*t,-45.9-3.6*t,45.9,-49.5),(-45.9,-49.5),
        (-45.9-3.6*t,-45.9-3.6*t,-49.5,-45.9),(-49.5,-42.),
        (-46.-3.5*t,-42.+3.5*t,-46.,-38.5),(-41.5,-38.5),
        (-41.5+3.5*t,-35.-3.5*t,-38.,-35.),(-38.,35.),
        (-41.5+3.5*t,35.+3.5*t,-41.5,38.5),(-46.,38.5),
        (-46.-3.5*t,42.-3.5*t,-49.5,42.),(-49.5,45.9),
        (-45.9-3.6*t,45.9+3.6*t,-45.9,49.5)],0.,LID)
    cover=Part('C62','透明限位盖',a,'PC','B4D4DA','切割',
        '透明实心 PC 板，冷加工，去毛刺。四角压紧，不计为独立防跌落装置。')
    cover.drill(pb.BOARD,3.5)
    return cover

def insert(A,count=6):
    if count not in (0,2,4,6):raise ValueError(count)
    A.stage='C6'
    def put(p,z,x=0.,y=0.,name=''):
        return A.put(p,'loadT1',offset(x,y,z-40.),name)
    put(pb.frame(),13.,name='P01')
    put(tray(),CASE_Z)
    put(lid(),CASE_Z+RIM)
    washer=Part('PN3','PA66 小垫圈 3.2 × 6 × 0.5',cyl(3,0,.5),'PA66',pb.PEARL,'采购','每角上表面各一片，复用 B99。')
    washer.drill((0.,0.),3.2)
    for i,(x,y)in enumerate(pb.BOARD,1):
        a=put(washer,26.,x,y,f'PN3-{i}B')
        A.bolts(a,0,3,12,'P01',grip=9.,limit=4.5,note='压紧盖板、垫片和承料盒后测量，螺钉端不得穿出')
    put(pb.handle(),32.6,name='P02')
    b=put(bridge(),28.)
    A.bolts(b,range(4),2.5,10,'P01',limit=6.5)
    A.bolts(b,[4,5],3,8,'P02',limit=7.5)
    tag=Part('PB4','哑光识别贴片',plate(16,16,.2,1.8),'PETG',pb.PEARL,'切割','含胶 0.20，黑框 12。左 13，右 16。')
    for x,k in zip(TAG_X,(13,MASK)):put(tag,32.6,x,0.,f'ID{k}')
    patch=Part('C63','盖板识别片',plate(22.,12.,.2,1.),'PETG',pb.PEARL,'切割',
        'C6-A 至 D 各一枚，哑白底黑图案。贴在透明盖上，含胶 0.20。')
    for (x,y),label in zip(CENTRES,'ABCD'):put(patch,26.,x,y,'C63-'+label)
    if count:
        p=pieces()['P14']
        for j,y in enumerate(ROWS,1):
            if abs(y)<count*7.2:put(p,CASE_Z+FLOOR,0.,y,f'P14-{j}')
    return A
def carrier(count=6):return insert(Assembly(),count)

def modify(A,count=6):
    # Change only the removable carrier. WB1 and two empty-seat codes
    # are unaltered. Preserve frame groups of the remainder of the station.
    B=Assembly()
    B.items={k:v for k,v in A.items.items()if v.group!='loadT1'}
    B.parts={v.part.code:v.part for v in B.items.values()}
    B.screws=[x for x in A.screws if x['id']in B.items]
    return insert(B,count)
def station(count=6,*,q1=True):
    from .wrist import nominal
    B=Assembly()
    a=pb.build_station()
    B.items={k:v for k,v in a.items.items()if v.group!='loadT1' and not k.startswith('Nest-T1-')}
    B.parts={v.part.code:v.part for v in B.items.values()}
    B.screws=[x for x in a.screws if x['id']in B.items]
    B.stage='B99'
    t=pb.tray()
    for j,data in enumerate((s.PICK,s.DROP)):
        x,y,_=data['T1'];key=f'Nest-T1-{j+1}'
        n=B.put(t,'0',offset(x,y),key)
        B.bolts(n,range(4),4,22,'W01',limit=16,note='沿用 W11 螺钉')
        ink=B.items.pop('Mark'+str(31-j*10))
        B.put(ink.part,'0',ink.T,'Mark'+str(33-j*10))
    insert(B,count)
    return nominal(B)if q1 else B

def check():
    A=carrier()
    F={'loadT1':offset(z=40.)}
    print([(k,round(p.data[-1]*1000,4))for k,p in A.parts.items()])
    print('mass',len(A.items),sum(i.part.data[3]for i in A.items.values())*1000)
    print('bolts',len(bolt_check(A,F)),internal(A))
    print('conflicts',overlap(A,F,min_volume=.00001))
if __name__=='__main__':check()
