"""Tessellate the actual delivered STEP holes and hardware. Join CAM tail positions."""
from collections import defaultdict
from pathlib import Path
import json
import numpy as np
import trimesh
from .flip_cam import LABELS,F,H,data,read,by,sha,ROOT
from .flip_frame import ASSY
from .flip_print import make
from .flip_build import CHECKS,item
from .mask import generate
from .export import silent,triangles
from .geometry import bbox
from .workcell import document,load,labels,labelname

CACHE=ROOT/'build/blender/Flip99'


def prepare():
    silent()
    CACHE.mkdir(parents=True,exist_ok=True)
    index,values,source={},{},{}
    hints=json.loads(CHECKS.read_bytes())
    def store(tag,vs,fs,role):
        assert tag not in index
        k=str(len(index))
        verts=np.ascontiguousarray(vs,dtype=np.float32)
        faces=np.ascontiguousarray(fs,dtype=np.int32)
        values['v'+k]=verts
        values['f'+k]=faces
        index[tag]=dict(index=k,vertices=len(vs),faces=len(fs),role=role,
                        bounds=np.array([verts.min(0),verts.max(0)]).round(6).tolist())
    for board in ['Both',*LABELS]:
        p=ASSY/('F99-'+board+'.step')
        source[p.relative_to(ROOT).as_posix()]=sha(p)
        assert sha(p)==hints['artifacts'][p.relative_to(F).as_posix()]
        doc,st=document()
        load(p,doc)
        imported={labelname(l):st.GetShape_s(l)for l in labels(st)}
        assert len(imported)==hints['scenes'][board]['solids']
        for name,shape in imported.items():
            if board!='Both' and name!=board+'-PCB':
                continue
            vs,fs=triangles(shape,tol=.012,angle=.165)
            m=trimesh.Trimesh(vs,fs)
            m.update_faces(m.nondegenerate_faces(height=1.e-8))
            m.remove_unreferenced_vertices()
            assert np.max(abs(bbox(shape)-m.bounds))<.017,(name,m.bounds)
            assert m.is_watertight,name
            store(name,m.vertices,m.faces,item(name) if board=='Both' else 'Board')
        print(board,len(index),flush=True)
    for key,(vs,fs) in make().items():
        store(key[0]+'-Mark',vs,fs,'Optional marking')
        svg=F/'Mark'/('F99-'+key+'.svg')
        source[svg.relative_to(ROOT).as_posix()]=sha(svg)
    docs={}
    for label in LABELS:
        d=data(label)
        source.update(d.source)
        generate(label)
        env=by(read(H/label/'Mechanical/Envelope.csv'),'Reference')
        tails=defaultdict(list)
        for pad in d.pads.values():
            if pad.drill:
                tails[pad.ref].append([pad.id,*pad.site,pad.drill,pad.slot,pad.net])
        docs[label]=[dict(p,**env[ref],leads=tails[ref])for ref,p in d.pnp.items()]
    np.savez(CACHE/'meshes.npz',**values)
    packet=dict(source=source,index=index,boards=docs)
    (CACHE/'index.json').write_text(json.dumps(packet,ensure_ascii=False),encoding='utf8')
    print('geometry',len(index),'meshes',sum(m['vertices']for m in index.values()),'vertices',flush=True)


if __name__=='__main__':
    prepare()
