"""Keep the M4 leads out of the clamp wall and the offcuts of the main P3 bundle."""
import numpy as np
from .tap_forms import Fourth,groups,blocks,mag,save,P,floor
from .tap_y21 import W,H,RACE,S,BORE
from .tap_clear import Cloud,fixture,gap

def check(m,f,control):
    rows={}
    # The unmodified P3 segments outside [253,408] are enclosed by
    # the nominal 9.6 radius. Bound their axial sample fill by 1.20.
    far=np.concatenate([np.broadcast_to(np.linspace(0.,253.,109),(len(f.v),109)),
                    np.linspace(408.,f.L[:,-1],30).T],axis=1)
    assert np.diff(far[:,-30:]).max()*.5<1.2
    centre=f.space(far)[0]
    hull=Cloud('P3',centre,9.6,0.,1.2)
    def record(k,w):rows[k]=min(rows.get(k,10.),float(np.min(w)))
    for k,c in fixture(m,f,control).items():
        record('P3outer.'+k,gap(hull,c,1.)[0])
    record('reach.in',S-W-f.L[:,5])
    record('reach.out',f.L[:,6]-S-W)
    record('liner',BORE-9.60)
    lo=np.array([-W,-12.30,-12.30])
    hi=np.array([W,12.30,24.25])
    def gapbox(v,low=lo,high=hi):
        return mag(np.maximum(0.,np.maximum(v.min(axis=2)-high,low-v.max(axis=2))))
    record('remote.to.saddle',gapbox(centre[:,:,None,:])-9.6-1.2)
    # Check the incoming and outgoing portions of P3 against the saddle
    # outside the cylinder. Straight portions share the local X axis.
    # A neighbouring bend can never turn a disk back across the plane
    # of its tangency when R > 9.6 and the bend is less than 180 deg.
    assert np.all(f.L[:,4]>218.)and np.all(f.L[:,5]>253.)
    # The span immediately before the third bend and after the fourth
    # is conservatively checked even for cases not reaching these lines.
    for u in (3,4):
        a,b=((253.,f.L[:,4].clip(min=253.))if u==3 else(f.L[:,7],408.))
        ss=np.broadcast_to(np.linspace(a,b,24).T,(len(f.v),24))
        r=f.space(ss)[0]
        record('approach.'+str(u),gapbox(r[:,:,None,:])-9.6-abs(np.diff(ss,axis=1)).max()*.5)
    for k,w in control.items():
        r=.60 if k.startswith('Y')else 1.15 if k.startswith('AX')else 1.30
        eps=r+.0002
        q=m.flex[k].sections(w,.86)
        if k.startswith('Y'):
            at=np.max(q[:,:,:,0],axis=2)>=-W-eps-.30
            at&=np.min(q[:,:,:,0],axis=2)<=W+eps+.30
            if at.any():
                y=-3.4 if k[-1]=='H'else 3.4
                radial=mag(q[at][:,:,1:]-np.array([y,H]))
                record('channel.'+k,RACE-eps-radial.max())
            # Along the intended face ensure no centre crosses backwards
            # into its sleeve. At a tangent contact use the R bound.
            assert np.min(np.diff(q[:,:,:,0],axis=2))>0.,k
        else:
            record('saddle.'+k,gapbox(q)-eps)
            g=(q.reshape(len(q),-1,3)@f.M.transpose(0,2,1)+f.G[:,None,:]).reshape(q.shape)
            port=np.array([.59,59.307,43.2])
            assert abs(g[:,-1,-1,2]-43.2).max()<1.e-6
            assert abs(g[:,-1,-2,:2]-g[:,-1,-1,:2]).max()<1.e-6
            record('cap.'+k,3.25-r-mag(g[:,-1,-1]-port))
            # Terminal six pieces mate the port on a tangent. Test the rest
            # against the whole face plane plus cable radius.
            assert np.max(np.diff(g[:,-6:,:,2],axis=2))<0.
            record('port.'+k,g[:,:-6,:,2]-43.2-eps)
            for key,x,y in [('J4S',[-29.,53.,-32.],[29.,104.,29.]),
                      ('A32',[-35.,104.,-35.],[40.,128.,35.]),
                      ('J3',[-24.,-43.,-43.],[35.,43.,43.])]:
                record(key+'.'+k,gapbox(g,np.array(x),np.array(y))-eps)
    return rows
def main(stride):
    m=Fourth()
    v,p=blocks('P3')
    if stride>1:
        sel=np.r_[(np.arange(len(v))%stride==0)|(v[:,1]!=0)]
        v,p=v[sel],p[sel]
    out={}
    for idx,f in groups(v,p,150):
        a,d=m.form(f)
        for k,h in check(m,f,a).items():out[k]=min(out.get(k,10.),h)
        if idx.start%4500==0:print(idx,min((x,k)for k,x in out.items()),flush=True)
    rows=sorted([[k,floor(val)]for k,val in out.items()],key=lambda w:w[1])
    print(rows[:10],flush=True)
    assert rows[0][1]>.01
    if stride==1:save('Sleeve','检查项 余量下界_mm',rows,P)
if __name__=='__main__':
    import sys
    main(int(sys.argv[1])if len(sys.argv)>1 else 1)
