"""Test whether a level XY check can miss a PB1 frame resting on a WB1 lip.

Additional contact runs change the surrogate from a full underside to ring
rails and a 2.5 mm skirt. The free body's final six-DoF pose is returned to
the original PB1 and WB1 STEP solids, with the tray floor and sides queried
separately. This is a check of geometric plausibility, not friction or pressure.
"""
from .final_model import *
from .final_transfer import Setup,run
from .final_contacts import box as primitive
from .final_stock import read_step,volume
from .final_section import section
from .geometry import op,move,bbox,box
from a350.kinematics import rz,offset,transform
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from dataclasses import replace
from shapely.geometry import box as crop,Polygon

def rim(xml,w,s,r):
    # Match PB1 outer size R6 and 2.5 mm outer ring. Four long feet and
    # round corner pieces approximate the bearing face, omitting its interior
    # radii and holes. Side towers keep their plan envelope. Match the two
    # straight WB1 wall widths from the drawing (end radii omitted).
    body=w.find("./body[@name='C6']")
    for g in list(body.findall('geom')):
        if g.get('name').startswith(('PB1','rim','corner')):body.remove(g)
    for sign in (-1,1):
        for i,(x,y,a,b) in enumerate([(0.,51.25,49.5,2.75),(52.,0.,3.5,48.)]):
            primitive(body,'rail'+str(i)+str(sign),[x*sign,y*sign,-25.75],[a,b,1.25],8,20,r.floor_mu)
        primitive(body,'tower'+str(sign),[53.*sign,0.,-18.25],[2.5,13.,6.25],8,20,r.floor_mu)
        for j in (-1,1):
            ET.SubElement(body,'geom',name='corner'+str(sign)+str(j),type='cylinder',size='.006 .00125',
                 pos=vector([sign*.0495,j*.048,-.02575]),contype='8',conaffinity='20',friction=vector([r.floor_mu,.001,.0001]))
    for g in w.find("./body[@name='seat']").findall('geom'):
        name=g.get('name')
        if 'pocket'not in name:continue
        i=int(name.split('pocket')[1][0]);sign=-1 if '-'in name else 1
        pos=np.fromstring(g.get('pos'),sep=' ');size=np.fromstring(g.get('size'),sep=' ')
        thick=(.9,1.25)[i]*.001
        pos[i]+=sign*(thick-.0005);size[i]=thick
        size[1-i]=(.058,.0588)[i]
        g.set('pos',vector(pos));g.set('size',vector(size))

def load_parts():
    parts={q['part']:q for q in read(OUT/'Fabrication/Parts.csv')}
    solids={};src={}
    for k,size in [('PB1',[111.,108.,15.]),('WB1',[117.6,116.,16.])]:
        item=parts[k];p=ROOT/item['file'];src[item['file']]=filehash(p)
        check(src[item['file']]==item['sha256'],'part changed',p)
        a=read_step(p);bounds=bbox(a)
        check(peak(bounds[1]-bounds[0]-size)<1e-5 and abs(bounds[0,2])<1.e-5,'dimensions',k,bounds)
        solids[k]=a
    b=solids['WB1']
    solids['floor']=op(BRepAlgoAPI_Common,b,box(-70,70,-70,70,-1,13))
    solids['rim']=op(BRepAlgoAPI_Common,b,box(-70,70,-70,70,13,20))
    check(abs(volume(b)-volume(solids['rim'])-volume(solids['floor']))<1e-3,'partition')
    return solids,src

def distance(a,b):
    test=BRepExtrema_DistShapeShape(a,b)
    check(test.IsDone(),'STEP distance')
    p=test.PointOnShape2(1)
    return test.Value(),[num(p.X()),num(p.Y()),num(p.Z())]

def cutaway(a,b):
    domain=crop(46.,11.7,58.6,19.8)
    view={}
    for key,shape in [('PB1',a),('WB1',b)]:
        piece=section(move(shape,rz(-90)))&domain
        polys=[piece]if isinstance(piece,Polygon)else list(piece.geoms)
        check(len(polys)>0 and all(isinstance(p,Polygon)and not len(p.interiors)for p in polys),'view',key)
        view[key]=[[[round(float(x),6),round(float(y),6)]for x,y in p.exterior.coords]for p in polys]
    return view

def static(solids,T,draw=False):
    a=move(solids['PB1'],T);b=solids['WB1']
    raised=move(a,offset(z=.02))
    floor,p=distance(raised,solids['floor']);wall,q=distance(raised,solids['rim'])
    near=wall<.05 and floor<.05 and q[2]>15.95 and p[2]>12.95
    v=abs(volume(op(BRepAlgoAPI_Common,a,b))) if distance(a,b)[0]<1e-5 else 0.
    up=abs(volume(op(BRepAlgoAPI_Common,raised,b))) if min(floor,wall)<1e-5 else 0.
    row=dict(zmin_mm=num(bbox(a)[0,2]),common_mm3=num(v),lift_20um_common_mm3=num(up),
             floor_gap_raised_mm=num(floor),lip_gap_raised_mm=num(wall),
             floor_y_mm=p[1],floor_z_mm=p[2],wall_y_mm=q[1],wall_z_mm=q[2],
             floor_and_top=int(near))
    return row,cutaway(a,b) if draw else None

def scenarios():
    tests=[('T1','corner3',Setup(dx_mm=-.36,dy_mm=.36,yaw_deg=-.40)),
           ('T1','corner7',Setup(dx_mm=.36,dy_mm=.36,yaw_deg=-.40)),
           ('R350','low_mu',Setup(jaw_mu=.02))]
    for name,condition,r in tests:
        for code,opts,detail in [
            ('repeat',{},None),('refine_dt',dict(sub=80),None),('refine_arc',dict(facets=16),None),
            ('ring',{},rim),('ring_fine',dict(sub=80),rim),('ring_local',dict(reference='local'),rim)]:
            yield name,condition,code,replace(r,study=condition,**opts),detail
    for name in ('T1','R350'):
        yield name,'nominal','ring',Setup(),rim

def main():
    verify()
    solids,files=load_parts()
    initial,image=static(solids,offset(z=13.),True)
    check(initial['lip_gap_raised_mm']==1.50 and not initial['common_mm3'],'flat')
    rows=[];pictures={'nominal':image}
    matches={(k['path'],k['study']):k for k in read(OUT/'Grip/Transfer.csv')if k['load']==C6}
    for name,test,code,r,detail in scenarios():
        result={}
        def snapshot(s,d,m):
            dp=d.qpos[9:12]*1000.-s['drop']+[0.,0.,40.]
            R=Rotation.from_quat(np.roll(d.qpos[12:16],-1))
            result.update(T=transform(R.as_matrix(),dp)@offset(z=-27.),angles=R.as_euler('xyz',degrees=True))
        z,events,_=run(name,C6,r,detail=detail,export=snapshot)
        if code=='repeat':
            orig=matches[(name,test)]
            for k in ('drop_x_mm','drop_y_mm','drop_z_mm','drop_tilt_deg','planar_margin_mm'):
                check(abs(float(orig[k])-z[k])<1e-7,'contact replay',name,k)
        sample_image=(test=='corner3'and code in ('repeat','ring','ring_local'))
        proof,pic=static(solids,result['T'],sample_image)
        result_row=dict(path=name,condition=test,variant=code,dt_ms=z['step_ms'],facets=r.facets,reference=r.reference,
                   contact_floor100=z['floor_last100_fraction'],contact_rim100=z['rim_last100_fraction'],
                   **{k:z[k] for k in ('drop_x_mm','drop_y_mm','drop_z_mm','drop_yaw_deg','drop_tilt_deg','planar_margin_mm')},
                   roll_deg=num(result['angles'][0]),pitch_deg=num(result['angles'][1]),**proof)
        rows.append(result_row)
        if pic is not None:pictures[code]=pic
        print(name,test,code,proof['floor_and_top'],z['drop_z_mm'],proof['lip_gap_raised_mm'],proof['lift_20um_common_mm3'],flush=True)
    table('Grip/Landing.csv',rows)
    data('Grip/Landing.json',dict(cases=len(rows),level_control=initial,view_yz_mm=[46.,11.7,58.6,19.8],
            diagrams=pictures,sources={**files,'verification/Final/Grip/Transfer.csv':filehash(OUT/'Grip/Transfer.csv')},
            method='Apply six-axis final carrier pose to PB1 STEP above WB1 STEP. Split WB1 exactly at z=13. Compare minimum distances after raising PB1 by 0.020 mm to avoid numerical contact softness. floor_and_top means distances below 0.050 mm to both pieces, nearest floor point near z=13 and rim point near z=16. These are diagnostic distances only. Display section at x=0 uses original simulated pose.',
            limitations='Discrete simulation only. Approximate equivalent friction and support. Ring surrogate uses rails, rounded R6 corners and 2.5 mm rim height, tower envelopes, and exact inner wall positions. No seat corner radii, internal cutout radii, tag recess or screw holes in dynamics. CAD check includes actual features of PB1 and WB1 in the final pose, not the entire assembly or during motion. No edge-pressure or fatigue validation.'))

if __name__=='__main__':main()
