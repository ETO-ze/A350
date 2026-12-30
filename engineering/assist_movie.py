"""Encode the edited 25 fps Cycles film. Recompute every motion row."""
import csv,json,sys
import cv2 as cv
from blender.assist_story import ROOT,SOURCE,FILE,LOC,LAST,SIZE,SHOTS,TITLES,CUT,digest,frames
from .film_encode import Film,stamp,probe,encode

OUT=ROOT/'simulation'
NAME='A350-S48'
M=Film(OUT/(NAME+'.mp4'),SOURCE/'Movie.json',OUT/'data/S48.csv',OUT/(NAME+'.zh.srt'),SIZE,LAST,TITLES,SHOTS)


def script():
    b=json.loads((SOURCE/'FitAnimation.json').read_bytes())
    assert b['sha256']==digest(FILE) and b['parent_sha256']==digest(ROOT/'blender/A350-S48.blend')
    for k,h in b['source'].items():assert digest(ROOT/k)==h,k
    assert len(SHOTS)==len(TITLES)==b['shots']and LAST==b['frames']and LAST<1500
    clocks=[s[1]for s in SHOTS]+[LAST+1]
    meta=[';FFMETADATA1','title=A350 | S48 | 窗框检修与无压样规']
    subs=[]
    for i,(f,t,(title,words))in enumerate(zip(clocks,clocks[1:],TITLES),1):
        subs.append(f'{i}\n{stamp(f-1)} --> {stamp(t-1)}\n{words}\n')
        meta.extend(('[CHAPTER]','TIMEBASE=1/1000',f'START={(f-1)*40}',f'END={(t-1)*40}','title='+title))
    return b,'\n'.join(subs),'\n'.join(meta)+'\n'


def load(table,b):
    from .assist_model import axis
    from .strand_path import carrying
    with table.open(encoding='utf-8-sig')as fp:rows=list(csv.DictReader(fp,strict=True))
    assert len(rows)==LAST
    refs=set()
    w=carrying()[1]
    for row,(t,r,shot,q,cap,slot)in zip(rows,frames()):
        assert (t,(t-1)/25,SHOTS.index(shot)+1,shot[0],r,1 if t<CUT else 2)==(
            int(row['frame']),float(row['time']),int(row['shot']),row['camera'],int(row['image_frame']),int(row['scene']))
        angle=w if t<CUT else q
        assert abs(angle-float(row['J2_deg']))<1.e-6 and abs(axis(angle)[0]-float(row['gap_mm']))<1.e-6
        if t<515:assert (float(row['window_X_mm']),float(row['window_Z_mm']))==(cap[0],cap[2])
        else:assert not row['window_X_mm'] and not row['window_Z_mm']
        if t==r:refs.add(t)
        assert r in refs
    assert len(refs)==b['rendered']
    return rows,refs


def inspect(path=M.dest):
    b,sub,_=script()
    assert M.sub.read_text(encoding='utf8')==sub
    _,ids=load(M.table,b)
    return dict(blend_sha256=b['sha256'],rendered=len(ids),**probe(path,M,sub))


def main():
    cv.setNumThreads(2)
    if 'check'in sys.argv:
        print(inspect())
        return
    b,sub,meta=script()
    seq=LOC/b['sha256'][:12]
    table=seq/'frames.csv'
    rows,ids=load(table,b)
    M.table.write_bytes(table.read_bytes())
    M.sub.write_text(sub,encoding='utf8',newline='\n')
    (seq/'chapters.txt').write_text(meta,encoding='utf8',newline='\n')
    print(len(rows),len(ids),seq)
    if 'encode'in sys.argv:
        for k in ids:assert (seq/f'{k:04d}.png').stat().st_size>40000,k
        encode(seq,rows,M,inspect)


if __name__=='__main__':main()
