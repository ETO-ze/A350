"""MT4 bench base. The board is driven by the pin map that was verified against CAM.
All dimensions in mm. Origin at the lower left PCB corner projected onto the table.
The connector insulators, contact noses and screw threads are simplified aids to assembly.
"""
from .geometry import *
from .export import export_step,export_stl,triangles
from .projection import read_step
from .qc_request import write,sha
from a350.spec import ROOT
from itertools import combinations
import csv,json,gzip,zipfile,tempfile
OUT=ROOT/'hardware'/'MT4'
DEST=OUT/'Mechanical'
TMP=ROOT/'build'/'blender'
MOUNT=[(x,y)for y in (4.,44.)for x in (4.,68.)]
DECK=11.2
TOP=DECK+1.6
FLOOR=5.8
RECESS=4.6
def polygon(pts,z0,z1):return path(pts[0],pts[1:],z0,z1)
def hexagon(x,y,af,z0,z1):return polygon(circle(af/math.sqrt(3),6,0,x,y),z0,z1)
def pads():
    with (OUT/'Documents/Pads.csv').open('r',encoding='utf-8-sig')as f:
        return {r['Pad']:(float(r['X_from_left_mm']),round(48.-float(r['Y_from_top_mm']),5),float(r['PTH_mm']),float(r['D_x_mm']),float(r['D_y_mm']))for r in csv.DictReader(f)}
def base():
    v=join(rect(-3.,75.,-3.,51.,5.8,0,FLOOR),rect(15.,57.,-11.,3.,3.,0,FLOOR))
    v=cut(v,rect(21.,51.,-10.1,-2.1,.85,5.20,6.1))
    for x,y in MOUNT:
        v=join(v,cyl(5.45,5.25,DECK,x,y))
        v=cut(v,cyl(1.8,-1,DECK+1,x,y),hexagon(x,y,5.90,-1,RECESS))
    # Top faces of every rib and boss contact the solder mask, away from all solder fillets.
    for x in (30.,40.,50.,60.):
        v=join(v,rect(x-1.55,x+1.55,8.2,39.8,1.5,5.25,DECK))
    for y in (10.45,19.55,28.45,37.55):
        v=join(v,rect(8.2,26.7,y-1.40,y+1.40,1.35,5.25,DECK))
    for x in (-3.04,75.04):
        for y in (12.,16.,20.,24.,28.,32.,36.):
            v=cut(v,cyl(.85,-1.,6.1,x,y))
    return v
def screw(x,y):
    shoulder=TOP+.50
    bolt=join(cyl(2.75,shoulder,shoulder+3.,x,y),cyl(1.50,shoulder-12.,shoulder+.12,x,y))
    return cut(bolt,hexagon(x,y,2.5,shoulder+1.62,shoulder+3.1))
def make_board():
    v=box(0,72,0,48,DECK,TOP)
    for x,y in MOUNT:v=cut(v,cyl(1.60,DECK-1,TOP+1,x,y))
    for x,y,d,_,_ in pads().values():
        if d:v=cut(v,cyl(d/2,DECK-1,TOP+1,x,y))
    return v
def nose(x,y,z,high,low):
    # Contact silhouette only. No spring travel or contact resistance assumptions.
    q=join(cyl(.8,z-low,z+2.4,x,y),cyl(.935,z+2.25,z+high,x,y))
    return cut(q,box(x-.083,x+.083,y-1,y+1,z+high-2.8,z+high+.35),
            box(x-1,x+1,y-.083,y+.083,z+high-2.8,z+high+.35))
def insulators():
    z=TOP
    a=rect(10.45,24.35,30.4,35.6,.22,z,z+8.80)
    for x in [9.65,24.15]:
        t=box(x,x+1.,32.61,33.39,z+5.15,z+7.72)
        a=join(a,t)
    a=cut(a,polygon([(10.95,31.),(18.52,31.),(19.48,31.95),(19.48,34.05),(18.52,35.),(10.95,35.)],z+2.,z+9.),
          box(20.06,23.84,31.,35.,z+1.95,z+9.))
    a=join(a,box(15.36,15.94,30.68,31.55,z+2.,z+8.80))
    b=cut(polygon([(5.9,13.65),(7.35,12.2),(16.10,12.2),(16.10,17.8),(7.35,17.8),(5.9,16.35)],z,z+10.70),
          polygon([(6.47,13.90),(7.61,12.76),(15.54,12.76),(15.54,17.24),(7.61,17.24),(6.47,16.10)],z+2.1,z+11.),
          box(9.62,12.38,16.6,18.25,z+6.65,z+8.85))
    gh=cut(rect(21.125,26.875,12.875,17.125,.20,z+.15,z+4.20),
            box(21.96,26.04,13.28,16.68,z+1.15,z+4.5),
            box(22.93,25.07,16.33,17.24,z+2.20,z+3.61))
    a1=[];b1=[];g1=[]
    for r,(x,y,d,w,h)in pads().items():
        if r[0]!='J':continue
        comp=r[:2];pin=int(r[3:])
        if comp=='J1':
            if pin<=2:
                a=cut(a,cyl(.82,z-.25,z+2.3,x,y))
                a1.append(nose(x,y,z,7.95,2.50))
            else:
                a=cut(a,box(x-.32,x+.32,y-.32,y+.32,z-.12,z+2.3))
                a1.append(box(x-.30,x+.30,y-.30,y+.30,z-2.2,z+7.72))
        if comp=='J2':
            b=cut(b,cyl(.82,z-.25,z+2.3,x,y))
            b1.append(nose(x,y,z,9.36,3.))
        if comp=='J3':
            if pin<=2:
                gh=cut(gh,box(x-.175,x+.175,14.46,14.80,z+.04,z+1.40))
                foot=box(x-.145,x+.145,y-.49,14.775,z,z+.15)
                g1.append(join(foot,box(x-.145,x+.145,14.49,14.77,z+.12,z+3.46)))
            else:g1.append(box(x-.33,x+.33,y-1.00,y+1.14,z,z+.15))
    return [('J1',a,a1,'191E25'),('J2',b,b1,'F2AE20'),('J3',gh,g1,'F1F0E9')]
def parts():
    items=[]
    def add(key,s,col,cls,style):
        assert valid(s),key
        items.append((key,s,col,cls,style))
    add('MTB',base(),'333946','Base','GraphiteR')
    add('ID',rect(21.6,50.4,-9.55,-2.65,.45,5.2,5.43),'CC9741','Base','Token')
    add('MT4',make_board(),'891026','Plate','PCB')
    for name,body,contacts,c in insulators():
        add(name,body,c,name,name+'Shell')
        for i,q in enumerate(contacts,1):
            add(name+'-'+str(i),q,'D4A053'if name!='J3'else'BDC0C3',name,'Contact'if name!='J3'else'Tail')
    for i,(x,y)in enumerate(MOUNT):
        add('Washer'+str(i+1),tube(3.5,1.6,TOP,TOP+.5,x,y),'C1CAD2','Clamp','Tail')
        add('Bolt'+str(i+1),screw(x,y),'606877','Screws','Cap')
        add('Nut'+str(i+1),cut(hexagon(x,y,5.5,RECESS-2.4,RECESS),cyl(1.50,0,5,x,y)),'A7B2B7','Nuts','Tail')
    return items
def clearance(items):
    boxes={k:bbox(s)for k,s,*_ in items}
    checks=0
    for (n,a,*_),(m,b,*_)in combinations(items,2):
        d=np.minimum(boxes[n][1],boxes[m][1])-np.maximum(boxes[n][0],boxes[m][0])
        if min(d)<.00001:continue
        v=props(op(BRepAlgoAPI_Common,a,b))[0]
        if abs(v)>1.e-5:raise ValueError((n,m,d,v))
        checks+=1
    return checks
def main():
    DEST.mkdir(exist_ok=True,parents=True)
    items=parts()
    n=clearance(items)
    p=Part('MTB','核线板承托',items[0][1],'PETG','333946','打印')
    step=export_step([items[0][:3]],DEST/'MTB.step')
    stl=export_stl(p,DEST/'MTB.stl')
    rows=[];exports=[step]
    for variant,omit in [('A',['J2','J3']),('B',['J1']),('AB',[])]:
        selection=[a[:3]for a in items if a[3]not in omit]
        file=DEST/('MT4-'+variant+'.step')
        exports.append(export_step(selection,file))
        if variant=='AB':
            pack(TMP,items,file)
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    for ref,(x,y,d,w,h) in pads().items():
        if not d:continue
        # Conservative envelope of annular pad and fillet (square pin 1). Record clear distance
        # to the actual base both laterally and below. Factory solder volume is not predicted.
        env=box(x-w/2,x+w/2,y-h/2,y+h/2,DECK-2.40,DECK)
        ext=BRepExtrema_DistShapeShape(items[0][1],env)
        assert ext.IsDone()
        gap=ext.Value()
        if gap<.85:raise ValueError((ref,gap))
        rows.append([ref,x,y,d,w,h,round(gap,4)])
    write(DEST/'Pads.csv','pad from_left from_bottom PTH pad_w pad_h gap_to_base_mm'.split(),rows)
    write(DEST/'Fasteners.csv','location x y npth seat_height hex_AF hex_depth screw washer nut'.split(),
       [[i,x,y,3.2,DECK-RECESS,5.9,4.6,'M3x12','3.2x7x0.5','M3 AF5.5x2.4']for i,(x,y)in enumerate(MOUNT,1)])
    write(DEST/'Models.csv','name group colour xmin ymin zmin xmax ymax zmax'.split(),
       [[k,g,c,*bbox(s).reshape(-1).round(5)]for k,s,c,g,_ in items])
    results=dict(revision='MT4-01',purpose='isolated harness check only',physical_fit=False,
        simplified=['socket interiors and contacts','all threaded interfaces','labels','solder and leads'],
        pcb=[72.,48.,1.6],base_mm=(bbox(p.solid)[1]-bbox(p.solid)[0]).round(4).tolist(),deck_mm=DECK,
        gauge_envelope_depth_mm=2.4,closest_pad_gap_mm=min(row[-1]for row in rows),
        tool_head_OD_mm=5.5,nominal_screw_tip_above_table_mm=round(TOP+.5-12.,3),
        nut_engagement_surplus_mm=round(RECESS-2.4-(TOP+.5-12.),3),
        mesh_watertight=True,mesh_triangles=int(stl[0]),mesh_volume_mm3=round(float(stl[1]),4),
        solid_volume_mm3=round(p.data[0],4),base_mass_solid_PETG_g=round(p.data[-1]*1000,3),
        checks=dict(combinations=len(list(combinations(items,2))),boolean_checks=n,intersections=0),step_reread=exports)
    (DEST/'Check.json').write_text(json.dumps(results,indent=1,ensure_ascii=False)+'\n',encoding='utf8')
    print(results)
def pack(target,items,file):
    # Load the issued STEP afresh and match every solid before tessellating for Blender.
    series=list(sub(read_step(file,False)))
    assert len(series)==len(items)
    def key(q):return np.r_[bbox(q).ravel(),props(q)[1],np.cbrt(props(q)[0])]
    src=np.stack([key(q)for q in series])
    used=set()
    data={}
    for k,s,c,g,style in items:
        delta=np.max(np.abs(src-key(s)[None,:]),axis=1)
        i=int(delta.argmin())
        assert delta[i]<1.e-5 and i not in used,(k,delta[i])
        used.add(i)
        v,t=triangles(series[i],.006,.12)
        xyz,index=np.unique(np.rint(v.astype(float)*1.e5).astype('int64'),axis=0,return_inverse=True)
        data[k]=[g,style,(xyz/1.e5).tolist(),index.ravel()[t].tolist()]
    target.mkdir(parents=True,exist_ok=True)
    with gzip.open(target/'mt4.json.gz','wt',encoding='utf8') as f:
        json.dump(dict(objects=data,source=sha(file)),f,separators=(',',':'))
    import sys
    sys.path.insert(0,str(OUT/'source'))
    from panel import paint
    with tempfile.TemporaryDirectory()as d,zipfile.ZipFile(OUT/'Fabrication'/'A350-MT4-Gerber.zip')as z:
        for name in z.namelist():
            if name!=Path(name).name:raise ValueError(name)
            (Path(d)/name).write_bytes(z.read(name))
        for s in ('Top','Bottom'):paint(Path(d),ROOT/'build'/'uv'/'MT4',s,42)
if __name__=='__main__':main()
