"""Reproduce bench records, continuous envelope and failure controls without hardware."""
import itertools,random,json,unittest,math,csv,io
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from pathlib import Path
import numpy as np
from a350 import dockfit as q
from . import dock as m
from .qc_request import read,RF,sha

def mock():
    # Test-only values; no supplier record is produced.
    values={'LOT':'unit test','DOC':'test only','REF':'test','CENTRE':'.11','U':'.02'}
    for j in q.TOOLS:
        values.update({j+'.'+k:v for k,v in {'FREE':'2.5','LOSS':'.075','TILT':'.20','SIDE':'.2','YAW':'.25'}.items()})
    rows=list(q.records())
    for r in rows:
        value=values.get(r[0],r[3])
        r[4]='0'+value if value.startswith('.')else value
    return [q.HEAD,*rows]

def tofile(rows,p):
    with p.open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows(rows)

def testfile(tmp,change=None,bench=False):
    if change is None:change={}
    k=tmp/'samples.csv'
    rows=mock()
    assert set(change).issubset({r[0]for r in rows})
    for r in rows[1:]:
        if r[0]in change:r[4]=change[r[0]]
    tofile(rows,k)
    return q.measure(q.parse(k,bench),bench)

class ColdTest(unittest.TestCase):
    def test_archive(self):
        r=json.loads((m.OUT/'Jigs.json').read_bytes())
        for k,v in r['hashes'].items():self.assertEqual(v,sha(m.OUT/k))
        self.assertEqual(r['pairs'],280)
        self.assertEqual((r['reopened_solids'],r['intersection_max_mm3']),(22,0))
        self.assertGreater(r['pull_tab_to_ring_mm'],.19)
        a=read(m.OUT/'Probe.csv')[1:]
        self.assertEqual({x[0]for x in a},set(q.READS))
        self.assertTrue(all(float(row[8])>=1.19 for row in a))
        self.assertEqual(len(read(m.OUT/'Pairing.csv')),281)
        for row in a:self.assertAlmostEqual(float(row[5])-float(row[6]),float(row[7]))
        for row in a[:5]:
            s=next(r for r in read(RF/'Stations.csv')if r[0]==row[0])
            self.assertEqual([float(v)for v in row[2:4]],[float(s[2]),float(s[4])])
    def test_sweep(self):
        r=json.loads((m.OUT/'Stroke.json').read_bytes())
        self.assertEqual(r['checks'],18432)
        for k,v in r['source_sha256'].items():self.assertEqual(v,sha(RF/k))
        g,s=m.inventory()
        for h in m.CASES:
            for i,tool in enumerate(s,1):
                d=list(m.compare(h,g,tool))
                self.assertEqual(len(d),2304)
                self.assertTrue(all(row[0]>0 for row in d))
                v=next(x for x in r['results']if x['case']==h.case and x['tool']=='T'+str(i))
                self.assertEqual(min(d)[:3],(v['lower_mm'],v['arm'],v['parked']))
        for h in ((0.,91,0),(0.,0,181),(math.nan,0,0),(0.,0.,-1)):
            with self.assertRaises(ValueError):m.Bound('test',*h)
        self.assertEqual(m.gap((0,0,0,1,1,1),(.2,.2,.2,.9,.9,.9),0)[0],0)
    def test_rotated_boxes(self):
        # Independent Rodrigues evaluations, including extreme translations.
        rng=random.Random(6371)
        def rot(a,b):
            x,y,z=a
            k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
            return np.eye(3)+k*math.sin(b)+k@k*(1-math.cos(b))
        p=np.array([0.,m.PIVOT,0.])
        for b in m.inventory()[0].values():
            points=np.array(list(itertools.product(*zip(b[:3],b[3:]))))
            for h in m.CASES:
                bb=np.array(m.sweep(b,h))
                for i in range(24):
                    angle=rng.uniform(-math.pi,math.pi)
                    f=lambda k:k*rng.choice((-1.,1.)) if i<12 else rng.uniform(-k,k)
                    R=rot((math.sin(angle),0,math.cos(angle)),math.radians(f(h.cock_deg)))
                    T=rot((0,1,0),math.radians(f(h.twist_deg)))
                    moved=(points-p)@(R@T).T+p+[f(h.xz_mm),f(8.)-8.,f(h.xz_mm)]
                    self.assertTrue(np.all(moved>=bb[:3]-1e-9)and np.all(moved<=bb[3:]+1e-9))
    def test_empty(self):
        with TemporaryDirectory()as tmp:
            p=Path(tmp)/'blank.csv'
            q.blank(p)
            self.assertEqual(p.read_bytes(),(m.OUT/'Batch.csv').read_bytes())
            with self.assertRaises(FileExistsError):q.blank(p)
            with self.assertRaises(ValueError):q.parse(p)
            for change in ('duplicate','drop','rename','repeat','extra','mixed'):
                a=mock()
                if change=='duplicate':a.append(a[-1])
                if change=='drop':a.pop(5)
                if change=='rename':a[1][3]='old'
                if change=='repeat':a[3][0]=a[6][0]
                if change=='extra':a[6].append('')
                if change=='mixed':a[-1][0]='T1.YAW'
                tofile(a,p)
                with self.assertRaises(ValueError):q.parse(p,True)
    def test_batch(self):
        with TemporaryDirectory()as tmp:
            t=Path(tmp)
            b=testfile(t)
            self.assertEqual(b['status'],'manual_review',b)
            self.assertFalse(b['motion']or b['order'])
            self.assertEqual([b['tools'][j]['pilot_farthest_mm']for j in q.TOOLS],[2.30,2.30])
            self.assertEqual(b['tools']['T1']['bottom_free_mm'],.23)
            self.assertEqual(b['tools']['T2']['effective_min_mm'],7.655)
            e=testfile(t,{'DOC':''},True)
            self.assertEqual(e['status'],'bench_review')
            self.assertNotIn('cover_free_mm',e['tools']['T2'])
            for k,v in [('U','0'),('LOT',' '),('DOC',''),('MC.HI','39.0'),('T2.YAW','180.5'),('T1.OUT','NaN'),
                        ('T1.TM1','-1'),('T2.TM2','1e-3'),('H.P1','+10'),('T1.STOP.LO','15.0'),('T2.FREE','inf')]:
                with self.assertRaises(ValueError,msg=(k,v)):testfile(t,{k:v})
            for k,v in [('U','0.11'),('CENTRE','0.2'),('H.R1','10.031'),('T1.P.R2','10.04'),('T2.S.R3','9.95'),
                        ('T1.TM3','2.01'),('T1.TM4','2.50'),('T2.TD','6.90'),('T2.P4','7.88'),('T2.EX1','3.85'),
                        ('T1.EX2','2.91'),('T2.THREAD','7.77'),('T1.LOSS','0.24'),('T2.PIN','3.02'),
                        ('T1.SH.HI','14.81'),('T2.FREE','2.30'),('T2.DOCK.LO','83.4'),('T1.DOCK.HI','85.00'),
                        ('T1.OUT','93.3'),('T2.TILT','0.201'),('T1.YAW','0.3'),('T1.SIDE','0.22'),('STEM','16')]:
                r=testfile(t,{k:v})
                self.assertEqual(r['status'],'hold',(k,v))
                self.assertTrue(r['issues'])
    def test_actual_command(self):
        from a350.__main__ import main
        with TemporaryDirectory()as tmp:
            p=Path(tmp)/'read.csv'
            for command,status,code in [(['--design'],'nominal_only',0),(['--blank',str(p)],'blank',0),
                    (['--batch',str(p),'--bench'],'bench_review',0),(['--batch',str(p)],'manual_review',0),
                    (['--batch',str(p)],'hold',2)]:
                if '--batch'in command:
                    r=mock()
                    if code:r[7][4]='13.25'
                    tofile(r,p)
                buf=io.StringIO()
                with redirect_stdout(buf):self.assertEqual(main(['fit-dock',*command]),code)
                self.assertEqual(json.loads(buf.getvalue())['status'],status)
if __name__=='__main__':unittest.main()
