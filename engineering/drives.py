"""Self-authored interface solids. Supplier CAD used for hole inspection only.

The fixed side is referred to z=0. Output face extends in local +z.
The separated spigot/rotor models show the correct port and bolt interfaces,
not any particular internal bearing or gear geometry.
"""
from .geometry import *
from a350 import spec as s

@lru_cache(None)
def servo(code):
    kg=s.MOTOR_KG[s.MODELS.index(code)]
    note="接口简化体。按原厂版本和到货样件复核止口、插座、有效螺纹与转向"
    def body(sh):
        return Part(code+"-S",code+" 定子",sh,"成品",GRAPHITE,"外购",note,kg*.90)
    def output(sh):
        return Part(code+"-R",code+" 输出盘",sh,"成品",ALU,"随件",note,kg*.10)
    if code=="RS00":
        raw=join(cyl(28.5,-51.1,-48),cyl(27.6,-48,-42),cyl(28.5,-42,-18),
                 cyl(28.3,-18,-16),cyl(28.5,-16,0))
        raw=cut(raw,cyl(18,-5.5,1),box(-29,29,-7.6,7.6,-48,-41.9))
        stator=body(raw).drill(circle(25,6),tap=3,depth=5)
        stator.drill(circle(19,4,45),tap=3,face="-Z",depth=4)
        stator.drill([(25*math.cos(a),25*math.sin(a)) for a in np.radians([15,195])],3,depth=5)
        rotor=output(cyl(17.5,-5.35,1.)).drill(circle(13.5,6,30),tap=3,depth=5)
        rotor.drill((0.,0.),9.5,depth=3.5)
    elif code in ("RS03","RS06"):
        big=code=="RS03"
        radius,h,b,cap,rim,hole,stud,depth,lip,hub,ext,pcd,deg=(
           (44.9,39.5,54.1,39.75,49.,4,4.3,8.,35.,23.,2.5,30.36,0)
           if big else (41.,33.,49.,35.,41.,3,3.,8.5,26.,18.5,1.5,24.,30))
        raw=join(cyl(radius,-h,0),cyl(cap,-b,-h),cyl(lip,0,ext),*[
                    cyl(stud,-h,0,x,y) for x,y in circle(rim,8,22.5)])
        raw=cut(raw,cyl(hub+.35,-6.5,ext+.1))
        if big:
            raw=join(raw,box(-7,7,-51,-43,-38.5,-1.5))
            raw=cut(raw,box(-42,-38.22,-13,11,-55,-46))
        else:raw=cut(raw,box(-7.2,7.2,33.05,38,-42,-36))
        stator=body(raw).drill(circle(rim,8,22.5),tap=hole,start=0,depth=depth)
        rotor=output(cyl(hub,-6.4,ext)).drill(circle(pcd/2,6,deg),tap=4,depth=6)
        rotor.drill(circle(pcd/2,3,30 if big else 0),4.02,depth=7 if big else 4)
        rotor.drill((0.,0.),20.2 if big else 14.,depth=3.5)
    elif code=="RS05":
        raw=join(cyl(23,-44,-39),cyl(22.5,-39,-5),cyl(23,-5,0))
        raw=cut(raw,cyl(15.8,-6,1),box(-24,-18,-7,7,-41.4,-33.66))
        stator=body(raw).drill(circle(19.25,4,37),tap=3,face="-Z",depth=10)
        stator.drill(circle(20.75,8,22.5),tap=3,depth=7)
        rotor=output(join(cyl(15,-5.9,0),*[cyl(2,0,3.3,x,y) for x,y in circle(9.5,3,30)]))
        rotor.drill(circle(12,6),tap=4,start=0,depth=3.5)
        rotor.drill((0.,0.),8,start=0,depth=1)
    else:raise ValueError(code)
    return stator,rotor

def motors(A):
    Y=rx(-90)
    for n,prior,post,stage in [
        (1,offset(z=80)@rz(-90),offset(z=80),"01"),
        (2,offset(x=6,z=s.SHOULDER_Z)@XP,offset(x=6)@XP,"02"),
        (3,offset(x=26,y=s.ARM)@XP,offset(x=26)@XP,"03"),
        (4,offset(y=104.1)@Y@rz(90),offset(y=104.1)@Y,"04"),
        (5,offset(x=25.1,y=s.FORE)@XP,offset(x=25.1)@XP,"05"),
        (6,offset(y=s.FACE)@Y,offset(y=s.FACE)@Y,"06")]:
        A.stage=stage
        stator,rotor=servo(s.MODELS[n-1])
        A.put(stator,n-1,prior,f"J{n}S")
        A.put(rotor,n,post,f"J{n}R")

def bearing(A):
    o=Part("RU85-O","RU85UUCC0 外圈",tube(60,43.,0,15),"成品",STEEL,"外购",
           "THK，外圈沉孔朝上。高度 15，内外圈成套",.56)
    o.drill(circle(52.5,8),5.5,cb=9.5,cd=5.4)
    a=A.put(o,0,offset(z=92))
    A.bolts(a,range(8),5,20,"B03",limit=12)
    i=Part("RU85-I","RU85UUCC0 内圈",tube(42.4,27.5,0,15),"成品",STEEL,"随件",
           "随外圈，内圈 8-M5 通",.45).drill(circle(32.5,8),tap=5)
    A.put(i,1,offset(z=92))
