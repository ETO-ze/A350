"""Transient Q26Z cases. No filled report kept."""
import csv,json
from copy import deepcopy
from pathlib import Path
from decimal import Decimal as D
from tempfile import TemporaryDirectory
from a350 import level26 as n
from .q26_gauge_test import synthetic


def raw():
    rows=list(n.form())
    for r in rows:
        k=r[0].split('.')[-1]
        if k in ('LOT','REF'):v='SYNTHETIC-COLD'
        elif k=='U':v='.02'
        elif k in ('D1','D2','D3'):v='11.20'
        elif k in ('DX','DY'):v='.30'
        elif k=='YAW':v='.20'
        else:v=r[3]
        r[4]=v
    return rows


def run():
    sample=raw();idx={r[0]:i for i,r in enumerate(sample)}
    assert len(idx)==34
    with TemporaryDirectory(prefix='cold-Q26Z')as dir:
        p=Path(dir)/'record.csv'
        to=Path(dir)/'gap.csv'
        n.save(p,sample)
        o=n.check(n.parse(p))
        assert o['status']=='cold_review'and not o['order']and not o['motion']
        assert all(g['gap_mm']==[D('.78'),D('.82')]and g['in_tuning_band']for g in o['tools'].values())
        n.copy_gaps(o,to)
        with to.open(encoding='utf-8-sig',newline='')as f:
            filled={r[0]:r[4]for r in list(csv.reader(f))[1:]if r[4]}
        assert len(filled)==4 and all(k.endswith(('GAP.LO','GAP.HI'))for k in filled)
        rows=synthetic()
        for r in rows:
            if r[0]in filled:r[4]=filled[r[0]]
        test=Path(dir)/'fit.csv'
        n.save(test,rows)
        ok=n.fit26.review(n.fit26.parse(test))
        assert ok['status']=='manual_review'and abs(ok['tools']['T2']['D04_seat_mm']['remaining']-.107)<.001
        try:n.copy_gaps(o,to)
        except FileExistsError:pass
        else:raise AssertionError('replaced')
        assert n.parse(p)['LOT']=='SYNTHETIC-COLD'
        failures=[]
        def reject(rows,name):
            with p.open('w',encoding='utf-8-sig',newline='')as f:
                csv.writer(f).writerows([n.HEAD,*rows])
            try:r=n.check(n.parse(p))
            except ValueError:failures.append(name);return
            assert r['status']=='hold'and r['issues'],(name,r)
            try:n.copy_gaps(r,Path(dir)/'must_not_exist.csv')
            except ValueError:pass
            else:raise AssertionError(name)
            failures.append(name)
        for s in ('T1','T2'):
            for key,v in {'H':'9.96','D2':'11.04','D3':'11.54','P1':'.54',
                          'P2':'0','U':'0','U2':'-1','A':'4.15','B':'4.25','DX':'1.02',
                          'DY':'1.01','YAW':'.255','HW':'4.35','HR':'3.98','HT':'.15',
                          'D1':'NaN','P3':'=1','T':'2e0','W':'11,0'}.items():
                c=deepcopy(sample)
                k=s+'.'+{'T':'H','W':'P1','U2':'U'}.get(key,key)
                c[idx[k]][4]=v
                reject(c,k)
        for key,v in [('LOT',''),('LOT','+cmd'),('REF','N/A'),('REF','-10')]:
            c=deepcopy(sample)
            c[idx[key]][4]=v
            reject(c,key)
        reject(sample[:-1],'short')
        reject(sample+[sample[4]],'duplicate')
        c=deepcopy(sample);c[0][3]='stale';reject(c,'stale template')
        # Largest projection and smallest depth occur on different trials.
        c=deepcopy(sample);c[idx['T1.P1']][4]='.46';c[idx['T1.D3']][4]='11.12'
        reject(c,'unpaired extrema')
        # The 0.90 reference still passes the static-only check.
        c=deepcopy(sample)
        for x in c:
            if x[0].endswith(('.D1','.D2','.D3')):x[4]='11.30'
        with p.open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows([n.HEAD,*c])
        r=n.check(n.parse(p))
        assert r['status']=='cold_review'and all(not t['in_tuning_band']for t in r['tools'].values())
    report=dict(template=n.tag(),fields=len(idx),valid_simulations=2,transfer=4,refused=len(failures),
                real_trials=0,overwrites=0,offline=True)
    print(report)
    (n.BASE/'Tests.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':run()
