"""Offline checks for Drive assemblies, trace-by-ID, stock and procurement."""
import hashlib,json,unittest,zipfile
from collections import Counter
from decimal import Decimal
from tempfile import TemporaryDirectory
from pathlib import Path
from a350 import linebook as wires,quote as q
from a350.spec import ROOT
P=ROOT/'assembly'/'Drive'
D=q.BASE/'Drive'

class DriveTests(unittest.TestCase):
    def test_archive(self):
        meta=json.loads((P/'Readback.json').read_bytes())
        self.assertEqual(sum(t['count']for t in meta['checks'].values()),2054)
        self.assertEqual(len(meta['checks']),17)
        with zipfile.ZipFile(P/meta['file'])as z:
            file,=z.namelist()
            h=hashlib.sha256()
            products=Counter()
            with z.open(file)as f:
                for r in f:
                    h.update(r)
                    if b"= PRODUCT('"in r:products[r.split(b"'")[1].decode('ascii')]+=1
            self.assertEqual(h.hexdigest(),meta['step_sha256'])
        for item in ('K16_K16','K17-2_K17','K19_K19','M1','M2V','M2D','M3','M4','M5','M6'):
            self.assertEqual(products[item],0,item)
        for item in ('K16Y','K17-1_K17','K17Y','K19Y','K16.01_SH3-30','K19.01_SH4-25'):
            self.assertEqual(products[item],1,item)
    def test_kit(self):
        old,cuts,member=wires.records()
        new,stock,users=wires.drive_records()
        self.assertEqual(member,users)
        delta={k:(cuts[k][8],r[8])for k,r in stock.items()if cuts[k][8]!=r[8]}
        self.assertEqual(delta,{'C01-C':('555','585'),'C01-S2':('140','195'),'C02-S1':('145','195'),
                                'C02-S2':('205','210'),'C02-B':('185','245')})
        self.assertEqual(len(new),273)
        self.assertEqual([a[:5]+a[6:]for a in old],[a[:5]+a[6:]for a in new])
        self.assertEqual({a[0]:a[1]for a in wires.read(P/'CutRecord.csv')},{k:r[8]for k,r in stock.items()})
        self.assertEqual({u[0]for u in wires.read(P/'Travel.csv')if u[-2]!=u[-1]},{'AX-12','C01-C'})
        self.assertEqual({r[0]:r[1]for r in wires.read(P/'Travel.csv')if r[0].startswith('C01-')},
                         {'C01-B':'P1','C01-C':'P2 P3'})
        self.assertEqual(len(wires.read(P/'Joins.csv')),29)
        self.assertEqual(len(wires.read(P/'Pairs.csv')),1485)
    def test_animation(self):
        m=json.loads((P/'Blender.json').read_bytes())
        with (ROOT/'blender'/m['file']).open('rb')as f:
            self.assertEqual(hashlib.file_digest(f,'sha256').hexdigest(),m['sha256'])
        self.assertEqual((m['native_keys'],m['fittings'],m['curves'],m['evaluated_frames']),(85,37,118,2725))
        for k in ('centre_mm_line_tick','radius_mm_line_tick'):self.assertLess(m[k][0],.001)
        a=json.loads((P/'Sampling.json').read_bytes())
        self.assertEqual([r['axis']for r in a['charts']],list(range(1,7)))
        for c in a['charts']:
            self.assertLessEqual(c['control_mid_mm'],.01)
            self.assertLess(c['fit_sample_mm'],.001)
        rows=wires.read(P/'Playback.csv')
        self.assertEqual(Counter(r[0]for r in rows),{'交接':130,'尾套':18})
        self.assertLess(max(float(r[-1])for r in rows),.02)
        self.assertEqual({s[2]for s in rows if s[0]=='尾套'},{'M'+str(i)for i in range(1,7)})
    def test_topology(self):
        for i,order in [(14,['M1','M2D','M3']),(16,['M4','M5','M6'])]:
            for j,mark in [(1,'H'),(2,'L')]:
                result=wires.trace(f'S2.J{i}.{j}',drive=True)
                self.assertEqual(len(result['routes']),5)
                ends={r['b']for r in result['routes']if r['b'].startswith('M')}
                self.assertEqual(ends,{k+'.'+mark for k in order})
        for part,key,mm in [('M6.H','C02-S2','210'),('Y22L.1','C02-B','245'),('M2D.L','C01-S2','195')]:
            item,=wires.trace(part,drive=True,direct=True)['cut_references']
            self.assertEqual((item['id'],item['mm']),(key,mm))
        self.assertEqual(wires.trace('M6.H',direct=True)['cut_references'][0]['mm'],'205')
        self.assertEqual([r['id']for r in wires.trace('V1.1',drive=True,family='AIR')['routes']],
                         [r['id']for r in wires.trace('V1.1',family='AIR')['routes']])
    def test_rfq(self):
        for other,active in [(q.BASE,True),(D,False)]:
            with self.assertRaises(ValueError):q.calculate(prices=other/'RFQ.csv',drive=active)
        base=q.master();updated=q.master(drive=True)
        self.assertEqual(len(updated),465)
        self.assertEqual(set(base)-set(updated),{'MAKE-K16','MAKE-K19'})
        self.assertEqual(updated['MAKE-K17']['KIT'],1)
        self.assertEqual(updated['ISO-SH3-16']['KIT'],24)
        self.assertEqual(updated['ISO-SH3-16']['C6'],20)
        self.assertEqual(updated['BAND-118-00137']['C6'],2)
        tally=Counter()
        for r in wires.read(D/'Lots.csv'):tally[r[1]]+=Decimal(r[4])
        self.assertEqual(tally,{k:r['KIT']for k,r in updated.items()})
        with TemporaryDirectory()as t:
            for plan in q.VARIANTS:
                for pattern,offset in q.SAMPLES.items():
                    dest=Path(t)/(plan+'-'+pattern)
                    out=q.calculate(plan,2,pattern,out=dest,drive=True)
                    self.assertIsNone(out['total_CNY'])
                    result={r[0]:Decimal(r[5])for r in wires.read(dest/'Materials.csv')}
                    wanted={k:(r[plan]+sum(n*r[f]for n,f in zip(offset,q.EXTRA)))*2 for k,r in updated.items()}
                    self.assertEqual(result,{k:x for k,x in wanted.items()if x>0})
if __name__=='__main__':unittest.main()
