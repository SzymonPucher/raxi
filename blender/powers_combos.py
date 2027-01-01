"""Parts of the powers that work together: heat, miles, nerve, scrap, momentum, charge, wrap, money and time.

STANDING ones follow the rules of powers_shelf.py: on the origin, facing +Z, within 0.42 m each way.
FITTED ones follow the rules of powers_body.py: in the coordinates of the car, -Z to the front.
"""

import math

from powerkit import Part, coarse, lerp, rounded, star
from powers_body import NOSE, TAIL, WHEEL_Z
from powers_road import clock_face
from powers_shelf import stack


def banknote(p, centre, rot=None, size=(0.2, 0.1), thick=0.006):
    with p.at(centre, rot):
        p.box((0, 0, 0), (size[0], thick, size[1]), 'Green', bevel=0)
        p.cylinder((0, thick * 0.6, 0), size[1] * 0.3, thick, 'Paper', segs=10)


def gear(p, centre, radius, thick, mat, teeth=9, hub='Coal'):
    outline = []
    for i in range(teeth):
        for share, r in ((0.0, 0.8), (0.18, 1.0), (0.45, 1.0), (0.63, 0.8)):
            a = 2 * math.pi * (i + share) / teeth
            outline.append((radius * r * math.cos(a), radius * r * math.sin(a)))
    p.extrude(outline, thick, mat, centre, bevel=thick * 0.15)
    p.cylinder(centre, radius * 0.32, thick * 1.2, hub, axis='z', segs=12)


# -- Heat ----------------------------------------------------------------------------------------


def burnt_rubber():
    """A tyre that has seen too much: scorched tread, glowing where it cracks."""
    wheel = Part('burnt_rubber__wheel')
    h = 0.125
    wheel.lathe([(0.3, -h), (0.366, -h + 0.02), (0.37, h - 0.02), (0.31, h)], 'Ink', axis='x', segs=24)
    for i in range(14):
        with wheel.at(rot=(i * 360 / 14, 0, 0)):
            bend = 0.03 * math.sin(i * 2.4)
            wheel.limb([(-0.1, 0.369, bend), (-0.02, 0.371, -bend), (0.1, 0.369, bend * 0.4)], [0.005, 0.01, 0.005], 'GlowOrange', segs=4, ends=False)
    wheel.torus((h, 0, 0), 0.335, 0.012, 'GlowRed', axis='x', segs=24, sides=4)
    return [wheel.done()]


def hot_rims():
    """The rim is red hot. The spokes light up with the Heat."""
    wheel = Part('hot_rims__wheel')
    wheel.torus((0.118, 0, 0), 0.255, 0.02, 'RedMetal', axis='x', segs=24, sides=6)
    wheel.cylinder((0.13, 0, 0), 0.06, 0.04, 'Gold', axis='x', segs=12, bevel=0.01)
    glow = Part('hot_rims__spokes')
    for i in range(6):
        with glow.at((0.128, 0, 0), (i * 60, 0, 0)):
            glow.limb([(0, 0.06, 0), (0.008, 0.15, 0.012), (0, 0.24, 0)], [0.016, 0.02, 0.012], 'GlowOrange', segs=5)
    glow.torus((0.126, 0, 0), 0.215, 0.009, 'GlowYellow', axis='x', segs=24, sides=4)
    return [wheel.done(), glow.done()]


def slide_in_service():
    """A silver tray with a cover, as in a grand hotel; the cover slides about."""
    p = Part('slide_in_service')
    p.lathe([(0, 0), (0.16, 0), (0.05, 0.03), (0.04, 0.1), (0.3, 0.12), (0.33, 0.145), (0.31, 0.14), (0, 0.13)], 'Chrome', segs=24)
    dome = Part('slide_in_service__dome')
    dome.lathe([(0.25, 0), (0.262, 0.012), (0.25, 0.024), (0.235, 0.1), (0.17, 0.19), (0.08, 0.235), (0, 0.24)], 'Chrome', centre=(0, 0.142, 0), segs=24)
    dome.torus((0, 0.158, 0), 0.253, 0.01, 'Gold', segs=24, sides=5)
    dome.cylinder((0, 0.395, 0), 0.014, 0.04, 'Gold', segs=8)
    dome.ball((0, 0.43, 0), 0.032, 'Gold', segs=10, rings=7)
    return [p.done(), dome.done(pivot=(0, 0.142, 0))]


def meltdown():
    """Lava runs down the bonnet and the flanks."""
    p = Part('meltdown')
    runs = [(-0.52, -0.95, -0.6, -2.2), (-0.16, -1.05, -0.1, -2.25), (0.24, -0.95, 0.2, -2.1), (0.56, -1.0, 0.62, -2.2)]
    for x0, z0, x1, z1 in runs:
        p.strip((x0, 1.5, z0), (x1, 1.5, z1), 0.24, (0, -1, 0), 'Ink', off=0.01)
    lava = Part('meltdown__lava')
    for x0, z0, x1, z1 in runs:
        lava.strip((x0, 1.5, z0 - 0.04), (x1, 1.5, z1 + 0.06), 0.11, (0, -1, 0), 'GlowRed', off=0.018)
        lava.strip((x0, 1.5, z0 - 0.1), (x1, 1.5, z1 + 0.2), 0.04, (0, -1, 0), 'GlowYellow', off=0.024)
    for s in (-1, 1):
        for i, z in enumerate((-0.7, -0.3, 0.15, 0.6)):
            lava.strip((s * 1.1, 0.8, z), (s * 1.1, 0.42 + 0.07 * (i % 2), z + 0.06), 0.08, (-s, 0, 0), 'GlowRed', off=0.018)
    return [p.done(shade=0.2), lava.done()]


def hot_glow():
    """Not a power: the wheels of every taxi that has Heat."""
    wheel = Part('hot_glow__wheel')
    wheel.torus((0.134, 0, 0), 0.285, 0.013, 'GlowOrange', axis='x', segs=24, sides=4)
    return [wheel.done()]


# -- Miles ---------------------------------------------------------------------------------------


def trampoline_tires():
    """Blue mats on springs all the way round the tyre."""
    wheel = Part('trampoline_tires__wheel')
    for i in range(10):
        with wheel.at(rot=(i * 36, 0, 0)):
            wheel.box((0, 0.377, 0), (0.25, 0.018, 0.19), 'Blue' if i % 2 else 'Snow', bevel=0.006)
            with coarse(0.7):
                wheel.spring((0.131, 0.2, 0), (0.131, 0.35, 0), 0.026, 0.007, 3, 'Chrome', per_turn=6, segs=3)
    wheel.torus((0.131, 0, 0), 0.345, 0.014, 'Yellow', axis='x', segs=24, sides=5)
    wheel.torus((0.131, 0, 0), 0.2, 0.011, 'Yellow', axis='x', segs=20, sides=4)
    return [wheel.done()]


def air_miles():
    """A globe with a little airliner that flies round it."""
    p = Part('air_miles')
    p.lathe([(0, 0), (0.13, 0), (0.13, 0.02), (0.04, 0.05), (0.02, 0.09), (0, 0.1)], 'DarkWood', segs=16)
    p.torus((0, 0.28, 0), 0.205, 0.01, 'Brass', axis='z', segs=20, sides=5, a0=-90, a1=90)
    globe = Part('air_miles__globe')
    globe.ball((0, 0.28, 0), 0.18, 'Blue', segs=20, rings=14)
    for lon, lat, w, h in ((0, 45, 0.1, 0.05), (20, 5, 0.075, 0.09), (75, 40, 0.13, 0.06), (120, -25, 0.06, 0.045), (200, 40, 0.09, 0.07),
                           (225, -12, 0.055, 0.085), (300, 60, 0.05, 0.04), (0, -85, 0.09, 0.09)):
        with globe.at((0, 0.28, 0), (0, lon, 0)):
            with globe.at(rot=(-lat, 0, 0)):
                globe.ball((0, 0, 0.163), (w, h, 0.022), 'Green' if lat > -80 else 'Snow', segs=9, rings=5)
    plane = Part('air_miles__plane')
    with plane.at((0, 0.36, 0.3)):
        plane.limb([(-0.09, 0, 0), (0.08, 0, 0), (0.1, 0.008, 0)], [0.012, 0.024, 0.014], 'Snow', segs=8)
        plane.extrude([(0.04, 0), (-0.03, 0.13), (-0.055, 0.13), (-0.02, 0), (-0.055, -0.13), (-0.03, -0.13)], 0.008, 'Snow', rot=(-90, 0, 0))
        plane.extrude([(-0.06, 0), (-0.105, 0.065), (-0.12, 0.065), (-0.1, 0)], 0.008, 'Red')
    return [p.done(), globe.done(pivot=(0, 0.28, 0)), plane.done(pivot=(0, 0.28, 0))]


def landing_party():
    """A meteorite that was invited: still glowing, with a party hat."""
    p = Part('landing_party')
    p.lathe([(0, 0), (0.3, 0), (0.34, 0.03), (0.3, 0.055), (0.2, 0.03), (0, 0.025)], 'Coal', segs=12, angle=12)
    p.ball((0, 0.17, 0), (0.21, 0.17, 0.19), 'DarkGrey', segs=8, rings=6, angle=10, rot=(12, 25, 8))
    for x, y, r in ((-0.1, 0.2, 0.045), (0.09, 0.12, 0.055), (0.02, 0.24, 0.032)):
        p.ball((x, y, 0.15), (r, r, 0.035), 'GlowOrange', segs=8, rings=5)
        p.torus((x, y, 0.163), r, 0.012, 'Coal', axis='z', segs=10, sides=4)
    hat = Part('landing_party__hat')
    for i in range(6):
        t0, t1 = i / 6, (i + 1) / 6
        hat.lathe([(0.1 * (1 - t0), 0.24 * t0), (0.1 * (1 - t1) + 0.001, 0.24 * t1)], 'HotPink' if i % 2 else 'Yellow', centre=(0.03, 0.31, 0), segs=14)
    hat.ball((0.03, 0.56, 0), 0.034, 'Snow', segs=8, rings=6)
    return [p.done(), hat.done(pivot=(0.03, 0.3, 0))]


def first_class():
    """Champagne on ice and two glasses."""
    p = Part('first_class')
    p.lathe([(0, 0), (0.1, 0), (0.115, 0.02), (0.15, 0.2), (0.165, 0.21), (0.15, 0.215), (0.135, 0.2), (0, 0.18)], 'Chrome', centre=(-0.08, 0, 0), segs=20)
    for i in range(9):
        a = i * 2.4
        p.box((-0.08 + 0.09 * math.cos(a), 0.2 + 0.012 * (i % 3), 0.09 * math.sin(a)), (0.05, 0.045, 0.05), 'Ice', bevel=0.008,
              rot=(i * 31, i * 47, 0))
    bottle = Part('first_class__bottle')
    with bottle.at((-0.08, 0.1, 0), (0, 0, 14)):
        bottle.lathe([(0, 0), (0.062, 0), (0.066, 0.2), (0.028, 0.29), (0.026, 0.37)], 'DarkGreen', segs=14)
        bottle.lathe([(0.03, 0.3), (0.032, 0.4), (0.036, 0.41), (0.03, 0.44), (0, 0.45)], 'Gold', segs=12)
        bottle.lathe([(0.068, 0.12), (0.069, 0.19)], 'Ivory', segs=14)
    for x, z in ((0.17, 0.1), (0.27, -0.03)):
        p.lathe([(0, 0), (0.045, 0), (0.045, 0.006), (0.007, 0.014), (0.007, 0.12), (0.034, 0.16), (0.038, 0.27), (0.034, 0.27), (0.03, 0.165), (0, 0.13)],
                'Clear', centre=(x, 0, z), segs=12)
        p.lathe([(0, 0.135), (0.029, 0.165), (0.032, 0.235), (0, 0.235)], 'Amberglass', centre=(x, 0, z), segs=12)
    return [p.done(), bottle.done(pivot=(-0.08, 0.12, 0))]


# -- Nerve ---------------------------------------------------------------------------------------


def rush_hour_fm():
    """An old wireless with a sign that says when it is on the air."""
    p = Part('rush_hour_fm')
    p.box((0, 0.15, 0), (0.5, 0.28, 0.18), 'Teal', bevel=0.05, segs=3)
    p.box((0, 0.15, 0.085), (0.44, 0.22, 0.02), 'Ivory', bevel=0.008)
    for i in range(6):
        p.box((-0.11, 0.075 + i * 0.03, 0.1), (0.18, 0.012, 0.012), 'Leather', bevel=0)
    p.box((0.11, 0.2, 0.098), (0.17, 0.05, 0.01), 'GlowAmber', bevel=0)
    p.box((0.13, 0.2, 0.106), (0.008, 0.05, 0.006), 'Red', bevel=0)
    for x in (0.06, 0.16):
        p.cylinder((x, 0.11, 0.11), 0.034, 0.03, 'Brass', axis='z', segs=14, bevel=0.006)
    for x in (-0.18, 0.18):
        p.ball((x, 0.012, 0), (0.03, 0.02, 0.05), 'Coal', segs=8, rings=5)
    p.limb([(-0.19, 0.28, -0.03), (-0.3, 0.55, -0.05)], 0.007, 'Chrome', segs=5)
    p.box((0.05, 0.36, 0), (0.3, 0.12, 0.06), 'Coal', bevel=0.012)
    live = Part('rush_hour_fm__live')
    live.box((0.05, 0.36, 0.031), (0.26, 0.085, 0.008), 'GlowRed', bevel=0)
    live.letters('ON AIR', 0.05, 0.006, 'GlowWhite', (0.05, 0.36, 0.039))
    p.letters('ON AIR', 0.05, 0.006, 'DarkRed', (0.05, 0.36, 0.031))
    two = Part('rush_hour_fm__2')  # the presenter's microphone
    two.limb([(-0.34, 0, 0.12), (-0.34, 0.2, 0.14), (-0.27, 0.3, 0.16)], 0.01, 'Chrome', segs=6, steps=3)
    two.cylinder((-0.34, 0.012, 0.12), 0.06, 0.024, 'Coal', segs=14)
    two.ball((-0.24, 0.33, 0.17), (0.045, 0.06, 0.045), 'Iron', segs=10, rings=8)
    return [p.done(), live.done(pivot=(0.05, 0.36, 0)), two.done()]


def nerves_of_steel():
    """A chrome fist on a stand."""
    p = Part('nerves_of_steel')
    p.box((0, 0.04, 0), (0.28, 0.08, 0.22), 'DarkWood', bevel=0.014)
    p.box((0, 0.042, 0.112), (0.18, 0.045, 0.008), 'Gold', bevel=0.002)
    p.letters('STEEL', 0.03, 0.006, 'Ink', (0, 0.042, 0.118))
    arm = Part('nerves_of_steel__arm')
    arm.fuse(lambda: (
        arm.limb([(0, 0.06, 0), (-0.01, 0.2, 0), (0, 0.33, 0)], [0.06, 0.08, 0.055], 'Chrome', segs=12, steps=3),
        arm.box((0, 0.41, 0), (0.19, 0.14, 0.13), 'Chrome', bevel=0.04, segs=2),
        [arm.limb([(-0.069 + i * 0.046, 0.46, 0.02), (-0.069 + i * 0.046, 0.45, 0.09), (-0.069 + i * 0.046, 0.38, 0.085)], 0.026, 'Chrome', segs=8) for i in range(4)],
        arm.limb([(0.09, 0.36, 0.03), (0.07, 0.37, 0.1), (-0.02, 0.385, 0.115)], 0.027, 'Chrome', segs=8, steps=2),
    ), 'Chrome', voxel=0.012, smooth=2, tris=900)
    return [p.done(), arm.done(pivot=(0, 0.08, 0))]


def danger_money():
    """A case full of cash with warning tape round it."""
    p = Part('danger_money')
    p.box((0, 0.07, 0), (0.5, 0.13, 0.32), 'Coal', bevel=0.02)
    for i in range(3):
        for k in range(2):
            p.box((-0.15 + i * 0.15, 0.15 + 0.012 * ((i + k) % 2), -0.06 + k * 0.13), (0.13, 0.05, 0.1), 'Green', bevel=0.006)
            p.box((-0.15 + i * 0.15, 0.152 + 0.012 * ((i + k) % 2), -0.06 + k * 0.13), (0.035, 0.054, 0.104), 'Paper', bevel=0)
    with p.at((0, 0.13, -0.16), (-18, 0, 0)):
        p.box((0, 0.16, 0), (0.5, 0.32, 0.05), 'Coal', bevel=0.02)
        p.extrude([(-0.15, 0.05), (0.15, 0.05), (0, 0.29)], 0.012, 'Yellow', (0, 0, 0.032), bevel=0.003)
        p.letters('!', 0.13, 0.008, 'Ink', (0, 0.135, 0.042), bold=0.06)
    for i in range(12):
        p.box((-0.23 + i * 0.042, 0.06, 0.163), (0.042, 0.05, 0.006), 'Yellow' if i % 2 else 'Ink', bevel=0)
    return [p.done()]


def matador_cape():
    """The red cloth on its stick, and a hat."""
    p = Part('matador_cape')
    p.cylinder((0, 0.02, 0), 0.13, 0.04, 'Straw', segs=16, bevel=0.01)
    p.limb([(0, 0.03, 0), (0, 0.52, 0)], 0.012, 'Wood', segs=6)
    p.limb([(-0.2, 0.47, 0), (0.24, 0.5, 0)], 0.012, 'Wood', segs=6)
    p.lathe([(0, 0), (0.075, 0), (0.08, 0.05), (0.06, 0.08), (0, 0.085)], 'Ink', centre=(0, 0.52, 0), segs=14)
    for s in (-1, 1):
        p.ball((s * 0.085, 0.565, 0), (0.035, 0.03, 0.04), 'Ink', segs=8, rings=6)
    cloth = Part('matador_cape__cloth')
    n, m = 12, 6
    verts, faces = [], []
    for i in range(n + 1):
        for k in range(m + 1):
            u, v = i / n, k / m
            wide = 0.2 + 0.1 * v
            verts.append((lerp(-wide, wide, u) + 0.02, 0.48 + 0.03 * u - 0.36 * v, 0.02 + 0.035 * (0.3 + v) * math.sin(u * 11)))
    for i in range(n):
        for k in range(m):
            a, b = i * (m + 1) + k, (i + 1) * (m + 1) + k
            faces.append([a, a + 1, b + 1, b])
    base = len(verts)
    faces += [[base + q for q in reversed(f)] for f in faces]
    cloth.add(verts + [(x, y, z - 0.008) for x, y, z in verts], faces, ['Red'] * (n * m) + ['HotPink'] * (n * m), angle=70)
    return [p.done(), cloth.done(pivot=(0.02, 0.49, 0), shade=0.4)]


def bullet_dodge():
    """Dark glasses over the windscreen."""
    p = Part('bullet_dodge')
    low, _ = p.cast('taxi', (0.36, 1.05, -1.4), (0, 0, 1))
    high, _ = p.cast('taxi', (0.36, 1.32, -1.1), (0, 0, 1))
    lean = -math.degrees(math.atan2(high.z - low.z, high.y - low.y))
    y, z = (low.y + high.y) / 2, (low.z + high.z) / 2 - 0.09
    with p.at((0, y, z), (0, 180, 0)):
        with p.at(rot=(lean, 0, 0)):
            for s in (-1, 1):
                p.extrude([(q + s * 0.35, r) for q, r in rounded(0.64, 0.4, 0.13)], 0.04, 'Ink', bevel=0.012)
                p.box((s * 0.35 + 0.1, 0.02, 0.022), (0.07, 0.26, 0.006), 'Silver', bevel=0, rot=(0, 0, -24))
                p.box((s * 0.35 - 0.01, 0.02, 0.022), (0.025, 0.26, 0.006), 'Silver', bevel=0, rot=(0, 0, -24))
            p.box((0, 0.09, 0), (0.14, 0.05, 0.04), 'Ink', bevel=0.01)
    with p.both_sides():
        p.limb([(0.66, y + 0.08, z + 0.02), (0.83, y + 0.05, z + 0.25), (0.82, y - 0.02, z + 1.0)], 0.022, 'Ink', segs=6, steps=2)
    return [p.done()]


# -- Scrap ---------------------------------------------------------------------------------------


def junk(p, places):
    """Bits of cars: plates, a wheel rim, a pipe, a door mirror."""
    kinds = ('plate', 'pipe', 'rim', 'box')
    for i, (x, y, z, s) in enumerate(places):
        with p.at((x, y, z), (i * 53 % 70 - 35, i * 97, i * 41 % 60 - 30), s):
            kind = kinds[i % 4]
            if kind == 'plate':
                p.box((0, 0, 0), (0.24, 0.016, 0.15), ('Red', 'Blue', 'Green', 'Snow')[i // 4 % 4], bevel=0.004, taper=(0.7, 0.8))
            elif kind == 'pipe':
                p.limb([(-0.12, 0, 0), (0, 0.02, 0), (0.09, -0.05, 0.05)], 0.022, 'Rust', segs=6)
            elif kind == 'rim':
                p.torus((0, 0, 0), 0.07, 0.024, 'Iron', segs=12, sides=5)
                p.cylinder((0, 0, 0), 0.062, 0.016, 'GunMetal', segs=10)
            else:
                p.box((0, 0, 0), (0.12, 0.09, 0.09), 'Rust', bevel=0.012, taper=(0.8, 0.9))


def spiral(count, radius, height):
    for i in range(count):
        t = (i + 0.5) / count
        r = radius * math.sqrt(1 - t * 0.9) * (0.35 + 0.65 * ((i * 0.618) % 1))
        yield r * math.cos(i * 2.4), 0.03 + height * t, r * math.sin(i * 2.4), 1.0


def scrap_dealer():
    """Kitchen scales; the pan fills up with what the taxi has wrecked."""
    p = Part('scrap_dealer')
    p.box((0, 0.1, 0), (0.28, 0.2, 0.22), 'Red', bevel=0.03, segs=2, taper=(0.75, 0.75))
    with p.at((0, 0.11, 0)):
        clock_face(p, 0.075, 0.105, hands=False)
    p.cylinder((0, 0.215, 0), 0.025, 0.05, 'Chrome', segs=10)
    p.lathe([(0, 0.235), (0.16, 0.235), (0.24, 0.275), (0.25, 0.27), (0.17, 0.225), (0, 0.222)], 'Chrome', segs=20)
    needle = Part('scrap_dealer__needle')
    needle.box((0, 0.142, 0.125), (0.01, 0.07, 0.008), 'Red', bevel=0)
    pile = Part('scrap_dealer__pile')
    with pile.at((0, 0.235, 0)):
        junk(pile, list(spiral(9, 0.15, 0.2)))
    return [p.done(), needle.done(pivot=(0, 0.11, 0.125)), pile.done(pivot=(0, 0.235, 0))]


def scrap_pile():
    """Not a power: the scrap on the roof of every taxi that collects it."""
    pile = Part('scrap_pile__heap')
    with pile.at((0, 1.41, 0.02), scale=(1.5, 1, 1)):
        junk(pile, list(spiral(16, 0.24, 0.3)))
    return [pile.done(pivot=(0, 1.41, 0.02))]


def spare_parts():
    """An open toolbox with gears and a spanner."""
    p = Part('spare_parts')
    p.box((0, 0.09, 0), (0.48, 0.18, 0.26), 'Blue', bevel=0.016)
    p.box((0, 0.185, 0), (0.44, 0.012, 0.22), 'Ink', bevel=0)
    p.limb([(-0.2, 0.18, 0), (-0.17, 0.33, 0), (0.17, 0.33, 0), (0.2, 0.18, 0)], 0.014, 'Chrome', segs=6)
    for x in (-0.14, 0.14):
        p.box((x, 0.15, 0.135), (0.05, 0.06, 0.016), 'Chrome', bevel=0.004)
    with p.at((0.13, 0.24, -0.06), (0, 0, -24)):
        p.box((0, 0, 0), (0.035, 0.26, 0.014), 'Iron', bevel=0.004)
        p.torus((0, 0.16, 0), 0.036, 0.013, 'Iron', axis='z', segs=12, sides=5, a0=130, a1=410)
    big, small = Part('spare_parts__big'), Part('spare_parts__small')
    gear(big, (-0.08, 0.27, 0.07), 0.13, 0.04, 'Brass', 10)
    gear(small, (0.09, 0.22, 0.07), 0.08, 0.04, 'Iron', 7)
    return [p.done(), big.done(pivot=(-0.08, 0.27, 0.07)), small.done(pivot=(0.09, 0.22, 0.07))]


def domino_effect():
    """Four dominoes in a row, always about to go."""
    p = Part('domino_effect')
    p.box((0, 0.02, 0), (0.7, 0.04, 0.24), 'DarkWood', bevel=0.01)
    out = [p.done()]
    for i, (top, low) in enumerate(((1, 2), (3, 3), (5, 4), (6, 6))):
        x = -0.24 + i * 0.15
        tile = Part(f'domino_effect__tile{i + 1}')
        tile.box((x, 0.21, 0), (0.045, 0.34, 0.18), 'Ivory', bevel=0.01)
        with tile.at((x, 0.21, 0)):
            tile.box((0, 0, 0), (0.05, 0.008, 0.15), 'Ink', bevel=0)
            for middle, dots in ((0.085, top), (-0.085, low)):
                for a, b in {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, -1), (-1, 1), (1, -1), (1, 1)],
                             5: [(-1, -1), (-1, 1), (0, 0), (1, -1), (1, 1)], 6: [(a, b) for a in (-1, 1) for b in (-1, 0, 1)]}[dots]:
                    tile.cylinder((0, middle + b * 0.045, a * 0.045), 0.014, 0.052, 'Ink', axis='x', segs=8)
        out.append(tile.done(pivot=(x + 0.022, 0.04, 0)))
    return out


def wrecking_ball():
    """The winch at the back that the chain runs out from."""
    p = Part('wrecking_ball')
    y, z = 0.47, TAIL + 0.13
    for s in (-1, 1):
        p.extrude([(-0.1, -0.1), (0.12, -0.1), (0.07, 0.12), (-0.05, 0.12)], 0.03, 'Taxi', (s * 0.19, y, z), rot=(0, 90, 0), bevel=0.006)
    p.box((0, y - 0.09, z - 0.02), (0.42, 0.04, 0.22), 'Coal', bevel=0.008)
    drum = Part('wrecking_ball__drum')
    drum.cylinder((0, y, z), 0.05, 0.34, 'GunMetal', axis='x', segs=12)
    for i in range(7):
        drum.torus((-0.135 + i * 0.045, y, z), 0.07, 0.018, 'Iron', axis='x', segs=12, sides=5)
    drum.box((0.24, y + 0.03, z), (0.02, 0.12, 0.03), 'Red', bevel=0.004)
    ball = Part('wrecking_ball__ball')  # stowed away while the taxi drives straight
    ball.ball((0, y + 0.06, z + 0.24), 0.17, 'GunMetal', segs=16, rings=12)
    ball.torus((0, y + 0.23, z + 0.2), 0.035, 0.013, 'Iron', axis='z', segs=10, sides=5)
    return [p.done(), drum.done(pivot=(0, y, z)), ball.done(pivot=(0, y + 0.06, z + 0.24))]


# -- Momentum ------------------------------------------------------------------------------------


def tailwind():
    """A big fan that blows the taxi along."""
    p = Part('tailwind')
    p.lathe([(0, 0), (0.15, 0), (0.15, 0.025), (0.03, 0.05), (0.02, 0.1), (0, 0.1)], 'Teal', segs=16)
    p.cylinder((0, 0.29, 0.07), 0.065, 0.14, 'Teal', axis='z', segs=14, bevel=0.02)
    p.limb([(0, 0.08, 0), (0, 0.27, 0.06)], 0.02, 'Chrome', segs=7)
    for r in (0.21, 0.14, 0.07):
        p.torus((0, 0.29, -0.09), r, 0.006, 'Chrome', axis='z', segs=22, sides=4)
    for r in (0.215,):
        p.torus((0, 0.29, -0.02), r, 0.011, 'Chrome', axis='z', segs=22, sides=5)
    for i in range(12):
        a = i * math.pi / 6
        p.limb([(0, 0.29, -0.095), (0.21 * math.cos(a), 0.29 + 0.21 * math.sin(a), -0.09), (0.215 * math.cos(a), 0.29 + 0.215 * math.sin(a), -0.02)], 0.005,
               'Chrome', segs=3, ends=False)
    blades = Part('tailwind__blades')
    for i in range(4):
        with blades.at((0, 0.29, -0.045), (0, 0, i * 90)):
            blades.box((0, 0.115, 0), (0.1, 0.16, 0.012), 'Yellow', bevel=0.004, rot=(0, 28, 0), taper=(1.3, 1))
    blades.ball((0, 0.29, -0.045), 0.04, 'Red', segs=10, rings=7)
    return [p.done(), blades.done(pivot=(0, 0.29, -0.045))]


def fotoradar():
    """The yellow box from the side of a Polish road."""
    p = Part('fotoradar')
    p.cylinder((0, 0.07, 0), 0.045, 0.14, 'Iron', segs=10)
    p.cylinder((0, 0.012, 0), 0.11, 0.024, 'GunMetal', segs=14)
    p.box((0, 0.33, 0), (0.26, 0.4, 0.24), 'Yellow', bevel=0.025, segs=2)
    p.box((0, 0.545, 0.0), (0.3, 0.03, 0.29), 'Yellow', bevel=0.01)
    p.box((0, 0.42, 0.122), (0.2, 0.1, 0.012), 'Ink', bevel=0.004)
    p.cylinder((0, 0.27, 0.13), 0.062, 0.04, 'Coal', axis='z', segs=18)
    p.cylinder((0, 0.27, 0.152), 0.044, 0.01, 'Azure', axis='z', segs=16)
    p.letters('FOTO', 0.045, 0.006, 'Ink', (0, 0.17, 0.123))
    flash = Part('fotoradar__flash')
    flash.box((0, 0.42, 0.131), (0.18, 0.08, 0.01), 'GlowWhite', bevel=0)
    flash.extrude(star(8, 0.24, 0.05), 0.004, 'GlowWhite', (0, 0.42, 0.14))
    return [p.done(), flash.done(pivot=(0, 0.42, 0.13))]


def sound_barrier():
    """A probe on the nose, and the cone of mist that a jet pulls behind it."""
    p = Part('sound_barrier')
    p.cone((0, 0.74, NOSE - 0.1), 0.012, 0.05, 0.3, 'Chrome', axis='z', segs=10)
    p.limb([(0, 0.74, NOSE - 0.2), (0, 0.74, NOSE - 0.55)], 0.012, 'RedMetal', segs=6)
    for s in (-1, 1):
        p.extrude([(-0.2, 0), (0.16, 0), (-0.12, 0.22), (-0.2, 0.22)], 0.03, 'Navy', (s * 0.74, 1.06, 2.12), rot=(0, 90, 0), bevel=0.008)
        p.box((s * 0.74, 1.24, 2.27), (0.034, 0.035, 0.1), 'Red', bevel=0)
    cone = Part('sound_barrier__cone')
    for i, (r, z) in enumerate(((1.25, 0.1), (1.42, 0.45), (1.58, 0.8))):
        cone.torus((0, 0.75, z), r, 0.045 - i * 0.01, ('GlowWhite', 'GlowCyan', 'GlowBlue')[i], axis='z', segs=32, sides=5, a0=-12, a1=192)
    return [p.done(), cone.done(pivot=(0, 0.75, 0.4))]


# -- Charge --------------------------------------------------------------------------------------


def egg_timer():
    egg = Part('egg_timer')
    egg.torus((0, 0.02, 0), 0.1, 0.025, 'Straw', segs=16, sides=6)
    egg.ball((0, 0.17, 0), (0.15, 0.17, 0.15), 'Ivory', segs=18, rings=12, top=0.12)
    for i in range(20):
        a = i * math.pi / 10
        egg.box((0.15 * math.sin(a), 0.172, 0.15 * math.cos(a)), (0.008, 0.026 if i % 5 else 0.045, 0.012), 'Red', bevel=0, rot=(0, math.degrees(a), 0))
    top = Part('egg_timer__top')
    top.ball((0, 0.195, 0), (0.15, 0.21, 0.15), 'Ivory', segs=18, rings=12, bottom=0.0)
    top.extrude([(-0.022, 0), (0.022, 0), (0, -0.06)], 0.012, 'Red', (0, 0.245, 0.153), rot=(12, 0, 0))
    for s in (-1, 1):  # it is counting on you
        top.ball((s * 0.05, 0.3, 0.125), (0.018, 0.026, 0.01), 'Ink', segs=7, rings=5)
    two = Part('egg_timer__2')
    two.ball((0.25, 0.1, 0.05), (0.085, 0.105, 0.085), 'Rust', segs=14, rings=10)
    two.torus((0.25, 0.015, 0.05), 0.06, 0.018, 'Straw', segs=12, sides=5)
    return [egg.done(), top.done(pivot=(0, 0.19, 0)), two.done()]


def static_cling():
    """Socks from the drier that stick to the doors."""
    out = []
    colours = (('Red', 'Snow'), ('Blue', 'Yellow'), ('Green', 'Snow'), ('Purple', 'Pink'))
    for i, (s, z, y) in enumerate(((1, -0.35, 0.86), (1, 0.62, 0.8), (-1, -0.2, 0.8), (-1, 0.7, 0.87))):
        sock = Part(f'static_cling__sock{i + 1}')
        a, b = colours[i]
        with sock.at((s * 0.985, y, z), (0, 0, 0)):
            sock.box((0, -0.02, 0), (0.035, 0.05, 0.1), b, bevel=0.01)
            for k in range(4):
                sock.box((0, -0.065 - k * 0.045, 0), (0.032, 0.046, 0.092), a if k % 2 == 0 else b, bevel=0.006)
            sock.ball((0, -0.245, 0.0), (0.022, 0.05, 0.055), b, segs=8, rings=6)
            sock.limb([(0, -0.245, 0.0), (0, -0.265, 0.12)], [0.044, 0.036], a, segs=8)
        out.append(sock.done(pivot=(s * 0.985, y, z)))
    sparks = Part('static_cling')
    for s in (-1, 1):
        for z in (0.12, 1.0):
            pts = [(-0.035, 0.09), (0.02, 0.09), (0.0, 0.02), (0.04, 0.02), (-0.03, -0.1), (-0.008, -0.015), (-0.05, -0.015)]
            sparks.extrude(pts, 0.012, 'GlowCyan', (s * 1.0, 0.75, z), rot=(0, 90, 0))
    return [sparks.done(), *out]


def spare_battery():
    p = Part('spare_battery')
    p.cylinder((0, 0.2, 0), 0.135, 0.4, 'Ink', segs=22, bevel=0.014)
    p.lathe([(0.138, 0.29), (0.138, 0.385), (0.125, 0.402)], 'Copper', segs=22)
    p.cylinder((0, 0.415, 0), 0.05, 0.035, 'Chrome', segs=14, bevel=0.006)
    p.letters('+', 0.09, 0.01, 'Snow', (0, 0.335, 0.139), bold=0.05)
    p.box((0, 0.155, 0.132), (0.11, 0.22, 0.02), 'Coal', bevel=0.006)
    charge = Part('spare_battery__charge')
    for i in range(4):
        charge.box((0, 0.08 + i * 0.05, 0.146), (0.08, 0.036, 0.008), 'GlowGreen', bevel=0)
    charge.torus((0, 0.285, 0), 0.139, 0.008, 'GlowGreen', segs=22, sides=4)
    return [p.done(), charge.done(pivot=(0, 0.055, 0))]


def glovebox():
    """Straight out of a dashboard, with driving gloves in it."""
    p = Part('glovebox')
    p.box((0, 0.17, -0.05), (0.5, 0.3, 0.24), 'Coal', bevel=0.03, segs=2)
    p.box((0, 0.18, 0.068), (0.42, 0.2, 0.01), 'Ink', bevel=0)
    p.box((0, 0.1, 0.08), (0.4, 0.05, 0.02), 'GlowAmber', bevel=0)
    with p.at((-0.06, 0.13, 0.1), (24, 0, 6)):
        p.box((0, 0.06, 0), (0.12, 0.13, 0.04), 'Leather', bevel=0.016)
        for i in range(4):
            p.limb([(-0.045 + i * 0.03, 0.12, 0), (-0.05 + i * 0.034, 0.2 - 0.012 * abs(i - 1.5), 0.01)], 0.016, 'Leather', segs=6)
        p.limb([(0.055, 0.05, 0), (0.1, 0.11, 0.01)], 0.017, 'Leather', segs=6)
    with p.at((0.13, 0.15, 0.09), (0, 0, 14)):
        p.box((0, 0.05, 0), (0.1, 0.13, 0.012), 'Paper', bevel=0)
    lid = Part('glovebox__lid')
    lid.box((0, 0.16, 0.08), (0.44, 0.22, 0.03), 'DarkGrey', bevel=0.012)
    lid.box((0, 0.24, 0.1), (0.1, 0.03, 0.02), 'Chrome', bevel=0.006)
    return [p.done(), lid.done(pivot=(0, 0.055, 0.08))]


def echo_chamber():
    """Three horns, each inside the next."""
    p = Part('echo_chamber')
    p.box((0, 0.06, -0.06), (0.3, 0.12, 0.24), 'DarkWood', bevel=0.016)
    p.cylinder((0, 0.15, -0.12), 0.024, 0.12, 'Brass', segs=10)
    out = [p]
    for i, (r, z, mat) in enumerate(((0.21, 0.0, 'Brass'), (0.15, 0.09, 'Copper'), (0.09, 0.17, 'Gold'))):
        horn = Part(f'echo_chamber__horn{i + 1}')
        horn.lathe([(0.018, z - 0.13), (0.03, z - 0.06), (r * 0.5, z), (r, z + 0.06), (r * 0.98, z + 0.068), (r * 0.46, z + 0.012), (0.02, z - 0.04), (0, z - 0.04)],
                   [mat] * 5 + ['Ink'] * 2, centre=(0, 0.3, 0), axis='z', segs=20)
        out.append(horn)
    return [out[0].done(), *(h.done(pivot=(0, 0.3, -0.1)) for h in out[1:])]


# -- Wrap ----------------------------------------------------------------------------------------


def extra_layer():
    """A roll of padding in a dispenser."""
    p = Part('extra_layer')
    p.box((0, 0.02, 0), (0.5, 0.04, 0.24), 'Coal', bevel=0.01)
    for s in (-1, 1):
        p.extrude([(-0.1, 0), (0.1, 0), (0.035, 0.26), (-0.035, 0.26)], 0.03, 'Red', (s * 0.23, 0.03, 0), rot=(0, 90, 0), bevel=0.006)
    p.cylinder((0, 0.24, 0), 0.018, 0.5, 'Chrome', axis='x', segs=8)
    roll = Part('extra_layer__roll')
    roll.lathe([(0.05, -0.19), (0.16, -0.19), (0.165, -0.18), (0.165, 0.18), (0.16, 0.19), (0.05, 0.19)], 'Ice', centre=(0, 0.24, 0), axis='x', segs=20)
    roll.lathe([(0.05, 0.191), (0.03, 0.191), (0.03, -0.191), (0.05, -0.191)], 'Straw', centre=(0, 0.24, 0), axis='x', segs=12)
    with coarse(0.6):
        for i in range(12):
            a = i * math.pi / 6
            for k in range(4):
                x = -0.14 + k * 0.09 + (0.04 if i % 2 else 0)
                roll.ball((x, 0.24 + 0.165 * math.sin(a), 0.165 * math.cos(a)), 0.024, 'Snow', segs=7, rings=5)
    two, three = Part('extra_layer__2'), Part('extra_layer__3')
    two.lathe([(0.03, 0), (0.1, 0), (0.1, 0.3), (0.03, 0.3)], 'Pink', centre=(-0.3, 0, -0.14), segs=16)
    three.lathe([(0.03, 0), (0.1, 0), (0.1, 0.3), (0.03, 0.3)], 'Sky', centre=(0.3, 0, -0.14), segs=16)
    return [p.done(), roll.done(pivot=(0, 0.24, 0)), two.done(), three.done()]


def sealed_delivery():
    """A parcel with a string round it and a wax seal."""
    p = Part('sealed_delivery')
    p.box((0, 0.17, 0), (0.46, 0.34, 0.36), 'Wood', bevel=0.012)
    for size, at in (((0.024, 0.35, 0.372), (0, 0.17, 0)), ((0.472, 0.35, 0.024), (0, 0.17, 0)), ((0.472, 0.024, 0.372), (0, 0.17, 0))):
        p.box(at, size, 'Ivory', bevel=0)
    for s in (-1, 1):
        p.torus((s * 0.055, 0.375, 0), 0.05, 0.011, 'Ivory', axis='z', segs=12, sides=5)
    p.cylinder((0, 0.17, 0.192), 0.062, 0.022, 'Red', axis='z', segs=12, bevel=0.008)
    p.letters('R', 0.055, 0.008, 'DarkRed', (0, 0.17, 0.206))
    p.box((0.13, 0.27, 0.183), (0.13, 0.08, 0.006), 'Paper', bevel=0)
    p.letters('TAXI', 0.03, 0.005, 'Ink', (0.13, 0.27, 0.188))
    return [p.done()]


def green_wave():
    """A traffic light that turns greener the longer nothing goes wrong."""
    p = Part('green_wave')
    p.cylinder((0, 0.012, 0), 0.11, 0.024, 'GunMetal', segs=14)
    p.cylinder((0, 0.06, 0), 0.03, 0.12, 'Iron', segs=8)
    p.box((0, 0.33, 0), (0.18, 0.46, 0.13), 'Coal', bevel=0.03, segs=2)
    lamps = []
    for i, (name, dark, lit) in enumerate((('red', 'DarkRed', 'GlowRed'), ('amber', 'Coffee', 'GlowAmber'), ('green', 'DarkGreen', 'GlowGreen'))):
        y = 0.47 - i * 0.14
        p.cylinder((0, y, 0.066), 0.055, 0.02, dark, axis='z', segs=16)
        p.torus((0, y, 0.1), 0.06, 0.009, 'Coal', axis='z', segs=14, sides=4, a0=0, a1=180, squash=5)
        lamp = Part(f'green_wave__{name}')
        lamp.ball((0, y, 0.074), (0.052, 0.052, 0.026), lit, segs=14, rings=7)
        lamps.append(lamp.done(pivot=(0, y, 0.074)))
    return [p.done(), *lamps]


def packing_peanuts():
    p = Part('packing_peanuts')
    for x, z, w, d in ((0, 0.16, 0.46, 0.02), (0, -0.16, 0.46, 0.02), (0.22, 0, 0.02, 0.34), (-0.22, 0, 0.02, 0.34)):
        p.box((x, 0.14, z), (w, 0.28, d), 'Wood', bevel=0.004)
    p.box((0, 0.01, 0), (0.44, 0.02, 0.32), 'DarkWood', bevel=0)
    for s in (-1, 1):
        p.box((s * 0.28, 0.24, 0), (0.17, 0.012, 0.32), 'Wood', bevel=0, rot=(0, 0, s * -48))
    p.box((0, 0.225, 0.215), (0.43, 0.012, 0.14), 'Wood', bevel=0, rot=(40, 0, 0))
    p.letters('FRAGILE', 0.055, 0.006, 'Red', (0, 0.12, 0.173))
    nuts = Part('packing_peanuts__nuts')
    nuts.box((0, 0.22, 0), (0.42, 0.06, 0.3), 'Ivory', bevel=0.01)
    with coarse(0.7):
        for i in range(26):
            x, z = -0.17 + 0.34 * ((i * 0.618) % 1), -0.11 + 0.22 * ((i * 0.382 + i * 0.05) % 1)
            y = 0.262 + 0.05 * (1 - (abs(x) + abs(z)) / 0.28) + 0.01 * (i % 3)
            a = i * 1.9
            nuts.limb([(x - 0.03 * math.cos(a), y, z - 0.03 * math.sin(a)), (x, y + 0.016, z), (x + 0.03 * math.cos(a), y, z + 0.03 * math.sin(a))], 0.018,
                      ('Snow', 'Ivory', 'Lime')[i % 3], segs=6)
    return [p.done(), nuts.done(pivot=(0, 0.2, 0))]


def airbag_cannon():
    p = Part('airbag_cannon')
    p.box((0, 0.05, 0), (0.34, 0.1, 0.3), 'Grey', bevel=0.02)
    p.lathe([(0, 0), (0.12, 0), (0.12, 0.1), (0.17, 0.2), (0.15, 0.2), (0.1, 0.11), (0, 0.11)], ['GunMetal'] * 4 + ['Ink'] * 2, centre=(0, 0.08, 0), segs=20)
    for i in range(10):
        a = i * math.pi / 5
        p.box((0.122 * math.sin(a), 0.13, 0.122 * math.cos(a)), (0.04, 0.04, 0.01), 'Yellow' if i % 2 else 'Ink', bevel=0, rot=(0, math.degrees(a), 0))
    p.letters('SRS', 0.05, 0.008, 'Red', (0, 0.05, 0.153))
    bag = Part('airbag_cannon__bag')
    bag.fuse(lambda: (
        bag.ball((0, 0.36, 0), (0.2, 0.15, 0.2), 'Snow', segs=16, rings=10),
        bag.limb([(0, 0.15, 0), (0, 0.3, 0)], [0.07, 0.12], 'Snow', segs=10),
    ), 'Snow', voxel=0.02, smooth=3, tris=420)
    bag.torus((0, 0.36, 0), 0.19, 0.008, 'Silver', segs=20, sides=4)
    return [p.done(), bag.done(pivot=(0, 0.17, 0))]


# -- Money ---------------------------------------------------------------------------------------


def money_clip():
    """A roll of notes that gets thicker with the wallet."""
    p = Part('money_clip')
    p.box((0, 0.018, 0), (0.4, 0.036, 0.26), 'Leather', bevel=0.014)
    wad = Part('money_clip__wad')
    for i in range(6):
        banknote(wad, (0.004 * (i % 3), 0.05 + i * 0.024, 0.004 * (i % 2)), (0, i * 1.7 - 4, 0), (0.4, 0.2), 0.02)
    clip = Part('money_clip__clip')
    clip.limb([(-0.05, 0.03, 0.125), (-0.05, 0.2, 0.125), (-0.05, 0.215, -0.03)], 0.014, 'Gold', segs=6)
    clip.limb([(0.05, 0.03, 0.125), (0.05, 0.2, 0.125), (0.05, 0.215, -0.03)], 0.014, 'Gold', segs=6)
    clip.box((0, 0.12, 0.128), (0.15, 0.14, 0.016), 'Gold', bevel=0.005)
    clip.letters('$', 0.1, 0.012, 'OldGold', (0, 0.12, 0.14), bold=0.05)
    return [p.done(), wad.done(pivot=(0, 0.036, 0)), clip.done(pivot=(0, 0.036, 0))]


def coin_magnet():
    """A gold magnet with coins that circle round it."""
    p = Part('coin_magnet')
    p.cylinder((0, 0.02, 0), 0.12, 0.04, 'Navy', segs=16, bevel=0.01)
    p.torus((0, 0.2, 0), 0.12, 0.045, 'BlueMetal', axis='z', segs=16, sides=8, a0=180, a1=360)
    for s in (-1, 1):
        p.cylinder((s * 0.12, 0.25, 0), 0.046, 0.1, 'BlueMetal', segs=12)
        p.cylinder((s * 0.12, 0.33, 0), 0.046, 0.06, 'Chrome', segs=12)
    coins = Part('coin_magnet__coins')
    for i in range(6):
        a = i * math.pi / 3
        with coins.at((0.28 * math.cos(a), 0.36 + 0.07 * math.sin(i * 2.1), 0.28 * math.sin(a)), (15 * i, 40 * i, 80)):
            coins.cylinder((0, 0, 0), 0.05, 0.014, 'Gold', segs=12)
            coins.cylinder((0, 0, 0), 0.034, 0.02, 'OldGold', segs=10)
    return [p.done(), coins.done(pivot=(0, 0.36, 0))]


def money_to_burn():
    """An oil drum that burns banknotes."""
    p = Part('money_to_burn')
    p.lathe([(0, 0), (0.15, 0), (0.15, 0.09), (0.16, 0.1), (0.15, 0.11), (0.15, 0.2), (0.16, 0.21), (0.15, 0.22), (0.15, 0.31), (0.135, 0.31), (0.13, 0.22), (0, 0.22)],
            ['Rust'] * 9 + ['Ink'] * 2, segs=18)
    for i in range(5):
        p.ball((0.146 * math.sin(i * 0.5 - 1), 0.05, 0.146 * math.cos(i * 0.5 - 1)), 0.02, 'GlowOrange', segs=6, rings=4)
    for i in range(6):
        a = i * 1.05
        banknote(p, (0.08 * math.cos(a), 0.31, 0.08 * math.sin(a)), (0, -math.degrees(a), 62), (0.17, 0.08))
    fire = Part('money_to_burn__fire')
    for i, (x, z, h) in enumerate(((0, 0, 0.27), (-0.07, 0.03, 0.18), (0.07, 0.02, 0.2), (0.01, -0.07, 0.16), (0.0, 0.08, 0.13))):
        fire.limb([(x, 0.26, z), (x * 1.3, 0.26 + h * 0.45, z), (x * 0.7 + 0.02 * (-1) ** i, 0.26 + h, z)], [0.055, 0.045, 0.004], 'GlowOrange' if i else 'GlowYellow',
                  segs=7, steps=3)
    return [p.done(), fire.done(pivot=(0, 0.25, 0))]


def time_is_money():
    """A gold alarm clock with a coin slot."""
    p = Part('time_is_money')
    c = (0, 0.24, 0)
    p.cylinder(c, 0.19, 0.12, 'Gold', axis='z', segs=26, bevel=0.02)
    p.torus((0, 0.24, 0.06), 0.175, 0.016, 'OldGold', axis='z', segs=26, sides=6)
    with p.at((0, 0.24, 0)):
        clock_face(p, 0.16, 0.062, hands=False)
        p.letters('$', 0.17, 0.006, 'Green', (0, 0, 0.07), bold=0.03)
    for s in (-1, 1):
        p.ball((s * 0.11, 0.43, 0), (0.075, 0.055, 0.075), 'OldGold', segs=12, rings=6, bottom=0)
        p.limb([(s * 0.12, 0.09, 0), (s * 0.17, 0.0, 0)], 0.018, 'OldGold', segs=6)
    p.limb([(0, 0.42, 0), (0, 0.49, 0)], 0.013, 'Chrome', segs=6)
    stack(p, (0.29, 0, 0.06), 6)
    stack(p, (-0.29, 0, 0.08), 3)
    hands = Part('time_is_money__hand')
    hands.box((0, 0.3, 0.085), (0.018, 0.12, 0.008), 'Red', bevel=0)
    hands.cylinder((0, 0.24, 0.085), 0.018, 0.014, 'Ink', axis='z', segs=10)
    return [p.done(), hands.done(pivot=(0, 0.24, 0.085))]


# -- Full House ----------------------------------------------------------------------------------


def folding_seat():
    """A deck chair for one more."""
    p = Part('folding_seat')
    for s in (-1, 1):
        p.limb([(s * 0.2, 0.01, 0.24), (s * 0.2, 0.52, -0.16)], 0.016, 'Wood', segs=6)
        p.limb([(s * 0.17, 0.01, -0.2), (s * 0.17, 0.3, 0.24)], 0.016, 'Wood', segs=6)
    for y, z in ((0.52, -0.16), (0.3, 0.24), (0.02, 0.23), (0.02, -0.2)):
        p.limb([(-0.21, y, z), (0.21, y, z)], 0.014, 'Wood', segs=6)
    n = 8
    pts = [(0.515, -0.16), (0.36, -0.07), (0.22, 0.04), (0.17, 0.13), (0.21, 0.2), (0.3, 0.24)]
    for i in range(n):
        x0, x1 = lerp(-0.155, 0.155, i / n), lerp(-0.155, 0.155, (i + 1) / n)
        verts = [(x, y, z) for y, z in pts for x in (x0, x1)]
        faces = [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2] for k in range(len(pts) - 1)]
        base = len(verts)
        verts += [(x, y - 0.008, z - 0.006) for x, y, z in verts]
        faces += [[base + q for q in reversed(f)] for f in faces]
        p.add(verts, faces, 'Red' if i % 2 else 'Snow', angle=60, fix_normals=False)
    return [p.done()]


def group_ticket():
    """A roll of tickets, torn off one by one."""
    p = Part('group_ticket')
    p.box((0, 0.03, 0), (0.32, 0.06, 0.22), 'Navy', bevel=0.012)
    for s in (-1, 1):
        p.extrude([(-0.08, 0), (0.08, 0), (0.03, 0.22), (-0.03, 0.22)], 0.02, 'Navy', (s * 0.13, 0.05, 0), rot=(0, 90, 0))
    roll = Part('group_ticket__roll')
    roll.lathe([(0.03, -0.1), (0.15, -0.1), (0.15, 0.1), (0.03, 0.1)], 'HotPink', centre=(0, 0.24, 0), axis='x', segs=20)
    for i in range(8):
        a = i * math.pi / 4
        roll.box((0, 0.24 + 0.15 * math.sin(a), 0.15 * math.cos(a)), (0.2, 0.012, 0.01), 'Snow', bevel=0, rot=(-math.degrees(a), 0, 0))
    strip = [(0.38, 0.03), (0.26, 0.155), (0.12, 0.17), (0.03, 0.23), (0.02, 0.38)]
    verts = [(x, y, z) for y, z in strip for x in (-0.1, 0.1)]
    faces = [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2] for k in range(len(strip) - 1)]
    p.add(verts + [(x, y - 0.006, z - 0.004) for x, y, z in verts], faces + [[len(verts) + q for q in reversed(f)] for f in faces], 'HotPink', angle=60)
    p.letters('x4', 0.09, 0.006, 'Snow', (0, 0.205, 0.17), rot=(-6, 0, 0), bold=0.05)
    return [p.done(), roll.done(pivot=(0, 0.24, 0))]


def carpool_lane():
    """The blue sign of the lane for full cars."""
    p = Part('carpool_lane')
    p.cylinder((0, 0.012, 0), 0.11, 0.024, 'GunMetal', segs=14)
    p.limb([(0, 0.02, -0.02), (0, 0.5, -0.02)], 0.016, 'Iron', segs=7)
    p.extrude(rounded(0.42, 0.36, 0.05), 0.02, 'Blue', (0, 0.36, 0), bevel=0.004, back='Grey')
    p.extrude([(0, 0.055), (0.035, 0), (0, -0.055), (-0.035, 0)], 0.008, 'Snow', (0, 0.475, 0.013))
    for i in range(3):
        x = -0.12 + i * 0.12
        p.cylinder((x, 0.36, 0.013), 0.03, 0.008, 'Snow', axis='z', segs=12)
        p.extrude([(-0.045, 0), (0.045, 0), (0.035, 0.09), (-0.035, 0.09)], 0.008, 'Snow', (x, 0.23, 0.013))
    return [p.done()]


def party_bus():
    """Coloured bulbs all along the edge of the roof, in two circuits."""
    wire, one, two = Part('party_bus'), Part('party_bus__a'), Part('party_bus__b')
    colours = ('GlowRed', 'GlowYellow', 'GlowGreen', 'GlowCyan', 'GlowPink')
    for s in (-1, 1):
        points = []
        for i in range(11):
            z = lerp(-0.42, 1.42, i / 10)
            hit, _ = wire.cast('taxi', (s * 0.6, 2.0, z), (0, -1, 0))
            points.append((hit.x, hit.y + (0.05 if i % 2 == 0 else 0.022), hit.z))
            bulb = one if i % 2 else two
            with coarse(0.8):
                bulb.ball((hit.x, hit.y + 0.035, hit.z), (0.032, 0.042, 0.032), colours[(i + (s > 0)) % 5], segs=8, rings=6)
        wire.limb(points, 0.007, 'Ink', segs=4, steps=2)
    return [wire.done(), one.done(pivot=(0, 1.45, 0.5)), two.done(pivot=(0, 1.45, 0.5))]


# -- Devil's Deal --------------------------------------------------------------------------------


def black_cat():
    p = Part('black_cat')
    p.fuse(lambda: (
        p.ball((0, 0.12, -0.03), (0.13, 0.13, 0.15), 'Ink', segs=14, rings=10),
        p.ball((0, 0.23, 0.02), (0.09, 0.13, 0.09), 'Ink', segs=12, rings=8),
        [p.limb([(s * 0.05, 0.2, 0.07), (s * 0.05, 0.03, 0.1), (s * 0.05, 0.02, 0.14)], 0.032, 'Ink', segs=8) for s in (-1, 1)],
        [p.ball((s * 0.11, 0.06, 0.0), (0.05, 0.06, 0.09), 'Ink', segs=8, rings=6) for s in (-1, 1)],
    ), 'Ink', voxel=0.015, smooth=4, tris=500)
    head = Part('black_cat__head')
    head.ball((0, 0.4, 0.05), (0.1, 0.088, 0.088), 'Ink', segs=16, rings=10)
    for s in (-1, 1):
        head.cone((s * 0.06, 0.495, 0.04), 0.036, 0.003, 0.08, 'Ink', segs=6)
        head.ball((s * 0.038, 0.412, 0.128), (0.024, 0.026, 0.012), 'GlowGreen', segs=8, rings=6)
        head.ball((s * 0.038, 0.412, 0.139), (0.006, 0.022, 0.005), 'Ink', segs=6, rings=4)
        for k in (-1, 1):
            head.limb([(s * 0.025, 0.372, 0.135), (s * 0.13, 0.372 + k * 0.015, 0.13)], 0.003, 'Silver', segs=3)
    head.ball((0, 0.382, 0.138), (0.012, 0.009, 0.01), 'Pink', segs=6, rings=4)
    tail = Part('black_cat__tail')
    tail.limb([(0.06, 0.05, -0.12), (0.2, 0.06, -0.14), (0.27, 0.18, -0.12), (0.22, 0.32, -0.1), (0.27, 0.42, -0.1)], [0.03, 0.028, 0.026, 0.026, 0.022], 'Ink',
              segs=8, steps=4)
    return [p.done(shade=0.3), head.done(pivot=(0, 0.34, 0.03), shade=0.3), tail.done(pivot=(0.06, 0.05, -0.12), shade=0.3)]


def fine_print():
    """A contract, and the glass it takes to read it."""
    p = Part('fine_print')
    p.box((0, 0.22, -0.05), (0.32, 0.4, 0.012), 'Paper', bevel=0, rot=(-14, 0, 0))
    for y, z in ((0.42, -0.105), (0.03, 0.0)):
        p.cylinder((0, y, z), 0.03, 0.34, 'Bone', axis='x', segs=12)
        for s in (-1, 1):
            p.ball((s * 0.19, y, z), 0.024, 'DarkWood', segs=8, rings=6)
    with p.at((0, 0.22, -0.043), (-14, 0, 0)):
        for i in range(13):
            w = 0.24 if i % 4 != 3 else 0.14
            p.box(((w - 0.24) / 2, 0.15 - i * 0.021, 0.002), (w, 0.006 if i else 0.014, 0.003), 'Ink', bevel=0)
        p.cylinder((0.09, -0.15, 0.004), 0.034, 0.012, 'Red', axis='z', segs=10)
    glass = Part('fine_print__glass')
    glass.torus((0.03, 0.22, 0.09), 0.095, 0.013, 'Brass', axis='z', segs=20, sides=6)
    glass.cylinder((0.03, 0.22, 0.09), 0.09, 0.012, 'Clear', axis='z', segs=20)
    glass.limb([(0.1, 0.15, 0.09), (0.21, 0.04, 0.09)], [0.014, 0.02], 'DarkWood', segs=7)
    return [p.done(), glass.done(pivot=(0.03, 0.22, 0.09))]


def devils_tail():
    """Comes out next to the number plate and curls up behind the boot."""
    tail = Part('devils_tail__tail')
    z = TAIL + 0.02
    path = [(0.55, 0.5, z - 0.05), (0.62, 0.48, z + 0.25), (0.84, 0.62, z + 0.42), (0.98, 0.95, z + 0.36), (0.86, 1.25, z + 0.3), (0.98, 1.5, z + 0.32)]
    tail.limb(path, [0.055, 0.05, 0.045, 0.038, 0.03, 0.024], 'Red', segs=8, steps=4)
    tail.extrude([(0, 0.2), (0.13, -0.02), (0.05, 0.02), (0, -0.03), (-0.05, 0.02), (-0.13, -0.02)], 0.045, 'DarkRed', (1.0, 1.54, z + 0.32), rot=(0, 0, -14), bevel=0.012)
    fork = Part('devils_tail')  # and his pitchfork on the other side
    fork.limb([(-0.93, 0.62, -0.7), (-0.99, 0.72, 1.1)], 0.016, 'DarkWood', segs=6)
    fork.limb([(-0.93, 0.79, -0.72), (-0.93, 0.62, -0.7), (-0.93, 0.45, -0.72)], 0.018, 'RedMetal', segs=6)
    for y in (0.45, 0.62, 0.79):
        fork.limb([(-0.93, y, -0.71), (-0.94, y, -1.0)], [0.018, 0.004], 'RedMetal', segs=6)
    return [fork.done(), tail.done(pivot=(0.55, 0.5, z - 0.05))]


# -- Last Minute ---------------------------------------------------------------------------------


def photo_finish():
    """Chequered flags on the back corners."""
    out = []
    poles = Part('photo_finish')
    for s, side in ((-1, 'l'), (1, 'r')):
        x, z = s * 0.695, 2.22
        poles.cylinder((x, 1.05, z), 0.033, 0.048, 'Gum', segs=8)
        poles.limb([(x, 1.05, z), (x, 1.41, z)], 0.009, 'Chrome', segs=6)
        poles.ball((x, 1.415, z), 0.019, 'Gold', segs=8, rings=6)
        flag = Part(f'photo_finish__flag_{side}')
        # A tapered pennant, with a folded leading edge around the pole.
        for i in range(5):
            for k in range(3):
                if i == 4 and k != 1:
                    continue
                wave = 0.012 * math.sin(i * 1.2)
                flag.box((x + wave, 1.36 - k * 0.052, z + 0.026 + i * 0.052),
                         (0.012, 0.053, 0.053), 'Snow' if (i + k) % 2 else 'Ink', bevel=0)
        out.append(flag.done(pivot=(x, 1.31, z), shade=0.2))
    return [poles.done(), *out]


def overtime():
    """The only lit windows in the street, and the moon."""
    p = Part('overtime')
    p.box((0, 0.21, -0.03), (0.26, 0.42, 0.2), 'Navy', bevel=0.008)
    p.box((0, 0.425, -0.03), (0.28, 0.02, 0.22), 'DarkGrey', bevel=0.004)
    p.box((0.22, 0.13, -0.05), (0.16, 0.26, 0.16), 'DarkPurple', bevel=0.008)
    p.box((-0.21, 0.1, -0.05), (0.14, 0.2, 0.16), 'DarkGrey', bevel=0.008)
    lit = Part('overtime__lit')
    for i in range(4):
        for k in range(5):
            on = (i * 3 + k * 5) % 7 < 3
            (lit if on else p).box((-0.09 + i * 0.06, 0.08 + k * 0.072, 0.072), (0.038, 0.046, 0.008), 'GlowYellow' if on else 'Ink', bevel=0)
    for x, y in ((0.19, 0.1), (0.25, 0.18), (-0.23, 0.13)):
        lit.box((x, y, 0.033), (0.034, 0.04, 0.008), 'GlowAmber', bevel=0)
    moon = Part('overtime__moon')
    moon.torus((0.2, 0.46, 0), 0.05, 0.034, 'GlowYellow', axis='z', segs=16, sides=6, a0=60, a1=300, squash=0.5)
    return [p.done(), lit.done(pivot=(0, 0.22, 0.07)), moon.done(pivot=(0.2, 0.46, 0))]


def borrowed_time():
    """A grandfather clock."""
    p = Part('borrowed_time')
    p.box((0, 0.05, 0), (0.28, 0.1, 0.17), 'DarkWood', bevel=0.01)
    for s in (-1, 1):
        p.box((s * 0.09, 0.22, 0), (0.035, 0.26, 0.13), 'DarkWood', bevel=0.004)
    p.box((0, 0.22, -0.05), (0.18, 0.26, 0.02), 'Coffee', bevel=0)
    p.box((0, 0.44, 0), (0.28, 0.22, 0.17), 'DarkWood', bevel=0.012)
    p.extrude([(-0.15, 0), (0.15, 0), (0.09, 0.06), (0, 0.09), (-0.09, 0.06)], 0.16, 'DarkWood', (0, 0.545, 0), bevel=0.006)
    with p.at((0, 0.44, 0)):
        clock_face(p, 0.09, 0.09, face='Ivory')
        p.torus((0, 0, 0.092), 0.093, 0.009, 'Brass', axis='z', segs=20, sides=5)
    bob = Part('borrowed_time__bob')
    bob.limb([(0, 0.34, 0.02), (0, 0.16, 0.02)], 0.006, 'Brass', segs=5)
    bob.cylinder((0, 0.14, 0.02), 0.036, 0.018, 'Gold', axis='z', segs=16, bevel=0.005)
    return [p.done(), bob.done(pivot=(0, 0.34, 0.02))]


def club_jacket():
    """The jacket of the drivers' club on a tailor's stand, its back to the camera."""
    p = Part('club_jacket')
    p.lathe([(0, 0), (0.13, 0), (0.13, 0.02), (0.02, 0.04), (0.016, 0.14), (0, 0.14)], 'DarkWood', segs=14)
    p.fuse(lambda: (
        p.box((0, 0.3, 0), (0.32, 0.32, 0.15), 'Navy', bevel=0.05, segs=2),
        [p.limb([(s * 0.15, 0.42, 0), (s * 0.24, 0.3, 0), (s * 0.25, 0.17, 0.02)], [0.065, 0.055, 0.048], 'Navy', segs=10, steps=2) for s in (-1, 1)],
    ), 'Navy', voxel=0.015, smooth=3, tris=600)
    p.torus((0, 0.475, 0), 0.062, 0.022, 'Taxi', segs=14, sides=6)
    p.box((0, 0.15, 0), (0.33, 0.04, 0.16), 'Taxi', bevel=0.012)
    for s in (-1, 1):
        p.cylinder((s * 0.251, 0.15, 0.02), 0.052, 0.03, 'Taxi', segs=12)
    p.letters('RAXI', 0.075, 0.012, 'Taxi', (0, 0.385, 0.078), bold=0.05)
    p.extrude(star(5, 0.06, 0.026), 0.012, 'Taxi', (0, 0.275, 0.079), bevel=0.002)
    p.ball((0, 0.5, 0), (0.045, 0.03, 0.045), 'Wood', segs=10, rings=6)
    return [p.done()]


# -- on the road ---------------------------------------------------------------------------------


def road_wrecking_ball():
    p = Part('road_wrecking_ball')
    p.ball((0, 0, 0), 0.75, 'GunMetal', segs=22, rings=14)
    p.torus((0, 0, 0), 0.75, 0.05, 'Iron', segs=26, sides=6)
    p.cylinder((0, 0.76, 0), 0.16, 0.12, 'Iron', segs=12, bevel=0.03)
    p.torus((0, 0.9, 0), 0.13, 0.045, 'Iron', axis='z', segs=14, sides=6)
    for i in range(6):  # dents from earlier work
        a = i * 1.7
        p.ball((0.66 * math.cos(a), 0.25 * math.sin(i * 2.3), 0.66 * math.sin(a)), (0.12, 0.1, 0.12), 'Iron', segs=7, rings=5)
    return [p.done(samples=12)]


def road_chain_link():
    """Its long side along Z."""
    p = Part('road_chain_link')
    with p.at(scale=(0.62, 1, 1.25)):
        p.torus((0, 0, 0), 0.24, 0.06, 'Iron', segs=14, sides=5)
    return [p.done(samples=8, shade=0.3)]


STANDING = [slide_in_service, air_miles, landing_party, first_class, rush_hour_fm, nerves_of_steel, danger_money, matador_cape, scrap_dealer, spare_parts,
            domino_effect, tailwind, fotoradar, egg_timer, spare_battery, glovebox, echo_chamber, extra_layer, sealed_delivery, green_wave, packing_peanuts,
            airbag_cannon, money_clip, coin_magnet, money_to_burn, time_is_money, folding_seat, group_ticket, carpool_lane, black_cat, fine_print, overtime,
            borrowed_time, club_jacket]
FITTED = [burnt_rubber, hot_rims, meltdown, trampoline_tires, bullet_dodge, wrecking_ball, sound_barrier, static_cling, party_bus, devils_tail, photo_finish]
# Shown for a number, whatever the powers are
SIGNS = [hot_glow, scrap_pile]
ON_ROAD = [road_wrecking_ball, road_chain_link]
