"""Optional opening breakdown. Temporary material overrides on native geometry.

Line is a normals/instance colour control pass. See ink() in night_movie
for the image-space contour style. All stages track the same native dolly.
"""
import hashlib
from core import bpy,lin

PRIMARY=('F29975','98C8EB','88CDD2','F1BA63','D698B2','92BBAF','C199D9',
         '85C4B7','E89C65','86AACD','B6C0DD','F3D597','C97786','8CC274')
SET=('C1C9D8','78A5BB','D4B3A8','A9BDC8','B8C0AB','939CC9','CEBEC1','A2CBBB')


def seed(key):
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4],'little')


def decorate(sc):
    scheme={'Ruby':'E48D6C','Crimson':'D67179','Ruby powder':'ED9779','Champagne':'FFD385',
        'PaleGold':'F5C78A','Steel':'97B6CF','Nickel':'A4A9D7','Table':'98B8CB',
        'Oxide':'9298BC','Ash':'7AA4B6','Basalt':'698B9D','Rubber':'95B0BA','Tray':'AAAFD0'}
    for o in sc.objects:
        if o.type not in ('MESH','CURVE','FONT','SURFACE'):continue
        k=o.active_material.name.removeprefix('A350 | ')if o.active_material else o.name
        seq=SET if k.startswith('Set')else PRIMARY
        name=k if k.startswith('Set')else o.get('part',k)
        which=seed(str(name))
        value=scheme.get(k,seq[which%len(seq)])
        o.color=lin(value)


def stage_sc(sc,stage,proof):
    assert stage in ('Line','Palette','Clay')
    m=bpy.data.materials.new('A350 preview   /   '+stage)
    m.use_nodes=True
    g=m.node_tree
    bs=g.nodes.get('Principled BSDF')
    sink=g.nodes['Material Output']
    data=g.nodes.new('ShaderNodeObjectInfo')
    data.location=(-740.,0.)
    bs.inputs['Roughness'].default_value=.645
    bs.inputs['Metallic'].default_value=0.
    bs.inputs['IOR'].default_value=1.43
    sc.cycles.samples=4 if proof else 18
    sc.cycles.max_bounces=3
    sc.cycles.adaptive_threshold=.054
    sc.cycles.use_animated_seed=False
    if stage!='Line':
        for ob in sc.objects:
            if ob.active_material and ob.active_material.name.endswith('Set   |   Glass'):
                ob.hide_render=True
    if stage=='Line':
        # High-frequency tessellation is not an industrial edge. Encode
        # the *smooth* world normal and a small part signature instead.
        normal=g.nodes.new('ShaderNodeNewGeometry')
        s=g.nodes.new('ShaderNodeVectorMath');s.operation='MULTIPLY_ADD'
        g.links.new(normal.outputs['Normal'],s.inputs[0])
        s.inputs[1].default_value=(.361,)*3
        s.inputs[2].default_value=(.392,)*3
        a=g.nodes.new('ShaderNodeVectorMath');a.operation='MULTIPLY_ADD'
        g.links.new(data.outputs['Random'],a.inputs[0]);a.inputs[1].default_value=(.213,.141,.205)
        g.links.new(s.outputs[0],a.inputs[2])
        e=g.nodes.new('ShaderNodeEmission')
        g.links.new(a.outputs[0],e.inputs[0]);g.links.new(e.outputs[0],sink.inputs['Surface'])
        sc.cycles.samples=4 if proof else 10
        sc.cycles.max_bounces=0
        sc.cycles.use_adaptive_sampling=False
        sc.cycles.use_denoising=False
        sc.camera.data.dof.use_dof=False
        sc.view_settings.look='None'
        sc.view_settings.view_transform='Standard'
        sc.view_settings.exposure=0
    else:
        bg=sc.world.node_tree.nodes.get('Background')
        bg.inputs[0].default_value=(.72,.839,1.,1.)
        bg.inputs[1].default_value=.36
        sc.view_settings.look='AgX - Medium High Contrast'
        sc.view_settings.exposure=-.54 if stage=='Clay'else -.07
        if stage=='Clay':bs.inputs['Base Color'].default_value=lin('D8D4CE')
        else:
            decorate(sc)
            g.links.new(data.outputs['Color'],bs.inputs['Base Color'])
    for layer in sc.view_layers:layer.material_override=m
