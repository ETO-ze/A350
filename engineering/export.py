"""STEP, STL, metadata, and exact shop views are generated from the same tools."""
import json,csv,hashlib,os
from pathlib import Path
from .geometry import *
from .validation import state,bolt_check
from a350 import spec as s
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs,STEPControl_Reader
from OCP.XCAFDoc import XCAFDoc_DocumentTool,XCAFDoc_ColorType
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color,Quantity_TOC_sRGB
from OCP.IFSelect import IFSelect_RetDone
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopAbs import TopAbs_REVERSED
from OCP.StlAPI import StlAPI_Writer
from OCP.Message import Message,Message_Gravity

OUT=s.ROOT/"mechanical"
def silent():
    msg=Message.DefaultMessenger_s()
    for p in msg.Printers():p.SetTraceLevel(Message_Gravity.Message_Alarm)

def adaptive_volume(shape):
    # Long curved pipe surfaces need adaptive quadrature. Keep the same
    # round-trip tolerance as for the analytic solids.
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    a=GProp_GProps()
    BRepGProp.VolumeProperties_s(shape,a,1.e-9)
    return float(a.Mass())

def export_step(items,filename,recheck=True,*,adaptive=False):
    silent()
    path=Path(filename);path.parent.mkdir(exist_ok=True,parents=True)
    doc=TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    d=doc.Main()
    shapes=XCAFDoc_DocumentTool.ShapeTool_s(d)
    colors=XCAFDoc_DocumentTool.ColorTool_s(d)
    N=0;v=0.;count=0
    for n,ref,col in items:
        N+=len(list(sub(ref)))
        v+=adaptive_volume(ref) if adaptive else props(ref)[0]
        label=shapes.AddShape(ref,False)
        TDataStd_Name.Set_s(label,TCollection_ExtendedString(n))
        colors.SetColor(label,Quantity_Color(*(int(col[j:j+2],16)/255 for j in [0,2,4]),
                         Quantity_TOC_sRGB),XCAFDoc_ColorType.XCAFDoc_ColorGen)
        count+=1
    w=STEPCAFControl_Writer();w.SetColorMode(True);w.SetNameMode(True)
    if not w.Transfer(doc,STEPControl_AsIs) or w.Write(str(path))!=IFSelect_RetDone:
        raise IOError(path)
    if not recheck:return
    r=STEPControl_Reader()
    if r.ReadFile(str(path))!=IFSelect_RetDone:raise IOError(path)
    r.TransferRoots();shape=r.OneShape()
    count2=len(list(sub(shape))); v2=sum(adaptive_volume(i)for i in sub(shape)) if adaptive else props(shape)[0]
    ok=(N==count2 and abs(v-v2)<max(v*1e-6,.0001) and valid(shape,False))
    if not ok:raise ValueError((str(filename),N,count2,v,v2))
    return [path.name,count,N,round(v,3),round(v2,3),"PASS"]

def export_stl(p,path):
    path=Path(path);path.parent.mkdir(exist_ok=True,parents=True)
    tessellate(p.solid)
    wr=StlAPI_Writer();wr.ASCIIMode=False
    if not wr.Write(p.solid,str(path)):raise IOError(path)
    import trimesh
    m=trimesh.load_mesh(path)
    if not m.is_watertight or not m.is_volume or abs(m.volume-p.data[0])>.006*p.data[0]:
        raise ValueError(path)
    return len(m.faces),m.volume

def tessellate(shape,tol=.055,angle=.245):
    m=BRepMesh_IncrementalMesh(shape,tol,False,angle,True)
    if not m.IsDone():raise RuntimeError("meshing")
    return m

def triangles(shape,tol=.055,angle=.245):
    tessellate(shape,tol,angle)
    vs=[];fs=[]
    for f in sub(shape,TopAbs_FACE):
        face=TopoDS.Face_s(f)
        place=TopLoc_Location()
        mesh=BRep_Tool.Triangulation_s(face,place)
        if not mesh:continue
        t=place.Transformation()
        add=len(vs)-1
        rev=face.Orientation()==TopAbs_REVERSED
        for j in range(1,mesh.NbNodes()+1):
            vs.append(mesh.Node(j).Transformed(t).Coord())
        for j in range(1,mesh.NbTriangles()+1):
            i,k,h=mesh.Triangle(j).Get()
            fs.append((add+i,add+h,add+k) if rev else (add+i,add+k,add+h))
    return np.array(vs,np.float32),np.array(fs,np.uint32)

def writecsv(dest,fields,rows):
    path=Path(dest);path.parent.mkdir(exist_ok=True,parents=True)
    with path.open("w",newline="",encoding="utf-8-sig") as stream:
        w=csv.writer(stream,lineterminator="\n")
        w.writerow(fields)
        w.writerows(rows)
def placed(A,F,include=None):
    for a in A.items.values():
        if include is None or include(a):
            # Transfer a unique copied root per instance to retain its part name
            yield (a.name+"_"+a.part.code,move(a.part.solid,a.world(F)),a.part.color)
def stock(A,F,out=OUT):
    out=Path(out)
    rows=[];hole=[];instance=[]
    for code,p in A.parts.items():
        v,c,b,kg=p.data
        items=[a for a in A.items.values() if a.part==p]
        rows.append((code,p.desc,len(items),p.method,p.material,
                     *np.round(b[1]-b[0],4),round(kg*1000,2),round(kg*1000*len(items),2),
                     " ; ".join(x.name for x in items),p.note))
        if p.custom:
            for k,h in enumerate(p.holes,1):
                hole.append((code,k,*np.round(h.p,5),*h.normal,h.diameter,h.depth,
                    "M"+str(h.tap) if h.tap else "","通" if h.through else "盲",
                    h.cb or "",h.cb_depth or "",h.note))
    for a in A.items.values():
        instance.append((a.name,a.part.code,a.group,a.stage,*np.round(a.T[:3].ravel(),8)))
    writecsv(out/"Parts.csv","零件号 名称 数量 工序或来源 材质或类别 X尺寸_mm Y尺寸_mm Z尺寸_mm 单重_g 合计_g 装配代号 备注".split(),rows)
    writecsv(out/"Drilling.csv","零件号 孔序 X_mm Y_mm Z_mm 法向X 法向Y 法向Z 孔径或攻丝底孔_mm 全径深度_mm 末道攻丝 性质 沉孔径_mm 沉孔深_mm 说明".split(),hole)
    writecsv(out/"Transforms.csv",["id","part","frame","stage"]+[f"T{r}{c}" for r in range(3) for c in range(4)],instance)
    screws=bolt_check(A,F)
    writecsv(out/"Fasteners.csv",screws[0].keys(),[x.values() for x in screws])

def export(A,F,out=OUT,name="A350-P1",*,assembly=True,parts=True):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    stock(A,F,out)
    rpt=[]
    if parts:
        for c,p in A.parts.items():
            if not p.custom:continue
            rpt.append(export_step([(c,p.solid,p.color)],out/"STEP"/(c+".step")))
            if p.method in ("FDM","SLS"):export_stl(p,out/"STL"/(c+".stl"))
    if assembly:
        rpt.append(export_step(placed(A,F),out/(name+".step")))
    writecsv(out/"StepReadback.csv",["file","instances","solids","CAD_mm3","STEP_mm3","BREP"],rpt)
    print(len(rpt),"checked STEP files",flush=True)

if __name__=="__main__":
    from .arm import build
    export(build(),state(),s.ROOT/"build"/"arm-only","A350-arm")
