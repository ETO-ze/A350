"""Round-trip Drive drawing packs, cross-check batch selection, exercise refusals."""
from pathlib import Path
import io, sys, json, zipfile, warnings, tempfile
import fitz
from a350 import make as m
from a350.quote import VARIANTS
from a350.spec import ROOT

def same_file(path,b):
    if path.exists():
        assert path.read_bytes()==b, str(path)+' already exists and differs'
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb')as f:f.write(b)
    assert path.read_bytes()==b

def main(packs=False):
    raw=m.sources()
    parts,files=m.load(raw)
    computed=json.loads((m.BASE/'Checks.json').read_bytes())
    results={};bad=[]
    def deny(name,func,*args):
        try:func(*args)
        except (ValueError,FileExistsError):bad.append(name)
        else:raise AssertionError(name)
    def case(name,variant,lots=None,keys=None,groups=None,ship=False):
        chosen=m.choose(parts,variant,lots,keys,groups)
        info=m.summarize(chosen,variant)
        if not(lots or keys or groups):
            exp=computed['versions'][variant]
            assert info['make_skus']==exp['item_types']and info['make_quantity_max']==exp['pieces_up_to']
            assert info['optional_shims']==exp['conditional_shims']==2
            assert len(info['hold_for_ATI'])==exp['original_mounts_required']==16
            assert info['cuts']==40 and info['profile_types']==27
        data=m.bundle(raw,files,chosen,variant)
        package=m.archive(data)
        m.verify(package,data)
        with zipfile.ZipFile(io.BytesIO(package))as f:
            assert f.testzip()is None
            check=f.read('SHA256SUMS.txt').decode('ascii').splitlines()
            assert len(check)==len(data)-1
            for s in check:
                sha,path=s.split('  ')
                assert m.digest(f.read(path))==sha
        rows=m.table(data['Parts.csv']);included=m.table(data['Files.csv'])
        assert {r['图号']for r in rows}==set(chosen)
        assert {r['原件']for r in included}=={r['路径']for r in files if r['图号']in chosen}
        for r in included:
            assert r['包内路径'].startswith(m.folder(chosen[r['图号']])+'/'+r['批次']+'/'+r['图号']+'/')
            assert data[r['包内路径']]==(ROOT/r['原件']).read_bytes()
        for t in ('Holes.csv','Cut.csv','SHS.csv','Drill.csv'):
            expected=[r for r in m.table(raw[t if t in raw else '../../support/'+t])if r['图号']in chosen]
            assert expected==(m.table(data[t])if t in data else[])
        with fitz.open(stream=data['Drawings.pdf'],filetype='pdf')as f:
            n_pages=len(f)
            bookmark=f.get_toc()
            assert len(bookmark)==len(rows)+2+sum(k in chosen for k in ['W01E','W30-F'])
            assert len(f[0].get_links())==len(rows)
            assert variant in f[0].get_text()
            for e,entry in zip(rows,bookmark[-len(rows):]):
                k=e['图号'];a=int(e['本包起页']);b=int(e['本包末页'])
                assert a==entry[-1]and k in entry[1] and e['单台件数上限']==parts[k][variant]
                assert b-a==int(parts[k]['末页'])-int(parts[k]['起页'])
                assert parts[k]['主文件']in f[b-1].get_text()
            assert b==len(f)
        row=dict(variant=variant,drawings=len(rows),pages=n_pages,attachments=len(included),
                 make_max=info['make_quantity_max'],cuts=info['cuts'],holds=len(info['hold_for_ATI']))
        if ship:
            path=ROOT/'build/release'/('A350-'+name+'.zip')
            if packs:same_file(path,package)
            row.update(package=path.name,bytes=len(package),sha256=m.digest(package))
        results[name]=row
        print(name,n_pages,len(included),len(package),flush=True)
        return data

    for v in VARIANTS:
        data=case(v+'-Make',v,ship=v in ('KIT','C6'))
        if v in ('C6','KIT'):
            assert all('C61/'+file in ' '.join(data)for file in ('Blank/C61M.step','Blank/C61M.stl','Finished/C61.step'))
            assert not any('T13'in x and x.lower().endswith('.step')for x in data)
            assert 'Trial/Flat/C63/A350-C6-Labels.pdf'in data
        if v=='KIT':assert len(m.table(data['Files.csv']))==256
    enclosure=sorted(k for k in parts if k.startswith('E'))
    assert len(enclosure)==19
    case('C6-Enclosure','C6',keys=enclosure,ship=True)
    case('C6-SLS-Trial','C6',lots=['SLS'],groups=['Trial'],ship=True)
    case('C6-FDM-Trial','C6',lots=['FDM'],groups=['Trial'],ship=True)
    case('C6-ATI','C6',groups=['Hold-ATI'])
    case('Partial','P11-4',keys=['P16','F02','R02','C81','T13','W01E'])
    case('Back','B99-FIO',keys=['W30-F'])
    case('Carrier','C6',keys=['C61','C62','C63','P14','PB2L'])
    t=case('Shim','300g',keys=['T13'])
    a=m.archive(t)
    assert a==m.archive(m.bundle(raw,files,m.choose(parts,'300g',['Shim']),'300g'))
    for name,conf,lots,ids,g in [
        ('bad variant','A',None,None,None),('wrong variant','P11',None,['C61'],None),
        ('mixed ids','C6',None,['E11','PB2'],None),('old fixture','KIT',None,['K19'],None),
        ('two ids','KIT',None,['C61']*2,None),('dup lots','KIT',['Tube','Tube'],None,None),
        ('dup group','C6',None,None,['Cut','Cut']),('extra lot','C6',['SLS','FDM'],['E11'],None),
        ('wrong group','C6',None,['W01E'],['Trial']),('choice mismatch','C6',['Turn'],['C61'],None),
        ('empty','P11',['MJF'],None,None),('extra group','P11',['Shim'],None,['Measure','Trial'])]:
        deny(name,m.choose,parts,conf,lots,ids,g)
    deny('digest',m.asset,dict(files[0],SHA256='0'*64))
    deny('path',m.asset,dict(files[0],路径='../x.step'))
    deny('book revision',m.load,{**raw,'A350-Drive-Make.pdf':b'x'})
    deny('bad header',m.table,b'A,A\n1,2\n')
    deny('bad content',m.verify,m.archive(dict(t,**{'README.txt':b'x'})),t)
    deny('bad archive',m.verify,a[:-32],t)
    deny('missing',m.verify,m.archive({k:v for k,v in t.items()if k!='Drawings.pdf'}),t)
    deny('extra',m.verify,m.archive(dict(t,extra=b'x')),t)
    fake=io.BytesIO(a)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore',UserWarning)
        with zipfile.ZipFile(fake,'a')as f:f.writestr('Parts.csv',t['Parts.csv'])
    deny('duplicate member',m.verify,fake.getvalue(),t)
    with tempfile.TemporaryDirectory()as tmp:
        path=Path(tmp)/'cut.zip'
        m.deliver(path,t,False)
        assert m.deliver(path,t,True)['sha256']==m.digest(a)
        deny('wrong job',m.deliver,path,data,True)
        deny('no overwrite',m.deliver,path,t,False)
        deny('wrong extension',m.deliver,path.with_suffix('.csv'),t,False)
        assert path.read_bytes()==a
    out=dict(source=m.digest((m.BASE/'Source.json').read_bytes()),pymupdf=fitz.VersionBind,
             variants=len(VARIANTS),roundtrips=len(results),rejects=len(bad),cases=results,rejected=bad)
    (m.BASE/'Tests.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print(len(results),'roundtrips',len(bad),'rejections')
if __name__=='__main__':main('--packs'in sys.argv)
