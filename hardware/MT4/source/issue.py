"""Build isolated fabrication package from validated output. X1/X2 are not components."""
from board import *
from routes import tracks,vias
from cam import files,validate
from panel import render
from handoff import zipfiles,ipc_check
from tempfile import TemporaryDirectory
import csv,hashlib,shutil,zipfile,io
def output(p):
    global dest,ass,fab,doc
    dest=p
    ass=dest/'Assembly'
    fab=dest/'Fabrication'
    doc=dest/'Documents'
output(PARENT)
digest=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def prove():
    # Independent cross-check against the receptacle faces, not routing order.
    faces={'J1':[(13.15,15.,'A_POS'),(18.15,15.,'A_NEG'),(22.,14.,'A_L'),(22.,16.,'A_H')],
           'J2':[(13.5,33.,'B_POS'),(8.5,33.,'B_NEG')],
           'J3':[(23.375,35.325,'B_H'),(24.625,35.325,'B_L'),(21.525,31.975,'NC'),(26.475,31.975,'NC')]}
    for r,s in faces.items():
        for i,(x,y,n)in enumerate(s,1):
            p=pads[f'{r}.{i}']
            assert p[:2]==(x,y)and p[-1]==n
    assert len(pads)==18 and len(MOUNTS)==4 and len(tracks)==8 and not vias
    edges=[]
    for i,(b,j)in enumerate([('A',['J1.1','J1.2','J1.4','J1.3']),('B',['J2.1','J2.2','J3.1','J3.2'])],1):
        for k,(pin,role) in enumerate(zip(j,['POS','NEG','H','L']),1):
            key=b+'_'+role;to=f'X{i}.{k}'
            assert {a for a,v in pads.items()if v[-1]==key}=={pin,to}
            t=[a for a in tracks if a[0]==key]
            assert len(t)==1
            _,l,w,pts=t[0]
            assert pts[0]==pads[pin][:2]and pts[-1]==pads[to][:2]
            assert all(min(abs(x-u),abs(y-v))<1e-6 or abs(abs(x-u)-abs(y-v))<1e-6 for (x,y),(u,v)in zip(pts,pts[1:]))
            edges.append([b,key,pin,to,*pads[pin][:2],*pads[to][:2],l,w,round(sum(math.dist(a,c)for a,c in zip(pts,pts[1:])),3)])
    return edges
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
    with (doc/'Networks.csv').open(encoding='utf-8-sig',newline='')as s:rows=list(csv.reader(s))[1:]
    assert [[str(v)for v in t]for t in edges]==rows
    print('validated 8 isolated paths, 18 pads, 14 PTH, 4 NPTH and 4 SMT lands')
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
        if r[0]=='X':continue
        key=choices[r];mpn,sku,brand,desc,price=stock[key]
        pop=(int(r=='J1'),int(r!='J1'),1,5 if r=='J1'else 1)
        bom.append([r,mpn,brand,sku,'THT'if hole else'SMT',*pop,price,'预留'if r=='J2'else'商城快照',desc,ref_url(key)])
        place_rows.append([r,parts[r]['footprint']['name'],'Top',x,round(H-y,5),w,h,z,px,round(H-py,5),net,a,desc])
    ctext(ass/'BOM.csv','Ref MPN Manufacturer LCSC Mount A B AB Six_cards Unit_CNY Price_basis Note Drawing'.split(),bom)
    ctext(ass/'Placement.csv','Ref Footprint Face BodyX_mm BodyY_mm W_mm H_mm Z_mm Pin1X_mm Pin1Y_mm Pin1_net EDA_deg Note'.split(),place_rows)
    ctext(doc/'Networks.csv','Bank Net Pin Probe PinX_mm PinY_mm ProbeX_mm ProbeY_mm CuLayer Width_mm Length_mm'.split(),edges)
    ctext(doc/'Pads.csv','Pad Net X_from_left_mm Y_from_top_mm D_x_mm D_y_mm PTH_mm'.split(),[[r,n,x,y,w,h,d]for r,(x,y,w,h,d,n)in pads.items()])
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
    result.update(native_version=native['version'],symbols=len(parts),components_both_banks=len(bom),pins=len(pads),ipc_pins=cnt,
        via_count=len(vias),paths=len(tracks),copper_segments=len(native['geom']['lines']),layers_signal=len(native['layers']),
        saved_and_reopened=True,erc_issues=len(native['erc']['details']),drc_issues=len(native['drc']['details']),
        unconnected=native['rats']['total'],fab_zip_sha256=digest(zfile),sources_sha256=sources)
    area=sum(v['exposed_mm2']for v in result['layers'].values())
    walls=sum(math.pi*d*1.60 for d in drills_pth(root))
    result.update(exposed_copper_mm2=round(area,3),nominal_walls_mm2=round(walls,3),
                  one_face_equivalent_percent=round(100*(area+walls)/(W*H),3))
    dump(doc/'Checks.json',result)
    release_check()
def drills_pth(root):
    from panel import drills
    return drills(root/'Drill_PTH_Through.DRL').values()
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tag',nargs='?',help='validated build id under MT4_ROOT/tests')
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
