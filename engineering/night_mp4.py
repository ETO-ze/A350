"""MP4 subtitle track flags shared by local film exports."""
import json,subprocess

def optional_captions(path):
    """Disable the one text track by default in our newly muxed MP4 only.

    Some mov muxers enable the single subtitle even with disposition=0.
    Walk the standard box tree, resolve the text track by stream ID,
    and preserve lengths, edit lists, chapter tracks and all sample bytes.
    """
    check=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
    subs,=[s for s in check['streams']if s['codec_name']=='mov_text']
    if not subs['disposition']['default']:return
    target=int(subs['id'],0)
    with path.open('r+b')as f:
        def boxes(pos,end,name):
            while pos<end:
                f.seek(pos);h=f.read(8);assert len(h)==8
                n=int.from_bytes(h[:4],'big');extra=8
                if n==1:
                    n=int.from_bytes(f.read(8),'big');extra=16
                if not n:n=end-pos
                assert extra<=n<=end-pos
                if h[4:]==name:yield pos+extra,pos+n
                pos+=n
        (a,b),=boxes(0,path.stat().st_size,b'moov')
        found=[]
        for start,end in boxes(a,b,b'trak'):
            (pos,stop),=boxes(start,end,b'tkhd')
            f.seek(pos);v=f.read(24)
            assert stop-pos>=24 and v[0]in (0,1)
            j=12+v[0]*8
            if int.from_bytes(v[j:j+4],'big')==target:found.append((pos+3,v[3]))
        (p,bits),=found
        assert bits&1
        f.seek(p);f.write(bytes([bits&254]))
