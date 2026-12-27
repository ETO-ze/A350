"""Trace the physical wire allowance into joint loads on the R350 path.

These are *sensitivity* cases for rigidised supports, not an elastodynamic
model. Equal weight is not sufficient: an extra gram near the wrist has a
different effect from a gram at the base.
"""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
import itertools,io,json
import numpy as np
from a350.kinematics import frames
from a350 import fan,reach
from a350.vision import write
from .reactions import builds,fit,tables,body_data,dynamics
from .reach_motion import build_station,nominal,refit
from .dynamics import EXTRA,shift,grad,DT
from .flex_pack import D,save,read
from .export import writecsv
from a350 import spec as s

def material():
    # Moving mass by service. Preserve the complete budget per wire,
    # including offset and field trim, allocating rounding to the last run.
    src={k:(float(mm),float(dens),float(g))for k,grp,mm,dens,g in read(D/'Moving.csv')[1:]}
    extra={(k,t):max(0.,float(hi))for t,k,lo,hi,walk in read(D/'Allowance.csv')[1:]}
    L={k:float(mm)for k,_,_,_,mm,*_ in read(D/'Route.csv')[1:]}
    L.update({k:float(mm) for k,_,mm,*_ in read(D/'FanShape.csv')[1:]})
    rows=[]
    for key,(mm,dens,g)in src.items():
        if g==0:continue
        if key=='Y12 Y21 Y22':
            for name,t,p in [('Y12','P2',98.7),('Y21','P3',349.),('Y22','P3',L['P3'])]:
                rows.append([t,name,p,p,6.])
            continue
        runs=[]
        def add(t,a=0.,b=None):
            if b is None:b=L[t]
            runs.append([t,key,a,b,(b-a+extra.get((key,t),0.))*dens*.001])
        def arm(n):
            for i in range(n):add(f'P{i+1}')
        if key.startswith('AX-'):
            j=(int(key[3:])+1)//2
            assert 2<=j<=6
            if j==2:arm(1);add('P2',0.,77.5);add('M2V')
            elif j==3:arm(2);add('P3',0.,130.5);add('M3')
            elif j==4:arm(2);add('P3',0.,349.);add('M4')
            else:arm(3);add('M'+str(j))
        elif key=='C01-B':arm(1);add('P2',0.,98.7)
        elif key=='C01-C':add('P2',98.7);add('P3',0.,130.5);add('M3')
        elif key=='C01-S2':add('M2D')
        elif key=='C02-A':arm(2);add('P3',0.,349.)
        elif key=='C02-B':add('P3',349.)
        elif key=='C02-S1':add('M4')
        elif key=='C02-S2':add('M6')
        elif key=='C02-C':add('M5')
        elif key.startswith('QSL'):add(key)
        elif key=='P1-P5':arm(5)
        else:arm(5);add(key)
        delta=g-sum(r[-1] for r in runs)
        assert abs(delta)<.24,(key,delta)
        runs[-1][-1]+=delta
        rows.extend(runs)
    assert abs(sum(r[-1]for r in rows)-sum(v[-1]for v in src.values()))<1.e-7
    return rows,L

def wire_points(q,rows,L):
    # Midpoint quadrature with normalised arc length. End tap positions
    # follow flex_slip (station mm). No averaging the weight of a branch
    # over the whole length of a partially stripped trunk.
    curves=fan.overlay(reach.paths(q,n=24),n=30)
    fs=frames(q)
    for name in sorted(set(r[0]for r in rows)):
        obj=curves[name]
        t=int(obj.frame);ref=fs[t]
        p=obj.p@ref[:3,:3].T+ref[:3,3]
        u=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        assert abs(u[-1]-L[name])<.8,(name,u[-1],L[name])
        u*=L[name]/u[-1]
        for tag,k,a,b,g in rows:
            if name!=tag:continue
            n=max(1,int(np.ceil((b-a)/3.)))
            v=a+(np.arange(n)+.5)*(b-a)/n
            w=np.column_stack([np.interp(v,u,col)for col in p.T])
            # Proximal / split / distal attachment assumptions.
            choices=np.full((3,n),t,int)
            if name=='P1':
                # Treat the whole loop as moving on J1, even its fixed end.
                choices[:]=1
            elif name in ('P2','P4','P5','M6'):
                choices[1]+=v>L[name]*.5
                choices[2]+=1
            elif name=='P3':
                choices[0]=np.where(v<=349.,2,3)
                choices[1]=np.select((v<=239.75,v<=411.6),(2,3),4)
                choices[2]=np.select((v<=130.5,v<=349.),(2,3),4)
            assert choices.min()>=1
            yield name,k,g/n,choices,w

def assemble(points,fs,c):
    mass=defaultdict(list)
    for tag,k,g,frameset,p in points:
        arm=frameset[c]
        for t in np.unique(arm):
            R=fs[t][:3,:3]
            local=(p[arm==t]-fs[t][:3,3])@R
            mass[t].append(np.column_stack((np.full(len(local),g),local)))
    return {j:np.vstack(v)for j,v in mass.items()}

def stats(points):
    m=points[:,0]*.001
    p=points[:,1:]*.001
    centre=np.average(p,axis=0,weights=m)
    x=p-centre
    H=x.T@(x*m[:,None])
    return m.sum(),centre,np.trace(H)*np.eye(3)-H

def scale(B,distribution):
    base=B.copy()
    for k,m,r,_ in EXTRA:
        if not k.isdigit():continue
        w,p,I=B[k]
        add,c,J=stats(distribution[int(k)])
        new=w+add-m
        cm=(w*p+add*c-m*np.array(r)*.001)/new
        Q=I+shift(p-cm,w)+J+shift(c-cm,add)-shift(np.array(r)*.001-cm,m)
        assert np.linalg.eigvalsh(Q).min()>0.
        base[k]=(new,cm,Q)
    return base

def sensitivity(fs,boxes):
    # For any one additional 1 kg point on a specified link, joint torque
    # on this trajectory is a polynomial of degree <= 2 in local (x,y,z).
    # Recover tensor-product quadratic Bernstein control values from
    # midpoint samples. Their convex hull bounds the polynomial throughout
    # the box. A mass mixture is a convex combination of unit masses.
    S=np.array([[1.,0.,0.],[-.5,2.,-.5],[0.,0.,1.]])
    W=np.kron(np.kron(S,S),S)
    a=[-fs[:,1,:3,2],fs[:,2,:3,0],fs[:,3,:3,0],fs[:,4,:3,1],
       fs[:,5,:3,0],fs[:,6,:3,1]]
    P=fs[:,:,:3,3]*.001
    ans=np.zeros((len(fs),6))
    report=[]
    for t in range(1,7):
        b=boxes[t]
        local=np.array(list(itertools.product(*np.linspace(b[0],b[1],3).T)))*.001
        x=P[:,t,None,:]+local@fs[:,t,:3,:3].swapaxes(1,2)
        force=grad(grad(x))+[0.,0.,9.80665]
        for j in range(t):
            tau=(np.cross(x-P[:,j+1,None,:],force)*a[j][:,None,:]).sum(-1)
            lim=abs(tau@W.T).max(axis=1)
            ans[:,j]=np.maximum(ans[:,j],lim)
            report.append([t,*b.flatten(),j+1,round(float(lim.max()),6),round(float(DT*lim.argmax()),3)])
    return ans,report

def main():
    A=nominal(build_station())
    refit(A);fit(A,.35)
    B=body_data(A,t1=0.)
    B['loadT1']=next(z[2]for z in builds()if z[0]=='300g')
    j=reach.Reach()
    fs=np.array([frames(v.q)for v in j.frames])
    base=json.loads((s.ROOT/'mechanical/Reach/Loads/Limits.json').read_text(encoding='utf8'))
    i=round(base['second']/DT)
    assert j.frames[i].action==base['event']
    data,L=material()
    points=list(wire_points(j.frames[i].q,data,L))
    save('Share','分段 线号或接点 始_mm 末_mm 预算_g',[[*r[:-1],round(r[-1],7)]for r in data])
    masses=[];models={}
    allpts=defaultdict(list)
    for m,case in enumerate(('近端','分半','远端')):
        groups=assemble(points,fs[i],m)
        models[case]=scale(B,groups)
        for t,pts in sorted(groups.items()):
            allpts[t].append(pts[:,1:])
            g,r,_=stats(pts)
            masses.append([case,t,round(1000*g,4),*np.round(1000*r,3)])
        assert abs(sum(v[2]for v in masses[-6:])-sum(r[-1]for r in data))<.001
    boxes={}
    for t,blocks in allpts.items():
        a=np.vstack(blocks)
        boxes[t]=np.stack([np.floor(a.min(axis=0)/10.)-2,np.ceil(a.max(axis=0)/10.)+2])*10.
    unit,bracket=sensitivity(fs,boxes)
    room=sum(m for k,m,_,_ in EXTRA if k.isdigit())-sum(r[-1]for r in data)*.001
    assert room>0.
    rows=[];peak=[]
    with TemporaryDirectory(prefix='arm-check-')as td:
        for key,Q in [('原分配',B),*models.items()]:
            chk={}
            with redirect_stdout(io.StringIO()):
                result=dynamics(A,j,bodies=Q,output=Path(td),fs=fs,work=chk,stride=1)
            assert abs(chk['residual_J'])<.002
            if key=='原分配':assert result[1][3]==base['rigid_peak_Nm']
            data=np.array([r[1:7]for r in tables(Path(td),'CycleLoads')[1:]],float)
            assert len(data)==len(j.frames)
            assert np.max(abs(np.abs(data).max(axis=0)-[r[3]for r in result[:6]]))<.00001
            # The exported base series is rounded to 1e-6 Nm.
            for z,r in enumerate(result[:6]):
                allow=0. if key=='原分配' else room
                tau=abs(data[:,z])+.000001+unit[:,z]*allow
                worst=int(tau.argmax());high=1.4*float(tau[worst])
                rows.append([key,r[0],*r[2:5],round(allow*1000,4),round(unit[worst,z],6),
                             round(high,5),r[6],round(r[6]-high,5),round(DT*worst,3),j.frames[worst].action])
                if key!='原分配':peak.append((r[6]/high,rows[-1]))
            print(key,rows[-5],flush=True)
    save('MassFrames','分担 关节架 g Cx_mm Cy_mm Cz_mm',masses)
    save('MassBoxes','关节架 下界x 下界y 下界z 上界x 上界y 上界z 受力轴 单位质量扭矩上界_Nm_kg 时刻_s',bracket)
    save('MassSensitivity','分担 轴 静力峰值_Nm 惯性合成峰值_Nm RMS_Nm 待分配_g 该时刻_Nm_kg 计余量乘1.4_Nm 参考_Nm 差值_Nm 时刻_s 事件',rows)
    ratio,r=min(peak)
    write(D/'MassCases.json',dict(scope='R350, 300g test mass. Three alternative rigid attachments at peak-load pose. Free mass restricted to frame boxes. Does not bound real wire forces, impact, actuator tolerance, friction, rotor inertia, vibration, hose tension, local part strength or thermal ratings.',
          rows=len(rows),frames=len(j.frames),snapshot_s=round(i*DT,3),basis=r[0],axis=r[1],kg_unallocated=round(room,8),scaled=r[7],reference=r[8],spare_Nm=r[9],ratio=round(ratio,5)))
    print('limiting',ratio,r,flush=True)
if __name__=='__main__':main()
