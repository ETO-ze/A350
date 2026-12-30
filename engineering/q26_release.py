"""Assemble and re-open local Q26 packages. Never contacts a network or a machine."""
from __future__ import annotations
import argparse,csv,hashlib,io,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
from .q26_inspect import item

R=Path(__file__).resolve().parents[1]
DEST=R/'build/release/Q26'
Q='mechanical/Interface/Q26/'
WB='A350-Q26-Workbench'
FIELD='A350-Q26-Field'
PROJECT='A350-Q26-Project'
EXTRAS=['Shop/A350-Q26-'+m+'-Shop.zip'for m in ('Drive','S48','Tools')]+[
    'Picking/A350-Q26-'+m+'-Stock.zip'for m in ('First','Drive','S48','Tools')]+['RFQ/A350-Q26-RFQ.zip','First/A350-Q26-B02.zip']
MODULES='__init__ workshop q26 fit26 level26 loom26 linebook supply26 dockfit spec'.split()
STORED=('.mp4','.zip','.blend','.png','.jpg','.jpeg','.xlsx','.eprj3')
BEST={'Drive':(169,330,864),'S48':(177,350,922),'Tools':(6,8,None)}


def require(test,*note):
    if not test:raise ValueError(*note)


def read(name):
    with (R/name).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))


def sha(x):
    return hashlib.sha256(x).hexdigest()


def file_sha(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        while data:=f.read(1<<20):h.update(data)
    return h.hexdigest()


def tracked():
    paths=subprocess.check_output(['git','ls-files','-z'],cwd=R).decode().rstrip('\0').split('\0')
    require(len(paths)==len({s.casefold()for s in paths}),'paths')
    for s in paths:
        item('0'*64+'  '+s)
        p=R/s
        require(p.is_file()and not p.is_symlink()and p.resolve().is_relative_to(R)and
            not s.lower().startswith(('build/','.git/','.env','private/','node_modules/'))and
            p.suffix.lower()not in {'.pem','.pfx','.key','.kdbx','.log1'},s)
    return set(paths)


def check_designations():
    from a350 import level26
    families={}
    for part_list in ('Installation','Gauge/Parts','Level/Parts','Low/Parts'):
        for r in read(Q+part_list+'.csv'):
            k=r.get('part',r.get('code'))
            if not k.startswith('Q26'):continue
            signature=(r['description'],r.get('material',r.get('stock')),part_list)
            require(families.setdefault(k,signature)==signature,'duplicate item',k)
    expected={'Q26'+k for k in 'A B C D E F G H J K L M N P R7 R9 S U V Z'.split()}
    require(set(families)==expected and 'M2' in families['Q26N'][0]and
            families['Q26Z'][2]=='Level/Parts','bridge, nut, or part count')
    with (R/Q/'Level/Record.csv').open(encoding='utf-8-sig',newline='')as f:
        require(list(csv.reader(f))==[list(level26.HEAD),*(list(k)for k in level26.form())],
                'Level/Record.csv is from a different revision or includes measurements')
    require(level26.tag()==json.loads((R/Q/'Level/Tests.json').read_bytes())['template'],'test form')
    for n in ('step','dxf'):
        require(not(R/Q/'Level'/('Q26N.'+n)).exists(),'retired drawing '+n)


def check_inputs(paths):
    check_designations()
    d=read('procurement/Q26/Variants.csv')
    refs={r['依据']for r in d}
    require(len(d)==len(set(r['SKU']for r in d))==495 and refs<=paths,'BOM',refs-paths)
    for sub in EXTRAS:
        p=DEST/sub
        with zipfile.ZipFile(p)as z:
            sig=[item(row)for row in z.read('SHA256.txt').decode('utf-8-sig').splitlines()]
            require(sorted([k for _,k in sig]+['SHA256.txt'])==sorted(z.namelist()),sub)
            for digest,k in sig:require(sha(z.read(k))==digest,sub,k)
            if sub.startswith('Shop/'):
                m=json.loads(z.read('Summary.json'))['mode']
                a,b,c=BEST[m]
                parts=list(csv.DictReader(io.StringIO(z.read('Parts.csv').decode('utf-8-sig'))))
                holes=list(csv.DictReader(io.StringIO(z.read('Holes.csv').decode('utf-8-sig'))))
                require(len(parts)==a and sum(int(v['数量'])for v in parts)==b and
                        (c is None or c==len(holes)),sub,a,b,c,len(holes))
                files=read('fabrication/Q26/'+m+'/Files.csv')
                for row in files:
                    k=row['路径']
                    require(k in paths and row['SHA256']==file_sha(R/k)==sha(z.read(k)),sub,'model',k)
                for k in ('Parts.csv','Holes.csv','Pages.csv','A350-Q26-'+m+'-Shop.pdf'):
                    require(z.read(k)==(R/'fabrication/Q26'/m/k).read_bytes(),m,k)
            elif sub.startswith('First/'):
                for k in ('A350-Q26-B02.pdf','Seats.csv','Holes.csv','One.csv','Set.csv','README.md'):
                    require(z.read(k)==(R/'fabrication/Q26/B02'/k).read_bytes(),sub,k)
                require(z.read('post26.py')==(R/'a350/post26.py').read_bytes(),sub,'app')
                require(z.read('B02.step')==(R/'mechanical/STEP/B02.step').read_bytes(),sub,'post')
            elif sub.startswith('RFQ/'):
                for k in ('A350-Q26-RFQ.pdf','Return.csv','Stations.csv','Index.csv'):
                    require(z.read(k)==(R/Q/'RFQ'/k).read_bytes(),sub,k)
            else:
                from a350.supply26 import choose
                choice=json.loads(z.read('Choice.json'))
                data,files=choose(choice['selected'])
                require(choice==data,sub,'configuration')
                for k,v in files.items():
                    if not v:continue
                    b=io.StringIO(newline='')
                    w=csv.DictWriter(b,fieldnames=v[0],lineterminator='\n')
                    w.writeheader();w.writerows(v)
                    require(z.read(k)==b.getvalue().encode('utf-8-sig'),sub,k)
    return refs


def pick(kind,allpaths,refs):
    if kind==PROJECT:return allpaths
    field={'a350/'+s+'.py'for s in MODULES}
    field.update(Q+s for s in ('Offline.md','A350-Q26.pdf','A350-Q26-Scale.pdf','Low/Layout/A350-Q26-P0.pdf','Station/Clearance/A350-Q26-Clearance.pdf',
        'Low/Layout/Marks.csv','Low/Layout/Planes.csv','Low/Layout/Radius.csv','Gauge/Probe.csv','Gauge/Record.csv',
        'Gauge/Q26J.step','Gauge/Q26V.step','Level/A350-Q26-Level.pdf','Level/Q26Z.step',
        'Level/Q26R7.step','Level/Q26R9.step','RFQ/Stations.csv','RFQ/Return.csv','RFQ/Stroke.csv',
        'RFQ/A350-Q26-RFQ.pdf'))
    field.update(Q+'STEP/Q26'+n+'.step'for n in 'ABCDE')
    field.update(('wiring/Cabinet/Links.csv','wiring/Cabinet/Unused.csv','mechanical/C6/Record.csv',
        'hardware/YT1/Fabrication/A350-YT1.ipc','hardware/YT1/Documents/Pads.csv'))
    field.update(s for s in allpaths if s.startswith(('hardware/YT1/Wiring/',Q+'Build/','procurement/Q26/'))
                 and s.endswith(('.csv','.json','.pdf','.xlsx')))
    require(field<=allpaths,'missing',field-allpaths)
    if kind==FIELD:return field
    require(kind==WB,kind)
    # The source list keeps original paths for the bill of materials and manufacturing evidence.
    paths=field|refs
    for s in allpaths:
        k=Path(s)
        if s.startswith(('a350/',Q,'procurement/Q26/','fabrication/Q26/','firmware/','verification/',
                 'hardware/S2/','hardware/FIO/','hardware/YT1/','vision/E/C6/','vision/C6/',
                 'enclosure/','support/','mechanical/C6/','mechanical/Datum/','mechanical/Assist/',
                 'mechanical/Beam/','mechanical/Grip/','mechanical/Profiles/')):
            paths.add(s)
        if s.startswith(('wiring/','assembly/Drive/','hardware/MT4/','hardware/Flip99/','hardware/IO12/')):
            if k.suffix in ('.csv','.json','.ipc','.dxf','.c','.h','.eprj3','.zip','.py','.stl'):
                if k.name.endswith(('-Gerber.zip','.zip'))and 'Gerber' not in s:continue
                if s.startswith('assembly/Drive/Bench/'):continue
                paths.add(s)
            if k.suffix=='.pdf'and k.name not in ('A350-Drive.pdf','A350-Drive-Bags.pdf','A350-Drive-Feed.pdf',
                  'A350-Drive-Screws.pdf','A350-Tags.pdf','A350-Drive-FirstFit.pdf',
                  'A350-Cabinet-Tags.pdf','A350-Strands.pdf'):
                paths.add(s)
        if s in ('mechanical/Purchase-QC11.md','vision/A350-Targets.pdf','vision/Holdout.template.csv',
                'assembly/Drive/README.md','wiring/Station/README.md','wiring/Wrist/README.md',
                'mechanical/Reach/A350-R350.pdf','docs/images/Q26Hero.png','wiring/Taps/Y11/K17Y.step',
                'wiring/Taps/Y11/K17Z.step','wiring/Taps/Y11/README.md'):
            paths.add(s)
    return paths


def start(kind,refs):
    intro=f"""# {kind}　离线资料

当前按 C6 与 Q26.1 试配。先读 [首件指南]({Q}Offline.md)，再看 [36 页图册]({Q}A350-Q26.pdf) 第 1–5 页。
在本目录运行 `python -S check_files.py` 检查文件是否缺失或变化。这个检查不联网。
实测请用 `python -S -m a350.workshop new records/P01` 在独立子目录生成表格。不要在原表写现场数据。

| 用途 | 直接打开 |
| --- | --- |
| 配线 | [34 页配线册]({Q}Build/A350-Q26-Wires.pdf) · [双端标识]({Q}Build/A350-Q26-Tags.pdf) · [工具端](hardware/YT1/Wiring/A350-YT1.pdf) |
| 采购 | [备料表](procurement/Q26/A350-Q26.xlsx) · [供方回件]({Q}RFQ/Return.csv) · [5 页配合图]({Q}RFQ/A350-Q26-RFQ.pdf) |
| 首件 | [纸样]({Q}A350-Q26-Scale.pdf) · [低位走线]({Q}Low/Layout/A350-Q26-P0.pdf) · [底座净空]({Q}Station/Clearance/A350-Q26-Clearance.pdf) · [调高图]({Q}Level/A350-Q26-Level.pdf) · [测量底表]({Q}Gauge/Record.csv) |
"""
    if kind==FIELD:
        intro+="""
便携版只带查线、准备与核算所需资料。少量 STEP 用来核实版本。表内全部加工来源和其它设计资料请从 Workbench 或 Project 查取。
"""
    else:
        intro+=f"""| 总装 | [Drive]({Q}Station/A350-Q26-Drive.step.zip) · [S48]({Q}Station/A350-Q26-S48.step.zip) · [选装说明](mechanical/Assist/A350-S48.pdf) |
| 机加工 | [Drive](Shop/A350-Q26-Drive-Shop.zip) · [S48](Shop/A350-Q26-S48-Shop.zip) · [共享](Shop/A350-Q26-Tools-Shop.zip) |
| 首台物料 | [Drive、托架、量具各一套](Picking/A350-Q26-First-Stock.zip) · [配置说明](procurement/Q26/README.md) |
| 先做一根 | [B02 图纸、单件 STEP 与测量脚本](First/A350-Q26-B02.zip) · [备料与分批](fabrication/Q26/Stock/README.md) |
| 接口 | [原厂询价用的共坐标模型](RFQ/A350-Q26-RFQ.zip) · [量具和支承]({Q}Gauge/Q26-Setup.step) |
| 电路 | [S2](hardware/S2/RoboBridge-G4-S2.eprj3) · [FIO1](hardware/FIO/A350-FIO1.eprj3) · [YT1](hardware/YT1/A350-YT1.eprj3) |
| 软件 | [控制器](firmware/README.md) · [视觉和示教](vision/README.md) · [回放]({Q}Control/README.md) |

装配按 36 页图册为准。选择一款肩部。当前配套 495 个物料键的 {len(refs)} 个不同依据文件均在包内。Shop 包需再解压，按 Parts、Holes 与单件图取料。Picking 文件按工位和共享工装区分。Q26Z 是独立选件。
原版基础图保留机架、柜体、关节和电气拓扑，旧版 Q1-C、工具盘环套、端标、换具、左座螺钉和 P0 路线一律按现行 Q26 图更换。
"""
        if kind==WB:
            intro+="""
这是试制工作包。部分原始文档保留指向完整工程的历史图、源程序、动画和图片链接。完整资料另见 Project。视觉示例和完整 CLI 需要 Python、NumPy 和 OpenCV。加工核算不需要这些扩展。
"""
        else:
            intro+="""
[完整项目导航](README.md)　·　[当前装配顺序](mechanical/Interface/Q26/README.md)　·　[动画工程](blender/README.md)
此包为项目文件的本地快照，未含版本控制目录、驱动、第三方软件和渲染缓存。保留早期版资料以便查证。以当前图册和清单为准。
"""
    intro+="""
**使用限制**　资料处于试配阶段。ATI 快换与 M01 定制件待确认。未取得实物认可，不能据此启动机器或批准成套生产。所有预算均为估计。本机归档，没有向供应商发送资料。
"""
    return intro.encode('utf-8')


def save(kind,paths,refs,path):
    table={}
    def put(z,key,src):
        name=kind+'/'+key
        item('0'*64+'  '+key)
        require(key not in table,key)
        info=zipfile.ZipInfo(name,date_time=(2026,12,30,0,0,0))
        info.compress_type=zipfile.ZIP_STORED if key.lower().endswith(STORED)else zipfile.ZIP_DEFLATED
        info.create_system=3
        info.external_attr=0o100644<<16
        h=hashlib.sha256()
        with z.open(info,'w')as fout:
            with (io.BytesIO(src)if isinstance(src,bytes)else src.open('rb'))as fin:
                while block:=fin.read(1<<20):fout.write(block);h.update(block)
        table[key]=h.hexdigest()
    with zipfile.ZipFile(path,'x',allowZip64=True)as z:
        put(z,'00-Start.md',start(kind,refs))
        put(z,'check_files.py',R/'engineering/q26_inspect.py')
        if kind!=FIELD:
            for name in EXTRAS:put(z,name,DEST/name)
        for name in sorted(paths):put(z,name,R/name)
        manifest=''.join(f'{h}  {k}\n'for k,h in sorted(table.items())).encode('utf-8')
        put(z,'SHA256.txt',manifest)
    return table


def call(root,args,success=(0,),rich=False):
    env=os.environ.copy()
    for k in ('PYTHONSTARTUP','PYTHONHOME'):env.pop(k,None)
    if rich:
        libs=os.environ.get('PYTHONPATH','').split(os.pathsep)
        env['PYTHONPATH']=os.pathsep.join(k for k in libs if k and Path(k).resolve()!=R and not(Path(k)/'a350').exists())
    else:env.pop('PYTHONPATH',None)
    p=subprocess.run([sys.executable,'-B','-X','utf8',*(()if rich else('-S',)),*args],
        cwd=root,env=env,capture_output=True,encoding='utf-8',timeout=180,errors='replace')
    require(p.returncode in success,args,p.returncode,p.stdout[-320:],p.stderr[-500:])
    return p.stdout


def offline(root,rich):
    n=0
    def command(text,exitcode=0):
        nonlocal n
        n+=1
        return call(root,['-m','a350.workshop',*text.split()],(exitcode,))
    dest=root/'records/首件-01'
    relative=dest.relative_to(root).as_posix()
    h=json.loads(command('new '+relative))
    require(h['measured']is False and h['motion']is False and len(h['forms'])==6,'forms')
    for k in h['forms']:require(file_sha(dest/k['name'])==k['initial_sha256'],k)
    command('new '+relative,2)
    for k in h['forms']:require(file_sha(dest/k['name'])==k['initial_sha256'],k)
    for raw in ('YT1.J2.2','MT1.3','AHLOCK --family AIR','SL7','YT1.J3.4','MT2.4'):
        r=json.loads(command('wire '+raw))
        require(r['offline']and not r['motion']and not r['order']and r['source']=='Q26.1',raw)
        if raw=='YT1.J2.2':require('DSC-2'in r['found'],raw)
    command('wire NON-EXISTENT-08',2)
    for raw in ('level-q26','fit-q26'):
        r=json.loads(command(raw+' --json'))
        require(r['status']=='design_only',raw)
    command('level-q26 --read '+relative+'/05-Level.csv',2)
    command('fit-q26 --read '+relative+'/06-Pair.csv',2)
    command('fit-q26 --read '+relative+'/06-Pair.csv --bench',2)
    for kind in ('Drive','Tools','S48'):
        obj=json.loads(command(f'supply-q26 {kind} --json --out {relative}/{kind}.zip'))
        with zipfile.ZipFile(dest/(kind+'.zip'))as z:
            require(obj['sku']>0 and z.testzip()is None,'select',kind)
        command(f'supply-q26 {kind} --json --out {relative}/{kind}.zip',2)
    command('supply-q26 Tools --stations 1',2)
    for key,c in (('board',105),('cable',120),('joined',105),('t2',28)):
        d=json.loads(command('q26 '+key+' --demo --json'))
        require(not d['faults'],key)
        record=relative+'/电气/'+key+'.csv'
        prefix=f'q26 {key} --serial TEST-{key} --meter TEST-A '
        command(prefix+'--blank '+record)
        require(len(read_at(root/record))==c,key)
        command(prefix+'--blank '+record,2)
        command(prefix+'--check '+record,2)
    if rich:
        src=call(root,['-c','import a350;print(a350.__file__)'],rich=True).strip()
        require(Path(src).resolve()==(root/'a350/__init__.py').resolve(),'import path',src)
        for line in ('wire --q26 YT1.J2.2','q26 joined --demo','demo --fixture C6','fit-q26','level-q26',
                'supply-q26 Drive --rests 1 --gauges 1','fit-loom --q26 --design','fit-tap --q26 --design'):
            call(root,['-m','a350',*line.split()],rich=True);n+=1
        call(root,['-m','a350.post26','--demo'])
        call(root,['-m','a350.post26','--measure','fabrication/Q26/B02/Set.csv'],(2,))
        with tempfile.TemporaryDirectory(dir=root)as dirname:
            with zipfile.ZipFile(root/'First/A350-Q26-B02.zip')as kit:kit.extractall(dirname)
            call(Path(dirname),['post26.py','--demo'])
            call(Path(dirname),['post26.py','--measure','One.csv'],(2,))
        n+=4
    return n


def read_at(p):
    with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))


def check(p,kind,table,work):
    import re
    with tempfile.TemporaryDirectory(prefix='Q26_',dir=work)as t:
        root=Path(t)/kind
        with zipfile.ZipFile(p)as z:
            require(set(z.namelist())=={kind+'/'+k for k in table}and len(z.namelist())==len(table),'manifest')
            for k in table:item('0'*64+'  '+k)
            z.extractall(t)
        for name in ('00-Start.md',Q+'Offline.md'):
            for link in re.findall(r'\]\(([^)\n ]+)\)',(root/name).read_text('utf-8')):
                dest=((root/name).parent/link.split('#')[0]).resolve()
                require(dest.is_relative_to(root.resolve())and dest.exists(),name,link)
        log=call(root,['check_files.py'])
        require('0 missing or changed'in log,'check')
        tests=offline(root,kind!=FIELD)
        call(root,['check_files.py'])
        # Only change an isolated unpacked copy, and verify both integrity and lookup guards.
        f=root/Q/'Build/Lines.csv'
        f.write_bytes(f.read_bytes()+b'\n')
        log=call(root,['check_files.py'],(1,))
        require('1 missing or changed'in log and 'Lines.csv'in log,log)
        call(root,['-m','a350.workshop','wire','YT1.J2.2'],(2,))
        return dict(count=len(table),bytes=p.stat().st_size,sha256=file_sha(p),
            offline_cases=tests,integrity_checks=3,damaged_lookup_rejected=True,
            local_only=True,no_actuation=True)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('modes',choices=('field','workbench','project'),nargs='+')
    cli.add_argument('--out',type=Path,default=DEST)
    cli.add_argument('--temp',type=Path)
    args=cli.parse_args()
    require(not sys.flags.optimize,'do not disable assertions')
    paths=tracked()
    refs=check_inputs(paths)
    args.out.mkdir(parents=True,exist_ok=True)
    if args.temp:args.temp.mkdir(parents=True,exist_ok=True)
    for m in args.modes:
        kind={'project':PROJECT,'field':FIELD,'workbench':WB}[m]
        selected=pick(kind,paths,refs)
        final=args.out/(kind+'.zip')
        print(kind,len(selected),'source files',flush=True)
        with tempfile.TemporaryDirectory(prefix='pack_',dir=args.out)as stage:
            p=Path(stage)/final.name
            table=save(kind,selected,refs,p)
            print('reopen',p.stat().st_size,flush=True)
            report=check(p,kind,table,args.temp)
            p.replace(final)
        final.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        final.with_suffix('.sha256').write_text(report['sha256']+'  '+final.name+'\n',encoding='utf-8',newline='\n')
        print(kind,'verified',report['count'],report['bytes'],report['offline_cases'],flush=True)


if __name__=='__main__':main()
