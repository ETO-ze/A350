"""Generate assembled support, passive envelopes and a checked, standalone shopping list."""
from itertools import combinations
from collections import Counter
import json
import math
from functools import lru_cache
import numpy as np
from shapely.geometry import Point
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.gp import gp_Pnt, gp_Dir, gp_Ax2, gp_Circ, gp_Vec
from OCP.GC import GC_MakeArcOfCircle
from OCP.TopoDS import TopoDS
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeWire,
                               BRepBuilderAPI_MakeEdge,BRepBuilderAPI_MakeFace)
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from .flip_cam import F, HOLES, data, LABELS, sha
from .flip_frame import (ASSY, CUT, components, tabs, footprint, MAXR, RED, DARK, STEEL,
                          C, FOOT, TOP, BOT, THICK, OFFSET, DIA)
from .geometry import box,cyl,valid,bbox,props
from .export import export_step,writecsv

CHECKS=F/'Assembly/Checks.json'
ITEMS=[
  ('F99-01','开窗框板','2','1','按图','138 × 138 × 3，四角 R10','两面同版。外面贴脚垫，内面落在隔离柱端部。',''),
  ('F99-02','M3 双内牙通孔隔离柱','4','4','Ettinger 005.03.123','对边 5.5，长 12，M3 通牙','在背面，首件需核两端有效啮合和中央空隙。',
    'https://www.ettinger.de/en/p/standoff-nickel-plated-brass-f-f-af5.5x12-thread-m3-full-length/005.03.123'),
  ('F99-03','M3 内外牙隔离柱','4','0','Ettinger 005.13.259','对边 5.5，长 25，外牙 6，内牙 7','在元件面，外牙穿板。不可用长牙柱强拧到底。',
    'https://www.ettinger.de/product-datasheet/73d9a7c39b9c346f71cd3ffc1765f952/create#page=1'),
  ('F99-04','PN3 小外径绝缘垫圈','8','8','Ettinger 003.10.030','3.2 × 6 × 0.5，PA66','每孔两侧各一片。仅作机械隔垫。',
    'https://www.ettinger.de/en/product-datasheet/c5dcdb2d0683185c7b28bd866cf66165/create#page=1'),
  ('F99-05','M3 × 8 内六角圆头螺钉','8','8','ISO 7380-1，A4','头外径 5.7，高 1.65，内六角 2','单框阶段借用正面四颗，装双框时移到上框。',
    'https://www.westfieldfasteners.co.uk/Bolts-Screws-Metric/Socket-Head-Button-Dome-Screw-M3x8-A4-Stainless.html'),
  ('F99-06','半球脚垫','8','4','3M SJ5003','Ø11.2，高 5.1，黑色自粘','只贴在框板朝外的一面。贴前实量，留出螺钉头空间。',
    'https://www.3m.com/3M/en_US/p/dc/v000057346/')]
KINDS={'Frame':1,'Leg':2,'Washer':4,'Screw':5,'Foot':6}


def item(n):
    side,what,*_=n.split('-')
    k=3 if side=='T' and what=='Leg' else KINDS[what]
    return f'F99-0{k}'


def hole(x,y,d,long=0.):
    r=d/2
    if not long:
        edge=BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(gp_Pnt(x,y,0.),gp_Dir(0.,0.,1.)),r)).Edge()
        w=BRepBuilderAPI_MakeWire(edge)
    else:
        h=(long-d)/2
        assert h>0
        def p(a,b):
            return gp_Pnt(x+a,y+b,0.)
        w=BRepBuilderAPI_MakeWire()
        w.Add(BRepBuilderAPI_MakeEdge(p(r,-h),p(r,h)).Edge())
        w.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(p(r,h),p(0,h+r),p(-r,h)).Value()).Edge())
        w.Add(BRepBuilderAPI_MakeEdge(p(-r,h),p(-r,-h)).Edge())
        w.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(p(-r,-h),p(0,-h-r),p(r,-h)).Value()).Edge())
    assert w.IsDone()
    return TopoDS.Wire_s(w.Wire().Reversed())


@lru_cache(None)
def pcb(label):
    d=data(label)
    outline=BRepBuilderAPI_MakePolygon()
    for x,y in [(0,0),(99,0),(99,99),(0,99)]:
        outline.Add(gp_Pnt(x,y,0.))
    outline.Close()
    face=BRepBuilderAPI_MakeFace(outline.Wire(),True)
    target=99.*99.
    assert d.npth.keys().isdisjoint(d.pth)
    for (x,y),dia in (d.npth|d.pth).items():
        slot=d.slots.get((x,y),0.)
        face.Add(hole(x,y,dia,slot))
        target-=math.pi*dia**2/4 + max(0,slot-dia)*dia
    assert face.IsDone() and BRepCheck_Analyzer(face.Face()).IsValid()
    shape=BRepPrimAPI_MakePrism(face.Face(),gp_Vec(0,0,1.6)).Shape()
    assert valid(shape) and abs(props(shape)[0]-1.6*target)<.00001
    return shape


def units(label):
    yield label+'-PCB',pcb(label),('166346' if label=='S2' else '941F34')
    for ref,b in data(label).bodies.items():
        w,h,x,y=b.w,b.h,b.x,b.y
        shape=(cyl(w/2,b.low,b.high,x,y) if b.shape=='cylinder' else
               box(x-w/2,x+w/2,y-h/2,y+h/2,b.low,b.high))
        assert valid(shape)
        color=({'J':'F4EFE3','U':'191E22','C':'AF8050','D':'373530','L':'686C69','F':'59795D',
                'Y':'B2B6B6','R':'35383A'}.get(ref[0],DARK))
        yield label+'-'+ref,shape,color


def parts(mode):
    return [(name,solid,c)for name,(solid,c)in components(mode).items()]


def check_model(items):
    """Check broad-phase interval separation, followed by exact 3D common-volume tests."""
    bb=np.asarray([bbox(x) for _,x,_ in items])
    extent=np.vstack([np.min(bb[:,0],axis=0),np.max(bb[:,1],axis=0)])
    exact=0
    for i,(name,s,_) in enumerate(items):
        d=np.minimum(bb[i,1],bb[:i,1])-np.maximum(bb[i,0],bb[:i,0])
        for j in np.flatnonzero(np.all(d>1.e-6,axis=1)):
            other=items[j]
            exact+=1
            common=BRepAlgoAPI_Common(s,other[1])
            assert common.IsDone()
            v=abs(props(common.Shape())[0])
            assert v<.00001,(name,other[0],v)
    return dict(solids=len(items),pairs=len(items)*(len(items)-1)//2,intersecting_bounding_boxes=exact,
                bounds=extent.tolist(),forbidden_overlaps=0)


def details():
    rows=[
        ['Both','底框螺钉 / 12 柱',8,3.,5.,12.,'与穿板外牙共用内孔'],
        ['Both','正面长柱 / 12 柱',6,2.6,3.4,12.,'穿 0.5 + 1.6 + 0.5，短柱中间余 3.6'],
        ['Both','顶框螺钉 / 25 柱',8,3.,5.,7.,'至内牙标称终点余 2.0'],
        ['Low','底框螺钉 / 12 柱',8,3.,5.,12.,'与压板螺钉共用内孔'],
        ['Low','正面压板螺钉 / 12 柱',8,2.6,5.4,12.,'穿两片垫圈和 PCB，短柱中间余 1.6']]
    for state,name,total,grip,left,depth,note in rows:
        assert left==total-grip and 3.3<left<depth
    writecsv(ASSY/'Stack.csv','状态 接口 螺纹公称长度 穿过厚度 标称旋入 内牙公称长度 备注'.split(),rows)
    writecsv(ASSY/'Parts.csv','图号 名称 双框总用量 单框借用量 参考件 规格_mm 装配提示 原厂或供方参考'.split(),ITEMS)
    layout=[]
    for mode,j in [('Both',2),('Low',3)]:
        qty=Counter(item(k)for k in components(mode))
        assert all(qty[k[0]]==int(k[j])for k in ITEMS)
        for name,(p,c) in components(mode).items():
            low,high=bbox(p)
            centre=(low+high)/2
            layout.append([mode,item(name),name,c,*centre[:2].round(4),low[2],high[2]])
    writecsv(ASSY/'Instances.csv','状态 图号 装配标识 显示色 轴心X 轴心Y 底Z 顶Z'.split(),layout)


def build():
    ASSY.mkdir(parents=True,exist_ok=True)
    s=tabs()
    details()
    report=dict(frame=s,reference='lower left of 99x99 PCB, bottom Z=0, mm',scenes={})
    for mode in ['Both','Low']:
        group=parts(mode)
        current=check_model(group)
        current['step']=export_step(group,ASSY/f'F99-{mode}.step')
        report['scenes'][mode]=current
        print(mode,current['solids'],current['bounds'],flush=True)
    for label in LABELS:
        d=data(label)
        group=list(units(label))
        pairs=parts('Both')+group
        stats=check_model(pairs)
        stats['step']=export_step(pairs,ASSY/('F99-'+label+'.step'))
        stats['low']=check_model(parts('Low')+group)
        stats['holes']=len(d.npth)+len(d.pth)
        stats['slots']=len(d.slots)
        s=footprint(drill=False)
        stats['frame_min_part_mm']=round(min(s.distance(x.outline) for x in d.bodies.values())-.002,4)
        stats['frame_min_hex_mm']=round(min(Point(xy).distance(s.boundary) for xy in HOLES)-MAXR-.002,4)
        stats['min_xy_post_to_component_mm']=round(min(Point(xy).distance(x.outline)-MAXR for xy in HOLES
                                                      for x in d.bodies.values())-.002,4)
        assert stats['frame_min_part_mm']>.4 and stats['min_xy_post_to_component_mm']>.65
        assert stats['bounds']==[[-19.5,-19.5,-20.6],[118.5,118.5,35.2]]
        report['scenes'][label]=stats
        print(label,stats['solids'],stats['holes'],stats['intersecting_bounding_boxes'],stats['frame_min_part_mm'],flush=True)
    report['limitations']='Nominal projected bodies. Via and component holes from CAM. Threads, lands and adhesive profiles simplified. Protruding leads screened in Access only.'
    report['artifacts']={p.relative_to(F).as_posix():sha(p) for p in sorted([*CUT.glob('*'),*ASSY.glob('*.csv'),*ASSY.glob('*.step')])}
    CHECKS.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    build()
