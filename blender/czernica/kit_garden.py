"""More repeatable assets: panel fences, a parked lorry, and what a garden centre sells.

They were made for the two places in places.py. Same conventions as kit.py: front towards +z, foot
at the origin, `tinted` faces take the colour of each copy. Pots and trays stand in their hundreds,
so each of them has only a few dozen triangles.
"""
import math
import random

from kit import CONCRETE, PANELS, STEEL, asset, ball, leaf_card, lump, panel
from meshkit import linear, mix, towards, unit

PANELS.update({'panel_mesh': (2.5, 1.35), 'mesh_green': (2.5, 1.5), 'concrete_arch': (2.05, 2.0), 'concrete_plain': (2.05, 2.45), 'net_green': (2.5, 1.0)})


def lathe(m, profile, centre=(0, 0, 0), sides=10, tinted=False):
    """A turned shape: `profile` lists (radius, height, colour of the ring above it) from the foot up."""
    cx, cy, cz = centre
    for (r0, y0, colour), (r1, y1, _) in zip(profile, profile[1:]):
        m.paint('Plain', colour, tinted=tinted)
        lean = (r0 - r1) / max(1e-6, abs(y1 - y0) + abs(r1 - r0))
        for k in range(sides):
            a, b = k / sides * 2 * math.pi, (k + 1) / sides * 2 * math.pi
            na, nb = unit((math.cos(a), lean, -math.sin(a))), unit((math.cos(b), lean, -math.sin(b)))
            at = lambda ang, r, y: (cx + math.cos(ang) * r, cy + y, cz - math.sin(ang) * r)
            m.face([at(a, r0, y0), at(b, r0, y0), at(b, r1, y1), at(a, r1, y1)], None, [na, nb, nb, na])


# -- fences ----------------------------------------------------------------------------------------


@asset('panel_mesh', 'panel_mesh_far')
def panel_mesh(m, name):
    """Welded panel with two folds between box posts, on a concrete kerb."""
    x, h = panel('panel_mesh')
    far = name.endswith('_far')
    m.paint('Concrete', 'b3b0a8')
    m.box(-x, -0.3, -0.035, x, 0.15, 0.035, 'dlr')
    m.paint('Plain', 'ffffff', tinted=True)
    m.box(-x - 0.03, 0.0, -0.025, -x + 0.03, h + 0.03, 0.025, 'd')
    m.box(-x, h - 0.012, -0.008, x, h + 0.008, 0.008, 'lr')
    if far:
        return
    m.paint('WeldedMesh', 'ffffff', tinted=True)
    folds = [(0.17, 0.0), (0.3, 0.0), (0.34, 0.035), (0.38, 0.0), (h - 0.24, 0.0), (h - 0.2, 0.035), (h - 0.16, 0.0), (h, 0.0)]
    for (y0, z0), (y1, z1) in zip(folds, folds[1:]):
        m.face([(-x, y0, z0), (x, y0, z0), (x, y1, z1), (-x, y1, z1)], [(0, h - y0), (2 * x, h - y0), (2 * x, h - y1), (0, h - y1)])


@asset('mesh_green', 'mesh_green_far')
def mesh_green(m, name):
    """Chain-link without a kerb, on slim round posts darker than the wire."""
    x, h = panel('mesh_green')
    far = name.endswith('_far')
    m.paint('Plain', '6f8577', tinted=True)
    m.tube((-x, -0.2, 0), (-x, h + 0.05, 0), 0.026, 3 if far else 6, cap=not far)
    m.box(-x, h - 0.01, -0.004, x, h + 0.002, 0.004, 'lr')
    if far:
        return
    m.box(-x, 0.05, -0.003, x, 0.056, 0.003, 'lr')
    m.paint('ChainLink', 'ffffff', tinted=True)
    n, k = 2 * x / 0.5, h / 0.5
    m.face([(-x, 0.03, 0), (x, 0.03, 0), (x, h, 0), (-x, h, 0)], [(0, k), (n, k), (n, 0), (0, 0)])


@asset()
def net_green(m):
    """Tarpaulin tied to a fence, with a few folds."""
    x, h = panel('net_green')
    m.paint('Plain', 'ffffff', tinted=True)
    r = random.Random(5)
    cuts = [-x + k * 2 * x / 9 for k in range(10)]
    outs = [r.uniform(0.0, 0.05) for _ in cuts]
    for (a, p), (b, q) in zip(zip(cuts, outs), zip(cuts[1:], outs[1:])):
        for s in (1, -1):
            pts = [(a, 0.05, p + s * 0.004), (b, 0.05, q + s * 0.004), (b, h, 0.02 + s * 0.004), (a, h, 0.02 + s * 0.004)]
            m.face(pts if s > 0 else pts[::-1])


@asset()
def concrete_arch(m):
    """Precast wall panel with an arched top and raised frames, between square posts."""
    x, h = panel('concrete_arch')
    arch = [(x * math.cos(math.pi * k / 8), h - 0.28 + 0.28 * math.sin(math.pi * k / 8)) for k in range(9)]
    m.paint('Concrete', 'ffffff', tinted=True)
    m.extrude([(-x, -0.3), (x, -0.3), *arch], -0.03, 0.03)
    for s in (-1, 1):
        for y0, y1 in ((0.12, 0.52), (0.62, 1.02), (1.12, 1.6)):
            m.paint('SplitStone', 'f4f4f4', tinted=True)
            z = s * 0.045
            q = [(-x + 0.12, y0, z), (x - 0.12, y0, z), (x - 0.12, y1, z), (-x + 0.12, y1, z)]
            m.face(q if s > 0 else q[::-1])
    m.paint('Concrete', 'ededed', tinted=True)
    m.box(-x - 0.07, -0.3, -0.07, -x + 0.07, h - 0.2, 0.07, 'd')


@asset()
def concrete_plain(m):
    """Wall of smooth precast slabs, the topmost one arched, slotted into narrow posts."""
    x, h = panel('concrete_plain')
    crown = h - 0.5
    arch = [(x * math.cos(math.pi * k / 8), h - 0.17 + 0.17 * math.sin(math.pi * k / 8)) for k in range(9)]
    for s in (-1, 1):
        for k, shade in enumerate(('f2f2f2', 'fafafa', 'f0f0f0', 'f6f6f6')):
            m.paint('Concrete', shade, tinted=True)
            y0, y1 = k * crown / 4 - (0.3 if k == 0 else 0), (k + 1) * crown / 4 - 0.012
            q = [(-x, y0, s * 0.025), (x, y0, s * 0.025), (x, y1, s * 0.025), (-x, y1, s * 0.025)]
            m.face(q if s > 0 else q[::-1])
        m.paint('Concrete', 'dedede', tinted=True)
        m.flat([(-x, crown), (x, crown), *arch], lambda u, y: (u, y, s * 0.03), s)
        m.paint('Concrete', '8d8d8d', tinted=True)          # open joints between the slabs
        q = [(-x, 0, s * 0.02), (x, 0, s * 0.02), (x, crown, s * 0.02), (-x, crown, s * 0.02)]
        m.face(q if s > 0 else q[::-1])
    m.paint('Concrete', 'b9b9b9', tinted=True)
    for (xa, ya), (xb, yb) in zip(arch, arch[1:]):
        towards(m, [(xa, ya, 0.03), (xb, yb, 0.03), (xb, yb, -0.03), (xa, ya, -0.03)], (0, 1, 0))
    m.paint('Concrete', 'd2d2d2', tinted=True)
    m.box(-x - 0.06, -0.3, -0.06, -x + 0.06, h - 0.14, 0.06, 'd')


# -- the lorry -------------------------------------------------------------------------------------


def flank(m, outline, half, side, out=0.0):
    """A flat piece on the side of a vehicle: `outline` in (z, y), `half(y)` is the body's half width there."""
    m.flat(outline, lambda z, y: (side * (half(y) + out), y, z), -side)


def shell(m, outline, low, high, look, skip=()):
    """A body pressed from sheet: `outline` in (z, y) going round, half as wide as `low` at its foot and `high` at its top."""
    y0, y1 = min(y for _, y in outline), max(y for _, y in outline)
    half = lambda y: low + (high - low) * (y - y0) / (y1 - y0)
    middle_y, middle_z = (y0 + y1) / 2, sum(z for z, _ in outline) / len(outline)
    m.paint(*look)
    for side in (-1, 1):
        flank(m, outline, half, side)
    for i, ((za, ya), (zb, yb)) in enumerate(zip(outline, outline[1:] + outline[:1])):
        if i not in skip:
            quad = [(-half(ya), ya, za), (half(ya), ya, za), (half(yb), yb, zb), (-half(yb), yb, zb)]
            towards(m, quad, (0.0, (ya + yb) / 2 - middle_y, (za + zb) / 2 - middle_z))
    return half


def wheel(m, x, y, z, r, rim, side):
    """One tyre with a steel rim, its outer face towards `side` (-1 or 1)."""
    m.paint('Plain', '1b1c1e')
    m.tube((x - side * 0.2, y, z), (x, y, z), r, 12)
    for radius, colour, out in ((r, '1f2022', 0.0), (r * 0.68, rim, 0.006), (r * 0.42, mix(rim, '2a2a28', 0.45), 0.012), (r * 0.2, '2b2c2d', 0.02)):
        m.paint('Plain', colour)
        ring = [(x + side * out, y + math.sin(a) * radius, z + math.cos(a) * radius) for a in [k / 12 * 2 * math.pi for k in range(12)]]
        m.face(ring[::-1] if side > 0 else ring)


@asset()
def truck_sleeper(m):
    """White light lorry: cab with a sleeping pod on its roof, drop sides and a black tarpaulin box."""
    white, dark = ('Plain', 'f3f4f3'), ('Plain', '45484c')

    def block(side, x0, y0, z0, x1, y1, z1, skip=''):
        m.box(min(side * x0, side * x1), y0, z0, max(side * x0, side * x1), y1, z1, skip)

    def front(points, side=1):
        towards(m, [(side * x, y, z) for x, y, z in points], (0, 0, 1))
    # Cab: bonnet, windscreen, roof; darker plastic along the foot.
    half = shell(m, [(3.46, 0.62), (3.5, 0.98), (3.36, 1.1), (2.72, 1.38), (1.98, 2.16), (1.8, 2.24), (1.45, 2.24), (1.45, 0.62)], 1.0, 0.84, white, (7,))
    shell(m, [(3.5, 0.3), (3.58, 0.42), (3.58, 0.72), (3.44, 0.86), (3.1, 0.86), (3.06, 0.5), (3.06, 0.3)], 0.99, 0.96, dark, (6,))
    m.paint('Plain', '24272a')
    m.box(-0.96, 0.32, 1.45, 0.96, 0.64, 3.1, 'fu')

    def screen(t, out=0.012):
        return 1.38 + 0.78 * t + 0.69 * out, 2.72 - 0.74 * t + 0.72 * out
    low, high, sill = screen(0.05), screen(0.94), screen(-0.06, 0.013)
    m.paint('Glass', '39464d')
    m.pane((-0.82, *low), (0.82, *low), (0.76, *high), (-0.76, *high))
    m.paint('Plain', '202326')
    front([(-0.86, *sill), (0.86, *sill), (0.83, *low), (-0.83, *low)])
    for s in (-1, 1):
        m.paint('Glass', '2f3a41')
        flank(m, [(2.62, 1.36), (2.02, 2.0), (1.62, 2.03), (1.62, 1.33)], half, s, 0.008)
        m.paint('Plain', 'b9bcbc')         # the gaps around the door
        for z in (2.72, 1.56):
            flank(m, [(z, 0.72), (z + 0.02, 0.72), (z + 0.02, 1.3), (z, 1.3)], half, s, 0.008)
        m.paint('Plain', '2a2d30')         # handle, mirror
        flank(m, [(1.62, 1.12), (1.78, 1.12), (1.78, 1.2), (1.62, 1.2)], half, s, 0.01)
        block(s, 1.02, 1.32, 2.42, 1.28, 1.72, 2.56)
        m.paint('Plain', '34373b')
        flank(m, [(2.6 + math.cos(k / 8 * math.pi) * 0.52, 0.36 + math.sin(k / 8 * math.pi) * 0.52) for k in range(9)], lambda y: 1.004, s)
        m.paint('Plain', 'cfd6d8')         # headlight, wrapped around the corner
        flank(m, [(3.44, 0.86), (3.42, 1.06), (3.14, 1.2), (3.2, 0.98)], half, s, 0.01)
        front([(0.56, 0.84, 3.5), (0.95, 0.9, 3.48), (0.95, 1.06, 3.44), (0.6, 0.98, 3.52)], s)
        m.paint('Plain', 'e9e2c2')
        front([(0.72, 0.9, 3.515), (0.88, 0.92, 3.505), (0.88, 1.01, 3.485), (0.74, 0.98, 3.515)], s)
        for z in (2.6, -1.4):
            wheel(m, s * 0.98, 0.35, z, 0.35, 'b9ae93', s)
        m.paint('Plain', 'c9cccb')         # under-run bar
        block(s, 0.98, 0.44, -0.75, 1.03, 0.62, 1.0)
    # Grille with bright bars, plate without a number.
    m.paint('Plain', '1d1f21')
    front([(-0.5, 0.76, 3.592), (0.5, 0.76, 3.592), (0.56, 0.97, 3.53), (-0.56, 0.97, 3.53)])
    m.paint('Plain', 'aeb3b5')
    for y in (0.8, 0.86, 0.92):
        z = 3.6 - (y - 0.76) * 0.3
        front([(-0.5, y, z), (0.5, y, z), (0.5, y + 0.02, z - 0.005), (-0.5, y + 0.02, z - 0.005)])
    m.paint('Plain', 'e6e7e4')
    front([(-0.26, 0.44, 3.59), (0.26, 0.44, 3.59), (0.26, 0.55, 3.59), (-0.26, 0.55, 3.59)])
    # Sleeping pod: rounded nose, grey stripe, dark side windows.
    half = shell(m, [(1.42, 2.2), (2.55, 2.2), (2.86, 2.28), (3.0, 2.42), (2.98, 2.6), (2.72, 2.86), (2.3, 3.02), (1.42, 3.08)], 1.03, 0.86, white, (7,))
    shell(m, [(1.44, 2.32), (2.6, 2.32), (2.93, 2.36), (3.015, 2.44), (3.01, 2.5), (1.44, 2.44)], 1.022, 1.0, ('Plain', '6d7275'), (0, 4, 5))
    m.paint('Glass', '262c31')
    for s in (-1, 1):
        flank(m, [(1.62, 2.56), (2.3, 2.56), (2.12, 2.92), (1.62, 2.96)], half, s, 0.01)
    # Fairing between pod and box, load bed with drop sides, tarpaulin above.
    m.paint(*white)
    m.box(-1.06, 0.72, 1.3, 1.06, 3.14, 1.45, 'd')
    m.paint('Plain', 'c7cac8')
    m.box(-1.1, 0.98, -3.55, 1.1, 1.42, 1.28)
    m.paint('Plain', '3a3d40')
    m.box(-0.45, 0.62, -3.5, 0.45, 0.98, 1.3, 'u')
    m.paint('Plain', '2a2b2e')
    m.box(-1.09, 1.42, -3.54, 1.09, 3.22, 1.27, 'd')
    m.paint('Plain', '232427')
    m.box(-1.1, 3.16, -3.56, 1.1, 3.25, 1.29)
    level = lambda y: 1.1
    for s in (-1, 1):
        m.paint('Plain', '9ea3a4')         # posts of the drop side
        for z in (-3.55, -1.95, -0.35, 1.2):
            block(s, 1.1, 0.94, z, 1.13, 1.44, z + 0.08, 'b')
        m.paint('Plain', '34363a')         # folds of the sheet, eyelets along its edge
        for z in (-2.4, -1.2, 0.0):
            flank(m, [(z, 1.46), (z - 0.05, 1.46), (z - 0.05, 3.14), (z, 3.14)], level, s, -0.004)
        m.paint('Plain', 'd6d8d6')
        for k in range(16):
            z = -3.42 + k * 0.3
            flank(m, [(z, 1.47), (z - 0.05, 1.47), (z - 0.05, 1.52), (z, 1.52)], level, s)
        m.paint('Plain', '8c1f1f')
        towards(m, [(s * 0.85 + x, y, -3.56) for x, y in ((0.16, 0.76), (-0.16, 0.76), (-0.16, 0.92), (0.16, 0.92))], (0, 0, -1))


# -- plants in pots --------------------------------------------------------------------------------


def pot(m, r=0.15, h=0.26, colour='33302e', sides=6):
    """A plastic pot filled with soil."""
    m.paint('Plain', colour)
    m.tube((0, 0, 0), (0, h, 0), r * 0.78, sides, r)
    m.paint('Soil', '5a4634')
    m.face([(math.cos(a) * r * 0.97, h - 0.015, -math.sin(a) * r * 0.97) for a in [k / sides * 2 * math.pi for k in range(sides)]])


def sprays(m, picture, colour, y, wide, tall, count=3, turn=0.3, tinted=True, lean=0.0, normal=(0, 1, 0)):
    """Crossed pictures of leaves or flowers around a stem."""
    m.paint(picture, colour, tinted=tinted)
    for k in range(count):
        a = turn + k / count * math.pi
        out = (-math.sin(a) * lean, 0, math.cos(a) * lean)
        m.card((out[0], y, out[2]), (math.cos(a) * wide, 0, math.sin(a) * wide), (out[0], tall, out[2]), normal)


@asset()
def pot_shrub(m):
    """Young shrub or maple; the copy's colour is that of its leaves."""
    pot(m, 0.17, 0.28)
    sprays(m, 'FruitLeaves', 'e8e8e8', 0.66, 0.42, 0.46, 3)


@asset()
def pot_perennial(m):
    """Cushion of leaves below flowers in the copy's colour."""
    pot(m, 0.13, 0.2)
    sprays(m, 'FruitLeaves', '6f9048', 0.32, 0.26, 0.2, 2, 0.2, False)
    sprays(m, 'Blossoms', 'ffffff', 0.44, 0.24, 0.17, 3, 0.7)


@asset()
def pot_grass(m):
    pot(m, 0.15, 0.24)
    sprays(m, 'Plumes', 'ffffff', 0.62, 0.42, 0.42, 3)


@asset()
def pot_sapling(m):
    """Fruit tree on a cane, with a paper label."""
    pot(m, 0.18, 0.3)
    m.paint('Bark', '7d6650')
    m.tube((0, 0.25, 0), (0.02, 1.95, 0), 0.016, 4, 0.007)
    m.paint('Plain', 'c8a464')
    m.tube((0.05, 0.25, 0.02), (0.05, 1.7, 0.02), 0.008, 3)
    for y, size, turn in ((1.0, 0.3, 0.2), (1.35, 0.36, 1.3), (1.75, 0.34, 2.2)):
        sprays(m, 'FruitLeaves', 'f0f0f0', y, size, size, 2, turn)
    m.paint('Plain', 'f3f2ec')
    for s in (1, -1):
        q = [(-0.05, 0.78, 0.04), (0.06, 0.8, 0.05), (0.06, 0.93, 0.05), (-0.05, 0.91, 0.04)]
        m.face(q if s > 0 else q[::-1])


@asset()
def pot_conifer(m):
    """Small spruce or thuja cone."""
    pot(m, 0.17, 0.26)
    m.paint('Foliage', '3c5a2e', tinted=True)
    m.tube((0, 0.24, 0), (0, 0.55, 0), 0.24, 6, 0.27)
    m.paint('Foliage', '557a40', tinted=True)
    m.tube((0, 0.55, 0), (0, 1.25, 0), 0.27, 6, 0.02)
    sprays(m, 'Thuja', '6d9150', 0.72, 0.34, 0.5, 2)


@asset()
def pot_ball(m):
    """Clipped ball on a stem."""
    pot(m, 0.19, 0.3, '4a4d50')
    m.paint('Bark', '6e5a46')
    m.tube((0, 0.28, 0), (0, 0.85, 0), 0.022, 4)
    ball(m, (0, 1.1, 0), 0.32, 1.0, 'Foliage', '3f5e2c', '6d8f45', 1, 0.05)


@asset()
def pot_topiary(m):
    """Conifer cut into three cushions one above the other."""
    pot(m, 0.24, 0.34, '3a3c3f')
    m.paint('Bark', '6e5a46')
    m.tube((0, 0.3, 0), (0, 1.75, 0), 0.028, 4)
    for y, r in ((0.72, 0.34), (1.22, 0.27), (1.66, 0.2)):
        m.paint('Foliage', '446532', tinted=True)
        m.tube((0, y - r * 0.55, 0), (0, y, 0), r * 0.62, 7, r)
        m.paint('Foliage', '66893f', tinted=True)
        m.tube((0, y, 0), (0, y + r * 0.6, 0), r, 7, r * 0.3, cap=True)


@asset()
def pot_standard(m):
    """Young tree with a bare stem and a round crown of big leaves, tied to a cane."""
    pot(m, 0.2, 0.32)
    m.paint('Bark', '85705a')
    m.tube((0, 0.28, 0), (0.02, 1.62, 0), 0.018, 5, 0.013)
    m.paint('Plain', '8f9a8c')
    m.tube((0.06, 0.28, 0.02), (0.06, 1.75, 0.02), 0.009, 3)
    sprays(m, 'OakLeaves', 'e6e6e6', 1.78, 0.36, 0.3, 3)
    m.card((0, 1.8, 0), (0.36, 0.05, 0), (0, 0.04, -0.36), (0, 1, 0))
    m.paint('Plain', 'f3f2ec')
    for s in (1, -1):
        q = [(0.02, 1.1, 0.03), (0.12, 1.12, 0.04), (0.12, 1.24, 0.04), (0.02, 1.22, 0.03)]
        m.face(q if s > 0 else q[::-1])


@asset()
def hydrangea(m):
    """Panicle hydrangea: stiff stems with pale leaves, an upright cone of flowers on top of each."""
    pot(m, 0.2, 0.26, '26272a')
    sprays(m, 'FruitLeaves', '7f9c50', 0.5, 0.36, 0.3, 3, 0.1, False)
    sprays(m, 'FruitLeaves', '8fab5c', 0.76, 0.42, 0.26, 3, 0.6, False)
    r = random.Random(6)
    for k in range(14):
        a, reach = k * 2.4, 0.08 + 0.37 * math.sqrt((k + 0.3) / 14)
        x, z, y = math.cos(a) * reach, math.sin(a) * reach, 1.06 - reach * 0.85 + r.uniform(-0.06, 0.06)
        wide, turn = r.uniform(0.078, 0.1), r.uniform(0, 3)
        m.paint('Panicle', ('ffffff', 'fbeae4', 'fdfdf4', 'f6d6d4', 'ffffff')[k % 5], tinted=True)
        for b in (turn, turn + math.pi / 2):
            m.card((x, y, z), (math.cos(b) * wide, 0, math.sin(b) * wide), (x * 0.1, wide * r.uniform(1.1, 1.35), z * 0.1), unit((x, 0.5, z)))


@asset()
def fountain_grass(m):
    """Big tuft in a tub, with feathery ears in the copy's colour."""
    pot(m, 0.24, 0.32, '4c4640')
    sprays(m, 'Plumes', 'ffffff', 0.82, 0.62, 0.56, 4, 0.2)
    sprays(m, 'GrassTuft', 'c9c9c9', 0.6, 0.42, 0.34, 2, 0.8)


def tray(m, colour):
    m.paint('Plain', colour)
    m.box(-0.29, 0, -0.19, 0.29, 0.09, 0.19, 'd')


@asset()
def tray_heather(m):
    """Six pots of heather in a tray: upright sprigs thick with tiny flowers."""
    tray(m, '2f3133')
    for x in (-0.19, 0.0, 0.19):
        for z in (-0.09, 0.09):
            m.paint('Foliage', '55713c')
            m.tube((x, 0.08, z), (x, 0.17, z), 0.07, 5, 0.08)
            m.paint('Blossoms', 'ffffff', tinted=True)
            for a in (0.4, 1.97):
                m.card((x, 0.22, z), (math.cos(a) * 0.12, 0, math.sin(a) * 0.12), (0, 0.13, 0), (0, 1, 0))


@asset()
def tray_flowers(m):
    """Pansies or primroses in a tray, with a white label."""
    tray(m, '3a3432')
    m.paint('Foliage', '5c7f3e')
    m.quad((-0.27, 0.12, 0.17), (0.27, 0.12, 0.17), (0.27, 0.12, -0.17), (-0.27, 0.12, -0.17))
    m.paint('Blossoms', 'ffffff', tinted=True)
    for x in (-0.14, 0.14):
        m.card((x, 0.19, 0.0), (0.18, 0.0, 0), (0, 0.05, -0.2), (0, 1, 0))
        m.card((x, 0.18, 0.05), (0.17, 0, 0.03), (0, 0.09, 0), (0, 1, 0.3))
    m.paint('Plain', 'f4f3ee')
    for s in (1, -1):
        q = [(0.18, 0.12, 0.185), (0.26, 0.12, 0.185), (0.26, 0.3, 0.17), (0.18, 0.3, 0.17)]
        m.face(q if s > 0 else q[::-1])


@asset('tamarisk', 'tamarisk_far', 'tamarisk_blob')
def tamarisk(m, name):
    """Broad feathery shrub, 2.6 m high: fine needles on arching twigs."""
    if name.endswith('blob'):
        return lump(m, (0, 1.2, 0), 1.35, 1.25, '434e29', '707b42', 'tamarisk')
    far = name.endswith('far')
    r = random.Random('tamarisk')
    low, high = linear('3f4a26'), linear('7f8a4a')
    ball(m, (0, 1.05, 0), 0.75, 1.1, 'Foliage', '333c1f', '4d5a2c', 1, 0.2)
    for k in range(14 if far else 46):
        a, t = k * 2.39996, (k + 0.5) / (14 if far else 46)
        y = 0.35 + 2.0 * t
        reach = 1.35 * math.sqrt(max(0.03, 1 - ((y - 1.0) / 1.55) ** 2)) * r.uniform(0.75, 1.05)
        n = unit((math.cos(a), 0.7 * (y - 0.8), math.sin(a)))
        light = max(0.0, min(1.0, 0.25 + 0.3 * y + r.uniform(-0.15, 0.15)))
        leaf_card(m, r, (math.cos(a) * reach, y, math.sin(a) * reach), n, r.uniform(0.42, 0.62) * (1.5 if far else 1), 1.15,
                  [low[i] + (high[i] - low[i]) * light for i in range(3)], 'PineTuft')


# -- tools of the trade ----------------------------------------------------------------------------


@asset()
def nursery_table(m):
    """Bench with a mesh top and a raised rim, 2.4 m long."""
    m.paint('Plain', 'a3a8aa')
    for x in (-1.1, 0.0, 1.1):
        for z in (-0.5, 0.5):
            m.box(x - 0.02, -0.1, z - 0.02, x + 0.02, 0.68, z + 0.02, 'ud')
    m.paint('Boards', '9a958a')
    m.box(-1.2, 0.66, -0.6, 1.2, 0.72, 0.6)
    m.paint('Plain', 'c9cdce')
    for z in (-0.6, 0.6):
        m.box(-1.2, 0.72, z - 0.012, 1.2, 0.79, z + 0.012, 'dlr')


@asset()
def raised_bed(m):
    """Long bed with white boards, filled with dark matting."""
    m.paint('Boards', 'dedcd4', turn=True)
    m.box(-1.5, -0.1, -0.62, 1.5, 0.34, 0.62, 'du')
    m.box(-1.44, 0.2, -0.56, 1.44, 0.34, 0.56, 'udlrfb')
    m.paint('Plain', 'e7e5de')
    m.quad((-1.5, 0.34, 0.62), (1.5, 0.34, 0.62), (1.44, 0.34, 0.56), (-1.44, 0.34, 0.56))
    m.quad((1.5, 0.34, -0.62), (-1.5, 0.34, -0.62), (-1.44, 0.34, -0.56), (1.44, 0.34, -0.56))
    m.paint('Felt', '34363a')
    m.quad((-1.44, 0.29, 0.56), (1.44, 0.29, 0.56), (1.44, 0.29, -0.56), (-1.44, 0.29, -0.56))


@asset()
def big_bag(m):
    """Woven one-ton bag of bark or gravel, open at the top, with its four loops."""
    colour = 'ffffff'
    m.paint('Plain', colour, tinted=True)
    ring = [(-0.45, 0.42), (0.45, 0.42), (0.45, -0.42), (-0.45, -0.42)]
    belly = [(x * 1.12, z * 1.12) for x, z in ring]
    for y0, a, y1, b, shade in ((0.0, ring, 0.45, belly, 'dadada'), (0.45, belly, 0.92, ring, 'f2f2f2')):
        m.paint('Plain', shade, tinted=True)
        for k in range(4):
            j = (k + 1) % 4
            m.quad((a[k][0], y0, a[k][1]), (a[j][0], y0, a[j][1]), (b[j][0], y1, b[j][1]), (b[k][0], y1, b[k][1]))
    m.paint('Soil', '7b5a40')
    m.quad((-0.44, 0.86, 0.41), (0.44, 0.86, 0.41), (0.44, 0.86, -0.41), (-0.44, 0.86, -0.41))
    m.paint('Plain', '3f66a8')
    for x, z in ring:
        for s in (-1, 1):
            m.beam((x + s * 0.07, 0.88, z), (x, 1.12, z), 0.035, 0.01)


@asset()
def soil_bags(m):
    """Pallet with bags of potting soil in the copy's colour."""
    m.paint('Boards', 'b08d61', turn=True)
    m.box(-0.6, 0.0, -0.4, 0.6, 0.13, 0.4, 'd')
    r = random.Random(2)
    for layer in range(5):
        for k in range(2):
            x0, y0 = -0.6 + k * 0.6 + r.uniform(-0.02, 0.02), 0.13 + layer * 0.17
            m.paint('Plain', 'ffffff' if layer % 2 else 'e4e4e4', tinted=True)
            m.box(x0 + 0.01, y0, -0.41, x0 + 0.59, y0 + 0.155, 0.41, 'd')
            m.paint('Plain', 'f1efe6')
            m.quad((x0 + 0.12, y0 + 0.03, 0.413), (x0 + 0.48, y0 + 0.03, 0.413), (x0 + 0.48, y0 + 0.12, 0.413), (x0 + 0.12, y0 + 0.12, 0.413))


@asset()
def bag_pile(m):
    """Bags of soil and bark thrown on a heap, printed in bright colours."""
    r = random.Random(12)
    inks = ('2f6fb5', 'c8352f', 'e8c53a', '3f8f4a', '2f6fb5', 'd9652c')
    spots = [(-0.55, 0.0, -0.3), (0.2, 0.0, -0.35), (0.62, 0.0, 0.25), (-0.1, 0.0, 0.32), (-0.7, 0.0, 0.42), (-0.3, 0.16, -0.05), (0.35, 0.16, -0.05), (-0.45, 0.17, 0.3),
             (0.05, 0.31, 0.02), (-0.2, 0.44, -0.08)]
    for i, (x, y, z) in enumerate(spots):
        m.place(x, y, z, r.uniform(-1.6, 1.6))
        long, wide, high = 0.36, 0.23, r.uniform(0.15, 0.19)
        ring = lambda k, h: [(-long * k, h, wide * k), (long * k, h, wide * k), (long * k, h, -wide * k), (-long * k, h, -wide * k)]
        rings = [ring(0.86, 0.0), ring(1.0, high * 0.45), ring(0.8, high * 0.92)]
        ink = inks[i % len(inks)]
        for level, (low, top) in enumerate(zip(rings, rings[1:])):
            for k in range(4):
                j = (k + 1) % 4
                m.paint('Plain', ink if (k + level) % 3 == 0 else 'f1f1ee')
                m.quad(low[k], low[j], top[j], top[k])
        m.paint('Plain', 'f4f4f1')
        m.face(rings[2])
        up = lambda u, v: (u * long, high * 0.92 + 0.004, -v * wide)
        for u0, u1, v0, v1, colour in ((-0.7, -0.15, -0.66, 0.66, ink), (-0.05, 0.7, 0.1, 0.62, inks[(i + 1) % 6]), (-0.05, 0.5, -0.5, -0.1, inks[(i + 3) % 6])):
            m.paint('Plain', colour)
            m.quad(up(u0, v0), up(u1, v0), up(u1, v1), up(u0, v1))
    m.place()


@asset()
def wheelbarrow(m):
    m.paint('Plain', '8f9598')
    top, foot = [(-0.33, 0.62), (0.33, 0.62), (0.28, -0.42), (-0.28, -0.42)], [(-0.2, 0.36), (0.2, 0.36), (0.2, -0.25), (-0.2, -0.25)]
    for k in range(4):
        j = (k + 1) % 4
        a, b, c, d = (foot[k][0], 0.34, foot[k][1]), (foot[j][0], 0.34, foot[j][1]), (top[j][0], 0.62, top[j][1]), (top[k][0], 0.62, top[k][1])
        m.quad(a, b, c, d)
        m.quad(b, a, d, c)
    m.quad((-0.2, 0.345, 0.36), (0.2, 0.345, 0.36), (0.2, 0.345, -0.25), (-0.2, 0.345, -0.25))
    m.paint('Plain', '5c6468')
    for s in (-1, 1):
        m.tube((s * 0.1, 0.2, 0.75), (s * 0.27, 0.42, -0.9), 0.018, 5)
        m.tube((s * 0.22, 0.36, -0.2), (s * 0.24, 0.0, -0.32), 0.016, 5)
        m.paint('Plain', '2f5fa8')
        m.tube((s * 0.27, 0.42, -0.86), (s * 0.28, 0.44, -1.02), 0.026, 5, cap=True)
        m.paint('Plain', '5c6468')
    m.paint('Plain', '1f2022')
    m.tube((-0.045, 0.19, 0.76), (0.045, 0.19, 0.76), 0.19, 10)
    m.paint('Plain', 'b8322c')
    for s in (-1, 1):
        ring = [(s * 0.046, 0.19 + math.sin(a) * 0.12, 0.76 + math.cos(a) * 0.12) for a in [k / 8 * 2 * math.pi for k in range(8)]]
        m.face(ring[::-1] if s > 0 else ring)


@asset()
def a_frame(m):
    """Folding board on the sidewalk, chalked in green."""
    for s in (1, -1):
        q = lambda x0, y0, x1, y1, out: [(s * x0, y0, s * (0.3 - 0.26 * y0 / 1.1 + out)), (s * x1, y0, s * (0.3 - 0.26 * y0 / 1.1 + out)),
                                        (s * x1, y1, s * (0.3 - 0.26 * y1 / 1.1 + out)), (s * x0, y1, s * (0.3 - 0.26 * y1 / 1.1 + out))]
        m.paint('Plain', '2b2d2f')
        m.face(q(-0.32, 0.0, 0.32, 1.1, 0.0))
        m.paint('Plain', '4f7f4a')
        m.face(q(-0.26, 0.12, 0.26, 1.03, 0.006))
        m.paint('Plain', 'f2efe2')
        for y, w in ((0.86, 0.2), (0.7, 0.14), (0.54, 0.19), (0.38, 0.11)):
            m.face(q(-w, y, w, y + 0.06, 0.012))
    m.paint('Plain', '2b2d2f')
    for s in (-1, 1):
        m.beam((s * 0.3, 0.3, 0.2), (s * 0.3, 0.3, -0.2), 0.02, 0.03)


@asset()
def flower_box(m):
    """Dark box spilling over with flowers, 1 m long."""
    m.paint('Boards', '4b3529')
    m.box(-0.5, 0, -0.2, 0.5, 0.34, 0.2, 'd')
    m.paint('Foliage', '4f7034')
    m.box(-0.47, 0.34, -0.17, 0.47, 0.42, 0.17, 'd')
    sprays(m, 'FruitLeaves', '6d8f48', 0.48, 0.5, 0.2, 2, 0.12, False)
    m.paint('Blossoms', 'ffffff', tinted=True)
    for x, z, y in ((-0.3, 0.12, 0.5), (0.0, 0.16, 0.55), (0.3, 0.1, 0.5), (-0.15, -0.08, 0.6), (0.18, -0.06, 0.62)):
        m.card((x, y, z), (0.24, 0, 0.03), (0, 0.17, -0.09), (0, 0.8, 0.6))


@asset()
def parcel_lockers(m):
    """Wall of green parcel boxes in a dark frame, with a screen and a few stickers but without a brand."""
    m.paint('Plain', '4a4745')
    m.box(-2.36, 0, -0.38, 2.36, 0.1, 0.3, 'd')
    m.box(-2.36, 2.2, -0.42, 2.36, 2.3, 0.4)
    m.box(-2.36, 0.1, -0.38, -2.3, 2.2, 0.33, 'ud')
    m.box(2.3, 0.1, -0.38, 2.36, 2.2, 0.33, 'ud')
    m.paint('Plain', '2c5f3c')
    m.box(-2.3, 0.1, -0.35, 2.3, 2.2, 0.3, 'udlr')
    r = random.Random(4)
    for column in range(9):
        x0, y = -2.28 + column * 0.507, 0.12
        while y < 2.1:
            h = min(r.choice([0.14, 0.2, 0.2, 0.41]), 2.18 - y)
            m.paint('Plain', ('3f8453', '3a7c4d', '43895a')[(column * 2 + int(y * 10)) % 3])
            m.quad((x0 + 0.006, y + 0.005, 0.306), (x0 + 0.5, y + 0.005, 0.306), (x0 + 0.5, y + h - 0.005, 0.306), (x0 + 0.006, y + h - 0.005, 0.306))
            y += h
    for x0, y0, x1, y1, colour in ((0.06, 1.0, 0.34, 1.62, '24282a'), (0.1, 1.2, 0.3, 1.5, 'c76a8a'), (0.1, 1.5, 0.3, 1.58, '7fb3c9'), (-0.55, 1.78, 0.02, 2.14, '5b3a8c'), (0.04, 1.8, 0.42, 2.12, 'd9622c'),
                                   (0.54, 1.84, 0.86, 2.1, '2b3a30'), (-0.48, 1.98, -0.2, 2.06, 'c9b8e6'), (0.1, 1.98, 0.36, 2.06, 'f6d9c4'), (0.6, 2.02, 0.8, 2.06, 'dfe6df')):
        m.paint('Plain', colour)
        z = 0.311 if y1 - y0 > 0.25 and x1 - x0 > 0.21 else 0.316
        m.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))


@asset()
def marker_post(m):
    """Short concrete post with an orange plate: a gas or water main runs below."""
    m.paint('Concrete', CONCRETE)
    m.box(-0.06, -0.2, -0.05, 0.06, 0.95, 0.05, 'd')
    m.paint('Plain', 'e0912c')
    m.box(-0.08, 0.68, 0.05, 0.08, 0.86, 0.065, 'b')


@asset()
def utility_cabinet(m):
    m.paint('Plain', 'f4f5ef')
    m.box(-0.55, 0, -0.2, 0.55, 1.25, 0.2, 'd')
    m.paint('Plain', 'e2e4dd')
    m.box(-0.6, 1.25, -0.24, 0.6, 1.32, 0.24)
    m.paint('Plain', '6f7472')
    m.quad((-0.006, 0.05, 0.204), (0.006, 0.05, 0.204), (0.006, 1.22, 0.204), (-0.006, 1.22, 0.204))
    m.box(0.05, 0.62, 0.2, 0.08, 0.76, 0.23, 'b')


@asset()
def hydrant_red(m):
    m.paint('Plain', 'c22f2a')
    lathe(m, [(0.11, 0.0, 'b02a26'), (0.09, 0.12, 'c22f2a'), (0.08, 0.72, 'c22f2a'), (0.1, 0.78, 'd2413a'), (0.02, 0.93, 'd2413a')], sides=8)
    m.paint('Plain', STEEL)
    for s in (-1, 1):
        m.tube((s * 0.07, 0.6, 0), (s * 0.16, 0.6, 0), 0.045, 6, cap=True)
