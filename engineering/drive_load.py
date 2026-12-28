"""Six-axis Drive screening. Build bare loads independently, then add motion of the new dress.

The old total is reconstructed with a second formulation. All published earlier
peaks and events must still match. Cached SI arrays live under build only.
"""
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from pathlib import Path
import io,json,sys
import numpy as np
from a350 import spec as s
from a350.job import DT
from a350.vision import write as dump
from .drive_virtual import CACHE,NAMES,scenario,grad,frames,TIP
from .drive_material import OUT,TOTAL,LUMPED,Material,GRAMS
from .qc_request import read,write
from .dynamics import body_data,dynamics
from .c6_rise import fitted
from .c6_load import samples
from .balance_load import builds
AXES=['J'+str(i)for i in range(1,7)]
REF=np.array(s.REFERENCE_NM)
FACTOR=1.4
def archived():
    a={}
    for folder in ('mechanical/C6','mechanical/Reach','wiring/Wrist'):
        for row in read(s.ROOT/folder/'Loads'/'Forces.csv')[1:]:
            if folder.endswith('Reach'):row=['R350',*row]
            path,label,axis,*rest=row
            key=('studio'if path=='film'else path,label,axis)
            assert key not in a
            a[key]=rest
    assert len(a)==700
    return a
def plans():
    for label,net,body in samples():
        yield 'C6'if net else'C6-offset',label,net,body
    for label,net,body in builds():
        yield 'B99'if 'B99'in label else'P1',label,net,body
def jobkey(name,label):return CACHE/('bare-'+name+'-'+label+'.npz')
def base():
    CACHE.mkdir(exist_ok=True,parents=True)
    b=archived()
    A=fitted();old=body_data(A,t1=0.)
    bare=body_data(A,t1=0.,arm_wiring=False)
    diff=sum(old[k][0]-bare[k][0]for k in old)
    assert abs(diff*1.e3-LUMPED)<1.e-8
    options=list(plans());counts=0;records=[]
    with TemporaryDirectory(prefix='a350-compare-')as d:
        for i,name in enumerate(NAMES):
            job=scenario(i)
            F=np.array([frames(f.q)for f in job.frames])
            Q=np.radians([f.q for f in job.frames])
            if i==1:assert all(f.held!='T1' for f in job.frames)
            print('start',name,len(Q),flush=True)
            for family,label,net,body in (options if i!=1 else [('T2','sheet',60.,bare['loadT2'])]):
                def solve(B):
                    W={};v={}
                    bodyset=B if i==1 else {**B,'loadT1':body}
                    with redirect_stdout(io.StringIO()):
                        results=dynamics(A,job,bodies=bodyset,output=Path(d),fs=F,work=W,
                                         stride=len(Q),trace=v)
                    return results,v,W
                rows,v,w=solve(old)
                if i!=1:
                    for axis,model,*values in rows:
                        check=b.pop((name,label,axis))
                        assert model==check[0] and values[-1]==check[-1],(name,label,axis)
                        assert max(abs(np.array(values[:-1])-np.array(check[1:-1],float)))<1.e-8
                        counts+=1
                _,u,t=solve(bare)
                assert max(abs(w['residual_J']),abs(t['residual_J']))<.002
                np.savez(jobkey(name,label),q=Q,prev=v['torque'],prev_g=v['gravity'],
                         **u,delta=t['delta_mech_J'])
                records.append(dict(path=name,rig=family,setup=label,net_g=None if net is None else
                    round(float(net),7),gross_g=round(body[0]*1000,7),cg_mm=np.round(body[1]*1000,7).tolist()))
            print('verified',name,counts,flush=True)
    assert not b and len(records)==101
    dump(CACHE/'base.json',dict(cases=records,old_rows=counts,removed_g=round(diff*1.e3,6),
        T1_g=round(bare['T1'][0]*1000,7),T2_g=round(bare['T2'][0]*1000,7)))


def read_arrays(name,grade):
    with np.load(CACHE/(grade+'-'+name+'.npz'))as m:return dict(m)
def rounded(x,d=7):return round(float(x),d)
def rms(x):return np.sqrt(np.mean(x*x,axis=0))
def force_rows(meta,tag,job,T,G,speed):
    peak=np.argmax(np.abs(T),axis=0)
    result=[]
    for i,k in enumerate(peak):
        t=T[k,i]
        r=speed[:,i]*30/np.pi
        stationary=abs(r)<.01
        scaled=abs(t)*FACTOR
        result.append(dict(path=meta['path'],rig=meta['rig'],setup=meta['setup'],model=tag,
            axis=AXES[i],motor=s.MODELS[i],peak_Nm=rounded(abs(t)),direction=1 if t>0 else-1,
            gravity_at_peak_Nm=rounded(G[k,i]),inertia_at_peak_Nm=rounded(t-G[k,i]),
            gravity_peak_Nm=rounded(max(abs(G[:,i]))),rms_Nm=rounded(rms(T[:,i])),
            scaled_Nm=rounded(scaled),ref_Nm=float(REF[i]),ref_over_scaled=rounded(REF[i]/scaled)if scaled else None,
            ref_minus_scaled_Nm=rounded(REF[i]-scaled),t_s=rounded(k*DT,2),event=job.frames[k].action,
            rpm_at_peak=rounded(r[k]),max_abs_rpm=rounded(max(abs(r))),
            near_zero_peak_Nm=rounded(max(abs(T[stationary,i])))if stationary.any()else None,
            near_zero_samples=int(sum(stationary))))
    return result
def energy(torque,speed,wires,b):
    P=torque*speed
    K=b['kinetic']+wires[:,12]
    H=wires[:,12]+wires[:,13]
    U=float(b['delta']+H[-1]-H[0])
    up=np.clip(P,0.,None).sum(1)
    down=np.clip(-P,0.,None).sum(1)
    plus,minus=(np.trapezoid(x,dx=DT)for x in (up,down))
    residual=plus-minus-U
    assert abs(residual)<.002,residual
    return [len(P),*np.round([max(K),max(up),max(down),plus,minus,U,residual],9)]
def cases():
    b=json.loads((CACHE/'base.json').read_bytes())
    assert len(b['cases'])==101 and b['old_rows']==700 and b['removed_g']==LUMPED
    return b
def compare_grid(name,m):
    variants=[]
    for grade in ('survey','tight'):
        w=read_arrays(name,grade)
        assert np.array_equal(m['angles'],w['angles'])
        err=np.abs(m['new']-w['new'])
        for j in range(6):
            k=err[:,j].argmax()
            variants.append([name,grade,AXES[j],*np.round([err[k,j],rms(err[:,j]),
                err[:,j+6].max(),k*DT,m['new'][k,j],w['new'][k,j]],9)])
    return variants
def paired(m):
    x=m['new'];w=m['extra'];q=m['angles']
    # Remove only the off-chart derivative of the non-travelling joint
    # as a numerical sensitivity. Its work is zero on the allowed paths.
    yaw=q[:,3]!=0.
    drop=np.zeros((len(q),6))
    drop[yaw,2]=x[yaw,15];drop[~yaw,3]=x[~yaw,16]
    assert abs(drop*grad(q)).max()<1.e-6
    return [('Drive',x),('same690',x*(LUMPED/TOTAL)),('tip690',x+w)],drop
def save_dict(k,rows):
    keys=list(rows[0])
    assert all(list(v)==keys for v in rows)
    write(OUT/(k+'.csv'),keys,[list(v.values())for v in rows])
def worst(rows):return min(rows,key=lambda z:z['ref_over_scaled']or 1.e10)
def summary(rows):
    return [dict(sampled=max((r for r in rows if r['axis']==a),key=lambda r:r['peak_Nm']),
            held=max((r for r in rows if r['axis']==a),key=lambda r:r['near_zero_peak_Nm']or 0.),
            cycle=max((r for r in rows if r['axis']==a),key=lambda r:r['rms_Nm']))for a in AXES]
def lead(rows):
    return {key:worst([r for r in rows if r['model']==key])
        for key in ('previous','Drive','same690','tip690')}
def report():
    OUT.mkdir(parents=True,exist_ok=True)
    data=cases();loads=data['cases'];verification={};fmax=0.;gmax=0.
    for level in ('survey','fine','tight'):
        v=json.loads((CACHE/(level+'.json')).read_bytes())
        assert len(v['charts'])==7 and 'P2-W01E'in[c['route']for c in v['charts']]
        assert list(v['jobs'])==list(NAMES)
        verification[level]=v
    scales=Material(9.)
    assert len(scales.items)==151 and sum(scales.count.values())==verification['fine']['points']
    assert abs(sum(GRAMS.values())-TOTAL)<1.e-7
    groups=[]
    for k,v in scales.weights.items():
        c=np.average(scales.reference[k],axis=0,weights=v)
        groups.append([k,len(v),rounded(v.sum()*1000),*np.round(c,6)])
    write(OUT/'Groups.csv','group points grams x_mm y_mm z_mm'.split(),groups)
    print('base',len(loads),'files',flush=True)
    rows=[];works=[];conv=[];sens=[];traces={}
    for i,name in enumerate(NAMES):
        m=read_arrays(name,'fine')
        q=m['angles']
        job=scenario(i);omega=grad(q)
        assert np.array_equal(q,np.radians([t.q for t in job.frames]))
        assert len(q)==verification['fine']['jobs'][name]['samples']
        assert np.max(abs(sum(m[k]for k in scales.weights)-m['new']))<1.e-11
        conv.extend(compare_grid(name,m))
        waves,drop=paired(m)
        assert max(abs(m['new'][:,6]-m['P1'][:,6]))<1.e-10
        for meta in loads:
            if meta['path']!=name:continue
            label=meta['setup']
            with np.load(jobkey(name,label)) as g:b=dict(g)
            assert np.array_equal(q,b['q'])
            fmax=max(fmax,np.max(abs(b['prev']-b['torque']-m['old'][:,:6])))
            gmax=max(gmax,np.max(abs(b['prev_g']-b['gravity']-m['old'][:,6:12])))
            rows.extend(force_rows(meta,'previous',job,b['prev'],b['prev_g'],omega))
            for tag,z in waves:
                t=b['torque']+z[:,:6]
                grav=b['gravity']+z[:,6:12]
                rows.extend(force_rows(meta,tag,job,t,grav,omega))
                works.append([name,meta['rig'],label,tag,*energy(t,omega,z,b)])
                if tag=='Drive':
                    for j in (2,3):
                        b0=max(abs(t[:,j]));b1=max(abs(t[:,j]-drop[:,j]))
                        sens.append([name,meta['rig'],label,AXES[j],*np.round(
                           [max(abs(drop[:,j])),b0,b1,abs(b0-b1)],8)])
                    if label=='6xP14'and name in ('studio','R350'):
                        traces[name]=np.column_stack([np.arange(len(q))*DT,t,grav,z[:,:6],b['prev'],omega*30/np.pi])
        print(name,len(rows),len(works),fmax,gmax,flush=True)
    assert fmax<.00001 and gmax<1.e-10
    assert len(rows)==2424 and len(works)==303 and len(conv)==72
    assert max(v[3]for v in conv)<.01
    for name,v in traces.items():
        write(OUT/(name+'.csv'),['time_s']+[a+'_'+tag for tag in
            ('Nm','gravity_Nm','dress_Nm','previous_Nm','rpm')for a in AXES],np.round(v,7))
    save_dict('Torque',rows)
    save_dict('Payload',[dict(path=v['path'],rig=v['rig'],setup=v['setup'],net_g=v['net_g'],gross_g=v['gross_g'],
              **dict(zip(('x_mm','y_mm','z_mm'),v['cg_mm'])))for v in loads])
    write(OUT/'Energy.csv','path rig setup model samples K_max_J pos_W neg_abs_W pos_J neg_abs_J delta_J residual_J'.split(),works)
    write(OUT/'Resolution.csv','path against axis max_abs_Nm rms_delta_Nm max_gravity_delta_Nm t_worst_s fine_Nm other_Nm'.split(),conv)
    write(OUT/'Elbow.csv','path rig setup axis largest_dropped_term_Nm peak_Nm alternative_peak_Nm difference_Nm'.split(),sens)
    dump(OUT/'Grid.json',verification)
    use=[r for r in rows if r['model']=='Drive']
    subsets={'ordinary':[r for r in use if r['path']!='R350'and r['rig']!='C6-offset'],
             'R350':[r for r in use if r['path']=='R350'and r['rig']!='C6-offset']}
    envelopes=[];summary_rows={}
    for kind,u in subsets.items():
        for item in summary(u):
            w=item['sampled'];r=item['cycle'];h=item['held']
            envelopes.append([kind,w['axis'],w['motor'],w['peak_Nm'],w['scaled_Nm'],w['ref_Nm'],
                w['ref_minus_scaled_Nm'],w['path'],w['setup'],w['event'],w['t_s'],r['rms_Nm'],r['path'],r['setup'],
                h['near_zero_peak_Nm'],h['path'],h['setup']])
        summary_rows[kind]=lead([r for r in rows if (r['path']=='R350')==(kind=='R350')and r['rig']!='C6-offset'])
    write(OUT/'Envelope.csv',('scope axis motor peak_Nm scaled_Nm ref_Nm ref_minus_scaled_Nm path setup event t_s '
         'highest_rms_Nm rms_path rms_setup near_zero_Nm near_zero_path near_zero_setup').split(),envelopes)
    summary_rows.update(C6=lead([r for r in rows if r['rig']=='C6']),offset=lead([r for r in rows if r['rig']=='C6-offset']))
    results=dict(scope='Design estimates only. P1/B99/C6 and 60 g sheet. E offset mass is a numerical stress test. R350 requires the W01E proof fixture and P2-specific geometry. No thermal, braking, bearing, friction, pressure, snag, wire stiffness or safety approval.',
        points=sum(scales.count.values()),stations=len(scales.items),pose_deg=scales.standard.round(8).tolist(),
        distributed_g=TOTAL,previous_g=LUMPED,tip_frame6_mm=TIP.tolist(),tool_T1_g=data['T1_g'],tool_T2_g=data['T2_g'],
        samples=sum(j['samples']for j in verification['fine']['jobs'].values()),
        cases=len(loads),matched_earlier_rows=data['old_rows'],discrete_difference_Nm=rounded(fmax,12),
        gravity_difference_Nm=rounded(gmax,14),max_abs_residual_J=max(abs(v[-1])for v in works),
        grid_peak_difference_Nm={k:max(r[3]for r in conv if r[1]==k)for k in ('survey','tight')},
        off_chart_max_Nm=max(r[4]for r in sens),off_chart_peak_shift_Nm=max(r[-1]for r in sens),
        summary=summary_rows)
    dump(OUT/'Summary.json',results)
    for k,v in summary_rows.items():
        for model,r in v.items():print(k,model,r['axis'],r['setup'],r['peak_Nm'],r['scaled_Nm'],r['ref_minus_scaled_Nm'])
if __name__=='__main__':
    if len(sys.argv)==1 or 'base'in sys.argv:base()
    if len(sys.argv)==1 or 'table'in sys.argv:report()
