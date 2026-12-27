"""V03E field selection and offsets. Scan discrete design perturbations only."""
from itertools import product
import cv2 as cv
import numpy as np
from a350.vision import sweep_bounds,write
from a350.fixtures import LAYOUTS
from .c6_optics import SHIFT,D,RISE
from .export import writecsv
F=12.1/.00345
CASES=[(a,b,c,x,y,z,dc,f)for a,b,c,x,y,z,dc,f in product((-1,1),repeat=8)]
def test(x0=SHIFT,roll=0.,tilt=0.,yaw=0.,y=230.,z=750.+RISE,cx=1224.,f=1.):
    k=np.array([[F*f,0.,cx],[0.,F*f,1024.],[0.,0.,1.]])
    rot=cv.Rodrigues(np.radians([roll,tilt,yaw]))[0]@np.diag([1.,-1.,-1.])
    return sweep_bounds(k,np.zeros(5),cv.Rodrigues(rot)[0],-rot@[x0,y,z],LAYOUTS['C6'])
def main():
    rows=[]
    for dx in sorted(set([-i*.5 for i in range(29,61)]+[0.])):
        tests=[test(dx+.45*x,.04*a,.04*b,.25*c,230.+.45*y,750.+RISE+1.*z,1224.+dc*1.5,1.+.001*f)
              for a,b,c,x,y,z,dc,f in CASES]
        row=[dx,round(test(dx),5),round(min(tests),5),round(max(tests),5),tests.index(min(tests))]
        rows.append(row)
        if dx in (0,-20,SHIFT):print(row,flush=True)
    writecsv(D/'Field.csv','optical_X_mm nominal_px low_px high_px worst_case'.split(),rows)
    best=max(rows,key=lambda x:x[2])
    selected=next(r for r in rows if r[0]==SHIFT)
    print('best',best,'installed',selected,flush=True)
    assert selected[2]>26. and best[2]-selected[2]<1.5
    write(D/'Field.json',dict(scope='Geometric sensitivity on zero distortion, 2448x2048, 12.1 mm, 3.45 um. Includes screw head 10 mm square ROIs, placement allowance and T2 target margins. Selected corners only. Always verify actual distortion, field and focus.',
        design=SHIFT,nominal_z=750.+RISE,selected_min_px=selected[2],rounding_cost_px=round(best[2]-selected[2],5),
        corners=len(CASES),columns=['roll_deg','tilt_deg','yaw_deg','x_mm','y_mm','z_mm','cx_px','f_relative'],
        changes=[.04,.04,.25,.45,.45,1.,1.5,.001],worst=CASES[selected[-1]]))
if __name__=='__main__':main()
