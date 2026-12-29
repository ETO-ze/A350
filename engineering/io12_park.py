"""Temporary cable position during phase 06. The same jackets in a second shape.
No prediction of springback, material strain or force. All coordinates in mm.
"""
from dataclasses import replace
import math,json
import numpy as np
from .io12_loom import cables,pair_clear,bent
from .io12_check import sweep,shape_clear,interference
from .io12_stand import (piece,rx,offset,plug,assembly,COLS,STAND,DATUM,actual,point)
from .io12_export import save


def route(row):
    x,_,_=row.nodes[-1]
    def trial(y):
        nodes=row.nodes[:4]+[(x,-48.,17.),(x,-79.,-5.75),(x,y,-5.75)]
        seg=[]
        curve,bend=bent(nodes,13.5,step=.28,segments=seg)
        L=0.
        for pp in seg:
            if len(pp)==2:L+=math.dist(*pp)
            else:
                u,v=np.diff(pp,axis=0)
                phi=math.atan2(np.linalg.norm(np.cross(u,v)),u@v)
                L+=np.linalg.norm(u)*phi/math.sin(.5*phi)
        return replace(row,curve=curve,nodes=nodes,segments=seg,bend=bend,length=float(L))
    a=trial(-110.)
    b=trial(-110.+a.length-row.length)
    assert abs(row.length-b.length)<1.e-6 and b.bend>=13. and b.nodes[-1][1]<-91
    p=plug(row.b,'06')
    m=offset(*b.nodes[-1])@rx(-90.)@offset(*-np.array(row.nodes[-1]))
    body=piece(p.name,p.color,'06',p.code,p.s,m)
    assert abs(body.bounds()[0,2]+8.)<.0001
    assert math.dist(body.bounds()[1,1:2],np.array([b.nodes[-1][1]]))<.0001
    return b,body


def parked():
    rows=cables()
    for i in range(12,16):
        t=rows['K'+str(i)]
        b,p=route(t)
        yield piece('LOOM-'+t.key,t.color,'06',t.key,sweep(b))
        yield p


def ingress(plate,stage,axis,sgn,items):
    # Each component spans a Cartesian box. Increase the spindle interval to cover the
    # entire straight approach. Include solder projections below the PCB at real pin XY.
    holders=[p for p in items if p.stage<stage and not p.name.startswith('LOOM-')]
    limits=np.array([q.bounds()for q in holders])
    wires={k:v for k,v in cables().items()if v.stage<stage}
    if stage=='07':
        for k in ('K12','K13','K14','K15'):wires[k]=route(wires[k])[0]
    sweep_boxes={p.name:p.bounds()for p in items if p.code==plate}
    from .io12_layout import DOC,read,data
    if plate=='IO12':
        tips=[(p['Pad'],float(p['X_from_left_mm']),99-float(p['Y_from_top_mm']),float(p['PTH_mm']),0)
              for p in read(DOC/'Pads.csv')if float(p['PTH_mm'])]
    else:
        tips=[(p.id,*p.site,p.drill,p.slot)for p in data(plate).pads.values()if p.drill]
    for n,x,y,d,h in tips:
        u=.5*d+.4;v=.5*max(d,h)+.4
        f=np.array([point(DATUM[plate],(x-u,y-v,-2.0)),point(DATUM[plate],(x+u,y+v,0.))])
        sweep_boxes[n]=np.array([f.min(0),f.max(0)])
    least=math.inf
    for k,bb in sweep_boxes.items():
        q=bb.copy()
        q[int(sgn>0),axis]+=sgn*270.
        depth=np.minimum(q[1],limits[:,1])-np.maximum(q[0],limits[:,0])
        for j in np.flatnonzero(np.all(depth>1e-5,axis=1)):
            raise AssertionError((plate,k,q,holders[j].name,depth[j]))
        for w,b in wires.items():
            g=np.linalg.norm(np.maximum.reduce([b.curve-q[1],q[0]-b.curve,np.zeros_like(b.curve)]),axis=1)
            v=float(g.min())-b.r-.14
            assert v>0,(w,k,v)
            least=min(least,v)
    return dict(board=plate,axis='-Y'if axis==1 else'+Z',approach_mm=270,tail_mm=2.,
                pin_count=len(tips),solid_boxes=len(sweep_boxes)-len(tips),rigid=len(holders),
                bundles=len(wires),pairs=len(sweep_boxes)*(len(wires)+len(holders)),
                min_wire_clearance_mm=round(least,4)if wires else None)


def build():
    rows={k:v for k,v in cables().items()if v.stage<='07'}
    src=list(assembly())
    rig=[p for p in src if p.stage<='07' and not p.name.startswith('PLUG-IO12-J1')]
    park=[]
    for k in ('K12','K13','K14','K15'):
        t=rows[k]
        rows[k],p=route(t)
        rig.append(p)
        park.append(dict(key=k,seated=t.length,free=rows[k].length,bend=rows[k].bend,
                         outlet=rows[k].nodes[-1],bounds=p.bounds().round(4).tolist()))
    bundle=pair_clear(rows);gap=shape_clear(rig,rows)
    assert bundle[0][0]>0 and gap[0][0]>0
    entries=[ingress(*args,rig)for args in [('S2','04',1,-1),('FIO','05',1,-1),('IO12','07',2,1)]]
    pres=interference(rig+[piece('LOOM-'+k,t.color,t.stage,k,sweep(t))for k,t in rows.items()])
    assert not pres['intersections']
    status=dict(phase='06 / 07, four loose PHR-2 on tabletop before loop-up',park=park,static=pres,
                wire_to_wire=bundle[0],wire_to_body=gap[0],ingress=entries,
                scope='Bounding boxes with solder tails, sampled curves minus radius and 0.14 mm. No flex or hand access proof.')
    save(STAND/'Ingress.json',status)
    print(entries,park[0],pres)
if __name__=='__main__':build()
