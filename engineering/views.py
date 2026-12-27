"""Dimensioned, labelled HLR views. Points are paper millimetres.

All hole centres are computed from the native STEP coordinate system. Number
leaders are placed into available space around each profile. No dimensions
are inferred from meshes.
"""
from .paper import *
from .part_data import Item,Bore
import numpy as np
import cv2
from collections import defaultdict
AX={'T':(0,1),'R':(1,2),'F':(0,2)}
SC=[(10,1),(8,1),(6,1),(5,1),(4,1),(3,1),(5,2),(2,1),(3,2),(5,4),(1,1),
    (4,5),(3,4),(2,3),(3,5),(1,2),(2,5),(1,3),(3,10),(1,4),(1,5),(1,6),
    (1,7),(1,8),(1,10),(1,12),(1,15),(1,20),(1,25),(1,30)]
HEAD={'T':'俯视    +Z    /    X · Y','F':'正面    −Y    /    X · Z','R':'右侧    +X    /    Y · Z','I':'轴测    /    方向参考'}
def measure(s,a,b,y,label,vertical=False):
    # for vertical dimensions, map local x into -y and local y into x
    def turn(t,z):return (z,-t)if vertical else(t,z)
    def ln(x,y,X,Y):s.line(*turn(x,y),*turn(X,Y),T,.145)
    span=b-a
    length=width(label,9.2,'Mono')+1.5
    mid=(a+b)/2
    if span>length+6.2:
        sign=1
        ln(a,y,mid-length/2,y);ln(mid+length/2,y,b,y)
        text_y=y+1.18
    else:
        sign=-1
        ln(a-4.0,y,b+4.0,y);text_y=y+3.8
    for v,f in [(a,sign),(b,-sign)]:
        ln(v,y-5.7,v,y+1.5)
        s.lines([turn(v,y),turn(v+2.5*f,y-.4),turn(v+2.5*f,y+.4)],'',close=True,fill=T)
    s.text(*turn(mid,text_y),label,9.2,BK,'Mono','C',rot=90 if vertical else 0)
def dimension(s,x0,y0,x1,y1,dims):
    measure(s,x0,x1,y1+6.7,fmt(dims[0],4))
    # local transform u=-y,v=x, dimension to the left. Flip witness extension.
    x=x0-7.7;size=9.2
    label=fmt(dims[1],4);h=width(label,size,'Mono')+1.5
    cy=(y0+y1)*.5
    if y1-y0>h+6.2:
        s.line(x,y0,x,cy-h/2,T,.145);s.line(x,cy+h/2,x,y1,T,.145)
        tx=x+1.2;sign=1
    else:
        s.line(x,y0-4,x,y1+4,T,.145)
        tx=x-1.55;sign=-1
    for y,k in ((y0,sign),(y1,-sign)):
        s.line(x-1.6,y,x0-.85,y,T,.145)
        s.lines([(x,y),(x-.4,y+k*2.5),(x+.4,y+k*2.5)],'',close=True,fill=T)
    s.text(tx,cy,label,size,BK,'Mono','C',rot=90)

def outline(s,polys,color,stroke,dash=()):
    if not polys:return
    path=s.c.beginPath()
    for points in polys:
        path.moveTo(points[0,0]*U,(s.H-points[0,1])*U)
        for x,y in points[1:]:path.lineTo(x*U,(s.H-y)*U)
    s.stroke(color,stroke)
    if dash:s.c.setDash([x*U for x in dash])
    s.c.drawPath(path,stroke=1,fill=0)
    if dash:s.c.setDash()

def leaders(s,bounds,p,view,xy,scale,curves,bores):
    x0,y0,x1,y1=bounds
    i,j=AX[view]
    pins=defaultdict(list)
    for h in bores:
        if h.view==view:
            pins[tuple(np.round(xy(h.position[[i,j]]),4))].append(h)
    if not pins:return
    density=4
    mask=np.zeros((int((y1-y0)*density)+3,int((x1-x0)*density)+3),np.uint8)
    offset=np.array([x0,y0])
    pixel=lambda a:np.rint((np.array(a)-offset)*density).astype(np.int32)
    for typ,col0 in [('h',2),('g',3),('s',9)]:
        cv2.polylines(mask,[pixel(a)for a in curves[typ]],False,col0,2)
    placed=[]
    for cx,cy in pins:
        cv2.circle(mask,pixel((cx,cy)),6,230,-1)
    # Narrow groups are placed first. Cost discourages occlusion and near tangency.
    def priority(pt):
        ds=[math.dist(pt,other)for other in pins if pt!=other]
        return min(ds)if ds else 0.
    placed=[]
    for (cx,cy) in sorted(pins,key=priority):
        hh=pins[cx,cy];title='/'.join('%02d'%h.id for h in hh)
        r=max(h.cb or h.d for h in hh)*scale/2
        labelw=max(5.45,width(title,8.,'Mono')+1.75)
        w=labelw*.5;h=2.44
        flag=B if all(a.face[0]=='+'for a in hh)else R if all(a.face[0]=='-'for a in hh)else P
        c=[]
        for distance in sorted(set([6.35,8.,10.,12.2,14.7,17.3,22.,26.,32.,r+4.6])):
            for angle in (-45,45,-135,135,-90,90,0,180,-22.5,22.5,-67.5,67.5,-112.5,112.5,-157.5,157.5):
                a=math.radians(angle)
                dx=math.cos(a);dy=math.sin(a)
                x=cx+dx*distance;y=cy+dy*distance
                if x-w-.55<x0 or x+w+.55>x1 or y-h-.55<y0 or y+h+.55>y1:continue
                lo,hi=pixel([(x-w-.48,y-h-.48),(x+w+.48,y+h+.48)])
                crop=mask[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
                if np.max(crop)>=210:continue
                if any(math.dist((x,y),pt)<(w+3)for pt in pins if pt!=(cx,cy)):continue
                pts=pixel([(cx+dx*t,cy+dy*t)for t in np.linspace(1.75,max(distance-w,2),9)])
                mid=mask[np.clip(pts[:,1],0,mask.shape[0]-1),np.clip(pts[:,0],0,mask.shape[1]-1)]
                penalty=distance+float(crop.sum())*.026+(1 if abs(angle)%90==0 else 0)+float(mid.sum())*.036
                c.append((penalty,x,y))
            if c and min(c)[0]<distance+1.5:break
        if not c:raise ValueError(('no label position',p.code,title,view,bounds))
        _,x,y=min(c)
        lo,hi=pixel([(x-w,y-h),(x+w,y+h)])
        cv2.line(mask,pixel((cx,cy)),pixel((x,y)),66,2)
        cv2.rectangle(mask,lo,hi,245,-1)
        placed.append((cx,cy,r,x,y,w,h,title,flag))
    for cx,cy,r,x,y,w,h,title,flag in placed:
        s.line(cx,cy,x,y,flag,.16)
        d=min(2.7,max(.8,r*.65))
        s.line(cx-d,cy,cx+d,cy,flag,.16);s.line(cx,cy-d,cx,cy+d,flag,.16)
        s.circle(cx,cy,.35,flag)
    for cx,cy,r,x,y,w,h,title,flag in placed:
        s.rect(x-w,y-h,w*2,2*h,WT,flag,.17,.84)
        s.text(x,y+1.,title,8.,flag,'Mono','C')
def view(s,p,k,rect,bores):
    x,y,w,h=rect
    raw=p.data['views'][k];lo,hi=np.array(raw['bounds'])
    size=hi-lo
    ia=k=='I'
    if ia:
        scale=min((w-14)/size[0],(h-18)/size[1]);shift=[x+w*.5,y+h*.5+3]
        scope='NTS'
        s.rect(x,y,w,h,'F4F6F6')
    else:
        fit=min((w-25)/size[0],(h-28.5)/size[1])
        a,b=next((a,b)for a,b in SC if a/b<=fit)
        scale=a/b;scope=f'{a}:{b}'
        shift=[x+w*.5+3.2,y+h*.5-.9]
        s.rect(x,y,w,h,WT,GR,.18)
    s.text(x+3.4,y+5.9,HEAD[k],9.3,T,'Bold',maxw=w-23)
    s.text(x+w-3.1,y+5.9,scope,9.5,G if ia else BK,'Mono','R')
    turn=lambda data:np.array(shift)+(np.asarray(data)-(lo+hi)/2)*np.array([scale,-scale])
    xx,Y=turn(lo);X,yy=turn(hi)
    curves={t:[turn(a)for a in raw[t]]for t in ('h','g','s')}
    outline(s,curves['h'],'8898A0',.145,(1.65,.85))
    outline(s,curves['g'],'7F8B90',.155)
    outline(s,curves['s'],R if ia else BK,.255 if ia else .31)
    if not ia:
        dimension(s,xx,yy,X,Y,size)
        leaders(s,(max(x+2,xx-5.7),y+7.3,x+w-1,Y+4.7),p,k,turn,scale,curves,bores)
    else:
        a=x+9;b=y+h-8
        for n,dx,dy,co in [('X',5.7,2.9,R),('Y',5.7,-2.9,V),('Z',0,-6.5,B)]:
            s.line(a,b,a+dx,b+dy,co,.35);s.text(a+dx*1.32,b+dy*1.32+.8,n,7.3,co,'Mono','C')
def arrange(p):
    a,b,c=p.size
    x=13;y=36;w=230;h=187;gap=3.6
    if a>1.87*max(b,c):
        return {'T':(x,y,w,101),'F':(x,y+105,93,h-105),'R':(x+97,y+105,66,h-105),'I':(x+167,y+105,63,h-105)}
    if c>1.9*max(a,b):
        return {'T':(x,y,91,91),'I':(x,y+95,91,h-95),'F':(108,y,66,h),'R':(178,y,65,h)}
    l=np.clip(w*a/(a+b),108,139)
    top=np.clip(h*b/(b+c),82,113)
    return {'T':(x,y,l,top),'F':(x,y+top+gap,l,h-top-gap),'I':(x+l+gap,y,w-l-gap,top),'R':(x+l+gap,y+top+gap,w-l-gap,h-top-gap)}
