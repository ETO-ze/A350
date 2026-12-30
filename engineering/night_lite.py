"""Optional low-bandwidth local print of the portrait film. No upload."""
from pathlib import Path
from .night_mp4 import optional_captions
import argparse,subprocess,hashlib,json,os,tempfile
from fractions import Fraction

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/release/Q26/Film'

def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-show_chapters',
                                               '-of','json',str(p)]))

def render(source,folder=OUT):
    p=Path(source)
    folder.mkdir(parents=True,exist_ok=True)
    out=folder/(p.stem+'-Small.mp4')
    meta=probe(p)
    vid=next(t for t in meta['streams']if t['codec_type']=='video')
    assert (vid['width'],vid['height'])==(1080,1440) and Fraction(vid['avg_frame_rate'])==25
    n=int(vid['nb_frames'])
    assert 0<n<=1719
    args=['ffmpeg','-nostdin','-loglevel','error','-y','-threads','2','-i',str(p),
          '-filter_threads','1','-vf','scale=540:720:flags=lanczos:in_range=tv:out_range=tv:in_color_matrix=bt709:out_color_matrix=bt709',
          '-map','0:v:0','-c:v','libx264','-b:v','975k','-preset','medium','-threads:v','2',
          '-maxrate','1720k','-bufsize','3300k','-g','75','-pix_fmt','yuv420p','-colorspace','bt709',
          '-color_primaries','bt709','-color_trc','bt709','-color_range','tv']
    with tempfile.TemporaryDirectory(dir=folder)as work:
        tmp=Path(work)/'mobile.mp4'
        args+=['-passlogfile',str(Path(work)/'rate')]
        subprocess.run(args+['-pass','1','-an','-sn','-f','null',os.devnull],check=True)
        subprocess.run(args+['-pass','2','-map','0:a:0','-map','0:s:0','-map_chapters','0',
           '-c:a','aac','-ar','48000','-b:a','96k','-c:s','copy','-disposition:s:0','0',
           '-movflags','+faststart',str(tmp)],check=True)
        optional_captions(tmp)
        read=probe(tmp)
        streams={t['codec_type']:t for t in read['streams']}
        v=streams['video']
        assert (v['width'],v['height'],v['color_space'],v['codec_name'],int(v['nb_frames']))==(540,720,'bt709','h264',n)
        assert Fraction(v['avg_frame_rate'])==25 and v['pix_fmt']=='yuv420p'
        assert streams['audio']['codec_name']=='aac' and int(streams['audio']['channels'])==2
        assert abs(float(streams['audio']['duration'])-n/25)<.042
        assert streams['subtitle']['codec_name']=='mov_text' and not streams['subtitle']['disposition']['default']
        assert len(read['chapters'])==len(meta['chapters'])
        for a,b in zip(read['chapters'],meta['chapters']):
            assert a['tags']['title']==b['tags']['title'] and abs(float(a['start_time'])-float(b['start_time']))<.002
        subprocess.run(['ffmpeg','-nostdin','-xerror','-v','error','-threads','2','-i',str(tmp),
                          '-map','0:v:0','-map','0:a:0','-f','null',os.devnull],check=True)
        assert tmp.stat().st_size<10_000_000,tmp.stat().st_size
        os.replace(tmp,out)
    record=dict(name=out.name,frames=n,bytes=out.stat().st_size,chapters=len(read['chapters']),
                sha256=hashlib.sha256(out.read_bytes()).hexdigest(),source=p.name,
                source_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    out.with_suffix('.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8',newline='\n')
    print(out.name,n,record['bytes'])

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path,nargs='?',default=ROOT/'simulation/A350-Lab.mp4')
    render(cli.parse_args().source)
