"""Fixed exits, outside the moving model. X,Y origin at J1, desk face Z=-86.
Returns only primitives so the Blender interpreter can use the same curves.
"""
from math import sin,cos,pi
BOLT=[(x,y)for x in (-370.,370.) for y in (-120.,0.,120.,240.,360.,420.)]
# Panel hole, body bore, inside diameter, outer lip
PASS={'P0':(-510.,-117.,42.,28.,49.),'D1':(-496.,-46.,16.,8.,20.),
      'D2':(-451.,-46.,16.,8.,20.),'V':(0.,556.,42.,29.,49.)}
LENGTHS={'P0':70.,'D1':27.,'D2':22.,'V1':50.,'V2':42.}
def tails(n=20):
    for name,x,y,z,od in [('P0',-424.,-117.,56.,23.),('D1',-424.,-46.,-47.,3.7),
                          ('D2',-424.,-46.,-60.,3.7),('V1',-6.5,496.,62.,6.3),('V2',6.5,496.,78.,6.3)]:
        a,b=PASS['V' if name[0]=='V' else name][:2]
        dx,dy=(0,1)if name[0]=='V'else(-1,0)
        a=x if dy else a
        R=LENGTHS[name]
        v=[(x,y,z)]
        for i in range(n+1):
            t=pi*.5*i/n
            v.append((a-dx*R*(1.-sin(t)),b-dy*R*(1.-sin(t)),z-R*(1.-cos(t))))
        v.append((a,b,-126.))
        yield name,od/2,v
