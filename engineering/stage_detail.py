"""Companion images. All hole references point back to actual Drive solids."""
from .paper import *
from .station_order import DR,OUT,read,TMP
from .station_steps import details
from .stage_leads import scene
import json
EXTRA=details()
CUT={r[0]:r for r in read(DR/'Cut.csv')}
LINES=read(DR/'Lines.csv')
WIRE=ROOT/'wiring'
LR=(13,231)
RR=(253,154)
CAPTIONS={
    1:'标出的 CP01、CP02 为柜板支承侧。柜板尚未挂装。',
    3:'图示左侧 T1。右侧 T2 的孔对与朝向单列。',
    5:'图示 B7 至 B9。先在台外装好分体罩再固定基座。',
    12:'图示回转导槽与基座。入口主束另见局部图。',
    14:'图示肘后护瓦与前臂夹。上臂护甲单列。',
    15:'图示 K24、K26 与尾线支座。主盘接插件单列。',
    19:'图示 P0 与小口半件。V 口和两副吊夹单列。',
    26:'图示两路真空支承。电缆座按板面孔号另列。',
    28:'图示配气板。另查两块板之间的八根电缆。',
    32:'图示 T2 与管路。托住试片再按中心线找正。',
    34:'整站仅作位置识别。工具与工件处于存档姿态。'
}
def refname(r):return r[3].replace('T2-stand.','T2.').replace('T1-stand.','T1.')
def n(t):return f'{float(t):.2f}'.rstrip('0').rstrip('.')
def make(q,p,pg,nav,draw,lines,portal,local,dest):
    title,joins,kinds,refs,topics=EXTRA[pg]
    q.begin('关联工序    /    '+'   '.join(kinds),f'{pg:02}    /    '+title,
            f'局部放大    ·    对应 Blender 场景 {scene(pg):02}。第 1 帧辨认零件，第 2 帧恢复存档位置。点击下方蓝色页号返回工序。',
            '单位 mm    /    离机断能、卸压、托住重物    /    位号和线号按 Drive 版    /    示意图不作孔位放样，不证明可带载运行','C6    /    DR1')
    assert q.num==pg
    draw(q,pg,lines)
    q.band(253,37,154,'按实际装入顺序核对')
    for i,ref in enumerate(refs):
        # Re-draw the short reference tags with a fixed width and bind the
        # optional full-manual links to their actual rectangles.
        a=333+i*24.8
        q.text(a+11,43.6,dest(ref),10.05,R,'Mono','C',23)
        portal(nav,q,'REF',(a,38,a+24,45),ref)
    for j,(key,s)in enumerate(topics):
        y=50+j*33
        q.rect(253,y,154,30,LG if j!=2 else WR)
        q.text(257,y+6.7,f'{j+1:02}',11.4,G,'Mono')
        q.text(268,y+6.7,key,11.75,BK if j<2 else R,'Bold')
        q.para(257,y+13.7,s,146,10.35,5.5,T,end=y+26)
    q.text(253,152.4,'返回工序',10.8,B,'Bold')
    for j,i in enumerate(joins):
        a=274+25*j
        q.rect(a,146.6,22,8.25,PB,'',0,.7)
        q.text(a+11,152.3,f'O {i:02}',11.2,B,'Mono','C')
        local(q,nav,(a,146,a+23,155),i)
    def tab(side,title,hint,cols,head,rows,h=8.15,size=9.65,em=(0,),box=False,top=None):
        x,w=side;assert sum(cols)==w,(pg,title,sum(cols))
        y=top or(194 if side==LR else 162)
        q.band(x,y,w,title,hint)
        return q.tbl(x,y+10.3,cols,head.split(),rows,h,size,em=em,box=box,pad=1.55)
    def bolts(keys):
        return [p.screws[u]for k in keys.split()for u in p.steps[k].bolts]
    def xyz(rows):
        return [[refname(r),r[0],r[5],r[10],r[11],*[n(x)for x in r[26:29]],'']for r in rows]
    def axis(rows,desc):
        assert len(rows)==8
        tab(LR,'螺钉与接收件','牙口中心  X  /  Y  /  Z    ·    '+desc,
            [40,20,24,35,19,26,26,26,15],'位号 袋号 规格 接收件 孔 X Y Z 核',xyz(rows),7.7,9.4,box=True)
    def cut(side,keys,title,sub,h=8.05):
        cols=[34,43,43,26,27,30,28]if side==LR else[22,31,30,17,18,19,17]
        rows=[[r[0],r[1],r[2],r[3],r[7],r[5],r[6]]for r in (CUT[k]for k in keys.split())]
        tab(side,title,sub,cols,'下料号 起点 终点 根或芯 形式 预留 总长',rows,h,9.5,em=(0,6))
    def line(side,keys,title,sub,h=8.2):
        rows=[r for r in LINES if r[4]in keys.split()]
        rows.sort(key=lambda r:(r[4],r[0]))
        cols=[34,34,40,40,38,45]if side==LR else[22,23,28,28,25,28]
        tab(side,title,sub,cols,'线号 外套 A端 B端 颜色 原端标',
              [[r[0],r[4],r[2],r[3],r[7],r[8]or'—']for r in rows],h,9.5)
    def foot(y,txt):
        q.para(253,y,txt,154,9.95,5.45,T,end=275)
    if pg==35:
        axis(bolts('D2')+[r for r in bolts('D3')if r[3].startswith('T2')],'整站')
        line(RR,'D1 D2','两支检测线','含各自的回线',9.15)
        foot(247,'T2.01 至 T2.04 等同于位号 T2-stand.01 至 T2-stand.04，05 至 08 同理。孔号属于接收件。不得把 D1、D2 当作板端电源。')
    if pg==36:
        axis(bolts('B5C B6'),'整站')
        rows=[[refname(r),r[4],n(r[12]),n(r[13]),n(r[15])if r[15]else'—','']for r in bolts('B5C B6')]
        tab(RR,'夹持与名义旋入','M3 和 M8 分开领用',[27,44,20,22,26,15],'位号 料号 夹持 旋入 图孔深 核',rows,8.65,9.7,box=True)
        foot(259,'仅列名义几何。核实有效牙长、底余量和实物支承。S012 关联快换认可图，按首件状态记录。')
    if pg==37:
        cut(LR,'48-1 48-2 48-3 48-4 48-5 48-6','两排动力单芯','每一行有一根正线与一根回线，总长按每根列出',9.5)
        cut(RR,'C01-A C02-A AHLOCK AHUNLOCK AH5 AH3 AH4','主干与连续气管','按每对或每根',8.65)
        foot(251,'预留已计入所列长度。EM、SL7、SL8 按 O39 的成品线核对。五根气管的柜端和主盘端不用中间接头。')
    if pg==38:
        axis(bolts('L3'),'存档姿态')
        rws=[[refname(r),r[5],r[12],r[13],r[6],'']for r in bolts('L3')]
        tab(RR,'同臂不同侧','分别核对工具入口',[32,26,22,23,36,15],'位号 规格 夹持 旋入 工具 核',rws,8.7,9.6,box=True)
        foot(260,'上臂局部孔位按加工册。表中世界坐标随关节转动而变，不用作加工坐标。')
    if pg==39:
        line(LR,'EM','EM 八芯','整根成品 5 m，先查 MT 的针号',7.65)
        line(RR,'SL7 SL8','两条 SQ 延长线','每条 5 m',9.2)
        foot(246,'注意 SQ 原线的蓝、黑分别对应延长侧的白、绿。这里是设计映射。到货后用原装连接器逐针复核，不能只对颜色。')
    if pg==40:
        axis(bolts('HJ'),'装配位置')
        rows=read(WIRE/'Transfer/Hangers.csv')
        tab(RR,'吊夹中心与线缆方向','世界坐标',[19,18,21,21,20,30,25],
           '线口 上件 X Y Z 线角度 高度',[[k,t,n(a),n(b),n(c),n(f)+'°',n(h)]for k,t,a,b,c,e,f,h in rows],9.1)
        q.band(253,207,154,'成品线','总长含服务预留')
        for j,k in enumerate(('CAM-USB','LDR-24')):
            r=CUT[k];a=224+14*j
            q.text(253,a,k,10.5,BK,'Mono')
            q.text(280,a,r[1]+'    /    '+r[2],10.25,T,'Mono')
            q.text(346,a,r[6]+' mm',10.55,R,'Mono')
            q.text(403,a,'预留 '+r[5],10.2,BK,'Cn','R')
        foot(253,'V1 接相机，采用 H04。V2 接环光，采用 H05。表内角度从世界 +X 俯视逆时针量到线缆正方向。')
    if pg==41:
        axis(bolts('AC'),'整站')
        row=[p.screws[k]for k in p.steps['FA'].bolts]
        tab(RR,'挂板后回查','CP02    /    S110',[32,27,22,27,31,15],'位号 配件 孔 Y Z 核',
            [[r[3],r[16].replace('FIX-',''),r[11],n(r[27]),n(r[28]),'']for r in row],8.45,9.45,box=True)
        foot(258,'表内 Y、Z 为牙口世界坐标。核落座与孔号，紧固前保持两侧支承，避免背面零件受力。')
    if pg==42:
        terminals=read(WIRE/'Cabinet/X51.csv')
        rows=[];more=[]
        for k,cutrow in CUT.items():
            if not k.startswith('HA-'):continue
            a,b=[v for v in terminals if v[5]==k]
            z=[v for v in LINES if v[4]==k]
            assert len(z)==3 and a[-1]==b[-1]
            ca,cb,pe=[next(r for r in z if r[0]==tag)for tag in (a[4],b[4],a[-1])]
            assert [ca[3],cb[3]]==[a[7],b[7]]and [ca[2],cb[2]]==[a[0]+'F',b[0]+'F']
            rows.append([k,a[0],a[2],a[4],a[7],b[0],b[2],b[4],b[7],''])
            more.append([k,pe[0],pe[2],pe[3],cutrow[6],''])
        assert len(rows)==8
        tab(LR,'外侧工作芯与内侧线号','同一护套按 1、2 芯顺序列出',[29,25,21,21,28,25,21,21,27,13],
            '护套 端子 内线 外线 远端 端子 内线 外线 远端 核',rows,7.75,9.05,em=(0,3,7),box=True)
        tab(RR,'护套毛坯与保护芯','接口核对',[30,23,24,36,27,14],'护套 联结 柜端 远端 总长 核',more,8.65,9.6,em=(0,4),box=True)
        foot(259,'核原端标与两端连续性，黄绿芯按专用保护联结图处理。图示为转角路段和端侧件，不含端子内部。')
    if pg==43:
        q.band(13,194,231,'接触位置    /    从试片正面看','示意方向按存档坐标')
        import numpy as np
        with np.load(ROOT/'build/screws/c6-station.npz',allow_pickle=False)as a:
            boxes=dict(zip(a['names'].tolist(),a['bb']))
        plate=boxes['01/P03_P03']+np.array([212,-299,15])
        lo,hi=plate;cx,cy=(lo+hi)[:2]*.5
        assert max(abs(hi-lo-[64,52,1.6]))<.002
        q.rect(14,207,80,65,PB,BK,.23,1)
        q.line(54,204.5,54,275,T,.16,(1.6,.9));q.line(11,239.5,97,239.5,T,.16,(1.6,.9))
        for a in (1,2):
            low,high=boxes['01/pad-'+str(a)+'_ZP16']
            x,y,z=(low+high)*.5
            assert abs(y-cy)<.002 and abs(x-cx-(-15 if a==1 else 15))<.002
            assert abs(low[2]-hi[2]-24)<.002
            assert max(abs((high-low)[:2]-16))<.002
            u=54+(x-cx)*1.25
            q.circle(u,239.5,10.,WT,V,.35)
            q.text(u,240.8,'AT'+str(a+2),11,V,'Mono','C')
        q.text(54,216,'30',10.4,G,'Mono','C')
        q.line(35.25,218,72.75,218,G,.2)
        for u in [35.25,72.75]:q.line(u,216.5,u,225,G,.2)
        q.para(102,214,'P03 名义外形 64 × 52 × 1.6。两只 Ø16 圆仅表示吸盘外包投影，距试片短边最小 9。接触面应按实际吸盘唇口与试片翘曲重新核对。',141,10.45,5.9,BK,end=234)
        q.para(102,246,'第 1 帧将 P03 单独移到工具下方，与吸盘名义最低点相隔 24。第 2 帧 P03 回到台面。实测时不得把 24 当作压缩行程。',141,10.45,5.9,T,end=268)
        tab(RR,'离机实测','保持样片有独立支承',[62,38,38,16],'项目 AT3 AT4 核',
            [[k,'','','']for k in ['螺母锁紧标记','基准面至唇口高度','接触面印迹','独立回路标识','泄漏试验记录号','失压承托记录号']],10.6,10,box=True)
        foot(259,'试片计算质量 9.88 g。编号和实测质量另记，不能用此样片推定已达到 60 g 目标。')
    if pg==44:
        rows=read(DR/'Spurs.csv')
        tab(LR,'四条支线    /    从压点到外部尾套','最后一栏为至 300 的余量',
           [33,24,26,30,30,30,31,27],'支线 分接 末端 单芯H 单芯L 双绞段 外部 余量',
           [[*r[:3],*[n(x)for x in r[4:]]]for r in rows],9.35,10.1,em=(0,6))
        q.para(13,261,'每条另含压点到护套口 7，已计入外部长度。上图省去台下入口，按电机端标识查两路分接。第一段从 S2 至 Y11 或 Y21，末段分别到 M3 或 M5。',231,10.3,5.7,T,end=275)
        rows=[[k,CUT[k][1],CUT[k][2],CUT[k][5],CUT[k][6],'']for g in ['C01','C02']for k in [g+'-'+t for t in ('A','S1','B','S2','C')]]
        tab(RR,'柜端到末端','双绞对毛坯',[29,28,31,26,25,15],'编号 起点 终点 预留 总长 核',rows,8.9,9.8,em=(0,4),box=True)
