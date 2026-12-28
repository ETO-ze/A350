"""Calibration fixture negative tests. Every value is synthetic, never a release."""
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path
from itertools import product
from argparse import Namespace
import csv,json,unittest
from a350 import beamcheck as b
from a350.balance import NAMES,BOXES,TESTS,TARE,count_load
from decimal import Decimal as D

def peaks(k):
    if k in BOXES:return [D(x)for x in ['2.469','24.1','45.731','67.362'][BOXES.index(k):BOXES.index(k)+1]]
    if k=='C6'or k in TESTS:return [D('49.975')]*count_load(k)
    return [D('120')]
def readings(k='C6',x=.75,y=-1.2):
    v={j:D(n)for j,n in dict(CAP='1000',UG='.005',UR='.012',UA='.018',UP='.08',UC='.22',
                  REF='200',U_REF='.01',U_X='.2').items()}
    v.update(LOT='SYNTHETIC',CAL='SIMULATION',TARE=D(str(TARE[k])))
    items=peaks(k)
    for i,t in enumerate(items):v['N'+str(i+1)]=t
    v['GROSS']=v['TARE']+sum(items)
    def trip(r,s):return [D(r),(D(r)+s).quantize(D('.0001')),D(r)]
    for code,(cx,cy)in b.REFS.items():
        v['REF-'+code]=trip('439.03',D(200)*(1+D(cx)/120)/2)
    for code in b.SENSE:
        c=D(str(x if code[0]=='X'else y))*(1 if code[-1]=='+'else -1)
        v[code]=trip('533.42'if b.tray(k)=='GB2'else'549.14',v['GROSS']*(1+c/120)/2)
    return v
def fill(k='C6'):
    v=readings(k)
    t=b.form(k)
    for row in t[1:]:
        z=v[row[0]]
        a=z if isinstance(z,list)else[z]
        row[4:4+len(a)]=[str(x)for x in a]
    return t
def output(path,table):
    with Path(path).open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows(table)
class BeamTest(unittest.TestCase):
    def test_axes_and_families(self):
        for k in NAMES:
            for x,y in product((-1.4,0.,1.4),repeat=2):
                d=b.calculate(k,readings(k,x,y))
                self.assertEqual(d['status'],'within_screen',(k,d))
                self.assertFalse(d['enable_motion'])
                for name,c in zip('XY',(x,y)):
                    a=d['axes'][name]
                    self.assertLess(a['range_mm'][0],c)
                    self.assertGreater(a['range_mm'][1],c)
                    self.assertAlmostEqual(a['mid_mm'],c,3)
    def test_intervals(self):
        # Endpoint combinations of mass, both support locations, two
        # independent indication errors, and a return-force perturbation.
        for w in (D('102.12'),D('402.13')):
            for true in (D('-2.25'),D('0'),D('1.25')):
                for l,r,ew,e0,e1,fric in product((-1,1),repeat=6):
                    a,b0=-120+l*D('.08'),120+r*D('.08')
                    k=w*(true-a)/(b0-a)
                    z=D('534.25')
                    values=[z+e0*D('.012'),z+k+e1*D('.012')+fric*D('.018'),z+e0*D('.012')]
                    (lo,hi),*_ = b.inv(values,w+ew*D('.005'),D('.005'),D('.012'),D('.018'),D('.08'))
                    self.assertLessEqual(lo,true+D('1e-18'))
                    self.assertGreaterEqual(hi,true-D('1e-18'))
    def test_negative(self):
        for key,value in dict(GROSS='406',TARE='105',N1='49.999',CAP='710',UC='1.1',
                              UP='2.5',U_X='5',UA='15',UG='.055').items():
            a=readings();a[key]=D(value)
            self.assertEqual(b.calculate('C6',a)['status'],'hold',key)
        for code in [*b.SENSE,*('REF-'+k for k in b.REFS)]:
            for field in (0,1,2):
                v=readings();v[code][field]+=D(3)
                self.assertEqual(b.calculate('C6',v)['status'],'hold',(code,field))
        for x,y in [(3.,0.),(-2.02,.1),(.1,2.02),(0.,-3.)]:
            self.assertEqual(b.calculate('C6',readings('C6',x,y))['status'],'hold')
        for k in NAMES:
            a=readings(k);a['X+'][1]=D(10)
            self.assertRaises(ValueError,b.calculate,k,a)
        # Separated indications expose some row swaps. Near-equal
        # reactions can overlap, so the scale cannot prove orientation.
        for cy,expected in ((1.2,'hold'),(-1.2,'within_screen')):
            v=readings(y=cy);v['X-'],v['Y+']=v['Y+'],v['X-']
            self.assertEqual(b.calculate('C6',v)['status'],expected)
        v=readings();v['REF']=D(1000)
        self.assertRaises(ValueError,b.calculate,'C6',v)
    def test_raw(self):
        with TemporaryDirectory()as t:
            path=Path(t)/'input.csv';dest=Path(t)/'result.json'
            b.blank(path,'C6')
            self.assertRaises(FileExistsError,b.blank,path,'C6')
            self.assertRaises(ValueError,b.parse,path,'C6')
            a=fill()
            output(path,a)
            self.assertRaises(ValueError,b.parse,path,'B99-S2')
            v=Namespace(setup='C6',blank=None,batch=path,save=dest)
            r=b.run(v)
            self.assertEqual(r['status'],'within_screen')
            self.assertEqual(json.loads(dest.read_bytes()),r)
            self.assertRaises(FileExistsError,b.run,v)
            for i in range(1,len(a)):
                z=deepcopy(a);z[i][4]=''
                output(path,z)
                self.assertRaises(ValueError,b.parse,path,'C6')
            for i,j,val in [(1,4,'@bad'),(2,3,'99'),(4,4,'NaN'),(1,3,'fake'),(5,4,'0'),
                         (3,4,'1e3'),(-1,5,'∞'),(-3,6,'-1'),(-4,5,'=1'),(13,6,'12')]:
                z=deepcopy(a);z[i][j]=val
                output(path,z)
                self.assertRaises(ValueError,b.parse,path,'C6')
    def test_cad(self):
        # Recover the entire centre vector independently from the four
        # right support reactions. No nominal dead load is subtracted twice.
        with (b.OUT/'Reactions.csv').open(encoding='utf-8-sig')as f:rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),124)
        for r in rows:
            true=D(r['x_mm']if r['towards_pan'][0]=='X'else r['y_mm'])
            expected=true*(-1 if r['towards_pan'].endswith('-')else 1)
            est=D(240)*D(r['indicated_change_g'])/D(r['mass_g'])-D(120)
            self.assertLess(abs(est-expected),D('.000002'))
if __name__=='__main__':unittest.main(verbosity=2)
