"""Reload the independent board and station files and compare to CAD transforms."""
import sys,shutil,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from b99_scene import *
import numpy as np

def read_copy(folder,base):
    local=Path(folder)/base
    shutil.copyfile(OUT/base,local)
    bpy.ops.wm.open_mainfile(filepath=str(local),load_ui=False,use_scripts=False)
    sc=bpy.context.scene;sc.frame_set(1)
    assert not bpy.data.libraries
    assert not set(p for p in bpy.utils.blend_paths(absolute=False,packed=False)if p)
    maps=[m for m in bpy.data.images if m.packed_file]
    assert all(m.packed_file.size>1000 and m.size[0]>100 for m in maps)
    assert abs(sc.unit_settings.scale_length-.1)<1e-6 and sc.render.fps==25
    return sc,dict(file=base,images=len(maps),frames=sc.frame_end,objects=len(sc.objects),
                   cameras=sum(o.type=='CAMERA' for o in sc.objects))

def compare(actual,want,checks):
    error=np.array(actual)-np.array(want)
    assert np.max(abs(error[:3,:3]))<1e-6
    checks.append(float(np.linalg.norm(error[:3,3])/K))
    assert checks[-1]<.0002

def populated(sc,kind,pcb,e,checks):
    bodies={o.get('Designator'):o for o in sc.objects if o.get('article')==kind}
    rows=e['boards'][kind]
    assert len(bodies)==len(rows)==(366 if kind=='S2'else 144)
    for row in rows:
        o=bodies[row['Designator']]
        assert o.parent==pcb and o.get('Layer')==row.get('Layer')
        b,p,a,top,r=body_of(kind,row)
        compare(o.matrix_world,pcb.matrix_world@Matrix.Translation(V(p))@
                Matrix.Rotation(a,4,'Z')@Matrix.Rotation(0 if top else pi,4,'X'),checks)
    return len(bodies)

def coverage(sc):
    # Parent transforms, camera position & zoom vary. Check the complete assembly
    # envelope in normalized camera coordinates on every displayed frame.
    assert sc.camera.data.type=='ORTHO'
    tracked=[o for o in sc.objects if o.get('build')or o.get('part')=='W01-local' or o.get('article')]
    local=np.array([[list(v)+[1.]for v in o.bound_box]for o in tracked])
    minima=[]
    for frame_no in range(1,sc.frame_end+1):
        sc.frame_set(frame_no)
        view=np.array(sc.camera.matrix_world.inverted())
        tr=np.array([np.array(o.matrix_world)for o in tracked])
        q=local@np.swapaxes(view@tr,1,2)
        assert np.max(q[:,:,2])<0
        u=np.array([1.,sc.render.resolution_y/sc.render.resolution_x])*sc.camera.data.ortho_scale
        minima.append(.5-np.max(abs(q[:,:,:2]/u),axis=(0,1)))
    minimum=np.min(minima,axis=0);f=np.argmin(minima,axis=0)+1
    print('Frame border',minimum,f,flush=True)
    assert min(minimum)>.022
    return [float(x)for x in minimum]

def pair(folder,e):
    sc,report=read_copy(folder,'A350-B99.blend')
    assert report['frames']==440 and report['images']==12
    checks=[];parts=0
    for i,kind in enumerate(('S2','FIO')):
        rows=getdata('B99-'+kind)['items']
        objects={o['ref']:o for o in sc.objects if o.get('build')==kind}
        assert len(objects)==30
        for n in (1,220,440):
            sc.frame_set(n)
            for r in rows:
                k=r['id']
                if k not in objects:continue
                src=mat4(r['T'])
                if r['frame']=='0':src.translation-=V((-56,217,40))
                elif n==220:src.translation.z+=K*movement(k)[-1]
                src.translation+=V((66 if i else -66,0,40))
                compare(objects[k].matrix_world,src,checks)
            size=populated(sc,kind,objects['Test-PCB'],e,checks)
        parts+=size
    report.update(component_instances=parts,max_translation_error_mm=max(checks),
                  transforms=len(checks),min_normalized_xy_margin=coverage(sc))
    return report

def run(folder,e,kind):
    sc,report=read_copy(folder,'A350-B99-'+('Station'if kind=='S2'else 'FIO')+'.blend')
    assert report['frames']==2725 and report['images']==6
    arm=getdata('arm');rows=getdata('B99-'+kind)['items']
    objects={o['ref']:o for o in sc.objects if 'ref'in o}
    assert len([o for o in sc.objects if o.get('harness_id')])==29
    samples=arm['poses'];checks=[]
    for i,(tick,reference)in enumerate(samples.items()):
        pose(sc,frame(int(tick)))
        for r in rows:
            parent=mat4(reference[r['frame']])if r['frame']!='0'else Matrix.Identity(4)
            compare(objects[r['id']].matrix_world,parent@mat4(r['T']),checks)
        if i%10==0 or i==len(samples)-1:
            number=populated(sc,kind,objects['Test-PCB'],e,checks)
    report.update(component_instances=number,carrier_checkpoints=len(samples),transforms=len(checks),
                  max_translation_error_mm=max(checks))
    return report

def check():
    e=getdata('console')
    with tempfile.TemporaryDirectory(prefix='A350-B99-')as folder:
        report=[pair(folder,e),run(folder,e,'S2')]
        if 'fio'in sys.argv:report.append(run(folder,e,'FIO'))
    print(report,flush=True)
    (ROOT/'mechanical'/'B99'/'Blender.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':check()
