"""Assemble the full cell on a private in-memory copy, retaining actuated jaws.

The only native file written is A350-Q26-Cell.blend. Run Blender in a
fresh process in background mode with autoexec disabled.
"""
import sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from q26_cell_story import *
from q26_scene import (KIT,LOC,appearance,stratify,contact,et_m8,add_labels)
from drive_scene import poles
from arm_scene import pose,frame


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def prior(sc):
    switch=json.loads((D/'Switch.json').read_bytes())
    kill=set(switch['exclude']['Arm']+['T1-stand.01_SH5-16','T1-stand.03_SH5-16'])
    arm=[o for o in sc.objects if o.get('ref','')+'_'+o.get('part','')in kill]
    assert len(arm)==len(kill)==61,kill-set(o['ref']+'_'+o['part']for o in arm)
    tails=[o for o in sc.objects if o.get('harness_id','')in switch['exclude']['Dress']]
    assert len(tails)==3
    for ob in arm+tails:
        for kid in list(ob.children):
            assert kid.type=='FONT',kid.name
            bpy.data.objects.remove(kid,do_unlink=True)
        bpy.data.objects.remove(ob,do_unlink=True)
    for c in list(bpy.data.collections):
        if c.name.startswith(('08   |   Tool 01','09   |   Tool 02'))and len(c.all_objects)==0:
            bpy.data.collections.remove(c,do_unlink=True)
    for name in ('Bench / A350','Stand serial'):
        sc.objects[name].data.body='A350   /   Q26'
    # Mark the left dock at the rail, outside the routed trunk.
    sc.objects['Dock / 0'].location=V((-267.,-141.5,.036))
    sc.objects['Dock / 1'].location=V((267.,-141.5,.036))


def trunk(sc):
    old={o['P0_id']:o for o in sc.objects if 'P0_id'in o}
    assert old.keys()==RIG['runs'].keys()
    with np.load(CACHE/'cell.npz')as src:
        for k,o in old.items():
            t=RIG['runs'][k]
            p=src[k]
            q=o.data
            assert o.parent.name=='A350   |   Datum'and len(q.splines)==1
            p0=q.splines[0].points
            for j in (0,-1):
                assert np.linalg.norm(p[j,0]-np.array(p0[j].co[:3])/K)<.001,(k,j,p[j,0],p0[j].co[:3])
            q.splines.clear()
            q.dimensions='3D'
            q.bevel_mode='ROUND'
            q.resolution_u=6
            q.bevel_resolution=3
            q.bevel_depth=K*t['OD']*.5
            q.use_fill_caps=True
            q.twist_mode='MINIMUM'
            a=q.splines.new('BEZIER')
            pts=a.bezier_points
            pts.add(len(p)-1)
            for v in pts:v.handle_left_type=v.handle_right_type='FREE'
            poles(pts,p)
            a.use_smooth=True
            o.name='Low   /   '+k
            q.name='Q26-P0   /   '+k
            o['cold_mm']=t['mm']
            o['P0_step_id']='P0-C01-A'if k=='C01'else k
            o['P0_mount']='Low   /   W01'
            o['shape']='Full Hermite spine. Plus original 90 degree feed in 8 Bezier spans.'
    next(i for i in bpy.data.collections if i.name.startswith('18B ')).name='18B  |   P0   /   22 routed lines'


def support(sc,top):
    m=coll('Q26   /   P0   •   Fixed',top)
    body={}
    with np.load(CACHE/'cell.npz')as src:
        for k,r in RIG['fixed'].items():
            p=r['part']
            if p not in body:
                body[p]=mesh(p,(src['v'+p]*K).tolist(),src['f'+p].tolist(),[r['finish']])
            o=obj('P0  |  '+k,body[p],m,sc.objects['A350   |   Datum'])
            o.matrix_basis=mat4(r['T'])
            o['ref']=k
            o['part']=p
            o['Q26_frame']='0'
            o['description']=r['desc']
            o['mass_g']=r['mass']
            rounds(o,.09 if p.startswith('Q26')else .04,2)
    marks=text('Q26   |   P0','P0',(0.,0.,34.52),7.5,'Ivory',m,next(o for o in m.objects if o['ref']=='Q26M'))
    marks.visible_shadow=False


def live(sc,top):
    groups={}
    library={}
    labels=coll('Q26   /   Surface graphics',top)
    moving={'T1':sc.objects['T1   |   Gripper'],'T2':sc.objects['T2   |   Vacuum']}
    with np.load(LOC/'mesh.npz')as src:
        for k,m in RIG['actors'].items():
            g=m['group']
            p=m['part']
            row=KIT['frames'][g]['actors'][k]
            section=row['kind']
            if k.startswith(('YJ','YP','YT','DS','ET','Q26F')):section='YT1'
            if (g,section)not in groups:
                groups[g,section]=coll(g+'   |   Q26   /   '+section,top)
            zone=groups[g,section]
            ref=KIT['library'][p]
            if k.startswith(('YJ','YP')):o=contact(k,k[-1],zone)
            elif k=='T1-M8-tail':o=et_m8(zone)
            else:
                if p not in library:
                    v=src['v'+ref['key']].astype(float)
                    f=src['f'+ref['key']]
                    mesh0=mesh('Q26  |  '+p,(v*K).tolist(),f.tolist(),[appearance(p,ref['mat'])])
                    if p=='YT1':stratify(mesh0,v)
                    library[p]=mesh0
                o=obj(k,library[p],zone)
                if not k.startswith(('ET','DS','AT'))and p not in ('Q26K','Q26H','YT1'):
                    rounds(o,.036 if p.startswith(('SH','M9'))else (.09 if p.startswith('Q26')else .10),2)
            o.name='Q26  |  '+k
            o.parent=moving[g]
            o.matrix_basis=mat4(m['T'])
            o['ref']=k
            o['part']=p
            o['Q26_frame']=g
            o['mass_g']=ref['mass']
            o['description']=ref['desc']
            o['stock']=ref['supply']
            o['process']=ref['method']
            o['details']='Illustrative connectors only'if k.startswith(('YJ','YP'))or k=='T1-M8-tail'else'CAD mesh'
            add_labels(k,row,o,labels)


def build():
    assert bpy.app.background and PRIMARY!=FILE
    for name,value in {**RIG['sources'],**KIT['sources']}.items():
        assert sha(ROOT/name)==value,name
    bpy.ops.wm.open_mainfile(filepath=str(PRIMARY),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert sc.frame_end==FRAME_COUNT
    prior(sc)
    trunk(sc)
    top=coll('A350    /    Q26   •   End effectors')
    support(sc,top)
    live(sc,top)
    kit=coll('95   |   Q26   /   Scenes')
    for name,(eye,target,lens,f)in CARDS.items():
        c=camera('Q26   /   '+name,eye,target,kit,lens)
        c['frame']=f
        c.data.passepartout_alpha=1.
    sc.camera=build_camera(sc,kit)
    sc.name='A350   /   Q26   •   S48   •   C6'
    sc['revision']='Q26   |   T1 + T2   /   Low P0   /   S48   /   W01E'
    sc['reference']='Full studio cycle. S48 concept. M01 axis only. Both T13 shims .35. Dock path, finger stroke, suction and tool engagement are simulation-only. Q26P service rest is absent.'
    sc['Q26_files']='mechanical/Interface/Q26/README.md   |   hardware/YT1/README.md'
    sc['Q26_STEP']=RIG['station']
    sc['Q26_harness']='22 fixed through P0 including C01-A, 85 native mobile curves. 14 cores at three JST PA branches. Connector details illustrative.'
    sc['Q26_cameras']='Programme active. Optional overview Q26Cell, wrist Q26Carry, low clamp Q26Low, cabinet Q26Cabinet. Key poses listed on the cameras.'
    sc.render.filepath='//renders/Cell-'
    sc.render.resolution_x,sc.render.resolution_y=WIDTH,HEIGHT
    sc.render.resolution_percentage=100
    sc.render.use_motion_blur=False
    sc.frame_set(880)
    assert not any(o.library for o in sc.objects)
    assert len(bpy.data.shape_keys)==85 and sum('line_id'in o for o in sc.objects)==118
    assert sum('Q26_frame'in o for o in sc.objects)==122
    # Images already packed. Never ask pack_all to read old packed
    # S2 or FIO virtual file paths, which are deliberately absent.
    assert len(bpy.data.images)==18 and all(im.packed_file for im in bpy.data.images)
    for im in bpy.data.images:
        src=Path(im.filepath)
        if src.parent.name=='YT1':
            im.filepath='//textures/YT1/'+src.name
            for pack in im.packed_files:pack.filepath=im.filepath
    view(sc)
    sc.cycles.device='CPU'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True,relative_remap=True)
    assert sha(PRIMARY)==RIG['sources']['blender/'+PRIMARY.name]
    print('saved',FILE,len(sc.objects),len(CUTS),flush=True)


def stills(mode,args):
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    use_device(sc)
    proof=mode=='proof'
    folder=CACHE/mode
    folder.mkdir(exist_ok=True,parents=True)
    sc.render.threads_mode='FIXED'
    sc.render.threads=4
    sc.render.use_persistent_data=True
    sc.render.resolution_x,sc.render.resolution_y=(768,432)if proof else(2304,1296)
    sc.cycles.samples=6 if proof else 60
    for n in args or CARDS:
        if n.isdigit():
            f=int(n)
            key=HUB
        else:
            f=CARDS[n][-1]
            key='Q26   /   '+n
        sc.frame_set(f)
        sc.camera=sc.objects[key]
        sc.render.filepath=str(folder/(n+'.png'))
        bpy.ops.render.render(write_still=True)
        print(n,f,flush=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if 'build'in args:build()
    for k in ('proof','cards'):
        if k in args:stills(k,args[args.index(k)+1:])
