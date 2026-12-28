"""Last 205 mm of the R89 exit arc, expressed in J6 (u,d,v).

The eight lines morph smoothly over 95 mm *inside* the existing P5 envelope.
s is always the distance along the reference centreline of the full P5.
The eight individual arcs have different lengths. No extra stock is issued.
"""
import math,itertools
import numpy as np
from scipy.spatial import cKDTree
from numpy.polynomial.legendre import leggauss
from .flex_pack import profile,read,save,requirement,D,P5_BLEND,P5_START
from .flex_slip import blend
from .fan_geometry import norm,dense
from a350 import fan,loom
from a350.vision import write
R=89.
ARC=205.
L=R*math.radians(279.)+29.*math.pi
theta=math.radians(float(read(D/'Reclock.csv')[-1][-1]))
M=np.array([[math.cos(theta),math.sin(theta)],[-math.sin(theta),math.cos(theta)]])
A=profile(5);B=profile(6)
assert set(A)==set(B)==set(fan.guides())
assert abs(theta-math.radians(56.175))<1.e-8
def local(k,s,der=0):
    w=np.asarray(s,float)
    b=blend(w,P5_START,P5_BLEND)
    if der:
        theta_=math.pi*np.clip((w-P5_START)/P5_BLEND,0.,1.)
        b=(math.pi/(2*P5_BLEND))*np.sin(theta_)
    a=np.array(A[k][:2]);c=np.array(B[k][:2])
    return (0. if der else a)+b[...,None]*(c-a)
def point(k,s,der=0):
    """Positive derivative goes toward the outlet. Constant clock on this arc."""
    a,b=(local(k,s)@M).T
    t=(np.asarray(s)-L)/R
    if der:
        h,g=(local(k,s,1)@M).T
        return np.stack([h*np.sin(t)+(R+a)*np.cos(t)/R,g,-h*np.cos(t)+(R+a)*np.sin(t)/R],axis=-1)
    return np.stack([(R+a)*np.sin(t),97.+b,-(R+a)*np.cos(t)],axis=-1)
def stations():
    return np.array([L-ARC,P5_START,P5_START+.25*P5_BLEND,P5_START+.5*P5_BLEND,
                     P5_START+.75*P5_BLEND,P5_START+P5_BLEND,L])
def grid(q=3):
    z=stations()
    return np.r_[np.concatenate([np.linspace(a,b,int(math.ceil((b-a)/q))+1)[:-1]
                    for a,b in zip(z,z[1:])]),z[-1]]
def lengths(k,s):
    x,w=leggauss(13)
    t=(s[:-1,None]+s[1:,None])*.5+np.diff(s)[:,None]*x*.5
    vel=point(k,t.ravel(),1).reshape(len(s)-1,len(x),3)
    return np.r_[0.,np.cumsum((norm(vel)@w)*np.diff(s)*.5)]
def closest(i,j):
    a=np.array(A[i][:2])-A[j][:2]
    b=np.array(B[i][:2])-B[j][:2]
    v=b-a
    w=np.clip(-a@v/max(v@v,1.e-20),0.,1.)
    return float(norm(a+w*v)),float(w)
def bounds():
    # In the reference offset plane every point travels on a segment.
    # Convexity bounds the radius. h and j bound its first/second derivative.
    lower=R-8.4;upper=R+8.4
    velocity=lower/R
    shift=max(norm(np.array(A[k][:2])-B[k][:2])for k in A)
    h=shift*math.pi/(2*P5_BLEND);j=h*math.pi/P5_BLEND
    acc=upper/R**2+2*h/R+j
    bend=velocity**2/acc
    # Distance squared in cylindrical coordinates is
    # |(rho_i,d_i)-(rho_j,d_j)|² + 4 rho_i rho_j sin²(delta_s/(2R)).
    # For |delta_s|>=14, the latter term alone covers every pair.
    # Otherwise linearise sin from below by its chord on [0,14/(2R)].
    # Minimise max(0,D-h*|delta_s|)² + (a*delta_s)² to cover unequal s.
    gap=14.;a=2.*lower*math.sin(gap/(2.*R))/gap
    assert gap<=ARC<math.pi*R and a*gap>max(A[k][2]for k in A)+2.
    minwall=min(8.4-norm(t[k][:2])-t[k][2]*.5 for t in (A,B)for k in A)
    assert minwall>.374 and bend>55. and acc<.016
    pairs=[]
    for left,right in itertools.combinations(A,2):
        direct,w=closest(left,right)
        radius=(A[left][2]+A[right][2])*.5
        lower_gap=direct*a/np.hypot(a,h)-radius
        assert lower_gap>.134,(left,right,lower_gap)
        pairs.append([left,right,*np.round([direct-radius,w,lower_gap],6)])
    # Bore in A62Q and K26 spans u = -5.6..+5.6. At a given u and d the
    # radial offset of any point on the swept Ø16.8 bundle increases by at
    # most rho - sqrt(rho²-u²). Its maximum occurs at the smallest rho.
    def space(half):
        return 9.9-8.4-(lower-math.sqrt(lower**2-half**2))
    assert space(5.6)>1.30 and space(7.)>1.19
    return dict(rim_mm=round(float(minwall),6),max_shift_mm=round(float(shift),6),
        gap_mm=min(r[-1]for r in pairs),R_min_mm=round(float(bend),5),
        bore_half_width_mm=5.6,radial_room_mm=round(space(5.6),6),
        speed_upper=upper/R+h,acceleration_upper=acc),pairs
def bridge():
    # Compare the real compact-to-wide inlets with all ten outgoing branches.
    # Different lines get no shared-clamp exclusion. Same continuous line:
    # skip only the adjoining 18 mm (at that join it has two rings tangent
    # at the common point), then check both non-adjacent subdomains.
    h=.025
    bnd,_=bounds()
    p=np.linspace(L-ARC,L,1+math.ceil(ARC*bnd['speed_upper']/h))
    ins={k:point(k,p) for k in A}
    trees={k:cKDTree(v) for k,v in ins.items()}
    old={k:cKDTree(v[p<=L-18.])for k,v in ins.items()}
    out=[]
    # Sample the exact cubic forms, with a speed bound per piece rather
    # than a chord estimate. Debit another 0.0002 for the two SQ elbows.
    from .fan_geometry import Form
    for name,obj in fan.fixed(401).items():
        if name in A:
            g=fan.guides()[name];f=Form(g)
            _,v=f.bound()
            mid=f.pos(np.linspace(0,f.end,math.ceil(f.end*v/h)+1))
            a=dense(np.array([g.anchor,g.points[0]]),h)
            b=dense(np.array([g.points[-1],g.plug]),h)
            q=np.vstack([a[:-1],mid,b[1:]])
        else:q=dense(obj.p,h)
        assert norm(np.diff(q,axis=0)).max()<h+1.e-6
        s=np.r_[0.,np.cumsum(norm(np.diff(q,axis=0)))]
        for k,t in trees.items():
            rad=A[k][2]/2+obj.radius
            lim=rad+3.
            d=t.query(q if k!=name else q[s>=18.],distance_upper_bound=lim)[0].min()
            if k==name:d=min(d,old[k].query(q,distance_upper_bound=lim)[0].min())
            # Use 2h for endpoint rounding and the two sample uncertainties.
            dl=min(lim,d)-rad-2*h-.0002
            assert dl>.32,(k,name,dl)
            out.append([k,name,round(dl,6),'同线仅跳过两侧都在 18 内的相邻段' if k==name else '全段'])
    assert len(out)==80
    return out

def verify_axis():
    from a350.flex import paths
    from a350.kinematics import frames
    from a350.dress import apply
    worst=0.;count=0
    for q in np.arange(loom.LIMITS[5][0],loom.LIMITS[5][1]+.5):
        pose=[0.,70.,-70.,0.,-79.,float(q)]
        f=frames(pose)
        p=paths(pose,only={'P5'},n=30)['P5']
        local=apply(np.linalg.inv(f[6])@f[5],p.p[-120:])
        t=np.linspace(-math.radians(207.-q*.5),0.,len(local))
        ref=np.column_stack((R*np.sin(t),t*0.+97.,-R*np.cos(t)))
        worst=max(worst,float(norm(ref-local).max()))
        assert np.allclose(local[-1],[0.,97.,-R]) and abs(p.radius-8.4)<1.e-10
        count+=1
    assert count==220 and worst<1.e-8,worst
    return count,round(worst,9)
def main():
    b,pairs=bounds()
    qnum,delta=verify_axis()
    assert len(pairs)==28
    z=stations()
    Lmin=math.radians(207.-.5*loom.LIMITS[5][1])*R
    assert Lmin>ARC and L-ARC<P5_START<P5_START+P5_BLEND<L
    sample=[];route=[];max_weld=0.
    for k,guide in fan.guides().items():
        loc=point(k,z)
        err=float(norm(loc[-1]-guide.anchor));max_weld=max(max_weld,err)
        t=point(k,L,1)
        assert err<1.e-8 and norm(t/norm(t)-fan.X)<1.e-9
        assert b['R_min_mm']>requirement(k) and guide.dia==A[k][2]==B[k][2]
        l=lengths(k,z)
        chord=point(k,np.linspace(z[0],z[-1],8001))
        assert abs(norm(np.diff(chord,axis=0)).sum()-l[-1])<1.e-5
        route.append([k,guide.dia,round(l[-1],5),round(l[-1]-ARC,5),round(err,8)])
        for i,r in enumerate(z):
            sample.append([k,i,*np.round([r,L-r,l[-1]-l[i],*local(k,r),*loc[i]],5)])
    check=bridge()
    save('K26Marks','组号 标位 P5中线弧长_mm 从夹口沿中线回量_mm 从夹口沿本线回量_mm 局部横_mm 局部竖_mm J6_u J6_d J6_v',sample)
    save('K26Arc','组号 OD_mm 末205实际弧长_mm 相对中线差_mm 出口对接差_mm',route)
    save('K26Gaps','线1 线2 同站间隙_mm 最紧插值系数 空间间隙下界_mm',pairs)
    save('K26Join','来线 出线 净距计算下界至2.9498_mm 范围',check)
    result=dict(scope='P5 last 205 mm on the exit R89 arc in J6. Constant local clock, round tubes. K26 centre u=0 d=97 v=-89. No preload, elastic contact, installation error, life or measured OD here. Read FanGap for downstream, Sections for upstream.',
        J6_checks=qnum,J6_curve_error_mm=delta,centre_length_mm=round(L,6),final_arc_min_mm=round(Lmin,6),transition_mm=[P5_START,P5_START+P5_BLEND],
        from_K26_mm=[round(L-P5_START,5),round(L-P5_START-P5_BLEND,5)],
        exit_angle_deg=round(math.degrees(theta),4),grid_count=len(sample),same_arc_pairs=len(pairs),
        join_pairs=len(check),join_gap_mm=min(r[2]for r in check),max_join_error_mm=round(max_weld,9),
        **b)
    write(D/'K26.json',result)
    print(result)
if __name__=='__main__':main()
