"""Standalone CPU render. Skip only consecutive identical saved poses."""
import sys,json,csv,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from beam_scene import VIEWS,ROOT,OUT,WORK,bpy

def signature(sc):
    h=hashlib.sha256()
    for ob in sc.objects:
        if ob.type=='EMPTY'or ob.hide_render or (ob.type=='CAMERA' and ob!=sc.camera):continue
        h.update(ob.name.encode('utf8'))
        h.update(bytes(str(tuple(v for row in ob.matrix_world for v in row)),'ascii'))
        if ob.type=='CAMERA':h.update(bytes(str(ob.data.lens),'ascii'))
        if ob.type=='LIGHT':h.update(bytes(str(ob.data.energy),'ascii'))
    return h.hexdigest()
def index(sc):
    last=None
    for t in range(1,851):
        sc.frame_set(t)
        h=signature(sc)
        if h!=last:start=t
        last=h
        i=next(j for j,(n,d)in enumerate(VIEWS.items(),1)if sc.camera.name=='GB · '+n)
        yield (t-1,t,(t-1)/25,i,sc.camera.name[5:],start,h)
def main(args):
    source=OUT/'A350-Beam.blend';key=hashlib.sha256(source.read_bytes()).hexdigest()
    record=json.loads((ROOT/'mechanical'/'Beam'/'Blender.json').read_bytes())
    assert record['sha256']==key and record['frames']==850
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    dest=WORK/('beam-'+key[:12])
    dest.mkdir(exist_ok=True,parents=True)
    rows=list(index(sc))
    with (dest/'timing.csv').open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([['frame','blend_frame','film_s','shot','camera','pose_frame','render_state'],*rows])
    print('states',len({r[-2]for r in rows}),flush=True)
    if not args:return
    first,last=map(int,args)
    assert 1<=first<=last<=850
    sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=5
    sc.render.resolution_x=1440;sc.render.resolution_y=1080
    sc.render.resolution_percentage=100
    sc.cycles.samples=14;sc.cycles.adaptive_threshold=.034
    sc.cycles.use_animated_seed=False
    sc.render.image_settings.compression=18
    sc.render.use_persistent_data=True
    sc.render.use_overwrite=False;sc.render.use_placeholder=False
    for _,t,_,_,cam,start,h in rows:
        if not first<=t<=last or t!=start:continue
        path=dest/f'{t:04}.png'
        if path.exists():
            assert path.stat().st_size>64000
            continue
        sc.frame_set(t)
        assert sc.camera.name=='GB · '+cam and signature(sc)==h
        sc.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        assert path.is_file()and path.stat().st_size>64000,path
        print('GB',t,cam,'done',flush=True)
    print('FINISHED',dest,first,last,flush=True)
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
