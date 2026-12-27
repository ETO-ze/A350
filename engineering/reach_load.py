"""R350 gravity and inertial loads for the nine balanced fixture configurations."""
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
import numpy as np
from a350.kinematics import frames
from a350.vision import write
from .reach_motion import Reach,build_station,nominal,refit,D
from .reactions import fit,tables,builds,dynamics,body_data
from .export import writecsv

def ratings(A,j,options,out):
    B=body_data(A,t1=0.)
    fs=np.array([frames(f.q) for f in j.frames])
    power=[];rows={};headers={};lim=None
    with TemporaryDirectory(prefix='A350-R350-')as tmp:
        temp=Path(tmp)
        for name,load,mass in options:
            work={}
            with redirect_stdout(io.StringIO()):
                result=dynamics(A,j,bodies={**B,'loadT1':mass},output=temp,fs=fs,work=work)
            assert abs(work['residual_J'])<.002
            for tag in ('Forces','Mass','Supports'):
                header,*data=tables(temp,tag)
                if tag not in rows:rows[tag]=[];headers[tag]=['carrier',*header]
                assert headers[tag][1:]==header
                rows[tag].extend([[name,*x]for x in data])
            for axis in result[:6]:
                t=float(axis[7])
                if lim is None or t<lim[0]:
                    lim=(t,name,axis)
                    csvfile=(temp/'CycleLoads.csv').read_bytes()
            if not power:keys=tuple(work)
            power.append([name,round(load,5),round(1000*mass[0],4),*[round(v,7)for v in work.values()]])
    out.mkdir(parents=True,exist_ok=True)
    for n in rows:writecsv(out/(n+'.csv'),headers[n],rows[n])
    writecsv(out/'Power.csv',['carrier','net_g','gross_g',*keys],power)
    (out/'Limiting.csv').write_bytes(csvfile)
    ratio,carrier,x=lim
    summary=dict(scope='R350 offline approach and retreat, 10 ms sampled inverse dynamics. Q1-B hardware, nominal harness lumps, two 0.35 shims. No drive friction, reflected inertia, brakes, compliance, emergency stops, drop, impact, hose drag or thermal qualification.',
        loads=len(power),carrier=carrier,axis=x[0],gear=x[1],rigid_peak_Nm=x[3],rms_Nm=x[4],
        scaled_peak_Nm=x[5],reference_Nm=x[6],ratio=ratio,spare_Nm=round(x[6]-x[5],5),
        event=x[-1],second=x[-2],nominal_frames=len(fs))
    write(out/'Limits.json',summary)
    print(summary,flush=True)
    return summary

def main():
    a=nominal(build_station())
    refit(a)
    fit(a,.35)
    j=Reach()
    report=ratings(a,j,list(builds()),D/'Loads')
    assert report['loads']==9 and report['ratio']>1.
if __name__=='__main__':main()
