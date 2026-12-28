"""Render the issued Y11 study in Blender. Reuse only identical static frames."""
import sys,csv,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tap_scene import *
def main():
    file=OUT/'A350-Y11.blend'
    spec=json.loads(file.with_name('A350-Y11-Checks.json').read_text(encoding='utf8'))
    assert spec['sha256']==hashlib.sha256(file.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    sc=bpy.context.scene;use_device(sc)
    sc.render.resolution_x=1440;sc.render.resolution_y=960
    sc.render.resolution_percentage=100;sc.cycles.samples=24
    sc.cycles.adaptive_threshold=.035
    sc.cycles.use_animated_seed=False
    sc.render.image_settings.compression=8
    dest=WORK/('tap-'+spec['sha256'][:12]);dest.mkdir(exist_ok=True,parents=True)
    redo='all'in sys.argv
    memo={};rows=[]
    for n in range(1,ENDS+1):
        sc.frame_set(n)
        label=sc.camera.name.split()[-1]
        shot=max(i for i,(at,*_)in enumerate(SHOTS,1)if n>=at)
        assert SHOTS[shot-1][1]==label
        visible=sorted(o.name for o in sc.objects if o.type in ('CURVE','MESH')and not o.hide_render)
        key=(label,tuple((k,*tuple(float(x)for r in sc.objects[k].matrix_world for x in r))for k in visible))
        src=memo.setdefault(key,n)
        rows.append([n-1,n,(n-1)/25,shot,label,src])
        name=dest/f'{src:04}.png'
        if n!=src or (not redo and name.exists() and name.stat().st_size>60000):continue
        sc.render.filepath=str(name)
        bpy.ops.render.render(write_still=True)
        assert name.is_file()
        print(n,label,len(memo),flush=True)
    with (ROOT/'simulation'/'data'/'Y11.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['frame','blend_frame','film_s','shot','camera','pose_frame'])
        w.writerows(rows)
    print('DONE',ENDS,len(memo))
if __name__=='__main__':main()
