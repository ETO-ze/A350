"""Offline Q26. A separate simulated tool frame reacts to valve commands,
not to stage names. The event log is a hypothesis, never a timing spec.
Run python -m firmware.tests.q26 from the project root. No COM, SWD or CAN.
"""
from __future__ import annotations
import csv,hashlib,json,math
from pathlib import Path

from a350 import spec
from .plant import C,Plant,Mode,BOOK,SIGN,ZERO
from .session import exercise
from firmware import build

HERE=spec.ROOT/'mechanical'/'Interface'/'Q26'/'Control'
LOCK,OUT,ID1,ID2,CLOSED,VAC,OPEN,BALL=(1,2,4,8,16,32,64,128)
FREE,FINGER,PUMP=1,2,4
FIELDS=('recipe','stage','action','tick_10ms','tick_in_step','do','fio','di','wrist',
        'k8_NO','kx_NC','bt_high','z5_mm','T1_gap_mm','T2_gap_mm','cupA','cupB')


def xyz(motors):
    # Use virtual drive positions directly. No reference to sequence Z
    # targets, no quantization from the 25 Hz user status frames.
    a,b,c=[(motors[i].pos-ZERO[i])*SIGN[i]for i in range(3)]
    radius=spec.ARM*math.cos(b)+spec.FORE*math.cos(b+c)
    return (radius*math.sin(a),radius*math.cos(a),
            spec.SHOULDER_Z+spec.ARM*math.sin(b)+spec.FORE*math.sin(b+c))


class Rack:
    """Ideal projected motion plus independently delayed relays and sensors.
    10 ms quantisation. No force, bounce, compliance or pressure solver.
    The two switching levels and the timer multipliers are assumed scenarios.
    """
    def __init__(self,*,gaps=(.90,.90),hysteresis=(1.65,1.80),factor=1,empty_ball=False):
        self.gaps=gaps
        self.on,self.off=hysteresis
        self.factor=factor
        self.empty_ball=empty_ball
        self.occupied=3
        self.attached=0
        self.cup_A=self.cup_B=False
        self.pos=[False,False,False]
        self.age=[10000,10000,10000]
        self.got_load=False
        self.edges=[]
        self.released=[]
        self.last=None
        self.last_free=None
        self.k8=bool(empty_ball)
        self.held=0
        self.min_break=1e6
        self.min_make=1e6
        self.max_gap=[0.,0.]
        self.switches=[]

    def read(self,p):
        r=p.r
        if r.mode!=Mode.EXECUTE:
            return LOCK+(BALL if self.empty_ball else 0),15
        x,y,z=xyz(p.m)
        now=r.tick
        # A coil changes a tick after the controller put it on the outputs.
        for j,bit in enumerate((FREE,FINGER,PUMP)):
            value=bool(r.outputs&bit)
            if self.pos[j]!=value:
                self.pos[j]=value
                self.age[j]=0
            self.age[j]+=1
        free,opening,vac=self.pos
        t,h,v=(x/self.factor for x in self.age)
        near=next((i for i,pt in enumerate(spec.DOCKS.values(),1)
                   if math.hypot(pt[0]-x,pt[1]-y)<.25),0)
        at_seam=bool(near and abs(z-spec.DOCK_Z-spec.LOCK_GAP)<.2)
        seated=bool(near and abs(z-spec.DOCK_Z)<.2)
        if free:
            # KX contact opens, pressure decays, ball switch leaves, then
            # the unlock position and its pressure switch both close.
            lock=t<4
            ball=t<6 and (self.attached or self.empty_ball)
            unlocked=t>=10
            kx=t<2
            k8=t<8 and self.k8
            if self.attached and t>=6:
                assert seated and near==self.attached and self.occupied==3
                self.released.append((self.attached,now))
                self.min_break=min(self.min_break,now-self.held-1)
                self.attached=0
            if self.occupied!=3:raise AssertionError(('unlock away from rack',r))
        else:
            unlocked=t<3
            lock=t>=6
            ball=t>=9 and (at_seam or self.attached or self.empty_ball)
            if ball and at_seam and not self.attached:
                self.attached=near
                self.last_free=now
            kx=t>=2
            k8=t>=12 and bool(ball)
        self.k8=k8
        bt=bool(kx and k8)
        if bt and self.attached:
            self.held=now
            if not free:self.min_make=min(self.min_make,now-self.last_free)
        # FIO proofs are terminal observations. K8 and KX are not input bits.
        f=(LOCK if lock else 0)|(BALL if ball else 0)|(OUT if unlocked else 0)
        if bt and self.attached==1:
            f|=ID1
            if free or t>=14:
                if opening:
                    if h<4:f|=CLOSED
                    elif h>=13:f|=OPEN
                else:
                    if h<3:f|=OPEN
                    elif h>=11:f|=CLOSED
        if bt and self.attached==2:
            f|=ID2
            if vac:
                if self.age[2]==1:
                    X,Y,Z=spec.PICK['T2']
                    self.got_load=math.hypot(X-x,Y-y)<4 and abs(z-Z-spec.TCP['T2'])<.35
                self.cup_A=v>=12 and self.got_load
                self.cup_B=v>=19 and self.got_load
            else:
                self.cup_A=self.cup_A and v<6
                self.cup_B=self.cup_B and v<8
        else:self.cup_A=self.cup_B=False
        if self.cup_A and self.cup_B:f|=VAC
        # Each proximity detector sees the tool at rest, or the actual
        # flying plate while still directly above its own rack.
        distances=[]
        for j,k in enumerate((1,2)):
            attached=self.attached==k
            gap=self.gaps[j] if not attached else self.gaps[j]+z-spec.DOCK_Z if near==k else None
            high=gap is not None and gap<=(self.off if self.occupied&k else self.on)
            if high!=bool(self.occupied&k):
                self.switches.append((now,k,int(high),None if gap is None else round(gap,4)))
                self.occupied^=k
            if attached and at_seam and t<=20:
                self.max_gap[j]=max(self.max_gap[j],gap)
            distances.append(''if gap is None else round(gap,4))
        d=12|self.occupied
        state=(r.stage,r.outputs,f,d,self.attached,int(k8),int(kx),int(bt),int(self.cup_A),int(self.cup_B))
        if state!=self.last:
            self.last=state
            self.edges.append((r.recipe,r.stage,BOOK[r.recipe,r.stage]['action'],now,r.subtick,
                               *state[1:8],round(z,4),*distances,*state[8:]))
        return f,d


class ToolPlant(Plant):
    def __init__(self,lib,tag,**kwargs):
        super().__init__(lib,tag)
        self.rack=Rack(**kwargs)
        self.latest=(None,None)
        self.substitute=None

    def advance(self,*,f=None,d=None,**kw):
        self.latest=self.rack.read(self)
        fi,di=self.latest
        if self.substitute:fi,di=self.substitute(fi,di)
        return super().advance(f=fi if f is None else f,d=di if d is None else d,**kw)

    def ready_phase(self,name,station,n):
        if self.r.mode!=Mode.EXECUTE:return False
        row=BOOK[self.r.recipe,self.r.stage]
        return row['action']==name and station==int(row['station'])and self.r.subtick>=n

    def before(self,name,station,n):
        for _ in range(25000):
            if self.ready_phase(name,station,n):return
            assert self.r.mode==Mode.EXECUTE,self.r
            self.advance()
        raise AssertionError(name)


def nominal(lib,tag,recipe,**settings):
    p=ToolPlant(lib,tag,**settings)
    p.go(recipe)
    result=p.reach()
    j=p.rack
    stations=[s for s in (1,2)if recipe&s]
    assert [a for a,_ in j.released]==stations and not j.attached and j.occupied==3
    assert [(k,b)for _,k,b,_ in j.switches]==[(k,v)for k in stations for v in (0,1)]
    assert 0<j.min_break<1e5 and 0<j.min_make<1e5
    assert all(len(row)==len(FIELDS)for row in j.edges)
    result.update(recipe=recipe,settings=settings,detector_edges=j.switches,
                  model_ticks_make=j.min_make,model_ticks_break=j.min_break,
                  model_gap_at_seat_mm=[round(v,4)for v in j.max_gap])
    return result,j.edges

def latched(p,name,expected,start,phase):
    r=p.r
    assert r.mode==Mode.TRIPPED and r.fault==expected and not r.outputs,(name,r)
    assert r.stage==phase,(name,'advanced past failed stage',phase,r.stage)
    for _ in range(8):p.advance(refresh=False)
    # The virtual nodes turn off on explicit stop frames. Nothing here
    # asserts that a physical arm could remain supported when that occurs.
    assert p.stops>=6 and not any(m.on for m in p.m)and not p.r.outputs
    assert p.r.mode==Mode.TRIPPED and p.r.fault==expected
    return dict(name=name,recipe=r.recipe,step=r.stage,action=BOOK[r.recipe,r.stage]['action'],
                injected_at=start,trip_at=r.tick,delay_ticks=r.tick-start,fault=r.fault,
                fio=r.fio,di=r.di,do=r.outputs,stop_packets=p.stops)


def disturbances(lib,tag):
    results=[]
    for st,code,other in ((1,ID1,ID2),(2,ID2,ID1)):
        def case(key,stage,n,fn,err='INPUT',limit=1):
            p=ToolPlant(lib,tag)
            p.go(st)
            p.before(stage,st,n)
            tick=p.r.tick
            phase=p.r.stage
            p.substitute=fn
            for _ in range(limit):
                p.advance()
                if p.r.mode==Mode.TRIPPED:break
            results.append(latched(p,'T%d.'%st+key,err,tick,phase))
        case('both_pressures','unlock_empty',12,lambda f,d:(f|LOCK,d))
        case('id_before_LS8','seat',5,lambda f,d:(f|code,d))
        case('crossed_id','seat',14,lambda f,d:((f&~code)|other,d))
        case('two_ids','confirm_id',5,lambda f,d:(f|other,d))
        case('lost_occupied_during_lock','seat',12,lambda f,d:(f,d&~st),'STAND')
        case('lost_occupied_after_lock','confirm_id',6,lambda f,d:(f,d&~st),'STAND')
        case('lost_lock','proof_lift',45,lambda f,d:(f&~BALL,d))
        case('detector_returned_on_lift','proof_lift',120,lambda f,d:(f,d|st),'STAND')
        case('sensor_stuck_on','proof_lift',2,lambda f,d:(f,d|st),'TIMEOUT',360)
        case('other_dock_empty','pick_arc',45,lambda f,d:(f,d&~(3-st)),'STAND')
        case('code_disappeared','place',6,lambda f,d:(f&~code,d))
        case('air_lost','return_arc',3,lambda f,d:(f,d&~4),'AIR')
        case('permit_open','over_stand',4,lambda f,d:(f,d&~8),'PERMIT')
        case('detector_lost_again','lower_stand',418,lambda f,d:(f,d&~st),'STAND')
        case('sensor_stuck_off','lower_stand',4,lambda f,d:(f,d&~st),'TIMEOUT',530)
        case('lost_during_dwell','check_stand',12,lambda f,d:(f,d&~st),'STAND')
        case('lost_before_unlock','uncouple',0,lambda f,d:(f,d&~st),'STAND')
        case('id_at_full_unlock','uncouple',12,lambda f,d:(f|code,d))
        case('unlock_timeout','uncouple',1,lambda f,d:(f&~OUT,d),'TIMEOUT',210)
        case('pressure_overlap_on_reset','reset_lock',6,lambda f,d:(f|OUT,d))
        if st==1:
            case('closed_before_power','seat',5,lambda f,d:(f|CLOSED,d))
            case('switch_overlap','open',18,lambda f,d:(f|CLOSED,d))
            case('incomplete_close','close',1,lambda f,d:(f&~CLOSED,d),'TIMEOUT',206)
            case('lost_closure','take_up',9,lambda f,d:(f&~CLOSED,d))
            case('lost_open','depart',12,lambda f,d:(f&~OPEN,d))
        else:
            case('vac_before_touch','pre_pick',7,lambda f,d:(f|VAC,d))
            case('one_cup_not_reached','vac_on',6,lambda f,d:(f&~VAC,d),'TIMEOUT',221)
            case('leak','test_lift',7,lambda f,d:(f&~VAC,d))
            case('vac_after_vent','vent',1,lambda f,d:(f|VAC,d),'TIMEOUT',209)
        # This envelope is intentionally outside fit-q26. It still
        # detects the stationary plate. The 0.5 mm pickup makes it drop.
        p=ToolPlant(lib,tag,gaps=(1.15,1.15),hysteresis=(1.60,1.62))
        p.go(st)
        p.before('seat',st,1)
        tick,phase=p.r.tick,p.r.stage
        for _ in range(25):
            p.advance()
            if p.r.mode==Mode.TRIPPED:break
        results.append(latched(p,'T%d.lift_above_setting'%st,'STAND',tick,phase))
    return results


def write_csv(path,keys,rows):
    with path.open('w',encoding='utf-8-sig',newline='')as fd:
        w=csv.writer(fd,lineterminator='\n')
        w.writerow(keys)
        for a in rows:
            assert len(a)==len(keys)
            w.writerow(a)


def main():
    if not __debug__:raise SystemExit('Run with assertions enabled')
    origin=build.DEV
    build.DEV=spec.ROOT/'build'/'q26'/'virtual'
    try:so,tag=build.host()
    finally:build.DEV=origin
    lib=C.CDLL(str(so))
    good=[]
    for i,d in [(1,{}),(2,{}),(3,{}),(3,dict(gaps=(.75,.8),factor=2,empty_ball=True)),
                (3,dict(gaps=(.80,.85),hysteresis=(1.95,2.08),factor=3))]:
        r,e=nominal(lib,tag,i,**d)
        good.append(r)
        if i==3 and not d:events=e
    print('virtual runs',len(good),'nominal edges',len(events),flush=True)
    bad=disturbances(lib,tag)
    print('trips',len(bad),flush=True)
    src=spec.ROOT/'vision'/'E'/'C6'
    tests=[exercise(src,lib,tag,plant_factory=ToolPlant,**k)for k in (
        {},{'empty_pick':True},{'empty_drop':True},{'empty_pick':True,'head':True},
        {'empty_drop':True,'head':True})]
    assert len(bad)==51 and len(set(t['name']for t in bad))==len(bad)
    assert sum(t['outcome']=='delivered'for t in tests)==1
    assert all(not t['motor_enables'] for t in tests if t['empty_pick'])
    HERE.mkdir(exist_ok=True)
    write_csv(HERE/'ModelEdges.csv',FIELDS,events)
    write_csv(HERE/'Injected.csv',list(bad[0]),[list(t.values())for t in bad])
    basis=['firmware/'+a for a in ('Recipe.csv','robot.c','control.c','drive.c','a350.h',
           'build.py','tests/plant.py','tests/q26.py','tests/session.py','tests/bridge.c')]
    basis+=['a350/'+a for a in ('spec.py','teaching.py','vision.py','live.py','transport.py')]
    basis+=['mechanical/Interface/Q26/Control/'+a for a in ('ModelEdges.csv','Injected.csv')]
    sha={p:hashlib.sha256((spec.ROOT/p).read_bytes().replace(b'\r\n',b'\n')).hexdigest()for p in basis}
    stats=dict(scope='Offline host simulation. All timing and sensor response assumptions require bench data.',
      synthetic=True,hardware=False,motion_permission=False,physical_trials=0,period_ms=10,
      nominal_runs=good,stage_rows=len(events),trips=len(bad),session=tests,sha256_lf=sha,
      unable_to_measure=['residual M8 contact energy','welded K8 or KX contact without a code',
        'independent vacuum pressure after one switch opens','load retention','braking and gravity descent'])
    (HERE/'Tests.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':main()
