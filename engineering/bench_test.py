"""Exercise every portable reference and compare to live C6 source records."""
from .bench_release import verify_sources,selection,ARCH,OUT,BENCH
from .station_order import ROOT,DR,read,digest
from a350 import handbook as h
from a350.plug import Kit
from a350.stages import Stages
import io,json,zipfile,sys,subprocess

def rejects(fn):
    try:fn()
    except (ValueError,KeyError):return 1
    raise AssertionError('unexpected success')
def run():
    verify_sources()
    d=h.Desk();s=Stages();a=Kit()
    names=set();bad=0
    for key,refs in d.keys.items():
        q=d.find(key)
        assert len(q['结果'])>=len(refs)
        assert d.find(key.lower())==q
        for t in q['结果']:
            assert t['页'] and all(1<=p['B']<=580 for p in t['页'])
            assert t in d.find(key,t['类别'])['结果']
        names.update(refs)
    assert names==set(map(str,range(5298)))
    for i in range(1,581):
        assert d.find(f'B{i:03}','book')['结果'][0]['页'][0]['B']==i
    for key in a.catalog:
        q=a.find(key);one,=d.find(key,'pin')['结果']
        assert {int(r['图号'].split()[-1])for r in one['页']if r['图号'].startswith('P ')}==set(q['pages'])
        for r in q['leads']+q['related']:
            assert r['id']in one['说明']and r['a']in one['说明']and r['b']in one['说明']
    for k,r in s.place.items():
        c,=d.find(k,'bolt')['结果']
        assert c['页'][0]['B']==4+int(r['卡号'][1:])
        assert c['页'][1]['B']==74+int(s.bag[r['袋号']]['袋图页'])
        if k in s.motion:assert all(v in c['说明']for v in s.motion[k])
    for label,bag in s.qr.items():
        assert d.find(label)==d.find(bag)
        for v in [label+'0',label.lower(),label.replace('DR1','DR2')]:bad+=rejects(lambda:d.find(v))
    for k in ('','B581','B000','B-2','C6-NONE','/path','S112','H-D4-3','../S01','OP-O27'):
        bad+=rejects(lambda:d.find(k))
    assert d.find('OP-F5')==d.find('F5','op')
    assert d.find('H‑D1‑2')==d.find('H-D1-2')
    assert {e['类别']for e in d.find('P03')['结果']}=={'pin','part','page'}
    from decimal import Decimal
    trace=read(ROOT/'procurement/Drive/Trace.csv')
    used={x[0]for x in trace if Decimal(x[16])>0}
    assert len(used)==451
    for k in {r[0]for r in trace}:
        expected=sum(Decimal(x[16])for x in trace if x[0]==k)
        t,=d.find(k,'sku')['结果']
        assert Decimal(t['说明'].split()[2])==expected,(k,expected,t['说明'])
    assert d.find('ISO-SH3-10','sku')['结果'][0]['说明'].startswith('C6 净用量 34 ')
    assert d.find('ISO-SH3-8','sku')['结果'][0]['说明'].startswith('C6 净用量 52 ')
    assert len(used)==sum(1 for r in d.data if r[0]=='sku'and not r[2].startswith('C6 净用量 0 '))
    for key in ('X41.01','S086','H-D1-2','OP-F5','07/HA-V3','B580'):
        cli=subprocess.check_output([sys.executable,'-X','utf8','-B','-m','a350','bench',key,'--json'],cwd=ROOT)
        assert json.loads(cli)==d.find(key)
    manifest=json.loads((BENCH/'Distribution.json').read_bytes())
    assert digest(ARCH)==manifest['sha256']
    with zipfile.ZipFile(ARCH)as outer:
        for k,f in selection().items():
            assert outer.read(k)==f.read_bytes(),k
        for board,inside in [('S2',{'G1','G2','G3','G4'}),('FIO',set()),('MT4',set())]:
            group=[k for k in outer.namelist()if k.startswith('hardware/'+board+'/')]
            for ext in ['eprj3','epcb2','esch2','ecfg','evar','ipc']:
                assert sum(k.endswith('.'+ext)for k in group)==1
            name,=[k for k in group if k.endswith('Gerber.zip')]
            with zipfile.ZipFile(io.BytesIO(outer.read(name)))as z:
                types=[k.split('.')[-1]for k in z.namelist()]
                assert set(types)&{'G1','G2','G3','G4'}==inside
                assert all(types.count(t)==1 for t in inside|{'GBL','GTL','GKO','GBS','GTS'})
                assert types.count('DRL')==2
    print('Bench',len(d.keys),'keys',len(names),'records',len(a.catalog),'wire references',bad,'rejected inputs','3 complete PCB projects')
if __name__=='__main__':run()
