"""Check one-way extraction of a model cable from a printed WG open template."""
from pathlib import Path
import csv
import json
import math
import numpy as np
import trimesh
from shapely.geometry import Polygon, MultiPoint
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopAbs import TopAbs_SHELL
from .geometry import ry
from .wg_shape import (route, make, reference, silent, sub, props, valid, bbox, offset,
                       rz, bake, cyl, KEYS, OUT, WEB, BASE, TARGET, norm)
from .export import export_step, triangles, writecsv, adaptive_volume

PRINT = OUT / 'Print'
PAIRS = OUT / 'Reference'
AIR = 9.0
LENGTH = 35.
TAIL = 65.


def gap(p, q):
    d = BRepExtrema_DistShapeShape(p, q)
    assert d.IsDone() and not d.InnerSolution() and d.Value() > 0
    return d.Value()


def load_step(path, n):
    read = STEPControl_Reader()
    assert read.ReadFile(str(path)) == IFSelect_RetDone
    assert read.TransferRoots()
    v = sorted(sub(read.OneShape()), key=lambda a: bbox(a)[0, 2])
    assert len(v) == n and all(valid(a) for a in v)
    return v


def mesh_write(g, part, path):
    vs, faces = triangles(part, tol=.018, angle=.16)
    raw = trimesh.Trimesh(vs, faces)
    # Analytic fillet poles may produce triangles with two coincident vertices.
    # Only remove collapsed facets. Never fill a hole or move a surface to pass.
    good = raw.nondegenerate_faces(height=1.e-7)
    collapsed = int((~good).sum())
    if collapsed:
        assert raw.area_faces[~good].max() < 1.e-10
    raw.update_faces(good)
    raw.remove_unreferenced_vertices()
    assert raw.is_volume and raw.body_count == 1
    raw.export(path, file_type='stl')
    return collapsed


def read_mesh(g, part, path):
    m = trimesh.load_mesh(path, file_type='stl')
    assert m.is_volume and m.is_watertight and m.is_winding_consistent and m.body_count == 1
    assert m.euler_number == (-4 if g.key == 'EM' else -2)
    assert np.all(m.nondegenerate_faces(height=1.e-7)) and np.all(m.unique_faces())
    delta = abs(m.bounds - bbox(part)).max()
    assert delta < .04, delta
    assert np.ptp(m.bounds[:, :2], axis=0).max() <= 204.
    assert m.bounds[0, 2] == 0.
    v, centre = props(part)
    assert abs(m.volume/v - 1) < .002
    hull = MultiPoint(m.vertices[m.vertices[:, 2] == 0., :2]).convex_hull
    from shapely.geometry import Point
    cog = Point(centre[:2])
    assert hull.contains(cog)
    # Chord facets at the fillet seam can tilt slightly outward. Measure them,
    # reject any over 20 degrees from vertical or more than .12 mm high.
    wall = m.triangles[:, :, 2].max(axis=1) > .01
    nz = m.face_normals[wall, 2].min()
    incl = wall & (m.face_normals[:, 2] < -.01)
    rise = float(np.ptp(m.triangles[incl, :, 2], axis=1).max(initial=0))
    assert nz > -math.sin(math.radians(20)) and rise <= .12, (nz, rise)
    return m, dict(facets=len(m.faces), mesh_cm3=round(float(m.volume)*.001, 5),
                   step_cm3=round(v*.001, 5), box_delta_mm=round(float(delta), 6),
                   bed_hull_mm=round(hull.exterior.distance(cog), 4),
                   above_bed_min_normal_z=round(float(nz), 5), outward_facet_rise_mm=round(rise, 6))


def roof(tri, seat):
    """Check the entire triangle against the piecewise linear envelope.

    The rounded V bottom lies below w = -sqrt(2)*(r+relief) + 0.40.
    Outside that root the actual surface must not cross either straight flank.
    The maximum of each affine piece occurs at an original vertex or a
    crossing of a triangle edge with one of the two break planes.
    """
    c, s = math.cos(seat.angle), math.sin(seat.angle)
    b = math.sqrt(2.)*(seat.r + seat.relief)
    y = tri[:, :, 1]
    w = c*tri[:, :, 2] - s*tri[:, :, 0] + b
    worst = np.max(w - np.maximum(abs(y), .40))
    for level in (-.4, .4):
        yn, wn = np.roll(y, -1, axis=1), np.roll(w, -1, axis=1)
        mask = (y-level)*(yn-level) < 0
        if np.any(mask):
            t = (level-y[mask])/(yn[mask]-y[mask])
            worst = max(worst, np.max(w[mask] + t*(wn[mask]-w[mask]) - .4))
    assert worst < .001, (seat.number, worst)
    return float(worst)


def sweep_bound(g, seat):
    """A union of balls overbounds the lead. Minimize wall and root distances.

    Intersect each ball with the pillar's closed X slab. The projection of
    -normal*radius onto X is clamped to the slab. In YZ the full remaining
    disk is used, conservatively ignoring the finite side lands. Lifting in
    +Z strictly increases separation from each plane. Restricting |Y| only
    discards balls with no possible overlap in that axis, at any height.
    """
    p = (g.dense-seat.p) @ seat.pose[:3, :3]
    radius = seat.r + TARGET
    mask = ((np.abs(p[:, 0]) <= radius + WEB/2 + .001) &
            (np.abs(p[:, 1]) <= radius + 8.6))
    p = p[mask]
    c, s = math.cos(seat.angle), math.sin(seat.angle)
    values = []
    for side in (-1., 0., 1.):
        n = np.array([-s, side, c])
        scale = np.linalg.norm(n)
        n /= scale
        b = (math.sqrt(2.) * (g.r + seat.relief) - (.4 if side == 0. else 0.) - .001)/scale
        dx = np.clip(-radius*n[0], -WEB/2-.001-p[:, 0], WEB/2+.001-p[:, 0])
        disk = np.sqrt(np.maximum(0., radius*radius - dx*dx))
        signed = p@n + b + n[0]*dx - disk*np.linalg.norm(n[1:])
        values.append(float(signed.min()))
    assert min(values) > .001, (g.key, seat.number, values)
    return min(values)


def horizontal_box(point, direction, length, r):
    u = direction[:2] / np.linalg.norm(direction[:2])
    perp = r*np.array([-u[1], u[0]])
    assert abs(direction[2]) < 1.e-8
    q = point[:2]
    return Polygon([q-perp, q+perp, q+length*u+perp, q+length*u-perp])


def extraction(g, mesh):
    """Check all triangles, not only the analytic pre-fillet model."""
    tri = mesh.triangles
    tri = tri[tri[:, :, 2].max(axis=1) > 4.001]
    count = np.zeros(len(tri), dtype=int)
    worst, margin = -np.inf, np.inf
    upstream = horizontal_box(g.inlet, -g.seats[0].t, TAIL, g.r)
    plug = horizontal_box(g.tip, g.seats[-1].t, LENGTH, AIR)
    upper = [upstream, plug]
    z = [g.inlet[2]-g.r, g.tip[2]-AIR]
    vertical = np.array(z)-4.001
    for a in g.seats:
        transform = a.pose[:3, :3]
        # Broad phase against the horizontal bounding circle, then exact slab.
        near = np.max(np.linalg.norm(tri[:, :, :2] - a.p[:2], axis=2), axis=1) < 9.
        local = (tri[near] - a.p) @ transform
        sel = (np.abs(local[:, :, 0]).max(axis=1) < WEB/2 + .001) & (
            np.abs(local[:, :, 1]).max(axis=1) < a.width + .001)
        assert sel.any()
        count[np.where(near)[0][sel]] += 1
        assert a.width < 8.5
        worst = max(worst, roof(local[sel], a))
        margin = min(margin, sweep_bound(g, a))
        # Full-height bounding boxes enclose each post. Upward translation of
        # either cylindrical witness cannot decrease the vertical separation.
        band = Polygon([a.p[:2] + transform[:2, :2] @ [j, k] for j, k in
                       [(-2.001,-a.width-.001), (2.001,-a.width-.001),
                        (2.001,a.width+.001), (-2.001,a.width+.001)]])
        high = float((local[sel] @ transform.T)[:, :, 2].max()) + a.p[2]
        for i, rect in enumerate(upper):
            vertical[i] = min(vertical[i], math.hypot(band.distance(rect), max(0., z[i]-high)))
    assert np.all(count == 1), (g.key, np.unique(count, return_counts=True))
    assert min(vertical) > .2, (g.key, vertical)
    assert np.min(g.dense[:, 2]) - g.r - 4.001 > TARGET
    # Analytic speed bound gives <= .045 mm of arc between centres, so
    # subtract .0225 mm for the distance from any centre to a sampled one.
    return dict(open_triangles=len(tri), roof_max_error_mm=round(max(0., worst), 6),
                sphere_extra_mm=TARGET, plane_residual_mm=round(margin, 6),
                mesh_lift_lower_mm=round(TARGET-.0225, 5),
                inlet_lift_lower_mm=math.floor(vertical[0]*1000)/1000,
                outlet_lift_lower_mm=math.floor(vertical[1]*1000)/1000)


def check_one(g):
    code = g.code
    part, supports, marks = make(g)
    wire = reference(g)
    stem = code + '-' + g.key
    bare = PRINT / (stem + '.step')
    stl = PRINT / (stem + '.stl')
    pair = PAIRS / (stem + '-Fit.step')
    print('build', stem, flush=True)
    item = (stem, part, '9A2637')
    export_step([item], bare)
    export_step([item, ('REF-ONLY-' + g.key, wire, 'E6BA5B')], pair, adaptive=True)
    removed = mesh_write(g, part, stl)
    obj, = load_step(bare, 1)
    saddle, lead = load_step(pair, 2)
    assert abs(adaptive_volume(obj) - adaptive_volume(saddle)) < .0001
    assert abs(adaptive_volume(lead)/(g.L*math.pi*g.r**2) - 1.) < 1.e-5
    assert abs(bbox(obj)-bbox(saddle)).max() < 1.e-5
    mesh, tested = read_mesh(g, obj, stl)
    result = dict(code=code, service=g.key, diameter_mm=2*g.r, free_mm=round(g.L, 5),
                  supports=len(supports), box_mm=np.ptp(bbox(obj), axis=0).round(5).tolist(),
                  removed_zero_area=removed, **tested, **extraction(g, mesh))
    print('mesh', stem, result['facets'], flush=True)
    # The trial envelope at either end is horizontal. No connector geometry
    # is implied, and nothing in this check requires a real harness to move.
    out = g.seats[-1]
    theta = math.degrees(math.atan2(out.t[1], out.t[0]))
    inlet = bake(cyl(g.r, -TAIL, 0.), offset(*g.inlet) @ ry(90.))
    plug = bake(cyl(AIR, 0., LENGTH), offset(*g.tip) @ rz(theta) @ ry(90.))
    result['inlet_step_mm'] = round(gap(inlet, saddle), 5)
    result['outlet_step_mm'] = round(gap(plug, saddle), 5)
    result['end_pair_mm'] = round(gap(plug, inlet), 5)
    assert min(result['inlet_step_mm'], result['outlet_step_mm']) > 2.9
    shell = [next(sub(p, TopAbs_SHELL)) for p in (saddle, lead)]
    result['step_min_mm'] = round(gap(saddle, lead), 6)
    assert abs(result['step_min_mm'] - gap(*shell)) < .00001
    assert result['step_min_mm'] >= .21
    # Read all station gaps using the same reimported reference, independently
    # of the trimmed faces where each post is bonded into the sole.
    records = []
    for s, post in zip(g.seats, supports):
        clearance = gap(lead, post)
        assert .21 <= clearance <= .50, (stem, s.number, clearance)
        records.append([g.code, g.key, s.number, round(s.s, 5), *s.p.round(5), *s.t.round(7),
                        round(math.degrees(s.angle), 4), s.relief, round(clearance, 6)])
    assert abs(min(v[-1] for v in records) - result['step_min_mm']) < .001, result
    print('pass', stem, result['step_min_mm'], 'mm', flush=True)
    return result, records


def run():
    silent()
    PRINT.mkdir(parents=True, exist_ok=True)
    PAIRS.mkdir(parents=True, exist_ok=True)
    results = []
    stations = []
    for k in KEYS:
        result, rows = check_one(route(k))
        results.append(result)
        stations.extend(rows)
    assert len(stations) == 94
    writecsv(OUT / 'Posts.csv',
             '编号 线管 托号 弧长_mm X_mm Y_mm Z_mm 切向X 切向Y 切向Z 仰角_deg V面退让_mm 表面间隙_mm'.split(), stations)
    writecsv(OUT / 'Templates.csv',
             '图号 线管 设计外径_mm K26至端点_mm 托点数 宽X_mm 深Y_mm 高Z_mm 实体_cm3 最小间隙_mm'.split(),
             [[r['code'], r['service'], r['diameter_mm'], r['free_mm'], r['supports'], *r['box_mm'],
               r['step_cm3'], r['step_min_mm']] for r in results])
    doc = dict(frame='X=u, Y=-v, Z=d-76 (mm)', independent_articles=8, stations=len(stations),
               nominal_only=True, inlet_straight_mm=TAIL, outlet_round_probe_d_mm=2*AIR, outlet_probe_length_mm=LENGTH,
               extraction='Simultaneous +Z translation of the nominal wire or hose and two end gauges relative to the stationary STL. Independent fixtures.',
               exclude='Actual plugs, bends outside this free section, retention, labour, pressure, recovery and material strain.',
               references='The 8 STEP files in Reference contain a separate reference wire and must not be printed.',
               minimum_step_mm=min(r['step_min_mm'] for r in results), templates=results)
    (OUT / 'Verification.json').write_text(json.dumps(doc, indent=2) + '\n', encoding='utf-8', newline='\n')
    print('8 parts, 8 STL, 8 reference pairs;', len(stations), 'supports', doc['minimum_step_mm'], 'mm')


if __name__ == '__main__':
    run()
