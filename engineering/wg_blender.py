"""Transfer the verified WG solids and the original K26 coupon to Blender."""
import hashlib
import json
import numpy as np
import trimesh
from .wg_shape import route, KEYS, TABLE, fan, bake, bbox, silent, offset, cyl
from .wg_check import AIR, LENGTH, TAIL, load_step, PAIRS, PRINT, OUT
from .export import triangles, adaptive_volume
from .geometry import ry, rz
from .workcell import document, load, labels, labelname

ROOT = fan.s.ROOT
TARGET = ROOT / 'build/blender/WG'
K26 = ROOT / 'assembly/Q1C/Bench/K26-Curved.step'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run():
    silent()
    TARGET.mkdir(parents=True, exist_ok=True)
    doc, st = document()
    load(K26, doc)
    original = {labelname(l): bake(st.GetShape_s(l), TABLE) for l in labels(st)}
    assert len(original) == 41
    sources = {K26.relative_to(ROOT).as_posix(): digest(K26)}
    rows, cache, specs = {}, {}, {}
    def put(k, m):
        assert k not in rows
        index = str(len(rows))
        vs = np.ascontiguousarray(m.vertices, np.float32)
        fs = np.ascontiguousarray(m.faces, np.int32)
        cache['v'+index] = vs
        cache['f'+index] = fs
        rows[k] = dict(index=index, count=len(vs), triangles=len(fs),
                       bounds=m.bounds.round(6).tolist())

    def cad(k, shape):
        vs, fs = triangles(shape, tol=.018, angle=.16)
        m = trimesh.Trimesh(vs, fs)
        m.update_faces(m.nondegenerate_faces(height=1.e-8))
        m.remove_unreferenced_vertices()
        assert np.max(abs(bbox(shape) - m.bounds)) < .04
        put(k, m)
    for k in KEYS:
        g = route(k)
        stem = g.code + '-' + k
        file = PAIRS / (stem + '-Fit.step')
        stl = PRINT / (stem + '.stl')
        for path in (file, stl):
            sources[path.relative_to(ROOT).as_posix()] = digest(path)
        gauge, lead = load_step(file, 2)
        print(g.code, k, flush=True)
        m = trimesh.load_mesh(stl)
        assert abs(adaptive_volume(gauge)-m.volume) < m.volume*.002
        put(g.code, m)
        cad(k, lead)
        # The differing number of surface patches must not change the two
        # end faces or gross geometry relative to the original closed coupon.
        err = np.max(abs(bbox(lead)-bbox(original[k])))
        vol = abs(adaptive_volume(lead)/adaptive_volume(original[k]) - 1.)
        assert err < .003 and vol < .00001, (k, err,vol)
        a = g.seats[-1]
        theta = np.degrees(np.arctan2(a.t[1], a.t[0]))
        inlet = bake(cyl(g.r, -TAIL, 0.), offset(*g.inlet) @ ry(90.))
        plug = bake(cyl(AIR, 0., LENGTH), offset(*g.tip) @ rz(theta) @ ry(90.))
        cad('in/' + k, inlet)
        cad('out/' + k, plug)
        specs[k] = dict(code=g.code, length_mm=g.L, od_mm=g.r*2, inlet=g.inlet.tolist(),
                        outlet=g.tip.tolist(), tangent=a.t.tolist(),
                        support_centres=[a.p.tolist() for a in g.seats],
                        centreline=g.dense[::20].round(5).tolist()+[g.tip.tolist()],
                        box_delta_mm=round(float(err),7), volume_delta_ppm=round(float(vol*1.e6),3))
    for k, shape in original.items():
        cad('K26/'+k, shape)
    np.savez_compressed(TARGET / 'geometry.npz', **cache)
    raw = dict(parts=rows, gauges=specs, sources=sources)
    (TARGET / 'index.json').write_text(json.dumps(raw, indent=1),encoding='utf8')
    print(len(rows), 'meshes', sum(r['count'] for r in rows.values()), 'vertices')


if __name__ == '__main__':
    run()
