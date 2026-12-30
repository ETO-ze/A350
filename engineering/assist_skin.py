"""Removable crimson surround with a mechanically retained clear PC window.

The standoffs, frame and lid are fixed in G1. A side cover for debris and
visibility only. It is open around the sides and is NOT a personnel guard.
"""
from math import sqrt
from .assist_model import (np, path, join, cut, rect, move, cyl, tube, rz, offset, XP, ZC, POSTS,
                           Part, GOLD, DARK, BRUSH, RED, outline_hex)
PLATE=[(-61.,-10.),(-41.,-35.),(-2.,-49.),(20.,-71.),(47.,-71.),(57.,-57.),
       (61.,-14.),(83.,7.),(90.,31.),(90.,56.),(97.,76.),(79.,105.),(50.,128.),(14.,136.),(-24.,133.),(-38.,83.),(-61.,44.)]
OPEN=[(13.,3.),(60.,3.),(71.,19.),(82.,74.),(68.,98.),(46.,116.),(12.,123.),
      (-14.,121.),(-22.,86.),(-13.,24.)]
WIDTH=9.6
HOLE=[(0,.45),(1,.55),(2,.48),(2,.92),(3,.85),(4,.83),(6,.45),(7,.78),(8,.51),(9,.45)]
TINT='658094'


def unit(p):return p/np.linalg.norm(p)


def around(v):
    p=np.array(v)
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        yield a,b,unit((b-a)[::-1]*[1.,-1.])


def ring():
    ans=[]
    e=list(around(OPEN))
    for i,t in HOLE:
        a,b,n=e[i]
        ans.append(tuple((a+(b-a)*t+n*4.8).round(6)))
    return ans


RING=ring()


def outline(pts,r,delta,z,h):
    """Corner of radius r on the reference polygon. Offset along its normals."""
    e=list(around(pts))
    points=[]
    for i,(a,b,n) in enumerate(e):
        x,y,v=e[i-1]
        direction=unit(v+n)
        rho=r if v[0]*n[1]-v[1]*n[0]>0 else -r
        centre=a-rho*direction/(direction@n)
        u=centre+(rho+delta)*v
        w=centre+(rho+delta)*n
        m=centre+(rho+delta)*direction
        assert np.linalg.norm(u-w)>.01
        points.extend([tuple(u),tuple(m)+tuple(w)])
    return path(points[0],points[1:],z,z+h)


def shroud(A):
    A.stage='F4s'
    # 56 mm between the shoulder cheek and the front frame.
    post=Part('S48-T','六方隔柱 10×56',join(outline_hex(10.,0.,56.),cyl(1.625,-8.,0.)),
              '7075-T6',DARK,'车铣','对边 10，内 M4 有效牙 11。背面外 M4×8，毛形按攻底避让。三件配长差 ≤0.03。')
    post.drill((0.,0.),tap=4,depth=13.)
    for i,(u,v) in enumerate(POSTS,1):
        A.put(post,1,offset(x=16.,y=u,z=ZC+v)@XP,'S48-T'+str(i))
    A.stage='L3s'
    rim=cut(outline(PLATE,7.,0.,0.,6.),outline(OPEN,8.,0.,-1.,8.))
    # Three inclined lightening slots, generous radii for end milling.
    for i in range(3):
        tool=rect(-9.5,9.5,-2.1,2.1,2.,-1.,7.)
        rim=cut(rim,move(tool,offset(x=-33.-i*1.4,y=-1.+i*9.5)@rz(-19.)))
    # Low vents keep the rod-side nut visible at full height clearance.
    for u in (13.,24.,35.,46.):
        rim=cut(rim,move(rect(-2.2,2.2,-13.,13.,2.1,-1.,7.),offset(x=u,y=-27.)@rz(-19.)))
    p=Part('S48-F','观察窗承框',rim,'6061-T6',RED,'CNC',
           '酒红色，遮蔽配合面。外周倒角 0.8，窗口倒钝 0.3。先装隔柱，窗片组件离机合装，最后接三个沉孔。')
    p.drill(POSTS,4.5,cb=8.6,cd=4.4,note='孔 03 位于观察窗下方')
    p.drill(RING,tap=3,note='金边与肩套')
    a=A.put(p,1,offset(x=72.,z=ZC)@XP)
    for i in range(3):A.bolts(a,i,4,10,'S48-T'+str(i+1),limit=11.)
    window=Part('S48-V','透明观察片',outline(OPEN,8.,WIDTH,0.,2.),'PC',TINT,'切割',
              '厚 2，平整切削，去锐边。圆孔内留伸缩量。肩套限压，不用螺钉挤压透片。')
    window.drill(RING,5.4)
    A.put(window,1,offset(x=78.,z=ZC)@XP)
    ring=Part('S48-G','香槟金压圈',cut(outline(OPEN,8.,WIDTH,0.,1.5),outline(OPEN,8.,0.,-1.,4.)),
              '6061-T6',GOLD,'切割','厚 1.5，倒钝。十个支点落在钢套上，不把薄片夹变形。')
    ring.drill(RING,3.5)
    sleeve=Part('S48-S','压圈限高套',tube(2.15,1.6,0.,2.2),'SUS304',BRUSH,'车铣',
                '按实测透片厚度配磨，留轴向游隙 0.10 至 0.25。十件等长差 0.02。')
    for i,(u,v) in enumerate(RING,1):
        A.put(sleeve,1,offset(x=78.,y=u,z=ZC+v)@XP,'S48-S%02d'%i)
    a=A.put(ring,1,offset(x=80.2,z=ZC)@XP)
    A.bolts(a,range(len(RING)),3,8,'S48-F',grip=3.7,limit=6.,note='每孔有一个限高套')
