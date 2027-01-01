"""Check reachability of the arbitration witnesses from a cold virtual site.

The first study isolates a running bus. Here PHOTO, configuration, enables,
reference exchanges and five stop windows all use the same event queue. The
framing window is bounded instead of assigning a measured drive latency.
No device I/O or firmware changes.
"""
from .final_bus import (library, queue, on_bus, Mode, Plant, inputs, aslist, aslist_counts,
                        verify, check, table, data, ROOT, filehash, FRAMES)
from firmware.tests.plant import Op
from collections import Counter

FAST=(0,2,3,4,25,50,100,130,134,135,145,149,150,159,163,164,170,250,500,2000)
LATE=250

def run(lib,tag,w,warm,stop,quiet,pattern='level'):
    p=Plant(lib,tag)
    executed=0
    start=None
    enabled=set()
    invalid_at=''
    stops=[0]*6
    issued=0
    bursts=0
    events=[]
    last_mode='IDLE'
    frames=0
    def tick(button=False):
        nonlocal executed,start,invalid_at,issued,bursts,frames,last_mode
        r=p.r
        if r.mode in (Mode.PHOTO,Mode.CONFIGURE,Mode.EXECUTE) and r.tick%5==4:p.send(Op.PING)
        f,d=inputs(p.r,0,p.last)
        p.lib.step(f,d,7 if button else 3)
        qs=queue(p)
        p.r=p.info()
        mode=p.r.mode
        if mode==Mode.TRIPPED and not invalid_at:
            invalid_at=last_mode
        if qs:
            op=qs[0].id>>24
            check(len({q.id>>24 for q in qs})==1,'mixed packets')
            is_stop=mode==Mode.TRIPPED
            if is_stop:
                check(op==4,'trip command')
                issued+=6
            if mode==Mode.EXECUTE:
                check(op==18 and len(enabled)==6,'incomplete execution')
                executed+=1
                if start is None:start=p.r.tick
            for bus in range(2):
                actual=stop if is_stop else warm
                if is_stop and pattern=='single' and bursts:actual=warm
                if is_stop and pattern=='onebus' and bus:actual=warm
                if is_stop and pattern=='jitter':
                    actual=(4,50,130,25,134)[(bursts+bus)%5]
                z=on_bus(p,qs,bus,w,actual,'queued_DAR',quiet if is_stop else False,True)
                check(z['last']<10000,'response outside window')
                frames+=len(z['trace'])
                if op==3:enabled.update(z['delivered'])
                if is_stop:
                    for a in z['delivered']:stops[a-1]+=1
                if is_stop or z['lost'] or op==3:
                    events.append(dict(tick=p.r.tick,mode=mode.name,bus=bus+1,op=op,delay_us=actual,
                         ordering=z['events'],lost=aslist(z['lost']),responses=aslist(z['seen'])))
            if is_stop:bursts+=1
        p.r=p.info()
        last_mode=mode.name

    for _ in range(45):tick()
    check(p.r.ready and p.r.mode==Mode.IDLE,'cold idle')
    p.send(Op.PHOTO)
    for _ in range(45):
        tick()
        if p.r.mode==Mode.TRIPPED:break
    if p.r.mode!=Mode.TRIPPED:
        check(p.r.mode==Mode.PHOTO and p.r.ready,'cold photo')
        p.send(Op.RUN,2)
        for _ in range(28):
            tick()
            if p.r.mode==Mode.TRIPPED:break
    ran=(p.r.mode==Mode.EXECUTE)
    if ran:
        check(executed==11 and all(m.on for m in p.m),'execution count',executed)
        tick(True)
    for _ in range(8):tick()
    check(p.r.mode==Mode.TRIPPED and p.r.outputs==0,'latched')
    active={i+1 for i,m in enumerate(p.m)if m.on}
    if ran:
        check(p.r.fault=='STOP'and issued==30 and active=={a+1 for a,n in enumerate(stops)if n==0},'posttrip')
    else:
        check(p.r.fault=='FEEDBACK'and invalid_at=='PHOTO'and not issued and not enabled,'failed startup',invalid_at,p.r)
    row=dict(window=pattern,slot_us=w,boot_us=warm,stop_us=stop if pattern!='jitter'else '4-134',
        off_reply_when_tripped=int(not quiet),reached_run=int(ran),enable_count=len(enabled),
        execute_ticks=executed,trip_from=invalid_at,reason=p.r.fault,requested=issued,
        transmitted=sum(stops),stop_counts=aslist_counts(stops),still_on=aslist(active),
        frames=frames,final_do=p.r.outputs)
    return row,events

def bound():
    # End of request 1 is t=0. Request 2 starts at t=3; if R1 is not
    # yet ready, Q3 is next at t=3 + Q2_slot. An earlier ready R1
    # always outranks that head, before R2 can be available for d>3.
    # Integer microsecond grid. No interleaved transmitters.
    rows=[]
    for delay in range(201):
        q2=q3=clear=0
        for slot in range(131,161):
            if delay<=3:q2+=1
            elif delay<=3+slot:q3+=1
            else:clear+=1
        rows.append(dict(response_us=delay,second_lost=q2,third_lost=q3,no_loss=clear,
                         width_cases=q2+q3+clear))
    check(all(z['third_lost']==30 for z in rows[4:135])and all(z['no_loss']==30 for z in rows[164:]),'windows')
    return rows

def main():
    verify()
    lib,tag=library()
    windows=bound()
    records=[];trace=[]
    for w in FRAMES:
        for d in FAST:
            for item,warm,quiet in [('constant',d,False),('level',LATE,False),
                                    ('level',LATE,True),('single',LATE,False),('onebus',LATE,False)]:
                r,events=run(lib,tag,w,warm,d,quiet,item)
                records.append(r)
                if d==50 and w==146:
                    for e in events:trace.append(dict(case=item,off_reply=int(not quiet),**e))
                if item=='constant':
                    check(bool(r['reached_run'])==(d>w+3)and not r['still_on'],'cold constant',r)
                if item=='level'and not quiet:
                    check(r['still_on']==('2,5'if d<=3 else '3,6'if d<=3+w else ''),'cold changed',r)
                if quiet or item=='single':check(not r['still_on'],'recovered',r)
        records.append(run(lib,tag,w,LATE,50,False,'jitter')[0])
    table('Control/Cold.csv',records)
    table('Control/ColdTrace.csv',trace)
    table('Control/TimingBounds.csv',windows)
    totals=[]
    for (case,off),n in Counter((r['window'],r['off_reply_when_tripped'])for r in records).items():
        z=[r for r in records if r['window']==case and r['off_reply_when_tripped']==off]
        totals.append(dict(case=case,off_answers=off,tests=n,starts=sum(r['reached_run']for r in z),
                    incomplete=sum(0<r['transmitted']<r['requested']for r in z),
                    unreached=sum(bool(r['still_on'])for r in z)))
    for r in records:
        if r['window']=='jitter':check(r['still_on']=='3,6','alternating',r)
    example=[r for r in records if r['slot_us']==146 and r['stop_us']==50]
    data('Control/Cold.json',dict(trials=len(records),examples=example,summary=totals,
        timings_checked=len(windows)*30,third_cancelled_all_slots_us=[4,134],
        method='Boot through IDLE, PHOTO, CONFIGURE plus 11 exchanges in EXECUTE (if reachable). User stop then five batches. Both buses modeled. 1 Mbit/s, three queued, 3 intermission bits. Constant tests use the same latency for all stages. Other cases start at 250 us. Off behaviour is varied AFTER the trip only. No time-outs between windows in this short test.',
        limits='This is a witness with a change in response timing or repeated jitter, not a measured rate. All replies before the next tick. Same DAR and virtual motor restrictions as CAN.json. Width sweep is an analytical slot envelope for full queued channels, not a bit-level waveform simulation.',
        sources={k:filehash(ROOT/k)for k in ['engineering/final_bus.py','firmware/control.c','firmware/board.c','firmware/tests/plant.py','firmware/drive.c']}))
    print(totals)

if __name__=='__main__':main()
