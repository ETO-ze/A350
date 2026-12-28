"""Check the full offline pad locator against the original CAM in both physical views."""
import json
import math
import shutil
import tempfile
from pathlib import Path
import unittest
from .flip_cam import F,ROOT,LABELS,data,project,sha
from .flip_book import BOOK,ACCESS,ASSY
from .flip_scale import SCALE
from .flip_index import GUIDE
from .flip_rows import schedule
from a350.pad import Catalog, LOCK, summary


class FlipTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c={k:Catalog(k) for k in LABELS}

    def test_lookup(self):
        count=0
        views=0
        for label,c in self.c.items():
            d=data(label)
            for p in [*d.pads.values(),*d.misc]:
                default=c.lookup(p.id.lower())['rows'][0]
                self.assertEqual(default['face'],p.work)
                self.assertEqual(default['net'],p.net)
                self.assertEqual(default['kind'],'PTH-slot' if p.slot else 'PTH' if p.drill else 'SMD' if p.ref else 'bare')
                self.assertEqual((default['drill_mm'],default['slot_mm']),(p.drill,p.slot))
                if p.ref:
                    self.assertEqual(default['part'],d.pnp[p.ref]['MPN'])
                    self.assertEqual(default['lcsc'],d.pnp[p.ref]['LCSC'])
                for side in ('Top','Bottom'):
                    if p.window(side) is None:
                        with self.assertRaises(ValueError):
                            c.lookup(p.id,face=side)
                        continue
                    u=c.lookup(p.id,face=side)['rows'][0]
                    pos=project(p.site,side)
                    self.assertAlmostEqual(u['x_mm'],pos[0],places=5)
                    self.assertAlmostEqual(u['y_mm'],pos[1],places=5)
                    got=c.lookup(near=pos,face=side)['rows'][0]
                    self.assertEqual(got['pad'],p.id)
                    self.assertEqual(got['centre_distance_mm'],0.)
                    self.assertEqual(u['scale_page'],(2 if label=='S2' else 4)+(side=='Bottom'))
                    self.assertEqual('rear_card' in got,bool(p.drill))
                    views+=1
                count+=1
            for ref in d.bodies:
                hit=c.lookup(ref.lower())
                self.assertEqual({q['pad'] for q in hit['rows']},{p.id for p in d.pads.values() if p.ref==ref})
            for item in c.by_net:
                hit=c.lookup(net=item.lower())
                self.assertEqual({r['pad']for r in hit['rows']},{p.id for p in [*d.pads.values(),*d.misc] if p.net==item})
        self.assertEqual((count,views),(1495,1682))

    def test_cases(self):
        s2,b=self.c['S2'],self.c['FIO']
        self.assertEqual(Catalog('ＦＩＯ１').label,'FIO')
        self.assertEqual(s2.lookup('Ｊ６．１３')['rows'][0]['rear_gauge']['contact_mm'],[25.245,92.71])
        self.assertEqual([v['pad']for v in s2.lookup('J6',face='Bottom')['rows']],[f'J6.{i}' for i in range(13,17)])
        self.assertEqual(len(s2.lookup('J6',face='Top')['rows']),16)
        self.assertTrue(s2.lookup('J7.4')['rows'][0]['dual_tight'])
        self.assertIn('先用单底框',summary(s2.lookup('J7.4')))
        self.assertEqual(s2.lookup('R73.1')['rows'][0]['x_mm'],84.1)
        self.assertIsNone(s2.lookup('@5')['component'])
        self.assertEqual(b.lookup(near=(89.79,13),face='Bottom')['rows'][0]['pad'],'Q1.1')
        self.assertEqual({r['pad']for r in b.lookup(net='gate1',face='Bottom')['rows']},{'Q1.1'})
        self.assertEqual(b.lookup('Q1.1',face='Top')['rows'][0]['x_mm'],9.21)
        self.assertEqual(b.lookup('Q1.1')['rows'][0]['rear_card'],dict(map_page=7,page=13,column='右',row=14))
        for key,tag,n,m,side,i in schedule():
            self.assertEqual(self.c[key].pad(tag)['rear_card'],dict(map_page=n,page=m,column=side,row=i))

    def test_bad_args(self):
        for name in ('', 'S1', 'FIO2', 'MT4', '../S2'):
            with self.assertRaises(ValueError):
                Catalog(name)
        c=self.c['S2']
        for kw in [dict(token='R73',face='Top'),dict(token='J6.1',face='Bottom'),dict(near=[0,0]),dict(face='Top'),
                   dict(token='J6.1',net='GND'),dict(net='foo'),dict(token='J6.0'),dict(token='..'),
                   dict(token='R1',near=[0,0],face='Top'),dict(net='',near=[0,0],face='Bottom')]:
            with self.assertRaises(ValueError):
                c.lookup(**kw)
        for pos in ([1],[0,0,0],[-.001,0],[0,99.0001],[math.nan,0],[1,-math.inf]):
            with self.assertRaises(ValueError):
                c.lookup(near=pos,face='Top')

    def test_integrity(self):
        self.assertEqual(sha(ACCESS/'Files.json'),LOCK)
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            root=base/'hardware/Flip99/Access'
            shutil.copytree(ACCESS,root)
            for lab in LABELS:
                for rel in data(lab).source:
                    path=base/rel
                    path.parent.mkdir(exist_ok=True,parents=True)
                    shutil.copyfile(ROOT/rel,path)
            for lab in LABELS:
                c=Catalog(lab,root)
                self.assertEqual(c.label,lab)
                protect=[root/q for q in json.loads((root/'Files.json').read_bytes()) if '/' not in q or q.startswith(lab+'/')]
                for file in [root/'Files.json',*protect,*(base/rel for rel in data(lab).source)]:
                    original=file.read_bytes()
                    file.write_bytes(original+b'x')
                    with self.assertRaises(ValueError,msg=str(file)):
                        Catalog(lab,root)
                    file.write_bytes(original)
            path=base/next(iter(data('S2').source))
            path.unlink()
            with self.assertRaises(ValueError):
                Catalog('S2',root)

    def test_links(self):
        info=json.loads((ACCESS/'Readback.json').read_bytes())
        atlas=json.loads((ACCESS/'Print.json').read_bytes())
        for p,v in [(BOOK,info['assembly']),(SCALE,info['scale']),(GUIDE,atlas)]:
            self.assertEqual(sha(p),v['sha256'])
        self.assertEqual(atlas['source_index'],sha(ACCESS/'Index.csv'))
        self.assertEqual(info['assembly']['through_index'],sha(ACCESS/'Through.csv'))
        self.assertEqual(info['assembly']['through'],187)
        self.assertEqual(atlas['sites'],510)
        checks=json.loads((ASSY/'Checks.json').read_bytes())
        for rel,signature in checks['artifacts'].items():
            self.assertEqual(sha(F/rel),signature)
        for scene in checks['scenes'].values():
            self.assertEqual(scene['forbidden_overlaps'],0)
            self.assertEqual(scene['step'][-1],'PASS')
        meta=json.loads((ASSY/'Blender.json').read_bytes())
        self.assertEqual(sha(ROOT/'blender/A350-Flip99.blend'),meta['sha256'])
        for rel,signature in meta['sources'].items():
            self.assertEqual(sha(ROOT/rel),signature)
        movie=json.loads((ASSY/'Movie.json').read_bytes())
        for rel,k in [('data/Flip99.csv','timeline'),('A350-Flip99.mp4','sha256'),('A350-Flip99.zh.srt','subtitle')]:
            self.assertEqual(sha(ROOT/'simulation'/rel),movie[k])
        self.assertEqual(movie['frames'],650)


if __name__=='__main__':
    unittest.main(verbosity=2)
