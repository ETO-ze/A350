"""Tool stack, mating features, serviceable gripper, pickup coupon and vacuum pair."""
from .geometry import *
from a350 import spec as s

QC_PORTS=pairs(15.3,10)
QC_HOLES=circle(10,4,45)
EARS=pairs(21,7)
STUD=46.
VAC=15.
# Viewed from above the tool, +u is tool X and +v is tool Z.
T1_HOLES=[(11,-7.5),(-11,7.5)]
T2_HOLES=[(0,-8),(0,8)]

def cone(r0,r1,z0,z1):
    return BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(0,0,z0),gp_Dir(0,0,1)),r0,r1,z1-z0).Shape()

def changer(A):
    A.stage="07"
    master=Part("M01","腕侧快换立套",join(cyl(13,0,23.5),plate(54,30,5.5,5,z=23.5)),
        "7075-T6",ALU,"车铣","主盘面朝局部 -Z。Ø26 立柱中铣 Ø10 减重盲孔。接头外径限 10，先试弯管方向")
    master.drill(EARS,3.4,face="-Z",start=23.5,depth=5.5,through=True,cb=6.4,cd=3.1)
    master.drill(QC_HOLES,tap=3,face="-Z",start=0,depth=9,note="ATI 供 M3×14 沉头，按实测凸出量配制")
    master.drill([(0,-10),(0,10)],3.,face="-Z",start=0,depth=4,note="H7 铰孔，配原厂两定位销")
    master.drill((0,0),10,depth=22)
    x=A.put(master,6,offset(y=s.MASTER)@YP)
    A.bolts(x,range(4),3,8,"A61",limit=7)
    # z=0 is the mating plane of the wrist half. Positive z points back up the robot.
    ms=Part("QC-M","9120-001M-E04-E04",join(cyl(22.5,0,10.9),
            *[cyl(1.49,10.9,13.4,0,y) for y in (-10,10)]),"成品",GRAPHITE,"外购",
            "ATI QC-1。外形与安装孔简化表示，M3 锁紧、释放口与 E04 须留弯线空间",.036)
    ms.drill(QC_HOLES,3.3,face="-Z",start=0,depth=10.9,through=True,cb=6.6,cd=1.8,note="沉头等效空间")
    ms.drill(QC_PORTS,tap=5,start=10.9,depth=10.9,through=True)
    m=A.put(ms,6,offset(y=s.SEAM)@YP)
    sf=Part("QS14","ATI 随件 M3×14 沉头",join(cyl(1.22,-14,-1.6),cone(1.22,3,-1.6,0)),
            "钢",STEEL,"随件","随主盘 4 颗，长度含头。以 ATI 安装说明为准")
    for i,(u,v) in enumerate(QC_HOLES):
        h=m.T@offset(u,v,0)@rx(180)
        x=A.put(sf,6,h,"QC-M."+str(i+1))
        A.screws.append(dict(id=x.name,base="QC-M",hole=i+1,target="M01",part=sf.code,m=3,length=14,
                              grip=10.9,engagement=3.1,max_depth=7,note="ATI 随件沉头，按全长记录"))
    tp=Part("QC-T","9120-001T-E04-E04",tube(22.5,7,0,6),"成品",EDGE,"外购",
            "ATI QC-1。采购整套含接口配件。内部锁销简化，解锁须另行检测",.023)
    tp.drill(QC_HOLES,tap=3,face="-Z").drill([(-10,0),(10,0)],3.014).drill(QC_PORTS,tap=5)
    spacer=Part("M02","工具侧立套",join(plate(54,30,6,5),cyl(13,6,29.4)),"7075-T6",CLOUD,"车铣",
            "小端朝 +Z，定位销露 3。工具侧 M3 不得越过分离面。非标接头先试装")
    spacer.drill(QC_HOLES,3.4,face="-Z",cb=6.2,cd=3.4)
    spacer.drill([(-10,0),(10,0)],3,depth=5.5,note="铰至 H7。压入销，配合后查顺畅")
    spacer.drill(EARS,tap=3,face="-Z",start=0,depth=6,through=True)
    spacer.drill((0,0),10)
    pin=Part("QDP","定位圆柱销 Ø3×8",cyl(1.499,0,8),"钢",STEEL,"紧固件",
             "固定端 m6，配合端磨至 g6。装配端单边导入 0.3")
    for j,k in enumerate(["T1","T2"]):
        A.stage=str(8+j).zfill(2)
        A.put(tp,k,offset(y=s.COUPLER)@YP,k+"-QC")
        a=A.put(spacer,k,offset(y=s.CARRIER)@YP,k+"-S")
        A.bolts(a,range(4),3,30,k+"-QC",limit=5.5)
        for n,x in enumerate((-10,10)):
            A.put(pin,k,offset(x,s.COUPLER+5,0)@YP,k+"-D"+str(n+1))
        # Circular hole and a short slot prevent double-constraint of the two rack pins.
        raw=cut(plate(110,42,8,7),rect(STUD-4,STUD+4,-8.7,-3.3,2.7,-1,9),
                *[rect(sign*34-4.0,sign*34+4.0,-13,13,4,-1,9) for sign in (-1,1)])
        paddle=Part(k+"1","工具托板 "+k,raw,"7075-T6",ORANGE if j==0 else BLUE,"CNC",
               "停放左圆孔、右长孔。两入口倒角 1×45°。托板底面距快换接缝 43.4")
        paddle.drill(EARS,3.4,face="-Z",cb=6.4,cd=3.3)
        paddle.drill((-STUD,-6),5.40,note="停放孔，右槽 8×5.4，X 中心距 92，Y=-6")
        if j==0:
            paddle.drill(T1_HOLES,4.5,cb=8.2,cd=4.4)
        else:
            paddle.drill(T2_HOLES,3.4,cb=6.2,cd=3.4)
        a=A.put(paddle,k,offset(y=s.GRIP)@YP)
        A.bolts(a,range(4),3,10,k+"-S",limit=5.8)

def gripper(A):
    A.stage="08"
    # Origin is the back mounting face. Width along X, actuator port exits along Z.
    body=Part("MH16","SMC MHZ2-16C 常闭平行气爪",
             join(plate(30.6,23.6,42.5,3),plate(38,23.6,7.5,3,z=42.5)),
             "成品",GRAPHITE,"外购","气爪与滑块合计 115 g。确认后端螺孔及开口侧 M5 端口朝向",.103)
    body.drill([(11,7.5),(-11,-7.5)],tap=4,face="-Z",depth=8)
    body.drill([(6.5,7.5),(-6.5,19)],tap=5,face="-Y",depth=6)
    A.put(body,"T1",offset(y=s.GRIP)@rx(-90))
    A.bolts(A.items["T11"],[5,6],4,10,"MH16",limit=8)
    closing=14.9/2
    slide=Part("MH16-J","气爪滑指",box(closing-5,closing,-8.65,8.65,-4,4),
               "成品",STEEL,"随件","M3 对穿，两孔距 7。倒角按供应商",.006)
    slide.drill([(4.65,0),(-2.35,0)],tap=3,face="+X")
    # Datum y=0 on finger tip. Mill this shape through a 10 mm blank.
    hook=Part("T12","托片捕获指",path((7.45,-14.8),[(12.75,-14.8),(13.45,-14.1),(13.45,17.4),
            (12.45,18.4),(5.95,18.4),(4.95,17.4),(4.95,14.4),(6.85,14.4),
            (7.274264,14.224264,7.45,13.8)],-5,5),"7075-T6",GRAPHITE,"CNC",
            "两件相同，对称安装。承托面距滑指端 14.4。R0.6 内角，抓取面细磨倒钝")
    hook.drill([(-4,0),(-11,0)],3.4,start=13.45,depth=6,face="+X",through=True)
    for k,ang in [("L",180),("R",0)]:
        F=offset(y=s.FINGERTIP)@ry(ang)
        A.put(slide,k,F@offset(y=-8.65),"slide-"+k)
        a=A.put(hook,k,F,"hook-"+k)
        A.bolts(a,[0,1],3,10,"slide-"+k,limit=4.8)
    # Interface for a reusable carrier. Workpiece frame at the bearing plane.
    deck=Part("P01","小件标准托片",plate(80,60,5,5),"6061-T6",BLUE,"CNC",
              "外周 M3 供工件定位架。二维码或视觉标贴贴于规定平面，避开通孔")
    deck.drill([(0,-7),(0,7)],3.4,face="-Z",cb=6.2,cd=3.2)
    deck.drill([(x,y) for x in (-32,-16,0,16,32) for y in (-23,23)],tap=3)
    t=A.put(deck,"loadT1",offset(z=-27))
    core=plate(13.4,26,27,1.5,z=-22)
    opening=rect(-8,8,-10.5,0,1.5,4.3,8)
    core=cut(core,move(opening,XP),move(opening,rz(180)@XP))
    block=Part("P02","防滑脱托片提手",core,"6061-T6",ALU,"CNC",
               "两侧铣入口袋深 2.4，沿 Y 长 16，高 10.5，R1.5。保留两端挡肩，净腰宽 8.6")
    block.drill([(0,-7),(0,7)],tap=3,face="-Z",depth=11,note="有效牙 9")
    A.put(block,"loadT1")
    A.bolts(t,[0,1],3,8,"P02",limit=9)

def suction(A):
    A.stage="09"
    post=Part("T22","吸具立柱",cyl(5,0,24.2),"6061-T6",ALU,"车铣","等高差不大于 0.03")
    for face in ["+Z","-Z"]:
        post.drill((0,0),tap=3,face=face,depth=10,note="有效牙 8")
    face=Part("T23","双吸盘定位桥",plate(52,28,6,5),"6061-T6",CLOUD,
             note="双吸盘轴距 30。上下螺母锁紧后校正两唇口共面度 0.1")
    face.drill(T2_HOLES,3.4,face="-Z")
    face.drill([(-VAC,0),(VAC,0)],5.5,note="夹持 ZPT16UGN-A5 的 M5 调节杆")
    b=A.put(face,"T2",offset(y=s.GRIP+30.2)@YP)
    for n,(_,v) in enumerate(T2_HOLES):
        code="T22-"+str(n+1)
        A.put(post,"T2",offset(0,s.GRIP,v)@rx(-90),code)
        A.bolts(A.items["T21"],5+n,3,12,code,limit=8)
        A.bolts(b,n,3,12,code,limit=8)
    # Nominal ZPT16UGN-A5 envelope. Adjust the stem on both sides of T23.
    cup=Part("ZP16","SMC ZPT16UGN-A5 导电平吸盘",
             join(cyl(2.5,0,21),cyl(4.2,21,25),cyl(5,25,31),
                  cone(4,8,31,38.5)),"成品",RUBBER,"外购",
             "A5 调节螺纹 M5，供气内孔 M3。两只从同一基准调高。包络含吸盘",.009)
    cup.drill((0,0),tap=3,face="-Z",depth=3.5)
    hexagon=circle(8/math.sqrt(3),6,30)
    nut=Part("ZP-N","调节螺母 M5",cut(path(hexagon[0],hexagon[1:],0,4),cyl(2.51,-1,5)),
             "钢",STEEL,"随件","对边 8，厚 4")
    for n,u in enumerate((-VAC,VAC)):
        A.put(cup,"T2",offset(x=u,y=s.TCP["T2"]-38.5)@rx(-90),"pad-"+str(n+1))
        for m,d in enumerate([202.5,212.5]):
            A.put(nut,"T2",offset(x=u,y=d)@rx(-90),f"pad-{n+1}-n{m+1}")
    sample=Part("P03","吸取试片 64×52",plate(64,52,1.6,3),"FR4",GREEN,"切割",
                "光滑气密面，杯下无孔无台阶。以实测质量和泄漏决定允许速度")
    A.put(sample,"loadT2",offset(z=-1.6))

def build_tools(A):
    changer(A)
    gripper(A)
    suction(A)
    return A
