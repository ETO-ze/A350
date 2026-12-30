"""A350 25 fps laboratory rushes to three local h.264 editions.

Python >=3.11, numpy, opencv, scipy, ffmpeg and ffprobe. No network.
Re-rendering is separate. The programme PNGs are immutable.
"""
import argparse,hashlib,json,csv,subprocess,sys,math,os
from pathlib import Path
from functools import lru_cache
import wave
import cv2 as cv
import numpy as np
from .night_audio import mix,STEP,RATE,FPS
from .movies import signal
from .night_mp4 import optional_captions
from blender.night_story import (STOPS,STAGES,BLEND,TOTAL,FRAMES,HEADER,
     SRC,FILE,EXTRA,ROOT,DATA,TMP,TAKES,REF,sha,out_cache,clips,take,ranges)

CAP={
 'Cell':('工作站','A350   /   六轴分拣工作站  ·  数字样机'),
 'Low run':('低位过线','T1 前的 22 条管线经低位线托进入基座。'),
 'Park':('从待机位起步','本次模拟展示接合、分拣、归位。'),
 'Y12':('肩背线束','观察肩关节两侧线束的活动余量。'),
 'Approach':('接近 T1','腕部朝左侧工具座转动。'),
 'Station':('工具座','左侧为常闭平行气爪，右侧为真空吸具。'),
 'T1Seat':('对接夹爪','主盘沿工具轴向接近。'),
 'T1Out':('离座','识别工具后先做低位试提。'),
 'YT1 follow':('传感器线','YT1、气爪和开关线随滑板一起运动。'),
 'Fingers':('捕获','钩指移至分拣盒的横梁下。'),
 'Clasp':('夹取','抓取依靠钩指承托。'),
 'Carry':('移送','试提后移向左侧定位座。'),
 'Land':('入座','落下分拣盒，卸载后打开钩指。'),
 'T1Return':('夹爪归架','腕部带工具返回左侧。'),
 'Lifted':('座前','工具下表面对准两只支承柱。'),
 'T1Release':('释放夹爪','落座后分开主盘和工具盘。'),
 'Withdraw':('退出','腕部沿轴线向上退出。'),
 'Shoulder':('肩轴','画面含选装 S48。气弹簧的实际推力待测。'),
 'Yaw':('基座','沿转台观察线束的活动范围。'),
 'Turn':('转向右座','机械臂换到右侧工位。'),
 'T2Seat':('对接吸具','第二套工具带两条独立吸气支路。'),
 'T2Out':('吸具离座','确认到位与编码后提起。'),
 'Y22':('前臂','气管跟随前臂转向试片。'),
 'Cups':('吸附','两只吸盘落在试片上。动画未模拟杯唇压缩。'),
 'Transfer':('转运试片','吸具送往右侧定位座。'),
 'Vent':('卸片','落座后释放。'),
 'T2Return':('吸具归架','沿右侧工位返回。'),
 'T2Release':('放回工具','两套工具各自归位。'),
 'Whole':('回到待机位','工程仿真。整机尚待实物装配和带载验证。')}


def timecode(f):
    sec,ms=divmod(f*40,1000)
    m,s=divmod(sec,60)
    return f'{m//60:02d}:{m%60:02d}:{s:02d},{ms:03d}'


def write(p,v):
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(v,encoding='utf-8',newline='\n')


def run(*args):
    subprocess.run(['ffmpeg','-v','error','-nostdin','-y',*map(str,args)],check=True)


def chapters(rows,passes):
    j=-1
    groups=[]
    for i,r in enumerate(rows):
        if j!=int(r['shot']):
            j=int(r['shot'])
            name=r['camera']
            if len(rows)==FRAMES:
                head,txt=CAP[name]
            else:
                k,_,_,head,txt=TAKES[j-1]
                assert k==name
            if passes and not groups:head,txt='四种表现','轮廓、分色、白模、写实。四种画面共用同一台相机。'
            groups.append((i,head,txt))
    out=';FFMETADATA1\n'
    body=[]
    for j,(f,h,t)in enumerate(groups):
        end=groups[j+1][0]if j+1<len(groups)else len(rows)
        out+=f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={f*40}\nEND={end*40}\ntitle={h}\n'
        l=min(end-f-4,118)
        assert l>14
        body.append(f'{j+1}\n{timecode(f+2)} --> {timecode(f+2+l)}\n{t}\n\n')
    return groups,out,''.join(body)


@lru_cache(3)
def camera_table(w,h):
    y,x=np.ogrid[-1.:1.:1j*h,-1.:1.:1j*w]
    r2=(y*y+x*x).astype('f')*.5
    return (.999-.132*r2**1.46)[:,:,None]


def ink(rgb):
    """Trace edges from the native normal / instance pass.

    Suppress interior triangles and give the contour a short pale-blue
    penumbra. Only the breakdown version uses this treatment.
    """
    q=rgb.astype(np.float32)/255.
    q=np.where(q<.04045,q/12.92,((q+.055)/1.055)**2.4).astype('f')
    energy=np.zeros(q.shape[:2],dtype='f')
    for plane in cv.split(q):
        x=cv.Sobel(plane,cv.CV_32F,1,0,ksize=3,scale=.25)
        y=cv.Sobel(plane,cv.CV_32F,0,1,ksize=3,scale=.25)
        energy+=x*x+y*y
    bright=(1.-np.exp(-np.maximum(0.,np.sqrt(energy)-.027)*4.25))
    thin=cv.GaussianBlur(bright,(0,0),.46)
    haze=cv.GaussianBlur(thin,(0,0),2.1)*.36+cv.GaussianBlur(thin,(0,0),7.8)*.207
    base=cv.cvtColor(q,cv.COLOR_BGR2GRAY)
    a=np.array([23.,15.,11.],dtype='f')+base[:,:,None]*np.array([26.,23.,18.],dtype='f')
    a+=thin[:,:,None]*np.array([154.,135.,111.],dtype='f')
    a+=haze[:,:,None]*np.array([135.,113.,67.],dtype='f')
    return (a*camera_table(a.shape[1],a.shape[0])+.5).clip(0,255).astype('uint8')


def glass(im,f):
    """Very subtle lens falloff, diffusion near brights and T-grain texture.

    Applied after Blender AgX. No spatial warp and no stock footage.
    Fixed seed by frame, repeatable on rebuild.
    """
    h,w=im.shape[:2]
    scale=8
    small=cv.resize(im,((w+7)//scale,(h+7)//scale),interpolation=cv.INTER_AREA)
    c=np.maximum(small.astype('f')-178.,0.)
    br=cv.GaussianBlur(c,(0,0),1.72)*.086+cv.GaussianBlur(c,(0,0),4.54)*.053
    glow=cv.resize(br,(w,h),interpolation=cv.INTER_LINEAR)
    y,x=(h+1)//2,(w+1)//2
    # Fine mostly monochromatic pattern. Spatial variation is independent
    # of Cycles noise; the grain is intentionally below 1 digital count RMS.
    grain=cv.resize(np.random.default_rng(35150+f).standard_normal((y,x),dtype=np.float32),
                    (w,h),interpolation=cv.INTER_LINEAR)
    frame=im*camera_table(w,h)+glow+grain[:,:,None]*1.01
    return (frame+.5).clip(0,255).astype('uint8')


class Edition:
    def __init__(self,label='Lab',length=None):
        self.label=label
        self.full=label=='Lab-Full'
        self.passes=label=='Lab-Passes'
        self.test=length is not None
        self.rec='LabFull'if self.full else'Lab'
        self.scene=EXTRA if self.full else FILE
        self.frame_db=json.loads((REF/(self.rec+'.json')).read_bytes())
        assert self.frame_db['file_sha256']==sha(self.scene)
        src=DATA/(self.rec+'.csv')
        assert self.frame_db['mapping_sha256']==sha(src)
        with src.open(encoding='utf-8-sig',newline='')as f:self.rows=list(csv.DictReader(f))
        assert len(self.rows)==(FRAMES if self.full else TOTAL)
        self.ticks=[int(r['tick'])for r in self.rows]
        assert self.ticks==(list(range(0,10897,4))if self.full else clips())
        if self.test:
            assert not self.full and 31<=length<=TOTAL
            self.rows=self.rows[:length];self.ticks=self.ticks[:length]
        self.n=len(self.rows)
        self.size=(self.frame_db['width'],self.frame_db['height'])
        self.render=out_cache(self.full)
        self.id=label+(('-Opening'if length==HEADER else'-Cut'+str(length))if self.test else'')
        self.name='A350-'+self.id
        self.base=TMP if self.test else ROOT/'simulation'
        self.mp4=self.base/(self.name+'.mp4')
        self.srt=self.mp4.with_suffix('.zh.srt')
        name='Open'if length==HEADER else self.id if self.test else self.rec
        self.wave=TMP/(name+'.wav')
        self.sound=TMP/(name+'Sound.json')
        self.report=(TMP if self.test else REF)/(self.id+'Movie.json')
        self.temp=TMP/self.id
        self.temp.mkdir(exist_ok=True,parents=True)
        self.hash=hashlib.sha256()
        self.count={k:0 for k in STAGES}

    def music(self):
        if not self.wave.is_file()or not self.sound.is_file():
            info=mix(self.wave,self.ticks,self.full)
            write(self.sound,json.dumps(info,indent=2)+'\n')
        with wave.open(str(self.wave),'rb')as src:
            assert src.getframerate()==RATE and src.getnchannels()==2 and src.getnframes()==self.n*STEP
        return json.loads(self.sound.read_bytes())

    def frame(self,f,record=False):
        def get(k):
            p=self.render/k/f'{f:04d}.png'
            raw=p.read_bytes()
            if record:
                self.hash.update(f'{k}/{f:04d}\n'.encode())
                self.hash.update(hashlib.sha256(raw).digest())
                self.count[k]+=1
            v=cv.imdecode(np.frombuffer(raw,dtype=np.uint8),cv.IMREAD_COLOR)
            if v is None or v.shape!=(self.size[1],self.size[0],3)or v.std()<2.:
                raise ValueError(str(p))
            if k=='Beauty':v=glass(v,f)
            if k=='Line':v=ink(v)
            return v
        if not self.passes or f>=STOPS[3]+BLEND:return get('Beauty')
        ks=[k for k in STAGES if ranges(k)[0]<=f<=ranges(k)[1]and (k!='Beauty'or f>=STOPS[3]-BLEND)]
        if len(ks)==1:return get(ks[0])
        assert len(ks)==2
        a,b=map(get,ks)
        t=(f-STOPS[STAGES.index(ks[1])]+BLEND)/(2*BLEND-1)
        u=(1.-(t*t*(3.-2.*t)))*(self.size[0]+32)-16
        # A new pass is revealed from the right, with a narrow soft divider.
        z=np.arange(self.size[0],dtype='f')-u
        w=(.5+z/5.).clip(0,1)[None,:,None]
        seam=np.exp(-z*z/2.6)[None,:,None]*.93
        return (((1-w)*a+w*b)*(1-seam)+np.array([255,249,238],dtype='f')*seam+.5).astype('uint8')

    def encode(self,crf=15):
        self.hash=hashlib.sha256()
        self.count={k:0 for k in STAGES}
        print('prepare',self.name,self.n,self.size,flush=True)
        meta=self.temp/'meta.txt';vid=self.temp/'pictures.mp4'
        cues=self.music()
        groups,txt,subs=chapters(self.rows,self.passes)
        write(meta,txt)
        write(self.srt,subs)
        rate='6750k'if self.full else '10500k'
        w,h=self.size
        times=','.join(f'{f/FPS:.3f}'for f,_,_ in groups)
        args=['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-y',
           '-f','rawvideo','-framerate','25','-video_size',f'{w}x{h}','-pixel_format','bgr24','-i','pipe:0',
           '-map','0:v:0','-an','-filter_threads','2','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
           '-c:v','libx264','-crf',str(crf),'-preset','medium','-threads','3','-maxrate',rate,
           '-bufsize','13600k'if self.full else'21000k','-force_key_frames',times,
           '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
           '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709:keyint=100',
           '-video_track_timescale','25000',str(vid)]
        with subprocess.Popen(args,stdin=subprocess.PIPE)as enc:
            try:
                for f in range(1,self.n+1):
                    im=self.frame(f,True)
                    enc.stdin.write(memoryview(im))
                    if f%100==0:print('frames',f,flush=True)
            finally:enc.stdin.close()
        if enc.returncode:raise RuntimeError('encoder failure')
        signal(vid)
        stage=self.temp/'delivery.mp4'
        run('-i',vid,'-i',self.wave,'-i',self.srt,'-f','ffmetadata','-i',meta,'-map','0:v:0','-map','1:a:0',
            '-map','2:s:0','-map_metadata','3','-map_chapters','3','-c:v','copy','-c:a','aac','-b:a','224k','-ar','48000',
            '-c:s','mov_text','-metadata:s:s:0','language=zho','-metadata:s:s:0','title=简体中文',
            '-disposition:s:0','0','-metadata','title='+self.name+'     /     六轴桌面工作站',
            '-metadata','comment=Blender Cycles | Digital prototype | Synthesized workshop audio | No live operation',
            '-video_track_timescale','25000','-movflags','+faststart',stage)
        optional_captions(stage)
        rec=self.inspect(stage,groups,subs)
        assert stage.stat().st_size<100000000
        os.replace(stage,self.mp4)
        write(self.report,json.dumps(dict(name=self.mp4.name,sha256=sha(self.mp4),bytes=self.mp4.stat().st_size,
            subtitle=self.srt.name,subtitle_sha256=sha(self.srt),png_count=self.count,
            inputs_sha256=self.hash.hexdigest(),blend=self.scene.name,scene_sha256=sha(self.scene),
            subtitles_default=False,crf=crf,audio=cues,**rec),indent=2,ensure_ascii=False)+'\n')
        print('done',self.mp4.name,self.mp4.stat().st_size,rec['min_psnr_dB'],flush=True)

    def inspect(self,path,groups,subs):
        def collect(*args):
            return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),*args,'pipe:1'])
        rec=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-show_format','-of','json',str(path)]))
        def stream(k):
            obj,=[t for t in rec['streams']if t['codec_type']==k]
            return obj
        v,a,s=map(stream,['video','audio','subtitle'])
        assert (v['width'],v['height'])==self.size and v['codec_name']=='h264'and v['pix_fmt']=='yuv420p'
        assert all(v[k]=='bt709'for k in ('color_space','color_transfer','color_primaries'))and v['color_range']=='tv'
        assert v['avg_frame_rate']==v['r_frame_rate']=='25/1' and int(v['nb_frames'])==self.n
        assert v['time_base']=='1/25000' and int(v['duration_ts'])==self.n*1000
        assert a['codec_name']=='aac'and a['channels']==2 and int(a['sample_rate'])==RATE
        assert abs(float(a['duration'])-self.n/FPS)<.025 and abs(float(a['start_time']))<.001
        assert s['codec_name']=='mov_text'and not s['disposition']['default']and not s['disposition']['forced']
        assert s['tags']['language']=='zho'and len(rec['chapters'])==len(groups)
        for (f,title,_),c in zip(groups,rec['chapters']):
            assert c['tags']['title']==title and abs(float(c['start_time'])-f/FPS)<.001
        assert abs(float(rec['chapters'][-1]['end_time'])-self.n/FPS)<.001
        out=collect('-map','0:s:0','-f','srt').decode('utf-8').replace('\r','')
        assert out.strip()==subs.strip(),(out[:85],subs[:85])
        raw=np.frombuffer(collect('-map','0:a:0','-f','f32le'),dtype='<f').reshape(-1,2)
        peak=float(np.abs(raw).max())
        assert len(raw)>=self.n*STEP-1 and len(raw)<self.n*STEP+2049
        assert np.isfinite(raw).all()and .018<peak<1.
        rms=np.sqrt(np.mean(raw**2,axis=0))
        assert float(rms.min())>.004 and float(rms.max()/rms.min())<1.6
        del raw
        pts=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts','-of','csv=p=0',str(path)])
        seq=sorted(int(x.split(b',')[0])for x in pts.splitlines()if x.strip())
        assert seq==list(range(0,1000*self.n,1000))
        watch={1,self.n,*range(1,self.n+1,43)}
        for (f,*_),e in zip(groups,[u[0]for u in groups[1:]]+[self.n]):watch.update([f+1,(e+f)//2+1,e])
        if self.passes:watch.update(f for i in STOPS[1:4]for f in (i-10,i-1,i,i+1,i+10)if 1<=f<=self.n)
        w,h=self.size
        arg=['ffmpeg','-nostdin','-v','error','-xerror','-threads','2','-i',str(path),'-map','0:v:0',
             '-filter_threads','2','-vf','scale=in_color_matrix=bt709,format=bgr24','-threads','2','-f','rawvideo','-']
        sn=[];dark=0;repeated=0
        prev=None
        with subprocess.Popen(arg,stdout=subprocess.PIPE)as dec:
            for i in range(1,self.n+1):
                x=dec.stdout.read(w*h*3)
                if len(x)!=w*h*3:raise ValueError('bad frame '+str(i))
                image=np.frombuffer(x,dtype=np.uint8).reshape(h,w,3)
                thumb=cv.resize(image,(160,160),interpolation=cv.INTER_AREA)
                if thumb.std()<2.:dark+=1
                if prev is not None and np.array_equal(prev,thumb):repeated+=1
                prev=thumb
                if i in watch:
                    val=cv.PSNR(image,self.frame(i))
                    sn.append((val,i))
            assert not dec.stdout.read(1)
        print('review',min(sn),'dark',dark,'same',repeated,'audio',peak,flush=True)
        assert not dec.returncode and dark==0 and repeated==0 and min(sn)[0]>28.
        return dict(ffprobe=True,frames=self.n,seconds=self.n/FPS,rate=FPS,format='H.264 / YUV420P / BT.709 limited',
            width=w,height=h,chapters=len(groups),sampled_psnr=len(sn),min_psnr_dB=round(min(sn)[0],3),
            min_psnr_frame=min(sn)[1],decode_frames=self.n,uniform=dark,duplicate_thumbnails=repeated,
            audio_peak=round(peak,5),decoded_audio_rms_dBFS=[round(20*math.log10(y),3)for y in rms])


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('label',choices=['Lab','Lab-Passes','Lab-Full'])
    cli.add_argument('--first',type=int)
    args=cli.parse_args()
    cv.setNumThreads(1)
    Edition(args.label,args.first).encode()


if __name__=='__main__':main()
