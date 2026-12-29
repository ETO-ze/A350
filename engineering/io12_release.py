"""Build the standalone, offline IO12 troubleshooting package from a fixed inventory."""
import csv
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
IO='hardware/IO12/'
FIO='hardware/FIO/'
S2='hardware/S2/'
CHECK='SHA256SUMS.txt'
OUT=ROOT/'build/release/IO12'
TARGET=OUT/'A350-IO12.zip'
FW='firmware/bin/'
FILM='simulation/A350-IO12.mp4'
BLEND='blender/A350-IO12.blend'
INTRO="""# A350 · IO12 独立接线诊断台

先看 [00-Start.txt](00-Start.txt) 与[三板说明](hardware/IO12/README.md)，再开[28 页图册](hardware/IO12/A350-IO12.pdf)。前三块板的原生嘉立创工程、制板数据和可用的芯片信息均放在 [hardware](hardware/) 下面。整个目录一起解压，在本目录运行下列命令。真实测量先复制空表，勿改原件。

~~~sh
python check_files.py
python a350/io12.py --example
python a350/io12.py --key S11
python a350/io12.py --wire K09
~~~

[观看装配](simulation/A350-IO12.mp4) · [三维总装](hardware/IO12/Bench/STEP/IO12-Bench.step) · [逐芯表](hardware/IO12/Wiring/Cores.csv) · [线标与记录](hardware/IO12/A350-IO12-Wire.pdf)

台架与整机分开。接线、维护和撤线前都要隔离并验电。下排按键能触发先导，只接小电流模拟负载，移除两路 CAN、动力、真实执行器及气源。台架用 [A350-ReadOnly](firmware/bin/A350-ReadOnly.json)。S2 原包里的 BringUp 只供单板诊断。实机控制程序、数据采集以外的应用和重新渲染工具留在完整工程中。没有随附实测数据。
"""

def sha(b):return hashlib.sha256(b).hexdigest()

def inventory(video):
    files={'README.md':INTRO.encode('utf8')}
    def add(name,dest=None):
        target=dest or name
        p=ROOT/name
        assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(ROOT)
        assert target not in files and target.isascii()
        assert '..'not in PurePosixPath(target).parts and '\\'not in target and ':'not in target
        files[target]=p.read_bytes()
    def group(folder,items):
        for item in items.split():add(folder+item)
    add(S2+CHECK)
    for line in files[S2+CHECK].decode('utf-8-sig').splitlines():
        digest,k=line.split('  ',1)
        assert not {'','..','.'}.intersection(k.split('/'))
        add(S2+k)
        assert sha(files[S2+k])==digest,k
    assert sum(k.startswith(S2)for k in files)==86
    group(FIO,'A350-FIO1.eprj3 README.md pcb/PCB1.epcb2 sch/FieldIO/Control.esch2 sch/FieldIO/FieldIO.ecfg sch/FieldIO/FieldIO.evar')
    group(FIO+'Assembly/','BOM.csv JLC-BOM-SMT.csv JLC-CPL-SMT.csv Native-PnP.tsv Placement.csv')
    group(FIO+'Documents/','Bottom.png Checks.json Connector-Pinout.csv FieldIO.pdf FieldIO.svg Pin-Net.csv Top.png')
    group(FIO+'Fabrication/','A350-FIO1-Gerber.zip A350-FIO1.ipc')
    group(FIO+'Mechanical/','A350-FIO1-Envelope.step Board-Outline.step Envelope.csv')
    group(FIO+'source/','''README.md board.py build.py cam.py check_package.py copper.py fio.py handoff.py legends.py
                            lookup.py native.py routes.py rs274.py run.py sheets.py v4.py verify.js view.cjs''')
    assert sum(k.startswith(FIO)for k in files)==41
    group(IO,'''00-Start.txt A350-IO12.eprj3 README.md A350-IO12.pdf A350-IO12-Scale.pdf A350-IO12-Wire.pdf
                pcb/PCB1.epcb2 sch/IO12/Loopback.esch2 sch/IO12/IO12.ecfg sch/IO12/IO12.evar''')
    group(IO+'Assembly/','BOM.csv CPL-SMT.csv JLC-BOM-SMT.csv Parts.csv Placement.csv')
    group(IO+'Bench/','''Access.csv Assembly.json Blender.json Book.json Bores.csv Fasteners.csv Fixed.csv Ingress.json
                        L01-A4.pdf Near.csv Parts.csv Print.json Stand-BOM.csv STEP.csv Views.csv''')
    group(IO+'Bench/STEP/','B01.step B02.step B03.step B04.step B05.step IO12-Bench.step IO12-PCBA.step IO12-Stand.step')
    group(IO+'Bench/DXF/','B01.dxf B02.dxf B03-end.dxf B03-Y.dxf B03-Z.dxf B04.dxf B04-front.dxf B05.dxf')
    group(IO+'Documents/','Bottom.png Checks.json Circuit.pdf Circuit.svg Limits.json Networks.csv Pads.csv Top.png Virtual.j7 Virtual.json')
    group(IO+'Fabrication/','A350-IO12-Gerber.zip A350-IO12.ipc')
    group(IO+'Wiring/','Buy.csv Checks.json Cores.csv Functions.csv Lengths.csv Meter-blank.csv Paths.json Plugs.csv Summary.json')
    group(IO+'source/','README.md board.py cam.py contract.py issue.py legends.py panel.py routes.py run.py sheets.py v4.py verify.js view.cjs')
    group(FW,'A350-ReadOnly.bin A350-ReadOnly.elf A350-ReadOnly.json Newlib-notices.txt')
    group('a350/','io12.py transport.py')
    add(IO+'00-Start.txt','00-Start.txt')
    add(BLEND)
    if video:
        group('simulation/','A350-IO12.mp4 data/IO12.csv A350-IO12.zh.srt')
        add(IO+'Bench/Movie.json')
    checker=(ROOT/'engineering/first_integrity.py').read_text(encoding='utf8')
    files['check_files.py']=checker.replace('EXPECTED_COUNT = 0 ',f'EXPECTED_COUNT = {len(files)+1} ').replace(
        'F1 | 原始文件','IO12 | 原始文件').encode('utf8')
    assert all(k==PurePosixPath(k).as_posix() and not k.startswith('/')for k in files)
    assert len(files)==len({k.casefold()for k in files})
    files[CHECK]=''.join(sha(files[k])+'  '+k+'\n'for k in sorted(files)).encode('utf8')
    return files


def references(files,video):
    def load(k):return json.loads(files[IO+k])
    def compare(base,items):
        for k,h in items.items():assert sha(files[base+k])==h,k
    cad=load('Documents/Checks.json')
    for data in (cad,json.loads(files[FIO+'Documents/Checks.json'])):
        assert not any(data[k]for k in ('erc_issues','drc_issues','unconnected'))
        assert data['saved_and_reopened']
    compare(FIO+'Fabrication/',{'A350-FIO1-Gerber.zip':json.loads(files[FIO+'Documents/Checks.json'])['fab_zip_sha256']})
    compare(IO,cad['issued_sha256'])
    compare(IO,cad['sources_sha256'])
    assert cad['pins']==cad['ipc_pins']==288 and cad['nets']==76
    assert cad['components']==121 and cad['budget_estimate_CNY']==114.99
    assert not any(cad[k]for k in ('opens','shorts','islands','via_count'))
    asm=load('Bench/Assembly.json')
    assert asm['nominal']['bodies']==822 and not asm['nominal']['intersections']
    compare(IO+'Bench/STEP/',asm['models'])
    compare(IO+'Wiring/',load('Wiring/Summary.json')['tables'])
    compare(IO,load('Bench/Print.json')['files'])
    limits=load('Documents/Limits.json')
    compare('',limits['source'])
    assert limits['shunt']['rating_mW']==500
    book=load('Bench/Book.json')
    assert book['pages']==28 and book['links']==435
    compare(IO,book['basis'])
    compare(IO,{'A350-IO12.pdf':book['book_sha256']})
    blend=load('Bench/Blender.json')
    compare('',blend['sources'])
    compare('',{BLEND:blend['sha256']})
    virt=load('Documents/Virtual.json')['decoder']
    compare('',{FW+'A350-ReadOnly.bin':virt['firmware_sha256'],IO+'Documents/Virtual.j7':virt['sample_sha256']})
    compare(FW,json.loads(files[FW+'A350-ReadOnly.json'])['sha256'])
    if video:
        film=load('Bench/Movie.json')
        assert film['frames']==blend['frames']==1400 and blend['rx_samples']==virt['frames']==375
        compare('',{FILM:film['sha256'],'simulation/data/IO12.csv':film['timeline'],
                    'simulation/A350-IO12.zh.srt':film['subtitle']})
        from .io12_movie import inspect
        report=inspect()
        assert report['blend_sha256']==blend['sha256'] and report['rendered_states']==150


def verify(temp,files,video):
    with TemporaryDirectory(prefix='A350 IO12 ')as td:
        home=Path(td)/'离线 测试台'
        with ZipFile(temp)as z:
            assert z.namelist()==sorted(files)
            z.extractall(home)
        for k,b in files.items():
            dest=home/k
            assert dest.read_bytes()==b,k
            if not k.endswith('.md'):continue
            for ref in re.findall(r'\]\(([^) \n]+)\)',b.decode('utf-8-sig')):
                if ref.startswith(('https://','http://','#','mailto:')):continue
                if not video and ref.endswith(('.mp4','Movie.json')):continue
                p=(dest.parent/unquote(ref.split('#')[0])).resolve()
                assert p.is_relative_to(home.resolve())and p.exists(),(k,ref)
        n=0
        def run(*args,code=0,verify=False):
            nonlocal n
            cli='check_files.py'if verify else'a350/io12.py'
            cmd=[sys.executable,'-B','-S','-X','utf8',str(home/cli),*args]
            p=subprocess.run(cmd,cwd=td,timeout=35,capture_output=True,encoding='utf8',
                             env={k:v for k,v in os.environ.items()if not k.upper().startswith('PYTHON')})
            n+=1
            assert p.returncode==code,(args,p.returncode,p.stdout[:180],p.stderr[:320])
            return p.stdout+p.stderr
        def report(*args,code=0):
            x=json.loads(run(*args,'--json',code=code))
            if code:assert x['result']=='invalid'
            return x
        assert '异常 0'in run(verify=True)
        example=report('--example')
        assert example['simulation_example'] and example['frames']==375 and example['min_dwell_frames']==15
        for j in range(1,13):
            d=report('--key','S'+str(j))
            assert (d['fio']|(d['di']<<8))==1<<(j-1)
        assert len(report('--wire','K09')['cores'])==6
        assert report('--wire','IO12.J9.4')['cores'][0]['A']=='S2.J26.1'
        assert 'J7.3'in run('--wire','RX')
        rx=report('--wire','S2.J7.3')
        assert all(r['A']!='S2.J7.3' for r in rx['cores'])and 'J7.3 留空'in ''.join(rx['tips'])
        for token in ['S2.J7.4','IO12.J32','K30']:report('--wire',token,code=2)
        src=home/IO/'Documents/Virtual.j7'
        other=home/'复制 样例.j7'
        raw=src.read_bytes()
        other.write_bytes(raw)
        assert report('--log',str(other))['simulation_example']
        other.write_bytes(raw[9:])
        report('--log',str(other),code=2)  # only a live stream may begin between frames
        for val in [raw[:1300],raw[:-1],raw[:800]+b'\xff'+raw[801:],raw[:720]+raw[:72]+raw[720:]]:
            other.write_bytes(val)
            report('--log',str(other),code=2)
        blank=home/IO/'Wiring/Meter-blank.csv'
        report('--meter',str(blank),code=2)
        with blank.open(encoding='utf-8-sig',newline='')as f:
            h,*rows=csv.reader(f)
        test=home/'模拟线束.csv'
        for r in rows:r[-1]='0.5' if r[1]=='C'else 'OL'
        def save():
            with test.open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows([h,*rows])
        save()
        info=report('--meter',str(test))
        assert info['harnesses']==20 and info['continuity']==58 and info['over_range']==68
        for k in ('','-0.1','1.001','1e-1','nan','OL'):
            rows[0][-1]=k;save()
            report('--meter',str(test),code=2)
        assert '异常 0'in run(verify=True)
        table=home/IO/'Wiring/Cores.csv'
        table.write_bytes(table.read_bytes()+b' ')
        assert '异常 1'in run(code=2,verify=True)
        report('--wire','K09',code=2)
        return n


def build(video=True):
    OUT.mkdir(exist_ok=True,parents=True)
    files=inventory(video)
    references(files,video)
    temp=TARGET.with_suffix('.tmp')
    with ZipFile(temp,'w',compression=ZIP_DEFLATED,compresslevel=6)as z:
        for k,b in sorted(files.items()):
            info=ZipInfo(k,date_time=(2026,12,30,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,b,compress_type=ZIP_DEFLATED,compresslevel=6)
    n=verify(temp,files,video)
    if not video:
        print('preflight',len(files),n,flush=True)
        temp.unlink()
        return
    record=dict(archive=TARGET.name,entries=len(files),commands=n,bytes=temp.stat().st_size,
                sha256=sha(temp.read_bytes()),inventory_sha256=sha(files[CHECK]))
    temp.replace(TARGET)
    TARGET.with_suffix('.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8',newline='\n')
    TARGET.with_suffix('.sha256').write_text(record['sha256']+'  '+TARGET.name+'\n',encoding='ascii',newline='\n')
    print(record)


if __name__=='__main__':
    if not __debug__:raise SystemExit('Requires assertions')
    build('preflight'not in sys.argv)
