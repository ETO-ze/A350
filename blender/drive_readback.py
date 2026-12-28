"""Reopen a saved .blend, then measure evaluated cable mesh rings.
Blender 5.0, background, factory-startup, auto-execution disabled.
"""
import sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from arm_scene import pose,frame
import numpy as np

def rings(p):
    v=np.arange(5,dtype=np.float64)[:,None]/5.
    u=1.-v
    base=np.stack((p[:-1,0],p[:-1,2],p[1:,1],p[1:,0]),1)
    return np.vstack([(np.hstack([u**3,3.*u*u*v,3.*u*v*v,v**3])@base).reshape(-1,3),p[-1,0]])
def interpolate(p,ix):
    a=min(int(ix),len(p)-2)
    return (1.-(ix-a))*p[a]+(ix-a)*p[a+1]
def raw(o,dg,cache):
    s=o.evaluated_get(dg)
    mesh=s.to_mesh()
    try:
        u=cache[o.name]
        assert len(mesh.vertices)*3==u.size,(o.name,u.size,len(mesh.vertices))
        mesh.vertices.foreach_get('co',u)
        # Blender 5.0 emits two cap rings before the sweep vertex range.
        return u.reshape(-1,10,3)[2:],np.array(s.matrix_world,dtype=np.float64)
    finally:s.to_mesh_clear()
def main():
    name=OUT/'A350-Drive.blend'
    bpy.ops.wm.open_mainfile(filepath=str(name),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert not any(o.library for o in sc.objects)
    assert sc.camera.name=='Drive   /   Full cycle'
    from drive_story import shot_at
    Q=np.asarray([a[1]for a in getdata('Q1C-Track')['animation']])
    focus=0.;camera_error=0.
    assert not any(x.animation_data and x.animation_data.drivers for x in bpy.data.shape_keys)
    objects={o['line_id']:o for o in sc.objects if 'line_id'in o}
    assert len(objects)==118 and len(bpy.data.shape_keys)==85
    assert sum('fitting'in o for o in sc.objects)==37
    assert sum('P0_id'in o for o in sc.objects)==22
    assert not {'K17-2','K16','K19'}&{o.get('ref')for o in sc.objects}
    d=getdata('Drive')
    with np.load(WORK/'Drive.npz')as src:b=dict(src)
    with np.load(WORK/'Drive-Check.npz')as expected:refs=dict(expected)
    assert d['leads'].keys()==objects.keys()
    cache={}
    for k,o in objects.items():
        n=b[k].shape[-3]
        cache[o.name]=np.empty(30*((n-1)*5+3),np.float32)
        assert abs(o.data.bevel_depth*2/K-d['leads'][k]['d'])<1.e-5
    all_ticks=range(0,d['ticks'],4)
    test='test'in sys.argv
    targets=[0,390,577,2350,3628,5072,7501,10741,10896]if test else all_ticks
    dg=bpy.context.evaluated_depsgraph_get()
    worst=(0.,'',0);radius=(0.,'',0);counts=0
    for tick in targets:
        pose(sc,frame(tick));dg.update()
        _,_,p,a,lens=shot_at(tick,Q,refs)
        cam=sc.camera
        cam_pos=np.array(cam.matrix_world.translation)/K
        camera_error=max(camera_error,float(np.linalg.norm(p-cam_pos)))
        axis=-np.array(cam.matrix_world)[:3,2]
        focus=max(focus,float(np.linalg.norm(a-cam_pos-np.linalg.norm(a-cam_pos)*axis)))
        assert abs(cam.data.lens-lens)<.001 and focus<.01 and camera_error<.01,(tick,cam.data.lens,lens,focus,camera_error)
        for k,o in objects.items():
            spec=d['leads'][k]
            u,M=raw(o,dg,cache)
            u=u.astype(np.float64)/K;M[:3,3]/=K
            centres=u.mean(axis=1)
            xyz=centres@M[:3,:3].T+M[:3,3]
            B=spec['bank']
            ctrl=interpolate(b[k],b[B][tick])if B else b[k]
            p=rings(ctrl)
            T=refs[d['frames'][k.split('/')[0]]][tick]
            delta=xyz-(p@T[:3,:3].T+T[:3,3])
            counts+=len(delta)
            worst=max(worst,(float(np.sqrt(np.max((delta*delta).sum(axis=1)))),k,tick))
            off=u-centres[:,None,:]
            radius=max(radius,(float(np.max(abs(np.sqrt((off*off).sum(axis=2))-spec['d']*.5))),k,tick))
        printline=(tick,worst,radius)
        if tick%400==0 or test:print(*printline,flush=True)
        assert worst[0]<.005 and radius[0]<.001,printline
    pkg=dict(file=name.name,sha256=hashlib.sha256(name.read_bytes()).hexdigest(),
        blender=bpy.app.version_string,autoexec=False,objects=len(sc.objects),native_keys=len(bpy.data.shape_keys),
        curves=len(objects),fittings=37,camera_max_mm=camera_error,aim_max_mm=focus,evaluated_frames=len(targets),readback_rings=counts,centre_mm_line_tick=worst,radius_mm_line_tick=radius,
        scope='Saved scene. Ring centroids and radii of evaluated Drive Beziers at each frame in world space vs playback tables. No physical wire clearance or fatigue inference.')
    print(pkg,flush=True)
    if not test:
        assert len(targets)==sc.frame_end==2725
        (ROOT/'assembly'/'Drive'/'Blender.json').write_text(json.dumps(pkg,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':main()
