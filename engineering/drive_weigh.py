"""Measure wire by stock and added hardware by seat. Offline sensitivity only."""
from collections import defaultdict
from copy import copy
import numpy as np
from scipy.interpolate import PPoly
from .drive_load import AXES,read_arrays
from .drive_virtual import Sequence,Field,NAMES,CACHE,METHODS,scenario
from .drive_material import OUT,DRIVE,TOTAL,Material
from .qc_request import read,write

def stock():
    table={}
    for code,kind,_,rate,grams,_ in read(DRIVE/'Moving.csv')[1:]:
        if float(grams)<=0. or not float(rate):continue
        if kind=='power':
            k='LINE-24' if int(code.split('-')[-1])%2 else 'LINE-25'
        else:k={'bus':'LINE-21','thin':'LINE-18','AH':'LINE-22',
                'sleeve':'Sleeve','SQ':'QSL','EM':'EM','SL':'SL'}[kind]
        table[code]=(k,float(rate))
    return table
def label_map():
    lines={row[0]:row[1]for row in read(DRIVE/'Stock.csv')[1:]}
    labels={**lines,'EM':'EM 八芯线身，不含插头','SL':'SL7 与 SL8 三芯线身，不含插头',
        'QSL':'两根短尾线线身','Sleeve':'活动段护套，按装机伸展比例量',
        'Y12':'K19Y 比 K19 的净增加','Y22':'K16Y 比 K16 的净增加',
        **{k:k+' 单件'for k in ('K23A','K23B','K23C')}}
    for k in ('Y12','Y21','Y22'):
        labels.update({k+'-'+c:k+' '+text for c,text in (('sealed','两极分接件增量，扣掉原线'),
              ('soft','软衬与绑扎件'),('K17Z','一只 K17Z'),('fasteners','两套新增紧固件合计'))})
    return labels
def partition(m):
    wires=stock()
    picks={};basis={};sums=defaultdict(float)
    for h in m.items.values():
        if h.key in wires:k,ref=wires[h.key]
        else:
            k=h.key if h.key not in ('sealed','fasteners','K17Z','soft') else h.name.split('/')[0]+'-'+h.key
            ref=None
        if k in basis:assert basis[k]==ref
        basis[k]=ref
        sums[k]+=float(m.weights[h.group][h.cut].sum()*1000)
        picks.setdefault(h.group,{}).setdefault(k,[]).extend(range(h.start,h.end))
    meta={}
    for name,grams in sorted(sums.items()):
        rate=basis[name]
        meta[name]=[label_map()[name],'g/m'if rate else'g',rate or round(grams,9),round(grams,9)]
    assert abs(sum(r[-1]for r in meta.values())-TOTAL)<1.e-7
    return meta,picks
def partial(group,pick):
    # Select the same material cells in each of the spline coefficient
    # arrays. Re-fitting an independently moving cable would change its mass.
    g=copy(group)
    g.mass=group.mass[pick]
    g.reference=group.reference[pick]
    def slim(pp):
        if pp is None:return None
        return PPoly.construct_fast(np.ascontiguousarray(pp.c[:,:,pick]),pp.x,extrapolate=False)
    g.charts={k:(slim(f),slim(a),b) for k,(f,a,b)in group.charts.items()}
    return g
def solve():
    pitch,step,delta=METHODS['fine']
    m=Material(pitch)
    meta,picks=partition(m)
    print(len(meta),'batches',flush=True)
    series={name:Sequence(scenario(i))for i,name in enumerate(NAMES)}
    rows={n:np.zeros((len(meta),seq.n,6))for n,seq in series.items()}
    lookup=list(meta)
    for key,groups in picks.items():
        for wide in ([False,True]if key=='P2'else[False]):
            g=Field(m,key,step,delta,wide)
            for code,ids in groups.items():
                view=partial(g,ids)
                for name,seq in series.items():
                    if key=='P2'and wide!=(name=='R350'):continue
                    rows[name][lookup.index(code)]+=seq.trace(view)[:,:6]
                del view
            print('summed',key,'W01E'if wide else'',len(groups),flush=True)
            del g
    check=[];data=[]
    for name,x in rows.items():
        v=read_arrays(name,'fine')
        check.append(float(abs(v['new'][:,:6]-x.sum(axis=0)).max()))
        # Keep all unrounded histories local for independent replay tests.
        np.savez(CACHE/('components-'+name+'.npz'),codes=lookup,nm=x)
        for code,r in zip(lookup,x,strict=True):
            # Outward quantisation of each peak by sample, in N m.
            bound=np.ceil(np.max(abs(r),axis=0)*1.e10)*1.e-10
            data.append([name,code,*np.round(bound,10)])
    assert max(check)<1.e-11
    write(OUT/'Responses.csv',['path','id',*AXES],data)
    write(OUT/'Batches.csv',['id','物料','单位','名义值','分布质量_g'],
          [[k,*v]for k,v in meta.items()])
    print('residual',max(check),'Nm',len(data),flush=True)
if __name__=='__main__':solve()
