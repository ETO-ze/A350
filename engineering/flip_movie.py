"""Edit the Flip99 shots recorded in Blender and recover two turn paths from MP4 time."""
import csv
import json
from math import degrees
import sys

import cv2 as cv

from blender.flip_story import LAST, SHOTS, TITLES, SIZE, motion, shot
from .film_encode import Film, stamp, probe, encode
from .movies import ROOT, SOURCE, digest

BASE = 'A350-Flip99'
MOV = SOURCE/(BASE+'.mp4')
REPORT = ROOT/'hardware/Flip99/Assembly'
FILM = Film(MOV, REPORT/'Movie.json', SOURCE/'data/Flip99.csv', SOURCE/(BASE+'.zh.srt'),
            SIZE, LAST, TITLES, SHOTS)


def layout():
    meta = json.loads((REPORT/'Blender.json').read_bytes())
    assert meta['sha256']==digest(ROOT/'blender'/(BASE+'.blend'))
    assert all(digest(ROOT/p)==key for p,key in meta['sources'].items())
    assert LAST==meta['frames']==650 and meta['fps']==25
    assert len(SHOTS)==len(TITLES)==meta['shots']==13
    starts = [s[1] for s in SHOTS]+[LAST+1]
    assert starts[0]==1 and sorted(set(starts))==starts
    lines, notes = [], [';FFMETADATA1','title=A350 | Flip99 | 双面装配']
    for i,(start,end,(title,caption)) in enumerate(zip(starts,starts[1:],TITLES),1):
        lines.append(f'{i}\n{stamp(start-1)} --> {stamp(end-1)}\n{caption}\n')
        notes.extend(('[CHAPTER]','TIMEBASE=1/1000',f'START={(start-1)*40}',f'END={(end-1)*40}','title='+title))
    return meta, '\n'.join(lines), '\n'.join(notes)+'\n'


def timeline(table,meta):
    with table.open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    assert len(rows)==LAST
    refs = []
    for i,r in enumerate(rows,1):
        take = shot(i)
        name,start,board,mode = take[:4]
        assert (int(r['frame']),float(r['time']),int(r['shot']),r['camera'],r['board'],r['pose'],int(r['objects']))==(
            i,(i-1)/25,SHOTS.index(take)+1,name,board,mode,meta['objects_per_shot'][name])
        height,rot = motion(i)
        assert abs(height-float(r['pivot_z_mm']))<1e-6 and abs(degrees(rot)-float(r['turn_y_deg']))<1e-6
        ref = i if mode=='turn' else start
        assert ref==int(r['image_frame'])
        if i==ref:
            refs.append(i)
    assert len(refs)==meta['distinct_renders']==181
    return rows,refs


def inspect(path=MOV):
    meta,script,_ = layout()
    assert FILM.sub.read_text(encoding='utf8')==script
    rows,refs = timeline(FILM.table,meta)
    return dict(blend_sha256=meta['sha256'],rendered_states=len(refs),**probe(path,FILM,script))


def build(make=False):
    meta,script,chapters = layout()
    seq = ROOT/'build/blender/Flip99'/meta['sha256'][:12]
    table = seq/'frames.csv'
    rows,refs = timeline(table,meta)
    FILM.table.write_bytes(table.read_bytes())
    FILM.sub.write_text(script,encoding='utf8',newline='\n')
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
