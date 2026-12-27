"""A350 / geometric study. Millimetres, kilograms, degrees. Not robot commands."""
from math import sin,cos,atan2,acos,degrees,radians,hypot,sqrt
from pathlib import Path
import json,sys,csv,itertools,math
from collections import Counter
import numpy as np
OUT=Path(__file__).resolve().parent.parent
L1,L2,H,T=210,190,170,180
poses=[('取件','电路板托片',-56,217,25,'pinch'),('周转','抬升避障',0,260,110,'pinch'),('放件','左侧成品盘',-208,145,40,'pinch'),('换爪','夹爪对接位',-250,-55,40,'pinch'),('换吸头','吸具对接位',250,-55,40,'vac'),('吸取','平面小件',55,239,24,'vac'),('分拣','右侧分类盘',208,145,42,'vac'),('拍照','退出相机视野',165,-95,110,'vac'),('边界','350 mm 外沿',0,350,110,'pinch')]
def ik(x,y,z):
 r=hypot(x,y); dz=z+T-H; d=hypot(r,dz)
 if not abs(L1-L2)<d<L1+L2:raise ValueError((x,y,z,d))
 a=atan2(x,y); b=atan2(dz,r)+acos((L1**2+d*d-L2**2)/(2*L1*d))
 c=-acos((d*d-L1**2-L2**2)/(2*L1*L2)); p=-math.pi/2-b-c
 return (a,b,c,0,p,-a)
def vec(a,b):return np.array([sin(a)*cos(b),cos(a)*cos(b),sin(b)])
def points(x,y,z):
 a,b,c,_,p,_=ik(x,y,z)
 s=np.array([0.,0.,H]);e=s+L1*vec(a,b);w=e+L2*vec(a,b+c);t=w+T*vec(a,b+c+p)
 return s,e,w,t
def check():
 zones=[('Feed',-110,110,165,295),('Left',-273,-143,80,210),('Right',143,273,80,210)]
 rows=[];joints=[];errors=[];ds=[]
 for name,x0,x1,y0,y1 in zones:
  for x,y,z in itertools.product(range(x0,x1+1,5),range(y0,y1+1,5),[15,40,110]):
   rows.append((name,x,y,z))
 for x in [-250,250]:
  for z in range(40,111,5):rows.append(('Dock',x,-55,z))
 for r in [260,350]:
  for a in range(-105,106,1):
   for z in [15,110]:rows.append(('Ring',r*sin(radians(a)),r*cos(radians(a)),z))
 for _,_,x,y,z,t in poses:rows.append(('Key',x,y,z))
 for n,x,y,z in rows:
  q=[degrees(v) for v in ik(x,y,z)]
  assert all(l<=a<=h for a,(l,h) in zip(q,[(-145,145),(-15,110),(-142,-10),(-110,110),(-115,115),(-170,170)])),(q,x,y,z)
  joints.append(q)
  errors.append(float(np.linalg.norm(points(x,y,z)[3]-[x,y,z])))
  ds.append(hypot(hypot(x,y),z+T-H))
 out=dict(samples=len(rows),counts=dict(Counter(a[0] for a in rows)),minDeg=np.min(joints,axis=0).round(3).tolist(),maxDeg=np.max(joints,axis=0).round(3).tolist(),maxShoulderWrist_mm=round(max(ds),4),fkResidual_mm=max(errors))
 assert max(errors)<1e-7
 (OUT/'geometry.json').write_text(json.dumps(out,indent=2),encoding='utf8')
 with (OUT/'poses.csv').open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f);w.writerow(['仅几何示意','工位','X_mm','Y_mm','TCP_Z_mm','工具','基座方位_deg','大臂仰角_deg','肘相对角_deg','前臂滚转_deg','腕俯仰_deg','工具滚转_deg','肩腕距_mm'])
  for label,t,x,y,z,k in poses:w.writerow([label,t,x,y,z,k]+[round(degrees(v),3)for v in ik(x,y,z)]+[round(hypot(hypot(x,y),z+T-H),3)])
 print(out)
 return out
# orthogonal local frames for both CAD and the offline viewer
X=np.array([1.,0,0]);Y=np.array([0.,1,0]);Z=np.array([0.,0,1]);O=np.zeros(3)
ink='203744';dark='132936';steel='667f8c';white='e5edee';blue='007e81';mint='21c2b0';gold='ed963c';red='f05444';pad='487988'
def v(a):return np.asarray(a,dtype=float)
def unit(a):return v(a)/np.linalg.norm(a)
def add(name,t,c,d,col,axis=Z,ex=X):
 zz=unit(axis); yy=unit(np.cross(zz,ex)); xx=unit(np.cross(yy,zz))
 assert np.isfinite(xx).all()
 g.append([name,t,col,*[v(a).round(7).tolist()for a in [c,d,xx,zz]]])
def box(n,c,d,col,axis=Z,ex=X):add(n,'b',c,d,col,axis,ex)
def cyl(n,c,r,h,col,ax=Z,ex=None):
 if ex is None:ex=Y if abs(unit(ax)@X)>.85 else X
 add(n,'c',c,[r,h],col,ax,ex)
def beam(n,a,b,w,h,col,ex=X):
 a,b=v(a),v(b);box(n,(a+b)/2,[w,h,np.linalg.norm(b-a)],col,b-a,ex)
def fixture():
 global g
 g=[]
 box('Bench',[0,150,-17],[800,600,34],'b9cbd1')
 box('Top',[0,150,-1],[798,598,2],'dbe5e8')
 for x in [-380,380]:
  for y in [-130,430]:cyl('Foot',[x,y,-44],14,20,ink)
 for x in [-368,-336,336,368]:
  box('Table rail',[x,150,.4],[4,570,.8],steel)
 for x in [-208,208]:
  box('Output pocket',[x,145,4],[144,144,8],ink)
  box('Tray liner',[x,145,8.5],[130,130,1],pad)
  for s in [-1,1]:
   box('Outer lip',[x+s*68.5,145,15],[7,144,14],steel)
   box('Inner lip',[x,145+s*68.5,15],[130,7,14],steel)
  box('Bin ID',[x,76.5,22.6],[58,6,1.2],mint if x<0 else gold)
 box('Vision nest',[0,230,5],[244,154,10],ink)
 box('ESD liner',[0,230,10.5],[220,130,1],'5a8188')
 for x in [-120,120]:
  for y in [130,330]:
   box('Fiducial white pad',[x,y,1],[28,28,2],'ffffff')
   box('Registration mark placeholder',[x,y,2.3],[21,21,.6],dark)
   box('Registration mark centre',[x,y,2.7],[10,10,.2],'ffffff')
 box('PCB carrier',[-56,217,15],[47,82,8],'d5dfe3')
 box('Example PCB',[-56,217,20],[42,74,2],'037554')
 for i in range(5):box('SMD IC',[-60+i%2*11,194+10*i,23],[9,7,4],ink)
 for x in [-75,-37]:box('Edge grip tab',[x,217,26],[6,25,14],gold)
 for y in [207,239,271]:
  for x in [27,55,83]:box('Sample part',[x,y,17.5],[24,24,13],gold if y==239 else 'b3c7ce')
 for x in [-250,250]:
  box('Tool stand',[x,-55,6],[116,118,12],ink)
  for sign in [-1,1]:
   box('Dock strut',[x+sign*43,-55,54],[12,88,84],steel)
   box('Dock saddle',[x+sign*42,-55,99],[14,87,6],blue)
   box('Release cam schematic',[x+sign*43,-86,106],[12,19,8],gold)
  box('Tool key stripe',[x,-110,13],[74,4,2],gold if x<0 else mint)
 # the lens centre is 620 mm above the work plane; support behind the feed nest
 box('Camera mount',[0,424,9],[124,48,18],ink)
 box('Fixed upright',[0,424,372],[38,38,708],steel)
 box('Rail stripe',[0,404,370],[10,2,683],ink)
 box('Camera bridge',[0,317,736],[39,253,30],ink)
 box('Camera',[0,230,697],[63,60,48],white)
 cyl('Light bezel',[0,230,662],55,15,dark)
 cyl('Diffuser',[0,230,653],50,3,'fff3c8')
 cyl('C mount lens',[0,230,646],19,26,ink)
 cyl('Optics',[0,230,632],13,2,'0c5866')
 box('Logic S2 enclosure',[285,380,36],[154,112,72],ink)
 box('S2 cover',[285,380,74],[154,112,4],white)
 box('Status light',[233,344,77],[28,5,2],mint)
 for i in range(6):box('Vents',[296+i*8,380,76.5],[3,63,1],steel)
 box('Stop location',[-458,-108,30],[74,78,60],gold)
 cyl('E stop collar',[-458,-108,67],22,14,ink)
 cyl('E stop actuator',[-458,-108,82],26,16,red)
 box('Base plate',[0,0,6],[160,142,12],ink)
 for x in [-67,67]:
  for y in [-57,57]:cyl('Anchor',[x,y,14],5.5,4,steel)
 cyl('Base cross bearing',[0,0,29],64,34,dark)
 cyl('Base seal',[0,0,48],60,4,mint)
 cyl('J1 RS00',[0,0,75.5],28.5,51,ink)
 cyl('J1 support envelope',[0,0,80],53,58,steel)
 cyl('Shoulder pivot seat',[0,0,113],57,8,white)
 return g
def tool(t,tcp):
 # contact plane 70 mm above TCP. Dock support at z102.
 x,y,z=tcp
 cyl('Tool plate',tcp+Z*66,26,8,steel)
 box('Fork lugs',tcp+Z*64,[79,32,4],mint if t=='vac' else gold)
 if t=='pinch':
  box('Electric gripper',tcp+Z*47,[65,31,30],ink)
  for s in [-1,1]:
   box('Carriage',tcp+Z*30+X*s*27,[12,24,6],steel)
   box('Finger',tcp+Z*15+X*s*27,[6,18,30],white)
   box('Contact pad',tcp+Z*6+X*s*23,[2,16,12],dark)
 else:
  cyl('Vacuum manifold',tcp+Z*46,17,32,ink)
  box('Vacuum bar',tcp+Z*29,[21,44,10],steel)
  for sign in [-1,1]:
   cyl('Nozzle',tcp+Z*17+Y*sign*6,3,17,gold)
   cyl('Bellows',tcp+Z*5+Y*sign*6,4.5,10,mint)
def robot(row):
 global g
 g=[]
 name,lab,x,y,z,k=row
 s,e,w,t=points(x,y,z)
 a,b,c,_,q5,_=ik(x,y,z)
 u=np.array([cos(a),-sin(a),0.]);rad=vec(a,0);up=unit(e-s);fore=unit(w-e)
 def motor(n,ct,ax,r,length):
  cyl(n,ct,r,length,ink,ax)
  cyl(n+' ID',ct-ax*(length*.5-7),r+0.8,3,mint,ax)
  for sign in [-1,1]:
   cyl(n+' end ring',ct+ax*sign*(length*.5-.5),r*.89,2,steel,ax)
   cyl(n+' end face',ct+ax*sign*(length*.5+1.3),r*.66,1.6,dark,ax)
   cyl(n+' hub',ct+ax*sign*(length*.5+2.7),r*.30,2.5,steel,ax)
  p=unit(np.cross(ax,Y if abs(ax@Z)>.95 else Z));q=np.cross(ax,p)
  for i in range(6):
   phi=2*math.pi*i/6
   cyl(n+' fastener',ct-ax*(length/2+2.4)+r*.76*(math.cos(phi)*p+math.sin(phi)*q),min(r*.061,2.4),2,dark,ax)
 for f in [-1,1]:
  beam('Base clevis',s-53*Z+f*32*u,s+f*32*u,11,62,white,u)
  cyl('Shoulder boss',s+f*32*u,31,11,white,u)
 motor('J2 RS03',s-65*u,u,49,54)
 cyl('J2 support',s+40*u,22,7,steel,u)
 beam('Upper arm',s+up*4,e-up*6,46,52,white,u)
 for sign in [-1,1]:
  beam('Upper inset',s+up*39+sign*23.3*u,e-up*35+sign*23.3*u,1.4,24,blue,u)
  beam('Upper detail',s+up*48+sign*24.1*u,e-up*110+sign*24.1*u,.8,3,mint,u)
 cyl('Elbow bearing',e,35,54,steel,u)
 motor('J3 RS06',e+u*55,-u,44,49)
 # Three wrist axes are enveloped here, with J4 coaxial to the forearm.
 beam('Forearm neck',e+fore*4,w-fore*95,35,38,white,u)
 motor('J4 RS00',w-fore*75,fore,28.5,51)
 beam('J5 fork bridge',w-fore*49,w-fore*35,70,20,steel,u)
 for sign in [-1,1]:
  beam('Wrist fork',w-fore*46+sign*27*u,w+sign*27*u,9,33,white,u)
  cyl('J5 bearing',w+sign*27*u,19,9,white,u)
 cyl('Wrist spindle',w,17,48,steel,u)
 motor('J5 RS00',w-u*59,u,28.5,51)
 beam('J6 mount',w-15*Z,w-43*Z,33,30,white,u)
 motor('J6 RS05',w-66*Z,-Z,23,44)
 cyl('Quick coupler',w-99*Z,26,22,dark)
 cyl('Spring-lock status ring',w-103*Z,26.5,5,gold)
 tool(k,t)
 if k=='pinch':tool('vac',v([250,-55,40]))
 else:tool('pinch',v([-250,-55,40]))
 return dict(pieces=g,tcp=t.round(3).tolist(),joints=[p.round(4).tolist() for p in [O+Z*72,s,e,w-fore*75,w,w-66*Z]],q=[round(degrees(l),2)for l in ik(x,y,z)],title=name,desc=lab,t=k)
if __name__=='__main__':
 ck=check()
 desc=dict(fixed=fixture(),poses=[robot(r)for r in poses],check=ck)
 Path('scene.json').write_text(json.dumps(desc,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 print(len(desc['fixed']),len(desc['poses'][0]['pieces']))
