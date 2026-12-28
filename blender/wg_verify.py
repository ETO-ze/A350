"""Reopen the saved support kit, audit all meshes, then optionally render."""
import csv
import json
import math
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from wg_scene import *


def verify(report=False):
    d = json.loads((DIR/'index.json').read_bytes())
    cache = np.load(DIR/'geometry.npz')
    bpy.ops.wm.open_mainfile(filepath=str(BLEND), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    assert scene.frame_end==LAST and scene.render.fps == 25
    off = display_offsets(d)
    source = {o['WG_source']:o for o in scene.objects if 'WG_source' in o}
    assert len(source)==len(d['parts'])==73
    worst, vcount = 0., 0
    for tag,p in d['parts'].items():
        m=source[tag].data
        v=np.zeros(3*p['count'],np.float32)
        m.vertices.foreach_get('co',v)
        f=np.zeros(3*p['triangles'],np.int32)
        m.loops.foreach_get('vertex_index',f)
        ref=cache['v'+p['index']]
        assert np.array_equal(f.reshape(-1,3),cache['f'+p['index']])
        worst=max(worst,float(abs(v.reshape(-1,3).astype(float)/K - ref).max()))
        vcount+=p['count']
    assert worst < .0001, worst
    rows=[]
    shift=0.
    min_edge=1.
    counts={}
    last_key=None
    # Each fully framed view contains the moving article. Macro details are
    # intentional crops. Frame identity is based on the saved camera & meshes.
    for i in range(1,LAST+1):
        scene.frame_set(i)
        title, first, key, _, mode = shot(i)
        cam=scene.camera
        assert cam.name=='WG · '+title, (i,cam.name,title)
        now={tag for tag,ob in source.items() if not ob.hide_render}
        expect={tag for tag in source if visible(tag,key,mode)}
        assert now==expect and now=={tag for tag,ob in source.items() if not ob.hide_viewport}, (i,now^expect)
        values=[]
        for tag in sorted(now):
            o=source[tag]
            mat=np.array(o.matrix_world)
            assert np.array_equal(mat[:3,:3],np.eye(3))
            k=key_for(tag)
            target=(0.,0.,2.5) if key=='K26' else off[k] if key=='ALL' else (
                   0.,0.,0. if tag.startswith('WG') else elevation(i,k))
            shift=max(shift,float(np.abs(mat[:3,3]/K-target).max()))
            values.append((tag,tuple(mat[:3,3])))
        assert shift < .0001,(i,shift)
        counts[title]=len(now)
        # Check camera projection against all vertices at endpoints, tightest
        # orthographic scale and the extrema of each scheduled vertical stroke.
        if mode not in ('detail','mouth') and (i==first or i==LAST or shot(i+1)[0]!=title
               or i in (146,194,270,310,329,375)):
            M=np.array(cam.matrix_world)
            for tag in now:
                r=d['parts'][tag]
                p=cache['v'+r['index']]*K+np.array(source[tag].matrix_world)[:3,3]-M[:3,3]
                uv=(p@M[:3,:3])[:,:2]/cam.data.ortho_scale
                part_edge=.5-np.max(abs(uv)*np.array([1.,SIZE[0]/SIZE[1]]))
                assert part_edge>.03, (i,tag,part_edge)
                min_edge=min(min_edge,float(part_edge))
        stamp=(cam.name,cam.data.ortho_scale,tuple(values))
        if stamp!=last_key:
            from_frame=i
        last_key=stamp
        rows.append([i,round((i-1)/25,3),title,mode,len(now),round(elevation(i,key),6),from_frame])
    stats=dict(blender=bpy.app.version_string, sha256=sha(BLEND), steps=d['sources'],
               meshes=len(source), vertices=vcount, max_vertex_delta_mm=worst, max_translation_delta_mm=shift,
               full_view_min_frame_clearance_ratio=round(min_edge,6),
               frame_checks=len(rows), shots=len(SHOTS), frames_per_second=25, duration_s=LAST/25,
               distinct_renders=len(set(r[-1] for r in rows)), per_shot=counts, lift_mm=68,
               source_bounds={k:[v['box_delta_mm'],v['volume_delta_ppm']] for k,v in d['gauges'].items()},
               comments='41 K26 components plus 8 independent sets of guide, article, entry and exit probe. No elastic or powered simulation.')
    if report:
        (FOLDER/'Blender.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8',newline='\n')
    else:
        previous=json.loads((FOLDER/'Blender.json').read_bytes())
        assert previous['sha256']==stats['sha256']
    print('verified',len(rows),stats['distinct_renders'],worst,shift,min_edge,flush=True)
    seq=DIR/stats['sha256'][:12]
    seq.mkdir(exist_ok=True)
    with (seq/'frames.csv').open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([['frame','time','camera','view','objects','lift_mm','image_frame'],*rows])
    return scene,seq,rows


def render_all(args):
    scene,seq,rows=verify('report' in args)
    if 'frames' not in args:
        return
    use_device(scene)
    scene.render.resolution_x, scene.render.resolution_y = SIZE
    scene.render.resolution_percentage=100
    scene.render.threads_mode='FIXED'
    scene.render.threads=5
    scene.cycles.samples=18
    scene.cycles.max_bounces=5
    for i,_,name,mode,_,_,from_frame in rows:
        if from_frame!=i:
            continue
        path=seq/f'{i:04d}.png'
        if path.is_file() and path.stat().st_size>40000 and path.read_bytes().endswith(b'IEND\xaeB\x60\x82'):
            continue
        scene.frame_set(i)
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        print('frame',i,name,flush=True)


if __name__=='__main__':
    render_all(sys.argv[sys.argv.index('--')+1:])
