"""Walls and roofs of the ordinary buildings, cut and shaped from the plans in houses.py.

Windows and doors are real holes with a dark pane behind them; the frames, sills and door leaves
that fill them are kit assets which the game only draws nearby.
"""
import math
import random

import shapely
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from houses import walls_of
from kit import OPENINGS, REVEAL
from meshkit import cross, minus, mix, unit

GLASS = ['3b4852', '44525d', '33404a', '4e5b64', '5b6870', '3f4a50']
WALL_SURFACE = {'Plaster': 'Plaster', 'Brick': 'Brick', 'Wood': 'Boards', 'Sheet': 'Corrugated'}


def towards(m, points, direction):
    """Adds a face, turned so that it looks in `direction`."""
    n = cross(minus(points[1], points[0]), minus(points[2], points[0]))
    m.face(points if sum(a * b for a, b in zip(n, direction)) > 0 else points[::-1])


class Wall:
    """An outer wall seen from outside: s runs from left to right, y is the height."""

    def __init__(self, x0, z0, x1, z1):
        n = math.dist((x0, z0), (x1, z1))
        self.ox, self.oz, self.length = x1, z1, n        # footprints run right to left seen from outside
        self.rx, self.rz = (x0 - x1) / n, (z0 - z1) / n
        self.nx, self.nz = (z1 - z0) / n, -(x1 - x0) / n
        self.yaw = math.atan2(self.nx, self.nz)
        self.holes, self.panes = [], []

    def at(self, s, y, out=0.0):
        return self.ox + self.rx * s + self.nx * out, y, self.oz + self.rz * s + self.nz * out

    def locate(self, x, z):
        dx, dz = x - self.ox, z - self.oz
        return dx * self.rx + dz * self.rz, dx * self.nx + dz * self.nz

    def open(self, s, y, w, h, colour):
        self.holes.append(box(s - w / 2, y, s + w / 2, y + h))
        self.panes.append((s, y, w, h, colour))

    def draw(self, m, outline, bands):
        """`outline` in (s, y); `bands` are (top height, surface, colour) from the ground up."""
        shape = outline if hasattr(outline, 'geom_type') else Polygon(outline)
        if self.holes:
            shape = shape.difference(unary_union(self.holes))
        low = -1e3
        for top, surface, colour in bands:
            part = shape if len(bands) == 1 else shape.intersection(box(-1, low, self.length + 1, top))
            low = top
            if not part.is_empty:
                m.paint(surface, colour)
                m.flat(part, lambda s, y: self.at(s, y), 1)
        d, e = -REVEAL, 0.12
        for s, y, w, h, colour in self.panes:
            m.paint('Plain' if colour in PANE_PLAIN else 'Glass', colour)
            m.pane(self.at(s - w / 2 - e, y - e, d), self.at(s + w / 2 + e, y - e, d),
                   self.at(s + w / 2 + e, y + h + e, d), self.at(s - w / 2 - e, y + h + e, d))
        self.holes, self.panes = [], []


PANE_PLAIN = set()


def cut_openings(b, walls, rng):
    """Matches every window and door of the plan with the wall it hangs on."""
    kept = []
    for part in b.parts:
        asset, x, y, z, yaw, pitch, sx, sy, sz, tint = part
        spec = OPENINGS.get(asset)
        if not spec:
            kept.append(part)
            continue
        w, h, foot, back = spec
        for wall in walls:
            s, out = wall.locate(x, z)
            if abs(out) < 0.06 and abs(math.remainder(wall.yaw - yaw, 2 * math.pi)) < 0.05 and -0.1 < s < wall.length + 0.1:
                room = 2 * min(s, wall.length - s) - 0.16
                if room < w * sx:
                    if room < w * 0.6:
                        break
                    sx = room / w
                hole = box(s - w * sx / 2 - 0.1, y + foot - 0.05, s + w * sx / 2 + 0.1, y + foot + h + 0.05)
                if any(hole.intersects(other) for other in wall.holes):
                    break
                colour = rng.choice(GLASS)
                if back == 'tint':
                    colour = tint
                    PANE_PLAIN.add(tint)
                wall.open(s, y + foot, w * sx, h, colour)
                kept.append((asset, x, y, z, yaw, pitch, sx, sy, sz, tint))
                break
    b.parts = kept


def roof_look(b, palette, rng):
    colour = palette.get(b.roof_colour, palette['grey'])
    if b.kind in ('garage', 'shed'):
        surface = 'Felt' if b.roof_colour in ('grey', 'anthracite') and rng.random() < 0.6 else 'RoofSheet' if b.metal or rng.random() < 0.6 else 'RoofTile'
    elif b.kind == 'hall':
        surface = 'Corrugated'
    elif b.metal:
        surface = 'Seam' if b.roof_colour in ('grey', 'white', 'teal') and rng.random() < 0.5 else 'RoofSheet'
    else:
        surface = 'RoofTile'
    return surface, colour


def draw_building(m, b, palette):
    """Adds walls, roof and window panes of a planned building; returns nothing, extends b.parts."""
    rng = random.Random('shell' + b.id)
    if b.kind == 'greenhouse':
        return greenhouse(m, b)
    walls = [Wall(*w[:4]) for w in walls_of(b.poly)]
    flat = b.type == 'F'
    top = b.floor + b.eaves + (0.25 if flat else 0)
    surface = 'Corrugated' if b.kind == 'hall' and b.wall_material == 'Plaster' and b.poly.area > 600 else WALL_SURFACE[b.wall_material]
    cut_openings(b, walls, rng)
    bands = [(b.floor - 0.04, 'Concrete', b.plinth), (1e3, surface, b.wall)]
    if b.kind == 'flats':
        bands = [(b.floor - 0.04, 'Concrete', b.plinth), (b.floor + 2.62, surface, mix(b.wall, '8d8577', 0.35)), (top - 0.75, surface, b.wall), (1e3, surface, b.trim or b.wall)]
    for wall in walls:
        wall.draw(m, [(0, b.base), (wall.length, b.base), (wall.length, top), (0, top)], bands)
    if flat:
        flat_roof(m, b.poly, top, b.trim or mix(b.wall, '6d7072', 0.7), palette.get(b.roof_colour, '777a7c'))
        return
    look = roof_look(b, palette, rng)
    boards = rng.choice(['6b4a33', '5a3d2b', '7d5a3e']) if not b.new else rng.choice(['efeee9', '4a4d51', '5a4334'])
    gutter = rng.choice(['7a5138', 'b9bcbd', '55585b']) if not b.new else rng.choice(['44474b', '8b8f92'])
    covered = []
    local = b.frame.local(b.poly)
    gable_boards = b.kind == 'house' and not b.new and rng.random() < 0.14
    for roof in b.roofs:
        covered.append(box(*roof['rect']).buffer(0.05, join_style='mitre'))
        pitched_roof(m, b, roof, look, boards, gutter, surface if not gable_boards else 'Boards', b.wall if not gable_boards else boards, rng)
    rest = local.difference(unary_union(covered))
    rest = rest.buffer(-0.15).buffer(0.15, join_style='mitre')
    if rest.area > 0.4:
        m.paint('Felt', '6d6f70')
        m.flat(rest, lambda u, v: (lambda w: (w[0], b.floor + b.eaves + 0.02, w[1]))(b.frame.world(u, v)), -1)


def flat_roof(m, poly, top, trim, deck):
    """Parapet with a metal coping around a sunken felt roof."""
    inner = poly.buffer(-0.28, join_style='mitre')
    if inner.is_empty:
        inner = poly.buffer(-0.05, join_style='mitre')
    m.paint('Plain', trim)
    rim = poly.buffer(0.05, join_style='mitre')
    m.flat(rim.difference(inner), lambda x, z: (x, top + 0.06, z), -1)
    m.plan(rim, top - 0.06, top + 0.06, top=False)
    m.paint('Felt', mix(deck, '5d5f61', 0.3))
    for part in shapely.get_parts(inner):
        ring = list(shapely.geometry.polygon.orient(part, -1.0).exterior.coords)
        for (ax, az), (bx, bz) in zip(ring, ring[1:]):
            m.quad((bx, top - 0.35, bz), (ax, top - 0.35, az), (ax, top + 0.06, az), (bx, top + 0.06, bz))
        m.flat(part, lambda x, z: (x, top - 0.35, z), -1)


def ridge_cap(m, p, q, width=0.16, lift=0.05):
    """A strip of ridge tiles folded over the line p-q."""
    axis = unit(minus(q, p))
    side = unit(cross((0, 1, 0), axis))
    for s in (-1, 1):
        a = tuple(p[i] + side[i] * s * width for i in range(3))
        b = tuple(q[i] + side[i] * s * width for i in range(3))
        up = (0, lift, 0)
        towards(m, [(a[0], a[1] - width * 0.55, a[2]), (b[0], b[1] - width * 0.55, b[2]), tuple(q[i] + up[i] for i in range(3)), tuple(p[i] + up[i] for i in range(3))],
                (side[0] * s, 1.0, side[2] * s))


def pitched_roof(m, b, roof, look, boards, gutter, gable_surface, gable_colour, rng):
    u0, v0, u1, v1 = roof['rect']
    along, over = roof['along'], roof['overhang']
    s0, s1, t0, t1 = (u0, u1, v0, v1) if along else (v0, v1, u0, u1)
    tan = math.tan(b.slope)
    eaves = b.floor + roof['eaves']
    half = (t1 - t0) / 2
    mid = (t0 + t1) / 2
    ridge = eaves + half * tan
    thick = 0.16 if b.kind == 'house' else 0.09

    def at(s, t, y):
        x, z = b.frame.world(s, t) if along else b.frame.world(t, s)
        return x, y, z

    def way(s, t, y=0.0):
        a, o = at(s, t, y), at(0, 0, 0)
        return a[0] - o[0], a[1], a[2] - o[2]

    low = eaves - over * tan
    inner = 0
    main = b.roofs[0]
    if roof.get('wing'):          # the end that dives into the main roof has no overhang
        r = main['rect']
        c = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
        middle = c[0] if along else c[1]
        inner = -1 if abs(s0 - middle) < abs(s1 - middle) else 1
    g0 = 0.0 if inner == -1 else over * 0.75
    g1 = 0.0 if inner == 1 else over * 0.75
    if roof['hip'] and s1 - s0 >= 2 * half - 0.2:
        a0, a1, r0, r1 = s0 - over, s1 + over, s0 + half, max(s1 - half, s0 + half + 0.01)
        if inner == -1:
            a0, r0 = s0, s0
        if inner == 1:
            a1, r1 = s1, s1
        b0, b1 = t0 - over, t1 + over
        m.paint(*look)
        towards(m, [at(a0, b0, low + thick), at(a1, b0, low + thick), at(r1, mid, ridge + thick), at(r0, mid, ridge + thick)], way(0, -1, 0.5))
        towards(m, [at(a0, b1, low + thick), at(a1, b1, low + thick), at(r1, mid, ridge + thick), at(r0, mid, ridge + thick)], way(0, 1, 0.5))
        if inner != -1:
            towards(m, [at(a0, b0, low + thick), at(a0, b1, low + thick), at(r0, mid, ridge + thick)], way(-1, 0, 0.5))
        if inner != 1:
            towards(m, [at(a1, b0, low + thick), at(a1, b1, low + thick), at(r1, mid, ridge + thick)], way(1, 0, 0.5))
        m.paint(look[0], mix(look[1], '3a2a24', 0.15))
        ridge_cap(m, at(r0, mid, ridge + thick), at(r1, mid, ridge + thick))
        for a, r, end in ((a0, r0, -1), (a1, r1, 1)):
            if inner != end:
                for t in (b0, b1):
                    ridge_cap(m, at(a, t, low + thick), at(r, mid, ridge + thick), 0.12, 0.04)
        m.paint('Boards', boards)
        for p, q, d in ((at(a0, b0, low), at(a1, b0, low), way(0, -1)), (at(a0, b1, low), at(a1, b1, low), way(0, 1)),
                        (at(a0, b0, low), at(a0, b1, low), way(-1, 0)), (at(a1, b0, low), at(a1, b1, low), way(1, 0))):
            towards(m, [p, q, (q[0], q[1] + thick, q[2]), (p[0], p[1] + thick, p[2])], d)
        for x0, x1, y0, y1 in ((a0, a1, b0, t0 + 0.05), (a0, a1, t1 - 0.05, b1), (a0, s0 + 0.05, t0, t1), (s1 - 0.05, a1, t0, t1)):
            towards(m, [at(x0, y0, low), at(x1, y0, low), at(x1, y1, low), at(x0, y1, low)], (0, -1, 0))
        m.paint('Plain', gutter)
        for t, side in ((b0, -1), (b1, 1)):
            m.tube(at(a0, t + side * 0.05, low + thick * 0.6), at(a1, t + side * 0.05, low + thick * 0.6), 0.06, 5)
        return
    a0, a1 = s0 - g0, s1 + g1
    for side, t_eave in ((-1, t0 - over), (1, t1 + over)):
        m.paint(*look)
        towards(m, [at(a0, t_eave, low + thick), at(a1, t_eave, low + thick), at(a1, mid, ridge + thick), at(a0, mid, ridge + thick)], way(0, side, 0.5))
        m.paint('Boards', boards)
        towards(m, [at(a0, t_eave, low), at(a1, t_eave, low), at(a1, mid, ridge), at(a0, mid, ridge)], way(0, -side * 0.1, -1))
        towards(m, [at(a0, t_eave, low), at(a1, t_eave, low), at(a1, t_eave, low + thick), at(a0, t_eave, low + thick)], way(0, side))
        for s, d, end in ((a0, -1, -1), (a1, 1, 1)):
            if inner != end:
                towards(m, [at(s, t_eave, low - 0.05), at(s, mid, ridge - 0.05), at(s, mid, ridge + thick + 0.02), at(s, t_eave, low + thick + 0.02)], way(d, 0))
        if b.kind == 'house' or half > 3:
            m.paint('Plain', gutter)
            m.tube(at(a0, t_eave + side * 0.05, low + thick * 0.6), at(a1, t_eave + side * 0.05, low + thick * 0.6), 0.06, 5)
    m.paint(look[0], mix(look[1], '3a2a24', 0.15))
    ridge_cap(m, at(a0, mid, ridge + thick), at(a1, mid, ridge + thick))
    for s, end in ((s0, -1), (s1, 1)):
        if inner == end:
            continue
        p, q = at(s, t0, 0), at(s, t1, 0)
        d = way(end, 0)
        # Wall() wants the right-hand corner first, seen from outside.
        wall = Wall(p[0], p[2], q[0], q[2])
        if wall.nx * d[0] + wall.nz * d[2] < 0:
            wall = Wall(q[0], q[2], p[0], p[2])
        attic_windows(b, wall, eaves, half, tan, rng, roof.get('gable_wall'))
        wall.draw(m, [(0, eaves - 0.02), (2 * half, eaves - 0.02), (half, ridge)], [(1e3, gable_surface, gable_colour)])


def attic_windows(b, wall, eaves, half, tan, rng, forced):
    if b.kind != 'house' or half * tan < 1.9:
        return
    c = wall.at(half, 0, 0.7)
    p = Point(c[0], c[2])
    if b.poly.contains(p) or any(n.distance(p) < 1.0 for n in b.neighbours):
        return
    tint = getattr(b, 'frame_tint', 'ffffff')
    sill = max(eaves + 0.12, b.floor + b.floors * 2.8 + 0.85)

    def fits(s, w, h):
        return half - abs(s - half) - w / 2 - 0.3 > (sill + h - eaves) / tan
    spots = []
    if half > 4.4 and fits(half - 1.25, 1.45, 1.35):
        spots = [(half - 1.25, 'win_double'), (half + 1.25, 'win_double')]
    elif fits(half, 2.05, 1.35) and (forced or rng.random() < 0.3):
        spots = [(half, 'win_wide')]
    elif fits(half, 1.45, 1.35):
        spots = [(half, 'win_double')]
    elif fits(half, 0.75, 0.6):
        spots = [(half, 'win_small')]
    for s, asset in spots:
        w, h, *_ = OPENINGS[asset]
        x, y, z = wall.at(s, sill)
        wall.open(s, sill, w, h, rng.choice(GLASS))
        b.put(asset, x, y, z, wall.yaw, tint=tint)


def greenhouse(m, b):
    """Foil tunnel over the whole footprint."""
    u0, v0, u1, v1 = b.frame.local(b.poly).bounds
    n, h = 8, min(2.6, (v1 - v0) * 0.45)
    arc = [(v0 + (v1 - v0) * (0.5 - 0.5 * math.cos(math.pi * k / n)), b.base + 0.4 + h * math.sin(math.pi * k / n) ** 0.7) for k in range(n + 1)]
    m.paint('Glass', 'c4cecb')

    def at(u, v, y):
        x, z = b.frame.world(u, v)
        return x, y, z
    centre = at((u0 + u1) / 2, (v0 + v1) / 2, b.base)
    for (va, ya), (vb, yb) in zip(arc, arc[1:]):
        mid = at((u0 + u1) / 2, (va + vb) / 2, (ya + yb) / 2 + 0.3)
        towards(m, [at(u0, va, ya), at(u1, va, ya), at(u1, vb, yb), at(u0, vb, yb)], minus(mid, centre))
    for u in (u0, u1):
        towards(m, [at(u, v, y) for v, y in arc], minus(at(u, 0, 0), at((u0 + u1) / 2, 0, 0)))


__all__ = ['draw_building', 'flat_roof', 'pitched_roof', 'Wall', 'towards', 'ridge_cap', 'GLASS']
