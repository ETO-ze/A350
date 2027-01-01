"""Drive plate flexibility. Local linear FE solves for six distal unit wrenches
and six distributed unit wrenches. Each mesh is regenerated from a released
STEP checked against the fabrication traveller. No bolt/preload compliance.
"""
from .final_model import *
from .final_inverse import CACHE
from .c6_mesh import mesh
from .c6_structure import shapes,assemble,apply,patch,body_load,stress,surfaces
import sys,gc
import qdldl

FOLDER=CACHE/'flex'
FILES=ROOT/'fabrication/Q26/Drive'
H=read(FILES/'Holes.csv')
P={z['图号']:z for z in read(FILES/'Parts.csv')}
PARTS=('A11','A21','A31','A42','A52','A61','T12')
# Plate local datum. Inlet radius, bolt numbers (1-based), outlet face z,
# outlet radius and bolt numbers. Include the cylindrical shoulder flange.
SYSTEM={
    'A11':(4.8,range(10,14),0.,4.15,range(2,10)),
    'A21':(4.1,range(1,7),0.,3.25,range(9,17)),
    'A31':(4.,range(1,7),0.,4.,range(8,12)),
    'A42':(4.,range(1,4),8.,3.,range(4,8)),
    'A52':(3.,range(1,7),0.,4.,range(7,10)),
    'A61':(3.45,range(1,7),0.,4.,range(10,14)),
    'T12':(3.0,range(1,3),None,None,[])}
# These are material assumptions, not test certificates.
MODULUS=69000.
NU=.33
MU=MODULUS/(2.*(1.+NU))
LAM=MODULUS*NU/((1.+NU)*(1.-2*NU))
BASE={'A11':5.5,'A21':5.5,'A31':4.,'A42':4.,'A52':3.6,'A61':4.,'T12':1.6}
FINE={'A11':3.7,'A21':3.6,'A31':2.8,'A42':2.7,'A52':2.4,'A61':2.9,'T12':1.}
def unitmap(X,weights,origin):
    """Least-square distribution for 3 forces and 3 moments (N and N mm).
    Use the transpose of this same map to measure work-conjugate displacement
    and small rotation. This preserves resultants rather than loading one node.
    """
    a=X-origin
    h=np.zeros((len(a),3,6));h[:,:,:3]=np.eye(3)
    x,y,z=a.T
    h[:,0,4]=z;h[:,0,5]=-y
    h[:,1,3]=-z;h[:,1,5]=x
    h[:,2,3]=y;h[:,2,4]=-x
    mat=h.reshape(-1,6)
    wt=(h*weights[:,None,None]).reshape(-1,6)
    M=mat.T@wt
    out=wt@np.linalg.inv(M)
    check(peak(mat.T@out-np.eye(6))<1e-8,'unit wrench')
    return out

def holes(code,nums):
    rows={int(y['孔号']):y for y in H if y['图号']==code}
    return np.array([[float(rows[j][k+'_mm'])for k in 'XYZ']for j in nums])

def supports(code,X,ids,vol):
    rs,ns,z,rd,nd=SYSTEM[code]
    a=holes(code,ns)
    uv=[0,1];ax=2
    if code=='A11':
        ax=1;uv=[0,2];e=-72.
    elif code=='T12':
        ax=0;uv=[1,2];e=7.45
    else:e=11. if code=='A61'else z
    pick=np.flatnonzero(abs(X[:,ax]-e)<1e-5)
    fixed=[]
    for y in a:
        num_pick=pick[np.linalg.norm(X[pick][:,uv]-y[uv],axis=1)<rs]
        check(len(num_pick)>=5,'clamp missing',code,y,len(num_pick))
        fixed.extend(num_pick)
    fixed=np.unique(fixed)
    # Localised tied patches at the mating face about each fastening bore.
    # Geometry at actual holes, no fastener or preload model.
    pts=np.zeros(len(X));counts=[]
    if code!='T12':
        b=holes(code,nd);b[:,2]=z
        pick=np.flatnonzero(abs(X[:,2]-z)<1.e-5)
        for y in b:
            loc=pick[np.linalg.norm(X[pick]-y,axis=1)<rd]
            check(len(loc)>=5,'patch missing',code,y)
            counts.append(len(loc));pts[loc]+=1./len(loc)
        center=b.mean(axis=0)
    else:
        # Right T12 finger. The left is the mirrored part. Use a flat land
        # adjacent to the calibrated PB3 crown, away from the R0.6 root.
        loc=np.where((abs(X[:,1]-14.4)<1e-6)&(X[:,0]>=4.95-1e-5)&(X[:,0]<=6.25)&(abs(X[:,2])<=4.9))[0]
        check(len(loc)>=9,'ledge mesh')
        pts[loc]=1.;counts=[len(loc)];center=np.array([5.4,14.4,0.])
    check(not np.any(pts[fixed]),'support/load overlap')
    pts/=sum(pts)
    mass=body_load(ids,vol,-1.,len(X))
    com=mass@X
    f=np.hstack([unitmap(X,pts,center),unitmap(X,mass,com)])
    return (3*fixed[:,None]+np.arange(3)).ravel(),f,center,com,counts

def result_stress(g,ids,vol,u):
    vm=stress(g,ids,LAM,MU,u).max(axis=1)
    seq=np.argsort(vm)
    q=vm[seq[np.searchsorted(vol[seq].cumsum(),vol.sum()*.995)]]
    return dict(vm995_MPa=num(q),vm_node_near_peak_MPa=num(vm.max()),
                max_field_mm=num(np.linalg.norm(u.reshape(-1,3),axis=1).max()))

def run(code,level):
    check(code in PARTS and level in ('base','fine','extra'),'element set')
    FOLDER.mkdir(exist_ok=True,parents=True)
    pth=ROOT/P[code]['主文件']
    check(filehash(pth)==P[code]['SHA256'].lower(),code,'STEP mismatch')
    h={'base':BASE[code],'fine':FINE[code],'extra':FINE[code]*.77}[level]
    circles={'base':10,'fine':13,'extra':16}[level]
    p,t,v,quality=mesh(pth,h,circles)
    X,ids,dof,g=shapes(p,t)
    n=3*len(X)
    fixed,F,center,com,counts=supports(code,X,ids,v)
    free=np.setdiff1d(np.arange(n),fixed)
    print(code,level,h,len(t),n,len(fixed),counts,flush=True)
    K=assemble(dof,g,v,n,LAM,MU)
    er=patch(K,p,t,v,X,MODULUS,NU)
    A=K[:,free][free,:].tocsc();A.sort_indices()
    gc.collect()
    solver=qdldl.Solver(A,upper=True)
    U=np.zeros_like(F)
    residual=force_err=moment_err=0.
    for j in range(12):
        col=U[:,j]
        col[free]=solver.solve(F[free,j])
        col[free]+=solver.solve((F[:,j]-apply(K,col))[free])
        react=apply(K,col)-F[:,j]
        residual=max(residual,np.linalg.norm(react[free]))
        react[free]=0.
        delta=(react+F[:,j]).reshape(-1,3)
        force_err=max(force_err,np.linalg.norm(delta.sum(axis=0)))
        moment_err=max(moment_err,np.linalg.norm(np.cross(X-center,delta).sum(axis=0)))
    del solver,A,K
    gc.collect()
    C=F.T@U
    reciprocal=peak(C-C.T)/peak(C)
    check(max(force_err,residual)<1.e-6 and moment_err<.0001 and reciprocal<1.e-7,
          'equilibrium',code,residual,moment_err,force_err,reciprocal)
    check(np.min(np.linalg.eigvalsh(C))>0.,'non-positive compliance')
    report=dict(code=code,mesh=level,h_mm=h,circles=circles,source=P[code]['主文件'],sha=filehash(pth),
                tetrahedra=len(t),dof=n,constrained_dof=len(fixed),load_nodes=counts,
                volume_mm3=v.sum(),min_quality=quality,patch=er,free_residual=residual,
                force_residual_N=force_err,moment_residual_Nmm=moment_err,reciprocity_relative=reciprocal,
                E_MPa=MODULUS,nu=NU,load_origin_mm=center,body_origin_mm=com,C=C)
    if code=='T12':
        # Isolated single-finger 3g engineering stress case, not a rating.
        grip=json.loads((OUT/'Grip/Summary.json').read_bytes())
        forces={'nominal_peak':grip['max_nominal_one_hook_N'],'screen_peak':grip['max_screen_one_hook_N'],
                'one_finger_3g':G*3*B['loads'][EDGE]['kg']}
        report['hook']={}
        for tag,f in forces.items():
            w=np.zeros(12);w[1]=f
            w[7]=.00554*G*(3. if tag=='one_finger_3g'else 1.)
            report['hook'][tag]=dict(force_N=f,move_mm=num((C@w)[1]),**result_stress(g,ids,v,U@w))
    np.savez(FOLDER/(code+'-'+level+'.npz'),U=U,ids=ids,g=g,v=v)
    data('Structure/Maps/'+code+'-'+level+'.json',report)
    print('solved',code,level,'res',residual,'recip',reciprocal,flush=True)

def main():
    for a in sys.argv[1:]or PARTS:
        key,_,test=a.partition(':')
        for level in ([test]if test else ['base','fine']):run(key,level)

if __name__=='__main__':main()
