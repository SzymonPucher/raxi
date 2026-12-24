"""The garden of ul. Okrzei 35: its fence of bent bars, the drive, an old weeping willow, a tall weeping cypress and a hedge of creeper.

The road of the game covers the real verge, so the fence and everything in front of it stand 2.8 m further from the road
than they really do. Places are given as in okrzei_35.py; on the verge as (s, d): metres along the street, and metres from
its middle towards the house.
"""
import math
import random

import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

import kit
from earthwork import GRASS, Earthwork
from garden import Garden
from mesh import mix, scale, unit
from okrzei_35 import AXES, BACK, LEFT, LEVEL, RECESS, RIGHT, world

ROAD, ALONG, INTO = (443.1, 89.2), (0.7933, 0.6088), (0.6088, -0.7933)
FENCE = 5.7
CORNER, GATE, WICKET, SECOND = 12.09, (19.7, 22.75), (26.55, 27.75), (27.75, 30.95)
STEEL, PLINTH = 'b5695d', 'c4bfb3'


def street(s, d):
    return tuple(ROAD[k] + ALONG[k] * s + INTO[k] * d for k in (0, 1))


def strip(s0, s1, d0, d1):
    return Polygon([street(s0, d0), street(s1, d0), street(s1, d1), street(s0, d1)])


HEDGE = LineString([(456.14, 92.05), (477.05, 74.48)])          # along ul. Podleska, from the corner
NEXT = [(471.28, 103.64), world(9.3, 0), (480.38, 96.62), (489.97, 89.05)]          # the border to number 37
PLOT = [street(CORNER, FENCE), street(31.15, FENCE), *NEXT[1:], (487.24, 84.15), (483.97, 80.31), HEDGE.coords[1]]
NEXT_PLOT = [*NEXT, (498.15, 91.5), (509.15, 91.73), (507.87, 98.52), (508.39, 107.54), (505.33, 117.98), (505.36, 125.91), (503.70, 126.26), (500.81, 124.94), (502.71, 120.81), (500.22, 119.75), (494.77, 115.49), (492.0, 119.10)]
APRON = Polygon([street(18.9, 3.4), street(23.5, 3.4), street(22.9, FENCE + 0.4), street(19.55, FENCE + 0.4)])
ENTRY = strip(26.5, 27.85, 3.4, FENCE + 0.4)


def open_up(quarter):
    """Keeps the grass of the verge off the drive and the path that cross it."""
    plot = next(p for p in quarter.plots if p.house.id == 'okrzei-35')
    plot.drive, plot.path = APRON, ENTRY


def ramp(x, a, b):
    """0 at a, 1 at b, and smooth between them."""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Grounds(Garden):
    def __init__(self, scene):
        houses = unary_union([h.poly for h in scene.houses.values() if h.id.startswith('okrzei-35')])
        super().__init__(scene, 'Okrzei 35', AXES, unary_union([Polygon(PLOT), APRON, ENTRY]).difference(houses))

    # -- the ground -----------------------------------------------------------------------------------

    def mound(self):
        """The ground really rises to the front wall and on along the side of the house. The terrain of the game is flatter there."""
        earth = Earthwork(self.land, self.scene.model('Okrzei 35 mound', 'ground'))

        def point(e, f):
            up = 0.88 * ramp(e, 0.15, 2.5) * ramp(e, 8.4, 5.9) * (ramp(f, 6.3, 0.7) if f >= 0 else ramp(f, -7.6, -0.4))
            x, z = world(e, f)
            return x, self.land.ground.height(x, z) + (0.035 + up if up > 0.001 else -0.03), z
        across, beside = (0.15, 0.9, 1.7, 2.5, 3.8, RIGHT, 5.9, 6.8, 7.6, 8.4), (RIGHT, 5.9, 6.8, 7.6, 8.4)
        for columns, rows in ((across, (6.3, 5.0, 3.7, 2.5, 1.4, 0.7, 0.0)), (beside, (0.0, -1.5, -3.0, -4.5, -6.0, -7.6))):
            earth.net([[point(e, f) for e in columns] for f in rows], [(GRASS, 1.0, 1.0)] * (len(columns) - 1))
        self.scene.banks.append(earth.close())
        self.earth = earth

    def surfaces(self):
        slabs = 'Slabs:e3dace'
        self.lay_shape('Concrete:cdc6ba', APRON)
        self.lay_shape('Pavers:c3b3a5', ENTRY)
        self.lay_shape('Litter:b39a78', LineString([street(23.3, 4.5), street(25.9, 4.5)]).buffer(1.05, 6).difference(strip(22, 27, FENCE - 0.12, 9)))
        self.lay(slabs, (3.86, 7.2), (4.95, 6.95), (5.9, 0.3), (5.9, -8.9), (RIGHT, -8.9), (RIGHT, 0.0), (4.7, 0.1))
        self.lay('Pavers:c79c89', (-2.95, 8.9), (0.15, 8.15), (-0.25, 4.6), (-0.3, 1.04), (-0.41, 1.04), (-0.41, RECESS), (LEFT, RECESS), (LEFT, 0.6), (-3.95, 1.6), (-3.7, 4.6))
        self.lay('Gravel:d9b9aa', (5.35, 6.2), (8.0, 5.55), (8.2, 4.3), (5.62, 4.2))
        self.lay('Foliage:5d7044', (0.45, 7.75), (3.7, 7.05), (4.3, 3.0), (1.6, 3.4), (0.2, 5.0))

    def lay_shape(self, look_text, shape):
        """As `lay`, for an outline that follows the street."""
        free, self.left = self.left.intersection(shape), self.left.difference(shape)
        self.scene.pave(self.paving, free, look_text, 0.075, None, math.atan2(ALONG[1], ALONG[0]), 1.0, 0.005)

    # -- the fence ------------------------------------------------------------------------------------

    def post(self, p, high=1.5):
        m, y = self.m, self.land.height(*p)
        m.place(p[0], y, p[1], math.atan2(-INTO[0], -INTO[1]))
        m.paint('Plain', STEEL)
        with m.seen('mid'):
            m.box(-0.042, -0.3, -0.042, 0.042, high, 0.042, 'du', [0.8, 1.0])
            ring = [(-0.052, high, 0.052), (0.052, high, 0.052), (0.052, high, -0.052), (-0.052, high, -0.052)]
            for a, b in zip(ring, ring[1:] + ring[:1]):
                m.face([a, b, (0, high + 0.045, 0)], None, [1.1] * 3)
        m.place()

    def bars(self, a, b, foot, top=1.44, gate=False):
        """A field of bars between two points (x, z). A gate has a frame around it and one more thin rail."""
        m, n = self.m, math.dist(a, b)
        ya, yb = self.land.height(*a), self.land.height(*b)
        if gate:
            ya = yb = max(ya, yb)
        ux, uz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        at = lambda t, y: (a[0] + ux * t, ya + (yb - ya) * t / n + y, a[1] + uz * t)
        m.paint('BentBars', STEEL)
        turns, v = max(1, round(n / 0.27)) / 2, (top - foot) / 1.3
        m.face([at(0, foot), at(n, foot), at(n, top), at(0, top)], [(0.0, v), (turns, v), (turns, 0.0), (0.0, 0.0)])
        m.paint('Plain', scale(STEEL, 0.94))
        with m.seen('mid'):
            for y, high in ((top - 0.1, 0.06), (foot + 0.05, 0.03), *([(foot + (top - foot) * 0.26, 0.022)] if gate else [])):
                m.beam(at(0, y), at(n, y), 0.034, high)
            if gate:
                for t in (0.02, n - 0.02):
                    p = at(t, 0)
                    m.beam((p[0], p[1] + foot, p[2]), (p[0], p[1] + top, p[2]), 0.04, 0.04)

    def fence(self):
        at = lambda s, d=FENCE: street(s, d)
        bays = [CORNER + (GATE[0] - CORNER) * k / 3 for k in range(4)], [GATE[1], (GATE[1] + WICKET[0]) / 2, WICKET[0]]
        m = self.m
        for posts in bays:
            for s0, s1 in zip(posts, posts[1:]):
                a, b = at(s0 + 0.04), at(s1 - 0.04)
                self.bars(a, b, 0.3)
                self.plinth(a, b)
            self.scene.fences.boxes.append((*at(posts[0]), *at(posts[-1]), 1.4))
        for s in sorted({*bays[0], *bays[1], WICKET[1], SECOND[1]}):
            self.post(at(s), 1.52 if s in (*GATE, *WICKET, SECOND[1]) else 1.46)
        middle = (GATE[0] + GATE[1]) / 2, 29.4
        for s0, s1 in ((GATE[0], middle[0]), (middle[0], GATE[1]), WICKET, (SECOND[0], middle[1]), (middle[1], SECOND[1])):
            self.bars(at(s0 + 0.05), at(s1 - 0.02), 0.07, gate=True)
        for span in (GATE, WICKET, SECOND):
            self.scene.fences.boxes.append((*at(span[0]), *at(span[1]), 1.4))
        with m.seen('near'):          # the intercom beside the wicket, and the letter box behind the fence
            x, z = at(WICKET[0], FENCE - 0.05)
            m.place(x, self.land.height(x, z), z, math.atan2(-INTO[0], -INTO[1]))
            m.paint('Plain', 'b4bec4')
            m.box(-0.05, 1.08, 0.0, 0.05, 1.27, 0.035, 'b')
            m.paint('Plain', '39424a')
            m.box(-0.025, 1.18, 0.035, 0.025, 1.24, 0.04, 'b')
            m.place()
        x, z = at(WICKET[0] - 0.42, FENCE + 0.2)
        m.place(x, self.land.height(x, z), z, math.atan2(-INTO[0], -INTO[1]))
        with m.seen('mid'):
            m.paint('Plain', 'a65a49')
            m.box(-0.2, 0.92, -0.1, 0.2, 1.26, 0.1, '')
            m.paint('Plain', '7d4034')
            m.box(-0.22, 1.26, -0.12, 0.22, 1.29, 0.13, '')
        m.place()

    def plinth(self, a, b):
        """The low wall of concrete under the fence, level with the ground at its higher end."""
        m, ya, yb = self.m, self.land.height(*a), self.land.height(*b)
        m.paint('Concrete', PLINTH)
        ox, oz = INTO[0] * 0.09, INTO[1] * 0.09
        for k in (-1, 1):
            m.towards([(a[0] + ox * k, ya - 0.3, a[1] + oz * k), (b[0] + ox * k, yb - 0.3, b[1] + oz * k), (b[0] + ox * k, yb + 0.27, b[1] + oz * k), (a[0] + ox * k, ya + 0.27, a[1] + oz * k)], (INTO[0] * k, 0, INTO[1] * k), None, [0.8, 0.8, 1, 1])
        m.towards([(a[0] - ox, ya + 0.27, a[1] - oz), (b[0] - ox, yb + 0.27, b[1] - oz), (b[0] + ox, yb + 0.27, b[1] + oz), (a[0] + ox, ya + 0.27, a[1] + oz)], (0, 1, 0))

    # -- the hedge ------------------------------------------------------------------------------------

    def hedge(self):
        """Virginia creeper has swallowed the wire fence along ul. Podleska. Its leaves hang in a curtain; here and there one turns red."""
        m, rng, scene = self.m, random.Random('okrzei hedge'), self.scene
        mesh = shapely.ops.substring(HEDGE, 0, 3.1)
        scene.fence(self.m, mesh, 'panel=Mesh:9c5a4c high=1.4 post=Plain:8a4c40 step=1.55 base=Concrete:b9b4a8 low=0.12')
        ux, uz = ((HEDGE.coords[1][k] - HEDGE.coords[0][k]) / HEDGE.length for k in (0, 1))
        nx, nz = uz, -ux          # towards ul. Podleska
        start, end = 2.6, HEDGE.length - 0.2

        def high(t):
            """The hedge is lower at both ends, and lumpy."""
            return (2.05 + 1.05 * ramp(t, start, start + 2.6)) - 0.72 * ramp(t, 20.0, 22.0) + 0.09 * math.sin(t * 1.9) + 0.06 * math.sin(t * 4.3 + 1)

        def spot(t, out, up):
            p = HEDGE.interpolate(t)
            x, z = p.x + nx * out, p.y + nz * out
            return x, self.land.height(p.x, p.y) + up, z
        steps, rows = 22, []
        for k in range(steps + 1):
            t = start + (end - start) * k / steps
            h, thick = high(t), 0.36 + 0.07 * math.sin(t * 2.7)
            rows.append((t, [(-thick, -0.25), (-thick * 1.05, h * 0.5), (-thick * 0.8, h * 0.9), (0.0, h), (thick * 0.8, h * 0.9), (thick * 1.05, h * 0.5), (thick, -0.25)]))
        bright = (0.3, 0.55, 0.85, 1.0, 0.85, 0.55, 0.3)
        m.paint('Foliage', '3f5a30')
        for (t0, a), (t1, b) in zip(rows, rows[1:]):
            for k in range(6):
                corners = [spot(t0, *a[k]), spot(t1, *b[k]), spot(t1, *b[k + 1]), spot(t0, *a[k + 1])]
                out = (a[k][0] + a[k + 1][0]) / 2
                uv = [(t0 / 1.8, k * 0.6), (t1 / 1.8, k * 0.6), (t1 / 1.8, k * 0.6 + 0.6), (t0 / 1.8, k * 0.6 + 0.6)]
                m.towards(corners, (nx * out, 0.5 if k in (2, 3) else 0.05, nz * out), uv, [bright[k], bright[k], bright[k + 1], bright[k + 1]])
        for t, row, k in ((start, rows[0][1], -1), (end, rows[-1][1], 1)):
            m.towards([spot(t, *p) for p in row], (ux * k, 0, uz * k), None, list(bright))
        green, red = ['6f8f55', '5f7f4a', '7f9f5f', '547243', '8cab66'], ['b06a50', 'b98a5c', 'a08a4c']
        for face, count, seed in ((1, 640, 'outer'), (-1, 240, 'inner')):
            for k in range(count):
                t, share = start + (end - start) * ((k * 0.618034) % 1), ((k + 0.5) / count) ** 0.9
                up = high(t) * (0.05 + 0.97 * share)
                bulge = 0.44 - 0.22 * max(0.0, share - 0.86) / 0.14
                swing, size = rng.uniform(-0.5, 0.5), rng.uniform(0.62, 0.86)
                turned = t < 9 and share > 0.55 and rng.random() < 0.2
                m.paint('VineLeaves' if turned else 'VineGreen', rng.choice(red if turned else green))
                fx, fz = nx * face, nz * face
                right = (fz * math.cos(swing) + fx * math.sin(swing), -fx * math.cos(swing) + fz * math.sin(swing))
                m.tuft(spot(t, face * (bulge + rng.uniform(-0.05, 0.09)), up), right, size, -0.75 * math.pi + rng.uniform(-0.45, 0.45), 0.55 + 0.5 * share + rng.uniform(-0.08, 0.08))
        for k in range(110):          # shoots that stand up along the top
            t = start + (end - start) * (k + rng.random()) / 110
            m.paint('VineGreen', rng.choice(green))
            a = rng.uniform(0, math.pi)
            m.tuft(spot(t, rng.uniform(-0.25, 0.25), high(t) + rng.uniform(-0.05, 0.14)), (math.cos(a), math.sin(a)), rng.uniform(0.5, 0.75), rng.uniform(-3, 3), rng.uniform(0.95, 1.15))
        line = shapely.ops.substring(HEDGE, start, end)
        scene.fences.boxes.append((*line.coords[0], *line.coords[-1], 2.4))
        scene.taken.add(line.buffer(0.5))

    # -- trees ----------------------------------------------------------------------------------------

    def stem(self, e, f, radius):
        """A trunk stops the taxi."""
        x, z = world(e, f)
        self.scene.fences.boxes.append((x - radius, z, x + radius, z, 2.5))
        self.scene.taken.add(Point(x, z).buffer(radius + 0.4))

    def willow(self, e, f):
        """An old corkscrew willow. From several domes its twigs hang down in ragged curtains; on the side of the house they end
        so high that the windows stay free. Heights count from the ground floor, as they were measured in the photos."""
        m, (x, y, z), rng = self.m, self.at(e, f, 0.0), random.Random('willow 35')
        up = LEVEL - y
        m.place(x, y, z, AXES.facing)
        with m.seen(''):
            m.paint('Bark', '5b4c3d')
            m.tube((0, -0.3, 0), (0.1, 2.3, 0.0), 0.3, 8, 0.23)
            for a, b, r in (((0.1, 2.3, 0), (-0.5, 5.2, 0.1), 0.19), ((0.1, 2.2, 0), (1.5, 5.4, -0.2), 0.16), ((0.1, 2.1, 0), (0.0, 5.0, 1.5), 0.14), ((-0.5, 5.2, 0.1), (-0.3, 9.2, 0.0), 0.13), ((-0.35, 4.4, 0.1), (-2.1, 7.2, -0.2), 0.1)):
                m.tube(a, b, r, 6, r * 0.5)
        # (middle x and z, radius, top, how high the dome is)
        domes = ((0.0, 0.1, 1.6, 9.55, 2.3), (-2.3, 0.0, 1.35, 7.35, 1.5), (2.1, 1.7, 1.45, 7.5, 1.9), (0.0, 2.1, 1.6, 6.8, 1.7), (-0.9, -0.5, 1.2, 8.3, 1.6), (0.2, 3.5, 0.85, 3.0, 0.9))
        colours = '93a457', 'dce2a4'

        def low(px, pz):
            """The height at which the curtain ends."""
            end = 0.9 + 2.4 * max(0.0, -1.35 - px) + 1.3 * max(0.0, -0.9 - pz) - 0.35 * max(0.0, px - 1.2)
            return max(up + end, 1.35)

        def twig(centre, half, long, down, light):
            """One picture of twigs around `centre`; `down` is the way they hang and `half` the direction of half its width."""
            m.paint('Strands', mix(*colours, rng.random()))
            m.card(centre, half, tuple(-v * long / 2 for v in down), unit((centre[0] * 0.25, 0.6, centre[2] * 0.25)), light)
        with kit.untinted(m):
            for k, (cx, cz, r, top, high) in enumerate(domes):
                kit.body(m, (cx, up + top - high * 1.25, cz), (r * 0.55, high * 0.95, r * 0.55), '8a9a52', f'willow 35 {k}', 8, 5, 0.18, 0.55, 1.0, far=None)
                with m.seen('far'):
                    foot = low(cx, cz) + 0.4
                    kit.hull(m, (cx, (up + top + foot) / 2, cz), (r * 1.05, (up + top - foot) / 2, r * 1.05), '95a65a', f'willow far {k}', 7, 4, 0.14, 0.6, 1.12)
        for k, (cx, cz, r, top, high) in enumerate(domes):
            rim, count = up + top - high, round(15 * r * r)
            for i in range(count):          # the dome: twigs that arch outwards and lie over one another like thatch
                t, a = math.acos(1 - (i + 0.5) / count), i * 2.39996 + rng.uniform(-0.2, 0.2)
                s, c, long, wide = math.sin(a), math.cos(a), rng.uniform(1.3, 2.0), rng.uniform(0.8, 1.15)
                down = unit((s * r * math.cos(t), -high * math.sin(t) - 0.75, c * r * math.cos(t)))
                lift = 1.0 + rng.uniform(0.0, 0.1)
                p = (cx + s * r * math.sin(t) * lift, rim + high * math.cos(t) * lift, cz + c * r * math.sin(t) * lift)
                turn = a + rng.uniform(-0.45, 0.45)
                twig(tuple(v + d * long * 0.42 for v, d in zip(p, down)), (math.cos(turn) * wide / 2, 0, -math.sin(turn) * wide / 2), long, down, rng.uniform(0.92, 1.12))
            for tier in range(3):          # the curtains below its rim: the outer one, and darker ones further in
                share, steps = (1.02, 0.8, 0.52)[tier], 0.62 + 0.12 * tier
                for i in range(round(2 * math.pi * r * share / steps)):
                    a = (i + rng.uniform(-0.35, 0.35)) * steps / (r * share) + tier * 1.3
                    s, c, out = math.sin(a), math.cos(a), r * share * rng.uniform(0.9, 1.1)
                    px, pz = cx + s * out, cz + c * out
                    if any(math.hypot(px - ox, pz - oz) < q * 0.72 and rim <= up + t2 - h2 for j, (ox, oz, q, t2, h2) in enumerate(domes) if j != k):
                        continue          # hidden inside a dome beside it
                    here, foot = rim + rng.uniform(-0.1, 0.6), low(px, pz) + rng.uniform(-0.45, 0.5)
                    while here > foot + 0.35:
                        long = min(rng.uniform(1.5, 2.2), here - foot + 0.25)
                        turn, wide = a + rng.uniform(-0.7, 0.7), rng.uniform(0.7, 1.05)
                        twig((px + rng.uniform(-0.1, 0.1), here - long / 2, pz + rng.uniform(-0.1, 0.1)), (math.cos(turn) * wide / 2, 0, -math.sin(turn) * wide / 2), long, (0, -1, 0), (1.0 - 0.2 * tier) * (0.82 + 0.18 * (here - 1) / 9) * rng.choice((0.72, 0.9, 1.0, 1.1, 1.18)))
                        here -= long * rng.uniform(0.62, 0.8)
            for i in range(round(4 * r)):          # single twigs that hang lower than the rest
                a = i * 2.39996 + k
                px, pz = cx + math.sin(a) * r * 1.08, cz + math.cos(a) * r * 1.08
                long, turn = rng.uniform(1.4, 2.2), rng.uniform(0, 3.14)
                foot = max(1.0, low(px, pz) - rng.uniform(0.2, 0.9))
                twig((px, foot + long / 2, pz), (math.cos(turn) * 0.2, 0, -math.sin(turn) * 0.2), long, (0, -1, 0), rng.uniform(0.85, 1.1))
        m.place()
        self.stem(e, f, 0.3)

    def cypress(self, e, f):
        """A weeping Nootka cypress, 13 m tall. Its boughs reach out like arms, and long fringes hang from each of them."""
        m, (x, y, z), rng = self.m, self.at(e, f, 0.0), random.Random('cypress 35')
        m.place(x, y, z, AXES.facing)
        shape = ((0.0, 1.9), (0.9, 2.35), (2.0, 2.6), (4.0, 2.5), (6.0, 2.1), (8.0, 1.6), (10.0, 1.0), (11.6, 0.55), (13.0, 0.1))

        def reach(up):
            for (y0, r0), (y1, r1) in zip(shape, shape[1:]):
                if up <= y1:
                    return r0 + (r1 - r0) * (up - y0) / (y1 - y0)
            return 0.1
        with m.seen('mid'):
            m.paint('Bark', '5a4335')
            m.tube((0, -0.2, 0), (0, 12.4, 0), 0.2, 6, 0.03)
        with kit.untinted(m):
            with m.seen('mid'):
                kit.spire(m, [(u, reach(u) * 0.5) for u in (0.9, 2.0, 4.0, 6.0, 8.0, 10.0, 11.4)] + [(12.6, 0.0)], '4a5f2b', 'cypress 35', 9, 0.2, 0.45, 0.9)
            with m.seen('far'):
                kit.spire(m, [(u, reach(u) * 0.92) for u in (0.6, 2.5, 6.0, 9.5)] + [(12.9, 0.0)], '7f9147', 'cypress far', 8, 0.14, 0.55, 1.1)
        colours = '64803e', 'afc26c'
        for k in range(235):
            t = (k + 0.5) / 235
            up = 2.1 + 10.7 * (1 - (1 - t) ** 0.72) + rng.uniform(-0.25, 0.25)
            r, a = reach(up), k * 2.39996 + rng.uniform(-0.5, 0.5)
            s, c, far = math.sin(a), math.cos(a), r * (rng.uniform(1.06, 1.25) if rng.random() < 0.2 else rng.uniform(0.66, 1.02))
            if s > 0.1:          # above the drive the fringes end higher than a car
                up = max(up, 3.6 + rng.uniform(-0.2, 0.3))
            size = min(1.0, 0.34 + 0.3 * r)
            wide, long, light = size * rng.uniform(0.9, 1.45), size * rng.uniform(1.15, 1.75), (0.66 + 0.4 * up / 13) * rng.choice((0.78, 0.92, 1.0, 1.1, 1.2))
            # Its tip, as one sees it from in front: an arched back, and the fringes below lean in to the trunk.
            m.paint('Fringes', mix(*colours, rng.random()))
            turn, lean = a + rng.uniform(-0.6, 0.6), long * 0.13
            m.card((s * (far - lean), up - long / 2, c * (far - lean)), (math.cos(turn) * wide / 2, rng.uniform(-0.1, 0.1) * wide, -math.sin(turn) * wide / 2), (s * lean, long / 2, c * lean), unit((s, 0.5, c)), light)
            if r > 0.6:          # and from the side, where they hang along the whole arm
                m.paint('Fringes', mix(*colours, rng.random() * 0.7))
                b, half = a + rng.uniform(-0.25, 0.25), min(far * 0.42, 0.85)
                middle, drop = far - half * 0.85, long * rng.uniform(0.8, 1.05)
                m.card((math.sin(b) * middle, up + 0.08 - drop / 2, math.cos(b) * middle), (math.sin(b) * half, -0.14 * half, math.cos(b) * half), (0, drop / 2, 0), unit((math.cos(b), 0.6, -math.sin(b))), light * 0.82)
        m.paint('Fringes', colours[1])
        for a in (0.3, 1.4, 2.5):
            m.card((0, 12.85, 0), (math.cos(a) * 0.2, 0, -math.sin(a) * 0.2), (0, 0.45, 0), (0, 1, 0), 1.1)
        m.place()
        self.stem(e, f, 0.3)

    def conifer(self, x, z, top, foot, wide, boughs, colours, dark, seed):
        """A conifer with a bare foot, above it a dense and ragged crown whose tips shine lighter."""
        m, rng = self.m, random.Random(f'conifer {seed}')
        m.place(x, self.land.height(x, z), z, 0.0)
        thick = 0.014 * top
        m.paint('Bark', 'c9bba2')
        m.tube((0, -0.2, 0), (0.04, foot + 0.8, 0.03), thick, 7, thick * 0.8)
        m.paint('Bark', '6f5c48')
        m.tube((0.04, foot + 0.8, 0.03), (0, top - 0.15, 0), thick * 0.8, 5, 0.012)
        reach = lambda t: wide * min(1.0, 0.72 + 3.2 * t) * (1 - t ** 1.6) ** 0.95 + 0.08
        with kit.untinted(m):
            with m.seen('mid'):
                kit.spire(m, [(foot + 0.1 + (top - foot) * t, reach(t) * w) for t, w in ((0.0, 0.3), (0.06, 0.6), (0.25, 0.62), (0.45, 0.6), (0.65, 0.55), (0.82, 0.45))] + [(top - 0.5, 0.0)], dark, seed, 9, 0.25, 0.62, 1.05)
            with m.seen('far'):
                kit.spire(m, [(foot + (top - foot) * t, reach(t) * 0.86) for t in (0.02, 0.2, 0.5, 0.8)] + [(top, 0.0)], mix(dark, colours[0], 0.6), f'{seed} far', 7, 0.16, 0.6, 1.05)
        for k in range(boughs):
            t, a = ((k + 0.5) / boughs) ** 1.1, k * 2.39996 + rng.uniform(-0.3, 0.3)
            up, long = foot + 0.15 + (top - foot - 0.25) * t, reach(t) * rng.uniform(0.8, 1.12)
            s_, c_, dip = math.sin(a), math.cos(a), rng.uniform(-0.25, 0.1) + 0.45 * t ** 2
            at = lambda q, drop=0.0: (s_ * long * q, up + dip * long * q - drop, c_ * long * q)
            light, across = (0.7 + 0.36 * t) * rng.uniform(0.86, 1.14), unit((c_, rng.uniform(-0.3, 0.3), -s_))
            for j, (q, half) in enumerate(((0.62, 0.42), (0.88, 0.36), (1.02, 0.26))):
                half *= rng.uniform(0.85, 1.2) * (1 - 0.35 * t) * (0.55 + 0.3 * wide)
                if j == 0 and long < 0.6:
                    continue
                m.paint('Thuja', mix(*colours, min(1.0, 0.22 * j + 0.56 * rng.random())))
                m.card(at(q), tuple(v * half for v in across), (s_ * half, (dip + rng.uniform(-0.15, 0.25)) * half, c_ * half), unit((s_ * 0.6, 0.9, c_ * 0.6)), light * (0.85 + 0.12 * j))
                m.card(at(q, half * 0.4), (s_ * half * 0.9, dip * half * 0.9, c_ * half * 0.9), (0, half * 0.75, 0), unit((c_, 0.5, -s_)), light * 0.86)
                if j < 2:          # what faces the one who looks at the tree from outside
                    m.card(at(q, half * 0.3), tuple(v * half * 0.95 for v in across), (-s_ * half * 0.35, half * 0.8, -c_ * half * 0.35), unit((s_, 0.5, c_)), light * (0.8 + 0.14 * j))
        m.place()
        self.scene.fences.boxes.append((x - thick, z, x + thick, z, 2.5))
        self.scene.taken.add(Point(x, z).buffer(0.8))

    def column(self, x, z, profile, count, colours, dark, seed, feather=0.24):
        """A thuja: a dense body with feathery shoots all over it. `profile` lists its height and radius from the ground up."""
        m = self.m
        m.place(x, self.land.height(x, z), z, 0.4)
        with m.seen('mid'):
            kit.spire(m, [(y, r * 0.93) for y, r in profile], dark, seed, 11, 0.07, 0.5, 1.0)
        with m.seen('far'):
            kit.spire(m, [profile[0], profile[len(profile) // 2 - 1], profile[-2], profile[-1]], mix(dark, colours[0], 0.6), seed, 7, 0.04)
        kit.feathers(m, kit.column_spots(profile, count, seed), feather, seed, colours, 0.72, 0.6, 1.12)
        m.place()
        self.scene.taken.add(Point(x, z).buffer(0.8))

    def shrub(self, place, wide, high, dark, light, seed, picture='ShrubLeaves', leaf=0.42, count=90, parts=3, deep=None):
        """A broad bush of one or several rounded parts that reach down to the ground, with dark leaves inside if it is big.
        `place` is (x, z)."""
        m, rng, deep = self.m, random.Random(f'shrub{seed}'), deep or wide
        x, z = place
        m.place(x, self.land.height(x, z) + 0.03, z, AXES.facing)
        with kit.untinted(m):
            for k in range(parts):
                a = k / parts * 2 * math.pi + rng.uniform(-0.3, 0.3)
                off = 0.0 if parts == 1 else 0.36
                w, q, h = wide * (1 if parts == 1 else rng.uniform(0.62, 0.74)), deep * (1 if parts == 1 else rng.uniform(0.62, 0.74)), high * (1 if k == 0 else rng.uniform(0.72, 0.95))
                c = (math.sin(a) * wide * off, h * 0.5, math.cos(a) * deep * off)
                kit.body(m, c, (w * 0.8, h * 0.45, q * 0.8), mix(dark, light, 0.22), f'{seed}{k}', 9, 5, 0.13, 0.38, 0.95, far=(6, 4), foot=0.0)
                if leaf > 0.4:          # through the gaps of a small bush one sees only its body
                    kit.twigs(m, picture, mix(dark, light, 0.3), c, (w * 0.86, h * 0.47, q * 0.86), max(6, count // parts // 2), leaf * 1.15, f'{seed}{k} inner', low=-0.9)
                kit.twigs(m, picture, light, c, (w * 0.98, h * 0.52, q * 0.98), max(8, count // parts), leaf, f'{seed}{k}', low=-0.9)
                kit.twigs(m, picture, light, c, (w * 1.08, h * 0.56, q * 1.08), max(4, count // parts // 5), leaf * 0.8, f'{seed}{k} loose', low=-0.4)
        m.place()
        self.scene.taken.add(Point(x, z).buffer(min(wide, deep) * 0.8))

    def plants(self):
        self.willow(6.3, 3.5)
        self.cypress(-4.9, 4.9)
        self.conifer(*street(24.6, 3.85), 9.5, 1.75, 1.15, 100, ('74883c', 'c8c66a'), '75823c', 'verge')
        self.conifer(*world(7.6, -11.6), 12.4, 1.2, 2.1, 95, ('667f3c', 'b9c670'), '65793a', 'behind')
        for s, wide in ((23.4, 0.92), (25.72, 0.86)):
            self.shrub(street(s, 4.5), wide, 0.95, '868a3e', 'c9c676', f'golden{s}', leaf=0.21, count=230, parts=4, deep=0.8)
        # The clipped round bush before the right part of the front, and the pale column at the gate.
        self.shrub(world(1.53, 3.35), 1.5, 3.6, '3f4e2a', '84945a', 'round', leaf=0.27, count=330, parts=1)
        self.shrub(street(GATE[1] + 0.3, FENCE - 0.32), 0.47, 1.68, 'aeb886', 'f3f6da', 'pale', 'BirchLeaves', 0.2, 90, 1, 0.42)
        self.shrub(world(0.55, 7.0), 0.62, 0.95, '7f8f5c', 'c9d3a4', 'pale2', 'BirchLeaves', 0.28, 50, 2)
        self.shrub(world(0.35, 5.5), 0.6, 0.85, '5c7340', '9db26c', 'side', leaf=0.24, count=60, parts=2)
        self.shrub(world(0.35, 4.1), 0.55, 0.7, '55703c', '93ab62', 'side2', leaf=0.22, count=50, parts=2)
        # Beside the willow: a low, light conifer and a dark bush with broad leaves.
        self.shrub(world(5.15, 3.0), 0.5, 1.75, '6d8a35', 'a9c258', 'light', 'Thuja', 0.34, 80, 2)
        self.shrub(world(7.9, 4.3), 1.05, 2.9, '2f4a28', '6f935a', 'broad', leaf=0.34, count=190, parts=2)
        # Big old bushes that have grown together behind the left part of the fence, dark evergreens at their feet.
        for e, f, wide, high, count in ((-9.0, 6.5, 2.0, 5.4, 250), (-7.5, 4.9, 1.9, 6.0, 230), (-10.0, 3.9, 1.7, 4.8, 160), (-6.9, 7.2, 1.4, 4.5, 150)):
            self.shrub(world(e, f), wide, high, '3d5223', 'a0b064', f'corner{e}', leaf=0.5, count=count, parts=4)
        for s, d, wide, high in ((13.6, 6.5, 0.75, 1.3), (15.5, 6.6, 0.8, 1.5), (17.3, 6.65, 0.75, 1.6), (18.6, 6.7, 0.6, 1.15)):
            self.shrub(street(s, d), wide, high, '263d25', '4f7044', f'dark{s}', leaf=0.27, count=80, parts=2)
        # The climber at the balconies' left end
        m = self.m
        x, z = world(-5.75, -0.6)
        y = self.land.height(x, z)
        m.place(x, y, z, AXES.facing)
        m.paint('Bark', '6b5746')
        with m.seen('mid'):
            m.tube((0, -0.1, 0), (0.25, 2.6, 0.1), 0.07, 5, 0.05)
            m.tube((0.25, 2.6, 0.1), (0.55, 5.6, 0), 0.05, 4, 0.03)
        with kit.untinted(m):
            for k, (cx, cy, cz, w, h, q) in enumerate(((0.55, 6.4, 0.1, 0.75, 1.3, 1.0), (0.1, 4.9, -0.1, 0.7, 1.0, 0.95), (0.55, 7.5, -0.1, 0.5, 0.6, 0.6))):
                kit.body(m, (cx, cy, cz), (w * 0.8, h * 0.85, q * 0.8), '6f8a3c', f'climber{k}', 8, 4, 0.2, 0.5, 1.0, far=(5, 3))
                kit.twigs(m, 'BirchLeaves', 'b4c766', (cx, cy, cz), (w, h, q), 34, 0.5, f'climber{k}', low=-0.9)
        m.place()
        # On the side of ul. Podleska: a clipped oval thuja and a small weeping tree.
        self.column(*world(-6.25, -8.2), [(0.0, 0.62), (0.9, 0.86), (2.4, 0.93), (4.6, 0.92), (5.9, 0.76), (6.7, 0.46), (7.1, 0.0)], 330, ('5f8a34', '9cc04e'), '4b6e2a', 'oval', 0.26)
        self.weeping(*world(-7.6, -10.3))
        # On the side of number 37: a tall thuja, dark bushes along the wall and a purple barberry.
        self.column(*world(7.0, -5.9), [(0.0, 0.75), (1.4, 1.02), (3.0, 1.0), (4.8, 0.78), (6.3, 0.48), (7.3, 0.22), (7.8, 0.0)], 330, ('466531', '94ad4c'), '324a26', 'tall', 0.26)
        for e, f, wide, high, dark, light in ((6.55, -0.7, 0.62, 1.7, '2f4827', '5a7a44'), (6.75, -2.2, 0.66, 1.9, '35502b', '638548'), (6.6, -3.75, 0.5, 1.5, '5b3b40', '96646c'), (8.0, -1.4, 0.7, 1.6, '3c5630', '70904f'), (8.1, -3.4, 0.7, 1.9, '3c5630', '70904f')):
            self.shrub(world(e, f), wide, high, dark, light, f'wall{e}{f}', leaf=0.28, count=100, parts=2)
        # Low green under the bush and beside the path
        with kit.untinted(m):
            for k, (e, f) in enumerate(((1.3, 6.3), (2.1, 6.5), (2.9, 6.1), (3.35, 5.0), (3.5, 3.9), (2.4, 5.4), (1.0, 5.4), (3.65, 6.6))):
                self.cushion(e, f, 0.5, 0.3, 0.42, '465a35', ('5f7a46', '8a9d58'), 26, f'cover{k}')
        self.stones()

    def weeping(self, x, z):
        """A small tree with hanging boughs beside the hedge."""
        m, rng = self.m, random.Random('small weeping')
        m.place(x, self.land.height(x, z), z, 0.0)
        with m.seen('mid'):
            m.paint('Bark', '5d4c3c')
            m.tube((0, -0.1, 0), (0.05, 4.9, 0), 0.07, 5, 0.03)
        with kit.untinted(m):
            kit.body(m, (0, 3.6, 0), (0.62, 1.7, 0.62), '4d6034', 'small weeping', 8, 5, 0.16, 0.42, 0.95, far=(6, 4))
        for i in range(64):
            t, a = (i + 0.5) / 64, i * 2.39996
            up, r = 5.65 - 3.1 * t ** 1.15, 0.25 + 0.62 * min(1.0, t * 1.8)
            long, turn = rng.uniform(1.1, 1.7), a + rng.uniform(-0.5, 0.5)
            m.paint('Strands', mix('74884a', '9fae68', rng.random()))
            m.card((math.sin(a) * r, up - long / 2, math.cos(a) * r), (math.cos(turn) * 0.42, 0, -math.sin(turn) * 0.42), (0, long / 2, 0), unit((math.sin(a), 0.5, math.cos(a))), rng.uniform(0.8, 1.02))
        m.place()
        self.scene.taken.add(Point(x, z).buffer(0.8))

    def stones(self):
        """White stones around the gravel behind the second gate."""
        m, rng = self.m, random.Random('stones 35')
        ring = [(5.4, 6.1), (6.2, 5.95), (7.1, 5.7), (7.9, 5.45), (8.15, 4.8), (8.1, 4.3), (7.3, 4.15), (6.4, 4.1), (5.65, 4.2)]
        with m.seen('near'):
            for k in range(24):
                a, b = ring[k * len(ring) // 24], ring[(k * len(ring) // 24 + 1) % len(ring)]
                t = rng.random()
                x, y, z = self.at(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.04)
                r = rng.uniform(0.07, 0.14)
                m.paint('Plain', mix('d9d4c8', 'b7b0a2', rng.random()))
                foot = [(x + math.cos(q) * r * rng.uniform(0.8, 1.2), y, z + math.sin(q) * r * rng.uniform(0.8, 1.2)) for q in (j * math.pi * 2 / 5 for j in range(5))]
                peak = (x + rng.uniform(-0.02, 0.02), y + r * 0.9, z)
                for p, q in zip(foot, foot[1:] + foot[:1]):
                    m.towards([p, q, peak], (p[0] + q[0] - 2 * x, 0.6, p[2] + q[2] - 2 * z), None, [0.75, 0.75, 1.1])


def garden(scene, quarter):
    """Everything on the plot, and the verge in front of it."""
    g = Grounds(scene)
    g.mound()
    g.surfaces()
    g.fence()
    g.hedge()
    g.plants()
    g.bin(-4.45, 8.45, 1.02, '5b7d63')
    # The silver estate car stands with its nose to the garage.
    x, z = world(-2.35, 2.2)
    quarter.park(x, z, AXES.facing + math.pi, random.Random('okrzei 35'), 'car_estate', 'cdd1d4')
    for kind, x, z, size in (('oak', 486.3, 82.0, 1.35), ('ash', 484.6, 75.6, 1.0), ('rust', 479.2, 77.6, 0.62)):          # the trees of the garden behind the house
        scene.plant(kind, x, z, size, 0.4, crowded=True)
    overhead(scene)


def overhead(scene):
    """The power line that comes across the street to the gate, and the one along ul. Podleska from which the house is fed."""
    def pole(kind, x, z, face):
        scene.put(kind, x, z, math.atan2(*face))
        scene.taken.add(Point(x, z).buffer(0.3))
        return x, scene.land.height(x, z) + (8.7 if kind == 'pole_concrete' else 8.5), z

    def wires(a, b, count, sag):
        n = math.dist((a[0], a[2]), (b[0], b[2]))
        ox, oz = -(b[2] - a[2]) / n, (b[0] - a[0]) / n
        for k in range(count):
            q = (k - (count - 1) / 2) * 0.38
            scene.wires.append(('Okrzei', [(a[0] + ox * q + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 4 * sag * t * (1 - t), a[2] + oz * q + (b[2] - a[2]) * t) for t in (0, 0.2, 0.4, 0.6, 0.8, 1)]))
    outside = -INTO[0], -INTO[1]
    ux, uz = ((HEDGE.coords[1][k] - HEDGE.coords[0][k]) / HEDGE.length for k in (0, 1))
    podleska = uz, -ux
    gate = pole('pole_concrete', *street(SECOND[1] - 0.25, FENCE - 0.85), outside)
    corner = pole('pole_wood', *street(CORNER - 1.6, FENCE - 1.3), outside)
    hedge = pole('pole_concrete', 472.25, 76.0, podleska)
    # The poles on the other side of the street belong to okrzei.py.
    across = [(x, scene.land.height(x, z) + up, z) for x, z, up in ((450.55, 102.48, 8.7), (477.53, 123.18, 8.5))]
    wires(gate, across[0], 2, 0.4)
    wires(gate, across[1], 2, 0.3)
    wires(corner, across[0], 2, 0.2)
    wires(corner, hedge, 4, 0.35)
    x, z = world(LEFT - 0.2, BACK + 0.15)
    wires(hedge, (x, LEVEL + 4.8, z), 3, 0.15)
