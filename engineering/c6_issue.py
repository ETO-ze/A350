"""C6 change pack. No supplier CAD, pressure body or redundant motor drawings."""
from .cassette import *
from . import profiles
from .c6_rise import fitted
from . import c6_optics as opt
from .b99_checks import tag
from .export import export_step,export_stl,writecsv,silent
from .projection import read_step
from .assembly import carrying
from a350.vision import write
from collections import Counter
from dataclasses import replace
import ezdxf
import ezdxf.zoom

NEW=['C61','C62','C63','PB2L','V02E','V03E']
STOCK=.45
def blank():
    # Print with cleanup on the seats, lower face, top and all 6 cells.
    # No M3 pilot holes. The non-registering free perimeter is as printed.
    d=STOCK
    p=plate(73.6,YMAX*2,RIM+2*d,2.1,z=-d)
    for sx in (-1.,1.):
        for sy in (-1.,1.):
            p=join(p,plate(16.5,11.,7.5+2*d,3.5,41.25*sx,44.*sy,2.7-d))
    p=cut(p,*[plate(70.-2*d,12.8-2*d,11.,1.75-d,cy=y,z=FLOOR+d)for y in ROWS])
    return Part('C61M','承料盒留量毛坯',p,'PA12','31373A','MJF',
        '只打印一件。黑色 PA12-HP。清粉后分次精加工成 C61。支承面、上下表面和六槽各留 0.45。')
def dxf(path):
    k=path.stem
    p=read_step(path)
    z0,z1=bbox(p)[:,2]
    loops,full=profiles.section(p,(z0+z1)*.5)
    dest=D/'DXF'/(k+'.dxf');dest.parent.mkdir(exist_ok=True)
    doc=ezdxf.new('R2010',units=ezdxf.units.MM);doc.header['$MEASUREMENT']=1
    model=doc.modelspace()
    for xy in loops:model.add_lwpolyline(xy,format='xyb',close=True)
    for xy,r in full:model.add_circle(xy,r)
    ezdxf.zoom.extents(model)
    doc.saveas(dest)
    b,n=profiles.read_profile(dest,z0,z1)
    v,w=props(p)[0],props(b)[0]
    bad=abs(props(cut(p,b))[0])+abs(props(cut(b,p))[0])
    assert len(loops)==1 and n==(5 if k=='C62'else 1)and valid(b)and bad<1.e-4
    return [k,n,round(z1-z0,4),round(v,6),round(w,6),round(bad,7),'PASS']
def setup(A):
    opt.place(A)
    assert len(A.items)==509
    return A

def pickup_list(A):
    return {k:v for k,v in A.items.items()if v.stage in ('C6','B99')or v.group=='loadT1'}

def main():
    silent()
    D.mkdir(exist_ok=True,parents=True)
    a=setup(fitted())
    F=state()
    moving=pickup_list(a)
    assert len(moving)==43
    assert len([v for v in moving.values()if v.group=='loadT1'])==31
    parts=Counter(v.part.code for v in moving.values())
    parts.update(['V02E','V03E','V07','V08','SH4-35','SH4-35','V09','V10']+['SH4-14']*4)
    bom=[];holes=[];bolts=[];results=[];profiles=[];origins=[];counts={}
    for k,n in sorted(parts.items()):
        p=a.parts[k];v,c,b,kg=p.data
        source='C6'if k in NEW else 'Light'if k in ('V09','V10')else 'P1'if k in ('V07','V08')else 'B99'if k.startswith('PB')or k in ('PN3','WB1','W03')else 'R1'if k=='P14'else '标准件'
        note=p.note
        if k in ('V07','V08','SH4-35'):note='第三组增量，两种立柱均需。两组原夹照装。'
        if k=='P14':note='称量对照，可复用 R1 的六条。自下排 −Y 起编号。实物料取代试条，不叠加。'
        if k=='W03':note='入料 33，出料 23，换下原 31 和 21。'
        if k=='SH4-22':note='沿用 W11 座八颗。'
        if k=='C61':note='C61M 打印一件，清粉和修面后按 C61 完工。不重复采购。'
        if k=='PB4':note='字码 13、16 各一，不使用 14、15。'
        bom.append([k,p.desc,n,source,p.method,p.material,*np.ptp(b,axis=0).round(4),round(kg*1000,4),round(kg*n*1000,4),note])
    assert sum(parts.values())==55
    drill=Assembly()
    for k in NEW:
        p=a.parts[k]
        assert valid(p.solid)
        # MJF intentionally outside the original CAD vocabulary.
        drill.parts[k]=replace(p,method='CNC')if p.method=='MJF'else p
        for j,h in enumerate(p.holes,1):
            holes.append([k,j,*np.array(h.p).round(6),*h.normal,h.diameter,round(h.depth,6),
              'M'+str(h.tap)if h.tap else'','通'if h.through else'盲',h.cb or'',h.cb_depth or'',h.note])
        path=D/'STEP'/(k+'.step')
        results.append(export_step([(k,p.solid,p.color)],path))
        if k in ('C62','C63'):profiles.append(dxf(path))
    assert not internal(drill)
    assert len(holes)==44,len(holes)
    rough=blank()
    assert valid(rough.solid)
    v=abs(props(cut(a.parts['C61'].solid,rough.solid))[0])
    assert v<1.e-5,v
    results.append(export_step([(rough.code,rough.solid,rough.color)],D/'Stock'/'C61M.step'))
    triangles,vol=export_stl(rough,D/'Stock'/'C61M.stl')
    write(D/'Stock'/'Readback.json',dict(faces=triangles,stl_mm3=round(float(vol),6),model_mm3=round(rough.data[0],6),
        finish_missing_mm3=round(v,7),material_removed_mm3=round(rough.data[0]-a.parts['C61'].data[0],6),
        scope='One blank per C61. Outline floats. No compensation for real material shrinkage.'))
    for info in bolt_check(a,F):
        if info['id']in moving or info['target']in ('V02','V03')or opt.moved(info['id']):
            b=info.copy()
            for k in ('id','target','base'):b[k]=tag(b[k])
            bolts.append(b)
    assert len(bolts)==18+33,len(bolts)
    for k,v in a.items.items():
        if k in moving or v.stage=='13':origins.append([tag(k),v.part.code,v.group,*v.T[:3].round(7).ravel()])
    for n in (0,2,4,6):
        B=carrier(n)
        Q={'loadT1':offset(z=27.)}
        shapes=[(tag(k)+'_'+v.part.code,move(v.part.solid,v.world(Q)),v.part.color)for k,v in B.items.items()]
        masses=[1000.*v.part.data[3]for v in B.items.values()]
        counts[n]=[n,len(shapes),round(sum(masses),4),round(sum(masses[-n:])if n else 0.,4)]
        if n in (0,6):
            results.append(export_step(shapes,D/f'Carrier-{n}.step'))
    seat=[(tag(k)+'_'+v.part.code,move(v.part.solid,v.world(F)),v.part.color)for k,v in moving.items()]
    results.append(export_step(seat,D/'C6-Nests.step'))
    def save(key,s,r):writecsv(D/(key+'.csv'),s.split(),r)
    save('Parts','图号 名称 数量 取图 工艺 材料 外包X 外包Y 外包Z 单重_g 合计_g 说明',bom)
    save('Drilling','图号 序号 X Y Z nx ny nz 底孔径 整径深 末道螺纹 性质 沉孔直径 沉孔深 说明',holes)
    writecsv(D/'Fasteners.csv',list(bolts[0]),[list(t.values())for t in bolts])
    save('Transforms','id part frame '+' '.join(f'T{r}{c}'for r in range(3)for c in range(4)),origins)
    save('Readback','file instances solids CAD_mm3 STEP_mm3 BREP',results)
    save('Contours','part loops t_mm STEP_mm3 DXF_mm3 missing_plus_extra_mm3 status',profiles)
    save('Mass','试条数 实体数 总重_g 试条_g',counts.values())
    print('STEP',len(results),'DXF',len(profiles),'blank triangles',triangles,'items',counts,'bolts',len(bolts))
if __name__=='__main__':main()
