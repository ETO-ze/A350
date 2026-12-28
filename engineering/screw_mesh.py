"""Build a disposable drawing cache directly from the same 2,054 installed STEP solids."""
import numpy as np, time
from .screw_model import model,TMP,step,sha
from .geometry import bbox,sub
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopAbs import TopAbs_REVERSED,TopAbs_FACE
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

CACHE=TMP/'c6-station.npz'
def extract(sh):
    # Mesh one component at a time without competing for the rendering workers.
    m=BRepMesh_IncrementalMesh(sh,.05,False,.18,False)
    assert m.IsDone()
    vs=[];fs=[]
    for f in sub(sh,TopAbs_FACE):
        face=TopoDS.Face_s(f)
        place=TopLoc_Location()
        mesh=BRep_Tool.Triangulation_s(face,place)
        assert mesh is not None
        t=place.Transformation();i0=len(vs)-1
        rev=face.Orientation()==TopAbs_REVERSED
        vs.extend(mesh.Node(i).Transformed(t).Coord()for i in range(1,mesh.NbNodes()+1))
        for i in range(1,mesh.NbTriangles()+1):
            a,b,c=mesh.Triangle(i).Get()
            fs.append((i0+a,i0+c,i0+b)if rev else(i0+a,i0+b,i0+c))
    v=np.array(vs,np.float32);idx=np.array(fs,np.int32)
    assert 0<=idx.min()and idx.max()<len(v)
    return v,idx

def build():
    TMP.mkdir(parents=True,exist_ok=True)
    path=step()
    doc,shapes=model(path)
    b1=[0];b2=[0];v=[];f=[];bb=[];t=time.monotonic()
    for j,(k,sh) in enumerate(shapes.items(),1):
        a,b=extract(sh)
        box=bbox(sh)
        assert np.all(a.min(axis=0)>=box[0]-.1)and np.all(a.max(axis=0)<=box[1]+.1),k
        v.append(a);f.append(b)
        b1.append(b1[-1]+len(a));b2.append(b2[-1]+len(b));bb.append(box)
        if j%400==0:print(j,k,b2[-1],round(time.monotonic()-t,2),flush=True)
    np.savez(CACHE,names=np.array(list(shapes)),v=np.vstack(v),f=np.vstack(f),b1=np.array(b1),b2=np.array(b2),
             bb=np.array(bb),step=sha(path))
    print('cache',len(shapes),b2[-1],CACHE.stat().st_size,flush=True)
if __name__=='__main__':build()
