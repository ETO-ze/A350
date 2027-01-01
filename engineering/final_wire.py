"""Q26.1 test-only Cortex-M4 simulation with classical CAN bit accounting.

The firmware is unchanged. An optional MMIO test fixture collects each set of
three Tx requests. Within that group it models an error-free bus with one
host FIFO, independent drive replies and disabled host retransmission. The
ARM runs at an artificial register clock; the fixture checks order and data,
not CPU timing. Results do not authorize actuation.
"""
from collections import Counter
from functools import lru_cache
import subprocess
import unicorn
from firmware.tests import cortex
from firmware import build
from .final_model import check,verify,filehash,data,table,ROOT

@lru_cache(maxsize=4096)
def frame_geometry(identifier,payload):
    """Extended classical data frame, no errors, ACK, intermission included.

    Bosch CAN specification 2.0B, sections 3.1, 3.4, 5. SOF through the
    15-bit CRC sequence are subject to dynamic bit stuffing. Confirm the
    check field by separate polynomial division and re-read the stuffed bits.
    """
    check(0<=identifier<2**29 and len(payload)==8,'frame')
    left=identifier>>18;right=identifier&0x3ffff
    start=f'0{left:011b}11{right:018b}0001000'+''.join(f'{b:08b}'for b in payload)
    check(len(start)==103,'CAN fields')
    rem=0
    for bit in start:
        lead=(rem>>14)^int(bit)
        rem=((rem<<1)&0x7fff)^(0x4599 if lead else 0)
    src=start+f'{rem:015b}'
    div=int(src,2)
    while div.bit_length()>=16:
        div^=0xc599<<(div.bit_length()-16)
    check(not div,'check field')
    stream=''
    for b in src:
        stream+=b
        if stream.endswith(5*b):stream+=str(1-int(b))
    # Alternative parser, including any stuff bit following the last CRC bit.
    run=0;last=None;bits=''
    for bit in stream:
        if run==5:check(bit!=last,'missing stuff bit')
        else:bits+=bit
        run=(run+1 if bit==last else 1)
        last=bit
    check(bits==src and run!=5,'de-stuff')
    # CRC delimiter + ACK slot and delimiter + 7 EOF + 3 intermission.
    slot=len(stream)+13
    check(131<=slot<=160,'slot length')
    return slot,slot-131

def slot(f):
    return frame_geometry(f.id,bytes(f.data))[0]

class Wire:
    def __init__(self,label,delay,quiet=False,spacing=0,measure=False,early='',off_latency=None):
        self.label=label;self.delay=delay;self.quiet=quiet;self.spacing=spacing
        self.early=early;self.off_latency=off_latency;self.prestop=[False,False]
        self.expected_fault='FEEDBACK' if early else 'STOP'
        self.measure=measure;self.instructions=0
        self.queues=[[],[]];self.arms=[False,False];self.round=[0,0]
        self.arrivals=[0]*6;self.issued=0;self.responses=0
        self.stops=0;self.timeline=[];self.batches=[];self.bounds=Counter()
    def instrument(self,m):
        if self.measure:
            def count(mu,addr,size,user):self.instructions+=1
            m.hook_add(unicorn.UC_HOOK_CODE,count)
    def enqueue(self,bus,frame,nodes):
        self.issued+=1
        host=self.queues[bus]
        ix=(frame.id&255)-1
        check(ix==bus*3+len(host),'send order',bus,ix)
        host.append((len(host)*self.spacing,frame,ix,self.instructions))
        if len(host)<3:return []
        self.queues[bus]=[]
        op=frame.id>>24
        check(all(f.id>>24==op for _,f,_,_ in host),'mixed commands')
        stop=op==4 and self.prestop[bus]
        if op==4:self.prestop[bus]=True
        if op==3:self.arms[bus]=True
        if op==4:self.stops+=3
        if stop:self.round[bus]+=1
        nth=self.round[bus]
        latency=self.delay[nth-1] if stop else (50 if self.early=='all' or (self.early=='configure' and op==4) else 250)
        counter_start=host[0][3]
        if stop:
            self.batches.append(dict(case=self.label,bus=bus+1,round=nth,delay_us=latency,
                 first_to_second_instructions=host[1][3]-counter_start if self.measure else '',
                 first_to_third_instructions=host[2][3]-counter_start if self.measure else '',
                 Q2_slot_us=slot(host[1][1]),Q3_slot_us=slot(host[2][1])))
        replies=[];delivered=[];now=0;cancelled=[]
        while host or replies:
            now=max(now,min(t for t,f,i,n in host[:1]+replies))
            ready=[(f.id,kind,i,f,t)for kind,group in [('Q',host[:1]),('R',replies)] for t,f,i,_ in group if t<=now]
            ID,kind,i,f,ready_at=min(ready)
            dt=slot(f)
            self.bounds[dt]+=1
            lost=''
            if kind=='Q':
                host.pop(0)
                if stop:self.arrivals[i]+=1
                was=nodes[i].on
                response=nodes[i].answer(f)
                if not(stop and self.quiet and not was):
                    delay=self.off_latency if stop and not was and self.off_latency is not None else latency
                    replies.append((now+dt-3+delay,response,i,0))
            else:
                replies=[v for v in replies if v[2]!=i]
                delivered.append(f)
                if host and host[0][0]<=now:
                    lost=host.pop(0)[2]+1
                    cancelled.append(lost)
            if stop:
                self.timeline.append(dict(case=self.label,bus=bus+1,round=nth,delay_us=latency,
                    start_us=now,EOF_us=now+dt-3,ready_us=ready_at,slot_bits=dt,stuff_bits=dt-131,
                    source=kind,axis=i+1,competitors=len(ready),cancelled_axis=lost))
            now+=dt
        check(now<10000 and (stop or self.early or not cancelled),'batch',op,now,cancelled)
        self.responses+=len(delivered)
        return delivered
    def finish(self,nodes,stops,acks,requested,rd):
        self.active=[i+1 for i,m in enumerate(nodes)if m.on]
        check(stops==self.stops and self.issued==sum(requested.values()) and self.responses==acks,'fixture counts')
        check(not any(self.queues)and self.arms==[not self.early]*2,'startup')
        check(self.round==([0,0]if self.early=='all'else [5,5])and stops==(0 if self.early=='all'else 36),'STOP count')
        expected=[]if self.early else [i+1 for i,c in enumerate(self.arrivals)if not c]
        check(self.active==expected,'shutdown',self.arrivals,self.round,self.active)
        check(all(rd(b+24)==64 and rd(b+0xc0)==0 and rd(b+28)==0x401 for b in cortex.CAN),'target config')
    def summary(self,out):
        return dict(case=self.label,early=self.early or 'no',enabled=int(all(self.arms)),
            off_latency_override_us=self.off_latency if self.off_latency is not None else '',
            reply_latency_us=','.join(map(str,self.delay)),off_reply=int(not self.quiet),
            nominal_spacing_us=self.spacing,mode=out['mode'],cause=out['cause'],target_requests=self.issued,
            fixture_replies=self.responses,all_slots_min=min(self.bounds),all_slots_max=max(self.bounds),
            stop_requested=sum(self.round)*3,stop_delivered=sum(self.arrivals),by_axis=','.join(map(str,self.arrivals)),
            active_at_end=','.join(map(str,self.active)))

def target():
    old=build.DEV
    try:
        build.DEV=ROOT/'build/Final/wire'
        image,tag=build.target(testing=True)
    finally:build.DEV=old
    check(image.name=='nondeploy.bin' and tag,'emulator only')
    return image,tag

def main():
    verify()
    image,tag=target()
    observations=[];events=[];queue_log=[]
    jobs=[Wire('boot_all_50',[50]*5,early='all'),Wire('all_stops_50',[50]*5,early='configure')]
    jobs.extend(Wire('slot_'+str(d),[d]*5,measure=(d==50))for d in (0,3,4,25,50,130,149,150,151,152,250))
    jobs.extend((Wire('first_only',[50,250,250,250,250]),Wire('silent_off',[50]*5,quiet=True),
                 Wire('slow_off',[50]*5,off_latency=250),Wire('vary',[4,50,130,25,134])))
    jobs.extend(Wire('queue_'+str(dt),[50]*5,spacing=dt)for dt in (10,25,75,125))
    for wire in jobs:
        out=cortex.run(image,tag,'stop',wire=wire)
        line=wire.summary(out)
        observations.append(line);events.extend(wire.timeline);queue_log.extend(wire.batches)
        print(line['case'],line['cause'],line['active_at_end'],line['by_axis'])
    by={a['case']:a for a in observations}
    check(len(by)==len(observations),'labels')
    for x in jobs:
        k=x.label
        if k.startswith('boot') or k=='all_stops_50':
            check(not x.active and not any(x.arms),'unexpected startup',k)
        elif k in ('slot_0','slot_3'):
            check(x.active==[2,5],'immediate',k)
        elif k in ('slot_152','slot_250','first_only','silent_off','slow_off'):
            check(not x.active,'recovery',k)
        elif k=='slot_151':
            check(x.active==[6],'split boundary')
        else:
            check(x.active==[3,6]and x.arrivals==[5,5,0,5,5,0],'five rounds',k)
    q=[r for r in queue_log if r['case']=='slot_50']
    check(len(q)==10 and {r['Q2_slot_us'] for r in q}=={147,148},'second frame')
    check(all(0<r['first_to_second_instructions']<r['first_to_third_instructions']for r in q),'instruction tracing')
    sz=[r['first_to_third_instructions']for r in q]
    paths=[ROOT/p for p in ('firmware/board.c','firmware/drive.c','firmware/control.c','firmware/tests/plant.py',
                'firmware/tests/cortex.py','firmware/build.py','hardware/S2/BringUp/board_pins.h')]
    table('Control/Wire.csv',observations)
    table('Control/WireEvents.csv',events)
    table('Control/WireQueues.csv',queue_log)
    data('Control/Wire.json',dict(trials=len(observations),events=len(events),batches=len(queue_log),
        total_requests=sum(r['target_requests']for r in observations),test_image_sha256=filehash(image),
        compiler=subprocess.check_output([build.compiler(),'-dumpfullversion'],text=True).strip(),
        emulator=unicorn.__version__,test_tag=tag,first_to_third_instructions=[min(sz),max(sz)],
        witness=by['slot_50'],sources={p.relative_to(ROOT).as_posix():filehash(p) for p in paths},
        scope='Only the nondeploy test image on a Cortex-M4 instruction emulator. Two mock controllers with three pending requests each. All admitted replies are posted before the next tick. Error-free 1 Mbit/s extended CAN, FIFO head, disabled host retransmission, normal responder retry. Fixed 250 us before an enabled STOP unless marked early. Times relative to the end of each triggering request, not measured. Arbitration cutoff includes equality on microsecond grid. Counts are instructions between Tx requests, not CPU cycles, response time, bus contention measurements, motor braking or proof of a physical hazard.'))
if __name__=='__main__':main()
