"""Constructible cold sections for Q1, from elbow to wrist and motor branches.

u x v = forward tangent. Offset of the reference mark +v is measured about
the tangent, never about a view-dependent screen axis. These are setup gauges,
not a claim that an unrestrained bundle retains exactly these coordinates.
"""
from a350.spec import ROOT
import csv
D=ROOT/'wiring'/'Wrist'
def read(path):
    with path.open(encoding='utf-8-sig')as f:return list(csv.reader(f))
def save(file,head,rows):
    with (D/(file+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(head.split());w.writerows(rows)
import numpy as np
import math,itertools

A=np.array([[0.,-3.973],[0.,2.086],[6.036,-4.],[3.736,-7.173],[3.884,.087],[5.352,4.201],
            [7.754,-.646],[8.098,2.001],[1.727,5.491],[3.866,7.391],[1.334,8.234]])
B=np.array([[0.,-3.631],[0.,1.919],[5.791,-3.399],[3.772,-6.672],[4.159,.844],[4.743,5.1],
            [7.633,.160],[7.267,2.734],[1.298,5.11],[1.298,7.706]])
# Keep P3x and P4 in register. Reserve 0.30 mm at the outside and
# 0.06 mm of radial motion per centre, including on the two blends.
C=np.array([[0.,-4.775],[0.,2.076],[5.212,-2.486],[4.297,-6.649],[4.126,1.764],[2.069,5.659],
            [7.633,.160],[7.269,2.735]])
# At the exit only the eight supplied services remain. Roll them into a
# wider, symmetric pattern on the last constant-radius arc of P5. P3x and
# P4 still need the compact core to clear C02 and both 48 V pairs at K16.
EXIT=np.array([[0.,-4.700],[0.,1.729],[5.292,-2.117],[0.,0.],[5.389,2.521],[2.195,5.531]])
P5_START=360.
P5_BLEND=95.
def profile(k):
    """Each OD is an incoming maximum, not a derived conductor size."""
    p=[A,A,B,C,C,C,EXIT][k]
    out={'EM':(*p[0],6.5),'AHUNLOCK':(*p[1],4.)}
    def pair(n,g,d):out[n]=(g[0],g[1],d)
    for sign,x in [(1.,'8'),(-1.,'7')]:
        v=p*[sign,1.]
        pair('SL'+x,v[2],4.5)
        if k<4 and (k!=3 or sign>0):pair('C02' if sign>0 else 'C01',v[3],2.6)
        pair('AHLOCK' if sign>0 else 'AH3',v[4],4.)
        pair('AH5' if sign>0 else 'AH4',v[5],4.)
        if k<4:
            a=5 if sign<0 else 6
            pair(f'AX-{2*a-1:02}',v[6],2.30)
            pair(f'AX-{2*a:02}',v[7],2.30)
        if k<3:
            a=3 if sign<0 else 4
            pair(f'AX-{2*a-1:02}',v[8],2.30)
            pair(f'AX-{2*a:02}',v[9],2.30)
        if k<2:pair('AX-03' if sign<0 else 'AX-04',v[10],2.30)
    return out
def branch(k):
    if k=='M2V':return {'AX-03':(-1.2,0.,2.30),'AX-04':(1.2,0.,2.30)}
    if k=='M2D':return {'C01':(0.,0.,2.10)}
    j=int(k[1]);tag='C01'if j<4 else'C02'
    return {f'AX-{j*2-1:02}':(-1.23,.85,2.30),f'AX-{j*2:02}':(1.23,.85,2.30),tag:(0.,-1.43,2.6)}
def transition(a,b,length):
    # Interpolate by the same scalar on every core. The distance between two
    # moving points is minimal at the orthogonal projection on that chord.
    common=sorted(set(a)&set(b))
    assert set(b)<=set(a)
    def loc(d,i):return np.asarray(d[i][:2],float)
    best=(1.e3,);mx=0.
    for i,j in itertools.combinations(common,2):
        p=loc(a,i)-loc(a,j);v=loc(b,i)-loc(b,j)-p
        t=np.clip(-p@v/max(1e-12,v@v),0.,1.)
        gap=np.linalg.norm(p+t*v)-.5*(a[i][2]+a[j][2])
        best=min(best,(float(gap),i,j,float(t)))
        mx=max(mx,float(np.linalg.norm(loc(b,i)-loc(a,i))),float(np.linalg.norm(loc(b,j)-loc(a,j))))
    # Free straight run with a raised-cosine parameter, not imposed on a bend.
    rad=2*length**2/(mx*math.pi**2)
    return [round(best[0],4),*best[1:3],round(best[3],4),round(mx,4),round(rad,2)]
def requirement(k):
    return 19.5 if k=='EM'else 13.5 if k.startswith('SL')else 16. if k.startswith('AH')else 15.
def checks():
    data={r[0]:(float(r[3]),float(r[5]))for r in read(D/'Route.csv')[1:]}
    for tag,row in zip(['P1','P2','P3','P4','P5'],[49.77,35.,37.,26.26,27.57]):
        data[tag]=(data[tag][0],row)
    counts={'P1':20,'P2':20,'P3':18,'P3x':13,'P4':8,'P5':8,'P6':8}
    rows=[];values=[]
    for k in [*counts,'M1','M2V','M2D','M3','M4','M5','M6']:
        S=profile({'P1':0,'P2':1,'P3':2,'P3x':3,'P4':4,'P5':5,'P6':6}[k])if k in counts else branch(k)
        dia,R=data[k[:2]if k=='P3x'else k]
        assert len(S)==counts.get(k,{'M2D':1,'M2V':2}.get(k,3))
        minrim=100.;mingap=100.;minrad=100.;mass=0
        for key,(x,y,d)in S.items():
            g,l=min([(math.hypot(x-u,y-v)-(d+q)/2,n)for n,(u,v,q)in S.items()if n!=key]+[(100.,'')])
            dist=math.hypot(x,y)
            edge=dia/2-dist-d/2
            need=requirement(key)
            low=R-dist
            minrim=min(minrim,edge);mingap=min(mingap,g);minrad=min(minrad,low-need)
            mass+=d*d
            rows.append([k,key,x,y,d,round(edge,4),l,round(g,4)if l else'',round(low,4),need])
        assert mingap>=.099 and minrim>=.299 and minrad>0.,(k,minrim,mingap,minrad)
        if k in ('P3x','P4','P5','P6'):
            assert minrim>.374 and mingap>.136,(k,minrim,mingap)
        values.append([k,dia,len(S),round(100*mass/dia**2,2),round(minrim,4),round(mingap,4)if mingap<99 else'',R,round(minrad,4)])
    save('Sections','区段 线号 u_mm v_mm 外径_mm 至外圆_mm 最近线 至邻线_mm 内弯下界_mm 选型目标_mm',rows)
    save('Envelope','区段 外径_mm 组数 面积比_pct 最小边厚_mm 最小间距_mm 中线R_mm 最小半径余量_mm',values)
    sweep=[]
    for start,end,k,l in [('P2','P3',1,2),('P3','P3x',2,3),('P3x','P4',3,4),('P5','P6',5,6)]:
        if k==3:
            assert all(profile(l)[n]==profile(k)[n]for n in profile(l))
            continue
        span=P5_BLEND if k==5 else 95.
        r=transition(profile(k),profile(l),span)
        assert r[0]>.1,(start,end,r)
        sweep.append([start,end,span,*r])
    save('Transitions','来 去 候选段长_mm 最小间距_mm 甲 乙 插值 最大横移_mm 独立换位R下界_mm',sweep)
    print(values,sweep)
if __name__=='__main__':checks()
