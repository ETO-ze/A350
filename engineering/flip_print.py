"""One optional gold print per outside face. No geometry in the cutting file."""
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, box, Point
from shapely.affinity import scale,translate
from .flip_frame import FEET,HOLES,C,FLAT,footprint,F

MARK=F/'Mark'
FONT=FontProperties(family='DejaVu Sans',weight='bold')


def word(s,x,y,h):
    t=TextPath((0,0),s,size=19,prop=FONT)
    out=Polygon()
    for shape in t.to_polygons():
        poly=Polygon(shape).buffer(0)
        if not poly.is_empty:
            out=out.symmetric_difference(poly)
    x0,y0,x1,y1=out.bounds
    factor=h/(y1-y0)
    geo=translate(out,-(x1+x0)/2,-(y1+y0)/2)
    return translate(scale(geo,xfact=factor,yfact=factor,origin=(0,0)),x,y)


def labels(top):
    marks=[word('A350',-39,-62,4.7),word('F99',42,-62,4.2),
           word('TOP   /   25' if top else 'BASE   /   12',1,-62,3.1),
           word('N',0,60.2,2.75),
           Polygon([(-2.6,62.2),(0,66.4),(2.6,62.2),(0,63.2)])]
    marks.extend([box(-26,-62.23,-15,-61.77),box(17,-62.23,32,-61.77)])
    for j in (-1,1):
        corner=('E' if (j==1)==top else 'W')
        marks.append(word('N'+corner,j*44.9,62,2.8))
        marks.append(translate(box(-15,-.225,15,.225),j*21.6,62.))
        for n in range(100):
            l=5.1 if n%10==0 or n==99 else (3.4 if n%5==0 else 1.8)
            h=.28 if l>3 else .165
            y=n-C
            marks.append(box(min(56.5*j,(56.5+l)*j),y-h/2,max(56.5*j,(56.5+l)*j),y+h/2))
            if n in (0,20,40,60,80,99):
                marks.append(word(str(n),64.45*j,y,1.95))
    print_area=sh.union_all(marks)
    # Local plane seen from outside. Bottom is flipped left/right when installed.
    frame=footprint(0.)
    assert print_area.is_valid and frame.contains(print_area)
    assert frame.boundary.distance(print_area)>1.
    assert min(Point(x-C,y-C).distance(print_area) for x,y in FEET)>7.
    assert min(Point(x-C,y-C).distance(print_area) for x,y in HOLES)>6.
    return print_area


def transfer(g,p):
    s=['<?xml version="1.0" encoding="UTF-8"?>',
       '<svg xmlns="http://www.w3.org/2000/svg" width="138mm" height="138mm" viewBox="0 0 138 138">',
       '<title>Flip99 | Outside gold marking only | 138 mm | NO CUT</title>',
       '<g fill="#d7ab5b" stroke="none" fill-rule="evenodd">']
    for poly in sh.get_parts(g):
        parts=[]
        for ring in (poly.exterior,*poly.interiors):
            parts.append('M'+' '.join(f'{FLAT+x:.5f},{FLAT-y:.5f}' for x,y in list(ring.coords)[:-1])+'Z')
        s.append('<path d="'+''.join(parts)+'"/>')
    s.extend(['</g>','</svg>'])
    p.write_text('\n'.join(s)+'\n',encoding='utf8',newline='\n')


def mesh(g,top):
    verts=[]
    faces=[]
    total=0.
    for poly in sh.get_parts(g):
        for tri in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
            coords=list(sh.orient_polygons(tri).exterior.coords)[:3]
            first=len(verts)
            for x,y in coords:
                verts.append([C+(x if top else -x),C+y,30.112 if top else -15.512])
            faces.append((first,first+1,first+2))
            total+=tri.area
    assert abs(total-g.area)<.000001
    return np.array(verts,dtype=np.float32), np.array(faces,dtype=np.int32)


def make():
    MARK.mkdir(exist_ok=True,parents=True)
    results={}
    for key in ('Top','Base'):
        top=key=='Top'
        s=labels(top)
        transfer(s,MARK/('F99-'+key+'.svg'))
        results[key]=mesh(s,top)
    return results


if __name__=='__main__':
    for key,(vs,fs) in make().items():
        print(key,len(fs),'triangles')
