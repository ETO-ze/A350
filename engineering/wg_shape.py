"""WG01..08. Open dry-routing templates for one wrist service at a time.
Coordinates in mm: printer frame X = u, Y = -v, Z = d - 76. Right-handed.
No clamps, force fit or assumptions about permanent material deformation.
"""
from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import unary_union

from OCP.gp import gp_Pnt, gp_Vec
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from .geometry import (join, cut, path, cyl, rect, box, props, valid, reduced, sub,
                       move, bake, offset, rx, rz, bbox, transform)
from .fan_geometry import Form, fan, norm
from .export import silent

OUT = fan.D / 'Gauges'
KEYS = ('AH3', 'AH4', 'AH5', 'AHLOCK', 'AHUNLOCK', 'EM', 'SL7', 'SL8')
LABELS = {k: 'WG%02d' % i for i, k in enumerate(KEYS, 1)}
TABLE = offset(z=-76) @ rx(90.)
BASE = 3.2
WEB = 4.0
TARGET = .24
# Small shifts in the uniform arc pitch avoid steep, rapidly changing sections.
SHIFTS = {'AH3': {319: 316, 338: 341}, 'AH4': {166: 164, 187: 190},
          'AH5': {140: 136, 159: 161}, 'SL7': {43: 39}}
ROUND = .55
PAD = 10.8
RED, GOLD = '962639', 'D3A040'


def rotated(p):
    return np.asarray(p) @ TABLE[:3, :3].T + TABLE[:3, 3]


@dataclass
class Seat:
    number: int
    s: float
    p: np.ndarray
    t: np.ndarray
    r: float
    relief: float = .30

    @property
    def pose(self):
        return offset(*self.p) @ rz(math.degrees(math.atan2(self.t[1], self.t[0])))

    @property
    def angle(self):
        return math.asin(self.t[2])

    @property
    def width(self):
        # Side lands are 2.1 mm wide. Top is 0.7 normal mm above the tangent axis.
        return (self.r + self.relief) * math.sqrt(2.) + .7 + 2.1


class Profile:
    def __init__(self, key):
        self.key = key
        self.code = LABELS[key]
        self.g = fan.guides()[key]
        f = self.form = Form(self.g)
        self.L = f.measure(24)
        self.r = self.g.dia / 2
        self.seam = 10.
        self.ends = self.L - np.linalg.norm(self.g.plug - self.g.points[-1])
        self.knots = f.cs.x
        self.offsets = np.r_[10., 10. + np.cumsum([self.integral(a, b) for a, b in zip(
            self.knots, self.knots[1:])])]
        assert abs(self.offsets[-1] - self.ends) < 1.e-8
        stations = np.linspace(5., self.L - 5., round((self.L - 10.)/20.) + 1)
        stations[1:-1] = np.rint(stations[1:-1])
        stations[1:-1] = [SHIFTS.get(key, {}).get(int(s), s) for s in stations[1:-1]]
        assert np.diff(stations).min() >= 15 and np.diff(stations).max() <= 26
        self.seats = [Seat(i + 1, float(a), *self.at(a), self.r) for i, a in enumerate(stations)]
        self.points = rotated(self.g.sample(160))
        self.inlet = self.points[0]
        self.tip = self.points[-1]
        self.dense = self.densify(.045)
        for a in self.seats:
            value = relief_for(self.dense, a)
            a.relief = max(.30, math.ceil((value + .005)*20)/20.)
            assert .30 <= a.relief <= .70, (self.key, a.s, a.relief)

    def densify(self, step):
        f = self.form
        _, speed = f.bound()
        p = f.pos(np.linspace(0., f.end, math.ceil(f.end*speed/step) + 1))
        def line(a, b):
            return np.linspace(a, b, math.ceil(norm(a-b)/step) + 1)
        dense = rotated(np.vstack([line(self.g.anchor, p[0])[:-1], p, line(p[-1], self.g.plug)[1:]]))
        assert norm(np.diff(dense, axis=0)).max() <= step + 1.e-7
        return dense

    def integral(self, a, b):
        return quad(lambda t: np.linalg.norm(self.form.cs(t, 1)), a, b, epsabs=1.e-11, epsrel=1.e-11)[0]

    def at(self, s):
        assert -1.e-8 <= s <= self.L + 1.e-8
        if s <= self.seam:
            t = np.array([1., 0., 0.])
            p = self.g.anchor + s*t
        elif s >= self.ends:
            t = self.g.axes
            p = self.g.plug - (self.L - s)*t
        else:
            i = np.searchsorted(self.offsets, s) - 1
            a = self.knots[i]
            x = brentq(lambda u: self.integral(a, u) + self.offsets[i] - s,
                       a, self.knots[i+1], xtol=1.e-12)
            p = self.form.cs(x)
            v = self.form.cs(x, 1)
            t = v / np.linalg.norm(v)
        return rotated(p), TABLE[:3, :3] @ t


@lru_cache(maxsize=8)
def route(key):
    return Profile(key)


def relief_for(points, a, extra=TARGET):
    # A sphere of radius r+extra is swept along the entire sampled centreline.
    # For each possible section inside the 4 mm slab, minimize the signed
    # separation from both 45 degree walls. Account for the tilt about Y.
    # Flat lands and convex edge rounds only remove stock. The concave
    # root and the manufactured STEP are checked separately in wg_check.
    p = (points-a.p) @ a.pose[:3, :3]
    radius = a.r + extra
    near = (np.abs(p[:, 0]) <= radius + WEB/2) & (np.abs(p[:, 1]) <= radius + 8.5)
    x, y, z = p[near].T
    nx = -math.sin(a.angle) / math.sqrt(2.)
    dx = np.clip(-radius*nx, -WEB/2-x, WEB/2-x)
    lateral = np.sqrt(np.maximum(0., (radius*radius - dx*dx)*(1-nx*nx)))
    need = lateral - nx*(x+dx) + (abs(y) - math.cos(a.angle)*z)/math.sqrt(2.)
    return float(np.max(need) - a.r)


def saddle(a, *, rounded=True):
    # This is a prism in the local inclined direction, cropped on a horizontal
    # plane to penetrate the base. In its normal plane the notch is a 90 deg V.
    ca = math.cos(a.angle)
    lean = math.tan(a.angle)
    apex = -(a.r + a.relief)*math.sqrt(2.)
    half = a.width
    over = half - 2.1
    u = WEB / 2.
    rise = lean * u
    roof = .7 / ca
    zbottom = BASE - .5 - a.p[2]
    section = [(-half, zbottom-12.), (half, zbottom-12.), (half, roof),
               (over, roof), (0., apex/ca), (-over, roof), (-half, roof)]
    w = BRepBuilderAPI_MakeWire()
    pts = [gp_Pnt(-u, y, z-rise) for y, z in section]
    for j, point in enumerate(pts):
        w.Add(BRepBuilderAPI_MakeEdge(pts[j-1], point).Edge())
    post = BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(w.Wire()).Face(),
                                  gp_Vec(WEB, 0., 2*rise)).Shape()
    post = reduced(cut(post, box(-10, 10, -12, 12, zbottom-30, zbottom)))
    assert valid(post)
    if rounded:
        # The horizontal opening stays free. Break all edges touched by a lead.
        fillet = BRepFilletAPI_MakeFillet(post)
        count = 0
        from OCP.TopTools import TopTools_IndexedMapOfShape
        edges = TopTools_IndexedMapOfShape()
        for e in sub(post, TopAbs_EDGE):
            if edges.Contains(e):
                continue
            edges.Add(e)
            lo, hi = bbox(e)
            if hi[2] < zbottom + .0001:
                continue
            fillet.Add(ROUND, TopoDS.Edge_s(e))
            count += 1
        assert count == 17, count
        fillet.Build()
        if not fillet.IsDone():
            raise RuntimeError(('seat fillet', a.number, a.s, a.angle))
        post = reduced(fillet.Shape())
        assert valid(post), a.number
    return bake(post, a.pose)


def footprint(g):
    y = g.inlet[1]
    main = LineString(g.points[:, :2]).simplify(.26).buffer(PAD, quad_segs=6)
    badge = Polygon([(-18,y-19),(-15,y-22),(10,y-22),(13,y-19),
                     (13,y+19),(10,y+22),(-15,y+22),(-18,y+19)])
    a = g.seats[-2]
    cross = a.pose[:2, 1] * 14.
    foot = LineString([a.p[:2]-cross, a.p[:2]+cross]).buffer(5, quad_segs=5)
    area = unary_union([main, badge, foot]).simplify(.095)
    assert area.geom_type == 'Polygon' and area.is_valid and all(x.length > 16 for x in area.interiors), g.key
    assert np.linalg.norm(np.diff(np.array(area.exterior.coords), axis=0), axis=1).min() > .03
    return area


def base_shape(g):
    area = footprint(g)
    pts = list(area.exterior.coords)
    body = path(pts[0], pts[1:-1], 0., BASE)
    for loop in area.interiors:
        pts = list(loop.coords)
        body = cut(body, path(pts[0], pts[1:-1], -1., BASE + 1.))
    y = g.inlet[1]
    return reduced(cut(body, *[cyl(2.1, -1., BASE + 1., -13., y + t) for t in (-12., 12.)]))


def stamp(g):
    # Entry stripe, exit stripe, raised identifier and feed arrow are integral
    # with the print. Nothing protrudes above 4 mm at these markings.
    y = g.inlet[1]
    bottom = BASE - .35
    top = BASE + .8
    yield box(-.55, .55, y-9., y+9., bottom, top)
    a = g.seats[-1]
    t = a.pose.copy()
    t[:3, 3] = [*g.tip[:2], 0.]
    yield bake(box(-.55, .55, -8.8, 8.8, bottom, top), t)
    yield path((-10., y-1.), [(-6., y-1.), (-6., y-3.),
                               (-2., y), (-6., y+3.), (-6., y+1.), (-10., y+1.)], bottom, top)
    for xc, digit in zip((-5.5, 2.5), g.code[-2:]):
        flags = ('abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afegcd', 'abc', 'abcdefg')[int(digit)]
        for stroke in flags:
            x, v = xc, y - 15.4
            if stroke in 'agd':
                v += {'a': 4., 'g': 0., 'd': -4.}[stroke]
                yield box(x-1.58, x+1.58, v-.55, v+.55, bottom, top)
            else:
                x += 2.5 if stroke in 'bc' else -2.5
                v += 2 if stroke in 'bf' else -2
                yield box(x-.55, x+.55, v-1.32, v+1.32, bottom, top)


def make(g):
    base = base_shape(g)
    marks = list(stamp(g))
    pillars = [saddle(a) for a in g.seats]
    # Single grouped fuse, all standing members must overlap only the base.
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    from OCP.TopTools import TopTools_ListOfShape
    args, tools = TopTools_ListOfShape(), TopTools_ListOfShape()
    args.Append(base)
    for p in [*marks, *pillars]:
        tools.Append(p)
    f = BRepAlgoAPI_Fuse()
    f.SetArguments(args)
    f.SetTools(tools)
    f.Build()
    assert f.IsDone()
    part = reduced(f.Shape())
    assert valid(part) and abs(bbox(part)[0, 2]) < 1.e-6, g.key
    return part, pillars, marks


def reference(g):
    """Keep the original clamped cubic and split edges at its natural knots.

    Avoid one long oscillatory revolution seam when classifying a point
    against an entire pipe. The part STEP and print STL omit this reference.
    """
    from OCP.gp import gp_Circ, gp_Dir, gp_Ax2
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
    from .comb_step import spine
    from .export import adaptive_volume
    c = spine(g.form)
    p = [gp_Pnt(*v) for v in [g.g.anchor, g.g.points[0], g.g.points[-1], g.g.plug]]
    w = BRepBuilderAPI_MakeWire()
    w.Add(BRepBuilderAPI_MakeEdge(p[0], p[1]).Edge())
    for a, b in zip(g.knots, g.knots[1:]):
        w.Add(BRepBuilderAPI_MakeEdge(c, a, b).Edge())
    w.Add(BRepBuilderAPI_MakeEdge(p[2], p[3]).Edge())
    section = gp_Circ(gp_Ax2(p[0], gp_Dir(1., 0., 0.)), g.r)
    face = BRepBuilderAPI_MakeFace(BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(section).Edge()).Wire())
    part = BRepOffsetAPI_MakePipe(w.Wire(), face.Face())
    part.Build()
    assert part.IsDone()
    out = bake(reduced(part.Shape()), TABLE)
    assert valid(out) and abs(adaptive_volume(out)/(g.L*math.pi*g.r**2) - 1.) < .00001
    return out
