"""A350 loose gauges, recorded independently of any powered equipment.
The bridge and GB9 are separate setups sharing one set of coordinates.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *

STYLE={'GB1':'Ruby','GB2':'ToolPom','GB3':'ToolPom','GB4':'Steel','GB5':'Champagne',
    'GB6':'Nickel','GB7':'Stock','GB8':'PaleGold','GB9':'RedPom',
    'PB1':'Crimson','PB2L':'Champagne','PB3':'PaleGold','PB4':'Stock',
    'P01':'Ruby','P02':'Champagne','PN3':'Ivory','P14':'Satin','P15':'Ash',
    'C61':'Nylon','C62':'Clear','C63':'Stock','PAN':'Tray','STEM':'Ash','PLATE':'Steel'}
TIMES=[(452,'XP',0.),(541,'XM',180.),(630,'YP',270.),(719,'YM',450.)]
# First frame, position, target, focal length, manual (optional) orthographic span.
VIEWS={
 'Hero':(1,(263,-665,427),(24,-28,-18),61,None),
 'Support':(39,(-260,-683,11),(22,-24,-15),55,None),
 'Bare':(89,(26,-28,680),(26,-28,0),55,None),
 'Guide':(124,(110,-277,255),(0,0,13),51,None),
 'Open':(158,(0,0,350),(0,0,16.25),55,None),
 'Lid':(262,(-146,-294,230),(0,0,13),50,None),
 'Pair':(302,(38,-140,390),(0,0,12),54,None),
 'Finish':(381,(110,-310,180),(0,0,23),51,None),
 'Closed':(423,(-170,-247,186),(0,0,16),47,None),
 'Weigh':(452,(0,0,540),(0,0,0),55,None),
 'Small':(770,(0,0,540),(0,0,0),55,None),
 'Last':(810,(-236,-563,441),(18,-22,-6),54,None)}
PLATES={'Hero':1,'Support':43,'Bare':101,'Guide':125,'Open':258,
       'Lid':269,'Pair':306,'Finish':386,'Closed':434,'Last':838}
PROBES={'zero':166,'two':194,'four':223,'six':258,**{n:t+12 for t,n,_ in TIMES},'P1':788}
SCENES=[(1,38,'Complete'),(39,123,'Empty'),(124,451,'Loading'),(452,769,'Four'),(770,850,'Small')]
TURN=6.
def tones():
    for k,col,m,r in [('Stock','F4F4F1',.01,.75),('Carbon','070809',.01,.88),
        ('RedPom','8C1A24',.04,.45),('ToolPom','242832',.05,.44),('Nylon','333843',.0,.63),
        ('Satin','AAB2BB',.66,.43),('Cloud','CCD1D4',0.,.68),('Paper','F4E4B6',.01,.47)]:
        material(k,col,m,r)
    m=material('Clear','EFFBFF',0.,.072)
    n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Transmission Weight'].default_value=.98
    n.inputs['IOR'].default_value=1.584
    m.diffuse_color=(*lin('DCFAFF')[:3],.24)
def strokes(k,data,c,parent):
    curve=bpy.data.curves.new(k+' / MARK','CURVE')
    curve.dimensions='3D';curve.bevel_depth=.091*K;curve.bevel_resolution=2;curve.use_fill_caps=True
    curve.materials.append(material('Paper'))
    z=8. if k=='GB1'else 8.1
    for line in data:
        sp=curve.splines.new('POLY')
        sp.points.add(len(line)-1)
        for p,(x,y)in zip(sp.points,line):p.co=(*V((x,y,z-.008)),1.)
    return obj(k+' / MARK',curve,c,parent)
def tiles(k,info,c,parent):
    key,z,rects=info
    def sheet(n,a,s,h):
        v=[];f=[]
        for x,y,w,b in a:
            i=len(v)
            v.extend([(x+u*w*.5,y+t*b*.5,h)for u,t in [(-1,-1),(1,-1),(1,1),(-1,1)]])
            f.append([i,i+1,i+2,i+3])
        return solid(n,v,f,s,c,parent,smooth=False)
    if k=='P01':yield sheet(k+' / ground',[(-24.,0.,15.,15.)],'Stock',z+.008)
    ob=sheet(k+' / '+key,rects,'Carbon',z+.018 if k=='P01'else z+.010)
    ob['label']=key
    yield ob
def span(o,intervals):
    states={1:False}
    for a,b in intervals:states[a]=True;states[b+1]=False
    for t,on in sorted(states.items()):
        if t>850:continue
        o.hide_render=not on;o.hide_viewport=not on
        for k in ('hide_render','hide_viewport'):o.keyframe_insert(data_path=k,frame=t)
def delta(o,pairs,axis=2):
    base=o.location[axis]
    for t,h in pairs:
        o.location[axis]=base+K*h
        o.keyframe_insert(data_path='location',index=axis,frame=t)
def slide(o,start,finish,lift):delta(o,[(start,lift),(finish,0.)])
def yaw(o,pairs):
    base=o.rotation_euler[2]
    for t,h in pairs:
        o.rotation_euler[2]=base+radians(h)
        o.keyframe_insert(data_path='rotation_euler',index=2,frame=t)
def progress(name,p,ob):
    if name=='Bridge':return [(1,123),(452,850)]
    if name=='Wide':
        if p['role']=='seat':return [(1,38),(452,769)]
        return [(1,38),(452,482),(532,571),(621,660),(710,769)]
    if name=='Small':return [(770,850)]
    code=p['code'];k=ob['ref']
    lo,hi=124,451
    if code=='GB8':
        t=310 if k.endswith('1')else 345
        # Linear keys throughout the threaded stroke keep dz = pitch * turns.
        for i in range(16):
            ob.location.z=K*(19.+3.3*i/15.)
            ob.rotation_euler[2]=2*pi*6.6*i/15.
            ob.keyframe_insert(data_path='location',index=2,frame=t+i)
            ob.keyframe_insert(data_path='rotation_euler',index=2,frame=t+i)
        ob.location.z=K*(19.+25.);ob.keyframe_insert(data_path='location',index=2,frame=t+24)
        hi=t+24
    if code=='C61':slide(ob,129,153,22.)
    if code=='P14':
        lo=[228,199,170,170,199,228][int(k[-1])-1]
        slide(ob,lo,lo+18,19.)
    if code in ('C62','C63'):
        lo=262;slide(ob,266,295,24.)
    if code in ('PN3','SH3-12'):
        # Cut to installed hardware. Torque and driver motion are not modelled.
        lo={1:336,2:302,3:302,4:371}[int(k.split('-')[2][0])]
    if code in ('PB2L','PB3','SH3-8','PB4'):
        lo=381;slide(ob,385,406,24.)
    if code=='SH2.5-10':lo=411
    return [(lo,hi)]

def make():
    sc=start();tones()
    data=getdata('beam')
    sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=4
    sc.render.image_settings.compression=65;sc.render.use_persistent_data=False
    sc.frame_start=1;sc.frame_end=850
    sc['scope']='Two independent benches. Scale body is an envelope. Assembly order only. Hardware appears installed at cuts. No applied torque or scale measurement.'
    sc['operation']='Remove the sample first. Raise empty GB2 6 mm to turn. Fit GB8 on GB9 only. Do not touch a live arm.'
    sc['revision']='A350 / GB / DR1'
    sc.render.resolution_x=1600;sc.render.resolution_y=1200
    sc.render.filepath='//../build/blender/beam-run/'
    meshes={}
    for k,d in data['parts'].items():
        m=mesh(k+' / '+d['title'],[tuple(x*1.e-7 for x in p)for p in d['v']],d['f'],[STYLE.get(k,'Oxide')])
        meshes[k]=m
    for n,q in data['groups'].items():
        c=coll(n+'   /   CAD')
        if n=='Bridge':
            plane=pivot('GB1 / pre-fitted feet',c)
            delta(plane,[(38,0.),(39,28.),(48,28.),(80,0.)])
        elif n=='Wide':
            turn=pivot('GB2 / unloaded index',c)
            lift=pivot('C6 / remove before turning',c,turn)
            y=[];seat=[];s=[]
            for t,_,angle in TIMES[1:]:
                # Sample exits before the seat moves. It remains hidden
                # while the spigot clears the bridge and the seat indexes.
                next_t=t-89
                s.extend([(next_t+17,0.),(next_t+30,37.),(t-9,37.),(t+2,0.)])
                seat.extend([(t-56,0.),(t-48,TURN),(t-22,TURN),(t-14,0.)])
                y.extend([(t-47,0. if not y else y[-1][1]),(t-23,angle)])
            delta(turn,seat);delta(lift,s);yaw(turn,y)
        for key,p in q.items():
            role=p['role'];k=p['code'];d=data['parts'][k]
            holder=plane if n=='Bridge'and role=='beam'else (turn if role=='seat'else lift)if n=='Wide'else None
            a=obj(n+' / '+key,meshes[k],c,holder)
            a.matrix_basis=mat4(p['T'])
            for nm,val in dict(ref=key,part=k,setup=n,group=role,stock=d['stock'],note=d['remarks'],mass_g=d['weight_g']).items():a[nm]=val
            if k not in ('GB7','C63','PB4','PN3'):
                rounds(a,.20 if k in ('PAN','GB5','PLATE','GB9')else .04 if k in ('C62','GB8')or k.startswith('SH')else .09,2)
            seen=progress(n,p,a)
            span(a,seen)
            if k in data['engrave']:span(strokes(k,data['engrave'][k],c,a),seen)
            if p['film']:
                for dec in tiles(k,p['film'],c,a):span(dec,seen)
    c=coll('Views   /   studio')
    main=stage(sc,c,-66.01,26000.,'Cloud');main.name='A  |  Bridge / stone'
    span(main,[(1,123),(452,850)])
    load=stage(sc,c,-.01,7000.,'Cloud');load.name='B  |  Loading / stone'
    span(load,[(124,451)])
    softbox(c,(0.,0.,0.),320.,.99)
    cams={}
    for name,(t,where,at,lens,width)in VIEWS.items():
        a=camera('GB · '+name,where,at,c,lens,orth=width)
        if where[:2]==at[:2]:a.rotation_euler=(0.,0.,0.)
        a.data.sensor_fit='HORIZONTAL'
        cams[name]=a
        mark=sc.timeline_markers.new(name,frame=t);mark.camera=a
    for name,t in PROBES.items():sc.timeline_markers.new('PHOTO '+name,frame=t)
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            if curve.data_path.startswith('hide_'):key.interpolation='CONSTANT'
                            elif 'GB8-'in action.name and curve.data_path in ('location','rotation_euler')and any(0<=key.co.x-t<=15 for t in (310,345)):
                                key.interpolation='LINEAR'
                            else:
                                key.handle_left_type='AUTO_CLAMPED'
                                key.handle_right_type='AUTO_CLAMPED'
    sc.frame_set(1);sc.camera=cams['Hero']
    return sc,cams

def main(args):
    sc,cams=make()
    proof='proof'in args
    if not proof and 'render'not in args:write(sc,'A350-Beam.blend')
    for name,t in {**PLATES,**PROBES}.items():
        if name not in args and 'all'not in args and not(name in PROBES and 'probes'in args)and not(name in PLATES and 'plates'in args):continue
        sc.frame_set(t)
        key=max((k for k,q in VIEWS.items()if q[0]<=t),key=lambda n:VIEWS[n][0])
        if sc.camera!=cams[key]:raise ValueError((name,t,sc.camera))
        if name in PLATES:
            x,y=(1760,1320)if name=='Hero'else(1440,1080)
            f=ART/('Beam'+name+'.png')
        else:
            x,y=1536,1152
            f=ROOT/'mechanical'/'Beam'/'Examples'/(name+'.png')
        f.parent.mkdir(parents=True,exist_ok=True)
        sc.render.resolution_x=x;sc.render.resolution_y=y
        sc.render.resolution_percentage=40 if proof else 100
        sc.cycles.samples=4 if proof else 32 if name in PLATES else 18
        sc.cycles.adaptive_threshold=.055 if proof else .026
        sc.render.filepath=str(WORK/('Beam'+name+'.png')if proof else f)
        bpy.ops.render.render(write_still=True)
        print('Beam',name,'done',flush=True)
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
