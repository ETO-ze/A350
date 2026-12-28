"""Solve leader locations in millimetres and validate clearances on the A3 drawing."""
import json,math
import numpy as np
from PIL import Image
from .screw_scenes import DIR,Station,grouped

WIDTH=214.;HEIGHT=WIDTH*1104./1664.
LABEL=3.8
def length(v):return np.linalg.norm(v,axis=-1)
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def distance(x,p,q):
    v=q-p
    s=np.clip(np.sum((x-p)*v,axis=-1)/(v*v).sum(axis=-1),0.,1.)
    return length(x-(p+v*s[...,None]))
def hit(x,y,p,q):
    return (cross(y-x,p-x)*cross(y-x,q-x)<0)&(cross(q-p,x-p)*cross(q-p,y-p)<0)
def radius(b,info):
    af=b.first.af
    r=af/math.sqrt(3)if af==13 else {1.5:1.9,2:2.25,2.5:2.75,3:3.5,4:4.25,5:5.,6:6.5}[af]
    return WIDTH*r/info['width_mm']
def layout(b,info):
    size=np.array([WIDTH,HEIGHT])
    cloud=np.array(info['positions'])*size
    radius_mm=radius(b,info)
    nr=len(cloud);used={}
    a=np.arange(32)*np.pi/16
    ray=np.c_[np.cos(a),np.sin(a)]
    steps=radius_mm+np.array([11,14,17,20,24,29,36,46,58,74,90])
    choices=(ray[None,:,:]*steps[:,None,None]).reshape(-1,2)
    unit=choices/length(choices)[:,None]
    gap=np.where(np.eye(nr),1000.,length(cloud[:,None,:]-cloud[None,:,:]))
    with Image.open(DIR/(b.code+'P.png'))as im:
        back=np.asarray(im.convert('L').resize((428,284)))
    for i in np.argsort(gap.min(axis=1),kind='stable'):
        center=cloud[i];v=center+choices
        mask=np.all((v>=LABEL+.85)&(v<=size-LABEL-.85),axis=1)
        for j,x in enumerate(cloud):
            if j==i:continue
            mask&=(length(v-x)>radius_mm+LABEL+1.25)&(distance(x,center,v)>radius_mm+.6)
        for j,w in used.items():
            x=cloud[j]
            mask&=(length(v-w)>2*LABEL+1.8)&(distance(v,x,w)>LABEL+1.25)
            mask&=(distance(w,center,v)>LABEL+1.25)&(~hit(center,v,x,w))
        assert mask.any(),('label',b.code,i,radius_mm)
        p=v[mask]
        paper=back[(p[:,1]*2).astype(int),(p[:,0]*2).astype(int)]
        score=length(p-center)+.07*length(p-size/2)
        d=center-np.mean(cloud,axis=0)
        score-=4*(unit[mask]@d)/(length(d)+.01)
        score+=4*(paper<245)+2*(paper<120)
        score+=np.tile((np.arange(32)%4>0)*3.5,len(steps))[mask]
        if used:score+=np.maximum(0,18-np.min(length(p[:,None,:]-np.array(list(used.values()))),axis=1))*.25
        used[i]=p[np.argmin(score)]
    return np.array([used[i]for i in range(nr)]),cloud,radius_mm
def validate(labels,points,r):
    mind=999
    for i,(p,s) in enumerate(zip(points,labels)):
        for j,(q,t)in enumerate(zip(points,labels)):
            if i==j:continue
            assert length(s-t)>2*LABEL+1
            assert not hit(p,s,q,t)
            clear=min(distance(t,p,s)-LABEL,distance(q,p,s)-r,length(s-q)-LABEL-r)
            assert clear>.59,(i,j)
            mind=min(clear,mind)
    return mind
def main():
    st=Station().run()
    views=json.loads((DIR/'main.json').read_bytes())
    sets={};gaps=[]
    for b,v in zip(grouped(st),views,strict=True):
        assert v['bin']==b.code and min([*v['coverage'].values(),*v['exploded'].values()])>0
        l,p,r=layout(b,v)
        gaps.append(validate(l,p,r))
        sets[b.code]=dict(centres=p.tolist(),labels=l.tolist(),radius=r)
    (DIR/'leaders.json').write_text(json.dumps(sets),encoding='utf8')
    print('bins',len(sets),'worst spacing',min(gaps))
if __name__=='__main__':main()
