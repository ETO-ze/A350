"""Tessellate exact solids, pre-compute the transforms used by Blender, and bind textures."""
from a350 import spec
from a350.job import Job
from engineering import station,console
from engineering.export import triangles
from engineering.mask import generate
from .finish import finish
import cv2,numpy as np,json,gzip,sys
from pathlib import Path
ROOT=spec.ROOT
OUT=ROOT/'build'/'blender'
def solids(A):
    packet={'parts':{},'items':[]}
    for code,p in A.parts.items():
        a,f=triangles(p.solid,.017,.145)
        # Remove duplicate seam vertices and zero-area triangles. Millimetre source.
        v,idx=np.unique(np.rint(a*10000).astype(np.int32),axis=0,return_inverse=True)
        ix=idx[f].astype(int)
        ix=ix[(ix[:,0]!=ix[:,1])&(ix[:,1]!=ix[:,2])&(ix[:,0]!=ix[:,2])]
        packet['parts'][code]=dict(v=v.tolist(),f=ix.tolist(),title=p.desc,cmf=finish(p),base=p.color,
            material=p.material,note=p.note,process=p.method,box=p.data[2].round(4).tolist(),weight_g=round(p.data[3]*1000,3))
    for n,i in A.items.items():
        packet['items'].append({'id':n,'part':i.part.code,'frame':i.group,'T':i.T.round(9).tolist(),'stage':i.stage})
    return packet

def geometry(which,A):
    packet=solids(A)
    if which in ('console','patch'):
        packet['boards']={}
        for label in ['S2','FIO']:
            pkg={p['Reference']:p for p in console.readboard(label)}
            rows=console.readboard(label,'Assembly/Placement.csv')
            assert len(pkg)==len(rows) and set(pkg)==set(p['Designator']for p in rows)
            packet['boards'][label]=[dict(p,**pkg[p['Designator']])for p in rows]
            if not (ROOT/'build/uv'/label/'Top.png').exists():generate(label)
        if which=='patch':
            from engineering.rack import breakout,terminals,spec as wire_spec
            from engineering.pinlist import colours
            packet['terminals']={v['ref']:v for v in terminals().values()}
            packet['wires']={k+'-'+str(p):dict(t=t['ref'],r=r,q=pts.round(5).tolist(),ink=colours(k)[p-1])
            for k,p,t,r,pts,_,__ in breakout(wire_spec(),terminals())}
    else:
        j=Job()
        packet['steps']=j.stages
        packet['targets']=spec.MARKS
        packet['witness']=spec.WITNESS
        packet['dims']=[spec.SHOULDER_Z,spec.ARM,spec.FORE]
        packet['limits']=spec.LIMITS
        packet['animation']=[]
        ticks=set(range(len(j.frames)))
        for item in j.stages:ticks.update([item['start'],item['end']])
        for tick in sorted(ticks):
            sample=j.frames[tick]
            F=sample.group_frames()
            loc={k:F[k][:3,3].round(6).tolist() for k in ['T1','T2','loadT1','loadT2']}
            packet['animation'].append([tick,[round(x,7)for x in sample.q],loc,sample.jaw])
        packet['poses']={str(t):{k:m.round(8).tolist()for k,m in j.frames[t].group_frames().items()}for t in sorted({0,2350,3500,8370,10896}|{s[k]for s in j.stages for k in ['start','end']})}
        from a350.dress import routes
        from engineering.dress_test import FIXED
        rows=routes(j.frames[0].q)
        packet['wires']={k:dict(x=c.frame,material=c.mat,r=c.radius,nodes=c.ends,mm=round(c.length,3),
                 pt=[c.p.round(5).tolist()]) for k,c in rows.items()}
        packet['wire_time']=sorted(set(range(0,len(j.frames),8))|set(map(int,packet['poses'])))
        active=set(rows)-FIXED
        for tick in packet['wire_time'][1:]:
            for k,c in routes(j.frames[tick].q,only=active).items():
                packet['wires'][k]['pt'].append(c.p.round(5).tolist())
        markers=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        packet['markers']={str(i):cv2.aruco.generateImageMarker(markers,i,6).astype(bool).astype(int).tolist()for i in spec.CODE_IDS}
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/(which+'.json.gz')
    path.write_bytes(gzip.compress(json.dumps(packet,ensure_ascii=False,separators=(',',':')).encode(),compresslevel=5,mtime=0))
    print(which,len(A.items),path.stat().st_size,flush=True)
if __name__=='__main__':
    from engineering import rack
    for name in sys.argv[1:]or['console','patch','arm']:
        geometry(name,{'console':console.setup,'patch':rack.build,'arm':station.build_station}[name]())
