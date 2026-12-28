"""Manufacturing sheets for the released Drive model. No superseded order quantities."""
import re,sys,math,json,csv
from collections import Counter,defaultdict
from .make_data import *
from . import views,prints,sections
from .paper import *
from .shop import remarks
from .qc_drawing import Plan,axis,dim,vdim,badge,mark
from .stand_book import cell

TITLE='A350   /   Drive  加工件与型材'
PDF=OUT/'A350-Drive-Make.pdf'
FOOT='单件坐标 mm    /    同台数量只选一列    /    底孔不含牙型    /    按模型和尺寸编程，不得量取图长'
PAGES={
    'A21':[16,100],'B03':[13,100],'W01E':[16,32,48,62,70],
    'W30-F':[16,32,42,52],'CP01':[8,24,40,56,71],'CP02':[8,23,38,52]}
def chunks(p):
    n=len(p.bores)
    ends=PAGES.get(p.code,[n])
    v=[p.bores[a:b]for a,b in zip([0]+ends,ends)]
    assert sum(len(j)for j in v)==n and max(len(j)for j in v)<=18
    return v
def pn(s):return str(s).zfill(3)
def pages(pair):return pn(pair[0])if pair[0]==pair[1]else pn(pair[0])+'–'+pn(pair[1])
def jump(q,x,y,w,h,k):
    q.c.linkRect('',f'page{k}',(x*U,(q.H-y-h)*U,(x+w)*U,(q.H-y)*U),relative=0,thickness=0)
def numbers(r):
    k=r.item.code
    if k=='T13':return '各配置上限 2 件，厚度待量'
    vals=r.quantities
    if k in PROFILE:return '每台从母料截取 '+str(vals[-1])+' 件，按 Cut.csv 领料'
    if len(set(vals))==1:return '每台 '+str(vals[0])+' 件'
    if k=='P14':return '100 / 200 / 300 g 各 2 / 4 / 6 件，C6 或 KIT 各 6 件，共用'
    if k=='P16':return 'P11 至 P11-4 依次 2 / 4 / 6 / 8 件，KIT 备 8 件'
    labels=['P11 各档','试重各档','B99 两型','C6','KIT']
    assert len(set(vals[:4]))==len(set(vals[4:7]))==len(set(vals[7:9]))==1
    nums='  ·  '.join(name+' ×'+str(qty) for name,qty in zip(labels,(vals[0],vals[4],vals[7],vals[9],vals[10]))if qty)
    return nums+'   /   其余 0'
def begin(q,section,title,sub='',foot=FOOT):
    q.begin(section,title,sub,foot,'DR1')
def title(q,r,i,n):
    p=r.item;k=p.code
    name=k+'    '+p.desc.replace('Φ','Ø')
    begin(q,r.zone+'    '+GROUPS[r.zone]+f'    /    {i} of {n}',name,
        f'{p.metal}     ·     {p.process}    /    目标 {r.qclass}    ·    '+numbers(r),
        '单件 mm    /    '+r.sku+'    /    各图独立比例    /    底孔不含牙型    /    尺寸和配套三维文件须同时使用')
    badge(q,263,12,48,r.status,R if k in VENDOR else (G if k=='T13'or k in PROFILE else B),10.2)
    q.text(287,25.6,'C6    '+('≤2'if k=='T13'else str(r.quantities[-2]))+'        KIT    '+('≤2'if k=='T13'else str(r.quantities[-1])),10.3,BK,'Bold','C',48)
    q.rect(250,36,157,12,BK)
    q.text(254,44,'成品包络'if k not in PROFILE else'截料包络',11,WT,'Bold')
    q.text(403,44.1,'  ×  '.join([fmt(t,4)for t in p.size]if k!='T13'else['7.6','14','实测选厚']),12,WT,'Bold','R',107)
    for j,(x,ax) in enumerate(zip([250,302.5,355.],list('XYZ'))):
        q.rect(x,48,52,12,PB)
        q.text(x+3,55.8,ax,11,R,'Mono')
        q.text(x+10,55.8,'单边 0 至 0.35'if k=='T13'and j==2 else fmt(p.limits[0,j],5)+' ... '+fmt(p.limits[1,j],5),9.5,BK,'Mono',maxw=40.4)
    q.line(250,60,407,60,L,.2)
def extra(r):
    p=r.item;k=p.code
    if r.original:
        note=main_note(p)
        note=note.replace('Grip/A350-Grip.pdf','T1 钩口补充图')
        if k=='K17':return '仅保留 K17-1。另一只下座用 K17Y。先核实际线束与衬片，再与 K18 配合。'
        if k in ('V07','V08'):return 'E 版相机立柱需装三组。先试夹线再锁紧，导线夹持位置避开插接头。'
        if k=='M03':return '内通 Ø19，肩长 14.72，总长 17。贴平时伸出 2.20，前止点 2.28。须核工具盘环带可用净深。'
        if k=='M02':return '四颗 M5×16 逐颗实测伸出 7.50 至 8.00。销孔 Ø3 H7，露出 3。与 M03 组配。'
        return note
    if k in PROFILE:
        if k[0]=='F':return 'Z 负面 Ø6 仅穿下壁，排气方向按锯号定位。'+('Z 正面 Ø16.2 同轴穿两壁，供压套通过。'if k in ('F01','F02')else'装夹时按锯号辨认起点，切勿互换同长度异孔管件。')
        if k.startswith('C')and k[1].isdigit():return '截面为含盖定位包络。孔只穿底槽下壁。按实际冲孔、端唇和盖扣合试配，底盖配对同号。'
        return '按无孔 NS 35 / 7.5 原材配钻腹板。先核实物腹板厚度。X 沿原材长向，清屑并修补切口。'
    if k.startswith('F'):return {'F10':'锚孔按基础和实际能承受的倾覆载荷核定后再加工。','F15':'焊后检查和清理 M6 通牙。按钢架实际座面精修并复核共面。','F16':'每处单独穿配到双壁压套孔。按壁外实高两端配磨，装入后螺钉不得压凹壁面。'}.get(k,'编号后对照 F 版装焊坐标试排。外形转角及留空按 STEP。检查插板行程及实际焊肉。')
    if k.startswith('CA'):return {'CA7':'Z 两面各做两盲孔。相同的投影位置共四孔，均为 M3 底孔深 12。禁止合并钻通。','CA4':'压条配压力开关。从负 Z 面起牙。背入螺钉先于正面相邻挡件安装。'}.get(k,'验三通或气路器件的实际孔距、贴合和紧固长度。薄垫板不得扭曲。')
    if k.startswith('CP'):return '左上理论尖角为原点，X = U，Y = −V，顶面 Z = 0。按孔表末道栏加工。孔 01–08 配钢架座。'
    if k.startswith('H0'):return '先与配对件合拢，压紧面保留止挡。核对线束实际外径、沉避和护套尾部，避免挤压。'
    if k.startswith('H1'):return '支座与内衬配套。分缝处保持开口，试印后核回弹、真实护套外径与穿线空间。'
    if k.startswith('K23'):return '三件共用一个局部坐标。SLS 后清除槽内余粉，抛顺入口。配软衬及两处扎带，核带头位置。'
    if k in ('K16Y','K17Y','K19Y'):return {'K16Y':'与 K15 及 K17Z 试合。','K17Y':'仅替代 K17-2，与 K18 及 K17Z 试合。','K19Y':'与 A13 及 K17Z 试合。'}[k]+'六角窝开口在压盖的相反侧。核对防反柱方向，接线端不得受压。'
    return {
        'W01E':'四角 R16。上下表面精铣，平面度 0.15 / 800。63–66 是背面沉孔，67–70 从顶面攻 M4 通。只做一块。',
        'W30-F':'两面做在同一块板上。01–32 通孔，33–52 为反面盲孔，平底深 8。保留 4 厚底。不得给钻尖另加深度。',
        'K17Z':'三处通用。防反键孔 Ø3.5 正对柱，装到 Y11、Y12、Y22 各一件。不得压平定位柱强行反装。',
        'A62Q':'孔 05、06 通牙装 Q61，复查 K26 装入顺序和螺钉退出路径。与原主盘和 M8 组件先做可达性试合。',
        'Q61':'先装 Q61 再装快换主盘和 M8。试插接头，检查工具退出方向和软线弯曲。',
        'Q62':'配 Q61 和四片 Q63。两件外廓贴到止挡时不应压坏接头或阻碍锁套操作。',
        'Q63':'一套四片。按实际 M8 对接直段配作，只包持接头。柔性件试印核对分缝。',
        'C61':'黑色 MJF PA12。上下各留 0.45，先查缺料、变形、清粉和四耳支承，再按成品图完成。',
        'C62':'与 C61 同组配四角，保持贴合与透明。合盖前先确认槽内料数、重量与高度。不得靠螺钉压下凸件。',
        'C63':'四种图案各一。贴面清洁、方向一致，含胶总厚 0.20。按专用标签页，不凭外形重复同一标记。',
        'PB1':'B99 与 C6 各配一件。装 99 方板前另核板底净空。装 C61 时四耳须共面落稳。',
        'PB2':'仅用于 B99 载板。底部沉孔避开实板，配 PB3 后再对 PB1。C6 使用 PB2L。',
        'PB2L':'配 C6 透明盖与 PB3。薄壁对称去料。校面后与盖片和四角一起试装。',
        'PB3':'B99 与 C6 采用同一图样。先与 T12 试合，核两侧有效承托边和上提退出行程。',
        'WB1':'一进一出两件，B99 与 C6 共用。安装时只在内圈与外圈中选一个入料位置。',
        'V02E':'新制长 800。夹线三组，正 Y 面孔须避开相机横梁。校准后再核相机轴线。',
        'V03E':'两端面夹角和横向偏置须与相机安装面一起复测，V09 与 V10 分居两侧。',
        'V09':'V03E 正 Y 面。试装尾线支承，核实两孔方向及相机侧插头空间。',
        'V10':'V03E 负 Y 面。灯线弯曲方向须避开镜头及照明有效区。',
        'R01-V':'保留 01–10，另做 11–14 供柜装。前四孔配 R04 隔套，导轨位置按 R02、R03 实测。',
        'CR7':'四件同高配作。与 R01-V 新增四孔和背板配用。面对贴合，不压弯接线板。',
        'T13':'每侧最多一整片。按实测闭跨选厚。左右各自复核支承面到中心 7.45 ±0.04。'
    }[k]

def notes(r):
    p=r.item;k=p.code
    if k in ('W01E','W30-F'):
        a='全图从 +Z 观察，反面特征仍用相同的 X、Y。DXF 分层，翻面装夹须核实原点与方向。'
    elif k in ('CP01','CP02'):
        a='以不含圆角的左上顶点定位。安装方向见 Holes.csv，反装螺钉先于相邻遮挡件就位。'
    elif k.startswith('CA')or k in ('CR7','R01-V'):
        a='与柜板、器件和成套螺钉同批配作。先核器件实物的固定面、入口和退刀面。'
    elif k in ('K16Y','K17Y','K19Y','K17Z')or k.startswith('K23'):
        a='按实体清粉和修整安装面，原点随本件。分接前先核夹持直段、装入方向和尾部退让。'
    elif k.startswith('F')and k not in PROFILE:a='先装夹试排，再按批准的焊接与检验工艺制作。涂装避开贴合、螺纹及保护联结位置。'
    elif k=='T13':a='四角 R0.7，孔距 7。无须补偿时两个位置都不装。T13.dxf 只定义平面。'
    elif k=='C61':a='一次下单一件 C61M 打印毛坯。去除留量后按本页 C61 图验收，毛坯和成品对应同一实物。'
    elif k=='C63':a='C6-A 至 C6-D 各做一枚。哑白底黑图案。试贴在透明盖上核准清晰度。'
    elif k.startswith('H0'):a='与 W30-F 背面安装孔配作。按定位肩、接缝和实物线径先试配。槽中心在理论接缝处。'if k in ('H01','H02','H03')else'使用吊夹下盖 H06。接缝处硬止挡防止压扁内衬。装夹面与下端的孔位分两次找正。'
    else:a=p.note
    def fix(s):
        for f,t in [('W01','W01E'),('W30','W30-F'),('K16','K16Y'),('K19','K19Y'),('A62','A62Q'),('R01','R01-V')]:
            s=re.sub(r'(?<![A-Z0-9])'+f+r'(?![A-Z0-9-])',t,s)
        return clean(s)
    return [fix(s)for s in [a,extra(r)]if s]
def points(p,b):
    k=p.code
    if k in ('CP01','CP02'):
        return [('孔序','固定对象见 Holes.csv。按柜板基准核对 U、V 与 X、−Y。')]
    if k=='W30-F':return [('01–12','台面支柱 W21。13–16 依次为 P0、D1、D2、V。'),('17–32','机架紧固。33–52 从 Z = −98 向 +Z 进刀。')]
    if k=='W01E':return [('63–66','W22 螺钉沉孔从 Z = −16 进入，沉深 4.4。'),('67–70','R350 试验位 M4，入料座从原工位移用。')]
    if k in PROFILE:return []
    if k=='T13':return [('01–02','支承面必须平整。清除所有凸边，实配后再核开口、有效牙和退出行程。')]
    return remarks(b)
def footer(q,r,b):
    p=r.item;k=p.code;sc=r.qclass;kind,rule=QUALITY[sc]
    q.band(13,228,230,'配作和工序','图号 '+k+'    /    '+kind)
    y=241.
    for s in notes(r):y=q.para(13,y,s,229,10.05,5.56,BK,end=259.3)+.5
    q.line(13,263,243,263,GR,.21)
    q.text(13,269.4,r.master,10.1,BK,'Mono',maxw=153)
    q.text(243,269.4,Path(r.master).suffix[1:].upper()+'    '+sha(ROOT/r.master)[:16],9.5,T,'Mono','R')
    msg='    /    '.join(rel for role,rel in r.assets[1:])
    if not msg:msg='孔位通过 Holes.csv 追溯。公差、表面与配合作业见本册第 2 页。'
    q.text(13,275.1,msg,9.4,T,maxw=229)
    q.band(250,228,157,'孔位补充和验收','目标 '+sc,R if k in VENDOR else T)
    y=241.
    for ids,s in points(p,b):
        q.text(250,y,ids,9.2,R,'Bold',maxw=21)
        y=q.para(272.2,y,s,134.6,9.45,5.2,T,end=274.)
    if k in VENDOR:
        y=q.para(250,y,'与快换相关。待原厂图、接口及实配尺寸确认。',157,9.5,5.12,R,'Bold',end=274.)
    if y<=268.:
        y=q.para(250,y,rule,157,9.3,5.12,T,end=274.9)
    if y<=270.8:
        q.line(250,269.1,407,269.1,GR,.2)
        q.text(250,275.1,'首件号   ______________       实测人   ______________       日期   ______________',8.8,T,maxw=156)
def shim(q,r):
    q.band(13,37,230,'按 T13.dxf 下平面轮廓','正视   10 : 1')
    p=Plan(q,120,133,10)
    p.rect(0,0,7.6,14,.7,PB,BK,.4)
    for j,y in enumerate([-3.5,3.5],1):
        p.circle(0,y,3.5)
        q.line(*p(-2.4,y),*p(2.4,y),B,.21,(4,1,1,1))
        mark(p,0,y,'%02d'%j,5.,-2.,B)
    q.line(*p(0,-7.5),*p(0,7.5),B,.21,(4,1,1,1))
    vdim(q,63,203,82,-20,'14')
    vdim(q,98,168,141,37,'7')
    dim(q,82,158,203,14,'7.6')
    axis(q,31,198,'X','Y',12,12,B)
    q.tbl(250,70,[20,36,36,36,29],['序','X','Y','孔径','深度'],[['01','0','−3.5','3.5','通'],['02','0','3.5','3.5','通']],9,10.1,em=(0,))
    q.para(250,108,'对称时每片厚度 = (14.90 − 实测闭跨) / 2。下表是对称案例，左右最终分别复测。单位 mm。',157,10.1,5.8,T,end=125)
    q.tbl(250,126,[48,53,56],['示例闭跨','每片目标厚度','样片档位'],[[a,b,('不装'if float(b)==0 else f'{round(float(b)*1000):03} µm')]for a,b,*_ in table('mechanical/Grip/Setting.csv')],8.7,10.3,em=(1,))
    q.para(250,213,'不得将厚度不同的试样累加为同一套。配片后核实机械开口和工具负载。测量前按现场规程隔离并独立固定夹指。',157,9.35,5.3,R,'Bold',end=224)
def draw(q,r):
    p=r.item
    parts=chunks(p)
    for j,b in enumerate(parts,1):
        title(q,r,j,len(parts))
        if p.code=='T13':shim(q,r)
        else:
            for axis_key,box in views.arrange(p).items():views.view(q,p,axis_key,box,b)
            prints.table(q,p,b)
        footer(q,r,b)
def preview(items=()):
    data=make(items)
    q=Sheet(ROOT/'build/Make-Sample.pdf',TITLE,'DM')
    for r in data:
        try:draw(q,r)
        except Exception as e:print('ERROR',r.item.code,repr(e)[:160],flush=True)
    q.save();audit(q.path)


START=12
def section_range(items):
    start=START;ranges={}
    for r in items:
        code=r.item.code
        last=start+len(chunks(r.item))-1
        ranges[code]=(start,last);start=last+1
    return ranges
def cover(q,data,index):
    begin(q,'01    /    领图','Drive    ·    六轴工位自制件与型材','落地式整站，E 相机支架，R1 钩指。先选一台的配置。有盖六槽盒选 C6，三种托具备齐轮换选 KIT。')
    q.img('DriveStation.png',13,37,218,150)
    q.band(13,191,218,'现场最常用的四个入口','可点击')
    for i,(page,title2,note)in enumerate([(2,'找正、表面与配作','尺寸单位与质量目标'),(3,'备料数量','11 种装载配置'),(4,'按图号取图','目录 004–007'),(8,'型材下料','方管、导轨和线槽')]):
        y=202+i*12.4
        q.rect(13,y,218,10,LG if i%2==0 else PB)
        q.text(16,y+6.9,pn(page),12,R,'Mono')
        q.text(34,y+6.8,title2,10.5,BK,'Bold')
        q.text(227,y+6.8,note,10.2,T,'Cn','R')
        jump(q,13,y,218,10,page)
    q.para(13,260,'两张台面的正反面分层见 010、011。零件按单件局部坐标出图。目录页码指向该件第一张。文件指纹及配置用量可查 Parts.csv。',218,10.6,5.8,T,end=275)
    q.band(240,37,167,'一套图    /    按工序进入','不含外购内部结构')
    rows=[]
    for id,name in GROUPS.items():
        ids=[r.item.code for r in data if r.zone==id]
        x=index[ids[0]][0];y=index[ids[-1]][1]
        rows.append([id,name,len(ids),pages((x,y))])
    q.tbl(240,50,[21,76,25,45],['组','图件','图号数','页码'],rows,11.,10.7,em=(0,3),align={2,3})
    for j,a in enumerate(rows):
        jump(q,240,61+j*11,167,11,int(a[-1][:3]))
    q.para(240,183,'143 个加工料号，另有 27 个型材截取图号。方管、导轨和线槽由 8 根母料得到 40 个截段，按母料采购一次。',167,10.7,6.,T,end=207)
    q.notice(240,209,167,31,'待快换认可图','16 个图号受原厂接口或安装高度影响，页眉标红。先做询价与配合核对，收到认可图后再定相关加工尺寸。')
    q.notice(240,244,167,31,'加工件与整站物料分开核对','本册不含外购关节、快换总成、双板、印刷线标和装配工装。整站按 Drive 工作簿核量。',co=B,bg=PB)
def rules(q):
    begin(q,'02    /    技术条件','装夹基准、孔位与表面处理','首件工程目标。单件尺寸、配合标注和认可的实配条件优先。未给出公差或基准转换的关键配合，须在投料前落实。')
    q.band(13,37,185,'单件图的读法','单位 mm')
    for n,(a,b)in enumerate([
        ('看原点','到图示 STEP 查原点。俯视为 X、Y，正面为 X、Z，右侧为 Y、Z。三视图独立标比例，轴测、剖面和照片不按图长取数。'),
        ('读孔号','表中面是入口外法向，沿反方向加工。蓝框正向、红框负向、紫框为投影重合。Ø 底为加工底径，末道栏有螺纹或配合要求时须另做。'),
        ('处理盲孔和沉孔','沉孔深和整径深均从表中入口起算。盲孔全径深不含额外钻尖余量。余厚不足时使用平底加工。未注公制粗牙内螺纹按 6H。'),
        ('核材料与数量','标识中的目标字母对应右表。常用 C6 和 KIT 数量在每张图的右上角。多页共用同一件，数量不能按页累加。'),
        ('保留关键面','金属紧固过孔与沉孔直径取 +0.10 / 0，沉深 ±0.05，另核露头。表面处理避开滑动、配合、导电及螺纹区。修去松散毛刺，复查实际厚度。'),
        ('先试配再批量','20 °C 复测并记录成品状态。电机、轴承、夹爪和相机按实物定配合面。钢架须另核承重和基础。样件不得带压或通电试撞。')],1):
        cell(q,13,50+37*n-37,185,n,a,b,36)
    q.band(207,37,200,'首件目标    /    图样注记优先','S、F、J 先核收缩')
    for j,(code,(name,txt))in enumerate(QUALITY.items()):
        y=49+19.95*j
        if j%2==0:q.rect(207,y,200,19.95,LG)
        q.text(210,y+8.5,code,14.2,R,'Mono')
        q.text(219,y+8.35,name,10.3,BK,'Bold',maxw=30)
        q.para(248.5,y+8,txt,157.,9.95,5.7,T,end=y+18.9)
    q.line(207,269,407,269,L,.3)
    q.text(207,275,'打印件的孔、定位槽和扣位以去粉、去支撑及后处理后的实配状态验收。',9.75,T)
def amounts(q,data):
    begin(q,'03    /    数量','一台工位，按一列配料','C6 为本次整站演示。KIT 含可换托具，三种配置不会一起安装。下表只统计单台模组，型材、外购件与线材另核。')
    q.band(13,37,176,'加工件    /    T13 按上限两片','型材不在此列')
    names=['一层配平','两层配平','三层配平','四层配平','低档试重','中档试重','高档试重','搬 S2 样板','搬 FIO1 样板','带盖六槽盒','三种可换托具']
    items=[r for r in data if r.zone!='10']
    vals=[]
    for i,v in enumerate(VARS):
        counts=[r.quantities[i]for r in items if r.quantities[i]]
        vals.append([v,names[i],len(counts),sum(counts)-2,sum(counts)])
    q.tbl(13,50,[39,50,24,30,33],['配置','用途','料号','不装片','含两片'],vals,10.75,10.4,em=(0,),align={2,3,4})
    q.notice(13,186,176,40,'从毛坯到成品    /    C61','C61M 是唯一打印毛坯，清粉修整后成为 C61。两份 STEP 表示先后两道工序。装箱采用 PB2L，搬板采用 PB2。KIT 给两副托框各配一根。',co=B,bg=PB)
    q.notice(13,231,176,42,'实测选厚    /    T13','按闭合安装面实测结果决定，每侧至多一片。领料表计入两片估价。不得按显示的七档样片备七套。可见 T13 单件图和 Setting.csv。')
    q.band(198,37,209,'随配置变化的图号','各列只选其一')
    changes=[r for r in items if len(set(r.quantities))>1]
    def qty(r):
        x=r.quantities
        def val(a):
            if len(set(a))==1:return str(a[0])if a[0]else'—'
            return ' / '.join(map(str,a))
        return [r.item.code,val(x[:4]),val(x[4:7]),val(x[7:9]),val(x[9:10]),val(x[10:])]
    y=q.tbl(198,50,[34,53,41,27,26,28],['图号','P11    1 至 4','试重    1 至 3','B99','C6','KIT'],[qty(r)for r in changes],8.55,9.65,em=(0,),align={1,2,3,4,5})
    q.para(198,y+9,'同一格多档时按表头顺序选数。B99 两型用量相同，搬运样板另领。试重条 P14 六根由 KIT 共用。C6 盖板上 C63 四个图案各一枚。',209,10.1,5.5,T,end=229)
    q.notice(198,234,209,39,'换版用量    /    所有配置相同','K17 保留 1 件，K17Y、K19Y、K16Y 各 1 件，K17Z 共 3 件。V07、V08 各 3 件。使用 A62Q、W01E、W30-F、R01-V 和 V02E、V03E。按本册取图，勿叠加旧图册的件数。',co=B,bg=PB)

def index_pages(q,data,ids):
    for block in range(4):
        part=data[44*block:44*(block+1)]
        begin(q,f'0{4+block}    /    目录    {block+1} / 4','按图号领图    ·    '+part[0].item.code+'   –   '+part[-1].item.code,
              '点击一行跳转至首张图。浅金底图号待确认快换接口，横线表示所选配置不需要该件。C6 和 KIT 的 T13 数量均为上限。')
        for side,a in enumerate([part[:22],part[22:]]):
            x=13+side*201;h=9.94
            def desc(r):
                p=r.item
                material=('S355J2+N'if p.metal.startswith('S355J2+N')else p.metal)
                title2=p.desc.split(' / ')[0].split(' · ')[0].replace('Φ','Ø')
                return [p.code,title2,material,p.process,*[('≤2'if p.code=='T13'else str(n)if n else'—')for n in r.quantities[-2:]],pages(ids[p.code])]
            y=q.tbl(x,37,[24,61,31,21,13,14,29],['图号','名称','材料','工艺','C6','KIT','图页'],[desc(r)for r in a],h,9.25,pad=1.6,em=(6,),align={3,4,5,6})
            for i,r in enumerate(a):
                k=r.item.code
                v=37+(i+1)*h
                if k in VENDOR:
                    q.rect(x,v,24,h,WR)
                    q.text(x+1.6,v+h*.5+9.25*.125,k,9.3,R,'Bold',maxw=21.)
                jump(q,x,v,193,h,ids[k][0])
            if y<222:
                q.notice(x,y+7,193,37,'原材按下两页汇总','型材的 C6、KIT 数量指每台需要的截段数。采购时只按母料总量计一次。方管的实物号、方向及打孔位置见对应下料表。',co=B,bg=PB)
        q.text(13,275.4,'图号按十个部位分组。由第一张图可查同件分图数。其余配置逐项用量见本册 003 与 Parts.csv。',9.5,T)
def cuts(q,a,kind,ids):
    steel=kind=='F'
    if steel:
        begin(q,'08    /    方管','四根母料分成 22 段    ·    SHS 40×40×3','S355J2H。三根 6000 和一段 600 余料。下表坐标从每根母料的毛端起量，已包含起端切除。各段孔位从截后净料的 X = 0 起量。')
    else:
        begin(q,'09    /    轨与槽','四根母料分成 18 段    ·    轨和槽分别截取','无孔 NS 35 / 7.5 一根，CD 25 一根，CD 40 两根。每根 2000。原材截面和预冲孔情况以实物为准。起点和终点都从同一毛端量起。')
    chosen=[r for r in a if r[4].startswith('F')==steel]
    names={r[0]:r[1]for r in table('support/SHS.csv')}
    cols=[47,35,36,46,30,31,31,28,28,30,52]
    vals=[[sku,key,num,names.get(num,kind2),code,x,X,n,d,b,'图 '+pages(ids[code])]for sku,key,l,num,code,x,X,n,d,b in chosen for kind2 in [key.split(' /')[0]]]
    h=8.04 if steel else 9.
    q.tbl(13,37,cols,['采购号','母料','截取号','实物号'if steel else'型材','图号','起点','终点','净长','锯耗','余长','单件图'],vals,h,9.5,em=(4,10),pad=2.,align={2,4,5,6,7,8,9,10})
    for j,r in enumerate(chosen):
        y=37+(j+1)*h;jump(q,13,y,sum(cols),h,ids[r[4]][0])
        if not j or r[1]!=chosen[j-1][1]:q.line(13,y,407,y,G,.39)
    y=37+(len(vals)+1)*h
    for i,key in enumerate(dict.fromkeys(r[1]for r in chosen)):
        x=13+100*i
        src=[r for r in chosen if r[1]==key]
        L=src[0][2]
        q.text(x,y+8.8,key+'     /     '+str(L),10.5,BK,'Bold')
        q.text(x+94,y+8.8,'余 '+str(src[-1][-1]),9.5,T,'Cn','R')
        q.rect(x,y+11,94,6,GR)
        for j,r in enumerate(src):
            a,b=r[5:7]
            q.rect(x+94*a/L,y+11,94*(b-a)/L,6,R if j%2==0 else G,WT,.17)
    if steel:
        q.notice(13,244,394,30,'先写实物号和方向，切断后再逐段确认','同长的 F02 和 F06 孔型不同。Ø6 排气孔仅穿指定一壁，Ø16.2 压套孔同轴穿两壁。位置和整体朝向查 support/SHS.csv、Drill.csv。实际锯缝、修端及原料缺陷超出预留须重新排料。')
    else:
        q.notice(13,234,394,40,'先核截面、盖口、端部和冲孔','导轨和线槽截取后将局部 X = 0 与锯切起点对应，再依单件图核孔。CR1 至 CR6 和 C81 至 C90 在 CP01 上，R02、R03 装在 R01-V 上。轨、槽上的孔位只针对底壁，线槽盖不钻孔。导轨切口须处理，清除金属屑后再安装设备。',co=B,bg=PB)
def layer_sheet(q,p,ids):
    k=p.code;front=k=='W01E'
    begin(q,('10'if front else'11')+'    /    双面','两面合图    ·    '+k,
          '正视 +Z，纸面右方 X 正，向上 Y 正。反面加工层也按此方向投影。图示颜色代表工序，十字中心作识别用。编程时用单件 STEP 和孔表。')
    q.band(13,37,266,'基准坐标    /    正反面同时显示','1 : 3.5'if front else'1 : 5')
    s=1./3.5 if front else .2
    x=145.;y=161.;P=Plan(q,x,y+150*s,s)
    (u,v,w),(U1,V1,W1)=p.limits
    P.rect(0.,150.,U1-u,V1-v,16,LG,BK,.38)
    dim(q,P(u,0)[0],P(U1,0)[0],P(0,V1)[1],-12 if front else -11,fmt(U1-u))
    vdim(q,P(0,V1)[1],P(0,v)[1],P(U1,0)[0],10.,fmt(V1-v))
    for h in p.bores:
        a,b=P(*h.position[:2]);r=h.d*s/2
        c=R if h.face=='-Z'else B if h.tap else V
        if h.cb:q.circle(a,b,h.cb*s/2,WR,R,.31)
        if h.face=='-Z':q.circle(a,b,3.23 if h.cb else 1.38,'',R,.22)
        q.circle(a,b,r,c if h.tap else WT,c,.24)
        if h.tap and r>.62:q.circle(a,b,r*.43,WT)
    axis(q,*P(0,0),'X','Y',17.,17.,BK)
    q.band(287,37,120,'1 : 1  DXF    /    图层分开','mm')
    file=OUT/'DXF'/(k+'-XY.dxf')
    meta=json.loads((OUT/'Checks.json').read_text(encoding='utf8'))
    rec,=[row for row in meta['drawings']if row['file']==file.name]
    assert rec['sha256']==sha(file)
    q.text(287,54,file.name,12.2,T,'Mono')
    y1=q.tbl(287,60,[76,19,25],['层','数量','面'],[[name,n,'反面'if name.startswith('BACK')else'贯穿']for name,n in rec['layers'].items()],9.7,9.7,em=(1,),align={1,2})
    yy=147 if front else 104
    for j,(co,text)in enumerate([(V,'绿色圆    /    直通孔'),(B,'蓝色圆    /    通牙底孔'),(R,'红色圈    /    背面加工')]):
        if not front and co==B:continue
        q.circle(289,yy+8*j,1.55,co);q.text(294,yy+8*j+1.2,text,10.6,T)
    q.para(287,yy+31,('图中 70 条轴线。63–66 在背面同轴增加 Ø8.5 沉孔，深 4.4。DXF 有 74 个圆。67–70 为外圈位 M4 通牙。'if front else
        '图中 52 条轴线。32 个通孔与底面 20 个 M4 盲孔共用 W30-F。盲孔起面 Z = −98，向 +Z 加工，Ø3.3 直壁深 8。母材厚 12，必须控制底余。'),120,10.5,5.8,T,end=209)
    q.notice(287,212,120,39,'先验方向，再翻面','原点是 J1 轴心在 XY 平面的投影。背面层与正面层同向，禁止镜像叠图。按实际翻面装夹另行转换机床坐标。',co=R,bg=WR)
    q.rect(287,258,120,15,BK)
    q.text(347,267.5,'跳到 '+k+' 单件图    '+pages(ids[k]),11.,WT,'Bold','C')
    jump(q,287,258,120,15,ids[k][0])

def links(q):
    a=q.get_links()
    return [int(v['page']) if isinstance(v['page'],str)else v['page']+1 for v in a]
def write_lists(data,idx):
    rows=[];assets=[]
    for r in data:
        p=r.item;k=p.code
        role='原材截取'if k in PROFILE else'选厚'if k=='T13'else'加工'
        rows.append([k,r.sku,role,r.zone,GROUPS[r.zone],p.desc,p.metal,p.process,r.lot,r.qclass,r.status,
            *idx[k],len(p.bores),*r.quantities,r.master,sha(ROOT/r.master)])
        for target,path in r.assets:
            f=ROOT/path
            assets.append([k,r.lot,target,path,f.stat().st_size,sha(f)])
    write(OUT/'Parts.csv','图号 采购号 类型 组 部位 名称 材料 工序 批次 目标 条件 起页 末页 孔位'.split()+list(VARS)+['主文件','SHA256'],rows)
    write(OUT/'Files.csv','图号 批次 用途 路径 字节 SHA256'.split(),assets)
    assert len({a[3]for a in assets})==len(assets)
    return len(assets)
def manifest():
    from a350.make import INPUTS
    (OUT/'Source.json').write_text(json.dumps({s:sha(OUT/s) for s in INPUTS},indent=2)+'\n',encoding='utf8',newline='\n')
def main():
    from .make_verify import parent_stock
    import fitz
    OUT.mkdir(exist_ok=True,parents=True)
    d=make();ids=section_range(d)
    stock=parent_stock(d)
    q=Sheet(PDF,TITLE,'DM')
    cover(q,d,ids);rules(q);amounts(q,d);index_pages(q,d,ids)
    for k in ('F','C'):cuts(q,stock,k,ids)
    for k in ('W01E','W30-F'):layer_sheet(q,next(r.item for r in d if r.item.code==k),ids)
    for r in d:
        k=r.item.code
        assert q.num+1==ids[k][0]
        draw(q,r)
        assert q.num==ids[k][-1]
    q.save()
    assert audit(q.path)==197
    files=write_lists(d,ids)
    with fitz.open(PDF)as f:
        assert len(f.get_toc())==len(f)
        assert [link for p in list(f)[3:7]for link in links(p)]==[ids[a.item.code][0]for a in d]
        assert [link for p in list(f)[7:9]for link in links(p)]==[ids[a[4]][0]for a in stock]
        assert all(1<=n<=len(f)for p in f for n in links(p))
        assert [*links(f[9]),*links(f[10])]==[ids[k][0]for k in ('W01E','W30-F')]
        for r in d:
            start,last=ids[r.item.code]
            for no in range(start,last+1):
                txt=f[no-1].get_text()
                assert r.master in txt and sha(ROOT/r.master)[:16]in txt and r.item.code in txt and r.sku in txt
                assert not re.search(r'(?<![A-Z0-9])(?:K16|K19|A62|W01|W30|R01|V02|V03)(?![A-Z0-9-])',txt),no
        info=dict(pdf=PDF.name,sha256=sha(PDF),pages=len(f),bookmarks=len(f.get_toc()),
            links=sum(len(links(p))for p in f),item_pages=len(f)-START+1,assets=files,
            sections=sum('断面    /'in p.get_text() for p in f),indexed=len(d),
            quality_keys=sorted(set(r.qclass for r in d)),
            labels='C6 and KIT are alternatives. T13 on request only. Profiles cut from stock.')
    (OUT/'Book.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    manifest()
    print(info)
if __name__=='__main__':
    if len(sys.argv)>1:preview(sys.argv[1:])
    else:main()
