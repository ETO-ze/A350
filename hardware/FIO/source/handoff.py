"""Copy only product files after cross-checking the native export, source pins and independent CAM."""
from board import *
from routes import tracks,vias
from cam import validate,files
from collections import defaultdict,Counter
import hashlib,re,io,csv,zipfile,shutil
dest=PARENT
fab=dest/'Fabrication'
ass=dest/'Assembly'
doc=dest/'Documents'
def zipfiles(fn,paths):
    with zipfile.ZipFile(fn,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for f,filename in sorted(paths,key=lambda r:r[1]):
            entry=zipfile.ZipInfo(filename,date_time=(2026,12,27,0,0,0))
            entry.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(entry,f.read_bytes())
def ipc_check(src):
    seen={};via_set=set()
    for line in src.read_text(encoding='utf8').splitlines():
        if line[:3]not in ('317','327','367'):continue
        n=line[3:17].strip()
        x,y=(int(z)*.00254 for z in re.search(r'X\s*(\d+)Y\s*(\d+)',line).groups())
        if line.startswith('367'):
            assert min(math.dist((x,H-y),q)for q in MOUNTS)<.002
            continue
        r,num=line[20:26].strip(),line[27:31].strip()
        if r=='VIA':
            m=[j for j,(net,p,*_)in enumerate(vias)if net==n and math.dist((x,H-y),p)<.002]
            assert len(m)==1
            via_set.add(m[0]);continue
        k=r+'.'+num
        a,b,dx,dy,dr,z=pads[k]
        assert math.dist((x,H-y),(a,b))<.002 and n==('N/C'if z=='NC'else z),(k,n,x,y,a,b)
        assert k not in seen
        seen[k]=n
    assert set(seen)==set(pads)and len(via_set)==len(vias)
    return len(seen)
def make(tag):
    root=files(tag);tmp=root.parent
    result=validate(root)
    assert not any(k.get('silk_under_0.12_mm') for k in result['mask_and_paste'].values())
    assert min(a['min_gap_mm']for a in result['layers'].values())>.19
    for sub in [fab,ass,doc]:sub.mkdir(parents=True,exist_ok=True)
    qty=Counter(choices.values());bom=[];placement=[];connect=[];envelope=[];paste=[];lp=[];smt=[];conn=[]
    t=tmp/'PickPlace.csv'
    native={row['Designator']:row for row in csv.DictReader(io.StringIO(t.read_text(encoding='utf16')),delimiter='\t')}
    assert set(native)==set(parts)
    key=lambda a:(a[0],int(a[1:]))
    for val,num in qty.items():
        refs=sorted([r for r,v in choices.items()if v==val],key=key)
        r=refs[0];mpn,c,maker,info,cny=stock[val]
        fp=parts[r]['footprint']['name']
        side='THT' if pads[r+'.1'][4]else 'SMT'
        bom.append([val,mpn,maker,c,fp,side,' '.join(refs),num,info,cny,round(num*cny,2),ref_url(val)])
        if side=='SMT':paste.append([mpn,','.join(refs),fp,c])
    for r in sorted(parts,key=key):
        p=parts[r];v=choices[r];mpn,c,maker,info,_=stock[v]
        x,y,a=place[r];u,w,dx,dy,dz=bodies[r];px,py,_,_,hole,net=pads[r+'.1']
        fp=p['footprint']['name']
        side='THT'if hole else'SMT'
        row=native[r]
        val=lambda k:float(row[k].removesuffix('mm'))
        mx,my=val('Mid X'),val('Mid Y')
        assert max(abs(val(k)-z)for k,z in [('Ref X',x),('Ref Y',H-y),('Pad X',px),('Pad Y',H-py)])<.006,(r,row)
        assert int(float(row['Rotation']))%360==a and row['Layer']=='T'and row['SMD']==('No'if hole else'Yes')
        cm=notes[r]or (('色条端为1脚 K'if v not in ('Green','Amber')else '1脚为 A，白线标 K')if r[0]=='D'else
            '丝印实心点为引脚 1' if r.startswith('U')else'印字朝板下沿，金属背板接 D'if r[0]=='Q'else
            '长脚 +，负极条朝右'if r=='C3'else'')
        placement.append([r,v,fp,maker,mpn,c,side,'Top',x,round(H-y,6),a,px,round(H-py,6),net,mx,my,u,round(H-w,6),cm])
        envelope.append([r,u,round(H-w,6),dx,dy,dz,'cylinder'if r=='C3'else'box',cm,'Top',1.6,round(1.6+dz,4)])
        if not hole:smt.append([r,mx,my,'Top',a])
        for n,net in p['pins'].items():
            k=r+'.'+n
            lp.append([r,n,net,*pads[k][:2],pads[k][4]])
            if r[0]=='J':conn.append([r,mpn,notes[r],n,net,px,round(H-py,5)])
    cost=round(sum(a[-2]for a in bom),2)
    ctext(ass/'BOM.csv',['Value','MPN','Manufacturer','LCSC','Footprint','Mount','Designators','Quantity','Description','Budget_CNY','Total_CNY','Source'],bom)
    ctext(ass/'JLC-BOM-SMT.csv',['Comment','Designator','Footprint','LCSC Part #'],paste)
    ctext(ass/'JLC-CPL-SMT.csv',['Designator','Mid X','Mid Y','Layer','Rotation'],smt)
    ctext(ass/'Placement.csv','Designator Value Footprint Manufacturer MPN LCSC Process Layer Origin_X_mm Origin_Y_mm EDA_rotation_deg Pad1_X_mm Pad1_Y_mm Pad1_net EDA_Mid_X_mm EDA_Mid_Y_mm Body_X_mm Body_Y_mm Assembly_hint'.split(),placement)
    ctext(dest/'Mechanical/Envelope.csv','Reference Body_center_X_mm Body_center_Y_mm Width_X_mm Depth_Y_mm Height_from_selected_surface_mm Geometry Note Assembly_side Z_min_mm Z_max_mm'.split(),envelope)
    ctext(doc/'Pin-Net.csv','Ref Pin Net FromLeft_mm FromTop_mm Drill_mm'.split(),lp)
    ctext(doc/'Connector-Pinout.csv','Ref Header Function Pin Net Pin1_from_left_mm Pin1_from_bottom_mm'.split(),conn)
    for f in (tmp/PRJ).rglob('*'):
        if f.is_file() and f.suffix in ('.eprj3','.epcb2','.esch2','.ecfg','.evar'):
            target=dest/f.relative_to(tmp/PRJ);target.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(f,target)
    for f,p in [('Schematic.svg',doc/'FieldIO.svg'),('Netlist.ipc',fab/(PRJ+'.ipc')),('PickPlace.csv',ass/'Native-PnP.tsv')]:
        shutil.copyfile(tmp/f,p)
    cnt=ipc_check(fab/(PRJ+'.ipc'))
    for s in ('Top','Bottom'):
        shutil.copyfile(dest.parents[1]/'build/uv/FIO'/(s+'-view.png'),doc/(s+'.png'))
    fzip=fab/(PRJ+'-Gerber.zip')
    zipfiles(fzip,[(f,f.name)for f in root.iterdir() if f.suffix.upper() in {'.GTL','.GBL','.GTS','.GBS','.GTO','.GBO','.GTP','.GKO'}or
        f.name in ['Drill_PTH_Through.DRL','Drill_NPTH_Through.DRL']])
    with zipfile.ZipFile(fzip)as z:assert len(z.namelist())==10 and z.testzip()is None
    native_qa=read(tmp/'export/native.json')
    result.update(native_version=native_qa['version'],parts=len(parts),pins=len(pads),ipc_pins=cnt,via_count=len(vias),
        smt_count=len(smt),tht_count=len(parts)-len(smt),raw_lines=len(native_qa['geom']['lines']),
        saved_and_reopened=True,erc_issues=len(native_qa['erc']['details']),drc_issues=len(native_qa['drc']['details']),
        unconnected=native_qa['rats']['total'],whole_order_CNY_before_spares=cost,
        fab_zip_sha256=hashlib.sha256(fzip.read_bytes()).hexdigest())
    result['via_note']='The raw, redundant via-only subset was inspected and omitted from the order ZIP.'
    dump(doc/'Checks.json',result)
    print('Published',len(placement),len(smt),len(lp),len(conn),cost)
if __name__=='__main__':make(sys.argv[1])
