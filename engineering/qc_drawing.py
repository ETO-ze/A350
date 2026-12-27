"""Project the actual customer hardware. Store disposable HLR caches under build/."""
from pathlib import Path
from .qc_request import ROOT,RF,DEST,sha
from .paper import *
from .stand_book import cross,dim,vdim,cell,leader,pointer
from .b99_book import Plan
import numpy as np
import json,math

def hlr_view(name,view,folder=None):
    from .projection import read_step,hlr
    path=(RF if folder is None else Path(folder))/(name+'.step')
    if folder is None and not path.is_file():path=DEST/'STEP'/(name+'.step')
    cache=ROOT/'build'/'q1-images'/f'{name}-{view}-{sha(path)[:15]}.json'
    if not cache.exists():
        o=hlr(read_step(path,False),view)
        cache.parent.mkdir(exist_ok=True,parents=True)
        cache.write_text(json.dumps(o,separators=(',',':')),encoding='utf8')
    return json.loads(cache.read_text(encoding='utf8'))
def vector(q,curves,x,y,s,color=BK,hidden=False,sw=.24):
    for k,c,w,d in [('h',L,.14,(1.5,.7)),('g',L,.14,()),('s',color,sw,())]:
        if k=='h'and not hidden:continue
        for loop in curves[k]:
            pts=[(x+t*s,y-v*s)for t,v in loop]
            q.lines(pts,c,w,dash=d)
def within(q,name,view,x,y,w,h,c=BK,**kw):
    cur=hlr_view(name,view,kw.pop("folder",None))
    (a,b),(u,v)=cur['bounds']
    s=min(w/(u-a),h/(v-b))
    ox=x+w*.5-(a+u)*.5*s
    oy=y+h*.5+(b+v)*.5*s
    vector(q,cur,ox,oy,s,c,**kw)
    return Plan(q,ox,oy,s)

def axis(q,x,y,U,VV,dx=14,dy=14,c=T):
    q.line(x,y,x+dx,y,c,.32)
    pointer(q,x+dx,y,1.,0.,c)
    q.text(x+dx+1.9,y+1.2,U,10,c,'Mono')
    q.line(x,y,x,y-dy,c,.32)
    pointer(q,x,y-dy,0.,-1.,c)
    q.text(x,y-dy-1.8,VV,10,c,'Mono','C')
    q.circle(x,y,1.03,WT,c,.29)
def ring(p,x,y,d,c=L):
    a=np.linspace(0.,np.pi*2.,181)
    p.q.lines([p(x+d*.5*math.cos(t),y+d*.5*math.sin(t))for t in a],c,.2,dash=(4.,1.,1.,1.))
def mark(p,x,y,k,dx=0.,dy=0.,c=R):
    X,Y=p(x,y)
    p.q.text(X+dx,Y+dy,k,10.2,c,'Mono','C')
def badge(q,x,y,w,title,fill=R,size=10.5):
    q.rect(x,y,w,7.5,fill,r=1)
    q.text(x+w*.5,y+5.08,title,size,WT,'Bold','C',w-2)
def polar(phi,r=25.):
    return (r*math.sin(math.radians(phi)),r*math.cos(math.radians(phi)))
if __name__=='__main__':
    for key in ['A62Q','Q61','Q62','Q63','Robot','T1','T2','Rack1','Rack2']:
        for d in (['I','T','F','R']if key in ('A62Q','Q61','Q62','Q63')else['I']):
            o=hlr_view(key,d)
            print(key,d,np.array(o['bounds']).flatten().round(1),flush=True)
