"""D61, a single machined datum gauge on the pre-changer A61 flange.
Nominal solids. The customer end is represented by the released A61 STEP,
rotated 180 deg around x as viewed from the inspection face of the gauge.
"""
import json,gzip,csv
from itertools import combinations
from .geometry import *
from .export import export_step,triangles
from .projection import read_step
from .qc_request import write,sha
from .dock_jig import check
from .dock_mark import GLYPH
from a350.datum import OUT,POINTS,PAIRS,LABELS,ROOT,distances
A61=ROOT/'mechanical'/'STEP'/'A61.step'
STEP=OUT/'STEP'
RUBY='A1142C'
HEIGHT=8.
PIN=2.992
MOUNT=circle(28.5,4,45)
def edge():
    # Tangent R6 return, central R34 arc and 26 wide cardinal arms.
    # Each tuple uses the same Arc3 vocabulary as the production geometry.
    a=math.asin(19./40);q=40*math.cos(a)
    seq=[]
    def p(t,r=34.):return r*math.cos(t),r*math.sin(t)
    start=(q,-13)
    for i,(x,y,z)in enumerate(POINTS):
        ang=i*math.pi/2;ct,st=math.cos(ang),math.sin(ang)
        def turn(u,v):return (ct*u-st*v,st*u+ct*v)
        d=math.hypot(x,y)
        corner=-(math.pi/2+math.pi-a)/2
        u=q+6*math.cos(corner);v=19+6*math.sin(corner)
        seq+=[turn(d,-13),(*turn(d+13,0),*turn(d,13)),turn(q,13),
              (*turn(u,v),*p(ang+a)),(*p(ang+math.pi/4),*p(ang+math.pi/2-a)),
              (*turn(v,u),*turn(13,q))]
    return start,seq
def work():
    start,edges=edge()
    raw=cut(path(start,edges,0,HEIGHT),cyl(17.5,-1,9))
    for x,y,z in POINTS:raw=join(raw,cyl(11.5,7.5,z,x,y))
    for x in (-26.,26.):
        raw=cut(raw,cyl(3.75,-.4,.60,x,0))
        boss=join(cyl(PIN/2,-2.55,.7,x,0),BRepPrimAPI_MakeCone(
            gp_Ax2(gp_Pnt(x,0.,-2.8),gp_Dir(0,0,1)),PIN/2-.25,PIN/2,.25).Shape())
        if x>0:boss=cut(boss,*(box(a,b,-3,3,-4,.61)for a,b in ((x-3,x-.80),(x+.80,x+3))))
        raw=join(raw,boss)
    p=Part('D61','四孔末轴测量板',raw,'7075-T6',RUBY,'CNC','整料加工。保护定位凸销和测量环。')
    p.drill(MOUNT,4.5,start=8,depth=8,through=True,note='M4×14 穿孔')
    for name,(x,y,z)in zip(LABELS,POINTS):p.drill((x,y),12.,start=z,depth=z,through=True,note=name+' 测量孔')
    return p

def lettering():
    chars=dict(GLYPH,**{'6':'45160501103041433303','+':'0343 2125'})
    lines=[
        (label,[(round(x+(6*i+float(u)-(6*len(label)-2)/2)*h/6,6),round(y+(float(v)-3)*h/6,6))
               for u,v in zip(seq[0::2],seq[1::2])])
        for label,x,y,h in [('D1',38,0,3.4),('D2',0,34,3.4),('D3',-42,0,3.4),('D4',0,-32.,3.4),
             ('A350',0.,-24.,2.9),('D61',0.,24.,2.9),('+',29.,0.,3.)]
        for i,c in enumerate(label)for seq in chars[c].split()]
    return lines+[('D2-key',[(-1.5,19.),(0.,21.2),(1.5,19.),(-1.5,19.)])]
def marks():
    from ezdxf import new,readfile,units
    from shapely.geometry import Point,LineString
    f=OUT/'D61-Mark.dxf'
    doc=new('R2010',units=units.MM)
    doc.layers.add('MARK',color=7)
    doc.layers.add('REF_ONLY',color=4,plot=0)
    m=doc.modelspace()
    circles=[(0.,0.,17.5)]+[(x,y,3.5)for x,y in MOUNT]+[(x,y,11.5)for x,y,z in POINTS]
    for x,y,r in circles:m.add_circle((x,y),r,dxfattribs={'layer':'REF_ONLY'})
    lines=lettering()
    clear=100.
    for _,pts in lines:
        geo=LineString(pts)
        assert all((abs(x)<10 or abs(y)<10)and math.hypot(x,y)<46 for x,y in pts)
        clear=min(clear,min(geo.distance(Point(x,y))-r for x,y,r in circles))
        m.add_lwpolyline(pts,dxfattribs={'layer':'MARK'})
    assert clear>1.,clear
    doc.saveas(f)
    r=readfile(f)
    assert r.units==units.MM and not r.audit().has_errors
    assert len(r.modelspace().query('CIRCLE'))==9 and r.layers.get('REF_ONLY').dxf.plot==0
    for g,(_,a)in zip(r.modelspace().query('LWPOLYLINE'),lines,strict=True):
        assert g.dxf.layer=='MARK' and g.get_points('xy')==a
    return len(lines),round(clear,5)
def pieces(p):
    items={'A61':(move(read_step(A61),rx(180)),BRASS,'datum')}
    for i,(x,y)in enumerate(circle(12,6),1):
        items['R'+str(i)]=(move(socket(4,10).solid,offset(x,y,-4.1)),GRAPHITE,'origin')
    items['D61']=(p.solid,RUBY,'gauge')
    for i,(x,y)in enumerate(MOUNT,1):
        items['S'+str(i)]=(move(socket(4,14).solid,offset(x,y,8)),STEEL,'use')
    return items
def export_blender(items,file):
    series=list(sub(read_step(file,False)))
    assert len(series)==len(items)
    def val(q):return np.r_[bbox(q).ravel(),props(q)[1],np.cbrt(props(q)[0])]
    index=np.stack([val(q)for q in series]);used=set();objects={}
    for k,(s,col,role)in items.items():
        delta=np.max(np.abs(index-val(s)[None,:]),axis=1)
        i=int(delta.argmin())
        assert delta[i]<1.e-5 and i not in used,(k,delta[i])
        used.add(i)
        v,t=triangles(series[i],.005,.10)
        xyz,ids=np.unique(np.rint(v.astype(float)*1.e5).astype('int64'),axis=0,return_inverse=True)
        objects[k]=dict(role=role,color=col,vertices=(xyz/1.e5).tolist(),triangles=ids.ravel()[t].tolist())
    dest=ROOT/'build'/'blender';dest.mkdir(exist_ok=True,parents=True)
    with gzip.open(dest/'datum.json.gz','wt',encoding='utf8')as f:
        json.dump(dict(objects=objects,marks=lettering(),rings=POINTS.tolist(),source=sha(file)),f,separators=(',',':'))
def build():
    STEP.mkdir(parents=True,exist_ok=True)
    p=work()
    v,m,b,kg=p.data
    print('gauge',kg*1000,'g',m,b,flush=True)
    items=pieces(p)
    direct=STEP/'D61.step'
    asm=STEP/'D61-A61.step'
    report=[export_step([('D61',p.solid,RUBY)],direct),
            export_step([(k,t,c)for k,(t,c,g)in items.items()],asm)]
    write(OUT/'Readback.csv','file items solids mm3 reopen_mm3 status'.split(),report)
    write(OUT/'Gauge.csv','id X_mm Y_mm Z_mm bore_mm pad_OD_mm'.split(),[
        [k,*r,12,23]for k,r in zip(LABELS,POINTS)])
    write(OUT/'Drill.csv','id X_mm Y_mm Z_mm diameter_mm depth_mm label'.split(),[
        [i,*h.p,h.diameter,h.depth,h.note]for i,h in enumerate(p.holes,1)])
    write(OUT/'Fasteners.csv','id gauge_hole A61_hole from_face_mm plunge_mm A61_effective_mm type'.split(),[
        [f'S{i}',i,j,8.,6.,7.,'M4x14']for i,j in enumerate([13,12,11,10],1)])
    checks=check('final',{n:f for n,(f,c,g)in items.items()})
    # Check loading, including both pilot entrances. R1..R6 stay in the exposed bore.
    for d in [.01,1.,2.6,2.8,3.,8.,18.]:
        checks.extend([row for row in check('insert'+str(d),{
            'D61':move(items['D61'][0],offset(z=d)),'A61':items['A61'][0]})])
    tools=[]
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    for code,(x,y)in enumerate(MOUNT,1):
        # Through the complete stroke behind a 3 mm hex bit. An 8 mm driver
        # envelope above each head is most restrictive once fully seated.
        safe=cyl(4.,12.,68.,x,y)
        a=BRepExtrema_DistShapeShape(p.solid,safe)
        assert a.IsDone()and a.Value()>3.9
        tools.append([f'S{code}',round(a.Value(),5)])
    write(OUT/'Pairs.csv','state A B distance_mm common_mm3'.split(),checks)
    chords=distances(POINTS)
    assert np.diff(np.sort(chords)).min()>1.2
    mark=marks()
    results=dict(scope='Static inspection only. A61 with its rotor screws, no changer or leads. Threads are simplified.',
        a61_sha256=sha(A61),plate_sha256=sha(direct),assy_sha256=sha(asm),
        plate_vol_mm3=round(v,4),plate_g=round(1000*kg,3),plate_cog_mm=m.round(6).tolist(),
        nominal_with_screws_g=round((kg+4*socket(4,14).data[3])*1000,4),
        blank_span_mm=(b[1]-b[0]).round(5).tolist(),pairs=len(checks),plate_and_flange=66,entry_steps=7,
        overlaps=0,distances_mm={LABELS[i]+'-'+LABELS[j]:round(val,6) for (i,j),val in zip(PAIRS,chords)},
        min_difference_mm=round(np.diff(np.sort(chords)).min(),6),marks=mark[0],mark_clearance_mm=mark[1],
        driver_clearance_mm=tools,thread_simulation=False,contacts_tested=False,measured_units=0)
    (OUT/'Check.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    export_blender(items,asm)
    print(results,flush=True)
if __name__=='__main__':build()
