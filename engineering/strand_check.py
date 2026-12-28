"""Read the issued STEP. Check the complete continuous P1-P5 core solids.

Filter cubic intervals by enclosing balls. For each retained pair use the
projected support of both Bernstein control hulls. The direction is a
heuristic only: every unit vector gives a conservative separation. Report no
more than CUT mm. Two butt stations represent the same CAN trunk on opposite
sides of Y12/Y21, respectively. There is no physical connector at these faces.
"""
from itertools import combinations
import hashlib,zipfile,json
import numpy as np
from scipy.spatial import cKDTree
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from .geometry import valid,sub
from .export import silent,adaptive_volume
from .strand_cad import make_all
from .strand_path import D,TM,mag,unit,save
from a350.vision import write
from .tube_surface import fields
CUT=.60
BUTT={('C01-B','C01-C'):'Y12',('C02-A','C02-B'):'Y21'}
V=np.array([(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)])
def check_step(wires):
    info=json.loads((D/'Strands.json').read_bytes())
    with zipfile.ZipFile(D/info['name'])as z:blob=z.read('A350-Strands.step')
    assert hashlib.sha256(blob).hexdigest()==info['sha256']
    TM.mkdir(exist_ok=True,parents=True)
    temp=TM/'readback.step';temp.write_bytes(blob)
    silent();r=STEPControl_Reader()
    assert r.ReadFile(str(temp))==IFSelect_RetDone
    r.TransferRoots()
    rows=[]
    for s,(name,c) in zip(sub(r.OneShape()),wires.items(),strict=True):
        assert valid(s)
        faces=[BRep_Tool.Surface_s(TopoDS.Face_s(face)) for face in sub(s,TopAbs_FACE)]
        assert len(faces)==3
        g,=[f for f in faces if hasattr(f,'NbVPoles')]
        assert (g.UDegree(),g.VDegree(),g.NbVKnots(),g.NbVPoles())==(3,2,5,8)and g.IsVPeriodic()
        t,C,E,F,err,skew,area,speed,rot=fields(c.cs,1)
        assert g.NbUKnots()==len(t) and g.NbUPoles()==len(C)
        assert [g.VMultiplicity(k)for k in range(1,6)]==[2]*5
        assert [g.UMultiplicity(k+1)for k in range(len(t))]==[4]+(len(t)-2)*[3]+[4]
        assert max(abs(g.UKnot(k+1)-u)for k,u in enumerate(t))<1.e-8
        poles=np.array([[g.Pole(k+1,j+1).Coord() for j in range(8)]for k in range(len(C))])
        weights=np.array([[g.Weight(k+1,j+1)for j in range(8)]for k in range(len(C))])
        assert np.max(abs(weights-1./mag(V)))<1.e-11
        # The periodic STEP representation drops only the duplicate last pole.
        rad=c.diam*.5
        expected=C[:,None,:]+rad*(V[None,:,0,None]*E[:,None,:]+V[None,:,1,None]*F[:,None,:])
        delta=mag(poles-expected).max()
        assert delta<2.e-8
        # With positive weights the propagated pole error is below delta.
        # Charge 1e-5 mm for pole, normalized weight and round-off effects.
        c.outer=rad*(1.+err)+1e-5
        A=adaptive_volume(s)
        ppm=1e6*abs(A/(np.pi*rad*rad*area)-1.)
        assert ppm<3.
        c.rings=poles;c.skin=g
        rows.append([name,len(t),len(C)*8,round(delta,11),round(A,6),round(ppm,7),round(c.outer,8)])
    assert len(rows)==22
    return rows

def butt(first,last):
    a,b=first.cs,last.cs
    gap=mag(a(first.end)-b(0.))
    angle=mag(a(first.end,1)-b(0.,1))
    assert gap<1e-7 and angle<1e-6
    t=unit(a(first.end,1)+b(0.,1));p=(a(first.end)+b(0.))*.5
    # The near caps coincide. Check every surface control point over at
    # least 12 mm each way against the common separating plane.
    i=3*(np.searchsorted(a.x,first.end-12.)-1)
    j=3*np.searchsorted(b.x,12.)+1
    x=((first.rings[i:]-p)@t).max();y=((last.rings[:j]-p)@t).min()
    assert x<2.e-6 and y>-2.e-6,(x,y)
    return [round(float(v),11)for v in (gap,angle,x,y)]

class Pieces:
    def __init__(self,wire,step):
        self.wire=wire;cs=wire.cs
        t=np.concatenate([np.linspace(a,b,max(1,int(np.ceil((b-a)/step))),endpoint=False)
            for a,b in zip(cs.x,cs.x[1:])])
        t=np.r_[t,cs.x[-1]]
        p=cs(t);d=cs(t,1);h=np.diff(t)[:,None]
        self.lo=t[:-1];self.hi=t[1:]
        self.p=np.stack((p[:-1],p[:-1]+d[:-1]*h/3.,p[1:]-d[1:]*h/3.,p[1:]),axis=1)
        self.m=(p[:-1]+p[1:])*.5
        self.extent=mag(self.p-self.m[:,None,:]).max()+wire.outer
        self.tree=cKDTree(self.m)

def lower(P,Q):
    # Pick a normal using endpoints and, if stable, a line-line closest point.
    a=P[:,0];b=Q[:,0];u=P[:,-1]-a;v=Q[:,-1]-b;d=a-b
    dot=lambda x,y:np.einsum('ij,ij->i',x,y)
    clip=lambda x:np.clip(x,0.,1.)[:,None]
    h=dot(u,u);g=dot(v,v);uv=dot(u,v);i=dot(d,u);j=dot(d,v)
    det=h*g-uv**2
    s=clip((uv*j-g*i)/np.maximum(det,1.e-20))
    best=d+u*s-v*clip((j+uv*s[:,0])/g)
    for x in (d-v*clip(j/g),d+u-v*clip((j+uv)/g),d+u*clip(-i/h),d-v+u*clip((uv-i)/h)):
        best=np.where((dot(best,best)>dot(x,x))[:,None],x,best)
    assert mag(best).min()>1e-6
    n=unit(best)
    return (np.einsum('ijk,ik->ij',P,n).min(1)-np.einsum('ijk,ik->ij',Q,n).max(1))

def pair(A,B,tag=''):
    z=A.tree.sparse_distance_matrix(B.tree,A.extent+B.extent+CUT+1.e-7,output_type='ndarray')
    i,j=z['i'],z['j']
    if tag:
        # If an interval straddles the 12 mm boundary include it in both checks.
        keep=(A.lo[i]<=A.wire.end-12.)|(B.hi[j]>=12.)
        i,j=i[keep],j[keep]
    if not len(i):return [CUT,0,'','','','']
    g=lower(A.p[i],B.p[j])-A.wire.outer-B.wire.outer-1.e-7
    k=g.argmin();a,b=i[k],j[k]
    if g[k]>=CUT:return [CUT,len(i),'','','','']
    return [round(float(np.floor(g[k]*1.e6)*1.e-6),6),len(i),*np.round([A.lo[a],A.hi[a],B.lo[b],B.hi[b]],4)]

def main():
    _,_,wires=make_all()
    face=check_step(wires);print('readback',len(face),flush=True)
    save('StrandFaces','段名 长向节点 曲面控制点 最大极点差_mm STEP_mm3 STEP对扫掠积分差_ppm 核查外半径_mm',face)
    order=sorted(wires)
    pieces={k:Pieces(wires[k],.30)for k in order}
    joins=[];rows=[]
    for a,b in combinations(order,2):
        tag=BUTT.get((a,b),'')
        if tag:joins.append([tag,a,b,*butt(wires[a],wires[b])])
        rows.append([a,b,tag,*pair(pieces[a],pieces[b],tag)])
    assert len(rows)==231 and len(joins)==2
    item=min(rows,key=lambda r:r[3])
    print('closest',item,'candidates',sum(r[4]for r in rows),'joints',joins,flush=True)
    assert item[3]>.13
    save('StrandInterfaces','同路交接 入 出 中心差_mm 切向向量差 入侧正向极值_mm 出侧正向极值_mm',joins)
    save('StrandGaps','段1 段2 分接名 线距下界截至0.60mm 候选区间数 起1_mm 止1_mm 起2_mm 止2_mm',rows)
    write(D/'StrandCheck.json',dict(scope='The 22 continuous P1-P5 solids in the +32 mm reference pose only. Centreline control-hull projection, radius inflation and STEP pole checks. Lower bounds capped at 0.60 mm. At two adjacent cuts on the same route check the common plane for 12 mm each side and space elsewhere. No external or physical test.',
        solid_count=len(face),poles=sum(r[2]for r in face),max_pole_error_mm=float(max(r[3]for r in face)),
        atom_pairs=sum(r[4]for r in rows),pairs=len(rows),contact_planes=len(joins),
        lower_mm=round(float(item[3]),6),interval_mm=.30,nearest=item[:2]))
if __name__=='__main__':main()
