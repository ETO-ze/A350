"""Closed-form weighing checks, rail contact probes and negative examples."""
from itertools import product
import math
from a350.balance import ARM,BOXES,TESTS,NAMES,TARE,calculate
from a350.vision import write
from .export import writecsv
from .cal_block import D
from .geometry import cyl
from .assembly import assembly
from .grip import G,overlap
from .pcb_carrier import frame

def weights(name,x,y,payload):
    m=TARE[name]+sum(payload)
    a,b=ARM['B99'if name.startswith('B99')or name=='C6'else 'P1']
    return dict(setup=name,gross=m,load=payload,
                x=[m*(1-x/a)*.5,m*(1+x/a)*.5],
                y=[m*(1-y/b)*.5,m*(1+y/b)*.5],error_g=.01,error_mm=.15)
def contacts():
    # Bottom contacts at both nominal rail pairs for either measurement.
    # Require a full Ø3 flat with 0.5 mm extra radius on uninterrupted stock.
    results=[]
    A=assembly()
    for key,p in [('P1',A.parts['P01']),('B99',frame())]:
        a,b=ARM[key]
        for dx,dy in product((-1,1),repeat=2):
            x=a*dx;y=b*dy
            c=cyl(2.,0.,.5,x,y)
            expect=2*math.pi
            actual=overlap(p.solid,c)
            assert abs(actual-expect)<.00001,(key,x,y,actual)
            results.append([key,x,y,4.,.5,round(actual,6)])
    writecsv(G/'Pads.csv','family X_mm Y_mm probe_D_mm penetration_mm material_volume_mm3'.split(),results)
    return len(results)
def main():
    pads=contacts();nominal={};rejections=[]
    for k,name in enumerate(n for n in NAMES if n!='C6'):  # C6 has a separate dossier
        payload=([2.469,24.100,45.731,67.362][k:k+1] if name in BOXES else
                 [49.975]*(2*(TESTS.index(name)+1))if name in TESTS else [153.2])
        for x,y in product((-1.8,0.,1.8),repeat=2):
            v=weights(name,x,y,payload);r=calculate(**v)
            assert r['status']=='within_screen'and r['enable_motion']is False
            for j,true in zip('XY',(x,y)):
                lo,hi=r['reaction'][j]['range_mm']
                assert lo<true<hi and abs(true-r['reaction'][j]['estimate_mm'])<.00001
        nominal[name]=9
    for k,test,change in [
       ('bad setup',weights('P11',0,0,[0]),dict(setup='P13')),
       ('counts',weights('200g',0,0,[49.975]*4),dict(load=[49.975])),
       ('nonfinite',weights('P11',0,0,[0]),dict(gross=float('nan'))),
       ('unloaded point',weights('P11',0,0,[0]),dict(y=[0,133.508])),
       ('negative item',weights('P11',0,0,[0]),dict(load=[-.1])),
       ('zero support error',weights('P11',0,0,[0]),dict(error_mm=0.)),
       ('uncertainty',weights('P11',0,0,[0]),dict(error_g=-1.)),
       ('transposed',weights('P11',0,0,[0]),dict(load=[170.])),
       ('wrong blank',weights('P11',0,0,[0]),dict(gross=109.33,x=[54.665]*2,y=[54.665]*2)),
       ('inconsistent pairs',weights('P11',0,0,[0]),dict(x=[66.8]*2)),
       ('individual strip',weights('300g',0,0,[49.975]*6),dict(load=[49.945,49.99,49.98,49.98,49.98,49.98])),
       ('no payload',weights('B99-S2',0,0,[0]),{}),
       ('net over',weights('B99-FIO',0,0,[300.10]),{}),
       ('gross over',weights('P11',0,0,[281.]),{}),
       ('empty four pair',weights('P11-4',-8.15,0,[0]),{}),
       ('excess X',weights('P11',2.1,0.,[0.]),{}),
       ('Y includes tolerance',weights('B99-S2',0.,-1.91,[87.35]),{})]:
        try:r=calculate(**{**test,**change})
        except ValueError as e:
            rejections.append([k,'invalid input',str(e)])
        else:
            assert r['status']=='repeat' and r['enable_motion']is False,(k,r)
            rejections.append([k,'repeat',r['issues']+r['review']])
    assert len(rejections)==17
    result=dict(source='calculated, not scale measurements',pads=pads,synthetic=nominal,rejections=rejections)
    write(G/'ScaleTests.json',result)
    print(pads,'contacts,',sum(nominal.values()),'positions,',len(rejections),'invalid cases')
if __name__=='__main__':main()
