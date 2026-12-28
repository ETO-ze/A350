"""Rig the machined frames, exact CAM drill shapes and two alternative 99 mm boards."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from electronics import body_of,Body
from flip_story import *

DIR=WORK/'Flip99'
BLEND=OUT/'A350-Flip99.blend'
FOLDER=ROOT/'hardware/Flip99'
REFS={'Kit':1,'Low':51,'C65':111,'J7':155,'S2':186,'Lift':264,'RearS':320,
      'Slot':362,'FIO':402,'RearF':550,'Q1':578,'Edge':620}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def index():
    packet=json.loads((DIR/'index.json').read_bytes())
    for k,digest in packet['source'].items():
        assert sha(ROOT/k)==digest,k
    return packet,np.load(DIR/'meshes.npz')


def keys(o,name,board='',kind=''):
    o['F99']=name
    o['which']=board
    o['kind']=kind
    previous=None
    last=None
    for _,t,*_ in SHOTS:
        hide=not visible(name,board,kind,t)
        if hide!=previous:
            for attr in ('hide_render','hide_viewport'):
                setattr(o,attr,hide)
                o.keyframe_insert(data_path=attr,frame=t)
            previous=hide
        if not board and name.startswith('T-'):
            delta=shift(name,t)
            if delta!=last:
                o.location.z=delta*K
                o.keyframe_insert('location',index=2,frame=t)
                last=delta


def package(label,r,c,parent):
    proto,point,theta,up,bvl=body_of(label,r)
    # Remove the part renderer's generic underside protrusions. Actual tail
    # centres come from the plated drill hits, including the four USB slots.
    proto.v=[(x,y,max(0.,z)) for x,y,z in proto.v]
    ref=r['Designator']
    code=label+'/'+ref
    name=code+'   /   '+r['MPN']
    ob=piece(name,proto,c,parent,bvl)
    ob.location=V(point)
    ob.rotation_euler=(0 if up else pi,0,theta)
    for field in ['MPN','Assembly_hint','Designator','Manufacturer','Layer','Process','Footprint','Pad1_net','LCSC']:
        ob[field]=r.get(field,'')
    keys(ob,code,label,r['Process'])
    for pin,x,y,d,length,net in r['leads']:
        lead=Body()
        zmin=-1.5 if not length else -.55
        zmax=1.69
        if not length:
            lead.tube('Tin',0,0,(zmin+zmax)*.5,d*.343,zmax-zmin,18)
        else:
            lead.block('Nickel',0,0,(zmin+zmax)*.5,.255,length-.45,zmax-zmin)
        n=label+'/'+pin
        tip=piece(n+'   /   '+net,lead,c,parent,.047)
        tip.location=V((x,y,0))
        tip['pad']=pin
        tip['net']=net
        tip['slot_mm']=length
        tip['diameter_mm']=d
        tip['visual']='Illustrative tail only. Nominal centre from CAM, not a cut-length callout.'
        keys(tip,n,label,'Tail')


def blank(tag,vs,fs,c,parent):
    label=tag.split('-')[0]
    m=mesh(tag,(vs*K).tolist(),fs.tolist(),['F99 / laminate',tex_material(label,'Top'),tex_material(label,'Bottom')],smooth=False)
    uv=m.uv_layers.new(name='CAM | SW datum')
    for p in m.polygons:
        p.material_index=1 if p.normal.z>.98 else 2 if p.normal.z<-.98 else 0
    for i,loop in enumerate(m.loops):
        x,y=m.vertices[loop.vertex_index].co.xy
        uv.data[i].uv=(x/.99,y/.99)
    ob=obj(tag,m,c,parent)
    keys(ob,tag,label,'Board')


def markers(sc,cams):
    """Frame the full orbit as well as both resting poses, with a lower margin for captions."""
    for i,(name,t,label,mode,direction,centre,span) in enumerate(SHOTS):
        sc.frame_set(t)
        D=Vector(direction).normalized()
        basis=np.asarray(D.to_track_quat('Z','Y').to_matrix())
        if name not in CLOSE:
            # Outer corners bound the silhouettes; detailed bodies lie between the frame faces.
            z0,z1=-20.6,35.2
            if mode=='explode':
                z1=30.1+39.+1.65
            if mode=='low':
                z1=23.8
            points=[]
            for h in (list(range(t,t+85)) if mode=='turn' else [t]):
                for x in (-19.5,118.5):
                    for y in (-19.5,118.5):
                        for z in (z0,z1):
                            points.append(world((x,y,z),h))
            angles=np.asarray(points)@basis
            p,q=angles.min(0),angles.max(0)
            mid=(p+q)/2
            span=max((q[0]-p[0])*1.116,(q[1]-p[1])*1.5*1.107)
            centre=tuple(basis@mid)
        at=Vector(centre)
        pt=at+D*650.
        cam=camera('F99 / '+name,pt,at,cams,orth=span)
        sc.timeline_markers.new(name,frame=t).camera=cam
        if not i:
            sc.camera=cam
        print('frame span',name,round(span,1),flush=True)


def assemble():
    sc=start()
    sc.name='F99  |  S2 and FIO1'
    sc.frame_start,sc.frame_end=1,LAST
    sc.render.resolution_x,sc.render.resolution_y=SIZE
    sc.render.threads_mode='FIXED'
    sc.render.threads=5
    sc['description']='Two alternative boards, one reversible frame. No heat or power. Manual lift omitted. Exact mounting and CAM holes, illustrative component bodies.'
    sc['frame']='Flip about world Y after a 58 mm lift. The lower rail is 12 mm from the washer. Top rail is 25 mm from its washer.'
    sc['source']='hardware/Flip99'
    kit=coll('01   /   F99   |   Manual turn')
    axis=pivot('Lift 58 mm   /   turn about Y',kit)
    carrier=pivot('PCB datum   /   lower left',kit,axis)
    carrier.location=V((-49.5,-49.5,-7.3))
    sets={k:coll(name)for k,name in [('B','02   /   Base 12'),('T','03   /   Top 25'),
                                      ('S2','04   /   S2  6L'),('FIO','05   /   FIO1  2L')]}
    backs={k:coll('Rear SMD   |   '+k,sets[k]) for k in ('S2','FIO')}
    lightset=coll('06   /   Studio')
    cams=coll('07   /   Assembly views')
    material('F99 / laminate','534531',.18,.5)
    material('F99 / red','990D20',.64,.31,.22)
    material('F99 / lettering','F7C96B',.51,.31,.25)
    material('F99 / hardware','B9BFBE',.83,.32,.14)
    material('F99 / screw','999EAA',.82,.24,.1)
    material('F99 / nylon','F6E5B8',.0,.41)
    material('F99 / feet','1A191F',.07,.51,.04)
    packet,arr=index()
    for tag,ref in packet['index'].items():
        vs=arr['v'+ref['index']]
        fs=arr['f'+ref['index']]
        if tag.endswith('-PCB'):
            blank(tag,vs,fs,sets[tag.split('-')[0]],carrier)
            continue
        spec=tag.split('-')[1]
        table={'Frame':('red',.21),'Mark':('lettering',0.),'Leg':('hardware',.063),
               'Washer':('nylon',.017),'Foot':('feet',0.),'Screw':('screw',.035)}
        ma,r=table[spec]
        m=mesh(tag,(vs*K).tolist(),fs.tolist(),['F99 / '+ma],smooth=spec!='Mark')
        ob=obj(tag,m,sets[tag[0]],carrier)
        if r:
            rounds(ob,r,3)
        keys(ob,tag,kind=ref['role'])
    for k,parts in packet['boards'].items():
        for r in parts:
            package(k,r,backs[k] if r['Layer']=='Bottom' else sets[k],carrier)
    ticks=[1,*range(TURNS[0],TURNS[0]+85),393,*range(TURNS[1],TURNS[1]+85)]
    for i in ticks:
        h,a=motion(i)
        axis.location.z=h*K
        axis.rotation_euler.y=a
        axis.keyframe_insert('location',index=2,frame=i)
        axis.keyframe_insert('rotation_euler',index=1,frame=i)
    for act in bpy.data.actions:
        for layer in act.layers:
            for strip in layer.strips:
                for channel in strip.channelbags:
                    for curve in channel.fcurves:
                        for kf in curve.keyframe_points:
                            kf.interpolation='LINEAR' if (act==axis.animation_data.action and int(kf.co.x)!=307) else 'CONSTANT'
    markers(sc,cams)
    material('F99 / table','BCBFC3',.05,.74)
    stage(sc,lightset,0.,1050.,'F99 / table')
    softbox(lightset,(0.,0.,23.),226.,.83)
    sc.frame_set(186)
    write(sc,BLEND.name)
    print('saved',len(sc.objects),sha(BLEND),flush=True)


def pictures(keys,proof):
    bpy.ops.wm.open_mainfile(filepath=str(BLEND),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    use_device(sc)
    sc.render.threads_mode='FIXED'
    sc.render.threads=5
    sc.render.resolution_x,sc.render.resolution_y=(810,540) if proof else (2100,1400)
    sc.cycles.samples=6 if proof else 40
    folder=DIR/('proof'if proof else'cards')
    folder.mkdir(parents=True,exist_ok=True)
    for name in keys or REFS:
        t=REFS[name]
        sc.frame_set(t)
        sc.render.filepath=str(folder/(name+'.png'))
        bpy.ops.render.render(write_still=True)
        print(t,name,flush=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if 'make' in args:
        assemble()
    for verb in ('proof','pictures'):
        if verb in args:
            pictures(args[args.index(verb)+1:],verb=='proof')
