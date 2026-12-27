"""Full BRep checks on static interfaces and representative nominal task poses."""
from .station import build_station
from .validation import internal,overlap,bolt_check
from .export import writecsv
from a350.job import Job
from a350 import spec as s

def main():
    A=build_station()
    job=Job()
    failures=internal(A)
    if failures:raise ValueError(failures)
    rows=[]
    ends=[0]+[seg["end"] for seg in job.stages]
    for tick in ends:
        n=job.frames[tick]
        assert abs(1.-n.phase)<1.e-10
        F=n.group_frames()
        bolts=bolt_check(A,F)
        # All pairs checked once. Following runs skip invariant within-group transforms.
        full=not rows
        hits=overlap(A,F,fixed=full,verbose=False)
        print(n.tick,n.section,n.action,len(hits),flush=True)
        if hits:raise ValueError(hits)
        rows.append((n.tick,n.section,n.action,n.tool,n.held,len(A.items),len(bolts),
                     "all" if full else "different frames",len(hits)))
    writecsv(s.ROOT/"verification"/"SolidPoses.csv",
             "tick stage action tool carried shapes screws filter volume_hits_over_0.001mm3".split(),rows)
if __name__=="__main__":main()
