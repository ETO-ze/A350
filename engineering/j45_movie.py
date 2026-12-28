"""Make or independently decode the J45 rigid fit-up movie."""
import csv
import json
import sys

import cv2 as cv

from blender.j45_story import ROOT,SOURCE,LOC,FILE,LAST,TITLES,SHOTS,SIZE,frames
from .film_encode import Film, stamp, probe, encode
from .movies import digest

DEST=ROOT/'simulation'
BASE='A350-J45'
MOV=DEST/(BASE+'.mp4')
FILM=Film(MOV,SOURCE/'Movie.json',DEST/'data/J45.csv',DEST/(BASE+'.zh.srt'),SIZE,LAST,TITLES,SHOTS)


def layout():
    b=json.loads((SOURCE/'Blender.json').read_bytes())
    assert b['sha256']==digest(FILE)
    assert all(digest(ROOT/p)==v for p,v in b['sources'].items())
    assert LAST==b['frames']==1225 and b['fps']==25
    assert len(TITLES)==len(SHOTS)==b['shots']==21
    times=[s[1]for s in SHOTS]+[LAST+1]
    assert times[0]==1 and sorted(set(times))==times
    subs=[]
    notes=[';FFMETADATA1','title=A350 | J45 | 断能装拆']
    for n,(f,g,(title,msg))in enumerate(zip(times,times[1:],TITLES),1):
        subs.append(f'{n}\n{stamp(f-1)} --> {stamp(g-1)}\n{msg}\n')
        notes.extend(('[CHAPTER]','TIMEBASE=1/1000',f'START={(f-1)*40}',f'END={(g-1)*40}','title='+title))
    return b,'\n'.join(subs),'\n'.join(notes)+'\n'


def timeline(table,b):
    with table.open(encoding='utf-8-sig')as f:
        rows=list(csv.DictReader(f,strict=True))
    unique=set()
    assert len(rows)==LAST
    for row,(i,ref,shot,visible,delta) in zip(rows,frames()):
        name,t,mode,stage=shot[:4]
        assert (i,(i-1)/25,SHOTS.index(shot)+1,name,stage,mode)==(int(row['frame']),float(row['time']),int(row['shot']),
                                                                  row['camera'],row['stage'],row['mode'])
        assert (len(visible),len(delta),ref)==(int(row['visible']),int(row['displaced_group']),int(row['image_frame']))
        move=next(iter(delta.values()))if delta else (0.,0.,0.)
        assert all(abs(float(row[k])-a)<1e-6 for k,a in zip(('dx','dy','dz'),move))
        if i==ref:
            unique.add(ref)
        assert ref in unique
    assert len(unique)==b['distinct_renders']==494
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
