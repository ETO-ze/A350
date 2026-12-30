"""Machining datums. Re-open each supplied single body.

Probe bore openings, shoulder lands and remaining material under
counterbores from the exported solids, not the hidden-line views.
"""
from pathlib import Path
import csv,json,math,re
from tempfile import TemporaryDirectory
from collections import Counter
import numpy as np
from .qc_request import write,sha
from .q26_exchange import PATH
from .q26_gauge import OUT as MET
from .tooling import cone
from .geometry import (STEEL,HEAD,move,sub,join,tube,cyl,rx,ry,offset,bbox,
                       Part,valid,props)
from .export import adaptive_volume,export_step,silent
from .projection import read_step,model
from .wrist_parts import common

SHOP=PATH/'Drawing'
SERIES='Q26A Q26B Q26C Q26D QDP Q26E Q26F Q26G Q26H Q26K Q26L Q26M Q26P Q26S Q26U Q26J Q26V'.split()


def pin():
    # Detail of QDP, nominal mid-tolerance dimensions. Parent has a smooth
    # 2.998 mm fit envelope, disjoint B-reps do not capture a press fit.
    h=join(cone(1.3525,1.5025,0.,.15),cyl(1.5025,.15,4.72),
           cone(1.5025,1.4975,4.72,4.82),cyl(1.4975,4.82,7.70),
           cone(1.4975,1.1975,7.70,8.))
    return Part('QDP','双径定位销',h,'C45',STEEL,'车磨','选择配合。装配包络简化。实配配对号优先。')


def data(p):
    with Path(p).open(encoding='utf-8-sig',newline='')as fp:return list(csv.DictReader(fp))


def step(k):
    if k=='QDP':return SHOP/'QDP.step'
    if k in ('Q26J','Q26V'):return MET/(k+'.step')
    if k in ('Q26L','Q26M'):return PATH/'Low'/(k+'.step')
    return PATH/'STEP'/(k+'.step')


def rows():
    table={r['code']:r for b in (PATH,PATH/'Low')for r in data(b/'Parts.csv')}
    table.update({r['part']:{**r,'code':r['part'],'stock':r['material'],'detail':r['note']}for r in data(MET/'Parts.csv')})
    p=pin()
    table[p.code]=dict(code=p.code,description=p.desc,qty=2,stock=p.material,detail=p.note,
                       process=p.method,g=round(p.data[3]*1000,6),X=3.005,Y=3.005,Z=8.)
    assert set(table)==set(SERIES)
    return {k:table[k]for k in SERIES}


def drills():
    holes={k:[]for k in SERIES}
    for src in (PATH,PATH/'Low'):
        for h in data(src/'Holes.csv'):holes[h['code']].append(h)
    for i,r in enumerate(data(MET/'Probe.csv'),1):
        holes['Q26J'].append(dict(code='Q26J',index=str(i),X=r['u'],Y=r['v'],Z='10',nx='0',ny='0',nz='1',
          nominal_drill_mm=r['opening'],depth_mm='10',thread='',cb_mm='',cb_depth_mm='',kind='通',detail=r['id']))
    for k,v in holes.items():assert list(map(lambda r:int(r['index']),v))==list(range(1,len(v)+1)),k
    return holes


FACES={(0,0,1):('+Z',rx(180.)),(0,0,-1):('-Z',rx(0.)),
       (0,1,0):('+Y',rx(90.)),(0,-1,0):('-Y',rx(-90.)),
       (1,0,0):('+X',ry(-90.)),(-1,0,0):('-X',ry(90.))}


def inspect(k,a,h):
    n=int(h['index'])
    x,y,z=[float(h[t])for t in 'XYZ']
    face,r=FACES[tuple(int(h['n'+u])for u in 'xyz')]
    m=offset(x,y,z)@r
    d,dep,cb,cd=[float(h[t]or 0)for t in ('nominal_drill_mm','depth_mm','cb_mm','cb_depth_mm')]
    def overlap(v):return abs(common(a,move(v,m)))
    core=overlap(cyl(d/2-.01,.001,dep-.001))
    flat=''
    if h['kind']=='盲':
        if k=='Q26A'and n in (8,9):v=tube(2.6,1.5,dep+.015,dep+.115)
        else:v=cyl(d/2-.13,dep+.015,dep+.115)
        flat=round(overlap(v)/adaptive_volume(v),6)
    elif k!='Q26F':
        # Require an unobstructed exit just beyond the modeled material.
        core+=overlap(cyl(d/2-.01,dep-.01,dep+.15))
    seat=''
    test=''
    if cb:
        thread={6.2:3,6.5:3,9.6:5,8.2:4,11.6:6,4.6:2}[cb]
        core+=overlap(cyl(cb/2-.01,.001,cd-.001))
        v=tube(HEAD[thread]/2-.02,d/2+.025,cd+.01,cd+.11)
        seat=round(overlap(v)/adaptive_volume(v),6)
        test=round(cd-thread,4)
    assert core<.00001,(k,n,'obstructed',core)
    return [k,n,face,round(core,8),flat,seat,test]


def pin_export():
    """Rebuilding projections must not invalidate an unchanged drawing and shop kit."""
    dest=step('QDP')
    def body(path):
        return re.sub(rb"(?m)^(FILE_NAME\('[^']*',')\d\d\d\d-\d\d-\d\dT\d\d:\d\d:\d\d(')",rb'\1\2',path.read_bytes(),count=1)
    with TemporaryDirectory(dir=SHOP)as tmp:
        temp=Path(tmp)/dest.name
        rec=export_step([('QDP',pin().solid,STEEL)],temp,adaptive=True)
        if not dest.exists() or body(temp)!=body(dest):
            temp.replace(dest)
    return rec


def run():
    silent();SHOP.mkdir(exist_ok=True,parents=True)
    rec=pin_export()
    write(SHOP/'Pin.csv','file items bodies volume_mm3 readback_mm3 result'.split(),[rec])
    items=rows();holes=drills()
    projections=[];check=[];marks=[]
    for k,r in items.items():
        a=read_step(step(k));v=adaptive_volume(a)
        b=bbox(a)
        assert abs(np.ptp(b,axis=0)-np.array([r[n]for n in 'XYZ'],float)).max()<.001,k
        q=model(step(k))
        views=q['views']
        for h in holes[k]:
            fact=inspect(k,a,h);check.append(fact)
            if any(val!=''and val<.999 for val in fact[4:6]):marks.append(fact)
        projections.append([k,'tool'if k in ('Q26J','Q26V')else'part',*b.ravel().round(6),
              round(v,5),len(holes[k]),*[len(views[n]['s'])for n in 'TFRI'],sha(step(k))])
        print(k,len(holes[k]),len(marks),flush=True)
    write(SHOP/'Geometry.csv','code role X0 Y0 Z0 X1 Y1 Z1 mm3 holes top front right iso sha256'.split(),projections)
    write(SHOP/'Probes.csv','code index face common_mm3 floor_fraction seat_fraction head_below_mm'.split(),check)
    print('projections',len(projections),'holes',len(check),'review',marks,flush=True)


if __name__=='__main__':run()
