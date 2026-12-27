"""Planar clearance for the three specified rounded-corner nests (mm and degrees).

This is a dimensional screen, not a general collision detector. For a part
with corner radius r >= pocket radius R, eroding the pocket by a disk
of radius r leaves a rectangle. It suffices to project the part's inner
rectangle and inflate its half extents by r. Markers do not measure bottom
contact, tilt, vertical motion, hook engagement or in-flight slip.
"""
import math
# Finished width, length, outer radius; matching cavity dimensions.
NESTS={'W11':((80.,60.,5.),(82.,62.,2.5)),
       'W12':((64.,52.,3.),(66.,54.,2.5)),
       'WB1':((111.,108.,6.),(114.,111.,3.))}
OBSERVED=(.16,.22)  # translation per axis and yaw, same values as the holdout limits
CARRIED=(.36,.40)  # T1 grip fitting sweep. Also used as a provisional screen for T2.
def seat(layout,tool):
    from .fixtures import LAYOUTS
    if layout not in LAYOUTS or tool not in ('T1','T2'):raise ValueError('unknown fixture or tool')
    return 'W12'if tool=='T2'else 'W11'if layout=='P1'else'WB1'
def screen(name,pose=(0.,0.,0.),error=(0.,0.),*,part=None,pocket=None):
    if name not in NESTS:raise ValueError("unknown seat")
    p,q=NESTS[name]
    w,h,r=p if part is None else part
    u,v,R=q if pocket is None else pocket
    x,y,a=pose
    e,b=error
    if not all(type(z)in (int,float) and math.isfinite(z)and abs(z)<1.e5 for z in (w,h,r,u,v,R,x,y,a,e,b)):
        raise ValueError('finite dimensions and pose required')
    if not(0<r<min(w,h)/2 and 0<=R<min(u,v)/2 and R<=r and e>=0 and b>=0 and abs(a)+b<=5):
        raise ValueError('check radii (part >= pocket), non-negative tolerances and yaw up to 5 degrees')
    W=w/2-r;H=h/2-r
    # Maximise A*cos(t)+B*sin(t) over the complete angular error interval.
    lo=math.radians(max(0.,abs(a)-b));hi=math.radians(abs(a)+b)
    def extent(A,B):
        z=min(hi,max(lo,math.atan2(B,A)))
        return A*math.cos(z)+B*math.sin(z)+r+e
    gx=u/2-extent(W,H);gy=v/2-extent(H,W)
    gaps=[gx+x,gx-x,gy+y,gy-y]
    edge=('X-','X+','Y-','Y+')[gaps.index(min(gaps))]
    return dict(seat=name,pose=list(pose),error=list(error),part=[w,h,r],pocket=[u,v,R],
                side_mm=dict(zip(('X-','X+','Y-','Y+'),map(lambda t:round(t,6),gaps))),
                nearest=edge,minimum_mm=round(min(gaps),6),
                status='clear' if min(gaps)>.5e-6 else 'interference_or_touch')
def require(name,pose,error,where):
    report=screen(name,pose,error)
    if report['status']!='clear':
        raise ValueError(f"pocket clearance {where} {name} {report['nearest']} {report['minimum_mm']:.6f} mm")
    return report['minimum_mm']
def target(layout,tool,x_um,y_um):
    return require(seat(layout,tool),(x_um/1000.,y_um/1000.,0.),CARRIED,'planned output')
def command(sub):
    t=sub.add_parser('seat',help='离线计算工件在定位座内的四边间隙，单位 mm、度')
    t.add_argument('name',choices=tuple(NESTS))
    t.add_argument('--pose',nargs=3,type=float,default=(0.,0.,0.),metavar=('DX','DY','YAW'))
    t.add_argument('--error',nargs=2,type=float,default=(0.,0.),metavar=('XY','ANGLE'))
    for k in ('part','pocket'):t.add_argument('--'+k,nargs=3,type=float,metavar=('WIDTH','LENGTH','R'))
    t.add_argument('--save')
