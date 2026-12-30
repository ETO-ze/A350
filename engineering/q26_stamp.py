"""Workshop overlay pack from re-opened Q26 STEP, A4 actual size, no scaling."""
import fitz
from .q26_drawing import *
from .qc_request import write

MEDIA=(210.,297.)
TARGET=PATH/'A350-Q26-Scale.pdf'
WANT=[]


def begin(q,i,title,small):
    assert q.num+1==i
    if q.num:q.c.showPage()
    q.num=i;q.pages.append(title)
    key='scale'+str(i)
    q.c.bookmarkPage(key);q.c.addOutlineEntry(title,key)
    q.rect(12,10,26,11,R)
    q.text(25,17.8,'Q26',16,WT,'Mono','C')
    q.text(42,17.9,title,15.7,BK,'Bold',maxw=127)
    q.text(198,17.7,'1:1    %02d'%i,12,B,'Mono','R')
    q.line(12,25,198,25,BK,.4)
    q.text(12,32,small,9.75,T,maxw=186)
    q.line(11.,84.,11.,184.,V,.2)
    q.line(49.,265.,149.,265.,V,.2)
    for z in range(101):
        a=2.5 if z%10==0 else 1.5 if z%5==0 else .6
        q.line(11.,84+z,11.+a,84+z,V,.17)
        q.line(49.+z,265.,49.+z,265.-a,V,.17)
    q.text(11.5,79.5,'100',9,V,'Mono','C')
    q.text(11.5,190.,'mm',9,V,'Mono','C')
    q.text(12,265.7,'打印核尺',9.8,V,'Bold')
    q.text(154.,265.7,'100 mm',9.8,V,'Bold')
    q.line(12.,270.,198.,270.,BK,.3)
    q.text(12.,276.5,'A4 实际大小 100%     ·     两向都量过再比对。纸样仅辨认方向及粗查孔距，禁止直接划钻。',9.55,R,'Bold')
    q.text(12.,283.,'A350   /   Q26.1       单位 mm       图号见 A350-Q26.pdf       记录批次  ______________________',9.3,T)


def chart(q,k,d,x,y,*,mark=True,ref=None,border=True,hidden=True):
    v=View(q,k,d,x,y,1.,hidden,paths)
    a,b,c,e=v.rect
    assert a>=19. and c<=199. and b>=39. and e<=250.,(k,d,v.rect)
    if border:v.ext(True,True,7.,7.)
    if mark:
        axis={'T':'Z','R':'X','F':'Y'}[d]
        for r in DRILLS[k]:
            if normal(r)[1]!=axis:continue
            xy=[float(r['XYZ'[j]])for j in AX[d]]
            px,py=v.xy(xy)
            tick(q,px,py,1.21,R if r['thread']else B)
            WANT.append([q.num,k,d,r['index'],*xy,float(px),float(py)])
    if ref:
        for u,z in ref:
            a,b=v.xy((u,z));tick(q,a,b,1.2,V)
    return v


def label(q,x,y,s,w=165.,co=B):
    q.text(x,y,s,9.9,co,'Bold','C',w)


def foot(q,title,t,hi=220.):
    note(q,21.,hi,176.,254.-hi,title,t,V,MINT,10.1,5.7)


def products(q):
    begin(q,1,'停靠桥及表针位置','局部 X 向右、Y 向上，观察者在 +Z。先核对单销方向与右侧长槽。')
    a=chart(q,'Q26A','T',108,78)
    a.datum(0.,0.)
    label(q,108,115,'Q26A     左圆孔，右长槽    /    Ø3 销位在下')
    a=chart(q,'Q26J','T',65,164,border=False)
    for r in DRILLS['Q26J']:
        x,y=a.xy([float(r['X']),float(r['Y'])])
        angle=math.atan2(y-164,x-65)
        q.text(x+11.*math.cos(angle),y+11.*math.sin(angle)+1.,r['detail'],8.4,R,'Mono','C')
    chart(q,'Q26J','F',152,156)
    chart(q,'Q26D','F',141,186)
    chart(q,'QDP','F',172,186,border=False)
    label(q,65,207.,'Q26J    基准复零 R1 至 R3',88)
    label(q,156.,207.,'衬套与定位销',75)
    foot(q,'测量环落在内侧贴盘面','对准 TM1 至 TM4、TD。标尺不代表孔径精度。止口和销须用量具检验。M5 每一孔、每一颗单独编号。实测请使用 Gauge/Record.csv。')
    begin(q,2,'两块滑板及检测靶','两块板均从 +Z 贴桥面看。朝向相同，不能相互镜像代用。绿色标记为短槽中心。')
    for k,y,tag in [('Q26B',75.,'T1     左舌，注意负 Y 缺口与侧孔'),('Q26C',157.,'T2     右舌，真空托柱上下排布')]:
        a=chart(q,k,'T',108.,y,ref=[(24.,18.)])
        a.datum(0.,0.)
        label(q,108.,y+32,k+'    /    '+tag)
    chart(q,'Q26E','T',66.,211.,border=False)
    chart(q,'Q26B','F',139.,211.,border=False)
    label(q,66.,223.,'Q26E    两件',73.)
    label(q,139.,223.,'Q26B    朝 −Y 的孔',95.)
    foot(q,'板厚实测另记','靶片沉位在纸面背侧，左舌中心 (−46,14)，右舌中心 (+46,14)。先确认沉位方向，再区分气爪和吸具。',230.)
    begin(q,3,'YT1 支承和压盖','Q26F 沿用滑板的坐标。先把 PCB 断电拆下，按孔距和插拔方向分别比较。')
    chart(q,'Q26F','T',52.,99.)
    chart(q,'Q26F','R',143.,99.)
    label(q,52.,151.,'Q26F    +Z 面',62.)
    label(q,143.,151.,'Q26F    +X 面',93.)
    chart(q,'Q26G','T',139.,181.)
    chart(q,'Q26G','R',178.,181.,border=False)
    x,y=62,183
    q.rect(x-17.,y-15.,34,30,WT,BK,.25,r=1.8)
    for u in (-14,14):
        for z in (-11,11):
            tick(q,x+u,y-z,1.21,B)
            WANT.append([3,'YT1','T',len(WANT)+1,u,z,x+u,y-z])
    label(q,x,207.,'YT1    中心距 28 × 22',74.)
    label(q,153.,207.,'Q26G    孔距 13',84.)
    foot(q,'绿色校准尺只校打印比例','YT1 方框仅核对 34 × 30 外廓及四孔中心，不作制板文件。丝印朝插头侧，J1 接 ET，J2 接 DSC，J3 接 DSO。')
    begin(q,4,'ET 定形半壳','RFQ 坐标。两图均沿同一 +X 观察方向，横为 Y，纵为 Z。线缆、槽宽和卡扣需要实际试装。')
    for k,y,lab in [('Q26H',78.,'螺钉头侧，X 从 0 至 +4.35'),('Q26K',162.,'螺母侧，X 从 −4.35 至 0')]:
        chart(q,k,'R',109.,y)
        label(q,109.,y+31.,k+'    /    '+lab)
    foot(q,'仅限定形静态线','弯曲半径名义值为 28。实测插头外形、端后直段、护套和锁圈。端接后查三耳对合、出线无挤压。检修时护套与两半壳一起移走。',207.)
    begin(q,5,'低位线托与上盖','以 X=−294、Y=−117 为局部零点，先核对两枚 D01 共用孔，再核算耳座台阶。')
    v=chart(q,'Q26L','T',110.,86.)
    v.datum(0.,0.)
    label(q,110.,128.,'Q26L     左、右搭耳孔距 64，向 +Y 接工具座')
    chart(q,'Q26M','T',57.,169.)
    chart(q,'Q26M','R',142.,152.,border=False)
    chart(q,'Q26L','R',152.25,168.85,border=False)
    label(q,57.,202.,'Q26M    正视上面',69.)
    label(q,148.,202.,'沿 +X 看合缝 Ø25',91.)
    foot(q,'下托不落在台面上','两半合镗，配对使用。右图上下零件同轴叠放。缝线在工作台以上 18.50，Z=10 搭在 D01 上，下托底面离台 0.80。胶管不得夹扁。',214.)
    begin(q,6,'检修托架底板','从上面看。上排装 U 柱，下排装 S 柱。四角沉孔在上面，内圈沉孔在背面。')
    a=chart(q,'Q26P','T',111.,103.)
    a.datum(0.,0.)
    for x,z in ((-24,18),(24,18),(-24,-18),(24,-18)):
        u,y=a.xy((x,z));q.text(u+7,y+1.2,'U'if z>0 else'S',10,R,'Bold')
    label(q,111.,158.,'Q26P    角孔 100 × 70    /    柱孔 48 × 36')
    chart(q,'Q26P','F',111.,183.)
    foot(q,'一套换边使用','工作台槽位中心 X=−270 或 +270，Y=375。四只支柱先配准，先从托架板背面锁脚，再从正面固定底板。使用后移出工作站。',208.)
    begin(q,7,'两种托柱与接触高度','沿 −Y 看。四根从同一底面量至 Z=110 肩面，两根 U 柱另有 4 mm 销头。')
    chart(q,'Q26S','F',65.,106.)
    chart(q,'Q26U','F',151.,104.)
    q.line(26.,161.,183.,161.,V,.18,(4.,1.2))
    chart(q,'Q26S','T',65.,191.,border=False)
    chart(q,'Q26U','T',151.,191.,border=False)
    label(q,65.,207.,'Q26S    顶端内牙',74.)
    label(q,151.,207.,'Q26U    顶端凸销',74.)
    foot(q,'托架与工具滑板','滑板的两只 Q26D 必须已经抽出。孔对准两只 U 柱的顶销后平落，再以拆下的两枚 M3×14 暂固到 S 柱，不得靠螺钉强拉。')
    begin(q,8,'散件测量托座','从 +Z 看四处支点。下图为沿 −Y 观察的开口。量环和托座只用于桌面散件。')
    chart(q,'Q26V','T',108.,85.,ref=[(u,v)for u in (-19,19)for v in (-23.75,23.75)])
    chart(q,'Q26V','F',108.,177.)
    foot(q,'四处支点落在桥的中央贴合面','两边外耳悬空。托座发生翘曲时先找平。用 JG4 轻托螺钉，不能顶离平台。核对触点后再量实长、销伸出和底隙。',222.)


def verify():
    with fitz.open(TARGET)as pdf:
        assert len(pdf)==8 and len(pdf.get_toc())==8
        n=0;worst=0.
        for page in pdf:
            lines=[u for d in page.get_drawings()for u in d['items']if u[0]=='l']
            def check(coords):
                nonlocal n,worst
                pts=np.array([[a.x,a.y,b.x,b.y]for _,a,b in lines])/U
                error=np.min(np.max(abs(pts-np.array(coords)),axis=1))
                assert error<.001,(page.number,error,coords)
                worst=max(worst,float(error));n+=1
            check([11.,84.,11.,184.]);check([49.,265.,149.,265.])
            for p,k,d,id,u,z,x,y in WANT:
                if p==page.number+1:
                    check([x-1.21,y,x+1.21,y]);check([x,y-1.21,x,y+1.21])
    write(SHOP/'Overlay.csv','page key view id u v page_x page_y'.split(),[[p,k,d,i,u,z,round(x,6),round(y,6)]for p,k,d,i,u,z,x,y in WANT])
    print('crosses',len(WANT),'segments',n,'PDF residual',worst)
    (SHOP/'Scale.json').write_text(json.dumps(dict(file=TARGET.name,sha256=sha(TARGET),pages=8,marks=len(WANT),
       vector_segments=n,worst_mm=worst,scope='PDF coordinate recovery only. Recheck both physical rulers after printing.'),indent=2)+'\n',encoding='utf8',newline='\n')


def main():
    WANT.clear()
    q=Sheet(TARGET,'A350 / Q26    纸样','Q26.1',MEDIA)
    products(q);q.save();audit(TARGET,MEDIA);verify()


if __name__=='__main__':main()
