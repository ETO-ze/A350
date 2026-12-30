"""Issue only customer parts. Seated, bare and parked STEP files are reference.
Q26H/K share RFQ axes with their cable, all others use their part datums.
"""
import os,sys,csv,zipfile
from collections import Counter
from pathlib import Path
from itertools import chain
import ezdxf
import numpy as np
from .q26 import (MOVING,STOCK,STAND,WIRING,KITS,BUILD,DEST,STEP,SIDES,fixture,
                  bank,bolt_check,state,BASE_X,STAGE_Y)
from .q26_path import base,moved,chair,stages,parking,w01,scene,category
from .q26_tail import ROOT as YT,FORMER,LEADS,PA,MID
from .q26_motion import save
from .geometry import (move,offset,rx,ry,rz,YP,I,props,bbox,sub,Part,valid)
from .profiles import section,read_profile
from .projection import read_step
from .wrist_parts import distance,common
from .export import export_step,export_stl,writecsv,triangles,adaptive_volume

def put(n,h,rows):
    writecsv(DEST/(n+'.csv'),h.split(),rows)

def stock():
    a,history=base()
    jig=fixture()
    b={**a.parts,**jig.parts}
    return {k:b[k]for k in STOCK}

def issued():
    return chain(base()[0].items.values(),fixture().items.values())

def dxf(s):
    path=DEST/'DXF'/'Q26E.dxf'
    path.parent.mkdir(exist_ok=True)
    loops,circles=section(s,.50)
    doc=ezdxf.new('R2010',units=ezdxf.units.MM)
    doc.header['$MEASUREMENT']=1
    model=doc.modelspace()
    for p in loops:model.add_lwpolyline(p,format='xyb',close=True)
    for p,r in circles:model.add_circle(p,r)
    doc.saveas(path)
    obj,num=read_profile(path,0.,1.)
    a=props(s)[0]
    b=props(obj)[0]
    v=common(obj,s)
    assert num==3 and max(abs(a-v),abs(b-v))<1.e-6
    return [path.name,num,round(a,6),round(b,6),round(v,6)]

def parts():
    DEST.mkdir(parents=True,exist_ok=True)
    a,history=base()
    order=stock()
    parts=[]
    holes=[]
    printout=[]
    done=[]
    for k,p in order.items():
        instances=[x.name for x in issued()if x.part.code==k]
        count=len(instances)
        v,c,b,m=p.data
        assert count>0
        parts.append([k,p.desc,count,p.material,p.method,*np.ptp(b,axis=0).round(5),
             round(m*1e3,5),round(m*count*1e3,5),' '.join(instances),p.note])
        for j,h in enumerate(p.holes,1):
            holes.append([k,j,*np.round(h.p,6),*h.normal,h.diameter,h.depth,
                        f'M{h.tap:g}'if h.tap else '',h.cb or '',h.cb_depth or '','通'if h.through else '盲',h.note])
        result=export_step([(k,p.solid,p.color)],STEP/(k+'.step'),adaptive=True)
        done.append(result)
        print(k,count,result[-1],flush=True)
        if k=='Q26E':
            put('Cut','file contours cad_mm3 dxf_mm3 common_mm3',[dxf(read_step(STEP/(k+'.step')))])
        if p.method=='SLS':
            pitch={'Q26H':90.,'Q26K':-90.}.get(k,0.)
            rot=ry(pitch)
            shift=-bbox(move(p.solid,rot))[0]
            item=Part(k,p.desc,move(p.solid,offset(*shift)@rot),p.material,p.color,'SLS')
            triangles(item.solid,.014,.14)
            num,vol=export_stl(item,DEST/'STL'/(k+'.stl'))
            rel=abs(vol/v-1.)
            printout.append([k,pitch,*shift.round(6),num,round(v,5),round(vol,5),round(rel*100.,6),'PASS'])
    put('Parts','code description qty stock process X Y Z g total_g instances detail',parts)
    put('Holes','code index X Y Z nx ny nz nominal_drill_mm depth_mm thread cb_mm cb_depth_mm kind detail',holes)
    put('Print','code rotate_Y_deg translate_X translate_Y translate_Z triangles solid_mm3 STL_mm3 difference_pct watertight',printout)
    put('Readback','file items bodies volume_mm3 readback_mm3 result',done)
    bolts=bolt_check(a,state())
    cols='id base hole target receiving_hole part m length grip engagement max_depth projection_mm axis_delta_mm note'
    put('Fasteners',cols,[[x[u]for u in cols.split()]for x in bolts])
    put('Delta','tool install ref part g',[(k,s,n,p,round(g,6))for k,s,n,p,g in history])
    assert len(order)==12 and len(printout)==4 and len(bolts)==49
    print('parts',len(order),'custom pieces',sum(r[2]for r in parts),
          'holes',len(holes),'print',len(printout),'bolts',len(bolts),flush=True)

def placements(k,mode):
    a,_=base()
    x=bank(a,k)
    c=chair(k)
    if mode=='seated':return x
    if mode=='bare':return {n:t for n,t in x.items()if n in scene(k)[1]}
    if mode=='rest':return c
    if mode=='parked':
        v=offset(*stages(k)[-1])
        return {**c,**{n:(i,v@t)for n,(i,t)in x.items() if category(k,n)=='slide'},
                **{n:(a.items[n],p)for n,p in parking(k).items()}}
    raise ValueError(mode)

def refs():
    rows=[]
    labels=[]
    used=[]
    for k in KITS:
        for mode in ('seated','bare','parked'):
            forms=placements(k,mode)
            name=k+'-'+mode
            G=w01(k)
            items=[]
            for n,(i,t)in forms.items():
                b=move(i.part.solid,G@t)
                items.append((n+'_'+i.part.code,b,i.part.color))
                labels.append([name,n,i.part.code,category(k,n)if n not in chair_keys else'rest',
                    *bbox(b).flatten().round(5),round(adaptive_volume(b),6)])
                if mode=='seated' or n in chair_keys and k=='T1':
                    part=i.part
                    used.append([k if n not in chair_keys else'P',n,part.code,part.desc,part.method,
                         part.material,round(part.data[3]*1000.,6),part.note])
            print(name,len(items),flush=True)
            rows.append(export_step(items,DEST/'Fit'/(name+'.step'),adaptive=True))
    put('Fit/Index','pose id code group X0 Y0 Z0 X1 Y1 Z1 mm3',labels)
    put('Fit/Readback','file items bodies volume_mm3 readback_mm3 result',rows)
    put('Installation','set id part description process material g detail',used)
    print('fit',len(rows),len(used),flush=True)

chair_keys={x for x in fixture().items}
if __name__=='__main__':
    if len(sys.argv)==1 or 'parts'in sys.argv:parts()
    if len(sys.argv)==1 or 'refs'in sys.argv:refs()
