"""Copy only product files after cross-checking the native export, source pins and independent CAM."""
from board import *
from routes import tracks,vias
from cam import validate,files
from collections import defaultdict,Counter
import hashlib,re,io,csv,zipfile,shutil
def zipfiles(fn,paths):
    with zipfile.ZipFile(fn,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for f,filename in sorted(paths,key=lambda r:r[1]):
            entry=zipfile.ZipInfo(filename,date_time=(2026,12,27,0,0,0))
            entry.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(entry,f.read_bytes())
def ipc_check(src):
    seen={};via_set=set();mech=set()
    want=MOUNTS+[v[1:]for v in BOSSES]
    for line in src.read_text(encoding='utf8').splitlines():
        if line[:3]not in ('317','327','367'):continue
        n=line[3:17].strip()
        x,y=(int(z)*.00254 for z in re.search(r'X\s*(\d+)Y\s*(\d+)',line).groups())
        if line.startswith('367'):
            k=min(want,key=lambda q:math.dist((x,H-y),q))
            assert math.dist((x,H-y),k)<.002 and k not in mech and n=='N/C'
            mech.add(k)
            continue
        r,num=line[20:26].strip(),line[27:31].strip()
        if r=='VIA':
            m=[j for j,(net,p,*_)in enumerate(vias)if net==n and math.dist((x,H-y),p)<.002]
            assert len(m)==1
            via_set.add(m[0]);continue
        k=r+'.'+num
        a,b,dx,dy,dr,z=pads[k]
        assert math.dist((x,H-y),(a,b))<.002 and n==('N/C'if z=='NC'else z),(k,n,x,y,a,b)
        assert k not in seen
        seen[k]=n
    assert mech==set(want) and set(seen)==set(pads)and len(via_set)==len(vias)
    return len(seen)
