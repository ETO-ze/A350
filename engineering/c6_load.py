"""Same R1 T1 pressure and Q1-C reaction model, C6 mass properties only."""
from . import balance_load as b,c6_motion as m
from .c6_rise import fitted
from .cassette import carrier,D
from .reactions import tables,body_data,dynamics
from .export import writecsv
from a350.vision import write
from a350.kinematics import frames
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from pathlib import Path
from itertools import product
import numpy as np
import io

def samples():
    tare=b.properties(carrier(0).items.values())[0]
    for i in (2,4,6):
        body=b.properties(carrier(i).items.values())
        yield str(i)+'xP14',(body[0]-tare)*1.e3,body
    # Scale normal mass and inertia together. Eight deliberately eccentric
    # surrogate bodies. Reference axes at the underside of the two shoulders.
    for x,y,z in product((-2,2),(-2,2),(-24,-14)):
        t=(.4093,np.array([x,y,z])*.001,body[2]*.4093/body[0])
        yield 'E%+d%+d%+d'%(x,y,z),None,t

def pressure(t,body):
    states=[];res=0.
    for k in b.OFFSETS:
        out,delta=b.wrench(t,body,k)
        res=max(res,delta);states.append(out)
    v=np.stack(states)
    peaks=v.max(axis=(0,1))*[1,1,1,-1,1,-1,1,-1,1,1]
    p,j=np.unravel_index(v[:,:,4].argmax(),v.shape[:2])
    return peaks,res,[(t[-1]+int(j))*.01,*b.OFFSETS[p]]

def main():
    A=fitted()
    B=body_data(A,t1=0.)
    opts=list(samples())
    names='abs_x_mm abs_y_mm fz_max_N fz_min_N shear_normal_max one_hook_min_N one_hook_max_N point_min_N shear_N twist_Nmm'.split()
    source=['T1','T2','pair','corrected','studio','R350']
    DIR=D/'Loads';DIR.mkdir(exist_ok=True,parents=True)
    headers={};records={k:[]for k in ('Forces','Supports','Mass')}
    limits=[];mu=[];forces=[];power=[]
    res=0.;total=0
    with TemporaryDirectory(prefix='c6-load-')as tmp:
        folder=Path(tmp)
        for i in (0,2,3,4,5):
            j=m.scenario(i)
            F=np.array([frames(f.q)for f in j.frames])
            t=b.path(j)
            print('start',i,len(j.frames),'max omega',abs(t[2]).max(),flush=True)
            for label,net,body in opts:
                peaks,r,tr=pressure(t,body)
                total+=(len(t[0])-4)*len(b.OFFSETS)
                res=max(res,r);forces.append(peaks)
                mu.append([source[i],label,len(t[0])-4,round(net,6)if net else'',round(body[0]*1e3,4),
                     *(body[1]*1e3).round(6),*peaks.round(7),round(tr[0],2),*tr[1:]])
                work={}
                with redirect_stdout(io.StringIO()):
                    response=dynamics(A,j,bodies={**B,'loadT1':body},output=folder,fs=F,work=work,stride=1)
                assert abs(work['residual_J'])<.002
                for tag in records:
                    if tag=='Mass'and i:continue
                    head,*rows=tables(folder,tag)
                    if tag not in headers:headers[tag]=['path','setup',*head]
                    assert head==headers[tag][2:]
                    records[tag].extend([[source[i]if tag!='Mass'else'all',label,*q]for q in rows])
                if not power:ph=['path','setup',*work]
                power.append([source[i],label,*np.round(list(work.values()),7)])
                for axis in response[:6]:
                    ratio=float(axis[7])
                    if not limits or ratio<min(x[0]for x in limits):
                        worst=(folder/'CycleLoads.csv').read_bytes()
                    limits.append((ratio,source[i],label,axis))
            print('done',source[i],min(q[0]for q in limits),flush=True)
            del j,F,t
    for k,rows in records.items():writecsv(DIR/(k+'.csv'),headers[k],rows)
    writecsv(DIR/'Energy.csv',ph,power)
    writecsv(DIR/'Grip.csv','path setup held_samples net_g gross_g cx_mm cy_mm cz_mm'.split()+names+
             'time_s fit_dx_mm fit_dy_mm fit_yaw_deg'.split(),mu)
    (DIR/'Critical.csv').write_bytes(worst)
    ratio,seq,label,row=min(limits,key=lambda x:x[0])
    assert len(mu)==55 and len(limits)==330 and ratio>1.
    def limiting(pairs,values):
        v=np.stack(values);best=v.max(axis=0);best[[3,5,7]]=v[:,[3,5,7]].min(axis=0)
        ratio,path,tag,r=min(pairs,key=lambda x:x[0])
        return dict(cases=len(pairs)//6,pressure={k:round(x,7)for k,x in zip(names,best)},
             limiting=dict(path=path,setup=tag,axis=r[0],peak_Nm=r[3],rms_Nm=r[4],scaled=r[5],reference=r[6],ratio=ratio,
                  spare_Nm=round(r[6]-r[5],5),event=r[-1],time_s=r[-2]))
    result=dict(scope='Nominal P14 distribution and separate surrogate eccentricity probes, fixed 409.3 g with scaled inertia. Q1-C nominal wire budget. Two 0.35 adjustment shims. Bilinear positive point load solution on both T1 ledges. No friction measurement, impacts, contents migration, power loss, rotor inertia, drive or thermal qualification.',
        held_points=total,contact_points_mm=(b.POINTS*1000).tolist(),grip_offsets=b.OFFSETS,
        max_residual=res,flat_edge_mm=b.check_points(),nominal=limiting([r for r in limits if 'xP14'in r[2]],
            [v for r,v in zip(mu,forces)if 'xP14'in r[1]]),all=limiting(limits,forces))
    write(DIR/'Limits.json',result)
    print(result['all'],flush=True)
if __name__=='__main__':main()
