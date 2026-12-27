"""Independent weak-form assembly on a small skew patch, separate node indexing."""
import numpy as np
from scipy.spatial import cKDTree
from skfem import MeshTet,Basis,ElementVector,ElementTetP2,asm
from skfem.models.elasticity import linear_elasticity,lame_parameters
from .c6_structure import shapes,assemble,apply,patch,D
from a350.vision import write

def check():
    m=MeshTet.init_tensor(np.array([.2,2.,2.7,4.1]),np.array([.1,1.3,3.]),np.array([-1.,0.,.4,1.2]))
    m.p[:]=np.array([[1.,.3,.1],[-.2,.9,.14],[.05,-.4,1.2]])@m.p
    p=m.p.T;t=m.t.T
    vol=np.abs(np.linalg.det(p[t[:,1:]]-p[t[:,:1]]))/6.
    X,ids,dof,g=shapes(p,t)
    b=Basis(m,ElementVector(ElementTetP2()),intorder=2)
    dist,index=cKDTree(X).query(b.doflocs.T)
    assert max(dist)<1.e-10 and len(X)*3==b.N
    inv=3*index
    for k,axis in enumerate(b.split_indices()):inv[axis]+=k
    assert np.array_equal(np.sort(inv),np.arange(b.N))
    errors=[]
    for e,nu in [(1800.,.38),(69000.,.33)]:
        lam,mu=lame_parameters(e,nu)
        ref=asm(linear_elasticity(lam,mu),b)
        S=assemble(dof,g,vol,b.N,lam,mu)
        bend=patch(S,p,t,vol,X,e,nu)
        full=S+S.T
        full.setdiag(S.diagonal())
        rel=np.linalg.norm((ref-full[inv,:][:,inv]).data)/np.linalg.norm(ref.data)
        errors.append([e,nu,rel,bend])
        assert max(rel,bend)<1.e-11
    case=dict(scope='Skewed tetrahedral patch. Independent scikit-fem quadratic stiffness including all DOFs. Relative Frobenius error, pure bending energy residual.',vertices=len(p),tetrahedra=len(t),dof=int(b.N),rows=errors)
    print(case)
    D.mkdir(exist_ok=True,parents=True)
    write(D/'Patch.json',case)
if __name__=='__main__':check()
