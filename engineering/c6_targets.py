"""A4 1:1 C6 labels and placement, validated after PDF rasterization."""
from .paper import *
from .targets import mark,bar,ARUCO,cv,np
from .b99_targets import slot,SIZE
from .cassette import D,TAG_X
from a350.c6marks import CENTRES,tiles,INK
from . import profiles
import fitz

XS=(34.,82.,130.,178.)
def head(q,title,note):
    if q.num:q.c.showPage()
    q.num+=1;q.pages.append(title)
    key='P'+str(q.num)
    q.c.bookmarkPage(key);q.c.addOutlineEntry(title,key)
    q.rect(11,10,33,13,R);q.text(27.5,19.4,'A350',19,WT,'Mono','C')
    q.text(50,17.6,title,16,BK,'Bold')
    q.text(50,23.5,note,9.4,T)
    for y in [28.,191.]:q.line(11,y,286,y,BK,.38)
    q.text(11,197,'A4 横向    /    原大 100% 单面    /    禁止自动适合页面    /    放样前先量两轴    /    基准方向按贴装后俯视',9.5,T)
    q.text(286,197,'C6   +   V03E    /   %02d'%q.num,10.8,R,'Mono','R')
    bar(q,13,183);bar(q,281,51,100,True)
    q.text(181,184,'↑  +Y    上边朝立柱                +X  右侧工具座  →',10.6,R,'Bold','C')
def trim(q):
    head(q,'01    /    六槽承料盒识别片','哑白 PETG    ·    非反光黑墨    ·    撕除离型纸后总厚 0.20    ·    切口去毛边，短十字在成品之外    ·    试打先核尺寸')
    q.band(12,36,187,'PB4  和  W03    /    DICT_4X4_50','方形 16，R1.8，黑框 12')
    for x,i,t in zip(XS,(13,16,33,23),('横梁左','横梁右','入料座','出料座')):
        mark(q,i,x,67.,12.)
        q.text(x,86.,f'{i}    /    {t}',10.8,BK,'Bold','C')
    q.band(12,101,187,'C63    /    盖板四处','22 × 12，R1，墨区 20 × 10')
    for n,x in enumerate(XS):
        for dx,dy,w,h in tiles(n):q.rect(x+dx-w*.5,132.-dy-h*.5,w,h,'000000')
        for a in (-1,1):
            for b in (-1,1):
                u,v=x+11*a,132.+6*b
                q.line(u+a*.65,v,u+a*3,v,BK,.11);q.line(u,v+b*.65,u,v+b*3,BK,.11)
        q.text(x,151.,'C63-'+chr(65+n),11.8,BK,'Mono','C')
        q.text(x,158.,'左后  +Y  /  −X|右后  +Y  /  +X|左前  −Y  /  −X|右前  −Y  /  +X'.split('|')[n],9.6,T,'Cn','C')
    for j,(k,t)in enumerate([
        ('先记方向','在背纸写上编号和 +Y。沿短线延长方向裁切，修四角。白边、黑格均应完整。'),
        ('安装顺序','按第 2 页定位。盖板四块图案不同，均朝同一方向。贴片与透明板之间不留气泡。'),
        ('测量后使用','两条 100 mm 线分别复测，建议偏差在 ±0.15 内。贴片脱落、污损或翘起时重新制作。')]):
        q.text(209,43+j*45,k,11,R,'Bold')
        q.para(209,50+j*45,t,57,9.9,5.4,end=81+j*45)
def outline(q,cx,cy):
    from .projection import read_step
    loops,full=profiles.section(read_step(D/'STEP'/'C62.step'),.5)
    assert len(loops)==1 and len(full)==4
    p=loops[0];out=[]
    for (x,y,b),(u,v,_)in zip(p,p[1:]+p[:1]):
        out.append((cx+x,cy-y))
        if abs(b)>.0001:
            # Circular arc through the bulge midpoint. Arc centre offset
            # is to the left of an edge for positive b on minor arcs.
            k=(1.-b*b)/(4*b)
            a=(x+u)*.5-(v-y)*k;c=(y+v)*.5+(u-x)*k
            z=math.atan2(y-c,x-a);r=math.hypot(x-a,y-c)
            for t in np.linspace(z,z+4.*math.atan(b),24)[1:-1]:
                out.append((cx+a+r*math.cos(t),cy-c-r*math.sin(t)))
    q.lines(out,BK,.16,True)
    for (x,y),r in full:q.circle(cx+x,cy-y,r,'',BK,.16)
def overlay(q):
    head(q,'02    /    透明定位薄膜','印刷面朝上。用净外廓与孔心找正。细线仅作定位，不能转印到识别面。不得将整页贴到工装上。')
    cx,cy=72.,104.
    q.text(20.,41.,'C62    /    四孔 91.8 × 91.8',11,R,'Bold')
    outline(q,cx,cy)
    q.line(cx,cy-52.,cx,cy+52.,L,.11,dash=(3,1,.45,1))
    q.line(cx-41.,cy,cx+41.,cy,L,.11,dash=(3,1,.45,1))
    for n,(x,y)in enumerate(CENTRES):
        a,b=cx+x,cy-y
        q.rect(a-11,b-6,22,12,'',R,.16,1.)
        q.lines([(a-10,b-5),(a+10,b-5),(a+10,b+5),(a-10,b+5)],L,.12,True,dash=(1,.75))
        q.line(a,b-9,a,b+9,L,.1);q.line(a-14,b,a+14,b,L,.1)
        q.text(a,b+1.5,chr(65+n),12.,R,'Mono','C')
    q.text(cx,cy-14.,'↑    +Y',10.,T,'Bold','C')
    q.text(cx,164,'贴片中心    X = ±20.5     Y = ±30',10.,T,'Bold','C')
    u,v=205.,68.
    q.text(149.,41.,'PB2L    /    正面向上，沉孔在下',11,R,'Bold')
    q.rect(u-55.5,v-13,111,26,'',BK,.16,2)
    for x in (-53.,53.):
        for y in (-8.,8.):q.circle(u+x,v+y,1.45,'',BK,.16)
    q.rect(u-6.7,v-13.,13.4,26.,'',L,.14,1.5)
    for y in (-7.,7.):q.circle(u,v+y,1.7,'',T,.16)
    for x,k in zip(TAG_X,('13','16')):slot(q,u+x,v,k)
    q.text(u,91.,'贴片中心    X = −19  /  +29     Y = 0',10.,T,'Bold','C')
    q.band(145,105,119,'WB1    /    正中凹座','局部 1∶1')
    q.rect(156.5,126.5,17,17,'',BK,.16,2)
    slot(q,165,135,'')
    q.para(184,125,'入料 33，出料 23。凹座和贴片均对正 +Y。贴好后，标记面比支承面低 0.05。',79,10.,5.3,end=149)
    q.para(145,156,'保留原基准 1 至 4 以及吸盘 12、32、22。撤下 21、31 和多余码片。更换贴片后重采正负样本。',119,10.,5.3,end=173)

def main():
    q=Sheet(D/'A350-C6-Labels.pdf','C6 识别贴片与定位薄膜','CF',SIZE)
    trim(q);overlay(q);q.save()
    assert audit(q.path,SIZE)==2
    with fitz.open(q.path)as doc:
        for dpi in (150,300,420):
            pix=doc[0].get_pixmap(dpi=dpi,colorspace=fitz.csGRAY)
            im=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)
            c,ids,_=cv.aruco.ArucoDetector(ARUCO).detectMarkers(im)
            assert sorted(ids.ravel())==[13,16,23,33],ids
            for corners in c:
                length=np.linalg.norm(np.roll(corners[0],-1,axis=0)-corners[0],axis=1)*25.4/dpi
                assert max(abs(length-12))<.37 and corners[0][1,0]>corners[0][0,0]+10
            for x,rows in zip(XS,INK):
                for j,row in enumerate(rows):
                    for i,s in enumerate(row):
                        u,v=map(round,np.array([x-9.+2*i,132.-4.+2*j])*(dpi/25.4))
                        assert (im[v,u]<128)==bool(int(s))
            print('decoded',len(c),'ArUco and 200 witness cells at',dpi,'dpi')
if __name__=='__main__':main()
