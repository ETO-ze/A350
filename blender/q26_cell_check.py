"""Native-file readback at full tick rate. Never modify the opened blend."""
from collections import Counter
import hashlib
from pathlib import Path
import csv,sys,tempfile,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import bpy,K,getdata
from arm_scene import pose,frame
from q26_cell_story import *
from q26_cell_scene import sha
from drive_readback import raw,rings,interpolate
from assist_scene import read as s48_meta,SRC


def chunk(points,n):
    p=np.arange(n)[:,None]/n
    q=1.-p
    b=np.stack((points[:-1,0],points[:-1,2],points[1:,1],points[1:,0]),axis=1)
    return np.vstack(((np.hstack([q**3,3.*q*q*p,3.*q*p*p,p**3])@b).reshape(-1,3),points[-1,0]))


def low(sc,src):
    dg=bpy.context.evaluated_depsgraph_get()
    objects={o['P0_id']:o for o in sc.objects if 'P0_id'in o}
    assert objects.keys()==RIG['runs'].keys()
    worst=radius=n=0
    for k,o in objects.items():
        p=chunk(src[k],6)
        cache={o.name:np.empty(30*(len(p)+2),np.float32)}
        assert len(o.data.splines[0].bezier_points)==len(src[k])
        u,M=raw(o,dg,cache)
        u=u.astype(np.float64)/K;M[:3,3]/=K
        c=u.mean(axis=1)
        delta=c@M[:3,:3].T+M[:3,3]-p
        worst=max(worst,float(np.max(np.linalg.norm(delta,axis=1))))
        radius=max(radius,float(np.max(abs(np.linalg.norm(u-c[:,None],axis=2)-RIG['runs'][k]['OD']*.5))))
        n+=len(c)
        assert worst<.004 and radius<.001,(k,worst,radius)
    return dict(rings=n,centre_mm=worst,radius_mm=radius)


def drives(sc):
    d=getdata('Drive')
    with np.load(CACHE.parent.parent/'Drive.npz')as data:v=dict(data)
    with np.load(CACHE.parent.parent/'Drive-Check.npz')as data:ref=dict(data)
    objects={o['line_id']:o for o in sc.objects if 'line_id'in o}
    assert d['leads'].keys()==objects.keys()and len(objects)==118
    assert len(bpy.data.shape_keys)==85 and not any(x.animation_data and x.animation_data.drivers for x in bpy.data.shape_keys)
    cache={o.name:np.empty(30*((v[k].shape[-3]-1)*5+3),np.float32)for k,o in objects.items()}
    dg=bpy.context.evaluated_depsgraph_get()
    metrics=dict(ticks=0,rings=0,paths=len(objects),keys=len(bpy.data.shape_keys),centre_mm=0.,radius_mm=0.)
    def check(t):
        for k,o in objects.items():
            l=d['leads'][k]
            u,M=raw(o,dg,cache)
            u=u.astype(np.float64)/K;M[:3,3]/=K
            c=u.mean(axis=1)
            p=rings(interpolate(v[k],v[l['bank']][t])if l['bank']else v[k])
            T=ref[d['frames'][k.split('/')[0]]][t]
            delta=c@M[:3,:3].T+M[:3,3]-(p@T[:3,:3].T+T[:3,3])
            diff=float(np.max(np.linalg.norm(delta,axis=1)))
            dr=float(np.max(abs(np.linalg.norm(u-c[:,None],axis=2)-l['d']*.5)))
            assert diff<.005 and dr<.001,(t,k,diff,dr)
            metrics['centre_mm']=max(metrics['centre_mm'],diff)
            metrics['radius_mm']=max(metrics['radius_mm'],dr)
            metrics['rings']+=len(c)
        metrics['ticks']+=1
    return check,metrics,ref


def audit(sc,quick):
    assert sc.frame_end==FRAME_COUNT and sc.render.fps==25
    assert sc.camera.name==HUB and len([o for o in sc.objects if 'fitting'in o])==37
    assert len([o for o in sc.objects if 'Q26_frame'in o])==122
    assert not any(o.get('harness_id')in ('ET','DSC','DSO')for o in sc.objects)
    assert len(bpy.data.images)==18 and all(im.packed_file for im in bpy.data.images)
    assert not bpy.data.libraries and not any(v.library for v in bpy.data.user_map())
    weak=Counter(v.library_weak_reference.filepath for v in bpy.data.user_map() if v.library_weak_reference)
    assert weak==Counter(bpy.utils.blend_paths(absolute=False,packed=False))
    assert not any(o.animation_data and o.animation_data.drivers for o in sc.objects)
    assert not any(o.get('ref')in ('T1-pilot','T2-pilot','T1-stand.01','T1-stand.03')for o in sc.objects)
    assert not {o.get('part')for o in sc.objects}&{'Q26P','Q26U','Q26S'}
    for f,h in RIG['sources'].items():assert sha(ROOT/f)==h,f
    with np.load(CACHE/'cell.npz')as file:src=dict(file)
    placed={o.get('ref'):o for o in sc.objects if 'ref'in o}
    fixed=low(sc,src)
    print('P0',fixed,'packed',len(bpy.data.images),flush=True)
    check,metrics,ref=drives(sc)
    jaw=np.asarray([x[3]for x in getdata('Q1C-Track')['animation']])
    q=src['q']
    assert len(q)==len(jaw)==10897
    frames={k:src['F'+k]for k in ('T1','T2','6','1','2')}
    frames['L22']=ref['L22'][:,:3,:]
    for k,sign in (('L',-1.),('R',1.)):
        T=frames['T1'].copy()
        T[:,:,3]+=T[:,:,0]*jaw[:,None]*sign
        frames[k]=T
    s=s48_meta()
    with np.load(SRC/'reference.npz')as f:helper=f['M']
    for i,n in enumerate(('1','2','L','U')):frames['assist'+n]=helper[:,i,:3]
    frames['0']=np.broadcast_to(np.eye(4)[:3],(len(q),3,4))
    refs={**RIG['actors'],**RIG['jaws'],**{k:dict(**d,group='0')for k,d in RIG['fixed'].items()}}
    for n in s['main']:
        r=s['items'][n]
        assert n not in refs
        refs[n]=dict(part=r['part'],group='assist'+r['frame'],T=r['T'])
    labels=list(refs)
    assert len(labels)==189
    for n,d in refs.items():
        assert placed[n]['part']==d['part'],n
        assert sum(o.get('ref')==n and o.get('part')==d['part']for o in sc.objects)==1,n
    seq=[placed[k]for k in refs]
    mats=np.array([r['T']for r in refs.values()])
    ids=list(frames)
    look=np.array([ids.index(r['group'])for r in refs.values()])
    stack=np.stack([frames[k]for k in ids],1)
    ticks=sorted({0,1,2901,3493,10896,7850,*[n[0]for n in CUTS]})if quick else range(len(q))
    worst=rot=aim=pos=off=0.
    rod=labels.index('GS-R')
    upper=labels.index('GS-B')
    camera=sc.camera
    for t in ticks:
        pose(sc,frame(t))
        M=np.array([np.array(o.matrix_world)[:3]for o in seq])
        M[:,:,3]/=K
        target=stack[t,look]@mats
        shift=np.linalg.norm(M[:,:,3]-target[:,:,3],axis=1)
        da=abs(M[:,:,:3]-target[:,:,:3]).max(axis=(1,2))
        v=M[upper,:,3]-M[rod,:,3]
        off=max(off,float(np.linalg.norm(v-np.linalg.norm(v)*M[rod,:,2])))
        worst=max(worst,float(shift.max()))
        rot=max(rot,float(da.max()))
        assert worst<.002 and rot<.00001 and off<.002,(t,labels[shift.argmax()],worst,labels[da.argmax()],rot,off)
        if t%4==0:
            check(t)
            j,name,p,a,l=camera_at(t,q,frames)
            point=np.array(camera.matrix_world.translation)/K
            axis=-np.array(camera.matrix_world)[:3,2]
            aim=max(aim,float(np.linalg.norm(a-point-np.linalg.norm(a-point)*axis)))
            pos=max(pos,float(np.linalg.norm(point-p)))
            assert aim<.012 and pos<.01 and abs(camera.data.lens-l)<.002,(t,aim,pos,camera.data.lens,l)
        if t%400==0:print('tick',t,worst,rot,off,aim,pos,metrics['centre_mm'],flush=True)
    print('readback',len(ticks),len(labels),metrics,flush=True)
    if quick:return
    assert metrics['ticks']==FRAME_COUNT
    report=dict(name=FILE.name,sha256=sha(FILE),station_sha256=RIG['station'],blender=bpy.app.version_string,
        loaded_alone=True,library_links=0,packed_images=len(bpy.data.images),autoexec=False,actors=len(sc.objects),
        fps=25,frames=FRAME_COUNT,cuts=len(CUTS),body_ticks=len(ticks),body_count=len(labels),placements=len(labels)*len(ticks),
        error_mm=worst,matrix_error=rot,axis_error_mm=off,cam_mm=pos,cam_aim_mm=aim,
        P0=fixed,Drive=metrics,scope='Isolated readback. 114 Q26 head parts + 10 jaw pieces + 8 low parts + 57 S48 bodies, at 100 Hz. 118 moving and fixed Drive lines checked on each 25 Hz picture. 22 new P0 paths at rest. Placement correspondence only. JST and M8 detail is illustrative. No control, force or collision inference from film.')
    (D/'Blender.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='A350-q26-cell-')as folder:
        p=Path(folder)/FILE.name
        shutil.copyfile(FILE,p)
        assert sha(p)==sha(FILE)
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
        audit(bpy.context.scene,'quick'in sys.argv)
        assert not (p.parent/'A350-Cabinet.blend').exists()
