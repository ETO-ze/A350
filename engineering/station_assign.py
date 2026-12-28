"""Cross-check material, tool and fastening provenance at each Drive operation."""
from .station_order import *
import math
from collections import defaultdict,Counter

def anchors(p):
    ids=defaultdict(set)
    for k in p.assigned:
        if k not in p.screws:ids[name(k)].add(k)
    def resolve(r,n):
        ref=r[3]
        if n in ('K16','K19','R01'):n={'K16':'K16Y','K19':'K19Y','R01':'R01-V'}[n]
        if n.startswith('H-'):
            n='Guide-'+n[2:]+('-S'if int(ref[-1])%2 else '-N')
        if n.startswith('J-V'):n=n[2:]+'-keeper-1'
        if n in ('CA3L','CA3'):n=('CA3-L'if n=='CA3L'else'CA3-')+str(int(ref.split('-')[-1]))
        if n in ('FL3','FL4'):n+='-B'
        if n in ('V1','V2'):return '05/'+n
        candidates=ids[n]
        if len(candidates)!=1:raise ValueError((ref,n,candidates))
        return next(iter(candidates))
    found={}
    for k,r in p.screws.items():
        w=p.steps[p.bybag[r[0]]]
        a,b=resolve(r,r[7]),resolve(r,r[9])
        assert a!=b and {a,b,k}<=w.current,(w.key,r[3],a,b,p.assigned[a],p.assigned[b])
        found[k]=(a,b)
    return found
def extras(r,a,b):
    bag=int(r[0][1:])
    if bag<=2:return [a,a.removesuffix('lower')+'upper',b]
    if bag in (35,79):return [b]
    if 45<=bag<=47:return [b.replace('-N3-','-W3-'),b]
    if bag==67:return [a]
    if bag in (82,83):return [b,b.replace('-Nut-','-M3washer-').replace('_N03','_W03')]
    if 85<=bag<=89:return ['08/'+r[3]+'-face']
    if bag in (100,110):return ['03/'+r[3]+'-face']
    return []
def locate(p,pairs):
    # Check that the head seat and the receiving thread both land within the
    # intended component's spatial bounds. Axis-only representations excluded.
    import numpy as np
    with np.load(ROOT/'build'/'screws'/'c6-station.npz')as d:
        bb=dict(zip(d['names'].tolist(),d['bb']))
    acc=[];seen=set()
    for k,(a,b)in pairs.items():
        r=p.screws[k]
        extra=extras(r,a,b)
        assert len(extra)==len(r[16].split())
        tip=np.array(r[20:23],float)
        axis=np.array(r[23:26],float)
        assert abs(np.linalg.norm(axis)-1)<1.e-6
        for piece in extra:
            assert piece in p.steps[p.bybag[r[0]]].current and piece not in seen
            seen.add(piece)
            # A symmetric annulus may have a rotated hex boundary. Its box
            # centre still lies on the fastener axis.
            diff=bb[piece].mean(axis=0)-tip
            d=np.linalg.norm(diff-axis*np.dot(axis,diff))
            if d>.015:acc.append((r[0],r[3],piece,'centre',round(float(d),5)))
        for part,i in ((a,20),(b,26)):
            t=np.array(r[i:i+3],float)
            if i==20:
                # The head seat includes the top washer. Window and joint
                # washers on the far face are already part of the grip.
                offsets={'Y11-W3':.55,'FIX-FW6':1.6,'FIX-FW6N':1.6,'FIX-HW4':.8}
                t-=axis*sum(offsets.get(j,0.)for j in r[16].split())
            lo,hi=bb[part]
            distance=np.linalg.norm(np.maximum(np.maximum(lo-t,t-hi),0))
            if distance>.015:acc.append((r[0],r[3],part,i,round(float(distance),5)))
    assert len(seen)==128
    return acc
def contacts(p):
    # Five air tubes run continuously to their cabinet destination. They have
    # free ends here even when a cabinet span is not yet in its final place.
    done=set()
    shift=set()
    ret=[]
    label={'PARK':'留软管和引线退让','LID':'暂不扣线槽盖','UNIT':'独立工位尚未合并','LATER':'后续装入','VENDOR':'待订单版装法'}
    for bolt,kind,body,v in p.hits:
        r=p.screws[bolt];w=p.steps[p.bybag[r[0]]]
        later=p.steps[p.assigned[body]]
        assert (bolt,kind,body)not in done
        done.add((bolt,kind,body))
        if body in w.current and w.key=='PD':
            assert body=='04/'+r[7]and kind=='tool'
            mode='LID'
        elif body in w.current or w.key=='HD'and body.startswith('06/AH'):
            assert w.key in ('HD','HV','HP0','LK','LQ'),(r[3],body)
            mode='PARK'
            shift.add((bolt,kind,body))
        elif w.key=='F7'and body.startswith('01/QC-M_'):
            mode='VENDOR'
        else:
            mode='UNIT'if later.index<w.index else 'LATER'
        w.stops.append((r[3],body,mode))
        ret.append([w.card,w.key,r[0],r[3],kind,body,mode,label[mode],later.key,later.card,v])
    assert len(done)==654
    assert len(shift)==29 and len({k for k,t,b in shift})==10
    return ret,shift
def stats(p):
    a=anchors(p);extra=locate(p,a)
    rows,shift=contacts(p)
    print('anchors',len(a),'outside',len(extra),extra[:10])
    print('contacts',Counter(i[6]for i in rows))
    print('moving',len({(i[3],i[5])for i in rows if i[6]=='PARK'}))
if __name__=='__main__':stats(load())
