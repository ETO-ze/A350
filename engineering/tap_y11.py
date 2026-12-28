"""Build and verify the fixed Y11 and M1 breakout against Q1-C."""
import hashlib
import numpy as np
from itertools import combinations
from scipy.interpolate import CubicHermiteSpline
from .tap_base import P,O,WAYS,BOLTS,MOUNT,HUB,WASH,LID,components,save
from .tap_lead import Lead,tables,back,separation,mating,floor
from .strand_check import Pieces
from .strand_shell import Rigid,bodies,pieces,test
from .comb import read_runs,rgb,Run
from .comb_step import sweep
from .strand_path import mag,spans
from .geometry import cyl,valid
from .export import export_step
from .flex_pack import read
from a350.vision import write
CUT=350.
LIMIT=.45
TONE={'H':'F1F3EA','L':'3165B2'}
def incoming():
    # Only C01 is replaced inside P0. Preserve the table path up to x=-74.
    x=read_runs()['C01']
    s=np.r_[x.cs.x[x.cs.x<CUT],CUT]
    return Run(x.name,x.diam,x.u,x.v,CubicHermiteSpline(s,x.cs(s),x.cs(s,1),extrapolate=False),CUT)
def leads():
    out={}
    for k,cs in tables(P/'Knots.csv').items():
        if k.startswith('Y11-'):d=1.20;col=TONE[k[-1]];minimum=8.
        elif k.startswith('AX'):d=2.30;col=rgb(k);minimum=24.
        else:d=2.60;col=rgb('C01');minimum=15.
        w=Lead(k,d,cs,col,.44)
        assert w.rad>minimum,(k,w.rad)
        out[k]=w
    assert len(out)==10
    return out
def flats():
    a=read_runs();a['C01']=incoming()
    for k,g in a.items():
        s=np.r_[250.,g.cs.x[g.cs.x>250.]]
        cs=CubicHermiteSpline(s,g.pos(s),g.pos(s,1))
        yield 'P0-'+k,Lead('P0-'+k,g.diam,cs,rgb(k),1.2)

def run_cad():
    w=leads()
    items=components()
    h=incoming()
    raw,_,_=sweep(h)
    items.append(('P0-C01-A',raw,rgb('C01')))
    for k,t in w.items():items.append((k,t.solid(),t.col))
    report=export_step(items,P/'Y11-Installed.step',adaptive=True)
    assert report[1]==report[2]==21
    save('InstalledStep','file instances solids CAD_mm3 STEP_mm3 status',[report])
    return report
def interfaces(data):
    joins=[('P0-AX-0'+k,'AX-0'+k)for k in '12']
    for k in 'HL':
        joins.extend([('P0-C01','Y11-A-'+k),('Y11-B-'+k,'C01-B'),('Y11-S-'+k,'C01-S1')])
    expected=spans()['P1'].coords('C01',0.)[0]
    p,t=data['C01-B'].axes(False)
    assert mag(p-expected)<1.e-6 and mag(t-[1.,0.,0.])<1.e-7
    rows=[mating(data[a],data[b])for a,b in joins]
    save('Joins','入段 出段 面内偏心_mm 端面包容_mm 分界检查参数',rows)
    return joins
def check_gaps(data):
    joints=interfaces(data)
    g={k:Pieces(w,.2)for k,w in data.items()}
    rows=[]
    for i,j in combinations(sorted(g),2):
        if i.startswith('P0-')and j.startswith('P0-'):continue
        if (j,i)in joints:i,j=j,i
        butt=(i,j)in joints
        rows.append([i,j,'端面相接'if butt else '',*separation(g[i],g[j],LIMIT,7. if butt else 0.)])
    rows.sort(key=lambda v:(v[3],v[0],v[1]))
    assert len(rows)==265
    print('pairs',len(rows),rows[:4],flush=True)
    assert rows[0][3]>.06
    save('Pairs','线1 线2 交接 线间余量下界截至0.45mm 参数1 参数2',rows)
    return rows
def face(u,k):
    # The proprietary joint lead, and the measured two sleeves, replace
    # simple cylinders. Only compare the flat faces and check plane separation.
    if k=='M1':
        p=np.array([.57,-43.1,35.207]);n=np.array([0.,1.,0.]);r=3.25
        inside=True
    else:
        p=O[:3,3]+WAYS[k[-1]];n=np.array([1.,0.,0.]);r=2.65
        inside=u.name[4]=='A'
        p=p+n*(-7. if inside else 7.)
    a,t=u.axes(not inside)
    assert abs(n@(p-a))<1.e-7 and mag(t-n)<1.e-7
    gap=r-u.diam*.5-mag(p-a)
    assert gap>.35
    # Entire surface must lie in the open half-space except the contact cap.
    shift=((u.rings-p)@n*(1. if inside else -1.)).max()
    assert shift<1.e-6,(u.name,k,shift)
    return [u.name,k,*a.round(6),round(float(gap),5)]
def rigid(wires,reference):
    S=[z for z in bodies() if z.tag!='K17-2']
    assert len(S)==511
    C=[Rigid(k,k,s) for k,s,_ in components()]
    for j,y in enumerate(BOLTS,1):
        k='HexTool-'+str(j)
        t=cyl(3.,LID+WASH+3.,LID+WASH+88.,MOUNT[0]+HUB,MOUNT[1]+y)
        C.append(Rigid(k,k,t))
    contacts=[];out=[];qty=0
    for k,t in {**wires,**reference}.items():
        check=C if k in reference else S+C
        mate=('Y11-'+k[-1] if k.startswith('Y11-')else 'M1' if k in ('AX-01','AX-02','C01-S1')else '')
        if mate:
            contacts.append(face(t,mate))
            assert len([a for a in check if a.tag==mate])==1
        qty+=len(check)
        close=[a for a in check if a.tag!=mate]
        out.extend([[k,*r]for r in test(close,pieces(t),t.cs.x,t.outer,1.)])
    out.sort(key=lambda x:(x[5],x[0],x[1]))
    print('shell',qty,len(out),out[:4],flush=True)
    assert len(contacts)==9 and out[0][5]>.10
    save('SolidFaces','线号 接触面 中心X 中心Y 中心Z 径向余量_mm',contacts)
    save('Shell','线号 标记 零件号 近段数 CAD查询 余量下界截至1mm 参数',out)
    return qty,out
def main():
    path=P/'Y11-Installed.step'
    g=leads()
    q=back(path)
    assert len(q)==21 and all(valid(s)for s in q)
    rows=[]
    for s,w in zip(q[11:],g.values(),strict=True):
        rows.append(w.verify(s))
    print('solids',len(q),'leads',len(g),sum(r[1]for r in rows),flush=True)
    save('Poles','线号 曲面控制点 最大差_mm 体积差_ppm 径向偏移_mm 轴向偏移_mm',rows)
    ref=dict(flats())
    result=check_gaps({**ref,**g})
    pairs,details=rigid(g,ref)
    save('Lengths','线号 OD_mm 轨迹长_mm 曲率半径下界_mm 最紧参数',
         [[k,w.diam,round(w.measured,5),floor(w.rad,4),round(float(w.critical),4)]for k,w in g.items()])
    write(P/'Installed.json',dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),knots=sum(1 for r in read(P/'Knots.csv')[1:]),
        inserted=len(q),new_leads=len(g),lead_poles=sum(r[1]for r in rows),pairs=len(result),
        min_between_mm=result[0][3],wire_rigid_pairs=pairs,CAD_queries=sum(r[4]for r in details),
        min_to_rigid_mm=details[0][5],scope='Stationary P0, s >= 250, and M1 branch at T1 lift 32. Designed cut planes and installation tool only. Untwist, strip, bundle slip, joint construction, vibration and real insulation must be qualified.'))
if __name__=='__main__':
    import sys
    if 'write'in sys.argv:print(run_cad(),flush=True)
    main()
