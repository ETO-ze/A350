"""Q26. Cold fit variant of the *customer* side, same TCP, rack and arm.
Nominal study only. The outer land of a QC-11 is NOT a specified datum.
An OEM drawing and acceptance of the alternate register are mandatory.
No pressure components are defined or manufactured by this module.

At the centre of the slide joint X=u, Y=v, Z=75.30-Y_RFQ. The ISO
tool mounting plane is Z=14.80. The removable cartridge spans -8..0.
"""
from .geometry import *
from .tooling import QC_HOLES,T1_HOLES,T2_HOLES,cone,build_tools
from .station import docks
from .validation import bolt_check,state
from a350 import spec as s

DEST=s.ROOT/'mechanical'/'Interface'/'Q26'
BUILD=s.ROOT/'build'/'Q26'
GOLD='D19B46'
RED='9F1C32'
SHALE='303D50'
BLUEGRAY='54697B'
TI='B4C4CF'
PIVOT=75.3
PLANE=14.8
BORE=26.60
OD=50.10
LIP=1.50
LAND=11.6
SOCKET=3.4
LOW=[(-24.,-18.),(24.,-18.)]
TOP=[(-24.,18.),(24.,18.)]
DOT=[(-7.,0.),(7.,0.)]
STEP=DEST/'STEP'
REF=offset(y=PIVOT)@YP
KITS=('T1','T2')
SIDES={'T1':-1,'T2':1}
MOVING=('Q26A','Q26B','Q26C','Q26D','Q26E')
STAND=('Q26P','Q26S','Q26U')
WIRING=('Q26F','Q26G','Q26H','Q26K')
STOCK=MOVING+STAND+WIRING
STAGE_Y=375.
BASE_X=270.
SPREAD=pairs(50,35)
Z_SHELF=120.
START=121.7
RUN=320.
LIFT=117.
SEL=0.15
def ledge():
    # Two tangent R7/R3.4 arcs around each lower shoulder. Retain R3
    # for the upper re-entrant corners. Bottom face Z=-8 seated on D02.
    def arc(x,y,r,i,j):
        c,d=np.cos(np.radians([(i+j)*.5,j]))
        e,f=np.sin(np.radians([(i+j)*.5,j]))
        return (x+r*c,y+r*e,x+r*d,y+r*f)
    ang=math.degrees(math.atan2(4.,9.6))
    points=[(23.,-27.),arc(23.,-20.,7.,-90.,-ang),arc(32.6,-24.,3.4,180-ang,90.),
            (50.,-20.6),arc(50.,-15.6,5.,-90.,0.),(55.,-4.),arc(50.,-4.,5.,0.,90.),
            (33.,1.),arc(33.,4.,3.,-90.,-180.),(30.,20.),arc(23.,20.,7.,0.,90.)]
    side=[(-23.,27.)]
    for i in range(len(points)-1,0,-1):
        p=points[i]
        x,y=points[i-1][-2:]
        side.append((-p[0],p[1],-x,y)if len(p)==4 else(-x,y))
    web=path(points[0],points[1:]+side,-8.,5.5)
    web=cut(web,box(-32.,32.,-29.,29.,-9.,0.))
    return web

def bridge():
    lip=cut(tube(27.,OD/2,PLANE,PLANE+LIP),box(-31.,31.,-31.,-20.5,14.,17.))
    blank=join(ledge(),rect(-30.,30.,-27.,27.,7.,5.5,LAND),cyl(27.,LAND,PLANE),lip)
    # The counterbores are outside the service circle and accessible after
    # cartridge removal. Slot relief follows the rack datum spacing.
    blank=cut(blank,cyl(BORE/2,-1.,17.),rect(42.,50.,-12.7,-7.3,2.7,-9.,7.),
              move(cone(3.7,2.7,-8.,-7.),offset(-46,-10)),
              *[move(cone(3.7,2.7,-8.,-7.),offset(x,-10)) for x in (44.7,47.3)],
              move(path((-13.7,-8.),[(-6.3,-8.),(-7.3,-7.),(-12.7,-7.)],44.7,47.3),XP))
    for sign in (-1.,1.):
        blank=cut(blank,plate(9.8,19.0,10.,3.,21.95*sign,0.,-1.),
                  plate(5.4,14.,11.,2.7,37.*sign,-10.,-4.))
    blank=cut(blank,plate(14.6,7.6,10.,3.,0.,20.2,-1.))
    p=Part('Q26A','外缘定心停靠桥',blank,'7075-T6',GOLD,'CNC',
         '试配图。外缘止口需原厂认可。D02 两座面配磨等高。无 M03，勿车内孔凸台。')
    p.drill(QC_HOLES,5.5,face='-Z',start=0.,depth=PLANE,cb=9.6,cd=6.55,through=True,
           note='M5×16。按每颗实长配沉孔，须核对四孔有效啮合与不触底。')
    p.drill((0.,-20.),3.,start=PLANE,depth=5.5,note='QDP 固定端 H7，根部留底，实际突出 3.00。')
    p.drill(LOW,tap=3,face='-Z',start=0.,depth=LAND,through=True,note='下排 M3×14，攻穿。')
    p.drill(TOP,6.,face='-Z',start=0.,depth=SOCKET,note='Q26D 导向孔，平底。')
    p.drill(TOP,tap=3,face='-Z',start=SOCKET,depth=LAND-SOCKET,through=True,note='接导向孔，M3×18，攻穿。')
    p.drill((-46.,-10.),5.4,face='-Z',start=-8.,depth=13.5,through=True,note='导入口另有 1×45°，右槽同倒角。')
    return p

def tab():
    p=Part('Q26E','双螺钉检测靶',plate(20.4,12.,1.,2.),'钢',TI,'切割',
           '成品低碳钢 1.00，平整去毛刺并防锈。禁用铝或非磁性钢替代。')
    p.drill(DOT,2.4,face='-Z')
    return p

def sleeve():
    p=Part('Q26D','可抽法兰定位衬套',join(cyl(4.25,-1.5,0),cyl(2.995,0.,11.)),
           'SUS304',TI,'车铣','精磨外圆，端面不得夹毛刺。内螺纹只供抽取自由滑套。')
    p.drill((0.,0.),tap=4,face='-Z',note='M4×0.7 通牙。实测全长最小通径，供 M3 光杆通过。')
    return p

def paddle(k):
    # Asymmetric tongue carries the sensing flag with the removed tool.
    # All inside planar radii at least 3. The flag pocket is milled with D4.
    X=SIDES[k]
    edges=[(24.,-23.5),(27.8890873,-21.8890873,29.5,-18.),(29.5,1.0),
           (30.37867966,3.12132034,32.5,4.),(54.,4.),
           (56.82842712,5.17157288,58.,8.),(58.,18.5),
           (56.53553391,22.03553391,53.,23.5),(-24.,23.5),
           (-27.8890873,21.8890873,-29.5,18.),(-29.5,-18.),
           (-27.8890873,-21.8890873,-24.,-23.5)]
    shape=path((-24.*X,-23.5),[tuple(a if i%2 else X*a for i,a in enumerate(line)) for line in edges],-8.,0.)
    shape=cut(shape,plate(20.8,12.4,1.6,2.,46.*X,14.,-9.),
              rect(20.6,27.4,15.,21.,3.,-9.,1.))
    for sign in (-1.,1.):
        shape=cut(shape,plate(9.2,23.,10.,3.2,21.75*sign,0.,-9.))
        if k=='T2'or sign>0:shape=cut(shape,plate(18.,5.6,10.,2.8,0.,17.6*sign,-9.))
    if k=='T1':
        # The closed switch can overhang MHZ2-16 by 2 mm at the mounting face.
        # Additional 2.5 mm behind it, with an open run-out for the radial lead.
        shape=cut(shape,rect(-9.1,-2.5,-29.,-6.4,2.,-9.,-3.5))
    t=k=='T1'
    p=Part('Q26B' if t else'Q26C',('左靶夹爪'if t else'右靶真空')+'滑板',shape,'7075-T6',
              RED if t else SHALE,'CNC','左圆右槽，上排装两只 Q26D。靶沉位深 0.60。侧抽方向为 +v。')
    p.drill(LOW,3.4,face='-Z')
    p.drill(TOP[0],6.,face='-Z',note='圆定位。另一处沿 u 的 6.8×6 短槽在轮廓内。')
    p.drill([(46*X+x,14.)for x,_ in DOT],tap=2,face='-Z',start=-7.4,depth=6.2,note='有效牙 ≥5，靶片固定。')
    if t:
        p.drill(T1_HOLES,4.5,cb=8.2,cd=4.4)
        from .q26_tail import ANCHOR
        p.drill(ANCHOR,tap=3,face='-Y',start=-23.5,depth=9.,note='Q26F 从负 v 侧安装，有效牙 ≥7。')
    else:p.drill(T2_HOLES,3.4,cb=6.2,cd=3.4)
    return p

def bay():
    """Portable single-tool stand on existing W01 expansion holes."""
    blank=plate(126.,90.,10.,6.)
    p=Part('Q26P','检修托架底板',blank,'6061-T6',SHALE,'CNC',
           '一套换边使用。四脚先从背面固定，再从正面锁 W01。')
    p.drill(SPREAD,6.6,cb=11.6,cd=6.4,note='W01 扩展孔 M6。')
    p.drill(LOW+TOP,4.5,face='-Z',cb=8.2,cd=4.4,note='支脚由板背面锁入。')
    return p

def pedestal(upper):
    body=join(cyl(6.,0.,60.),cone(6.,3.6,60.,62.4),cyl(3.6,62.4,110.))
    if upper:body=join(body,cyl(2.925,110.,113.5),cone(2.925,2.425,113.5,114.))
    p=Part('Q26U'if upper else 'Q26S',('带销'if upper else'带牙')+'托柱',
           body,'SUS304',TI,'车铣','配组磨齐。端部、螺纹去毛刺，支承面不涂漆。')
    p.drill((0.,0.),tap=4,face='-Z',depth=12.,note='底部有效牙 ≥10。')
    if not upper:p.drill((0.,0.),tap=3,depth=9.,note='暂存从滑板拆下的两枚 M3×14。有效牙 ≥7。')
    return p

def fixture():
    m=Assembly()
    a=m.put(bay())
    for j,(x,y) in enumerate(LOW+TOP):
        n='rest-'+str(j+1)
        m.put(pedestal(j>1),'0',offset(x,y,10.),n)
        m.bolts(a,4+j,4,14,n,limit=10.)
    m.bolts(a,range(4),6,16,'W01',limit=16.,note='左右二选一，停机后方可安装。')
    return m

def complete():
    """Construct both seated tools. Only models belonging to us are changed."""
    A=Assembly()
    build_tools(A)
    docks(A)
    from .reactions import fit
    fit(A,.35)
    for n in ('T13-L','T13-R'):A.items[n].stage='08'
    for b in A.screws:
        if b['base'].startswith('hook-'):
            b.update(grip=6.35,engagement=3.65,note='双侧各垫 T13 0.35 名义例，按 R1 修配。')
    history=[]
    for k in KITS:
        def log(a,sign):
            history.append((k,sign,a.name,a.part.code,a.part.data[3]*1000))
        replace=['T1-M8-tail','T1-C','T1-O']if k=='T1'else []
        for label in [*replace,k+'-S',k+'-pilot',k+'1',k+'-flag',*[k+'1.0'+str(i)for i in range(1,5)]]:
            a=A.items.pop(label)
            log(a,-1)
            A.screws=[h for h in A.screws if h['id']!=label]
        A.stage='08' if k=='T1' else '09'
        old=set(A.items)
        # Reuse the four M5 fasteners, dowel and all gripper / vacuum features.
        a=A.put(bridge(),k,offset(y=s.CARRIER)@YP,k+'-S')
        F=offset(y=s.CARRIER)@YP
        b=A.put(paddle(k),k,F,k+'1')
        A.bolts(b,[0,1],3,14,k+'-S',limit=7.)
        for j,(u,v) in enumerate(TOP):
            c=A.put(sleeve(),k,F@offset(u,v,-8.),k+'-bush'+str(j+1))
            # M3 clears the tapped extraction bore. Derive the entry datum
            # from the flange and check independently against the bridge.
            g=8.+1.5+SOCKET
            n=k+'-clamp'+str(j+1)
            A.put(socket(3,18),k,c.T@offset(z=-1.5)@rx(180),n)
            A.screws.append(dict(id=n,base=c.name,hole=1,target=a.name,part='SH3-18',
                m=3,length=18,grip=g,engagement=round(18-g,4),max_depth=6.,
                note='M3 穿过 M4 取套牙，锁至桥。衬套端名义余 0.40。'))
        f=A.put(tab(),k,F@offset(46.*SIDES[k],14.,-8.4),k+'-flag')
        A.bolts(f,[0,1],2,6,b.name,limit=5.1)
        if k=='T1':
            from . import q26_tail as tail
            tail.purchased(A)
            tail.add_mounts(A)
            tail.add_jst(A)
            tail.add_wires(A)
            tail.add_former(A)
        for n in sorted(set(A.items)-old):log(A.items[n],1)
    for key in ('M02','M03','T11','T21','D05','AS'):del A.parts[key]
    A.screws=[r for r in A.screws if r['target'] in A.items and A.items[r['id']].group in ('T1','T2','R','L','0')]
    return A,history

def bank(A,k,arm=False):
    from a350.kinematics import vertical
    gg={k,'L','R'}if k=='T1'else{k}
    if arm:gg.add('6')
    return {key:(i,offset(y=-s.HUB)@
                   (I if i.group!='0' else np.linalg.inv(vertical(s.DOCKS[k])))@i.T)
            for key,i in A.items.items() if i.group in gg or(i.group=='0' and key.startswith(k+'-'))}

def mounted(a,b):
    """Replace only T1/T2 in a fitted parent. Do not add the portable rest."""
    live={n for n,i in a.items.items()if i.group in KITS}
    new={n for n,i in b.items.items()if i.group in KITS}
    assert live-new=={'T1-pilot','T2-pilot','T11.03','T11.04','T21.03','T21.04'}
    assert not ((set(a.items)-live)&new)
    assert len(new-live)==61
    for n in ('T13-L','T13-R','slide-L','slide-R'):
        assert np.max(abs(a.items[n].T-b.items[n].T))<1.e-7
    for n in live:del a.items[n]
    a.items.update({n:i for n,i in b.items.items()if i.group in KITS})
    a.parts={i.part.code:i.part for i in a.items.values()}
    a.screws=[r for r in a.screws if r['id']not in live]+[r for r in b.screws if r['id']in new]
    a.allowed_exit={**getattr(a,'allowed_exit',{}),**b.allowed_exit}
    return a

if __name__=='__main__':
    from .validation import overlap
    A,h=complete()
    for key in MOVING:print(key,np.round(A.parts[key].data[3]*1000,4),A.parts[key].data[2],flush=True)
    for k in KITS:print(k,sum(r[1]*r[-1]for r in h if r[0]==k),'g',flush=True)
    F=state()
    print('axes',len(bolt_check(A,F)),flush=True)
    print(overlap(A,F,groups={'0','T1','T2','L','R'}))
