"""Try a catalogue-size bent driver before requesting a custom AF3.

This optional post-check works on the same unmodified W01 assembly as
CoverAccess. It checks clearance only, not the key, screw or thread strength.
The tool is accepted by physical go/no-go envelope, not part number alone.
"""
from math import cos,radians,tan
import numpy as np
from .assist_access import Check,imported,build,coordinates,carrying,CABLE
from .assist_model import D
from .assist_sweep import save
from .assist_cells import grid
from .assist_load import n
from .geometry import (cyl,box,rz,join,move,op,BRepAlgoAPI_Common,path,
                        bbox)
from .wrist_parts import distance
from .export import writecsv

MODEL='DW0300'
CATALOGUE='https://www.asahi-tool.co.jp/product/dx2000-tools-hexagon-key-wrench/cate-daxkey-ballpoint-short.html'
DRAWING='https://www.asahi-tool.co.jp/img/product/dimensions-dw.svg'
SCREW='S48-F.03'
# Tool coordinates. +X is measured from the tool nose toward its elbow.
TIP_MIN=75.55
CLEAR=86.40
HEIGHT=10.20
END_X=CLEAR+HEIGHT
R=76.
THIN=1.78
ROOT=3.45
THICK=2.40
CLOCK=20.
HALF=31.
OUTSIDE=175.


def work():
    q=carrying()
    M=np.linalg.inv(coordinates(q)['1'])
    station=imported()
    geom={(k.split('_')[0]if g=='S48'else g+'/'+i+'/'+k):move(v,M)
          for (g,i,k),v in station.items()}
    assert len(geom)==len(station)==2107
    T=build().items[SCREW].T
    assert np.allclose(T[:3,3],[73.6,37.5,131.]) and np.allclose(T[:3,0],[0,1,0])
    assert abs(bbox(geom[SCREW])[1,0]-77.6)<.001
    assert END_X<97. and TIP_MIN+ROOT>78.4 and 77.6+8.4<CLEAR
    c=Check()
    c.scene('DW-W01',q[1],geom)
    return c,T


def volume(T):
    # Swept circular-sector outer bound. For a handle of radius b
    # all centreline directions ±alpha are within |y|<=tan(alpha)*x+b/cos(alpha)
    # at x>=0. For x<0 the largest radius along each ray is bounded by
    # the intersection of the offset side with x=0, i.e. b/cos(alpha).
    z=TIP_MIN+ROOT-73.6
    top=END_X-73.6
    d=R+4.
    b=THICK/cos(radians(HALF))
    w=b+d*tan(radians(HALF))
    chord=path((0.,-b),[(d,-w),(d,w),(0.,b)],z,top)
    hull=op(BRepAlgoAPI_Common,join(chord,cyl(b,z,top)),cyl(R,z-2.,top+2.))
    return [
       ('bit','tip x75.55 to 86.40 / d3.56',move(cyl(THIN,TIP_MIN-73.6,top),T)),
       ('swing','-11 to +51 deg / R76',move(hull,T@rz(CLOCK))),
       ('side','x86.40 to 96.60 / +Y',
         box(CLEAR,END_X,37.5-THICK,OUTSIDE+R,131.-THICK,131.+THICK)),
       ('out','y175 / +X 150',
         box(CLEAR,END_X+150.,OUTSIDE-THICK,OUTSIDE+R,131.-THICK,131.+THICK))]


def run(c,T):
    for kind,detail,shape in volume(T):
        c.test(SCREW,kind,shape,[SCREW],detail)
    print(c.results,flush=True)
    assert not c.blocked
    # Tighten the cable bound, splitting up near pairs by control net.
    # This guards against reporting false proximity of large spline boxes.
    near=[]
    for kind,detail,shape in volume(T):
        b=bbox(shape)
        bound=np.linalg.norm(np.maximum(c.bb[:,0]-b[1],b[0]-c.bb[:,1]).clip(min=0.),axis=1)
        val=2.
        key='clear'
        for j in np.flatnonzero(bound<2.):
            k=c.names[j]
            if k==SCREW:continue
            other=c.shape[k]
            if k.split('/',1)[0]in CABLE:
                from .assist_cells import cells
                if k not in c.cache:c.cache[k]=cells(other)
                z=grid(shape,c.bb[j],b,c.cache[k],1.2)
                if z is not None:lo,method=z[0],'hull'
                else:lo,method=distance(shape,other),'exact'
            else:lo,method=distance(shape,other),'exact'
            near.append([kind,k,method,n(lo)])
            if lo<val:val,key=lo,k
        print(kind,key,val,flush=True)
        assert val>.99
    assert min(g for check,k,method,g in near if k.split('/')[0]in CABLE)>1.20
    return near


def main():
    c,T=work()
    table=run(c,T)
    rows=[]
    for r in c.results:
        # The second pass expands the search radius to 2 mm and applies
        # a tighter hull tolerance to each candidate, including the driver.
        low,key,how=r[5:8]
        if low<2.:
            near=[(g,k,m)for kind,k,m,g in table if kind==r[3]]
            if near and min(near)[0]<2.:low,key,how=min(near)
            else:low,key,how=2.,'at least 2','bound'
        rows.append([*r[:5],low,key,how,*r[8:],*r[5:8]])
    writecsv(D/'Key.csv',('stage J2_deg part check tool_mm gap_mm nearest method pairs near '
                          'preliminary_mm first_obstacle first_method').split(),rows)
    writecsv(D/'KeyNear.csv','check obstacle method gap_mm'.split(),table)
    save('Key',dict(source=CATALOGUE,drawing=DRAWING,model=MODEL,reference='W01 / G1',
        h=3,L=71,l=10,short_leg_max_mm=HEIGHT,tip_radius_mm=THIN,
        working_radius_mm=R,shaft_envelope_mm=2*THICK,minimum_straight_mm=ROOT,
        nose_xlim_mm=[TIP_MIN,CLEAR],outer_x_max_mm=n(END_X),angle_deg=[CLOCK-HALF,CLOCK+HALF],
        sweep_reference='angle from +Y toward +Z, in G1, lateral insertion at zero degrees',
        scope='Product dimensions only. Need to measure real bend, rotation, tolerances and socket engagement. No torque assessment.',
        counts=dict(c.counts),blocked=c.blocked,exit_Y_then_X_mm=[137.5,150.],
        min_mm=min(g for check,k,m,g in table),
        min_cable_mm=min(g for check,k,m,g in table if k.split('/')[0]in CABLE)))


if __name__=='__main__':main()
