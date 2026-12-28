"""Shoulder swing. First 47.5 mm of P2 retain the carrying clock in stator G1."""
import numpy as np
from .span_shape import points,MARKS
from a350.kinematics import rx
from .strand_path import carrying,spans,mag,unit
from .tap_y12 import P,placed,F
from .tap_lead import tables,floor
from .tap_base import save
from .tap_paths import source
from .strand_shell import dist_box
from .geometry import move,bbox
from a350 import flex,reach
from a350.dress import apply
from a350.vision import write
FIX=47.5
RAMP=16.
R=35.
RAD=10.20
N=10
def first_clear():
    """Use all points of the first turn, including the worst shorter straight.
    Its sections lie at x<=-FIX, with allowance for a tilted disk of radius
    10.2 since the axis bend radius is 35 and its direction is towards -X.
    Bound cables extending beyond that plane against the whole circular arc.
    """
    rigid=np.array([bbox(move(s,np.linalg.inv(F)))for _,s,_ in placed()])
    lo=rigid[:,0].min(axis=0);hi=rigid[:,1].max(axis=0)
    assert lo[0]>-FIX+2
    answers=[]
    a=np.linspace(0,np.pi/2,1025)
    centre=np.array([-FIX,-117.,166.])
    atlas=centre-R*np.sin(a)[:,None]*[1.,0.,0.]+R*(1.-np.cos(a))[:,None]*unit(np.array([0.,60.,58.]))
    # The straight is covered by a=0. A longer entry only translates in -X.
    for k,cs in tables(P/'Knots.csv').items():
        diameter=2.3 if k.startswith('AX')else 2.1 if k=='C01-S2'else 1.0 if k.startswith('Y12-S-')else 1.20
        r=diameter*.5+.0002
        s=np.concatenate([np.linspace(x,y,int(np.ceil((y-x)/.20)),endpoint=False)
                          for x,y in zip(cs.x,cs.x[1:])])
        u=np.r_[s[1:],cs.x[-1]]
        h=(u-s)[:,None]/3
        cp=np.stack([cs(s),cs(s)+cs(s,1)*h,cs(u)-cs(u,1)*h,cs(u)],axis=1)
        lo=np.minimum(lo,cp.min(axis=(0,1))-r)
        hi=np.maximum(hi,cp.max(axis=(0,1))+r)
        beam=FIX+cp[:,:,0].min()-r
        if beam>1.0:
            answers.append([k,'X',floor(beam)])
            continue
        g=[]
        for q in np.array_split(cp,8):
            p=.5*(q[:,0]+q[:,-1])
            pad=mag(q-p[:,None,:]).max(axis=1)+RAD+r+.5*R*(a[1]-a[0])
            delta=p[:,None,:]-atlas[None,:,:]
            delta[:,:,0]=np.maximum(delta[:,:,0],0.)
            g.append(float((mag(delta).min(axis=1)-pad).min()))
        assert min(g)>.05,(k,min(g))
        answers.append([k,'arc',floor(min(g))])
    save('Front','线名 排除方法 净距下界_mm',answers,P)
    return lo-.001,hi+.001,min(r[-1]for r in answers)
def main():
    lo,hi,lead=first_clear()
    print('range',lo,hi,lead,flush=True)
    ref=spans()['P2']
    # Recover the P2 station from the exact shared knot in the old STEP.
    r=apply(np.linalg.inv(F),source()['C01-B'](source()['C01-B'].x[129]))
    cut=-r[0]
    assert abs(cut-43.145)<.01 and cut<FIX
    assert mag(ref.coords('C01',cut)[0]-source()['C01-B'](source()['C01-B'].x[129]))<1.e-5
    sets,sizes,ticks,ident=points()
    data=dict(sets)['P2']
    assert len(data)==31611
    q=carrying()
    sag=R*(1.-np.cos(.5*np.pi/(N-1)))
    rate=ref.residual/ref.L
    beta=FIX+RAMP*.5
    ans={}
    for j,(theta,_,alt)in enumerate(data):
        q[1]=theta
        p=(reach.paths if alt else flex.paths)(q,only={'P2'},n=N)['P2'].p
        d=p[1::N]-p[::N]
        ax=unit(d)
        turns=np.arccos((ax[:-1]*ax[1:]).sum(axis=1).clip(-1.,1.))
        radii=.5*mag(p[N::N]-p[1:-1:N])/np.sin(.5*turns)
        L=float(mag(d).sum()+turns@radii)
        delta=(flex.roll(ax,[0.,0.,1.],rx(theta)[:3,2])-MARKS['P2']+180)%360.-180.
        # Bound both ends of the linear rate ramp as well as the flat sections.
        peak=max(abs(rate),abs((delta-rate*beta)/(L-beta)))
        first=-p[1,0]
        # Check all analytic prerequisites for the first fillet.
        direction=unit(p[N+1]-p[N])
        assert direction[0]<0. and mag(unit(direction[1:])-unit(np.array([60.,58.])))<1.e-8
        assert np.allclose(p[1],[-first,-117.,166.],rtol=0.,atol=1.e-7)
        arc=np.arccos(-direction[0])
        circle=p[1]+R*unit(np.array([0.,60.,58.]))
        assert abs(mag(p[1:N+1]-circle)-R).max()<1.e-7
        assert abs(mag(p[N]-p[1])-2*R*np.sin(arc*.5))<1.e-7
        left=p[N:-1];right=p[N+1:]
        gap=dist_box(lo,hi,np.minimum(left,right),np.maximum(left,right))-RAD-sag-.001
        far=float(gap.min())
        assert far>0 and first>FIX,(theta,first,alt,far,lo,hi)
        group=ans.setdefault('R350'if alt else 'standard',dict(n=0,first=1.e6,other=1.e6,arc=0.,twist=0.,res=0.,L=1.e6))
        group['n']+=1
        if peak>group['twist']:group.update(twist=peak,t_at=theta)
        group['res']=max(group['res'],abs(delta))
        group['L']=min(group['L'],L)
        if first<group['first']:group.update(first=first,short_at=theta)
        if far<group['other']:group.update(other=far,near_at=theta)
        group['arc']=max(group['arc'],float(arc))
        if j%4000==0:print(j,first,far,flush=True)
    rows=[]
    for k,m in ans.items():
        rows.append([k,m['n'],floor(m['first']),round(m['short_at'],7),floor(m['first']-cut),floor(m['other']),
            round(m['near_at'],7),round(float(np.degrees(m['arc'])),6)])
    save('Swing','动作 姿态数 直线下界_mm 对应角_deg 汇合点到首弯下界_mm 后续过渡下界_mm 对应角2_deg 首弯最大角_deg',rows,P)
    up=lambda x:-floor(-x,7)
    save('Roll','动作 最小弧长_mm 最大残角_deg 新扭率上界_deg_m 对应角_deg',
        [[k,floor(m['L']),up(m['res']),up(m['twist']*1.e3),round(m['t_at'],7)]for k,m in ans.items()],P)
    # Linear rate after a quadratic transition from 47.5 to 63.5.
    # phi = phi0 + a*s + (delta-a*L)*f(s)/(L-FIX-RAMP/2).
    # f is zero until FIX, (s-FIX)^2/(2*RAMP) on the ramp, then s-FIX-RAMP/2.
    twist=max(m['twist']for m in ans.values())
    write(P/'Shoulder.json',dict(frames=sum(ticks),different=sizes['P2'],with_integer=len(data),batch_sha=ident,
        in_G1=[lo.round(5).tolist(),hi.round(5).tolist()],front_wire_lower_mm=lead,
        clock_lock_mm=FIX,ramp_mm=RAMP,linear_reference_deg_mm=round(rate,12),
        redistributed_P2_envelope_deg_m=up(twist*1000),cut_station_mm=round(float(cut),6),
        smallest_remaining_mm=min(r[4]for r in rows),min_later_mm=min(r[5]for r in rows),
        scope='P2 centre at 10-point fillet solves plus integer poses. First arc continuous, remaining arcs bounded by sag. Radius 10.2 section. Holding clock through 47.5 is a proposed restraint, not an elastic or fatigue model.'))
    print(rows,flush=True)
if __name__=='__main__':main()
