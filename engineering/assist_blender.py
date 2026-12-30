"""Compile the S48 native Blender parts and pose oracles from the CAD."""
import json
from pathlib import Path
import gzip
import numpy as np
import trimesh
from a350.spec import ROOT
from blender.finish import finish
from .export import triangles
from .assist_model import (D,build,armset,coordinates,AX,AR,BY,BZ,ZC,REPLACED,STORE,
                           LOW,HIGH,service)
from .assist_load import n,digest
from .assist_fit import host,skins,alias,parts,addon,late
from .j45_model import POSE,model,pieces
from .strand_path import carrying


CACHE=ROOT/'build/blender/S48'
SURFACE={'A11B':'Ash','A21B':'Steel','K11B':'Champagne','K12B':'Ruby',
     'S48-F':'Ruby','S48-V':'Lens','S48-G':'Champagne','S48-S':'Steel',
     'S48-U':'PaleGold','S48-L':'Ash','S48-P':'Nickel','S48-T':'Basalt',
     'GS-U':'Nickel','GS-L':'Nickel','GS-R':'Steel','GS-B':'Basalt','W01E':'Table'}


def main():
    CACHE.mkdir(exist_ok=True,parents=True)
    a=build()
    selected=armset(a)
    h=host(a)
    stripped={k for k in parts('H3')if k in h}|{alias(k)for k in addon(a)}|{alias(k)for k in skins(a)}
    body={i.name:i for k,i in h.items()if k in stripped}
    source={**body,**selected}
    stock={}
    nodes={}
    buffers={}
    for k,i in source.items():
        p=i.part
        code=p.code
        if code not in stock:
            v,f=triangles(p.solid,.018 if code in SURFACE else .034,.144)
            m=trimesh.Trimesh(v,f,process=False)
            m.merge_vertices(digits_vertex=5)
            m.update_faces(m.nondegenerate_faces(height=1.e-6))
            m.remove_unreferenced_vertices()
            assert m.volume>0 and abs(m.volume/p.data[0]-1.)<.012,(k,m.volume,p.data[0])
            j=str(len(stock))
            buffers['v'+j]=np.asarray(m.vertices,np.float32)
            buffers['f'+j]=np.asarray(m.faces,np.uint32)
            stock[code]=dict(key=j,finish=SURFACE.get(code,finish(p)),title=p.desc,material=p.material,
                process=p.method,g=n(p.data[3]*1000,5),faces=len(m.faces),volume=p.data[0])
        assert abs(stock[code]['volume']-p.data[0])<1.e-4,(k,code)
        nodes[k]=dict(part=code,frame=str(i.group),T=i.T.tolist(),stage=i.stage)
    track=json.loads(gzip.open(CACHE.parent/'Q1C-Track.json.gz').read())['animation']
    ref=np.array([x[1]for x in track])
    assert ref.shape==(10897,6)
    matrices=np.stack([[m[z]for z in ('1','2','L','U')]for m in (coordinates(q)for q in ref)])
    live=sorted(selected)
    keys=sorted(body)
    assert len(live)==57 and not set(keys)&set(REPLACED)
    assert not {x['frame']for x in nodes.values()}-{'0','1','2','3','L','U'}
    inputs=[D/x for x in ('Instances.csv','Parts.csv','STEP/S48-Module.step','Readback.json','BOM.csv','Work.csv','J45.json','R350.csv')]
    inputs.append(ROOT/'blender/A350-Drive.blend')
    out=dict(assets=stock,items=nodes,main=live,dry=keys,replace=REPLACED,
        lower=[AX,BY,BZ+ZC],upper=[AX,AR,0.],stops=[LOW,HIGH],service=service(168.),
        w01=carrying().tolist(),approach=list(POSE),count=len(track),
        source={p.relative_to(ROOT).as_posix():digest(p)for p in inputs})
    (CACHE/'parts.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8',newline='\n')
    np.savez_compressed(CACHE/'meshes.npz',**buffers)
    np.savez_compressed(CACHE/'reference.npz',M=matrices,q=ref)
    print('meshes',len(stock),'objects',len(source),'live',len(live),'H3',len(keys),'triangles',sum(i['faces']for i in stock.values()))


if __name__=='__main__':main()
