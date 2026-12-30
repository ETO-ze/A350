"""Distal cable envelopes, per 100 Hz Drive posture. mm.

P5 is screened first as a complete annulus, regardless of the actual shape
of the return loop. P4 uses a bracket around the extrema of its guide points.
Fixed wrist paths use the explicit eight guides and both plug tails.
"""
import numpy as np
from collections import defaultdict
from a350 import flex,fan
from .assist_outer import obs,ORIGIN,DT,n,NAMES,read_arrays,rows,scenario
from .assist_sweep import save

Q=(0.,70.,-91.,0.,-69.,0.)


def stock():
    env=defaultdict(list)
    rad={}
    def add(g,k,lo,hi,r):
        assert np.min(hi-lo)>-1.e-7
        env[g].append((k,np.array([lo,hi])))
        rad[k]=r
    cases=fan.overlay(flex.paths(Q,n=50),n=44)
    for k in sorted([*fan.fixed(),'ET','DSC','DSO','M4','M5','M2V','M2D','M3','V1','V2','D1','D2','P0','M1']):
        line=cases[k]
        p=line.p
        # Every box encloses its full section of polyline. Include the
        # original jacket radius normal to ANY separating plane plus 0.15 mm.
        start=0
        for j in range(1,len(p)):
            if np.linalg.norm(p[j]-p[start])<(1.3 if k in ('EM','SL7','SL8')else 7.) and j<len(p)-1:continue
            q=p[start:j+1]
            add(line.frame,k,q.min(0),q.max(0),line.radius+.15)
            start=j
    sag=89.*(1.-np.cos(np.pi/120))
    for a in np.linspace(-np.pi,np.pi,121)[:-1]:
        v=np.array([a,a+np.pi/60])
        x,z=89.*np.sin(v),89.*np.cos(v)
        add('5','P5',np.array([min(x),39.,min(z)]),np.array([max(x),97.,max(z)]),8.4+sag)
    def grid(k,r,lo,hi,dim):
        splits=[np.linspace(l,h,i+1) for l,h,i in zip(lo,hi,dim)]
        for ix in np.ndindex(*dim):
            add('4',k,np.array([s[i]for i,s in zip(ix,splits)]),np.array([s[i+1]for i,s in zip(ix,splits)]),r)
    grid('P4',8.4,[-117.,164.,-55.],[-47.,275.,22.],(4,6,4))
    grid('M6',3.2,[-180.,164.,-64.],[-32.,236.,22.],(5,4,3))
    return env,rad


def test():
    source,r=stock()
    rows0=[]
    worst={}
    for i,name in enumerate(NAMES):
        job=scenario(i)
        q=np.radians([x.q for x in job.frames])
        assert np.array_equal(q,read_arrays(name,'fine')['angles'])
        poses=defaultdict(list)
        axes=defaultdict(list)
        for x in job.frames:
            frame=x.group_frames(job.pick,job.drop,job.angles)
            for g in source:
                f=frame[g]
                poses[g].append(f[:3,:3].T@(ORIGIN-f[:3,3]))
                axes[g].append(frame['1'][:3,:3].T@f[:3,:3])
        for g,data in source.items():
            o=np.array(poses[g])
            F=np.array(axes[g])
            ans=defaultdict(list)
            for start in range(0,len(data),40):
                tests=obs(data[start:start+40],o,g,F,q,threshold=18.,verbose=False)
                for k,j,v,d in tests:ans[k].append((d,j))
            for k,t in ans.items():
                d,j=min(t)
                row=dict(path=name,frame=g,cable=k,time_s=n(j*DT,2),poses=len(q),
                      boxes=len(t),centre_mm=n(d),radius_mm=n(r[k]),margin_mm=n(d-r[k]))
                rows0.append(row)
                if k not in worst or worst[k]['margin_mm']>row['margin_mm']:worst[k]=row
        print(name,sorted([(k,v['margin_mm'])for k,v in worst.items()],key=lambda x:x[1])[:6],flush=True)
    rows('Tail',rows0)
    report=dict(worst=worst,total_boxes=sum(i['poses']*i['boxes']for i in rows0),
            nearest=min(rows0,key=lambda v:v['margin_mm']))
    save('Tail',report)
    assert report['nearest']['margin_mm']>0.


if __name__=='__main__':test()
