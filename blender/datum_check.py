"""Re-open the packed inspection model, validate static references and every keyed stroke."""
import sys,hashlib,gzip,json,math
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from datum_scene import DIRECT,MODEL,VIEWS,STILLS
from core import getdata,K
from bpy_extras.object_utils import world_to_camera_view

def main():
    src=DIRECT.parents[1]/'blender'/'A350-D61.blend'
    data=getdata('datum')
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    h=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    assert data['source']==sc['source_sha256']==h
    assert abs(sc.unit_settings.scale_length-.1)<1.e-6 and sc.render.fps==25
    assert sc.frame_start==1 and sc.frame_end==220
    assert len(data['objects'])==12 and len(sc.timeline_markers)==5
    assert not any(i.filepath and not i.packed_file for i in bpy.data.images)
    error=0.;pitch=0.;min_border=1.
    solids={};vertices={}
    sc.frame_set(1)
    for a,srcmesh in data['objects'].items():
        o=bpy.data.objects[a];solids[a]=o
        assert o['source_name']==a and o.type=='MESH'and len(o.data.polygons)==len(srcmesh['triangles'])
        v=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',v)
        vertices[a]=v.reshape(-1,3)
        mat=np.array(o.matrix_world);v=vertices[a]@mat[:3,:3].T+mat[:3,3]
        dev=np.max(np.abs(v/K-np.array(srcmesh['vertices'])))
        error=max(error,float(dev))
        assert dev<.0001,(a,dev)
    for t in range(1,221):
        sc.frame_set(t)
        view=next(v[0]for v in reversed(VIEWS)if t>=v[1])
        assert sc.camera.name=='D61 | '+view
        projection=sc.camera.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=1440,y=1200)@sc.camera.matrix_world.inverted()
        plate_z=solids['D61'].location.z/K
        for name,o in solids.items():
            assert o.hide_render==o.hide_viewport==(view=='Keys'and name!='D61')
            if o['role']=='use':
                gap=o.location.z/K
                assert gap>=plate_z-1.e-5 and (plate_z<1.e-5 or gap>=28.99)
                pitch=max(pitch,abs(.7*o.rotation_euler.z/(2*math.pi)-min(6.,gap)))
            if not o.hide_render and view!='Keys':
                # The empty corners of a four-lobed gauge's bounding box
                # are not on the assembly. Project all original triangles.
                proj=np.array(projection@o.matrix_world)
                clip=vertices[name]@proj[:,:3].T+proj[:,3]
                assert np.all(clip[:,3]>0.)
                min_border=min(min_border,float((1.-np.max(abs(clip[:,:2]/clip[:,3:])))/2.))
        if view=='Keys':
            for u in [-26.,26.]:
                for x in [-3.75,3.75]:
                    pt=world_to_camera_view(sc,sc.camera,__import__('mathutils').Vector(((u+x)*K,0,22*K)))
                    assert .06<=pt.x<=.94 and .06<=pt.y<=.94
    print('gauge',error,pitch,min_border,flush=True)
    assert pitch<.0001 and min_border>.004
    info=dict(blender=bpy.app.version_string,step_sha256=h,blend_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
              frames=220,parts=12,rate=25,markers=5,illustrations=STILLS,
              max_mesh_position_difference_mm=round(error,9),max_illustrative_pitch_difference_mm=round(pitch,8),
              projected_vertex_margin_except_detail=round(min_border,7),
              scope='Reopened animation. Screws shown together for clarity. No torque or material behaviour.')
    (DIRECT/'Scene.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
