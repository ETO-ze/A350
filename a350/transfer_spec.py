"""W30-F underside drilling and split-guide plan, millimetres."""
import itertools,math
from .bench import PASS
# width, bolt half-pitch, clearance for grommet tail, stations, nominal cable OD
GROUPS={'P0':(68.,28.,22.5,[0],23.),'D':(41.,15.,9.,[0],3.7),'V':(68.,28.,22.5,[-6.5,6.5],6.3)}
COL={'P0':'af791f','D':'4f6681','V':'93405a'}
def family(k):return 'D'if k.startswith('D')else k
def spans():
    # Midpoints on the straight portions between the two elbows.
    for k,x0,x1,y1,z,ratio in [('V1',-6.5,390.,450.,-226.,.50),('V2',6.5,250.,410.,-174.,.58)]:
        x=x0+(x1-x0)*ratio;y=556.+(y1-556.)*ratio
        angle=math.atan2(y1-556.,x1-x0)-math.pi/2
        yield k,x,y,z,angle
def anchors():
    for k,(x,y,*_)in PASS.items():
        dx=GROUPS[family(k)][1]
        for j,(sx,sy)in enumerate(itertools.product((-1,1),repeat=2),1):
            yield 'H-'+k+'-'+str(j),(x+dx*sx,y+10*sy)
    for k,x,y,z,a in spans():
        for j,s in enumerate((-25,25),1):
            yield 'J-'+k+'-'+str(j),(x+s*math.cos(a),y+s*math.sin(a))
def machine(b):
    assert not any(h.tap for h in b.holes)
    b.drill([p for _,p in anchors()],tap=4,face='-Z',start=-98.,depth=8.,through=False,note='H / M4×0.7-6H 反面盲孔')
    return b
