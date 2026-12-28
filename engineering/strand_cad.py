"""Testable P1-P5 wire solids for the carrying-pose overlay."""
from math import pi
import zipfile,hashlib
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from .strand_path import spans,legs,unit,mag,TM,D,save,seams,carrying
from .flex_pack import requirement
from .comb import rgb
from .tube_surface import make
from .export import adaptive_volume,export_step
from .geometry import valid
from a350.vision import write

def limits(cs):
    t=cs.x
    slope=cs(t,1);h=np.diff(t)
    acc0=2*cs.c[1]
    acc1=acc0+6*h[:,None]*cs.c[0]
    chord=unit(np.diff(cs(t),axis=0))
    rms=np.stack([slope[:-1],slope[:-1]+h[:,None]*acc0*.5,slope[1:]])
    speed=np.sum(rms*chord,axis=2).min(axis=0)
    low=speed*speed/np.maximum(1.e-12,np.maximum(mag(acc0),mag(acc1)))
    i=int(low.argmin())
    return float(low[i]),float(t[i]),float(speed.min())

class Wire:
    def __init__(self,name,runs,h):
        self.name=name;self.runs=runs
        self.diam=runs[0].diam
        assert all(r.diam==self.diam for r in runs)
        self.tint=rgb(runs[0].line)
        pts=[];plus=[];minus=[];L=[];slices=[]
        cursor=0;self.h=h
        for r in runs:
            p,u,v,w,x=r.nodes(h)
            if pts:assert mag(p[0]-last)<1.e-6,(name,mag(p[0]-last))
            pts.append(p[:-1]);last=p[-1]
            plus.append(u);minus.append(v);L.append(w)
            slices.append((cursor,cursor+len(w),x));cursor+=len(w)
        self.slices=slices
        q=np.vstack([*pts,last])
        u=np.vstack(plus);v=np.vstack(minus)
        r=unit(u[1:]+v[:-1])
        d=np.vstack((u[0],r,v[-1]))
        self.tilt=float(np.degrees(2.*np.arcsin(mag(u[1:]-v[:-1]).max()/2.)))
        self.cs=CubicHermiteSpline(np.cumsum(np.r_[0.,np.concatenate(L)]),q,d)
        self.end=self.cs.x[-1]
        self.radius,self.critical,self.minspeed=limits(self.cs)
        self.closure=0.
        self.chords=[]
        for (a,b,x),run in zip(slices,runs,strict=True):
            t=self.cs.x[a:b+1]
            self.chords.append((run.span.tag,run.a,run.b,t[0],t[-1]))
            f=np.linspace(.025,.975,39)[None,:]
            q=x[:-1,None]+np.diff(x)[:,None]*f
            ref=run.xyz(q.ravel())
            # Closest-point iterations are only for the output fidelity report.
            z=(t[:-1,None]+np.diff(t)[:,None]*f).ravel()
            for _ in range(3):
                err=ref-self.cs(z);V=self.cs(z,1)
                z+=np.einsum('ij,ij->i',err,V)/np.einsum('ij,ij->i',V,V)
            self.closure=max(self.closure,float(mag(ref-self.cs(z)).max()))
        w,u=np.polynomial.legendre.leggauss(9)
        x=self.cs.x
        v=mag(self.cs(x[:-1,None]+np.diff(x)[:,None]*(w+1.)/2.,1))
        self.measured=float(np.diff(x)@(v@u)*.5)
    def pos(self,x,n=0):return self.cs(np.atleast_1d(x),n)
    def solid(self):
        sh,self.notes=make(self.cs,self.diam/2.)
        self.volume=self.measured*pi*(self.diam*.5)**2
        self.cad=adaptive_volume(sh)
        self.error=abs(self.cad/self.volume-1.)
        self.valid=valid(sh)
        return sh
H=5.
def make_all():
    g=spans();links=seams(g)
    assert len(links)==82 and max(r[-1]for r in links)<1.e-6
    wires={name:Wire(name,leg,H)for name,leg in legs(g).items()}
    return g,links,wires
def cut(name):
    return '48-'+str((int(name[-2:])+1)//2)if name.startswith('AX-')else name
def main():
    g,links,wires=make_all()
    TM.mkdir(exist_ok=True,parents=True)
    items=[];lens=[];arcs=[];checks=[];pieces=[];refs=[]
    for name,c in wires.items():
        sh=c.solid()
        assert c.valid and c.error<1.e-5 and abs(c.cad/c.notes['exact_volume_mm3']-1.)<3.e-6
        assert c.closure<.0004 and c.radius>requirement(c.runs[0].line)+1.
        assert c.minspeed>.99 and abs(c.end-c.measured)<.001 and c.tilt<.3
        items.append((name,sh,c.tint))
        low=c.radius
        start=c.cs(0.);end=c.cs(c.end)
        lens.append([name,cut(name),' '.join(t[0]for t in c.chords),c.diam,
           round(c.measured,5),round(low,5),round(c.closure,7),*start.round(5),*end.round(5)])
        for tag,a,b,x,y in c.chords:
            arcs.append([name,tag,round(a,5),round(b,5),round(x,5),round(y,5),round(y-x,5)])
        for i,(s,p,v)in enumerate(zip(c.cs.x,c.cs(c.cs.x),c.cs(c.cs.x,1))):
            pieces.append([name,i,round(s,9),*p.round(9),*v.round(11)])
        checks.append([name,len(c.cs.x),round(c.tilt,6),c.notes['radius_dev_mm'],c.notes['axial_dev_mm'],
            c.notes['normal_speed_min'],round(c.measured-c.end,7),round(c.volume,5),
            round(c.notes['exact_volume_mm3'],5),round(c.cad,5),round(c.error*1.e6,4)])
        print(name,len(c.cs.x),round(c.radius,5),c.notes,flush=True)
    for t,s in g.items():
        refs.append([t,s.rad*2,round(s.L,6),round(s.bend,6),round(s.residual,7),round(s.twist,5)])
    path=TM/'A350-Strands.step'
    row=export_step(items,path,adaptive=True)
    assert row[1:3]==[22,22] and len(arcs)==76
    raw=path.read_bytes()
    title=zipfile.ZipInfo(path.name,(2026,12,28,0,0,0))
    archive=D/(path.name+'.zip')
    with zipfile.ZipFile(archive,'w')as z:z.writestr(title,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=8)
    with zipfile.ZipFile(archive)as z:assert raw==z.read(path.name)
    save('StrandList','段名 下料号 组成 OD_mm 轨迹长_mm R下界_mm 中线采样差_mm 起X 起Y 起Z 末X 末Y 末Z',lens)
    save('StrandStations','段名 区段 中轴起_mm 中轴止_mm 线段起_mm 线段止_mm 该段长_mm',arcs)
    save('StrandNodes','段名 结点 Hermite弧参数_mm X Y Z dX dY dZ',pieces)
    save('StrandAxes','区段 OD_mm 包络弧长_mm 中线最小R_mm 分配残角_deg 分配长度_mm',refs)
    save('StrandSeams','线号 入口侧 出口侧 中线对接误差_mm',links)
    save('StrandStep','file instances solids CAD_mm3 STEP_mm3 status',[row])
    save('StrandSolids','段名 结点 最大匀顺前切向差_deg 截面径向偏差上界_mm 截面轴向偏差上界_mm 截面推进下界 弧长差_mm 圆管基准_mm3 扫掠积分_mm3 CAD_mm3 CAD对圆管误差_ppm',checks)
    record=dict(name=archive.name,sha256=hashlib.sha256(raw).hexdigest(),readback=row,pose_deg=carrying().tolist(),
        hermite_nodes=len(pieces),length_sections=len(arcs),seams=len(links),max_seam_mm=max(r[-1]for r in links),
        max_centre_sample_mm=max(r[6]for r in lens),max_section_radius_error_mm=max(r[3]for r in checks),
        max_section_axial_error_mm=max(r[4]for r in checks),max_ppm=max(r[-1]for r in checks),
        smallest_curve_R_bound_mm=min(r[5]for r in lens),
        scope='At the T1 +32 mm assembly pose only. Hide P1-P5 bundle envelopes before overlay. Analytic rolling centre, n=10 assembly slack setting. Clipped at tap projections. Includes no tee hardware or branch lead-outs. Lengths are inside the runs already issued; never add a new cut. No physical test.')
    write(D/'Strands.json',record)
    print(record,flush=True)
if __name__=='__main__':main()
