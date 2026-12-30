"""YT1 support, keyed breakouts, curvatures and removable ET lead.
RFQ coordinates throughout except for the manufactured bracket, cap, board
and nut. Those use the Q26A frame (u,v,75.30-Y) in millimetres.
"""
from .geometry import *
from .loom_cad import bend_solid
from .qc_request import read
from a350 import spec as s

ROOT=s.ROOT/'hardware'/'YT1'
T=offset(y=s.HUB)
PIVOT=75.30
MAT=offset(y=PIVOT)@YP
AM=T@MAT
GOLD='D19B46'
STEEL2='C8CFD7'
RED='A41628'
SHELL='3C4655'
MID=-64.5
PCB=155.25
HUB=158.50
RUN=28.
ET_FIRST=-114.
ET_LAST=-108.
ET0=-108.9
ET1=-96.5
ENTRY=MID-17.1
TAIL=MID+17.1
CLAMP=-102.
ANCHOR=[(-13.5,-4.),(13.5,-4.)]
FIX=pairs(14.,11.,0.,MID)
BOSS=[(u-17.,v+MID-15.)for u,v in [(8.5,6.1),(25.5,6.1),(7.7,23.9),(14.7,23.9),(18.3,23.9),(27.3,23.9)]]
BRACE=[(-6.5,CLAMP),(6.5,CLAMP)]
LEADS=('T1-M8-tail','ET','ET-L','YP1',*[f'ET-{i}' for i in range(1,9)])
CAP=('Q26G','Q26G.01','Q26G.02')
# Tip, centre and back of each cable-side housing. Both PA switches face +v.
PA={1:(0.,MID-6.8,8,-1),2:(-5.8,MID+6.8,3,1),3:(5.8,MID+6.8,4,1)}
INKS=('EEECE5','714327','12795C','E5C141','7C838E','C76086','1D6197','B41D30')

def prism_af(x,y,z,d,width):
    p=circle(width/math.sqrt(3.),6,30.,x,y)
    return path(p[0],p[1:],z,z+d)

def bracket():
    # 2 continuous triangular ribs. A separate tongue carries the end of the
    # sheath so neither the cable flex nor the service stroke loads its cores.
    lip=rect(-17.2,17.2,-28.5,-23.5,1.,-8.7,-.6)
    # Make the entire lower bearing face flat at v=-23.5 across both mounting holes.
    raw=cut(lip,rect(-9.3,9.3,-31.,-21.,1.4,-10.,-5.2))
    for x in (-14.,14.):
        outline=path((-23.5,-8.1),[(-23.5,-16.),(-57.,-60.5),(-62.,-67.2),
                  (-62.,-71.),(-70.,-71.),(-70.,-66.),(-38.,-15.),(-28.,-8.1)],x-1.95,x+1.95)
        window=path((-33.,-16.),[(-31.,-18.),(-58.,-54.),(-61.,-57.),(-59.,-51.),(-37.,-17.)],
                    x-3.,x+3.)
        rib=move(cut(outline,window),XP)
        rail=rect(x-3.2,x+3.2,-83.,-50.,2.0,-78.35,-70.35)
        tail=path((-76.,-70.85),[(-81.,-70.85),(CLAMP,-75.),(CLAMP,-79.),
                                   (-80.,-75.7),(-76.,-75.7)],x-1.6,x+1.6)
        raw=join(raw,rib,rail,move(tail,XP))
    raw=join(raw,rect(-14.1,14.1,-69.,-63.,2.,-75.,-70.35),
             rect(-15.6,15.6,CLAMP-5.,CLAMP+5.,2.,-80.2,-71.45))
    for x,v in FIX+BRACE:
        # AF4 captive nut. Open rear pockets, nut is not a thread insert.
        floor=-72.35 if (x,v) in FIX else -73.45
        raw=cut(raw,prism_af(x,v,floor,13.,4.22))
    p=Part('Q26F','YT1 传感器线座',raw,'PA12',SHELL,'SLS',
         '清粉，四脚齐平。六处对边 4.22 六角口，装对边 4 的 M2 螺母。两根后梁留开口。')
    p.drill(ANCHOR,3.4,face='-Y',start=-28.5,depth=5.,through=True,note='装到 Q26B 负 v 窄边。')
    p.drill(FIX,2.3,face='-Z',start=-78.35,depth=6.,through=True,note='PCB 座面到六角底。')
    p.drill(BRACE,2.3,face='-Z',start=-80.2,depth=6.75,through=True,note='ET 托面到六角底。')
    return p

def cap():
    b=rect(-10.2,10.2,CLAMP-5.,CLAMP+5.,2.,-89.2,-80.2)
    b=cut(b,box(-3.,3.,CLAMP-6.,CLAMP+6.,-83.2,-79.),
          move(cyl(3.,-CLAMP-6.,-CLAMP+6.,0.,-83.2),YP))
    p=Part('Q26G','ET 护套压盖',b,'PA12',GOLD,'SLS',
        '与 Q26F 合拢后名义槽高 6。按实测护套选软衬，核对夹持与应变。')
    p.drill(BRACE,2.3,face='-Z',start=-89.2,depth=9.,through=True,cb=4.6,cd=2.5)
    return p

def board():
    p=Part('YT1','A350 YT1 夹爪分线板',plate(34.,30.,1.6,0.,0.,MID,-79.95),
           'FR4','881126','PCB','尺寸含铜。核对双面 Gerber 和 15 个电气孔的出孔位置。')
    p.drill(FIX,2.30,face='-Z')
    p.drill(BOSS,1.15,face='-Z')
    raw=read(ROOT/'Documents'/'Pads.csv')[1:]
    assert len(raw)==15
    for key,n,x,y,dx,dy,d in raw:
        p.drill((round(float(x)-17.,4),round(float(y)+MID-15.,4)),float(d),face='-Z',note=key+' '+n)
    return p

def add_mounts(A):
    a=A.put(bracket(),'T1',AM)
    A.bolts(a,[0,1],3,12,'T11',limit=7.,note='侧装。先合线座再装板。')
    q=A.put(board(),'T1',AM)
    c=A.put(cap(),'T1',AM)
    nut=Part('Q26N','M2 螺母 AF4 × 1.6',prism_af(0.,0.,0.,1.6,4.),'钢',STEEL,'紧固件',
             '核实 AF 与厚度。试装防转和锁固工艺。')
    nut.drill((0.,0.),tap=2,face='-Z')
    A.allowed_exit=getattr(A,'allowed_exit',{})
    for j,(x,v)in enumerate(FIX+BRACE):
        pcb=j<4
        tag='YT-N'+str(j+1)
        A.put(nut,'T1',AM@offset(x,v,-72.35 if pcb else -73.45),tag)
        A.allowed_exit[tag]=1.3
        A.bolts(q if pcb else c,j if pcb else j-4,2,10 if pcb else 16,tag,
                grip=7.6 if pcb else 13.25,limit=2.9,note='螺母开口端确认露牙。')
    sleeve=Part('ET-L','ET 开缝弹性管衬',cut(tube(3.,2.55,CLAMP-4.5,CLAMP+4.5),box(-.15,.15,-3.1,-2.4,CLAMP-6.,CLAMP+6.)),
                '硅胶',BLACK,'配作','长 9，参考内径 5.10 外径 6.00。弹性压缩量按实物重选。')
    A.put(sleeve,'T1',T@offset(y=HUB))

def add_jst(A):
    # Conservative occupied volume. No claim to the locking travel or pin spring
    # geometry. Split at the outside edge, no overlapping contact volumes.
    for j,(u,v,n,d) in PA.items():
        x=n+1.
        y0,y1=sorted((v-3.5*d,v+8.2*d))
        base=box(u-x,u+x,PCB,PCB+7.7,y0,y1)
        for sx in (-1.,1.):
            base=join(base,move(cyl(.515,PCB-1.6,PCB+.05,u+sx*(n+.5),-v-2.1*d),rx(-90.)))
        # Direction +Y; centre of the pin at station (u,+v).
        for index in range(n):
            px=u+d*(2*index-(n-1))
            base=join(base,move(cyl(.31,PCB-3.4,PCB+.05,px,-v),rx(-90.)))
        p=Part('S0'+str(n)+'B','JST PA '+str(n)+'P 插座',base,'成品','E5DDC9','外购',
               '插合体只保留外部空间。真实定位柱、焊脚和锁舌以原厂图与试装核对。',.0009+.00011*n)
        A.put(p,'T1',T,'YJ'+str(j))
        v0,v1=sorted((v+8.2*d,v+10.3*d))
        a=Part('PAP-0'+str(n),'JST PA '+str(n)+'P 线壳尾部',
               box(u-x,u+x,PCB+.25,PCB+7.,v0,v1),'成品','CCC2A6','外购',
               '主壳内咬合长度未画。实体仅表示露在插座外端的部分。',.00045+.00009*n)
        A.put(a,'T1',T,'YP'+str(j))


def centre_cores(prefix):
    if prefix=='ET':
        for j in range(8):
            yield (np.array([1.59-(j//2)*1.06,HUB+(-1)**j*.7,ET1]),
                   np.array([7.-2.*j,HUB,ENTRY]),INKS[j])
    elif prefix in ('DSC','DSO'):
        u=PA[2 if prefix=='DSC'else 3][0]
        for j in range(3):
            yield (np.array([u+.49*(j-1),HUB+(.30 if j!=1 else -.49),-36.]),
                   np.array([u+2.*(j-1)-(1 if u>0 else 0),HUB,TAIL]),
                   (INKS[6],'212638',INKS[1])[j])
    else:raise KeyError(prefix)

def fan(a,b,stem=.8):
    """Two tangent arcs, with short straight lead-ins at both ends."""
    t=np.array([0.,0.,float(np.sign(b[2]-a[2]))])
    p=a+t*stem
    q=b-t*stem
    l=(q-p)@t
    n=q-p-t*l
    h=np.linalg.norm(n)
    assert h>0 and h<l
    n/=h
    r=(l*l+h*h)/(4*h)
    theta=2*math.atan2(h,l)
    def shape(x,u,v):
        return x+r*(np.sin(v)*t*u+(1.-np.cos(v))*n*u)
    first=shape(p,1.,theta*.5)
    second=shape(q,-1.,theta*.5)
    mid=shape(p,1.,theta)
    assert np.linalg.norm(mid-shape(q,-1.,theta))<1.e-6
    return [(a,p),(p,first,mid),(mid,second,q),(q,b)],r,2*r*theta+2*stem

def et_curves():
    """Fixed on the gripper. Both radii are captive. No flex application."""
    tx=48.5
    r=RUN
    a,b=tx+r,HUB-r
    z0,z1=ET_FIRST,ET_LAST
    ang=math.pi/2+math.atan2(z1-z0,b-a)
    def point(x,z,t):
        return np.array((0.,x-r*math.cos(t),z-r*math.sin(t)))
    A,B,C,D,E,F,L,H=[np.array((0.,tx,ET0)),point(a,z0,0.),point(a,z0,ang/2),
             point(a,z0,ang),point(b,z1,ang),point(b,z1,(ang+math.pi)*.5),
             point(b,z1,math.pi),np.array((0.,HUB,ET1))]
    return [(A,B),(B,C,D),(D,E),(E,F,L),(L,H)],r,ET0+ET1-z0-z1+np.linalg.norm(D-E)+math.pi*r

def outlet(x):
    # Inline switches project by 4 and 1 mm. The V version projects 2
    # closed. Open is modelled 1 mm inboard and must be set on a sample.
    return 83.30+(-2.0 if x<0 else 1.0)+3.6

def sensor_curves(x,shift=0.,r=18.):
    """Parallel entry and exit. Compound reverse bends with a common tangent."""
    y0=outlet(x)+shift
    d=HUB-y0
    v0=-21.5
    v1=-35.
    h=v0-v1
    a=2*math.atan(d/(h+math.sqrt(h*h-d*(4*r-d))))
    def p(t,z=1.):
        return np.array([x,(y0 if z>0 else HUB)+z*r*(1.-math.cos(t)),
                         (v0 if z>0 else v1)-z*r*math.sin(t)])
    start=p(0.)
    end=p(0.,-1.)
    A=p(a)
    B=p(a,-1.)
    u=B-A
    assert np.linalg.norm(u)>2. and abs(u[1]*math.cos(a)+u[2]*math.sin(a))<.00001
    cs=[(np.array((x,y0,-19.2)),start),(start,p(a/2),A),(A,B),
        (B,p(a/2,-1.),end),(end,np.array((x,HUB,-36.)))]
    return cs,r,3.3+2.*r*a+np.linalg.norm(u)

def purchased(A):
    """Show the two *existing* Ø4 round switch grooves in the OEM envelope."""
    i=A.items['MH16']
    p=i.part
    b=p.raw
    for x in (-5.8,5.8):
        # MH local +Y points towards -v.
        b=cut(b,cyl(2.,-.2,42.5,x,9.7),box(x-1.5,x+1.5,9.65,12.,-.2,42.5))
    g=Part('MH16',p.desc,b,p.material,p.color,p.method,
        '原厂外形占位，标出靠近 YT1 的两条既有圆槽。禁改气爪。',p.weight,list(p.holes))
    A.parts[g.code]=i.part=g

def switch():
    # Ø4 cylindrical slot, reduced switch shank clearance for nominal mesh.
    b=move(cyl(1.97,0.,19.5),rx(-90.))
    b=join(b,rect(-1.32,1.32,.2,19.3,.5,-3.4,-.8),
             rect(-2.3,2.3,0.,7.5,1.,-9.5,-2.9),
             cyl(1.25,-4.0,-1.0,0.,17.5))
    return Part('M9PV','SMC D-M9PV 弯出线占位',b,'成品','656E7E','外购',
           '长 19.50。圆槽内示意。按实件调两工作点，单只预留 5 g 另计自带线。',.005)

def wire_specs():
    for k in ('ET','DSC','DSO'):
        main=k=='ET'
        if main:curves,r,l=et_curves()
        else:curves,r,l=sensor_curves(PA[2 if k=='DSC'else 3][0])
        yield k,curves,r,l,5.1 if main else 2.6,BLACK
        for i,(a,b,c) in enumerate(centre_cores(k),1):
            cs,rad,length=fan(a,b)
            yield f'{k}-{i}',cs,rad,length,1. if main else .88,c

def add_wires(A):
    # Retain the baseline's mass reserves for both switches and the cable
    # moulding. The power/signal conductors are accounted separately here.
    plug=Part('ET-P','1404178 插头占位',cyl(6.,ET0,-69.9,0.,48.50),
              '成品',SHELL,'外购','M8 公头，实测螺母、插入深度与出线点后调整。',.018)
    A.put(plug,'T1',T,'T1-M8-tail')
    p=switch()
    for k,j in [('T1-C',2),('T1-O',3)]:
        x=PA[j][0]
        A.put(p,'T1',T@offset(x,outlet(x)-3.6,-9.7),k)
    for k,cs,r,l,d,c in wire_specs():
        b=bend_solid(cs,d*.5)
        assert abs(props(b)[0]-l*math.pi*d*d/4.)<.001
        rate=(2.3 if '-'in k else 31.4 if k=='ET'else 13.0)
        part=Part(k,'护套 '+k if '-'not in k else '分芯 '+k,b,'线缆',c,'配作',
                  '几何净长。端子内长度、剥皮、压接与松弛量须首件配作。',rate*l/1.e6)
        A.put(part,'T1',T,k)


# A pair of rigid channel halves is installed on the bench and stays with
# the M8 lead throughout removal. The conductors never uncoil in operation.
KEEP=4.35
GUIDE=2.82
FLAT=3.65
WING=3.9
UJOINT=6.85
FORMER=('Q26H','Q26K',*[f'Q26H.0{i}'for i in (1,2,3)],*[f'YT-U{i}'for i in (1,2,3)])

def stations():
    a,b=48.5+RUN,HUB-RUN
    ang=math.pi/2+math.atan2(ET_LAST-ET_FIRST,b-a)
    return [(y-(RUN-UJOINT)*math.cos(t),v-(RUN-UJOINT)*math.sin(t))
            for y,v,t in ((a,ET_FIRST,math.radians(55.)),((a+b)/2.,(ET_FIRST+ET_LAST)/2.,ang),
                          (b,ET_LAST,math.radians(125.)))]

def cheeks():
    # Local XYZ are RFQ XYZ in this pair. Each groove is open on the split.
    curves,r,l=et_curves()
    A=curves[0][0].copy()
    A[2]=-111.2
    B=curves[-1][-1].copy()
    B[2]=-107.8
    curves[0]=(A,curves[0][-1])
    curves[-1]=(curves[-1][0],B)
    outer=bend_solid(curves,KEEP)
    smooth=bend_solid(curves,GUIDE)
    for y,v in stations():
        outer=join(outer,move(cyl(WING,-FLAT,FLAT,y,v),XP))
    solid=cut(outer,smooth)
    out=[]
    for pos in (True,False):
        half=cut(solid,box(*((-11.,0.)if pos else (0.,11.)),0.,180.,-170.,0.))
        p=Part('Q26H'if pos else 'Q26K','线弯定形'+('正半壳'if pos else '负半壳'),
               half,'PA12',RED if pos else SHELL,'SLS',
               '沿 u 合拢。三耳贴合，分型面去粉整平。槽内磨光，外缘清毛刺，端口倒 R0.3。')
        p.drill(stations(),2.35,face='+X'if pos else'-X',start=FLAT if pos else -FLAT,
                depth=FLAT,through=True)
        out.append(p)
    return out

def add_former(A):
    h,k=cheeks()
    a=A.put(h,'T1',T)
    A.put(k,'T1',T)
    for i,(y,v)in enumerate(stations()):
        tag='YT-U'+str(i+1)
        A.put(A.parts['Q26N'],'T1',T@offset(-FLAT,y,v)@ry(-90.),tag)
        A.allowed_exit[tag]=1.3
        A.bolts(a,i,2,10,tag,grip=FLAT*2.,limit=2.9,note='实配防松。不可压扁护套。')
