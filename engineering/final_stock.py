"""Independent read-back of every custom Q26 part, plus all traveller bores.
The check operates on released STEP and DXF rather than regenerated geometry.
All reported lengths are nominal millimetres. A cylindrical envelope check
does not inspect thread finish, form error, stock tool access or tolerance.
"""
from .final_model import *
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE,TopAbs_REVERSED,TopAbs_SOLID
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepTools import BRepTools
from OCP.GeomAbs import GeomAbs_Cylinder
from collections import defaultdict,Counter
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.gp import gp_Ax2,gp_Dir,gp_Pnt

FAB=ROOT/'fabrication/Q26'
CASES=('Drive','S48','Tools')
TOL=.001 # nominal CAD rounding only

def scan(s,kind):
    it=TopExp_Explorer(s,kind)
    while it.More():
        yield it.Current()
        it.Next()

def read_step(p):
    r=STEPControl_Reader()
    check(r.ReadFile(str(p))==IFSelect_RetDone and r.TransferRoots()>0,'STEP',p)
    obj=r.OneShape()
    check(not obj.IsNull(),'empty STEP',p)
    return obj

def volume(s):
    props=GProp_GProps()
    BRepGProp.VolumeProperties_s(s,props)
    return props.Mass()

def geometry(obj):
    count=sum(1 for _ in scan(obj,TopAbs_SOLID))
    bbox=Bnd_Box()
    BRepBndLib.AddOptimal_s(obj,bbox,False,False)
    dims=np.subtract(*np.asarray(bbox.Get()).reshape(2,3)[::-1])
    z=dict(solids=count,valid=int(BRepCheck_Analyzer(obj,True).IsValid()),volume_mm3=num(volume(obj)),
          size_x_mm=num(dims[0]),size_y_mm=num(dims[1]),size_z_mm=num(dims[2]))
    cylinders=[]
    for face in scan(obj,TopAbs_FACE):
        f=TopoDS.Face_s(face)
        if f.Orientation()!=TopAbs_REVERSED:continue
        surface=BRepAdaptor_Surface(f)
        if surface.GetType()!=GeomAbs_Cylinder:continue
        c=surface.Cylinder()
        o=np.array(c.Axis().Location().Coord())
        n=np.array(c.Axis().Direction().Coord())
        a,b,y,w=BRepTools.UVBounds_s(f)
        cylinders.append((o,n,c.Radius()*2,y,w,b-a))
    return z,cylinders

def residual_solid(obj,o,d,begin,end,D):
    # Where a cut goes across a window, the matching cylinder does not
    # need a wall over the missing stock. Check the full interior as well.
    eps=TOL
    tool=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*(o+(begin+eps)*d)),gp_Dir(*d)),D/2-eps,end-begin-2*eps).Shape()
    op=BRepAlgoAPI_Common(obj,tool)
    check(op.IsDone(),'bore boolean',o)
    return abs(volume(op.Shape()))

def hole(obj,cyl,h,kind):
    o=np.array([float(h[r+'_mm'])for r in 'XYZ'])
    normal=h['外法向']
    d=(-1. if normal[0]=='+'else 1.)*np.eye(3)['XYZ'.index(normal[1])]
    cb=float(h['沉孔深_mm']or 0)
    begin,end,D=(0,cb,float(h['沉孔径_mm'])) if kind=='counter'else(cb,float(h['全径深_mm']),float(h['底径_mm']))
    check(end>begin and D>0,'bore length',h)
    matched=[]
    for center,n,diam,y,w,span in cyl:
        if abs(diam-D)>TOL or abs(abs(n@d)-1)>1.e-8:continue
        r=center-o;ecc=np.linalg.norm(r-(r@d)*d)
        if ecc>TOL:continue
        lo,hi=sorted([(center+n*t-o)@d for t in (y,w)])
        if min(hi,end)-max(lo,begin)>TOL:matched.append((lo,hi,ecc,abs(diam-D),span))
    # Union of projected intervals on the requested cutting depth.
    reach=begin;missing=0.
    for a,b,*_ in sorted(matched):
        missing+=max(0.,a-reach)
        reach=max(reach,min(end,b))
    missing+=max(0,end-reach)
    mode='CYL'if matched and missing<TOL else 'PARTIAL'
    test=''
    if mode!='CYL' or max((k[4]for k in matched),default=0.)<math.tau-1.e-6:
        v=residual_solid(obj,o,d,begin,end,D)
        test=num(v)
        mode=('OPEN_PROFILE'if matched else 'VOID_ONLY')if v<1.e-6 else 'MATERIAL'
    return dict(feature=kind,dia_mm=D,depth_start_mm=num(begin),depth_end_mm=num(end),faces=len(matched),
        radial_error_mm=num(max((x[2]for x in matched),default=0.)),dia_error_mm=num(max((x[3]for x in matched),default=0.)),
        uncovered_axis_mm=num(missing),boolean_volume_mm3=test,match=mode)
def dxf_part(p,holes):
    import ezdxf
    src=ezdxf.readfile(p)
    check(src.units==4 and not src.audit().has_errors,'DXF',p)
    lines=list(src.modelspace().query('LWPOLYLINE'));circles=list(src.modelspace().query('CIRCLE'))
    check(len(lines)==1 and lines[0].closed and len(circles)==len(holes)==2,'DXF outline')
    span=np.ptp(np.array(list(lines[0].get_points('xy'))),axis=0)
    out=[]
    for h in holes:
        xy=np.array([float(h[x+'_mm'])for x in 'XY'])
        D=float(h['底径_mm'])
        c=min(circles,key=lambda k:np.linalg.norm(xy-np.array(tuple(k.dxf.center)[:2])))
        a=np.linalg.norm(xy-np.array(tuple(c.dxf.center)[:2]));b=abs(2*c.dxf.radius-D)
        check(max(a,b)<TOL and h['全径深_mm']=='按实测选片','shim profile')
        out.append(dict(feature='flat',dia_mm=D,depth_start_mm='',depth_end_mm='',faces=0,
            radial_error_mm=num(a),dia_error_mm=num(b),uncovered_axis_mm='',boolean_volume_mm3='',match='DXF_XY'))
    return dict(solids=0,valid=1,volume_mm3='',size_x_mm=num(span[0]),size_y_mm=num(span[1]),size_z_mm=''),out

def manifests():
    entries={};cases={};sources={}
    for cfg in CASES:
        folders=FAB/cfg
        for c in ('Parts','Holes'):
            p=folders/(c+'.csv');sources[p.relative_to(ROOT).as_posix()]=filehash(p)
        bycode=defaultdict(list)
        for z in read(folders/'Holes.csv'):bycode[z['图号']].append(z)
        parts=read(folders/'Parts.csv')
        ids=set()
        for p in parts:
            key=p['图号'];source=ROOT/p['主文件']
            check(key not in ids and int(p['数量'])>0 and filehash(source)==p['SHA256'].lower(),'release',key)
            ids.add(key)
            holes=bycode[key]
            check(len(holes)==int(p['孔表行'])and len({r['孔号']for r in holes})==len(holes),'ledger',key)
            x=entries.setdefault(key,(p,holes,{}))
            check(x[0]['SHA256']==p['SHA256']and x[1]==holes and x[0]['材料']==p['材料'],'edition mismatch',key,cfg)
            x[2][cfg]=int(p['数量'])
        check(set(bycode)<=ids,'orphan drill',cfg)
        cases[cfg]=dict(parts=len(ids),units=sum(int(y['数量'])for y in parts),rows=sum(len(y)for y in bycode.values()))
    return cases,sources,entries

def main():
    cases,sources,entries=manifests()
    comps=[];details=[]
    for i,(key,(p,holes,qty)) in enumerate(sorted(entries.items())):
        path=ROOT/p['主文件']
        if not i%20:print(i,key,flush=True)
        if path.suffix=='.step':
            obj=read_step(path)
            shape,cyl=geometry(obj)
            cuts=[]
            for h in holes:
                for what in (['base','counter']if h['沉孔深_mm']else ['base']):
                    cuts.append(hole(obj,cyl,h,what))
        else:
            check(path.suffix=='.dxf'and key=='T13','format')
            shape,cuts=dxf_part(path,holes)
        sc=[v for v in holes for _ in range(1+int(bool(v['沉孔深_mm'])))]
        check(len(sc)==len(cuts),'count')
        for h,info in zip(sc,cuts):
            details.append(dict(part=key,hole=h['孔号'],normal=h['外法向'],thread=h['末道'],**info))
        comps.append(dict(part=key,**{cfg:qty.get(cfg,0)for cfg in CASES},
                 material=p['材料'],process=p['工法'],type=path.suffix[1:],holes=len(holes),features=len(cuts),
                 **shape,file=p['主文件'],sha256=p['SHA256'].lower()))
    table('Fabrication/Parts.csv',comps);table('Fabrication/Bores.csv',details)
    faults=[x['part']for x in comps if not x['valid']or x['type']=='step'and(x['solids']!=1 or x['volume_mm3']<=0)]
    other=[z['part']+'-'+z['hole']for z in details if z['match'] in ('VOID_ONLY','MATERIAL')]
    result=dict(editions=cases,unique=len(comps),step=sum(y['type']=='step'for y in comps),
        holes=sum(y['holes']for y in comps),features=len(details),results=dict(Counter(z['match']for z in details)),
        physical_parts_to_review=faults,bores_to_review=other,nominal_tolerance_mm=TOL,sources=sources,
        scope='Shared geometry checked once. Planar shim thickness selected at fit-up. UV cylinder extent and selective residual solid tests only. Thread profile, stack-up, burr, gauge, side access and incoming inspection remain separate.')
    data('Fabrication/Readback.json',result)
    print(result['results'],faults,other[:15])
if __name__=='__main__':main()
