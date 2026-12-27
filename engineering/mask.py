"""Vector CAM to independent board preview and UV maps for the Blender scene."""
from pathlib import Path
import sys,zipfile,tempfile
import numpy as np,cv2
from .geometry import *
from a350.spec import ROOT
from hardware.FIO.source.rs274 import gp,drills
def polygons(size,geoms,color=255):
    canvas=np.zeros((size,size),np.uint8)
    scale=(size-1)/99.
    def pts(ring):return np.rint(np.array(ring.coords)*scale).astype(np.int32)
    for obj in geoms:
        poly=[obj]if obj.geom_type=='Polygon' else list(obj.geoms)
        for g in poly:
            holes=list(g.interiors)
            if not holes:cv2.fillPoly(canvas,[pts(g.exterior)],color)
            else:cv2.fillPoly(canvas,[pts(g.exterior),*(pts(h)for h in holes)],color)
    return canvas
def surface(path,out,side='Top',density=32):
    back=side=='Bottom';file=lambda ext:next(path.glob('*.'+ext))
    d=99*density
    def bitmap(ext):return polygons(d,(s for k,s,*_ in gp(file(ext))))
    copper=bitmap('GBL'if back else 'GTL')
    openings=bitmap('GBS'if back else 'GTS')
    silk=bitmap('GBO'if back else 'GTO')
    slots={}
    pth=drills(path/'Drill_PTH_Through.DRL',slots)
    bare=drills(path/'Drill_NPTH_Through.DRL')
    bores=np.zeros_like(copper)
    for (x,y),a in [*bare.items(),*pth.items()]:
        h=(slots.get((x,y),a)-a)*.5
        if a<.45:continue
        def p(x,y):return int(round((d-1)*x/99)),int(round((d-1)*y/99))
        cv2.line(bores,p(x,y-h),p(x,y+h),255,max(1,round(a*density)))
    red='FIO'in out.name
    exposed=(copper>0)&(openings>0)
    paint=np.zeros((*copper.shape,3),np.uint8)
    paint[:]=[109,10,21] if red else [5,55,44]
    paint[copper>0]=[154,15,28] if red else [10,86,58]
    paint[exposed]=[235,196,112]
    paint[silk>0]=[239,238,221]
    paint[bores>0]=[15,19,20]
    z=np.uint8(.24*copper+.35*exposed*255+.4*silk)
    z[bores>0]=0
    out.mkdir(parents=True,exist_ok=True)
    label=out/(side+'.png')
    cv2.imwrite(str(label),paint[:,:,::-1])
    cv2.imwrite(str(out/(side+'-height.png')),z)
    metallic=exposed.astype('uint8')*235
    cv2.imwrite(str(out/(side+'-metal.png')),metallic)
    preview=cv2.resize(paint,(1386,1386),interpolation=cv2.INTER_AREA)
    if back:preview=preview[:,::-1]
    cv2.imwrite(str(out/(side+'-view.png')),preview[:,:,::-1])
def generate(board,archive=None):
    if not archive:archive=next((ROOT/'hardware'/board/'Fabrication').glob('*Gerber.zip'))
    dst=ROOT/'build'/'uv'/board
    with tempfile.TemporaryDirectory()as folder,zipfile.ZipFile(archive) as z:
        temp=Path(folder)
        for name in z.namelist():
            if name!=Path(name).name:raise ValueError(name)
            (temp/name).write_bytes(z.read(name))
        for s in ['Top','Bottom']:surface(temp,dst,s)
    print('UV',board,dst)
if __name__=='__main__':
    if len(sys.argv)>1:generate(*sys.argv[1:])
    else:
        for b in ('S2','FIO'):generate(b)
