"""R350 engineering fixture. Mechanical proof path only.

This offline variant has its own pick nest and a lower approach. It is
deliberately absent from the camera recipes and from the live transport.
"""
import numpy as np
from .job import Job,OPEN,HIGH,wrist
from . import flex,dress,spec as s
from .kinematics import rx

PICK=(-210.,280.,40.)
INBOARD=(-156.,208.,HIGH)
LOW=326.
ARM_RANGE=(39.,88.)
def shoulder(angle):
    """G1 coordinates. Shorten the lateral excursion near full extension."""
    if not ARM_RANGE[0]<=angle<=ARM_RANGE[1]:raise ValueError('R350 shoulder outside fixture range')
    m=rx(angle)[:3,:3]
    p=np.array([(0.,-117.,166.),(-80.,-117.,166.),(-101.,-57.,224.),
                m@[-74.,67.,3.]+[0.,0.,s.SHOULDER_Z],
                m@[11.,67.,0.]+[0.,0.,s.SHOULDER_Z],
                m@[11.,108.,0.]+[0.,0.,s.SHOULDER_Z]])
    def length(t):
        p[2,0]=-101.-t
        h,r,a,t=flex.trim(p,35.)
        return h.sum()+r@a-358.
    lo,hi=-24.,32.
    a,b=length(lo),length(hi)
    if a>0 or b<0:raise ValueError(('shoulder loop',angle))
    for _ in range(16):
        t=lo-(hi-lo)*a/(b-a)
        err=length(t)
        if abs(err)<.00001:break
        if err>0:hi,b=t,err
        else:lo,a=t,err
    if abs(err)>.00001:raise ValueError(('shoulder convergence',err))
    return p
def paths(q,F=None,*,only=None,n=10):
    a=flex.paths(q,F,only=only,n=n)
    if 'P2'in a:
        p=shoulder(q[1])
        a['P2'].p,a['P2'].bend=dress.round_path(p,35.,n)
    return a

class Reach(Job):
    def __init__(self):
        super().__init__(show_wrist=False,tools=('T1',))
    def pickup(self,k):
        if k!='T1':raise ValueError(k)
        self.pick[k]=PICK
        self.section='R350 外圈试验'
        p=wrist(k,PICK)
        low=np.array([*PICK[:2],LOW])
        self.move('R350_inboard',INBOARD,arc=True,speed=120.)
        self.move('R350_out',low,speed=60.)
        self.dwell('open',.36,bits=OPEN,jaw=3.)
        self.move('capture',p-[0,0,1],speed=20.)
        self.dwell('close',.42,bits=0,jaw=0.)
        self.move('take_up',p,speed=7.)
        self.held=k
        self.dwell('verify_grip',.2)
        self.move('test_lift',p+[0,0,12],speed=15.)
        self.move('R350_lift',low,speed=15.)
        self.move('R350_in',INBOARD,speed=52.)
