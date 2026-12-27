from lookup import *
from contextlib import contextmanager
import shutil,time,hashlib,os
from fio import WORK as base
fmt=Path(os.environ.get('EASYEDA_FORMAT',str(Path.home()/'.codex/skills/easyeda-format')))
def frozen(p):
 return {f.relative_to(p).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in p.rglob('*') if f.is_file() and f.suffix in {'.eprj3','.epcb2','.esch2'}}
def readfile(p):return json.loads(p.read_text(encoding='utf8'))
def dump(f,o): f.write_text(json.dumps(o,ensure_ascii=False,indent=1),encoding='utf8')
def check(proj,log):
 assert proj.is_relative_to(base)
 results={}
 for f in [*proj.rglob('*.esch2'),*proj.rglob('*.epcb2')]:
  if '.tmp' in f.parts: continue
  loc=subprocess.run(['node',str(fmt/'validate-source.js'),str(f),'--json'],capture_output=True,encoding='utf8')
  m=json.loads(loc.stdout)
  if not m.get('ok'):print(m.get('problems',[])[:1]);raise ValueError(f)
  val=call('format','validate','--file',f)
  results[f.name]=[m,val]
  if not val.get('ok'):print(str(val)[:750]);raise ValueError(f)
 assert len(results)>=2
 dump(log/'format.json',results)
def pinpath(sid,proj):
 rows=call('session','list')
 rows=[r for r in rows if r.get('sessionId')==sid and r.get('status')=='alive']
 assert len(rows)==1,rows
 r=rows[0]
 assert r['headless'] and r['origin']=='cli' and Path(r['path']).resolve()==proj,r
def run(p,script,mode,name,**kwargs):
 p=Path(p).resolve()
 assert p.is_relative_to(base/'tests') and len(list(p.glob('*.eprj3')))==1
 proj=next(p.glob('*.eprj3'))
 info=readfile(proj)['profile']
 args={k:next(iter(info[v])) for k,v in {'board':'boards','sch':'schematics','page':'sheets','pcb':'pcbs'}.items()}
 args.update({'path':proj.as_posix(),'mode':mode,'pages':list(info['sheets'])},**kwargs)
 log=p.parent/name
 log.mkdir(exist_ok=False)
 check(p,log)
 before=frozen(p)
 dump(log/'before.json',before)
 if mode not in ('read','export','inspect','preview'):
  shutil.copytree(p,log/'before',ignore=shutil.ignore_patterns('.tmp'))
  assert frozen(log/'before')==before
 health=call('doctor')
 assert health['connected'] and health['versionMatch'] and health['bridgeVersion'].startswith('4.1.128.')
 existing=call('session','list')
 assert not any(r.get('status')=='alive' and r.get('path') and Path(r['path']).resolve()==proj for r in existing)
 op=call('open','--path',proj.as_posix(),'--headless','true',timeout=75)
 dump(log/'identity.json',dict(session=op,ids=args))
 assert op.get('headless') is True and Path(op['path']).resolve()==proj
 sid=op['sessionId']
 lock=base/('writer-'+str(sid)+'.lock')
 with lock.open('x',encoding='utf8') as f:json.dump([os.getpid(),args],f)
 print('headless',mode,flush=True)
 pending=False
 try:
  pinpath(sid,proj)
  for attempt in range(6):
   checknow=call('invoke','--session',sid,'--code','const ok=await eda.dmt_Project.waitForReady(__CLI__.args.path,4500); const p=await eda.dmt_Project.getCurrentProjectInfo(); return {ok,uuid:p?.uuid, name:p?.name};','--args',json.dumps({'path':args['path']}))
   print('ready',checknow['ok'],flush=True)
   if checknow['ok']:break
   time.sleep(.75)
  else:raise ValueError('not opened')
  pending=True
  try:
   reply=call('invoke','--session',sid,'--code-file',Path(script).resolve(),'--args',json.dumps(args,ensure_ascii=False,separators=(',',':')),'--timeout','175000',timeout=190)
   pending=False
  except ValueError as e:
   if 'TIMEOUT' not in str(e) and 'executionState' not in str(e):pending=False
   raise
  pinpath(sid,proj)
  dump(log/'native.json',reply)
  print(sorted(reply.keys()),flush=True)
 finally:
  if not pending:
   pinpath(sid,proj)
   end=call('session','close','--session',sid,'--destroy','true')
   assert end['status']=='closed' and end['sessionId']==sid
   dump(log/'close.json',end)
   lock.unlink()
   time.sleep(.3)
   dump(log/'after.json',frozen(p))
 return reply
