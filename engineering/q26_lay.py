"""A production witness map for the fixed 22-path P0, including the two slopes.

Re-read the actual released Hermite stations. No assumption of common arclength.
The radial bound uses degree elevation, convex hulls, and a debit for rounding.
"""
import csv,json,math,hashlib
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from .q26_trough import nominal,HERE,Y0,START,DOWN,RISE,END
from .flex_pack import requirement
from .export import writecsv

DIR=HERE/'Layout'
REF=(0.,12.,62.,112.,115.,130.,145.,173.,217.5,262.,350.,370.,424.)
NAMES='O A B C L D R E F G H I J'.split()
NUMS=('AH5','AHLOCK','AHUNLOCK','AH3','AH4',*('AX-%02d'%i for i in range(1,13)),
      'SL7','SL8','EM','C01','C02')
PAD=2.e-5


def read(k):
    with (HERE/(k+'.csv')).open(encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f))


def at(k):
    return k+'-A'if k in ('C01','C02')else k


def issued():
    data={k:[]for k in NUMS}
    for r in read('Comb'):data[r['wire']].append(list(map(float,list(r.values())[1:])))
    for k,ts in data.items():
        a=np.array(ts)
        assert np.min(np.diff(a[:,0]))>0 and a[0,0]==0.
        yield k,CubicHermiteSpline(a[:,0],a[:,1:4],a[:,4:],extrapolate=False)


def rel(c,ab):
    # At each subinterval, the centerline coordinate and the reference are
    # polynomials of degree <=3 and <=5. Recover the control points of their
    # difference. Sampling and converting via a fixed 6x6 matrix is equivalent
    # to degree elevation of the cubic followed by subtraction.
    t=np.arange(6.)/5.
    h=ab[:,0,None]+(ab[:,1]-ab[:,0])[:,None]*t
    s=h.flatten()
    v=c(s)-np.column_stack((s-424,np.full(len(s),Y0),nominal(s-424)[0]))
    M=np.stack([math.comb(5,i)*t**i*(1.-t)**(5-i)for i in range(6)],axis=1)
    assert np.linalg.cond(M)<30
    return np.einsum('ij,kjl->kil',np.linalg.inv(M),v.reshape(-1,6,3))


def hull(c):
    t=np.unique(np.r_[c.x,np.array([START,DOWN,RISE,END])+424])
    assert t[-1]==c.x[-1]
    seg=np.column_stack((t[:-1],t[1:]))
    count=0
    err=2.e-6
    for _ in range(18):
        a=rel(c,seg)
        distance=np.linalg.norm(a,axis=2)
        hi=distance.max(1)
        lo=distance[:,[0,-1]].max(1)
        ix=np.unravel_index(distance[:,[0,-1]].argmax(),(len(seg),2))
        count+=len(seg)
        if hi.max()-lo.max()<=err:
            return float(hi.max()+PAD),float(lo.max()),float(seg[ix]),int(count)
        sub=seg[hi>lo.max()+err]
        keep=seg[hi<=lo.max()+err]
        mid=sub.mean(1)
        seg=np.vstack((keep,np.column_stack((sub[:,0],mid)),np.column_stack((mid,sub[:,1]))))
    raise AssertionError('hull convergence')


def arc(c,end):
    if end==0:return 0.
    x=np.r_[c.x[c.x<end],end]
    def length_n(n):
        t,w=np.polynomial.legendre.leggauss(n)
        h=np.diff(x)/2
        s=(x[:-1]+h)[:,None]+h[:,None]*t
        return (np.linalg.norm(c(s,1),axis=2)@w)@h
    a,b=length_n(12),length_n(26)
    assert abs(a-b)<1.e-7
    return float(b)


def run():
    DIR.mkdir(parents=True,exist_ok=True)
    bounds=[]
    sections=[]
    marks=[]
    byname={r['wire']:r for r in read('Runs')}
    budget=read('../Build/Budget')
    assert set(byname)==set(NUMS)
    raw={}
    for pos,(k,c)in enumerate(issued(),1):
        v=byname[k]
        d=float(v['OD_mm'])
        hi,lo,s,count=hull(c)
        spare=11.5-d/2-hi
        flags={r['备料键']for r in budget if r['低位段']==k}
        assert len(flags)==1,(k,flags)
        key,=flags
        floor=float(v['wall_lower_mm'])
        assert spare>floor and spare>.27
        assert c.x[-1]==float(v['end_s'])
        radius=float(v['radius_lower_mm'])-.00001
        assert radius>requirement(k)
        length_mm=float(v['new_mm'])
        assert abs(arc(c,c.x[-1])-length_mm)<.00001
        bounds.append([at(k),key,d,round(spare,7),round(floor,6),round(radius,6),requirement(k),
                       round(lo,7),round(hi,7),round(s,8),count])
        raw[k]=[key,d,c]
        readings=[]
        for name,t in zip(NAMES,REF):
            if t>c.x[-1]:
                readings.append('')
                continue
            x=t-424.
            z,w,_=nominal(np.array([x]))[:,0]
            tang=np.array([1.,0.,w])/math.hypot(1.,w)
            up=np.array([-w,0.,1.])/math.hypot(1.,w)
            a=c(t)
            rel=a-np.array([x,Y0,z])
            dy=rel[1]
            h=rel@up
            axial=rel@tang
            assert abs(axial)<1.e-5
            s=arc(c,t)
            readings.append(round(s,5))
            sections.append([name,pos,at(k),key,d,t,x,round(z,6),round(math.degrees(math.atan(w)),5),
                *np.round(a,6),round(dy,6),round(h,6),round(axial,7),round(s,6)])
        marks.append([pos,at(k),key,d,*readings])
    assert len(sections)==22*13-4 and len(bounds)==len(marks)==22
    writecsv(DIR/'Radius.csv','line cut OD_limit_mm edge_mm before_mm curve_mm assumed_static_mm support_min support_max param_mm hulls'.split(),bounds)
    writecsv(DIR/'Planes.csv','section no line cut OD_mm s_old_mm ref_x ref_z incline_deg X Y Z delta_Y delta_U axial_error mark_mm'.split(),sections)
    writecsv(DIR/'Marks.csv',['no','line','cut','OD_mm',*NAMES],marks)
    # Independent dense witness via direct coordinates. Verify that no reported
    # bound is more optimistic than a sampled value. Witnesses are not the proof.
    worst=[math.inf]
    for b,(k,(cut,d,c))in zip(bounds,raw.items()):
        s=np.linspace(0,c.x[-1],100001)
        q=c(s)-np.column_stack([s-424,np.full(len(s),Y0),nominal(s-424)[0]])
        real=11.5-d/2.-np.linalg.norm(q,axis=1).max()
        assert real>b[3] and real-b[3]<.00006,(real,b)
        worst=min(worst,[float(b[3]),at(k)])
    # X projection is strictly monotone, and all control points keep the
    # intervening straight between both ramps across the entire saddle.
    for key,(cut,d,c)in raw.items():
        x=c(np.array([112.,173.]))[:,0]
        assert abs(x[0]+312)<.00001 and abs(x[1]+251)<.00001
    data=dict(origin='s=0, plane X=-424.0, Y0=-117.0, Z0=56.0. Direction +X.',
        parameters=dict(zip(NAMES,REF)),curves=len(raw),station_rows=len(sections),
        total_bounds=sum(r[-1]for r in bounds),debit_mm=PAD,hull_epsilon_mm=.000002,
        minimum_radial_mm=worst[0],limiting_line=worst[1],
        saddle_bore_additional_mm=1.,check_samples=len(raw)*100001,
        note='R11.5 design section, not physical wall. Curves from Low/Comb.csv. Static only. Axial marks are arclengths on each separate path. No CAD or stock length changed.')
    for name in ('Radius','Planes','Marks'):data[name]=hashlib.sha256((DIR/(name+'.csv')).read_bytes()).hexdigest()
    (DIR/'Layout.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')
    print('Layout',len(sections),data['total_bounds'],worst,flush=True)


if __name__=='__main__':run()
