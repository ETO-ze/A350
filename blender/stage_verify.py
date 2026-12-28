"""Re-open the saved Blender file. Compare the two poses to the export mesh in mm."""
import sys, json, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import bpy
import numpy as np
import stage_data as data
from core import K

def main():
    doc,geo=data.get()
    scenes={sc['station']:sc for sc in bpy.data.scenes}
    assert len(scenes)==len(bpy.data.scenes)==len(doc['views'])==47
    seen={};numbers=[];position=local=angular=scale=optical=0.
    for record in doc['views']:
        no=record['no'];sc=scenes[no]
        bpy.context.window.scene=sc
        assert sc['source_sha256']==doc['step'] and (sc.frame_start,sc.frame_end)==(1,2)
        objs={o['STEP']:o for o in sc.objects if o.type=='MESH'}
        poses={k:np.array(g['xyz'],dtype=float)for g in record['groups']for k in g['bodies']}
        assert poses.keys()==objs.keys() and len(objs)==sum(o.type=='MESH'for o in sc.objects)
        numbers.append([no,len(objs),sum(int(any(v))for v in poses.values())])
        print('CHECK',no,numbers[-1],flush=True)
        for k,o in objs.items():
            assert o.data['STEP']==k and not o.hide_render and not o.modifiers
            if k in doc['work']:
                op,card,bag=doc['work'][k]
                assert (o['Work'],o['Card'],o.get('Bag',''))==(op,card,bag or '')
            else:assert 'trial' in o
            if k not in seen:
                raw=geo[k][0]
                ctr=(raw.min(axis=0)+raw.max(axis=0))*.5
                expect=np.unique(raw,axis=0)
                xy=np.empty(len(o.data.vertices)*3,np.float32)
                o.data.vertices.foreach_get('co',xy)
                err=np.max(np.abs(xy.reshape(-1,3).astype(float)/K+ctr-expect))
                local=max(local,float(err))
                seen[k]=ctr,o.data,len(expect)
            assert seen[k][1]==o.data
        for frame in (1,2):
            sc.frame_set(frame);bpy.context.view_layer.update()
            for k,o in objs.items():
                M=np.array(o.matrix_world)
                assert np.abs(M[:3,:3]-np.eye(3)).max()<1e-7
                loc=seen[k][0]+(poses[k] if frame==1 else 0.)
                position=max(position,float(np.abs(M[:3,3]/K-loc).max()))
            cam=sc.camera
            P,span,c=data.field(record,geo,frame==2)
            M=np.array(cam.matrix_world)
            assert cam.data.type=='ORTHO'
            angular=max(angular,float(np.abs(M[:3,:3].T-P).max()))
            scale=max(scale,abs(cam.data.ortho_scale/K/span-1))
            optical=max(optical,float(np.abs(M[:3,3]/K-(c+P[2]*span*2.5)).max()))
    assert len(seen)==len(geo)==2105
    print('ERRORS',local,position,angular,scale,optical,flush=True)
    assert local+position<.001 and angular<.00001 and scale<.00001 and optical<.005
    report=dict(blender=bpy.app.version_string,blend_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        step_sha256=doc['step'],scenes=len(scenes),poses=2*len(scenes),meshes=len(seen),
        step_shapes=len(geo)-len(doc['probes']),checks_and_tails=len(doc['probes']),
        vertices=sum(a[2]for a in seen.values()),instances=sum(a[1]for a in numbers),
        max_local_vertex_axis_error_mm=round(local,9),max_translation_axis_error_mm=round(position,9),
        max_camera_position_axis_error_mm=round(optical,9),max_basis_error=round(angular,9),
        max_ortho_relative_error=round(scale,9),scene_instances_moved=numbers,
        scope='Welded display vertices and instance positions checked against tessellated geometry. No collision or trajectory test.')
    (data.ROOT/'assembly/Drive/Stages/Blender.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('Matched both frames of all scenes.')
if __name__=='__main__':main()
