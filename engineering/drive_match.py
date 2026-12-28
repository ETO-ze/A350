"""Interrogate the sampled Blender centreline bank at every 100 Hz job tick.
No cable cut or electrical qualification is inferred from this playback test.
"""
import gzip,json
import numpy as np
from .drive_stage import HERE,DEST,loadmeta,Job,R,frames,mag,carrying,layer
from .tap_base import save
from .tap_paths import tables
from . import tap_y21,tap_y22,tap_y12,tap_m3,tap_base
from a350.vision import write

def frameset(Q,src):
    F=np.array([frames(q)for q in Q])
    T={str(i):a for i,a in enumerate(F.transpose(1,0,2,3))}
    L=src['S21']
    B=np.broadcast_to(np.eye(4),T['2'].shape).copy()
    B[:,:3,:3]=R.from_quat(L[:,[4,5,6,3]]).as_matrix()
    B[:,:3,3]=L[:,:3]
    T['S21']=T['2']@B
    T['L22']=T['4']@tap_y22.C
    return T
def interp(v,indices):
    k=np.minimum(indices.astype(int),len(v)-2)
    s=(indices-k).reshape((len(indices),)+(1,)*(v.ndim-1))
    return v[k]*(1.-s)+v[k+1]*s
def world(F,p):
    return np.einsum('bij,bkj->bki',F[:,:3,:3],p)+F[:,None,:3,3]
def ends(d,src,T):
    pts={}
    for name,h in d['leads'].items():
        v=src[name]
        line=d['frames'][name.split('/')[0]]
        if h['bank']:P=interp(v[:,[0,-1],0],src[h['bank']])
        else:P=v[None,[0,-1],0]
        pts[name]=world(T[line],P)
    return pts
MOTORS=(('Y11',1,'C01-S1'),('Y12',2,'C01-S2'),('M3',3,'C01-C'),('Y21',4,'C02-S1'),('Y22',5,'C02-C'),('Y22',6,'C02-S2'))
def terminals(T,pts):
    base=frames(carrying())
    tableset={m.P.name:(m.F,tables(m.P/'Knots.csv'))for m in (tap_y12,tap_m3,tap_y21,tap_y22)}
    tableset['Y11']=(np.eye(4),tables(tap_base.P/'Knots.csv'))
    for tag,n,bus in MOTORS:
        M,curves=tableset[tag]
        H=np.linalg.inv(base[n-1])@M
        for k in (f'AX-{2*n-1:02}',f'AX-{2*n:02}',bus):
            c=curves[k];s=H@np.r_[c(c.x[-1]),1.]
            target=world(T[str(n-1)],s[None,None,:3])[:,0]
            yield (tag+'/'+k,'M'+str(n),pts[tag+'/'+k][:,1],target,0.)
def splices(pts):
    # The two insulated single cores meet one pair face; neither single core
    # is supposed to be centred on that face. Compare both offsets and centroid.
    def join(a,b):
        yield a,b,pts[a][:,1],pts[b][:,0],0.
    def branch(tag,k,pair):
        names=[tag+'/'+tag+'-'+k+'-'+n for n in 'HL']
        end=1 if k=='A'else 0
        t=pts[pair][:,end]
        r=.539 if pair=='Y12/C01-S2'else .645 if tag in ('Y11','Y12')else .646
        for name in names:yield pair,name,t,pts[name][:,1-end],r
        yield pair,tag+'-'+k+'-mid',t,(pts[names[0]][:,1-end]+pts[names[1]][:,1-end])*.5,0.
    for name in pts:
        group,k=name.split('/')
        if group not in ('P1','P2','P3','P4','P5'):continue
        if name in ('P2/C01-C','P3/C02-B'):continue
        prev='P'+str(int(group[1])-1)+'/'+k
        if prev=='P0/C01-B':prev='Y11/C01-B'
        if prev=='P0/C02-A':prev='P0/C02'
        yield from join(prev,name)
    for n in range(1,13):
        row=MOTORS[(n-1)//2]
        k=f'/AX-{n:02}'
        yield from join(('P0','P2','P3','P3','P3','P3')[(n-1)//2]+k,row[0]+k)
    yield from join('P3/C01-C','M3/C01-C')
    for k in ('EM','AH3','AH4','AH5','AHLOCK','AHUNLOCK','SL7','SL8'):
        yield from join('P5/'+k,'G6/'+k)
    for n,a,b,c in [('Y11','P0/C01','Y11/C01-B','Y11/C01-S1'),('Y12','P1/C01-B','P2/C01-C','Y12/C01-S2'),
                    ('Y21','P3/C02-A','P3/C02-B','Y21/C02-S1'),('Y22','P3/C02-B','Y22/C02-C','Y22/C02-S2')]:
        for kind,name in zip('ABS',(a,b,c)):yield from branch(n,kind,name)
def main():
    d=loadmeta()
    track=json.loads(gzip.decompress((HERE/'Q1C-Track.json.gz').read_bytes()))
    Q=np.array([s.q for s in Job().frames])
    assert np.max(abs(Q-np.asarray([z[1]for z in track['animation']])))<1.e-6
    with np.load(HERE/'Drive.npz')as src:
        T=frameset(Q,src)
        pts=ends(d,src,T)
    # End planes, compared in world coordinates. Use terminal dimensions
    # from the installed lead curves in their original local frames.
    np.savez(HERE/'Drive-Check.npz',**T)
    for k,h in track['breakout'].items():
        pts['P0/'+k]=np.array(h['v'][-75 if k=='C01'else -1])[None,None,:].repeat(2,axis=1)
    for k,h in track['wires'].items():
        if h['x']=='6':pts['G6/'+k]=world(T['6'],np.array(h['pt'][0])[[0,-1]][None])
    rows=[]
    for label,cases in [('交接',splices(pts)),('尾套',terminals(T,pts))]:
        for a,b,u,v,nom in cases:
            x=abs(mag(u-v)-nom)
            j=int(np.argmax(x))
            rows.append([label,a,b,nom,j,round(float(x[j]),8)])
    rows.sort(key=lambda z:-z[-1])
    print('playback',len(rows),len(Q),rows[:3])
    assert len(rows)==148 and rows[0][-1]<.02
    save('Playback','项目 参照 核对 预期偏心_mm 最大偏差时刻_10ms 偏心偏差_mm',rows,DEST)
if __name__=='__main__':main()
