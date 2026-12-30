"""Integrate both Q26 heads and the actual three local tails into the Drive cell.

No portable table or second set of tools. Build the C6 W01 inspection pose
twice, with the standard shoulder or with the reference S48 passive module.
"""
import csv
import json
import sys
import zipfile
from collections import Counter
from functools import lru_cache
import numpy as np
from .drive_cell import data,DEST as DRIVE
from .assembly import carrying
from .assist_model import D as ASSIST,REPLACED
from .assist_load import digest
from .assist_cells import cells,grid
from .c6_rise import fitted
from .q26 import KITS,complete,DEST,BUILD
from .q26_motion import save
from .q26_trough import HERE as LOW
from .geometry import bbox,move,sub
from .export import export_step,adaptive_volume,silent,writecsv
from .workcell import document,load,labels,ref,labelname,join
from .wrist_parts import distance,common
from a350.spec import ROOT

C=DEST/'Station'
GROUP='Q26'
NAME='A350-Q26-'
ARMS=('Drive','S48')
MODULE=C/'W01-Tools.step'
BASE=ASSIST/'Structure.csv'
LINES=('Dress','P0','Trunk','Bus1-Trunk','Y21-Trunk','Y11','Y12','M3','Y21','Y22',
       'Tubes','Field')
TAIL=('ET','DSC','DSO')


def prev():
    with BASE.open(encoding='utf-8-sig',newline='')as f:
        return {(r['group'],r['key']):np.array([float(r[p])for p in 'xmin ymin zmin xmax ymax zmax'.split()])
                for r in csv.DictReader(f)}


def parts():
    silent()
    old=fitted()
    new=complete()[0]
    F=carrying()
    known=prev()
    names=[]
    outputs=[]
    index=[]
    for k,i in old.items.items():
        if i.group not in KITS:continue
        name=k+'_'+i.part.code
        t=bbox(move(i.part.solid,i.world(F))).ravel()
        assert np.max(abs(known['Arm',name]-t))<.0001,name
        names.append(name)
    for k in ('T13-L','T13-R','slide-L','slide-R','hook-L','hook-R'):
        a,b=old.items[k],new.items[k]
        assert np.max(abs(a.world(F)-b.world(F)))<1.e-7
        assert a.part.code==b.part.code
        assert np.max(abs(bbox(move(b.part.solid,b.world(F))).ravel()-known['Arm',k+'_'+a.part.code]))<.0001
    for k,i in new.items.items():
        if i.group not in KITS:continue
        name=k+'_'+i.part.code
        t=move(i.part.solid,i.world(F))
        outputs.append((name,t,i.part.color))
        index.append([i.group,k,i.part.code,name,*bbox(t).ravel().round(6),round(adaptive_volume(t),6)])
    assert len(names)==59 and len(index)==114
    rec=export_step(outputs,MODULE,adaptive=True)
    assert rec[1]==rec[2]==114
    print(rec,flush=True)
    writecsv(C/'Module.csv','group id part key xmin ymin zmin xmax ymax zmax mm3'.split(),index)
    save(C/'Switch.json',dict(exclude=dict(Arm=names,Dress=list(TAIL)),
        included=114,step_sha256=digest(MODULE),retained_shims_mm=.35,pose='T1 @ C6 +32, T2 in dock',
        note='Portable rest not installed. L/R moving jaws and both T13 shims from Drive are retained exactly once.'))


def compose(name):
    assert name in ARMS
    units,skip=data()
    upstream=json.loads((DRIVE/'Readback.json').read_bytes())
    for k,(f,n)in units.items():
        if k not in ('Arm','Dress'):assert digest(ROOT/f)==upstream['inputs'][k],k
    repl=json.loads((C/'Switch.json').read_bytes())
    assert digest(MODULE)==repl['step_sha256']
    for tag,exclude in repl['exclude'].items():skip[tag].extend(exclude)
    # P0 is now the whole low bundle, including C01 up to the unchanged
    # Y11 hand-off. Its matching old subspan and two D01 screws are retired.
    assert skip.pop('P0')==['C01']
    skip['Y11']=['P0-C01-A']
    skip['Arm'].extend(['T1-stand.01_SH5-16','T1-stand.03_SH5-16'])
    units['P0']=(LOW/'P0-Low.step',22)
    if name=='S48':
        add=ASSIST/'STEP/S48-Module.step'
        assert digest(add)==json.loads((ASSIST/'Readback.json').read_bytes())['inputs']['S48']
        skip['Arm'].extend(k+'_'+k for k in REPLACED)
        units['S48']=(add,57)
    units['Saddle']=(LOW/'P0-Saddle.step',8)
    units[GROUP]=(MODULE,114)
    expected=upstream['solids']+114-59-3+8-2+(53 if name=='S48'else 0)
    assert sum(v[1]for v in units.values())-sum(len(x)for x in skip.values())==expected
    note=' W01 C6, T1 +32 mm with 0.35 mm shim pair. T2 in dock. P0-Low on D01. No portable support. M01 axis only. S48 is an unapproved independent option. Assembly fit study only.'
    rec=join(units,NAME+name,NAME+name+'-C6','Q',C,name+'.json',expected,skip=skip,note=note)
    assert rec['BB_mm']==upstream['BB_mm']


def imported(name):
    silent()
    rec=json.loads((C/(name+'.json')).read_bytes())
    f=ROOT/'build'/'stand'/(NAME+name+'.step')
    with zipfile.ZipFile(C/rec['file'])as z:
        assert z.namelist()==[f.name] and z.testzip()is None
        if not f.exists()or digest(f)!=rec['step_sha256']:
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(z.read(f.name))
    assert digest(f)==rec['step_sha256']
    doc,st=document()
    load(f,doc)
    root,=labels(st)
    ans={}
    for lab in labels(st,root):
        group=ref(st,lab)
        tag=labelname(group).split('-',2)[2]
        for i,node in enumerate(labels(st,group)):
            key=(tag,str(i+1),labelname(ref(st,node)))
            obj=st.GetShape_s(node)
            assert key not in ans and len(list(sub(obj)))==1,key
            ans[key]=obj
    assert len(ans)==rec['solids']
    assert not (set(k[2]for k in ans if k[0]=='Dress')&set(TAIL))
    g=[k[2]for k in ans if k[0]=='P0']
    assert len(g)==22 and 'P0-C01-A'in g and len([k for k in ans if k[0]=='Saddle'])==8
    return ans


def fit(name):
    obj=imported(name)
    keys=list(obj)
    body=list(obj.values())
    n=len(body)
    assert [k[0]for k in keys[n-114:]]==[GROUP]*114
    bb=np.array([bbox(t)for t in body])
    with (C/'Module.csv').open(encoding='utf-8-sig',newline='')as f:
        index={r['key']:r for r in csv.DictReader(f)}
    mv=mb=0.
    for i in range(n-114,n):
        row=index[keys[i][2]]
        b=np.array([float(row[k])for k in 'xmin ymin zmin xmax ymax zmax'.split()])
        mb=max(mb,float(abs(b-bb[i].ravel()).max()))
        mv=max(mv,abs(adaptive_volume(body[i])-float(row['mm3'])))
    print('recovered 114 tools, residual',mb,mv,flush=True)
    assert mb<.001 and mv<.002
    rows=[[group,i,k,*np.round(b.ravel(),5)] for (group,i,k),b in zip(keys,bb)]
    writecsv(C/(name+'-Index.csv'),'group n key xmin ymin zmin xmax ymax zmax'.split(),rows)
    close=[]
    pairs=exact=control=nodes=extra=0
    conflicts=[]
    lows={}
    indices={deck:np.array([i for i,k in enumerate(keys)if k[0]==deck])for deck in LINES}
    bywire=Counter()
    @lru_cache(None)
    def cell(i):return cells(body[i])
    for i in range(n-114,n):
        k=keys[i][2]
        if (n-i)%10==0:print(k,'exact',exact,'control',control,flush=True)
        pairs+=i
        sep=np.maximum(bb[:i,0]-bb[i,1],bb[i,0]-bb[:i,1])
        lower=np.linalg.norm(sep.clip(min=0.),axis=1)
        for j in np.flatnonzero(lower<=1.):
            deck,num,p=keys[j]
            if deck in LINES:
                c=cell(j)
                nodes+=len(c)
                r=grid(body[i],bb[j],bb[i],c)
                if r is not None:
                    d,ex=r
                    control+=1
                    extra+=ex
                    close.append([k,deck,p,num,round(float(lower[j]),6),round(d,7),'','control'])
                    lower[j]=d
                    continue
                print('checking cable candidate',k,deck,p,len(c),flush=True)
                bywire[p]+=1
            d=distance(body[i],body[j])
            exact+=1
            vol=0.
            if d<1.e-6:
                vol=common(body[i],body[j])
                if vol>.0001:
                    conflicts.append([k,deck,p,float(vol)])
                    print('volume',conflicts[-1],flush=True)
            close.append([k,deck,p,num,round(float(lower[j]),6),round(d,7),round(vol,8),'BRep'])
            lower[j]=d
        for deck,ix in indices.items():
            j=ix[lower[ix].argmin()]
            if deck not in lows or lows[deck][0]>lower[j]:
                lows[deck]=[float(lower[j]),k,keys[j][2]]
    assert pairs==114*(n-114)+114*113//2
    writecsv(C/(name+'-Near.csv'),'Q26 group other n bounds_mm gap_mm common_mm3 method'.split(),close)
    report=dict(solids=n,tool_solids=114,exact_near=exact,control_filtered=control,
         control_cells=nodes,cell_exact=extra,cable_exact=dict(bywire),
         max_module_volume_error_mm3=mv,max_module_BB_error_mm=mb,
         pairs=pairs,interference=conflicts,overlap_limit_mm3=.0001,
         cable_or_tap_lower_mm={k:[round(v[0],6),*v[1:]]for k,v in lows.items()},
         scope='W01 C6 +32 mm. Q26 versus all groups in the imported STEP and within Q26. 1 mm AABB filter, cable control hulls and OCCT on remaining candidates. No dynamic or mechanism claim.')
    save(BUILD/(name+'-fit.json'),report)
    print(report,flush=True)
    assert not conflicts
    save(C/(name+'-Fit.json'),report)


if __name__=='__main__':
    C.mkdir(parents=True,exist_ok=True)
    if len(sys.argv)==1 or 'heads'in sys.argv:parts()
    for k in ARMS:
        if len(sys.argv)==1 or 'build'+k in sys.argv:compose(k)
        if len(sys.argv)==1 or 'fit'+k in sys.argv:fit(k)
