"""Serviceable dual-board enclosure. All elevations in mm relative to bottom of E01.
Axes: front -Y, back +Y. Boards use SW datum (same as assembly/Placement.csv).
"""
from .geometry import *
from .export import export_step,export_stl,writecsv,stock,placed,silent
from .validation import internal,overlap,bolt_check
from a350.spec import ROOT
from pathlib import Path
import csv,sys,json
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.TopAbs import TopAbs_EDGE
DENSITY['黄铜']=8.50
RED='a90f26';GOLD='d8ae60';DARK='252c36';RIM='10141b';GLASS='95b9c4'
LOCATION={'S2':-64.,'FIO':64.}
ENCS={'S2':'E11','FIO':'E12'}
OUT=ROOT/'enclosure'
FIELD=[(-36,28,33),(0,28,33),(36,28,33)]
# (centre across opening, clear width, opening top at this Z)
PORTS={'S2':{'front':[(-37.575,14,26),(-17.24,14,26),(24,21,32)],
             'back':[(-37.,20,32),(-13.2,22.5,28),(25,22,32)]},
       'FIO':{'front':[(-29,33,34),(8,32,34),(36.5,15,27)],'back':FIELD}}
POSTS=[(x,y)for y in(-64.5,64.5)for x in (-54.,54.)]
BOARD=[(x,y)for y in (-45.9,45.9)for x in (-45.9,45.9)]
CLIPS=[(x,y) for x in (-43.,43.) for y in (-4.,28.)]
BASE_FEET=[(x,y)for x in (-118.,118.)for y in (-37.,37.)]
def board_transform(label):
    return offset(LOCATION[label],0,14)@rz(90 if label=='S2'else 0)@offset(-49.5,-49.5,0)
def readboard(label,file='Mechanical/Envelope.csv'):
    with (ROOT/'hardware'/label/file).open(encoding='utf-8-sig')as f: return list(csv.DictReader(f))
def bodies(label):
    for q in readboard(label):
        name=q['Reference']
        x,y,w,h,z0,z1=map(float,[q[k]for k in ['Body_center_X_mm','Body_center_Y_mm','Width_X_mm','Depth_Y_mm','Z_min_mm','Z_max_mm']])
        col=RIM if name[0] in 'RUDQ' else 'b98f64' if name[0]=='C' else WHITE if name.startswith('J')else STEEL
        if q['Geometry']=='cylinder':
            s=cyl(max(w,h)/2,z0,z1,x,y)
        else:s=box(x-w/2,x+w/2,y-h/2,y+h/2,z0,z1)
        yield name,s,col
def board(label):
    p=Part(label+'-PCB',label+' 板框，元件按包络单列',box(0,99,0,99,0,1.6),'FR4','0e503b'if label=='S2'else'891728','电路板',
        '取自 hardware。只在机械光板上开四个固定孔。')
    return p.drill([(49.5+x,49.5+y)for x,y in BOARD],3.2)
def slot(w,h,z0,z1,x=0.,y=0.,r=None):
    if r is None:r=min(w,h)/2-.002
    return rect(x-w/2,x+w/2,y-h/2,y+h/2,r,z0,z1)
def soften(s,z,r):
    f=BRepFilletAPI_MakeFillet(s)
    count=0
    for e in sub(s,TopAbs_EDGE):
        b=bbox(e)
        if np.all(np.abs(b[:,2]-z)<.0002):
            f.Add(r,TopoDS.Edge_s(e));count+=1;break
    if not count:raise ValueError('no top edge')
    f.Build()
    if not f.IsDone():raise ValueError(('fillet',z,r))
    return reduced(f.Shape())
def tie_slots():
    for label,x0 in LOCATION.items():
        for side,sign in [('front',-1),('back',1)]:
            for x,w,z in PORTS[label][side]:
                for j in (-1,1):
                    yield (x0+x+j*(4.7 if w<20 else 6.5),sign*60.25)
def floor():
    raw=plate(258,152,4,10.)
    for x,y in tie_slots():raw=cut(raw,slot(2.5,6.,-1,5,x,y,1.))
    p=Part('E01','双仓仪表底板',raw,'6061-T6',DARK,'CNC',
           '黑色阳极。24 个扎带孔口倒圆 R0.4，背面留给脚垫和螺钉。')
    for x0 in LOCATION.values():
        p.drill([(x0+x,y)for x,y in BOARD],3.5,face='-Z',note='10 mm 隔离柱')
        p.drill([(x0+x,y)for x,y in POSTS],3.5,face='-Z',note='45 mm 隔离柱')
    return p
def canopy(label):
    # Crown. PETG/PA12, printed with the broad flat face down. 3.2 wall, 3.5 roof.
    a=soften(plate(126.4,148.,48.05,9.4,z=4.45),52.50,5.)
    b=soften(plate(120.,141.60,48.,6.2,z=1.),49.,1.8)
    s=cut(a,b)
    for side,sg in [('front',-1),('back',1)]:
        for x,w,z in PORTS[label][side]:
            s=cut(s,move(rect(x-w/2,x+w/2,-4,z,3.,-5,5),offset(y=72*sg)@YP))
    sg=1 if label=='S2'else -1
    s=cut(s,move(rect(-32.,34.,-5,43.5,4.,-5,5),offset(x=61.5*sg)@XP))
    if label=='S2':
        # A recessed pass-through for a removable USB-C plug.
        s=cut(s,move(rect(8.50,30.50,10.50,24.50,3.,-5,5),offset(x=-61.5)@XP))
    # Dark visor over the service indicators. Clear lens mounted from the exterior.
    s=cut(s,slot(90.,19.,48.,55.,0.,12.,5.6))
    for x,y,angle,l in vents():
        s=cut(s,move(slot(l,3.2,48.,55.,r=1.55),offset(x,y,0)@rz(angle)))
    p=Part(ENCS[label],label+' 侧可拆上罩',s,'PA12',RED,'SLS',
        '喷金属深红和透明面漆。与 E01 边缘留 0.45 mm。外部端口开槽均向下脱出。')
    p.drill(POSTS,3.7,start=52.5,depth=3.5,through=True,note='落在长柱上，M3×8')
    p.drill(CLIPS,3.6,start=52.5,depth=3.5,through=True,note='窗口夹层，M3×10')
    return p
def vents():
    for i in range(5):
        # Swept twin intakes, chamfered outer tips and a solid centre web.
        length=27.5+2.6*i
        for side in (-1,1):
            yield side*(29.6-.55*i),-53.+6.8*i,side*16.,length
    for i in range(3):
        for side in (-1,1):yield side*29.5,43.+6.35*i,0.,34.-i*3.8
def bezel_vertices(delta=0.):
    # A stepped profile can be cut on a flat sheet without bending.
    return [(-51.+delta,0.),(-42.+delta,-11.+delta),(-21.,-11.+delta),(-15.,-15.+delta),
            (15.,-15.+delta),(21.,-11.+delta),(42.-delta,-11.+delta),(51.-delta,0.),
            (51.-delta,26.),(43.-delta,35.-delta),(24.,35.-delta),(19.,32.-delta),
            (-19.,32.-delta),(-24.,35.-delta),(-43.+delta,35.-delta),(-51.+delta,26.)]
def trim(lens=False):
    z=52.5 if lens else 54.
    pts=bezel_vertices(.5 if lens else 0.)
    s=path(pts[0],pts[1:],z,z+1.5)
    if not lens:
        s=cut(s,slot(87.,16.5,z-1,z+3,0.,12.,5.))
    p=Part('E21'if lens else'E22','透明观察片'if lens else '香槟金观察窗框',s,
      'PC' if lens else'6061-T6',GLASS if lens else GOLD,'切割',
      '透明 PC 1.5 mm，机械铣切。保护膜在终装前移除。'if lens else '铣削或水切割后去毛刺，边缘圆钝，拉丝香槟金阳极。')
    return p.drill(CLIPS,3.55,note='M3 穿透，间隙配合')
def standoff(h):
    pts=circle(5.5/math.sqrt(3),6,30)
    p=Part('HS'+str(h),f'M3 内内六角隔离柱 L{h} 对边 5.5',path(pts[0],pts[1:],0,h),'黄铜',BRASS,'外购',
           '两端 M3 有效螺纹各 ≥4.8 mm，机械包络用黄铜镀镍柱。')
    p.drill((0,0),tap=3,face='-Z',depth=4.8)
    p.drill((0,0),tap=3,depth=4.8)
    return p
def nut():
    pts=circle(5.5/math.sqrt(3),6,30)
    return Part('N03','M3 六角螺母',path(pts[0],pts[1:],-2.4,0),'钢',STEEL,'紧固件').drill((0,0),tap=3)
def mount_screw(A,a,k,length,target,grip,limit,remark):
    A.bolts(a,[k],3,length,target,grip=grip,limit=limit,note=remark)
def setup():
    A=Assembly()
    A.stage='01 | 底板与软脚'
    base=A.put(floor())
    rub=Part('E-FOOT','自粘防滑垫 Φ14 × 7',cyl(7,-7,0),'硅胶',RIM,'外购')
    for j,(x,y) in enumerate(BASE_FEET):A.put(rub,T=offset(x,y),name='Foot-'+str(j+1))
    for i,(label,x0)in enumerate(LOCATION.items()):
        A.stage='02 | 支柱'
        for h,pts in [(10,BOARD),(45,POSTS)]:
            for j,(x,y) in enumerate(pts):
                b=A.put(standoff(h),T=offset(x0+x,y,4),name=f'Stand-{label}-{h}-{j}')
                which=i*8+(0 if h==10 else 4)+j
                mount_screw(A,base,which,8,b.name,4,4.8,'从底板背面穿入，反扳手固定六角柱')
        A.stage='03 | '+label+' 电路板'
        p=A.put(board(label),T=board_transform(label),name=label)
        for j,(x,y)in enumerate(BOARD):
            world=(board_transform(label)@np.array([49.5+x,49.5+y,0,1]))[:2]
            k=next(k for k,(u,v)in enumerate(BOARD)if np.allclose(world,[x0+u,v]))
            mount_screw(A,p,j,5,f'Stand-{label}-10-{k}',1.6,4.8,'不压元件，仅锁板孔')
        A.stage='04 | '+label+' 窗口'
        c=A.put(canopy(label),T=offset(x0,0,0))
        A.put(trim(True),T=offset(x0,0,0),name='Lens-'+label)
        face=A.put(trim(),T=offset(x0,0,0),name='Trim-'+label)
        for j,(x,y)in enumerate(CLIPS):
            a=A.put(nut(),T=offset(x0+x,y,48.5),name=f'Nut-{label}-{j}')
            A.put(Part('W03','M3 平垫 Φ7 厚 0.5',tube(3.5,1.6,0,.5),'钢',STEEL,'紧固件'),
               T=offset(x0+x,y,48.5),name=f'M3washer-{label}-{j}')
            # 10 - 7 = 3 through the nut, 0.6 projects below it.
            mount_screw(A,face,j,10,a.name,7,3.0,'旋入 2.4，穿出 0.6；装罩前先锁窗口')
        A.stage='05 | '+label+' 落盖'
        for j in range(4):mount_screw(A,c,j,8,f'Stand-{label}-45-{j}',3.5,4.8,'上盖对角紧固到支柱')
    from .grommet import fit
    fit(A)
    A.allowed_exit={n:.6 for n in A.items if n.startswith('Nut-')}
    return A
