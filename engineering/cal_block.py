"""Symmetric verification loads and adjustable counterplates for P11 (R1).

Each build is an alternative, centred on the P02 grip at Z=0. No test weight
shares a run with the parts bin. The mounting face of P01 is Z=-22 mm.
"""
from itertools import combinations
import csv,json,zipfile
from .geometry import *
from .assembly import assembly
from .validation import bolt_check,internal
from .export import export_step,writecsv,OUT
from .grip import overlap
from a350.vision import write

D=OUT/'Options'
VER=OUT.parent/'verification'
WEIGHTS={'P14':6,'P15':2,'P16':8}
FIXED=('P01','P02','P01.01','P01.02')
VARIANTS={'P11':('box',1),'P11-2':('box',2),'P11-3':('box',3),'P11-4':('box',4),
          '100g':('test',1),'200g':('test',2),'300g':('test',3)}
def pieces():
    plates=[]
    for code,desc,metal,thickness,note in [
      ('P14','对称试重条','SUS304',8.,
       '8±0.02。每条 49.95 到 50.00 g，按称量修整 Ø8 盲窝。每层前后各一条。'),
      ('P15','试重压板','6061-T6',2.,'每叠最上层放一片，M3 螺钉按层数换长，板厚 2±0.03。')]:
        a=Part(code,desc,plate(69.,12.,thickness,2.),metal,STEEL if code=='P14'else 'C9A359','CNC',note)
        a.drill([(-16.,0.),(16.,0.)],3.5)
        if code=='P14':
            a.drill((0.,0.),8.,depth=2.8,note='先称后修；开窝向上，保留底厚 ≥ 4')
            assert 49.95<=a.data[3]*1000<=50.
        plates.append(a)
    p=Part('P16','小件盒平衡片',plate(24,10,6,1.8),'SUS304','8591A3','CNC',
      '只配 P11。从一对起，按实测总成重心调整。每层前后各一片，最多四层。片厚 6±0.02。')
    p.drill([(-8.,0.),(8.,0.)],3.5)
    return {a.code:a for a in [*plates,p]}

def variant(old,name,p=None):
    k,j=VARIANTS[name];p=p or pieces()
    keep=[*FIXED]
    if k=='box':keep.extend(['P11','P12',*[f'P12.{n:02}'for n in range(1,5)]])
    b=Assembly();b.stage='08'
    b.items={a:old.items[a]for a in keep}
    b.screws=[d.copy()for d in old.screws if d['id']in keep]
    b.parts={a.part.code:a.part for a in b.items.values()}
    def add(c,key,x,y,z):
        return b.put(p[c],'loadT1',offset(x,y,z),c+'-'+key)
    for sign,side in [(-1,'F'),(1,'B')]:
        y=23.*sign
        if k=='test':
            for n in range(j):add('P14',side+str(n+1),0,y,-22+8*n)
            top=add('P15',side,0,y,-22+8*j)
            grip=8*j+2
        else:
            for n in range(j):top=add('P16',side+str(n+1),-24,y,-22+6*n)
            grip=6*j
        b.bolts(top,[0,1],3,grip+4,'P01',grip=grip,limit=5.,note='调整后查螺钉端面距底面余量')
    return b

def revised(full,name):
    new=variant(full,name)
    b=Assembly()
    b.items={k:a for k,a in full.items.items()if a.group!='loadT1'}
    b.screws=[x.copy()for x in full.screws if x['id']in b.items]+new.screws
    b.items.update(new.items)
    b.parts={i.part.code:i.part for i in b.items.values()}
    return b
def weight(b):
    mass=sum(i.part.data[3]for i in b.items.values())
    cg=sum(i.part.data[3]*(i.T@np.r_[i.part.data[1],1.])[:3]for i in b.items.values())/mass
    return mass*1000,cg
def stock(p):
    for stem,idx in [('Parts',0),('Drilling',1)]:
        with (OUT/(stem+'.csv')).open(encoding='utf-8-sig') as f:header=next(csv.reader(f))
        rows=[]
        for c,a in p.items():
            num=WEIGHTS[c];v,_,bb,m=a.data
            if idx==0:
                rows.append([c,a.desc,num,a.method,a.material,*np.ptp(bb,axis=0).round(5),round(1e3*m,3),
                    round(1e3*num*m,3),' ; '.join(c+'-'+str(k+1)for k in range(num)),a.note])
            else:
                for i,h in enumerate(a.holes,1):
                    rows.append([c,i,*h.p,*h.normal,h.diameter,h.depth,'','通'if h.through else'盲','','',h.note])
        writecsv(D/(stem+'.csv'),header,rows)
def jobs(b):
    F={'loadT1':I}
    checks=bolt_check(b,F)
    assert not internal(b)
    solids={k:move(a.part.solid,a.T)for k,a in b.items.items()}
    count=0
    for (ka,a),(kb,c)in combinations(solids.items(),2):
        count+=1;v=overlap(a,c)
        assert v<=.00001,(ka,kb,v)
    for row in checks:
        if row['target']=='P01'and row['base']!='P12':
            assert abs(row['engagement']-4)<.00001
    return checks,count

def main():
    D.mkdir(parents=True,exist_ok=True)
    p=pieces();stock(p)
    old=assembly()
    rep=[];totals=[];placed=[];fix=[];values=[];fits=[]
    for k,a in p.items():rep.append(export_step([(k,a.solid,a.color)],D/'STEP'/(k+'.step')))
    for name,(kind,n)in VARIANTS.items():
        b=variant(old,name,p)
        checks,cnt=jobs(b)
        m,cg=weight(b)
        assert m<409.3 and abs(cg[1])<.0001
        net=2*n*p['P14'].data[3]*1e3 if kind=='test'else 0.
        ideal=0. if kind=='test'else -m*cg[0]/24.
        if kind=='test':
            assert 99.9*n<=net<=100.*n
            assert np.max(abs(cg[:2]))<.0001
        plan=checks[-1]
        level=round((cg[0]*m+24*max(0,ideal))/(m+max(0,ideal)),4)
        assert abs(level)<.3
        totals.append([name,n,round(net,3),int(plan['length']),plan['grip'],plan['engagement'],
             5.-plan['engagement'],round(m,3),*cg.round(4),round(ideal,3),cnt])
        rows=[]
        for id,a in b.items.items():
            placed.append([name,id,a.part.code,round(a.part.data[3]*1e3,5),*a.T[:3].round(6).ravel()])
            rows.append((id,move(a.part.solid,a.T),a.part.color))
        for h in checks:fix.append([name,*h.values()])
        for k in sorted(b.parts):values.append([name,k,sum(i.part.code==k for i in b.items.values())])
        rep.append(export_step(rows,D/f'Carrier-{name}.step'))
        print(name,round(m,4),cg.round(5),round(ideal,3),cnt,flush=True)
    writecsv(D/'Levels.csv','variant pair_count test_g M3_L_mm grip_mm engagement_mm floor_margin_mm gross_g cgX_mm cgY_mm cgZ_mm balance_at_X24_g tested_pairs'.split(),totals)
    writecsv(D/'Configurations.csv',['variant','instance','part','mass_g']+[f'T{i}{j}'for i in range(3)for j in range(4)],placed)
    writecsv(D/'Fasteners.csv',['variant',*checks[0].keys()],fix)
    writecsv(D/'VariantBOM.csv',['variant','part','qty'],values)
    writecsv(D/'StepReadback.csv','file instances solids CAD_mm3 STEP_mm3 status'.split(),rep)
    print(len(rep),'STEP',sum(x[-1]for x in totals),'pairs')
if __name__=='__main__':main()
