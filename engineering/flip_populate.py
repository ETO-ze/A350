"""Print atlas of all 510 placements from CAM openings and component envelopes."""
import math
from collections import defaultdict
from pathlib import Path
import json
from .paper import (Sheet, width, audit, U, BK, B, R, V, T, G, PB, LG, GR, WR, L, WT, fmt, ROOT)
from .flip_index import (F, OUT, GUIDE, lists, registry, data, pads, span, uv, read, project)
from .flip_cam import sha, HOLES
from .export import writecsv

CARDS=ROOT/'build/blender/Flip99/cards'
INK={'S2':'125E55','FIO':'90203B'}
STAGE={'Top':'正面贴片','Bottom':'背面贴片','Through':'正面直插'}
PLATE={'S2':'S2','FIO':'FIO1'}
DIRECTORY=[(30,'S2',0,183),(31,'S2',183,366),(32,'FIO',0,144)]
DARK='214552'
GOLD='EDCA7E'
VIEW='坐标从所见面的左下角量起，北端在上。背面左右已翻转。图中点位只供手工核对，不能直接用于贴片机。'
FONT='Mono'


def goto(q,x,y,w,h,page):
    q.c.linkRect('', 'page'+str(page),(x*U,(q.H-y-h)*U,(x+w)*U,(q.H-y)*U),relative=0,thickness=0)


def nav(q):
    bands=[(1,'目录'),(30,'S2    C1 – R16'),(31,'S2    R17 – Y1'),(32,'FIO1    C1 – U13')]
    for j,(target,caption) in enumerate(bands):
        x=[13,40,91,142][j]
        w=[25,49,49,54][j]
        sel=q.num==target
        q.rect(x,266.2,w,8.35, B if sel else PB)
        q.text(x+w/2,271.94,caption,9.55,WT if sel else B,'Bold','C')
        goto(q,x,266.,w,9.,target)
    q.text(204,272,'板号',9,T)
    q.line(214,273,252,273,L)
    q.text(260,272,'核对',9,T)
    q.line(270,273,304,273,L)
    q.text(312,272,'日期',9,T)
    q.line(322,273,349,273,L)
    prev=32 if q.num==1 else q.num-1
    nxt=1 if q.num==32 else q.num+1
    for x,target,txt in [(356,prev,'上一页'),(383,nxt,'下一页')]:
        q.rect(x,266.2,24,8.35,LG)
        q.text(x+12,272,txt,9.4,B,'Bold','C')
        goto(q,x,266.2,24,8.35,target)


def first(q):
    q.begin('装件索引','S2 与 FIO1    /    按板面核对元件',
            '先用右侧位号区间找页，再按图中的 1 脚和表内物料核对。每个位号只列一次。区域编号只表示图页。',VIEW)
    q.img(CARDS/'S2.png',13,39,196,130)
    q.img(CARDS/'FIO.png',13,173,87,58)
    q.img(CARDS/'RearS.png',105,173,104,69.33)
    q.text(13,239,'FIO1   /   正面',9.6,R,'Bold')
    q.text(105,250,'S2   /   从背面看',9.6,V,'Bold')
    q.text(13,257.6,'图中采用制板图层与元件示意外形。支架用于断能定位，热工艺另行安排。',9.3,T)
    q.band(220,39,187,'从位号查起','点击蓝色区域',B)
    def jump(y,k,a,b,n):
        q.rect(220,y,187,16,PB)
        q.rect(220,y,24,16,INK[k])
        q.text(232,y+10.65,PLATE[k],14,WT,'Mono','C')
        q.text(250,y+10.55,a+'  –  '+b,14,B,'Mono')
        q.text(383,y+10.55,f'AP{n:02}',14,B,'Mono','C')
        goto(q,220,y,187,16,n)
    jump(50,'S2','C1','R16',30)
    jump(68,'S2','R17','Y1',31)
    jump(86,'FIO','C1','U13',32)
    q.band(220,112,187,'按板面和区域翻页','共 510 件',DARK)
    for i,(label,caption,n,ids) in enumerate((
        ('S2','正面贴片与混装',316,range(2,18)),('S2','背面电阻',28,range(18,20)),
        ('S2','正面直插',22,range(20,22)),('FIO','正面贴片',111,range(22,28)),
        ('FIO','正面直插',33,range(28,30)))):
        y=(124,154,170,186,202)[i]
        q.text(220,y+7.5,PLATE[label],10.8,INK[label],'Mono')
        q.text(235,y+7.4,caption,9.55,BK,'Bold')
        q.text(277,y+7.5,str(n),10.25,T,'Mono','R')
        for j,t in enumerate(ids):
            u,z=282.5+(j%8)*15.75,y+(j//8)*12.8
            q.rect(u,z,14.3,11.1,LG,B,.16,.75)
            q.text(u+7.15,z+7.52,f'{t:02}',12,B,'Mono','C')
            goto(q,u,z,14.3,11.1,t)
    q.notice(220,223,187,35,'翻面时确认箭头仍朝北',
             'S2 的 J6 只在 AP06 登记，包含正面 12 个贴片焊盘和 4 个屏蔽槽。U10 的底部触点需在安装前对准。核背面电阻请看 AP18、19。两板均须按原厂封装图与实物标识确认方向。',size=9.45)
    nav(q)


def marker_position(b,z,cx,cy,pin,r):
    # Fit the reference inside its own body without hiding the pin-one centre.
    w,h=b.w*z,b.h*z
    angle=90 if h>w else 0
    length,depth=max(w,h),min(w,h)
    for n in (12.5,11.4,10.7,10,9.5,9.0,8.6,8.1,7.7,7.3,6.95,6.4,6.1):
        bw=width(b.ref,n,'Mono')+.35
        bh=.31*n+.18
        if bw>length-.22 or bh>depth-.15:
            continue
        dw,dh=((bw,bh) if not angle else (bh,bw))
        dx,dy=max(0,(w-dw-.22)/2),max(0,(h-dh-.22)/2)
        for qx,qy in [(0.,0.),(0.,dy),(0.,-dy),(dx,0.),(-dx,0.),(dx,dy),(-dx,-dy),(dx,-dy),(-dx,dy)]:
            x,y=cx+qx,cy+qy
            m=math.hypot(max(0,abs(x-pin[0])-dw/2),max(0,abs(y-pin[1])-dh/2))
            if m>r+.12:
                return x,y,n,angle,dw,dh
    raise ValueError((b.ref,z,w,h,cx,cy,pin,r))


def plot(q,d,group,side):
    x0,y0,sz=19,48,197.
    ux,uy,vx,vy=span(d,group)
    size=min((sz-7.)/(vx-ux),(sz-7.)/(vy-uy),11.)
    xmid,ymid=(ux+vx)*.5,(uy+vy)*.5
    zoom=sz/size
    xmid=min(99.-zoom/2+1.2,max(zoom/2-1.2,xmid))
    ymid=min(99.-zoom/2+1.2,max(zoom/2-1.2,ymid))
    def to(x,y):
        return x0+sz/2+(x-xmid)*size,y0+sz/2+(ymid-y)*size
    def pinview(p):
        return to(*project(p.site,side))
    def origin(p):
        return to(*project(p,side))
    qq=q.c
    q.rect(x0,y0,sz,sz,LG)
    qq.saveState()
    clip=qq.beginPath()
    clip.rect(x0*U,(q.H-y0-sz)*U,sz*U,sz*U)
    qq.clipPath(clip,stroke=0,fill=0)
    q.rect(*to(0.,99.),99*size,99*size,'F2F6F5',DARK,.32)
    for i in range(5,99,5):
        q.line(*to(i,0),*to(i,99),'CDDCDB'if not i%10 else'E2EBE9',.15)
        q.line(*to(0,i),*to(99,i),'CDDCDB'if not i%10 else'E2EBE9',.15)
    for xy,hole in d.npth.items():
        q.circle(*origin(xy),hole*.5*size,WT,L,.25)
    for xy,diameter in d.vias.items():
        px,py=origin(xy)
        if x0-1<=px<=x0+sz+1 and y0-1<=py<=y0+sz+1:
            q.circle(px,py,diameter*.5*size,'D4DFDE')
    for b in d.bodies.values():
        if b.side!=side:
            continue
        x,y=to(*uv(b))
        if b.shape=='cylinder':
            q.circle(x,y,size*b.w/2,'E8EEEE','CAD4D4',.13)
        else:
            q.rect(x-size*b.w/2,y-size*b.h/2,size*b.w,size*b.h,'E8EEEE','CAD4D4',.13)
    ids={v.ref for v in group}
    for p in list(d.pads.values())+d.misc:
        if p.window(side) is None:
            continue
        x,y=pinview(p)
        g=d.copper[side][p.site]
        a,b,c,e=g.bounds
        w,h=c-a,e-b
        if x+size*w/2<x0 or x-size*w/2>x0+sz or y+size*h/2<y0 or y-size*h/2>y0+sz:
            continue
        hot=p.ref in ids
        radius=min(w,h)/2 if g.area<w*h*.997 else 0.
        q.rect(x-w*size/2,y-h*size/2,size*w,size*h,GOLD if hot else 'D4DCD9',
               G if hot else '',.14,radius*size)
        if p.drill:
            high=p.slot or p.drill
            q.rect(x-size*p.drill/2,y-size*high/2,size*p.drill,size*high,WT,
                   G if hot else L,.12,size*p.drill/2)
    positions=[]
    for r in group:
        px,py=pinview(d.pads[r.ref+'.1'])
        x,y=to(*uv(r))
        w,h=size*r.w,size*r.h
        r1=max(.48,min(1.02,size*.147))
        loc=marker_position(r,size,x,y,(px,py),r1)
        if r.shape=='cylinder':
            q.circle(x,y,w/2,'',DARK,.37)
        else:
            q.rect(x-w/2,y-h/2,w,h,'',DARK,.32,min(.55,w/6,h/6))
        u,v,n,angle,ww,hh=loc
        q.rect(u-ww/2,v-hh/2,ww,hh,'F8FAF9',r=.28)
        q.text(u-(n*.111 if angle else 0.),v+(n*.111 if not angle else 0.),r.ref,n,DARK,'Mono','C',rot=angle)
        q.circle(px,py,r1,R,WT,.18)
        assert min(u-ww/2-x0,v-hh/2-y0,x0+sz-u-ww/2,y0+sz-v-hh/2)>.1,(q.num,r.ref)
        positions.append([q.num,d.key,side,r.ref,round(u,5),round(v,5),round(ww,5),round(hh,5),
                          round(px,5),round(py,5),round(r1,5),round(size,8),round(xmid,8),round(ymid,8),117.5,146.5])
    qq.restoreState()
    q.rect(x0,y0,sz,sz,'',L,.24)
    for i in range(0,100,5):
        a,t=to(i,i)
        if x0+2<a<x0+sz-2:
            q.line(a,y0+sz,a,y0+sz+1,T,.15)
            if i%10==0 or size>=4:
                q.text(a,y0+sz+4.7,str(i),8.8,T,'Mono','C')
        if y0+2<t<y0+sz-2:
            q.line(x0-1,t,x0,t,T,.15)
            if i%10==0 or size>=4:
                q.text(x0-1.6,t+1,str(i),8.8,T,'Mono','R')
    q.text(19,42.5,'从背面看' if side=='Bottom' else '从正面看',11.2,INK[d.key],'Bold')
    q.text(69,42.5,'北端在上',10.5,T,'Bold')
    q.circle(114,41.3,1.15,R)
    q.text(117,42.5,'1 脚',10.5,R,'Bold')
    q.text(216,42.5,f'局部放大约 {size:.2f} 倍',9.5,T,'Cn','R')
    q.text(19,257.9,'深框为本页元件，浅色为邻件。边框采用装配包络，色点标出焊盘中心。',9.7,T)
    return positions


def banks(q,d,items):
    q.text(16,42.5,'从背面看    /    4 组 4.7 kΩ',11.25,V,'Bold')
    q.text(215,42.5,'红点标 1 脚，下方为 2 脚网络和 X 坐标',9.5,T,'Cn','R')
    out=[]
    for j,tag in enumerate('AZYX'):
        row=items[5*j:5*j+5]
        s=9.4
        u0,v0=uv(row[2])
        cx,cy=120.,66.+51.1*j
        q.rect(13,cy-18,203,46,LG)
        q.rect(13,cy-18,1.1,46,V)
        q.text(20,cy-6,tag,22,V,'Mono')
        q.text(20,cy+2.3,f'第 {5*j+1}–{5*j+5} 行',9,T,'Bold')
        q.text(20,cy+10.,'1 脚在上',9.,T)
        q.text(20,cy+17.2,'2 脚在下',9.,T)
        for b in row:
            a,z=pads('S2',b.ref)
            assert z.net.startswith(tag)
            xv,yv=uv(b)
            x=cx+(xv-u0)*s
            assert abs(yv-v0)<.001 and a.y==18.48 and z.y==16.48
            for p in (a,z):
                x0,y0,x1,y1=d.copper['Bottom'][p.site].bounds
                w,h=(x1-x0)*s,(y1-y0)*s
                q.rect(x-w/2,cy+(v0-p.y)*s-h/2,w,h,GOLD,G,.21,.22)
            q.rect(x-b.w*s/2,cy-b.h*s/2,b.w*s,b.h*s,'',DARK,.4,.6)
            q.rect(x-5.5,cy-2.8,11,5.6,WT,r=.35)
            q.text(x,cy+1.49,b.ref,12.4,DARK,'Mono','C')
            q.circle(x,cy-s,1.18,R,WT,.18)
            q.text(x,cy+20.05,z.net,10.9,V,'Mono','C')
            q.text(x,cy+25.1,fmt(xv),9.55,T,'Mono','C')
            out.append([q.num,d.key,'Bottom',b.ref,x,cy,11.,5.6,x,cy-s,1.18,s,u0,v0,cx,cy])
        q.text(185,cy-8.2,'Y  18.48',10.2,R,'Mono')
        q.text(185,cy+10.75,'Y  16.48',10.2,V,'Mono')
        q.text(185,cy+20.15,'2 脚网络',9.4,V)
        q.text(185,cy+25.15,'背面 X',9.4,T)
    q.text(15,257.9,'按背面从左向右依次为 A、Z、Y、X。四个局部分开绘制，组间留白不代表实物间距。',9.4,T)
    return out


def pulls(q,d,items,x):
    q.text(x,139,'同一列 8 个下拉电阻    /    从上到下',10.5,V,'Bold')
    q.text(x,146,'核一遍输出基极线，再核右侧共地端。',9.4,T)
    rows=[]
    for b in items:
        one,two=pads(d.key,b.ref)
        assert one.net.startswith('DO')and two.net=='GND'
        rows.append([b.ref,one.net,fmt(99-one.x),two.net,fmt(99-two.x),fmt(one.y),''])
    q.tbl(x,151,[22,32,26,30,26,28,17],['位号','左侧 1 脚','左 X','右侧 2 脚','右 X','两脚 Y','核'],
          rows,h=8.1,size=9.85,em=(0,),font='Mono',align=(2,4,5),box=True)


def zone(q,page,label,stage,number,count,items):
    d=data(label)
    side='Bottom' if stage=='Bottom' else 'Top'
    assert page==q.num+1 and all(b.side==side for b in items)
    title=f'{PLATE[label]}    /    {STAGE[stage]}    /    区域 {number:02d}   ·   {count:02d}'
    extra='从背面看，X 已翻转。'if side=='Bottom'else '装件面朝上。'
    q.begin(f'{len(items)} 个位号    /    {side}',title,
            extra+'表格列出本面 1 脚中心和对应网络。位号可跳回总索引。混装 USB-C 的屏蔽脚在背面核对。',VIEW)
    boxes=banks(q,d,items) if page==18 else plot(q,d,items,side)
    x=225
    q.text(x,42.5,'用料与 1 脚位置',11.2,INK[label],'Bold')
    q.text(406.5,42.5,'按实物逐件核对，允许分批记录',9.3,T,'Cn','R')
    rows=[]
    for j,b in enumerate(items,1):
        val=d.pnp[b.ref]
        a=d.pads[b.ref+'.1']
        u,v=project(a.site,side)
        rows.append([j,b.ref,val['Value'],val['MPN'],val['LCSC'],a.net,fmt(u),fmt(v),''])
    y=q.tbl(x,48,[8.5,14,23,43,21,23,19.5,19.5,10],
          ['行','位号','参数','订货型号','料号','1 脚网络','X','Y','核'],rows,
          h=8.15,size=9.15,font='Mono',em=(1,),align=(0,1,6,7),pad=1.2,box=True)
    for j,b in enumerate(items):
        goto(q,x+8.4,48+(j+1)*8.15,14,8.15,directory(label,b.ref))
    if page==19:
        pulls(q,d,items,x)
    # Use the remaining area for orientation and process constraints.
    names={b.ref for b in items}
    if 'J6'in names and label=='S2':
        note='J6 的开口朝板上沿，12 个正面焊盘、4 个屏蔽长槽和 2 个定位孔分开核对。背面看脚 13 的 X 为 25.675。'
    elif 'U10'in names and label=='S2':
        note='U10 为 LGA，触点在底面。先确认封装底视图与顶视 1 脚的对应关系。安装后另做底部焊点检查。'
    elif 'U3'in names and label=='S2':
        note='U3 为 LQFP100，1 脚在左上。按四边逐排复核偏移和连锡，先核封装标记，勿只按丝印文字方向放置。'
    elif names.intersection({'C65','J7'}) and label=='S2':
        note='此区域靠近固定柱。C65.1 与 J7.5 在双框状态下挡直上量规。先做正面贴片，保持单底框或移出支架。'
    elif label=='FIO' and stage=='Through' and 'Q1'in names:
        note='Q1–Q4 文字朝板下边，金属背板接 D。J12–J15 位于同一板边。与背视图核对时 X 取 99 减正视值。'
    elif side=='Bottom':
        note='此页均为背面 0805 电阻。按阻值和料号分盘。背视图的 1 脚只用于核网络，X 坐标已经换到背面。'
    elif stage=='Through':
        note='从正面核对插接方向和 1 脚。翻面前单独固定松动件。核对孔位和背面净空后，逐一记录引脚和相邻焊盘。'
    else:
        note='先核料号、极性、圆点或缺口。图中的红点表示版图 1 脚。二极管、LED 与电容的正负方向按原图和实物核对。'
    q.notice(x,232,181.5,26,'本区核对',note,size=9.2,co=INK[label],bg=LG)
    nav(q)
    return boxes


def directory(label,ref):
    return 32 if label=='FIO' else 30 if registry_order()[label,ref]<183 else 31


from functools import lru_cache


@lru_cache(None)
def index_groups():
    seq=read(OUT/'Index.csv')
    return {k:[r for r in seq if r['板']==k]for k in ('S2','FIO')}


@lru_cache(None)
def registry_order():
    return {(k,r['位号']):i for k,rows in index_groups().items()for i,r in enumerate(rows)}


def grid(q,t,k,first,last):
    assert q.num+1==t
    rows=index_groups()[k][first:last]
    assert len(rows)==last-first
    q.begin(f'{last-first} 个位号    /    可点击',f"{PLATE[k]}    /    位号索引    /    "+rows[0]['位号']+' – '+rows[-1]['位号'],
            '从每列上方往下查。蓝色数字是图页与行号。装件面为正面、背面或正面直插件。点击任意一行看放大图。',VIEW)
    total=math.ceil(len(rows)/6)
    h=209./total
    for j in range(6):
        x=13+j*66
        q.rect(x,38.5,64,8.45,INK[k])
        for pos,v in [(3,'位号'),(23,'装件'),(42,'页 / 行')]:
            q.text(x+pos,44.2,v,9.25,WT,'Bold')
        for n,r in enumerate(rows[j*total:(j+1)*total]):
            y=47+h*n
            if n%2==0:
                q.rect(x,y,64,h,LG)
            cy=y+h*.5+1.29
            a=int(r['图页'])
            b=int(r['行号'])
            mode={'Top':'正面','Through':'直插','Bottom':'背面'}[r['分组']]
            if r['工艺']=='HYBRID':
                mode='混装'
            q.text(x+3,cy,r['位号'],11,BK,'Mono')
            q.text(x+23,cy,mode,8.45,R if mode in ('背面','混装') else T,'Bold')
            q.text(x+42,cy,f'{a:02} / {b:02}',10.3,B,'Mono')
            goto(q,x,y,64,h,a)
    nav(q)


def build():
    q=Sheet(GUIDE,'A350   /   板上元件定位与核料','AP')
    first(q)
    rows=[]
    for group in lists():
        rows+=zone(q,*group)
    for info in DIRECTORY:
        grid(q,*info)
    q.save()
    assert audit(GUIDE)==32
    writecsv(OUT/'Sites.csv','图页 板 装件面 位号 文字X 文字Y 文字宽 文字高 一脚图X 一脚图Y 标记R 放大 区域中X 区域中Y 图中X 图中Y'.split(),rows)
    check()


def check():
    import fitz
    q=fitz.open(GUIDE)
    assert len(q)==32
    links=0
    for page in q:
        for a in page.get_links():
            dest=int(a['page'])-(1 if a['kind']==4 else 0)
            assert a['kind']in (1,4) and 0<=dest<32
            links+=1
    assert links==(32*6+3+28+510*2), links
    reg=registry()
    index=read(OUT/'Sites.csv')
    assert len(index)==len(reg)==510
    centres={}
    deviations=[]
    for page,label,stage,number,count,items in lists():
        p=q[page-1]
        calls=[r for r in index if int(r['图页'])==page]
        assert len(items)==len(calls)
        # Read the printed red vector dots at their actual positions.
        dots=[tuple((s['rect'].tl+s['rect'].br)*.5/U) for s in p.get_drawings() if s['rect'].x0/U<218 and
              s['rect'].y0/U>48 and s['rect'].y1/U<246 and len(s['items'])==4 and
              s['items'][0][0]=='c' and s['fill'] and abs(s['fill'][0]-137/255)<.005]
        assert len(dots)==len(items),(page,len(dots),len(items))
        for r,b in zip(calls,items):
            t=r['位号']
            assert t==b.ref
            xy=project(data(label).pads[t+'.1'].site,r['装件面'])
            z,m,n=map(float,[r['放大'],r['区域中X'],r['区域中Y']])
            pt=(float(r['图中X'])+z*(xy[0]-m),float(r['图中Y'])-z*(xy[1]-n))
            err,ix=min((math.dist(d,pt),i) for i,d in enumerate(dots))
            deviations.append(err/z)
            assert err<.00025,(page,t,err)
            dots.pop(ix)
            assert (label,t)not in centres
            centres[label,t]=page
            u,v,w,h=[float(r[k])for k in ['文字X','文字Y','文字宽','文字高']]
            region=fitz.Rect((u-w/2-.6)*U,(v-h/2-.75)*U,(u+w/2+.6)*U,(v+h/2+.75)*U)
            assert t in p.get_text(clip=region), (page,t,p.get_text(clip=region))
            j=reg[label,t][2]
            clip=fitz.Rect(225*U,(48+j*8.15)*U,407*U,(48+(j+1)*8.15)*U)
            txt=p.get_text(clip=clip)
            val=data(label).pnp[t]
            assert t in txt and val['MPN'] in txt and val['LCSC'] in txt,(page,j,t,txt)
        assert not dots
    assert set(centres)==set(reg)
    out=dict(pages=32,jumps=links,sites=len(centres),pin_one_delta_max_mm=round(max(deviations),8),
             sha256=sha(GUIDE),source_index=sha(OUT/'Index.csv'))
    (OUT/'Print.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8',newline='\n')
    print(out)


if __name__=='__main__':
    build()
