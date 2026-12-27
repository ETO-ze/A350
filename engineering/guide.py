"""Removable radiused carriers for the two rolling service loops."""
from .geometry import *
GOLD='d7ab5b';RED='aa091b'
BRIDGE=[(3.,5.),(16.5,5.)]
WRAP=[(-7.,-27.8),(7.,-27.8)]
SHOES=[(round(117.*math.sin(math.radians(a)),7),round(-117.*math.cos(math.radians(a)),7))
       for a in (14.,76.,104.,166.)]

def track(A,w):
    # A 0.7 mm split at each quarter ring. Held from the bottom of the deck.
    st=Part('W22','回转槽支柱',cyl(7.5,0,36.8),'6061-T6',ALU,'车铣','四件同高差不超过 0.05')
    for face in ('+Z','-Z'):st.drill((0,0),tap=4,depth=14.,face=face,note='有效牙 11')
    for i,(x,y)in enumerate(SHOES):
        key=f'W22-{i+1}'
        A.put(st,0,offset(x,y),key)
        A.bolts(w,len(w.part.holes)-4+i,4,20,key,limit=11.,note='W01 背面装入')
    path0=join(tube(137.,98.,0.,7.),tube(137.,134.,6.9,66.),tube(101.,98.,6.9,39.))
    raw=cut(path0,box(-150.,.35,-150.,150.,-1.,70.),box(-150.,150.,-.35,150.,-1.,70.))
    vent=move(rect(-2.4,2.4,-18.,18.,2.395,-1.,8.),offset(y=-132.,z=36.)@YP@rz(-21.))
    for a in (9,15,21,27,33,57,63,69,75,81):
        raw=cut(raw,move(vent,rz(float(a))))
    shelf=Part('K21','回转线束四分之一导槽',raw,'PA12',RED,'SLS',
       '两件绕 Z 相差 90°。管槽表面打磨圆顺，槽内贴 0.5 厚可换耐磨衬带，实测配高。')
    shelf.drill(SHOES[:2],4.6,cb=8.5,cd=4.55,start=7.,depth=7.,through=True)
    for i in range(2):
        a=A.put(shelf,0,offset(z=36.8)@rz(i*90.),f'K21-{i+1}')
        for j in range(2):
            A.bolts(a,j,4,12,f'W22-{2*i+j+1}',limit=11.,note='头部不得突出槽底')
def cap(A,frame,model,g,rec,depth=14.):
    body=cut(rect(-5.6,5.6,-16.9,16.9,2.6,0.,depth),
             move(cyl(9.9,-7.,7.),ry(90)))
    p=Part(model,'末端线束半夹盖',body,'PA12',RED,'SLS',
        '合孔 Ø19.8，留滚动弧线偏移。内侧消锐 R1，按实际管束选非压溃内衬。')
    p.drill([(0.,v)for v in (-13.45,13.45)],3.5)
    c=A.put(p,g,frame@rx(-90.))
    A.bolts(c,range(2),3,22,rec,limit=10.,note='夹紧后复查管腔，须能向两端退让')
def base_shape():
    return cut(box(-5.6,5.6,-14.,0.,-16.9,16.9),move(cyl(9.9,-7.,7.),ry(90)))
def tap(p,T):
    for v in (-13.45,13.45):
        pt=(T@np.array([0.,0.,v,1.]))[:3]
        p.holes.append(Hole(tuple(pt),(0.,1.,0.),2.5,11.,3,note="有效牙 9，配对半盖",through=False))
def wrist(A):
    A.stage='06'
    # G5, y=0 is at the centre of A53. Bracket extends outward on a 45-degree radial.
    T=ry(-45.)@offset(z=89.)
    raw=move(path((-30.5,-1.),[(-23.5,-1.),(-23.5,25.),(-43.,45.),
              (-50.,38.),(-30.5,21.)],0.,8.4),offset(y=4.2)@YP)
    boss=move(box(-5.6,5.6,-8.,0.,-32.,-16.),T)
    p=Part('A54','末轴定侧引线座',join(raw,boss,move(base_shape(),T)),'7075-T6',GRAPHITE,'CNC',
        '斜臂转 45°。合孔轴心 X=-62.9325，Y=0，Z=62.9325。外形内角许 R0.8，配 K24。')
    p.drill([(0.,z) for z,_ in BRIDGE],3.4,face='-X',start=-30.5,depth=7.,through=True)
    tap(p,T)
    c=A.put(p,5,offset(y=39.))
    A.bolts(c,[0,1],3,12,'A53',limit=6.5)
    cap(A,c.T@T,'K24',5,'A54')
    # G6, placed from the motor side before attaching the SIP and M8.
    T=offset(y=97.,z=-89.)
    raw=join(rect(-12.,12.,78.5,89.5,1.,-34.,-24.5),
             rect(-5.5,5.5,78.5,86.,1.2,-100.,-33.),move(base_shape(),T))
    p=Part('A62','末轴动侧引线座',raw,'7075-T6',GRAPHITE,'CNC',
        '合孔轴心 Y=97，Z=-89。先装半夹盖和线束，后装主盘。涂层避开定位面。')
    p.drill(WRAP,3.4,face='-Y',start=78.5,depth=11.,through=True)
    tap(p,T)
    c=A.put(p,6)
    A.bolts(c,[0,1],3,16,'A61',limit=6.)
    cap(A,T,'K26',6,'A62')
