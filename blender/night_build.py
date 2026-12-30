"""Blender 5.0, factory startup. Build two independent native films.

Only the programme copy is re-indexed. It keeps all 85 deformation
channels live. No expressions, handlers or camera-facing robot proxies.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from night_story import *
from core import *
from night_story import view as shot_lens
from arm_scene import key
import night_lot
from drive_scene import scalar


def read_points(fc):
    xyz=np.empty(len(fc.keyframe_points)*2,dtype=np.float32)
    fc.keyframe_points.foreach_get('co',xyz)
    return xyz.reshape(-1,2)


def setpoints(fc,which,values):
    points=fc.keyframe_points
    y=np.column_stack((which,values)).astype(np.float32)
    points.clear()
    points.add(len(y))
    points.foreach_set('co',y.ravel())
    interp=np.ones(len(y),np.uint8)
    interp[np.isin(which,np.array(STARTS[1:-1])-1)]=0
    points.foreach_set('interpolation',interp)
    fc.update()
    assert len(points)==len(y)


def packed_keys(action):
    return action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves


def cut(sc):
    for m in list(sc.timeline_markers):sc.timeline_markers.remove(m)
    for o in list(sc.objects):
        if o.type=='CAMERA':bpy.data.objects.remove(o,do_unlink=True)
    times=np.array(clips(),float)/4.+1.
    assert len(times)==TOTAL
    output=np.arange(1,TOTAL+1)
    saved=after=actions=channels=0
    for bank in (bpy.data.shape_keys,bpy.data.objects):
        for owner in bank:
            a=owner.animation_data
            if not a or not a.action:continue
            assert a.action.users==1 and not a.drivers and not a.nla_tracks,owner.name
            actions+=1
            for fc in packed_keys(a):
                assert not fc.modifiers
                pts=read_points(fc)
                assert len(pts)>0 and np.all(np.diff(pts[:,0])>0.)
                channels+=1
                saved+=len(pts)
                y=np.interp(times,pts[:,0],pts[:,1])
                # Only collapse constant plateaux. Include the identical
                # poses at shot boundaries as holds, not in-betweens.
                d=np.diff(y)!=0.
                k=np.r_[True,d]|np.r_[d,True]
                if not d.any():
                    k[:]=False;k[0]=True
                else:
                    k[np.array(STARTS[1:-1])-2]=True
                    k[np.array(STARTS[1:-1])-1]=True
                setpoints(fc,output[k],y[k])
                after+=int(k.sum())
                r=read_points(fc)
                assert np.max(abs(np.interp(output,r[:,0],r[:,1])-y))<.00001
    print('Retimed',actions,channels,saved,after,flush=True)
    assert actions==98 and channels==3388,(actions,channels)
    sc.frame_start=1
    sc.frame_end=TOTAL
    sc.render.resolution_x,sc.render.resolution_y=VW,VH
    sc['cut_map']='simulation/data/Lab.csv'
    sc['source_frame']='T = 100 Hz source ticks. Cuts hold to the last frame. First 8 s are a held pose.'
    for j,(n,_,_,_,_)in enumerate(TAKES):
        sc.timeline_markers.new('%02d   /   '%(j+1)+n,frame=STARTS[j])
    return after


def push(owner,data,vals):
    owner.keyframe_insert(data,frame=1.)
    fc=next(f for f in packed_keys(owner.animation_data)if f.data_path==data)
    setpoints(fc,np.arange(1,len(vals)+1),vals)


def film_camera(sc):
    timeline=track()
    data=[shot_lens(f,timeline)for f in range(1,TOTAL+1)]
    x=camera('A350     /     Laboratory',data[0][0],data[0][1],coll('98   |   Camera   /   3 by 4'),data[0][2])
    x.data.dof.use_dof=True
    x.data.sensor_fit='HORIZONTAL'
    x.data.clip_end=390.
    x.data.passepartout_alpha=1.
    x.data.dof.aperture_blades=9
    x.data.dof.aperture_ratio=1.018
    x.rotation_mode='QUATERNION'
    t=np.arange(1,TOTAL+1)
    p=np.array([V(u[0])for u in data])
    r=np.array([(V(u[1])-V(u[0])).to_track_quat('-Z','Y')for u in data])
    for i in range(1,len(r)):
        if r[i-1]@r[i]<0:r[i]*=-1.
    for j in range(3):key(x,'location',j,t,p[:,j])
    for j in range(4):key(x,'rotation_quaternion',j,t,r[:,j])
    for fc in packed_keys(x.animation_data):
        for pt in fc.keyframe_points:
            if int(pt.co[0])+1 in STARTS[1:-1]:pt.interpolation='CONSTANT'
    push(x.data,'lens',[u[2]for u in data])
    push(x.data,'dof.aperture_fstop',[u[3]for u in data])
    push(x.data,'dof.focus_distance',[u[4]*K for u in data])
    sc.camera=x


def full_lens(sc):
    # Same 109 s programme and six-axis angles. Focus on the programmed
    # point at each frame, never on the nearest piece of the harness.
    from q26_cell_story import camera_at,CUTS
    from night_rig import motion
    _,arrays=motion()
    q=arrays['q'];ref={k:arrays['F'+k]for k in ('T1','T2','6')}
    ref['L22']=arrays['L22']
    dof=sc.camera.data.dof
    dof.use_dof=True;dof.aperture_blades=9
    for t in range(0,len(q),4):
        i,n,p,a,l=camera_at(t,q,ref)
        dist=np.linalg.norm(a-p)
        dof.focus_distance=dist*K
        dof.aperture_fstop=max(.46,min(1.9,543./dist))
        for path in ('focus_distance','aperture_fstop'):dof.keyframe_insert(path,frame=1+t//4)
    starts={u[0]//4 for u in CUTS[1:]}
    for f in packed_keys(sc.camera.data.animation_data):
        for pt in f.keyframe_points:
            pt.interpolation='CONSTANT'if int(pt.co[0])in starts else 'LINEAR'
    sc.render.resolution_x,sc.render.resolution_y=BW,BH


def build(full,temporary=False):
    assert bpy.app.background
    ref=json.loads((REF/'Blender.json').read_bytes())
    assert sha(SRC)==ref['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(SRC),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert len(sc.objects)==ref['actors'] and sc.frame_end==FRAMES and sc.render.fps==FPS
    if full:full_lens(sc)
    else:
        cut(sc)
        film_camera(sc)
    group=night_lot.build(sc)
    print('set pieces',len(group.all_objects),'film',len(sc.objects),flush=True)
    sc.name='A350     /     Lab     /     '+('Full'if full else 'Portrait')
    sc['scope']='Physical appearance study. Shop and lights are set dressing only. The supplied STEP contains the actual mechanical assembly. Clamp geometry, purchased interfaces and S48 remain subject to validation.'
    sc['A350_source']=ref['sha256']
    sc['A350_model']=ref['station_sha256']
    sc['A350_motion']=sha(PATH)
    sc['film']='Dry lab, physically shaded CG. No footage, AI backdrop, product photography or reference-video frames.'
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.compression=12
    sc.cycles.samples=42 if not full else 28
    sc.cycles.use_denoising=True
    sc.cycles.use_animated_seed=False
    sc.cycles.max_bounces=5
    sc.cycles.sample_clamp_indirect=1.95
    sc.cycles.adaptive_threshold=.029 if not full else .034
    sc.render.use_persistent_data=True
    sc.render.use_motion_blur=False
    sc.frame_set(880 if full else 152)
    sc.render.filepath='//renders/'+('Full-'if full else'Lab-')
    view(sc)
    sc.cycles.device='CPU'
    bpy.context.preferences.filepaths.save_version=0
    assert not any(o.library for o in sc.objects)
    assert len(bpy.data.images)==18 and all(i.packed_file for i in bpy.data.images)
    TMP.mkdir(parents=True,exist_ok=True)
    dest=EXTRA if full else FILE
    if temporary:dest=TMP/dest.name
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=True)
    print(sha(dest),dest,flush=True)


if __name__=='__main__':build('full'in sys.argv,'temp'in sys.argv)
