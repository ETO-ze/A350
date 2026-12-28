"""Reuse the transverse seat and keyed lid across the two CAN trunks."""
from functools import lru_cache
from itertools import combinations
import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from .geometry import offset,props,bbox,box,move,valid,op,cyl
from .tap_base import HUB,SPLIT,O,WAYS,components,parts,save,LID,WASH,BOLTS
from .strand_shell import Rigid,dist_box
from .export import export_step,export_stl,silent
from a350.vision import write
BASE=offset(HUB,0.,SPLIT)
@lru_cache(None)
def seat():
    cover,cap=parts()
    shape=op(BRepAlgoAPI_Common,cover.solid,box(30.,38.,-22.,22.,33.,44.))
    assert valid(shape)
    return move(shape,np.linalg.inv(BASE))
def standard(tag,T):
    """T positions the common saddle face. X follows the trunk, +Z out through the lid."""
    for k,s,col in components()[1:]:
        if k=='K17Z':k=tag+'-K17Z'
        else:k=k.replace('Y11',tag)
        yield k,move(s,T@np.linalg.inv(O@BASE)),col
def drivers(name,T):
    for i,y in enumerate(BOLTS,1):
        k=f'{name}-bit-{i}'
        z=LID+WASH+3.-SPLIT
        yield Rigid(k,'D6',move(cyl(3.,z,z+85.,0.,y),T))
def coupon(T,p):
    return T@np.linalg.inv(BASE)@offset(*WAYS[p])
def common(s,t):
    return props(op(BRepAlgoAPI_Common,s,t))[0]
def dist(s,t):
    m=BRepExtrema_DistShapeShape(s,t)
    assert m.IsDone()
    return float(m.Value())
def inspect(A,S,tool,P,limit=2.5):
    lines=[]
    def pair(u,v):
        if dist_box(u.lo,u.hi,v.lo,v.hi)>limit:return
        d=dist(u.shape,v.shape)
        if d>=limit:return
        volume=0.
        if d<.00001:volume=common(u.shape,v.shape)
        assert abs(volume)<.0001,(u.tag,v.tag,volume)
        lines.append([u.tag,v.tag,round(d,6),round(volume,7)])
    for u,v in combinations(A,2):pair(u,v)
    for u in A+tool:
        for v in S:pair(u,v)
        if u in tool:
            for v in A:pair(u,v)
    save('ClearRigid','物项A 物项B 距离_mm 共体积_mm3',lines,P)
    return dict(internal=len(A)*(len(A)-1)//2,against_existing=len(S)*len(A),
        driver_pairs=(len(S)+len(A))*len(tool),nearby=len(lines),top_overlap_mm3=max((abs(q[3])for q in lines),default=0.))
def print_part(f,P):
    assert valid(f.solid)
    path=P/(f.code+'.step')
    report=export_step([(f.code,f.solid,f.color)],path)
    n,v=export_stl(f,path.with_suffix('.stl'))
    row=[f.code,*bbox(f.solid).ravel().round(6),round(f.data[0],3),round(f.data[-1]*1000,3),n,round(v,3)]
    return row,report
