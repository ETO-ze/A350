"""Re-open the two separate cold-fit scenes. Verify geometry on every frame."""
from pathlib import Path
import sys,csv,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assist_story import *
from assist_scene import read,NAME
from assist_fit_scene import sample
from core import bpy,K,use_device,V
from bpy_extras.object_utils import world_to_camera_view


def transform(d,angle,station):
    x,y,z=map(math.radians,(d['w01'][:3]if station else (0.,angle,-60.)))
    s,c=math.sin,math.cos
    def tilt(q):return np.array([[1,0,0,0],[0,c(q),-s(q),0],[0,s(q),c(q),0],[0,0,0,1]])
    def at(x,y,z):
        m=np.eye(4)
        m[:3,3]=[x,y,z]
        return m
    f={'0':np.eye(4),'1':np.array([[c(x),s(x),0,0],[-s(x),c(x),0,0],[0,0,1,0],[0,0,0,1]])}
    f['2']=f['1']@at(0,0,194)@tilt(y)
    f['3']=f['2']@at(0,210,0)@tilt(z)
    lo=at(*d['lower'])
    hi=at(*d['upper'])
    diff=tilt(y)@hi
    delta=diff[:3,3]+np.array([0,0,194])-lo[:3,3]
    t=math.atan2(-delta[1],delta[2])
    f['L']=f['1']@lo@tilt(t)
    f['U']=f['2']@hi@tilt(t-y)
    return f,float(np.linalg.norm(delta))


def validate(service,dry,d,report):
    cover=set(json.loads((SOURCE/'Lift.json').read_bytes())['window'])
    data=list(frames())
    rows=[]
    worst=spin=0.
    checked=0
    rays={166:['S48-F.03'],200:['S48-F.03'],242:['S48-F.01','S48-F.02'],866:['N4-U'],891:['N4-U'],
          940:['N4-L'],968:['N4-L'],1095:['P-HI'],1161:['N6-HI'],1189:['P-HI.01']}
    hits=[]
    for state,sc,names,zone in ((True,service,d['main'],data[:CUT-1]),(False,dry,d['dry'],data[CUT-1:])):
        bpy.context.window.scene=sc
        obj={o['ref']:o for o in sc.objects if o.get('ref')in names}
        assert not set(names)-obj.keys()and len(obj)==len(names)
        assert not any(o.animation_data and o.animation_data.drivers for o in sc.objects)
        assert not bpy.data.libraries and all(i.packed_file for i in bpy.data.images)
        assert (sc.render.resolution_x,sc.render.resolution_y)==SIZE
        ix={k:n for n,k in enumerate(names)}
        local=np.array([d['items'][k]['T']for k in names])
        parents=[d['items'][k]['frame']for k in names]
        for t,ref,shot,q,cap,slot in zone:
            sc.frame_set(t)
            assert sc.camera.name=='Fit   /   '+shot[0],(t,sc.camera.name,shot[0])
            for tag in rays.get(t,[]):
                part=obj[tag]
                origin=sc.camera.matrix_world.translation
                point=part.matrix_world@V((0,0,2.5 if '.0'in tag else -1.6))
                p=world_to_camera_view(sc,sc.camera,point)
                hit,_,_,_,o,_=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),origin,
                     (point-origin).normalized(),distance=(point-origin).length+.15)
                assert hit and o.get('ref')==tag,(t,tag,hit,o)
                print('sightline',t,tag,p,flush=True)
                assert .01<p.x<.99 and .01<p.y<.99 and p.z>0,(t,tag,p)
                hits.append([t,tag,round(p.x,4),round(p.y,4)])
            v,span=transform(d,q,state)
            visible=[]
            mat=local.copy()
            for k,o in obj.items():
                on,where=slot.get(k,(t<515,cap)if state and k in cover else (True,STD))
                index=ix[k]
                mat[index,:3,3]+=where
                if not state or k in cover or k in FIXED:
                    assert o.hide_render==o.hide_viewport==bool(not on),(t,k,on,o.hide_render)
                if on:visible.append(index)
            actual=np.array([np.array(obj[k].matrix_world)for k in names])[visible]
            actual[:,:3,3]/=K
            target=(np.array([v[g]for g in parents])@mat)[visible]
            delta=actual-target
            dp=np.linalg.norm(delta[:,:3,3],axis=1)
            dr=np.max(np.abs(delta[:,:3,:3]),axis=(1,2))
            worst=max(worst,float(dp.max()))
            spin=max(spin,float(dr.max()))
            checked+=len(visible)
            assert worst<.002 and spin<.00001,(t,names[visible[np.argmax(dp)]],dp.max(),names[visible[np.argmax(dr)]],dr.max())
            if not state:
                assert slot['GS-L'][0]==(t>=755)and slot['P-HI'][0]==(t>=1060)
                if t>=755:assert 118.-.0001<=span<=168.0001
                if t>=1060:assert q<90.5
            rows.append([t,(t-1)/25,1 if state else 2,SHOTS.index(shot)+1,shot[0],len(visible),
                round(d['w01'][1]if state else q,7),round(span,7),
                *([cap[0],cap[2]]if state and t<515 else ['','']),ref])
            if t%200==0:print('readback',t,worst,spin,flush=True)
    actual=sum(x[0]==x[-1]for x in rows)
    run=digest(FILE)
    seq=LOC/run[:12]
    seq.mkdir(parents=True,exist_ok=True)
    with (seq/'frames.csv').open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([['frame','time','scene','shot','camera','visible','J2_deg',
              'gap_mm','window_X_mm','window_Z_mm','image_frame'],*rows])
    info=dict(file=FILE.name,sha256=run,parent_sha256=digest(NAME),frames=len(rows),fps=25,shots=len(SHOTS),
          scenes=[service.name,dry.name],rendered=actual,sightlines=hits,bodies=[len(d['main']),len(d['dry'])],placements=checked,
          max_mm=worst,max_matrix=spin,blender=bpy.app.version_string,autoexec=False,
          source={p.relative_to(ROOT).as_posix():digest(p)for p in
                  (SOURCE/'Lift.json',SOURCE/'Entry.csv',SOURCE/'CoverAccess.csv',SOURCE/'Service.csv',SOURCE/'J45.json')},
          scope='W01 reference joints, frozen external cable display interpolated from nearby studio frames. H3 stripped mockup, not a loaded support. External restraints omitted.')
    if report:(SOURCE/'FitAnimation.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(info,flush=True)
    return seq,rows


def render_movie(seq,table,sc,args):
    bpy.context.window.scene=sc
    use_device(sc)
    sc.cycles.samples=28
    sc.cycles.max_bounces=6
    sc.cycles.adaptive_threshold=.034
    sc.render.threads_mode='FIXED'
    sc.render.threads=5
    nums=[int(s)for s in args if s.isdigit()]
    lo,hi=nums if len(nums)==2 else (1,LAST)
    todo=[]
    for row in table:
        f=row[0]
        if not lo<=f<=hi or not sc.frame_start<=f<=sc.frame_end or f!=row[-1]:continue
        path=seq/('%04d.png'%f)
        if path.is_file()and path.stat().st_size>40000 and path.read_bytes().endswith(b'IEND\xaeB\x60\x82'):continue
        if not todo or todo[-1][-1]!=f-1:todo.append([])
        todo[-1].append(f)
    sc.render.use_persistent_data=True
    sc.render.use_file_extension=True
    sc.render.filepath=str(seq/'####')
    for batch in todo:
        sc.frame_start=batch[0]
        sc.frame_end=batch[-1]
        sc.frame_step=1
        sc.frame_set(batch[0])
        print('interval',batch[0],batch[-1],sc.camera.name,flush=True)
        bpy.ops.render.render(animation=True,scene=sc.name)
        for i in batch:
            path=seq/('%04d.png'%i)
            assert path.stat().st_size>40000 and path.read_bytes().endswith(b'IEND\xaeB\x60\x82'),path
        print('checked',batch[0],batch[-1],flush=True)


def main(args):
    d=read()
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False,use_scripts=False)
    ss=[bpy.data.scenes[k]for k in KINDS]
    if 'proof'in args:
        sample(*ss,args)
        return
    seq,table=validate(*ss,d,'report'in args)
    if 'render'in args:
        for sc in ss:render_movie(seq,table,sc,args)


if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
