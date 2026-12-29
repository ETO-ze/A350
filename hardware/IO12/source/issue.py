"""Build isolated fabrication package from validated output. IO12. No external writes."""
from board import *
from routes import tracks,vias,audit
from contract import verify
from cam import files,validate
from panel import render
from handoff import zipfiles,ipc_check
from tempfile import TemporaryDirectory
import csv,hashlib,subprocess,shutil,zipfile,io
def output(p):
    global dest,ass,fab,doc
    dest=p
    ass=dest/'Assembly'
    fab=dest/'Fabrication'
    doc=dest/'Documents'
output(PARENT)
digest=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def prove():
    assert not any(audit())
    return verify(parts,pads,choices,tracks,vias,MOUNTS)
def readrows(file):
    with file.open(encoding='utf-8-sig',newline='')as f:return list(csv.reader(f))[1:]
def listparts():
    rows=[];bom=[];aggregate=[];cpl=[];paste=[]
    for r in sorted(parts,key=lambda k:(k[0],int(k[1:]))):
        x,y,a=place[r];u,v,w,h,z=bodies[r];px,py,_,_,hole,net=pads[r+'.1']
        key=choices[r];mpn,sku,brand,desc,price=stock[key]
        bom.append([r,mpn,brand,sku,'THT'if hole else'SMT',1,price,'估算',desc,ref_url(key)])
        rows.append([r,parts[r]['footprint']['name'],'Top',round(x,5),round(H-y,5),u,round(H-v,5),w,h,z,px,round(H-py,5),net,a,notes[r] or desc])
        if not hole:
            assert math.dist((x,y),(u,v))<1e-9
            cpl.append([r,str(u)+'mm',str(round(H-v,5))+'mm','Top',a])
    for key in sorted(set(choices.values())):
        mpn,sku,brand,desc,price=stock[key]
        refs=[r[0]for r in bom if choices[r[0]]==key]
        aggregate.append([key,mpn,brand,sku,' '.join(refs),len(refs),price,round(price*len(refs),2),desc,ref_url(key)])
        if not pads[refs[0]+'.1'][4]:
            model=parts[refs[0]]['footprint']['name']
            assert sku and all(parts[r]['footprint']['name']==model and not pads[r+'.1'][4] for r in refs)
            paste.append([mpn,','.join(refs),model,sku])
    assert len(rows)==121 and len(cpl)==89
    assert sorted(q for r in paste for q in r[1].split(','))==sorted(r[0]for r in cpl)
    return {'BOM':('Ref MPN Manufacturer LCSC Mount Qty Unit_CNY Price_basis Note Drawing'.split(),bom),
      'Parts':('Value MPN Manufacturer LCSC Refs Qty Unit_CNY Total_CNY Description Drawing'.split(),aggregate),
      'Placement':('Ref Footprint Face OriginX_mm OriginY_mm BodyX_mm BodyY_mm W_mm H_mm Z_mm Pin1X_mm Pin1Y_mm Pin1_net EDA_deg Note'.split(),rows),
      'JLC-BOM-SMT':(['Comment','Designator','Footprint','LCSC Part #'],paste),
      'CPL-SMT':(['Designator','Mid X','Mid Y','Layer','Rotation'],cpl)}
def pinrows():return [[r,n,x,y,w,h,d]for r,(x,y,w,h,d,n)in pads.items()]
def release_check():
    edges=prove()
    zfile=fab/(PRJ+'-Gerber.zip')
    checks=read(doc/'Checks.json')
    assert checks['fab_zip_sha256']==digest(zfile)
    assert not any(checks[k]for k in ['erc_issues','drc_issues','unconnected','via_count'])
    assert checks['ipc_pins']==ipc_check(fab/(PRJ+'.ipc'))==len(pads)
    with TemporaryDirectory() as folder,zipfile.ZipFile(zfile) as z:
        root=Path(folder)/'cam';root.mkdir()
        assert z.testzip()is None and len(z.namelist())==len(set(z.namelist()))==10
        for file in z.namelist():
            if Path(file).name!=file or file in ('..','.'):raise ValueError(file)
            (root/file).write_bytes(z.read(file))
        result=validate(root)
        for k,v in json.loads(json.dumps(result)).items():assert checks[k]==v,k
    for name,s in checks['sources_sha256'].items():assert digest(dest/name)==s,name
    assert checks['normalized_lint']==100 and checks['layers_signal']==2
    for name,s in checks['issued_sha256'].items():assert digest(dest/name)==s,name
    for key,(header,t)in listparts().items():
        assert readrows(ass/(key+'.csv'))==[[str(v)for v in row]for row in t]
    assert readrows(doc/'Pads.csv')==[[str(v)for v in row]for row in pinrows()]
    rows=readrows(doc/'Networks.csv')
    assert [[str(v)for v in t]for t in edges]==rows
    print('validated 76 networks, 288 lands, 110 PTH, 4 NPTH, 89 SMT and 32 THT components')
def issue(tag):
    if not tag.isalnum():raise ValueError(tag)
    edges=prove()
    root=files(tag);tmp=root.parent
    result=validate(root)
    render(root)
    native=read(tmp/'export/native.json')
    for p in (ass,fab,doc):p.mkdir(parents=True,exist_ok=True)
    rows={a['Designator']:a for a in csv.DictReader(io.StringIO((tmp/'PickPlace.csv').read_text(encoding='utf16')),delimiter='\t')}
    assert set(rows)==set(parts)
    place_rows=[];bom=[]
    for r,row in sorted(rows.items()):
        x,y,a=place[r];u,v,w,h,z=bodies[r];px,py,_,_,hole,net=pads[r+'.1']
        num=lambda k:float(row[k].removesuffix('mm'))
        assert max(abs(num(k)-z0)for k,z0 in [('Ref X',x),('Ref Y',H-y),('Pad X',px),('Pad Y',H-py)])<.006
        assert row['Layer']=='T'and float(row['Rotation'])==a and row['SMD']==('No'if hole else'Yes')
        assert row['Value']==choices[r] and row['Footprint']==parts[r]['footprint']['name']
    for key,(header,data)in listparts().items():ctext(ass/(key+'.csv'),header,data)
    ctext(doc/'Networks.csv','Net Pins Endpoints Segments Top_mm Bottom_mm'.split(),edges)
    ctext(doc/'Pads.csv','Pad Net X_from_left_mm Y_from_top_mm D_x_mm D_y_mm PTH_mm'.split(),pinrows())
    subprocess.run(['node',str(Path(__file__).resolve().with_name('view.cjs')),tag,'export',str(doc/'Circuit.pdf')],check=True)
    assert (doc/'Circuit.pdf').read_bytes().startswith(b'%PDF')
    sources={}
    for f in sorted((tmp/PRJ).rglob('*')):
        if f.is_file()and f.suffix in ('.eprj3','.epcb2','.esch2','.ecfg','.evar')and '.tmp'not in f.parts:
            target=dest/f.relative_to(tmp/PRJ);target.parent.mkdir(exist_ok=True,parents=True)
            if target.exists()and target.read_bytes()!=f.read_bytes():
                raise FileExistsError('use an empty output directory for new CAD data: '+str(target))
            shutil.copyfile(f,target);sources[target.relative_to(dest).as_posix()]=digest(f)
    assert len(sources)==5
    for f,p in [('Schematic.svg',doc/'Circuit.svg'),('Netlist.ipc',fab/(PRJ+'.ipc')),('uv/Top-view.png',doc/'Top.png'),('uv/Bottom-view.png',doc/'Bottom.png')]:
        shutil.copyfile(tmp/f,p)
    cnt=ipc_check(fab/(PRJ+'.ipc'))
    zfile=fab/(PRJ+'-Gerber.zip')
    zipfiles(zfile,[(f,f.name)for f in root.iterdir() if f.suffix.upper()in {'.GTL','.GBL','.GTS','.GBS','.GTO','.GBO','.GTP','.GKO'}or
        f.name in ['Drill_PTH_Through.DRL','Drill_NPTH_Through.DRL']])
    result.update(native_version=native['version'],symbols=len(parts),components=len(parts),smt=89,tht=32,normalized_lint=read(tmp/'lint-final.json')['score'],pins=len(pads),ipc_pins=cnt,
        via_count=len(vias),paths=len(tracks),copper_segments=len(native['geom']['lines']),layers_signal=len(native['layers']),
        saved_and_reopened=True,erc_issues=len(native['erc']['details']),drc_issues=len(native['drc']['details']),
        unconnected=native['rats']['total'],fab_zip_sha256=digest(zfile),sources_sha256=sources)
    area=sum(v['exposed_mm2']for v in result['layers'].values())
    walls=sum(math.pi*d*1.60 for d in drills_pth(root))
    result.update(exposed_copper_mm2=round(area,3),nominal_walls_mm2=round(walls,3),
                  one_face_equivalent_percent=round(100*(area+walls)/(W*H),3))
    result.update(board_mm=[W,H,1.6],copper_um=[35,35],budget_estimate_CNY=round(sum(stock[v][-1]for v in choices.values()),2))
    result['issued_sha256']={f.relative_to(dest).as_posix():digest(f)for p in (ass,doc,fab)for f in sorted(p.iterdir())if f.is_file()}
    dump(doc/'Checks.json',result)
    release_check()
def drills_pth(root):
    from panel import drills
    return drills(root/'Drill_PTH_Through.DRL').values()
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tag',nargs='?',help='validated build id under IO12_ROOT/tests')
    p.add_argument('--out',type=Path,help='new folder for assembly, native and CAM, or existing folder to check')
    args=p.parse_args()
    if not __debug__:p.error('remove -O to enable geometric checks')
    if args.tag is None:
        if args.out:output(args.out.resolve(strict=True))
        release_check()
    else:
        if not args.out:p.error('use --out with a new folder to preserve the published package')
        target=args.out.absolute()
        if target.exists() or target.is_symlink():p.error('output exists')
        if target.resolve().is_relative_to(PARENT)or target.resolve().is_relative_to(WORK/'tests'):
            p.error('select a separate delivery folder')
        target.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=target.parent)as td:
            output(Path(td)/'new')
            issue(args.tag)
            if target.exists()or target.is_symlink():raise FileExistsError(target)
            dest.rename(target)
        print('CAD package:',target)
