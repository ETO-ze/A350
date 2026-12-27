"""Bench assembly of A62Q, K26 and the dual service saddle only.

All geometry is in J6 u,d,v. Use closed rigid plugs to test insertion, before
tying tubes. No pneumatic or electrical supplier internals, live commissioning,
force fit or threaded geometry. Do not infer customer clearance to a master.
"""
from .wrist_parts import (build_station,nominal,move,offset,rx,ry,get,export_step,writecsv,
       bbox,common,valid,props,w,BOLT,LUG,cyl,box)
from a350.vision import s,write
import numpy as np
import time,sys
from itertools import combinations

D=s.ROOT/'assembly'/'Q1C'/'Bench'
BLUE='376982'
def add_names(root,n=2):
    return [root+'.'+str(i).zfill(2)for i in range(1,n+1)]
def setup():
    a=nominal(build_station(),relieve=False)
    names={'A61','A62','K26','Q61','Q62','QS-LS7','QS-LS8','QN3-1','QN3-2'}|{'Q63-'+str(i)for i in range(1,5)}
    names.update(k for k,v in a.items.items()if v.group=='6'and k.startswith(('A62.','K26.','Q61.','Q62.')))
    assert len(names)==21,len(names)
    out={k:(get(a,k),a.items[k].part.color)for k in sorted(names)}
    for key,lead in zip(('QS-LS7','QS-LS8'),w.LEADS):
        a,b=bbox(out[key][0]);assert np.allclose(b-a,[12.,12.,48.])
        assert np.allclose((b+a)/2,[95.,lead.plug_d,-54.])
        out[key]=out[key][0],BLUE
    gauge=move(cyl(8.4,0.,38.),offset(-19.,97.,-89.)@ry(90.))
    out['K26-test']=gauge,'348567'
    return out
def sequence():
    # Loose nuts are located from above before fitting their through bolts.
    return [
        ('A62Q','A62',-2,36.),('A62-s','A62.01 A62.02',-2,22.),
        ('Q61','Q61',2,30.),('Q61-s','Q61.01 Q61.02',2,22.),
        ('K26-g','K26-test',2,25.),('K26','K26',2,26.),('K26-s','K26.01 K26.02',2,32.),
        ('lining-a','Q63-2 Q63-4',1,29.),('plugs','QS-LS7 QS-LS8',1,30.),
        ('lining-b','Q63-1 Q63-3',1,32.),('cover','Q62',1,39.),
        ('nuts','QN3-1 QN3-2',3,39.),('screws','Q62.01 Q62.02',1,40.)]
def enter(axis,length):
    d=np.zeros(3);d[abs(axis)-1]=np.sign(axis)*length
    return d
def directions(a):
    return ('+'if a>0 else '-')+'udv'[abs(a)-1]
def check(parts):
    born=['A61'];out=[]
    bounds={k:bbox(sh)for k,(sh,co)in parts.items()}
    alltests=[];tools=[]
    for i,(op,names,axis,L)in enumerate(sequence(),1):
        seg=names.split()
        assert set(seg).isdisjoint(born)
        scans=np.unique(np.r_[np.arange(0.,L+.01,1.),np.arange(0.,1.,.1)])[::-1]
        hits=[];n=0;dv=0.
        t=time.perf_counter()
        for d in scans:
            dr=enter(axis,d)
            for k in seg:
                low,hi=bounds[k]+dr
                for j in born:
                    if np.any(np.minimum(hi,bounds[j][1])-np.maximum(low,bounds[j][0])<.00001):continue
                    m=move(parts[k][0],offset(*dr))
                    vol=common(m,parts[j][0]);n+=1;dv=max(dv,vol)
                    if vol>.001:hits.append((k,j,round(d,3),round(vol,6)))
        for j,k in combinations(seg,2):
            vol=common(parts[k][0],parts[j][0]);n+=1;dv=max(dv,vol)
            if vol>.001:hits.append((k,j,0.,round(vol,6)))
        print(op,'tested',n,round(time.perf_counter()-t,2),len(hits),hits[:4],flush=True)
        out.append([i,op,names,directions(axis),L,len(scans),n,round(dv,8),len(hits)])
        born+=seg
        if hits:alltests+=hits
        def tool(name,sh,skip):
            results=[]
            for k in born:
                if k in skip:continue
                a,b=bbox(sh);c,d=bounds[k]
                if np.any(np.minimum(b,d)-np.maximum(a,c)<.00001):continue
                vol=common(sh,parts[k][0])
                if vol>.001:results.append((name,k,0.,round(vol,6)))
            tools.append([i,name,len(born)-len(skip),len(results)])
            alltests.extend(results)
            if results:print('tool',results,flush=True)
        if op=='A62-s':
            for x in (-7.,7.):
                tool('A62 / '+str(x),move(cyl(3.25,0.,90.),offset(x,75.5,-27.8)@rx(90.)),set())
        if op=='Q61-s':
            for u,v in LUG:tool('Q61 / '+str(v),move(cyl(3.25,0.,90.),offset(u,95.,v)@rx(-90.)),set())
        if op=='K26-s':
            for v in (-102.45,-75.55):
                tool('K26 / '+str(v),move(cyl(3.25,0.,90.),offset(0.,114.,v)@rx(-90.)),set())
        if op=='screws':
            for j,(d,v)in enumerate(BOLT,1):
                tool('Q62 / '+str(j),move(cyl(3.25,0.,90.),offset(107.5,d,v)@ry(90.)),set())
                tool('QN3 / '+str(j),box(82.95,85.5,d-5.5,d+5.5,v-5.,v+68.),{'Q62.0'+str(j),'QN3-'+str(j)})
    assert sorted(parts)==sorted(born)
    assert not alltests,(len(alltests),alltests[:6])
    assert len(tools)==10
    return out,tools

def exploded():
    # Illustration only, mixed directions. The table above has the real
    # insertion sense and final approach distance of each sampled operation.
    return {k:enter(ax,l)for names,ax,l in [
        ('A61',2,0.),('A62',-2,20.),('A62.01 A62.02',-2,45.),
        ('Q61',2,5.),('Q61.01 Q61.02',2,23.),
        ('K26-test',2,1.),('K26',2,24.),('K26.01 K26.02',2,56.),
        ('Q63-2 Q63-4',1,13.),('QS-LS7 QS-LS8',1,32.),
        ('Q63-1 Q63-3',1,52.),('Q62',1,68.),('QN3-1 QN3-2',3,42.),
        ('Q62.01 Q62.02',1,107.)] for k in names.split()}

def main():
    parts=setup()
    out,tools=check(parts)
    D.mkdir(exist_ok=True,parents=True)
    writecsv(D/'Approach.csv','step key instances enter_from stroke_mm stations BRep_pairs peak_overlap_mm3 conflicts'.split(),out)
    writecsv(D/'Access.csv','step tool bodies conflicts'.split(),tools)
    coords=exploded();assert set(coords)==set(parts)
    for k in ('Q63-1','Q63-2','Q63-3','Q63-4','QS-LS7','QS-LS8','Q62','Q62.01','Q62.02','QN3-1','QN3-2'):
        coords[k]+=coords['Q61']
    writecsv(D/'Offsets.csv','instance du dd dv'.split(),[[k,*v]for k,v in coords.items()])
    rb=[]
    for key,exp in [('Fit',False),('Exploded',True)]:
        p=[(k,move(b,offset(*coords[k]))if exp else b,c) for k,(b,c) in parts.items()]
        if exp:
            for (k,b,_),(j,w,_)in combinations(p,2):
                if np.any(np.min([bbox(b)[1],bbox(w)[1]],0)-np.max([bbox(b)[0],bbox(w)[0]],0)<1.e-5):continue
                assert common(b,w)<.001,(k,j)
        rb.append(export_step(p,D/('Q1-'+key+'.step')))
    writecsv(D/'Readback.csv','file instances solids CAD_mm3 STEP_mm3 status'.split(),rb)
    write(D/'Bench.json',dict(scope='J6 u,d,v axes. Isolated subassembly. Approximate screw solids. Loose rigid sleeves, two dummy plugs and 16.8 gauge. No actual cable, preloads, threads, wrist, supplier tool changer, live I/O or human reach. Approach points 1 mm apart, last 1 mm by 0.1 mm. Rigid pair overlap threshold 0.001 cubic mm. Exploded view for identification only.',
        solids=len(parts),steps=len(out),stations=sum(r[5]for r in out),exact_pairs=sum(r[6]for r in out),
        tool_positions=len(tools),conflicts=sum(r[-1]for r in out+tools)))
    print('verified',rb,flush=True)
if __name__=='__main__':main()
