"""Encode chaptered, 25 fps Cycles edits and verify decoded time, colour and subtitles."""
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import subprocess

import cv2 as cv
import numpy as np

from .movies import digest, signal


@dataclass(frozen=True)
class Film:
    dest: Path
    report: Path
    table: Path
    sub: Path
    size: tuple[int,int]
    count: int
    cues: list | tuple
    shots: tuple | list


def stamp(frame):
    return f'00:00:{frame//25:02d},{frame%25*40:03d}'


def probe(path, film, script):
    w,h = film.size
    starts = [s[1] for s in film.shots]+[film.count+1]
    assert starts[0]==1 and sorted(set(starts))==starts and len(starts)==len(film.cues)+1
    raw = subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_chapters','-of','json',str(path)])
    info = json.loads(raw)
    v, = [s for s in info['streams'] if s['codec_type']=='video']
    sub, = [s for s in info['streams'] if s['codec_type']=='subtitle']
    assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['r_frame_rate'])==('h264',w,h,'yuv420p','25/1')
    assert all(v.get(k)=='bt709' for k in ('color_space','color_transfer','color_primaries')) and v.get('color_range')=='tv', v
    assert v['nb_frames']==str(film.count) and float(v['duration'])==film.count/25
    assert sub['codec_name']=='mov_text' and sub['disposition']['default']==1 and sub['tags']['language']=='zho'
    back = subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:s:0','-f','srt','-']).decode('utf8').replace('\r','')
    assert back.strip()==script.strip(),(back,script)
    assert len(info['chapters'])==len(film.cues)
    for start,end,ch,(title,_) in zip(starts,starts[1:],info['chapters'],film.cues):
        assert float(ch['start_time'])==(start-1)/25 and float(ch['end_time'])==(end-1)/25 and ch['tags']['title']==title
    ff=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time',
                                '-of','json',str(path)])
    assert [float(r['best_effort_timestamp_time']) for r in json.loads(ff)['frames']]==[i/25 for i in range(film.count)]
    return dict(chapters=len(film.cues),embedded_subtitle='zho',bt709=True)


def compare(out,seq,rows,film):
    """Decode BT.709 to BGR and compare every picture to the actual Cycles source frame."""
    args = ['ffmpeg','-v','error','-threads','3','-i',str(out),'-map','0:v:0','-vf',
            'scale=in_color_matrix=bt709,format=bgr24','-threads','3','-f','rawvideo','-']
    w,h = film.size
    quality = []
    last, ref = 0, None
    with subprocess.Popen(args,stdout=subprocess.PIPE) as decode:
        for row in rows:
            n = int(row['image_frame'])
            if last!=n:
                ref = cv.imread(str(seq/f'{n:04d}.png'),cv.IMREAD_COLOR)
                last = n
            buf = decode.stdout.read(w*h*3)
            got = np.frombuffer(buf,dtype=np.uint8).reshape((h,w,3))
            quality.append(cv.PSNR(got,ref))
        assert decode.stdout.read()==b'' and decode.wait()==0
    stats = dict(frames=len(quality),worst_psnr_db=round(min(quality),3),
                 mean_psnr_db=round(float(np.mean(quality)),3),worst_blend_frame=int(np.argmin(quality))+1)
    print(stats,flush=True)
    assert len(quality)==film.count and min(quality)>30 and np.mean(quality)>33
    return stats


def encode(seq,rows,film,inspect):
    w,h = film.size
    assert len(rows)==film.count
    out=seq/film.dest.name
    video=seq/'video.mp4'
    args=['ffmpeg','-nostdin','-v','error','-y','-f','image2pipe','-framerate','25','-threads','2',
          '-vcodec','png','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p',
          '-filter_threads','3','-threads','4','-c:v','libx264','-preset','medium','-crf','15',
          '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
          '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709','-video_track_timescale','25000',
          '-force_key_frames',','.join(str((s[1]-1)/25) for s in film.shots),str(video)]
    last,buf = 0, None
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for r in rows:
            k=int(r['image_frame'])
            if k!=last:
                buf = (seq/f'{k:04d}.png').read_bytes()
                last = k
                assert buf.startswith(b'\x89PNG\r\n') and buf.endswith(b'IEND\xaeB\x60\x82')
            proc.stdin.write(buf)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('ffmpeg failed to encode frames')
    signal(video)
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(video),'-i',str(film.sub),
        '-f','ffmetadata','-i',str(seq/'chapters.txt'),'-map','0:v:0','-map','1:s:0','-map_metadata','2',
        '-map_chapters','2','-c:v','copy','-c:s','mov_text','-metadata:s:s:0','language=zho',
        '-metadata:s:s:0','handler_name=简体中文','-disposition:s:0','default','-movflags','+faststart',
        '-video_track_timescale','25000',str(out)],check=True)
    print(inspect(out),flush=True)
    stats = compare(out,seq,rows,film)
    assert out.stat().st_size < 70*1024**2
    shutil.copyfile(out,film.dest)
    stats.update(sha256=digest(film.dest),timeline=digest(film.table),subtitle=digest(film.sub),
                 metric=f'Each decoded 8-bit BGR frame (limited BT.709 -> RGB) vs its {w}x{h} Cycles PNG.')
    film.report.write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8',newline='\n')
