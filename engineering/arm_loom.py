"""Overlay harness geometry at the identical pose and origin as A350-Station.step."""
from .geometry import *
from scipy.interpolate import CubicSpline
from OCP.gp import gp_Circ
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from .export import export_step,writecsv
from .assembly import carrying
from .loom_cad import bend_solid
from .station import build_station
from a350.dress import routes,apply
from a350.kinematics import ik_vertical
from a350 import spec as s
from blender.finish import COLORS
DEST=s.ROOT/'wiring'/'Cell'
def reversal(c,p,r,n):
    # Analytic circular legs, a tangent biarc approximation to the U returning on the cylinder.
    a=p[:n];u=p[n-1:2*n-1];b=p[2*n-2:]
    assert len(a)==len(b)==len(u)
    arc=lambda v:GC_MakeArcOfCircle(gp_Pnt(*v[0]),gp_Pnt(*v[n//2]),gp_Pnt(*v[-1])).Value()
    ca,cb=arc(a),arc(b)
    tan=[]
    for curve,t in [(ca,ca.LastParameter()),(cb,cb.FirstParameter())]:
        v=gp_Vec();curve.D1(t,gp_Pnt(),v);tan.append(v)
    unit=lambda v:v/np.linalg.norm(v)
    du=np.linalg.norm(u[1]-u[0])
    f=CubicSpline(np.arange(n),u,bc_type=tuple((1,unit(np.array(v.Coord()))*du) for v in tan))
    turns=[]
    # Each pair of arcs meets at a common tangent and reproduces both end
    # tangents. Keeps the exported STEP surfaces circular rather than deeply
    # segmented spline faces with ill-conditioned volume integration.
    for i in range(0,n-1,3):
        j=min(i+3,n-1)
        q0,q1=u[i],u[j]
        t0,t1=unit(f(i,1)),unit(f(j,1))
        chord=q1-q0
        s0=chord@(t0+t1)
        ds=(chord@chord)/(s0+np.sqrt(s0*s0+2*(1.-t0@t1)*(chord@chord)))
        mid=.5*(q0+q1+ds*(t0-t1))
        def segment(a,t):
            return GC_MakeArcOfCircle(gp_Pnt(*a),gp_Vec(*t),gp_Pnt(*mid)).Value()
        seg0=segment(q0,t0)
        seg1=segment(q1,-t1)
        seg1.Reverse()
        turns.extend([seg0,seg1])
    w=BRepBuilderAPI_MakeWire()
    for x in (ca,*turns,cb):
        w.Add(BRepBuilderAPI_MakeEdge(x).Edge())
    d=gp_Vec();ca.D1(ca.FirstParameter(),gp_Pnt(),d)
    e=gp_Circ(gp_Ax2(gp_Pnt(*a[0]),gp_Dir(d)),r)
    f=BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(e).Edge()).Wire()).Face()
    pipe=BRepOffsetAPI_MakePipe(w.Wire(),f);pipe.Build()
    if not pipe.IsDone() or not valid(pipe.Shape()):raise ValueError(c.name)
    return reduced(pipe.Shape())

def reference(route_fn=routes):
    F=carrying();q=ik_vertical(F["6"][:3,3])
    res=[];rows=[];ticks=[]
    for c in route_fn(q,F).values():
        P=apply(F[c.frame],c.p);r=c.radius
        if c.name in ('P1','P5'):
            sh=reversal(c,P,r,40)
        else:
            arc=[];last=P[0]
            for i in range(1,len(P)-1,10):
                a,b,v=P[i],P[i+5],P[i+9]
                arc.extend([(last,a),(a,b,v)])
                last=v
            arc.append((last,P[-1]))
            sh=reduced(bend_solid(arc,r))
        length=props(sh)[0]/(math.pi*r*r)
        if abs(length-c.length)>max(.45,.002*c.length):raise ValueError((c.name,length,c.length))
        rows.append([c.name,c.ends,c.frame,2*r,round(length,2),round(c.bend,2),
                     *np.round(P[0],3),*np.round(P[-1],3)])
        res.append((c.name,sh,COLORS[c.mat][0]))
        ticks.extend([c.name,j,*p.round(5)]for j,p in enumerate(P))
    return rows,res,ticks
def main():
    rows,res,ticks=reference()
    record=export_step(res,DEST/'A350-Dress.step')
    writecsv(DEST/'StepReadback.csv','file instances solids CAD_mm3 STEP_mm3 status'.split(),[record])
    writecsv(DEST/'Route.csv','id connection body OD_mm ref_mm R_mm_or_999 X0 Y0 Z0 X1 Y1 Z1'.split(),rows)
    writecsv(DEST/'Centreline.csv','line node X_mm Y_mm Z_mm'.split(),ticks)
    A=build_station()
    writecsv(DEST/'ToolTubes.csv','tube tool OD_mm exposed_mm minR_mm use'.split(),A.hoses)
    print('checked',record,flush=True)
if __name__=='__main__':main()
