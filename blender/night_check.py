"""Check the standalone film against the signed-offline Q26 motion samples.

Read each fcurve at every native frame in both scenes. Check the evaluated
transforms of the 189 revised bodies, focus, optical axis and lens against
the source tables, including the static hold and both sides of hard cuts.
"""
from pathlib import Path
import sys,tempfile,shutil
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from night_story import *
from core import bpy,K
from night_build import packed_keys
from q26_cell_story import CUTS,camera_at,shot
from night_rig import motion
META,ARRAYS=motion()
RIG=META['rig']


def read_motion(sc,at,verify=None):
    names={}
    for bank,tag in ((bpy.data.shape_keys,'key'),(bpy.data.objects,'obj')):
        for ob in bank:
            if ob==sc.camera or getattr(ob,'type',None)=='CAMERA':continue
            a=ob.animation_data
            if not a or not a.action:continue
            assert not a.drivers and not a.nla_tracks
            for fc in packed_keys(a):
                ident=tag,ob.name,fc.data_path,fc.array_index
                assert ident not in names and not fc.modifiers and not fc.mute
                arr=np.fromiter(map(fc.evaluate,at),dtype=np.float32,count=len(at))
                if verify is None:names[ident]=arr
                else:
                    peak=float(np.max(np.abs(verify[ident]-arr)))
                    assert peak<.000004,(ident,peak)
                    names[ident]=peak
    assert len(names)==3388,len(names)
    if verify is None:return names
    assert verify.keys()==names.keys()
    return max(names.values())


def programme(sc,full,n,ticks):
    # STEP-relative frame matrices for Q26, P0 low bracket, S48 and T1 jaws.
    q=ARRAYS['q']
    frames={k:ARRAYS['F'+k]for k in ('T1','T2','6','1','2')}
    frames['L22']=ARRAYS['L22'][:,:3,:]
    jaw=ARRAYS['jaw']
    assert len(jaw)==len(q)==10897
    for k,s in (('L',-1.),('R',1.)):
        T=frames['T1'].copy()
        T[:,:,3]+=T[:,:,0]*jaw[:,None]*s
        frames[k]=T
    helper=ARRAYS['M']
    for j,k in enumerate(('1','2','L','U')):frames['assist'+k]=helper[:,j,:3]
    frames['0']=np.broadcast_to(np.eye(4)[:3],(len(q),3,4))
    refs={**RIG['actors'],**RIG['jaws'],**{k:dict(**d,group='0')for k,d in RIG['fixed'].items()}}
    s=META['assist']
    for name in s['main']:
        r=s['items'][name]
        assert name not in refs
        refs[name]=dict(part=r['part'],group='assist'+r['frame'],T=r['T'])
    placed={o['ref']:o for o in sc.objects if 'ref'in o}
    loc=[placed[k]for k in refs]
    assert len(refs)==189 and all(o['part']==refs[o['ref']]['part']for o in loc)
    tags=list(frames)
    dims=np.asarray([r['T']for r in refs.values()])
    where=np.asarray([tags.index(r['group'])for r in refs.values()])
    stack=np.stack(list(frames.values()),axis=1)
    rows=track()
    pic=[]
    ex=rot=aim=cam=focus=f_error=0.
    obj=sc.camera
    assert obj.data.dof.use_dof and len(ticks)==n
    for f,t in enumerate(ticks,1):
        sc.frame_set(f)
        actual=np.array([np.array(o.matrix_world)[:3]for o in loc])
        actual[:,:,3]/=K
        expected=stack[t,where]@dims
        ex=max(ex,float(np.max(np.linalg.norm(actual[:,:,3]-expected[:,:,3],axis=1))))
        rot=max(rot,float(np.max(np.abs(actual[:,:,:3]-expected[:,:,:3]))))
        assert ex<.002 and rot<.00001,(f,t,ex,rot)
        if full:
            j,label,p,a,l=camera_at(t,q,frames)
            depth=np.linalg.norm(a-p)
            fst=max(.46,min(1.9,543./depth))
        else:
            j,label,_,_=take(f)
            p,a,l,fst,depth=view(f,rows)
        loc3=np.array(obj.matrix_world.translation)/K
        axis=-np.asarray(obj.matrix_world)[:3,2]
        cam=max(cam,float(np.linalg.norm(p-loc3)))
        aim=max(aim,float(np.linalg.norm(a-loc3-np.linalg.norm(a-loc3)*axis)))
        focus=max(focus,abs(float(depth)-obj.data.dof.focus_distance/K))
        f_error=max(f_error,abs(float(fst)-obj.data.dof.aperture_fstop))
        assert cam<.01 and aim<.012 and focus<.01 and f_error<.0003 and abs(obj.data.lens-l)<.002,(f,t,cam,aim,focus,f_error,l,obj.data.lens)
        pic.append((f,'%0.3f'%((f-1)/FPS),j+1,label,t,1+t//4,'%0.2f'%l,'%0.3f'%fst,'%0.3f'%depth))
        if f%250==0:print(f,t,ex,rot,aim,cam,flush=True)
    return pic,dict(parts=len(refs),placements=n*len(refs),translation_max_mm=ex,rotation_matrix_max=rot,
        camera_max_mm=cam,aim_max_mm=aim,focus_max_mm=focus,f_stop_max=f_error)


def run(full=False,temporary=False):
    assert bpy.app.background
    target=EXTRA if full else FILE
    if temporary:target=TMP/target.name
    ref=json.loads((REF/'Blender.json').read_bytes())
    assert ref['sha256']==sha(SRC)
    n=FRAMES if full else TOTAL
    ticks=list(range(0,10897,4))if full else clips()
    assert len(ticks)==n and all(t%4==0 and 0<=t<=10896 for t in ticks)
    bpy.ops.wm.open_mainfile(filepath=str(SRC),load_ui=False,use_scripts=False)
    src=read_motion(bpy.context.scene,[t//4+1 for t in ticks])
    print(len(src),'reference channels',flush=True)
    with tempfile.TemporaryDirectory(prefix='a350-lab-read-')as td:
        p=Path(td)/target.name
        shutil.copyfile(target,p)
        assert sha(p)==sha(target) and len(list(Path(td).iterdir()))==1
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        assert sc.frame_start==1 and sc.frame_end==n and sc.render.fps==FPS
        assert not bpy.data.libraries and not any(x.library for x in bpy.data.user_map())
        weak=Counter(v.library_weak_reference.filepath for v in bpy.data.user_map()if v.library_weak_reference)
        assert weak==Counter(bpy.utils.blend_paths(absolute=False,packed=False))
        assert (sc.render.resolution_x,sc.render.resolution_y)==((BW,BH)if full else(VW,VH))
        assert sc.render.resolution_percentage==100 and sc.render.engine=='CYCLES'
        assert len(bpy.data.images)==18 and all(im.packed_file for im in bpy.data.images)
        assert len(bpy.data.shape_keys)==85 and sc['A350_source']==ref['sha256']
        assert sc['A350_motion']==sha(PATH)and sc['A350_model']==ref['station_sha256']
        assert len([o for o in sc.objects if 'line_id'in o])==118
        assert {o['P0_id']for o in sc.objects if 'P0_id'in o}==RIG['runs'].keys()
        peak=read_motion(sc,range(1,n+1),src)
        print('motion difference',peak,flush=True)
        pic,sub=programme(sc,full,n,ticks)
        key='LabFull'if full else'Lab'
        rec=(TMP if temporary else DATA)/(key+'.csv')
        with rec.open('w',encoding='utf8',newline='')as g:
            w=csv.writer(g,lineterminator='\n')
            w.writerow(['frame','time','shot','camera','tick','image_frame','lens_mm','blender_fstop','focus_mm'])
            w.writerows(pic)
        report=dict(name=p.name,file_sha256=sha(p),frame_count=n,source=SRC.name,source_sha256=sha(SRC),
            read_alone=True,blender=bpy.app.version_string,actors=len(sc.objects),packed_images=len(bpy.data.images),
            samples=sc.cycles.samples,library_links=0,recipe_sha256=sha(PATH),mapping=rec.name,mapping_sha256=sha(rec),
            fps=FPS,width=sc.render.resolution_x,height=sc.render.resolution_y,shots=len(set(r[2]for r in pic)),
            still_intro=0 if full else HEADER,channels=len(src),values=len(src)*n,channel_difference=peak,
            scope='Packed film readback at 25 fps. Q26-Cell programme and geometry only. Set, lights, filters and focus are illustrative. No safety, sensing or force claims.',**sub)
        print(json.dumps(report),flush=True)
        (TMP if temporary else REF).joinpath(key+'.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':run('full'in sys.argv,'temp'in sys.argv)
