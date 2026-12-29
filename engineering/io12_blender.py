"""Use the re-imported IO12-Bench STEP and released pad/BOM records for the Blender scene."""
from collections import defaultdict
from pathlib import Path
import json,zipfile,tempfile,sys
import numpy as np
import trimesh
from .io12_layout import ROOT,OUT,STAND,CACHE,DATUM,actual,read,sha,by,data
from .io12_card import build as decal
from .workcell import document,load,labels,labelname
from .geometry import bbox
from .export import silent,triangles
from .mask import generate
from .io12_loom import cables
from a350.transport import report
def prepare():
    silent()
    decal()
    hints=json.loads((STAND/'Assembly.json').read_bytes())
    source={}
    def log(f):
        source[f.relative_to(ROOT).as_posix()]=sha(f)
        return f
    table=by(read(log(STAND/'Parts.csv')),'Label')
    design=log(STAND/'STEP/IO12-Bench.step')
    assert sha(design)==hints['models'][design.name]
    doc,st=document();load(design,doc)
    solids={labelname(l):st.GetShape_s(l)for l in labels(st)}
    assert set(solids)==set(table)and len(table)==822
    print('STEP',len(table),flush=True)
    index={};values={}
    for name,row in table.items():
        label=row['Code']
        if label in DATUM and name!=label+'-PCB':continue
        frag=solids[name]
        vs,fs=triangles(frag,tol=.016,angle=.175)
        m=trimesh.Trimesh(vs,fs)
        m.update_faces(m.nondegenerate_faces(height=1.e-8));m.remove_unreferenced_vertices()
        assert np.max(abs(bbox(frag)-m.bounds))<.035,(name,m.bounds,bbox(frag))
        assert m.is_watertight,name
        if label in DATUM:
            m.apply_transform(np.linalg.inv(DATUM[label]))
            assert np.max(abs(m.bounds-[[0,0,0],[99,99,1.6]]))<.001
        key=str(len(index))
        values['v'+key]=np.ascontiguousarray(m.vertices,dtype=np.float32)
        values['f'+key]=np.ascontiguousarray(m.faces,dtype=np.int32)
        index[name]=dict(k=key,n=len(m.vertices),t=len(m.faces),**row)
    from .io12_park import parked
    log(STAND/'Ingress.json')
    for p in parked():
        name='PARK-'+p.name
        vs,fs=triangles(p.s,tol=.016,angle=.175)
        m=trimesh.Trimesh(vs,fs)
        m.update_faces(m.nondegenerate_faces(height=1.e-8));m.remove_unreferenced_vertices()
        assert m.is_watertight and np.max(abs(p.bounds()-m.bounds))<.035
        key=str(len(index))
        values['v'+key]=np.ascontiguousarray(m.vertices,dtype=np.float32)
        values['f'+key]=np.ascontiguousarray(m.faces,dtype=np.int32)
        index[name]=dict(k=key,n=len(m.vertices),t=len(m.faces),Label=name,Code=p.code,Tint=p.color,Stage=p.stage)
    print('Mesh',len(index),flush=True)
    cards={}
    for label in ['S2','FIO']:
        d=data(label)
        source.update(d.source)
        generate(label)
        env=by(read(log(ROOT/'hardware'/label/'Mechanical/Envelope.csv')),'Reference')
        tails=defaultdict(list)
        for pad in d.pads.values():
            if pad.drill:tails[pad.ref].append([pad.id,*pad.site,pad.drill,pad.slot,pad.net])
        cards[label]=[dict(p,**env[ref],leads=tails[ref])for ref,p in d.pnp.items()]
    from hardware.FIO.source.rs274 import gp,drills
    sys.path.insert(0,str(OUT/'source'))
    # Isolate the small native CAM renderer. Its command-line tools use local module names.
    from panel import paint
    with tempfile.TemporaryDirectory()as tmp,zipfile.ZipFile(log(OUT/'Fabrication/A350-IO12-Gerber.zip'))as z:
        for name in z.namelist():
            assert Path(name).name==name
            (Path(tmp)/name).write_bytes(z.read(name))
        for side in ('Top','Bottom'):paint(Path(tmp),ROOT/'build/uv/IO12',side,scale=32)
    tables=by(read(log(OUT/'Assembly/BOM.csv')),'Ref')
    names={q:b['Value']for b in read(log(OUT/'Assembly/Parts.csv'))for q in b['Refs'].split()}
    tails=defaultdict(list)
    for r in read(log(OUT/'Documents/Pads.csv')):
        if float(r['PTH_mm']):
            tails[r['Pad'].split('.')[0]].append([r['Pad'],float(r['X_from_left_mm']),99-float(r['Y_from_top_mm']),float(r['PTH_mm']),0,r['Net']])
    cards['IO12']=[]
    for row in read(log(OUT/'Assembly/Placement.csv')):
        r=row['Ref'];bom=tables[r];z=float(row['Z_mm'])
        cards['IO12'].append(dict(Designator=r,MPN=bom['MPN'],Manufacturer=bom['Manufacturer'],LCSC=bom['LCSC'],
            Process=bom['Mount'],Footprint=row['Footprint'],Value=names[r],Body_center_X_mm=row['BodyX_mm'],
            Body_center_Y_mm=row['BodyY_mm'],Width_X_mm=row['W_mm'],Depth_Y_mm=row['H_mm'],Pad1_X_mm=row['Pin1X_mm'],
            Pad1_Y_mm=row['Pin1Y_mm'],Pad1_net=row['Pin1_net'],Height_from_selected_surface_mm=z,
            Z_min_mm=1.6,Z_max_mm=1.6+z,Layer='Top',EDA_rotation_deg=row['EDA_deg'],Assembly_hint=row['Note'],leads=tails[r]))
    assert sum(map(len,cards.values()))==631
    log(STAND/'L01-A4.pdf')
    raw=log(OUT/'Documents/Virtual.j7').read_bytes()
    sample=[]
    for i in range(0,len(raw),72):
        frame=report(raw[i:i+72])
        sample.append([frame.fio,frame.di,frame.tick])
    assert len(sample)==375
    np.savez(CACHE/'meshes.npz',**values)
    p=dict(source=source,frames=sample,meshes=index,boards=cards,datum={k:v.tolist()for k,v in DATUM.items()})
    (CACHE/'scene.json').write_text(json.dumps(p,ensure_ascii=False),encoding='utf8')
    print('assemblies',len(index),len(source),len(cards['IO12']))
if __name__=='__main__':prepare()
