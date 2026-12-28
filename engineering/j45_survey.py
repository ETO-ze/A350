"""Create the empty J45 optical / CMM witness sheet and the point sensitivity matrix."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np

from a350.kinematics import frames
from .j45_model import D,SET,POSE,BASE,SIZE,DECK,FR
from .j45_statics import contact,torques

COLS=['id','mode','ref_X','ref_Y','ref_Z','ref_gap','meas_X','meas_Y','meas_Z','meas_gap']
SIDE=('C','A','B','D','E')


def q(x):
    return round(float(x),7)


def gap_targets(s):
    sign=s.hand
    edge_y=1 if s.axis!=2 else -1
    x=s.x
    y=s.y-s.dy
    vals=[]
    for k,a,b,z in [('X',sign*29.,0.,67.),('YL',-18.,16.*edge_y,67.),('YR',18.,16.*edge_y,67.)]:
        d=(BASE[0]+(SIZE[0]if sign>0 else 0.)-x-a)*sign if k=='X' else \
           (BASE[1]+(SIZE[1]if edge_y>0 else 0.)-y-b)*edge_y
        vals.append(dict(id=s.id+'.'+k,mode='GAP',ref=[q(x+a),q(y+b),z,q(d)],
                         edge=('+X'if sign>0 else'-X')if k=='X'else('+Y'if edge_y>0 else'-Y')))
    return vals


def witness(s,lip):
    base,N=contact(s,lip=lip)
    name='N2-X' if lip else s.id
    vec=FR[s.axis][:3,:3]
    u=vec[:,1]
    v=vec[:,2] if lip else vec[:,0]
    width=1. if lip else 1.8 if s.axis==2 else 2.5
    vals=[]
    for key,(i,j)in zip(SIDE,[(0.,0.),(-1.,-1.),(1.,-1.),(-1.,1.),(1.,1.)]):
        P=base+4.5*i*u+width*j*v
        vals.append(dict(id=name+'.'+key,mode='XYZ',ref=[*map(q,P),None],n=list(map(q,N))))
    return vals


def build():
    rows=[]
    summary={}
    for s in SET:
        p=gap_targets(s)
        rows+=p
        summary[s.id]=dict(post=s.column,tip=s.pad,after=s.stage,part=s.arm,length=s.leg,
                           x=s.x,y=s.y-s.dy,z=q(s.z),angle=s.angle,hand=s.hand,
                           rim_y=s.y,gap_x=p[0]['ref'][3],edge_x=p[0]['edge'],gap_y=p[1]['ref'][3],edge_y=p[1]['edge'])
    K=[]
    for n,s in enumerate(SET+[SET[0]]):
        lip=n==4
        rows+=witness(s,lip)
        P,N=contact(s,lip=lip)
        J=torques(s.axis,P,N)[:5]
        # Cross-check the analytical point Jacobian against the full
        # transform chain. Derivative is per radian.
        values=[]
        for a in range(5):
            E=[]
            for step in (-1.e-6,1.e-6):
                q2=list(POSE)
                q2[a]+=math.degrees(step)
                r=frames(q2)[s.axis]@np.linalg.inv(FR[s.axis])@np.r_[P,1.]
                E.append(float(r[:3]@N))
            values.append((E[1]-E[0])/2.e-6)
        assert max(abs(values-J))<1.e-6
        K.append(J.tolist())
    assert len(rows)==len({p['id']for p in rows})==37
    values=dict(revision='J45-F4.1',nominal_deg=POSE,rows=rows,summary=summary,
                matrix_mm_per_rad=np.round(K,10).tolist(),
                limits_mm=dict(gap=.10,skew=.10,tangent=.25,normal=.10,range=.06))
    data=(json.dumps(values,indent=2,ensure_ascii=False)+'\n').encode('utf8')
    file=D/'Survey.json'
    file.write_bytes(data)
    buf=io.StringIO()
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(COLS)
    for row in rows:
        writer.writerow([row['id'],row['mode'],*row['ref'],'','','',''])
    template=D/'Blank.csv'
    if template.is_file() and template.read_text(encoding='utf-8-sig')!=buf.getvalue():
        raise ValueError('Save any actual readings separately before regenerating Blank.csv')
    template.write_text(buf.getvalue(),encoding='utf-8-sig',newline='\n')
    print(len(rows),hashlib.sha256(data).hexdigest(),np.linalg.cond(K))
    print('small angle in deg per +0.1 mm at centres')
    print(np.round(np.degrees(np.linalg.inv(K)*.1),4))


if __name__=='__main__':
    build()
