"""Torque-driven motion checks on the Drive and passive-link S48 models.

This deliberately uses an ideal model-based compensator, not the firmware's
CSP drive. The independent C-software loop is in final_sil. Nothing connects
to any controller. The arm is integrated, never reset to the requested pose.
"""
from .final_inverse import *
from dataclasses import dataclass
import copy

@dataclass(frozen=True)
class Case:
    tag:str='matched'
    substeps:int=10
    spring:str='none'
    # Actual rigid scale, actual wire scale, controller delay in ticks.
    scale:float=1.
    wire:float=1.
    delay:int=0
    omega:float=45.
    loss:bool=False

class Arm:
    """Free Drive dynamics, or the 2-DOF follower reduction to 6 independent DOF."""
    def __init__(self,q,substeps=10,gas=False,v=None):
        self.dt=DT/substeps
        self.gas=gas
        self.q=q.copy();self.v=np.zeros(6)if v is None else v.copy()
        self.M=np.empty((6,6))
        self.cache={}
        if gas:
            self.A=np.eye(8,6);self.full=np.empty((8,8));self.corr=np.zeros(8)
            _,self.y,self.z,_,self.r=B['shoulder_mm']
        self.state=-1;self.clock=0.
    def change(self,state):
        if self.state==state:return
        if state not in self.cache:
            m=copy.copy(get_model(self.gas,state,C6))
            m.opt.timestep=self.dt
            self.cache[state]=(m,mj.MjData(m))
        self.m,self.d=self.cache[state]
        self.d.time=self.clock
        self.d.qpos[:6]=self.q;self.d.qvel[:6]=self.v
        self.q=self.d.qpos[:6];self.v=self.d.qvel[:6]
        self.state=state
        self.ids=[self.m.site(k).id for k in ('Wrist','Seam','T1','T2')]
    def first(self):
        m,d=self.m,self.d
        if not self.gas:
            mj.mj_step1(m,d)
            mj.mj_fullM(m,d,self.M)
            return self.M
        a=self.q[1];w=self.v[1]
        Y,Z=self.r*math.cos(a),self.r*math.sin(a)
        ey,ez=Y-self.y,Z-self.z
        l2=ey*ey+ez*ez
        beta=math.atan2(-ey,ez)
        k=(ey*Y+ez*Z)/l2
        # k' = beta''. ddot(beta) = k*ddot(J2)+k'*dot(J2)^2
        kp=(ez*Y-ey*Z)*(1.-2.*k)/l2
        d.qpos[6:]=[beta-a,beta]
        d.qvel[6:]=[(k-1.)*w,k*w]
        self.A[6:,1]=[k-1.,k]
        self.corr[6:]=kp*w*w
        mj.mj_step1(m,d)
        mj.mj_fullM(m,d,self.full)
        self.M[:]=self.A.T@self.full@self.A
        return self.M
    def advance(self,effort):
        # Integrate a single semi-implicit Euler interval. No position or
        # velocity servo in the physics engine. q, v survive every tool swap.
        m,d=self.m,self.d
        if not self.gas:
            d.qfrc_applied[:]=effort
            mj.mj_step2(m,d)
        else:
            rhs=effort-self.A.T@(d.qfrc_bias+self.full@self.corr)
            acc=np.linalg.solve(self.M,rhs)
            self.v[:]+=self.dt*acc;self.q[:]+=self.dt*self.v
            d.time+=self.dt
        self.clock=d.time

def cache(s):
    with np.load(CACHE/(s['name']+'.npz'))as f:r=dict(f)
    check(str(r['source_hash'])==B['paths'][s['name']]['sha256'],'stale inverse data')
    return r

def reference(s,case):
    c=s['cable'][:,:6].astype(float)
    spring=np.zeros_like(c)
    if case.spring!='none':
        k=gas_force(s['q'][:,1],s['v'][:,1])
        spring[:,1]=k[case.spring]
        ex=expanded(s,True)
        r,_=solve(s,True,ex,C6,np.empty_like(ex[0]),np.empty_like(ex[0]))
    else:r=cache(s)['rigid']
    ctrl=r+c-spring
    external=-c*case.wire+spring
    if case.loss:
        # A model-only loss of gas support, retaining the moving linkage.
        # The command channel does not know that support has disappeared.
        first=np.flatnonzero(s['events']=='test_lift')[0]
        external[first:,1]-=spring[first:,1]
    return ctrl,external

def continuous_refs(s,substeps):
    """Cubic Hermite within each tick. No state interpolation inside the engine."""
    q=s['q'];v=s['v']
    start=q[:-1];dq=np.diff(q,axis=0)
    d0=v[:-1]*DT;d1=v[1:]*DT
    a2=3*dq-2*d0-d1;a3=-2*dq+d0+d1
    # one small block per tick, instead of whole-cycle 1 kHz state arrays
    u=np.arange(substeps)[:,None]/substeps
    def seg(i):
        return (start[i]+u*(d0[i]+u*(a2[i]+u*a3[i])),
                (d0[i]+u*(2*a2[i]+3*u*a3[i]))/DT)
    return seg

def condition(arm):
    check(not any(arm.d.warning.number)and np.isfinite(arm.q).all()and np.isfinite(arm.v).all(),
          'integrator warning',arm.clock,arm.state)

def run(s,case):
    name=s['name'];n=s['n'];sub=case.substeps
    qa=Arm(s['q'][0],sub,case.spring!='none',s['v'][0])
    cmd,ext=reference(s,case)
    refs=continuous_refs(s,sub)
    errors=np.empty((n,6));tip=np.empty((n,3));wrist=np.empty((n,3))
    tau=np.zeros((n,6));vel=np.zeros((n,6))
    # The check is at each 10 ms instant before integrating the next step.
    # Also record the highest speed and requested effort over the substeps.
    alpha=np.arange(sub)[:,None]/sub
    dx=np.diff(ext,axis=0);du=np.diff(cmd,axis=0)
    switches=np.diff(s['state'])!=0
    dx[switches]=0;du[switches]=0
    w=case.omega;gw=w*w;dw=2.*w
    clipped=0
    for i in range(n):
        st=int(s['state'][i])
        qa.change(st)
        M=qa.first()
        wrist[i]=qa.d.site_xpos[qa.ids[0]]*1000-s['wrist_mm'][i]
        t=('none','T1','T2','T1','T2')[st]
        tip[i]=qa.d.site_xpos[qa.ids[('none','T1','T2').index(t)+1]]*1000-s['wrist_mm'][i]
        # Derive desired seam/tool direction in model coordinates. The
        # studio inspection includes a deliberate bare-wrist roll.
        if s['events'][i]=='inspect':
            a,b,c,d,e,f=s['q'][i]
            R=Rotation.from_euler('ZXY',[-a,b+c,d]).as_matrix()@Rotation.from_euler('XY',[e,f]).as_matrix()
            tip[i]-=R[:,1]*B['tcp_mm'][t]
        else:tip[i,2]+=B['tcp_mm'][t]
        errors[i]=qa.q-s['q'][i]
        if i==n-1:break
        lag=max(0,i-case.delay)
        r,v=refs(lag)
        ff=cmd[lag]+alpha*du[lag]
        load=ext[i]+alpha*dx[i]
        for j in range(sub):
            if j:M=qa.first()
            want=ff[j]+M@(gw*(r[j]-qa.q)+dw*(v[j]-qa.v))
            actual=np.minimum(np.maximum(want,-REF),REF)
            if np.any(actual!=want):clipped+=1
            # For uniform scaling, M and h scale by the very same number.
            qa.advance((actual+load[j])/case.scale)
            tau[i]=np.maximum(tau[i],abs(want));vel[i]=np.maximum(vel[i],abs(qa.v))
        if i%100==0:condition(qa)
    condition(qa)
    check(abs(qa.clock-(n-1)*DT)<1e-7,'clock',qa.clock,n)
    def length(z):return np.linalg.norm(z,axis=1)
    te=length(tip);we=length(wrist)
    ed=np.abs(np.degrees(errors))
    i=int(np.argmax(te));k,j=np.unravel_index(np.argmax(tau/REF),tau.shape)
    gear='Drive'if case.spring=='none'else'S48'
    return dict(path=name,model=gear,scenario=case.tag,h_ms=qa.dt*1000,steps=(n-1)*sub,
                wn_rad_s=w,rigid_scale=case.scale,cable_scale=case.wire,delay_ms=case.delay*DT*1000,
                max_joint_deg=num(ed.max()),max_speed_ratio=num((np.degrees(vel)/RATE).max()),
                min_margin_deg=num(np.min(np.minimum(np.degrees(s['q']+errors)-LIM[:,0],LIM[:,1]-np.degrees(s['q']+errors)))),
                wrist_mm=num(we.max()),tip_mm=num(te[i]),tip_rms_mm=num(np.sqrt(np.mean(te*te))),tip_peak_s=num(i*DT),
                tip_event=s['events'][i],peak_demand_axis=AXES[j],peak_demand_Nm=num(tau[k,j]),
                demand_over_ref=num(tau[k,j]/REF[j]),saturated_substeps=clipped,
                hold_deg=num(ed[-1].max()),hold_tip_mm=num(te[-1]))

def loss(s,sub=40):
    """Short open-loop sensitivity from rest. Not a stopping time test."""
    # Force a rest start near an actual trajectory extremum, at least
    # 20 mm above the station contact plane, to avoid treating a seated
    # tray as a free drop. The trajectory itself has a small residual rate.
    lift=s['wrist_mm'][:,2]-B['tcp_mm']['T1']-B['paths'][s['name']]['pick']['T1'][2]
    ids=np.flatnonzero((s['state']==3)&(np.max(abs(s['v']),axis=1)<.0002)&(lift>=19.99))
    check(len(ids)>0,'no free posture')
    i=ids[np.argmax(cache(s)['gravity'][ids,1])]
    q=s['q'][i]
    rows=[]
    for aid in ['Drive','S48-force','S48-loss']:
        qa=Arm(q,sub,aid!='Drive');qa.change(3)
        for j in range(sub*5+1):
            qa.first()
            xyz=qa.d.site_xpos[qa.ids[2]].copy()*1000
            if j==0:home=xyz
            if j in [sub,sub*2,sub*3,sub*5]:
                rows.append(dict(path=s['name'],time_s=num(i*DT),event=s['events'][i],model=aid,step_ms=1000*qa.dt,
                    initial_lift_mm=num(lift[i]),source_rate_deg_s=num(np.degrees(peak(s['v'][i]))),
                    elapsed_ms=num(j*qa.dt*1000),tip_down_mm=num(home[2]-xyz[2]),
                    tip_xy_mm=num(np.linalg.norm(home[:2]-xyz[:2])),max_dq_deg=num(np.degrees(peak(qa.q-q))),
                    J2_deg=num(np.degrees(qa.q[1]-q[1])),max_rate_deg_s=num(np.degrees(peak(qa.v)))))
            if j==sub*5:break
            force=-s['cable'][i,6:12].astype(float)
            if aid=='S48-force':
                force[1]+=gas_force(qa.q[1],qa.v[1])['static']
            qa.advance(force)
        condition(qa)
    return rows

def run_tests():
    verify()
    rows=[];power=[]
    for name in NAMES:
        s=path(name)
        cases=[Case(),Case(spring='nominal')]
        if name=='R350':
            cases.extend([Case('half_step',20),Case('half_step',20,'nominal'),
                          Case('plus5',scale=1.05),Case('wire_plus10',wire=1.1),Case('10ms_late',delay=1),
                          Case('disappearing_assist',spring='nominal',loss=True)])
        if name in ['T1','R350']:power.extend(loss(s)+loss(s,80))
        for c in cases:
            result=run(s,c);rows.append(result)
            print(name,result['model'],c.tag,result['tip_mm'],result['max_joint_deg'],result['saturated_substeps'],flush=True)
    table('Forward/Integrated.csv',rows)
    table('Forward/Unpowered.csv',power)
    matched=[y for y in rows if y['scenario']=='matched']
    fine=[y for y in rows if y['scenario']=='half_step']
    check(len(matched)==12 and len(fine)==2,'full motion coverage')
    delta=max(abs(z['tip_down_mm']-y['tip_down_mm'])for z in power if z['step_ms']==.25 for y in power
              if y['path']==z['path']and y['model']==z['model']and y['step_ms']==.125 and y['elapsed_ms']==z['elapsed_ms'])
    report=dict(integration_steps=sum(t['steps']for t in rows),matched_steps=sum(t['steps']for t in matched),
        matched_cases=len(matched),matched_max_tip_mm=max(x['tip_mm']for x in matched),
        matched_max_joint_deg=max(x['max_joint_deg']for x in matched),
        matched_min_margin_deg=min(x['min_margin_deg']for x in matched),
        matched_clips=sum(x['saturated_substeps']for x in matched),open_loop_refinement_mm=num(delta),
        model='Nominal inverse + critical mass-matrix feedback, 45 rad/s. Effort clipped at project comparison values. Ideal motors, fixed nominal wire loads. S48 spring branch at prescribed trajectory. State continuity, no tool capture impulse.',
        sensitivity='Not the deployed position loop. Deviations are stress cases, not promised errors. Each reported tip error uses the current active TCP or QC seam, sampled at 10 ms.',
        loss='50 ms unconstrained from rest at an elevated near-stationary posture, no brake/rotor/drag/stops, frozen wire gravity, no payload drop, no collisions. Sensitivity indicator only.')
    data('Forward/Summary.json',report)
    check(report['matched_max_tip_mm']<.25 and report['matched_clips']==0 and report['matched_min_margin_deg']>0,
          'nominal dynamics mismatch',report)

if __name__=='__main__':run_tests()
