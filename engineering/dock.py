"""Continuous clearance of customer-side parts in the two RFQ frames.

No robot I/O. We enclose all poses in an analytically expanded interval
box per arm-side solid. This covers changing offsets along the withdrawal
without sampling the angle, twist, offset direction, stroke or speed.
The OEM mechanism, compressed seals and moving hoses are out of scope.
"""
from dataclasses import dataclass,asdict
from math import floor, hypot, radians, sin, isfinite
import json
from .qc_request import DEST,RF,read,write,sha

OUT=DEST/'Dock'
PIVOT=39.90
MARGIN=.001    # mm, each Cartesian side, covers RFQ index rounding
ARM=('Robot','Fitting','Umbilical')
TOOL=(('T1','Tail1','Rack1'),('T2','Rack2'))

@dataclass(frozen=True)
class Bound:
    case:str
    xz_mm:float          # each transverse coordinate at seam centre
    cock_deg:float       # angle between the two complete normals
    twist_deg:float      # about Y
    extra_mm:float=0.    # isotropic point displacement per body

    def __post_init__(self):
        if not all(isfinite(x) and x>=0 for x in (self.xz_mm,self.cock_deg,self.twist_deg,self.extra_mm)):
            raise ValueError('invalid bounds')
        if self.cock_deg>90 or self.twist_deg>180:
            raise ValueError('angle outside interval implementation')

CASES=(Bound('aligned',0.,0.,0.), Bound('teach',.20,.20,.25),
       Bound('trial',.20,.20,.25,.25),Bound('stress',1.,.8,2.))

def bounds(index):
    """Round out before rotation. Source is minX,minY,minZ,maxX,maxY,maxZ."""
    v=tuple(map(float,index))
    if len(v)!=6 or not all(isfinite(x) for x in v)or any(a>b for a,b in zip(v[:3],v[3:])):
        raise ValueError('bad box')
    return tuple(x+(-MARGIN if i<3 else MARGIN) for i,x in enumerate(v))

def sweep(b,h,stroke=(0.,16.)):
    """D=(0,39.90,0). Apply twist, arbitrary tilt, then translation in rack frame.

    Tilt rotates the plane spanned by the Y axis and a radial unit
    vector. Twist preserves both r and Y. The bounds below follow from
    the 2D rotation in that plane and the chord of the preceding twist.
    """
    start,end=stroke
    if not (isfinite(start)and isfinite(end)and 0<=start<=end):
        raise ValueError('invalid withdrawal interval')
    x,y,z,X,Y,Z=b
    r=hypot(max(abs(x),abs(X)),max(abs(z),abs(Z)))
    t=max(abs(y-PIVOT),abs(Y-PIVOT))
    a=radians(h.cock_deg)
    c=2*sin(a/2)**2
    s=sin(a)
    side=h.xz_mm + 2*r*sin(radians(h.twist_deg)/2) + r*c + t*s
    along=r*s + t*c
    return x-side,y-along-end,z-side,X+side,Y+along-start,Z+side

def gap(a,b,extra):
    d=tuple(max(0.,p-v,u-q)for p,q,u,v in zip(a[:3],a[3:],b[:3],b[3:]))
    # The distance of two boxes is attained at their nearest projections.
    # An independent ball per body subtracts at most 2*extra.
    return max(0.,hypot(*d)-2*extra),d

def lower(x):return floor(x*1e6)/1e6

def inventory():
    h,*index=read(RF/'Index-C.csv')
    assert h==['assembly','instance','Xmin','Ymin','Zmin','Xmax','Ymax','Zmax','mm3']
    def group(names):
        v={g+'/'+key:bounds(row[:6]) for g,key,*row in index if g in names}
        if len(v)!=48:raise ValueError('expected 48 RFQ bodies '+str(names))
        return v
    return group(ARM),[group(k) for k in TOOL]

def compare(h,master,fixed,stroke=(0.,16.)):
    for name,b in master.items():
        region=sweep(b,h,stroke)
        for other,q in fixed.items():
            distance,d=gap(region,q,h.extra_mm)
            yield (lower(distance),name,other,*map(lower,d))

def main():
    from .qc_solid import reference
    OUT.mkdir(parents=True,exist_ok=True)
    master,sides=inventory()
    # Reopen all external B-reps rather than trusting the rounded index alone.
    g=reference()
    live={a.name:a.bound.flatten() for group in g.values()for a in group}
    for name,b in (master|sides[0]|sides[1]).items():
        if not (all(live[name][i]>=b[i] and live[name][i+3]<=b[i+3] for i in range(3))):
            raise ValueError('STEP outside padded index '+name)
    short=[];results=[];rows=[]
    for h in CASES:
        for j,fixed in enumerate(sides,1):
            close=sorted(compare(h,master,fixed))
            assert len(close)==2304
            rows.extend([[h.case,'T'+str(j),*s]for s in close[:12]])
            q=close[0]
            count=sum(x[0]<=0 for x in close)
            results.append(dict(case=h.case,tool='T'+str(j),pairs=len(close),
                             unseparated=count,lower_mm=q[0],arm=q[1],parked=q[2]))
            short.append([h.case,'T'+str(j),len(close),count,*q[:3]])
    header='case tool lower_mm arm parked box_X_mm box_Y_mm box_Z_mm'.split()
    write(OUT/'Nearest.csv',header,rows)
    write(OUT/'Stroke.csv','case tool pairs unseparated lower_mm arm parked'.split(),short)
    for v in short:print(*v,flush=True)
    if any(v[3] for v in short):raise ValueError('unresolved boxes')
    names=['Index-C.csv']+[('Umbilical-C'if g=='Umbilical'else g)+'.step'
                            for g in (*ARM,*TOOL[0],*TOOL[1])]
    report=dict(scope='Customer-side envelope only. Excludes OEM parts, elastic motion and release.',
      coordinate='A61, X=u, Y=d-99, Z=v. Robot moves -Y. Tool and rack fixed.',
      reopened=len(live),moving=len(master),parked=[len(q)for q in sides],
      excluded=['NoGo','Gauges','SIP','Master','Tool1','Tool2'],
      stroke_mm=[0,16],pivot_xyz_mm=[0,PIVOT,0],index_pad_mm=MARGIN,
      cases=[asdict(h)for h in CASES],results=results,
      checks=sum(v[2]for v in short),source_sha256={n:sha(RF/n)for n in names},
      order=False,motion=False)
    (OUT/'Stroke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
