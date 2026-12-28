"""Read-only C6 bag, station, access and workpiece finder. No camera or network."""
from pathlib import Path
from collections import Counter,defaultdict
import csv
from .spec import ROOT
STORE=ROOT/'assembly'/'Drive'/'Screws'
SCOPE='Drive C6 / DR1 单机名义数据，静态探柱不包含手柄和动态退让。核对来料、有效牙深与工艺，未给扭矩。'
REV='A350/C6/DR1'
def require(ok,msg):
    if not ok:raise ValueError('C6 | '+msg)
def read(file):
    with (STORE/(file+'.csv')).open(encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f))
def unique(file,key,size):
    a=read(file);d={r[key]:r for r in a}
    require(len(a)==len(d)==size,file+' 行数或主键不符')
    return d
def val(r,*keys):return {a:r[a]for a in keys}
def split(x):return x.split(' / ')if x else []
def code(b):
    return '/'.join([REV,b['袋号'],b['SKU'],'Q'+b['数量']])
def verify(catalog,text):
    key=text.split('/')
    require(len(key)==6 and key[3]in catalog and text==code(catalog[key[3]]),'标签的配置、版次、袋号、料号或数量不符')
    return key[3]

def image(path):
    """Decode one locally supplied, cropped label. Never execute or follow its text."""
    import cv2 as cv,numpy as np
    from PIL import Image
    require(path.is_file()and 0<path.stat().st_size<=16*1024*1024,'请提供小于 16 MiB 的单标签图片')
    raw=path.read_bytes()
    from io import BytesIO
    try:
        with Image.open(BytesIO(raw),formats=['PNG','JPEG','WEBP','BMP'])as im:
            require(64<=min(im.size)and max(im.size)<=6000 and im.width*im.height<=15000000,'标签图太小或太大')
            require(getattr(im,'n_frames',1)==1,'一次只扫描一个静态标签')
            gray=np.asarray(im.convert('L'))
        scan=cv.QRCodeDetector()
        ok,text,points,_=scan.detectAndDecodeMulti(gray)
        require(points is None or len(points)<=1,'请裁出一个清晰的二维码')
        if ok:
            require(len(text)==1 and points is not None and len(points)==1,'请裁出一个清晰的二维码')
            label=text[0]
        else:
            label,points,_=scan.detectAndDecode(gray)
    except (cv.error,UnicodeError,OSError,Image.DecompressionBombError)as e:
        raise ValueError('无法读出标签，请提供一张清晰的单标签 PNG 或 JPEG')from e
    require(bool(label) and label.startswith(REV+'/'),'未读到 C6 / DR1 标签')
    return label
class Index:
    def __init__(self):
        self.b=unique('Bags','袋号',111)
        self.p=unique('Places','位号',519)
        self.stock=unique('Picking','SKU',51)
        self.block=unique('Blockers','位号',231)
        self.guide=unique('HGuide','位号',24)
        self.hints=unique('Sequence','袋号',61)
        self.steps={r['STEP']:r for r in self.p.values()}
        self.refs={k.upper():k for k in self.p}
        self.find=defaultdict(set);self.obstruct=defaultdict(set)
        self.bom=defaultdict(Counter)
        self.pack=defaultdict(Counter)
        self.sizes=defaultdict(set);self.notes=defaultdict(list)
        require(len(self.refs)==len(self.steps)==519,'重复位号或模型实例')
        for r in read('Context'):
            self.include(r['袋号'],r['实例'],r['对应件'],r['STEP'])
        for n,b in self.b.items():
            require(b['二维码']==code(b) and int(b['图页'])==8+int(n[1:]),'袋签与页码不符 '+n)
            self.include(n,b['工位'],*b['图号'].split())
            self.sizes[b['规格']].add(b['SKU'])
        for r in self.p.values():
            n=r['袋号'];b=self.b[n]
            require(b['SKU']==r['SKU']and b['图页']==r['图页']and b['规格']==r['规格']and
                    b['螺钉位号'].split()[int(r['项'])-1]==r['位号'],'图册与位号不符 '+r['位号'])
            self.include(n,*(r[k]for k in ('入口实例','入口件','接收实例','接收件')))
            for sku in [r['SKU'],*r['配件'].split()]:
                self.pack[n][sku]+=1
                self.bom[sku][n]+=1
            seen=self.access(r)
            for t in {x for v in seen.values()for x in v}:
                for x in (t,t[3:],t[3:].split('_')[0]):self.obstruct[x.upper()].add(r['位号'])
        for row in read('Surface'):
            self.notes[row['step']].append(val(row,'probe','part','distance_mm','overlap_lower_bound_mm3','处置'))
        require(set(self.bom)==set(self.stock),'领料表不匹配')
        for k,s in self.stock.items():
            require(self.bom[k]=={i.split('×')[0]:int(i.split('×')[1])for i in s['袋号与数量'].split()}and
                    sum(self.bom[k].values())==int(s['C6数量']),'数量不匹配 '+k)
        require(sum(sum(c.values())for c in self.pack.values())==647,'合计不符')
    def include(self,n,*keys):
        require(n in self.b,'未找到本版袋号')
        for k in keys:
            if k:self.find[k.upper()].add(n)
    def access(self,r):
        k=r['位号'];v=self.block.get(k,{})
        out={'杆75':v.get('杆75挡件','').split(),'抽钉':v.get('抽钉挡件','').split()}
        if k in self.guide:out['外径9.2深118']=split(self.guide[k]['挡件STEP'])
        return out
    def line(self,r):
        k=r['位号']
        out=val(r,'项','位号','入口实例','入口件','接收实例','接收件','孔号','夹持_mm','名义旋入或螺母高_mm','名义露端_mm',
                '图孔深_mm','位置依据','条件','原表','注记','STEP')
        out['帽下XYZ_mm']=[float(r['帽下'+a])for a in 'XYZ']
        out['工具向']=[float(r['工具向'+a])for a in 'XYZ']
        out['每颗配件']=dict(Counter(r['配件'].split()))
        out['挡件']=self.access(r)
        if k in self.block:out['分类']=self.block[k]['分类']
        if r['STEP']in self.notes:out['曲面复核']=self.notes[r['STEP']]
        return out
    def short(self,n):
        b=self.b[n]
        return {**val(b,'袋号','图页','工位','作业','SKU','规格','条件'),'整袋螺钉数':int(b['数量']),'整袋物料':dict(self.pack[n])}
    def bag(self,n,ref=None):
        b=self.b[n];extra=self.hints.get(n,{})
        return {**self.short(n),**val(b,'标签页','区域','图号','工具','二维码','装配提示'),
           '顺序提示':extra.get('先后与实配',''),'匹配位号数':1 if ref else int(b['数量']),
           '图册':'assembly/Drive/Screws/A350-Drive-Screws.pdf#page='+b['图页'],
           '位置':[self.line(self.p[u]) for u in ([ref]if ref else b['螺钉位号'].split())]}
    def sku(self,k):
        t=self.stock[k]
        return {'SKU':k,'采购规格':t['采购规格'],'总件数':int(t['C6数量']),
                '去向':[{'袋号':n,'图页':self.b[n]['图页'],'作业':self.b[n]['作业'],'数量':v,'条件':self.b[n]['条件']}for n,v in sorted(self.bom[k].items())]}
    def query(self,value=None,where=None,blocker=None):
        if where is not None:
            bins=sorted(self.find.get(where.strip().upper(),()))
            require(bins,'未在本册找到该图号、实例或工位')
            obj={'关联图或工位':where,'分袋':[self.short(k)for k in bins]}
        elif blocker is not None:
            refs=self.obstruct.get(blocker.strip().upper(),())
            require(refs,'未在当前姿态下找到这个遮挡件')
            data=[self.p[k]for k in refs]
            obj={'遮挡件':blocker,'相关位置':[dict(袋号=r['袋号'],图页=r['图页'],位号=r['位号'],
                   处理=self.hints[r['袋号']]['先后与实配'])for r in sorted(data,key=lambda u:(u['袋号'],int(u['项'])))]}
        elif value is None:
            obj={'袋数':len(self.b),'孔位':len(self.p),'料号':len(self.stock),'总件数':sum(int(a['C6数量'])for a in self.stock.values()),
                 '待快换认可图袋数':sum(b['条件']=='待快换认可图'for b in self.b.values()),'杆或抽钉受挡':len(self.block),
                 '用法':['S046','Y12-M3-1','CP01-7','M5x16','ISO-SH4-20','--where K16Y','--blocks AHLOCK','--image label.png']}
        else:
            key=value.strip().upper()
            size=key.replace('X','×').replace('*','×')
            if '/'in key:
                n=verify(self.b,value)
                obj={**self.bag(n),'标签与本版一致':True}
            elif key in self.b:obj=self.bag(key)
            elif key in self.refs:
                ref=self.refs[key]
                obj=self.bag(self.p[ref]['袋号'],ref)
            elif key in self.stock:obj=self.sku(key)
            elif size in self.sizes:
                parts=sorted(self.sizes[size])
                obj={'规格':size,'合计':sum(int(self.stock[k]['C6数量'])for k in parts),'分料号':[self.sku(k)for k in parts]}
                if len(parts)>1:obj['提醒']='同尺寸有不同料号，按装配位置与要求的等级分别领用，不可仅按尺寸合并。'
            else:raise ValueError('未知的 C6 袋号、位号、规格或料号。按图号找位置请用 --where。')
        return {'适用':SCOPE,**obj}

def command(cmd):
    sub=cmd.add_parser('screw',help='离线查 Drive C6 袋签、螺钉、孔位和工具遮挡')
    sub.add_argument('key',nargs='?',help='如 S046、CP01-7、ISO-SH4-20、M5x16 或完整的 A350/C6/DR1 标签')
    opts=sub.add_mutually_exclusive_group()
    opts.add_argument('--where',help='按图号、装配实例或工位查袋号')
    opts.add_argument('--blocks',help='按挡件实例或线号反查受影响的螺钉')
    opts.add_argument('--image',type=Path,help='读一张裁好的二维码图片，不访问摄像头')
def run(a):
    require(sum(x is not None for x in (a.key,a.where,a.blocks,a.image))<=1,'每次只指定一种查找条件')
    val=image(a.image)if a.image is not None else a.key
    return Index().query(val,a.where,a.blocks)
