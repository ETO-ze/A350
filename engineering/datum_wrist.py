"""F6 interrupted for D61. Use the actual archive and the A62Q already fitted to A61.
Only the head-side envelope is checked. No motion instructions or machine coordinates.
"""
import json, math, time, re
from collections import defaultdict,Counter
from itertools import combinations
import numpy as np
from a350 import kinematics as k, datum as d
from .screw_model import model,step,DR,ROOT,write,sha,TMP
from .screw_list import rows,indexed
from .geometry import *
from .projection import read_step
from .datum import MOUNT,RUBY
from .export import export_step
from .datum_test import SAMPLES
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape
D=d.OUT/'Wrist'
Q=ROOT/'assembly'/'Q1C'
TMPDIR=TMP/'f6'
IN=json.loads((Q/'Datum.json').read_bytes())
FRAME={a:np.array(b)for a,b in IN['frame_T'].items()}
G=FRAME['6']@d.mount
D61=d.OUT/'STEP'/'D61.step'
CUTOFF=.00001

def tree():
    sets={};ops={}
    for line in rows('assembly/arm-steps.csv'):
        name=line['工序']
        parts=set(line['新增件位号'].split()+line['本步螺钉'].split())
        for i in line['合并子装配'].split():
            assert not parts&sets[i]
            parts|=sets[i]
        assert len(parts)==int(line['当前实体数'])
        sets[name]=parts
        ops[name]=line
    return sets,ops

def stage():
    ids=sorted(tree()[0]['OP-F6'])
    p=indexed(Q/'Placement.csv','id')
    keys={i:'01/'+i+'_'+p[i]['part']for i in ids}
    assert len(ids)==253 and 'A62'in ids and 'Q61'not in ids
    frames={i:p[i]['frame']for i in ids}
    assert set(frames.values())<=set('0123456')
    assert np.max(abs(G[:3,3]-[-56.,217.,237.]))<1.e-6
    return keys,frames

def extract():
    keys,fr=stage()
    file=step();key=sha(file)
    TMPDIR.mkdir(exist_ok=True,parents=True)
    stamp=TMPDIR/'c6.json'
    if stamp.exists():
        info=json.loads(stamp.read_bytes())
        if info['sha256']==key and info['keys']==keys:
            stored={};b=BRep_Builder()
            for i,name in enumerate(keys):
                f=TMPDIR/str(i)
                if not f.exists()or sha(f)!=info['bodies'][name]:break
                s=TopoDS_Shape()
                if not BRepTools.Read_s(s,str(f),b):break
                stored[name]=s
            if len(stored)==len(keys):return fr,stored
    doc,nodes=model(file)
    data={};stored={}
    for i,(name,key1)in enumerate(keys.items()):
        s=nodes[key1]
        f=TMPDIR/str(i)
        assert BRepTools.Write_s(s,str(f))
        data[name]=sha(f);stored[name]=s
    stamp.write_text(json.dumps(dict(sha256=key,keys=keys,bodies=data)),encoding='utf8')
    print(len(stored),'at F6',flush=True)
    return fr,stored


def clearance(a,b):
    dist=BRepExtrema_DistShapeShape(a,b)
    assert dist.IsDone()
    gap=float(dist.Value())
    # CAD surfaces may be nested. The envelope tests below only use clear
    # separating boxes or an explicit solid common operation for close pairs.
    return gap
def overlap(a,b):
    op=BRepAlgoAPI_Common(a,b)
    assert op.IsDone()
    body=op.Shape()
    if not any(True for _ in sub(body)):return 0.
    return abs(props(body)[0])
def pose(key,fr,arm):
    T=[FRAME[str(i)] for i in range(7)]if key=='F6'else k.frames(SAMPLES[d.ROLES.index(key)])
    W=T[6]@d.mount
    maps={i:np.linalg.inv(W)@T[int(i)]@np.linalg.inv(FRAME[i]) for i in set(fr.values())}
    return {i:move(s,maps[fr[i]])for i,s in arm.items()},W

def gauge():
    assert sha(D61)==json.loads((d.OUT/'Check.json').read_bytes())['plate_sha256']
    out={'D61':read_step(D61)}
    for i,(x,y) in enumerate(MOUNT,1):
        out['S'+str(i)]=move(socket(4,14).solid,offset(x,y,8.))
    return out

def corridors():
    # D61 in insertion [0,40]. The two pins penetrate the datum. The
    # relief and step remaining in each pin are contained in its cylinder.
    yield 'Plate40',box(-74.,69.,-67.,64.,0.,60.),['A61']
    for i,x in enumerate((-26.,26.),1):
        yield 'Key'+str(i),cyl(1.496,-2.8,.60,x,0.),[]
    for i,(x,y)in enumerate(MOUNT,1):
        # Installed bottom to seated underside of head, then shaft to
        # withdrawal. The solid screw uses the same reduced thread as F6.
        yield 'Insert'+str(i),cyl(1.625,-6.,8.,x,y),['S'+str(i)]
        yield 'Head'+str(i),cyl(3.5,8.,26.,x,y),['S'+str(i)]
        yield 'Bit'+str(i),cyl(4.,12.,87.,x,y),['S'+str(i)]
    # XY radii account for a 4 mm ball with centre at radius 8.75 on
    # the face and at radius 4 inside. The shaft is 2.5 x 65 or smaller.
    for n,(x,y,z)in zip(d.LABELS,d.POINTS):
        yield n+'-probe',cyl(10.75,z-11,z+67,x,y),['D61']

def distance_boxes(a,b):
    return float(np.linalg.norm(np.maximum(0.,np.maximum(a[0]-b[1],b[0]-a[1]))))
def verify_case(key,station,fixture,windows):
    # Compare the whole added envelope against everything present at F6,
    # including the A62Q bracket, prior to fitting Q61. Key-to-A61 and
    # body-to-A61 are checked separately. Clip only the added feature itself.
    boxes={n:bbox(s)for n,s in station.items()}
    ext={n:bbox(s)for n,s in fixture.items()}
    data=[];screened=0;exact=0
    for n,src,skip in windows:
        parts=station if n.startswith(('Plate','Key'))else{**station,**fixture}
        region=bbox(src)
        checks=sorted((distance_boxes(region,boxes[t]if t in boxes else ext[t]),t)
                      for t in parts if t not in skip)
        minimum=math.inf;best=None;count=0
        for lower,target in checks:
            if lower>minimum+.0001:break
            shape=parts[target]
            if lower<.00002:
                v=overlap(src,shape)
                assert v<CUTOFF,(key,n,target,v)
            delta=clearance(src,shape)
            if delta<minimum:minimum,best=delta,target
            count+=1
        assert minimum>=0 and best
        if minimum<.00001:assert n.startswith('Head')and best=='D61',(key,n,best)
        data.append([key,n,best,round(minimum,6),len(checks),count])
        screened+=len(checks);exact+=count
    return data,screened,exact

def fixed(items,base):
    bank={**{i:base[i] for i in base if i.startswith(('A61','A62'))},**items}
    results=[]
    for (n,src),(other,target)in combinations(bank.items(),2):
        if other not in items:continue
        gap=clearance(src,target)
        vol=overlap(src,target)if distance_boxes(bbox(src),bbox(target))<.00001 else 0.
        assert vol<CUTOFF,(n,other,vol)
        results.append([n,other,round(gap,7),round(vol,8)])
    return results

def nominal_touch(fix):
    from a350.datum_points import nominal
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeSphere
    result=[]
    for label,p in zip(d.LABELS,d.POINTS):
        for name,delta in nominal():
            contact=p+delta
            direction=np.array([0.,0.,1.])if name[0]=='P'else -np.array([*delta[:2],0.])/6.
            o=contact+2*direction
            ball=BRepPrimAPI_MakeSphere(gp_Pnt(*o),2.).Shape()
            stem=cyl(1.25,o[2],o[2]+65,*o[:2])
            tangent=clearance(ball,fix['D61'])
            space=clearance(stem,fix['D61'])
            assert tangent<.00001 and space>.7,(label,name,tangent,space)
            assert overlap(ball,fix['D61'])<CUTOFF
            assert overlap(stem,fix['D61'])<CUTOFF
            result.append([label,name,*np.round(o,7),round(tangent,7),round(space,7)])
    return result

def stepdata(base,fix):
    # Local inspection coordinates. Only include the final two axes here.
    items=[]
    for n,s in base.items():
        if n in ('M5','M6')or n.startswith(('A5','A61','A62','J6','J5')):
            color=BRASS if n=='A61'else RUBY if n in ('A54','A52')else STEEL if '.'in n else GRAPHITE
            items.append((n if n!='A62'else'A62Q',s,color))
    for n,s in fix.items():items.append((n,s,'C81F37'if n=='D61'else STEEL))
    report=export_step(items,D/'F6-D61.step')
    return dict(readback=report,sha256=sha(D/'F6-D61.step'),items=[n for n,s,c in items])

def run():
    D.mkdir(exist_ok=True,parents=True)
    fr,a=extract();fix=gauge();windows=list(corridors());stats=[];checked=[]
    simple,_=pose('F6',fr,a)
    pairs=fixed(fix,simple)
    write(D/'Seated.csv','first second distance_mm common_mm3',pairs)
    print('fixed',len(pairs),min(r[2]for r in pairs if r[0]=='A62'),flush=True)
    for key in ('F6',*d.ROLES):
        ss,T=pose(key,fr,a)
        facts,allpairs,exact=verify_case(key,ss,fix,windows)
        checked+=facts
        stats.append([key,len(ss),len(facts),allpairs,exact])
        print(stats[-1],flush=True)
    write(D/'Passages.csv','state envelope nearest clearance_mm pairs exact_distances',checked)
    contacts=nominal_touch(fix)
    write(D/'Spheres.csv','ring point center_x center_y center_z sphere_distance_mm stem_gap_mm',contacts)
    print('touch',len(contacts),min(r[-1] for r in contacts),flush=True)
    file=stepdata(simple,fix)
    res=dict(scope='Static geometry only. A61 and A62Q are assembled at F5. F6 before Q61, Q62, M01 or loom. Straight insertion windows and stylus contacts, no probe body, travel between samples, tolerances or motion authorization.',
        drive_step=sha(step()),D61_sha256=sha(D61),local_step=file,states=[r[0]for r in stats],
        f6_instances=len(fr),added=len(fix),pairs_seated=len(pairs),max_overlap_limit_mm3=CUTOFF,
        clearance_D61_to_A62Q_mm=next(r[2]for r in pairs if r[:2]==['A62','D61']),
        stations=len(stats),envelopes=len(windows),pairs=sum(r[-2]for r in stats),
        distance_pairs=sum(r[-1]for r in stats),local_contacts=len(contacts),
        minimum_stem_to_plate_mm=min(r[-1]for r in contacts),
        rod_outer_diameter_mm=2.5,ball_diameter_mm=4.,rod_length_mm=65.,
        probe_envelopes_min=min(r[3]for r in checked if 'probe'in r[1]),
        bit_envelopes_min=min(r[3]for r in checked if 'Bit'in r[1]))
    (D/'Check.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    print(res)
if __name__=='__main__':run()
