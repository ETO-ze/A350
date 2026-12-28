"""Lower distance between two round conductors on a bent, twisted axis.

Finite set of P1-P5 poses, continuous station variable per span. The axis is
C1, piecewise C2. Sections interpolate with common raised-cosine weights in
a parallel transported frame plus constant spin. Ended conductors stop at
their tap projection. This does not address bodies in a branch, its lead-out
or installations that fail to retain the assumed centre curves.
"""
from itertools import combinations
from math import sin,sqrt,pi,hypot,radians,dist,floor
import json
import numpy as np
from a350.vision import write
from .span_shape import TAGS,RADS,FAR,digest
from .flex_pack import D,profile,save,read,P5_START,P5_BLEND
from .wrist_throat import ARC
NEAR=12.
OVERLAP=27.
def down(x):return floor((x-1.e-9)*1.e6)/1.e6
def norm(p):return hypot(*p[:2])

def near_refine(p,v,t,r,spin,w,k,c,half,d,A,span):
    """Split the 95 mm blend into cells. End cells include constant tails.

    A high lateral speed and the worst spacing need not coincide. For the
    first 1.25 mm either way allow the neighboring cell(s) in the derivative
    bound. Beyond that use the full global derivative and the constrained
    minimum of the quadratic (its vertex may lie outside that interval).
    """
    first=1.25
    far=min(NEAR,max(first,d*w/A))
    upper=sqrt(d*d-2*d*w*far+A*far*far)
    cells=np.linspace(0.,1.,49)
    f=.5-.5*np.cos(pi*cells)
    u=np.clip(t,f[:-1],f[1:])
    local=np.minimum(np.linalg.norm(p[None,:]+v[None,:]*u[:,None],axis=1),half+.75)
    # The peak of sin(pi*f) is at f=.5. Intervals adjoining 0 and 1
    # include both the blend portion and the constant exterior.
    q=np.clip(.5,cells[:-1]-first/span,cells[1:]+first/span)
    speed=spin*r+(w-spin*r)*np.sin(pi*q)
    coeff=c*c-local*(1.+r*k)*k
    if np.min(coeff-speed*speed)<=0.:return 0.
    return min(upper,float(np.min(local*np.sqrt(1.-speed*speed/coeff))))

def clearance(R,spin,diam,a,b,axis_far,span=95.):
    """i, j start at a common station, then move j by x.

    Write k=1/R, r=max |offset_j| and w=max transverse speed due to
    interpolation and added clock. On a parallel frame the normal-plane
    projection of the change of point j is at most
          (1+k*r)*k*x^2/2 + w*x.
    The axis chord projected on the initial tangent is >= sin(k*x)/k
    for k*x<=pi/2. The final offset can subtract at most r*sin(k*x).
    Thus for x<=NEAR the tangent projection is at least c*x. The squared
    distance >= d^2 - 2*d*w*x + (c^2 - d*(1+k*r)*k)*x^2.
    Minimize this quadratic, also when d is a smaller positive lower
    bound than the actual planar spacing. If the normal allowance exceeds
    d the normal part d^2-2*d*allowance is already negative.

    For NEAR<=x<=FAR use the tangent bound alone. For larger x use a
    separate nonlocal chord check. Across a join we need only the two
    OVERLAP windows. At mid distance project both halves on the tangent
    of the join. For larger distances project on the midpoint tangent.
    """
    k=1./R
    assert 0<k*NEAR<k*FAR<pi/2 and k*OVERLAP<pi/2
    assert 0<span and 0<=spin<.01
    rows=[];limit={}
    for i,x in a.items():
        y=b.get(i,x)
        assert x[2]==y[2]
        r=max(norm(x),norm(y))
        w=spin*r+dist(x[:2],y[:2])*pi/(2*span)
        assert r+x[2]/2<diam*.5
        limit[i]=r,w
    for i,j in combinations(sorted(a),2):
        both=i in b and j in b
        p=np.subtract(a[i][:2],a[j][:2])
        v=np.subtract(b[i][:2],b[j][:2])-p if both else np.zeros(2)
        t=float(np.clip(-(p@v)/max(1e-15,v@v),0.,1.))
        plane=norm(p+t*v)
        half=(a[i][2]+a[j][2])/2
        # A cap is a valid lower bound and keeps the quadratic convex.
        d=min(plane,half+.75)
        options=[]
        for key in [i,j]:
            # With one line ending before the blend, hold it at its own
            # true station. Only move the line which continues past the tap.
            if (i in b)!=(j in b) and key not in b:continue
            r,w=limit[key]
            c=(1-k*r)*sin(k*NEAR)/(k*NEAR)
            A=c*c-d*(1+k*r)*k
            if A>w*w:
                plain=d*sqrt(1.-w*w/A)
                tighter=near_refine(p,v,t,r,spin,w,k,c,half,d,A,span) if both and w>spin*r else 0.
                options.append((max(plain,tighter),key,w,A,plain))
        assert options,(i,j,R)
        local,key,w,A,plain=max(options)
        rmax=max(limit[i][0],limit[j][0])
        middle=(1.-k*rmax)*sin(k*NEAR)/k
        remote=axis_far-limit[i][0]-limit[j][0]
        val=min(local,middle,remote)-half
        rows.append([i,j,down(val),down(plane-half),round(t,6),key,round(w,9),
                     down(A),down(local-half),down(middle-half),down(remote-half),down(plain-half)])
    # Include a remote fold back onto the same wire. Local portions are
    # contiguous, so this check starts at NEAR. No claim about a kink.
    selfgap=min(min((1.-k*r)*sin(k*NEAR)/k,axis_far-2*r)-a[k1][2]
                for k1,(r,w)in limit.items())
    return rows,down(selfgap)

def calculate(d):
    data=d['routes']
    out=[];rows=[];detail={}
    assert d['inputs']==digest() and d['far_mm']==FAR and sum(d['frames'])==78702
    assert P5_START==360. and P5_BLEND==95.
    S=[profile(i)for i in (0,1,2,4,5)]
    E=[profile(i)for i in (1,2,3,5,6)]
    marks={k:(float(a),float(b))for k,a,b in read(D/'Reclock.csv')[1:]}
    assert all(marks[t][1]==marks[u][0]for t,u in zip(TAGS,TAGS[1:]))
    # P2 and P3 drop short branches before the blend. P3x remains unchanged
    # for the last 19 mm, which covers both sides of the near-join proof.
    assert set(S[1])-E[1].keys()=={'AX-03','AX-04'} and 77.5+NEAR<210.
    assert set(S[2])-E[2].keys()=={'AX-05','AX-06','C01','AX-07','AX-08'} and 349.<360.
    def spin_limit(t):
        r=data[t]
        # In P5 the last 205 mm must match the independent K26 trial jig.
        # Charge all residual rotation to the remaining part of the loop.
        l=r['min_length_mm']
        f=l/(l-ARC) if t=='P5' else 1.
        return radians(r['twist_deg_m']+.0001)*.001*f
    for idx,t in enumerate(TAGS):
        row=data[t]
        L=row['min_length_mm']
        if t=='P2':assert L>=210.+95.+NEAR
        if t=='P3':assert L>=360.+95.+NEAR
        for joint in ([False,True] if idx<4 else [False]):
            name=t if not joint else t+'-'+TAGS[idx+1]
            endpoints=(row,)if not joint else(row,data[TAGS[idx+1]])
            R=min(r['min_radius_mm']for r in endpoints)-1.e-5
            spin=max(map(spin_limit,name.split('-')))
            if not joint:
                a,b=S[idx],E[idx];dia=2*RADS[idx]
                far=row['nonlocal_axis_mm']-1.e-5
                cand,selfgap=clearance(R,spin,dia,a,b,far)
            else:
                a=E[idx];b=S[idx+1];dia=2*max(RADS[idx:idx+2])
                assert b.keys()<=a.keys()and all(b[k]==a[k]for k in b)
                far=2.*R*sin(FAR/(2*R))
                # Both offsets are constant over the last/first 12 mm.
                # For x from 12 through 34, sin(ks)+sin(kt)>=sin(kx)
                # for s+t=x. At most 27 mm are considered on either arm.
                cand,selfgap=clearance(R,spin,dia,a,a,far)
                cand=[r for r in cand if r[0]in b or r[1]in b]
            assert selfgap>.5
            worst=min(cand,key=lambda p:p[2])
            rows.extend([[name,*r]for r in cand])
            out.append([name,len(cand),*worst[:4],selfgap])
            detail[name]=dict(pairs=len(cand),worst=worst[:4],fold_back_mm=selfgap,spin_rad_per_mm=spin)
    return rows,out,detail

def desk():
    """Arc to comb and comb to P1, both within the same 27 mm windows.

    The tangent at each end entering the arc or P1 is axial. Bound the transverse
    displacement on that side by one half of the largest second derivative
    times the squared axial distance. A circular arc on the opposite side
    contributes (1 + k*r)*k*x^2/2 + w*x. Both sides have nonnegative
    axial advance in the common tangent and the straight part contributes
    its full station distance. At 12-54 mm the sine bound is monotone.
    """
    from .comb import read_runs
    g=read_runs()
    acc={}
    for key,t in g.items():
        cs=t.cs
        assert max(abs(cs(0.,1)))<1.e-9
        if t.end==424.:assert max(abs(cs(t.end,1)))<1.e-9
        a0=2*cs.c[1]
        a1=a0+6*np.diff(cs.x)[:,None]*cs.c[0]
        acc[key]=max(np.linalg.norm(np.vstack((a0,a1)),axis=1))
    assert max(acc.values())<.023
    data=[]
    for name,R,spin,side in [('U0-P0',70.,0.,0),('P0-P1',117.,radians(.02)*.001,424)]:
        keys=sorted(k for k in g if g[k].end>=side)
        for i,j in combinations(keys,2):
            a,b=g[i],g[j]
            p,q=a.cs(side),b.cs(side)
            rho=max(norm(p),norm(q));h=spin*rho
            half=(a.diam+b.diam)*.5
            # Rotate P1 coordinates at x=0 to the marked P0 exit. The
            # digitized comb positions are within 2e-7 of that reference.
            plane=dist(p,q)-1e-6
            bend=max(acc[i],acc[j],(1.+rho/R)/R)
            d=min(plane,half+.75)
            assert 2.*OVERLAP/R<pi/2.
            mid=(R-rho)*sin(NEAR/R)
            coeff=(mid/NEAR)**2-d*bend
            assert coeff>h*h
            near=d*sqrt(1.-h*h/coeff)
            data.append([name,i,j,down(min(near,mid)-half),down(plane-half),
                         down(near-half),down(mid-half),round(bend,9)])
    assert len(data)==231+190 and min(x[3]for x in data)>.35
    return data

def main():
    d=json.loads((D/'SpanAxes.json').read_bytes())
    rows,out,record=calculate(d)
    for r in out:print(r)
    print('rows',len(rows))
    assert min(r[4]for r in out)>.134 and len(rows)==1028
    links=desk()
    save('SpanDesk','位置 甲 乙 空间间隙下界_mm 同站下界_mm 近段下界_mm 远段下界_mm 法向二阶上界_每mm',links)
    save('SpanPairs','位置 甲 乙 空间间隙下界_mm 同站最小_mm 插值系数 估计移动线 横向速度上界_mm_mm 二次项下界 近段下界_mm 中段下界_mm 远段下界_mm 未细分近段下界_mm',rows)
    save('SpanMin','位置 线对数 甲 乙 空间间隙下界_mm 同站最小_mm 自回绕下界_mm',out)
    write(D/'SpanSpace.json',dict(scope='Geometric calculation only. Round sections following nominal curves. No tap hardware, breakout beyond the centre projection, external obstacles, preload, compression, wear, fatigue or actual hose shape. P0 and P6 separately evaluated.',
        near_mm=NEAR,far_mm=FAR,interface_each_mm=OVERLAP,pair_checks=len(rows),desk_links=len(links),limits=record))
if __name__=='__main__':main()
