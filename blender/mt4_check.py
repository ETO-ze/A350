"""Read back the distributed file, without saving or contacting an editor."""
import sys,hashlib,csv,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mt4_scene import LIFT,VIEWS
import bpy
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'hardware'/'MT4'/'Mechanical'
def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'blender'/'A350-MT4.blend'),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert sc.unit_settings.system=='METRIC'and abs(sc.unit_settings.scale_length-.1)<1.e-6
    digest=hashlib.sha256((BASE/'MT4-AB.step').read_bytes()).hexdigest()
    assert sc['source_sha256']==digest
    packed=[im for im in bpy.data.images if im.packed_file]
    assert len(packed)==6
    for im in packed:
        assert list(im.size)==[3024,2016]
        assert im.filepath.startswith('//')
    with (BASE/'Models.csv').open(encoding='utf-8-sig',newline='')as f:
        models={r[0]:r[1:]for r in list(csv.reader(f))[1:]}
    assert len(models)==28
    peak=0.
    for frame in (1,36,61,77,96,120):
        sc.frame_set(frame)
        for name,(group,col,*size)in models.items():
            o=bpy.data.objects[name];assert o['source_name']==name and o.type=='MESH'
            bounds=[o.matrix_world@v.co for v in o.data.vertices]
            d=LIFT[group]if frame in (61,77)else 0.
            for j,fn in enumerate((min,max)):
                for axis in range(3):
                    dev=abs(fn(v[axis]*100 for v in bounds)-float(size[axis+3*j])-(d if axis==2 else 0.))
                    peak=max(peak,dev)
                    assert dev<.01,(frame,name,axis,dev)
    assert [a.frame for a in sorted(sc.timeline_markers,key=lambda m:m.frame)]==[v[1]for v in VIEWS]
    result=dict(source_step_sha256=digest,blender=bpy.app.version_string,solids=28,frames_checked=[1,36,61,77,96,120],
                packed_maps=len(packed),max_mesh_bound_deviation_mm=round(peak,7),purpose='Exploded and assembled bench views only')
    (BASE/'Scene.json').write_text(json.dumps(result,indent=1)+'\n',encoding='utf8')
    print(result)
if __name__=='__main__':main()
