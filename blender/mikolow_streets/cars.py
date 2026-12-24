"""Parked cars for the modelled streets.

The body of a car is lofted from columns that run round one half of it: from the middle of the nose past both wheel arches to the
middle of the tail. The other half is its mirror image. Lights, grilles and the gaps around doors are pieces of that skin, lifted by
a few millimetres, so they follow its curves. All cars look along +z, and the colour of the placed copy is their paint.
"""
import math
from collections import defaultdict

import shapely
from shapely.geometry import Polygon

from kit import kit
from mesh import cross, minus, unit

PAINT = ('Plain', 'ffffff', True)
GLASS = ('Plain', '3a4852')
BLACK = ('Plain', '16181a')
CREASE = math.cos(math.radians(47))          # sharper edges stay sharp, all others are shaded round


def between(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def along(points, x):
    """The value at `x` of a line through (x, value) points that are sorted by x."""
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return points[-1][1]


class Skin:
    """Faces of a car that touch each other, kept until all are known, because their shading depends on their neighbours."""

    def __init__(self):
        self.faces = []          # (points, look, shades)

    def face(self, points, look, shades=None):
        """A face on the left side of the car (x > 0), anticlockwise from outside, and its mirror image."""
        kept = [k for k, p in enumerate(points) if math.dist(p, points[k - 1]) > 1e-4]
        points, shades = [points[k] for k in kept], [shades[k] for k in kept] if shades else None
        if len(points) > 2:
            self.faces.append((points, look, shades))
            self.faces.append(([(-x, y, z) for x, y, z in points][::-1], look, shades[::-1] if shades else None))

    def draw(self, m):
        around, normals = defaultdict(list), []
        for points, _, _ in self.faces:
            n = [0.0, 0.0, 0.0]
            for i in range(1, len(points) - 1):
                n = [a + b for a, b in zip(n, cross(minus(points[i], points[0]), minus(points[i + 1], points[0])))]
            normals.append((n, unit(n)))
            for p in points:
                around[tuple(round(v, 3) + 0.0 for v in p)].append(normals[-1])
        for (points, look, shades), (_, own) in zip(self.faces, normals):
            smooth = [unit([sum(n[i] for n, u in around[tuple(round(v, 3) + 0.0 for v in p)] if sum(a * b for a, b in zip(u, own)) > CREASE) for i in range(3)])
                      for p in points]
            m.paint(*look)
            m.face(points, [(0.5, 0.5)] * len(points), shades, smooth)


class Car:
    """Lengths are in metres, z from the middle of the car to its nose, y up from the road, x to its left."""

    nose = ((0, 0), (0.5, 0.025), (0.8, 0.09), (0.94, 0.19))          # columns round the front corner: share of the half width, metres behind the nose
    tail = ((0, 0), (0.6, 0.02), (0.88, 0.07), (0.975, 0.17))
    inset = ((0.05, 0.0, 0.03, 0.13), (0.045, 0.0, 0.015, 0.085), (0.07, 0.0, 0.015, 0.07))      # of each level at the nose, the side and the tail
    crown = 0.05          # how much higher the bonnet and the roof are in the middle
    step = 45             # degrees between two columns of a wheel arch

    def __init__(self, length, wide, wheel, axles, sills, crease, deck, glass, roof, lean=0.15):
        self.length, self.wide, self.wheel, self.axles = length, wide, wheel, axles
        self.sills = sills          # lower edge of the body at the nose, the side and the tail
        self.crease = crease        # height of the widest line, at the nose, the side and the tail
        self.deck = deck            # (z, height) of the upper edge of the body, from the tail to the nose
        self.glass = glass          # z of the foot and the top of the windscreen, the top and the foot of the rear window
        self.roof = roof            # height of its edge above the windscreen, in the middle and at the back
        self.lean = lean            # how much narrower the roof is than the foot of the windows, on each side
        self.arch = wheel + 0.05
        self.loft()

    # -- the skin -----------------------------------------------------------------------------------

    def loft(self):
        h, w = self.length / 2, self.wide / 2
        plan = [(w * x, h - d, None) for x, d in self.nose]
        for axle in self.axles:
            plan += [(w, axle + self.arch * math.cos(math.radians(t)), math.radians(t)) for t in range(0, 181, self.step)]
        plan += [(w * x, d - h, None) for x, d in reversed(self.tail)]
        self.grid, self.arc = [], [0.0]
        for k, (x, z, turn) in enumerate(plan):
            (ax, az, _), (bx, bz, _) = plan[max(0, k - 1)], plan[min(len(plan) - 1, k + 1)]
            n = unit((az - bz, 0.0, bx - ax)) if turn is None else (1.0, 0.0, 0.0)
            if k:
                self.arc.append(self.arc[-1] + math.dist((x, z), plan[k - 1][:2]))
            self.grid.append([(x - n[0] * i, y, z - n[2] * i) for y, i in self.profile(z, n[2], turn)])
        self.plan = [(x, z) for x, z, _ in plan]
        self.out = [[self.outward(k, j) for j in range(len(p))] for k, p in enumerate(self.grid)]

    def outward(self, k, j):
        """Which way the skin looks at a point of the grid."""
        g = self.grid
        n = unit(cross(minus(g[min(k + 1, len(g) - 1)][j], g[max(k - 1, 0)][j]), minus(g[k][min(j + 1, len(g[k]) - 1)], g[k][max(j - 1, 0)])))
        return unit((0.0, n[1], n[2])) if k in (0, len(g) - 1) else n

    def mixed(self, values, front):
        """The value for a column: at the side, or that much towards the nose or the tail."""
        return values[1] + (values[0 if front > 0 else 2] - values[1]) * abs(front)

    def profile(self, z, front, turn):
        """Height and inset of the levels of a column: the lower edge, the widest line, the shoulder and the upper edge."""
        low, wide, top = self.mixed(self.sills, front), self.mixed(self.crease, front), along(self.deck, z)
        shoulder = top - 0.1
        insets = [self.mixed([row[j] for row in self.inset], front) for j in range(4)]
        if turn is not None and 0.1 < turn < 3.0:
            low = self.wheel + math.sin(turn) * self.arch
            wide = max(wide, low + (shoulder - low) * 0.4)
            insets[0] = 0.0
        return list(zip((low, wide, shoulder, top), insets))

    def edge(self, z, sink=0.0):
        """The upper edge of the body beside z."""
        tops = sorted((p[3][2], p[3]) for p in self.grid)
        for (z0, a), (z1, b) in zip(tops, tops[1:]):
            if z0 <= z <= z1 and z1 > z0:
                x, y, _ = between(a, b, (z - z0) / (z1 - z0))
                return x - sink / 2, y - sink, z
        raise ValueError(f'the car ends before {z}')

    def shell(self, skin):
        """The painted body with its bonnet and its boot."""
        shades = [0.62, 0.93, 1.0, 1.03]
        for a, b in zip(self.grid, self.grid[1:]):
            for j in range(len(a) - 1):
                skin.face([a[j], b[j], b[j + 1], a[j + 1]], PAINT, [shades[j], shades[j], shades[j + 1], shades[j + 1]])
        foot, _, _, back = self.glass
        tops = [p[-1] for p in self.grid]
        bonnet = [p for p in tops if p[2] > foot - 0.23] + [self.edge(foot - 0.24)]
        boot = [p for p in tops[::-1] if p[2] < back + 0.29] + [self.edge(back + 0.3)]
        for line, turn in ((bonnet, 1), (boot, -1)):
            for (ax, ay, az), (bx, by, bz) in zip(line, line[1:]):
                skin.face([(ax, ay, az), (bx, by, bz), (0.0, by + self.crown * min(1, bx * 1.4), bz), (0.0, ay + self.crown * min(1, ax * 1.4), az)][::turn], PAINT)

    def cabin(self, skin, closed=False):
        """Windows, pillars and the roof. A `closed` one is a van without side windows behind the driver."""
        foot, top, end, back = self.glass
        front, middle, rear = self.roof
        half = self.edge(foot)[0] - self.lean
        door = foot - (foot - back) * 0.44 if not closed else foot - 1.15

        def below(z, x=1.0, ahead=0.0):
            bx, by, bz = self.edge(z, 0.03)
            return bx * x, by, bz + ahead

        # (foot, upper edge of the window, edge of the roof, look of the strip up to the next column)
        rows = [((0.0, below(foot)[1], foot + 0.15), (0.0, front - 0.05, top + 0.07), GLASS), (below(foot, 0.6, 0.11), (half * 0.6, front - 0.05, top + 0.05), GLASS),
                (below(foot, 0.95), (half * 0.93, front - 0.055, top), PAINT), (below(foot - 0.13), (half, front - 0.06, top - 0.09), GLASS),
                (below(door + 0.04), (half + 0.015, middle - 0.06, door + 0.03), BLACK), (below(door - 0.04), (half + 0.015, middle - 0.06, door - 0.03), PAINT if closed else GLASS),
                (below(max(back + 0.4, end + 0.12)), (half - 0.005, rear - 0.06, end + 0.24), PAINT), (below(back + 0.05, 0.96), (half * 0.95, rear - 0.055, end + 0.04), PAINT),
                (below(back, 0.86), (half * 0.84, rear - 0.05, end), PAINT if closed else GLASS), ((0.0, below(back)[1], back - 0.04), (0.0, rear - 0.05, end - 0.03), None)]
        lids = []
        for x, y, z in (r[1] for r in rows):          # the rounded edge between the windows and the roof
            lids.append((max(0.0, x - 0.05), y + 0.055, z + (-0.05 if z > door + 0.2 and x < half - 0.02 else 0.05 if x < half - 0.02 else 0.0)))
        for k in range(len(rows) - 1):
            (a, c, look), (b, d, _) = rows[k], rows[k + 1]
            skin.face([a, b, d, c], look, [0.5, 0.5, 1.2, 1.2] if look == GLASS else [1.0] * 4)
            skin.face([c, d, lids[k + 1], lids[k]], PAINT)
            p, q = lids[k], lids[k + 1]
            skin.face([p, q, (0.0, q[1] + self.crown * min(1, q[0] * 3), q[2]), (0.0, p[1] + self.crown * min(1, p[0] * 3), p[2])], PAINT)
        self.windows = rows

    # -- pieces of the skin -------------------------------------------------------------------------

    def round(self, x):
        """How far the point beside `x` is from the middle of the nose, along the outline."""
        return along([(p[0], a) for p, a in zip(self.plan, self.arc)][:len(self.nose) + 1], x)

    def side(self, z):
        """The same for a point on the side."""
        return along([(-p[1], a) for p, a in zip(self.plan, self.arc)], -z)

    def behind(self, x):
        """The same for a point on the tail."""
        n = len(self.tail) + 1
        return self.arc[-1] - along([(p[0], self.arc[-1] - a) for p, a in zip(self.plan[::-1][:n], self.arc[::-1][:n])], x)

    def patch(self, m, look, shape, lift=0.007, shade=1.0):
        """Lays a piece on both sides of the body. `shape` is a polygon of (way along the outline, height)."""
        shape = Polygon(shape) if isinstance(shape, (list, tuple)) else shape
        skin = Skin()
        for k, (a, b) in enumerate(zip(self.grid, self.grid[1:])):
            s0, s1 = self.arc[k], self.arc[k + 1]
            for j in range(len(a) - 1):
                if a[j + 1][1] - a[j][1] < 1e-3 or b[j + 1][1] - b[j][1] < 1e-3:
                    continue
                cell = Polygon([(s0, a[j][1]), (s1, b[j][1]), (s1, b[j + 1][1]), (s0, a[j + 1][1])])
                for part in shapely.get_parts(cell.intersection(shape)):
                    if part.geom_type != 'Polygon' or part.area < 2e-5:
                        continue
                    points = []
                    for s, y in list(shapely.geometry.polygon.orient(part).exterior.coords)[:-1]:
                        t = (s - s0) / (s1 - s0)
                        low, high = between(a[j], b[j], t), between(a[j + 1], b[j + 1], t)
                        up = (y - low[1]) / (high[1] - low[1])
                        n = between(between(self.out[k][j], self.out[k + 1][j], t), between(self.out[k][j + 1], self.out[k + 1][j + 1], t), up)
                        points.append(tuple(v + q * lift for v, q in zip(between(low, high, up), n)))
                    skin.face(points, look, [shade] * len(points))
        skin.draw(m)

    def wheels(self, m, hub=0.025):
        """Four wheels in dark arches."""
        w, r = self.wide / 2, self.wheel
        for axle in self.axles:
            rim = [p[0] for p, (x, z) in zip(self.grid, self.plan) if x == w and abs(z - axle) < self.arch + 1e-6]          # the edge of the arch
            for s in (-1, 1):
                def at(x, radius, angle, s=s, axle=axle):
                    return s * x, r + math.sin(angle) * radius, axle + math.cos(angle) * radius
                m.paint(*BLACK)
                m.towards([(s * (w - 0.24), y, z) for _, y, z in rim], (s, 0, 0))
                m.paint('Wheel')
                ring = [math.radians(t) for t in range(15, 360, 30)]
                m.towards([at(w - hub, r, a) for a in ring], (s, 0, 0), [(0.5 + math.cos(a) * 0.5, 0.5 - math.sin(a) * 0.5) for a in ring])
                with m.seen('near'):
                    m.paint('Plain', '1d1e20')
                    for a, b in ((math.radians(t), math.radians(t + 60)) for t in (150, 210, 270, 330)):          # the tread, as far as it shows
                        m.towards([at(w - hub, r, a), at(w - hub, r, b), at(w - 0.21, r, b), at(w - 0.21, r, a)], (0, math.sin((a + b) / 2), math.cos((a + b) / 2)))
                    m.paint('Plain', '0c0d0e')
                    for (_, y0, z0), (_, y1, z1) in zip(rim, rim[1:]):          # the lining of the arch
                        m.towards([(s * x, y, z) for x, y, z in ((w - 0.002, y0, z0), (w - 0.002, y1, z1), (w - 0.24, y1, z1), (w - 0.24, y0, z0))], (0, r - (y0 + y1) / 2, axle - (z0 + z1) / 2))

    def underside(self, m):
        """Darkness under the car, and a floor, without which its shadow would have a hole."""
        w, h, y = self.wide / 2, self.length / 2, self.sills[1] + 0.05
        m.paint('Plain', '101112')
        m.box(-w + 0.34, 0.02, -h + 0.62, w - 0.34, y, h - 0.62, 'du')
        m.towards([(x * (w - 0.04), y, z * (h - 0.1)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (0, -1, 0))

    def far(self, m):
        """Two boxes that stand in for the car far away."""
        w, h, waist = self.wide / 2, self.length / 2, along(self.deck, 0)
        foot, top, end, back = self.glass
        with m.seen('far'):
            m.paint(*PAINT)
            m.box(-w, 0.2, -h, w, waist, h, 'd')
            m.paint(*GLASS)
            m.box(-w + 0.12, waist, (end + back) / 2, w - 0.12, self.roof[1] + self.crown, (foot + top) / 2, 'd')

    # -- fittings -----------------------------------------------------------------------------------

    def fittings(self, m, light, grille, rear, handles=True, cladding=0.0, rails=False, closed=False):
        """What is only seen close up. `light`, `grille` and `rear` are heights: from, to."""
        h, w, z_door = self.length / 2, self.wide / 2, self.windows[4][0][2] - 0.04
        nose, side, tail = self.sills
        lens = self.side(h - 0.46)
        for grow, look, lift in ((0.018, ('Plain', '24282c'), 0.006), (0.0, ('Plain', 'e2e8ec'), 0.011)):          # headlights
            shape = Polygon([(self.round(w * 0.56), light[0]), (self.round(w * 0.9), light[0] + 0.01), (lens, light[1] - 0.03), (lens, light[1]), (self.round(w * 0.56), light[1] - 0.03)])
            self.patch(m, look, shape.buffer(grow, join_style='mitre'), lift)
        self.patch(m, BLACK, [(0, grille[0]), (self.round(w * 0.5), grille[0]), (self.round(w * 0.55), grille[1]), (0, grille[1])])
        self.patch(m, BLACK, [(0, nose + 0.05), (self.round(w * 0.72), nose + 0.05), (self.round(w * 0.62), nose + 0.2), (0, nose + 0.2)])
        plate = ('Plain', 'e6e7e2')
        self.patch(m, plate, [(0, nose + 0.2), (0.26, nose + 0.2), (0.26, nose + 0.31), (0, nose + 0.31)], 0.016)
        # The tail: red lights round the corner, a dark lower edge and the plate.
        inner, middle, corner, high = self.behind(w * 0.55), self.behind(w * 0.8), self.side(-h + 0.3), rear[1] - rear[0]
        self.patch(m, ('Plain', '7c1519'), [(corner, rear[0] + high * 0.55), (middle, rear[0]), (inner, rear[0] + high * 0.45), (inner, rear[1] - 0.02), (corner, rear[1])])
        self.patch(m, ('Plain', 'c8302c'), [(self.side(-h + 0.2), rear[0] + high * 0.62), (inner - 0.03, rear[0] + high * 0.62), (inner - 0.03, rear[1] - 0.045), (self.side(-h + 0.2), rear[1] - 0.03)], 0.012)
        self.patch(m, ('Plain', 'd8d2cc'), [(self.behind(w * 0.84), rear[0] + high * 0.26), (self.behind(w * 0.7), rear[0] + high * 0.3), (self.behind(w * 0.7), rear[0] + high * 0.52), (self.behind(w * 0.84), rear[0] + high * 0.52)], 0.012)
        end = self.arc[-1]
        self.patch(m, BLACK, [(self.side(-h + 0.12), tail), (end, tail), (end, tail + 0.14), (self.side(-h + 0.12), tail + 0.12)])
        self.patch(m, plate, [(end - 0.26, rear[0] - 0.13), (end, rear[0] - 0.13), (end, rear[0] - 0.02), (end - 0.26, rear[0] - 0.02)], 0.014)
        # Doors.
        gap, foot = ('Plain', '1b1c1e'), self.glass[0]
        top = along(self.deck, z_door) + 0.02
        ends = [foot - 0.18, z_door] + ([] if closed else [max(self.axles[1] + 0.12, self.glass[3] + 0.42)])
        for z in ends:
            low = side + 0.07 if z > self.axles[1] + self.arch else self.wheel + self.arch + 0.03
            self.patch(m, gap, [(self.side(z + 0.007), low), (self.side(z - 0.007), low), (self.side(z - 0.007), top), (self.side(z + 0.007), top)], 0.004)
        a, b = self.side(self.axles[0] - self.arch - 0.02), self.side(self.axles[1] + self.arch + 0.02)
        self.patch(m, BLACK, [(a, side), (b, side), (b, side + 0.05 + cladding), (a, side + 0.05 + cladding)])
        if cladding:          # black edges around the arches
            for axle in self.axles:
                middle = self.side(axle)
                ring = shapely.geometry.Point(middle, self.wheel).buffer(self.arch + 0.06, quad_segs=4)
                self.patch(m, BLACK, ring.intersection(Polygon([(middle - 1, side), (middle + 1, side), (middle + 1, 2), (middle - 1, 2)])))
        high = along(self.deck, z_door) - 0.13
        for z in ends[1:]:          # handles
            self.patch(m, ('Plain', '3a3d40') if handles else PAINT, [(self.side(z + 0.24), high), (self.side(z + 0.07), high), (self.side(z + 0.07), high + 0.032), (self.side(z + 0.24), high + 0.032)], 0.022, 0.92)
        for s in (-1, 1):          # mirrors
            x, y, z = self.edge(foot - 0.2)
            back, ahead = ([(s * (x + a), y + b, z + c) for a, b, c in corners] for corners in (
                ((0.0, 0.03, -0.02), (0.2, 0.06, -0.05), (0.19, 0.19, -0.05), (0.0, 0.17, -0.02)), ((0.02, 0.05, 0.06), (0.15, 0.08, 0.04), (0.14, 0.17, 0.03), (0.02, 0.15, 0.05))))
            m.paint(*GLASS)
            m.towards(back, (0, 0, -1), None, [0.8, 0.8, 1.6, 1.6])
            m.paint(*PAINT)
            m.towards(ahead, (0, 0, 1))
            for k in range(3):          # below, outside and above
                m.towards([back[k], back[k + 1], ahead[k + 1], ahead[k]], ((0, -1, 0), (s, 0, 0), (0, 1, 0))[k])
        if rails:
            m.paint('Plain', '34373a')
            for s in (-1, 1):
                x, y = self.windows[4][1][0] - 0.07, self.roof[1] + 0.045
                m.beam((s * x, y, self.glass[1] - 0.2), (s * x, y - 0.02, self.glass[2] + 0.2), 0.035, 0.05)

    def build(self, m, closed=False, **fittings):
        with m.seen('mid'):
            skin = Skin()
            self.shell(skin)
            self.cabin(skin, closed)
            skin.draw(m)
            self.underside(m)
            self.wheels(m)
        with m.seen('near'):
            self.fittings(m, closed=closed, **fittings)
        self.far(m)


@kit
def car_hatch(m):
    """A small family car."""
    Car(3.95, 1.74, 0.31, (1.21, -1.33), (0.2, 0.22, 0.28), (0.46, 0.55, 0.56), [(-1.975, 0.95), (-1.6, 0.98), (0.9, 0.92), (1.25, 0.89), (1.9, 0.74)],
        (0.98, 0.2, -1.42, -1.84), (1.38, 1.43, 1.38)).build(m, light=(0.58, 0.72), grille=(0.56, 0.64), rear=(0.74, 0.9))


@kit
def car_saloon(m):
    """A car with a boot."""
    Car(4.6, 1.8, 0.32, (1.42, -1.29), (0.2, 0.22, 0.28), (0.46, 0.55, 0.58), [(-2.3, 0.96), (-1.5, 1.0), (0.85, 0.94), (1.3, 0.91), (2.2, 0.74)],
        (0.96, 0.1, -0.98, -1.62), (1.36, 1.41, 1.36), 0.17).build(m, light=(0.59, 0.72), grille=(0.52, 0.68), rear=(0.72, 0.87))


@kit
def car_estate(m):
    """An estate car with rails on its roof."""
    Car(4.6, 1.8, 0.32, (1.42, -1.27), (0.2, 0.22, 0.28), (0.46, 0.55, 0.58), [(-2.3, 0.97), (-1.8, 0.99), (0.85, 0.94), (1.3, 0.91), (2.2, 0.75)],
        (1.0, 0.2, -1.95, -2.18), (1.39, 1.44, 1.4)).build(m, light=(0.59, 0.72), grille=(0.52, 0.68), rear=(0.72, 0.92), rails=True)


@kit
def car_suv(m):
    """A high car with black edges around its wheels."""
    Car(4.4, 1.84, 0.35, (1.34, -1.3), (0.26, 0.28, 0.34), (0.56, 0.64, 0.66), [(-2.2, 1.06), (-1.7, 1.1), (0.85, 1.05), (1.3, 1.02), (2.1, 0.88)],
        (1.02, 0.3, -1.68, -2.04), (1.54, 1.6, 1.55)).build(m, light=(0.7, 0.85), grille=(0.58, 0.8), rear=(0.82, 1.0), cladding=0.09, rails=True)


@kit
def car_van(m):
    """A van without windows at the back."""
    Car(5.1, 1.94, 0.33, (1.62, -1.5), (0.24, 0.26, 0.32), (0.56, 0.66, 0.66), [(-2.55, 1.14), (1.3, 1.12), (1.7, 1.08), (2.45, 0.86)],
        (1.72, 1.0, -2.4, -2.46), (1.86, 1.94, 1.92), 0.11).build(m, closed=True, light=(0.7, 0.88), grille=(0.6, 0.76), rear=(0.7, 1.05))
