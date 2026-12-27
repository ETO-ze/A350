"""Substitute deadweights for the P11 bin. They never add on top of it."""
import csv,math
import numpy as np
from itertools import combinations
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from .export import export_step,writecsv,OUT
from .projection import read_step
from .geometry import Part,plate,props,bbox,pairs,socket,move,op,cut,cyl
from a350.kinematics import offset

D=OUT/'Options'
TH=4.15
RHO=18.0       # g/cm³ typical for ET95. Trim each part by weighing.
def weight():
    p=Part('P13','分级试重片','', 'ET95','858998','CNC',
       '单片厚 4.15±0.01，孔 05 平底。称重修深至 99.90 至 100.00 g。换下 P11，每组用 1 至 3 片。')
    p.raw=plate(26,56,TH,3)
    p.drill(pairs(8,23),3.5)
    p.drill((0.,0.),18.,depth=1.17,note='平底，深度随实重微调')
    p.weight=props(p.solid)[0]*RHO/1.e6
    assert 99.90<=p.weight*1000<=100.
    return p
def data(file):
    with (OUT/file).open(encoding='utf-8-sig')as f:return list(csv.reader(f))
def set_up():
    p=weight()
    parts=data('Parts.csv')
    holes=data('Drilling.csv')
    b=OUT/'STEP'
    stocks=[r for r in parts[1:]if r[0]in ('P01','P02','P11','P12')]
    shapes={r[0]:read_step(b/(r[0]+'.step'))for r in stocks}
    masses={r[0]:float(r[8]) for r in stocks}
    abc=[r for r in data('Transforms.csv')[1:]if r[2]=='loadT1']
    assert len(abc)==10
    frames={row[0]:np.vstack([np.array(row[4:],float).reshape(3,4),[0.,0.,0.,1.]])for row in abc}
    pd=[r for r in holes[1:] if r[0]=='P12']
    assert [tuple(map(float,r[2:4])) for r in pd]==[h.p[:2]for h in p.holes[:4]]
    assert np.allclose(frames['P11'],offset(24,0,-22))
    assert np.allclose(frames['P12'],offset(24,0,-9.5))
    assert np.max(abs(bbox(shapes['P11'])-np.array([[-13,-28,0],[13,28,12.5]])))<.001
    assert abs(props(cut(p.solid,plate(26,56,12.5,3)))[0])<1.e-5
    assert 3*(TH+.01)<12.5
    assert 300/((21*36-(4-math.pi)*2**2)*10.5/1000)>35.
    return p,parts,holes,frames,shapes,masses
def main():
    p,parts,holes,T,S,M=set_up()
    report=[];combo=[];placement=[]
    h=[]
    for i,a in enumerate(p.holes,1):
        h.append((p.code,i,*a.p,*a.normal,a.diameter,a.depth,'','通'if a.through else'盲','','',a.note))
    writecsv(D/'Drilling.csv',holes[0],h)
    writecsv(D/'Parts.csv',parts[0],[[p.code,p.desc,3,p.method,p.material,26,56,TH,round(p.weight*1000,3),
       round(p.weight*3000,3),'P13-1 ; P13-2 ; P13-3',p.note]])
    report.append(export_step([('P13',p.solid,p.color)],D/'STEP/P13.step'))
    for n,L in enumerate((18,10,14,18)):
        label=('P11'if not n else f'{n}00g')
        pack=[]
        def put(name,code,a,F,m,c='828a91'):
            pack.append((name,move(a,F),c,m))
            placement.append((label,name,code,round(m,4),*np.round(F[:3].ravel(),6)))
        for code in ('P01','P02'):put(code,code,S[code],T[code],M[code],'28627a'if code=='P01'else'bfc4ca')
        for j in range(2):
            name='P01.0'+str(j+1);b=socket(3,8)
            put(name,b.code,b.solid,T[name],b.data[3]*1000,'404951')
        if n==0:put('P11','P11',S['P11'],T['P11'],M['P11'],'323841')
        else:
            for j in range(n):
                put(f'P13-{j+1}','P13',p.solid,T['P11']@offset(z=j*TH),p.weight*1000)
        z=TH*n if n else 12.5
        F=offset(z=z-12.5)
        put('P12','P12',S['P12'],F@T['P12'],M['P12'],'bad1d4')
        for j in range(4):
            name='P12.0'+str(j+1);b=socket(3,L)
            mat=F@T[name]
            assert np.linalg.norm(mat[:2,3]-p.holes[j].p[:2]-np.array([24.,0.]))<1.e-5
            put(name,b.code,b.solid,mat,b.data[3]*1000,'404951')
            assert 3.5-1.e-6<=-22-(mat[2,3]-L)<=3.9
        pairs_n=0
        for (u,a,*_),(v,b,*_)in combinations(pack,2):
            pairs_n+=1
            if abs(props(op(BRepAlgoAPI_Common,a,b))[0])>.00001:raise ValueError((u,v))
        m=sum(i[3]for i in pack)
        cog=sum(i[3]*props(i[1])[1]for i in pack)/m
        assert m<409.4
        if not n:assert abs(m-109.3)<.12
        combo.append([label,n,round(p.weight*1000*n,3),L,round(z+2,3),round(L-z-2,3),
         round(7+z-L,3),round(m,3),*cog.round(3),round(9.80665*m*cog[0]/1.e6,4),pairs_n])
        report.append(export_step([i[:3]for i in pack],D/f'Carrier-{label}.step'))
    writecsv(D/'Levels.csv','variant P13_count test_g M3_L_mm grip_mm engagement_mm floor_margin_mm gross_g cgX_mm cgY_mm cgZ_mm upright_eccentric_Nm tested_pairs'.split(),combo)
    writecsv(D/'Configurations.csv',['variant','instance','part','mass_g']+[f'T{i}{j}'for i in range(3)for j in range(4)],placement)
    writecsv(D/'StepReadback.csv','file instances solids CAD_mm3 STEP_mm3 status'.split(),report)
    print(len(report),'STEP',sum(x[-1]for x in combo),'pairs')
if __name__=='__main__': main()
