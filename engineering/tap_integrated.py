"""One assembled variant, no manual hiding of P1–P5, K17-2, M1 route or C01."""
import hashlib,json,zipfile
from .workcell import join,UNITS
from .integrated import TMP,geometry,assembly_rows,wires,carrying
from .export import export_step
from .tap_base import P
from a350.spec import ROOT
DEST=ROOT/'assembly'/'Routing'
def sources():
    TMP.mkdir(exist_ok=True,parents=True)
    for k in ('Arm','Dress'):
        f=TMP/(k+'.step')
        if not f.exists():
            rows=list(assembly_rows(geometry('C6'),carrying(),'C6')) if k=='Arm'else wires()
            print(export_step(rows,f,adaptive=(k=='Dress')),flush=True)
    z=ROOT/'wiring'/'Wrist'/'A350-Strands.step.zip'
    with zipfile.ZipFile(z)as packed:
        s=packed.read('A350-Strands.step')
    (TMP/'Trunk.step').write_bytes(s)
    assert hashlib.sha256((P/'Y11-Installed.step').read_bytes()).hexdigest()==json.loads((P/'Installed.json').read_bytes())['sha256']
    return {'Arm':(TMP/'Arm.step',512),'Dress':(TMP/'Dress.step',29),
        'Support':('support/A350-Support.step',194),**{k:UNITS[k]for k in ('DC','Air','Tubes','Field')},
        'Transfer':('wiring/Wrist/A350-Q1-Transfer.step',95),'P0':('wiring/Wrist/A350-P0.step',22),
        'Trunk':(TMP/'Trunk.step',22),'Y11':(P/'Y11-Installed.step',21)}
def main():
    DEST.mkdir(exist_ok=True,parents=True)
    data=sources()
    skip={'Arm':['K17-2_K17'],'Dress':['P1','P2','P3','P4','P5','M1'],'Support':['Through-P0'],'P0':['C01']}
    count=sum(n for _,n in data.values())-sum(len(x)for x in skip.values())
    assert count==2002
    note=' T1 +32 mm, C6, J1 breakout with ten leads. Other drive branches are envelopes. M01 is an axis marker.'
    result=join(data,'A350-Routing','A350-Q1C-Routing','R',DEST,'Readback.json',count,skip=skip,note=note)
    assert result['BB_mm']==json.loads((ROOT/'assembly'/'Q1C'/'Assembly.json').read_bytes())['BB_mm']
if __name__=='__main__':main()
