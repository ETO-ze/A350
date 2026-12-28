"""Fit centres from CMM surface points, with tip compensation already applied."""
import math
import numpy as np
from .datum import POINTS,LABELS,ROLES,need,numeric
SECTIONS=[('P',6,8.75,0.),('U',8,6.,2.5),('L',8,6.,9.)]
COUNTS=sum(section[1] for section in SECTIONS)
def names():
    return [k+str(i+1)for k,n,r,h in SECTIONS for i in range(n)]
def nominal(od=12.):
    for k,n,r,h in SECTIONS:
        radius=r if not h else od/2
        for i in range(n):
            a=2*math.pi*i/n
            yield k+str(i+1),np.array([radius*math.cos(a),radius*math.sin(a),-h])
def table():
    return [['工序与点号','测点','补偿后X_mm','补偿后Y_mm','补偿后Z_mm']]+[
            [role+'-'+label,k,'','','']for role in ('REF',*ROLES)for label in LABELS for k in names()]
def plane(P):
    ctr=P.mean(0)
    u,s,v=np.linalg.svd(P-ctr,full_matrices=False)
    need(s[1]>6.,'测点过于集中')
    need(s[2]<.010,'分层平面残差过大')
    return ctr,v
def coverage(P,center,basis):
    a,b=((P-center)@basis[:2].T).T
    ang=np.sort(np.arctan2(b,a))
    return np.max(np.diff(np.r_[ang,ang[0]+2*math.pi]))*180/math.pi
def section(P):
    ctr,base=plane(P)
    xy=(P-ctr)@base[:2].T
    x,y,c=np.linalg.lstsq(np.column_stack([2*xy,np.ones(len(P))]),(xy*xy).sum(1),rcond=None)[0]
    center=ctr+np.array([x,y])@base[:2]
    r=math.sqrt(c+x*x+y*y)
    dev=float(np.max(np.abs(np.linalg.norm(P-center,axis=1)-r)))
    need(11.998<=2*r<=12.014,'孔径不符，核对是否已补偿球头')
    need(dev<.004 and coverage(P,center,base)<56.,'圆度残差或覆盖角不足')
    return center,2*r,dev,base[2]
def fit(P):
    need(P.shape==(22,3)and np.isfinite(P).all()and np.max(np.abs(P))<1250,'单孔需要 22 个有效点')
    face=P[:6]
    origin,base=plane(face)
    a,d1,r1,n1=section(P[6:14])
    b,d2,r2,n2=section(P[14:])
    n=base[2]
    if (a-b)@n<0:n=-n
    h1,h2=(origin-a)@n,(origin-b)@n
    need(abs(h1-2.5)<.10 and abs(h2-9.)<.10,'深度或取点方向错误')
    axis=(a-b)/np.linalg.norm(a-b)
    slope=math.degrees(math.acos(np.clip(axis@n,-1.,1.)))
    need(slope<=.14 and min(abs(n1@axis),abs(n2@axis))>math.cos(math.radians(.25)),'孔轴线倾角过大')
    q=a+axis*h1/(axis@n)
    need(np.max(abs(np.linalg.norm(face-q,axis=1)-8.75))<.35 and coverage(face,q,base)<75.,
         '端面采点应分布在测量环内')
    return q,dict(upper_diameter_mm=float(d1),lower_diameter_mm=float(d2),max_radial_residual_mm=max(r1,r2),
                  axis_angle_deg=slope,face_span_mm=float(np.ptp((face-q)@n)),outward_normal=n.tolist())
def survey(rows):
    xyz={};reports={}
    for i,role in enumerate(('REF',*ROLES)):
        points=[];normals=[]
        for j,name in enumerate(LABELS):
            start=COUNTS*(4*i+j);key=role+'-'+name
            data=np.array([[numeric(x,key)for x in r[2:]]for r in rows[start:start+COUNTS]])
            try:q,rec=fit(data)
            except ValueError as e:raise ValueError(key+' '+str(e))from e
            points.append(q);normals.append(rec['outward_normal'])
            reports[key]=rec
        a,b,c,_=points
        n=np.cross(a-b,b-c)
        need(np.linalg.norm(n)>1.,role+' 测点退化')
        n/=np.linalg.norm(n)
        need(min(normals@n)>math.cos(math.radians(.8)),role+' 端面与坐标方向冲突')
        xyz[role]=np.array(points)
    return xyz,reports
