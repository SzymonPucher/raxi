"""Builds the Rynek, ul. Jana Pawła II and ul. Krakowska of Mikołów as the pedestrian area they are.

    python -m venv venv && venv/bin/pip install bpy pillow
    venv/bin/python blender/build_main_square.py

Writes blender/main_square.blend, src/assets/models/main_square.glb and the textures in
src/assets/textures. Models live in square_models.py and square_shops.py, the paving in
square_paving.py; this file has the fountain and the layout. Positions are map metres (x = east,
z = south), measured from satellite images. The outline of the paved area comes from
src/world/maps/mikolowPedestrianZone.json. With --keep-paving the pictures of the paving are left as
they are, which saves half a minute.

To change something by hand, open main_square.blend, move, copy or edit things and run
export_main_square.py. Everything lies at height 0 there: the game sets each piece on its terrain. It
knows a piece by the start of its name (Lamp.012 is a Lamp), see src/world/MainSquare.ts. Shopfronts
and house doors stand beside the plan, one of each: the game puts them along the houses. Running this
script again replaces the .blend.
"""

import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import square_models as models  # noqa: E402
import square_shops as shops  # noqa: E402
from carkit import Vehicle, get_material, lerp, to_blender  # noqa: E402
from export_main_square import BLEND, export_glb  # noqa: E402
from square_models import branch  # noqa: E402
from square_paving import Paving, save_mosaic, save_setts  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, '..'))
ZONE = os.path.join(ROOT, 'src', 'world', 'maps', 'mikolowPedestrianZone.json')
TEXTURES = os.path.join(ROOT, 'src', 'assets', 'textures')

# -- layout --------------------------------------------------------------------------------------

# Rows of lamps. Each lamp has two planters, two benches and, halfway to the next one, a litter bin.
LAMP_ROWS = [
    ('Spruce', [(68, 100.3), (65.7, 111), (64, 121.5), (61.4, 132.2), (59.5, 142.9), (57.3, 153.4), (55, 164.3), (52.9, 174.5)]),
    ('Spruce', [(29, 136.8), (26.7, 147.3), (24.3, 158), (22, 168.5), (19.9, 179)]),
    ('Spruce', [(30.1, 181.2), (40.5, 183), (50.5, 185.3)]),
    ('Spruce', [(70.2, 89.9), (78.3, 85.8)]),
    ('Juniper', [(91.9, 55.8), (97.5, 42.3), (104.2, 29.2)]),
    ('Juniper', [(112.5, -0.5), (116.5, -15.2), (120.1, -29.3), (123.6, -43.6), (127.2, -58.3), (127.4, -72.6), (127.4, -87.8),
                 (127.7, -102.4), (127.3, -116.9)]),
    ('Juniper', [(19.7, 228.2), (33.5, 227.1)]),
    ('Juniper', [(60.7, 232.4), (74.4, 237.8)]),
    (None, [(87.8, 243.6), (101.1, 249.1), (114.3, 255.3)]),
    (None, [(47.2, 91), (38.6, 109), (33.9, 119)]),
    (None, [(52.6, 197.6), (49.9, 211.3), (47.2, 226.2)]),
]
FOUR_GLOBES = [(19.9, 179), (127.2, -58.3)]
# Where something else stands in the row
NO_BENCH = [(127.2, -58.3), (127.3, -116.9), (19.9, 179), (78.3, 85.8)]
SINGLE_BENCHES = [(39.7, 107.2, 65), (76.0, 89.6, 28)]
TREES = [(65.8, 99.3), (62.8, 104), (61, 108), (58.5, 113.3), (29.2, 153.8), (28.2, 158.7), (27.1, 164.8), (26.2, 169.9), (24.5, 175),
         (30.9, 177.2), (36.3, 178), (41, 178.8), (47.3, 180.4), (49.2, 168.9), (50.5, 164), (51, 158.1)]
BIG_TREES = [(13.4, 109.9), (17.4, 110.9), (22.6, 111.9), (13.6, 115.2)]
SQUARE_UMBRELLAS = [(32.8, 155.5), (32, 159.4), (31.3, 164), (37.3, 158), (36.8, 161.5), (41.5, 161), (41.2, 165)]
ROUND_UMBRELLAS = [(14.3, 104.9), (19.3, 106.2), (24.2, 107.9), (29.2, 109.5)]
CAFE_UMBRELLAS = [(107.6, 12.0), (106.4, 16.6), (105.2, 21.0)]
BEER_GARDEN = [(30.4, 153.4), (39.2, 155.1), (43.4, 158.4), (42.6, 167.1), (28.9, 166.2)]
# Rows of bollards where the pedestrian area meets streets with cars: both ends, and the gap for
# ambulances and deliveries as its middle (0..1 along the row) and width
BOLLARDS = [((4.0, 227.8), (3.7, 237.4), 0.55, 3.6), ((118.2, 253.4), (112.6, 265.4), 0.6, 3.6), ((133.3, 121.3), (131.6, 128.6), 0.5, 3.4),
            ((121.0, -119.6), (135.4, -118.9), 0.21, 3.8), ((11.3, 114.6), (9.6, 124.0), 0.62, 3.6)]

# -- fountain ------------------------------------------------------------------------------------

WATER = [(50.95, 114.5), (53.9, 115.6), (54.3, 117.2), (53.7, 119.6), (52.95, 122.4), (51.5, 128.4), (49.85, 129.9), (46.2, 129.1),
         (46.9, 122.2), (48.2, 119.4)]
WATER_LEVEL = 0.07
RIM = 0.5
# Upright jets: x, z, height. Arcs from the edge: x, z, direction in degrees, reach.
JETS = [(51.6, 116.4, 2.1), (52.8, 118.0, 2.7), (50.4, 118.6, 2.4), (51.8, 120.9, 3.3), (49.3, 121.4, 2.5), (50.8, 123.7, 3.6),
        (48.2, 124.4, 2.6), (50.4, 126.5, 3.0), (47.9, 127.4, 2.2)]
ARCS = [(47.5, 121.7, 10, 1.9), (52.8, 122.3, 188, 2.0), (47.05, 125.9, -8, 1.8), (51.7, 125.6, 172, 1.9), (49.4, 117.6, 60, 1.7),
        (53.6, 118.6, 200, 1.6), (48.9, 128.9, -70, 1.7)]


def area(poly):
    return sum(x0 * z1 - x1 * z0 for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1])) / 2


def offset(poly, d):
    """Moves every side of the polygon outwards by d."""
    if area(poly) < 0:
        return offset(poly[::-1], d)[::-1]
    out = []
    for i, p in enumerate(poly):
        a, b, c = Vector(poly[i - 1]), Vector(p), Vector(poly[(i + 1) % len(poly)])
        n0, n1 = (b - a).normalized(), (c - b).normalized()
        n0, n1 = Vector((n0.y, -n0.x)), Vector((n1.y, -n1.x))
        m = (n0 + n1).normalized()
        out.append(tuple(b + m * (d / max(0.4, m.dot(n1)))))
    return out


def slab(v, poly, y0, y1, mat, side=None, bevel=0.02):
    """Flat stone with a small chamfer."""
    inner = offset(poly, -bevel)
    n = len(poly)
    verts = [(x, y0, z) for x, z in poly] + [(x, y1 - bevel, z) for x, z in poly] + [(x, y1, z) for x, z in inner]
    faces, mats = [list(range(2 * n, 3 * n))], [mat]
    for i in range(n):
        k = (i + 1) % n
        faces += [[i, k, n + k, n + i], [n + i, n + k, 2 * n + k, 2 * n + i]]
        mats += [side or mat, mat]
    v.add(verts, faces, mats, angle=20, fix_normals=True)


def strip(a, b, width):
    a, b = Vector(a), Vector(b)
    n = (b - a).normalized()
    n = Vector((-n.y, n.x)) * width / 2
    return [tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)]


def cobbled_rim(v, rng):
    """Dark kerb around the water with two rows of rough granite cobbles outside it."""
    tones = ['Cobble1', 'Cobble2', 'Cobble3', 'Cobble4']
    rings = [offset(WATER, d) for d in (0.0, 0.13, 0.33, RIM + 0.03)]
    kerb = 0.17
    for i in range(len(WATER)):
        k = (i + 1) % len(WATER)
        length = (Vector(WATER[k]) - Vector(WATER[i])).length
        n = max(1, round(length / 0.26))
        for s in range(n):
            t0, t1 = s / n, (s + 1) / n

            def at(ring, t, y):
                (x0, z0), (x1, z1) = rings[ring][i], rings[ring][k]
                return (lerp(x0, x1, t), y, lerp(z0, z1, t))
            tone = rng.choice(('GraniteDark', 'Cobble1'))
            v.add([at(0, t0, -0.12), at(0, t1, -0.12), at(0, t1, kerb), at(0, t0, kerb), at(1, t1, kerb), at(1, t0, kerb), at(1, t1, 0.05),
                   at(1, t0, 0.05)], [[0, 1, 2, 3], [3, 2, 4, 5], [5, 4, 6, 7]], tone, angle=10)
            for r in (1, 2):
                y = 0.1 + rng.uniform(-0.012, 0.012)
                g = 0.012
                q = [at(r, t0, y), at(r, t1, y), at(r + 1, t1, y), at(r + 1, t0, y)]
                c = sum((Vector(p) for p in q), Vector()) / 4
                top = [tuple(Vector(p) + (c - Vector(p)).normalized() * g * 1.6) for p in q]
                foot = [(p[0], y - 0.035, p[2]) for p in q]
                v.add(foot + top, [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], rng.choice(tones), angle=10)
            v.add([at(3, t0, 0.085), at(3, t1, 0.085), at(3, t1, -0.2), at(3, t0, -0.2)], [[0, 1, 2, 3]], 'Cobble2', angle=10)


def disc(v, x, z, radius):
    """Round granite stone where a channel starts."""
    v.lathe([(0, 0.13), (radius * 0.2, 0.13), (radius * 0.24, 0.2), (radius * 0.55, 0.22), (radius * 0.58, 0.19), (radius * 0.68, 0.19),
             (radius * 0.71, 0.22), (radius * 0.97, 0.21), (radius, 0.18), (radius, -0.1)],
            ['GraniteDark', 'GraniteDark', 'Stone', 'GraniteDark', 'GraniteDark', 'GraniteDark', 'Stone', 'Stone', 'StoneShade'],
            centre=(x, 0, z), axis='y', segs=28, angle=25)


CHANNELS = [((54.05, 115.2), (58.05, 108.2), 0.34, 0.16), ((50.75, 129.8), (49.6, 135.4), 0.62, 0.26)]


def channels():
    """Open stone channels between two pale kerbs. They follow the slope of the square, so the game
    lays them on its terrain point by point; short stones let them bend."""
    v, w = Vehicle('Channel'), Vehicle('ChannelWater')
    for a, b, width, kerb in CHANNELS:
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        n = Vector((-d.y, d.x))
        count = round((b - a).length)
        for i in range(count):
            p, q = a.lerp(b, i / count), a.lerp(b, (i + 1) / count)
            for side in (1, -1):
                c = n * side * (width + kerb) / 2
                slab(v, strip(p + c, q + c, kerb), -0.1, 0.09, 'Stone', 'StoneShade', 0.012)
            ring = strip(p, q, width)
            ring = ring if area(ring) < 0 else ring[::-1]
            w.add([(x, 0.04, z) for x, z in ring], [[0, 1, 2, 3]], 'Water', uvs=[[(x / 6, -z / 6) for x, z in ring]])
        slab(v, strip(b, b + d * kerb, width + 2 * kerb), -0.1, 0.09, 'Stone', 'StoneShade', 0.012)
    return v.bake(own_materials=(), ao_strength=0, samples=1), w.bake(own_materials=('Water',), ao_strength=0, samples=1)


def fountain():
    """Kerb, stones and nozzles as one object and the water as another. Both stay level."""
    rng = random.Random(17)
    v = Vehicle('Fountain')
    cobbled_rim(v, rng)
    # Flat stones at the corners of the pool
    slab(v, [(45.8, 118.85), (48.35, 119.45), (46.95, 122.15), (44.6, 121.4)], -0.1, 0.24, 'Stone', 'StoneShade', 0.03)
    slab(v, [(45.9, 119.75), (47.2, 120.05), (46.9, 120.65), (45.6, 120.3)], 0.2, 0.3, 'Granite', 'GraniteDark')
    slab(v, [(53.95, 118.6), (55.9, 119.9), (53.55, 119.95)], -0.1, 0.22, 'Stone', 'StoneShade', 0.03)
    slab(v, [(46.3, 121.7), (46.95, 122.1), (46.55, 124.9), (46.0, 124.8)], -0.1, 0.2, 'Stone', 'StoneShade')
    disc(v, 53.55, 116.5, 0.72)
    disc(v, 50.6, 129.35, 0.92)
    for x, z, _ in JETS:
        v.lathe([(0.0, 0.05), (0.075, 0.05), (0.075, 0.1), (0.05, 0.12), (0.05, 0.19), (0.03, 0.2), (0, 0.19)], 'Brass', centre=(x, 0, z), axis='y', segs=10)
    for x, z, angle, _ in ARCS:
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        branch(v, [(x - c * 0.05, 0.02, z - s * 0.05), (x + c * 0.05, 0.16, z + s * 0.05), (x + c * 0.13, 0.27, z + s * 0.13)], 0.045, 0.06, mat='Brass',
               segs=8)
    stone = v.bake(own_materials=(), ao_strength=0.6, samples=32, ground=False)

    w = Vehicle('Water')
    ring = WATER if area(WATER) < 0 else WATER[::-1]
    w.add([(x, WATER_LEVEL, z) for x, z in ring], [list(range(len(ring)))], 'Water', uvs=[[(x / 6, -z / 6) for x, z in ring]])
    return stone, w.bake(own_materials=('Water',), ao_strength=0, samples=1)


def collider():
    """Invisible box, one metre in each direction, that cars bump into."""
    v = Vehicle('Collider')
    v.box((0, 0.5, 0), (1, 1, 1), 'GraniteDark', bevel=0)
    return v.bake(own_materials=(), ao_strength=0, samples=1)


def jet():
    """Foaming column of water, one metre high: a dense core in a looser spray."""
    v = Vehicle('Jet')
    segs, rows = 10, 9
    for core, foot, middle, top in ((1, 0.05, 0.085, 0.13), (0, 0.1, 0.17, 0.27)):
        verts, faces, uvs = [], [], []
        for r in range(rows + 1):
            t = r / rows
            radius = lerp(foot, middle, t / 0.6) if t < 0.6 else lerp(middle, top, (t - 0.6) / 0.4)
            if t > 0.86:
                radius *= math.sqrt(max(0.03, 1 - ((t - 0.86) / 0.14) ** 2))
            y = t * (1.0 if core else 0.92)
            verts += [(radius * math.cos(math.tau * i / segs), y, radius * math.sin(math.tau * i / segs)) for i in range(segs)]
        for r in range(rows):
            for i in range(segs):
                k = (i + 1) % segs
                faces.append([r * segs + i, (r + 1) * segs + i, (r + 1) * segs + k, r * segs + k])
                # The game tells the core by u > 1.25
                u0, u1 = core * 1.5 + i / segs, core * 1.5 + (i + 1) / segs
                uvs.append([(u0, r / rows), (u0, (r + 1) / rows), (u1, (r + 1) / rows), (u1, r / rows)])
        v.add(verts, faces, 'Spray', uvs=uvs, angle=180)
    return v.bake(own_materials=('Spray',), ao_strength=0, samples=1)


def arc():
    """Fan of water that leaves an inclined nozzle and lands one metre further on (+X)."""
    v = Vehicle('JetArc')
    n = 12
    for core, width in ((1, 0.6), (0, 1.0)):
        verts, faces, uvs = [], [], []
        for i in range(n + 1):
            t = i / n
            y = 4 * 0.42 * t * (1 - t) + 0.18 * (1 - t)
            w = lerp(0.05, 0.24, t) * width
            for k in range(3):
                q = k - 1
                verts.append((t, y + 0.05 * (1 - q * q) * t, q * w))
        for i in range(n):
            for k in range(2):
                a = i * 3 + k
                faces.append([a, a + 1, a + 4, a + 3])
                u0, u1 = core * 1.5 + k / 2, core * 1.5 + (k + 1) / 2
                uvs.append([(u0, i / n), (u1, i / n), (u1, (i + 1) / n), (u0, (i + 1) / n)])
        two_sided_uv(v, verts, faces, uvs, 'Spray')
    return v.bake(own_materials=('Spray',), ao_strength=0, samples=1)


def two_sided_uv(v, verts, faces, uvs, mat):
    v.add(verts, faces, mat, uvs=uvs, angle=180)
    v.add(verts, [f[::-1] for f in faces], mat, uvs=[u[::-1] for u in uvs], angle=180)


# -- placing things ------------------------------------------------------------------------------


class Layout:
    """Puts linked copies of the models into the scene, one collection per kind of thing."""

    def __init__(self):
        self.models = {}
        self.shadows = []

    def model(self, name, build, shadow=()):
        """shadow: soft contact shadows on the paving as (x, z, radius, strength) around the model."""
        obj = build()
        obj.name = f'{name}_model'
        obj.data.name = name
        self.models[name] = (obj, shadow)

    def put(self, name, x, z, yaw=0.0, size=1.0, height=1.0):
        proto, shadow = self.models[name]
        obj = bpy.data.objects.new(f'{name}.001', proto.data)
        obj.location = to_blender((x, 0, z))
        obj.rotation_euler.z = math.radians(yaw)
        obj.scale = (size, size, size * height)
        home = bpy.data.collections.get(name)
        if not home:
            home = bpy.data.collections.new(name)
            bpy.context.scene.collection.children.link(home)
        home.objects.link(obj)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for sx, sz, radius, strength in shadow:
            self.shadows.append((x + (sx * c + sz * s) * size, z + (-sx * s + sz * c) * size, radius * size, strength))
        return obj

    def finish(self):
        for obj, _ in self.models.values():
            bpy.data.objects.remove(obj)


def yaw_along(dx, dz):
    """Turn that points a model's X axis along a direction on the map."""
    return math.degrees(math.atan2(-dz, dx))


def furnish(layout):
    rng = random.Random(2026)
    for planter, row in LAMP_ROWS:
        for i, (x, z) in enumerate(row):
            ax, az = row[max(i - 1, 0)]
            bx, bz = row[min(i + 1, len(row) - 1)]
            length = math.hypot(bx - ax, bz - az)
            dx, dz = (bx - ax) / length, (bz - az) / length
            yaw = yaw_along(dx, dz)
            layout.put('LampFour' if (x, z) in FOUR_GLOBES else 'Lamp', x, z, yaw)
            if not planter:
                continue
            for side in (1, -1):
                layout.put(f'Planter{planter}', x + dx * 1.25 * side, z + dz * 1.25 * side, rng.uniform(0, 360), rng.uniform(0.95, 1.04))
                if (x, z) not in NO_BENCH:
                    layout.put('Bench', x + dx * 3.05 * side, z + dz * 3.05 * side, yaw + rng.uniform(-1.5, 1.5))
            if i + 1 < len(row):
                nx, nz = row[i + 1]
                layout.put('Bin', (x + nx) / 2, (z + nz) / 2, yaw)
    for x, z, yaw in SINGLE_BENCHES:
        layout.put('Bench', x, z, yaw)
    layout.put('Bin', 41.6, 104.7, 60)
    for x, z in TREES:
        layout.put('Tree', x, z, rng.uniform(0, 360), rng.uniform(0.92, 1.12), rng.uniform(0.95, 1.08))
    for x, z in BIG_TREES:
        layout.put('TreeBig', x, z, rng.uniform(0, 360), rng.uniform(0.92, 1.05), rng.uniform(0.92, 1.05))

    for x, z in SQUARE_UMBRELLAS:
        layout.put('UmbrellaSquare', x, z, -8)
    layout.put('BeerHut', 35.9, 165.2, 172)
    closed = BEER_GARDEN + BEER_GARDEN[:1]
    for i, ((ax, az), (bx, bz)) in enumerate(zip(closed, closed[1:])):
        length = math.hypot(bx - ax, bz - az)
        n = max(1, round(length / 2))
        yaw = yaw_along(bx - ax, bz - az)
        nx, nz = (bz - az) / length, -(bx - ax) / length
        for k in range(n):
            t = (k + 0.5) / n
            x, z = lerp(ax, bx, t), lerp(az, bz, t)
            if i in (2, 3) and k == n // 2:
                continue  # ways in
            panel = layout.put('FencePanel', x, z, yaw)
            panel.scale.x = length / n / 2
            layout.put('PotConifer', x + nx * 0.42, z + nz * 0.42, rng.uniform(0, 360), rng.uniform(0.9, 1.1))
    for i, (x, z) in enumerate(ROUND_UMBRELLAS):
        layout.put('UmbrellaRound', x, z, i * 47)
    for i, (x, z) in enumerate(CAFE_UMBRELLAS):
        layout.put('UmbrellaCafe', x, z, i * 71)
    layout.put('UmbrellaTeal', 61.6, 158.6, 20)

    layout.put('Goats', 44.3, 128.2, -72)
    layout.put('Saint', 21, 116.6, 160)
    layout.put('PoetBench', 67.4, 87.8, 28)
    layout.put('AdColumn', 12.6, 226.9)
    for x, z, yaw in ((131.2, -117.2, 4), (134.6, -113.0, 88), (134.2, -106.5, 86)):
        layout.put('ShrubBed', x, z, yaw)
    for (ax, az), (bx, bz), middle, gap in BOLLARDS:
        length = math.hypot(bx - ax, bz - az)
        for start, end in ((0, middle * length - gap / 2), (length, middle * length + gap / 2)):
            steps = max(1, round(abs(end - start) / 1.5))
            for k in range(steps + 1):
                t = lerp(start, end, k / steps) / length
                layout.put('Bollard', lerp(ax, bx, t), lerp(az, bz, t))


def seat_people(layout):
    """Someone on about every fifth seat. Benches have one to each side."""
    rng = random.Random(7)
    for bench in list(bpy.data.collections['Bench'].objects):
        yaw = math.degrees(bench.rotation_euler.z)
        for side in (0, 180):
            if rng.random() > 0.21:
                continue
            along = rng.choice((-0.5, 0.45))
            a = math.radians(yaw + side)
            layout.put(rng.choice(list(models.SITTERS)), bench.location.x + along * math.cos(a), -bench.location.y - along * math.sin(a), yaw + side)


def show_shops(layout):
    """One of each beside the plan. The game puts copies on the houses."""
    for i, shop in enumerate(shops.SHOPS):
        layout.put(f'Shop{shop.name}', -60 - 6 * (i % 4), 100 + 8 * (i // 4))
    for i, name in enumerate(shops.HOUSE_DOORS):
        layout.put(name, -60 - 4 * i, 124)


def put_fountain(layout, parts):
    home = bpy.data.collections.new('FountainParts')
    bpy.context.scene.collection.children.link(home)
    for obj in parts:
        bpy.context.scene.collection.objects.unlink(obj)
        home.objects.link(obj)
    kerb = offset(WATER, 0.05)
    for (ax, az), (bx, bz) in zip(kerb, kerb[1:] + kerb[:1]):
        box = layout.put('Collider', (ax + bx) / 2, (az + bz) / 2, yaw_along(bx - ax, bz - az))
        box.scale = (math.hypot(bx - ax, bz - az) + 0.3, 0.7, 1)
        box.display_type = 'WIRE'
        box.hide_render = True
    for x, z, height in JETS:
        obj = layout.put('Jet', x, z, x * 77 % 360)
        obj.location.z = 0.19
        obj.scale = (1 + height * 0.12, 1 + height * 0.12, height)
    for x, z, angle, reach in ARCS:
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        obj = layout.put('JetArc', x + c * 0.13, z + s * 0.13, -angle)
        obj.location.z = 0.09
        obj.scale = (reach, reach, reach)


# -- materials that the game replaces ------------------------------------------------------------


def textured(name, image, uv='UVMap', scale=1.0, cutout=False):
    """Gives a material a picture, so that the .blend looks like the game."""
    mat = bpy.data.materials.get(name) or get_material(name)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes['Principled BSDF']
    coords = nodes.new('ShaderNodeUVMap')
    coords.uv_map = uv
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (scale, scale, scale)
    picture = nodes.new('ShaderNodeTexImage')
    picture.image = bpy.data.images.load(os.path.join(TEXTURES, image))
    links.new(coords.outputs['UV'], mapping.inputs['Vector'])
    links.new(mapping.outputs['Vector'], picture.inputs['Vector'])
    links.new(picture.outputs['Color'], bsdf.inputs['Base Color'])
    if cutout:
        links.new(picture.outputs['Alpha'], bsdf.inputs['Alpha'])
    return mat, picture


def paving_material():
    """Setts tinted by the pattern, close to what MainSquare.ts does in its shader."""
    mat = bpy.data.materials.new('Paving')
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    _, setts = textured('Paving', 'setts.webp', 'Setts', 1 / 6.4)
    coords = nodes.new('ShaderNodeUVMap')
    coords.uv_map = 'Pattern'
    last = setts.outputs['Color']
    for image, blend in (('main_square_paving.webp', 'OVERLAY'), ('main_square_shade.webp', 'OVERLAY')):
        picture = nodes.new('ShaderNodeTexImage')
        picture.image = bpy.data.images.load(os.path.join(TEXTURES, image))
        picture.image.colorspace_settings.name = 'Non-Color'
        links.new(coords.outputs['UV'], picture.inputs['Vector'])
        mix = nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = blend
        mix.inputs['Factor'].default_value = 1
        links.new(last, mix.inputs[6])
        links.new(picture.outputs['Color'], mix.inputs[7])
        last = mix.outputs[2]
    links.new(last, nodes['Principled BSDF'].inputs['Base Color'])
    return mat


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(TEXTURES, exist_ok=True)
    with open(ZONE, encoding='utf-8') as f:
        zone = json.load(f)
    layout = Layout()
    layout.model('Lamp', models.lamp, [(0, 0, 0.7, 0.45)])
    layout.model('LampFour', lambda: models.lamp('LampFour', arms=4), [(0, 0, 0.7, 0.45)])
    layout.model('Bench', models.bench, [(-0.55, 0, 0.9, 0.35), (0.55, 0, 0.9, 0.35)])
    layout.model('Bin', models.bin_, [(0, 0, 0.45, 0.4)])
    layout.model('PlanterSpruce', models.planter_spruce, [(0, 0, 0.95, 0.55)])
    layout.model('PlanterJuniper', models.planter_juniper, [(0, 0, 0.95, 0.55)])
    layout.model('Bollard', models.bollard, [(0, 0, 0.35, 0.4)])
    layout.model('Tree', models.tree, [(0, 0, 1.0, 0.35)])
    layout.model('TreeBig', models.big_tree, [(0, 0, 1.6, 0.4)])
    layout.model('UmbrellaSquare', models.square_umbrella, [(0, 0, 2.0, 0.25)])
    layout.model('UmbrellaRound', lambda: models.round_umbrella('UmbrellaRound', 2.5, 'Canvas', 'Canvas', 'ChairRed'), [(0, 0, 2.4, 0.25)])
    layout.model('UmbrellaCafe', lambda: models.round_umbrella('UmbrellaCafe', 1.9, 'Canvas', 'CanvasRed', 'ChairWhite', tables=1),
                 [(0, 0, 1.9, 0.25)])
    layout.model('UmbrellaTeal', lambda: models.round_umbrella('UmbrellaTeal', 1.6, 'CanvasTeal', 'CanvasTeal', 'ChairWhite', tables=1),
                 [(0, 0, 1.6, 0.25)])
    layout.model('BeerHut', models.beer_hut, [(-1.2, 0, 2.6, 0.4), (1.2, 0, 2.6, 0.4)])
    layout.model('FencePanel', models.fence_panel, [(-0.5, 0, 0.7, 0.3), (0.5, 0, 0.7, 0.3)])
    layout.model('PotConifer', models.pot_conifer, [(0, 0, 0.45, 0.4)])
    layout.model('AdColumn', models.advertising_column, [(0, 0, 1.2, 0.5)])
    layout.model('Goats', models.goats, [(0, 0, 2.2, 0.5)])
    layout.model('Saint', models.saint, [(0, 0, 2.2, 0.5)])
    layout.model('PoetBench', models.poet_bench, [(0, 0.15, 1.1, 0.4)])
    layout.model('ShrubBed', models.shrub_bed, [(-0.8, 0, 1.2, 0.4), (0.8, 0, 1.2, 0.4)])
    for name in models.SITTERS:
        layout.model(name, lambda name=name: models.sitter(name))
    for i, shop in enumerate(shops.SHOPS):
        layout.model(f'Shop{shop.name}', lambda i=i: shops.shopfront(i))
    for name, leaf in shops.HOUSE_DOORS.items():
        layout.model(name, lambda name=name, leaf=leaf: shops.house_door(name, leaf))
    layout.model('Jet', jet)
    layout.model('JetArc', arc)
    layout.model('Collider', collider)
    furnish(layout)
    seat_people(layout)
    show_shops(layout)
    put_fountain(layout, [*fountain(), *channels()])

    paving = Paving(zone, offset(WATER, RIM - 0.05), layout.shadows)
    models.leaf_texture(os.path.join(TEXTURES, 'leaves.webp'))
    save_setts(os.path.join(TEXTURES, 'setts.webp'))
    save_mosaic(os.path.join(TEXTURES, 'fountain_mosaic.webp'))
    shops.shop_picture(os.path.join(TEXTURES, 'shops.webp'))
    if '--keep-paving' not in sys.argv:
        paving.save_pictures(os.path.join(TEXTURES, 'main_square_paving.webp'), os.path.join(TEXTURES, 'main_square_shade.webp'))
    grounds = paving.build(paving_material())
    home = bpy.data.collections.new('Ground')
    bpy.context.scene.collection.children.link(home)
    for obj in grounds:
        bpy.context.scene.collection.objects.unlink(obj)
        home.objects.link(obj)
    textured('Leaves', 'leaves.webp', cutout=True)
    textured('Water', 'fountain_mosaic.webp')
    textured('Shop', 'shops.webp')
    layout.finish()
    bpy.ops.outliner.orphans_purge(do_recursive=True)

    count = 0
    for obj in bpy.data.objects:
        obj.data.calc_loop_triangles()
        count += len(obj.data.loop_triangles)
    print(f'{len(bpy.data.objects)} objects, {count} triangles in the scene')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True, relative_remap=True)
    export_glb()


if __name__ == '__main__':
    main()
