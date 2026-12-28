"""Same single-stroke legends on the JG1 1:1 laser artwork, Blender and PDF."""
from math import hypot
import json,gzip
from .dock_jig import WORK,OUT,WIDTH,WITNESS,sub,read_step
from .qc_request import ROOT
from .export import triangles

# Characters in a 4 x 6 rectangle. Horizontal +X when the TD feature is below.
# Each polyline is a sequence of coordinates encoded as x,y digit pairs.
GLYPH={'T':'0646 2620','M':'0006234640','D':'00062645412000','R':'00063645433303 2340',
       'P':'00063645433303','J':'164641301001','G':'45361605011030414424',
       'A':'002640 1333','0':'103041453616050110','1':'052620 0040',
       '2':'051636454433010040','3':'06163645433313 334241301001','4':'4640 260242',
       '5':'460603334241301001'}
def labels():
    for k,(x,y)in WITNESS.items():
        if k.startswith('TM'):s=1.43
        elif k.startswith('P'):s=1.355
        else:s=1.25
        yield (k,x*s,y*s,1.75 if k.startswith('P')else 2.05)
    yield ('A350',0.,29.4,2.15)
    yield ('JG1',0.,-29.4,2.15)

def strokes():
    for label,x,y,h in labels():
        w=h/6.
        ox=x-(len(label)*6.-2.)*w/2.
        for i,char in enumerate(label):
            for sequence in GLYPH[char].split():
                assert len(sequence)%2==0
                q=[(round(ox+(i*6.+int(a))*w,5),round(y+(int(b)-3)*w,5))
                    for a,b in zip(sequence[::2],sequence[1::2])]
                yield label,q

def validate(lines):
    clear=100.
    for label,chain in lines:
        for (x,y),(u,v)in zip(chain,chain[1:]):
            dx=u-x;dy=v-y
            assert hypot(dx,dy)>0
            for cx,cy,r in [(0.,0.,8.)]+[(a,b,WIDTH[k]/2.)for k,(a,b)in WITNESS.items()]:
                s=((cx-x)*dx+(cy-y)*dy)/(dx*dx+dy*dy)
                s=min(1.,max(0.,s))
                d=hypot(x+s*dx-cx,y+s*dy-cy)-r
                clear=min(clear,d,33.-max(hypot(x,y),hypot(u,v)))
            if clear<.35:raise ValueError((label,clear))
    return round(clear,5)

def mark():
    from ezdxf import new,readfile,units
    f=OUT/'JG1-Mark.dxf'
    doc=new('R2010',units=units.MM)
    doc.layers.add('MARK',color=7)
    doc.layers.add('REF_ONLY',color=4,plot=0)
    model=doc.modelspace()
    lines=list(strokes())
    clearance=validate(lines)
    for _,p in lines:model.add_lwpolyline(p,dxfattribs={'layer':'MARK'})
    for x,y,r in [(0.,0.,33.),(0.,0.,8.)]+[(x,y,WIDTH[k]*.5)for k,(x,y)in WITNESS.items()]:
        model.add_circle((x,y),r,dxfattribs={'layer':'REF_ONLY'})
    doc.saveas(f)
    m=readfile(f)
    assert m.units==units.MM and not m.audit().has_errors
    assert len(m.modelspace().query('CIRCLE'))==14 and m.layers.get('REF_ONLY').dxf.plot==0
    for p,(_,q)in zip(m.modelspace().query('LWPOLYLINE'),lines,strict=True):
        assert p.dxf.layer=='MARK'and p.get_points('xy')==q
    print('JG1 marks',len(lines),'centreline to edge',clearance,flush=True)
    return [p for _,p in lines]

def prepare():
    # Triangulate the re-imported, upright B-reps with their placement intact.
    names={'Screw':'M02 QDP TM1 JG1 JG3 JG4','Pilot':'M02 M03 QDP JG1 REF_SURFACE',
           'Lift':'M02 QDP JG1 M03 JG2 EX1 EX2'}
    import numpy as np
    data={'lines':mark(),'groups':{}}
    group=data['groups']
    for key,order in names.items():
        path=WORK/(key+'.step')
        groups=group[key]={}
        for k,sh in zip(order.split(),sub(read_step(path,False)),strict=True):
            v,f=triangles(sh,.008,.09)
            groups[k]=dict(points=np.rint(v.astype(float)*1e5).astype(int).tolist(),faces=f.tolist())
        print(key,list(groups),len(groups))
    target=ROOT/'build'/'blender'/'dock.json.gz'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
if __name__=='__main__':prepare()
