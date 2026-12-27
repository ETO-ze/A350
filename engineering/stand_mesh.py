"""Editable solids for Blender. Keep the two vendors' nominal panel datums."""
from .stand import *
from .stand_shop import asbuilt
from .export import triangles
import gzip
def pack():
    p=build()
    src={r.name:r for r in p}
    out=[]
    for n,s,c in asbuilt(p):
        if n.startswith('Through-'):continue
        code=src[n].part.code if n in src else n[:2]
        kind=src[n].kind if n in src else 'bench'
        v,f=triangles(s,.04,.17)
        w,idx=np.unique(np.round(np.array(v),5),return_inverse=True,axis=0)
        t=idx.ravel()[np.array(f)].reshape(-1,3)
        t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,2]!=t[:,0])]
        out.append(dict(ref=n,code=code,kind=kind,col=c,v=w.tolist(),f=t.tolist(),box=bbox(s).round(5).tolist()))
    assert len(out)==189
    f=ROOT/'build'/'blender'/'stand.json.gz'
    f.parent.mkdir(exist_ok=True,parents=True)
    f.write_bytes(gzip.compress(json.dumps(out,separators=(',',':')).encode(),compresslevel=6,mtime=0))
    print(len(out),f.stat().st_size)
if __name__=='__main__':pack()
