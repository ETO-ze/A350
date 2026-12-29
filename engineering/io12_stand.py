"""Bench mechanics. Undriven Ø3 / Ø4 fastener and thread envelopes, actual nominal stock."""
import math
from functools import lru_cache
import numpy as np
from .io12_layout import *
from .io12_loom import plugs,cables

@dataclass(frozen=True)
class Stock:
    code:str
    material:str
    title:str
    qty:int
    dims:tuple
    radius:float
    holes:list
    geom:object
    locations:list
    detail:str
    tint:str

def flat(w,h,t,r,drills):
    s=rect(0,w,0,h,r,0,t)
    for x,y,d,*_ in drills:s=cut(s,cyl(d/2,-1,t+1,x,y))
    return s

BOLT={'Z':(10.,62.),'Y':(24.,76.)}

def bolt_x(face):return [x+q for x in BRACES for q in BOLT[face]]

@lru_cache
def stock():
    # Units mm. Cut drawings refer to the lower-left corner of each independent blank.
    p=[]
    x0=MINX;y0=MINY
    a=[(x-x0,BACK+12.5-y0,4.6,'angle')for x in bolt_x('Z')]
    a.extend((x-x0,y-y0,3.6,'post')for x,y in HOLES)
    a.extend((x-x0,y-y0,3.6,'guide')for x in RAIL_X for y in GUIDES)
    d=(MAXX-MINX,MAXY-MINY,PC)
    p.append(Stock('B01','PC 阻燃板','底板',1,d,7.,a,flat(*d,7.,a),[offset(x0,y0,0)],
        '保留完整底面，底部先装螺钉，再贴四脚。',RED))
    a=[(x-x0,12.5,4.6,'angle')for x in bolt_x('Y')]
    a.extend((x+shift-x0,y+SHELF-FLOOR,3.6,b)for shift,b in [(-117.,'S2'),(0.,'FIO')]for x,y in HOLES)
    d=(MAXX-MINX,HEIGHT,PC)
    p.append(Stock('B02','PC 阻燃板','后立板',1,d,6.,a,flat(*d,6.,a),[offset(x0,BACK,FLOOR)@YP],
        '从操作者侧看，左装 S2，右装 FIO1。板底与 B01 顶面贴合。',INK))
    a=[(xx,12.5,4.6,f)for f in ('Z','Y')for xx in BOLT[f]]
    # Local X across length, Y rearwards, Z up. Stock root radius is nominal, not load data.
    d=(BRACE_LENGTH,25.,25.)
    e=5.5-2.5/math.sqrt(2)
    s=move(path((0.,0.),[(25.,0.),(25.,3.),(5.5,3.),(e,e,3.,5.5),(3.,25.),(0.,25.)],0,d[0]),XP)
    for x,q,dia,f in a:
        b=cyl(dia/2,-1,4,x,q)
        s=cut(s,b if f=='Z'else move(b,offset(0,3,0)@YP))
    p.append(Stock('B03','6061 角铝','后支角',2,d,0.,a,s,
        [offset(x,BACK,FLOOR)for x in BRACES],
        '两翼各厚 3，根部 R2.5。每翼从外棱量 12.5。底翼 10、62，立翼 24、76，错位 14。',GOLD))
    a=[(x-7,4.,3.5,'cover')for x in RAIL_X]
    frames=[offset(7.,y-4,4.) for y in GUIDES]
    d=(85.,8.,15.)
    s=flat(*d,0.,a)
    for x in COLS:s=cut(s,box(x-9.5,x-4.5,-1,9,11.,16.))
    p.append(Stock('B04','POM-C','四槽走线条',2,d,0.,a,s,frames,
        '槽宽 5、深 4，贯穿 8 的短边。槽中心从左端量 9.5、31.5、53.5、75.5。倒钝线槽棱。',INK))
    d=(85.,8.,2.)
    p.append(Stock('B05','PC 阻燃板','走线盖条',2,d,0.,a,flat(*d,0.,a),
        [m@offset(0,0,15)for m in frames],
        '盖住线槽，不能夹紧或切入绝缘层。只放 K12 至 K15。',GOLD))
    return p

def nutshape(sw,h,inner):
    pts=circle(sw/math.sqrt(3),6)
    return cut(path(pts[0],pts[1:],0,h),cyl(inner,-1,h+1))

@lru_cache
def cap(m,L):
    # ISO 4762 socket cap envelope and symbolic full shank. No screw thread model.
    rad,socket={3:(2.75,2.5),4:(3.50,3.0)}[m]
    s=join(cyl((m-.02)/2,-L,0.),cyl(rad,0.,m))
    q=circle(socket/math.sqrt(3),6)
    return reduced(cut(s,path(q[0],q[1:],.44*m,m+.2)))

def hardware():
    for sp in stock():
        assert valid(sp.geom)and len(sp.locations)==sp.qty
        for j,m in enumerate(sp.locations,1):
            yield piece(sp.code+f'-{j}',sp.tint,{'B01':'01','B02':'02','B03':'02','B04':'03','B05':'06'}[sp.code],sp.code,sp.geom,m)
    for i,(x,y)in enumerate(FEET,1):
        yield piece(f'FOOT-{i}',RUBBER,'01','F18',cyl(9,-8,0),offset(x,y,0))
    yield piece('CARD-1',INK,'01','L01',rect(0,98,0,90,3,0,.25),offset(-116,1,4))
    # Under-seat washer and post washer. Both screw shanks end inside the post.
    w=tube(3.,1.6,0,.5)
    inv=rx(180.)
    for b,L,stage in [('S2',12.,'04'),('FIO',12.,'05'),('IO12',30.,'07')]:
        for i,(x,y)in enumerate(HOLES,1):
            n=f'{b}-M{i}'
            m=DATUM[b]@offset(x,y,0)
            yield piece(n+'-POST',GOLD,'03','FF'+str(int(L)),nutshape(5.5,L,1.54),m@offset(z=-L))
            yield piece(n+'-PW',WHITE,'03','W3',w,m@offset(z=-L-4.5))
            yield piece(n+'-PS',STEEL,'03','M3x8',cap(3,8),m@offset(z=-L-4.5)@inv)
            yield piece(n+'-TW',WHITE,stage,'W3',w,m@offset(z=1.6))
            yield piece(n+'-TS',STEEL,stage,'M3x6',cap(3,6),m@offset(z=2.1))
    # Brackets. Two identical M4x16 stacks through 4 + 3 mm at each end of both angles.
    for f in ('Z','Y'):
        for i,x in enumerate(bolt_x(f)):
            t=offset(x,BACK+12.5,0)if f=='Z'else offset(x,BACK-4,16.5)@rx(-90.)
            n='A'+str(i+1)+f
            for k,dist in enumerate((-.8,7.)):
                yield piece(n+f'-W{k}',STEEL,'02','W4',tube(4.5,2.15,0,.8),t@offset(z=dist))
            yield piece(n+'-S',STEEL,'02','M4x16',cap(4,16),t@offset(z=-.8)@inv)
            yield piece(n+'-N',STEEL,'02','N4',nutshape(7,5.,2.08),t@offset(z=7.8))
    for i,(x,y)in enumerate((x,y)for x in RAIL_X for y in GUIDES):
        t=offset(x,y,0);n='G'+str(i+1)
        for k,z in enumerate((21.,-.50)):
            yield piece(n+f'-W{k}',STEEL,'06','W3M',w,t@offset(z=z))
        yield piece(n+'-S',STEEL,'06','M3x25',cap(3,25),t@offset(z=21.5))
        yield piece(n+'-N',STEEL,'06','N3',nutshape(5.5,2.4,1.56),t@offset(z=-.5)@inv)

def assembly():
    rows=cables()
    yield from hardware()
    yield from electronics()
    yield from plugs(rows)
if __name__=='__main__':
    from collections import Counter
    for s in stock():print(s.code,s.dims,len(s.holes),bbox(s.geom).round(4).tolist())
    hw=list(hardware())
    print(len(hw),Counter(q.code for q in hw))
