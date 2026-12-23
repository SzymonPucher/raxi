"""More repeatable assets: what stands around on a farmyard, and the tunnel greenhouse.

Same conventions as kit.py: front towards +z, foot at the origin, `tinted` faces take the colour of
each copy. The tunnel is a function and not an asset, because every one has its own length.
"""
import math
import random

from shapely.geometry import Polygon, box

from kit import asset
from kit_garden import lathe
from meshkit import linear, mix, towards, unit

RUST, GALVANISED = '6f3128', 'a9afb2'


@asset()
def ibc_tank(m):
    """Thousand-litre water tank: white bottle in a cage of steel tubes on a pallet."""
    m.paint('Boards', '8d7a5e', turn=True)
    m.box(-0.6, 0.0, -0.5, 0.6, 0.14, 0.5, 'd')
    m.paint('Plain', 'e9ece8')
    m.box(-0.55, 0.15, -0.45, 0.55, 1.08, 0.45, 'd')
    m.paint('Plain', '2c2f31')
    m.tube((0, 1.08, 0), (0, 1.14, 0), 0.11, 8, cap=True)
    m.tube((-0.12, 0.24, 0.45), (-0.12, 0.24, 0.53), 0.05, 6, cap=True)
    m.paint('Plain', GALVANISED)
    for y in (0.17, 0.46, 0.76, 1.09):
        for z in (-0.49, 0.49):
            m.box(-0.59, y - 0.012, z - 0.01, 0.59, y + 0.012, z + 0.01, 'lr')
        for x in (-0.59, 0.59):
            m.box(x - 0.01, y - 0.012, -0.49, x + 0.01, y + 0.012, 0.49, 'fb')
    for z in (-0.49, 0.49):
        for x in (-0.59, -0.3, 0.0, 0.3, 0.59):
            m.box(x - 0.011, 0.15, z - 0.012, x + 0.011, 1.1, z + 0.012, 'ud')
    for x in (-0.59, 0.59):
        for z in (-0.17, 0.17):
            m.box(x - 0.012, 0.15, z - 0.011, x + 0.012, 1.1, z + 0.011, 'ud')


def tyre_on_axle(m, x, y, z, r, wide, rim):
    """A wheel standing upright, its axle along x."""
    side = 1 if x > 0 else -1
    m.paint('Plain', '1d1e20')
    m.tube((x - side * wide, y, z), (x, y, z), r, 12)
    for radius, colour, out in ((r, '232426', 0.0), (r * 0.58, rim, 0.006), (r * 0.2, '2b2c2d', 0.012)):
        m.paint('Plain', colour)
        ring = [(x + side * out, y + math.sin(a) * radius, z + math.cos(a) * radius) for a in [k / 12 * 2 * math.pi for k in range(12)]]
        m.face(ring[::-1] if side > 0 else ring)


@asset()
def trailer_box(m):
    """Small car trailer with a white sheet over its hoops, drawbar towards +z."""
    m.paint('Plain', GALVANISED)
    m.box(-0.72, 0.42, -1.3, 0.72, 0.82, 1.3)
    m.paint('Plain', '7f8589')
    for z in (-1.28, 0.0, 1.24):
        for s in (-1, 1):
            m.box(min(s * 0.72, s * 0.745), 0.42, z, max(s * 0.72, s * 0.745), 0.82, z + 0.05, 'lb' if s > 0 else 'rb')
    white = 'f4f5f2'
    section = [(-0.735, 0.76), (0.735, 0.76), (0.72, 1.3), (0.5, 1.42), (-0.5, 1.42), (-0.72, 1.3)]
    m.paint('Cloth', white)
    m.extrude(section, -1.32, 1.32)
    m.paint('Plain', 'c9ccc8')
    for z in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for s in (-1, 1):
            m.quad(*[(s * 0.738, y, z + dz * s) for y, dz in ((0.74, 0.012), (0.74, -0.012), (0.79, -0.012), (0.79, 0.012))])
    m.paint('Plain', '3b3e41')
    m.beam((0.0, 0.42, 1.3), (0.0, 0.42, 2.45), 0.07, 0.07)
    m.beam((-0.5, 0.42, 1.28), (0.0, 0.42, 2.1), 0.05, 0.06)
    m.beam((0.5, 0.42, 1.28), (0.0, 0.42, 2.1), 0.05, 0.06)
    m.tube((0.0, 0.0, 2.2), (0.0, 0.42, 2.2), 0.03, 6)
    for s in (-1, 1):
        tyre_on_axle(m, s * 0.95, 0.29, -0.1, 0.29, 0.17, 'c3c7c9')
        m.paint('Plain', '2a2c2e')          # mudguard
        arc = [(math.cos(a) * 0.36, 0.3 + math.sin(a) * 0.36) for a in [math.pi * k / 6 for k in range(7)]]
        for (za, ya), (zb, yb) in zip(arc, arc[1:]):
            x0, x1 = min(s * 0.74, s * 0.97), max(s * 0.74, s * 0.97)
            m.quad((x0, ya, za - 0.1), (x1, ya, za - 0.1), (x1, yb, zb - 0.1), (x0, yb, zb - 0.1))
        m.paint('Plain', '9c2320')
        towards(m, [(s * 0.62 + dx, y, -1.306) for dx, y in ((-0.07, 0.47), (0.07, 0.47), (0.07, 0.58), (-0.07, 0.58))], (0, 0, -1))


@asset()
def trailer_farm(m):
    """Old flat farm trailer, 6 m long: rusty frame, grey boards, two axles, drawbar towards +z."""
    m.paint('Plain', RUST)
    for x in (-0.62, 0.62):
        m.box(x - 0.05, 0.72, -2.95, x + 0.05, 0.9, 2.95, 'u')
    for z in (-2.95, -1.5, 0.0, 1.5, 2.9):
        m.box(-1.1, 0.8, z, 1.1, 0.9, z + 0.06, 'u')
    for s in (-1, 1):
        m.box(min(s * 1.08, s * 1.14), 0.84, -3.0, max(s * 1.08, s * 1.14), 1.02, 3.0)
    m.paint('Boards', '8c8375')
    m.quad((-1.08, 0.93, 3.0), (1.08, 0.93, 3.0), (1.08, 0.93, -3.0), (-1.08, 0.93, -3.0))
    m.paint('Plain', mix(RUST, '000000', 0.25))
    m.quad((-1.1, 0.9, -3.0), (1.1, 0.9, -3.0), (1.1, 0.9, 3.0), (-1.1, 0.9, 3.0))
    for z in (-3.0, 3.0):
        towards(m, [(-1.1, 0.84, z), (1.1, 0.84, z), (1.1, 1.02, z), (-1.1, 1.02, z)], (0, 0, z))
    m.paint('Plain', RUST)
    for s in (-1, 1):
        m.beam((s * 0.42, 0.62, 2.6), (0.0, 0.5, 4.5), 0.06, 0.08)
        for z in (-1.95, 1.95):
            tyre_on_axle(m, s * 1.02, 0.4, z, 0.4, 0.24, '8a3b2c')
    m.paint('Plain', '3a2a26')
    for z in (-1.95, 1.95):
        m.beam((-0.9, 0.42, z), (0.9, 0.42, z), 0.08, 0.08)
        m.box(-0.66, 0.44, z - 0.04, -0.58, 0.74, z + 0.04, 'ud')
        m.box(0.58, 0.44, z - 0.04, 0.66, 0.74, z + 0.04, 'ud')


@asset()
def tyre(m):
    """Old tyre lying on its side."""
    lathe(m, [(0.24, 0.0, '232528'), (0.33, 0.04, '1c1d1f'), (0.33, 0.16, '26282b'), (0.21, 0.2, '26282b')], sides=11)
    m.paint('Plain', '121314')
    for k in range(11):
        a, b = k / 11 * 2 * math.pi, (k + 1) / 11 * 2 * math.pi
        at = lambda ang, r, y: (math.cos(ang) * r, y, -math.sin(ang) * r)
        m.quad(at(b, 0.21, 0.02), at(a, 0.21, 0.02), at(a, 0.21, 0.2), at(b, 0.21, 0.2))


@asset('pallet_bricks', 'pallet_blocks')
def pallet(m, name):
    """Pallet with bricks or light concrete blocks, the topmost layer already begun."""
    brick = name == 'pallet_bricks'
    m.paint('Boards', 'a88c66', turn=True)
    m.box(-0.6, 0.0, -0.4, 0.6, 0.13, 0.4, 'd')
    look = ('Brick', 'b0573f') if brick else ('Slabs', 'e8e7e0')
    m.paint(*look)
    m.box(-0.56, 0.13, -0.37, 0.56, 0.78, 0.37, 'd')
    r = random.Random(name)
    size = (0.25, 0.09, 0.12) if brick else (0.36, 0.2, 0.24)
    for x, z in ((-0.36, -0.2), (-0.1, -0.22), (0.2, -0.18), (-0.32, 0.12), (0.02, 0.1)):
        x, z = x + r.uniform(-0.02, 0.02), z + r.uniform(-0.02, 0.02)
        m.paint('Plain', mix(look[1], r.choice(['5b2a20', 'ffffff', '7a4030'] if brick else ['c4c3bb', 'ffffff']), 0.25))
        m.box(x - size[0] / 2, 0.78, z - size[2] / 2, x + size[0] / 2, 0.78 + size[1], z + size[2] / 2, 'd')


@asset()
def crop_row(m):
    """Two metres of a bed with vegetables tied to strings: four plants, a few of the fruits ripe."""
    r = random.Random(31)
    for k in range(4):
        x = -0.75 + k * 0.5
        m.paint('Plain', '6d8a48')
        m.tube((x, 0.0, 0.0), (x + 0.02, 1.62, 0.0), 0.012, 3)
        m.paint('Plain', 'e6e4da')
        m.beam((x + 0.02, 1.6, 0.0), (x + 0.02, 2.25, 0.0), 0.008, 0.008)
        for y, wide, tall in ((0.34, 0.26, 0.3), (0.82, 0.32, 0.34), (1.32, 0.25, 0.32)):
            turn = r.uniform(0, 3.1)
            m.paint('FruitLeaves', r.choice(['7f9c4c', '8aa655', '6f8f45']))
            for a in (turn, turn + 1.57):
                m.card((x, y, 0.0), (math.cos(a) * wide, 0, math.sin(a) * wide), (0, tall, 0), (0, 1, 0))
        for _ in range(4):
            a, y, size = r.uniform(0, 6.28), r.uniform(0.3, 1.2), r.uniform(0.028, 0.042)
            m.paint('Plain', r.choice(['c8372b', 'c8372b', 'd8742f', '9fae4a']))
            cx, cz = x + math.cos(a) * 0.15, math.sin(a) * 0.15
            m.tube((cx, y - size, cz), (cx, y + size, cz), size, 5, cap=True)


# -- the tunnel greenhouse -------------------------------------------------------------------------


def hoop(half, height, steps, power=2.35):
    """Cross-section of a tunnel from one foot over the top to the other: points and normals as (v, y)."""
    out = []
    for k in range(steps + 1):
        a = math.pi * k / steps
        c, s = math.cos(a), max(0.0, math.sin(a))
        v, y = -half * math.copysign(abs(c) ** (2 / power), c), height * s ** (2 / power)
        nv, ny = math.copysign((abs(v) / half) ** (power - 1) / half, v), (y / height) ** (power - 1) / height
        size = math.hypot(nv, ny)
        out.append(((v, y), (nv / size, ny / size)))
    return out


def tunnel(m, length, half, height, bays, white='f1f3ee', door=(3.7, 2.5), steps=14):
    """Greenhouse of white cloth over steel hoops, along x with its middle at the origin.

    The near end (-x) is open: its door cloth is rolled up. The far end has a closed double door."""
    ribs, sag = hoop(half, height, steps), 0.05
    arc = [0.0]
    for (p, _), (q, _) in zip(ribs, ribs[1:]):
        arc.append(arc[-1] + math.dist(p, q))
    shade, bright = linear(mix(white, '6d7673', 0.55)), linear(white)
    m.paint('Cloth', white)
    tile, end = m.tile, length / 2
    at = lambda u, k, out: (u, ribs[k][0][1] + ribs[k][1][1] * out, ribs[k][0][0] + ribs[k][1][0] * out)

    def leaning(k, lean):
        return unit((lean, ribs[k][1][1], ribs[k][1][0]))
    for bay in range(bays):
        a, w = -end + length * bay / bays, length / bays
        # The cloth hangs a little between two hoops and lets their shadow through.
        rings = [(a, 0.0, 0.22, shade), (a + 0.28 * w, -sag, 0.06, bright), (a + 0.72 * w, -sag, -0.06, bright), (a + w, 0.0, -0.22, shade)]
        base = math.floor(a / tile)
        for k in range(steps):
            v0, v1 = arc[k] / tile, arc[k + 1] / tile
            for (u0, out0, lean0, c0), (u1, out1, lean1, c1) in zip(rings, rings[1:]):
                s0, s1 = u0 / tile - base, u1 / tile - base
                m.face([at(u0, k, out0), at(u0, k + 1, out0), at(u1, k + 1, out1), at(u1, k, out1)], [(s0, v0), (s0, v1), (s1, v1), (s1, v0)],
                       [leaning(k, lean0), leaning(k + 1, lean0), leaning(k + 1, lean1), leaning(k, lean1)], None, [c0, c0, c1, c1])
            # The same cloth from inside.
            near, far = (tuple(-x for x in leaning(i, 0)) for i in (k, k + 1))
            m.face([at(a, k, -0.06), at(a + w, k, -0.06), at(a + w, k + 1, -0.06), at(a, k + 1, -0.06)], [(1.3, v0), (0.0, v0), (0.0, v1), (1.3, v1)], [near, near, far, far])
    # Hoops: a darker line where they press against the cloth, the steel itself inside.
    for bay in range(bays + 1):
        u = -end + length * bay / bays
        inside = u + (0.05 if bay == 0 else -0.05 if bay == bays else 0.0)
        m.paint('Cloth', mix(white, '5f6865', 0.6))
        for k in range(steps):
            m.quad(at(u - 0.04, k, 0.012), at(u - 0.04, k + 1, 0.012), at(u + 0.04, k + 1, 0.012), at(u + 0.04, k, 0.012))
        m.paint('Plain', 'b7bcbd')
        for k in range(steps):
            m.tube(at(inside, k, -0.09), at(inside, k + 1, -0.09), 0.028, 3)
        if 0 < bay < bays:
            m.tube((u, height * 0.91, -half * 0.48), (u, height * 0.91, half * 0.48), 0.018, 3)
    m.paint('Plain', 'b7bcbd')
    for k in (steps // 4, steps // 2, steps - steps // 4):
        m.tube(at(-end, k, -0.14), at(end, k, -0.14), 0.022, 4)
    # The battens that clamp the cloth along both sides, and the soil that holds its edge down.
    for side in (0, steps - 1):
        low, high = at(-end, side, 0.012), at(-end, side + 1, 0.012)
        foot, top = (low, high) if low[1] < high[1] else (high, low)
        t = min(1.0, 0.95 / (top[1] - foot[1]))
        z, y = foot[2] + (top[2] - foot[2]) * t, foot[1] + (top[1] - foot[1]) * t
        m.paint('Plain', 'c3c8c5')
        towards(m, [(-end, y - 0.03, z), (end, y - 0.03, z), (end, y + 0.03, z), (-end, y + 0.03, z)], (0, 0, z))
    ends(m, [p for p, _ in ribs], end, height, white, door)


def ends(m, outline, end, height, white, door):
    """Both end walls: the open one towards -x, the closed one towards +x."""
    wide, tall = door
    arch = Polygon(outline)
    hole = box(-wide / 2, -0.1, wide / 2, tall)
    grey = mix(white, '9aa09c', 0.16)
    for u, shape in ((-end, arch.difference(hole)), (end, arch)):
        s = -1 if u < 0 else 1
        for out, facing, colour in ((0.0, -s, white), (-0.02, s, grey)):
            m.paint('Cloth', colour)
            m.flat(shape, lambda v, y, u=u + s * out: (u, y, v), facing)
    m.paint('Plain', 'c2c7c6')
    for v in (-wide / 2, wide / 2):
        m.box(-end - 0.03, -0.1, v - 0.035, -end + 0.05, tall + 0.05, v + 0.035, 'd')
    m.box(-end - 0.03, tall, -wide / 2, -end + 0.05, tall + 0.06, wide / 2, 'fb')
    m.paint('Cloth', mix(white, '8b928f', 0.3))                 # the door cloth, rolled up
    m.tube((-end - 0.13, tall + 0.02, -wide / 2 - 0.12), (-end - 0.13, tall + 0.02, wide / 2 + 0.12), 0.115, 9, cap=True)
    m.tube((-end - 0.13, tall + 0.02, wide / 2 + 0.12), (-end - 0.13, tall + 0.02, -wide / 2 - 0.12), 0.114, 9, cap=True)
    m.paint('Plain', '3f6f96')
    for v in (-wide * 0.32, wide * 0.32):
        m.box(-end - 0.255, tall - 0.12, v - 0.02, -end - 0.235, tall + 0.14, v + 0.02)
    # Closed door: two leaves with a frame of battens, a zip between them, a vent above.
    m.paint('Plain', 'c2c7c6')
    for v in (-wide / 2, 0.0, wide / 2):
        m.box(end, 0.0, v - 0.03, end + 0.035, tall - 0.2, v + 0.03, 'ld')
    for y in (0.08, 1.1, tall - 0.2):
        m.box(end, y - 0.03, -wide / 2, end + 0.03, y + 0.03, wide / 2, 'lfb')
    for v0, v1 in ((-wide / 2, 0.0), (0.0, wide / 2)):
        m.beam((end + 0.012, 0.1, v0), (end + 0.012, 1.08, v1), 0.02, 0.05)
    m.paint('Plain', '3c4247')
    m.box(end + 0.035, 1.0, -0.12, end + 0.06, 1.16, -0.06, 'l')
    m.paint('Plain', '5d6a66')
    towards(m, [(end + 0.006, tall + 0.08, -0.45), (end + 0.006, tall + 0.08, 0.45), (end + 0.006, tall + 0.4, 0.45), (end + 0.006, tall + 0.4, -0.45)], (1, 0, 0))
