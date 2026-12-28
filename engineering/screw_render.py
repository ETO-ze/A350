"""Rasterize the actual archived geometry. The per-pixel IDs locate individual screws."""
import ctypes as C
import hashlib,json,os,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from .screw_mesh import CACHE
from .screw_model import TMP,DR,ROOT,sha
HERE=Path(__file__).resolve().parent

def backend():
    src=HERE/'screw_paint.c'
    lib=TMP/('paint-'+sha(src)[:12]+('.dll'if os.name=='nt'else'.so'))
    if not lib.is_file():
        cmd=[os.environ['ZIG'],'cc']if os.environ.get('ZIG')else[os.environ.get('CC','cc')]
        subprocess.run([*cmd,'-std=c11','-shared','-O3','-g0','-Wall','-Wextra','-Werror','-fPIC',
                        str(src),'-o',str(lib),'-lm'],check=True,cwd=TMP)
    m=C.CDLL(str(lib))
    p=C.c_void_p;i=C.c_int
    m.draw.argtypes=[i,i,p,p,i,i,p,p,p];m.draw.restype=None
    m.shade.argtypes=[i,i,p,p,p,p,p];m.shade.restype=None
    return m

def unit(x):return np.array(x)/np.linalg.norm(x)
def camera(normal,tilt=0,pan=0,up=None):
    n=unit(normal)
    if up is None:up=[0,0,1]if abs(n[2])<.83 else[0,1,0]
    x=unit(np.cross(up,n))
    y=unit(np.cross(n,x))
    if tilt or pan:
        n=unit(n+tilt*y+pan*x)
        x=unit(np.cross(y,n));y=unit(np.cross(n,x))
    return np.array([x,-y,n])
def rgb(hex):return tuple(bytes.fromhex(hex.lstrip('#')))
def p3(arr):return arr.ctypes.data

class Cache:
    def __init__(self):
        with np.load(CACHE,allow_pickle=False)as d:
            assert d['step'].item()==json.loads((DR/'Readback.json').read_bytes())['step_sha256']
            self.names=d['names'].tolist()
            v=d['v'];f=d['f'];a=d['b1'];b=d['b2'];bb=d['bb']
        self.geo={n:(j+1,v[a[j]:a[j+1]],f[b[j]:b[j+1]])for j,n in enumerate(self.names)}
        self.box=dict(zip(self.names,bb))
        self.code=backend()
        self.LUT={}
    def body(self,key):return self.geo[key][0]
    def points(self,keys):return np.concatenate([self.geo[k][1]for k in keys])
    def render(self,w,h,colors,normal=None,Q=None,field=None,margin=.06,move=None):
        # field is a fixed two-component projected centre + width in millimetres.
        if Q is None:Q=camera(normal)
        assert np.max(abs(Q@Q.T-np.eye(3)))<1.e-6
        if field is None:
            pts=self.points(colors)@Q[:2].T
            u,v=pts.min(axis=0),pts.max(axis=0)
            center=(u+v)*.5
            scale=(1.-margin*2)*min(w/(v[0]-u[0]),h/(v[1]-u[1]))
        else:
            center,dx=field
            scale=w/dx
        self.Q=Q;self.s=scale
        self.offset=np.r_[np.array([.5*(w-1),.5*(h-1)])-center*scale,0.]
        depth=np.full((h,w),-1.e8,dtype='f')
        light=np.zeros((h,w),dtype='f')
        idmap=np.zeros((h,w),dtype='i')
        shades=np.zeros((len(self.geo)+1,3),dtype='uint8')
        for k,color in colors.items():
            j,v,f=self.geo[k]
            shades[j]=rgb(color)
            shift=(move or {}).get(k)
            x=np.ascontiguousarray(self.project(v if shift is None else v+shift),dtype='f')
            self.code.draw(w,h,p3(x),p3(f),len(f),j,p3(depth),p3(light),p3(idmap))
        final=np.empty((h,w,3),dtype='uint8')
        self.code.shade(w,h,p3(depth),p3(light),p3(idmap),p3(shades),p3(final))
        self.owner=idmap
        return Image.fromarray(final)
    def project(self,v):
        return (np.asarray(v)@(self.s*self.Q.T))+self.offset
    def coverage(self,keys):
        count=np.bincount(self.owner.ravel(),minlength=len(self.geo)+1)
        return {k:int(count[self.body(k)])for k in keys}

if __name__=='__main__':
    data=Cache()
    keys={k:'D2D8DC'for k in data.names if k.startswith('01/')and('_B01'in k or '_B02'in k or '_B03'in k)}
    keys.update({k:'C63745'for k in data.names if k.startswith('01/B01.')})
    im=data.render(1600,1100,keys,Q=camera([0,0,-1],.60,-.4))
    im.resize((960,660),Image.Resampling.LANCZOS).save(TMP/'sample.png')
    print(data.coverage(keys))
