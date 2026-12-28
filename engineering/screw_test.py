"""Exhaust the published C6 indexes and decode actual QR label rasters with the public CLI."""
from collections import Counter
import csv,json,hashlib,sys,subprocess,tempfile,fitz
from pathlib import Path
from a350 import screw as s
from a350.quote import master
from .screw_packs import location,PDF
from .screw_list import ROOT,OUT,sha,rows
from .screw_book import BOOK
from .paper import U
from PIL import Image
import cv2 as cv,numpy as np

def rejected(call):
    try:call()
    except ValueError:return 1
    raise AssertionError('Unexpectedly accepted input')

def run():
    cv.setNumThreads(1)
    idx=s.Index();checks=idx.query();buy=master(drive=True)
    assert checks['待快换认可图袋数']==27
    assert sha(PDF)==json.loads((OUT/'Inventory.json').read_bytes())['label_sha256']
    assert sha(BOOK)==json.loads((OUT/'Book.json').read_bytes())['sha256']
    # Check each locator from the user-facing query and from the label string.
    bad=0;locations=set();counter=Counter()
    for n,b in idx.b.items():
        res=idx.query(n);scanned=idx.query(b['二维码'])
        assert scanned.pop('标签与本版一致')and scanned==res
        assert len(res['位置'])==res['匹配位号数']==res['整袋螺钉数']
        for x in res['位置']:
            assert x['位号']not in locations
            locations.add(x['位号'])
            one=idx.query(x['位号'].lower())
            assert one['位置']==[x]and one['袋号']==n and one['匹配位号数']==1
            counter.update(x['每颗配件']);counter[b['SKU']]+=1
        tag=b['二维码']
        for invalid in (tag+'/copy',tag.replace('/C6/','/KIT/'),tag.replace('/DR1/','/DR2/'),
                tag.replace(b['SKU'],'UNKNOWN'),tag+'/Q6',tag.lower(),tag+' ',tag.rsplit('/',1)[0]+'/Q0'):
            bad+=rejected(lambda:idx.query(invalid))
    assert len(locations)==519
    for sku,qty in counter.items():
        q=idx.query(sku)
        assert qty==int(buy[sku]['C6'])==q['总件数']==sum(r['数量']for r in q['去向'])
        assert buy[sku]['名称或规格']==q['采购规格']
    assert len(counter)==51 and sum(counter.values())==647
    nf=0
    for key in idx.find:
        ans=idx.query(where=key)
        assert {u['袋号']for u in ans['分袋']}==idx.find[key]
        nf+=1
    for key in idx.obstruct:
        ans=idx.query(blocker=key)
        assert {r['位号']for r in ans['相关位置']}==idx.obstruct[key]
    for key in idx.sizes:
        ans=idx.query(key)
        assert idx.query(key.replace('×','x'))==ans
        assert set(v['SKU']for v in ans['分料号'])==idx.sizes[key]
    assert {k for k,v in idx.sizes.items()if len(v)>1}=={'M5×16','M6×16','M4×20'}
    for k,expected in [('M5x16',20),('M6x16',24),('M4x20',42)]:
        assert idx.query(k)['合计']==expected and '提醒'in idx.query(k)
    for name,ch in [('CP01-7','FIX-FW6N'),('CP01-8','FIX-FW6'),('CP02-5','FIX-FW6')]:
        assert idx.query(name)['位置'][0]['每颗配件']=={ch:1}
    assert idx.query('S8-01')['SKU']=='ISO-SH8-25'
    assert idx.query('W01.33')['SKU']=='ISO-SH8-30'
    assert idx.query('T1-S.01')['SKU']=='ATI-M5-16'
    assert idx.query('S2.01')['袋号']=='S081'and idx.query('J-V1-L1')['袋号']=='S089'
    for k,n in [('C61','S067'),('C62','S067'),('K16Y','S047'),('A62Q','S031'),('WB1','S064'),('A12','S018')]:
        assert n in {r['袋号']for r in idx.query(where=k)['分袋']}
    assert {r['位号']for r in idx.query(blocker='06/AHLOCK')['相关位置']}=={'H-D1-1','H-D1-2'}
    assert len(idx.query('H-D1-1')['位置'][0]['曲面复核'])==2
    for k in ('','../abc','S00','S01','S000','S112','WRONG','https://example.invalid','M4X22.1','M3x-5','AHLOCK','S02.001'):
        bad+=rejected(lambda:idx.query(k))
    bad+=rejected(lambda:idx.query(where=''))
    bad+=rejected(lambda:idx.query(blocker='not_a_body'))
    # A separate machine copy of a release should start with empty real measurements.
    log=rows(OUT/'Record.csv')
    for r in log:
        assert r['位号']in idx.p and all(not v for v in list(r.values())[8:])
    assert len(log)==519
    photos=0
    with tempfile.TemporaryDirectory()as stage,fitz.open(PDF)as f:
        dest=Path(stage)/'袋贴.png';pair=Path(stage)/'two.png'
        for i,(n,b)in enumerate(idx.b.items()):
            x,y=location(i%15);p=f[i//15]
            for dpi in (203,300):
                clip=fitz.Rect((x+42.4)*U,(y+9.6)*U,(x+62.4)*U,(y+29.4)*U)
                px=p.get_pixmap(clip=clip,dpi=dpi,colorspace=fitz.csGRAY,alpha=False)
                px.save(dest)
                text=s.image(dest)
                assert text==b['二维码']and idx.query(text)['袋号']==n
                photos+=1
            if i==0:
                px=p.get_pixmap(clip=fitz.Rect(x*U,y*U,(x+128)*U,(y+51.5)*U),dpi=203,alpha=False)
                px.save(pair);bad+=rejected(lambda:s.image(pair))
        def cli(*args,ok=True):
            r=subprocess.run([sys.executable,'-B','-X','utf8','-m','a350','screw',*args],capture_output=True)
            assert r.returncode==(0 if ok else 2),(args,r.stderr.decode('utf8','replace')[:500])
            if ok:return json.loads(r.stdout)
        assert cli('--image',str(dest))['袋号']=='S111'
        assert cli('CP01-7')==idx.query('CP01-7')
        assert cli('M5x16')==idx.query('M5x16')
        assert cli('--where','K16Y')==idx.query(where='K16Y')
        assert cli('--blocks','AHLOCK')==idx.query(blocker='AHLOCK')
        assert cli()==idx.query()
        cli('S001','--image',str(dest),ok=False);bad+=1
        Image.new('L',(200,200),255).save(pair);bad+=rejected(lambda:s.image(pair))
        pair.write_bytes(b'bad file');bad+=rejected(lambda:s.image(pair))
    proof=dict(locations=len(locations),bag_qr=len(idx.b),parts_and_operations=nf,blocking_queries=len(idx.obstruct),
        stock_lines=len(counter),hardware=sum(counter.values()),unique_screw_sizes=len(idx.sizes),
        png_from_label_pdf=photos,negative_cases=bad,cli_processes=7,filled_first_article_rows=0,
        scope='Local index, label rasters and evidence only. No printed tag, actual scan, fastener grade or hardware verified.')
    (OUT/'Queries.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8',newline='\n')
    print(proof)
if __name__=='__main__':run()
