"""Decides how every ordinary building in Czernica looks: roofs, storeys, colours, openings.

Footprints are from the map data. Roof type and colour come from the satellite survey (survey.json),
and OBSERVED holds what individual houses look like on Street View. Everything else follows the
habits of the street the house stands on.
"""
import math
import random

import numpy as np
import shapely
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from streets import VILLAGE

STOREY = 2.8

# Built from their own models in landmarks.py; id prefix -> model.
LANDMARKS = {
    '5163c6ab': 'church', 'de8e530d': 'town_hall', '6b7e0371': 'station', '2ea29d10': 'signal_box',
    'ff937d14': 'dino', '579d13ef': 'bus_shelter_centre', '770d8fc9': 'brick_barn', '2da5875d': 'stihl',
    '63f5b75b': 'round_hall', '2d564327': 'boiler_house', '8c8f4a39': 'transformer_tower',
}

# What single buildings look like on Street View: (x, z) of the building -> overrides.
OBSERVED = [
    ((-308, -8), dict(wall='f3f1ea', roof='orange', type='G', floors=2)),                  # Żabka
    ((-375, -23), dict(wall='f4f2ec', roof='brown', type='H', floors=2, dormers=2)),       # Impressa villa
    ((-374, -37), dict(wall='efece4', roof='brown', type='G', floors=2)),
    ((-282, 68), dict(wall='dfe0de', type='F', floors=2, trim='6b6e70')),
    ((-297, 62), dict(wall='eceae5', type='F', floors=2, trim='6b6e70')),
    ((-279, -5), dict(wall='e7cd74', type='F', floors=2, trim='4a4440')),
    ((-209, 89), dict(wall='efe6cf', roof='red', type='G', floors=2)),                      # GOPS
    ((-187, 30), dict(wall='dbc8a2', roof='maroon', type='H', floors=2)),
    ((-72, 95), dict(wall='918c84', roof='red', type='G', floors=1, metal=True)),
    ((-61, 100), dict(wall='a39c92', roof='red', metal=True)),
    ((79, 149), dict(wall='c9bda6', roof='brown', old=True)),
    ((161, 211), dict(wall='b9bab7', roof='grey', type='G', floors=2)),
    ((236, 203), dict(wall='f1eee6', roof='red', type='G', floors=1, metal=True)),
    ((222, 198), dict(wall='e8dcc0', roof='brown', floors=1)),
    ((-542, -45), dict(wall='cddfae', type='F', floors=2, trim='7d9a55')),                  # kindergarten
    ((-520, -7), dict(wall='b34a3b', roof='brown', type='G', floors=1)),
    ((182, 339), dict(wall='dcdcd6', roof='red', type='G', floors=1)),
    ((77, 235), dict(wall='ebdfbf', type='F', floors=1)), ((77, 243), dict(wall='ebdfbf', type='F', floors=2)),
    ((37, 332), dict(wall='efe4c6', type='F', floors=1)),
    ((-255, -104), dict(wall='f0f0ec', roof='white', type='G', floors=2, blank=True, metal=True)),
    ((-235, -144), dict(wall='e4ddcf', roof='orange', type='G', floors=1, blank=True)),
    ((-647, -75), dict(wall='e9d9ad', roof='red', type='C', floors=1)),
    ((-930, -80), dict(wall='c98577', roof='maroon', type='G', floors=1)),
    ((175, 178), dict(wall='e9e4d8', roof='anthracite', type='G', floors=2)),
    ((132, 333), dict(wall='c8c0b2', roof='brown', type='G', blank=True, old=True)),
    ((-121, 219), dict(wall='efe8d6', roof='orange', type='C', floors=1, skylights=3)),
    ((494, 128), dict(wall='f2f0ea', type='F', floors=1, trim='8c8f92', wide=True)),        # school pavilion
    ((476, 77), dict(wall='efeee9', type='F', floors=3, trim='8f9599', wide=True)),         # school
    ((536, -30), dict(wall='d8d2c4', roof='red', type='G', floors=1, garages=True)),
    ((-138, -18), dict(wall='d9d6cc', type='F', floors=2)),
    ((138, -18), dict(wall='d8d9d4', type='F', floors=2, trim='74797c', wide=True)),
    ((-1014, -100), dict(wall='f2f1ed', roof='anthracite', floors=2)),
    ((-1032, -125), dict(wall='f2f1ed', roof='anthracite', floors=2)),
    # Jeszkowice: Jelczańska
    ((-1710, -572), dict(wall='e0cfa6', roof='brown', floors=1)),
    ((-1684, -578), dict(wall='b4bac0', roof='brown', floors=2)),
    ((-1630, -616), dict(wall='efeee9', roof='redbrown', type='H', floors=1)),
    ((-1622, -554), dict(wall='e6d79c', type='F', floors=2)),
    ((-1572, -598), dict(wall='f0eee8', roof='red', floors=1)),
    ((-1548, -541), dict(wall='f0eee8', roof='brown', floors=2)),
    ((-1520, -527), dict(wall='f0eee8', type='F', floors=2)),
    ((-1513, -574), dict(wall='f0eee8', roof='orange', type='G', floors=1, solar=True)),
    ((-1433, -571), dict(wall='e4e4e0', roof='grey', type='G', floors=1, garages=True, metal=True)),
    ((-1411, -557), dict(wall='f0f0ee', roof='light', floors=2, metal=True)),
    ((-1408, -567), dict(wall='f0f0ee', roof='light', floors=2, metal=True)),
    # Truskawkowa
    ((-1620, -641), dict(wall='b9b9b8', roof='brown', type='H', floors=1)),
    ((-1599, -726), dict(wall='ece2ca', roof='red', floors=1)),
    *[((x, z), dict(wall='f2f2f0', roof='anthracite', floors=2, band='54575b')) for x, z in ((-1566, -720), (-1570, -701), (-1574, -683), (-1579, -665))],
    # Główna
    ((-1398, -603), dict(wall='f2f1ed', roof='orange', type='G', floors=2, dormers=3)),
    ((-1390, -633), dict(wall='f2f1ed', roof='orange', type='G', floors=2, dormers=3)),
    ((-1357, -595), dict(wall='d98d80', roof='anthracite', type='G', floors=2)),
    ((-1342, -583), dict(wall='5b6068', type='F', floors=1, trim='4a4e54', wide=True)),
    ((-1336, -593), dict(wall='dfa99b', type='F', floors=1, trim='4a4e54', wide=True)),
    ((-1340, -602), dict(wall='dfa99b', type='F', floors=1)),
    ((-1335, -606), dict(wall='dfa99b', type='F', floors=1)),
    ((-1369, -449), dict(wall='f0f0ee', roof='anthracite', type='H', floors=2)),
    ((-1317, -492), dict(wall='b9705a', roof='red', type='G', floors=1)),
    ((-1332, -670), dict(wall='cfcdc6', roof='maroon', type='G', floors=1, old=True)),
    ((-1355, -743), dict(wall='f0eee8', roof='red', type='G', floors=1)),
    ((-1341, -761), dict(wall='f0eee8', roof='red', type='G', floors=1)),
    ((-1335, -802), dict(wall='f0eee8', roof='redbrown', type='G', floors=1)),
    ((-1262, -860), dict(wall='f0eee8', roof='brown', type='G', floors=1, frame='6b4a36')),
    ((-1266, -937), dict(wall='f3f3f1', roof='anthracite', type='G', floors=1, frame='3b3d42')),
    ((-1333, -946), dict(wall='b0694c', material='Brick', roof='orange', type='G', floors=1)),      # community centre
    ((-1314, -1042), dict(wall='f0eee8', roof='brown', type='G', floors=1)),
    ((-1313, -1051), dict(wall='f0eee8', roof='brown', type='G', floors=1)),
    ((-1412, -1064), dict(wall='f0eee8', roof='brown', type='G', floors=1, frame='6b4a36')),
    ((-1433, -1062), dict(wall='ece8dd', roof='red', type='G', floors=1)),
    ((-1439, -1031), dict(wall='c3c1bb', type='F', floors=1)),
    ((-1567, -1041), dict(wall='e5d5aa', roof='brown', type='G', floors=1, frame='6b4a36')),
    ((-1574, -1073), dict(wall='f0f0ee', roof='anthracite', type='G', floors=1)),
]

WHITE, CREAM, BEIGE, YELLOW, GREY = 'f1efe9', 'ece2ca', 'dccaa8', 'e8d089', 'd3d3cf'
WALLS = {
    'old': [(CREAM, 24), (WHITE, 16), (BEIGE, 18), (YELLOW, 9), (GREY, 10), ('b7b0a4', 12), ('e3bf98', 5),
            ('cdd6b2', 4), ('c9a58c', 2)],
    'new': [(WHITE, 58), (CREAM, 14), (GREY, 15), (BEIGE, 6), (YELLOW, 4), ('e2c7a4', 3)],
}
ROOF_WALLS = {'maroon': [(YELLOW, 25), (CREAM, 35), (WHITE, 40)]}
NEW_STREETS = {'Gajowa', 'Klonowa', 'Dębowa', 'Promienna', 'Spacerowa', 'Poziomkowa', 'Jagodowa', 'Malinowa',
               'Jeżynowa', 'Kwiatowa', 'Diamentowa', 'Wiśniowa', 'Jabłoniowa', 'Tęczowa', 'Słoneczna', 'Radosna',
               'Pogodna', 'Morelowa', 'Truskawkowa', 'Wspólna', 'Sezamkowa', 'Cukierkowa', 'Orzechowa', None}
TILED = {'orange', 'red', 'redbrown', 'maroon', 'brown'}


def pick(rng, weighted):
    total = sum(w for _, w in weighted)
    at = rng.random() * total
    for value, w in weighted:
        at -= w
        if at <= 0:
            return value
    return weighted[-1][0]


def long_axis(poly):
    ring = np.array(poly.minimum_rotated_rectangle.exterior.coords)
    e0, e1 = ring[1] - ring[0], ring[2] - ring[1]
    e = e0 if np.hypot(*e0) >= np.hypot(*e1) else e1
    return math.atan2(e[1], e[0])


class Frame:
    """The building's own axes: u along the long side, v across it."""

    def __init__(self, poly):
        self.angle = long_axis(poly)
        c = poly.minimum_rotated_rectangle.centroid
        self.cx, self.cz = c.x, c.y
        self.cos, self.sin = math.cos(self.angle), math.sin(self.angle)

    def world(self, u, v):
        return self.cx + u * self.cos - v * self.sin, self.cz + u * self.sin + v * self.cos

    def local(self, poly):
        return rotate(shapely.affinity.translate(poly, -self.cx, -self.cz), -self.angle, (0, 0), use_radians=True)


def cluster(values, gap):
    values = sorted(values)
    groups = [[values[0]]]
    for v in values[1:]:
        (groups[-1].append(v) if v - groups[-1][0] < gap else groups.append([v]))
    return [sum(g) / len(g) for g in groups]


def rectangles(local, limit=4):
    """Splits a footprint into its largest upright rectangles (main body first, then wings)."""
    xs = cluster([p[0] for p in local.exterior.coords], 0.9)
    zs = cluster([p[1] for p in local.exterior.coords], 0.9)
    if len(xs) < 2 or len(zs) < 2:
        return [local.bounds]
    free = np.zeros((len(xs) - 1, len(zs) - 1), bool)
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cell = box(xs[i], zs[j], xs[i + 1], zs[j + 1])
            free[i, j] = cell.intersection(local).area > 0.55 * cell.area
    out = []
    left = free.copy()
    while len(out) < limit and left.any():
        best = (0, None)
        for i0 in range(len(xs) - 1):
            for i1 in range(i0 + 1, len(xs)):
                for j0 in range(len(zs) - 1):
                    for j1 in range(j0 + 1, len(zs)):
                        if free[i0:i1, j0:j1].all():
                            w, d = xs[i1] - xs[i0], zs[j1] - zs[j0]
                            fresh = sum((xs[i + 1] - xs[i]) * (zs[j + 1] - zs[j])
                                        for i in range(i0, i1) for j in range(j0, j1) if left[i, j])
                            score = fresh * (min(w, d) / max(w, d)) ** 0.15
                            if score > best[0]:
                                best = (score, (i0, j0, i1, j1))
        if best[1] is None:
            break
        i0, j0, i1, j1 = best[1]
        fresh = left[i0:i1, j0:j1].any()
        left[i0:i1, j0:j1] = False
        rect = (xs[i0], zs[j0], xs[i1], zs[j1])
        if not fresh or (out and best[0] < 7):
            continue
        out.append(rect)
    return out or [local.bounds]


class Building:
    """One planned building; `parts` are placed kit assets, `roofs` the roof bodies over `poly`."""

    def __init__(self, poly, source):
        self.poly, self.id = poly, source['id'][:8]
        self.parts = []
        self.roofs = []
        self.kind = 'house'
        self.accent = None

    def put(self, asset, x, y, z, yaw, pitch=0.0, scale=(1, 1, 1), tint='ffffff'):
        self.parts.append((asset, x, y, z, yaw, pitch, *scale, tint))


def plan_buildings(data, survey, streets, ground):
    roads = [(w, line) for w, line, *_ in streets.pieces
             if w['cls'] in ('secondary', 'tertiary', 'unclassified', 'residential')]
    tree = shapely.STRtree([line for _, line in roads])
    polys, sources = [], []
    for b in data['buildings']:
        p = Polygon(b['poly']).buffer(0)
        if p.geom_type != 'Polygon' or p.area < 8 or not VILLAGE.buffer(-11).contains(p.centroid):
            continue
        polys.append(p)
        sources.append(b)
    index = shapely.STRtree(polys)
    observed = {}
    for at, facts in OBSERVED:
        near = min((i for i in index.query(Point(at).buffer(30)) if polys[i].area > 20),
                   key=lambda i: polys[i].centroid.distance(Point(at)), default=None)
        if near is not None:
            observed[near] = facts
    planned = []
    for i, (poly, source) in enumerate(zip(polys, sources)):
        b = Building(poly, source)
        rng = random.Random(b.id)
        code, colour = survey['roofs'].get(source['id'], ['', None])
        facts = observed.get(i, {})
        c = poly.centroid
        way, line = roads[tree.nearest(c)]
        b.street = way['name']
        gate = line.interpolate(line.project(c))
        b.facing = math.atan2(gate.x - c.x, gate.y - c.y)      # yaw that looks at the street
        b.road_distance = poly.distance(line)
        ring = np.array(poly.exterior.coords)
        levels = ground.top(ring[:, 0], ring[:, 1])
        b.base, b.floor = float(levels.min()) - 0.4, float(levels.max()) + 0.22
        b.neighbours = [polys[k] for k in index.query(poly.buffer(1.5)) if k != i]
        b.landmark = LANDMARKS.get(b.id)
        b.roof_colour = facts.get('roof') or colour or pick(rng, [('orange', 3), ('anthracite', 4), ('brown', 2),
                                                                  ('red', 2), ('grey', 1)])
        b.roof_rgb = survey['palette'].get(b.roof_colour, '777a7c')
        if not b.landmark:
            _style(b, source, code, facts, rng)
            _roof(b, facts, rng)
            _openings(b, facts, rng)
        planned.append(b)
    return planned


def _style(b, source, code, facts, rng):
    area, cls = b.poly.area, source['cls']
    new = b.street in NEW_STREETS and rng.random() < 0.85 and not facts.get('old')
    b.new = new
    b.type = facts.get('type') or code
    big = area > 330 or cls in ('industrial', 'warehouse') or (cls in ('office', 'school') and area > 260)
    if source['cls'] == 'greenhouse':
        b.kind = 'greenhouse'
    elif big and not facts:
        b.kind = 'hall'
    elif cls == 'garage' or (area < 58 and not facts):
        b.kind = 'garage' if 13 < area and (cls == 'garage' or rng.random() < 0.6) else 'shed'
    if (source['floors'] or 0) >= 4 or b.id in FLATS:
        b.kind = 'flats'
    if b.id in NEW_FLATS:
        b.kind = 'new_flats'
    if not b.type:
        tiled = b.roof_colour in TILED
        b.type = ('G' if tiled or rng.random() < 0.25 else 'F') if b.kind in ('garage', 'shed') else 'G'
        if b.kind in ('hall', 'flats', 'new_flats'):
            b.type = 'F'
    if b.kind in ('flats', 'new_flats', 'greenhouse'):
        b.type = 'F'
    if b.type == 'F' and b.roof_colour in TILED and b.kind == 'house':
        b.roof_colour = 'grey'
    walls = ROOF_WALLS.get(b.roof_colour) if rng.random() < 0.5 else None
    b.wall = facts.get('wall') or pick(rng, walls or WALLS['new' if new else 'old'])
    b.metal = facts.get('metal', b.roof_colour in ('grey', 'light', 'white', 'teal', 'green'))
    b.wall_material = facts.get('material', 'Plaster')
    b.band = facts.get('band')
    if b.kind == 'house' and not new and not facts and rng.random() < 0.05:
        b.wall_material, b.wall = 'Brick', 'a8654c'
    if b.kind in ('garage', 'shed') and not facts:
        kind = pick(rng, [('Plaster', 60), ('Wood', 22), ('Brick', 12), ('Sheet', 6)])
        b.wall_material = kind
        b.wall = {'Plaster': b.wall, 'Wood': rng.choice(['7a5a3c', '8b6b48', '5f4a38']), 'Brick': 'a8654c',
                  'Sheet': rng.choice(['8d9295', '7f3b30', '5b6b58'])}[kind]
    b.plinth = rng.choice(['8f8b84', '7b7a77', '9c9184', '6f6b66'])
    b.trim = facts.get('trim')
    if b.kind == 'hall':
        b.wall = rng.choice(['e6e5df', 'dcdcd6', 'd2d4d2'])
        b.trim = '9aa0a3'
    floors = facts.get('floors') or source['floors']
    short = min(_sides(b.poly))
    if b.kind in ('garage', 'shed'):
        b.floors, b.eaves = 1, rng.uniform(2.35, 2.75)
    elif b.kind == 'hall':
        b.floors = min(floors or 1, 3)
        b.eaves = max(4.6, b.floors * 3.6) + (1.2 if area > 1000 else 0)
    elif b.kind == 'flats':
        b.floors = 5
        b.eaves = 5 * STOREY + 0.7
    elif b.kind == 'new_flats':
        b.floors = 4
        b.eaves = 4 * 2.95 + 0.6
    elif b.type == 'F':
        b.floors = floors or (2 if area < 260 else 1)
        b.eaves = b.floors * STOREY + 0.55
    elif b.type == 'H':
        b.floors = floors or (1 if area > 150 or rng.random() < 0.55 else 2)
        b.eaves = b.floors * STOREY + 0.15
    else:
        b.floors = floors or (2 if rng.random() < 0.22 else 1)
        b.eaves = b.floors * STOREY + rng.choice([0.2, 0.5, 0.9])
    if b.kind == 'house' and short > 13 and b.floors == 1:
        b.eaves = STOREY + 0.2


def _sides(poly):
    ring = np.array(poly.minimum_rotated_rectangle.exterior.coords)
    return np.hypot(*(ring[1] - ring[0])), np.hypot(*(ring[2] - ring[1]))


def _roof(b, facts, rng):
    b.frame = Frame(b.poly)
    local = b.frame.local(b.poly)
    rects = rectangles(local)
    b.rects = rects
    if b.type == 'F' or b.kind in ('flats', 'new_flats', 'hall') and b.type != 'G':
        b.type = 'F'
        return
    low = b.kind in ('garage', 'shed', 'hall')
    overhang = 0.3 if low else rng.uniform(0.45, 0.65)
    main = rects[0]
    w, d = main[2] - main[0], main[3] - main[1]
    along = w >= d
    if b.type == 'g' and max(w, d) / min(w, d) < 2.2:
        along = not along
    span = d if along else w
    if b.type == 'H':
        slope = rng.uniform(24, 30) if span > 9 else rng.uniform(30, 36)
    elif low:
        slope = rng.uniform(16, 26)
    else:
        slope = rng.uniform(38, 44) if span < 9.5 else rng.uniform(33, 38) if span < 12 else rng.uniform(26, 31)
    if facts.get('blank'):
        slope = min(slope, 30)
    b.slope = math.radians(slope)
    b.roofs.append(dict(rect=main, along=along, hip=b.type == 'H', overhang=overhang, eaves=b.eaves))
    for r in rects[1:]:
        rw, rd = r[2] - r[0], r[3] - r[1]
        if min(rw, rd) < 1.6:
            continue
        # A wing's ridge runs out of the main body and its roof reaches back to the main ridge.
        beside = r[2] <= main[0] + 0.5 or r[0] >= main[2] - 0.5
        r2 = list(r)
        reach = 0.5 * (d if not beside else w)
        if beside:
            if r[0] >= main[2] - 0.5:
                r2[0] -= min(reach, w / 2)
            else:
                r2[2] += min(reach, w / 2)
        elif r[1] >= main[3] - 0.5:
            r2[1] -= min(reach, d / 2)
        else:
            r2[3] += min(reach, d / 2)
        shallow = (rw if beside else rd) < 1.4
        b.roofs.append(dict(rect=tuple(r2), along=beside, hip=b.type == 'H' and not shallow, overhang=overhang,
                            eaves=b.eaves, wing=True))
    if b.type == 'C' and len(b.roofs) == 1 and b.kind == 'house':
        # Seen from above these roofs have a cross gable that the plain footprint does not show.
        size = 0.42 * (w if along else d)
        at = rng.uniform(-0.2, 0.2) * (w if along else d) + ((main[0] + main[2]) / 2 if along else (main[1] + main[3]) / 2)
        side = _street_side(b, along)
        mid = (main[1] + main[3]) / 2 if along else (main[0] + main[2]) / 2
        if along:
            r = (at - size / 2, mid, at + size / 2, main[3] + 0.02) if side > 0 else (at - size / 2, main[1] - 0.02, at + size / 2, mid)
        else:
            r = (mid, at - size / 2, main[2] + 0.02, at + size / 2) if side > 0 else (main[0] - 0.02, at - size / 2, mid, at + size / 2)
        b.roofs.append(dict(rect=r, along=not along, hip=False, overhang=overhang, eaves=b.eaves, wing=True, gable_wall=True))


def _street_side(b, along):
    """+1 if the street lies on the +v (or +u) side of the main ridge."""
    dx, dz = math.sin(b.facing), math.cos(b.facing)
    v = -dx * b.frame.sin + dz * b.frame.cos
    u = dx * b.frame.cos + dz * b.frame.sin
    return 1 if (v if along else u) > 0 else -1


def walls_of(poly):
    """Outer walls as (x0, z0, x1, z1, outward yaw, length)."""
    ring = shapely.get_coordinates(shapely.geometry.polygon.orient(poly, 1.0).exterior)
    out = []
    for (x0, z0), (x1, z1) in zip(ring[:-1], ring[1:]):
        n = math.hypot(x1 - x0, z1 - z0)
        if n > 0.05:
            out.append((x0, z0, x1, z1, math.atan2(z1 - z0, -(x1 - x0)), n))
    return out


def _angle_between(a, b):
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


def _openings(b, facts, rng):
    if b.kind == 'greenhouse':
        return
    walls = []
    for x0, z0, x1, z1, yaw, n in walls_of(b.poly):
        nx, nz = math.sin(yaw), math.cos(yaw)
        probe = LineString([((x0 + x1) / 2 + nx * r, (z0 + z1) / 2 + nz * r) for r in (0.3, 1.1)])
        if n >= 1.3 and not any(p.intersects(probe) for p in b.neighbours):
            walls.append((x0, z0, x1, z1, yaw, n))
    if not walls:
        return
    front = max(walls, key=lambda w: w[5] ** 0.6 * (1.25 - _angle_between(w[4], b.facing) / math.pi) ** 2)

    def at(wall, s, out=0.0):
        x0, z0, x1, z1, yaw, n = wall
        return (x0 + (x1 - x0) * s / n + math.sin(yaw) * out, z0 + (z1 - z0) * s / n + math.cos(yaw) * out)

    if b.kind in ('garage', 'shed'):
        x0, z0, x1, z1, yaw, n = front
        x, z = at(front, n / 2)
        tint = rng.choice(['ffffff', '9aa0a4', '6b4a36', '7c8f7a', 'b9b4a8'])
        if b.kind == 'garage' and n > 2.7:
            count = max(1, int(n // 3.2)) if b.poly.area > 60 else 1
            for k in range(count):
                x, z = at(front, n * (k + 0.5) / count)
                b.put('garage_door', x, b.floor - 0.18, z, yaw, tint=tint)
        else:
            b.put('door_shed', x, b.floor - 0.15, z, yaw, tint=rng.choice(['7b5a3e', '9b9b98', '56684f']))
            for w in walls:
                if w is not front and w[5] > 2.4 and rng.random() < 0.4:
                    x, z = at(w, w[5] / 2)
                    b.put('win_small', x, b.floor + 1.1, z, w[4])
        return

    dark = b.new and rng.random() < 0.7
    frame = rng.choice(['50535a', '3b3d42', '6b4f3c']) if dark else rng.choice(['ffffff', 'ffffff', 'ffffff', 'f3efe6', '7b563c'])
    frame = b.frame_tint = facts.get('frame', frame)
    storey = 2.95 if b.kind == 'new_flats' else 3.6 if b.kind == 'hall' else STOREY
    door_at = None
    for wall in walls:
        x0, z0, x1, z1, yaw, n = wall
        is_front = wall is front
        towards = _angle_between(yaw, b.facing) < 1.0
        if b.kind == 'flats':
            _flats_wall(b, wall, at, rng)
            continue
        if b.kind == 'new_flats':
            _new_flats_wall(b, wall, at, rng)
            continue
        if b.kind == 'hall':
            count = int(n // 4.6)
            for k in range(count):
                x, z = at(wall, n * (k + 0.5) / count)
                if is_front and k % 5 == 2:
                    b.put('gate_hall', x, b.floor - 0.15, z, yaw, tint=rng.choice(['8b9296', 'c9ccc9', '5e7d94']))
                    continue
                for f in range(b.floors):
                    b.put('win_strip', x, b.floor + 1.3 + f * storey, z, yaw, scale=(1.25, 1.0, 1))
            continue
        if facts.get('garages'):
            if is_front:
                for k in range(int(n // 3.1)):
                    x, z = at(wall, (k + 0.5) * 3.1 + (n % 3.1) / 2)
                    b.put('garage_door', x, b.floor - 0.18, z, yaw, tint='8a4b3a')
            continue
        if facts.get('blank'):
            if is_front:
                for k in range(max(1, int(n // 14))):
                    x, z = at(wall, n * (k + 0.5) / max(1, int(n // 14)))
                    b.put('gate_hall', x, b.floor - 0.15, z, yaw, tint='7c6a55' if facts.get('old') else 'aab0b2')
            elif n > 12:
                for k in range(int(n // 6)):
                    x, z = at(wall, n * (k + 0.5) / int(n // 6))
                    b.put('win_small', x, b.floor + 2.2, z, yaw)
            continue
        pitch_of = 2.6 if facts.get('wide') else 3.1
        count = max(0, round((n - 0.9) / pitch_of)) if n > 1.9 else 0
        blank_side = not towards and n < 12 and rng.random() < 0.18
        used = []
        if is_front:
            slots = list(range(max(1, count)))
            door_slot = rng.choice(slots) if count > 1 else 0
            garage = (b.new and n > 8 and b.poly.area > 115 and rng.random() < 0.55) or (not b.new and n > 10 and rng.random() < 0.2)
            garage_slot = None
            if garage and count >= 3:
                garage_slot = 0 if door_slot >= count / 2 else count - 1
            for k in slots:
                s = n * (k + 0.5) / max(1, count)
                x, z = at(wall, s)
                if k == door_slot:
                    door_at = (x, z, yaw)
                    if b.new:
                        b.put('door_modern', x, b.floor, z, yaw, tint=frame if dark else '5a5d60')
                        b.put('canopy', x, b.floor + 2.45, z, yaw, tint='4a4d50')
                    else:
                        b.put('door_old', x, b.floor, z, yaw, tint=rng.choice(['7a4c30', '8d6a48', 'f2f0ea', '5b3b2a', '6d7a66']))
                        if rng.random() < 0.6:
                            b.put('porch', x, b.floor, z, yaw, tint=b.roof_rgb)
                        else:
                            b.put('canopy', x, b.floor + 2.35, z, yaw, tint='7d6a5b')
                    b.put('steps', x, b.floor, z, yaw)
                    used.append((k, 0))
                elif k == garage_slot:
                    b.put('garage_door', x, b.floor - 0.18, z, yaw, tint=frame if dark else rng.choice(['f4f3ef', '8a5a3c', '8d9295']))
                    b.garage_at = (x, z, yaw)
                    used.append((k, 0))
        for f in range(b.floors):
            for k in range(count):
                if (k, f) in used or (blank_side and not (f == 0 and k == 0)):
                    continue
                if not is_front and rng.random() < 0.14:
                    continue
                x, z = at(wall, n * (k + 0.5) / count)
                y = b.floor + f * storey
                if b.new and not towards and f == 0 and n > 6 and rng.random() < 0.45:
                    b.put('win_terrace', x, y + 0.05, z, yaw, tint=frame)
                elif f > 0 and towards and k == count // 2 and rng.random() < 0.45 and n > 5:
                    b.put('win_tall', x, y + 0.05, z, yaw, tint=frame)
                    b.put('balcony', x, y - 0.02, z, yaw, tint='3f4246' if b.new else rng.choice(['ffffff', '6b6f73', '7a4c30']))
                elif not is_front and k == count - 1 and rng.random() < 0.3:
                    b.put('win_small', x, y + 1.35, z, yaw, tint=frame)
                else:
                    big = facts.get('wide') or (b.type == 'F' and rng.random() < 0.6) or (towards and rng.random() < 0.35)
                    b.put('win_wide' if big else 'win_double', x, y + 0.88, z, yaw, tint=frame)
        for s in (0.12, n - 0.12):
            if n > 4 and towards != (s < 1) and b.type != 'F':
                x, z = at(wall, s, 0.02)
                b.put('downpipe', x, b.floor - 0.2, z, yaw, scale=(1, b.eaves + 0.1, 1), tint='6d6f70' if b.new else 'a98d74')
        if b.new and rng.random() < 0.12 and not is_front:
            x, z = at(wall, n * 0.8)
            b.put('ac_unit', x, b.floor + 2.4, z, yaw)
    b.door = door_at
    _roof_details(b, facts, rng, frame)


FLATS = {'83f7dedc', 'cc318931', 'beec048f', '9e18f7d7', '27c6b981', 'd29afffe', '11050af0', 'c18d39e1', '69a1b5cb',
         '60bcff13', '50e3010e', '5e5921e2'}
NEW_FLATS = {'a1c929bd', '82b90a86', '7feffda9'}
BLOCK_TINTS = [('eceeee', 'aeb6bb', '8f989e'), ('e6cda6', 'c98f5c', 'b26a42'), ('d9c4a4', 'b65f43', '9c4a35')]


def _flats_wall(b, wall, at, rng):
    x0, z0, x1, z1, yaw, n = wall
    body, band, balcony = BLOCK_TINTS[0 if b.poly.centroid.y > 8 else 1 if b.poly.centroid.y > -25 else 2]
    b.wall, b.trim = body, band
    facing_road = _angle_between(yaw, b.facing) < 0.9
    count = int(n // 3.0)
    if n < 6:
        count = 1 if n > 2.4 else 0
    gable = n < 13 and not facing_road
    for k in range(count):
        x, z = at(wall, n * (k + 0.5) / count)
        for f in range(b.floors):
            y = b.floor + f * STOREY
            if f == 0 and facing_road and b.id in ('27c6b981', '69a1b5cb', '9e18f7d7'):
                b.put('win_shop', x, y, z, yaw, tint='5b5f63')
            elif f == 0 and k % 4 == 1 and not facing_road:
                b.put('door_modern', x, y, z, yaw, tint='6d7174')
                b.put('canopy', x, y + 2.45, z, yaw, tint='8b8f92')
            elif k % 3 == 1 and not gable and f > 0:
                b.put('win_tall', x - math.cos(yaw) * 0.55, y + 0.05, z + math.sin(yaw) * 0.55, yaw)
                b.put('win_double', x + math.cos(yaw) * 0.75, y + 0.88, z - math.sin(yaw) * 0.75, yaw)
                b.put('balcony_block', x, y - 0.02, z, yaw, tint=balcony)
            elif not gable or k % 2 == 0:
                b.put('win_wide' if k % 2 else 'win_double', x, y + 0.88, z, yaw)


def _new_flats_wall(b, wall, at, rng):
    x0, z0, x1, z1, yaw, n = wall
    b.wall, b.trim = 'f2f1ee', '4c5055'
    count = int(n // 3.3)
    for k in range(count):
        x, z = at(wall, n * (k + 0.5) / count)
        for f in range(b.floors):
            y = b.floor + f * 2.95
            if k % 2 == 1 and n > 9:
                b.put('win_terrace', x, y + 0.05, z, yaw, tint='44474c')
                if f:
                    b.put('balcony', x, y - 0.02, z, yaw, tint='44474c')
            else:
                b.put('win_wide', x, y + 0.88, z, yaw, tint='44474c')


def _roof_details(b, facts, rng, frame_tint):
    fr = b.frame
    if b.type == 'F':
        top = b.floor + b.eaves + 0.25
        u0, v0, u1, v1 = b.rects[0]
        for _ in range(2 if b.kind == 'house' else 5):
            x, z = fr.world(rng.uniform(u0 + 1.2, u1 - 1.2), rng.uniform(v0 + 1.2, v1 - 1.2))
            b.put('chimney', x, top - 0.35, z, -fr.angle, scale=(1, 0.8, 1), tint=b.wall)
        return
    main = b.roofs[0]
    u0, v0, u1, v1 = main['rect']
    along = main['along']
    half = (v1 - v0 if along else u1 - u0) / 2
    ridge = b.floor + b.eaves + math.tan(b.slope) * half
    length = (u1 - u0) if along else (v1 - v0)
    mid = ((v0 + v1) / 2) if along else ((u0 + u1) / 2)
    run = length / 2 - (half if main['hip'] else 0)
    centre = (u0 + u1) / 2 if along else (v0 + v1) / 2

    def spot(s, across):
        """Point on the main roof: s along the ridge, `across` metres from it (sign picks the slope)."""
        u, v = (centre + s, mid + across) if along else (mid + across, centre + s)
        x, z = fr.world(u, v)
        return x, ridge - abs(across) * math.tan(b.slope), z

    yaw_plus = math.atan2(-fr.sin, fr.cos) if along else math.atan2(fr.cos, fr.sin)
    if b.kind == 'house':
        s, off = rng.uniform(-0.6, 0.6) * max(run, 0.5), rng.choice([-1, 1]) * rng.uniform(0.3, 0.9)
        x, y, z = spot(s, off)
        b.put('chimney_brick' if not b.new and rng.random() < 0.55 else 'chimney', x, y - 0.5, z, -fr.angle,
              scale=(1, 1.25, 1), tint='ffffff' if not b.new else b.wall)
    side = _street_side(b, along)
    slopes = {1: yaw_plus, -1: yaw_plus + math.pi}
    count = facts.get('skylights', rng.choice([0, 0, 1, 2]) if b.floors == 1 or b.new else 0)
    for k in range(count if half > 3 and run > 2 else 0):
        sgn = side if k % 2 == 0 else -side
        x, y, z = spot(rng.uniform(-0.75, 0.75) * run, sgn * half * 0.5)
        b.put('skylight', x, y + 0.12, z, slopes[sgn], b.slope, tint='4a4d52')
    dormers = facts.get('dormers', 0) or (rng.choice([1, 2]) if b.floors == 1 and b.type in 'GC' and half > 3.6 and rng.random() < 0.3 else 0)
    for k in range(dormers if len(b.roofs) == 1 and run > 2.2 else 0):
        s = run * ((k + 0.5) / dormers * 1.5 - 0.75)
        x, y, z = spot(s, side * half * 0.62)
        b.put('dormer', x, y - 0.25, z, slopes[side], tint=b.wall)
    # Solar panels face the sun: use the slope that looks most to the south.
    if (rng.random() < 0.17 or facts.get('solar')) and half > 2.6 and run > 2.4 and not dormers:
        sgn = min((1, -1), key=lambda k: _angle_between(slopes[k], 0.0))
        if _angle_between(slopes[sgn], 0.0) < 1.3:
            n = max(1, int(run * 1.5 // 3.15))
            for k in range(n):
                x, y, z = spot((k - (n - 1) / 2) * 3.15, sgn * half * 0.52)
                b.put('solar_row', x, y + 0.13, z, slopes[sgn], b.slope)


__all__ = ['plan_buildings', 'walls_of', 'Building', 'Frame', 'unary_union']
