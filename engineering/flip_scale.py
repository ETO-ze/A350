"""One-to-one A4 overlay masters. Whole page is already in the operator's view."""
from math import dist

from .paper import Sheet,U,BK,T,WT,LG,PB,V,G,R,L,B,GR,WR,fmt,audit
from .flip_cam import F,LABELS,HOLES,CORNERS,project,data,read,sha
from .flip_frame import rings,path2,FLAT,CUT

SCALE = F/'A350-Flip99-Scale.pdf'
GOLD = 'EACB80'
PINK = 'D26B74'
MINT = '75BBB3'
INK = '183444'
HINT = '758994'
SHAPE = (210.,297.)
SCENES = [(None,'Top')]+[(k,s) for k in LABELS for s in ('Top','Bottom')]
SAMPLES = {
    ('S2','Top'): ('C65.1','J7.5','J6.1','U10.1'),
    ('S2','Bottom'): ('J6.13','J31.1','J14.1','R73.1'),
    ('FIO','Top'): ('J1.1','J16.1','Q1.1','U1.1'),
    ('FIO','Bottom'): ('J8.1','J9.1','Q1.1','U1.1')}


def cross(q,x,y,d=2.4,co=B):
    q.line(x-d,y,x+d,y,co,.095)
    q.line(x,y-d,x,y+d,co,.095)


def dial(q):
    q.line(55,196,155,196,INK,.18)
    q.line(17,62,17,162,INK,.18)
    for i in range(101):
        l=3.5 if i%10==0 else 2.4 if i%5==0 else 1.
        q.line(55+i,196,55+i,196-l,INK,.15 if i%5==0 else .09)
        q.line(17,162-i,17+l,162-i,INK,.15 if i%5==0 else .09)
        if i%10==0:
            q.text(55+i,200.4,i,8,INK,'Mono','C')
            q.text(15,163-i,i,8,INK,'Mono','R')
    q.text(52,195,'X',10,B,'Mono','R')
    q.text(17,58,'Y',10,B,'Mono','C')
    q.text(24,201,'1 / 1',10,R,'Mono')
    q.text(195,195.3,'100 mm',10,R,'Mono','R')
    q.text(195,200.2,'横竖各量一次',8.6,T,'Cn','R')


def start(q,key,side):
    if q.num:
        q.c.showPage()
    q.num+=1
    front=side=='Top'
    title=(('S2' if key=='S2' else 'FIO1')+('   /   正面孔位' if front else '   /   背面孔位')) if key else 'F99-01   /   框板与脚垫'
    q.pages.append(title)
    tag=f'scale{q.num}'
    q.c.bookmarkPage(tag)
    q.c.addOutlineEntry(title,tag)
    q.rect(13,11,29,13,R)
    q.text(27.5,20.2,'A350',19,WT,'Mono','C')
    q.text(47,20.4,title,16,BK,'Bold')
    q.text(197,15.7,'FS   /   P1',10,R,'Mono','R')
    q.text(197,23,f'A4     /     1 : 1     /     0{q.num}',10.5,BK,'Mono','R')
    tip='底框和顶框各一件。朝外的一面贴脚垫，四角形状一致。' if not key else (
        '从元件侧看。以左下角为原点，北边在上。' if front else '从背面看。北边在上，横向坐标已经翻转。请勿再镜像。')
    q.text(13,32,tip,10,T)
    q.text(197,32,'单位 mm    /    原始大小',9,B,'Bold','R')
    q.line(13,36,197,36,INK,.3)
    dial(q)
    q.line(13,276.7,197,276.7,INK,.3)
    q.text(13,282.5,'A350   /   Flip99',10,INK,'Mono')
    q.text(197,282.4,'关闭适应纸张和镜像。尺长偏差或两轴不一致时，停用套对。',9,R,'Bold','R')
    q.text(197,287,'仅供断电比对。加工用原始 CAD 或 Gerber，量测用量具。',8.5,T,'Cn','R')


def profile(q,xy,outer=INK,bg=LG,inside=WT,sw=.16):
    for cut in (False,True):
        q.lines([xy(x+FLAT,y+FLAT) for x,y in path2(rings(cut))],outer,sw,True,inside if cut else bg)


def frame(q):
    start(q,None,'Top')
    xy=lambda x,y:(36+x,182-y)
    profile(q,xy)
    rows=read(CUT/'Stations.csv')
    cells=[]
    for i,r in enumerate(rows):
        a,b,c,d=[float(r[k])for k in ('孔心X','孔心Y','外面脚垫X','外面脚垫Y')]
        x,y=xy(a,b)
        q.circle(x,y,1.8,WT,R,.16)
        cross(q,x,y,2.6,R)
        u,v=xy(c,d)
        q.circle(u,v,5.6,'',V,.135)
        cross(q,u,v,2.8,V)
        q.text(x+(7 if a<69 else -7),y+1.1,CORNERS[i],9,R,'Mono','C')
        cells.append((r['角位'],fmt(a),fmt(b),'Ø3.6',fmt(c),fmt(d),'Ø11.2'))
    q.text(105,91,'F99-01',20,INK,'Mono','C')
    q.text(105,101,'138 × 138 × 3     /     2 件',12,T,'Bold','C')
    q.line(83,107,127,107,GR)
    q.text(105,115,'红圈为螺钉通孔',10.5,R,'Bold','C')
    q.text(105,122,'青圈为外侧脚垫，保留实心底面',10.5,V,'Bold','C')
    q.text(105,133,'按外缘对齐，先核孔距 91.8，再定位脚垫。',9,T,'Cn','C')
    q.text(105,139,'只供比对，印字和十字线均为辅助。',9,T,'Cn','C')
    q.band(13,207,184,'框板左下角为原点','朝外面看   /   同一图用两次',V)
    q.tbl(13,217,[18,26,26,28,28,28,30],['角位','孔 X','孔 Y','通孔','脚垫 X','脚垫 Y','外形'],cells,
          h=9.35,size=10.3,font='Mono',em=(0,))
    q.text(13,271,'青圈处不打孔。切削与去毛刺完成后再贴脚垫，留出接触面。',9.4,V,'Bold')


def shape(q,poly,xy,bg,co='',sw=.06):
    """Replace dense rounded aperture curves by chords within 0.001 mm at part scale."""
    p=poly.simplify(.00095)
    assert p.geom_type=='Polygon' and not p.interiors
    q.lines([xy(x,y) for x,y in p.exterior.coords[:-1]],co,sw,True,bg)


def legend(q,key,side):
    items=[(PINK,'1 脚'),(GOLD,'贴片'),(MINT,'通孔焊盘'),(HINT,'过孔'),(R,'固定孔中心')]
    if key=='S2' and side=='Top':
        items.append((B,'独立焊盘'))
    for i,(c,n) in enumerate(items):
        x = 45+i*23
        if c==R:
            cross(q,x+2,50.7,1.5,R)
        else:
            q.rect(x,49.25,3.5,2.9,c)
        q.text(x+4.7,51.75,n,8.3,INK,'Bold')


def board(q,key,side):
    start(q,key,side)
    d=data(key)
    legend(q,key,side)
    front=side=='Top'
    def xy(x,y):
        u,v=project((x,y),side)
        return 55.5+u,162.5-v
    q.rect(55.5,63.5,99,99,LG,INK,.16)
    roles={p.site:p for p in [*d.pads.values(),*d.misc] if p.window(side) is not None}
    assert len(roles)+len(d.npth)==len(d.masks[side])
    for pos,mask in d.masks[side].items():
        p=roles.get(pos)
        color=GR if not p else B if not p.ref else PINK if p.pin=='1' else MINT if p.drill else GOLD
        shape(q,mask,xy,PB,HINT,.055)
        if p:
            shape(q,d.copper[side][pos].intersection(mask),xy,color)
            if p.drill:
                shape(q,p.bore(),xy,WT,INK,.07)
    for pos,dia in d.vias.items():
        q.circle(*xy(*pos),dia/2,HINT)
    for pos,dia in d.npth.items():
        x,y=xy(*pos)
        q.circle(x,y,dia/2,WT,INK,.10)
        if pos in HOLES:
            cross(q,x,y,2.1,R)
            q.text(52.5 if x<100 else 157.5,y+1,CORNERS[HOLES.index(pos)],8,R,'Mono','R' if x<100 else 'L')
    q.text(105,60,'N    /    北',9,B,'Bold','C')
    q.text(105,169,'99 × 99     /     4 × Ø3.2     /     91.8 × 91.8',10,INK,'Bold','C')
    q.text(105,176,f'本面阻焊开口 {len(d.masks[side])}      通孔焊盘 {len(d.holes)}      过孔 {len(d.vias)}      非金属孔 {len(d.npth)}',
           9,T,'Cn','C')
    q.text(105,182,'灰边表示阻焊开口，彩色区域表示开窗内的焊盘。无走线、覆铜和丝印。',8.9,T,'Cn','C')
    cells=[]
    for name in SAMPLES[key,side]:
        p=d.pads[name]
        assert p.site in roles
        x,y=project(p.site,side)
        cells.append((name,p.net,fmt(x),fmt(y),'长槽' if p.slot else '通孔' if p.drill else '贴片',''))
    q.band(13,207,184,('正面' if front else '背面')+'视图的左下角为坐标原点','X 向右   /   Y 向上',V)
    q.tbl(13,217,[32,38,32,32,30,20],['核对脚','网络','X','Y','形状','核'],cells,h=9.35,
          em=(0,),font='Mono',box=True,size=10.2)
    q.text(13,271,{
        ('S2','Top'):'先核西南 C65 和东北 J7 的近角焊盘。两处宜用单框。',
        ('S2','Bottom'):'J6 的四个屏蔽脚均接 GND，槽宽 0.6。下排总长 1.7，上排 1.4。',
        ('FIO','Top'):'北侧从左至右依次为 J1 至 J8。Q1 印字按正面图朝向南侧。',
        ('FIO','Bottom'):'北侧从左至右依次为 J8 至 J1。下方 Q1 在右边，1 脚也在右边。'}[key,side],9.35,V,'Bold')


def build():
    q=Sheet(SCALE,'Flip99   /   实尺寸核对','FS',SHAPE)
    frame(q)
    for key,side in SCENES[1:]:
        board(q,key,side)
    q.save()
    assert audit(q.path,SHAPE)==len(SCENES)


if __name__=='__main__':
    build()
