"""Generate no orders. Check procurement quantities independently of any office suite."""
from collections import Counter
from decimal import Decimal as D
from tempfile import TemporaryDirectory
from pathlib import Path
import csv,json,unittest
from a350 import quote as q
from engineering.procurement import rows,protect

class Procurement(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.scratch=Path(self.tmp.name)
        self.catalog=q.master()
        self.records=rows('procurement/RFQ.csv')
        self.by={v['SKU']:v for v in self.records}
    def output(self,data=None):
        f=self.scratch/'supplier.csv'
        with f.open('w',encoding='utf-8-sig',newline='')as fp:
            w=csv.DictWriter(fp,fieldnames=tuple(self.records[0]))
            w.writeheader()
            w.writerows(self.records[::-1]if data is None else data)
        return f
    def test_all_combinations(self):
        profiles=json.loads((q.BASE/'Check.json').read_text(encoding='utf8'))
        refs=Counter()
        for v in rows('procurement/Trace.csv'):
            for field in q.VARIANTS:
                refs[v['SKU'],field]+=D(v[field])
        chips=Counter()
        for v in rows('procurement/Boards.csv'):
            chips[v['SKU'],v['板']]+=int(v['数量'])
        self.assertEqual(sum(chips.values()),510)
        for plan in q.VARIANTS:
            for sample in q.SAMPLES:
                out=self.scratch/(plan+'_'+sample)
                summary=q.calculate(plan,3,sample,out=out)
                self.assertEqual(summary['open_lines'],profiles['lines_by_setup'][plan])
                self.assertIsNone(summary['total_CNY'])
                self.assertIsNone(summary['subtotal_CNY'])
                with (out/'Materials.csv').open(encoding='utf-8-sig',newline='')as fp:
                    actual={r['SKU']:D(r['本次备料']) for r in csv.DictReader(fp)}
                for k in self.catalog:
                    need=refs[k,plan]
                    for label in ('S2','FIO'):
                        if sample in (label,'both'):
                            need+=chips[k,label]+int(k in ('LAB-'+label,'PCB-'+label))
                    self.assertEqual(actual.get(k,0),3*need,(plan,sample,k))
                self.assertEqual(actual['ISO-SH3-8'],3*(54 if plan=='KIT'else 52))
                for k,n in {'ISO-SH4-22':8,'ISO-SH5-16':12,'ATI-M5-16':8,'LINE-01':6.5,
                            'PHX-2966171':2,'PHX-2966265':3,'ATI-CLOSURE':12,'ACT-RS00':3}.items():
                    self.assertEqual(actual[k],3*n)
    def test_pricing(self):
        p=self.by['ACT-RS00']
        p.update(可用库存='1',处理='报价',人民币单价='1.25',起订量='7',包装倍数='4',一次费='2',报价或库存凭据='test')
        t=q.calculate(prices=self.output())
        self.assertEqual(t['subtotal_CNY'],'12.00')
        self.assertEqual(t['open_lines'],len(self.records)-1)
        self.assertIsNone(t['total_CNY'])
        d=self.by['LINE-01']
        d.update(处理='报价',人民币单价='3.01',报价或库存凭据='test')
        self.assertEqual(q.calculate(prices=self.output())['subtotal_CNY'],'31.57')
        d.update(包装倍数='2.25')
        self.assertEqual(q.calculate(prices=self.output())['subtotal_CNY'],'32.32')
        for x in self.records:
            if x['处理']:continue
            x.update(处理='随附',报价或库存凭据='test')
        self.by['SITE-PC'].update(处理='自备',可用库存='1')
        t=q.calculate(prices=self.output())
        self.assertEqual(t['status'],'priced_only')
        self.assertEqual(t['total_CNY'],'32.32')
        self.assertEqual(t['on_hand'],1)
        self.assertRaises(ValueError,q.calculate,cells=2,prices=self.output())
        self.assertRaises(FileExistsError,protect,self.output())
        self.by['SITE-PC'].update(可用库存='2')
        # 13 m -> 6 x 2.25 m. Motor minimum and one-off applied once per pooled SKU.
        self.assertEqual(q.calculate(cells=2,prices=self.output())['total_CNY'],'52.64')
    def test_invalid_input(self):
        p=self.by['ACT-RS00']
        initial=p.copy()
        for k,value in [('SKU','MISSING'),('SKU','ACT-RS03'),('单位','m'),('用量版号','OLD'),
            ('处理',''),('处理','自备'),('处理','随附'),('处理','UNKNOWN'),('人民币单价','0'),('人民币单价','-1'),
            ('人民币单价','1.23456'),('人民币单价','NaN'),('人民币单价',''),('一次费','0.001'),
            ('包装倍数','0'),('包装倍数','0.5'),('起订量','-1'),('可用库存','9,1'),('可用库存','3'),
            ('报价或库存凭据','  '),('报价或库存凭据','=1')]:
            p.update(initial)
            p.update(处理='报价',人民币单价='4',报价或库存凭据='test')
            p[k]=value
            with self.subTest(k=k,value=value):self.assertRaises(ValueError,q.calculate,prices=self.output())
        self.assertRaises(ValueError,q.calculate,prices=self.output(self.records[1:]))
        self.assertRaises(FileExistsError,q.calculate,out=self.scratch)
        for cells in (True,0,-1,1000,1.5):self.assertRaises(ValueError,q.calculate,cells=cells)
if __name__=='__main__':unittest.main()
