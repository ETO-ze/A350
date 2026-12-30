"""Static sensitivity of the two machined lugs under transverse spring force.

SI-derived N, mm, MPa. From read-back STEP to 10-node tetrahedra. Bracket
compliance, two bounding support ideals, no fastener or friction solution.
The two unit force responses span the full plane of the two moving joints.
"""
import gc
import math
import sys
import numpy as np
import qdldl

from .assist_model import D,CACHE,UPPER,LOWER,AR,BY,BZ
from .assist_load import n,rows,stage,read
from .assist_sweep import save
from .c6_mesh import mesh
from .c6_structure import shapes,assemble,apply,patch,stress
from .export import writecsv

E,NU=72000.,.33
MU=E/(2.*(1.+NU))
LAM=E*NU/((1.+NU)*(1.-2.*NU))
SEATS={'L':(LOWER,(BY,BZ),37.5),'U':(UPPER,(AR,0.),19.5)}
MESHES=[3.,2.2,1.75]


def bore(X,seat):
    """Self-equilibrated weighted nodal forces for a wrench at the ball.

    At the nominal 8.5 mm overhang use unweighted minimum-norm distribution
    over the bore wall. Sum force and moment verified in all three axes.
    """
    pads,(x,y),z=seat
    r=np.hypot(X[:,0]-x,X[:,1]-y)
    p=np.flatnonzero((r<=2.100001)&(r>1.98)&(X[:,2]>=z-5.000001))
    assert len(p)>20 and np.ptp(X[p,2])>=4.9999
    point=np.array([x,y,z+8.5])
    arm=X[p]-point
    axes=np.eye(3)
    weight=np.vstack([np.tile(axes,(1,len(p))),
                      np.cross(arm[:,None,:],axes).reshape(-1,3).T])
    fit=weight.T@np.linalg.solve(weight@weight.T,np.eye(6)[:,:2])
    assert np.max(abs(weight@fit-np.eye(6)[:,:2]))<1.e-10
    f=np.zeros((2,len(X),3))
    f[:,p]=fit.T.reshape(2,-1,3)
    return f.reshape(2,-1),point,len(p)


def pin(X,pads,how):
    planar=np.abs(X[:,2])<1.e-6
    wall=np.linalg.norm(X[:,None,:2]-np.array(pads),axis=2)
    rings=planar&(wall.min(axis=1)<4.75)
    return np.flatnonzero(np.repeat(planar if how=='face'else rings,3))


def forces(tag):
    tr=list(read(D/'Travel.csv'))
    a=np.radians([float(v['angle_deg'])for v in tr])
    f=np.array([float(v['max_N'])for v in tr])
    u,v,d,m=stage(a)
    y,z=(u-BY)/d,(v-BZ)/d
    if tag=='U':dirs=np.column_stack([y*np.cos(a)+z*np.sin(a),z*np.cos(a)-y*np.sin(a)])
    else:dirs=np.column_stack([-y,-z])
    return a,dirs*f[:,None]


def weighted_vm(vm,v,band=.99):
    order=vm.argsort()
    return vm[order][np.searchsorted(np.cumsum(v[order]),band*v.sum())]


def solve(tag,h):
    letter='S48-'+tag
    seat=SEATS[tag]
    code=D/'STEP'/(letter+'.step')
    p,t,v,quality=mesh(code,h,20)
    X,ids,dof,g=shapes(p,t)
    f,pivot,wall=bore(X,seat)
    size=len(f[0])
    print(letter,h,len(p),len(v),size,'assembling',flush=True)
    S=assemble(dof,g,v,size,LAM,MU)
    err=patch(S,p,t,v,X,E,NU)
    cases=[]
    info=[]
    vol=next(float(x['volume_mm3'])for x in read(D/'Parts.csv')if x['code']==letter)
    for how in ('face','pads'):
        fixed=pin(X,seat[0],how)
        assert len(fixed)>40
        free=np.setdiff1d(np.arange(size),fixed)
        K=S[:,free][free,:].tocsc()
        K.sort_indices()
        solver=qdldl.Solver(K,upper=True)
        B=np.zeros_like(f)
        res=summ=moment=0.
        for j in range(2):
            B[j,free]=solver.solve(f[j,free])
            for _ in range(2):
                B[j,free]+=solver.solve((f[j]-apply(S,B[j]))[free])
            load=apply(S,B[j])-f[j]
            res=max(res,np.linalg.norm(load[free]))
            rx=load.reshape(-1,3)
            summ=max(summ,np.linalg.norm(rx.sum(axis=0)+np.eye(3)[j]))
            moment=max(moment,np.linalg.norm(np.cross(X-pivot,rx).sum(axis=0)))
        del solver,K
        gc.collect()
        assert res<1.e-7 and summ<1.e-7 and moment<1.e-5
        # Reciprocity and virtual work at the load point. The 2x2
        # compliance maps force components to work-conjugate deflection.
        U=f@B.T
        assert np.max(abs(U-U.T))<1.e-9 and np.linalg.eigvalsh(U).min()>0.
        a,loads=forces(tag)
        tip=loads@U
        disp=np.linalg.norm(tip,axis=1)
        i=int(disp.argmax())
        # For ANY force direction in the specified in-plane range, use
        # Cauchy-Schwarz on the two Cartesian von Mises norms at each point.
        vm=np.linalg.norm([stress(g,ids,LAM,MU,u)for u in B],axis=0)
        limit=vm.max(1)*np.linalg.norm(loads,axis=1).max()
        mv=B.reshape(2,-1,3)
        for j in sorted(set((0,200,400,600,800,1000,len(a)-1,i))):
            u=loads[j]@B
            s=stress(g,ids,LAM,MU,u).max(1)
            cases.append(dict(piece=letter,h=h,support=how,deg=n(np.degrees(a[j])),
                  FU_N=n(loads[j,0]),FV_N=n(loads[j,1]),tipU_mm=n(tip[j,0]),
                  tipV_mm=n(tip[j,1]),tip_norm_mm=n(disp[j]),vm99_MPa=n(weighted_vm(s,v)),
                  vm_peak_MPa=n(s.max()),energy_mJ=n(.5*loads[j]@tip[j])))
        report=dict(piece=letter,h=h,support=how,nodes=len(X),cells=len(t),DOF=size,wall_nodes=wall,
          fixed_nodes=len(fixed)//3,quality=n(quality),volume_error_pct=n((v.sum()/vol-1.)*100.),
          E_MPa=E,nu=NU,max_tip_mm=n(disp[i],9),deg=n(np.degrees(a[i])),
          U11_mm_N=n(U[0,0],11),U12_mm_N=n(U[0,1],11),U22_mm_N=n(U[1,1],11),
          vm99_bound_MPa=n(weighted_vm(limit,v)),vm_max_bound_MPa=n(max(limit)),
          patch_error=n(err,12),residual=n(res,12),force_balance=n(summ,12),moment_balance=n(moment,11))
        info.append(report)
        print(letter,h,how,len(t),n(disp[i]),report['vm99_bound_MPa'],report['vm_max_bound_MPa'],flush=True)
        if h==MESHES[-1]:
            CACHE.mkdir(exist_ok=True,parents=True)
            np.savez_compressed(CACHE/(letter+'-'+how+'.npz'),p=p,t=t,u=(loads[i]@B).reshape(-1,3),
                          v=v,vm=limit,X=X,pivot=pivot,frame=loads[i])
    return info,cases


def main():
    totals=[]
    listing=[]
    for h in MESHES:
        for key in ('L','U'):
            r,t=solve(key,h)
            totals+=r
            listing+=t
            gc.collect()
    rows('Bend',totals)
    rows('BendCases',listing)
    fine=[]
    for how in ('face','pads'):
        for tag in ('L','U'):
            b=[x for x in totals if x['piece']=='S48-'+tag and x['support']==how]
            delta=abs(b[-1]['max_tip_mm']/b[-2]['max_tip_mm']-1.)*100.
            fine.append(dict(**b[-1],last_change_pct=n(delta,4)))
    save('Bend',dict(fine=fine,total_cells=sum(u['cells']for u in totals if u['support']=='pads'),
         bracket_only=True,load='equivalent nodal force and moment at C3.5 centre, no impact, boss preload, fatigue or joint slip'))
    print('last step %',[v['last_change_pct']for v in fine],flush=True)


if __name__=='__main__':main()
