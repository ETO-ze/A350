"""Bundle the portable jig lookup, drawing set and MP4 after a clean extract test."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from a350.spec import ROOT
from .j45_test import D, sample, encode

OUT=ROOT/'build/release/Jig45'
TARGET=OUT/'A350-J45.zip'
CHECK='SHA256SUMS.txt'
TOP="""# A350 四点定位架离线包

先读[装配条件与操作说明](assembly/Drive/Jig45/README.md)，再开 [23 页装拆册](assembly/Drive/Jig45/A350-J45.pdf)。图册末尾有三张现场记录。实际制造取 [十种单件 STEP](assembly/Drive/Jig45/STEP/) 和[孔表](assembly/Drive/Jig45/Drill.csv)。[带主机装配体](assembly/Drive/Jig45/STEP/J45-F4.step)只代表 F4 试装。另有[整站原工序卡](assembly/Drive/Stages/A350-Drive-Stages.pdf)、[可编辑 Blender](blender/A350-J45.blend)和[中文装拆影片](simulation/A350-J45.mp4)。

请先解压到独立目录。命令在本目录执行，仅用 Python 3 标准库。完整性检查比较原始资料，不删除额外记录。实测先复制 [Blank.csv](assembly/Drive/Jig45/Blank.csv) 为本目录下的 `Run01.csv`，保留原表。

~~~sh
python check_files.py
python jig45.py N4
python jig45.py --example
python jig45.py --fit Run01.csv --json
~~~

本包不发送关节命令，不能据此放行。断能并核实，另行可靠约束各关节与机件，确认夹挤区无人。冷态定位后撤净工装。禁止带架运行。
"""


def gather(video=True):
    files={'README.md':TOP.encode('utf8')}
    def add(path,alias=''):
        k=alias or path.relative_to(ROOT).as_posix()
        assert path.is_file()and not path.is_symlink()and k not in files
        files[k]=path.read_bytes()
    for k in ['README.md','A350-J45.pdf','A350-J45-Scale-A3.pdf','A350-J45-Scale-A4.pdf',
              'Access.csv','BOM.csv','Blank.csv','Blender.json','Checks.json','Contact.csv','Datum.csv','Drill.csv',
              'Fasten.csv','Infeed.csv','Infeed.json','Loads.csv','Loads.json','Locate.csv','Near.csv',
              'Plug.csv','Plug.json','Profiles.csv','Retract.csv','STEP.csv','Scale.json','Story.json','Survey.json',
              'Torque.csv','Vertices.csv']:
        add(D/k)
    for folder,ext,count in [('STEP','step',12),('DXF','dxf',15)]:
        paths=sorted((D/folder).glob('*.'+ext))
        assert len(paths)==count
        for p in paths:
            add(p)
    add(ROOT/'a350/jig45.py','jig45.py')
    for p in ('mechanical/Reach/W01E.step','mechanical/Reach/Holes.csv','assembly/Drive/Stages/Operations.csv',
              'assembly/Drive/Stages/Stages.csv','assembly/Drive/Stages/A350-Drive-Stages.pdf',
              'blender/A350-J45.blend','simulation/data/J45.csv','simulation/A350-J45.zh.srt'):
        add(ROOT/p)
    if video:
        add(ROOT/'simulation/A350-J45.mp4')
        add(D/'Movie.json')
    src=(ROOT/'engineering/first_integrity.py').read_text(encoding='utf8')
    files['check_files.py']=src.replace('EXPECTED_COUNT = 0 ',f'EXPECTED_COUNT = {len(files)+1} ').replace(
        'F1 | 原始文件','J45 | 原始文件').encode('utf8')
    assert len(files)==len({p.casefold()for p in files})
    assert all(k.isascii()and not {'','.','..'}&set(k.split('/'))for k in files)
    files[CHECK]=''.join(sha256(files[k]).hexdigest()+'  '+k+'\n'for k in sorted(files)).encode('utf8')
    return files


def verify(archive,files,video=True):
    with TemporaryDirectory(prefix='A350 J45 ')as folder:
        home=Path(folder)/'四点架 试装'
        with ZipFile(archive)as z:
            assert z.namelist()==sorted(files)
            z.extractall(home)
        for n,b in files.items():
            p=home/n
            assert p.read_bytes()==b,n
            if n.endswith('.md'):
                for link in re.findall(r'\]\(([^) \n]+)\)',p.read_text(encoding='utf-8-sig')):
                    if link.startswith(('https://','http://','#')):
                        continue
                    if not video and link.endswith(('.mp4','Movie.json')):
                        continue
                    f=(p.parent/unquote(link.split('#')[0])).resolve()
                    assert f.is_relative_to(home.resolve())and f.exists(),(n,link)
        count=0
        def run(*args,code=0):
            nonlocal count
            cmd=[sys.executable,'-X','utf8','-I','-S','-B',str(home/args[0]),*args[1:]]
            p=subprocess.run(cmd,cwd=folder,capture_output=True,timeout=20,encoding='utf8',
                             env={k:v for k,v in os.environ.items() if not k.startswith('PYTHON')})
            count+=1
            assert p.returncode==code,(args,p.returncode,p.stderr[:240])
            return p.stdout+p.stderr
        assert '异常 0' in run('check_files.py')
        for n in range(2,6):
            key='N'+str(n)
            assert key in run('jig45.py',key)
            assert key in json.loads(run('jig45.py',key,'--json'))['stands']
        assert json.loads(run('jig45.py','--example','--json'))['synthetic']
        blank=home/'assembly/Drive/Jig45/Blank.csv'
        for args in [('N8',),('--fit',str(blank)),('N2','--example'),('--fit','missing.csv')]:
            assert json.loads(run('jig45.py',*args,'--json',code=2))['status']=='error'
        test=home/'复测 样例.csv'
        rows=sample()
        test.write_bytes(encode(rows))
        assert json.loads(run('jig45.py','--fit',str(test),'--json'))['status']=='screened'
        rows[1][9]='60.8'
        test.write_bytes(encode(rows))
        assert '需要复测'in run('jig45.py','--fit',str(test),code=3)
        rows[1][9]='nan'
        test.write_bytes(encode(rows))
        run('jig45.py','--fit',str(test),code=2)
        assert '异常 0'in run('check_files.py')
        db=blank.with_name('Survey.json')
        db.write_bytes(db.read_bytes()+b' ')
        assert '异常 1'in run('check_files.py',code=2)
        assert '版本不符'in run('jig45.py',code=2)
        return count


def build(video=True):
    OUT.mkdir(exist_ok=True,parents=True)
    files=gather(video)
    temp=TARGET.with_suffix('.tmp')
    with ZipFile(temp,'w',compression=ZIP_DEFLATED,compresslevel=6) as z:
        for path,b in sorted(files.items()):
            at=ZipInfo(path,date_time=(2026,12,29,0,0,0))
            at.create_system=3
            at.external_attr=0o100644<<16
            z.writestr(at,b,compress_type=ZIP_DEFLATED,compresslevel=6)
    n=verify(temp,files,video)
    info=dict(archive=TARGET.name,entries=len(files),commands=n,bytes=temp.stat().st_size,
              sha256=sha256(temp.read_bytes()).hexdigest(),inventory_sha256=sha256(files[CHECK]).hexdigest())
    if not video:
        print('preliminary extraction only',len(files),n)
        temp.unlink()
        return
    temp.replace(TARGET)
    TARGET.with_suffix('.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8',newline='\n')
    TARGET.with_suffix('.sha256').write_text(info['sha256']+'  '+TARGET.name+'\n',encoding='ascii',newline='\n')
    print(info)


if __name__=='__main__':
    build('preflight' not in sys.argv)
