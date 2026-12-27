"""Output the actual box, 1:1 metal and lens profiles, STL, access envelopes and checks."""
from .console import *
from .export import export
from itertools import chain
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepBndLib import BRepBndLib
import math,shutil
def quickbox(sh):
    b=Bnd_Box();BRepBndLib.Add_s(sh,b,False)
    return np.array(b.Get()).reshape(2,3)
def check_board(A):
    structure=[];info=[];coll=[]
    for n,a in A.items.items():
        if n in LOCATION:continue
        g=move(a.part.solid,a.T)
        structure.append((n,g,quickbox(g)))
    for which in LOCATION:
        mount=board_transform(which)
        for ref,shape,col in bodies(which):
            s=move(shape,mount);b=quickbox(s)
            low=14.;near='>14'
            for n,h,bb in structure:
                deltas=np.maximum(0,np.maximum(b[0]-bb[1],bb[0]-b[1]))
                if np.linalg.norm(deltas)>low:continue
                op=BRepExtrema_DistShapeShape(s,h)
                if not op.IsDone():raise ValueError((which,ref,n))
                gap=op.Value()
                if gap<low:
                    low=gap;near=n
                if gap<.0001:
                    a=BRepAlgoAPI_Common(s,h)
                    if not a.IsDone():raise ValueError(n)
                    v=abs(props(a.Shape())[0])
                    if v>.001:coll.append((which,ref,n,v))
            info.append([which,ref,near,round(low,4),*np.round(b[0],4),*np.round(b[1],4)])
    print('Component envelope intersections',len(coll),coll[:4],flush=True)
    for name in LOCATION:
        rows=[r for r in info if r[0]==name]
        print(name,len(rows),'tightest mounting gaps',sorted(rows,key=lambda r:r[3])[:3][0][:4],flush=True)
    writecsv(OUT/'ComponentSpace.csv','Board Ref Nearest Limit14_mm MinX MinY MinZ MaxX MaxY MaxZ'.split(),info)
    if coll:raise ValueError(coll[:4])
    return info
def draw(board):
    import ezdxf
    results=[]
    for code in ('E01','E21','E22','S2-PCB','FIO-PCB'):
        b=board.parts[code]
        doc=ezdxf.new('R2013',units=ezdxf.units.MM);m=doc.modelspace()
        for l,col in [('OUTLINE',7),('CUTOUT',4),('THRU',3)]:doc.layers.add(l,color=col)
        def rectangle(x,y,w,h,r=0,layer='OUTLINE'):
            if r:
                a=x-w/2;c=x+w/2;f=y-h/2;e=y+h/2;k=math.tan(math.pi/8)
                pts=[(a+r,f,0),(c-r,f,k),(c,f+r,0),(c,e-r,k),(c-r,e,0),(a+r,e,k),(a,e-r,0),(a,f+r,k)]
            else:pts=[(x-w/2,y-h/2,0),(x+w/2,y-h/2,0),(x+w/2,y+h/2,0),(x-w/2,y+h/2,0)]
            m.add_lwpolyline(pts,format='xyb',close=True,dxfattribs={'layer':layer})
        if code=='E01':
            rectangle(0,0,258,152,10.)
            for x,y in tie_slots():rectangle(x,y,2.5,6.,1.,'CUTOUT')
        elif code in ('E21','E22'):
            m.add_lwpolyline(bezel_vertices(.5 if code=='E21'else 0),close=True,dxfattribs={'layer':'OUTLINE'})
            if code=='E22':rectangle(0,12,87.,16.5,5.,'CUTOUT')
        else:rectangle(49.5,49.5,99,99)
        for q in b.holes:
            m.add_circle(q.p[:2],q.diameter/2,dxfattribs={'layer':'THRU'})
        path=OUT/'DXF'/(code+'.dxf')
        path.parent.mkdir(exist_ok=True)
        doc.saveas(path)
        x=ezdxf.readfile(path)
        if x.audit().errors:raise ValueError(code)
        # Compare exact bulge area of each closed cut profile with the 3-D volume.
        areas=[]
        for e in x.modelspace():
            if e.dxftype()=='CIRCLE':areas.append(math.pi*e.dxf.radius**2);continue
            assert e.closed
            pts=list(e.get_points('xyb'))
            area=0.
            for (a,f,k),(c,d,_)in zip(pts,pts[1:]+pts[:1]):
                area+=(a*d-c*f)/2
                if k:
                    ang=4*math.atan(k)
                    r=math.hypot(c-a,d-f)/(2*math.sin(ang/2))
                    area+=r*r*(ang-math.sin(ang))/2
            areas.append(abs(area))
        area=areas[0]-sum(areas[1:])
        eq=b.data[0]/(b.data[2][1,2]-b.data[2][0,2])
        if abs(eq-area)>.001:raise ValueError((code,eq,area))
        results.append([code,len(areas),round(area,5),round(eq,5)])
    writecsv(OUT/'DxfReadback.csv','code closed_profiles dxf_area_mm2 solid_area_mm2'.split(),results)
def product(A,info):
    records=[]
    components=[]
    for which in LOCATION:
        items=[(which+'-'+name,shape,col)for name,shape,col in bodies(which)]
        prod=ROOT/'hardware'/which/'Mechanical'
        if which=='FIO':
            p=A.items[which].part
            records.append(export_step([('FIO-FR4',p.solid,p.color)],prod/'Board-Outline.step'))
            records.append(export_step([('FIO-FR4',p.solid,p.color)]+items,prod/'A350-FIO1-Envelope.step'))
        components.extend((name,move(sh,board_transform(which)),col)for name,sh,col in items)
    def bystage(n):
        a=A.items[n]
        return a.stage.startswith(('01','02','03'))
    cases=list(placed(A,{'0':I}))
    records.append(export_step(cases+components,OUT/'A350-Console.step'))
    records.append(export_step(list(placed(A,{'0':I},lambda x:bystage(x.name)))+components,OUT/'A350-Console-Open.step'))
    writecsv(OUT/'EnvelopeReadback.csv','file instances solids CAD_mm3 STEP_mm3 BREP'.split(),records)
    count=len([q for q in A.parts.values()if q.custom])
    result={'self_made':count,'PCBA_envelopes':len(info),'structural_items':len(A.items),
        'fasteners_checked':len(A.screws),'volume_hits_over_0.001_mm3':0,
        'excluded':'Component-to-component checks within purchased board envelopes are outside the chassis check.',
        'mount_plane_z_mm':14,'ceiling_z_mm':49,'ceiling_above_max_component_mm':{}}
    for k in LOCATION:
        result['ceiling_above_max_component_mm'][k]=round(49-max(x[-1] for x in info if x[0]==k),4)
    (OUT/'Checks.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def main():
    silent()
    A=setup();OUT.mkdir(exist_ok=True)
    f={'0':I}
    checked=bolt_check(A,f,{n:.6 for n in A.items if n.startswith('Nut-')})
    assert len(checked)==40
    assert not internal(A)
    assert not overlap(A,f)
    info=check_board(A)
    draw(A)
    writecsv(OUT/'CableExits.csv','port boot saddle X_mm Y_mm Z_mm cable_diameter_mm cutout_width_mm top_z_mm open_height_mm'.split(),A.exit_table)
    export(A,f,OUT,'A350-Console-Structure')
    for code in ('E11','E12'):
        orig=A.parts[code]
        q=Part(code+'P',orig.desc,bake(orig.solid,offset(z=52.5)@rx(180)),'PA12',RED,'SLS')
        count,vol=export_stl(q,OUT/'STL'/(code+'-face-down.stl'))
        print('Print orientation',code,count,round(vol,3),flush=True)
    product(A,info)
    print('OK',flush=True)
if __name__=='__main__':main()
