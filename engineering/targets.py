"""Metrology artwork. All patterns are generated as vector cells in millimetres."""
from .paper import *
from a350 import spec as s
from a350.vision import ARUCO,PATTERN,cv,np
INK="000000"
OUT=ROOT/"vision"
def mark(q,id,x,y,edge):
    board=cv.aruco.generateImageMarker(ARUCO,id,6)
    width=edge/6
    for i,row in enumerate(board):
        for j,white in enumerate(row):
            if not white:q.rect(x+(j-3)*width,y+(i-3)*width,width,width,INK)
    # Trim marks are wholly outside of the physical sticker.
    h=edge*2/3
    for a in [-1,1]:
        for b in [-1,1]:
            X=x+a*h;Y=y+b*h
            q.line(X+a*.65,Y,X+a*3,Y,BK,.11);q.line(X,Y+b*.65,X,Y+b*3,BK,.11)
def bar(q,x,y,size=100.,vertical=False):
    if vertical:
        q.line(x,y,x,y+size,INK,.19)
        for yy in [y,y+size]:q.line(x-2.2,yy,x+2.2,yy,INK,.19)
        q.text(x-3,y+size/2,f'{size:g} mm',10,INK,'Mono','C',rot=90)
    else:
        q.line(x,y,x+size,y,INK,.19)
        for xx in [x,x+size]:q.line(xx,y-2.2,xx,y+2.2,INK,.19)
        q.text(x+size/2,y-2,f'{size:g} mm',10,INK,'Mono','C')
def main():
    q=Sheet(OUT/"A350-Targets.pdf","A350   /   视觉工装与校准","VS")
    foot="A3 横向     /     100% 原大打印     /     关闭适合纸张、裁切缩放与节省墨粉     /     核验两个方向标尺"
    def page(n,title,sub):q.begin(f"0{n}   /   VISION",title,sub,foot)
    page(1,"识别标贴   /   W02 · W03 · 工件","DICT_4X4_50     /     印刷面朝上，字头方向指向台面 +Y")
    q.band(14,40,279,"01   /   W02     32 × 32  ·  R1.8     黑框 24","哑光白底，含胶 0.20")
    for id in range(1,5):
        x=43+(id-1)*69
        mark(q,id,x,75,24.)
        X,Y=s.MARKS[id];q.text(x,101,f'ID {id:02}   /   {X:+g}, {Y:g}',10.8,BK,'Mono','C')
    q.band(14,116,279,"02   /   W03     16 × 16  ·  R1.8     黑框 12","底片含胶 0.20")
    for n,(id,m)in enumerate([(31,"T1 进料"),(32,"T2 进料"),(21,"T1 出料"),(22,"T2 出料")]):
        x=43+n*69
        mark(q,id,x,143,12.)
        q.text(x,162,f'ID {id}     {m}',10.5,BK,'Bold','C')
    q.band(14,179,279,"03   /   P01 · P03     16 × 16     黑框 12","薄膜哑光或直接印刷")
    for n,(id,m)in enumerate([(11,"P01 托片"),(12,"P03 薄片")]):
        x=43+n*69
        mark(q,id,x,206,12)
        q.text(x,225,f'ID {id}     {m}',10.5,BK,'Bold','C')
    q.notice(158,192,134,38,"朝向统一","十张标签的图案均不用转向。裁切前在背纸标出 ID 和 +Y。白边保留完整，十字裁切线留在废边。按第 3 页贴工件。",size=10.5)
    q.band(306,40,99,"印刷和定位")
    q.para(306,57,"先打印白纸量横纵标尺。对照零件尺寸复核黑框与外边。贴片材料须耐磨，避免有镜面反光。",89,10.7)
    q.para(306,95,"取放面需清洁、平整。W03 落在沉台中心，上表面应低于支承面 0.05。测总厚，不能翘边或夹气泡。",89,10.7)
    q.para(306,134,"确认黑框边长、露白宽度和 X、Y 坐标。工件图案对有效抓取中心的偏差直接计入抓取误差，建议用定位治具。",70,10.7)
    bar(q,401,143,100,True)
    q.para(306,191,"每个 ID 只贴一张。别把备料、余下的整页标签或包装放进成像区。标记破损或重复须停机处理。",70,10.7)
    bar(q,15,258)
    q.text(138,259,"方向 ↑   +Y      /      工位后方朝相机立柱      /      +X 指向右手工具座 T2",12,R,'Bold')
    page(2,"台面定位薄膜   /   W02","用四个定位托的孔位叠合基准，透过薄膜定位。加工基准仍取 W01 零点")
    def p(x,y):return 163+x,154+230-y
    for id,(x,y)in s.MARKS.items():
        X,Y=p(x,y);q.rect(X-16,Y-16,32,32,'',BK,.19,1.8)
        q.rect(X-12,Y-12,24,24,'',L,.15)
        q.line(X-19,Y,X+19,Y,T,.12);q.line(X,Y-19,X,Y+19,T,.12)
        q.text(X,Y-4,f'ID {id:02}',12,R,'Mono','C')
        q.text(X,Y+6,f'{x:+g}  {y:g}',9.2,BK,'Mono','C')
    for n,key in enumerate(["T1","T2"],1):
        x,y,_=s.PICK[key]
        X,Y=p(x,y)
        a,b=(49,37)if n==1 else(42,34)
        q.rect(X-a-9,Y-b-10,2*a+18,2*b+20,'',L,.18,6)
        for i in [-1,1]:
            for j in [-1,1]:
                u=X+i*a;v=Y+j*b
                q.circle(u,v,2.25,"",BK,.22);q.circle(u,v,4.2,"",L,.14)
                q.line(u-5,v,u+5,v,R,.13);q.line(u,v-5,u,v+5,R,.13)
        q.text(X,Y-3,f'W1{n}    /    0{n}  IN',12,R,'Mono','C')
        q.text(X,Y+6,f'X {x:g}    Y {y:g}',10,BK,'Mono','C')
    q.line(*p(-110,340),*p(110,340),L,.15)
    X,Y=p(0,330)
    q.line(X,Y+25,X,Y,G,.28)
    q.lines([(X-2,Y+4),(X,Y),(X+2,Y+4)],G,.3)
    q.text(X+5,Y+6,"+Y",11,G,"Mono")
    X,Y=p(0,230)
    q.circle(X,Y,3,"",R)
    q.line(X-7,Y,X+7,Y,R,.16);q.line(X,Y-7,X,Y+7,R,.16)
    q.text(X,255,"台面中心线   X = 0",11,BK,"Bold","C")
    q.band(322,50,83,"贴装步骤")
    q.para(322,68,"在透明基材上打印，量取标尺。按外框切四个窗口。空台叠放，交叉校准进料座的 8 个 M4 孔中心。",81,10.5)
    q.para(322,107,"记录定位值后贴上四张 W02。沿槽孔复核四个中心，不用目测靠边。先去掉定位膜，再装 W11 与 W12。",81,10.5)
    q.para(322,150,"两列中心距 260。两行中心距 180。",59,10.5)
    bar(q,402,150,100,True);bar(q,324,235,50)
    page(3,"工件贴标   /   两种工具","按实物轮廓和孔中心制作定位片。所有尺寸按初始放入工位的姿态")
    q.band(14,44,181,"T1    /    P01   80 × 60","1  /  1")
    q.band(211,44,194,"T2    /    P03   64 × 52","1  /  1")
    def guide(x,y,h,w,r,cx,cy,id):
        q.rect(x-w/2,y-h/2,w,h,'',BK,.24,r)
        q.line(x-w/2-8,y,x+w/2+8,y,L,.14,(2,1))
        q.line(x,y-h/2-8,x,y+h/2+8,L,.14,(2,1))
        q.rect(x+cx-8,y-cy-8,16,16,WR,G,.19,1.8)
        q.rect(x+cx-6,y-cy-6,12,12,'',R,.18)
        q.text(x+cx,y-cy+1.2,str(id),10,R,'Mono','C')
    x,y=98,111
    guide(x,y,60,80,5,-24,0,11)
    for xx in (-32,-16,0,16,32):
        for yy in (-23,23):q.circle(x+xx,y+yy,1.5,'',T,.15)
    for yy in (-7,7):q.circle(x,y+yy,1.7,'',T,.15)
    q.rect(x-6.7,y-13,13.4,26,'',L,.2,1.5)
    q.rect(x+11,y-28,26,56,'',L,.18,3)
    q.text(x,y+48,"ID 11     X = -24.00     Y = 0.00     Z = 18.00",10,R,"Mono","C")
    q.para(16,180,"从上方看，正中为提手、右侧为小件盒。标记中心在提手轴线左边 24。避免覆盖 10 个 M3 牙孔。相机根据标记方向算回提手中心。",173,11.7,6.2)
    x=302
    guide(x,y,52,64,3,0,15,12)
    for dx in (-15,15):q.circle(x+dx,y,8,"",V,.28)
    q.text(x,y+48,"ID 12     X = 0.00     Y = +15.00     Z = 26.00",10,R,"Mono","C")
    q.para(214,180,"两圆为吸盘理论密封范围，直径 16，中心距 30。标记靠近后边，不能进入密封带。载片置平，图案连续，测试面无孔且无丝印台阶。",181,11.7,6.2)
    q.notice(16,212,387,27,"定位目标","工件标记采用直接印刷，或厚度不超过 0.05 mm 的哑光薄膜。打样实测标记中心、角度与取件基准偏差。将图案定位误差、相机误差、关节误差与载荷挠度合并检查。",size=10.3)
    bar(q,15,263);q.text(195,264,"↑   +Y",12,R,"Bold")
    page(4,"相机内参标定板   /   13 × 9 内角点","14 × 10 方格     /     每格 18 mm     /     固定在平直硬板上，边缘至少留 15 mm 白边")
    for i in range(10):
        for j in range(14):
            if (i+j)%2==0:q.rect(84+18*j,64+18*i,18,18,INK)
    bar(q,27,104,100,True);bar(q,160,269,100)
    q.save();audit(q.path)
    check(q.path)
def check(path):
    import fitz
    cv.setNumThreads(2)
    with fitz.open(path)as pdf:
        def render(ix):
            img=pdf[ix].get_pixmap(dpi=165,colorspace=fitz.csGRAY)
            return np.frombuffer(img.samples,np.uint8).reshape(img.height,img.width)
        codes=render(0)
        corners,ids,_=cv.aruco.ArucoDetector(ARUCO).detectMarkers(codes)
        assert tuple(sorted(ids.flatten()))==s.CODE_IDS,ids
        for id,c in zip(ids.flatten(),corners):
            edge=float(np.mean(np.linalg.norm(np.roll(c[0],1,axis=0)-c[0],axis=1)))*25.4/165
            assert abs(edge-(24 if id<5 else 12))<.32,(id,edge)
        ok,p=cv.findChessboardCorners(render(3),PATTERN)
        assert ok and p.shape[0]==117
    print("all ten labels and 117 checker corners decoded from PDF")
if __name__=="__main__":main()
