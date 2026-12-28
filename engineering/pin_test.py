"""Exercise the complete printed workflow with read-only injected table faults."""
import hashlib,json,unittest
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
from functools import lru_cache
from a350 import linebook,plug
from a350.plug import ROOT,OUT,Kit,read,run

@lru_cache(None)
def original(path):
    return read(path)
def changed(file,keys,field,replacement):
    """Return a fresh CSV reader with one faulty field. Keep actual files intact."""
    target=ROOT/(file+'.csv')
    rows=original(target)
    matching=[j for j,r in enumerate(rows)if r[:len(keys)]==list(keys)]
    if len(matching)!=1:raise AssertionError((target,keys,len(matching)))
    i,=matching
    if rows[i][field]==replacement:raise AssertionError((keys,field,replacement))
    def reader(path):
        out=[r.copy()for r in original(path)]
        if path==target:out[i][field]=replacement
        return out
    return reader
def faults(a):
    for h in a.headers.values():
        b,n=h.socket.split('.')
        for p in h.pads:
            table='Pads'if b=='S2'else'Pin-Net'
            name='hardware/'+b+'/Documents/'+table
            key=(n,str(p.pin))
            yield name,key,2,'OPEN'
            yield name,key,3,str(p.board[0]+.02)
        yield 'hardware/'+b+'/Assembly/Placement',(n,),11,'20.115'
        if h.contact:
            key=(h.cable,h.socket)
            yield 'wiring/Mates',key,3,'SPH-002T-P0.5L'
            yield 'wiring/Mates',key,6,'1.23'
    for k in a.rail:yield 'wiring/Terminals',(k,),6,'1.125'
    for k in a.x51:
        yield 'wiring/Cabinet/X51',(k,),4,'SA00'
        yield 'wiring/Cabinet/Terminals',(k+'I',),2,'UNRELATED'
    for k,z in a.lines.items():
        if k in a.tags:
            yield 'wiring/Cabinet/TagData',('P' if z[1]=='AIR' else 'E',k,z[11],z[2]),4,z[2]
    for k in a.cuts:yield 'assembly/Drive/CutRecord',(k,),1,'22'
    for k,v in [('C02-B','185'),('C01-C','555'),('C01-S2','140'),('C02-S1','145'),('C02-S2','205')]:
        yield 'assembly/Drive/Cut',(k,),6,v
    for k in ['S2','FIO']:yield 'wiring/Rack/Transforms',(k,),7,'0.5'
    for k in [('H01-1','FIO.J9.6'),('H02-3','FIO.J10.1'),('I01-1','X41.03')]:
        yield 'wiring/Conductors',(k[0],),8,k[1]

class TestPinBook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=Kit()
    def test_all_ids(self):
        self.assertEqual(len(self.a.catalog),1285)
        for name in self.a.catalog:
            item=self.a.find(' '+name.lower()+' ')
            self.assertIn(item['default_page'],item['pages'],name)
            self.assertTrue(all(1<=i<=41 for i in item['pages']))
            self.assertTrue(item['leads'])
            self.assertTrue({r['id']for r in item['leads']}.isdisjoint({r['id']for r in item['related']}))
            if name.startswith('TAG-'):
                self.assertEqual(len(item['leads']),1)
                self.assertEqual('TAG-'+item['leads'][0]['tag'],name)
        for n,h in self.a.headers.items():
            self.assertEqual({r['id']for r in self.a.find(n)['leads']},{p.lead for p in h.pads})
            for p in h.pads:self.assertEqual(self.a.find(p.name)['leads'][0]['id'],p.lead)
        for n in ('S2.J9.7','S2.J9.8','S2.J7.4','S2.J7.5','J9','S2.J90','J25','TAG-4-27C','', '12.0'):
            with self.assertRaises(ValueError):self.a.find(n)
    def test_geometry(self):
        h=self.a.headers
        self.assertEqual((h['S2.J9'].order,h['S2.J9'].face,h['FIO.J9'].order,h['FIO.J9'].face),('右','左','下','下'))
        self.assertEqual({k for k,p in h.items()if p.order=='上'},{'S2.J7','S2.J25','S2.J26'})
        self.assertEqual({k for k,p in h.items()if p.order=='下'},{'FIO.J9'})
        self.assertEqual(sum(p.order=='右'for p in h.values()),22)
        self.assertEqual(sum(p.face is None for p in h.values()),5)
        for h in h.values():
            for p in h.pads:
                x,y=p.board
                a,b=(-y-14.5,x-49.5)if h.socket.startswith('S2')else(x+14.5,y-49.5)
                self.assertAlmostEqual(a,p.tray[0]);self.assertAlmostEqual(b,p.tray[1])
    def test_order(self):
        a=self.a
        for term in ('FIO.J1.1','X41.01','X51.09','X51.09F','SA09','PS1.1','I01-1','TX-20','TAG-1-05A'):
            x=a.find(term)
            self.assertEqual({r['id']for r in x['leads']+x['related']},{'SA09','I01-1','TX-20'})
            self.assertEqual(x['through'][0]['device'],'PS1.1')
        self.assertEqual(a.find('VL-18')['leads'][0]['length'],'145')
        self.assertEqual([r['id']for r in a.find('VL-18')['x51']],['X51.14','X51.15'])
        self.assertEqual(sum(not a.bridge(n)['outer']for n in a.rail),8)
        for n in ('V1.1','V2.2','V3.1'):
            self.assertTrue(a.find(n)['mixed_media'])
            self.assertFalse(a.find(n,'AIR')['mixed_media'])
            self.assertTrue(all(r['domain']=='AIR'for r in a.find(n,'AIR')['leads']))
            with self.assertRaises(ValueError):a.find(n,'IN')
        self.assertEqual([r['id']for r in a.find('LINE-25')['leads']],[f'AX-{n:02}'for n in range(2,13,2)])
        self.assertEqual([r['length']for r in a.find('C02-B')['leads']],['245','245'])
        self.assertEqual(a.find('C01-2')['leads'][0]['id'],'CN-06')
    def test_existing_book(self):
        report=json.loads((OUT/'Checks.json').read_bytes())
        self.assertEqual(report['queries'],len(self.a.catalog))
        for name,sha in report['sha256'].items():
            p=ROOT/'wiring'/'Cabinet'/name if name.startswith('A350-Cabinet-')else OUT/name
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),sha)
        self.assertEqual(set(r[0]for r in read(OUT/'Cut.csv')),set(self.a.cuts))
        self.assertEqual(set(r[0]for r in read(OUT/'Index.csv')),set(self.a.lines))
        self.assertEqual(set(r[3]for r in read(OUT/'Bench.csv')),{k for k,r in self.a.lines.items()if r[1]=='IN'})
    def test_image(self):
        with TemporaryDirectory()as data:
            file=Path(data)/'first.png'
            pars=SimpleNamespace(key='X41.01',family=None,page=None,image=file)
            result=run(pars)
            self.assertEqual(result['image']['page'],17)
            self.assertEqual(file.read_bytes()[:8],b'\x89PNG\r\n\x1a\n')
            with self.assertRaises(FileExistsError):run(pars)
            pars.page=40
            with self.assertRaises(ValueError):run(pars)
            pars.image=None
            with self.assertRaises(ValueError):run(pars)
    def test_injected_faults(self):
        tests=list(faults(self.a))
        for fault in tests:
            variant=changed(*fault)
            with self.subTest(fault=fault):
                with patch.object(linebook,'read',variant),patch.object(plug,'read',variant):
                    with self.assertRaises(ValueError):Kit()
        print('injected',len(tests),'source changes')
if __name__=='__main__':unittest.main()
