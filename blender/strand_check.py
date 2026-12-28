"""Check a fresh reload of the issued, self-contained strand scene."""
from pathlib import Path
import sys,hashlib,tempfile,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from strand_scene import *

def check():
    path=OUT/'A350-Strands.blend'
    with tempfile.TemporaryDirectory(prefix='A350-loom-')as tmp:
        target=Path(tmp)/path.name
        shutil.copyfile(path,target)
        bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        sc.frame_set(1)
        assert sc.frame_end==1 and sc.frame_start==1 and not bpy.data.libraries
        assert not any(bpy.utils.blend_paths(absolute=False,packed=False))
        assert not any(o.library or o.animation_data for o in sc.objects)
        assert abs(sc.unit_settings.scale_length-.1)<1.e-6
        assert sc.camera.name.endswith('StrandArm')
        assert len(bpy.data.cameras)==6
        def get(token,n):
            rows=[o for o in sc.objects if token in o]
            keyed={o[token]:o for o in rows}
            assert len(keyed)==len(rows)==n,(token,len(keyed),len(rows),n)
            return keyed
        rigid=get('ref',512)
        table_cores=get('at_table',22);wrist=get('at_coupler',10)
        cores=get('core',22);ends=get('tool_wire',3)
        placements=table(Q/'Placement.csv')
        assert rigid['M01']['part']=='M01-AXIS-ONLY'
        assert len(placements)==len(rigid)
        drift=0.;rot=0.
        for k,f,_,_,_,*m in placements:
            o=rigid[k]
            assert o['part']==f and not o.parent and o['at_lift_mm']==32.
            T=np.array(m,float).reshape(3,4)
            b=np.array(o.matrix_basis)[:3]
            drift=max(drift,np.linalg.norm(b[:,3]/K-T[:,3]))
            rot=max(rot,abs(b[:,:3]-T[:,:3]).max())
        assert drift<.0001 and rot<1.e-6,(drift,rot)
        def spline(o,r,style):
            assert o.type=='CURVE'and not o.parent and len(o.data.splines)==1
            assert abs(np.array(o.matrix_basis)-np.eye(4)).max()<1.e-9
            assert abs(o.data.bevel_depth/K-r)<.000001
            a=o.data.splines[0]
            assert a.type==style and not a.use_cyclic_u and o.data.use_fill_caps
            return a
        def grab(points,attr,n):
            raw=np.empty(n*len(points),np.float32)
            points.foreach_get(attr,raw)
            return raw.reshape(-1,n)[:,:3].astype(float)/K
        dev=[];anchor={};pts=0
        def compare(value,ref):
            assert value.shape==ref.shape
            err=np.max(np.linalg.norm(value-ref,axis=1))
            dev.append(err)
            assert err<.00008,err
        cuts={v[0]:v for v in table(W/'StrandList.csv')}
        for k,t in nodes().items():
            o=cores[k];v=cuts[k]
            assert o['cut']==v[1] and o['zones']==v[2] and o['OD_mm']==float(v[3])
            points=spline(o,float(v[3])*.5,'BEZIER').bezier_points
            assert all(p.handle_left_type==p.handle_right_type=='FREE'for p in points)
            for attr,ref in zip(('co','handle_left','handle_right'),controls(t)):
                arr=grab(points,attr,3)
                compare(arr,ref)
                if attr=='co':anchor[k]=arr
            pts+=len(t)
        assert pts==7616
        d=merge('C6')
        T=json.loads((Q/'Datum.json').read_bytes())['frame_T']
        ext={}
        for token,seq,key in [('P0',table_cores,None),('P6',wrist,'6'),('T1',ends,'T1')]:
            for k,o in seq.items():
                if key:
                    v=d['wires'][k];assert v['x']==key
                    M=np.array(T[key])
                    ref=np.array(v['pt'][0])@M[:3,:3].T+M[:3,3]
                    r=v['r']
                else:
                    v=d['breakout'][k];ref=np.array(v['v']);r=v['d']/2.
                a=grab(spline(o,r,'POLY').points,'co',4)
                compare(a,ref);ext[token,k]=a
        links={}
        def join(i,j,a,b):
            links[i+' / '+j]=round(float(np.linalg.norm(a-b)),8)
        for k in table_cores:
            if k in ('AX-01','AX-02'):continue
            cut={'C01':'C01-B','C02':'C02-A'}.get(k,k)
            join('P0 '+k,cut,ext['P0',k][-1],anchor[cut][0])
        for a,b in [('C01-B','C01-C'),('C02-A','C02-B')]:
            join(a,b,anchor[a][-1],anchor[b][0])
        for k in ('AH3','AH4','AH5','AHLOCK','AHUNLOCK','EM','SL7','SL8'):
            join(k,'P6 '+k,anchor[k][-1],ext['P6',k][0])
        assert len(links)==30 and max(links.values())<.0003,links
        from bpy_extras.object_utils import world_to_camera_view
        from mathutils import Vector
        views={}
        planes={r[0]:r[5:8] for r in table(W/'StrandMarks.csv')}
        planes.update({'T'+str(i):r[6:9] for i,r in enumerate(table(W/'StrandTight.csv'),1)})
        for name,_,_,_,aspect in SHOTS:
            cam,=[o for o in sc.objects if o.type=='CAMERA'and o.name.endswith(name)]
            sc.render.resolution_x=2160;sc.render.resolution_y=round(2160/aspect/2)*2
            views[name]={}
            for label,p in planes.items():
                x,y,z=world_to_camera_view(sc,cam,Vector(K*np.asarray(p,float)))
                if z>0. and 0.<x<1. and 0.<y<1.:views[name][label]=[round(x,6),round(1.-y,6)]
        data=dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            mm_per_BU=100,cameras=len(bpy.data.cameras),active=sc.camera.name,
            hardware=len(rigid),max_pose_mm=round(float(drift),10),
            max_matrix_element=round(float(rot),10),P0=len(table_cores),axial=len(cores),
            P6=len(wrist),T1=len(ends),nodes=pts,handles=2*pts,
            max_control_error_mm=round(float(max(dev)),9),links_mm=links,projected_marks=views,
            scope='Static T1 lift +32 mm. No drive branches, splice hardware or production tool changer.')
        (OUT/'A350-Strands-Checks.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
        print(pts,max(dev),max(links.values()),'PASS')

if __name__=='__main__':check()
