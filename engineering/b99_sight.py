"""Sample rays to plate, empty, anchor and part codes from PARK."""
from .b99_motion import union,s,geometry
from .b99_vision import markers,poses,LAYOUTS
from .pcb_carrier import D,state,offset
from .sight import cast,bvh,tube
from a350.dress import apply,routes
from a350.job import Job
from a350.vision import write
import numpy as np

def main():
    u=union()
    parts=geometry(u)
    F=state()
    snap=Job().frames[0]
    assert all(np.allclose(F[k],v)for k,v in snap.group_frames().items())
    dress=routes(snap.q,F)
    report=[]
    for after in (False,True):
        if after:
            for k in s.DROP:F['load'+k]=offset(*s.DROP[k])
        shapes=[]
        for g,v in parts.items():
            for k,points,f in v:
                if k!='OPT':shapes.append((k,apply(F[g],points),f))
        for k,c in dress.items():
            p,f=tube(c.p,c.radius)
            shapes.append((k,apply(F[c.frame],p),f))
        obj,names=bvh(shapes)
        tags=markers(LAYOUTS['B99-S2'],poses(s.DROP if after else s.PICK),after)
        for eye in ([0.,230.,750.],[2.,229.,750.]):
            r=cast(obj,names,tags,after,eye)
            r.update(pupil=eye)
            report.append(r)
            print(r,flush=True)
        del obj,names,shapes
    assert not any(t['blocked']for t in report)
    write(D/'Sight.json',dict(scope='Target square and white margin in PARK including union of both component sets; no optics or refraction. ID 14/15 share the same area.',probes=report))
if __name__=='__main__':main()
