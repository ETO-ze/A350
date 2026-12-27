"""Station frame, keyed tool sockets, process trays, rear optical mast."""
from .geometry import *
from .tooling import cone,STUD,ROW
from a350 import spec as s

def shroud(A):
    A.stage="10"
    # Print the open ends up. Fused lugs remain below the ventilation slots.
    ring=cut(rect(-71,71,-71,71,20,0,69.4),rect(-68,68,-68,68,17,-1,70),
             box(-75,75,-.25,75,-1,70))
    ring=join(ring,rect(-84,-69,-47,-29,4,0,5),rect(69,84,-47,-29,4,0,5))
    for side,angle in [(1,0),(2,180)]:
        raw=ring
        for x in [-42,-30,-18,-6,6,18,30,42]:
            vent=rect(x-2.6,x+2.6,41 if side==1 and abs(x)<24 else 31,58,2.6,-2,7)
            raw=cut(raw,move(vent,offset(y=-67)@YP))
        if side==1:raw=cut(raw,move(rect(-16,16,-4,36,4,-1,7),offset(y=-67)@YP))
        panel=Part("K0"+str(side),"底座"+("出线半罩" if side==1 else "后半罩"),
                   raw,"PETG",GRAPHITE,"FDM","层高 0.2，壁厚 3，耳片朝下。配线口加软护边。不得用于承力或安全防护")
        panel.drill([(-77,-38),(77,-38)],3.6,start=5,depth=5,through=True)
        a=A.put(panel,0,offset(z=10)@rz(angle*1.))
        A.bolts(a,range(2),3,12,"B01",limit=10)
    # Indexed directly in front of J1S XT30 2+2. Pigtail centre ~35.2 mm above W01.
    mid=rect(-15.7,15.7,.4,35.7,4,-1.82,1.82)
    q=join(mid,rect(-17.55,17.55,.4,37.5,4.5,1.72,3.18),rect(-17.55,17.55,.4,37.5,4.5,-3.18,-1.72))
    q=cut(q,rect(-8.,8.,19.7,30.7,4.5,-4,4),box(-.7,.7,0.,24.,-5,5))
    A.put(Part("K03","第一轴软线口",q,"TPU","292c31","FDM","95A，开口向下。线先插好，沿下槽侧入。"),
        0,offset(0.,-69.5,10.)@YP)

def plate_station(A):
    A.stage="11"
    x0,y0,x1,y1=s.DECK
    raw=rect(x0,x1,y0,y1,16,-16,0)
    bench=Part("W01","工位基准台面",raw,"6061-T6",STEEL,"CNC",
               "所有孔以底座中心为零点。上下基准面精铣，平面度 0.15/800。底部安装承重框架")
    bench.drill(s.BASE_HOLES,tap=8)
    for x,y,z in s.DOCKS.values():
        bench.drill(pairs(32,21,x,y),tap=5)
    for data in [s.PICK,s.DROP]:
        for k,(x,y,z) in data.items():
            dx,dy=(49,37) if k=="T1" else (42,34)
            bench.drill(pairs(dx,dy,x,y),tap=4)
    bench.drill(pairs(45,24,0,410),tap=6)
    from .armor import FEET,cleats,CLEATS
    bench.drill(FEET,9,note="W21 等高支柱")
    bench.drill([(u,-117+v)for u in CLEATS for v in (-19.,19.)],tap=4,note="K17 K18 电缆支座")
    bench.drill([(-313.,-46.),(313.,-46.)],12.,note="各穿一根传感器引线，倒圆保护，加护套")
    bench.drill([(x,y) for x in (-320,-220,-120,120,220,320) for y in (340,410)],tap=6,note="扩展安装")
    from .guide import SHOES,track
    bench.drill(SHOES,4.5,cb=8.5,cd=4.4,face='-Z',note='W22 从背面上螺钉')
    w=A.put(bench)
    track(A,w)
    cleats(A,w)
    A.bolts(A.items["B01"],range(4),8,25,"W01",limit=16,note="装壳前交叉锁紧")
    # Four 32 mm decals. Black code bounding square is 24 mm.
    label=Part("W02","标定贴片",plate(32,32,.2,1.8),"PETG",WHITE,"切割","哑光，贴合面去油。上表面 Z=0.2")
    for n,(x,y) in s.MARKS.items():A.put(label,0,offset(x,y),f"Mark{n}")
    empty=Part("W03","空槽标记片",plate(16,16,.2,1.8),"PETG",WHITE,"切割",
               "16 方形 R1.8。含胶 0.20。贴合后低于槽底 0.05。31 和 32 为进料，21 和 22 为出料")
    for k in ("T1","T2"):
        if k=="T1":w,d,h,rad,pw,pd,top,dx,dy=116,94,16,6,82,62,13,49,37
        else:w,d,h,rad,pw,pd,top,dx,dy=100,84,25,6,66,54,24.4,42,34
        # Cutter radii are smaller than the workpiece corner radii.
        raw=cut(plate(w,d,h,rad),rect(-pw/2,pw/2,-pd/2,pd/2,2.5,top,h+1))
        assert top==s.FLOOR[k]
        raw=cut(raw,rect(-8.5,8.5,-8.5,8.5,2.,top-.25,top+.1))
        tray=Part("W1"+k[1],k+" 定位底托",raw,"POM-C",INK,"CNC",
                  "输入和输出各一件。以料盘底面为基准加工口袋，净规格 "+str(pw)+"×"+str(pd)+f"。支承面高 {top:g}。中心另沉 17 方形 R2 深 0.25，供 W03")
        tray.drill(pairs(dx,dy),4.5,cb=8.4,cd=4.5)
        for n,dd in enumerate((s.PICK,s.DROP)):
            x,y,z=dd[k]
            a=A.put(tray,0,offset(x,y),f"Nest-{k}-{n+1}")
            label_no=(30 if n==0 else 20)+int(k[1])
            A.put(empty,0,offset(x,y,top-.25),f"Mark{label_no}")
            A.bolts(a,range(4),4,22 if k=="T1" else 30,"W01",limit=16)
    docks(A)
    camera(A)
    return A

def docks(A):
    A.stage="12"
    pad=Part("D01","工具座底板",plate(156,66,10,6),"6061-T6",EDGE,"CNC",
             "先锁支柱和传感器支架，再整体固定到基准台。中心与工具轴线重合")
    pad.drill(pairs(32,21),5.5,cb=9.6,cd=5.4)
    pad.drill([(-STUD,ROW),(STUD,ROW)],5.5,face="-Z",cb=9.6,cd=5.4)
    pad.drill([(x,y) for x in (66,-66) for y in (9.5,18.5)],4.5,face="-Z",cb=8.2,cd=4.3)
    pad.drill([(-46.,14.),(46.,14.)],12.,note="穿工具座传感器尾线，按左右位置选孔")
    h=s.STAND_Z-10
    raw=join(cyl(10,0,h),cyl(2.5,h,h+3.5),cone(2.5,1.15,h+3.5,h+6.5))
    pst=Part("D02","带导入销的支承柱",raw,"SUS304",ALU,"车铣",
             "导柱 Ø5 h7，配对台肩等高差 0.02。工作支承面距台面 121.7，固定端 M5")
    pst.drill((0,0),tap=5,face="-Z",depth=17,note="有效牙 14")
    # L profile cut from solid. Round internal corner for 8 mm end mill.
    l=path((-7,0),[(7,0),(7,92),(8.171573,94.828427,11,96),(29,96),(29,104),(-7,104)],0,18)
    holder=Part("D03","接近开关支架",l,"6061-T6",CLOUD,"CNC",
                "立铣内 R4。Ø8.5 穿孔配 M8×1 传感器，供上下螺母调高")
    holder.drill([(0,4.5),(0,13.5)],tap=4,face="-Y",depth=15,note="有效牙 12")
    holder.drill((20,9),8.5,face="+Y",start=104,depth=8,through=True)
    sen=Part("D04","Omron E2B-S08KS02-WP-B1 2M",cyl(4,0,42),"成品",STEEL,"外购",
             "M8×1 接近开关，24 V PNP 常开，钢靶。有线缆尾端弯曲余量",.043)
    polygon=circle(13/math.sqrt(3),6,30)
    nut=Part("D04N","M8×1 薄螺母",cut(path(polygon[0],polygon[1:],0,4),cyl(4.05,-.5,5)),
              "钢",ALU,"随件","随开关，实际厚度按来料调整")
    tab=Part("D05","厚 0.6 钢靶贴",plate(12,12,.6,1),"钢",ALU,"切割",
             "低碳钢含胶总厚 0.6。贴在工具托板下侧，开关间隙调至 0.7。验证重复动作")
    for k,(x,y,z) in s.DOCKS.items():
        base=offset(x,y)
        a=A.put(pad,0,base,k+"-stand")
        A.bolts(a,range(4),5,16,"W01",limit=16)
        for n,u in enumerate([-STUD,STUD]):
            code=k+"-pin"+str(n)
            A.put(pst,0,base@offset(u,ROW,10),code)
            A.bolts(a,n+4,5,16,code,limit=14)
        # Rotate the upright outboard of both tool envelopes.
        left=k=="T1"
        sx=-46 if left else 46
        plate_frame=offset(-66,23,10) if left else offset(66,5,10)@rz(180)
        A.put(holder,0,base@plate_frame@YP,k+"-eye")
        A.bolts(a,[8,9] if left else [6,7],4,16,k+"-eye",limit=12)
        A.put(sen,0,base@offset(sx,14,78.4),k+"-SEN")
        for j,z0 in enumerate((102,114)):A.put(nut,0,base@offset(sx,14,z0),k+"-nut"+str(j))
        A.put(tab,k,offset(sx,s.GRIP+.6,14)@YP,k+"-flag")

def camera(A):
    A.stage="13"
    shoe=Part("V01","视觉立柱底座",plate(120,72,12,7),"6061-T6",GRAPHITE)
    shoe.drill(pairs(45,24),6.6,cb=11.5,cd=6.5)
    shoe.drill(pairs(12,12),6.6,face="-Z",cb=11.5,cd=6.5)
    a=A.put(shoe,0,offset(y=410))
    A.bolts(a,range(4),6,20,"W01",limit=16)
    mast=Part("V02","相机立柱",plate(40,40,788,2),"6061-T6",GRAPHITE,"CNC",
             "40 实心方料，两端精铣后制孔。调正与台面垂直，机架独立固定")
    mast.drill(pairs(12,12),tap=6,face="-Z",depth=22,note="有效牙 18")
    mast.drill(pairs(11,11,0,768),5.5,face="+Y")
    v=A.put(mast,0,offset(y=410,z=12))
    A.bolts(a,range(4,8),6,22,"V02",limit=18)
    beam=Part("V03","相机悬梁",plate(62,40,136.5,3),"6061-T6",GRAPHITE)
    beam.drill(pairs(11,11),tap=5,face="-Z",depth=20,note="有效牙 17")
    beam.drill(pairs(24,11),tap=4,face="+Z",depth=15,note="有效牙 13")
    A.put(beam,0,offset(y=390,z=780)@YP)
    A.bolts(v,range(4,8),5,55,"V03",limit=17)
    fixture=Part("V04","相机安装板",plate(68,36,9,3,cy=25.5),"6061-T6",CLOUD,"CNC",
          "原点在镜头法兰中心投影。先由背面紧固相机，再固定悬梁。螺钉凸出不得超过 2.7")
    fixture.drill(pairs(24,11,0,25),4.5)
    cam_pattern=[(10,15),(-10,15),(0,38.7)]
    fixture.drill(cam_pattern,3.4,face="-Z",cb=6.5,cd=3.5)
    f=A.put(fixture,0,offset(y=253.5,z=755)@YP)
    A.bolts(f,range(4),4,20,"V03",limit=13)
    cam=Part("CAM","Basler acA2440-35uc",join(cyl(13.935,0,12),plate(29,29,29.3,1.8,z=12)),
             "成品",GRAPHITE,"外购","USB 3.0 全局快门。光轴朝下，相机安装面朝 +Y，镜头法兰 Z=755",.09)
    cam.drill(cam_pattern,tap=3,face="+Y",depth=3)
    A.put(cam,0,offset(*s.CAMERA))
    A.bolts(f,range(4,7),3,8,"CAM",limit=3,note="背面装入，校核螺纹深度")
    lens=Part("OPT","Basler C23-1228-16M 12 mm",cyl(19.6,-39,0),
              "成品",BLACK,"外购","C 口。外廓含锁紧螺钉按 Ø39.2 × 39 保守预留",.078)
    A.put(lens,0,offset(*s.CAMERA))
    from .optics import add
    add(A,beam,mast)

def build_station():
    from .assembly import assembly
    A=assembly()
    shroud(A)
    return plate_station(A)

if __name__=="__main__":
    from .validation import state,internal,overlap,bolt_check
    A=build_station();F=state()
    print(len(A.items),len(bolt_check(A,F)),flush=True)
    print(internal(A),flush=True)
    overlap(A,F)
