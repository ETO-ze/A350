"""Read native GB assembly, datum tags and all frames back without auto-execution."""
import hashlib,sys,json,math
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from beam_scene import VIEWS,PROBES,SCENES,TIMES,getdata,ROOT

def main():
    data=getdata('beam')
    f=ROOT/'blender'/'A350-Beam.blend'
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    assert (sc.frame_start,sc.frame_end,sc.render.fps)==(1,850,25)
    assert (sc.render.resolution_x,sc.render.resolution_y)==(1600,1200)
    parts=[a for a in sc.objects if a.get('part')]
    assert len(parts)==109
    points={};check={};stats={};verts=0;boxes=0.
    for a in parts:
        k=a['part'];base=data['parts'][k]
        assert len(a.data.vertices)==len(base['v'])and len(a.data.polygons)==len(base['f'])
        if k not in points:
            xyz=np.empty((len(a.data.vertices),3),np.float32)
            a.data.vertices.foreach_get('co',xyz.reshape(-1))
            points[k]=xyz.astype(float)
            err=abs(np.array(base['v'])*.00001-points[k]*100.).max()
            assert err<.00002,(k,err)
            bounds=np.vstack([points[k].min(axis=0),points[k].max(axis=0)])*100.
            boxes=max(boxes,float(abs(bounds-base['box']).max()))
            verts+=len(xyz)
    assert boxes<.015,boxes
    assert not any(i.library for i in bpy.data.objects)
    assert not bpy.data.texts
    stations=[];worst=0.;spin=set();pit=[];caught=[]
    for t in range(1,851):
        sc.frame_set(t)
        camera=sc.camera
        name=max((k for k,v in VIEWS.items()if v[0]<=t),key=lambda k:VIEWS[k][0])
        assert camera.name.endswith(name)
        m=np.asarray(camera.matrix_world.inverted())
        dim=36./camera.data.lens*np.array([1.,.75])
        nearest=1.
        active=[a for a in parts if not a.hide_render]
        n=next(q for i,j,q in SCENES if i<=t<=j)
        expected={'Empty':{'Bridge'},'Four':{'Bridge','Wide'},'Complete':{'Bridge','Wide'},
                  'Small':{'Bridge','Small'},'Loading':{'Fitting'}}[n]
        assert {a['setup']for a in active}==expected,t
        assert all(a.hide_render==a.hide_viewport for a in parts)
        assert all(o.hide_render==o.parent.hide_render for o in sc.objects if o.parent and o.parent.get('part'))
        fixed=t in (1,101,166,194,223,258,306,340,376,434,464,553,642,731,788)
        if fixed:stations.append([t,len(active)])
        for a in active:
            k=a['part'];key=a['ref']
            w=np.array(a.matrix_world)
            w[:3,3]*=100.
            q=data['groups'][a['setup']][key]
            if fixed:
                c=np.array(q['T'])
                if a['setup']=='Wide':
                    u={553:math.pi,642:math.pi*1.5,731:math.pi*.5}.get(t,0.)
                    M=np.eye(4)
                    M[:2,:2]=[[math.cos(u),-math.sin(u)],[math.sin(u),math.cos(u)]]
                    c=M@c
                difference=max(abs(w[:3,3]-c[:3,3]).max(),abs(w[:3,:3]-c[:3,:3]).max()*150.)
                worst=max(worst,float(difference))
                assert difference<=.0002,(t,a.name,difference)
            if a['setup']=='Wide'and a['part']=='GB2'and 452<=t:
                angle=math.degrees(math.atan2(w[1,0],w[0,0]))
                in_turn=any(s-47<t<s-23 for s,_,_ in TIMES[1:])
                if not in_turn:assert abs(angle/90.-round(angle/90.))<1.e-5
                if in_turn:
                    extra=w[2,3]-8.
                    assert extra>=5.999 and not any(v['group']=='carrier' for v in active)
                    spin.add(t)
                    caught.append(extra-2.6)
            if k=='GB8':
                dt=t-(310 if a['ref'].endswith('1')else 345)
                if 0<=dt<=15:
                    turns=a.rotation_euler.z/2./math.pi
                    diff=abs(w[2,3]-19.-turns*.50)
                    pit.append(diff)
                    assert diff<.00001 and abs(turns-dt*6.6/15)<.00001
                assert not any(v['part']=='PB2L'for v in active)
            # For the perpendicular metrology views the scale is intentionally cropped.
            if k in ('PAN','PLATE','STEM')and name in ('Small','Weigh'):continue
            c=m@np.asarray(a.matrix_world)
            P=points[k]@c[:3,:3].T+c[:3,3]
            assert P[:,2].max() < -camera.data.clip_start and P[:,2].min()>-camera.data.clip_end
            edge=.5-abs(P[:,:2]/P[:,2:]/dim).max()
            nearest=min(nearest,float(edge))
        s=stats.setdefault(name,dict(count=0,border=1.,frame=t))
        s['count']+=1
        if s['border']>nearest:s.update(border=round(float(nearest),6),frame=t)
        check[t]=len(active)
    print('minimum borders',stats,flush=True)
    assert min(s['border']for s in stats.values())>.011
    assert len(pit)==32 and len(spin)==69,(len(pit),len(spin))
    assert [p[1]for p in stations]==[49,13,10,12,14,16,25,26,27,37,49,49,49,49,34],stations
    out=dict(scene=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),frames=850,
        rate=25,meshes=len(parts),unique=len(points),vertex_count=verts,step=data['checks'],
        placed_states=stations,max_indexed_error_mm=worst,max_mesh_bbox_error_mm=boxes,
        cameras=stats,photos=PROBES,turn_frames=len(spin),pilot_min_turn_mm=round(min(caught),6),
        pitch_samples=len(pit),max_pitch_residual_mm=float(max(pit)),
        scope='Dry assembly. Threads schematic. Reference scale outline cropped on measurement photos. Motion checked at frame instants. No physical contact test, fastener torque, weighing or optical calibration.')
    (ROOT/'mechanical'/'Beam'/'Blender.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print('frames',len(check),stations,flush=True)
if __name__=='__main__':main()
