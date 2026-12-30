"""Join the YT1 PCB, isolated harness, tool-side wiring, and FIO terminals.

Only net centrelines are calculated. Terminal insertion, jacket set-back,
strain allowances, manufacturing and measurement tolerances require samples.
"""
import csv
import io
import json
import hashlib
from pathlib import Path
import math
import numpy as np
from a350 import q26 as cli
from .q26_tail import wire_specs,MID,PA,HUB,ENTRY,TAIL,INKS,PCB
from .q26_test import exercise

OUT=cli.YT/'Wiring'
DRIVE=cli.HOME/'assembly/Drive/Lines.csv'
INSTALL=cli.HOME/'mechanical/Interface/Q26/Installation.csv'
PADS=cli.YT/'Documents/Pads.csv'
COLOR=dict(zip([*cli.COLOR,'BK'],list('白棕绿黄灰粉蓝红黑')))
GFX=dict(zip([*cli.COLOR,'BK'],[*INKS,'212638']))
DATA=[('1404178','Phoenix Contact',1,'ET','1.5 m 直头 8 芯 M8 A 公，保留模压头，另一端配作',
       'https://www.phoenixcontact.com/en-us/products/sensoractuator-cable-sac-8p-m-8ms-15-pur-1404178'),
      ('D-M9PV','SMC',2,'DSC DSO','PNP 直角出线，带线。原厂槽位、调节量和布线需合样。',
       'https://www.smcworld.com/catalog/New-products-en/mpv/es100-111-motorless/data/es100-111-motorless.pdf#page=96')]
PA_SRC='https://www.jst-mfg.com/product/pdf/eng/ePA-F.pdf#page=6'
for s,n in enumerate((8,3,4),1):
    DATA.append((f'PAP-0{n}V-S','JST',1,'P'+str(s),f'{n} 位线壳'+('，4 号不装端子' if n==4 else ''),PA_SRC))
DATA.extend([('SPHD-002T-P0.5','JST',14,'P1 P2 P3','净用量。追加压接试片与备品，选经验证的线材和压模。',PA_SRC),
             ('ET2','RFQ',1,'MT2','密封 M8 A 公头，内部只连 3、4。定制，外露含锁套 ≤Ø14×34。待认可。',
              'https://www.ati-ia.com/app_content/Documents/9630-20-M8-011.auto.pdf#page=3')])
HAND={1:('VL-14','BT.2','KX.12','T1 编码供电'),
      2:('TX-26','X41.08','FIO.J3.2','T1 在位码 / IN3'),
      3:('VL-15','BT.3','KX.12','T2 编码供电，T1 此针有电时仍须隔离'),
      4:('TX-27','X41.11','FIO.J4.2','T2 在位码 / IN4，T1 悬空'),
      5:('VL-16','BT.4','KX.12','开关电源，经过许可回路'),
      6:('TX-28','X41.14','FIO.J5.2','闭爪 / IN5'),
      7:('TX-32','X41.20','FIO.J7.2','张爪 / IN7'),
      8:('TX-29','X41.15','FIO.J5.3','开关公共回线 / 0VF')}
OLD={'ET-1':'TC-01','ET-2':'TC-01','ET-3':'','ET-4':'','ET-5':'TC-03','ET-6':'TC-05','ET-7':'TC-06','ET-8':'TC-04',
     'DSC-1':'TC-08','DSC-2':'TC-09','DSC-3':'TC-07','DSO-1':'TC-11','DSO-2':'TC-12','DSO-3':'TC-10'}


def save(name,fields,data):
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(fields.split())
    for row in data:
        assert len(fields.split())==len(row),(fields,row)
        w.writerow(row)
    (OUT/(name+'.csv')).write_bytes(buf.getvalue().encode('utf-8-sig'))


def read(p):
    with p.open(encoding='utf-8-sig',newline='')as fp:return list(csv.DictReader(fp,strict=True))


def mapping():
    cabinet={r['线号']:r for r in read(DRIVE)}
    assert {v for v in OLD.values()if v}|{'TC-02'}=={c for c in cabinet if c.startswith('TC-')}
    assert (cabinet['TC-02']['A端'],cabinet['TC-02']['B端'])==('MT2.3','MT2.4')
    assert (cabinet['VL-13']['A端'],cabinet['VL-13']['B端'])==('KX.12','BT.1')
    rows=[]
    nets=cli.board()
    for i,(wire,terminal,dest,job)in HAND.items():
        w=cabinet[wire]
        assert w['A端']==terminal and w['B端']==f'MT.{i}' and w['备料键']=='EM'
        color=cli.COLOR[i-1]
        assert w['规格或延长芯色'].endswith(COLOR[color])
        if dest.startswith('FIO.'):
            p,=[r for r in cabinet.values()if r['B端']==terminal and r['域']=='IN']
            assert p['A端']==dest
            ref=p['线号']
        else:ref='VL-13'
        k=f'J1.{i}'
        net=nets[k]
        shared=' '.join(x for x,v in nets.items()if x!=k and v==net)
        rows.append([i,color,COLOR[color],wire,terminal,ref,dest,job,k,'NC'if not shared else net,shared or '单独隔离',
                      {3:'MT2.4',4:'MT2.3'}.get(i,'单独隔离')])
    save('M8','pin color zh line handoff inside source purpose T1_board T1_net T1_also T2_only',rows)
    return rows


def span(cs):
    """Independently reconstruct the smaller circular arc through each triplet."""
    length=0.
    rad=math.inf
    prev=None
    rows=[]
    for j,c in enumerate(cs,1):
        p,q=c[0],c[-1]
        if prev is not None:assert np.linalg.norm(prev-p)<1e-7
        prev=q
        a=np.linalg.norm(p-q)
        r=''
        mid=['','','']
        if len(c)==3:
            m=c[1]
            b,d=np.linalg.norm(m-p),np.linalg.norm(q-m)
            r=a*b*d/(2.*np.linalg.norm(np.cross(m-p,q-p)))
            assert abs(b-d)<1.e-7
            rad=min(rad,r)
            a=2*r*math.asin(a/(2*r))
            mid=np.round(m,6).tolist()
        rows.append([j,'arc3'if len(c)==3 else 'line',*np.round(p,6),*mid,*np.round(q,6),
                     round(float(a),6),round(float(r),6)if r else ''])
        length+=float(a)
    return length,float(rad),rows


def export():
    OUT.mkdir(exist_ok=True)
    maps=mapping()
    allpins=cli.board()
    pads={r['Pad']:r for r in read(PADS)}
    drawings={r['id']:r for r in read(INSTALL)if r['set']=='T1'}
    keys={}
    jackets=[]
    leads=[]
    path=[]
    for k,cs,r,l,d,c in wire_specs():
        length,rmin,parts=span(cs)
        assert abs(length-l)<1.e-5 and abs(r-rmin)<1.e-5
        path.extend([k,*row]for row in parts)
        assert drawings[k]['part']==k and k not in keys
        keys[k]=length
        if '-'not in k:
            u=next(j for j in DATA if k in j[3].split())
            ref=5*5.25 if k=='ET'else 17.
            assert r>ref
            jackets.append([k,u[0],len(cs),d,round(length,4),round(r,3),ref,
                            '仅固定定形，使用含最大外径 5.25 的 5D。发生反复挠曲须退回重选。'if k=='ET'else 'R17 为开关线参考值，按实物调节。'])
            continue
        stem,i=k.split('-')
        i=int(i)
        j={'ET':1,'DSC':2,'DSO':3}[stem]
        pin=f'J{j}.{i}'
        a={1:'MT1',2:'T1-C',3:'T1-O'}[j]
        src=(a+'.'+str(i)if j==1 else a+'.'+str([3,4,1][i-1]))
        color=cli.COLOR[i-1]if j==1 else ('BU','BK','BN')[i-1]
        assert c==GFX[color]
        bp=pads[pin]
        px=float(bp['X_from_left_mm'])-17.
        pv=float(bp['Y_from_top_mm'])+MID-15.
        assert np.max(abs(cs[-1][-1]-np.array([px,HUB,ENTRY if j==1 else TAIL])))<.000001
        assert PA[j][1]==pv or math.isclose(PA[j][1],pv)
        if j!=1:assert allpins[pin]==('TS0','CLOSE'if j==2 else'OPEN','TS24')[i-1]
        old=OLD[k]
        if old:
            z=next(line for line in read(DRIVE)if line['线号']==old)
            assert src in (z['A端'],z['B端'])
        leads.append([k,stem,src,color,COLOR[color],f'P{j}.{i}',pin,bp['Net'],round(px,2),round(pv,2),
                      round(length,4),round(length+keys[stem],4),round(rmin,4),old])
    assert len(keys)==17 and len(leads)==14 and len(jackets)==3
    assert set(pads)-{r[6]for r in leads}=={'J3.4'}
    save('Conductors','core loom source color zh housing pad net pad_u pad_v fan_mm geometry_mm R_fan_mm was',leads)
    save('Jackets','loom part segments OD_nom_mm geometry_mm R_design_mm R_reference_mm note',jackets)
    save('Stations','element n type u0 y0 v0 um ym vm u1 y1 v1 length_mm R_mm',path)
    save('Kit','part manufacturer qty refs note url',DATA)
    save('FirstArticle','core geometry_mm measured_trim_from_outlet_mm measured_jacket_setback_mm actual_strip_mm '
         'tool_id die_id crimp_height_mm pull_reference sample_id inspector',[[r[0],r[11]]+['']*9 for r in leads])
    details={}
    for k in cli.STAGES:
        pairs=cli.pairs(k)
        (OUT/(k+'.csv')).write_bytes(cli.template(k))
        details[k]=dict(pairs=len(pairs),closed=sum(pairs.values()),open=len(pairs)-sum(pairs.values()))
    checks=dict(scope='Geometry and synthetic tests only. No hardware measured. No release of cutting or crimp dimensions.',
            inputs={p.relative_to(cli.HOME).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()for p in (DRIVE,INSTALL,PADS,cli.IPC)},
            fixtures=details,tests=exercise(),jackets=len(jackets),conductors=len(leads),segments=len(path),authorization=False)
    (OUT/'Proof.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf8',newline='\n')
    print(jackets)
    print(checks['tests'],len(path))


if __name__=='__main__':export()
