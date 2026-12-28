"""Create two-state workshop views from the actual Drive C6 solids.
Frame 1 identifies components. Frame 2 gives their assembled coordinates.
Scenes 35 to 37 are the straight-end trials, with green probe solids.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core import *
import stage_data as data
import numpy as np

def shape(k,geo,paint):
    line=paint.startswith('#')
    mat=material('Line '+paint,paint[1:],.06,.45)if line else material(paint)
    v,f=geo[k]
    centers=(v.min(axis=0)+v.max(axis=0))*.5
    # BRep surfaces provide triangles per face. Weld only coincident points
    # for display, retain hard edges and never apply a manufacturing bevel.
    points,idx=np.unique(v,axis=0,return_inverse=True)
    triangles=idx.reshape(-1)[f]
    use=(triangles[:,0]!=triangles[:,1])&(triangles[:,0]!=triangles[:,2])&(triangles[:,1]!=triangles[:,2])
    triangles=triangles[use]
    body=mesh(k,((points-centers)*K).tolist(),triangles.tolist(),[mat])
    body['STEP']=k
    return body,centers

def set_pose(sc,cam,frame,fields):
    P,span,center=fields
    cam.location=V(center+P[2]*span*2.5)
    cam.data.ortho_scale=span*K
    for owner,prop in ((cam,'location'),(cam.data,'ortho_scale')):
        owner.keyframe_insert(prop,frame=frame)

def compose(sc,record,doc,geo,models):
    no=record['no']
    bpy.context.window.scene=sc
    sc.name='%02d    /    %s'%(no,record['title'])
    sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.exposure=.61
    sc.render.resolution_x=2000;sc.render.resolution_y=1600
    sc.render.filepath='//stages/%02d-'%no
    sc.render.use_persistent_data=False
    sc.frame_start=1;sc.frame_end=2
    sc['source_sha256']=doc['step'];sc['station']=no
    sc['use']='1 识别位置，2 STEP 装配位置。两帧间不表示装入轨迹。'if not 35<=no<=37 else '断能临时直段，绿色探针只表示工具留空。'
    sc.timeline_markers.new('01   /   View',frame=1)
    sc.timeline_markers.new('02   /   STEP',frame=2)
    root=coll(sc.name,sc.collection)
    for j,g in enumerate(record['groups']):
        lane=coll(f'{no:02}    {j+1:02}    /    '+(g['tag']or'Parts'),root)
        for k in g['bodies']:
            if k not in models:models[k]=shape(k,geo,doc['colors'][k])
            model,center=models[k]
            instance=obj(f'{no:02}  |  '+k,model,lane)
            instance['STEP']=k
            if k in doc['work']:
                w,page,bag=doc['work'][k]
                instance['Work']=w;instance['Card']=page
                if bag:instance['Bag']=bag
            else:instance['trial']='temporary segment or checking cylinder'
            shifted=any(g['xyz'])
            if shifted:
                instance.location=V(np.array(g['xyz'])+center)
                instance.keyframe_insert('location',frame=1)
            instance.location=V(center)
            if shifted:instance.keyframe_insert('location',frame=2)
    first=data.field(record,geo,False);second=data.field(record,geo,True)
    P,span,ctr=first
    lights=coll(f'{no:02}    Light',root)
    cam=camera(f'{no:02}   /   Assembly',ctr+P[2]*span*2.5,ctr,lights,orth=span)
    sc.camera=cam
    set_pose(sc,cam,1,first);set_pose(sc,cam,2,second)
    softbox(lights,ctr,span*.92,1.07)
    sc.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.62
    sc.frame_set(1);view(sc)
    return sc

def shots(scenes,args):
    proof='proof'in args
    folder=data.DIR/('small'if proof else 'plates')
    folder.mkdir(exist_ok=True,parents=True)
    for sc in scenes:
        idx=sc['station']
        f=folder/f'{idx:02}.png'
        if 'missing'in args and f.is_file():continue
        bpy.context.window.scene=sc
        sc.frame_set(1);use_device(sc)
        sc.cycles.samples=6 if proof else 48
        sc.render.resolution_percentage=35 if proof else 100
        sc.render.filepath=str(f)
        print('STAGE',idx,f,flush=True)
        bpy.ops.render.render(write_still=True,scene=sc.name)

def main():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    subset=set(int(v)for v in args if v.isdigit())
    if 'existing'in args:
        scenes=sorted([sc for sc in bpy.data.scenes if not subset or sc['station']in subset],key=lambda s:s['station'])
    else:
        doc,geo=data.get()
        records=[r for r in doc['views']if not subset or r['no']in subset]
        template=start();scenes=[template]+[template.copy()for _ in records[1:]]
        models={}
        for sc,v in zip(scenes,records):
            compose(sc,v,doc,geo,models)
            sc.use_fake_user=True
            print('STAGE DATA',sc.name,len(models),flush=True)
        if 'save'in args:
            assert len(records)==len(doc['views'])==47 and len(models)==len(doc['colors'])
            bpy.context.window.scene=scenes[33]
            write(scenes[33],'A350-Stages.blend')
    if 'pack'not in args:shots(scenes,args)

if __name__=='__main__':main()
