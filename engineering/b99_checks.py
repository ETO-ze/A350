"""Part-level verification of alternative B99 builds. Units are mm, degrees and grams."""
from .pcb_carrier import *
from .export import writecsv,export_step,silent,triangles
from .stand_check import nearest_distance
from .assembly import carrying
from .validation import internal,bolt_check
from .projection import read_step
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from itertools import combinations
from collections import Counter
from pathlib import Path
import hashlib,math,json,sys,gzip,zipfile

def dump(stem,header,rows):
    writecsv(D/(stem+'.csv'),header.split(),rows)
def tag(n):
    name,_,post=n.partition('.')
    return {'P01':'PB1','P02':'PB3'}.get(name,name)+('.'+post if post else '')
def data(A,F):
    out={}
    for n,i in A.items.items():
        sh=move(i.part.solid,i.world(F))
        out[n]=(sh,bbox(sh))
    return out
def dist(a,b):
    return float(np.linalg.norm(np.maximum(0,np.maximum(a[0]-b[1],b[0]-a[1]))))
def intersect(shape,bb,d,ids):
    n=0;events=[]
    for k in ids:
        p,b=d[k]
        if np.any(np.minimum(b[1],bb[1])-np.maximum(b[0],bb[0])<.000001):continue
        n+=1
        v=abs(props(op(BRepAlgoAPI_Common,p,shape))[0])
        if v>.00001:events.append((k,round(v,7)))
    return n,events
def static(A,F):
    d=data(A,F);keys=list(d)
    n=0;events=[]
    new=[k for k,x in A.items.items()if x.stage=='B99']
    base=[k for k in keys if k not in new]
    for i,k in enumerate(new):
        p,b=d[k]
        j,e=intersect(p,b,d,base+new[:i])
        n+=j;events.extend([(k,*a)for a in e])
    assert not events,events[:8]
    return n
def proximity(A,kind):
    d=data(A,{'loadT1':offset(z=40.)})
    rows=[]
    for n,(sh,b)in d.items():
        if not n.startswith('Test-')or n=='Test-PCB':continue
        low=16.;near='>16'
        for gap,key in sorted((dist(b,x[1]),k)for k,x in d.items()if not k.startswith('Test-')):
            if gap>=low:break
            h=nearest_distance(sh,d[key][0])
            if h<low:low=h;near=key
        rows.append([kind,n[5:],tag(near),round(low,5),*b.round(4).ravel()])
    assert len(rows)==(366 if kind=='S2'else 144) and min(r[3]for r in rows)>.80
    print(kind,'tight',sorted((x[:4]for x in rows),key=lambda r:r[3])[:4],flush=True)
    return rows
def access(B,kind):
    A=carrier(kind)
    d=data(A,{'loadT1':offset(z=40.)})
    out=[];F=state()
    # Tool clearance includes the driver shaft, head, and withdrawal of the bolt.
    top=[k for k in d if k.startswith(('PB2','ID'))or k=='P02']
    other=[k for k in d if k not in top]
    for t in A.screws:
        id=t['id'];H=A.items[id].T
        p=H[:3,3]+np.array([0.,0.,40])
        x,y,z=p;flip=H[2,2]<0
        if flip:
            assert t['base']=='PB2'
            step='先锁提手';use=top
            r=2.95
        elif t['base']=='PB2':
            step='装横梁';use=list(d)
            r=2.5
        else:step='装被运板';use=other;r=3.
        tool=cyl(r,z-85 if flip else z,z if flip else z+85,x,y)
        _,hits=intersect(tool,bbox(tool),d,[k for k in use if k!=id])
        assert not hits,(t,hits)
        out.append([kind,step,tag(id),round(x,5),round(y,5),round(z,5),'-Z'if flip else'+Z',r*2,85,'OK'])
    changed=[k for k in B.items if k.startswith('Nest-T1-')]
    fixed={k:B.items[k]for k in changed}
    d={id:(p,bbox(p))for id,a in fixed.items()for p in [move(a.part.solid,a.T)]}
    for id,x in fixed.items():
        if x.part.code=='WB1':continue
        u,v,z=x.T[:3,3];tool=cyl(4.,z,z+112,u,v)
        _,hits=intersect(tool,bbox(tool),d,[k for k in fixed if k!=id])
        assert not hits,hits
        out.append([kind,'上空座',tag(id),round(u,5),round(v,5),round(z,5),'+Z',8,112,'OK'])
    assert len(out)==18
    return out
def descent(A,kind):
    # Exact planar-footprint test against PB1 for vertical board insertion.
    # The board moves in the 99 x 99 prism. Only the side towers extend above z=18.
    F={'loadT1':offset(z=40.)}
    d=data(A,F);a,b=d['P01']
    towers=op(BRepAlgoAPI_Common,a,box(-56,56,-55,55,17.55,30))
    board=d['Test-PCB'][0]
    clearances=[(nearest_distance(towers,board),'bare')]
    for k,(shape,e) in d.items():
        if k=='Test-PCB'or not k.startswith('Test-'):continue
        if dist(bbox(towers),e)>3.:continue
        clearances.append((nearest_distance(towers,shape),k))
    # Only upward motion is prescribed. For the whole fitting height use the
    # vertical prism over every rotated component including frame-side clips.
    sweep=box(-49.5,49.5,-49.5,49.5,18,80)
    swept=[(nearest_distance(towers,sweep),'bare')]
    bridge=[]
    for k,(shape,e)in d.items():
        if k=='Test-PCB'or not k.startswith('Test-'):continue
        x,y,z=e[0];u,v,w=e[1]
        p=box(x,u,y,v,z,w+65)
        if dist(bbox(towers),bbox(p))<3.:
            swept.append((nearest_distance(towers,p),k))
        if x<55.5 and u>-55.5 and y<13. and v>-13.:
            bridge.append((28.-w,k))
    assert min(swept)[0]>=.6 and min(bridge)[0]>=1
    # Confirm the insertion from above does not need sliding loaded contacts.
    return [kind,round(min(swept)[0],4),min(swept)[1],round(min(bridge)[0],4),min(bridge)[1],
            round(min(clearances)[0],4),min(clearances)[1]]
def grip_probe(B):
    # Check the mating surfaces separately from the permitted mesh interfaces.
    F=carrying();errors=[];hits=[];gaps=[]
    F['loadT1']=F['loadT1'].copy()
    for k,g,sign in [('hook-L','L',-1),('hook-R','R',1)]:
        item=B.items[k];post=B.items['P02']
        grip=post.part.solid
        for z,jaw in [(height,3.)for height in np.arange(-1.,8.,.25)]+[(-1.,w)for w in np.arange(0.,3.,.125)]+[(h,0.)for h in np.arange(-1.,.01,.05)]:
            H=offset(sign*jaw,0.,z)@np.linalg.inv(post.world(F))@item.world(F)
            q=move(item.part.solid,H)
            vol=abs(props(op(BRepAlgoAPI_Common,q,grip))[0])
            gap=nearest_distance(q,grip)
            if vol>.00001:errors.append([k,z,jaw,vol])
            if gap<.0001:hits.append([k,round(float(z),4),jaw])
            gaps.append((k,z,jaw,gap))
    assert not errors and len(hits)==2,hits
    return dict(samples=len(gaps),penetrations=errors,seats=hits,min_open_mm=round(min(x[-1]for x in gaps if x[2]==3.),4),
        min_close_mm=round(min(x[-1]for x in gaps if abs(x[1]+1.)<.01),4))
def probes():
    silent()
    station=build_station()
    table=[];tools=[];desc=[];rp={}
    for kind in ID:
        A=carrier(kind)
        assert not internal(A)
        a=change(station,kind);F=state()
        assert len(bolt_check(a,F))==280
        t=Assembly();t.parts={'WB1':a.parts['WB1']};assert not internal(t)
        table.extend(proximity(A,kind))
        tools.extend(access(a,kind))
        desc.append(descent(A,kind));print('descent',desc[-1],flush=True)
        n=static(a,F)
        m=static(a,carrying())
        print(kind,'solids',len(a.items),'static',n,m,flush=True)
        rp[kind]=dict(entities=len(a.items),bolts=280,new_pairs_initial=n,new_pairs_carrying=m)
    print('grip',flush=True)
    rp['hook']=grip_probe(a);print(rp['hook'],flush=True)
    dump('ComponentSpace','board ref nearest gap_limit16_mm minX minY minZ maxX maxY maxZ',table)
    dump('Tools','板型 工序 紧固位置 X Y Z 至工具方向 外径_mm 高度_mm 结果',tools)
    dump('Entry','板型 直放最小间距_mm 最近件 横梁下净距_mm 最近件 实体至侧柱_mm 最近件',desc)
    rp['added_shapes_only']=True
    rp['note']='Each of two poses tests B99 additions against all station bodies. Distances use component envelope solids. Tolerances, leads, deflection and hand access require measurement.'
    (D/'Fit.json').write_text(json.dumps(rp,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':probes()
