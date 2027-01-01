"""Free C6 payload on T12 ledges. No weld, follower or motion applied to C6.

Production hook contact and radiused/channel transitions require physical
validation. This solver isolates capture and transport on simplified local
bearing surfaces. It cannot certify a manufactured part or a nest.
"""
from .final_model import *
from .final_inverse import CACHE
from dataclasses import dataclass
import sys

def envelope(item):
    return np.array(next(z['box_mm']for z in B['envelopes']if z['id']==item))

def features():
    # Derived dimensions, referenced to the T1 TCP in the down-facing tool.
    hook=envelope('hook-R')
    plate=envelope('P01')
    cap=envelope('P02')
    cover=envelope('PB2L')
    check(peak(hook-np.array([[4.95,234.8,-5],[13.45,268,5]]))<1e-7,'T12')
    check(peak(cap-np.array([[-6.7,-13,-7.4],[6.7,13,5]]))<1e-7,'PB3')
    check(peak(plate-np.array([[-55.5,-54,-27],[55.5,54,-12]]))<1e-7,'PB1')
    check(cover[1,2]==-7.4,'PB2L')
    return dict(inner=hook[0,0],outer=hook[1,0],wall=7.45,bearing_half_width=hook[1,2],
                crown=cap[1,0],flat=cap[1,0]-.45,stem=4.3,web=8.,bridge=cover[1,2],
                lift_plane=B['paths']['pair']['pick']['T1'][2],floor=plate[0,2])

@dataclass(frozen=True)
class Trial:
    label:str='nominal'
    load:str=C6
    mu:float=.25
    dx:float=0.
    dy:float=0.
    yaw:float=0.
    step:int=20
    # Negative control: never close the fingers.
    opened:bool=False
    # Add outward displacement per jaw, modelling error in closed opening.
    gap:float=0.
    prescribed_kg:float=200.
    moving_frame:bool=True

def box(parent,name,mid,half,ct,cf,mu):
    check(min(half)>0,name)
    return ET.SubElement(parent,'geom',type='box',name=name,
        pos=vector(np.array(mid)*.001),size=vector(np.array(half)*.001),contype=str(ct),conaffinity=str(cf),
        friction=vector([mu,.001,.0001]))

def model(c):
    f=features()
    root=ET.Element('mujoco',model='A350 C6 capture '+c.label)
    ET.SubElement(root,'compiler',angle='radian',inertiafromgeom='false')
    ET.SubElement(root,'option',timestep=str(DT/c.step),gravity=vector([0,0,-G]),integrator='Euler',
                  solver='Newton',cone='elliptic',jacobian='dense',iterations='50',
                  tolerance='1e-10',impratio='20')
    default=ET.SubElement(root,'default')
    ET.SubElement(default,'geom',solref='.0015 1',solimp='.96 .995 .0001',condim='3',margin='0')
    w=ET.SubElement(root,'worldbody')

    for k,sgn in [('L',-1),('R',1)]:
        a=ET.SubElement(w,'body',name='hook-'+k,gravcomp='1')
        ET.SubElement(a,'inertial',pos='0 0 0',mass=str(c.prescribed_kg),
                      diaginertia=vector([c.prescribed_kg*.01]*3))
        for j,axis in enumerate(np.eye(3)):
            ET.SubElement(a,'joint',type='slide',name=k+'xyz'[j],axis=vector(axis))
        ET.SubElement(a,'joint',type='hinge',name=k+'roll',axis='0 0 1')
        x=f['inner'];h=f['wall'];o=f['outer'];y=f['bearing_half_width']
        # Exact flat ledge extends from 4.95 to 6.85 mm. The concave R0.6
        # transition is kept out of the nominal load-bearing patch.
        box(a,'ledge'+k,[sgn*(x+6.85)/2,0,-1.5],[(6.85-x)/2,y,1.5],1,2,c.mu)
        box(a,'toe'+k,[sgn*(5.95+o-1)/2,0,-3.5],[(o-1-5.95)/2,y,.5],1,2,c.mu)
        box(a,'wall'+k,[sgn*(h+o)/2,0,13.1],[(o-h)/2,y,16.1],1,2,c.mu)
        box(a,'root'+k,[sgn*(6.85+h)/2,0,-1.5],[(h-6.85)/2,y,1.5],1,2,c.mu)
    p=body(w,'C6',[0,0,0],[B['loads'][c.load]])
    ET.SubElement(p,'freejoint',name='free')
    # PB3 flats. The two corner chamfers are bounded by the step between
    # the effective 6.25 mm flat and the outside 6.70 mm envelope.
    box(p,'flat',[0,0,.225],[f['flat'],13,.225],2,1,c.mu)
    box(p,'crown',[0,0,2.725],[f['crown'],13,2.275],2,1,c.mu)
    box(p,'stem',[0,0,-3.7],[f['stem'],8,3.7],2,1,c.mu)
    for y,k in [(-10.5,'N'),(10.5,'P')]:
        box(p,'end'+k,[0,y,-3.7],[f['crown'],2.5,3.7],2,1,c.mu)
    box(p,'PB2L',[0,0,-9.7],[55.5,13,2.3],2,1,c.mu)
    box(p,'PB1',[0,0,-19.5],[55.5,54,7.5],2,5,c.mu)
    ET.SubElement(p,'site',name='handle',pos='0 0 0',size='.0004')
    table_body=ET.SubElement(w,'body',name='seat',gravcomp='1')
    ET.SubElement(table_body,'inertial',pos='0 0 0',mass='500',diaginertia='40 40 40')
    ET.SubElement(table_body,'joint',name='seat_z',type='slide',axis='0 0 1')
    box(table_body,'floor',[0,0,f['lift_plane']+f['floor']-10],[750,750,10],4,2,.4)
    ET.indent(root)
    return ET.tostring(root,encoding='unicode')+'\n'

def frames(s,c):
    first=int(np.flatnonzero((s['events']=='capture')&(s['state']==1))[0])-3
    end=int(np.flatnonzero((s['events']=='depart')&(s['state']==1))[-1])
    check(set(s['state'][first:end+1])=={1,3},s['name'],'T1 phases only')
    dt=DT/c.step
    # Smooth piecewise cubic interpolation of true TCP, orientation and
    # jaw command, between adjacent 100 Hz trajectory samples.
    from scipy.interpolate import CubicHermiteSpline
    z=np.column_stack((s['wrist_mm']-[0,0,B['tcp_mm']['T1']],-np.deg2rad(s['yaw_deg']),s['jaw_mm']))
    interp=CubicHermiteSpline(np.arange(s['n']),z,diff(z,1.))
    x=np.arange(first*c.step,end*c.step+1)/c.step
    ref=interp(x)
    a=ref[:,3]
    jaws=np.tile(ref[:,:4],[1,2])
    gap=np.full(len(x),3.)if c.opened else ref[:,4]+c.gap
    shift=gap[:,None]*np.column_stack((np.cos(a),np.sin(a)))
    jaws[:,:2]-=shift;jaws[:,4:6]+=shift
    jaws[:,[0,1,2,4,5,6]]*=.001
    vel=np.diff(jaws,axis=0)/dt
    return first,end,ref,jaws,vel

def rpy(quat):
    w,x,y,z=quat
    yaw=math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
    tilt=2*math.asin(min(1.,math.hypot(x,y)))
    return yaw,tilt

def init(m,d,ref,c):
    th=ref[0,3]
    dx=c.dx*math.cos(th)-c.dy*math.sin(th)
    dy=c.dx*math.sin(th)+c.dy*math.cos(th)
    a=th+math.radians(c.yaw)
    d.qpos[8:11]=(ref[0,0]+dx,ref[0,1]+dy,features()['lift_plane'])
    d.qpos[8:11]*=.001
    d.qpos[11:15]=[math.cos(a/2),0,0,math.sin(a/2)]

def run(s,c):
    from a350.seating import screen
    text=model(c)
    m=mj.MjModel.from_xml_string(text)
    d=mj.MjData(m)
    check(m.nv==15 and m.nq==16 and m.neq==0 and m.nu==0 and m.body('C6').mass[0]==B['loads'][c.load]['kg'],'free body')
    a,z,r,j,v=frames(s,c)
    init(m,d,r,c)
    # Moving frame translates without rotation. The inertial force is
    # applied at the composite centre of mass. No rotation of this frame.
    # The floor has zero relative speed while seated. On crossing the plane
    # in a failed trial, subsequent lateral slide cannot model a real nest.
    offset=np.zeros_like(r[:,:3])
    if c.moving_frame:
        offset[:]=r[:,:3]
        d.qpos[8:11]-=offset[0]*.001
        for col in (0,4):j[:,col:col+3]-=offset*.001
        v=np.diff(j,axis=0)/m.opt.timestep
        linear=np.diff(offset,axis=0)*.001/m.opt.timestep
        inertial=-m.body('C6').mass[0]*np.diff(linear,axis=0,prepend=linear[:1])/m.opt.timestep
        body_id=m.body('C6').id
    names=[m.geom(i).name for i in range(m.ngeom)]
    sides={names.index('ledge'+k):i for i,k in enumerate(('L','R'))}
    floor=names.index('floor')
    plate=names.index('PB1')
    crown=names.index('flat')
    impulse=np.zeros(6)
    min_left=min_right=1e9;max_force=0.;max_depth=0.;max_tracking=0.
    loaded=0;both=0;off=0;peakoff=0;peakxy=peakdz=peakrot=peaktilt=0.
    minimum_sum=1e9;force=[]
    forbidden=set()
    lastleft=lastright=0.
    # Contact stays engaged while the tray clears both supports by 2 mm.
    valid=(r[:,2]>42)&np.r_[np.repeat(s['state'][a:z]==3,c.step),False]
    supported=0;first_hold=None;final_hold=None
    sampled=[]
    # With semi-implicit Euler the prescribed end-of-step velocity is
    # (x[t+1]-x[t])/h. Apply the corresponding accelerations to the
    # high-inertia carriers so contact sees the same acceleration in the
    # translating and fixed frames. The C6 free joint is never prescribed.
    massvec=np.array([c.prescribed_kg]*3+[c.prescribed_kg*.01])
    imposed=np.diff(v,axis=0,prepend=v[:1])/m.opt.timestep*np.tile(massvec,2)
    for t in range(len(v)):
        d.qpos[:8]=j[t];d.qvel[:8]=v[max(0,t-1)]
        d.qfrc_applied[:8]=imposed[t]
        if c.moving_frame:
            d.xfrc_applied[body_id,:3]=inertial[t]
            d.qpos[15]=-offset[t,2]*.001
            d.qvel[14]=-linear[max(t-1,0),2]
            d.qfrc_applied[14]=-500.*(linear[t,2]-linear[max(0,t-1),2])/m.opt.timestep
        else:
            d.qpos[15]=0.;d.qvel[14]=0.
        mj.mj_step(m,d)
        if t%100==0:check(not any(d.warning.number)and np.isfinite(d.qpos).all(),'contact integration',s['name'],t)
        if t%c.step==0:max_tracking=max(max_tracking,peak((d.qpos[:8]-j[t+1])[[0,1,2,4,5,6]])*1000)
        l=0.;h=0.;ground=False
        # Constraint forces refer to the beginning of the integrated step.
        for u in range(d.ncon):
            p=d.contact[u];g1,g2=p.geom1,p.geom2
            max_depth=max(max_depth,-p.dist*1000)
            if floor in (g1,g2) and plate in (g1,g2):
                ground=True;continue
            if crown in (g1,g2)and(g1 in sides or g2 in sides):
                mj.mj_contactForce(m,d,u,impulse)
                if sides[g1 if g1 in sides else g2]==0:l+=impulse[0]
                else:h+=impulse[0]
            else:forbidden.add(names[g1]+'-'+names[g2])
        if l>.01 or h>.01:
            if first_hold is None:first_hold=t
            final_hold=t
        max_force=max(max_force,l,h)
        if valid[t]:
            loaded+=1;supported+=int(ground)
            min_left=min(l,min_left);min_right=min(h,min_right)
            minimum_sum=min(minimum_sum,l+h);force.append([l,h])
            if l>.01 and h>.01:both+=1;off=0
            else:off+=1;peakoff=max(peakoff,off)
        if (t+1)%c.step==0:
            xx,yy,zz,th,_=r[t+1];px,py,pz=d.qpos[8:11]*1000
            px+=offset[t+1,0];py+=offset[t+1,1];pz+=offset[t+1,2]
            yaw,tilt=rpy(d.qpos[11:15])
            ex,ey=px-xx,py-yy
            ex,ey=ex*math.cos(th)+ey*math.sin(th),ey*math.cos(th)-ex*math.sin(th)
            slip=math.hypot(ex-c.dx,ey-c.dy)
            if valid[t]:
                peakxy=max(peakxy,slip);peakdz=max(peakdz,abs(pz-zz))
                peakrot=max(peakrot,abs(math.degrees(yaw-th)-c.yaw));peaktilt=max(peaktilt,math.degrees(tilt))
            if (t+1)%(10*c.step)==0:
                sampled.append(dict(t_s=num((a+(t+1)/c.step)*DT),cmd_z_mm=num(zz),payload_z_mm=num(pz),
                    drift_mm=num(slip),tilt_deg=num(math.degrees(tilt)),L_N=num(l),R_N=num(h),on_plane=int(ground)))
        lastleft,lastright=l,h
    check(loaded>0,'no transit',s['name'])
    x0,y0,z0=B['paths']['pair']['drop']['T1']
    pose=(float(px-x0),float(py-y0),math.degrees(yaw))
    seat=screen('WB1',pose) if abs(pose[2])<=5 else dict(status='yaw_out_of_domain',minimum_mm='')
    avg=np.array(force[:len(force)//c.step*c.step]).reshape(-1,c.step,2).mean(axis=1)
    retained=both==loaded and peakdz<.1 and peakxy<.1 and peakrot<.1 and not forbidden and supported==0
    release=ground and abs(pz-z0)<.05 and max(lastleft,lastright)<.01
    deliver=retained and release and seat['status']=='clear'
    return dict(path=s['name'],scenario=c.label,frame='TCP-XYZ'if c.moving_frame else'world',load=c.load,initial_dx_mm=c.dx,initial_dy_mm=c.dy,
             initial_yaw_deg=c.yaw,opening_error_mm=c.gap,commanded_open=c.opened,friction=c.mu,h_ms=1000*m.opt.timestep,steps=len(v),in_flight=loaded,
             dual_contact_fraction=num(both/loaded),longest_single_or_off_ms=num(1000*m.opt.timestep*peakoff),
             floor_in_flight=supported,L_min_N=num(min_left),R_min_N=num(min_right),one_peak_N=num(max_force),
             combined_min_N=num(minimum_sum),tick_low_N=num(avg.min()),tick_high_N=num(avg.max()),
             peak_penetration_mm=num(max_depth),max_hook_error_mm=num(max_tracking),drift_mm=num(peakxy),
             vertical_error_mm=num(peakdz),yaw_drift_deg=num(peakrot),tilt_deg=num(peaktilt),
             other_contacts='|'.join(sorted(forbidden)),rest_x_mm=num(px),rest_y_mm=num(py),rest_z_mm=num(pz),
             rest_yaw_deg=num(pose[2]),nest_margin_mm=seat['minimum_mm'],
             retained=retained,released=release,delivered=deliver),sampled

def campaigns(s):
    from itertools import product
    yield Trial()
    yield Trial('fixed-world',moving_frame=False)
    for i,(x,y,t)in enumerate(product((-.36,.36),(-.36,.36),(-.4,.4)),1):
        yield Trial('offset'+str(i),C6,.10,x,y,t)
    if s['name'] in ('R350','T1'):
        for label in ('2xP14','4xP14','6xP14'):
            yield Trial('calibration',label)
        for k in B['loads']:
            if k.startswith('E'):
                c=B['loads'][k]['com_m']
                yield Trial('eccentric',k,.10,math.copysign(.36,c[0]),math.copysign(.36,c[1]),.4)
        for gap in [-.04,.04]:
            yield Trial('jaw',C6,.10,.36,-.36,-.4,gap=gap)
        yield Trial('no-close',opened=True,moving_frame=False)
        yield Trial('refine',step=40)
    if s['name']=='R350':
        yield Trial('refine',step=80)
        yield Trial('lower-kinematic-mass',prescribed_kg=50.)
        for mu in [.01,.02,.025,.03,.035,.04,.05,.075,.1]:
            yield Trial('friction',mu=mu)

def main():
    verify()
    out=OUT/'MJCF'/'T12-C6.xml'
    out.parent.mkdir(exist_ok=True,parents=True)
    out.write_text(model(Trial(moving_frame=False)),encoding='utf8',newline='\n')
    check(mj.MjModel.from_xml_path(str(out)).nv==15,'contact model')
    results=[];conv=[]
    for name in NAMES:
        if name=='T2':continue
        s=path(name)
        for c in campaigns(s):
            row,samples=run(s,c)
            results.append(row)
            if c.label=='nominal':
                base=row
                table('Grip/'+name+'.csv',samples)
            if c.label in ('fixed-world','refine','lower-kinematic-mass'):
                gaps={k:num(abs(row[k]-base[k]))for k in ('one_peak_N','drift_mm','vertical_error_mm','rest_z_mm','yaw_drift_deg','peak_penetration_mm')}
                conv.append(dict(path=name,change=c.label,h_ms=row['h_ms'],**{'delta_'+k:v for k,v in gaps.items()}))
            if c.label in ('nominal','no-close','friction')or not row['delivered']:
                print(name,c.label,c.load,c.mu,row['delivered'],row['dual_contact_fraction'],row['drift_mm'],row['nest_margin_mm'],flush=True)
        table('Grip/Trials.csv',results)
    table('Grip/Convergence.csv',conv)
    target=[r for r in results if r['scenario']not in ('friction','no-close')]
    failures=[r for r in target if not r['delivered']]
    defects=[r for r in results if r['scenario']=='no-close']
    nominal=[r for r in results if r['scenario']=='nominal']
    report=dict(cases=len(results),expected_retention=len(target),retention_fail=len(failures),
        steps=sum(r['steps']for r in results),negative_control=len(defects),
        negative_not_delivered=sum(not r['delivered']for r in defects),
        max_nominal_one_hook_N=max(r['one_peak_N']for r in nominal),
        max_screen_one_hook_N=max(r['one_peak_N']for r in target),
        min_fraction=min(r['dual_contact_fraction']for r in target),
        max_drift_mm=max(r['drift_mm']for r in target),max_yaw_drift_deg=max(r['yaw_drift_deg']for r in target),
        max_penetration_mm=max(r['peak_penetration_mm']for r in target),
        min_ideal_nest_margin_mm=min(r['nest_margin_mm']for r in target if r['nest_margin_mm']!=''),
        convergence_max_N=max(r['delta_one_peak_N']for r in conv),
        world_vs_comoving_mm=max(r['delta_drift_mm']for r in conv if r['change']=='fixed-world'),
        friction_screen=[dict(mu=r['friction'],held=r['delivered'],drift_mm=r['drift_mm'])for r in results if r['scenario']=='friction'],
        nominal_mu=.25,offset_trial_mu=.1,dimensions_mm=features(),
        method='Two prescribed T12 ledges and a free 6-DOF C6 on an ideal horizontal plane. Tilt, slip and release solved by contact. Translation only for the noninertial frame, inertia at the COM. Fixed-world cross-check.',
        criterion='Both ledges above 0.01 N every airborne substep above 2 mm, no stem or wall contact, drift, vertical gap and yaw drift below 0.1 mm/mm/deg, release back on plane and positive final rounded-rectangle allowance.',
        exclusion='No latch or jaw compliance, surface/wear calibration, manufacturing scatter, floor pocket contact, lead motion, impact strength or live test. Loss branches describe rejection only. The post-slip trajectory cannot predict a fall.')
    data('Grip/Summary.json',report)
    check(not failures and len(defects)==2 and all(not z['delivered']for z in defects),'grip',len(failures))
    check(report['convergence_max_N']<.02 and report['world_vs_comoving_mm']<.002,'contact sensitivity',conv)
    check(any(r['held']for r in report['friction_screen']) and not all(r['held']for r in report['friction_screen']),'friction sensitivity')

if __name__=='__main__':main()
