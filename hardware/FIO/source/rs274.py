"""Reader for the metric 4.5 subset issued by the pinned native CAM writer. Rejects unknown operators."""
"""Read the native EasyEDA Pro Gerber subset. Refuse new or unsupported drawing operators."""
import math, re,sys
from pathlib import Path
import shapely as sh
from shapely.geometry import Point, LineString, box, Polygon, MultiPolygon
from shapely.ops import unary_union
from collections import Counter, defaultdict
def gp(path):
 lines=path.read_text(encoding='utf-8-sig').splitlines()
 assert '%FSLAX45Y45*%' in lines and '%MOMM*%' in lines
 aps={};ap=None;xy=None;tag='';pol=None
 for l in lines:
  line=l.strip()
  if not line or line in ['%FSLAX45Y45*%','%MOMM*%','G75*','M02*']:continue
  if line.startswith('G04 '):
   if line.endswith(' Start*'):tag=line[4:-7]
   continue
  if line.startswith('%AMRoundRect*'): continue
  if m:=re.fullmatch(r'%ADD(\d+)([A-Za-z]+),([\-0-9.X]+)\*%',line):
   a,k,d=m.groups();aps[int(a)]=(k,tuple(map(float,d.split('X'))));continue
  if m:=re.fullmatch(r'G54D(\d+)\*',line):
   ap=aps[int(m[1])];continue
  if line=='G36*':assert pol==None;pol=[];continue
  if line=='G37*':
   assert pol and math.dist(pol[0],pol[-1])<1e-4
   # The native generator emits one self-touching contour with zero-area cut lines for holes.
   geom=Polygon(pol).buffer(0)
   assert geom.is_valid and geom.area>1e-6
   yield 'reg',geom,tag,None,None,None
   pol=None;continue
  m=re.fullmatch(r'G0([123])X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*',line)
  assert m,(path,line)
  g,x,y,i,j,op=m.groups();p=(int(x)*1e-5,99-int(y)*1e-5)
  if op=='2':
   if pol is not None:assert not pol;pol.append(p)
   xy=p;continue
  if op=='3':
   kind,s=ap;X,Y=p
   if kind=='R':
    a,b=s;a/=2;b/=2
    geo=box(X-a,Y-b,X+a,Y+b)
   elif kind=='O':
    w,h=s
    if h>=w:geo=LineString([(X,Y-(h-w)/2),(X,Y+(h-w)/2)]).buffer(w/2,quad_segs=32)
    else:geo=LineString([(X-(w-h)/2,Y),(X+(w-h)/2,Y)]).buffer(h/2,quad_segs=32)
   elif kind=='C':
    geo=Point(p).buffer(s[0]/2,quad_segs=28)
   elif kind=='RoundRect':
    d,x1,y1,x2,y2=s
    geo=Polygon([(X+u,Y-v)for u,v in [(x1,y1),(x2,y2),(-x1,-y1),(-x2,-y2)]]).buffer(d/2,quad_segs=12)
   else:raise ValueError(ap)
   yield 'pad',geo,tag,p,ap,None
   xy=p;continue
  assert xy is not None
  pts=[xy,p]
  if g in ['2','3']:
   cx,cy=xy[0]+int(i)*1e-5,xy[1]-int(j)*1e-5
   theta=math.atan2(xy[1]-cy,xy[0]-cx);end=math.atan2(p[1]-cy,p[0]-cx)
   arc=-((theta-end)%(2*math.pi)) if g=='3'else (end-theta)%(2*math.pi)
   if math.dist(xy,p)<1e-6:arc=(-1 if g=='3' else 1)*2*math.pi
   r=math.hypot(xy[0]-cx,xy[1]-cy)
   assert abs(r-math.hypot(p[0]-cx,p[1]-cy))<.001
   segs=max(2,math.ceil(abs(arc)/.050))
   pts=[xy]+[(cx+r*math.cos(theta+arc*m/segs),cy+r*math.sin(theta+arc*m/segs))for m in range(1,segs)]+[p]
  if pol is not None:pol.extend(pts[1:])
  else:
   assert ap[0]=='C'
   geo=LineString(pts).buffer(ap[1][0]/2,quad_segs=12)
   yield 'line',geo,tag,xy,ap,pts
  xy=p
 assert pol is None
def drills(f,slots=None):
 bits={};b=None;hits={}
 for s in f.read_text(encoding='utf-8-sig').splitlines():
  if s.startswith(';') or s in ['M48','M30','G05','G90','%','METRIC,LZ,0000.00000','']:continue
  if m:=re.fullmatch(r'T(\d+)C([.0-9]+)',s):
   bits[m[1]]=float(m[2]);continue
  if m:=re.fullmatch(r'T(\d+)',s):
   if m[1]!='00':b=bits[m[1]]
   continue
  if m:=re.fullmatch(r'X([0-9.]+)Y([0-9.]+)G85X([0-9.]+)Y([0-9.]+)',s):
   x,y,X,Y=map(float,m.groups());assert x==X and b and y>Y,s
   p=(round(x,5),round(99-(y+Y)/2,5))
   assert p not in hits
   hits[p]=b
   if slots is not None:slots[p]=round(y-Y+b,5)
   continue
  m=re.fullmatch(r'X([0-9.]+)Y([0-9.]+)',s)
  assert m and b,s
  pos=(round(float(m[1]),5),round(99-float(m[2]),5))
  assert pos not in hits,pos
  hits[pos]=b
 return hits
