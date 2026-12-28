"""A3 traveller for the five trunk spans. All positions in the station frame."""
import json,math
import fitz
from .paper import Sheet,ROOT,U,R,WT,BK,B,V,LG,L,T,GR,PB,WR,read,audit
from .b99_book import link
from .comb import rgb
from .flex_pack import D,profile
from .strand_marks import marks
BOOK=D/'A350-Strands.pdf'
FOOT='冷态样件    /    电气及气源断开、锁定并卸压，支稳重力件    /    只用 Cut.csv 备料    /    尺寸 mm'
def rows(k):return read(D/(k+'.csv'))
def record(k):return json.loads((D/(k+'.json')).read_bytes())
def get(k):return {a[0]:a for a in rows(k)}
def cylinder(k):return k[:3] if k.startswith(('C01','C02'))else k
def heading(q,n,title,desc):
    q.begin('机上主线   /   '+str(n).zfill(2),title,desc,FOOT,'Q1-C    /    K26-3')
    link(q,13,11,45,26,1)
    link(q,315,11,407,27,n+1 if n!=7 else 1)
def photo(q,name,x,y,w,h,info=()):
    key='Strand'+name
    a,b,c,d=q.img(key+'.png',x,y,w,h)
    views=json.loads((ROOT/'blender'/'A350-Strands-Checks.json').read_bytes())['projected_marks'][key]
    for k,lab,dx,dy in info:
        u,v=views[k]
        i=a+u*c;j=b+v*d
        m=i+dx;n=j+dy
        assert x+4<m<x+w-4 and y+4<n<y+h-4,(key,k,m,n)
        q.line(i,j,m,n,WT,1.0);q.line(i,j,m,n,R,.46)
        q.circle(i,j,1.5,WT,R,.52);q.circle(i,j,.53,R)
        q.circle(m,n,4.05,R,WT,.35);q.text(m,n+1.45,lab,11.2,WT,'Mono','C',6.)
def facts(q,x,y,w,k,msg,limit):
    q.text(x,y,k,12.3,BK,'Bold',maxw=w)
    return q.para(x,y+7,msg,w,10.2,5.65,T,end=limit)
def intro(q):
    heading(q,1,'先找六个截面，再按线号从台面追到手腕','T1 携 C6 模拟件离开料座 32 mm。图中圆点为三维位置投影，部分点位会被外壳遮挡。')
    photo(q,'Arm',13,37,244,203.4,[('A+','A',25,2),('B+','B',26,-11),('C+','C',25,6),
         ('D+','D',-17,-14),('E+','E',-22,5),('F-','F',-7,23)])
    q.rect(13,242.4,244,11.5,BK)
    q.text(18,250.15,'A    穿台后',11,WT,'Bold')
    for x,t in [(55,'B    肩侧'),(96,'C    上臂'),(135,'D    K16'),(177,'E    腕前'),(218,'F    K26')]:
        q.text(x,250.15,t,11,WT,'Bold')
    q.para(13,262,'图中展示主线、两端参考线和 T1 引线。各电机尾线和压接件需单独试配。所有线材颜色均为识别辅助，端点按线号和针位复核。',244,10.2,end=274)
    x=265;w=142
    q.band(x,37,w,'翻页查工序','点击右栏跳转')
    nav=[('沿线找点','21 个标记、参考轴及过渡区'),('确认朝向','5 组剖面，按 +u 和 +v 识别'),
         ('核对线号','22 条轨迹、76 个分段和备料号'),('先查擦碰','肘部、K16、腕部等 13 处'),
         ('分支与试配','四个 CAN 分接点、余量及停工条件'),('手填实测','27 组外径、误差及偏移记录')]
    for i,(t,note)in enumerate(nav,2):
        y=49+(i-2)*18
        q.rect(x,y,w,16,LG)
        q.text(x+4,y+10.65,f'{i:02}',15,R,'Mono')
        q.text(x+18,y+10.45,t,11.8,BK,'Bold')
        q.text(x+139,y+10.2,note,9.8,T,'Cn','R',89)
        link(q,x,y,x+w,y+16,i)
    q.band(x,164,w,'叠合前先隐藏五个束径包络','保持绝对坐标',B)
    q.para(x,180,'打开 Q1-C 总装，隐藏第 02 组的 P1 至 P5，再插入 A350-Strands.step，平移和转角均为零。穿台段 P0 和手腕分线保持原位。第五页给出复查点。',w,10.55,5.85,T,end=201)
    q.notice(x,208,w,62,'本册覆盖到哪里',
        'CAD 给每根气管、每根动力线和每组带护套的线路一个实体。每组 CAN 按绞对的外廓表示。Y12 和 Y21 的贴合端面代表线号转换。实物三通、热缩管、接头和快换承压件须另核空间。\n量产外形、耐弯寿命及带载工作均须实测。',size=10.3)

def places(q):
    heading(q,2,'把标记转到线束上','A 至 F 标出五段的边界。每一段从零计里程，负号为上一段出口，正号为下一段入口。角度按各夹具局部基准读取。')
    dat=rows('StrandMarks')
    axes=rows('StrandAxes')
    clock=get('Reclock')
    fixed=['P1','P2','P3','P4','P5']
    assert len(dat)==21 and [r[0]for r in axes]==fixed
    q.band(13,37,216,'回到 W01 台面基准读中心坐标','见 StrandMarks.csv')
    def n(x):return f'{float(x):.2f}'
    used=[[k,t,n(s),note,*map(n,o[:3])]for k,t,s,note,role,*o in dat]
    q.tbl(13,48,[23,19,33,53,29,30,29],['点号','分段','束轴里程','工位','中心 X','中心 Y','中心 Z'],used,h=8.6,size=10.4,font='Mono',em=(0,),align=(1,2,4,5,6))
    q.notice(13,244,216,29,'先找正方向',
      '中心坐标用于定位。具体线位取中心加 u、v 两个方向上的偏移。图面从腕侧看向台面来线，前进切向 t 垂直纸面指向读者。用 CSV 的单位向量核对，避免翻面。',co=B,bg=PB,size=10.2)
    x=237;w=170
    q.band(x,37,w,'绕线方向及束径','入口 / 出口角度 °',B)
    q.tbl(x,48,[20,20,32,32,34,32],['段','外径','轴长','最小 R','入口','出口'],
        [[k,d,n(s),n(rad),*clock[k][1:]] for k,d,s,rad,*_ in axes],
        h=9.3,size=10.5,font='Mono',align=(1,2,3,4,5),em=(0,))
    photo(q,'Roll',x,110,170,109.7,[('A+','A',22,-6),('B+','B',20,-14),('BD','BD',-18,-12)])
    facts(q,x,230,w,'一条连续标线随弯曲走',
        'P1 至 P3 的端面零角取各端关节架 +Z。P4 从 +Z 过渡到 +Y。P5 取 +Y。沿 t 按右手定则旋转 +v。保持 P5 末段 205 的既有标线。不要把两端角度直接相减当作拧线量。',272)

def section(q,x,y,w,ix,title,desc,tone):
    q.rect(x,y,w,109,LG)
    q.text(x+4,y+7.7,title,11.5,tone,'Bold',maxw=w-8)
    q.text(x+4,y+14.4,desc,9.4,T,maxw=w-8)
    d=(22.,20.4,19.2,19.2,16.8,16.8,16.8)[ix]
    z=37.5/(d*.5)
    cx=x+w*.5;cy=y+62.
    q.circle(cx,cy,37.5,WT,BK,.39)
    q.line(cx-37.5,cy,cx+40,cy,L,.19,(1,1))
    q.line(cx,cy+37.5,cx,cy-40,L,.19,(1,1))
    q.text(cx+42,cy+1.15,'+u',9.8,B,'Mono')
    q.text(cx,cy-41.4,'+v',9.8,B,'Mono','C')
    for k,(u,v,dim)in profile(ix).items():
        a=cx+z*u;b=cy-z*v;r=dim*z*.5
        color=rgb(k)
        lab=k[-2:]if k.startswith('AX-')else {'AHLOCK':'LK','AHUNLOCK':'UL'}.get(k,k)
        q.circle(a,b,r,color,BK,.15)
        wt=lab not in ('LK','AH3','SL8')
        q.text(a,b+1.06,lab,8.75,WT if wt else BK,'Mono','C',2*r-.85)
    q.text(cx,y+105.35,f'{len(profile(ix))} 路    /    束径 {d:.1f}',9.35,BK,'Bold','C')
def profiles(q):
    heading(q,3,'按五种截面排线，先辨认朝向','截面放大示意。面对来线看时，+u 向右，+v 向上。轴向由台面指向腕部。截面中心与角度读第 2 页。')
    for j,v in enumerate([(0,'A+   /   肩侧入口','B+ 同排，外圈缩至 20.4',R),
             (2,'C+   /   上臂入口','B1 至 B2 之间完成第一次换位',B),
             (3,'D−   /   K16 进线','肘端分线后，C1 至 C2 换位',V),
             (4,'D+ 至 E   /   K16 出线','从 K16 留出 M5 与 M6 的线',R),
             (6,'F   /   K26 出线','E1 至 E2 展开，接入腕部分线',B)]):
        section(q,13+133*(j%3),37+115*(j//3),128,*v)
    x=279;w=128
    q.band(x,152,w,'读线号','按端号验线',V)
    q.tbl(x,164,[35,93],['图中','线号或含义'],[
        ('03 至 12','AX-03 至 AX-12，动力单芯'),('C01 / C02','每个圆表示一组 CAN 绞对'),('LK / UL','AHLOCK 锁合 / AHUNLOCK 解锁'),
        ('SL7 / SL8','解锁确认 / 锁合确认'),('AH3/4/5','末端工具气管 3、4、5'),('EM','工具电气主线')],h=8.45,size=9.45,em=(0,))
    q.notice(x,229,w,33,'先排练一段非工作样条',
        '外圈给出布置边界。装配中容许线材相对滑动。不要在活动弯内加硬梳、挤压接头或将束带勒紧。',size=9.7)
    q.text(13,272,'B+ 在 P2 内先分出 03、04。颜色仅供找线。动力线按双端编号配对。精确 u、v 值读 Sections.csv，P0 另读穿台图。',10,T)

def lengths(q):
    heading(q,4,'逐根对号，按整站表备料','本页 P1 至 P5 列为参考姿态下该线在段内的弧长，空格表示没有进入。备料含整根的其余部分及预留，禁止按分段裁剪。')
    cuts=get('Cut');slist=get('StrandList');parts=rows('StrandStations')
    z={(i,a):float(v[-1])for i,a,*v in parts}
    assert len(z)==len(parts)==76 and len(slist)==22
    def n(v):return f'{float(v):.1f}'if v else ''
    out=[]
    for i,r in enumerate(rows('TrunkRecord')):
        k=r[0]
        if k not in slist:continue
        line=slist[k]
        t=cuts[line[1]]
        pieces=[z.get((k,'P'+str(a)))for a in range(1,6)]
        assert abs(sum(v or 0. for v in pieces)-float(line[4]))<.02 and line[1]==r[1]
        out.append([k,line[1],line[3],*map(n,pieces),n(line[4]),f'{math.floor(float(line[5])*100)/100:.2f}',t[8],t[9]])
    assert len(out)==22
    q.tbl(13,38,[38,42,22,31,31,31,30,31,38,34,40,26],
        ['     段名','下料号','外径','P1','P2','P3','P4','P5','轨迹总长','R 下界','每根备料','形式'],
        [['     '+a,*b]for a,*b in out],h=8.09,size=10.2,font='Mono',em=(10,),align=range(2,12))
    for i,r in enumerate(out):
        q.rect(15.5,38+(i+1.5)*8.09-1.75,3.5,3.5,rgb(cylinder(r[0])))
    y=232
    for x,label,note in [(13,'同一备料号内分红黑两根','如 48-3 对应 AX-05 和 AX-06。每根取 2800。表内段长已计入备料，末端修形前先核实支线走法。'),
        (146,'CAN 保留绞距','C01-B 在 P0 已开始，C01-C 延至 M3。C02-B 到 Y22 为止。每段起点在第 6 页，按 Cut.csv 核对电气端号。'),
        (279,'成品线整根保留','EM、SL7、SL8 各保留 5 m。余线放在柜内指定位置。原厂开关短线 QSL7、QSL8 单列，禁止截短。')]:
        q.notice(x,y,128,40,label,note,co=B if x==146 else R,bg=PB if x==146 else WR,size=9.8)

def tight(q):
    heading(q,5,'先查肘部，再查夹口和腕部','图中编号对应表内序号。给出外皮上一个接近点的 W01 坐标，定位时还应核对相邻区域。投影穿过遮挡件。')
    row=rows('StrandTight')
    cfg=record('StrandShell')
    assert len(row)==cfg['below_cap']==13 and cfg['pairs']==11264
    photo(q,'Elbow',13,37,164,105.1,[('T1','01',22,-13),('T10','10',-23,-8)])
    photo(q,'Upper',13,149,164,106,[('T3','03',-12,-16),('T4','04',20,-10),('T9','09',17,-9)])
    q.text(13,264.5,'01、02 同查肘关节壳体，03 至 08 查 K15 与 K16。',10,BK,'Bold')
    q.text(13,271,'若护套擦亮、硬折、拉紧或松脱，停止装配并调整线位。',9.8,R)
    x=185;w=222
    q.band(x,37,w,'对照装配坐标找接近处','由小到大排列')
    def f(z):return f'{float(z):.2f}'
    def out(r,i):
        k,j,_,s,low,hi,*p=r
        return [f'{i:02}',k,j,f(s),*map(f,p[:3]),f'{math.floor(float(low)*1000)/1000:.3f}',f'{math.ceil(float(hi)*1000)/1000:.3f}']
    q.tbl(x,48,[14,27,25,31,28,24,25,24,24],['序','线号','零件','线弧参量','X','Y','Z','下界','上界'],
        [out(a,i)for i,a in enumerate(row,1)],h=8.35,size=9.9,font='Mono',align=(0,3,4,5,6,7,8),em=(0,))
    q.notice(x,171,w,35,'如何理解第一行',
        'AX-06 的模型外皮与 J3S 的最短距离在 1.019 至 1.030 之间。上界取 STEP 表面一点到实体的距离并向外取整。下界按控制点、半径和 CAD 测距保守估计。线弧参量沿本册实体从零起算。',co=B,bg=PB,size=10.15)
    facts(q,x,218,w,'实配时要扣掉的余量',
        '主线 22 件与 512 个刚件逐一比较。表中只列计算下界小于 1.80 的位置。护套、扎带头、接头、支线及装配偏差另外核对。M01 只标出轴向位置。动态动作须再查线束摆动与关节极限。',245)
    q.para(x,253,'外皮和邻近实体的两组三维坐标见 StrandTight.csv。线与线之间的静态下界另查 StrandGaps.csv。不同工况的最紧位置可能不同。',w,10.,5.65,T,end=273)

def bench(q):
    heading(q,6,'从 Y11 追到末端，先用余料排练分支','以实物连接器为准。四个 Y 点的 CAN H 和 L 分开压接、错位并单独绝缘。圆点仅标线路投影，尚未计入三通及其防护空间。')
    q.band(13,37,212,'按拓扑找两条总线','电机端不能互换')
    lookup=get('Cut')
    rows_=[]
    for key,cut,point,limit in [('Y11','C01-A','P0  /  370','C01-B'),('Y12','C01-B','P2  /  98.7','C01-C'),
              ('Y21','C02-A','P3  /  349','C02-B'),('Y22','C02-B','P3  /  末端','C02-C')]:
        head=lookup[cut];stub=cut[:4]+'S'+key[-1];b=lookup[stub];a=lookup[limit]
        assert head[2]==a[1]==b[1]==key
        rows_.append([key,point,cut,limit,a[2],stub,b[2]])
    q.tbl(13,48,[20,39,31,32,26,37,27],['分接','分段 / 里程','来线','续线','下站','支线','支线端'],rows_,h=9.5,size=10.3,em=(0,),align=(4,6))
    q.notice(13,101,212,34,'M5 是第二路的末端，M6 接在支线上',
       '第一路从 S2.J14 经 Y11、Y12 到 M3，第二路从 S2.J16 经 Y21、Y22 到 M5。核实原装终端后再配末端电阻。M2D 对线外径上限 2.10，单独核对。',co=B,bg=PB,size=10.2)
    photo(q,'Fan',13,142,185,127.6,[('E+','E',22,4),('F-','F',-21,-6),('T11','11',18,6)])
    q.text(205,263,'腕端试样',10,B,'Bold','L',20,90)
    q.text(213,263,'K26    /    见 Q1-C 整站装配册',10,T,'Cn','L',96,90)
    x=233;w=174
    q.band(x,37,w,'冷态试配顺序','未压端子前')
    notes=[('01    先确定线径和允许弯曲半径',
        '实测线材、外编织层和护套最大尺寸，记录规格书、批次和测具。用短余料排练分接。核对压接外形、剥线区、引出方向和弯曲余量。'),
      ('02    用可移标记标出换位区',
        'P0 的 AX-01 和 AX-02 在 370 分出，余线去 A。经 BV 分出 AX-03 和 AX-04。C3 分出 AX-05 和 AX-06，C4 分出 AX-07 和 AX-08。'),
      ('03    D 处分清两组电机线',
        'AX-09 和 AX-10 去 M5，AX-11 和 AX-12 去 M6。两组动力线和一组 CAN 在此离开。余下八路保持朝向，通过 P4、P5 到 K26。'),
      ('04    开夹复查，再转移实测数据',
        '检查线材有无挤扁、缺口和拔脱。按第 7 页把外径和中心偏移转到 TrunkBatch.json。活动弯及夹口的滑移另按 Q1-C 工位册记录。')]
    for j,(title,body)in enumerate(notes):facts(q,x,56+j*42,w,title,body,91+j*42)
    q.notice(x,223,w,48,'满足图上距离，仍需独立复核分支',
      '本站主线只做到分支投影处。若接头占据弯曲区、支线牵扯线束、原装插头不能穿过或分支无法固定，停止最终修剪和压接。修正后重算长度，再复查全行程。',size=10.1)

def blank(q):
    heading(q,7,'线材批次与成形偏差记录','取全长实测的最大读数，另填单侧不确定度及中心偏差上界。下限、平均或样例值不能代替实测。测点资料另附编号。')
    for x,k,w in [(13,'工单 / 批次',85),(106,'量具 / 校准号',80),(194,'P0 包覆厚度上界',76),(277,'活动包覆厚度上界',77),(361,'页次',46)]:
        g=q.text(x,42.3,k,10.1,BK,'Bold')
        q.line(x+g+2,43,x+w,43,L,.28)
    record=rows('TrunkRecord')
    assert len(record)==27
    cols=[31,39,33,47,44,41,85,36,38];assert sum(cols)==394
    y=q.tbl(13,49,cols,['组号','来源','模型上限','最大外径','单侧不确定度','中心偏差上界','测点或证据编号','记录人','日期'],record,h=7.14,size=9.8,font='Mono',em=(0,),align=(2,))
    x=13
    for dx in cols:
        q.line(x,56.14,x,y,L,.15);x+=dx
    q.line(x,56.14,x,y,L,.15)
    q.text(13,258,'最大读数加单侧不确定度应不高于模型上限。P0 和活动段的包覆上界按径向单侧填。原开关短线两根分别记录。',10.5,BK,'Bold')
    q.text(13,266,'python -m a350 fit-loom --trunk --batch build/first-article/TrunkBatch.json',10.8,B,'Mono')
    q.text(13,274,'保留空表版本与图纸标识。命令只查几何余量。终端、压接、护套、开夹滑移及整站实测另记。',9.6,T)
    q.text(284,258,'复核',10,BK,'Bold')
    q.line(295,259,335,259,L,.27)
    q.text(344,258,'日期',10,BK,'Bold')
    q.line(355,259,407,259,L,.27)
    q.text(284,270,'异常及处置附件',10,BK,'Bold')
    q.line(314,271,407,271,L,.27)

def main():
    marks()
    q=Sheet(BOOK,'Q1-C   /   主线试配与近距位置','WS')
    for fn in [intro,places,profiles,lengths,tight,bench,blank]:fn(q)
    q.save()
    with fitz.open(BOOK)as d:
        d.rewrite_images(quality=93)
        b=d.tobytes(garbage=4,deflate=True,no_new_id=True)
    BOOK.write_bytes(b)
    assert audit(BOOK)==7
    with fitz.open(BOOK)as d:
        assert len(d.get_toc())==7
        for i,p in enumerate(d):
            links={int(x['page'])-1 if isinstance(x['page'],str)else x['page']for x in p.get_links()}
            assert 0 in links and (i+1)%7 in links and min(links)>=0 and max(links)<7
            if i==0:assert links==set(range(7))
        record=[v[0]for v in rows('TrunkRecord')]
        obs=[w[4]for w in d[6].get_text('words')if 15.3<w[0]/U<15.5 and 56.2<w[1]/U<249.]
        assert obs==record,obs
        for k in get('StrandList'):
            assert k in d[3].get_text()
        print('WS checked 7 pages, links, 22 runs and 27 witness rows')
if __name__=='__main__':main()
