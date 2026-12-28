"""GB1 only. Compare deformation at the three pads at rest, under load
and with a reference mass. No constraints on slope at the three contact
rings. No fitted-scale calibration, contact stress or strength claims.
"""
import json,gc,sys
import numpy as np
from .c6_mesh import mesh
from .c6_structure import (shapes,assemble,body_load,patch,surfaces,integrate,apply,G)
from .beam import ROOT,WORK,OUT,details,SEATS,FEET,REFERENCE,write
from a350.vision import write as dump
TMP=ROOT/'build'/'beam'
E=69000.;NU=.33
MESH=(9.,6.,4.5)
def patches(ids,X,z):
    n,t,area=surfaces(ids,X,z)
    def load(x,y,r,rin=0.):
        nd,w,A=integrate('GB1',n,t,x,y,r,inner=rin)
        q=np.bincount(nd.ravel(),weights=w.ravel(),minlength=len(X))
        assert abs(q.sum()-1)<1.e-8 and np.linalg.norm(q@X-[x,y,z])<1.e-7
        return q
    return load
def pins(X,rings):
    p=[]
    for g,ctr in zip(rings,FEET,strict=True):
        use=np.where(g>1.e-8)[0]
        i=use[np.argmin(np.linalg.norm(X[use,:2]-ctr,axis=-1))]
        p.append(i)
    # Only rigid modes removed. The right-hand side has zero total
    # force and moment with reactions from the three support centres.
    a,b,c=p
    return [3*a,3*a+1,3*a+2,3*b,3*b+2,3*c+2]
def loads(top,W):
    yield 'bare',np.zeros(len(W))
    for label,(_,_,a,b) in SEATS.items():
        mass=details()[label].data[-1]+4*.000043
        for rot,(x,y)in enumerate(((a,b),(b,a))):
            xy=np.array([[-x,-y],[-x,y],[x,-y],[x,y]])
            faces=np.stack([top(i,j,6.)for i,j in xy])
            # Four effective seat reactions and centred seat weight.
            # These are patches of load, not the literal GB2/GB3 contact.
            for suffix,kg,dx,dy in [('tare',0.,0.,0.),('proof',.4093,0.,0.),
                                ('offset',.4093,2.,2.)]:
                forces=.25*(mass+kg*np.prod(1.+[dx,dy]/xy,axis=1))*G
                yield label+'-'+('Y'if rot else'X')+'-'+suffix,faces.T@forces
    for i,xy in enumerate(REFERENCE):
        yield 'REF'+str(i+1),top(*xy,19.)*(.4*G)
def solve(h):
    import qdldl
    p,t,v,q=mesh(WORK/'GB1.step',h,12)
    X,ids,dof,g=shapes(p,t)
    n=len(X)*3
    lam=E*NU/((1+NU)*(1-2*NU));mu=E/(2*(1+NU))
    own=details()['GB1'].data[-1]*G
    body=-body_load(ids,v,own,len(X))
    top=patches(ids,X,8.);base=patches(ids,X,0.)
    rings=np.array([base(x,y,5.8,2.8)for x,y in FEET])
    P=np.column_stack((np.ones(len(X)),X[:,:2]))
    A=rings@P
    # Weighted least-squares fit of each annulus displacement to a
    # local plane. Crown centre is 40 mm above the underside of GB1.
    centres=np.array(FEET)
    blocks=[]
    for k,c in zip(rings,centres):
        Q=P.copy();Q[:,1:]-=c
        blocks.append(np.linalg.solve(Q.T@(k[:,None]*Q),Q.T*k))
    fixed=pins(X,rings)
    free=np.setdiff1d(np.arange(n),fixed)
    S=assemble(dof,g,v,n,lam,mu)
    err=patch(S,p,t,v,X,E,NU)
    gc.collect()
    K=S[:,free][free,:].tocsc()
    K.sort_indices()
    print('factor',h,n,K.nnz,'patch',err,flush=True)
    solver=qdldl.Solver(K,upper=True)
    del K
    gc.collect()
    r=[];zmax=0.;distrib={}
    for name,push in loads(top,body):
        load=body+push
        R=np.linalg.solve(A.T,P.T@load)
        force=np.zeros(n)
        force[2::3]=rings.T@R-load
        assert min(R)>0. and np.max(abs(P.T@force[2::3]))<1.e-6
        u=np.zeros(n)
        u[free]=solver.solve(force[free])
        for _ in range(2):u[free]+=solver.solve((force-apply(S,u))[free])
        residual=np.linalg.norm(force-apply(S,u))/load.sum()
        # Rotate only by a rigid-body mode so mean vertical displacement
        # is zero at all three annular supports.
        U=u.reshape((-1,3));z=U[:,2]
        d=np.linalg.solve(A,rings@z)
        z-=P@d
        U[:,:2]+=X[:,2,None]*d[None,1:]
        U[:,:2]-=rings[0]@U[:,:2]
        assert abs(rings@z).max()<1.e-10
        tilts=np.array([B[1:]@z for B in blocks])
        dx=rings@U[:,:2]-40.*tilts
        # Record relative motions in a frame with mean horizontal travel
        # and rigid in-plane rotation removed at the left pair of footprints.
        omega=(dx[0,0]-dx[1,0])/(2.*48.)
        dx-=omega*np.column_stack((-centres[:,1],centres[:,0]))
        dx-=dx[:2].mean(axis=0)
        distrib[name]=dx.copy()
        delta=dx-distrib.get(name.rsplit('-',1)[0]+'-tare',distrib['bare'])
        if -z.min()>zmax:
            zmax=-z.min()
            np.savez_compressed(TMP/('shape-'+str(h)+'.npz'),X=X,z=z,ids=ids,name=name)
        assert max(residual,err)<1.e-6,(h,name,err,residual)
        r.append(dict(case=name,force_N=load.sum(),reactions_N=R.tolist(),residual=residual,
            down_mm=-z.min(),up_mm=max(z.max(),0.),tilt_mrad_max=np.linalg.norm(tilts,axis=1).max()*1000.,
            span_change_mm=dx[-1,0],span_delta_mm=delta[-1,0]))
    del solver,S
    gc.collect()
    out=dict(mesh_mm=h,nodes=len(X),tets=len(t),dof=n,min_quality=q,
        volume_delta_pct=100.*(v.sum()/details()['GB1'].data[0]-1.),
        bending_check=err,cases=r)
    print(h,'largest displacement',zmax,'mm',flush=True)
    dump(TMP/('mesh-'+str(h)+'.json'),out)
def summary():
    rows=[];last={};data=[];worst=0.
    for h in MESH:
        d=json.loads((TMP/('mesh-'+str(h)+'.json')).read_bytes());data.append(d)
        assert len(d['cases'])==17 and d['min_quality']>0 and abs(d['volume_delta_pct'])<.5
        for r in d['cases']:
            n=r['case'];z=r['down_mm']
            delta=(z/last[n]-1.)*100 if n in last else ''
            if h==MESH[-1]:worst=max(worst,abs(delta))
            rows.append([h,n,d['dof'],r['force_N'],*r['reactions_N'],r['residual'],z,r['up_mm'],
                 r['tilt_mrad_max'],r['span_change_mm'],r['span_delta_mm'],delta])
            last[n]=z
    print('max change pct',worst,'largest delta span',max(abs(r[-2])for r in rows[-17:]))
    write(OUT/'Bending.csv',('mesh_mm case dof downforce_N left1_N left2_N right_N residual down_mm up_mm '
        'maximum_tilt_mrad span_change_mm span_change_from_tare_mm deflection_change_pct').split(),rows)
    dump(OUT/'Bending.json',dict(scope='GB1 linear elastic static comparison under own weight, four load patches or a single reference slug. Annular reactions from statics. Six pointwise DOF remove rigid modes. Footer slopes give a first-order geometric estimate only. No elasticity of scales, shoes, pedestal, inserts, friction, contact stress or calibration.',E_MPa=E,poisson=NU,last_max_delta_pct=worst,results=data))
if __name__=='__main__':
    TMP.mkdir(exist_ok=True,parents=True)
    if len(sys.argv)>1:solve(float(sys.argv[1]))
    else:
        for h in MESH:solve(h)
        summary()
