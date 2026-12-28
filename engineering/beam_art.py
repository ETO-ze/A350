"""Full-scale printable codes, laser centre lines and the physical label layout."""
import numpy as np
from a350.beammarks import ANCHORS,INK,EDGE,pattern,artwork,dictionary
from .beam import OUT,WORK,REFERENCE
from .geometry import bbox
from .projection import read_step
from .dock_mark import GLYPH
from .paper import Sheet,U,BK,WT,LG,R,G,B,T,GR,audit
from .export import triangles
from .qc_request import write
PDF=OUT/'A350-GB7.pdf'
FONT={**GLYPH,'B':'0006364543330342413000 0333','C':'4536160501103041','D':'00062645312400',
      'N':'00064046','S':'451605042343413000','X':'0640 0046','Y':'062346 2320',
      '+':'2125 0343','-':'0343',
      '6':'4636050110304142331302','7':'064610','8':'1030414233130405163645443313020110',
      '9':'0010434536160504134341'}
FONT['B']='0006364544330323 3342413000'
FONT['D']='00062645312000'
def txt(label,x,y,h,angle=0.):
    w=h/6.;theta=np.radians(angle)
    A=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
    for j,k in enumerate(label):
        for line in FONT[k].split():
            xy=np.array([int(ch)for ch in line],float).reshape(-1,2)
            xy=(xy+[j*6.-(len(label)*3.-1.),-3.])*w
            yield ((xy@A.T)+[x,y]).round(6).tolist()
def graphic(k):
    parts=[]
    if k=='GB1':
        for (x,y),letter in zip(REFERENCE,'ABCD'):
            parts+=list(txt(letter,x*34./60.,y,3.8))
            for i in range(4):
                angles=np.radians(i*90.+np.linspace(-35,35,37))
                xy=np.stack([x+19.5*np.cos(angles),y+19.5*np.sin(angles)],axis=1)
                parts.append(xy.round(6).tolist())
        parts+=list(txt('PAN',123,6,3.8))
        parts+=[[[114.,-6.],[132.,-6.]],[[129.,-7.75],[132.,-6.],[129.,-4.25]]]
        parts+=list(txt('A350',-122,2,4.))
        parts+=list(txt('GB1',-122,-5,3.1))
    else:
        for name,angle in [('X+',0),('X-',180),('Y+',90),('Y-',-90)]:
            a=np.radians(angle)
            parts+=list(txt(name,68.*np.cos(a),68.*np.sin(a),2.65,angle))
        parts+=list(txt(k,64.,29.,4.,90))
        parts+=list(txt('A350',-64.,-29.,3.85,90))
        for x,y,angle in [(-60.,30.,180.),(-60.,-30.,180.),(22.,-65.,-90.)]:
            x,y=(x,y)if k=='GB2'else(x, np.sign(y)*17. if x<0 else y)
            # The small open arrow on the rim points inward toward a stop.
            t=np.radians(angle);r=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])
            parts.append(((np.array([[2.,-1.8],[0.,0.],[2.,1.8]])@r.T)+[x,y]).round(6).tolist())
    return parts
def check(k,lines):
    import shapely as sh
    part=read_step(WORK/(k+'.step'))
    v,f=triangles(part,.005,.075)
    z=bbox(part)[-1,2]
    triangles_=v[f[np.max(abs(v[f,2]-z),axis=1)<1.e-4],:2]
    skin=sh.union_all(sh.polygons(triangles_))
    ink=sh.multilinestrings([sh.LineString(v)for v in lines])
    labels=sh.union_all([sh.box(x-7.5,y-7.5,x+7.5,y+7.5)for x,y in ANCHORS[k].values()])
    dw=sh.distance(ink,skin.boundary);dt=sh.distance(labels,skin.boundary)
    assert skin.covers(ink)and dw>.3,(k,dw,sh.difference(ink,skin))
    assert skin.covers(labels)and dt>.20,(k,dt)
    assert sh.distance(ink,labels)>1.
    return [len(lines),round(dw,5),round(dt,5),round(sh.distance(ink,labels),5)]
def mark(k):
    from ezdxf import new,readfile,units
    p=OUT/(k+'-Mark.dxf')
    doc=new('R2010',units=units.MM)
    doc.layers.add('MARK',color=7)
    doc.layers.add('GB7_OUTLINE',color=2,plot=0)
    doc.layers.add('REFERENCE',color=4,plot=0)
    m=doc.modelspace()
    lines=graphic(k)
    stats=check(k,lines)
    for line in lines:m.add_lwpolyline(line,dxfattribs={'layer':'MARK'})
    for x,y in ANCHORS[k].values():
        m.add_lwpolyline([(x+a*7.5,y+b*7.5)for a,b in [(-1,-1),(-1,1),(1,1),(1,-1)]],close=True,dxfattribs={'layer':'GB7_OUTLINE'})
    m.add_point((0.,0.),dxfattribs={'layer':'REFERENCE'})
    doc.saveas(p)
    again=readfile(p)
    assert again.units==units.MM and not again.audit().has_errors
    a=[i for i in again.modelspace()if i.dxf.layer=='MARK']
    for g,v in zip(a,lines,strict=True):assert np.allclose(g.get_points('xy'),v)
    return [k,*stats]
def label(q,cx,cy,n):
    # The PDF page Y axis points down. The CAD label Y axis points up.
    for x,y,w,h in artwork(n,(cx,-cy)):q.rect(x-w/2,-y-h/2,w,h,'000000')
    for i in (-1,1):
        for j in (-1,1):
            x=cx+7.5*i;y=cy+7.5*j
            q.line(x+.45*i,y,x+2.*i,y,BK,.15);q.line(x,y+.45*j,x,y+2.*j,BK,.15)
def printables():
    q=Sheet(PDF,'A350     /     GB7 量座光学贴片','GB7',(210.,297.))
    for plate in range(2):
        if plate:q.c.showPage()
        q.c.bookmarkPage('p'+str(plate))
        q.c.addOutlineEntry('光学贴片'if not plate else'定位与方向', 'p'+str(plate))
        q.text(14,20,'A350',21,R,'Mono')
        q.text(47,20,'GB7   /   '+('按原尺寸打印'if not plate else'贴装方向与核对'),16,BK,'Bold')
        q.line(14,26,196,26,BK,.38)
        q.text(14,286,'GB7     ·     mm     ·     DR1',9,T,'Mono')
        q.text(196,286,f'{plate+1} / 2',10,R,'Mono','R')
        if not plate:
            q.para(14,35,'A4 纵向，100% 打印，禁用适应纸张。只裁十个角线内的方块。黑方边长 11.20，白底 15 × 15，成品连胶厚 0.15。每张标签上边均朝对应零件的 +Y。',182,10.2,5.8,end=51)
            for k,y,seq in [('GB1',73,[68,69]),('GB2',124,[60,61,62,63]),('GB3',175,[64,65,66,67])]:
                q.text(14,y+1.4,k,14,R,'Mono')
                for i,n in enumerate(seq):
                    cx=52.+i*41.
                    label(q,cx,y,n)
                    q.text(cx,y+15.,str(n),11,BK,'Mono','C')
                    x,y1=ANCHORS[k][n]
                    q.text(cx,y+20.,f'{x:g} , {y1:g}',9,T,'Mono','C')
            q.para(14,212,'每次只裁一张，按编号贴好后再裁下一张。黑方和白边不得覆亮膜。保留上下左右方向，禁止镜像。黑色用单色实填，裁掉角线。',181,10.3,5.8,end=228)
            q.line(24,251,124,251,BK,.2)
            for k in range(11):
                x=24+10*k;q.line(x,247,x,253,BK,.2)
            q.text(74,259,'100 mm',10,BK,'Mono','C')
            q.rect(163,236,30,30,'',BK,.18)
            q.text(178,253,'30 × 30',10,BK,'Bold','C')
            q.text(14,271,'实印后同时核对水平和竖直方向，变形或缩放须重新打印。',9.5,T)
        else:
            q.para(14,36,'从装载侧朝下看。点位按各零件中心给出，右为 +X，上为 +Y。角标不随边线旋转。下图是位置图，禁止直接剪贴。',182,10.2,5.8,end=51)
            for k,cx,cy,scale,width,height in [('GB1',105.,96.,.52,276,152),('GB2',59.,194.,.55,144,144),('GB3',151.,194.,.55,144,144)]:
                q.rect(cx-width*scale/2,cy-height*scale/2,width*scale,height*scale,LG,T,.2,3.)
                q.text(cx,cy+2.,k,18,BK,'Mono','C')
                q.text(cx,cy-11,'+Y',10,T,'Mono','C')
                q.text(cx+22,cy+1,'+X',10,T,'Mono','C')
                for n,(x,y)in ANCHORS[k].items():
                    a=cx+x*scale;b=cy-y*scale
                    q.rect(a-4.,b-4.,8.,8.,R,r=.5)
                    q.text(a,b+1.3,str(n),10,WT,'Mono','C')
            q.para(14,247,'GB1 两张在秤盘端。GB2 用于 C6、B99。GB3 用于 P1。定位靠左侧两点和下方一点。量座转向时整组角标随座转，不在不同方向间重复贴。',182,10.2,5.8,end=264)
            q.text(14,273,'标记仅供离机拍照，不能代替载荷测量、贴合检查或工位视觉标定。',9.6,R,'Bold')
    q.c.save()
    assert not q.unsupported,q.unsupported
    assert audit(PDF,(210.,297.))==2
def recover():
    import fitz,cv2 as cv
    out=[];q=fitz.open(PDF)
    for dpi in (150,300,600):
        im=q[0].get_pixmap(dpi=dpi,colorspace=fitz.csGRAY)
        gray=np.frombuffer(im.samples,np.uint8).reshape(im.height,im.width)
        corners,ids,_=cv.aruco.ArucoDetector(dictionary()).detectMarkers(gray)
        assert ids is not None and sorted(ids.ravel())==list(range(60,70)),ids
        for code,pts in zip(ids.ravel(),corners,strict=True):
            a=pts[0];d=np.roll(a,-1,axis=0)-a
            assert d[0,0]>0 and d[1,1]>0
            sizes=np.linalg.norm(d,axis=1)*25.4/dpi
            assert max(abs(sizes-INK))<.32
            out.append([dpi,int(code),*sizes.round(4)])
    write(OUT/'Print.csv','dpi id top right bottom left'.split(),out)
def main():
    out=[mark(k)for k in ANCHORS];print(out,flush=True)
    write(OUT/'Marks.csv','part polylines min_to_border_mm label_to_border_mm min_to_label_mm'.split(),out)
    write(OUT/'Tiles.csv','part id x_mm y_mm width_mm ink_mm'.split(),
          [[k,n,x,y,EDGE,INK]for k,g in ANCHORS.items()for n,(x,y)in g.items()])
    printables()
    recover()
if __name__=='__main__':main()
