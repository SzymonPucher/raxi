"""Things that stand in the streets more than once: trees, shrubs, lamps, poles, signs, bins, parked cars.

Each is modelled around its own foot, looking south (+z). The game stands copies of them at the places
listed by build.py. A tree has a closed, leaf-textured body and loose twigs around it that only appear
close to the camera, so a row of trees costs little and still has no hard edges. Far away a simpler
body takes over, and small things are left out.
"""
import functools
import math
import random

from mesh import Model, linear, mix, scale, unit

KIT = {}


def kit(function):
    KIT[function.__name__] = function
    return function


def small(function):
    """For things that are left out far away."""
    @functools.wraps(function)
    def build(m):
        with m.seen('mid'):
            function(m)
    return build


def pole(height, r, picture, colour):
    """For lamps and power poles, of which only the pole is left far away."""
    def wrap(function):
        @functools.wraps(function)
        def build(m):
            small(function)(m)
            with m.seen('far'):
                m.paint(picture, colour)
                m.tube((0, -0.2, 0), (0, height, 0), r, 3)
        return build
    return wrap


def models():
    out = {}
    for name, function in KIT.items():
        m = Model(name, 'kit')
        function(m)
        out[name] = m
    return out


# -- plants ----------------------------------------------------------------------------------------

def body(m, centre, radii, colour, seed, sides=8, rings=4, rough=0.14, dark=0.5, light=1.12, taper=0.0, far=(5, 3), foot=None):
    """An uneven body of leaves. `taper` above 0 narrows it towards the top, `far` are the sides and rings of its stand-in
    far away, `foot` is the height at which it stands on the ground."""
    with m.seen('mid'):
        hull(m, centre, radii, colour, seed, sides, rings, rough, dark, light, taper, foot=foot)
    if far:
        with m.seen('far'):
            hull(m, centre, [r * 1.05 for r in radii], colour, seed, *far, rough * 0.6, dark, light, taper, foot=foot)


def hull(m, centre, radii, colour, seed, sides, rings, rough, dark, light, taper=0.0, picture='Foliage', foot=None):
    """A closed body, or with a `foot` one that is open below, because nobody sees it from underneath."""
    r = random.Random(f'body{seed}')
    cx, cy, cz = centre
    rx, ry, rz = radii
    m.paint(picture, colour, tint=True)
    grid = []
    for i in range(rings + 1):
        a = math.pi * (i / rings - 0.5)
        row = []
        turn = r.uniform(0, 0.4)
        for k in range(sides):
            b = (k + turn) / sides * 2 * math.pi
            q = 1 + r.uniform(-rough, rough)
            t = i / rings
            width = math.cos(a) ** 0.8 * (1 - taper * t) * q if 0 < i < rings else 0.0
            y = cy + math.sin(a) * ry * (1 + r.uniform(-rough, rough) * 0.5)
            p = (cx + math.sin(b) * rx * width, foot if foot is not None and i == 1 else y, cz + math.cos(b) * rz * width)
            n = unit((math.sin(b) * math.cos(a), math.sin(a) * 0.8 + 0.25, math.cos(b) * math.cos(a)))
            row.append((p, n, (dark + (light - dark) * t ** 0.8) * (1 + r.uniform(-0.07, 0.07))))
        grid.append(row)
    around = max(1, round(2 * math.pi * max(rx, rz) / m.tile))
    down = max(1.0, math.pi * ry / m.tile)
    for i in range(0 if foot is None else 1, rings):
        for k in range(sides):
            q = (k + 1) % sides
            u0, u1, v0, v1 = k / sides * around, (k + 1) / sides * around, (1 - i / rings) * down, (1 - (i + 1) / rings) * down
            corners = [(grid[i][k], u0, v0), (grid[i][q], u1, v0), (grid[i + 1][q], u1, v1), (grid[i + 1][k], u0, v1)]
            if i == 0:
                corners = [corners[0], corners[2], corners[3]]
            elif i == rings - 1:
                corners = corners[:3]
            m.face([c[0][0] for c in corners], [(c[1], c[2]) for c in corners], [c[0][2] for c in corners], [c[0][1] for c in corners])


def twigs(m, picture, colour, centre, radii, count, size, seed, low=-0.55, out=0.96, droop=0.0, taper=0.0):
    """Leaf pictures scattered over a body, facing outwards."""
    r = random.Random(f'twigs{seed}')
    cx, cy, cz = centre
    rx, ry, rz = radii
    m.paint(picture, colour, tint=True)
    for i in range(count):
        y = low + (0.97 - low) * (i + 0.5) / count
        a = i * 2.39996 + r.uniform(-0.3, 0.3)
        flat = math.sqrt(max(0.0, 1 - y * y))
        n = unit((math.sin(a) * flat, y * 0.8 + 0.15, math.cos(a) * flat))
        w = (1 - taper * (y + 1) / 2) * out
        p = (cx + math.sin(a) * flat * rx * w, cy + y * ry * out, cz + math.cos(a) * flat * rz * w)
        side = unit((math.cos(a) + r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), -math.sin(a) + r.uniform(-0.5, 0.5)))
        up = unit((n[1] * side[2] - n[2] * side[1], n[2] * side[0] - n[0] * side[2], n[0] * side[1] - n[1] * side[0]))
        s = size * r.uniform(0.8, 1.25)
        tip = (up[0] * s, up[1] * s - droop * s, up[2] * s)
        m.card(p, (side[0] * s, side[1] * s, side[2] * s), tip, n, 0.62 + 0.5 * (y + 1) / 2 + r.uniform(-0.08, 0.08))


def trunk(m, height, r, colour='5e4c3c', lean=0.0, boughs=0, seed=0, r2=None, picture='Bark', sides=5):
    q = random.Random(f'trunk{seed}')
    m.paint(picture, colour)
    top = (lean, height, lean * 0.5)
    with m.seen('mid'):
        m.tube((0, -0.2, 0), top, r, sides, r2 or r * 0.55)
        for k in range(boughs):
            a = k * 2.4 + q.uniform(-0.4, 0.4)
            y = height * q.uniform(0.6, 0.85)
            m.tube((lean * y / height, y, 0), (math.sin(a) * height * 0.3, y + height * 0.32, math.cos(a) * height * 0.3), r * 0.45, 3, r * 0.2)
    with m.seen('far'):
        m.tube((0, -0.2, 0), top, r, 3, r2 or r * 0.55)


def broadleaf(m, height, wide, foot, colour, seed, picture='OakLeaves', bark='5e4c3c', twig=1.25, count=26, second=True, droop=0.0, thick=0.2):
    """A crown of one large and one smaller body on a trunk; `foot` is where the crown starts. Small trees have only the one."""
    r = random.Random(f'leaf{seed}')
    ry = (height - foot) / 2
    trunk(m, foot + ry * 0.7, thick, bark, r.uniform(-0.2, 0.2), 2 if second else 0, seed)
    c = (r.uniform(-0.2, 0.2), foot + ry, r.uniform(-0.2, 0.2))
    body(m, c, (wide * 0.86, ry * 0.9, wide * 0.86), colour, seed, 8 if second else 7, far=(6, 3) if second else (5, 3))
    twigs(m, picture, colour, c, (wide * 0.9, ry * 0.93, wide * 0.9), count, twig, seed, droop=droop)
    if second:
        a = r.uniform(0, 6.28)
        d = (math.sin(a) * wide * 0.55, foot + ry * 0.72, math.cos(a) * wide * 0.55)
        body(m, d, (wide * 0.52, ry * 0.5, wide * 0.52), colour, seed + 50, 7, 3)
        twigs(m, picture, colour, d, (wide * 0.56, ry * 0.54, wide * 0.56), count // 3, twig * 0.9, seed + 50, low=-0.7, droop=droop)


@kit
def maple(m):
    broadleaf(m, 10.5, 3.7, 2.3, '5d8438', 1, count=30, twig=1.35, thick=0.22)


@kit
def gold(m):
    """A maple in autumn."""
    broadleaf(m, 10.5, 3.6, 2.4, 'd2a83c', 21, count=30, twig=1.35, thick=0.2)


@kit
def rust(m):
    broadleaf(m, 9.5, 3.4, 2.2, 'bd6e36', 22, count=28, twig=1.3, thick=0.2)


@kit
def oak(m):
    broadleaf(m, 12.5, 4.0, 3.0, '4f7532', 2, count=32, twig=1.5, bark='54473a', thick=0.27)


@kit
def ash(m):
    broadleaf(m, 11.5, 3.0, 3.2, '6d8f3f', 3, 'FruitLeaves', '6a5b4b', 1.3, 26, thick=0.2)


@kit
def pale(m):
    """An ash in October: loose, pale yellow leaves that come far down. Its colour comes mostly from the tint."""
    broadleaf(m, 11.0, 3.3, 1.3, 'f0e4aa', 23, 'FruitLeaves', '7d705f', 1.45, 32, thick=0.17)


@kit
def column(m):
    """Maples that grow as narrow columns."""
    trunk(m, 3.0, 0.1, '5a4a3c')
    body(m, (0, 4.9, 0), (1.12, 3.9, 1.12), '74803a', 4, 7, 5, 0.12, taper=0.35)
    twigs(m, 'OakLeaves', '74803a', (0, 4.9, 0), (1.15, 4.0, 1.15), 24, 0.95, 4, low=-0.9, taper=0.35)


@kit
def grove(m):
    """Three crowns grown together, for the back of a wood; their colours come mostly from the tint."""
    for k, (x, z, high, wide, colour) in enumerate(((-3.4, 0.6, 9.6, 3.0, 'a3b35c'), (0.4, -0.8, 12.0, 3.5, '9aa856'), (4.0, 0.7, 10.4, 3.0, 'b8ac54'))):
        c, r = (x, high * 0.6, z), (wide, high * 0.42, wide * 0.95)
        body(m, c, (r[0] * 0.92, r[1] * 0.95, r[2] * 0.92), colour, 30 + k, 7, 3, 0.22, 0.38, 1.1, far=(4, 3))
        twigs(m, 'OakLeaves', colour, c, r, 9, 1.75, 30 + k, low=-0.7)
    m.paint('Bark', '54473a')
    with m.seen('mid'):
        for x, z in ((-3.4, 0.6), (0.4, -0.8), (4.0, 0.7)):
            m.tube((x, -0.3, z), (x, 3.4, z), 0.17, 3)


@kit
def clump(m):
    """A tree at the edge of a wood, 9 m tall, whose leaves reach down to the ground. Side by side they make a closed green wall."""
    for k, (x, y, z, wide, high, colour) in enumerate(((0.0, 2.5, 0.0, 3.1, 3.0, '9aa65a'), (0.5, 6.0, -0.3, 2.5, 3.1, 'aab462'))):
        body(m, (x, y, z), (wide * 0.92, high, wide * 0.88), colour, 40 + k, 8 - k, 4, 0.22, 0.3 + 0.22 * k, 0.86 + 0.24 * k, far=(5 - k, 3),
             foot=None if k else -0.3)
        twigs(m, ('FruitLeaves', 'OakLeaves')[k], colour, (x, y, z), (wide, high * 0.98, wide * 0.96), 14 - k, 1.5, 40 + k, low=-0.55, out=0.98)


@kit
def birch(m):
    trunk(m, 8.0, 0.13, 'e4e2da', 0.3, 0, 5, 0.05, 'Plaster')
    body(m, (0.1, 6.9, 0), (1.75, 4.0, 1.75), '7c9a45', 5, 7, 5, 0.2, taper=0.3)
    twigs(m, 'BirchLeaves', '7c9a45', (0.1, 6.7, 0), (2.0, 4.3, 2.0), 30, 1.1, 5, low=-0.95, droop=0.35, taper=0.3)


@kit
def willow(m):
    broadleaf(m, 9.5, 4.3, 1.4, '7f9a4c', 6, 'WillowLeaves', '6a5c4a', 1.7, 34, droop=0.7, thick=0.3)


@kit
def acacia(m):
    """Robinia: a bare, forked trunk with a few loose clumps."""
    trunk(m, 7.0, 0.16, '4e4338', 0.5, 3, 7)
    for k, (x, y, z, w) in enumerate(((0.4, 8.4, 0.2, 2.1), (-1.7, 6.6, 0.8, 1.5), (1.5, 6.3, -1.4, 1.5))):
        body(m, (x, y, z), (w, w * 0.8, w), '6f8f42', 70 + k, 7, 3, 0.2)
        twigs(m, 'FruitLeaves', '6f8f42', (x, y, z), (w * 1.1, w * 0.9, w * 1.1), 11, 1.15, 70 + k, low=-0.8)


@kit
def fruit(m):
    broadleaf(m, 4.6, 1.9, 1.15, '688b3c', 8, 'FruitLeaves', '5b4b3d', 0.8, 18, False, thick=0.1)


@kit
def young(m):
    """A slim street tree on a thin trunk."""
    trunk(m, 2.6, 0.05, '665646', sides=4)
    body(m, (0, 3.6, 0), (0.95, 1.55, 0.95), '6f9240', 9, 7, 4, 0.15)
    twigs(m, 'BirchLeaves', '6f9240', (0, 3.6, 0), (1.0, 1.6, 1.0), 12, 0.7, 9, low=-0.85)


def conifer(m, height, wide, foot, colour, whorls, seed):
    """Boughs hanging in skirts around a dark core."""
    r = random.Random(f'conifer{seed}')
    trunk(m, foot + 0.6, 0.14, '4f4034')
    m.paint('Foliage', scale(colour, 0.8), tint=True)
    sides = 7
    for k in range(sides):
        a, b = k / sides * 2 * math.pi, (k + 1) / sides * 2 * math.pi
        for (y0, w0, d0), (y1, w1, d1) in zip(((foot, 0.80, 0.42), (foot + (height - foot) * 0.45, 0.47, 0.75)), ((foot + (height - foot) * 0.45, 0.47, 0.75), (height * 0.985, 0.0, 1.15))):
            p = [(math.sin(a) * wide * w0, y0, math.cos(a) * wide * w0), (math.sin(b) * wide * w0, y0, math.cos(b) * wide * w0),
                 (math.sin(b) * wide * w1, y1, math.cos(b) * wide * w1), (math.sin(a) * wide * w1, y1, math.cos(a) * wide * w1)]
            n = [unit((math.sin(q), 0.45, math.cos(q))) for q in (a, b, b, a)]
            uv = [(k * 0.8, y0 * -0.5), (k * 0.8 + 0.8, y0 * -0.5), (k * 0.8 + 0.8, y1 * -0.5), (k * 0.8, y1 * -0.5)]
            if w1 == 0.0:
                p, n, uv = p[:3], n[:3], uv[:3]
            m.face(p, uv, [d0, d0, d1, d1][:len(p)], n)
    m.paint('Skirt', colour, tint=True)
    sides = 6
    for i in range(whorls):
        t = i / whorls
        y1 = foot + (height - foot) * (t + 1.35 / whorls)
        y0 = foot + (height - foot) * t - 0.25
        w0, w1 = wide * (1 - t) ** 0.92 + 0.15, wide * max(0.0, 1 - (t + 1.35 / whorls)) * 0.55
        turn = r.uniform(0, 1)
        for k in range(sides):
            a, b = (k + turn) / sides * 2 * math.pi, (k + 1 + turn) / sides * 2 * math.pi
            dip = r.uniform(-0.25, 0.1)
            p = [(math.sin(a) * w0, y0 + dip, math.cos(a) * w0), (math.sin(b) * w0, y0 + dip, math.cos(b) * w0),
                 (math.sin(b) * w1, y1, math.cos(b) * w1), (math.sin(a) * w1, y1, math.cos(a) * w1)]
            n = [unit((math.sin(q), 0.5, math.cos(q))) for q in (a, b, b, a)]
            u0, u1 = k / 2, (k + 1) / 2
            shade = 0.7 + 0.45 * t
            m.face(p, [(u0, 1.0), (u1, 1.0), (u1, 0.0), (u0, 0.0)], [shade * 1.1] * 2 + [shade * 0.62] * 2, n)


@kit
def spruce(m):
    conifer(m, 11.0, 2.5, 0.7, '3f6138', 8, 10)


@kit
def fir(m):
    conifer(m, 6.0, 1.75, 0.35, '4b6c48', 6, 11)


@kit
def pine(m):
    trunk(m, 8.5, 0.17, '8a6147', 0.5, 2, 12, 0.1)
    for k, (x, y, z, w) in enumerate(((0.5, 9.7, 0.2, 2.0), (-1.2, 8.2, 0.7, 1.4), (1.6, 7.9, -0.9, 1.3))):
        body(m, (x, y, z), (w * 0.85, w * 0.55, w * 0.85), '4a6a3c', 120 + k, 7, 3, 0.2)
        twigs(m, 'PineTuft', '53753f', (x, y, z), (w, w * 0.65, w), 11, 0.95, 120 + k, low=-0.6)


@kit
def thuja(m):
    """A slim column, 3 m tall."""
    body(m, (0, 1.45, 0), (0.46, 1.55, 0.46), '4c6f36', 13, 6, 4, 0.08, 0.5, 1.1, 0.3, far=(5, 2), foot=-0.1)
    twigs(m, 'Thuja', '55793b', (0, 1.42, 0), (0.44, 1.55, 0.44), 13, 0.42, 13, low=-0.9, taper=0.3)


@kit
def tall_thuja(m):
    """An old thuja, 6 m tall, bare below."""
    trunk(m, 2.4, 0.09, '6a5243')
    body(m, (0, 3.75, 0), (0.78, 2.4, 0.78), '46682f', 21, 7, 4, 0.12, 0.45, 1.08, 0.4)
    twigs(m, 'Thuja', '507236', (0, 3.7, 0), (0.76, 2.4, 0.76), 16, 0.62, 21, low=-0.95, taper=0.4)


@kit
def cone(m):
    """A wider conical thuja, 2.2 m tall."""
    body(m, (0, 1.05, 0), (0.72, 1.15, 0.72), '5a7d38', 14, 6, 4, 0.08, 0.5, 1.12, 0.62, far=(5, 2), foot=-0.1)
    twigs(m, 'Thuja', '638a3e', (0, 1.05, 0), (0.70, 1.15, 0.70), 11, 0.42, 14, low=-0.8, taper=0.6)


@kit
def ball(m):
    """A clipped globe, 1.4 m across."""
    body(m, (0, 0.64, 0), (0.68, 0.7, 0.68), '5f8238', 15, 7, 4, 0.05, 0.5, 1.12, far=None, foot=-0.05)
    twigs(m, 'Thuja', '688c3e', (0, 0.64, 0), (0.62, 0.64, 0.62), 9, 0.4, 15, low=-0.5)


@kit
def bush(m):
    body(m, (0, 0.8, 0), (1.15, 0.95, 1.05), '5b7d38', 16, 7, 3, 0.2, 0.48, 1.1, far=(5, 3), foot=-0.1)
    twigs(m, 'FruitLeaves', '648a3d', (0, 0.85, 0), (1.15, 1.0, 1.05), 11, 0.72, 16, low=-0.35)


@kit
def thicket(m):
    """A large wild shrub, 3 m tall."""
    body(m, (0, 1.35, 0), (1.9, 1.6, 1.7), '58783a', 17, 8, 3, 0.24, 0.42, 1.08, foot=-0.2)
    twigs(m, 'BirchLeaves', '61833e', (0, 1.4, 0), (1.95, 1.7, 1.75), 15, 1.0, 17, low=-0.4)


@kit
def shrub(m):
    """A low shrub, 0.8 m tall."""
    body(m, (0, 0.33, 0), (0.62, 0.45, 0.58), '61803a', 18, 6, 3, 0.16, 0.5, 1.1, far=None, foot=-0.1)
    twigs(m, 'BirchLeaves', '6a8b40', (0, 0.36, 0), (0.6, 0.45, 0.56), 6, 0.42, 18, low=-0.2)


@kit
def roses(m):
    """A flowering shrub; the tint is the colour of the flowers."""
    m.paint('Foliage', '55753a')
    with m.seen('near'):
        m.tint = False
        hull(m, (0, 0.42, 0), (0.55, 0.5, 0.5), '55753a', 19, 6, 3, 0.15, 0.5, 1.0, foot=-0.05)
    m.faces = [(p, uv, c, mat.replace('.tint', ''), n) for p, uv, c, mat, n in m.faces]
    twigs(m, 'Blossoms', 'ffffff', (0, 0.48, 0), (0.55, 0.5, 0.5), 7, 0.36, 19, low=0.0)


@kit
def flowers(m):
    """A patch of low flowers."""
    r = random.Random('flowers')
    for k in range(5):
        x, z, s = r.uniform(-0.5, 0.5), r.uniform(-0.4, 0.4), r.uniform(0.22, 0.32)
        a = r.uniform(0, 3.1)
        m.paint('GrassTuft', '6f9446')
        m.card((x, s * 0.6, z), (math.cos(a) * s, 0, math.sin(a) * s), (0, s * 0.7, 0), (0, 1, 0))
        m.paint('Blossoms', 'ffffff', tint=True)
        m.card((x, s * 1.35, z), (s, 0.06, 0), (0, 0.12, -s), (0, 1, 0))


@kit
def grass(m):
    """Uncut grass, 0.9 m tall."""
    m.paint('GrassTuft', 'ffffff', tint=True)
    for k in range(3):
        a = k * 1.05 + 0.2
        c, s = math.cos(a) * 0.75, math.sin(a) * 0.75
        m.face([(-c, -0.05, -s), (c, -0.05, s), (c * 1.1, 0.9, s * 1.1), (-c * 1.1, 0.9, -s * 1.1)], [(0, 1), (1, 1), (1, 0), (0, 0)], [0.55, 0.55, 1.1, 1.1], [(0, 1, 0)] * 4)


@kit
def reeds(m):
    m.paint('GrassTuft', 'ffffff', tint=True)
    for k in range(4):
        a = k * 0.79 + 0.1
        c, s = math.cos(a) * 1.0, math.sin(a) * 1.0
        m.face([(-c, -0.05, -s), (c, -0.05, s), (c * 1.15, 1.9, s * 1.15), (-c * 1.15, 1.9, -s * 1.15)], [(0, 1), (1.5, 1), (1.5, 0), (0, 0)], [0.5, 0.5, 1.1, 1.1], [(0, 1, 0)] * 4)


# -- lamps and poles --------------------------------------------------------------------------------

@kit
@pole(4.4, 0.07, 'Plain', '8b9092')
def lamp_ball(m):
    """The 4.5 m lamps with a milky globe on the estates."""
    m.paint('Plain', '8b9092')
    m.tube((0, -0.2, 0), (0, 4.1, 0), 0.055, 5, 0.04)
    m.tube((0, -0.1, 0), (0, 0.9, 0), 0.085, 5)
    m.paint('Plain', '3f4447')
    m.tube((0, 4.05, 0), (0, 4.2, 0), 0.11, 6)
    globe(m, 4.42, 0.24, 'f2f1e6')


def globe(m, y, r, colour, x=0.0, z=0.0):
    m.paint('Plain', colour)
    sides, rings = 7, 4
    for i in range(rings):
        a, b = math.pi * (i / rings - 0.5), math.pi * ((i + 1) / rings - 0.5)
        for k in range(sides):
            c, d = k / sides * 2 * math.pi, (k + 1) / sides * 2 * math.pi
            pts = [(math.sin(c) * math.cos(a), math.sin(a), math.cos(c) * math.cos(a)), (math.sin(d) * math.cos(a), math.sin(a), math.cos(d) * math.cos(a)),
                   (math.sin(d) * math.cos(b), math.sin(b), math.cos(d) * math.cos(b)), (math.sin(c) * math.cos(b), math.sin(b), math.cos(c) * math.cos(b))]
            if i == 0:
                pts = [pts[0], pts[2], pts[3]]
            elif i == rings - 1:
                pts = pts[:3]
            m.face([(x + p[0] * r, y + p[1] * r, z + p[2] * r) for p in pts], [(0, 0)] * len(pts), None, pts)


@kit
@pole(4.3, 0.08, 'Plain', '24382f')
def lamp_iron(m):
    """Cast-iron lamps of the old town, with baskets of pink flowers."""
    m.paint('Plain', '24382f')
    m.tube((0, -0.2, 0), (0, 0.75, 0), 0.15, 6, 0.09)
    m.tube((0, 0.75, 0), (0, 3.9, 0), 0.06, 5, 0.045)
    m.tube((-0.75, 3.05, 0), (0.75, 3.05, 0), 0.025, 4)
    for x in (-0.6, 0.6):
        m.tube((x * 0.2, 2.6, 0), (x, 3.05, 0), 0.02, 3)
        m.paint('Foliage', '4e6e34')
        m.tube((x, 2.28, 0), (x, 2.62, 0), 0.1, 6, 0.27)
        m.paint('Blossoms', 'e88aa6')
        for a in (0.3, 1.35, 2.4):
            m.card((x, 2.68, 0), (math.cos(a) * 0.42, 0, math.sin(a) * 0.42), (0, 0.33, 0), (0, 1, 0))
        m.paint('Plain', '24382f')
    m.tube((0, 3.9, 0), (0, 4.05, 0), 0.13, 6, 0.17)
    globe(m, 4.27, 0.24, 'f4f1e2')
    m.paint('Plain', '24382f')
    m.tube((0, 4.47, 0), (0, 4.62, 0), 0.12, 6, 0.0)


@kit
@pole(8.0, 0.08, 'Plain', '9aa0a2')
def lamp_arm(m):
    """A tall steel street lamp; the arm reaches over the road (+z)."""
    m.paint('Plain', '9aa0a2')
    m.tube((0, -0.2, 0), (0, 7.6, 0), 0.085, 5, 0.055)
    m.tube((0, 7.55, 0), (0, 8.1, 1.6), 0.045, 4)
    m.paint('Plain', 'c9cccb')
    m.box(-0.13, 8.03, 1.45, 0.13, 8.17, 2.2, '')


@kit
@pole(10.4, 0.1, 'Plain', '99a0a3')
def lamp_double(m):
    """Lamps on the median of the main road, with an arm to either side (+-z)."""
    m.paint('Plain', '99a0a3')
    m.tube((0, -0.2, 0), (0, 10.2, 0), 0.11, 5, 0.065)
    for s in (-1, 1):
        m.tube((0, 10.1, 0), (0, 10.6, 1.9 * s), 0.05, 4)
        m.box(-0.15, 10.53, min(1.8 * s, 2.6 * s), 0.15, 10.68, max(1.8 * s, 2.6 * s), '')


def insulators(m, y, arm, pairs):
    m.paint('Plain', '5a5550')
    m.box(-arm, y - 0.06, -0.05, arm, y + 0.06, 0.05, '')
    m.paint('Plain', '7c4a38')
    for x in pairs:
        m.tube((x, y + 0.05, 0), (x, y + 0.22, 0), 0.045, 4)


@kit
@pole(8.8, 0.15, 'Concrete', 'b4b1a8')
def pole_concrete(m):
    """A tapered concrete power pole with a street lamp; wires run along x."""
    m.paint('Concrete', 'b4b1a8')
    m.tube((0, -0.3, 0), (0, 8.8, 0), 0.16, 4, 0.1, smooth=False)
    m.place(0, 0, 0, math.pi / 2)
    insulators(m, 8.5, 0.65, (-0.6, -0.2, 0.2, 0.6))
    m.place()
    m.paint('Plain', '9a9e9f')
    m.tube((0, 7.4, 0), (0, 7.8, 1.5), 0.035, 4)
    m.box(-0.12, 7.74, 1.35, 0.12, 7.88, 1.95, '')


@kit
@pole(8.6, 0.13, 'Bark', '7a6552')
def pole_wood(m):
    m.paint('Bark', '7a6552')
    m.tube((0, 0.9, 0), (0, 8.6, 0), 0.13, 5, 0.09)
    m.paint('Concrete', 'aca9a0')
    m.box(-0.11, -0.3, -0.24, 0.11, 1.5, -0.1)
    m.paint('Bark', '7a6552')
    m.tube((0, -0.2, 0), (0, 0.9, 0), 0.13, 5)
    m.place(0, 0, 0, math.pi / 2)
    insulators(m, 8.3, 0.55, (-0.5, -0.17, 0.17, 0.5))
    m.place()


@kit
def pole_a(m):
    """Two leaning wooden poles joined at the top."""
    m.paint('Bark', '7a6552')
    for x in (-1.1, 1.1):
        m.tube((x, -0.2, 0), (x * 0.06, 8.6, 0), 0.13, 5, 0.09)
    m.tube((-0.75, 2.9, 0), (0.75, 2.9, 0), 0.07, 4)
    m.place(0, 0, 0, math.pi / 2)
    insulators(m, 8.3, 0.55, (-0.5, -0.17, 0.17, 0.5))
    m.place()


# -- signs ------------------------------------------------------------------------------------------

def plate(m, y, shape, colour, z=0.045, size=1.0):
    """A sign face; the back is grey."""
    m.paint('Plain', colour)
    pts = [(x * size, y + v * size, z) for x, v in shape]
    m.face(pts)
    return pts


SQUARE = [(-0.3, -0.3), (0.3, -0.3), (0.3, 0.3), (-0.3, 0.3)]
TRIANGLE = [(-0.36, -0.22), (0.36, -0.22), (0.0, 0.4)]
YIELD = [(0.0, -0.4), (0.36, 0.22), (-0.36, 0.22)]
ROUND = [(math.cos(k * 0.7854) * 0.32, math.sin(k * 0.7854) * 0.32) for k in range(8)]


def sign_post(m, height=2.7):
    m.paint('Plain', '9b9fa0')
    m.tube((0, -0.2, 0), (0, height, 0), 0.032, 4)


def back(m, y, shape):
    m.paint('Plain', '8d9293')
    m.face([(x, y + v, 0.036) for x, v in reversed(shape)])


@kit
@small
def sign_parking(m):
    sign_post(m)
    back(m, 2.35, SQUARE)
    plate(m, 2.35, SQUARE, 'eef0ee')
    plate(m, 2.35, SQUARE, '1f5fae', 0.05, 0.9)
    m.paint('Plain', 'f4f4f0')
    m.box(-0.12, 2.17, 0.052, -0.05, 2.53, 0.056, 'dlrb')
    m.box(-0.05, 2.47, 0.052, 0.12, 2.53, 0.056, 'dlrb')
    m.box(-0.05, 2.32, 0.052, 0.12, 2.38, 0.056, 'dlrb')
    m.box(0.06, 2.38, 0.052, 0.12, 2.47, 0.056, 'dlrb')


@kit
@small
def sign_crossing(m):
    sign_post(m)
    back(m, 2.35, SQUARE)
    plate(m, 2.35, SQUARE, '1f5fae')
    plate(m, 2.33, TRIANGLE, 'f4f4f0', 0.05, 0.68)
    m.paint('Plain', '26282a')
    m.box(-0.03, 2.24, 0.052, 0.03, 2.42, 0.056, 'dlrb')


@kit
@small
def sign_warning(m):
    sign_post(m)
    back(m, 2.3, TRIANGLE)
    plate(m, 2.3, TRIANGLE, 'c22a2e')
    plate(m, 2.29, TRIANGLE, 'f0c62e', 0.05, 0.76)
    m.paint('Plain', '26282a')
    m.box(-0.14, 2.17, 0.052, 0.14, 2.23, 0.056, 'dlrb')


@kit
@small
def sign_yield(m):
    sign_post(m)
    back(m, 2.35, YIELD)
    plate(m, 2.35, YIELD, 'c22a2e')
    plate(m, 2.36, YIELD, 'f0c62e', 0.05, 0.72)


@kit
@small
def sign_speed(m):
    sign_post(m)
    back(m, 2.35, ROUND)
    plate(m, 2.35, ROUND, 'c22a2e')
    plate(m, 2.35, ROUND, 'f2f2ee', 0.05, 0.78)
    m.paint('Plain', '202224')
    m.box(-0.14, 2.24, 0.052, -0.03, 2.46, 0.056, 'dlrb')
    m.box(0.03, 2.24, 0.052, 0.14, 2.46, 0.056, 'dlrb')


@kit
@small
def delineator(m):
    """A white marker post with a red band beside a main road."""
    m.paint('Plain', 'f0f0ec')
    m.box(-0.06, -0.2, -0.03, 0.06, 1.05, 0.03, 'd')
    m.paint('Plain', 'c8342e')
    m.box(-0.065, 0.72, -0.035, 0.065, 0.9, 0.035, 'du')


def direction_sign(m, picture, wide, high, foot):
    """A large green sign on lattice posts beside a main road."""
    m.paint('Plain', 'a3a9ac')
    for x in (-wide * 0.3, wide * 0.3):
        m.tube((x, -0.2, -0.05), (x, foot + high * 0.92, -0.05), 0.07, 4)
        m.tube((x, -0.2, -0.95), (x, foot + high * 0.8, -0.1), 0.05, 3)
    m.paint(picture)
    m.pane((-wide / 2, foot, 0.06), (wide / 2, foot, 0.06), (wide / 2, foot + high, 0.06), (-wide / 2, foot + high, 0.06))
    m.paint('Plain', '8d9293')
    m.quad((wide / 2, foot, 0.04), (-wide / 2, foot, 0.04), (-wide / 2, foot + high, 0.04), (wide / 2, foot + high, 0.04))


@kit
def sign_west(m):
    direction_sign(m, 'SignWest', 3.7, 2.8, 1.7)


@kit
def sign_east(m):
    direction_sign(m, 'SignEast', 3.7, 2.8, 1.7)


@kit
def sign_town(m):
    direction_sign(m, 'SignTown', 3.7, 2.7, 1.7)


@kit
def sign_road(m):
    """A small green direction sign beside the main road."""
    m.paint('Plain', '9b9fa0')
    for x in (-0.8, 0.8):
        m.tube((x, -0.2, 0), (x, 3.5, 0), 0.05, 4)
    m.paint('SignSmall')
    m.pane((-1.2, 1.9, 0.07), (1.2, 1.9, 0.07), (1.2, 3.5, 0.07), (-1.2, 3.5, 0.07))
    m.paint('Plain', '8d9293')
    m.quad((1.2, 1.9, 0.055), (-1.2, 1.9, 0.055), (-1.2, 3.5, 0.055), (1.2, 3.5, 0.055))


@kit
def sign_lanes(m):
    m.paint('Plain', '9b9fa0')
    for x in (-1.0, 1.0):
        m.tube((x, -0.2, 0), (x, 3.7, 0), 0.05, 4)
    m.paint('SignLanes')
    m.pane((-1.5, 1.7, 0.07), (1.5, 1.7, 0.07), (1.5, 3.7, 0.07), (-1.5, 3.7, 0.07))
    m.paint('Plain', '8d9293')
    m.quad((1.5, 1.7, 0.055), (-1.5, 1.7, 0.055), (-1.5, 3.7, 0.055), (1.5, 3.7, 0.055))


def hoarding(m, y, wide, high, front, rear, colour):
    m.paint(front)
    m.pane((-wide / 2, y, 0.13), (wide / 2, y, 0.13), (wide / 2, y + high, 0.13), (-wide / 2, y + high, 0.13))
    m.paint(rear)
    m.pane((wide / 2, y, -0.13), (-wide / 2, y, -0.13), (-wide / 2, y + high, -0.13), (wide / 2, y + high, -0.13))
    m.paint('Plain', colour)
    m.box(-wide / 2 - 0.08, y - 0.08, -0.12, wide / 2 + 0.08, y + high + 0.08, 0.12, '')


@kit
def billboard(m):
    m.paint('Plain', '6b7377')
    for x in (-1.8, 1.8):
        m.box(x - 0.1, -0.3, -0.1, x + 0.1, 2.6, 0.1)
    hoarding(m, 2.5, 5.04, 2.38, 'Poster', 'PosterB', '8c9294')


@kit
def billboard_mast(m):
    m.paint('Plain', '7d8fa0')
    m.tube((0, -0.3, 0), (0, 6.4, 0), 0.32, 7)
    hoarding(m, 6.2, 7.2, 3.4, 'PosterB', 'Poster', '8c9294')


@kit
def signal(m):
    """Traffic lights on a mast with an arm over the road (+z)."""
    m.paint('Plain', '9aa0a2')
    m.tube((0, -0.2, 0), (0, 5.9, 0), 0.1, 5, 0.075)
    m.tube((0, 5.8, 0), (0, 6.1, 4.6), 0.065, 4)
    for y, z in ((2.5, 0.0), (5.55, 4.4)):
        m.paint('Plain', '2a2d2f')
        m.box(0.10, y, z - 0.15, 0.36, y + 0.95, z + 0.15, '')
        for k, colour in enumerate(('3fae5a', 'd2a634', 'd0342c')):
            m.paint('Plain', colour)
            c = y + 0.18 + k * 0.29
            m.quad((0.365, c - 0.09, z + 0.09), (0.365, c - 0.09, z - 0.09), (0.365, c + 0.09, z - 0.09), (0.365, c + 0.09, z + 0.09))


# -- small things -----------------------------------------------------------------------------------

@kit
def bin(m):
    """A wheeled bin; the tint is its colour."""
    with m.seen('near'):
        m.paint('Plain', 'ffffff', tint=True)
        b, t = 0.24, 0.29
        ring = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
            m.quad((ax * b, 0.06, az * b * 1.15), (bx * b, 0.06, bz * b * 1.15), (bx * t, 0.98, bz * t * 1.2), (ax * t, 0.98, az * t * 1.2), None, [0.75, 0.75, 1, 1])
        m.box(-0.31, 0.98, -0.40, 0.31, 1.06, 0.38, 'd')


@kit
def loose_bin(m):
    """A wheeled bin that the taxi can knock over, so it is closed on all sides; the tint is its colour."""
    m.paint('Plain', 'ffffff', tint=True)
    foot, rim, ring = (0.21, 0.24), (0.27, 0.35), [(-1, 1), (1, 1), (1, -1), (-1, -1)]
    for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
        m.quad((ax * foot[0], 0.06, az * foot[1]), (bx * foot[0], 0.06, bz * foot[1]), (bx * rim[0], 0.92, bz * rim[1]), (ax * rim[0], 0.92, az * rim[1]), None, [0.7, 0.7, 1, 1])
    m.quad((-0.21, 0.06, -0.24), (0.21, 0.06, -0.24), (0.21, 0.06, 0.24), (-0.21, 0.06, 0.24), None, [0.5] * 4)
    m.box(-0.3, 0.9, -0.38, 0.3, 0.955, 0.38, '', [0.85, 0.9])
    # The lid is highest in the middle, with a lip at the front to lift it by and the bar for pushing at the back.
    m.quad((-0.29, 0.955, 0.4), (0.29, 0.955, 0.4), (0.27, 1.05, 0.12), (-0.27, 1.05, 0.12))
    m.quad((-0.27, 1.05, 0.12), (0.27, 1.05, 0.12), (0.27, 1.05, -0.2), (-0.27, 1.05, -0.2))
    m.quad((-0.27, 1.05, -0.2), (0.27, 1.05, -0.2), (0.29, 0.955, -0.38), (-0.29, 0.955, -0.38), None, [0.9] * 4)
    for side in (-1, 1):
        m.towards([(side * 0.29, 0.955, 0.4), (side * 0.27, 1.05, 0.12), (side * 0.27, 1.05, -0.2), (side * 0.29, 0.955, -0.38)], (side, 0, 0), None, [0.85] * 4)
    m.beam((-0.24, 0.98, -0.45), (0.24, 0.98, -0.45), 0.04, 0.04)
    for x in (-0.22, 0.22):
        m.beam((x, 0.95, -0.36), (x, 0.98, -0.46), 0.04, 0.04)
    m.paint('Plain', '232527')
    for x in (-0.27, 0.27):
        m.tube((x - 0.03, 0.1, -0.25), (x + 0.03, 0.1, -0.25), 0.1, 8, cap=True)
        m.tube((x + 0.03, 0.1, -0.25), (x - 0.03, 0.1, -0.25), 0.1, 8, cap=True)


@kit
@small
def clothes_bin(m):
    m.paint('Plain', 'e6e6e2')
    m.box(-0.6, 0, -0.5, 0.6, 1.9, 0.5)
    with m.seen('near'):
        m.paint('Plain', 'c0282c')
        m.box(-0.35, 0.85, 0.505, 0.35, 1.05, 0.51, 'dlrb')
        m.box(-0.1, 0.6, 0.506, 0.1, 1.3, 0.512, 'dlrb')
        m.paint('Plain', '6d7174')
        m.box(-0.4, 1.45, 0.5, 0.4, 1.7, 0.6)


@kit
@small
def recycling(m):
    """A bell-shaped container; the tint is its colour."""
    m.paint('Plain', 'ffffff', tint=True)
    m.tube((0, 0.1, 0), (0, 1.0, 0), 0.68, 8, 0.72)
    m.tube((0, 1.0, 0), (0, 1.55, 0), 0.72, 8, 0.36, cap=True)


@kit
@small
def skip_bin(m):
    """The large steel bins of the housing estates; the tint is their colour."""
    m.paint('Ribs', 'ffffff', tint=True)
    m.box(-0.68, 0.15, -0.5, 0.68, 1.2, 0.5, 'du')
    m.paint('Plain', 'b9bcbc')
    m.quad((-0.7, 1.2, 0.52), (0.7, 1.2, 0.52), (0.7, 1.42, 0), (-0.7, 1.42, 0))
    m.quad((0.7, 1.2, -0.52), (-0.7, 1.2, -0.52), (-0.7, 1.42, 0), (0.7, 1.42, 0))


@kit
@small
def bench(m):
    with m.seen('near'):
        m.paint('Boards', '8a5f3c')
        m.box(-0.9, 0.42, -0.2, 0.9, 0.48, 0.22)
        m.quad((-0.9, 0.55, -0.2), (0.9, 0.55, -0.2), (0.9, 0.95, -0.3), (-0.9, 0.95, -0.3))
        m.quad((0.9, 0.55, -0.22), (-0.9, 0.55, -0.22), (-0.9, 0.95, -0.32), (0.9, 0.95, -0.32))
        m.paint('Plain', '55585a')
        for x in (-0.7, 0.7):
            m.box(x - 0.04, 0, -0.2, x + 0.04, 0.42, 0.2)


@kit
@small
def swings(m):
    m.paint('Plain', 'b0453a')
    for x in (-1.6, 1.6):
        for z in (-0.9, 0.9):
            m.tube((x, 0, z), (x, 2.4, 0), 0.05, 4)
    m.tube((-1.7, 2.4, 0), (1.7, 2.4, 0), 0.05, 4)
    with m.seen('near'):
        m.paint('Plain', '3d4347')
        for x in (-0.8, 0.8):
            for d in (-0.22, 0.22):
                m.tube((x + d, 2.4, 0), (x + d, 0.5, 0), 0.012, 3)
            m.box(x - 0.25, 0.45, -0.1, x + 0.25, 0.5, 0.1)


@kit
@small
def slide(m):
    m.paint('Plain', '3f78b0')
    for x in (-0.35, 0.35):
        m.tube((x, 0, -0.9), (x, 2.2, -0.6), 0.04, 4)
    m.paint('Plain', 'd8b13a')
    m.quad((-0.35, 0.35, 1.9), (0.35, 0.35, 1.9), (0.35, 1.5, -0.5), (-0.35, 1.5, -0.5))
    m.quad((0.35, 0.3, 1.9), (-0.35, 0.3, 1.9), (-0.35, 1.45, -0.5), (0.35, 1.45, -0.5))
    for x in (-0.37, 0.37):
        m.beam((x, 0.45, 1.9), (x, 1.62, -0.5), 0.05, 0.22)
    m.paint('Plain', 'b0453a')
    m.quad((-0.6, 2.1, -1.2), (0.6, 2.1, -1.2), (0.6, 2.6, -0.6), (-0.6, 2.6, -0.6))
    m.quad((0.6, 2.1, 0.0), (-0.6, 2.1, 0.0), (-0.6, 2.6, -0.6), (0.6, 2.6, -0.6))


@kit
def shelter(m):
    """A bus shelter, open to the front."""
    m.paint('Plain', '5a6468')
    for x in (-1.9, 1.9):
        for z in (-0.6, 0.6):
            m.box(x - 0.04, 0, z - 0.04, x + 0.04, 2.35, z + 0.04)
    m.box(-2.1, 2.35, -0.8, 2.1, 2.45, 0.95, '')
    m.paint('WinA3', 'd8e0e4')
    m.pane((-1.9, 0.25, -0.6), (1.9, 0.25, -0.6), (1.9, 2.2, -0.6), (-1.9, 2.2, -0.6), 2)
    m.pane((1.9, 0.25, -0.62), (-1.9, 0.25, -0.62), (-1.9, 2.2, -0.62), (1.9, 2.2, -0.62), 2)
    with m.seen('near'):
        m.paint('Boards', '8a5f3c')
        m.box(-1.4, 0.42, -0.5, 1.4, 0.48, -0.15)


@kit
def carport(m):
    """A slightly arched roof on four posts, for one car looking along +z; the tint is the colour of the wood."""
    with m.seen('mid'):
        m.paint('Plain', 'ffffff', tint=True)
        for x in (-1.45, 1.45):
            for z in (-2.2, 2.2):
                m.box(x - 0.07, -0.2, z - 0.07, x + 0.07, 2.25, z + 0.07, 'du')
            m.beam((x, 2.32, -2.65), (x, 2.32, 2.65), 0.1, 0.16, True)
    m.paint('RoofSheet', '4d5154')
    rim = [(-1.75, 2.34), (-0.7, 2.56), (0.7, 2.56), (1.75, 2.34)]
    for (ax, ay), (bx, by) in zip(rim, rim[1:]):
        m.quad((ax, ay + 0.06, 2.75), (bx, by + 0.06, 2.75), (bx, by + 0.06, -2.75), (ax, ay + 0.06, -2.75))
        m.quad((bx, by, 2.75), (ax, ay, 2.75), (ax, ay, -2.75), (bx, by, -2.75), None, [0.55] * 4)
    m.paint('Plain', 'ffffff', tint=True)
    for s in (-1, 1):
        m.towards([(x, y + 0.08, 2.76 * s) for x, y in rim] + [(1.75, 2.22, 2.76 * s), (-1.75, 2.22, 2.76 * s)], (0, 0, s))


# -- vehicles ---------------------------------------------------------------------------------------

def car(m, length, wide, sill, waist, roof, bonnet, screen, rear, boot, boxy=False):
    """A parked car; two boxes far away."""
    with m.seen('mid'):
        coachwork(m, length, wide, sill, waist, roof, bonnet, screen, rear, boot, boxy)
    with m.seen('far'):
        m.paint('Plain', 'ffffff', tint=True)
        m.box(-wide / 2, 0.2, -length / 2, wide / 2, waist, length / 2, 'd')
        m.paint('Plain', '2b3136')
        m.box(-wide / 2 + 0.12, waist, (rear + boot) / 2, wide / 2 - 0.12, roof, (bonnet + screen) / 2, 'd')


def coachwork(m, length, wide, sill, waist, roof, bonnet, screen, rear, boot, boxy):
    """The car seen from outside: a painted body, a dark glasshouse and four wheels. It looks along +z."""
    h, w = length / 2, wide / 2
    m.paint('Plain', 'ffffff', tint=True)
    nose, tail = waist - 0.12, waist + (0.0 if boxy else 0.03)
    low = [(-h, sill), (h, sill)]
    outline = [(h, sill), (h, nose - 0.18), (h - 0.12, nose), (bonnet, waist), (rear, tail), (-h + 0.05, tail - 0.05), (-h, tail - 0.25), (-h, sill)]
    n = len(outline)
    for i in range(n - 1):
        (z0, y0), (z1, y1) = outline[i], outline[i + 1]
        m.towards([(-w, y0, z0), (w, y0, z0), (w, y1, z1), (-w, y1, z1)], (0, y1 - y0 + 0.01 if z1 < z0 else 0.0, (z0 + z1) / 2 if abs(y1 - y0) > abs(z1 - z0) else 0.0) if abs(y1 - y0) > abs(z1 - z0) else (0, 1, 0))
    for s in (-1, 1):
        m.towards([(s * w, y, z) for z, y in outline], (s, 0, 0), None, [0.72, 0.95, 1, 1, 1, 1, 0.95, 0.72])
    # Glasshouse: narrower at the roof.
    t = w - 0.17
    front, back_ = (screen, roof), (boot, roof)
    m.paint('Plain', '20262b')
    m.quad((-w + 0.05, waist, bonnet), (w - 0.05, waist, bonnet), (t, roof, screen), (-t, roof, screen))
    m.quad((w - 0.05, tail, rear), (-w + 0.05, tail, rear), (-t, roof, boot), (t, roof, boot))
    for s in (-1, 1):
        m.towards([(s * (w - 0.03), waist, bonnet), (s * (w - 0.03), tail, rear), (s * t, roof, boot), (s * t, roof, screen)], (s, 0.2, 0))
    m.paint('Plain', 'ffffff', tint=True)
    m.quad((-t, roof, screen), (t, roof, screen), (t, roof, boot), (-t, roof, boot))
    middle = (screen + boot) / 2
    with m.seen('near'):
        for s in (-1, 1):      # window pillars
            m.towards([(s * (w - 0.02), waist, middle + 0.06), (s * (w - 0.02), waist, middle - 0.06), (s * (t + 0.012), roof, middle - 0.06), (s * (t + 0.012), roof, middle + 0.06)], (s, 0.2, 0))
            m.box(s * w, waist + 0.02, bonnet - 0.42, s * (w + 0.17), waist + 0.17, bonnet - 0.28, 'l' if s > 0 else 'r')      # mirrors
        m.paint('Plain', '16181a')
        for s in (-1, 1):
            m.towards([(s * (w + 0.006), sill, -h + 0.1), (s * (w + 0.006), sill, h - 0.1), (s * (w + 0.006), sill + 0.13, h - 0.1), (s * (w + 0.006), sill + 0.13, -h + 0.1)], (s, 0, 0))
            for z in (bonnet - 0.3, middle, max(rear, -h + 1.12) + 0.3):          # gaps around the doors
                m.towards([(s * (w + 0.005), sill + 0.13, z - 0.011), (s * (w + 0.005), sill + 0.13, z + 0.011), (s * (w + 0.005), waist, z + 0.011), (s * (w + 0.005), waist, z - 0.011)], (s, 0, 0))
        m.quad((-w * 0.45, nose - 0.2, h + 0.012), (w * 0.45, nose - 0.2, h + 0.012), (w * 0.45, nose - 0.06, h - 0.015), (-w * 0.45, nose - 0.06, h - 0.015))
        m.quad((-w * 0.9, sill, h + 0.01), (w * 0.9, sill, h + 0.01), (w * 0.9, sill + 0.09, h + 0.01), (-w * 0.9, sill + 0.09, h + 0.01))
        m.quad((w * 0.9, sill, -h - 0.01), (-w * 0.9, sill, -h - 0.01), (-w * 0.9, sill + 0.14, -h - 0.01), (w * 0.9, sill + 0.14, -h - 0.01))
        m.paint('Plain', 'eceade')
        for s in (-1, 1):
            m.towards([(s * w * 0.95, nose - 0.2, h + 0.01), (s * w * 0.5, nose - 0.2, h + 0.01), (s * w * 0.5, nose - 0.05, h - 0.02), (s * w * 0.95, nose - 0.05, h - 0.02)], (0, 0, 1))
        m.paint('Plain', '9c1f22')
        for s in (-1, 1):
            m.towards([(s * w * 0.95, tail - 0.28, -h - 0.01), (s * w * 0.6, tail - 0.28, -h - 0.01), (s * w * 0.6, tail - 0.1, -h - 0.01), (s * w * 0.95, tail - 0.1, -h - 0.01)], (0, 0, -1))
        m.paint('Plain', 'e8e8e2')
        m.quad((-0.26, sill + 0.1, h + 0.012), (0.26, sill + 0.1, h + 0.012), (0.26, sill + 0.21, h + 0.012), (-0.26, sill + 0.21, h + 0.012))
        m.quad((0.26, sill + 0.25, -h - 0.012), (-0.26, sill + 0.25, -h - 0.012), (-0.26, sill + 0.36, -h - 0.012), (0.26, sill + 0.36, -h - 0.012))
    r = 0.32
    for z in (h - 0.82, -h + 0.78):
        for s in (-1, 1):
            ring = [(s * (w + 0.012), r + math.sin(k * math.pi / 4) * r, z + math.cos(k * math.pi / 4) * r) for k in range(8)]
            with m.seen('near'):          # the dark arch above the wheel
                m.paint('Plain', '0e0f10')
                m.towards([(s * (w + 0.008), r + math.sin(a) * 0.4, z + math.cos(a) * 0.4) for a in (0, 0.6, 1.2, 1.94, 2.54, math.pi)], (s, 0, 0))
            m.paint('Plain', '1f2022')
            m.towards(ring, (s, 0, 0))
            with m.seen('near'):          # the tread, without which a car seen from the front would seem to float
                for end in (-1, 1):
                    m.towards([(s * (w + 0.01), 0.01, z + end * 0.1), (s * (w - 0.2), 0.01, z + end * 0.1), (s * (w - 0.2), 0.36, z + end * 0.32), (s * (w + 0.01), 0.36, z + end * 0.32)], (0, 0, end))
            with m.seen('near'):
                m.paint('Plain', 'a4a8aa')
                m.towards([(s * (w + 0.02), r + (y - r) * 0.6, z + (q - z) * 0.6) for _, y, q in ring], (s, 0, 0))
    m.paint('Plain', '17181a')
    m.quad((-w + 0.05, sill - 0.12, -h + 0.1), (-w + 0.05, sill - 0.12, h - 0.1), (-w + 0.05, sill, h - 0.1), (-w + 0.05, sill, -h + 0.1))
    m.quad((w - 0.05, sill - 0.12, h - 0.1), (w - 0.05, sill - 0.12, -h + 0.1), (w - 0.05, sill, -h + 0.1), (w - 0.05, sill, h - 0.1))


@kit
def car_hatch(m):
    car(m, 3.95, 1.72, 0.26, 0.92, 1.48, 1.05, 0.35, -1.75, -1.25)


@kit
def car_saloon(m):
    car(m, 4.55, 1.8, 0.26, 0.93, 1.45, 1.05, 0.3, -1.55, -0.85)


@kit
def car_estate(m):
    car(m, 4.6, 1.8, 0.27, 0.95, 1.5, 1.15, 0.45, -2.15, -1.75)


@kit
def car_suv(m):
    car(m, 4.4, 1.84, 0.32, 1.06, 1.68, 1.2, 0.6, -2.05, -1.7)


@kit
def car_van(m):
    car(m, 5.1, 1.95, 0.3, 1.12, 2.1, 1.75, 1.15, -2.5, -2.42, True)


@kit
@small
def grave(m):
    """A slab with a headstone, as in Polish cemeteries."""
    m.paint('Plain', 'b9b5ae', tint=True)
    m.box(-0.45, 0.0, -0.95, 0.45, 0.32, 0.95)
    m.box(-0.42, 0.32, -0.95, 0.42, 1.15, -0.8)
    m.paint('Blossoms', 'e8c0b8')
    m.card((0, 0.48, -0.4), (0.3, 0, 0), (0, 0.2, 0), (0, 1, 0))


@kit
def digger(m):
    """A small excavator; the tint is the colour of its body."""
    m.paint('Plain', '2f3133')
    for x in (-0.62, 0.62):
        m.box(x - 0.2, 0, -0.95, x + 0.2, 0.5, 0.95, 'd')
    m.paint('Plain', 'ffffff', tint=True)
    m.box(-0.8, 0.5, -1.0, 0.8, 1.15, 0.75, 'd', [0.8, 1])
    m.beam((0.35, 1.0, 0.8), (0.35, 2.5, 1.9), 0.22, 0.24)
    m.beam((0.35, 2.5, 1.9), (0.35, 1.1, 2.9), 0.18, 0.2)
    m.box(0.1, 0.6, 2.7, 0.6, 1.1, 3.1)
    m.paint('Plain', '3c4246')
    m.box(-0.7, 1.15, -0.75, 0.25, 2.35, 0.6, '', [0.9, 1.05])


@kit
def lift(m):
    """A raised scissor lift; the tint is its colour."""
    m.paint('Plain', 'ffffff', tint=True)
    m.box(-0.6, 0.15, -1.2, 0.6, 0.8, 1.2, 'd')
    for x in (-0.5, 0.5):
        for k in range(3):
            y = 0.8 + k * 1.05
            m.beam((x, y, -1.05), (x, y + 1.05, 1.05), 0.09, 0.09)
            m.beam((x, y, 1.05), (x, y + 1.05, -1.05), 0.09, 0.09)
    m.paint('Plain', '8d9396')
    m.box(-0.62, 3.95, -1.25, 0.62, 4.1, 1.25)
    m.paint('Railing', 'ffffff', tint=True)
    for x in (-0.6, 0.6):
        m.pane((x, 4.1, -1.2), (x, 4.1, 1.2), (x, 5.1, 1.2), (x, 5.1, -1.2), 2)


@kit
def flag(m):
    """A tall flag on a pole; the tint is its colour."""
    m.paint('Plain', 'd9dcdd')
    m.tube((0, -0.2, 0), (0, 8.2, 0), 0.05, 4)
    m.paint('Plain', 'ffffff', tint=True)
    for side in (1, -1):
        for x0, z0, x1, z1 in ((0.06, 0, 0.5, 0.14), (0.5, 0.14, 1.05, 0.02)):
            m.towards([(x0, 4.6, z0), (x1, 4.4, z1), (x1, 7.9, z1), (x0, 8.1, z0)], (0, 0, side), None, [0.9, 0.95, 1.05, 1.0])


@kit
def trailer(m):
    """A parked semi-trailer."""
    m.paint('Plain', 'e9eaea')
    m.box(-1.25, 1.15, -6.8, 1.25, 3.95, 6.8, '', [0.85, 1])
    m.paint('Plain', '34383b')
    m.box(-1.15, 0.85, -6.7, 1.15, 1.15, 6.7)
    for z in (-5.6, -4.3, -3.0):
        for s in (-1, 1):
            m.towards([(s * 1.2, 0.5 + math.sin(k * math.pi / 4) * 0.5, z + math.cos(k * math.pi / 4) * 0.5) for k in range(8)], (s, 0, 0))
    m.box(-0.9, 0.0, 3.6, -0.7, 0.9, 3.8)
    m.box(0.7, 0.0, 3.6, 0.9, 0.9, 3.8)


@kit
def container(m):
    """A shipping container; the tint is its colour."""
    m.paint('Corrugated', 'ffffff', tint=True)
    m.box(-1.22, 0, -3.03, 1.22, 2.6, 3.03, 'd', [0.85, 1])


@kit
def pallets(m):
    """Wrapped goods on racks under a green sheet."""
    m.paint('Plain', 'd7dde2')
    m.box(-2.6, 0.15, -0.6, 2.6, 1.35, 0.6)
    m.paint('Plain', '7fa6c4')
    m.box(-2.6, 1.55, -0.6, 0.2, 2.6, 0.6)
    m.paint('Boards', 'b08a58')
    m.box(0.35, 1.55, -0.6, 2.6, 2.4, 0.6)
    m.paint('Plain', '2f6f4a')
    m.box(-2.75, 2.7, -0.75, 2.75, 2.8, 0.75, '')
    m.paint('Plain', 'c0632c')
    for x in (-2.7, 0.27, 2.7):
        m.box(x - 0.05, 0, -0.65, x + 0.05, 2.7, 0.65)
