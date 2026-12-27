"""R1 paired-finger adjustment and angular clearance study. Offline only."""
from itertools import product,combinations
from .assembly import assembly,carrying
from .geometry import *
from .relief import WIDTH,END,TIP
from .pcb_carrier import handle
from .export import export_step,writecsv,OUT
from .projection import read_step
from a350.vision import write
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
import cv2 as cv
import json
G=OUT/'Grip'
XY=.36
YAW=.40
LIMIT=.04

def size(t):
    p=Part('T13','实配调整片',plate(7.6,14,t,.7),'SUS304',STEEL,'切割',
       '仅在实测需补偿时装。中心 0,±3.5。按单边需求厚度订货。')
    p.drill([(0,-3.5),(0,3.5)],3.5)
    return p
def drawing():
    import ezdxf
    from ezdxf import units
    path=G/'T13.dxf'
    doc=ezdxf.new('R2010');doc.units=units.MM
    doc.layers.add('THROUGH',color=7)
    top=doc.modelspace()
    x=3.8;y=7.;r=.7;b=math.tan(math.pi/8)
    top.add_lwpolyline([(-x+r,-y,0),(x-r,-y,b),(x,-y+r,0),(x,y-r,b),
                        (x-r,y,0),(-x+r,y,b),(-x,y-r,0),(-x,-y+r,b)],format='xyb',
                       close=True,dxfattribs={'layer':'THROUGH'})
    for a in [-3.5,3.5]:top.add_circle((0,a),1.75,dxfattribs={'layer':'THROUGH'})
    doc.saveas(path)
    net=ezdxf.readfile(path)
    assert not net.audit().has_errors and net.units==units.MM
    m=net.modelspace();c=m.query('CIRCLE');poly,=m.query('LWPOLYLINE')
    assert poly.closed and len(c)==2 and len(list(poly.virtual_entities()))==8
    area=7.6*14-(4-math.pi)*.7**2-2*math.pi*1.75**2
    assert abs(area-size(.2).data[0]/.2)<.00001
    for k,item in enumerate(c):
        assert np.allclose(item.dxf.center,[0,7*k-3.5,0])and item.dxf.radius==1.75
    xy=np.asarray(poly.get_points('xy'))
    assert np.allclose(np.ptp(xy,axis=0),[7.6,14])
    arcs=[a for a in poly.virtual_entities()if a.dxftype()=='ARC']
    assert len(arcs)==4 and max(abs(a.dxf.radius-.7)for a in arcs)<1e-7
    return area

def overlap(a,b):return abs(props(op(BRepAlgoAPI_Common,a,b))[0])
def gap(a,b):
    h=BRepExtrema_DistShapeShape(a,b);h.Perform()
    assert h.IsDone()
    return h.Value()
def shape(d):
    q=d['hook-R']
    assert np.max(abs(bbox(q)-[[4.95,-5.,-4.],[13.45,5.,29.2]]))<.001
    return q
def installed(A):
    F=carrying();O=np.linalg.inv(F['loadT1'])
    return {k:move(a.part.solid,O@a.world(F))for k,a in A.items.items()
            if k.startswith(('slide-','hook-'))or k in ('MH16','P02')}
def mate(d):
    # Simulate the actual change in finger width, shim and screw position. Unit mm.
    forms=[];cases=[];verified=[]
    for t in [0.,.05,.10,.15,.20,.25,.30,.35]:
        if t:verified.append(export_step([('T13',size(t).solid,STEEL)],G/f'T13-{int(round(t*1000)):03}.step'))
        for excursion in [0.,2.9+t,4.1+t]:
            # 14.2..14.9 closed, 20.7..23.1 open, an equal split on matched fingers.
            # In the assembly, each slide moves inwards by t; the adjustment plate
            # keeps the closed hook at X=7.45 independent of t.
            bodies=[('MH16',d['MH16'],GRAPHITE)]
            for name,s in [('L',-1),('R',1)]:
                for key in ['slide-'+name,'hook-'+name,'hook-'+name+'.01','hook-'+name+'.02']:
                    a=d[key]
                    bodies.append((key,move(a,offset(x=s*(excursion-(t if key.startswith('slide')else 0.)))),STEEL if '.'in key else GRAPHITE))
                if t:
                    T=offset(7.45-t+excursion,0,21.9)@XP
                    if s<0:T=rz(180)@T
                    bodies.append(('T13-'+name,move(size(t).solid,T),CLOUD))
            pair_count=0
            for (ka,a,_),(kb,b,_)in combinations(bodies,2):
                pair_count+=1
                if np.any(np.minimum(bbox(a)[1],bbox(b)[1])-np.maximum(bbox(a)[0],bbox(b)[0])<1.e-6):continue
                v=overlap(a,b)
                assert v<1.e-6,(ka,kb,t,excursion,v)
            cases.append((t,excursion,pair_count))
            if abs(t-.35)<.001 and not excursion:
                verified.append(export_step(bodies,G/'T1-fingers-0350.step'))
        forms.append([round(14.9-2*t,2),t,round(6+t,3),round(4-t,3),round(20.7+2*t,2),round(23.1+2*t,2)])
    writecsv(G/'Setting.csv','实测闭合跨距_mm 对称示例每片厚度_mm M3夹厚_mm 名义旋入_mm 调整后开端跨距小_mm 调整后开端跨距大_mm'.split(),forms)
    writecsv(G/'Readback.csv','file instances solids CAD_mm3 STEP_mm3 BREP'.split(),verified)
    return dict(fits=len(cases),pairs=sum(c[-1]for c in cases),thread_min_mm=3.65,
                dxf_mm2=round(drawing(),6),readback=len(verified))

def area(sign,dx,dy,angle,t):
    # Intersection of flat lands only. Exclude T12 fillet and both lead-outs.
    def plate(s,x0,x1,y):
        return np.array([[s*x0,-y],[s*x1,-y],[s*x1,y],[s*x0,y]],float)
    foot=plate(sign,4.95+t,6.85+t,5.)
    flat=plate(sign,4.3,TIP,END)
    flat=flat@rz(angle)[:2,:2].T+[dx,dy]
    return float(cv.intersectConvexConvex(foot.astype('f'),flat.astype('f'))[0])
def envelope(d):
    hooks=[('L',-1,d['hook-L']),('R',1,shape(d))]
    grip={'P02':d['P02'],'PB3':move(handle().solid,offset(z=-7.4))}
    assert np.allclose(bbox(grip['PB3']),[[-6.7,-13,-7.4],[6.7,13,5]],atol=.0001)
    # Reconstitute just the unrelieved contact edge. Compare the original
    # R0.6 root and the actual revised chamfer at a deliberate 0.36 mm shift.
    old=box(4.3,6.7,-5.95,5.95,0,5)
    before=overlap(d['hook-R'],move(old,offset(x=XY)))
    assert before>.005,before
    out=[];summary={}
    steps=[('open',2.85,12.),('open',2.85,0.),('open',2.85,-1.),
           ('close',1.5,-1.),('close',0.,-1.),('rise',0.,-.5),('rise',0.,-.05),('bear',0.,0.)]
    for name,part in grip.items():
        cases=0;valid_area=[];gaps={};hits=0;peak=0.
        for dx,dy,a in product((-XY,0.,XY),(-XY,0.,XY),(-YAW,0.,YAW)):
            T=offset(dx,dy)@rz(a);pl=move(part,T)
            for side,sign,tool in hooks:
                for t in (-LIMIT,LIMIT):
                    ar=area(sign,dx,dy,a,t)
                    assert ar>8.6,(side,dx,dy,a,t,ar)
                    valid_area.append(ar)
                    for phase,x,z in steps:
                        h=move(tool,offset(sign*(x+t),0,z))
                        dist=gap(pl,h)
                        v=overlap(pl,h)if dist<.0005 else 0.
                        peak=max(v,peak)
                        assert v<.00001 and (dist<.00001)==(phase=='bear'),(side,dx,dy,a,t,phase,x,z,v,dist)
                        if phase=='bear':hits+=1
                        else:gaps[phase]=min(gaps.get(phase,1.e3),dist)
                        cases+=1
                        out.append([name,side,dx,dy,a,t,phase,x,z,round(dist,6),round(v,7),round(ar,6)if phase=='bear'else''])
        summary[name]=dict(tested=cases,bearing=hits,max_overlap_mm3=round(peak,8),
             min_flat_area_per_hook_mm2=round(min(valid_area),5),gap_mm={k:round(v,5)for k,v in gaps.items()})
        print(name,summary[name],flush=True)
    writecsv(G/'Contacts.csv','part side x_mm y_mm yaw_deg setup_mm stage opening_mm z_mm separation_mm overlap_mm3 flat_area_mm2'.split(),out)
    return dict(unrelieved_corner_volume_mm3=round(before,7),cases=summary,
                note='Nominal solid geometry. Parameter limits X/Y +/-0.36 mm each, yaw +/-0.40 deg and fingertip radial fit +/-0.04 mm. Samples only. Tilt, differential height, finish, wear and pressure excluded.')
def main():
    G.mkdir(exist_ok=True,parents=True)
    d=installed(assembly())
    fits=mate(d);print(fits,flush=True)
    write(G/'Fit.json',dict(settings=fits,contact=envelope(d)))
if __name__=='__main__':main()
