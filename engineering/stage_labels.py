"""Derive printable leader endpoints from the front-most STEP triangles."""
from .station_order import *
from .screw_render import backend,p3
from blender.stage_data import get,field
import numpy as np
import cv2 as cv

def render(backend,geo,v,w=1000,h=800):
    P,span,ctr=field(v,geo,False)
    depth=np.full((h,w),-1.e8,dtype='f')
    light=np.zeros((h,w),dtype='f')
    owner=np.zeros((h,w),dtype=np.int32)
    index=[''];tags={}
    for j,g in enumerate(v['groups'],1):
        for k in g['bodies']:
            pos,tri=geo[k]
            x=(pos+np.array(g['xyz'])-ctr)@P.T*np.array([w/span,-w/span,w/span])+[(w-1)/2,(h-1)/2,0]
            pts=np.ascontiguousarray(x,dtype='f')
            if not tri.flags.c_contiguous:tri=np.ascontiguousarray(tri)
            assert tri.dtype==np.int32
            backend.draw(w,h,p3(pts),p3(tri),len(tri),len(index),p3(depth),p3(light),p3(owner))
            tags[len(index)]=g['tag'];index.append(k)
    return owner,index,tags
# Prefer different portions of cables running side by side. Validate
# the desired surface against depth and alpha before accepting its point.
PICKS={37:{'AH':(175,310),'C01-A':(108,510),'C02':(123,600),'EM':(665,258)},
       42:{'V1':(259,151),'V2':(254,44),'V3':(341,396),'PS0':(643,195),
           'PS1':(582,172),'PS2':(676,239),'PS6A':(522,348),'PS6B':(553,580)},
       43:{'P03':(538,698),'T23':(593,486),'T21':(687,385)}}
def fit(owner,index,tags,alpha,page):
    h,w=owner.shape
    # A subpixel through-hole in a nut can fall between two ID samples.
    # Require interior coverage in the final antialiased render as well.
    assert alpha.shape==(h*2,w*2)
    solid=alpha.reshape(h,2,w,2).min(axis=(1,3))>=224
    out=[]
    for tag in dict.fromkeys(tags.values()):
        if not tag:continue
        group=[j for j,t in tags.items()if t==tag]
        visible=np.isin(owner,group)
        if not visible.any():
            out.append([tag,'',0.,0.,0.,0])
            continue
        # Avoid leader endpoints on a hidden seam between objects of a group.
        y,x=np.where(visible)
        side=-1 if x.mean()<w/2 else 1
        best=None
        for j in group:
            if tag=='端子' and '_PT15'not in index[j]:continue
            if tag in ('S2','FIO') and '-PCB'not in index[j]:continue
            if not np.any((owner==j)&solid):continue
            d=cv.distanceTransform(((owner==j)&solid).astype('uint8'),cv.DIST_L2,5)
            y,x=np.nonzero(d)
            merit=(d[y,x]/(d[y,x]+10.))+.255*side*x/w
            best_j=int(np.argmax(merit))
            cand=(merit[best_j],j,int(x[best_j]),int(y[best_j]))
            if best is None or best<cand:best=cand
        _,j,x,y=best
        rad=cv.distanceTransform(((owner==j)&solid).astype('uint8'),cv.DIST_L2,5)[y,x]
        if tag in PICKS.get(page,{}):
            x,y=PICKS[page][tag]
            assert owner[y,x]==j
            rad=cv.distanceTransform(((owner==j)&solid).astype('uint8'),cv.DIST_L2,5)[y,x]
            assert rad>=2.
        out.append([tag,index[j],round((x+.5)/w,7),round((y+.5)/h,7),round(float(rad),3),int(visible.sum())])
    return out
def main():
    render_lib=backend()
    doc,geo=get();rows=[]
    for v in doc['views']:
        if 35<=v['no']<=37:continue
        pg=v['no']if v['no']<=34 else v['no']-3
        idmap,index,tags=render(render_lib,geo,v)
        from PIL import Image
        with Image.open(TMP/'plates'/('%02d.png'%v['no']))as im:
            candidates=fit(idmap,index,tags,np.asarray(im.getchannel('A')),pg)
        for row in candidates:
            if row[-2]<3:print('small',v['no'],*row,flush=True)
            if row[-1]:rows.append([pg,*row])
        np.savez_compressed(TMP/('map%02d.npz'%pg),mask=idmap,index=index)
    print('labels',len(rows),'distinct',len(set((n,t)for n,t,*_ in rows)))
    write('Callouts','图页 标签 STEP 相对X 相对Y 半径像素 可见像素',rows)
if __name__=='__main__':main()
