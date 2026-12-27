"""Overlay of the twenty-two P0 cold lines, independently of the sleeve."""
import math
import numpy as np
from OCP.gp import gp_Circ,gp_Pnt,gp_Ax2,gp_Dir
from OCP.Geom import Geom_BSplineCurve
from OCP.TColgp import TColgp_Array1OfPnt
from OCP.TColStd import TColStd_Array1OfReal,TColStd_Array1OfInteger
from OCP.GC import GC_MakeArcOfCircle
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeEdge
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from .comb import read_runs,rgb,D,save
from .export import export_step
from .geometry import props,valid

def polygon(values,kind):
    a=kind(1,len(values))
    for i,x in enumerate(values,1):a.SetValue(i,x)
    return a
def spine(t):
    ctrl=[]
    x=t.cs.x
    p=t.pos(x);v=t.pos(x,1)
    for i,h in enumerate(np.diff(x)):
        ctrl.extend([p[i],p[i]+h/3*v[i],p[i+1]-h/3*v[i+1]])
    ctrl.append(p[-1])
    curve=Geom_BSplineCurve(polygon([gp_Pnt(*r)for r in ctrl],TColgp_Array1OfPnt),
            polygon(x,TColStd_Array1OfReal),polygon([4]+[3]*(len(x)-2)+[4],TColStd_Array1OfInteger),3)
    for s in np.linspace(0,t.end,201):
        assert np.max(abs(np.array(curve.Value(s).Coord())-t.pos(s)[0]))<1.e-6
    return curve
def sweep(t):
    r=70.-t.u
    y=-117.+t.v
    p0=gp_Pnt(-510.+t.u,y,-126.)
    p1=gp_Pnt(-510.+t.u,y,-14.)
    pm=gp_Pnt(-440.-r/math.sqrt(2),y,-14.+r/math.sqrt(2))
    p2=gp_Pnt(-440.,y,-14.+r)
    p3=gp_Pnt(*t.pos(0.)[0])
    path=BRepBuilderAPI_MakeWire()
    for e in ((p0,p1),(GC_MakeArcOfCircle(p1,pm,p2).Value(),),(p2,p3),(spine(t),)):
        path.Add(BRepBuilderAPI_MakeEdge(*e).Edge())
    ring=BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(p0,gp_Dir(0.,0.,1.)),t.diam/2)).Edge()
    face=BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(ring).Wire()).Face()
    obj=BRepOffsetAPI_MakePipe(path.Wire(),face)
    obj.Build()
    if not obj.IsDone():raise ValueError(t.name)
    result=obj.Shape()
    v=props(result)[0]
    target=(t.tail+t.length())*math.pi*(t.diam/2)**2
    assert valid(result)and abs(v/target-1.)<.0005,(t.name,v,target)
    return result,v,target
def main():
    out=[];rows=[]
    for k,t in read_runs().items():
        o,v,V=sweep(t)
        out.append((k,o,rgb(k)))
        rows.append([k,round(v,5),round(V,5),round(1.e6*(v/V-1.),3)])
        print(rows[-1],flush=True)
    d=export_step(out,D/'A350-P0.step')
    save('CombStep','file instances solids CAD_mm3 STEP_mm3 status',[d])
    save('CombVolume','组号 CAD_mm3 线长乘面积_mm3 差值_ppm',rows)
    print(d)
if __name__=='__main__':main()
