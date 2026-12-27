"""Compare actual carried masses on the same joint support sections.

Retain the original off-axis shaft comparison in verification/, for traceability.
R1 includes two optional 0.35 shims, with each slide set 0.35 inward. The
arm and tool retain the original wiring/air allowance. During unloaded motion
the fingers' few mm of travel are not included in the estimate of inertia.
"""
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import csv,io
import numpy as np
from a350 import spec as s
from a350.job import Job
from a350.kinematics import offset,rx,rz,frames
from a350.vision import write
from .balance_load import builds
from .dynamics import body_data,dynamics,edge_case
from .production_paths import TESTS
from .station import build_station
from .export import writecsv
from .geometry import XP
from .grip import G,size
OUT=G/'Loads'
def fit(A,t):
    part=size(t)
    for name,sign in [('R',1),('L',-1)]:
        slide=A.items['slide-'+name];slide.T[0,3]-=sign*t
        T=offset(7.45-t,0,21.9)@XP
        if sign<0:T=rz(180.)@T
        A.put(part,name,offset(y=s.TCP['T1'])@rx(90.)@T,'T13-'+name)
    return part.data[3]*2000
def tables(path,name):
    with (path/(name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.reader(f))
def main(A=None,OUT=OUT):
    OUT.mkdir(parents=True,exist_ok=True)
    if A is None:A=build_station()
    du=fit(A,.35);B=body_data(A,t1=0.)
    assert .47<du<.49
    variants=list(builds())
    headings={};out={k:[]for k in ('Forces','Supports','Edge350','Mass')};power=[]
    def gather(key,seq,label):
        header,*rows=tables(folder,key)
        if key not in headings:headings[key]=['path','setup',*header]
        assert headings[key][2:]==header
        out[key].extend([[seq,label,*r]for r in rows])
    with TemporaryDirectory(prefix='A350-loads-')as temp:
        folder=Path(temp)
        for k,(seq,case)in enumerate([('T1',TESTS[0]),('pair',TESTS[2]),('corrected',TESTS[3]),('film',None)]):
            j=case.job(controller_scale=2)if case else Job()
            fs=np.array([frames(f.q) for f in j.frames])
            print(seq,len(j.frames),flush=True)
            for label,added,body in variants:
                bodies={**B,'loadT1':body}
                with redirect_stdout(io.StringIO()):
                    if not k:
                        edge_case(A,bodies=bodies,output=folder)
                        gather('Edge350','edge',label)
                    work={}
                    dynamics(A,j,bodies=bodies,output=folder,fs=fs,work=work)
                if not k:gather('Mass','all',label)
                gather('Forces',seq,label);gather('Supports',seq,label)
                if not power:columns=tuple(work)
                assert tuple(work)==columns
                assert work['negative_magnitude_W']>0 and work['negative_work_J']>0
                assert abs(work['residual_J'])<0.002,work
                power.append([seq,label,round(float(body[0]*1000),5),len(j.frames),
                              *[round(float(work[k]),7) for k in columns[1:]]])
            del fs,j
    for k,rows in out.items():writecsv(OUT/(k+'.csv'),headings[k],rows)
    writecsv(OUT/'Energy.csv',['path','setup','gross_g',*columns],power)
    axes_summary={}
    for i in range(1,7):
        axis='J'+str(i)
        vals=[k for k in out['Forces']if k[2]==axis]
        assert len(vals)==36
        peak=max(vals,key=lambda r:float(r[5]))
        rms=max(vals,key=lambda r:float(r[6]))
        edge=max((r for r in out['Edge350']if r[2]=='T1'),key=lambda r:abs(float(r[9+i])))
        torque=abs(float(edge[9+i]))
        axes_summary[axis]=dict(peak_Nm=float(peak[5]),case=peak[:2],stage=peak[-1],
            max_cycle_rms_Nm=float(rms[6]),rms_case=rms[:2],
            reference_over_1_4_peak=float(peak[9]),edge_gravity_Nm=torque,edge_setup=edge[1],
            edge_height_mm=float(edge[3]),edge_scaled_Nm=round(1.4*torque,5))
    assert len(out['Forces'])==252 and len(out['Edge350'])==36
    print(axes_summary,flush=True)
    write(OUT/'Summary.json',dict(scope='9 R1 loads, 4 paths. Same SI rigid inverse dynamics and reference assumptions as verification/Forces.csv. Includes two 0.35 mm shims. No braking, transfer impacts, pressure loss, friction, rotor inertia, gearbox, finger motion or thermal acceptance. Edge350 is gravity only at (0,350).',
           paired_shims_g=round(du,6),tool_T1_kg=round(B['T1'][0],6),cases=36,axes=axes_summary))
if __name__=='__main__':main()
