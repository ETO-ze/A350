"""Check serialized F-curves against the controller reference at each edit sample."""
from pathlib import Path
import numpy as np,csv,json,bpy
from math import degrees
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'simulation'/'data'
def rows(name):
    with (DATA/name).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def main():
    b99=Path(bpy.data.filepath).name=='A350-B99-Station.blend'
    assert b99 or Path(bpy.data.filepath).name=='A350-Station-Vision.blend'
    track=rows('cycle.csv');source='B99.csv' if b99 else 'edl.csv'
    table=rows(source)
    edl=[r for r in table if r['motion_s']!='']
    t=np.array([int(r['tick'])for r in track])
    samples=np.array([float(r['blend_frame'])for r in edl])
    motion=np.array([float(r['motion_s'])for r in edl])
    assert len(t)==10897 and np.array_equal(t,np.arange(10897))
    assert np.all(np.diff(samples)>0)
    if b99:
        assert len(edl)==388 and len(table)==742 and len({r['shot']for r in table})==8
        assert [int(r['frame'])for r in edl]==list(range(354,742))
        assert np.array_equal(samples,737+np.arange(388))
        assert np.abs(motion*100-(2944+4*np.arange(388))).max()<.00001
    else:
        assert len(edl)==1262 and samples[-1]==2725
    assert np.abs(samples-1-25*motion).max()<.00015
    curves=[];errors=[]
    for j in range(1,7):
        ob=next(o for o in bpy.context.scene.objects if o.name.startswith(f'J{j}   |  ')and 'axis'in o)
        axis='XYZ'.index(ob['axis'][1]);sgn=-1 if ob['axis'][0]=='-'else 1
        tracks=ob.animation_data.action.layers[0].strips[0].channelbags[0]
        f=next(w for w in tracks.fcurves if w.data_path=='rotation_euler'and w.array_index==axis)
        actual=np.array([degrees(f.evaluate(v))*sgn for v in samples])
        ref=np.interp(4*(samples-1),t,[float(p['J'+str(j)])for p in track])
        errors.append(np.abs(actual-ref));curves.append(len(f.keyframe_points))
    err=np.array(errors)
    report=dict(frames=len(samples),shots=len(set(r['shot']for r in edl)),points_per_axis=curves,
      fps=25,model_seconds=108.96,file_seconds=len(table)/25.,
      max_deg_by_joint=err.max(axis=1).round(7).tolist(),rms_deg=round(float(np.sqrt((err**2).mean())),8),
      reference=f'Saved joint F-curves sampled at {source} blend_frame versus cycle.csv linearly interpolated at 10 ms.')
    if b99:
        report.update(assembly_frames=354,all_shots=8,first_tick=2944,last_tick=4492)
    print(report)
    assert err.max()<.02 and report['shots']==(5 if b99 else 21)
    (ROOT/'verification'/('FilmB99.json'if b99 else'Studio.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':main()
