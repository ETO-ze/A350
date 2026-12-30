"""Bench-only trial of part B02. No controller or power connection."""
from .paper import Sheet,U,R,LG,WT,BK,GR,B,V,T,L,WR
from .q26_cutbook import BLUE,PINK,MINT,SHEET
from .q26_cutcheck import ROOT,INDEX,STOCK,load,check
from a350 import post26 as post
import fitz,hashlib,csv,zipfile,io,json,itertools
from pathlib import Path
from tempfile import TemporaryDirectory

OUT=INDEX/'B02'
RELEASE=ROOT/'build/release/Q26/First'
SOURCE=ROOT/'mechanical/STEP/B02.step'
DRAW=OUT/'A350-Q26-B02.pdf'
CODE=ROOT/'a350/post26.py'
COL='9C6922'

def csvbytes(header,rows):
    s=io.StringIO()
    w=csv.writer(s,lineterminator='\n')
    w.writerow(header);w.writerows(rows)
    return s.getvalue().encode('utf-8-sig')

def digest(x):return hashlib.sha256(x).hexdigest()
def exchange():
    modes=('Drive','S48')
    tagged=[]
    for mode,pg,prefix in zip(modes,('33','30'),'DS'):
        rec=next(r for r in load(INDEX/mode/'Parts.csv')if r['图号']=='B02')
        check(rec['起页']==rec['末页']==pg and rec['数量']=='4'and rec['材料']=='6061-T6','inv')
        check(rec['SHA256']==digest(SOURCE.read_bytes()),'cad')
        holes=[r for r in load(INDEX/mode/'Holes.csv')if r['图号']=='B02']
        check(len(holes)==2 and [r['外法向']for r in holes]==['+Z','-Z'],'face')
        for r,z in zip(holes,(70,0)):
            check([float(r[k])for k in ('X_mm','Y_mm','Z_mm','底径_mm','全径深_mm')]==[0,0,z,5,18],r)
            check(r['末道']=='M6'and r['说明']=='有效牙 15','thread')
        tagged.append(holes)
        item=next(r for r in load(STOCK/mode/'Lots.csv')if 'B02' in r['分配'])
        check((item['料号'],item['拟询价_mm'],item['分配'])==(prefix+'L04','Ø20 × 374','B02×4'),'blank')
    check(tagged[0]==tagged[1],'variant')
    (OUT/'Holes.csv').write_bytes(csvbytes(tagged[0][0].keys(),[r.values()for r in tagged[0]]))
    screws=[r for r in load(ROOT/'assembly/Drive/Screws/Places.csv')if r['接收件']=='B02']
    check(len(screws)==8,'places')
    lines=[]
    for i,(x,y) in enumerate(post.STATIONS):
        for k,(bag,code,num,th,into,hole,side,H)in enumerate((
           ('S006','B01',i+5,3.5,12.5,2,'-Z',10),('S010','B03',i+1,5.5,10.5,1,'+Z',12))):
            seat=f'{code}.{num:02d}'
            item=next(r for r in screws if r['位号']==seat)
            check([item[z]for z in ('接收实例','袋号','规格','孔号')]==[f'B02-{i+1}',bag,'M6×16',str(hole)],seat)
            check([float(item[z])for z in ('帽下X','帽下Y','夹持_mm','名义旋入或螺母高_mm')]==[x,y,th,into],seat)
            for mode in modes:
                p=next(j for j in load(INDEX/mode/'Holes.csv')if j['图号']==code and int(j['孔号'])==num)
                check(p['外法向']==side and [float(p[j])for j in ('X_mm','Y_mm','底径_mm','沉孔径_mm','沉孔深_mm','全径深_mm')]==[x,y,6.6,11.5,6.5,H],seat,mode)
            lines.append([i+1,x,y,seat,bag,hole,th,into,15-into])
    (OUT/'Seats.csv').write_bytes(csvbytes('柱位 X Y 入口 袋号 B02孔号 夹持_mm 旋入_mm 名义牙长余量_mm'.split(),lines))

def begin(q,title,head):
    if q.num:q.c.showPage()
    q.num+=1;q.pages.append(title)
    q.c.setCreator('A350 / Q26.1');q.c.setSubject('Q26.1 / MAKE-B02')
    q.rect(11,9,22,11,R);q.text(22,16.8,'A350',15,WT,'Mono','C')
    q.text(38,17,title,17,BK,'Bold')
    q.text(286,16,'B02   /   '+head,11,R,'Mono','R')
    q.line(11,24,286,24,GR,.34)
    q.line(11,194,286,194,GR,.34)
    q.text(11,201,'Q26.1     /     Drive  ·  S48      /      断能台架首件      /      尺寸单位 mm      /      两种配置共用同一图号',9,T)
    q.text(286,201,f'B02    /    0{q.num}   –   06',10,R,'Mono','R')

def span(q,x,X,y,edge,n):
    q.line(x,edge,x,y-2,B,.18);q.line(X,edge,X,y-2,B,.18);q.line(x,y,X,y,B,.23)
    for e,sign in ((x,1),(X,-1)):
        q.lines([(e,y),(e+sign*2.8,y-.63),(e+sign*2.8,y+.63)],B,.12,True,B)
    q.text((x+X)/2,y-1.9,n,10,B,'Bold','C')

def part(q):
    begin(q,'基座支柱   /   先做一根，再配齐四根','FIRST PIECE')
    q.text(11,32,'询价明细',12,BK,'Bold')
    q.tbl(11,36,[31,33,37,24,51,53,46],['图号','铝材','成品外径 × 长','首件','每台总计','工艺','原加工图页'],
      [['MAKE-B02','6061-T6','Ø18 × 70','1 根','4 根，含合格首件','车铣，两头盲螺纹','Drive 33  /  S48 30']],10,10)
    q.text(11,67,'沿轴剖示    /    2∶1',11.5,B,'Bold')
    q.text(171,67,'以尺寸为准，钻尖和牙型省略',9,T,'Cn','R')
    x=21;y=99
    q.rect(x,y,140,36,BLUE,BK,.4)
    for a,t in ((21,1),(161,-1)):
        b=a+36*t
        q.rect(min(a,b),112,36,10,WT)
        q.lines([(a,112),(b,112),(b,122),(a,122)],BK,.4)
        for v in (111,123):q.line(a,v,a+30*t,v,R,.32)
        q.line(a+30*t,111,a+30*t,123,R,.19,(.8,.8))
    q.line(15,117,167,117,T,.2,(3,1))
    span(q,21,161,81,98,'70   ±0.10')
    span(q,21,57,92,111,'18')
    span(q,125,161,92,111,'18')
    q.text(91,109.5,'34',10,BK,'Mono','C')
    q.text(91,128,'两全径孔底间距',9,T,'Cn','C')
    q.text(21,143,'02    −Z    /    Z = 0',10,BK,'Bold')
    q.text(161,143,'01    +Z    /    Z = 70',10,BK,'Bold','R')
    for i,(a,b)in enumerate([
        ('孔 01、02    /    两端相同','从各自端面向内。底径 Ø5，全径深 18，另计钻尖。M6 粗牙，内螺纹 6H，有效牙长按图 15。'),
        ('尺寸和基准','外径 Ø18 ±0.10。孔入口相对外圆中心 X、Y 各为 0 ±0.05。两面沿用同一组零件轴，翻面后记录符号。'),
        ('试制范围','去毛刺，核端面贴合，保护螺纹与配合面。只交付支柱。表面要求与实配条件由双方在投料前落实。')]):
        v=68+i*30
        q.text(183,v,a,11,BK,'Bold');q.para(183,v+6.5,b,103,9.5,5.5,T)
    q.rect(11,160,275,29,LG)
    q.text(15,168,'留料建议    /    与加工厂核夹持',11,V,'Bold')
    q.text(15,176,'每台参考 Ø20 × 374 圆棒。头 10，四段各 72，段后各留 4，尾 60。试件若需单独夹持，可由加工方改用余料。',10,T)
    q.text(15,184,'DL04 或 SL04 只选一条。按 B02.step 与第 5、6 页合用。STEP 为成品底孔，螺纹须按标注加工。',10,T)

def drawing(q):
    begin(q,'四柱配对   /   从上方看底座','SEATING')
    q.text(11,32,'中心距 104 × 104     /     A4 横向，100% 打印可核孔距',10.4,B,'Bold')
    cx,cy=88,106
    q.rect(cx-70,cy-70,140,140,LG,L,.26)
    q.line(cx-68,cy,cx+68,cy,L,.25,(3,1));q.line(cx,cy-68,cx,cy+68,L,.25,(3,1))
    q.text(cx+65,cy-2,'+X',9,T,'Mono','R');q.text(cx+2,cy-63,'+Y',9,T,'Mono')
    for i,(dx,dy)in enumerate(post.STATIONS):
        a=cx+dx;b=cy-dy
        q.circle(a,b,9,MINT,V,.4);q.circle(a,b,5.75,WT,T,.22)
        q.circle(a,b,3.3,'',B,.23)
        q.line(a-12,b,a+12,b,T,.18);q.line(a,b-12,a,b+12,T,.18)
        q.text(a,b+(16 if dy>0 else -14),f'B02-{i+1}',10.5,BK,'Mono','C')
    q.rect(cx-32,cy-8,64,16,WT)
    q.text(cx,cy-1,'B03  孔位示意',10.2,BK,'Bold','C');q.text(cx,cy+5,'上下板外轮廓省略',8.6,T,'Cn','C')
    q.line(18,185,118,185,V,.35)
    for k in range(11):q.line(18+k*10,185,18+k*10,181 if k%5==0 else 183,V,.3)
    q.text(123,186,'100 校尺',9,V,'Bold')
    q.text(169,32,'同一柱位对应上下两颗螺钉',10.6,BK,'Bold')
    q.tbl(169,37,[15,20,20,31,31],['柱位','X','Y','下板','上座'],
          [[str(i+1),str(x),str(y),f'B01.0{i+5}',f'B03.0{i+1}']for i,(x,y)in enumerate(post.STATIONS)],8.5,9.25,align=[0,1,2,3,4])
    q.text(169,90,'每侧各 4 颗 M6 × 16，袋号分开',10.6,BK,'Bold')
    q.tbl(169,95,[23,24,21,22,27],['袋号','柱端','夹持','旋入','余牙长'],
          [['S006','下 02','3.5','12.5','2.5'],['S010','上 01','5.5','10.5','4.5']],8.5,9.25,align=[1,2,3,4])
    q.para(169,130,'按板厚 10 和 12、沉孔深 6.5、支柱有效牙 15 计算。余量未计螺钉公差、倒角和不完整牙，须实测。',116,9.5,5.7,T)
    q.text(169,152,'先在空台试配',11,V,'Bold')
    q.para(169,159,'分别支承板与支柱，比较端面和柱高，轻放后查贴合、晃动与平行。发现悬空先查毛刺、局部高点和板翘曲。禁止用紧固力拉平。实装顺序另查总装。',116,9.5,5.7,T)

def witness(q):
    begin(q,'首件实测记录   /   每根一号，两端分别记录','RECORD')
    q.text(11,33,'日期  _______________        图纸版本  _______________        检验员  ___________________        温度与测量条件  ___________________________________',10,T)
    q.tbl(11,39,[16,42,42,36,34,33,33,39],['行','序号 serial','材料批 lot','量具 gauge','长度 H','直径 d','界限 U','备注'],
          [[str(i+1)]+['']*7 for i in range(4)],8.9,9.4,align=[0])
    q.text(11,92,'01 为 +Z 端，02 为 −Z 端。X、Y 为入口相对外圆中心偏差。Z 是从各自端面起量的全径深。E 是有效牙长。',9.5,BK,'Bold')
    q.tbl(11,98,[16,19,33,33,32,33,44,65],['行','端号','X','Y','Z','E','6H 规检','端面与外观备注'],
           [[str(i+1),f'0{z}']+['']*6 for i in range(4)for z in (1,2)],8.2,9.35,align=[0,1])
    q.text(11,181,'试配位置记录    1  ________________       2  ________________       3  ________________       4  ________________       复核人  _______________________',9.6,T)
    q.text(11,189,'用同一规程确定量测界限 U，记录多处长度和直径读数时保留原始数据。端面平行度、圆度、支承面和贴合情况另附。',9,T)

def cli(q):
    begin(q,'离线配组   /   把读数换成试摆顺序','MATCH')
    q.text(11,34,'只读 CSV，不连接设备',12,V,'Bold')
    q.para(11,42,'解压后在主目录用 Python 运行。先试一根，核材料批、图样、两端螺纹和端面。第二步再填四根，保留每根的追溯编号。',133,9.9,6,T)
    q.rect(11,61,133,43,LG)
    for i,s in enumerate(['python -S post26.py --demo','python -S post26.py --blank trial1.csv --single',
                          'python -S post26.py --measure trial1.csv','python -S post26.py --blank trial4.csv',
                          'python -S post26.py --measure trial4.csv']):
        q.text(15,69+7.5*i,s,10,BK,'Mono')
    q.text(11,116,'录入要点',11,BK,'Bold')
    q.para(11,124,'一行一根。serial 是唯一序号，lot、operator、gauge 对应材料批、检验员、量具。H、d 填轴向长度与外径。按端号填写 X、Y、Z、E 四个读数。两端螺纹各自规检符合时才填 OK。',133,9.6,5.7,T)
    q.para(11,153,'U 填各项共同采用的正数误差界限。含 U 的区间越过本表界限时转人工复核。Z 暂按 18 ±0.10，E 下限按 15 预检。图纸条款和工厂确认优先。',133,9.6,5.7,T)
    q.text(155,34,'四点支承如何比较',12,B,'Bold')
    q.para(155,42,'按第 2 页柱位顺序，四根高度记为 a、b、c、d。在两座面理想且端面平行的假设下，以两条对角线的高度和之差衡量不共面。',131,9.9,6,T)
    q.rect(155,62,131,22,BLUE)
    q.text(159,71,'D = | (a + d) - (b + c) |',12,B,'Mono')
    q.text(159,79,'最小二乘平面上，单点残差的绝对值为 D / 4。',9.5,T)
    q.para(155,94,'程序枚举 24 种摆法，优先降低 D 加上四个 U 后的上界，再比较理想倾角。若只有一根或读数存疑，只列核查情况，不给配组。',131,9.6,5.7,T)
    q.text(155,119,'演示数据    /    请勿填入实测表',11,R,'Bold')
    q.para(155,127,'69.983、69.998、70.024、70.011 四根的原序 D 为 0.028。按建议换位后 D 为 0.002。每根 U 取 0.005 时，上界仍有 0.022。',131,9.6,5.7,T)
    q.para(155,154,'这只是摆位建议。实际装夹有座面误差、端面形状和紧固变形。不得从 D 推断整机精度或允许承重。原始读数与实物编号始终对应。',131,9.6,5.7,T)
    q.text(11,188,'附图第 5、6 页为 A3 原加工图，页角保留原册编号。使用整套工程时，把命令里的 post26.py 换成 -m a350.post26。',9.3,R)

def verify():
    from copy import deepcopy
    rows=post.demo()
    n=0
    for seq in itertools.permutations(rows):
        result=post.evaluate(seq,True)
        b=result['candidate']
        check(b['diagonal_error_mm']==.002 and b['worst_diagonal_mm']==.022 and b['max_fit_residual_mm']==.0005,'matched')
        check(len(result['trial_positions'])==4,'order')
    check(post.evaluate(rows,True)['given_order']['diagonal_error_mm']==.028,'example')
    check('candidate'not in post.evaluate(rows[:1],True),'one')
    def deny(r,example=True):
        try:out=post.evaluate(r,example)
        except ValueError:return 1
        check(out['review']and 'candidate'not in out,'invalid')
        return 1
    for field,bad in [('H','69.904'),('H','70.096'),('d','17.901'),('X1','-.046'),('Y2','.049'),
                      ('Z1','18.10'),('E1','15.004'),('E2','18.0'),('thread1','NO'),('thread2','否'),
                      ('U','0'),('U','-.001'),('H','NaN'),('H','Infinity'),('X2','-Infinity'),('lot',''),
                      ('gauge',' '),('serial','sim2'),('operator','')]:
        c=deepcopy(rows);c[0][field]=bad;n+=deny(c)
    for cut in ([],rows[:2],rows[:3],rows+rows):n+=deny(cut)
    n+=deny(rows,False)
    with TemporaryDirectory(dir=OUT)as tmp:
        a=Path(tmp)/'test.csv'
        post.blank(a,4);check(len(post.read(a))==4,'form')
        try:post.blank(a,1)
        except FileExistsError:n+=1
        else:raise ValueError('write')
    return n

def package():
    RELEASE.mkdir(exist_ok=True,parents=True)
    path=RELEASE/'A350-Q26-B02.zip'
    files={k.name:k.read_bytes()for k in (DRAW,OUT/'README.md',OUT/'Holes.csv',OUT/'Seats.csv',OUT/'Set.csv',OUT/'One.csv',SOURCE,CODE)}
    files['SHA256.txt']=''.join(f'{digest(x)}  {name}\n'for name,x in files.items()).encode()
    with zipfile.ZipFile(path,'w')as z:
        for name,data in files.items():z.writestr(zipfile.ZipInfo(name,(2026,12,30,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path)as z:
        check(z.testzip()is None and all(z.read(k)==x for k,x in files.items()),'zip')
    return path

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    exchange()
    for n,k in [(4,'Set'),(1,'One')]:
        (OUT/(k+'.csv')).write_bytes(csvbytes(post.HEAD,[['']*len(post.HEAD)]*n))
    count=verify()
    with TemporaryDirectory(dir=OUT)as tmp:
        pp=Path(tmp)/'p.pdf'
        q=Sheet(pp,'基座支柱首件 / B02','B02',SHEET)
        for fun in (part,drawing,witness,cli):fun(q)
        q.save()
        check(min(q.sizes)>=8.5,'fonts')
        with fitz.open(pp)as d,fitz.open(INDEX/'Drive/A350-Q26-Drive-Shop.pdf')as src:
            for ix in (1,32):d.insert_pdf(src,from_page=ix,to_page=ix,links=False,annots=False)
            d.set_toc([[1,name,i]for i,name in enumerate(q.pages+['A3 技术条件','A3 B02 单件图'],1)])
            d.save(DRAW,garbage=4,deflate=True,no_new_id=True)
    with fitz.open(DRAW)as d:
        check(len(d)==6 and 'B02'in d[5].get_text() and '6H'in d[4].get_text(),'annex')
        for i,p in enumerate(d):
            check(abs(p.rect.width/U-(297 if i<4 else 420))<.02,'sheet')
        # Read back the four outside diameters from the printed vectors.
        cs=[v['rect']for v in d[1].get_drawings()if abs(v['rect'].width/U-18)<.001 and abs(v['rect'].height/U-18)<.001]
        check(len(cs)==4,'size')
        for dx,dy in post.STATIONS:
            check(any(abs((c.x0+c.x1)/U/2-88-dx)<.001 and abs((c.y0+c.y1)/U/2-106+dy)<.001 for c in cs),'coordinates')
    path=package()
    print('24 orders,',count,'negative, 4 posts, 8 seats,',path.stat().st_size)

if __name__=='__main__':main()
