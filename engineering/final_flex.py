"""Use back-substituted spatial reactions to load the six Drive plate FE models.

The three-way mass partition is inserted as nested rigid bodies on the
original hinge. No stiffness is inserted into the inverse dynamics. The
loaded displacement is one-way, linear and quasi-static at each 10 ms tick.
"""
from .final_inverse import *
from .final_forward import cache
import sys

FOLDER=CACHE/'flex'
PART=json.loads((IN/'Partitions.json').read_bytes())
PLATES=list(PART['plates'])
def modified(st,label):
    source=ET.fromstring(model_text(False,st,label))
    for code,t in PART['plates'].items():
        node=source.find(".//body[@name='link"+str(t['frame'])+"']")
        parts=t['groups']
        for x,y in zip(combine(parts.values()),comp(B['links'][str(t['frame'])])):
            check(peak(x-y)<2e-9,code,'partition')
        node.remove(node.find('inertial'))
        foot=body(ET.Element('tmp'),code+'_root',[0,0,0],[parts['foot']])
        node.insert(0,foot.find('inertial'))
        held=node.findall('body')
        bridge=body(node,code,[0,0,0],[parts['plate']])
        end=body(bridge,code+'_load',[0,0,0],[parts['head']])
        for child in held:
            node.remove(child);end.append(child)
    m=mj.MjModel.from_xml_string(ET.tostring(source,encoding='unicode'))
    check(m.nv==6 and m.nbody==19+int(st>0)+int(st>=3),'partitioned model size')
    return m

def solve_load(s,setup):
    n=s['n']
    W=np.empty((n,6,12));rot=np.empty((n,6,3,3));tcp=np.empty((n,6,3))
    error=np.zeros(n);torque=cache(s)['rigid']
    pose=np.array([v['pose'] for v in PART['plates'].values()])
    for st in np.unique(s['state']):
        st=int(st)
        m=modified(st,setup)
        d=mj.MjData(m)
        base=m.body('link1').id
        mid=np.array([m.body(k).id for k in PLATES])
        end=np.array([m.body(k+'_load').id for k in PLATES])
        tip=m.site(('Seam','T1','T2','T1','T2')[st]).id
        # Independent unmodified model for the eccentric case.
        alt=get_model(False,st,setup)
        test=mj.MjData(alt)
        for i in np.flatnonzero(s['state']==st):
            d.qpos[:]=s['q'][i];d.qvel[:]=s['v'][i];d.qacc[:]=s['a'][i]
            mj.mj_inverse(m,d);mj.mj_rnePostConstraint(m,d)
            if st==3 and setup!=C6:
                test.qpos[:]=s['q'][i];test.qvel[:]=s['v'][i];test.qacc[:]=s['a'][i]
                mj.mj_inverse(alt,test)
                error[i]=peak(d.qfrc_inverse-test.qfrc_inverse)
            else:error[i]=peak(d.qfrc_inverse-torque[i])
            # Force on the plate is the opposite of the transmitted wrench.
            r=d.xmat[mid].reshape(6,3,3)
            R=r@pose[:,:,:3]
            O=d.xpos[mid]*1000.+(r@pose[:,:,3,None]).squeeze(-1)
            rot[i]=R
            tcp[i]=((d.site_xpos[tip]*1000.-O)[:,None,:]@R).squeeze(1)
            b=d.subtree_com[base]*1000.-O
            head=-d.cfrc_int[end]
            plate=-d.cfrc_int[mid]-head
            # Each row is force in N, then moment in N mm about the
            # STEP origin, in local plate axes. Both spatial terms at the
            # same world COM reference point before subtraction.
            for off,z in [(0,head),(6,plate)]:
                W[i,:,off:off+3]=(z[:,None,3:]@R).squeeze(1)
                W[i,:,off+3:off+6]=((z[:,:3]*1000+np.cross(b,z[:,3:]))[:,None,:]@R).squeeze(1)
    check(peak(error)<1e-8,'changed inertia',s['name'],peak(error))
    return dict(W=W,R=rot,tcp=tcp,err=peak(error))

def workloads():
    for name in NAMES:
        yield name,('sheet'if name=='T2'else C6)
        if name=='R350':yield name,EDGE

def unitfile(key,mode):return OUT/'Structure/Maps'/(key+'-'+mode+'.json')
def saved(name,setup):return FOLDER/(name+'_'+setup+'.npz')
def loads():
    verify()
    check(filehash(IN/'Bodies.json')==PART['base'],'bad partition source')
    key=filehash(IN/'Partitions.json')
    FOLDER.mkdir(exist_ok=True,parents=True)
    for name,setup in workloads():
        s=path(name);d=solve_load(s,setup)
        np.savez(saved(name,setup),**d,partition=key,source=B['paths'][name]['sha256'])
        print(name,setup,d['err'],np.max(np.linalg.norm(d['W'][:,:,:3],axis=2),axis=0).round(2),flush=True)

def shift(W,X,Y):
    W=W.copy()
    W[:,3:6]-=np.cross(X,W[:,:3])
    W[:,9:12]-=np.cross(Y,W[:,6:9])
    return W

def meshdata(code,level):
    d=json.loads(unitfile(code,level).read_bytes())
    check(filehash(ROOT/d['source'])==d['sha'],code,'STEP changed')
    return d
def calculate(source,z,name,label,level):
    n=z['n']
    total=np.zeros((n,3));detail=[];picks={}
    raw=source['W'];tips=source['tcp'];poses=source['R']
    for i,k in enumerate(PLATES):
        fe=meshdata(k,level)
        origin=np.array(fe['load_origin_mm'])
        W=shift(raw[:,i,:],origin,np.array(fe['body_origin_mm']))
        C=np.array(fe['C'])
        state=W@C.T
        u=state[:,:3];w=state[:,3:6]
        delta=u+np.cross(w,tips[:,i]-origin)
        world=(poses[:,i]@delta[:,:,None]).squeeze(-1)
        total+=world
        energy=(state*W).sum(axis=1)*.5
        check(np.min(energy)>-1e-9,'energy',k)
        load=np.linalg.norm(W[:,:3],axis=1)
        moment=np.linalg.norm(W[:,3:6],axis=1)
        error=np.linalg.norm(delta,axis=1)
        at=int(np.argmax(error));worst=int(np.argmax(energy))
        row=dict(path=name,load=label,mesh=level,item=k,max_distal_force_N=num(load.max()),
                 max_distal_moment_Nm=num(moment.max()*.001),max_end_mm=num(np.linalg.norm(u,axis=1).max()),
                 max_rotation_mrad=num(np.linalg.norm(w,axis=1).max()*1000),max_tcp_mm=num(max(error)),
                 signed_z_at_peak_mm=num(world[at,2]),at_s=num(at*DT),event=z['events'][at],
                 strain_energy_Nmm=num(energy[worst]),peak_energy_s=num(worst*DT))
        detail.append(row)
        picks[k]=(float(energy[worst]),dict(path=name,setup=label,tick=worst,t_s=num(DT*worst),
                    event=z['events'][worst],wrench=W[worst],reaction_at_tip_mm=world[worst]))
    size=np.linalg.norm(total,axis=1)
    at=int(np.argmax(size))
    handoff=np.flatnonzero(np.diff(z['state'])!=0)+1
    full=dict(path=name,load=label,mesh=level,samples=n,rigid_delta_Nm=float(source['err']),
         max_combined_mm=num(size[at]),max_vertical_mm=num(peak(total[:,2])),max_xy_mm=num(np.linalg.norm(total[:,:2],axis=1).max()),
         at_s=num(at*DT),event=z['events'][at],active_state=int(z['state'][at]),
         at_handoffs_mm=num(size[handoff].max()),
         triangle_bound_mm=num(sum(u['max_tcp_mm']for u in detail)))
    return full,detail,picks,total

def summarize():
    verify()
    key=filehash(IN/'Partitions.json')
    rows=[];parts=[];worst={};comparison=[]
    for name,label in workloads():
        s=path(name)
        with np.load(saved(name,label))as d:
            check(key==str(d['partition'])and str(d['source'])==B['paths'][name]['sha256'],'stale applied load')
            for level in ('base','fine'):
                r,p,t,x=calculate(d,s,name,label,level)
                for k,(e,f) in t.items():
                    z=(k,level)
                    if z not in worst or e>worst[z][0]:worst[z]=e,f
                if level=='base':first=x
                else:
                    diff=np.linalg.norm(first-x,axis=1)
                    comparison.append(dict(path=name,load=label,max_point_difference_mm=num(diff.max()),
                        relative_to_peak=num(diff.max()/r['max_combined_mm']),time_s=num(diff.argmax()*DT)))
                    print(name,label,'maximum mm',r['max_combined_mm'],'mesh difference',comparison[-1]['max_point_difference_mm'],flush=True)
                rows.append(r);parts.extend(p)
    from .final_fem import result_stress
    stress=[];hook=[]
    for (k,level),(e,p)in sorted(worst.items()):
        with np.load(FOLDER/(k+'-'+level+'.npz'))as f:
            u=f['U']@p['wrench']
            m=result_stress(f['g'],f['ids'],f['v'],u)
        stress.append(dict(item=k,mesh=level,path=p['path'],setup=p['setup'],event=p['event'],time_s=p['t_s'],
             energy_Nmm=num(e),**m))
    for level in ('base','fine'):
        d=meshdata('T12',level)
        for tag,case in d['hook'].items():hook.append(dict(mesh=level,scenario=tag,**case))
    table('Structure/Systems.csv',rows);table('Structure/Plates.csv',parts)
    table('Structure/Convergence.csv',comparison);table('Structure/SampledStress.csv',stress);table('Structure/Hook.csv',hook)
    maps=[meshdata(k,lv)for k in PLATES+['T12']for lv in ('base','fine')]
    doc=dict(cases=len(rows),maps=len(maps),samples_per_mesh=sum(r['samples']for r in rows if r['mesh']=='fine'),
        total_tets=sum(x['tetrahedra']for x in maps),max_relative_patch_test=max(d['patch']for d in maps),
        max_residual_N=max(d['force_residual_N']for d in maps),max_moment_residual_Nmm=max(d['moment_residual_Nmm']for d in maps),
        max_reciprocity=max(d['reciprocity_relative']for d in maps),max_rigid_delta_Nm=max(r['rigid_delta_Nm']for r in rows),
        fine_worst=max((r for r in rows if r['mesh']=='fine'),key=lambda r:r['max_combined_mm']),
        max_mesh_difference_mm=max(r['max_point_difference_mm']for r in comparison),
        max_mesh_difference_ratio=max(r['relative_to_peak']for r in comparison),
        scope='Drive only. A11 A21 A31 A42 A52 A61 rigidly clamped on ideal bolt patches, mass split by station. Sum of small translations and rotation cross lever vectors at active seam/TCP. Separate isolated T12.',
        assumption='Uniform isotropic linear elastic 69 GPa, nu=.33. Geometric tetrahedra with straight midside nodes and quadratic displacement. Equivalent distal and distributed plate wrenches from split-body RNE. No wiring/wire loads, preloads, local contact, connector loads, bearing or drive compliance, clearances, tolerance, yield, modal or fatigue prediction.',
        stress_scope='Element maxima from four quadrature points, volume percentile 99.5%, sampled at maximum plate strain energy, not a global bound. Fixation peaks are mesh and boundary-condition dependent.')
    data('Structure/Summary.json',doc)
    check(doc['max_mesh_difference_ratio']<.1,'mesh dependence needs investigation')

if __name__=='__main__':
    if 'maps'not in sys.argv:loads()
    if 'loads'not in sys.argv:summarize()
