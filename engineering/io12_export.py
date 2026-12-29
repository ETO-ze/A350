"""Write and re-open the IO12 bench model, CNC blanks and assembly lists."""
import csv,math,json,sys
from itertools import combinations
from collections import Counter,defaultdict
from functools import lru_cache
import ezdxf
from ezdxf.path import make_path
from shapely.geometry import Polygon,Point
import numpy as np
from .io12_check import (model,interference,shape_clear,access,wires)
from .io12_loom import cables,pair_clear
from .io12_stand import *
from .export import writecsv,export_step,silent,adaptive_volume
from .geometry import sub
DXF=STAND/'DXF';STEP=STAND/'STEP'
def save(file,obj):
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')

def blank(w,h,r):
    if not r:return [(0.,0.,0.),(w,0.,0.),(w,h,0.),(0.,h,0.)]
    t=math.tan(math.pi/8)
    return [(r,0,0),(w-r,0,t),(w,r,0),(w,h-r,t),(w-r,h,0),(r,h,t),(0,h-r,0),(0,r,t)]
def faces(p):
    x,y,h=p.dims
    if p.code=='B03':
        for side in ('Z','Y'):
            ds=[t for t in p.holes if t[-1]==side]
            yield p.code+'-'+side,blank(x,y,0),ds,x*y,('底翼，俯视' if side=='Z'else '立翼，从前看')
        t=math.tan(math.pi/8)
        yield 'B03-end',[(0,0,0),(25,0,0),(25,3,0),(5.5,3,-t),(3,5.5,0),(3,25,0),(0,25,0)],[],\
              25*3*2-9+2.5**2*(1-math.pi/4),'端面轮廓，仅校验型材'
    else:
        yield p.code,blank(x,y,p.radius),p.holes,x*y-(4-math.pi)*p.radius**2,('正视'if p.code=='B02'else '俯视')
        if p.code=='B04':
            pts=[(0.,0.,0.),(x,0.,0.),(x,h,0.)]
            for a in reversed(COLS):
                u=a-7.
                pts.extend([(u+2.5,15.,0.),(u+2.5,11.,0.),(u-2.5,11.,0.),(u-2.5,15.,0.)])
            pts.append((0.,h,0.))
            yield 'B04-front',pts,[],x*h-4*5*4,'从前看，四槽贯穿短边'
def views():
    DXF.mkdir(parents=True,exist_ok=True)
    drills=[];probes=[]
    for p in stock():
        for ref,points,hs,area,title in faces(p):
            name=DXF/(ref+'.dxf');d=ezdxf.new('R2010',units=4)
            d.header['$MEASUREMENT']=1
            m=d.modelspace()
            m.add_lwpolyline(points,format='xyb',close=True)
            for i,(x,y,dia,role)in enumerate(hs,1):
                m.add_circle((x,y),dia*.5)
                drills.append([p.code,ref,i,role,round(x,4),round(y,4),dia,p.qty])
            d.saveas(name)
            f=ezdxf.readfile(name);m=f.modelspace()
            assert not f.audit().has_errors and f.units==4 and len(m)==len(hs)+1
            crv,=m.query('LWPOLYLINE')
            assert crv.closed
            geometry=Polygon([(v.x,v.y)for v in make_path(crv).flattening(.00025,segments=128)])
            assert geometry.is_valid and abs(geometry.area-area)<.06,(ref,geometry.area,area)
            cs=[(c.dxf.center.x,c.dxf.center.y,c.dxf.radius*2)for c in m.query('CIRCLE')]
            assert len(hs)==len(cs)
            for i,(x,y,dia)in enumerate(cs):
                assert (x,y,dia)==hs[i][:3]
                assert geometry.contains(Point(x,y).buffer(dia/2+.75))
            probes.append([p.code,ref,title,len(hs),round(area,4),round(geometry.area,4),sha(name)])
    writecsv(STAND/'Bores.csv','Item View Index Function X_mm Y_mm Diameter_mm Qty_per_set_of_blanks'.split(),drills)
    writecsv(STAND/'Views.csv','Item View Datum Drill_count Outline_area_mm2 Readback_mm2 SHA256'.split(),probes)
    assert len(probes)==8 and len(drills)==32
    return dict(views=len(probes),centres=len(drills),total_drilled=sum(r[-1]for r in drills))
TRADE={
 'F18':('防滑脚','硅胶背胶','Ø18 × 8，高度含胶层','压实后确认螺钉离桌面有间隙'),
 'L01':('台架铭牌','绝缘 PET','98 × 90 × 0.25，R3','按贴纸图原大打印，角上先试贴'),
 'W3':('M3 绝缘垫圈','PA','Ø6 / Ø3.2 × 0.5','板上和底部各一片'),
 'W3M':('M3 金属垫圈','不锈钢','Ø6 / Ø3.2 × 0.5','走线条两面'),
 'W4':('M4 金属垫圈','不锈钢','Ø9 / Ø4.3 × 0.8','角铝两面'),
 'FF12':('M3 双内牙柱','黄铜','对边 5.5，长 12，通牙','可用 Ettinger 005.03.123，两个端面均去毛刺'),
 'FF30':('M3 双内牙柱','黄铜','对边 5.5，长 30','两端有效内牙各不小于 6。按尺寸采购。'),
 'N3':('M3 六角螺母','钢','对边 5.5，高 2.4','不得自行改用高螺母'),
 'N4':('M4 防松螺母','钢','对边 7，高 5','实测完全穿过防松圈'),
}
for k,l in [(3,6),(3,8),(3,25),(4,16)]:
    TRADE[f'M{k}x{l}']=(f'M{k} × {l} 内六角圆柱头','钢','ISO 4762，头下长 '+str(l),
                      '内六角 '+('2.5'if k==3 else'3')+' mm。检查顶死、过短和压裂。')

def mechanical():
    ns=Counter(q.code for q in hardware())
    tickets=[]
    for p in stock():
        assert ns[p.code]==p.qty
        tickets.append([p.code,p.title,p.material,p.qty,' × '.join(f'{d:g}'for d in p.dims),p.detail])
    for ref,(title,mat,sz,note)in TRADE.items():
        assert ns[ref]>0
        tickets.append([ref,title,mat,ns[ref],sz,note])
    assert sum(r[3]for r in tickets)==sum(ns.values())==121
    writecsv(STAND/'Stand-BOM.csv','Item Name Material Qty Size_mm Notes'.split(),tickets)
    assert sum(1 for row in tickets if row[0].startswith('M'))==4
    # Nominal engagement check, gross grip. Confirm under-head length and the actual locking feature.
    screw=[
       ['M3x6',12,'PCBA / FF',6,2.1,3.9,0,'板厚 1.6 和一片 PA 垫圈'],
       ['M3x8',12,'板 / FF',8,4.5,3.5,0,'与反向螺钉合计 7.4，短柱余 4.6'],
       ['M3x25',4,'B05 / B04 / B01',25,22.,2.4,.6,'垫圈各 0.5。公差叠加后实查至少一扣出牙。'],
       ['M4x16',8,'B03 / B01 或 B02',16,8.6,5.,2.4,'垫圈各 0.8。螺尾过防松圈。']]
    assert all(ns[r[0]]==r[1]and abs(r[3]-sum(r[4:7]))<1e-6 for r in screw)
    writecsv(STAND/'Fasteners.csv','Code Qty Purpose L_mm Grip_mm Engaged_mm Past_nut_mm Check'.split(),screw)

def check(items):
    rigid=interference(items)
    assert not rigid['intersections'] and rigid['bodies']==822
    rows=cables()
    mutual=pair_clear(rows);fixed=shape_clear(items,rows);approach=access(items)
    assert len(mutual)==210 and mutual[0][0]>4 and fixed[0][0]>=.5
    assert all(t.bend-t.r>=10*t.od for t in rows.values())
    assert len(approach)==100 and all(not x[-1]for x in approach),[a for a in approach if a[-1]]
    writecsv(STAND/'Access.csv','Envelope Item Stage Narrow_phase Obstructions'.split(),[a[:-1]+[len(a[-1])]for a in approach])
    writecsv(STAND/'Near.csv','Lower_bound_mm A B AX_mm AY_mm AZ_mm BX_mm BY_mm BZ_mm'.split(),
        [[d,a,b,*x,*y]for d,a,b,x,y in mutual])
    writecsv(STAND/'Fixed.csv','Lower_bound_mm Loom Rigid'.split(),fixed)
    return dict(nominal=rigid,tool_checks=len(approach),wire_pairs=len(mutual),pair_lower_mm=mutual[0][0],
        rigid_lower_mm=fixed[0][0],sampling_bound_mm=.14,minimum_inner_bend_to_OD=round(min((t.bend-t.r)/t.od for t in rows.values()),4),
        scope='Nominal boards with component and plug envelopes. Circular bundle solids. No field tails, loose wire shapes or hand simulation.')
def export():
    silent()
    STAND.mkdir(parents=True,exist_ok=True)
    test=views()
    mechanical()
    items=model()
    print('model',len(items),test,flush=True)
    test.update(check(items))
    print('validated',test['nominal'],flush=True)
    rows=[]
    for p in stock():
        rows.append(export_step([(p.code,p.geom,p.tint)],STEP/(p.code+'.step')))
    rows.append(export_step([(f'IO12-{q.name}',q.s,q.color)for q in items if q.code=='IO12'],STEP/'IO12-PCBA.step'))
    rows.append(export_step([(q.name,q.s,q.color)for q in items if q.code in TRADE or q.code in {p.code for p in stock()}],STEP/'IO12-Stand.step'))
    rows.append(export_step([(q.name,q.s,q.color)for q in items],STEP/'IO12-Bench.step',adaptive=True))
    writecsv(STAND/'STEP.csv','File Labels Solids Nominal_mm3 Readback_mm3 Result'.split(),rows)
    writecsv(STAND/'Parts.csv','Label Code Stage Tint V_mm3 Xmin Ymin Zmin Xmax Ymax Zmax'.split(),
      [[q.name,q.code,q.stage,q.color,round(adaptive_volume(q.s),5),*q.bounds().reshape(-1).round(5)]for q in items])
    test['models']={f.name:sha(f)for f in sorted(STEP.glob('*.step'))}
    save(STAND/'Assembly.json',test)
    print('STEP',rows[-3:],flush=True)
if __name__=='__main__':export()
