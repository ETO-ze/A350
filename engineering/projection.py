"""Draw the distributed STEP files, not simplified stand-ins.

+Z viewed from the top, -Y from the front, +X from the right. The other
three views retain the same positive axes for coordinate transfers (and so
are labelled explicitly). Dimensions are in the STEP part frame.
"""
from pathlib import Path
import hashlib, json, math, gzip
import numpy as np
from OCP.gp import gp_Ax2,gp_Dir,gp_Pnt,gp_Pln
from OCP.HLRBRep import HLRBRep_Algo,HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.BRepLib import BRepLib
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.GeomAbs import GeomAbs_CurveType as K
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from .export import silent
from .geometry import bbox,sub,props,valid
from a350.spec import ROOT
CACHE=ROOT/'build'/'drawings'
DIRS={'T':((0,0,1),(1,0,0)),'F':((0,-1,0),(1,0,0)),
      'R':((1,0,0),(0,1,0)),'I':((1,-1,.81),(1,1,0))}
def read_step(file,one=True):
    silent()
    r=STEPControl_Reader()
    if r.ReadFile(str(file))!=IFSelect_RetDone:raise IOError(file)
    r.TransferRoots()
    a=r.OneShape()
    if not valid(a,one):raise ValueError(('STEP',file))
    return a
def discretize(curve,err,indices=(0,1)):
    a=curve.FirstParameter();b=curve.LastParameter()
    if curve.GetType()==K.GeomAbs_Line:v=[a,b]
    elif curve.GetType()in(K.GeomAbs_Circle,K.GeomAbs_Ellipse):
        r=curve.Circle().Radius()if curve.GetType()==K.GeomAbs_Circle else curve.Ellipse().MajorRadius()
        da=min(.23,2*math.acos(max(-1.,1.-err/max(.0001,r))))
        v=np.linspace(a,b,max(1,math.ceil((b-a)/da))+1)
    else:
        u=GCPnts_QuasiUniformDeflection(curve,err,a,b)
        if not u.IsDone() or u.NbPoints()<2:v=np.linspace(a,b,121)
        else:v=[u.Parameter(j+1)for j in range(u.NbPoints())]
    return np.round([curve.Value(t).Coord() for t in v],6)[:,indices]
def hlr(a,d):
    vp,h=DIRS[d]
    alg=HLRBRep_Algo()
    alg.Add(a);alg.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(),gp_Dir(*vp),gp_Dir(*h))))
    alg.Update();alg.Hide()
    r=HLRBRep_HLRToShape(alg)
    out={'s':[],'g':[],'h':[]}
    err=max(.00045,min(.015,max(np.ptp(bbox(a),axis=0))*.000060))
    seen=set()
    for k,u in [('s','VCompound'),('s','OutLineVCompound'),('g','Rg1LineVCompound'),
                ('h','HCompound'),('h','OutLineHCompound')]:
        if d=='I'and k=='h':continue
        s=getattr(r,u)()
        if s.IsNull():continue
        BRepLib.BuildCurves3d_s(s)
        for edge in sub(s,TopAbs_EDGE):
            cur=BRepAdaptor_Curve(TopoDS.Edge_s(edge))
            pts=discretize(cur,err)
            if max(np.ptp(pts,axis=0))<1.e-5:continue
            # Two edges can have the same endpoints on opposite semicircles.
            key=min(pts.tobytes(),pts[::-1].tobytes())
            if key in seen:continue
            seen.add(key);out[k].append(pts.tolist())
    if not out['s']:raise ValueError('HLR gave no visible edges')
    out['bounds']=np.array([np.min(np.vstack(out['s']),axis=0),np.max(np.vstack(out['s']),axis=0)]).tolist()
    if d!='I':
        indices={'T':[0,1],'R':[1,2],'F':[0,2]}[d]
        bb=bbox(a)[:,indices]
        delta=np.max(abs(out['bounds']-bb))
        if delta>.03:raise ValueError(('HLR clipped',d,bb,out['bounds']))
        out['bounds']=bb.tolist()
    return out
def model(file):
    file=Path(file)
    key=hashlib.sha256(file.read_bytes()+Path(__file__).read_bytes()).hexdigest()[:16]
    dst=CACHE/(file.stem+'-'+key+'.json.gz')
    if dst.exists():
        with gzip.open(dst,'rt',encoding='utf8') as f:return json.load(f)
    a=read_step(file)
    v,c=props(a)
    obj=dict(vol=v,cog=c.tolist(),limits=bbox(a).tolist(),views={k:hlr(a,k)for k in DIRS})
    CACHE.mkdir(parents=True,exist_ok=True)
    with gzip.open(dst,'wt',encoding='utf8',compresslevel=2)as f:json.dump(obj,f,separators=(',',':'))
    return obj
def parts():
    for p in ['mechanical','enclosure','wiring/Rack','mechanical/Options']:
        yield from sorted((ROOT/p/'STEP').glob('*.step'))
    for f in sorted((ROOT/'wiring/Cell/Bench').glob('*.step')):
        if not f.stem.startswith('A350-'):yield f
if __name__=='__main__':
    import sys
    filters=sys.argv[1:]
    for f in parts():
        if filters and f.stem not in filters:continue
        obj=model(f)
        print(f.stem,round(obj['vol'],2),[len(v['s'])for v in obj['views'].values()],flush=True)
