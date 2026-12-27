"""Box cable centre lines. 3-D routing allowance, not a conductor ampacity model.
Coordinates in mm. Each polyline is tangent-fillet interpolated in its local turning plane.
"""
from .console import *
from math import pi
from scipy.spatial import cKDTree
from itertools import combinations
from .export import triangles
def bent(nodes,target,step=.55,segments=None):
    pts=np.array(nodes,float)
    d=np.linalg.norm(np.diff(pts,axis=0),axis=1)
    assert min(d)>0.
    ans=[];rads=[]
    uv=np.diff(pts,axis=0)/d[:,None]
    f=np.tan(.5*np.arccos(np.clip((uv[:-1]*uv[1:]).sum(axis=1),-1.,1.)))
    cuts=target*f
    # Allocate tangent points proportionally between both adjoining fillets.
    for n,s in enumerate(d):
        ix=slice(max(n-1,0),n+1)
        if cuts[ix].sum()>.974*s:cuts[ix]*=.974*s/cuts[ix].sum()
    def line(p):
        if not ans:ans.append(p);return
        a=ans[-1];s=np.linalg.norm(p-a)
        if s<1e-5:return
        if segments is not None:segments.append((a,p))
        ans.extend(np.linspace(a,p,max(2,int(np.ceil(s/step))+1))[1:])
    line(pts[0])
    for j,(a,b,c)in enumerate(zip(pts,pts[1:],pts[2:])):
        u=(b-a)/d[j];v=(c-b)/d[j+1]
        angle=math.acos(float(np.clip(u@v,-1.,1.)))
        if angle<.001:
            line(b);continue
        fac=math.tan(angle/2)
        t=cuts[j];r=t/fac
        if r<=0:raise ValueError((nodes,j))
        rads.append(r)
        z=np.cross(u,v);z/=np.linalg.norm(z)
        e=np.cross(z,u);mid=b-u*t
        line(mid)
        if segments is not None:
            point=lambda t:mid+r*(math.sin(t)*u+(1-math.cos(t))*e)
            segments.append((mid,point(angle/2),point(angle)))
        for theta in np.linspace(0,angle,max(4,math.ceil(angle*r/step)+1))[1:]:
            ans.append(mid+r*(math.sin(theta)*u+(1-math.cos(theta))*e))
    line(pts[-1])
    return np.array(ans),min(rads or [999.])
def spec(spines=None):
    rows={}
    def add(key,a,b,r,col,nodes,bend=9.):
        p,rad=bent(nodes,bend,segments=spines.setdefault(key,[]) if spines is not None else None)
        rows[key]=dict(source=a,dest=b,r=r,color=col,p=p,minR=rad,
            length=np.linalg.norm(np.diff(p,axis=0),axis=1).sum())
    add('H01','S2.J9','FIO.J9',1.92,'Ash',[(-86.15,22.9,23.5),(-86.15,22.9,38.75),
        (22.65,5.,38.75),(22.65,5.,26.3)],11.)
    add('H02','S2.J21','FIO.J10',1.55,'Ruby',[(-73.07,-46.7,26.3),(-73.07,-46.7,36.),
        (-60.,-12.,36.),(13.,-12.,36.),(36.70,-5.65,36.),(36.70,-5.65,26.3)],8.)
    add('H03','S2.J22','FIO.J11',1.55,'Ash',[(-64.66,-46.7,26.3),(-64.66,-46.7,35.25),
        (-42.,-23.,35.25),(41.,-23.,35.25),(73.5,-5.65,35.25),(73.5,-5.65,26.3)],8.)
    for ix,(a,xc,yg) in enumerate([('S2.J1',-101.575,-48.6),('S2.J20',-81.245,-48.6),('FIO.J16',100.5,-48.88)]):
        add('P0'+str(ix+1),a,('S2-front-1','S2-front-2','FIO-front-3')[ix],2.18,'Crimson',[(xc,yg,19.1),(xc,-93,19.1)])
    add('C01','S2.J14','S2-back-1',2.1,'Ink',[(-95.225,48.85,19.),(-95.225,54.,19.),(-98.85,64.5,21.15),(-98.85,93,21.15)],13.)
    add('C02','S2.J16','S2-back-2',2.1,'Ink',[(-83.225,48.85,19.),(-83.225,54.2,19.),(-77.2,66.5,20.75),(-77.2,93,20.75)],13.)
    add('P04','S2.J7','S2-back-1',1.25,'Ash',[(-104.32,44.8,23.5),(-104.32,44.8,30.75),
        (-104.32,54.6,30.75),(-103.6,62.5,21.15),(-103.6,93.,21.15)],7.5)
    add('S01','S2.J25','S2-front-3',1.52,'Ink',[(-110.75,-3.69,26.3),(-110.75,-3.69,42.),
        (-102.,-25.,42.),(-89.,-32.,42.),(-40.,-32.,42.),(-40.,-49.,42.),(-40.,-63.45,21.),(-40.,-93.,21.)],10.)
    add('S02','S2.J26','S2-back-3',1.52,'Ink',[(-110.75,8.35,26.3),(-110.75,8.35,38.5),
        (-105.,34.,38.5),(-39.,34.,38.5),(-39.,47.,38.5),(-39.,65.,21.),(-39.,93.,21.)],9.)
    for i,x in enumerate([26.25,44.65,63.05,81.45]):
        k=i//2;lane=35.+37*k+(-2.5 if i%2==0 else 2.5)
        add('Y0'+str(i+1),'FIO.J'+str(12+i),f'FIO-front-{1+k}',1.36,'Ink',
           [(x,-46.11,26.5),(x,-46.11,35.3),(lane,-55.,35.3),(lane,-65.,21.),(lane,-93.,21.)],7.)
    for i in range(8):
        x=26.9+10.6*i;lane=[23.9,28,32.1,61.6,66.4,95.9,100,104.1][i];k=[1,1,1,2,2,3,3,3][i]
        add('I0'+str(i+1),'FIO.J'+str(i+1),f'FIO-back-{k}',1.48,'Ink',
            [(x,43.2,28.2),(x,43.2,38.1),(lane,54.,38.1),(lane,65.5,22.0),(lane,93.,22.)],8.)
    return rows
def prescreen(rows,show=True):
    total=[]
    for k,v in rows.items():
        p=v['p'];r=v['r'];mins=[]
        for label in LOCATION:
            tr=np.linalg.inv(board_transform(label));q=p@tr[:3,:3].T+tr[:3,3]
            for part in readboard(label):
                key=label+'.'+part['Reference']
                if key in (v['source'],v['dest']):continue
                x,y,w,h,z0,z1=[float(part[n])for n in ['Body_center_X_mm','Body_center_Y_mm','Width_X_mm','Depth_Y_mm','Z_min_mm','Z_max_mm']]
                gap=np.maximum(np.abs(q-[x,y,(z0+z1)/2])-[w/2,h/2,(z1-z0)/2],0.)
                g=np.linalg.norm(gap,axis=1).min()-r
                mins.append((round(g,3),key))
        v['partGap'],v['part']=min(mins)
        v['wireGap']=999.;v['other']='-'
        if show and (v['partGap']<.20 or v['minR']<4.75):print(k,min(mins),round(v['minR'],2))
    for a,b in combinations(rows,2):
        v,w=rows[a],rows[b]
        g=cKDTree(v['p']).query(w['p'])[0].min()-v['r']-w['r']
        if g<v['wireGap']:v['wireGap']=g;v['other']=b
        if g<w['wireGap']:w['wireGap']=g;w['other']=a
        if show and g<.4:print('cables',a,b,round(g,3))
def shellspace(A,rows):
    # Sampled centre lines against the generated triangles. The BVH contains
    # no PCBA shapes beyond the bare FR4 outline, checked separately using actual bounds.
    import fcl
    bvh={}
    for k,i in A.items.items():
        vs,fs=triangles(i.part.solid,.04,.2)
        pts=(vs.astype(float)@i.T[:3,:3].T+i.T[:3,3])
        shape=fcl.BVHModel()
        shape.beginModel(len(fs),len(pts));shape.addSubModel(pts,fs);shape.endModel()
        bvh[k]=(fcl.CollisionObject(shape),pts.min(axis=0),pts.max(axis=0))
    for k,v in rows.items():
        r=v['r'];p=v['p']
        # Sampled centre points check. Half a step is subtracted by the clearance check.
        lo,hi=p.min(axis=0),p.max(axis=0)
        test=fcl.CollisionObject(fcl.Sphere(.02))
        low=25.;part='-'
        for key,(o,b,u) in bvh.items():
            if np.any(lo>u+r+low) or np.any(hi<b-r-low):continue
            g=np.maximum(np.maximum(p-u,b-p),0)
            ix=np.argsort(np.linalg.norm(g,axis=1))
            for j in ix:
                if np.linalg.norm(g[j])>low+r+.02:break
                test.setTranslation(p[j])
                val=fcl.distance(test,o,fcl.DistanceRequest(),fcl.DistanceResult())+.02-r
                if val<low:low=val;part=key
        v['shellGap']=round(low,4);v['nearest']=part
        if low<.31:print('chassis',k,part,round(low,3),flush=True)
def main():
    records=spec();prescreen(records)
    print('Internal centre line lengths',[round(records[k]['length'],2)for k in ['H01','H02','H03']],flush=True)
    if 'quick'in sys.argv:return
    A=setup()
    shellspace(A,records)
    target=ROOT/'build'/'blender'
    target.mkdir(parents=True,exist_ok=True)
    # Model coordinates are input to the renderer, sampled at sub-mm spacing.
    (target/'loom.json').write_text(json.dumps({k:dict(v,p=v['p'].round(4).tolist())for k,v in records.items()}),encoding='utf8')
    lines=[];routes=[]
    for k,v in records.items():
        lines.append([k,v['source'],v['dest'],round(2*v['r'],2),round(v['length'],2),round(v['minR'],3),
            v['part'],v['partGap'],v['other'],round(v['wireGap'],3),v['nearest'],v['shellGap']])
        routes.extend([[k,j,*np.round(q,4)]for j,q in enumerate(v['p'])])
    writecsv(OUT/'CableBounds.csv','id from to bundle_d_mm path_mm smallest_bend_mm near_part part_gap_mm near_wire wire_gap_mm near_chassis chassis_gap_mm'.split(),lines)
    writecsv(OUT/'HarnessPaths.csv','id sample X_mm Y_mm Z_mm'.split(),routes)
    for v in records.values():
        assert v['partGap']>.28 and v['wireGap']>.55 and v['shellGap']>.28,(v['source'],v['dest'])
if __name__=='__main__':main()
