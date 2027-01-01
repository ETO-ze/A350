"""Inventory, copy minimal inputs or compare an isolated numerical replay.

Only standard-library files are imported. The new workspace has no site
configuration, connection to controllers, VCS or precomputed solver cache.
All source and target paths are local. This script never launches a job.
"""
from __future__ import annotations
import argparse,csv,json,shutil
from pathlib import Path
from collections import Counter
from .final_verify import ROOT,V,LEDGER,sources,digest,test,safe,unique,csvin,check_ledger

INDEX=V/'Regression/Independent.csv'
STATS=V/'Regression/Independent.json'
MODULES='model inverse reach forward contacts services power tolerance sil bus cold wire inputs vac_faults observation posegate flex:loads fem flex:maps stress coupling dock stock capture direct base section lips slide transfer landing copper network records kit'.split()

def results():
    for p in sorted(V.rglob('*')):
        if not p.is_file():continue
        n=p.relative_to(V)
        if n.parts[0]in ('Regression','Inputs'):continue
        if n.as_posix()in ('Status.json','Files.csv','Electrical/Native.json','README.md','Methods.md','A350-Q26-Verification.pdf'):continue
        yield p
def external(folder):
    folder=folder.resolve()
    test(folder!=ROOT and ROOT not in folder.parents and folder not in ROOT.parents,'use a separate destination')
    return folder
def copy_inputs(folder):
    folder=external(folder)
    test(not folder.exists(),'fresh directory required',folder)
    entries=csvin(LEDGER)
    check_ledger(entries)
    expected=[p.relative_to(ROOT).as_posix()for p in sources()]
    test(expected==[z['path']for z in entries],'unexpected source set')
    blocked=set(results())|{INDEX,STATS,V/'A350-Q26-Verification.pdf',V/'Status.json'}
    needed=[s for s in sources()if s not in blocked]
    folder.mkdir(parents=True,exist_ok=False)
    for s in needed:
        out=folder/s.relative_to(ROOT)
        out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(s,out)
        test(digest(s)==digest(out),'copy error',s)
    print('Input copy',len(needed),'files;',len(set(results())),'outputs withheld. No solver launched.')

def compare(folder):
    folder=external(folder)
    test(folder.is_dir(),'missing directory',folder)
    rows=[]
    for p in results():
        k=p.relative_to(ROOT).as_posix()
        q=safe(folder,k)
        if q.exists():test(not p.samefile(q),'aliased result',k)
        a=digest(p);b=digest(q)if q.is_file()else 'MISSING'
        rows.append(dict(path=k,workspace=a,rerun=b,bytes=p.stat().st_size,identical=int(a==b)))
    return rows

def summary(rows):
    return dict(modules=MODULES,recomputed_files=len(rows),matching=sum(int(r['identical'])for r in rows),
        by_area=dict(Counter(Path(t['path']).parts[2]for t in rows)),
        note='Separate workspace from extracted trajectory/mass inputs. Local C host, solver caches, meshes from STEP, solid intersections, firmware probes, contact integration, services and CAM recomputed. No re-extraction of starting trajectories, EDA native run, existing regression ledger or static document counted here. Equality cannot prove the physical assumptions.')

def check_archived():
    trial=csvin(INDEX)
    test(unique(trial,'path')and len(trial)>100,'comparison set')
    test([s['path']for s in trial]==[p.relative_to(ROOT).as_posix()for p in results()],'replay scope')
    info=json.loads(STATS.read_bytes())
    test(summary(trial)==info and info['matching']==len(trial),'replay mismatch')
    for z in trial:
        p=safe(ROOT,z['path'])
        test(p.stat().st_size==int(z['bytes']) and digest(p)==z['workspace']==z['rerun'],'rerun changed',z['path'])
    return len(trial)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['prepare','compare','record'])
    ap.add_argument('directory',type=Path)
    args=ap.parse_args()
    if args.mode=='prepare':
        copy_inputs(args.directory)
        return
    trial=compare(args.directory)
    errors=[r['path']for r in trial if not r['identical']]
    print('Matched',len(trial)-len(errors),'of',len(trial),'numerical outputs')
    if errors:
        print('Examples',errors[:8]);raise SystemExit(1)
    if args.mode=='record':
        with INDEX.open('w',encoding='utf-8-sig',newline='')as f:
            out=csv.DictWriter(f,fieldnames=list(trial[0]),lineterminator='\n')
            out.writeheader();out.writerows(trial)
        STATS.write_text(json.dumps(summary(trial),ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
        check_archived()
if __name__=='__main__':main()
