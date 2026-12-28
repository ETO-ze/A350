"""Native MT4 assembly. All solids come from the released STEP. Faces carry packed Gerber maps."""
from pathlib import Path
import sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
LIFT={'Base':11.,'Plate':30.,'J1':47.,'J2':47.,'J3':47.,'Clamp':42.,'Screws':61.,'Nuts':-2.2}
VIEWS=[
 ('Bench',1,(104,-91,115),(36,20,8.7),56,(1536,1080)),
 ('Contacts',36,(19.,-9.,86.),(17.,23.35,16.),73,(1260,1080)),
 ('Order',61,(156.,-141.,145.),(36.,19.,39.),56,(1400,1440)),
 ('Face',96,(36.,20.,173.),(36.,20.001,9.),57,(1440,1152))]
def make():
    sc=start()
    data=getdata('mt4')
    model=ROOT/'hardware/MT4/Mechanical/MT4-AB.step'
    assert data['source']==hashlib.sha256(model.read_bytes()).hexdigest()
    for k,col,m,r in [('GraphiteR','303541',.03,.45),('Contact','E8B24D',.82,.27),('Cap','333B48',.66,.29),
                      ('Tail','C1C3CD',.76,.28),('Token','DAA04C',.48,.28),('J1Shell','171922',.03,.40),
                      ('J2Shell','FFAF15',.04,.31),('J3Shell','F5F0E3',.02,.4),('BoardSide','BE945B',.04,.47)]:
        material(k,col,m,r)
    C=coll('01  /  MT4     ·     bench');g={}
    for k,lift in LIFT.items():
        p=pivot(k+'  /  travel',C)
        g[k]=p
        for f,z in [(1,0.),(36,0.),(43,0.),(61,lift),(77,lift),(92,0.),(120,0.)]:
            p.location.z=z*K;p.keyframe_insert('location',frame=f)
    for k,(group,style,v,t)in data['objects'].items():
        if style=='PCB':
            m=mesh('MT4 | CAM faces',[V(x)for x in v],t,['BoardSide',tex_material('MT4','Top'),tex_material('MT4','Bottom')])
            uv=m.uv_layers.new(name='MT4 | lower left')
            for p in m.polygons:p.material_index=1 if p.normal.z>.99 else (2 if p.normal.z<-.99 else 0)
            for i,u in enumerate(m.loops):
                x,y=m.vertices[u.vertex_index].co.xy
                uv.data[i].uv=(x/(72*K),y/(48*K))
            o=obj(k,m,C,g[group])
        else:
            b={'GraphiteR':.18,'J1Shell':.095,'J2Shell':.085,'J3Shell':.044,'Tail':.025,'Contact':.016,'Token':.05}.get(style,.069)
            shell=style.endswith('Shell')
            o=solid(k,v,t,style,C,g[group],0 if shell else b,smooth=not shell)
        o['STEP']=model.name;o['source_name']=k
    text('Writing space','MT4   /   A + B',(36.,-6.08,5.455),3.30,'Ink',C,g['Base'])
    gallery=coll('02  /  Studio')
    material('SweepMt','D7D9DC',.0,.69)
    stage(sc,gallery,-.001,2000,'SweepMt')
    softbox(gallery,(36,20,9),114,.88)
    cameras=[]
    for name,f,at,ctr,lens,dims in VIEWS:
        cam=camera(name,at,ctr,gallery,lens)
        marker=sc.timeline_markers.new('MT4    /    '+name,frame=f);marker.camera=cam
        cameras.append(cam)
    sc.frame_start=1;sc.frame_end=120;sc.frame_set(1);sc.camera=cameras[0]
    sc['source_sha256']=data['source']
    sc['note']='Illustrative 28-body studio assembly. Fit either bank on an assigned card. Check mating and polarity without power.'
    sc.render.resolution_x=1536;sc.render.resolution_y=1080;sc.render.threads_mode='FIXED';sc.render.threads=4
    sc.render.filepath='//../build/blender/MT4/'
    cameras[2].data.lens=44.0
    write(sc,'A350-MT4.blend')
    cameras[2].data.lens=VIEWS[2][4]
    if '--' in sys.argv:
        for i,(name,f,_,__,___,dims)in enumerate(VIEWS):
            if name not in sys.argv[sys.argv.index('--')+1:]:continue
            sc.frame_set(f);sc.camera=cameras[i]
            sc.cycles.device='CPU';sc.cycles.samples=32
            sc.render.resolution_x,sc.render.resolution_y=dims
            sc.render.filepath=str(ART/('MT4'+name+'.png'))
            bpy.ops.render.render(write_still=True)
if __name__=='__main__':make()
