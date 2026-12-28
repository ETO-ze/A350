"""Pack the two panel assemblies and the same paths used for the STEP tubes."""
import gzip,json
import numpy as np
from .cabinet import front,air_panel,pt
from .cabinet_layout import *
from .cabinet_runs import *
from .cabinet_air import hoses,cables,tube_color,HOSE
from .geometry import bbox
from .export import triangles
OUT=ROOT/'build'/'blender'
def pack(a):
    v,f=triangles(a.shape,.038,.17)
    w,idx=np.unique(np.round(np.array(v),5),return_inverse=True,axis=0)
    t=idx.ravel()[np.array(f)].reshape(-1,3)
    t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,2]!=t[:,0])]
    return dict(ref=a.id,code=a.code,col=a.color,kind=a.model,v=w.tolist(),f=t.tolist(),box=bbox(a.shape).round(5).tolist())
def sample(k,d):
    w=d.points[::3]
    if np.linalg.norm(w[-1]-d.points[-1])>.001:w=np.vstack([w,d.points[-1]])
    return dict(id=k,OD=d.diam,p=(w*np.array([1,-1,1])).round(4).tolist(),clr=tube_color(k),
                L=round(d.L,4),R=d.least,ends=list(HOSE[k][:2]) if k in HOSE else [k[3:],'X51 / PE'])
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    cells={p.k:[pack(a)for a in p.contents.values()]for p in (front(),air_panel())}
    paths=[sample(k,d)for k,d in (hoses()|cables()).items()]
    from .relay_leads import paths as entries
    cr4={k:dict(wire=v['wire'],OD=2.1,points=(v['p']*[1,-1,1]).round(6).tolist())for k,v in entries().items()}
    packet=dict(cells=cells,cr4=cr4,pipes=paths,patch=pt(*PATCH).tolist(),poses={k:f.tolist()for k,f in TRANS.items()},
                ducts=DUCTS,rail=DIN,terminal=inventory(),fuses=FUSES,ports={k:p[0]for k,p in PORT.items()})
    target=OUT/'cabinet.json.gz'
    target.write_bytes(gzip.compress(json.dumps(packet,separators=(',',':'),ensure_ascii=False).encode('utf8'),compresslevel=6,mtime=0))
    print(len(paths),{k:len(f)for k,f in cells.items()},target.name,target.stat().st_size)
if __name__=='__main__':main()
