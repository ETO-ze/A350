"""Regenerate the A350 A3 drawing set and the part/hole index.
Example: python -m engineering.prints A61 P14   (preview to build/)
"""
import sys,hashlib
from .paper import *
from .part_data import catalog,BOOK
from .shop import ORDER,HOLD,CRIT,state,spec,SPECS,clean,main_note,remarks,SHEET,MILL
from .export import writecsv
from . import views,sections
PATH=BOOK/'A350-Parts.pdf'
def chunks(p):
    r=p.bores
    if p.code=='W01':return [r[:16],r[16:32],r[32:48],r[48:]]
    if p.code=='A21':return [r[:16],r[16:]]
    if p.code=='B03':return [r[:13],r[13:]]
    if len(r)>18:raise ValueError(p.code)
    return [r]

def title(doc,p,j,n):
    k=p.code
    title=k+'    '+p.desc.replace('Φ','Ø')
    scope=spec(p)
    doc.begin(p.group+'   /   '+f'{j}  of  {n}',title,
        f'材料   {p.metal}      ·      {p.process}      /      目标 {scope}      ·      每台 {p.count} 件      ·      单件约 {fmt(p.mass,3)} g      ·      '+state(p),
        '尺寸单位 mm    /    各图独立比例    /    坐标原点同单件 STEP    /    虚线为隐藏棱    /    工程样机')
    doc.rect(250,36,157,12,BK)
    doc.text(254,44,'成品包络',11,WT,'Bold')
    doc.text(403,44.1,'  ×  '.join(fmt(t,4)for t in p.size),12,WT,'Bold','R',107)
    for i,(x,ax) in enumerate(zip([250,302.5,355.],list('XYZ'))):
        doc.rect(x,48,52,12,PB)
        doc.text(x+3,55.8,ax,11,R,'Mono')
        doc.text(x+10,55.8,fmt(p.limits[0,i],4)+' ... '+fmt(p.limits[1,i],4),9.5,BK,'Mono',maxw=40.4)
    doc.line(250,60,407,60,L,.2)

def table(doc,p,bores):
    if bores:
        doc.text(250,67.3,'孔入口坐标    /    沿面法向的反方向进刀',10.7,R,'Bold')
        doc.text(407,67.3,f'第 {bores[0].id:02d}–{bores[-1].id:02d} 孔   ·   共 {len(p.bores)} 孔',9,T,'Bold','R',58)
        rows=[]
        for h in bores:
            op=h.tap if h.tap else ('H7'if 'H7'in h.note else '—')
            fin=(fmt(h.cb)+'×'+fmt(h.cd))if h.cb else'—'
            rows.append(['%02d'%h.id,h.face,*[fmt(i,5)for i in h.position],fmt(h.d),op,
                         ('通 'if h.kind=='通'else'盲 ')+fmt(h.depth),fin])
        y=doc.tbl(250,71,[10,10,21,21,18,13,14,23,27],['孔','面','X','Y','Z','Ø 底','末道','全径深','沉 Ø×深'],rows,
            7.0 if len(bores)>=15 else 7.7,8.75,'Mono',em=(0,),align=set(range(9)),pad=1.05,head_h=7.1)
    else:
        doc.text(250,68,'完整轮廓按 STEP    /    无另列钻孔工序',11,R,'Bold')
        y=68
    if len(bores)<=8:
        sections.draw(doc,p,250,y+4,157,207-y)
    elif y<184:
        doc.band(250,y+6,157,'首件实测记录','尺寸单位 mm',T)
        doc.tbl(250,y+13,[43,38,38,38],['测量项目','X / 1','Y / 2','Z / 3'],
                [['外廓实测','','',''],['接口基准','','',''],['关键孔位','','','']][:max(0,min(3,int((213-y-13)/8)-1))],h=8,size=9.1)
    doc.text(250,218.7,'蓝框为正法向，红框为负法向。紫框表示两侧孔位投影重合。',8.9,T,maxw=156)
    if bores:doc.text(250,223.7,'末道 M 为内螺纹。Ø 底为钻径或成孔直径。沉孔均从该行入口起算。',8.9,T,maxw=156)
    else:doc.text(250,223.7,'车削内孔、通槽与开口随轮廓成形。剖面斜线为保留材料。',8.9,T,maxw=156)
def footer(doc,p,bores):
    k=p.code;sc=spec(p);group,generic=SPECS[sc]
    doc.band(13,228,230,'技术要求与配作','图样 '+k+'   /   '+group)
    lines=[clean(p.note),clean(main_note(p))]
    y=241.4
    for line in filter(None,lines):
        y=doc.para(13,y,line,229,10.25,5.85,BK,end=258.9)
        y+=.8
    doc.line(13,263,243,263,GR,.21)
    doc.text(13,269.4,p.rel,10.25,BK,'Mono',maxw=153)
    doc.text(243,269.4,'STEP    '+p.key[:16],9.5,T,'Mono','R')
    if k in SHEET|MILL:
        msg='1:1 轮廓     mechanical/Profiles/'+('Sheet/'if k in SHEET else 'Turn/')+k+'.dxf'
    elif k=='W30':msg='1:1 钻模     wiring/Cell/Bench/W30.dxf'
    elif p.process in ('SLS','FDM')and not k.startswith('G-'):msg='打印网格     '+str(p.file.parent.parent.relative_to(ROOT).as_posix())+'/STL/'+k+'.stl'
    else:msg='按配套三维数据编程。公差与末道工艺按本页和总则，禁止按 PDF 图长配作。'
    doc.text(13,275.1,msg,9.15,T,maxw=229)
    doc.band(250,228,157,'工序提示与验收','目标 '+sc,R if k in HOLD else T)
    y=241.5
    notes=([('01–12','按 W21-01 至 W21-12 编号穿装 12 根支柱。'),('13–16','依次为 P0、D1、D2 和 V 的桌面穿线孔。')]if k=='W30'else remarks(bores))
    if notes:
        for ids,v in notes:
            doc.text(250,y,ids,9.2,R,'Bold',maxw=20)
            y=doc.para(272.2,y,v,134.6,9.5,5.35,T,end=274.)
    if k in HOLD and y<=265.:
        y=doc.para(250,y,'快换配合尺寸待原厂认可。核实安装高度与管线后再投料。',157,9.45,5.2,R,'Bold',end=274.)
    if y<=264.:
        y=doc.para(250,y,generic,157,9.45,5.2,T,end=274.9)
    if y<=270.9:
        doc.line(250,269.1,407,269.1,GR,.2)
        doc.text(250,275.1,'首件号   ______________       实测人   ______________       日期   ______________',8.8,T,maxw=156)
def page(doc,p,bores,j,n):
    title(doc,p,j,n)
    for k,b in views.arrange(p).items():views.view(doc,p,k,b,bores)
    table(doc,p,bores);footer(doc,p,bores)
def front(s,data):
    s.begin('加工总则   /   01','A350    自制件与接口图册','六轴分拣工作站    /    机械臂、工具、台架、控制盒、接线板与可选试重工装',
            '样机首件    /    单位 mm    /    每个图号均配独立 STEP    /    配合以实测和原厂认可图为准')
    k=len(data);m=sum(len(p.bores)for p in data.values())
    for x,label,value in [(13,'单件图号',k),(113,'零件图页',sum(len(chunks(p))for p in data.values())),(213,'独立孔位',m),(313,'等厚轮廓 DXF',len(SHEET|MILL))]:
        s.rect(x,37,94,22,PB)
        s.text(x+5,51,label,12,T,'Bold')
        s.text(x+89,53,value,25,R,'Mono','R')
    s.band(13,67,189,'领图与加工','02–03 可点页码')
    steps=[
     ('01','配套交付','确认图号、版次和本页所列单位。单件 STEP 负责三维轮廓和工位基准。孔坐标、末道螺纹、配合与技术要求随图使用。不得直接把攻丝底孔当作成品孔。'),
     ('02','找正与翻面','视图按单件坐标显示。上边均为纵轴正向，右边为横轴正向。用包络最小值换算毛坯坐标。圆盘按中心及孔群相位找正。正反面以同一坐标转台或销孔转序。'),
     ('03','先确认实物','配对首件须对照实物电机、轴承、相机与执行件。红色待快换件先确认 ATI 图纸和装配高度，连同受影响的支座、安装孔和线缆一起更新。'),
     ('04','识读剖面和孔表','轴测与断面仅示形。圆柱内孔、窗口、通槽和铣削型腔按 STEP 编程。孔表坐标为入口圆心，沿外法向反向下刀。通孔深度为轴向总长，已含沉孔。'),
     ('05','首件与交接','总则为试制目标。单件标注、配合要求、供方图优先。去毛刺后查包络、孔中心、台阶和叠装；记录实重与偏差。附表按单个零件列孔数，多件同图照做。')]
    for i,(n,t,b)in enumerate(steps):
        y=79+i*32.6
        s.text(13,y+4.8,n,14,G,'Mono')
        s.text(26,y+4.8,t,11.3,BK,'Bold')
        s.para(26,y+11.5,clean(b),175,10.,5.65,T,end=y+29.5)
    s.notice(13,245,189,29,'质量和数量','数量为每套样机用量。P14–P16 按配置搭配。W30 是台架接口样板，须另核承载。打印件质量按实体估算，实际取决于工艺。',size=9.7)
    s.band(211,67,196,'首件质量目标','20 °C 复测')
    for i,(key,(t,n)) in enumerate(SPECS.items()):
        y=78.5+17.2*i
        if i%2==0:s.rect(211,y,196,17.2,LG)
        s.text(214,y+7.3,key,13.5,R,'Mono')
        s.text(222,y+7.1,t,10.1,BK,'Bold')
        s.para(248,y+6.5,n,156,9.55,5.25,T,end=y+15)
    s.band(211,223,196,'孔、螺纹和表面处理','单件标注优先',T)
    s.para(211,236,'金属圆形螺钉过孔、沉孔直径 +0.10/0。沉孔深 ±0.05 并验实际露头。未注公制粗牙内螺纹按 6H，配合销孔按标注铰削。盲孔深含全径，不另给钻尖余量。用平底工艺加工，未核孔底厚度不得补深。',195.8,10,5.8,BK,end=253.7)
    s.para(211,259,'去除可脱落毛刺，普通锐边轻倒钝。配合面、轴承座、滑动面、导电面、螺纹和定位孔遮蔽。尺寸按表面处理后验收。薄件复查翘曲，开槽不夹线。',195.8,10,5.8,T,end=274.)
def index(s,partlist,pageids,num):
    s.begin('图号目录   /   0'+str(num+1),'按装配顺序领图    /    '+('机械臂与工具'if num==1 else'托片、台架与电控'),
       '右侧页码可在 PDF 阅读器中直接跳转。红色图号待快换确认。孔数按单件统计，数量为一台工作站需要的件数。')
    for side in range(2):
        x=13+201*side
        items=partlist[25*side:25*(side+1)]
        vals=[]
        for p in items:
            a,b=pageids[p.code]
            vals.append([''if p.code in HOLD else p.code,p.desc.replace('Φ','Ø'),p.metal,p.process,p.count,len(p.bores),str(a)if a==b else f'{a}–{b}'])
        cols=[17,79,27,19,14,14,23]
        s.tbl(x,37,cols,['图号','零件','材料','工序','件','孔','图页'],vals,h=9.12,size=9.25,pad=2,align={4,5,6},em=(6,))
        for row,p in enumerate(items):
            y=37+(row+1)*9.12
            if p.code in HOLD:
                s.rect(x,y,17,9.12,WR);s.text(x+2,y+5.7,p.code,9.25,R,'Bold')
            s.c.linkRect('',f'page{pageids[p.code][0]}',(x*U,(s.H-y-9.12)*U,(x+193)*U,(s.H-y)*U),relative=0,thickness=0)
def build(only=()):
    items=catalog(only)
    if not only:assert set(ORDER)==set(items) and len(ORDER)==len(items)
    target=ROOT/'build'/'pages.pdf' if only else PATH
    s=Sheet(target,'自制件与接口图册   /   A350','M')
    pages={};start=4
    ordered=[items[a]for a in ORDER if a in items]
    for p in ordered:
        last=start+len(chunks(p))-1
        pages[p.code]=(start,last)
        start=last+1
    if not only:
        front(s,items)
        index(s,ordered[:50],pages,1)
        index(s,ordered[50:],pages,2)
    rows=[]
    for p in ordered:
        a,b=pages[p.code]
        if not only:assert a==s.num+1
        sets=chunks(p)
        for j,g in enumerate(sets):
            page(s,p,g,j+1,len(sets))
        rows.append([p.code,p.desc,a,b,p.count,p.process,p.metal,spec(p),state(p),*map(fmt,p.size),
                     len(p.bores),p.mass,p.rel,p.key])
    s.save()
    n=audit(target)
    if not only:
        assert n==start-1
        writecsv(BOOK/'Index.csv','零件 图名 起页 末页 数量 工序 材料 目标 状态 X_mm Y_mm Z_mm 独立孔数 估重_g 单件STEP SHA256'.split(),rows)
    return s
if __name__=='__main__':build(sys.argv[1:])
