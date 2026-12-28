"""Portable fixture, original CAM and two intact EasyEDA Pro board trees."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from urllib.parse import unquote
from a350.pad import Catalog, ROOT

OUT=ROOT/'build/release/Flip99'
TARGET=OUT/'A350-Flip99.zip'
CHECK='SHA256SUMS.txt'


def gather():
    files={}
    def add(src,alias=''):
        p=ROOT/src
        key=alias or p.relative_to(ROOT).as_posix()
        assert p.is_file() and not p.is_symlink() and key not in files,src
        files[key]=p.read_bytes()
    def include(prefix,batch):
        for name in batch.split():
            add(prefix+'/'+name)

    F='hardware/Flip99'
    add(F+'/00-Start.txt','00-Start.txt')
    include(F,'README.md A350-Flip99.pdf A350-Flip99-Scale.pdf A350-Flip99-Populate.pdf')
    include(F+'/Access','Checks.json Files.json Index.csv Print.json Readback.json Sites.csv Through.csv')
    for label in ('S2','FIO'):
        include(F+'/Access/'+label,'Approach.csv Components.csv Openings.csv Pads.csv')
        prefix='hardware/'+label
        name,folder=('RoboBridge-G4-S2','RoboBridge')if label=='S2'else ('A350-FIO1','FieldIO')
        include(prefix,name+'.eprj3 pcb/PCB1.epcb2 Mechanical/Board-Outline.step Mechanical/Envelope.csv')
        include(prefix+'/sch/'+folder,'Control.esch2 '+folder+'.ecfg '+folder+'.evar')
        include(prefix+'/Fabrication',name+'-Gerber.zip '+name+'.ipc')
        c=Catalog(label)
        assert c.info['checks']['components']==len(c.components)
    include(F+'/Frame','F99-01.dxf F99-01.step Stations.csv')
    include(F+'/Mark','F99-Top.svg F99-Base.svg')
    include(F+'/Assembly','Blender.json Checks.json Movie.json Instances.csv Parts.csv Stack.csv '
                         'F99-Both.step F99-Low.step F99-FIO.step F99-S2.step')
    include('hardware/S2','Compare.html Inspect.html Fabrication/README.md '
                          'Mechanical/RBG4-S2-Envelope.step Mechanical/Mounting-1to1.pdf Mechanical/Mounting-mm.dxf '
                          'outputs/01a2a89d-0098-7660-9391-87e01693b167/RoboBridge-G4-S2-BOM.xlsx')
    include('hardware/S2/Documents','CAM-Readback.json Check-results.json Finish-areas.csv Pads.csv '
                                   'RoboBridge-G4-Guide.pdf RoboBridge-G4-Schematic.pdf Routing.pdf '
                                   'MCU-Pinout.csv Connector-Pinout.csv First-Article.csv')
    include('hardware/S2/Assembly','README.md Assembly-Map.pdf Back-Checklist.csv BOM-All.csv BOM-Board.csv '
                                  'BOM-SMT.csv Center-Review.csv CPL-Bottom.csv CPL-SMT.csv CPL-Top.csv Mates.csv '
                                  'Native-PickPlace.tsv Placement.csv Wire-Checklist.csv Wire-Labels.pdf')
    include('hardware/FIO/Assembly','BOM.csv JLC-BOM-SMT.csv JLC-CPL-SMT.csv Native-PnP.tsv Placement.csv')
    include('hardware/FIO/Documents','Bottom.png Checks.json Connector-Pinout.csv FieldIO.pdf FieldIO.svg Pin-Net.csv Top.png')
    add('hardware/FIO/Mechanical/A350-FIO1-Envelope.step')
    add('blender/A350-Flip99.blend')
    include('docs/images','Flip99S2.png Flip99Rear.png')
    include('simulation','A350-Flip99.mp4 A350-Flip99.zh.srt data/Flip99.csv')
    add('a350/pad.py','pad.py')
    src=(ROOT/'engineering/first_integrity.py').read_text(encoding='utf8')
    files['check_files.py']=src.replace('EXPECTED_COUNT = 0 ',f'EXPECTED_COUNT = {len(files)+1} ').replace(
        'F1 | 原始文件','Flip99 | 原始文件').encode('utf8')
    assert len(files)==len({p.casefold()for p in files})
    assert all(k.isascii() and not {'','.','..'}&set(k.split('/')) for k in files)
    files[CHECK]=''.join(sha256(files[k]).hexdigest()+'  '+k+'\n' for k in sorted(files)).encode('utf8')
    return files


def verify(archive,files):
    with TemporaryDirectory(prefix='A350 F99 ')as folder:
        base=Path(folder)/'翻板 试装'
        with ZipFile(archive,'r')as z:
            assert z.namelist()==sorted(files)
            z.extractall(base)
        for n,b in files.items():
            p=base/n
            assert p.read_bytes()==b,n
            if n.endswith('.md'):
                for link in re.findall(r'\]\(([^) \n]+)\)',p.read_text(encoding='utf-8-sig')):
                    if link.startswith(('https://','http://','#')):
                        continue
                    q=(p.parent/unquote(link.split('#')[0])).resolve()
                    assert q.is_relative_to(base.resolve()) and q.exists(),(n,link)
        count=0
        def run(*args,code=0):
            nonlocal count
            cmd=[sys.executable,'-X','utf8','-I','-S','-B',str(base/args[0]),*args[1:]]
            r=subprocess.run(cmd,cwd=folder,capture_output=True,timeout=20,encoding='utf8',
                    env={k:v for k,v in os.environ.items() if not k.startswith('PYTHON')})
            count+=1
            assert r.returncode==code,(args,r.returncode,r.stderr[:240])
            return r.stdout if code==0 else r.stderr+r.stdout
        assert '异常 0' in run('check_files.py')
        for label in ('S2','FIO1'):
            c=Catalog(label)
            for name in ('','J6','J6.1','J7','J1.1','U10.1'):
                out=run('pad.py',label,*([name] if name else []),'--json')
                assert json.loads(out)==c.lookup(name)
            for view in ('front','back'):
                out=run('pad.py',label,'--near','89.79','13','--face',view,'--json')
                assert json.loads(out)==c.lookup(near=(89.79,13),face='Bottom' if view=='back' else 'Top')
            assert '异常 0' in run('check_files.py')
        assert 'F99 10' in run('pad.py','S2','J6.13')
        assert 'Q1.1' in run('pad.py','FIO1','--net','GATE1')
        assert '先用单底框' in run('pad.py','S2','J7.4')
        for args in [('S1',),('S2','J6.1','--face','back'),('FIO1','--near','1','23'),('S2','FOO')]:
            assert json.loads(run('pad.py',*args,'--json',code=2))['status']=='error'
        f=base/'hardware/FIO/Fabrication/A350-FIO1.ipc'
        f.write_bytes(f.read_bytes()+b'x')
        assert '异常 1' in run('check_files.py',code=2)
        assert '已变动' in run('pad.py','FIO1','J1',code=2)
        assert 'J6.13' in run('pad.py','S2','J6.13')
        return count


def build():
    OUT.mkdir(exist_ok=True,parents=True)
    files=gather()
    temp=TARGET.with_suffix('.tmp')
    with ZipFile(temp,'w',compression=ZIP_DEFLATED,compresslevel=6) as z:
        for k,b in sorted(files.items()):
            at=ZipInfo(k,date_time=(2026,12,29,0,0,0))
            at.create_system=3
            at.external_attr=0o100644<<16
            z.writestr(at,b,compress_type=ZIP_DEFLATED,compresslevel=6)
    n=verify(temp,files)
    info=dict(archive=TARGET.name,entries=len(files),commands=n,bytes=temp.stat().st_size,
              sha256=sha256(temp.read_bytes()).hexdigest(),inventory_sha256=sha256(files[CHECK]).hexdigest())
    temp.replace(TARGET)
    TARGET.with_suffix('.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8',newline='\n')
    TARGET.with_suffix('.sha256').write_text(info['sha256']+'  '+TARGET.name+'\n',encoding='ascii',newline='\n')
    print(info)


if __name__=='__main__':
    build()
