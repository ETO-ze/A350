"""Reopen the saved cabinet. Check units, names, packed maps and centre lines."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from core import *
import numpy as np
def verify_entries(sc,d):
    found=[ob for ob in sc.objects if ob.get('type')=='CR4 nominal entry']
    assert len(found)==len(d['cr4'])==26
    assert {ob['terminal'] for ob in found}==set(d['cr4'])
    T=np.array(d['poses']['CP01'])
    count=0;worst=0.
    for ob in found:
        path=d['cr4'][ob['terminal']]
        assert ob['wire']==path['wire'] and abs(ob.data.bevel_depth*2/K-path['OD'])<.0001
        expected=np.array(path['points'])
        points=ob.data.splines[0].points
        assert len(points)==len(expected)
        p=np.empty(len(points)*4,np.float32)
        points.foreach_get('co',p)
        M=np.array(ob.matrix_world)
        actual=(p.reshape(-1,4)[:,:3]@M[:3,:3].T+M[:3,3])/K
        worst=max(worst,float(np.abs(actual-expected@T[:3,:3].T-T[:3,3]).max()))
        count+=len(points)
    assert worst<.0002
    return dict(nominal_CR4_entries=len(found),CR4_points=count,entry_error_mm=round(worst,8))
def check():
    path=OUT/'A350-Cabinet.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    d=getdata('cabinet')
    sc=bpy.context.scene;sc.frame_set(1)
    assert abs(sc.unit_settings.scale_length-.1)<1.e-6
    assert not [p for p in bpy.utils.blend_paths(absolute=True,packed=False)if p]
    objs={o.get('cabinet','')+'-'+o['ref']:o for o in sc.objects if 'cabinet'in o}
    n=0;errors=[]
    def compare(p,pose,coords):
        T=np.array(pose);M=np.array(p.matrix_world);M[:3,3]/=K
        assert np.allclose(T,M,atol=.0001)
        actual=(M[:3,:3]@np.array(coords).T).T/K+M[:3,3]
        return actual
    for k,rows in d['cells'].items():
        T=np.array(d['poses'][k])
        for row in rows:
            obj0=objs[k+'-'+row['ref']]
            raw=np.array(row['v'])
            pts=np.empty(len(raw)*3,np.float32)
            obj0.data.vertices.foreach_get('co',pts)
            actual=compare(obj0,T,pts.reshape(-1,3));n+=1
            ref=raw@T[:3,:3].T+T[:3,3]
            errors.append(float(np.abs(actual-ref).max()))
    curves={o['id']:o for o in sc.objects if o.get('role')=='field_curve'}
    T=np.array(d['poses']['CP02']);count=0
    for a in d['pipes']:
        raw=np.array(a['p']);obj0=curves[a['id']]
        assert abs(obj0.data.bevel_depth/K*2-a['OD'])<.0001
        pts=np.empty(len(raw)*4,np.float32)
        obj0.data.splines[0].points.foreach_get('co',pts)
        actual=compare(obj0,T,pts.reshape(-1,4)[:,:3])
        errors.append(float(np.abs(actual-raw@T[:3,:3].T-T[:3,3]).max()))
        count+=len(raw)
    assert n==len(objs)==287 and max(errors)<.0002
    bom=[o for o in sc.objects if o.get('Designator')]
    assert len(bom)==510,len(bom)
    assert not any(o.get('part')=='R01'for o in sc.objects)
    assert len(curves)==30
    files=sum(1 for im in bpy.data.images if im.packed_file)
    cams=len([a for a in sc.objects if a.type=='CAMERA'])
    assert files>=4 and cams==6
    sc.frame_set(115);sc.frame_set(1)
    data=dict(file=path.name,pcb_placements=len(bom),panel_parts=n,paths=len(curves),points=count,
        max_basis_error_mm=round(max(errors),8),packed_images=files,cameras=cams,
        scope='nominal coordinates include supplier envelopes, no claim on symbolic terminals or extra visible fan-outs')
    data.update(verify_entries(sc,d))
    (OUT/'A350-Cabinet-Checks.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')
    print(data)
if __name__=='__main__':check()
