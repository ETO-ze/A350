"""Reopen the isolated detail file and verify mesh, handles, cameras and lead screw motion."""
import sys,tempfile,shutil,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tap_scene import *
from strand_scene import controls
from bpy_extras.object_utils import world_to_camera_view
def read3(p,key):
    raw=np.empty(len(p)*3,np.float32)
    p.foreach_get(key,raw)
    return raw.reshape(-1,3).astype(float)/K
def check():
    d=source()
    path=OUT/'A350-Y11.blend'
    with tempfile.TemporaryDirectory(prefix='A350-Y11-')as tmp:
        f=Path(tmp)/path.name
        shutil.copyfile(path,f)
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        assert sc.frame_start==1 and sc.frame_end==395 and sc.render.fps==25
        assert abs(sc.unit_settings.scale_length-.1)<1.e-7 and sc['drawing_id']==d['drawing']
        assert not bpy.data.libraries and not any(bpy.utils.blend_paths(absolute=False,packed=False))
        assert not any(o.library or (o.animation_data and o.animation_data.drivers)for o in sc.objects)
        assert len(bpy.data.cameras)==len(SHOTS)==len(sc.timeline_markers)==8
        solidref={o['station_ref']:o for o in sc.objects if 'station_ref'in o}
        paths={o['path_id']:o for o in sc.objects if 'path_id'in o}
        assert len(solidref)==18 and len(paths)==52
        sc.frame_set(395)
        errors=[];count=0;nv=0
        def difference(v,w):
            assert v.shape==w.shape
            errors.append(float(np.linalg.norm(v-w,axis=1).max()))
            assert errors[-1]<.00008,errors[-1]
        for k,v in {**d['new'],**d['existing']}.items():
            o=solidref[k]
            p=read3(o.data.vertices,'co')
            q=np.array(o.matrix_world)
            # Socket orientation is arbitrary after 11.2 turns. Its axis is checked below.
            if k.startswith('Y11-M'):q[:3,:3]=np.eye(3)
            difference(p@q[:3,:3].T+q[:3,3]/K,np.array(v['v']))
            nv+=len(p)
            assert len(o.data.polygons)==len(v['f'])
        for k,v in d['leads'].items():
            o=paths[k]
            assert len(o.data.splines)==1 and abs(o.data.bevel_depth/K-v['d']/2.)<1.e-6
            assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<1.e-8
            points=o.data.splines[0].bezier_points
            for name,ref in zip(('co','handle_left','handle_right'),controls(np.array(v['t']))):
                difference(read3(points,name),ref)
            count+=len(points)
        assert count==4457
        def seen(o,expected):
            assert (not o.hide_viewport)==(not o.hide_render)==expected,(n,o.name,expected)
        prev={};pitch=[];stats=[]
        for n in range(1,396):
            sc.frame_set(n)
            shot=[r[1]for r in SHOTS if r[0]<=n][-1]
            assert sc.camera.name.endswith(shot),(n,sc.camera.name,shot)
            for k,o in paths.items():
                start=1 if 'C01'in k or k.startswith('Y11-')else 304 if k.endswith(('AX-01','AX-02'))else 345
                seen(o,n>=start)
            for k,o in solidref.items():
                when=1 if k in ('K17Y','Y11-H','Y11-L','M1')else 30 if k in d['new']else 304 if k=='K03'else 345
                seen(o,n>=when)
                if n<when:continue  # hidden meshes can keep a stale evaluated matrix
                p=np.array(o.matrix_world)[:3,3]/K
                if k.startswith('Y11-M'):
                    assert abs(p[0]+49.)<.00001 and abs(p[1]+(133.5 if k.endswith('1')else 100.5))<.00001
                    h=p[2]-45.20
                    twist=float(o.rotation_euler.z)
                    err=abs((min(5.60,h)-5.60)-twist/(4.*pi))
                    assert err<.00003,(n,k,err)
                    pitch.append(err)
                    if n>=293:assert abs(h)<.00001
                    elif n<=132:assert abs(h-42.)<.00001
                    if h<5.59:assert n>150 and solidref['K17Z'].location.length<1.e-8
                elif k=='K17Z'or k.startswith(('Y11-W','Y11-N')):
                    assert np.max(np.abs(p[:2]))<1.e-6
                    h=p[2]*(-1 if k.startswith('Y11-N')else 1)
                    if n>=dict(K=108,W=129,N=66)['K'if k=='K17Z'else k[4]]:assert abs(h)<.00001
                else:continue
                assert -.00001<=h<=prev.get(k,42.)+.00001,(n,k,h)
                prev[k]=h
            if n in [1,30,108,129,150,188,229,263,293,304,345,395]:
                stats.append([n,shot,sum(not o.hide_render for o in solidref.values()),sum(not o.hide_render for o in paths.values())])
        projections={}
        for t,k,_,_,width,aspect in SHOTS:
            sc.frame_set(t)
            cam=sc.camera
            sc.render.resolution_x=2160;sc.render.resolution_y=round(2160/aspect/2)*2
            cam.data.ortho_scale=K*width
            points={'H':(-51.4,-118.7,42.90),'L':(-46.6,-111.9,42.90),
                'key':(-49.,-127.25,43.85),'cap':(-49.,-117.,44.65),'mouth':(0.,-69.5,35.20),
                'M1':(.57,-35.,35.207),'M4':(-83.,-117.,72.),'B':(-19.90,-120.5,47.83),
                'arm':(0.,-117.,56.),'base':(-76.,-99.,40.),'nut':(-49.,-100.5,21.8),
                'screw':(-49.,-133.5,88.7),'washer':(-49.,-100.5,69.),'lid':(-49.,-117.,61.65)}
            projections[k]={}
            for label,p in points.items():
                x,y,z=world_to_camera_view(sc,cam,V(p))
                if z>0 and 0.<x<1. and 0.<y<1.:projections[k][label]=[round(x,6),round(1-y,6)]
        report=dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),drawing_id=d['drawing'],
            frames=ENDS,shots=len(SHOTS),vertices=nv,profiles=len(paths),hardware=len(solidref),nodes=count,handles=2*count,
            max_geometry_error_mm=round(max(errors),9),max_pitch_error_mm=round(max(pitch),9),
            sequence=stats,projected_marks=projections,
            scope='Blender control points and underlying mesh vertices. Optional visual bevel, thread flank, fitting pressure, hand motions, wire feed, tools and deformation excluded.')
        (OUT/'A350-Y11-Checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print('PASS',len(solidref),count,nv,ENDS,max(errors),max(pitch))
if __name__=='__main__':check()
