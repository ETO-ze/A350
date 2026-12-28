"""Package lossless video copies with selectable Chinese captions and chapters.
Run from the repository with FFmpeg and ffprobe on PATH. Prefer checked masters
for Drive and studio if present. No Blender render or external service needed.
"""
from pathlib import Path
import argparse,json,subprocess
from .movies import digest,SOURCE,ROOT,wms,PROFILES

OUT=ROOT/'build'/'release'/'Films'
DRIVE='整站 回转束 前往左座 肩部夹座 接近T1 主盘对接 锁定试提 接近六槽盒 对准提手 钩爪试提 搬运六槽盒 放盒 张爪退回 停放T1 空腕退出 腰部线束 前往右座 对接T2 吸具离座 腕部支路 真空试提 搬运薄片 放片 吸具返回 停放T2 回到观察位'.split()
BEAM='准备 支点 对照件 安放六槽盒 对称装料 合盖 对角紧固 提手横梁 复查 称量X正向 称量X反向 称量Y正向 称量Y反向 核对零点 小托片 适用范围'.split()
TITLES={'Drive':'Drive 六轴分拣与换工具','Beam':'C6 离机装料和四向称量','Y11':'底座分线与合盖',
        'C6':'带盖托盒与提手','B99':'电路板装框与搬运','studio':'早期工作站剪辑'}
def captions(txt):
    lines=txt.removeprefix('\ufeff').strip().replace('\r\n','\n').split('\n\n')
    cues=[]
    for i,line in enumerate(lines,1):
        j,t,*body=line.splitlines()
        assert i==int(j)
        a,b=map(wms,t.split(' --> '))
        assert 0<=a<b and any(body)
        cues.append((a,b,'\n'.join(body)))
    return cues

def checked(source,name):
    if name=='Drive':
        cfg=json.loads((ROOT/'verification'/'DriveMovie.json').read_bytes())
        file=ROOT/'build'/'blender'/('drive-'+cfg['scene_sha256'][:12])/'master.mp4'
        if file.exists()and 'master'in cfg['results']:
            assert digest(file)==cfg['results']['master']['sha256']
            return file
    if name=='studio':
        file=ROOT/'build'/'A350-studio-master.mp4'
        if file.is_file():
            assert digest(file)=='0bc47fd0965e6e14bb1c0bb4b487f5d737ba0f5d9ec06432307d030b1ffe962a'
            return file
    return source

def packets(path):
    h=subprocess.check_output(['ffmpeg','-loglevel','error','-nostdin','-i',str(path),'-map','0:v:0',
        '-c:v','copy','-f','streamhash','-hash','sha256','pipe:1'])
    assert b'SHA256='in h
    return h.decode().strip().split('=')[-1]

def export(name,prefer=True):
    OUT.mkdir(exist_ok=True,parents=True)
    w,h,rate,count,_,shots,nsub=PROFILES[name]
    video=SOURCE/('A350-'+name+'.mp4')
    source=checked(video,name)if prefer else video
    labels=SOURCE/('A350-'+name+'.zh.srt')
    report,=[r for r in json.loads((ROOT/'verification'/'Movies.json').read_bytes())if r['name']==video.name]
    assert digest(labels)==report['subtitle_sha256'] and digest(video)==report['sha256']
    cues=captions(labels.read_text(encoding='utf-8-sig'))
    titles={'Drive':DRIVE,'Beam':BEAM}.get(name,[c[2].splitlines()[0].rstrip('。')for c in cues])
    assert len(titles)==len(cues)==nsub and cues[0][0]==0
    end=round(count*1000/rate)
    meta=[';FFMETADATA1','title=A350    /    '+TITLES[name],'artist=ETO-ze    /    A350',
          'comment=离线几何模拟，位置、节拍和接合信号为设计值。']
    chapters=[]
    for j,((a,b,txt),title)in enumerate(zip(cues,titles),1):
        next_frame=cues[j][0]if j<len(cues)else end
        assert b<=next_frame and not any(x in title for x in ('=',';','#','\\','\n'))
        label=f'{j:02}  {title}'
        meta+=['[CHAPTER]','TIMEBASE=1/1000','START='+str(a),'END='+str(next_frame),'title='+label]
        chapters.append((a,next_frame,label))
    info=OUT/(name+'.ffmeta');output=OUT/('A350-'+name+'-zh.mp4')
    info.write_text('\n'.join(meta)+'\n',encoding='utf8',newline='\n')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(source),'-i',str(labels),
         '-f','ffmetadata','-i',str(info),'-map','0:v:0','-map','1:s:0','-map_metadata','2','-map_chapters','2',
         '-c:v','copy','-c:s','mov_text','-metadata:s:s:0','language=zho','-metadata:s:s:0','handler_name=简体中文',
         '-disposition:s:0','default','-movflags','+faststart',str(output)],check=True)
    chk=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_chapters','-show_streams','-of','json',str(output)]))
    actual=[(round(float(r['start_time'])*1000),round(float(r['end_time'])*1000),r['tags']['title'])for r in chk['chapters']]
    assert actual==chapters,(actual,chapters)
    v,=[s for s in chk['streams']if s['codec_type']=='video']
    st,=[s for s in chk['streams']if s['codec_type']=='subtitle']
    assert (v['width'],v['height'],int(v['nb_frames']))==(w,h,count)and st['tags']['language']=='zho'
    assert st['codec_name']=='mov_text'and st['disposition']['default']
    decoded=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(output),'-map','0:s:0','-f','srt','pipe:1']).decode('utf8')
    actual=captions(decoded)
    assert actual==cues,(name,[i for i,j in zip(actual,cues)if i!=j][:2])
    sig=packets(source)
    assert packets(output)==sig
    print(name,len(chapters),count,'OK',output.stat().st_size,flush=True)
    return dict(file=output.name,source_sha256=digest(source),master=source!=video,chapters=len(chapters),subtitle_cues=len(cues),
                subtitle='mov_text / zho',frames=count,video_packets_sha256=sig,bytes=output.stat().st_size,sha256=digest(output))
def run(allow):
    info=[export(n,allow)for n in TITLES]
    (OUT/'Films.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review',action='store_true',help='use only repository films and save to Films-review')
    args=parser.parse_args()
    if args.review:OUT=OUT.with_name('Films-review')
    run(not args.review)
