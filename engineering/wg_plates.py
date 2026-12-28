"""Optional 220 mm square build layouts. Geometry only, no printer instructions."""
from itertools import combinations
import json
import math
from pathlib import Path
import zipfile
import numpy as np
import trimesh
from shapely.affinity import rotate, translate
from shapely.geometry import MultiPoint
from .wg_shape import route, footprint, LABELS, KEYS, OUT
from .wg_check import PRINT
from .export import writecsv

PLATES = OUT / 'Beds'
SETUPS = {
    'A': [(1, 85.275, 126.807, 133.613), (2, 210.794, 91.161, 103.46), (3, 111.893, 169.196, 102.174)],
    'B': [(4, 77.654, 132.837, 12.757), (5, 107.208, 117.951, 128.094)],
    'C': [(6, 6.479, 51.074, -48.40), (7, 57.482, 203.552, -1.455), (8, 182.343, 123.585, 270.673)]
}
NAMES = {'A': 'Air', 'B': 'Lock', 'C': 'Leads'}
ARCH = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>"""
RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="r1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" Target="/3D/3dmodel.model"/>
</Relationships>"""


def transform(q, x, y):
    c, s = math.cos(math.radians(q)), math.sin(math.radians(q))
    # 3MF uses row vectors.
    return np.array([[c, s, 0.], [-s, c, 0.], [0., 0., 1.], [x, y, 0.]])


def name(plate):
    return PLATES / f'WG-{plate}-{NAMES[plate]}.3mf'


def instances(plate):
    for n, q, x, y in SETUPS[plate]:
        k = KEYS[n-1]
        stem = LABELS[k] + '-' + k
        mesh = trimesh.load_mesh(PRINT / (stem+'.stl'))
        assert mesh.is_volume and mesh.is_winding_consistent
        matrix = transform(q, x, y)
        assert abs(np.linalg.det(matrix[:3])-1.) < .0000001
        base = footprint(route(k))
        # Include all overhanging details in the separation test. The hole
        # inside the base of WG06 is not used as a packing opportunity.
        assert base.buffer(.01).covers(MultiPoint(mesh.vertices[:, :2]))
        region = translate(rotate(base, q, origin=(0.,0.)), xoff=x, yoff=y)
        yield n, stem, mesh, matrix, region


def build(plate):
    doc = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<model unit="millimeter" xml:lang="en-US" xmlns="{ARCH}">',
           '<metadata name="Title">A350 | Wrist guides | Bed ' + plate + '</metadata>',
           '<metadata name="Description">Geometry only, dry fit. No machine settings or toolpaths.</metadata>',
           '<resources>']
    items = []
    onbed = []
    boxes = []
    for n, stem, m, t, shape in instances(plate):
        onbed.append(shape)
        vertices = m.vertices @ t[:3] + t[3]
        boxes.append([vertices.min(axis=0), vertices.max(axis=0)])
        doc.append(f'<object id="{n}" type="model" name="{stem}" partnumber="{stem}"><mesh><vertices>')
        doc.extend('<vertex x="%.9f" y="%.9f" z="%.9f"/>' % tuple(v) for v in m.vertices)
        doc.append('</vertices><triangles>')
        doc.extend('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in m.faces)
        doc.append('</triangles></mesh></object>')
        coords = ' '.join('%.12f' % u for u in t.flat)
        items.append(f'<item objectid="{n}" transform="{coords}"/>')
    doc.extend(['</resources><build>', *items, '</build></model>'])
    path = name(plate)
    path.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as dest:
        for fn, data in [('[Content_Types].xml', TYPES), ('_rels/.rels', RELS), ('3D/3dmodel.model', '\n'.join(doc))]:
            entry = zipfile.ZipInfo(fn, (2026,12,28,0,0,0))
            dest.writestr(entry, data.encode('utf-8'), zipfile.ZIP_DEFLATED, 7)
    gap = min(a.distance(b) for a,b in combinations(onbed, 2))
    span = np.array([p.bounds for p in onbed])
    margin = min(span[:, :2].min(), 220.-span[:,2:].max())
    assert gap > 7.9 and margin > 7.9
    scene = trimesh.load_scene(path)
    assert len(scene.geometry) == len(items)
    parts = list(scene.dump())
    for k in parts:
        assert k.is_volume and k.is_watertight
    diffs = [min(np.max(np.abs(p.bounds-b)) for p in parts) for b in boxes]
    assert max(diffs) < .001, (path, diffs)
    print(path.name, len(parts), [len(p.faces) for p in parts], 'gap %.4f edge %.4f' % (gap, margin))
    return dict(file=path.name, number=len(parts), gap_mm=math.floor(gap*1000)/1000,
                edge_mm=math.floor(margin*1000)/1000, readback_error_mm=round(max(diffs), 8),
                facets=sum(len(p.faces) for p in parts))


def library_check():
    """Optional independent import by the 3MF Consortium implementation."""
    import lib3mf
    wrapper = lib3mf.get_wrapper()
    print('lib3mf', wrapper.GetLibraryVersion())
    for plate in SETUPS:
        model = wrapper.CreateModel()
        reader = model.QueryReader('3mf')
        reader.SetStrictModeActive(True)
        reader.ReadFromFile(str(name(plate).resolve()))
        if reader.GetWarningCount():
            raise ValueError([reader.GetWarning(i) for i in range(reader.GetWarningCount())])
        it = model.GetBuildItems()
        count = 0
        for i, stem, mesh, t, p in instances(plate):
            assert it.MoveNext()
            obj = it.GetCurrent()
            ref = model.GetMeshObjectByID(obj.GetObjectResourceID())
            assert ref.IsValid() and ref.IsManifoldAndOriented() and ref.GetName() == stem
            assert ref.GetTriangleCount() == len(mesh.faces)
            assert ref.GetVertexCount() == len(mesh.vertices)
            v = obj.GetObjectTransform()
            assert np.max(np.abs(np.array(v.Fields) - t)) < .00003
            count += 1
        assert not it.MoveNext()
        print(plate, count, 'strict import, no warnings')


def run():
    assert sorted(i for setup in SETUPS.values() for i, *_ in setup) == list(range(1,9))
    data = [build(n) for n in SETUPS]
    (PLATES / 'Layouts.json').write_text(json.dumps(data, indent=2)+'\n', encoding='utf8', newline='\n')
    rows = [[a, LABELS[KEYS[i-1]], KEYS[i-1], q, x, y] for a, setup in SETUPS.items() for i,q,x,y in setup]
    writecsv(PLATES / 'Placements.csv', ['盘号','编号','线管','绕Z角度_deg','X平移_mm','Y平移_mm'], rows)


if __name__ == '__main__':
    run()
