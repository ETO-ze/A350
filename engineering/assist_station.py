"""Rebuild the Drive-C6 STEP with exactly four bodies exchanged.

Round-trip names, bounding boxes and volumes. Then check every unordered
pair involving at least one S48 shape in the actual re-imported reference
station. This is not the swept check; see assist_sweep.
"""
import json
from .assist_cells import cells,grid
from functools import lru_cache
import zipfile
import sys
import numpy as np
from a350.spec import ROOT
from .workcell import (document,load,labels,ref,labelname,join)
from .drive_cell import data,DEST
from .strand_path import carrying
from .assist_model import (D,CACHE,REPLACED,armset,coordinates,build)
from .assist_load import digest
from .geometry import bbox,move,props,sub
from .export import silent,writecsv,export_step
from .wrist_parts import distance,common

NAME='A350-S48-Drive'
STEP=D/'STEP'
PARENT=DEST/'Readback.json'


def write(name,m):
    (D/name).write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


def main():
    a=build()
    items=armset(a)
    q=carrying()
    F=coordinates(q)
    step=STEP/'S48-Module.step'
    rec=export_step([(k+'_'+i.part.code,move(i.part.solid,i.world(F)),i.part.color)
                     for k,i in items.items()],step)
    assert rec[1]==rec[2]==len(items)
    print(rec,flush=True)
    units,skip=data()
    upstream=json.loads(PARENT.read_bytes())
    for k,(f,n)in units.items():
        assert digest(ROOT/f)==upstream['inputs'][k],k
    skip['Arm'].extend(k+'_'+k for k in REPLACED)
    units['S48']=(step,len(items))
    expected=upstream['solids']+len(items)-len(REPLACED)
    note=' Optional S48 with three cover standoffs. At W01, T1 +32 mm, C6. Nominal C3.5 fitting envelopes. Reference for passive fit only.'
    record=join(units,NAME,NAME+'-C6','S',D,'Readback.json',expected,skip=skip,note=note)
    assert record['BB_mm']==upstream['BB_mm']


def imported():
    silent()
    rec=json.loads((D/'Readback.json').read_bytes())
    f=ROOT/'build'/'stand'/(NAME+'.step')
    if not f.exists()or digest(f)!=rec['step_sha256']:
        with zipfile.ZipFile(D/rec['file'])as z:
            assert z.namelist()==[f.name]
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
    return ans


def fit():
    objects=imported()
    keys=list(objects)
    body=[objects[k]for k in keys]
    bb=np.array([bbox(t)for t in body])
    clear=[]
    close=[]
    checks=0
    collisions=[]
    minimum={}
    pairs=0
    cable=('Dress','P0','Trunk','Bus1-Trunk','Y21-Trunk','Y11','Y12','M3','Y21','Y22')
    @lru_cache(None)
    def cells_at(i):return cells(body[i])
    bygrid=0
    boxes=0
    extra=0
    for i,k in enumerate(keys):
        if k[0]!='S48':continue
        print('checking',k[1:],'near',checks,'control',bygrid,flush=True)
        sep=np.maximum(bb[:,0]-bb[i,1],bb[i,0]-bb[:,1])
        lower=np.linalg.norm(sep.clip(min=0.),axis=1)
        pairs+=i
        for j in np.flatnonzero(lower[:i]<=1.):
            other=keys[j]
            if other[0]in cable:
                bound=cells_at(j)
                boxes+=len(bound)
                r=grid(body[i],bb[j],bb[i],bound)
                if r is not None:
                    d,ex=r
                    extra+=ex
                    bygrid+=1
                    close.append([k[2],other[0],other[2],round(float(lower[j]),6),round(d,6),'','control'])
                    lower[j]=d
                    continue
                print('OCC cable candidate',k[2],other,len(bound),flush=True)
            d=distance(body[i],body[j])
            checks+=1
            v=0.
            if d<1.e-6:
                v=common(body[i],body[j])
                if v>.0001:
                    collisions.append((k,other,v))
                    print('overlap',k,other,v,flush=True)
            close.append([k[2],other[0],other[2],round(float(lower[j]),6),round(d,7),round(v,8),'BRep'])
            lower[j]=d
        for deck in cable:
            ix=[j for j,p in enumerate(keys)if p[0]==deck]
            j=min(ix,key=lambda p:lower[p])
            if deck not in minimum or minimum[deck][0]>lower[j]:
                minimum[deck]=[float(lower[j]),k[2],keys[j][2]]
    trace=[[group,i,k,*np.round(box.ravel(),5)]for (group,i,k),box in zip(keys,bb)]
    writecsv(D/'Structure.csv','group n key xmin ymin zmin xmax ymax zmax'.split(),trace)
    writecsv(D/'Received.csv','S48 group other bounds_mm gap_mm common_mm3 method'.split(),close)
    got=dict(solids=len(body),variant=len([k for k in keys if k[0]=='S48']),pairs=pairs,exact_near=checks,
             control_filtered=bygrid,control_cells=boxes,cell_exact=extra,interference=collisions,cable_or_tap_lower_mm={k:[round(v[0],6),*v[1:]]for k,v in minimum.items()},
             scope='W01 reference, S48 versus original and within S48. Bounding boxes then OCCT within 1 mm. Cable groups first use conservative spline control boxes, then OCCT on unresolved cases. Values marked control are lower bounds. No person, workpiece hold or internal mechanism evaluated.')
    assert pairs==got['variant']*(len(body)-.5*(got['variant']+1))
    write('Fit.json',got)
    print(got,flush=True)
    assert not collisions


if __name__=='__main__':
    if len(sys.argv)==1 or 'build'in sys.argv:main()
    if len(sys.argv)==1 or 'fit'in sys.argv:fit()
