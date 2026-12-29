"""Independent checks on the serialised scene before rendering. No hardware IO."""
from pathlib import Path
import csv,sys,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from io12_story import *
sys.path.insert(0,str(ROOT))
from a350.transport import report as decode
from bpy_extras.object_utils import world_to_camera_view
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def optics(sc,leds,keys):
    # Check the actual visible triangles of the lens and plunger together with
    # the camera caption. Ray from the animated lens to the centre of each part.
    out={}
    for i in range(1,13):
        t=FIRST+17+30*(i-1)
        sc.frame_set(t)
        cam=sc.camera
        deps=bpy.context.evaluated_depsgraph_get()
        objects=[keys[i],leds[('FIO'if i<9 else'IO12',i+8)][0]]
        for ob in objects:
            high=max(v.co.z for v in ob.data.vertices)
            p=ob.matrix_world@Vector((0,0,high-.04*K))
            u=world_to_camera_view(sc,cam,p)
            assert .025<u.x<.974 and .025<u.y<.975 and u.z>0 and (u.x<.796 or u.y<.56), (i,ob.name,u)
            seen=sc.ray_cast(deps,cam.location,p-cam.location,distance=(p-cam.location).length+.2*K)
            assert seen[0]and seen[4]==ob,(i,ob.name,seen[4],list(u))
            out[ob['tag']]=[t,round(u.x*SIZE[0]),round((1-u.y)*SIZE[1])]
    print('optical targets',len(out),flush=True)
    return out

def validate(report=False):
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert (sc.frame_start,sc.frame_end,sc.render.fps)==(1,LAST,25)
    assert (sc.render.resolution_x,sc.render.resolution_y)==SIZE
    markers=sorted([(m.frame,m.name,m.camera.name)for m in sc.timeline_markers])
    assert markers==[(s[1],s[0],'IO12 | '+s[0])for s in SHOTS]
    assert not list(bpy.data.libraries)
    textures=[i for i in bpy.data.images if i.source=='FILE' and i.type!='RENDER_RESULT']
    assert len(textures)==19 and all(im.packed_file and im.packed_file.size>250 for im in textures),[i.name for i in textures]
    code=digest(FILE)
    p=json.loads((LOC/'scene.json').read_bytes())
    for n,h in p['source'].items():assert digest(ROOT/n)==h,n
    raw=(SOURCE.parent/'Documents/Virtual.j7').read_bytes()
    rec=[decode(raw[i:i+72])for i in range(0,len(raw),72)]
    assert len(rec)==375 and [[r.fio,r.di,r.tick]for r in rec]==p['frames']
    boards={o['card']:o for o in sc.objects if 'card'in o}
    items=[o for o in sc.objects if 'tag'in o]
    pcs={o['tag']:o for o in items}
    assert len(items)==len(pcs)==187+631+297+12,(len(pcs),len(items))
    for n,r in p['meshes'].items():
        m=pcs[n].data
        assert len(m.vertices)==r['n'] and len(m.polygons)==r['t']
    tips={};coords={}
    for name,rows in p['boards'].items():
        for r in rows:
            k=name+'-'+r['Designator']
            ob=pcs[k]
            assert ob.parent==boards[name] and ob['role']==r['Process'],k
            for field in ('Designator','MPN','Layer','LCSC','Footprint','Assembly_hint','Pad1_net','Process'):
                assert ob[field]==r.get(field,''),(k,field,ob[field],r.get(field,''))
            for pin,x,y,d,h,net in r['leads']:
                v=pcs[name+'-'+pin]
                assert v['net']==net and v.parent==boards[name]and np.max(abs(np.array(v.location)/K-[x,y,0]))<1.e-4
                tips[name+'-'+pin]=net
            if k.startswith('IO12-S'):
                coords[int(r['Designator'][1:])]=[float(r['Body_center_X_mm']),float(r['Body_center_Y_mm']),4.785]
    assert len(tips)==297
    caps={o['key']:o for o in items if 'key'in o}
    meters=[o for o in sc.objects if 'cue'in o]
    lights={}
    for ob in items:
        if 'lamp'in ob:
            m,=[e for e in ob.data.materials if e.name.startswith('A350 | Lens ')]
            lights[ob['board'],ob['lamp']]=ob,m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    assert len(lights)==28 and len(caps)==12
    sight=optics(sc,lights,caps)
    high=angle=0.
    timeline=[];distinct=0
    cache={}
    for t,ref,shot,q,d in frames(p['frames']):
        sc.frame_set(t)
        assert sc.camera.name=='IO12 | '+shot[0],(t,sc.camera.name)
        for n,h in boards.items():
            m=np.array(h.matrix_world)
            planned=np.array(p['datum'][n])
            disp=drop(n,t)
            target=planned[:3,3]+np.array((0,0,disp) if n=='IO12'else(0,-disp,0))
            high=max(high,float(np.max(abs(m[:3,3]/K-target))))
            angle=max(angle,float(np.max(abs(m[:3,:3]-planned[:3,:3]))))
        pressed=[]
        for n,o in caps.items():
            error=np.array(o.location)/K-coords[n]-[0,0,press(n,t)]
            high=max(high,float(np.max(abs(error))))
            if o.location.z/K<4.305:pressed.append(n)
        assert high<.0002 and angle<2e-6,(t,high,angle)
        assert pressed==([q]if q>0 else[]),(t,q,pressed)
        status=[]
        if q>=0:
            data=rec[t-FIRST]
            expected=0 if not q else 1<<(q-1)
            assert data.fio|(data.di<<8)==expected and data.tick==4*(t-FIRST+1)
            status=[data.tick,f'{data.fio:02X}',f'{data.di:02X}',q]
        else:status=['','','','']
        view=[]
        for o in meters:
            on=o.parent==sc.camera and o['cue']in (-1,q)
            assert o.hide_render==o.hide_viewport and on!=o.hide_render,(t,o.name)
            if on and o.type=='FONT':view.append(o.data.body)
        assert sorted(view)==(sorted(['SIM   /   J7',*legend(q)])if q>=0 else []),(t,view)
        shining=[]
        for (b,i),(o,v) in lights.items():
            assert (v.default_value>1.)==lit(b,i,q),(t,b,i,v.default_value)
            if v.default_value>1.:shining.append(o['tag'])
        assert len(shining)==(0 if q<0 else 12+(0 if not q else 1 if q<9 else 2)),(t,shining)
        mark=(shot[0],t-shot[1]>=37)
        if mark not in cache:
            cache[mark]=[visible(o['tag'],o['stage'],o['board'],o['role'],t)for o in items]
        shown=cache[mark]
        for ob,a in zip(items,shown):
            assert ob.hide_render==ob.hide_viewport and a!=ob.hide_render,(t,ob.name)
        distinct+=int(ref==t)
        timeline.append([t,(t-1)/25,SHOTS.index(shot)+1,shot[0],shot[2],sum(shown),*d,*status,len(shining),ref])
        if t%200==0:print('checked',t,high,flush=True)
    assert distinct==150
    meta=dict(sha256=code,sources=p['source'],frames=LAST,shots=len(SHOTS),fps=25,seconds=LAST/25,
              distinct_renders=distinct,physical_objects=len(pcs),boards=3,packages=631,tail_pins=len(tips),
              leds=len(lights),keys=len(caps),rx_samples=len(rec),textures=len(textures),
              per_frame_visibility_checks=len(items)*LAST,per_frame_lamps=len(lights)*LAST,
              placement_error_mm=high,rotation_element_error=angle,optical_rays=sight,
              note='Camera ray picks, frame/FIO/DI overlay and lamps use the virtual read-only UART capture.')
    path=SOURCE/'Blender.json'
    if report:path.write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8',newline='\n')
    else:assert json.loads(path.read_bytes())==meta
    print('checked',LAST,distinct,high,flush=True)
    seq=LOC/code[:12]
    seq.mkdir(parents=True,exist_ok=True)
    with (seq/'frames.csv').open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([['frame','time','shot','camera','stage','visible','S2_mm','FIO_mm',
                'IO12_mm','tick','FIO','DI','key','leds','image_frame'],*timeline])
    return sc,seq,timeline

def run(args):
    sc,seq,rows=validate('report'in args)
    if 'render'not in args:
        return
    use_device(sc)
    sc.cycles.samples=26
    sc.cycles.max_bounces=5
    sc.render.threads_mode='FIXED'
    sc.render.threads=6
    for row in rows:
        f=row[0]
        if f!=row[-1]:
            continue
        p=seq/f'{f:04d}.png'
        if p.is_file()and p.stat().st_size>40000 and p.read_bytes().endswith(b'IEND\xaeB\x60\x82'):
            continue
        sc.frame_set(f)
        sc.render.filepath=str(p)
        bpy.ops.render.render(write_still=True)
        print('frame',f,row[3],flush=True)


if __name__=='__main__':
    run(sys.argv[sys.argv.index('--')+1:])
