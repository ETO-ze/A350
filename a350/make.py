"""Select and pack Drive drawings by production configuration or shop. Offline."""
import csv, hashlib, io, json, re, zipfile, zlib
from pathlib import Path, PurePosixPath
from collections import Counter
from .quote import master, VARIANTS
from .spec import ROOT
BASE=ROOT/'fabrication'/'Drive'
LOTS=('CNC','Turn','Flat','FDM','SLS','MJF','Shim','Tube','Rail','Duct')
INPUTS=('Parts.csv','Files.csv','Cut.csv','Holes.csv','Book.json','A350-Drive-Make.pdf',
        '../../procurement/Drive/Variants.csv','../../support/SHS.csv','../../support/Drill.csv')
GROUPS=('Trial','Hold-ATI','Measure','Cut')
def need(ok,message):
    if not ok:raise ValueError('Drive | '+message)
def digest(b):return hashlib.sha256(b).hexdigest()
def table(b):
    r=csv.DictReader(io.StringIO(b.decode('utf-8-sig')),strict=True)
    a=list(r)
    need(r.fieldnames and len(set(r.fieldnames))==len(r.fieldnames)and all(None not in row and None not in row.values()for row in a),'表头或列数有误')
    return a
def text_csv(rows):
    s=io.StringIO(newline='')
    f=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
    f.writeheader();f.writerows(rows)
    return s.getvalue().encode('utf-8-sig')
def sources():
    expected=json.loads((BASE/'Source.json').read_text(encoding='utf8'))
    raw={}
    for s in INPUTS:
        data=(BASE/s).read_bytes()
        need(expected[s]==digest(data),s+' 已变化，请从同一版重新生成图册和索引')
        raw[s]=data
    return raw
def require_part_codes(seq,k):
    v=tuple(seq or ())
    need(len(v)==len(set(v)),k+' 不要重复选择')
    return v
def folder(r):
    if r['条件']=='待快换认可图':return 'Hold-ATI'
    if r['图号']=='T13':return 'Measure'
    if r['类型']=='原材截取':return 'Cut'
    return 'Trial'
def load(raw):
    rows=table(raw['Parts.csv'])
    parts={r['图号']:r for r in rows}
    book=json.loads(raw['Book.json'])
    need(len(rows)==len(parts)==book['indexed']==170,'索引缺图或重复')
    buy=master(drive=True)
    saw=Counter(r['图号']for r in table(raw['Cut.csv']))
    need(len(saw)==27 and sum(saw.values())==40,'型材定尺数据错误')
    count=Counter(r['图号']for r in table(raw['Holes.csv']))
    need(sum(count.values())==868,'孔表条目不全')
    for k,r in parts.items():
        need(re.fullmatch('[A-Z][A-Z0-9-]{1,8}',k)and r['批次']in LOTS,k+' 图号或工序错误')
        need(12<=int(r['起页'])<=int(r['末页'])<=book['pages']and count[k]==int(r['孔位']),k+' 页码或孔数不符')
        sku=r['采购号']
        if k in saw:
            need(r['类型']=='原材截取'and all(int(r[v])==saw[k]for v in VARIANTS),k+' 截段数量不符')
        else:
            need(sku in buy and sku==('SHIM-T13'if k=='T13'else'MAKE-'+k),k+' 采购号不符')
            need(all(int(r[v])==buy[sku][v]for v in VARIANTS),k+' 与采购表不一致')
    files=table(raw['Files.csv'])
    need(len(files)==book['assets']and set(r['图号']for r in files)==set(parts),'缺少配套文件')
    need(book['sha256']==digest(raw['A350-Drive-Make.pdf']),'加工册与索引版次不同')
    return parts,files
def choose(items,variant,lots=None,keys=None,groups=None):
    need(variant in VARIANTS,'配置不存在')
    lots=require_part_codes(lots,'工艺');keys=require_part_codes(keys,'图号')
    groups=require_part_codes(groups,'分组')
    for g in groups:need(g in GROUPS,'没有该分组 '+g)
    for lot in lots:need(lot in LOTS,'没有该工艺 '+lot)
    selected={}
    for k,r in items.items():
        if not int(r[variant])or(lots and r['批次']not in lots)or(keys and k not in keys):continue
        if not groups or folder(r)in groups:selected[k]=r
    missing=[k for k in keys if k not in selected]
    need(not missing,'配置或工艺不含 '+', '.join(missing))
    need(selected,'筛选后没有项目')
    need(set(lots)<={r['批次']for r in selected.values()},'部分指定工艺没有对应图件')
    need(set(groups)<={folder(r)for r in selected.values()},'部分指定分组没有对应图件')
    return selected
def summarize(chosen,variant):
    made=[r for k,r in chosen.items()if r['类型']!='原材截取']
    cut=[r for k,r in chosen.items()if r['类型']=='原材截取']
    status=Counter(folder(r)for r in chosen.values())
    details={k:int(r[variant])for k,r in chosen.items()}
    return dict(status='reference',configuration=variant,items=len(chosen),make_skus=len(made),
        make_quantity_max=sum(int(r[variant])for r in made),optional_shims=details.get('T13',0),
        profile_types=len(cut),cuts=sum(int(r[variant])for r in cut),
        hold_for_ATI=[k for k,r in chosen.items()if folder(r)=='Hold-ATI'],
        lot_counts=dict(Counter(r['批次']for r in chosen.values())),stages=dict(status),
        quantities=details if len(details)<=18 else {},
        note='单台。加工件按上限计，T13 实配。型材截段由母料取得。待原厂的图号仅供询图。无设备访问、发布或下单。')
def asset(row):
    rel=row['路径'];p=PurePosixPath(rel)
    need(re.fullmatch('[A-Za-z0-9_./-]+',rel)and '..'not in p.parts and not p.is_absolute()and p.as_posix()==rel,'文件路径有误')
    file=(ROOT/rel).resolve()
    need(file.is_relative_to(ROOT.resolve()) and file.suffix.lower()in {'.step','.stl','.csv','.pdf','.dxf'},'配套文件范围有误')
    b=file.read_bytes()
    need(digest(b)==row['SHA256']and len(b)==int(row['字节']),rel+' 摘要或长度不符')
    return b
def contents(f,chosen,variant,entries):
    """A3 first page in the extracted volume. Each linked row is one drawing, not one unit."""
    import fitz
    p=f.new_page(pno=0,width=f[0].rect.width,height=f[0].rect.height)
    red=(.54,.10,.20);ink=(.09,.145,.185);gray=(.29,.34,.39);white=(1,1,1)
    teal=(.03,.44,.38);gold=(.62,.42,.13);blue=(.12,.39,.54)
    tone={'Trial':blue,'Hold-ATI':red,'Measure':gold,'Cut':teal}
    def box(x,y,w,h,c):
        p.draw_rect(fitz.Rect(x,y,x+w,y+h),fill=c,color=None)
    def label(x,y,text,size=10,color=ink,face='hebo',end=0):
        width=fitz.get_text_length(text,fontname=face,fontsize=size)
        if end:need(x+width<=end,'分册封面文字超限 '+text)
        p.insert_text((x,y),text,fontsize=size,fontname=face,color=color)
    def cn(x,y,text,size=11,color=ink):
        p.insert_text((x,y),text,fontsize=size,fontname='china-s',color=color)
    s=summarize(chosen,variant)
    box(36,31,10,64,red)
    label(59,60,'A350   /   DRIVE     '+variant,26)
    cn(60,86,'单台加工分册   /   点图号跳转到本包图页。先读第 2 页的技术条件，尺寸单位为毫米。',12,gray)
    nums=[('DRAWINGS',len(entries)),('MAKE  /  MAX',s['make_quantity_max']),('STOCK CUTS',s['cuts']),('ON HOLD  /  IDs',len(s['hold_for_ATI']))]
    for i,(k,v) in enumerate(nums):
        x=658+i*128
        label(x,49,k,10,gray)
        label(x,83,str(v),25,red if i==3 and v else ink)
    group=[('Trial','首件试配'),('Hold-ATI','仅供询图，暂停加工'),('Measure','实测选厚，可省略'),('Cut','从母料截取')]
    for i,(k,msg) in enumerate(group):
        x=37+i*275
        box(x,111,4,18,tone[k])
        label(x+11,124,k.upper()+'   '+str(s['stages'].get(k,0)),11,tone[k])
        cn(x+103,124,msg,10.8,gray)
    n=len(entries);cols=max(1,(n+33)//34);rows=(n+cols-1)//cols
    step=1128/cols
    gap=min(39,586/rows)
    for i in range(cols):
        x=37+step*i;w=step-11
        box(x,145,w,21,ink)
        for dx,h in [(6,'ID'),(w-157,'LOT'),(w-116,'ZONE'),(w-62,'QTY'),(w-29,'PG')]:
            label(x+dx,159,h,9.2,white)
        if cols<=3:cn(x+68,159,'名称',10,white)
        if cols==1:
            for dx,h in [(293,'材料'),(453,'单件孔位'),(542,'工艺条件'),(665,'实收量'),(760,'首件编号'),(872,'复核人')]:
                cn(x+dx,159,h,10,white)
        for j,e in enumerate(entries[i*rows:(i+1)*rows]):
            y=166+gap*j;z=y+gap/2+3.55
            k=e['图号'];r=chosen[k];g=e['分组'];v=e['单台件数上限']
            if j%2==0:box(x,y,w,gap,(.948,.961,.962))
            box(x,y,2,gap,tone[g])
            label(x+6,z,k,10.4,ink,end=x+w-159)
            if cols<=3:
                limit=int((w-233)/10)
                name=r['名称']
                cn(x+68,z,name if len(name)<=limit else name[:limit-1]+'…',9.8,gray)
            if cols==1:
                cn(x+293,z,r['材料'],9.8,gray)
                label(x+453,z,r['孔位'],10,gray)
                cn(x+542,z,e['条件'],9.9,tone[g])
                for dx,width in [(665,53),(760,74),(872,59)]:box(x+dx,z+1,width,.5,(.62,.65,.66))
            label(x+w-157,z,r['批次'],9.7,gray,'helv',x+w-117)
            label(x+w-116,z,g,9.6,tone[g],'hebo',x+w-64)
            label(x+w-62,z,('<='if k=='T13'else'')+str(v),10,ink)
            label(x+w-29,z,str(e['本包起页']).zfill(3),10,blue)
            p.insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(x,y,x+w,y+gap),'page':e['本包起页']-1})
    if n<=12:
        y=166+n*gap+22
        box(37,y,1117,21,(.948,.961,.962))
        cn(44,y+14,'首件记录   /   需配合的原件、实测值与偏差处理',11)
        for j in range(int((757-y-22)//32)):box(37,y+52+j*32,1117,.45,(.72,.74,.75))
    box(37,770,1117,1,(.75,.79,.79))
    cn(37,792,'每个图号只计一次。按此页和图纸右下角的红字取数量，原图中的其他配置仅供对照。型材定尺见 Cut.csv，原料另列。',11.8)
    cn(37,815,'本包页码以索引和书签为准。DM 编号沿用原图册。红色待确认件需取得快换厂商认可图后再复核。',10.5,gray)
    label(964,814,'DR1    /    FIRST ARTICLE     01',10,red)
def pick_guide(chosen,raw,variant):
    try:import fitz
    except ImportError as e:raise ValueError('导出需安装 PyMuPDF')from e
    ids=[2]+([10]if 'W01E'in chosen else[])+([11]if 'W30-F'in chosen else[])
    entries=[]
    for k,r in chosen.items():
        row=range(int(r['起页']),int(r['末页'])+1)
        a,b=len(ids)+2,len(ids)+len(row)+1
        entries.append({'图号':k,'名称':r['名称'],'配置':variant,'单台件数上限':int(r[variant]),'计量':r['类型'],
            '分组':folder(r),'工序':r['工序'],'材料':r['材料'],'条件':r['条件'],'采购号':r['采购号'],
            '本包起页':a,'本包末页':b,'原图起页':r['起页'],'原图末页':r['末页'],'目录':folder(r)+'/'+r['批次']+'/'+k+'/'})
        ids.extend(row)
    with fitz.open(stream=raw['A350-Drive-Make.pdf'],filetype='pdf')as f:
        f.select([i-1 for i in ids])
        contents(f,chosen,variant,entries)
        guides=[k for k in ('W01E','W30-F')if k in chosen]
        toc=[[1,variant+' 单台分册',1],[1,'技术条件',2]]+[[1,k+' 双面定位',j]for j,k in enumerate(guides,3)]
        for e in entries:
            k=e['图号'];r=chosen[k]
            qty=('<='if k=='T13'else'')+r[variant]
            tag=f"{variant}   /   {k}   x{qty}    /    {folder(r)}"
            toc.append([1,tag,e['本包起页']])
            for no in range(e['本包起页'],e['本包末页']+1):
                p=f[no-1]
                need(r['主文件']in p.get_text(),k+' 图页和模型不一致')
                # Empty footer zone. Preserve original quantities and all dimension marks.
                rect=fitz.Rect(761,796,1058,817)
                want=f"{variant}   /   {k}   x{qty}    /   {folder(r)}"
                need(fitz.get_text_length(want,fontname='hebo',fontsize=10.5)<290,'页脚超长 '+k)
                need(not p.get_textbox(rect).strip(),'页脚位置不空 '+k)
                p.insert_text((1052-fitz.get_text_length(want,fontname='hebo',fontsize=10.5),811.3),
                              want,fontname='hebo',fontsize=10.5,color=(.55,.09,.18))
        # Guide pages 010 and 011 in the source refer to source page numbers.
        first={e['图号']:e['本包起页']-1 for e in entries}
        for i,k in enumerate(guides,2):
            pg=f[i]
            for link in pg.get_links():pg.delete_link(link)
            rect=fitz.Rect(813.54,731.34,1153.70,773.86)
            pg.draw_rect(rect,fill=(.09,.145,.185),color=None)
            msg=k+'     /     OPEN SHEET     '+str(1+first[k]).zfill(3)
            pg.insert_text((890,757.1),msg,fontname='hebo',fontsize=12,color=(1,1,1))
            pg.insert_link({'kind':fitz.LINK_GOTO,'from':rect,'page':first[k]})
        f.set_toc(toc);f.set_metadata(dict(title='A350 Drive - '+variant,author='A350',subject='Offline shop selection'))
        payload=f.tobytes(garbage=4,deflate=True,no_new_id=True)
    with fitz.open(stream=payload,filetype='pdf')as f:
        need(len(f)==len(ids)+1 and len(f.get_toc())==len(toc),'分册索引有误')
        need([link.get('page')for link in f[0].get_links()]==list(first.values()),'分册跳转错误')
        for i,k in enumerate(guides,2):
            need([link.get('page')for link in f[i].get_links()]==[first[k]],'双面图跳转错误')
        for e in entries:
            for j in range(e['本包起页']-1,e['本包末页']):
                content=f[j].get_text()
                need(chosen[e['图号']]['SHA256'][:16]in content and variant+' / '+e['图号']+' x'in ' '.join(content.split()),'分册图号或版本错误')
    return entries,payload

def notes(variant,selected):
    n=summarize(selected,variant)
    tips=[
        f'A350   /   Drive    DR1    |    {variant}    单台选件',
        '',
        f'图号 {n["items"]} 种。加工件 {n["make_skus"]} 种，合计上限 {n["make_quantity_max"]} 件，另从母料截 {n["cuts"]} 段。',
        '本包是本次筛选范围。多个分包可能包含同一件，合并前按图号去重，不能相加。',
        'Drawings.pdf 封面可跳到单件页。看右下角红字和 Parts.csv 的本包数量，原图中其他配置仅作对照。',
        'Files.csv 记录本包路径、用途和原件摘要，SHA256SUMS.txt 可逐项检查。尺寸单位 mm。模型与图纸同用。',
        '每个目录按分组、工艺、图号排列。一个图号下多种文件描述同一件，不能按文件数投料。',
        'Trial 先核采购件实物、接口和工艺能力，再做试配首件。所有文件仅供原型试制准备。',
        'Holes.csv 有孔时随附。XYZ 为入口坐标，沿外法向的反方向加工。底孔不含螺纹。沉孔径和深另列。'
    ]
    if n['hold_for_ATI']:
        tips+=['Hold-ATI 仅供询图。取得快换原厂签认图、确认行程与接口并复核装配后再定稿。',
               '暂停加工    '+'  '.join(n['hold_for_ATI'])]
    if n['optional_shims']:tips+=['Measure 中 T13 按左右实际闭合跨距选片，可不装。仅附轮廓与选厚示例，不能把 0.35 当作固定厚度。']
    if n['cuts']:
        tips+=['Cut 下为定尺参考。Cut.csv 来自整站母料计划，筛选后保留原料号、原始位置和锯缝，空档可能供其他件使用。不要按截段追加买料。']
    if any(r['批次']=='Tube'for r in selected.values()):
        tips+=['方管须结合 SHS.csv 和 Drill.csv 逐个查实物编号、壁面和方向，单壁排气孔不可打穿对壁。']
    if 'C61'in selected:tips+=['C61 仅用 Blank 下的 C61M 印一件毛坯，STEP 和 STL 二选一。复核收缩与加工余量，修到 Finished 的 C61 尺寸。']
    if 'C63'in selected:tips+=['C63 依配套 PDF 取 A 至 D 四种识别片，各一片，打印原尺寸后校核标尺。']
    if 'W01E'in selected or 'W30-F'in selected:tips+=['双面台板 DXF 均从正面看，BACK 图层共用正面原点。实际翻面装夹时单独转换机床坐标。']
    if variant=='KIT':tips+=['KIT 包含可替换工装与共用件。不同装载方式按工序切换，不同时装机。']
    return ('\n'.join(tips)+'\n').encode('utf-8-sig')

def bundle(raw,files,chosen,variant):
    entries,pdf=pick_guide(chosen,raw,variant)
    dest={r['图号']:r['目录']for r in entries}
    members={'Drawings.pdf':pdf,'Parts.csv':text_csv(entries),'README.txt':notes(variant,chosen)}
    for key in ('Holes.csv','Cut.csv','../../support/SHS.csv','../../support/Drill.csv'):
        rows=[r for r in table(raw[key])if r['图号']in chosen]
        if rows:members[PurePosixPath(key).name]=text_csv(rows)
    index=[]
    for r in files:
        k=r['图号']
        if k not in chosen:continue
        name=PurePosixPath(r['路径']).name
        if k=='C61':name=('Blank/'if name.startswith('C61M.')else'Finished/')+name
        path=dest[k]+name
        need(r['批次']==chosen[k]['批次']and path not in members,'配套文件重名或分类错误 '+k)
        members[path]=asset(r)
        index.append({'图号':k,'分组':folder(chosen[k]),'批次':r['批次'],'用途':r['用途'],'包内路径':path,
            '字节':r['字节'],'SHA256':r['SHA256'],'原件':r['路径']})
    need({r['图号']for r in index}==set(chosen),'图件不全')
    members['Files.csv']=text_csv(index)
    members['SHA256SUMS.txt']=''.join(digest(v)+'  '+n+'\n' for n,v in sorted(members.items())).encode('ascii')
    need(len(set(n.lower()for n in members))==len(members),'文件名冲突')
    return members

def archive(members):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED)as pack:
        for name,data in sorted(members.items()):
            entry=zipfile.ZipInfo(name,(2026,12,28,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            pack.writestr(entry,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
    return buf.getvalue()

def verify(payload,members):
    # Compare with regenerated contents, never trust the checksums inside an input archive.
    try:
        with zipfile.ZipFile(io.BytesIO(payload))as f:
            names=f.namelist()
            need(len(names)==len(members)and set(names)==set(members),'包内文件缺失、多余或重名')
            for item in f.infolist():
                name=item.filename
                need(not item.flag_bits&1 and item.compress_type in (0,8)
                     and ((item.external_attr>>16) & 0o170000) in (0,0o100000),'成员类型错误 '+name)
                wanted=members[name]
                need(item.file_size==len(wanted)and f.read(item)==wanted,
                     name+' 内容与本地选择不同'+('，请核对 PyMuPDF 版本' if name=='Drawings.pdf'else''))
    except (zipfile.BadZipFile,NotImplementedError,RuntimeError,EOFError,zlib.error)as e:
        raise ValueError('无法完整读取加工包')from e

def deliver(path,members,check):
    path=Path(path)
    need(path.suffix.lower()=='.zip','请使用 .zip 路径')
    if check:
        with path.open('rb')as f:payload=f.read(64*1024*1024+1)
        need(len(payload)<=64*1024*1024,'文件超出本版合理范围')
    else:payload=archive(members)
    verify(payload,members)
    if not check:
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb')as f:f.write(payload)
        need(path.read_bytes()==payload,'写入后回读失败')
    return {'archive':str(path),'operation':'checked'if check else'created','sha256':digest(payload),
            'bytes':len(payload),'files':len(members),'assets':len(table(members['Files.csv']))}

def command(commands):
    p=commands.add_parser('make',help='按单台配置查询、打包或核对 Drive 加工图和模型')
    p.add_argument('variant',choices=VARIANTS)
    p.add_argument('--lot',action='append',choices=LOTS,help='按工艺，可重复')
    p.add_argument('--part',action='append',help='按图号，可重复')
    p.add_argument('--group',action='append',choices=GROUPS,help='按试制条件，可重复')
    ioopts=p.add_mutually_exclusive_group()
    ioopts.add_argument('--out',type=Path,help='新建 ZIP，拒绝覆盖')
    ioopts.add_argument('--check',type=Path,help='不解压，对照相同配置、本地文件与分册逐项核对')

def run(a):
    raw=sources()
    parts,files=load(raw)
    chosen=choose(parts,a.variant,a.lot,a.part,a.group)
    result=summarize(chosen,a.variant)
    if a.out or a.check:
        if a.out:need(not a.out.exists(),'目标已存在，换一个文件名')
        pieces=bundle(raw,files,chosen,a.variant)
        result.update(deliver(a.out or a.check,pieces,bool(a.check)))
    return result
