"""Validate the load on B99 in four windows independent of the handle labels.

Sample the populated side of the transported board at the nominal board plane.
C6 uses the same four centres to check removable lid patches at a separate
plane and scale. It does not inspect contents or fastener tightness.
The two stations use different references to include consistent 3D parallax.
No safety, identity or workmanship claim follows from a texture match.
"""
from base64 import b64encode,b64decode
import numpy as np
import cv2 as cv
from .fixtures import fixture,STANDARD
from .vision import gray,rotate,project,detect,locate,observe,read,image,norm,image_id

RATE=3
PLANE=19.6
CX=(-20.5,20.5)
CY=(30.,-30.)
W,H=105,60
PAD=5
TEMPLATE_SHAPE=(4,H,W)
HEAD_SHAPE=(4,61,61)

def windows(cal,frame,obs,*,projection=None,heads=False):
    layout=fixture(cal)
    if layout==STANDARD or 'T1'not in obs['parts']:raise ValueError('B99 or C6 on T1 required')
    x,y,a=obs['parts']['T1']
    K,D,r,t=locate(cal,detect(frame,layout))[:4] if projection is None else projection
    rate,plane=(4.4,26.2)if layout.name=='C6'else (RATE,PLANE)
    shape=TEMPLATE_SHAPE
    xx,yy=CX,CY
    if heads:
        if layout.name!='C6':raise ValueError('only C6 has screw head references')
        rate,plane,shape=6.,29.5,HEAD_SHAPE
        xx=yy=(-45.9,45.9)
    _,h,w=shape
    u=(np.arange(w)-(w-1)*.5)/rate
    v=((h-1)*.5-np.arange(h))/rate
    xy=np.stack(np.meshgrid(u,v),axis=2)
    xy=np.vstack([(xy+[i,j]).reshape(-1,2) for j in yy for i in xx])
    world=xy@rotate(a).T+[x,y]
    uv=project(np.c_[world,np.full(len(xy),plane)],K,D,r,t).reshape(4*h,w,2)
    if uv.min()<1 or np.min(np.array([frame.shape[1],frame.shape[0]])-uv)<2:
        raise ValueError('board close to edge')
    return cv.remap(gray(frame),uv.astype(np.float32),None,cv.INTER_LINEAR).reshape(shape)

def filtered(im):
    a=cv.GaussianBlur(im.astype(np.float32),(5,5),.84)
    return a-cv.GaussianBlur(a,(25,25),4.7)
def ncc(src,ref):
    h=ref[PAD:-PAD,PAD:-PAD]
    if h.std()<.5 or src.std()<.5:return 0.
    m=cv.matchTemplate(src,h,cv.TM_CCORR_NORMED)
    return round(float(m.max()),5)
def evaluate(sample,pos,neg):
    vals=[]
    for d,p,n in zip(sample,pos,neg,strict=True):
        a=filtered(d)
        y=ncc(a,filtered(p));z=ncc(a,filtered(n))
        vals.append((y,z,round(y-z,5),round(float(a.std()),2)))
    return vals
def judge(rows):
    return (all(p>=.48 and diff>=.18 and contrast>=4. for p,n,diff,contrast in rows)
         and sum(p for p,*_ in rows)>=.62*4)
def encode(a):
    return b64encode(np.ascontiguousarray(a,dtype=np.uint8).tobytes()).decode('ascii')
def decode(x,shape=TEMPLATE_SHAPE):
    n=int(np.prod(shape))
    if not isinstance(x,str)or len(x)!=4*((n+2)//3):raise ValueError('wrong reference size')
    raw=b64decode(x,validate=True)
    if len(raw)!=n:raise ValueError('wrong reference format')
    return np.frombuffer(raw,np.uint8).reshape(shape)
def test(cal,frame,obs,at,*,projection=None):
    data=cal.get('population',{})
    if (data.get('schema')!='A350-board-1'or data.get('layout')!=fixture(cal).name or
        data.get('serial')!=cal['serial'] or data.get('source')!=cal.get('source')or at not in data):
        raise ValueError('missing board reference, run board-reference for this camera and fixture')
    ref=data[at]
    rows=evaluate(windows(cal,frame,obs,projection=projection),decode(ref['present']),decode(ref['empty']))
    if not judge(rows):raise ValueError(f'{fixture(cal).name} {at}: presence or texture mismatch {rows}')
    if fixture(cal).name=='C6':
        if not all(k in ref for k in ('heads','open_heads')):raise ValueError('C6 screw head references missing')
        heads=evaluate(windows(cal,frame,obs,projection=projection,heads=True),
            decode(ref['heads'],HEAD_SHAPE),decode(ref['open_heads'],HEAD_SHAPE))
        if not head_judge(heads):raise ValueError(f'C6 {at}: screw head mismatch {heads}')
        rows+=heads
    return rows
def head_judge(rows):
    # Separate nickel/oxide head texture from the open pilot hole at each
    # corner. The camera cannot infer thread engagement or preload.
    return len(rows)==4 and all(p>=.64 and diff>=.15 and contrast>=3. for p,n,diff,contrast in rows)
def samples(cal,frames,at,heads=None):
    out=[]
    for im in frames:
        params=[];obs=observe(cal,im,projection=params)
        p=obs['parts'].get('T1')
        if not p:raise ValueError('mount the reference carrier')
        target=(23 if at=='pick'else 33)
        if target not in obs['empty']or len(set(obs['empty'])&{23,33})!=1:raise ValueError('wrong reference pocket')
        from .spec import PICK,DROP
        centre=(PICK if at=='pick'else DROP)['T1'][:2]
        if norm(np.array(p[:2])-centre)>.7 or abs(p[2])>.8:raise ValueError('reference outside nominal bounds')
        out.append(windows(cal,im,obs,projection=params))
        if heads is not None:heads.append(windows(cal,im,obs,projection=params,heads=True))
    if len(out)<3:raise ValueError('capture three or more frames for each reference')
    return out
def derive(cal,groups):
    lay=fixture(cal)
    if lay==STANDARD:raise ValueError('B99 or C6 fixture required')
    data=dict(schema='A350-board-1',layout=lay.name,serial=cal['serial'],source=cal['source'])
    for at in ('pick','drop'):
        on,off=([],[])if lay.name=='C6'else(None,None)
        good=samples(cal,groups[at],at,on);empty=samples(cal,groups['empty_'+at],at,off)
        pos=np.median(good,axis=0).astype('uint8')
        neg=np.median(empty,axis=0).astype('uint8')
        for k in good:
            rows=evaluate(k,pos,neg)
            if not judge(rows)or min(r[0]for r in rows)<.78:
                raise ValueError(f'{at} reference unstable or lacks detail {rows}')
        for k in empty:
            if judge(evaluate(k,pos,neg)):raise ValueError('empty carrier accepted')
        data[at]=dict(present=encode(pos),empty=encode(neg),counts=[len(good),len(empty)])
        if on is not None:
            pos=np.median(on,axis=0).astype('uint8')
            neg=np.median(off,axis=0).astype('uint8')
            for k in on:
                rows=evaluate(k,pos,neg)
                if not head_judge(rows)or min(r[0]for r in rows)<.78:
                    raise ValueError(f'{at} screw head reference lacks detail {rows}')
            if any(head_judge(evaluate(k,pos,neg))for k in off):raise ValueError('absent screw heads accepted')
            data[at].update(heads=encode(pos),open_heads=encode(neg))
    # Any previous hold-out is invalid when updating the references.
    result={k:v for k,v in cal.items()if k!='checks'}
    result['population']=data
    return result

def commissioned_reference(cal,folders):
    if cal.get('source')!='measure'or cal.get('camera',{}).get('emulated')is not False:
        raise ValueError('use a measured calibration')
    from .teaching import group
    paths={k:list(group([folder]))for k,folder in folders.items()}
    seen=set()
    for region,fs in paths.items():
        for p in fs:
            if read(p.parent/'Camera.json')!=cal['camera']:raise ValueError('different camera')
            if p.resolve()in seen:raise ValueError('one recording appears in more than one reference')
            seen.add(p.resolve())
    hashes=set();prior=set(cal.get('setup_frames',[]))
    def unique(files):
        for path in files:
            im=image(path)
            k=image_id(im)
            if k in hashes or k in prior:raise ValueError('duplicate board reference pixels')
            hashes.add(k)
            yield im
    result=derive(cal,{k:unique(fs)for k,fs in paths.items()})
    result['population']['reference_frames']=sorted(hashes)
    return result
