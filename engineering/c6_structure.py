"""C6, isolated component stiffness screens with quadratic tetrahedra.

Units N, mm, MPa. Gmsh first-order geometry, straight midside nodes.
All test loads point down. Supports redistribute load on rigid, bilateral
seats. This does not model preload, slipping, drop, temperature or creep.
"""
from pathlib import Path
import itertools,sys,time,json
import numpy as np
from scipy import sparse
from .c6_mesh import build
from .cassette import D,ROWS,FLOOR,pb,carrier
from a350 import spec as s

EDGES=np.array(list(itertools.combinations(range(4),2)))
TRIS=np.array(list(itertools.combinations(range(4),3)))
W=np.sqrt(5.)/5
QUAD=W*np.eye(4)+(1.-W)*.25
TMP=s.ROOT/'build'/'c6-fem'
G=9.80665
ACC=3.*G
def shapes(p,t):
    nt=len(t)
    pairs=np.sort(t[:,EDGES],axis=2).reshape((-1,2))
    unique,ord=np.unique(pairs,axis=0,return_inverse=True)
    xyz=np.vstack((p,p[unique].mean(axis=1)))
    ids=np.column_stack([t,ord.reshape(nt,6)+len(p)]).astype('i4')
    dof=(3*ids[:,:,None]+np.arange(3,dtype='i4')).reshape(nt,30)
    diff=p[t[:,1:]]-p[t[:,:1]]
    tails=np.linalg.inv(diff).transpose(0,2,1)
    g=np.concatenate([-tails.sum(1)[:,None,:],tails],axis=1)
    return xyz,ids,dof,g

def gradient(g,w):
    # ∇Ni=(4Li-1)∇Li at a vertex; ∇Nij=4(Lj∇Li+Li∇Lj).
    e,f=EDGES.T
    a=(4*w[:,None]-1)*g
    b=4*(w[f,None]*g[:,e]+w[e,None]*g[:,f])
    return np.concatenate([a,b],axis=1)

def assemble(dof,g,v,n,lam,mu):
    # Compute the symmetric part once per element. Four samples integrate
    # degree two exactly for a straight-sided tetrahedron.
    r,c=np.triu_indices(30)
    nn=len(dof)
    ij=np.empty((2,nn,len(r)),dtype='i4')
    data=np.empty((nn,len(r)))
    for k in range(0,nn,1024):
        sl=slice(k,k+1024)
        m=dof[sl]
        length=len(m)
        a=m[:,r];b=m[:,c]
        ij[0,sl]=np.minimum(a,b)
        ij[1,sl]=np.maximum(a,b)
        d=np.stack([gradient(g[sl],w).reshape(length,30)for w in QUAD],axis=1)
        H=(d.transpose(0,2,1)@d).reshape(length,10,3,10,3)
        K=lam*H+mu*H.swapaxes(2,4)
        trace=np.einsum('tiaja->tij',H)
        for j in range(3):K[:,:,j,:,j]+=mu*trace
        data[sl]=K.reshape(length,30,30)[:,r,c]*v[sl,None]*.25
    S=sparse.coo_matrix((data.ravel(),tuple(ij.reshape(2,-1))),shape=(n,n)).tocsc()
    S.sort_indices()
    return S

def apply(K,u):
    return K@u+K.T@u-K.diagonal()*u

def patch(K,p,t,v,X,E,nu):
    # Pure-bending patch: sigma_xx = -E*z, all other stresses zero.
    # Compare discrete u.K.u with the analytic integral of E*z².
    x,y,z=X.T
    u=np.column_stack([-x*z,nu*y*z,.5*(x**2+nu*(z*z-y*y))]).ravel()
    calc=float(u@apply(K,u))
    a=p[t,2]
    theory=E*np.dot(v,(a.sum(1)**2+(a*a).sum(1))/20.)
    rel=abs(calc/theory-1.)
    if rel>1.e-6:raise ValueError(('bending patch',rel))
    return rel

def body_load(ids,v,total,node_count):
    # Consistent volume loading: -1/20 at vertices, 1/5 at edge nodes.
    share=np.array([-.05]*4+[.2]*6)
    a=-total*v[:,None]/v.sum()*share
    return np.bincount(ids.ravel(),a.ravel(),minlength=node_count)

def surfaces(ids,xyz,z):
    # Only exterior planar faces exactly in the requested plane.
    tri=ids[:,TRIS].reshape(-1,3)
    ok=np.max(abs(xyz[tri,2]-z),axis=1)<1.e-5
    tri=tri[ok]
    _,idx,counts=np.unique(np.sort(tri,axis=1),axis=0,return_index=True,return_counts=True)
    ii=idx[counts==1]
    j,i=np.divmod(np.flatnonzero(ok)[ii],4)
    corners=xyz[tri[ii]]
    area=np.linalg.norm(np.cross(corners[:,1]-corners[:,0],corners[:,2]-corners[:,0]),axis=1)*.5
    choose=np.array([np.nonzero(np.isin(EDGES,k).all(1))[0]+4 for k in TRIS])
    middle=ids[j[:,None],choose[i]]
    return np.column_stack([tri[ii],middle]),corners,area

def integrate(code,nodes,corners,x,y,r,*,inner=None):
    # Clip the pressure footprints against actual boundary triangles.
    # A three-point rule integrates quadratic interpolation exactly inside
    # each clipped triangular piece. Curves are polygonal approximations.
    import shapely as sh
    centre=sh.Point(x,y)
    if code=='C61':
        patch=sh.box(x-32.5,y-4.,x+32.5,y+4.).buffer(2.,quad_segs=64)
        for delta in (-16.,16.):
            patch=patch.difference(sh.Point(x+delta,y).buffer(1.75,quad_segs=64))
    else:
        hole=(1.8 if code=='PB1'else 1.45)if inner is None else inner
        patch=centre.buffer(r,quad_segs=96)
        if hole:patch=patch.difference(centre.buffer(hole,quad_segs=96))
    tri=sh.polygons(corners[:,:,:2])
    idx=np.flatnonzero(sh.intersects(tri,patch))
    clipped=sh.intersection(tri[idx],patch)
    fragments=sh.constrained_delaunay_triangles(clipped)
    parts,offsets=sh.get_parts(fragments,return_index=True)
    sizes=sh.area(parts)
    valid=sizes>1.e-12
    pts=sh.get_coordinates(parts[valid]).reshape((-1,4,2))[:,:3,:]
    ar=sizes[valid]
    # Barycentric shape functions inside the parent facet.
    tri_ix=idx[offsets[valid]]
    parent=corners[tri_ix,:,:2]
    sample=(.5*np.eye(3)+1./6.)@pts
    B=parent[:,1:,:]-parent[:,:1,:]
    uv=(sample-parent[:,:1,:])@np.linalg.inv(B)
    lam=np.concatenate([1.-uv.sum(axis=2,keepdims=True),uv],axis=2)
    assert lam.min()>-1.e-6
    a=lam*(2.*lam-1.)
    b=4.*lam[:,:,[0,0,1]]*lam[:,:,[1,2,2]]
    w=np.concatenate([a,b],axis=2).mean(axis=1)*ar[:,None]
    m=w.sum()
    assert abs(m/patch.area-1)<.008,(code,x,y,m,patch.area)
    assert np.max(abs((sample.mean(axis=1)*ar[:,None]).sum(0)/m-[x,y]))<.01
    return nodes[tri_ix],w/m,m

def spots(code):
    if code=='C61':
        return [(x,y,2.7,3.6)for x,y in pb.BOARD],[(0.,y,FLOOR,0.)for y in ROWS]
    if code=='PB1':
        return [(x,y,15.,2.25)for x,y in pb.POST],[(x,y,4.5,3.5)for x,y in pb.BOARD]
    if code in ('PB2','PB2L'):
        return [(0.,y,3.2,2.75)for y in (-7.,7.)],[(x,y,4.6,2.25)for x,y in pb.POST]
    raise ValueError(code)

def boundary(code,X,ids,vol,own,total):
    supports,loads=spots(code)
    # Set the vertical displacement to zero only in the head / boss
    # footprints. Pin the two horizontal translations at one point,
    # then the remaining rotation at a remote point on the same X.
    areas=[];fixed=[];groups=[]
    for x,y,z,r in supports:
        a=np.flatnonzero((abs(X[:,2]-z)<1.e-5)&(np.linalg.norm(X[:,:2]-[x,y],axis=1)<=r+1.e-4))
        if len(a)<5:raise ValueError(('support',code,len(a)))
        fixed.extend(a*3+2);groups.append(a)
    i0=groups[0][0]
    all_id=np.concatenate(groups)
    other=all_id[abs(X[all_id,1]-X[i0,1]).argmax()]
    fixed.extend([i0*3,i0*3+1,other*3])
    force=np.zeros(len(X)*3)
    force[2::3]=body_load(ids,vol,own,len(X))
    nodes,C,_=surfaces(ids,X,loads[0][2])
    for x,y,z,r in loads:
        nn,w,patch=integrate(code,nodes,C,x,y,r)
        areas.append(float(patch))
        np.add.at(force,3*nn+2,-w*(total-own)/len(loads))
    assert abs(force.sum()+total)<1.e-8
    assert abs(np.dot(X[:,0],force[2::3]))<.015 and abs(np.dot(X[:,1],force[2::3]))<.015
    return np.array(fixed),force,areas,groups

def stress(g,ids,lam,mu,u):
    q=u.reshape(-1,3)[ids].transpose(0,2,1)
    vm=[]
    for w in QUAD:
        H=q@gradient(g,w)
        strain=(H+H.swapaxes(1,2))*.5
        tr=np.trace(strain,axis1=1,axis2=2)
        dev=2.*mu*(strain-tr[:,None,None]*np.eye(3)/3.)
        vm.append(np.sqrt(1.5*np.sum(dev**2,axis=(1,2))))
    return np.array(vm).T

def solve(code,h):
    import qdldl
    import gc
    started=time.perf_counter()
    p,t,v,quality,part=build(code,h)
    # Case bounds include the lid, fasteners and specimen as hand-calculated
    # allowances, with a small excess over nominal piece mass per stage.
    total={'PB2':.410,'PB2L':.410,'PB1':.375,'C61':.345}[code]*ACC
    own=part.data[3]*ACC
    E,nu=(1800.,.38)if code=='C61'else(69000.,.33)
    lam=E*nu/((1.+nu)*(1.-2*nu));mu=E/(2.*(1.+nu))
    X,ids,dof,g=shapes(p,t)
    fixed,f,areas,groups=boundary(code,X,ids,v,own,total)
    n=len(f);free=np.setdiff1d(np.arange(n),fixed)
    S=assemble(dof,g,v,n,lam,mu)
    print('dof',n,'nnz',S.nnz,'surfaces',np.round(areas,2),flush=True)
    err=patch(S,p,t,v,X,E,nu)
    gc.collect()
    K=S[:,free][free,:].tocsc()
    K.sort_indices()
    solver=qdldl.Solver(K,upper=True)
    u=np.zeros(n)
    u[free]=solver.solve(f[free])
    for _ in range(2):
        delta=f-apply(S,u)
        u[free]+=solver.solve(delta[free])
    del solver,K
    gc.collect()
    F=apply(S,u)-f
    residual=np.linalg.norm(F[free])/total
    reactions=F.reshape(-1,3)
    loss=np.linalg.norm(reactions.sum(axis=0)+[0.,0.,-total])/total
    z=[reactions[q,2].sum()for q in groups]
    forces=np.zeros_like(f);forces[fixed]=F[fixed]
    moments=np.linalg.norm(np.cross(X,(forces+f).reshape(-1,3)).sum(axis=0))
    assert max(loss,residual,moments*.01)<1.e-6,(code,loss,residual,moments)
    stress_q=stress(g,ids,lam,mu,u)
    U=u.reshape(-1,3)
    vm=stress_q.max(axis=1)
    # 99.5% volume quantile of element maxima, to retain information about
    # bulk stress without presenting a mesh-dependent peak as allowability.
    seq=np.argsort(vm)
    q995=vm[seq[np.searchsorted(v[seq].cumsum(),v.sum()*.995)]]
    dz=-U[:,2];i=dz.argmax()
    print('max downward mm',dz[i],'VM99.5/max',q995,vm.max(),'R',np.round(z,3),'time',round(time.perf_counter()-started,2),flush=True)
    assert min(z)>0.
    path=TMP/f'{code}-{h:g}'
    row=dict(item=code,h_mm=h,E_MPa=E,poisson=nu,total_N=total,own_N=own,acc_m_s2=ACC,nodes=len(X),
        tets=len(v),dof=n,min_quality=quality,volume_error_pct=(v.sum()/part.data[0]-1)*100,
        patch_error=err,residual=residual,force_error=loss,moment_error_Nmm=moments,patch_mm2=areas,seat_N=z,
        down_mm=dz[i],at_mm=X[i].tolist(),up_mm=max(0.,U[:,2].max()),peak_vm_MPa=vm.max(),q995_MPa=q995,
        energy_Nmm=.5*u@f)
    TMP.mkdir(exist_ok=True,parents=True)
    Path(str(path)+'.json').write_text(json.dumps(row,indent=2),encoding='utf8')
    np.savez_compressed(str(path)+'.npz',X=X,U=U,vm=vm,ids=ids,v=v,force=f,fixed=fixed)
    return row
if __name__=='__main__':
    solve(sys.argv[1],float(sys.argv[2]))
