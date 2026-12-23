"""Tools for places: addresses modelled whole, from the ridge tiles to the fence posts.

A landmark (landmarks.py) is one building. A place is everything on its plot: its own mesh for what
exists only there, kit assets for the rest, fences, paving, plants and collision boxes. Nothing that
the generator grows or builds on its own comes inside `area`. The sizes were read off Street View
pictures whose cameras were fitted to known corners, and off the state's aerial photo.
"""
import math
import random

import shapely
from shapely.geometry import LineString, Polygon, box

from ground import point_height
from kit import REVEAL, frame, reveal
from meshkit import Model, cross, minus, mix, towards, unit
from shells import Wall

PLACES = {}
DOWN = 1.2                # walls reach this far into the ground


def place(cls):
    PLACES[cls.name] = cls
    return cls


def all_places(ground):
    return [cls(ground) for cls in PLACES.values()]


def replaced(building):
    """Whether a building of the map data belongs to one of the places."""
    return any(building.id.startswith(i) for cls in PLACES.values() for i in cls.ids)


class Place:
    """The mesh `m` is drawn in the place's own axes: u to the right, y up, v towards the viewer.

    Whatever stands on the plot is given in map coordinates, as it was measured."""

    name = ''
    ids = ()                  # beginnings of the ids of the buildings it replaces
    centre, angle = (0.0, 0.0), 0.0
    area = Polygon()
    bare_edges = False        # True where the place lists every fence around it, its neighbours' too

    def __init__(self, ground):
        self.ground = ground
        self.floor = self.level(*self.centre)
        self.cos, self.sin = math.cos(self.angle), math.sin(self.angle)
        self.m = Model('lm_' + self.name)
        self.parts = [('lm_' + self.name, self.centre[0], self.floor, self.centre[1], -self.angle, 0.0, 1, 1, 1, 'ffffff')]
        self.fences = []          # (style, tint, [points], height)
        self.paving = []          # (area, (surface, colour), lift, angle, decal)
        self.lawns = []           # (area, colour) of open ground
        self.boxes = []           # collision boxes, as in build_town.py
        self.wires = []
        self.hooks = []           # (x, height, z) of brackets that the nearest pole sends a wire to
        self.cars = []            # (x, z, yaw, model, colour), parked for good
        self.build()

    def level(self, x, z):
        return point_height(self.ground, x, z)

    def world(self, u, v):
        return self.centre[0] + u * self.cos - v * self.sin, self.centre[1] + u * self.sin + v * self.cos

    def local(self, x, z):
        dx, dz = x - self.centre[0], z - self.centre[1]
        return dx * self.cos + dz * self.sin, -dx * self.sin + dz * self.cos

    # -- what stands on the plot -------------------------------------------------------------------

    def put(self, asset, u, y, v, yaw=0.0, scale=(1, 1, 1), tint='ffffff', pitch=0.0):
        """A kit asset fixed to the building, in its axes."""
        x, z = self.world(u, v)
        self.parts.append((asset, x, y + self.floor, z, yaw - self.angle, pitch, *scale, tint))

    def stand(self, asset, x, z, yaw=0.0, scale=1.0, tint='ffffff', lift=0.0):
        """A kit asset on the ground."""
        scale = scale if isinstance(scale, tuple) else (scale,) * 3
        self.parts.append((asset, x, self.level(x, z) + lift, z, yaw, 0.0, *scale, tint))

    def solid(self, u0, v0, u1, v1, top, bottom=-DOWN):
        x, z = self.world((u0 + u1) / 2, (v0 + v1) / 2)
        self.boxes.append((x, self.floor + (top + bottom) / 2, z, abs(u1 - u0) / 2, (top - bottom) / 2, abs(v1 - v0) / 2, -self.angle))

    def block(self, x, z, across, along, height, yaw=0.0):
        """A collision box around something on the ground."""
        self.boxes.append((x, self.level(x, z) + height / 2 - 0.2, z, across / 2, height / 2 + 0.2, along / 2, yaw))

    def fence(self, style, tint, points, height):
        self.fences.append((style, tint, points, height))

    def pave(self, area, look, lift, angle=0.0, decal=False):
        self.paving.append((area if hasattr(area, 'geom_type') else Polygon(area), look, lift, angle, decal))

    def pen(self, x, z, yaw=0.0, y=0.0):
        """Moves the pen to a point of the map, `y` above the ground there."""
        u, v = self.local(x, z)
        self.m.place(u, y + self.level(x, z) - self.floor, v, yaw + self.angle)

    def patch(self, points):
        """A patch of ground given in the place's own axes."""
        return Polygon([self.world(u, v) for u, v in points])

    def between(self, left, right, y=0.0):
        """Moves the pen to the middle of the line between two map points, +x running to the right one."""
        (x0, z0), (x1, z1) = left, right
        u, v = self.local((x0 + x1) / 2, (z0 + z1) / 2)
        self.m.place(u, y + self.level((x0 + x1) / 2, (z0 + z1) / 2) - self.floor, v, math.atan2(z0 - z1, x1 - x0) + self.angle)
        return math.dist(left, right)

    def hang_wire(self, a, b, sag=0.4):
        """A wire between two points (x, y above the ground, z)."""
        (x0, y0, z0), (x1, y1, z1) = ((x, self.level(x, z) + y, z) for x, y, z in (a, b))
        self.wires.append([(round(x0 + (x1 - x0) * t, 2), round(y0 + (y1 - y0) * t - sag * 4 * t * (1 - t), 2), round(z0 + (z1 - z0) * t, 2))
                           for t in (0, 0.17, 0.33, 0.5, 0.67, 0.83, 1)])


# -- roofs, walls, windows -------------------------------------------------------------------------


class Slope:
    """A roof plane with its own measure: s along the eaves, t up the slope, both in metres."""

    COURSE, STEP = 0.35, 0.022       # height of a row of tiles and of the edge it ends in

    def __init__(self, left, right, higher):
        """Seen from outside: two points of the eaves and any point further up."""
        self.o = left
        self.along = unit(minus(right, left))
        self.n = unit(cross(self.along, minus(higher, left)))
        self.up = cross(self.n, self.along)

    def at(self, s, t, out=0.0):
        return tuple(self.o[i] + self.along[i] * s + self.up[i] * t + self.n[i] * out for i in range(3))

    def flat(self, p):
        d = minus(p, self.o)
        return sum(a * b for a, b in zip(d, self.along)), sum(a * b for a, b in zip(d, self.up))

    def tiles(self, m, shape, colour, surface='RoofSheet'):
        """Pressed metal tiles: each course leans a little and ends in a small step."""
        s0, t0, s1, t1 = shape.bounds
        n = unit(tuple(self.n[i] + self.up[i] * self.STEP / self.COURSE for i in range(3)))
        start = math.floor(s0 / 2.1) * 2.1
        shade = mix(colour, '1c0f0e', 0.22)
        for k in range(math.floor(t0 / self.COURSE + 1e-6), math.ceil(t1 / self.COURSE - 1e-6)):
            low, high = k * self.COURSE, (k + 1) * self.COURSE
            foot = 1 - (k % 6) / 6          # six courses to a repeat of the picture, whose last row ends at 1
            corner = lambda s, t: (self.at(s, t, self.STEP * (high - t) / self.COURSE), ((s - start) / 2.1, foot - (t - low) / 2.1))
            strip = shape.intersection(box(s0 - 1, low, s1 + 1, high))
            m.paint(surface, colour)
            for part in shapely.get_parts(shapely.constrained_delaunay_triangles(strip)):
                corners = list(shapely.geometry.polygon.orient(part, 1.0).exterior.coords)[:3]
                points, uv = zip(*(corner(s, t) for s, t in corners))
                m.face(list(points), list(uv), [n] * 3)
            m.paint('Plain', shade)
            edge = strip.intersection(LineString([(s0 - 1, low + 1e-4), (s1 + 1, low + 1e-4)]))
            for part in shapely.get_parts(edge):
                if part.geom_type == 'LineString' and part.length > 0.02:
                    a, b = part.coords[0][0], part.coords[-1][0]
                    m.quad(self.at(a, low, -0.01), self.at(b, low, -0.01), self.at(b, low, self.STEP), self.at(a, low, self.STEP))

    def frame(self, m, s0, t0, s1, t1, out, wide=0.0):
        """The sides and the top rim of something flat that lies on the roof."""
        a, b, c, d = ((s0, t0), (s1, t0), (s1, t1), (s0, t1))
        for (p, q), (r, s) in ((a, b), (b, c), (c, d), (d, a)):
            m.quad(self.at(p, q, 0), self.at(r, s, 0), self.at(r, s, out), self.at(p, q, out))
        if wide:
            for x0, y0, x1, y1 in ((s0, t0, s1, t0 + wide), (s0, t1 - wide, s1, t1), (s0, t0, s0 + wide, t1), (s1 - wide, t0, s1, t1)):
                m.quad(self.at(x0, y0, out), self.at(x1, y0, out), self.at(x1, y1, out), self.at(x0, y1, out))


def roof(m, points, colour, under=None, surface='RoofSheet'):
    """A tiled roof face; `points` go round it, the first two along the eaves, left to right."""
    slope = Slope(points[0], points[1], next(p for p in points[2:] if abs(p[1] - points[0][1]) > 0.05))
    shape = Polygon([slope.flat(p) for p in points]).buffer(0)
    slope.tiles(m, shape, colour, surface)
    if under:
        m.paint('Boards', under)
        m.flat(shape, lambda s, t: slope.at(s, t, -0.1), -1)
    return slope


def verge(m, p, q, outward, colour, tall=0.2, lift=0.045):
    """A barge board from the eaves end `p` to the ridge end `q` of a gable, with the tile edge on top."""
    m.paint('Boards', colour)
    low, high = lambda a: (a[0], a[1] - tall, a[2]), lambda a: (a[0], a[1] + lift, a[2])
    towards(m, [low(p), low(q), high(q), high(p)], outward)
    back = lambda a: tuple(a[i] - outward[i] * 0.05 for i in range(3))
    towards(m, [high(p), high(q), back(high(q)), back(high(p))], (0, 1, 0))
    towards(m, [low(p), low(q), back(low(q)), back(low(p))], (0, -1, 0))


def face_of(u0, v0, u1, v1, side):
    """The wall of an upright rectangle that looks north, east, south or west (v runs south)."""
    return Wall(*{'s': (u1, v1, u0, v1), 'n': (u0, v0, u1, v0), 'e': (u1, v0, u1, v1), 'w': (u0, v1, u0, v0)}[side])


def window(m, wall, s, y, w, h, bars=(), rungs=(), colour='f4f4f1', glass='38444c', thick=0.07, muntins=None, curtain=None, sill='d9d8d3'):
    """A window of any size: hole, frame, glazing bars (columns, rows, colour), curtain and sill.

    `curtain` lists strips as fractions of the opening: (x0, y0, x1, y1, colour)."""
    wall.open(s, y, w, h, glass)
    m.place(*wall.at(s, y), wall.yaw)
    reveal(m, w, h)
    frame(m, w, h, 0, bars, rungs, thick, False, colour)
    for x0, y0, x1, y1, cloth in curtain or ():
        folds = max(1, round((x1 - x0) * w / 0.11))
        for k in range(folds):
            a, b = (-w / 2 + w * (x0 + (x1 - x0) * (k + d) / folds) for d in (0, 1))
            m.paint('Plain', cloth if k % 2 else mix(cloth, '6f7a80', 0.22))
            m.quad((a, y0 * h, -REVEAL + 0.008), (b, y0 * h, -REVEAL + 0.008), (b, y1 * h, -REVEAL + 0.008), (a, y1 * h, -REVEAL + 0.008))
    if muntins:
        columns, rows, gilt = muntins
        m.paint('Plain', gilt)
        for k in range(1, columns):
            x = -w / 2 + w * k / columns
            m.box(x - 0.011, thick, -REVEAL + 0.012, x + 0.011, h - thick, -REVEAL + 0.03, 'bud')
        for k in range(1, rows):
            m.box(-w / 2 + thick, h * k / rows - 0.011, -REVEAL + 0.012, w / 2 - thick, h * k / rows + 0.011, -REVEAL + 0.028, 'blr')
    if sill:
        m.paint('Plain', sill)
        m.box(-w / 2 - 0.06, -0.05, -0.02, w / 2 + 0.06, 0.0, 0.07, 'b')
    m.place()


def disc(m, wall, s, y, r, colour, out=0.012, sides=12, r2=None, turn=0.0):
    """A round (or oval) spot of paint on a wall."""
    m.paint('Plain', colour)
    c, k = math.cos(turn), math.sin(turn)
    ring = [(math.cos(i / sides * 2 * math.pi) * r, math.sin(i / sides * 2 * math.pi) * (r2 or r)) for i in range(sides)]
    m.face([wall.at(s + a * c - b * k, y + a * k + b * c, out) for a, b in ring])


def strip(m, wall, points, wide, colour, out=0.012):
    """A thin line painted on a wall through (s, y) points."""
    m.paint('Plain', colour)
    m.flat(LineString(points).buffer(wide / 2, cap_style='round', quad_segs=2), lambda s, y: wall.at(s, y, out), 1)


def drops(m, points, seed, length=(0.12, 0.34), gap=0.11, colour='e8eef2'):
    """A chain of icicle lights hung along a line: threads of different length."""
    r = random.Random(seed)
    m.paint('Plain', colour)
    for p, q in zip(points, points[1:]):
        d = minus(q, p)
        n = max(1, int(math.dist(p, q) / gap))
        side = unit((d[0], 0.0, d[2])) if abs(d[0]) + abs(d[2]) > 1e-6 else (1.0, 0.0, 0.0)
        for k in range(n):
            x, y, z = (p[i] + d[i] * (k + 0.5) / n for i in range(3))
            drop, w = r.uniform(*length), 0.007
            m.quad((x - side[0] * w, y - drop, z - side[2] * w), (x + side[0] * w, y - drop, z + side[2] * w),
                   (x + side[0] * w, y, z + side[2] * w), (x - side[0] * w, y, z - side[2] * w))


def twigs(m, line, y0, y1, thick, colours, seed, density=5):
    """Climbers on a fence or a post: sprays of small leaves at every angle, along a line of (u, v)."""
    r = random.Random(seed)
    for (u0, v0), (u1, v1) in zip(line, line[1:]):
        length = math.dist((u0, v0), (u1, v1))
        d = ((u1 - u0) / length, (v1 - v0) / length)
        for _ in range(max(2, int(length * density))):
            t, side, out = r.random() * length, r.choice([-1, 1]), r.uniform(0.02, thick)
            size = r.uniform(0.2, 0.36)
            c = (u0 + d[0] * t - d[1] * side * out, r.uniform(y0 + size * 0.7, y1 - size * 0.6), v0 + d[1] * t + d[0] * side * out)
            swing, roll = r.uniform(-0.6, 0.6), r.uniform(0, 6.28)
            flat = (d[0] * math.cos(swing) - d[1] * math.sin(swing), 0.0, d[1] * math.cos(swing) + d[0] * math.sin(swing))
            right = (flat[0] * math.cos(roll) * size, math.sin(roll) * size, flat[2] * math.cos(roll) * size)
            up = (-flat[0] * math.sin(roll) * size, math.cos(roll) * size, -flat[2] * math.sin(roll) * size)
            m.paint(r.choice(['FruitLeaves', 'BirchLeaves', 'BirchLeaves']), r.choice(colours))
            m.card(c, right, up, unit((-d[1] * side, 0.7, d[0] * side)))


def smooth(points, radius=0.45):
    """Rounds the corners of a patch of ground."""
    return Polygon(points).buffer(-radius).buffer(2 * radius).buffer(-radius)


def blob(x, z, across, along, seed, turn=0.0, rough=0.22):
    """An irregular patch of ground."""
    r = random.Random(seed)
    waves = [(k, r.uniform(0, 6.28), r.uniform(0.3, 1.0) / k) for k in (2, 3, 5, 7)]
    points = []
    for i in range(30):
        a = i / 30 * 2 * math.pi
        q = 1 + rough * sum(w * math.sin(k * a + p) for k, p, w in waves)
        u, v = math.cos(a) * across * q, math.sin(a) * along * q
        points.append((x + u * math.cos(turn) - v * math.sin(turn), z + u * math.sin(turn) + v * math.cos(turn)))
    return Polygon(points).buffer(0)
