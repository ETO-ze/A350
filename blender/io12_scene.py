"""Build a packed service scene for the 3-board low-energy IO12 test stand."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from electronics import body_of,Body
from io12_story import *

BOARDS={'S2':4,'FIO':5,'IO12':7}
def source():
    packet=json.loads((LOC/'scene.json').read_bytes())
    for path,code in packet['source'].items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==code,path
    return packet,np.load(LOC/'meshes.npz')
def states(o,name,stage,board='',kind=''):
    o['tag']=name;o['stage']=int(stage);o['board']=board;o['role']=kind
    seen=None
    for t in sorted({q[1]for q in SHOTS}|{q[1]+37 for q in SHOTS if q[0]in ('Seat','Logic','Field')}):
        v=not visible(name,int(stage),board,kind,t)
        if v!=seen:
            o.hide_render=o.hide_viewport=v
            o.keyframe_insert('hide_render',frame=t);o.keyframe_insert('hide_viewport',frame=t)
            seen=v
def board_shape(name,label,v,f,c,parent):
    m=mesh(name,(v*K).tolist(),f.tolist(),['Jig edge',tex_material(label,'Top'),tex_material(label,'Bottom')],smooth=False)
    uv=m.uv_layers.new(name='CAM XY')
    for face in m.polygons:face.material_index=1 if face.normal.z>.99 else 2 if face.normal.z<-.99 else 0
    for i,loop in enumerate(m.loops):
        x,y=m.vertices[loop.vertex_index].co.xy
        uv.data[i].uv=(x/.99,y/.99)
    return obj(name,m,c,parent)
def mark_sheet(o):
    m=material('IO12 matte','1B2632',.02,.49,.045)
    t=m.node_tree;node=t.nodes.new('ShaderNodeTexImage')
    node.image=bpy.data.images.load(str(LOC/'L01.png'))
    node.image.pack();node.location=(-520,340)
    coords=t.nodes.new('ShaderNodeTexCoord')
    coords.location=(-830,300);t.links.new(coords.outputs['UV'],node.inputs['Vector'])
    t.links.new(node.outputs['Color'],t.nodes.get('Principled BSDF').inputs['Base Color'])
    mesh=o.data;mesh.materials.append(m)
    uv=mesh.uv_layers.new(name='Service label')
    for face in mesh.polygons:
        if face.normal.z>.99:face.material_index=1
    for i,loop in enumerate(mesh.loops):
        x,y=mesh.vertices[loop.vertex_index].co.xy
        uv.data[i].uv=((x+1.16)/.98,(y-.01)/.90)
def jig_part(name,row,v,f,c):
    code=row['Code']
    b=.055
    if name.removeprefix('PARK-').startswith('LOOM-'):
        mat='Loom '+row['Tint']
        material(mat,row['Tint'],.08,.42,.21)
        b=0
    elif name.removeprefix('PARK-').startswith('PLUG-'):mat='Ivory';b=.12
    elif code=='B01':mat='Ruby';b=.48
    elif code=='B02':mat='Basalt';b=.48
    elif code=='B03':mat='Champagne';b=.25
    elif code=='B04':mat='Ink';b=.21
    elif code=='B05':mat='PaleGold';b=.15
    elif code=='L01':mat='Ink';b=.008
    elif code=='F18':mat='Rubber';b=.25
    elif code.startswith('FF'):mat='Champagne'
    elif code=='W3':mat='Ivory';b=.023
    else:mat='Steel'
    m=mesh(name,(v*K).tolist(),f.tolist(),[mat])
    o=obj(name,m,c)
    o['ref']=code
    if code=='L01':mark_sheet(o)
    if b:rounds(o,b,3)
    states(o,name,row['Stage'])
def lamp(ob,board,n,frames,colour):
    g=colour=='GlassGreen'
    rgb='50EA7C'if g else'FFA625'
    m=material('Lens '+board+' D'+str(n),'2B7859' if g else 'CD8132',.03,.28,.17)
    k=ob.data.materials.find('A350 | '+colour)
    assert k>=0
    ob.data.materials[k]=m
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value=lin(rgb)
    lev=bs.inputs['Emission Strength']
    old=None
    for i in [1,*range(FIRST,FIRST+376)]:
        active=lit(board,n,signal(i,frames))
        if active!=old:
            lev.default_value=(7.8 if g else 4.3) if active else 0.
            lev.keyframe_insert('default_value',frame=i)
            old=active
    ob['lamp']=n
def custom(r,code,c,parent):
    name='IO12-'+r['Designator']
    x,y=float(r['Body_center_X_mm']),float(r['Body_center_Y_mm'])
    p=Body()
    if code=='J_Split':
        # XH6 on the left, pin 1 towards the operator.
        p.block('Ivory',0,0,.94,17.4,5.75,1.88)
        p.block('Ivory',0,2.57,4.41,17.4,.61,5.18)
        for s in (-1,1):
            p.block('Ivory',s*8.39,0,4.41,.62,5.75,5.18)
            p.block('Ivory',s*6.64,-2.57,4.41,3.32,.61,5.18)
        p.block('Ivory',0,-2.57,2.22,10.,.61,3.65)
        for i in range(6):p.block('Nickel',2.5*(i-2.5),.4,3.13,.59,.59,4.4)
        return p,(x,y,1.6),pi/2,True,.085
    assert r['Designator'][0]=='S'
    n=int(r['Designator'][1:])
    p.block('Ink',0,0,1.13,6.2,6.2,2.26)
    p.block('Steel',0,0,2.42,6.17,6.17,.32)
    for u in (-2.54,2.54):
        for v in (-1,1):
            p.wire('Nickel',u,v*3.81,0,1.34,.49,.28)
            p.block('Tin',u,v*3.34,1.21,.50,1.12,.26)
            p.tube('Ink',u*.88,v*2.25,2.59,.38,.13,20)
    p.tube('Ash',0,0,2.89,2.40,.69,42)
    p.tube('Ink',0,0,3.23,1.86,.15,42)
    b=Body()
    b.tube('Key stem',0,0,.5,1.5,1.94,48)
    b.tube('Key top',0,0,1.48,1.32,.07,48)
    ob=piece(name+'   /   plunger',b,c,parent,.085)
    ob['key']=n
    states(ob,name+'-cap',7,'IO12','THT')
    for t in [1,*range(FIRST+30*(n-1)+11,FIRST+30*(n-1)+34)]:
        ob.location=V((x,y,1.6+3.185+press(n,t)))
        ob.keyframe_insert('location',index=2,frame=t)
    return p,(x,y,1.6),0,True,.068

def package(label,r,c,parent,frames):
    fp=r['Footprint'];ref=r['Designator']
    if label=='IO12' and fp in ('J_Split','KSA_P508_762'):
        proto,at,a,top,b=custom(r,fp,c,parent)
    else:proto,at,a,top,b=body_of('FIO' if label=='IO12'else label,r)
    proto.v=[(u,v,max(0.,z))for u,v,z in proto.v]
    name=label+'-'+ref
    ob=piece(name+'   /   '+r['MPN'],proto,c,parent,b)
    ob.location=V(at);ob.rotation_euler=(0 if top else pi,0,a)
    for k in ('Designator','MPN','Layer','LCSC','Footprint','Assembly_hint','Pad1_net','Process'):ob[k]=r.get(k,'')
    states(ob,name,BOARDS[label],label,r['Process'])
    if (label in ('FIO','IO12')or ref in ('D3','D4')) and 'LED'in fp:
        lamp(ob,label,int(ref[1:]),frames,'GlassGreen'if r['Value'].lower()=='green'else'Amber')
    for pin,u,v,d,length,net in r['leads']:
        tail=Body()
        if length:tail.block('Tin',0,0,.57,.255,length-.45,2.24)
        else:tail.tube('Nickel',0,0,.095,d*.343,3.19,20)
        ob=piece(label+' / '+pin+' / '+net,tail,c,parent,.028)
        ob.location=V((u,v,0));ob['net']=net
        states(ob,label+'-'+pin,BOARDS[label],label,'Tail')

def readout(camera,name,pack,c):
    lo,hi=(901,1156)if name=='KeyRead'else(1156,1276)
    seq={t:signal(t,pack['frames'])for t in range(lo,hi)}
    # World-space labels are children of each lens and emit only into camera rays.
    def ink(k,rgb,p):
        m=material(k,rgb)
        tr=m.node_tree
        out=tr.nodes.get('Material Output')
        em=tr.nodes.new('ShaderNodeEmission')
        em.inputs[0].default_value=lin(rgb);em.inputs[1].default_value=p
        tr.links.new(em.outputs[0],out.inputs['Surface'])
        return m
    gray=ink('Readout stock','101D2B',.55)
    gold=ink('Readout gold','ECB959',1.50)
    paper=ink('Readout ivory','F1F5E9',1.75)
    cyan=ink('Readout cyan','65F0E6',1.22)
    def key(o,v):
        o['cue']=v
        for k in ('diffuse','glossy','transmission','volume_scatter','shadow'):
            setattr(o,'visible_'+k,False)
        last=None
        for t in [1,*seq,hi]:
            hidden=not(t in seq and v in (-1,seq[t]))
            if hidden!=last:
                o.hide_render=o.hide_viewport=hidden
                o.keyframe_insert('hide_render',frame=t);o.keyframe_insert('hide_viewport',frame=t)
                last=hidden
    d=camera.data.lens/36.
    def rect(x,y,w,h,r,m):
        a=[(x,y,-d-r),(x+w,y,-d-r),(x+w,y+h,-d-r),(x,y+h,-d-r)]
        z=mesh('Backdrop',a,[(0,1,2,3)],[m],smooth=False)
        key(obj('Telemeter / '+name,z,c,camera),-1)
    rect(.296,.041,.174,.204,.003,gray)
    rect(.296,.041,.004,.204,.002,gold)
    rect(.317,.135,.132,.0009,.001,gold)
    def textbody(s,y,pt,m,v):
        f=bpy.data.curves.new(s,'FONT')
        f.size=pt;f.body=s;f.align_x='LEFT';f.align_y='BOTTOM_BASELINE';f.resolution_u=10
        f.materials.append(m)
        o=obj(name+'   /   '+s,f,c,camera)
        o.location=(.318,y,-d)
        key(o,v)
    textbody('SIM   /   J7',.213,.019,gold,-1)
    for q in sorted(set(seq.values())):
        a,b,e=legend(q)
        textbody(a,.154,.054,cyan if q else paper,q)
        textbody(b,.096,.0285,paper,q)
        textbody(e,.061,.0285,paper,q)

def build():
    pack,geo=source()
    sc=start();sc.frame_start=1;sc.frame_end=LAST
    sc.render.resolution_x,sc.render.resolution_y=SIZE
    sc['assembly']='A350 / IO12  |  CAD envelope assembly.  Cable jackets and key return are illustrative.'
    sc['data']='Frames 901..1275 correspond to Virtual.j7, one decoded record per frame'
    material('Key stem','28805C',.02,.36,.10);material('Key top','469572',.04,.42)
    material('Jig edge','755634',.19,.38)
    lights=coll('00   /   Studio');cams=coll('01   /   Sequence')
    frame=coll('02   /   Panels and fittings')
    cards={n:coll('0'+str(i+3)+'   /   '+n)for i,n in enumerate(BOARDS)}
    plugs=coll('06   /   Plug envelopes');loom=coll('07   /   Cable envelopes')
    mounts={}
    for k,c in cards.items():
        h=pivot(k+'   /   PCB datum',c)
        h.matrix_world=mat4(pack['datum'][k]);mounts[k]=h
        h['card']=k
        base=Vector(h.location)
        for t in [1,*range({'S2':301,'FIO':351,'IO12':501}[k]-1,{'S2':301,'FIO':351,'IO12':501}[k]+37)]:
            d=drop(k,t)
            h.location=base+V((0,0,d) if k=='IO12'else (0,-d,0))
            h.keyframe_insert('location',frame=t)
    for name,row in pack['meshes'].items():
        label=row['Code'];k=row['k']
        vs,fs=geo['v'+k],geo['f'+k]
        if label in BOARDS:
            ob=board_shape(name,label,vs,fs,cards[label],mounts[label])
            states(ob,name,BOARDS[label],label,'PCB')
        else:jig_part(name,row,vs,fs,loom if 'LOOM-'in name else plugs if 'PLUG-' in name else frame)
    for k,lst in pack['boards'].items():
        for r in lst:package(k,r,cards[k],mounts[k],pack['frames'])
    for act in bpy.data.actions:
        for layer in act.layers:
            for strip in layer.strips:
                for bank in strip.channelbags:
                    for curve in bank.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation='LINEAR'if curve.data_path=='location'else'CONSTANT'
    meter=coll('08   /   Virtual J7 captions')
    for name,t,_,ctr,d,width,lens in SHOTS:
        where=Vector(ctr)+Vector(d).normalized()*width*lens/36.
        cam=camera('IO12 | '+name,where,ctr,cams,lens=lens)
        cam.data.passepartout_alpha=.96
        sc.timeline_markers.new(name,frame=t).camera=cam
        if name in ('KeyRead','LoopRead'):readout(cam,name,pack,meter)
    softbox(lights,(2.,93.,72.),328.,.93)
    light('05 / Gold edge',(-10,108,135),(-100,506,352),230,136,(1.,.83,.62),lights,76)
    material('Graphite table','38414B',.06,.58,.02)
    sc.view_settings.exposure=.09
    stage(sc,lights,-8.1,14000.,'Graphite table')
    sc.frame_set(1)
    write(sc,FILE.name)
    print('IO12',len(sc.objects),FILE,flush=True)
def pictures(keys,proof):
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    use_device(sc)
    sc.render.threads_mode='FIXED';sc.render.threads=6
    sc.render.resolution_x,sc.render.resolution_y=(720,405)if proof else(2208,1242)
    sc.cycles.samples=6 if proof else 44
    out=LOC/('proof'if proof else'cards')
    out.mkdir(exist_ok=True,parents=True)
    for key in keys or CARD:
        t=CARD[key];sc.frame_set(t)
        assert sc.camera.name=='IO12 | '+key
        sc.render.filepath=str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
        print(t,key,flush=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if 'make'in args:build()
    for k in ('proof','pictures'):
        if k in args:pictures(args[args.index(k)+1:],k=='proof')
