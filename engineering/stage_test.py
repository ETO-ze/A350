"""Exercise every public lookup, corrupted inputs and a few illegal fixture states."""
import copy,sys,subprocess,tempfile,json,fitz
from collections import Counter
from pathlib import Path
from a350.stages import Stages,load as database,STORE
from .station_assign import anchors,contacts
from .station_order import load,read
from .screw_packs import location,PDF
from .paper import U

def refusal(fn,error=ValueError):
    try:fn()
    except error:return 1
    raise AssertionError('bad lookup or schedule accepted')

def regress():
    maps=database(STORE)
    a=Stages(maps)
    tests=negative=0
    for kind,items in [('卡号',a.card),('工序',a.op),('袋号',a.bag),('位号',a.place),('STEP',a.body)]:
        for k,r in items.items():
            for inp in [k,k.lower()]:
                assert a.lookup(inp)==(kind,k)
                obj=a.query(inp,True)
                assert obj['卡片']['卡号']==r['卡号']
                if kind=='STEP':assert r['STEP']in obj['实体'][r['工序']]
                if kind=='位号':assert obj['螺钉']['位号']==r['位号']
                if kind=='工序':assert a.query('OP-'+k)==a.query(k)
                tests+=1
    for k,r in a.details.items():
        assert a.query(k)['局部详图']==r and a.query(k[1:])['局部详图']==r
        tests+=2
    for tag,k in a.qr.items():
        assert a.query(tag)==a.query(k)
        for bad in (tag.lower(),tag+'0',tag.replace('/DR1/','/DR2/'),tag.replace(k,'S000'),tag.rsplit('/',1)[0]):
            negative+=refusal(lambda:a.lookup(bad))
    for bad in ['','S000','S112','../places','O000','O45','-1','OP-S010','OP-','1234','07/HA','H-D1-0','O+9','08/H-P0-1#']:
        negative+=refusal(lambda:a.query(bad))
    for k in maps:
        if k in ('Cards','Details','Operations','Bags','Fasteners','Stages','Access','Clearance','Shift'):
            db=dict(maps);db[k]=db[k][1:]
            negative+=refusal(lambda:Stages(db))
    for step,field,bad in [('FN','前序','FD'),('W2','前序','W2'),('FT','前序','END'),('E9','前序','E8'),
                          ('LQ','前序','L3'),('CW','袋号','S001'),('Q1','移交','Q2')]:
        db=dict(maps);db['Operations']=[dict(t)for t in maps['Operations']]
        entry=next(r for r in db['Operations']if r['工序']==step)
        entry[field]=bad
        negative+=refusal(lambda:Stages(db))
    assert set(a.query('H-D1-2')['螺钉']['临时摆放']['让开'])=={'06/AHLOCK','06/AHUNLOCK','06/AH3'}
    assert a.query('07/HA-V3')['成机后挡住']==['CP02-7']
    assert a.query('K26.02')['螺钉']['临时摆放']['让开']==['02/EM']
    assert len(a.query('S034')['全部位号'])==4
    assert all(any(u['分类']=='VENDOR'for u in t['终态占道'])for t in a.query('S034')['全部位号'])
    assert all(not any(row[7:])for row in read(STORE/'Record.csv'))
    p=load();pairs=anchors(p)
    failed=0
    for key,parts in pairs.items():
        w=p.steps[p.assigned[key]]
        for z in parts:
            w.current.remove(z)
            failed+=refusal(lambda:anchors(p),AssertionError)
            w.current.add(z)
    assert failed==1038
    # 1) put a late obstacle inside a fixture, 2) leave the necessary part out.
    for tag,obj in [('FA','07/HA-V3'),('B1','01/W01_W01E')]:
        w=p.steps[tag];assert obj not in w.current;w.current.add(obj)
        failed+=refusal(lambda:contacts(p),AssertionError)
        w.current.remove(obj)
    def call(*args,ok=True):
        t=subprocess.run([sys.executable,'-B','-X','utf8','-m','a350','stage',*args],capture_output=True)
        assert t.returncode==(0 if ok else 2),t.stderr[:200]
        if ok:return json.loads(t.stdout)
    assert call('O27')==a.query('O27')
    assert call('OP-F5','--parts')==a.query('F5',True)
    call('S112',ok=False)
    with tempfile.TemporaryDirectory()as folder,fitz.open(PDF)as paper:
        f=Path(folder)/'label.png'
        n=86;x,y=location((n-1)%15)
        clip=fitz.Rect((x+42.4)*U,(y+9.6)*U,(x+62.4)*U,(y+29.4)*U)
        paper[(n-1)//15].get_pixmap(clip=clip,dpi=203,colorspace=fitz.csGRAY).save(f)
        assert call('--image',str(f))==a.query('S086')
        call('H-D1-1','--image',str(f),ok=False)
        bad=Path(folder)/'Stages';bad.mkdir()
        for k in ['Checks.json',*json.loads((STORE/'Checks.json').read_bytes())['inputs']]:
            (bad/k).write_bytes((STORE/k).read_bytes())
        (bad.parent/'Screws').mkdir()
        for k in json.loads((STORE/'Checks.json').read_bytes())['sources']:
            (bad.parent/k).write_bytes((STORE.parent/k).read_bytes())
        assert database(bad)==maps
        (bad/'Bags.csv').write_bytes((bad/'Bags.csv').read_bytes().replace(b'S001',b'S005'))
        negative+=refusal(lambda:database(bad))
    print(dict(lookup_tests=tests,labels=len(a.qr),invalid_indices=negative,invalid_stations=failed,commands=5))
if __name__=='__main__':regress()
