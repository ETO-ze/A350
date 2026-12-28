"""One interface datum. The distributed model never contains a modified M01.

For the whole station, retain only a clearly named axial marker between A61
and the purchased master. The actual order-specific pressure body, switch
tails and mating connectors must be checked against the supplier response.
"""
from .geometry import Part,Assembly,cyl,move,offset,bbox,props,sub,np
from .wrist import nominal
from .station import build_station
from .pcb_carrier import change
from .cal_block import revised,VARIANTS
from .cassette import station
from .c6_optics import place,redraw
from .reach_motion import HOLES
from .light_kit import plan,camera_ends,allowance
from .reactions import fit
from .assembly import carrying
from .validation import state,bolt_check
from .export import writecsv,export_step
from .b99_checks import tag
from a350 import spec,flex,fan
from a350.vision import write,read
from pathlib import Path
from collections import Counter
import sys

ROOT=spec.ROOT
D=ROOT/'assembly'/'Q1C'
TMP=ROOT/'build'/'integrated'
NAMES=(*VARIANTS,'B99-S2','B99-FIO','C6')
MARKER='M01-AXIS-ONLY'
def geometry(profile='C6',*,ends=True):
    if profile=='C6':A=station(q1=False)
    elif profile in VARIANTS:A=revised(build_station(),profile)
    elif profile in ('B99-S2','B99-FIO'):A=change(build_station(),profile.split('-')[1])
    else:raise ValueError(profile)
    nominal(A,relieve=False)
    # Preserve the factory interface and mass at their datum. Do not show
    # port reliefs, internal seat, a drill pattern, or a machineable adapter.
    p=A.parts.pop('M01')
    ref=Part(MARKER,'M01 轴向占位，外形待原厂',cyl(22.,0.,24.4),p.material,'D0A04A','示意',
        '只标原厂组件的轴向位置。省略外周、接口和安装结构。不可制造或据此验间隙。',p.weight)
    A.parts[MARKER]=ref;A.items['M01'].part=ref
    A.stage='08';fit(A,.35)
    hooks=[x for x in A.screws if x['base'].startswith('hook-')]
    assert len(hooks)==4
    for x in hooks:
        assert (x['m'],x['length'],x['grip'])==(3,10,6)
        x.update(grip=6.35,engagement=3.65,note='两侧各垫 0.35 的示例。按 R1 修配并复测。')
    place(A)
    plate=A.parts.pop('W01')
    plate.code='W01E';plate.desc='工位基准台面，附 R350 试验位'
    plate.drill(HOLES,tap=4,note='R350 试验位，复用左入料座')
    A.parts[plate.code]=plate
    assert len(plate.holes)==70
    assert len(A.items)==read(ROOT/'procurement'/'Check.json')['station_per_configuration'][profile]
    if ends:
        A.stage='13'
        for name,raw,color in [*camera_ends(True),('SM_CLEARANCE_ONLY',allowance(plan(True)[0]),'524F47')]:
            A.put(Part(name,'插头占位',raw,'包络',color,'示意','按最终配对端实物核外廓',0.))
    for a in A.items.values():
        if a.stage in ('B99','C6'):a.stage='08' if a.group=='loadT1'else'11'
        assert a.stage in [str(i).zfill(2)for i in range(1,14)],(a.name,a.stage)
    return A

def routes(q,F=None,n=10):
    return redraw(fan.overlay(flex.paths(q,F,n=n)),n)
def ids(k,profile):
    if profile in VARIANTS:return k
    return tag(k)
def brief(profile):
    A=geometry(profile)
    F=carrying()
    fast=bolt_check(A,F)
    assert len(fast)==len(A.screws)
    print(profile,len(A.items),len(A.parts),len(fast),max(b['axis_delta_mm'] for b in fast),flush=True)
    return A

def assembly_rows(A,F,profile):
    for k,item in A.items.items():
        yield ids(k,profile)+'_'+item.part.code,move(item.part.solid,item.world(F)),item.part.color
def wires():
    from .fan_step import local
    from .arm_loom import reference
    def get(q,F):return redraw(flex.paths(q,F))
    _,r,_=reference(get)
    F=carrying()
    # P6 is represented here by ten free forms. At the opposite end P0
    # is replaced as a separate group, including the bend under the deck.
    extra=[(k,move(v,F['6']),c)for k,v,c in local()]
    common=[(k,v,c)for k,v,c in r if k not in ('P0','P6','SL7','SL8','EM')and not k.startswith('AH')]
    assert len(common)==19 and len(extra)==10
    return common+extra
def issue():
    TMP.mkdir(exist_ok=True,parents=True);D.mkdir(exist_ok=True,parents=True)
    profile='C6'
    A=brief(profile)
    F=carrying()
    rows=list(assembly_rows(A,F,profile))
    assert len(rows)==512 and len(set(k for k,_,_ in rows))==512
    assert [k for k,_,_ in rows if k.startswith('M01_')]==['M01_'+MARKER]
    report=[export_step(rows,TMP/'Arm.step')]
    print(report[-1],flush=True)
    lines=wires()
    report.append(export_step(lines,TMP/'Dress.step',adaptive=True))
    print(report[-1],flush=True)
    writecsv(D/'Readback.csv','file instances solids CAD_mm3 STEP_mm3 status'.split(),report)
    coords=[]
    for k,t in A.items.items():
        T=t.world(F)
        coords.append([ids(k,profile),t.part.code,t.group,t.stage,t.part.desc,*T[:3].round(9).flatten()])
    writecsv(D/'Placement.csv',['id','part','frame','stage','名称',*['T%d%d'%(i,j)for i in range(3)for j in range(4)]],coords)
    data=bolt_check(A,F)
    keys='id base hole target part m length grip engagement projection_mm receiving_hole axis_delta_mm note'.split()
    assert all(k in data[0] for k in keys),list(data[0])
    for row in data:
        for k in ('id','base','target'):row[k]=ids(row[k],profile)
    writecsv(D/'Fasteners.csv',keys,[[x[k] for k in keys] for x in data])
    write(D/'Datum.json',dict(fixture=profile,lift_mm=32.,plate='W01E',mast='V02E',arm='Q1-C',
        master=MARKER,shims_example_mm=[.35,.35],frame_T={k:v.round(10).tolist()for k,v in F.items()},
        note='Output instance matrices are local to world. The frame column identifies the moving group only. Do not apply its transformation twice.'))
def pack():
    from .workcell import join,UNITS
    units={'Arm':(TMP/'Arm.step',512),'Dress':(TMP/'Dress.step',29),
       'Support':('support/A350-Support.step',194),**{k:UNITS[k]for k in ('DC','Air','Tubes','Field')},
       'Transfer':('wiring/Wrist/A350-Q1-Transfer.step',95),'P0':('wiring/Wrist/A350-P0.step',22)}
    expected=sum(n for _,n in units.values())-1
    assert expected==1967,expected
    return join(units,'A350-Q1C','A350-Q1C-C6','Q1C',D,'Assembly.json',expected,
           skip={'Support':['Through-P0']},note=' 509 top instances plus three connector volumes. M01 axial marker only. C6 dressed at a 32 mm lift. P0 split into 22 paths. Terminal and inlet volumes are for layout. No Y splice internals.')
if __name__=='__main__':
    for item in sys.argv[1:]or ['issue','pack']:
        if item=='issue':issue()
        elif item=='pack':pack()
        else:brief(item)
