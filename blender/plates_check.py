"""Re-open the saved assembly book with autoexec disabled. Test both positions."""
import sys,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core import *
import numpy as np
from plates import arrays,ASPECT

def check():
    d=getdata('book')
    work=ROOT/'assembly'
    v=json.loads((work/'Views.json').read_text(encoding='utf8'))
    assert v==d['views'] and len(v)==len(bpy.data.scenes)
    bad=[str(p)for p in bpy.utils.blend_paths(absolute=True,packed=False)if p]
    assert not bad,bad
    report=dict(source=Path(bpy.data.filepath).name,blender=bpy.app.version_string,external=bad,
                scenes=len(v),frames=[1,2],positions=0,chapters=[],covered={})
    sets={k:set()for k in d['model']}
    for page,sc in zip(v,sorted(bpy.data.scenes,key=lambda s:s.name)):
        no=page['no']
        bpy.context.window.scene=sc
        assert sc.name.startswith(no) and sc.camera in sc.objects.values()
        assert sc['Operations']=='  '.join('OP-'+k for k in page['steps'])
        assert sc.frame_start==1 and sc.frame_end==2 and sc.use_fake_user
        assert abs(sc.unit_settings.scale_length-.1)<1e-7
        assert sc.render.resolution_x/sc.render.resolution_y==ASPECT
        kit=page['kit']
        src={i['id']:i for i in d['model'][kit]['items']}
        g={n:group['offset']for group in page['groups']for n in group['objects']}
        obs={o['ref']:o for o in sc.objects if 'ref'in o}
        assert len(obs)==sum('ref'in o for o in sc.objects)
        assert set(obs)==set(g)
        sets[kit]|=set(obs)
        err=0.;rot=0.;edge=1.
        for f in [1,2]:
            sc.frame_set(f);bpy.context.view_layer.update()
            cam=sc.camera;R=np.asarray(cam.matrix_world);frame=cam.data.ortho_scale
            for n,o in obs.items():
                assert src[n]['part']==o['part'] and o.type=='MESH'
                T=np.array(src[n]['T'])
                M=np.array(o.matrix_world)
                off=g[n]if f==1 else np.zeros(3)
                err=max(err,float(np.linalg.norm(M[:3,3]/K-(T[:3,3]+off))))
                rot=max(rot,float(np.max(np.abs(T[:3,:3]-M[:3,:3]))))
                report['positions']+=1
            p=(np.vstack([arrays(o)for o in sc.objects if o.type=='MESH'])-R[:3,3])@R[:3,:3]
            edge=min(edge,float(.5-np.abs(p[:,:2]*[1,ASPECT]/frame).max()))
            assert np.min(-p[:,2])>cam.data.clip_start and np.max(-p[:,2])<cam.data.clip_end
        assert err<.001 and rot<1e-5 and edge>.01,(no,err,rot,edge)
        report['chapters'].append(dict(no=no,name=page['title'],parts=len(g),ops=page['steps'],
             max_error_mm=round(err,7),max_rotation_entry_error=round(rot,8),frame_margin_pct=round(100*edge,3)))
    for k,group in [('arm','arm'),('patch','panel')]:
        with (work/(group+'-instances.csv')).open(encoding='utf-8-sig')as f:
            ids=set(a[1]for a in list(csv.reader(f))[1:])
        assert not ids-sets[k],ids-sets[k]
        report['covered'][group]=dict(instances=len(ids),extra=sorted(sets[k]-ids))
    (OUT/'A350-Assembly-Checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(report['scenes'],'scenes',report['positions'],'positions',report['covered'])
if __name__=='__main__':check()
