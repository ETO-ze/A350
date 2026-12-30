"""Check cached workbooks and their recalculation in a separate Office profile."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,shutil,subprocess,zipfile,json
import openpyxl
from .q26_xlsx import PATH,DEF
from .q26_supply import OUT,ROOT,sha,read
from a350.supply26 import choose,parse,save,db

def validate(p,sel,cache=False,ops=False):
    summary,delivery=choose(sel)
    doc=openpyxl.load_workbook(p,data_only=True)
    assert len(doc.sheetnames)==10
    bad=[(s.title,c.coordinate,c.value)for s in doc for line in s for c in line if c.data_type=='e']
    assert not bad,bad[:6]
    sh=doc['配置']
    assert sh['G4'].value==summary['sku'],(sh['G4'].value,summary)
    if not ops:
        assert sh['G5'].value==summary['sku'] and sh['G6'].value==0 and sh['G7'].value=='待补价'
    assert abs(sh['C10'].value-summary['low_cny'])<.001 and abs(sh['G10'].value-summary['high_cny'])<.001
    def z(k,v,key):return {row[k]:row[v]for row in doc[key].iter_rows(min_row=6,values_only=True) if row[v]}
    assert z(0,8,'备料')=={r['SKU']:r['总需求']for r in delivery['Material.csv']}
    assert z(0,7,'分袋')=={r['袋号']:r['合计']for r in delivery['Bags.csv']}
    assert sum(z(0,8,'加工').values())==sum(a*sel[k]for a,k in zip((330,350,5,3),sel))
    if ops:
        test=doc['备料']
        def get(k):return next(r for r in test.iter_rows(min_row=6,values_only=True)if r[0]==k)
        checks=[('ACT-RS00','已报价',8,101),('ACT-RS03','库存',0,0),('OEM-MH16','随件',0,0),
          ('MAKE-Q26A','核输入',0,0),('MAKE-Q26E','待凭据',4,0),('LINE-25','已报价',36.5,74)]
        for k,state,need,cost in checks:
            row=get(k)
            assert (row[19],row[17],row[18])==(state,need,cost),(k,row[8:20])
        assert sh['G6'].value==175 and sh['G5'].value==summary['sku']-4 and sh['G7'].value=='待补价',(sh['G5'].value,sh['G6'].value)
    doc.close()


def calc(office,tmp):
    scratch=tmp/'inputs';dst=tmp/'moved';dst.mkdir();scratch.mkdir()
    jobs=[('initial',DEF),('custom',parse([0,2,0,1])),('onlytools',parse([0,0,1,1]))]
    for name,config in jobs:
        target=scratch/(name+'.xlsx')
        if name=='initial':shutil.copyfile(PATH,target);continue
        doc=openpyxl.load_workbook(PATH)
        sh=doc['配置']
        sh['C4']='S48'if config['S48']else'Drive';sh['C5']=config['Drive']+config['S48']
        sh['C6']=config['托架'];sh['C7']=config['量具']
        if name=='custom':
            tab=doc['备料'];idx={tab.cell(i,1).value:i for i in range(6,tab.max_row+1)}
            def put(k,**attrs):
                for field,v in attrs.items():tab[field+str(idx[k])]=v
            put('ACT-RS00',J=1,M=7,N=4,O=12.5,P=1,Q='QA 01')
            put('ACT-RS03',J=2,Q='QA 02')
            put('OEM-MH16',L='随件',Q='QA 03')
            put('MAKE-Q26A',J=.5)
            put('MAKE-Q26E',O=3)
            put('LINE-25',J=.5,O=2,P=1,Q='QA 04')
        doc.save(target);doc.close()
    proc=subprocess.run([str(office),'-env:UserInstallation='+(tmp/'profile').resolve().as_uri(),
        '--headless','--norestore','--nodefault','--nolockcheck','--convert-to','xlsx','--outdir',str(dst),*map(str,scratch.glob('*.xlsx'))],
        capture_output=True,timeout=600)
    if proc.returncode!=0:raise RuntimeError(proc.returncode,proc.stderr[-170:])
    for key,config in jobs:
        print('recalculate',key,flush=True)
        validate(dst/(key+'.xlsx'),config,ops=key=='custom')
    return len(jobs)


def run():
    cases=0
    data=db()
    stored=ROOT/'build/release/Q26/Picking'
    stored.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=stored)as folder:
        t=Path(folder)
        for a,b in [(0,0),(1,0),(0,1),(0,2),(100,0)]:
            for c in [0,1,3]:
                for e in [0,1,2]:
                    if not a+b+c+e:continue
                    cfg=parse([a,b,c,e])
                    h,z=choose(cfg,data)
                    assert not h['order']and not h['motion']
                    assert h['fasteners']==538*a+559*b+8*c
                    if a+b>0:
                        sku={r['SKU']:r['总需求']for r in z['Material.csv']}
                        assert sku['ISO-SH5-16']==10*(a+b)and sku['ATI-M5-16']==8*(a+b)and sku['ISO-SH5-25']==2*(a+b)
                        assert sku['LINE-24']==18.5*(a+b)==sku['LINE-25']
                        assert sku['TAG-E']==478*(a+b)
                        assert ('MAKE-A11'in sku)==bool(a)and ('MAKE-A11B'in sku)==bool(b)
                    if [a,b,c,e]in ([1,0,0,0],[0,1,0,0],[0,0,1,1],[1,0,1,1]):
                        name='Drive'if a and not c else'First'if a else'S48'if b else 'Tools'
                        tmp=t/(name+'.zip')
                        save(tmp,h,z)
                        with zipfile.ZipFile(tmp)as f:assert f.testzip()is None
                        try:save(tmp,h,z)
                        except FileExistsError:pass
                        else:raise AssertionError('must not overwrite')
                        tmp.replace(stored/('A350-Q26-'+name+'-Stock.zip'))
                    cases+=1
        for bad in [(0,0,0,0),(1,1,1,1),(-1,0,0,0),(0,101,0,0)]:
            try:parse(bad)
            except (ValueError,argparse.ArgumentTypeError)as e:assert '0' in str(e)or'零'in str(e)or'一'in str(e)
            else:raise AssertionError(bad)
        print('choice',cases,flush=True)
        validate(PATH,DEF,cache=True)
        exe=shutil.which('soffice')or 'C:/Program Files/LibreOffice/program/soffice.com'
        n=calc(exe,t)
    summary=dict(xlsx=sha(PATH),selections=cases,illegal=4,overwrite_blocked=4,recalculation=n,
       cached=True,form_cases=6,no_purchase=True)
    (OUT/'Workbook.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('passed',cases,n)
if __name__=='__main__':run()
