from step import *
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def rec(r):
 n,t,col,c,d,x,z=r
 x,y,z,c=map(np.array,(x,np.cross(z,x),z,c))
 if t=='b': b=(abs(x)*d[0]+abs(y)*d[1]+abs(z)*d[2])/2
 else:b=np.sqrt(np.maximum(0,1-z**2))*d[0]+abs(z)*d[1]/2
 return n,c,b,shape(r)
def collisions(arm,fixed):
 for name,c,b,s in arm:
  for n,v,q,t in fixed:
   if np.any(np.abs(v-c)>(q+b-.002)):continue
   r=BRepAlgoAPI_Common(s,t).Shape()
   pr=GProp_GProps()
   BRepGProp.VolumeProperties_s(r,pr)
   if abs(pr.Mass())>.05:yield(name,n,round(pr.Mass(),1))
a=json.loads(pathlib.Path('scene.json').read_text(encoding='utf8'))
fx=[rec(r)for r in a['fixed'] if not r[0].startswith(('Base','J1','Shoulder pivot'))]
for i,x in enumerate(a['poses']):
 dynam=[rec(r) for r in x['pieces']]
 z=list(collisions(dynam,fx))
 print(i,'station', z[:10])
 if z: raise ValueError('Static fixture overlap, pose '+str(i))

