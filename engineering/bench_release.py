"""Collect a verified, offline C6 assembly package. Does not access GitHub."""
from pathlib import Path
import csv,hashlib,json,io,zipfile,sys,tempfile,subprocess
from .station_order import ROOT,DR,digest
from .bench_book import BENCH,TMP,OUT
from a350 import handbook as bench

ARCH=TMP/'A350-C6-Bench.zip'
PICK={
    'assembly/Drive':'A350-Drive.step.zip *.csv Readback.json',
    'assembly/Drive/Loads':'Batches.csv Elbow.csv R350.csv Payload.csv Torque.csv',
    'assembly/Drive/Pins':'A350-Tray.pdf *.csv',
    'assembly/Drive/Panel':'*.csv',
    'assembly/Drive/Stages':'*.csv *.step A350-Stage-Scale.pdf *.json',
    'assembly/Drive/Screws':'*.csv A350-Drive-Bags.pdf',
    'assembly/Drive/Bench':'Pages.csv Redirect.csv Checks.json Finder.json.gz Finder.json',
    'assembly/Q1C':'PointCheck.csv',
    'procurement/Drive':'A350-Drive.xlsx Trace.csv RFQ.csv Variants.csv Lots.csv',
    'fabrication/Drive':'Holes.csv Parts.csv Cut.csv Files.csv',
    'wiring':'*.csv',
    'wiring/Cabinet':('A350-Cabinet-Tags.pdf TagData.csv Panel-Holes.csv Panel-Items.csv Panel-Screws.csv '
                      'ContactTest.csv Continuity.csv Unused.csv Bonding.csv X51.csv CR4-Witness.csv DIN.csv '
                      'Runs.csv Terminals.csv TubePath.csv TubeGeometry.csv Links.csv'),
    'wiring/Wrist':('P0.csv Leads.csv Paths.csv Tools.csv Duct-Fill.csv Termination.csv Form.csv FanJig.csv '
                    'FanShape.csv TrunkRecord.csv Hangers.csv FanIndex.csv K26Arc.csv K26Marks.csv'),
    'wiring/Rack':'Transforms.csv',
    'wiring/Light':'Record.csv',
    'enclosure':'*.step Transforms.csv CableExits.csv Drilling.csv Fasteners.csv HarnessPaths.csv Parts.csv',
    'support':'PanelRecord.csv Drill.csv Locations.csv SHS.csv Seats.csv Anchors.csv',
    'mechanical/C6':'A350-C6-Labels.pdf Record.csv Drilling.csv',
    'mechanical/Grip':'Record.csv',
    'mechanical/Beam':'A350-GB7.pdf A350-GB-Camera.pdf Checks.csv Marks.csv Parts.csv *.dxf',
    'mechanical/Datum/Forms':'*.csv',
    'mechanical/Datum':'Fasteners.csv Pairs.csv Probe.csv',
    'mechanical/Interface/RFQ':'Return.csv',
    'mechanical/Interface/Dock':'Batch.csv Pairing.csv Kit.csv JG1-Mark.dxf',
    'hardware/MT4/Test':'*.csv Labels.pdf',
    'vision':'A350-Targets.pdf Holdout.template.csv'
}
for tap in ('Y11','Y12','M3','Y21','Y22'):
    PICK['wiring/Taps/'+tap]='Joins.csv Knots.csv Poles.csv'+(' Jig.csv'if tap in ('Y21','Y22')else'')
for board in ('S2','FIO','MT4'):
    PICK['hardware/'+board]=('*.eprj3 pcb/*.epcb2 sch/*/*.esch2 sch/*/*.ecfg sch/*/*.evar '
        'Fabrication/*.zip Fabrication/*.ipc Assembly/*.csv Documents/*.pdf Documents/*.csv Mechanical/*.csv')
PICK['hardware/S2']+=' Assembly/Assembly-Map.pdf Mechanical/Mounting-1to1.pdf Mechanical/Mounting-mm.dxf'
PICK['hardware/MT4']+=' Mechanical/*.step Mechanical/MTB.stl'

def verify_sources():
    meta=json.loads((BENCH/'Checks.json').read_bytes())
    assert digest(OUT)==meta['sha256']
    for name,h in meta['source_sha256'].items():assert digest(ROOT/name)==h,name
    idx=bench.Desk()
    assert idx.stats['manual_sha256']==meta['sha256']
    return meta

def selection():
    files={OUT.name:OUT,'00-Start.txt':BENCH/'00-Start.txt','bench.py':ROOT/'a350/handbook.py'}
    for sub,pattern in PICK.items():
        for mask in pattern.split():
            matches=sorted((ROOT/sub).glob(mask))
            assert matches,(sub,mask)
            for f in matches:
                name=f.relative_to(ROOT).as_posix()
                assert f.is_file()and not f.is_symlink()and name not in files and f.is_relative_to(ROOT)
                files[name]=f
    assert len(files)==len(set(k.lower()for k in files))
    tracked=set(subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().strip('\0').split('\0'))
    absent=[p.relative_to(ROOT).as_posix()for p in files.values()if p!=OUT and p.relative_to(ROOT).as_posix()not in tracked]
    assert all(v.startswith('assembly/Drive/Bench/')or v=='a350/handbook.py'for v in absent),absent
    return files

def dump(files):
    out=io.StringIO();rows=csv.writer(out,lineterminator='\n')
    rows.writerow(['文件','字节','SHA256'])
    cache={}
    for key,f in sorted(files.items()):
        cache[key]=digest(f)
        rows.writerow([key,f.stat().st_size,cache[key]])
    idx=out.getvalue().encode('utf-8-sig')
    cache['Index.csv']=hashlib.sha256(idx).hexdigest()
    sums=''.join(f'{h}  {key}\n'for key,h in sorted(cache.items())).encode('utf8')
    def put(z,key,data):
        info=zipfile.ZipInfo(key,(2026,12,28,0,0,0));info.create_system=3
        info.external_attr=0o100644<<16
        mode=zipfile.ZIP_STORED if Path(key).suffix in ('.zip','.gz','.xlsx')else zipfile.ZIP_DEFLATED
        z.writestr(info,data,compress_type=mode,compresslevel=6)
    tmp=TMP/'working.zip'
    with zipfile.ZipFile(tmp,'w')as z:
        put(z,'00-Start.txt',files['00-Start.txt'].read_bytes());put(z,'Index.csv',idx)
        put(z,'SHA256SUMS.txt',sums)
        for name,file in sorted(files.items()):
            if name!='00-Start.txt':put(z,name,file.read_bytes())
    tmp.replace(ARCH)
    return cache

def check_zip(files,expected):
    print('Offline ZIP',ARCH.stat().st_size,flush=True)
    with zipfile.ZipFile(ARCH)as store,tempfile.TemporaryDirectory(prefix='desk-',dir=TMP)as tmp:
        d=Path(tmp)
        assert len(store.namelist())==len(expected)+1
        assert set(store.namelist())==set(expected)|{'SHA256SUMS.txt'}
        assert all((d/name).resolve().is_relative_to(d)for name in store.namelist())
        store.extractall(d)
        for k,v in expected.items():assert digest(d/k)==v,k
        for k in files:
            if k.endswith('.zip'):
                with zipfile.ZipFile(d/k)as inn:
                    assert inn.testzip()is None,k
        def cli(*args,ok=True):
            cmd=[sys.executable,'-I','-S','-B','-X','utf8','bench.py',*args,'--json']
            result=subprocess.run(cmd,cwd=d,capture_output=True)
            assert result.returncode==(0 if ok else 2),(args,result.stderr[:280])
            if ok:return json.loads(result.stdout)
        assert cli('--verify')['文件数']==len(expected)
        assert 'SA09'in cli('X41.01')['结果'][0]['说明']
        assert cli('CP02-7')['结果'][0]['页'][0]['图号']=='O 27'
        assert any(r['图号']=='H 08' for r in cli('H-D1-2')['结果'][0]['页'])
        assert len(cli('P03')['结果'])>=3 and cli('P03','--kind','part')['结果'][0]['页'][0]['图号']=='DM 78'
        assert cli('B580')['结果'][0]['页'][0]['图号']=='DM 197'
        cli('B581',ok=False)
        cli('A350/C6/DR1/S001/FIX-FS8/Q3',ok=False)
        (d/'00-Start.txt').write_bytes(b'changed')
        cli('--verify',ok=False)
        f=d/bench.KIT/'Finder.json.gz';f.write_bytes(f.read_bytes()[:-1])
        cli('CP02-7',ok=False)
        print('Standalone Python -I -S verified',flush=True)
    doc=dict(name=ARCH.name,sha256=digest(ARCH),bytes=ARCH.stat().st_size,entries=len(expected)+1,
             original_files=len(files),pdf_count=sum(k.endswith('.pdf')for k in files),
             ecad_projects=sum(k.endswith('.eprj3')for k in files),
             tests='SHA256 and CRC for all payloads. Reopen extracted packet with standard library only. Reject invalid labels and damaged files.')
    assert doc['ecad_projects']==3
    (BENCH/'Distribution.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf8',newline='\n')
    print(doc)
if __name__=='__main__':
    verify_sources()
    files=selection()
    check_zip(files,dump(files))
