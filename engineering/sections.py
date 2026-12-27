"""True planar sections for the machine shop set, in part coordinates."""
import numpy as np,sys
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.TopAbs import TopAbs_EDGE
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.TopoDS import TopoDS
from .projection import CACHE,discretize,read_step,sub,Path,json,gzip
from .part_data import catalog
from .paper import U,fmt,WT,T,BK,G,GR,R,B,LG,PB

def plane(p):
    # Coordinate, optional exact plane. Prefer seeing a hole in profile.
    k=p.code
    if k.startswith('E3'):return 1,float(p.note.split('高 ')[1].split('，')[0])
    if k=='K03':return 1,25.2
    if k=='A54':return 1,-2.5
    if k=='A62':return 0,0.
    if k in ('T12','V07','V08'):return 2,p.limits[:,2].mean()
    if k in ('K13','K14','K15','K16','K17','K18','K24','K26','E41','A35','B05','M03','K12','P02'):
        return 0,p.limits[:,0].mean()
    if k=='K21':return 0,p.limits[:,0].mean()
    if k=='A13':return 2,5.
    if k in ('W11','W12','P11','P14'):return 0,0.
    if k in ('R02','R03'):return 0,10.
    if k in ('D05','P03','W02','W03','K11','E21','E22','P12','P15','P16','K01','K02'):
        return 2,p.limits[:,2].mean()
    if k in ('T11','T21'):return 1,-10.
    if k in ('E11','E12'):return 0,p.limits[:,0].mean()
    if k in ('A12','A22','A33','A34','A51','B04','K19','T22','V06','D02','W21','W22','R04') or k.startswith('G-'):
        return 1,0. if k!='K19'else p.limits[:,1].mean()
    if k in ('E42','E43','E44','E45'):return 0,0.
    if p.bores:
        h=p.bores[0]
        i=0 if h.face[-1]=='Y'or(h.face[-1]=='Z'and p.size[1]>p.size[0])else 1
        return i,h.position[i]
    return 1,p.limits[:,1].mean()
def section(s,i,u):
    n=np.eye(3)[i]
    pl=gp_Pln(gp_Pnt(*(n*u)),gp_Dir(*n))
    idx=[j for j in range(3)if j!=i]
    sec=BRepAlgoAPI_Section(s,pl,False);sec.Build()
    if not sec.IsDone():raise ValueError('section')
    arr=[]
    for e in sub(sec.Shape(),TopAbs_EDGE):
        c=BRepAdaptor_Curve(TopoDS.Edge_s(e))
        pts=discretize(c,.0009,idx)
        if np.max(np.ptp(pts,axis=0))>.00001:arr.append(pts)
    loops=[]
    while arr:
        out=arr.pop()
        while np.linalg.norm(out[0]-out[-1])>.0001:
            for j,pts in enumerate(arr):
                if np.linalg.norm(pts[0]-out[-1])<.0001:break
                if np.linalg.norm(pts[-1]-out[-1])<.0001:pts=pts[::-1];break
            else:raise ValueError('open slice')
            out=np.concatenate((out,pts[1:]))
            arr.pop(j)
        if len(out)>3:loops.append(out[:-1].tolist())
    if not loops:raise ValueError('empty')
    return loops
def generate(p):
    i,u=plane(p)
    dst=CACHE/f'cut-{p.code}-{p.key[:10]}-{i}-{u:g}.json.gz'
    if dst.is_file():
        with gzip.open(dst,'rt',encoding='utf8')as f:return json.load(f)
    s=read_step(p.file)
    for d in (0.,.001,-.001,.1,-.1):
        try:
            loops=section(s,i,u+d)
            break
        except ValueError:pass
    else:raise ValueError(p.code)
    obj=(i,u+d,loops)
    with gzip.open(dst,'wt',encoding='utf8')as f:json.dump(obj,f,separators=(',',':'))
    return obj
def draw(s,p,x,y,w,h):
    i,u,loops=generate(p)
    idx='XYZ'.replace('XYZ'[i],'')
    bb=np.vstack(loops)
    size=np.ptp(bb,axis=0);mid=bb.min(axis=0)+size/2
    sc=min((w-15)/size[0],(h-19)/size[1])
    s.rect(x,y,w,h,LG)
    s.text(x+3.2,y+6.4,'断面    /    '+'XYZ'[i]+' = '+fmt(u,4)+'     ·     '+idx[0]+' 横向   '+idx[1]+' 向上',9.5,T,'Bold',maxw=w-25)
    s.text(x+w-3,y+6.5,'NTS',9.4,G,'Mono','R')
    z=s.c.beginPath()
    for poly in loops:
        xy=(np.asarray(poly)-mid)*[sc,-sc]+[x+w/2,y+h/2+3.2]
        for j,(a,b)in enumerate(xy):
            (z.moveTo if j==0 else z.lineTo)(a*U,(s.H-b)*U)
        z.close()
    s.c.saveState()
    s.c.clipPath(z,stroke=0,fill=0,fillMode=0)
    s.rect(x,y,w,h,'F7EDDE')
    u=x-h
    while u<x+w:
        s.line(u,y+h,u+h,y,'B48B56',.16);u+=2.5
    s.c.restoreState()
    s.stroke(BK,.285)
    s.c.drawPath(z,stroke=1,fill=0,fillMode=0)
if __name__=='__main__':
    for p in catalog(sys.argv[1:]).values():
        if len(p.bores)<=8:
            i,u,polys=generate(p);print(p.code,i,u,len(polys),np.ptp(np.vstack(polys),axis=0).round(3),flush=True)
