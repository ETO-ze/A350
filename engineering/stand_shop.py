"""Drawings, blanks, saw allocation and as-installed frame pack."""
import ezdxf
from .stand import *
from .stand_check import check,readunit
def write(k,heads,rows):
    writecsv(DEST/(k+'.csv'),heads.split(),rows)
def asbuilt(p):
    base=[a.row()for a in p]
    for k,a in readunit('W30',True).items():
        base.append((k,a,'282b34'if k.startswith('G-')else'455261'if k.startswith('Through')else '171d27'))
    assert len(base)==194
    return base
def radius(p):
    return {'F10':7,'F13':6,'W30-F':16}.get(p.code,0)
def outline(p):
    if p.code=='F11':return [(*xy,0)for xy in GUS]
    if p.code=='F18':return [(*xy,0)for xy in ELBOW]
    (a,b,_),(c,d,_)=bbox(p.raw)
    r=radius(p)
    if not r:return [(a,b,0),(c,b,0),(c,d,0),(a,d,0)]
    k=math.tan(math.pi/8)
    return [(a+r,b,0),(c-r,b,k),(c,b+r,0),(c,d-r,k),(c-r,d,0),(a+r,d,k),(a,d-r,0),(a,b+r,k)]
def profile(p):
    f=DEST/'DXF'/(p.code+'.dxf');f.parent.mkdir(exist_ok=True)
    if p.code=='W30-F':
        d=ezdxf.readfile(BENCH/'W30.dxf');d.layers.add('CLAMP',color=1);m=d.modelspace()
        for x,y in CLAMP:m.add_circle((x,y),4.5,dxfattribs={'layer':'CLAMP'})
    else:
        d=ezdxf.new('R2013',units=ezdxf.units.MM);m=d.modelspace()
        d.layers.add('OUTLINE',color=7);d.layers.add('ANCHOR',color=4)
        m.add_lwpolyline(outline(p),format='xyb',close=True,dxfattribs={'layer':'OUTLINE'})
        for h in p.holes:m.add_circle(h.p[:2],h.diameter*.5,dxfattribs={'layer':'ANCHOR'})
    d.saveas(f)
    chk=ezdxf.readfile(f)
    assert not chk.audit().errors and chk.units==ezdxf.units.MM
    model=chk.modelspace();circles=list(model.query('CIRCLE'))
    line,=list(model.query('LWPOLYLINE'))
    assert line.closed
    points=np.asarray(line.get_points('xyb'))
    assert np.allclose(points,outline(p))
    for h,e in zip([a for a in p.holes if a.through],circles,strict=True):
        assert abs(e.dxf.center[2])<1e-7
        assert np.allclose(h.p[:2],tuple(e.dxf.center)[:2]) and abs(e.dxf.radius*2-h.diameter)<1e-6
    x,y,k=points.T
    area=abs(float(x@np.roll(y,-1)-y@np.roll(x,-1)))*.5+float(np.count_nonzero(k))*(math.pi/4-.5)*radius(p)**2
    area-=sum(math.pi*e.dxf.radius**2 for e in circles)
    depth=np.ptp(bbox(p.raw),axis=0)[2]
    blind=sum(math.pi*(h.diameter*.5)**2*h.depth for h in p.holes if not h.through)
    assert abs(p.data[0]+blind-depth*area)<.001,(p.code,area*depth,p.data[0])
    return [p.code,f.name,len(circles),round(float(area),4),float(depth),round(blind,4),round(p.data[0],3),'PASS']
def stock(placed):
    # 4 mm per end cut includes saw width; reserve 20 mm on each bar for initial squaring.
    pieces=defaultdict(list)
    for r in placed:
        if r.kind=='SHS':
            L=round(np.ptp(bbox(r.part.raw),axis=0)[0]);pieces[L].append(r.name)
    lengths=[[1100,1100,861,750,750,750,528],[1100,1090,941,941,750,528,503],
             [1100,1090,861,861,861,528,528],[498]]
    rows=[];alloc={}
    for k,lengths1 in enumerate(lengths,1):
        stock=600 if k==4 else 6000;pos=20
        for j,L in enumerate(lengths1,1):
            name=pieces[L].pop();bar=f'L{k}-{j}'
            alloc[name]=bar
            rows.append([bar,name,stock,pos,pos+L,L,4,stock-pos-L-4])
            pos+=L+4
        assert pos<=stock
    assert not any(pieces.values())and len(alloc)==22
    write('Stock','锯切号 实物编号 母材_mm 起始_mm 结束_mm 净长_mm 单次锯耗_mm 剩余_mm',rows)
    return alloc

def schedule(p):
    tags=stock(p)
    sh=[];fits=[];dr=[];f=[];names=[];labels=[]
    for r in p:
        a=r.part
        v,c,b,kg=a.data
        M=r.A
        names.append([r.name,a.code,r.kind,*M[:3].round(6).ravel(),round(kg*1000,3)])
        if r.kind=='SHS':
            x=M[:3,3];L=np.ptp(b,axis=0)[0]
            y=x+M[:3,0]*L
            sh.append([tags[r.name],r.name,a.code,r.axis,*x.round(3),*y.round(3),round(L),
                       ' / '.join(fmt(e.p[0])for e in a.holes if e.diameter==6),
                       ' / '.join(fmt(e.p[0])for e in a.holes if e.diameter>6)])
            for e in a.holes:
                q=(M@np.r_[e.p,1])[:3].round(4)
                n=np.rint(M[:3,:3]@e.normal).astype(int)
                dr.append([tags[r.name],r.name,a.code,e.note,e.p[0],e.diameter,*q,*n])
        if r.kind=='plate':
            fits.append([r.name,a.code,*r.extent[0],*r.extent[1]])
        if a.code=='W30-F':
            with (BENCH/'W30.csv').open(encoding='utf-8-sig')as stream:old=[u[0]for u in list(csv.reader(stream))[1:]]
            for name,h in zip(old+[f'T{j+1:02}'for j in range(len(CLAMP))],[b for b in a.holes if b.through],strict=True):
                f.append([name,*h.p[:2],h.diameter,12,'THRU'])
    write('SHS','锯号 实物编号 图号 轴向 X0 Y0 Z0 X1 Y1 Z1 净长_mm 单壁D6 双壁D16_2',sorted(sh))
    write('Drill','锯号 实物编号 图号 用途 纵距_mm 直径_mm 入口X 入口Y 入口Z 法向X 法向Y 法向Z',sorted(dr))
    write('Locations','实物编号 图号 X_min Y_min Z_min X_max Y_max Z_max',fits)
    write('Transforms','id code kind T00 T01 T02 T03 T10 T11 T12 T13 T20 T21 T22 T23 CAD_g',names)
    write('W30-F','孔代号 X_mm Y_mm 直径_mm 厚度_mm 类型',f)
    write('Anchors','地脚孔号 X_mm Y_mm 直径_mm 板厚_mm 备注',[[f'G{i:02d}',x,y,14,12,'按现场基材与载荷复核后定']for i,(x,y)in enumerate(ANCHOR,1)])
    write('Fasteners','孔位 X_mm Y_mm 螺栓 装入方向 叠层 夹持_mm 螺母高度_mm 名义露出_mm 内六角或对边_mm 实测 复核',[
       [f'T{i:02}',x,y,'M8×65','+Z','FW8 / F16 / W30-F / FW8 / FN8',56,6.8,2.2,13,'','']for i,(x,y)in enumerate(CLAMP,1)])
    for k in ['CP01','CP02']:
        for i,(u,v)in enumerate(mount(k),1):
            labels.append([k+'-'+str(i),u,v,'M6×16','FW6N'if k=='CP01'and i==7 else'FW6',5,'','',''])
    write('PanelRecord','孔位 U V 螺钉 垫圈 对边_mm 旋入实测 受控紧固 复核',labels)
def make():
    silent();DEST.mkdir(exist_ok=True)
    p=build()
    check(p)
    schedule(p)
    parts={a.part.code:a.part for a in p};bom=[];draw=[];seq=[]
    for k,a in sorted(parts.items()):
        v,c,b,kg=a.data
        qty=sum(r.part.code==k for r in p)
        bom.append([k,a.desc,qty,a.method,a.note,*np.round(np.ptp(b,axis=0),4),round(kg*1000,3),round(qty*kg,4)])
        if a.method=='采购':continue
        if a.method=='切割'or k=='W30-F':draw.append(profile(a))
        seq.append(export_step([(a.code,a.solid,a.color)],DEST/'STEP'/(a.code+'.step')))
    frame=[a.row()for a in p if a.kind in {'plate','SHS','boss'}]
    seq.append(export_step(frame,DEST/'A350-Frame.step'))
    seq.append(export_step(asbuilt(p),DEST/'A350-Support.step'))
    write('Parts','图号 名称 数量 工序 材质及说明 X_mm Y_mm Z_mm 几何单重_g 几何总重_kg',bom)
    write('StepReadback','file items solids CAD_mm3 STEP_mm3 BREP',seq)
    write('Profiles','drawing file holes area_mm2 thickness_mm blind_mm3 CAD_mm3 readback',draw)
    print(len(bom),len(draw),len(seq),len(frame),len(p))
if __name__=='__main__':make()
