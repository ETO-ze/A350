"""Editable action tracks for the checked rigid translations of the rest."""
from pathlib import Path
import sys,hashlib
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from j45_story import *
from j45_frame import framing


def labels(obj,kit):
    """Prints are removable witness labels, no engraving on the locating surfaces."""
    key=obj['code']
    marks=[]
    def add(label,point,height,mat,angle=(0.,0.,0.)):
        o=text('Mark | '+key+' | '+label,label,point,height,mat,kit,obj,rotation=angle)
        o['on']=key
        o.visible_shadow=False
        marks.append(o)
    if key=='J45-01':
        add('A350    /    J45',(50,32,14.02),7,'PaleGold')
        add('ASSEMBLY    ONLY',(50,23,14.02),3.5,'Ivory')
        add('J45    /    A350',(56,160,14.02),5.,'PaleGold',(0.,0.,pi))
    elif key.endswith('-Leg'):
        for h in [1,-1]:
            add(key[:2],(11.02*h,0.,107.),9.6,'PaleGold',(pi/2,0.,h*pi/2))
            add('170' if key.startswith('N3')else '150',(11.02*h,0.,98.),4.,'Ivory',(pi/2,0.,h*pi/2))
            add(key[:2],(0,12.02*h,107.),9.6,'PaleGold',(pi/2,0.,pi if h>0 else 0.))
    elif key.endswith('-Shim'):
        add('8',(36.,0.,8.02),6.,'Ink',(0.,0.,-pi/2))
    return marks


def build():
    sc=start()
    sc.name='A350 | J45 • Dry assembly'
    sc.frame_start=1
    sc.frame_end=LAST
    sc.render.resolution_x,sc.render.resolution_y=SIZE
    sc['working_pose']='0 / 45 / -60 / 0 / -55 / 0. Fixture only, no drive commands.'
    sc['read_first']='External holding and tools omitted. Rigid placement paths only. See assembly/Drive/Jig45.'
    stock=json.loads((LOC/'index.json').read_bytes())
    for f,h in stock['sources'].items():
        assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h
    kit=coll('01   /   J45')
    arm=coll('02   /   A350   •   F4')
    marks=coll('03   /   Identification')
    lights=coll('04   /   Studio')
    cams=coll('05   /   Cuts')
    groups={k:coll(k,kit)for k in ['Mounts','N2','N3','N4','N5']}
    meshes={}
    world={}
    with np.load(LOC/'mesh.npz')as npz:
        for key,r in stock['stock'].items():
            world[key]=npz['v'+r['id']]
            points=(world[key]*K).tolist()
            faces=npz['f'+r['id']].tolist()
            meshes[key]=mesh(r['part'],points,faces,[r['cmf']])
    table=list(frames())
    for key,item in DATA['parts'].items():
        s=item['origin']
        if s=='J45':
            g=groups[key[:2] if key[:2]in DATA['slots']else'Mounts']
        else:
            if s not in groups:
                groups[s]=coll(s,arm)
            g=groups[s]
        meta=stock['stock'][item['ref']]
        ob=obj(key,meshes[item['ref']],g)
        ob.matrix_basis=mat4(item['T'])
        ob['code']=key
        for k in ('title','g','material','part'):
            ob[k]=meta[k]
        ob['stage']=s
        if s=='J45':
            bevel=.07 if '.'in key else .13 if key.endswith('Tip') else .26
        else:
            bevel=.05 if '.'in key else .17
        if key!='W01E':
            rounds(ob,bevel,2)
        tags=labels(ob,marks)if s=='J45'else []
        base=V([r[3]for r in item['T'][:3]])
        old=None
        positions=[]
        for f,ref,shot,visible,shift in table:
            active=key in visible
            if old!=active:
                for node in [ob,*tags]:
                    node.hide_viewport=node.hide_render=not active
                    node.keyframe_insert('hide_render',frame=f)
                    node.keyframe_insert('hide_viewport',frame=f)
                old=active
            positions.append(shift.get(key,(0.,0.,0.)))
        if any(any(r)for r in positions):
            for k in range(LAST):
                if k and k<LAST-1 and positions[k]==positions[k-1]==positions[k+1]:
                    continue
                ob.location=base+V(positions[k])
                ob.keyframe_insert('location',frame=k+1)
    for act in bpy.data.actions:
        for layer in act.layers:
            for strip in layer.strips:
                for bank in strip.channelbags:
                    for curve in bank.fcurves:
                        for k in curve.keyframe_points:
                            k.interpolation='CONSTANT' if curve.data_path!='location' else 'LINEAR'
    for i,shot in enumerate(SHOTS):
        name,t,_,_,_,ctr,d,width,_=shot
        ctr,d,width,focal=framing(shot,world)
        delta=Vector(d).normalized()*width*focal/36.
        cam=camera('J45 | '+name,tuple(Vector(ctr)+delta),ctr,cams,lens=focal)
        cam.data.passepartout_alpha=.95
        sc.timeline_markers.new(name,frame=t).camera=cam
    softbox(lights,(0.,174.,155.),434.,.91)
    light('05 / Rim',(5,183,160),(-200,724,537),333,215,(1.,.84,.74),lights,88)
    sc.view_settings.exposure=.04
    stage(sc,lights,-20.1,23000.)
    sc.frame_set(1)
    write(sc,FILE.name)
    print('J45',len(sc.objects),FILE,flush=True)


def pictures(args,proof=False):
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    use_device(sc)
    sc.render.threads_mode='FIXED'
    sc.render.threads=6
    sc.render.resolution_x,sc.render.resolution_y=(704,396) if proof else (2176,1224)
    sc.cycles.samples=6 if proof else 48
    out=LOC/('proof'if proof else'cards')
    out.mkdir(exist_ok=True,parents=True)
    for name in args or list(CARD):
        t=CARD[name]
        sc.frame_set(t)
        assert sc.camera.name=='J45 | '+name
        sc.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)
        print(t,name,flush=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if 'make' in args:
        build()
    for k in ['proof','pictures']:
        if k in args:
            pictures(args[args.index(k)+1:],k=='proof')
