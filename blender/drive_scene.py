"""Native Blender Drive assembly and animation, imported only by Blender.
Generate Q1C caches, stand/transfer-q1 and engineering.drive_stage first.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from q1_scene import merge
from arm_scene import build,frame,pose,key
from c6_scene import graphics
from workcell_scene import assemble
import numpy as np

# All coordinates in mm. Ticks are read from the same 100 Hz animation as the rig.
SHOTS=[
 ('DriveHero',(-1790.,-740.,840.),(-14.,115.,219.),64.,1.68,3790),
 ('DriveLift',(-988.,-618.,689.),(-3.,107.,249.),51.,1.65,3500),
 ('DriveStation',(-1750.,-2680.,1080.),(0.,105.,-82.),55.,.89,3790),
 ('DriveBase',(46.,-304.,153.),(-44.,-113.,40.),64.,1.63,3500),
 ('DriveShoulder',(56.,-371.,282.),(32.,-111.,166.),64.,1.54,3500),
 ('DriveElbow',(-328.,-109.,531.),(-88.,79.,445.),53.,1.50,3500),
 ('DriveRoll',(-282.,211.,591.),(-85.,98.,458.),75.,1.55,3500),
 ('DriveWrist',(-321.,311.,473.),(-102.,181.,337.),70.,1.58,3500),
 ('DriveTool',(-416.,141.,337.),(-83.,201.,232.),59.,1.27,3500),
 ('DriveRoute',(-583.,155.,340.),(-10.,98.,240.),32.5,.98,3500),
 ('DrivePick',(-406.,36.,252.),(-58.,210.,109.),59.,1.56,3500)]
def scalar(owner,path,values):
    diff=np.abs(np.diff(values))>1.e-11
    which=np.flatnonzero(np.r_[True,diff]|np.r_[diff,True])
    x=np.column_stack([frame(which),values[which]]).astype(np.float32)
    assert owner.keyframe_insert(path,frame=1.)
    action=owner.animation_data.action
    bag=action.layers[0].strips[0].channelbag(owner.animation_data.action_slot)
    f=bag.fcurves[-1]
    assert f.data_path==path
    f.keyframe_points.add(count=len(x)-1)
    f.keyframe_points.foreach_set('co',x.ravel())
    f.keyframe_points.foreach_set('interpolation',np.full(len(x),1,dtype=np.uint8))
    f.update()
def poles(points,p):
    assert len(points)==len(p)
    for i,field in enumerate(('co','handle_left','handle_right')):
        points.foreach_set(field,(p[:,i,:]*K).astype(np.float32).ravel())
def cable(name,a,src,meta,group,root):
    active=a['bank']
    p=src[name]
    cu=bpy.data.curves.new('Axis   /   '+name,'CURVE')
    cu.dimensions='3D';cu.resolution_u=5
    cu.bevel_mode='ROUND';cu.bevel_depth=K*a['d']*.5;cu.bevel_resolution=3
    cu.use_fill_caps=True
    sp=cu.splines.new('BEZIER');points=sp.bezier_points
    base=p[0] if active else p
    points.add(len(base)-1)
    for v in points:v.handle_left_type=v.handle_right_type='FREE'
    poles(points,base)
    sp.use_smooth=True
    cu.materials.append(material('Jacket   /   '+a['col'],a['col'],.075,.37,.12))
    o=obj('Line    /    '+name,cu,group,root)
    o['line_id']=name;o['OD_mm']=a['d'];o['motion']=active or 'Fixed in parent'
    if not active:return
    # Elbow pitch and forearm roll occupy two 1D charts. A jump in absolute
    # key index at their shared pose would interpolate across unrelated keys.
    # Use linear relative weights here, including the change of charts.
    times=src[active];labels=meta['key_names'][active]
    assert len(times)==meta['ticks'] and len(p)==len(labels)
    zero=o.shape_key_add(name=labels[0],from_mix=False)
    timescale=[zero.frame]
    keys=cu.shape_keys;keys.use_relative=active=='P3'
    keys.name='Angles   /   '+name
    for i,t in enumerate(p[1:],1):
        b=o.shape_key_add(name=labels[i],from_mix=False)
        b.interpolation='KEY_LINEAR'
        poles(b.data,t)
        if keys.use_relative:
            scalar(keys,b.path_from_id('value'),np.maximum(0.,1.-abs(times-i)))
        else:timescale.append(b.frame)
    if not keys.use_relative:
        assert np.all(np.diff(timescale)>0.),(name,timescale)
        scalar(keys,'eval_time',np.interp(times,np.arange(len(p)),timescale))
def populate(d,rig,src):
    collection=coll('A350    /    Individual drive conductors')
    parents=dict(rig)
    r=coll('21   |   Floating clamp and wrist datum',collection)
    s=pivot('Y21   |   Clamp follower',r,rig['2']);s.rotation_mode='QUATERNION'
    x=src['S21'];t=frame(np.arange(len(x)))
    for i in range(3):key(s,'location',i,t,x[:,i]*K)
    for i in range(4):key(s,'rotation_quaternion',i,t,x[:,i+3])
    h=pivot('Y22   |   Elbow exit',r,rig['4'])
    h.matrix_basis=mat4(d['L22'])
    parents.update(S21=s,L22=h)
    tracks={}
    descriptions=['M1 • Pedestal','M2 • Shoulder','M3 • Terminal','M4 • Suspended joint','M5 / M6 • Wrist',
        'Yaw return','Upper arm','Roll and forearm','Wrist','Tool loop']
    for i,(tag,x)in enumerate(d['frames'].items()):
        tracks[tag]=(coll(f'{22+i:02d}   |   {tag}   /   {descriptions[i]}',collection),parents[x])
    for k,b in d['parts'].items():
        section,name=k.split('/')
        c,root=tracks[section]
        mat={'303c49':'Basalt','9b1b34':'Ruby','536579':'Steel','8996a4':'Nickel',
             'd5a55b':'PaleGold','28627a':'Ink'}[b['col']]
        if 'Wrap'in name:mat='Rubber'
        o=solid('Fitting   /   '+name,b['v'],b['f'],mat,c,root,.052)
        o['fitting']=k
        if name.endswith(('-H','-L')):o['scope']='Finished joint insulation envelope'
        if 'Wrap'in name:o['scope']='Tie envelope'
    for k,v in d['leads'].items():
        cable(k,v,src,d,*tracks[k.split('/')[0]])
    print('Curves',len(collection.all_objects),flush=True)
def station():
    sc=start()
    d=merge('C6')
    rm={'K17-2','K19','K16'}
    length=len(d['items'])
    d['items']=[a for a in d['items']if a['id']not in rm]
    assert len(d['items'])==length-3
    for k in 'P1 P2 P3 P4 P5 M1 M2V M2D M3 M4 M5 M6'.split():del d['wires'][k]
    meta=getdata('Drive')
    v=d['breakout']['C01']
    v['v']=v['v'][:-74];v['mm']=meta['lead_mm']
    assert v['v'][-1][0]==-74. and len(d['animation'])==meta['ticks']
    d['revision']='Drive'
    _,_,rig,items=build(sc,d,False)
    graphics(d,coll('17   |   C6'),items)
    sc,*_=assemble(sc)
    with np.load(WORK/'Drive.npz',allow_pickle=False)as src:populate(meta,rig,src)
    c=coll('93   |   Drive installation views')
    shots={k:(camera('Drive   /   '+k,p,a,c,d),r,t)for k,p,a,d,r,t in SHOTS}
    sc.name='A350    /    Drive    /    C6'
    sc['revision']='Q1-C  •  W01E  •  Y11, Y12, M3, Y21 and Y22  •  C6  •  F + H + CP'
    sc['reference']='Offline geometry. M01 is the axis envelope. T13 example 2 x 0.35 mm. No internal connector or changer model. No live controls.'
    sc['curves']='22 P0 lines. 75 trunk sections and 43 tails, 85 deform via native key shapes. Link positions at 100 Hz. No external animation script.'
    sc.render.filepath='//renders/Drive-'
    sc.render.resolution_x=1920;sc.render.resolution_y=1080
    from drive_story import cut
    with np.load(WORK/'Drive-Check.npz',allow_pickle=False)as src:
        sc.camera=cut(sc,d['animation'],dict(src),c)
    sc.frame_set(948)
    return sc,shots
def main():
    args=set(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else ())
    sc,shots=station()
    if 'write'in args:
        assert all(Path(p).name=='A350-Cabinet.blend'for p in bpy.utils.blend_paths(absolute=True,packed=False)if p)
        assert not any(o.library for o in sc.objects)
        view(sc);sc.cycles.device='CPU'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'A350-Drive.blend'),compress=True,relative_remap=True)
    print('Drive',len(sc.objects),sc.frame_end,len(bpy.data.shape_keys),flush=True)
    if 'skip'in args:return
    proof='proof'in args
    for k,(cam,ratio,t)in shots.items():
        if (args-{'proof','write'})and k not in args:continue
        pose(sc,frame(t))
        width=800 if proof else 2200
        render(sc,cam,k,width,round(width/ratio/2)*2,14 if proof else 64,proof)
if __name__=='__main__':main()
