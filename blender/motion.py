"""Render the engineering timeline directly in Blender. All shot coordinates use mm.
Open A350-Station-Vision.blend in background with this file as a command line script.
Add -- proof for one low-resolution frame at the centre of each shot. Two integers
after -- instead select a half-open range of output frame indices for distributed jobs.
"""
import bpy,sys,math,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import V,use_device,ROOT

# Last tick, edited frame count, title, camera start and end, target, focal length.
SHOTS=[
 (565,58,'观察位',(2060,1311,1087),(2180,420,1040),(0,123,343),36),
 (1150,45,'底座回转',(397,-529,224),(505,-412,252),(0,10,86),52),
 (1730,52,'左侧工具座',(570,-1203,688),(315,-1240,706),(-69,66,234),42),
 (2254,78,'接合 T1',(-477,-498,284),(-561,-411,244),(-267,-60,146),51),
 (2875,51,'夹具转向',(1082,506,820),(918,883,805),(-73,101,273),44),
 (3100,31,'开爪',(-361,319,168),(-329,407,157),(-56,217,79),50),
 (3444,70,'托起提手',(-184,517,158),(-252,466,119),(-56,217,58),62),
 (3870,48,'随臂布线',(-976,362,641),(-984,40,593),(-99,93,292),49),
 (4310,63,'落座',(-452,493,228),(-391,527,182),(-214,155,64),58),
 (4930,45,'夹具回位',(720,-1184,696),(543,-1155,630),(-91,92,244),42),
 (5451,64,'释放 T1',(-697,-412,310),(-619,-480,312),(-267,-60,156),52),
 (6570,78,'切换工位',(-89,-1501,763),(596,-1401,756),(0,-48,240),42),
 (7133,82,'接合 T2',(579,-447,276),(496,-518,270),(267,-60,141),51),
 (7761,52,'吸具转向',(1406,-610,774),(1477,-272,752),(105,71,247),46),
 (7971,39,'接近试片',(445,503,278),(383,567,246),(55,239,116),53),
 (8358,78,'吸附试提',(247,506,179),(282,462,139),(55,239,54),57),
 (8940,54,'腕部回转',(1054,752,709),(1231,545,696),(102,114,260),44),
 (9350,69,'释放试片',(583,213,129),(544,339,160),(214,155,53),56),
 (10016,61,'吸具回位',(613,-1385,639),(165,-1407,724),(70,85,247),43),
 (10483,65,'退出工具座',(658,-497,245),(682,-435,310),(267,-60,149),50),
 (10896,79,'完成',(1830,-1123,1087),(2040,-743,1024),(0,140,360),35)]
def timing():
    first=0;idx=0
    for k,(end,n,title,src,dst,aim,lens) in enumerate(SHOTS):
        for i in range(n):
            t=first+(end-first)*i/(n if k<len(SHOTS)-1 else n-1)
            u=i/(n-1);u=u*u*(3.-2.*u)
            yield idx,k,i,t,title,V(src).lerp(V(dst),u),V(aim),lens
            idx+=1
        first=end

def run():
    args=sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else []
    proof='proof' in args
    lo,hi=map(int,args[:2]) if not proof and len(args)>1 else (0,10**6)
    sc=bpy.context.scene
    if (sc.frame_end!=2725 or len([o for o in sc.objects if 'harness_id'in o])!=29
        or len([o for o in sc.objects if o.name.startswith('Aruco 4x4')])!=10):
        raise ValueError('Load A350-Station-Vision.blend first')
    folder=ROOT/'build'/('vision-test' if proof else 'vision-film')
    folder.mkdir(exist_ok=True,parents=True)
    use_device(sc)
    sc.render.engine='CYCLES';sc.render.use_persistent_data=True
    sc.view_settings.exposure+=.39
    sc.cycles.samples=6 if proof else 32
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=5
    sc.render.resolution_percentage=100
    sc.render.resolution_x,sc.render.resolution_y=(640,360)if proof else (1920,1080)
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.compression=12
    sc.render.image_settings.color_mode='RGB'
    cam=sc.camera
    timeline=[]
    for j,k,i,t,title,where,aim,lens in timing():
        f=1+t/4
        timeline.append([j,k+1,title,round(j/25,2),round(t/100,5),round(f,5)])
        snapshots=[0,SHOTS[k][1]//2,SHOTS[k][1]-1] if 'audit'in args else [SHOTS[k][1]//2]
        if proof and i not in snapshots:continue
        if not lo<=j<hi:continue
        file=folder/(('%02d'%(len(snapshots)*k+snapshots.index(i)) if proof else '%05d'%j)+'.png')
        if not proof and file.exists() and file.stat().st_size>100000:
            with file.open('rb') as stream:
                stream.seek(-8,2)
                if stream.read()==b'IEND\xaeB\x60\x82':continue
        sc.frame_set(math.floor(f),subframe=f%1)
        cam.location=where;cam.rotation_euler=(aim-where).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens
        sc.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
    if not proof:
        with (ROOT/'simulation'/'data'/'edl.csv').open('w',encoding='utf-8-sig',newline='')as stream:
            out=csv.writer(stream,lineterminator='\n')
            out.writerow(['frame','shot','scene','film_s','motion_s','blend_frame'])
            out.writerows(timeline)
    print('Edited frames',len(timeline),'at 25 fps')
if __name__=='__main__':run()
