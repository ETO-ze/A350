"""Reopen the exact Flip99 scene, verify pose and geometry, then render unique states."""
import csv
from pathlib import Path
import sys
import json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from flip_scene import *


def validate(report=False):
    bpy.ops.wm.open_mainfile(filepath=str(BLEND),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    code=sha(BLEND)
    assert sc.frame_end==LAST and sc.render.fps==25 and sc.render.resolution_percentage==100
    p,arr=index()
    packed=[img for img in bpy.data.images if img.type=='IMAGE' and img.packed_file]
    assert len(packed)==12
    objects={o['F99']:o for o in sc.objects if 'F99' in o}
    assert len(objects)==38+510+187
    total,worst=0,0.
    for tag,r in p['index'].items():
        m=objects[tag].data
        v=np.zeros(3*r['vertices'],np.float32)
        m.vertices.foreach_get('co',v)
        idx=np.zeros(3*r['faces'],np.int32)
        m.loops.foreach_get('vertex_index',idx)
        assert np.array_equal(idx.reshape((-1,3)),arr['f'+r['index']])
        worst=max(worst,np.max(np.abs(v.reshape(-1,3).astype(float)/K-arr['v'+r['index']])))
        total+=r['vertices']
        if tag.endswith('-PCB'):
            assert len(m.materials)==3 and len(m.uv_layers)==1
            uv=np.empty((len(m.loops),2),np.float32)
            m.uv_layers[0].data.foreach_get('uv',uv.ravel())
            assert abs(uv-v.reshape(-1,3)[idx,:2]/.99).max()<.000001
    assert worst<.00002
    origins={}
    for label,parts in p['boards'].items():
        for r in parts:
            key=label+'/'+r['Designator']
            origins[key]=[float(r[k])for k in ('Body_center_X_mm','Body_center_Y_mm',
                          'Z_min_mm' if r['Layer']=='Top' else 'Z_max_mm')]
            for pin,x,y,d,length,net in r['leads']:
                name=label+'/'+pin
                origins[name]=[x,y,0.]
                assert objects[name]['net']==net
                assert abs(objects[name]['slot_mm']-length)<.00001
    assert len(origins)==697
    origin_error=max(float(np.max(abs(np.array(objects[k].location)/K-np.array(pt)))) for k,pt in origins.items())
    assert origin_error<.00002
    # A single carrier moves all items. Inspect each object's saved parent, static
    # local placement and hide keys at every shot, plus every evaluated turn pose.
    parent=objects['B-Frame'].parent
    assert all(o.parent==parent for o in objects.values())
    schedule={}
    for name,o in objects.items():
        assert not o.constraints and not o.parent.constraints
        for act in (o.animation_data.action,):
            for layer in act.layers:
                for strip in layer.strips:
                    for channel in strip.channelbags:
                        for curve in channel.fcurves:
                            if curve.data_path.startswith('hide_'):
                                continue
                            assert name.startswith('T-') and curve.data_path=='location' and curve.array_index==2
    edge=1.
    delta=0.
    lower=1e3
    last=None
    timeline=[]
    for i in range(1,LAST+1):
        sc.frame_set(i)
        name,start,label,mode,_,_,_=shot(i)
        cam=sc.camera
        assert cam.name=='F99 / '+name,(i,name,cam.name)
        z,angle=motion(i)
        tr=np.array(parent.matrix_world)
        expected=np.array(world((0.,0.,0.),i))
        expected_axis=np.array([[cos(angle),0.,sin(angle)],[0.,1.,0.],[-sin(angle),0.,cos(angle)]])
        delta=max(delta,np.max(abs(tr[:3,3]/K-expected)),100*np.max(abs(tr[:3,:3]-expected_axis)))
        if mode=='turn' and 0.<angle<pi:
            assert abs(z-85.9)<.00001
            lower=min(lower,z-abs(69.*sin(angle))-abs(27.9*cos(angle)))
        if i==start:
            schedule[name]=[key for key,o in objects.items() if visible(key,o['which'],o['kind'],i)]
            selected=set(schedule[name])
        for tag,ob in objects.items():
            assert (not ob.hide_render)==(tag in selected) and ob.hide_render==ob.hide_viewport,(i,tag)
        for tag in p['index']:
            ob=objects[tag]
            delta=max(delta,abs(ob.location.z/K-shift(tag,i)))
        if name not in CLOSE:
            bottom,top=-20.6,(70.75 if mode=='explode'else 23.8 if mode=='low' else 35.2)
            corner=np.array([world((x,y,w),i)for x in (-19.5,118.5) for y in (-19.5,118.5)for w in (bottom,top)])
            m=np.array(cam.matrix_world)
            uv=((corner*K-m[:3,3])@m[:3,:3])[:,:2]/cam.data.ortho_scale
            edge=min(edge,.5-np.max(abs(uv)*[1.,1.5]))
        state=(name,tuple(tr[:3,:].ravel()),cam.data.ortho_scale)
        if state!=last:
            use=i
        last=state
        timeline.append([i,round((i-1)/25,3),list(schedule).index(name)+1,name,label,mode,
                         len(schedule[name]),round(z,6),round(180*angle/pi,6),use])
    assert delta<.0001 and edge>.045 and lower>11.,(delta,edge,lower)
    assert len(schedule)==len(SHOTS)==len(TITLES)
    assert len(schedule['S2'])==34+2+1+366+79 and len(schedule['FIO'])==34+2+1+144+108
    assert len(schedule['Low'])==25+1+1+343
    distinct=len({r[-1]for r in timeline})
    result=dict(blender=bpy.app.version_string,sha256=code,sources=p['source'],frames=LAST,shots=len(SHOTS),fps=25,
                duration_s=LAST/25,distinct_renders=distinct,verified_placement_origins=len(origins),packed_textures=len(packed),
                cad_and_mark_vertices=total,max_local_vertex_error_mm=float(worst),max_origin_error_mm=origin_error,
                max_pose_error_at_100mm_mm=float(delta),whole_frame_edge_margin=float(edge),lift_mm=58.,
                continuous_turn_bounding_box_table_gap_mm=round(85.9-math.hypot(69.,27.9),5),
                objects_per_shot={k:len(v)for k,v in schedule.items()},
                excludes='Hands, fastener torques, tip/temperature and real adhesive response. Component shapes and lead lengths are visual only.')
    print('checked',distinct,total,delta,edge,flush=True)
    out=FOLDER/'Assembly/Blender.json'
    if report:
        out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
    else:
        assert json.loads(out.read_bytes())['sha256']==code
    seq=DIR/code[:12]
    seq.mkdir(parents=True,exist_ok=True)
    with (seq/'frames.csv').open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([['frame','time','shot','camera','board','pose','objects','pivot_z_mm',
                                                    'turn_y_deg','image_frame'],*timeline])
    return sc,seq,timeline


def run(args):
    sc,path,rows=validate('report' in args)
    if 'frames' not in args:
        return
    use_device(sc)
    sc.render.resolution_x,sc.render.resolution_y=SIZE
    sc.render.resolution_percentage=100
    sc.render.threads_mode='FIXED'
    sc.render.threads=5
    sc.cycles.samples=20
    sc.cycles.max_bounces=5
    for r in rows:
        i=r[0]
        if i!=r[-1]:
            continue
        out=path/f'{i:04d}.png'
        if out.exists() and out.stat().st_size>40000 and out.read_bytes().endswith(b'IEND\xaeB\x60\x82'):
            continue
        sc.frame_set(i)
        sc.render.filepath=str(out)
        bpy.ops.render.render(write_still=True)
        print('frame',i,r[3],flush=True)


if __name__=='__main__':
    run(sys.argv[sys.argv.index('--')+1:])
