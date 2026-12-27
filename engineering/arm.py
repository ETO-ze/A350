"""A350-P1 structural stack, matched plate holes, spacers and connectors."""
from .geometry import *
from .drives import motors,bearing
from a350 import spec as s

def base(A):
    A.stage="01"
    bottom=Part("B01","基座底板",plate(172,172,10,13),color=GRAPHITE)
    bottom.drill(s.BASE_HOLES,9,note="M8 穿板，按台面图固定")
    bottom.drill(s.POSTS,6.6,face="-Z",cb=11.5,cd=6.5)
    bottom.drill(pairs(77,38),tap=3,note="分体外壳")
    foot=A.put(bottom)
    post=Part("B02","基座支柱",cyl(9,0,70),color=ALU,method="车铣",note="四件配磨，等长差不大于 0.02")
    for face in ["+Z","-Z"]:post.drill((0,0),tap=6,face=face,depth=18,note="有效牙 15")
    for i,(x,y) in enumerate(s.POSTS,1):
        A.put(post,0,offset(x=x,y=y,z=10),f"B02-{i}")
        A.bolts(foot,i+3,6,16,f"B02-{i}",limit=15)
    deck=Part("B03","回转支承座",cut(plate(140,140,12,15),cyl(47,11,13)),color=GRAPHITE,
              note="外圈支承面与电机安装面平行度 0.02。中心台阶 Ø94 深 1")
    deck.drill(s.POSTS,6.6,cb=11.5,cd=6.5)
    deck.drill(circle(52.5,8),tap=5)
    deck.drill((0,0),39,start=11,depth=11,through=True)
    deck.drill(circle(25,6,-90),3.4,start=11,depth=11,through=True,cb=6.5,cd=3.4)
    table=A.put(deck,0,offset(z=80))
    for i in range(4):A.bolts(table,i,6,16,f"B02-{i+1}",limit=15)
    A.bolts(table,range(13,19),3,12,"J1S",limit=5)
    bearing(A)
    key=6.0
    hub=Part("B04","下联轴凸榫",join(cyl(17,0,7.5),rect(-16,16,-key/2,key/2,1.5,7.5,14)),
             "7075-T6",ALU,"车铣","榫宽 6 h6。顶角去毛刺，垂直度 0.02")
    hub.drill(circle(13.5,6,30),3.4,start=7.5,depth=7.5,through=True,cb=6.1,cd=3.5)
    a=A.put(hub,1,offset(z=81))
    A.bolts(a,range(6),3,8,"J1R",limit=5)
    d=3.01
    slider=Part("B05","十字浮动滑盘",cut(cyl(18.6,0,17.5),
           box(-23,23,-d,d,-1,6.4),box(-d,d,-23,23,11.1,20)),"POM-C",BLACK,"车铣",
           "两面开通槽 6.02 +0.01/0，深 6.4，正交度 0.03/40。20 °C 实测配磨并复测换向误差")
    A.put(slider,1,offset(z=89))
    top=Part("B06","上回转盘与上榫",join(cyl(65,2,15),cyl(38,0,2),
               rect(-key/2,key/2,-16,16,1.5,-6.5,0)),"7075-T6",CLOUD,"车铣",
               "上榫 6 h6，朝局部 Y。下凸台 Ø76 × 2。两配合面平行度 0.02")
    top.drill(circle(32.5,8),5.5,start=15,depth=15,through=True,cb=9.8,cd=5.5)
    top.drill([(11,y) for y in [-19,19]],5.5,face="-Z",start=0,depth=15,cb=9.5,cd=5.4,through=True)
    top.drill([(11,y) for y in [-48,48]],5.5,face="-Z",start=2,depth=13,cb=9.5,cd=5.4,through=True)
    disk=A.put(top,1,offset(z=107))
    A.bolts(disk,range(8),5,20,"RU85-I",limit=15)
    A.bolts(disk,range(8,12),5,20,"A11",limit=15,note="先从下装肩座，再落在支承内圈上")

def upper(A):
    A.stage="02"
    foot=122-s.SHOULDER_Z
    blank=path((-57,foot),[(57,foot),(57,0),(0,57,-57,0)],0,10)
    bracket=Part("A11","肩部立座",blank,"7075-T6",GRAPHITE,note="底面与定子面垂直度 0.02/100。安装底面距肩轴 72")
    bracket.drill((0,0),72)
    bracket.drill(circle(49,8,22.5),4.5,cb=8.4,cd=4.5)
    bracket.drill([(i,5) for i in [-19,19,-48,48]],tap=5,face="-Y",depth=18,note="底面攻入，有效牙 15")
    from .armor import brace,SHOULDER
    bracket.drill(SHOULDER,tap=4,note='A13 回转线束导向')
    brace(A)
    cheek=A.put(bracket,1,offset(x=6,z=s.SHOULDER_Z)@XP)
    A.bolts(cheek,range(1,9),4,12,"J2S",limit=8)
    shoulder=Part("A12","肩输出隔套",tube(22,9,0,17.5),"7075-T6",ORANGE,"车铣",
                 "两端面平行度 0.015。与输出盘同轴装配，避免压住静止凸缘")
    shoulder.drill(circle(15.18,6),4.5)
    A.put(shoulder,2,offset(x=8.5)@XP)
    # A single slim web. All pockets have circular ends, no square internal corners.
    L=s.ARM
    outline=path((0,-30),[(44,-24),(L-66,-24),(L-50,-25,L-39,-30),
                       (L+49.204,0,L-39,30),(L-50,25,L-66,24),(44,24),(0,30),
                       (-30,0,0,-30)],0,8)
    blank=cut(outline,rect(33,88,-15,15,12,-1,9),rect(100,L-53,-15,15,12,-1,9))
    arm=Part("A21","上臂双窗梁",blank,"7075-T6",CLOUD,
             note="两轴孔群同装夹。中心距 210 ±0.03。通窗与圆角按 STEP，去锐边")
    arm.drill(circle(15.18,6),4.5,cb=8.4,cd=5)
    arm.drill((0,0),14)
    arm.drill((L,0),54.5)
    arm.drill(circle(41,8,22.5,L,0),3.4,cb=6.5,cd=3.4)
    from .armor import armor,FIX,CLAMP
    arm.drill(FIX,tap=3,note="K12 护甲")
    arm.drill(CLAMP,tap=3,face="-Z",note="K13/K14 线夹")
    armor(A)
    a=A.put(arm,2,offset(x=26)@XP)
    A.bolts(a,range(6),4,25,"J2R",grip=20.5,limit=6,note="贯穿 A12")
    A.stage="03"
    A.bolts(a,range(8,16),3,12,"J3S",limit=8.5)
    elbow=Part("A22","肘输出隔套",tube(18,7,0,11.5),"7075-T6",ORANGE,"车铣",
               "两端面平行度 0.015。输出节圆名义 Ø24，供应商模型 Ø24.02")
    elbow.drill(circle(12,6,30),4.5)
    A.put(elbow,3,offset(x=27.5)@XP)
    fore=Part("A31","前臂承力侧板",cut(path((0,-25),[(54,-30),(110.1,-30),
                (112.928427,-28.828427,114.1,-26),(114.1,26),(112.928427,28.828427,110.1,30),
                (54,30),(0,25),(-25,0,0,-25)],0,8),rect(29,96,-16,16,12,-1,9)),
              "7075-T6",CLOUD,"CNC","肘端至 A32 横孔中心距 109.1。开窗保留两侧承力筋。")
    fore.drill(circle(12,6,30),4.5,cb=8.3,cd=4.3)
    fore.drill((0,0),12.)
    fore.drill([(109.1,i) for i in [-22,-8,8,22]],4.5,cb=8.3,cd=4.3)
    side=A.put(fore,3,offset(x=39)@XP)
    A.bolts(side,range(6),4,20,"J3R",grip=15.2,limit=6,note="贯穿 A22")
    A.bolts(side,range(7,11),4,12,"A32",limit=9.5)

def wrist(A):
    from .roll import support
    A.stage="04"
    support(A)
    A.stage="05"
    end=s.FORE
    left=Part("A42","腕俯仰背梁",cut(path((134.1,-29),[(end,-29),(end+29,0,end,29),(134.1,29),
            (131.2715729,27.8284271,130.1,25),(130.1,-25),(131.2715729,-27.8284271,134.1,-29)],0,8),
            rect(145,end-24,-17,17,8,-1,9)),"7075-T6",CLOUD)
    left.drill([(135.05,z) for z in [-18,0,18]],4.5,face="-Z",cb=8.2,cd=4.3)
    left.drill(circle(19,4,45,end,0),3.4,face="-Z",cb=6.2,cd=3.3)
    left.drill([(154.,z)for z in (-22.5,22.5)],tap=3,face="-Z",note="K15/K16")
    v=A.put(left,4,offset(x=-34)@XP)
    A.bolts(v,range(3),4,12,"A41",limit=10)
    A.bolts(v,range(3,7),3,8,"J5S",limit=4)
    from .armor import wrist_clip
    wrist_clip(A)
    sh=Part("A51","腕输出避让环",tube(17,6,0,3),"7075-T6",ORANGE,"车铣").drill(circle(13.5,6,30),3.4)
    A.put(sh,5,offset(x=26.1)@XP)
    side=Part("A52","腕俯仰输出侧板",
            path((0,-27),[(40,-27),(42.828427,-25.828427,44,-23),(44,23),
                           (42.828427,25.828427,40,27),(0,27),(-27,0,0,-27)],0,8),"7075-T6",CLOUD)
    side.drill(circle(13.5,6,30),3.4,cb=6.1,cd=3.4)
    side.drill([(39,z) for z in [-20,0,20]],4.5,cb=8.2,cd=4.3)
    a=A.put(side,5,offset(x=29.1)@XP)
    A.bolts(a,range(6),3,12,"J5R",grip=7.6,limit=5,note="贯穿 A51")
    A.bolts(a,range(6,9),4,12,"A53",limit=10)
    A.stage="06"
    last=Part("A53","末轴尾座",rect(-23.5,29.1,-27,27,4,0,10),"7075-T6",GRAPHITE)
    last.drill(circle(19.25,4,-37),3.4)
    last.drill([(z,5)for z in [-20,0,20]],tap=4,face="+X",depth=12,note="有效牙 10")
    from . import guide
    last.drill(guide.BRIDGE,tap=3,face="-X",depth=8.,note="A54 有效 6.5")
    a=A.put(last,5,offset(y=s.WRIST_BACK)@YP)
    A.bolts(a,range(4),3,18,"J6S",limit=10)
    head=Part("A61","末轴定位法兰",join(cyl(34,0,9.5),cyl(14.8,9.5,11)),"7075-T6",ORANGE,"车铣",
              "与 RS05 输出接触的背面凸台 Ø29.6 高 1.5。三销预留，按来料销高复核")
    head.drill(circle(12,6),4.5,start=0,face="-Z",depth=11,cb=7.7,cd=4.1,through=True)
    head.drill(circle(9.5,3,-30),4.16,start=11,depth=4.0,note="三销避让，不以三孔过定位")
    head.drill(circle(28.5,4,45),tap=4,start=0,face="-Z",depth=8.4,note="SIP 安装，螺纹有效 7.0。深孔底不许穿出")
    head.drill([(-26,0),(26,0)],3.,start=0,face="-Z",depth=4.,note="H7，SIP 插入圆销及削边销各一，露出 3")
    head.drill(guide.WRAP,tap=3,start=9.5,depth=7.5,note="A62 有效 6")
    a=A.put(head,6,offset(y=s.HUB)@YP)
    A.bolts(a,range(6),4,10,"J6R",limit=3.5,note="实测螺钉露出 3.0 至 3.2")
    guide.wrist(A)

def build():
    A=Assembly()
    motors(A)
    base(A)
    upper(A)
    wrist(A)
    from .plugs import connectors
    connectors(A)
    return A

if __name__=="__main__":
    a=build()
    for p in a.parts.values():
        print(p.code,round(p.data[3]*1000,1),flush=True)
    print(len(a.items),len(a.screws),round(sum(i.part.data[3] for i in a.items.values()),3))
