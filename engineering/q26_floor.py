"""P0-LOW assembly. Original W01 holes and D01. Two customer parts."""

from itertools import combinations
import math
import sys
import numpy as np
from .q26_trough import HERE,CACHE,Y0,Z1,runs,original,rgb,put,report
from .comb_step import sweep
from .geometry import (Part,XP,box,cyl,join,cut,rect,move,offset,socket,
                       bbox,sub,valid,pairs,props,STEEL)
from .export import export_step,writecsv,silent,adaptive_volume
from .wrist_parts import distance,common

X=-294.
W=15.
FRONT=Y0+36.
GROUP=offset(X,Y0,0.)
HOLES=pairs(9.,17.5)
BOLTS=[(-299.-X,36.),(-235.-X,36.)]
RADIUS=12.50
SPACER=16.
CAP=16.
COUNTER=3.50


def parts():
    # +Y side hooks over the 10 mm D01 base; its support is the D01 top,
    # leaving .8 mm to the deck. No nonflat feet may lift the tool stand.
    core=move(cyl(RADIUS,-28.,28.,0.,Z1),XP)
    bed=rect(-W,W,-22.,22.,2.5,.8,Z1)
    # A round end adjacent to the D02 pillar and two radiused inside
    # transitions are cut with the profile. Local +Y points at D01.
    foot=rect(-305.5-X,-228.5-X,16.,42.5,6.5,10.,SPACER)
    raw=join(cut(bed,core),foot)
    lower=Part('Q26L','P0 低位线托',raw,'6061-T6','3E4D54','CNC',
       'D01 上方搭耳厚 6。槽口与端部倒圆去毛刺，合盖不得挤压管线。耳座底面磨平。')
    lower.drill(BOLTS,5.5,start=SPACER,depth=6.,through=True,note='与左侧 D01 共用原前排 M5 孔。')
    lower.drill(HOLES,tap=3,depth=12.,note='有效牙 ≥9，底孔深 12。')
    top=cut(rect(-W,W,-22.,22.,2.5,Z1,Z1+CAP),core)
    upper=Part('Q26M','P0 低位线盖',top,'6061-T6','A41628','CNC',
       '配下托合镗 Ø25。两端 R0.5，槽壁抛光，分缝处去毛刺。')
    upper.drill(HOLES,3.4,cb=6.50,cd=COUNTER)
    return lower,upper


def hardware():
    lo,hi=parts()
    yield lo.code,lo,GROUP
    yield hi.code,hi,GROUP
    for i,(x,y)in enumerate(BOLTS,1):
        yield 'Low-Base-'+str(i),socket(5,25),GROUP@offset(x,y,SPACER)
    for i,(x,y)in enumerate(HOLES,1):
        yield 'Low-Cap-'+str(i),socket(3,20),GROUP@offset(x,y,Z1+CAP-COUNTER)


def issue():
    silent()
    quantities=[]
    holes=[]
    done=[]
    for p in parts():
        v,c,b,m=p.data
        quantities.append([p.code,p.desc,1,p.material,p.method,*np.ptp(b,axis=0).round(5),round(m*1000.,5),
                          round(m*1000.,5),p.code,p.note])
        for i,h in enumerate(p.holes,1):
            holes.append([p.code,i,*np.round(h.p,6),*h.normal,h.diameter,h.depth,
                        f'M{h.tap:g}'if h.tap else '',h.cb or '',h.cb_depth or '','通'if h.through else '盲',h.note])
        done.append(export_step([(p.code,p.solid,p.color)],HERE/(p.code+'.step'),adaptive=True))
    put('Parts','code description qty stock process X Y Z g total_g instances detail',quantities)
    put('Holes','code index X Y Z nx ny nz nominal_drill_mm depth_mm thread cb_mm cb_depth_mm kind detail',holes)
    items=[(k+'_'+p.code,move(p.solid,g),p.color)for k,p,g in hardware()]
    near=[]
    for (a,u,c),(b,v,d)in combinations(items,2):
        gap=distance(u,v)
        if gap<1.e-6:
            volume=common(u,v)
            assert volume<.0001,(a,b,volume)
            near.append([a,b,round(volume,8)])
    assert len(near)>=7
    bolts=[]
    for k,p,m in list(hardware())[2:]:
        x,y,z=m[:3,3]
        if 'Base'in k:
            assert x in (-299.,-235.) and y==-81.
            grip=6.+10.
            mount='W01E'
            n=25.
            bore=16.
        else:
            grip=CAP-COUNTER
            mount='Q26L'
            n=20.
            bore=12.
        assert n-grip<bore
        bolts.append([k,p.code,x,y,z,mount,n,grip,n-grip,bore])
    put('Bolts','id part X Y Z_underhead target length_mm grip_mm engagement_mm drill_depth_mm',bolts)
    done.append(export_step(items,HERE/'P0-Saddle.step',adaptive=True))
    put('Hardware','file items solids volume_mm3 reread_mm3 check',done)
    print('saddle',done,near,flush=True)


def curves():
    silent()
    raw=[]
    log=[]
    areas=[]
    for k,t in runs().items():
        name=k if k!='C01'else'P0-C01-A'
        print('pipe',name,len(t.cs.x),flush=True)
        s,v,volume=sweep(t)
        assert len(list(sub(s)))==1
        measure=adaptive_volume(s)
        delta=measure/volume-1.
        assert abs(delta)<.00020,(name,measure,volume,delta)
        areas.append([name,round(volume,6),round(measure,6),round(delta*1.e6,4)])
        raw.append((name,s,rgb(k)))
    log.append(export_step(raw,HERE/'P0-Low.step',adaptive=True))
    assert len(areas)==log[0][1]==log[0][2]==22
    put('Pipes','id arc_area_mm3 solid_mm3 difference_ppm',areas)
    put('PipesRead','file items solids volume_mm3 reread_mm3 check',log)
    print('P0',log,flush=True)


if __name__=='__main__':
    HERE.mkdir(exist_ok=True,parents=True)
    if len(sys.argv)==1 or 'parts'in sys.argv:issue()
    if len(sys.argv)==1 or 'pipes'in sys.argv:curves()
