"""Low saddle and trough clearances, using the imported station STEP and all tool paths."""
import csv
import json
from itertools import combinations
import sys
import numpy as np
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN
from OCP.gp import gp_Pnt
from .q26_trough import HERE,CACHE,Y0,Z1,START,END,runs,original,report,put
from .q26_floor import RADIUS,hardware,X,W
from .q26_station import C,imported
from .q26_travel import independent,read,rel,NAMES,KITS,digest
from .q26_swing import screen
from .q26_motion import assembly,scenario
from .q26_path import w01
from .q26 import DEST
from .geometry import bbox,move,sub,offset,box as block
from .projection import read_step
from .workcell import document,load,labels,ref,labelname
from .wrist_parts import distance,common
from .export import silent
from a350.spec import ROOT


def lines(p):
    with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f,strict=True))


def standalone(p):
    doc,st=document()
    load(p,doc)
    return {labelname(ref(st,node)):st.GetShape_s(node)for node in labels(st)}


def obstacle(A,B):
    return np.linalg.norm(np.maximum(A[:,0]-B[1],B[0]-A[:,1]).clip(min=0.),axis=1)


def origin():
    # Strict inclusion of old centre points in the former pipe and in the
    # new parked target establishes a conflict independently of the AABB.
    silent()
    a=standalone(ROOT/'wiring/Wrist/A350-P0.step')
    b=standalone(DEST/'Fit/T1-seated.step')
    new=runs()
    prior=original()
    def inside(s,p):
        t=BRepClass3d_SolidClassifier(next(iter(sub(s))),gp_Pnt(*map(float,p)),1.e-6)
        return t.State()==TopAbs_IN
    checks=[('AH5','YJ2_S03B',-272.),('AHLOCK','Q26F_Q26F',-281.),
            ('AX-07','YT1_YT1',-270.),('SL8','YJ3_S04B',-260.)]
    evidence=[]
    for wire,part,x in checks:
        p=prior[wire].pos(x+424.)[0]
        q=new[wire].pos(x+424.)[0]
        hit=inside(a[wire],p)and inside(b[part],p)
        print('witness',wire,part,p,q,hit,flush=True)
        if hit:
            assert not inside(b[part],q)
            evidence.append([wire,part,*np.round(p,6),*np.round(q,6)])
    assert len(evidence)>=2
    put('PriorConflict','original_P0 seated_T1 X Y Z new_X new_Y new_Z',evidence)


def bench():
    # World bounding boxes for clearance and maintenance incl. visible clamps,
    # hand tools, and the complete continuous translation envelopes of Cold.
    fixed=independent()
    base=[(k,b)for k,b,f in fixed['bridge']]
    trunk=fixed['P0'][0][1]
    wire=[('P0-'+str(i),b) for i,b in enumerate(trunk)]
    obstacles=base+wire
    b=np.stack([a for k,a in obstacles])
    # The L flange over D01 reaches well beyond the clamping block.
    # A global lower-part AABB would fill the now open J1 access pocket.
    bodies=standalone(HERE/'P0-Saddle.step')
    def refine(extents):
        d=obstacle(b,extents)
        for i in np.flatnonzero(d[:len(base)]<=8.):
            src=bodies[base[i][0].split('/')[1]]
            assert np.max(abs(bbox(src)-b[i]))<.00001
            probe=block(*extents.T.ravel())
            u=distance(probe,src)
            if u<1.e-6:assert common(probe,src)<.0001
            d[i]=u
        return d
    cols=[]
    for t in KITS:
        m=w01(t)
        for v in lines(DEST/'Envelopes.csv'):
            if v['tool']!=t:continue
            box=np.array([float(v[k])for k in 'u_min y_min v_min u_max y_max v_max'.split()]).reshape(2,3)
            pos=box@m[:3,:3].T+m[:3,3]
            pos=np.sort(pos,axis=0)
            dist=refine(pos)
            j=int(dist.argmin())
            cols.append([t,v['stage'],v['part'],v['note'],obstacles[j][0],round(float(dist[j]),6)])
    closest=min(cols,key=lambda v:v[-1])
    print('service',closest,'hits',[u for u in cols if u[-1]<=.0002][:8],flush=True)
    put('Service','tool stage part envelope nearest_projected gap_lower_mm',cols)
    assert closest[-1]>.001
    seats=[]
    for row in lines(DEST/'Fit/Index.csv'):
        if row['group']=='rack' or row['pose'].endswith('-bare'):continue
        if row['group']=='rest':continue
        pt=np.array([float(row[k])for k in 'X0 Y0 Z0 X1 Y1 Z1'.split()]).reshape(2,3)
        lower=refine(pt)
        j=int(lower.argmin())
        seats.append([row['pose'],row['id'],obstacles[j][0],round(float(lower[j]),6)])
    closestseat=min(seats,key=lambda v:v[-1])
    print('static',closestseat,flush=True)
    assert closestseat[-1]>.0002
    put('Return','pose id nearest_projected gap_lower_mm',seats)
    report('Return',dict(service=closest,service_pairs=len(b)*len(cols),fit=closestseat,
          fit_pairs=len(b)*len(seats),coordinate='W01 world mm',
          scope='Conservative box bounds with close checks against STEP clamp solids. Not measured. Cold envelopes vs 8 saddle bodies and the archived P0 surface-pole slab boxes. No actuator, arm, or operator in the service study.'))


def saddle():
    obj=imported('S48')
    ids=list(obj)
    bodies=list(obj.values())
    bounds=np.array([bbox(v)for v in bodies])
    cols=[]
    tested=0
    # The new P0 swept solids are tested separately against the cradle.
    # For non-wire bodies measure exact distance on near pairs.
    for i,(group,rank,n)in enumerate(ids):
        if group!='Saddle':continue
        bb=bounds[i]
        distance0=obstacle(bounds,bb)
        for j,(other,r,p)in enumerate(ids):
            if (other=='Saddle'and j>=i)or other=='P0':continue
            tested+=1
            if distance0[j]>2.:continue
            d=distance(bodies[i],bodies[j])
            vol=common(bodies[i],bodies[j])if d<1.e-6 else 0.
            if vol>.0001:print('volume',n,other,p,vol,flush=True)
            cols.append([n,other,p,round(float(d),6),round(float(vol),8)])
    print('hardware',tested,len(cols),max(z[-1]for z in cols),flush=True)
    assert max(z[-1]for z in cols)<.0001
    put('Interfaces','saddle group body distance_mm common_mm3',cols)
    # Bounding cylinder for the changed run. The installed channel is a
    # radius 12.50 half-bore in each solid over X[-309,-279]. The cable
    # station table puts the whole circular section inside R11.50.
    s=json.loads((HERE/'Shape.json').read_bytes())
    assert s['down']<=X-W and s['rise']>=X+W and s['minimum_wall_mm']>0.
    table=independent()
    all0=table['P0'][0][1]
    mask=(all0[:,1,0]>=START)&(all0[:,0,0]<=END)
    revised=all0[mask].copy()
    revised[:,0,0]=np.maximum(revised[:,0,0],START-.0001)
    revised[:,1,0]=np.minimum(revised[:,1,0],END+.0001)
    assert np.all(revised[:,1]>=revised[:,0])
    check=[]
    for j,(other,r,p)in enumerate(ids):
        if other in ('P0','Saddle'):continue
        near=obstacle(revised,bounds[j])
        lo=float(near.min())
        if lo<.01:
            # A low drop of the old P0 path cannot enter Y11's unaltered
            # end sweep. Use transverse proximity of the actual surfaces.
            print('recheck',other,p,np.round(bounds[j].ravel(),2),flush=True)
        check.append([other,p,round(lo,6)])
    print('low run',min(check,key=lambda v:v[-1]),flush=True)
    put('RouteBoxes','group body projected_lower_mm',check)
    assert min(q[-1]for q in check)>.001
    # Compare all aged datum screws with installed hardware and board holes.
    for x in (-299.,-235.):
        b=next(y for i,y in zip(ids,bounds)if i[0]=='Saddle'and i[2].startswith('Low-Base-')
               and abs(y[:,0].mean()-x)<1.e-5)
        assert np.max(abs(b.mean(0)[:2]-[x,-81.]))<1.e-6
        assert abs(b[0,2]+9.)<1.e-6
    report('Seat',dict(saddle_vs_other=tested,brep_checks=len(cols),max_common_mm3=max(x[-1]for x in cols),
        new_run_boxes=len(revised),new_run_vs_groups=len(check),minimum_projected=min(check,key=lambda v:v[-1]),
        bore_nominal_diameter_mm=RADIUS*2,channel_radial_lower_mm=RADIUS-11.5+s['minimum_wall_mm'],
        scope='X changed interval only. Station reference STEP and projected boxes. The original gland and ends were retained. Within the new holder, use R11.5 section proof in the matched 25 mm channel. No pressure or preload.'))


def other_moving():
    # Check moving assemblies beyond T1/T2 against the changed fixed area.
    # The raised camera and all static neighbouring hardware are tested in
    # the imported station assembly. S48 geometry stays near J2.
    a=assembly()
    table=independent()
    slabs=table['P0'][0][1]
    select=(slabs[:,1,0]>START)&(slabs[:,0,0]<END)
    slab=slabs[select].copy()
    slab[:,0,0]=np.maximum(slab[:,0,0],START-.0001)
    slab[:,1,0]=np.minimum(slab[:,1,0],END+.0001)
    fixed=np.concatenate((slab,np.stack([p for k,p,g in table['bridge']])))
    groups={}
    for k,i in a.items.items():
        if i.group in ('0',*KITS):continue
        groups.setdefault(i.group,[]).append((k,bbox(move(i.part.solid,i.T)),i.group))
    rows=[]
    for j,n in enumerate(NAMES):
        F,q=read(j)
        job=scenario(j)
        for g in groups:
            if g not in F:
                F[g]=np.array([s.group_frames(job.pick,job.drop,job.angles)[g][:3]for s in job.frames])
        for g,parts in groups.items():
            keep=np.broadcast_to(fixed,(len(q),*fixed.shape))
            R,o=rel(F['0'],F[g])
            nt,margin,tag,u,h=screen(parts,(R,o),keep[:,:,0],keep[:,:,1])
            if h:print('review',n,g,tag,margin,u,list(h)[:5],flush=True)
            rows.append([n,g,len(parts),len(q),nt,tag,u,round(margin,6),len(h)])
        print('motion',n,len(groups),min(r[-2]for r in rows),flush=True)
    put('Rigid','path group bodies samples cell_checks witness tick screen_mm flags',rows)
    assert not any(v[-1]for v in rows)


if __name__=='__main__':
    for n in sys.argv[1:]or ('origin','bench','saddle','other_moving'):
        globals()[n]()
