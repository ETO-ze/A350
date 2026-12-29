"""Make or independently decode the IO12 test stand movie."""
import csv
import json
import sys

import cv2 as cv

from blender.io12_story import ROOT,SOURCE,LOC,FILE,LAST,TITLES,SHOTS,SIZE,frames
from .film_encode import Film, stamp, probe, encode
from .movies import digest

DEST=ROOT/'simulation'
BASE='A350-IO12'
MOV=DEST/(BASE+'.mp4')
FILM=Film(MOV,SOURCE/'Movie.json',DEST/'data/IO12.csv',DEST/(BASE+'.zh.srt'),SIZE,LAST,TITLES,SHOTS)


def layout():
    b=json.loads((SOURCE/'Blender.json').read_bytes())
    assert b['sha256']==digest(FILE)
    assert all(digest(ROOT/p)==v for p,v in b['sources'].items())
    assert LAST==b['frames']==1400 and b['fps']==25
    assert len(TITLES)==len(SHOTS)==b['shots']==22
    times=[s[1]for s in SHOTS]+[LAST+1]
    assert times[0]==1 and sorted(set(times))==times
    subs=[]
    notes=[';FFMETADATA1','title=A350 | IO12 | 台架接线与仿真']
    for n,(f,g,(title,msg))in enumerate(zip(times,times[1:],TITLES),1):
        subs.append(f'{n}\n{stamp(f-1)} --> {stamp(g-1)}\n{msg}\n')
        notes.extend(('[CHAPTER]','TIMEBASE=1/1000',f'START={(f-1)*40}',f'END={(g-1)*40}','title='+title))
    return b,'\n'.join(subs),'\n'.join(notes)+'\n'



def timeline(table,b):
    from a350.transport import report
    with table.open(encoding='utf-8-sig')as f:
        rows=list(csv.DictReader(f,strict=True))
    raw=(SOURCE.parent/'Documents/Virtual.j7').read_bytes()
    readings=[report(raw[i:i+72])for i in range(0,len(raw),72)]
    buffer=[(r.fio,r.di,r.tick) for r in readings]
    unique=set()
    assert len(rows)==LAST and len(readings)==375
    assert len(b['optical_rays'])==24
    for row,(i,ref,shot,q,d) in zip(rows,frames(buffer)):
        name,t,step=shot[:3]
        assert (i,(i-1)/25,SHOTS.index(shot)+1,name,step)==(int(row['frame']),float(row['time']),int(row['shot']),
                                                           row['camera'],int(row['stage']))
        assert ref==int(row['image_frame']) and all(float(row[k+'_mm'])==v for k,v in zip(('S2','FIO','IO12'),d))
        keys=('tick','FIO','DI','key')
        if q>=0:
            r=readings[i-901]
            assert (r.tick,r.fio,r.di,q)==tuple(int(row[k],16 if k in ('FIO','DI') else 10)for k in keys)
        else:assert not any(row[k]for k in keys)
        assert int(row['leds'])==(0 if q<0 else 12+(0 if not q else 1 if q<9 else 2))
        if i==ref:unique.add(ref)
        assert ref in unique
    assert len(unique)==b['distinct_renders']==150
    return rows,unique


def inspect(path=MOV):
    b,sub,_=layout()
    assert FILM.sub.read_text(encoding='utf8')==sub
    _,refs=timeline(FILM.table,b)
    return dict(blend_sha256=b['sha256'],rendered_states=len(refs),**probe(path,FILM,sub))


def build(make=False):
    b,sub,chap=layout()
    seq=LOC/b['sha256'][:12]
    table=seq/'frames.csv'
    rows,refs=timeline(table,b)
    FILM.table.write_bytes(table.read_bytes())
    FILM.sub.write_text(sub,encoding='utf8',newline='\n')
    (seq/'chapters.txt').write_text(chap,encoding='utf8',newline='\n')
    print(len(rows),len(refs),seq,flush=True)
    if make:
        assert all((seq/f'{k:04d}.png').stat().st_size>40000 for k in refs)
        encode(seq,rows,FILM,inspect)


if __name__=='__main__':
    cv.setNumThreads(2)
    if 'check'in sys.argv:
        print(inspect())
    else:
        build('encode'in sys.argv)
