"""Offline arbitration sensitivity for the actual Q26 C host frame stream.

Each wire is a separate 1 Mbit/s classical CAN channel. The host has one
arbitrating transmitter and three queued frames. A simulated node emits the
project's single response a given time after the end of its request. Ties
use lower 29-bit CAN ID. In the project active DAR configuration, a host
request losing arbitration can be cancelled. No real controller, serial
adapter, motor, power or physical brake is used. Processor, driver response,
error and retransmission behaviour must be measured independently.
"""
from .final_sil import library,Mode,Frame,C
from firmware.tests.plant import Plant,inputs
from .final_model import *
from collections import Counter

DELAY=(0,2,5,25,50,100,130,140,155,170,250,500,1000,2000,2357,2500,5000,10000)
# Frame start to next bus opportunity, including 3 recessive intermission
# bits. 118 stuffable bits from SOF to last CRC sequence bit at DLC=8.
FRAMES=(131,146,160)
SCHEDULES={'queued_DAR':(0,True),'retry_model':(0,False),'stagger_model':(2500,True)}

def queue(p):
    requests=[]
    for a in range(6):
        f=Frame();p.lib.read_request(a,C.byref(f))
        if f.id:
            check(f.id&255==a+1,'wrong destination');requests.append(f)
    check(len(requests)in (0,6),'command batch')
    return requests

def on_bus(p,requests,bus,w,delay,kind,quiet,traces):
    spacing,dar=SCHEDULES[kind]
    # Only the local FIFO head can enter arbitration. Other transmitters
    # with equal earliest times independently retry in this model.
    waiting=[(i*spacing,requests[3*bus+i],3*bus+i)for i in range(3)]
    answer=[];delivered=set();lost=set();seen=set()
    now=0;count=0;labels=[];details=[];last=0
    while waiting or answer:
        count+=1;check(count<20,'event queue')
        hs=waiting[:1]
        now=max(now,min(t for t,f,a in hs+answer))
        opts=[(int(f.id),a,src,f)for src,subset in [('drive',answer),('host',hs)]for t,f,a in subset if t<=now]
        ID,index,source,frame=min(opts)
        losing=0
        if source=='drive':
            answer=[x for x in answer if x[2]!=index]
            if hs and hs[0][0]<=now and dar:
                losing=waiting.pop(0)[2]+1;lost.add(losing)
            if now+w-3<=10000:
                p.lib.reply(bus,C.byref(frame));seen.add(index+1)
        else:
            waiting.pop(0)
            was_on=p.m[index].on
            reply=p.m[index].answer(frame)
            delivered.add(index+1)
            check(reply is not None,'drive response')
            if not (quiet and not was_on and frame.id>>24==4):
                answer.append((now+w-3+delay,reply,index))
        labels.append(('Q'if source=='host'else 'R')+str(index+1))
        if traces:
            details.append(dict(bus=bus+1,start_us=now,EOF_us=now+w-3,node=index+1,
                  source=source,frame_type=ID>>24,competitors=len(opts),cancelled_host_to_axis=losing or ''))
        last=now+w-3;now+=w
    check(len(lost|delivered)==3 and not (lost&delivered),'FIFO disposition')
    return dict(events=' '.join(labels),delivered=delivered,lost=lost,seen=seen,last=last,trace=details)

def aslist(value):return ','.join(map(str,sorted(value)))
def run(lib,tag,w,delay,kind,quiet,trigger):
    # Start communication loss tests after normal configuration on the
    # ideal loopback. Deliberately isolate this timing assumption from
    # unrelated faults during CAN initialisation.
    p=Plant(lib,tag);p.go(2)
    check(all(m.on for m in p.m),'not enabled')
    first=True;motion=[];stop_delivery=np.zeros(6,dtype=int)
    issued=0;trip=None;report=[];trace=[];start=p.r.tick
    for i in range(8):
        f,d=inputs(p.r,0,p.last)
        p.lib.step(f,d,7 if first and trigger=='button' else 3)
        qs=queue(p);p.r=p.info()
        if p.r.mode==Mode.TRIPPED and trip is None:trip=p.r.tick
        if qs:
            op=qs[0].id>>24
            if op==4:issued+=6
            check(op in (4,18),'unexpected phase',op)
            for b in range(2):
                z=on_bus(p,qs,b,w,delay,kind,quiet,w==146 and delay==50 and not quiet and kind in ('queued_DAR','stagger_model'))
                for r in z['trace']:
                    trace.append(dict(phase=trigger,schedule=kind,tick=i,**r))
                if op==18:motion.append(z)
                if op==4:
                    for num in z['delivered']:stop_delivery[num-1]+=1
                report.append(z)
        first=False
        p.r=p.info()
        # Only the initial request window and its next controller tick
        # are needed to evaluate the isolated running exchange.
        if i>=1 and p.r.mode!=Mode.TRIPPED:break
    active={m.a+1 for m in p.m if m.on}
    if trigger=='button':check(p.r.mode==Mode.TRIPPED and p.r.fault=='STOP','stop request')
    if trip is not None:
        check(p.r.outputs==0 and issued==30 and active==set(np.where(stop_delivery==0)[0]+1),'stop history',issued,active)
    if motion:
        got=set.union(*(v['seen']for v in motion[:2]))
        check((trip is None)==(len(got)==6),'feedback window',got,p.r)
    ex=report[:2]
    # A lateness beyond a 10 ms interval ends the timing model. Further
    # old responses in a later period are not replayed.
    return dict(phase=trigger,schedule=kind,frame_slot_us=w,reply_after_EOF_us=delay,
        off_node_reply=int(not quiet),first_lost_TX=aslist(set.union(*(v['lost']for v in ex))),
        first_acks_in_tick=sum(len(v['seen'])for v in ex),last_response_us=max(v['last']for v in ex),
        controller=p.r.mode.name,code=p.r.fault,trip_ticks=''if trip is None else trip-start,
        issued_stop_requests=issued,transmitted_stop_requests=int(sum(stop_delivery)),
        arrived_per_motor=aslist_counts(stop_delivery),virtual_still_on=aslist(active)if issued else '',
        bus1_window=ex[0]['events'],bus2_window=ex[1]['events']),trace

def aslist_counts(x):return ','.join(map(str,x))
def main():
    verify();lib,tag=library();rows=[];trace=[]
    files={k:filehash(ROOT/k)for k in ('firmware/board.c','firmware/control.c','firmware/drive.c',
           'firmware/tests/plant.py','firmware/tests/bridge.c','mechanical/Interface/Q26/Build/Cut.csv')}
    board=(ROOT/'firmware/board.c').read_text(encoding='utf-8')
    for snippet in ['REG(b,24)=3|(A350_ACTIVE?BIT(6):BIT(5))','REG(b,28)=4u<<8|1u','REG(b,0xcc)=BIT(p)','REG(base,4)=8u<<16']:
        check(snippet in board,'peripheral assumptions',snippet)
    for w in FRAMES:
        for delay in DELAY:
            for kind in SCHEDULES:
                for quiet in (False,True):
                    for trigger in ('command','button'):
                        r,z=run(lib,tag,w,delay,kind,quiet,trigger)
                        rows.append(r);trace.extend(z)
    table('Control/CAN.csv',rows);table('Control/BusEvents.csv',trace)
    witness=[z for z in rows if z['schedule']=='queued_DAR' and z['off_node_reply']and z['phase']=='button'and z['reply_after_EOF_us']==50]
    check(all(z['virtual_still_on']=='3,6' and z['transmitted_stop_requests']==20 for z in witness),'lost motor witness')
    for z in rows:
        if z['schedule']=='stagger_model' and z['reply_after_EOF_us']<=2000:
            check(not z['virtual_still_on']and not z['first_lost_TX']and z['first_acks_in_tick']==6,'baseline timing')
    # An exact phase alignment can still defeat fixed spacing. Document the
    # counterexample against our hypothetical schedule instead of promoting it.
    offset_collision=next(r for r in rows if r['schedule']=='stagger_model'and r['frame_slot_us']==146 and
                 r['reply_after_EOF_us']==2357 and r['off_node_reply']and r['phase']=='button')
    check(bool(offset_collision['virtual_still_on']),'stagger alignment')
    current=[z for z in rows if z['schedule']=='queued_DAR'and z['phase']=='button']
    tally=[]
    for kind in SCHEDULES:
        for quiet in (False,True):
            stop=[r for r in rows if r['phase']=='button'and r['schedule']==kind and r['off_node_reply']==int(not quiet)]
            cmd=[r for r in rows if r['phase']=='command'and r['schedule']==kind and r['off_node_reply']==int(not quiet)]
            tally.append(dict(schedule=kind,off_node_reply=int(not quiet),timings=len(stop),
                    trip_on_position_feedback=sum(x['code']=='FEEDBACK'for x in cmd),
                    stops_short_of_30=sum(x['transmitted_stop_requests']!=30 for x in stop),
                    at_least_one_motor_still_on=sum(bool(x['virtual_still_on'])for x in stop)))
    table('Control/BusSummary.csv',tally)
    cut={z['下料号']:int(z['每根或每对毛坯_mm'])for z in read(Q/'Build/Cut.csv')if z['下料号'].startswith(('C01-','C02-'))}
    legs={s:dict(main_mm=sum(cut[s+'-'+k]for k in 'ABC'),stubs_mm=[cut[s+'-S1'],cut[s+'-S2']])for s in ('C01','C02')}
    result=dict(model='Offline 1 Mbit/s CAN arbitration. Actual C controllers and virtual motor response types. No bus, probe, live device or automatic deployment.',
        sample_point_pct=75,scenarios=len(rows),frame_slots_us=list(FRAMES),delays_us=list(DELAY),period_us=10000,buses=2,
        healthy_single_bus_frame_budget_pct=9.6,legs=legs,reference_stop=witness[1],stagger_counterexample=offset_collision,
        stop_sensitivity=tally,queued_stop_scenarios=len(current),queued_with_unreached_motor=sum(bool(x['virtual_still_on'])for x in current),
        cautions=['One-shot host (DAR) cancellation is conditional on arbitration timing. All three frames assumed queued before the second slot. Variable device latencies, interrupts, timeouts, retries, errors, CAN peripheral errata, physical isolation and CPU behaviour require measurements.',
        'Uniform frame durations bracket the protocol. No bit stream or CRC simulation. Device responders retry on arbitration loss. If a response completes after the sampled period it is omitted from next-window feedback. No carryover model for late responses.',
        'Virtual motors stay on until an explicit STOP. No driver watchdog, damping or physical stop-distance model. Unreached STOP means no STOP reached that virtual drive under the given assumptions.',
        'Staggered and retry cases are hypothetical timing comparisons, not firmware changes. Test counts are not failure rates. A timed-out software message is not an independent protection circuit.'],
        sources=files)
    data('Control/CAN.json',result)
    print(tally)
if __name__=='__main__':main()
