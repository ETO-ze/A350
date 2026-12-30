"""Recalculate Q26 tool inertia on the six 10 ms drive paths.

Every fitted gripper, hose, fastener and line in this revision contributes.
Drive cable virtual work stays upstream. Keep the *entire* original 43/28 g
tool allowances as an extra reserve above the explicitly modelled branches.
"""
import csv
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from collections import defaultdict

import numpy as np

from .q26 import DEST,complete,mounted,KITS
from .q26_motion import save
from .q26_store import put
from .c6_rise import fitted
from .c6_load import carrier,b as balance,pressure
from .drive_virtual import scenario,NAMES,DT,grad,frames
from .drive_load import jobkey,cases,read_arrays,force_rows,energy,OUT
from .assist_load import read,stage,forces,delta,D as S48,work_residual
from .dynamics import dynamics,body_data,shift
from .export import writecsv

def corrected():
    six=carrier(6)
    mass=balance.properties(six.items.values())
    assert sum(i.part.code=='P14'for i in six.items.values())==6
    six.parts['P14'].weight=.050
    six.parts['P14']._data=None
    goal=balance.properties(six.items.values())
    tare=balance.properties(carrier(0).items.values())[0]
    assert abs(goal[0]-tare-.300)<1.e-9 and abs(mass[0]-tare-.299842)<1.e-7
    return mass,goal

def assist():
    # Rebuild the published S48 mass table in memory. Leave all archived
    # S48, C6 and Drive results byte-for-byte unchanged.
    values=defaultdict(list)
    for item in read(S48/'Mass.csv'):
        g=item['frame']
        m=float(item['g'])*.001
        h=np.array([float(item[a+'_mm'])for a in 'XYZ'])*.001
        J=np.zeros((3,3))
        J[np.triu_indices(3)]=np.array([float(item['I'+q+'_kgmm2'])for q in ('xx','xy','xz','yy','yz','zz')])*1.e-6
        J+=np.triu(J,1).T
        values[g,int(item['sign'])].append((m,h,J))
    rows=[]
    for (g,s),data in values.items():
        m=sum(v[0]for v in data)
        c=sum(w*h for w,h,_ in data)/m
        u=sum(j+shift(y-c,w)for w,y,j in data)
        rows.append((g,m*s,c,u*s))
    assert len(rows)==6
    return rows

def records(label,entries):
    keys=list(entries[0])
    assert all(list(r)==keys for r in entries)
    writecsv(DEST/(label+'.csv'),keys,[[e[k]for k in keys]for e in entries])

def n(x):return round(float(x),7)

def main():
    parent=fitted()
    before=body_data(parent,t1=0.,arm_wiring=False)
    A,history=complete()
    assembly=mounted(parent,A)
    now=body_data(assembly,t1=0.,arm_wiring=False)
    target=cases()
    b0,b1=corrected()
    values=[]
    for k in KITS:
        change=sum(row[1]*row[-1]for row in history if row[0]==k)
        assert abs(before[k][0]*1000-target[k+'_g'])<1.e-6 and abs((now[k][0]-before[k][0])*1000-change)<1.e-7
        for tag,bank in [('old',before),('Q26',now)]:
            m,c,j=bank[k]
            values.append([tag,k,n(m*1e3),43. if k=='T1'else 28.,*np.round(c*1.e3,6),*np.round(j[np.triu_indices(3)]*1.e6,6)])
    put('Mass','version tool total_g reserve_g X_mm Y_mm Z_mm Ixx_kgmm2 Ixy_kgmm2 Ixz_kgmm2 Iyy_kgmm2 Iyz_kgmm2 Izz_kgmm2',values)
    ref={(x['path'],x['setup'],x['axis']):float(x['peak_Nm'])for x in read(OUT/'Torque.csv')if x['model']=='Drive'}
    helped={(x['path'],x['setup']):float(x['peak_Nm'])for x in read(S48/'Torque.csv')}
    assert len(ref)==606 and len(helped)==101
    hard=assist()
    torques=[]
    summaries=[]
    pressure_rows=[]
    support=[]
    with TemporaryDirectory()as tmp:
        out=Path(tmp)
        for i,name in enumerate(NAMES):
            job=scenario(i)
            q=np.radians([x.q for x in job.frames])
            matrices=np.array([frames(x.q)for x in job.frames])
            v=grad(q)
            drive=read_arrays(name,'fine')
            w=drive['new']
            assert np.array_equal(q,drive['angles'])
            t,g,e=delta(hard,q)
            assert work_residual(t,v[:,:2],e)<2.e-5
            _,_,d,m=stage(q[:,1])
            gas=forces(d,m,v[:,1]*m)
            def solve(bodies):
                snap={}; work={}
                with redirect_stdout(io.StringIO()):
                    result=dynamics(None,job,bodies=bodies,fs=matrices,output=out,work=work,trace=snap,stride=len(job.frames))
                snap['delta']=work['delta_mech_J']
                assert abs(work['residual_J'])<.002
                return snap,result
            orig,_=solve({k:before[k]for k in KITS})
            alt,_=solve({k:now[k]for k in KITS})
            if name!='T2':
                ride=balance.path(job)
                z,res,tr=pressure(ride,b1)
                pressure_rows.append([name,*map(n,z),n(res),*tr])
            options=[x for x in target['cases']if x['path']==name]
            if name!='T2':
                extra=next(x for x in options if x['setup']=='6xP14')
                options.append(dict(**{**extra,'setup':'6x50g','net_g':300.,'gross_g':n(b1[0]*1.e3)}))
            for meta in options:
                label=meta['setup']
                same=label=='6x50g'
                old='6xP14'if same else label
                with np.load(jobkey(name,old))as z:
                    assert np.array_equal(q,z['q'])
                    base={h:z[h]for h in ('torque','gravity','kinetic','delta')}
                stock=base['torque']+w[:,:6]
                delta_j=np.max(abs(stock),axis=0)
                for axis,peak in enumerate(delta_j,1):assert abs(peak-ref[name,old,'J'+str(axis)])<1.e-6
                assert abs(np.max(abs(stock[:,1]+t[:,1]-gas['model']))-helped[name,old])<1.e-6
                combined={h:base[h]+alt[h]-orig[h]for h in base}
                if same:
                    other,results=solve({**now,'loadT1':b1})
                    for k0 in base:
                        # Direct independent solution at 300.000 g, and direct
                        # reconstruction of the original 299.842 g check item.
                        if k0=='torque':assert np.max(abs(combined[k0]-other[k0]))<.001
                    combined=other
                    qc=results[-1]
                    assert qc[0]=='QC'
                    support.append([name,'6x50g',n(b1[0]*1000.),qc[3],qc[8],qc[9],qc[10]])
                loaded=combined['torque']+w[:,:6]
                gravity=combined['gravity']+w[:,6:12]
                err=float(energy(loaded,v,w,combined)[-1])
                unpowered=loaded[:,:2]+t
                u=unpowered[:,1]
                trial=loaded.copy()
                trial[:,:2]=unpowered
                trial[:,1]-=gas['model']
                trial_g=gravity.copy()
                trial_g[:,:2]+=g
                trial_g[:,1]-=gas['reference']
                for tag,vals,v0 in [('Q26',loaded,gravity),('Q26+S48',trial,trial_g)]:
                    torques.extend(force_rows(meta,tag,job,vals,v0,v))
                weak=u-gas['low'];strong=u-gas['high']
                summaries.append(dict(path=name,rig=meta['rig'],setup=label,net_g=meta['net_g'],
                  gross_g=meta['gross_g'],J2_base_Nm=None if same else n(delta_j[1]),
                  J2_Nm=n(max(abs(loaded[:,1]))),paired_loss_Nm=n(max(abs(u))),
                  paired_Nm=n(max(abs(trial[:,1]))),paired_weak_Nm=n(max(abs(weak))),
                  paired_strong_min_Nm=n(min(strong)),paired_strong_max_Nm=n(max(strong)),
                  J2_rms_Nm=n(np.mean(loaded[:,1]**2)**.5),work_error_J=err))
                if name=='R350'and same:
                    trace=np.column_stack((np.arange(len(q))*.01,np.degrees(q[:,1]),d,loaded,trial[:,1],weak,strong,u))
                    put('Rated','t_s J2_deg gap_mm J1 J2 J3 J4 J5 J6 S48_assist S48_weak S48_strong S48_loss',np.round(trace,7))
            print(name,len(summaries),summaries[-1],flush=True)
    assert len(torques)==1272 and len(summaries)==106 and len(support)==5
    records('Torque',torques)
    records('Shoulder',summaries)
    put('QC300','path setup gross_g twist_Nm bend_Nm radial_N axial_N',support)
    put('Grip300','path abs_x_mm abs_y_mm fz_max_N fz_min_N shear_normal_max one_hook_min_N one_hook_max_N point_min_N shear_N twist_Nmm residual t_s dx_mm dy_mm yaw_deg',pressure_rows)
    coarse=[x for x in torques if x['model']=='Q26']
    def worst(data):return min(data,key=lambda r:r['ref_over_scaled']or 1.e6)
    def exact(data):return next(r for r in data if r['path']=='R350'and r['setup']=='6x50g')
    v=dict(cases=len(summaries),T1_g=values[1][2],T2_g=values[-1][2],
         top=worst(coarse),paired_top=worst([z for z in torques if z['model']!='Q26']),
         rated=exact(summaries),weak_max=max(r['paired_weak_Nm']for r in summaries),
         worst_negative=min(r['paired_strong_min_Nm']for r in summaries),
         g_equiv='6 x 50.000 g uniform P14 geometry; 101 prior distributions plus five exact-mass checks. W01E for R350.',
         assumptions='Upstream Drive cable model fixed. Original T1 43 g and T2 28 g reserves retained in full. Rotor/hose elasticity and friction, real part errors, impacts, thermal and brake capacity excluded. S48 is the conditional 85 N selection, not interchangeable with the stock controller.')
    save(DEST/'Loads.json',v)
    print('target',v['rated'],v['top'],flush=True)
if __name__=='__main__':main()
