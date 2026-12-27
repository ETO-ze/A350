"""B99 option. Carry a separate unpowered 99 by 99 board with the stock T1 hooks."""
from .geometry import *
from .console import BOARD,board,bodies
from .validation import state,internal,overlap,bolt_check
from .station import build_station
from a350 import spec as s

D=s.ROOT/'mechanical'/'B99'
DENSITY['PA66']=1.14
POST=pairs(53,8)
SADDLE=pairs(49,37)
from a350.fixtures import RIGHT as ID,TAG_X
GOLD='CE9D4B';RED='9E1227';PEARL='EDF0E8'
# Z references are heights above W01 with the carrier fully seated.
def frame():
    # First face it to 15, then leave four lands at 4.5 and side towers at 15.
    rim=cut(plate(111.,108.,2.5,6),plate(97.,97.,4.5,20,z=-1))
    for x,y in BOARD:rim=join(rim,cyl(3.6,2.5,4.5,x,y))
    for x in (-53,53):
        rim=join(rim,rect(x-2.5,x+2.5,-13,13,1,2.5,15.))
    frame=Part('PB1','电路板托框',rim,'6061-T6',RED,'CNC','薄边对称去料。四角支承面共面。装板前检查背焊点与过孔。')
    frame.drill(BOARD,tap=3,start=4.5,depth=4.5,through=True)
    frame.drill(POST,tap=2.5,start=15,depth=8,note='有效牙深至少 6.5')
    return frame
def handle():
    # Same crown section as P02. Open the pockets to the underside.
    a=plate(13.4,26,12.4,1.5)
    q=rect(-8,8,-4,7.4,1.5,4.3,8)
    a=cut(a,move(q,XP),move(q,rz(180)@XP))
    from .relief import finish
    a=finish(a,7.4)
    h=Part('PB3','低脚提手',a,'7075-T6',GOLD,'CNC','两侧指槽向下贯出。面至台肩 7.4。有效牙 7.5。双肩外缘按 R1 图局部 0.45×45°。')
    h.drill([(0,-7),(0,7)],tap=3,face='-Z',depth=9)
    return h
def crosspiece():
    p=Part('PB2','提手横梁',plate(111.,26.,4.6,2.),'7075-T6',GOLD,'CNC','沉孔向电路板，螺钉头不得露出。')
    p.drill(POST,2.9)
    p.drill([(0,-7),(0,7)],3.4,face='-Z',cb=6.2,cd=3.2)
    return p
def tray():
    t=cut(plate(117.6,116.,16.,6),plate(114,111,4,3,z=13),
        plate(17.,17.,1.,2,z=12.75))
    p=Part('WB1','宽口 T1 定位座',t,'POM-C',GRAPHITE,'CNC','置换 W11。入料与出料各一件，槽底 13，标签座面 12.75。')
    p.drill(SADDLE,4.5,start=13,depth=13,through=True,cb=8.4,cd=4.5)
    return p
def fixture(A,kind):
    assert kind in ID
    A.stage='B99'
    t=tray()
    for j,data in enumerate((s.PICK,s.DROP)):
        x,y,_=data['T1'];key=f'Nest-T1-{j+1}'
        a=A.put(t,'0',offset(x,y),key)
        A.bolts(a,range(4),4,22,'W01',limit=16,note='沿用原 W11 螺钉')
        ink=A.items.pop('Mark'+str(31-j*10))
        A.put(ink.part,'0',ink.T,'Mark'+str(33-j*10))
    return insert(A,kind)
def carrier(kind):return insert(Assembly(),kind)
def insert(A,kind):
    # Origin = underside of the two shoulders, identical to loadT1.
    A.stage='B99';g='loadT1'
    def put(p,z,x=0,y=0,name=''):
        return A.put(p,g,offset(x,y,z-40.),name)
    # Keep the instance keys used by sweep.CONTACT for the two permitted
    # interfaces only. Shop numbers and printed labels are PB1 and PB3.
    put(frame(),13,name='P01')
    put(handle(),32.6,name='P02')
    a=put(crosspiece(),28)
    A.bolts(a,range(4),2.5,10,'P01',limit=6.5)
    A.bolts(a,[4,5],3,8,'P02',limit=7.5)
    disk=Part('PN3','ISO 7092 PA66 3.2×6×0.5',cyl(3.,0,.5),'PA66','EDE7D0','采购','Ettinger 003.10.030。上下各一片，测厚后配组')
    disk.drill((0,0),3.2)
    for i,(x,y)in enumerate(BOARD,1):
        for k,z in [('A',17.5),('B',19.6)]:put(disk,z,x,y,f'PN3-{i}{k}')
    M=offset(z=18-40)@rz(90 if kind=='S2'else 0)@offset(-49.5,-49.5)
    A.put(board(kind),g,M,'Test-PCB')
    # Head bears on the top washer. The lower washer and PCB account for a further 2.1.
    for i in range(1,5):
        w=A.items[f'PN3-{i}B']
        A.bolts(w,0,3,6,'P01',grip=2.6,limit=4.5,note='核实实际板厚，螺钉端部不得低于框底')
    tag=Part('PB4','哑光识别贴片',plate(16,16,.2,1.8),'PETG',PEARL,'切割','含胶 0.20。黑框 12。左 13，右按配置 14 或 15。')
    for x,c in zip(TAG_X,(13,ID[kind])):put(tag,32.6,x,0,f'ID{c}')
    for k,raw,co in bodies(kind):
        A.put(Part('Test-'+k,k+' 元件估算包络',raw,'包络',co,'随板','单独称重，包络不折算质量',0.),g,M,'Test-'+k)
    return A
def change(A,kind):
    B=Assembly()
    keep=lambda i:i.group!='loadT1'and not i.name.startswith('Nest-T1-')
    B.items={k:v for k,v in A.items.items()if keep(v)}
    B.screws=[d for d in A.screws if d['id']in B.items]
    B.parts={p.part.code:p.part for p in B.items.values()}
    return fixture(B,kind)
def check():
    for kind in ID:
        A=carrier(kind);F={'loadT1':offset(z=40)}
        print(kind,len(A.items),len(A.screws))
        print('mass',sum(x.part.data[3]for x in A.items.values()if not x.name.startswith('Test-'))*1000)
        print('bad holes',internal(A))
        print('bolts',len(bolt_check(A,F)))
        print('static',overlap(A,F,min_volume=.00001)[:10])
if __name__=='__main__':check()
