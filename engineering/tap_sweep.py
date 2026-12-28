"""Analytic arclength sweeps of the breakout zones on the existing motion batch."""
from pathlib import Path
from functools import lru_cache
import hashlib
import numpy as np
from scipy.spatial import cKDTree
from .span_shape import points,MARKS,digest
from .strand_path import Bend,spans,mag,unit,carrying
from .tap_lead import tables,dense,floor
from .tap_base import save
from .tap_m3 import P
from a350 import flex,reach,spec
from a350.kinematics import rx,ry
from a350.vision import write
N=10
FIX=91.2
RAMP=24.
CACHE=spec.ROOT/'build'/'tap-replay'
@lru_cache(None)
def batch():
    return points()
def blocks(tag):
    sets,sizes,ticks,ident=batch()
    data=dict(sets)[tag]
    sha=hashlib.sha256((digest()+ident+'tap.blocks.v1'+
        (Path(__file__).with_name('strand_path.py')).read_text(encoding='utf8')).encode()).hexdigest()
    cache=CACHE/f'{tag}-{N}.npz'
    CACHE.mkdir(parents=True,exist_ok=True)
    if cache.is_file():
        with np.load(cache)as f:
            if f['sha'].item()==sha and np.array_equal(f['q'],data):
                return f['q'],f['p']
    q=carrying()
    i={'P2':1,'P3':2,'P4':4}[tag]
    rows=[]
    for j,(theta,r,alt)in enumerate(data):
        q[i]=theta;q[3]=r
        path=(reach.paths if alt else flex.paths)(q,only={tag},n=N)[tag]
        rows.append(path.p)
        if j%5000==0:print(tag,'route',j,flush=True)
    np.savez(cache,sha=sha,q=data,p=rows)
    return np.array(data),np.array(rows)
def split(p):
    d=p[:,1::N]-p[:,::N]
    t=unit(d)
    angle=np.arccos((t[:,1:]*t[:,:-1]).sum(axis=-1).clip(-1,1))
    radius=.5*mag(p[:,N::N]-p[:,1:-1:N])/np.sin(.5*angle)
    L=np.empty((len(p),2*t.shape[1]-1))
    L[:,::2]=mag(d)
    L[:,1::2]=radius*angle
    return t,radius,angle,np.cumsum(L,axis=1)
def angles(tag,values,t):
    z=np.zeros_like(t[:,0]);z[:,2]=1.
    n=z
    for a,b in zip(t[:,:-1].transpose(1,0,2),t[:,1:].transpose(1,0,2)):
        n=n-((n*b).sum(1)/(1.+(a*b).sum(1)))[:,None]*(a+b)
    v,r=np.radians(values[:,:2]).T
    a,b,c,d=np.cos(v),np.sin(v),np.cos(r),np.sin(r)
    end=np.array([d,-b*c,a*c]).T if tag!='P4'else np.array([np.zeros_like(v),a,b]).T
    assert abs((end*t[:,-1]).sum(axis=1)).max()<1.e-7
    val=np.degrees(np.arctan2((np.cross(n,end)*t[:,-1]).sum(1),(n*end).sum(1)))
    return (val-MARKS[tag]+180.)%360.-180.
def balls(cs,h=.145):
    """All points on each original cubic are in the ball of its four control points."""
    cs=dense(cs,h)
    a,b=cs.x[:-1],cs.x[1:]
    s=(b-a)[:,None]/3.
    p=np.stack([cs(a),cs(a)+s*cs(a,1),cs(b)-s*cs(b,1),cs(b)],axis=1)
    c=.5*(p[:,0]+p[:,-1])
    return c,float(mag(p-c[:,None,:]).max())
def cloud(p,t,r,A,L,s0,s1,h):
    """(pose,station,xyz) sampling of a set of lines and fillets, positive arclength."""
    grid=np.linspace(s0,s1,1+int(np.ceil((s1-s0)/h)))
    nodes=np.stack([p[:,::N][:,:-1],p[:,1::N][:,:-1]],axis=2).reshape(len(p),-1,3)
    # Include the start of the last straight as well.
    nodes=np.concatenate([nodes,p[:,[-2]]],axis=1)
    orig=np.column_stack([np.zeros(len(p)),L[:,:-1]])
    c=np.zeros((len(p),len(grid),3))
    for j in range(len(t[0])*2-1):
        if L[:,j].max()<s0 or orig[:,j].min()>s1:continue
        i=j//2
        flat,idx=np.where((grid[None,:]>=orig[:,j,None])&(grid[None,:]<=L[:,j,None]))
        a=t[:,i]
        d=grid[idx,None]-orig[flat,j,None]
        if j%2:
            b=unit(t[:,i+1]-np.cos(A[:,i,None])*a)
            f=d/r[flat,i,None]
            v=(a[flat]*np.sin(f)+b[flat]*(1.-np.cos(f)))*r[flat,i,None]
        else:v=a[flat]*d
        c[flat,idx]=nodes[flat,j]+v
    assert np.all(mag(c)>1.)
    return c
def elbow():
    v,p=blocks('P3')
    t,r,turn,L=split(p)
    assert r.min()>36.99 and L[:,2].min()>FIX
    ref=spans()['P3']
    assert np.max(np.abs(p[:,:N+1]-p[:1,:N+1]))<1.e-8
    assert np.max(np.abs(t[:,1]-t[:1,1]))<1.e-8
    assert abs(ref.axis.lengths[2]-L[0,1])<1.e-6
    b=FIX+RAMP*.5
    rate=ref.residual/ref.L
    delta=angles('P3',v,t)
    twist=(delta-rate*b)/(L[:,-1]-b)
    tight=abs(twist).argmax()
    # Add all arms at and beyond s=FIX as a solid moving disk bundle, with
    # an enclosing radius 9.6 mm. Include the last fractional interval.
    stems=tables(P/'Knots.csv')
    checks={}
    for k,w in stems.items():
        verts,pad=balls(w)
        checks[k]=(cKDTree(verts),pad+.0002+(1.3 if k=='C01-C'else 1.15),[],verts.min(0),verts.max(0))
    h=.42
    stop=225.
    # s=stop until the exit is checked separately using the fillet points,
    # the associated chords and a conservative circular sag.
    assert min(L[:,4])>stop and max(L[:,3])<stop
    mark=p[:,2*N]+t[:,2]*(stop-L[:,3,None])
    later=np.concatenate([mark[:,None],p[:,2*N+1:]],axis=1)
    a=np.minimum(later[:,:-1],later[:,1:])
    z=np.maximum(later[:,:-1],later[:,1:])
    sag=(r*(1.-np.cos(turn*(.5/(N-1))))).max()
    for k,(tree,pad,mins,lo,hi)in checks.items():
        gap=mag(np.maximum(0.,np.maximum(a-hi,lo-z))).min()-9.6-pad-sag
        print(k,'later',gap,flush=True)
        assert gap>1.
    for j in range(0,len(p),180):
        m=slice(j,j+180)
        pts=cloud(p[m],t[m],r[m],turn[m],L[m],FIX,stop,h)
        if j%3600==0:
            from types import SimpleNamespace
            base=Bend(SimpleNamespace(p=p[j],bend=r[j].min()),N)
            assert mag(base.location(np.linspace(FIX,stop,pts.shape[1]))[0]-pts[0]).max()<1.e-7
            assert abs(delta[j]-(flex.roll(t[j],[0.,0.,1.],(rx(v[j,0])@ry(v[j,1]))[:3,2])-MARKS['P3']+180.)%360.+180.)<1.e-7
            print('checked',j,flush=True)
        for k,(tree,pad,mins,lo,hi)in checks.items():
            d=mag(np.maximum(np.maximum(lo-pts,pts-hi),0.))
            sel=d<=11.6+pad
            val=tree.query(pts[sel],distance_upper_bound=11.6+pad)[0]
            d[sel]=val
            gap=np.minimum(d.min(axis=1),11.6+pad)-pad-9.6-.5*h-.001
            mins.extend(gap)
    rows=[]
    for k,(tree,pad,mins,*_)in checks.items():
        i=int(np.argmin(mins));assert mins[i]>.05,(k,mins[i],v[i])
        rows.append([k,floor(mins[i]),*v[i,:2].round(6),round(pad,6),len(tree.data)])
    save('Flex','线名 余量下界截至1mm J3_deg J4_deg 球半径_mm 外包球数',rows,P)
    up=lambda x:-floor(-x,7)
    write(P/'Elbow.json',dict(frames=sum(batch()[2]),different=batch()[1]['P3'],with_integer=len(p),
         batch_sha=batch()[3],hold_mm=FIX,ramp_mm=RAMP,min_straight_to_mm=floor(L[:,2].min()),
         linear_reference_deg_mm=round(rate,12),max_roll_deg=up(abs(delta).max()),
         twist_deg_m=up(1000.*max(abs(rate),abs(twist[tight]))),at_deg=v[tight,:2].round(6).tolist(),
         min_gap_mm=min(x[1]for x in rows),radius_mm=9.6,axis_sampling_mm=h,
         scope='Moving P3 from 91.2 mm versus static M3 cubics. Fixed front checked separately. Not a flex-life assessment.'))
    print(rows,flush=True)
if __name__=='__main__':elbow()
