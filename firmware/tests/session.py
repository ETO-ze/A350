"""Test the real host sequencer, parser, vision and firmware core at virtual time."""
from .plant import Plant,C,Mode
from firmware import build
from a350 import spec
from a350.live import Session,plan_cycle
from a350.transport import Receiver
from a350.teaching import learn,frames,check_live
from a350.vision import inspect,read,write

def exercise(src,lib,tag,*,empty_pick=False,empty_drop=False,head=False,plant_factory=Plant):
    assert not head or (src.name=='C6' and empty_pick!=empty_drop)
    reason='screw head mismatch' if head else 'presence or texture mismatch'
    bad_in,bad_out=('InBolt1.png','OutBolt4.png') if head else ('OpenInput.png','OpenOutput.png')
    cal=read(src/"Synthetic.json")
    rec=learn(cal,frames([src/"Output.png"]))
    try:check_live(cal,rec,{"emulated":True})
    except ValueError:pass
    else:raise AssertionError("synthetic camera admitted")
    p=plant_factory(lib,tag);base=Session(tag,cookie=350)
    rx=Receiver();states=[];packets=0;phases=[]
    for _ in range(22200):
        r=p.advance(refresh=False,lag=7)
        if r.mode==Mode.TRIPPED:
            if r.fault!="STOP":raise AssertionError((r,base.action,states))
            for _ in range(6):p.advance(refresh=False)
            break
        if r.tick%4:continue
        msg=p.buf.raw
        packets+=1
        assert not list(rx.feed(msg[:11]))
        report,=rx.feed(msg[11:])
        if not states or states[-1]!=r.mode.name:states.append(r.mode.name)
        prev=base.action
        if not phases or phases[-1]!=prev:phases.append(prev)
        result=None
        if prev=="capture":
            images=frames([src/(bad_in if empty_pick else "Input.png")]*3)
            try:result=plan_cycle(cal,rec,images,2)
            except ValueError as e:
                assert empty_pick and reason in str(e),e
                # Same STOP path as the live sequencer on a rejected pickup.
                p.lib.cmd(base.stop())
                continue
            assert not empty_pick and result["recipe"]["index"]==3 and not result["dress"]["rejected"]
        if prev=="verify":
            images=frames([src/(bad_out if empty_drop else "Output.png")]*3)
            try:result=inspect(cal,images,rec['destination'],after=3)
            except ValueError as e:
                assert empty_drop and reason in str(e),e
                result={'status':'failed','reason':str(e)}
        if prev=='supported':assert report.mode==Mode.HOLD and report.outputs==0
        command=base.advance(report,result,released=prev=="supported")
        if command:p.lib.cmd(command)
    else:raise AssertionError("did not finish")
    assert p.r.fault=="STOP"and not any(m.on for m in p.m)
    if empty_pick:
        assert p.enables==0 and base.plan is None and 'CONFIGURE'not in states
        outcome='rejected before enable'
    else:
        outcome=base.end_status['status']
        assert base.action=="stopping"and outcome==('failed'if empty_drop else'delivered')
        assert p.stops==36 and p.enables==6
    stats={"test":"synthetic camera images, host serial protocol and simulated drives",
           "states":states,"commands":base.seq,"reports":packets,"host_phases":phases,
           "actuator_responses":p.acks,"outcome":outcome,
           "motor_control":p.r.fault,"synthetic_live_profile_rejected":True}
    if src.name!='example':
        stats.update(fixture=src.name,empty_pick=empty_pick,empty_drop=empty_drop,
                     motor_enables=p.enables,recipe=None if not base.plan else list(base.plan.values))
    if head:stats['absent_screw_image']=bad_in if empty_pick else bad_out
    print(src.name,outcome,p.acks,flush=True)
    return stats

def main():
    root=spec.ROOT
    live,tag=build.host();lib=C.CDLL(str(live))
    write(root/"verification"/"HostLoop.json",exercise(root/'vision'/'example',lib,tag))
    variants=[]
    for key in ('B99-S2','B99-FIO'):
        src=root/'vision'/key
        for args in ({},{'empty_pick':True},{'empty_drop':True}):
            variants.append(exercise(src,lib,tag,**args))
    write(root/'mechanical'/'B99'/'HostLoop.json',variants)
    samples=[]
    for key in ('P1','B99-S2','B99-FIO','C6'):
        cases=[{}]
        if key!='P1':cases.extend(({'empty_pick':True},{'empty_drop':True}))
        if key=='C6':cases.extend(({'empty_pick':True,'head':True},{'empty_drop':True,'head':True}))
        for args in cases:
            samples.append(exercise(root/'vision'/'E'/key,lib,tag,**args))
    assert len(samples)==12
    write(root/'verification'/'Q1Host.json',dict(
        scope='Simulated time. E optical samples, host plan_cycle, Q1-C screening and firmware plant. Deliberate emulated support acknowledgement, no controller, camera or motors connected. Empty flags indicate an adverse test frame. C6 checks lid or screw heads, not contents.',
        tests=samples))
if __name__=="__main__":main()
