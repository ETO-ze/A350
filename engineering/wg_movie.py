"""Exact Blender frames and optional Chinese guidance for the loose wrist templates."""
import ast
import csv
import json
import sys
from collections import Counter
import cv2 as cv
from .film_encode import Film, stamp, probe, encode
from .movies import SOURCE, ROOT, digest

NAME = 'Wrist-Guides'
BL = ROOT/'blender'
WG = ROOT/'wiring/Wrist/Gauges'
BASE = 'A350-' + NAME
SUB = SOURCE/(BASE+'.zh.srt')
MOV = SOURCE/(BASE+'.mp4')
TABLE = SOURCE/'data'/(NAME+'.csv')
SCENE = BL/(BASE+'.blend')
CUES = [
    ('K26 末段', 'K26 末段试件  ·  断能试配'),
    ('八件独立托架', '八条管线分开比形，勿并架压入。'),
    ('WG03 入口', 'WG03  ·  沿开口放入开爪管 AH5。'),
    ('竖直放入', '两端圆柱是量规。整条样件竖直落入，保留间隙。'),
    ('第八托点', '第八托点距入口 136 mm，设计净隙约 0.26 mm。'),
    ('原路取出', '沿开口取出，检查回弹与压痕。'),
    ('WG06 主盘线', 'WG06  ·  EM 保留成品线。末端圆柱仅检查空间。'),
    ('WG01 负压 A', 'WG01   /   AH3     负压 A'),
    ('WG02 负压 B', 'WG02   /   AH4     负压 B'),
    ('WG04 锁紧', 'WG04   /   AHLOCK     锁紧管'),
    ('WG05 解锁', 'WG05   /   AHUNLOCK     解锁管'),
    ('WG07 解锁确认', 'WG07   /   SL7     解锁确认'),
    ('WG08 锁合确认', 'WG08   /   SL8     锁合确认'),
    ('K26 夹口', '出夹口先直走 10 mm。'),
    ('合束检查', '合束后另验夹持与运动。')]


def constants():
    # Read literals only. Do not import bpy into host Python.
    tree = ast.parse((BL/'wg_scene.py').read_text(encoding='utf8'))
    return {x.targets[0].id:ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign)
            and isinstance(x.targets[0],ast.Name) and x.targets[0].id in ('LAST','SHOTS','DROPS','SIZE')}


def layout():
    cfg = constants()
    assert cfg['SIZE']==(1600,900) and len(cfg['SHOTS'])==len(CUES)==15 and cfg['LAST']==700
    meta = json.loads((WG/'Blender.json').read_bytes())
    assert meta['sha256']==digest(SCENE) and meta['frame_checks']==700
    assert all(digest(ROOT/p)==key for p,key in meta['steps'].items())
    ranges, lines, notes = [], [], [';FFMETADATA1','title=A350 | C6 | K26 腕部管线试配']
    starts = [s[1] for s in cfg['SHOTS']] + [701]
    assert starts[0]==1 and sorted(set(starts))==starts
    for i, ((name,start,key,_,mode), end, (title,caption)) in enumerate(zip(cfg['SHOTS'],starts[1:],CUES),1):
        lines.append(f'{i}\n{stamp(start-1)} --> {stamp(end-1)}\n{caption}\n')
        notes.extend(('[CHAPTER]', 'TIMEBASE=1/1000', f'START={(start-1)*40}', f'END={(end-1)*40}', 'title='+title))
        ranges.append((start,end,name,key,mode))
    return meta, ranges, '\n'.join(lines), '\n'.join(notes)+'\n'


def check_rows(rows,meta,ranges):
    assert len(rows)==700
    columns = ('frame','time','camera','view','objects','lift_mm','image_frame')
    count = Counter()
    for i, (start,end,name,key,mode) in enumerate(ranges,1):
        for frame in range(start,end):
            r = rows[frame-1]
            assert all(k in r for k in columns)
            assert (int(r['frame']),float(r['time']),r['camera'],r['view'],int(r['objects'])) == (
                frame,(frame-1)/25,name,mode,meta['per_shot'][name])
            if 'shot' in r:
                assert int(r['shot'])==i
            r['shot'] = i
            lift = 0.
            for lo,hi,k,a,b in constants_cached['DROPS']:
                if k==key and start<=lo<hi<end:
                    t = min(1.,max(0.,(frame-lo)/(hi-lo)))
                    lift = a + (b-a)*(10*t**3-15*t**4+6*t**5)
            assert abs(float(r['lift_mm'])-lift)<.000001
            ref = int(r['image_frame'])
            assert start<=ref<=frame and int(rows[ref-1]['image_frame'])==ref
            assert rows[ref-1]['lift_mm']==r['lift_mm']
            if ref < frame:
                assert rows[frame-2]['image_frame']==r['image_frame']
            count[ref] += 1
    assert len(count)==meta['distinct_renders']==365
    return list(count)


constants_cached = constants()
FILM = Film(MOV, WG/'Movie.json', TABLE, SUB, constants_cached['SIZE'], constants_cached['LAST'],
            CUES, constants_cached['SHOTS'])


def inspect(path=MOV):
    meta,ranges,script,_ = layout()
    assert SUB.read_text(encoding='utf8')==script
    with TABLE.open(encoding='utf-8-sig')as f:
        rows=list(csv.DictReader(f))
    frames = check_rows(rows,meta,ranges)
    return dict(blend_sha256=meta['sha256'],rendered_states=len(frames),**probe(path,FILM,script))


def build(make):
    meta,ranges,script,chapters=layout()
    seq = ROOT/'build'/'blender'/'WG'/meta['sha256'][:12]
    with (seq/'frames.csv').open(encoding='utf-8-sig')as f:
        rows=list(csv.DictReader(f))
    refs = check_rows(rows,meta,ranges)
    with TABLE.open('w',encoding='utf-8-sig',newline='')as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    SUB.write_text(script,encoding='utf8',newline='\n')
    (seq/'chapters.txt').write_text(chapters,encoding='utf8',newline='\n')
    print(len(rows),len(refs),seq,flush=True)
    if make:
        assert all((seq/f'{k:04d}.png').stat().st_size>40000 for k in refs)
        encode(seq,rows,FILM,inspect)


if __name__=='__main__':
    cv.setNumThreads(2)
    if 'check' in sys.argv:
        print(inspect())
    else:
        build('encode' in sys.argv)
