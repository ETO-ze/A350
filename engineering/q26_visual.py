"""CAD-derived meshes, motion in RFQ coordinates and actual YT1 artwork."""
import json
import os
import sys
import hashlib
import zipfile
from tempfile import TemporaryDirectory
from pathlib import Path

import numpy as np
import trimesh

from .q26_store import placements,base,chair,bank,category,w01,stages,parking,KITS,DEST,BUILD,YT,MID,PA
from .q26_motion import save
from .q26_stroke import PULL,SCREW_OUT,PIN_OUT,CAPRISE
from .export import triangles
from .geometry import move,offset,bbox
from a350.spec import ROOT
from blender.finish import finish

LIB=ROOT/'build/blender/Q26'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def paint():
    # Use the verified Gerber and NC drill archive, never a scaled screenshot.
    out=ROOT/'build/uv/YT1'
    sys.path.insert(0,str(YT/'source'))
    from panel import paint as draw
    zfile=YT/'Fabrication/A350-YT1-Gerber.zip'
    report=json.loads((YT/'Documents/Checks.json').read_bytes())
    assert sha(zfile)==report['fab_zip_sha256']
    with TemporaryDirectory()as td,zipfile.ZipFile(zfile) as z:
        assert all('/'not in n and '\\'not in n for n in z.namelist())
        z.extractall(td)
        for side in ('Top','Bottom'):
            draw(Path(td),out,side)
            assert sha(out/(side+'-view.png'))==sha(YT/'Documents'/(side+'.png'))
    print('UV',sha(zfile),flush=True)

def cmf(p):
    return {'Q26A':'Champagne','Q26B':'Ruby','Q26C':'Crimson','Q26D':'Nickel',
      'Q26E':'Steel','Q26F':'Basalt','Q26G':'Champagne','Q26H':'Ruby','Q26K':'Crimson',
      'Q26N':'Nickel','Q26P':'Basalt','Q26S':'Nickel','Q26U':'Steel','YT1':'Crimson',
      'MH16':'Ash','MH16-J':'Steel','ET-L':'Rubber','ET-P':'Ink','T12':'Basalt','M9PV':'Ink',
      'D02':'Nickel','D04':'PaleGold','AT1':'Ruby','AT3':'Basalt','AT4':'Marine',
      'M8T':'Ash','N51':'Nickel','N53':'Nickel','N55':'Nickel'}.get(p.code,
      'Ivory'if p.code.startswith(('S0','PAP'))else
      'Wire '+p.color if p.material=='线缆' else finish(p))

def asset():
    a,_=base()
    stock={}
    data={}
    frames={}
    keep=[]
    for k in KITS:
        seated=placements(k,'seated')
        dock=chair(k)
        bank={}
        xf=w01(k)
        for n,(item,mat)in {**seated,**dock}.items():
            p=item.part
            ref=p.code
            loc=xf@mat
            if ref not in stock:
                i=str(len(stock))
                v,f=triangles(p.solid,.010,.133)
                t=trimesh.Trimesh(vertices=v,faces=f,process=False)
                t.merge_vertices(digits_vertex=5)
                t.update_faces(t.nondegenerate_faces(height=.000002))
                data['v'+i]=np.asarray(t.vertices,dtype=np.float32)
                data['f'+i]=np.asarray(t.faces,dtype=np.int32)
                stock[ref]=dict(key=i,desc=p.desc,mass=round(p.data[3]*1000.,6),
                         mat=cmf(p),method=p.method,supply=p.material)
            bank[n]=dict(ref=ref,T=loc.tolist(),local=mat.tolist(),
                       kind='rest'if n in dock else category(k,n),
                       bounds=bbox(move(p.solid,loc)).round(6).tolist())
        frames[k]=dict(actors=bank,mount=xf.tolist(),path=stages(k).tolist(),
                        parking={n:(xf@p).tolist()for n,p in parking(k).items()})
        assert len(seated)==(101 if k=='T1' else 53)
        keep.extend(DEST/'Fit'/(k+'-'+name+'.step')for name in ('seated','parked','bare'))
    LIB.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(LIB/'mesh.npz',**data)
    keep.extend([LIB/'mesh.npz',YT/'Documents/Checks.json',DEST/'Cold.json',DEST/'Parts.csv'])
    keep.extend(ROOT/'build/uv/YT1'/(side+suffix+'.png')for side in ('Top','Bottom')for suffix in ('','-height','-metal'))
    save(LIB/'kit.json',dict(sources={f.relative_to(ROOT).as_posix():sha(f)for f in keep},
        frames=frames,library=stock,pull=PULL.tolist(),bolt=SCREW_OUT,bush=PIN_OUT,
        cap=CAPRISE,mid=MID,jst=PA))
    print('frames',[(k,len(frames[k]['actors']))for k in KITS],len(stock),'library',flush=True)

if __name__=='__main__':
    if 'mesh' not in sys.argv:paint()
    if 'uv'not in sys.argv:asset()
