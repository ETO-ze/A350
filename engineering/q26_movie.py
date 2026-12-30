"""Encode or verify the unpowered Q26 bench sequence from read-back frames."""
import csv
import json
import sys
import cv2 as cv
import numpy as np
from blender.q26_story import ROOT,SOURCE,FILE,LAST,SIZE,SHOTS,TITLES,sha,directory,shot,state,data
from .film_encode import Film,stamp,probe,encode

OUT=ROOT/'simulation'
M=Film(OUT/'A350-Q26.mp4',SOURCE/'Movie.json',OUT/'data/Q26.csv',OUT/'A350-Q26.zh.srt',
       SIZE,LAST,TITLES,SHOTS)


def script():
    b=json.loads((SOURCE/'Animation.json').read_bytes())
    assert b['sha256']==sha(FILE) and b['fps']==25
    for k,h in b['source'].items():assert sha(ROOT/k)==h,k
    assert len(SHOTS)==len(TITLES)==b['shots'] and LAST==b['frames'] and LAST<1500
    clocks=[s[1] for s in SHOTS]+[LAST+1]
    meta=[';FFMETADATA1','title=A350 | Q26 | 夹爪分线与双工具台架试配']
    subs=[]
    for i,(f,t,(title,words))in enumerate(zip(clocks,clocks[1:],TITLES),1):
        subs.append(f'{i}\n{stamp(f-1)} --> {stamp(t-1)}\n{words}\n')
        meta.extend(('[CHAPTER]','TIMEBASE=1/1000',f'START={(f-1)*40}',f'END={(t-1)*40}','title='+title))
    return b,'\n'.join(subs),'\n'.join(meta)+'\n'


def load(table,b):
    with table.open(encoding='utf-8-sig',newline='')as fp:rows=list(csv.DictReader(fp,strict=True))
    assert len(rows)==LAST
    refs=set()
    total=0
    actors=list(data())
    prev=None
    # No cached still may replace a moving part or an orbiting camera.
    for t,row in enumerate(rows,1):
        cut=shot(t)
        r=int(row['image_frame'])
        assert (t,(t-1)/25,SHOTS.index(cut)+1,cut[0])==(
            int(row['frame']),float(row['time']),int(row['shot']),row['camera'])
        shown={}
        for k,n,a in actors:
            on,mat=state(t,k,n,a)
            if on:shown[k,n]=mat
        total+=len(shown)
        assert len(shown)==int(row['visible'])
        if t==r:
            refs.add(t)
            prev=(cut,shown)
        else:
            assert prev and r==int(rows[t-2]['image_frame'])and cut==prev[0]and r in refs
            assert cut[0] not in ('Pair','Cartridge','Ready','Sensors')
            assert prev[1].keys()==shown.keys()
            assert np.max(abs(np.stack(list(prev[1].values()))-np.stack(list(shown.values()))))<.00001,t
    assert total==b['placements'] and len(refs)==b['rendered']
    return rows,refs


def inspect(path=M.dest):
    b,subs,_=script()
    assert M.sub.read_text(encoding='utf8')==subs
    _,ids=load(M.table,b)
    info=dict(blend_sha256=b['sha256'],rendered=len(ids),**probe(path,M,subs))
    if path==M.dest:
        report=json.loads(M.report.read_bytes())
        for key,p in [('sha256',path),('timeline',M.table),('subtitle',M.sub)]:assert report[key]==sha(p)
        assert report['frames']==LAST and report['worst_psnr_db']>=30 and report['mean_psnr_db']>=33
    return info


def main():
    cv.setNumThreads(2)
    if 'check'in sys.argv:
        print(inspect())
        return
    b,subs,meta=script()
    seq=directory()
    table=seq/'frames.csv'
    rows,ids=load(table,b)
    M.table.write_bytes(table.read_bytes())
    M.sub.write_text(subs,encoding='utf8',newline='\n')
    (seq/'chapters.txt').write_text(meta,encoding='utf8',newline='\n')
    print(len(rows),len(ids),seq)
    if 'encode'in sys.argv:
        for k in ids:assert (seq/f'{k:04d}.png').stat().st_size>36000,k
        encode(seq,rows,M,inspect)


if __name__=='__main__':main()
