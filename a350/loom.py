"""Offline Q1-C fixed paths and Q1-B elbow loop feasibility. No drivers, IO or protection functions.

Test the available form range of the elbow at *every supplied sample*.
The screen does not sweep links or classify interpolated poses. Even an
arbitrary feasible joint sample can still hit the frame, tools or table.
"""
import csv
from pathlib import Path
import numpy as np
from . import spec,flex
from .fancheck import validate as wrist_forms

LIMITS=((-103.,116.),(61.,88.),(-106.,-53.),(-12.,20.),flex.DOMAIN,(-116.,103.))
FIELDS='tick J1 J2 J3 J4 J5 J6 Xw Yw Zw tool carried settled jaw_mm DO action'.split()
TARGET=474.
def command(commands):
    p=commands.add_parser('dress',help='Q1-C 分线与肘部形状初筛，按角度或逐行读取 cycle.csv')
    a=p.add_mutually_exclusive_group(required=True)
    a.add_argument('--pose',type=float,nargs=6,metavar=('J1','J2','J3','J4','J5','J6'))
    a.add_argument('--cycle',type=Path)
    p.add_argument('--save',type=Path)

def load(file):
    rows=[]
    with Path(file).open(encoding='utf-8-sig',newline='') as f:
        try:
            data=csv.reader(f,strict=True)
            if next(data,None)!=FIELDS:raise ValueError('expected unchanged A350 cycle.csv header')
            for i,r in enumerate(data):
                if len(r)!=len(FIELDS)or r[0]!=str(i)or any(not t.strip()for t in r):
                    raise ValueError(f'invalid fields or missing tick near {i}')
                try:
                    if not r[14].isdigit()or not np.isfinite([float(t)for t in r[1:10]+r[13:14]]).all():
                        raise ValueError()
                    rows.append([float(t)for t in r[1:7]])
                except ValueError as e:raise ValueError(f'invalid numeric field at tick {i}')from e
        except csv.Error as e:raise ValueError(f'cycle.csv | {e}')from e
    return rows

def bounds(c,d,extra,n=20):
    """Vectorized length of P3 at one lateral control, in G2.

    Match dress.round_path in its deliberate left-to-right order when two
    neighbouring fillets compete for one segment. n=0 uses analytic arc
    lengths. n>=2 includes the chord error of the sampled cold jig.
    """
    v,w=np.radians(c),np.radians(d)
    co,si=np.cos(v),np.sin(v)
    def base(x,y,z):
        return np.broadcast_to((x,y,z),(len(c),3))
    def j3(x,y,z):
        return np.stack([np.broadcast_to(x,c.shape),spec.ARM+co*y-si*z,si*y+co*z],axis=1)
    def j4(y):
        return j3(-47.*np.cos(w),y,47.*np.sin(w))
    p=np.stack((base(11.,108.,0.),base(11.,153.,0.),base(-47.,181.,78.),
                j3(-50.-extra,9.,101.),j3(-50.,89.,73.),j4(126.),j4(164.)),axis=1)
    dp=np.diff(p,axis=1)
    ell=np.linalg.norm(dp,axis=-1)
    u=dp/ell[:,:,None]
    a=np.arccos(np.clip((u[:,:-1]*u[:,1:]).sum(2),-1.,1.))
    h=np.tan(.5*a)
    cuts=h*37.
    for i,edge in enumerate(ell.T):
        part=cuts[:,max(i-1,0):i+1]
        part*=np.minimum(1.,.975*edge/np.maximum(part.sum(1),1.e-12))[:,None]
    r=cuts/np.maximum(h,1.e-10)
    arc=a if n==0 else 2*(n-1)*np.sin(a/(2*(n-1)))
    return ell.sum(1)+(r*arc-2*cuts).sum(1)

def screen(rows):
    a=np.asarray(rows,dtype=float)
    if a.ndim!=2 or a.shape[1]!=6 or not len(a)or not np.isfinite(a).all():
        raise ValueError('expected one or more rows of six finite joint angles')
    lo,hi=np.array(LIMITS).T
    inside=(a>=lo)&(a<=hi)
    ok=inside.all(axis=1)
    idx=np.flatnonzero(ok)
    result={'revision':'Q1-C','elbow':'Q1-B','wrist':wrist_forms(),'samples':len(a),'scope':'Cold loop screening at supplied samples only. No collision, motion or safety clearance.',
            'range_deg':LIMITS,'outside_by_axis':np.sum(~inside,axis=0).tolist(),'P3_checked':len(idx)}
    fail=[]
    chord_only=0
    peak=None
    for k in range(0,len(idx),8192):
        ix=idx[k:k+8192]
        c,d=a[ix,2:4].T
        # Require the full arc to fit at the lower setting, and even the
        # coarsest n=10 approximation to reach the target at the upper.
        low=bounds(c,d,0.,0)
        high=bounds(c,d,74.,10)
        gap=np.minimum(TARGET-low,high-TARGET)
        j=gap.argmin()
        item=(float(gap[j]),int(ix[j]))
        if peak is None or item<peak:peak=item
        bad=gap<0.
        ok[ix[bad]]=False
        fail.extend(ix[bad])
        if bad.any():
            smooth=bounds(c[bad],d[bad],74.,0)
            chord_only+=int(((smooth>=TARGET)&(low[bad]<=TARGET)).sum())
    result['P3_rejects']=len(fail)
    result['P3_chord_only']=chord_only
    if peak is not None:
        result['P3_limit_margin_mm']=round(peak[0],5)
        result['P3_closest_tick']=peak[1]
    result['rejected']=int((~ok).sum())
    result['status']='within_screen' if ok.all() else 'hold'
    if not ok.all():
        t=int(np.flatnonzero(~ok)[0])
        result['first']={'tick':t,'joints_deg':a[t].tolist(),
          'reason':'P3 insufficient form range' if inside[t].all()else 'outside sampled joint domain',
          'axes':['J3','J4'] if inside[t].all()else[f'J{j+1}' for j in np.flatnonzero(~inside[t])]}
    return result

def check_job(job):
    return screen([frame.q for frame in job.frames])
