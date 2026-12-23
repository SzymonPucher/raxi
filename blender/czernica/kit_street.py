"""More repeatable assets: what lines an older street of the village.

They were made for the address in place_wroclawska.py. Same conventions as kit.py: front towards
+z, foot at the origin, `tinted` faces take the colour of each copy.
"""
import math
import random

from shapely.geometry import Polygon

from kit import PANELS, asset, panel
from kit_garden import lathe
from meshkit import mix, towards

PANELS.update({'concrete_baluster': (2.1, 1.38), 'slats_upright': (3.1, 1.3)})

PITCH = 0.127             # from one baluster to the next


def turned(m, x, y0, y1, sides=6):
    """A concrete baluster: a ring, a belly, a ring; the tall ones have a longer waist."""
    h = y1 - y0
    steps = [(0.029, 0.0), (0.029, 0.16), (0.018, 0.21), (0.034, 0.45), (0.018, 0.8), (0.029, 0.86), (0.029, 1.0)]
    if sides > 5:
        steps[4:4] = [(0.032, 0.62)]
    elif sides == 4:
        steps = [(0.032, 0.0), (0.02, 0.2), (0.036, 0.46), (0.02, 0.82), (0.032, 1.0)]
    lathe(m, [(r, y0 + t * h, '%02x%02x%02x' % ((round(255 - 40 * abs(t - 0.5)),) * 3)) for r, t in steps], (x, 0, 0), sides, True)


def baluster_slabs(m, x0, x1, far=False, across=False):
    """Three precast slabs between two posts: rock-faced courses, a boat-shaped opening with small
    balusters, and on top a row of tall ones under a rail with knobs. `across` the street the turned
    parts have fewer sides, and `far` away they are only bars."""
    low, middle, top = 0.38, 0.885, PANELS['concrete_baluster'][1]
    count = max(1, round((x1 - x0 - 0.44) / PITCH) + 1)
    c = (x0 + x1) / 2
    at = [c + (k - (count - 1) / 2) * PITCH for k in range(count)]
    a, b = at[0] - 0.075, at[-1] + 0.075              # the tall opening
    y0, y1 = low + 0.176, low + 0.44                  # the opening of the middle slab, wide at the top
    reach = min(0.27, (b - a) * 0.2)
    curve = [(a + 0.06 + reach * (1 - math.sin(t)), y0 + (y1 - y0) * (1 - math.cos(t)) / (1 - math.cos(1.3))) for t in [1.3 * k / 5 for k in range(6)]]
    boat = [*curve[::-1], *[(2 * c - x, y) for x, y in curve]]
    slab = Polygon([(x0, -0.3), (x1, -0.3), (x1, top - 0.07), (x0, top - 0.07)])
    tall = Polygon([(a + 0.03, middle + 0.06), (b - 0.03, middle + 0.06), (b, top - 0.115), (a, top - 0.115)])
    face = slab.difference(tall).difference(Polygon(boat))
    for s in (1, -1):
        m.paint('Concrete', 'e6e6e6', tinted=True)
        m.flat(face, lambda x, y: (x, y, s * 0.024), s)
    m.paint('Concrete', 'c9c9c9', tinted=True)
    for ring in (list(tall.exterior.coords), list(Polygon(boat).exterior.coords)):
        inside = Polygon(ring).centroid
        for (xa, ya), (xb, yb) in zip(ring, ring[1:]):
            towards(m, [(xa, ya, 0.024), (xb, yb, 0.024), (xb, yb, -0.024), (xa, ya, -0.024)], (inside.x - (xa + xb) / 2, inside.y - (ya + yb) / 2, 0))
    m.paint('Concrete', 'f2f2f2', tinted=True)
    m.quad((x0, top - 0.07, 0.024), (x1, top - 0.07, 0.024), (x1, top - 0.07, -0.024), (x0, top - 0.07, -0.024))
    # Smooth rims: foot and head of every slab, with an open joint between two slabs.
    bands = [(low - 0.05, low - 0.006), (low + 0.006, low + 0.062), (middle - 0.052, middle - 0.006), (middle + 0.006, middle + 0.058), (top - 0.112, top - 0.066)]
    for y, z in bands:
        m.box(x0, y, -0.036, x1, z, 0.036, 'lr' if not far else 'lrd')
    # Rock-faced blocks: a strip for each course, with bevelled edges.
    rows = [(low - 0.05 - 0.098 * (k + 1), low - 0.052 - 0.098 * k, x0, x1) for k in range(3)] + [(low + 0.066, low + 0.166, x0, x1)]
    for k in range(3):
        y = low + 0.17 + k * 0.09
        edge = max(x for x, yy in curve if yy >= y - 0.02) if k < 2 else curve[-1][0]
        rows += [(y, y + 0.086, x0, edge - 0.03), (y, y + 0.086, 2 * c - edge + 0.03, x1)]
    if a - x0 > 0.1:
        for k in range(4):
            y = middle + 0.064 + k * 0.078
            rows += [(y, y + 0.074, x0, a - 0.012), (y, y + 0.074, b + 0.012, x1)]
    for i, (y, z, xa, xb) in enumerate(rows):
        if xb - xa < 0.05:
            continue
        for s in (1, -1):
            m.paint('RockFace', 'fafafa', tinted=True)
            u, v = xa / 1.8 + (i % 2) * 0.0625, (i % 5 * 2 + 1.03) / 12
            q = [(xa, y + 0.012, s * 0.037), (xb, y + 0.012, s * 0.037), (xb, z - 0.012, s * 0.037), (xa, z - 0.012, s * 0.037)]
            uv = [(u, v + 0.078), (u + (xb - xa) / 1.8, v + 0.078), (u + (xb - xa) / 1.8, v), (u, v)]
            m.face(q if s > 0 else q[::-1], uv if s > 0 else uv[::-1])
            if far:
                continue
            for p, r, shade in ((y + 0.012, y, '8c8c8c'), (z - 0.012, z, 'ffffff')):
                m.paint('Concrete', shade, tinted=True)
                towards(m, [(xa, p, s * 0.037), (xb, p, s * 0.037), (xb, r, s * 0.024), (xa, r, s * 0.024)], (0, r - p, s * 0.01))
    for x in at:
        foot = y0
        if x < curve[0][0] or x > 2 * c - curve[0][0]:
            side = x if x < c else 2 * c - x
            foot = next((yy for xx, yy in curve if xx <= side), y1)
        for ya, yb in ((middle + 0.05, top - 0.1), (foot - 0.01, y1 + 0.01)):
            if yb - ya < 0.09:
                continue
            if far:
                m.paint('Plain', 'e4e4e4', tinted=True)
                m.box(x - 0.026, ya, -0.02, x + 0.026, yb, 0.02, 'dulr')
            else:
                turned(m, x, ya, yb, 4 if across else 6 if ya > middle else 5)
    if far:
        return
    knobs = round((x1 - x0 - 0.1) / PITCH)
    for k in range(knobs):
        x = c + (k - (knobs - 1) / 2) * PITCH
        if across:
            m.paint('Concrete', 'f4f4f4', tinted=True)
            m.box(x - 0.026, top - 0.07, -0.026, x + 0.026, top - 0.01, 0.026, 'd')
            continue
        lathe(m, [(0.02, top - 0.07, 'dedede'), (0.034, top - 0.028, 'fafafa'), (0.006, top, 'ffffff')], (x, 0, 0), 5, True)


@asset('concrete_baluster', 'concrete_baluster_across', 'concrete_baluster_far')
def concrete_baluster(m, name):
    """Fence of precast slabs with turned balusters, between plain square posts."""
    x, h = panel('concrete_baluster')
    baluster_slabs(m, -x + 0.07, x - 0.07, name.endswith('_far'), name.endswith('_across'))
    m.paint('Concrete', 'dadada', tinted=True)
    m.box(-x - 0.075, -0.3, -0.075, -x + 0.075, h + 0.015, 0.075, 'd')


def baluster_post(m, x, z, height=1.5, colour='8f897b', cap=True):
    """A post of the same fence where it turns or a gate hangs; most of them wear a flat hat."""
    m.paint('Concrete', mix(colour, '000000', 0.06))
    m.box(x - 0.085, -0.3, z - 0.085, x + 0.085, height, z + 0.085, 'd')
    if cap:
        m.paint('Concrete', mix(colour, 'ffffff', 0.1))
        m.box(x - 0.13, height, z - 0.13, x + 0.13, height + 0.03, z + 0.13, 'u')
        top = [(x - 0.13, height + 0.03, z + 0.13), (x + 0.13, height + 0.03, z + 0.13), (x + 0.13, height + 0.03, z - 0.13), (x - 0.13, height + 0.03, z - 0.13)]
        for p, q in zip(top, top[1:] + top[:1]):
            m.face([p, q, (x, height + 0.085, z)])


def uprights(m, x0, x1, foot, top, far=False):
    """A row of narrow upright boards with pointed tops."""
    n = max(1, round((x1 - x0) / 0.1))
    for k in range(n):
        a = x0 + (k + 0.5) * (x1 - x0) / n
        m.paint('Plain', ('ffffff', 'e6e6e6', 'f4f4f1', 'd6d6d2')[(k * 7) % 4], tinted=True)
        y, w = top - 0.012 * ((k * 5) % 3), 0.027
        for s in (1, -1):
            z = 0.011 * s
            shape = [(a - w, foot, z), (a + w, foot, z), (a + w, y - 0.045, z), (a, y, z), (a - w, y - 0.045, z)]
            m.face(shape if s > 0 else shape[::-1])
        if not far:
            for s in (-1, 1):
                towards(m, [(a + s * w, foot, 0.011), (a + s * w, foot, -0.011), (a + s * w, y - 0.045, -0.011), (a + s * w, y - 0.045, 0.011)], (s, 0, 0))


def upright_boards(m, x0, x1, far=False):
    """Upright boards above a plastered plinth with a tiled ledge."""
    m.paint('Plaster', 'd3d2cd')
    m.box(x0, -0.3, -0.1, x1, 0.24, 0.1, 'dlru')
    m.paint('Plain', '4a332b')
    m.box(x0, 0.24, -0.135, x1, 0.33, 0.135, 'lrd' if far else 'lr')
    if not far:
        m.paint('Boards', 'c4c4c4', tinted=True, turn=True)
        for y in (0.5, 1.02):
            m.box(x0, y, -0.035, x1, y + 0.06, -0.011, 'lr')
    uprights(m, x0, x1, 0.36, PANELS['slats_upright'][1], far)


@asset('slats_upright', 'slats_upright_far')
def slats_upright(m, name):
    x, _ = panel('slats_upright')
    upright_boards(m, -x, x, name.endswith('_far'))


@asset()
def lamp_bent(m):
    """Old steel lamp: a thick tube, a thinner one in it, bent over the street at the top."""
    m.paint('Plain', 'b08a68')
    m.tube((0, -0.3, 0), (0, 1.6, 0), 0.083, 8)
    m.paint('Plain', 'b59c7e')
    m.tube((0, 1.6, 0), (0, 5.62, 0), 0.081, 8, 0.076)
    m.paint('Plain', '8b8478')
    m.tube((0, 5.6, 0), (0, 5.68, 0), 0.085, 8, 0.058)
    points = [(0, 5.65, 0), (0, 7.45, 0), (0, 7.68, 0.06), (0, 7.86, 0.2), (0, 7.98, 0.38), (0, 8.55, 1.42)]
    for p, q in zip(points, points[1:]):
        m.tube(p, q, 0.05, 7)
    m.paint('Plain', 'b9bfc0')
    head = [(0.03, 0.0), (0.12, 0.1), (0.175, 0.36), (0.165, 0.62), (0.04, 0.76)]
    way = (0.0, 0.32, 0.947)
    at = lambda s, x, up: (x, 8.5 + s * way[1] + up * way[2], 1.36 + s * way[2] - up * way[1])
    for (r0, s0), (r1, s1) in zip(head, head[1:]):
        for k in range(8):
            a, b = k / 8 * 2 * math.pi, (k + 1) / 8 * 2 * math.pi
            flat = lambda v: v if v > 0 else v * 0.35
            q = [at(s0, math.cos(a) * r0, flat(math.sin(a)) * r0), at(s0, math.cos(b) * r0, flat(math.sin(b)) * r0), at(s1, math.cos(b) * r1, flat(math.sin(b)) * r1), at(s1, math.cos(a) * r1, flat(math.sin(a)) * r1)]
            m.paint('Plain', 'f1ead2' if math.sin((a + b) / 2) < -0.5 and s0 > 0.05 else 'd3d7d6')
            towards(m, q, (math.cos((a + b) / 2), math.sin((a + b) / 2) * way[2], -math.sin((a + b) / 2) * way[1]))


@asset()
def road_post(m):
    """White post that counts the hundreds of metres along a main road, with its red band."""
    for y0, y1, colour in ((-0.2, 0.55, 'f1f1ee'), (0.55, 0.76, 'c4302b'), (0.76, 0.88, 'f6f6f4')):
        m.paint('Plain', colour)
        m.box(-0.06, y0, -0.045, 0.06, y1, 0.045, 'du')
    top = [(-0.06, 0.88, 0.045), (0.06, 0.88, 0.045), (0.06, 0.93, -0.045), (-0.06, 0.93, -0.045)]
    m.face(top)
    m.face([(0.06, 0.88, -0.045), (-0.06, 0.88, -0.045), top[3], top[2]])
    for s, (a, b) in ((-1, (0, 3)), (1, (1, 2))):
        towards(m, [top[a], (s * 0.06, 0.88, -0.045), top[b]], (s, 0, 0))
    m.paint('Plain', '25272a')
    m.quad((-0.011, 0.26, 0.047), (0.011, 0.26, 0.047), (0.011, 0.38, 0.047), (-0.011, 0.38, 0.047))
    m.quad((-0.032, 0.345, 0.047), (-0.011, 0.36, 0.047), (-0.011, 0.38, 0.047), (-0.036, 0.357, 0.047))


@asset()
def net_curtain(m):
    """A square metre of net curtain, hung from its lower edge."""
    m.paint('ChainLink', 'ffffff', tinted=True)
    m.face([(-0.5, 0, 0), (0.5, 0, 0), (0.5, 1, 0), (-0.5, 1, 0)], [(0, 1.3), (1.3, 1.3), (1.3, 0), (0, 0)])


@asset()
def dandelions(m):
    """A dozen dandelions that show between the blades."""
    r = random.Random(6)
    for _ in range(12):
        a, d, h = r.uniform(0, 6.28), 0.5 * math.sqrt(r.random()), r.uniform(0.08, 0.17)
        x, z, s = math.cos(a) * d, math.sin(a) * d, r.uniform(0.026, 0.04)
        m.paint('Plain', r.choice(['f3c81f', 'eebb14', 'f7d53a']))
        m.face([(x + math.cos(k * math.pi / 3) * s, h, z - math.sin(k * math.pi / 3) * s) for k in range(6)])
