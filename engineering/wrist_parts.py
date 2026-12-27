"""Local customer geometry, first article checks and supplier clearance RFQ.

Use A61 front centre as the coordinate origin for the supplier. No supplier
pressure part is issued here. All STEP files carry geometry in millimetres.
"""
from .geometry import *
from .wrist import nominal,spaces,BOLT,LUG,w
from .station import build_station
from .validation import state,bolt_check,overlap,internal
from .export import export_step,export_stl,writecsv
from .projection import read_step
from .tooling import SIP_HOLES,QC_HOLES
from .utility import radial
from a350 import spec as s
from a350.vision import write
from a350.kinematics import vertical
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from itertools import combinations
from pathlib import Path
from collections import Counter
import json,csv
from .arm_loom import reference
from .assembly import carrying

D=s.ROOT/'mechanical'/'Interface'
RF=D/'RFQ'
T=offset(y=-s.HUB)
def save(stem,headers,rows,d=D):
    writecsv(d/(stem+'.csv'),headers.split(),rows)

def distance(x,y):
    m=BRepExtrema_DistShapeShape(x,y)
    if not m.IsDone():raise ValueError('minimum distance')
    return float(m.Value())
def common(x,y):
    return abs(props(op(BRepAlgoAPI_Common,x,y))[0])
def get(a,name):
    i=a.items[name]
    return move(i.part.solid,i.T)
def channels():
    # Camera convention for the order sheet is +u right, +v up. The
    # station d ordinate is included independently of Y for hand inspection.
    for n,u,v in [('AR',-26.,0.),('AD',26.,0.)]:
        yield [n,'A61',u,v,99.,'D3 H7 x 4','round' if n=='AR'else'diamond']
    for j,(u,v)in enumerate(SIP_HOLES,1):
        yield ['AM'+str(j),'A61',u,v,99.,'M4 x 0.7','6.4 target / 7 max']
    for j,(u,v)in enumerate(QC_HOLES,1):
        yield ['TM'+str(j),'M02',u,v,159.5,'D5.5 / CB9.6 x 6.55','M5 x 16 / 7.50-8.00 engagement']
    yield ['TP','M03',0.,0.,159.5,'D25 g6','2.2 nose']
    yield ['TD','M02',0.,-20.,159.5,'D3 g6','3.0 pin']
    for n,theta,h in [('LOCK',25.,5.),('UNLOCK',-25.,5.),('3',-65.,10.5),('4',65.,10.5),('5',90.,w.PORT5)]:
        u,d,v=radial(theta,25,s.SEAM-h)[:3,3]
        yield ['MC-'+n,'MC',u,v,d,'M5 x 0.8',f'{theta:+g} deg / confirm offset']
        if n.isdigit():yield ['TC-'+n,'T1' if n=='5'else'T2',u,v,s.SEAM+10.,'M5 x 0.8',f'{theta:+g} deg / confirm offset']
    for a in w.LEADS:
        yield [a.switch,'SQ',a.nodes[0][0],0.,a.exit_d,'lead','request / verify order']
        yield [a.tag,'SQ',w.PLUG_U,w.PLUG_HI,a.plug_d,'D12 x 48','incl. backshell / toward -Z']
    for k,d in [('EM',-8.6),('ET',8.6)]:
        yield [k,'M8',0.,-69.90,s.SEAM+d,'D14 x 34','nominal axis / confirm']
def customer(A):
    # Bench solids stay in the same frame as the seated tool. J6 fasteners
    # are included, pressure parts and SQ dowels remain supplier-owned.
    groups={k:[] for k in ('Robot','T1','T2','Rack1','Rack2','Umbilical','Tail1','Fitting','NoGo','Gauges')}
    for name,i in A.items.items():
        key='';M=T
        if i.group=='6':
            if name.startswith('MC-'):key='Fitting'
            elif name in ('M01','QC-M','M8M','SIP-P1','SIP-P2'):continue
            elif name.startswith('QS-')or name=='M8-cable-main':key='Umbilical'
            else:key='Robot'
        elif i.group in ('L','R','T1','T2'):
            if name.endswith(('-QC','-M8')):continue
            # Installed grips and their hoses/fittings are client parts.
            key='T2' if i.group=='T2'else'T1'
        elif i.group=='0' and name[:2]in s.DOCKS and name[2]=='-':
            key='Rack'+name[1]
            M=T@np.linalg.inv(vertical(s.DOCKS[name[:2]]))
        if key:
            groups[key].append((name+'_'+i.part.code,move(i.part.solid,M@i.T),i.part.color))
    _,wires,_=reference(w.paths)
    F=carrying()
    for n,b,c in wires:
        if n in ('P6','EM','SL7','SL8')or n.startswith('AH'):key,frame='Umbilical','6'
        elif n in ('ET','DSC','DSO'):key,frame='Tail1','T1'
        else:continue
        groups[key].append((n,move(b,T@np.linalg.inv(F[frame])),c))
    for n,b in spaces():groups['NoGo'].append((n,move(b,T),'ea6b3a'))
    # Cylinders model actual bolt shank diameters instead of tap-drill
    # diameters in the length passing through the customer's clearance holes.
    for j,(u,v)in enumerate(SIP_HOLES,1):
        groups['Gauges'].append((f'M4-{j}',move(cyl(2.,0.,18.6),offset(u,0.,v)@rx(-90.)),BRASS))
    for j,(u,v)in enumerate(QC_HOLES,1):
        groups['Gauges'].append((f'M5-{j}',move(cyl(2.5,0.,8.25),offset(u,60.5,v)@rx(-90.)),BRASS))
    return groups
def contacts(aa,bb):
    conflicts=[]
    for n,x,*_ in aa:
        a=bbox(x)
        for k,y,*_ in bb:
            b=bbox(y)
            if np.any(np.minimum(a[1],b[1])-np.maximum(a[0],b[0])<1.e-5):continue
            gap=common(x,y)
            if gap>1.e-3:conflicts.append([n,k,round(gap,5)])
    return conflicts
def parts(A,readback):
    codes=['A62Q','Q61','Q62','Q63','QN3','SH3-12','SH3-22']
    holes=[];out=[];printed=[]
    for code in codes:
        p=A.parts[code];sh=p.solid
        included=[i for i in A.items.values()if i.part.code==code and (i.name.startswith('Q')or i.name=='A62')]
        n=len(included)
        assert n>0
        v,c,b,m=p.data
        out.append([code,n,p.desc,p.method,p.material,*np.ptp(b,axis=0).round(4),
                 round(m*1000,4),round(m*n*1000,4),' '.join(i.name for i in included),p.note])
        if not p.custom:continue
        readback.append(export_step([(code,sh,p.color)],D/'STEP'/(code+'.step')))
        for j,h in enumerate(p.holes,1):
            holes.append([code,j,*np.round(h.p,6),*h.normal,h.diameter,h.depth,
              f'M{h.tap:g}'if h.tap else '','通' if h.through else '盲',h.note])
        if p.method not in ('SLS','FDM'):continue
        R=offset(*-b[0])
        cp=Part(p.code,p.desc,move(sh,R),p.material,p.color,p.method)
        dest=D/'STL'/(code+'.stl');dest.parent.mkdir(exist_ok=True)
        ct,vv=export_stl(cp,dest)
        printed.append([code,n,*(-b[0]).round(4),ct,round(v,4),round(vv,4),'PASS'])
    save('Changes','件号 数量 名称 工序 材料 长X 宽Y 高Z 单重_g 合计_g 位号 配作',out)
    save('Drill','件号 序号 X Y Z 法向X 法向Y 法向Z 孔底直径 钻深 螺纹 贯通 说明',holes)
    save('PrintReadback','part qty shift_X shift_Y shift_Z triangles CAD_mm3 STL_mm3 closed',printed)
    assert sum(r[1]for r in out)==13
    return round(sum(r[9]for r in out),4)
def vendor_models(A,groups,readback):
    rows=[]
    for name,data in groups.items():
        assert data
        check=export_step(data,RF/(name+'.step'))
        readback.append(check)
        for code,sh,col in data:
            b=bbox(sh).flatten();rows.append([name,code,*b.round(5),round(props(sh)[0],4)])
    save('Index','assembly instance Xmin Ymin Zmin Xmax Ymax Zmax mm3',rows,RF)
    save('Stations','feature side X_u Y Z_v d entry situation',
         [[k,m,*np.round([u,d-s.HUB,v,d],5),p,t]for k,m,u,v,d,p,t in channels()],RF)
    # Verify the paired racks are placed relative to the tool, not world.
    for n in '12':
        q=[a for a in groups['Rack'+n]if '_D02' in a[0]]
        assert len(q)==2
        c=np.array([np.mean(bbox(a[1]),axis=0)for a in q])
        assert np.allclose(c[:,[0,2]],[[-46.,-10.],[46.,-10.]])
        assert not contacts(groups['Rack'+n],groups['T'+n])
    for ix in ('Robot','T1','T2'):
        assert not contacts(groups['Gauges'],[i for i in groups[ix]if '_SH'not in i[0]])
    return len(rows)
def clearances(A,old):
    targets=['M8M','MC-3','MC-4','MC-5','MC-LOCK','MC-UNLOCK']
    a=get(A,'M01')
    h=old['M01']
    solids={k:get(A,k)for k in targets}
    lines=[]
    for key,shape in solids.items():
        d1=distance(h,old[key]);d2=distance(h,shape);d3=distance(a,shape)
        assert d3>=.9999,(key,d3)
        lines.append(['M01',key,round(d1,4),round(d2,4),round(d3,4)])
    ext=[]
    for sign in (-1.,1.):
        for u in np.arange(0.,10.01,2.):
            delta=sign*u
            d=distance(a,move(solids['M8M'],offset(x=delta)))
            assert d>=.9999,(delta,d)
            ext.append(round(d,4))
    for k,l in [('M8-cable-main','T1-M8-tail'),('MC-4','MC-5'),
        ('Q61','M8M'),('A62','M8M'),('Q61','M01'),('Q62','AT1'),('Q61','AT1')]:
        lines.append([k,l,'','',round(distance(get(A,k),get(A,l)),4)])
    save('Clearance','固定件 邻件 P1_mm Q1未退让_mm Q1请求包络_mm',lines)
    return lines,ext
def wrench(A):
    # Disassembly order. Separate the assembly state before M01 and the
    # closure operation with T1 nominally coupled. Check both sides of the
    # two M3 cross-bolts, including the handling space for a slim 5.5 spanner.
    rows=[]
    old=[(n,get(A,n))for n,i in A.items.items() if i.group in ('6','T1','L','R')]
    pre=[(n,b)for n,b in old if n.startswith(('J6','A6','K2','Q61'))]
    for j,(u,v)in enumerate(LUG,1):
        name=f'Q61.0{j}'
        drv=move(cyl(3.25,0.,90.),offset(u,95.,v)@rx(-90.))
        assert not contacts([('test',drv)],pre)
        block=contacts([('driver',drv)],old)
        rows.append([name,'+Y','D6.5 x 90','before M01',' '.join(c[1] for c in block)or 'clear'])
    for j,(d,v)in enumerate(BOLT,1):
        name=f'Q62.0{j}'
        drv=move(cyl(3.25,0.,90.),offset(107.5,d,v)@ry(90.))
        arm=box(82.95,85.5,d-5.5,d+5.5,v-5.,v+68.)
        # Clearance against the cable body and back shell included. The
        # corresponding nut, screw and the contact face are excluded.
        ignore={name,'QN3-'+str(j)}
        check=[(k,y)for k,y in old if k not in ignore]
        for n,sh,t in [('+X',drv,'D6.5 x 90'),('+Z',arm,'AF5.5 / W11 x 2.55')]:
            hits=contacts([('test',sh)],check)
            assert not hits,hits
            rows.append([name,n,t,'before tying tubes','clear'])
    for j,(u,v)in enumerate(SIP_HOLES,1):
        sh=move(cyl(2.75,0.,70.),offset(u,s.MASTER-1.8,v)@rx(-90.))
        free=[(k,y)for k,y in old if k in [z[0]for z in pre]or k=='M01']
        hits=contacts([('test',sh)],free)
        assert not hits,hits
        rows.append([f'M01.0{j}','+Y','D5.5 x 70','before master','OEM to confirm'])
    save('Tools','ref enter envelope stage after_mount',rows)
    return rows
def make():
    D.mkdir(exist_ok=True,parents=True)
    A=build_station()
    kg=A.parts['A62'].data[3]
    old={k:get(A,k)for k in A.items if k=='M01'or k.startswith('MC-')or k=='M8M'}
    nominal(A)
    lines,probes=clearances(A,old);print('gaps',lines,flush=True)
    r=wrench(A)
    b=bolt_check(A,state())
    assert len(b)==280
    check=Assembly()
    check.parts={k:A.parts[k]for k in ('A62Q','Q61','Q62','Q63')}
    assert not internal(check)
    for k,groups in [('T1',['6','T1','L','R']),('T2',['6','T2'])]:
        assert not overlap(A,state(tool=k),groups=groups)
    data=[]
    gross=parts(A,data);print('support',gross,kg,flush=True)
    groups=customer(A)
    count=vendor_models(A,groups,data)
    print('exchange',count,flush=True)
    save('StepReadback','file instances solids CAD_mm3 STEP_mm3 status',data)
    rows=[n for n in b if n['id'].startswith(('Q6','A62','K26','M01.','T1-S.','T2-S.'))]
    writecsv(D/'Fasteners.csv',list(rows[0]),[r.values()for r in rows])
    shaft=sum(A.items['QS-'+lead.switch].part.data[3] for lead in w.LEADS)*1000
    write(D/'Fit.json',dict(notes='Checks on outer envelopes. Positive volume criterion 0.001 mm3. Internal machining in the OEM plate is excluded. Weight of pair connectors requested, not measured.',
        support_kit_g=gross,replaced_A62_g=round(kg*1000,4),two_pairs_assumed_g=shaft,
        delta_g=round(gross+shaft-1000*kg,4),fastener_axes=len(b),clearance=lines,offset_probe_M8M_mm=probes,
        tools=len(r),customer_instances=count,errors=[]))
    print(len(data),'verified models',flush=True)
if __name__=='__main__':make()
