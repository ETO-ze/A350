"""Inspect fitted and carry poses, service sequence, XY loads and weighing limits."""
from itertools import product
from dataclasses import replace
from .c6_issue import *
from .b99_checks import data,intersect,grip_probe,nearest_distance
from .wrist_parts import common,distance
from .balance_test import weights
from .balance_load import properties
from a350.balance import calculate

def static(a,f):
    d=data(a,f)
    selected=set(pickup_list(a))|set(opt.altered(a))|{'T13-L','T13-R','slide-L','slide-R'}
    other=[k for k in d if k not in selected]
    tests=0
    for key in sorted(selected):
        s,b=d[key]
        t,events=intersect(s,b,d,other)
        assert not events,(key,events)
        other.append(key);tests+=t
    return tests

def approach():
    a=carrier();f={'loadT1':offset(z=40.)}
    d=data(a,f)
    # Use unbroken Ø6 withdrawal probes. The centre two M3 heads
    # are captured on the loose beam before it is put over the lid.
    schedule=[]
    top={k for k in d if k.startswith(('PB2L','ID'))or k=='P02'}
    for t in a.screws:
        key=t['id'];v=a.items[key];H=v.world(f);x,y,z=H[:3,3]
        flip=H[2,2]<0
        if flip:step='预装提手';parts=top;r=2.95
        elif t['base']=='PB2L':step='固定横梁';parts=set(d);r=3.
        else:step='固定盒盖';parts=set(d)-top;r=3.5
        q=cyl(r,z-85. if flip else z,z if flip else z+85.,x,y)
        _,hits=intersect(q,bbox(q),d,sorted(parts-{key}))
        assert not hits,(key,hits)
        schedule.append([tag(key),step,x,y,round(z,5),'-Z'if flip else '+Z',r*2,85,'OK'])
    assert len(schedule)==10
    writecsv(D/'Access.csv','紧固点 操作 X Y Z_W01 批头方向 探针直径_mm 检查长_mm 结论'.split(),schedule)
    # Footprint sweeps with the beam removed. All shapes inserted from +Z.
    frame=d['P01'][0]
    top=op(BRepAlgoAPI_Common,frame,box(-60,60,-55,55,17.501,50))
    bottom=op(BRepAlgoAPI_Common,frame,box(-60,60,-55,55,14.8,50))
    assert valid(top,False)and valid(bottom,False)
    tray=plate(73.6,88.,72.,2.1,z=14.8)
    cover=plate(99.,99.,64.,3.6,z=25.)
    ears=plate(99.,99.,72.,3.5,z=17.501)
    heights={'C61_to_PB1':distance(tray,bottom),'C61_ears_to_posts':distance(ears,top),
             'C62_to_posts':distance(cover,top),'C62_to_PB2L':distance(d['C62'][0],d['PB2L'][0]),
             'P14_to_cover':distance(d['P14-3'][0],d['C62'][0])}
    # Axis-aligned prism with the actual cover scallops. Keep the conservative
    # broad rectangle as an entry limit as well.
    for y in ROWS:
        # Stop a few microns above the bearing floor and independently
        # check side clearance at the upper part of the full slot.
        q=plate(69.,12.,80.,2.,cy=y,z=16.351)
        assert common(q,d['C61'][0])<.0001
        inside=op(BRepAlgoAPI_Common,d['C61'][0],box(-40.,40.,-46.,46.,16.45,50.))
        prism=plate(69.,12.,80.,2.,cy=y,z=16.55)
        h=distance(inside,prism)
        heights['P14_to_wall']=min(h,heights.get('P14_to_wall',1e3))
    assert min(heights.values())>.3999,heights
    print('fit',heights,flush=True)
    return {k:round(v,5)for k,v in heights.items()}

def balance():
    results=[];reject=[];measurement=[]
    tare=1000*properties(carrier(0).items.values())[0]
    for count in (2,4,6):
        a=carrier(count)
        w,com,J=properties(a.items.values())
        g=w*1.e3
        net=g-tare
        assert max(abs(com[:2]))<.00001
        payload=[49.975 if abs(y)<count*7.2 else 0. for y in ROWS]
        for x,y in product((-1.8,0.,1.8),repeat=2):
            args=weights('C6',x,y,payload)
            resp=calculate(**args)
            assert resp['status']=='within_screen'and resp['enable_motion']is False,resp
            for k,loc in zip('XY',(x,y)):
                left,right=resp['reaction'][k]['range_mm']
                assert left<loc<right
            measurement.append([count,x,y,resp['status']])
        # Translations only. Opposite yaw, tilt and impact require a real
        # packing restraint. This bounds translation of all six nominal P14s.
        shift=[]
        for dx,dy,dz in product((-.50,.50),(-.40,.40),(0.,.65)):
            b=[replace(i,T=offset(dx,dy,dz)@i.T)if i.part.code=='P14'else i for i in a.items.values()]
            C=properties(b)[1]*1000.
            assert np.allclose(C-com*1000.,(net/g)*np.array([dx,dy,dz]))
            shift.append(C)
        S=np.array(shift)
        results.append([count,round(g,4),round(net,4),*(com*1000).round(6),*S.min(0).round(6),*S.max(0).round(6)])
    examples=[
        ('too many slots',0.,0.,[34.]*7,{}),('empty',0.,0.,[0.]*6,{}),
        ('negative',0.,0.,[20.]*5+[-1.],{}),('above single cell',0.,0.,[30.]*5+[50.],{}),
        ('uncertain cell',0.,0.,[.003]+[25.]*5,{}),('overload',0.,0.,[49.999]*6,{}),
        ('tare outside window',0.,0.,[20.]*6,dict(gross=230.0,x=[115.]*2,y=[115.]*2)),
        ('gross ceiling',0.,0.,[49.975]*6,dict(gross=409.3,x=[204.65]*2,y=[204.65]*2)),
        ('disagree',0.,0.,[35.]*6,dict(x=[157.]*2)),('uncertain CoM',1.9,0.,[30.]*6,{}),
        ('one end',0.,-36.*49./(49.+tare),[49.]+[0.]*5,{})]
    for reason,x,y,load,opts in examples:
        try:v=calculate(**{**weights('C6',x,y,load),**opts})
        except ValueError as e:reject.append([reason,str(e)])
        else:
            assert v['status']=='repeat' and not v['enable_motion'],v
            reject.append([reason,v['issues']+v['review']])
    writecsv(D/'Centre.csv','count gross_g net_g cx cy cz low_x low_y low_z high_x high_y high_z'.split(),results)
    write(D/'ScaleTests.json',dict(synthetic=measurement,invalid=reject,model_tare_g=round(tare,6),
         scope='Synthetic balance tests. C6 with paired centrally loaded P14 bars. Centre.csv coordinates referenced to grip shoulders. Extremes account for translations within CAD cells, not tilt, tolerances or impact.'))
    print('balance',len(measurement),len(reject),results[-1],flush=True)
def main():
    silent();balance()
    clear=approach()
    a=setup(fitted())
    f=state()
    v=data(a,f)
    gap=distance(v['C61'][0],v['Nest-T1-1'][0])
    assert abs(gap-1.80)<.0001,gap
    tests={}
    for desc,g in [('seated',f),('carrying',carrying())]:
        tests[desc]=static(a,g)
        print(desc,tests[desc],flush=True)
    hook=grip_probe(a)
    write(D/'Fit.json',dict(note='Body volume checks for changed parts in two poses. P14 insertion from +Z with crossbeam and lid removed. Screw axes for carrier install only. Nominal dimensions. No clamp preload or press fit verification.',
        count=len(a.items),fasteners=len(a.screws),carrier_fasteners=10,contacts_tested=tests,
        approach_mm=clear,case_to_WB1_mm=round(gap,5),hook=hook))
if __name__=='__main__':main()
