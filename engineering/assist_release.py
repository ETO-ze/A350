"""Assemble the standalone no-motion mechanical kit and test the extracted files."""
from pathlib import Path,PurePosixPath
import hashlib,io,json,csv,re,sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED,ZIP_STORED
import subprocess

ROOT=Path(__file__).resolve().parents[1]
ME='mechanical/Assist/'
MEDIA='simulation/A350-S48'
OUT=ROOT/'build/release/S48'
TARGET=OUT/'A350-S48.zip'
CHECK='SHA256SUMS.txt'
START="""# A350 S48 · 肩部试配包

[先读说明](00-Start.txt) · [机械设计与已知限制](mechanical/Assist/README.md) · [A3 加工装配册](mechanical/Assist/A350-S48.pdf) · [A4 原大纸样](mechanical/Assist/A350-S48-Scale.pdf) · [拆窗与空架试配](simulation/A350-S48.mp4)

在完整解压的目录中执行下列命令。只需 Python 标准库。第一条比较全部原始文件，不会删除后填的内容。

~~~sh
python check_files.py
python a350/assist.py --example
python a350/assist.py --path R350 --setup 6xP14
python a350/assist.py --part S48-U
~~~

[两张空表及填写方法](mechanical/Assist/Input/README.md) · [Blender 整站](blender/A350-S48.blend) · [Blender 空架](blender/A350-S48-Fit.blend) · [整站交换图](mechanical/Assist/A350-S48-Drive.step.zip)

本包提供独立的肩部改件，配合原 Drive 和 J45 装配文件使用。安装顺序有变。数字样规没有压力，独立支撑未画出。程序永远不会给出运行许可。原固件行程与 S48 不兼容。
"""
TABLES="""BOM Bend BendCases Buckets Compare CoverAccess Drill Entry External ExternalParts Instances J45Infeed
J45Near Key KeyNear Loop Mass Parts Pitch Pivots Profiles R350 ReadParts Received Reel Removal Screws Service
Stops Structure Tail Torque Travel Work pair"""
REPORTS="""Bend Blender CoverAccess Entry External Fields Fit FitAnimation J45 Key Lift Loom Movie
Offline Pitch Print Readback Results Tail Transfer"""
CODES="""A11B A21B K11B K12B S48-L S48-U S48-P S48-T S48-F S48-V S48-S S48-G"""
PROFILES="""A11B-pilot A21B-pilot K11B S48-F-pilot S48-G S48-L-seat S48-P-body S48-P-pilot S48-S S48-U-seat S48-V"""


def sha(v):return hashlib.sha256(v).hexdigest()


def bundle():
    files={'README.md':START.encode('utf8')}
    def add(k,to=None):
        assert not (ROOT/k).is_symlink() and (ROOT/k).resolve().is_relative_to(ROOT)
        assert (to or k)not in files
        files[to or k]=(ROOT/k).read_bytes()
    for p in TABLES.split():add(ME+p+'.csv')
    for p in REPORTS.split():add(ME+p+'.json')
    for p in (CODES+' S48-Module S48-J45').split():add(ME+'STEP/'+p+'.step')
    for p in PROFILES.split():add(ME+'DXF/'+p+'.dxf')
    for k in ('A350-S48.pdf A350-S48-Scale.pdf A350-S48-Drive.step.zip S48-Fields.zip README.md '
              'Input/README.md Input/FixtureExample.json Input/FixtureBlank.json Input/CurveExample.json '
              'Input/CurveBlank.json STL/K12B.stl').split():add(ME+k)
    add(ME+'00-Start.txt','00-Start.txt')
    for name in 'Hero Window Side Detail'.split():add('docs/images/S48'+name+'.png')
    for name in ('blender/A350-S48.blend','blender/A350-S48-Fit.blend','a350/assist.py',
                 MEDIA+'.mp4',MEDIA+'.zh.srt','simulation/data/S48.csv'):add(name)
    checker=(ROOT/'engineering/first_integrity.py').read_text(encoding='utf8')
    files['check_files.py']=checker.replace('EXPECTED_COUNT = 0 ',f'EXPECTED_COUNT = {len(files)+1} ').replace(
        'F1 | 原始文件','S48 | 原始文件').encode('utf8')
    assert all(k==PurePosixPath(k).as_posix() and not k.startswith('/')and '..'not in k for k in files)
    assert len(files)==len({k.casefold()for k in files}) and all(files.values())
    files[CHECK]=''.join(sha(files[k])+'  '+k+'\n'for k in sorted(files)).encode('utf8')
    return files


def check_files(data):
    import fitz
    def meta(k):return json.loads(data[ME+k+'.json'])
    def rows(k):
        return list(csv.DictReader(io.StringIO(data[ME+k+'.csv'].decode('utf-8-sig')),strict=True))
    assert meta('Transfer')['drill']==len(rows('Drill'))==106 and len(rows('BOM'))==25
    assert len(rows('Instances'))==57 and len(rows('Torque'))==101
    for r in rows('ReadParts'):
        assert r['status']=='PASS'and sha(data[ME+'STEP/'+r['file']])==r['SHA256']
    assert len(rows('ReadParts'))==len(rows('Parts'))==12
    assert {k['code']for k in rows('Profiles')}==set(PROFILES.split())
    assert sha(data[ME+'STL/K12B.stl'])==meta('Print')['sha256']
    s=meta('Readback')
    assert s['solids']==2107 and s['inputs']['S48']==sha(data[ME+'STEP/S48-Module.step'])
    assert s['checks']['S-18-S48']['count']==57
    with ZipFile(io.BytesIO(data[ME+s['file']]))as z:
        assert z.namelist()==['A350-S48-Drive.step']
        h=hashlib.sha256()
        with z.open(z.namelist()[0])as fp:
            for buf in iter(lambda:fp.read(1048576),b''):h.update(buf)
        assert h.hexdigest()==s['step_sha256']
    with ZipFile(io.BytesIO(data[ME+'S48-Fields.zip']))as z:
        assert z.read('Fields.json')==data[ME+'Fields.json']
        assert meta('Fields')['checked_views']==24
        for r in meta('Fields')['cases']:assert sha(z.read(r['file']))==r['sha256']
        assert z.testzip()is None
    assert not meta('Fit')['interference'] and not meta('Pitch')['contacts']
    assert not meta('Entry')['blocked'] and not meta('CoverAccess')['blocked'] and not meta('Key')['blocked']
    assert meta('Key')['min_mm']>=1. and meta('Key')['min_cable_mm']>=1.2
    assert meta('J45')['total']==326 and meta('J45')['premature_shroud_interference_mm3']>1000
    assert meta('External')['unresolved']==[] and meta('Tail')['nearest']['margin_mm']>1.6
    assert rows('Key')[1]['gap_mm']=='1.0'
    for k,h in meta('Results')['traces']:assert sha(data[ME+k+'.csv'])==h
    for k in ['Blender','FitAnimation']:
        j=meta(k)
        assert sha(data['blender/'+j['file']])==j['sha256']
        assert j['autoexec']is False
    for k,h in meta('FitAnimation')['source'].items():assert sha(data[k])==h,k
    assert meta('FitAnimation')['parent_sha256']==meta('Blender')['sha256']
    assert meta('Movie')['frames']==meta('FitAnimation')['frames']==1450
    for n,k in [('sha256',MEDIA+'.mp4'),('timeline','simulation/data/S48.csv'),('subtitle',MEDIA+'.zh.srt')]:
        assert sha(data[k])==meta('Movie')[n],k
    for k,count in [('A350-S48.pdf',32),('A350-S48-Scale.pdf',8)]:
        with fitz.open(stream=data[ME+k],filetype='pdf')as pdf:
            assert len(pdf)==len(pdf.get_toc())==count
            if count==32:
                assert 'DW0300'in pdf[24].get_text()
                assert sum(len(p.get_links())for p in pdf)>=634
    return True


def verify(target,data):
    with TemporaryDirectory(prefix='A350 冷态 ')as td:
        work=Path(td)/'独立目录/肩轴 S48'
        with ZipFile(target)as z:
            assert z.namelist()==sorted(data)
            z.extractall(work)
        for name,b in data.items():
            assert (work/name).read_bytes()==b
            if name.endswith('.md'):
                for ref in re.findall(r'\]\(([^) \n]+)\)',b.decode('utf-8-sig')):
                    if ref.startswith(('http:','https:','#')):continue
                    p=(work/name).parent/unquote(ref.split('#',1)[0])
                    assert p.resolve().is_relative_to(work)and p.exists(),(name,ref)
        count=0
        def cmd(*args,status=0,test=False):
            nonlocal count
            count+=1
            name='check_files.py'if test else'a350/assist.py'
            cli=[sys.executable,'-B','-S','-I','-X','utf8',str(work/name),*args]
            r=subprocess.run(cli,cwd=td,timeout=40,capture_output=True,encoding='utf8')
            assert r.returncode==status,(args,r.returncode,r.stdout[:196],r.stderr[:250])
            return r.stdout
        def trial(*a,status=0):
            x=json.loads(cmd(*a,'--json',status=status))
            assert x['release']is False
            if status:assert x['status']==('outside'if status==3 else'invalid')
            return x
        assert '异常 0'in cmd(test=True)
        assert '7.617'in cmd()
        assert trial()['peak_Nm']==7.6173654
        for v in 'T1 T2 pair corrected studio R350'.split():assert trial('--path',v)['path']==v
        for k in CODES.split():
            r=trial('--part',k.lower())
            assert r['part']['code']==k
        trial('--path','T2','--setup','6xP14',status=2)
        trial('--part','S48-Q',status=2)
        assert trial('--example')['example']
        i=work/ME/'Input'
        for p in ('Curve','Fixture'):
            flag='--'+p.lower()
            trial(flag,str(i/(p+'Blank.json')),status=2)
            assert trial(flag,str(i/(p+'Example.json')))['example']
        src=lambda k:json.loads((i/(k+'Example.json')).read_bytes())
        c=src('Curve')
        j=src('Fixture')
        c.update(serial='TEST-A1',reference='回归甲',record='supplier')
        j.update(serial='TEST-A1',reference='回归乙',record='measurement',id='FRAME-A')
        a,b=work/'自测 1.json',work/'复测 2.json'
        def store(f,x):f.write_text(json.dumps(x),encoding='utf8')
        def joint(status=0):return trial('--curve',str(a),'--fixture',str(b),status=status)
        store(a,c)
        store(b,j)
        result=joint()
        assert not result['example'] and result['curve']['buckets_samples']==78702
        for v in [dict(j,serial='OTHER'),dict(j,lower_flex_mm=.055),dict(j,high_deg=88.),
                  dict(j,service_deg=102.),dict(j,upper_offset_mm=.136)]:
            store(b,v)
            joint(3)
        store(b,j)
        store(a,dict(c,intervals=c['intervals'][:8]+c['intervals'][9:]))
        joint(2)
        store(a,dict(c,speed_mm_s=12.))
        joint(3)
        a.write_text('{"a":0,"a":1}',encoding='utf8')
        joint(2)
        assert '异常 0'in cmd(test=True)
        # Corrupt only the disposable extraction. Verify both checks.
        f=work/ME/'Buckets.csv'
        with f.open('ab')as fp:fp.write(b'bad')
        assert '异常 1'in cmd(test=True,status=2)
        trial('--example',status=2)
        return count


def main():
    if not __debug__:raise RuntimeError('run without -O')
    data=bundle()
    check_files(data)
    OUT.mkdir(parents=True,exist_ok=True)
    tmp=TARGET.with_suffix('.zip.tmp')
    with ZipFile(tmp,'w')as z:
        for name in sorted(data):
            i=ZipInfo(name,date_time=(2026,12,30,0,0,0))
            i.create_system=3
            i.external_attr=0o100644<<16
            mode=ZIP_STORED if name.endswith(('.zip','.blend','.png','.mp4','.pdf'))else ZIP_DEFLATED
            z.writestr(i,data[name],compress_type=mode,compresslevel=None if mode==ZIP_STORED else 7)
    calls=verify(tmp,data)
    stats=dict(entries=len(data),cli_runs=calls,bytes=tmp.stat().st_size,sha256=sha(tmp.read_bytes()),
               inventory_sha256=sha(data[CHECK]),file=TARGET.name)
    tmp.replace(TARGET)
    (OUT/'S48.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8',newline='\n')
    (OUT/'SHA256SUMS.txt').write_text(stats['sha256']+'  '+TARGET.name+'\n',encoding='utf8',newline='\n')
    print(stats,flush=True)


if __name__=='__main__':main()
