"""Q26 off-line end effector and supply sensitivity using the new subassembly
wrenches. A prescribed trajectory and rated allocation do not identify an
actual suction seal, slip, driver input current, or transient clamp voltage.
"""
from .final_model import *
from .final_forward import cache
from a350.seating import screen, CARRIED
import itertools

D=ROOT/'verification'
CUT=Q/'Build/Cut.csv'
LEGACY=D/'BranchPower.csv'
ALLOCATION=D/'Utilities.json'
PADS=[y for y in B['envelopes'] if y['id']in ('pad-1','pad-2')]
RAD=.008
SEP=.030
SUCTION=45000.
FACTOR_N=4.
MEASURED=False
STATIC_XY=180*.112984829
STATIC_Z=110*.112984829

def vacuum(s,c):
    active=np.where(s['state']==4)[0]
    if not len(active):return [],None
    check(len(active)>10 and np.all(np.diff(active)==1),'one sheet carry')
    pos=s['wrist_mm'][active[-1]]
    target=tuple(map(float,pos[:2]-[214.,155.]))+(float(s['yaw_deg'][active[-1]]),)
    placement=screen('W12',target,CARRIED)
    check(placement['status']=='clear','pocket')
    # The payload frame is Rz(-yaw) when the gripper is down.
    theta=-np.radians(s['yaw_deg'])
    R=Rotation.from_euler('z',-theta[active,None]).as_matrix()
    T=np.einsum('ijk,ik->ij',R,c['load'][active,:3])
    F=np.einsum('ijk,ik->ij',R,c['load'][active,3:])
    mass,com,J=comp(B['loads']['sheet'])
    check(abs(mass-.06)<1.e-9 and np.allclose(com,[.005,0.,-.001]),'sheet')
    # Independent moving-frame balance and off-centre COM variation.
    om=diff(theta)[active];al=diff(diff(theta))[active]
    def dforce(r):
        return mass*np.array([-om**2*r[0]-al*r[1],al*r[0]-om**2*r[1],0.*om]).T
    check(peak(T-np.cross(com,F)-np.array([0.*al,0.*al,J[2,2]*al]).T)<1.e-7,'sheet moment')
    result=[]
    for (off_x,off_y,deg) in [(0.,0.,0.)]+list(itertools.product([-.36,.36],[-.36,.36],[-.4,.4])):
        dr=Rotation.from_euler('z',deg,degrees=True).apply(com)-com+[off_x*.001,off_y*.001,0.]
        f=F+dforce(dr)
        t=T+np.cross(dr,F)+np.cross(com+dr,f-F)
        # Share lateral force equally, with the differential required for Mz.
        # An equal transverse centre-of-pressure shift carries Mx on both
        # pads. Its action on tangential loads is included in yaw balance.
        dy=t[:,0]/f[:,2]
        plus=.5*f.copy()
        plus[:,2]-=t[:,1]/SEP
        plus[:,1]+=(t[:,2]+dy*f[:,0])/SEP
        minus=f-plus
        L=np.column_stack([-.5*SEP+0.*dy,dy,0.*dy])
        H=L+[SEP,0.,0.]
        check(peak(t-np.cross(H,plus)-np.cross(L,minus))<1.e-8,'load equilibrium')
        check(np.min([plus[:,2],minus[:,2]])>0 and peak(dy)<RAD,'uplift')
        # If one cup is gone, the lone point contact cannot carry the pitch
        # wrench unless its required centre of pressure still fits the lip.
        dx=-t[:,1]/f[:,2]
        single=min(np.hypot(dx+SEP/2,dy).min(),np.hypot(dx-SEP/2,dy).min())
        i=plus[:,2].argmax()
        lim=max(peak(plus[:,2]),peak(minus[:,2]))
        req=lim*FACTOR_N/(math.pi*RAD**2)
        shear=max(np.linalg.norm(plus[:,:2],axis=1).max(),np.linalg.norm(minus[:,:2],axis=1).max())
        result.append(dict(path=s['name'],dx_mm=off_x,dy_mm=off_y,yaw_deg=deg,
               frames=len(active),peak_s=num(active[i]*DT),axial_sum_N=num(f[:,2].max()),
               pad_minus_N=num(minus[:,2].max()),pad_plus_N=num(plus[:,2].max()),
               pad_shear_N=num(shear),cop_y_mm=num(peak(dy)*1000),
               single_best_required_offset_mm=num(1000*single),full_area_min_kPa=num(req/1000),
               half_area_min_kPa=num(req/500),quarter_area_min_kPa=num(req/250),
               need_fraction_at_45kPa=num(req/SUCTION),pocket_side_min_mm=placement['minimum_mm']))
    placement.update(path=s['name'],t_s=num(active[-1]*DT),tcp_z_mm=num(pos[2]-B['tcp_mm']['T2']))
    return result,placement

def qc(s,c):
    active=s['state']>0
    w=c['wrench'][active]
    # The only tilted inspection is bare. Do not use world Z for inclined tools.
    check(not np.any(active&(s['events']=='inspect')),'tilt')
    bend=np.linalg.norm(w[:,:2],axis=1)
    tors=np.abs(w[:,2])
    opposing=bend/STATIC_XY+tors/STATIC_Z
    i=np.where(active)[0][opposing.argmax()]
    return dict(path=s['name'],frames=len(w),bend_Nm=num(bend.max()),twist_Nm=num(tors.max()),
                radial_N=num(np.linalg.norm(w[:,3:5],axis=1).max()),axial_N=num(peak(w[:,5])),
                sum_peak_fraction_static=num(opposing.max()),at_s=num(DT*i),phase=s['events'][i])

def branches(cut,budget):
    rows=[];coeff=[]
    legacy=read(LEGACY)
    check(len(legacy)==6 and budget['rated_bus_V']==48 and budget['dsr_trip_V']==53,'DC source')
    R=.024*(1+.00393*(65-20))
    check(abs(R-budget['wire_65C_ohm_per_m'])<.00000051,'65C resistance')
    for i,(record,typ)in enumerate(zip(legacy,B['actuators']),1):
        key='48-'+str(i)
        cable=cut[key];current=float(record['budget_DC_A'])
        check(record['type']==typ and record['joint']==str(i)and '18 AWG'in cable['规格']
              and cable['根或芯数']=='2','drive branch',key)
        L=float(cable['每根或每对毛坯_mm'])*.001
        Kt=float(record['Kt_Nm_per_Arms'])
        r=L*2*R
        coeff.append(Kt)
        rows.append(dict(axis='J'+str(i),type=typ,wire=key,Q26_one_way_m=num(L),
              old_m=float(record['cut_one_way_m']),budget_DC_A=current,loop_ohm=num(r),
              drop_at_budget_V=num(r*current),loss_at_budget_W=num(r*current**2),
              drop_at_2x_budget_V=num(r*2*current),Kt_proxy_Nm_per_Arms=Kt))
    check(sum(a['budget_DC_A']for a in rows)==budget['bus_budget_A'],'DC allocation')
    return rows,np.array(coeff)

def energy(s,c,kt,budget):
    tau=c['rigid']+s['cable'][:,:6]
    p=tau*s['v']
    per=[]
    for j in range(6):
        rms=np.sqrt(np.mean(tau[:,j]**2))
        per.append(dict(path=s['name'],axis='J'+str(j+1),rms_Nm=num(rms),
              peak_Nm=num(peak(tau[:,j])),ref_fraction_rms=num(rms/REF[j]),
              rms_phase_proxy_A=num(rms/kt[j]),max_phase_proxy_A=num(peak(tau[:,j])/kt[j])))
    neg=(-p).clip(min=0).sum(1);net=-p.sum(1)
    # Lossless shaft -> bus upper scenario. The ideal 48 V source can supply
    # but cannot sink. Account separately for the documented bleed resistor.
    # Do not feed this integral forward as a prediction beyond first clamp.
    cap=budget['dsr_nominal_capacitance_F'];base=budget['rated_bus_V'];limit=budget['dsr_trip_V']
    room=.5*cap*(limit**2-base**2)
    check(abs(room-budget['dsr_48to53_J'])<1.e-5,'reservoir')
    E=np.zeros(3);maxE=E.copy()
    for z in .5*(net[:-1]+net[1:]):
        drain=(base**2+2*E/cap)/budget['bleed_ohm']
        E[0]+=DT*z
        E[1]+=DT*(z-drain[1])
        E[2]+=DT*(min(z,z*.5)-drain[2])
        np.maximum(0.,E,out=E);np.maximum(maxE,E,out=maxE)
    return per,dict(path=s['name'],frames=s['n'],max_sum_drive_W=num(max(-net)),
           max_sum_braking_W=num(net.max()),max_negative_axes_W=num(max(neg)),
           sum_braking_work_J=num(np.trapezoid(neg,dx=DT)),net_braking_work_J=num(np.trapezoid(net.clip(min=0),dx=DT)),
           ideal_swing_J=num(maxE[0]),bleed_swing_J=num(maxE[1]),bleed_half_return_swing_J=num(maxE[2]),
           headroom_to_threshold_J=num(room),ideal_exceeds=int(maxE[0]>room),bleed_exceeds=int(maxE[1]>room))

def main():
    verify()
    budget=json.loads(ALLOCATION.read_bytes())
    cut={y['下料号']:y for y in read(CUT)}
    branches_Q,kt=branches(cut,budget)
    size=np.array([x['box_mm']for x in PADS])
    check(len(size)==2 and np.allclose(np.sort(size.mean(1)[:,0]),[-15,15])and
        np.allclose(np.diff(size,axis=1)[:,:,0],16)and np.allclose(size[:,1,1],B['tcp_mm']['T2']),'pad size')
    vac=[];pockets=[];coupler=[];phase=[];power=[]
    for name in NAMES:
        s=path(name);c=cache(s)
        z,y=vacuum(s,c)
        if z:vac.extend(z);pockets.append(y)
        coupler.append(qc(s,c))
        ph,e=energy(s,c,kt,budget);phase.extend(ph);power.append(e)
    ref={i['path']:i for i in read(OUT/'Dynamics/Paths.csv')}
    for z in coupler:
        for k in ['bend_Nm','twist_Nm','axial_N','radial_N']:
            check(abs(z[k]-float(ref[z['path']][k]))<1.e-7,'qc',z)
    lines=[]
    for i in '34':
        keys=['AV'+i+'A','AV'+i+'F','AV'+i+'B','AH'+i,'AT'+i]
        check(all('4×0.75'in cut[x]['规格']for x in keys),'tube ID')
        lengths=[float(cut[k]['每根或每对毛坯_mm'])for k in keys]
        lines.append(dict(branch='ZP'+i,ids=keys,length_mm=lengths,
                  trunk_and_tool_ml=num(sum(lengths[-2:])*math.pi*1.25**2/1000),
                  all_cut_tube_ml=num(sum(lengths)*math.pi*1.25**2/1000)))
    result=dict(scenario='Q26 Drive. 300 g net in C6 and 60 g sheet, stage specific. No equipment attached.',
       files={str(p.relative_to(ROOT).as_posix()):filehash(p) for p in (CUT,LEGACY,ALLOCATION,ROOT/'a350/seating.py')},
       sheet_paths=len(pockets),vacuum_cases=len(vac),samples_loaded=sum(q['frames']for q in vac if not q['dx_mm']),
       peak_pad_N=max(q['pad_plus_N']for q in vac),max_shear_N=max(q['pad_shear_N']for q in vac),
       cup_D_mm=16,horizontal_load_factor=FACTOR_N,full_area_one_pad_at_45kPa_N=num(SUCTION*math.pi*RAD*RAD),
       required_kPa_full=max(q['full_area_min_kPa']for q in vac),required_kPa_quarter=max(q['quarter_area_min_kPa']for q in vac),
       single_pad_nearest_offset_mm=min(q['single_best_required_offset_mm']for q in vac),
       geometric_assumptions='Vertical lift. Circular ideal pressure. No leak, active diameter, peel, shear or line dynamics qualification.',
       tubes=lines,pockets=pockets,QC11_XY_static_Nm=num(STATIC_XY),QC11_Z_static_Nm=num(STATIC_Z),
       moment_screen_sum=max(q['sum_peak_fraction_static']for q in coupler),
       QC_scope='Sum of two static moment fractions for orientation only. No manufacturer interaction law, impact or latch validation.',
       branch_max_drop_V=max(q['drop_at_budget_V']for q in branches_Q),
       branch_sum_loss_W=num(sum(q['loss_at_budget_W']for q in branches_Q)),
       resistance_65C_ohm_per_m=budget['wire_65C_ohm_per_m'],bus_DC_allocation_A=budget['bus_budget_A'],
       energy_paths_over_ideal=sum(q['ideal_exceeds']for q in power),energy_paths_over_with_bleed=sum(q['bleed_exceeds']for q in power),
       power_scope='Worst-cut branch lengths only, contacts and trunk excluded. Phase torque proxy independent of DC allocation. Mechanical energy envelope, no actual DC clamp, switching, losses or thermal rating.',
       measured=MEASURED)
    check(len(vac)==36 and len(phase)==36 and len(power)==6,'service count')
    check(result['single_pad_nearest_offset_mm']>8.,'reassess single-pad fault')
    for k,v in [('Pads',vac),('QC11',coupler),('Branches',branches_Q),('Shaft',phase),('Regeneration',power)]:
        table('Services/'+k+'.csv',v)
    data('Services/Summary.json',result)
    print({k:val for k,val in result.items()if isinstance(val,(float,int))})

if __name__=='__main__':main()
