"""Cold access checks for Flip99. Conservative projected measurement gauges,
not heated tools. Nothing here rates a joint, process, clamping force or temperature.
"""
from collections import Counter,defaultdict
from functools import lru_cache
import json
import math
import numpy as np
from shapely.geometry import Point, LineString, box
from shapely import STRtree
from shapely.ops import unary_union
from .flip_cam import H,F,HOLES,LABELS,CORNERS,project,data,read
from .flip_frame import MAXR,FEET,footprint
from .export import writecsv

WORK = F/'Access'
# Above the back side, mm, horizontal radii enclosing the sloping instrument.
STEPS = ((0.,.6,.10),(.6,1.4,.21),(1.4,3.,.45),(3.,4.5,.82),(4.5,7.5,1.30),(7.5,12.,2.50),(12.,45.,4.00))
TILTS = (24,32,40)
TAILS = (10.,5.,3.)
HEIGHT = .8
CUSHION = .002


def rounded(n):
    return round(float(n),5)


@lru_cache(None)
def silhouette():
    return footprint(drill=False)


def standoff_clearance(b):
    d,p=min((Point(xy).distance(b.outline),n)for n,xy in zip(CORNERS,HOLES))
    return d-MAXR,p


def overview(d):
    s=silhouette()
    fingers=[]
    device=[]
    root=WORK/d.key
    refs=defaultdict(list)
    for p in d.pads.values():
        refs[p.ref].append(p)
    for b in d.bodies.values():
        gap,near=standoff_clearance(b)
        assert gap>.65,(d.key,b.ref,gap)
        upright=35.2-b.high if b.side=='Top' else 20.6+b.low
        assert upright>=11.399
        u,v=project((b.x,b.y),b.side)
        row=[d.key,b.ref,b.part,b.process,b.side,rounded(u),rounded(v),b.w,b.h,b.low,b.high,
             len(refs[b.ref]),near,rounded(gap-CUSHION),rounded(upright)]
        device.append(row)
    writecsv(root/'Components.csv',
             '板 位号 MPN 工艺 装件面 该面X 该面Y 宽 深 底Z 顶Z 焊盘数 最近角 柱侧隙_mm 翻面离台_mm'.split(),device)
    all_sites=list(d.pads.values())+d.misc
    ids=[]
    for p in all_sites:
        g=Point(p.site)
        post,near=min((g.distance(Point(xy)),n)for xy,n in zip(HOLES,CORNERS))
        frame=s.distance(g)
        use=p.work
        uv=project(p.site,use)
        # Straight optical/placement gauge above the unbuilt target. Holder only.
        # ø1.0 for the first 3 mm then ø5 to a height of 45 mm.
        low=post-max(.5+3.,.5+2.85) if use=='Top' else None
        full=min(post-MAXR-2.50,frame-2.50)
        for side in ('Top','Bottom'):
            ap=p.window(side)
            if ap is None:
                continue
            edge=s.distance(ap)
            shim=min(Point(xy).distance(ap)for xy in HOLES)-3.
            assert min(shim,edge)>.118, (p.id,side,edge)
            fingers.append([p.id,side,rounded(edge-CUSHION),rounded(shim-CUSHION)])
        mode='Low' if use=='Top' else 'Both'
        selected=low if mode=='Low' else full
        assert selected>.45, (use,p.id,selected)
        field=d.copper[use][p.site].bounds
        role = ('PTH-slot' if p.slot else 'PTH') if p.drill else ('SMD' if p.ref else 'bare')
        ids.append([d.key,p.ref,p.pin,p.net,role,p.face,p.x,p.y,rounded(field[2]-field[0]),
                    rounded(field[3]-field[1]),p.drill or '',p.slot or '',use,rounded(uv[0]),rounded(uv[1]),
                    near,mode,rounded(selected-CUSHION),rounded(full-CUSHION)])
    writecsv(root/'Openings.csv','焊盘 面别 框投影间隙_mm 垫圈间隙_mm'.split(),fingers)
    writecsv(root/'Pads.csv','板 位号 针 网络 类型 铜面 正视X 正视Y 铜宽 铜高 孔径 槽总长 工作面 工作面X 工作面Y 最近角 状态 工装余量_mm 双框直上余量_mm'.split(),ids)
    not_upright = [f'{r[1]}.{r[2]}' if r[1] else r[2] for r in ids if r[-1]<=0]
    return dict(contacts=len(fingers),min_frame=min(t[2]for t in fingers),min_washer=min(t[3]for t in fingers),
                mounted_min_to_corner=min(v[-2]for v in device),
                mounted_min_to_table=min(v[-1]for v in device),min_selected_vertical=min(v[-2]for v in ids),
                two_plate_vertical_blocked=not_upright,
                through_vertical_min=min(v[-1]for v in ids if v[4].startswith('PTH')))


class Scene:
    def __init__(self,d):
        self.items=[]
        for p in d.pads.values():
            if p.rear is None:
                continue
            if p.drill:
                self.items.append((p.id,'pin',p.bore(),0.,max(TAILS)))
            self.items.append((p.id,'land',p.rear,0.,HEIGHT))
        for b in d.bodies.values():
            if b.side=='Bottom':
                self.items.append((b.ref,'part',b.outline,0.,-b.low))
        # Overbound washers+hex with the circumscribed cylinder up to the plate.
        for name,xy,ft in zip(CORNERS,HOLES,FEET):
            st=Point(xy).buffer(MAXR,quad_segs=96)
            self.items.append((name,'pillar',st,0.,17.15))
            self.items.append((name,'foot',Point(ft).buffer(5.6,quad_segs=96),15.5,20.6))
        self.items.append(('frame','plate',silhouette(),12.5,15.5))
        self.tree=STRtree([a[2] for a in self.items])
        self.d=d

    def probe(self,p,point,unit,tilt,tail):
        slope=math.tan(math.radians(tilt))
        v=unit*slope
        end=point+v*STEPS[-1][1]
        way=LineString((point,end))
        candidates=self.tree.query(way,predicate='dwithin',distance=max(t[2] for t in STEPS)+.5)
        margin=999.
        closest=''
        parts=[self.items[k] for k in candidates]
        # Each prism is swept exactly across the overlap in height with each obstacle.
        for z0,z1,r in reversed(STEPS):
            lines={}
            for name,kind,shape,lo,hi in parts:
                if name==p.id and kind=='land':
                    continue
                if kind=='pin':
                    hi=tail
                a,b=max(z0,lo),min(z1,hi)
                if a>b:
                    continue
                tag=(a,b)
                if tag not in lines:
                    x=point+v*a
                    lines[tag]=LineString([x,point+v*b]) if a<b else Point(x)
                m=shape.distance(lines[tag])-r
                if m<margin:
                    margin=m
                    closest=f'{kind}/{name}'
                    if margin<=CUSHION:
                        return None
        return margin-CUSHION, closest

    def contact(self,p,tail):
        centre=np.array(p.site)
        base=self.d.copper['Bottom'][p.site].intersection(p.rear)
        bore=p.bore()
        land=base.difference(bore)
        # Pick a point half-way through the usable annulus, on one of 16 radial spokes.
        # For the four vertical slots use only the sides of their straight section.
        angles=[0,180] if p.slot else [0,90,180,270,45,135,225,315,22.5,67.5,112.5,157.5,202.5,247.5,292.5,337.5]
        trials=[]
        for az in angles:
            t=math.radians(az)
            u=np.array([math.cos(t),math.sin(t)])
            ray=LineString([centre,centre+u*3.])
            line=land.intersection(ray)
            if line.geom_type!='LineString' or line.length<.203:
                continue
            # Bias slightly away from the actual protruding pin, staying inside the land.
            site=line.interpolate(.52,normalized=True)
            edge=site.distance(land.boundary)-STEPS[0][2]-CUSHION
            if edge>.004:
                trials.append((az,u,np.array(site.coords[0]),edge))
        assert trials,(p.id,tail)
        best=None
        for tilt in TILTS:
            for az,u,site,edge in trials:
                result=self.probe(p,site,u,tilt,tail)
                if result is None:
                    continue
                fret,block=result
                score=(min(edge,fret),fret,edge,-tilt)
                if not best or score>best[0]:
                    # Mirrored x-axis as seen from the back side.
                    best=(score,(site,u,edge,fret,block,tilt,(180-az)%360))
            if best and best[0][0]>=.018:
                break
        if not best:
            return None
        site,u,edge,gap,block,tilt,az=best[1]
        x,y=project(site,'Bottom')
        return [self.d.key,p.id,p.net,p.drill,p.slot or '',tail,rounded(x),rounded(y),az,tilt,rounded(edge),rounded(gap),block]


def evaluate(d):
    result=overview(d)
    print(d.key,result,flush=True)
    env=Scene(d)
    cases=[p for p in d.pads.values() if p.drill]
    groups=[]
    for p in cases:
        row=None
        for max_tip in TAILS:
            row=env.contact(p,max_tip)
            if row is not None:
                break
        if row is None:
            print('blocked',d.key,p.id)
            continue
        groups.append(row)
    print(d.key,len(groups),Counter((r[5],r[9])for r in groups),min((x[-3],x[1])for x in groups),
          min((x[-2],x[1])for x in groups),flush=True)
    assert len(groups)==len(cases)
    writecsv(WORK/d.key/'Approach.csv',
             '板 焊盘 网络 孔径 槽总长 全部脚高上限 触点背视X 触点背视Y 朝手柄方位_deg 离垂直_deg 触点边距_mm 空间余量_mm 接近对象'.split(),groups)
    result.update(through_access=len(groups),min_rim_mm=min(x[-3]for x in groups),min_clear_mm=min(x[-2]for x in groups),
                  post_length_checked_mm=min(x[5]for x in groups),tilts=dict(Counter(x[9]for x in groups)))
    return dict(source=d.source,checks=d.info,clearance=result)


def build():
    checked={k:evaluate(data(k))for k in LABELS}
    report=dict(boards=checked,frame='PCB SW bottom, rear view X = 99-X, Y unchanged. mm',
                tip_steps_Z0_Z1_horizontal_radius=STEPS,protrusions_considered=TAILS,extra_land_height_mm=HEIGHT,
                geometric_allowance_mm=CUSHION,
                excludes='Actual tip, tool handle beyond z=45, assembly error, heat, deformation, clamps and tolerances.')
    (WORK/'Checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    build()
