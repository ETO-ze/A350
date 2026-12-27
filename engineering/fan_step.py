"""Individual cold forms at K26, checked as routed volumes in the J6 frame."""
import math
import numpy as np
from OCP.gp import gp_Circ,gp_Pnt,gp_Ax2,gp_Dir
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeEdge
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from .fan_geometry import Form,fan,D,save
from .comb_step import spine
from .comb import rgb
from .wrist_parts import nominal,build_station,get,contacts,customer,T,RF,carrying,reference
from .geometry import move,valid,props,bbox
from .loom_cad import bend_solid
from .export import export_step,adaptive_volume
from a350 import flex

def solid(g):
    c=Form(g)
    p0,p1,p2,p3=[gp_Pnt(*p)for p in (g.anchor,g.points[0],g.points[-1],g.plug)]
    path=BRepBuilderAPI_MakeWire()
    for e in ((p0,p1),(spine(c),),(p2,p3)):
        path.Add(BRepBuilderAPI_MakeEdge(*e).Edge())
    ring=BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(p0,gp_Dir(1.,0.,0.)),g.dia/2)).Edge()
    face=BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(ring).Wire()).Face()
    obj=BRepOffsetAPI_MakePipe(path.Wire(),face)
    obj.Build()
    if not obj.IsDone():raise ValueError(g.name)
    result=obj.Shape()
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    gprop=GProp_GProps()
    BRepGProp.VolumeProperties_s(result,gprop,1.e-8)
    v=gprop.Mass()
    target=c.measure()*math.pi*(g.dia/2)**2
    assert valid(result)and abs(v/target-1.)<.000008,(g.name,v,target)
    return result
def local(side=0.,port5=10.5):
    out=[(k,solid(g),rgb(k))for k,g in fan.guides(side,port5).items()]
    for k in ('SL7','SL8'):
        p=fan.sensor(k,n=13);curves=[];last=p[0]
        for i in range(1,len(p)-1,13):
            a,b,c=p[i],p[i+6],p[i+12]
            curves.extend([(last,a),(a,b,c)])
            last=c
        curves.append((last,p[-1]))
        out.append(('Q'+k,bend_solid(curves,2.25),rgb(k)))
    return out
def forearm(rows):
    return [(name,move(x,T),c)for name,x,c in rows]
def replace(group,forms):
    return [r for r in group if r[0].startswith(('M8-cable-main','QS-'))]+forearm(forms)

def main():
    rows=local()
    print('wires',len(rows),flush=True)
    a=nominal(build_station())
    bodies=[(k,get(a,k))for k,t in a.items.items()if t.group in ('6','T1','T2','L','R')]
    bad=contacts(rows,bodies)
    print('rigid',bad,flush=True)
    assert not bad
    groups=customer(a)
    routed=forearm(rows)
    for k in ['Rack1','Rack2','Tail1']:
        bad=contacts(routed,groups[k])
        print(k,bad,flush=True)
        assert not bad
    # Use the same station coordinates as the original Dress assembly.
    d=[]
    _,prev,_=reference(flex.paths)
    F=carrying()
    add=[(k,move(v,F['6']),c) for k,v,c in rows]
    base=[(k,v,c)for k,v,c in prev if k not in ('P6','SL7','SL8','EM')and not k.startswith('AH')]
    assert len(base)==20 and len(add)==10
    export=lambda data,dest:d.append(export_step(data,dest,adaptive=True))
    export(add,D/'A350-P6.step')
    export(base+add,D/'A350-Q1C-Dress.step')
    group=replace(groups['Umbilical'],rows)
    assert len(group)==13
    export(group,RF/'Umbilical-C.step')
    save('FanIndex','assembly instance Xmin Ymin Zmin Xmax Ymax Zmax mm3',[
        ['Umbilical',key,*bbox(v).flatten().round(5),round(adaptive_volume(v),4)]for key,v,_ in group])
    save('FanStep','file instances solids CAD_mm3 STEP_mm3 status',d)
    print(d,flush=True)
if __name__=='__main__':main()
