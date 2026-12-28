"""Loose C6 loading kit. Remove both marked guides before attaching the crosspiece."""
from itertools import combinations
from functools import lru_cache
import numpy as np
from .beam import (OUT,WORK,FEET,AXIS,Obj,Part,RED,GOLD,STEEL,GRAPHITE,bench,carrier,
                   details,placed,write,export_step,pairs,move,offset,cyl,plate,cut,box,join,I)
from .geometry import bbox,props,valid,rz
from .beam_fit import gap,clearance
from .dock_jig import common
from .pcb_carrier import BOARD
from a350.vision import write as dump
FIX=OUT/'Loading'
POS={k:BOARD[k-1]for k in (1,4)}
@lru_cache(None)
def additional():
    # Spigot 3.2, positive shoulder at Z=0 on the PB1 boss. Thread
    # represented by the root body. The slot is visible above C62.
    guide=join(cyl(1.6,0.,11.5),cyl(1.225,-3.3,.5))
    guide=cut(guide,box(-2.,2.,-.32,.32,10.5,12.))
    pin=Part('GB8','临时导柱',guide,'SUS304','C7A552','车铣',
        'M3×0.5 长 3.3，模型小径示意。配 PB1 的 1、4 位。盖上后逐一换成 PN3 和 M3×12。')
    shoe=Part('GB9','量座装料底托',plate(152.,152.,8.,7.),'POM-C',RED,'CNC',
        '单独托住量座。装料时不放 GB1 和秤，底面放在独立平稳工作台上。')
    shoe.drill((0.,0.),54.)
    shoe.drill(pairs(60.,60.),11.)
    assert valid(pin.solid)and valid(shoe.solid)
    return [pin,shoe]
def parts(count=6):
    pin,base=additional()
    # Keep the GB1 datum convention: GB9 top and GB1 top share Z=8.
    hold=[Obj('GB9',base,I,'loading')]
    hold.extend(v for v in bench('C66','X+',False)if v.group=='seat')
    guide=[Obj('GB8-'+str(i),pin,offset(x,y,19.),'guide')for i,(x,y)in POS.items()]
    tall=carrier('C6'+str(count))
    frame=[];tray=[];blocks=[];lid=[];close={j:[]for j in range(1,5)};bridge=[]
    for a in tall:
        name=a.part.code
        if name=='PB1':frame.append(a)
        elif name=='C61':tray.append(a)
        elif name=='P14':blocks.append(a)
        elif name in ('C62','C63'):lid.append(a)
        elif a.key.startswith('Sample-PN3-'):close[int(a.key.split("-")[2][0])].append(a)
        else:bridge.append(a)
    assert len(frame)==len(tray)==1 and len(blocks)==count and len(lid)==5
    assert all(len(v)==2 for v in close.values())
    return hold,frame,guide,tray,blocks,lid,close,bridge
def build(count=6):
    hold,frame,pins,tray,blocks,lid,close,bridge=parts(count)
    a=hold+frame+pins
    b=a+tray+blocks
    c=b+lid+close[2]+close[3]
    d=[v for v in c if v.key!='GB8-1']+close[1]
    e=[v for v in d if v.key!='GB8-4']+close[4]
    return dict(Base=hold+frame,Guide=a,Empty=a+tray,Open=b,Pair=c,One=d,Closed=e,Finished=e+bridge)
def check(states):
    seen=set();contacts=[];gaps={}
    for name,seq in states.items():
        for v,w in combinations(seq,2):
            if not {v.group,w.group}.intersection(('guide','loading')):continue
            key=tuple(sorted((v.key,w.key)))
            if key in seen:continue
            seen.add(key)
            a,b=v.shape(),w.shape()
            d=gap(a,b);gaps[key]=d
            contacts.append([name,*key,round(d,7)])
    for label in ('GB8-1','GB8-4'):
        assert gaps[(label,'Sample-P01')]<1.e-6
        assert abs(gaps[(label,'Sample-C61')]-.20)<1.e-6
        assert abs(gaps[(label,'Sample-C62')]-.15)<1.e-6
    assert min(gaps.values())>=0.
    write(FIX/'Gaps.csv','state A B separation_mm'.split(),contacts)
    return len(contacts)
def access():
    hold,frame,pins,tray,blocks,lid,close,bridge=parts()
    tested=[];closest=(1.e6,'')
    def against(code,tips,rest,minimum=.01):
        nonlocal closest
        worst=(1.e6,'','')
        for a,shape in tips:
            for v in rest:
                b=v.shape()
                if clearance(bbox(shape),bbox(b))>worst[0]:continue
                dist=gap(shape,b)
                worst=min(worst,(dist,a,v.key))
        tested.append([code,len(tips)*len(rest),*worst[1:],round(worst[0],7)])
        assert worst[0]>minimum,(code,worst)
        closest=min(closest,(worst[0],code))
    for shift in (.03,.3,1.,2.5,5.,8.,12.,16.):
        def step(p):return [(v.key,move(v.shape(),offset(z=shift)))for v in p]
        against('tray-up-'+str(shift),step(tray),frame+pins+hold)
        against('lid-up-'+str(shift),step(lid),frame+tray+blocks+pins+hold)
        for v in pins:
            d=next(k for k in POS if v.key=='GB8-'+str(k))
            # Once unthreaded, withdraw vertically. The margin inside
            # the threaded bore is not a usable assembly tolerance.
            against(v.key+'-exit-'+str(shift),step([v]),lid+tray+blocks+close[2]+close[3])
    for k,(x,y)in POS.items():
        shaft=cyl(2.1,30.55,85.,x,y)
        head=cyl(8.5,67.,127.,x,y)
        tip=box(x-1.25,x+1.25,y-.25,y+.25,29.5,30.56)
        around=tray+lid+close[2]+close[3]+blocks
        against('slot-'+str(k),[('shaft',shaft),('handle',head),('blade',tip)],around)
        assert common(tip,pins[0 if k==1 else 1].shape())<.000001
    write(FIX/'Access.csv','action pairs A B nearest_mm'.split(),tested)
    return dict(states=len(tested),pairs=sum(r[1]for r in tested),nearest_mm=round(closest[0],6),at=closest[1])
def main():
    FIX.mkdir(exist_ok=True,parents=True)
    rows=[];bom=[]
    for p in additional():
        rows.append(export_step([(p.code,p.solid,p.color)],FIX/(p.code+'.step')))
        _,_,box_,kg=p.data
        bom.append([p.code,p.desc,2 if p.code=='GB8'else 1,p.material,p.method,
            *(box_[1]-box_[0]).round(4),round(kg*1000,6),p.note])
    states=build()
    stats=check(states)
    checks=access()
    for n in ('Open','Pair','Finished'):
        rows.append(export_step(placed(states[n]),FIX/('Load-'+n+'.step')))
    write(FIX/'Parts.csv','编号 名称 数量 材料 工艺 X Y Z 单重_g 说明'.split(),bom)
    write(FIX/'Readback.csv','file items solids volume reread status'.split(),rows)
    dump(FIX/'Fit.json',dict(scope='Loose loading on GB9, never on a scale or the arm. Temporary GB8 guides are replaced before the handle is fitted. No torque, slip, tolerance, optical or metrology qualification.',
        stages={n:len(o)for n,o in states.items()},distinct_pairs=stats,
        access=checks,thread_engagement=3.3,c61_radial=.2,c62_radial=.15,
        top_over_lid=3.,thread_under_pb1=1.2,pan_compatible=False))
    print(stats,checks)
if __name__=='__main__':main()
