"""Y11 against all P1 core entrances throughout the J1 angle interval.

Every allowed J1 position shares the first 30 degrees. Compare a nominal
circle for each core in this common sector. Inflate for frame roll and
cubic interpolation. Resolve the remaining three sectors analytically.
"""
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from .tap_lead import Lead,separation,mating,floor
from .tap_base import save,P,components
from .tap_y11 import leads
from .tap_motion import HIGH
from .strand_check import Pieces
from .strand_path import spans,Roll,mag
from .geometry import bbox
from a350 import spec
from a350.vision import write
def main():
    a=spans()['P1'];rows=[]
    base=leads()
    S={k:Pieces(w,.16)for k,w in base.items()}
    q0,q1=spec.LIMITS[0]
    z0,z1=Roll('P1',q0),Roll('P1',q1)
    assert z1.apex>np.pi/6 and z0.apex+z0.b/z0.r<1.5*np.pi
    assert abs(z0.lengths[-1]-z1.lengths[-1])<1.e-7
    t=np.linspace(0.,np.pi/6,151)
    assert abs(a.residual)<.001001 and a.L>560. and a.rad==11.
    for k,(u,v,d)in a.pre.items():
        p=a.coords(k,0.)[0]
        assert abs(p[0])<1.e-8
        r=-p[1];s=r*t
        axis=np.stack([r*np.sin(t),-r*np.cos(t),p[2]+0*t],axis=1)
        vel=np.stack([np.cos(t),np.sin(t),0*t],axis=1)
        # The mark mismatch over the complete arc is 0.001 degrees.
        roll=abs(np.radians(a.residual))*t[-1]*117/a.L*np.hypot(u,v)
        err=np.sqrt(2.)*r*(t[1]-t[0])**4/384.
        assert roll+err<.00004 and mag(axis-a.coords(k,117.*t)).max()<.00004
        wire=Lead(k,d,CubicHermiteSpline(s,axis,vel),'',.5)
        wire.outer+=.00004
        g=Pieces(wire,.16)
        for line,b in S.items():
            end=(k=='C01'and line=='C01-B')
            if end:mating(base[line],wire,7.)
            rows.append([line,k,'同路端面'if end else '',*separation(b,g,1.,7. if end else 0.)])
    assert len(rows)==200
    rows.sort(key=lambda v:(v[3],v[0],v[1]))
    assert rows[0][3]>.09,rows[:4]
    save('Entry','固定线 P1线 交接 余量下界截至1mm 固定段参数 圆弧长',rows)
    # First 30° against added hardware, then all new bodies and leads.
    x=max(bbox(s)[1,0] for _,s,_ in components())
    g=np.array([-x-a.rad,117.*.5-a.rad-HIGH[0],
        -a.rad-HIGH[1],166.-a.rad-HIGH[2]])
    # At 150...183 degrees the projected centre has y>0, so this uses 0.
    assert g.min()>28. and abs(x+39.6)<1.e-5,(x,g)
    write(P/'Entry.json',dict(sector_deg=30,J1_deg=[q0,q1],reversal_min_deg=float(np.degrees(z1.apex)),
         max_bearing_deg=round(float(np.degrees(z0.apex+z0.b/z0.r)),6),core_debit_mm=.00004,
         pairs=len(rows),closest=rows[0],sectors_mm=[floor(x)for x in g],
         scope='P1 ideal profiles over J1 only. Sections in order: added hardware to first 30 deg, X separation to 150 deg, Y separation for rest of reversal, Z separation for high arc. The common C01 face uses ideal normal +X with infinitesimal helical tilt neglected.'))
    print('entry',rows[:3],g)
if __name__=='__main__':main()
