"""Independent bench overlay of the actual curved entries through K26.
Coordinates are J6. The optional split bushing is for isolated trials only.
"""
import numpy as np
import math
from scipy.interpolate import CubicHermiteSpline
from . import wrist_throat as ring
from .comb_step import (BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeEdge,
    BRepOffsetAPI_MakePipe,gp_Circ,gp_Ax2,gp_Dir,gp_Pnt,rgb,spine)
from OCP.gp import gp_Ax1
from OCP.BRepPrimAPI import BRepPrimAPI_MakeRevol
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
from .export import adaptive_volume,export_step,writecsv
from .geometry import cut,box,valid,bbox,move
from a350.kinematics import offset,rx
from .q1_trial import setup,common,D
from .fan_step import local
from a350.vision import write

class Intake:
    def __init__(self,k,h=3.):
        self.key=k
        x=ring.grid(h)
        self.cs=CubicHermiteSpline(x-x[0],ring.point(k,x),ring.point(k,x,1))
        self.end=self.cs.x[-1]
        self.pos=lambda t,n=0:self.cs(np.atleast_1d(t),n)
        s=np.linspace(0.,self.end,2501)
        self.delta=float(ring.norm(self.cs(s)-ring.point(k,s+x[0])).max())
        assert self.delta<.00001
    def solid(self):
        p=self.cs(0.);v=self.cs(0.,1)
        rail=BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(spine(self)).Edge()).Wire()
        radius=ring.A[self.key][2]/2.
        profile=gp_Circ(gp_Ax2(gp_Pnt(*p),gp_Dir(*v)),radius)
        disc=BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(profile).Edge()).Wire()).Face()
        obj=BRepOffsetAPI_MakePipe(rail,disc)
        obj.Build()
        assert obj.IsDone()
        sh=obj.Shape()
        length=ring.lengths(self.key,ring.stations())[-1]
        V=length*math.pi*radius**2
        err=abs(adaptive_volume(sh)/V-1.)
        assert valid(sh)and err<1.e-5,(self.key,err)
        return sh,float(err)
# Turning profile in (axial, radial), +d half after a 0.30 central slit.
# R9.10 bore and short chamfer at both entries. Outer flanges fit round
# the narrow sides of the sample. No retainer, lead clamp or pressure role.
TURN=[(-7.20,9.45),(-6.85,9.10),(6.85,9.10),(7.20,9.45),
      (7.20,10.42),(7.02,10.60),(5.80,10.60),(5.80,9.78),
      (-5.80,9.78),(-5.80,10.60),(-7.02,10.60),(-7.20,10.42)]
def half():
    poly=BRepBuilderAPI_MakePolygon()
    for u,r in TURN:poly.Add(gp_Pnt(u,r,0.))
    poly.Close()
    face=BRepBuilderAPI_MakeFace(poly.Wire()).Face()
    sh=BRepPrimAPI_MakeRevol(face,gp_Ax1(gp_Pnt(),gp_Dir(1.,0.,0.)),math.tau,True).Shape()
    # Keep the upper half including the lips. The opposite half rotates about u.
    up=cut(sh,box(-12.,12.,-14.,.15,-14.,14.))
    assert valid(up)
    a,b=bbox(up)
    assert np.allclose([a[0],b[0],a[1],b[1]],[-7.2,7.2,.15,10.6],atol=.001)
    return up
def vs(a,b):
    return all(np.minimum(bbox(a)[1],bbox(b)[1])-np.maximum(bbox(a)[0],bbox(b)[0])>.00001)
def checked(parts,bush):
    existing={k:v[0] for k,v in parts.items()if k not in ('K26-test','K26','K26.01','K26.02')}
    count=0;records=[]
    for name,shape,length in [('L26-inner',bush[0],28.),('K26-test',parts['K26-test'][0],25.),
          ('L26-outer',bush[1],28.),('K26',parts['K26'][0],26.)]:
        n=0
        for dy in np.r_[np.arange(length,1.,-1.),np.linspace(1.,0.,11)]:
            moved=move(shape,offset(y=dy))
            for k,b in existing.items():
                if not vs(moved,b):continue
                n+=1
                vol=common(moved,b)
                assert vol<.001,(name,k,dy,vol)
        records.append([name,'+d',length,n,0])
        existing[name]=shape;count+=n
    for k,v in parts.items():
        if k.startswith('K26.'):
            for o in bush:
                if vs(v[0],o):
                    assert common(v[0],o)<.001
    writecsv(D/'L26Trial.csv','part from mm boolean_pairs interference'.split(),records)
    return count

def main():
    refs=setup()
    items=[(k,*v)for k,v in refs.items()if k!='K26-test']
    zz=half()
    lens=[move(zz,offset(y=97.,z=-89.)@rx(a))for a in [180.,0.]]
    trial_count=checked(refs,lens)
    dims=[(f'L26-{i+1}',x,'E4B763')for i,x in enumerate(lens)]
    reports=[]
    reports.append(export_step([('L26-trial',zz,'E4B763')],D/'L26-Trial.step',adaptive=True))
    records=[]
    for k in ring.A:
        a=Intake(k)
        sh,err=a.solid()
        # The last 205 mm of P5 is stationary in J6, not the whole P5 span.
        records.append([k,round(a.delta,10),round(err*1e6,4)])
        items.append(('P5-'+k,sh,rgb(k)))
        print(records[-1],flush=True)
    items+=local()
    assert len(items)==39
    # Bore check is analytic incl. the full round jacket. Check the outward
    # flexible leads against the optional lips independently as swept solids.
    for k,sh,c in items[-10:]:
        for i,v in enumerate(lens):
            if vs(sh,v):assert common(sh,v)<.001,(k,i)
    reports.append(export_step(items+dims,D/'K26-Curved.step',adaptive=True))
    writecsv(D/'K26Volume.csv','tag sample_error_mm volume_delta_ppm'.split(),records)
    writecsv(D/'K26Step.csv','name instances solids CAD_mm3 STEP_mm3 status'.split(),reports)
    writecsv(D/'L26Turn.csv',['U_mm','R_mm'],TURN)
    x=7.2;low=89.-8.4
    j=9.1-8.4-(low-math.sqrt(low*low-x*x))
    assert j>.37
    write(D/'L26.json',dict(scope='Trial only, no production release. Nominal concentric half-shells on 11.2 wide clamp. No contact stress, axial drift, creep, retention, wear or tolerance verification. SITE-WIRE loose trial allowance only.',
        sample_count=2,axial_nominal_play_mm=.4,radial_nominal_play_mm=.12,
        centred_bundle_radial_clearance_mm=round(j,5),half_mm3=round(adaptive_volume(zz),4),
        test_paths=4,interference_pairs_checked=trial_count,material='POM-C trial, turn then slit, edges smooth'))
    print(reports)
if __name__=='__main__':main()
