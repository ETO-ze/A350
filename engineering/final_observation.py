"""Can the available signals distinguish load, cable and pressure faults?
Read-only count of observability classes, plus negative tests against host C.
The supplementary channels are model assumptions, not installed equipment.
"""
from .final_sil import library,ToolPlant,Mode
from .final_model import *
from firmware.tests.q26 import CLOSED,OPEN,VAC
from .final_vac_faults import series
from itertools import product

def unused(lib,tag):
    rows=[]
    for i,bit in [(6,CLOSED),(7,OPEN),(67,CLOSED|OPEN)]:
        for phase in ['verify_grip','place_arc']:
            p=ToolPlant(lib,tag);p.go(2);p.before(phase,2,6)
            before=p.r.tick
            check(p.r.fio&VAC and not p.r.fio&(CLOSED|OPEN),'T2 base')
            p.substitute=lambda f,d:(f|bit,d)
            p.advance()
            check(p.r.mode==Mode.TRIPPED and p.r.fault=='INPUT' and p.r.outputs==0,'T2 alternative pin',i)
            rows.append(dict(MT2=i,actual_mask=bit,phase=phase,mode=p.r.mode.name,fault=p.r.fault,ticks=p.r.tick-before))
    return rows

def main():
    verify();lib,tag=library()
    first=unused(lib,tag)
    table('Control/SparePins.csv',first)
    rows=[]
    # Channels A and B. 1: physically useful sealing under the supported
    # object. A blocked pressure port holds vacuum upstream after lip loss.
    # A new sensor is only ideal if it is downstream of the blockage.
    for a,b,ba,bb,wa,wb in product((0,1),repeat=6):
        sa=bool(a or ba or wa);sb=bool(b or bb or wb)
        useful=bool(a and b);old=series(sa,sb)
        rows.append(dict(seal_A=a,seal_B=b,blocked_after_A=ba,blocked_after_B=bb,
            welded_A=wa,welded_B=wb,PS6A=int(sa),PS6B=int(sb),IN6=int(old),
            both_useful=int(useful),false_ready=int(old and not useful),separate_old_with_AND=int(sa and sb),
            additional_ideal_local_both=int(old and a and b)))
    check(all(x['IN6']==x['separate_old_with_AND']for x in rows),'logic')
    table('Control/SignalStates.csv',rows)
    object_states=[]
    # Pressure may be locally high while supported by an unintended surface
    # or blocked at a sensor. Pressure does not identify the actual workpiece.
    for pa,pb,present,local_a,local_b in product((0,1),repeat=5):
        fixture_behind=pa and pb and local_a and local_b and not present
        object_states.append(int(fixture_behind))
    doc=json.loads((ROOT/'mechanical/C6/Vision.json').read_bytes())
    trials=doc['lid_trials']
    false_seen=[k for k,v in trials.items()if v['pass_appearance']]
    check(set(false_seen)=={'InWeight1','InWeight3','OutWeight1','OutWeight3','NoContent'},'camera observability')
    check(len(doc['park_rays'])==4 and all(not x['blocked']for x in doc['park_rays']),'coverage')
    table('Control/Lid.csv',[dict(trial=k,appearance='accepted'if v['pass_appearance']else'rejected',
                       stage=v.get('stage','unobservable'))for k,v in trials.items()])
    result=dict(series_combinations=len(rows),series_false_ready=sum(z['false_ready']for z in rows),
        useful_detected=sum(z['both_useful']and z['IN6']for z in rows),
        replacing_series_by_software_AND_changes=0,additional_lip_sensor_is_conditional=True,
        pressure_true_object_absent_counterexample=bool(sum(object_states)),
        spare_pin_trials=len(first),current_firmware_rejected=len(first),visual_lid_trials=len(trials),
        accepted_unseen_load_cases=false_seen,park_casts=sum(v['casts']for v in doc['park_rays']),
        scope='Enumerated binary counterexamples only. The cases overlap and counts are not probabilities. No actual sensors, object detection, pressure network or signal propagation. Local sensing can also miss covered or obstructed ports. Test independent object presence and retention.',
        sources={'mechanical/C6/Vision.json':filehash(ROOT/'mechanical/C6/Vision.json')})
    data('Control/Observation.json',result)
    print('unused T2 inputs rejected',len(first),'masked truth states',result['series_false_ready'],'appearance cases',len(trials))
if __name__=='__main__':main()
