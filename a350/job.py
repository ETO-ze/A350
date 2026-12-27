"""Timed, offline pick/change/return cycle. Not a real-time transport driver.

Each segment starts and ends at rest. Linear moves sample Cartesian position
before IK. Long transits rotate around the base, preserving a high wrist.
A task records expected states separately from requested valve outputs.
"""
from dataclasses import dataclass,asdict,replace
import csv,json,math
import numpy as np
from . import spec as s
from .kinematics import ik_vertical,frames,check_axes,vertical,offset,rz

DT=.01
UNLOCK,OPEN,VACUUM,LIGHT=1,2,4,8
TOOLS=("none","T1","T2")
EMPTY_SAFE=372.
HIGH=438.
ZONE=20.
# The vision fixture window is deliberately narrow: P1 only handles registered trays.
def smooth(u):return u**3*(10+u*(-15+6*u))
def polar(p):
    x,y,z=p
    return np.array((math.hypot(x,y),math.atan2(x,y),z))
def cart(v):
    r,a,z=v
    return np.array((r*math.sin(a),r*math.cos(a),z))
def wrist(k,pt):
    return np.array(pt,float)+[0,0,s.TCP[k]]
def at_z(p,z):return np.array([p[0],p[1],z],float)
def nearest(w):
    return min((math.dist(w,p),k) for k,p in s.DOCKS.items())

@dataclass(frozen=True,slots=True)
class Snapshot:
    tick:int
    q:tuple
    p:tuple
    yaw:float
    tool:str
    held:str
    placed:tuple
    jaw:float
    outputs:int
    action:str
    section:str
    phase:float=1.
    def group_frames(self,pick=s.PICK,drop=s.DROP,angle=None):
        F={str(i):x for i,x in enumerate(frames(self.q))}
        for k,v in s.DOCKS.items():
            F[k]=F["6"] if self.tool==k else vertical(v)
            if self.action=="seat_"+k and self.tool=="none":
                F[k][2,3]+=self.phase*s.LOCK_GAP
            if self.held==k:
                F["load"+k]=F["6"]@offset(y=s.TCP[k])@np.array(
                    [[1.,0.,0.,0.],[0.,0.,-1.,0.],[0.,1.,0.,0.],[0.,0.,0.,1.]])
            elif k in self.placed:F["load"+k]=offset(*drop[k])
            else:F["load"+k]=offset(*pick[k])@rz(-(angle or {}).get(k,0.))
        F["L"]=F["T1"]@offset(x=-self.jaw)
        F["R"]=F["T1"]@offset(x=self.jaw)
        return F

class Job:
    def __init__(self,pick=None,drop=None,yaw=None,*,show_wrist=True,tools=("T1","T2"),motion_ticks=None):
        self.motion_ticks=motion_ticks
        self.tools=tuple(tools)
        if self.tools not in (("T1",),("T2",),("T1","T2")):
            raise ValueError("select T1, T2 or T1 then T2")
        self.pick=dict(s.PICK if pick is None else pick)
        self.drop=dict(s.DROP if drop is None else drop)
        self.angles={"T1":0.,"T2":0.,**(yaw or {})}
        for k in s.PICK:
            if not (abs(self.angles[k])<=1.0 and
                math.dist(self.pick[k],s.PICK[k])<1.1 and
                math.dist(self.drop[k],s.DROP[k])<.55):
                raise ValueError("outside fixture window: "+k)
        self.w=np.asarray(s.PARK,float)
        self.yaw=0.
        self.tool=self.held="none"
        self.placed=[]
        self.outputs=0;self.jaw=0.
        self.frames=[];self.stages=[]
        self.section="待机与识别"
        self.log("park",1)
        self.dwell("expose",.50,bits=LIGHT)
        self.dwell("locate",.45,bits=0)
        if show_wrist:self.inspect()
        for k in self.tools:
            self.equip(k);self.pickup(k);self.deliver(k);self.stow(k)
        self.section="返回观察位"
        self.move("park_arc",at_z(s.PARK,EMPTY_SAFE),arc=True)
        self.move("park_home",s.PARK)
        self.dwell("complete",.8)
        self.verify()

    def log(self,action,f,q=None):
        q=tuple(float(x) for x in (ik_vertical(self.w,self.yaw) if q is None else check_axes(q)))
        self.frames.append(Snapshot(len(self.frames),q,tuple(map(float,self.w)),self.yaw,
            self.tool,self.held,tuple(self.placed),self.jaw,self.outputs,action,self.section,float(f)))

    def mark(self,code,start,kind):
        last=self.frames[-1]
        self.stages.append(dict(start=start,end=last.tick,action=code,section=self.section,kind=kind,
            tool=last.tool,held=last.held,outputs=last.outputs,seconds=round((last.tick-start)*DT,3)))

    def dwell(self,code,sec,bits=None,jaw=None):
        start=len(self.frames)-1
        if bits is not None:self.outputs=bits
        if (self.outputs&UNLOCK) and (self.held!="none" or nearest(self.w)[0]>ZONE):
            raise ValueError("unlock outside stand")
        if self.outputs&OPEN and self.tool!="T1":raise ValueError("gripper detached")
        if self.outputs&VACUUM and self.tool!="T2":raise ValueError("suction detached")
        first=self.jaw
        count=max(1,round(sec/DT))
        for i in range(1,count+1):
            f=smooth(i/count)
            if jaw is not None:self.jaw=first+(jaw-first)*f
            self.log(code,f)
        self.mark(code,start,"wait")

    def inspect(self):
        self.section="空腕姿态演示"
        q0=ik_vertical(self.w)
        # No attached tool, roll the bare coupler about J4 without moving the wrist centre.
        for a,b in ((0.,20.),(20.,-12.),(-12.,0.)):
            start=len(self.frames)-1
            for i in range(1,161):
                q=q0.copy();q[3]=a+(b-a)*smooth(i/160)
                self.log("inspect",i/160,q)
            self.mark("inspect",start,"joint")

    def move(self,code,dst,*,arc=False,speed=155.,yaw=None):
        dst=np.asarray(dst,float);src=self.w.copy()
        if not np.all(np.isfinite(dst)) or not 0<speed<=240:raise ValueError(code)
        if arc:
            if min(src[2],dst[2])<(EMPTY_SAFE if self.tool=="none" else HIGH)-.01:
                raise ValueError("low transit")
            p=polar(src);delta=polar(dst)-p
            def interp(k):return cart(p+delta*k)
        else:
            def interp(k):return src+(dst-src)*k
        initial=self.yaw;final=initial if yaw is None else yaw
        U=np.linspace(0.,1.,221)
        P=np.array([interp(smooth(t)) for t in U])
        Q=np.array([ik_vertical(x,initial+(final-initial)*smooth(t)) for t,x in zip(U,P)])
        def duration(X,v,a):
            vel=np.gradient(X,U,axis=0,edge_order=2)
            acc=np.gradient(vel,U,axis=0,edge_order=2)
            return max(float(np.max(np.abs(vel)/v)),math.sqrt(float(np.max(np.abs(acc)/a))))
        v=np.gradient(P,U,axis=0,edge_order=2)
        accel=np.gradient(v,U,axis=0,edge_order=2)
        t=max(.16,duration(Q,s.SPEED,s.ACCEL),np.linalg.norm(v,axis=1).max()/speed,
              math.sqrt(np.linalg.norm(accel,axis=1).max()/400.))
        start=len(self.frames)-1
        ticks=math.ceil(t*1.02/DT)
        if self.motion_ticks is not None:
            ticks=self.motion_ticks(len(self.stages),code)
            if type(ticks) is not int or ticks<1:raise ValueError("motion duration")
        for i in range(1,ticks+1):
            u=smooth(i/ticks)
            self.w=interp(u)
            self.yaw=float(initial+(final-initial)*u)
            self.log(code,u)
        self.mark(code,start,"arc" if arc else "linear")

    def up(self,h=HIGH,speed=155.):
        self.move("raise",at_z(self.w,h),speed=speed)

    def equip(self,k):
        self.section="接合 "+k
        d=s.DOCKS[k]
        if self.w[2]<EMPTY_SAFE-.1:self.up(EMPTY_SAFE)
        self.move("dock_arc",at_z(d,EMPTY_SAFE),arc=True,speed=220.)
        self.move("approach",at_z(d,s.DOCK_Z+16),speed=82.)
        self.dwell("unlock_empty",.45,bits=UNLOCK)
        self.move("insert",at_z(d,s.DOCK_Z+s.LOCK_GAP),speed=16.)
        self.dwell("seat_"+k,.55,bits=0)
        self.tool=k
        self.dwell("confirm_id",.25)
        self.move("proof_lift",at_z(d,s.DOCK_Z+16),speed=22.)
        self.dwell("confirm_clear",.16)
        self.up()

    def pickup(self,k):
        self.section="抓取托片" if k=="T1" else "吸取试片"
        p=wrist(k,self.pick[k])
        self.move("pick_arc",at_z(p,HIGH),arc=True,speed=205.,yaw=self.angles[k])
        self.move("pre_pick",p+[0,0,25],speed=135.)
        if k=="T1":
            self.dwell("open",.36,bits=OPEN,jaw=3.)
            self.move("capture",p-[0,0,1],speed=30.)
            self.dwell("close",.42,bits=0,jaw=0.)
            self.move("take_up",p,speed=7.)
        else:
            self.move("touch",p,speed=25.)
            self.dwell("vac_on",.60,bits=VACUUM)
        self.held=k
        self.dwell("verify_grip",.2)
        self.move("test_lift",p+[0,0,18],speed=30.)
        self.up(speed=120.)

    def deliver(self,k):
        self.section="放置托片" if k=="T1" else "放置试片"
        p=wrist(k,self.drop[k])
        self.move("place_arc",at_z(p,HIGH),arc=True,speed=158.,yaw=0.)
        self.move("pre_place",p+[0,0,20],speed=124.)
        self.move("place",p,speed=28.)
        self.placed.append(k)
        self.held="none"
        if k=="T1":
            self.move("unload",p-[0,0,1],speed=7.)
            self.dwell("release",.4,bits=OPEN,jaw=3.)
        else:
            self.dwell("vent",.48,bits=0)
        self.move("depart",p+[0,0,28],speed=54.)
        if k=="T1":self.dwell("close_empty",.34,bits=0,jaw=0.)
        self.up()

    def stow(self,k):
        self.section="归还 "+k
        if self.tool!=k or self.held!="none":raise ValueError("tool state")
        p=s.DOCKS[k]
        self.move("return_arc",at_z(p,HIGH),arc=True,speed=198.)
        self.move("over_stand",at_z(p,s.DOCK_Z+16),speed=100.)
        self.move("lower_stand",p,speed=14.)
        self.dwell("check_stand",.3,bits=0)
        self.dwell("uncouple",.48,bits=UNLOCK)
        self.tool="none"
        self.move("withdraw",at_z(p,s.DOCK_Z+16),speed=18.)
        self.dwell("reset_lock",.35,bits=0)
        self.up(EMPTY_SAFE)

    def verify(self):
        Q=np.array([i.q for i in self.frames])
        v=np.diff(Q,axis=0)/DT
        a=np.diff(v,axis=0)/DT
        self.vmax=np.max(abs(v),axis=0);self.amax=np.max(abs(a),axis=0)
        if np.any(self.vmax>s.SPEED) or np.any(self.amax>s.ACCEL):
            raise ValueError((self.vmax,self.amax))
        self.seconds=(len(self.frames)-1)*DT
        for i in self.frames:
            if i.held!="none" and i.held!=i.tool:raise ValueError("dropped load")
            if i.outputs&UNLOCK and (nearest(i.p)[0]>ZONE or i.held!="none"):
                raise ValueError("unlock")
            if i.action not in ("inspect",) and abs(i.q[3])>1e-7:raise ValueError("roll")
        last=self.frames[-1]
        if (last.placed,last.held,last.tool,last.outputs)!=(self.tools,"none","none",0):
            raise ValueError("unclean cycle")
    def write(self,folder):
        folder.mkdir(exist_ok=True,parents=True)
        (folder/"events.json").write_text(json.dumps(self.stages,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        with (folder/"cycle.csv").open("w",encoding="utf-8",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow("tick J1 J2 J3 J4 J5 J6 Xw Yw Zw tool carried settled jaw_mm DO action".split())
            for x in self.frames:
                w.writerow([x.tick,*[f"{v:.6f}" for v in (*x.q,*x.p)],x.tool,x.held,
                            "+".join(x.placed) or "-",round(x.jaw,5),x.outputs,x.action])
if __name__=="__main__":
    j=Job();j.write(s.ROOT/"simulation"/"data")
    print(len(j.frames),"samples",j.seconds,"s",len(j.stages),"segments")
    print("max velocity",j.vmax.round(3),"accel",j.amax.round(3))
