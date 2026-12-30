"""Flat seating contact / gravity-only balance for the six STEP poses.

Two small symmetric witness patches per column centreline on D02, and two
on either side of a rest post. Their centroids define an inscribed support
rectangle. This ignores pins, screws and friction as moment restraints.
"""
import json
import numpy as np
from OCP.TopAbs import TopAbs_FACE
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.gp import gp_Pln,gp_Ax3,gp_Pnt,gp_Dir
from .geometry import props,bbox,sub,group
from .q26_stockcheck import data,PATH
from .projection import read_step
from .export import silent,writecsv

OUT=PATH/'Fit'


def joint(a,b):
    op=BRepAlgoAPI_Common(a,b)
    assert op.IsDone()
    return op.Shape()


def area(body):
    props=GProp_GProps()
    BRepGProp.SurfaceProperties_s(body,props)
    return float(props.Mass())


def seat(body,z):
    faces=[s for s in sub(body,TopAbs_FACE)if np.max(np.abs(bbox(s)[:,2]-z))<1.e-4]
    assert faces
    return group(faces)


def run():
    silent()
    catalog=data(PATH/'Installation.csv')
    table=data(OUT/'Index.csv')
    reserve={r['tool']:r for r in data(PATH/'Mass.csv')if r['version']=='Q26'}
    rows=[]
    contacts=[]
    for pose in dict.fromkeys(r['pose']for r in table):
        t,what=pose.split('-')
        k=(-1 if t=='T1'else 1)
        bench=what=='parked'
        x,y,z=(270.*k,375.,120.)if bench else(267.*k,-60.,121.7)
        file=OUT/(pose+'.step')
        stock={r['id']:float(r['g'])for r in catalog if r['set']==t}
        parts={}
        masses=[]
        for r,s in zip([u for u in table if u['pose']==pose],sub(read_step(file,one=False)),strict=True):
            assert np.max(np.abs(bbox(s).flatten()-np.array([r[a+n]for n in '01' for a in 'XYZ'],float)))<.00015
            key=r['id'];parts[key]=s
            if r['group'] in ('rest','rack'):continue
            p=props(s)[1]-[x,y,z]
            m=stock[key]
            masses.append((m,p,r['group']))
        plate=seat(parts[t+'1'if bench else t+'-S'],z)
        spans=[24.,18.]if bench else [46.,8.75]
        mid=0. if bench else -10.
        pillars=[('rest-'+str(n+1),a,b)for n,(a,b) in enumerate([(-24,-18),(24,-18),(-24,18),(24,18)])] if bench else [(t+'-pin'+str(n),a,-10)for n,a in enumerate((-46,46))]
        for key,dx,dy in pillars:
            face=joint(plate,seat(parts[key],z))
            size=area(face)
            assert size>1.,(pose,key,size)
            r=.065 if bench else .4
            for sign in (-1,1):
                a=x+dx
                b=y+dy+sign*(3.32 if bench else 8.75)
                pln=gp_Pln(gp_Ax3(gp_Pnt(a,b,z),gp_Dir(0,0,1),gp_Dir(1,0,0)))
                patch=BRepBuilderAPI_MakeFace(pln,-r,r,-r,r).Face()
                overlap=area(joint(patch,face))
                assert abs(overlap-4*r*r)<1.e-6,(pose,key,a,b,size,overlap)
                contacts.append([pose,key,round(size,6),a,b,z,r*2,round(overlap,6)])
        def check(label,weight,p):
            room=spans-np.abs(p[:2]-np.array([0,mid]))
            tipping=min(room)*(weight*.001)*9.80665
            rows.append([pose,label,*[round(float(v),6)for v in (weight,*p,*room,tipping,tipping/100)]])
        for mask in ('gravity','open'):
            if mask=='open'and what!='parked':continue
            items=[(m,p)for m,p,g in masses if mask!='open'or g!='low']
            w=sum(m for m,p in items)
            c=sum(m*p for m,p in items)/w
            check(mask,w,c)
        if what=='seated':
            row=reserve[t]
            assert abs(float(row['total_g'])-w-float(row['reserve_g']))<1.e-4
            p=np.array([float(row['X_mm']),float(row['Z_mm']),83.3+99.-float(row['Y_mm'])])
            check('budget',float(row['total_g']),p)
    assert len(contacts)==32 and len(rows)==10
    writecsv(OUT/'Contact.csv','pose support nominal_area_mm2 patch_X patch_Y plane_Z patch_side covered_mm2'.split(),contacts)
    writecsv(OUT/'Gravity.csv','pose case g u v height margin_u margin_v moment_Nmm F_100_N'.split(),rows)
    report=dict(reference='W01E. u/v are horizontal X/Y relative to tool or portable stand centre. Height from shoulder.',
                points=len(contacts),cases=len(rows),smallest_static_margin_mm=min(min(r[6:8])for r in rows),
                gravity='Unreserved explicit masses, uniform solids at BRep centroids. Open additionally removes both retaining screws on the portable table.',
                budget='Mass.csv with full 43 or 28 g allowance, only for complete tool.',
                margin='Inner rectangle through witnesses, gravity only. F_100 is moment divided by 100 mm, a sensitivity scale. No slip or load rating.',
                scope='Nominal coplanar faces only. No preload, taper forces, tilt, hose pull, dimensional error, disturbance, strain or motion. Support independently during service.')
    (OUT/'Gravity.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(len(contacts),len(rows),report['smallest_static_margin_mm'])

if __name__=='__main__':run()
