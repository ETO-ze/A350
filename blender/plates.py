"""Build editable, two-position assembly chapters. One Blender scene per plate.
1 = identification view, 2 = nominally fitted. Use the operation cards for order.
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P blender/plates.py -- proof
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core import *
from electronics import body_of,Body
from mathutils.bvhtree import BVHTree
import numpy as np
ASPECT=1.25
PUBLIC=ROOT/'assembly'/'Plates'
PROOF=WORK/'proofs'
def arrays(o):
    m=o.data
    p=np.empty(3*len(m.vertices),np.float32)
    m.vertices.foreach_get('co',p)
    T=np.asarray(o.matrix_world)
    return p.reshape(-1,3)@T[:3,:3].T+T[:3,3]
def mask(bodies,origin,R,frame,path):
    # The numbered arrows in the PDF land on visible geometry. No arbitrary
    # screen-space anchors. Test the actual front-most triangle at each pixel.
    vs=[];fs=[];tags=[];n=0
    for o,t in bodies:
        v=(arrays(o)-origin)@R
        v/=frame
        vs.append(v)
        m=o.data
        m.calc_loop_triangles()
        f=np.empty(3*len(m.loop_triangles),np.int32)
        m.loop_triangles.foreach_get('vertices',f)
        f=f.reshape(-1,3)
        fs.append(f+n)
        tags+=([t]*len(f))
        n+=len(v)
    mesh=BVHTree.FromPolygons(np.concatenate(vs).tolist(),np.concatenate(fs).tolist(),all_triangles=True)
    W=415;H=332;direction=Vector((0,0,-1))
    a=np.zeros((H,W),np.uint8)
    for j in range(H):
        for i in range(W):
            _,_,k,_=mesh.ray_cast(Vector(((i+.5)/W-.5,(H*.5-j-.5)/W,3.)),direction,7.)
            if k is not None:a[j,i]=tags[k]
    np.savez_compressed(path,mask=a)
    return set(range(1,max(tags)+1))-set(np.unique(a))

def markers(items,c,refs):
    def marker(o,id,x,y,z,size,bg=False):
        b=Body();d=size/6.
        if bg:b.block('Flag',x,y,z+.015,4*size/3,4*size/3,.03);z+=.03
        for iy,row in enumerate(refs[str(id)]):
            for ix,white in enumerate(row):
                if not white:b.block('Ink',x+(ix-2.5)*d,y+(2.5-iy)*d,z+.017,d,d,.034)
        piece('ID '+str(id),b,c,o,0.)
    for k,o in items.items():
        if k.startswith('Mark'):marker(o,k[4:],0,0,.2,24 if len(k)==5 else 12)
        if k=='P01':marker(o,11,-24.,0.,5.,12.,True)
        if k=='P03':marker(o,12,0.,15.,1.6,12.,True)

def boards(items,data,c):
    for b in ['S2','FIO']:
        if b not in items:continue
        container=coll('Mounted   /   '+b,c)
        for r in data['boards'][b]:
            shape,point,theta,upright,fillet=body_of(b,r)
            o=piece(b+' / '+r['Designator'],shape,container,items[b],fillet)
            o.location=V(point);o.rotation_euler=(0 if upright else pi,0,theta)
            o['MPN']=r['MPN']
def chapter(sc,page,d,meshes,refs,save_mask):
    bpy.context.window.scene=sc
    no=page['no']
    sc.name=no+'    '+page['title']
    sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.exposure=.55
    sc.frame_start=1;sc.frame_end=2
    sc['Instructions']='1  /  分离示意     2  /  合装名义位置。装入路径按工序表。'
    sc['Operations']='  '.join('OP-'+k for k in page['steps'])
    sc.timeline_markers.new('Exploded',frame=1);sc.timeline_markers.new('Fitted',frame=2)
    root=coll(no+'    '+page['title'],sc.collection)
    art=coll('Materials',root)
    objects={p['id']:p for p in d['items']}
    selected=[];nodes={}
    for j,g in enumerate(page['groups']):
        group=coll('%02d   /   '%(j+1)+(g['tag']or'Hardware'),root)
        for n in g['objects']:
            row=objects[n]
            o=place_part(row,d,meshes,group,None);nodes[n]=o
            loc=o.location.copy()
            o.location=loc+V(g['offset'])
            o.keyframe_insert('location',frame=1)
            o.location=loc
            o.keyframe_insert('location',frame=2)
            selected.append((o,j+1))
    markers(nodes,art,refs)
    if 'boards'in d:boards(nodes,d,art)
    sc.frame_set(1)
    bpy.context.view_layer.update()
    direction=Vector(page['direction']).normalized()
    R=np.asarray((-direction).to_track_quat('-Z','Y').to_matrix())
    v=np.vstack([arrays(o)for o,t in selected])@R
    end=v.max(axis=0);startp=v.min(axis=0)
    size=end-startp;centre=R@((end+startp)*.5)
    frame=max(size[0],size[1]*ASPECT)*1.116
    special=coll('Studio',root)
    ctr=centre/K
    cam=camera(no+'   |   Index',ctr+np.array(direction)*frame*2.4/K,ctr,special,orth=frame/K)
    sc.camera=cam
    cam.keyframe_insert('location',frame=1);cam.data.keyframe_insert('ortho_scale',frame=1)
    sc.frame_set(2);bpy.context.view_layer.update()
    fitted=np.vstack([arrays(o)for o,t in selected])@R
    lower=fitted.min(axis=0);upper=fitted.max(axis=0)
    w,h,_=upper-lower
    cam.location=Vector(R@((lower+upper)*.5))+direction*float(frame*2.4)
    cam.data.ortho_scale=max(w,h*ASPECT)*1.116
    cam.keyframe_insert('location',frame=2);cam.data.keyframe_insert('ortho_scale',frame=2)
    sc.frame_set(1);bpy.context.view_layer.update()
    softbox(special,ctr,frame*.88/K,1.02)
    sc.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.52
    if save_mask:
        missing=mask(selected,centre,R,frame,WORK/('mask'+no+'.npz'))
        print('Mask',no,len(selected),'hidden',[(k,page['groups'][k-1]['tag'])for k in missing if page['groups'][k-1]['tag']],flush=True)
    sc.frame_set(1)
    view(sc)
    return sc
def draw(sc,no,proof):
    bpy.context.window.scene=sc
    sc.frame_set(1)
    path=(PROOF if proof else PUBLIC)/(no+'.png')
    path.parent.mkdir(exist_ok=True,parents=True)
    use_device(sc)
    sc.cycles.samples=8 if proof else 60
    sc.render.resolution_x=600 if proof else 2000
    sc.render.resolution_y=480 if proof else 1600
    sc.render.filepath=str(path)
    print('Plate',no,path,flush=True)
    bpy.ops.render.render(write_still=True,scene=sc.name)
def main():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else []
    numbers={n.zfill(2)for n in args if n.isdigit()}
    if 'existing'in args:
        for sc in sorted(bpy.data.scenes,key=lambda a:a.name):
            if not numbers or sc.name[:2]in numbers:draw(sc,sc.name[:2],'proof'in args)
        return
    data=getdata('book');refs=getdata('arm')['markers']
    pages=[a for a in data['views']if not numbers or a['no']in numbers]
    template=start()
    scenes=[template]+[template.copy()for j in range(len(pages)-1)]
    models={k:loadmeshes(x)for k,x in data['model'].items()}
    for a,sc in zip(pages,scenes):
        chapter(sc,a,data['model'][a['kit']],models[a['kit']],refs,'skip_mask'not in args)
    if 'save'in args:
        if len(scenes)!=len(data['views']):raise ValueError('save the complete set')
        for sc in scenes:
            sc.use_fake_user=True
            sc.render.resolution_x=2000;sc.render.resolution_y=1600
            sc.render.filepath='//plates/'+sc.name[:2]+'-'
            sc.cycles.device='CPU'
        bpy.context.window.scene=scenes[0]
        write(scenes[0],'A350-Assembly.blend')
    if 'pack'not in args:
        for a,sc in zip(pages,scenes):draw(sc,a['no'],'proof'in args)
if __name__=='__main__':main()
