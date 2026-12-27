"""Animation and optical data for a common Q1-C installation, no GUI needed."""
from .prepare import OUT,solids
from engineering import integrated as u
from engineering.comb import read_runs,rgb
from a350.job import Job
from a350 import fan,flex,spec
from a350.fixtures import LAYOUTS
from a350.c6marks import tiles
import gzip,json,math,sys
import cv2 as cv
import numpy as np

def save(name,d):
    OUT.mkdir(exist_ok=True,parents=True)
    p=OUT/(name+'.json.gz')
    p.write_bytes(gzip.compress(json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode(),compresslevel=5,mtime=0))
    print(p.name,p.stat().st_size,flush=True)

def p0():
    out={}
    for key,t in read_runs().items():
        R=70.-t.u
        y=-117.+t.v
        a=np.linspace(0.,np.pi/2,65)
        bends=np.array([-440.-R*np.cos(a),np.full_like(a,y),-14.+R*np.sin(a)]).T
        points=np.vstack(([-510.+t.u,y,-126.],bends,t.pos(np.linspace(0.,t.end,int(t.end)+1))))
        length=t.tail+t.length()
        assert abs(np.linalg.norm(np.diff(points,axis=0),axis=1).sum()-length)<.01
        out[key]=dict(v=points.round(6).tolist(),d=t.diam,mm=round(length,4),color=rgb(key))
    assert len(out)==22
    return out

def animate(step=8):
    j=Job()
    d=dict(dims=[spec.SHOULDER_Z,spec.ARM,spec.FORE],limits=spec.LIMITS,
        steps=j.stages,targets=spec.MARKS,animation=[],poses={},revision='Q1-C')
    poses=sorted({0,2350,3500,8370,10896}|{s[k]for s in j.stages for k in ['start','end']})
    d['wire_time']=sorted(set(range(0,len(j.frames),step))|set(poses))
    active={'P1','P2','P3','P4','P5','M6'}
    p=j.frames[0]
    runs=u.routes(p.q,p.group_frames())
    assert len(runs)==30 and active<=set(runs)
    runs.pop('P0')
    d['wires']={k:dict(x=c.frame,material=c.mat,r=c.radius,nodes=c.ends,mm=round(c.length,3),
            pt=[c.p.round(5).tolist()])for k,c in runs.items()}
    d['breakout']=p0()
    for t,stamp in enumerate(j.frames):
        F=stamp.group_frames()
        loc={k:F[k][:3,3].round(6).tolist() for k in ['T1','T2','loadT1','loadT2']}
        d['animation'].append([t,[round(x,7)for x in stamp.q],loc,stamp.jaw])
        if t in poses:d['poses'][str(t)]={k:v.round(8).tolist()for k,v in F.items()}
    for t in d['wire_time'][1:]:
        stamp=j.frames[t]
        paths=flex.paths(stamp.q,stamp.group_frames(),only=active,n=10)
        assert set(paths)==active
        for k,c in paths.items():
            a=d['wires'][k]['pt']
            assert len(c.p)==len(a[0])
            a.append(c.p.round(5).tolist())
    save('Q1C-Track',d)
    return d
def isfixture(k,item):
    return item.group=='loadT1'or k.startswith('Nest-T1-')or k in ('Mark21','Mark31','Mark33','Mark23')
def plate(A,kind):
    B=u.Assembly()
    B.items={u.ids(k,kind):v for k,v in A.items.items()if isfixture(k,v)and(not k.startswith('Test-')or k=='Test-PCB')}
    B.parts={a.part.code:a.part for a in B.items.values()}
    d=solids(B)
    layout=LAYOUTS['P1'if kind in u.VARIANTS else kind]
    lib=cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_50)
    d['markers']={str(n):cv.aruco.generateImageMarker(lib,n,6).astype(bool).astype(int).tolist()for n in layout.allowed}
    d['witness']=layout.witness
    if layout.name!='P1':
        d['carrier_tags']=[(i,layout.pieces[i][2])for i in layout.pair]
    if kind=='C6':d['ink']={'C63-'+l:list(tiles(i))for i,l in enumerate('ABCD')}
    d['kind']=kind.split('-')[-1]if kind.startswith('B99')else kind
    for k,c in {'PB2L':'Champagne','C61':'Tray','C62':'Lens','C63':'Flag','P14':'Nickel','P15':'Champagne','P16':'Ash'}.items():
        if k in d['parts']:d['parts'][k]['cmf']=c
    save('Q1C-'+kind,d)
def machine(A):
    B=u.Assembly()
    B.items={k:v for k,v in A.items.items() if not isfixture(k,v)}
    assert len(B.items)==469,len(B.items)
    B.parts={a.part.code:a.part for a in B.items.values()}
    d=solids(B)
    for k,c in {'A62Q':'Basalt','V02E':'Basalt','V03E':'Basalt','W01E':'Table','V09':'Ash','V10':'Ash',
        'Q61':'Basalt','Q62':'Ruby','Q63':'Rubber','QN3':'Nickel','QS-LS7':'Ash','QS-LS8':'Ash',
        'SM_CLEARANCE_ONLY':'Ash','IO_UNUSED':'Nickel','USB_CLEARANCE_ONLY':'Ink',u.MARKER:'Champagne'}.items():
        d['parts'][k]['cmf']=c
    save('Q1C-Rig',d)
def main():
    args=sys.argv[1:]or ['track','C6','P11','B99-S2','B99-FIO']
    for k in args:
        if k=='track':animate();continue
        a=u.brief(k)
        plate(a,k)
        if k=='C6':machine(a)
        del a
if __name__=='__main__':main()
