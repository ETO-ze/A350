"""A350 Drive. The full job, without retiming, from the Blender frame sequence."""
import json,csv,subprocess
from .movies import SOURCE,digest,verify,signal
from a350.spec import ROOT
from blender.drive_story import TAKES,END,FPS,shot
TEXT=[
    'A350 六轴分拣工位   ·   离线仿真',
    '空腕翻转，观察第四轴上方的分线夹和活动余量。',
    '底座转向左侧工具座，腕部保持在接近高度上方。',
    '第二轴上方的线夹随底座回转。蓝白两芯是 CAN 支线。',
    '空腕移到 T1 工具座正上方，沿竖直方向靠近。',
    '主盘和钩指工具同轴接近。M01 仅示意轴线和占位。',
    '模拟接合、核对工具号，并试提离座。',
    '转向六槽盒上方，腕部回环随第六轴收放。',
    '钩指张开，沿盖板中央的金色提耳下降。',
    '两指合拢，先试提，再将六槽盒带离托座。',
    'T1 搬运有盖六槽盒。盒内装载量需在合盖前核对。',
    '盒底落到左侧定位座，卸载后张开钩指。',
    '钩指竖直离开，收拢，再返回 T1 工具座。',
    '将 T1 放回座内，模拟到位确认和解锁。',
    '空腕退出，工具留在座内。',
    '底座回转。台面的固定段不动，上方回环改变形状。',
    '移到右侧工具座，准备接合 T2。',
    '主盘接近双吸盘工具。锁紧和工具识别为模拟信号。',
    '试提离座，移动到右侧薄片上方。',
    '第五轴俯仰，腕部分线座与通向第六轴的线一起运动。',
    '吸盘贴合薄片，模拟真空确认和小行程试提。',
    'T2 提升后将薄片移向右侧定位座。',
    '薄片着座后解除真空，吸盘沿竖直方向分离。',
    '抬升并返回 T2 工具座上方。',
    '工具落座，确认承托后，模拟解锁和退离。',
    '返回观察位。全程使用设计轨迹，尚无实机负载试验。']
def stamp(tick):
    m,r=divmod(tick,6000);s,z=divmod(r,100)
    return f'00:{m:02}:{s:02},{z*10:03}'
def script():
    target=SOURCE/'A350-Drive.zh.srt'
    assert len(TEXT)==len(TAKES)==26 and FPS==25
    entries=[]
    for i,(s,*_)in enumerate(TAKES):
        j,e=shot(s);assert i==j and s%4==0 and e%4==0
        entries.append(f'{j+1}\n{stamp(s)} --> {stamp(e)}\n{TEXT[i]}\n')
    target.write_text('\n'.join(entries),encoding='utf-8',newline='\n')
    with (SOURCE/'data'/'cycle.csv').open(encoding='utf-8-sig')as f:cycle=list(csv.DictReader(f))
    assert len(cycle)==END-3
    with (SOURCE/'data'/'Drive.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['frame','blend_frame','film_s','tick','shot','camera','action','tool','carried'])
        for i,t in enumerate(range(0,END,4)):
            r=cycle[t];j,e=shot(t)
            assert int(r['tick'])==t
            w.writerow([i,i+1,i/FPS,t,j+1,TAKES[j][1],r['action'],r['tool'],r['carried']])
def encode():
    target=SOURCE/'A350-Drive.mp4'
    key=digest(ROOT/'blender'/'A350-Drive.blend')
    spec=json.loads((ROOT/'assembly'/'Drive'/'Blender.json').read_bytes())
    assert spec['sha256']==key and spec['evaluated_frames']==2725
    path=ROOT/'build'/'blender'/('drive-'+key[:12])
    assert all((path/f'{i:04d}.png').stat().st_size>64000 for i in range(1,2726))
    out=path/'encode.mp4'
    args=['ffmpeg','-nostdin','-loglevel','error','-y','-framerate','25','-start_number','1',
        '-i',str(path/'%04d.png'),'-frames:v','2725','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p',
        '-threads','6','-c:v','libx264','-preset','slow','-crf','16','-movflags','+faststart',
        '-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-metadata','title=A350 Drive | C6 + vacuum | simulated cycle',str(out)]
    subprocess.run(args,check=True)
    if out.stat().st_size>76*1024**2:
        # Keep the source-quality encode and prepare a separate git-sized review copy.
        master=path/'master.mp4';master.write_bytes(out.read_bytes())
        i=args.index('-crf')
        args[i:i+2]=['-b:v','4900k','-maxrate','6400k','-bufsize','8400k']
        subprocess.run(args,check=True)
    if (path/'master.mp4').exists():signal(path/'master.mp4')
    signal(out)
    report=verify('Drive',out)
    assert out.stat().st_size<88*1024**2
    print(report)
    target.write_bytes(out.read_bytes())
if __name__=='__main__':
    import sys
    script()
    if 'encode'in sys.argv:encode()
