"""Rebuild stock samples and match their placements to the issued STEP assemblies."""
import json,gzip
import numpy as np
import cv2 as cv
from a350 import beammarks,c6marks
from a350.spec import ROOT
from .beam import WORK,OUT,bench
from .geometry import sub,props,bbox
from .beam_load import build,FIX
from .beam_art import graphic
from .export import triangles
from .projection import read_step

TEMP=ROOT/'build'/'blender'
def identity(x):
    v,c=props(x)
    return np.r_[bbox(x).reshape(-1),c,np.cbrt(v)]
def match(f,instances):
    keys=np.stack([identity(o.shape())for o in instances])
    issue=np.stack([identity(obj)for obj in sub(read_step(f,False))])
    d=np.max(np.abs(keys[:,None,:]-issue[None,:,:]),axis=2)
    assert len(set(d.argmin(axis=1)))==len(keys)==len(issue)
    worst=d.min(axis=1).max()
    assert worst<.00001,(f,worst)
    return [f.name,len(keys),round(float(worst),9)]
def altink(k):
    d=cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_50)
    a=cv.aruco.generateImageMarker(d,int(k),6)
    return [[2*int(x)-5.,5.-2*int(y),2.,2.]for y,x in np.argwhere(a==0)]
def film(a,small):
    nm=a.key;k=a.part.code
    if k=='GB7':
        code=67+int(nm[-1])if '-F'in nm else(63 if small else 59)+int(nm[-1])
        return [str(code),.15,list(beammarks.artwork(code,(0.,0.)))]
    if k=='C63':return [nm[-1],.2,list(c6marks.tiles('ABCD'.index(nm[-1])))]
    if k=='PB4':return [nm[-2:],.2,altink(nm[-2:])]
    if k=='P01':
        return ['11',5.,[[x-24.,y,w,h]for x,y,w,h in altink(11)]]
def main():
    v=build()
    checks=[match(WORK/f'Beam-{k}.step',bench(key,a))for k,key,a in [
        ('C6','C66','X+'),('P1','300g','Y+'),('Empty',None,'X+'),('Open','Open','X+')]]
    checks+=[match(FIX/f'Load-{k}.step',v[k])for k in ('Open','Pair','Finished')]
    parts={};groups={}
    for group,seq in [('Bridge',bench(None)),('Wide',[a for a in bench('C66')if a.group in ('seat','carrier')]),
                      ('Small',[a for a in bench('300g')if a.group in ('seat','carrier')]),
                      ('Fitting',v['Finished']+[q for q in v['Open']if q.group=='guide'])]:
        groups[group]={}
        for a in seq:
            p=a.part
            if p.code not in parts:
                xyz,tri=triangles(p.solid,.008,.115)
                xyz,index=np.unique(np.rint(xyz.astype(float)*1.e5).astype('int64'),axis=0,return_inverse=True)
                ids=index.reshape(-1)[tri]
                ids=ids[(np.diff(np.sort(ids,axis=1),axis=1)>0).all(axis=1)]
                parts[p.code]=dict(v=xyz.tolist(),f=ids.tolist(),title=p.desc,stock=p.material,
                    remarks=p.note,box=bbox(p.solid).tolist(),weight_g=round(1000*p.data[3],5))
            assert a.key not in groups[group]
            groups[group][a.key]=dict(code=p.code,T=a.base.round(9).tolist(),role=a.group,film=film(a,group=='Small'))
    data=dict(checks=checks,parts=parts,groups=groups,engrave={k:graphic(k)for k in beammarks.ANCHORS})
    TEMP.mkdir(parents=True,exist_ok=True)
    (TEMP/'beam.json.gz').write_bytes(gzip.compress(json.dumps(data,ensure_ascii=False,separators=(',',':'),
            allow_nan=False).encode('utf8'),mtime=0))
    print(checks)
    print(len(parts),sum(len(s)for s in groups.values()),sum(len(p['f'])for p in parts.values()))
if __name__=='__main__':main()
