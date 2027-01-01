"""Run the actual C host target with a coupled 6-axis MuJoCo surrogate.

Loopback only. The host C library has no hardware interface. No USB, serial,
debug link, network or CAN is opened. Only virtual site data can be used.
The external controller sends positions. The surrogate interpolation, gains,
gravity and cable compensation are assumptions, not motor specifications.
"""
from .final_forward import Arm
from .final_inverse import *
from firmware.tests.q26 import ToolPlant
from firmware.tests.plant import Motor,C,BOOK,Frame,Mode,ZERO,SIGN,SPEED,TORQUE,encode,Op
from firmware import build
from collections import deque
import struct

TRIALS={'T1':(1,(0,)*10),'T2':(2,(0,)*10),'pair':(3,(0,)*10),
        'corrected':(3,(80,-45,715,310,390,-288,-237,199,240,320))}
CTRL_ROOT=ROOT/'firmware'
READBACK=('control.c','drive.c','robot.c','a350.h','Recipe.csv','tests/bridge.c','tests/plant.py','tests/q26.py','build.py')
FORM='<HHf'

def phases(s,recipe):
    seq=np.r_[0,np.flatnonzero(np.diff(s['action']))+1,s['n']][3:]
    check(seq[0]==96 and len(seq)-1==sum(1 for k,j in BOOK if k==recipe),'scenario')
    for i,(l,u) in enumerate(zip(seq,seq[1:])):
        b=BOOK[recipe,i]
        check(str(s['events'][l]).startswith(b['action']),'stage',l,b)
        check(u-l==int(b['ticks10ms'])*(1 if b['path']=='wait'else 2),'duration',i,b)
    return seq

def code(lib):
    # Reading all six output frames at the beginning of an exchange is a
    # read-only operation in firmware/tests/bridge.c.
    x=Frame()
    target=[]
    for j in range(6):
        lib.read_request(j,C.byref(x))
        reg,pad,v=struct.unpack(FORM,bytes(x.data))
        check(x.id==(18<<24)+0xfd01+j and reg==0x7016 and not pad and abs(v)<12,'frame',j)
        target.append((v-ZERO[j])*SIGN[j])
    return np.array(target)

class Joint(Motor):
    def __init__(self,i,group):
        super().__init__(i)
        self.group=group
    def answer(self,f):
        reg,pad,v=struct.unpack(FORM,bytes(f.data))
        if f.id>>24!=18 or reg!=0x7016 or not self.on:
            return super().answer(f)
        i=self.a
        if i==0:self.group.integrate()
        check(self.group.sent==i and abs((v-ZERO[i])*SIGN[i]-self.group.target[i])<1e-7,'sequence',i)
        self.group.sent+=1
        self.reg[reg]=bytes(f.data[4:]);self.writes.append(reg)
        # Same 16 bit feedback quantisation and polarity as the virtual site.
        reply=struct.pack('>4H',encode(self.pos,12.57),encode(self.velocity,SPEED[i]),
                          encode(self.torque,TORQUE[i]),self.heat)
        return Frame.new((2<<24)+(1<<23)+((i+1)<<8)+0xfd,reply)

class Coupled(ToolPlant):
    def __init__(self,lib,tag,s,sub=10,omega=60.,delay=0,comp=1.,scenario='nominal'):
        super().__init__(lib,tag)
        self.name=s['name'];self.s=s;self.scenario=scenario
        self.start_idx=phases(s,TRIALS[self.name][0])
        self.arm=Arm(s['q'][0],sub,False)
        self.m=[Joint(i,self)for i in range(6)]
        self.w=omega;self.delay=delay;self.comp=comp;self.sub=sub
        self.ticks=0;self.sent=6;self.clip=0
        self.prev=self.arm.q.copy()
        self.pending=deque([self.prev.copy()for _ in range(delay)])
        self.cable=s['cable'][:,:6].astype(float)
        self.alpha=np.arange(sub)[:,None]/sub
        self.worst_tau=np.zeros(6);self.worst_dq=np.zeros(6)
        self.log=[];self.stages=set()
        self.captures=[];self.old=0
        self.alert=None
    def integrate(self):
        check(self.sent==6,'missing setpoint')
        self.sent=0
        r=self.info()
        if r.mode==Mode.EXECUTE:
            a,z=self.start_idx[r.stage:r.stage+2]
            i=int(a+min(r.subtick,z-a)-1)
            self.stages.add(r.stage)
        elif r.mode==Mode.HOLD:i=self.s['n']-1
        else:i=int(self.start_idx[0])-1
        target=self.target=code(self.lib)
        # Controller follows a continuum of 32 bit values, not a rounded
        # export of the angles visible on the telemetry channel.
        exact=self.s['q'][i]
        discrepancy=peak(np.degrees(target-exact))
        check(discrepancy<.0002,self.name,i,r.stage,r.subtick,discrepancy)
        st=int(self.s['state'][i])
        self.pending.append(target)
        goal=self.pending.popleft()
        d=(goal-self.prev)/DT
        interp=self.prev+self.alpha*(goal-self.prev)
        qa=self.arm
        qa.change(st)
        bias=self.comp
        if self.scenario=='loss_during_lift' and self.s['events'][i]=='test_lift':
            bias=0.
            if self.alert is None:self.alert=int(r.tick)
        lim=REF
        if self.scenario=='J2_restricted'and st==3:
            lim=REF.copy();lim[1]=6.
            if self.alert is None:self.alert=int(r.tick)
        cable=self.cable[i]
        for j in range(self.sub):
            M=qa.first()
            # Local drive surrogate. No access to the next tick's target.
            desired=self.w**2*(interp[j]-qa.q)+2*self.w*(d-qa.v)
            demand=M@desired+bias*(qa.d.qfrc_bias+cable)
            motor=np.maximum(-lim,np.minimum(lim,demand))
            self.clip+=int(np.any(motor!=demand))
            qa.advance(motor-cable)
            self.worst_tau=np.maximum(self.worst_tau,abs(motor))
            self.worst_dq=np.maximum(self.worst_dq,abs(qa.v))
        self.prev=goal
        self.ticks+=1
        for a,m in enumerate(self.m):
            m.pos=ZERO[a]+SIGN[a]*qa.q[a]
            m.velocity=SIGN[a]*qa.v[a]
            m.torque=SIGN[a]*motor[a]
        # Cartesian site positions use the *post-integration* state.
        mj.mj_fwdPosition(qa.m,qa.d)
        sensor=(1,2,3,2,3)[st]
        tcp=B['tcp_mm'][('none','T1','T2','T1','T2')[st]]
        err=1000*qa.d.site_xpos[qa.ids[sensor]]-self.s['wrist_mm'][i]+[0,0,tcp]
        joint=peak(np.degrees(qa.q-target))
        self.log.append((i,r.tick,discrepancy,joint,float(np.linalg.norm(err)),float(abs(err[2])),
                         float(np.linalg.norm(err[:2])),r.stage))
        if st!=self.old:
            self.captures.append(dict(path=self.name,scenario=self.scenario,tick=int(r.tick),phase=r.stage,
                action=str(self.s['events'][i]),planned_tick=i,old_state=self.old,state=st,
                id_from_rack=self.rack.attached,xy_mm=num(np.linalg.norm(err[:2])),z_mm=num(err[2]),
                max_error_deg=num(joint)))
            self.old=st
        check(not any(qa.d.warning.number) and np.isfinite(err).all(),'plant integration error',qa.clock)
    def check_cycle(self):
        recipe,v=TRIALS[self.name]
        self.ready()
        self.send(Op.RUN,recipe,v)
        for i in range(28000):
            self.advance()
            if self.r.mode in (Mode.HOLD,Mode.TRIPPED):break
        r=self.r
        check(r.mode in (Mode.HOLD,Mode.TRIPPED),self.name,r)
        ok=r.mode==Mode.HOLD
        if ok:
            check(r.fault=='OK' and r.ack==63 and self.enables==6 and self.sent==6,'hold',r)
            check(not self.rack.attached and self.rack.occupied==3,'rack',r)
            check(len(self.stages)==len(self.start_idx)-1 and len(self.captures)==4*recipe.bit_count(),'stages',self.stages)
            check(all(z['id_from_rack']==(0,1,2,1,2)[z['state']]for z in self.captures),'wrong station',self.captures)
            for _ in range(10):self.advance()
            check(self.r.mode==Mode.HOLD and not self.r.outputs and self.r.fault=='OK','hold stability')
        else:
            # Separate the six pre-enable STOPs in the configuration
            # transaction from the five post-fault broadcasts on both buses.
            before=self.stops
            for _ in range(8):self.advance(refresh=False)
            check(before==6 and self.stops-before==30,'unexpected stop packet count',before,self.stops)
            check(self.r.mode==Mode.TRIPPED and self.r.fault==r.fault and self.stops>=6 and
                  not self.r.outputs and not any(m.on for m in self.m),'trip not latched',r)
        log=np.asarray(self.log)
        check(len(log)>0,'no physics steps')
        worst=log[np.argmax(log[:,4])]
        return dict(path=self.name,scenario=self.scenario,recipe=recipe,delay_ms=10*self.delay,bias_fraction=self.comp,
           h_ms=10/self.sub,omega_rad_s=self.w,stages=len(self.stages),tick=r.tick,dynamic_steps=self.ticks*self.sub,
           position_frames=self.ticks*6,peak_command_diff_deg=num(log[:,2].max()),
           peak_tracking_deg=num(log[:,3].max()),peak_tcp_mm=num(worst[4]),peak_z_mm=num(log[:,5].max()),
           peak_xy_mm=num(log[:,6].max()),peak_tcp_action=self.s['events'][int(worst[0])],
           max_handoff_mm=num(max([0.]+[math.hypot(c['xy_mm'],c['z_mm'])for c in self.captures])),
           peak_J2_Nm=num(self.worst_tau[1]),peak_over_ref=num(max(self.worst_tau/REF)),saturation_count=self.clip,
           result=r.mode.name,fault=r.fault,trip_stage=''if ok else r.stage,trigger_tick=self.alert if self.alert else '',
           response_ticks=r.tick-self.alert if self.alert else '',stop_frames_after_trip=0 if ok else self.stops-before,
           stage_outputs=int(r.outputs))

def library():
    check(__debug__,'requires Python assertions')
    origin=build.DEV
    build.DEV=CACHE/'sil'
    try:so,tag=build.host()
    finally:build.DEV=origin
    return C.CDLL(str(so)),tag

def main():
    verify()
    lib,tag=library()
    results=[];changes=[]
    for name in TRIALS:
        s=path(name)
        cases=[{}]
        if name=='pair':
            cases.extend([dict(scenario='half_step',sub=20),dict(scenario='lower_bandwidth',omega=30.),
               dict(scenario='one_late',delay=1),dict(scenario='four_late',delay=4),
               dict(scenario='bias_99pct',comp=.99),dict(scenario='J2_restricted'),
               dict(scenario='loss_during_lift')])
        for cfg in cases:
            p=Coupled(lib,tag,s,**cfg)
            row=p.check_cycle();results.append(row);changes.extend(p.captures)
            print(name,p.scenario,row['result'],row['fault'],row['peak_tracking_deg'],row['peak_tcp_mm'],row['response_ticks'],flush=True)
    table('Control/ClosedLoop.csv',results)
    table('Control/Handoffs.csv',changes)
    good=[r for r in results if r['scenario']=='nominal']
    stat=dict(sources={k:filehash(CTRL_ROOT/k)for k in READBACK},virtual_tag=f'{tag:08x}',
              nominal=len(good),stage_count=sum(z['stages']for z in good),
              position_frames=sum(z['position_frames']for z in good),dynamic_steps=sum(z['dynamic_steps']for z in good),
              all_steps=sum(z['dynamic_steps']for z in results),nominal_max_tcp_mm=max(z['peak_tcp_mm']for z in good),
              nominal_max_handoff_mm=max(z['max_handoff_mm']for z in good),trip_scenarios=[z['scenario']for z in results if z['result']=='TRIPPED'],
              loop='Host C + six framed position targets + coupled MuJoCo with local linear interpolation, PD acceleration servo and ideal bias compensation. Replies at end of tick. Rack logic uses integrated positions. Attachment inertias follow the scheduled handoffs. No contact impulse, current or heat model.',
              scope='Virtual site, rate scale 2, 3 firmware recipes plus one coordinate correction. No firmware recipe for R350 or studio. No real drives, sensor wiring or stopping distances tested.')
    data('Control/Summary.json',stat)
    check(len(good)==4 and all(z['result']=='HOLD'for z in good),'nominal closed loop')
    check({'four_late','J2_restricted','loss_during_lift'}<=set(stat['trip_scenarios']),'lost negative control')

if __name__=='__main__':main()
