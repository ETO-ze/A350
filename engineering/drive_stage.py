"""Build interpolation tables and exact rigid/terminal meshes for Drive.blend.
Run from the checkout using ordinary Python. Nothing here drives a controller.
"""
import gzip,json
import numpy as np
from scipy.spatial.transform import Rotation as R
from .drive_pose import layer,reference,models,exact,AXIS,AT,mag,carrying
from .drive_cell import MODS,DEST
from .tap_stage import HERE,mesh
from .tap_paths import tables,diameters,tone,COLD
from .tap_y11 import incoming,leads
from . import tap_base,tap_y21,tap_y22
from .geometry import move
from a350.kinematics import frames
from a350.job import Job
from a350.vision import write

FR={'Y11':'0','Y12':'1','M3':'2','Y21':'S21','Y22':'L22'}|{t:str(i)for t,i in AT.items()}
STEP=[2.0,1.5,1.35,1.25,1.2,2.]
MAX=.010
def midpoint(a,b,m):
    err=max(float(mag((u+b.bank[k])*.5-m.bank[k]).max())for k,u in a.bank.items())
    if m.frame is not None:
        # Include the effect of the S21 follower orientation at a 100 mm radius.
        B=R.from_matrix(a.frame[:3,:3]);C=R.from_matrix(b.frame[:3,:3]);M=R.from_matrix(m.frame[:3,:3])
        T=B*((B.inv()*C)**.5)
        err=max(err,mag((a.frame[:3,3]+b.frame[:3,3])*.5-m.frame[:3,3])+100.*(T.inv()*M).magnitude())
    return float(err)
def palette(tag,j,q,base,extras):
    a,b=map(float,(min(q),max(q)))
    data={};score=[]
    def get(x):
        if x not in data:data[x]=layer(tag,base,x,True)if j==3 else layer(tag,x,check=True)
        return data[x]
    def split(l,r,depth=0):
        m=(l+r)*.5;error=midpoint(get(l),get(r),get(m))
        if error>MAX:
            assert depth<6,(tag,l,r,error)
            return split(l,m,depth+1)+split(m,r,depth+1)
        score.append(error)
        return [r]
    # Preserve extrema and the shared pose between the J3 and J4 charts.
    pins=sorted({a,b,*extras})
    assert pins[0]==a and pins[-1]==b
    u=[a]
    for s,t in zip(pins,pins[1:]):
        for z in np.linspace(s,t,int(np.ceil((t-s)/STEP[j]))+1)[1:]:
            u.extend(split(u[-1],float(z)))
    record=dict(axis=j+1,low=a,high=b,poses=len(u),midpoints=len(score),
        control_mid_mm=round(max(score),8),fit_sample_mm=round(max(z.error for z in data.values()),8))
    assert record['fit_sample_mm']<.001,record
    print(tag,record,flush=True)
    return np.array(u),[data[k]for k in u],record
def sample(Q,tag,meta,packed):
    j=AXIS[tag];q=Q[:,j]
    extras=[carrying()[j]]
    if tag=='P3':extras.append(models()[0].bracket)
    angles,data,record=palette(tag,j,q,None,extras);meta['charts'].append(record)
    ix=np.interp(q,angles,np.arange(len(data)))
    labels=[f'J{j+1} {z:+011.6f}'for z in angles]
    if tag=='P3':
        bracket=models()[0].bracket
        b=Q[:,3];mask=b!=0.
        assert np.all(abs(q[mask]-bracket)<1.e-9)
        turns,more,record=palette(tag,3,b,bracket,[0.]);meta['charts'].append(record)
        ix[mask]=len(data)+np.interp(b[mask],turns,np.arange(len(more)))
        assert midpoint(data[list(angles).index(bracket)],more[list(turns).index(0.)],more[list(turns).index(0.)])<1.e-8
        data+=more
        labels.extend(f'J4 {z:+011.6f}'for z in turns)
        F=np.asarray([w.frame for w in data])
        r=R.from_matrix(F[:,:3,:3]).as_quat()[:,[3,0,1,2]]
        for h in range(1,len(r)):
            if r[h]@r[h-1]<0:r[h]*=-1.
        t=np.arange(len(r))
        out=np.array([np.interp(ix,t,w)for w in np.c_[F[:,:3,3],r].T]).T
        out[:,3:]/=mag(out[:,3:])[:,None]
        packed['S21']=out
    meta['key_names'][tag]=labels
    packed[tag]=ix
    for key in data[0].bank:
        assert key not in packed
        packed[key]=np.array([v.bank[key]for v in data],dtype=np.float32)
        name=key.split('/')[1]
        if key.startswith('P'):
            meta['leads'][key]=dict(d=diameters()[name],col=tone(name),bank=tag)
        else:meta['leads'][key]['bank']=tag
def ends(meta,packed):
    mounts=[(tap_base,np.eye(4),tap_base.components())]+[(m,m.F,m.placed())for m in MODS]
    p=frames(carrying())
    assert mag((p[2]@layer('P3',carrying()[2]).frame-tap_y21.F)).max()<1.e-8
    for mod,F,items in mounts:
        tag=mod.P.name
        if tag in ('Y11','M3','Y12'):assert np.max(abs(F-p[int(FR[tag])]))<1.e-8
        for name,w,c in items:
            obj=mesh(move(w,np.linalg.inv(F)))
            obj['col']=c.lower()
            meta['parts'][tag+'/'+name]=obj
        for name,s in tables(mod.P/'Knots.csv').items():
            key=tag+'/'+name
            if tag=='Y11':
                w=leads()[name];d,c=w.diam,w.col
            elif name.startswith('Y'):d,c=mod.single(name),COLD[name[-1]]
            elif name.startswith('AX'):d,c=2.30,tone(name)
            else:d,c=mod.bus(name),tone(name)
            meta['leads'][key]=dict(d=d,col=c.lower(),bank='')
            if tag=='Y22'and name in tap_y22.MOVING:continue
            if tag=='Y21'and name in models()[0].flex:continue
            packed[key]=exact(s).astype(np.float32)
    assert len(meta['parts'])==37 and len(meta['leads'])==43
def loadmeta():
    with gzip.open(HERE/'Drive.json.gz','rt',encoding='utf8')as f:return json.load(f)
def main():
    HERE.mkdir(exist_ok=True,parents=True)
    diff,_=reference()
    Q=np.array([z.q for z in Job().frames])
    trim=incoming()
    meta=dict(lead_mm=trim.tail+trim.length(),leads={},parts={},frames=FR,L22=tap_y22.C.tolist(),
        charts=[],key_names={},ticks=len(Q),w01_max_mm=round(diff,10))
    packed={}
    ends(meta,packed)
    for tag in AT:sample(Q,tag,meta,packed)
    a=meta['leads'];assert len(a)==118 and sum(bool(v['bank'])for v in a.values())==85
    assert all((packed[k].ndim==4)==bool(v['bank'])for k,v in a.items())
    ctrl=sum(packed[k].size//9 for k in a);print(ctrl,'sets of controls')
    with gzip.open(HERE/'Drive.json.gz','wt',encoding='utf8',compresslevel=4)as f:
        json.dump(meta,f,separators=(',',':'),allow_nan=False)
    np.savez(HERE/'Drive.npz',**packed)
    write(DEST/'Sampling.json',dict(reference_mm=meta['w01_max_mm'],samples=len(Q),cubic_points=ctrl,charts=meta['charts'],
        control_mid='per accepted interpolation interval, control polygon mid-angle deviation in mm',
        fit_sample='cubic vs analytical trunk centre at 7 samples per segment plus endpoint, for keys and their mid-angles',
        scope='Viewport approximation. This file is not used to specify cuts or demonstrate clearance.'))
if __name__=='__main__':main()
