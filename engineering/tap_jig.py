"""Local 5 mm measuring stations through the two actual J3/J4 excursions."""
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from .tap_stock import marks
from .tap_lead import Lead
from .tap_forms import Fourth,save,P,V0
from .tap_section import build
def fourth():
    m=Fourth()
    cases=[('Ref',*V0),('J3a',-106.,0.),('J3b',-48.,0.),('J4a',m.bracket,-12.),('J4b',m.bracket,20.)]
    f=build([[a,b]for t,a,b in cases])
    q,d=m.form(f)
    x=[];out=[]
    for i,(tag,a,b)in enumerate(cases):
        ref=np.column_stack([f.M[i],f.G[i]])
        x.append([tag,round(a,8),round(b,8),*d[i].round(6),*ref.ravel().round(9)])
        for k,w in m.flex.items():
            ctrl=q[k][i];t=w.s
            cs=CubicHermiteSpline(t,w.basis(t)@ctrl,w.basis(t,1)@ctrl)
            od=1.20 if k.startswith('Y21')else 2.3 if k.startswith('AX')else 2.60
            curve=Lead(k,od,cs,None,.6)
            assert abs(w.nominal-curve.measured)<.000005
            out.extend([[tag,*r]for r in marks(k,curve)])
    save('Datums','组 J3_deg J4_deg A移_mm B移_mm R11 R12 R13 X R21 R22 R23 Y R31 R32 R33 Z',x,P)
    save('Jig','组 线名 站 弧长_mm X_mm Y_mm Z_mm dX_ds dY_ds dZ_ds',out,P)
    print(len(x),len(out),flush=True)
if __name__=='__main__':fourth()
