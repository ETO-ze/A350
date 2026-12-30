"""Loose-piece metrology. No end effector, machine or pressure-related parts."""
from itertools import combinations
import json
from pathlib import Path
import numpy as np
from .geometry import (Part,rect,cyl,tube,cut,join,box,move,offset,rx,YP,
                       STEEL,bbox,sub,props,pairs)
from .qc_request import read,write,sha
from .q26_exchange import PATH,HOME
from .export import export_step,export_stl,adaptive_volume,silent
from .projection import read_step
from .wrist_parts import distance,common
from .dock_jig import POS,REF,WORK

OUT=PATH/'Gauge'
H=10.
LEVEL=14.8
RISE=68.
REACH=1.55
CHECKS={**POS,'TD':(0.,-20.),**REF}
WIDTH={k:(6.8 if k in POS else 4.5 if k=='TD'else 3.4)for k in CHECKS}
HEIGHT={k:(7.75 if k in POS else 3. if k=='TD'else 0.)for k in CHECKS}
PADS=pairs(19.,23.75)


def make():
    # Inside the *new* socket, not JG1's lip. Open centre allows cleaning.
    J=Part('Q26J','测量环',tube(24.85,13.45,0.,H),'SUS304',STEEL,'车铣',
       '环厚 10.00 ±0.02。上下端面磨平并逐孔标定。用于 Q26A 散件。')
    for key,p in CHECKS.items():
        J.drill(p,WIDTH[key],start=H,depth=H,through=True,note=key)
    # Contact islands are coplanar. The -Y side remains open. Pad faces
    # are away from through pockets, and the opposite feet clear the ears.
    v=cut(rect(-29.,29.,-30.,30.,4.,-12.,-2.),
          rect(-21.,21.,-21.,21.,4.,-14.,-1.))
    raw=[v]
    for x,y in PADS:raw.append(cyl(2.25,-2.25,0.,x,y))
    for sign in (-1.,1.):
        x=sign*27.
        raw.extend([rect(x-3.,x+3.,-27.,27.,1.5,-64.5,-11.),
                    rect(x-10.,x+10.,-34.,34.,3.,-RISE,-64.)])
    # Build with the soles on the z=0 print plane.
    V=Part('Q26V','散件开口托座',move(join(*raw),offset(z=RISE)),'PA12','455165','SLS',
        '四圆台找平。放在平板上，只托散件，勿装上机。打印文件以 mm 为单位。')
    return J,V


def fitted(k):
    rows=read(HOME/'Index.csv')[1:]
    block=list(sub(read_step(HOME/(k+'.step'),one=False)))
    m={}
    F=np.linalg.inv(offset(y=75.3)@YP)
    for (_,name,*_),v in zip([r for r in rows if r[0]==k],block,strict=True):
        m[name.split('_')[0]]=move(v,F)
    parts=dict(Q26A=m[k+'-S'],QDP=m[k+'-D'])
    for j,key in enumerate(POS,1):parts[key]=m[k+f'-S.{j:02d}']
    return parts


def run():
    silent()
    OUT.mkdir(exist_ok=True,parents=True)
    issued=[]
    J,V=make()
    info=[]
    for p in J,V:
        v,_,b,m=p.data
        assert (b[0,2]>=-.00001)
        issued.append(export_step([(p.code,p.solid,p.color)],OUT/(p.code+'.step'),adaptive=True))
        info.append([p.code,p.desc,1,p.material,p.method,*np.ptp(b,axis=0).round(5),round(m*1000,5),p.note])
    stl=export_stl(V,OUT/'Q26V.stl')
    contact=[]
    record=[]
    push=read_step(WORK/'JG4.step')
    A=read_step(PATH/'STEP/Q26A.step')
    b1,b2=fitted('T1'),fitted('T2')
    for k,v in b1.items():
        for q in ([b2[k],A]if k=='Q26A'else[b2[k]]):
            assert abs(bbox(v)-bbox(q)).max()<.00001
            assert abs(common(v,q)-adaptive_volume(v))<.0001
    for j,(x,y)in enumerate(PADS,1):
        mask=cyl(2.25,0.,.15,x,y)
        assert abs(common(mask,A)-adaptive_volume(mask))<1.e-5
        contact.append([j,x,y,4.5,.15,round(common(mask,A),5)])
    base={k:b1[k]for k in ('Q26A','QDP')}
    base.update(Q26J=move(read_step(OUT/'Q26J.step'),offset(z=LEVEL)),
                Q26V=move(read_step(OUT/'Q26V.step'),offset(z=-RISE)))
    pairs_all=[]
    for k,(x,y)in CHECKS.items():
        subass=base.copy()
        if k in POS:
            subass[k]=b1[k]
            subass['JG4']=move(push,offset(x,y,REACH))
        reach=LEVEL+HEIGHT[k]
        subass['indicator']=cyl(.5,reach,43.,x,y)
        hits=[]
        free=999.
        for (a,v),(b,u)in combinations(subass.items(),2):
            dist=distance(v,u)
            vol=abs(common(v,u))if dist<1.e-6 else 0.
            assert vol<1.e-5,(k,a,b,vol)
            pairs_all.append([k,a,b,round(dist,7),round(vol,8)])
            if b=='indicator':
                if dist<.00001:hits.append(a)
                else:free=min(free,dist)
        wanted=k if k in POS else'QDP'if k=='TD'else'Q26A'
        assert hits==[wanted]and free>=1.,(k,hits,free)
        record.append([k,wanted,round(x,6),round(y,6),WIDTH[k],H,round(H-HEIGHT[k],4),HEIGHT[k],round(free,5)])
        if k=='TM1':
            palette=dict(Q26J='AAAEB1',Q26A='BE8938',Q26V=V.color,indicator='9F1627',JG4='EAEAEA')
            issued.append(export_step([(n,move(body,offset(z=RISE)),palette.get(n,'525865'))for n,body in subass.items()],
                                       OUT/'Q26-Setup.step',adaptive=True))
    write(OUT/'Pairing.csv','station A B gap_mm volume_mm3'.split(),pairs_all)
    write(OUT/'Contact.csv','pad u v diameter witness_depth overlap_mm3'.split(),contact)
    write(OUT/'Probe.csv','id target u v opening H depth projection min_other_gap'.split(),record)
    write(OUT/'Readback.csv','file items bodies volume_mm3 readback_mm3 check'.split(),issued)
    write(OUT/'Parts.csv','part description qty material process X Y Z g note'.split(),info)
    report=dict(fixture='Q26J + Q26V + existing JG4. Loose parts only. No machine.',
      probe_readings=len(record),pairs=len(pairs_all),parts=len(info),installed=False,samples=0,
      push_sha256=sha(WORK/'JG4.step'),stl_triangles=stl[0],stl_mm3=float(stl[1]),stl_closed=True,
      nominal_only=True)
    (OUT/'Evidence.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
    print(report)


if __name__=='__main__':run()
