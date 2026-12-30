"""Q26 manufacturing atlas. All visible and hidden linework from the delivered STEP."""
from functools import lru_cache
from pathlib import Path
import math,json
import numpy as np
from .q26_stockcheck import SERIES,SHOP,FACES,step,drills,rows,PATH,MET,data,sha
from .assist_sheets import View,tick,witness,dim,arrow,go,url
from .projection import read_step,model,discretize
from .paper import Sheet,ROOT,U,fmt,BK,T,L,R,G,B,V,GR,LG,PB,WR,WT,width,audit

BASE=ROOT/'build/Q26/Drawing'
DOC=PATH/'A350-Q26.pdf'
INVENTORY=rows()
DRILLS=drills()
GEO={r['code']:r for r in data(SHOP/'Geometry.csv')}
MINT='E6F5F1';ICE='E9F3FA';STRAW='FCF1DB';PINK='F8E9EB';OCHRE='965610'
ORDER=['Q26A','Section',*SERIES[1:]]
PN={k:i for i,k in enumerate(ORDER,6)}
NAV=[(1,'总装'),(2,'图号'),(3,'配套'),(4,'机位'),(5,'基准'),(6,'停靠桥'),(8,'滑板'),(10,'销套'),(12,'靶片'),
     (13,'线座'),(15,'弯线壳'),(17,'线托'),(19,'托架'),(22,'量检具'),(24,'实测'),(25,'螺钉'),
     (26,'夹爪'),(27,'吸具'),(28,'过线'),(29,'端接'),(30,'落座'),(31,'拆装'),(33,'载荷'),(34,'外购'),(35,'首件'),(36,'索引')]


def page(q,num,name,subtitle,code):
    q.begin(code,name,subtitle,'mm    /    试制图    /    整机未放行    /    底栏可跳页，尺寸以标注和模型为准    /    具体公差见各页，未注项见 02','Q26.1')
    assert q.num==num,(q.num,num)
    active=max(i for i,_ in NAV if i<=num)
    w=394./len(NAV)
    for j,(i,label) in enumerate(NAV):
        x=13.+w*j
        q.rect(x,268.5,w-.65,7.6,BK if i==active else LG)
        q.text(x+.5*(w-.65),273.85,label,9.55,WT if i==active else B,'Bold','C',w-1.5)
        if not getattr(q,'partial',False):go(q,x,268.5,w-.65,7.6,i)


def note(q,x,y,w,h,head,body,c=B,bg=ICE,sz=10.4,lead=5.65):
    q.rect(x,y,w,h,bg)
    q.rect(x,y,1.,h,c)
    q.text(x+4.5,y+7.3,head,11.8,c,'Bold',maxw=w-8)
    return q.para(x+4.5,y+14.,body,w-8.5,sz,lead,T,end=y+h-1.9)


def val(n,d=3):
    return fmt(float(n),d)


def fetch(k):
    return json.loads((PATH/(k+'.json')).read_bytes())


def read(k):
    return data(PATH/(k+'.csv'))


def photo(q,subject,x,y,w,h):
    return q.img('Q26'+subject+'.png',x,y,w,h)


@lru_cache(None)
def paths(k):
    assert sha(step(k))==GEO[k]['sha256']
    return model(step(k))['views']


AX={'T':(0,1),'R':(1,2),'F':(0,2)}
STYLE={'T':'+Z    /    X · Y','R':'+X    /    Y · Z','F':'−Y    /    X · Z','I':'轴测    /    参考'}
SCALE=[(20,1),(15,1),(10,1),(8,1),(6,1),(5,1),(4,1),(3,1),(5,2),(2,1),(3,2),(1,1),(4,5),(3,4),(2,3),(1,2),(1,3),(1,4)]


def align(q,k,d,bounds,marks=True,dat=True):
    x,y,w,h=bounds
    size=np.diff(np.array(paths(k)[d]['bounds']),axis=0).ravel()
    iso=d=='I'
    dx,dy=(w-6,h-11)if iso else(w-22,h-27)
    m,n=next((u,v)for u,v in SCALE if dx>=size[0]*(u/v)-.001 and dy>=size[1]*(u/v)-.001)
    s=m/n
    if iso:s=min(dx/size[0],dy/size[1])
    q.line(x,y,x+w,y,GR,.23)
    q.text(x+.7,y+4.75,STYLE[d],8.75,T,'Bold',maxw=w*.78)
    if not iso:q.text(x+w-1,y+4.75,f'{m}∶{n}',9.4,B,'Bold','R')
    v=View(q,k,d,x+w*.5+(0 if iso else 4.8),y+h*.5+(3.3 if iso else 7.8),s,not iso,paths)
    if iso:return v
    if dat:v.datum(0,0)
    u=v.dims.copy()
    ds=[fmt(a,4)for a in u]
    if k=='QDP':ds[0]='Ø3.005'
    if k in ('Q26D','Q26J','Q26S','Q26U'):ds[0]='Ø'+ds[0]
    v.ext(True,True,8.,8.,*ds)
    if marks:balloons(v)
    return v


def normal(r):
    return FACES[tuple(int(r['n'+a])for a in 'xyz')][0]


def balloons(v):
    """Nearby feature bubbles, concurring holes get one combined bubble."""
    axis={'F':'Y','R':'X','T':'Z'}[v.d]
    holes={}
    for r in DRILLS[v.k]:
        if normal(r)[1]!=axis:continue
        u,z=AX[v.d]
        xy=tuple(float(r['XYZ'[a]])for a in (u,z))
        holes.setdefault(xy,[]).append(r)
    if not holes:return
    pts=np.array([v.xy(p)for p in holes])
    rings=[]
    from scipy.spatial import cKDTree
    tree=cKDTree(v.samples)
    ang=np.arange(48)*np.pi/24.
    rays=np.column_stack([np.cos(ang),np.sin(ang)])
    for (x,y),(_,rec)in zip(pts,holes.items()):
        text='/'.join(r['index'].zfill(2)for r in rec)
        rad=2.40 if len(rec)==1 else 4.7
        co=R if any(r['thread']for r in rec)else V if normal(rec[0])[0]=='-'else B
        tick(v.q,x,y,1.35,co)
        a,b,c,d=v.rect
        best=None
        for radius in (7.,9.,11.,13.,16.,19.,22.):
            u=rays*radius+[x,y]
            score=tree.query(u)[0].clip(0.,rad+.8)-max(0.,radius-7.)*.118
            score-=np.maximum(0.,rad+.6-tree.query(u)[0])*4.7
            score+=np.abs(np.sin(2.*ang))*.24
            score-=np.maximum(0.,np.max(np.maximum(np.array([a-.6,b-.6])-u,u-np.array([c+.6,d+.6])),axis=1))*44
            score-=np.maximum(0.,rad+2.4-np.min(np.linalg.norm(pts[None]-u[:,None],axis=-1),axis=1))*25
            for p,rr in rings:score-=np.maximum(0.,rad+rr+1-np.linalg.norm(p-u,axis=1))*55
            j=int(score.argmax())
            if best is None or score[j]>best[0]:best=score[j],u[j]
        p=best[1];u,z=p
        rings.append((p,rad))
        v.q.line(x,y,u,z,co,.175)
        if rad<3:v.q.circle(u,z,rad,WT,co,.19)
        else:v.q.rect(u-rad,z-2.4,rad*2,4.8,WT,co,.19,r=2.1)
        v.q.text(u,z+.97,text,8.1,co,'Mono','C',rad*2-.45)


def draw_views(q,k):
    # Boxes are independent. No projection is guessed from another.
    x,w,y,h=13.,226.,38.,224.
    def at(d,b):return align(q,k,d,b)
    if k in ('Q26S','Q26U','QDP','Q26D'):
        at('F',(x,y,103.,h))
        at('T',(x+110.,y,116.,112.))
        at('I',(x+110.,y+117.,116.,107.))
    elif k in ('Q26H','Q26K'):
        at('R',(x,y,w,119.))
        at('T',(x,y+124.,69.,100.))
        at('I',(x+76.,y+124.,150.,100.))
    elif k=='Q26F':
        at('R',(x,y,145.,130.))
        at('T',(x+150.,y,76.,130.))
        at('F',(x,y+135.,78.,89.))
        at('I',(x+84.,y+135.,142.,89.))
    elif k in ('Q26J','Q26M','Q26V','Q26G'):
        at('T',(x,y,123.,130.))
        at('R',(x+129.,y,97.,130.))
        at('F',(x,y+135.,123.,89.))
        at('I',(x+129.,y+135.,97.,89.))
    else:
        big=k in ('Q26P','Q26L')
        h1=133. if big else 126.
        at('T',(x,y,w,h1))
        at('F',(x,y+h1+5.,136.,219.-h1))
        at('I',(x+141.,y+h1+5.,85.,219.-h1))


def bore(r):
    k=r['code'];n=int(r['index'])
    spec='Ø'+val(r['nominal_drill_mm'])
    if r['thread']:spec=r['thread']+' · 底孔 '+val(r['nominal_drill_mm'])
    elif k=='Q26A'and n==5:spec='Ø3 H7'
    elif (k=='Q26A'and n in (8,9))or(k in ('Q26B','Q26C')and n==3):spec='Ø6 配磨'
    c='通'if r['kind']=='通'else '深 '+val(r['depth_mm'])
    if r['cb_mm']:c='通   沉 '+val(r['cb_mm'])+'×'+val(r['cb_depth_mm'])
    if k=='Q26J':c='通   '+r['detail']
    return [r['index'].zfill(2),normal(r),*[val(r[a])for a in 'XYZ'],spec,c]


def hole_table(q,k,y):
    a=[bore(r)for r in DRILLS[k]]
    if not a:return y
    return q.tbl(248,y,[11.,13.,18.,19.,19.,36.,43.],['孔','起面','X','Y','Z','孔或牙','孔深或沉孔 Ø×深'],a,
                 h=7.65,size=9.25,pad=1.32,em=(0,),align={0,1,2,3,4})+4.6


def instructions(q,k,y,body):
    limit=262.
    n=len(body)
    # Assign usable height in proportion to the actual number of wrapped lines.
    def number(s):
        return sum(max(1,math.ceil(width(p,10.1,'Cn')/142.))for p in s.split('\n'))
    lines=[number(s)for _,s in body]
    a=[12.2+6.*r for r in lines]
    cap=limit-y-3.*(n-1)
    rest=cap-sum(a)
    if rest<0 and rest<-8:raise ValueError((k,'rows',n,a,rest))
    for j,((head,words),height)in enumerate(zip(body,a)):
        h=height+rest/n
        shade=(R,PINK)if j==0 and k in ('Q26A','QDP','Q26B','Q26C','Q26J')else(
            (B,ICE)if not j else (V,MINT)if j==n-1 else(BK,LG))
        note(q,248,y,159.,h,head,words,*shade,10.05,5.48)
        y+=h+3.


def item(q,k):
    i=PN[k];p=INVENTORY[k]
    key='量检具'if k in ('Q26J','Q26V')else'检修件'if k in ('Q26P','Q26S','Q26U')else'机上零件'
    fil=step(k).relative_to(PATH).as_posix()
    title=p['description']
    page(q,i,k+'     '+title,fil+'      /      从实体投影，视向为观察者所在侧，图面横 · 纵按标注取正。孔从起面沿反法线加工。',key+'   /   '+p['process'])
    draw_views(q,k)
    q.rect(248,38,159.,20.,PB)
    x=251.
    for lab,value,w in [('材料',p['stock'],44),('本套',str(p['qty'])+' 件',27),('单重',val(p['g'],3)+' g',35),('模型 SHA-256 前缀',GEO[k]['sha256'][:12],50)]:
        q.text(x,44.,lab,8.6,T)
        q.text(x,52.7,value,11.7 if lab!='模型 SHA-256 前缀'else 10.9,BK,'Bold'if lab!='模型 SHA-256 前缀'else 'Mono',maxw=w-2)
        x+=w
    y=hole_table(q,k,62.)
    instructions(q,k,y,SPEC[k])

SLOT=('两只衬套须与对应桥合配',
      '03 为左孔。右侧闭槽心 (+24, +18)，总长 6.80 ±0.03，沿 X 开。圆孔和槽宽 6.010 至 6.025。两侧孔系合成错位上界 0.012。桥、板、两套刻相同组号。')
FLAG=('靶片沉位与螺孔',
      '从 −Z 面铣 20.8 × 12.4，内 R2，深 0.60 ±0.03。04、05 从槽底算深，M2×0.4 有效旋入净深 ≥5.30。底孔深 6.20，须留完整背壁，采用平底刀和螺纹铣。')
JOIN=('支承面的防错',
      'Z=0 贴桥，厚 8.000 ±0.025，两面平行度 0.02。两下孔为 Ø3.4 自由通孔。在靠外舌端刻 T 号，避开检测靶、贴面与滑动轨迹。')
CH=('不许捏紧弯曲段',
      '两半合并形成内径 Ø5.64 的导槽，自由护套拟按 Ø5.10。不得把两半壳当作抗拉夹具。实测外径、实际曲率和护套硬度，确认无局部挤压。')
TW=('自由出线的边界',
      '两端内外倒圆 R0.3，导槽全程清粉磨光。先穿线再合壳，三耳同时贴合。定形后弯曲半径以护套中心线计，实测不得小于线缆厂商要求。')
PILLAR=('配套加工四件',
      'Z=0 为底面。Ø12 杆到 Z60。45° 过渡至 Ø7.2，直段到承托肩 Z110。肩到下端 110.00 ±0.03。四件同组总高度差 ≤0.02，轴线对底面垂直度 Ø0.04。')
FOOT=('底端与托架配合',
      '底孔 Ø3.3 深 12，M4×0.7 有效深 ≥10。托板背面 M4×14 名义旋入 8.4。去除螺纹翻边和底面毛刺，支承端面禁止厚涂。')
SPEC={
'Q26A':[
 ('止口必须等原厂确认','Ø50.10 ±0.015，凸高 1.50 ±0.03。Z=14.80 为贴盘面。中心 Ø26.60 ±0.05 通。外缘与 05 单销定位。禁装 M03。'),
 ('座肩与导入','两耳底面 Z=−8.00 ±0.02，同时磨平。左孔 12，右槽心 (46,−10)，8 × 5.4 沿 X。入口 1 × 45°。'),
 ('合配孔','08、09 平底深 3.40 ±0.03，孔径 6.010 至 6.025。10、11 同轴攻穿。螺钉与中心孔详见 07。')],
'Q26B':[
 SLOT,
 ('T1 左靶，保留弯出线空间','靶中心 (−46,+14)。背面负 Y 让位槽从板边延至 Y=−6.4，宽 6.60，Z 底面到 −3.50。保留开口，不加封边。'),
 FLAG,
 ('装气爪和 YT1','06、07 从贴桥面沉孔，配 M4×10。08、09 从窄边攻 M3×0.5，有效旋入净深 ≥7.3。按 13 页装 Q26F。'+JOIN[1].split('。')[0]+'。')],
'Q26C':[
 SLOT,('T2 右靶，勿镜像 B','靶中心 (+46,+14)。06、07 对应 T22 两根托柱，M3×12 从贴桥面装入。上、下两处减重槽与夹爪让线口不同。'),
 FLAG,JOIN],
'Q26D':[
 ('短套两端同次找正','通孔 M4×0.7 仅供提取松套。先加工内牙及法兰，再用软芯轴精磨。法兰底面 Z=0，工作外圆 Ø5.990 ±0.005。孔口与肩根去毛刺。'),
 ('长度与形位','工作段 11.00 ±0.02。凸缘 Ø8.50 ±0.04，厚 1.50 ±0.02。肩端面对外圆跳动 ≤0.01，根部 R≤0.08。底面不可被滑板孔口倒角支起。'),
 ('通过上排 M3','先检 M4 通止规，再确认全长最小通径 ≥3.20。M3 最大实体光杆 ≤3.00，轴线偏移上界 0.07。应在自由状态下贯通，螺钉不能把偏孔拉正。'),
 ('装成后复测','套尖插入桥 3.00 标称，平底余量 0.40，实配接受 0.30 至 0.50。每副两件。清洁后应能手取。严禁以螺纹顶推机构。')],
'QDP':[
 ('选配，不以公称 Ø3 代替','根端朝 Z=0，在 Q26A 孔 05 内固定。原厂端朝 +Z，配 Ø3 H7。H7/m6 可能出现间隙。根部按实测直径选配，不得敲击工具盘。'),
 ('成品轴径，图示为中值','根端 Ø3.002 至 3.008，直段 Z0.15 至 4.72。Z4.72 至 4.82 过渡到 Ø2.992 至 2.998 配合端，直段止于 Z7.70。两段同轴度 Ø0.004。'),
 ('根端先入，压装需支承','长度 8.00 ±0.02，根端 0.15 × 45°，尖端 0.30 × 45°。根部建议试配过盈 0.002 至 0.005，按材料、温度和首件保持力确认。外伸 3.00 ±0.05，核对根部底隙和销孔贴合。'),
 ('模型边界','本页 QDP.step 为磨制中值。总装的 QDP 按 Ø2.998 净空圆柱简化，忽略根部过盈。尺寸和配对记录以本页及实测为准。禁止加第二只定位销。')],
'Q26E':[
 ('低碳钢靶，保留铁磁性','使用 ST37 或经传感器实配验证的同等低碳钢。厚 1.00 ±0.03，含防护。外角 R2，轮廓和孔中心 ±0.05。平面度 0.04。'),
 ('切割图一件一图','DXF/Q26E.dxf 按 mm，1 个外环、2 个内孔。激光切割或精冲后校平。成品孔 Ø2.40，孔距 14.00。不得擅自缩小靶面。'),
 ('贴合与固定','沉位在 Q26B 左端、Q26C 右端。靶背面 Z=1 贴沉位底部，螺钉从 Z=0 端装。不得垫胶增高。两只 M2×6 依次手旋确认无抵底。'),
 ('落座后量两次','靶露出板面 0.40 标称。D04 目标间距 0.90，样件筛选 0.65 至 1.15。实测吸合、脱开以及只剩桥时的输出。信号仅表明靶在位，不能证明主盘锁合。')],
'Q26F':[
 ('单件打印，基准与滑板相同','SLS PA12。01、02 贴板侧厚 5.00，平面 Y=−23.50 贴 Q26B。先试装两只 M3×12，逐颗实测旋入和余深。压紧后不得弯曲后梁。'),
 ('背面六处螺母座','对边 4.22 的六角口供对边 4 的 M2 螺母装入。03 至 06 底面 Z=−72.35，07、08 底面 Z=−73.45。孔后开口，勿填实。'),
 ('PCB 支承面','03 至 06 孔距 28 × 22，PCB 支承面 Z=−78.35，四座共面度 0.10。先用裸板查 J1 至 J3 插拔和焊脚余量，再装线。'),
 ('ET 托面','07、08 中点 (0,−102,−80.2)。侧梁与线护套分开。通孔成品 Ø2.3，用销规验孔。六角座配实物螺母，应能取出且不跟转。')],
'Q26G':[
 ('装在 Q26F 末端','外角 R2。两孔距 13，沿 X 排列，中心 Y=−102。负 Z 面开沉孔，配两只 M2×16。按孔号核对沉孔方向，防止装反压伤电缆。'),
 ('开口槽与托面','槽轴沿 Y。中心 X=0、Z=−83.20，半圆 R3，以下直壁至 Z=−80.20。与托面闭合时可容纳 Ø6，公差按实测护套和软衬修配。'),
 ('开缝衬套','ET-L 长 9，硅胶管开缝，试配内径 Ø5.10、外径 Ø6.00。名义尺寸未产生可靠预压。须用实线验证不滑移、无勒痕，并复核放松后的回弹。'),
 ('可拆机构','先装传感器线座，再装板、插头、软衬和压盖。拆盖时线束另托，沿工具 +Y 抬离。相邻螺母、锁片和插座需实配，详见 31 页。')],
'Q26H':[
 ('正半壳，X ≥0','沿 X 对剖。分型面 X=0，凸耳面 X=+3.65。导槽截面半径 2.82，外圆半径 4.35。取 STEP 曲面，不把等轴测图当弯线样板。'),
 ('三耳配同一件 Q26K','三只 M2×10 由 +X 穿入，负半壳配薄螺母。两半合拢后耳厚 7.30。通孔成品 Ø2.35，不在 PA12 内攻牙。'),
 CH,TW],
'Q26K':[
 ('负半壳，X ≤0','分型面 X=0，凸耳面 X=−3.65。导槽与 Q26H 对合。三孔 Y、Z 坐标均取 A61 询配坐标，Z 负向为电气模块侧。'),
 ('线长与穿线','Q26H、K 在端接时一同试套。出线中心沿 RFQ 的 Y=48.50 和 158.50 两腿。弯曲段中心线最小 R28，定形后只作静态使用。拔插时两半随 ET 移走。'),
 CH,TW],
'Q26L':[
 ('以 W01 台面为 Z=0','局部原点为工作台 (−294,−117,0)。底部最低 Z=0.80，不得接触台面。向 +Y 的搭耳从 Z10 至 16，压在 D01 上。'),
 ('双面铣削与退刀','先铣 30 × 44 线槽座外廓，角 R2.5。搭耳 X=−11.50 至 65.50，Y=16 至 42.50，角 R6.5。背面肩根需与 D01 实配，必要时采用线切割或清根。'),
 ('合镗','与 Q26M 配对。分缝 Z=18.50，槽轴 Y=0 沿 X，合镗 Ø25.00 至 25.10。两端倒 R0.5 并抛光。03 至 06 攻 M3，有效深 ≥9。'),
 ('替换两颗前排螺钉','01、02 共用左侧 D01。换用 M5×25，其余两枚维持原长。先以 D01 两支柱重新找正再锁紧。不得把原板沉孔当螺纹。')],
'Q26M':[
 ('同一把镗刀完成两半','Z=18.50 面贴 Q26L。外廓 30 × 44，角 R2.5。合镗轴为 (Y=0, Z=18.50)，沿 X 贯通。总孔 Ø25.00 至 25.10。配对后标方向。'),
 ('四孔与压紧面','法向从正 Z 下刀，沉孔 Ø6.5 深 3.5。M3×20 夹持 12.5，标称旋入 7.5。座面与合缝面平行度 0.03，毛刺与切屑全部清除。'),
 ('薄壁检查','顶端最薄处标称 3.5。两边槽口倒 R0.5。用通规复核错台，合缝错边 ≤0.05。若过盈，先查束径和排布，禁止靠螺钉把管线压进槽中。'),
 ('用途','仅为低位导向支承。两半贴合后仍需管线自由通过，不在此压扁或锁死气管。弯段单独复核。')],
'Q26P':[
 ('工作台左右择一','中心按工位取 X=−270 或 +270，Y=375。板厚 10.00 ±0.03，四外角 R6。01 至 04 孔组成 100 × 70，贴台底面平面度 0.05。'),
 ('先装脚再上台','05 至 08 从底面沉，M4×14 从板底装入 Q26S、U。01 至 04 从顶面沉，M6×16 固定到 W01 原扩展孔。两组头部均须低于贴面。'),
 ('定位方向','负 Y 一排配带牙 Q26S，正 Y 一排配带销 Q26U。先以滑板散件或检板配准再紧脚，实配验收间距 48 × 36 与四肩共面。'),
 ('仅在停机检修时装上','托架一套，两边共用。装上后会占用原有作业空间，必须取下方可恢复工作站。严禁带压或运行中使用。')],
'Q26S':[
 PILLAR,FOOT,
 ('负 Y 排，两只','承托顶面 Z110 攻 M3×0.5，底孔 9，有效深 ≥7。临时固定滑板用从工具拆下的两颗 M3×14，穿板 8 后名义旋入 6。'),
 ('装后找平','不许靠螺钉拉弯滑板补高度。配套托架板上标 S。临时支承仅限已隔离且有独立承托的散件。')],
'Q26U':[
 PILLAR,FOOT,
 ('正 Y 排，两只','承托肩 Z110，沿轴伸出 4.00 ±0.05。柱头 Ø5.85 ±0.02 到 Z113.50，末端 0.5 × 45°，端径 Ø4.85。根部不许留明显刀痕。'),
 ('滑板先取出衬套','落座时只配合滑板 Ø6.010 至 6.025 的孔与同宽短槽。衬套未抽出不得落下。先对两销，再将负 Y 一排临时固定。')],
'Q26J':[
 ('本量环仅用于 Q26A','上下面平行度 0.005，足面平面度 0.005，外径 Ø49.70 ±0.03，内孔 Ø26.90 ±0.05。局部厚 10.00 ±0.02。禁止用原 JG1 顶在止口上。'),
 ('先标记，再标定','在顶面标 01 至 08 与对应编号，禁止打凹冲印。按各孔附近的实际高度填 H。螺钉孔 01 至 04 位于 Ø40 节圆，起角 45°。'),
 ('复零与读数','06 至 08 用平测针复核端面。05 量销，01 至 04 逐颗量实配 M5。孔位仅提供探针通路。先对准被测端中心，再读数。'),
 ('一圈一证','抛光去毛刺。接触面不刻字。不得把量环、表针或顶杆放入快换内部。记录见第 24 页。')],
'Q26V':[
 ('打印基准','一体 SLS PA12，开口贯通。STL 的两个脚底都落在 Z=0。上框宽 58，深 60，圆角 R4。窗口 42 × 42，内 R4。'),
 ('四处等高圆台','圆台直径 4.5，中心 X=±19、Y=±23.75，端面 Z68。四面同次找平，检查无摇摆。高度无需代入 H，误差由接触复零和重装读数控制。'),
 ('穿杆方向','从侧面开口托入 JG4，平端顶住单颗 M5 头部。两指轻稳散件，保持桥与四个小圆台接触，不可猛顶或加压，防止零件跌落。'),
 ('独立量检具','工位内实装数量为零。打印后清粉，检查四台和脚底不翘曲。可与 Q26J、JG4 一起单独收纳。')]
}

def section_curves(shape,v=0.):
    """Intersect the delivered B-rep with y=v and preserve separated loops."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.TopoDS import TopoDS
    from OCP.TopAbs import TopAbs_EDGE
    from .geometry import sub
    from shapely.geometry import LineString
    from shapely.ops import polygonize,unary_union
    a=BRepAlgoAPI_Section(shape,gp_Pln(gp_Pnt(0.,v,0.),gp_Dir(0.,1.,0.)),False)
    a.Build();assert a.IsDone()
    curves=[]
    for edge in sub(a.Shape(),TopAbs_EDGE):
        pts=discretize(BRepAdaptor_Curve(TopoDS.Edge_s(edge)),.001,(0,2))
        if np.ptp(pts,axis=0).max()>.00001:curves.append(LineString(pts.round(5)))
    assert curves
    poly=list(polygonize(curves))
    assert poly
    # An even-odd fill of the section handles nested empty regions.
    from shapely.geometry import Polygon
    region=Polygon()
    for p in poly:region=region.symmetric_difference(Polygon(p.exterior))
    assert region.area>.01
    return curves,region


def cutview(q,body,at,origin,scale):
    from shapely.geometry import LineString
    curves,region=section_curves(body,at)
    def xy(u,z):return (origin[0]+scale*u,origin[1]-scale*z)
    def ink(geom):
        if geom.is_empty:return
        if geom.geom_type=='LineString':
            q.lines([xy(x,y)for x,y in geom.coords],L,.125)
        if hasattr(geom,'geoms'):
            for g in geom.geoms:ink(g)
    a,b,c,d=region.bounds
    for m in np.arange(a-d,c-b,2./scale):
        ink(region.intersection(LineString([(m+b,b),(m+d,d)])))
    for g in curves:
        q.lines([xy(x,z)for x,z in g.coords],BK,.30)
    return xy


def section(q):
    from .geometry import move,rz
    page(q,7,'Q26A    剖面与装配尺寸链','两处剖面从 Q26A.step 截取。灰斜线为材料，绿色线为供方配合平面。所有公差均为表面处理后数值。','剖面   /   外缘定位')
    shape=read_step(step('Q26A'))
    q.band(13,39,232,'A    过 01、03 两轴线','X = Y    /    3∶1',B)
    u=cutview(q,move(shape,rz(-45.)),0.,(129.,114.),3.)
    def hdim(m,x,X,z,Z,label):
        a,b=m(x,z);c,d=m(X,z);e,h=m(x,Z)
        witness(q,a,b,a,h);witness(q,c,d,c,h)
        dim(q,a,h,c,h,label)
    def vdim(m,x,X,z,Z,label):
        a,b=m(x,z);c,d=m(x,Z);e,h=m(X,z)
        witness(q,a,b,e,b);witness(q,c,d,e,d)
        dim(q,e,b,e,d,label)
    hdim(u,-13.30,13.30,0.,-3.2,'Ø26.60 ±0.05')
    hdim(u,-25.05,25.05,16.3,20.,'Ø50.10 ±0.015')
    vdim(u,27.,35.,0.,14.80,'14.80 ±0.02')
    vdim(u,-24.8,-35.,0.,6.55,'6.55')
    for x in (-20.,0.,20.):q.line(*u(x,-1.),*u(x,17.),V,.18,(4.,.8,.6,.8))
    q.line(*u(-25.,14.80),*u(25.,14.80),V,.27)
    q.text(129,133.,'01 至 04    PCD Ø40    /    45° + n × 90°    /    Ø5.5 通，沉 Ø9.6，从 Z=0 铣入',9.85,T,'Cn','C')
    q.band(13,144.,232,'B    过两侧支承轴线','Y = −10    /    3∶2',B)
    u=cutview(q,shape,-10.,(129.,200.),1.5)
    hdim(u,-46.,46.,5.50,22.5,'92 ±0.04')
    vdim(u,-55.,-65.,-8.,5.5,'13.50')
    for x in (-46.,0.,46.):q.line(*u(x,-11.),*u(x,19.),V,.18,(4.,.8,.6,.8))
    hdim(u,-55.,55.,-8.,-17.,'110')
    q.text(129.,235.6,'+X 为长槽。槽端圆心 (44.7,−10)、(47.3,−10)，半径 2.70。',10.1,T,'Cn','C')
    note(q,13.,242.,232.,20.5,'让刀与贴面','两侧支承轨内缘 X=±32。后铣凹肩，清除肩根残角，避开滑板全行程。检具面与螺钉座面禁留涂层堆积。',V,MINT,9.85)
    q.band(253,39,154,'成品端面与孔位','Z 自滑板面量',R)
    q.tbl(253,49,[59,43,52],['部位','值或公差','要求'],[
     ['滑板接触面','Z 0','平面度 0.02'],
     ['两座台阶','−8 ±0.02','同组等高差 ≤0.02'],
     ['两侧支耳上面','+5.5','下口 1×45°'],
     ['M3 攻穿台阶','+11.60','上排孔底 +3.40'],
     ['贴盘面','+14.80 ±0.02','平行度 0.02'],
     ['凸缘顶面','面上 1.50 ±0.03','Y<−20.50 让开'],
     ['4 处 M5 孔位','真位置 Ø0.06','对止口轴和 05'],
     ['05 销孔','Ø3 H7','按第 11 页配销']],h=8.2,size=9.5,em=(0,))
    note(q,253,129.,154,42.5,'先量配套螺栓，再精修沉孔',
       '夹持厚度为桥厚减实际沉深，标称 8.25。若头下实长 16.00，沉深 6.55 对应伸出 7.75。沉深试配 6.55 ±0.05，四孔分开记录。超出范围应重新选螺栓。',B,ICE)
    note(q,253,175.,154,41.,'不能只检查伸出量',
       '扣除原厂定义的无效段后，最小有效啮合仍须达到 7.50。最大伸入量不得触底，首件按实测最短可用深度再留 0.05。图中 Ø25 H8 内凹不参与定位。',R,PINK)
    note(q,253,219.5,154,43.,'原厂确认前只做独立样件',
       '外缘 Ø50 在标准图未给定位公差。须明确可用高度、配合扇区、偏心与单销的兼容性。确认移去滑板后中心通孔满足服务要求。没有书面依据就保持待定。',OCHRE,STRAW)


def pieces(q):
    for k in ORDER:
        if k=='Section':section(q)
        else:item(q,k)
