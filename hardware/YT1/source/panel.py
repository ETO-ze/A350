"""Read actual Gerber and drill geometry, then render board maps."""
from board import *
import rs274
from shapely.affinity import translate
# Shared FIO parser references its 99 mm upper edge. Shift both drawings and drills.
def face(p):return None if p is None else (p[0],p[1]+H-99.)
def gp(path):
    for a,b,c,p,t,ls in rs274.gp(path):
        yield a,translate(b,yoff=H-99.),c,face(p),t,[face(x)for x in ls] if ls else ls
def drills(path):
    return {(x,round(y+H-99.,5)):r for (x,y),r in rs274.drills(path).items()}
import shapely as sh
def paint(root,out,side,scale=72):
    import cv2,numpy as np
    back=side=='Bottom'
    h,w=round(H*scale),round(W*scale)
    def shape(ext):
        image=np.zeros((h,w),dtype='uint8')
        for kind,obj,*_ in gp(next(root.glob('*.'+ext))):
            for f in sh.get_parts(obj):
                pts=[np.rint(np.array(p.coords)*scale-.5).astype(np.int32)for p in [f.exterior,*f.interiors]]
                cv2.fillPoly(image,pts,255)
        return image
    copper=shape('GBL'if back else'GTL')
    opening=shape('GBS'if back else'GTS')
    silk=shape('GBO'if back else'GTO')
    bores=np.zeros_like(copper)
    for name in ['Drill_PTH_Through.DRL','Drill_NPTH_Through.DRL']:
        for (x,y),a in drills(root/name).items():
            cv2.circle(bores,(round(scale*x-.5),round(scale*y-.5)),round(a*scale/2),255,-1)
    exposed=(copper>0)&(opening>0)
    paint=np.zeros((h,w,3),np.uint8)
    paint[:]=[111,11,24]
    paint[copper>0]=[152,19,30]
    paint[exposed]=[238,193,98]
    paint[silk>0]=[252,247,231]
    paint[bores>0]=[19,22,24]
    out.mkdir(parents=True,exist_ok=True)
    def save(name,a):assert cv2.imwrite(str(out/(side+name+'.png')),a)
    save('',paint[:,:,::-1])
    save('-metal',np.where(exposed&(bores==0),240,0).astype('uint8'))
    save('-height',np.where(bores>0,0,50+.20*copper+.27*opening+.28*silk).astype('uint8'))
    thumb=cv2.resize(paint,(1632,1440),interpolation=cv2.INTER_AREA)
    save('-view',(thumb[:,::-1]if back else thumb)[:,:,::-1])
def render(root):
    for s in ('Top','Bottom'):paint(root,root.parent/'uv',s)
if __name__=='__main__':
    render(WORK/'tests'/sys.argv[1]/'cam')
