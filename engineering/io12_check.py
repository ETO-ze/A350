"""Assembly, service and cable checks for the IO12 stand, units mm."""
from collections import Counter
from itertools import combinations
import math,json,sys
import numpy as np
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeWire,BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakeEdge
from OCP.GC import GC_MakeArcOfCircle
from OCP.gp import gp_Circ,gp_Pnt,gp_Dir,gp_Ax2
from .io12_stand import *
from .io12_loom import pair_clear
from .geometry import sub

def sweep(t):
    w=BRepBuilderAPI_MakeWire()
    for p in t.segments:
        pts=[gp_Pnt(*q) for q in p]
        if len(pts)==2:w.Add(BRepBuilderAPI_MakeEdge(*pts).Edge())
        else:w.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(*pts).Value()).Edge())
        assert w.IsDone()
    d=t.segments[0][1]-t.segments[0][0]
    z=gp_Circ(gp_Ax2(gp_Pnt(*t.segments[0][0]),gp_Dir(*d)),t.r)
    f=BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(z).Edge()).Wire()).Face()
    p=BRepOffsetAPI_MakePipe(w.Wire(),f)
    assert p.IsDone() and valid(p.Shape()),t.key
    s=reduced(p.Shape());expected=math.pi*t.r**2*t.length
    assert abs(props(s)[0]/expected-1)<1e-4,t.key
    return s

def wires(rows):
    for k,t in rows.items():
        stage={'DC1':'04','DC2':'05','DC3':'07'}.get(k,t.stage)
        yield piece('LOOM-'+k,t.color,stage,k,sweep(t))
def model():
    return [*assembly(),*wires(cables())]

def interference(items):
    bb=np.asarray([q.bounds()for q in items])
    assert len({q.name for q in items})==len(items)
    count=0;fail=[]
    for i,q in enumerate(items):
        assert valid(q.s),q.name
        d=np.minimum(bb[i,1],bb[:i,1])-np.maximum(bb[i,0],bb[:i,0])
        for j in np.flatnonzero(np.all(d>1.e-6,axis=1)):
            count+=1
            c=BRepAlgoAPI_Common(q.s,items[j].s)
            assert c.IsDone()
            v=abs(props(c.Shape())[0])
            if v>1.e-5:
                fail.append([q.name,items[j].name,round(v,6)])
                print('overlap',fail[-1],flush=True)
    return dict(bodies=len(items),pairs=len(items)*(len(items)-1)//2,exact=count,
        bounds=np.vstack([bb[:,0,:].min(0),bb[:,1,:].max(0)]).round(5).tolist(),intersections=fail)

def fixed_boxes(items):
    # Subdivide the large B03/B04 boxes into material strips at the wire channels.
    # All remaining boxes cover solid material conservatively, including pins and lids.
    for obj in items:
        if obj.name.startswith('LOOM-'):continue
        a,b=obj.bounds().round(5)
        if obj.code=='B04':
            yield obj.name,np.array([a,[*b[:2],a[2]+11]])
            for x,y in zip([7]+[q+2.5 for q in COLS],[q-2.5 for q in COLS]+[92]):
                yield obj.name,np.array([[x,a[1],a[2]+11],[y,*b[1:]]])
        elif obj.code=='B03':
            yield obj.name,np.array([a,[*b[:2],a[2]+5.5]])
            yield obj.name,np.array([a,[b[0],a[1]+5.5,b[2]]])
        else:yield obj.name,np.array([a,b])
def clear(p,a,b):return np.maximum(0,np.maximum(a-p,p-b))
def shape_clear(items,rows):
    boxes=list(fixed_boxes(items));bb=np.array([b for _,b in boxes])
    holds=[]
    for k,row in rows.items():
        p=row.curve
        lower=np.linalg.norm(np.maximum(0,np.maximum(bb[:,0]-p.max(0),p.min(0)-bb[:,1])),axis=1)
        best=1e9;hit=''
        for j in lower.argsort():
            if lower[j]>best:break
            name=boxes[j][0]
            if name in (a.replace('.','-')for a in (row.a,row.b)):continue
            if name in ('PLUG-'+a.replace('.','-')for a in (row.a,row.b)):continue
            d=np.linalg.norm(clear(p,*bb[j]),axis=1)
            if d.min()<best:best=float(d.min());hit=name
        # End-face connection to own connector is intentional. Engaged plugs
        # are excluded only for this one cable. Sample-to-arc cover <= 0.14.
        holds.append((round(best-row.r-.14,5),k,hit))
    return sorted(holds)

def access(items):
    table={q.name:q for q in items}
    bb=np.asarray([q.bounds()for q in items])
    results=[]
    def check(key,stage,what,s,ignore):
        bounds=bbox(s)
        d=np.minimum(bounds[1],bb[:,1])-np.maximum(bounds[0],bb[:,0])
        bad=[];count=0
        for i in np.flatnonzero(np.all(d>1.e-6,axis=1)):
            h=items[i]
            if h.stage>stage or h.name in ignore:continue
            obj=BRepAlgoAPI_Common(s,h.s)
            assert obj.IsDone();count+=1
            if abs(props(obj.Shape())[0])>1e-6:bad.append(h.name)
        results.append([what,key,stage,count,bad])
    # Socket access from the free side of every fastener, at the assembly stage.
    for q in items:
        if q.code.startswith(('M4x','M3x')):
            size=int(q.code[1]);r=2.3 if size==3 else 2.8
            check(q.name,q.stage,f'hex shaft d{2*r:g}x72',
                  move(cyl(r,size,size+72),q.frame),{q.name})
        if q.code in ('N3','N4'):
            r,h=(5.,2.4)if q.code=='N3'else(6.,5.)
            check(q.name,q.stage,f'nut socket d{2*r:g}x42',
                  move(cyl(r,.02,42),q.frame),{q.name,q.name[:-1]+'S'})
    rows=cables()
    for ref in FAMILIES:
        b,j=boardref(ref);x,y,w,h,lo,hi=actual()[0][ref]
        stage=table['PLUG-'+b+'-'+j].stage
        end=1.6+contact(ref)[-1]
        avoid={b+'-'+j,'PLUG-'+b+'-'+j}
        avoid.update('LOOM-'+k for k,t in rows.items()if ref in (t.a,t.b))
        # Swept plug envelope, clearance for the housing only, not a finger.
        test=box(x-w/2-.20,x+w/2+.20,y-h/2-.20,y+h/2+.20,hi,end+14.)
        check(ref,stage,'mate +14',move(test,DATUM[b]),avoid)
    for j in range(1,13):
        ref='IO12.S'+str(j);x,y,w,h,lo,hi=actual()[0][ref]
        probe=move(cyl(6.,1.6+3.6,35.,x,y),DATUM['IO12'])
        check(ref,'13','key d12',probe,{'IO12-S'+str(j),'IO12-Key'+str(j)})
    for i,(ref,stage)in enumerate([('S2.J1','04'),('FIO.J16','05'),('IO12.J16','07')],1):
        b,j=boardref(ref)
        for pin in (1,2):
            k=ref+'.'+str(pin)
            _,x,y=actual()[1][k]
            check(k,stage,'terminal d4.6x70',
                  move(cyl(2.3,10.,80.,x,y),DATUM[b]),{b+'-'+j,'LOOM-DC'+str(i)})
    return results

def trial():
    rows=cables()
    items=model()
    print('parts',len(items),flush=True)
    print('wire vs wire',pair_clear(rows)[0],flush=True)
    print('wire vs rigid',shape_clear(items,rows)[:10],flush=True)
    hits=access(items);print('access',len(hits),[a for a in hits if a[-1]],flush=True)
    print('exact',interference(items),flush=True)
if __name__=='__main__':trial()
