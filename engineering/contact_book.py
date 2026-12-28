"""The same CR4 diagrams are bound into the cabinet and Q1-C shop travellers."""
import math,json
from .paper import R,B,T,BK,G,V,PB,WT,WR,GR,LG,L,read
from .cabinet_layout import DEST
from .b99_book import link
FOOT='CP01    /    所有电源和气源锁定隔离，卸压，支稳重力件    /    功能联锁无安全等级    /    仅工程试样'
def heads(q,n,title,desc,first):
    q.begin('CR4   /   0'+str(n),title,desc,FOOT,'CR4 · R2')
    link(q,13,11,45,26,1)
    link(q,327,10,407,27,first+n if n!=3 else first)
def ordered(q,x,y,w,name,desc,c):
    q.rect(x,y,w,11.5,PB if c==B else WR)
    q.text(x+3,y+7.45,name,11.6,c,'Bold')
    q.text(x+w-3,y+7.4,desc,10,T,'Cn','R',w*.65)
def switch(q,x,y,code,nc=False):
    q.line(x-10,y,x-5,y,T,.5)
    q.line(x+5,y,x+10,y,T,.5)
    for u,l in [(x-5,'11'),(x+5,'12'if nc else '14')]:
        q.circle(u,y,.95,WT,BK,.5)
        q.text(u,y+6.1,l,8.3,BK,'Mono','C')
    q.line(x-4.15,y,x+5,y if nc else y-4.5,BK,.65)
    if nc:q.line(x+5.7,y-3.3,x+5.7,y-.75,BK,.5)
    q.text(x,y-7.3,code,10.7,BK,'Mono','C')
def mark(q,x,y,port,color=BK):
    q.circle(x,y,.95,color);q.text(x,y-3.7,port,9.4,color,'Mono','C')
def label(q,x,y,t,n=''):
    q.text(x,y-1.7,t,8.15,T,'Mono','C')
    if n:q.text(x,y+5.65,n,9.05,T,'Cn','C')
def resistor(q,x,y,i,c):
    q.line(x,y,x,y+5.4,c,.45)
    q.rect(x-2.1,y+5.4,4.2,11,WT,c,.5)
    q.line(x,y+16.4,x,y+22,c,.45)
    q.text(x+5,y+10.8,'RW'+i,10.2,c,'Mono')
    q.text(x+5,y+16.1,'1.50 kΩ'if i=='8'else '1.00 kΩ',9.4,BK)
def first_page(q,first):
    heads(q,1,'CR4    /    工具电源与灯控触发分别并联负载',
          '面向 CP01。看清 RW8 和 RW4 的阻值标记。下图的 P、M 和第 1、2 孔是本机编号，须在离机状态验证端子内连，并按原厂图复核极性。',first)
    x=209;w=198
    q.img('CabinetRelay.png',13,37,186,134)
    q.text(13,178,'正面安装示意    /    蓝色 RW4 和红色 RW8 为区分标记，插头本身无互锁',9.7,T)
    q.tbl(13,184,[31,39,34,82],['位置','导轨中心 U','端子','配套件'],[
        ['RW8','917.4','3210208','RP8 插头 3036796，装 RR8'],
        ['RW4','941.4','3210208','RP4 插头 3036796，装 RR4'],
        ['RE8、RE4','921.1 / 945.1','3038590','两片端盖，开口侧贴装，核配套'],
        ['CS10、11','见 DIN.csv','3022276','两组各装左右端挡，独立散热'],
        ['继电器','964.6 至 989.4','2966171','KY1、KY2、K8、KX、K4 同料号']],9.35,10.25,em=(0,))
    q.notice(13,246,186,28,'禁止在 TG 中间插入接通片或导线',
        '每块端子上侧 P1 与 P2 相通，下侧 M1 与 M2 相通。中间只能插配好电阻的 P-CO。拔掉它之后两侧之间必须开路。',size=9.65)
    ordered(q,x,37,w,'RW8    /    工具电源','只在锁到且无解锁命令时接通',R)
    y=68
    mark(q,224,y,'X41.07',R)
    q.line(224,y,252,y,R,.48);label(q,239,y,'TX-25')
    switch(q,262,y,'K8')
    q.line(272,y,292,y,R,.48);label(q,282,y,'VL-12')
    switch(q,302,y,'KX',True)
    q.line(312,y,388,y,R,.48);label(q,322,y,'VL-13')
    mark(q,337,y,'BT.1',R)
    q.circle(351,y,.91,R);mark(q,388,y,'MT.1/3/5',R)
    label(q,368,y,'VL-14..16')
    q.text(346.5,y+6,'BT.5',8.8,R,'Mono','R')
    resistor(q,351,y,'8',R)
    q.line(351,y+22,226,y+22,T,.45);q.circle(351,y+22,.84,R)
    q.text(346,y+18.4,'M1',8.5,R,'Mono','R')
    q.text(356,y+5,'P1  /  VL-19',8.5,R,'Mono')
    q.text(297,y+19,'VL-20',8.9,T,'Mono','C')
    mark(q,226,y+22,'B0.11')
    q.para(x+1,99,'K8 取常开 11–14，KX 取常闭 11–12。VL-19 只从 BT.5 接到 RW8.P1。RW8.M1 只回 B0.11。P2、M2 分别封护。BT.2、.3、.4 仍按原序接工具盘。',w-2,10.35,6,T,end=117)
    ordered(q,x,120,w,'RW4    /    灯控触发','只切换第一通道的触发输入',B)
    y=151
    mark(q,226,y,'DC12.OUT+',B)
    q.line(226,y,260,y,B,.48);label(q,243,y,'LT-01')
    switch(q,270,y,'K4')
    q.line(280,y,387,y,B,.48);label(q,297,y,'LT-02')
    q.line(226,y+22,387,y+22,T,.45)
    mark(q,226,y+22,'DC12.OUT-')
    mark(q,387,y,'PD4.T1+',B);mark(q,387,y+22,'PD4.T1-')
    for j in (-1,1):
        xx=321+j*6
        for z in [0,22]:
            q.circle(xx,y+z,.86,B)
            q.text(xx,y+z+(-3.7 if z==0 else 5.35),('P'if z==0 else'M')+('2'if j==1 else'1'),8.85,B,'Mono','C')
    resistor(q,321,y,'4',B)
    label(q,354,y,'LT-06');label(q,297,y+22,'LT-03');label(q,354,y+22,'LT-07')
    q.para(x+1,188,'上侧接 K4.14 与 PD4 触发正端。下侧接 DC12 输出负端与 PD4 触发负端。禁止把 M1、M2 接到 B0、RW8 或保护地。灯具主电源不走 K4。',w-2,10.35,6,T,end=204)
    q.band(x,208,w,'从槽口向内数','上下两组都按 1、2 编号')
    q.tbl(x,218,[33,40,45,38,42],['端子','上外 P1','上内 P2','下外 M1','下内 M2'],[
        ['RW8','VL-19','封护','VL-20','封护'],
        ['RW4','LT-02','LT-06','LT-03','LT-07']],9.75,10.8,em=(0,),align=(1,2,3,4))
    q.para(x+1,256,'只看线色容易把两个蓝色回路接在一起。逐根核对线号和电位。PD4 的 T1+、T1− 表示功能，连接器实体脚号和触发模式须按到货手册核对。',w-2,10.5,6,T,end=274)
def second(q,first):
    heads(q,2,'CR4    /    料号、负载与断电见证',
          '沿用五只 24 V 线圈继电器，每只用功率触点 2966171。端子包络按导轨图。接线和拆插前隔离全部电源，插头和主机分开比对，禁止用整机冒险试错。',first)
    spec=json.loads((DEST/'CR4.json').read_text(encoding='utf8'))
    q.band(13,37,193,'两只电阻分开领','配 RP8、RP4 插头')
    buy={a[5]:a[2].split()[-1] for a in read(DEST/'Purchase.csv')}
    q.tbl(13,48,[26,83,44,40],['位号','Vishay PR01','常温范围 Ω','标称瓦数'],[
        ['RR8',buy['RR8'],'1485 至 1515','1 W'],
        ['RR4',buy['RR4'],'990 至 1010','1 W']],10.8,10.4,em=(0,))
    q.para(13,88,'用常温 1% 来料，测量区间含仪表误差后仍应完全在表内。最大本体 Ø2.5 × 6.5，含两端包封长 ≤8。铜引脚 Ø0.58 ±0.05。先试合插头，核实弹簧压紧与相邻绝缘，再按实物定修脚长。',193,10.5,6,T,end=110)
    q.band(13,113,193,'按工作电阻 ±10% 留量','给定负载端电压才成立')
    data=[]
    for k in ('RW8','RW4'):
        c=spec[k];lo,hi=c['voltage_range_V']
        data.append([k,f'{lo:.1f} 至 {hi:.1f}',f"{c['min_mA']:.3f}",f"{c['max_mA']:.3f}",f"{c['max_W']:.4f}"])
    q.tbl(13,124,[29,48,40,39,37],['负载','端电压 V','最小 mA','最大 mA','最大 W'],data,10.,10.6,em=(0,))
    q.para(13,163,'原厂列出最小切换电流 10 mA（12 V）。在表列电压下，两组电阻分别承担最小负载。不得把功率触点的额定电流套给 FIO1。触发负载的实际电流还要另加。',193,10.5,6,T,end=182)
    q.band(13,187,193,'工具侧稳态上界','25.2 V，未计浪涌')
    signals=read(DEST/'Signal.csv')
    q.tbl(13,198,[58,44,44,47],['状态','原负载 mA','并载 mA','合计 mA'],[
        [a[1],a[4],a[5],a[6]]for a in signals[:6]],10.1,10.1,em=(3,),align=(1,2,3))
    x=217;w=190
    q.band(x,37,w,'继电器功能对照','1 表示线圈得电或输出有电压')
    q.tbl(x,48,[27,27,27,50,59],['K8','KX','K4','BT.5','PD4 触发端'],read(DEST/'CR4-States.csv'),8.35,10.2,align=(0,1,2,3,4))
    q.para(x,132,'表内只描述完好触点。锁到回路和解锁指令无法证明触点未粘连。RW8 拔出后工具回路仍可能有电压，RW4 拔出后触发通路也可能导通。两只插头都不能用作隔离。',w,10.4,6,T,end=151)
    q.band(x,154,w,'离机记录    /    先验 RR8，再验 RR4','空栏留给实物')
    q.tbl(x,165,[48,88,54],['记录','实测结果或附件号','人员与日期'],[
        ['RR8 阻值与误差','',''],['RR4 阻值与误差','',''],['端子内连与电位隔离','',''],['电阻插头复核与拉检','',''],['26 处进线与盖合','','']],10.0,10.15)
    q.notice(x,231,w,41,'下列项目由现场专业人员按独立试验计划验证',
        '核电源、保护、绝缘、温升、触点峰值、反复切换、开断、释放时间及触发极性，单独验证失电和粘连后果。电阻不具备限流保护功能。本表没有实测值，不能据此给设备上电。',size=10.)
def third(q,first):
    heads(q,3,'CR4    /    26 处入槽样线与走向',
          '只画元件外表面到线槽外壁的两段空间。端口名取线表。所给槽口点为顺线参考位置，禁止按图在端子和槽体上钻孔。颜色分组见 CR4-Entry.csv。',first)
    data=read(DEST/'CR4-Entry.csv')
    st=json.loads((DEST/'CR4-Entry.json').read_text(encoding='utf8'))
    assert len(data)==st['leads']==26
    arc=read(DEST/'CR4-Arc.csv')
    for i,lane in enumerate(['C82','C84']):
        x=13+i*201
        q.band(x,38,193,('上槽    /    线圈与 P 侧'if not i else'下槽    /    触点与 M 侧'),lane+'   ·   13 处')
        subset=[r for r in data if r[3]==lane]
        assert len(subset)==13
        q.tbl(x,49,[30,25,29,27,26,28,28],['端口','线号','槽口 U','V','N','段长','邻线距'],
              [[r[0],r[1],*r[9:13],r[15]]for r in subset],8.65,10.,em=(0,),align=(2,3,4,5,6))
        q.band(x,177,193,'沿柜面水平看    /    V 向右，N 向上','投影，不按 1:1')
        # Use three points per circular arc to recover the projected trace from
        # the tabulated entry, midpoint and exit; coordinates control.
        scale=1.64
        base_v=64 if not i else 147
        def pt(v,n):return x+17+(float(v)-base_v)*scale,242-(float(n)-34)*scale
        for r in [subset[1],subset[2],subset[3],subset[4]]:
            co=R if r[0].startswith('RW')else B
            for a in [row for row in arc if row[0]==r[0]]:
                points=[p for p in (pt(a[k+1],a[k+2]) for k in [4,10] if a[k])]
                if a[3]=='直':q.lines(points,co,.6)
                else:
                    from math import cos,sin
                    # Exact circle in 3-D, projected onto V,N.
                    import numpy as np
                    v,mid,u=[np.array(a[k:k+3],float)for k in (4,7,10)]
                    d=mid-(u+v)/2;e=(u-v)/2
                    radius=(d@d+e@e)/(2*np.linalg.norm(d))
                    n=d/np.linalg.norm(d)
                    theta=math.atan2(np.linalg.norm(e),radius-np.linalg.norm(d))
                    pts=[mid+n*(cos(t)-1)*radius+e*sin(t)*radius/np.linalg.norm(e) for t in np.linspace(-theta,theta,31)]
                    q.lines([pt(b[1],b[2])for b in pts],co,.6)
            q.circle(*pt(r[7],r[8]),.94,co)
            q.circle(*pt(r[10],r[11]),.94,WT,co,.39)
        q.text(x+112,199,'实心为元件侧',10.2,T)
        q.text(x+112,206,'空心为槽口侧',10.2,T)
        q.text(x+112,216,'蓝色   KY1 两端',10.3,B,'Bold')
        q.text(x+112,223,'红色   RW4 两端',10.3,R,'Bold')
        q.text(x+112,233,'U 不同，投影可相交',9.8,T)
    msg=f"23 根线共有 26 段入口。外径按 2.1，最小中线半径 {st['min_bend_mm']}，最小名义表面距 {st['min_nominal_gap_mm']}。入口只计正增量，原余量至少还剩 {st['min_allowance_mm']}。角度和护套弯曲限制按到货规格复核。"
    q.notice(13,249,394,25,'段长已在整根线长中考虑，不能再次下料',msg,size=10.05,co=B,bg=PB)
def append(q):
    first=q.num+1
    for fn in (first_page,second,third):fn(q,first)
