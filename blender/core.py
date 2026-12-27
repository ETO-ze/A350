"""Blender scene primitives. Source mm are kept in a scene where one BU is 100 mm."""
import math,gzip,json,sys,os
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix,Euler
from math import radians,pi,sin,cos
from finish import COLORS
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'blender'
WORK=ROOT/'build'/'blender'
ART=ROOT/'docs'/'images'
K=.01
def V(a):return Vector(a)*K
def mat4(t):
    m=Matrix(t);m.translation*=K
    return m
def lin(s):
    def f(v):return v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4
    return [f(int(s[i:i+2],16)/255)for i in (0,2,4)]+[1.]
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.1
    sc.unit_settings.length_unit='MILLIMETERS'
    sc.render.engine='CYCLES'
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.compression=24
    sc.render.resolution_percentage=100
    sc.render.fps=25
    sc.render.film_transparent=False
    sc.render.use_persistent_data=True
    sc.cycles.use_denoising=True
    sc.cycles.samples=64
    sc.cycles.max_bounces=7
    sc.cycles.transmission_bounces=5
    sc.cycles.transparent_max_bounces=6
    sc.cycles.sample_clamp_indirect=3.5
    sc.cycles.adaptive_threshold=.024
    sc.view_settings.view_transform='AgX'
    try:sc.view_settings.look='AgX - Medium High Contrast'
    except TypeError:pass
    sc.view_settings.exposure=.15
    sc.world=bpy.data.worlds.new('Soft horizon')
    sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.60,.65,.8,1.)
    bg.inputs['Strength'].default_value=.37
    sc['units']='Editable mechanical study | dimensions in mm | 1 BU = 100 mm'
    sc['revision']='A350   /   P1   /   2026.12'
    for k in COLORS:material(k)
    return sc
def use_device(sc):
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for typ in ['OPTIX','CUDA','METAL','HIP','ONEAPI']:
        try:
            prefs.compute_device_type=typ
            prefs.refresh_devices()
            if not any(d.type==typ for d in prefs.devices):continue
            for d in prefs.devices:d.use=d.type==typ
            sc.cycles.device='GPU'
            print('Render:',typ,[d.name for d in prefs.devices if d.use],flush=True);return
        except Exception:pass
    sc.cycles.device='CPU'
def material(k,col=None,metal=.1,rough=.42,coat=.0):
    name='A350 | '+k
    if name in bpy.data.materials:return bpy.data.materials[name]
    if col is None:col,metal,rough,coat=COLORS[k]
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=lin(col)
    m.metallic=metal;m.roughness=rough
    n=m.node_tree.nodes.get('Principled BSDF')
    for key,v in [('Base Color',lin(col)),('Metallic',metal),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',max(.08,rough*.66))]:
        n.inputs[key].default_value=v
    if k=='Lens':
        n.inputs['Transmission Weight'].default_value=.99
        n.inputs['IOR'].default_value=1.49
        n.inputs['Roughness'].default_value=.065
        m.diffuse_color=(*lin(col)[:3],.24)
        # Transparent viewport while retaining physical transmission at render time.
    if k in ('Ruby','Champagne','PaleGold','Ash','Basalt','Crimson','Table'):
        tree=m.node_tree;no=tree.nodes
        tex=no.new('ShaderNodeTexNoise');tex.location=(-610,-120)
        tex.inputs['Scale'].default_value=260.
        tex.inputs['Detail'].default_value=2.
        tc=no.new('ShaderNodeTexCoord');tc.location=(-825,-175)
        bump=no.new('ShaderNodeBump');bump.location=(-320,-130)
        bump.inputs['Strength'].default_value=.135 if k=='Table'else .068
        bump.inputs['Distance'].default_value=.0007 if k=='Table'else .00033
        tree.links.new(tc.outputs['Object'],tex.inputs['Vector'])
        tree.links.new(tex.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],n.inputs['Normal'])
    return m
def tex_material(label,side):
    name=label+' | '+side
    m=material(name,'7d1320' if label=='FIO' else '0b613b',.12,.34,.14)
    if 'mapped'in m:return m
    t=m.node_tree;N=t.nodes;n=N.get('Principled BSDF')
    tc=N.new('ShaderNodeTexCoord');tc.location=(-1050,30)
    for i,suffix in enumerate(('','-metal','-height')):
        img=N.new('ShaderNodeTexImage')
        img.image=bpy.data.images.load(str(ROOT/'build/uv'/label/(side+suffix+'.png')),check_existing=True)
        if suffix:img.image.colorspace_settings.name='Non-Color'
        img.image.pack()
        img.location=(-750,340-i*334)
        t.links.new(tc.outputs['UV'],img.inputs['Vector'])
        if i==0:t.links.new(img.outputs['Color'],n.inputs['Base Color'])
        if i==1:t.links.new(img.outputs['Color'],n.inputs['Metallic'])
        if i==2:
            bump=N.new('ShaderNodeBump');bump.location=(-312,-192)
            bump.inputs['Strength'].default_value=.48;bump.inputs['Distance'].default_value=.00088
            t.links.new(img.outputs['Color'],bump.inputs['Height']);t.links.new(bump.outputs['Normal'],n.inputs['Normal'])
    m['mapped']=True
    return m
def coll(name,parent=None):
    c=bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c
def obj(name,data,collection,parent=None):
    o=bpy.data.objects.new(name,data)
    collection.objects.link(o)
    if parent:o.parent=parent
    return o
def pivot(name,collection,parent=None):
    a=obj(name,None,collection,parent)
    a.empty_display_type='PLAIN_AXES';a.empty_display_size=.085
    return a
def mesh(name,v,f,materials,idx=None,smooth=True):
    m=bpy.data.meshes.new(name)
    m.from_pydata(v,[],f);m.update()
    for ma in materials:m.materials.append(material(ma)if isinstance(ma,str)else ma)
    if idx is not None:m.polygons.foreach_set('material_index',idx)
    if smooth:
        m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
        m.set_sharp_from_angle(angle=radians(32.))
    return m
def solid(name,v,f,mat,c,parent=None,bevel=0,smooth=True):
    o=obj(name,mesh(name,[V(x)for x in v],f,[mat],smooth=smooth),c,parent)
    if bevel>0:rounds(o,bevel)
    return o
def rounds(o,width,steps=3):
    if not width:return
    m=o.modifiers.new('Edge light • mm','BEVEL')
    m.width=width*K;m.segments=steps
    m.limit_method='ANGLE';m.angle_limit=radians(38)
    m.harden_normals=True;m.use_clamp_overlap=True
    n=o.modifiers.new('Weighted faces','WEIGHTED_NORMAL')
    n.keep_sharp=True
def sphere(name,point,r,mat,c,parent,nt=20):
    m=bpy.data.meshes.new(name)
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=nt,v_segments=nt//2,radius=r*K)
    bm.to_mesh(m);bm.free()
    m.materials.append(material(mat));m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    a=obj(name,m,c,parent);a.location=V(point)
    return a
def piece(name,body,c,parent,bevel=.036):
    materials=list(dict.fromkeys(body.a))
    ren={v:i for i,v in enumerate(materials)}
    m=mesh(name,[V(x)for x in body.v],body.f,materials,[ren[v]for v in body.a])
    o=obj(name,m,c,parent)
    if bevel:rounds(o,bevel,2)
    return o
def text(name,value,loc,height,mat,c,parent=None,ang=0,align='CENTER',font=None,rotation=None):
    curve=bpy.data.curves.new(name,'FONT')
    curve.body=value;curve.size=height*K
    curve.space_character=1.09
    curve.align_x=align;curve.align_y='CENTER'
    if font:curve.font=font
    curve.materials.append(material(mat));curve.resolution_u=8
    a=obj(name,curve,c,parent)
    a.location=V(loc)
    a.rotation_euler=(0,0,radians(ang)) if not rotation else rotation
    return a
def getdata(which):
    return json.loads(gzip.decompress((WORK/(which+'.json.gz')).read_bytes()).decode('utf8'))
def loadmeshes(D):
    meshes={}
    for code,d in D['parts'].items():
        m=mesh(code+' | '+d['title'],[(x*1e-6,y*1e-6,z*1e-6)for x,y,z in d['v']],d['f'],[d['cmf']])
        if code=='K21':
            # Preserve analytic cylinder normals on trimmed triangulated panels.
            n=[tuple(z.vector)for z in m.corner_normals]
            for p in m.polygons:
                cc=[m.vertices[v].co for v in p.vertices]
                for r,sg in [(1.370,1),(1.340,-1),(1.010,1),(.980,-1)]:
                    if all(abs(q.xy.length-r)<.000015 for q in cc):
                        for i,q in zip(p.loop_indices,cc):
                            n[i]=(sg*q.x/r,sg*q.y/r,0.)
                        break
            m.normals_split_custom_set(n)
        if code.endswith('-PCB'):
            uv=m.uv_layers.new(name='CAM | SW datum')
            label=code.split('-')[0]
            m.materials.append(tex_material(label,'Top'));m.materials.append(tex_material(label,'Bottom'))
            for p in m.polygons:
                p.material_index=1 if p.normal.z>.98 else (2 if p.normal.z<-.98 else 0)
            for i,u in enumerate(m.loops):
                x,y=m.vertices[u.vertex_index].co.xy
                uv.data[i].uv=(x/.99,y/.99)
        meshes[code]=m
    return meshes
def place_part(row,D,meshes,c,parent):
    code=row['part'];d=D['parts'][code];nm=row['id']
    a=obj(nm+'  ·  '+d['title'],meshes[code],c,parent)
    a.matrix_basis=mat4(row['T'])
    for k,v in {'ref':nm,'part':code,'description':d['title'],'stock':d['material'],'process':d['process'],'stage':row['stage'],'mass_g':d['weight_g']}.items():a[k]=v
    if d['note']:a['note']=d['note']
    if code in ('E11','E12'):bevel=.18
    elif code in ('E21','E22'):bevel=.155
    elif code in ('W01','W01E'):bevel=.83
    elif d['cmf']in('Ruby','Crimson','Champagne','Basalt'):bevel=.32
    elif code.startswith('SH'):bevel=.09
    elif code.endswith('-PCB'):bevel=.0
    elif code in ('B01','E01','V01'):bevel=.42
    else:bevel=.12
    if code in ('E01','E11','E12','E21','E22','W01','W01E','W02','K21','R01','R02','R03','PT15','PTE','PTC'):bevel=.0
    if bevel:rounds(a,bevel,3)
    return a
def stage(sc,c,z,size,mat='Ground'):
    material(mat,'a9acb4',0.,.62)
    o=solid('Studio sweep',[(-size,-size,z),(size,-size,z),(size,size,z),(-size,size,z)],[(0,1,2,3)],mat,c,smooth=False)
    o.hide_select=True
    return o
def camera(name,where,at,c,lens=65,orth=None):
    data=bpy.data.cameras.new(name);a=obj(name,data,c)
    a.location=V(where);a.rotation_euler=(V(at)-a.location).to_track_quat('-Z','Y').to_euler()
    data.lens=lens;data.sensor_width=36;data.clip_start=.025;data.clip_end=300.
    if orth:data.type='ORTHO';data.ortho_scale=orth*K
    return a
def light(name,at,where,size,energy,color,c,width=None):
    l=bpy.data.lights.new(name,'AREA')
    a=obj(name,l,c);l.energy=energy;l.color=color
    l.shape='RECTANGLE'if width else 'DISK';l.size=size*K
    if width:l.size_y=width*K
    a.location=V(where);a.rotation_euler=(V(at)-a.location).to_track_quat('-Z','Y').to_euler()
    a.hide_select=True
    return a
def softbox(c,ctr,r=300.,power=1.):
    def l(n,q,size,e,col,width=0):
        scale=r/300.
        return light(n,ctr,[ctr[i]+r*t for i,t in enumerate(q)],size*scale,power*e*scale**2,col,c,width*scale)
    l('01 / Silk bank',(-.9,-.88,1.45),435,290,(1.,.93,.86),255)
    l('02 / Overhead edge',(.80,.95,1.14),382,355,(.83,.92,1.),74)
    l('03 / Warm bounce',(1.3,-.59,.48),248,93,(1.,.845,.69),350)
    l('04 / White strip',(-1.2,.46,.66),280,156,(.97,.98,1.),58)
def view(sc):
    if not bpy.context.screen:return
    for screen in bpy.data.screens:
        if screen.name not in ('Layout','Modeling'):continue
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            s=area.spaces.active
            s.clip_start=.005;s.clip_end=500
            s.overlay.show_overlays=False
            s.shading.type='SOLID';s.shading.color_type='MATERIAL'
            s.shading.light='STUDIO';s.shading.show_cavity=True;s.shading.cavity_type='BOTH'
            s.shading.show_object_outline=False
            s.region_3d.view_perspective='CAMERA'
            s.region_3d.view_camera_zoom=9
            s.region_3d.view_distance=4
def write(sc,name):
    view(sc)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    for img in bpy.data.images:
        if img.packed_file:
            root=Path(img.filepath)
            img.filepath='//textures/'+root.parent.name+'/'+root.name
            for f in img.packed_files:f.filepath=img.filepath
    sc.cycles.device='CPU'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/name),compress=True,relative_remap=True)
def render(sc,cam,name,x=1440,y=960,samples=48,proof=False,frame=None):
    if frame is not None:sc.frame_set(frame)
    use_device(sc)
    sc.camera=cam;sc.cycles.samples=samples
    sc.render.resolution_x=x;sc.render.resolution_y=y
    path=(WORK if proof else ART)/(name+'.png')
    sc.render.filepath=str(path)
    print('Start render',path,flush=True)
    bpy.ops.render.render(write_still=True)
    print('Rendered',path,flush=True)
