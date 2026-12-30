"""Build an isolated W01 service scene and an H3 cold mockup.

The two scenes are separate assembly states, not one live program.
The service camera timeline is 1-599. The stripped rig is 600-1450.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assist_scene import read,datum,install,NAME,SRC
from assist_story import *
from arm_scene import key,pose,frame
from core import *
import numpy as np


def direct(sc,rig,table):
    cams=coll('Director   /   '+sc.name[:2])
    # All actions are native. No runtime script or external timeline required.
    for i,(name,t,where,at,lens)in enumerate(SHOTS):
        if not sc.frame_start<=t<=sc.frame_end:continue
        cam=camera('Fit   /   '+name,where,at,cams,lens)
        cam.parent=rig['1']
        point=sc.timeline_markers.new('%02d  %s'%(i+1,TITLES[i][0]),frame=t)
        point.camera=cam
        if t==sc.frame_start:sc.camera=cam
    sc.render.filepath='//renders/S48-Fit-'
    sc.render.resolution_x,sc.render.resolution_y=SIZE
    sc.render.resolution_percentage=100
    sc.render.fps=25
    sc.render.use_persistent_data=True
    sc.cycles.device='CPU'
    sc.cycles.samples=48
    sc.frame_set(sc.frame_start)
    view(sc)


def shift(o,entries):
    t=np.array([i for i,on,delta in entries])
    value=np.array([delta for i,on,delta in entries])
    centre=np.array(o.location)
    for dim in range(3):
        if np.max(abs(value[:,dim]))>1.e-8:
            key(o,'location',dim,t,centre[dim]+K*value[:,dim])
    last=None
    for i,on,delta in entries:
        if on!=last:
            for attr in ('hide_viewport','hide_render'):
                setattr(o,attr,not on)
                o.keyframe_insert(attr,frame=i)
            last=on


def frozen(d):
    bpy.ops.wm.open_mainfile(filepath=str(NAME),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    sc.name=KINDS[0]
    r=np.load(SRC/'reference.npz')['q']
    t=3493+(d['w01'][1]-r[3493,1])/(r[3494,1]-r[3493,1])
    assert 3493.<t<3494.
    pose(sc,frame(t))
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.animation_data:
            u=o.matrix_basis.copy()
            state=(o.hide_render,o.hide_viewport)
            o.animation_data_clear()
            o.matrix_basis=u
            o.hide_render,o.hide_viewport=state
    for keycurve in bpy.data.shape_keys:
        saved=[block.value for block in keycurve.key_blocks]
        keycurve.animation_data_clear()
        for block,v in zip(keycurve.key_blocks,saved):block.value=v
    for bank in (bpy.data.cameras,bpy.data.worlds,bpy.data.lights,bpy.data.materials):
        for a in bank:
            if a.animation_data:a.animation_data_clear()
    for marker in list(sc.timeline_markers):sc.timeline_markers.remove(marker)
    group={'1':sc.objects['J1   |   Pedestal'],'2':sc.objects['J2   |   Shoulder']}
    # Exact G1..6 joints of the reference STEP. Display-only cables and
    # grip are interpolated at the adjacent 100 Hz W01 sample.
    for i,(label,axis,ang)in enumerate(zip(['Pedestal','Shoulder','Elbow','Roll','Wrist','Tool'],
                                        (2,0,0,1,0,1),d['w01']),1):
        x=sc.objects['J%d   |   '%i+label]
        x.rotation_euler[axis]=math.radians(float(ang)*(-1 if i==1 else 1))
    sc['curves']='Frozen display only, from Drive tick %.7f. See W01 imported STEP for clearance.'%t
    sc['revision']='S48   /   Window lift   /   posts remain in A11B'
    sc['scope']='Static service envelope. No motor control or brake. All energies isolated and all free bodies held independently. Supports omitted.'
    sc.frame_start=1
    sc.frame_end=CUT-1
    obs={o['ref']:o for o in sc.objects if o.get('ref')in d['main']}
    side=set(json.loads((SOURCE/'Lift.json').read_bytes())['window'])
    assert len(side)==23 and len(obs)==57
    c=coll('25   |   Lift   /   one rigid window')
    hub=pivot('Window   /   6 X, 100 Z, 125 X',c,group['1'])
    hub['stroke_mm']='G1   /   X +6   •   Z +100   •   X +125'
    for k in sorted(side):obs[k].parent=hub
    table=list(frames())[:CUT-1]
    shift(hub,[(i,i<515,cap)for i,ref,shot,q,cap,part in table])
    # Hiding the empty alone would not hide its contents.
    for o in hub.children_recursive:
        shift(o,[(1,True,STD),(515,False,STD)])
    for k in FIXED:shift(obs[k],[(i,*part[k])for i,ref,shot,q,cap,part in table])
    for o in list(bpy.data.actions):
        if o.users==0:bpy.data.actions.remove(o)
    direct(sc,group,table)
    return sc


def dry(d):
    sc=bpy.data.scenes.new(KINDS[1])
    bpy.context.window.scene=sc
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.1
    sc.unit_settings.length_unit='MILLIMETERS'
    sc.render.engine='CYCLES'
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.compression=20
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=6
    sc.cycles.sample_clamp_indirect=3.
    sc.cycles.adaptive_threshold=.024
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.13
    sc.world=bpy.data.worlds.new('H3 sky')
    sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.49,.58,.72,1.)
    bg.inputs['Strength'].default_value=.42
    sc.frame_start=CUT
    sc.frame_end=LAST
    sc['scope']='COLD LENGTH GAUGE   /   No pressurised device. H3 stripped rig only. Separate bidirectional support omitted.'
    sc['reference']='Frames 600-1450. Never send service positions to actuators. This is an independent study, not the operational cycle.'
    c=coll('H3   |   Before the forearm')
    rig={'0':pivot('Dry   |   G0',c)}
    for i in range(1,4):
        x=pivot('Dry   |   G'+str(i),c,rig[str(i-1)])
        rig[str(i)]=x
        if i==2:x.location=V((0.,0.,194.))
        if i==3:
            x.location=V((0.,210.,0.))
            x.rotation_euler.x=radians(d['approach'][2])
    datum(d,rig,c,'Dry   /   ')
    obs=install(d,d['dry'],c,rig,'Dry   /   ')
    table=list(frames())[CUT-1:]
    key(rig['2'],'rotation_euler',0,[t[0]for t in table],np.radians([t[3]for t in table]))
    for k in (*SPRING,*HIGH,'N4-U','N4-L'):
        shift(obs[k],[(i,*part[k])for i,ref,shot,q,cap,part in table])
    l=coll('H3   |   Light')
    # Shoulder is above a table already supplied with this H3 model.
    softbox(l,(10.,8.,242.),407.,1.04)
    light('Gauge / strip',(64.,2.,217.),(328.,55.,179.),70.,38.,(1.,.91,.76),l,340.)
    stage(sc,l,-500.,12500.,'DryGround')
    direct(sc,rig,table)
    return sc


def main(args):
    d=read()
    service=frozen(d)
    loose=dry(d)
    for sc in [service,loose]:
        bpy.context.window.scene=sc
        sc.frame_set(sc.frame_start)
        assert not any(o.library for o in sc.objects)
        print(sc.name,len(sc.objects),sc.camera.name,len(sc.timeline_markers),flush=True)
    bpy.context.window.scene=service
    assert not bpy.data.libraries
    if 'write'in args:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True,relative_remap=True)
    if 'proof'in args:
        sample(service,loose,args)


def sample(a,b,args):
    picks=[int(k)for k in args if k.isdigit()]
    for i in picks or (20,106,165,248,350,440,500,550,640,746,780,872,946,1006,1089,1174,1225,1310,1390):
        sc=a if i<CUT else b
        bpy.context.window.scene=sc
        sc.frame_set(i)
        print('proof',i,sc.name,sc.camera.name,flush=True)
        render(sc,sc.camera,'S48F%04d'%i,672,378,9,True)


if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
