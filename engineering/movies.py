"""Decode each public edit, check its timing, subtitle cues and link to simulation data."""
import csv,hashlib,re
import cv2 as cv
import numpy as np
from a350.spec import ROOT
from a350.vision import write
SOURCE=ROOT/'simulation'
PROFILES={'Drive':(1920,1080,25,2725,'Drive.csv',26,26),
          'Beam':(1440,1080,25,850,'Beam.csv',12,16),
          'Y11':(1440,960,25,395,'Y11.csv',8,8),
          'cycle':(1600,900,30,1119,None,0,0),
          'studio':(1920,1080,25,1262,'edl.csv',21,21),
          'C6':(1440,1440,25,820,'C6.csv',15,15),
          'B99':(1800,1440,25,742,'B99.csv',8,12),
          'Wrist-Guides':(1600,900,25,700,'Wrist-Guides.csv',15,15),
          'Flip99':(1440,960,25,650,'Flip99.csv',13,13)}
def wms(s):
    a,b,c,d=map(int,re.split('[,:]',s))
    assert 0<=b<60 and 0<=c<60 and 0<=d<1000
    return ((a*60+b)*60+c)*1000+d
def cue(file,n,fps,expected):
    data=file.read_text(encoding='utf-8-sig').strip().split('\n\n')
    assert len(data)==expected
    last=0
    for j,x in enumerate(data,1):
        i,between,*lines=x.splitlines()
        a,b=map(wms,between.split(' --> '))
        assert j==int(i) and 1<=len(lines)<=2 and all(l.strip() for l in lines)
        assert last<=a<b<=n*1000/fps and (a*fps)%1000==(b*fps)%1000==0
        last=b
    return len(data)
def digest(file):
    with file.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def signal(f):
    """Ensure SPS and container both carry the intended limited-range BT.709.
    Some libavfilter builds drop primaries and transfer tags set on output.
    Compare unmodified YUV samples for all decoded frames after remux.
    """
    import json,subprocess
    f=f.resolve()
    def inspect(p):
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(p)]))
        v,=info['streams']
        assert v['color_space']=='bt709'and v['color_range']=='tv'and v['codec_name']=='h264'
        return all(v.get(k)=='bt709'for k in ('color_primaries','color_transfer'))
    if inspect(f):return
    out=f.with_name(f.stem+'.709.mp4')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(f),'-map','0:v:0','-c:v','copy',
        '-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',
        '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(out)],check=True)
    assert inspect(out)
    def decoded(p):
        return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-threads','3','-i',str(p),'-map','0:v:0',
            '-fps_mode','passthrough','-pix_fmt','yuv420p','-threads','1','-f','streamhash','-hash','sha256','-'])
    a=decoded(f)
    assert b'SHA256='in a and decoded(out)==a
    print('verified unmodified decoded YUV',f.name,a.decode().strip(),flush=True)
    out.replace(f)
def verify(k,path=None):
    w,h,fps,n,edit,shots,subs=PROFILES[k]
    f=path or SOURCE/('A350-'+k+'.mp4')
    player=cv.VideoCapture(str(f))
    assert player.isOpened(),f
    try:
        props=[cv.CAP_PROP_FRAME_WIDTH,cv.CAP_PROP_FRAME_HEIGHT,cv.CAP_PROP_FPS,cv.CAP_PROP_FRAME_COUNT]
        found=[player.get(a)for a in props]
        assert np.allclose(found,(w,h,fps,n),rtol=0,atol=1e-5),(f,found)
        std=[];size=(h,w,3);delta=[]
        before=None
        while True:
            ok,frame=player.read()
            if not ok:break
            assert frame.shape==size
            thumb=cv.cvtColor(cv.resize(frame,(160,128),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
            std.append(float(thumb.std()))
            if before is not None:delta.append(cv.absdiff(thumb,before).mean().item())
            before=thumb
        assert len(std)==n and min(std)>5.0,(len(std),min(std))
        if k not in ('Beam','Wrist-Guides','Flip99'):assert np.median(delta)>.025,(k,np.median(delta))
    finally:
        player.release()
    result=dict(name=f.name,resolution=[w,h],fps=fps,decoded=n,seconds=n/fps,
                min_sample_stddev=round(min(std),3),median_consecutive_diff=round(float(np.median(delta)),4),sha256=digest(f))
    if edit:
        sub=SOURCE/('A350-'+k+'.zh.srt')
        result.update(cues=cue(sub,n,fps,subs),subtitle_sha256=digest(sub))
        table=SOURCE/'data'/edit
        with table.open(encoding='utf-8-sig')as s:rows=list(csv.DictReader(s))
        assert len(rows)==n and len(set(x['shot']for x in rows))==shots
        result.update(shots=shots,timeline_sha256=digest(table))
        if k=='Beam':
            from .beam_movie import timeline,captions
            _,refs,key=timeline(table)
            assert sub.read_text(encoding='utf-8')==captions()
            moving=np.diff(refs)>0
            assert int(moving.sum())==425
            transition=float(np.median(np.asarray(delta)[moving]))
            hold=float(np.max(np.asarray(delta)[~moving]))
            assert transition>.025 and hold<1.,(transition,hold)
            result.update(blend_sha256=key,rendered_states=len(set(refs)),
                          median_transition_diff=round(transition,4),max_held_frame_diff=round(hold,4))
        if k=='Drive':
            from blender.drive_story import TAKES,shot
            from .drive_movie import TEXT
            timing=sub.read_text(encoding='utf-8').strip().split('\n\n')
            with (SOURCE/'data'/'cycle.csv').open(encoding='utf-8-sig')as s:cycle=list(csv.DictReader(s))
            for i,r in enumerate(rows):
                t=4*i;j,e=shot(t)
                assert (int(r['frame']),int(r['blend_frame']),float(r['film_s']),int(r['tick']))==(i,i+1,i/fps,t)
                assert (int(r['shot']),r['camera'])==(j+1,TAKES[j][1])
                assert all(r[k]==cycle[t][k]for k in ('action','tool','carried'))
                a,b=map(wms,timing[j].splitlines()[1].split(' --> '))
                assert (a,b)==(TAKES[j][0]*10,e*10)and a<=t*10<b and timing[j].splitlines()[2]==TEXT[j]
            result.update(blend_sha256=digest(ROOT/'blender'/'A350-Drive.blend'))
        if k=='Y11':
            times=[tuple(map(wms,t.splitlines()[1].split(' --> ')))for t in
                   sub.read_text(encoding='utf-8-sig').strip().split('\n\n')]
            starts=[0,29,80,130,191,235,303,344,n]
            assert times==[(a*40,b*40)for a,b in zip(starts,starts[1:])]
            for i,r in enumerate(rows):
                assert (int(r['frame']),int(r['blend_frame']),float(r['film_s']))==(i,i+1,i/fps)
                start,end=times[int(r['shot'])-1]
                src=int(r['pose_frame'])
                assert start<=i*40<end and start<=(src-1)*40<=i*40
                assert r['camera']==rows[src-1]['camera'] and int(rows[src-1]['pose_frame'])==src
            result.update(rendered_states=len({r['pose_frame']for r in rows}))
        if k in ('Wrist-Guides','Flip99'):
            if k=='Wrist-Guides':
                from .wg_movie import inspect
            else:
                from .flip_movie import inspect
            result.update(inspect(f))
            moving=np.diff([int(r['image_frame'])for r in rows])>0
            assert int(moving.sum())+1==result['rendered_states']
            transition=float(np.median(np.asarray(delta)[moving]))
            hold=float(np.max(np.asarray(delta)[~moving]))
            assert transition>.025 and hold<1., (transition,hold)
            result.update(median_transition_diff=round(transition,4),max_held_frame_diff=round(hold,4))
        if k=='C6':
            timing=sub.read_text(encoding='utf-8-sig').strip().split('\n\n')
            for i,x in enumerate(rows):
                assert (int(x['frame']),int(x['blend_frame']),float(x['film_s']))==(i,i+1,i/fps)
                # The camera pull-back is sized against 0.396 of frame
                # plus a 0.038 upward offset in blender/c6_motion.py.
                assert float(x['margin'])>=.5-.396-.038-1.e-6 and float(x['width_mm'])>0
                assert abs(sum(float(x['back_'+axis])**2 for axis in 'xyz')-1.)<1.e-5
                j=int(x['shot'])
                a,b=map(wms,timing[j-1].splitlines()[1].split(' --> '))
                assert a<=1000*i/fps<b,(i,j,a,b)
            result.update(min_frame_margin_pct=round(100*min(float(x['margin'])for x in rows),4))
        if k=='B99':
            from collections import Counter
            assert [int(x['frame'])for x in rows]==list(range(n))
            assert [float(x['film_s'])for x in rows]==[i/fps for i in range(n)]
            assert Counter(int(r['shot'])for r in rows)==dict(enumerate([250,52,52,82,54,100,80,72],1))
            assert all(not x['motion_s']for x in rows[:354])
            assert np.allclose(
                [float(x['motion_s'])for x in rows[354:]],np.arange(2944,4493,4)/100,atol=1e-5,rtol=0)
            with (SOURCE/'data'/'cycle.csv').open(encoding='utf-8-sig')as s:cycle=list(csv.DictReader(s))
            milestones={354:'pre_pick',428:'close',451:'test_lift',526:'place_arc',623:'place',657:'unload',664:'release',674:'depart'}
            for p,event in milestones.items():
                t=round(100*float(rows[p]['motion_s']))
                assert cycle[t]['action']==event,(p,t,event,cycle[t])
                assert cycle[t]['tool']=='T1'
    print(f.name,n,'frames',result['sha256'],flush=True)
    return result
def main():
    cv.setNumThreads(2)
    write(ROOT/'verification'/'Movies.json',[verify(k)for k in PROFILES])
if __name__=='__main__':main()
