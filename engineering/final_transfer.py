"""Coupled Drive / T1 / C6 contact study, from open approach through departure.

The six load plates supply a changing elastic model at the tool centre.
Kinematics and the unloaded free deformation are prescribed. Contact forces
are NOT prescribed. A six-DOF support, two actuated sliders and a free box
interact with gravity and fixed source/destination nests. No state resets at
pickup, nominal transfer, placement or release. This is a sensitivity study,
not a validation of real friction, jaw forces, modal masses or controls.
"""
from .final_model import *
from .final_slide import sample,Setting,scene,quat
from .final_flex import meshdata,PLATES,shift
from .final_direct import balance
from .final_contacts import rpy
from a350.seating import screen,NESTS
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator
from dataclasses import asdict,dataclass
from copy import deepcopy

@dataclass(frozen=True)
class Setup:
    study:str='nominal'
    reference:str='free'
    floor_mu:float=.25
    jaw_mu:float=.10
    limit_N:float=3.
    mass_kg:float=1.
    damping:float=.70
    dx_mm:float=0.
    dy_mm:float=0.
    yaw_deg:float=0.
    sub:int=40
    opened:bool=False
    facets:int=8

def transport(R,d):
    # [local mount translation in mm, angle in radians] to world TCP [m,rad].
    n=len(d);z=np.zeros((n,6,6))
    z[:,:3,:3]=R*.001
    z[:,:3,3:]=(R@np.cross(d[:,None,:],np.eye(3)))*.001
    z[:,3:,3:]=R
    return z

def static_maps(s,i,j,label):
    # Remove prescribed payload before constructing the mass-spring model.
    # It is added exactly once through free-body contact in the integrator.
    empty=dict(s,state=np.ones(s['n'],dtype=int))
    W,frames=balance(empty,i,j,label)
    full,_=balance(s,i,j,label)
    n=len(W);u=np.zeros((n,6));du=np.zeros_like(u)
    C=np.zeros((n,6,6));err=0.
    for k,(R,p)in enumerate(frames):
        h=meshdata(PLATES[k],'fine')
        o,b=np.asarray(h['load_origin_mm']),np.asarray(h['body_origin_mm'])
        J=transport(R,p-o)
        S=np.asarray(h['C'])
        ext=shift(W[:,k],o,b)
        u+=np.einsum('nij,nj->ni',J,ext@S[:6].T)
        delta=shift(full[:,k]-W[:,k],o,b)
        du+=np.einsum('nij,nj->ni',J,delta@S[:6].T)
        C+=((J@S[:6,:6])@J.transpose(0,2,1))*1000.
        # For a single payload wrench, the torque seen by each local
        # interface must be the same when returned to the TCP in world axes.
        d=delta[:,3:6]-np.cross(p-o,delta[:,:3])
        tip=np.c_[np.einsum('nij,nj->ni',R,delta[:,:3]),.001*np.einsum('nij,nj->ni',R,d)]
        if k==0:ref=tip
        err=max(err,peak(ref-tip))
    solve=np.einsum('nij,nj->ni',C,ref)
    check(err<1e-8 and peak(du-solve)<1e-9 and peak(C-C.transpose(0,2,1))<1e-8,
          'reciprocal work',err,peak(du-solve))
    check(np.linalg.eigvalsh(C).min()>0,'compliance')
    return u,(C+C.transpose(0,2,1))*.5,dict(wrench_difference=num(err),deflection_residual=float(peak(du-solve)),
                      payload_shift_mm=num(1000.*peak(np.linalg.norm(du[:,:3],axis=1))))

@lru_cache(maxsize=2)
def source(name,label):
    s=path(name)
    i=np.flatnonzero((s['events']=='capture')&(s['state']==1))[0]-1
    j=np.flatnonzero((s['events']=='depart')&(s['state']==1))[-1]+1
    h=(s['events'][i:j]).copy()
    check(set(s['state'][i:j])=={1,3} and (s['jaw_mm'][[i,j-1]]==3.).all(),'T1 window')
    u,C,checks=static_maps(s,i,j,label)
    idx=np.flatnonzero(h=='close')[-1]
    a=sample(name,label)
    e=a['F'][:,0]
    check(peak(u[idx,:3]*1000-a['u'])<1e-6 and peak(u[idx,3:]-a['w'])<1e-8 and
        abs(1000*e@C[idx,:3,:3]@e-1/a['k'])<1e-6,'closure compliance')
    seat='T1' if name!='R350'else name
    pick=np.asarray(B['paths'][seat]['pick']['T1'])
    drop=np.asarray(B['paths']['T1']['drop']['T1'])
    built=s['wrist_mm'][i:j]-[0,0,B['tcp_mm']['T1']]
    pose=np.c_[built*.001,-np.deg2rad(s['yaw_deg'][i:j])]
    h[0]='capture'
    check(abs(pose[idx,2]-.039)<1e-8 and abs(pose[0,3]-pose[idx,3])<1e-7,'jaw height')
    return dict(info=a,u=u,C=C,checks=checks,pose=pose,h=h,first=int(i),pick=pick,drop=drop,
                jaw=s['jaw_mm'][i:j],start=np.asarray(B['paths'][name]['pick']['T1']))

def modes(C,r):
    # A reduced impedance anchored at the unloaded TCP, not actuator tuning.
    K=np.linalg.inv(C)
    mass=np.r_[np.full(3,r.mass_kg+.05),np.full(3,.01*r.mass_kg+.000016)]
    scale=np.sqrt(mass)
    vals,V=np.linalg.eigh(K/scale[:,None]/scale[None,:])
    D=((V*(2*r.damping*np.sqrt(vals))[:,None,:])@V.transpose(0,2,1))*scale[:,None]*scale[None,:]
    return K,D,mass,np.sqrt(vals)

def add_profile(xml,world,n):
    # Upper fillet on each hook as a union of convex extrusions. The exact
    # x-z section is taken at y=0. Linear chords bound its radial error.
    # Chamfer and fillet shapes are not available in the box-only control.
    check(n in (4,8,16),'profile')
    asset=ET.SubElement(xml,'asset')
    def prism(parent,name,points,half,typ):
        vs=[[x*.001,y*.001,z*.001]for x,z in points for y in (-half,half)]
        ET.SubElement(asset,'mesh',name=name,vertex=vector(np.ravel(vs)))
        ET.SubElement(parent,'geom',name=name,type='mesh',mesh=name,contype=str(typ),conaffinity=str(3-typ))
    payload=world.find("./body[@name='C6']")
    for key,sign in (('L',-1),('R',1)):
        hook=world.find("./body[@name='support']/body[@name='hook-"+key+"']")
        def point(i):
            theta=i*(math.pi*.5/n)
            return sign*(6.85+.6*math.sin(theta)),.6*(1.-math.cos(theta))
        for j in range(n):
            x,z=point(j)
            y,t=point(j+1)
            prism(hook,'round'+key+str(j),[(x,-.4),(y,-.4),(y,t),(x,z)],5.,1)
        prism(payload,'bevel'+key,[(6.25*sign,0.),(6.7*sign,.45),(6.25*sign,.45)],13.,2)

def physical(s,r,detail=None):
    cfg=Setting(limit_each_N=r.limit_N,surface_mu=r.floor_mu,arm_mass_kg=r.mass_kg,sub=r.sub)
    xml=ET.fromstring(scene(s['info'],cfg))
    xml.set('model','A350 T1 continuous '+s['info']['name'])
    w=xml.find('worldbody')
    a=w.find("./body[@name='support']")
    del a.attrib['pos'];del a.attrib['quat']
    a.remove(a.find('joint'))
    ET.SubElement(a,'freejoint',name='support6')
    pick=s['pick'];drop=s['drop']
    check(tuple(NESTS['WB1'][1])==(114.,111.,3.) and np.max(abs(pick[:2]-drop[:2]))>120,'nests')
    seat=w.find("./body[@name='seat']")
    for g in list(seat.findall('geom')):
        if g.get('name')=='floor':continue
        mid=np.fromstring(g.get('pos'),sep=' ')
        for k,c in [('in',pick),('out',drop)]:
            q=deepcopy(g);q.set('name',k+'_'+g.get('name'))
            q.set('pos',vector(mid+np.r_[c[:2],0]*.001))
            seat.append(q)
        seat.remove(g)
    if r.facets:add_profile(xml,w,r.facets)
    for g in w.iter('geom'):
        if g.get('contype')=='1'or (g.get('contype')=='2'and g.get('name')!='PB1'):
            g.set('friction',vector([r.jaw_mu,.001,.0001]))
    if detail is not None:detail(xml,w,s,r)
    m=mj.MjModel.from_xml_string(ET.tostring(xml,encoding='unicode'))
    check(m.nv==14 and m.nq==16 and m.joint('free').qposadr[0]==9 and m.neq==1 and m.nu==2,
          'free bodies')
    return m

def commands(s,r):
    pose=s['pose']
    t=np.arange(len(pose))*DT
    dt=DT/r.sub
    sec=np.arange((len(pose)-1)*r.sub+1)*dt
    whole=np.arange(len(sec))//r.sub
    u=s['u'].copy()
    if r.reference=='local':
        i=np.flatnonzero(s['h']=='close')[-1];j=np.flatnonzero(s['h']=='unload')[0]
        x=np.clip((t-t[i])/(t[j]-t[i]),0.,1.)
        a=(x*x*x*(10-15*x+6*x*x))[:,None]
        # Ideal subtraction of the local free offset at two distinct stations.
        # This synthetic blend is a comparison only, never a robot command.
        u-=(1.-a)*u[i]+a*u[j]
    else:check(r.reference=='free','reference')
    p=pose[:,:3]+u[:,:3]
    curve=CubicHermiteSpline(t,p,diff(p))
    ang=Rotation.from_rotvec(u[:,3:])*Rotation.from_euler('z',pose[:,3:4])
    rv=ang.as_rotvec()
    check(peak(rv)<.5,'branch')
    orient=Rotation.from_rotvec(CubicHermiteSpline(t,rv,diff(rv))(sec))
    q=np.roll(orient.as_quat(),1,axis=1)
    xyz=curve(sec)
    lin=curve(sec,1)
    om=(orient[1:]*orient[:-1].inv()).as_rotvec()/dt
    omega=np.vstack((om[:1],.5*(om[1:]+om[:-1]),om[-1:]))
    v=np.c_[lin,omega]
    acc=np.c_[curve(sec,2),diff(omega,dt)]
    gap=np.full(len(sec),.003)if r.opened else PchipInterpolator(t,s['jaw']*.001)(sec)
    K,D,mass,w=modes(s['C'],r)
    check(peak(w)*dt<.8 and dt<=.00025,'integration step',dt,peak(w)*dt)
    return xyz,q,v,acc*mass,gap,K,D,whole,peak(w)*dt

def classify(m):
    # Split the two ideal flats, the central stem and all remaining
    # features. Total vertical support is assessed on each entire finger.
    a=[m.geom(i).name for i in range(m.ngeom)]
    kinds={}
    for i,g in enumerate(a):
        for j,f in enumerate(a):
            key=(i,j)
            if 'floor' in (g,f):kind='ground'
            elif 'pocket'in g or 'pocket'in f:
                kind='out_wall'if g.startswith('out_')or f.startswith('out_')else 'in_wall'
            elif {g,f}=={'ledgeL','flat'}:kind='L'
            elif {g,f}=={'ledgeR','flat'}:kind='R'
            elif 'stem' in (g,f):kind='stem'
            else:kind=g+'_'+f
            kinds[key]=kind
    return kinds

def start(m,s,r,xyz,q,v):
    d=mj.MjData(m)
    d.qpos[:3]=xyz[0];d.qpos[3:7]=q[0];d.qvel[:3]=v[0,:3]
    d.qvel[3:6]=Rotation.from_quat(np.roll(q[0],-1)).inv().apply(v[0,3:])
    d.qpos[7:9]=.003
    a=s['info']['F'];c=s['start']+a@[r.dx_mm,r.dy_mm,0.]
    rot=a@Rotation.from_euler('z',r.yaw_deg,degrees=True).as_matrix()
    d.qpos[9:12]=c*.001;d.qpos[12:16]=quat(rot)
    xy=c-s['pick'];yaw=math.degrees(math.atan2(rot[1,0],rot[0,0]))
    test=screen('WB1',(float(xy[0]),float(xy[1]),yaw))
    check(test['minimum_mm']>0,'initial position')
    return d,c

def clearance(d,drop):
    p=d.qpos[9:12]*1000.-drop
    yaw,tilt=rpy(d.qpos[12:16])
    a=math.degrees(yaw)
    side=screen('WB1',(float(p[0]),float(p[1]),a))['minimum_mm']if abs(a)<=5 else ''
    return dict(drop_x_mm=num(p[0]),drop_y_mm=num(p[1]),drop_z_mm=num(p[2]),
             drop_yaw_deg=num(a),drop_tilt_deg=num(math.degrees(tilt)),planar_margin_mm=side)

def run(name,label,r,*,detail=None,export=None):
    s=source(name,label)
    m=physical(s,r,detail)
    xyz,q,v,ff,gap,K,D,index,rate=commands(s,r)
    d,c0=start(m,s,r,xyz,q,v)
    by=classify(m)
    events=[];other=set()
    fingers={int(m.body('hook-'+k).id):a for a,k in enumerate(('L','R'))}
    hooks={j:fingers[m.geom_bodyid[j]]for j in range(m.ngeom)if m.geom_bodyid[j]in fingers}
    min_left=min_right=1.e6;peak_side=0.;z_sum=0.;lift_started=None;before_lift=0
    xy=np.empty(6);vel=np.empty(6);vec=np.empty(3);iv=np.empty(4);cn=np.zeros(6)
    info=dict(path=name,load=label,**asdict(r))
    ground=touch=in_wall=out_wall=flown=both=ground_air=0
    support_peak=contact_peak=penetration=0.
    min_air=1000.;min_each=1000.;gap_at_grip=-1
    pick_slide=initial_drift=settle=ground_at_grip=0
    closing=np.flatnonzero(s['h']=='close');last_close=closing[-1]
    check(('verify_grip'in s['h'])and ('release'in s['h']),'phases')
    zref=s['pose'][:,2]*1000.
    valid=np.zeros(len(zref),bool)
    valid[np.flatnonzero(s['h']=='test_lift')[0]:np.flatnonzero(s['h']=='unload')[0]]=True
    valid&=zref>=47.
    p=d.qpos;u=d.qvel;inp=d.qfrc_applied
    # For the flight interval compare the integrated vertical contact
    # impulse to C6's change in COM momentum plus the weight impulse.
    flight_ix=np.flatnonzero(valid)
    check(peak(np.diff(flight_ix)-1)==0,'continuous transfer interval')
    in_time=int(flight_ix[0])*r.sub
    out_time=int(flight_ix[-1]+1)*r.sub
    local_com=m.body('C6').ipos.copy()
    def com_speed():
        orientation=Rotation.from_quat(np.roll(p[12:16],-1))
        return u[10]+orientation.apply(np.cross(u[11:14],local_com))[2]
    underside=neck=vertical_pairs=0.
    floor_tail=wall_tail=recorded=wall_air=0;trend=[]
    verify_index=np.flatnonzero(s['h']=='verify_grip')[-1]
    earliest='';max_angle=0.;peak_bend=0.
    for t in range(len(index)-1):
        i=index[t];h=s['h'][i]
        if t==in_time:v0=com_speed()
        if t==out_time:v1=com_speed()
        xy[:3]=xyz[t]-p[:3]
        mj.mju_subQuat(vec,q[t],p[3:7])
        mj.mju_rotVecQuat(xy[3:],vec,p[3:7])
        vel[:3]=v[t,:3]-u[:3]
        mj.mju_rotVecQuat(vec,u[3:6],p[3:7])
        vel[3:]=v[t,3:]-vec
        wrench=K[i]@xy+D[i]@vel+ff[t]
        inp[:3]=wrench[:3]
        mj.mju_negQuat(iv,p[3:7])
        mj.mju_rotVecQuat(inp[3:6],wrench[3:],iv)
        d.ctrl[:]=gap[t+1]
        mj.mj_step(m,d)
        floor=ledgeL=ledgeR=0.;rim=False
        up=[0.,0.]
        for j in range(d.ncon):
            ct=d.contact[j]
            kind=by[(ct.geom1,ct.geom2)]
            penetration=max(penetration,-ct.dist*1000)
            if kind=='ground':
                floor=1
                continue
            if kind=='in_wall':in_wall+=1;rim=True
            elif kind=='out_wall':out_wall+=1;rim=True
            else:
                mj.mj_contactForce(m,d,j,cn)
                contact_peak=max(contact_peak,cn[0])
                j1,j2=ct.geom1,ct.geom2
                # Contact wrench is expressed in an orthonormal contact
                # frame (normal first), acting on geom2 in that direction.
                zforce=ct.frame[2]*cn[0]+ct.frame[5]*cn[1]+ct.frame[8]*cn[2]
                if valid[i]:
                    force=zforce if j1 in hooks else -zforce
                    if kind=='stem':neck+=force
                    elif kind in ('L','R'):underside+=force
                if j1 in hooks:up[hooks[j1]]+=zforce
                else:up[hooks[j2]]-=zforce
                if kind=='L':ledgeL+=cn[0]
                elif kind=='R':ledgeR+=cn[0]
                elif kind=='stem':
                    touch+=1
                    if not earliest:earliest=h
                else:other.add(kind)
        support_peak=max(support_peak,ledgeL,ledgeR)
        if t>=len(index)-1-10*r.sub:
            recorded+=1;floor_tail+=int(floor);wall_tail+=int(rim)
        peak_side=max(peak_side,*up)
        if lift_started is None and p[11]>.0405 and not floor:lift_started=t+1
        if valid[i]:
            min_left=min(min_left,up[0]);min_right=min(min_right,up[1]);z_sum+=sum(up)
            flown+=1
            vertical_pairs+=int(min(up)>.01)
            ground_air+=int(floor);wall_air+=int(rim)
            both+=int(ledgeL>.01 and ledgeR>.01)
            min_each=min(min_each,ledgeL,ledgeR)
        if (t+1)%r.sub==0:
            check(not any(d.warning.number)and np.isfinite(p).all(),'unstable',t)
            dz=1000*p[11]-40.
            yaw,angle=rpy(p[12:16])
            dist=math.hypot(*(1000*p[9:11]-c0[:2]))
            if i+1<closing[0]:initial_drift=max(initial_drift,dist)
            if i+1==last_close:pick_slide=dist
            if valid[i]:
                # Lower bound on PB1 bottom height above pocket lip, using a
                # bounding disk at the outer corner of the tray.
                low=dz-3.-math.hypot(55.5,54.)*abs(math.sin(angle))
                min_air=min(min_air,low)
                max_angle=max(max_angle,angle)
            peak_bend=max(peak_bend,np.linalg.norm(p[:3]-xyz[t+1])*1000.)
            # Pose belongs to sample i+1, contact forces to preceding substep.
            mark=s['h'][i+1]
            if r.study in ('nominal','local','low_mu','open') and name in ('T1','R350') and label==C6:
                trend.append(dict(path=name,study=r.study,phase=mark,relative_ms=int((i+1-verify_index)*10),
                       nominal_z_mm=num(zref[i+1]-40.),tool_z_mm=num(p[2]*1000.-40.),
                       box_z_mm=num(dz),base_touch=int(floor),rim_touch=int(rim),
                       finger_L_N=num(up[0]),finger_R_N=num(up[1])))
            if i+2==len(zref) or s['h'][i+2]!=mark:
                if mark=='verify_grip':
                    ground_at_grip=int(floor);gap_at_grip=dz;before_lift=t+1
                if mark=='depart':
                    ground=int(floor);settle=math.hypot(*(p[9:11]*1000.-s['drop'][:2]))
                events.append(dict(path=name,load=label,study=r.study,phase=mark,time_s=num((s['first']+i+1)*DT),
                      nominal_tcp_z_mm=num(zref[i+1]),actual_support_z_mm=num(p[2]*1000.),
                      opening_mm=num(1000.*max(p[7:9])),handle_x_mm=num(p[9]*1000.),handle_y_mm=num(p[10]*1000.),
                      handle_z_mm=num(dz+40.),handle_yaw_deg=num(math.degrees(yaw)),tilt_deg=num(math.degrees(angle)),
                      on_floor=int(floor),L_N=num(ledgeL),R_N=num(ledgeR),L_z_N=num(up[0]),R_z_N=num(up[1])))
    check(len(events)>=10 and flown>0 and events[-1]['phase']=='depart' and gap_at_grip> -5.,'coverage')
    if export is not None:export(s,d,m)
    finish=clearance(d,s['drop'])
    lifted=''if lift_started is None else num((lift_started-before_lift)*m.opt.timestep*1000.)
    mass=B['loads'][label]['kg']
    check(flown==out_time-in_time,'flight counter')
    err=abs(z_sum/flown-mass*((v1-v0)/(flown*m.opt.timestep)+G))if not (ground_air or wall_air)else None
    if err is not None:check(err<.005,'vertical balance',err)
    check(recorded==10*r.sub,'tail')
    seated=ground and finish['planar_margin_mm']!=''and finish['planar_margin_mm']>0. and abs(finish['drop_z_mm'])<.05
    return dict(**info,steps=len(index)-1,step_ms=num(1000*m.opt.timestep),omega_dt=num(rate),
              initial_shift_mm=num(initial_drift),shift_at_close_mm=num(pick_slide),stem_contact=int(touch>0),
              first_stem_phase=earliest,other_tool_contact='|'.join(sorted(other)),source_wall_contact=int(in_wall>0),
              destination_wall_contact=int(out_wall>0),verify_floor=ground_at_grip,verify_lift_mm=num(gap_at_grip),
              first_0p5mm_after_verify_ms=lifted,mean_flight_force_N=num(z_sum/flown),min_L_z_N=num(min_left),
              min_R_z_N=num(min_right),peak_finger_z_N=num(peak_side),
              momentum_error_N=''if err is None else num(err),flight_steps=flown,flight_on_plane=ground_air,
              two_fingers_z_steps=int(vertical_pairs),two_flats_steps=both,min_either_ledge_N=num(min_each),
              mean_flat_z_N=num(underside/flown),mean_stem_z_N=num(neck/flown),mean_other_z_N=num((z_sum-underside-neck)/flown),
              min_flight_over_rim_mm=num(min_air),max_tilt_in_flight_deg=num(math.degrees(max_angle)),
              peak_ledge_N=num(support_peak),peak_tool_point_N=num(contact_peak),max_contact_depth_mm=num(penetration),
              support_deviation_mm=num(peak_bend),final_on_plane=ground,seat_offset_mm=num(settle),
              floor_last100_fraction=num(floor_tail/recorded),rim_last100_fraction=num(wall_tail/recorded),
              **finish,inside_destination_at_end=int(bool(seated))),events,trend

def trials():
    from itertools import product
    for name,label in [('T1',C6),('R350',C6),('corrected',C6),('pair',C6),('studio',C6),('R350',EDGE)]:
        yield name,label,Setup()
        yield name,label,Setup('local',reference='local')
        if name not in ('T1','R350') or label!=C6:continue
        for r in [Setup('open',opened=True),Setup('refine_dt',sub=80),Setup('refine_arc',facets=16),
             Setup('box',facets=0),Setup('dry_floor',floor_mu=.60),Setup('slick_floor',floor_mu=.05),
             Setup('low_mu',jaw_mu=.02),Setup('low_mu_refine',jaw_mu=.02,sub=80),
             Setup('higher_mu',jaw_mu=.25),Setup('low_limit',limit_N=.2),
             Setup('high_mass',mass_kg=2.),Setup('low_damping',damping=.4)]:
            yield name,label,r
        for i,(x,y,a) in enumerate(product((-.36,.36),(-.36,.36),(-.4,.4))):
            yield name,label,Setup('corner'+str(i+1),dx_mm=x,dy_mm=y,yaw_deg=a)

def check_profile():
    contour=json.loads((OUT/'Grip/Sections.json').read_bytes())['sections'][0]['traces']
    arc=np.asarray(contour['T12'][0])
    pts=arc[(arc[:,0]>=-7.45)&(arc[:,0]<=-6.85)&(arc[:,1]>=-1.)&(arc[:,1]<=-.4)]
    check(len(pts)>40 and peak(np.linalg.norm(pts-[-6.85,-.4],axis=1)-.6)<.00001,'hook profile')
    check([-6.25,0.]in contour['PB3'][0] and [-6.7,.45]in contour['PB3'][0],'bevel')

def main():
    import argparse
    verify();check_profile()
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--resume',action='store_true',help='Reuse complete local cases when sources match exactly')
    args=ap.parse_args()
    files=[*sorted((ROOT/'engineering').glob('final_*.py')),*sorted((OUT/'Structure/Maps').glob('*.json')),
           ROOT/'a350/seating.py',OUT/'Grip/Sections.json',IN/'Bodies.json',IN/'Partitions.json']
    h=hashlib.sha256(''.join(filehash(p)for p in files).encode()).hexdigest()
    cache=ROOT/'build/Final/Transfer'
    cache.mkdir(exist_ok=True,parents=True)
    summary=[];samples=[];transient=[];diagnostics=[]
    for name,label,r in trials():
        p=cache/(name+'_'+label+'_'+r.study+'.json')
        if args.resume and p.is_file()and (memo:=json.loads(p.read_bytes()))['hash']==h:
            a,b,c=memo['output']
        else:
            a,b,c=run(name,label,r)
            p.write_text(json.dumps(dict(hash=h,output=[a,b,c]),ensure_ascii=True,allow_nan=False,default=number),encoding='ascii')
        if r.study=='nominal':diagnostics.append(dict(path=name,load=label,**source(name,label)['checks']))
        summary.append(a);samples.extend(b);transient.extend(c)
        print(name,label,r.study,a['inside_destination_at_end'],a['planar_margin_mm'],a['drop_z_mm'],a['two_fingers_z_steps'],a['flight_steps'],flush=True)
    nominal=[t for t in summary if t['study']=='nominal']
    controls=[t for t in summary if t['opened']]
    check(len(nominal)==6 and len(controls)==2 and all(not r['inside_destination_at_end']and
          not r['two_fingers_z_steps']and r['flight_on_plane']==r['flight_steps']for r in controls),'negative controls')
    convergence=[]
    for name in ('T1','R350'):
        trial={r['study']:r for r in summary if r['path']==name and r['load']==C6}
        for ref,tag in [('nominal','refine_dt'),('nominal','refine_arc'),('nominal','box'),('low_mu','low_mu_refine')]:
            a=trial[ref];b=trial[tag]
            same=a['inside_destination_at_end']==b['inside_destination_at_end']
            err={}
            for k in ['shift_at_close_mm','first_0p5mm_after_verify_ms','planar_margin_mm','peak_finger_z_N','drop_tilt_deg']:
                err['delta_'+k]=num(abs(a[k]-b[k]))if ''not in (a[k],b[k])else ''
            convergence.append(dict(path=name,baseline=ref,comparison=tag,same_final_plane_and_gap=int(same),**err))
    table('Grip/Transfer.csv',summary);table('Grip/Stages.csv',samples)
    table('Grip/TransferSeries.csv',transient);table('Grip/TransferChecks.csv',convergence)
    report=dict(trials=len(summary),steps=sum(r['steps']for r in summary),stages=len(samples),samples_10ms=len(transient),
          nominal=len(nominal),nominal_on_floor_at_verify=sum(r['verify_floor']for r in nominal),
          nominal_ended_in_pocket=sum(r['inside_destination_at_end']for r in nominal),
          nominal_both_support=sum(r['two_fingers_z_steps']==r['flight_steps']for r in nominal),
          negative=len(controls),closed_trials=len(summary)-len(controls),
          closed_with_rim=sum(bool(r['source_wall_contact']or r['destination_wall_contact'])for r in summary if not r['opened']),
          closed_plane_and_gap=sum(r['inside_destination_at_end']for r in summary if not r['opened']),
          force_checks=sum(r['momentum_error_N']!=''for r in summary),
          max_momentum_error_N=max(r['momentum_error_N']for r in summary if r['momentum_error_N']!=''),
          control_residuals=diagnostics,gravitational_acceleration=G,
          sources={p.relative_to(ROOT).as_posix():filehash(p)for p in
                   [ROOT/'firmware/robot.c',ROOT/'firmware/Recipe.csv',ROOT/'a350/seating.py',OUT/'Grip/Sections.json']},
          method='No reset of the free payload, two fingers or floating support. Positional and rotational stiffness from six Drive plate maps without the prescribed payload. C6 acts only by contact. Vertical force integrated over contiguous nominal TCP z >=47 mm during transport and compared to free C6 momentum when unsupported by floor or rim. Both means vertical component >0.01 N on each whole finger at every such step. First lift threshold: PB3 datum 0.5 mm above initial height and no PB1 floor contact. The endpoint criterion uses bottom contact at final observation, positive planar margin and PB3 z within 0.05 mm. Report rim contacts and tilt separately.',
          assumptions='Rigid support inertia and 70 percent modal damping are hypotheses. Each moving jaw limited to 3 N in reference runs, 25 g. The center section chamfer is extruded and R0.6 fillet modeled by 8 chords per side, compared to 16 chords and a box. Straight pocket walls. A common ground plane persists if a part falls. No proof of local pressure, locking, edge life, friction, load sensors or exact release. Virtual jaw commands and timing are not a pneumatic model. Local = ideal removal of unloaded approach and release bias with a smooth interpolation. No executable correction.')
    data('Grip/Transfer.json',report)
    print('complete',len(summary),report['steps'],report['closed_plane_and_gap'],report['closed_with_rim'])

if __name__=='__main__':main()
