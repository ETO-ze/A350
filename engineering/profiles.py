"""Exact, closed 1:1 XY profiles, with an independent DXF-to-solid comparison.

No CAM offsets or bend allowances. Never infer an outline from a projection
with hidden edges. Recover the line/arc topology from a mid-thickness cut.
"""
import math
from itertools import chain
import ezdxf
import numpy as np
from OCP.gp import gp_Ax2,gp_Pnt,gp_Pln,gp_Dir
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.GeomAbs import GeomAbs_CurveType as K
from .geometry import sub,cut,cyl,path,props,bbox,valid
from .projection import read_step,parts
from .export import OUT,writecsv

DIR=OUT/'Profiles'
SHEET=set('D05 K11 W02 W03 P03 P12 E21 E22'.split())
MILL=set('A12 A22 A33 A51 V06 R04'.split())
def section(s,z):
    sec=BRepAlgoAPI_Section(s,gp_Pln(gp_Pnt(0,0,z),gp_Dir(0,0,1)),False)
    sec.Build()
    if not sec.IsDone():raise ValueError('section')
    edges=[];full=[]
    for e in sub(sec.Shape(),TopAbs_EDGE):
        c=BRepAdaptor_Curve(TopoDS.Edge_s(e))
        u,v=c.FirstParameter(),c.LastParameter()
        a=tuple(c.Value(u).Coord()[:2]);b=tuple(c.Value(v).Coord()[:2])
        if c.GetType()==K.GeomAbs_Line:bulge=0.
        elif c.GetType()==K.GeomAbs_Circle:
            circ=c.Circle()
            ax=circ.Axis().Direction().Z()
            if abs(abs(ax)-1)>.000001:raise ValueError('nonparallel')
            if abs(v-u-math.tau)<1.e-7:
                full.append((circ.Location().Coord()[:2],circ.Radius()));continue
            bulge=math.tan((v-u)*ax/4)
        else:raise ValueError(c.GetType())
        edges.append((a,b,bulge))
    loops=[]
    while edges:
        first,end,q=edges.pop()
        pts=[(*first,q)]
        while math.dist(first,end)>1.e-5:
            for i,(u,v,b)in enumerate(edges):
                if math.dist(u,end)<1.e-5:break
                if math.dist(v,end)<1.e-5:u,v,b=v,u,-b;break
            else:raise ValueError(('open',first,end))
            pts.append((*u,b));end=v;edges.pop(i)
        loops.append(pts)
    return loops,full

def read_profile(dest,z0,z1):
    db=ezdxf.readfile(dest)
    if db.units!=ezdxf.units.MM or db.audit().errors:raise ValueError(dest)
    objs=[]
    for a in db.modelspace():
        if a.dxftype()=='CIRCLE':
            c=a.dxf.center;r=a.dxf.radius
            obj=cyl(r,z0,z1,c.x,c.y)
        elif a.dxftype()=='LWPOLYLINE':
            if not a.closed:raise ValueError('open DXF')
            pts=list(a.get_points('xyb'))
            vertices=[]
            for (x,y,b),(xx,yy,_)in zip(pts,pts[1:]+pts[:1]):
                if abs(b)<1.e-9:vertices.append((xx,yy))
                else:
                    vertices.append(((x+xx+(yy-y)*b)/2,(y+yy-(xx-x)*b)/2,xx,yy))
            if len(vertices[-1])==2:vertices.pop()
            obj=path(pts[0][:2],vertices,z0,z1)
        else:raise ValueError(a.dxftype())
        if not valid(obj):raise ValueError('invalid DXF contour')
        objs.append(obj)
    order=sorted(objs,key=lambda x:props(x)[0],reverse=True)
    return cut(*order),len(objs)
def job(f):
    k=f.stem
    s=read_step(f)
    z0,z1=bbox(s)[:,2]
    loops,full=section(s,(z0+z1)/2)
    target='Sheet' if k in SHEET else'Turn'
    dest=DIR/target/(k+'.dxf')
    dest.parent.mkdir(parents=True,exist_ok=True)
    db=ezdxf.new('R2010',units=ezdxf.units.MM)
    db.header['$MEASUREMENT']=1
    m=db.modelspace()
    for p in loops:m.add_lwpolyline(p,format='xyb',close=True)
    for p,r in full:m.add_circle(p,r)
    from ezdxf import zoom
    zoom.extents(m)
    db.saveas(dest)
    rebuilt,n=read_profile(dest,z0,z1)
    v=props(s)[0];vv=props(rebuilt)[0]
    missing=abs(props(cut(s,rebuilt))[0]);extra=abs(props(cut(rebuilt,s))[0])
    if max(missing,extra,abs(v-vv))>.001 or not valid(rebuilt):
        raise ValueError(('3D mismatch',k,v,vv,missing,extra))
    return [k,target,n,round(z0,4),round(z1-z0,4),round(v,6),round(vv,6),round(missing,6),round(extra,6),
            ' / '.join(str(round(2*r,4))for _,r in sorted(full,key=lambda r:-r[1])),'PASS']
def main():
    a=[]
    for f in parts():
        if f.stem in SHEET|MILL:
            r=job(f);print(*r);a.append(r)
    assert len(a)==len(SHEET|MILL)
    writecsv(DIR/'Readback.csv','part use contours Z0_mm thickness_mm STEP_mm3 DXF_mm3 missing_mm3 extra_mm3 circles_D_mm status'.split(),a)
if __name__=='__main__':main()
