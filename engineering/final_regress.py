"""Capture and replay the Q26 legacy offline regression commands.
The original scripts regenerate their own versioned reports. Run --replay
only in a disposable working copy with the required numerical build caches.
It reads no real measurements and does not deploy a firmware image.
"""
import json,subprocess,sys,re,os,hashlib,shutil,argparse,platform
from pathlib import Path
from collections import Counter,defaultdict
from importlib.metadata import version,PackageNotFoundError
from .final_model import OUT,ROOT,IN,Q,filehash,read,table,data,check,NAMES,np,peak,num

MAIN=['unittest -v engineering.'+x+'_test'for x in
    'beam_photo beam dock drive_mass drive first flip j45 pin procurement pylon qc'.split()]
for j in (7,10,11):MAIN[j]=MAIN[j].split()[-1]
MAIN+=['engineering.'+s for s in ('q26_gauge_test q26_lay_test q26_level_test q26_return_test q26_sheet_test q26_test '
        'q26_cutcheck q26_posts io12_test mt4_test seat_test site_test stage_test assist_test balance_test bench_test datum_test '
        'flex_test make_test screw_test optical_test').split()]
MAIN+=['firmware.tests.'+s for s in 'run io12 q26 support26 cortex trace session'.split()]
BOARDS=[('S2','Checks/verify.py'),('S2','Checks/check_motion.py'),('S2','Checks/compare_routes.py --check'),
     ('S2/BringUp','test_monitor.py'),('FIO/source','check_package.py'),('FIO/source','routes.py'),
     ('YT1/source','issue.py'),('YT1/source','routes.py')]
DIAG=[(board,cmd)for board in ('YT1','FIO','S2')for cmd in ('validate','erc','drc')]
EXTRA=[('cable_fine','drive_virtual fine'),('rigidfresh','q26_motion'),('clearance','q26_clearance'),
       ('fitdrive','q26_station fitDrive'),('fitassist','q26_station fitS48'),('oldload','q26_load'),
       ('s48travel','q26_travel index pose outer'),('swingfix','q26_swing fixed'),('swingmob','q26_swing'),('swingout','q26_swing report')]
EXTRA+=[('rev_'+m.replace(' ','_'),m)for m in 'q26_wire q26_stroke q26_stockcheck q26_low_check q26_cutcheck q26_posts q26_bearing c6_crosscheck'.split()]
EXTRA+=[('c6vis3','c6_vision')]
EXTRA+=[(f'rev_c6_structure_{t}_{h}',f'c6_structure {t} {h}') for t in ('PB2L','PB1','C61')for h in ('2.5','2.25'if t=='C61'else'1.75')]
BASE_PREFIX='python -B -X utf8 '
def commands():
    for i,cmd in enumerate(MAIN):
        yield str(i),'suite','.',BASE_PREFIX+'-m '+cmd
    for i,(folder,cmd)in enumerate(BOARDS,40):
        yield str(i),'board','hardware/'+folder,BASE_PREFIX+cmd
    for i,(folder,cmd)in enumerate(DIAG,48):
        yield str(i),'generic-diagnostics','hardware/'+folder,f'node $EPRJ3_SCRIPTS/{cmd}.js --dir . --json'
    for tag,cmd in EXTRA:yield tag,'numerical','.',BASE_PREFIX+'-m engineering.'+cmd

def replay(dest,script_root):
    check(__debug__ and dest!=ROOT and ROOT not in dest.parents and dest not in ROOT.parents,'external scratch required')
    tree=dest/'sandbox'
    check(tree.is_dir() and (tree/'engineering').resolve()!= (ROOT/'engineering').resolve(),'existing isolated copy required')
    check((tree/'build/drive_mass').is_dir(),'prepare the numerical caches in the isolated copy')
    env=dict(os.environ)
    env.update(PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    env['PYTHONPATH']=str(tree)+os.pathsep+os.pathsep.join(k for k in env.get('PYTHONPATH','').split(os.pathsep)if k and Path(k).resolve()!=ROOT)
    for tag,group,folder,cmd in commands():
        cwd=(tree/folder).resolve()
        check(cwd==tree or tree in cwd.parents,'folder escape')
        args=cmd.split()
        if args[0]=='python':args[0]=sys.executable
        else:
            check(script_root and script_root.is_dir(),'local validator scripts not found')
            args[1]=str(script_root/Path(args[1]).name)
        target=(dest/'logs'if tag.isdecimal()else dest)
        target.mkdir(parents=True,exist_ok=True)
        log=target/(tag+'.log')
        with log.open('wb')as f:
            done=subprocess.run(args,cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,timeout=14400)
        txt=log.read_text(encoding='utf8',errors='replace')
        match=re.search(r'Ran (\d+) tests?',txt)
        item=dict(id=tag,cmd=cmd,exit=done.returncode,sha=filehash(log),cases=int(match[1])if match else None)
        log.with_suffix('.json').write_text(json.dumps(item),encoding='utf8')
        print(tag,group,done.returncode,flush=True)
        check(group=='generic-diagnostics'or not done.returncode,'regression failed',tag)

def diagnostics(g):
    components={z['Reference']:z['Assembly_side']for z in read(ROOT/'hardware/S2/Mechanical/Envelope.csv')}
    cam={z['board']:z for z in json.loads((OUT/'Electrical/Copper.json').read_bytes())['results']}
    ncs=[];pairs=[];rows=[]
    for i,(board,test) in enumerate(DIAG,48):
        z=json.loads((g/f'logs/{i}.log').read_bytes())
        if test=='validate':
            check(not z['errors']and not z['warnings'],'bad structure',board)
            continue
        if test=='erc':
            check(not z['warnings']and all(x['id']=='E001'for x in z['errors']),'ERC types',board)
            names=sorted(x['ref']+'.'+x['pin']for x in z['errors'])
            check(names==cam[board]['NC_designators'],'NC mismatch',board)
            sch=next((ROOT/'hardware'/board/'sch').rglob('*.esch2'))
            attributes=[json.loads(r.split('||',1)[1][:-1])for r in sch.read_text(encoding='utf8').splitlines()
                        if '"key":"Designator"'in r or '"key":"NO_CONNECT"'in r]
            ref={v['parentId']:v['value']for v in attributes if v['key']=='Designator'}
            marks=Counter(ref[v['parentId'].split('-')[0]]for v in attributes if v['key']=='NO_CONNECT' and v['value']=='yes')
            check(marks==Counter(s.split('.')[0]for s in names),'NC attribute count',board)
            ncs.extend(dict(board=board,ref=s,IPC='N/C',ERC='E001',NO_CONNECT_per_component=marks[s.split('.')[0]])for s in names)
            counts={('E001','error'):len(names)}
        else:
            counts=Counter((r['code'],r['level'])for r in z['findings'])
            for r in z['findings']:
                if r['code']=='D013':
                    a,b=re.search(r'footprints (\S+) and (\S+) overlap',r['msg']).groups()
                    check(board=='S2' and components[a]!=components[b],'same side overlap',a,b)
                    pairs.append(dict(A=a,side_A=components[a],B=b,side_B=components[b]))
                if r['code']=='D010':check(board=='S2'and 'pad J6.'in r['msg'],'slot',r)
        for (code,level),count in sorted(counts.items()):
            note={'E001':'Check NC.csv, IPC N/C and schematic attrs by designator.',
             'D001':'Generic 10 mil spacing. See layer to layer copper minima in Layers.csv.',
             'D002':'Generic 8 mil width. See trace apertures in Layers.csv.',
             'D004':'Net connectivity re-extracted after adding pours and plated walls in Copper.json.',
             'D007':'Unassigned pads. See NC.csv.',
             'D009':'Generic 12 mil drill. 0.30 mm via in CAM.',
             'D010':'J6 slots. See Slots.csv for capsule vs circular drill.',
             'D013':'Opposite-side projection. See Projections.csv. Verify actual package envelopes separately.'}[code]
            rows.append(dict(board=board,check=test,code=code,level=level,count=count,handling=note))
    check(len(ncs)==13 and len(pairs)==26,'diagnostics tally')
    table('Regression/Diagnostics.csv',rows)
    table('Regression/NC.csv',ncs);table('Regression/Projections.csv',pairs)
    return dict(noconnects=len(ncs),opposite_side=len(pairs),
          errors=sum(r['count']for r in rows if r['level']=='error'),warnings=sum(r['count']for r in rows if r['level']=='warn'))

def regress(g):
    sb=g/'sandbox'
    check(sb.is_dir()and sb.resolve()!=ROOT.resolve(),'separate work tree required')
    runs=[]
    for tag,kind,cwd,cmd in commands():
        log=(g/'logs'if tag.isdecimal()else g)/(tag+'.log')
        check(log.stat().st_size,'empty log',tag)
        sha=filehash(log)
        cases=''
        if log.with_suffix('.json').exists():
            r=json.loads(log.with_suffix('.json').read_bytes())
            check(r['sha']==sha and str(r['id'])==tag,'stale results',tag)
            if kind=='suite':check(cmd.endswith(r['cmd']),'command',tag)
            elif kind=='board':check('hardware/'+r['folder']==cwd and cmd.endswith(r['cmd']),'board command',tag)
            rc=r['exit'];cases=r.get('cases')or''
        else:
            check(kind=='numerical'and 'Traceback (most recent call last)'not in log.read_text('utf-8'),'numerical log',tag)
            # Initial supervisor retained the output hash and checked the
            # return code independently, without generating a JSON sidecar.
            rc=0
        check(rc==0 or kind=='generic-diagnostics','suite failure',tag)
        runs.append(dict(id=tag,category=kind,cwd=cwd,command=cmd,exit_code=rc,unittest_count=cases,
            result='REVIEW'if kind=='generic-diagnostics'and 'validate.js'not in cmd else 'OK',
            log_bytes=log.stat().st_size,log_sha256=sha))
    table('Regression/Runs.csv',runs)
    diag=diagnostics(g)
    gitfiles=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
    evidence=[]
    for s in gitfiles:
        if not s or s.startswith('verification/Final/'):continue
        old=ROOT/s;new=sb/s
        if not new.is_file()or old.stat().st_mtime_ns==new.stat().st_mtime_ns:continue
        a=filehash(old);b=filehash(new)
        if a==b:
            evidence.append(dict(path=s,bytes=old.stat().st_size,workspace=a,rerun=b))
        elif s.startswith(('mechanical/Interface/Q26/','verification/','hardware/','firmware/','vision/','fabrication/')):
            raise ValueError(('different regenerated file',s))
    for n in ('Motion.json','Torque.csv','Station/WireMotion.json','Station/Clearance/Summary.json','Control/Tests.json'):
        check(any(x['path']=='mechanical/Interface/Q26/'+n for x in evidence),'missing rerun',n)
    table('Regression/Matched.csv',evidence)
    fea=[]
    for part in ('C61','PB1','PB2L'):
        for h in ('2.5','2.25'if part=='C61'else'1.75'):
            name='build/c6-fem/'+part+'-'+h+'.json'
            z=json.loads((sb/name).read_bytes())
            check(z['residual']<.000001 and abs(z['acc_m_s2']-29.41995)<1.e-7,'carrier solver',part,h)
            check((ROOT/name).read_bytes()==(sb/name).read_bytes(),'carrier repeat',part,h)
            fea.append(dict(item=part,mesh_mm=h,Young_MPa=z['E_MPa'],force_N=z['total_N'],acc_m_s2=z['acc_m_s2'],
                 tets=z['tets'],dof=z['dof'],down_mm=num(z['down_mm']),vm995_MPa=num(z['q995_MPa']),
                 peak_MPa=num(z['peak_vm_MPa']),residual=z['residual'],sha256=filehash(sb/name)))
    table('Regression/Carrier.csv',fea)
    wires=[]
    for key in NAMES:
        name='build/drive_mass/fine-'+key+'.npz'
        with np.load(sb/name)as new,np.load(ROOT/name)as old,np.load(IN/(key+'.npz'))as known:
            check(set(new.files)==set(old.files),'wire inputs',name)
            diff=max(peak(new[x]-old[x])for x in new.files)
            out=peak(new['new'][:,:12]-known['cable'])
            check(diff<1.e-8 and out<2.e-7,'wire drift',key,diff,out)
            wires.append(dict(path=key,frames=len(new['new']),arrays=len(new.files),repeat_max=diff,final_inputs_max=out,
                  result_CAD_cache_sha256=filehash(sb/name)))
    table('Regression/WireLoads.csv',wires)
    v={}
    for p in ('numpy','scipy','mujoco','shapely','ezdxf','gmsh','qdldl','scikit-fem','cadquery-ocp',
              'python-fcl','trimesh','opencv-contrib-python-headless','unicorn','reportlab','pymupdf'):
        try:v[p]=version(p)
        except PackageNotFoundError:continue
    result=dict(original_baseline=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip(),
           run_counts=dict(Counter(x['category']for x in runs)),zero_exit=sum(x['exit_code']==0 for x in runs),
           requires_interpretation=sum(x['result']=='REVIEW'for x in runs),structured_diagnostics=diag,
           regenerated_equal=len(evidence),Q26_equal=sum(x['path'].startswith('mechanical/Interface/Q26/')for x in evidence),
           equal_contents_bytes=sum(x['bytes']for x in evidence),environment=dict(platform=platform.system(),python=platform.python_version(),packages=v),
           scope='Only the working copy was used for new final calculations. Legacy generators used an isolated copy of tracked inputs, existing numerical caches as seeds and the corrected Pylon regression assertion. Matched.csv records rewritten files whose final byte contents agree. Repetition checks do not establish physical correctness.',
           logs='Per-run SHA256 is a record for comparison against the original local stdout archive. Re-running may vary with duration and platform. No output was taken from a live device.')
    data('Regression/Summary.json',result)
    print(result['run_counts'],len(evidence),result['zero_exit'],diag)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('evidence_dir',type=Path)
    parser.add_argument('--replay',action='store_true')
    parser.add_argument('--scripts',type=Path)
    args=parser.parse_args()
    g=args.evidence_dir.resolve()
    if args.replay:replay(g,args.scripts)
    regress(g)
