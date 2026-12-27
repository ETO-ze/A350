"""R1 handle finish, same local tool path on P02 (Z0) and PB3 (Z7.4).

A 90 degree included-angle cutter approaches from each X side, with the
theoretical tip stopping in the existing window at X=±6.25. The cone ends
keep the cut entirely within the straight section of the bearing ledge.
"""
from .geometry import *
WIDTH=.45
END=5.95
TIP=6.7-WIDTH

def cutter(z):
    a=TIP;r=1.2
    body=move(path((a,z),[(a+r,z+r),(a+r,z-r)],-END,END),YP)
    tips=[BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(a,y,z),gp_Dir(1,0,0)),0.,r,r).Shape()
          for y in (-END,END)]
    return join(body,*tips)

def finish(blank,z):
    c=cutter(z)
    result=cut(blank,c,move(c,rz(180)))
    expected=2*(END*WIDTH**2+math.pi*WIDTH**3/6.)
    delta=props(blank)[0]-props(result)[0]
    if abs(delta-expected)>1.e-5 or not valid(result,True):
        raise ValueError(('R1 finish',z,delta,expected))
    return result
