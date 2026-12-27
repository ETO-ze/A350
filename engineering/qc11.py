"""Redesigned QC-11 with two independent OEM piston indications.

Contract surfaces of an ordered SIP package only. Its pressure-retaining
internals, small screws, race and moving balls are deliberately not modeled.
M01 is NOT a shop-made pressure plate. Require the order-specific drawing.
"""
from .geometry import *
from a350 import spec as s
from .tooling import EARS,QC_HOLES,SIP_HOLES

def disk(z0,z1):
    return cut(cyl(25,z0,z1),box(-30,30,-31,-23.8,z0-1,z1+1))
def m8(master):
    # 9120-M8M-011 and 9120-M8T-011 including vendor 3700 adapter.
    # 36.1 maximum width, 46.1 installed height from the flat. Plug service
    # envelope is reserved separately. Contacts are omitted at the parting line.
    z=0.35 if master else 20.6-16.85
    raw=join(rect(-18.05,18.05,-34.,-23.8,1.,z,z+15.1),
             rect(-13.1,13.1,-59.4,-33.7,1.5,z,z+16.5),
             move(cyl(4.8,59.3,69.9,0,z+8.25),YP))
    return Part("M8M"if master else"M8T","9120-M8M-011"if master else"9120-M8T-011",raw,
        "成品",GRAPHITE,"外购","8 针模块，含对应转接座。插合区示意避空。实测质量、线缆外廓待核。",.061)
def coupling(A):
    A.stage="07"
    # A61 face to coupling face = 39.90. Clock flat A at local v negative.
    sip=Part("M01","QC-11 原厂 SQ 传感器接口总成",cut(cyl(34,0,24.4),box(-36.,36.,-36.,-31.5,-1.,25.4)),"成品",ORANGE,"外购定制",
            "须原厂确认 39.90 总高与 A61 接口。此处只保留约定外廓和用户侧孔，严禁据此加工承压件。",.195)
    sip.drill(SIP_HOLES,4.5,face="-Z",cb=8.5,cd=5.8,note="供应商协议孔，先装到 A61")
    sip.drill([(-26.,0),(26.,0)],3.,depth=5.2,note="供应商定位销根部预留")
    a=A.put(sip,6,offset(y=s.MASTER)@YP)
    A.bolts(a,range(4),4,25,"A61",limit=7.,note="SIP 协议界面，先装接口座，再由原厂装好传感主盘")
    for j,x in enumerate((-26,26)):
        p=Part("SIP-P"+str(j+1),"原厂 SIP 定位"+("圆销" if j==0 else "削边销"),
          cyl(1.498,0,8),"钢",STEEL,"随件","露出 3。削边销按最大包络，沿双销中心线让位。")
        A.put(p,6,offset(x=x,y=s.HUB+5)@YP)
    # Purchased module split. Projection envelopes include the inner latch stem.
    master=join(disk(0.,15.5),cyl(7.,-12.5,.3))
    ms=Part("QC-M","9120-011M 选 SQ 两路 PNP",master,"成品",STEEL,"外购",
            "原厂 QC-11。SQ 选件需订货确认，内部连接和紧固件随原厂。不允许无接口板供气。",.164)
    A.put(ms,6,offset(y=s.SEAM)@YP)
    A.put(m8(True),6,offset(y=s.SEAM)@YP)
    plug=Part("M8-W","M8 协议对插尾部 Φ14 × 34",cyl(7,0,34),"成品",BLACK,"外购",
              "大于此包络须另核。主盘用 8 芯母，工具侧用 8 芯公。",.018)
    A.put(plug,6,offset(y=s.SEAM-8.60,z=-69.90)@rx(180),name="M8-cable-main")
    # Tool cup. The real race and alignment system stay assembled.
    tp=Part("QC-T","9120-011T-000-000",cut(disk(0.,20.6),cyl(8.4,6.,21.)),"成品",STEEL,"外购",
        "QC-11 标准工具盘。配合内部结构简化。ISO 安装面，M5 有效深 8。",.082)
    tp.drill(QC_HOLES,tap=5,face="-Z",depth=8.)
    tp.drill((0.,0.),25.,face="-Z",depth=5.)
    tp.drill((0.,-20.),3.,face="-Z",depth=5.)
    spacer=Part("M02","工具盘安装环",tube(27,13.,0,14.8),"7075-T6",CLOUD,"车铣",
                "两端面平行度 0.02。中心通孔 26 H7，供 M03 抽出后检修。M5 沉孔深须配合实测螺钉。")
    spacer.drill(QC_HOLES,5.5,face="-Z",cb=9.6,cd=6.55,
                 note="M5×16 内六角 12.9。装配端实测伸出 7.50 至 8.00，目标 7.75")
    spacer.drill((0.,-20.),3.,depth=5.5,note="铰至 H7，固定端配 m6。露出 3")
    spacer.drill(EARS,tap=3,face="-Z",depth=8.,note="有效牙 6")
    # A pull-out pilot retains radial location yet allows access through M02
    # once the tool paddle is removed. Check the delivered race cover for recess.
    pilot=Part("M03","可抽定位套",cut(join(cyl(12.995,0,14.72),cyl(12.495,14.72,17.0)),
        cyl(9.5,-.1,18)),"SUS304",STEEL,"车铣",
        "26 g6 导向段，25 g6 伸出端，外径以公差为准。装后核实不顶到原厂防尘盖。两 M2 供抽出。")
    pilot.drill([(-11.2,0.),(11.2,0.)],tap=2,face="-Z",depth=5.,note="检修拉拔孔，有效牙 4")
    pin=Part("QDP","定位圆柱销 Ø3×8",cyl(1.499,0,8),"钢",STEEL,"紧固件",
             "固定端 m6，配合端磨至 g6。装配端单边导入 0.3")
    for j,k in enumerate(["T1","T2"]):
        A.stage=str(j+8).zfill(2)
        A.put(tp,k,offset(y=s.COUPLER)@YP,k+"-QC")
        A.put(m8(False),k,offset(y=s.COUPLER)@YP,name=k+"-M8")
        A.put(plug,k,offset(y=s.SEAM+8.60,z=-69.90)@rx(180),name=k+"-M8-tail")
        a=A.put(spacer,k,offset(y=s.CARRIER)@YP,k+"-S")
        A.bolts(a,range(4),5,16,k+"-QC",limit=8.,note="实测旋入 7.50–8.00，按 ATI 规范锁固")
        A.put(pilot,k,offset(y=s.CARRIER)@YP,k+"-pilot")
        A.put(pin,k,offset(0.,s.COUPLER+5,-20.)@YP,k+"-D")
