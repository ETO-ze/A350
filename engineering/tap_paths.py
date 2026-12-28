"""Shared route primitives for removable motor tail details, expressed in W01 coordinates."""
from functools import lru_cache
from itertools import combinations
import hashlib
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from .flex_pack import D,read
from .tap_lead import Lead,tables,back,separation,mating,floor
from .tap_stock import marks
from .strand_path import mag,carrying
from .strand_check import Pieces
from .strand_shell import Rigid,bodies,pieces,test
from .comb import rgb
from .tap_base import save
from .tap_body import coupon
from .export import export_step
from .geometry import valid
from a350.dress import apply
from a350.kinematics import frames
from a350.vision import write
F=frames(carrying())
COLD={'H':'f1f3ea','L':'3165b2'}
def orient(cs,T):
    x=cs.x
    return CubicHermiteSpline(x,apply(T,cs(x)),cs(x,1)@T[:3,:3].T,extrapolate=False)
def trim(cs,a=0,b=-1):
    t=cs.x[a:b+1 if b!=-1 else None]
    assert len(t)>=2
    return CubicHermiteSpline(t-t[0],cs(t),cs(t,1),extrapolate=False)
def chain(*paths):
    pos=[];vel=[];knots=[]
    last=0.
    for c in paths:
        t=c.x
        if len(pos):
            assert mag(p-c(t[0]))<1.e-6
            assert mag(v-c(t[0],1))<1.e-6
        pos.extend(c(t[:-1]));vel.extend(c(t[:-1],1))
        knots.extend(last+(t[:-1]-t[0]))
        last+=t[-1]-t[0]
        p=c(t[-1]);v=c(t[-1],1)
    knots.append(last);pos.append(p);vel.append(v)
    return CubicHermiteSpline(knots,pos,vel,extrapolate=False)
@lru_cache(None)
def source():
    return tables(D/'StrandNodes.csv')
@lru_cache(None)
def diameters():
    return {r[0]:float(r[3])for r in read(D/'StrandList.csv')[1:]}
def tone(k):
    return rgb(k[:3]if k.startswith('C0')else k)
def cables(src):
    return {k:Lead(k,diameters()[k],c,tone(k),10.)for k,c in src.items()}
def mod_cuts(original,patch):
    substitutions=patch.replace(original)
    assert set(substitutions)<=set(original)
    return dict(original,**substitutions)
def arm_leads(mod):
    a={}
    for name,cs in tables(mod.P/'Knots.csv').items():
        if name.startswith('Y'):od,co,minimum=mod.single(name),COLD[name[-1]],8.
        elif name.startswith('AX'):od,co,minimum=2.30,rgb(name),mod.MIN_POWER
        else:od,co,minimum=mod.bus(name),tone(name),mod.MIN_PAIR
        w=Lead(name,od,orient(cs,mod.F),co,.44)
        print(name,round(w.rad,3),round(w.minrate,4),round(w.measured,3),flush=True)
        assert w.rad>=minimum,(name,w.rad)
        if name.startswith('AX')or name in getattr(mod,'ALIAS',()):
            name=mod.label(name);w.name=name
        a[name]=w
    return a
def workfile(mod):
    return mod.P/(mod.P.name+'-Installed.step')
def build(mod,leads):
    items=mod.placed()
    joints=len(items)
    for k,w in leads.items():items.append((k if k.startswith(('Y',mod.P.name+'-'))else mod.P.name+'-'+k,w.solid(),w.col))
    rec=export_step(items,workfile(mod),adaptive=True)
    assert rec[1]==rec[2]==joints+len(leads)
    save('InstalledStep','file instances solids CAD_mm3 STEP_mm3 status',[rec],mod.P)
def recheck(mod,leads):
    raw=back(workfile(mod))
    q=len(mod.placed())
    assert len(raw)==q+len(leads)and all(valid(s)for s in raw)
    rows=[w.verify(s)for s,w in zip(raw[q:],leads.values(),strict=True)]
    save('Poles','线号 曲面控制点 最大差_mm 体积差_ppm 径向偏移_mm 轴向偏移_mm',rows,mod.P)
    return sum(r[1]for r in rows)
def setup(mod,w):
    # Local coordinates in the corresponding stator, not a moving world curve.
    records=[[k,s.diam,round(s.measured,5),floor(s.rad,4),round(float(s.critical),4)]for k,s in w.items()]
    save('Lengths','线号 OD_mm 轨迹长_mm 曲率半径下界_mm 最紧参数',records,mod.P)
    rows=[]
    for k,s in w.items():
        t=Lead(k,s.diam,orient(s.cs,np.linalg.inv(mod.F)),s.col,1.)
        rows.extend(marks(k,t))
    save('Shape','线名 站 弧长_mm X_mm Y_mm Z_mm dX_ds dY_ds dZ_ds',rows,mod.P)
def wirescreen(mod,w,spine):
    data=dict(spine)
    for k,t in w.items():
        assert k not in data,k
        data[k]=t
    pairs=mod.joins()
    checks=[mating(data[a],data[b])for a,b in pairs]
    save('Joins','入段 出段 面内偏心_mm 端面包容_mm 分界检查参数',checks,mod.P)
    g={k:Pieces(t,.25 if k in w else .65)for k,t in data.items()}
    rows=[]
    for i,j in combinations(sorted(g),2):
        if i in spine and j in spine:continue
        if (j,i)in pairs:i,j=j,i
        butt=(i,j)in pairs
        rows.append([i,j,'端面相接'if butt else '',*separation(g[i],g[j],.6,7. if butt else 0.)])
    rows.sort(key=lambda v:(v[3],v[0],v[1]))
    save('Pairs','线1 线2 交接 线间余量下界截至0.6mm 参数1 参数2',rows,mod.P)
    print('near wires',len(rows),rows[:5],flush=True)
    assert rows[0][3]>.04,rows[:3]
    return len(rows),rows[0][3]
def capface(w,first,target,p,t,r,local):
    """Verify a true circular section at a socket or the end of a shrouded crimp."""
    a,n=w.axes(first)
    gap=r-w.diam*.5-mag(p-a)
    assert abs(t@(p-a))<1.e-6 and mag(t-n)<1.e-6 and gap>.24,(w.name,first,target,p-a,gap,n,t)
    # A curved lead can come back beyond the contact plane. Check the
    # near end using its surface controls, the rest as general tube-to-solid.
    boundary=w.cs.x[0]+7 if first else w.end-7
    idx=np.searchsorted(w.cs.x,boundary)-(0 if first else 1)
    near=w.rings[:3*idx+1]if first else w.rings[3*idx:]
    assert ((near-p)@t*(1. if not first else -1.)).max()<1.e-6,(w.name,target)
    return [w.name,target,*apply(np.linalg.inv(local),a).round(6),round(float(gap),5)],idx
def faces(mod,w,site):
    direct=[];rels={};parts={s.tag:s for s in site}
    for k,t in w.items():
        if k.startswith('Y'):
            name=k.split('-')
            first=name[1]!='A'
            a=coupon(mod.F@mod.T,k[-1])
            u=a[:3,0];p=a[:3,3]+u*(7. if first else -7.)
            target=name[0]+'-'+k[-1];rad=2.65
        else:
            p,u,target,rad=mod.outlet(k)
            first=False
        item=parts[target]
        assert item.dist(p)<.00001,(target,p,item.dist(p))
        row,idx=capface(t,first,target,p,u,rad,mod.F)
        direct.append(row);rels[k]=(target,first,idx)
    save('SolidFaces','线号 接触面 局部X 局部Y 局部Z 径向余量_mm',direct,mod.P)
    return rels
def solids(mod,w,spine):
    S=[r for r in bodies()if r.tag not in mod.REMOVED]
    C=[Rigid(k,k,s)for k,s,c in mod.placed()]+mod.tools()
    site=S+C
    mates=faces(mod,w,site)
    pairs=0;rows=[]
    for k,t in list(w.items())+list(spine.items()):
        candidates=site if k in w else C
        pairs+=len(candidates)
        pieces1=pieces(t)
        def near(S,a,b):
            if not S:return
            rows.extend([[k,*r]for r in test(S,pieces1[a:b],t.cs.x[a:b+1],t.outer,1.)])
        if k not in mates:
            near(candidates,0,len(pieces1))
            continue
        name,first,idx=mates[k]
        near([u for u in candidates if u.tag!=name],0,len(pieces1))
        far=[u for u in candidates if u.tag==name];assert len(far)==1
        if first:near(far,idx,len(pieces1))
        else:near(far,0,idx)
    rows.sort(key=lambda x:(x[5],x[0],x[1]))
    save('Shell','线号 标记 零件号 近段数 CAD查询 余量下界截至1mm 参数',rows,mod.P)
    print('near solid',pairs,rows[:4],flush=True)
    assert rows[0][5]>.05
    return pairs,sum(a[4]for a in rows),rows[0][5]
def design(mod,write_step=False):
    p=mod.P;w=arm_leads(mod)
    if write_step:build(mod,w)
    pts=recheck(mod,w)
    setup(mod,w)
    spine=cables(mod_cuts(source(),mod))
    pairs,gap=wirescreen(mod,w,spine)
    qty,count,rigid=solids(mod,w,spine)
    write(p/'Installed.json',dict(sha256=hashlib.sha256(workfile(mod).read_bytes()).hexdigest(),
        frame=mod.GROUP,inserted=len(w)+len(mod.placed()),revised_spine=list(mod.replace(source())),
        leads=len(w),knots=len(read(p/'Knots.csv'))-1,lead_poles=pts,pairs=pairs,
        min_between_mm=gap,wire_rigid_pairs=qty,CAD_queries=count,min_to_rigid_mm=rigid,
        scope='Carrying pose, isolated patch with revised trunk. Reference envelopes for plug and protected splices. No contact force, real loom slack, flex life, terminal internals or powered test.'))
