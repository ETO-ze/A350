"""Self-tests with temporary geometric proxies. No supplier approval implied."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from .qc_request import *
from .qc_return import Report,check,intake
from .qc_solid import *
from .wrist_parts import nominal,build_station,get,T,export_step
from a350.vision import write as config

def synthetic(root):
    import fitz
    with fitz.open()as doc:
        q=doc.new_page();q.insert_text((30,60),'SYNTHETIC ONLY. No vendor data.')
        doc.save(str(root/'Demo.pdf'))
    rows=[]
    for f in fields():
        value=f.target if f.kind in ('三值','数值')else 'Y'if f.kind=='确认'else'SYNTHETIC ONLY'
        if f.key=='CODE':value='9120-011M-000-000-SQ-TEST'
        limit=value if f.kind=='三值'else''
        rows.append(f.fixed()+[value,limit,limit,'Demo.pdf','1','SIMULATED'])
    return rows

def main():
    passed=[]
    with TemporaryDirectory(prefix='A350-test-')as td:
        path=Path(td)
        template=synthetic(path)
        ids={r[0]:i for i,r in enumerate(template)}
        def test_table(name,changes,tag):
            data=deepcopy(template)
            if name=='duplicate':data.append(data[-1])
            if name=='missing-row':data.pop()
            for k,i,val in changes:data[ids[k]][i]=val
            write(path/'Return.csv',HEAD,data)
            r=Report();intake(path,r)
            assert tag in {t[0]for t in r.issues},(name,r.issues)
            passed.append(name)
        for name,key,i,v,kind in [
          ('wrong-schema','M4',4,'19','FORM'),('explicit-deviation','A61',6,'N','REFIT'),
          ('inverted-limits','M4',7,'21','VALUE'),('empty','POWER',6,'','VALUE'),
          ('unknown-order','CODE',6,'9120-011M-000-000-SQ-yyyy','VALUE'),
          ('non-finite','GM',6,'NaN','VALUE'),('increase-mass','G1',6,'221','LOAD'),
          ('outside-pdf','M4',9,'../Demo.pdf','PDF'),('unknown-pdf','MAIN',9,'Missing.pdf','PDF'),
          ('excluded-page','DUST',10,'2','PDF'),('excess-thread','M4',7,'17.95','REFIT'),
          ('near-pin-bottom','PIN',8,'4.0','REFIT'),('release-too-short','STEM',8,'16','TRAVEL')]:
            test_table(name,[(key,i,v)],kind)
        for name in ('duplicate','missing-row'):test_table(name,[],'FORM')
        test_table('axial-stack',[('SIP',6,'24.5'),('SIP',8,'24.5')],'CHAIN')
        write(path/'Return.csv',HEAD,template)
        r=check(path)
        assert len(r.issues)==4 and all(x[0]=='STEP' for x in r.issues)
        passed.append('missing-STEP')
        A=nominal(build_station())
        for k,names in {'SIP':['M01','SIP-P1','SIP-P2'],'Master':['QC-M','M8M'],
                        'Tool1':['T1-QC','T1-M8'],'Tool2':['T2-QC','T2-M8']}.items():
            items=[(n,move(get(A,n),T),'888888')for n in names]
            export_step(items,path/(k+'.step'))
        print('table checks',len(passed),flush=True)
        r=check(path)
        assert not r.issues,(r.issues,r.overlaps[:6])
        assert r.summary()['status']=='MANUAL_REVIEW'and r.customer==156 and r.received==9
        print('synthetic complete',r.pairs,r.narrow,flush=True)
        sources={k:path/(k+'.step')for k in NAMES}
        models=load(sources,Report())
        g=reference()
        def displaced(label,key,n,delta):
            bad=Report()
            data={k:v.copy()for k,v in models.items()}
            data[key][n]=data[key][n].lift(delta)
            registered(data,bad)
            assert any(row[:2]==['FRAME',key]for row in bad.issues)
            passed.append(label)
        displaced('wrong-frame','Tool1',0,101.)
        bad=Report();expected({**models,'SIP':models['SIP'][:1]},bad)
        assert sum(c[0]=='FEATURE'for c in bad.issues)==2
        passed.append('absent-dowels')
        bad=Report();expected({**models,'Master':models['Master'][:1]},bad)
        assert any(c[1]=='Master/M8'for c in bad.issues)
        passed.append('absent-module')
        for label,key,sh in [
          ('obstructed-screw','Gauges',box(19.,21.,3.,6.,19.,21.)),
          ('SIP-NoGo','NoGo',box(-5.,5.,23.5,24.2,-30.,-28.)),
          ('truck-vs-wrist','Robot',box(-6.,6.,-9.,-2.,9.,12.)),
          ('bent-hose','Umbilical',box(-2.,2.,24.5,38.1,-93.,-87.))]:
            bad=Report();pairs(bad,label,[Solid.body('fault',sh)],g[key])
            assert bad.overlaps,label
            passed.append(label)
        intruder=Solid.body('end wall',box(10.,11.,58.235,58.280,-1.,1.))
        for label in ('T1','T2'):
            trial=Report()
            # Clear at 2.20 mm. Hits the unshown .08 mm travel band.
            pairs(trial,label,[intruder],[x for x in g[label]if 'pilot_M03' in x.name])
            assert trial.pairs==1 and not trial.overlaps
            pairs(trial,label,[intruder],[nose_sweep()])
            assert len(trial.overlaps)==1 and abs(trial.overlaps[0][-1]-.09)<1.e-5
            passed.append(label+'-pilot-float')
        (path/'Master.step').write_text('invalid specimen',encoding='ascii')
        assert any(x[:2]==['STEP','Master']for x in check(path).issues)
        passed.append('damaged-file')
        summary=dict(scope='Ephemeral synthetic controls only. No order code, files, drawings, evidence or dimensions from a supplier have been received or accepted.',
            table_rows=len(r.checks),ephemeral_solids=r.received,customer_solids=r.customer,checks=r.pairs,
            broadphase_candidates=r.narrow,overlaps=len(r.overlaps),dummy_outcome=r.summary()['status'],
            negative_controls=len(passed),caught=passed)
        print(summary,flush=True)
        config(DEST/'ReturnTests.json',summary)
if __name__=='__main__':main()
