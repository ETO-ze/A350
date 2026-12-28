"""Editable Blender 5 scene built from the eight released solids and K26 coupon."""
from pathlib import Path
import json, math, sys, hashlib
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import *

DIR = WORK / 'WG'
FOLDER = ROOT/'wiring/Wrist/Gauges'
BLEND = OUT/'A350-Wrist-Guides.blend'
IDS = ('AH3', 'AH4', 'AH5', 'AHLOCK', 'AHUNLOCK', 'EM', 'SL7', 'SL8')
# name, first frame, set, camera vector, presentation. Cuts between rigs are intentional.
SHOTS = (
    ('Wrist',      1, 'K26',  (.65, .31, 1.14), 'closed'),
    ('Eight',     51, 'ALL',  (.05,-.70, 1.42), 'set'),
    ('Open',     101, 'AH5',  (.45,-.75, .56), 'empty'),
    ('Lower',    136, 'AH5',  (1.12, .60, .66), 'down'),
    ('Seat08',   211, 'AH5',  (-.15,-.93,.72), 'detail'),
    ('Withdraw', 261, 'AH5',  (.60, .90, .83), 'up'),
    ('Lead',     320, 'EM',   (-.8,-.72,.58), 'down'),
    ('Long',     390, 'AH3',  (.91, .33, .76), 'line'),
    ('Return',   430, 'AH4',  (1.02, .37, .67), 'line'),
    ('Lock',     470, 'AHLOCK', (.94, .36,.75), 'line'),
    ('Unlock',   510, 'AHUNLOCK', (.81,.21,.70), 'line'),
    ('Inner',    550, 'SL7',  (.14,-.85,.52), 'line'),
    ('Outer',    590, 'SL8',  (-.12,-1.,.76), 'line'),
    ('Mouth',    630, 'K26',  (.94,-.35,.92), 'mouth'),
    ('End',      666, 'K26',  (-.52,-.14,1.25), 'closed'))
LAST = 700
SIZE = 1600, 900
DROPS = [(146,194,'AH5',68.,0.), (270,310,'AH5',0.,68.), (329,375,'EM',68.,0.)]
STILLS = {'Wrist':1,'Eight':51,'Open':101,'Seated':207,'Seat08':225,'Gauge':263,'Lead':386,
          'Long':402,'Return':441,'Lock':481,'Unlock':522,'Inner':562,'Outer':604,'Mouth':644,'End':695}
PRINT = {'AH3':'Long','AH4':'Return','AH5':'Seated','AHLOCK':'Lock','AHUNLOCK':'Unlock','EM':'Lead','SL7':'Inner','SL8':'Outer'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flow(t):
    return t*t*t*(10.+t*(-15.+6.*t))


def shot(frame):
    return next(u for u in reversed(SHOTS) if frame >= u[1])


def visible(tag, section, mode):
    if section == 'K26':
        return tag.startswith('K26/')
    if tag.startswith('K26/'):
        return False
    if section == 'ALL':
        return tag.startswith('WG') or tag in IDS
    if tag == 'WG%02d' % (IDS.index(section)+1):
        return True
    if tag == section:
        return mode != 'empty'
    return tag in ('in/'+section,'out/'+section) and mode in ('up','down')


def elevation(frame, key):
    for first, last, k, a, b in DROPS:
        if k != key:
            continue
        if first <= frame <= last:
            return a+(b-a)*flow((frame-first)/(last-first))
        if frame < first and a and frame >= shot(first)[1]:
            return a
        if frame > last and b and shot(frame)==shot(last):
            return b
    return 0.


def display_offsets(index):
    pos = {}
    for i, k in enumerate(IDS):
        bounds = np.array(index['parts']['WG%02d'%(i+1)]['bounds'])
        tx = (i%4-1.5)*168.
        ty = (0.5-i//4)*218.
        x,y,_ = bounds.mean(axis=0)
        pos[k] = (float(tx-x), float(ty-y), 0.)
    return pos


def colour(tag):
    if tag.startswith('in/'):
        return 'Ash'
    if tag.startswith('out/'):
        return 'WG / Plug'
    k = tag.split('/')[-1]
    k = k.removeprefix('P5-')
    if k in IDS:
        return 'WG / '+k
    if k in ('QSL7', 'QSL8'):
        return 'Rubber'
    if k in ('L26-1', 'L26-2', 'A61', 'Q61'):
        return 'Champagne'
    if k in ('K26','Q62'):
        return 'Ruby'
    if k in ('QS-LS7','QS-LS8') or 'Q63' in k or k == 'A62':
        return 'Ash'
    return 'Steel'


def key_for(tag):
    if tag.startswith('K26/'):
        return 'K26'
    if tag.startswith('WG'):
        return IDS[int(tag[-2:])-1]
    return tag.split('/')[-1]


def allpoints(vertices, index, offsets, key, mode):
    rows = []
    for tag in index['parts']:
        if not visible(tag, key, mode):
            continue
        pos = (0.,0.,2.5) if key=='K26' else offsets[key_for(tag)] if key=='ALL' else (0.,0.,0.)
        v = vertices[tag] + np.array(pos)
        rows.append(v)
        if mode in ('down','up') and not tag.startswith('WG'):
            rows.append(v + np.array([0.,0.,68.]))
    return np.concatenate(rows, axis=0)


def setup_camera(c, title, v, direction, margin, ratio, crop=None):
    # Fit projections of all vertices, including the two endpoint witnesses.
    D = Vector(direction).normalized()
    rot = D.to_track_quat('Z','Y')
    basis = np.asarray(rot.to_matrix())
    uv = v @ basis
    lo, hi = uv.min(axis=0), uv.max(axis=0)
    mid = .5*(lo + hi)
    span = max(hi[0]-lo[0],ratio*(hi[1]-lo[1]))*margin
    target = Vector(basis @ mid)
    if crop:
        target, span = Vector(crop[0]), crop[1]
    cam = camera('WG · '+title, target + D*max(510.,span*2.), target, c, orth=span)
    return cam, span


def assign_keys(ob, tag, offsets):
    k = key_for(tag)
    last = None
    for _,t,section,_,mode in SHOTS:
        hide = not visible(tag, section, mode)
        if hide != last:
            for param in ('hide_render','hide_viewport'):
                setattr(ob, param, hide)
                ob.keyframe_insert(data_path=param, frame=t)
            last = hide
    if k == 'K26':
        ob.location = V((0.,0.,2.5))
        return
    for t, layout in [(1,False),(51,True),(101,False)]:
        ob.location = V(offsets[k] if layout else (0.,0.,0.))
        for a in (0,1):
            ob.keyframe_insert(data_path='location', index=a, frame=t)
    if tag.startswith('WG'):
        return
    for name,t,section,d,mode in SHOTS:
        if section not in ('ALL',k):
            continue
        current = next((t2 for _,t2,*_ in SHOTS if t2>t), LAST+1)
        poses = list(range(t,current)) if mode in ('up','down') else [t,current-1]
        for frame in poses:
            ob.location.z = K*elevation(frame,k)
            ob.keyframe_insert(data_path='location', index=2, frame=frame)


def make():
    index = json.loads((DIR/'index.json').read_bytes())
    for path, code in index['sources'].items():
        assert sha(ROOT/path)==code
    target = start()
    target.name='A350  |  WG01—08'
    target['application']='F1 / Loose cable trial. Camera changes switch fixtures. Gray cylinders are envelope probes.'
    target['position']='X=u / Y=-v / Z=d-76. K26 is presented with a 2.5 mm table offset.'
    target['release']='K26 is an independent coupon. No joint travel, retention or safe operating range is implied.'
    target.frame_start = 1
    target.frame_end = LAST
    target.render.resolution_x, target.render.resolution_y = SIZE
    target.render.fps=25
    target.cycles.max_bounces=5
    target.cycles.samples=48
    c=coll('00  ·  Studio')
    camera_group=coll('01  ·  Views')
    decks={k:coll(f'{i+1:02d}  ·  WG{i+1:02d} / {k}') for i,k in enumerate(IDS)}
    decks['K26']=coll('09  ·  K26 / Closed coupon')
    material('WG / Fixture','971B2C',.35,.31,.25)
    material('WG / Mark','E1B659',.63,.28,.17)
    material('WG / Plug','526B76',.33,.41,.09)
    material('WG / Ground','E3E5E5',0.,.70,0.)
    for k,co in zip(IDS,('C79347','ECBE55','EAA226','198473','E85939','232939','566779','394B69')):
        material('WG / '+k,co,.09,.36,.22)
    deck=stage(target,c,-.018,2900.,'WG / Ground')
    softbox(c,(0.,0.,32.),450.,.78)
    offsets=display_offsets(index)
    vs={}
    cache=np.load(DIR/'geometry.npz')
    for tag, rec in index['parts'].items():
        number=rec['index']
        v=cache['v'+number]
        vs[tag]=v
        f=cache['f'+number]
        if tag.startswith('WG'):
            # Marks are integral to the print. Gold is an optional visual infill.
            h=v[f,2]
            idx=((h.min(axis=1)>=3.19)&(h.max(axis=1)<=4.01)&(h.max(axis=1)>3.21)).astype(int)
            mats=['WG / Fixture','WG / Mark']
        else:
            idx=None
            mats=[colour(tag)]
        name='WG  ·  '+tag
        m=mesh(name,(v*K).tolist(),f.tolist(),mats,idx.tolist() if idx is not None else None)
        ob=obj(name,m,decks[key_for(tag)])
        ob['WG_source']=tag
        ob['role']='clearance gauge' if tag.startswith(('in/','out/')) else 'reference lead' if tag in IDS else 'CAD'
        assign_keys(ob,tag,offsets)

    cams={}
    for i,(name,t,key,direction,mode) in enumerate(SHOTS):
        v=allpoints(vs,index,offsets,key,mode)
        end=SHOTS[i+1][1]-1 if i+1<len(SHOTS)else LAST
        crop=None
        if mode=='detail':
            crop=(index['gauges']['AH5']['support_centres'][7],47.)
        if mode=='mouth':
            crop=((11.,89.,23.5),82.)
        cam,span=setup_camera(camera_group,name,v,direction,1.21,SIZE[0]/SIZE[1],crop)
        cams[name]=cam
        mark=target.timeline_markers.new(name,frame=t)
        mark.camera=cam
        if mode in ('closed','detail','mouth','set'):
            for tick,factor in ((t,1.035),(end,.965)):
                cam.data.ortho_scale=K*span*factor
                cam.data.keyframe_insert(data_path='ortho_scale',frame=tick)
    # Unbound, matching viewpoints for the 8 printed station views.
    for k in IDS:
        v=allpoints(vs,index,offsets,k,'line')
        dr=((-1.11,.34,.77) if k=='EM' else (.28,-1.,.73) if k.startswith('SL') else (1.,.37,.84))
        setup_camera(camera_group,'Card '+k,v,dr,1.155,1.35)

    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for channel in strip.channelbags:
                    for curve in channel.fcurves:
                        for kf in curve.keyframe_points:
                            if curve.data_path.startswith('hide_') or (curve.data_path=='location' and curve.array_index!=2):
                                kf.interpolation='CONSTANT'
                            elif curve.data_path=='location':
                                kf.interpolation='LINEAR'
    target.frame_set(1)
    target.camera=cams['Wrist']
    write(target,BLEND.name)
    print('saved',BLEND,BLEND.stat().st_size,len(index['parts']),flush=True)


def pictures(keys, proof=False):
    bpy.ops.wm.open_mainfile(filepath=str(BLEND),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    use_device(s)
    s.render.threads_mode='FIXED';s.render.threads=5
    out=DIR/('proof' if proof else 'cards')
    out.mkdir(exist_ok=True)
    # Timeline markers and witness animation would otherwise reset the
    # card camera / witnesses when Cycles re-evaluates the saved frame.
    s.timeline_markers.clear()
    witnesses = [ob for ob in s.objects if ob.get('WG_source','').startswith(('in/','out/'))]
    for ob in witnesses:
        ob.animation_data_clear()
    for name in keys:
        if name in IDS:
            t=STILLS[PRINT[name]]
            s.frame_set(t)
            for ob in witnesses:
                ob.hide_render=ob.hide_viewport=True
            s.camera=bpy.data.objects['WG · Card '+name]
            W,H=1350,1000
        else:
            t=STILLS[name]
            s.frame_set(t)
            for ob in witnesses:
                key=ob['WG_source']
                ob.hide_render=ob.hide_viewport=not visible(key,shot(t)[2],shot(t)[4])
                ob.location=V((0.,0.,elevation(t,key_for(key))))
            s.camera=bpy.data.objects['WG · '+shot(t)[0]]
            W,H=1920,1080
        s.render.resolution_x=W//2 if proof else W
        s.render.resolution_y=H//2 if proof else H
        s.cycles.samples=6 if proof else 40
        s.render.filepath=str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)
        print('finished',name,flush=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if not args or 'make' in args:
        make()
    if 'proof' in args:
        pictures(args[args.index('proof')+1:],True)
    if 'pictures' in args:
        pictures(args[args.index('pictures')+1:],False)
