"""The railway station of Mikołów, opened in 1993: a glazed hall below a brick attic with the station's name, a tower that is cut off
at a slant, and a wing of two storeys whose brick parapets run out into sloping canopies.

Its plan was measured on the state aerial photo, its heights in two Street View pictures. In the model u runs north-east along the
front, n out of the front towards the bus station, and heights count from the ground floor of the wing, which lies half a storey
above the yard. The ground of the game falls more steeply to the south-west than the real one, so the wing stands 1.1 m lower
beside the hall than it really does. The rear is a guess: no picture shows it.
"""
import math

import shapely
from shapely.geometry import Polygon

import letters
from houses import Wall
from mesh import mix

X, Z, YAW, FLOOR = -328.9, -198.0, 0.933, 33.7
HALL = -0.5          # the floor of the hall
UP = (0.0, 1.0, 0.0)

PARAPET, FRONT, PAINTED, SIDE, RED, WHITE = 'Brick:b0705a', 'Brick:f6e8d0', 'Brick:f8f2e7', 'Brick:d3b288', 'Brick:bb6a4c', 'Concrete:e8e6df'
GREY_FELT, OLIVE_FELT, FRAME, DARK = 'Felt:8d979c', 'Felt:87877b', 'Plain:4b3b34', 'Plain:33292a'
PINK, MAROON = ('f3e8e1', 'd98d7d'), ('8e4a45', '6d3432')          # the corrugated canopies at either end
LOW, HIGH, ATTIC, TOP = 4.4, 7.75, HALL + 7.0, 12.35          # upper edges: parapets of both storeys, attic of the hall, tower


class Shell:
    """Draws in the axes of the building."""

    def __init__(self, q, m):
        self.land, self.m = q.land, m
        m.place(X, FLOOR, Z, YAW)

    def world(self, u, n):
        return self.m._point((u, 0.0, n))[::2]

    def ground(self, u, n):
        return self.land.ground.height(*self.world(u, n)) - FLOOR

    def paint(self, text, **more):
        self.m.paint(*text.split(':'), **more)

    def wall(self, left, right, top, text, foot=None):
        """A wall between two points (u, n), as seen from outside, from the ground or from `foot` up to `top`. Windows can be put on it."""
        w = Wall(right, left)
        a, b = (self.ground(*p) - 0.3 if foot is None else foot for p in (left, right))
        self.paint(text)
        dim = 0.76 if foot is None else 0.95
        self.m.quad(w.at(0, a), w.at(w.length, b), w.at(w.length, top), w.at(0, top), None, [dim, dim, 1.0, 1.0])
        return w

    def window(self, w, s, y, wide, high, text='WinB1:ffffff', sill='8f8a82'):
        self.paint(text)
        w.pane(self.m, s, y, s + wide, y + high, 0.02)
        with self.m.seen('near'):
            self.m.paint('Concrete', sill)
            w.block(self.m, s - 0.06, y - 0.07, s + wide + 0.06, y, 0.0, 0.12)

    def soffit(self, u0, n0, u1, n1, y, text=WHITE, shade=0.6):
        """An underside. It is lit like a wall, or the lawns would colour it green."""
        self.paint(text)
        self.m.face([(u0, y, n0), (u1, y, n0), (u1, y, n1), (u0, y, n1)], None, [shade] * 4, [(0.0, 0.0, 1.0)] * 4)

    def prism(self, ring, n0, n1, text, back=False, under=True):
        """Something that keeps its outline, points (u, y), all along n from n0 to its front at n1."""
        m = self.m
        self.paint(text)
        m.towards([(u, y, n1) for u, y in ring], (0, 0, 1))
        if back:
            m.towards([(u, y, n0) for u, y in ring], (0, 0, -1))
        cu, cy = sum(u for u, _ in ring) / len(ring), sum(y for _, y in ring) / len(ring)
        for (au, ay), (bu, by) in zip(ring, ring[1:] + ring[:1]):
            nu, ny = by - ay, au - bu
            if nu * ((au + bu) / 2 - cu) + ny * ((ay + by) / 2 - cy) < 0:
                nu, ny = -nu, -ny
            steep = ny / math.hypot(nu, ny)
            if steep < -0.7 and not under:
                continue
            quad = [(au, ay, n0), (au, ay, n1), (bu, by, n1), (bu, by, n0)]
            if steep < -0.3:          # an underside
                quad = quad if (n1 - n0) * (bu - au) > 0 else quad[::-1]
                m.face(quad[::-1], None, [0.68] * 4, [(0.0, 0.0, 1.0)] * 4)
            else:
                m.towards(quad, (nu, ny, 0))

    def canopy(self, top, edge, n0, n1, colours, wall):
        """A corrugated roof that slopes from the parapet, (u, y), down to its free edge, with a ceiling back to the `wall`."""
        m, (u0, y0), (u1, y1) = self.m, top, edge
        side = 1 if u1 > u0 else -1
        slope = lambda a, b: m.towards([(u1, y1, a), (u1, y1, b), (u0, y0, b), (u0, y0, a)], (side, 0.4, 0))
        count = 2 * round((n1 - n0) / 0.44)
        with m.seen('mid'):
            for k in range(count):
                m.paint('Plain', colours[k % 2])
                slope(n0 + (n1 - n0) * k / count, n0 + (n1 - n0) * (k + 1) / count)
        with m.seen('far'):
            m.paint('Plain', mix(*colours, 0.5))
            slope(n0, n1)
        m.paint('Plain', mix(colours[1], '3a2a28', 0.25))
        m.towards([(u1, y1 - 0.09, n0), (u1, y1 - 0.09, n1), (u1, y1, n1), (u1, y1, n0)], (side, 0, 0))
        u0, u1 = sorted((u1, wall))
        self.soffit(u0, n0, u1, n1, y1 - 0.09)

    def roof(self, ring, high, deep, text, rim=0.3):
        """A flat roof `deep` metres below the top of its parapet."""
        shape = Polygon(ring)
        inner = shape.buffer(-rim, join_style='mitre')
        self.paint(text)
        self.m.flat(inner, high - deep)
        self.paint('Concrete:c9beb2')
        self.m.flat(shape.difference(inner), high)
        self.paint('Brick:9a6451')
        for ring in (list(shapely.geometry.polygon.orient(inner, -1).exterior.coords),):          # the inner faces of the parapet
            for (ax, az), (bx, bz) in zip(ring, ring[1:]):
                self.m.quad((bx, high - deep, bz), (ax, high - deep, az), (ax, high, az), (bx, high, bz))


def station(q):
    """The whole building. The game keeps the walls that it makes from the outline of the landmark."""
    m = q.scene.model('Mikołów station')
    h = Shell(q, m)
    q.scene.landmarks.append('dworzec_pkp')
    low_wing(h)
    high_wing(h)
    tower(h)
    hall(h)
    rear(h)
    m.place()
    # The glass front, the tower and the piers stand further out than the outline on the map.
    for a, b in (((3.4, 1.1), (24.6, 1.1)), ((24.6, 1.1), (24.6, -3.4))):
        q.scene.fences.boxes.append((*h.world(*a), *h.world(*b), 3.0))


# -- the wing ----------------------------------------------------------------------------------------

def console(h, tip, foot, n0, n1):
    """The white concrete bracket below the end of a canopy; `tip` is where the canopy ends and `foot` where the bracket meets the wall."""
    (u, y), wall = tip, foot
    h.prism([(u + 0.05, y - 0.1), (u + 0.75, y - 1.0), (wall, y - 1.0), (wall, y - 0.3), (u + 0.5, y - 0.1)], n0, n1, WHITE, back=True)


def low_wing(h):
    """One storey with a canopy around its south-western corner, which steps back from the front."""
    m = h.m
    west = h.wall((-13.7, -11.4), (-13.7, -3.4), 2.6, SIDE)
    step = h.wall((-13.7, -3.4), (-10.9, -3.4), 2.6, SIDE)
    h.wall((-10.9, -3.4), (-10.9, 0.24), 2.6, SIDE)
    front = h.wall((-10.9, 0.24), (-6.9, 0.22), 2.7, FRONT)
    h.window(west, 2.3, 1.0, 1.9, 1.15, 'WinW2:ffffff')
    h.window(west, 5.7, 1.0, 1.1, 1.15, 'WinW1:ffffff')
    h.window(front, 2.1, 0.95, 1.45, 1.3, 'WinB2:ffffff')
    h.paint('DoorDark:ffffff')
    foot = h.ground(-12.2, -3.4)
    step.pane(m, 1.0, foot, 2.0, foot + 2.1, 0.03)
    with m.seen('mid'):          # a red and white awning above the door
        for k in range(6):
            m.paint('Plain', ('c5483c', 'f0eee9')[k % 2])
            s = 0.75 + 0.25 * k
            m.quad(step.at(s, foot + 2.2, 0.75), step.at(s + 0.25, foot + 2.2, 0.75), step.at(s + 0.25, foot + 2.65, 0.04), step.at(s, foot + 2.65, 0.04))
    # Parapets: the end of each shows the slope of the canopy beside it.
    h.prism([(-15.0, 2.75), (-10.6, 2.75), (-10.6, LOW), (-13.35, LOW)], -3.45, -3.15, PARAPET, under=False)
    h.prism([(-14.7, 2.45), (-10.6, 2.45), (-10.6, 2.75), (-15.0, 2.75)], -3.45, -3.17, WHITE)
    h.prism([(-12.2, 2.9), (-6.9, 2.9), (-6.9, LOW), (-10.6, LOW)], 0.45, 0.75, PARAPET, under=False)
    h.prism([(-11.95, 2.6), (-6.9, 2.6), (-6.9, 2.9), (-12.2, 2.9)], 0.45, 0.73, WHITE)
    h.prism([(-15.0, 2.75), (-13.35, 2.75), (-13.35, LOW)], -11.7, -11.6, PARAPET, back=True, under=False)
    h.canopy((-13.35, LOW - 0.22), (-15.1, 2.5), -11.6, -3.45, PINK, -13.7)
    h.canopy((-10.6, LOW - 0.22), (-12.3, 2.55), -3.1, 0.45, PINK, -10.9)
    h.soffit(-14.7, -3.4, -10.9, -3.17, 2.45)
    h.soffit(-11.95, 0.2, -6.9, 0.73, 2.6)
    for u, n0, n1 in ((-13.35, -11.6, -3.15), (-10.6, -3.15, 0.75)):          # the dark edge above the canopies
        m.paint('Brick', '6f4236')
        m.quad((u, LOW - 0.24, n0), (u, LOW - 0.24, n1), (u, LOW, n1), (u, LOW, n0))
    console(h, (-15.1, 2.55), -13.7, -11.55, -11.15)
    console(h, (-15.1, 2.55), -13.7, -3.75, -3.35)
    console(h, (-12.3, 2.6), -10.9, 0.12, 0.52)
    h.roof([(-13.35, -11.7), (-13.35, -3.15), (-10.6, -3.15), (-10.6, 0.75), (-6.75, 0.75), (-6.75, -11.7)], LOW, 0.55, GREY_FELT)


def high_wing(h):
    """Two storeys. A narrow yard cuts into its front."""
    m = h.m
    foot, head = 5.6, 5.95          # of the white strip below the parapets
    west = h.wall((-6.75, -11.5), (-6.75, 0.2), head, SIDE, LOW - 0.6)
    for s in (2.2, 6.2):
        h.window(west, s, 4.65, 1.25, 0.95, 'WinB1:e6e6e6')
    first = h.wall((-6.9, 0.2), (-4.0, 0.2), head, FRONT)
    h.window(first, 0.2, 4.1, 1.45, 1.5)
    h.window(first, 0.45, 0.95, 1.2, 1.55, 'WinB1:a9cfe6')
    h.wall((-4.0, 0.2), (-4.0, -1.7), head, SIDE)
    yard = h.wall((-4.0, -1.7), (0.0, -1.7), head, FRONT)
    h.window(yard, 1.05, 2.45, 1.0, 1.8)
    h.wall((0.0, -1.7), (0.0, 0.0), head, SIDE)
    second = h.wall((0.0, 0.0), (3.6, 0.0), head, FRONT)
    h.window(second, 0.5, 3.85, 1.45, 1.65)
    h.window(second, 0.6, 0.3, 1.5, 1.6)
    with m.seen('mid'):
        h.paint(WHITE)
        second.block(m, 0.35, 1.95, 2.3, 2.15, 0.0, 0.1)
    level = h.ground(-1.9, -1.7)
    h.paint('DoorWood:e8e0d6')
    yard.pane(m, 1.6, level, 2.6, level + 2.1, 0.03)
    # Brick parapets above a white strip.
    h.prism([(-8.55, head), (-3.55, head), (-3.55, HIGH), (-6.9, HIGH)], 0.45, 0.75, PARAPET, under=False)
    h.prism([(-8.25, foot), (-3.65, foot), (-3.65, head), (-8.55, head)], 0.45, 0.73, WHITE)
    h.prism([(-8.55, head), (-6.9, head), (-6.9, HIGH)], -11.7, -11.6, PARAPET, back=True, under=False)
    for left, right in (((-3.55, 0.75), (-3.55, -1.1)), ((-3.55, -1.1), (0.05, -1.1)), ((0.05, -1.1), (0.05, 0.65)), ((0.05, 0.65), (3.6, 0.65)), ((3.9, -11.7), (-6.9, -11.7)), ((9.35, -4.4), (9.35, -11.7))):
        h.wall(left, right, HIGH, PARAPET, head)
        h.wall(left, right, head, WHITE, foot)
    h.soffit(-8.25, 0.2, -4.0, 0.73, foot)
    h.soffit(-4.0, -1.7, 0.05, -1.1, foot)
    h.soffit(0.0, 0.0, 3.6, 0.65, foot)
    h.canopy((-6.9, HIGH - 0.26), (-8.65, 5.98), -11.6, 0.45, PINK, -6.75)
    m.paint('Brick', '6f4236')
    m.quad((-6.9, HIGH - 0.28, -11.6), (-6.9, HIGH - 0.28, 0.75), (-6.9, HIGH, 0.75), (-6.9, HIGH, -11.6))
    console(h, (-8.65, 6.03), -6.75, 0.12, 0.52)
    console(h, (-8.65, 6.03), -6.75, -11.55, -11.15)
    h.roof([(-6.9, -11.7), (-6.9, 0.75), (-3.55, 0.75), (-3.55, -1.1), (0.05, -1.1), (0.05, 0.65), (3.6, 0.65), (3.6, 0.0), (9.35, 0.0), (9.35, -11.7)], HIGH, 0.45, OLIVE_FELT)
    with m.seen('mid'):
        for u, n, wide, high in ((-1.5, -8.4, 1.5, 1.0), (-4.5, -6.3, 0.8, 0.8), (0.5, -6.3, 0.8, 0.8), (3.5, -6.3, 0.8, 0.8), (-4.5, -4.4, 1.0, 0.8), (3.7, -4.2, 0.8, 0.8)):
            h.paint('Concrete:d8d3c8')
            m.box(u - wide / 2, HIGH - 0.45, n - 0.3, u + wide / 2, HIGH - 0.45 + high, n + 0.3)


# -- the tower -----------------------------------------------------------------------------------------

def tower(h):
    """Three brick fins climb up to it from the left, a brick slab closes it on the right. One slanting plane cuts off its western corner."""
    m, left, right, front, rear = h.m, 5.35, 9.2, 1.0, -4.5
    cut = lambda u, n: TOP - 1.45 * max(0.0, -0.625 * (u - 6.2) - 0.781 * (n - front))
    for u0, u1, n, top in ((3.45, 3.95, 0.8, 9.9), (3.95, 4.5, 1.0, 10.4), (4.5, left, 1.2, 10.9)):
        low = h.ground(u0, n) - 0.3
        h.paint(RED)
        m.box(u0, low, -0.3, u1, top, n, 'd', [0.8, 1.0])
    low = h.ground(left, front) - 0.3
    h.paint(PAINTED)
    m.quad((left, low, front), (8.6, low, front), (8.6, 5.6, front), (left, 5.6, front), None, [0.8, 0.8, 1.0, 1.0])
    h.paint(FRONT)
    m.face([(left, 5.6, front), (8.6, 5.6, front), (8.6, TOP, front), (6.2, TOP, front), (left, cut(left, front), front)])
    w = Wall((8.6, front), (left, front))
    h.window(w, 0.75, 3.7, 1.4, 1.6, 'WinB1:d8d8d8')
    with m.seen('mid'):
        h.paint(WHITE)
        for y in (2.1, 5.5):
            w.plate(m, 0.0, y, w.length, y + 0.22, 0.015)
        m.paint('Graffiti', '6d6a68')
        w.pane(m, 1.6, 0.4, 3.0, 1.5, 0.03)
    h.paint(SIDE)
    m.towards([(left, 5.0, rear), (left, 5.0, front), (left, cut(left, front), front), (left, cut(left, rear), rear)], (-1, 0, 0))
    m.towards([(right, 5.0, rear), (left, 5.0, rear), (left, cut(left, rear), rear), (right, cut(right, rear), rear)], (0, 0, -1))
    m.towards([(right, HALL, rear), (right, HALL, front), (right, TOP, front), (right, TOP, -1.4), (right, cut(right, rear), rear)], (1, 0, 0))
    h.paint(OLIVE_FELT)
    m.towards([(6.2, TOP, front), (right, TOP, front), (right, TOP, -1.4)], UP)
    m.towards([(6.2, TOP, front), (left, cut(left, front), front), (left, cut(left, rear), rear), (right, cut(right, rear), rear), (right, TOP, -1.4)], (-0.5, 1, -0.5))
    low = h.ground(9.0, 1.4) - 0.3
    h.paint(RED)
    m.box(8.6, low, 0.4, 9.42, TOP + 0.2, 1.4, 'd', [0.8, 1.0])


# -- the hall --------------------------------------------------------------------------------------------

def bars(h, points, wide=0.075):
    """A frame that follows a line of points."""
    for p, r in zip(points, points[1:]):
        h.m.beam(p, r, wide, wide)


def glazing(h, u0, u1, bays, low=True):
    """Panes in dark frames. The lower ones stand on a concrete sill further out, joined to the upper row by slanting ones."""
    m = h.m
    line = [(0.8, HALL + 0.95), (0.8, HALL + 2.75), (0.32, HALL + 3.45), (0.32, HALL + 4.25)] if low else [(0.32, HALL + 3.45), (0.32, HALL + 4.25)]
    looks = (('5f7177', 0.86, 1.1), ('8b9aa0', 0.9, 1.15), ('39454b', 0.9, 1.3))[-len(line) + 1:]
    for (colour, k0, k1), (n0, y0), (n1, y1) in zip(looks, line, line[1:]):
        m.paint('Plain', colour)
        m.quad((u0, y0, n0), (u1, y0, n0), (u1, y1, n1), (u0, y1, n1), None, [k0, k0, k1, k1])
    with m.seen('mid'):
        h.paint(FRAME)
        for k in range(bays + 1):
            u = u0 + (u1 - u0) * k / bays
            bars(h, [(u, y, n + 0.02) for n, y in line], 0.085)
        for n, y in line:
            bars(h, [(u0, y, n + 0.02), (u1, y, n + 0.02)], 0.1)
    if not low:
        return
    h.paint('Concrete:cdc9bf')
    m.box(u0 - 0.05, HALL + 0.7, 0.0, u1 + 0.05, HALL + 0.95, 0.97, 'b')
    h.wall((u0, 0.1), (u1, 0.1), HALL + 0.7, 'Brick:7d5b4c')
    h.paint(FRAME)
    for u, side in ((u0, -1), (u1, 1)):          # the cheeks
        m.towards([(u, HALL + 0.95, 0.0), (u, HALL + 0.95, 0.8), (u, HALL + 2.75, 0.8), (u, HALL + 3.45, 0.32), (u, HALL + 3.45, 0.0)], (side, 0, 0))


def hexagon(m, u, y, n):
    """The white sign at either end of the lettering."""
    shape = Polygon([(0, 0.47), (0.36, 0.94), (1.49, 0.94), (1.85, 0.47), (1.49, 0), (0.36, 0)])
    for ring in letters.triangles(shape.difference(shape.buffer(-0.13)).union(Polygon([(0.62, 0.3), (1.23, 0.3), (1.38, 0.47), (1.23, 0.64), (0.62, 0.64), (0.47, 0.47)]))):
        m.towards([(u + a, y + b, n) for a, b in ring], (0, 0, 1))


def hall(h):
    m, right = h.m, 24.6
    glazing(h, 9.62, 15.7, 6)
    glazing(h, 16.2, 17.5, 1)
    glazing(h, 22.0, 23.05, 1)
    glazing(h, 23.55, 24.5, 1)
    glazing(h, 17.5, 22.0, 4, low=False)
    h.paint('Concrete:e2dfd6')
    for u in (9.42, 15.74, 23.09):          # white columns
        m.box(u, h.ground(u, 0.4) - 0.3, 0.0, u + 0.42 if u > 10 else u + 0.2, HALL + 4.3, 0.42, 'dub')
    # A white lintel, a strip that sticks out, and the attic with the name.
    m.quad((9.42, HALL + 4.25, 0.45), (right, HALL + 4.25, 0.45), (right, HALL + 5.0, 0.45), (9.42, HALL + 5.0, 0.45), None, [0.8, 0.8, 0.62, 0.62])
    h.soffit(9.42, 0.45, right, 1.2, HALL + 4.98)
    h.paint(WHITE)
    m.box(9.42, HALL + 4.98, 0.6, right + 0.1, HALL + 5.2, 1.2, 'dlb')
    h.wall((9.42, 1.1), (right, 1.1), ATTIC, PARAPET, HALL + 5.2)
    m.paint('Plain', 'f1f0ea')
    letters.put(m, 'DWORZEC PKP', 0.82, (13.1, HALL + 5.7, 1.19), (1, 0, 0), UP)
    for u in (10.75, 22.2):
        hexagon(m, u, HALL + 5.62, 1.19)
    with m.seen('mid'):          # their shadow on the bricks
        m.paint('Plain', '5d352a')
        letters.put(m, 'DWORZEC PKP', 0.82, (13.15, HALL + 5.65, 1.12), (1, 0, 0), UP)
        for u in (10.8, 22.25):
            hexagon(m, u, HALL + 5.57, 1.12)
        clock(h, 19.2, HALL + 4.2)
    entrance(h)
    # Its north-eastern end steps back behind two dark red canopies.
    for left, end, low_foot in (((right - 0.1, 0.3), (right - 0.1, -3.5), None), ((right - 0.1, -3.5), (27.5, -3.5), None), ((27.5, -3.5), (27.5, -11.5), None)):
        h.wall(left, end, HALL + 5.2, FRONT if left[1] == end[1] else SIDE, low_foot)
    east = Wall((27.5, -11.5), (27.5, -3.5))
    h.window(east, 1.0, HALL + 1.6, 1.8, 1.5, 'WinB2:ffffff')
    h.window(east, 5.4, HALL + 1.6, 1.8, 1.5, 'WinB2:ffffff')
    level = h.ground(26.0, -3.5)
    h.paint('DoorDark:c9b8b0')
    Wall((27.5, -3.5), (right, -3.5)).pane(m, 0.9, level, 1.9, level + 2.15, 0.03)
    for left, end in (((right, 1.1), (right, -3.3)), ((right, -3.3), (27.6, -3.3)), ((27.6, -3.3), (27.6, -11.7)), ((27.6, -11.7), (9.3, -11.7))):
        h.wall(left, end, ATTIC, PARAPET, HALL + 5.2)
    h.canopy((right, ATTIC - 0.3), (right + 1.5, HALL + 4.7), -3.3, 1.1, MAROON, right - 0.1)
    h.canopy((27.6, ATTIC - 0.3), (29.1, HALL + 4.7), -11.6, -3.3, MAROON, 27.5)
    for n0, n1, u in ((1.0, 1.1, right), (-3.4, -3.3, 27.6), (-11.7, -11.6, 27.6)):
        h.prism([(u, HALL + 4.75), (u + 1.45, HALL + 4.75), (u, ATTIC)], n0, n1, PARAPET, back=True, under=False)
    h.roof([(9.3, -11.7), (9.3, 1.1), (right, 1.1), (right, -3.3), (27.6, -3.3), (27.6, -11.7)], ATTIC, 0.5, GREY_FELT)
    with m.seen('mid'):
        for u, n in ((17.3, -5.5), (23.4, -6.7), (26.0, -6.7)):
            h.paint('Concrete:d8d3c8')
            m.box(u - 0.8, ATTIC - 0.5, n - 0.25, u + 0.8, ATTIC + 0.4, n + 0.25)


def clock(h, u, y):
    m = h.m
    m.paint('Plain', '2a3b45')
    m.box(u, y, 0.45, u + 0.76, y + 0.76, 0.72, 'b')
    m.paint('Plain', 'e8eeec')
    m.quad((u + 0.06, y + 0.06, 0.726), (u + 0.7, y + 0.06, 0.726), (u + 0.7, y + 0.7, 0.726), (u + 0.06, y + 0.7, 0.726))
    m.paint('Plain', '20282c')
    cu, cy = u + 0.38, y + 0.38
    for angle, long, wide in ((-0.9, 0.17, 0.045), (2.1, 0.26, 0.032)):          # ten past eight
        du, dy = math.sin(angle), math.cos(angle)
        m.quad((cu + dy * wide / 2, cy - du * wide / 2, 0.732), (cu + du * long + dy * wide / 2, cy + dy * long - du * wide / 2, 0.732), (cu + du * long - dy * wide / 2, cy + dy * long + du * wide / 2, 0.732), (cu - dy * wide / 2, cy + du * wide / 2, 0.732))


def entrance(h):
    """Glass doors between two brick piers, below a canopy of white corrugated sheet with a dark red edge."""
    m, u0, u1, out = h.m, 17.5, 22.0, 1.4
    level = max(HALL, h.ground(u1, 1.0) + 0.02)
    for a, b, n in ((u0, u0 + 0.45, -0.6), (u1 - 0.5, u1, -0.6)):
        h.paint('Brick:a9543e')
        m.box(a, h.ground(a, 1.2) - 0.3, n, b, HALL + 2.7, 1.25, 'du', [0.82, 1.0])
    a, b = u0 + 0.45, u1 - 0.5
    h.paint('Slabs:b1aea6')
    m.quad((a, level, 1.25), (b, level, 1.25), (b, level, -0.6), (a, level, -0.6), None, [0.9, 0.9, 0.6, 0.6])
    h.paint('Concrete:a9a69d')
    m.quad((a, level - 0.5, 1.25), (b, level - 0.5, 1.25), (b, level, 1.25), (a, level, 1.25))
    # The doors.
    h.paint('Plain:46555b')
    m.quad((a, level, -0.55), (b, level, -0.55), (b, HALL + 2.75, -0.55), (a, HALL + 2.75, -0.55), None, [0.7, 0.7, 0.95, 0.95])
    with m.seen('mid'):
        h.paint(FRAME)
        for k in range(5):
            u = a + (b - a) * k / 4
            bars(h, [(u, level, -0.5), (u, HALL + 2.7, -0.5)], 0.1)
        for y in (level + 0.05, level + 1.0, HALL + 2.3):
            bars(h, [(a, y, -0.5), (b, y, -0.5)], 0.09)
    wide = (b - a) / 4
    m.paint('Timetable', 'ffffff')
    m.pane((a + wide + 0.1, level + 1.1, -0.48), (a + 2 * wide - 0.1, level + 1.1, -0.48), (a + 2 * wide - 0.1, level + 2.1, -0.48), (a + wide + 0.1, level + 2.1, -0.48))
    m.paint('Plain', 'e9e5da')
    m.quad((a + 0.14, level + 1.2, -0.48), (a + 0.6, level + 1.2, -0.48), (a + 0.6, level + 1.85, -0.48), (a + 0.14, level + 1.85, -0.48))
    # The canopy.
    e0, e1, foot, head, back = u0 - 0.1, u1 + 0.1, HALL + 2.62, HALL + 3.12, HALL + 3.75
    h.soffit(e0, -0.6, e1, out, foot, 'Plain:6b4a44')
    h.paint('Ribs:82393a', turn=True)
    m.quad((e0, foot, out), (e1, foot, out), (e1, head, out), (e0, head, out))
    m.quad((e0, foot, 0.1), (e0, foot, out), (e0, head, out), (e0, head, 0.1))
    m.quad((e1, foot, out), (e1, foot, 0.1), (e1, head, 0.1), (e1, head, out))
    h.paint('Corrugated:e6e7ea')
    m.quad((e0, head, out), (e1, head, out), (e1, back, 0.36), (e0, back, 0.36))
    m.paint('Plain', 'bf5647')
    for a, b in ((e0 - 0.02, e0 + 0.4), (e1 - 0.4, e1 + 0.02)):          # red trim over both ends
        m.quad((a, head + 0.09, out + 0.02), (b, head + 0.09, out + 0.02), (b, back + 0.1, 0.36), (a, back + 0.1, 0.36))
        m.quad((a, head - 0.02, out + 0.03), (b, head - 0.02, out + 0.03), (b, head + 0.09, out + 0.02), (a, head + 0.09, out + 0.02))
    for u, side in ((e0 - 0.02, -1), (e1 + 0.02, 1)):
        m.towards([(u, head - 0.02, out + 0.02), (u, head + 0.09, out + 0.02), (u, back + 0.1, 0.36), (u, back - 0.25, 0.36)], (side, 0, 0))
    m.quad((e0, back - 0.03, 0.44), (e1, back - 0.03, 0.44), (e1, back + 0.12, 0.4), (e0, back + 0.12, 0.4))


# -- the rear ----------------------------------------------------------------------------------------------

def rear(h):
    """The side towards the platforms, with a door at the end of the path that leads there."""
    m, n = h.m, -11.5
    long = h.wall((27.5, n), (9.3, n), HALL + 5.2, SIDE)
    h.paint('Concrete:e8e6df')
    long.plate(m, 0.0, HALL + 4.95, long.length, HALL + 5.2, 0.1)
    for k in range(4):
        h.window(long, 1.4 + 4.3 * k, HALL + 2.7, 2.7, 1.3, 'WinB3:ffffff')
    high = h.wall((4.1, n), (-6.75, n), 5.6, SIDE)
    low = h.wall((-6.75, n), (-13.7, -11.4), 2.6, SIDE)
    for s in (1.2, 4.6, 8.0):
        h.window(high, s, 4.0, 1.5, 1.4, 'WinB2:ffffff')
        h.window(high, s, 1.0, 1.5, 1.4, 'WinB1:ffffff')
    h.window(low, 1.6, 1.0, 1.5, 1.2, 'WinB2:ffffff')
    h.window(low, 4.4, 1.0, 1.5, 1.2, 'WinB2:ffffff')
    h.wall((-6.75, -11.7), (-13.35, -11.7), LOW, PARAPET, 2.6)
    for u0, u1, y in ((9.3, 27.6, HALL + 5.2), (-6.9, 4.1, 5.6), (-13.7, -6.75, 2.6)):          # below the parapets, which stand out from the walls
        h.soffit(u0, -11.7, u1, -11.4, y)
    # The staircase stands out from the wall and above the roof.
    top = HIGH + 0.9
    back = h.wall((9.3, -12.5), (4.1, -12.5), top, SIDE)
    h.wall((9.3, n), (9.3, -12.5), top, SIDE)
    h.wall((9.3, -7.5), (9.3, n), top, SIDE, HIGH - 0.5)
    h.wall((4.1, -12.5), (4.1, n), top, SIDE)
    h.wall((4.1, n), (4.1, -7.5), top, SIDE, HIGH - 0.5)
    h.wall((4.1, -7.5), (9.3, -7.5), top, SIDE, HIGH - 0.5)
    h.paint(OLIVE_FELT)
    m.quad((4.0, top + 0.02, -7.4), (9.4, top + 0.02, -7.4), (9.4, top + 0.02, -12.6), (4.0, top + 0.02, -12.6))
    h.paint('Plain:6f4236')
    m.sides(Polygon([(4.0, -12.6), (9.4, -12.6), (9.4, -7.4), (4.0, -7.4)]), top - 0.2, top + 0.02)
    level = h.ground(4.8, -12.5)
    h.paint('ShopDoor:d9cfc6')
    back.pane(m, 3.4, level, 4.9, level + 2.2, 0.03)
    h.window(back, 1.2, 3.4, 1.6, 2.4, 'WinTb:ffffff')
    h.paint(WHITE)
    back.block(m, 3.1, level + 2.35, 5.15, level + 2.5, 0.0, 1.1)
