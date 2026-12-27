"""Test the screw shank at nominal major diameter, plus straight withdrawal
and short hex-tool envelopes. Obstructions provide precedence constraints,
not permission to lever a finished component out of the way.
"""
import math,sys,time
import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from .geometry import HEAD,SOCKET,I,props,move,bbox,cyl
from .validation import state,bolt_check
from .export import writecsv
from a350.spec import ROOT
def openings(a,F):
    rows=bolt_check(a,F)
    objects=[(k,move(i.part.solid,i.world(F)))for k,i in a.items.items()]
    boxes=np.array([bbox(s)for _,s in objects])
    for j,row in enumerate(rows):
        n=row['id'];m=row['m'];l=row['length'];g=row['grip']
        s=a.items[n];T=s.world(F)
        def test(z,t,r):
            if t<=z:return []
            a1=move(cyl(r,z,t),T);bb=bbox(a1)
            hits=[]
            ids=np.where((np.minimum(boxes[:,1],bb[1])-np.maximum(boxes[:,0],bb[0])).min(axis=1)>1.e-5)[0]
            for i in ids:
                k,u=objects[i]
                if k==n:continue
                u1=BRepAlgoAPI_Common(u,a1)
                if not u1.IsDone():raise ValueError(('op',k,n))
                v=abs(props(u1.Shape())[0])
                if v>1.e-4:hits.append(k)
            return hits
        grip=test(-g+.001,-.001,m/2)
        # Head extraction until screw tip is 2 mm clear of the outer entry face.
        base=a.items[row['base']];h=base.part.holes[row['hole']-1]
        clear=l+m+h.cb_depth+2.
        head=test(m+.001,clear,HEAD[m]*.5)
        bit=test(m+.001,m+30.,SOCKET[m]/math.sqrt(3)+.05)
        long=test(m+.001,m+75.,SOCKET[m]/math.sqrt(3)+.05)
        row.update(grip_hits=' '.join(grip),head_hits=' '.join(head),bit30_hits=' '.join(bit),bit75_hits=' '.join(long))
        if grip or head or bit:print(n,('GRIP '+str(grip))if grip else '',*head,'|',*bit,flush=True)
        if j%50==0:print('tested',j,'/',len(rows),flush=True)
    return rows
def run(k,folder=ROOT/'assembly'/'Access'):
    if k=='arm':
        from .station import build_station
        a,F=build_station(),state()
    elif k=='panel':
        from .rack import build
        from .mating import panel_hardware
        a,F=build(),{'0':I}
        extra=panel_hardware(a)
        writecsv(folder/'Mounted.csv',['group','id'],[(tag,v)for tag,ids in extra.items()for v in ids])
    else:raise ValueError(k)
    rows=openings(a,F)
    if any(r['grip_hits']for r in rows):raise ValueError('major diameter blocked')
    writecsv(folder/(k+'.csv'),rows[0].keys(),[r.values()for r in rows])
    print(k,len(rows),{j:sum(bool(r[j])for r in rows)for j in ('grip_hits','head_hits','bit30_hits','bit75_hits')},flush=True)
if __name__=='__main__':
    for k in sys.argv[1:] or ['arm','panel']:run(k)
