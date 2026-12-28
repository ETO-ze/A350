"""Read the delivered 99 mm boards without modifying CAD or re-exporting CAM.

A single frame is used throughout. +X east, +Y north, Z=0 at the PCB bottom.
North remains up when the operator turns the holder over about the Y axis.
"""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile
import csv
import hashlib
import math
import re
from shapely.geometry import Polygon, LineString, Point, box
from hardware.FIO.source.rs274 import gp, drills
from a350.spec import ROOT

H = ROOT/'hardware'
F = H/'Flip99'
LABELS = ('S2','FIO')
SIDE = 99.
C = SIDE/2
HOLES = [(3.6,3.6),(95.4,3.6),(95.4,95.4),(3.6,95.4)]
CORNERS = ('SW','SE','NE','NW')
EXPECTED = dict(S2=(366,1144,79,56,623,6,7), FIO=(144,344,108,0,23,4,0))


def read(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f,strict=True))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def xy_top(p):
    return round(p[0],5),round(SIDE-p[1],5)


def project(p,side):
    x,y=p
    assert side in ('Top','Bottom')
    return (x if side=='Top' else SIDE-x),y


def by(rows,k):
    r = {p[k]:p for p in rows}
    assert len(r)==len(rows)
    return r


class Cam:
    def __init__(self,z,ext):
        self.name, = [k for k in z.namelist() if k.endswith(ext)]
        self.data = z.read(self.name)

    def read_text(self,encoding):
        return self.data.decode(encoding)


@dataclass(frozen=True)
class Body:
    ref:str
    x:float
    y:float
    w:float
    h:float
    low:float
    high:float
    shape:str
    side:str
    process:str
    part:str
    value:str
    outline:object


@dataclass(frozen=True)
class Pad:
    ref:str
    pin:str
    net:str
    x:float
    y:float
    drill:float
    slot:float
    face:str
    top:object
    rear:object

    @property
    def id(self):
        return self.ref+'.'+self.pin if self.ref else self.pin

    @property
    def site(self):
        return self.x,self.y

    @property
    def work(self):
        return 'Bottom' if self.face=='Both' else self.face

    def window(self,side):
        return self.top if side=='Top' else self.rear

    def bore(self):
        if not self.drill:
            return None
        return oblong(self.x,self.y,self.drill,self.slot or self.drill)


def oblong(x,y,w,h):
    r = min(w,h)/2.
    a,b = w/2-r,h/2-r
    return (Point(x,y) if a==b==0 else LineString([(x-a,y-b),(x+a,y+b)])).buffer(r,quad_segs=64)


def opening(q,ap):
    x,y = q
    k,d = ap
    if k=='C':
        return Point(q).buffer(d[0]/2,quad_segs=96)
    if k=='O':
        return oblong(x,y,*d)
    if k=='R':
        return box(x-d[0]/2,y-d[1]/2,x+d[0]/2,y+d[1]/2)
    assert k=='RoundRect',k
    diameter,a,b,c,e = d
    return Polygon([(x+u,y+v) for u,v in [(a,b),(c,e),(-a,-b),(-c,-e)]]).buffer(diameter/2,quad_segs=40)


def copper(z,ext):
    # Isolate pad flashes. Track, pour, NPTH and free-via features must not
    # increase the available annular land in our point-of-contact test.
    g = Cam(z,ext)
    text = g.data.decode('utf-8-sig').splitlines()
    assert text.count('G04 Pad Start*')==text.count('G04 Pad End*')==1
    first = text.index('G04 Pad Start*')
    last = text.index('G04 Pad End*')
    hdr = [s for s in text[:first] if s.startswith(('%ADD','%FSLAX','%MOMM','%AMRoundRect'))]
    g.data = '\n'.join(hdr+text[first:last+1]+['M02*']).encode('utf8')
    return flashes(g)


def flashes(file):
    out = {}
    for typ,geo,kind,p,ap,_ in gp(file):
        assert typ=='pad' and kind=='Pad', (file.name,typ,kind)
        q = xy_top(p)
        assert q not in out
        g = opening(q,ap)
        assert g.is_valid and g.area>0 and abs(g.area/geo.area-1)<.0015
        out[q] = g
    return out


def ipc_map(file):
    coords,via,npth,spare = {}, {}, {}, []
    for line in file.read_text(encoding='utf-8-sig').splitlines():
        kind = line[:3]
        if kind not in ('317','327','367'):
            continue
        x,y = (int(z)*.00254 for z in re.search(r'X\s*(\d+)Y\s*(\d+)X',line).groups())
        ref,pin,net = line[20:26].strip(),line[27:31].strip(),line[3:20].strip()
        dia = int(line[33:37])*.00254 if kind!='327' else 0.
        if kind=='367' or ref=='VIA':
            sel = npth if kind=='367' else via
            assert (x,y) not in sel
            sel[(x,y)] = dia
        elif not ref:
            assert not pin and line[38:41]=='A01' and kind=='327'
            spare.append((net,x,y,dia))
        else:
            assert (ref,pin) not in coords and ref and pin
            assert (kind=='317')==(line[38:41]=='A00')
            coords[ref,pin] = (net,x,y,dia,{'A00':'Both','A01':'Top','A06':'Bottom'}[line[38:41]])
    return coords,via,npth,spare


def match_drill(coords,hits):
    greatest = 0.
    assert len(coords)==len(hits)
    for r,diam in coords.items():
        p = min(hits,key=lambda t:math.dist(t,r))
        err = math.dist(p,r)
        assert err<.002 and abs(diam-hits[p])<.0013, (p,r,hits[p],diam)
        greatest=max(greatest,err)
        hits.pop(p)
    assert not hits
    return greatest


class Data:
    def __init__(self,label):
        self.key = label
        root = H/label
        cam, = root.glob('Fabrication/*-Gerber.zip')
        ipc, = root.glob('Fabrication/*.ipc')
        pnp,env = root/'Assembly/Placement.csv',root/'Mechanical/Envelope.csv'
        src = root/'Documents'/('Pads.csv' if label=='S2' else 'Pin-Net.csv')
        self.source = {p.relative_to(ROOT).as_posix():sha(p) for p in
                       (cam,ipc,pnp,env,src,root/'pcb/PCB1.epcb2')}
        self.pnp = by(read(pnp),'Designator')
        self.bodies = {}
        for b in read(env):
            ref = b['Reference']
            item = self.pnp[ref]
            x,y,w,h,low,high = [float(b[t]) for t in ('Body_center_X_mm','Body_center_Y_mm','Width_X_mm',
                                                    'Depth_Y_mm','Z_min_mm','Z_max_mm')]
            key = b['Assembly_side']
            assert key==item['Layer'] and (low==1.6 if key=='Top' else high==0.) and low<high
            if b['Geometry']=='box':
                shape = box(x-w/2,y-h/2,x+w/2,y+h/2)
            else:
                assert b['Geometry']=='cylinder' and w==h
                shape = Point(x,y).buffer(w/2,quad_segs=96)
            assert ref not in self.bodies
            self.bodies[ref] = Body(ref,x,y,w,h,low,high,b['Geometry'],key,item['Process'],
                                    item['MPN'],item['Value'],shape)
        assert self.pnp.keys()==self.bodies.keys()
        with ZipFile(cam) as z:
            edges = [r[5] for r in gp(Cam(z,'.GKO'))]
            assert len(edges)==4 and {xy_top(p) for line in edges for p in line}=={(0.,0.),(99.,99.),(0.,99.),(99.,0.)}
            assert all(math.isclose(math.dist(*r),99) for r in edges)
            top,rear = flashes(Cam(z,'.GTS')),flashes(Cam(z,'.GBS'))
            self.copper = dict(Top=copper(z,'.GTL'),Bottom=copper(z,'.GBL'))
            for side,mask in [('Top',top),('Bottom',rear)]:
                assert mask.keys()==self.copper[side].keys()
                for q,pad in self.copper[side].items():
                    assert mask[q].intersects(pad) and pad.contains(Point(q)), (label,side,q)
            self.slots = {}
            self.npth = {xy_top(p):d for p,d in drills(Cam(z,'_NPTH_Through.DRL')).items()}
            self.pth = {xy_top(p):d for p,d in drills(Cam(z,'_PTH_Through.DRL'),self.slots).items()}
            self.slots = {xy_top(p):d for p,d in self.slots.items()}
        assert {p for p,d in self.npth.items() if d==3.2}==set(HOLES)
        assert len(self.slots)==(4 if label=='S2' else 0)
        self.masks = dict(Top=top,Bottom=rear)
        coords,via,npth,spare = ipc_map(ipc)
        for p in self.npth:
            for g in top,rear:
                assert g[p].contains(Point(p)) and g[p].area>math.pi*(self.npth[p]/2)**2
        self.npth_delta = match_drill(npth,self.npth.copy())
        self.pads, self.holes, self.misc = {}, {}, []
        mids = self.pth.copy()
        worst=0.
        for r in read(src):
            ref,pin = r['Designator' if label=='S2' else 'Ref'],r['Pin']
            net,xx,yy,dia,side = coords.pop((ref,pin))
            assert net==('N/C' if r['Net']=='NC' else r['Net']), (label,ref,pin,net,r['Net'])
            if label=='S2':
                q = float(r['X_mm']),float(r['Y_mm'])
                assert side==r['Copper_side'] and float(r['Slot_overall_mm'] or 0)==self.slots.get(q,0.)
            else:
                q = xy_top((float(r['FromLeft_mm']),float(r['FromTop_mm'])))
            delta = math.dist(q,(xx,yy))
            assert delta<.002 and ref in self.bodies,(label,r,q,xx,yy)
            worst = max(worst,delta)
            drill = float(r['Drill_mm'] or 0)
            assert abs(drill-dia)<.0013 and bool(drill)==(side=='Both')
            assert (q in top)==(side!='Bottom') and (q in rear)==(side!='Top'),(label,r,q)
            assert self.pnp[ref]['Layer']==('Top' if drill else side)
            if drill:
                assert drill==mids.pop(q)
                self.holes[q]=drill
            pad=Pad(ref,pin,net,*q,drill,self.slots.get(q,0.),side,top.get(q),rear.get(q))
            if drill:
                assert pad.top.contains(pad.bore()) and pad.rear.contains(pad.bore())
                for layer in self.copper.values():
                    assert layer[q].contains(pad.bore())
            assert pad.id not in self.pads
            self.pads[pad.id]=pad
        assert not coords and self.pnp.keys()=={p.ref for p in self.pads.values()}
        self.ipc_delta = worst
        self.via_delta = match_drill(via,mids.copy())
        self.vias=mids
        left=set(top)-{p.site for p in self.pads.values()}-set(self.npth)
        assert not set(rear)-{p.site for p in self.pads.values()}-set(self.npth)
        for j,(net,x,y,dia) in enumerate(spare,1):
            q = min(left,key=lambda p: math.hypot(p[0]-x,p[1]-y))
            assert math.dist(q,(x,y))<.002 and not dia
            self.misc.append(Pad('',f'@{j}',net,*q,0.,0.,'Top',top[q],None))
            left.remove(q)
        assert not left
        n=(len(self.pnp),len(self.pads),len(self.holes),sum(1 for p in self.pads.values() if p.face=='Bottom'),
           len(self.vias),len(self.npth),len(self.misc))
        assert n==EXPECTED[label], n
        for name,b in self.bodies.items():
            first = self.pads[name+'.1']
            r = self.pnp[name]
            assert math.dist((float(r['Pad1_X_mm']),float(r['Pad1_Y_mm'])),first.site)<.002
            assert r['Pad1_net'] in (first.net,'NC' if first.net=='N/C' else first.net), (name,r['Pad1_net'],first.net)
        self.info=dict(components=n[0],solder_pads=n[1],through_pads=n[2],rear_smd_pads=n[3],
                       vias=n[4],non_plated=n[5],unassigned_openings=n[6],plated_slots=len(self.slots),
                       mask_openings=[len(top),len(rear)],max_pad_cam_ipc_delta_mm=round(worst,7),
                       max_via_delta_mm=round(self.via_delta,7),max_npth_delta_mm=round(self.npth_delta,7))


@lru_cache(None)
def data(label):
    return Data(label)


if __name__=='__main__':
    for key in LABELS:
        print(key,data(key).info)
