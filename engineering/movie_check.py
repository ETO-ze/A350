"""Compare each encoded Drive/Beam frame with its own Cycles PNG.
Use FFmpeg's tagged colour conversion for decoding, then OpenCV area sampling
on both sides. Keep the full-resolution PSNR as well as the reduced comparison.
"""
import json,hashlib,csv,math,sys,subprocess,contextlib
from pathlib import Path
import cv2 as cv
import numpy as np
from .movies import PROFILES,digest,SOURCE,ROOT

def probe(file,w,h,fps,n):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(file)]))
    v,=info['streams']
    assert (v['width'],v['height'],int(v['nb_frames']))==(w,h,n)
    assert v['codec_name']=='h264'and v['pix_fmt']=='yuv420p'
    assert all(v[a]=='bt709'for a in ('color_primaries','color_space','color_transfer'))
    assert v['avg_frame_rate']==v['r_frame_rate']==str(fps)+'/1'
    assert float(v['start_time'])==0 and abs(float(v['duration'])-n/fps)<.00001
    assert abs(float(info['format']['duration'])-n/fps)<.00001
    with file.open('rb')as s:
        data=s.read(1024*128)
        assert 0<data.find(b'moov') and (data.find(b'mdat')==-1 or data.find(b'moov')<data.find(b'mdat'))
    return dict(bytes=file.stat().st_size,sha256=digest(file),codec='H.264, yuv420p, BT.709',rate_kbps=round(int(v['bit_rate'])/1000,2))

def scores(v):
    def stats(x):
        a=np.asarray(x)
        return {'minimum_db':round(float(a.min()),4),'worst_frame':int(np.argmin(a))+1,
                'median_db':round(float(np.median(a)),4),'p05_db':round(float(np.percentile(a,5)),4)}
    return {'rgb':stats([i[0]for i in v]),'rgb_1_8':stats([i[1]for i in v])}

def run(key):
    cv.setNumThreads(1)
    w,h,fps,n,csvname,_,_=PROFILES[key]
    blend=ROOT/'blender'/('A350-'+key+'.blend')
    stamp=digest(blend)
    stage=ROOT/'build'/'blender'/(key.lower()+'-'+stamp[:12])
    with (SOURCE/'data'/csvname).open(encoding='utf-8-sig')as f:rows=list(csv.DictReader(f))
    assert len(rows)==n and key in ('Drive','Beam')
    refs=[int(r.get('pose_frame',r['blend_frame']))for r in rows]
    pictures=[(stage/f'{k:04d}.png')for k in refs]
    assert len(set(refs))==(2725 if key=='Drive'else 426)
    inputs={'repository':SOURCE/('A350-'+key+'.mp4')}
    if (stage/'master.mp4').exists():inputs['master']=stage/'master.mp4'
    recorded={tag:{**probe(f,w,h,fps,n),'frames':n}for tag,f in inputs.items()}
    data={tag:[]for tag in inputs};first=None
    bytes_count=w*h*3;size=(w//8,h//8)
    collapse=lambda f:cv.resize(f,size,interpolation=cv.INTER_AREA)
    source=hashlib.sha256()
    with contextlib.ExitStack()as stack:
        players={}
        for tag,file in inputs.items():
            cmd=['ffmpeg','-v','error','-nostdin','-threads','2','-i',str(file),
                 '-filter_threads','1','-vf','scale=in_color_matrix=bt709','-pix_fmt','bgr24','-fps_mode','passthrough',
                 '-f','rawvideo','pipe:1']
            players[tag]=stack.enter_context(subprocess.Popen(cmd,stdout=subprocess.PIPE,bufsize=bytes_count*2))
        try:
            for j,img in enumerate(pictures,1):
                if img!=first:
                    png=img.read_bytes()
                    bgr=cv.imdecode(np.frombuffer(png,'uint8'),cv.IMREAD_COLOR)
                    assert bgr.shape==(h,w,3)
                    ref=collapse(bgr)
                    crc=hashlib.sha256(png).digest()
                    first=img
                source.update(crc)
                for tag,player in players.items():
                    dst=player.stdout.read(bytes_count)
                    assert len(dst)==bytes_count,(j,len(dst))
                    frame=np.frombuffer(dst,dtype='uint8').reshape(h,w,3)
                    result=(cv.PSNR(frame,bgr),cv.PSNR(collapse(frame),ref))
                    data[tag].append(result)
                if j%250==0:print(key,j,n,[round(o[-1][1],1)for o in data.values()],flush=True)
            for p in players.values():
                assert p.stdout.read(1)==b''and p.wait()==0
        finally:
            for p in players.values():
                if p.poll() is None:p.kill()
    for tag,s in data.items():
        assert len(s)==n
        sug=scores(s);recorded[tag].update(sug)
        assert sug['rgb_1_8']['minimum_db']>32 and sug['rgb']['minimum_db']>24,(tag,sug)
    facts=dict(film=key,scene_sha256=stamp,timeline_sha256=digest(SOURCE/'data'/csvname),
        sources=len(set(refs)),frames=n,sequence_sha256=source.hexdigest(),
        basis='For each displayed frame, hash its PNG, concatenate the binary digests in timeline order, SHA-256. Full and 1/8 dimensions compare decoded 8-bit BGR against corresponding PNG. One-based frame indices. Digital image comparison only.',
        results=recorded)
    (ROOT/'verification'/(key+'Movie.json')).write_text(json.dumps(facts,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
    print(key,recorded)
if __name__=='__main__':
    for name in sys.argv[1:] or ('Drive','Beam'):run(name)
