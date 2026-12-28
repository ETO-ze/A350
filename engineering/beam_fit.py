"""Reopen the weighing fixture. Check solid interference, support, and staged access."""
from itertools import combinations,product
from math import pi
import json
import numpy as np
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from .beam import (ROOT,OUT,WORK,FEET,SEATS,POSES,REFERENCE,DATUM,TIP_X,mode,bench,carrier,details,
                   support,Obj,Part,cyl,cut,move,offset,rz,bbox,props,write)
from .dock_jig import common
from .projection import read_step
from .geometry import sub
from .cal_block import VARIANTS
from .balance_load import builds
from .c6_load import samples
from .qc_request import read
from a350.vision import write as dump
KINDS=['C60','C62','C64','C66','Open','S2','FIO',*VARIANTS]
def gap(a,b):
    x=BRepExtrema_DistShapeShape(a,b)
    if not x.IsDone():raise ValueError('extrema failure')
    v=x.Value()
    if v<1.e-5:
        m=common(a,b)
        assert m<1.e-5,(m,bbox(a),bbox(b))
    return float(v)
def clearance(R,S):
    return np.linalg.norm(np.maximum(0.,np.maximum(R[0]-S[1],S[0]-R[1])))
def checks():
    # Unchanged internal pairs need not be repeated across rotations.
    # The carrier itself has separate issue tests. All new interfaces,
    # including each approximation to a fitted board, are included.
    trials=[];rows=[];full=0;direct=0;near={};touch=set()
    for kind in KINDS:
        for pose in POSES:
            objs=bench(kind,pose)
            arm=[x for x in objs if x.group=='carrier']
            kit=[x for x in objs if x.group!='carrier']
            group=mode(kind)
            U={e.key:(e.shape(),bbox(e.shape()))for e in objs}
            a=[(p,r)for p in kit for r in arm]
            first=kind==('C60'if group=='GB2'else'P11')
            b=list(combinations(kit,2))if first else[]
            n=0
            zmin=min(U[o.key][1][0,2] for o in arm)
            assert abs(zmin-14.5)<1.e-6
            contacts=[]
            for i,j in a+b:
                full+=1
                A,x=U[i.key];B,y=U[j.key]
                bound=clearance(x,y)
                if bound>1.01:continue
                separation=gap(A,B);direct+=1;n+=1
                labels=(i.key,j.key)
                if separation<1.e-5:
                    contacts.append(labels)
                    if j.group=='carrier':
                        assert i.key==group and j.key=='Sample-P01',labels
                    touch.add(labels)
                else:
                    if i.key!=group or j.key!='Sample-P01':
                        near[group]=min(near.get(group,(1.e5,)),(separation,*labels))
                if i.group!='carrier'and j.group=='carrier':
                    rows.append([kind,pose,*labels,round(separation,7)])
            assert (group,'Sample-P01')in contacts,(kind,contacts)
            if first:assert all(('GB4-'+str(i),'GB1')in contacts and
                ('GB6-'+str(i),'GB4-'+str(i))in contacts for i in range(1,4)),contacts
            trials.append([kind,pose,len(arm),len(a)+len(b),n,len(contacts),round(zmin,6)])
        print('passed',kind,full,direct,flush=True)
    write(OUT/'Checks.csv','sample toward_pan sample_items pairs exact_distances touch_pairs bottom_z'.split(),trials)
    write(OUT/'Near.csv','sample toward_pan fixture workpiece gap_mm'.split(),rows)
    return dict(trials=len(trials),pairs=full,direct=direct,distinct_contacts=sorted(touch),
                other_exact_pairs_minimum_among_candidates=near,intersections_over_1e_5_mm3=0)
def seat_checks():
    results=[];minwall=1.;lifts=0;minflat=1.e6
    for code,kind in [('GB2','C66'),('GB3','P11')]:
        base=carrier(kind)[0];origin=base.shape()
        seat=move(details()[code].solid,offset(z=8.))
        assert base.key=='Sample-P01'
        w,h,a,b=SEATS[code]
        # Check four Ø3 x 0.1 probes onto stock even after maximal
        # displacement within this small centring trial.
        for x,y,theta in [(0.,0.,0.),(.30,.30,0.),*product((.22,.38),(.22,.38),(-.06,.06))]:
            state=move(origin,offset(x,y)@rz(theta))
            assert common(seat,state)<1.e-5
            # The rim and the contact islands are isolated vertically.
            upper=cut(seat,cyl(200.,-1.,14.5001))
            d=gap(upper,state)
            if x:
                minwall=min(minwall,d);assert d>.14,(code,d)
            else:
                assert d<1.e-6
                for u,v in [(-w/2,DATUM[code]),(-w/2,-DATUM[code]),(TIP_X,-h/2)]:
                    assert abs(common(cyl(.08,14.8,15.8,u,v),upper)-np.pi*.08**2/2)<.00015
            t=[]
            for u,v in product((-a,a),(-b,b)):
                probe=cyl(1.5,14.5,14.6,u,v)
                z=common(probe,state)
                minflat=min(z,minflat)
                assert abs(z-pi*1.5**2*.1)<1.e-6,(code,u,v,z)
                t.append(round(z,7))
            results.append([code,x,y,theta,round(d,7),*t])
        for pose in POSES:
            plate=details()['GB1'].solid
            tray=move(seat,rz(POSES[pose]))
            for z in (0.,.01,.25,1.,2.,2.6,3.6):
                obj=move(tray,offset(z=z))
                d=gap(plate,obj)
                if z:assert d>=min(z,.059)-1.e-5
                else:assert d<1.e-6
                lifts+=1
        # There is no rim undercut. Translation upwards increases
        # separation at the bottom and never increases wall overlap.
        for z in (.05,.5,1.6,3.,10.,15.):
            assert gap(seat,move(origin,offset(.30,.30,z)))>.04
        for d in [.3,.20,.10,.05,.01]:assert gap(seat,move(origin,offset(d,d)))<1.e-6
    write(OUT/'Pads.csv','seat dx dy yaw wall_gap_mm A_mm3 B_mm3 C_mm3 D_mm3'.split(),results)
    return dict(nominal_bottom_trial=len(results),pad_probes=len(results)*4,
                smallest_insertion_gap_mm=round(minwall,7),support_min_mm3=round(minflat,8),
                seat_lift_cases=lifts,rotation_at_lift_mm=3.6,pilot_clear_mm=round(3.6-2.6,3))
def records():
    massrows=[];top=0.;low=1.e6
    pan=details()['GB6'].data[-1]*1000.
    def log(kind,pose,extra,xyz):
        nonlocal top,low
        a=bench(kind,pose,False)
        b=[v for v in a if v.group in ('seat','beam')]
        f=support(b)
        z=rz(POSES[pose])[:3,:3]@xyz
        M=np.array([[1.,*p]for p in FEET]).T
        load=f+np.linalg.solve(M,extra*np.r_[1.,z[:2]])
        assert min(load)>0.
        top=max(top,load[2]+pan);low=min(low,*load)
        return [extra,*xyz[:2],*f,*load,load[2]-f[2],load[2]+pan]
    all_cases=[*(('P11',k,b)for k,_,b in builds()if not k.startswith('B99')),
        ('S2','B99-centred',list(builds())[-1][2]),
        *(('C66',k,b)for k,_,b in samples())]
    for kind,tag,(kg,c,J)in all_cases:
        for pose in POSES:
            values=log(kind,pose,kg*1000,c*1000)
            massrows.append([mode(kind),tag,pose,*np.round(values,7)])
    # Additional bounding trials at ±2 mm for the two plates and
    # the declared gross screening ceiling. Simultaneously vary both axes.
    for k in ['P11','C66']:
        for x,y in product((-2,2),repeat=2):
            for pose in POSES:
                massrows.append([mode(k),'corner',pose,*np.round(log(k,pose,409.3,(x,y,0.)),7)])
    # Empty bridge, calibration visitor is Ø38, centered on each mark.
    # Circle is away from all through features and sits fully on the deck.
    raw=details()['GB1'].solid
    for p in REFERENCE:
        full=common(raw,cyl(19.,7.9,8.,*p))
        assert abs(full-19.*19.*pi*.1)<.00001,(p,full)
        for mass in [100.,200.,400.]:
            massrows.append(['bare','REF','X+',*np.round(log(None,'X+',mass,(*p,0.)),7)])
    write(OUT/'Reactions.csv',('seat sample towards_pan mass_g x_mm y_mm L1_empty_g L2_empty_g R_empty_g '
        'L1_g L2_g R_g indicated_change_g indicated_with_puck_g').split(),massrows)
    return dict(trials=len(massrows),pan_incl_puck_max_g=round(top,7),min_support_g=round(low,7))
def verify():
    checks0=[]
    for code,part in details().items():
        obj=read_step(WORK/(code+'.step'))
        delta=abs(props(obj)[0]-part.data[0])
        assert delta<.0001 and abs(bbox(obj)-part.data[2]).max()<1.e-6
        checks0.append([code,round(delta,9)])
    for row in read(OUT/'Readback.csv')[1:]:
        assert row[-1]=='PASS'
    return checks0
def main():
    r=dict(scope='Nominal CAD pairs against the fixture. No internal sample clearances, flex, friction, tolerance stack, repeatability or metrology approval. Right-hand instrument is an envelope only.',
        reread=verify(),pads=seat_checks(),reactions=records(),contacts=checks())
    print(r['pads'],r['reactions'],flush=True)
    dump(OUT/'Fit.json',r)
if __name__=='__main__':main()
