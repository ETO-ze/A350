"""Separation checks against the P1 rolling bend and shoulder loom segments.

All computations are in G1 with shoulder Z=194. Nominal geometry only.
No prediction of wire stiffness, friction, or response to repeated cycling.
"""
from math import hypot,sqrt,sin,cos,radians
import numpy as np
from shapely import Polygon,Point,points,distance
from a350 import reach,flex
from .assist_model import ZC,POSTS,D,STOP,AR,BY,BZ,AX
from .assist_skin import OPEN,PLATE,RING
from .assist_load import n,rows
from .assist_sweep import save
from .strand_path import Bend

ONE=11.
TWO=10.2
PAD=.125
XMIN=26.


def radial():
    """A separating cylinder or a separating horizontal plane is sufficient.

    P1 sweeps on R117, z=56..166 including the reverse bend. Its centre
    never crosses above z=166. Split the projecting frame at relative V=-14.
    All mm. Corners round inward except at the two reflex vertices.
    """
    out=[]
    def bound(label,x,y,level,method):
        radius=hypot(x,y)
        g=max(0.,117.-radius)
        z=max(0.,ZC+level-166.)
        out.append(dict(region=label,x_max_mm=n(x),abs_y_max_mm=n(y),z_min_mm=n(ZC+level),
                        clearance_mm=n(hypot(g,z)-ONE),envelope=method))
    bound('A11B',16.,63.5,-72.,'fixed')
    bound('S48-L',54.,57.,-56.,'fixed')
    bound('S48-P',40.,66.,-63.,'fixed')
    bound('S48-T',72.,56.,-69.,'fixed')
    bound('S48-F-bolts',78.,55.,-68.,'fixed')
    assert max(abs(u)for u,v in PLATE if v<=-14.)<=61.
    assert min(v for u,v in OPEN)-9.6>-14. and min(v for u,v in RING)-3.>-14.
    # A 7 mm internal fillet is used at the frame turn. The additional
    # 2 mm here is verified against the solid section in the sweep check.
    bound('S48-F-lower',78.,63.,-71.,'window frame lower')
    bound('S48-F-upper',85.,97.,-14.,'window frame upper and trim')
    # Segment runs monotonically upward. Thru the first 40.5 mm the Y
    # excursion is greatest at the smallest q2. Include the fitting OD too.
    ang=radians(39.)
    dy=(AR*cos(ang)-BY)/max(1.,AR*sin(ang)-BZ)
    bound('GS-low',AX+6.5,BY+(-14.-BZ+6.5)*dy+6.5,-54.5,'below V=-14')
    bound('GS-high',AX+6.5,92.,-14.,'above V=-14')
    # Neither A21B nor K11B adds any volume beyond the Drive originals.
    # The new exterior starts at U=33. N4-U and all screws also fit this box.
    z=32.*sin(ang)-23.4*cos(ang)
    bound('G2',54.,160.,z,'new beam hardware')
    rows('Reel',out)
    return min(out,key=lambda x:x['clearance_mm'])


def cheek_shape():
    # A polygon that contains the revised upper circular edge to .01 mm.
    p=np.array([[43.36,37.],[0.,60.],[-39.,63.]])
    c=np.linalg.solve((p[:2]-p[2])*2.,(p[:2]**2-p[2]**2).sum(1))
    r=np.linalg.norm(p[0]-c)
    t=np.arctan2(*(p-c).T[::-1])
    a=np.linspace(t[0],t[-1],257)
    assert np.all(np.diff(t)>0) and r*(1.-cos((a[1]-a[0])*.5))<.001
    pts=c+r*np.column_stack([np.cos(a),np.sin(a)])
    return Polygon([(-57.,-72.),(57.,-72.),(63.5,-31.),(63.5,10.),*pts,(-59.,44.),(-59.,-34.)]).buffer(.003)


def upper():
    """Sample the same arc-length centerlines as the Drive. A bounding disk
    on each sample includes filling radius and half the maximum station pitch.
    Angle-to-angle interpolation is *not* asserted. R350 uses reach.shoulder.
    """
    mus=[]
    cheek=cheek_shape()
    regs=[('A11B',6.,16.,cheek)]
    for i,p in enumerate(POSTS):regs.append(('T'+str(i+1),8.,78.,Point(*p).buffer(5.82)))
    for i,p in enumerate(STOP):regs.append(('P'+str(i+1),-6.5,39.5,Point(*p).buffer(8.02)))
    regs.append(('L',8.,54.,Polygon([(24.,-56.),(57.,-56.),(57.,-24.5),(24.,-24.5)])))
    for code,angles,fun in [('R350',np.linspace(39.,88.,491),reach.paths),
                             ('Drive',np.linspace(61.,88.,271),flex.paths)]:
        for angle in angles:
            x=[0.,float(angle),-85.,0.,-75.,0.]
            t=fun(x,only={'P2'},n=10)['P2']
            b=Bend(t,10)
            s=np.linspace(0.,b.lengths[-1],1+int(np.ceil(b.lengths[-1]/(2.*PAD))))
            p=b.location(s)[0]
            p[:,2]-=ZC
            a,y,z=p.T
            assert np.max(a)<11.00001 and abs(t.radius-TWO)<1e-10
            yz=points(y,z)
            ans={}
            for k,x0,x1,shape in regs:
                dx=np.maximum(0.,np.maximum(a-x1,x0-a))
                ans[k]=n(min(np.hypot(dx,distance(shape,yz)))-PAD-TWO)
            ans['outboard']=n(XMIN-max(a)-TWO-PAD)
            mus.append(dict(program=code,J2_deg=n(angle),stations=len(s),**ans,min_mm=min(ans.values())))
    rows('Loop',mus)
    return dict(rows=len(mus),stations=sum(x['stations']for x in mus),
        worst={k:min(v[k]for v in mus)for k in ans},min_mm=min(v['min_mm'] for v in mus))


def remaining():
    # P3, G2 coordinates. Each control point lies in U>=108 and X<=11
    # for -106..-48 elbow and -12..20 roll. A round_path fillet is within
    # the triangle through its two tangent points and their intersection.
    # For the tips q3 rotates U,V after q4 rotates X,Z.
    q=np.linspace(-106.,-48.,2049)*np.pi/180.
    lo=min(108.,153.,181.,min(210.+9.*np.cos(q)-101.*np.sin(q)),
           min(210.+89.*np.cos(q)-73.*np.sin(q)),
           min(210.+164.*np.cos(q)-abs(np.sin(q))*47.*sin(radians(20.))))
    assert lo==108.
    # Compute a bound for every extruded G1 feature. Plate radii have the
    # largest value at the two foot corners. Larger cover is beyond X72.
    far=hypot(57.,72.)
    assert far>=max(hypot(y,z) for y,z in [(63.5,-31.),(63.5,10.),(-39.,63.),(-59.,44.),
                          (-59.,-34.),(57.,-56.)])
    return dict(upper_min_u_mm=lo,fixed_max_r_mm=n(far),min_mm=n(min(lo-far-9.6,XMIN-11.-9.6)))


def frame_check():
    from .geometry import box,bbox,op,BRepAlgoAPI_Common,Assembly
    from .assist_skin import shroud
    a=Assembly()
    shroud(a)
    f=a.parts['S48-F']
    x=bbox(op(BRepAlgoAPI_Common,f.solid,box(-120.,120.,-100.,-14.,-2.,10.)))
    assert max(abs(x[:,0]))<63.
    return x.tolist()


def main():
    result={'P1':radial(),'P2':upper(),'P3':remaining(),'frame':frame_check()}
    save('Loom',result)
    print(result,flush=True)
    assert result['P1']['clearance_mm']>2. and result['P2']['min_mm']>3. and result['P3']['min_mm']>4.


if __name__=='__main__':main()
