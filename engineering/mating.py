"""Check terminal straight approaches of preassembled mechanical modules.

Each motion is expressed *outwards* from contact in the named local frame.
Rows of a node are in reverse order (disassembly). At the start of a node,
only the fasteners of that operation are removed.
"""
from pathlib import Path
from itertools import product
import json,math,sys
import numpy as np
import fcl
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from a350.kinematics import offset
from .geometry import move,props,I,Part
from .export import writecsv,triangles
from .validation import state
from .sequence import Plan,OUT,label

# node | rigid group | frame and positive outward vector | test span (mm)
ARM="""
W1|W22-*|0+Z|40
W2|W21-*|0-Z|75
B1|B02-*|0+Z|80
B2|J1S J1R|0-Z|65
B3|M1|0-Y|25
B3|B04|1+Z|36
B4|RU85-O RU85-I|0+Z|45
B5|@B4|0+Z|95
B6|@B5C|0+Z|90
B7|A11|1+Z|55
B8|@B7|0+Z|95
B8|B05|0+Z|50
B9|A13|1+X|80
H1|M2D|1-Y|35
H1|M2V|1-Y|35
H1|J2S J2R|1-X|85
H2|M3|2+Z|35
H2|J3S J3R|2-X|76
H3|@H2|2+X|100
H3|A12|2+X|48
H4|A31|3+X|76
H4|A22|3+X|35
R1|M4|3+Z|30
R1|A32|3+Y|45
R2|A34|3+Y|40
R3|RU42-O RU42-I|3+Y|45
R3|A33|3+Y|30
R4|A41|4+Y|50
R4|A35|4+Y|35
R5|@R4|3-X|100
R6|A42|4-X|85
R7|M5|4+Y|28
R7|J5S J5R|4+X|80
F1|M6|5-X|35
F1|J6S J6R|5+Y|60
F2|A54|5-X|52
F3|A52|5+X|65
F4|@F3|5+X|115
F4|A51|5+X|28
F5|A62|6-Y|72
F6|@F5|6+Y|86
F7|M01 SIP-P1 SIP-P2|6+Y|60
F8|QC-M M8M MC-*|6+Y|62
L1|K26|6+Y|36
L1|K24|5+Y|36
L2|M8-cable-main|6-Z|46
L2|K16|4-X|42
L2|K15|4-X|42
L3|K12|2+X|50
L3|K11|2+X|30
L3|K14-*|2-X|45
L3|K13-*|2-X|45
B5C|K01 K03|0-Y|110
B5C|K02|0+Y|110
L5|K21-1|0+Z|103
L5|K21-2|0+Z|103
L6|K19|1+Z|58
L6|K18-*|0+Z|58
L6|K17-*|0+Z|72
D1|T1-eye|0+Z|48
D1|T1-pin*|0+Z|62
D2|T2-eye|0+Z|48
D2|T2-pin*|0+Z|62
D3|@D1 T1-SEN T1-nut*|0+Z|135
D3|@D2 T2-SEN T2-nut*|0+Z|135
N1|Nest-*|0+Z|60
N2|Mark*|0+Z|8
V1|V02|0+Z|50
V2|@V1|0+Z|90
V3|V03|0-Y|70
V4|CAM|0-Y|52
V5|LDR|0-Z|55
V6|OPT|0-Z|60
V6|@V4|0-Y|80
V7|@V5 V06-*|0-Z|78
V8|V08-*|0+Y|55
V8|V07-*|0+Y|55
G1|T1-S T1-pilot T1-D|T1+Y|55
G2|MH16 slide-L slide-R|T1+Y|55
G3|hook-L|T1-X|20
G3|hook-R|T1+X|20
G4|@G3|T1+Y|65
U1|T2-S T2-pilot T2-D|T2+Y|55
U2|T22-*|T2+Y|35
U3|@U2|T2+Y|45
U5|@U4|T2+Y|66
P1|P02|loadT1+Z|48
P2|P12|loadT1+Z|24
P2|P11|loadT1+Z|26
Z1|@G5|0+Z|80
Z1|@U6|0+Z|80
Z1|@P3|0+Z|50
"""
PANEL="""
E1|Stand-*|0+Z|50
E2|R02 R03|0+Z|42
E2|R02-nut* R03-nut*|0-Z|16
E3|Stand-*-45-?|0+Z|50
E3|@E1|0+Z|50
E3|*-riser|0+Z|18
E5|S2|0+Z|45
E5|FIO|0+Z|45
E7|Trim-S2|0+Z|35
E7|Lens-S2|0+Z|32
E8|Trim-FIO|0+Z|35
E8|Lens-FIO|0+Z|32
E9|@E7|0+Z|85
E9|@E8|0+Z|85
"""
def to_move(plan,op,words):
    from fnmatch import fnmatchcase
    part=[]
    for token in words.split():
        if token.startswith('@'):
            assert token[1:]in op.prev
            part+=plan.nodes[token[1:]].content
        else:
            add=[n for n in op.new if fnmatchcase(n,token)]
            if not add:raise ValueError((op.code,token))
            part+=add
    assert len(set(part))==len(part)
    return part
def tests(plan,F):
    entries=ARM if plan.name=='arm'else PANEL
    working={}
    for line in entries.strip().splitlines():
        key,group,axis,span=line.split('|')
        op=plan.nodes[key]
        names=to_move(plan,op,group)
        rest=working.setdefault(key,[k for k in op.content if k not in op.bolts])
        for n in names:rest.remove(n)
        direction=F[axis[:-2]][:3,'XYZ'.index(axis[-1])]*(1 if axis[-2]=='+'else -1)
        assert len(names)and len(rest)
        yield key,group,axis,float(span),direction,names,rest[:]
def get_assembly(k):
    if k=='arm':
        from .station import build_station
        return build_station(),state()
    from .rack import build
    return build(),{'0':I}
def meshes(A,F):
    bvh={};instances={};solid={}
    for k,i in A.items.items():
        if i.part.code not in bvh:
            v,f=triangles(i.part.solid,.016,.145)
            b=fcl.BVHModel();b.beginModel(len(f),len(v))
            b.addSubModel(np.asarray(v,float),f);b.endModel()
            bvh[i.part.code]=b,v
        b,v=bvh[i.part.code]
        pos=i.world(F)
        pts=np.asarray(v,float)@pos[:3,:3].T+pos[:3,3]
        obj=fcl.CollisionObject(b)
        obj.setTransform(fcl.Transform(pos[:3,:3],pos[:3,3]))
        instances[k]=(obj,pos,pts.min(axis=0),pts.max(axis=0))
        solid[k]=move(i.part.solid,pos)
    return instances,solid
def panel_hardware(A):
    from .rack import spec,solids,split,bodies,board_transform
    from .console import LOCATION
    spines={};rows=spec(spines)
    bundle,plugs,clips=solids(A,rows,spines)
    stubs,legs=split(A,rows)
    grouped={j:[]for j in ('FIO','S2','Loom')}
    for label in LOCATION:
        for idx,s,col in bodies(label):
            name=label+'-'+idx
            A.put(Part(name,idx,s,'成品',col,'外购'),T=board_transform(label),name=name)
            grouped[label].append(name)
    for name,(shape,col) in (bundle|stubs).items():
        A.put(Part(name,name,shape,'成品',col,'外购'),T=I,name=name)
        grouped['Loom'].append(name)
    assert len(A.items)==800
    return grouped
def evaluate(k,step=.25,only=()):
    plan=Plan(k)
    A,F=get_assembly(k)
    assert set(plan.tf)==set(A.items)
    extra=panel_hardware(A)if k=='panel'else {}
    objs,solid=meshes(A,F)
    allrows=[];bad=[]
    for code,title,axis,span,dir,names,rest in tests(plan,F):
        if only and code not in only:continue
        if k=='panel':
            for board in ('S2','FIO'):
                if board in names:names+=extra[board]
                if board in rest:rest+=extra[board]
            if code=='E9':rest+=extra['Loom']
        # Include near-contact samples. The final position is checked by CAD assembly.
        factors=np.unique(np.r_[.025,.1,.25,np.arange(step,span,step),span])
        checks=contacts=boolean=0;fail=[]
        for a,b in product(names,rest):
            x,pos,lo,hi=objs[a]
            y,st,low,high=objs[b]
            v=dir*span
            if np.any(np.maximum(hi,hi+v)<low-.001)or np.any(np.minimum(lo,lo+v)>high+.001):continue
            t=factors[:,None]*dir
            ix=np.where(np.all((t+hi>low-.0001)&(t+lo<high+.0001),axis=1))[0]
            if not len(ix):continue
            kept=[]
            for j in ix:
                x.setTransform(fcl.Transform(pos[:3,:3],pos[:3,3]+t[j]))
                checks+=1
                if fcl.collide(x,y,fcl.CollisionRequest(),fcl.CollisionResult()):kept.append(j)
            x.setTransform(fcl.Transform(pos[:3,:3],pos[:3,3]))
            if not kept:continue
            contacts+=len(kept)
            for j in kept:
                moving=move(solid[a],offset(*t[j]))
                op=BRepAlgoAPI_Common(moving,solid[b])
                if not op.IsDone():raise ValueError((a,b,'CAD boolean'))
                vol=abs(props(op.Shape())[0]);boolean+=1
                if vol>.0001:
                    fail.append([code,a,b,float(factors[j]),round(vol,5)])
                    break
        print(code,title,axis,span,checks,contacts,boolean,fail[:4],flush=True)
        bad.extend(fail)
        allrows.append([k,label(code),title,axis,int(span),*dir.round(8),len(names),len(rest),len(factors),checks,contacts,boolean,len(fail)])
    return allrows,bad
def main():
    data=[];fail=[]
    for k in ('arm','panel'):
        r,b=evaluate(k,only=sys.argv[1:]);data+=r;fail+=b
    if fail:
        print('Collision',fail,flush=True)
        raise ValueError('revise paths')
    if len(sys.argv)==1:
        writecsv(OUT/'Approach.csv','set op moving local_outward span_mm dx dy dz moving_n fixed_n samples fcl contacts brep_probes confirmed_overlap'.split(),data)
    print(len(data),'motions',sum(r[10]for r in data),'samples',sum(r[11]for r in data),'pairs sampled')
if __name__=='__main__':main()
