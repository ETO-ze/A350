"""Read the saved workcell in isolation. Check all transform definitions and hose handoffs."""
import sys,csv,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import numpy as np
from core import *
from arm_scene import pose,frame

def ends(ob):
    pts=ob.data.splines[0].points
    return np.array([list(ob.matrix_world@Vector(p.co[:3]))for p in (pts[0],pts[-1])])/K
def inspect_all(sc,runs,tails,compare):
    from q1_scene import merge
    d=merge('C6')
    active={o['harness_id']:o for o in sc.objects if 'harness_id'in o}
    static={o['P0_id']:o for o in sc.objects if 'P0_id'in o}
    drops={o.name.split('   |   ')[-1]:o for o in sc.objects if o.name.startswith('Fixed extension')}
    assert set(static)==set(d['breakout'])and len(static)==22
    assert set(drops)=={'D1','D2','V1','V2'},list(drops)
    assert set(active)==set(d['wires'])and 'P0'not in active
    transfer=[];lower=[]
    for k,v in d['breakout'].items():
        x=static[k]
        assert abs(x.data.bevel_depth/K*2-v['d'])<.0001
        compare(x,v['v'],np.eye(4),True)
        key=k+'-A' if k in ('C01','C02')else k
        source=runs[k] if k.startswith('AH')else tails[key]
        transfer.append([k,float(np.min(np.linalg.norm(ends(source)-ends(x)[0],axis=1)))])
    for k,ob in drops.items():
        key={'V1':'CAM-USB','V2':'LDR-24'}.get(k,k)
        transfer.append([key,float(np.min(np.linalg.norm(ends(tails[key])-ends(ob)[1],axis=1)))])
        lower.append([k,float(np.min(np.linalg.norm(ends(active[k])-ends(ob)[0],axis=1)))])
    assert len(transfer)==26 and max(x for k,x in transfer+lower)<.0002,(transfer,lower)
    deck=next(c for c in sc.collection.children if c.name.endswith('Cell 01'))
    items={o['ref']:o for o in deck.all_objects if 'ref'in o and 'stage'in o}
    assert set(items)=={r['id'] for r in d['items']},(len(items),list(items)[:8],set(items)-{r['id'] for r in d['items']})
    assert len(items)==512 and items['M01']['part']=='M01-AXIS-ONLY'
    out=ROOT/'assembly'/'Q1C'
    with (out/'Placement.csv').open(encoding='utf-8-sig')as f:step={r['id']:r for r in csv.DictReader(f)}
    datum=json.loads((out/'Datum.json').read_text(encoding='utf8'))['frame_T']
    assert set(step)==set(items)
    poses=d['poses']
    # Mesh-to-STEP here means body origin and axes, not new STEP tessellation.
    arm=poses['0']
    errs=[]
    for r in d['items']:
        k=r['id'];obj=items[k]
        assert obj.get('part')==step[k]['part']==r['part']
        T=np.array(arm[r['frame']])@np.array(r['T'])
        vertices=np.array(d['parts'][r['part']]['v'])*.0001
        compare(obj,vertices,T)
        M=np.array(obj.matrix_basis);M[:3,3]/=K
        held=np.array(datum[r['frame']])@M
        prior=np.array([[float(step[k][f'T{i}{j}'])for j in range(4)]for i in range(3)])
        errs.append(float(np.max(np.abs(held[:3]-prior))))
    assert max(errs)<.0002,max(errs)
    for k,c in d['wires'].items():
        x=active[k]
        assert abs(x.data.bevel_depth/K-c['r'])<.0001
        compare(x,c['pt'][0],np.array(arm[c['x']]),True)
    # Recheck every keyed channel, also if Blender removed constant spans.
    max_delta=0.;n=0;lead_count=0
    t=[frame(i)for i in d['wire_time']]
    for k,c in d['wires'].items():
        if len(c['pt'])==1:continue
        o=active[k].data
        seq=np.array(c['pt'])
        bag=o.animation_data.action.layers[0].strips[0].channelbags[0]
        curves={(u.data_path,u.array_index):u for u in bag.fcurves}
        assert len(seq)==len(t)
        for i in range(seq.shape[1]):
            for ax in range(3):
                f=curves.get(('splines[0].points[%d].co'%i,ax))
                if f is None:actual=o.splines[0].points[i].co[ax]/K
                else:actual=np.array([f.evaluate(s)for s in t])/K
                max_delta=max(max_delta,float(np.max(abs(seq[:,i,ax]-actual))))
                n+=len(seq)
        lead_count+=1
    assert lead_count==6 and max_delta<.001,(lead_count,max_delta)
    result=dict(revision='Q1-C',top_instances=len(items),max_STEP_pose_error=round(max(errs),8),
        stationary_P0=22,other_upper=29,service_drops=4,animated_runs=lead_count,
        worst_handoff_mm=round(max(x for k,x in transfer+lower),8),
        measured_handoffs=len(transfer+lower),curve_values=n,max_curve_error_mm=round(max_delta,8),
        scope='Saved local meshes in park. Reapply 32 mm T1 lift to local origins for the CAD comparison. Assert sampled channels and centreline endpoints, not manufacturing clearance, electrical continuity or unsampled animation.')
    return result
if __name__=='__main__':
    from workcell_check import check
    check(True)
