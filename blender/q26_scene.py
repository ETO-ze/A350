"""Q26 interchangeable cassettes and YT1 wiring, in a separate Blender file."""
from pathlib import Path
import sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from q26_story import *
from electronics import Body
from arm_scene import key
from bpy_extras.object_utils import world_to_camera_view

def appearance(n,mat):
    if mat.startswith('Wire '):return material(mat,mat[5:],.04,.36,.17)
    return material(mat)

def stratify(m,p):
    u=m.uv_layers.new(name='Gerber • customer face')
    for side in ('Top','Bottom'):
        h=tex_material('YT1',side)
        h.diffuse_color=lin('921129')
        m.materials.append(h)
    for face in m.polygons:
        if abs(face.normal.z)<.96:continue
        face.material_index=1 if face.normal.z<0. else 2
        for i in face.loop_indices:
            x,y,_=p[m.loops[i].vertex_index]
            u.data[i].uv=((x+17.)/34.,(KIT['mid']+15.-y)/30.)

def contact(r,j,c):
    """Display details inside the PA keepout. No active spring simulation."""
    x,z,n,d=KIT['jst'][j]
    p=155.25
    b=Body()
    stem=r.startswith('YJ')
    w=2*n+2
    def pad(m,u,v,y,a,l,h):b.block(m,x+u,p+y,z+v*d,a,h,l)
    if stem:
        pad('Ivory',0,2.35,.45,w,11.7,.90)
        pad('Ivory',0,-1.45,2.20,w,4.1,3.32)
        pad('White',0,1.38,4.04,w-.35,2.66,2.08)
        pad('Ivory',0,4.97,5.53,w,6.45,.61)
        pad('Ivory',0,5.65,6.18,w*.44,3.4,.87)
        pad('White',0,3.9,6.82,w*.435,1.94,.54)
        for s in (-1,1):
            pad('Ivory',s*(w/2-.38),4.60,3.12,.76,7.2,5.53)
            pad('White',s*(w/2-.47),1.35,4.45,.85,2.15,1.84)
            b.tube('Ivory',x+s*(n+.5),p-.68,z+2.10*d,.49,1.62,22,'Y')
        for a in range(n):
            t=d*(2*a-(n-1))
            pad('Tin',t,0.,-.35,.42,.46,6.0)
            pad('Tin',t,3.7,2.60,.40,7.4,.42)
            pad('Ivory',t,-.73,3.51,1.46,2.11,1.12)
    else:
        pad('Ivory',0,9.15,3.30,w-.35,2.25,5.60)
        pad('Ivory',0,5.30,3.28,w-1.7,5.90,4.02)
        pad('White',0,8.18,6.44,w*.34,2.36,.89)
        for a in range(n):
            u=d*(2*a-(n-1))
            pad('Ink',u,10.276,3.25,1.42,.045,1.66)
            pad('White',u,9.02,6.10,1.56,1.77,.19)
            pad('Tin' if j!='3'or a!=3 else'Ink',u,9.14,6.205,.93,.65,.03)
    return piece(r,b,c,None,.046)

def et_m8(c):
    a=Body()
    a.tube('Rubber',0.,48.5,-91.0,4.70,23.0,36)
    a.tube('Ink',0.,48.5,-104.,3.48,9.8,36)
    a.tube('Nickel',0.,48.5,-75.40,5.0,11.,48)
    for z in [-71.8,-79.2]:a.tube('Steel',0.,48.5,z,5.15,.68,56)
    for j in range(36):
        ang=j*math.tau/36.
        a.tube('Nickel',4.99*math.cos(ang),48.5+4.99*math.sin(ang),-75.6,.168,6.4,8)
    for z in [-84.,-93.,-95.,-97.,-99.,-101.]:
        a.tube('Basalt',0.,48.5,z,4.86,.65,48)
    for z in [-104.,-105.4,-106.8]:a.tube('Ink',0.,48.5,z,3.76,.7,36)
    return piece('M8   /   ET',a,c,None,.029)

def add_labels(n,r,o,c):
    children=[]
    def label(value,p,size,ink='PaleGold',ang=0.,rot=None):
        a=text('Mark   |   '+n+'   /   '+value,value,p,size,ink,c,o,ang=ang,rotation=rot)
        a.visible_shadow=False
        a['type']='Display only'
        children.append(a)
    if n in ('YP1','YP2','YP3'):
        x,z,m,d=KIT['jst'][n[-1]]
        value={'YP1':'ET','YP2':'C','YP3':'O'}[n]
        label(value,(x,162.154,z+8.2*d),1.21,'Ink',rot=(-pi/2.,0.,0.))
    if n=='Q26P':
        label('A350   /   Q26',(0.,-36.,10.015),5.65)
        label('TOOL   REST',(0.,36.,10.015),3.45,'Ivory',180)
    if n in ('T1-stand','T2-stand'):
        label(n[:2],(0.,-15.,10.03),10.0)
    if r['ref']=='MH16':
        label('A350',(15.318,-.08,29.),4.8,'Ivory',rot=(0.,pi/2.,0.))
        label('T1',(-15.318,.05,29.),4.2,'PaleGold',rot=(0.,-pi/2.,0.))
    if r['ref']=='Q26A':
        label('Q26',(-.05,23.1,11.624),3.5,'Ink')
    if r['ref']=='Q26G':
        label('ET',(0.,-102.,-89.222),2.1,'Ink',rot=(pi,0.,0.))
    if r['ref']=='M9PV':
        b=Body()
        b.block('Amber',0.,10.2,-3.48,1.91,2.8,.21)
        b.tube('Nickel',0.,17.5,-4.02,1.12,.14,32)
        b.block('Ink',0.,17.5,-4.107,1.74,.20,.05)
        children.append(piece(n+'   /   switch details',b,c,o,.026))
    return children

def trajectories(k,n,r,o,kids):
    # At cuts the orientation change is a cut, never a 180 degree sweep
    # through the bench. On every leg the translational curves are linear
    # samples of a fifth-order time law. No controller feedback is assumed.
    tt=np.arange(1,LAST+1,dtype=int)
    pose=np.empty((LAST,3));prev=None
    for i in tt:
        f=int(i)
        fitted,M=state(f,k,n,r)
        if prev!=fitted:
            for ob in [o,*kids]:
                for tag in ('hide_render','hide_viewport'):
                    setattr(ob,tag,not fitted)
                    ob.keyframe_insert(tag,frame=f)
            prev=fitted
        pose[f-1]=M[:3,3]
        if f in CUTS:
            q=mat4(M).to_quaternion()
            o.rotation_mode='QUATERNION'
            o.rotation_quaternion=q
            o.keyframe_insert('rotation_quaternion',frame=f)
    for j in range(3):
        if np.ptp(pose[:,j])<1.e-7:o.location[j]=pose[0,j]*K
        else:key(o,'location',j,tt,pose[:,j]*K)

CUTS={a for _,a,b in keys()}

def build():
    for name,h in KIT['sources'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,name
    sc=start()
    sc.name='A350   |   Q26   •   Cold fixture'
    sc.frame_start=1;sc.frame_end=LAST
    sc.render.resolution_x,sc.render.resolution_y=SIZE
    sc['revision']='Q26   /   YT1   •   A350'
    sc['scope']='Customer interfaces only. Isolated and supported bench study. The master and the robot are absent. No gas release or installation approval.'
    sc['cuts']='Detail shots face up. Poses and actual W01-dimensions in mechanical/Interface/Q26/Fit. Empty worktables only. Use a single transferable 4-post stand.'
    sc['materials']='Mask, copper and silk from the issued Gerber. JST PA and M8 exteriors are display proxies, not spring or lock motion.'
    models={}
    with np.load(LOC/'mesh.npz')as npz:
        for code,x in KIT['library'].items():
            p=npz['v'+x['key']].astype(float)
            f=npz['f'+x['key']]
            m=mesh(code,(p*K).tolist(),f.tolist(),[appearance(code,x['mat'])])
            if code=='YT1':stratify(m,p)
            models[code]=m
    top={k:coll(k+'   /   '+('Gripper'if k=='T1'else 'Vacuum'))for k in KIT['frames']}
    groups={}
    ident=coll('03   /   Marks   •   visual only')
    for k,n,r in data():
        M=r['ref']
        label=r['kind']
        if k=='T1'and (n.startswith(('Y','DS','Q26F'))or n in ('T1-C','T1-O'))and label=='slide':label='YT1'
        if (k,label)not in groups:groups[k,label]=coll(k+'   /   '+label,top[k])
        c=groups[k,label]
        if n.startswith(('YJ','YP')):o=contact(n,n[-1],c)
        elif n=='T1-M8-tail':o=et_m8(c)
        else:
            o=obj(n,models[M],c)
            if not n.startswith(('ET','DS','AT'))and M not in ('Q26K','Q26H','YT1'):
                rounds(o,.036 if M.startswith(('SH','M9'))else (.09 if M.startswith('Q26')else .10),2)
        o.name=k+'  |  '+n
        o['tool']=k;o['ref']=n;o['part']=M
        o['group']=r['kind']
        for prop in ('mass','supply','method','desc'):o[prop]=KIT['library'][M][prop]
        kids=add_labels(n,r,o,ident)
        trajectories(k,n,r,o,kids)
    for act in bpy.data.actions:
        for l in act.layers:
            for st in l.strips:
                for b in st.channelbags:
                    for c in b.fcurves:
                        for f in c.keyframe_points:
                            f.interpolation='CONSTANT'if c.data_path!='location'or int(f.co[0])+1 in CUTS else 'LINEAR'
    cameras=coll('04   /   Cameras')
    for j,(s,(_,a,b))in enumerate(zip(SHOTS,keys())):
        name,first,kind,ctr,direction,w,lens=s
        ray=Vector(direction).normalized()*(w*lens/36.)
        at=Vector(ctr)
        cam=camera('Q26  |  '+name,at+ray,at,cameras,lens)
        cam.data.passepartout_alpha=1.
        sc.timeline_markers.new('%02d   /   '%(j+1)+name,frame=first).camera=cam
        if name in ('Pair','Cartridge','Ready','Sensors'):
            for f in range(a,b+1):
                x=mix(f,a,b)
                v=Matrix.Rotation((x-.5)*.30,3,'Z')@ray
                cam.location=V(at+v*(1.038-.08*x))
                cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
                cam.keyframe_insert('location',frame=f)
                cam.keyframe_insert('rotation_euler',frame=f)
    lights=coll('05   /   Studio')
    softbox(lights,(0,160,86),504.,.925)
    light('05   /   Facing edge',(0,66,111),(-253,-61,257),240.,42.,(.97,.93,.92),lights,47)
    material('Backdrop','59616E',.16,.52)
    stage(sc,lights,-.09,21000.,'Backdrop')
    sc.view_settings.exposure=.25
    sc.frame_set(1)
    sc.camera=sc.objects['Q26  |  Pair']
    sc.render.filepath='//../build/Q26/frames/####'
    sc.camera.data.lens=76.
    write(sc,FILE.name)
    print('written',FILE,len(sc.objects),flush=True)

def pictures(frames,proof):
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    use_device(sc)
    sc.render.threads_mode='FIXED'
    sc.render.threads=4
    sc.render.resolution_x,sc.render.resolution_y=(800,450)if proof else(2000,1125)
    sc.cycles.samples=6 if proof else 52
    D=LOC/('proof'if proof else'cards')
    D.mkdir(exist_ok=True)
    for n in frames or STILLS:
        u=int(n)if n.isdigit()else STILLS[n]
        sc.frame_set(u)
        assert sc.camera.name.endswith(shot(u)[0]),(u,n,sc.camera.name)
        sc.render.filepath=str(D/(n+'.png'))
        bpy.ops.render.render(write_still=True)
        print(n,u,flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if 'make'in args:build()
    for tag in ('proof','pictures'):
        if tag in args:pictures(args[args.index(tag)+1:],tag=='proof')
