"""Check saved R1 layer membership, transforms, external paths and framing."""
import sys,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from balance_scene import *
from b99_check import compare,read_copy,coverage

def pair(folder):
    sc,d=read_copy(folder,'A350-Balance.blend')
    assert d['frames']==400 and d['images']==0
    checks=[]
    for name,x in [('P11',-54.),('300g',54.)]:
        items={o['ref']:o for o in sc.objects if o.get('build')==name}
        assert len(items)==16
        rows=getdata('Balance-'+name)['items']
        for t in (1,200,400):
            sc.frame_set(t)
            for r in rows:
                k=r['id'];move=lift(k);disp=move[-1] if t==200 and move else 0.
                T=mat4(r['T']);T.translation+=V((x,0,27.+disp))
                compare(items[k].matrix_world,T,checks)
    d.update(transforms=len(checks),max_translation_error_mm=max(checks),min_normalized_xy_margin=coverage(sc))
    return d
def station(folder):
    sc,d=read_copy(folder,'A350-R1-Station.blend')
    assert len(sc.view_layers)==2 and d['frames']==2725
    assert sum(o.get('harness_id')is not None for o in sc.objects)==29
    assert any(o.get('part')=='P16'for o in sc.objects)
    arm=getdata('arm');checks=[];errors=[]
    for i,name in enumerate(['300g','P11']):
        layer=sc.view_layers[i];bpy.context.window.view_layer=layer
        layer.update()
        graph=bpy.context.evaluated_depsgraph_get()
        assert graph.view_layer.name==layer.name
        assert layer.use==(i==0)
        objs={o['ref']:o for o in layer.objects if 'ref'in o}
        assert len(objs)==468 and set(o.get('build')for o in layer.objects if o.get('build'))=={name}
        rows=getdata('Balance-'+name)['items']
        fixed=[r for r in arm['items']if r['frame']!='loadT1']
        for n,(tick,mat)in enumerate(arm['poses'].items()):
            pose(sc,frame(int(tick)));layer.update()
            for r in (rows+fixed if n%18==0 or n==len(arm['poses'])-1 else rows):
                k=r['id'];o=objs[k].evaluated_get(graph)
                assert o['part']==r['part']
                parent=mat4(mat[r['frame']])if r['frame']!='0'else Matrix.Identity(4)
                try:compare(o.matrix_world,parent@mat4(r['T']),checks)
                except AssertionError:
                    import numpy as np
                    delta=np.asarray(o.matrix_world)-np.asarray(parent@mat4(r['T']))
                    errors.append((float(np.linalg.norm(delta[:3,3])/K),float(np.max(abs(delta[:3,:3]))),tick,name,k))
    if errors:raise ValueError((len(errors),errors[:5],sorted(errors)[-4:]))
    d.update(transforms=len(checks),max_translation_error_mm=max(checks),carrier_checkpoints=len(arm['poses']),
             alternatives=[u.name for u in sc.view_layers],instances_per_build=len(objs))
    return d
def check():
    with tempfile.TemporaryDirectory(prefix='A350-R1-')as tmp:
        data=[pair(tmp),station(tmp)]
    print(data,flush=True)
    (ROOT/'mechanical'/'Options'/'Blender.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':check()
