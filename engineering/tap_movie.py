"""Encode only frames rendered from the checked Blender scene. SRT timings follow its camera markers."""
import json,csv,subprocess
from .movies import SOURCE,digest,verify
from a350.spec import ROOT
TEXT=('H 靠定位柱，L 在另一槽。','两只锁紧螺母从下方入座。','对准定位柱落盖，再放平垫。',
      '放入两颗 M3，分次预紧。','两侧交替旋入，检查上下出口。','两边贴合后复查护套，避免夹线。',
      '放入动力线和 M1 支线，再合 K03。','装其余主线和 K18，冷态复测。')
def stamp(i):
    ms=i*40
    return f'00:00:{ms//1000:02},{ms%1000:03}'
def main():
    target=SOURCE/'A350-Y11.mp4'
    blend=ROOT/'blender'/'A350-Y11.blend';key=digest(blend)
    assert json.loads(blend.with_name('A350-Y11-Checks.json').read_bytes())['sha256']==key
    frames=ROOT/'build'/'blender'/('tap-'+key[:12])
    with (SOURCE/'data'/'Y11.csv').open(encoding='utf-8-sig')as f:timeline=list(csv.DictReader(f))
    assert len(timeline)==395
    srt=[]
    for i,t in enumerate(TEXT,1):
        z=[int(r['frame'])for r in timeline if int(r['shot'])==i]
        assert z==list(range(z[0],z[-1]+1))
        srt.append(f'{i}\n{stamp(z[0])} --> {stamp(z[-1]+1)}\n{t}\n')
    target.with_suffix('.zh.srt').write_text('\n'.join(srt),encoding='utf-8',newline='\n')
    package=frames/'output.mp4'
    # One PNG per distinct object / camera state. Repeat only static poses.
    args=['ffmpeg','-nostdin','-loglevel','error','-y','-f','image2pipe','-framerate','25',
          '-c:v','png','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p',
          '-threads','5','-c:v','libx264','-preset','slow','-crf','16','-movflags','+faststart',
          '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709',str(package)]
    with subprocess.Popen(args,stdin=subprocess.PIPE)as proc:
        for r in timeline:proc.stdin.write((frames/('%04d.png'%int(r['pose_frame']))).read_bytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError('ffmpeg')
    result=verify('Y11',package)
    print(result)
    target.write_bytes(package.read_bytes())
if __name__=='__main__':main()
