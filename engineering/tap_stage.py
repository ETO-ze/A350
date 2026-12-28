"""Export source meshes and exact Hermite handles for one assembly detail."""
import numpy as np
import gzip,json
from .tap_base import components
from .tap_y11 import leads,flats
from .strand_shell import bodies
from .comb import rgb
from .flex_pack import read,D
from .export import triangles
from a350.spec import ROOT
from a350.yfit import tag
HERE=ROOT/'build'/'blender'
def mesh(s):
    v,f=triangles(s,.012,.12)
    pts,ix=np.unique(np.round(v.astype(float),5),axis=0,return_inverse=True)
    faces=ix.ravel()[f]
    ok=(np.diff(np.sort(faces,axis=1),axis=1)>0).all(axis=1)
    return dict(v=pts.tolist(),f=faces[ok].tolist())
def handles(w):
    t=w.cs.x
    return dict(d=w.diam,col=w.col,t=np.c_[t,w.cs(t),w.cs(t,1)].round(10).tolist())
def main():
    data={k:mesh(s)for k,s,_ in components()}
    other=['K03','M1','K18-2','K18-2.01','K18-2.02','K21-1','K21-1.01','K21-1.02']
    ref={x.tag:mesh(x.shape)for x in bodies()if x.tag in other}
    assert len(ref)==len(other)
    cables={k:handles(w)for k,w in list(leads().items())+list(flats())}
    section={v[0]:float(v[3])for v in read(D/'StrandList.csv')[1:]if v[2].startswith('P1')}
    for k,i,s,*a in read(D/'StrandNodes.csv')[1:]:
        if k in section and float(s)<=66.:
            name=k[:3] if k.startswith('C0')else k
            d=cables.setdefault('P1-'+name,dict(d=section[k],col=rgb(name),t=[]))
            assert int(i)==len(d['t'])
            d['t'].append([float(s),*map(float,a)])
    for k in cables:
        if k.startswith('P1-'):
            src=cables['P0-'+k[3:]if k!='P1-C01'else'C01-B']
            assert np.linalg.norm(np.array(src['t'][-1][1:4])-cables[k]['t'][0][1:4])<1.e-5
            assert src['d']==cables[k]['d']
    assert len(section)==20 and len(cables)==52
    print('bodies',len(data)+len(ref),'leads',len(cables),'points',sum(len(v['t'])for v in cables.values()))
    HERE.mkdir(exist_ok=True,parents=True)
    with gzip.open(HERE/'Y11.json.gz','wt',encoding='utf8')as f:
        json.dump(dict(drawing=tag(),new=data,existing=ref,leads=cables),f,separators=(',',':'),allow_nan=False)
if __name__=='__main__':main()
