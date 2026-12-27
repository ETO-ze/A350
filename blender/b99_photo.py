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
    cassette=kind=='C6'
    fitted_head='q1'in asks
    asks.discard('q1')
    if fitted_head:
        from q1_scene import deck
        _,items=deck(sc,kind if cassette or kind=='P11'else'B99-'+kind)
    elif cassette:
        from c6_scene import fitted
        _,items=fitted(sc)
    else:station(sc,kind)
    c=coll('99   /   Optical test')
    dx=items['CAM'].location.x/K if cassette or fitted_head else 0.
    dz=items['CAM'].location.z/K-755. if cassette or fitted_head else 0.
    if cassette or fitted_head:assert abs(dx+22.5)<.0001 and abs(dz-12.)<.0001
    pupil=camera('Basler emulation',(dx,230,750+dz),(dx,230,0),c,12.1)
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
        p=light('LED %02d'%i,(dx,230,0),(dx+43*math.cos(a),230+43*math.sin(a),705+dz),30.,(6.4+1.7*math.cos(a)if reference else 8.5),(1.,1.,1.),c)
        p.visible_camera=False
    rig1=next(o for o in sc.objects if o.name.startswith('loadT1   |'))
    rig2=next(o for o in sc.objects if o.name.startswith('loadT2   |'))
    product=rig1.children_recursive+rig2.children_recursive
    if cassette:
        covers=[obj for key,obj in items.items()if key.startswith(('PN3-','C63-'))or key=='C62']
        mock=[k for obj in covers for k in (obj,*obj.children_recursive)]
        assert len(mock)==17
        name='C6'
    elif kind=='P11':
        assert fitted_head
        name='P1';mock=[]
    else:
        b=next(o for o in sc.objects if o.get('ref')=='Test-PCB')
        mock=[b,*b.children_recursive]+[o for o in sc.objects if o.get('ref','').startswith('PN3-')]
        assert len(mock)==(379 if kind=='S2'else 157)
        name='B99-'+kind
    files=ROOT/'build'/('optical-e'if fitted_head else'optical')/(name+('-ref'if reference else''))
    files.mkdir(exist_ok=True,parents=True)
    use_device(sc)
    cases=[('Input',0,False,False),('Output',10896,False,False),('Empty',0,True,False),('OpenInput',0,False,True),('OpenOutput',10896,False,True)]
    if cassette and not reference:
        cases.extend((kind,0,False,False)for kind in ('OneMissing','Swapped','Offset','NoContent','NoScrews'))
        cases.extend((('In'if i==0 else'Out')+'Bolt'+str(j),i,False,False) for i in (0,10896) for j in range(1,5))
        cases.extend((('In'if i==0 else'Out')+'Weight'+str(j),i,False,False) for i in (0,10896) for j in (1,3))
        cases.append(('BareOutput',10896,False,False))
        orig={k:o.location.copy()for k,o in items.items()if k.startswith('C63-')}
    for i,(name,tick,empty,missing)in enumerate(cases):
        if asks and name not in asks:continue
        pose(sc,frame(tick))
        for o in product:o.hide_render=empty
        for o in mock:o.hide_render=empty or missing
        if cassette and not reference:
            for k,t in orig.items():items[k].location=t
            if name=='OneMissing':
                for o in [items['C63-C'],*items['C63-C'].children_recursive]:o.hide_render=True
            if name=='Swapped':
                items['C63-A'].location=orig['C63-B'];items['C63-B'].location=orig['C63-A']
            if name=='Offset':
                items['C63-B'].location.x+=4.*K
            if 'Bolt'in name:
                # Retain the nylon washer on alternate corners.
                prefix='PN3-'+name[-1]+'B'
                items[prefix+'.01'].hide_render=True
                items[prefix].hide_render=int(name[-1])%2==0
            if 'Weight'in name:
                items['P14-'+name[-1]].hide_render=True
            if name=='BareOutput':
                for k,o in items.items():
                    if k.startswith('PN3-'):o.hide_render=True
            if name in ('NoContent','NoScrews'):
                for k,o in items.items():
                    if k.startswith('P14-'if name=='NoContent'else'PN3-'):o.hide_render=True
        sc.render.filepath=str(files/(name+'.png'))
        print('Camera test',kind,name,len(mock),flush=True)
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    take(args[0]if args else'S2',set(args[1:]))
