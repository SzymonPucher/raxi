"""The three roundabouts of ul. Prusa: beside ul. Kolejowa, in front of the station and beyond the viaduct.

The game draws their asphalt. It leaves out its own plain islands where this puts better ones: an apron of setts between two kerbs
and beds of low shrubs in patterns taken from the aerial photo. Around them lie the wedges of setts between carriageways that part,
the lines and signs where traffic gives way, and the forecourt of the block of flats with the mural.
"""
import math
import random

import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from floor import Floor, scattered
from mesh import unit

SETTS, KERB, STONE = 'Setts:c9c5ba', 'Concrete:d6d3c9', 'c9c6bc'
APRON = 1.95          # how wide the setts are around the beds
SOIL = 0.17           # how high the ground between the shrubs lies
MEET = 0.6            # how close the end of a road lies to the roundabout that it joins
# In front of the mural: the paving up to the wall, the bed at the corner, the hedges and the railing.
FORECOURT = [(-219.8, -153.0), (-222.0, -160.0), (-213.5, -163.4), (-207.5, -165.2), (-203.5, -162.8), (-200.5, -160.6), (-203.6, -157.6), (-207.6, -155.2)]
CORNER_BED = [(-212.6, -162.4), (-209.2, -164.2), (-206.1, -164.2), (-203.9, -162.8), (-205.0, -161.3), (-208.2, -162.2), (-212.0, -160.8)]
HEDGES = [(-216.3, -155.1), (-219.9, -154.4)], [(-222.4, -155.5), (-228.6, -154.4)]
RAILING = [(-203.05, -157.6), (-215.8, -155.2)]

PEBBLES = 'Litter:cbc3b0'          # not the gravel of car parks, because the taxi is slow on a flower bed
GREEN, JUNIPER, WINE, OLIVE = '7f9440', '55683a', '86332f', '8f8c36'
# The middle of each island, the ground between the shrubs, and the beds from the first to the last: an outline around the middle
# (None: all that is left), colour, height and how far apart the shrubs stand.
ISLANDS = [
    ((-194.9, -182.5), 'Litter:7b6a54', [
        ([(-12, -3.4), (-6.4, -2.3), (-2.5, -1.1), (0.6, -1.6), (3.7, -2.5), (12, -3.4), (12, 2.6), (6.9, 1.6), (4.4, 0.3), (1.2, 0), (-1.9, 1.2), (-5, 1.6), (-12, 2.0)], JUNIPER, 0.4, 1.1),
        ([(2.2, -2.2), (5, -8), (9, -12), (14, -6), (12, -2.8), (3.7, -2.4)], WINE, 0.75, 1.3),
        ([(-12, 1.9), (-5, 1.5), (-1.7, 1.1), (-2.8, 4), (-5.6, 7.4), (-9.5, 12), (-14, 6)], WINE, 0.75, 1.3),
        (None, GREEN, 0.85, 1.6)]),
    ((-318.2, -159.8), PEBBLES, [
        ([(-12, -0.5), (-12, -4), (-9, -9), (-4, -11), (-2.4, -6), (-4.9, -1.5)], OLIVE, 0.6, 1.3),
        ([(-2.9, -6.6), (2.6, -5.6), (3.3, -3), (-3.4, -0.75), (-4.9, -1.5)], WINE, 0.7, 1.2),
        ([(-12, 1.0), (-3.4, 0.1), (2.9, -2.75), (12, -1.6), (12, 0.4), (3.5, -0.4), (-1.5, 2.25), (-6.4, 3.8), (-12, 4.4)], JUNIPER, 0.45, 1.1),
        ([(1, 0.1), (3.9, 6.4), (1, 7.2), (-2.9, 3.6)], WINE, 0.7, 1.2),
        ([(12, 0.3), (12, 5), (6, 11), (3.9, 6), (7.25, 0.6)], OLIVE, 0.6, 1.3)]),
    ((-441.6, -229.3), PEBBLES, [
        ([(-9, 0.2), (-5, 1.2), (-2.6, 0.9), (0, -0.4), (3, -1.7), (9, -1.6), (9, 0.8), (3.6, 0.4), (0.6, 1.4), (-2.6, 2.3), (-9, 1.9)], JUNIPER, 0.5, 1.1)]),
]


def islands(q):
    """The islands, with a lamp and feather grass on two of them."""
    scene, rng = q.scene, random.Random('islands')
    lawns = [min(q.land.lawns, key=lambda lawn: lawn.centroid.distance(Point(middle))) for middle, *_ in ISLANDS]
    q.islands = unary_union(lawns)
    scene.repaved.append(q.islands.buffer(-0.3))
    f = Floor(scene, 'dworzec roundabouts', q.islands.buffer(0.06))
    kerbs = scene.model('dworzec kerbs', 'ground', 'near')
    for lawn, ((x, z), soil, beds) in zip(lawns, ISLANDS):
        inside = lawn.buffer(-APRON)
        left = inside
        for ring, colour, high, every in beds:
            shape = left if ring is None else left.intersection(Polygon([(x + dx, z + dz) for dx, dz in ring]).buffer(0))
            left = left.difference(shape).buffer(0)
            f.cushion(shape.buffer(-0.06), colour, SOIL + high, every, claim=False)
        if soil == PEBBLES:
            for px, pz in scattered(left, 1.55, rng, 0.55):
                scene.put('grass', px, pz, rng.uniform(0, 6.28), rng.uniform(0.8, 1.15), rng.choice(('e0d8a0', 'd8cc94', 'c9c08a')), lift=SOIL)
        f.lay(inside, soil, SOIL)
        q.kerb(kerbs, LineString(orient(inside.buffer(0.1), 1).exterior.coords), STONE, SOIL + 0.05)
        f.raised(lawn.buffer(0.06), SETTS, 0.13, 0.2, KERB, 'a9a69d')
    for (x, z), *_ in ISLANDS[:2]:
        scene.put('lamp_twin', x - 0.2, z - 0.2, 0.6, 1.12, lift=SOIL)


class Arm:
    """A road where it joins a roundabout: `line` runs away from it, `gives_way` tells whether its traffic drives towards it."""

    def __init__(self, road, line, gives_way):
        self.half, self.gives_way, self.one_way = road['width'] / 2, gives_way, bool(road.get('oneWay'))
        self.line = line if not gives_way else line.reverse()
        (x0, z0), (x1, z1) = self.line.coords[0], self.line.coords[1]
        self.start, self.way = (x0, z0), unit((x1 - x0, 0.0, z1 - z0))[::2]

    def reach(self, off, centre, radius):
        """Where a line `off` metres beside the road leaves the circle of a radius around the roundabout."""
        (x, z), (ux, uz) = self.start, self.way
        px, pz = x - uz * off - centre.x, z + ux * off - centre.y
        along = px * ux + pz * uz
        t = -along + math.sqrt(max(0.0, along * along - (px * px + pz * pz - radius * radius)))
        return centre.x + px + ux * t, centre.y + pz + uz * t


def lay_forecourt(q):
    """The ground in front of the mural, with feather grass beside the road."""
    f, south = q.floor, q.south
    q.plumes = south.strip(south.locate(-226.0, -160.6)[0], south.locate(-219.6, -163)[0], 3.8, 6.4)
    f.cushion(q.plumes, '8d8f52', 0.28, 1.1)
    f.cushion(Polygon(CORNER_BED), '9d8a42', 0.6, 0.85, tufts=0.95)
    for line in HEDGES:
        f.cushion(LineString(line).buffer(0.5, cap_style='flat'), '46682f', 1.15, 0.7, gentle=0.12)
    f.lay(Polygon(FORECOURT), 'Pavers:bdb9b0', 0.053)


def furnish_roundabouts(q):
    """Signs where traffic gives way, and what stands in front of the mural."""
    put, rng = q.scene.put, random.Random('forecourt')
    for arm, centre, edge in q.entries:
        for side in (-1, 1) if arm.one_way else (-1,):          # on the driver's right, and on the refuge to the left of a one-way road
            x, z = arm.reach(side * (arm.half + 0.75), centre, edge + 2.4)
            if q.land.on_road.distance(Point(x, z)) > 0.4:
                put('sign_rondo', x, z, math.atan2(*arm.way))
    for x, z in scattered(q.plumes, 1.15, rng, 0.3):
        put('plume', x, z, rng.uniform(0, 6.28), rng.uniform(0.75, 1.0), 'e4dcb4')
    for x, z in ((-209.4, -160.4), (-203.6, -159.4)):
        put('planter', x, z, x, 1.25)
    # Yellow and black bars keep cars away from the wall.
    m, (a, b) = q.scene.model('dworzec railings'), RAILING
    count = round(math.dist(a, b) / 2.15)
    for k in range(count):
        ends = [(a[0] + (b[0] - a[0]) * t / count, a[1] + (b[1] - a[1]) * t / count) for t in (k + 0.04, k + 0.96)]
        (x0, y0, z0), (x1, y1, z1) = ((x, q.land.height(x, z), z) for x, z in ends)
        for x, y, z in ((x0, y0, z0), (x1, y1, z1)):
            for low, high, colour in ((0, 0.4, 'dcae2c'), (0.4, 0.7, '26282b'), (0.7, 1.05, 'dcae2c')):
                m.paint('Plain', colour)
                m.tube((x, y + low, z), (x, y + high, z), 0.03, 4)
        for up in (0.55, 1.05):
            for j in range(5):
                m.paint('Plain', '26282b' if j % 2 else 'dcae2c')
                m.tube(*((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + up, z0 + (z1 - z0) * t) for t in (j / 5, (j + 1) / 5)), 0.028, 4)
    q.scene.fences.boxes.append((*a, *b, 1.05))


def roundabout_roads(q):
    """What is painted and paved where roads join the roundabouts."""
    f, scene, q.entries = q.floor, q.scene, []
    kerbs = scene.model('dworzec kerbs', 'ground', 'near')
    main = LineString([*q.north.line.coords, *q.south.line.coords])          # between these two lies the planted median
    for island in shapely.get_parts(q.islands):
        centre = island.centroid
        rings = [(r, line) for r, line in q.land.roads if 'ring' in r and line.distance(centre) < 25]
        nodes = unary_union([Point(p) for _, line in rings for p in line.coords])
        edge = max(r['width'] for r, _ in rings) / 2 + sum(line.centroid.distance(centre) for _, line in rings) / len(rings)
        arms = [Arm(r, line, end == -1) for r, line in q.roads if 'ring' not in r for end in (0, -1) if Point(line.coords[end]).distance(nodes) < MEET]
        for arm in arms:
            a, b = (arm.reach(side * (arm.half - 0.4), centre, edge + 0.2) for side in (-1, 1))
            if arm.gives_way:
                f.teeth(a, b, arm.way, 1.5, wide=0.9, long=1.2)
                q.entries.append((arm, centre, edge))
            else:
                f.line([a, arm.reach(0, centre, edge + 0.2), b], 0.26, dash=(0.7, 0.7))
        for arm in arms:
            for other in arms:
                turn = arm.way[0] * other.way[1] - arm.way[1] * other.way[0]
                along = arm.way[0] * other.way[0] + arm.way[1] * other.way[1]
                if not arm.gives_way or other.gives_way or along < 0.5 or abs(turn) > 0.5 or arm.line.distance(main) < 0.1 and other.line.distance(main) < 0.1:
                    continue
                gap = Polygon([*arm.line.coords, *reversed(other.line.coords)]).buffer(0)
                gap = gap.difference(unary_union([arm.line.buffer(arm.half + 0.05), other.line.buffer(other.half + 0.05), centre.buffer(edge + 0.3)]))
                wedge = max(shapely.get_parts(gap), key=lambda g: g.area, default=Polygon())
                if wedge.area < 1.5:
                    continue
                f.lay_over(wedge, SETTS)
                q.kerb(kerbs, LineString(orient(wedge, 1).exterior.coords), STONE, 0.13)
