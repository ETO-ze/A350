"""Render 25 fps native scene frames or individual plates. Background Blender.
Use -- 1 2725 to render. A complete run is time- and disk-intensive.
Existing frame names under a matching blend hash are left untouched.
"""
import sys,hashlib,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from drive_scene import *
from drive_story import TAKES,shot,END
def main():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    file=OUT/'A350-Drive.blend'
    key=hashlib.sha256(file.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    sc=bpy.context.scene;use_device(sc)
    if 'plates'in args:
        for name,_,_,lens,r,t in SHOTS:
            if len(args)>1 and name not in args:continue
            cam=sc.objects['Drive   /   '+name]
            assert cam.data.lens==lens
            pose(sc,frame(t))
            w=2320 if name in ('DriveHero','DriveRoute')else 1920
            render(sc,cam,name,w,round(w/r/2)*2,72)
        return
    assert sc.render.fps==25 and sc.frame_end==2725 and len(args)==2
    start,end=map(int,args)
    assert 1<=start<=end<=sc.frame_end
    dest=WORK/('drive-'+key[:12]);dest.mkdir(exist_ok=True,parents=True)
    sc.render.resolution_x=1920;sc.render.resolution_y=1080
    sc.render.resolution_percentage=100
    sc.cycles.samples=28;sc.cycles.adaptive_threshold=.031
    sc.cycles.use_animated_seed=False
    sc.render.image_settings.compression=12
    sc.render.use_persistent_data=True
    sc.render.use_overwrite=False;sc.render.use_placeholder=False
    sc.render.filepath=str(dest/'####')
    sc.frame_start=start;sc.frame_end=end
    assert sc.camera.name=='Drive   /   Full cycle'
    bpy.ops.render.render(animation=True)
    for n in range(start,end+1):
        p=dest/f'{n:04d}.png'
        assert p.is_file()and p.stat().st_size>64000,p
    print('FINISHED',dest,start,end,flush=True)
if __name__=='__main__':main()
