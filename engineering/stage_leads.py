"""Keep all labels outside the raster. Do not cross a leader or another target."""
from .station_order import *
from math import hypot
from PIL import Image
import numpy as np
X,Y,W,H=34.,38.,188.,150.4
def scene(pg):return pg if pg<=34 else pg+3
def close(a,b,c):
    u,v=b[0]-a[0],b[1]-a[1]
    t=max(0.,min(1.,(u*(c[0]-a[0])+v*(c[1]-a[1]))/(u*u+v*v)))
    return hypot(c[0]-a[0]-u*t,c[1]-a[1]-v*t)
def intersect(a,b,c,d):
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    return cross(a,b,c)*cross(a,b,d)<=0 and cross(c,d,a)*cross(c,d,b)<=0

def rowset(page,marks):
    # Split left/right lanes and minimize vertical distance at staggered ports.
    targets=[(X+float(r[3])*W,Y+float(r[4])*H)for r in marks]
    ports=[];rays=[]
    for side in (-1,1):
        ids=[i for i,p in enumerate(targets)if (p[0]<X+W/2)==(side<0)]
        if not ids:continue
        x=34.5 if side<0 else 221.5
        ids.sort(key=lambda i:(targets[i][1],abs(targets[i][0]-x)))
        def attempt(space,margin):
            options={}
            for i in ids:
                a,b=targets[i];maxrise=abs(a-x)*1.1+2.
                options[i]=[]
                for y in sorted(range(42,185),key=lambda t:(abs(b-t),t)):
                    if abs(b-y)>maxrise:continue
                    u=(x,y)
                    if any(close(u,(a,b),p)<margin for j,p in enumerate(targets)if j!=i):continue
                    options[i].append(y)
                if not options[i]:return
            # A few clustered screws can need the opposite label order.
            order=sorted(ids,key=lambda i:(len(options[i]),abs(targets[i][0]-x)))
            choices=[(0.,{})]
            for i in order:
                ref=targets[i];nexts=[]
                for score,used in choices:
                    n=0
                    for y in options[i]:
                        u=(x,y)
                        if any(abs(y-z)<space or intersect(u,ref,(x,z),targets[j])for j,z in used.items()):continue
                        d=abs(y-ref[1])
                        v=score+d+.08*d*d+16*d/abs(x-ref[0])
                        nexts.append((v,{**used,i:y}));n+=1
                        if n==10:break
                if not nexts:return
                choices=sorted(nexts,key=lambda x:x[0])[:160]
            return choices[0][1]
        for spacing,margin in [(11,3.1),(10,2.35),(9,1.75),(8.5,1.25)]:
            select=attempt(spacing,margin)
            if select:break
        assert select,(page,ids)
        for i in ids:
            y=select[i];pos=(x,y);aim=targets[i]
            assert not any(intersect(pos,aim,a,b)for a,b in rays)
            rays.append((pos,aim))
            ports.append([page,marks[i][1],marks[i][2],side,x,y,round(aim[0],5),round(aim[1],5),margin])
    assert len(ports)==len(marks)
    return ports
def check(page,marks):
    with np.load(TMP/f'map{page:02}.npz')as doc,Image.open(TMP/'plates'/f'{scene(page):02}.png')as im:
        mask=doc['mask'];names=doc['index'].tolist()
        assert im.size==(2000,1600)and mask.shape==(800,1000)
        for _,label,body,u,v,*_ in marks:
            x,y=int(float(u)*1000),int(float(v)*800)
            assert names[mask[y,x]]==body
            assert min(im.getpixel((2*x+i,2*y+j))[3]for i in (0,1)for j in (0,1))>=224,(page,label)
def main():
    rows=read(OUT/'Callouts.csv')
    table=[]
    for i in range(1,45):
        group=[r for r in rows if int(r[0])==i]
        check(i,group)
        table+=rowset(i,group)
    assert len(table)==len(rows) and len(table)>260
    write('Leaders','图页 标签 STEP 方向 引出X 引出Y 实体X 实体Y 避点_mm',table)
    print('leaders',len(table),'minimum margins',Counter(r[-1]for r in table))
if __name__=='__main__':main()
