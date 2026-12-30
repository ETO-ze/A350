"""Portable kinematic inputs to the night film. No meshes or material caches needed.

Capture is a developer step, run only after regenerating the complete cell.
The delivered NumPy file is numeric, lossless and contains no Python objects.
"""
from pathlib import Path
from functools import lru_cache
import hashlib,json,gzip,sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'simulation/data'
META=DATA/'LabRig.json'
INPUT=DATA/'LabRig.npz'
N=10897
KEYS='q F1 F2 F6 FT1 FT2 L22 M jaw'.split()

def sha(path):
    h=hashlib.sha256()
    with path.open('rb')as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()

def capture():
    base=ROOT/'build/blender'
    actor=base/'Q26/cell/ref.json'
    source=base/'Q26/cell/cell.npz'
    check=base/'Drive-Check.npz'
    helper=base/'S48/reference.npz'
    parts=base/'S48/parts.json'
    track=base/'Q1C-Track.json.gz'
    m=json.loads(parts.read_bytes())
    rig=json.loads(actor.read_bytes())
    arm={k:m[k]for k in ('main','source')}
    arm['items']={k:m['items'][k]for k in m['main']}
    with np.load(source,allow_pickle=False) as f:data={k:f[k]for k in KEYS[:6]}
    with np.load(check,allow_pickle=False)as f:data['L22']=f['L22']
    with np.load(helper,allow_pickle=False)as f:data['M']=f['M']
    with gzip.open(track,'rt',encoding='utf-8')as f:data['jaw']=np.asarray([x[3]for x in json.load(f)['animation']])
    p={'rig':rig,'assist':arm,'frames':N,
       'assembly':{k:sha(ROOT/k)for k in ['blender/A350-Q26-Cell.blend','simulation/data/cycle.csv']},
       'original':{k.relative_to(ROOT).as_posix():sha(k)for k in [actor,source,check,helper,parts,track]}}
    np.savez_compressed(INPUT,**data)
    p['npz']=sha(INPUT)
    META.write_text(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8',newline='\n')
    motion.cache_clear()
    _,test=motion()
    assert all(np.array_equal(test[k],v)and test[k].dtype==v.dtype for k,v in data.items())
    print('numeric channels',len(test),'samples',N,'bytes',INPUT.stat().st_size+META.stat().st_size)

@lru_cache(None)
def motion():
    cfg=json.loads(META.read_bytes())
    for table in (cfg['assembly'],cfg['assist']['source'],cfg['rig']['sources']):
        for k,v in table.items():
            # Mesh-generation intermediates are provenance only. Runtime uses
            # the packed source scene plus the verified motion arrays.
            if k in ('build/blender/Q26/kit.json','build/blender/Q26/mesh.npz',
                      'build/blender/Q26/cell/cell.npz') and not (ROOT/k).exists():continue
            path=(ROOT/k).resolve()
            if not path.is_relative_to(ROOT) or sha(path)!=v:raise ValueError(('LabRig reference',k))
    if sha(INPUT)!=cfg['npz']:raise ValueError('LabRig.npz checksum')
    with np.load(INPUT,allow_pickle=False)as f:data={k:f[k]for k in KEYS}
    for k,v in data.items():
        if v.shape[0]!=N or not np.isfinite(v).all():raise ValueError(('LabRig samples',k))
        v.flags.writeable=False
    return cfg,data

if __name__=='__main__':
    if sys.argv[1:]==['--capture']:capture()
    else:print(len(motion()[1]),'arrays OK')
