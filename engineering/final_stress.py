"""Quadratic plate stress envelope at all stored times and quadrature points.

For a fixed integration point the deviatoric stress vector is linear in 12
generalised loads. Von Mises is its weighted Euclidean norm. Use the triangle
inequality to remove points whose maximum cannot exceed a computed witness,
then test all remaining points across every input wrench. These are maxima
of a discrete, linear, clamped model only, not peak physical stress.
"""
import gc,sys
from .final_flex import *
from .final_fem import MU,LAM
from .c6_structure import QUAD,gradient,stress

def deviator(g,ids,U):
    # [tet, quadrature, symmetric tensor terms, unit load]
    out=np.empty((len(g),len(QUAD),6,12))
    for j,w in enumerate(QUAD):
        grad=gradient(g,w)
        for i in range(12):
            u=U[:,i].reshape(-1,3)[ids].transpose(0,2,1)
            H=u@grad
            e=.5*(H+H.transpose(0,2,1))
            A=(e-np.eye(3)*np.trace(e,axis1=1,axis2=2)[:,None,None]/3.)*(math.sqrt(1.5)*2*MU)
            out[:,j,:3,i]=A[:,range(3),range(3)]
            out[:,j,3:,i]=np.sqrt(2.)*A[:,(1,2,0),(2,0,1)]
    return out.reshape(-1,6,12)

def screen(block,forces):
    # The absolute load maxima give a generally loose but valid independent
    # upper bound over all times. Initial witnesses are real samples.
    en=np.maximum(abs(forces.min(0)),abs(forces.max(0)))
    upper=np.sqrt(np.einsum('pqj,pqj->pj',block,block))@en
    # Fast coarse maximisation on extrema of each load coordinate.
    k=np.unique(np.r_[np.argmin(forces,axis=0),np.argmax(forces,axis=0)])
    best=(0.,0,0)
    def probe(indices,ts):
        nonlocal best
        view=block[indices].reshape(-1,12)@forces[ts].T
        v=view.reshape(len(indices),6,len(ts))
        vals=np.einsum('ijk,ijk->ik',v,v)
        row,col=np.unravel_index(vals.argmax(),vals.shape)
        value=math.sqrt(vals[row,col])
        if value>best[0]:best=(value,int(indices[row]),int(ts[col]))
    probe(np.argsort(-upper)[:128],k)
    check(best[0]>0.,'nontrivial stress')
    shortlist=np.where(upper>=best[0]*(1-1e-10))[0]
    high=shortlist[np.argsort(-upper[shortlist])]
    # Refine via a rotated load basis with max absolute amplitudes and
    # a constant shift. No singular directions are discarded.
    center=forces.mean(0)
    scale=1./np.maximum(en,1.e-9)
    X=(forces-center)*scale
    _,basis=np.linalg.eigh(X.T@X)
    amps=np.abs(X@basis).max(0)
    selected=[]
    for batch in range(0,len(high),4096):
        m=high[batch:batch+4096]
        spread=block[m]@(basis/scale[:,None])
        bd=np.linalg.norm(block[m]@center,axis=1)+np.sqrt(np.einsum('pqj,pqj->pj',spread,spread))@amps
        upper[m]=np.minimum(upper[m],bd)
        selected.extend(m[upper[m]>=best[0]*(1-1.e-10)])
    filtered=np.asarray(selected,dtype=np.int64)
    order=filtered[np.argsort(-upper[filtered])]
    count=0
    for j in range(0,len(order),24):
        keep=order[j:j+24]
        if upper[keep[0]]<best[0]*(1-1.e-10):break
        for t in range(0,len(forces),8192):
            probe(keep,np.arange(t,min(t+8192,len(forces))))
        count+=len(keep)
    check(upper[best[1]]>=best[0]*(1-1.e-9),'invalid bound')
    return best,dict(points=len(upper),shortlist=len(high),rotated=len(order),fully_evaluated=count,peak_bound_MPa=num(upper.max()))

def run(code,level):
    unit=meshdata(code,level)
    tabled=[]
    category=[]
    for name,setup in workloads():
        with np.load(saved(name,setup))as z:
            check(str(z['partition'])==filehash(IN/'Partitions.json')and str(z['source'])==B['paths'][name]['sha256'],'stale')
            W=shift(z['W'][:,PLATES.index(code),:],np.array(unit['load_origin_mm']),np.array(unit['body_origin_mm']))
        category.append((name,setup,len(W)))
        tabled.append(W)
    W=np.vstack(tabled)
    with np.load(FOLDER/(code+'-'+level+'.npz'))as f:
        U,g,ids,v=[f[k]for k in ['U','g','ids','v']]
    check(len(v)==unit['tetrahedra']and len(U)==unit['dof']and len(W)==85923,'size')
    block=deviator(g,ids,U)
    (value,point,tick),extra=screen(block,W)
    orig=tick
    for name,setup,n in category:
        if tick<n:break
        tick-=n
    exact=stress(g,ids,LAM,MU,U@W[orig])
    check(abs(value-exact.max())<1.e-6 and abs(exact.ravel()[point]-value)<1.e-6,'independent stress calculation')
    peak_element=exact.max(1)
    order=np.argsort(peak_element)
    pct=peak_element[order[np.searchsorted(v[order].cumsum(),.995*sum(v))]]
    out=dict(item=code,mesh=level,inputs=len(W),path=name,setup=setup,t_s=num(DT*tick),event=path(name)['events'][tick],
             tetra_index=point//len(QUAD),integration_index=point%len(QUAD),vm_gauss_max_MPa=num(value),
             vm995_at_peak_MPa=num(pct),crosscheck_MPa=abs(value-exact.max()),**extra)
    data('Structure/Envelope/'+code+'-'+level+'.json',out)
    print(code,level,out['vm_gauss_max_MPa'],extra['fully_evaluated'],extra['points'],flush=True)

def collect():
    rows=[json.loads((OUT/'Structure/Envelope'/(k+'-'+z+'.json')).read_bytes())for k in PLATES for z in ('base','fine')]
    table('Structure/StressPeak.csv',rows)
    maximum=max((r for r in rows if r['mesh']=='fine'),key=lambda z:z['vm_gauss_max_MPa'])
    energy=read(OUT/'Structure/SampledStress.csv')
    for r in rows:
        old=next(d for d in energy if d['item']==r['item']and d['mesh']==r['mesh'])
        check(r['vm_gauss_max_MPa']+1e-6>=float(old['vm_node_near_peak_MPa']),'peak stress subset',r)
    data('Structure/Stress.json',dict(maps=len(rows),times_per_map=len(np.arange(85923)),
         peak_fine=maximum,total_discrete_pairs=sum(z['points']*z['inputs']for z in rows),
         independent_peak_error_MPa=max(z['crosscheck_MPa']for z in rows),
         method='Pointwise weighted deviatoric stress norm. Column triangle bounds in two bases, refined by exact combination of all times on potentially governing points. Separately crosschecked with full displacement field at each witnessed maximum.',
         limits='Discrete quadrature and input times only. Local stress at imposed restraints depends on mesh and clamp geometry. No yield, certification, fatigue or joint durability determination.'))

if __name__=='__main__':
    if sys.argv[1:]==['collect']:collect()
    else:
        for key in (sys.argv[1:]or PLATES):
            for level in ('base','fine'):
                run(key,level);gc.collect()
        if not sys.argv[1:]:collect()
