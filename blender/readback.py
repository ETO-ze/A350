"""Open saved files with --disable-autoexec and verify dependencies, scale, cameras, animation."""
import bpy,json,sys,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sc=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name.startswith("A350-")
def bounds(sd,items):
    # Camera-relative bounding projections, over object boxes (conservative at fillets).
    from mathutils import Matrix
    dg=bpy.context.evaluated_depsgraph_get();cam=sd.camera.evaluated_get(dg)
    projection=cam.calc_matrix_camera(dg,x=sd.render.resolution_x,y=sd.render.resolution_y)
    M=projection @ cam.matrix_world.inverted()
    import numpy as np
    pts=np.concatenate([((np.asarray(M@o.matrix_world))@corners.T).T for o,corners in items])
    assert np.all(pts[:,3]>.0)
    p=pts[:,:2]/pts[:,3:4]
    return [round(w,5)for w in [*p.min(axis=0),*p.max(axis=0)]]
def project(items,frames):
    import numpy as np
    result=[]
    for frame in frames:
        sc.frame_set(frame)
        box=bounds(sc,items);result.append(box)
    a=np.array(result)
    return [min(u) for u in a[:,:2].T]+[max(u)for u in a[:,2:4].T]
def objects(objs):
    import numpy as np
    return [(o,np.c_[np.array(o.bound_box),np.ones(8)])for o in objs if o.type in ['MESH','CURVE','FONT']and not o.hide_select]
def main():
    assert abs(sc.unit_settings.scale_length-.1)<1e-6
    assert not list(bpy.utils.blend_paths(absolute=False,packed=False))
    for i in bpy.data.images:
        assert i.packed_file and i.size[0]>0 and i.size[1]>0,i.name
        for f in i.packed_files:assert f.filepath.startswith('//'),(i.name,f.filepath)
    d={'file':p.name,'objects':len(bpy.data.objects),'packed_images':len(bpy.data.images),
        'external_dependencies':0,'frame_range':[sc.frame_start,sc.frame_end],'framerate':sc.render.fps,
        'embedded_scripts':len(bpy.data.texts),'cameras':len(bpy.data.cameras),'keyed_actions':len(bpy.data.actions)}
    print('File',d,flush=True)
    assert d['embedded_scripts']==0
    if p.stem in ('A350-Control','A350-Patch'):
        d.update(components=sum('Designator'in o for o in bpy.data.objects),
            structure=sum('ref'in o for o in bpy.data.objects),
            bundles=sum('cut_plane_length_mm'in o for o in bpy.data.objects))
        assert d['components']==510 and d['structure']==(109 if p.stem=='A350-Control'else 190) and d['bundles']==23
        if p.stem=='A350-Patch':
            d['field_cores']=sum('terminal_block'in o for o in bpy.data.objects)
            assert d['field_cores']==44
        assert d['packed_images']==12
        assert sc.frame_end==230
        d['camera_ndc']=project(objects(bpy.data.objects),list(range(1,231,4))+[230])
    else:
        from mathutils import Matrix
        reference=json.loads((root/'blender'/'PoseAudit.json').read_text(encoding='utf8'))
        worst=0.
        for frame,expected in reference['samples'].items():
            t=float(frame);sc.frame_set(int(t),subframe=t-int(t))
            for name,M in expected.items():
                actual=bpy.data.objects[name].matrix_world
                worst=max(worst,max(abs(actual[i][j]-M[i][j])for i in range(3)for j in range(4)))
        W=json.loads((root/'blender'/'WireAudit.json').read_text(encoding='utf8'))
        wire=0.
        for f,g in W.items():
            t=float(f);sc.frame_set(int(t),subframe=t-int(t))
            for k,ref in g.items():
                o=bpy.data.objects['Line   |   '+k]
                pt=o.data.splines[0].points
                for pos,x in zip((0,len(pt)//2,-1),ref):
                    wire=max(wire,(Vector(pt[pos].co[:3])-.01*Vector(x)).length)
        assert wire<1.e-4,wire
        d['wire_pose_error_BU']=round(wire,8)
        d['machined_and_bought']=sum('ref'in o for o in bpy.data.objects)
        d['harnesses']=sum('harness_id'in o for o in bpy.data.objects)
        d['moving_harnesses']=sum('harness_id'in o and o.data.animation_data is not None for o in bpy.data.objects)
        if p.stem=='A350-Station-Vision':
            assert d['machined_and_bought']==462
            d['marker_count']=sum(o.name.startswith('Aruco 4x4')for o in bpy.data.objects)
            assert d['marker_count']==10,d
        assert d['harnesses']>=28 and d['moving_harnesses']>=6
        d['key_pose_error_BU']=round(worst,8)
        assert worst<1e-4
        d['camera_ndc']=project(objects(bpy.data.objects),list(range(1,sc.frame_end+1,26))+[sc.frame_end])
    print('Projected',d['camera_ndc'],flush=True)
    assert max(map(abs,d['camera_ndc']))<1.0001
    (root/'blender'/(p.stem+'-Checks.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
