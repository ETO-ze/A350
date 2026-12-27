"""Check reloaded C6 file geometry, screw leads, image boundaries and service motion."""
from pathlib import Path
import sys,tempfile,json,math
sys.path.insert(0,str(Path(__file__).parent))
from b99_check import read_copy,compare,coverage
from c6_scene import SERVICE,CYCLE,classify,K,V,mat4,getdata,ROOT
from mathutils import Matrix

def run(folder):
    sc,report=read_copy(folder,'A350-C6.blend')
    assert sc.frame_end==CYCLE
    report['camera_margin']=coverage(sc)
    packet=getdata('C6')
    items={o['ref']:o for o in sc.objects if o.get('build')=='C6'}
    assert len(items)==37
    checks=[]
    verts={k:v for k,v in items.items()if v.get('service_step')}
    assert len(verts)==31
    by={r['id']:r for r in packet['items']}
    for f in (1,410,CYCLE):
        sc.frame_set(f)
        for k,o in items.items():
            d=by[k];p=mat4(d['T'])
            if d['frame']=='0':p.translation-=V((-56.,217.,0.))
            else:
                i=classify(k);p.translation.z+=K*40.
                if f==410:p.translation.z+=K*SERVICE[i][4]
            if f==410 and o.get('thread_pitch_mm'):
                # The total lift phase releases an integer number of turns.
                assert abs(o.rotation_euler.z/(2*math.pi)-SERVICE[i][5]/SERVICE[i][6])<1e-5
                # Float32 keyframes round 12 turns to a few microradians.
                diff=o.matrix_world.to_quaternion().rotation_difference(p.to_quaternion())
                assert abs(math.sin(diff.angle*.5))<.001
                checks.append((p.translation-o.matrix_world.translation).length/K)
            else:compare(o.matrix_world,p,checks)
    max_rev=0.;dz={};stack=[];last={}
    for f in range(1,CYCLE//2+1):
        sc.frame_set(f)
        for k,o in verts.items():
            j=classify(k);_,t,u,v,h,full,pitch=SERVICE[j]
            lift=o.location.z/K-by[k]['T'][2][3]
            assert lift>=last.get(k,0.)-.00005
            last[k]=lift
            if full and f<=u:
                err=abs(lift-o.rotation_euler.z*pitch/(2.*math.pi))
                max_rev=max(err,max_rev)
                assert err<.00005
            dz[k]=lift
        # A group above another must never approach it during removal.
        group=[next(dz[k] for k in dz if classify(k)==i)for i in range(8)]
        assert all(a>=b-.0001 for a,b in zip(group,group[1:]))
        assert all(abs(v-group[classify(k)])<.0001 for k,v in dz.items())
        stack.append(dz.copy())
    for f in range(CYCLE//2+1,CYCLE+1):
        sc.frame_set(f)
        for k,o in verts.items():
            n=max(1,CYCLE-f)
            assert abs((o.location.z/K-by[k]['T'][2][3])-stack[n-1][k])<.0001
    report.update(poses_checked=len(checks),max_position_delta_mm=max(checks),max_thread_delta_mm=max_rev,
        bodies=len(items),moving=len(verts),service_groups=8,
        scope='CAD transforms, frame boundary, group lift order and nominal screw pitch. Local W01 coupon only. No hands, tool dynamics, thread contact or preload.')
    print(report,flush=True)
    (ROOT/'mechanical'/'C6'/'Blender.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='a350-c6-read-')as folder:run(folder)
