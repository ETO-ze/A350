"""Assemble the four-ring gauge on the pre-changer flange, with STEP-derived solids."""
import sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *

DIRECT=ROOT/'mechanical'/'Datum'
MODEL=DIRECT/'STEP'/'D61-A61.step'
VIEWS=[('Gauge',1,(144,-193,242),(-2.,-2.,3.),64),
       ('Lift',26,(-182.,-236.,187.),(0.,0.,19.),57),
       ('Keys',101,(14.,-76.,-104.),(0.,0.,21.),61),
       ('Seat',126,(-197.,-224.,148.),(-3.,0.,15.),55),
       ('Front',201,(-2.5,-1.5,340.),(-2.5,-1.499,2.),58)]
STILLS={'Gauge':1,'Lift':92,'Keys':113,'Seat':138,'Front':213}
def lift(name,o):
    if name=='D61':
        keys=[(1,0.),(68,0.),(88,22.),(140,22.),(160,0.),(220,0.)]
        for f,z in keys:
            o.location.z=K*z
            o.keyframe_insert('location',index=2,frame=f)
    if name.startswith('S'):
        # 6.0 mm engagement and 0.7 pitch. Last thread turn precedes lift.
        for f,z in [(1,0),(26,0),(58,6),(68,29),(88,51),(140,51),(160,29),(170,6),(202,0),(220,0)]:
            o.location.z=z*K
            o.rotation_euler.z=min(z,6.)*2*pi/.7
            o.keyframe_insert('location',index=2,frame=f)
            o.keyframe_insert('rotation_euler',index=2,frame=f)
def hidden(o,back=False):
    for f,flag in ((1,False),(101,True),(126,False)):
        o.hide_render=flag!=back;o.hide_viewport=flag!=back
        o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
def mark(data,c,parent):
    curve=bpy.data.curves.new('D61 • MARK','CURVE')
    curve.dimensions='3D';curve.bevel_depth=.130*K;curve.bevel_resolution=2;curve.use_fill_caps=True
    curve.materials.append(material('IvoryGold'))
    for label,line in data['marks']:
        s=curve.splines.new('POLY');s.points.add(len(line)-1)
        for p,(x,y)in zip(s.points,line):p.co=(*V((x,y,7.99)),1.)
    return obj('D61 / MARK',curve,c,parent)
def index_mark(c,base):
    # A removable ink witness over the exposed centre, never a machined cut.
    v=[(-1.5,13.2,.006),(0.,15.4,.006),(1.5,13.2,.006)]
    return solid('A61 / WITNESS',v,[(0,2,1)],'Cold',c,base,smooth=False)
def make():
    sc=start();data=getdata('datum')
    assert data['source']==hashlib.sha256(MODEL.read_bytes()).hexdigest()
    for k,col,m,r in [('Alloy','CCD3D8',.8,.29),('RedShell','9E142B',.49,.235),
                      ('GoldPlate','EDAC50',.68,.29),('Driver','555961',.65,.24),('Cold','282F38',.5,.34),
                      ('IvoryGold','FFE1A3',.38,.36),('SlateD','D9DADF',.02,.61)]:
        material(k,col,m,r)
    C=coll('01    /    D61   •   removable');B=coll('02    /    A61   •   reference')
    for name,d in data['objects'].items():
        role=d['role'];col={'datum':'GoldPlate','origin':'Cold','use':'Driver','gauge':'RedShell'}[role]
        layer=B if role in ('origin','datum')else C
        v=d['vertices'];t=d['triangles']
        if role=='use':
            x,y=[.5*(min(a[i]for a in v)+max(a[i]for a in v))for i in (0,1)]
            v=[(a-x,b-y,z)for a,b,z in v]
        o=solid(name,v,t,col,layer,bevel=.08 if role=='gauge'else .05)
        if role=='use':o.location=V((x,y,0))
        if role=='gauge':
            o.data.materials.append(material('Alloy'))
            for f in o.data.polygons:
                z=f.center.z/K
                x,y=f.center.x/K,f.center.y/K
                bore=any((x-u)**2+(y-v)**2<6.025**2 for u,v,_ in data['rings'])
                if z>8.0001 or z<.601 or bore:f.material_index=1
            mark(data,C,o)
        else:hidden(o)
        if name=='A61':hidden(index_mark(B,o))
        o['source_name']=name;o['role']=role
        lift(name,o)
    gallery=coll('03    /    Light')
    hidden(stage(sc,gallery,-14.105,2400,'SlateD'))
    material('PinGround','3D4654',0.,.83)
    top=stage(sc,gallery,88,2300,'PinGround')
    hidden(top,True)
    softbox(gallery,(0,0,7),202,.9)
    light('06 / Gauging face',(0,0,22),(70,100,-120),165,17,(1.,.96,.91),gallery,125)
    light('07 / Pin relief',(0,0,22),(-60,-110,-180),230,28,(.89,.96,1.),gallery,157)
    cameras=[]
    for name,f,where,target,lens in VIEWS:
        cam=camera('D61 | '+name,where,target,gallery,lens)
        mk=sc.timeline_markers.new('D61   /   '+name,frame=f);mk.camera=cam
        cameras.append(cam)
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation='CONSTANT'if curve.data_path.startswith('hide_')else'LINEAR'
    sc['source_sha256']=data['source']
    sc['scope']='Isolated flange only. Bolt motion grouped for teaching. Hold the plate externally. No tool changer, power or real drive.'
    sc.render.resolution_x=1440;sc.render.resolution_y=1200
    sc.frame_start=1;sc.frame_end=220;sc.frame_set(1);sc.camera=cameras[0]
    sc.render.filepath='//../build/blender/D61/'
    sc.render.threads_mode='FIXED';sc.render.threads=4
    write(sc,'A350-D61.blend')
    if '--' in sys.argv:
        for key,t in STILLS.items():
            if key not in sys.argv[sys.argv.index('--')+1:]:continue
            sc.frame_set(t);assert sc.camera.name=='D61 | '+key
            sc.cycles.device='CPU';sc.cycles.samples=32
            sc.render.filepath=str(ART/('D61'+key+'.png'))
            bpy.ops.render.render(write_still=True)
if __name__=='__main__':make()
