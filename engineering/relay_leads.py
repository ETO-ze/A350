"""Short CP01 CR4 service loops. Cabinet u,v,n; no cutting of supplier faces.

Only the visible span between nominal outer faces is represented. Pockets and
spring contact depths are not vendor data. The trunk routes and allowances in
cabinet_runs still control stock. Independent paths for each of the 26 entries.
"""
from math import pi,cos,sin,atan2,ceil
from itertools import combinations
import numpy as np
from .cabinet_layout import DEST,DIN,T,read,write,xyz,fmt,DUCTS,duct_width

OD=2.1
BANKS={'K8','KX','K4','KY1','KY2','RW8','RW4'}
PALETTE={'红':'B6232D','黑':'21232B','蓝':'1C5A8F','橙':'DA7820','棕':'76513A'}
def paths():
    records=read(DEST/'Terminals.csv')
    out={}
    for port,wire,peer,cat,spec,u,v,n,lane,added in records:
        code=port.split('.')[0]
        if code not in BANKS or wire=='空':continue
        rail,kind,axis,center=DIN[code]
        assert rail=='CR4'and float(u)==axis and spec.startswith('0.34 ')
        forward=-1 if lane=='C82'else 1
        assert forward==-1 or lane=='C84'
        wall=DUCTS[lane][2]-forward*duct_width(lane)/2
        tangent=np.array([0.,forward,0.])
        normal=np.array([0.,0.,1.])
        curves=[];length=0.;low=100.;points=[]
        def add(q,count,span):
            nonlocal length
            pts=[q(t/count) for t in range(count+1)]
            if points:assert np.linalg.norm(pts[0]-points[-1])<1e-7
            points.extend(pts[1:] if points else pts)
            length+=span
            curves.append([pts[0],pts[-1]]if count==1 else [pts[0],pts[count//2],pts[-1]])
            return pts[-1]
        def straight(p,d,a):
            assert a>0.
            return add(lambda t:p+d*(t*a),1,a)
        def arc(p,d,e,r,phi):
            nonlocal low
            low=min(low,r)
            return add(lambda t:p+r*(sin(t*phi)*d+(1-cos(t*phi))*e),2*ceil(r*phi/.48),r*phi)
        if kind=='TG':
            q=np.array([axis,float(v),float(n)])
            q=straight(q,normal,1.8)
            r=9.6 if port.endswith('1')else 15.
            q=arc(q,normal,tangent,r,.5*pi)
            q=straight(q,tangent,forward*(wall-q[1]))
        else:
            assert kind=='PLC'
            # The two used ports come out on the same 6.2 mm module.
            # Step the depths and fan sideways just before reaching the duct.
            outer=port.endswith(('.A1','.11'))
            depth=63. if outer else 52.
            q=np.array([axis,center+forward*T[kind].h*.5,depth])
            q=straight(q,tangent,.5)
            delta=np.array([1.48 if outer else -1.48,0.,-9.35])
            height=np.linalg.norm(delta);up=delta/height
            run=forward*(wall-q[1])-.5
            radius=(run*run+height*height)/(4*height)
            phi=2*atan2(height,run)
            q=arc(q,tangent,up,radius,phi)
            q=arc(q,cos(phi)*tangent+sin(phi)*up,sin(phi)*tangent-cos(phi)*up,radius,phi)
            q=straight(q,tangent,.5)
        assert abs(q[1]-wall)<1e-7 and low>=4.5*OD
        assert q[2]+OD/2+2<58 and q[2]-OD/2>7
        # Reconcile the guide with the Manhattan budget all the way to the
        # channel axis. A positive delta consumes the local service allowance.
        old=abs(float(v)-DUCTS[lane][2])+abs(float(n)-30)
        changed=length+duct_width(lane)/2+abs(q[2]-30)+abs(q[0]-axis)
        p=np.array(points)
        out[port]=dict(port=port,wire=wire,peer=peer,unit=code,lane=lane,color=spec[-1],p=p,
            curves=curves,fit_mm=length,bend=low,delta=changed-old)
    assert len(out)==26 and set(p['unit']for p in out.values())==BANKS
    return out

def main():
    from .export import export_step,silent
    from .geometry import BRepAlgoAPI_Common,op,bbox,props,sub
    from .stand_check import nearest_distance,readunit
    from .loom_cad import bend_solid
    from .projection import read_step
    from .cabinet_runs import GRID
    import json
    from collections import Counter
    silent()
    parts=paths();solids={};stock=Counter();arcs=[]
    for port,d in parts.items():
        c=[]
        for i,seg in enumerate(d['curves'],1):
            c.append([xyz('CP01',*p) for p in seg])
            arcs.append([port,d['wire'],i,'弧' if len(seg)==3 else '直',
                         *(fmt(v)for v in seg[0]),*([fmt(v)for v in seg[1]]if len(seg)==3 else ['','','']),
                         *(fmt(v)for v in seg[-1])])
        body=bend_solid(c,OD/2)
        solids[port]=body
        assert abs(props(body)[0]-pi*(OD/2)**2*d['fit_mm'])<1e-4
        stock[d['wire']]+=max(0,d['delta'])
    assert len(arcs)==98
    # The average distance or a projection cannot rule out a local clash.
    checks=0;pairs=[];gaps={k:[]for k in solids}
    for a,b in combinations(solids,2):
        z=nearest_distance(solids[a],solids[b])
        assert z>.50,(a,b,z)
        pairs.append([a,b,round(z,4)])
        gaps[a].append((z,b));gaps[b].append((z,a))
    # Only these cabinet parts can touch the seven-device group. All others
    # have a separated bounding box. Nominal cable entries touch at one end
    # face and the (unpunched) channel wall at the other end face.
    units=readunit('DC',True)
    bounds={k:bbox(body)for k,body in solids.items()}
    contacts=[]
    for name,ob in units.items():
        lo,hi=bbox(ob)
        for k,b in solids.items():
            a,z=bounds[k]
            if (lo>z+1.).any() or (hi<a-1.).any():continue
            checks+=1
            gap=nearest_distance(ob,b)
            if name in ('CP01/'+parts[k]['unit'],'CP01/'+parts[k]['lane']):
                assert gap<.0001 and abs(props(op(BRepAlgoAPI_Common,ob,b))[0])<1e-6,(name,k,gap)
                contacts.append((name,k))
            else:assert gap>.6,(name,k,gap)
    assert len(contacts)==52
    cuts={r[0]:r for r in read(DEST/'Cut.csv')}
    paths_read=[];margin=1000.;trip={}
    for k,wire,peer,cat,spec,u,v,n,lane,extra in read(DEST/'Terminals.csv'):
        if k not in parts:continue
        lead=parts[k];rem=float(cuts[wire][7])-stock[wire]
        assert rem>=60,(wire,rem)
        margin=min(margin,rem)
        d,_,_=GRID.path(k,peer)
        assert abs(d-float(cuts[wire][6]))<.01
        trip[wire]=round(float(rem),2)
        gap,gap_to=min(gaps[k])
        paths_read.append([k,wire,peer,lane,lead['color'],OD,*[fmt(x)for x in lead['p'][0]],
            *[fmt(x)for x in lead['p'][-1]],fmt(lead['fit_mm']),fmt(lead['bend']),gap_to,fmt(gap),fmt(lead['delta']),fmt(rem)])
    write('CR4-Entry.csv','端口 线号 对端 线槽 颜色 线径_mm U1 V1 N1 U2 V2 N2 段长_mm R下界_mm 最近端 线皮净距_mm 入口相对预算_mm 同线正增量后余量_mm',paths_read)
    write('CR4-Arc.csv','端口 线号 段号 方式 U0 V0 N0 Um Vm Nm U1 V1 N1',arcs)
    write('CR4-Gaps.csv','端口1 端口2 三维表面距_mm',pairs)
    step=DEST/'A350-CR4-Leads.step'
    seq=export_step([(k.replace('.','-'),body,PALETTE[parts[k]['color']])for k,body in solids.items()],step)
    reread=list(sub(read_step(step,one=False)))
    for b,h in zip(reread,solids.values(),strict=True):
        assert np.allclose(bbox(b),bbox(h),atol=.0001)and abs(props(b)[0]-props(h)[0])<.0005
    result=dict(scope='Individual lead guides only, at nominal entry zones. Not a terminal drawing, a new cut or an installed part. Confirm entry points, duct punches, cable rating and strain relief in person.',
        measured=False,step=seq,leads=len(solids),wire_ids=len(stock),pairs=len(pairs),
        min_nominal_gap_mm=min(r[-1] for r in pairs),endpoint_faces=len(contacts),nearby_solids=checks,
        min_bend_mm=round(min(d['bend'] for d in parts.values()),4),min_allowance_mm=round(margin,3),
        unconsumed_mm=trip)
    (DEST/'CR4-Entry.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print(result)
if __name__=='__main__':main()
