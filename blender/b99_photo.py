"""Render unwarped, labelled test scenes from the simulated overhead camera.

No rendered examples are treated as physical validation or calibration frames.
Uses the reference entrance pupil rather than a ray simulation of the optical glass.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from b99_scene import *

def take(kind,asks):
    sc=start()
    reference='ref'in asks;asks.discard('ref')
    station(sc,kind)
    c=coll('99   /   Optical test')
    pupil=camera('Basler emulation',(0,230,750),(0,230,0),c,12.1)
    # Physical pupil is inside the lens model. Clip through its opaque lens proxy.
    pupil.rotation_euler=(0.,0.,0.)
    pupil.data.clip_start=K*44.
    pupil.data.sensor_fit='HORIZONTAL'
    pupil.data.sensor_width=2448*.00345
    if reference:pupil.location+=V((.116,-.071,.019))
    sc.camera=pupil
    sc.render.resolution_x=2448;sc.render.resolution_y=2048
    sc.render.image_settings.color_mode='BW'
    sc.render.filepath='//renders/'
    sc.cycles.samples=12 if reference else 16;sc.cycles.max_bounces=4;sc.cycles.adaptive_threshold=.026
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=.16 if reference else .35
    if reference:sc.cycles.seed=1123
    # Parameters match the nominal LED housing; intensities are illustrative.
    for i in range(8):
        a=2*pi*i/8
        p=light('LED %02d'%i,(0,230,0),(43*math.cos(a),230+43*math.sin(a),705),30.,(6.4+1.7*math.cos(a)if reference else 8.5),(1.,1.,1.),c)
        p.visible_camera=False
    rig1=next(o for o in sc.objects if o.name.startswith('loadT1   |'))
    rig2=next(o for o in sc.objects if o.name.startswith('loadT2   |'))
    b=next(o for o in sc.objects if o.get('ref')=='Test-PCB')
    mock=[b,*b.children_recursive]+[o for o in sc.objects if o.get('ref','').startswith('PN3-')]
    product=rig1.children_recursive+rig2.children_recursive
    assert len(mock)==(379 if kind=='S2'else 157)
    files=ROOT/'build'/'optical'/('B99-'+kind+('-ref'if reference else''))
    files.mkdir(exist_ok=True,parents=True)
    use_device(sc)
    for i,(name,tick,empty,missing)in enumerate([('Input',0,False,False),('Output',10896,False,False),('Empty',0,True,False),('OpenInput',0,False,True),('OpenOutput',10896,False,True)]):
        if asks and name not in asks:continue
        pose(sc,frame(tick))
        for o in product:o.hide_render=empty
        for o in mock:o.hide_render=empty or missing
        sc.render.filepath=str(files/(name+'.png'))
        print('Camera test',kind,name,len(mock),flush=True)
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    take(args[0]if args else'S2',set(args[1:]))
