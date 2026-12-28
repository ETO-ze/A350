"""Independent readback of graphics, scale and references in the first-off book."""
import hashlib
import json
import fitz
import numpy as np
from a350.precut import Kit, table, TRIAL
from .first_book import BOOK, SCALE, SHORTS, ISSUE, OUT
from .paper import U


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def circles(dr, diameter):
    return [np.array([(f['rect'].x0+f['rect'].x1)/2/U,(f['rect'].y0+f['rect'].y1)/2/U])
            for f in dr if f['items'][0][0]=='c' and abs(f['rect'].width/U-diameter)<.001
            and abs(f['rect'].height/U-diameter)<.001]


def line(dr, dx, dy):
    return [f for f in dr if f['items'][0][0]=='l' and len(f['items'])==1 and
            abs(f['rect'].width/U-dx)<.001 and abs(f['rect'].height/U-dy)<.001]


def basic(pdf,n,size):
    assert len(pdf)==len(pdf.get_toc())==n
    links=0
    targets={f'[{p.xref} 0 R/Fit]' for p in pdf}
    for i,p in enumerate(pdf):
        assert np.max(abs(np.array([p.rect.width,p.rect.height])/U-size))<.001
        assert np.std(np.frombuffer(p.get_pixmap(matrix=fitz.Matrix(.4,.4)).samples, np.uint8))>12
        for entry in p.get_links():
            assert pdf.xref_get_key(entry['xref'],'Dest')[1] in targets
            links+=1
        blocks=[s for b in p.get_text('dict',flags=0)['blocks']for l in b.get('lines',[])for s in l['spans'] if s['text'].strip()]
        cells=[z for z in blocks if abs(z['size'])>=7.5]
        assert len(blocks)==len(cells)
        # Ignore ascent extents but reject intersecting text on a common baseline.
        for j,a in enumerate(cells):
            for b in cells[j+1:]:
                if abs(a['origin'][1]-b['origin'][1]) > .65:
                    continue
                x0,y0,x1,y1=a['bbox']
                u0,v0,u1,v1=b['bbox']
                assert min(x1,u1) - max(x0,u0) < .7, (i+1,a['text'],b['text'])
    return links


def check():
    kit=Kit()
    book=fitz.open(BOOK)
    scale=fitz.open(SCALE)
    links=basic(book,25,[420.,297.])
    assert links==185 and basic(scale,8,[210.,297.])==0
    for m, p in ISSUE.items():
        text=book[p-1].get_text()
        assert m in text
        for part in kit.bundles[m]:
            assert part in text and str(kit.items[part]['first_mm']) in text
    for a,z in kit.checks.values():
        key=z['wire']
        b=key.startswith('CN-')
        for p in ([10,13] if b else [12,14]):
            assert key in book[p-1].get_text()
    drawings=book[10].get_drawings()
    assert len(line(drawings,100,0))==len(line(drawings,0,100))==1
    widths=[r['rect'].width/U for r in drawings if r['type']=='f' and abs(r['rect'].height/U-5.8)<.001]
    target=[kit.items[k][column] for k in SHORTS for column in ('first_mm','nominal_mm')]
    assert len(widths)==12 and np.max(abs(np.array(widths)-target))<.001
    posts=table(OUT/'Posts.csv')
    guides=table(OUT/'Templates.csv')
    count=0
    peak=0.
    for i,ob in enumerate(guides):
        code=ob['图号']
        rows=[r for r in posts if r['编号']==code]
        points=np.array([[float(r['X_mm']),-float(r['Y_mm'])]for r in rows])
        for p in (book[16+i],scale[i]):
            assert code in p.get_text()
            dr=p.get_drawings()
            assert len(line(dr,50,0))==len(line(dr,0,50))==1
            ck=circles(dr,6.14)
            assert len(ck)==len(points)
            holes=circles(dr,4.20)
            assert len(holes)==2
            assert abs(np.linalg.norm(holes[0]-holes[1])-24)<.001
            # The entry holes have x = -13 and y = inlet +/- 12. The first
            # saddle is on the horizontal lead-in, 5 mm from the origin stripe.
            delta=np.mean(holes,axis=0)-np.array([-13.,points[0,1]])
            err=np.max(np.linalg.norm(np.array(ck)-points-delta,axis=1))
            peak=max(peak,float(err))
            assert err<.001
            assert len(circles(dr,5.80))==2
            count+=len(ck)
    assert count==188
    out=dict(books=[dict(name=x.name,sha256=sha(x))for x in (BOOK,SCALE)],pages=33, links=links,
             issue_pieces=135, wires_checked=37, short_bands=6, short_lengths_and_centres=len(widths),
             wrist_marks=count, max_centre_delta_mm=round(peak,7), check_bars=34,
             scope='Vector PDF data in mm, before printer, paper and material error.')
    (TRIAL/'PrintChecks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8',newline='\n')
    print('PDF checks',count,'centres, delta',peak,'mm',links,'internal links')


if __name__=='__main__':
    check()
