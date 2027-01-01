"""Independent inverse calculation on Q26.1, including two passive S48 rods.

Run offline with python -m engineering.final_inverse. No live robot interface.
Compare against the prior CAD/finite-difference solution, not against a copy
of the MuJoCo result. CSV keys are matched exactly before any comparisons.
"""
from .final_model import *
from collections import Counter

CACHE=ROOT/'build/Final'
AXES=['J'+str(i)for i in range(1,7)]
COLUMNS=['twist_Nm','bend_Nm','radial_N','axial_N']
NOMINAL_LIFT={'T1':3,'T2':4}

def events(s):
    prev=s['state'][:-1].astype(int)
    after=s['state'][1:].astype(int)
    n=s['name'];rows=[]
    b=B['paths'][n]
    ids=np.flatnonzero(prev!=after)+1
    seq=[]
    check(np.all(np.isin(s['signals'],[0,1,2,4,8])),n,'simultaneous commands')
    for i in ids:
        a,c=int(prev[i-1]),int(after[i-1])
        t=max(a,c)
        tool='T1' if t in (1,3)else'T2'
        lookup={(0,1):'confirm_id',(0,2):'confirm_id',(1,0):'withdraw',(2,0):'withdraw',
                (1,3):'verify_grip',(2,4):'verify_grip',(3,1):'unload',(4,2):'vent'}
        evt=str(s['events'][i]);check(evt==lookup.get((a,c)),n,i,evt,a,c)
        seq.append((a,c))
        if 0 in (a,c):
            ref=np.array(B['sockets_mm'][tool])+[0,0,B['lock_gap_mm']if a==0 else 0]
            max_xy,max_z,signal=1e-6,.0001,int(c==0)
        else:
            ref=np.array(b['pick'if c>a else'drop'][tool])+[0,0,B['tcp_mm'][tool]]
            # Placement carries a commanded offset, including the seating test.
            max_xy,max_z,signal=.55,.001,4*int(c==4)
        err=s['wrist_mm'][i]-ref
        xy=float(np.linalg.norm(err[:2]))
        r=peak(np.degrees(s['v'][i]))
        check(s['signals'][i]==signal and r<.05,n,i,'transition',signal,r)
        check(xy<=max_xy and abs(err[2])<max_z,n,i,tool,ref,err)
        rows.append(dict(path=n,t_s=num(i*DT),event=evt,tool=tool,old=a,new=c,command=signal,
                         xy_offset_mm=num(xy),z_offset_mm=num(err[2]),max_speed_deg_s=num(r)))
    want=[]
    for tool in ([2]if n=='T2'else[1]if n in ('T1','R350')else[1,2]):
        want.extend([(0,tool),(tool,tool+2),(tool+2,tool),(tool,0)])
    check(seq==want,n,seq,want)
    for st,t in [(3,0),(4,4)]:
        ii=s['state']==st
        check((s['signals'][ii]==t).all()and peak(np.r_[s['jaw_mm'][ii],0])<1e-10,n,st,'uncommanded release')
    return rows

def geometry(s):
    """Wrist Jacobian scaled in metres by 0.35 m, and projection of TCPs."""
    n=s['n']
    return dict(pos=np.empty((n,3)),rot=np.empty((n,3,3)),
                jac=np.empty((n,6,6)),wrench=np.zeros((n,6)),
                payload=np.zeros((n,6)),roundtrip=np.zeros((n,6)))

def solve(s,gas,ex,label,T,H,geo=None,subset=False):
    q,v,a,k=ex
    for st in ([3] if subset else np.unique(s['state'])):
        st=int(st)
        m=get_model(gas,st,label)
        d=mj.MjData(m)
        wrist=m.site('Wrist').id
        seam=m.site('Seam').id
        t=m.body('tool').id if st else None
        load=m.body('payload').id if st>=3 else None
        # Model contains no actuators, stops, friction or constraints.
        jp=np.empty((3,m.nv));jr=jp.copy()
        for i in np.flatnonzero(s['state']==st):
            d.qpos[:]=q[i]
            d.qvel[:]=v[i]
            d.qacc[:]=a[i]
            mj.mj_inverse(m,d)
            T[i]=d.qfrc_inverse
            if geo is not None:
                geo['pos'][i]=d.site_xpos[wrist]
                geo['rot'][i]=d.site_xmat[wrist].reshape(3,3)
                mj.mj_jacSite(m,d,jp,jr,wrist)
                geo['jac'][i,:3]=jp/.35;geo['jac'][i,3:]=jr
                if t:
                    mj.mj_rnePostConstraint(m,d)
                    # Spatial wrench in world axes about the root subtree COM.
                    geo['wrench'][i]=d.cfrc_int[t]
                    geo['wrench'][i,:3]+=np.cross(d.subtree_com[m.body_rootid[t]]-d.site_xpos[seam],d.cfrc_int[t,3:])
                    if load:
                        geo['payload'][i]=d.cfrc_int[load]
                        origin=d.xpos[load]
                        geo['payload'][i,:3]+=np.cross(d.subtree_com[m.body_rootid[load]]-origin,d.cfrc_int[load,3:])
                d.qfrc_applied[:]=T[i]
                mj.mj_forward(m,d)
                geo['roundtrip'][i]=d.qacc-a[i]
                d.qfrc_applied[:]=0
            d.qvel[:]=0
            d.qacc[:]=0
            mj.mj_inverse(m,d)
            H[i]=d.qfrc_inverse
    def project(x):
        y=x[:,:6].copy()
        if gas:y[:,1]+=x[:,6]*(k-1.)+x[:,7]*k
        return y
    return project(T),project(H)

def verify_geometry(s,g,qc):
    name=s['name'];n=s['n']
    rot=Rotation.from_euler('Z',-s['yaw_deg'][:,None],degrees=True).as_matrix()@Rotation.from_euler('X',-90,degrees=True).as_matrix()
    roll=s['events']=='inspect'
    if roll.any():
        # Job.inspect explicitly rolls the bare coupler around J4 at constant
        # wrist position. Its stored planar yaw is not a full attitude.
        q=s['q'][roll]
        check(name=='studio' and len(q)==480 and not np.any(s['state'][roll]),'bare roll only')
        check(abs(max(q[:,3])-np.radians(20))<1e-10 and abs(min(q[:,3])-np.radians(-12))<1e-10,'J4 roll')
        M=Rotation.from_euler('ZXY',np.column_stack((-q[:,0],q[:,1]+q[:,2],q[:,3]))).as_matrix()
        rot[roll]=M@Rotation.from_euler('XY',q[:,4:]).as_matrix()
    singular=np.linalg.svd(g['jac'],compute_uv=False)
    cond=singular[:,0]/singular[:,-1]
    pos=g['pos']*1000
    radius=np.linalg.norm(pos[:,:2],axis=1)
    deg=np.degrees(s['q'])
    clearance=np.minimum(deg-LIM[:,0],LIM[:,1]-deg)
    speed=np.abs(np.degrees(s['v']))/RATE
    acc=np.abs(np.degrees(s['a']))/ACC
    xerr=peak(pos-s['wrist_mm']);rerr=peak(rot-g['rot'])
    check(xerr<1.e-6 and rerr<1.e-8 and peak(g['roundtrip'])<1e-7,name,xerr,rerr,peak(g['roundtrip']))
    check(np.min(clearance)>0 and np.min(singular)>1e-4 and np.max(radius)<B['radius_mm']+.00001,name,clearance.min(),radius.max())
    w=g['wrench']
    axis=g['rot'][:,:,1]
    twist=(w[:,:3]*axis).sum(axis=1)
    axial=(w[:,3:]*axis).sum(axis=1)
    bend=np.linalg.norm(w[:,:3]-axis*twist[:,None],axis=1)
    radial=np.linalg.norm(w[:,3:]-axis*axial[:,None],axis=1)
    metric=dict(zip(COLUMNS,map(peak,[twist,bend,radial,axial])))
    qc_delta=max(abs(metric[k]-float(qc[name][k]))for k in COLUMNS)if name in qc else None
    summary=dict(path=name,samples=n,radius_mm=num(max(radius)),angle_margin_deg=num(clearance.min()),
                 speed_fraction=num(speed.max()),accel_fraction=num(acc.max()),min_sigma=num(np.min(singular)),
                 max_cond=num(max(cond)),max_cond_s=num(DT*np.argmax(cond)),fk_mm=xerr,rot_matrix_error=rerr,
                 inverse_forward_error_rad_s2=peak(g['roundtrip']),**metric,qc_max_abs_delta=qc_delta)
    axes=[]
    for j,ax in enumerate(AXES):
        axes.append(dict(path=name,axis=ax,min_deg=num(min(deg[:,j])),max_deg=num(max(deg[:,j])),
            margin_deg=num(min(clearance[:,j])),speed_deg_s=num(max(speed[:,j])*RATE[j]),
            speed_ratio=num(max(speed[:,j])),accel_deg_s2=num(max(acc[:,j])*ACC[j]),accel_ratio=num(max(acc[:,j])),
            at_speed_s=num(DT*np.argmax(speed[:,j])),at_accel_s=num(DT*np.argmax(acc[:,j]))))
    return summary,axes

def table_index(p,keys):
    rows=read(p);result={tuple(r[k]for k in keys):r for r in rows}
    check(len(result)==len(rows),p,'duplicate')
    return result

def solve_case(s,tag,label,x,h,ref):
    out=[]
    for j,ax in enumerate(AXES):
        r=ref.pop((s['name'],label,tag,ax))
        i=np.argmax(abs(x[:,j]))
        z=abs(s['v'][:,j]*30/np.pi)<.01
        p=abs(x[i,j]);lim=REF[j]
        check(lim==float(r['ref_Nm'])and r['motor']==B['actuators'][j],r,'module')
        obs={'peak_Nm':p,'gravity_peak_Nm':peak(h[:,j]),'rms_Nm':np.sqrt(np.mean(x[:,j]**2)),
             'near_zero_peak_Nm':peak(x[z,j])}
        gaps={'err_'+k:num(abs(a-float(r[k])))for k,a in obs.items()}
        out.append(dict(path=s['name'],setup=label,model=tag,axis=ax,motor=r['motor'],t_s=num(i*DT),
             event=s['events'][i],**{k:num(a)for k,a in obs.items()},
             max_err_Nm=max(gaps.values()),**gaps,ref_Nm=float(lim),scaled_Nm=num(p*FACTOR),
             margin_Nm=num(lim-p*FACTOR),fraction=num(p*FACTOR/lim)))
    return out

def sensitivity(s,tag,label,rigid,gas):
    """Envelope when *all* CAD inertias and masses are scaled together.
    Wires and proposed spring are held fixed. This is a parameter study,
    not an accuracy estimate for the supplied parts.
    """
    variants=['loss','nominal','weak','strong'] if tag==GAS else ['none']
    result=[]
    for variant in variants:
        fixed=s['cable'][:,:6].astype(float)
        if variant in gas:fixed[:,1]-=gas[variant]
        for j in [1,2]:
            r=rigid[:,j];f=fixed[:,j]
            peak0=peak(r+f)
            high=peak(1.1*r+f)
            limit=REF[j]/FACTOR
            ratio=np.divide(np.sign(r)*limit-f,r,out=np.full(len(r),np.inf),where=abs(r)>1e-9)
            i=int(np.argmin(ratio))
            result.append(dict(path=s['name'],setup=label,model=tag,spring=variant,axis=AXES[j],
                peak_Nm=num(peak0),margin_Nm=num(REF[j]-FACTOR*peak0),plus10_peak_Nm=num(high),
                plus10_margin_Nm=num(REF[j]-FACTOR*high),upper_rigid_scale=num(ratio[i]),
                at_limit_s=num(i*DT),event=s['events'][i]))
    return result

def main():
    verify();write_models()
    CACHE.mkdir(exist_ok=True,parents=True)
    ref=table_index(Q/'Torque.csv',('path','setup','model','axis'))
    ref2=table_index(Q/'Shoulder.csv',('path','setup'))
    qc={r['path']:r for r in read(Q/'QC300.csv')}
    traces=read(Q/'Rated.csv')
    results=[];shoulders=[];shifts=[];kin=[];bounds=[];sens=[];cross=[]
    counts=Counter()
    for name in NAMES:
        s=path(name)
        n=s['n'];f=gas_force(s['q'][:,1],s['v'][:,1])
        labels=[k[1] for k in ref2 if k[0]==name]
        principal='sheet'if name=='T2'else C6
        labels=[principal]+[z for z in labels if z!=principal]
        check(set(labels)==({'sheet'}if name=='T2'else set(B['loads'])-{'sheet'}),name)
        shifts.extend(events(s))
        for tag,has in [(BASE,False),(GAS,True)]:
            g=geometry(s)if not has else None
            ex=expanded(s,has)
            T=np.empty_like(ex[0]);H=np.empty_like(T)
            for index,label in enumerate(labels):
                de,stat=solve(s,has,ex,label,T,H,g if not index else None,index>0)
                counts[tag]+=n if not index else int(np.count_nonzero(s['state']==3))
                x=de+s['cable'][:,:6]
                h=stat+s['cable'][:,6:12]
                if has:
                    unpowered=x[:,1].copy()
                    x[:,1]-=f['nominal'];h[:,1]-=f['static']
                    weak=unpowered-f['weak'];strong=unpowered-f['strong']
                    values=dict(paired_loss_Nm=peak(unpowered),paired_Nm=peak(x[:,1]),paired_weak_Nm=peak(weak),
                                paired_strong_min_Nm=strong.min(),paired_strong_max_Nm=strong.max())
                    source=ref2.pop((name,label))
                    shoulders.append(dict(path=name,setup=label,**{k:num(z)for k,z in values.items()},
                        max_err_Nm=num(max(abs(z-float(source[k]))for k,z in values.items())),
                        min_length_mm=num(f['length'].min()),max_length_mm=num(f['length'].max())))
                results.extend(solve_case(s,tag,label,x,h,ref))
                if label in (principal,EDGE):sens.extend(sensitivity(s,tag,label,de,f))
                if index:continue
                if not has:
                    row,each=verify_geometry(s,g,qc)
                    kin.append(row);bounds.extend(each)
                    # Only unactuated rigid-body inverse loads enter forward runs.
                    np.savez_compressed(CACHE/(name+'.npz'),rigid=de,gravity=stat,wrench=g['wrench'],
                                        load=g['payload'],source_hash=B['paths'][name]['sha256'])
                    if name=='R350':D=x.copy()
                elif name=='R350':
                    check(len(traces)==n,'Rated.csv')
                    check(peak(np.array([float(z['t_s'])for z in traces])-np.arange(n)*DT)<1e-9,'time')
                    check(peak(np.array([float(z['J2_deg'])for z in traces])-np.degrees(s['q'][:,1]))<1e-6,'angle')
                    for key,y in zip(AXES+['S48_assist','S48_weak','S48_strong','S48_loss','gap_mm'],
                            [*D.T,x[:,1],weak,strong,unpowered,f['length']]):
                        r=np.array([float(z[key])for z in traces])
                        e=y-r;i=int(np.argmax(abs(e)))
                        cross.append(dict(channel=key,unit='mm'if key=='gap_mm'else'Nm',samples=n,
                           max_abs_error=num(peak(e)),rms_error=num(np.sqrt(np.mean(e**2))),time_s=num(i*DT),
                           event=s['events'][i],original=num(r[i]),mujoco=num(y[i])))
        print(name,n,len(labels),kin[-1]['max_cond'],max(y['max_err_Nm']for y in results),flush=True)
    check(not ref and not ref2 and len(results)==1272 and len(shoulders)==106 and len(shifts)==36,'coverage')
    check(len(cross)==11 and sum(y['samples']for y in kin)==78702,'traces')
    result=dict(engine='MuJoCo '+mj.__version__,model_hash=filehash(IN/'Bodies.json'),dt_s=DT,solution_samples=counts,
        path_samples=sum(z['samples']for z in kin),rigs=2,load_path_pairs=len(shoulders),rows=len(results),
        transitions=len(shifts),max_axis_err_Nm=max(y['max_err_Nm']for y in results),
        max_assist_err_Nm=max(y['max_err_Nm']for y in shoulders),
        max_trace_err_Nm=max(y['max_abs_error']for y in cross if y['unit']=='Nm'),
        max_qc_abs_delta=max(y['qc_max_abs_delta']or 0 for y in kin),
        max_speed_ratio=max(y['speed_fraction']for y in kin),max_acc_ratio=max(y['accel_fraction']for y in kin),
        min_limit_deg=min(y['angle_margin_deg']for y in kin),
        max_FK_mm=max(y['fk_mm']for y in kin),max_roundtrip_rad_s2=max(y['inverse_forward_error_rad_s2']for y in kin),
        min_sigma=min(y['min_sigma']for y in kin),max_cond=max(y['max_cond']for y in kin),
        worst_by_axis=[max((z for z in results if z['axis']==a and z['model']==m),key=lambda r:r['fraction'])
                       for m in (BASE,GAS)for a in AXES],
        reference='Project comparison values only. No current, heat, gearbox or brake model.',
        rigid_scale='Uniform perturbation of all non-cable masses and inertias, fixed wire and spring effort.',
        agreement_limits=dict(axes_Nm=.001,assist_Nm=.001,trace_Nm=.001,qc_N_or_Nm=.0001))
    checks=dict(kinematics=result['max_speed_ratio']<=1 and result['max_acc_ratio']<=1,
            rated=result['max_trace_err_Nm']<.001,torques=result['max_axis_err_Nm']<.001,
            assist=result['max_assist_err_Nm']<.001,qc=result['max_qc_abs_delta']<1e-4,
            reference_screen=all(y['fraction']<=1. for y in results))
    result['checks']=checks
    for key,values in [('Inverse',results),('S48',shoulders),('Switches',shifts),('Sensitivity',sens),('R350',cross),
                       ('Paths',kin),('Limits',bounds)]:table('Dynamics/'+key+'.csv',values)
    data('Dynamics/Summary.json',result)
    print('comparison',checks,flush=True)
    check(all(checks.values()),'investigate disagreement',checks)

if __name__=='__main__':main()
