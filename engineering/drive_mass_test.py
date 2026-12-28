"""Independent virtual displacement and harness reweighing controls.

Without the --full switch the checks use only the versioned tables.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from decimal import Decimal as D
import csv,sys,unittest
import numpy as np
from a350 import massfit as tool
FULL='--full'in sys.argv
def put(path,data):
    with path.open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f).writerows(data)
def sample(factor=D(1)):
    vals=tool.form()
    for row in vals[1:]:
        if row[2]=='文本':row[6]='TEST ONLY'
        else:
            if row[2]=='g/m':row[4:6]=['1000','0.01']
            row[6:8]=[str(D(row[3])*factor),'0.0001']
    return vals
class VerifyTables(unittest.TestCase):
    def test_blank_and_fixtures(self):
        with TemporaryDirectory()as d:
            f=Path(d)/'kit.csv'
            tool.blank(f)
            self.assertRaises(FileExistsError,tool.blank,f)
            self.assertRaises(ValueError,tool.parse,f)
            put(f,sample())
            a=tool.parse(f)
            for fixture,n in ((None,101),('P1',40),('B99',5),('C6',55),('T2',1)):
                view=tool.screen(a,fixture)
                self.assertEqual(view['cases'],n)
                self.assertEqual(view['status'],'within_model')
                self.assertTrue(view['mass_g'][0]<636.5851<view['mass_g'][1])
                self.assertFalse(view['motion']or view['order'])
            for factor,sig in [('1.10',1),('4',2)]:
                put(f,sample(D(factor)))
                v=tool.screen(tool.parse(f))
                self.assertEqual(v['status'],'hold')
                self.assertGreaterEqual(len(v['reasons']),sig)
    def test_estimate(self):
        d=tool.screen()
        self.assertEqual(d['mass_g'],[636.5851]*2)
        self.assertEqual(d['status'],'design_only')
        self.assertEqual(d['remaining_g'],53.4149)
        for name,r in d['highest_fraction'].items():
            self.assertEqual(r['axis'],'J3'if name=='workcell'else'J2')
        self.assertAlmostEqual(tool.screen(None,'C6')['highest_fraction']['R350']['model_Nm'],13.0817757,6)
    def test_tamper(self):
        cases=0
        with TemporaryDirectory()as d:
            f=Path(d)/'kit.csv'
            def refuse(r):
                nonlocal cases
                put(f,r);self.assertRaises(ValueError,tool.parse,f);cases+=1
            v=sample()
            refuse(v[1:]);refuse(v[:-1]);refuse(v+[v[-1]])
            for i in range(1,len(v)):
                data=deepcopy(v);data[i][6]='';refuse(data)
            for i,j,x in [(1,3,'unknown'),(2,6,'=M1'),(3,1,'EM'),(3,2,'g'),(3,3,'13'),
                           (4,4,'1000'),(4,5,'0.01'),(3,4,'0'),(3,5,'1000'),(4,7,'100')]:
                r=deepcopy(v);r[i][j]=x;refuse(r)
            for x in ['nan','-0','1e5','Inf','1,000','=1','+1','1/5','0.00000000001']:
                r=deepcopy(v);r[3][6]=x;refuse(r)
            self.assertEqual(cases,48)
    def test_reconciliation(self):
        rows=tool.rows(tool.FOLDER/'Stations.csv')[1:]
        m={}
        for r in rows:m[r[0]]=m.get(r[0],0.)+float(r[7])
        base=tool.rows(tool.DRESS/'Moving.csv')[1:]
        for k,key,_,_,total,_ in base:
            if float(total):self.assertAlmostEqual(m.pop(key if ' 'in k else k),float(total),6)
        self.assertFalse(m)
        self.assertEqual(sum(int(r[4])for r in rows),4128)
    @unittest.skipUnless(FULL,'needs generated traces')
    def test_trace(self):
        from .drive_virtual import CACHE,NAMES
        from .drive_load import read_arrays
        responses=tool.responses()
        rng=np.random.default_rng(316)
        for name in NAMES:
            with np.load(CACHE/('components-'+name+'.npz'))as f:x=f['nm'];codes=f['codes']
            design=read_arrays(name,'fine')['new'][:,:6]
            bounds=np.array([responses[name][k]for k in codes],float)
            self.assertLess(abs(x.sum(0)-design).max(),1.e-11)
            self.assertTrue((abs(x).max(axis=1)<=bounds+1.e-14).all())
            # Each of these 48 response envelopes is compared with all
            # samples and axes. The generated masses are test data only.
            for _ in range(8):
                shift=rng.uniform(-.5,1.,len(x))
                delta=np.einsum('knj,k->nj',x,shift)
                self.assertTrue((abs(delta).max(0)<=(abs(shift)@bounds)+1.e-12).all())

def derivative():
    from .drive_virtual import GRAV,NAMES,scenario
    from .drive_load import read_arrays
    from .drive_material import Material,AT,frames,OUT,write
    m=Material(9.)
    def potential(angles,r350,extra):
        F=frames(angles)
        def group(k):
            j=AT[k] if k in AT else int(k[-1])
            p=m.pose(k,angles,nearby=k=='P3'and extra,r350=r350)if k in AT else m.reference[k]
            return m.weights[k]@(p@F[j][2,:3]+F[j][2,3])
        return sum(group(k)for k in m.weights)*.001*GRAV
    out=[];err=0.
    for name in ('studio','R350'):
        a=read_arrays(name,'fine')
        q=np.array([f.q for f in scenario(NAMES.index(name)).frames])
        use=[0,len(q)//2,3296]+([q[:,3].argmin(),q[:,3].argmax(),q[:,0].argmin()]if name=='studio'else[q[:,1].argmin()])
        for k in sorted(set(use)):
            for i,d in enumerate(np.eye(6)*.025):
                extra=(i==2 and q[k,3]!=0.)or(i==3 and q[k,3]==0.)
                def U(sign):return potential(q[k]+sign*d,name=='R350',extra)
                if i==3 and q[k,3]in (-12.,20.):
                    sign=1 if q[k,3]<0 else -1
                    test=sign*(-3*U(0)+4*U(sign)-U(2*sign))/np.radians(.05)
                else:test=(U(1)-U(-1))/np.radians(.05)
                analytic=a['new'][k,6+i]
                err=max(err,abs(test-analytic))
                out.append([name,k,'J'+str(i+1),int(extra),*np.round([analytic,test,abs(test-analytic)],9)])
    print('virtual work',len(out),'gravity terms, worst',err,max(out,key=lambda r:r[-1]),flush=True)
    assert err<.003
    write(OUT/'Gravity.csv','path tick axis off_chart chart_Nm potential_Nm difference_Nm'.split(),out)
if __name__=='__main__':
    if FULL:derivative()
    unittest.main(argv=[sys.argv[0]],verbosity=2)
