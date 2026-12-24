"""The railway through the station of Mikołów: its embankment, the white arched bridge over ul. Prusa, two platforms and the
wires above the three tracks.

The game itself lays the ballast and the rails, at the heights given by raisedRails in mikolowData.ts. Distances are measured
along the easternmost track, the one beside platform 1, from south-west to north-east; offsets to its right, which is where
the station stands, are positive.
"""
import math
import random

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from earthwork import GRASS, Earthwork
from floor import offset_line, polygon_at
from land import Street
from mesh import unit
from pictures import CUTOUTS

BALLAST, OLD_BALLAST, DRY, BRUSH = 'Gravel:b7a48e', 'Gravel:9d8f7c', 'DryGrass:a6a468', 'Foliage:7f8a4a'
SLABS, EDGE, YELLOW = 'Slabs:bcb6a9', 'Concrete:c6c2b8', 'Plain:cdb24a'
WHITE, SHADED, RUST = 'e9eae6', 'c9cac5', '80594a'
# Platform 1: how far away its outer edge lies, as (distance along the track, offset). Its inner edge is straight.
OUTER = ((338, 3.9), (361.5, 4.5), (366.2, 7.3), (389.5, 7.7), (406.2, 9.4), (436.0, 9.4), (437.0, 11.4), (441.0, 11.5), (462.7, 9.5), (524.2, 3.9), (548.0, 2.9))
INNER, HIGH = 1.75, 0.36
ISLAND = ((342, -1.6, -2.8), (377, -1.4, -3.3), (411, -1.4, -4.1), (437, -1.6, -4.4), (454, -1.5, -4.2), (482, -1.3, -3.2), (533, -1.0, -2.4))          # platform 2: along, near edge, far edge
# Behind the station the lawn climbs from its rear wall to the platform: where that slope begins.
LAWN = ((331.9, 14.4), (338, 15.6), (345, 21.0), (352, 27.0), (358, 30.0), (392, 30.0), (399, 23.0), (406, 17.2), (420, 16.6), (437, 15.3), (446, 14.6))
PORTALS = (35, 77, 119, 161, 203, 245, 286, 341, 385)
MASTS = (429, 473, 517)


class Track(Street):
    """One line of rails, with the height of its bed."""

    def __init__(self, name, stretch):
        super().__init__(name, [(x, z) for x, _, z in stretch])
        self.marks, self.beds = [self.line.project(Point(x, z)) for x, _, z in stretch], [y for _, y, _ in stretch]

    def bed(self, s):
        return float(np.interp(s, self.marks, self.beds))

    def at(self, s, off=0.0):
        """Like Street.at, but it turns gently at every bend, so that neighbouring cross-sections do not fold over each other."""
        long = self.line.length
        t = min(max(s, 0.0), long)
        a, b, q = (self.line.interpolate(v) for v in (max(0.0, t - 9), min(long, t + 9), t))
        n = a.distance(b)
        ux, uz = (b.x - a.x) / n, (b.y - a.y) / n
        return q.x + ux * (s - t) - uz * off, q.y + uz * (s - t) + ux * off, ux, uz


class Railway:
    """All three tracks, seen from the first of them."""

    def __init__(self, land):
        self.land = land
        self.a, self.b, self.c = (Track(name, stretch) for name, stretch in zip('ABC', land.game['raisedRails'][1:4]))
        self.bridge = land.game['railwayBridges'][0]
        self.seen = {}
        for track in (self.b, self.c):
            rows = sorted((*self.a.locate(p.x, p.y), track.bed(d)) for d in np.arange(0.0, track.line.length, 3.0) for p in [track.line.interpolate(d)])
            self.seen[track.name] = tuple(np.array(v) for v in zip(*rows))
        middle, _ = self.a.locate(self.bridge['x'], self.bridge['z'])
        self.start, self.end = middle - self.bridge['spanLength'] / 2, middle + self.bridge['spanLength'] / 2          # the open span
        self.axis = self.a.locate(self.bridge['x'], self.bridge['z'])[1]

    def beside(self, name, s):
        """The offset of another track and the height of its bed. Beyond its ends the next track stands in for it."""
        marks, offs, beds = self.seen[name]
        if name == 'C' and s < marks[0]:
            return self.beside('B', s)
        if name == 'C' and s > marks[-1]:
            off, bed = self.beside('B', s)
            t = min(1.0, (s - marks[-1]) / 14)
            return offs[-1] + (off - offs[-1]) * t, beds[-1] + (bed - beds[-1]) * t
        return float(np.interp(s, marks, offs)), float(np.interp(s, marks, beds))

    def ground(self, s, off):
        x, z, *_ = self.a.at(s, off)
        return self.land.ground.height(x, z)

    def point(self, s, off, y=None):
        x, z, *_ = self.a.at(s, off)
        return x, self.land.ground.height(x, z) if y is None else y, z

    def outer(self, s):
        return float(np.interp(s, *zip(*OUTER)))

    def on_platform(self, s):
        return OUTER[0][0] <= s <= OUTER[-1][0]

    def crest(self, s):
        """The upper edge of the eastern slope: its offset and height."""
        if self.on_platform(s):
            return self.outer(s) + 0.6, self.a.bed(s) + HIGH - 0.05
        return (5.0 if self.end - 9 < s < OUTER[0][0] else 3.6), self.a.bed(s) - 0.02

    def foot(self, s, side):
        """Where the slope meets the ground on either side."""
        if side > 0 and LAWN[0][0] <= s <= LAWN[-1][0]:
            return float(np.interp(s, *zip(*LAWN)))
        if side > 0:
            (off, y), fall = self.crest(s), 1.4 if s < self.start else 2.0
        else:
            off, y = self.beside('C', s)
            off, fall = off - 3.2, 1.4 if s < self.start else 1.6 if s < 352 else 2.2
        reach = 0.0
        for _ in range(8):
            reach = fall * max(0.0, y - self.ground(s, off + side * reach))
        out = off + side * (reach + 0.3)
        return min(out, 14.2) if side > 0 and 262 < s < self.start + 1 else out          # two houses stand close to the bank

    def section(self, s):
        """From west to east: the foot of the bank, its crest, the beds of all tracks, and the edge of the platform or the crest."""
        (b, tb), (c, tc), ta = self.beside('B', s), self.beside('C', s), self.a.bed(s)
        middle, west = (b + c) / 2, self.foot(s, -1)
        offs = ((west, None), (c - 3.2, tc), (min(c + 2.8, middle), tc), (max(b - 2.8, middle), tb), (b, tb), (0.0, ta), (INNER, ta))
        return [self.point(s, off, self.ground(s, off) - 0.1 if y is None else y - 0.02) for off, y in offs]

    def lawn(self, s):
        """What lies east of the track: the crest and the foot of the slope."""
        off, y = self.crest(s)
        foot = self.foot(s, 1)
        half = off + (foot - off) * 0.5          # a gentle hollow, as earth lies
        return [self.point(s, off, y), self.point(s, half, y + (self.ground(s, foot) - y) * 0.56), self.point(s, foot, self.ground(s, foot) - 0.1)]


def steps(s0, s1, longest, *stops):
    """Distances from s0 to s1, no further apart than `longest`, with all `stops` between them."""
    marks = [s0, *sorted(s for s in stops if s0 < s < s1), s1]
    return [a + (b - a) * k / n for a, b in zip(marks, marks[1:]) for n in [max(1, math.ceil((b - a) / longest))] for k in range(n)] + [s1]


def build_railway(q):
    """The earth and everything that is part of it. Comes before the houses and the ground, which have to know its height."""
    scene, rail = q.scene, Railway(q.land)
    q.rail = rail
    earth = rail.earth = Earthwork(q.land, scene.model('railway embankment'))
    walls = scene.fences.boxes
    ends = [(0.0, rail.start - 0.45, 9.5), (rail.end + 0.45, 558.0, 7.0)]
    feet = {-1: [], 1: []}
    for s0, s1, longest in ends:
        marks = steps(s0, s1, longest, *(s for s, *_ in (*OUTER, *LAWN)), 352)
        for a, b in zip(marks, marks[1:]):
            near = min(abs((a + b) / 2 - rail.start), abs((a + b) / 2 - rail.end)) < 13
            bank = BRUSH if near else DRY
            wide = rail.beside('B', a)[0] - rail.beside('C', a)[0] > 7
            top = (BALLAST, 1.0, 1.0)
            earth.net([rail.section(a), rail.section(b)], [(bank, 0.8, 1.0), top, (DRY if wide else OLD_BALLAST, 1.0, 1.0), top, top, top])
            grass = GRASS if (a + b) / 2 > 345 else bank
            earth.net([rail.lawn(a), rail.lawn(b)], [(grass, 1.0, 0.92), (grass, 0.92, 0.86)] if grass == GRASS else [(grass, 1.0, 0.9), (grass, 0.9, 0.8)])
            if not rail.on_platform((a + b) / 2):          # up to the crest where there is no platform
                earth.net([[rail.point(s, INNER, rail.a.bed(s) - 0.02), rail.point(s, *rail.crest(s))] for s in (a, b)], [top])
            for side in (-1, 1):          # a wall just inside the foot keeps the taxi off the slope
                p, r = ((s, rail.foot(s, side) - side * 0.6) for s in (a, b))
                rise = max(rail.a.bed(s) - rail.ground(s, off) for s, off in (p, r))
                if rise > (0.3 if side > 0 else 0.7):
                    walls.append((*rail.a.at(*p)[:2], *rail.a.at(*r)[:2], 3.0))
        for side in (-1, 1):
            feet[side].append([rail.a.at(s, rail.foot(s, side))[:2] for s in marks])
    platforms(q, rail)
    earth.close()
    # What the bank covers. The game shows nothing of its own there.
    rail.banks = unary_union([Polygon(west + east[::-1]).buffer(0) for west, east in zip(feet[-1], feet[1])])
    scene.replaced.append(rail.banks.buffer(1.5))
    bridge(q, rail)


# -- platforms --------------------------------------------------------------------------------------

def platforms(q, rail):
    """Both platforms with their pale edges and the yellow line behind which people wait."""
    earth, m = rail.earth, rail.earth.m
    marks = steps(OUTER[0][0], OUTER[-1][0], 12, *(s for s, _ in OUTER))
    rows = [[rail.point(s, off, rail.a.bed(s) + HIGH) for off in (INNER, INNER + 0.5, INNER + 0.95, INNER + 1.08, max(INNER + 1.1, rail.outer(s)), rail.outer(s) + 0.6)] for s in marks]
    for row in rows:
        row[-1] = (row[-1][0], row[-1][1] - 0.05, row[-1][2])
    plain = lambda look: (look, 1.0, 1.0)
    earth.net(rows, [plain(EDGE), plain(SLABS), plain(YELLOW), plain(SLABS), (GRASS, 1.0, 1.0)])
    m.paint('Concrete', '9b978c')
    for a, b, s0, s1 in zip(rows, rows[1:], marks, marks[1:]):
        (ax, ay, az), (bx, by, bz) = a[0], b[0]
        ux, uz = rail.a.at((s0 + s1) / 2)[2:]
        m.towards([(ax, ay - HIGH - 0.1, az), (bx, by - HIGH - 0.1, bz), (bx, by, bz), (ax, ay, az)], (uz, 0, -ux), None, [0.55, 0.55, 0.8, 0.8])
    for s, way in ((marks[0], -1), (marks[-1], 1)):          # its two ends
        x, z, ux, uz = rail.a.at(s)
        a, b = rail.point(s, INNER, rail.a.bed(s) + HIGH), rail.point(s, rail.outer(s) + 0.6, rail.a.bed(s) + HIGH)
        m.towards([(a[0], a[1] - 0.6, a[2]), (b[0], b[1] - 0.6, b[2]), b, a], (ux * way, 0, uz * way), None, [0.6, 0.6, 0.85, 0.85])
    # Platform 2 is a narrow strip between two tracks.
    marks = steps(ISLAND[0][0], ISLAND[-1][0], 12, *(s for s, *_ in ISLAND))
    near, far = (lambda s, k=k: float(np.interp(s, [row[0] for row in ISLAND], [row[k] for row in ISLAND])) for k in (1, 2))
    level = lambda s: max(rail.a.bed(s), rail.beside('B', s)[1]) + 0.27
    rows = [[rail.point(s, off, level(s)) for off in (far(s) - 0.2, far(s) + 0.15, near(s) - 0.55, near(s) - 0.43, near(s) - 0.1)] for s in marks]
    earth.net(rows, [plain(EDGE), plain('Slabs:aca598'), plain(YELLOW), plain(EDGE)])
    m.paint('Concrete', '9b978c')
    for a, b, s0, s1 in zip(rows, rows[1:], marks, marks[1:]):
        ux, uz = rail.a.at((s0 + s1) / 2)[2:]
        for k, way in ((0, 1), (-1, -1)):
            m.towards([(a[k][0], a[k][1] - 0.4, a[k][2]), (b[k][0], b[k][1] - 0.4, b[k][2]), b[k], a[k]], (uz * way, 0, -ux * way), None, [0.55, 0.55, 0.8, 0.8])


# -- the bridge -------------------------------------------------------------------------------------

def bridge(q, rail):
    """The white bridge over ul. Prusa: a deck for three tracks hung from two arches, between abutments with wing walls.
    Its measures come from the map data, from which the game makes the walls that stop the taxi. +z runs north-east along it."""
    b, land, earth = rail.bridge, q.land, rail.earth
    floor = land.ground.height(b['x'], b['z'])
    half, wide, low = b['spanLength'] / 2, b['deckWidth'] / 2, b['clearance']
    long, block = half + 4.8, wide + 2.2
    m = q.scene.model('Prusa bridge')
    m.place(b['x'], floor, b['z'], b['yaw'])
    top = rail.a.bed((rail.start + rail.end) / 2) - floor
    for k in (-1, 1):
        z0, z1 = sorted((k * half, k * long))
        m.paint('Concrete', 'd9d9d3')
        m.box(-block, -1.4, z0, block, low + 0.55, z1, 'd', [0.86, 1.0])
        m.paint('Concrete', WHITE)
        for side in (-1, 1):
            x0, x1 = sorted((side * (wide + 1.45), side * (block + 0.02)))
            m.box(x0, low + 0.55, z0, x1, top + 0.75, z1, 'd')
    # The deck from below: a dark slab on five beams, and white edges with a footway outside of the arches.
    m.paint('Concrete', '8f8f8a')
    below(m, -wide - 1.4, wide + 1.4, low + 0.62, half)
    m.paint('Concrete', 'a3a39e')
    for x in (-5.2, -2.6, 0.0, 2.6, 5.2):
        m.box(x - 0.38, low, -half, x + 0.38, low + 0.62, half, 'ufb')
        below(m, x - 0.38, x + 0.38, low, half)
    for side in (-1, 1):
        m.paint('Concrete', SHADED)
        x0, x1 = sorted((side * (wide - 0.5), side * (wide + 0.55)))          # the beam from which the arch springs
        m.box(x0, low, -half, x1, top + 0.3, half, 'd')
        below(m, x0, x1, low, half)
        x0, x1 = sorted((side * (wide + 0.55), side * (wide + 1.45)))
        m.paint('Concrete', WHITE)
        m.box(x0, top - 0.5, -long, x1, top + 0.02, long, 'fb')
        below(m, x0, x1, top - 0.5, long)
        m.paint('Tubes', 'd3d7d8')
        x = side * (wide + 1.38)
        m.pane((x, top, -long), (x, top, long), (x, top + 1.1, long), (x, top + 1.1, -long), 2 * long / CUTOUTS['Tubes'])
        arch(m, side * wide, half - 0.4, top - 0.2, b['archHeight'])
    # Triangular wing walls hold the earth of the embankment.
    for k, s in ((-1, rail.start), (1, rail.end)):
        for side in (-1, 1):          # +x points north-west
            east = -side
            toe = -(rail.foot(s + k * 0.45, east) + east * 0.35) + rail.axis
            foot = lambda x: rail.ground(s, rail.axis - x) - floor - 0.5
            corner, z0, z1 = side * block, k * half, k * (half + 0.45)
            ring = [(corner, foot(corner)), (toe, foot(toe)), (toe, foot(toe) + 0.9), (corner, top + 0.2)]
            m.paint('Concrete', 'dededa')
            m.towards([(x, y, z0) for x, y in ring], (0, 0, -k), None, [0.8, 0.8, 1.0, 1.0])
            m.paint('Concrete', WHITE)
            (ax, ay), (bx, by) = ring[3], ring[2]
            m.towards([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], (0, 1, 0))
            m.towards([(ax, ay, z1), (bx, by, z1), (bx, by - 0.6, z1), (ax, ay - 0.6, z1)], (0, 0, k))
            m.towards([(bx, ring[1][1], z0), (bx, ring[1][1], z1), (bx, by, z1), (bx, by, z0)], (side, 0, 0))
            q.scene.fences.boxes.append((*m._point((corner, 0, z0))[::2], *m._point((toe, 0, z0))[::2], 3.0))
    m.place()
    # The ballast lies on the deck from one bank to the other.
    marks = steps(rail.start - 0.45, rail.end + 0.45, 10)
    rows = []
    for s in marks:
        row = rail.section(s)
        rows.append([rail.point(s, rail.axis - wide + 0.45, row[1][1]), *row[2:], rail.point(s, rail.axis + wide - 0.45, row[-1][1])])
    earth.net(rows, [(BALLAST, 1.0, 1.0)] * 6, under=False)


def below(m, x0, x1, y, half, shade=0.62):
    """The underside of something that spans the road. It is lit like a wall, or the lawns would colour it green."""
    m.face([(x0, y, -half), (x1, y, -half), (x1, y, half), (x0, y, half)], None, [shade] * 4, [(0.0, 0.0, 1.0)] * 4)


def arch(m, x, reach, base, rise, wide=0.84, count=18):
    """A white arch along z, thicker at its feet, with thin hangers down to the deck."""
    m.paint('Plain', 'f1f2ee')
    line = [(u * reach, base + rise * (1 - u * u)) for u in (-1 + 2 * k / count for k in range(count + 1))]
    rows = []
    for k, (z, y) in enumerate(line):
        (z0, y0), (z1, y1) = line[max(0, k - 1)], line[min(count, k + 1)]
        n = math.hypot(z1 - z0, y1 - y0)
        nz, ny, thick = -(y1 - y0) / n, (z1 - z0) / n, 0.4 + 0.16 * (z / reach) ** 2
        rows.append(((z + nz * thick, y + ny * thick), (z - nz * thick, y - ny * thick), (0.0, ny, nz)))
    a, b = x - wide / 2, x + wide / 2
    for (o0, i0, n0), (o1, i1, n1) in zip(rows, rows[1:]):
        m.face([(a, o0[1], o0[0]), (a, o1[1], o1[0]), (b, o1[1], o1[0]), (b, o0[1], o0[0])], None, None, [n0, n1, n1, n0])
        m.face([(b, i0[1], i0[0]), (b, i1[1], i1[0]), (a, i1[1], i1[0]), (a, i0[1], i0[0])], None, [0.6] * 4, [(0.0, 0.0, 1.0)] * 4)
        m.towards([(a, i0[1], i0[0]), (a, i1[1], i1[0]), (a, o1[1], o1[0]), (a, o0[1], o0[0])], (-1, 0, 0))
        m.towards([(b, i0[1], i0[0]), (b, i1[1], i1[0]), (b, o1[1], o1[0]), (b, o0[1], o0[0])], (1, 0, 0))
    with m.seen('mid'):
        for u in (-0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75):
            m.tube((x, base, u * reach), (x, base + rise * (1 - u * u) - 0.3, u * reach), 0.05, 4)


# -- what stands on it --------------------------------------------------------------------------------

def lay_railway(q):
    """The ground below and beside the railway, before grass covers the rest."""
    f, rail = q.floor, q.rail
    f.bare = f.bare.difference(rail.banks.buffer(-0.35)).buffer(0)
    f.lay(rail.a.strip(rail.start - 0.1, rail.end + 0.1, rail.axis - 13.5, rail.axis + 13.5), 'Pavers:bdb8ad', 0.046)
    f.lay(q.infra('parking', -293, -389).union(Polygon([(-318, -371.6), (-309.6, -383.4), (-300, -372), (-306, -362)])), 'Gravel:c9c0ad', 0.046)          # the yard west of the tracks
    # The slope below the station: green cover beside the pavement, a railing and the cycle path above it, then dry grass.
    way = LineString([(-390, -192), (-382.5, -185), (-366, -177.5), (-347.5, -174)])
    f.cushion(offset_line(way, 3.1).buffer(1.75, cap_style='flat'), '7f9440', 0.4, 1.1)
    f.lay(q.bed(-363.3, -197.3), 'DryGrass:b3925e', 0.046)
    q.scene.fence(q.scene.model('dworzec railings'), offset_line(way, 1.35), 'panel=Hoops:26282b high=0.95 step=2')


def furnish_railway(q):
    """Shelters, benches and lamps on the platforms, masts and wires, a path from the station and trees on the banks."""
    scene, rail, rng = q.scene, q.rail, random.Random('railway')
    a, earth = rail.a, rail.earth
    facing = lambda s: math.atan2(a.at(s)[3], -a.at(s)[2])          # towards the rails from platform 1

    def stand(name, s, off, turn=0.0, **more):
        scene.put(name, *a.at(s, off)[:2], facing(s) + turn, **more)
    for s, off in ((454.0, 7.4), (408.6, 8.0)):
        stand('platform_shelter', s, off)
    for s, off in ((377.0, 5.4), (393.0, 6.4), (400.5, 7.4), (420.0, 7.6), (431.0, 7.8), (444.0, 9.6), (468.0, 7.4), (484.0, 6.4)):
        stand('seat', s, off)
    for s, off in ((380.0, 5.6), (415.6, 8.2), (447.0, 9.8), (470.6, 7.4)):
        stand('slat_bin', s, off)
    for s in (366, 397, 424, 461, 492, 520):
        stand('platform_lamp', s, min(rail.outer(s) - 0.4, 6.2))
    for s, off in ((387.0, 6.6), (438.6, 9.6), (500.0, 5.2)):
        stand('station_name', s, off)
    for s, off in ((403.4, 8.6), (446.0, 10.0)):
        stand('info_board', s, off)
    for s in (400, 456, 505):          # on platform 2
        stand('platform_lamp', s, float(np.interp(s, [row[0] for row in ISLAND], [(row[1] + row[2]) / 2 for row in ISLAND])))
    # The path from the rear door of the station and the one from the car park.
    door = LineString([(-335.4, -208.5), (-355.8, -223.4)])
    earth.lay(door.buffer(1.35, cap_style='flat'), 'Pavers:c3bdb1', 0.05)
    way = LineString([(-299.0, -274.0), (-310.0, -279.6)]).buffer(1.3, cap_style='flat')
    earth.lay(way.difference(a.strip(400, 470, -2, 11.9)), 'Pavers:c6b387', 0.05)
    wires(q, rail)
    plants(q, rail, rng)


def wires(q, rail):
    """Rust-brown lattice masts, joined to portals where the tracks run close together, and the wires that they carry."""
    m, scene, a = q.scene.model('railway masts'), q.scene, rail.a
    tracks = lambda s: ((0.0, rail.a.bed(s)), rail.beside('B', s), rail.beside('C', s))

    def lattice(x, z, y0, y1, ux, uz):
        """A mast of two channels with crossed bars between them. It is widest along the track."""
        m.paint('Plain', RUST)
        for k in (-1, 1):
            m.place(x + ux * 0.21 * k, 0.0, z + uz * 0.21 * k, math.atan2(ux, uz))
            m.box(-0.15, y0, -0.045, 0.15, y1, 0.045, 'd')
        m.place()
        m.paint('Truss', RUST)
        long = round((y1 - y0) / 0.6)
        for k in (-1, 1):
            dx, dz = -uz * 0.13 * k, ux * 0.13 * k
            m.face([(x + dx - ux * 0.2, y0, z + dz - uz * 0.2), (x + dx + ux * 0.2, y0, z + dz + uz * 0.2), (x + dx + ux * 0.2, y1, z + dz + uz * 0.2), (x + dx - ux * 0.2, y1, z + dz - uz * 0.2)], [(0, long), (1, long), (1, 0), (0, 0)])

    def beam(p, r, y, high=0.5):
        (px, pz), (rx, rz) = p, r
        n = math.dist(p, r)
        m.paint('Plain', RUST)
        for up in (0.0, high):
            m.beam((px, y + up, pz), (rx, y + up, rz), 0.34, 0.075)
        m.paint('Truss', RUST)
        dx, dz = -(rz - pz) / n * 0.15, (rx - px) / n * 0.15
        for k in (-1, 1):
            m.pane((px + dx * k, y, pz + dz * k), (rx + dx * k, y, rz + dz * k), (rx + dx * k, y + high, rz + dz * k), (px + dx * k, y + high, pz + dz * k), n / 0.7)

    height = lambda s: max(y for _, y in tracks(s)) + 7.0
    for s in PORTALS:
        _, _, ux, uz = a.at(s)
        west, east = rail.beside('C', s)[0] - 3.0, 3.1 if s < rail.start else rail.outer(s) + 0.9
        feet = [a.at(s, off)[:2] for off in (west, east)]
        for x, z in feet:
            lattice(x, z, q.land.height(x, z) - 0.2, height(s) + 0.55, ux, uz)
        beam(*feet, height(s))
        m.paint('Plain', '4a3a34')
        with m.seen('near'):
            for off, _ in tracks(s):
                x, z, *_ = a.at(s, off)
                m.tube((x, height(s) - 0.75, z), (x, height(s), z), 0.05, 4)
    for s in MASTS:
        _, _, ux, uz = a.at(s)
        for foot, (off, _) in ((3.0, (0.0, 0.0)), (rail.beside('B', s)[0] - 2.4, rail.beside('B', s)), (rail.beside('C', s)[0] - 3.0, rail.beside('C', s))):
            if s > rail.seen['C'][0][-1] and foot < -12:
                continue
            x, z, *_ = a.at(s, foot)
            tx, tz, *_ = a.at(s, off)
            lattice(x, z, q.land.height(x, z) - 0.2, height(s) + 0.3, ux, uz)
            m.paint('Plain', '6d655f')
            m.tube((x, height(s) - 0.2, z), (tx, height(s) - 0.35, tz), 0.045, 4)
            m.tube((x, height(s) - 1.5, z), (tx, height(s) - 1.35, tz), 0.04, 4)
    stops = sorted((*PORTALS, *MASTS))
    for track in 'ABC':
        place = lambda s: (0.0, rail.a.bed(s)) if track == 'A' else rail.beside(track, s)
        last = rail.seen['C'][0][-1] if track == 'C' else 560
        for s0, s1 in zip(stops, stops[1:]):
            if s1 > last + 12:
                break
            points = [[], []]
            for t in (0, 0.17, 0.34, 0.5, 0.66, 0.83, 1):
                s = s0 + (s1 - s0) * t
                (x, z, *_), y = a.at(s, place(s)[0]), place(s)[1]
                points[0].append((x, y + 6.55 - 3.6 * t * (1 - t), z))
                if t in (0, 0.34, 0.66, 1):
                    points[1].append((x, y + 5.45, z))
            for line in points:
                scene.wires.append((q.name, line))


def plants(q, rail, rng):
    """Trees and brushwood on the banks. South-west of ul. Prusa the crowns meet; along the platforms the banks are bare."""
    scene, a = q.scene, rail.a
    kinds = 'maple maple oak ash ash acacia birch clump clump grove'.split()

    def bank(s0, s1, side, every, low=0.3, high=0.85, brush=0.75):
        s = s0 + rng.uniform(0, every / 2)
        while s < s1:
            top = rail.crest(s)[0] if side > 0 else rail.beside('C', s)[0] - 3.2
            foot = rail.foot(s, side)
            off = top + (foot - top) * rng.uniform(low, high)
            kind = rng.choice(kinds)
            scene.plant(kind, *a.at(s, off)[:2], rng.uniform(0.85, 1.15) * (0.8 if kind == 'grove' else 1.0), 0.3, spacing=0.35)
            if rng.random() < brush:
                scene.plant(rng.choice(('thicket', 'thicket', 'bush')), *a.at(s + rng.uniform(2, every - 2), foot - side * rng.uniform(0.6, 2.0))[:2], rng.uniform(0.8, 1.3), 0.3, spacing=0.2, crowded=True)
            s += every * rng.uniform(0.85, 1.2)
    for side in (-1, 1):
        bank(6, 150, side, 13)
        bank(150, rail.start - 6, side, 7.5)
    # Beside the bridge: rust-coloured shrubs on its slopes, and old trees above them.
    for s0, s1, side, count in ((rail.end + 1.5, 348, 1, 13), (rail.end + 1.5, 356, -1, 9), (rail.start - 12, rail.start - 1.5, -1, 5)):
        for k in range(count):
            s = rng.uniform(s0, s1)
            top, foot = rail.crest(s)[0] if side > 0 else rail.beside('C', s)[0] - 3.2, rail.foot(s, side)
            scene.plant(rng.choice(('thicket', 'thicket', 'shrub', 'bush')), *a.at(s, top + (foot - top) * rng.uniform(0.15, 1.0))[:2], rng.uniform(0.6, 1.1), 0.2, rng.choice(('c89a5c', 'b8804c', 'a8a85c', '9cb068')), spacing=0.1, crowded=True)
    for x, z, size, kind in ((-372.2, -206.8, 1.05, 'maple'), (-364.6, -211.4, 0.95, 'ash'), (-367.4, -220.8, 1.1, 'oak'), (-359.8, -227.4, 0.9, 'maple'), (-376.4, -213.0, 0.8, 'acacia')):
        scene.plant(kind, x, z, size, 0.2, spacing=0.2, crowded=True)
    q.wood(polygon_at(q.areas, -380.3, -263.2, 'land'), 'maple*3 oak ash*2 birch gold', gap=7.0, deep=90, brush=0.4, near=3.2, seed='west of the railway')
