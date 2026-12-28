"""Replay the shop sequence against actual BRep solids, including the open raceways.
A hose is physically continuous even if it has not reached its cabinet land.
The original closed, fully wired STEP and its service checks are never edited.
"""
from .station_order import *
from .screw_model import (model,step,axes,sha,sub,CUT,gp_Pnt,gp_Ax2,gp_Dir,
    BRepPrimAPI_MakeCylinder,BRepAlgoAPI_Common)
from .geometry import box,cut,valid,props,bbox
import numpy as np
import time

FIVE={'06/'+v for v in ('AH3','AH4','AH5','AHLOCK','AHUNLOCK')}

def use(p,w):
    ids=set(w.current)
    if 'HP'in w.upstream or w.key=='HP':
        # Model the not-yet-fixed portion temporarily at its installed locus too.
        ids.update(FIVE)
    return ids
def opened(duct):
    (x,y,z),(X,Y,Z)=bbox(duct)
    assert abs(y+35)<1.e-4 and abs(Y-25)<1.e-4
    s=cut(duct,box(x-1,X+1,y-1,-33.,z-1,Z+1))
    reduction=props(duct)[0]-props(s)[0]
    assert abs(reduction-2.*(X-x)*(Z-z))<.002,(reduction,2.*(X-x)*(Z-z))
    assert abs(bbox(s)[0,1]+33)<.0001
    return s
def volume(probe,solid):
    op=BRepAlgoAPI_Common(probe,solid)
    assert op.IsDone()
    body=op.Shape()
    if not any(True for _ in sub(body)):return 0.
    v=props(body)[0]
    assert v>=-CUT,v
    return v if v>CUT else 0.
def probes(data):
    m,length,af,h,rad,*pos=data
    face=np.array(pos[:3])+np.array(pos[3:])*h
    n=np.array(pos[3:])
    bit=10. if af==13 else af/(3.**.5)+.05
    for kind,r,d in [('tool',bit,75.),('head',rad+.05,float(length))]:
        foot=face+.01*n;top=face+d*n
        tool=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*foot),gp_Dir(*n)),r,d-.01).Shape()
        extra=r*np.sqrt(np.maximum(0,1.-n*n))
        yield kind,tool,np.minimum(foot,top)-extra,np.maximum(foot,top)+extra
def run():
    start=time.monotonic()
    stepfile=step();doc,nodes=model(stepfile);keys=list(nodes)
    assert sha(stepfile)==json.loads((DR/'Readback.json').read_bytes())['step_sha256']
    p=Plan().schedule(keys)
    raw=axes(nodes);assert set(raw)==set(p.screws)
    print('STEP',len(nodes),'screws',len(raw),round(time.monotonic()-start,2),flush=True)
    ducts={'04/C'+str(i)for i in range(81,91)}
    bare={k:opened(nodes[k])for k in ducts}
    boxes=np.array([bbox(nodes[k])for k in keys])
    tested=[];events=[];count=0
    for w in p.steps.values():
        if not w.bolts:continue
        active=use(p,w)
        for key in w.bolts:
            for kind,tool,lo,hi in probes(raw[key]):
                check=np.where(np.all((boxes[:,0]<hi+1.e-6)&(boxes[:,1]>lo-1.e-6),axis=1))[0]
                candidates=[keys[i]for i in check if keys[i] in active and keys[i]!=key]
                obstacles=[]
                for part in candidates:
                    orig=nodes[part]
                    if part in ducts and 'CV'not in w.upstream:orig=bare[part]
                    v=volume(tool,orig)
                    if v:
                        obstacles.append(part)
                        events.append([w.key,p.screws[key][3],key,kind,part,round(v,6)])
                tested.append([w.key,p.screws[key][3],kind,len(active),len(candidates),len(obstacles),' | '.join(obstacles)])
                count+=len(candidates)
        if w.card%5==1:print(w.key,len(tested),count,len(events),round(time.monotonic()-start,2),flush=True)
    up={(r[2],r[3],r[4])for r in events}
    static={(s,k,b)for s,k,b,_ in p.hits}
    known={(s,k,b)for s,k,b in static if b in use(p,p.steps[p.bybag[p.screws[s][0]]])and b not in ducts}
    assert up==known,(up-known,known-up)
    assert len(tested)==1038
    assert all(r[0]in ('LK','LQ','HP0','HD','HV')for r in events),events
    write('Trial','工序 位号 形体 工序实体数 包围盒候选 实体接触数 需退让',tested)
    write('Shift','工序 位号 STEP 形体 暂放物 共体_mm3',events)
    result=dict(step_sha256=sha(stepfile),solids=len(nodes),screws=len(raw),stock_ducts=len(bare),
        lid_mm=2.,tool_stroke_mm=75.,min_volume_mm3=CUT,probes=len(tested),pairs=count,
        static_contacts=len(static),setup_contacts=len(up),affected_positions=len({r[1]for r in events}),
        method='Open 10 ducts in memory, keep whole loose hoses at their installed loci. Presence by join. Head and bit only. No hand, socket swing, torque, live tests or acceptance.')
    print(result)
    assert result['affected_positions']==10
    (OUT/'Solids.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':run()
