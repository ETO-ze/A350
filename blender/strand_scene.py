"""Q1-C fixed posture. No external blend libraries and no playback drivers."""
import csv,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from q1_scene import merge
from wiring import rope
import numpy as np
Q=ROOT/'assembly'/'Q1C';W=ROOT/'wiring'/'Wrist'
def table(p):
    with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.reader(f))[1:]
def nodes():
    d={}
    for k,j,s,*xyz in table(W/'StrandNodes.csv'):
        g=d.setdefault(k,[])
        assert len(g)==int(j)
        g.append([float(s),*map(float,xyz)])
    return {k:np.array(v)for k,v in d.items()}
def controls(t):
    s=t[:,0];p=t[:,1:4];v=t[:,4:]
    a=p.copy();b=p.copy()
    d=np.diff(s)[:,None]/3.
    a[1:]-=v[1:]*d;b[:-1]+=v[:-1]*d
    return p,a,b
def color(d,k):
    name=k[:3]if k.startswith(('C01-','C02-'))else k.replace('QSL','SL')
    ident='Route   /   '+name
    material(ident,d['breakout'][name]['color'],.095,.325,.18)
    return ident
def curve(k,r,coat,t,group):
    data=bpy.data.curves.new('Centre   /   '+k,'CURVE')
    data.dimensions='3D';data.resolution_u=4;data.bevel_mode='ROUND'
    data.bevel_depth=K*r;data.bevel_resolution=4;data.use_fill_caps=True
    sp=data.splines.new('BEZIER');points=sp.bezier_points
    points.add(len(t)-1)
    for x in points:x.handle_left_type=x.handle_right_type='FREE'
    for prop,seq in zip(('co','handle_left','handle_right'),controls(t)):
        points.foreach_set(prop,(K*seq).astype(np.float32).ravel())
    sp.use_smooth=True;data.materials.append(material(coat))
    return obj(k+'   /   P1…P5',data,group)

def populate(sc):
    d=merge('C6')
    locations=json.loads((Q/'Datum.json').read_bytes())['frame_T']
    def world(frame,p):
        M=np.array(locations[frame])
        return np.array(p)@M[:3,:3].T+M[:3,3]
    placement={r[0]:np.array(r[5:],float).reshape(3,4)for r in table(Q/'Placement.csv')}
    meshes=loadmeshes(d)
    scene=coll('40    |    Reference hardware   +32 mm')
    families=['Pedestal','Shoulder','Elbow','Roll','Pitch','Wrist','Master interface','T1','T2','Covers','Table','Tool docks','Optics']
    groups={f'{i:02}':coll(f'{i:02}   |   {s}',scene)for i,s in enumerate(families,1)}
    tools=coll('14   |   C6 fixture',scene)
    instances={}
    for row in d['items']:
        x=row['id']
        T=placement[x].tolist()+[[0.,0.,0.,1.]]
        c=tools if row['frame']=='loadT1' else groups[row['stage']]
        a=place_part(dict(row,T=T),d,meshes,c,None)
        a['at_lift_mm']=32.
        instances[x]=a
    main=coll('01    |    22 axial cuts   /   P1…P5')
    sections=[coll(v,main)for v in ('01   /   Air','02   /   Drives','03   /   CAN pairs','04   /   Tool signals')]
    info={r[0]:r for r in table(W/'StrandList.csv')}
    for k,t in nodes().items():
        a,b,c=info[k][1:4]
        group=sections[0 if k.startswith('AH')else 1 if k.startswith('AX-')else 2 if k.startswith('C0')else 3]
        o=curve(k,float(c)*.5,color(d,k),t,group)
        o['core']=k;o['cut']=a;o['zones']=b;o['OD_mm']=float(c)
        o['model_mm']=float(info[k][4]);o['witness']='Reference posture only. Tap hardware omitted.'
    p0=coll('02    |    P0 at table    /    22')
    for k,v in d['breakout'].items():
        o=rope(k+'   /   P0',v['v'],v['d']/2,color(d,k),p0,None,4)
        o['at_table']=k
    wrist=coll('03    |    K26 to coupling   /   10')
    for k,f in d['wires'].items():
        if f['x']!='6':continue
        assert len(f['pt'])==1
        o=rope(k+'   /   outlet',world('6',f['pt'][0]),f['r'],color(d,k),wrist,None,4)
        o['at_coupler']=k
    assert len(wrist.objects)==10
    # The M branches are intentionally omitted. Their tap projections are
    # not cable joints. Geometric checking is based on the STEP, not tessellation.
    for i in ('09','12','13'):
        groups[i].hide_render=groups[i].hide_viewport=True
    from c6_scene import graphics
    graphics(d,tools,instances)
    tool=coll('15   |   T1 tool leads',scene)
    for k in ('ET','DSC','DSO'):
        x=d['wires'][k]
        o=rope(k+'   /   T1',world('T1',x['pt'][0]),x['r'],x['material'],tool,None,4)
        o['tool_wire']=k
    return scene,p0,wrist

SHOTS=[
 ('StrandArm',(-980.,372.,555.),(-60.,65.,258.),51.,1.2),
 ('StrandUpper',(-605.,-38.,591.),(-75.,104.,399.),58.,1.55),
 ('StrandRoll',(-380.,-404.,293.),(7.,-43.,116.),64.,1.55),
 ('StrandFan',(230.,-110.,387.),(-32.,184.,271.),63.,1.45),
 ('StrandOnly',(-515.,-1188.,684.),(-174.,4.,164.),53.,1.10),
 ('StrandElbow',(-300.,247.,566.),(-70.,76.,410.),61.,1.56)]
def build():
    sc=start()
    sc.name='A350    /    Q1-C    /    Strands'
    sc['revision']='K26-3 • T1 +32 mm • 22 P1–P5 cores • no splice bodies or drive tails'
    sc.frame_start=sc.frame_end=1
    sc.render.resolution_x=1968;sc.render.resolution_y=1640
    scene,p0,wrist=populate(sc)
    lamps=coll('94    |    Lighting and study cameras')
    softbox(lamps,(-60.,28.,288.),568.,1.12)
    stage(sc,lamps,-130.,70000,'Studio')
    shots={}
    for i,(k,p,a,lens,aspect) in enumerate(SHOTS):
        shots[k]=camera(f'{i+1:02}   /   '+k,p,a,lamps,lens),aspect
    only,aspect=shots['StrandOnly']
    axes=np.array(only.rotation_euler.to_matrix())
    points=[]
    for obj_ in sc.objects:
        if not any(item in obj_ for item in ('core','at_table','at_coupler')):continue
        spline=obj_.data.splines[0]
        pts=spline.bezier_points if spline.type=='BEZIER'else spline.points
        points.extend(tuple(p.co[:3])for p in pts)
    flat=np.array(points)@axes
    lo,hi=flat.min(0),flat.max(0)
    at=(lo+hi)*.5;at[2]=hi[2]+10.
    only.data.type='ORTHO'
    only.data.ortho_scale=max(hi[0]-lo[0],(hi[1]-lo[1])*aspect)*1.18
    only.location=axes@at
    sc.camera=shots['StrandArm'][0]
    return sc,scene,shots
def main():
    sc,scene,shots=build()
    args=set(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else ())
    if 'write'in args:write(sc,'A350-Strands.blend')
    if 'skip'in args:return
    proof='proof'in args
    for k,(cam,aspect)in shots.items():
        if args-{'write','proof'}and k not in args:continue
        scene.hide_render=(k=='StrandOnly')
        width=720 if proof else 2160
        render(sc,cam,k,width,round(width/aspect/2)*2,12 if proof else 72,proof)
if __name__=='__main__':main()
