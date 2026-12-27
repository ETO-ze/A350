"""Q1. Split plug carrier on the moving A62. Internal J6 frame (u,d,v).

The two axial leads remain test assumptions until receipt of the agreed SQ.
The customer-side bracket can be removed without opening a pressure wall.
"""
from .geometry import *
from . import utility
from a350 import wrist as w,spec as s
from .tooling import SIP_HOLES

BOLT=[(97.,-51.),(135.9,-51.)]
LUG=[(0.,-43.),(0.,-59.)]
SHADE='a41025'
R=6.95

def carrier():
    # Single sintered rib with R3 internal transitions. Full lands around both
    # screw pairs, no trapped volumes, no thread in printed material.
    plate0=rect(-5.35,5.,86.,92.,1.1,-63.,-39.)
    centre=path((3.,86.),[(27.,86.),(29.828427,87.171573,31.,90.),(31.,106.),
        (31.87868,108.12132,34.,109.),(87.,109.),(87.,115.),(29.,115.),
        (26.171573,113.828427,25.,111.),(25.,95.),(24.12132,92.87868,22.,92.),(3.,92.)],-58.,-44.)
    pair=rect(85.5,104.5,92.8,140.1,2.,-60.,-42.)
    pair=cut(pair,*[cyl(R,-61.,-41.,w.PLUG_U,x.plug_d)for x in w.LEADS])
    lo=cut(pair,box(95.,108.,90.,143.,-62.,-40.))
    hi=cut(pair,box(82.,95.,90.,143.,-62.,-40.))
    body=Part('Q61','双尾线随动座',join(plate0,centre,lo),'PA12',SHADE,'SLS',
        '后处理后配钻，开口朝 +u。仅夹持两只配合插头的直段。不可夹传感器软线。')
    body.drill(LUG,3.5,face='+Y',start=92.,depth=6.,through=True)
    body.drill(BOLT,3.5,face='+X',start=95.,depth=9.5,through=True)
    cap=Part('Q62','双尾线压盖',hi,'PA12',BRASS,'SLS','分缝面贴合限位，槽口倒钝，核实插拔空间后装入。')
    cap.drill(BOLT,3.5,face='+X',start=104.5,depth=9.5,through=True)
    pad=Part('Q63','M8 对接软衬半环',cut(tube(6.9,6.03,-8.8,8.8),box(-9.,.15,-8.,8.,-10.,10.)),
        'TPU',BLACK,'FDM','按直段实测直径配内衬。模型留隙未计压缩，厚度、硬度和防拔力由样件试装。')
    return body,cap,pad

def support(A):
    A.stage='06'
    # Additional through taps in the existing spine. Do not machine a second
    # A62. Q1 is a replacement, not an extra link in the datum stack.
    holder=A.items['A62']
    assert holder.part.code=='A62'
    part=A.parts.pop('A62')
    part.code='A62Q'
    part.desc='末轴动侧引线座 Q1'
    part.note+=' 增 2-M3 通螺纹，装 Q61。替代 A62。'
    A.parts[part.code]=part
    part.drill(LUG,tap=3,face='+Y',start=86.,depth=7.5,through=True,note='装 Q61')
    body,cap,pad=carrier()
    a=A.put(body,6)
    A.bolts(a,[0,1],3,12,'A62',limit=6.5,note='先装 Q61，后装主盘和模块。')
    b=A.put(cap,6)
    for j,lead in enumerate(w.LEADS):
        for k,ang in enumerate((0.,180.)):
            A.put(pad,6,offset(95.,lead.plug_d,-51.)@rz(ang),name='Q63-'+str(2*j+k+1))
    # Nominal M3 hex nut, 5.5 AF x 2.4 high. Do not use reduced shank for grip.
    hexagon=circle(5.5/math.sqrt(3),6,0.)
    nut=Part('QN3','M3 六角螺母',path(hexagon[0],hexagon[1:],0.,2.4),'钢',STEEL,'紧固件','对边 5.5，高 2.4。复核防松。')
    nut.drill((0.,0.),tap=3,face='-Z')
    for j,(d,v)in enumerate(BOLT):
        key='QN3-'+str(j+1)
        A.put(nut,6,offset(85.5,d,v)@ry(-90.),key)
        if not hasattr(A,'allowed_exit'):A.allowed_exit={}
        A.allowed_exit[key]=1.
        A.bolts(b,[j],3,22,key,grip=19.,limit=3.5,note='实配两片贴合，螺杆末端名义露 0.6，复查承压和防松。')
    A.stage='07'
    for lead in w.LEADS:
        part=Part('QS-'+lead.switch,'SQ 线端配对包络 '+lead.switch,
            cyl(w.PLUG_R,w.PLUG_LO,w.PLUG_HI,w.PLUG_U,lead.plug_d),'成品',GRAPHITE,'外购',
            '含成型护套的整对接头。直段、尾线长度、导线出口、轴向约束待认可。',.010)
        A.put(part,6)

def spaces():
    # Only the M01 envelope must stay out. These constraint solids may
    # overlap each other and the adjacent module / fitting by design.
    yield 'KA',box(-28.2,28.2,122.45,124.,-36.,-22.80)
    for key,a in [('3',-65.),('4',65.),('5',90.)]:
        yield 'K'+key,move(cyl(5.85,24.,40.),offset(y=s.SEAM-10.5)@ry(a))

def nominal(A,port=w.PORT5,side=0.,relieve=True):
    support(A)
    A.items['MC-5'].T=utility.radial(90.,25.,s.SEAM-port)
    if relieve:
        # Difference of two bounding volumes only. Never publish a production
        # STEP of this subtraction or machine the supplier's pressure body.
        h=A.items['M01']
        h.part.raw=cut(h.part.raw,*[move(i,np.linalg.inv(h.T))for _,i in spaces()])
        h.part._data=h.part._solid=None
    if side:
        for n in ['M8-cable-main','T1-M8-tail','T2-M8-tail','M8M','T1-M8','T2-M8']:
            a=A.items[n];a.T=offset(x=side)@a.T
    return A
