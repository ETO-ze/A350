"""Complement the detailed static shell checks with conservative moving envelopes."""
from time import perf_counter
import numpy as np
from .tap_wrist_gap import (Sixth,fixed,moving,groups,blocks,mag,g5,split,cloud,
    INV,apply,P,batch,save,floor,write,Cloud)
from a350.kinematics import ry,offset

# Rigid covers in L22 and G5. K24 uses the actual 45-degree coordinate system.
CLAMP=[('Y22-cover',(28.,-9.,17.75),(36.,33.,29.4)),
       ('Y22-root',(-7.55,-.1,16.5),(2.6,10.75,25.2)),
       ('Y22-rib',(-1.9,-.1,17.95),(29.25,5.32,24.25))]
for u in [-4.5,28.5]:
    CLAMP.extend([('Y22-nut',(29.,u-3.5,13.95),(35.,u+3.5,19.6)),
                  ('Y22-head',(28.5,u-3.5,29.4),(35.5,u+3.5,32.95))])
BODIES=[('J5R_A51_A52',(19.75,-27.,-27.),(37.1,44.,27.)),
    ('A53_J6S',(-23.5,34.,-27.),(29.1,88.,27.)),
    ('A53-bolts',(-18.2,31.,-18.2),(18.2,52.,18.2)),
    ('A54-base',(-33.5,34.8,-1.),(-18.5,43.2,25.)),
    ('A54-rib',(-50.,34.8,19.),(-23.5,43.2,45.))]
BRACKET=[('A54-boss',(-5.6,-8.,-32.),(5.6,0.,-16.)),
         ('A54_K24',(-5.6,-14.,-16.9),(5.6,17.,16.9))]
ANGLE=offset(z=-89.)@ry(45.)@offset(y=-39.)
EXT=[('A42',(-33.9,-21.,-29.),(65.,-13.,29.)),
     ('J5S',(7.4,-74.,-28.5),(64.5,-21.,28.5)),
     ('K15_K16',(-16.,-13.,-26.),(-4.,13.,26.)),
     ('M5',(63.1,-30.5571,-6.33),(79.1,-24.0569,7.47))]
def box(x,l,h):
    return mag(np.maximum(np.maximum(x-h,l-x),0.))
def roll(x):
    # The first two pieces have r=89, 39<=Y<=97, angle in [135,315]
    # (hence X+Z>=0) for |q6|<=135, including the 29/89 rad reversal.
    # The final arc is planar at Y=97. Use supersets of both pieces.
    X,Y,Z=x.transpose(2,0,1)
    d=np.hypot(X,Z)-89.
    a=np.hypot(d,np.maximum(0.,np.maximum(39.-Y,Y-97.)))
    b=-(X+Z)/np.sqrt(2.)
    return np.minimum(np.maximum(a,b),np.hypot(d,Y-97.))
def run(step=1):
    m=Sixth()
    stat=fixed(m)
    v,p=blocks('P4')
    keys=np.unique(np.r_[np.arange(len(v))[::step],v[:,0].argmin(),v[:,0].argmax()])
    n=0;start=perf_counter();near={}
    def record(w,k,u,sub=0.):
        D=w.r+w.h*.5+w.slack+sub+.00002
        j=int(np.argmin(u))
        i,l=divmod(j,u.shape[1])
        g=u[i,l]-D
        t=w.k,k
        if t not in near or g<near[t][0]:
            near[t]=(float(g),float(e[i]),l)
    def shells(w,x,boxes):
        lo=x.min(axis=(0,1))
        hi=x.max(axis=(0,1))
        for tag,l,h in boxes:
            limit=w.r+w.h*.5+w.slack+2.6
            if (lo-limit>h).any()or(hi+limit<l).any():continue
            record(w,tag,box(x,l,h))
    for a,j in groups(v[keys],p[keys],104):
        e=a[:,0]
        t,r,b,L=split(j)
        # First part of P4 is also covered using a full radius rather than
        # a resolved cross-section, so this test does not rely on clocking.
        tube=apply(INV,cloud(j,t,r,b,L,0.,141.09997,.46))
        main=Cloud('P4',tube,8.4,.46,.0012)
        shells(main,tube,CLAMP)
        live=moving(m,e)
        for k,w in {**stat,**live}.items():
            if k in live:shells(w,w.x,CLAMP+EXT)
            x=g5(w.x,e)
            shells(w,x,BODIES)
            shells(w,apply(ANGLE,x),BRACKET)
            record(w,'P5',roll(x),8.4)
            # The last few mm form the butt joint at the M6 cable face.
            if k not in live:
                shells(w,x,[('M6',(-38.5,48.32,-6.99),(-22.55,54.82,6.81))])
            else:
                assert abs(x[:,-1,0]+38.5).max()<1.e-6 and x[:,-10:-1,0].max()<-38.5
                shells(w,x[:,:-9],[('M6-remote',(-38.5,48.32,-6.99),(-22.55,54.82,6.81))])
        n+=len(e)
        if n%3000<len(e)or n==len(keys):print(n,round(perf_counter()-start,2),min((q,k)for k,q in near.items()),flush=True)
    rows=sorted([[*k,floor(h),e,j]for k,(h,e,j)in near.items()],key=lambda r:r[2])
    print(len(rows),rows[:8],flush=True)
    assert n==len(keys)and rows[0][2]>.14
    if step==1:
        save('Guard','引线 近邻 下界_mm J5_deg 采样序号',rows,P)
        write(P/'Guard.json',dict(poses=n,batch_sha=batch()[3],min_mm=rows[0][2],min_P5_mm=min(r[2]for r in rows if r[1]=='P5'),
           scope='Only listed covers. P4 against new support, M6 leads against selected forearm covers, all Y22 leads against G5 covers and P5 bound at |J6|<=135 degrees. M6 face zone excludes final nine sampling intervals, checked separately at reference. All P5 records and covers approaching the broad-phase window (2.6 mm) are listed. No full body or tolerance certification.'))
if __name__=='__main__':
    import sys
    run(int(sys.argv[1])if len(sys.argv)>1 else 1)
