"""Open the saved bench BLEND without scripts. Inspect every camera and motion frame."""
from pathlib import Path
import json,hashlib
import bpy,numpy as np

ROOT=Path(__file__).resolve().parents[1]
def main():
    src=ROOT/'blender'/'A350-Dock.blend'
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert (sc.frame_start,sc.frame_end,sc.render.fps)==(1,150,25)
    assert sc.render.resolution_x==1920 and sc.render.resolution_y==1080
    meshes=[o for o in sc.objects if o.get('part')]
    assert len(meshes)==18
    points={}
    original={}
    moved={'Lift / '+k for k in ('JG2','EX1','EX2','M03')}
    for ob in meshes:
        a=np.empty(len(ob.data.vertices)*3,np.float32)
        ob.data.vertices.foreach_get('co',a)
        points[ob.name]=a.reshape((-1,3))
    witness={}
    last=-1.
    names=['Bench','Screw','Face','Pilot','Lift']
    groups=[None,'Screw','Screw','Pilot','Lift']
    frames=sc.frame_end
    for t in range(1,frames+1):
        sc.frame_set(t)
        cam=sc.camera
        i=(t-1)//25 if t<=100 else 4
        assert cam.name.endswith(names[i]) and cam.data.type=='ORTHO'
        w=cam.data.ortho_scale
        m=np.asarray(cam.matrix_world.inverted())
        nearest=1.
        for ob in meshes:
            key=ob.name
            hidden=not(groups[i]is None or key.startswith(groups[i]+' /'))
            assert ob.hide_render==ob.hide_viewport==hidden,(ob.name,t)
            A=np.asarray(ob.matrix_world)
            if t==1:original[key]=A.copy()
            delta=(A-original[key])*100.
            if key in moved:
                dist=delta[2,3]
                delta[2,3]=0
                if key=='Lift / M03':step=dist
            assert abs(delta).max()<1e-6
            if hidden:continue
            R=m@A
            P=points[key]@R[:3,:3].T+R[:3,3]
            assert P[:,2].max() < -cam.data.clip_start and P[:,2].min()>-cam.data.clip_end
            edge=.5-abs(P[:,:2]/[w,w*9./16.]).max()
            nearest=min(nearest,edge)
        for key in moved:
            assert abs((bpy.data.objects[key].matrix_world[2][3]-original[key][2,3])*100-step)<.0001
        assert last-1e-5<=step<=20.0801 and (t>110 or abs(step)<1e-6)
        last=step
        assert nearest>.008,(t,nearest)
        info=witness.setdefault(names[i],dict(frames=0,edge=1.))
        info['frames']+=1
        info['edge']=min(info['edge'],round(float(nearest),6))
    assert abs(step-20.08)<.0001
    out=dict(scene=src.name,sha256=hashlib.sha256(src.read_bytes()).hexdigest(),meshes=len(meshes),frames=frames,
             cameras=witness,travel_mm=round(float(last),5),scope='Dry bench illustration. Unmodified mesh vertices, visibility cuts and rigid pull. No OEM hardware or actuator.')
    (ROOT/'mechanical'/'Interface'/'Dock'/'Blender.json').write_text(
        json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(out)
if __name__=='__main__':main()
