"""45-degree paths. Verify clearances on both layers and each pin before CAD export."""
import math
from collections import defaultdict
from itertools import combinations
import shapely as sh
from shapely.geometry import LineString,Point,box
from board import *
T,B=1,2
tracks=[];vias=[];marks=[];regions=[]
def grid(p):return tuple(round(float(v),5)for v in p)
def xy(p):return pads[p][:2] if isinstance(p,str)else grid(p)
def by(p,x=0.,y=0.):
    a,b=xy(p)
    return grid((a+x,b+y))
def via(n,p,size=.65,hole=.30):
    pos=xy(p)
    for net,pt,*_ in vias:
        if pos==pt:
            if net!=n:raise ValueError((p,n))
            return pos
    vias.append((n,pos,size,hole))
    return pos
def rt(*path,w=.28,l=T,n=None,end=False):
    ns=set(pads[k][-1]for k in path if isinstance(k,str))
    if n:ns.add(n)
    if len(ns)!=1 or 'NC'in ns:raise ValueError((ns,path))
    n=ns.pop()
    pts=[]
    for p in path:
        q=xy(p)
        if pts:
            x,y=pts[-1];u,v=q
            if (x,y)==q:continue
            dx=round(u-x,6);dy=round(v-y,6)
            d=min(abs(dx),abs(dy))
            if d>0 and abs(dx)!=abs(dy):
                a=math.copysign(d,dx);b=math.copysign(d,dy)
                pts.append(grid((u-a,v-b) if end else (x+a,y+b)))
        pts.append(q)
    if len(pts)<2:raise ValueError(path)
    tracks.append((n,l,w,pts))
def shapes():
    for k,(x,y,w,h,d,n) in pads.items():
        # Bounding rectangle is conservative for round PTHs.
        yield (k,0 if d else T,n,box(x-w/2,y-h/2,x+w/2,y+h/2))
    for i,(n,p,size,hole) in enumerate(vias):
        yield ('via'+str(i),0,n,Point(p).buffer(size/2,32))
    for i,(n,l,w,pts) in enumerate(tracks):
        yield ('r'+str(i),l,n,LineString(pts).buffer(w/2,32))
    for i,(x,y) in enumerate(MOUNTS):
        yield ('H'+str(i+1),0,'NPTH',Point(x,y).buffer(3.15,32))
def audit(verbose=16,planes=True):
    a=list(shapes());c=sh.STRtree([v[-1]for v in a]);parent=list(range(len(a)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    conflicts=[];edge=[]
    for i,(k,l,n,s) in enumerate(a):
        if n!='NPTH' and not box(.45,.45,W-.45,H-.45).covers(s):edge.append(k)
        for j in c.query(s,predicate='dwithin',distance=.36):
            if j<=i:continue
            key,layer,net,other=a[j]
            if l and layer and l!=layer:continue
            g=s.distance(other)
            if n==net:
                if g<1e-6:parent[root(i)]=root(j)
                continue
            t=.20 if n!='NPTH' and net!='NPTH' else .13
            if g+1e-6<t:
                conflicts.append(f'{k}/{n}  {key}/{net}   {g:.3f}')
    floating=defaultdict(lambda:defaultdict(list))
    for i,(k,l,n,s) in enumerate(a):
        if n not in ('NPTH','NC'):floating[n][root(i)].append(k)
    opens={n:[v[:3]for v in sets.values()]for n,sets in floating.items() if len(sets)>1 and (not planes or n not in (G,Z))}
    issues=[]
    for (r,(x,y,a,b,z)),(s,(u,v,c,d,t)) in combinations(bodies.items(),2):
        g=math.hypot(max(0,abs(u-x)-(a+c)/2),max(0,abs(v-y)-(b+d)/2))
        if g<.39:issues.append((r,s,round(g,2)))
    angles=[]
    for i,(n,l,w,pts) in enumerate(tracks):
        for p,q,r in zip(pts,pts[1:],pts[2:]):
            a,b=(p[0]-q[0],p[1]-q[1]);c,d=r[0]-q[0],r[1]-q[1]
            if a*c+b*d>1.e-6:angles.append((i,n,p,q,r))
    print(len(tracks),'paths',len(vias),'vias',len(conflicts),'gaps',len(opens),'disconnected nets',len(issues),'body gaps',len(angles),'acute bends')
    for k in conflicts[:verbose]:print(k)
    if edge:print('edge',edge)
    for n,v in list(opens.items())[:min(verbose,12)]:print('OPEN',n,v[:4])
    for n in issues[:12]+angles[:6]:print('check',n)
    return conflicts,opens,issues,edge,angles
def as_board(d):
    for n,l,w,pts in tracks:
        d['pcb']['tracks'].append({'net':n,'layer':l,'width':mil(w),'points':[[mil(x),mil(H-y)] for x,y in pts]})
    for n,(x,y),diam,hole in vias:
        d['pcb']['vias'].append({'net':n,'at':[mil(x),mil(H-y)],'diameter':mil(diam),'drill':mil(hole)})
    return d
def preview(bbox=(0,0,W,H),scale=13,layer=0,labels=False,filename='view.png'):
    from PIL import Image,ImageDraw,ImageFont
    x0,y0,u,v=bbox
    im=Image.new('RGB',(round((u-x0)*scale),round((v-y0)*scale)),'#162128')
    def p(x,y):return round((x-x0)*scale),round((y-y0)*scale)
    def rect(x,y,w,h):return p(x-w/2,y-h/2)+p(x+w/2,y+h/2)
    dr=ImageDraw.Draw(im)
    try:f=ImageFont.truetype('arial.ttf',max(9,round(.76*scale)))
    except OSError:f=ImageFont.load_default()
    for x in range(0,100,5):
        for y in range(0,100,5):dr.point(p(x,y),'#899098')
    for r,(x,y,w,h,z) in bodies.items():
        dr.rectangle(rect(x,y,w,h),outline='#81807c',width=1)
    for x,y in MOUNTS:
        dr.ellipse(rect(x,y,6.4,6.4),outline='white');dr.ellipse(rect(x,y,3.2,3.2),outline='white')
    for ll in (2,1):
        for i,(n,l,w,pts) in enumerate(tracks):
            if l!=ll or layer and layer!=l:continue
            col={F:'#ff9940',Z:'#ca526d',G:'#70a098',V:'#5fe098'}.get(n,'#e3605e'if l==1 else '#409afa')
            dr.line([p(*a)for a in pts],col,round(w*scale),joint='curve')
            for a in pts:dr.ellipse(rect(*a,w,w),fill=col)
    for k,(x,y,w,h,d,n) in pads.items():
        col='#cca764' if not d else '#ceb073'
        if not layer or layer==1 or d:
            dr.rectangle(rect(x,y,w,h),fill=col)
            if d:dr.ellipse(rect(x,y,d,d),'#111f29')
            if labels:dr.text(p(x,y),n,'white',font=f,anchor='mm',stroke_width=1,stroke_fill='#282e33')
    for n,(x,y),sz,h in vias:
        dr.ellipse(rect(x,y,sz,sz),'#f6c783');dr.ellipse(rect(x,y,h,h),'black')
    for r,(x,y,w,h,z) in bodies.items():
        if not labels:dr.text(p(x,y),r,'#f0f2ef',font=f,anchor='mm',stroke_width=1,stroke_fill='#242b2e')
    im.save(WORK/filename)
