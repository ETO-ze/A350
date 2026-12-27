"""Common C6 data for the jig, camera and installed assembly."""
from .prepare import OUT,solids
from engineering import cassette as c
from engineering.b99_checks import tag,Assembly,plate,Part
from a350.fixtures import LAYOUTS
from a350.c6marks import tiles
import json,gzip,cv2 as cv

def packet():
    source=c.station(q1=False)
    a=Assembly()
    a.items={tag(k):v for k,v in source.items.items()if v.stage in ('B99','C6')}
    a.parts={i.part.code:i.part for i in a.items.values()}
    assert len(a.items)==43
    d=solids(a)
    base=Assembly()
    base.put(Part('W01-local','W01 局部示意',plate(125.,145.,16.,4.,z=-16.),
                  '6061-T6','686D79','示意','局部基准，不加工。').drill(c.pb.SADDLE,tap=4))
    d['local']=solids(base);d['local']['parts']['W01-local']['cmf']='Basalt'
    for k,v in dict(PB2L='Champagne',C61='Tray',C62='Lens',C63='Flag',P14='Nickel').items():
        d['parts'][k]['cmf']=v
    lay=LAYOUTS['C6']
    lib=cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_50)
    d['markers']={str(n):cv.aruco.generateImageMarker(lib,n,6).astype(bool).astype(int).tolist()for n in lay.allowed}
    d['witness']=lay.witness
    d['carrier_tags']=[(i,lay.pieces[i][2])for i in lay.pair]
    d['ink']={'C63-'+letter:list(tiles(i))for i,letter in enumerate('ABCD')}
    for r in d['items']:r['stage']='08'if r['frame']=='loadT1'else'11'
    from engineering import c6_optics as opt
    opt.place(source)
    obj=opt.unit(source,True)
    d['optics']=solids(obj);d['optics']['parts']['V03E']['cmf']='Basalt'
    d['optics']['parts']['V02E']['cmf']='Basalt'
    d['optics']['dx']=opt.SHIFT
    d['optics']['lead']={k:v.p.round(5).tolist()for k,v in opt.redraw(opt.paths()).items()if k in ('V1','V2')}
    return d
def main():
    d=packet()
    path=OUT/'C6.json.gz';path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(gzip.compress(json.dumps(d,separators=(',',':'),ensure_ascii=False).encode(),mtime=0))
    print(path.name,path.stat().st_size)
if __name__=='__main__':main()
