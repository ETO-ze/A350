"""Illustrate T1 closure by cutting the placed STEP solids through y=0.
Polylines and filled regions are for the report. Full solid booleans in
final_capture, rather than the rounded section, govern the interference test.
"""
import numpy as np
from scipy.spatial.transform import Rotation
from a350.kinematics import transform
from .geometry import move
from .final_capture import geometry
from .final_model import path,verify,num,check,data,C6,B
from .final_coupling import map_pose,saved
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
from OCP.TopAbs import TopAbs_EDGE,TopAbs_IN
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from shapely.geometry import LineString,Polygon,box
from shapely.ops import polygonize,unary_union

def section(q):
    op=BRepAlgoAPI_Section(q,gp_Pln(gp_Pnt(0,0,0),gp_Dir(0,1,0)))
    check(op.IsDone(),'tool section')
    edges=[];it=TopExp_Explorer(op.Shape(),TopAbs_EDGE)
    while it.More():
        c=BRepAdaptor_Curve(TopoDS.Edge_s(it.Current()))
        n=2 if 'Line'in str(c.GetType())else 48
        pts=[c.Value(t)for t in np.linspace(c.FirstParameter(),c.LastParameter(),n)]
        edges.append(LineString([(round(p.X(),6),round(p.Z(),6))for p in pts]))
        it.Next()
    regions=[]
    for p in polygonize(unary_union(edges)):
        v=p.representative_point()
        if BRepClass3d_SolidClassifier(q,gp_Pnt(v.x,0.,v.y),1.e-6).State()==TopAbs_IN:
            regions.append(p)
    check(regions and all(q.is_valid for q in regions),'empty or invalid')
    return unary_union(regions)

def main():
    verify()
    s=path('T1');j=int(np.flatnonzero((s['events']=='close')&(s['state']==1))[-1])
    with np.load(saved('T1',C6))as f:u,w=map_pose(f,s,'T1',C6,'fine')
    goal=B['paths']['T1']['pick']['T1']
    station=s['wrist_mm'][j]-[0,0,B['tcp_mm']['T1']]-goal
    check(abs(s['yaw_deg'][j])<1.e-7 and np.max(abs(station-[0.,0.,-1.]))<1.e-7,'closure')
    shapes,src=geometry()
    field=[-14.3,-8.7,1.5,6.3]
    domain=box(*field)
    handle=section(shapes['PB3'])&domain
    cover=section(shapes['PB2L'])&domain
    cases=[]
    for k in [0,1]:
        M=transform(Rotation.from_rotvec(w[j]*k).as_matrix(),station+u[j]*k)
        finger=section(move(shapes['L'],M))&domain
        intersection=handle&finger
        check(bool(intersection.is_empty)==(not k),'interference')
        traces={}
        for key,p in [('PB3',handle),('PB2L',cover),('T12',finger),('overlap',intersection)]:
            if p.is_empty:traces[key]=[];continue
            polys=[p]if isinstance(p,Polygon)else list(p.geoms)
            check(all(poly.is_valid and not len(poly.interiors)for poly in polys),'section polygons',key)
            traces[key]=[[[round(x,6),round(y,6)]for x,y in poly.exterior.coords]for poly in polys]
        cases.append(dict(free=bool(k),translation_mm=u[j]*k,section_gap_mm=num(handle.distance(finger)),
            common_area_mm2=num(intersection.area),traces=traces))
    check(abs(cases[0]['section_gap_mm']-.65)<.0001 and cases[1]['common_area_mm2']>0.,'gap')
    data('Grip/Sections.json',dict(field_xz_mm=field,plane_y_mm=0,stage='T1/close',tick=j,sections=cases,
          method='Clipped T12 left and PB3/PB2L at y=0. Analytic STEP section, rounded arcs for illustration. No reaction forces. Refer to SolidCapture.csv for volumetric overlap.',sources=src))
    print('left closure gap',cases[0]['section_gap_mm'],'free section area',cases[1]['common_area_mm2'])
if __name__=='__main__':main()
