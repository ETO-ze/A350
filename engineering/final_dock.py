"""Project unloaded Drive flex onto the existing Q26.1 prelock gauge.

In-memory synthetic stack only. No measured input, adjusted coordinates,
contact reactions, tooling compliance, signed inspection or command output.
"""
from decimal import Decimal as D
from collections import Counter
from .final_coupling import map_pose,workloads,path,saved,filehash,verify,table,data,check,num,peak,IN,OUT,ROOT,B,DT
from .final_tolerance import fk,SIGNS
from a350.fit26 import review
from engineering.q26_gauge_test import synthetic
from scipy.spatial.transform import Rotation
import numpy as np
import math,csv

def synthetic_stack():
    fixture={i:(v if t=='文本'else D(v)) for i,n,t,k,v,r in synthetic()}
    check(not review(fixture)['issues'],'same gauge baseline')
    return fixture

def up(x):
    return D(math.ceil(float(x)*1e6))/D(1000000)
def down(x):return -up(-x)

def inspect(baseline,tool,pos,R):
    # The rack u/v axes correspond to X/Y up to sign at the dock. SIDE
    # is bounded a second way by |translation|/sqrt(2) for any planar axes.
    n=R[:,:,2]
    tilt=np.arctan2(np.linalg.norm(n[:,:2],axis=1),n[:,2])
    yaw=np.arctan2(R[:,1,0],R[:,0,0])
    pre=83.80+pos[:,2]+float(baseline['MC.LO'])*(n[:,2]-1.)
    side=np.max(np.abs(pos[:,:2]),axis=1)
    lower=np.linalg.norm(pos[:,:2],axis=1)/math.sqrt(2)
    a={'PRE.LO':down(min(pre)),'PRE.HI':up(max(pre)),'SIDE':up(max(side)),
       'TILT':up(np.degrees(max(tilt))),'YAW':up(np.degrees(peak(yaw)))}
    value=dict(baseline)
    for k,v in a.items():value[tool+'.'+k]=v
    r=review(value);z=r['tools'][tool]
    problems=[i.partition('.')[2]for i,_ in r['issues']if i.startswith(tool+'.')]
    prelock=z['prelock_mm']
    return dict(max_side_mm=float(a['SIDE']),max_isotropic_floor_mm=num(max(lower)),tilt_deg=float(a['TILT']),
        yaw_deg=float(a['YAW']),pre_lo_mm=float(a['PRE.LO']),pre_hi_mm=float(a['PRE.HI']),
        centre_lower_mm=prelock['centre'][0],centre_upper_mm=prelock['centre'][1],
        R25_lower_mm=prelock['disk_R25'][0],R70_lower_mm=prelock['outer_reference_R70'][0],
        R70_upper_mm=prelock['outer_reference_R70'][1],D04_remaining_mm=z['D04_seat_mm']['remaining'],
        side_excess=int(a['SIDE']>D('.20')),tilt_excess=int(a['TILT']>D('.20')),yaw_excess=int(a['YAW']>D('.25')),
        flags=' '.join(problems),needs_review=int(bool(problems)))

def main():
    verify()
    baseline=synthetic_stack();cases=[];variants=[]
    with (OUT/'Structure/Seam.csv').open(encoding='utf-8-sig')as f:
        seam={(r['path'],r['setup'],r['mesh'],r['tool']):r for r in csv.DictReader(f)
              if r['mode']=='dock' and r['state']=='bare'}
    check(len(seam)==20,'events')
    for name,label in workloads():
        s=path(name)
        with np.load(saved(name,label))as f:
            check(str(f['partition'])==filehash(IN/'Partitions.json')and str(f['source'])==B['paths'][name]['sha256'],'stale')
            for mesh in ('base','fine'):
                u,w=map_pose(f,s,name,label,mesh)
                for j in np.nonzero((s['state'][:-1]==0)&(s['state'][1:]>0))[0]:
                    tool='T'+str(s['state'][j+1]);r=seam[name,label,mesh,tool]
                    check(abs(float(r['t_s'])-j*DT)<1.e-7 and
                          peak(u[j]-[float(r[k+'_mm'])for k in ('dx','dy','dz')])<1.e-8,'seam')
                    c=s['q'][j];v,M=fk(c[None],'none')
                    check(peak(M[0]-np.eye(3))<1.e-7 and
                       peak(v[0]-B['sockets_mm'][tool]-[0,0,.5-B['seam_mm']])<1.e-6,'frame')
                    rec=dict(path=name,load=label,mesh=mesh,tool=tool,t_s=num(DT*j))
                    for model in ('nominal_rigid','unreferenced','ideal_local_reference'):
                        extra=(0.,)if model=='nominal_rigid'else (0.,.005,.01,.02,.05)
                        for bias in extra:
                            q=c[None]+np.deg2rad((SIGNS if bias else SIGNS[:1])*bias)
                            vv,RR=fk(q,'none')
                            delta=vv-v
                            if model=='unreferenced':
                                delta+=u[j]
                                RR=Rotation.from_rotvec(w[j]).as_matrix()@RR
                            gauge=inspect(baseline,tool,delta,RR)
                            trial=dict(**rec,case=model,residual_deg=bias,samples=len(q),**gauge)
                            variants.append(trial)
                            if model=='unreferenced'and not bias:
                                cases.append(trial)
    check(len(cases)==20 and len(variants)==220,'coverage')
    check(all(r['side_excess']and r['max_isotropic_floor_mm']>.20 and r['needs_review']for r in cases),'project SIDE')
    check(all(not r['needs_review']for r in variants if r['case']!='unreferenced'and not r['residual_deg']),'negative controls')
    desc=[]
    for key in ['T1','T2']:
        for kind in ('nominal_rigid','unreferenced','ideal_local_reference'):
            for bias in (0.,.005,.01,.02,.05):
                z=[r for r in variants if r['mesh']=='fine'and r['tool']==key and r['case']==kind and r['residual_deg']==bias]
                if not z:continue
                desc.append(dict(tool=key,case=kind,residual_deg=bias,events=len(z),
                      max_side_mm=max(v['max_side_mm']for v in z),max_tilt_deg=max(v['tilt_deg']for v in z),
                      max_yaw_deg=max(v['yaw_deg']for v in z),min_R70_mm=min(v['R70_lower_mm']for v in z),
                      min_D04_margin_mm=min(v['D04_remaining_mm']for v in z),
                      flagged=sum(v['needs_review']for v in z),issues=' '.join(sorted(set(' '.join(v['flags']for v in z).split())))))
    table('Structure/DockGauge.csv',variants);table('Structure/DockSummary.csv',desc)
    data('Structure/Dock.json',dict(events_per_mesh=10,trial_groups=len(variants),pose_samples=sum(r['samples']for r in variants),
       bare_before_lock=[r for r in desc if r['case']=='unreferenced' and not r['residual_deg']],
       thresholds=dict(SIDE_mm=.20,TILT_deg=.20,YAW_deg=.25,prelock_mm=[0,1.50],D04_seat_max_mm=1.60),
       method='Actual a350.fit26.review with a synthetic gauge-test stack. Load the bare station seam before transfer, propagate plate motion and corner perturbations to A61 and the master face. Round the maximum angle, displacement and PRE bounds outward. D04 at 0.90 mm nominal. Evaluate bounding boxes per job, not a statistical sample. Same rack poses can recur in different jobs.',
       limits='Unreferenced = no station-specific alignment. Ideal reference removes all nominal bare elastic displacements/rotations before applying residual biases. Both are conditional. No station compliance, backlash, load-time contact, stand displacement, physical measurement or controller setting inferred. Envelopes can combine extrema from different corners. R70 is a project screening radius, not the metal disk.',
       sources={k:filehash(ROOT/k)for k in ['a350/fit26.py','a350/dockfit.py','engineering/q26_gauge_test.py',
          'engineering/final_coupling.py','mechanical/Interface/Q26/Gauge/Record.csv','verification/Final/Structure/Seam.csv']}))
    for v in desc:
        if v['case']=='unreferenced'and not v['residual_deg'] or v['case']=='ideal_local_reference'and v['residual_deg']==.01:print(v)
if __name__=='__main__':main()
