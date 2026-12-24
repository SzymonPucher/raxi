"""The white retaining wall below the station of Mikołów, seen from the roundabout: a railing on top of it, a steel knight who stands
on a console, and a drawing of the old town on its face.

The drawing is made up, in the manner of the real one: old houses and trees in thin brown and grey lines, and the 800 years of the town.
"""
import math

import numpy as np
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Point, Polygon, box

from letters import _arc as arc
from letters import triangles

# The wall from its low western end to where ivy covers it, and the height of its upper edge.
WALL = [(-346.5, -168.8), (-340.1, -170.3), (-334.8, -175.0), (-330.7, -178.8), (-325.0, -182.1)]
CREST = (30.95, 31.95, 32.2, 32.4, 32.45)
THICK, PLASTER = 0.32, 'f3f2ed'
SEPIA, INK, LIGHT, DARK, MOSS = '7d5b47', '5f5853', 'b9a795', '6b4c3d', 'a3b57c'


class Front:
    """The side of the wall that is seen from the roundabout: s runs along it from the left, y is the height."""

    def __init__(self):
        self.line = LineString(WALL)
        self.bends = [self.line.project(Point(p)) for p in WALL]

    def crest(self, s):
        return float(np.interp(s, self.bends, CREST))

    def at(self, s, y, out=0.0):
        k = next((k for k in range(1, len(self.bends) - 1) if s < self.bends[k]), len(self.bends) - 1)
        (ax, az), (bx, bz) = WALL[k - 1], WALL[k]
        n = self.bends[k] - self.bends[k - 1]
        ux, uz, t = (bx - ax) / n, (bz - az) / n, s - self.bends[k - 1]
        return ax + ux * t - uz * out, y, az + uz * t + ux * out


def retaining_wall(q):
    m, w, land = q.scene.model('dworzec white wall'), Front(), q.land
    for s0, s1 in zip(w.bends, w.bends[1:]):
        a, b = s0 + 1e-4, s1 - 1e-4
        p, r = w.at(a, 0), w.at(b, 0)
        nx, nz = -(r[2] - p[2]) / (b - a), (r[0] - p[0]) / (b - a)
        foot = lambda s, out: land.ground.height(*w.at(s, 0, out)[::2]) - 0.25
        for out, side, shade in ((0.0, 1, 1.0), (-THICK, -1, 0.9)):
            m.paint('Plaster', PLASTER)
            ring = [w.at(a, foot(a, out), out), w.at(b, foot(b, out), out), w.at(b, w.crest(b), out), w.at(a, w.crest(a), out)]
            m.towards(ring, (nx * side, 0, nz * side), None, [0.8 * shade, 0.8 * shade, shade, shade])
        m.paint('Concrete', 'd9d7cf')
        m.towards([w.at(a, w.crest(a), 0.03), w.at(b, w.crest(b), 0.03), w.at(b, w.crest(b), -THICK - 0.03), w.at(a, w.crest(a), -THICK - 0.03)], (0, 1, 0))
        m.paint('Hoops', '26282b')
        m.pane(w.at(a, w.crest(a), -THICK / 2), w.at(b, w.crest(b), -THICK / 2), w.at(b, w.crest(b) + 0.95, -THICK / 2), w.at(a, w.crest(a) + 0.95, -THICK / 2), max(1, round((b - a) / 2.0)))
        q.scene.fences.boxes.append((*w.at(a, 0, -THICK / 2)[::2], *w.at(b, 0, -THICK / 2)[::2], 3.0))
    m.paint('Plaster', PLASTER)          # its low end
    a, b = w.at(0.0, 0, 0.0), w.at(0.0, 0, -THICK)
    low = land.ground.height(*a[::2]) - 0.25
    m.towards([(a[0], low, a[2]), (b[0], low, b[2]), (b[0], CREST[0], b[2]), (a[0], CREST[0], a[2])], (-1, 0, 0.2))
    with m.seen('mid'):
        drawing(Pen(m, w))
    knight(m, w, 15.6)


# -- the drawing ---------------------------------------------------------------------------------------

class Pen:
    """Draws on the wall. Points count from the place that `to` names: metres along the wall and above the line on which a house stands."""

    def __init__(self, m, wall):
        self.m, self.wall, self.origin = m, wall, (0.0, 0.0)

    def to(self, s, y):
        """`y` counts from 30.6 m, where the pavement meets the wall."""
        self.origin = s, 30.6 + y
        return self

    def put(self, shape, colour, out=0.02):
        """A flat patch, folded around the bends of the wall."""
        shape, w = affine_transform(shape, [1, 0, 0, 1, *self.origin]), self.wall
        self.m.paint('Plain', colour)
        for s0, s1 in zip(w.bends, w.bends[1:]):
            (ax, _, az), (bx, _, bz) = w.at(s0 + 1e-4, 0), w.at(s1 - 1e-4, 0)
            for ring in triangles(shape.intersection(box(s0, 0, s1, 99))):
                self.m.towards([w.at(min(max(s, s0 + 1e-4), s1 - 1e-4), y, out) for s, y in ring], (az - bz, 0, bx - ax))

    def line(self, *points, colour=SEPIA, wide=0.028, out=0.022):
        self.put(LineString(points).buffer(wide / 2, cap_style='flat', join_style='mitre', mitre_limit=2), colour, out)

    def patch(self, *points, colour=DARK, out=0.018):
        self.put(Polygon(points), colour, out)

    def windows(self, places, wide=0.1, high=0.19, arched=False, colour=DARK):
        """Dark panes, given by the lower left corner of each, on a thin sill."""
        for u, v in places:
            head = [(u + wide, v + high * 0.8), (u + wide / 2, v + high), (u, v + high * 0.8)] if arched else [(u + wide, v + high), (u, v + high)]
            self.patch((u, v), (u + wide, v), *head, colour=colour)
            self.line((u - 0.03, v - 0.02), (u + wide + 0.03, v - 0.02), colour=LIGHT, wide=0.018)


def drawing(pen):
    shed(pen.to(2.7, 0.0))
    water_tower(pen.to(7.75, 0.0))
    pen.to(8.95, 0.98)          # the 800 years of the town
    for u, rings in ((0.0, ((0.07, 0.085, 0.07), (0.225, 0.065, 0.065))), (0.24, ((0.145, 0.075, 0.145),)), (0.48, ((0.145, 0.075, 0.145),))):
        for v, ru, rv in rings:
            pen.line(*arc(u, v, ru, rv, 0, 360, 12), colour=INK, wide=0.022)
    for points, colour in ((arc(11.6, -0.9, 3.4, 2.1, 158, 101, 9), LIGHT), (arc(11.9, -1.1, 3.1, 2.1, 150, 112, 6), MOSS), (arc(16.6, -0.5, 1.9, 1.75, 118, 60, 7), LIGHT)):          # the hills behind
        pen.to(0, 0).line(*points, colour=colour, wide=0.03, out=0.016)
    tree(pen.to(10.35, 0.12), 1.0, 1)
    villa(pen.to(10.75, 0.3))
    tree(pen.to(16.95, 0.42), 0.95, -1)
    town(pen.to(17.35, 0.5))


def shed(pen):
    """A long old shed whose gable looks to the left."""
    pen.line((0, 0), (0, 0.42), (0.45, 0.7), (0.98, 0.42), (0.98, 0))
    pen.line((-0.08, 0.38), (0.45, 0.72), (3.95, 0.66), (4.5, 0.35), (0.98, 0.42), (0.45, 0.72), wide=0.034)
    pen.line((4.44, 0.35), (4.44, 0.02), (0.98, 0.0), (-0.1, 0.0))
    for k in range(7):
        u = 0.95 + 0.5 * k
        pen.line((u, 0.69 - 0.008 * k), (u + 0.32, 0.46 - 0.008 * k), colour=LIGHT, wide=0.016)
    pen.windows([(1.14 + 0.42 * k, 0.1) for k in range(8)], 0.15, 0.2, True)
    pen.line((0.3, 0), (0.3, 0.26), (0.66, 0.26), (0.66, 0), colour=INK, wide=0.022)
    pen.line((0.48, 0), (0.48, 0.26), colour=INK, wide=0.016)
    pen.windows([(0.42, 0.42)], 0.09, 0.12, True)
    pen.line((2.9, 0.68), (2.9, 0.84), (3.06, 0.84), (3.06, 0.68), colour=INK, wide=0.022)
    for v in (-0.05, -0.1):          # rails before it
        pen.line((0.9, v), (4.9, v + 0.02), colour=INK, wide=0.014)


def water_tower(pen):
    """The tower that once filled the steam engines."""
    pen.line((-0.2, 0), (-0.15, 0.74), colour=INK)
    pen.line((0.2, 0), (0.15, 0.74), colour=INK)
    pen.line((-0.3, 0.76), (0.3, 0.76), colour=INK, wide=0.034)
    pen.line((-0.28, 0.76), (-0.31, 1.06), colour=INK)
    pen.line((0.28, 0.76), (0.31, 1.06), colour=INK)
    pen.patch((-0.4, 1.06), (0.4, 1.06), (0.05, 1.27), (-0.05, 1.27), colour='8c7d70')
    pen.line((0, 1.27), (0, 1.36), colour=INK, wide=0.02)
    for u in (-0.17, -0.06, 0.06, 0.17):
        pen.line((u, 0.79), (u * 1.08, 1.05), colour=LIGHT, wide=0.016)
    pen.windows([(-0.05, 0.2), (-0.05, 0.48)], 0.1, 0.15, True)


def villa(pen):
    """The old post with its two wings: the middle rises above both of them."""
    # A small house with a green roof at its side.
    pen.patch((-0.08, 0.42), (0.86, 0.42), (0.7, 0.62), (0.12, 0.62), colour='b9c795')
    pen.line((0, 0), (0, 0.42), (0.78, 0.42), (0.78, 0), wide=0.022)
    pen.line((-0.08, 0.42), (0.12, 0.62), (0.7, 0.62), (0.86, 0.42), colour=INK, wide=0.022)
    pen.windows([(0.14, 0.14), (0.44, 0.14)], 0.1, 0.17)
    for side in (-1, 1):          # the wings
        at = lambda *points, side=side: [(3.02 + side * u, v) for u, v in points]
        pen.line(*at((0.7, 0.5), (2.2, 0.5), (1.82, 0.86), (0.7, 0.86)), wide=0.03)
        pen.line(*at((2.14, 0.5), (2.14, 0.0), (0.7, 0.0)))
        pen.line(*at((0.7, 0.46), (2.14, 0.46)), colour=LIGHT, wide=0.018)
        for u in (0.98, 1.72):
            pen.line(*at((u, 0.8), (u + 0.12, 0.56)), colour=LIGHT, wide=0.014)
        pen.line(*at((1.16, 0.56), (1.16, 0.74), (1.06, 0.74), (1.32, 0.9), (1.58, 0.74), (1.48, 0.74), (1.48, 0.56)), wide=0.022)          # a dormer
        pen.line(*at((1.68, 0.86), (1.68, 1.0), (1.8, 1.0), (1.8, 0.86)), wide=0.022)          # a chimney
        pen.windows([(u - 0.05, 0.59) for u, _ in at((1.32, 0))], 0.1, 0.12)
        pen.windows([(u - 0.055, 0.15) for u, _ in at((0.95, 0), (1.4, 0), (1.85, 0))], 0.11, 0.2)
    pen.to(pen.origin[0] + 3.02, pen.origin[1] - 30.6)
    pen.line((-0.7, 0), (-0.7, 0.84), wide=0.034)
    pen.line((0.7, 0), (0.7, 0.84), wide=0.034)
    pen.line((-0.82, 0.8), (0, 1.17), (0.82, 0.8), wide=0.04)
    pen.line((-0.78, 0.84), (0.78, 0.84))
    pen.line((-0.7, 0.45), (0.7, 0.45), wide=0.022)
    pen.patch((-0.16, 0.92), (0.16, 0.92), (0, 1.03))
    pen.windows([(-0.46, 0.54), (-0.07, 0.54), (0.32, 0.54)], 0.14, 0.21, True)
    pen.windows([(-0.5, 0.15), (0.39, 0.15)], 0.11, 0.2)
    pen.line((-0.15, 0), (-0.15, 0.27), *arc(0, 0.27, 0.15, 0.09, 180, 0, 5), (0.15, 0), colour=INK, wide=0.022)
    pen.line((0, 0), (0, 0.34), colour=INK, wide=0.014)
    for k, v in enumerate((-0.02, -0.05, -0.08)):
        pen.line((-0.24 - 0.06 * k, v), (0.24 + 0.06 * k, v), colour=INK, wide=0.014)
    for k in range(13):          # the fence before its left wing
        pen.line((-2.2 + 0.11 * k, -0.08), (-2.2 + 0.11 * k, 0.09), colour=LIGHT, wide=0.014)
    pen.line((-2.26, 0.05), (-0.82, 0.05), colour=LIGHT, wide=0.016)
    pen.line((-3.2, -0.12), (-0.5, -0.12), (0.4, -0.16), (2.9, -0.08), colour=INK, wide=0.018)


def tree(pen, size, way):
    """An old tree with bare boughs and a few leaves."""
    at = lambda *points: [(u * way * size, v * size) for u, v in points]
    pen.line(*at((0, 0), (0.04, 0.42), (0.16, 0.7), (0.42, 0.95), (0.74, 1.1)), colour=INK, wide=0.045)
    pen.line(*at((0.05, 0.45), (-0.12, 0.72), (-0.32, 0.9), (-0.4, 1.12)), colour=INK, wide=0.032)
    for points in (((0.16, 0.7), (0.14, 0.95), (0.24, 1.2)), ((0.42, 0.95), (0.46, 1.12), (0.4, 1.24)), ((-0.12, 0.72), (-0.08, 0.95), (-0.14, 1.18)), ((0.3, 0.84), (0.56, 0.82), (0.72, 0.9)), ((-0.32, 0.9), (-0.52, 0.94))):
        pen.line(*at(*points), colour=INK, wide=0.018)
    for u, v in ((0.76, 1.14), (0.26, 1.24), (-0.42, 1.16), (-0.15, 1.22), (0.5, 1.17), (0.76, 0.93), (-0.56, 0.96), (0.02, 1.06), (0.62, 1.02), (-0.28, 1.04)):
        pen.patch(*at((u - 0.07, v - 0.01), (u, v - 0.035), (u + 0.07, v + 0.02), (u, v + 0.045))[::way], colour=MOSS)


def town(pen):
    """Gabled houses around a market, with the church in their middle."""
    # A stepped gable, one side of it in shadow.
    pen.patch((0, 0), (0.16, 0.06), (0.16, 0.62), (0, 0.52), colour='8d7565')
    pen.line((0, 0), (0, 0.52), (0.16, 0.62), (0.16, 0), wide=0.022)
    pen.line((0.16, 0.62), (0.27, 0.62), (0.27, 0.72), (0.38, 0.72), (0.38, 0.82), (0.56, 0.82), (0.56, 0.72), (0.67, 0.72), (0.67, 0.62), (0.78, 0.62), (0.78, 0))
    pen.windows([(0.26, 0.38), (0.42, 0.38), (0.58, 0.38), (0.42, 0.6)], 0.09, 0.14, True)
    # A pointed one above two arches.
    pen.line((0.78, 0.7), (1.14, 1.0), (1.5, 0.7), (0.78, 0.7), wide=0.032)
    pen.line((1.5, 0.7), (1.5, 0))
    pen.windows([(0.88, 0.45), (1.09, 0.45), (1.3, 0.45)], 0.1, 0.16)
    pen.put(Point(1.14, 0.8).buffer(0.05, quad_segs=2), DARK)
    for u in (0.97, 1.31):
        pen.line((u - 0.13, 0), (u - 0.13, 0.2), *arc(u, 0.2, 0.13, 0.12, 180, 0, 5), (u + 0.13, 0), colour=INK, wide=0.02)
    # The church.
    pen.line((1.62, 0), (1.62, 0.84), (2.06, 0.84), (2.06, 0), colour=INK, wide=0.032)
    pen.patch((1.58, 0.84), (2.1, 0.84), (1.92, 0.96), (1.84, 1.2), (1.76, 0.96), colour='7a6c62')
    pen.line((1.84, 1.18), (1.84, 1.27), colour=INK, wide=0.018)
    pen.line(*arc(1.84, 0.7, 0.08, 0.08, 0, 360, 10), colour=INK, wide=0.018)
    pen.windows([(1.78, 0.4)], 0.12, 0.2, True)
    pen.line((1.62, 0.36), (2.06, 0.36), colour=LIGHT, wide=0.018)
    pen.line((2.06, 0.78), (2.78, 0.78), (2.95, 0.48), (2.06, 0.48), colour=INK)
    pen.line((2.92, 0.48), (2.92, 0), colour=INK)
    pen.windows([(2.18, 0.12), (2.42, 0.12), (2.66, 0.12)], 0.1, 0.28, True)
    for u in (2.2, 2.42, 2.64):
        pen.line((u, 0.76), (u + 0.08, 0.5), colour=LIGHT, wide=0.014)
    # A broad house with a mansard roof and two dormers.
    pen.line((3.02, 0), (3.02, 0.58), (3.86, 0.58), (3.86, 0))
    pen.line((2.96, 0.58), (3.1, 0.82), (3.24, 0.9), (3.64, 0.9), (3.78, 0.82), (3.92, 0.58), wide=0.032)
    for u in (3.27, 3.61):
        pen.line((u - 0.08, 0.62), (u - 0.08, 0.76), (u, 0.83), (u + 0.08, 0.76), (u + 0.08, 0.62), wide=0.02)
    pen.windows([(u, v) for u in (3.12, 3.39, 3.66) for v in (0.1, 0.35)], 0.1, 0.16)
    # The last one, half of its gable in shadow, and a long dark roof beside it.
    pen.patch((4.22, 0), (4.54, 0), (4.54, 0.62), (4.22, 0.98), colour='9d8676')
    pen.line((3.92, 0), (3.92, 0.64), (4.22, 0.98), (4.54, 0.62), (4.54, 0))
    pen.windows([(4.0, 0.12), (4.0, 0.4)], 0.1, 0.16)
    pen.windows([(4.34, 0.12), (4.34, 0.4)], 0.1, 0.16, colour='4b3730')
    pen.patch((4.54, 0.42), (5.6, 0.4), (5.45, 0.66), (4.6, 0.7), colour='8d7c70')
    pen.line((4.54, 0.42), (5.55, 0.4), (5.55, 0), wide=0.022)
    pen.windows([(4.68 + 0.22 * k, 0.12) for k in range(4)], 0.09, 0.16)
    pen.line((-0.2, -0.03), (5.7, -0.05), colour=INK, wide=0.02)


# -- the knight -------------------------------------------------------------------------------------------

def knight(m, w, s):
    """In plate armour, 2.4 m tall, one hand on his hip and the other on a long shield. He stands on a console in front of the wall."""
    x, y, z = w.at(s, w.crest(s), 0.0)
    (ax, _, az), (bx, _, bz) = w.at(s - 0.5, 0), w.at(s + 0.5, 0)
    m.place(x, y, z, math.atan2(az - bz, bx - ax))
    light, steel, shade, dark = 'd9dddf', 'b7bfc3', '8b959b', '4d565c'
    m.paint('Concrete', 'c9c7bf')
    m.box(-0.68, 0.0, -0.36, 0.68, 0.15, 0.42, 'd')
    m.towards([(-0.68, 0.0, 0.42), (0.68, 0.0, 0.42), (0.5, -0.36, 0.02), (-0.5, -0.36, 0.02)], (0, -0.4, 1), None, [0.75, 0.75, 0.6, 0.6])
    for side in (-1, 1):
        m.towards([(0.68 * side, 0.0, 0.42), (0.68 * side, 0.0, 0.0), (0.5 * side, -0.36, 0.0), (0.5 * side, -0.36, 0.02)], (side, 0, 0), None, [0.7] * 4)
    m.place(x, y + 0.15, z, math.atan2(az - bz, bx - ax))

    def tube(colour, p, q, r, r2=None, sides=6):
        m.paint('Plain', colour)
        m.tube(p, q, r, sides, r2)
    for k in (-1, 1):          # legs
        tube(steel, (0.17 * k, 0.05, 0.02), (0.16 * k, 0.58, 0.03), 0.062, 0.088)
        tube(shade, (0.155 * k, 0.64, 0.03), (0.125 * k, 1.08, 0.0), 0.096, 0.128)
        tube(light, (0.16 * k, 0.54, 0.05), (0.155 * k, 0.7, 0.05), 0.105, 0.105)
        with m.seen('mid'):
            tube(shade, (0.17 * k, 0.05, -0.04), (0.2 * k, 0.045, 0.24), 0.06, 0.035)
    tube(shade, (0, 0.92, 0), (0, 1.24, 0), 0.265, 0.2, 8)          # a skirt of mail, the belt, the breastplate and the shoulders
    tube(dark, (0, 1.22, 0), (0, 1.29, 0), 0.212, 0.208, 8)
    tube(steel, (0, 1.28, 0), (0, 1.62, 0.01), 0.2, 0.285, 8)
    tube(light, (0, 1.62, 0.01), (0, 1.8, 0), 0.285, 0.1, 8)
    tube(dark, (0, 1.78, 0), (0, 1.88, 0), 0.088, 0.088)
    tube(steel, (0, 1.86, 0), (0, 2.04, 0), 0.118, 0.132, 8)          # the helmet
    tube(light, (0, 2.04, 0), (0, 2.2, -0.01), 0.132, 0.025, 8)
    for k in (-1, 1):          # arms
        elbow, hand = ((-0.52, 1.24, 0.06), (-0.24, 1.14, 0.22)) if k < 0 else ((0.5, 1.3, 0.1), (0.66, 1.08, 0.24))
        tube(light, (0.25 * k, 1.74, 0.0), (0.41 * k, 1.58, 0.01), 0.125, 0.11)
        tube(steel, (0.37 * k, 1.64, 0.01), elbow, 0.078, 0.068)
        tube(shade, elbow, hand, 0.074, 0.05)
    m.paint('Plain', shade)          # the cloak
    for facing, dim in ((-1, 1.0), (1, 0.7)):
        m.towards([(-0.27, 1.7, -0.13), (0.27, 1.7, -0.13), (0.36, 0.4, -0.3), (-0.42, 0.4, -0.3)], (0, 0, facing), None, [dim, dim, 0.8 * dim, 0.8 * dim])
    for k, colour in ((-1, light), (1, steel)):          # the shield: two halves that meet in a ridge
        rim = [(0.0, 0.0), (0.14, 0.2), (0.225, 0.5), (0.235, 0.86), (0.15, 1.08), (0.0, 1.14)]
        for facing in (1, -1):
            m.paint('Plain', colour if facing > 0 else dark)
            m.towards([(0.68 + u * k, 0.04 + v, (0.34 if facing > 0 else 0.32) - u * 0.45) for u, v in rim], (k * 0.4 * facing, 0, facing), None, [0.8, 0.86, 0.94, 1.02, 1.08, 1.1])
    with m.seen('mid'):
        m.paint('Plain', dark)
        m.box(-0.1, 1.95, 0.08, 0.1, 1.975, 0.145, '')          # the slit of the visor, the sword and its hilt
        m.box(0.655, 0.45, 0.35, 0.705, 0.95, 0.365, 'b')
        m.box(0.56, 0.74, 0.32, 0.8, 0.79, 0.35, 'b')
        m.beam((-0.27, 1.2, 0.16), (-0.44, 0.2, -0.16), 0.055, 0.03, True)
        tube(light, (-0.3, 1.04, 0.2), (-0.16, 1.2, 0.2), 0.022, 0.022, 4)
        tube(shade, (0.0, 2.16, -0.02), (0.02, 2.3, -0.12), 0.03, 0.06, 5)          # the plume
        tube(shade, (0.02, 2.3, -0.12), (0.06, 2.2, -0.3), 0.06, 0.015, 5)
    m.place()
