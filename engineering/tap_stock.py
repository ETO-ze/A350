"""Cold build variant. Charge actual local geometry to the original fan allowance once."""
import numpy as np
from scipy.optimize import brentq
from .tap_base import P,save
from .tap_y11 import leads,CUT
from .comb import read_runs
from .flex_pack import read,D
from .strand_path import unit,mag
from a350.vision import write

TIP=4.20  # provisional centre-to-tip take-up, not a strip instruction
HALF=7.
SPACING=5.

def marks(name,w,step=SPACING):
    """Invert cumulative arclength at each 5 mm. Do not use the spline parameter as length."""
    cs=w.cs
    x,g=np.polynomial.legendre.leggauss(10)
    def arc(a,b):
        u=(a+b)*.5+(b-a)*x*.5
        return np.squeeze(b-a)*.5*(mag(cs(u,1))@g)
    t=cs.x
    along=np.r_[0.,np.cumsum(arc(t[:-1,None],t[1:,None]).ravel())]
    # The derivative is vector-valued. arc on scalar intervals is also used for inversion.
    assert abs(along[-1]-w.measured)<1.e-8
    target=np.r_[np.arange(0.,w.measured-1.e-7,step),w.measured]
    for i,d in enumerate(target):
        if i==0:p=t[0]
        elif i==len(target)-1:p=t[-1]
        else:
            j=np.searchsorted(along,d)-1
            fun=lambda u:float(along[j]+arc(t[j],u)-d)
            p=brentq(fun,t[j],t[j+1])
            assert abs(fun(p))<1.e-7
        yield [name,i,round(float(d),5),*cs(p).round(5),*unit(cs(p,1)).round(7)]
def allowance(wires,tip=TIP):
    c=read_runs()['C01']
    basis={a[0]:a for a in read(D/'Trim.csv')[1:]}
    raw={a[0]:a for a in read(D/'Cut.csv')[1:]}
    assert len(basis)==31 and len(raw)==140
    def detail(core,pole,before,common,opened,add):
        row=basis[core];k=row[1]
        assert raw[k][8]==row[13] and int(row[9])==20
        local=common+opened+add
        growth=max(0.,local-before)
        charge=float(row[11])-10.+growth
        stock=int(row[13])
        return [k,core,pole,before,common,opened,add,local,growth,charge,stock,stock-charge]
    for k in ('AX-01','AX-02'):
        yield detail(k,'',float(basis[k][2])-370.,wires[k].measured,0.,0.)
    for core,tag,old,new in [
        ('C01-A','A',c.length(0.,370.),c.length(0.,CUT)),
        ('C01-B','B',c.length(370.),wires['C01-B'].measured),
        ('C01-S1','S',float(basis['C01-S1'][2]),wires['C01-S1'].measured)]:
        for pole in 'HL':
            unlay=wires[f'Y11-{tag}-{pole}'].measured
            yield detail(core,pole,old,new,unlay,tip+HALF)
def main():
    w=leads()
    lines=list(allowance(w))
    assert min(v[-1]for v in lines)>1.
    save('Budget','下料号 线名 极性 原局段_mm 成对或单线段_mm 露出分线_mm 端内占用_mm 新局段_mm 只计正差_mm 含修形总需量_mm Q1C每根备料_mm 未分配余量_mm',
         [[round(float(v),5)if type(v)is float else v for v in a]for a in lines])
    rows=[row for k,s in w.items() for row in marks(k,s)]
    save('Shape','线名 站 弧长_mm X_mm Y_mm Z_mm dX_ds dY_ds dZ_ds',rows)
    save('Extras','料号 变动数 单位 上级范围 说明',[
        ('MAKE-K17',-1,'件','MAKE-K17','只撤 K17-2，另一只保留'),
        ('MAKE-K17Y',1,'件','新增','PA12 SLS，用 K17Y.step'),
        ('MAKE-K17Z',1,'件','新增','PA12 SLS，用 K17Z.step'),
        ('ISO-SH3-16',2,'件','ISO-SH3-16','M3×16 圆柱头内六角，钢'),
        ('Y11-W3',2,'件','新增','DIN 125 A，3.2 / 7 × 0.55，A2'),
        ('Y11-N3',2,'件','新增','DIN 985，M3 对边 5.5，高 4，自锁，A2'),
        ('41975',2,'压点','SITE-WIRE','TE 候选，交适配压接工装的线束厂试制'),
        ('309-10160',2,'段','SITE-WIRE','TF21 候选，仅 A 侧各一。增厚段不得越出成品封护外形'),
        ('318-40400',2,'段','SITE-WIRE','TA42 候选，裁前长度由试缩定，包胶后总长上限 14'),
        ('Y11-LINER',2,'套','SITE-WIRE','按样件选配上下两半软衬。不得外伸。未含胶层和试制损耗')])
    summary=dict(variant='Q1-C + Y11',basis='wiring/Wrist/Cut.csv',circuit_rows=140,affected_kits=4,changed_cut_lengths=0,
        per_tip_trial_mm=TIP,shape_stations=len(rows),cut_tolerance_retained_mm=10,remaining_by_kit_mm={
            k:round(min(t[-1] for t in lines if t[0]==k),4)for k in dict.fromkeys(t[0] for t in lines)},
        rule='Debit positive extra distance separately per core. No second 10 mm allowance for Y12 on C01-B. Form one coupon before cutting a kit. Excludes clocking losses at actual connectors, lay factor and trial scrap.')
    write(P/'Stock.json',summary)
    print(summary)
if __name__=='__main__':main()
