"""Check the mobile Q26 tools against S48 and the installed Dress and tap groups.

All dimensions mm. Six C6 programmes. Poses are the 100 Hz records. The
two heads include the new ET loom, switches, board and fanouts as solids.
Independent checks cover the portable support, which is absent here.
"""
import csv
import json
import sys
import math
import hashlib
from collections import defaultdict,Counter
import numpy as np
from a350 import flex,reach,fan
from .q26_motion import save
from .q26 import DEST,BUILD,KITS
from .q26_station import C,imported
from .assembly import carrying
from .c6_motion import scenario
from .assist_outer import ORIGIN,obs,reach as limit
from .assist_cells import cells
from .assist_model import D as S48
from .drive_virtual import NAMES
from .drive_load import read_arrays
from .strand_path import carrying as angles
from .tap_section import build as loop
from .geometry import bbox,move
from .export import writecsv

# Replace the former in-line tails in Dress. For these three, Q26 solids
# include the jacket and all 14 breakouts, with their exact CAD axes.
AM=BUILD/'q-motion'
OBJ=AM/'nominal.npz'
LEGENDS=AM/'nominal.json'
STEPS=[f'{i}'for i in range(7)]
JOBS=(*STEPS,*KITS)
M21=('Y21-A-H','Y21-A-L','Y21-B-H','Y21-B-L','Y21-M4-AX-07','Y21-M4-AX-08','Y21-C02-S1')
M22=('Y22-M6-AX-11','Y22-M6-AX-12','Y22-C02-S2')
PAD=2.    # Report the lesser result if only a lower-bound test was necessary.


def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()


def rig(F):
    u=loop(angles()[2:4])
    M=np.eye(4)
    M[:3,:3]=u.R[0]
    M[:3,3]=u.O[0]
    return F['2']@M


def slab(a,axis,n):
    """Cover the *solid* by slicing along one world axis.

    On each slab the extreme coordinates transverse to the chosen axis
    occur on the boundary. Include the complete extent of every boundary
    pole cell intersecting that slab. This also covers interior points.
    """
    b=np.linspace(a[:,0,axis].min(),a[:,1,axis].max(),n+1)
    boxes=[]
    for x,y in zip(b,b[1:]):
        keep=(a[:,1,axis]>=x)&(a[:,0,axis]<=y)
        if not keep.any():continue
        l=a[keep,0].min(0);h=a[keep,1].max(0)
        l[axis]=x;h[axis]=y
        boxes.append([l,h])
    return np.array(boxes)+np.array([[-.00001]*3,[.00001]*3])


def index():
    AM.mkdir(parents=True,exist_ok=True)
    F=carrying()
    F['21']=rig(F)
    units=imported('S48')
    table={}
    trunk=[]
    covers={}
    for key,b in units.items():
        bank,rank,name=key
        if bank=='Q26':
            with (C/'Module.csv').open(encoding='utf-8-sig')as f:
                k,=[r['group']for r in csv.DictReader(f)if r['key']==name]
            tag=k
        elif bank=='Dress':
            k='6' if name not in ('D1','D2','V1','V2')else'0'
            tag='wrist'if k=='6'else'station'
        elif bank=='Saddle':
            tag='bridge';k='0'
        elif bank in ('P0','Y11','Y12','M3','Y21','Y22'):
            if name in M21+M22:continue
            k={'P0':'0','Y11':'0','Y12':'1','M3':'2','Y21':'21','Y22':'4'}[bank]
            tag=bank
        else:continue
        pos=move(b,np.linalg.inv(F[k]))
        if bank=='P0':
            body=cells(pos)
            covers[name]=len(body)
            trunk.append(slab(body,0,84))
            continue
        if tag=='station' and name.startswith('V'):a=slab(cells(pos),1,24)
        elif tag=='station':a=slab(cells(pos),0,72)
        else:a=np.array([bbox(pos)])
        table[bank+'/'+name]=dict(frame=k,tag=tag,cells=a.tolist())
    assert len(trunk)==len(covers)==22
    # Use the same interval grid and include all wires in every section.
    slabs=slab(np.concatenate(trunk),0,94)
    table['P0/LOW']=dict(frame='0',tag='P0',cells=slabs.tolist())
    save(C/'P0-Intervals.json',dict(x_slabs=slabs.tolist(),wire_cells=covers,axes='X,Y,Z world mm. Tessellation independent pole hulls.'))
    sizes=Counter(v['tag']for v in table.values())
    assert sizes==dict(T1=76,T2=38,wrist=10,station=4,P0=1,bridge=8,Y11=20,Y12=19,M3=3,Y21=9,Y22=19),sizes
    save(LEGENDS,dict(labels=table,reference=digest(C/'S48.json')))
    print(sizes,flush=True)


def pose(j):
    return AM/f'pose-{j}.npz'


def frames(j):
    name=NAMES[j]
    AM.mkdir(parents=True,exist_ok=True)
    prog=scenario(j)
    q=np.array([s.q for s in prog.frames])
    assert np.array_equal(np.radians(q),read_arrays(name,'fine')['angles'])
    state=np.empty((len(q),len(JOBS),3,4))
    for i,s in enumerate(prog.frames):
        f=s.group_frames(prog.pick,prog.drop,prog.angles)
        state[i]=[f[g][:3]for g in JOBS]
    np.savez_compressed(pose(j),F=state,q=q)
    print(name,len(q),'poses',flush=True)


def read(j):
    if not pose(j).exists():frames(j)
    with np.load(pose(j))as a:
        F=a['F']
        q=a['q']
    return {k:F[:,i]for i,k in enumerate(JOBS)},q


def rel(a,b):
    """B in A, throughout a move."""
    r=a[:,:,:3].transpose(0,2,1)
    R=r@b[:,:,:3]
    o=(r@(b[:,:,3]-a[:,:,3])[...,None])[:,:,0]
    return R,o


def ext(a):
    return (a[:,0,:]+a[:,1,:])*.5,(a[:,1,:]-a[:,0,:])*.5


def independent():
    info=json.loads(LEGENDS.read_bytes())
    assert info['reference']==digest(C/'S48.json')
    group=defaultdict(list)
    for k,r in info['labels'].items():
        a=np.array(r['cells'])
        group[r['tag']].append((k,a[0]if len(a)==1 else a,r['frame']))
    return group


def outer(j):
    units=independent()
    F,q=read(j)
    out=[]
    for group in KITS:
        p=[(k.split('/',1)[1],b)for k,b,g in units[group]]
        R,o=rel(F[group],F['1'])
        v=o+(R@ORIGIN)
        tests=obs(p,v,group,R.transpose(0,2,1),np.radians(q),threshold=40.)
        rows=[[NAMES[j],group,k,len(q),f,round(f*.01,2),d,m]for k,f,d,m in tests]
        out+=rows
        print('shoulder',j,min(rows,key=lambda r:r[-1]),flush=True)
    save(AM/f'shoulder-{j}.json',out)
    return out


def summarize():
    result=[]
    for j in range(6):result.extend(json.loads((AM/f'shoulder-{j}.json').read_bytes()))
    assert sum(r[3]for r in result)==114*78702
    writecsv(C/'ShoulderMotion.csv','path tool key frames nearest_tick time_s centre_min_mm margin_mm'.split(),result)
    worst=min(result,key=lambda r:r[-1])
    assert worst[-1]>0.,worst
    save(C/'ShoulderMotion.json',dict(estimate_mm=limit(),nearest=worst,solids=114,poses=78702,
        cases=len(result),tests=sum(r[3]for r in result),s48_enclosures=digest(S48/'External.json'),
        scope='All Q26 head solids in their parent axes vs S48 additions. Uses the shoulder ball, four zone bounds and cap slabs of assist_outer. The minimum lower bound can occur at a different tick than minimum distance to the centre. No flex or between-sample claim.'))


def main():
    if 'index'in sys.argv:index()
    if 'pose'in sys.argv:
        for j in range(6):frames(j)
    if 'outer'in sys.argv:
        for j in range(6):outer(j)
        summarize()


if __name__=='__main__':main()
