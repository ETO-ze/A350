"""Independent roll support: fixed collar, ground shim, RU42 and floating driver.

At zero clock local u is arm X and v is arm Z. The output hub and the two
tongues use the motor datum, a reversal of v that preserves orthogonality.
"""
from .geometry import *

def support(A):
    # Mount the drive by its front face, prior to clamping the ring.
    collar=join(cyl(35.,0.,10.),rect(15.,39.,-30.,30.,4.,0.,10.))
    p=Part("A32","滚转电机前座",cut(collar,cyl(19.5,-1.,11.)),"7075-T6",GRAPHITE,"CNC",
           "先将端面电机装紧，测输出轴中心。用专用芯轴同轴找正 RU42。平行度 0.015。")
    p.drill(circle(25.,6,30),3.4,face="-Z",cb=6.5,cd=3.5,note="头低于端面至少 0.3")
    p.drill(circle(28.5,6),tap=3,face="-Z",depth=8.,note="外圈用，有效牙 6.4")
    p.drill([(z,5.)for z in (-22.,-8.,8.,22.)],tap=4,face="+X",depth=11.,note="接前臂，有效牙 9.5")
    b=A.put(p,3,offset(y=114.1)@YP)
    A.bolts(b,range(6),3,10,"J4S",limit=5.)
    shim=Part("A33","滚转外圈配磨隔片",tube(34.9,24.,0.,2.),"SUS304",STEEL,"车铣",
              "平垫 δ2.00 ±0.01，平面度 0.01。不得压到内圈、密封件或加油孔。")
    shim.drill(circle(28.5,6),3.5)
    A.put(shim,3,offset(y=116.1)@YP)
    outer=Part("RU42-O","RU42UUCC0 外圈",tube(35.,21.,0.,12.),"成品",STEEL,"外购",
          "THK，外圈 Φ57 节圆。外购含内圈。质量为设计上界预留。",.185)
    outer.drill(circle(28.5,6),3.4,face="-Z",cb=6.5,cd=3.3)
    oa=A.put(outer,3,offset(y=128.1)@YP)
    A.bolts(oa,range(6),3,16,"A32",grip=10.7,limit=6.4,note="穿过 A33 隔片")
    inner=Part("RU42-I","RU42UUCC0 内圈",tube(20.6,10.,0.,12.),"成品",STEEL,"随件",
          "THK，内圈 Φ28 节圆，连 A41。与外圈成套。",.105)
    inner.drill(circle(14.,6,30),tap=3,face="-Z")
    A.put(inner,4,offset(y=128.1)@YP)
    motor=Part("A34","滚转输入键盘",join(cyl(17.,0,7.5),
           rect(-8.7,8.7,-2.,2.,1.,7.5,12.5)),"7075-T6",ORANGE,"车铣",
           "面向 J4 输出。凸榫宽 4 h6，顶棱钝化。装机实测同轴度和背隙。")
    motor.drill(circle(13.5,6,30),3.4,start=7.5,depth=7.5,cb=6.1,cd=3.5,through=True)
    ma=A.put(motor,4,offset(y=105.1)@rx(-90))
    A.bolts(ma,range(6),3,8,"J4R",limit=5.)
    d=2.012
    slide=Part("A35","滚转十字浮动滑块",cut(cyl(9.325,0,15.1),
            box(-12,12,-d,d,-1,5.4),box(-d,d,-12,12,9.7,16)),"POM-C",BLACK,"车铣",
            "正交槽宽 4.024 +0.01/0，各深 5.4。20 °C 配磨，脱开驱动后检查自由滑动。")
    A.put(slide,4,offset(y=112.8)@rx(-90))
    flange=Part("A41","滚转内圈输出座",join(rect(-26.,26.,-29.,29.,4.,0.,9.9),
                  cyl(17.8,9.9,11.9),rect(-2.,2.,-8.7,8.7,1.,11.9,16.9)),"7075-T6",ORANGE,
                  "车铣","内圈压台 Φ35.6。凸榫宽 4 h6。内圈座面与梁安装面垂直度 0.02。")
    flange.drill(circle(14.,6,30),3.4,start=0.,face="-Z",depth=11.9,through=True,cb=6.1,cd=3.5)
    flange.drill([(z,4.95)for z in (-18.,0.,18.)],tap=4,face="-X",depth=13.,note="有效牙 10")
    a=A.put(flange,4,offset(y=140.)@YP)
    A.bolts(a,range(6),3,16,"RU42-I",limit=12.)
