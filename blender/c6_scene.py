"""C6 service fixture and simulated camera target. Uses the same PB1 carrier as B99."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from b99_scene import *

def graphics(d,c,items):
    for ref,tiles in d['ink'].items():
        b=Body()
        for x,y,w,h in tiles:b.block('Ink',x,y,.211,w,h,.016)
        piece('Seal   |   '+ref,b,c,items[ref],0.)
    text('C6   |   lift','C6',(-39.6,1.7,4.619),4.7,'Ink',c,items['PB2L'])
    text('C6   |   revision','6   /   50 G',(-39.6,-3.5,4.619),2.03,'Ink',c,items['PB2L'])

def merged(d,p):
    d['items']=[r for r in d['items']if r['frame']!='loadT1' and not r['id'].startswith('Nest-T1-')and r['id']not in ('Mark21','Mark31')]+p['items']
    head=p['optics'];refs={r['id']for r in head['items']}
    d['items']=[r for r in d['items']if r['id']not in refs]+head['items']
    d['parts'].update(head['parts'])
    for k,v in head['lead'].items():
        assert len(d['wires'][k]['pt'])==1
        d['wires'][k]['pt']=[v]
    d['parts'].update(p['parts'])
    d['markers']=p['markers'];d['witness']=p['witness'];d['carrier_tags']=p['carrier_tags']
    d['parts']={k:v for k,v in d['parts'].items()if any(t['part']==k for t in d['items'])}
    return d

def fitted(sc):
    p=getdata('C6')
    d=merged(getdata('arm'),p)
    cams,parts,a,items=robot(sc,d,False)
    graphics(p,coll('17   |   C6'),items)
    return a,items

# (start, thread-free frame, end, lift in mm, engagement, pitch)
SERVICE=[
    ('Bridge screws',22,70,99,157.,5.4,.45),
    ('Bridge group',100,100,147,110.,0.,0.),
    ('Cover screws',151,181,208,84.,3.,.5),
    ('Top washers',211,211,230,67.,0.,0.),
    ('Polycarbonate lid',235,235,270,51.,0.,0.),
    ('Six specimens',275,275,315,37.,0.,0.),
    ('Cartridge',320,320,353,19.,0.,0.),
    ('Base carrier',360,360,384,7.,0.,0.)]
CYCLE=820

def classify(ref):
    if ref in ('PB2L.01','PB2L.02','PB2L.03','PB2L.04'):return 0
    if ref in ('PB3','PB2L','PB2L.05','PB2L.06','ID13','ID16'):return 1
    if ref.startswith('PN3-'):return 2 if '.'in ref else 3
    if ref.startswith(('C62','C63-')):return 4
    if ref.startswith('P14-'):return 5
    if ref=='C61':return 6
    if ref=='PB1':return 7
    raise ValueError(ref)
def animated(o,ref):
    group=classify(ref)
    label,start,free,end,h,depth,pitch=SERVICE[group]
    z=o.location.z
    # Interpolate the same phase for advance and axial rotation. Apply
    # quintic easing separately to the engaged and withdrawn segments.
    samples=[]
    for f in range(start,end+1):
        def ease(a,b):
            u=min(1.,max(0.,(f-a)/(b-a)))
            return u**3*(10+u*(-15+6*u))
        lift=depth*ease(start,free)if depth else 0.
        spin=2*pi*lift/pitch if pitch else 0.
        height=z+K*(lift+(h-depth)*ease(free,end))
        samples.append((f,height,spin))
    o['service_step']=group+1;o['service_group']=label;o['lift_mm']=h
    if depth:o['thread_pitch_mm']=pitch
    for f,height,spin in samples:
        for t in (f,CYCLE-f):
            o.location.z=height
            o.keyframe_insert('location',index=2,frame=t)
            if depth:
                o.rotation_euler.z=spin
                o.keyframe_insert('rotation_euler',index=2,frame=t)
    for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
def stand(sc):
    d=getdata('C6')
    sc.name='A350   /   C6 service'
    root=coll('A350   /   T1   /   C6')
    base=coll('00   |   Bench & seat',root)
    rig=pivot('Carrier   |   grip datum',root);rig.location=V((0,0,40))
    labels=coll('09   |   Printed surfaces',root)
    groups=[coll('%02d   |   '%(j+1)+entry[0],root)for j,entry in enumerate(SERVICE)]
    ref=d['local']
    local=place_part(ref['items'][0],ref,loadmeshes(ref),base,rig)
    local.location.z=-40*K;local['note']='W01 coupon, not a separate stock item'
    text('T1   /   Code','C 6     /     0 1      +      3 3',(0,-65.,.02),4.3,'PaleGold',labels,local)
    items={};models=loadmeshes(d)
    for row in d['items']:
        key=row['id']
        if row['frame']=='0':
            if not key.startswith('Nest-T1-1')and key!='Mark33':continue
            o=place_part(row,d,models,base,rig)
            o.location-=V((-56.,217.,40.))
        else:
            o=place_part(row,d,models,groups[classify(key)],rig)
            animated(o,key)
        items[key]=o
        o['build']='C6'
    plate_codes(d,items,labels)
    graphics(d,labels,items)
    tag=Body()
    for j,row in enumerate(d['markers']['33']):
        for i,white in enumerate(row):
            if not white:tag.block('Ink',2.*i-5.,5.-j*2.,.211,2.,2.,.016)
    piece('Station   /   33',tag,labels,items['Mark33'],0.)
    sc.frame_start=1;sc.frame_end=CYCLE
    sc.render.fps=25
    sc.render.resolution_x=1700;sc.render.resolution_y=1700
    lights=coll('90   |   Camera & form')
    stage(sc,lights,-16.015,5500,'Studio')
    softbox(lights,(-5,2,47),235.,.86)
    cam=camera('00   |   Service',(196,-475,288),(0.,0.,23),lights,54,228.)
    for f,z,r in [(1,12,218),(22,12,218),(88,83.,330.),(410,83.,330.),(732,83.,330.),(798,12.,218.),(820,12.,218.)]:
        cam.location.z=K*(265.+z)
        cam.keyframe_insert('location',index=2,frame=f)
        cam.data.ortho_scale=K*r
        cam.data.keyframe_insert('ortho_scale',frame=f)
    sc.camera=cam
    for j,entry in enumerate(SERVICE):
        label,start,free,end,h,depth,pitch=entry
        sc.timeline_markers.new('%02d  '%(j+1)+label,frame=start)
        sc.timeline_markers.new('Install   /   '+label,frame=CYCLE-end)
    for f,label in [(1,'Assembled'),(410,'Exploded'),(798,'Assembled')]:
        sc.timeline_markers.new(label,frame=f)
    sc['scope']='One 6-slot C6 assembly on WB1. Local W01 datum. Illustrative service path, no motor movements.'
    sc['thread_assumption']='M2.5 x 0.45, M3 x 0.5. Rigid parts. Torque, tension and real tools omitted.'
    sc.render.filepath='//renders/C6-';sc.frame_set(1)
    views={}
    for name,eye,at,lens,w,aspect,t,keep in [
       ('C6Ready',(-168,-208,190),(0,0,12),53,None,1.18,1,0),
       ('C6Plan',(0,0,352),(0,0,0),60,155.,1.,1,0),
       ('C6Charge',(115,-203,242),(0,0,9),60,None,1.28,1,5),
       ('C6Empty',(-70,-152,281),(0,0,14),65,170.,1.20,1,6),
       ('C6Split',(175,-475,243),(0,0,87),60,272.,.74,410,0),
       ('C6Cross',(-144,-265,133),(0,0,28),70,190.,1.76,1,0),
       ('C6Lid',(159,-365,352),(0,0,45),52,203.,1.07,270,2)]:
        views[name]=(camera(name,eye,at,lights,lens,w),aspect,t,keep)
    return views,items
def compose(sc,camera,keep,items,aspect):
    from bpy_extras.object_utils import world_to_camera_view
    import numpy as np
    sc.render.resolution_x=2000
    sc.render.resolution_y=2*round(1000/aspect)
    visible=[o for o in items.values()if o.get('service_step',100)>keep]
    visible.extend(o for o in sc.objects if o.get('part')=='W01-local')
    verts=[o.matrix_world@Vector(x)for o in visible for x in o.bound_box]
    def bounds():
        p=np.array([world_to_camera_view(sc,camera,x)[:2]for x in verts])
        return p.min(axis=0),p.max(axis=0)
    u,v=bounds()
    size=max(v-u)
    if camera.data.type=='ORTHO':camera.data.ortho_scale*=size/.897
    else:camera.data.lens*=.897/size
    u,v=bounds()
    center=(u+v)*.5
    camera.data.shift_x=.01
    d,e=bounds()
    camera.data.shift_x=(.5-center[0])*.01/((d[0]+e[0])*.5-center[0])
    camera.data.shift_y=.01
    d,e=bounds()
    camera.data.shift_y=(.5-center[1])*.01/((d[1]+e[1])*.5-center[1])
    u,v=bounds()
    assert u.min()>.045 and v.max()<.955,(camera.name,u,v)
    print('framing',camera.name,u,v,flush=True)
def main():
    args=set(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else[])
    proof='proof'in args
    sc=start()
    views,items=stand(sc)
    for cam,ratio,tick,keep in views.values():
        sc.frame_set(tick)
        compose(sc,cam,keep,items,ratio)
    sc.render.resolution_x=sc.render.resolution_y=1700
    sc.frame_set(1)
    if 'write'in args:write(sc,'A350-C6.blend')
    if 'skip'in args:return
    asks=args-{'write','proof'}
    for name,(cam,aspect,f,keep)in views.items():
        if asks and name not in asks:continue
        for key,obj in items.items():
            n=obj.get('service_step',100)
            hide=n<=keep
            obj.hide_render=hide
            for o in obj.children_recursive:o.hide_render=hide
        sc.frame_set(f)
        w=(800 if proof else 2080)if aspect>=1 else(630 if proof else 1680)
        render(sc,cam,name,w,2*round(w/aspect/2),9 if proof else 64,proof)
if __name__=='__main__':main()
