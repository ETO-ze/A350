"""Self-contained F1 kit for a disconnected computer, with an extraction/CLI test."""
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
from a350.precut import ROOT, TRIAL, Kit
from a350 import continuity

WG = ROOT/'wiring/Wrist/Gauges'
MT = ROOT/'hardware/MT4'
OUT = ROOT/'build/release/Trial'
NAME = 'A350-Drive-FirstFit'
TARGET = OUT/(NAME+'.zip')
CHECK = 'SHA256SUMS.txt'


def gather():
    files = {}
    def add(p, name=''):
        p = ROOT/p
        dest = name or p.relative_to(ROOT).as_posix()
        assert p.is_file() and dest not in files and not p.is_symlink(), p
        files[dest] = p.read_bytes()
    for start in (TRIAL,WG,MT):
        for p in sorted(start.rglob('*')):
            if p.is_dir() or 'source' in p.parts or '__pycache__' in p.parts:
                continue
            if p == TRIAL/'00-Start.txt':
                add(p,'00-Start.txt')
                continue
            assert p.suffix in {'.md','.csv','.txt','.json','.zip','.ipc','.step','.stl','.svg','.pdf',
                                '.3mf','.png','.epcb2','.esch2','.eprj3','.evar','.ecfg'}, p
            add(p)
    # Ensure private notes, service tickets and bench records are never swept up into this package.
    assert {k.removeprefix('assembly/Drive/Trial/') for k in files if k.startswith('assembly/Drive/Trial/')} == {
        'README.md','Axis.csv','Fit.csv','Legs.csv','PrintChecks.json','Reels.csv','Rolls.csv','Separate.csv',
        'Sequence.csv','A350-Drive-Axes.pdf','A350-Drive-FirstFit.pdf','Examples/Broken.csv','Examples/Longer.csv',
        'Examples/Pair.csv','Examples/Witness.csv'}
    for p in Kit().files:
        add(p)
    for p in ['blender/A350-Wrist-Guides.blend','blender/A350-MT4.blend','docs/images/WristGuides.png',
              'simulation/A350-Wrist-Guides.mp4','simulation/A350-Wrist-Guides.zh.srt','simulation/data/Wrist-Guides.csv',
              'wiring/Wrist/Termination.csv','wiring/Wrist/FanShape.csv','wiring/Wrist/FanControl.csv',
              'wiring/Wrist/FanJig.csv','wiring/Wrist/FanGap.csv','assembly/Q1C/Bench/K26-Curved.step',
              'assembly/Drive/Pins/A350-Drive-Pins.pdf','assembly/Drive/Stages/A350-Drive-Feed.pdf',
              'assembly/Drive/A350-Drive.pdf','a350/__init__.py','a350/spec.py','a350/linebook.py','a350/continuity.py']:
        add(p)
    for name in ('MT4Bench','MT4Contacts','MT4Face','MT4Order'):
        add('docs/images/'+name+'.png')
    add('a350/precut.py','precut.py')
    add('engineering/first_cli.py','a350/__main__.py')
    # Package-local links are explicit. No edits to MT4 drawings or electrical input data.
    for key in ('hardware/MT4/README.md','hardware/MT4/Test/README.md'):
        txt = files[key].decode('utf-8-sig')
        txt = txt.replace('(../../wiring/Cell/)', '(../../assembly/Drive/Trial/A350-Drive-Axes.pdf)')
        txt = txt.replace('[重建说明](source/)','完整工程的硬件重建说明')
        txt = txt.replace('[回归用例](../../../engineering/mt4_test.py)','完整工程中的 engineering/mt4_test.py')
        files[key] = txt.encode('utf8')
    src = (ROOT/'engineering/first_integrity.py').read_text(encoding='utf8')
    files['check_files.py'] = src.replace('EXPECTED_COUNT = 0 ',f'EXPECTED_COUNT = {len(files)+1} ').encode('utf8')
    assert len(files)==len({p.casefold() for p in files})
    assert all(k.isascii() and not {'.','..',''} & set(k.split('/')) for k in files)
    records = [sha256(files[k]).hexdigest()+'  '+k+'\n' for k in sorted(files)]
    files[CHECK] = ''.join(records).encode('utf8')
    return files


def verify(archive, files):
    with TemporaryDirectory(prefix='A350 F1 ') as folder:
        dest = Path(folder)/'离线试配'
        with ZipFile(archive,'r') as z:
            assert z.namelist()==sorted(files)
            z.extractall(dest)
        for n, b in files.items():
            p = dest/n
            assert p.read_bytes()==b, n
            if n.endswith('.md'):
                for link in re.findall(r'\]\(([^) \n]+)\)',p.read_text(encoding='utf-8-sig')):
                    if link.startswith(('https://','http://','#')):
                        continue
                    q = (p.parent / unquote(link.split('#')[0])).resolve()
                    assert q.is_relative_to(dest.resolve()) and q.exists(),(n,link)
        def call(*args, code=0, isolated=False):
            cmd = [sys.executable,'-X','utf8','-S','-B'] + (['-I'] if isolated else ['-m','a350'])
            proc = subprocess.run([*cmd,*args],cwd=dest,encoding='utf8',capture_output=True,
                                  env={k:v for k,v in os.environ.items() if not k.startswith('PYTHON')},timeout=20)
            assert proc.returncode==code, (cmd,args,proc.returncode,proc.stderr,proc.stdout[:140])
            return proc.stdout
        msg = call('check_files.py',isolated=True)
        assert '异常 0' in msg, msg
        count = 1
        for i in range(1,7):
            a = call('precut',f'M{i}','--json')
            b = call('precut.py',f'M{i}','--json',isolated=True)
            assert a==b and len(json.loads(a)['rows'])==4
            count += 2
        assert '244.6184' in call('precut','C02-B')
        assert '禁止按卷料切' in call('precut','EM')
        count += 2
        for mode in continuity.OPTIONS:
            for full in (False,True):
                a = ['loom-check',mode] + (['--full'] if full else [])
                result = json.loads(call(*a,'--design'))
                assert result['pairs']==len(continuity.plan(mode,full))
                assert result['record']==continuity.stamp(mode,full) and not result['enable_motion']
                demo = json.loads(call(*a,'--example'))
                assert demo['status']=='synthetic' and not demo['enable_motion']
                count += 2
        assert json.loads(call('loom-check','bare','--blank','MyBare.csv'))['pairs']==179
        assert (dest/'MyBare.csv').read_bytes()==(dest/'hardware/MT4/Test/Blank-bare.csv').read_bytes()
        call('loom-check','bare','--blank','MyBare.csv',code=2)
        call('loom-check','bare','--batch','MyBare.csv',code=2)
        count+=3
        for k,op,flag in [('Pair','--reels',0), ('Broken','--reels',2),
                          ('Witness','--fit',0), ('Longer','--fit',2)]:
            name='assembly/Drive/Trial/Examples/'+k+'.csv'
            r=json.loads(call('precut',op,name,'--json',code=flag))
            assert (r['status']=='hold')==(flag==2)
            count+=1
        # User results are deliberately outside the inventory. Verify damage to a kit input is noticed.
        assert '异常 0' in call('check_files.py',isolated=True)
        bad=dest/'hardware/MT4/Fabrication/A350-MT4.ipc'
        bad.write_bytes(bad.read_bytes().replace(b'A_POS',b'A_NEG'))
        assert '异常 1' in call('check_files.py',isolated=True,code=2)
        call('precut','M1',code=2)
        print('portable commands checked',count+3,flush=True)
        return count+3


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
