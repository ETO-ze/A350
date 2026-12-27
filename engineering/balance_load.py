"""T1 support reactions, not a statement of grip strength.

Coordinates are measured from the undersides of the two handle ledges.
Recover a witness set of four compressive loads and in-plane shear forces.
All four points remain on flat material in the sampled assembly window.
No slip, independent yaw acceleration, no compliance or load impact.
"""
import itertools,math
import numpy as np
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from .cal_block import D,VARIANTS,variant,weight
from .pcb_carrier import carrier
from .assembly import assembly
from .production_paths import TESTS
from .dynamics import shift,grad,rotate,crossvec,norm
from .export import writecsv
from .grip import G,XY,YAW,LIMIT
from .relief import TIP,END
from a350 import spec as s
from a350.job import Job,DT
from a350.kinematics import offset,frames,rx,rz
from a350.vision import write

POINTS=np.array(list(itertools.product((-.0054,.0054),(-.0044,.0044))))
OFFSETS=[(0,0,0),*itertools.product((-XY,XY),(-XY,XY),(-YAW,YAW))]
def properties(rows,added=0.,at=(0.,0.,0.),size=(0.,0.,0.)):
    # Input article is a uniform equivalent rectangular prism, in mm and g.
    masses=[]
    for a in rows:
        p=a.part;vol,c,_,m=p.data
        prop=GProp_GProps();BRepGProp.VolumeProperties_s(p.solid,prop)
        J=prop.MatrixOfInertia()
        inertia=np.array([[J.Value(i+1,j+1)for j in range(3)]for i in range(3)])*m/(vol*1.e6)
        R=a.T[:3,:3]
        masses.append((m,(R@c+a.T[:3,3])*.001,R@inertia@R.T))
    if added:
        l=(np.array(size)*.001)**2
        masses.append((added*.001,np.array(at)*.001,np.diag(l.sum()-l)*added*.001/12.))
    M=sum(r[0]for r in masses)
    C=sum(m*c for m,c,_ in masses)/M
    I=sum(J+shift(c-C,m)for m,c,J in masses)
    assert M>0 and np.min(np.linalg.eigvalsh(I))>0
    return M,C,I
def builds():
    A=assembly()
    b=variant(A,'P11')
    yield 'P11-empty',0.,properties(b.items.values())
    for label,(tag,n)in VARIANTS.items():
        b=variant(A,label)
        w,cg=weight(b)
        if tag=='box':
            added=-w*cg[0]/24
            r=properties(b.items.values(),added,(24,0,-14.75),(21,36,10.5))
        else:
            added=sum(i.part.data[3]*1000 for i in b.items.values()if i.part.code=='P14')
            r=properties(b.items.values())
        assert abs(r[1][0])<1e-7 and abs(r[1][1])<1e-7
        yield label,added,r
    # Both carriers have the same tare and marker geometry. No component
    # masses have been guessed. 300 g describes a centred equivalent board.
    b=carrier('S2')
    parts=[i for k,i in b.items.items()if not k.startswith('Test-')]
    yield 'B99-centred',300.,properties(parts,300.,(0.,0.,-18.),(99.,99.,1.6))
def check_points():
    edge=1.e4
    for x,y,angle in OFFSETS:
        p=POINTS*1000
        land=np.abs((p-[x,y])@rz(angle)[:2,:2])
        limits=[land[:,0]-4.3,TIP-land[:,0],END-land[:,1],
                abs(p[:,0])-4.95-LIMIT,6.85-LIMIT-abs(p[:,0]),5.-abs(p[:,1])]
        edge=min(edge,np.min(limits))
    assert edge>.3
    return edge
def path(j):
    slots=np.where([f.held=='T1'for f in j.frames])[0]
    i=slots[0];n=len(slots)
    assert np.all(slots==i+np.arange(n)) and i>2 and i+n+2<len(j.frames)
    t=np.stack([frames(f.q)[6]@offset(y=s.TCP['T1'])@rx(90)for f in j.frames[i-2:i+n+2]])
    assert np.max(abs(t[:,2,2]-1))<1.e-8
    R=t[:,:3,:3];r=t[:,:3,3]*.001
    omega=crossvec(grad(R)@R.transpose(0,2,1))
    return R,r,omega,grad(omega),i
def wrench(trajectory,body,delta):
    R,p,omega,alpha,i=trajectory
    m,c,I=body
    x,y,yaw=delta
    S=rz(yaw)[:3,:3]
    c=S@c+np.array([x,y,0.])*.001
    J=S@I@S.T
    center=R@c
    force=m*(grad(grad(p+center))+[0,0,9.80665])
    JT=R@J@R.transpose(0,2,1)
    spin=rotate(JT,alpha)+np.cross(omega,rotate(JT,omega))
    def local(x):return rotate(R.transpose(0,2,1),x)[2:-2]
    f=local(force);t=local(spin+np.cross(center,force))
    z=f[:,2]
    assert z.min()>0
    cop=np.column_stack((-t[:,1],t[:,0]))/z[:,None]
    # Bilinear normal distribution on four points inside the common flat area.
    # Distribute shear by normal force, plus an opposing couple about the CoP.
    N=z[:,None]*np.prod(1.+cop[:,None,:]/POINTS,axis=2)*.25
    rel=POINTS-cop[:,None,:]
    arm2=np.sum(N*np.sum(rel*rel,axis=2),axis=1)
    extra=t[:,2]-cop[:,0]*f[:,1]+cop[:,1]*f[:,0]
    shear=N[:,:,None]*(f[:,None,:2]/z[:,None,None]+
               (extra/arm2)[:,None,None]*rel[:,:,::-1]*[-1.,1.])
    loads=np.dstack((shear,N))
    resultant=loads.sum(axis=1)
    torque=np.cross(np.column_stack((POINTS,np.zeros(4))),loads).sum(axis=1)
    residual=max(abs(resultant-f).max(),abs(torque-t).max())
    assert N.min()>0. and residual<1.e-10,(N.min(),residual)
    mu=norm(shear)/N
    L=N[:,:2].sum(axis=1);H=z-L
    return np.column_stack((abs(cop*1000),z,-z,mu.max(axis=1),-np.minimum(L,H),np.maximum(L,H),
                           -N.min(axis=1),norm(f[:,:2]),abs(t[:,2])*1e3)),residual
def main():
    edge=check_points();B=list(builds());out=[];res=0.;samples=0;allruns=[]
    names='abs_x_mm abs_y_mm fz_max_N fz_min_N shear_normal_max one_hook_min_N one_hook_max_N point_min_N shear_N twist_Nmm'.split()
    for name,case in [('T1',TESTS[0]),('pair',TESTS[2]),('corrected',TESTS[3]),('film',None)]:
        j=case.job(controller_scale=2)if case else Job()
        tr=path(j);n=len(tr[0])-4
        print(name,n,'held poses',flush=True)
        for label,net,body in B:
            states=[]
            for d in OFFSETS:
                m,re=wrench(tr,body,d);states.append(m)
                res=max(res,re);samples+=len(m)
            values=np.asarray(states)
            peaks=values.max(axis=(0,1))*[1,1,1,-1,1,-1,1,-1,1,1]
            row,tick=np.unravel_index(values[:,:,4].argmax(),(len(OFFSETS),n))
            out.append([name,label,n,round(net,4),round(body[0]*1.e3,4),*(body[1]*1000).round(5),
                *peaks.round(7),tr[-1]+int(tick),*OFFSETS[row]])
            allruns.append(peaks)
            if name=='film':print(label,'gross',round(body[0]*1000,3),'peak',peaks.round(5),flush=True)
    header='sequence setup held_samples net_g gross_g cx_mm cy_mm cz_mm'.split()+names+'mu_tick errX errY errAngle'.split()
    writecsv(G/'Pressure.csv',header,out)
    allruns=np.asarray(allruns)
    outmax=allruns.max(axis=0);outmax[[3,5,7]]=allruns[:,[3,5,7]].min(axis=0)
    result=dict(points_mm=(POINTS*1000).round(4).tolist(),common_flat_edge_margin_mm=round(float(edge),5),
                tests=OFFSETS,rows=len(out),held_samples_across_setups_and_offsets=samples,max_equilibrium_residual=float(res),
                extrema={k:round(float(v),7)for k,v in zip(names,outmax)},
                note='Computed witness, not measured friction or pressure. Quasi-static plus rigid inertia. Only held T1 frames, no transfer hit, elastic load sharing, rail error, air loss, emergency braking or time between samples. P11 items at X24 and a 300 g B99 plate at centre are assumed distributions, not guaranteed part masses.')
    print(result,flush=True)
    write(G/'Support.json',result)
if __name__=='__main__':main()
