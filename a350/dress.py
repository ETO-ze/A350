"""Nominal cold-position dress, all lengths millimetres. No elastic solution.

Rigidly mounted leads use their own frame. Free spans blend between frames.
A rolling reversal on a cylindrical surface maintains the centre-line length as
the relative angle varies. Form and retain these loops with flexible carriers;
the model does not assume a bare loose lead can hold its shape in gravity.
"""
from dataclasses import dataclass
import math
import numpy as np
from .kinematics import frames,offset,rx,ry,rz
from . import spec as s

@dataclass
class Path:
    name:str
    p:np.ndarray
    radius:float
    bend:float
    frame:str
    mat:str
    ends:str
    @property
    def length(self):return float(np.linalg.norm(np.diff(self.p,axis=0),axis=1).sum())
# FCB-2 minimum reference radius 28.8 mm. The nominal 300 mm SM
# junction falls on a vertical tangent between the two retaining jaws.
LAMP_BEND=36.
def camera_nodes(shift=0.,rise=0.):
    # ace USB rear: Micro-B lies 7.6 from bottom of a 29 square.
    # The mounting (bottom) face is against V04, i.e. towards +Y.
    return [(shift,236.9,796.3+rise),(shift,236.9,895.+rise),
            (-6.5,449.,895.+rise),(-6.5,449.,62.),(-6.5,496.,62.)]

def lamp_nodes(shift=0.,rise=0.):
    if (shift,rise) not in ((0.,0.),(-22.5,12.)):raise ValueError('unknown lamp pose')
    a,b=(46.,42.)if shift else(61.,33.)
    z=724.25+rise
    return [(shift,290.,z),(shift,344.,z),(a,379.,z),(a,449.,z),
            (6.5,449.,z-b),(6.5,449.,78.),(6.5,496.,78.)]

def round_path(nodes,radius,n=10):
    a=np.array(nodes,float)
    v=np.diff(a,axis=0)
    d=np.linalg.norm(v,axis=1)
    if np.min(d)<1.e-4:raise ValueError(str(a))
    u=v/d[:,None]
    da=np.arccos(np.clip((u[:-1]*u[1:]).sum(axis=1),-1.,1.))
    half=np.tan(.5*da)
    cuts=half*radius
    for i,x in enumerate(d):
        w=slice(max(i-1,0),i+1)
        m=cuts[w].sum()
        if m>.975*x:cuts[w]*=.975*x/m
    if not len(cuts):return a,999.
    r=cuts/np.maximum(half,1.e-10)
    u0=u[:-1]
    e=u[1:]-u0*np.cos(da)[:,None]
    e/=np.maximum(np.linalg.norm(e,axis=1),1.e-10)[:,None]
    h=np.linspace(0,1,n)[None,:]*da[:,None]
    pts=(a[1:-1]-u0*cuts[:,None])[:,None,:]+r[:,None,None]*(
        u0[:,None,:]*np.sin(h)[:,:,None]+e[:,None,:]*(1-np.cos(h))[:,:,None])
    return np.vstack((a[0],pts.reshape(-1,3),a[-1])),float(min(np.where(da<1.e-5,999.,r)))
def rolling(a,R,z0,z1,base=0.,end=0.,c=92.,n=40):
    """Degrees. Travel inward with increasing angle, reverse and go outward.
    z is height for J1 and length along the wrist for J6. Reflection permits
    a negative signed radius. End and base are zero-clock swivel positions.
    """
    b=.5*(z1-z0);m=z0+b
    t=math.radians(.5*a+c)
    phi=np.linspace(math.radians(base),t,n)
    v=np.linspace(0,np.pi,n)
    tail=np.linspace(t,math.radians(a+end),n)
    ang=np.r_[phi,(t+b/abs(R)*np.sin(v))[1:-1],tail]
    h=np.r_[phi*0.+z0,(m-b*np.cos(v))[1:-1],tail*0.+z1]
    return np.column_stack((R*np.sin(ang),-abs(R)*np.cos(ang),h)),abs(b)/math.sqrt(1+(b/R)**2)
def apply(T,p):
    return np.asarray(p)@T[:3,:3].T+T[:3,3]
def routes(q,F=None,*,only=None,n=10):
    if F is None:F={str(i):a for i,a in enumerate(frames(q))}
    out={}
    def put(name,r,pts,b,group,ends='',mat='Rubber'):
        if only and name not in only:return
        out[name]=Path(name,np.asarray(pts),r,b,str(group),mat,ends)
    def cable(name,r,g,pts,b,ends='',mat='Rubber'):
        if only and name not in only:return
        curve,minr=round_path(pts,b,n)
        put(name,r,curve,minr,g,ends,mat)
    def slack(name,r,g,fn,b,target,ends):
        if only and name not in only:return
        # Vary one free control station in the available outboard space,
        # conserving strand length while tangents stay attached to each clamp.
        def shape(d):
            p,r0=round_path(fn(d),b,n)
            return p,r0,np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
        lo,hi=0.,74.
        p,l,m=shape(lo)
        if m<target:
            a=target-m;t=shape(hi)[2]-target
            if t<0:raise ValueError(('insufficient slack',name))
            for _ in range(12):
                d=lo+(hi-lo)*np.clip(a/(a+t),.12,.88)
                p,l,x=shape(d)
                if abs(x-target)<.005:break
                if x>target:hi=d;t=x-target
                else:lo=d;a=target-x
        put(name,r,p,l,g,ends)
    def inframe(g,src,*xyz):
        p=apply(F[str(src)],xyz)-F[str(g)][:3,3]
        return p@F[str(g)][:3,:3]
    cable('P0',11.5,0,[(-424.,-117.,56.),(0.,-117.,56.)],50.,'CAB ↔ W01')
    p,r=rolling(-q[0],117.,56.,166.,c=95.,n=4*n)
    put('P1',11.,p,r,0,'W01 ↔ A13')
    # x<0 is the harness side of the shoulder. Enter both clamps in line.
    q2=lambda *p:inframe(1,2,*p)
    slack('P2',10.2,1,lambda d:[(0.,-117.,166.),(-80.,-117.,166.),
        (-101.-d,-57.,224.),q2(-74.,67.,3.),q2(11.,67.,0.),q2(11.,108.,0.)],
        35.,358.,'A13 ↔ K13')
    q3=lambda *p:inframe(2,3,*p)
    q4=lambda *p:inframe(2,4,*p)
    slack('P3',9.6,2,lambda d:[(11.,108.,0.),(11.,153.,0.),(-47.,181.,78.),
        q3(-50.-d,9.,101.),q3(-50.,89.,73.),q4(-47.,126.,0.),q4(-47.,164.,0.)],
        37.,474.,'K14 ↔ K15')
    # The separate plug bodies are in engineering/plugs.py.
    cable('M1',3.2,0,[(.57,-43.1,35.207),(.57,-90.,35.207),(-26.,-108.,37.),(-54.,-117.,56.)],27.,'M1 ↔ P0')
    cable('M2V',2.7,1,[(-44.45,-54.3,187.09),(-44.45,-117.,187.09),(-80.,-117.,166.)],24.,'M2V ↔ P2')
    cable('M2D',1.8,1,[(-44.,-48.3,200.89),(-44.,-92.,200.89),(-86.,-100.,182.)],19.,'M2D ↔ P2','PVC-B')
    cable('M3',3.2,2,[(-12.93,209.93,49.11),(-12.93,209.93,100.),(-47.,191.,98.),(-43.,191.,62.)],20.,'M3 ↔ P3')
    cable('M4',3.2,3,[(.59,59.307,43.2),(.59,59.307,82.),(-56.,79.,76.)],24.,'M4 ↔ P3')
    cable('M5',3.2,4,[(-19.693,243.1,.57),(-19.693,278.,.57),
        (-34.,278.,48.),(-48.,202.,48.),(-47.,164.,0.)],24.,'M5 ↔ K16')
    q5=lambda *p:inframe(4,5,*p)
    slack('M6',3.2,4,lambda d:[q5(-38.5,51.57,-.09),q5(-91.-d,51.57,-.09),
        (-84.-d,171.,0.),(-47.,164.,0.)],24.,147.,'M6 ↔ K16')
    for tag,x in [('D1',-313.),('D2',313.)]:
        dep=-47. if tag=='D1' else -60.
        cable(tag,1.85,0,[(x,-46.,78.4),(x,-46.,dep),(-424.,-46.,dep)],21.,'D04 ↔ CAB')
    cable('V1',3.15,0,camera_nodes(),42.,'CAM ↔ PC')
    cable('V2',3.15,0,lamp_nodes(),LAMP_BEND,'LDR ↔ PD4')
    # Wrist loom. P4 through P6 are kept separate from the two CAN trunks.
    wrist(q,cable,put,slack,q5,n)
    nodes(cable)
    return out

def wrist(q,cable,put,slack,q5,n):
    # Axial relief at the back of the wrist. Positive J6 rotates -Z towards -X.
    slack('P4',8.4,4,lambda d:[(-47.,164.,0.),(-47.,194.,0.),(-95.-d,214.,-6.),
        q5(-117/math.sqrt(2),39.,61/math.sqrt(2)),q5(-89/math.sqrt(2),39.,89/math.sqrt(2))],32.,141.,'K16 ↔ J5')
    p,b=rolling(q[5],-89.,39.,97.,base=135.,end=0.,c=207.,n=4*n)
    put('P5',8.4,p[:,[0,2,1]],b,5,'J5 ↔ J6')
    cable('P6',8.4,6,[(0.,97.,-89.),(38.,97.,-89.),(64.,97.,-55.),
        (64.,97.,5.)],28.,'J6 ↔ MC')
    cable('EM',2.8,6,[(0.,s.SEAM-8.6,-103.9),(0.,s.SEAM-8.6,-154.),
        (60.,97.,-154.),(60.,97.,-62.)],30.,'M8-cable-main ↔ P6')
def nodes(cable):
    # In the tool frame +X is right, Y is towards the work and Z towards camera mast.
    def p(a,L,h):
        return [math.sin(math.radians(a))*L,s.SEAM-h,math.cos(math.radians(a))*L]
    def joint(name,a,h,L,tail,color):
        cable('AH'+name,2.,6,[p(a,38.2,h),p(a,L,h)]+tail,20.,'MC-'+name+' ↔ P6',color)
    joint('5',90.,5.,65.,[(64.,97.,9.)],'PVC-B')
    joint('4',65.,10.5,64.,[(64.,97.,10.)],'Ash')
    joint('3',-65.,10.5,69.,[(-52.,91.,58.),(41.,93.,63.),(65.,97.,26.),(64.,97.,7.)],'Ash')
    joint('LOCK',25.,5.,65.,[(55.,120.,50.),(64.,97.,7.)],'PVC-Y')
    joint('UNLOCK',-25.,5.,67.,[(0.,125.,70.),(47.,111.,58.),(64.,97.,23.),(64.,97.,6.)],'PVC-R')
    # SQ sensor cable exits are an RFQ interface, not guaranteed by the standard master.
    cable('SL7',1.85,6,[(-24.1,111.,-24.1),(-47.,111.,-47.),(-13.,92.,-68.),
                           (49.,92.,-69.)],20.,'SQ U ↔ P6')
    cable('SL8',1.85,6,[(24.1,111.,-24.1),(43.,111.,-43.),(64.,97.,-45.)],18.,'SQ L ↔ P6')
    cable('ET',2.5,'T1',[(0.,s.SEAM+8.6,-103.9),(0.,s.SEAM+8.6,-145.),
                       (0.,213.,-145.),(0.,213.,-74.)],27.,'T1-M8-tail ↔ Y')
    for sg,k in ((-1,'C'),(1,'O')):
        x=sg*5.8
        cable('DS'+k,1.4,'T1',[(x,s.GRIP+21.,-13.8),(x,225.,-13.8),
                            (x,225.,-42.),(0.,213.,-74.)],15.,'T1-'+k+' ↔ ET')
def world_paths(q,F=None,**kw):
    if F is None:F={str(i):a for i,a in enumerate(frames(q))}
    rows=routes(q,F,**kw)
    for c in rows.values():
        if c.frame in F:c.p=apply(F[c.frame],c.p)
    return rows
