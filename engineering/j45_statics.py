"""Virtual-work screening for a passive, independently supported fit-up.

Point contacts, frictionless at patch centres. A free yaw, no brake torque,
zero external reactions in the solve. Sensitivity estimates are advisory,
not ratings or release criteria. Units N, mm, kg.
"""
from itertools import product
import json

import numpy as np

from .export import writecsv
from .j45_model import D, GROUPS, SET, FR, DECK, POSE, job, located

AXES=np.asarray([-FR[1][:3,2],FR[2][:3,0],FR[3][:3,0],FR[4][:3,1],
                 FR[5][:3,0],FR[6][:3,1]])
PIVOTS=np.asarray([m[:3,3]for m in FR[1:]])
G=9.80665
VARIATION=.1
ZERO=np.zeros(3)


def torques(f,p,F):
    moment=np.einsum('ij,ij->i',np.cross(p-PIVOTS,F),AXES)
    moment[f:]=0.
    return moment


def contact(s,dx=0.,du=0.,lip=False):
    """Point force in the nominal plane, with optional CP offset."""
    if lip:
        return s.surface(4.,du,1.7+dx*.6),np.array([-1.,0.,0.])
    return s.surface(dx+(-.75 if s.axis==2 else 0.),du),s.normal


def gravity(stage):
    w=[]
    IDs=[]
    mass=0.
    for i in job(stage):
        f=int(i.group)
        if f<2:
            continue
        _,centre,_,kg=i.part.data
        mass+=kg
        pt=(located(i)@np.r_[centre,1.])[:3]
        w.append(torques(f,pt,np.array([0.,0.,-kg*G])))
        IDs.append(i.name)
    return np.array(w).T,mass,IDs


def statics(stage):
    active=[s for s in SET if GROUPS.index(s.stage)<=GROUPS.index(stage)]
    labels=[s.id for s in active]+['N2-X']
    g,mass,ids=gravity(stage)
    p=len(labels)
    # Each active contact supplies one column. J4 and J6 can be present
    # before a support exists beneath them. Report residual torque below.
    def matrix(adjust):
        columns=[]
        pts=[]
        for k,s in enumerate(active+[SET[0]]):
            P,N=contact(s,*adjust[k],lip=k==p-1)
            columns.append(torques(s.axis,P,N))
            pts.append((P,N))
        return np.array(columns).T,pts
    J,pts=matrix([(0.,0.)]*p)
    M=g.sum(axis=1)
    q=np.linalg.solve(J[:p],-M[:p])
    rem=M+J@q
    assert np.max(np.abs(rem[:p]))<1e-6 and min(q)>0.
    hw=VARIATION*np.sum(np.abs(np.linalg.solve(J[:p],-g[:p])),axis=1)
    lower=q-hw
    upper=q+hw
    small=lower.copy()
    large=upper.copy()
    corners=0
    suspect=np.zeros(p,dtype=int)
    for adj in product([(-1,-1),(-1,1),(1,-1),(1,1)],repeat=p):
        R,_=matrix(adj)
        coeff=np.linalg.solve(R[:p],-g[:p])
        mid=coeff.sum(axis=1)
        half=VARIATION*np.abs(coeff).sum(axis=1)
        small=np.minimum(small,mid-half)
        large=np.maximum(large,mid+half)
        suspect+=(mid-half)<0.
        corners+=1
    forces=[]
    moments={}
    for k,s in enumerate(active+[SET[0]]):
        P,N=pts[k]
        F=q[k]*N
        B=np.array([s.x,s.y-s.dy,DECK])
        moments[s.id]=moments.get(s.id,ZERO)+np.cross(P-B,-F)
        forces.append([stage,labels[k],*np.round(P,5),*np.round(N,7),
                       *np.round([q[k],lower[k],upper[k],small[k],large[k]],6),int(suspect[k]),corners])
    return dict(stage=stage,arm_count=len(ids),moving_kg=mass,labels=labels,
                gravity_Nmm=np.round(M,6).tolist(),centre_N=np.round(q,6).tolist(),
                residual_Nmm=np.round(rem,6).tolist(),
                applied_at_z54_Nmm={k:np.round(m,5).tolist()for k,m in moments.items()},
                min_test_N=np.round(small,6).tolist(),max_test_N=np.round(large,6).tolist(),
                cp_cases=corners),forces


def run():
    stages=[]
    table=[]
    rows=[]
    for i in GROUPS:
        data,lines=statics(i)
        stages.append(data)
        rows.append([i,data['arm_count'],round(data['moving_kg'],6),*data['gravity_Nmm'],*data['residual_Nmm']])
        table.extend(lines)
        print(i,data['centre_N'],data['min_test_N'],round(max(np.abs(data['residual_Nmm'])),5))
    writecsv(D/'Loads.csv',['stage','stand','X','Y','Z','nx','ny','nz','nom_N','mass_lo_N','mass_hi_N',
                             'cases_lo_N','cases_hi_N','cases_negative','cp_corners'],table)
    writecsv(D/'Torque.csv',['stage','pcs','group_2_plus_kg']+[q+str(n)+'_Nmm' for q in ('gravity_J','residual_J')for n in range(1,7)],rows)
    data=dict(pose=POSE,g=G,mass_fraction=VARIATION,cp_test='±1 mm X and U. Cheek ±1 U ±0.6 n. Corners only.',
              note='Screening only. External support required regardless of load signs.',stages=stages)
    (D/'Loads.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    run()
