"""W01 assembly with all six motor branches resolved to the backshell faces."""
import hashlib,json,zipfile
from a350.spec import ROOT
from a350.vision import write
from . import tap_y21,tap_y22
from .tap_drive import FIRST,trunk,checked_arms,conductor_check,workfile
from .tap_base import TOP
from .tap_integrated import sources,TMP
from .workcell import join

DEST=ROOT/'assembly'/'Drive'
MODS=(*FIRST,tap_y21,tap_y22)
def data():
    units=sources()
    skip={'Arm':['K17-2_K17','K19_K19','K16_K16'],
          'Dress':['P1','P2','P3','P4','P5','M1','M2V','M2D','M3','M4','M5','M6'],
          'Support':['Through-P0'],'P0':['C01'],'Trunk':[]}
    for name in ('Bus1','Y21'):
        folder=TOP/name
        d=json.loads((folder/'Match.json').read_bytes())
        src=folder/d['archive']
        assert hashlib.sha256(src.read_bytes()).hexdigest()==d['sha256']
        with zipfile.ZipFile(src)as z:
            f=TMP/src.stem
            assert z.namelist()==[f.name]
            f.write_bytes(z.read(f.name))
        units[name+'-Trunk']=(f,d['items'])
        skip['Trunk'].extend(d['replacement'])
    assert len(set(skip['Trunk']))==len(skip['Trunk'])==10
    for m in MODS:
        f=workfile(m)
        rec=json.loads((m.P/'Installed.json').read_bytes())
        assert hashlib.sha256(f.read_bytes()).hexdigest()==rec['sha256']
        units[m.P.name]=(f,rec['inserted'])
    return units,skip
def backbone():
    DEST.mkdir(exist_ok=True,parents=True)
    wires=trunk(MODS)
    extra=checked_arms(MODS)
    check=conductor_check(MODS,wires,extra,DEST)
    assert (check['parts'],check['pairs'],check['interfaces'])==(55,1485,29)
    write(DEST/'Match.json',dict(**check,
        scope='22 arm paths and 33 branches from M2 to M6, with Y12, Y21 and Y22. W01 static setting. Y11 and its P0 transition checked in the base set. No full-motion clearance claim.'))
    print(check,flush=True)
def build():
    DEST.mkdir(exist_ok=True,parents=True)
    units,skip=data()
    count=sum(v[1]for v in units.values())-sum(len(x)for x in skip.values())
    assert count==2054,count
    note=' T1 +32 mm, C6. External M1 to M6 wires end at connector envelopes. M01 is an axis marker. No tool changer internals.'
    stats=join(units,'A350-Drive','A350-Drive-C6','D',DEST,'Readback.json',count,skip=skip,note=note)
    assert stats['BB_mm']==json.loads((ROOT/'assembly'/'Q1C'/'Assembly.json').read_bytes())['BB_mm']
    previous=json.loads((ROOT/'assembly'/'Routing'/'Readback.json').read_bytes())
    for name in previous['inputs']:
        # STEP header timestamps may vary. Compare all unchanged stored artifacts.
        if name not in ('Arm','Dress'):assert previous['inputs'][name]==stats['inputs'][name],name
if __name__=='__main__':
    import sys
    if len(sys.argv)==1 or 'check'in sys.argv:backbone()
    if len(sys.argv)==1 or 'build'in sys.argv:build()
