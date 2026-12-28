"""Flip99 common open frame. The two machined plates are identical and reversible.

Cutting files start at lower left of the blank. Installed models use the PCB SW
corner. Positive Z points up through the component side, even when turned over.
"""
import math
from functools import lru_cache
from pathlib import Path
import ezdxf
import numpy as np
from shapely.geometry import Polygon, Point, LineString
from shapely.affinity import translate
from shapely.ops import unary_union
from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere, BRepPrimAPI_MakeCone
from OCP.gp import gp_Pnt
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from .geometry import (circle,offset,rx,ry,rz,path,bbox,move,bake,tube,cyl,box,props,cut,join,valid,reduced,rect)
from .export import export_step,writecsv
from .flip_cam import HOLES,C,CORNERS,F,LABELS,data

CUT = F/'Frame'
ASSY = F/'Assembly'
FLAT = 69.     # half width
OFFSET = FLAT-C
OUT_R = 10.
HALF = 55.     # clear square between straight inside edges
EAR = 3.4
IN_R = 2.5
THICK = 3.
DIA = 3.6
PITCH = 91.8
FEET = [(C+60*np.sign(x-C), C+60*np.sign(y-C)) for x,y in HOLES]
RED, GOLD, DARK, STEEL, PA = '981F34','C09443','222831','B6BEC2','EEE6CD'
HEX = 5.50
MAXR = HEX/math.sqrt(3)
BOT = -12.5
TOP = 27.1
FOOT = 5.1
FF = 12.
MF = 25.
ROLES=('Frame','Screw','Leg','Washer','Foot')


def turn(p):
    return -p[1],p[0]


def rings(inside):
    """Lists of tangent points, bulge for the edge that follows, about the blank centre."""
    if inside:
        t=IN_R*math.tan(math.radians(67.5))
        b=math.tan(math.radians(33.75))
        u=t/math.sqrt(2)
        edge=HALF-math.sqrt(2)*EAR
        j,k = PITCH/2+EAR/math.sqrt(2),PITCH/2-EAR/math.sqrt(2)
        one=[((HALF,edge-t),b),((HALF-u,edge-u),0.),((j,k),-1.),
             ((k,j),0.),((edge-u,HALF-u),b),((edge-t,HALF),0.)]
    else:
        one=[((FLAT,FLAT-OUT_R),math.tan(math.pi/8)),((FLAT-OUT_R,FLAT),0.)]
    seq=[]
    for _ in range(4):
        seq.extend(one)
        one=[(turn(p),b) for p,b in one]
    return seq


def segments(seq):
    for (p,b),(q,_) in zip(seq,seq[1:] + seq[:1]):
        if not b:
            yield p,q,None,0.,0.
            continue
        dx,dy=q[0]-p[0],q[1]-p[1]
        a=(1-b*b)/(4*b)
        mid=((q[0]+p[0])/2-dy*a,(q[1]+p[1])/2+dx*a)
        r=math.dist(mid,p)
        angle=4*math.atan(b)
        yield p,q,mid,r,angle


def at(p,c,r,rot):
    phi = math.atan2(p[1]-c[1],p[0]-c[0])+rot
    return c[0]+r*math.cos(phi),c[1]+r*math.sin(phi)


def path2(seq):
    res=[]
    for p,_,mid,r,a in segments(seq):
        if not mid:
            res.append(p)
            continue
        m=math.ceil(abs(a)/.008)
        res.extend(at(p,mid,r,a*i/m) for i in range(m))
    return res


def path3(seq,lo,hi):
    nodes=[]
    for p,q,mid,r,a in segments(seq):
        nodes.append((*at(p,mid,r,a/2),*q) if mid else q)
    return path(seq[0][0],nodes,lo,hi)


def footprint(delta=C, drill=True):
    shape = Polygon(path2(rings(False)),[path2(rings(True))])
    assert shape.is_valid
    shape = translate(shape,delta,delta)
    if drill:
        for x,y in HOLES:
            shape=shape.difference(Point(x+delta-C,y+delta-C).buffer(DIA/2,quad_segs=100))
    return shape


@lru_cache(None)
def rim():
    p = cut(path3(rings(False),0.,THICK),path3(rings(True),-1.,THICK+1.))
    for x,y in HOLES:
        p = cut(p,cyl(DIA/2,-1,THICK+1,x-C,y-C))
    p=reduced(p)
    assert valid(p)
    return move(p,offset(C,C,0))


def dxf():
    f=CUT/'F99-01.dxf'
    d=ezdxf.new('R2010',units=4)
    space=d.modelspace()
    for inner in (False,True):
        nodes=[(x+FLAT,y+FLAT,b) for (x,y),b in rings(inner)]
        space.add_lwpolyline(nodes,format='xyb',close=True)
    for x,y in HOLES:
        space.add_circle((x+OFFSET,y+OFFSET),DIA/2)
    d.header['$INSUNITS']=4
    d.header['$MEASUREMENT']=1
    d.saveas(f)
    doc=ezdxf.readfile(f)
    assert not doc.audit().has_errors and doc.units==4
    model=doc.modelspace()
    assert len(model)==6
    curves=list(model.query('LWPOLYLINE'))
    assert len(curves)==2 and all(l.closed for l in curves)
    centers=[]
    contours=[]
    rad=[]
    for l in curves:
        seq=[((float(x),float(y)),float(b))for x,y,b in l.get_points('xyb')]
        rad.extend(round(ent.dxf.radius,6) for ent in l.virtual_entities() if ent.dxftype()=='ARC')
        contours.append(path2(seq))
    assert sorted(rad)==[IN_R]*8+[EAR]*4+[OUT_R]*4,rad
    s = Polygon(contours[0],[contours[1]])
    for c in model.query('CIRCLE'):
        x,y,z=c.dxf.center
        assert z==0 and c.dxf.radius==DIA/2
        centers.append((x,y))
        s=s.difference(Point(x,y).buffer(c.dxf.radius,quad_segs=100))
    assert len(centers)==4 and all(min(math.dist((x+OFFSET,y+OFFSET),p)for p in centers)<.00001 for x,y in HOLES)
    assert s.is_valid and len(s.interiors)==5
    assert s.hausdorff_distance(footprint(FLAT))<.00001
    vol=props(rim())[0]
    assert abs(s.area*THICK-vol)<.04, (s.area*THICK,vol)
    lands=[Point(p).distance(s.interiors[0])-DIA/2 for p in centers]
    assert abs(min(lands)-1.60)<.0001
    for x,y in FEET:
        circle2=Point(x+OFFSET,y+OFFSET).buffer(5.6,quad_segs=128)
        assert s.contains(circle2) and s.boundary.distance(circle2)>1.
    return dict(width_mm=138.,radii_mm=sorted(rad),holes=4,clearance_mm=DIA,ligament_min_mm=round(min(lands),4),
                dxf_area_mm2=round(s.area,4),step_mm3=round(vol,4),mass_g_at_2700=round(vol*.0027,3))


def shank():
    # Ø5.70 and 1.65 are limiting dimensions. A conical crown replaces the exact button profile.
    head=join(cyl(2.85,0,.4),move(BRepPrimAPI_MakeCone(2.85,1.73,1.25).Shape(),offset(z=.4)))
    outline=circle(2/math.sqrt(3),6,30)
    head=cut(head,path(outline[0],outline[1:],.61,2.0))
    return join(head,cyl(1.49,-8.,0.))


def bumper():
    # Analytic spherical cap through the two extrema of the nominal envelope.
    r=(5.6**2+FOOT**2)/(2*FOOT)
    sphere=BRepPrimAPI_MakeSphere(gp_Pnt(0.,0.,FOOT-r),r).Shape()
    return BRepAlgoAPI_Common(sphere,box(-6.,6.,-6.,6.,0.,6.)).Shape()


def standoff(side):
    pts=circle(MAXR,6,30)
    if side=='Bottom':
        return cut(path(pts[0],pts[1:],BOT,-.5),cyl(1.50,BOT-1.,0.))
    core=cut(path(pts[0],pts[1:],2.1,TOP),cyl(1.50,TOP-7,TOP+1))
    return join(core,cyl(1.49,2.1-6,2.1))


@lru_cache(None)
def components(mode='Both'):
    # Reduced nominal shank Ø2.98 for the threaded overlap representation in STEP.
    assert mode in ('Both','Low')
    output={}
    def add(key,part,color):
        assert key not in output and valid(part),key
        output[key]=(part,color)
    screw,foot = shank(),bumper()
    for side in ('Bottom','Top'):
        k=side[0]
        j=1 if side=='Top' else -1
        plate_z = TOP if j==1 else BOT-THICK
        face = TOP+THICK if j==1 else BOT-THICK
        inv=rx(0 if j==1 else 180)
        shaft=standoff(side)
        low=side=='Top' and mode=='Low'
        if not low:
            add(k+'-Frame',move(rim(),offset(z=plate_z)),RED)
        for code,(x,y),(u,v) in zip(CORNERS,HOLES,FEET):
            add(f'{k}-Washer-{code}',tube(3.,1.6,1.6,2.1,x,y) if j==1 else tube(3.,1.6,-.5,0.,x,y),PA)
            add(f'{k}-Screw-{code}',move(screw,offset(x,y,2.1 if low else face) @ inv),STEEL)
            if low:
                continue
            add(f'{k}-Leg-{code}',move(shaft,offset(x,y)),STEEL if j==1 else GOLD)
            add(f'{k}-Foot-{code}',move(foot,offset(u,v,face) @ inv),DARK)
    assert len(output)==(34 if mode=='Both' else 25)
    return output


def tabs():
    CUT.mkdir(parents=True,exist_ok=True)
    stats=dxf()
    export_step([('F99-01',move(rim(),offset(OFFSET,OFFSET,0.)),RED)],CUT/'F99-01.step')
    rows=[]
    for hole,(x,y),(u,v) in zip(CORNERS,HOLES,FEET):
        rows.append([hole,round(x+OFFSET,1),round(y+OFFSET,1),DIA,round(u+OFFSET,1),round(v+OFFSET,1),11.2])
    writecsv(CUT/'Stations.csv',['角位','孔心X','孔心Y','通孔直径','外面脚垫X','外面脚垫Y','名义脚垫直径'],rows)
    return stats


if __name__=='__main__':
    print(tabs())
    for mode in ('Low','Both'):
        print(mode,len(components(mode)))
