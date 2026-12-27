"""Registration and path constraints shared by the CLI, vision and tests."""
from dataclasses import dataclass
import math
from . import spec
from .job import Job

NAMES={1:("T1",),2:("T2",),3:("T1","T2")}
def mask(tags):
    t=set(tags)
    for k,v in NAMES.items():
        if t==set(v):return k
    raise ValueError("recipe needs T1, T2 or both")
def check(i,x,y,yaw,a,b):
    if not all(type(n)is int for n in [x,y,yaw,a,b]):raise ValueError("use integer microns and millidegrees")
    radius=750-(abs(yaw)*(873,721)[i]+999)//1000
    if abs(yaw)>800 or x*x+y*y>radius*radius:
        raise ValueError(f"T{i+1} rotated piece outside pocket allowance")
    if a*a+b*b>400**2:raise ValueError(f"T{i+1} taught drop outside fixture")
@dataclass(frozen=True,slots=True)
class Recipe:
    index:int
    values:tuple=(0,)*10
    def __post_init__(self):
        if type(self.index)is not int or self.index not in NAMES or len(self.values)!=10:raise ValueError("invalid recipe")
        for i in range(2):
            v=self.values[3*i:3*i+3]+self.values[6+2*i:8+2*i]
            check(i,*v)
            if not (self.index&(1<<i))and any(v):raise ValueError("unused offset")
    @property
    def tools(self):return NAMES[self.index]
    def job(self,*,controller_scale=None):
        timing=None
        if controller_scale is not None:
            from .transport import stage_book
            if type(controller_scale)is not int or not 2<=controller_scale<=8:raise ValueError("scale")
            book=stage_book()
            def timing(stage,code):
                r=book[self.index,stage-2]
                if r['action']!=code:raise ValueError("regenerate Recipe.csv")
                return int(r["ticks10ms"])*controller_scale
        pick,drop,yaw={},{},{}
        for i,k in enumerate(("T1","T2")):
            x,y,t=self.values[3*i:3*i+3];a,b=self.values[6+2*i:8+2*i]
            u,v,w=spec.PICK[k]
            pick[k]=(u+x/1000,v+y/1000,w);yaw[k]=t/1000
            u,v,w=spec.DROP[k]
            drop[k]=(u+a/1000,v+b/1000,w)
        return Job(pick,drop,yaw,show_wrist=False,tools=self.tools,motion_ticks=timing)
    @classmethod
    def from_poses(cls,poses,drops=None):
        values=[0]*10
        for tool,(x,y,yaw)in poses.items():
            i=("T1","T2").index(tool)
            u,v,_=spec.PICK[tool]
            values[3*i:3*i+3]=[round(z*1000)for z in [x-u,y-v,yaw]]
            if drops and tool in drops:
                u,v,_=spec.DROP[tool]
                values[6+2*i:8+2*i]=[round((z-z0)*1000)for z,z0 in zip(drops[tool],(u,v),strict=True)]
        return cls(mask(poses),tuple(values))
