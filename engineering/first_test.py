"""Physical-piece, roll fragmentation and first-article regression checks."""
from decimal import Decimal
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from a350 import precut as f


class FirstArticle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kit = f.Kit()

    def test_stock_map(self):
        kit = self.kit
        self.assertEqual((140, 135, 37, 11), tuple(map(len, (kit.kit, kit.items, kit.checks, kit.keep))))
        self.assertEqual(27, sum(bool(i['detail']) for i in kit.items.values()))
        self.assertEqual(25, len(kit.stock))
        self.assertEqual(11, len(f.table(f.TRIAL/'Separate.csv')))
        self.assertEqual(135, len(f.table(f.TRIAL/'Sequence.csv')))
        self.assertEqual(37, len(f.table(f.TRIAL/'Legs.csv')))
        rolls = kit.select('')['reels']
        self.assertEqual([141140, 143340, 161500], [sum(r[k] for r in rolls)
            for k in ('nominal_mm', 'first_mm', 'buy_mm')])
        self.assertEqual([255,500,1980,1105,1105],
                         [r['budget_left_mm'] for r in rolls if r['tail_total_mm']])
        for i in kit.items.values():
            self.assertEqual(i['first_mm'], i['nominal_mm']+2*i['tail_each_mm'])
        for m in rolls:
            self.assertEqual(m['state'], 'mapped')
            self.assertEqual(m['reels'][0]['left_mm'], m['budget_left_mm'])
        self.assertEqual(2, len(kit.select('48-2')['items']))
        self.assertEqual('LINE-25', kit.select('AX-12')['items'][0]['line'])
        self.assertEqual(3, len(kit.select('EQ-08')['items'][0]['refs']))
        self.assertEqual('LINE-18', kit.select('CN-10')['items'][0]['line'])
        self.assertEqual('separate', kit.select('ET2')['status'])
        for part in ('EM','SL7','SL8'):
            self.assertNotIn(part, kit.items)
            self.assertEqual('5000', kit.keep[part]['length'])
        self.assertEqual(20, kit.checks['AH5'][1]['shape_mm'])
        self.assertEqual(244.6184, kit.checks['CN-18'][1]['need_mm'])
        self.assertEqual(295, kit.select('c02‑b')['items'][0]['first_mm'])

    def test_exact_pack_against_enumeration(self):
        rng = random.Random(3350)
        for i in range(320):
            items = [{'first_mm': rng.randrange(1, 12)} for _ in range(rng.randrange(1, 7))]
            rolls = [dict(loss_mm=rng.randrange(4),usable_mm=rng.randrange(2,23))
                     for _ in range(rng.randrange(1, 5))]
            def valid(seq):
                return all(sum(items[j]['first_mm'] + r['loss_mm'] for j, k in enumerate(seq)
                               if k == n) <= r['usable_mm'] for n,r in enumerate(rolls))
            ok = any(valid(t) for t in itertools.product(range(len(rolls)), repeat=len(items)))
            sol, state = f.distribute(items, rolls)
            self.assertEqual(ok, state == 'mapped')
            if sol:
                self.assertEqual(len(sol), len(items))
                self.assertTrue(valid(sol))
        assign, why = f.distribute([{'first_mm': 4}], [dict(loss_mm=1,usable_mm=7)], limit=0)
        self.assertEqual((None, 'unresolved'), (assign, why))

    def test_spools(self):
        read = lambda name: f.table(f.TRIAL / 'Examples' / (name+'.csv'), f.REELS)
        success = self.kit.reels(read('Pair'))
        self.assertEqual('stock_only', success['status'])
        self.assertEqual(24, len(success['unreported_lines']))
        items = success['reels'][0]['reels']
        self.assertEqual(411, sum(s['left_mm'] for s in items))
        self.assertEqual(set(self.kit.bundles['LINE-21']), {i['item'] for s in items for i in s['allocated']})
        for name, state in [('Broken','fragmented'),('Pair','insufficient')]:
            rows = read(name)
            if name == 'Pair':
                rows[0][f.REELS[6]]='510'
            summary = self.kit.reels(rows)
            self.assertEqual('hold', summary['status'])
            self.assertEqual(state, summary['reels'][0]['state'])
            self.assertTrue(all(not t['allocated'] for t in summary['reels'][0]['reels']))
        for col, bad in [(1,'LINE-18'),(2,'24 AWG'),(3,'demo-b'),(3,'=x'),(4,'-12'),(4,''),
                         (4,'NaN'),(4,'9e5'),(5,'3600'),(6,'1.1'),(7,'-2')]:
            rows = read('Pair')
            rows[0][f.REELS[col]] = bad
            with self.assertRaises(ValueError):
                self.kit.reels(rows)

    def test_all_reel_template(self):
        rows = f.table(f.TRIAL/'Reels.csv', f.REELS)
        with self.assertRaises(ValueError):
            self.kit.reels(rows)
        for i,r in enumerate(rows,1):
            r.update(zip(f.REELS[3:], (f'DEMO{i}', str(self.kit.plan(r['LINE'])['buy_mm']), '0', '0', '0')))
        self.assertEqual(25,self.kit.reels(rows)['reported_lines'])
        self.assertEqual(1, self.kit.reels(rows[0:1] + f.table(f.TRIAL/'Reels.csv', f.REELS)[1:])['reported_lines'])
        with self.assertRaises(ValueError):
            self.kit.reels(rows[:-1])

    def test_first_piece(self):
        rows = f.table(f.TRIAL/'Fit.csv', f.FIT)
        with self.assertRaises(ValueError):
            self.kit.measure(rows)
        for r in rows:
            a, z = self.kit.checks[r['线号']]
            r.update(zip(f.FIT[5:], ('DEMO-'+r['下料号'], str(z['reference_mm']),
                                     str(z['motion_mm']), '0.15', str(a['first_mm']))))
        single = self.kit.measure(rows[:2]+f.table(f.TRIAL/'Fit.csv', f.FIT)[2:])
        self.assertEqual(1,single['measured_codes'])
        tested = self.kit.measure(rows)
        self.assertEqual(21, tested['measured_codes'])
        self.assertEqual('length_only',tested['status'])
        for x in tested['samples']:
            n = self.kit.kit[x['code']]['连接号'].split()
            expected = max(Decimal(str(self.kit.checks[v][1]['need_mm'])) for v in n) + Decimal('.15')
            self.assertEqual(expected,Decimal(str(x['measured_need_mm'])))
        x = [r.copy() for r in rows if r['下料号']=='48-1']
        x[1]['实有毛坯_mm']='1633'
        p = self.kit.measure(x)
        self.assertEqual('too_short', p['samples'][0]['state'])
        self.assertEqual('hold', p['status'])
        x = [r.copy() for r in rows if r['下料号']=='C02-B']
        x[0]['实量基准含端部_mm']='20'
        x[0]['正向运动增量_mm']='12'
        self.assertEqual('review_change', self.kit.measure(x)['samples'][0]['state'])
        for v in (x[:1], x+x, [], [dict(x[0],线号='EM')]):
            with self.assertRaises(ValueError):
                self.kit.measure(v)
        for col,bad in [(1,'C01-A'),(2,'AX-02'),(3,'LINE-18'),(4,'C01-A'),(5,'DEMO-X'),
                        (6,'0'),(6,'-10'),(6,'3.11111'),(6,'inf'),(7,'-3'),(8,'0'),(9,'285')]:
            vals = [q.copy() for q in x]
            vals[0][f.FIT[col]] = bad
            with self.assertRaises(ValueError):
                self.kit.measure(vals)

    def test_axis(self):
        fixed = f.table(f.TRIAL/'Axis.csv')
        self.assertEqual(24, len(fixed))
        last, keys = set(), set()
        for i, model in enumerate(('RS00','RS03','RS06','RS00','RS00','RS05'),1):
            data = self.kit.select(f'm{i}')
            self.assertEqual(('pin_lookup',model,f'M{i}'),(data['status'],data['model'],data['axis']))
            rs = data['rows']
            self.assertEqual([t['pin'] for t in rs],['VBAT+','GND','H','L'])
            self.assertEqual([t['test_pad'] for t in rs],
                             ['J2.1','J2.2','J3.1','J3.2'] if i==2 else ['J1.1','J1.2','J1.4','J1.3'])
            bus = 'J14' if i<4 else 'J16'
            self.assertEqual([t['cabinet'] for t in rs],[f'FM{i}.2',f'VM0.{i}',f'S2.{bus}.1',f'S2.{bus}.2'])
            for j, r in enumerate(rs,1):
                row = fixed[(i-1)*4+j-1]
                self.assertEqual(r['test_point'], f'X{2 if i==2 else 1}.{j}')
                self.assertEqual(r['cable_face'],r['motor_face'].translate(str.maketrans('左右','右左')))
                self.assertEqual(row['末段'],r['wire'])
                self.assertEqual(row['电机座正视'],r['motor_face'])
                self.assertEqual(row['线端插合面正视'],r['cable_face'])
                self.assertEqual(row['MT4网络'],r['ipc'])
                self.assertEqual(row['串经线号'].split(),r['segments'])
                self.assertEqual(self.kit.items[r['item']]['line'],r['material'])
                last.add(r['wire'])
                keys.add(r['item'])
        self.assertEqual((24,18),(len(last),len(keys)))
        for bad in ('M2D','M0','M7','M6.X1','M2V'):
            with self.assertRaises(ValueError):
                self.kit.select(bad)
        # Corrupt only a throwaway copy. No fallback to inferred connector order.
        with TemporaryDirectory() as d:
            import shutil
            t = f.Kit()
            root = Path(d)
            t.base = root / 'assembly/Drive'
            for rel in ('hardware/MT4/Test/Terminals.csv','hardware/MT4/Fabrication/A350-MT4.ipc'):
                temp = root / rel
                temp.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f.ROOT/rel,temp)
            self.assertEqual('RS03',t.motor(2)['model'])
            temp.write_bytes(temp.read_bytes().replace(b'B_NEG',b'B_POS'))
            with self.assertRaisesRegex(ValueError,'工装版本'):
                t.motor(2)

    def test_standalone(self):
        choices = [['--reels', 'Pair', 'stock_only'], ['--reels','Broken','hold'],
                   ['--fit','Witness','length_only'], ['--fit','Longer','hold']]
        for flag, tag, want in choices:
            test = subprocess.run([sys.executable, '-I', '-S', '-X', 'utf8', '-B',
                                 str(Path(f.__file__).resolve()), flag,
                                 str(f.TRIAL/'Examples'/(tag+'.csv')), '--json'],
                                 capture_output=True, encoding='utf8')
            self.assertEqual(test.returncode, 2 if want=='hold' else 0, test.stderr)
            self.assertEqual(want,json.loads(test.stdout)['status'])
        with TemporaryDirectory() as loc:
            name = Path(loc)/'bad.csv'
            content = (f.TRIAL/'Fit.csv').read_text(encoding='utf-8-sig')
            for val in ('', content.replace(f.SCHEMA,'OLD'), content.replace('件号','版本'), content+',\n'):
                name.write_text(val, encoding='utf8')
                with self.assertRaises(ValueError):
                    f.table(name,f.FIT)


if __name__ == '__main__':
    unittest.main()
