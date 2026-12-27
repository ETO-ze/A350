"""Small exact-solid CAD vocabulary on Open CASCADE. Lengths in mm.

Shop parts are drawn in their own datum. No hidden global rotations or implicit
unit conversions. Positive drill direction is the outward normal of the entry
face. Threads use tap drill diameter. Flat-bottom effective drill depths exclude
the point. All screw heads are placed on the shoulder of the counterbore.
"""
from __future__ import annotations
from functools import lru_cache
from dataclasses import dataclass, field
import math
import numpy as np
from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Vec,gp_Trsf
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS,TopoDS_Compound
from OCP.TopAbs import TopAbs_SOLID,TopAbs_FACE,TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.BRep import BRep_Builder
from OCP.GC import GC_MakeArcOfCircle
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_MakeFace,BRepBuilderAPI_Transform)
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeBox,BRepPrimAPI_MakePrism,BRepPrimAPI_MakeCone
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Fuse,BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from a350.kinematics import offset,rx,ry,rz,transform

I=np.eye(4)
XP=transform(((0,0,1),(1,0,0),(0,1,0))) # u -> +Y, v -> +Z, n -> +X
YP=rx(90.)  # u -> +X, v -> +Z, n -> -Y
CLOUD="dce4ea"; WHITE="f6f7f5"; STEEL="8996a4"; GRAPHITE="303c49"; INK="162230"
BLACK="1a2029"; RUBBER="282d33"; ORANGE="ea6b3a"; BRASS="d5a55b"; GREEN="137963"
BLUE="28627a"; MINT="50cdb6"; ALU="a7b5c3"; EDGE="536579"; SAND="d9cdb9"
DENSITY={"6061-T6":2.70,"7075-T6":2.81,"POM-C":1.41,"PA12":1.02,"PETG":1.27,
         "SUS304":7.93,"C45":7.85,"FR4":1.86,"PMMA":1.19,"PC":1.20,
         "PU":1.19,"硅胶":1.18,"钢":7.85,"TPU":1.20,"木夹板":0.68,"ABS":1.06}
TAPS={2:1.6,2.5:2.05,3:2.5,4:3.3,5:4.2,6:5.0,8:6.8,10:8.5,12:10.2}
CLR={2:2.4,2.5:2.9,3:3.4,4:4.5,5:5.5,6:6.6,8:9.0,10:11.0,12:13.5}
HEAD={2:3.8,2.5:4.5,3:5.5,4:7,5:8.5,6:10,8:13,10:16,12:18}
SOCKET={2:1.5,2.5:2,3:2.5,4:3,5:4,6:5,8:6,10:8,12:10}

def xyz(u,v,z=0.):
    return (float(u),float(v),float(z))
def circle(r,n,phase=0,cx=0,cy=0):
    return [tuple(round(x,7) for x in (cx+r*math.cos(a),cy+r*math.sin(a)))
        for a in np.radians(phase+np.arange(n)*360/n)]
def pairs(x,y,cx=0,cy=0):
    return [(cx+a,cy+b) for a in (-x,x) for b in (-y,y)]
def loc(A):
    if not (np.allclose(A[:3,:3].T@A[:3,:3],np.eye(3),atol=1e-9) and abs(np.linalg.det(A[:3,:3])-1)<1e-8):
        raise ValueError("nonrigid transformation")
    t=gp_Trsf()
    t.SetValues(*A[:3,:].flatten())
    return t
def move(s,A):
    return s.Moved(TopLoc_Location(loc(A)))
def bake(s,A):
    return BRepBuilderAPI_Transform(s,loc(A),True).Shape()
def sub(s,kind=TopAbs_SOLID):
    ex=TopExp_Explorer(s,kind)
    while ex.More():
        yield ex.Current()
        ex.Next()
def group(parts):
    obj=TopoDS_Compound()
    mk=BRep_Builder()
    mk.MakeCompound(obj)
    for p in parts:mk.Add(obj,p)
    return obj
def bbox(s):
    b=Bnd_Box()
    BRepBndLib.AddOptimal_s(s,b,False,False)
    return np.asarray(b.Get()).reshape(2,3).round(7)
def props(s):
    g=GProp_GProps()
    BRepGProp.VolumeProperties_s(s,g)
    return float(g.Mass()),np.array(g.CentreOfMass().Coord())
def valid(s,single=True):
    n=len(list(sub(s)))
    return (n==1 if single else n>0) and BRepCheck_Analyzer(s).IsValid()
def op(alg,a,b):
    w=alg(a,b)
    if not w.IsDone():raise ValueError(str(alg))
    w.SimplifyResult(True,True)
    return w.Shape()
def cut(a,*tools):
    for b in tools:a=op(BRepAlgoAPI_Cut,a,b)
    return a
def join(a,*tools):
    for b in tools:a=op(BRepAlgoAPI_Fuse,a,b)
    return a
def cyl(r,z0,z1,x=0.,y=0.):
    if not (r>0 and z1>z0):raise ValueError((r,z0,z1))
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*xyz(x,y,z0)),gp_Dir(0,0,1)),r,z1-z0).Shape()
def tube(r,ri,z0,z1,x=0.,y=0.):
    return cut(cyl(r,z0,z1,x,y),cyl(ri,z0-1,z1+1,x,y))
def box(x0,x1,y0,y1,z0,z1):
    if not (x0<x1 and y0<y1 and z0<z1):raise ValueError((x0,x1,y0,y1,z0,z1))
    return BRepPrimAPI_MakeBox(gp_Pnt(x0,y0,z0),x1-x0,y1-y0,z1-z0).Shape()
def path(start,edges,z0,z1):
    """Each edge is (u,v) or (through_u,through_v,end_u,end_v) for an arc."""
    w=BRepBuilderAPI_MakeWire()
    def p(a):return gp_Pnt(*xyz(a[0],a[1],z0))
    last=start
    for e in list(edges)+[start]:
        end=e[-2:]
        if math.dist(last,end)<1e-7: continue
        if len(e)==2:
            cr=BRepBuilderAPI_MakeEdge(p(last),p(end))
        else:
            cr=BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(p(last),p(e[:2]),p(end)).Value())
        w.Add(cr.Edge())
        last=end
    f=BRepBuilderAPI_MakeFace(w.Wire()).Face()
    return BRepPrimAPI_MakePrism(f,gp_Vec(0,0,z1-z0)).Shape()
def rect(x0,x1,y0,y1,r,z0,z1):
    if r==0:return box(x0,x1,y0,y1,z0,z1)
    if x1-x0 < 2*r-1e-7 or y1-y0<2*r-1e-7:raise ValueError("radius exceeds half-span")
    t=r*(1-math.sqrt(.5))
    return path((x0+r,y0),[(x1-r,y0),(x1-t,y0+t,x1,y0+r),(x1,y1-r),
       (x1-t,y1-t,x1-r,y1),(x0+r,y1),(x0+t,y1-t,x0,y1-r),(x0,y0+r),
       (x0+t,y0+t,x0+r,y0)],z0,z1)
def plate(w,h,t,r=0,cx=0,cy=0,z=0):
    return rect(cx-w/2,cx+w/2,cy-h/2,cy+h/2,r,z,z+t)
def dogbone(r0,r1,span,t):
    """Convex tangent between two circular bosses along local X."""
    a=(r0-r1)/span; b=math.sqrt(1-a*a)
    return path((r0*a,-r0*b),[(span+r1*a,-r1*b),(span+r1,0,span+r1*a,r1*b),
            (r0*a,r0*b),(-r0,0,r0*a,-r0*b)],0,t)
def reduced(part):
    solids=list(sub(part))
    if len(solids)==1:return solids[0]
    return part

@dataclass
class Hole:
    p:tuple
    normal:tuple
    diameter:float
    depth:float
    tap:float=0
    cb:float=0
    cb_depth:float=0
    note:str=""
    through:bool=True
    def shape(self):
        n=np.array(self.normal);p=np.array(self.p)
        e=0.25 if self.through else 0
        axis=gp_Ax2(gp_Pnt(*(p+n*.25)),gp_Dir(*(-n)))
        obj=BRepPrimAPI_MakeCylinder(axis,self.diameter/2,self.depth+.25+e).Shape()
        if self.cb:
            if not (0<self.cb_depth<self.depth and self.cb>self.diameter):raise ValueError(self)
            obj=join(obj,BRepPrimAPI_MakeCylinder(axis,self.cb/2,self.cb_depth+.25).Shape())
        return obj

@dataclass
class Part:
    code:str
    desc:str
    raw:object
    material:str="6061-T6"
    color:str=CLOUD
    method:str="CNC"
    note:str=""
    weight:float|None=None     # kg, explicit for purchased equipment
    holes:list=field(default_factory=list)
    _solid:object=None
    _data:tuple|None=None
    def drill(self,xy,d=None,*,tap=0,face="+Z",start=None,depth=None,cb=0,cd=0,note="",through=None):
        # Face X coordinates in (Y,Z), Y in (X,Z), Z in (X,Y).
        axis="XYZ".index(face[-1]);sign=1 if face[0]=="+" else -1
        if not d:d=TAPS[tap]
        if isinstance(xy,tuple) and isinstance(xy[0],(float,int,np.number)):xy=[xy]
        if start is None or depth is None:
            b=bbox(self.raw)
            if start is None:start=b[1 if sign==1 else 0,axis]
            if through is None:through=depth is None
            if depth is None:depth=b[1,axis]-b[0,axis]
        if through is None:through=False
        for uv in xy:
            pos=list(uv);pos.insert(axis,float(start));n=[0,0,0];n[axis]=sign
            self.holes.append(Hole(tuple(pos),tuple(n),d,depth,tap,cb,cd,note,through))
        self._solid=self._data=None
        return self
    @property
    def solid(self):
        if self._solid is None:
            s=self.raw
            # Drill sequentially for reliable topology and immediate fault localization.
            for i,h in enumerate(self.holes):
                try:
                    s=cut(s,h.shape())
                except Exception as e:raise ValueError((self.code,i+1,h)) from e
            s=reduced(s)
            if not valid(s,self.method in ("CNC","FDM","SLS","切割","车铣","铣削")):
                raise ValueError(f"{self.code} invalid or split solid")
            self._solid=s
        return self._solid
    @property
    def data(self):
        if self._data is None:
            v,c=props(self.solid)
            if v<1e-5: raise ValueError(self.code)
            self._data=(v,c,bbox(self.solid),self.weight if self.weight is not None
                        else v*DENSITY[self.material]/1e6)
        return self._data
    @property
    def custom(self):
        return self.method in ("CNC","FDM","SLS","切割","车铣","铣削")

@dataclass
class Instance:
    name:str
    part:Part
    group:str
    T:np.ndarray
    stage:str=""
    def world(self,F):
        return F[self.group]@self.T

@lru_cache(None)
def socket(m,l):
    """ISO 4762 nominal head. Reduced thread shank for tap-drill representation."""
    r=SOCKET[m]/math.sqrt(3)
    pts=circle(r,6,30)
    sh=join(cyl(TAPS[m]/2-.025,-l,0),cyl(HEAD[m]/2,0,m))
    sh=cut(sh,path(pts[0],pts[1:],m*.45,m+1))
    return Part(f"SH{m:g}-{l:g}",f"M{m:g}×{l:g} 内六角圆柱头",sh,"钢",EDGE,"紧固件",
                "ISO 4762，螺纹段按底孔避让简化")
def axial(N):
    if N[2]:return I if N[2]>0 else rx(180)
    if N[0]:return ry(N[0]*90)
    return rx(-N[1]*90)

class Assembly:
    def __init__(self):
        self.items={}
        self.parts={}
        self.screws=[]
        self.stage="01"
    def put(self,p,g="0",T=I,name=""):
        if p.code in self.parts:
            p=self.parts[p.code]
        else:self.parts[p.code]=p
        name=name or p.code
        if name in self.items:raise ValueError(f"duplicate {name}")
        a=Instance(name,p,str(g),np.array(T),self.stage)
        self.items[name]=a
        return a
    def bolts(self,a,indices,m,l,receiver,grip=None,limit=None,note=""):
        """Mount from the recorded entry face. Grip excludes head and includes all spacers."""
        if isinstance(indices,int):indices=[indices]
        for i in indices:
            h=a.part.holes[i]
            if h.tap or h.diameter<m:raise ValueError((a.name,i,h))
            if (h.cb and h.cb<HEAD[m]+.15):raise ValueError("head clearance "+a.name)
            g=h.depth-h.cb_depth if grip is None else grip
            e=l-g
            if e<.6*m-1e-6 or (limit and e>limit+1e-6):raise ValueError((a.name,i,"engagement",e))
            S=a.T @ offset(*(np.array(h.p)-np.array(h.normal)*h.cb_depth)) @ axial(h.normal)
            name=f"{a.name}.{i+1:02}"
            b=self.put(socket(m,l),a.group,S,name)
            self.screws.append(dict(id=b.name,base=a.name,hole=i+1,target=receiver,part=b.part.code,
                                 m=m,length=l,grip=round(g,4),engagement=round(e,4),
                                 max_depth=limit or "",note=note))
        return a
