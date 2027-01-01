"""Off-line pressure-switch observability exercise on the existing C host.
No commissioning, electrical outputs, assumption of load retention or flight.
"""
import itertools
from .final_sil import library,BOOK,ToolPlant,Mode,ROOT,verify,table,data,filehash,check
from firmware.tests.q26 import VAC,PUMP

def series(A,B):
    return bool(A and B)

def simulate(lib,tag,kind,which,stage,age):
    p=ToolPlant(lib,tag);p.go(2)
    for _ in range(12000):
        if p.r.stage==stage and p.r.subtick>=age:break
        check(p.r.mode==Mode.EXECUTE and p.r.stage<=stage,'inject phase',p.r)
        p.advance()
    check(p.r.stage==stage,'stage')
    start=p.r.tick
    check(p.r.outputs&PUMP or stage==13,'vacuum command')
    # For a failed pressure branch substitute an open contact. A blockage
    # downstream of a switch or an already welded contact can give the same
    # series observation as a perfect seal. These cases do NOT move a load.
    samples=0;demand=0;lost=0;matching=0
    def inject(f,d):
        nonlocal samples,demand,lost,matching
        if p.r.mode!=Mode.EXECUTE:return f,d
        readings=[p.rack.cup_A,p.rack.cup_B]
        check(series(*readings)==bool(f&VAC),'series model mismatch')
        if p.r.outputs&PUMP:
            demand+=1
            for k in which:
                if kind in ('open','pulse')and (kind!='pulse'or demand==1):
                    readings[int(k)]=False
                if kind=='weld+loss':readings[int(k)]=True
                # 'blocked' keeps the upstream pressure switch reading.
                # 'weld+loss' is stuck independently of the vacuum command.
        if kind=='weld+loss':
            for k in which:readings[int(k)]=True
        if kind=='common_short':readings=[True,True]
        observed=series(*readings)
        matching+=int(observed==bool(f&VAC))
        if not observed and f&VAC:lost+=1
        samples+=1
        return (f&~VAC)|(VAC if observed else 0),d
    p.substitute=inject
    for _ in range(15000):
        if p.r.mode!=Mode.EXECUTE:break
        p.advance()
    r=p.r
    expected='TIMEOUT'if stage==13 or kind=='common_short'else 'OK' if kind in ('blocked','weld+loss')else 'INPUT'
    check(r.fault==expected and not r.outputs,'vacuum coverage',stage,kind,r)
    before=p.stops
    if expected!='OK':
        check(r.mode==Mode.TRIPPED,'fault',r)
        if expected=='INPUT':
            check(r.stage==stage and r.tick==start+1,'fault latency',r)
        for _ in range(8):p.advance(refresh=False)
        check(p.r.mode==Mode.TRIPPED and p.r.fault==expected and not p.r.outputs and
              all(not m.on for m in p.m)and p.stops>=30,'latch')
    else:
        check(r.mode==Mode.HOLD and demand>0 and lost==0,'masked switch')
    return dict(fault_case=kind,side={'0':'PS6A','1':'PS6B','01':'both'}[which],
         stage=stage,action=BOOK[2,stage]['action'],at_subtick=age,inject_tick=start,
         observed_end=r.mode.name,code=r.fault,exit_stage=r.stage,exit_action=BOOK[2,r.stage]['action']if (2,r.stage)in BOOK else 'hold',
         ticks_to_trip=r.tick-start if expected!='OK'else '',ticks_to_hold=r.tick-start if expected=='OK'else '',
         samples=samples,normal_input_samples=matching,low_when_high=lost,
         final_do=r.outputs,stops_after_injection=p.stops-6,response='masked'if expected=='OK'else
         'late_vent_only'if kind=='common_short'else 'no_pick'if stage==13 else 'first_bad_sample')

def main():
    verify()
    lib,tag=library()
    cases=[('open',key,13,1)for key in ('0','1','01')]
    cases.extend(('open',key,j,4)for j in range(14,20) for key in ('0','1','01'))
    cases.extend((kind,key,17,75)for kind in ('pulse','blocked','weld+loss')for key in ('0','1'))
    cases.append(('common_short','01',17,75))
    runs=[simulate(lib,tag,*set_)for set_ in cases]
    counts={key:sum(i['response']==key for i in runs)for key in ['first_bad_sample','no_pick','late_vent_only','masked']}
    check(counts==dict(first_bad_sample=20,no_pick=3,late_vent_only=1,masked=4),'distribution',counts)
    table('Control/VacuumFaults.csv',runs)
    data('Control/Vacuum.json',dict(scenario='T2 host C, virtual switches and motors. Terminal readings only.',
         scope='An open switch drives the shared input low. A trapped upstream reading or a shorted contact over a failed branch may mask loss at the lip. No real pressure, event timing, fall arrest, hardware shutdown or braking simulated.',
         contact_truth=[dict(A=a,B=b,IN6=int(series(a,b)))for a,b in itertools.product(range(2),repeat=2)],
         rows=len(runs),counts=counts,stages=list(range(14,20)),tick_ms=10,
         monitored=[{k:z[k]for k in ('action','side','observed_end','code','exit_action')} for z in runs if z['response'] in ('masked','late_vent_only')],
         sources={k:filehash(ROOT/k)for k in ['firmware/control.c','firmware/robot.c','firmware/tests/q26.py','firmware/tests/plant.py','firmware/Recipe.csv']}))
    print(counts)

if __name__=='__main__':main()
