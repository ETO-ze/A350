"""S48 integrated. The whole Drive animation plus two gas spring pivots.

Run in Blender 5 in the background with autoexec disabled. A pair of locked
tracking constraints share no targets with each other. The opposing centres
remain on the rigid links, independent of the telescope's motion.
"""
import sys,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from arm_scene import frame,pose

SRC=WORK/'S48'
NAME=OUT/'A350-S48.blend'
SHOTS={
    'S48Hero':((1445.,-674.,752.),(0.,85.,248.),59.,1.56,3493),
    'S48Window':((639.,-222.,439.),(39.,15.,227.),78.,1.09,3650),
    'S48Side':((739.,39.,361.),(38.,17.,226.),82.,1.12,9202),
    'S48Detail':((339.,30.,319.),(64.,12.,292.),85.,1.43,641)}


def read():
    d=json.loads((SRC/'parts.json').read_bytes())
    for k,v in d['source'].items():
        assert hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v,k
    return d


def assets(d,refs):
    items={}
    with np.load(SRC/'meshes.npz')as data:
        pc=material('PC clear','ebf4fe',0.,.023,.15)
        ps=pc.node_tree.nodes.get('Principled BSDF')
        ps.inputs['Transmission Weight'].default_value=1.
        ps.inputs['IOR'].default_value=1.58
        pc.diffuse_color=(*pc.diffuse_color[:3],.18)
        for code,r in d['assets'].items():
            if not any(d['items'][ref]['part']==code for ref in refs):continue
            i=r['key']
            v=data['v'+i]*K
            f=data['f'+i]
            m=mesh('S48   /   '+code,v.tolist(),f.tolist(),[pc if code=='S48-V'else r['finish']])
            items[code]=m
    return items


def datum(d,rig,kit,label=''):
    ends={}
    for name,mount,destination in (('L','1','lower'),('U','2','upper')):
        x=pivot(label+'Fixed   /   '+name,kit,rig[mount])
        x.location=V(d[destination])
        x.empty_display_size=.045
        ends[name]=x
    for name,opp,track in [('L','U','TRACK_Z'),('U','L','TRACK_NEGATIVE_Z')]:
        x=pivot(label+'Swing   /   '+name,kit,ends[name])
        control=x.constraints.new('LOCKED_TRACK')
        control.name='S48   |   axially free'
        control.target=ends[opp]
        control.track_axis=track
        control.lock_axis='LOCK_X'
        rig[name]=x
    return ends


def install(d,keys,kit,rig,label=''):
    groups={}
    store=assets(d,keys)
    obs={}
    for key in keys:
        row=d['items'][key]
        code=row['part']
        meta=d['assets'][code]
        f=row['frame']
        if f not in groups:
            group={'L':'Rod   /   lower','U':'Cylinder   /   upper','0':'Mounts',
                   '1':'Pedestal','2':'Upper arm','3':'Elbow'}[f]
            groups[f]=coll(label+f+'   /   '+group,kit)
        o=obj(label+key+'  ·  '+meta['title'],store[code],groups[f],rig[f])
        o.matrix_basis=mat4(row['T'])
        o['ref']=key
        o['part']=code
        o['S48_frame']=f
        for k in ('title','material','g','process'):
            o[k]=meta[k]
        if code!='W01E':
            r=.04 if code.startswith('SH')else .065
            if code in ('A11B','A21B','S48-F','K12B'):r=.22
            if code in ('S48-G','S48-V'):r=0.
            rounds(o,r,2)
        obs[key]=o
    return obs


def printing(kit,obs):
    # Optional removable surface prints. No geometry removed from CAD.
    marks=[]
    for val,u,v,h,mat in [('A 3 5 0',-19.,-18.3,9.5,'PaleGold'),
                           ('S 4 8     /     J 2',-19.,-25.,3.8,'Ivory')]:
        name='Printed   /   '+val
        o=text(name,val,(u,v,6.04),h,mat,kit,obs['S48-F'])
        o.visible_shadow=False
        marks.append(o)
    return marks


def integrated():
    d=read()
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'A350-Drive.blend'),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert len(bpy.data.shape_keys)==85 and not any(o.library for o in sc.objects)
    rig={'1':sc.objects['J1   |   Pedestal'],'2':sc.objects['J2   |   Shoulder']}
    old=[o for o in sc.objects if o.get('ref')in d['replace']]
    assert len(old)==4,[o.name for o in old]
    for t in old:
        for child in list(t.children):
            print('old child',child.name,flush=True)
            assert child.type=='FONT'
            bpy.data.objects.remove(child,do_unlink=True)
        bpy.data.objects.remove(t,do_unlink=True)
    kit=coll('24   |   S48     /     shoulder')
    anchors=datum(d,rig,kit,'S48   /   ')
    obs=install(d,d['main'],kit,rig)
    printing(kit,obs)
    sc.name='A350   /   S48   /   Drive'
    sc['revision']='S48   •   C6   •   W01E   •   4 replacements   •   53 extra bodies'
    sc['S48']='Original Drive timing. Both ends mounted on +X, rod low. Optional assembly under evaluation. Not a safety guard or brake.'
    sc['S48_reference']='Nominal end envelopes. 39.5 and 90.5 mechanical stops, for fit study only. CP, HP, M01 and lifting restrictions remain.'
    sc['S48_files']='mechanical/Assist/README.md'
    rig['2']['S48_low_deg']=39.5
    rig['2']['S48_high_deg']=90.5
    kit=coll('94   |   S48     /     lenses')
    shots={}
    for name,(eye,at,lens,ratio,tick)in SHOTS.items():
        cam=camera('S48   /   '+name,eye,at,kit,lens)
        cam.parent=rig['1']
        shots[name]=cam
    sc.render.filepath='//renders/S48-'
    sc.frame_set(874)
    sc.camera=shots['S48Hero']
    sc.render.resolution_x=1968
    sc.render.resolution_y=1200
    verify(sc,d,[0,641,1150,3430,3493,4588,6605,8803,9202,10400,10896])
    sc.frame_set(874)
    return sc,shots


def verify(sc,d,ticks):
    m=np.load(SRC/'reference.npz')['M']
    obs={o['ref']:o for o in sc.objects if o.get('ref')in d['main']}
    assert set(obs)==set(d['main']) and not set(d['replace'])&{o.get('ref')for o in sc.objects}
    assert sc.frame_end==2725 and sum('line_id'in o for o in sc.objects)==118
    keys=list(obs)
    seq=[obs[k]for k in keys]
    ix=[('1','2','L','U').index(d['items'][k]['frame'])for k in keys]
    local=np.array([d['items'][k]['T']for k in keys])
    upper=keys.index('GS-B')
    rod=keys.index('GS-R')
    mx=0.
    rot=0.
    coax=0.
    low=1.e4
    high=0.
    for j,t in enumerate(ticks):
        pose(sc,frame(t))
        mat=np.array([np.array(o.matrix_world)for o in seq])
        mat[:,:3,3]/=K
        target=m[t,ix]@local
        dp=np.linalg.norm(mat[:,:3,3]-target[:,:3,3],axis=1)
        dr=np.max(abs(mat[:,:3,:3]-target[:,:3,:3]))
        dV=mat[upper,:3,3]-mat[rod,:3,3]
        span=np.linalg.norm(dV)
        off=np.linalg.norm(dV-span*mat[rod,:3,2])
        mx=max(mx,float(dp.max()))
        rot=max(rot,float(dr))
        coax=max(coax,float(off))
        low=min(low,float(span))
        high=max(high,float(span))
        if j%500==0:print('evaluated',t,mx,rot,coax,low,high,flush=True)
        assert mx<.002 and rot<.00001 and coax<.002,(t,keys[dp.argmax()],mx,rot,coax,mat[rod],target[rod])
    return dict(ticks=len(ticks),bodies=len(seq),poses=len(seq)*len(ticks),max_position_mm=mx,
                matrix_error=rot,max_coaxial_error_mm=coax,min_length_mm=low,max_length_mm=high)


def main():
    args=set(sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else [])
    if 'verify'in args:
        d=read()
        import tempfile,shutil
        isolated=tempfile.TemporaryDirectory(prefix='s48-verify-')
        single=Path(isolated.name)/NAME.name
        shutil.copyfile(NAME,single)
        bpy.ops.wm.open_mainfile(filepath=str(single),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        assert not any(o.library for o in sc.objects)
        # Previously appended Cabinet data keep Blender's weak provenance.
        # Verify the reference list against those IDs in an isolated folder.
        from collections import Counter
        refs=Counter(bpy.utils.blend_paths(absolute=False,packed=False))
        weak=Counter(o.library_weak_reference.filepath for o in bpy.data.user_map() if o.library_weak_reference)
        print('provenance',weak,refs,flush=True)
        assert not bpy.data.libraries and not any(o.library for o in bpy.data.user_map())
        assert all(i.packed_file for i in bpy.data.images)
        assert weak==refs and not (single.parent/'A350-Cabinet.blend').exists()
        assert len(bpy.data.shape_keys)==85 and len([o for o in sc.objects if 'fitting' in o])==37
        log=verify(sc,d,range(0,10897,1 if 'all'in args else 4))
        log.update(file=NAME.name,sha256=hashlib.sha256(NAME.read_bytes()).hexdigest(),blender=bpy.app.version_string,
            objects=len(sc.objects),shape_keys=85,cables=118,frames=2725,fps=25,autoexec=False,isolated=True,weak_provenance=sum(weak.values()),linked_ids=0,
            scope='Re-opened native scene. Evaluated S48 transforms and coaxiality, all station motions inherited. Not a physical validation.')
        isolated.cleanup()
        print(log,flush=True)
        (ROOT/'mechanical/Assist/Blender.json').write_text(json.dumps(log,indent=2)+'\n',encoding='utf8',newline='\n')
        return
    sc,shots=integrated()
    if 'write'in args:
        view(sc)
        sc.cycles.device='CPU'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(NAME),compress=True,relative_remap=True)
    if 'skip'in args:return
    proof='proof'in args
    for k,cam in shots.items():
        if args&shots.keys() and k not in args:continue
        pose(sc,frame(SHOTS[k][-1]))
        w=780 if proof else 2232
        render(sc,cam,k,w,round(w/SHOTS[k][-2]/2)*2,10 if proof else 72,proof)


if __name__=='__main__':main()
