"""Compare supplier STEP solids in their submitted frame. No best-fit alignment."""
from dataclasses import dataclass
import numpy as np
from .geometry import bbox,sub,valid,move,offset,box,cyl,tube,rx,op,BRepAlgoAPI_Common
from .projection import read_step
from .export import adaptive_volume
from .qc_request import NAMES,RF,GROUPS,read

EPS=.001
@dataclass
class Solid:
    name:str
    obj:object
    bound:np.ndarray
    vol:float
    @classmethod
    def body(cls,name,shape):
        return cls(name,shape,bbox(shape),adaptive_volume(shape))
    def lift(self,y):
        return Solid(self.name,move(self.obj,offset(y=y)),self.bound+[0.,y,0.],self.vol)if y else self
    def near(self,b):
        return bool(np.min(np.minimum(self.bound[1],b.bound[1])-np.maximum(self.bound[0],b.bound[0]))>1.e-5)
    def intersection(self,b):
        x=op(BRepAlgoAPI_Common,self.obj,b.obj)
        value=abs(adaptive_volume(x))
        if not np.isfinite(value):raise ValueError('non-finite common volume')
        return value

def reference():
    inventory=read(RF/'Index-C.csv')[1:]
    groups={}
    for key in GROUPS:
        rows=[r for r in inventory if r[0]==key]
        filename='Umbilical-C.step' if key=='Umbilical'else key+'.step'
        shape=read_step(RF/filename,one=False)
        objs=[]
        for (_,label,*x),sh in zip(rows,sub(shape),strict=True):
            v=Solid.body(key+'/'+label,sh)
            if np.max(abs(v.bound.flatten()-np.array(x[:6],float)))>.0001 or abs(v.vol/float(x[-1])-1)>.00001:
                raise ValueError('customer STEP/Index mismatch '+v.name)
            objs.append(v)
        groups[key]=objs
    if sum(map(len,groups.values()))!=156:raise ValueError('incorrect reference size')
    return groups

def load(sources,r):
    files={}
    for key in NAMES:
        try:
            shape=read_step(sources[key],one=False)
            bodies=[]
            for i,obj in enumerate(sub(shape),1):
                item=Solid.body(key+f'/{i:03d}',obj)
                if not valid(obj)or not np.isfinite(item.vol)or item.vol<=0 or not np.isfinite(item.bound).all():
                    raise ValueError('invalid solid')
                if np.any(abs(item.bound)>400.):
                    raise ValueError('out of range')
                bodies.append(item)
                r.fit.append([key,i,*item.bound.flatten().round(5),round(item.vol,6)])
            if not bodies:raise ValueError('no solids')
            r.received+=len(bodies)
            files[key]=bodies
        except Exception:
            r.add('STEP',key,'未得到有效的正体积实体，检查单位、位置、实体有效性与文件格式')
    return files

def registered(files,r):
    for key,rows in files.items():
        bb=np.array([x.bound for x in rows])
        low=bb[:,0].min(axis=0)
        high=bb[:,1].max(axis=0)
        # Generous orientation / scale prefilter. Detailed gauges and
        # actual interferences take precedence over these envelope checks.
        if key=='SIP':
            ok=abs(low[1]+3.)<1. and abs(high[1]-24.4)<1. and low[0]<-26 and high[0]>26
        elif key=='Master':
            ok=low[1]<25.2 and 39.<high[1]<56. and low[2]<-59.
        else:ok=36.<low[1]<40.9 and abs(high[1]-60.5)<1. and low[2]<-59.
        ok=ok and low[0]<-20. and high[0]>20. and high[2]>20.
        if not ok:r.add('FRAME',key,'尺寸、轴向范围或 M8 安装面与试排不同。保留原坐标重查')
        if sum(z.vol for z in rows)<8000:
            r.add('FRAME',key,'体积明显偏小，请确认整体已导出')
    return not any(row[0]in ('FRAME','STEP')for row in r.issues)

def expected(files,r):
    # These tiny probes ask whether specific feature volumes contain
    # material. They cannot inspect actual fit classes or blind-hole depth.
    def has(key,probe,tag,need):
        block=Solid.body(tag,probe)
        v=sum(x.intersection(block) for x in files[key] if x.near(block))
        r.probes.append([key,tag,round(v,5),need])
        if v<need:r.add('FEATURE',key+'/'+tag,'预期区域没有足够材料，确认定位销、对接面和电气模块')
    for u,tag in [(-26.,'round'),(26.,'relieved')]:
        p=move(cyl(.7,0.,1.8),offset(u,-2.2,0.)@rx(-90.))
        has('SIP',p,tag,1.5)
    for key,y in [('Master',31.3),('Tool1',48.5),('Tool2',48.5)]:
        has(key,box(-14.,14.,y-6.,y+6.,-62.,-40.),'M8',20.)
    for key,y in [('SIP',0.),('Tool1',60.5),('Tool2',60.5)]:
        v=0. if key=='SIP'else -.1
        has(key,box(-24.,24.,y+v,y+v+.1,-24.,24.),'mount',10.)
    has('Master',box(-24.,24.,39.8,39.9,-22.,22.),'joint',5.)

def pairs(r,tag,aa,bb):
    r.pairs+=len(aa)*len(bb)
    for x in aa:
        for y in bb:
            if not x.near(y):continue
            r.narrow+=1
            v=x.intersection(y)
            if v>EPS:
                r.overlaps.append([tag,x.name,y.name,round(v,6)])

def nose_sweep():
    # The pilot is modelled flush at the paddle. The OD25/ID19 nose can
    # move another 14.80 - 14.72 toward the tool cup before the shoulder
    # seats. Inspect the entire annulus, not only the ring at the end.
    annulus=tube(12.495,9.5,0.,2.28)
    return Solid.body('M03/nose-2.28',move(annulus,offset(y=60.5)@rx(90.)))

def fit(files,g,r):
    sip,master=files['SIP'],files['Master']
    robot=g['Robot']+g['Fitting']+g['Umbilical']
    # NoGo concerns only the first body. M4 and M5 check the shank in
    # the free section. They do not intentionally probe into tapped holes.
    pairs(r,'SIP',sip,g['NoGo']+[v for v in g['Gauges']if '/M4-'in v.name])
    pairs(r,'arm',sip+master,robot)
    pairs(r,'assembly',sip,master)
    for n in '12':
        tag='Tool'+n
        tool=files[tag]
        side=g['T'+n]+g['Rack'+n]+(g['Tail1']if n=='1'else [])
        pairs(r,tag,tool,side+[v for v in g['Gauges']if '/M5-'in v.name])
        pairs(r,tag+'-float',tool,[nose_sweep()])
        for gap in (0.,.5,2.,5.,10.,16.):
            pose=tag+' +'+str(gap)
            shifted=[x.lift(gap)for x in tool]
            pairs(r,pose,robot,shifted)
            pairs(r,pose,sip+master,shifted+[x.lift(gap)for x in side])
    if r.overlaps:
        r.add('CONTACT','STEP','存在正体积交叠。逐对核对密封压缩、螺纹表达、活动件状态和硬干涉。')

def inspect(sources,r):
    files=load(sources,r)
    if len(files)!=len(NAMES)or not registered(files,r):return
    expected(files,r)
    g=reference()
    r.customer=sum(map(len,g.values()))
    fit(files,g,r)
