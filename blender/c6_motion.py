"""Render a continuous service shot of C6 with stationary lighting.

Open a copy of the saved C6 service scene. No geometry, pivots, object
visibility or timing edited. Camera aim follows projected mechanical limits.
"""
import sys,math,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import numpy as np
from c6_scene import CYCLE,SERVICE
from core import *
from b99_motion import open_scene

def profile(sc):
    show=[o for o in sc.objects if o.get('build')=='C6'or o.get('part')=='W01-local']
    local=np.array([[list(p)+[1.]for p in o.bound_box]for o in show])
    out=[]
    for f in range(1,CYCLE+1):
        sc.frame_set(f)
        h=(f-1)/(CYCLE-1)
        ease=math.sin(h*pi)**2
        # Tilt towards the slots at both ends. Look between stacked
        # layers during disassembly with a nearly horizontal optical axis.
        tilt=math.radians(16+22*math.exp(-min(h,1.-h)**2/.014)+5*math.sin(h*2*pi))
        theta=math.radians(-39.+25*ease+77*h)
        d=np.array([math.sin(theta)*math.cos(tilt),-math.cos(theta)*math.cos(tilt),math.sin(tilt)])
        R=Vector(-d).to_track_quat('-Z','Y').to_matrix()
        tr=np.asarray([np.array(o.matrix_world)for o in show])
        q=((local@tr.transpose(0,2,1))[:,:,:3]@np.array(R))[:,:,:2].reshape(-1,2)
        u,v=q.min(0),q.max(0)
        mid=(u+v)*.5;w=np.max(v-u)
        out.append((np.array(R),u,v,*mid,w))
    tracks=np.array([r[3:]for r in out])
    kernel=np.hanning(57);kernel/=kernel.sum()
    smooth=np.array([np.convolve(np.pad(t,(28,28),mode='edge'),kernel,'valid')for t in tracks.T]).T
    # Pull out early when a screw group is about to leave the frame.
    deficit=[]
    for (_,u,v,*_),(a,b,r) in zip(out,smooth):
        req=max(*(abs(u-[a,b])/.436),*(abs(v-[a,b])/.396))*.805
        deficit.append(max(0.,req-r))
    h=np.arange(CYCLE)
    smooth[:,2]+=np.max([d*np.exp(-((h-i)/22)**2)for i,d in enumerate(deficit)if d>0]or[np.zeros(CYCLE)],axis=0)
    result=[]
    for (R,u,v,*_),(a,b,r)in zip(out,smooth):
        z=r/.805
        target=np.array([a,b-.038*z])
        margin=min(np.min(.5+(u-target)/z),np.min(.5-(v-target)/z))
        center=R@np.array([target[0],target[1],5.])
        result.append((R,center,z,margin))
    edge=min(x[-1]for x in result)
    print('frame minimum margin',edge,flush=True)
    assert edge>.022
    return result

CUES=[
(0,'C6 六槽盒   /   八步拆装','断能并支承工件。以下平移为装配示意。'),
(83,'退出四颗 M2.5 × 10','连同提手抬起横梁。保留下方两颗 M3 × 8。'),
(150,'退出四颗 M3 × 12','保留每角一片 PA66 小垫圈。'),
(231,'垂直取下透明盖','保护盖面四张识别片，避免划伤。'),
(274,'六槽独立装料','画面中为成对放入的 P14 试重条。'),
(319,'抬起六槽盒，检查四角支承','托框落座时，底板下方留有 1.8 mm 间隙。'),
(383,'从下到上核对装配层次','座、框、盒、载荷、透明盖、垫圈、螺钉与提手总成。'),
(436,'把 PB1 托框放进 WB1','左、右侧柱朝上，四角凸台保持清洁。'),
(467,'六槽盒对准凸台落下','四角均贴合，底部不触底。'),
(504,'按重心对称装料','每槽含内包装不超过 50 g，合计不超过 300 g。'),
(549,'装 C62 透明盖','四张识别片朝上，核对方向和位置。'),
(591,'每角放上垫圈和 M3 × 12','实际装配分步对角拧紧，检查旋入量和盖板变形。'),
(672,'提手和横梁整体装回','13 在左，16 在右。螺钉头收进横梁下沉孔。'),
(720,'两侧各装两颗 M2.5 × 10','逐颗复查。图中同组动作同步简示。'),
(771,'复核重量、配平、紧固和防脱','相机只能检查盖板标记和螺钉头外观。')]
def stamp(f):
    m=f*40;return '00:00:%02d,%03d'%(m//1000,m%1000)
def metadata(path):
    rows=[]
    p=ROOT/'simulation'
    with (p/'A350-C6.zh.srt').open('w',newline='\n',encoding='utf8')as stream:
        for j,(i,t,v)in enumerate(CUES):
            end=CUES[j+1][0]if j+1<len(CUES)else CYCLE
            stream.write(f'{j+1}\n{stamp(i)} --> {stamp(end)}\n{t}\n{v}\n')
            if j+1<len(CUES):stream.write('\n')
    for i,(r,c,z,m)in enumerate(path):
        shot=1
        for ix,(f,t,n)in enumerate(CUES,1):
            if i>=f:shot=ix
        rows.append([i,shot,i+1,i/25,*np.round(c/K,5),*r[:,2].round(8),round(z/K,4),round(m,5)])
    with (p/'data'/'C6.csv').open('w',newline='',encoding='utf-8-sig')as stream:
        table=csv.writer(stream,lineterminator='\n')
        table.writerow('frame shot blend_frame film_s cx_mm cy_mm cz_mm back_x back_y back_z width_mm margin'.split())
        table.writerows(rows)

def run():
    args=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else[]
    proof='proof'in args
    sc=open_scene('A350-C6')
    path=profile(sc);metadata(path)
    cam=camera('C6   |   Service master',(-225,-510,301),(0,0,68),coll('91   |   Service film'),60,305.)
    sc.camera=cam
    use_device(sc)
    sc.render.engine='CYCLES';sc.render.use_persistent_data=True
    sc.cycles.samples=6 if proof else 18
    sc.cycles.use_denoising=True;sc.cycles.max_bounces=6
    sc.render.resolution_percentage=100
    sc.render.resolution_x=sc.render.resolution_y=640 if proof else 1440
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.compression=14
    sc.render.image_settings.color_mode='RGB'
    folder=ROOT/'build'/('C6-test'if proof else'C6-film')
    folder.mkdir(parents=True,exist_ok=True)
    if proof:frames=[0,71,163,270,410,555,650,819]
    elif len(args)>=2:frames=range(int(args[0]),int(args[1]))
    else:frames=range(CYCLE)
    for ix in frames:
        file=folder/('%05d.png'%ix)
        if not proof and file.is_file()and file.stat().st_size>100000:
            with file.open('rb')as h:
                h.seek(-8,2)
                if h.read()==b'IEND\xaeB`\x82':continue
        R,c,z,_=path[ix]
        sc.frame_set(ix+1)
        cam.location=c;cam.rotation_euler=Matrix(R).to_euler()
        cam.data.ortho_scale=z
        sc.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
    print('C6 film',len(frames),'frames at 25 fps',flush=True)
if __name__=='__main__':run()
