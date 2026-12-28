"""Check both encodes and make optional Chinese chapter captions."""
from pathlib import Path
from itertools import groupby
from hashlib import sha256
import csv,json,math,re
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'simulation';DATA=D/'data'
def stamp(t):
    n=round(t*1000)
    return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
def decode(file,w,h,fps,n):
    cap=cv2.VideoCapture(str(file))
    assert cap.isOpened()
    assert int(cap.get(3))==w and int(cap.get(4))==h and abs(cap.get(5)-fps)<.01
    i=0;lowest=256.
    while True:
        ok,p=cap.read()
        if not ok:break
        assert p.shape==(h,w,3)
        lowest=min(lowest,float(p[::16,::16].std()));i+=1
    cap.release()
    assert i==n and lowest>7.,(file,i,n,lowest)
    return dict(name=file.name,resolution=[w,h],fps=fps,decoded=i,seconds=round(i/fps,4),min_sample_stddev=round(lowest,3),
                sha256=sha256(file.read_bytes()).hexdigest())
def main():
    with (DATA/'edl.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    assert all(int(r['frame'])==i and float(r['film_s'])==i/25 for i,r in enumerate(rows))
    groups=[list(g)for k,g in groupby(rows,key=lambda r:r['shot'])]
    assert len(groups)==21
    lines=[];shots=[]
    for i,g in enumerate(groups):
        a,b=g[0],g[-1];p=int(a['frame'])/25;q=(1+int(b['frame']))/25
        assert int(a['shot'])==i+1 and g[0]['scene']==g[-1]['scene']
        lines.extend([str(i+1),stamp(p)+' --> '+stamp(q),a['scene'],''])
        shots.append([a['shot'],a['scene'],a['frame'],b['frame'],p,q,a['motion_s'],b['motion_s']])
    (D/'A350-studio.zh.srt').write_text('\n'.join(lines),encoding='utf-8-sig',newline='\n')
    with (DATA/'shots.csv').open('w',encoding='utf-8-sig',newline='')as f:
        csv.writer(f,lineterminator='\n').writerows([['shot','scene','frame_first','frame_last','video_in','video_out','motion_first','motion_last'],*shots])
    view=(D/'movie.cjs').read_text(encoding='utf8')
    seq=[(int(a),int(z))for a,z in re.findall(r"^\s*\[(\d+),(\d+),'",view,re.M)]
    assert len(seq)==15 and all(a[1]==b[0] for a,b in zip(seq,seq[1:]))
    assert seq[0][0]==0 and seq[-1][1]==10896
    total=sum(math.ceil((b-a)/10)for a,b in seq)+29
    output=[decode(D/'A350-cycle.mp4',1600,900,30,total),decode(D/'A350-studio.mp4',1920,1080,25,len(rows))]
    # The master report now covers every film, keep this legacy pair in the build directory.
    path=ROOT/'build'/'simulation'
    path.mkdir(parents=True,exist_ok=True)
    (path/'StudioPair.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf8',newline='\n')
    print([(r['name'],r['decoded'],r['seconds'])for r in output])
if __name__=='__main__':main()
