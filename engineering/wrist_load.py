"""Q1-B arm. Compare every original R1 case on the changed last link."""
from . import reactions
from .station import build_station
from .wrist import nominal,s
from .flex_pack import D
import json
from a350.vision import write

def run():
    d=D/'Loads'
    a=build_station()
    def m6():return sum(t.part.data[3]for t in a.items.values()if t.group=='6')
    initial=m6()
    nominal(a)
    du=round(1000*(m6()-initial),6)
    assert 47.<du<48.,du
    reactions.main(a,d)
    p=d/'Summary.json'
    report=json.loads(p.read_text(encoding='utf8'))
    base=json.loads((reactions.OUT/'Summary.json').read_text(encoding='utf8'))
    report.update(hardware='Q1-B. A62Q, Q61-63, fasteners and two 10 g inline pairs. Unchanged lumped wire masses. M01 mass and pressure parts still provisional.',
        extra_J6_g=du)
    for k,v in report['axes'].items():
        v['delta_edge_scaled_Nm']=round(v['edge_scaled_Nm']-base['axes'][k]['edge_scaled_Nm'],6)
        v['delta_peak_Nm']=round(v['peak_Nm']-base['axes'][k]['peak_Nm'],6)
    write(p,report)
    print('delta',du,report['axes']['J2'])
if __name__=='__main__':run()
