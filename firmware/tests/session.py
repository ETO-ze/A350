"""Test the real host sequencer, parser, vision and firmware core at virtual time."""
from .plant import Plant,C,Mode
from firmware import build
from a350 import spec
from a350.live import Session
from a350.transport import Receiver
from a350.teaching import replay,learn,frames,check_live
from a350.vision import inspect,read,write
from a350.__main__ import demo
import json

def main():
    root=spec.ROOT
    src=root/"vision"/"example"
    cal=read(src/"Synthetic.json")
    rec=learn(cal,frames([src/"Output.png"]))
    try:check_live(cal,rec,{"emulated":True})
    except ValueError:pass
    else:raise AssertionError("synthetic camera admitted")
    live,tag=build.host()
    p=Plant(C.CDLL(str(live)),tag);base=Session(tag,cookie=350)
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
            result,j=replay(cal,rec,frames([src/"Input.png"]*3),scale=2)
            assert result["recipe"]["index"]==3 and j
        if prev=="verify":
            result=inspect(cal,frames([src/"Output.png"]*3),after=3)
        command=base.advance(report,result,released=prev=="supported")
        if command:p.lib.cmd(command)
    else:raise AssertionError("did not finish")
    assert base.action=="stopping" and base.end_status["status"]=="delivered"
    assert p.r.fault=="STOP"and not any(m.on for m in p.m)
    assert p.stops==36 and p.enables==6
    stats={"test":"synthetic camera images, host serial protocol and simulated drives",
           "states":states,"commands":base.seq,"reports":packets,"host_phases":phases,
           "actuator_responses":p.acks,"outcome":base.end_status["status"],
           "motor_control":p.r.fault,"synthetic_live_profile_rejected":True}
    print(stats)
    write(root/"verification"/"HostLoop.json",stats)
if __name__=="__main__":main()
