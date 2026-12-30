"""S48 loose parts: linework from the delivered single-body STEP files.
A3 landscape, points for fonts and millimetres for coordinates. First angle
ambiguity is avoided by marking local screen axes on every projection.
"""
import csv
import json
from functools import lru_cache
from pathlib import Path
import numpy as np
from .paper import Sheet,ROOT,U,fmt,BK,T,L,R,G,B,V,GR,LG,PB,WR,WT,width,audit
from .projection import model

D=ROOT/'mechanical/Assist'
JOB=ROOT/'build/blender/S48'
ORDER='A11B A21B K11B K12B S48-L S48-U S48-P S48-T S48-F S48-V S48-S S48-G'.split()
MINT,BLUSH,ICE,GOLD='E5F5EE','F9EAEC','EAF3F9','91580C'
SECTION=[(1,'总览'),(2,'换料'),(3,'几何'),(4,'力矩'),(5,'询配'),(6,'分层'),(7,'肩座'),(8,'上臂'),
         (10,'护甲'),(12,'支座'),(14,'车件'),(16,'观察窗'),(20,'组装'),(22,'样规'),(24,'检修'),(26,'校核'),
         (28,'刚度'),(30,'实测'),(32,'索引')]


def load(key):
    return json.loads((D/(key+'.json')).read_bytes())


def table(key):
    with (D/(key+'.csv')).open(encoding='utf-8-sig',newline='')as fp:return list(csv.DictReader(fp))


PARTS={v['code']:v for v in table('Parts')}
BOM={v['code']:v for v in table('BOM')}
DRILL={k:[v for v in table('Drill')if v['part']==k]for k in ORDER}


def go(q,x,y,w,h,n):
    q.c.linkRect('',f'page{n}',(x*U,(q.H-y-h)*U,(x+w)*U,(q.H-y)*U),relative=0,thickness=0)


def url(q,x,y,w,h,ref):
    q.c.linkURL(ref,(x*U,(q.H-y-h)*U,(x+w)*U,(q.H-y)*U),relative=0,thickness=0)


def page(q,i,key,title,small):
    q.begin(key,title,small,'单位 mm    /    首件试配    /    量规与实物分开    /    断能并独立承托    /    不作带载或防护认可','S48.1')
    assert q.num==i,(q.num,i)
    section=max(n for n,k in SECTION if n<=i)
    span=395/len(SECTION)
    for j,(n,k)in enumerate(SECTION):
        on=n==section
        x=13+span*j
        q.rect(x,268,span-1,8,BK if on else LG)
        q.text(x+(span-1)/2,273.6,k,9.5,WT if on else B,'Bold','C',span-2.5)
        go(q,x,268,span-1,8,n)


def tick(q,x,y,r=1.55,co=B):
    q.line(x-r,y,x+r,y,co,.16)
    q.line(x,y-r,x,y+r,co,.16)


def arrow(q,x,y,r,s,c=B,len_=2.):
    t=np.hypot(r,s)
    dx,dy=r/t*len_,s/t*len_
    q.lines([(x,y),(x-dx-dy*.23,y-dy+dx*.23),(x-dx+dy*.23,y-dy-dx*.23)],'',.1,True,c)


def dim(q,x,y,X,Y,s,col=B,sz=9.8):
    assert abs(x-X)<.0001 or abs(y-Y)<.0001
    a,b=sorted([x,X])
    c,d=sorted([y,Y])
    vert=a==b
    R1,R2=(0.,1.)if vert else(1.,0.)
    w=b-a+d-c
    q.line(a,c,b,d,col,.18)
    for h,k,u in ((a,c,-1.),(b,d,1.)):
        q.line(h-R2*1.3,k-R1*1.3,h+R2*1.3,k+R1*1.3,col,.18)
        arrow(q,h,k,R1*u,R2*u,col,min(w/4,2.55))
    if vert:q.text(a-1.6,(c+d)/2,s,sz,col,'Bold','C',max(14.,w-1),90.)
    else:q.text((a+b)/2,c-1.55,s,sz,col,'Bold','C',max(14.,w-1))


def witness(q,x,y,X,Y,c=B):
    q.line(x,y,X,Y,c,.14)


@lru_cache(None)
def lines(k):
    p=model(D/'STEP'/(k+'.step'))
    assert abs(p['vol']-float(PARTS[k]['volume_mm3']))<.001
    return p['views']


class View:
    def __init__(self,q,k,d,x,y,s,hidden=True,catalog=lines):
        self.q,self.k,self.d,self.scale=q,k,d,s
        if d=='SIDE':
            base=catalog(k)['R']
            v={s:[(np.array(t)[:,::-1]*[-1,1]).tolist()for t in base[s]]for s in ('h','g','s')}
            v['bounds']=np.array(base['bounds'])[:,::-1]*[-1,1]
            v['bounds'][:,0]=v['bounds'][::-1,0].copy()
        else:v=catalog(k)[d]
        self.view=v
        a,b=np.array(v['bounds'])
        self.org=np.array([x-.5*s*(a[0]+b[0]),y+.5*s*(a[1]+b[1])])
        u,m=self.xy(a)
        w,f=self.xy(b)
        self.rect=u,f,w,m
        self.dims=b-a
        groups=[('h',L,.14,(1.,.58))]if hidden else []
        groups+=[('g','74828A',.17,()),('s',BK,.28,())]
        self.samples=[]
        self.labels=[]
        for tag,c,r,dash in groups:
            for z in v[tag]:
                t=self.xy(z)
                if len(t)<2:continue
                q.lines(t.tolist(),c,r,dash=dash)
                # Sample the linework solely to fit number balloons in white space.
                for x1,x2 in zip(t,t[1:]):
                    n=int(np.linalg.norm(x2-x1)/1.4)+1
                    self.samples.extend([x1]if n==1 else np.linspace(x1,x2,n,endpoint=False))
        self.samples=np.array(self.samples)

    def xy(self,p):
        return self.org+np.asarray(p)*[self.scale,-self.scale]

    def ext(self,top=True,left=True,dx=9,dy=9,fx=None,fy=None):
        x,y,u,v=self.rect
        q=self.q
        if top is not None:
            w=y if top else v
            h=w+dy*(-1 if top else 1)
            for z in (x,u):witness(q,z,w,z,h)
            dim(q,x,h,u,h,fx or fmt(self.dims[0]))
        if left is not None:
            w=x if left else u
            h=w+dx*(-1 if left else 1)
            for z in (y,v):witness(q,w,z,h,z)
            dim(q,h,y,h,v,fy or fmt(self.dims[1]))
        return self

    def datum(self,u,v,sy=1):
        x,y=self.xy((u,v))
        a,b=self.rect[0],self.rect[1]
        w,h=self.rect[2],self.rect[3]
        if b-.05<=y<=h+.05:self.q.line(a-3,y,w+3,y,V,.14,(6.,1.,.75,1.))
        if a-.05<=x<=w+.05:self.q.line(x,b-3,x,h+3,V,.14,(6.,1.,.75,1.))
        return self

    def mark(self,indices=None):
        # Use negative-V drilling in the front view, all other holes in plan.
        holes=[r for r in DRILL[self.k] if (self.d=='F'and r['face']=='-V') or
               (self.d=='T'and r['face'].endswith('N'))]
        if indices is not None:holes=[r for r in holes if int(r['index'])in indices]
        if not holes:return self
        def centre(r):return self.xy([float(r['u_mm']),float(r['n_mm'if self.d=='F'else 'v_mm'])])
        pts=np.array([centre(r)for r in holes])
        for r,(x,y)in zip(holes,pts):
            idx=int(r['index'])
            co=V if r['face'].startswith('-')else R if r['tap_M']else B
            tick(self.q,x,y,1.1,co)
            # Avoid the next hole, an outline or a previous balloon.
            box=self.rect
            a=np.radians(np.arange(0,360,15))
            best=None
            for rad in (6.8,8.5,10.,12.,15.,4.9):
                p=np.array([x,y])+rad*np.column_stack([np.cos(a),np.sin(a)])
                score=np.zeros(len(p))+min(0,7.-rad)*.44
                score+=np.abs(np.sin(2*a))*.22
                for z in [self.samples,pts,np.array(self.labels)]:
                    if not len(z):continue
                    gap=np.full(len(p),40.)
                    for chunk in np.array_split(z,1+len(z)//1500):
                        near=np.min(np.hypot(chunk[None,:,0]-p[:,None,0],chunk[None,:,1]-p[:,None,1]),axis=1)
                        gap=np.minimum(gap,near)
                    if z is self.samples:score-=np.maximum(3.-gap,0.)*16.
                    else:score-=np.maximum(5.95-gap,0.)*72.
                left,top,right,bot=box
                over=np.maximum(np.array([[left-3.,top-3.]])-p,p-[right+3.,bot+3.]).clip(min=0.)
                score-=over.max(axis=1)*54.
                j=int(np.argmax(score))
                if best is None or best[0]<score[j]:best=(score[j],p[j])
                if best[0]>-.25:break
            px,py=best[1]
            self.labels.append((px,py))
            self.q.line(x,y,px,py,co,.17)
            self.q.circle(px,py,2.28,WT,co,.19)
            self.q.text(px,py+.97,'%02d'%idx,7.9,co,'Mono','C')
        return self


def fit(q,k,d,box,hidden=False):
    bb=np.array(lines(k)[d]['bounds'])
    w,h=bb[1]-bb[0]
    x,y,X,Y=box
    return View(q,k,d,(x+X)*.5,(y+Y)*.5,min((X-x)/w,(Y-y)/h),hidden)


def hole_line(r):
    d=r['bore_mm']
    dd=fmt(float(d))
    k='M'+r['tap_M']+' / '+dd if r['tap_M']else 'Ø'+dd
    if 'H7' in r['detail']:k+=' H7'
    how=fmt(float(r['depth_mm']))+(' 通' if int(r['through'])else ' 深')
    c='Ø'+fmt(float(r['counter_mm']))+' × '+fmt(float(r['counter_depth_mm'])) if r['counter_mm']else '—'
    return ['%02d'%int(r['index']),r['face'],fmt(float(r['u_mm']),4),fmt(float(r['v_mm']),4),
            fmt(float(r['n_mm']),4),k,how,c]


def bores(q,k,x,y,w,h=7.4):
    factors=[.072,.073,.136,.136,.090,.17,.121,.202]
    return q.tbl(x,y,[a*w for a in factors],['号','入面','U','V','N','孔 / 牙底','板厚或深','正沉孔 × 深'],
        [hole_line(i)for i in DRILL[k]],h=h,size=9.35,em=(0,),pad=1.33,align=(1,))


def header(q,i,k,scale,heading='零件图'):
    p,t=PARTS[k],BOM[k]
    spec=f"{p['material']}    /    {p['process']}    /    制 {p['qty']} 件    /    备料 {t['blank_mm']}    /    质量估算 {p['each_g']} g 每件"
    page(q,i,f"{heading}    /    {scale}",k+'    '+p['name'].split(' · ')[0],spec)


def note(q,x,y,w,title,body,cap=262,c=B):
    q.band(x,y,w,title,color=c)
    return q.para(x,y+14,body,w,10.15,5.6,T,end=cap)


def titles(q,x=13,y=39):
    q.text(x,y,'主视   U →   V ↑',9.4,R,'Bold')
    q.text(x+58,y,'孔号圆标    蓝 · 光孔    红 · 牙孔    绿 · 侧面或背面',8.8,T,'Cn')


def mill(q,k,x,y,w):
    p=PARTS[k]
    q.text(x,y,'STEP / '+k+'.step',10,BK,'Mono')
    q.text(x+w,y,'轴测参考',9,T,'Bold','R')
    fit(q,k,'I',(x+1,y+5,x+w-1,y+56))


def beam(q):
    k='A21B'
    header(q,8,k,'1 : 1')
    titles(q)
    t=View(q,k,'T',184.,112.,1.).datum(0,0).mark()
    x,y,u,v=t.rect
    m,l=t.xy((0,0))
    r,_=t.xy((210,0))
    for j in (m,r):witness(q,j,l-3.,j,47.)
    dim(q,m,47.,r,47.,'210 ±0.03')
    for j in (x,u):witness(q,j,l+2.,j,175.)
    dim(q,x,175.,u,175.,'289.204 参考')
    f=View(q,k,'F',184.,196.,1.).ext(top=None,left=True)
    q.text(13,197,'U / N',9.5,R,'Bold')
    q.text(349,39,'右视   V →   N ↑',9,R,'Bold')
    View(q,k,'R',370.,84.,.65).ext(top=True,left=None)
    q.text(370,100,'0.65 倍',9,T,'Cn','C')
    q.notice(343,114,64,63,'与止挡配合',
         'U 从 44 到 70 保持 V = ±24。勿把斜边延伸至直段。两条止挡工作边直线度 0.02。边缘倒钝后再复核限位角。',co=R)
    note(q,13,213,182,'双窗与支座',
         'U 从 33 到 88 及 100 到 157 分别开穿窗。两窗 V 均为 ±15，内角 R12。中间留下 12 宽的腹板，沿 U94 布置 25 至 27 号孔。上座脚宽 18，只在中间 12 宽腹板承压，两边各跨空 3。')
    note(q,206,213,201,'装夹与定位',
         'U0 是 J2，U210 是 J3，V0 为两轴连线。两端孔群同一次定位，N0 为梁背面。保留 21 至 24 号孔从背面接 K13、K14。孔表、肩端孔群、定位销窝见下一页。',c=V)
    go(q,206,213,201,44,9)
    page(q,9,'坐标表    /    1 件','A21B    双窗梁孔位与装配面','保持 U、V 同向。表内数值是孔入口在零件坐标系的位置。牙孔最后一列之前的数字是底孔，不作通孔成品直径。')
    bores(q,k,13,38,218,7.86)
    q.band(242,38,165,'从肩端向肘端','仅示方位',V)
    fit(q,k,'I',(244,51,405,118))
    note(q,242,130,165,'肩端与肘端',
         '01 至 06 按 Ø30.36 均布六孔。M4 从主视面穿过 A12，旋入 J2 输出端。09 至 16 在 Ø82 圆上错开 22.5°，与 J3 的 M3 配对。大孔与孔群同轴。',cap=168)
    note(q,242,173,165,'接触面与销孔',
         'K11B 平贴梁面，K12B 罩上。上座贴合面要直接落在金属腹板上。末端 M4 球销螺母不得压在护甲上。27 是平底盲孔，深 5，勿钻通。',cap=211,c=R)
    q.notice(242,217,165,40,'17 至 24 均为 M3 通牙',
          '17 至 20 为面盖四点，21 至 24 为背面夹具四点。前后两组分别检查有效旋合量，孔内清除切屑。坐标与角度按 STEP 原值加工。',co=V,bg=MINT)


def cheek(q):
    k='A11B'
    header(q,7,k,'1 : 1')
    titles(q)
    t=View(q,k,'T',94.,123.,1.).ext().datum(0,0).mark()
    q.text(187,46,'−N / V',8.9,R,'Bold','C')
    View(q,k,'SIDE',187.,123.,1.)
    q.text(161,215,'U / N',9,R,'Bold')
    View(q,k,'F',94.,214.,1.).ext(top=None,left=True,dx=7.).mark()
    z=bores(q,k,207,37,200,6.92)
    q.notice(207,z+5,200,31,'定位与限位',
        '21 号 Ø3 H7 销窝保留 5 厚孔底。22、23 为 Ø10 H7 定位孔，同装夹镗铰，入口去锐边 0.2。两个坐标保留四位用于放样，精度以限位实测为准。',co=R)
    q.notice(13,230,184,29,'基准与底面孔',
        '主孔中心为 U0、V0。底面 V 为 −72，相对肩安装面垂直度 0.02 / 100。底部四孔 M5 有效牙 15，深度 18。上标 N5 对应板厚中心。',co=V,bg=MINT)


GUIDE={
 'K11B':('1.5 : 1',1.5,'激光或精铣   /   K11B.dxf',
          '薄板 1.5。外框 U32 到 156，V±23.4。内窗 U35 到 153，V±14，R9。U92 至 124 留出朝向负 V 的避让口，直段止于 V−18.3，转角 R2.5。切边倒钝 0.2。',
          '装入 A21B 与 K12B 之间。金边不得盖住 U94 的安装面。成品与 K12B 叠放，插入 4 支光杆核对孔群，检平后再做香槟金外观。'),
 'K12B':('1.5 : 1',1.5,'尼龙烧结   /   K12B.stl',
          '底厚 3，最高处 N10。中央开口 U82 至 121，V±14.7，内角 R3。两片罩盖与基底一体，内部挖空，三道通风槽端朝肩。装配面朝下为本图基准，实际摆件方向按设备试片选择。',
          '孔口在 N3 平台。先校验回弹、平面度和 M3 落座，不以螺钉强拉翘曲。上座背面紧固件从正 V 送入。清除腔内残粉，负 V 口与 K11B 对正。'),
 'S48-L':('3 : 1',3.,'固定端   /   支座根部 R2',
          '基面 U24 至 57，V−56 至 −24.5，R3，厚 6。肋宽 13，位于 U34.5 至 47.5。直段 V−39 至 −27，耳背 N32.5。耳板厚 5，宽 15。基脚的 05 号孔从 N0 平底铰入。',
          '04 与 03 号孔中心 U52.75，01 与 02 号孔 U29。检查 Ø7 螺钉头自外向内通过，耳板边缘最窄名义余量 0.75。销及四颗 M4×14 先于样规。'),
 'S48-U':('4 : 1',4.,'动端   /   两侧开放槽',
          '脚部 U85 至 103，V±12.9，厚 6，角部 R2.5。中央肋 V±7.5，开两处 Ø9.2 让位至 N6。内凹肋根 R2，耳背 N14.5，耳端 U117。耳厚 5。',
          'Ø4.2 是球销通孔。Ø3 H7 从背面铰入，保留 1.5 厚度至 N6 基脚面。上座贴合在梁腹板，不可压在 K11B 或 K12B 上。两颗 M4×12，螺钉头侧隙名义 1.1。'),
 'S48-P':('4 : 1',4.,'同轴车削   /   低位、高位通用',
          'N−9.7 至 0 为 Ø10 g6 定位段，长度 9.70 ±0.03。N0 至 17.5 为 Ø16 工作段，直径 16 ±0.015，长度 17.50 ±0.03。通孔 Ø6.6。台肩根部不得形成底部干涉。',
          '定位轴与工作段同轴 0.01，端面平行 0.01。两件配组，直径差不大于 0.01。定位段不得越过肩座背面，压紧后验螺钉端余量与防松。接触角见第 26 页。'),
 'S48-T':('2 : 1',2.,'六方 S10   /   三件配组',
          'N0 至 56 为六方柱，长度 56 ±0.03。N−8 至 0 制 M4×0.7 外牙，图模用 Ø3.25 占位。不可按占位直径直接车成光杆。内端从 N56 钻底孔至 N43，制 M4 有效牙 11。',
          '三柱等长差不大于 0.03。短牙根部预留退刀并避让，端面着实。供方按有效外牙留加工余量。先试装承框，悬空处不得用螺钉拉紧补差。'),
 'S48-F':('1 : 1',1.,'酒红承框   /   三沉孔与十螺纹',
          '外轮廓、内窗及槽由 STEP 驱动。外折线圆角 R7，内窗 R8。三道斜槽 19 × 4.2，四道长槽 26 × 4.4。厚 6 ±0.05，支承区不得铣穿。三处 Ø8.6 沉孔深 4.4，留底 1.6。',
          '密封与防护不在此件功能内。遮蔽支承面，外周倒钝 0.8，窗口 0.3。三柱先装。随后窗片、限高套和压圈在台外组成一件。标识为可选表面移印，不开刻槽。'),
 'S48-V':('1 : 1',1.,'透明 PC   /   S48-V.dxf',
          '厚 2，孔 10 × Ø5.4，逐孔与 Ø4.3 套间留名义单边 0.55。平整基材切削，禁改成玻璃。两面去屑并保留防划膜至清洁。不让胶、油污、切削液残留。',
          '复测十孔邻域厚度，再配 S48-S。每处轴向自由量 0.10 至 0.25。安装后用透光检查划伤、白化与裂纹。此片不得承担弹簧脱落或飞出时的拦截载荷。'),
 'S48-S':('20 : 1',20.,'车制薄壁套   /   S48-S.dxf 为端面',
          '外径 4.30 ±0.03，内径 3.20 至 3.25，壁厚名义 0.55。两端面平行 0.01。名义套长 2.20 为装配计算值。测量同一片的十处实厚，配磨十套，两面无翻边。',
          '十件等长差不大于 0.02。若同一套长度无法同时满足十处轴向游隙要求，换较平整片材。装配后螺钉应夹住钢套。不可挤压透片。'),
 'S48-G':('1 : 1',1.,'香槟金压圈   /   S48-G.dxf',
          '厚 1.5。外缘与 S48-V 对齐，内缘对应 S48-F 窗口。名义带宽 9.6，孔心沿外法向偏置 4.8。机加后校平，两面孔缘去毛刺，表面处理后复验。',
          '十颗 M3×8 穿过 Ø3.5 孔及钢套，夹持总厚名义 3.7，旋入承框 4.3。若配套厚度变化，复算有效牙长。压圈不覆盖三处窗框固定孔。')}


def ring_section(q,k):
    # Axial half-sections of the stacks. Schematic thread depth, real
    # material, step and radius dimensions. All x axes point to +N.
    q.band(16,195,200,'装配剖面   /   +N 向右','剖面仅示装配',V)
    if k=='S48-P':
        # Assume n0 aligned with plate front, bolt seats on n=17.5.
        blocks=[
        (-17.6,-11.6,3.1,5.,T),(-11.6,-10.,3.2,6.,G),(-10.,0.,5.,11.,'C7D6DB'),
        (-9.7,0.,3.3,5.,B),(0.,17.5,3.3,8.,B),(-22.5,17.5,0.,3.,'9DA5AD'),
        (17.5,23.5,0.,5.,BK)]
        base,scale=79.,2.3
        words='蓝色为挡柱。定位段比 10 厚立座短 0.30。左侧螺母厚度包络 6，配 1.6 平垫。M6×40 尾端名义余出 4.9。'
        tags=[(0.,17.5,'17.5')]
    elif k=='S48-T':
        blocks=[(-10.,0.,2.,8.,'C7D6DB'),(-8.,0.,0.,2.,B),(0.,43.,0.,5.,B),
                (43.,56.,2.,5.,B),(56.,57.6,2.25,7.8,R),(57.6,62.,4.3,7.8,R),
                (47.6,57.6,0.,2.,'9DA5AD'),(57.6,61.6,0.,3.5,BK)]
        base,scale=34.,1.48
        words='红色为承框。沉孔 4.4，落座后头顶名义内收 0.4。内牙有效长 11，螺钉伸入 8.4。左端 M4 外牙长 8。'
        tags=[(0.,56.,'S10 × 56')]
    else:
        blocks=[(-6.,0.,1.5,4.8,R),(0.,2.,2.7,4.8,'B1DEE8'),(0.,2.2,1.6,2.15,T),
                (2.2,3.7,1.75,4.8,'D9AE64'),(-4.3,3.7,0.,1.5,'9DA5AD'),(3.7,6.7,0.,2.75,BK)]
        base,scale=75.,4.5
        words='灰套从红色承框顶到金色压圈。淡蓝为透明片，孔和套之间名义留 0.55。轴向名义留 0.20，不靠透片承压。'
        tags=[(0.,2.2,'2.2')]
    yc=233.
    for a,b,lo,hi,col in blocks:
        for sign in (-1,1):
            q.rect(base+scale*a,yc+(lo if sign==1 else -hi)*scale,scale*(b-a),scale*(hi-lo),col)
    q.line(15,yc,134,yc,'CAD9DE',.18,(5.,1.2,1.,1.2))
    q.para(143,214,words,72,10.2,5.8,T,end=259)
    q.text(143.,256.,'螺纹按公称径示意',9,V,'Bold')
    for a,b,tag in tags:
        dim(q,base+a*scale,207.5,base+b*scale,207.5,tag,sz=8.8)


def piece(q,i,k):
    zoom,scale,head,intro,more=GUIDE[k]
    header(q,i,k,zoom)
    t=PARTS[k]
    titles(q)
    height=(float(t['v1'])-float(t['v0']))*scale
    length=(float(t['u1'])-float(t['u0']))*scale
    depth=(float(t['n1'])-float(t['n0']))*scale
    flat=k in ('S48-F','S48-G','S48-V')
    turning=k in ('S48-S','S48-T','S48-P')
    start=53.
    if flat:start=55.
    if height<80:start=57.
    if k in ('S48-L','S48-U'):start=56.
    y=start+height*.5
    if k in ('S48-P','S48-T','S48-S'):
        x=61.
        y=114. if k=='S48-S'else 122.
    else:x=119.
    tview=View(q,k,'T',x,y,scale)
    if k in ('S48-S','S48-P'):tview.ext(left=None,fx='Ø'+fmt(length/scale))
    elif k=='S48-T':tview.ext(left=None,fx='S10')
    else:tview.ext()
    tview.datum(0,0)
    if not turning:tview.mark()
    else:
        if k=='S48-S':
            q.text(x,y+22,'Ø3.20',9.8,B,'Bold','C')
            q.text(x,y+55,'口径按成品控制',9.8,T,'Bold','C')
        else:q.text(x,y+height*.5+11,'工作端面',9.8,T,'Bold','C')
    if turning:
        w=View(q,k,'F',161.,121.,scale)
        w.ext(top=True,left=False,dx=10,dy=10,fx='S10'if k=='S48-T'else 'Ø'+fmt(length/scale))
        a,b,c,d=w.rect
        x0,y0=w.xy((0,0))
        witness(q,a-5,y0,c+4,y0,V)
        q.text(161.,min(191.,d+11),'U  /  N',9,R,'Bold','C')
        if k in ('S48-T','S48-P'):
            dim(q,a-9.,b,a-9.,y0,'56'if k=='S48-T'else '17.5')
            dim(q,a-9.,y0,a-9.,d,'M4 × 8'if k=='S48-T'else '9.7',sz=9.)
        ring_section(q,k)
    elif flat:
        if k=='S48-F':
            w=View(q,k,'SIDE',211.,y,1.,False)
            q.text(211.,41,'−N / V',9,R,'Bold','C')
        else:
            w=View(q,k,'F',x,224.,scale)
            q.text(x,237.,'U  /  N     厚 '+('2'if k=='S48-V'else '1.5'),9.5,R,'Bold','C')
        q.text(26.,261.5,'基准同 A11B',8.4,V,'Bold','L')
    else:
        # Front elevation with a surface-to-surface thickness dimension.
        if k in ('K11B','K12B'):
            q.text(15,152,'前视   U →   N ↑',9.4,R,'Bold')
            front=View(q,k,'F',x,178.,scale)
            front.ext(top=None,left=True,dx=8.,fy='1.5'if k=='K11B'else '10')
            fit(q,k,'I',(22.,202.,209.,260.))
        else:
            q.text(15,171,'特征侧视',9,R,'Bold')
            # U seat side shows profile along U. L seat is a stepped N-V section.
            sc=2. if k=='S48-L'else 3.
            if k=='S48-L':
                f=View(q,k,'R',73.,215.,sc)
                q.text(74.,260.,'V / N   2 倍',9,R,'Bold','C')
            else:
                f=View(q,k,'F',72.,218.,sc)
                q.text(73.,260.,'U / N   3 倍',9,R,'Bold','C')
            f.ext(top=None,left=True)
            fit(q,k,'I',(135.,165.,216.,253.))
    x,w=234.,173.
    q.band(x,37.,w,head,color=R)
    z=bores(q,k,x,48.,w,7.8 if len(DRILL[k])>10 else 8.7)if DRILL[k]else 48.
    if not DRILL[k]:
        q.tbl(x,48.,[45.,67.,61.],['外圆','内圆','长度'],[['Ø4.3 ±0.03','Ø3.2 至 3.25','实配 2.20']],h=9.,size=10.2)
        z=66.
    z=note(q,x,z+8.,w,'加工与定向',intro,c=B)
    z=note(q,x,z+4.,w,'组装与复测',more,c=V)
    if z<196. and (turning or flat):fit(q,k,'I',(x+3,z+4,x+w-3,249.))
    elif z<214.:
        q.notice(x,221.,w,31.,'工艺顺序',
            BOM[k]['note']+' 基准、牙孔和定位面不得因涂层超差。先用接口实物或检具试配。',co=G,bg=WR)
    q.text(407.,262.,'STEP / '+k+'.step     ·     孔表 Drill.csv     ·     轴测仅示方位',8.8,T,'Cn','R',173.)


def drawings(q):
    cheek(q)
    beam(q)
    for i,k in enumerate(ORDER[2:],10):piece(q,i,k)


if __name__=='__main__':
    q=Sheet(JOB/'proof.pdf','A350   /   肩部加工图','S48')
    for i in range(1,7):page(q,i,'图面校验','前置页',str(i))
    drawings(q)
    for i in range(20,33):page(q,i,'图面校验','后置页',str(i))
    q.save()
    audit(q.path)
