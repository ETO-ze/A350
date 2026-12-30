"""Select one Q26 variant, with a single drawing catalogue and no old tooling.

PDF sources keep their original dimensions. Index page numbers are the
absolute one-based pages in the new, variant-specific machining guide.
"""
from pathlib import Path
from collections import Counter,defaultdict
from tempfile import TemporaryDirectory
from dataclasses import dataclass
import fitz,zipfile,hashlib,json,re,math
from .q26_supply import ROOT,OUT as PROC,SH,S48,PATH,read,out,sha
from .q26_drawing import (INVENTORY,DRILLS,PN,GEO,step,Sheet,U,go,val,photo,note,
         ICE,PINK,MINT,STRAW,OCHRE,B,R,V,T,GR,WT,LG,BK,audit)

SOURCE=ROOT/'fabrication/Drive'
INDEX=ROOT/'fabrication/Q26'
RELEASE=ROOT/'build/release/Q26/Shop'
CACHE=ROOT/'build/Q26/Shop'
J4=PATH.parent/'Dock/STEP/JG4.step'
BOOKS={'D':SOURCE/'A350-Drive-Make.pdf','H':S48/'A350-S48.pdf','Q':PATH/'A350-Q26.pdf'}
MODES=['Drive','S48','Tools']
TITLE={'Drive':'常规肩部','S48':'助力选装','Tools':'检修和测量'}
NOTES={'Drive':'完整双工具工作站。肩轴保留 A11 与 A21。','S48':'完整双工具工作站。A11B、A21B、K11B、K12B 已替换常规版本。',
       'Tools':'检修托架与量检具各一套。仅检修试制使用。'}
JOB={'CNC':'机加','Flat':'平板','Turn':'车铣','SLS':'烧结','FDM':'熔丝','MJF':'喷射','Tube':'方管','Rail':'导轨','Duct':'线槽','Shim':'选厚'}
PROC_KEY={'CNC':'CNC','车磨':'Turn','车铣':'Turn','车削':'Turn','切割':'Flat','SLS':'SLS','MJF':'MJF','FDM':'FDM','线切割':'Flat'}
GUIDE={'D':'Drive 加工','H':'S48 专册','Q':'Q26 专册','J':'顶杆'}
EXCLUDED={'M02','M03','T11','T21','D05'}
NAMES={1:'封面',2:'公差',3:'索引'}
def rel(p):return p.relative_to(ROOT).as_posix()
def num(n):return str(int(n))if n is not None else ''
def title(mode):return 'A350-Q26-'+mode+'-Shop'


@dataclass
class Part:
    code:str
    sku:str
    issue:str
    group:str
    title:str
    material:str
    method:str
    route:str
    condition:str
    qty:int
    holes:list
    pages:tuple
    assets:list

    def row(self,first):
        page=first[self.code]
        name=self.assets[0][1]
        return {'图号':self.code,'采购号':self.sku,'数量':self.qty,'工法':self.route,'名称':self.title,
            '材料':self.material,'工序':self.method,'孔表行':len(self.holes),'起页':page,'末页':page+len(self.pages)-1,
            '来源':GUIDE[self.issue],'原页':self.pages[0],'条件':self.condition,'主文件':rel(name),'SHA256':sha(name)}

    def references(self):
        for role,p in self.assets:
            assert p.is_file()and p.stat().st_size>0,p
            yield {'图号':self.code,'工法':self.route,'用途':role,'路径':rel(p),'字节':p.stat().st_size,'SHA256':sha(p)}

    def drill(self):
        for r in self.holes:
            z=dict(zip('XYZ',('u','v','n')))
            if self.issue=='D':
                assert r['图号']==self.code
                yield r;continue
            if self.issue=='Q':
                normal=[int(float(r['n'+axis]))for axis in 'xyz']
                assert sum(map(abs,normal))==1
                j=next(j for j,v in enumerate(normal)if v)
                face=('+'if normal[j]>0 else'-')+'XYZ'[j]
                a=[r[k]for k in ('X','Y','Z')]
                features=[r[k]for k in ('nominal_drill_mm','depth_mm','thread','kind','cb_mm','cb_depth_mm','detail')]
            else:
                assert self.issue=='H'
                face=r['face'].translate(str.maketrans('UVN','XYZ'))
                a=[r[x+'_mm']for x in z.values()]
                t='M'+r['tap_M']if r['tap_M']else''
                features=[r['bore_mm'],r['depth_mm'],t,'通'if r['through']=='1'else'盲',r['counter_mm'],r['counter_depth_mm'],r['detail']]
            yield dict(zip(['图号','孔号','X_mm','Y_mm','Z_mm','外法向','底径_mm','全径深_mm','末道','性质','沉孔径_mm','沉孔深_mm','说明'],
               [self.code,r['index'],*a,face,*features],strict=True))


def base(active):
    files=defaultdict(list)
    holes=defaultdict(list)
    for r in read(SOURCE/'Files.csv'):
        k=r['图号']
        if k in EXCLUDED:continue
        if r['批次']not in ('Rail','Tube','Duct')and k not in active:continue
        p=ROOT/r['路径']
        assert sha(p)==r['SHA256'],p
        files[k].append((r['用途'],p))
    for r in read(SOURCE/'Holes.csv'):holes[r['图号']].append(r)
    for r in read(SOURCE/'Parts.csv'):
        n=int(r['C6']);k=r['图号']
        if not n or r['采购号']not in active.values():continue
        assert k not in EXCLUDED,k
        assert n>0 and rel(files[k][0][1])==r['主文件']and int(r['孔位'])==len(holes[k]),k
        yield Part(k,r['采购号'],'D',r['部位'],r['名称'],r['材料'],r['工序'],r['批次'],r['条件'],n,holes[k],
                   tuple(range(int(r['起页']),int(r['末页'])+1)),files[k])


def tool(active):
    for k,v in INVENTORY.items():
        if k not in active:continue
        f=step(k)
        assert sha(f)==GEO[k]['sha256']
        assets=[('成品模型',f)]
        for d in [PATH/'STL',PATH/'DXF',PATH/'Gauge']:
            for ext in ['.dxf','.stl']:
                file=d/(k+ext)
                if file.is_file():assets.append(('平面轮廓'if ext=='.dxf'else'打印网格',file))
        yield Part(k,active[k],'Q','工具接口',v['description'],v['stock'],v['process'],PROC_KEY[v['process']],
             '核实原厂接口或试配',int(v['qty']),DRILLS[k],(6,7)if k=='Q26A'else(PN[k],),assets)
    if 'JG4'in active:
        yield Part('JG4',active['JG4'],'J','散件托持','平端顶杆','POM-C','车削','Turn','已有时复用',1,[],(1,),[('成品模型',J4)])


def assist(active):
    info=read(S48/'Drill.csv')
    pf={r['code']:r['role'] for r in read(S48/'Profiles.csv')}
    check={r['file']:r['SHA256']for r in read(S48/'ReadParts.csv')}
    for j,v in enumerate(read(S48/'Parts.csv')):
        k=v['code']
        assert k in active
        h=[r for r in info if r['part']==k]
        assert len(h)==int(v['drill_features']),k
        p=S48/'STEP'/(k+'.step')
        assert sha(p)==check[p.name]
        assets=[('成品模型',p)]
        for d in [S48/'DXF',S48/'STL']:
            for f in sorted(d.glob(k+'*')):
                if f.stem!=k and not f.stem.startswith(k+'-'):continue
                assets.append((pf.get(f.stem,'打印网格'),f))
        pages=(7,)if j==0 else(8,9)if j==1 else(8+j,)
        yield Part(k,active[k],'H','助力选件',v['name'],v['material'],v['process'],PROC_KEY[v['process']],'与 S48 成套试装',int(v['qty']),h,pages,assets)


def selected(mode):
    data=read(PROC/'Variants.csv')
    qty={r['SKU']:int(float(r[mode]))if mode!='Tools'else int(r['托架'])+int(r['量具'])for r in data}
    active={k[5:]:k for k,v in qty.items()if v and k.startswith('MAKE-')}
    for k,v in {'QDP':'OEM-QDP','T13':'SHIM-T13'}.items():
        if qty[v]:active[k]=v
    if mode!='Tools':
        for r in read(SOURCE/'Cut.csv'):active[r['图号']]=r['母料SKU']
    parts=[]if mode=='Tools'else list(base(active))
    if mode=='S48':parts.extend(assist(active))
    parts.extend(tool(active))
    missing=set(active)-{a.code for a in parts}
    assert not missing and len(parts)==len(active),missing
    assert not set(active)&EXCLUDED
    for item in parts:
        assert item.route in JOB
        if item.route not in ('Tube','Rail','Duct'):
            assert item.qty==qty[item.sku],item
    cut=Counter(r['图号']for r in read(SOURCE/'Cut.csv'))if mode!='Tools'else Counter()
    assert {p.code:p.qty for p in parts if p.route in ('Tube','Rail','Duct')}==cut
    return parts


def plan(mode,parts):
    raw=[]
    entries=[]
    first={}
    def add(group,key,j=0,desc=''):
        entries.append([len(entries)+1,group,key,j,desc])
    add('A','入口')
    add('D','通则',2)if mode!='Tools'else add('Q','通则',2)
    for i in range(math.ceil(len(parts)/32)):add('A','目录',i+1)
    if mode!='Tools':
        for j in range(8,12):add('D','型材与两面加工',j)
    for v in parts:
        if v.issue not in raw:
            raw.append(v.issue)
            if v.issue=='Q'and mode!='Tools':add('Q','通则',2)
        first[v.code]=len(entries)+1
        for k in v.pages:add(v.issue,v.code,k,v.title)
    return entries,first


def info(mode,parts,entries,first):
    dest=INDEX/mode
    dest.mkdir(exist_ok=True,parents=True)
    h=[r for p in parts for r in p.drill()]
    f=[r for p in parts for r in p.references()]
    rows=[p.row(first)for p in parts]
    out(dest/'Parts.csv',rows)
    out(dest/'Holes.csv',h)
    out(dest/'Files.csv',f)
    out(dest/'Pages.csv',[dict(zip(('整册页','册号','项目','原页','名称'),r))for r in entries])
    assert len(set(r['路径']for r in f))==len(f)
    return dict(mode=mode,parts=len(parts),pieces=sum(p.qty for p in parts),stock_cuts=sum(p.qty for p in parts if p.route in ('Rail','Tube','Duct')),
          files=len(f),sha256_files=sha(dest/'Files.csv'),holes=len(h),pages=len(entries))


def totest():
    for mode in MODES:
        parts=selected(mode)
        print(info(mode,parts,*plan(mode,parts)))

def opening(q,mode,parts,entries,first,report):
    q.begin('试制任务单   /   01','A350    '+TITLE[mode]+'    /    单件加工册',
        NOTES[mode]+'  图号和数量按本册目录。交付成品和工装前按对应图页实测。','A3   /   尺寸单位 mm   /   原册页码保留，目录页和书签使用本册页码   /   试制件非定型件','Q26.1')
    photo(q,'Bore'if mode=='Tools'else 'Hero' if mode=='S48'else 'Pair',13,38,204,114.75)
    q.text(13,160.6,'装配位置参考。外购件、紧固件、线束和电路板单独备料。',10.,T)
    q.band(224,38,183,'本次图纸范围',mode,B)
    q.tbl(224,50,[82,101],['核对项','一套'],
      [('不同图号',str(len(parts))),('零件含截段',str(report['pieces'])),('其中原材截段',str(report['stock_cuts'])),
       ('孔表记录',str(report['holes'])),('配套单件及附件文件',str(report['files'])),('含目录的总页数',str(len(entries)))],h=12.7,size=10.7,em=(0,))
    q.text(224,149.7,'目录第 3 页起，点图号跳到对应图纸。',10.65,B,'Bold')
    q.text(224,159.,'PDF 阅读器的书签也按件号分组。保留原始毫米坐标。',10.,T)
    note(q,13,167,193,45,'工法与尺寸',
      '本册与 Parts.csv、Holes.csv、Files.csv 配用。用主文件查外形，按图页和孔表确认配合、螺纹、加工余量和表面。部分 DXF 只供通孔定位，不得用其替代实体。',B,ICE)
    note(q,214,167,193,45,'版次和交接',
      '原图的页号、零件简称和配对提示沿用各分册。工位 C6 只取目录数量。S48 中 A11、A21、K11、K12 的配件引用分别转至同号 B 版。上肩不成套不得装入。'
      if mode=='S48'else('测量托座和顶杆只用于台架，已有 JG4 可复用。每套检修架一次只装在台面的一侧，装机试验时整套撤出。'if mode=='Tools'else
      '原图的页号和配对提示沿用各分册。只取 C6 对应数量。本版停靠座的 D03 配钢靶 Q26E。夹具和双吸工具使用各自的 Q26B 和 Q26C。'),V,MINT)
    note(q,13,217,193,45,'来料配合',
       '未经原厂确认的接口请先报差异。来料外径、跳动、贴合、牙深、接头与装配偏差需要实测。不得仿制原厂承压、密封和锁紧零件。',R,PINK)
    note(q,214,217,193,45,'图纸边界',
       'Holes.csv 是孔表，特殊槽孔、清根、退刀、成形、选配和定位依图纸或实体。零件号相同的重复投影视图只算一件图。订料以采购单为准。',OCHRE,STRAW)


def catalog(q,mode,ix,parts,first):
    start=(ix-1)*32
    rows=parts[start:start+32]
    q.begin('按件号查图    /    '+str(ix),'目录    '+rows[0].code+'    至    '+rows[-1].code,
        '数量按一套，含应配数和试选垫片上限。页号为合册绝对页。按图号和加工方式拣件。','A350   /   '+mode+'    ·    点击图号跳转。标准型材按截段号锯切，母料只计一次。','Q26.1')
    data=[]
    for p in rows:
        st=first[p.code]
        pg=str(st)if len(p.pages)==1 else str(st)+'–'+str(st+len(p.pages)-1)
        data.append([p.code,p.qty,p.title,p.material,p.method,len(p.holes),p.sku,GUIDE[p.issue],pg])
    q.tbl(13,38,[36,18,90,54,37,20,64,45,30],['图号','件','零件或型材','材料','工序','孔行','采购号','来源','页码'],data,
          h=6.82,size=9.65,pad=1.75,em=(0,8),align={1,5,8})
    q.text(13,272.8,'D    Drive 原工位分册        /        H    助力专项        /        Q    双工具与低位支承        /        J    量检具顶杆',9.85,T)


def common(q):
    q.begin('接口试制','Q26    加工基准与表面','仅对本册 Q26 和 QDP 零件有效。更严的图页规定或受控配套要求优先。','试制图    /    配对、外购接口和实物公差须确认    /    尺寸 mm','Q26.1')
    a=[
     ('01   单件和坐标','用单件 STEP，坐标与装配模型不同。图中局部视向和标注优先。槽、凸台和倒角以图样及实体共同控制。需调整工艺时保留原始坐标以便复测。'),
     ('02   未注尺寸','机加外形 ±0.10。普通孔位单轴 ±0.05。一般自由通孔 0 至 +0.10，沉孔深 ±0.05。普通棱边去毛刺 0.1 至 0.2，定位边不擅自倒角。'),
     ('03   公制粗牙','内牙 6H，外牙 6g。按螺纹规格加工。图示螺纹底孔深为全径深，不含钻尖。受后壁限制处采用平底刀。有效牙量须按配套螺钉实测。'),
     ('04   配合与涂层','铝件去毛刺。外观颜色按样确认。定位孔、螺纹、精配面和导电面遮蔽或精修。图纸要求为最终尺寸，需计入表面处理。'),
     ('05   增材件','PA12 未注外廓 ±0.30。清粉且冷却稳定后量终值，孔按图复钻，六角位和贴面按实物试配。先出首件。'),
     ('06   量检具与试配','测量基准与支承面分开。销、套、肩和环按标称公差另验，配组刻号。配磨先留余量。装配面有毛刺、翘曲或量具超差时先复核。'),
     ('07   配套接口','外缘止口、单销和检修空间是客户试制要求。需要供方认可图和书面确认。未核对配合前只制作试样和量具，避免成批加工。'),
     ('08   交付','各件以图号独立装袋。注明材料批次、表面状态、配组号、受控图号、尺寸实测记录及与模型的任何差异。配试工装单列。')]
    for i,(k,v)in enumerate(a):
        note(q,13.+201.*(i%2),38.+56.7*(i//2),193.,52.,k,v,B if i<6 else R,ICE if i<6 else PINK,sz=10.8)


def pinpage(q):
    q.begin('量检具    /    JG4','JG4    平端顶杆','POM-C 车削一件，复用优先。只用于散件桥和量环测量，在台架上轻托单颗螺钉。','配套 Q26V 和 Q26J   /   顶端取 Z = 0   /   mm   /   非机上部件','Q26.1')
    from .projection import model
    v=model(J4)['views']['F']
    x,y,s=111.,61.,4.
    q.line(x,y-8,x,y+s*41+10,T,.18,(3,1))
    for path in v['s']:q.lines([(x+u*s,y-w*s) for u,w in path],BK,.31)
    q.line(x-28.,y+41*s,54.,y+41*s,T,.2)
    q.line(x-12.8,y,54.,y,T,.2)
    q.line(59.,y,59.,y+41*s,T,.3)
    for i in (y,y+41*s):
        q.line(57.5,i+1.5,60.5,i-1.5,T,.34)
    q.text(53.,y+20.5*s,'41',12,T,'Mono','R')
    q.line(x+12.8,y+29,x+25.,y+19.,B,.3)
    q.line(x+25.,y+19.,x+49,y+19.,B,.3)
    q.text(x+25.,y+16.,'Ø6.40',12.,B,'Bold')
    q.line(x+28.,y+104.,x+39.,y+94.,B,.3)
    q.line(x+39.,y+94.,x+63.,y+94.,B,.3)
    q.text(x+39.,y+91.,'Ø14',12.,B,'Bold')
    q.text(111,249,'主视    4 : 1    /    按单件 STEP 投影',10.8,T,'Bold','C')
    q.tbl(198,38,[57,152],['部位','成品要求'],[
        ['顶端','Ø6.40 ±0.05，长 17 ±0.10'],
        ['手柄','Ø14，长 24，外缘 R0.5'],
        ['总长','41 ±0.10'],
        ['端面','平齐，无凸起。去毛刺，不得划伤螺钉头。'],
        ['未注','±0.10。以实体及图样共同控制。']],h=15.,size=11.2,em=(0,))
    note(q,198,136,209,59,'托住外圈即可',
        '将顶端从开口托座下方轻托一颗螺钉。平端支承螺钉头部外圈，不能嵌入内六角。观察肩面和测量环是否同时贴紧，逐颗取数。禁止敲击、使用机械增力或带压操作。',V,MINT)
    note(q,198,202,209,60,'配套文件',
         '单件源为 mechanical/Interface/Dock/STEP/JG4.step。测量环、托座与摆放参考分别见 Q26J、Q26V 和整机装配图册第 24 页。',B,ICE)


def basepages(mode,entries,first,parts,report):
    local=CACHE/(mode+'-pages.pdf')
    q=Sheet(local,'A350   /   '+mode+' 试制册','Q26')
    ix={}
    for num0,book,key,orig,desc in entries:
        if book=='A':
            if key=='入口':opening(q,mode,parts,entries,first,report)
            else:catalog(q,mode,orig,parts,first)
        elif book=='Q'and key=='通则':common(q)
        elif book=='J':pinpage(q)
        else:continue
        ix[num0]=q.num
    q.save()
    return local,ix


def cut(source,rect):
    source.add_redact_annot(fitz.Rect(*(i*U for i in rect)),fill=(1.,1.,1.))
    source.apply_redactions(images=0,graphics=0,text=0)


def fix_doc(d,mode):
    # D03 itself is retained. Only the superseded adhesive note changes.
    p=d[62]
    assert len(p.search_for('完工后再定'))==1
    cut(p,(12.8,244.45,138.,247.95))
    p.insert_text((13.*U,247.7*U),'安装前试穿开关和两只薄螺母。改配 Q26E 钢靶，间隙须复测。',fontname='china-s',fontsize=10.2,color=(.47,.09,.13))
    assert 'D05'not in p.get_text()
    # Keep source numbers for existing manual cross references.
    # The active index and absolute-page strip are added separately.


def bind(mode,entries,first,parts,report,outpath):
    local,ix=basepages(mode,entries,first,parts,report)
    with fitz.open()as doc:
        books={k:fitz.open(v)for k,v in BOOKS.items()if any(r[1]==k for r in entries)}
        books['A']=fitz.open(local)
        toc=[]
        refs=[]
        if 'D'in books:fix_doc(books['D'],mode)
        # The graft map caches the size of each source xref.
        # Complete every source edit before inserting its first page.
        for seq,source,_,origin,_ in entries:
            if source in ('Q','H')and seq not in ix:
                cut(books[source][origin-1],(12.9,267.85,407.1,277.4))
        for n0,b,key,j,name in entries:
            if n0 in ix:k='A';pg=ix[n0]
            else:k=b;pg=j
            doc.insert_pdf(books[k],from_page=pg-1,to_page=pg-1,links=False,annots=False,final=0)
            if key=='目录':
                toc.append([1,'目录  '+str(j),n0])
                for i,item in enumerate(parts[(j-1)*32:j*32]):
                    refs.append((n0,13.,38.+6.82*(i+1),394.,6.82,first[item.code]))
            elif key not in first or first[key]==n0:
                toc.append([1,key+'  '+(name or (GUIDE.get(b,'')+' '+str(j)if j else 'A350 '+mode)),n0])
        for book in books.values():book.close()
        for i,(n0,b,key,j,name)in enumerate(entries):
            page=doc[i]
            assert abs(page.rect.width-420*U)<1. and abs(page.rect.height-297*U)<1.
            if b in ('Q','H')and n0 not in ix:
                page.insert_text((13.*U,273.3*U),'Q26.1   /   '+mode+'   /   '+key+
                   '     |     '+('S48'if b=='H'else 'Q26')+'     p. '+str(j),fontsize=9.25,fontname='hebo',color=(.12,.28,.41))
            if key in first:
                target=3+next(ii//32 for ii,p in enumerate(parts)if p.code==key)
            else:target=3 if n0==1 or key!='目录'else 1
            page.insert_text((13.*U,293.65*U),'Q26.1   /   '+mode+'     |     INDEX   p. '+str(target)+'     |     '+f'{n0:03d} / {len(entries):03d}',
              fontsize=8.9,fontname='hebo',color=(.55,.09,.13))
            refs.append((n0,12.,289.5,117.,5.35,target))
        for n0,x,y,w,h,p in refs:
            doc[n0-1].insert_link(dict(kind=fitz.LINK_GOTO,**{'from':fitz.Rect(x*U,y*U,(x+w)*U,(y+h)*U)},page=p-1,to=fitz.Point(0.,0.)))
        doc.set_toc(toc)
        doc.set_metadata(dict(title='A350  Q26.1   /   '+mode+'  单件试制图册'))
        doc.save(outpath,deflate=True,garbage=4,no_new_id=True)
    with fitz.open(outpath)as doc:
        assert len(doc)==report['pages']
        links=[(p.number+1,x['page']+1)for p in doc for x in p.get_links()]
        assert Counter(links)==Counter((r[0],r[-1])for r in refs)
        for item in parts:
            text=doc[first[item.code]-1].get_text()
            assert item.code in text,(item.code,first[item.code])
            if item.code=='D03':assert 'D05'not in text and 'Q26E'in text
    assert audit(outpath)==len(entries)
    report.update(pdf_sha256=sha(outpath),links=len(refs))

def package(mode,report,outpath):
    name=title(mode)
    dest=INDEX/mode
    entries={k.name:k for k in dest.glob('*.csv')}
    if mode!='Tools':entries['Cut.csv']=SOURCE/'Cut.csv'
    entries[outpath.name]=outpath
    files=read(dest/'Files.csv')
    for r in files:
        path=r['路径']
        assert path not in entries
        entries[path]=ROOT/path
    header='A350   /   Q26.1   /   '+mode+'    '+TITLE[mode]
    message=header+'\n\n'+NOTES[mode]+'\n\n先打开 '+outpath.name+'。目录从第 3 页开始，点击图号查看零件页。各页底部红色 INDEX 返回所在目录。\n'
    message+='配套零件 '+str(report['parts'])+' 个图号，含截段共 '+str(report['pieces'])+' 件，上限计片。Parts.csv 为一套数量。Holes.csv 含钻孔特征，特殊槽口和配合公差见图纸。Files.csv 列出单件和附件的相对路径与校验值。\n'
    if mode!='Tools':message+='母料锯切按 Cut.csv，40 段已计入总数。原图里其他版次的数量不适用。T13 按实测选片。D03 现配 Q26E 钢靶。\n'
    message+='原图右上角保留来源页号。台面不按纸样直接钻孔。先试配和确认材料、接口、牙深及表面处理。与受控图不符时暂停对应工序，按图号处理差异。\n'
    report['contents']=len(entries)+3
    cache=dest/'Summary.json'
    cache.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    entries[cache.name]=cache
    b=message.encode('utf-8-sig')
    manifest=''.join(sha(f)+'  '+p+'\n' for p,f in sorted(entries.items()))+hashlib.sha256(b).hexdigest()+'  00-Start.txt\n'
    zpath=RELEASE/(name+'.zip')
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        z.writestr('00-Start.txt',b)
        for k,f in sorted(entries.items()):z.write(f,k)
        z.writestr('SHA256.txt',manifest)
    with zipfile.ZipFile(zpath)as z:
        assert len(z.namelist())==len(entries)+2==report['contents']
        for line in z.read('SHA256.txt').decode().splitlines():
            sig,key=line.split('  ',1)
            assert hashlib.sha256(z.read(key)).hexdigest()==sig,key
        assert not any(Path(k).stem in EXCLUDED for k in z.namelist())
        assert all(r['主文件']in z.namelist()for r in read(dest/'Parts.csv'))
    print(mode,len(files),report['pages'],report['links'],zpath.stat().st_size,flush=True)


def run(mode):
    for folder in (CACHE,RELEASE):folder.mkdir(exist_ok=True,parents=True)
    parts=selected(mode)
    entries,first=plan(mode,parts)
    report=info(mode,parts,entries,first)
    outpath=INDEX/mode/(title(mode)+'.pdf')
    print('book',mode,report['pages'],flush=True)
    bind(mode,entries,first,parts,report,outpath)
    package(mode,report,outpath)


if __name__=='__main__':
    import sys
    for which in sys.argv[1:]or ['Tools','Drive','S48']:
        assert which in MODES
        run(which)
