"""Station P1. Six physical link transforms, actuated fingertips, two fixtures and tray work."""
import sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from electronics import Body
from wiring import rope
import numpy as np
RATE=25
def frame(t):return 1+t*RATE/100.
def pose(sc,f):
    sc.frame_set(math.floor(f),subframe=f-math.floor(f))
def key(o,attr,index,t,v):
    # Drop only interior samples on strictly constant plateaux.
    v=np.asarray(v,dtype=np.float64);t=np.array(t)
    diff=np.abs(np.diff(v))>1e-11
    keep=np.r_[True,diff]|np.r_[diff,True]
    vals=np.column_stack([t[keep],v[keep]]).astype(np.float32)
    o.keyframe_insert(attr,index=index,frame=float(vals[0,0]))
    act=o.animation_data.action
    bag=act.layers[0].strips[0].channelbags[0]
    f=next(w for w in bag.fcurves if w.data_path==attr and w.array_index==index)
    f.keyframe_points.add(count=len(vals)-1)
    f.keyframe_points.foreach_set('co',vals.ravel())
    f.keyframe_points.foreach_set('interpolation',np.full(len(vals),1,dtype=np.uint8))
    f.update()
def rig(sc,d,root):
    c=coll('00   |   Six-axis armature',root)
    a={'0':pivot('A350   |   Datum',c)}
    h,L,B=d['dims']
    loc=[(0.,0.,0.),(0.,0.,h),(0.,L,0.),(0.,0.,0.),(0.,B,0.),(0.,0.,0.)]
    desc=['Pedestal','Shoulder','Elbow','Roll','Wrist','Tool']
    t=np.array([frame(z[0])for z in d['animation']])
    q=np.radians(np.array([z[1]for z in d['animation']]))
    for j,ax in enumerate((2,0,0,1,0,1),1):
        x=pivot(f'J{j}   |   '+desc[j-1],c,a[str(j-1)])
        x.location=V(loc[j-1]);x.rotation_mode='XYZ'
        x['low_deg'],x['high_deg']=d['limits'][j-1]
        x['axis']=('-' if j==1 else '+')+'XYZ'[ax]
        key(x,'rotation_euler',ax,t,(-1 if j==1 else 1)*q[:,j-1])
        a[str(j)]=x
    for k,label in [('T1','Gripper'),('T2','Vacuum'),('loadT1','Carrier'),('loadT2','Coupon')]:
        x=pivot(k+'   |   '+label,c,a['0'])
        p=np.array([z[2][k]for z in d['animation']])
        for i in range(3):key(x,'location',i,t,p[:,i]*K)
        if k in ('T1','T2'):x.rotation_euler.x=-pi/2
        a[k]=x
    for s,sg in (('L',-1),('R',1)):
        x=pivot(s+'   |   Finger',c,a['T1'])
        key(x,'location',0,t,[z[3]*K*sg for z in d['animation']]);a[s]=x
    sc.render.fps=RATE;sc.frame_start=1;sc.frame_end=round(t[-1])
    last=None
    for idx,k in enumerate(d['steps']):
        step=k['section']
        if last!=step:
            sc.timeline_markers.new(f'{idx+1:02d}  {step}',frame=round(frame(k['start'])))
            last=step
    sc.frame_set(1)
    return a

def audit(sc,d,roots,save=False):
    worst=0.;test={}
    for tick,ref in d['poses'].items():
        at=frame(int(tick));pose(sc,at)
        row={}
        for k,tr in ref.items():
            calc=roots[k].matrix_world
            gt=mat4(tr);deviation=np.max(abs(np.asarray(calc)-np.asarray(gt)))
            if deviation>1.e-4:raise ValueError((tick,k,deviation,calc,gt))
            worst=max(worst,deviation)
            row[roots[k].name]=[[round(z,7)for z in x]for x in list(gt)[:3]]
        test[str(at)]=row
    print('Tested',len(test),'poses',len(roots),'frames, error',worst,flush=True)
    if save:
        (OUT/'PoseAudit.json').write_text(json.dumps({'transforms':'world space, Blender Units','samples':test},
            separators=(',',':'),ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    pose(sc,1.)

def graphics(sc,d,root,a,items):
    ink=coll('19   |   Fiducials and indexing',root)
    def code(id,x,y,z,width,parent,background=False):
        grid=d['markers'][str(id)]
        b=Body()
        if background:
            b.block('Flag',x,y,z+.016,width*4/3,width*4/3,.032);z+=.032
        pitch=width/6
        for i,row in enumerate(grid):
            for j,white in enumerate(row):
                if not white:b.block('Ink',x+(j-2.5)*pitch,y+(2.5-i)*pitch,z+.008,pitch,pitch,.016)
        piece('Aruco 4x4   |   '+str(id),b,ink,parent,0)
    for k,(u,v)in d['targets'].items():code(k,u,v,.203,24.,a['0'])
    for k,(u,v,z)in d['witness'].items():code(k,u,v,z+.002,12.,a['0'])
    if 'carrier_tags'in d:
        for ident,x0 in d['carrier_tags']:
            code(ident,x0,0.,-7.198,12.,a['loadT1'])
    else:code(11,-24.,0.,-21.996,12.,a['loadT1'],True)
    code(12,0.,15.,.004,12.,a['loadT2'],True)
    # Contained artwork only. No light or contour changes to the collision geometry.
    series='A350   /   '+d.get('revision','P1')
    text('Bench / A350',series,(292.,-127.,.036),14.,'Silk',ink,a['0'])
    for i,(x,u,des)in enumerate([(-267.,-214.,'01   /   GRIP'),(267.,214.,'02   /   VAC')]):
        text('Dock / '+str(i),des,(x,-110,.036),11.,'Silk',ink,a['0'])
        text('Destination / '+str(i),'T'+str(i+1)+'   /   OUT',(u,92,.036),8.,'Silk',ink,a['0'])
    # Small production markings on the full-width stock, clear of countersinks and windows.
    text('A350 series','A 3 5 0',(94,0.,10.84),7.8,'PaleGold',ink,items['K12'])
    text('Stand serial',series,(0,-71.05,16.7),6.3,'PaleGold',ink,items['K02'],rotation=(pi/2,0,0))
    text('V02 label','A 3 5 0',(20.05,0,631),13.,'PaleGold',ink,items['V02'],rotation=(pi/2,-pi/2,0))
    b=Body()
    b.tube('Optic',0.,0.,-40.52,16.,.12,72)
    b.tube('Silicon',0.,0.,-39.5,19.65,1.9,72)
    for z in (-33.,-31.,-17.):b.tube('Champagne'if z==-17 else 'Ash',0,0,z,19.65,.73,72)
    piece('Objective   /   Optical finish',b,ink,items['OPT'],.064)
    b=Body()
    # Graphic lens wells, no change to the purchased ring-light envelope.
    for j,(r,count) in enumerate([(34.,37),(43.,43),(52.,53)]):
        for i in range(count):
            theta=(i+.5*(j%2))*2*pi/count;x,y=r*cos(theta),r*sin(theta)
            b.tube('Nickel',x,y,-31.527,2.34,.052,12)
            b.tube('Ivory',x,y,-31.566,1.88,.04,12)
    piece('LDR    /    Light face',b,ink,items['LDR'],0.)
    for uid,slug in ((1,'A350'),(2,'AXIS')):
        for j,ch in enumerate(slug):
            a0=radians(45.+(j-1.5)*3.8)
            text('Apron %d'%uid,ch,(137.12*sin(a0),-137.12*cos(a0),34.3),11.8,'PaleGold',
                 ink,items['K21-'+str(uid)],rotation=(pi/2,0.,a0))
    b=Body()
    for u in (()if 'breakout'in d else(-311.,-299.,-216.,-171.,-131.,-105.)):
        b.tube('Champagne',u,-117.,56.,11.61,2.4,48,'X')
    for v in (115.,360.,536.):
        b.tube('Champagne',-6.5,449.,v,3.24,7.,24)
        b.tube('Crimson',6.5,449.,v,3.24,7.,24)
    piece('Permanent lead bands',b,ink,a['0'],0.)
    return ink
def looms(d,root,a):
    material('Braid','23272d',.16,.60,.03)
    m=material('Braid');tree=m.node_tree
    noise=tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=182.
    noise.inputs['Detail'].default_value=1.7
    bump=tree.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.0015
    bump.inputs['Strength'].default_value=.42
    coord=tree.nodes.new('ShaderNodeTexCoord')
    tree.links.new(coord.outputs['Object'],noise.inputs['Vector'])
    tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],tree.nodes.get('Principled BSDF').inputs['Normal'])
    c=coll('18   |   Dress packs and instrument leads',root)
    for name,w in d['wires'].items():
        p=np.array(w['pt'])
        coat='Braid'if name.startswith('P')else w['material']
        if name in d.get('breakout',{}):
            coat='P0 | '+name;material(coat,d['breakout'][name]['color'],.06,.34,.15)
        o=rope('Line   |   '+name,p[0],w['r'],coat,c,a[w['x']],4)
        o['harness_id']=name
        o['at_park_mm']=w['mm']
        o['endpoints']=w['nodes']
        if len(p)>1:
            t=np.array([frame(x) for x in d['wire_time']])
            for i in range(p.shape[1]):
                for ax in range(3):
                    u=p[:,i,ax]
                    if np.ptp(u)>1.e-5:
                        key(o.data,'splines[0].points[%d].co'%i,ax,t,u*K)
    if 'breakout'in d:
        p0=coll('18B  |   P0  •  22 paths',root)
        for k,v in d['breakout'].items():
            label='P0 | '+k
            material(label,v['color'],.05,.37,.12)
            o=rope('Breakout   |   '+k,v['v'],v['d']/2,label,p0,a['0'],3)
            o['P0_id']=k;o['OD_mm']=v['d'];o['cold_mm']=v['mm']
    return c

def service(root,a,split=False):
    # Same fixed service-exit curves as wiring/Cell/Bench. Lower ends are behind the tabletop.
    sys.path.insert(0,str(ROOT))
    from a350.bench import PASS,tails
    c=coll('20   |   Bench feedthroughs',root)
    b=Body()
    for name,r,p in tails():
        if split and name=='P0':continue
        m=rope('Fixed extension   |   '+name,p,r,'Braid' if name=='P0'else'Rubber',c,a['0'],4)
        m.hide_select=True
    for x,y,d,inner,lip in PASS.values():
        b.tube('Rubber',x,y,-85.,lip/2,2.,64)
        b.tube('Ink',x,y,-83.955,inner/2,.1,56)
    piece('Bench openings',b,c,a['0'],.04).hide_select=True
def build(sc,d,save):
    root=coll('A350    /    Cell 01')
    a=rig(sc,d,root)
    audit(sc,d,a,save)
    models=loadmeshes(d);items={}
    sections=['Pedestal','Shoulder','Elbow','Wrist roll','Wrist pitch','Wrist yaw',
        'Coupling master','Tool 01 • gripper','Tool 02 • cups','Motor covers','Deck and nests','Tool docks','Vision bridge']
    parts={str(i+1).zfill(2):coll(str(i+1).zfill(2)+'   |   '+v,root)for i,v in enumerate(sections)}
    for row in d['items']:
        o=place_part(row,d,models,parts[row['stage']],a[row['frame']])
        items[row['id']]=o
    ink=graphics(sc,d,root,a,items)
    looms(d,root,a)
    service(root,a,'breakout'in d)
    l=coll('90   |   Light and lens')
    stage(sc,l,-86.06,70000,'Studio')
    softbox(l,(0.,75.,217.),816.,.83)
    overview=camera('00   /   Work cell',(1960.,476.,1180.),(0.,118.,315.),l,53.)
    motion=camera('01   /   Assembly',(1234.,-966.,954.),(0.,110.,191.),l,49.)
    story=camera('02   /   Pick',(1002.,632.,637.),(-50.,106.,225.),l,66.)
    hero=camera('03   /   Axis',(880.,-350.,546.),(4.,102.,241.),l,63.)
    close=camera('04   /   Carrier fingers',(164.,-43.,162.),(-56.,217.,94.),l,58.)
    change=camera('05   /   Coupler',(-497.,-467.,331.),(-267.,-60.,164.),l,64.)
    optical=camera('06   /   Suction',(303.,533.,194.),(55.,239.,95.),l,56.)
    wrist=camera('07   /   Dress',(-681.,148.,482.),(-55.,150.,295.),l,61.)
    eye=camera('08   /   Imager',(430.,-160.,568.),(0.,283.,746.),l,62.)
    guide=camera('09   /   Pedestal',(469.,-471.,330.),(0.,0.,110.),l,61.)
    sc.camera=overview
    sc.render.resolution_x=1728;sc.render.resolution_y=1512
    sc.frame_set(int(frame(3500)))
    return [overview,motion,story,hero,close,change,optical,wrist,eye,guide],parts,a,items
def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else []
    proof='proof'in args;save=(not proof or 'write'in args)and 'stills'not in args;shots=set(args)-{'proof','write','stills'}
    sc=start();d=getdata('arm')
    cams,parts,a,items=build(sc,d,save)
    if save:
        watch={}
        for i,t in enumerate(d['wire_time']):
            if str(t) not in d['poses']:continue
            g={k:[w['pt'][i][x] for x in (0,len(w['pt'][i])//2,-1)]for k,w in d['wires'].items() if len(w['pt'])>1}
            watch[str(frame(t))]=g
        (OUT/'WireAudit.json').write_text(json.dumps(watch,separators=(',',':'))+'\n',encoding='utf8',newline='\n')
        write(sc,'A350-Station-Vision.blend')
    for ix,name,tick,aspect in [(0,'Station',3500,1.14),(1,'Cell',8640,1.5),(2,'Pickup',3495,1.11),
            (3,'Arm',3500,.92),(4,'Grip',3410,1.32),(5,'Dock',2076,1.3),(6,'Vacuum',8370,1.35),
            (7,'Dress',3500,1.15),(8,'Vision',0,1.38),(9,'Guide',3500,1.30)]:
        if shots and name not in shots:continue
        pose(sc,frame(tick))
        width=(890 if proof else 2100)
        render(sc,cams[ix],name,width,round(width/aspect/2)*2,12 if proof else 80,proof)
if __name__=='__main__':main()
