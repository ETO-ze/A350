"""Reconstruct the M6 constant-length cables in forearm coordinates L22."""
import numpy as np
from .tap_forms import Model,interpolate,align
from .tap_y22 import P,MOVING
from .tap_lead import tables,floor
from .tap_sweep import blocks
from .strand_path import mag,unit,carrying
from .tap_base import save

E0=float(carrying()[4])
def motor(x,e):
    # The G5 rotation axis is the line (36, y, 0) in L22.
    theta=np.radians(np.atleast_1d(e)-E0)
    c,s=np.cos(theta),np.sin(theta)
    a,b,z=x
    return np.column_stack([36.+c*(a-36.)-s*z,np.full_like(c,b),s*(a-36.)+c*z])

def g5(x,e):
    """L22 to G5 in a batch. x is (pose or 1, stations, 3)."""
    a,b,z=x.transpose(2,0,1)
    theta=np.radians(np.atleast_1d(e))[:,None]
    c,s=np.cos(theta),np.sin(theta)
    return np.stack(np.broadcast_arrays(-47.-b,c*(a-36.)+s*z,c*z-s*(a-36.)),axis=-1)

class Sixth:
    def __init__(self):
        self.data=tables(P/'Knots.csv')
        self.fixed={k:w for k,w in self.data.items()if k not in MOVING}
        self.flex={k:Model(self.data[k])for k in MOVING}
        self.chart=interpolate(P,self.flex,{'p':1},bc_type='natural')['p']
    def form(self,e):
        e=np.atleast_1d(e)
        out={}
        for k,m in self.flex.items():
            c=self.chart[k](e)
            assert np.isfinite(c).all(),(k,e.min(),e.max())
            align(c,True,m.cs(0.),unit(m.cs(0.,1)))
            t=m.s[-1]
            assert mag(unit(m.cs(t,1))-[0.,-1.,0.])<1.e-8
            align(c,False,motor(m.cs(t),e),np.array([0.,-1.,0.]))
            out[k]=m.freeze(c)
        return out

def reference(model):
    from .tap_y22 import M6
    c=model.form(E0)
    for key,q in c.items():
        m=model.flex[key]
        t=np.linspace(0,m.s[-1],251)
        assert mag(m.basis(t)@q[0]-m.cs(t)).max()<1.e-6
        e=np.arange(-106.,-50.)
        xyz=g5(motor(m.cs(t[-1]),e)[:,None],e)
        assert abs(xyz[0,0,0]-M6[0])<1.e-7
        assert mag(xyz[0,0]-M6)<1.66
        assert mag(xyz-xyz[0]).max()<1.e-7
def range_rows(model,v,n=220):
    data={k:[]for k in MOVING}
    for i in range(0,len(v),n):
        e=v[i:i+n,0]
        c=model.form(e)
        for k,m in model.flex.items():
            x=c[k]
            delta=abs(mag(m.check@x)@m.confirm-m.nominal)
            radius=m.radius(x,.36)
            data[k].append(np.column_stack([delta,radius]))
    for k,m in model.flex.items():
        a=np.vstack(data[k])
        j=a[:,1].argmin()
        yield [k,len(a),round(m.nominal,6),-floor(-a[:,0].max(),9),floor(a[j,1]),round(float(v[j,0]),8)]

def jig(m):
    from .tap_lead import Lead
    from .tap_stock import marks
    from scipy.interpolate import CubicHermiteSpline
    out=[]
    for e in [-106.,-90.,E0,-61.,-51.]:
        w=m.form(e)
        for k in MOVING:
            a=m.flex[k]
            x=a.s
            c=w[k][0]
            cs=CubicHermiteSpline(x,a.basis(x)@c,a.basis(x,1)@c)
            lead=Lead(k,2.60 if k=='C02-S2'else 2.30,cs,'',.45)
            out.extend([[round(e,8),*row]for row in marks(k,lead)])
    save('Jig','J5_deg 线名 站 弧长_mm X Y Z dX_ds dY_ds dZ_ds',out,P)
    print('jig',len(out),flush=True)
def main():
    m=Sixth()
    reference(m)
    v,_=blocks('P4')
    rows=list(range_rows(m,v))
    print(rows,flush=True)
    assert all(row[3]<1.e-5 and row[4]>20. for row in rows)
    save('ShapeRange','路径 姿态数 定长_mm 最大长度差_mm 最小弯曲半径下界_mm J5_deg',rows,P)
    jig(m)
if __name__=='__main__':main()
