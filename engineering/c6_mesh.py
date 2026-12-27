"""Independent STEP-to-tetrahedra pass for structural sensitivity checks."""
from pathlib import Path
import tempfile
import numpy as np
from .cassette import tray,bridge,pb,s
from .export import export_step

def mesh(path,h,circles=16):
    import gmsh
    gmsh.initialize([],readConfigFiles=False,run=False,interruptible=False)
    try:
        for k,v in {'General.Terminal':0,'General.NumThreads':1,
            'Mesh.MeshSizeMin':.1,'Mesh.MeshSizeMax':h,'Mesh.MeshSizeExtendFromBoundary':1,
            'Mesh.MinimumCircleNodes':circles,'Mesh.Optimize':1,'Mesh.MeshSizeFromCurvature':0,
            'Mesh.OptimizeThreshold':.32}.items():
            gmsh.option.setNumber(k,v)
        m=gmsh.model
        solids=m.occ.importShapes(str(path))
        m.occ.synchronize()
        assert len(solids)==1 and solids[0][0]==3
        m.mesh.generate(3)
        m.mesh.optimize('Netgen',niter=3)
        ids,x,_=m.mesh.getNodes()
        cells,indices=m.mesh.getElementsByType(4)
        assert len(ids) and len(cells)
        q=m.mesh.getElementQualities(cells,'minSICN')
        if min(q)<=0:raise ValueError('invalid tetrahedron')
        order=np.argsort(ids)
        ix=np.searchsorted(ids[order],indices)
        assert np.all(ids[order[ix]]==indices)
        p=x.reshape((-1,3))[order]
        cells=ix.reshape((-1,4))
        assert len(np.unique(ix))==len(p)
        v=np.linalg.det(p[cells[:,1:]]-p[cells[:,:1]])/6.
        assert v.min()>0.
        return p,cells,v,float(min(q))
    finally:gmsh.finalize()
def build(code,h):
    part={'C61':tray,'PB2L':bridge,'PB1':pb.frame,'PB2':pb.crosspiece}[code]()
    with tempfile.TemporaryDirectory(prefix='tetra-')as t:
        path=Path(t)/(code+'.step')
        export_step([(code,part.solid,part.color)],path)
        p,t,v,q=mesh(path,h,22 if code=='PB1'else 16)
    ref=part.data[0]
    print(code,h,'nodes',len(p),'tets',len(t),'vol Δ%',round((v.sum()/ref-1.)*100,5),'min q',round(q,4),flush=True)
    return p,t,v,q,part
if __name__=='__main__':
    for k in ('C61','PB2L','PB1'):
        for d in (4.,3.,2.,1.5):build(k,d)
