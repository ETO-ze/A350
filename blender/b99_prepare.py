"""Blender supplements to the arm and electronics packets. Does not alter them."""
from .prepare import OUT,solids
from engineering.b99_checks import *
import cv2 as cv
def main():
    A=build_station()
    OUT.mkdir(exist_ok=True,parents=True)
    for kind in ID:
        B=change(A,kind)
        a=Assembly()
        a.items={tag(k):v for k,v in B.items.items()if v.stage=='B99' and (not k.startswith('Test-')or k=='Test-PCB')}
        a.parts={i.part.code:i.part for i in a.items.values()}
        assert len(a.items)==36 and len(a.parts)==12
        d=solids(a)
        base=Assembly()
        base.put(Part('W01-local','W01 局部示意',plate(125.,145.,16.,4.,z=-16.),'6061-T6',STEEL,'示意','从 W01 截取的局部基准面，不另加工').drill(SADDLE,tap=4))
        d['local']=solids(base)
        d['local']['parts']['W01-local']['cmf']='Basalt'
        from a350.fixtures import LAYOUTS
        key='B99-'+kind
        lay=LAYOUTS[key]
        lib=cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_50)
        d['markers']={str(n):cv.aruco.generateImageMarker(lib,n,6).astype(bool).astype(int).tolist()for n in lay.allowed}
        d['witness']=lay.witness
        d['carrier_tags']=[(i,lay.pieces[i][2])for i in lay.pair]
        d['kind']=kind
        for r in d['items']:r['stage']='08'if r['frame']=='loadT1'else'11'
        path=OUT/(key+'.json.gz')
        path.write_bytes(gzip.compress(json.dumps(d,separators=(',',':'),ensure_ascii=False).encode(),mtime=0))
        print(path.name,path.stat().st_size)
if __name__=='__main__':main()
