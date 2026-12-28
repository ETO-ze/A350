"""Tessellate the exact, drilled F4 and J45 solids used in the STEP export."""
import json
from collections import defaultdict

import numpy as np
import trimesh

from blender.finish import finish
from .export import triangles
from .j45_model import D, SET, GROUPS, MOUNTS, ROOT, BASE, model, job, pieces, steps, parts, sha, located
from .j45_check import DROP, OUT, BACK, UP
from .j45_infeed import SLIDE, infeed


DIR=ROOT/'build/blender/Jig45'


def prepare():
    DIR.mkdir(parents=True,exist_ok=True)
    a=model()
    colors={'J45-01':'Ash','J45-02':'Basalt','J45-03':'Champagne','J45-04':'Nickel',
            'J45-11':'Crimson','J45-12':'Crimson','W01E':'Table'}
    stock={}
    arrays={}
    groups={}
    origin=parts()
    refs={}
    nv=nf=0
    for i in job()+list(a.items.values()):
        p=i.part
        key=i.name
        code=p.code
        if code.startswith('J45-2'):
            colors[code]='Ivory'
        cmf=colors.get(code,finish(p))
        if code.startswith('SH') and key not in origin:
            cmf='Steel'
        ref=code+'__'+cmf
        if ref not in stock:
            v,f=triangles(p.solid,.026,.163)
            m=trimesh.Trimesh(v,f,process=False)
            m.merge_vertices(digits_vertex=5)
            m.update_faces(m.nondegenerate_faces(height=1e-6))
            m.remove_unreferenced_vertices()
            assert m.volume>0 and abs(m.volume/p.data[0]-1.)<.01,(key,m.volume,p.data[0])
            idx=str(len(stock))
            nv+=len(m.vertices)
            nf+=len(m.faces)
            arrays['v'+idx]=np.array(m.vertices,dtype=np.float32)
            arrays['f'+idx]=np.array(m.faces,dtype=np.uint32)
            stock[ref]=dict(id=idx,cmf=cmf,title=p.desc,part=code,material=p.material,
                            vertices=len(m.vertices),faces=len(m.faces),volume=p.data[0],g=p.data[3]*1000)
        assert abs(stock[ref]['volume']-p.data[0])<1.e-4,(code,key)
        refs[key]=dict(ref=ref,T=located(i).tolist(),origin=origin.get(key,'J45'))
    data={'parts':refs,'arm':origin,'deck':[k for k in a.items if k.startswith(('J45','SP'))],
          'slots':{s.id:dict(after=s.stage,sign=s.hand,items=[k for k in a.items if k.startswith(s.id+'-')])for s in SET},
          'cuts':{op:dict(moving=ids,hold=fixed,screws=bolts,sign=hand)for op,ids,fixed,bolts,hand,_ in infeed()},
          'frames':{stage:list(parts(stage))for stage in ['H1',*GROUPS]},
          'travel':dict(down=DROP,side=OUT,deck=BACK,lift=UP,spacer=46.,slide=SLIDE)}
    assert len(refs)==296
    (D/'Story.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n',encoding='utf8',newline='\n')
    inputs=[D/'Story.json',D/'Locate.csv',D/'STEP.csv',D/'STEP/J45-F4.step',
            D/'Contact.csv',D/'Access.csv',D/'Infeed.csv',D/'Retract.csv',D/'Datum.csv',D/'Checks.json']
    pack=dict(stock=stock,sources={p.relative_to(ROOT).as_posix():sha(p) for p in inputs})
    (DIR/'index.json').write_text(json.dumps(pack,ensure_ascii=False),encoding='utf8')
    np.savez_compressed(DIR/'mesh.npz',**arrays)
    print('J45 meshes',len(stock),nv,nf,len(refs))


if __name__=='__main__':
    prepare()
