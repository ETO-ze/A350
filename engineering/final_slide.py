"""Contact sensitivity at closure with movable C6, a WB1 pocket and a
spring-supported T1. Hypothetical jaw force, impedance and friction. The
gripper is kept 1 mm below its lifting face. No pickup or transport here.
"""
from .final_model import *
from .final_flex import saved,meshdata,PLATES
from .final_contacts import model,Trial,box
from a350.seating import screen
from a350.kinematics import rz
from dataclasses import dataclass,asdict
from itertools import product
from scipy.interpolate import PchipInterpolator
from .final_coupling import map_pose,workloads

@dataclass(frozen=True)
class Setting:
    family:str='centred'
    surface_mu:float=.25
    registration:bool=False
    dx_mm:float=0.
    dy_mm:float=0.
    yaw_deg:float=0.
    arm_mass_kg:float=1.
    stiffness_factor:float=1.
    limit_each_N:float=3.
    sub:int=80

def quat(R):
    return np.roll(Rotation.from_matrix(R).as_quat(),1)

def sample(name,label):
    s=path(name)
    close=np.flatnonzero((s['state']==1)&(s['events']=='close'))
    a,i=close[0]-1,close[-1]
    F=rz(-s['yaw_deg'][i])[:3,:3]
    with np.load(saved(name,label))as f:
        check(str(f['partition'])==filehash(IN/'Partitions.json')and str(f['source'])==B['paths'][name]['sha256'],'stale')
        u,w=map_pose(f,s,name,label,'fine')
        R=f['R'][i];tcp=f['tcp'][i]
        c=[]
        for j,k in enumerate(PLATES):
            p=meshdata(k,'fine')
            e=R[j].T@F[:,0]
            q=np.r_[e,np.cross(tcp[j]-p['load_origin_mm'],e),np.zeros(6)]
            c.append(float(q@np.asarray(p['C'])@q))
    # Coordinate frame centered on the fixture in the world. The programmed
    # yaw and position correction, if applicable, remain on both participants.
    center=np.array(B['paths'][name]['pick']['T1'])-np.array(B['paths']['T1'if name!='R350'else name]['pick']['T1'])
    center[2]=40.
    gap=s['jaw_mm'][a:i+1]
    check(gap[0]==3 and gap[-1]==0 and max(np.diff(gap))<=0. and s['wrist_mm'][i,2]==303.,'trajectory')
    sl=slice(a,i+1)
    check(peak(np.ptp(s['wrist_mm'][sl],axis=0))==0. and np.ptp(s['yaw_deg'][sl])==0. and
          peak(np.ptp(u[sl],axis=0))<.001 and peak(np.ptp(w[sl],axis=0))<3e-6,'free offset not stationary')
    return dict(name=name,load=label,F=F,k=1/sum(c),nominal=center,u=u[i],w=w[i],command=gap)

def scene(info,r):
    tree=ET.fromstring(model(Trial(load=info['load'],step=r.sub,mu=.1)))
    tree.set('model','A350 T1 closure '+info['name'])
    world=tree.find('worldbody')
    tree.find('option').set('integrator','implicitfast')
    tree.find('default/geom').set('solref','.0015 1')
    seat=world.find("./body[@name='seat']")
    seat.remove(seat.find('joint'));seat.remove(seat.find('inertial'))
    mu=vector([r.surface_mu,.001,.0001])
    seat.find('geom').set('friction',mu)
    payload=world.find("./body[@name='C6']")
    payload.find("./geom[@name='PB1']").set('friction',mu)
    # The flat floor uses the existing rectangular envelope. Separate
    # collision masks restrict rounded PB1 sides to the four pocket walls.
    # WB1 has a 13 mm floor with a 3 mm high rim. The 3 mm wall corner
    # radii cannot reduce the planar envelope of the R6 carrier.
    for i in (0,1):
        for sgn in (-1,1):
            mid=[0.,0.,14.5];mid[i]=sgn*((57.,55.5)[i]+.5)
            half=[60.,60.,1.5];half[i]=.5
            box(seat,'pocket'+str(i)+str(sgn),mid,half,16,8,r.surface_mu)
    for n,size in enumerate([(49.5,54.,7.5),(55.5,48.,7.5)]):
        box(payload,'rim'+str(n),[0,0,-19.5],size,8,16,r.surface_mu)
    for signx,signy in product([-1,1],repeat=2):
        ET.SubElement(payload,'geom',name='corner'+str(signx)+str(signy),type='cylinder',size='.006 .0075',
            pos=vector([signx*.0495,signy*.048,-.0195]),contype='8',conaffinity='16',friction=mu)
    F=info['F'];X=F[:,0]
    T=F if r.registration else Rotation.from_rotvec(info['w']).as_matrix()@F
    center=info['nominal']-[0.,0.,1.]+(0 if r.registration else info['u'])
    base=ET.Element('body',name='support',pos=vector(center*.001),quat=vector(quat(T)),gravcomp='1')
    world.insert(0,base)
    ma=r.arm_mass_kg;stiff=1000*info['k']*r.stiffness_factor
    ET.SubElement(base,'inertial',pos='0 0 0',mass=str(ma),diaginertia=vector(np.full(3,.01*ma)))
    ET.SubElement(base,'joint',name='bend',type='slide',axis=vector(T.T@X),stiffness=str(stiff),
                  damping=str(1.4*math.sqrt(stiff*(ma+.05))))
    drive=ET.SubElement(tree,'actuator')
    for key,side in [('L',-1),('R',1)]:
        hook=world.find("./body[@name='hook-"+key+"']")
        world.remove(hook);base.append(hook)
        for j in hook.findall('joint'):hook.remove(j)
        hook.find('inertial').set('mass','0.025')
        hook.find('inertial').set('diaginertia','.000008 .000008 .000008')
        ET.SubElement(hook,'joint',name=key,type='slide',axis=vector([side,0.,0.]),
                range='0 .0032',limited='true',solreflimit='.001 1')
        ET.SubElement(drive,'position',joint=key,kp='60000',kv='65',forcelimited='true',
                      forcerange=vector([-r.limit_each_N,r.limit_each_N]))
    ET.SubElement(ET.SubElement(tree,'equality'),'joint',name='parallel',joint1='L',joint2='R',
                   polycoef='0 1 0 0 0',solref='.0008 1',solimp='.995 .999 .0001')
    ET.indent(tree)
    return ET.tostring(tree,encoding='unicode')+'\n'

def case(info,r):
    xml=scene(info,r)
    m=mj.MjModel.from_xml_string(xml);d=mj.MjData(m)
    check(m.nv==9 and m.nq==10 and m.joint('free').qposadr[0]==3,'joint order')
    c0=info['nominal']+info['F']@np.array([r.dx_mm,r.dy_mm,0.])
    R=info['F']@rz(r.yaw_deg)[:3,:3]
    yaw=math.degrees(math.atan2(R[1,0],R[0,0]))
    initial=screen('WB1',(float(c0[0]),float(c0[1]),yaw))
    check(initial['minimum_mm']>0,'initial boundary',initial)
    d.qpos[1:3]=.003;d.qpos[3:6]=c0*.001;d.qpos[6:10]=quat(R)
    n=len(info['command'])-1;dt=m.opt.timestep
    span=PchipInterpolator(np.arange(n+1),info['command'])(np.arange(1,r.sub*n+1)/r.sub)
    controls=np.r_[np.full(5*r.sub,3.),span,np.zeros(10*r.sub)]*.001
    stem=m.geom('stem').id
    wall={m.geom(i).id for i in range(m.ngeom)if m.geom(i).name.startswith('pocket')}
    fingers={m.geom(i).id for i in range(m.ngeom)if m.geom(i).name.startswith(('ledge','root','wall','toe'))}
    touched=False;side=False;first=None;maxdepth=0.;other=set()
    asymmetry=peak_shift=peak_arm=0.
    close=(n+5)*r.sub-1
    handoff={}
    def log():
        x=(d.qpos[3:6]*1000.-c0)@info['F']
        turn=R.T@Rotation.from_quat(np.roll(d.qpos[6:10],-1)).as_matrix()
        return dict(shift_mm=num(x[0]),yaw_change_deg=num(math.degrees(math.atan2(turn[1,0],turn[0,0]))),slide_xy_mm=num(np.linalg.norm(x[:2])),bend_mm=num(1000*d.qpos[0]),
                 open_error_mm=num(1000*max(d.qpos[1:3])),running_force_N=num(peak(d.actuator_force)))
    for t,a in enumerate(controls):
        d.ctrl[:]=a
        mj.mj_step(m,d)
        for j in range(d.ncon):
            c=d.contact[j]
            ids={c.geom1,c.geom2}
            if ids&wall:side=True
            if ids&fingers:
                if stem in ids:
                    touched=True
                    if first is None:first=t
                else:other.add(m.geom(c.geom1).name+'-'+m.geom(c.geom2).name)
                maxdepth=max(maxdepth,-c.dist*1000)
        peak_shift=max(peak_shift,abs(d.qpos[3]*1000-c0[0]))
        peak_arm=max(peak_arm,abs(d.qpos[0]*1000))
        asymmetry=max(asymmetry,abs(d.qpos[1]-d.qpos[2])*1000.)
        if t==close:handoff=log()
    check(not any(d.warning.number)and np.isfinite(d.qpos).all(),'contact simulation')
    settled=log()
    return dict(path=info['name'],load=info['load'],**asdict(r),steps=len(controls),closure_ms=n*10,
          K_N_per_mm=num(info['k']*r.stiffness_factor),initial_margin_mm=initial['minimum_mm'],
          stem_contact=int(touched),other='|'.join(sorted(other)),rim_contact=int(side),finger_depth_mm=num(maxdepth),
          onset_before_end_ms=''if first is None else num((close-first)*dt*1000),
          peak_world_x_shift_mm=num(peak_shift),support_peak_mm=num(peak_arm),asymmetric_mm=num(asymmetry),
          **{'close_'+k:v for k,v in handoff.items()},**{'settled_'+k:v for k,v in settled.items()})

def experiments(details):
    yield Setting()
    yield Setting('local',registration=True)
    if not details:return
    for mu,sub in product((.05,.1,.25,.4,.6),(40,80,160)):
        if (mu,sub)==(.25,80):continue
        yield Setting('friction'if sub==80 else 'step',surface_mu=mu,sub=sub)
    for mass in (.25,2.):
        yield Setting('mass',arm_mass_kg=mass)
    for k in (.5,2.):
        yield Setting('stiffness',stiffness_factor=k)
    for force in (.2,.5,8.):
        yield Setting('drive',limit_each_N=force)
    for x,y,a,cal,mu in product((-.36,.36),(-.36,.36),(-.4,.4),(False,True),(.05,.25,.6)):
        yield Setting('corner',dx_mm=x,dy_mm=y,yaw_deg=a,registration=cal,surface_mu=mu)

def main():
    verify()
    records=[];result=[]
    for name,load in workloads():
        if name=='T2':continue
        details=name in ('T1','R350') and load==C6
        info=sample(name,load)
        line=[case(info,r)for r in experiments(details)]
        records.extend(line)
        check(line[0]['stem_contact'] and all(not t['stem_contact']and not t['other'] for t in line if t['registration']),'control')
        entry=dict(path=name,load=load,trials=len(line),K_N_per_mm=num(info['k']),dx_free_mm=num(info['F'][:,0]@info['u']),
                   slide_mm=line[0]['close_slide_xy_mm'],bend_mm=line[0]['close_bend_mm'])
        if details:
            groups={(z['surface_mu'],z['sub']):z for z in line if z['family']in ('centred','friction','step')}
            check(len(groups)==15,'refinement')
            err=[max(abs(t['close_slide_xy_mm']-groups[mu,160]['close_slide_xy_mm']) for (mu,n),t in groups.items()if n==h)for h in (40,80)]
            corners=[t for t in line if t['family']=='corner'and not t['registration']]
            entry.update(sampled_slide_range_mm=[func(t['close_slide_xy_mm'] for (mu,n),t in groups.items()if n==80)for func in (min,max)],
                max_delta_vs_62_5us_mm=[num(e)for e in err],uncalibrated_corners=len(corners),
                corners_stem=sum(t['stem_contact']for t in corners),corner_peak_slide_mm=max(t['close_slide_xy_mm']for t in corners),
                worst_residual_open_mm=max(t['close_open_error_mm']for t in line))
        result.append(entry)
        print(name,load,len(line),entry.get('sampled_slide_range_mm'),entry.get('max_delta_vs_62_5us_mm'))
    report=dict(trials=len(records),steps=sum(t['steps']for t in records),mujoco=mj.__version__,
        stem=sum(t['stem_contact']for t in records),local_controls=sum(t['registration'] for t in records),
        local_touches=sum(t['stem_contact']for t in records if t['registration']),rim=sum(t['rim_contact']for t in records),
        other=sum(bool(t['other']) for t in records),summary=result,
        anchors={k:filehash(OUT/k)for k in ('Inputs/Bodies.json','Inputs/Partitions.json','Structure/Systems.csv','Grip/SolidSummary.csv')},
        scope='WB1 closure only. Four straight rim walls, rounded PB1 sides, flat floor, box hook features. Closure-end gravity pose held fixed (<0.001 mm/component variation over stroke). Free C6. Hypothetical common horizontal support spring from six fine-mesh plates, 70% damping ratio, per jaw mass 25 g and gains 60 kN/m and 65 N s/m. Jaw contact coefficient 0.10. Floor coefficients screened, not measured. Artificial 50 ms initial and 100 ms end dwell. Primary values at end of commanded stroke before extra dwell. Step differences compare 250 and 125 us against 62.5 us. No certification of jam, force, lift or retention.')
    table('Grip/Slide.csv',records)
    data('Grip/Slide.json',report)
    print(report['trials'],report['steps'],report['rim'],report['other'])

if __name__=='__main__':main()
