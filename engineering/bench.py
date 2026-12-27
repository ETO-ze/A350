"""A removable drilling template for an existing equipment table.
Drilling the template on its own does not establish the supporting structure's rating.
"""
import numpy as np,math,csv
from a350.bench import BOLT,PASS,tails
from a350.spec import ROOT
from a350.kinematics import offset,rx
from .geometry import Part,cut,box,rect,cyl,tube,join,valid,bbox,props,socket,move,sub,op
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from .export import export_step,writecsv,export_stl
from .loom_cad import bend_solid
from .field import D,source
from pathlib import Path
DEST=D/'Bench'
def board():
    b=Part('W30','参考工装台面',rect(-600,600,-330,630,16,-98,-86),'6061-T6','656a73','CNC')
    b.drill(BOLT,9.)
    for a,z,hole,*_ in PASS.values():b.drill((a,z),hole)
    return b
def collar(k):
    x,y,D,d,l=PASS[k]
    # Split along +Y after printing or moulding, before passing the factory cables.
    z=join(tube(l/2,d/2,-86,-84),tube((D-.35)/2,d/2,-99,-86))
    return cut(z,box(-.3,.3,0,l,-102,-81))
def prints():
    rows=[]
    for slot,label,qty in [('P0','G-P0',1),('D1','G-D',2),('V','G-V',1)]:
        a=collar(slot)
        # Print the wide lip on the bed. Assembly datum is retained only in STEP.
        f=Part(label,'台面护套',move(a,offset(z=-84)@rx(180)),'TPU','242829','FDM')
        assert abs(bbox(f.solid)[0,2])<1.e-5
        faces,v=export_stl(f,DEST/'STL'/(label+'.stl'))
        rows.append([label,qty,round(props(a)[0],3),round(float(v),3),faces,'PASS'])
    writecsv(DEST/'STL/Readback.csv','code qty CAD_mm3 STL_mm3 triangles closed'.split(),rows)
def drill(b):
    import ezdxf
    doc=ezdxf.new('R2013',units=ezdxf.units.MM);m=doc.modelspace()
    for layer,col in [('STAND',7),('PLATE',4),('PASS',2)]:doc.layers.add(layer,color=col)
    r=16.;a=-600.;c=600.;f=-330.;e=630.;k=math.tan(math.pi/8)
    pts=[(a+r,f,0),(c-r,f,k),(c,f+r,0),(c,e-r,k),(c-r,e,0),(a+r,e,k),(a,e-r,0),(a,f+r,k)]
    m.add_lwpolyline(pts,format='xyb',close=True,dxfattribs={'layer':'PLATE'})
    rows=[]
    for j,q in enumerate(b.holes):
        m.add_circle(q.p[:2],q.diameter/2,dxfattribs={'layer':'STAND'if j<12 else'PASS'})
        rows.append(['W21-%02d'%(j+1)if j<12 else list(PASS)[j-12],*q.p[:2],q.diameter])
    doc.saveas(DEST/'W30.dxf')
    rt=ezdxf.readfile(DEST/'W30.dxf')
    assert len(rt.modelspace().query('CIRCLE'))==16 and not rt.audit().errors
    writecsv(DEST/'W30.csv','feature X_mm Y_mm bore_mm'.split(),rows)
def check(v):
    n=0
    for i,(x,u,_)in enumerate(v):
        for y,w,_ in v[:i]:
            a,b=bbox(u);c,d=bbox(w)
            if min(np.minimum(b,d)-np.maximum(a,c))<1e-6:continue
            n+=1
            t=op(BRepAlgoAPI_Common,u,w)
            if abs(props(t)[0])>.001:raise ValueError((x,y))
    print('Bench solid checks',n)
def main():
    DEST.mkdir(parents=True,exist_ok=True)
    b=board();drill(b);prints()
    with (ROOT/'mechanical'/'Transforms.csv').open(encoding='utf-8-sig') as f:
        w=[(float(r[7]),float(r[11]),float(r[15]))for r in list(csv.reader(f))[1:]if r[1]=='W21']
    assert w==[(*p,-86.)for p in BOLT]
    v=[('W30',b.solid,b.color)]
    detail={'W30':b.solid}
    for k,(x,y,D0,d,lip)in PASS.items():
        a=collar(k);v.append(('Grommet-'+k,move(a,offset(x,y,0)),'202328'))
        detail['G-'+('D'if k=='D2' or k=='D1'else k)]=a
    sh=socket(8,25).solid
    for i,(x,y)in enumerate(BOLT):v.append(('S8-%02d'%(i+1),move(sh,offset(x,y,-98)@rx(180)),'24292e'))
    routes={r['id']:r for r in source('Route.csv')}
    lengths=[]
    for k,r,t in tails():
        row=routes[k]
        if np.linalg.norm(np.subtract(t[0],[float(row[a+('0'if k=='P0'else'1')])for a in 'XYZ']))>.02:raise ValueError(k)
        p=np.array(t)
        u=bend_solid([(p[0],p[1]),(p[1],p[11],p[-2]),(p[-2],p[-1])],r)
        lengths.append([k,*t[-1],round(props(u)[0]/math.pi/r**2,2)])
        v.append(('Through-'+k,u,'24282e'))
    writecsv(DEST/'Extensions.csv','route end_X_mm end_Y_mm end_Z_mm used_mm'.split(),lengths)
    check(v)
    rec=[export_step(v,DEST/'A350-Bench.step')]
    for k,u in detail.items():
        rec.append(export_step([(k,u,b.color)],DEST/(k+'.step')))
    writecsv(DEST/'StepReadback.csv','file instances solids CAD_mm3 STEP_mm3 status'.split(),rec)
    print('Bench records',len(v),len(detail))
if __name__=='__main__':main()
