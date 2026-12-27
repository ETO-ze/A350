"""A4 true-size PB4 and W03 trim sheet and overlay. No scaling by a PDF viewer."""
from .targets import mark,bar,ARUCO,cv,np
from .paper import *
from a350.fixtures import TAG_X,RIGHT
import fitz
DIR=ROOT/'mechanical'/'B99'
SIZE=(297.,210.)
def header(q,title,sub):
    if q.num:q.c.showPage()
    q.num+=1;q.pages.append(title)
    key='P'+str(q.num);q.c.bookmarkPage(key);q.c.addOutlineEntry(title,key)
    q.rect(11,10,33,13,R);q.text(27.5,19.4,'A350',19,WT,'Mono','C')
    q.text(50,17.6,title,16,BK,'Bold')
    q.text(50,23.5,sub,9.4,T)
    q.line(11,28,286,28,BK,.38)
    q.line(11,191,286,191,BK,.38)
    q.text(11,197,'A4 横向    /    100% 原大    /    关闭适合纸张、双面和省墨    /    两轴校尺后使用    /    放样辅助',9.5,T)
    q.text(286,197,'B99   P1   /   %02d'%q.num,10.8,R,'Mono','R')
    bar(q,13,183);bar(q,281,51,100,True)
    q.text(177,184,'↑  +Y    上边朝立柱                 +X  右侧工具座  →',10.6,R,'Bold','C')
def targets(q):
    header(q,'识别贴纸    /    B99 载具与定位座','DICT_4X4_50    ·    黑色外框 12 × 12    ·    白边 2    ·    成品 16 × 16，R1.8    ·    哑白 PETG 含胶 0.20')
    q.band(12,36,183,'01   /   PB4    横梁上方','13 和右侧码配对')
    for j,(i,label)in enumerate([(13,'左侧共用'),(RIGHT['S2'],'右侧 S2'),(RIGHT['FIO'],'右侧 FIO1')]):
        x=40+61*j
        mark(q,i,x,69,12)
        q.text(x,89,f'ID {i}    {label}',10.4,BK,'Bold','C')
    q.band(12,104,183,'02   /   W03    WB1 槽底','两工位各取一枚')
    for j,(i,label)in enumerate([(33,'T1 入料'),(23,'T1 出料')]):
        x=40+61*j
        mark(q,i,x,137,12)
        q.text(x,157,f'ID {i}    {label}',10.4,BK,'Bold','C')
    for j,(title,msg)in enumerate([
      ('先标背纸','背纸上写 ID 和 +Y，再沿短线延长方向裁外轮廓。修圆角，黑框四周完整留白。'),
      ('按板型选一对','S2 用 13 与 14。FIO1 用 13 与 15。两套同时备料时左码另印一张。视野里一次只留一副。'),
      ('换下旧空槽码','原 W11 上的 31、21 随座撤走。保留 1 至 4 和 T2 的 12、32、22。')]):
        q.text(207,43+j*44,title,11,R,'Bold')
        q.para(207,50+j*44,msg,57,10,5.3,end=83+j*44)
    q.notice(133,119,62,43,'贴完移出余料','把备件、背纸和整页打印样张移出视野。若码重复、缺边、反向或有反光，重新制作。',size=9.8)
def overlay(q):
    header(q,'定位薄膜    /    按孔与外缘复核','按印刷面朝上叠合，禁止翻面。虚线为黑框位置。灰线只印在透明工装上，不转印到白贴纸。')
    for cx,cy in [(76,74),(76,142)]:
        label='S2' if cy==74 else 'FIO'
        q.text(20.5,cy-23,'PB2    /    '+('S2' if label=='S2'else'FIO1'),11,R,'Bold')
        q.rect(cx-55.5,cy-13,111,26,'',BK,.16,2)
        for x in (-53,53):
            for y in (-8,8):q.circle(cx+x,cy+y,1.45,'',BK,.17)
        q.rect(cx-6.7,cy-13,13.4,26,'',T,.15,1.5)
        for y in (-7,7):q.circle(cx,cy+y,1.7,'',T,.14)
        for x,i in zip(TAG_X,(13,RIGHT[label])):
            slot(q,cx+x,cy,str(i))
        q.text(cx,cy+19,'贴纸中心    X = −19  /  +29        Y = 0',9.8,T,'Bold','C')
    cx,cy=202,101
    q.text(144,38,'WB1    /    入料 33 或出料 23',11,R,'Bold')
    q.rect(cx-58.8,cy-58,117.6,116,'',BK,.15,6)
    q.rect(cx-57,cy-55.5,114,111,'',L,.14,3)
    for x in (-49,49):
        for y in (-37,37):
            for r in (4.2,2.25):q.circle(cx+x,cy+y,r,'',BK,.13)
    q.rect(cx-8.5,cy-8.5,17,17,'',L,.13,2)
    slot(q,cx,cy,'')
    q.text(cx,cy+20,'W03 中心    X = 0     Y = 0',10,T,'Bold','C')
    q.para(156,166,'对齐外边和四孔。标记中心线与零件坐标轴平行。贴完验黑框、中心距与 0.05 下沉量。',105,9.5,5,end=177)
def slot(q,x,y,tag):
    q.rect(x-8,y-8,16,16,'',R,.16,1.8)
    q.lines([(x-6,y-6),(x+6,y-6),(x+6,y+6),(x-6,y+6)],T,.14,True,dash=(1,.75))
    q.line(x-10,y,x+10,y,L,.09);q.line(x,y-10,x,y+10,L,.09)
    q.text(x,y+1.6,tag,12,R,'Mono','C')
def main():
    q=Sheet(DIR/'A350-B99-Labels.pdf','B99 标识片放样','BT',SIZE)
    targets(q);overlay(q);q.save();assert audit(q.path,SIZE)==2
    cv.setNumThreads(2)
    with fitz.open(q.path)as doc:
        for dpi in (150,300,420):
            p=doc[0].get_pixmap(dpi=dpi,colorspace=fitz.csGRAY)
            a=np.frombuffer(p.samples,np.uint8).reshape(p.height,p.width)
            corners,ids,_=cv.aruco.ArucoDetector(ARUCO).detectMarkers(a)
            assert sorted(ids.ravel())==[13,14,15,23,33]
            for i,c in zip(ids.ravel(),corners):
                span=np.linalg.norm(np.roll(c[0],-1,axis=0)-c[0],axis=1)*25.4/dpi
                assert max(abs(span-12))<.37 and c[0][1,0]>c[0][0,0]+10,(i,span)
            print('Decoded 5 upright 12 mm tags at',dpi,'dpi')
if __name__=='__main__':main()
