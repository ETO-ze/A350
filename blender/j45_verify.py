"""Reopen the committed Blender scene. Check each frame before rendering unique views."""
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from j45_story import *


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def validate(report=False):
    bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert (sc.frame_start,sc.frame_end,sc.render.fps)==(1,LAST,25)
    assert (sc.render.resolution_x,sc.render.resolution_y)==SIZE
    markers=sorted([(m.frame,m.name,m.camera.name) for m in sc.timeline_markers])
    assert markers==[(s[1],s[0],'J45 | '+s[0])for s in SHOTS]
    assert not list(bpy.data.libraries)
    code=digest(FILE)
    physical={o['code']:o for o in sc.objects if 'code'in o}
    marks=[o for o in sc.objects if 'on'in o]
    assert len(physical)==296 and len(marks)==31
    assert set(physical)==set(DATA['parts'])
    index=json.loads((LOC/'index.json').read_bytes())
    for n,h in index['sources'].items():
        assert digest(ROOT/n)==h,n
    t0={}
    for k,ob in physical.items():
        r=DATA['parts'][k]
        m=index['stock'][r['ref']]
        assert len(ob.data.vertices)==m['vertices'] and len(ob.data.polygons)==m['faces']
        t0[k]=np.array(r['T'],float)[:3,:4]
    timeline=[]
    distinct=visible_count=0
    max_mm=max_r=0.
    for i,ref,shot,visible,delta in frames():
        sc.frame_set(i)
        assert sc.camera.name=='J45 | '+shot[0],(i,sc.camera.name)
        for k,ob in physical.items():
            assert (k in visible)==(not ob.hide_render) and ob.hide_render==ob.hide_viewport,(i,k)
            if k in visible:
                T=np.array(ob.matrix_world)
                err=T[:3,3]/K-t0[k][:,3]-delta.get(k,(0.,0.,0.))
                max_mm=max(max_mm,float(np.max(np.abs(err))))
                max_r=max(max_r,float(np.max(np.abs(T[:3,:3]-t0[k][:,:3]))))
                assert max_mm<.001 and max_r<2e-6,(i,k,err,max_r)
                visible_count+=1
        for m in marks:
            assert (not m.hide_render)==(m['on'] in visible)
        move=next(iter(delta.values())) if delta else (0.,0.,0.)
        assert all(d==move for d in delta.values())
        distinct+=ref==i
        timeline.append([i,(i-1)/25,SHOTS.index(shot)+1,shot[0],shot[3],shot[2],len(visible),
                         len(delta),*[round(a,6)for a in move],ref])
        if i%200==0:
            print('checked',i,flush=True)
    assert visible_count>200000 and distinct>400
    meta=dict(sha256=code,sources=index['sources'],frames=LAST,shots=len(SHOTS),
              fps=25,seconds=LAST/25,distinct_renders=distinct,objects=len(physical),
              marks=len(marks),checked_transforms=visible_count,position_error_mm=max_mm,
              rotation_element_error=max_r,geometry=len(index['stock']))
    file=SOURCE/'Blender.json'
    if report:
        file.write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8',newline='\n')
    else:
        assert json.loads(file.read_bytes())['sha256']==code
    print('checked',LAST,distinct,visible_count,max_mm,flush=True)
    seq=LOC/code[:12]
    seq.mkdir(parents=True,exist_ok=True)
    with (seq/'frames.csv').open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([['frame','time','shot','camera','stage','mode','visible',
                                      'displaced_group','dx','dy','dz','image_frame'],*timeline])
    return sc,seq,timeline


def run(args):
    sc,seq,rows=validate('report'in args)
    if 'render'not in args:
        return
    use_device(sc)
    sc.cycles.samples=20
    sc.cycles.max_bounces=5
    sc.render.threads_mode='FIXED'
    sc.render.threads=6
    for row in rows:
        f=row[0]
        if f!=row[-1]:
            continue
        p=seq/f'{f:04d}.png'
        if p.is_file()and p.stat().st_size>40000 and p.read_bytes().endswith(b'IEND\xaeB\x60\x82'):
            continue
        sc.frame_set(f)
        sc.render.filepath=str(p)
        bpy.ops.render.render(write_still=True)
        print('frame',f,row[3],flush=True)


if __name__=='__main__':
    run(sys.argv[sys.argv.index('--')+1:])
