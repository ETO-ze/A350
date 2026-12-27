"""Check the cold Q1-C wrist geometry that stays fixed in the J6 frame.

Read measured-independent design data. The sampled curvature check below
does not create new rigorous bounds. Those are in engineering.fan_geometry.
"""
import itertools
import numpy as np
from . import fan

def require(test,key):
    if not test:raise ValueError('Q1-C static geometry mismatch: '+str(key))
def validate(read=fan.table):
    paths=fan.fixed(130)
    require(len(paths)==10,'curve count')
    shape=read('FanShape');jig=read('FanJig')
    require(len(shape)==10 and {r[0] for r in shape}==set(paths)=={r[0] for r in jig},'curve names')
    check=[];n=0
    for k,*raw in shape:
        c=paths[k]
        od,length,lower,target,margin,entry,exit_=map(float,raw)
        require(np.isfinite([od,length,lower,target,margin,entry,exit_]).all(),k)
        require(od==c.radius*2. and abs(length-c.length)<.001,k+' OD or length')
        goal=19.5 if k=='EM'else 16. if k in fan.AIRS else 13.5
        require(target==goal and abs(lower-target-margin)<.00011 and margin>0.,k+' bend')
        p=c.p;v=np.diff(p,axis=0)
        norm=lambda a:np.linalg.norm(a,axis=1)
        h=norm(v)
        require(np.isfinite(p).all() and h.min()>0.,k+' points')
        require(abs(h[0]-entry)<.0001 and abs(h[-1]-exit_)<.0001,k+' straight')
        curvature=2*norm(np.cross(v[:-1],v[1:]))/(h[:-1]*h[1:]*norm(v[1:]+v[:-1]))
        radius=float(1./curvature.max())
        require(radius>=lower-.0001,k+' sampled radius')
        rows=np.array([r[1:]for r in jig if r[0]==k],dtype=float)
        stations=np.r_[np.arange(0.,length-.25,10.),length]
        require(rows.shape==(len(stations),4) and np.max(abs(rows[:,0]-stations))<.00011,k+' jig stations')
        at=np.r_[0.,np.cumsum(h)]
        loc=np.column_stack([np.interp(stations,at,y)for y in p.T])
        err=float(norm(loc-rows[:,1:]).max())
        require(err<.001,k+' jig')
        check.append([k,margin,err]);n+=len(stations)
    pairs=read('FanGap')
    require(len(pairs)==45 and {frozenset((a,b))for a,b,*_ in pairs}==
            set(map(frozenset,itertools.combinations(paths,2))),'gap pairs')
    gaps=[(float(d),a,b) for a,b,d,*_ in pairs]
    ring=[(float(r[6]),r[2])for r in read('Ring')if float(r[0])==0. and float(r[1])==fan.wrist.PORT5]
    require(len(ring)==10 and {k for d,k in ring}==set(paths),'P5 ring')
    require(all(np.isfinite(d)and d>0. for d,*_ in gaps+ring),'clearance records')
    g=min(d for d,_,_ in gaps);h,c=min(ring)
    return dict(frame='J6',static_paths=len(paths),jig_positions=n,
                max_jig_interpolation_mm=round(max(t[2]for t in check),7),
                tabulated_min_bend_margin_mm=min(t[1]for t in check),
                tabulated_min_gap_mm=g,pairs=[[a,b]for d,a,b in gaps if d==g],tabulated_min_P5_mm=h,near_P5=c,
                scope='Fixed local cold forms only. Length, OD, sampled radii and jig positions recalculated. Pair and P5 lower bounds read from FanGap and Ring, not recomputed here.')
