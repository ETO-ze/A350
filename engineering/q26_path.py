"""Kinematics of the Q26 bench operation. No controller or machine I/O.
Lengths are millimetres. RFQ X=u, Y points toward the fingertips, Z=v.
A seated plate has Y=75.3 and -Y is up on the physical work table.
"""
import math
from functools import lru_cache
import numpy as np
from .q26 import (KITS, SIDES, RUN, LIFT, START, Z_SHELF, SEL, BASE_X, STAGE_Y,
                  bank, complete, fixture, STOCK, PIVOT, DEST)
from .geometry import (cyl,move,offset,rx,ry,rz,YP,I,props,bbox,sub)
from .q26_tail import LEADS,CAP,FORMER
from a350 import spec as s

SHIFT=24.
CAPRISE=25.
CLEAR=-115.
ORIGIN=s.DOCK_Z-s.HUB
GRIPPER='T1-M8-tail'
SLIDE=(0.,SEL,RUN)
PASS=('rest-1','rest-2','rest-3','rest-4')

def stages(k):
    x,y,_=s.DOCKS[k]
    # Pin shoulder must not be slid past the sensor after crossing it.
    w=SIDES[k]*BASE_X-x
    h=STAGE_Y-y
    return np.array([(0.,0.,0.),(0.,SEL,0.),SLIDE,(0.,SEL-LIFT,RUN),
                     (w,SEL-LIFT,h),(w,START-Z_SHELF,h)])

def w01(k):
    x,y,z=s.DOCKS[k]
    return offset(x,y,z-s.HUB)@rx(-90.)

def bench_frame(k):
    return np.linalg.inv(w01(k))@offset(x=SIDES[k]*BASE_X,y=STAGE_Y)

def chair(k):
    m=fixture()
    F=bench_frame(k)
    return {n:(i,F@i.T)for n,i in m.items.items()}

def category(k,n):
    if n in ('AT1','AT3','AT4'):return 'hose'
    if k=='T1' and n in LEADS+FORMER:return 'lead'
    if n in CAP:return 'cap' if n=='Q26G' else 'capbolt'
    if n=='T2-M8-tail':return 'fixed'
    if n in (k+'1.01',k+'1.02'):return 'low'
    if n.startswith(k+'-clamp'):return 'clamp'
    if n.startswith(k+'-bush'):return 'pilot'
    if n in (k+'-QC',k+'-M8'):return 'reference'
    if n in (k+'-D',k+'-5',k+'-3',k+'-4') or n.startswith(k+'-S.') or n==k+'-S':
        return 'fixed'
    if n.startswith((k+'-stand',k+'-nut',k+'-pin',k+'-eye',k+'-SEN')):return 'rack'
    return 'slide'

@lru_cache(None)
def base():
    return complete()

def scene(k):
    a,_=base()
    items=bank(a,k)
    forms={n:move(i.part.solid,f)for n,(i,f)in items.items()}
    fixed={n:b for n,b in forms.items()if category(k,n)in('reference','rack','fixed')}
    sliding={n:b for n,b in forms.items()if category(k,n)=='slide'}
    support={n:move(i.part.solid,f)for n,(i,f)in chair(k).items()}
    return forms,fixed,sliding,support

def parking(k):
    F=bench_frame(k)
    return {k+f'1.0{j}':F@offset(24.*sign,-18.,128.)
            for j,sign in enumerate((-1,1),1)}

def moved(k,mode):
    forms,fixed,sliding,support=scene(k)
    if mode=='seated':return forms
    if mode=='rest':return support
    if mode=='free':
        return {n:b for n,b in forms.items()if category(k,n)not in ('lead','hose','cap','capbolt')}
    if mode=='inspect':return fixed
    if mode=='parked':
        a,_=base()
        F=offset(*stages(k)[-1])
        return {**support,**{n:move(b,F)for n,b in sliding.items()},
                **{n:move(a.items[n].part.solid,T) for n,T in parking(k).items()}}
    raise ValueError(mode)
