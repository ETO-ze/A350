"""S48 analytical drive loads and independent path work check.

The Drive totals are reconstructed on the original 10 ms samples. Only frames
1/2 plus the pivoted gas spring change. Use signed rigid bodies, analytical
Jacobians and Euler moments; do not silently move the old harness mass.
"""
import csv
import json
from pathlib import Path
from collections import defaultdict
from hashlib import sha256

import numpy as np
from a350.job import DT
from .assist_model import (D,CACHE,ZC,AR,BY,BZ,AX,LOW,HIGH,EXTEND,TRAVEL,REPLACED,
                           standard,build,armset,axis,service)
from .geometry import GProp_GProps,BRepGProp
from .export import writecsv
from .drive_virtual import GRAV, NAMES
from .drive_load import jobkey,OUT as DRIVE,read_arrays
from .dynamics import shift,grad,dot,rotate

L0,L1=165.5,170.5
S0,S1=49.5,50.5
# Proposed fixture acceptances, NOT further guarantees by the manufacturer.
PIN=.15
DM=.45
DN=.30
DA=.5
F1=85.
BAND=5.
TEMP=(10.,35.)
SLIP=20.
FRH=25.
RES=5.
PROG=(.20,.35)
LO=LOW-DA
HI=HIGH+DA
G=9.80665
assert abs(GRAV-G)<1.e-10 and DT==.01


def read(p):
    with Path(p).open(encoding='utf-8-sig',newline='')as fp:
        yield from csv.DictReader(fp,strict=True)


def digest(f):return sha256(Path(f).read_bytes()).hexdigest()


def rows(file,data):
    assert data
    heads=list(data[0])
    for v in data:assert list(v)==heads
    writecsv(D/(file+'.csv'),heads,[[v[h]for h in heads]for v in data])


def inertia(p):
    v,c,_,m=p.data
    g=GProp_GProps()
    BRepGProp.VolumeProperties_s(p.solid,g)
    a=g.MatrixOfInertia()
    return np.array([[a.Value(i+1,j+1) for j in range(3)]for i in range(3)])*m/(v*1.e6)


def rigid(A=None):
    A=build()if A is None else A
    original=standard()
    b=defaultdict(list)
    info=[]
    for tag,v,sg in [('old',{k:original.items[k]for k in REPLACED},-1),('S48',armset(A),1)]:
        for k,x in v.items():
            p=x.part
            vol,c,_,m=p.data
            R=x.T[:3,:3]
            g=x.group
            C=(R@c+x.T[:3,3])*.001
            J=R@inertia(p)@R.T
            b[tag,g].append((m,C,J))
            info.append([tag,k,p.code,g,sg,*np.round([1.e3*m,*(1.e3*C),*(1.e6*J[np.triu_indices(3)])],7)])
    writecsv(D/'Mass.csv','version id part frame sign g X_mm Y_mm Z_mm Ixx_kgmm2 Ixy_kgmm2 Ixz_kgmm2 Iyy_kgmm2 Iyz_kgmm2 Izz_kgmm2'.split(),info)
    out=[]
    for (tag,g),data in b.items():
        m=sum(mm for mm,_,_ in data)
        C=sum(mm*v for mm,v,_ in data)/m
        I=sum(J+shift(v-C,mm)for mm,v,J in data)
        assert np.linalg.eigvalsh(I).min()>0.
        sg=1 if tag=='S48'else -1
        out.append((g,sg*m,C,sg*I))
    assert len(out)==6
    return out


def stage(a):
    u,w=AR*np.cos(a),AR*np.sin(a)
    p,s=u-BY,w-BZ
    d=np.hypot(p,s)
    m=(u*s-w*p)/d
    return u,w,d,m


def rotations(phi,i):
    n=len(phi)
    R=np.zeros((n,3,3))
    j=(i+1)%3
    k=(j+1)%3
    R[:,i,i]=1.
    R[:,j,j]=R[:,k,k]=np.cos(phi)
    R[:,j,k]=-np.sin(phi)
    R[:,k,j]=np.sin(phi)
    return R


def delta(bodies,q,how=1.):
    """Generalised torque change (Nm), gravity and energy change (J).

    x1 is shoulder pitch axis in lab. The base yaw axis is -Z. The cylinder
    and the rod rotate about their respective pins at rate d(beta)/d(q2).
    The upper origin also translates with the beam. This matters even if
    the two endpoint forces are nominally equal and opposite.
    """
    u,w,d,m=stage(q[:,1])
    R1=rotations(-q[:,0],2)
    x1=R1[:,:,0]
    down=np.broadcast_to([0.,0.,-1.],x1.shape)
    a=grad(q[:,:2],DT*how)
    z=np.zeros_like(x1)
    C=z+[0.,0.,ZC*.001]
    low=C+[AX*.001,BY*.001,BZ*.001]
    up=C+np.column_stack((z[:,0]+AX,u,w))*.001
    phi=np.arctan2(BY-u,w-BZ)
    rate=((u-BY)*u+(w-BZ)*w)/(d*d)
    offs={'1':(z,z,0.,0.),'2':(C,z,q[:,1],1.),
          'L':(low,z,phi,rate[:,None]),'U':(up,np.cross([1.,0.,0.],up-C),phi,rate[:,None])}
    tau=np.zeros_like(a)
    gravity=np.zeros_like(a)
    E=np.zeros(len(q))
    # Avoid a false pass on closed paths by recording partial integrals.
    for g,kg,c,I in bodies:
        origin,vel,t,k=offs[g]
        R=R1 if g=='1'else R1@rotations(t,0)
        oc=R@c
        h=rotate(R1,origin)+oc
        yaw=np.cross(down,h)
        spin=x1*k
        arm=rotate(R1,vel)+np.cross(spin,oc)
        v=grad(h,DT*how)
        acc=grad(v,DT*how)
        omega=down*a[:,0:1]+spin*a[:,1:2]
        inertia=R@I@R.transpose(0,2,1)
        L=rotate(inertia,omega)
        moment=rotate(inertia,grad(omega,DT*how))+np.cross(omega,L)
        E+=kg*(.5*dot(v,v)+G*h[:,2])+.5*dot(omega,L)
        for i,(lin,rot)in enumerate(((yaw,down),(arm,spin))):
            gravity[:,i]+=kg*G*lin[:,2]
            tau[:,i]+=dot(lin,kg*acc)+dot(rot,moment)
    return tau+gravity,gravity,E


def work_residual(t,w,e):
    power=np.sum(t*w,axis=1)
    accum=np.cumsum((power[1:]+power[:-1])*DT*.5)
    return float(np.max(abs(accum-(e[1:]-e[0]))))


def forces(d,m,vel,fn=F1):
    f=fn*(1.+sum(PROG)*.5*(EXTEND-d)/TRAVEL)
    # Friction is added during retraction only. Pauses do not erase the
    # possible hysteresis; use the independent band below for both directions.
    actual=f+SLIP*(vel<-.00001)
    lc=1.+.0034*(TEMP[0]-20.)
    hc=1.+.0034*(TEMP[1]-20.)
    lr=lc*(1.+PROG[0]*(L0-d-DN)/S1)
    hr=hc*(1.+PROG[1]*(L1-d+DN)/S0)
    low=(fn-BAND)*lr-RES
    high=(fn+BAND)*hr+FRH+RES
    raw_min=max(fn-20.,15.)*lr-RES
    raw_max=(fn+40.)*hr+FRH+RES
    return dict(reference=f*.001*m,model=actual*.001*m,
        low=low*(m-DM)*.001,high=high*(m+DM)*.001,raw_min=raw_min*(m-DM)*.001,
        raw_max=raw_max*(m+DM)*.001,min_N=low,max_N=high,N=actual,
        low_coeff=lr,high_coeff=hr)


def limits():
    amin,mmax,_=axis(LO)
    amax,mmin,_=axis(HI)
    assert 2*PIN==DN and PIN+AR*DN/(amin-DN)<DM
    assert amin-DN-(L1-S0)>3. and L0-amax-DN>2.4
    # Nominal service angle interval. The physical measurement, not a fixed
    # commanded angle, controls the zero-preload fit.
    rng=[service(L0-DN),service(L1+DN)]
    assert min(rng)>HIGH+DA and max(rng)<117.
    data=[]
    q=np.arange(LO,HI+.02,.05)
    l,m=np.array([axis(a)[:2]for a in q]).T
    assert np.all(np.diff(m)<0)
    z=forces(l,m,np.zeros_like(q))
    for j,a in enumerate(q):
        data.append(np.round([a,l[j],m[j],l[j]-DN-L1+S0,L0-l[j]-DN,z['min_N'][j],z['max_N'][j],
            z['low'][j],z['high'][j],z['reference'][j]],6))
    writecsv(D/'Travel.csv','angle_deg gap_mm arm_mm to_compression_mm to_extension_mm min_N max_N min_Nm max_Nm ideal_Nm'.split(),data)
    return dict(min_compression_mm=float(amin-DN-L1+S0),min_extension_mm=float(L0-amax-DN),
                service_deg=rng,nominal_service_deg=service(EXTEND),max_N=float(max(z['max_N'])),
                max_Nm=float(max(z['high'])),min_arm_mm=float(mmin-DM),max_arm_mm=float(mmax+DM))

def n(x,digits=7):return round(float(x),digits)


def solve(bodies=None):
    D.mkdir(exist_ok=True,parents=True)
    CACHE.mkdir(exist_ok=True,parents=True)
    limits0=limits()
    if bodies is None:bodies=rigid()
    metrics={'travel':limits0,'added_g':n(sum(m*1000 for _,m,_,_ in bodies)),
             'rotating_g':n(sum(m*1000 for g,m,_,_ in bodies if g=='2')),
             'gs_g':n(sum(m*1000 for g,m,_,_ in bodies if g in 'LU'))}
    payload=list(read(DRIVE/'Payload.csv'))
    base={(r['path'],r['setup'],r['axis']):float(r['peak_Nm'])
          for r in read(DRIVE/'Torque.csv')if r['model']=='Drive'}
    work=[]
    grids=[]
    summary=[]
    sensitivity=[]
    trace=[]
    for name in NAMES:
        raw=read_arrays(name,'fine')
        q=raw['angles']
        x=raw['new']
        w=grad(q[:,:2])
        u,v,d,m=stage(q[:,1])
        a=np.degrees(q[:,1])
        assert a.min()>LOW+DA and a.max()<HIGH-DA
        assert np.max(abs(m-grad(d)/np.where(abs(w[:,1])>.01,w[:,1],np.inf))[abs(w[:,1])>.01])<.1
        vgas=m*w[:,1]
        f=forces(d,m,vgas)
        base_force=f['model']
        dh=(EXTEND-d)*.001
        U=F1*(dh+.5*np.mean(PROG)*1000./TRAVEL*dh*dh)
        work_error=work_residual(np.column_stack((d*0.,-f['reference'])),w,U)
        T,G,E=delta(bodies,q)
        err=work_residual(T,w,E)
        assert abs(T[:,1]).max()<.2 and np.abs(G[:,0]).max()<1.e-11
        work.append(dict(path=name,samples=len(q),duration_s=n((len(q)-1)*DT,2),min_deg=n(min(a)),max_deg=n(max(a)),
             min_mm=n(min(d)),max_mm=n(max(d)),min_arm_mm=n(min(m)),max_arm_mm=n(max(m)),
             min_mm_s=n(min(vgas)),max_mm_s=n(max(vgas)),travel_mm=n(abs(np.diff(d)).sum()),
             stored_J=n(max(U)),friction_J=n(SLIP*.001*np.clip(-np.diff(d),0.,None).sum()),
             reference_work_error_J=n(work_error,10),mass_work_error_J=n(err,10),
             j1_max_added_Nm=n(max(abs(T[:,0]))),j2_max_added_Nm=n(max(abs(T[:,1])))))
        cases=[meta for meta in payload if meta['path']==name]
        low=np.full(len(q),np.inf)
        high=np.full(len(q),-np.inf)
        for meta in cases:
            label=meta['setup']
            path=jobkey(name,label)
            with np.load(path)as b:
                assert np.array_equal(q,b['q'])
                old=b['torque'][:,:2]+x[:,:2]
                og=b['gravity'][:,:2]+x[:,6:8]
            for i in range(2):
                check=base[name,label,'J'+str(i+1)]
                assert abs(check-max(abs(old[:,i])))<1.e-6
            new=old+T
            unassisted=new[:,1]
            high=np.maximum(high,unassisted)
            low=np.minimum(low,unassisted)
            t=unassisted-base_force
            nominal_g=og[:,1]+G[:,1]-f['reference']
            weak=unassisted-f['low']
            strong=unassisted-f['high']
            raw_hi=unassisted-f['raw_max']
            raw_lo=unassisted-f['raw_min']
            k=int(np.argmax(abs(t)))
            l=int(np.argmax(abs(weak)))
            h=int(np.argmin(strong))
            pause=abs(w[:,1]*30./np.pi)<.01
            summary.append(dict(path=name,rig=meta['rig'],setup=label,net_g=meta['net_g'],
                j1_orig_Nm=n(max(abs(old[:,0]))),j1_new_Nm=n(max(abs(new[:,0]))),
                orig_Nm=n(max(abs(old[:,1]))),no_gas_Nm=n(max(abs(unassisted))),
                peak_Nm=n(abs(t[k])),rms_Nm=n(np.mean(t*t)**.5),model_min_Nm=n(min(t)),
                scaled_Nm=n(abs(t[k])*1.4),g_peak_Nm=n(max(abs(nominal_g))),
                slow_Nm=n(max(abs(t[pause]))),slow_weak_Nm=n(max(abs(weak[pause]))),
                peak_t_s=n(k*DT,2),peak_q_deg=n(a[k]),peak_rpm=n(w[k,1]*30/np.pi),
                weak_max_Nm=n(weak[l]),strong_min_Nm=n(strong[h]),weak_scaled_Nm=n(1.4*abs(weak[l])),
                weak_t_s=n(l*DT,2),strong_t_s=n(h*DT,2),unselected_max_Nm=n(max(raw_lo)),unselected_min_Nm=n(min(raw_hi))))
            if label=='6xP14'and name in ('pair','R350'):
                out=np.column_stack([np.arange(len(q))*DT,a,w[:,1]*30./np.pi,d,vgas,m,f['N'],f['min_N'],f['max_N'],
                    old[:,1],T[:,1],base_force,t,weak,strong,nominal_g])
                path=D/(name+'.csv')
                writecsv(path,'t_s angle_deg rpm gap_mm rate_mm_s arm_mm N min_N max_N original_Nm hardware_Nm relief_Nm S48_Nm weak_Nm strong_Nm reference_g_Nm'.split(),np.round(out,7))
                trace.append([name,digest(path)])
        for force in range(55,121,5):
            alt=forces(d,m,vgas,force)
            grids.append(dict(path=name,requested_N=force,
                strongest_min_Nm=n(min(low-alt['high'])),weakest_max_Nm=n(max(high-alt['low'])),
                nominal_min_Nm=n(min(low-alt['model'])),nominal_max_Nm=n(max(high-alt['model'])),
                worst_raw_min_Nm=n(min(low-alt['raw_max'])),worst_raw_max_Nm=n(max(high-alt['raw_min']))))
        # Preserve the actual pointwise extrema for interpolating an incoming
        # supplier's force curves in the offline checker. Never resample peaks.
        adder=np.r_[0.,np.arange(.1,60.1,.1)]
        bucket=np.searchsorted(adder,d-110.,side='left')
        for i in sorted(set(bucket)):
            sel=bucket==i
            sensitivity.append(dict(path=name,min_mm=n(d[sel].min()),max_mm=n(d[sel].max()),
                min_arm_mm=n(m[sel].min()),max_arm_mm=n(m[sel].max()),low_Nm=n(low[sel].min()),
                high_Nm=n(high[sel].max()),samples=int(sel.sum())))
        print(name,len(q),n(work_error,9),n(err,9),n((high-f['low']).max()),n((low-f['high']).min()),flush=True)
    assert len(summary)==101
    rows('Torque',summary)
    rows('Work',work)
    rows('Compare',grids)
    rows('Buckets',sensitivity)
    best={p:max(summary,key=lambda x:x[p]) for p in ('orig_Nm','no_gas_Nm','peak_Nm','weak_max_Nm','j1_new_Nm')}
    mins={p:min(summary,key=lambda x:x[p]) for p in ('strong_min_Nm','unselected_min_Nm')}
    metrics.update(dict(samples=sum(w['samples']for w in work),
        cases=len(summary),case_samples=sum(next(v['samples']for v in work if v['path']==k['path'])for k in summary),
        max_mass_work_J=max(v['mass_work_error_J']for v in work),max_spring_work_J=max(v['reference_work_error_J']for v in work),
        traces=trace,highs=best,lows=mins,screen=[[j,min(v['strongest_min_Nm']for v in grids if v['requested_N']==j),
        max(v['weakest_max_Nm']for v in grids if v['requested_N']==j)]for j in range(55,121,5)]))
    print(metrics['screen'],metrics['added_g'],flush=True)
    print({p:k[p]for p,k in {**best,**mins}.items()})
    (D/'Results.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    return metrics


if __name__=='__main__':solve()
