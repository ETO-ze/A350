"""Fabrication data and two checked XCAF assemblies for the J45 fit-up rest."""
from collections import Counter
from pathlib import Path
import math

import ezdxf
import numpy as np

from .export import export_step, writecsv
from .geometry import props, SOCKET, HEAD
from .j45_model import (SET, MOUNTS, D, BASE, CUTS, SIZE, LIFT, DECK, GAP, FOOT, FORK,
                        contour, located, model, work, job, parts, pieces, read, sha)

STEP=D/'STEP'
SECTIONS=D/'DXF'
QUARTER=math.tan(math.pi/8.)


def component_map():
    out={}
    for i in model().items.values():
        out.setdefault(i.part.code,i.part)
        assert abs(i.part.data[0]-out[i.part.code].data[0])<.00001
    return {k:out[k] for k in sorted(out)}


def inventory():
    m=model()
    artis=component_map()
    counts=Counter(i.part.code for i in m.items.values())
    assert sum(counts.values())==53 and sum(v.custom for v in artis.values())==10
    bom=[]
    holes=[]
    for k,p in artis.items():
        v,_,bb,w=p.data
        bom.append([k,p.desc,counts[k],p.material,p.method,*np.round(bb[1]-bb[0],5),
                    round(1000*w,3),round(1000*counts[k]*w,3),
                    ('STEP/'+k+'.step')if p.custom else '',p.note])
        for n,h in enumerate(p.holes,1):
            j=next(i for i in range(3)if h.normal[i])
            face=('+'if h.normal[j]>0 else'-')+'XYZ'[j]
            holes.append([k,n,face,*np.round(h.p,5),h.diameter,h.depth,
                          'THRU'if h.through else'BLIND',h.tap or '',h.cb or '',h.cb_depth or ''])
    writecsv(D/'BOM.csv',['code','description','qty','material','method','dX','dY','dZ','each_g',
                          'total_g','file','note'],bom)
    writecsv(D/'Drill.csv',['code','hole','enter','X','Y','Z','pilot_or_clear','depth','mode',
                             'tap_M','cb_D','cb_depth'],holes)
    bolts=[]
    for s in m.screws:
        k=s['id']
        t=located(m.items[k])
        bolts.append([k,s['part'],s['base'],s['target'],s['m'],s['length'],HEAD[s['m']],SOCKET[s['m']],
                      s['grip'],s['engagement'],s['max_depth'],*np.round(t[:3,3],5),
                      *[int(round(i))for i in t[:3,2]],s['note']])
    writecsv(D/'Fasten.csv',['instance','code','base','target','M','L','head_D','AF','grip','thread_in',
                              'available','seat_X','seat_Y','seat_Z','out_X','out_Y','out_Z','note'],bolts)
    writecsv(D/'Datum.csv',['stand','engage_after','part','tip','post','L','post_X','post_Y',
                            'fork_seat_Z','rim_Y','rim_Z','local_U','local_n','mid_H','angle_deg','withdraw'],
             [[s.id,s.stage,s.arm,s.pad,s.column,s.leg,s.x,s.y-s.dy,s.seat,s.y,round(s.z,6),
               round(s.land,6),s.depth,round(s.height,6),s.angle,'+X' if s.hand>0 else '-X'] for s in SET])
    pos=[]
    origin=parts()
    for i in job()+list(m.items.values()):
        key=i.name
        stage=origin[key] if key in origin else next((s.stage for s in SET if key.startswith(s.id+'-')),'H1')
        pos.append([key,i.part.code,stage,'ARM'if key in origin else'REST',
                    *[float(x) for x in np.round(located(i)[:3,:].ravel(),10)]])
    writecsv(D/'Locate.csv',['instance','component','after','family']+
             [f'T{n}{j}'for n in range(3)for j in range(4)],pos)
    print('components',len(artis),'holes',len(holes),'weight g',sum(r[9]for r in bom),flush=True)


def rounding(x0,x1,y0,y1,r):
    if not r:
        return [(x0,y0,0.),(x1,y0,0.),(x1,y1,0.),(x0,y1,0.)]
    return [(x0+r,y0,0.),(x1-r,y0,QUARTER),(x1,y0+r,0.),(x1,y1-r,QUARTER),
            (x1-r,y1,0.),(x0+r,y1,QUARTER),(x0,y1-r,0.),(x0,y0+r,QUARTER)]


def tip_slices(s):
    if s.axis==2:
        return [('-A',-3.5,2.,0.,0.),('-B',2.,3.5,-1.4,0.),
                ('-C',3.5,4.,-1.4,21.),('-D',4.,7.5,3.4,21.)]
    return [('',-3.5,3.5,0.,0.)]


def plan():
    # Main profiles and drill projections. Layer names always refer to the
    # normal in the part drawing. The plane axes are positive in both views.
    p=component_map()
    exp=[]
    def make(code,suffix,plane,outside,bores=(),lo='',hi='',windows=(),info=''):
        spec=[]
        for h in bores:
            axis=0 if plane=='YZ'else 2
            assert abs(h.normal[axis])==1
            key=('TAP_M'+str(h.tap) if h.tap else 'CLEAR')+('_P'if h.normal[axis]>0 else'_N')+'XYZ'[axis]
            c=tuple(q for i,q in enumerate(h.p)if i!=axis)
            spec.append((key,c,h.diameter))
            if h.cb:
                spec.append(('CB_'+key.split('_')[-1],c,h.cb))
        exp.append((code+suffix,code,plane,outside,spec,lo,hi,windows,info))
    x,y,_=BASE
    voids=[rounding(a-x,b-x,c-y,d-y,r)for a,b,c,d,r in CUTS]
    make('J45-01','','XY',rounding(0.,SIZE[0],0.,SIZE[1],10),p['J45-01'].holes,0.,SIZE[2],voids)
    make('J45-02','','XY',rounding(-29.,29.,-16.,16.,3.),p['J45-02'].holes,0.,FOOT,
         info='中央两沉孔在 -Z 面')
    make('J45-03','','XY',rounding(-29.,43.,-16.,16.,3.),p['J45-03'].holes,0.,GAP)
    make('J45-04','','XY',12.,p['J45-04'].holes,0.,LIFT)
    for name,length in [('J45-11',150.),('J45-12',170.)]:
        row=p[name]
        make(name,'-B','XY',rounding(-11,11,-12,12,0),row.holes[:2],
             info='底面孔投影，坐标未镜像')
        make(name,'-F','YZ',rounding(-12.,12.,0.,length,0),row.holes[2:4],
             info='近耳 +X 的通孔和沉孔，远耳按同坐标攻 M3，叉槽见 STEP')
    for s in SET:
        for tag,a,b,r,z in tip_slices(s):
            co=[(u,w,0.)for u,w in contour(s,r,z)]
            make(s.pad,tag,'YZ',co,p[s.pad].holes if z==0 else [],a,b,
                 info='不分件，截面仅作同一块料的轮廓对照'if s.axis==2 else'槽底为高程零')
    return exp


def polyarea(points):
    v=np.asarray(points)
    u=np.roll(v,-1,axis=0)
    a=np.sum(v[:,0]*u[:,1]-v[:,1]*u[:,0])/2
    for (x,y,b),(X,Y,_) in zip(v,u):
        if b:
            r2=((X-x)**2+(Y-y)**2)/2
            assert abs(b-QUARTER)<1e-9
            a+=r2*(math.pi/4-.5)
    return a


def dxf():
    SECTIONS.mkdir(parents=True,exist_ok=True)
    rows=[]
    coord=[]
    art=component_map()
    raw=Counter()
    for key,code,plane,cont,spec,lo,hi,holes,info in plan():
        f=SECTIONS/(key+'.dxf')
        doc=ezdxf.new('R2010',units=4)
        doc.header['$MEASUREMENT']=1
        dom=doc.modelspace()
        for layer in sorted({'OUTER','WINDOW'}|{s[0]for s in spec}):
            color=7 if layer=='OUTER' else 1 if layer.startswith('TAP')else 4 if layer.startswith('CB')else 3
            doc.layers.add(layer,color=color)
        def outline(vertices,name):
            if isinstance(vertices,float):
                dom.add_circle((0.,0.),vertices,dxfattribs={'layer':name})
            else:
                dom.add_lwpolyline(vertices,format='xyb',close=True,dxfattribs={'layer':name})
                for j,(a,b,t)in enumerate(vertices):
                    coord.append([key,name,j+1,round(a,6),round(b,6),round(t,10)])
        outline(cont,'OUTER')
        for v in holes:
            outline(v,'WINDOW')
        for name,c,d in spec:
            dom.add_circle(c,d/2,dxfattribs={'layer':name})
        doc.saveas(f)
        check=ezdxf.readfile(f)
        assert check.units==4 and not check.audit().has_errors
        space=list(check.modelspace())
        assert len(space)==1+len(holes)+len(spec)
        areas=[]
        for ent,src in zip(space,[cont,*holes]):
            if isinstance(src,float):
                assert ent.dxftype()=='CIRCLE'and abs(ent.dxf.radius-src)<1e-6
                areas.append(math.pi*src**2)
            else:
                assert ent.closed
                pieces=list(ent.get_points('xyb'))
                assert np.max(abs(np.array(pieces)-src))<1.e-7
                areas.append(polyarea(pieces))
        for obj,(name,c,d) in zip(space[len(areas):],spec):
            assert obj.dxf.layer==name and np.max(abs(np.array(tuple(obj.dxf.center)[:2])-c))<1.e-6
            assert abs(d-2*obj.dxf.radius)<1.e-6
        area=areas[0]-sum(areas[1:])
        if lo!='':
            raw[code]+=area*(hi-lo)
        elif key.endswith('-F'):
            raw[code]=area*22-FORK*24*18
        rows.append([key+'.dxf',code,plane,lo,hi,len(holes),len(spec),round(area,5),info])
    for code,v in raw.items():
        p=art[code]
        drilled=v-sum(math.pi/4*(h.diameter**2*h.depth+(h.cb**2-h.diameter**2)*h.cb_depth)for h in p.holes)
        assert abs(v-props(p.raw)[0])<1.e-4 and abs(drilled-p.data[0])<1.e-4,(code,v,drilled,p.data[0])
    assert len(raw)==10
    writecsv(D/'Profiles.csv',['file','code','axes','from','to','windows','hole_circles','section_mm2','note'],rows)
    writecsv(D/'Vertices.csv',['key','layer','vertex','u','v','bulge'],coord)
    print('DXF checked',len(rows),len(coord),'volumes',len(raw),flush=True)


def solid():
    STEP.mkdir(parents=True,exist_ok=True)
    tasks=[(k,[(k,p.solid,p.color)])for k,p in component_map().items() if p.custom]
    table=[]
    stand=pieces(model().items.values())
    tasks+=[('J45-Stand',stand),('J45-F4',pieces(job())+stand)]
    for key,data in tasks:
        path=STEP/(key+'.step')
        row=export_step(data,path)
        table.append(row+[path.stat().st_size,sha(path)])
        print(row,flush=True)
    writecsv(D/'STEP.csv',['file','instances','solids','before_mm3','readback_mm3','check','bytes','sha256'],table)


if __name__=='__main__':
    inventory()
    dxf()
    solid()
