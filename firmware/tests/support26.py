"""Compare the real C target function to the C6 analytical support assumptions.

Host-only test library. No connection to hardware, deployment or dispatch.
"""
from __future__ import annotations
import ctypes as C
import csv,json,math,hashlib
from collections import defaultdict
from a350.recipe import Recipe
from a350.spec import ROOT,ARM,FORE,SHOULDER_Z,PARK
from firmware.build import host

DIR=ROOT/'mechanical/Interface/Q26/Station/Clearance'
SAMPLES=(0.,.0125,.085,.20,.375,.499999,.50,.500001,.625,.80,.915,.9875,1.)
ANGLES=tuple(range(-800,801,200))


def cases(recipe):
    yield Recipe(recipe)
    for j in range(12):
        for angle in ANGLES:
            def xy(n,k):
                t=math.pi*(j+k)/6
                return math.trunc(n*math.cos(t)),math.trunc(n*math.sin(t))
            v=[0]*10
            for t in range(2):
                if recipe&(1<<t):
                    radius=750-(abs(angle)*(873,721)[t]+999)//1000
                    v[3*t:3*t+3]=[*xy(radius,4*t),angle*(-1 if t else 1)]
                    v[6+2*t:8+2*t]=xy(400,3+4*t)
            yield Recipe(recipe,tuple(v))


def endpoint(r,values):
    x,y,z=[float(r[name])for name in ('x_mm','y_mm','z_mm')]
    c=int(r['correction'])
    if c==0:return (x,y,z,0.)
    if c<3:i=3*(c-1);a=values[i+2]*.001
    else:i=6+(c-3)*2;a=0.
    return (x+values[i]*.001,y+values[i+1]*.001,z,a)


def xyza(a,b,mode,u):
    # A geometrically vertical wrist, +Y towards the workpiece. Absolute
    # angles are in degrees. This formula deliberately does not call target.
    w=6*u**5-15*u**4+10*u**3
    l=lambda i:(1-w)*a[i]+w*b[i]
    if mode=='arc':
        r=(1-w)*math.hypot(*a[:2])+w*math.hypot(*b[:2])
        t=(1-w)*math.atan2(a[0],a[1])+w*math.atan2(b[0],b[1])
        return r*math.sin(t),r*math.cos(t),l(2),l(3)
    return l(0),l(1),l(2),l(3)


def fk(q):
    j,b,e,w,u,r=q
    assert w==0.
    j0,b0,e0=map(math.radians,(j,b,b+e))
    x=ARM*math.cos(b0)+FORE*math.cos(e0)
    z=SHOULDER_Z+ARM*math.sin(b0)+FORE*math.sin(e0)
    return x*math.sin(j0),x*math.cos(j0),z,j+r,b+e+u+90.


def run():
    ref=json.loads((DIR/'Summary.json').read_bytes())
    for k,v in ref['file_sha256'].items():assert hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v,k
    with (ROOT/'firmware/Recipe.csv').open(encoding='utf-8-sig')as f:program=list(csv.DictReader(f))
    with (DIR/'Program.csv').open(encoding='utf-8-sig')as f:stg={(int(r['recipe']),int(r['stage'])):r for r in csv.DictReader(f)}
    assert len(stg)==96
    with (DIR/'Supports.csv').open(encoding='utf-8-sig')as f:rho=max(float(r['rho_max_mm'])for r in csv.DictReader(f))
    rho=math.ceil(rho+.01)
    assert 295<rho<350
    lib=C.CDLL(str(host()[0]))
    lib.point.argtypes=[C.c_uint,C.c_uint,C.c_float,C.POINTER(C.c_int16),C.POINTER(C.c_float)]
    lib.point.restype=C.c_int
    rows=[]
    model=0
    total=attached=0
    max_p=max_r=max_t=max_a=0.
    for number in [1,2,3]:
        steps=[r for r in program if int(r['recipe'])==number]
        for case,plan in enumerate(cases(number)):
            model+=1
            coords=(C.c_int16*10)(*plan.values)
            out=(C.c_float*6)()
            worst=(-1.,)
            a=(*PARK,0.)
            for r in steps:
                k=int(r['stage'])
                b=endpoint(r,plan.values)
                criterion=stg.get((number,k))
                for u in SAMPLES:
                    assert lib.point(number,k,u,coords,out),(number,k,u,plan.values)
                    ideal=xyza(a,b,r['path'],u)
                    x,y,z,yaw,tip=fk(out)
                    pn=math.dist(ideal[:3],(x,y,z))
                    dn=abs(ideal[3]-yaw)+abs(tip)
                    error=pn+math.radians(dn)*rho
                    assert math.isfinite(error)and error<ref['numerical_debit_mm'],(number,k,u,pn,dn)
                    if criterion:
                        attached+=1
                        assert ideal[2]>=float(criterion['min_z_mm'])-1.e-8
                        if criterion['zone']=='HIGH':assert abs(ideal[2]-438.)<1.e-8
                        else:assert math.dist(ideal[:2],b[:2])<1.e-8
                        max_a=max(max_a,error)
                    total+=1
                    max_p=max(pn,max_p);max_r=max(max_r,dn);max_t=max(error,max_t)
                    worst=max(worst,(error,k,u,pn,dn))
                a=b
            rows.append([number,case,*plan.values,*worst])
    assert total==140*109*len(SAMPLES) and attached==96*109*len(SAMPLES)
    with (DIR/'Float.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('recipe case p1x_um p1y_um p1z_mdeg p2x_um p2y_um p2z_mdeg d1x_um d1y_um d2x_um d2y_um worst_mm stage fraction J5_mm rotation_deg'.split())
        w.writerows(rows)
    info=dict(scope='C host math only, 13 phases per stage including both sides of 0.5. No time model, servo quantization, flex, actual joint, tool presence, STEP tolerance or machine authorization.',
        frame='J5',cases=model,recipes=3,samples=total,wrist=attached,phases=SAMPLES,
        rho_bound_mm=rho,translation_max_mm=max_p,angle_sum_max_deg=max_r,
        indicator_worst_mm=max_t,attached_worst_mm=max_a,screen_debit_mm=ref['numerical_debit_mm'],
        binary_source_sha256=hashlib.sha256((ROOT/'firmware/robot.c').read_bytes()).hexdigest(),
        files_sent=0,motion=False)
    (DIR/'Float.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8',newline='\n')
    print(model,total,attached,'translation',max_p,'sum',max_t)


if __name__=='__main__':run()
