"""Drive offline load/measurement traveller. Figures from the emitted data."""
import csv,re,json
import numpy as np
from .paper import Sheet,audit,read,U,R,G,BK,T,L,GR,PB,WR,LG,WT,B,V,ROOT
from a350.massfit import FOLDER as D,stamp
from a350.kinematics import frames
from a350 import reach,spec
from a350.job import Job
PDF=D/'A350-Drive-Loads.pdf'
def data(k):
    with (D/(k+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def sheet(q,key,title,subtitle):
    q.begin('%02d    /    '%(q.num+1)+key,title,subtitle,
        '10 ms 取样    /    长度 mm    /    扭矩 N·m    /    离线算例，未计牵引、摩擦和制动冲击，不能作为通电或满载许可','DR1')
def href(q,x,y,w,url):
    q.c.linkURL(url,(x*U,(297-y-2)*U,(x+w)*U,(297-y+4)*U),relative=0,thickness=0)
def display(q,x,y,w,k,n,b,co=R):
    q.line(x,y,x+w,y,co,.48)
    q.text(x,y+7,k,11.5,co,'Bold',maxw=w)
    q.text(x,y+20,n,23,BK,'Bold',maxw=w-1.)
    q.text(x,y+28,b,10.4,T,maxw=w)
def profile(q,f):
    # Radial projection of the actual J2-J3-J5 mechanism at the peak,
    # including the elevation of the hook datum above W01E.
    A=frames(f.q);B0=A[6][:3,3]
    u=B0[:2]/np.linalg.norm(B0[:2])
    def pts(point):
        x,z=u@point[:2],point[-1]
        return np.array([48.+x*.414,226.-z*.414])
    a,b,c,d=[pts(A[k][:3,3])for k in (1,2,3,5)]
    e=pts(B0+np.array([0.,0.,-spec.TCP['T1']]))
    assert abs(d[0]-a[0]-350*.414)<.001
    q.rect(13,50,227,193,LG)
    q.line(20,a[1],233,a[1],BK,.38)
    q.rect(23.,a[1],208,3.,GR)
    q.rect(a[0]-16,219,32,7,T)
    q.line(a[0],a[1],a[0],67,L,.27,[2,2])
    q.line(d[0],73,d[0],a[1],L,.27,[2,2])
    for start,end,h,j in [(a,b,14,T),(b,c,13,R),(c,d,11,R),(d,e,7,T)]:
        q.line(*start,*end,BK,h+1.)
        q.line(*start,*end,j,h)
    q.line(*(.78*c+.22*d),*(.70*c+.30*d),G,12.4)
    q.line(*(d*.60+e*.40),*(d*.54+e*.46),G,10.1)
    for name,(x,y),r in [('J2',b,12.),('J3',c,10.),('J5',d,9.)]:
        q.circle(x,y,r,BK)
        q.circle(x,y,r-1.,G)
        q.circle(x,y,r-3.2,WT)
        q.text(x,y+1.75,name,14,BK,'Mono','C')
    q.text(b[0]+17,b[1]+1.2,'肩轴',11,T,'Bold')
    q.text(c[0]-15,c[1]+1.2,'肘轴',11,T,'Bold','R')
    q.text(d[0]+13,d[1]+1.2,'腕部',11,T,'Bold')
    q.text(d[0]-9,(e[1]+d[1])/2+10,'T1',13,T,'Mono','R')
    q.rect(e[0]-21,e[1],42,10.7,BK,r=.9)
    q.rect(e[0]-20,e[1]+.8,40,2.6,G,r=.4)
    q.text(e[0],e[1]+8.8,'C6',12,WT,'Mono','C')
    q.line(e[0]-26,219,e[0]-34,219,GR,.34)
    q.text(e[0]-36,220.4,'装盒后共 402.127 g',10.3,T,'Bold','R')
    q.line(a[0],66.,d[0],66.,R,.38)
    for x,sign in ((a[0],1),(d[0],-1)):
        q.line(x,62,x,70,R,.35)
        q.lines([(x,66),(x+sign*4.,65.),(x+sign*4.,67.)],R,close=True,fill=R)
    q.text((a[0]+d[0])/2,62,'350 mm',15,R,'Mono','C')
    q.text(23,98,'210',11.4,T,'Mono')
    q.line(32,99,81,117,L,.29)
    q.text(152.5,80.2,'200',11.4,T,'Mono','C')
    q.line(152.5,82,152.5,90,L,.29)
    q.text(20,237,'投影按关节中心绘制。壳体与提盒仅作示意。',9.6,T)
    q.text(233,237,'W01E',11.5,BK,'Mono','R')
def opening(q):
    sheet(q,'外圈试提','350 mm 处，肩轴承受的力矩最大','按 T1 钩住六槽盒、盒内六条 P14 试重件计算。图中为外圈离线试验的第 3,296 个时间步。')
    q.band(13,37,227,'试提开始后，沿取料方向观察','方位角 −36.87°')
    reachjob=reach.Reach()
    values=[r for r in data('Torque')if r['path']=='R350'and r['setup']=='6xP14'and r['axis']=='J2']
    t=next(v for v in values if v['model']=='Drive')
    k=round(float(t['t_s'])*100)
    assert k==3296
    f=reachjob.frames[k];profile(q,f)
    display(q,251,37,72,'六条试重件净重','299.842 g','不含空盒和 T1')
    display(q,331,37,76,'肩轴峰值','%.3f N·m'%float(t['peak_Nm']),'第 %.2f s，试提动作'%float(t['t_s']),B)
    q.band(251,77,156,'力矩分解','同一时刻与同一装载')
    q.tbl(251,88,[79,39,38],['项目','数值','单位'],[
        ['腕部高度',f'{f.p[2]:.3f}','mm'],['肩轴转速',t['rpm_at_peak'],'rpm'],
        ['重力项',t['gravity_at_peak_Nm'],'N·m'],['惯性项',t['inertia_at_peak_Nm'],'N·m'],
        ['峰值乘 1.4',f"{float(t['scaled_Nm']):.4f}",'N·m'],
        ['与 20 N·m 参考的差额',f"{float(t['ref_minus_scaled_Nm']):.4f}",'N·m']],9,10.4,em=(1,))
    q.band(251,162,156,'同一轨迹，四种随动质量假设','J2 峰值')
    labels={'previous':'旧版六点集中','Drive':'现版沿线分布','same690':'现版按比例加重','tip690':'余重放在腕端 Q62'}
    q.tbl(251,174,[67,30,29,30],['质量布置','质量 g','峰值','乘 1.4'],[
        [labels[r['model']],'636.59'if r['model']=='Drive'else'690.00',
         f"{float(r['peak_Nm']):.4f}",f"{float(r['scaled_Nm']):.4f}"] for r in values],10,10,em=(2,))
    q.para(251,232,'余重为 53.4149 g。放在 Q62 只用于比较位置，未增加实际装机件。快换、夹具和原关节质量假设均保持不变。',156,10,5.4,end=245)
    q.notice(13,248,394,27,'外圈只对应一处试验工位','取料座临时移到 (−210, 280)。半径 350 处降低腕部，用单独的 P2 肩部弯形。该位没有加入相机生产配方。资料中 20 N·m 的转速和散热条件见第 3 页，差额不能直接换算成可追加的工件重量。',size=10.5)
def graph(q,x,y,w,h,job,stem,ceil,ticks):
    z=np.loadtxt(D/(stem+'.csv'),delimiter=',',encoding='utf-8-sig',skiprows=1)
    assert len(z)==len(job.frames)
    X=lambda t:x+w*t/z[-1,0]
    Y=lambda v:y+h-h*v/ceil
    q.rect(x,y,w,h,LG)
    masks={k:np.where([f.held==k for f in job.frames])[0]for k in ['T1','T2']}
    for k,m in masks.items():
        if not len(m):continue
        i,j=m[0],m[-1]+1
        q.rect(X(i*.01),y,X(j*.01)-X(i*.01),h,WR if k=='T1'else PB)
        q.text(X((i+j)*.005),y-2.4,k+' 带件',9.3,G if k=='T1'else B,'Bold','C',X(j*.01)-X(i*.01)+5)
    for t in ticks:
        q.line(X(t),y+h,X(t),y+h+1.6,L,.26)
        q.text(X(t),y+h+6.1,str(t),10,T,'Mono','C')
    for v in range(0,ceil+1,ceil//4):
        q.line(x,Y(v),x+w,Y(v),GR,.24)
        q.text(x-3.5,Y(v)+1.4,str(v),10,T,'Mono','R')
    for j,co,sw in [(20,L,.48),(3,B,.58),(2,R,.66)]:
        q.lines(np.column_stack((X(z[:,0]),Y(z[:,j]))),co,sw)
        assert min(z[:,j])>=0 and max(z[:,j])<ceil
    i=z[:,2].argmax();t=z[i,0]
    xx,yy=X(t),Y(z[i,2])
    q.circle(xx,yy,1.6,WT,R,.55)
    q.text(xx+4.5,yy-2.,f'{z[i,2]:.3f}',11.8,R,'Mono')
    q.text(x+w+4,y+h+1.3,'s',10,T,'Mono')
def motion(q):
    sheet(q,'带件轨迹','从接住工件到放回，肩轴和肘轴怎样受力','均为 6 × P14。按 10 ms 采样绘制有符号关节力矩，纵轴没有乘筛选系数。日常作业图取 Blender 的完整循环。')
    for xx,co,name in [(13,R,'J2 肩轴'),(61,B,'J3 肘轴'),(109,L,'旧版 J2 对照')]:
        q.line(xx,41,xx+11,41,co,.9);q.text(xx+14,42.4,name,10.8,BK,'Bold')
    q.text(260,42.4,'纵轴 N·m',10.5,T,'Bold','R')
    q.band(13,51,247,'整站循环   /   108.96 s','先 C6，后吸取薄片')
    graph(q,25,71,229,65,Job(),'studio',12,[0,20,40,60,80,100,108.96])
    q.band(13,156,247,'外圈试验   /   72.20 s','只使用 T1')
    graph(q,25,176,229,68,reach.Reach(),'R350',16,[0,10,20,30,40,50,60,72.2])
    q.text(13,264,'带件时段从载具重量转到钩指或吸盘的时间步开始。',10,T)
    q.text(13,271,'低速时，重力项仍可接近运动峰值。降低速度无法消除这部分负担。',10.3,R,'Bold')
    q.band(272,40,135,'两条轨迹的关键时刻','单位 s')
    q.tbl(272,51,[65,35,35],['事件','整站','外圈'],[
        ['T1 接入','20.95','16.15'],['钩指承重','33.10','32.47'],['肩轴峰值','39.87','32.96'],
        ['卸下 C6','41.54','45.01'],['送还 T1 后撤出','52.82','56.29'],
        ['T2 承重','82.24','—'],['放下试片','92.03','—']],8.1,10.1,em=(2,))
    q.band(272,126,135,'设计值对照','仅六槽盒这一档')
    q.tbl(272,137,[65,35,35],['项目','整站','外圈'],[
        ['J2 周期均方根','7.472','8.346'],['J2 峰值转速¹','−0.524','0.056'],['J2 最大转速²','4.145','1.947'],
        ['J3 峰值','6.177','6.177'],['J3 周期均方根','4.846','5.012'],
        ['机械正功 J','41.537','22.866'],['机械负功绝对值 J','41.542','22.869']],8.1,10.1)
    q.para(272,210,'¹ 指 J2 力矩峰值时的有符号转速，单位 rpm。\n² 取整条轨迹的最大转速绝对值。',135,9.8,5.4,end=225)
    q.notice(272,229,135,45,'机械负功不能直接用于制动器选型','关节输出端计算未含电机转子和传动损耗。断电防坠、制动冲击、驱动器回馈能力与母线过压都需要单独核算和验证。',size=10.1)

def envelope(q):
    sheet(q,'六轴筛选','整站循环先看肘轴，外圈试提前看肩轴','表内选取各轴的最大值。不同列可能取自不同装载与时刻。已排除 409.3 g 偏心替代体。')
    groups=data('Envelope')
    for y,key,k,txt in [(37,'ordinary','整站内圈','四条含 T1 的路径和单独 T2'),(131,'R350','W01E 单独试验','三类载具，十二种装载')]:
        q.band(13,y,246,k,txt)
        items=[]
        for r in groups:
            if r['scope']!=key:continue
            items.append([r['axis'],r['motor'],*[f"{float(r[a]):.3f}"for a in
                  ('peak_Nm','near_zero_Nm','highest_rms_Nm','scaled_Nm')],r['ref_Nm'],
                  f"{float(r['ref_minus_scaled_Nm']):.3f}"])
        q.tbl(13,y+12,[19,29,31,34,34,36,30,33],['轴','模组','峰值','近零速','均方根','乘 1.4','参考','差额'],items,9.6,10.4,em=(0,5))
    q.notice(13,222,246,51,'只比较设计工况与选型参考','近零速取绝对转速小于 0.01 rpm 的样本，可能包含换向和其他轴仍在移动的瞬间。均方根由每条完整轨迹分别计算，再取最大值。差额取参考值减去 1.4 倍峰值。比较不同型号时看占用比例。偏心替代体另见 Torque.csv 的 C6-offset。',co=B,bg=PB,size=10.5)
    q.band(271,37,136,'随动质量去向','交接处只计一次')
    rows=read(D/'Groups.csv')
    labels=['底座回弯','肩侧收放','肘部及第四轴','腕部翻转','末轴回弯','肩侧固定支线','肘侧固定支线','前臂固定支线','腕部尾线']
    for j,((name,_,g,*_),label)in enumerate(zip(rows,labels,strict=True)):
        y=55+j*8.45
        q.text(271,y,name,10.8,BK,'Mono')
        q.text(281,y,label,9.8,T)
        q.rect(322,y-3.8,56,4.,PB)
        q.rect(322,y-3.8,56.*float(g)/190,4.,R if j<5 else B)
        q.text(407,y,f'{float(g):.2f} g',11.1,BK,'Mono','R')
    q.text(271,135,'合计 636.5851 g，含护套、分支增量及软衬预留。',10.1,BK,'Bold')
    q.band(271,145,136,'原厂参考条件','点模组名打开手册')
    rows=[['RS00','5.0','90 × 85'],['RS03','20.0','215 × 220'],['RS06','11.0','130 × 160'],['RS05','1.6','70 × 70']]
    q.tbl(271,156,[36,41,59],['模组','额定 N·m','散热板 mm'],rows,9.4,10.1,em=(0,))
    refs=(ROOT/'concept'/'References.md').read_text(encoding='utf8')
    for i,(key,*_)in enumerate(rows):
        url=re.search(key+r' 中文手册 261023\]\((https?://[^)]+)\)',refs)[1]
        href(q,271,171.2+i*9.4,32,url)
    q.para(271,211,'按 261023 版使用手册第 6 至 8 页的额定栏，转速为 100 rpm。RS06 的散热页另写 130 × 155，应向原厂确认实测条件。',136,9.7,5.45,end=231)
    q.notice(271,233,136,40,'原厂台架与实装散热不同','需验证实装壳温、绕组温度、峰值与持续电流、换向与保持时长。过温停机或失电后仍要有独立的防坠措施。')
def form(q):
    sheet(q,'线材与散件','随动质量记录单','前九组带长度，余下按件或增重填写。两种误差均填含仪器、重复性和样本差异的正上界。所有称量在离机散件上进行。')
    q.text(13,41,'样件批次 / 日期',10.4,T,'Bold')
    q.line(44,42,160,42,L)
    q.text(170,41,'量具编号 / 校准记录',10.4,T,'Bold')
    q.line(210,42,324,42,L)
    q.text(407,41,'Drive-'+stamp(),10.5,R,'Mono','R')
    array=sorted(read(D/'Batches.csv'),key=lambda r:r[2]!='g/m')
    assert len(array)==24 and sum(t[2]=='g/m'for t in array)==9
    y=48;h=7.82
    cols=[39,88,19,29,38,39,36,39,67]
    rows=[[k,v,u,a,*(['','']if u=='g/m'else['—','—']),'','','']for k,v,u,a,_ in array]
    labels=['编号','记录项','单位','设计参照','样长 mm','长度误差','称重 g','质量误差','说明']
    y1=q.tbl(13,y,cols,labels,rows,h,9.8,em=(0,))
    for c in np.cumsum(cols)[:-1]:q.line(13+c,y+h,13+c,y1,GR,.16)
    q.line(13,y+10*h,407,y+10*h,R,.35)
    q.text(13,252,'按编号填写电子表',11.2,R,'Bold')
    q.text(62,252,'python -m a350 fit-mass --blank build/mass01.csv',11.5,BK,'Mono')
    q.text(211,252,'python -m a350 fit-mass --batch build/mass01.csv --fixture C6',11.5,BK,'Mono')
    q.para(13,262,'卷材用不含接头的已知长度样料，双绞对按成对的总质量。若需相减，误差按两次测量的上界相加。增重小于误差、装机材料分布变化或增加新配件时需单独重算。电子表与纸表通过编号对应，电子表保留原行序。',394,10.2,5.7,end=276)
def main():
    q=Sheet(PDF,'A350    /    线束质量与六轴载荷','LD')
    for f in (opening,motion,envelope,form):f(q)
    q.save()
    assert audit(PDF)==4
if __name__=='__main__':main()
