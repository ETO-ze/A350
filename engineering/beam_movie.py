"""Index and encode the A350 off-machine jig movie. No interpolation between poses."""
from pathlib import Path
import json,csv,subprocess,itertools,re,sys
from .movies import SOURCE,digest,verify,signal
from a350.spec import ROOT
SRT=SOURCE/'A350-Beam.zh.srt'
TABLE=SOURCE/'data'/'Beam.csv'
CUES=[
    (1,'A350  ·  装料和离机称量'),
    (39,'左侧两脚落在定高座，右脚对准秤盘中心。'),
    (89,'先核空桥、座和参考件。'),
    (124,'装料时换到桌上底托，沿两根导柱放盒。'),
    (158,'调重窝向上，从中间两槽开始。'),
    (211,'再向两边成对装，合盖前清点。'),
    (262,'透明盖沿导柱落下。'),
    (302,'先固定对角 2 和 3。导柱逐一换成螺钉。'),
    (381,'收齐两根导柱，再装提手横梁。'),
    (423,'检查四角贴合。'),
    (452,'回到秤上，记录 X+。取走托具再抬空座。'),
    (541,'空座翻向后落稳，复放托具，记录 X−。'),
    (630,'换到 Y+。每个方向分别记录空座和总示值。'),
    (719,'同样记录 Y−，复查零点和重复性。'),
    (770,'小托片使用 GB3 窄座。'),
    (810,'离线装配示意  ·  尚无实物称量数据')]
def stamp(t):
    s,m=divmod((t-1)*40,1000)
    return f'00:00:{s:02},{m:03}'
def captions():
    return '\n'.join(f'{j}\n{stamp(f)} --> {stamp(stop)}\n{desc}\n'
        for j,((f,desc),stop)in enumerate(zip(CUES,[v[0]for v in CUES[1:]]+[851]),1))
def timeline(file,render=False):
    scene=json.loads((ROOT/'mechanical'/'Beam'/'Blender.json').read_bytes())
    assert scene['frames']==850 and scene['rate']==25 and len(scene['cameras'])==12
    with file.open(encoding='utf-8-sig',newline='')as s:rows=list(csv.DictReader(s))
    assert len(rows)==850
    groups=[(cam,len(list(part)))for cam,part in itertools.groupby(rows,key=lambda x:x['camera'])]
    assert groups==[(c,v['count'])for c,v in scene['cameras'].items()]
    cameras=list(scene['cameras'])
    last=None;poses=[]
    for i,r in enumerate(rows):
        h=r['render_state']
        assert re.fullmatch('[a-f0-9]{64}',h)
        assert (int(r['frame']),int(r['blend_frame']),float(r['film_s']))==(i,i+1,i/25)
        assert cameras[int(r['shot'])-1]==r['camera']and int(r['shot'])>=1
        if h!=last:reference=i+1
        assert int(r['pose_frame'])==reference and r['camera']==rows[reference-1]['camera']
        last=h
        poses.append(reference)
    assert len(set(poses))==426 and len({r['render_state']for r in rows})<=426
    assert all(rows[t-1]['camera']=='Open'for t in [166,194,223,258])
    assert all(rows[t-1]['camera']=='Weigh'for t in [464,553,642,731])
    assert rows[787]['camera']=='Small'
    key=digest(ROOT/'blender'/scene['scene'])
    assert key==scene['sha256']
    path=ROOT/'build'/'blender'/('beam-'+key[:12])
    if render:
        assert file.read_bytes()==(path/'timing.csv').read_bytes()
    return path,poses,key
def script():
    key=digest(ROOT/'blender'/'A350-Beam.blend')
    f=ROOT/'build'/'blender'/('beam-'+key[:12])/'timing.csv'
    timeline(f,True)
    TABLE.write_bytes(f.read_bytes())
    SRT.write_text(captions(),encoding='utf8',newline='\n')
def encode():
    dest,poses,_=timeline(TABLE,True)
    out=dest/'encode.mp4'
    assert all((dest/f'{k:04d}.png').stat().st_size>64000 for k in set(poses))
    args=['ffmpeg','-loglevel','error','-y','-f','image2pipe','-c:v','png','-framerate','25',
        '-i','pipe:0','-frames:v','850','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p',
        '-threads','5','-c:v','libx264','-preset','slow','-crf','15','-movflags','+faststart',
        '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709',
        '-metadata','title=A350 | C6 loading and reversal gauge | simulated',str(out)]
    with subprocess.Popen(args,stdin=subprocess.PIPE)as proc:
        last=None
        for f in poses:
            if f!=last:frame=(dest/f'{f:04d}.png').read_bytes()
            proc.stdin.write(frame)
            last=f
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('ffmpeg did not finish')
    signal(out)
    report=verify('Beam',out)
    assert out.stat().st_size<80*1024**2
    print(report)
    (SOURCE/'A350-Beam.mp4').write_bytes(out.read_bytes())
if __name__=='__main__':
    script()
    if 'encode'in sys.argv:encode()
