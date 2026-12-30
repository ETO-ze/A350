"""Fixed-base continuous support bounds for the vertical C6 recipes only.

Between ticks the straight stages hold XY and the arc stages hold Z. Express
the minimum separation using a common set of 4 fixed orientation supports.
This is not a swept-arm, load, plant, deflection or safety certificate.
"""
import math,csv,json,hashlib
import numpy as np
from a350 import spec
from a350.recipe import Recipe
from a350.job import HIGH
from .q26_level import model,PATH
from .geometry import bbox,move,rx,offset
from .qc_request import write,sha

D=PATH/'Station/Clearance'
R=spec.ROOT
NT=math.sqrt(82.)
NY=9./NT
NZ=1./NT
ANGLE=math.degrees(math.atan2(1.,9.))
ROUND=.005
DIRECTIONS=('Z','Y','outward X','(9Y+Z)/sqrt82')
TILT=(0.,.05,.10,.20,.30,.50,.75,1.0)
SPECIAL=('Q26H','Q26K','ET')
FILES=['firmware/Recipe.csv','firmware/robot.c','a350/recipe.py','a350/spec.py','a350/job.py',
       'engineering/q26_tail.py','engineering/q26_clearance.py']
FILES+=[(PATH/x).relative_to(R).as_posix()for x in ('Motion.json','Station/Drive-Index.csv',
          'Station/S48-Index.csv','Fit/Index.csv','Fit/T1-seated.step','Fit/T2-seated.step')]


def data(path):
    with path.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))


def floor(v):return math.floor(v*1.e5)/1.e5


def base():
    index=json.loads((PATH/'Motion.json').read_bytes())
    names=set(index['runs'][0]['base_labels'])
    assert len(names)==32 and all(set(r['base_labels'])==names for r in index['runs'])
    def pick(kind):
        boxes={}
        for row in data(PATH/'Station'/(kind+'-Index.csv')):
            k=row['key'].split('_')[0]
            if k not in names or row['group']!='Arm':continue
            assert k not in boxes
            boxes[k]=[float(row[dim])for dim in ('xmin','ymin','zmin','xmax','ymax','zmax')]
        assert names==set(boxes),names-set(boxes)
        return boxes
    a=pick('Drive');b=pick('S48')
    assert a==b
    return a


def program():
    groups=[]
    rows=data(R/'firmware/Recipe.csv')
    assert len(rows)==140 and HIGH==438
    for i,tot in ((1,38),(2,34),(3,68)):
        prog=[r for r in rows if int(r['recipe'])==i]
        assert len(prog)==tot and [int(r['stage'])for r in prog]==list(range(tot))
        for j,w in enumerate(prog):
            tool=int(w['on_wrist'])
            if tool==0:continue
            assert j>0
            k='T'+str(tool)
            prev=prog[j-1]
            path=w['path']
            z=min(float(w['z_mm']),float(prev['z_mm']))
            correction=int(w['correction'])
            assert prev['on_wrist']==w['on_wrist']or prev['action']=='seat'
            if path=='arc':
                case='HIGH'
                assert z==HIGH and float(w['z_mm'])==float(prev['z_mm'])
            else:
                assert path in ('wait','linear')
                assert tuple(prev[t]for t in ('x_mm','y_mm','correction'))==tuple(w[t]for t in ('x_mm','y_mm','correction'))
                case={0:'DOCK',tool:'PICK',2+tool:'DROP'}[correction]
                x,y,h,_,_=ref(k,case)
                assert x==float(w['x_mm'])and y==float(w['y_mm'])and z>=h,(k,j,z,h)
            groups.append([i,j,k,w['action'],path,case,correction,z])
        for k in Recipe(i).tools:
            assert set(r[5]for r in groups if r[0]==i and r[2]==k)=={'DOCK','PICK','DROP','HIGH'}
    return groups


def ref(k,case):
    if case=='HIGH':return 0.,0.,438.,0.,0.
    if case=='DOCK':return (*spec.DOCKS[k],0.,0.)
    if case=='PICK':x,y,z=spec.PICK[k]
    elif case=='DROP':x,y,z=spec.DROP[k]
    else:raise ValueError(case)
    z+=spec.TCP[k]-(1. if k=='T1'else 0.)
    return x,y,z,.75 if case=='PICK'else .40,.8 if case=='PICK'else 0.


def bodies(k):
    x,y,z=spec.DOCKS[k]
    rot=rx(-ANGLE)
    parts=model(k)
    assert len(parts)==(101 if k=='T1'else 53)
    out={}
    for name,(kind,code,solid)in parts.items():
        if kind=='rack':continue
        sh=move(solid,offset(-x,-y,-z))
        b=bbox(sh)
        # Both fingers can open by 3 mm. No credit for direction or synchronization.
        pad=3. if name.startswith(('slide-','hook-','T13-'))else 0.
        b[:,0]+=[-pad,pad]
        proj=NY*b[0,1]+NZ*b[0,2]
        measured=None
        if name in SPECIAL:
            # The ET path lies along the common outer tangent of equal
            # R28 bends. The two arcs fit in disks around (76.5,-114)
            # and (130.5,-108). Along (9Y+Z) both centers give the same
            # support. Each wing is within the same expanded disk/tube.
            measured=float(bbox(move(sh,rot))[0,1])
            a=-114.*NY-(99.+76.5)*NZ
            assert abs(a-(-108.*NY-(99.+130.5)*NZ))<1.e-8
            lower=a-(28.+4.35)
            assert measured>=lower-.0001 and measured-lower<2.1,(name,measured,lower)
            proj=min(measured,lower)
        rho=np.max(np.abs(b),axis=0)
        out[name]=dict(code=code,b=b,projection=proj,cad=measured,
                       radius=float(np.linalg.norm(rho)),pad=pad)
    return out


def bound(k,case,part,b):
    x,y,z,t,a=ref(k,case)
    p,q=part['b']
    x0,y0,z0,x1,y1,z1=b
    # A disk upper bound and full +/- yaw may coincide here. The actual
    # allowed disk shrinks with yaw so this is always conservative.
    u=max(abs(p[0]),abs(q[0]))
    v=max(abs(p[1]),abs(q[1]))
    sn=math.sin(math.radians(a))
    dc=1.-math.cos(math.radians(a))
    ex=t+u*dc+v*sn;ey=t+v*dc+u*sn
    vert=z+p[2]-z1
    if case=='HIGH':return vert-ROUND,'Z'
    plain=y+p[1]-y1-ey
    side=(x0-x-q[0] if k=='T1'else x+p[0]-x1)-ex
    tilt=part['projection']+NY*(y-y1-ey)+NZ*(z-z1)
    values=[vert,plain,side,tilt]
    return max(values)-ROUND,DIRECTIONS[values.index(max(values))]


def verify_poses():
    checks={}
    with (R/'simulation/data/cycle.csv').open(encoding='utf-8-sig',newline='')as f:
        ticks=list(csv.DictReader(f))
    assert len(ticks)==10897
    for r in ticks:
        k=r['tool']
        if k=='none':continue
        x,y,z=[float(r[w])for w in ('Xw','Yw','Zw')]
        j=[0.]+[float(r['J'+str(i)])for i in range(1,7)]
        assert abs(j[4])<=.00001 and abs(j[2]+j[3]+j[5]+90.)<.00001 and abs(j[1]+j[6])<.00001
        assert 0<=float(r['jaw_mm'])<=3.
        if z>=438.-1.e-6:case='HIGH'
        else:
            found=[t for t in ('DOCK','PICK','DROP')if math.dist((x,y),ref(k,t)[:2])<.00001 and z>=ref(k,t)[2]-.00001]
            assert len(found)==1,(r,found)
            case=found[0]
        label=k+'-'+case
        checks[label]=checks.get(label,0)+1
    return checks


def run():
    D.mkdir(parents=True,exist_ok=True)
    b=base()
    stages=program()
    ticks=verify_poses()
    supports=[]
    margins=[]
    result=[]
    for k in ('T1','T2'):
        a=bodies(k)
        print(k,len(a),'bodies',flush=True)
        for name,g in a.items():
            supports.append([k,name,g['code'],*np.round(g['b'].flatten(),7),g['pad'],
                     floor(g['projection']),''if g['cad']is None else floor(g['cad']),round(g['radius'],6)])
        for case in ('DOCK','PICK','DROP','HIGH'):
            pool=[]
            for name,g in a.items():
                for label,box in b.items():
                    m,method=bound(k,case,g,box)
                    pool.append([m,name,label,method,g['radius']])
                    result.append([k,case,name,label,method,floor(m)])
            best=min(pool)
            assert best[0]>3.4,(k,case,best)
            after=[min(floor(m-2.*r*math.sin(math.radians(t)/2.))for m,n,l,p,r in pool)for t in TILT]
            margins.append([k,case,best[1],best[2],best[3],len(pool),*after])
            print(case,best[1:4],after[0],after[3],flush=True)
    assert len(result)==124*4*32
    write(D/'Bounds.csv','tool zone moving fixed projection lower_mm'.split(),result)
    write(D/'Supports.csv','tool instance code x0 y0 z0 x1 y1 z1 jaw_pad_mm support_yz_mm CAD_tangent_mm rho_max_mm'.split(),supports)
    write(D/'Program.csv','recipe stage tool action path zone correction min_z_mm'.split(),stages)
    write(D/'Tilt.csv',['tool','zone','moving','fixed','projection','pairs',*[f'{t:g}_deg_mm'for t in TILT]],margins)
    art=min(margins,key=lambda v:v[6])
    report=dict(reference='Q26.1 / C6 vertical attitude, J5 wrist centre',
       tool_instances=124,fixed_instances=len(b),directed_separations=len(result),
       segments=len(stages),programs=3,studio_attached_ticks=ticks,
       code_limits={'pick_xy_mm':.75,'yaw_deg':.8,'drop_xy_mm':.4},
       screen_lower_mm=art[6],closest=art[:5],numerical_debit_mm=ROUND,
       scope='Ideal vertical path. Includes closed-to-open finger offsets and the independent outer XY and yaw limits. Base items only. No carried work, flexible routing outside the indexed parts, arm, station environment, timing errors, manufacturing tolerances, tracking errors, R350, load or safety verification. Optional tilt values debit 2*r*sin(angle/2) about J5 for comparison only.',
       file_sha256={k:sha(R/k)for k in FILES+['simulation/data/cycle.csv']})
    (D/'Summary.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print('clearance',len(result),'cases',len(stages),'segments',sum(ticks.values()),'studio ticks')


if __name__=='__main__':run()
