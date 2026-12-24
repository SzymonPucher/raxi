"""ul. Dąbrowskiego 16/3: a white house in a terrace, with its front garden and the copper car in the drive.

Measured in Street View (September 2026) and in the state aerial photo. Its rear cannot be seen from any street, so
the windows there are a guess; roof, terrace and lawn are as in the aerial photo.

Places in the garden are given as (e, f): metres east of the inner corner of the front, and metres in front of its
eastern wall.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring, unary_union

import kit
from garden import Axes, Garden
from houses import look, main_wall
from letters import put as letter
from mesh import mix
from openings import BLIND, CURTAIN_RIGHT, DARK, DEEP, NET, Pierced

WHITE = 'Plain:f1f2f4'
FRAME, SILL, EDGE = '452b23', '2b2424', '3b2826'
TURN = math.radians(11.0)
AXES = Axes((874.0, 333.3), (math.cos(TURN), math.sin(TURN)), (math.sin(TURN), -math.cos(TURN)))
world, area = AXES.world, AXES.area
STREET = (math.sin(TURN), 0.0, -math.cos(TURN))          # the way the front looks
# The map draws the bay 0.35 m too short, and the terrace behind the house as a part of it.
OUTLINE = [(878.97, 334.54), (874.0, 333.3), (874.21, 332.28), (870.76, 331.6), (868.58, 343.01), (876.96, 345.1)]
SHELTER = [(-3.4, 5.5), (-5.15, 5.55), (-5.15, 3.95), (-3.4, 3.95)]          # the roofed place for the bin beside the drive


# -- the house ------------------------------------------------------------------------------------------

def front(h):
    """Both walls towards the street. Heights are measured from the ground at the eastern one."""
    m, zero = h.m, h.level - 0.3
    bay, east = h.steps[:2]
    top, foot = h.roof.eaves + 0.05, h.low - 0.3
    wall = Pierced(m, bay, WHITE, 0.17, FRAME, SILL)
    wall.window(0.75, zero + 3.68, 2.95, zero + 5.28, [(0.5, BLIND), (1.0, CURTAIN_RIGHT)])
    wall.window(0.8, zero + 0.78, 3.07, zero + 2.1, [(0.26, DARK), (1.0, NET)])
    wall.build(foot, top)
    wall = Pierced(m, east, WHITE, 0.17, FRAME, SILL)
    wall.window(0.8, zero + 4.15, 2.85, zero + 4.86, [(0.52, DARK), (1.0, DEEP)])
    wall.window(3.72, zero + 3.68, 4.8, zero + 5.27, [(1.0, CURTAIN_RIGHT)])
    wall.window(0.85, zero + 1.23, 2.88, zero + 1.98, [(0.5, NET), (1.0, DARK)])
    entrance = (3.95, foot, east.length, zero + 2.5)
    wall.build(foot, top, skip=[entrance])
    for w, gaps in ((bay, [(0, bay.length)]), (east, [(0, entrance[0])])):          # a dark band at the foot of the walls
        m.paint('Plain', '2a2325')
        for a, b in gaps:
            ground = max(h.land.height(*w.at(s, 0, 0.1)[::2]) for s in (a, b))
            w.plate(m, a, foot, b, ground + 0.27, 0.012)
    porch(h, east, entrance)
    digits(h, east, zero)
    cooler(h, east, zero)


def porch(h, w, entrance):
    """The entrance stands back in a tall white recess beside the bay."""
    m, p, deep = h.m, w.at, 1.05
    s0, _, s1, top = entrance
    ground = h.land.height(*p((s0 + s1) / 2, 0, 0.2)[::2])
    floor = ground + 0.12
    m.paint(*look(WHITE))
    m.towards([p(s0, floor - 0.5, 0), p(s0, floor - 0.5, -deep), p(s0, top, -deep), p(s0, top, 0)], (w.rx, 0, w.rz), None, [0.93] * 4)
    m.towards([p(s1, floor - 0.5, 0.0), p(s1, floor - 0.5, -deep), p(s1, top, -deep), p(s1, top, 0.0)], (-w.rx, 0, -w.rz), None, [0.88] * 4)
    m.towards([p(s0, top, 0), p(s1, top, 0), p(s1, top, -deep), p(s0, top, -deep)], (0, -1, 0), None, [0.8] * 4, STREET)
    w.plate(m, s0, floor - 0.3, s1, top, -deep, [0.82] * 4)
    m.paint('Slabs', 'b9bfc2')
    w.block(m, s0, ground - 0.3, s1, floor, -deep, 0.02, 'blr')
    # The door: dark wood with a narrow pane, a light above it.
    a, b, y = s0 + 0.12, s1 - 0.12, floor + 0.02
    m.paint('Plain', FRAME)
    w.block(m, a - 0.05, y, b + 0.05, y + 2.14, -deep, -deep + 0.05, 'bd')
    m.paint('Boards', '5b3a2d')
    w.plate(m, a, y, b, y + 2.08, -deep + 0.055)
    m.paint('Pane', '4a5963')
    w.plate(m, b - 0.32, y + 0.45, b - 0.16, y + 1.9, -deep + 0.062)
    with m.seen('near'):
        m.paint('Plain', 'b9bdbf')
        w.block(m, a + 0.07, y + 0.85, a + 0.1, y + 1.35, -deep + 0.055, -deep + 0.1, 'b')
        m.paint('Plain', 'f4f2ea')
        w.block(m, (a + b) / 2 - 0.1, y + 2.2, (a + b) / 2 + 0.1, y + 2.32, -deep, -deep + 0.08, 'b')


def digits(h, w, zero):
    """The house number in black figures: 16, and below it to the right a 3."""
    m = h.m
    with m.seen('mid'):
        m.paint('Plain', '1f2022')
        for text, s, y in (('16', 3.33, zero + 2.32), ('3', 3.53, zero + 2.12)):
            letter(m, text, 0.19, w.at(s, y, 0.012), (w.rx, 0, w.rz), (0, 1, 0), 0.2, gap=0.1)


def cooler(h, w, zero):
    """The outer unit of the air conditioning below the small window, on it a white wire shelf."""
    m = h.m
    with m.seen('mid'):
        m.paint('Plain', 'e4e6e5')
        w.block(m, 1.12, zero + 0.42, 1.92, zero + 0.97, 0.06, 0.36, 'd')
        m.paint('Plain', '2e3338')
        c = [(1.42 + math.cos(k * math.pi / 5) * 0.21, zero + 0.69 + math.sin(k * math.pi / 5) * 0.21) for k in range(10)]
        m.face([w.at(s, y, 0.365) for s, y in c])
        m.paint('Plain', 'c9cccb')
        for k in range(3):
            w.plate(m, 1.2, zero + 0.6 + k * 0.09, 1.64, zero + 0.612 + k * 0.09, 0.37)
        m.paint('Plain', 'eceeed')
        for y in (zero + 1.12, zero + 1.0):
            m.tube(w.at(0.5, y, 0.4), w.at(1.9, y, 0.4), 0.011, 4)
        for s in (0.5, 0.97, 1.43, 1.9):
            m.tube(w.at(s, zero + 1.12, 0.0), w.at(s, zero + 1.12, 0.4), 0.009, 3)
            m.tube(w.at(s, zero + 1.0, 0.4), w.at(s, zero + 1.12, 0.4), 0.009, 3)


def rear(h):
    """The side to the garden: a wide door to the terrace, windows above it, and the ends of the party walls."""
    w, m, zero = main_wall(h, 'back'), h.m, h.level - 0.3
    foot, top = h.low - 0.3, h.roof.eaves + 0.05
    wall = Pierced(m, w, WHITE, 0.17, FRAME, SILL)
    n = w.length
    wall.window(0.9, zero + 0.3, 3.5, zero + 2.45, [(0.5, NET), (1.0, DEEP)], sill=False)
    wall.window(n - 2.9, zero + 1.0, n - 1.2, zero + 2.45, [(0.5, DARK), (1.0, NET)])
    for s in (1.1, n - 3.2):
        wall.window(s, zero + 3.75, s + 2.0, zero + 5.25, [(0.5, NET), (1.0, CURTAIN_RIGHT)])
    wall.build(foot, top)
    m.paint(*look(WHITE))
    for s, wide in ((0.0, 0.22), (n - 0.22, 0.22)):
        ground = h.land.height(*w.at(s, 0, 0.8)[::2])
        w.block(m, s, ground - 0.4, s + wide, ground + 2.4, 0, 1.7, 'b')
    m.paint('Plain', EDGE)
    for s in (0.0, n - 0.22):
        ground = h.land.height(*w.at(s, 0, 0.8)[::2])
        w.block(m, s - 0.03, ground + 2.4, s + 0.25, ground + 2.45, 0, 1.74, 'bd')


def roof(h):
    """What stands on the felt: the wide metal edge, four rows of solar panels, chimneys and pipes."""
    m, y = h.m, h.roof.eaves + 0.1
    rim = h.poly.buffer(0.1, join_style='mitre', mitre_limit=2.5)
    m.paint('Plain', '7c4c45')
    m.flat(rim.difference(rim.buffer(-0.36, join_style='mitre', mitre_limit=2.5)), y + 0.02)
    # Rows of panels: the western end of the lower edge, how many panels, in the aerial photo.
    ux, uz = math.cos(TURN), math.sin(TURN)
    for x, z, count in ((873.62, 335.55, 4), (873.2, 338.0, 4), (869.65, 339.98, 8), (869.45, 342.62, 8)):
        wide, deep, low, high = count * 0.885, 1.06, y + 0.12, y + 0.42
        a, b = (x, z), (x + ux * wide, z + uz * wide)          # the lower edge looks south
        c, d = (b[0] + uz * deep, b[1] - ux * deep), (a[0] + uz * deep, a[1] - ux * deep)
        m.paint('Solar', '39485c')
        m.face([(a[0], low, a[1]), (b[0], low, b[1]), (c[0], high, c[1]), (d[0], high, d[1])], [(0, 1), (count / 2, 1), (count / 2, 0), (0, 0)])
        m.paint('Plain', '6f777d')
        m.towards([(d[0], y, d[1]), (c[0], y, c[1]), (c[0], high, c[1]), (d[0], high, d[1])], (uz, 0, -ux), None, [0.5, 0.5, 0.8, 0.8])
        for (px, pz), (qx, qz), k in ((a, d, -1), (b, c, 1)):
            m.towards([(px, y, pz), (qx, y, qz), (qx, high, qz), (px, low, pz)], (ux * k, 0, uz * k))
    for x, z, wide, deep, high in ((877.75, 336.75, 0.32, 0.5, 0.75), (872.6, 337.95, 0.3, 0.3, 0.85)):
        m.place(x, y, z, -TURN)
        m.paint('Brick', '9c5a45')
        m.box(-wide, 0, -deep, wide, high, deep)
        m.paint('Concrete', 'b9b7b0')
        m.box(-wide - 0.05, high, -deep - 0.05, wide + 0.05, high + 0.08, deep + 0.05)
        m.paint('Plain', 'c4c7c7')
        m.tube((0, high, 0), (0, high + 0.3, 0), 0.1, 6, cap=True)
        m.place()
    m.paint('Plain', 'bfc3c4')
    m.tube((869.95, y, 338.4), (869.95, y + 1.6, 338.4), 0.08, 6)
    m.tube((869.95, y + 1.6, 338.4), (869.95, y + 1.78, 338.4), 0.16, 6, 0.05, cap=True)
    m.tube((875.6, y, 334.45), (875.6, y + 0.35, 334.45), 0.06, 5, cap=True)


def description(unit):
    """How houses.py builds it. Its walls to the street and to the garden are drawn above."""
    return {**unit('16/3', 'f1f2f4', 'none', storey=2.85, raised=None, knee=0.53, fronts=('', ''), side='', back='', skip_walls=('front', 'back'), plinth_look='Plain:2a2325',
                   edge=EDGE, edge_height=0.1, over=0.08, roof_look='Felt:8b9ca4', hatch=False, chimneys=0, drive='none', path='none', border=0, plants='', canopy=None),
            'extras': [front, rear, roof]}


# -- the garden in front ----------------------------------------------------------------------------------

BRICK, WHITE_BRICK, ORANGE_BRICK = 'Brick:96776a', 'Brick:d3d6d6', 'Brick:b46a50'
BED = [(0.95, 5.62), (1.4, 5.0), (1.75, 4.55), (2.05, 4.15), (2.0, 3.0), (2.12, 1.9), (2.5, 1.0), (2.62, 0.0), (5.05, 0.0), (5.05, 5.9), (3.5, 5.86)]
WEST, EAST = -5.2, 9.05          # how far the ground is laid out: from the shelter for the bin to the path of number 16/4
NEXT_DRIVE = [(4.95, 9.5), (4.95, 6.0), (5.05, 5.9), (5.05, -0.2), (8.3, -0.3), (8.05, 5.0), (7.95, 9.5)]
NEXT_PATH = [(8.05, 9.5), (8.12, 5.0), (8.85, 1.8), (8.85, -1.2), (10.4, -1.3), (10.0, 0.6), (9.05, 5.0), (9.05, 9.5)]


def kerb(e):
    """The real kerb runs closer to the houses than the edge of the road in the game."""
    return 6.07 + 0.045 * e


class FrontGarden(Garden):
    """The ground between the house and the street."""

    def __init__(self, scene):
        house = area((-9, 1.05), (-3.45, 1.05), (-3.45, 3.95), (-9, 3.95))
        ground = area((WEST, -0.05), (5.05, -0.05), (5.05, -1.3), (10.4, -1.3), (EAST, 9.5), (WEST, 9.5))
        super().__init__(scene, 'Dąbrowskiego 16/3', AXES, ground.difference(unary_union([scene.land.carriageway, house, next_door(scene)])))

    # -- what lies on the ground --------------------------------------------------------------------

    def surfaces(self):
        slab, edge = 'Slabs:7e8a95', 'Plain:4c5862'
        self.lay('Asphalt:918f8a', *[(e, kerb(e) + 0.02) for e in (WEST - 1, EAST + 1)], (EAST + 1, 9.5), (WEST - 1, 9.5))          # the road as far as the real kerb
        self.lay('Pavers:c9ced0', (-0.28, 5.62), (0.85, 5.62), (0.85, 5.92), (-0.28, 5.92))          # a row of small stones across the path
        self.lay('Plain:565e63', (-0.32, 0), (-0.27, 0), (-0.27, 9.5), (-0.32, 9.5))
        self.lay('Slabs:c6cbce', (-0.27, -0.1), (0.85, -0.1), (0.85, 9.5), (-0.27, 9.5))
        self.lay(edge, (-0.8, 1.0), (-0.65, 1.0), (-0.65, 9.5), (-0.8, 9.5))
        self.lay(slab, (-3.45, 1.0), (-0.8, 1.0), (-0.8, 9.5), (-3.45, 9.5))
        self.lay('Slabs:8f9698', (-5.2, 3.9), (-3.45, 3.9), (-3.45, 9.5), (-5.2, 9.5))          # the floor of the bin shelter
        self.lay('Slabs:a3a8aa', (3.81, 4.7), (4.61, 4.7), (4.61, 5.95), (3.81, 5.95))
        self.lay('Pavers:8b8480', *NEXT_DRIVE)
        self.lay('Slabs:9aa2a8', *NEXT_PATH)
        self.lay('Soil:6b5d50', (0.95, 5.62), (1.4, 5.0), (1.75, 4.55), (2.05, 4.15), (2.05, 3.7), (3.55, 3.7), (3.55, 5.9))
        self.lay('Foliage:4c5f38', *BED)
        self.lay('Gravel:d3dade', (WEST, -1), (5.05, -1), (5.05, 9.5), (WEST, 9.5), fine=3.4)

    def edges(self):
        """The kerb along the road and the low palisade that holds the bed."""
        m = self.m
        m.paint('Concrete', 'b6b7b1')
        for k in range(18):
            e0, e1 = WEST + (EAST - WEST) * k / 18, WEST + (EAST - WEST) * (k + 1) / 18
            high = 0.13 if 0.9 < (e0 + e1) / 2 < 4.9 else 0.09
            m.beam(self.at(e0, kerb(e0), high - 0.12), self.at(e1, kerb(e1), high - 0.12), 0.16, 0.24, True)
        a, b, rng = (0.88, 5.66), (3.55, 5.9), random.Random('palisade')
        n = 40
        with m.seen('mid'):
            m.paint('Concrete', 'ccd0ce')
            self.strip([(a[0] + 0.04, a[1] - 0.12), (b[0], b[1] - 0.12)], 0.17, 0.16)
        for k in range(n):          # half-round logs side by side
            t0, t1 = k / n, (k + 1) / n
            high, colour = 0.2 + rng.uniform(-0.006, 0.006), mix('4d2f2c', '633d38', rng.random())
            p0, p1 = ((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (t0, t1))
            m.paint('Plain', colour)
            rim = [self.at(p1[0] + (p0[0] - p1[0]) * t, p1[1] + (p0[1] - p1[1]) * t + out, 0.0) for t, out in ((0.0, 0.0), (0.3, 0.016), (0.7, 0.016), (1.0, 0.0))]
            for (x0, y0, z0), (x1, y1, z1), light in zip(rim, rim[1:], (0.72, 1.0, 0.72)):
                m.towards([(x0, y0, z0), (x1, y1, z1), (x1, y1 + high, z1), (x0, y0 + high, z0)], STREET, None, [light * 0.75, light * 0.75, light, light], STREET)
            back = [self.at(p0[0], p0[1] - 0.06, high), self.at(p1[0], p1[1] - 0.06, high)]
            m.towards([*[(x, y + high, z) for x, y, z in rim], *back], (0, 1, 0), None, [0.9] * 6)
        with m.seen('near'):
            m.paint('Boards', '4a332c')
            self.strip(BED[1:7], 0.05, 0.13)

    # -- shelters for the bins ----------------------------------------------------------------------

    def bins(self):
        # At the border to 16/4: two low brick walls, joined at the back, with two bins between them.
        for a, b in (((3.69, 5.91), (3.69, 4.5)), ((4.73, 5.91), (4.73, 4.5)), ((3.81, 4.62), (4.61, 4.62))):
            self.wall(BRICK, a, b, 0.24, 1.18)
        self.box('Concrete:a9a8a2', 3.81, 5.8, 4.61, 5.92, 0.0, 0.14)
        self.bin(4.49, 5.36, 0.86, '3f7f58')
        self.bin(4.06, 5.5, 1.0, '54413a', sticker=True)
        # Beside the drive: an orange pillar with the letter box, white pillars, and a sheet of brown metal over them.
        self.wall(ORANGE_BRICK, (-3.6, 5.5), (-3.6, 5.18), 0.33, 1.16)
        self.cap(-3.6, 5.34, 0.36, 1.16, 0.12)
        self.wall(WHITE_BRICK, (-3.92, 5.5), (-3.92, 5.2), 0.31, 1.16)
        self.wall(WHITE_BRICK, (-4.98, 5.55), (-4.98, 5.2), 0.31, 1.18)
        self.wall('Brick:7d725c', (-3.45, 4.05), (-5.12, 4.05), 0.14, 1.34)
        self.wall('Brick:7d725c', (-3.5, 5.2), (-3.5, 4.1), 0.12, 1.08)
        self.wall(WHITE_BRICK, (-5.07, 5.2), (-5.07, 4.1), 0.12, 1.1)
        m = self.m
        lie = lambda e, f, up: self.at(e, f, up)[:1] + (self.ground(-4.3, 5.2) + up,) + self.at(e, f, up)[2:]
        corners = [(-3.3, 5.62, 1.6), (-5.38, 5.68, 1.54), (-5.38, 3.85, 1.42), (-3.3, 3.85, 1.48)]
        for lift, up, colour in ((0.035, 1, '7a4a42'), (0.0, -1, '54332e')):
            m.paint('RoofSheet' if up > 0 else 'Plain', colour)
            m.towards([lie(e, f, y + lift) for e, f, y in corners], (0, up, 0))
        m.paint('Plain', '6e423b')
        for (e, f, y), (g, i, u) in zip(corners, corners[1:] + corners[:1]):
            m.beam(lie(e, f, y + 0.015), lie(g, i, u + 0.015), 0.03, 0.06)
        m.paint('Plain', '3a3f42')
        for e, f, y in ((-3.6, 5.4, 1.58), (-5.0, 5.4, 1.52), (-3.6, 4.05, 1.45), (-5.0, 4.05, 1.4)):
            m.tube(lie(e, f, 1.05), lie(e, f, y), 0.025, 4)
        self.bin(-4.45, 4.8, 1.0, '30363a')
        self.letter_box()

    def cap(self, e, f, wide, y, high):
        """The pyramid of bricks on top of a pillar."""
        m, (x, g, z), r = self.m, self.at(e, f, 0.0), wide / 2
        m.place(x, g, z, -TURN)
        m.paint('Brick', '9a5f4a')
        ring = [(-r, y, r), (r, y, r), (r, y, -r), (-r, y, -r)]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            m.face([p, q, (0, y + high, 0)])
        m.place()

    def letter_box(self):
        """Grey metal, with the number of the house in black."""
        m = self.m
        x, y, z = self.at(-3.6, 5.5, 0.0)
        right, face = (-math.cos(TURN), 0.0, -math.sin(TURN)), (math.sin(TURN), -math.cos(TURN))
        m.place(x, y, z, math.pi - TURN)
        m.paint('Plain', '8b9296')
        m.box(-0.14, 0.62, 0.0, 0.14, 0.95, 0.1, 'b')
        m.paint('Plain', 'd6dadb')
        m.box(-0.15, 0.95, 0.0, 0.15, 0.975, 0.12, 'b')
        m.place()
        with m.seen('near'):
            m.paint('Plain', '1b1c1e')
            for text, s, up in (('16', -0.1, 0.79), ('3', 0.02, 0.65)):
                origin = (x + right[0] * s + face[0] * 0.104, y + up, z + right[2] * s + face[1] * 0.104)
                letter(m, text, 0.12, origin, right, (0, 1, 0), 0.22, gap=0.1)

    # -- plants -------------------------------------------------------------------------------------

    def plants(self):
        m = self.m
        with kit.untinted(m):
            self.yew(3.85, 3.2)
            self.juniper(2.64, 4.95)
            self.rhododendron(2.95, 2.55)
            self.hydrangea(2.85, 1.0)
            self.topiary(-0.42, 1.36)
            self.cushion(1.62, 5.02, 0.55, 0.3, 0.32, '43443a', ('4f5044', '6a6456'), 34, 'heather')
            self.cushion(2.2, 5.35, 0.5, 0.2, 0.24, '43443a', ('4d5042', '665f54'), 26, 'heather2')
            self.cushion(1.95, 3.3, 0.4, 0.34, 0.5, '46603a', ('587a45', '6f9054'), 18, 'low')
            self.cushion(2.4, 1.9, 0.42, 0.36, 0.42, '4a6a3c', ('5c8046', '7a9a58'), 18, 'low2')
        self.pot(1.3, 1.85)
        self.hosta(1.32, 4.25)
        for e, f, size, tint in ((3.2, 5.5, 0.4, '9fb488'), (2.75, 5.62, 0.34, 'a3b58e'), (3.35, 4.75, 0.45, '98b080'), (3.9, 1.0, 0.8, 'b4c892')):          # ivy and small shrubs
            self.grow('shrub', e, f, size, tint, 0.6, yaw=e * 7)
        # Virginia creeper on the shelter beside the drive: it covers the side towards the car and hangs down over the pillars.
        rng = random.Random('creeper')
        green, turning, red = ['7c9058', '6e8450', '8a9a62', '64784a'], ['7a8456', '8a7a58', '6e7e50', '94705a'], ['b8785a', 'a8604a', 'b08a5c']
        self.leaves([(-3.36, f, y) for f in (4.0, 4.3, 4.6, 4.9, 5.1) for y in (0.2, 0.48, 0.76, 1.04, 1.32)], turning, 0.62, 'side', (1, 0))
        # Further on it covers a low fence up to the house.
        self.wall('Foliage:46603a', (-3.72, 4.0), (-3.72, 1.25), 0.3, 1.12, shades=(0.5, 1.0))
        self.leaves([(-3.54, 1.35 + 0.3 * k, y) for k in range(9) for y in (0.22, 0.55, 0.9)], [*green, turning[1]], 0.6, 'fence', (1, 0))
        self.leaves([(-3.72 + rng.uniform(-0.1, 0.1), 1.4 + 0.35 * k, 1.16) for k in range(8)], green, 0.6, 'top', (0.4, 1))
        hang = [(-3.7 + rng.uniform(-0.1, 0.1) * (0.4 + y), 5.57, y) for y in (0.2, 0.42, 0.64, 0.86, 1.08, 1.3, 1.48)]
        hang += [(-3.95, 5.58, y) for y in (0.98, 1.16, 1.34, 1.5)] + [(-3.48, 5.56, y) for y in (1.14, 1.32, 1.48)] + [(-4.16, 5.55, 1.42), (-4.12, 5.5, 1.2)]
        self.leaves(hang, green, 0.5, 'hang')
        self.leaves([(-5.0, 5.57, 1.28), (-5.18, 5.55, 1.1), (-5.12, 5.58, 1.46), (-5.22, 5.56, 0.8)], [*green, red[0]], 0.5, 'corner')
        self.leaves([(-4.72, 5.5, 1.3), (-4.75, 5.52, 1.06), (-4.77, 5.52, 0.84)], [red[0], *turning], 0.42, 'inner')
        self.party_wall(rng, green, turning)

    def party_wall(self, rng, green, turning):
        """One strand climbs up between the white house and number 16/2."""
        self.leaves([(-3.5 + rng.uniform(-0.05, 0.05), 1.09, 0.3 + 0.155 * k) for k in range(34)], [*green[1:], *turning], 0.27, 'party')

    def overgrown(self, line):
        """The creeper goes on over the picket fence of number 16/2, highest beside the shelter and red in places."""
        m, rng = self.m, random.Random('overgrown')
        green, red = ['7c9058', '6e8450', '8a9a62', '64784a', '93a068'], ['b8785a', 'b0604a', 'c0905c']
        dx, dz = (line.coords[-1][k] - line.coords[0][k] for k in (0, 1))
        ux, uz = dx / line.length, dz / line.length
        nx, nz = (-uz, ux) if -uz * math.sin(TURN) - ux * math.cos(TURN) > 0 else (uz, -ux)          # towards the street
        reach = min(2.9, line.length)
        with kit.untinted(m):
            for k in range(3):          # what lies behind the leaves is dark
                t = (k + 0.5) / 3
                p, high = line.interpolate(t * reach * 0.5), 1.6 - 0.7 * t
                m.place(p.x, self.land.height(p.x, p.y), p.y, math.atan2(nx, nz))
                kit.body(m, (0, high * 0.5, 0), (0.5, high * 0.5, 0.2), '3a4c2c', f'overgrown{k}', 7, 4, 0.2, 0.4, 0.9, far=(5, 3), foot=0.0)
            m.place()
        for k in range(46):
            t = rng.random() ** 1.6
            p, top = line.interpolate(t * reach), 1.72 - 0.85 * t
            y = top * rng.uniform(0.08, 1.02) ** (1 + t)          # further along only the foot of the fence is covered
            out, swing = 0.2 + rng.uniform(0, 0.1) if y < top * 0.85 else rng.uniform(-0.15, 0.15), rng.uniform(-0.5, 0.5)
            m.paint('VineLeaves', rng.choice(red if 0.25 < t < 0.75 and 0.35 < y < 1.0 and rng.random() < 0.6 else green))
            right = (nz * math.cos(swing) + nx * math.sin(swing), -nx * math.cos(swing) + nz * math.sin(swing))
            m.tuft((p.x + nx * out, self.land.height(p.x, p.y) + y, p.y + nz * out), right, rng.uniform(0.52, 0.72), -0.75 * math.pi + rng.uniform(-0.4, 0.4), 0.72 + 0.35 * y / top)

    def yew(self, e, f):
        """A broad yew with red berries and long shoots on top; it leans over the wall in front of it."""
        m, (x, y, z), rng = self.m, self.at(e, f, 0.0), random.Random('yew')
        m.place(x, y, z, -TURN)
        dark, light = '30502d', '547a46'
        for k, (cx, cy, cz, wide, high, deep, count) in enumerate(((-0.55, 1.8, 0.1, 1.15, 1.5, 1.2, 190), (0.6, 1.68, -0.05, 1.1, 1.46, 1.15, 170), (0.15, 1.5, -0.65, 0.95, 0.95, 0.9, 60))):
            kit.body(m, (cx, cy, cz), (wide * 0.86, high * 0.9, deep * 0.86), '2a4026', f'yew{k}', 9, 6, 0.12, 0.45, 0.95, far=(6, 4))
            kit.feathers(m, kit.round_spots((cx, cy, cz), (wide, high, deep), count, f'yew{k}', -0.97), 0.21, f'yew{k}', (dark, light), 0.4, 0.55, 1.1)
        for k in range(22):          # long shoots
            a, r = k * 2.4, 1.15 * math.sqrt((k + 0.5) / 22)
            sx, sz, tall = math.sin(a) * r * 1.3, math.cos(a) * r * 0.8, rng.uniform(0.26, 0.46)
            m.paint('Spray', mix('426338', '64894f', rng.random()))
            m.card((sx, 3.05 - r * r * 0.35 + tall * 0.7, sz), (math.cos(a) * tall * 0.55, 0, math.sin(a) * tall * 0.55), (sx * 0.12, tall, sz * 0.12), (0, 0.6, 0.8))
        with m.seen('mid'):
            m.paint('Bark', '4f3d33')
            for bx, bz in ((-0.3, 0.1), (0.25, 0.0), (0.05, -0.25)):
                m.tube((bx * 0.5, -0.1, bz), (bx * 1.6, 1.0, bz * 1.5), 0.07, 5, 0.04)
        with m.seen('near'):
            m.paint('Plain', 'b0382c')
            for k in range(40):          # berries
                a, t = rng.uniform(0, 6.28), rng.uniform(-0.5, 0.5)
                r = math.sqrt(1 - t * t)
                p = (math.sin(a) * r * 1.72, 1.8 + t * 1.5, math.cos(a) * r * 1.3)
                m.face([kit_add(p, q) for q in ((-0.018, -0.018, 0.02), (0.018, -0.018, 0.02), (0.0, 0.02, 0.0))])
                m.face([kit_add(p, q) for q in ((0.018, -0.018, -0.02), (-0.018, -0.018, -0.02), (0.0, 0.02, 0.0))])
        m.place()

    def juniper(self, e, f):
        """An old blue juniper with several bare stems. Its crown lies in flat layers and reaches towards the drive."""
        m, (x, y, z), rng = self.m, self.at(e, f, 0.0), random.Random('juniper')
        m.place(x, y, z, -TURN)
        crowns = ((-1.25, 1.38, -0.1, 0.55, 0.36), (-0.75, 1.72, 0.12, 0.66, 0.42), (-0.2, 1.98, 0.0, 0.62, 0.4), (0.14, 1.55, -0.12, 0.5, 0.42), (-0.7, 1.28, 0.3, 0.5, 0.32), (-0.35, 1.45, -0.45, 0.52, 0.36))
        with m.seen('mid'):
            m.paint('Bark', '584a42')
            for k, (cx, cy, cz, _, _) in enumerate(crowns):
                tx, tz, r = 0.09 * math.sin(k * 1.9), 0.08 * math.cos(k * 1.9), 0.052 - 0.004 * k
                bend = (tx + cx * 0.22, 0.72 + 0.05 * k, tz + cz * 0.2)
                m.tube((tx, -0.1, tz), bend, r, 5, r * 0.8)
                m.tube(bend, (cx * 0.85, cy - 0.05, cz * 0.85), r * 0.8, 4, r * 0.35)
            for k in range(12):          # thin bare twigs below the crown
                a = rng.uniform(0, 6.28)
                m.tube((rng.uniform(-0.3, 0.1), rng.uniform(0.6, 1.0), rng.uniform(-0.1, 0.1)), (math.sin(a) * 0.7 - 0.45, rng.uniform(1.15, 1.45), math.cos(a) * 0.5), 0.01, 3)
        for k, (cx, cy, cz, wide, high) in enumerate(crowns):
            kit.body(m, (cx, cy, cz), (wide * 0.84, high * 0.82, wide * 0.74), '344c4d', f'juniper{k}', 7, 4, 0.22, 0.5, 0.95, far=(5, 3))
            kit.feathers(m, kit.round_spots((cx, cy, cz), (wide, high, wide * 0.86), 48, f'juniper{k}', -0.9), 0.15, f'juniper{k}', ('48696b', '7a9b98'), 0.4, 0.6, 1.1)
        m.place()

    def tall_thuja(self, x, z):
        """The tall slender thuja of number 16/2 right beside the shelter."""
        m = self.m
        profile = [(0.0, 0.5), (1.25, 0.6), (1.75, 0.88), (2.8, 0.95), (4.3, 0.8), (5.7, 0.54), (6.7, 0.28), (7.4, 0.0)]          # its foot is cut back beside the shelter
        m.place(x, self.land.height(x, z), z, 0.4)
        with m.seen('mid'):
            kit.spire(m, [(y, r * 0.93) for y, r in profile], '344f28', 'thuja', 11, 0.07, 0.5, 1.0)
        with m.seen('far'):
            kit.spire(m, [profile[0], profile[3], profile[5], profile[7]], '3f5f35', 'thuja', 6, 0.04)
        kit.feathers(m, kit.column_spots(profile, 260, 'thuja'), 0.24, 'thuja', ('3f602f', '688b45'), 0.72, 0.6, 1.12)
        m.place()

    def rhododendron(self, e, f):
        x, y, z = self.at(e, f, 0.0)
        self.m.place(x, y, z, 0.7)
        kit.body(self.m, (0, 0.85, 0), (0.95, 0.95, 0.85), '3f5f35', 'rhododendron', 9, 5, 0.16, 0.4, 1.1, far=(5, 3), foot=0.0)
        kit.twigs(self.m, 'FruitLeaves', '56804a', (0, 0.88, 0), (0.98, 0.95, 0.88), 26, 0.4, 'rhododendron', low=-0.6)
        self.m.place()

    def hydrangea(self, e, f):
        """Its large flowers have dried to a dusty pink."""
        m, (x, y, z), rng = self.m, self.at(e, f, 0.0), random.Random('hydrangea')
        m.place(x, y, z, 0.2)
        kit.body(m, (0, 0.5, 0), (0.7, 0.5, 0.55), '4f7040', 'hydrangea', 8, 4, 0.18, 0.45, 1.1, far=None, foot=0.0)
        kit.twigs(m, 'FruitLeaves', '628a4c', (0, 0.52, 0), (0.72, 0.52, 0.58), 14, 0.36, 'hydrangea', low=-0.4)
        for k in range(13):
            a, r = k * 2.4, 0.66 * math.sqrt((k + 0.5) / 13)
            c = (math.sin(a) * r, 1.13 - r * 0.35 + rng.uniform(-0.06, 0.12), math.cos(a) * r * 0.8)
            colour = mix('b98b82', '8f8a62', rng.uniform(0, 0.6))
            with m.seen('mid'):
                kit.hull(m, c, (0.085, 0.125, 0.085), colour, f'head{k}', 6, 4, 0.12, 0.7, 1.15, 0.45, 'Foliage')
            m.paint('Blossoms', mix(colour, 'd8b0a6', 0.4))
            m.card(c, (0.13 * math.cos(a), 0, -0.13 * math.sin(a)), (0, 0.16, 0), (0, 0.5, 0.85))
        m.place()

    def topiary(self, e, f):
        """Three clipped balls on one stem, in a pot beside the entrance."""
        m, (x, y, z) = self.m, self.at(e, f, 0.0)
        m.place(x, y, z, 0.0)
        with m.seen('mid'):
            m.paint('Plain', '4a4f55')
            m.tube((0, 0.05, 0), (0, 0.42, 0), 0.15, 8, 0.2)
            m.paint('Soil', '4d4238')
            m.face([(math.sin(a) * 0.19, 0.4, math.cos(a) * 0.19) for a in (k * math.pi / 4 for k in range(8))])
            m.paint('Bark', '5a4838')
            m.tube((0, 0.3, 0), (0.02, 1.85, 0), 0.022, 5, 0.014)
        for k, (cx, cy, r, high) in enumerate(((0.04, 1.31, 0.24, 0.17), (-0.02, 1.6, 0.2, 0.14), (0.02, 1.91, 0.15, 0.2))):
            kit.body(m, (cx, cy, 0), (r, high, r), '3f6231', f'topiary{k}', 9, 5, 0.09, 0.5, 1.15, far=None)
            kit.twigs(m, 'Thuja', '4f7638', (cx, cy, 0), (r * 0.95, high * 0.95, r * 0.95), 9, 0.13, f'topiary{k}', low=-0.8)
        m.place()

    def pot(self, e, f):
        """A barrel of dark blue glaze with red begonias and yellow creeping Jenny."""
        m, (x, y, z), rng = self.m, self.at(e, f, 0.07), random.Random('pot')
        m.place(x, y, z, 0.4)
        with m.seen('mid'):
            m.paint('Plain', '39485a')
            profile = [(0.19, 0.0), (0.245, 0.17), (0.255, 0.33), (0.235, 0.46), (0.25, 0.5)]
            for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
                m.tube((0, y0, 0), (0, y1, 0), r0, 12, r1)
            m.paint('Soil', '4a4038')
            m.face([(math.sin(a) * 0.24, 0.47, math.cos(a) * 0.24) for a in (k * math.pi / 5 for k in range(10))])
        with kit.untinted(m):
            kit.body(m, (0, 0.62, 0), (0.36, 0.2, 0.36), '44662f', 'pot', 9, 4, 0.16, 0.5, 1.1, far=None)
            kit.twigs(m, 'FruitLeaves', '5a8040', (0, 0.62, 0), (0.38, 0.22, 0.38), 14, 0.2, 'pot', low=-0.5)
        for k in range(22):
            a, r = k * 2.4, 0.4 * math.sqrt((k + 0.5) / 22)
            c = (math.sin(a) * r, 0.86 - r * 0.32 + rng.uniform(-0.03, 0.06), math.cos(a) * r)
            with m.seen('near'):
                kit_blossom(m, c, 0.05, mix('e23a22', 'ff6a3a', rng.random()), a)
        m.paint('Blossoms', 'e0402a')
        for a in (0.2, 1.4, 2.6, 3.7, 5.0):
            m.card((math.sin(a) * 0.2, 0.84, math.cos(a) * 0.2), (math.cos(a) * 0.2, 0, -math.sin(a) * 0.2), (math.sin(a) * 0.1, 0.14, math.cos(a) * 0.1), (0, 0.7, 0.7))
        m.paint('BirchLeaves', 'd2c04a')
        for a in (0.9, 1.6, 2.3, 3.4, 5.6):
            m.card((math.sin(a) * 0.3, 0.46, math.cos(a) * 0.3), (math.cos(a) * 0.15, 0, -math.sin(a) * 0.15), (math.sin(a) * 0.04, 0.15, math.cos(a) * 0.04), (math.sin(a), 0.3, math.cos(a)))
        m.place()

    def hosta(self, e, f):
        """Broad green leaves with white margins, arching out from the middle."""
        m, (x, y, z), rng = self.m, self.at(e, f, 0.07), random.Random('hosta')
        m.place(x, y, z, 0.0)
        for k in range(34):
            t = (k + 0.5) / 34          # from the outer, lower leaves to the inner, upright ones
            a = k * 2.39996
            reach, high, long, wide = 0.5 * (1 - t * 0.75), 0.14 + 0.32 * t, rng.uniform(0.2, 0.26), rng.uniform(0.08, 0.105)
            d, s = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
            tip = 0.55 - 0.9 * t

            def leaf(u, v, lift):          # u runs along the leaf, v across it; its edges turn up and its tip hangs
                r = reach - long / 2 + u * long
                return d[0] * r + s[0] * v * wide, high - tip * u * u * long + abs(v) * 0.03 + lift, d[1] * r + s[1] * v * wide
            rim = [(0.0, 0.0), (0.22, 0.75), (0.5, 1.0), (0.8, 0.62), (1.0, 0.0)]
            light = 0.72 + 0.4 * t + rng.uniform(-0.06, 0.06)
            for size, lift, colour in ((1.0, 0.0, 'c4cfa0'), (0.86, 0.006, mix('4a7a3e', '6f9a50', rng.random()))):
                if size < 1 or t > 0.2:
                    m.paint('Plain', colour)
                    for side in (-1, 1):
                        edge = [leaf(0.5 + (u - 0.5) * size, v * side * size, lift) for u, v in rim]
                        m.towards(edge, (0, 1, 0), None, [light * 0.8, light, light, light, light * 0.95])
        m.place()
        with m.seen('mid'), kit.untinted(m):
            m.place(x, y - 0.05, z)
            kit.hull(m, (0, 0.12, 0), (0.34, 0.22, 0.34), '3d5c34', 'hosta', 8, 3, 0.1, 0.4, 0.9, foot=0.0)
            m.place()


def kit_add(p, q):
    return p[0] + q[0], p[1] + q[1], p[2] + q[2]


def kit_blossom(m, c, r, colour, turn):
    """A small flower: a flat dome of six petals."""
    m.paint('Plain', colour)
    ring = [(c[0] + math.cos(turn + k * math.pi / 3) * r, c[1] - r * 0.35, c[2] + math.sin(turn + k * math.pi / 3) * r) for k in range(6)]
    for k in range(6):
        m.towards([ring[k], ring[(k + 1) % 6], (c[0], c[1] + r * 0.35, c[2])], (0, 1, 0), None, [0.8, 1.0, 1.15])


def next_door(scene):
    """The houses on both sides, whose gardens begin at their walls."""
    return unary_union([Polygon(b['poly']) for b in scene.land.osm['buildings'] if b['id'] in ('4814cf0c', '69a6ca09')])


def garden(scene, quarter):
    """Everything in front of the house and the copper car, and beside it the drive of number 16/4 and the trees of number 16/2."""
    g = FrontGarden(scene)
    g.surfaces()
    g.edges()
    g.bins()
    g.plants()
    g.tall_thuja(*world(-4.62, 3.28))
    scene.plant('fir', 867.4, 330.9, 1.1, force=True, tint='b8c8b0')
    front = next(p.front for p in quarter.plots if p.house.id == '69a6ca09')
    corner = Point(world(-5.25, 5.4))
    s, long = front.project(corner), front.length
    g.overgrown(substring(front, s, max(0.0, s - 5.0)) if s > long / 2 else substring(front, s, min(long, s + 5.0)))
    x, z = world(*CAR)
    yaw = math.radians(170.6)
    scene.put('car_copper', x, z, yaw, lift=0.075)
    dx, dz = math.sin(yaw) * 1.85, math.cos(yaw) * 1.85
    for off in (-0.75, 0.75):
        ox, oz = math.cos(yaw) * off, -math.sin(yaw) * off
        scene.fences.boxes.append((x - dx + ox, z - dz + oz, x + dx + ox, z + dz + oz, 1.2))
    scene.taken.add(LineString([(x - dx, z - dz), (x + dx, z + dz)]).buffer(1.0))
    quarter.park(*world(6.75, 1.75), -TURN, random.Random('next door'), 'car_suv', 'b4b8bb')


CAR = (-2.42, 3.57)


def reserve(scene):
    """Keeps the fences and plants of the neighbours out of both drives and the shelter for the bin."""
    shape = unary_union([area(*SHELTER).buffer(0.12, join_style='mitre'), area((-3.95, 0.4), (0.0, 0.4), (0.0, 9.0), (-3.4, 9.0), (-3.4, 3.9), (-3.95, 3.9))])
    scene.walls.add(shape)
    scene.taken.add(unary_union([shape, area(*NEXT_DRIVE), area(*NEXT_PATH)]))
