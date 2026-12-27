"""R350 engineering fixture. XY top view, radial motion, shoulder guide & loads."""
import json
import numpy as np
from .paper import *
from .stand_book import cross,cell,leader,pointer,dim,vdim
from .b99_book import Plan
from .reach_motion import D,HOLES,Reach,PICK,LOW,s,signature
from a350 import reach,flex
from a350.kinematics import frames

def begin(q,t,k,d):
    q.begin(k,t,d,'W01E    /    所有尺寸为 mm    /    工程试验工装    /    不得将离线轨迹发送至驱动器','Q1-B')
def plan(q):
    begin(q,'W01E   /   350 mm 试验位','01    台板改孔','沿用左侧入料座及其四颗螺钉。X 轴向右，Y 轴朝相机立柱，Z 轴朝上。坐标零点为 J1 回转轴线与台板上表面的交点。')
    q.band(13,37,244,'台面俯视  ·  左侧试验位','缩略视图，按坐标加工')
    p=Plan(q,137,182,.28)
    p.rect(0,150,800,600,16,LG,BK,.4)
    p.rect(*PICK[:2],117.6,116,6,'FDEDE9',R,.32)
    p.rect(*s.DROP['T1'][:2],117.6,116,6,PB,T,.23)
    for h,k in [(s.PICK,'T2'),(s.DROP,'T2')]:
        p.rect(*h[k][:2],100,84,6,PB,T,.23)
    p.rect(*s.PICK['T1'][:2],116,94,6,'',L,.18)
    p.rect(0,410,112,70,4,PB,T)
    for i,(x,y)in s.MARKS.items():
        p.rect(x,y,32,32,1.8,BK,BK)
        q.text(*[p(x,y)[0],p(x,y)[1]+1.1],i,9,WT,'Mono','C')
    for h in read(D/'Holes.csv'):
        i,k,x,y,z,face,d,dep,t,cb=h[:10]
        x,y=float(x),float(y)
        if k=='R350':
            p.circle(x,y,10,R,R)
            cross(q,*p(x,y),2,R)
            X,Y=p(x,y)
            q.text(X-3.3 if x<-210 else X+3.3,Y+1.2,i,9.4,R,'Mono','R'if x<-210 else'L')
        else:p.circle(x,y,max(float(d),float(t),float(cb)),WT,T,.24)
    for x,y,k,c in [(-210,280,'R350',R),(-214,155,'OUT',T),(0,410,'CAM',T),(55,239,'T2',T),(214,155,'T2',T),(-56,217,'IN',L)]:
        X,Y=p(x,y)
        q.text(X,Y+1.3,k,11,c,'Mono','C')
    p.circle(0,0,75,PB,T,.23)
    cross(q,*p(0,0),6,BK)
    for x,y,t in [(98,0,'+X'),(0,89,'+Y')]:
        q.line(*p(0,0),*p(x,y),BK,.32)
        pointer(q,*p(x,y),x,-y,BK,3)
        u,v=p(x,y);q.text(u+(5 if x else 0),v+(1.3 if x else -2),t,10,BK,'Mono','C')
    q.text(137,197,'J1',11,BK,'Mono','C')
    p.h(-400,400,-150,10,'800')
    p.v(450,-150,-400,-8,'600')
    q.rect(13,242,244,31,PB)
    q.text(18,249,'新增孔位检查',11,BK,'Bold')
    q.para(18,256,'基板为 6061-T6，厚 16。W01E.step 保留原 66 个安装特征并增加 4 孔。W01E-extra.dxf 仅含这 4 个底孔圆，单位 mm。先校核零点和轴向。图中红点为示意，禁止按纸面比例定位。',231,10.2,5.75,T)
    x=265;w=142
    q.band(x,37,w,'新增 4 × M4 × 0.7 通','从 +Z 面加工')
    q.tbl(x,48,[23,31,31,27,30],['序号','X','Y','底孔','螺纹'],[[str(67+j),fmt(a),fmt(b),'Ø3.3','M4']for j,(a,b)in enumerate(HOLES)],h=9.4,size=10.2,em=(0,))
    for j,(k,t) in enumerate([
        ('坐标复核','孔组左右间距 98，前后 74。中心 (−210, 280)。两条对角线理论长 122.801。清除孔口、背面的毛刺与切屑。'),
        ('复用 T1 入料座','W11 用在试重托片，WB1 用在电路板托框。取一件，带 31 或 33 空槽标记移至红框。出料座不动。'),
        ('对位与检查','沿用 4 × M4×22 内六角螺钉，名义旋入 10.5。先松装、找正后交叉紧固。重测槽中心、相邻基准与槽底高度。')]):
        cell(q,x,102+j*39,w,j+1,k,t,38)
    q.notice(x,222,w,51,'防止误装','W01 与 W01E 仅选一块。台面改孔前拆离设备并独立支承工件。复核 WB1 外侧距 4 号贴片 5.2、距出料座 9。防止残留旧位标记干扰识别。当前自动程序只适配原入料位。',size=10.2)

def move_chart(q,j):
    begin(q,'外圈取件   /   先提起，再向内收臂','02    动作剖面','以 J5 中心的水平投影半径和腕高标注。以下是 T1 离线试验路径。两种座共用同一台肩高度。')
    q.band(13,37,226,'沿外伸方向的径向剖面','肩轴高 194    /    Z 向上')
    p=Plan(q,28,241,.411)
    for v in (0,100,200,300,400):
        q.line(*p(-6,v),*p(473,v),GR,.16)
        a,b=p(0,v)
        q.text(a-3,b+1.2,v,9,T,'Mono','R')
    for x in (0,100,200,260,350,410):
        q.line(*p(x,0),*p(x,449),GR,.16)
        u,v=p(x,0)
        q.text(u,v+5,x,9,T,'Mono','C')
    q.line(*p(0,0),*p(0,454),BK,.32);q.line(*p(0,0),*p(475,0),BK,.32)
    q.text(17,50,'Z',11,BK,'Mono')
    q.text(228,242,'r',11,BK,'Mono')
    arc=[p(410*math.cos(t),194+410*math.sin(t))for t in np.linspace(0,math.asin(255/410),80)]
    q.lines(arc,L,.38,dash=(3,1.5))
    q.text(216,145,'410',10,T,'Mono','C')
    p.rect(350,8,128,16,2,PB,T,.25)
    p.rect(350,27,84,28,2,'F1DFBF',G,.3)
    for tick,co in [(2462,L),(2920,B),(3246,R)]:
        snap=j.frames[tick]
        a=[p(math.hypot(*M[:2,3]),M[2,3]) for M in frames(snap.q)]
        for n in (1,2,4):q.line(*a[n],*a[n+1],co,1.65)
        for n in (2,3,5):q.circle(*a[n],2.7,WT,co,.65)
        h=snap.p[2];r=math.hypot(*snap.p[:2])
        q.line(*p(r,h-10),*p(r,h-264),co,.8,(3.,1.)if tick!=3246 else ())
    q.line(*p(260,438),*p(350,326),B,.6)
    q.line(*p(350,326),*p(350,304),R,.55)
    for a,b,k,c in [(260,438,'A',B),(350,326,'B',B),(350,304,'C',R)]:
        u,v=p(a,b);q.circle(u,v,1.3,c)
        q.text(u+(4 if a>300 else -6),v-2 if k!='C'else v+4,k,11,c,'Mono')
    u,v=p(350,438)
    q.line(u-2,v-2,u+2,v+2,OR,.58);q.line(u-2,v+2,u+2,v-2,OR,.58)
    q.text(u+5,v+1,'超出臂长',10,R,'Bold')
    q.text(33,269,'J2 至 J3 为 210，J3 至 J5 为 200。虚弧仅表示两节臂完全伸直的几何边界。',10,T)
    x=246;w=161
    q.band(x,37,w,'关键时刻','10 ms / 记录')
    cols=[23,40,21,22,21,34]
    labels=['内圈等待 A','外圈预位 B','让肩 1','闭合','托住 C','初提','直提终点 B','退回 A','落座']
    ticks=[2462,2920,3176,3218,3246,3419,3547,4076,4500]
    rows=[]
    for tick,k in zip(ticks,labels):
        v=j.frames[tick]
        rows.append([f'{tick/100:.2f}',k,*[fmt(x,2)for x in v.p],fmt(v.q[1],3)+'°'])
    q.tbl(x,48,cols,['秒','动作','X','Y','腕高','J2'],rows,h=9.1,size=10,em=(1,))
    cell(q,x,147,w,1,'运动顺序','先到内圈高位 A，斜向外下移至 B。T1 钩指张开下探，腕高 303 时闭合，回到 304 托住台肩。工件净重与整副重量分开记录。',36)
    cell(q,x,184,w,2,'受载收回','原地提 12，再提 10，腕高 326。沿斜线回到 A 后，才在 438 高位转向出料座。不能在 350 半径直升到 438。',34)
    q.notice(x,222,w,51,'独立的离线试验','机械臂的几何边界不代表整圈都能取件。试验只沿 (−0.6, 0.8) 的径向伸出。没有现场标定、视觉防错和专用控制程序。请勿绕过原控制器限位或将轨迹直接写入总线。',size=10.3)

def shoulder(q,j):
    begin(q,'P2   /   肩部线束调形','03    试验布线','P2 从 A13 至 K13，成形中线长 358，目标弯曲半径 35。本页坐标在 J1 随动架 G1 内表示。相同线长换形，禁止靠拉伸获得行程。')
    q.band(13,37,196,'P2 俯视投影','X1 向右    /    Y1 向上')
    p=Plan(q,154,130,.96)
    for x in range(-120,25,20):
        q.line(*p(x,60),*p(x,-120),GR,.13)
        q.text(*p(x,-128),str(x),8.8,T,'Mono','C')
    for y in range(60,-121,-20):
        q.line(*p(-120,y),*p(20,y),GR,.13)
        x,v=p(20,y)
        q.text(x+3,v+1.2,str(y),8.8,T,'Mono')
    values=[]
    for tick,colr,label in ((2462,B,'A'),(3246,R,'C')):
        e=j.frames[tick].q[1];a=reach.shoulder(e);z=reach.paths(j.frames[tick].q,n=40,only={'P2'})['P2']
        q.lines([p(*v[:2])for v in a],colr,.22,dash=(2,1))
        q.lines([p(*v[:2])for v in z.p],colr,.96)
        for i,v in enumerate(a):
            u,w=p(*v[:2]);q.circle(u,w,1.38,WT,colr,.42)
            if tick==3246 and i in (0,1):continue
            if i>2:
                q.text(u+3,w-1.8,label+str(i),10,colr,'Mono')
            else:q.text(u-2.8,w-2.8,str(i)if i<2 else label+str(i),10,colr,'Mono','R')
        values.append(a)
    x=222;w=185
    q.band(x,37,w,'成形点与方向','G1  /  折线先圆整后量长')
    rows=[]
    for k,(a,b)in enumerate(zip(*values,strict=True)):
        rows.append([k,*[fmt(x,2)for x in a],*[fmt(x,2)for x in b]])
    q.tbl(x,48,[14,29,28,28,29,28,29],['点','A · X','A · Y','A · Z','C · X','C · Y','C · Z'],rows,h=9.5,size=10.2,em=(0,4))
    q.text(x,122,'A     内圈高位  /  24.62 s',11.6,B,'Bold')
    q.text(x+86,122,'C     外圈承托  /  32.46 s',11.6,R,'Bold')
    cell(q,x,130,w,1,'让出肩关节外侧的自由空间','两端方向不变，2 号点仅沿 X1 移动。到最远位时向内收，不把多余长度固定在线夹旁边。虚线是成形控制折线，2 号点不在线束实体上。',34)
    cell(q,x,167,w,2,'分支与标线','沿 P2 中线从入口量 77.5 到 M2V，98.7 到 Y12。入口角约 135.00°，出口约 132.70°。核对 P2 与 P3 两侧的见证线，确认软夹、支承套和接头允许相对滑移。',34)
    cell(q,x,204,w,3,'边界复查','P3 在低密度折线下，最小调形余量约 1.85。装配偏差可能吃掉这部分余量。用实件量 474 段的弧长，在收臂、取件与抬起位分别比对，不得过度张紧。',34)
    q.notice(x,241,w,32,'复算入口','Shoulder.csv 列出各角度的五个等距中线标位。普通 dress 命令仅检查内圈。试验位必须使用 reach_motion 与独立的整机检查。',co=B,bg=PB)
    for e in np.arange(43.,88.01,.5):
        v=reach.shoulder(e);segments,r,alpha,_=flex.trim(v,35.)
        assert min(r)>34.99 and abs(segments.sum()+r@alpha-358.)<1.e-4
    q.text(22,268,'圆点为控制点，粗实线为圆整后的中线。',10.3,BK,'Bold')

def torque(q,j):
    begin(q,'300 g 档   /   肩轴是主要限制','04    载荷与首件记录','T1 试重配置含六条 P14。额外线束支承与快换接头采用 Q1-B 质量预算。净重、载具、夹具分别计入。')
    data=read(D/'Loads'/'Limiting.csv')
    a=np.array([[float(t)for t in v]for v in data])
    def at(t,v):return 29+209*t/72.2,152-5.05*v
    q.band(13,37,232,'J2 肩轴力矩   /   N·m','原始刚体估计与 1.4 倍比较')
    cols=read(D/'Loads'/'Forces.csv')
    ymap={t[0]:t for t in cols if t[1]=='J2'}
    lb=ymap['300g']
    assert abs(float(lb[6])-18.86351)<1.e-5
    q.rect(*at(32.46,20),at(45,0)[0]-at(32.46,0)[0],101,'FBF1E0')
    for v in [0,5,10,15,20]:
        x,h=at(0,v)
        q.line(x,h,*at(72.2,v),R if v==20 else GR,.27 if v==20 else .17,(2,1)if v==20 else ())
        q.text(x-3,h+1.2,v,9.5,T,'Mono','R')
    for x in range(0,71,10):
        u,v=at(x,0)
        q.line(u,v,u,v+1.5,BK,.2)
        q.text(u,v+6.7,x,9.3,T,'Mono','C')
    for f,c in ((1.,B),(1.4,R)):
        q.lines([at(t[0],f*abs(t[2]))for t in a],c,.55)
    q.circle(*at(float(lb[-2]),float(lb[6])),1.45,R,WT)
    q.text(*at(38,18.2),'18.86',11,R,'Mono')
    q.text(*at(34.35,14.17),'13.47',10,B,'Mono','C')
    q.text(241,158.7,'s',9.5,T,'Mono')
    for i,(label,c)in enumerate([('刚体估计',B),('刚体估计 × 1.4',R),('带载段',G),('参考值 20 N·m',R)]):
        u=18+i*56
        q.line(u,169,u+9,169,c,.72,(1,1)if i==3 else ())
        q.text(u+12,170.3,label,9.9,T)
    q.tbl(13,178,[26,37,34,34,34,34,33],['轴','参考 N·m','峰值','周期 RMS','×1.4','径向 N','轴向 N'],
          [[r[1],r[7],r[4],r[5],r[6],r[10],r[11]]for r in cols if r[0]=='300g'and r[1]!='QC'],h=8.8,size=10.1,em=(0,4))
    q.notice(13,246,232,27,'工程估算不含制动与故障工况','重载试提阶段最紧。未计算减速器损耗、管线拖曳、制动冲击和电机温升。1.4 是设计比较系数，所剩 1.14 N·m 不构成安全保证。')
    x=253;w=154
    q.band(x,37,w,'九种装载','整副含载具，单位 g')
    g=read(D/'Loads'/'Power.csv')
    q.tbl(x,48,[46,32,32,44],['工况','净件','整副','J2 ×1.4 / N·m'],
        [[t[0],fmt(float(t[1]),3),fmt(float(t[2]),3),fmt(float(ymap[t[0]][6]),3)]for t in g],h=8.2,size=9.9,em=(0,))
    q.text(x,139,'实配记录    /    仅在有防护的试验条件下填写',11.5,R,'Bold')
    q.tbl(x,145,[70,34,34,16],['项目','目标或单位','实测','核'],[
      ['孔组对角线 A、B','122.801','',0],['槽底高度','13','',0],['实际台肩高度','40','',0],
      ['净件质量（含误差）','≤ 300 g','',0],['整副质量（含误差）','≤ 409.3 g','',0],
      ['重心 X、Y（含误差）','各 ±2','',0],['J2 最热处温升','K','',0],['断能保持、坠落防护','另附方案','',0]
    ],h=10.2,size=9.8,box=True)
    q.text(x,246,'样件编号',10.3,BK,'Bold');q.line(x+20,246,x+w,246,T)
    q.text(x,257,'检查人',10.3,BK,'Bold');q.line(x+20,257,x+75,257,T)
    q.text(x+81,257,'日期',10.3,BK,'Bold');q.line(x+94,257,x+w,257,T)
    q.text(x,269,'B99-centred 为居中等效载荷，实际板卡应单独称量。',9.5,T)

def write_jig():
    from .export import writecsv
    rows=[]
    for q in np.arange(43.,88.01,.5):
        path=reach.paths([0,q,-72,0,-80,0],n=120,only={'P2'})['P2']
        s0=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path.p,axis=0),axis=1))]
        for t in np.linspace(0.,1.,5):
            p=[np.interp(t*s0[-1],s0,c)for c in path.p.T]
            rows.append([q,t*100,358*t,*np.round(p,4)])
    writecsv(D/'Shoulder.csv','J2_deg pct s_mm X1 Y1 Z1'.split(),rows)
def main():
    a=json.loads((D/'Motion.json').read_text(encoding='utf8'))
    assert a['signature']==signature()and a['samples']==7221 and not a['dress']
    j=Reach()
    write_jig()
    q=Sheet(D/'A350-R350.pdf','A350  /  外圈试验工装与负载','E')
    plan(q);move_chart(q,j);shoulder(q,j);torque(q,j);q.save()
    assert audit(q.path)==4
if __name__=='__main__':main()
