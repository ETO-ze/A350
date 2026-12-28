"""Reload the full scene without the cabinet input files and check assembly."""
import sys,shutil,csv,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core import *
import numpy as np

def check(q1=False):
    path=OUT/('A350-Q1C.blend' if q1 else'A350-Workcell.blend')
    # Weak Blender append-history hints are permitted, active library links are not.
    with tempfile.TemporaryDirectory(prefix='A350-')as folder:
        local=Path(folder)/path.name
        shutil.copyfile(path,local)
        bpy.ops.wm.open_mainfile(filepath=str(local),load_ui=False,use_scripts=False)
        sc=bpy.context.scene;sc.frame_set(1)
        assert not bpy.data.libraries
        weak=set(p for p in bpy.utils.blend_paths(absolute=False,packed=False)if p)
        assert all(s.replace('\\','/')=='//A350-Cabinet.blend'for s in weak),list(weak)[:3]
        assert not any(o.library for o in sc.objects)
        maps=[m for m in bpy.data.images if m.packed_file]
        assert len(maps)==12 and all(m.packed_file.size>1000 and m.size[0]>100 for m in maps)
        assert abs(sc.unit_settings.scale_length-.1)<1e-6
        stand={o['stand_id']:o for o in sc.objects if 'stand_id'in o}
        cabinet={o['cabinet']+'/'+o['ref']:o for o in sc.objects if 'cabinet'in o}
        runs={o['id']:o for o in sc.objects if o.get('role')=='field_curve'}
        counts=[len(stand),len(cabinet),len(runs)]
        assert counts==[189,287,30]
        assert len([o for o in sc.objects if o.get('Designator')])==510
        assert len([o for o in sc.objects if o.get('harness_id')])==29
        assert len([o for o in sc.objects if o.name.startswith('Fixed extension')])==(4 if q1 else 5)
        assert not any(o.get('part')=='R01'or o.name=='Bench openings'for o in sc.objects)
        errors=[];points=0
        def compare(o,raw,T,curve=False):
            nonlocal points
            points+=len(raw)
            raw=np.asarray(raw)
            pts=np.empty(len(raw)*(4 if curve else 3),np.float32)
            if curve:
                o.data.splines[0].points.foreach_get('co',pts)
                pts=pts.reshape(-1,4)[:,:3]
            else:
                o.data.vertices.foreach_get('co',pts)
                pts=pts.reshape(-1,3)
            M=np.array(o.matrix_world)
            ref=raw@T[:3,:3].T+T[:3,3]
            actual=(pts@M[:3,:3].T+M[:3,3])/K
            errors.append(float(np.max(np.abs(actual-ref))))
        for a in getdata('stand'):compare(stand[a['ref']],a['v'],np.eye(4))
        c=getdata('cabinet')
        for p,data in c['cells'].items():
            for a in data:compare(cabinet[p+'/'+a['ref']],a['v'],np.array(c['poses'][p]))
        for a in c['pipes']:compare(runs[a['id']],a['p'],np.array(c['poses']['CP02']),True)
        h=getdata('transfer-q1'if q1 else'transfer')
        clips={o['guide_id']:o for o in sc.objects if 'guide_id'in o}
        tails={o['wire_H']:o for o in sc.objects if 'wire_H'in o}
        assert (len(clips),len(tails))==(74,21)
        for a in h['guides']:compare(clips[a['id']],a['v'],np.eye(4))
        for a in h['wires']:
            assert abs(tails[a['id']].data.bevel_depth/K*2-a['od'])<.0001
            compare(tails[a['id']],a['v'],np.eye(4),True)
        extra={}
        if q1:
            from q1_check import inspect_all
            extra=inspect_all(sc,runs,tails,compare)
        assert max(errors)<.0002,max(errors)
        with (ROOT/'simulation/data/cycle.csv').open(encoding='utf-8-sig')as f:track=list(csv.DictReader(f))
        assert len(track)==10897 and sc.frame_end==2725 and sc.render.fps==25
        angular=[]
        for j in range(1,7):
            key=f'J{j}'
            ob=next(o for o in sc.objects if o.name.startswith(key+'   |  ')and 'axis'in o)
            axis='XYZ'.index(ob['axis'][1]);sgn=-1 if ob['axis'][0]=='-'else 1
            bag=ob.animation_data.action.layers[0].strips[0].channelbags[0]
            f=next(w for w in bag.fcurves if w.data_path=='rotation_euler'and w.array_index==axis)
            angular.append(max(abs(math.degrees(f.evaluate(1+int(r['tick'])/4))*sgn-float(r[key]))for r in track))
        assert max(angular)<.001
        cams=len([o for o in sc.objects if o.type=='CAMERA'])
        assert cams==(31 if q1 else 23)and sc.camera.name.endswith('Q1Cell'if q1 else'Workcell')
        result=dict(file=path.name,objects=len(sc.objects),stand_meshes=len(stand),cabinet_parts=len(cabinet),
            cabinet_curves=len(runs),points_checked=points,max_mm=round(max(errors),8),packed_maps=len(maps),
            pcb_components=510,under_table_guides=len(clips),under_table_wires=len(tails),external_libraries=0,cameras=cams,frames=sc.frame_end,reference_ticks=len(track),
            max_joint_delta_deg=[round(k,8)for k in angular],
            note='Stand, panels, underside cables, guides and cabinet ropes compared to mesh inputs. Joint F-curves compared to cycle.csv. No load or physical test.')
        from cabinet_check import verify_entries
        result.update(verify_entries(sc,c))
        result.update(extra)
        (OUT/(path.stem+'-Checks.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
        print(result)
if __name__=='__main__':check()
