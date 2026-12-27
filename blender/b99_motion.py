"""B99 assembly and pick-and-place edit. Render in background, isolated from the user's scene.

Pass 'proof' for endpoints/middles, or integers start and stop for rendering.
The transport segment samples one second of motion per second of film.
"""
import sys,math,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from arm_scene import frame,pose

# Shot, output frame count, start and end eye offset, target or load offset, focal length.
SHOTS=[
 ('配成两套',250,None,None,None,None),
 ('主控板',52,(-184,-166,169),(-135,-206,157),(-66,0,9),45),
 ('接口板',52,(145,-212,168),(192,-158,154),(66,0,9),45),
 ('对准',82,(-267,247,174),(-224,193,165),(0,0,28),49),
 ('合爪与试提',54,(-149,140,74),(-164,127,91),(0,0,7),54),
 ('转移',100,(-326,-179,130),(-290,-246,159),(0,0,33),53),
 ('落座',80,(-269,211,172),(-204,234,131),(0,0,19),55),
 ('开爪',72,(-214,-169,101),(-286,-96,153),(0,0,9),50)]
START=2944
def rows():
    j=0
    for k,(title,n,u,v,target,lens)in enumerate(SHOTS):
        for i in range(n):
            s=i/(n-1);s=s*s*(3.-2*s)
            f=min(440,220+max(0,i-14))if not k else 440 if k<3 else frame(START+(j-354)*4)
            yield j,k,i,title,s,f
            j+=1
def prepare(sc,proof):
    use_device(sc)
    sc.render.engine='CYCLES';sc.render.use_persistent_data=True
    sc.cycles.samples=5 if proof else 28;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5
    sc.render.resolution_percentage=100
    sc.render.resolution_x,sc.render.resolution_y=(625,500)if proof else (1800,1440)
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.compression=12
    sc.render.image_settings.color_mode='RGB'
    sc.view_settings.exposure+=.34
    return sc.camera
def open_scene(name):
    bpy.ops.wm.open_mainfile(filepath=str(OUT/(name+'.blend')),load_ui=False,use_scripts=False)
    return bpy.context.scene
def run():
    args=sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else []
    proof='proof'in args
    lo,hi=map(int,args[:2])if not proof and len(args)>1 else (0,100000)
    folder=ROOT/'build'/('B99-test' if proof else 'B99-film')
    folder.mkdir(exist_ok=True,parents=True)
    loaded=False;timeline=[];sc=None
    for j,k,i,title,s,f in rows():
        n,u,v,target,lens=SHOTS[k][1:]
        timeline.append([j,k+1,title,round(j/25,2),round((f-1)/25,3)if k>=3 else '',f])
        marks=[0,n//2,n-1]
        if proof and i not in marks:continue
        if not lo<=j<hi:continue
        file=folder/(('%02d'%(3*k+marks.index(i)) if proof else '%05d'%j)+'.png')
        if not proof and file.exists()and file.stat().st_size>100000:
            with file.open('rb') as h:
                h.seek(-8,2)
                if h.read()==b'IEND\xaeB`\x82':continue
        if k>=3 and not loaded:
            sc=open_scene('A350-B99-Station');cam=prepare(sc,proof)
            loaded=True
            rig=next(o for o in sc.objects if o.name.startswith('loadT1   |'))
        elif not sc:
            sc=open_scene('A350-B99');track=prepare(sc,proof)
            cam=bpy.data.objects['B99S2']
        if k<3:
            for layer in sc.collection.children:
                if 'B99 'in layer.name:layer.hide_render=('FIO'in layer.name and k==1) or ('S2'in layer.name and k==2)
        pose(sc,f)
        if k==0:sc.camera=track
        else:
            sc.camera=cam
            ref=rig.matrix_world.translation if loaded else V((0,0,0))
            eye=ref+V(u).lerp(V(v),s)
            aim=ref+V(target)
            cam.location=eye;cam.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
            cam.data.lens=lens
        sc.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
    if not proof:
        with (ROOT/'simulation'/'data'/'B99.csv').open('w',encoding='utf-8-sig',newline='')as stream:
            out=csv.writer(stream,lineterminator='\n')
            out.writerow(['frame','shot','scene','film_s','motion_s','blend_frame'])
            out.writerows(timeline)
    print('B99 film',len(timeline),'frames at 25 fps',flush=True)
if __name__=='__main__':run()
