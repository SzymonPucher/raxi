"""Paving of the Rynek, ul. Jana Pawła II and ul. Krakowska for build_main_square.py.

The real square is paved with 10 cm granite setts. Two grids lie across each other: the medieval one,
turned 25.5 degrees, and the present one, parallel to the house fronts. Pale slabs mark the walls of
the old town hall. All of it was measured from satellite images and is written down here as lines and
polygons in map metres (x = east, z = south).

`Paving` turns that into ground meshes, which are cut along the triangles of the game's height map so
that they fit the terrain exactly, and into two grey pictures that all of them share:

    pattern  what does not repeat: the old town hall, drains, rings, cobbles. White is pale granite,
             black dark setts, middle grey the ordinary stone. Read once per sett, so lines stay sharp.
    shade    light and dirt, middle grey = neutral

The lines of the two grids repeat, so the game draws them itself (MainSquare.ts). Each mesh says
which grid lies where: 1000, 2000 or 3000 m are added to the sideways coordinate of its setts.
"""

import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from carkit import to_blender

# Height map of the game: 4000 m across in 280 cells, each split along the same diagonal
HALF_WORLD = 2000
CELL = 4000 / 280

ATLAS = 2048
DENSITY = 9.2  # pixels per metre
STONE = 0.1

# The two grids: origin on a crossing of double lines and angle of the cross lines. The distances
# between the lines are in MainSquare.ts.
OLD_GRID = dict(kind=1, origin=(34.1, 119.3), angle=25.5)
NEW_GRID = dict(kind=2, origin=(50.3, 136.1), angle=11.2)
STREET, PLAIN = 3, 0

# Where the medieval grid shows: most of the north-west, inside the old town hall and in three patches
OLD_AREAS = [
    [(0, 98), (0, 126), (24.9, 127.2), (30.5, 129.6), (38, 131.3), (45.3, 131.3), (49.8, 132.5), (51, 129.6), (53, 122.6),
     (58.2, 124.9), (62.75, 127.2), (75, 130), (86, 100), (92, 70), (78, 66), (50, 56), (40, 76), (26, 100)],
    [(33.7, 136.9), (39.5, 131.2), (45, 132.2), (40.9, 149.5), (31.7, 147.1)],
]
OLD_PATCHES = [
    [(56.1, 130.3), (60.0, 132.1), (57.9, 136.3), (54.2, 134.6)],
    [(51.75, 139.9), (55.5, 141.4), (53.1, 145.8), (49.8, 144.2)],
    [(43.1, 147.6), (50.85, 150.9), (48.8, 155.3), (46.4, 160.3), (38.6, 156.8), (40.6, 151.9)],
]
# Framed squares of plain setts in the medieval part
FRAMED = [
    [(46.3, 102.4), (50.9, 103.3), (50.2, 107.8), (45.7, 107.0)],
    [(51.7, 103.4), (56.3, 104.2), (55.5, 108.8), (50.8, 108.0)],
    [(46.9, 97.0), (52.0, 97.9), (51.2, 102.5), (46.4, 101.7)],
    [(57.5, 98.9), (62.3, 99.8), (61.5, 104.4), (56.9, 103.7)],
    [(39.1, 112.1), (43.8, 112.9), (43.0, 117.5), (38.2, 116.7)],
    [(43.3, 173.6), (48.0, 174.6), (47.0, 179.2), (42.3, 178.2)],
]
# Double lines that leave the grid
DOUBLE_LINES = [
    [(40.8, 100.0), (44.1, 101.1), (46.2, 101.95), (51.3, 102.9), (56.6, 103.95), (60, 104.6), (66.5, 107.2)],
    [(45.2, 107.4), (45.65, 105.9), (46.2, 101.95), (47.0, 97.0), (48.2, 90.5)],
    [(50.45, 108.1), (51.3, 102.9), (52.1, 97.8), (53.4, 91.0)],
    [(45.2, 107.4), (50.45, 108.1), (55.7, 109.1)],
    [(37.6, 117.0), (43.0, 118.0), (44.2, 112.4)],
]
# Outline of the old town hall in pale slabs: polyline and width
TOWN_HALL = [
    ([(39.4, 131.2), (45.4, 132.3)], 0.9),
    ([(45.0, 131.9), (40.85, 149.6)], 0.9),
    ([(30.2, 147.2), (41.2, 149.6)], 0.8),
    ([(33.8, 136.6), (31.6, 147.3)], 1.0),
    ([(33.7, 136.9), (39.9, 138.5)], 0.8),
    ([(38.8, 131.2), (34.5, 148.1)], 0.9),
    ([(37.2, 140.6), (40.2, 141.3)], 0.7),
    ([(39.5, 138.3), (38.8, 141.2)], 0.7),
    ([(39.8, 140.3), (43.1, 141.0)], 0.6),
    ([(32.6, 141.9), (42.0, 144.3)], 0.7),
]
# Stone channel that crosses the whole square
DRAIN = [(74.3, 88.5), (73, 92), (67.5, 105.5), (62, 119), (60.2, 122), (57.6, 126), (56.3, 133), (55.4, 137.2), (54.2, 142.9),
         (53.0, 148.6), (51.9, 153.6), (50.6, 158.5), (49.2, 165), (47.6, 173), (45.2, 183.5)]
# Rings of dark setts: centre and radii
RINGS = [((55.5, 185.0), (3, 5, 7)), ((71.0, 84.0), (3, 5)), ((47.2, 226.2), (2.0, 4.4, 7.0, 15.2)), ((116.5, 9.5), (3, 6))]
MANHOLES = [(42.2, 106.9), (53.8, 106.4), (50.7, 112.9), (61.5, 116.6), (35.6, 119.6), (58.3, 134.9), (55.2, 150.6), (48.3, 154.2),
            (27.5, 178), (38.5, 180), (42.5, 228), (95.6, 50.5), (107.8, 14.5), (117.2, -22.5), (127, -80.5), (126.4, -109), (81.5, 241.2)]

# Streets: centre lines that the setts follow
STREETS = {
    'JanaPawla': [(80.5, 78.0), (93.3, 51.6), (102.0, 30.0), (109.0, 8.0), (113.0, -7.5), (118.6, -29.0), (123.4, -48.0), (127.4, -66.0),
                  (127.8, -84.0), (127.9, -124.0)],
    'Krakowska': [(1.0, 232.6), (30.0, 230.5), (47.0, 230.0), (60.0, 234.6), (92.0, 247.0), (118.0, 259.5)],
    'Passage': [(53.6, 190.0), (50.6, 206.5), (47.2, 226.0)],
    'Alley': [(72.0, 103.0), (102.5, 114.2), (136.0, 126.6)],
}
# Rough cobbles run beside the row of lamps and benches
FURNITURE_LINES = {
    'JanaPawla': [(86.0, 68.5), (91.9, 55.8), (97.5, 42.3), (104.2, 29.2), (108.4, 14.5), (112.5, -0.5), (116.5, -15.2), (120.1, -29.3),
                  (123.6, -43.6), (127.2, -58.3), (127.4, -72.6), (127.4, -87.8), (127.7, -102.4), (127.3, -120.0)],
    'Krakowska': [(55.0, 230.2), (60.7, 232.4), (74.4, 237.8), (87.8, 243.6), (101.1, 249.1), (116.5, 256.4)],
}


def inside(poly, x, z):
    """Which points lie in the polygon."""
    res = np.zeros(x.shape, bool)
    for (xi, zi), (xj, zj) in zip(poly, [poly[-1]] + list(poly[:-1])):
        if zi == zj:
            continue
        cross = (zi > z) != (zj > z)
        res ^= cross & (x < (xj - xi) * (z - zi) / (zj - zi) + xi)
    return res


def edge_distance(points, x, z, closed=False):
    """Distance to a polyline, plus the signed offset (right = positive) and the position along it."""
    best = np.full(x.shape, 1e9, np.float32)
    side = np.zeros(x.shape, np.float32)
    along = np.zeros(x.shape, np.float32)
    start = 0.0
    pts = list(points) + ([points[0]] if closed else [])
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az
        length = math.hypot(dx, dz)
        t = ((x - ax) * dx + (z - az) * dz) / length
        tc = np.clip(t, 0, length)
        d = np.hypot(x - ax - dx / length * tc, z - az - dz / length * tc)
        closer = d < best
        best = np.where(closer, d, best).astype(np.float32)
        side = np.where(closer, (-(x - ax) * dz + (z - az) * dx) / length, side).astype(np.float32)
        along = np.where(closer, start + t, along).astype(np.float32)
        start += length
    return best, side, along


def row(d, half=STONE / 2, soft=0.03):
    """1 on a line of the given half width, 0 beside it."""
    return np.clip((half + soft - np.abs(d)) / (2 * soft), 0, 1)


def double(d):
    """Dark rows on both sides of a pale one."""
    dark = np.maximum(row(d - 0.2), row(d + 0.2))
    return dark, np.clip((0.17 - np.abs(d)) / 0.04, 0, 1) * 0.6


def value_noise(x, z, size, seed):
    rng = np.random.default_rng(seed)
    table = rng.random((64, 64), np.float32)
    fx, fz = x / size, z / size
    ix, iz = np.floor(fx).astype(int), np.floor(fz).astype(int)
    tx, tz = fx - ix, fz - iz
    tx, tz = tx * tx * (3 - 2 * tx), tz * tz * (3 - 2 * tz)
    a = table[iz % 64, ix % 64] * (1 - tx) + table[iz % 64, (ix + 1) % 64] * tx
    b = table[(iz + 1) % 64, ix % 64] * (1 - tx) + table[(iz + 1) % 64, (ix + 1) % 64] * tx
    return a * (1 - tz) + b * tz


class Paving:
    def __init__(self, zone, hole, shadows):
        """zone: the areas of mikolowPedestrianZone.json; hole: outline of the fountain;
        shadows: (x, z, radius, strength) of everything that stands on the ground."""
        self.areas = zone['areas']
        self.hole = hole
        self.shadows = shadows
        # Which part of the texture each area uses, and which street its setts follow
        self.kinds = ['Rynek', 'Passage', 'Alley', 'JanaPawla', 'JanaPawla', 'Krakowska']
        if len(self.areas) != len(self.kinds):
            raise SystemExit('The pedestrian zone has other areas than this script expects')
        self.sheets = []
        for name, members in (('Rynek', (0, 1, 2)), ('JanaPawla', (3, 4)), ('Krakowska', (5,))):
            pts = [p for i in members for p in self.areas[i]['polygon']]
            x0, x1 = min(p[0] for p in pts) - 0.6, max(p[0] for p in pts) + 0.6
            z0, z1 = min(p[1] for p in pts) - 0.6, max(p[1] for p in pts) + 0.6
            self.sheets.append(dict(name=name, members=members, x0=x0, z0=z0, w=math.ceil((x1 - x0) * DENSITY),
                                    h=math.ceil((z1 - z0) * DENSITY)))
        rynek, street, krakowska = self.sheets
        rynek['px'], rynek['py'] = 0, 0
        street['px'], street['py'] = rynek['w'] + 4, 0
        krakowska['px'], krakowska['py'] = 0, rynek['h'] + 4
        for s in self.sheets:
            if s['px'] + s['w'] > ATLAS or s['py'] + s['h'] > ATLAS:
                raise SystemExit(f"{s['name']} does not fit into the paving picture")

    # -- pictures ------------------------------------------------------------------------

    def square_pattern(self, x, z):
        pale, dark = np.zeros(x.shape, np.float32), np.zeros(x.shape, np.float32)

        def around(points, margin):
            """The part of the picture that a line or polygon touches."""
            xs, zs = [q[0] for q in points], [q[1] for q in points]
            ix = np.where((x[0] > min(xs) - margin) & (x[0] < max(xs) + margin))[0]
            iz = np.where((z[:, 0] > min(zs) - margin) & (z[:, 0] < max(zs) + margin))[0]
            return np.s_[iz[0]:iz[-1] + 1, ix[0]:ix[-1] + 1] if len(ix) and len(iz) else None

        def lay(part, mask, p, d):
            pale[part] = np.where(mask, p, pale[part])
            dark[part] = np.where(mask, d, dark[part])

        for quad in FRAMED:
            part = around(quad, 0.3)
            if part:
                d, _, _ = edge_distance(quad, x[part], z[part], closed=True)
                lay(part, inside(quad, x[part], z[part]), np.where((d > 0.1) & (d < 0.6), 0.4, 0.0),
                    np.maximum(row(d - 0.05), row(d - 0.65) * 0.5))
        for poly in OLD_PATCHES + [OLD_AREAS[0]]:
            part = around(poly, 0.3)
            if part:
                d, _, _ = edge_distance(poly, x[part], z[part], closed=True)
                dark[part] = np.maximum(dark[part], row(d))
        for line in DOUBLE_LINES:
            part = around(line, 0.3)
            if part:
                d, _, _ = edge_distance(line, x[part], z[part])
                k, p = double(d)
                lay(part, d < 0.27, p, k)
        for line, width in TOWN_HALL:
            part = around(line, 1)
            if part:
                d, _, _ = edge_distance(line, x[part], z[part])
                lay(part, d < width / 2, 1.0, 0.0)
                dark[part] = np.maximum(dark[part], row(d - width / 2 - 0.05) * 0.5 * (pale[part] < 0.9))
        part = around(DRAIN, 1)
        if part:
            d, _, _ = edge_distance(DRAIN, x[part], z[part])
            lay(part, d < 0.3, 0.0, np.where(d < 0.1, 0.25, 0.95))
        return pale, dark

    def street_pattern(self, name, x, z):
        pale, dark = np.zeros(x.shape, np.float32), np.zeros(x.shape, np.float32)
        line = FURNITURE_LINES.get(name)
        if line:
            off, _, _ = edge_distance(line, x, z)
            dark = np.where((off > 0.95) & (off < 1.75), 0.45, dark)
            dark = np.maximum(dark, np.maximum(row(off - 0.9), row(off - 1.8)))
        return pale, dark

    def pattern(self, kind, x, z):
        pale, dark = self.square_pattern(x, z) if kind == 'Rynek' else self.street_pattern(kind, x, z)
        for (cx, cz), radii in RINGS:
            r = np.hypot(x - cx, z - cz)
            if r.min() > max(radii) + 1:
                continue
            for radius in radii:
                k, p = double(r - radius)
                near = np.abs(r - radius) < 0.27
                dark, pale = np.where(near, k, dark), np.where(near, p, pale)
        for cx, cz in MANHOLES:
            r = np.hypot(x - cx, z - cz)
            if r.min() > 1:
                continue
            dark = np.where(r < 0.45, np.where(r < 0.3, 0.7, 1.0), dark)
            pale = np.where(r < 0.45, 0.0, pale)
        return pale, dark

    def light(self, sheet, x, z):
        """Dirt, and soft shading along the walls and under everything that stands on the ground."""
        shade = 0.9 + 0.12 * value_noise(x, z, 7.0, 1) + 0.05 * value_noise(x, z, 2.1, 2)
        inner = np.full(x.shape, 1e9, np.float32)
        used = np.zeros(x.shape, bool)
        for i in sheet['members']:
            d, _, _ = edge_distance(self.areas[i]['polygon'], x, z, closed=True)
            inner = np.minimum(inner, d)
            used |= inside(self.areas[i]['polygon'], x, z) | (d < 0.8)
        shade = shade * (1 - 0.3 * np.exp(-inner / 0.45))
        for sx, sz, radius, strength in self.shadows:
            ix = np.where((np.abs(x[0] - sx) < radius))[0]
            iz = np.where((np.abs(z[:, 0] - sz) < radius))[0]
            if not len(ix) or not len(iz):
                continue
            part = np.s_[iz[0]:iz[-1] + 1, ix[0]:ix[-1] + 1]
            r = np.clip(np.hypot(x[part] - sx, z[part] - sz) / radius, 0, 1)
            shade[part] *= 1 - strength * (1 - r * r) ** 2
        return shade * 0.5, used

    def save_pictures(self, pattern_path, shade_path):
        from PIL import Image
        pattern = np.full((ATLAS, ATLAS), 0.5, np.float32)
        shade = np.full((ATLAS, ATLAS), 0.45, np.float32)
        fine = 3
        for sheet in self.sheets:
            w, h = sheet['w'], sheet['h']
            out = np.zeros((h, w), np.float32)
            for y0 in range(0, h, 256):
                y1 = min(h, y0 + 256)
                xs = sheet['x0'] + (np.arange(w * fine, dtype=np.float32) + 0.5) / fine / DENSITY
                zs = sheet['z0'] + (y0 + (np.arange((y1 - y0) * fine, dtype=np.float32) + 0.5) / fine) / DENSITY
                x, z = np.meshgrid(xs, zs)
                tone = None
                for i in reversed(sheet['members']):
                    pale, dark = self.pattern(self.kinds[i], x, z)
                    mine = 0.5 + (pale - dark) / 2
                    tone = mine if tone is None else np.where(inside(self.areas[i]['polygon'], x, z), mine, tone)
                out[y0:y1] = tone.reshape(y1 - y0, fine, w, fine).mean(axis=(1, 3))
            xs = sheet['x0'] + (np.arange(w, dtype=np.float32) + 0.5) / DENSITY
            zs = sheet['z0'] + (np.arange(h, dtype=np.float32) + 0.5) / DENSITY
            light, used = self.light(sheet, *np.meshgrid(xs, zs))
            part = np.s_[sheet['py']:sheet['py'] + h, sheet['px']:sheet['px'] + w]
            pattern[part] = np.where(used, out, 0.5)
            shade[part] = np.where(used, light, 0.45)
        for picture, path, size in ((pattern, pattern_path, ATLAS), (shade, shade_path, ATLAS // 2)):
            image = Image.fromarray((np.clip(picture, 0, 1) * 255 + 0.5).astype(np.uint8))
            image.resize((size, size), Image.BOX).convert('RGB').save(path, quality=88, method=6)

    # -- ground meshes -------------------------------------------------------------------

    def frames(self, kind):
        """Which grid the setts follow: (polygon or None for everywhere, grid)."""
        if kind == 'Rynek':
            return ([(quad, dict(NEW_GRID, kind=PLAIN)) for quad in FRAMED] + [(poly, OLD_GRID) for poly in OLD_AREAS + OLD_PATCHES]
                    + [(None, NEW_GRID)])
        line = [Vector(p) for p in STREETS[kind]]
        dirs = [(b - a).normalized() for a, b in zip(line, line[1:])]
        out = []
        for i, (a, b) in enumerate(zip(line, line[1:])):
            # Neighbouring stretches meet on the line that halves the bend
            ends = []
            for p, d0, d1 in ((a, dirs[max(i - 1, 0)], dirs[i]), (b, dirs[i], dirs[min(i + 1, len(dirs) - 1)])):
                mid = (d0 + d1).normalized()
                n = Vector((-mid.y, mid.x))
                ends.append((p - n * 40, p + n * 40))
            quad = [tuple(ends[0][0]), tuple(ends[1][0]), tuple(ends[1][1]), tuple(ends[0][1])]
            out.append((quad, dict(kind=STREET, origin=tuple(a), angle=math.degrees(math.atan2(dirs[i].y, dirs[i].x)))))
        return out + [(None, out[0][1])]

    def build(self, material):
        """One flat mesh per sheet. UV 1 is the place in the pictures, UV 2 the position in the grid of
        setts in metres."""
        objects = []
        taken = []
        for sheet in self.sheets:
            verts, faces, picture_uv, stone_uv = [], [], [], []
            index = {}
            for i in sheet['members']:
                poly = self.areas[i]['polygon']
                frames = self.frames(self.kinds[i])
                for tri in self.triangles(poly, [f[0] for f in frames if f[0]], taken):
                    cx, cz = sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3
                    x, z = np.array([[cx]]), np.array([[cz]])
                    grid = next(g for ring, g in frames if ring is None or inside(ring, x, z)[0, 0])
                    c, s = math.cos(math.radians(grid['angle'])), math.sin(math.radians(grid['angle']))
                    face = []
                    for px, pz in tri:
                        key = (round(px, 3), round(pz, 3))
                        if key not in index:
                            index[key] = len(verts)
                            verts.append(to_blender((px, 0, pz)))
                        face.append(index[key])
                    if len(set(face)) < 3:
                        continue
                    faces.append(face)
                    for px, pz in tri:
                        u = (sheet['px'] + (px - sheet['x0']) * DENSITY) / ATLAS
                        v = (sheet['py'] + (pz - sheet['z0']) * DENSITY) / ATLAS
                        picture_uv.append((u, 1 - v))
                        dx, dz = px - grid['origin'][0], pz - grid['origin'][1]
                        # Half a stone further, so that lines run through the middle of a row
                        stone_uv.append((grid['kind'] * 1000 + dx * c + dz * s + STONE / 2, dx * s - dz * c + STONE / 2))
                taken.append(poly)
            mesh = bpy.data.meshes.new(f"Paving_{sheet['name']}")
            mesh.from_pydata(verts, [], faces)
            for name, values in (('Pattern', picture_uv), ('Setts', stone_uv)):
                layer = mesh.uv_layers.new(name=name)
                layer.data.foreach_set('uv', [c for uv in values for c in uv])
            mesh.materials.append(material)
            mesh.shade_smooth()
            obj = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(obj)
            objects.append(obj)
        return objects

    def triangles(self, poly, splits, taken):
        """Triangles that cover the polygon without crossing a fold of the terrain."""
        pts, faces = [], []
        for ring in [poly, self.hole] + splits + taken:
            # Only counterclockwise rings count as filled
            turn = sum(ax * bz - bx * az for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]))
            faces.append(list(range(len(pts), len(pts) + len(ring))))
            pts += [Vector(p) for p in (ring if turn > 0 else reversed(ring))]
        x0, x1 = min(p[0] for p in poly) - 1, max(p[0] for p in poly) + 1
        z0, z1 = min(p[1] for p in poly) - 1, max(p[1] for p in poly) + 1
        edges = []

        def fold(a, b):
            edges.append((len(pts), len(pts) + 1))
            pts.extend((Vector(a), Vector(b)))
        first, last = math.floor((x0 + HALF_WORLD) / CELL), math.ceil((x1 + HALF_WORLD) / CELL)
        top, bottom = math.floor((z0 + HALF_WORLD) / CELL), math.ceil((z1 + HALF_WORLD) / CELL)
        gx, gz = (lambda i: i * CELL - HALF_WORLD), (lambda j: j * CELL - HALF_WORLD)
        for i in range(first, last + 1):
            fold((gx(i), gz(top)), (gx(i), gz(bottom)))
        for j in range(top, bottom + 1):
            fold((gx(first), gz(j)), (gx(last), gz(j)))
        for i in range(first, last):
            for j in range(top, bottom):
                fold((gx(i), gz(j + 1)), (gx(i + 1), gz(j)))
        verts, _, tris, _, _, origin = delaunay_2d_cdt(pts, edges, faces, 0, 1e-4)
        blocked = {1} | set(range(2 + len(splits), len(faces)))
        for tri, source in zip(tris, origin):
            if 0 not in source or blocked & set(source):
                continue
            a, b, c = (tuple(verts[k]) for k in tri)
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(area) < 1e-4:
                continue
            # Faces look up: clockwise on the map, because z points south
            yield (a, b, c) if area < 0 else (a, c, b)


# -- tiling textures -----------------------------------------------------------------------------


def save_setts(path, size=1024, stones=64, quality=80):
    """Grey tile of 64 x 64 setts (6.4 m): joints, rounded edges and the shade of each stone."""
    from PIL import Image
    rng = np.random.default_rng(12)
    px = size / stones
    yy, xx = np.meshgrid(np.arange(size) + 0.5, np.arange(size) + 0.5, indexing='ij')
    col, line = np.floor(xx / px).astype(int), np.floor(yy / px).astype(int)
    # Each joint wanders a little
    jx, jy = rng.uniform(-0.9, 0.9, (stones, stones)), rng.uniform(-0.9, 0.9, (stones, stones))
    fx, fy = xx - col * px, yy - line * px
    left, right = fx - jx[line, col], (px - fx) + jx[line, (col + 1) % stones]
    up, down = fy - jy[line, col], (px - fy) + jy[(line + 1) % stones, col]
    a, b = np.minimum(left, right), np.minimum(up, down)
    corner = np.where((a < 3) & (b < 3), 3 - np.hypot(3 - np.clip(a, 0, 3), 3 - np.clip(b, 0, 3)), np.minimum(a, b))
    joint = np.clip((corner - 0.6) / 1.3, 0, 1)
    dome = np.clip(corner / 6, 0, 1) ** 0.5
    tone = 0.8 + rng.normal(0, 0.055, (stones, stones))
    grain = rng.normal(0, 1, (size, size))
    soft = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1) + np.roll(grain, (1, 1), (0, 1))) / 4
    light = 0.03 * np.clip((right - left) / px, -1, 1) + 0.03 * np.clip((down - up) / px, -1, 1)
    stone = tone[line, col] * (0.9 + 0.12 * dome) + soft * 0.045 - light
    out = np.where(joint < 1, 0.36 * (1 - joint) + stone * joint, stone) + grain * 0.012
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).convert('RGB').save(path, quality=quality, method=6)


def save_mosaic(path, size=512, shards=150, quality=82):
    """Floor of the fountain: broken slabs in white, aqua and slate with pale joints. Tiles."""
    from PIL import Image
    rng = np.random.default_rng(5)
    seeds = rng.random((shards, 2)) * size
    palette = np.array([(176, 206, 205), (196, 217, 214), (150, 190, 192), (222, 232, 228), (120, 164, 170), (92, 128, 140),
                        (168, 200, 196), (205, 214, 206), (140, 178, 176)], np.float32)
    colours = palette[rng.integers(0, len(palette), shards)] * rng.uniform(0.9, 1.05, (shards, 1))
    yy, xx = np.meshgrid(np.arange(size) + 0.5, np.arange(size) + 0.5, indexing='ij')
    warp = 9 * np.sin(yy * 2 * np.pi / size * 5) * np.sin(xx * 2 * np.pi / size * 4)
    first = np.full((size, size), 1e9, np.float32)
    second = first.copy()
    owner = np.zeros((size, size), int)
    for i, (sx, sy) in enumerate(seeds):
        dx = np.abs(xx + warp - sx)
        dy = np.abs(yy - warp - sy)
        dx, dy = np.minimum(dx, np.abs(size - dx)), np.minimum(dy, np.abs(size - dy))
        # A blend of round and square distance gives angular shards
        d = 0.6 * np.hypot(dx, dy) + 0.4 * np.maximum(dx, dy)
        nearer = d < first
        second = np.where(nearer, first, np.minimum(second, d))
        owner = np.where(nearer, i, owner)
        first = np.where(nearer, d, first)
    joint = np.clip((second - first) / 5, 0, 1)[..., None]
    img = colours[owner] * joint + np.array((214, 220, 212), np.float32) * (1 - joint)
    img += rng.normal(0, 4, (size, size, 1))
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path, quality=quality, method=6)
