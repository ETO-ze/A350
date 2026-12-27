"""Independent gate checks. No connection to a robot, camera or PLC."""
from pathlib import Path
from tempfile import TemporaryDirectory
import io,contextlib
import numpy as np
from a350 import loom,flex,spec
from a350.__main__ import main
from a350 import fancheck,fan
from a350.vision import write
from a350.job import Job
from .production_paths import TESTS
from .flex_pack import D,read,save
def must_reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('negative test did not reject')
def validate():
    local=fancheck.validate()
    assert local['jig_positions']==209 and len(local['pairs'])==2
    for name,ix,replace in [('FanShape',1,'1.0'),('FanShape',2,'0'),('FanShape',3,'500'),
            ('FanGap',2,'nan'),('FanJig',2,'1.0'),('Ring',6,'-1'),('Ring',2,'AH3')]:
        def wrong(k):
            rows=fan.table(k)
            if k==name:rows[0][ix]=replace
            return rows
        must_reject(lambda:fancheck.validate(wrong))
    rows=np.array([[0.,70.,c,d,-79.,0.]for c in range(-106,-52)for d in range(-12,21,4)])
    c,d=rows[:,2:4].T
    observed=set();report=[]
    for n in (10,20):
        pred=loom.bounds(c,d,74.,n)
        for x,L in zip(rows,pred,strict=True):
            try:
                seg=flex.paths(x,only={'P3'},n=n)['P3']
                assert abs(seg.length-474.)<.0051,(n,x,seg.length)
                assert L>=474.
            except ValueError as e:
                if e.args!=(('insufficient slack','P3'),):raise
                assert L<474.
                if n==20:observed.add(tuple(x[2:4]))
            if n==10 and L<474.:
                a=loom.bounds(x[None,2],x[None,3],74.,0)[0]
                report.append([*x[2:4],round(a,4),round(float(L),4),
                          '表面弧长不足' if a<474. else '粗采样无余量'])
    assert observed=={(float(x),float(y))for x,y,_ in read(D/'Reject.csv')[1:]}
    r=loom.screen(rows)
    assert len(observed)==13 and r['rejected']==14 and r['P3_chord_only']==1
    save('Limits','J3_deg J4_deg 圆弧上界_mm n10折线上界_mm 拦截原因',report)
    a=np.array(rows[0])
    for j,(low,high) in enumerate(loom.LIMITS):
        for val in (low-.001,high+.001):
            t=a.copy();t[j]=val
            reason=loom.screen([a,t])['first']
            assert reason['axes']==['J'+str(j+1)]and reason['tick']==1
    for bad in [[],[list(a[:4])],[[0.,70.,np.nan,0.,0.,0.]],[[0.,np.inf,0.,0.,0.,0.]]]:
        must_reject(lambda:loom.screen(bad))
    source=spec.ROOT/'simulation'/'data'/'cycle.csv'
    ref=loom.screen(loom.load(source))
    header,first=source.read_text(encoding='utf-8-sig').splitlines()[:2]
    with TemporaryDirectory()as d:
        p=Path(d)/'cycle.csv'
        for head,line in [(header,''),(header.replace('J3','J2'),first),(header,first+'\n'+first),
                           (header,first[2:]),(header,first[0:2]+'nan,'+first.split(',',2)[2]),
                           (header,first.replace('park','')),('foo',first)]:
            p.write_text(head+'\n'+line,encoding='utf-8')
            must_reject(lambda:loom.screen(loom.load(p)))
        with contextlib.redirect_stdout(io.StringIO()):
            assert main(['dress','--pose','0','70','-53','20','-79','0'])==2
            assert main(['dress','--cycle',str(source),'--save',str(p.with_suffix('.json'))])==0
            must_reject(lambda:main(['dress','--cycle',str(source),'--save',str(source)]))
    runs=[]
    for i,t in enumerate([*TESTS,None]):
        j=t.job(controller_scale=2)if t else Job()
        check=loom.check_job(j)
        assert not check['rejected']
        if not t:assert abs(ref['P3_limit_margin_mm']-check['P3_limit_margin_mm'])<.00002
        runs.append(dict(case=i,program=t.index if t else 'film',
                   samples=len(j.frames),gap_mm=check['P3_limit_margin_mm'],tick=check['P3_closest_tick']))
    assert sum(t['samples']for t in runs)==71481
    write(D/'Domain.json',dict(runs=runs,probe=r))
    print('Q1-C',runs,'grid',len(rows),'coarse only',r['P3_chord_only'])
if __name__=='__main__':validate()
