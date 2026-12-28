"""Point-in-solid witnesses for the D1 hose tangent to a coplanar pipe seam.
An empty intersection result from a general BRep boolean is insufficient here.
"""
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_SHELL,TopAbs_IN
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from .geometry import gp_Pnt,sub
from math import pi

def witness(k,tool,hose):
    # One point inside the 9.2 mm probe and the Ø4 AHLOCK solid at
    # each screw. The distance to each exterior is nominally 0.55 mm.
    xyz={'H-D1-1':(-506.95,-56.,-154.),'H-D1-2':(-506.95,-36.,-124.)}[k]
    p=gp_Pnt(*xyz)
    vertex=BRepBuilderAPI_MakeVertex(p).Shape()
    minimum=[]
    for shape in (tool,hose):
        if BRepClass3d_SolidClassifier(shape,p,1.e-7).State()!=TopAbs_IN:
            raise ValueError(('D1 probe/hose changed. Re-evaluate this witness',k))
        values=[]
        for shell in sub(shape,TopAbs_SHELL):
            d=BRepExtrema_DistShapeShape(shell,vertex)
            assert d.IsDone()
            values.append(float(d.Value()))
        minimum.append(min(values))
    r=.5
    assert min(minimum)>r+.049
    return [*xyz,*[round(a,7)for a in minimum],r,round(4.*pi*r**3/3.,8)]
