"""Reopen only the generated Q26 file, with scripts disabled."""
from pathlib import Path
import csv,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import bpy,K,use_device
from q26_story import *
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view


def validate(sc,report=False):
    ref={(o['tool'],o['ref']):o for o in sc.objects if 'tool'in o}
    lib=list(data())
    assert len(ref)==len(lib)==180 and sc.frame_end==LAST and sc.render.fps==25
    assert len(sc.timeline_markers)==len(SHOTS)==len(TITLES)
    assert len([im for im in bpy.data.images if im.packed_file])==6
    for p,d in KIT['sources'].items():assert sha(ROOT/p)==d
    # The shoulder carrier or a second portable support must not appear.
    actual=worst=rot=0
    sight=[]
    rows=[]
    prev=None
    req={180:('T1','YT1'),251:('T1','S08B'),332:('T1','Q26G'),
         425:('T1','ET-P'),601:('T1','Q26D'),700:('T1','MH16'),
         880:('T1','Q26B'),931:('T1','Q26A'),990:('T2','T23'),1240:('T2','Q26C')}
    for i in range(1,LAST+1):
        sc.frame_set(i)
        cut=shot(i)
        assert sc.camera.name=='Q26  |  '+cut[0]
        mat=[];check=[];train=[];seen=[]
        for k,n,r in lib:
            o=ref[k,n]
            on,M=state(i,k,n,r)
            assert o.hide_render==o.hide_viewport==bool(not on),(i,k,n,on,o.hide_render,o.hide_viewport)
            if not on:continue
            row=np.array(o.matrix_world)
            row[:3,3]/=K
            mat.append(row);check.append(M)
            train.append(o)
            seen.append((k,n))
        assert not {('T1','Q26P'),('T2','Q26P')}<=set(seen)
        A=np.array(mat)
        residual=A-np.array(check)
        d=np.linalg.norm(residual[:,:3,3],axis=1)
        r=np.max(abs(residual[:,:3,:3]),axis=(1,2))
        rot=max(rot,float(r.max()));worst=max(worst,float(d.max()))
        assert worst<.001 and rot<.00001,(i,worst,rot,seen[d.argmax()],seen[r.argmax()])
        actual+=len(seen)
        # Match the STEP reference at the terminal states without assuming
        # that a mirrored shot or a parking screw is in the right position.
        if i in (895,1252):
            tool='T1'if i==895 else'T2'
            F=np.array(KIT['frames'][tool]['mount'])@np.linalg.inv(mount(tool,cut[2]))
            assert len(train)==(62 if i==895 else 34)
            with (SOURCE/'Fit/Index.csv').open(encoding='utf-8-sig')as f:
                entries={q['id']:q for q in csv.DictReader(f)if q['pose']==tool+'-parked'}
            for o,u in zip(train,mat):
                if o['ref'].startswith(('YP','YJ')):continue
                points=np.array([v.co[:]for v in o.data.vertices])/K
                p=F@u
                w=points@p[:3,:3].T+p[:3,3]
                bounds=np.stack([w.min(0),w.max(0)])
                vals=np.array([float(entries[o['ref']][n])for n in ('X0','Y0','Z0','X1','Y1','Z1')]).reshape(2,3)
                assert np.max(abs(vals-bounds))<.028,(i,o.name,vals,bounds)
        if i in req:
            tool,code=req[i]
            objects=[o for o in train if (o['tool'],o['part'])==(tool,code)]
            assert objects,(i,code)
            pts=[]
            for o in objects:
                c=o.matrix_world@(sum((Vector(v)for v in o.bound_box),Vector())/8)
                pt=world_to_camera_view(sc,sc.camera,c)
                pts.append([round(a,5)for a in pt])
            assert all(.002<x<.998 and .002<y<.998 and z>0 for x,y,z in pts),(i,code,pts)
            sight.append([i,code,pts])
        visual=(cut[0],tuple(seen),A.round(6).tobytes(),np.array(sc.camera.matrix_world).round(7).tobytes())
        if prev!=visual:anchor=i
        prev=visual
        rows.append([i,(i-1)/25,SHOTS.index(cut)+1,cut[0],len(train),anchor])
        if i%200==0:print('read',i,worst,rot,flush=True)
    folder=directory()
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'frames.csv').open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([['frame','time','shot','camera','visible','image_frame'],*rows])
    info=dict(blender=bpy.app.version_string,sha256=sha(FILE),filename=FILE.name,autoexec=False,
        fps=25,frames=LAST,actors=len(lib),placements=actual,shots=len(SHOTS),
        rendered=sum(r[0]==r[-1]for r in rows),max_mm=worst,max_matrix=rot,sight=sight,
        texture_maps=6,source={p:h for p,h in KIT['sources'].items()if not p.startswith('build/')},
        scope='Q26 cold bench cutaways. Two alternate placements of the same portable four-post fixture. External supports and tool use omitted. Cut at changes of orientation or disconnection. JST and M8 visual proxies.')
    if report:
        (SOURCE/'Animation.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print('readback',actual,info['rendered'],folder,worst,rot,flush=True)
    return folder,rows

def render(sc,folder,rows,argv):
    target=[int(n) for n in argv if n.isdigit()]
    begin,end=target if target else (1,LAST)
    done=[]
    for row in rows:
        t=row[0]
        if t!=row[-1]or t<begin or t>end:continue
        f=folder/f'{t:04d}.png'
        if f.is_file() and f.stat().st_size>36000 and f.read_bytes().endswith(b'IEND\xaeB\x60\x82'):continue
        if not done or done[-1][-1]!=t-1:done.append([])
        done[-1].append(t)
    use_device(sc)
    sc.cycles.samples=32
    sc.cycles.max_bounces=6
    sc.cycles.adaptive_threshold=.032
    sc.render.threads_mode='FIXED'
    sc.render.threads=5
    sc.render.use_persistent_data=True
    sc.render.filepath=str(folder/'####')
    sc.render.resolution_x,sc.render.resolution_y=SIZE
    for batch in done:
        sc.frame_start=batch[0]
        sc.frame_end=batch[-1]
        sc.frame_set(batch[0])
        print('rendering',batch[0],batch[-1],flush=True)
        bpy.ops.render.render(animation=True,scene=sc.name)
        for i in batch:
            f=folder/f'{i:04d}.png'
            assert f.stat().st_size>36000 and f.read_bytes().endswith(b'IEND\xaeB\x60\x82'),i
        print('checked',batch[0],batch[-1],flush=True)

if __name__=='__main__':
    argv=sys.argv[sys.argv.index('--')+1:]
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    where,manifest=validate(sc,'report'in argv)
    if 'render'in argv:render(sc,where,manifest,argv)
