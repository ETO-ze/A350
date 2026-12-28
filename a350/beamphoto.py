"""Offline error checks for the bench fixtures. Never import motion or send frames.

The four labels of the rotating carrier seat define a fresh local frame
per capture. All 3-D coordinates here are in that frame, relative to GB1
or GB9's lower face. The pan-side markers, lid witnesses and carrier codes
are independent observations at different heights.
"""
from pathlib import Path
import json,hashlib,math
from dataclasses import dataclass
import cv2 as cv
import numpy as np
from . import beamcheck as w,beammarks as m,c6marks
from .fixtures import LAYOUTS
from .vision import ARUCO,detector,edge_corners,square,norm,rays,project,rotate,read

DEMO=w.OUT/'Examples'
NATIVE=(1536,1152)
VIEWS={'X+':0.,'X-':180.,'Y+':-90.,'Y-':90.}
BAYS=np.array([-36.,-21.6,-7.2,7.2,21.6,36.])
def save_new(path,data):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    out=json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
    with path.open('x',encoding='utf-8',newline='\n')as f:f.write(out)
def gray_image(path):
    path=Path(path)
    if not 0<path.stat().st_size<64*1024**2:raise ValueError('检查图像文件')
    image=cv.imdecode(np.fromfile(str(path),np.uint8),cv.IMREAD_UNCHANGED)
    if image is None or image.dtype!=np.uint8:raise ValueError('需要原始 8 位照片')
    if image.ndim==3 and image.shape[2]==3:image=cv.cvtColor(image,cv.COLOR_BGR2GRAY)
    if image.ndim!=2 or min(image.shape)<900 or max(image.shape)>6500:
        raise ValueError('照片过小、过大或通道数不符')
    return image
def identity(image):
    return hashlib.sha256(np.ascontiguousarray(image)).hexdigest()
def intrinsic(cal):
    try:
        size=cal['shape'];x,y=size
        K=np.array(cal['matrix'],float);D=np.array(cal['dist'],float)
        good=cal['schema']=='A350-bench-1'and cal['source']=='checker'
        good=good and isinstance(cal['serial'],str)and cal['serial'].strip()
        frames=cal['frames']
        good=good and .0<=cal['rms_px']<.4 and 15<=len(frames)<=80 and all(0<=v['rms_px']<.68 and v['rms_px']<=v['max_px']<=1.15 for v in frames)
        good=good and len(set(v['image']for v in frames))==len(frames)
        good=good and all(type(j)is int and 900<=j<=6500 for j in size)
        good=good and K.shape==(3,3)and D.shape==(5,)and np.isfinite(K).all()and np.isfinite(D).all()
        good=good and K[0,1]==K[1,0]==0 and np.array_equal(K[2],[0.,0.,1.])
        good=good and abs(K[0,2]/x-.5)<.12 and abs(K[1,2]/y-.5)<.12
        good=good and .7<K[0,0]/x<4. and K[1,1]>0 and abs(K[0,0]/K[1,1]-1.)<.024
        good=good and max(abs(D))<1. and max(abs(D[2:4]))<.04
        if not good:raise ValueError()
    except (KeyError,TypeError,ValueError,OverflowError)as exc:raise ValueError('离机相机标定记录不符')from exc
    return tuple(size),K,D
def synthetic():
    x,y=NATIVE;f=55.*x/36.
    return NATIVE,np.array([[f,0,x/2.],[0,f,y/2.],[0,0,1.]]),np.zeros(5)
def calibrate(files,serial,pitch):
    if not 15<=len(files)<=80 or not serial.strip()or not 11.95<=pitch<=12.05:
        raise ValueError('提供相机编号、实测方格节距和 15 至 80 张不同视图')
    shape=None;frames=[];ids=set();points=[]
    size=(10,7)
    obj=np.zeros((size[0]*size[1],3),'f')
    obj[:,:2]=np.indices(size).transpose(2,1,0).reshape(-1,2)*pitch
    for f in files:
        img=gray_image(f)
        h=identity(img)
        if h in ids:raise ValueError('标定照片内容重复')
        if shape is None:shape=img.shape[::-1]
        if shape!=img.shape[::-1]:raise ValueError('同一批使用相同分辨率')
        ids.add(h)
        ok,c=cv.findChessboardCornersSB(img,size,flags=cv.CALIB_CB_NORMALIZE_IMAGE|cv.CALIB_CB_ACCURACY)
        if not ok:raise ValueError('找不到 10 × 7 内角点 '+Path(f).name)
        gap=np.linalg.norm(np.diff(c.reshape(7,10,2),axis=1),axis=2)
        if not float(gap.min())>22.:raise ValueError('棋盘格在照片上过小')
        precise=cv.cornerSubPix(img,c.copy(),(8,8),(-1,-1),
            (cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_MAX_ITER,50,.001))
        move=float(np.max(norm((precise-c).reshape(-1,2))))
        small=cv.cornerSubPix(img,precise.copy(),(5,5),(-1,-1),
            (cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_MAX_ITER,50,.001))
        disagreement=float(np.max(norm((small-precise).reshape(-1,2))))
        if move>min(7.5,.2*float(gap.min()))or disagreement>.48:
            raise ValueError(f'{Path(f).name} 棋盘格角点不稳定，窗口差 {disagreement:.2f} px')
        c=precise
        # Pixel (0,0) has its centre at (+.5,+.5), also used by edge_corners.
        points.append(c+.5)
        frames.append(dict(name=Path(f).name,image=h))
    normalized=np.array(points).reshape(-1,2)/np.array(shape)
    if np.any(normalized.min(axis=0)>.16)or np.any(normalized.max(axis=0)<.84):
        raise ValueError('标定板需覆盖画面四周')
    rms,K,D,r,t=cv.calibrateCamera([obj]*len(points),points,shape,None,None,flags=cv.CALIB_FIX_K3)
    normals=[]
    for frame,p,rot,pos in zip(frames,points,r,t,strict=True):
        e=norm(project(obj,K,D,rot,pos)-p.reshape(-1,2))
        frame['rms_px']=float(np.sqrt(np.mean(e*e)))
        frame['max_px']=float(max(e))
        if frame['max_px']>1.15:raise ValueError(frame['name']+' 存在偏离角点')
        normals.append(cv.Rodrigues(rot)[0][:2,2])
    if np.min(np.ptp(normals,axis=0))<.33:raise ValueError('两轴倾斜视角不足')
    cal=dict(schema='A350-bench-1',source='checker',shape=list(shape),serial=serial.strip(),
             matrix=K.tolist(),dist=D.reshape(-1).tolist(),rms_px=rms,frames=frames,pitch_mm=pitch,
             origin='pixel centre (0.5,0.5)',enable_motion=False)
    intrinsic(cal)
    return cal
def find(image,dictionary):
    d=detector();d.setDictionary(dictionary)
    corners,ids,_=d.detectMarkers(image)
    found={}
    if ids is None:return found
    for n,p in zip(ids.reshape(-1),corners,strict=True):
        n=int(n)
        if n in found or not cv.isContourConvex(p)or cv.contourArea(p)<1400:
            raise ValueError('重复或不完整标记 '+str(n))
        found[n]=edge_corners(image,p[0].astype(float))
    return found

@dataclass
class View:
    image:np.ndarray
    K:np.ndarray
    D:np.ndarray
    r:np.ndarray
    t:np.ndarray
    tags:dict
    fixture:dict
    err:float
    eye:np.ndarray
    def xy(self,p,z):
        return rays(p,z,self.K,self.D,self.r,self.t)
    def sample(self,p,z):
        shape=np.shape(p)[:-1]
        xyz=np.column_stack((np.reshape(p,(-1,2)),np.full(int(np.prod(shape)),z)))
        pts=project(xyz,self.K,self.D,self.r,self.t)-.5
        if not(np.isfinite(pts).all()and pts.min()>=2 and np.min(np.array(self.image.shape[::-1])-pts)>3):
            raise ValueError('采样越界')
        q=cv.remap(self.image,pts.astype('f').reshape(-1,1,2),None,cv.INTER_LINEAR)
        return q.astype(float).reshape(shape)
    def stamp(self):
        return dict(image=identity(self.image),seat_error_mm=round(float(self.err),4),
            camera_mm=self.eye.round(2).tolist(),ids_5x5=sorted(self.fixture),ids_4x4=sorted(self.tags))
def register(img,cal,seat,pan):
    shape,K,D=cal
    if img.shape[::-1]!=shape:raise ValueError('照片与标定分辨率不一致')
    fixture=find(img,m.dictionary())
    groups=m.ANCHORS[seat]
    if set(fixture)!=(set(groups)|(set(m.ANCHORS['GB1'])if pan else set())):
        raise ValueError('量座、秤端标记不全或位置类型有误')
    corners=np.vstack([square(x,m.Z[seat],m.INK)for x in groups.values()])
    uv=np.vstack([fixture[n]for n in groups])
    ok,r,t=cv.solvePnP(corners,uv,K,D,flags=cv.SOLVEPNP_ITERATIVE)
    if not ok:raise ValueError('无法恢复量座坐标')
    A=cv.Rodrigues(r)[0]
    eye=-(A.T@t).reshape(3)
    if not (230<eye[2]<1100 and norm(eye[:2])<.15*eye[2]and A[2,2]<-.985):
        raise ValueError('视点偏离上方，请重新固定相机')
    residual=norm(rays(uv,m.Z[seat],K,D,r,t)-corners[:,:2])
    if not(residual.max()<.68 and np.sqrt(np.mean(residual**2))<.40):
        raise ValueError('量座角标误差过大，请检查印刷、方向、安装和标定')
    v=View(img,K,D,r,t,find(img,ARUCO),fixture,float(residual.max()),eye)
    if not pan and v.tags:raise ValueError('开放槽检查前移走横梁及其他识别片')
    return v

def orientation(v):
    obs=np.vstack([v.xy(v.fixture[i],m.Z['GB1'])for i in m.ANCHORS['GB1']])
    ref=np.vstack([m.corners(x)for x in m.FIXED])
    # The seat-to-bridge rotation is +theta CCW. Here we solve the inverse.
    d={a:float(max(norm(obs-ref@rotate(t).T)))for a,t in VIEWS.items()}
    k=min(d,key=d.get)
    if not d[k]<1.6:raise ValueError('固定端与量座相对位置有误')
    return k,d[k]
def witness(v):
    contrasts=[]
    for i,(x,y)in enumerate(c6marks.CENTRES):
        dark=np.array([list(map(int,row))for row in c6marks.INK[i]],bool)
        r,c=np.indices(dark.shape)
        centers=np.stack([x+2.*c-9.,y+4.-2.*r],axis=-1)
        samples=[v.sample(centers+[a,b],27.7)for a in (-.18,0.,.18)for b in (-.18,0.,.18)]
        pixels=np.median(samples,axis=0)
        contrast=float(pixels[~dark].min()-pixels[dark].max())
        if not contrast>=40.:raise ValueError('C63-'+ 'ABCD'[i]+' 图案不符或被遮挡')
        contrasts.append(round(contrast,1))
    return contrasts
def angle(img,cal,setup,expected=None):
    seat=w.tray(setup)
    v=register(img,cal,seat,True)
    code,err=orientation(v)
    if expected and code!=expected:raise ValueError('应为 '+expected+'，测得 '+code+' 朝秤')
    layout=LAYOUTS['P1'if seat=='GB3'else setup]
    if set(v.tags)!=set(layout.pair):raise ValueError('托具条码与量座或配置不符')
    errors=[]
    for i in layout.pair:
        _,edge,x,y,z=layout.pieces[i]
        measured=v.xy(v.tags[i],z+1.5)
        target=m.corners((x,y),edge)
        errors.extend(norm(measured-target))
    if not max(errors)<1.45:raise ValueError('托具方向或条码位置异常')
    data=dict(v.stamp(),toward_pan=code,pan_error_mm=round(err,4),carrier_error_mm=round(float(max(errors)),4))
    if setup=='C6':data.update(lid_contrast=witness(v))
    return data

# P14 and C61 sampling. Each grid is evaluated twice, once at the known
# unloaded floor and once at the top of a correctly seated block.
Y,X=np.mgrid[-4.2:4.21:.35,-30.8:30.81:.35]
R=np.hypot(X,Y)
HOLE=np.hypot(abs(X)-16.,Y)
FACE=(HOLE>=3.)&(R>=5.2)
SECTORS=[FACE&(X>lo)&(X<hi)&(Y*sign>=0)for lo,hi in
         [(-31.,-23.),(-23.,-16.),(-16.,-10.),(-10.,0.),(0.,10.),(10.,16.),(16.,23.),(23.,31.)]for sign in (-1.,1.)]
def grid(v,n,z):
    return v.sample(np.stack([X,Y+BAYS[n]],axis=-1),z)
def mask_stats(a):
    base=np.median(a[FACE])
    through=[]
    for k in (-1,1):
        region=(HOLE<1.)&(k*X>0.)
        annular=(HOLE>=2.95)&(HOLE<=3.85)&(k*X>0.)
        through.append(float(np.median(a[annular])-np.quantile(a[region],.72)))
    relief=float(base-np.median(a[R<3.15]))
    return np.array([*through,relief])
def compare(zero,six,test,n):
    a=grid(zero,n,17.85);b=grid(six,n,25.85)
    empty=grid(test,n,17.85);loaded=grid(test,n,25.85)
    def bands(i):return np.array([np.median(i[t])for t in SECTORS])
    lo,hi=bands(a),bands(b)
    contrast=hi-lo
    fp=mask_stats(b)
    title='第 '+str(n+1)+' 槽'
    if not(contrast.min()>=46. and min(fp[:2])>=48. and fp[2]>=9. and np.max(hi)<247.):
        raise ValueError(title+' 参考照片无法分辨槽底、试重块、通孔与调重窝')
    metrics=mask_stats(loaded)
    def fits(ref,q):
        err=abs(ref-q)
        # Check both sides of every sector, not simply the average of a bar.
        d=np.max(abs(bands(q)-bands(ref))/contrast)
        out=float((err[FACE]>42.).mean())
        return bool(d<=.25 and np.max(abs(bands(q)-bands(ref)))<=26. and out<.019),d,out
    e,de,oe=fits(a,empty)
    f,df,of=fits(b,loaded)
    if e:
        if f or np.percentile(abs(a-empty),99)>40. or np.max(abs(metrics[:2]))>30.:
            raise ValueError(title+' 空槽图案异常')
    elif f:
        if np.any(metrics[:2]<np.maximum(41.,.46*fp[:2]))or not max(6.,.32*fp[2])<=metrics[2]<=2.5*fp[2]+4.:
            raise ValueError(title+' 两个通孔或中央调重窝不清晰，检查方向和遮挡')
    else:raise ValueError(title+' 与已确认的空槽和试重块均不相符')
    return dict(slot=n+1,p14=bool(f),max_sector_delta=round(float(df if f else de),4),
        outlier_fraction=round(of if f else oe,5),through_relief=metrics.round(2).tolist())
def prelid(zero,six,img,cal,expected=None):
    if len({identity(q)for q in (zero,six,img)})!=3:raise ValueError('不能复用模板或检测照片')
    a,b,c=[register(q,cal,'GB2',False)for q in (zero,six,img)]
    pieces=[compare(a,b,c,n)for n in range(6)]
    mask=''.join('1'if v['p14']else'0'for v in pieces)
    if expected is not None and mask!=expected:raise ValueError(f'照片与登记槽位不符，登记 {expected}，图中 {mask}')
    return dict(c.stamp(),empty_image=identity(zero),full_image=identity(six),
        order='N1 → N6 (-Y → +Y)',mask=mask,count=mask.count('1'),slots=pieces)
def sequence(files,cal,setup):
    if len(files)!=4 or len({identity(i)for i in files})!=4:raise ValueError('四个方向分别拍摄，不得复用同一照片')
    return {key:angle(f,cal,setup,key)for key,f in zip(w.SENSE,files,strict=True)}
def sample():
    def pick(name):return gray_image(DEMO/(name+'.png'))
    data=synthetic()
    v=sequence([pick(n)for n in ('XP','XM','YP','YM')],data,'C6')
    a,b=pick('zero'),pick('six')
    cases={n:prelid(a,b,pick(n),data,x)for n,x in [
        ('zero-tilt','000000'),('two','001100'),('four','011110'),('six-tilt','111111')]}
    return dict(status='synthetic_only',enable_motion=False,
        camera='55 mm, 36 mm horizontal, no distortion, Blender only',angles=v,open=cases,
        oblique=angle(pick('YP-tilt'),data,'C6','Y+'),small=angle(pick('P1'),data,'300g','X+'),
        scope='仅 Blender 合成样例，未使用实物标定或称量数据。')
def command(sub):
    p=sub.add_parser('beam-cal',help='称量台相机内参，用 10 × 7 内角点的 12 mm 棋盘格')
    p.add_argument('--serial',required=True)
    p.add_argument('--pitch',type=float,required=True)
    p.add_argument('--checker',nargs='+',type=Path,required=True)
    p.add_argument('--save',type=Path,required=True)
    p=sub.add_parser('beam-photo',help='按照片复核量座方向和合盖前 P14 槽位，仅离机')
    p.add_argument('setup',nargs='?',choices=w.NAMES)
    p.add_argument('--example',action='store_true')
    p.add_argument('--camera',type=Path,help='beam-cal 内参 JSON')
    p.add_argument('--angles',nargs=4,type=Path,metavar=('XP','XM','YP','YM'))
    p.add_argument('--tray',type=Path,help='待检查的开盖 C6，限 P14 试重块')
    p.add_argument('--empty',type=Path,help='同台空槽模板')
    p.add_argument('--full',type=Path,help='同台六条 P14 模板')
    p.add_argument('--tray-camera',type=Path,help='开盖台使用独立镜头时另选标定')
    p.add_argument('--batch',type=Path,help='与 weigh 的同批原始 CSV 交叉检查')
    p.add_argument('--save',type=Path)
def inspect(a):
    if a.example:
        if any((a.camera,a.angles,a.tray,a.empty,a.full,a.batch,a.setup,a.tray_camera)):
            raise ValueError('合成样例不能与现场记录混用')
        return sample()
    if not a.setup or not a.camera or not(a.angles or a.tray):
        raise ValueError('需指定配置、相机标定和照片')
    if a.batch and not a.angles:raise ValueError('核对称量表需同时提供四向照片')
    if a.tray_camera and not(a.angles and a.tray):raise ValueError('分开标定只用于同时拍摄两组照片')
    if any((a.tray,a.empty,a.full))and not(a.setup=='C6'and a.tray and a.empty and a.full):
        raise ValueError('C6 用三张开盖照片核对 P14，包含本批、空槽和满槽')
    cal=intrinsic(read(a.camera))
    out=dict(status='photo_consistent',setup=a.setup,seat=w.tray(a.setup),enable_motion=False,
        camera_sha256=hashlib.sha256(a.camera.read_bytes()).hexdigest(),
        scope='离机外观复核，无法证实重量、材质、接触、紧固程度、照片时序或盖下实物。不能许可动作。')
    mask=None
    if a.batch:
        data=w.parse(a.batch,a.setup)
        d=w.calculate(a.setup,data)
        out['weigh']=dict(lot=d['lot'],stamp=d['stamp'],status=d['status'],axes=d['axes'],
            reasons=d['reasons'],notes=d['notes'],sha256=hashlib.sha256(a.batch.read_bytes()).hexdigest())
        if d['status']=='hold':out['status']='hold'
        if a.tray:
            mask=''.join('1'if data[f'N{i}']>0 else'0'for i in range(1,7))
            for i,char in enumerate(mask,1):
                if char=='1'and data[f'N{i}']-data['UG']<w.D('49.95'):
                    raise ValueError('照片只适用于 P14 试重块，实物散件请单独称量')
    if a.angles:out['angles']=sequence([gray_image(k)for k in a.angles],cal,a.setup)
    if a.tray:
        if a.tray_camera:
            cal=intrinsic(read(a.tray_camera))
            out['tray_camera_sha256']=hashlib.sha256(a.tray_camera.read_bytes()).hexdigest()
        out['open']=prelid(gray_image(a.empty),gray_image(a.full),gray_image(a.tray),cal,mask)
    return out
def run(a):
    try:
        if a.action=='beam-cal':data=calibrate(a.checker,a.serial,a.pitch)
        else:data=inspect(a)
    except cv.error as ex:raise ValueError('标定或图像处理失败，复核照片和分辨率')from ex
    if a.save:save_new(a.save,data)
    return data
