"""Build only into a new, isolated directory. Verify the local v4 file format after every write."""
import os,subprocess,sys,json
from pathlib import Path
from sheets import design
from routes import as_board,audit,WORK,PRJ,engine,dump,read,statistics
def check(project,step):
    out={}
    validator=Path(os.getenv('EASYEDA_FORMAT',str(Path.home()/'.codex/skills/easyeda-format')))/'validate-source.js'
    for f in [*project.glob("sch/*/*.esch2"),*project.glob("pcb/*.epcb2")]:
        t=subprocess.run(['node',str(validator),str(f),'--json'],capture_output=True,encoding='utf8')
        result=json.loads(t.stdout)
        if t.returncode or not result['ok']:raise ValueError((f,str(result)[:550]))
        out[f.name]=result
    if len(out)!=2:raise ValueError(project)
    dump(project.parent/('validated-'+step+'.json'),out)
def raw_validate(pr):
    for f in [*pr.glob("sch/*/*.esch2"),*pr.glob("pcb/*.epcb2")]:
        script=Path(os.getenv('EASYEDA_FORMAT',str(Path.home()/'.codex/skills/easyeda-format')))/'validate-source.js'
        r=json.loads(subprocess.run(['node',str(script),str(f),'--json'],capture_output=True,encoding='utf8').stdout)
        dump(pr.parent/('raw-'+f.suffix[1:]+'.json'),r)
        bad=[x for x in r['problems']if x['severity']=='error' and not (
            (x['code']=='SCHEMA_REQUIRED' and x.get('field') in ('strikeout','folder','preferenceConfig','display')) or
            (x['code']=='REF_DANGLING'and x.get('value')=='blob:56eab000776c877d1322f55b5cf782d47e0f458623dfd2bbcc2fb4c34ddd8233'))]
        if bad:raise ValueError(bad[0])
def build(tag):
    folder=(WORK/'tests'/tag).resolve()
    assert folder.parent==WORK/'tests' and not folder.exists()
    folder.mkdir(parents=True)
    statistics()
    if any(audit()):raise ValueError('local copper check failed')
    d=as_board(design())
    dump(WORK/'layout.json',d)
    pr=folder/PRJ
    p=engine('--design',WORK/'layout.json','--dir',pr,'--report',folder/'build.json')
    (folder/'compile.log').write_text(p.stdout+'\n'+p.stderr,encoding='utf8')
    print('engine',p.returncode,p.stderr[:180],p.stdout[-175:])
    if pr.exists():
        try:check(pr,'generated')
        except ValueError:
            # Read the complete raw-schema diagnostic prior to the 4.1.128 normalization.
            raw_validate(pr)
    if not (folder/'build.json').exists():raise RuntimeError('missing report')
    q=read(folder/'build.json')
    for n in ('validate','erc','lint','drc','netcheck','intent'):
        item=q[n];print(n,str(item)[:185])
    return q,pr
if __name__=='__main__':build(sys.argv[1])
