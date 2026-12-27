"""V02E / V03E changed-volume separation from the running arm.

C6 rigid sweep is repeated for the unshifted head. Establish a strict
separating plane for the alternate head, including V1/V2 cable skins.
"""
from pathlib import Path
from itertools import combinations
from scipy.spatial import ConvexHull
import numpy as np
import json,time,sys
from . import c6_motion as m,c6_optics as o
from .geometry import bbox,move,props,box,cut,op,sub,valid
from .wrist_parts import distance,contacts,get,common
from .arm_loom import reference
from .light_kit import CLIPS
from .dress_test import geometry
from .export import writecsv,export_step,silent
from a350.vision import write
from a350 import reach,fan,flex
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common

D=m.D
PLANE=625.
def wires():
    def select(q,F):
        v=o.redraw(flex.paths(q,F))
        return {k:v[k]for k in ('V1','V2')}
    return reference(select)
def fitted():
    # m.fit is a dynamics helper: it moves the two slides and inserts
    # shims, but does not touch screw grip metadata. Reconcile the bill
    # against the shifted receiving faces before using bolt_check.
    A=m.station();m.fit(A,.35)
    for k in ('T13-L','T13-R'):A.items[k].stage='08'
    hooks=[x for x in A.screws if x['base'].startswith('hook-')]
    assert len(hooks)==4
    for x in hooks:
        assert (x['m'],x['length'],x['grip'])==(3,10,6)
        x.update(grip=6.35,engagement=3.65,note='两侧各垫 0.35 的计算例。按 R1 修配并复测。')
    return A
def compare():
    A=fitted()
    old=o.unit(A)
    old_parts=[(k,get(A,k))for k in o.altered(A)]
    def standard(q,F):
        d=flex.paths(q,F)
        return {k:d[k]for k in ('V1','V2')}
    _,leads,_=reference(standard)
    prev=[(k,a)for k,a,v in leads]
    m0=sum(i.part.data[3]for i in old.items.values())
    o.place(A)
    new=o.unit(A);m1=sum(i.part.data[3]for i in new.items.values())
    assert not o.internal(new)
    n=len(o.bolt_check(A,o.state()))
    assert not o.overlap(new,o.state(),min_volume=.0001)
    new_parts=[(k,get(A,k))for k in o.altered(A)]
    raw,curves,ticks=wires()
    checked=[(k,get(A,k))for k,i in A.items.items()if i.group=='0']
    hits=contacts(curves,checked)+contacts(curves[:1],curves[1:])
    assert not hits,hits
    r=np.array([float(t[4])for t in raw])
    assert np.all(r+[883.04,789.47]+np.array([150.,150.])<[3000.,2300.])
    # Compare material below the separation plane individually, including
    # the mast and the two vertical branches crossing it.
    mask=box(-720.,720.,-660.,770.,-110.,PLANE)
    proof=[]
    for (k,x),(j,y)in zip(old_parts+prev,new_parts+[(k,a)for k,a,_ in curves],strict=True):
        assert k==j
        z=min(bbox(x)[0,2],bbox(y)[0,2])
        missing=excess=0.
        if z<PLANE:
            a=op(BRepAlgoAPI_Common,x,mask);b=op(BRepAlgoAPI_Common,y,mask)
            missing=abs(props(cut(a,b))[0]);excess=abs(props(cut(b,a))[0])
            assert abs(missing)+abs(excess)<.001,(k,missing,excess)
        proof.append([k,round(z,5),round(missing,7),round(excess,7)])
    for k in CLIPS:
        z=bbox(get(A,k))[0,2]
        assert z>PLANE
        proof.append([k,round(z,5),0.,0.])
    writecsv(D/'Plane.csv','id min_z_mm missing_below_mm3 extra_below_mm3'.split(),proof)
    readback=export_step([(k+'_'+v.part.code,move(v.part.solid,v.T),v.part.color)for k,v in new.items.items()]+curves,D/'C6-Head.step')
    writecsv(D/'Rear.csv','lead from_to frame OD_mm mm R_min_mm X0 Y0 Z0 X1 Y1 Z1'.split(),raw)
    writecsv(D/'RearPath.csv','lead node X_mm Y_mm Z_mm'.split(),ticks)
    stat=dict(changed=len(proof),rigid_parts=len(new.items),V1_to_V2_mm=round(distance(curves[0][1],curves[1][1]),4),
        added_mass_kg=round(m1-m0,6),bolt_count=n,jacket_hits=hits,head_readback=readback,
        identical_below_mm=PLANE,scope='Nominal cold forms. Cutting plane applies to alternate vs baseline mast and ring only. No claim for cable compliance, clips or connector service.')
    print(stat,flush=True);write(D/'Head.json',stat)
def hulls():
    A=fitted()
    p=geometry(A)
    hulls={}
    for k,items in p.items():
        if k=='0':continue
        cloud=np.vstack([z[1]for z in items]).astype(float)
        hulls[k]=cloud[ConvexHull(cloud).vertices]
    return hulls

def screen(i,j,p):
    high=(-1.e6,);bundle=(-1.e6,)
    source=reach.paths if i==5 else flex.paths
    for snap in j.frames:
        F=snap.group_frames(j.pick,j.drop,j.angles)
        for k,pts in p.items():
            f=F[k][2]
            z=float(np.max(pts@f[:3])+f[3])
            if z>high[0]:high=(z,k,snap.tick)
        routes=fan.overlay(source(snap.q,F,n=9),n=12)
        for k,c in routes.items():
            if k in ('V1','V2'):continue
            f=F[c.frame][2]
            z=float((c.p@f[:3]).max()+f[3]+c.radius/np.cos(np.pi/12))
            if z>bundle[0]:bundle=(z,k,snap.tick)
    print(i,high,bundle,flush=True)
    gap=PLANE-max(high[0],bundle[0])
    assert gap>1.,(i,high,bundle)
    return dict(path=i,samples=len(j.frames),highest=high,cable=bundle,clear_to_plane=round(gap,4))
def main():
    silent()
    compare()
    p=hulls()
    report=[]
    for i in range(6):
        j=m.scenario(i)
        x=screen(i,j,p)
        report.append(x);del j
    n=sum(y['samples']for y in report)
    assert n==78702
    write(D/'HeadMotion.json',dict(samples=n,plane=PLANE,scope='Highest tessellated moving body and upper envelope of other 28 leads per 10 ms pose. All changes from the main C6 motion model are at or above plane. No allowance for dynamic whip or motion between samples.',cases=report))
if __name__=='__main__':main()
