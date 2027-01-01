"""Things that stand on the taxi: on the boot, the roof, the bonnet, or on racks once those are full.

The game picks the place, so every one of them stands on the origin, faces +Z (towards the player,
who sees the taxi from behind) and stays within 0.42 m each way and about 0.55 m in height.

Names: `power` is the part that stands still, `power__2` and `power__3` appear with the second and
third copy of the power, and `power__lid` or `power__2__dish` are parts that the game moves around
their origin.
"""

import math

from powerkit import Part, arc, coarse, fine, lerp, rounded, star
from powers_road import clock_face, seat, sitting_person


# -- passive powers ------------------------------------------------------------------------------


def generous_meter():
    p = Part('generous_meter')
    p.box((0, 0.025, 0), (0.24, 0.05, 0.16), 'Chrome', bevel=0.01)
    p.box((0, 0.17, 0), (0.38, 0.25, 0.2), 'Coal', bevel=0.035, segs=2)
    p.box((0, 0.2, 0.1), (0.32, 0.13, 0.02), 'Ink', bevel=0.012)
    p.letters('88.80', 0.085, 0.012, 'GlowRed', (0, 0.2, 0.113))
    for i, c in enumerate(('GlowGreen', 'GlowAmber', 'GlowRed', 'Silver')):
        p.box((-0.12 + i * 0.08, 0.09, 0.105), (0.055, 0.035, 0.02), c, bevel=0.006)
    p.box((0, 0.3, 0), (0.3, 0.02, 0.14), 'Taxi', bevel=0.006)
    flag = Part('generous_meter__flag')
    flag.cylinder((0.14, 0.36, 0), 0.012, 0.14, 'Chrome', segs=6)
    flag.extrude(rounded(0.2, 0.1, 0.02), 0.014, 'Red', (0.05, 0.44, 0), bevel=0.003)
    flag.letters('TAXI', 0.05, 0.006, 'Snow', (0.05, 0.44, 0.009))
    receipt = Part('generous_meter__2')
    pts = [(0.2, 0.2), (0.24, 0.26), (0.27, 0.18), (0.29, 0.05), (0.33, 0.012), (0.42, 0.01)]
    ribbon(receipt, [(x, y, 0) for x, y in pts], 0.09, 'Snow')
    for i in range(3):
        receipt.box((0.275 + i * 0.006, 0.15 - i * 0.03, 0.0), (0.012, 0.006, 0.06), 'Ink', bevel=0)
    gold = Part('generous_meter__3')
    stack(gold, (-0.25, 0, 0.02), 7)
    stack(gold, (-0.29, 0, 0.13), 4)
    return [p.done(), flag.done(pivot=(0.14, 0.3, 0)), receipt.done(), gold.done()]


def ribbon(p, points, width, mat, steps=4):
    """Paper or cloth strip that lies across the path (its width along Z)."""
    from mathutils import Vector
    pts, _ = p.smooth_path([Vector(q) for q in points], [0] * len(points), fine(steps))
    verts = [(q.x, q.y, side * width / 2) for q in pts for side in (-1, 1)]
    n = len(pts)
    faces = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n - 1)]
    base = len(verts)
    verts += [(x, y - 0.004, z) for x, y, z in verts]
    faces += [[base + k for k in reversed(f)] for f in faces]
    p.add(verts, faces, mat, angle=60)


def stack(p, foot, coins, radius=0.055):
    for i in range(coins):
        dx, dz = 0.006 * math.sin(i * 2.3), 0.006 * math.cos(i * 3.1)
        p.cylinder((foot[0] + dx, foot[1] + 0.009 + i * 0.018, foot[2] + dz), radius, 0.016, 'Gold' if i % 2 else 'OldGold', segs=12)


def smooth_operator():
    p = Part('smooth_operator')
    p.lathe([(0, 0), (0.1, 0), (0.1, 0.012), (0.03, 0.03), (0.018, 0.12), (0.03, 0.16), (0.21, 0.17), (0.225, 0.19), (0.21, 0.182), (0, 0.178)],
            'Chrome', segs=20)
    glass = Part('smooth_operator__glass')
    glass.lathe([(0, 0.186), (0.055, 0.186), (0.075, 0.4), (0.068, 0.4), (0.05, 0.2), (0, 0.2)], 'Clear', segs=14)
    glass.lathe([(0, 0.196), (0.051, 0.196), (0.064, 0.345), (0, 0.345)], 'Azure', segs=14)
    glass.lathe([(0, 0.35), (0.064, 0.349), (0.06, 0.352), (0, 0.352)], 'Ice', segs=14)
    glass.box((0.02, 0.35, 0.01), (0.04, 0.035, 0.04), 'Ice', bevel=0.006, rot=(15, 30, 10))
    vase = Part('smooth_operator__2')
    vase.lathe([(0, 0.186), (0.03, 0.186), (0.036, 0.23), (0.016, 0.28), (0.022, 0.29)], 'Teal', centre=(0.13, 0, -0.05), segs=10)
    vase.limb([(0.13, 0.28, -0.05), (0.135, 0.36, -0.05), (0.12, 0.43, -0.04)], 0.006, 'DarkGreen', segs=4)
    for i in range(6):
        a = i * math.pi / 3
        vase.ball((0.12 + 0.028 * math.cos(a), 0.44 + 0.028 * math.sin(a), -0.035), (0.02, 0.02, 0.01), 'Red', segs=6, rings=4)
    vase.ball((0.12, 0.44, -0.028), 0.016, 'Yellow', segs=6, rings=4)
    candle = Part('smooth_operator__3')
    candle.cylinder((-0.13, 0.25, -0.04), 0.018, 0.13, 'Ivory', segs=8)
    candle.cylinder((-0.13, 0.195, -0.04), 0.045, 0.02, 'Gold', segs=12)
    candle.ball((-0.13, 0.345, -0.04), (0.014, 0.032, 0.014), 'GlowAmber', segs=6, rings=6)
    return [p.done(), glass.done(pivot=(0, 0.186, 0)), vase.done(), candle.done()]


def heap(p, count, y0, y1, radius, seed=1.0, size=0.045, deep=1.0):
    """Coins thrown into a pile, round or `deep` times as deep as it is wide."""
    for i in range(count):
        a, t = i * 2.399 + seed, (i + 0.5) / count
        r = radius * math.sqrt(1 - t * 0.85) * (0.35 + 0.6 * ((i * 0.618) % 1))
        p.cylinder((r * math.cos(a), lerp(y0, y1, t), r * math.sin(a) * deep), size, 0.012, 'Gold' if i % 3 else 'OldGold', segs=7)
        obj = p.parts[-1]
        tilt(obj, (30 * math.sin(i * 1.7), 0, 30 * math.cos(i * 2.9)))


def tilt(obj, rot):
    from carkit import rotate, to_blender, to_game
    pts = [to_game(v.co) for v in obj.data.vertices]
    c = [sum(q[k] for q in pts) / len(pts) for k in range(3)]
    for v, q in zip(obj.data.vertices, pts):
        r = rotate((q[0] - c[0], q[1] - c[1], q[2] - c[2]), rot)
        v.co = to_blender((r[0] + c[0], r[1] + c[1], r[2] + c[2]))


def tip_jar():
    p = Part('tip_jar')
    p.lathe([(0, 0), (0.14, 0), (0.155, 0.02), (0.155, 0.25), (0.12, 0.3), (0.12, 0.33), (0.112, 0.33), (0.112, 0.3), (0.145, 0.24), (0.145, 0.015), (0, 0.012)],
            'Clear', segs=18)
    p.torus((0, 0.325, 0), 0.12, 0.014, 'Chrome', segs=18, sides=5)
    p.lathe([(0, 0.012), (0.142, 0.012), (0.142, 0.055), (0, 0.065)], 'OldGold', segs=14)
    heap(p, 10, 0.06, 0.09, 0.12)
    # Label
    arc_label(p, 0.158, 0.105, 0.2, -48, 48, 'Paper')
    p.letters('TIPS', 0.055, 0.01, 'Red', (0, 0.152, 0.158))
    more = Part('tip_jar__2')
    more.lathe([(0, 0.06), (0.142, 0.05), (0.142, 0.13), (0, 0.15)], 'OldGold', segs=14)
    heap(more, 10, 0.14, 0.17, 0.12, 2)
    full = Part('tip_jar__3')
    full.lathe([(0, 0.13), (0.142, 0.12), (0.142, 0.22), (0.11, 0.29), (0, 0.32)], 'OldGold', segs=14)
    heap(full, 12, 0.29, 0.37, 0.1, 3)
    for turn, lean in ((20, -18), (-50, 22), (100, 14)):
        with full.at((0, 0.3, 0), (lean, turn, 0)):
            full.box((0, 0.1, 0), (0.12, 0.2, 0.006), 'Green', bevel=0)
            full.cylinder((0, 0.13, 0), 0.03, 0.012, 'Paper', axis='z', segs=10)
    return [p.done(), more.done(), full.done()]


def arc_label(p, radius, y0, y1, a0, a1, mat, steps=8):
    steps = fine(steps)
    verts, faces = [], []
    for i in range(steps + 1):
        a = math.radians(lerp(a0, a1, i / steps))
        verts += [(radius * math.sin(a), y0, radius * math.cos(a)), (radius * math.sin(a), y1, radius * math.cos(a))]
    faces = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(steps)]
    p.add(verts, faces, mat, angle=60)


def local_knowledge():
    p = Part('local_knowledge')
    p.cylinder((0, 0.02, 0), 0.13, 0.04, 'Stone', segs=14, bevel=0.01)
    for i in range(6):
        p.cylinder((0, 0.07 + i * 0.055, 0), 0.02, 0.055, 'Red' if i % 2 else 'Snow', segs=8)
    # Folded street map leaning against the post
    for i in range(4):
        x0, x1 = -0.18 + i * 0.09, -0.09 + i * 0.09
        z0, z1 = (0.1, 0.13) if i % 2 else (0.13, 0.1)
        verts = [(x0, 0.04, z0), (x1, 0.04, z1), (x1, 0.2, z1 - 0.05), (x0, 0.2, z0 - 0.05)]
        p.add(verts + verts, [[0, 1, 2, 3], [7, 6, 5, 4]], 'Paper', angle=5)
    p.limb([(-0.15, 0.08, 0.128), (-0.06, 0.13, 0.105), (0.03, 0.09, 0.125), (0.13, 0.16, 0.09)], 0.007, 'Red', segs=4, steps=3)
    p.limb([(-0.12, 0.17, 0.09), (0.02, 0.06, 0.13)], 0.005, 'Blue', segs=4)
    p.limb([(0.02, 0.17, 0.09), (0.14, 0.07, 0.115)], 0.005, 'Green', segs=4)
    arrow = Part('local_knowledge__arrow')
    # Points to -Z and lies flat, so that it reads from behind and above
    outline = [(-0.07, -0.2), (0.07, -0.2), (0.07, 0.02), (0.17, 0.02), (0, 0.24), (-0.17, 0.02), (-0.07, 0.02)]
    arrow.extrude(outline, 0.045, 'GlowGreen', (0, 0.47, 0), rot=(-68, 0, 0), bevel=0.012)
    arrow.extrude([(x * 1.22, y * 1.14 - 0.004) for x, y in outline], 0.03, 'Snow', (0, 0.462, 0.0), rot=(-68, 0, 0), bevel=0.008)
    arrow.cylinder((0, 0.42, 0), 0.03, 0.04, 'Chrome', segs=10)
    return [p.done(), arrow.done(pivot=(0, 0.4, 0))]


def spanner(p, length, width, thick, mat):
    """Open spanner standing on the origin."""
    w = width
    jaw = [(-0.18 * w, 0.62 * length), (-0.5 * w, 0.72 * length), (-0.52 * w, 0.9 * length), (-0.3 * w, length), (-0.2 * w, 0.86 * length),
           (0.0, 0.8 * length), (0.2 * w, 0.86 * length), (0.3 * w, length), (0.52 * w, 0.9 * length), (0.5 * w, 0.72 * length), (0.18 * w, 0.62 * length)]
    foot = [(0.18 * w, 0.16 * length)] + [(x, y) for x, y in arc(0.36 * w, 60, -240, 10, 0, 0.09 * length)] + [(-0.18 * w, 0.16 * length)]
    p.extrude(jaw[::-1] + foot[::-1], thick, mat, bevel=thick * 0.18)


def mechanics_discount():
    p = Part('mechanics_discount')
    p.box((0, 0.1, 0), (0.4, 0.17, 0.2), 'Red', bevel=0.018)
    p.box((0, 0.2, 0), (0.41, 0.05, 0.21), 'DarkRed', bevel=0.016)
    p.torus((0, 0.225, 0), 0.075, 0.014, 'Chrome', axis='z', segs=10, sides=6, a0=0, a1=180, squash=1)
    for x in (-0.13, 0.13):
        p.box((x, 0.18, 0.106), (0.04, 0.06, 0.02), 'Chrome', bevel=0.005)
    p.letters('SALE', 0.075, 0.012, 'Yellow', (0, 0.095, 0.105))
    with p.at((0.17, 0.02, -0.12), (0, 0, -14)):
        spanner(p, 0.42, 0.13, 0.024, 'Chrome')
    second = Part('mechanics_discount__2')
    with second.at((-0.16, 0.02, -0.13), (0, 0, 16)):
        second.cylinder((0, 0.19, 0), 0.016, 0.38, 'Wood', segs=8)
        second.box((0, 0.4, 0), (0.17, 0.065, 0.06), 'Iron', bevel=0.012)
    second.cylinder((0.02, 0.32, -0.02), 0.045, 0.09, 'Green', segs=12, bevel=0.006)
    second.cone((0.02, 0.385, -0.02), 0.035, 0.008, 0.05, 'Brass', segs=8)
    second.limb([(0.02, 0.4, -0.02), (0.05, 0.45, 0), (0.12, 0.45, 0.03)], 0.007, 'Brass', segs=5, steps=3)
    return [p.done(), second.done()]


def double_booking():
    p = Part('double_booking')
    p.box((0, 0.1, 0.02), (0.36, 0.12, 0.32), 'Red', bevel=0.035, segs=2)
    p.box((0, 0.18, 0.05), (0.22, 0.07, 0.25), 'DarkRed', bevel=0.03, segs=2)
    with p.at((0, 0.3, -0.13), (-10, 0, 0)):
        p.extrude([(-0.17, -0.2), (0.17, -0.2), *arc(0.17, 0, 180, 8, 0, 0.06)], 0.09, 'Red', bevel=0.025)
        for x, y in ((-0.06, 0.02), (0.06, 0.02), (0, 0.1), (-0.1, 0.1), (0.1, 0.1)):
            p.ball((x, y, 0.045), (0.014, 0.014, 0.008), 'Gold', segs=6, rings=4)
    for s in (-1, 1):
        p.cylinder((s * 0.16, 0.2, 0.03), 0.045, 0.28, 'Red', axis='z', segs=12, bevel=0.012)
        p.cylinder((s * 0.16, 0.2, 0.174), 0.03, 0.01, 'Gold', axis='z', segs=10)
        for z in (-0.1, 0.13):
            p.cone((s * 0.13, 0.02, z), 0.012, 0.024, 0.05, 'DarkWood', segs=8)
    guest = Part('double_booking__guest')
    with coarse(0.7), guest.at((0, 0.21, 0.0), scale=0.46):
        sitting_person(guest, 'Purple', 'Coal', 'Rust', False)
        guest.cylinder((0, 0.8, 0), 0.19, 0.02, 'Straw', segs=12)
        guest.cylinder((0, 0.86, 0), 0.11, 0.12, 'Straw', segs=12, bevel=0.02)
        guest.torus((0, 0.82, 0), 0.112, 0.014, 'Red', segs=12, sides=4)
    return [p.done(), guest.done(pivot=(0, 0.2, 0))]


def cup(p, foot, height=0.13, sleeve='Leather'):
    x, y, z = foot
    p.lathe([(0, y), (0.036, y), (0.052, y + height), (0, y + height)], 'Snow', centre=(x, 0, z), segs=12)
    p.lathe([(0.04, y + height * 0.3), (0.0475, y + height * 0.32), (0.052, y + height * 0.72), (0.044, y + height * 0.75)], sleeve, centre=(x, 0, z), segs=12)
    p.lathe([(0, y + height), (0.056, y + height), (0.056, y + height + 0.012), (0.044, y + height + 0.026), (0, y + height + 0.022)], 'Coal',
            centre=(x, 0, z), segs=12)


def coffee_thermos():
    p = Part('coffee_thermos')
    p.lathe([(0, 0), (0.085, 0), (0.09, 0.012), (0.09, 0.05), (0.088, 0.055), (0.088, 0.3), (0.09, 0.305), (0.09, 0.33), (0.06, 0.375), (0.058, 0.39)],
            ['Chrome'] * 4 + ['DarkGreen'] + ['Chrome'] * 4, segs=16)
    p.lathe([(0, 0.385), (0.066, 0.385), (0.07, 0.4), (0.062, 0.47), (0.05, 0.48), (0, 0.48)], 'Chrome', segs=16)
    p.torus((0.09, 0.19, 0), 0.075, 0.013, 'Coal', axis='z', segs=10, sides=6, a0=-90, a1=90)
    for i in range(3):  # a steaming cup painted on it
        x = -0.03 + i * 0.03
        p.limb([(x, 0.2, 0.09), (x + 0.01, 0.225, 0.09), (x, 0.25, 0.09)], 0.005, 'Ivory', segs=4)
    p.box((0, 0.155, 0.088), (0.08, 0.05, 0.012), 'Ivory', bevel=0.01)
    two = Part('coffee_thermos__2')
    cup(two, (-0.15, 0, 0.06))
    three = Part('coffee_thermos__3')
    cup(three, (0.02, 0, 0.16), 0.11, 'Teal')
    with three.at((0.15, 0.03, 0.12), (0, 25, 0)):  # croissant
        three.limb([(-0.09, 0, 0.03), (-0.05, 0.01, -0.02), (0, 0.014, -0.035), (0.05, 0.01, -0.02), (0.09, 0, 0.03)], [0.014, 0.032, 0.042, 0.032, 0.014],
                   'Fur', segs=7, steps=2)
        for x in (-0.045, 0, 0.045):
            three.torus((x, 0.01, -0.028 + abs(x) * 0.3), 0.036 - abs(x) * 0.15, 0.007, 'Rust', axis='x', segs=8, sides=4)
    return [p.done(), two.done(), three.done()]


def time_bank():
    p = Part('time_bank')
    p.box((0, 0.21, 0), (0.38, 0.36, 0.3), 'DarkGrey', bevel=0.025, segs=2)
    p.box((0, 0.21, 0.148), (0.31, 0.29, 0.02), 'Grey', bevel=0.012)
    for s in (-1, 1):
        for z in (-0.1, 0.1):
            p.cylinder((s * 0.14, 0.015, z), 0.028, 0.04, 'Coal', segs=8)
        p.cylinder((-0.165, 0.21 + s * 0.1, 0.15), 0.014, 0.07, 'Chrome', segs=8)
    for x, y in ((-0.13, 0.09), (0.13, 0.09), (-0.13, 0.33), (0.13, 0.33)):
        p.ball((x, y, 0.158), 0.01, 'Chrome', segs=6, rings=4)
    with p.at((-0.02, 0.24, 0.158)):
        clock_face(p, 0.085, 0.004, hands=False)
        p.torus((0, 0, 0.004), 0.088, 0.01, 'Gold', axis='z', segs=20, sides=6)
    dial = Part('time_bank__dial')
    with dial.at((-0.02, 0.24, 0.175)):
        for turn, length, width in ((0, 0.062, 0.012), (120, 0.045, 0.015)):
            with dial.at(rot=(0, 0, turn)):
                dial.box((0, length / 2, 0), (width, length, 0.008), 'Ink', bevel=0)
        dial.cylinder((0, 0, 0.003), 0.012, 0.014, 'Red', axis='z', segs=8)
    wheel = Part('time_bank__wheel')
    with wheel.at((0.1, 0.13, 0.185)):
        wheel.torus((0, 0, 0), 0.05, 0.009, 'Chrome', axis='z', segs=14, sides=5)
        for turn in (0, 60, 120):
            with wheel.at(rot=(0, 0, turn)):
                wheel.cylinder((0, 0, 0), 0.006, 0.1, 'Chrome', segs=5)
        wheel.cylinder((0, 0, -0.01), 0.016, 0.04, 'Chrome', axis='z', segs=8)
    return [p.done(), dial.done(pivot=(-0.02, 0.24, 0.175)), wheel.done(pivot=(0.1, 0.13, 0.185))]


def second_shift():
    p = Part('second_shift')
    for s in (-1, 1):
        p.box((s * 0.19, 0.24, 0), (0.035, 0.46, 0.06), 'DarkWood', bevel=0.01)
        p.cylinder((s * 0.165, 0.29, 0), 0.02, 0.03, 'Gold', axis='x', segs=8)
    p.box((0, 0.02, 0), (0.42, 0.04, 0.2), 'DarkWood', bevel=0.012)
    glass = Part('second_shift__glass')
    c = 0.29
    for s in (-1, 1):
        glass.cylinder((0, c + s * 0.19, 0), 0.115, 0.03, 'Wood', segs=14, bevel=0.008)
        glass.torus((0, c + s * 0.172, 0), 0.1, 0.008, 'Gold', segs=14, sides=4)
        for i in range(3):
            a = i * 2 * math.pi / 3 + 0.5
            glass.cylinder((0.1 * math.cos(a), c, 0.1 * math.sin(a)), 0.007, 0.36, 'Gold', segs=5)
    glass.lathe([(0, c - 0.17), (0.08, c - 0.17), (0.088, c - 0.1), (0.05, c - 0.03), (0.014, c), (0.05, c + 0.03), (0.088, c + 0.1), (0.08, c + 0.17), (0, c + 0.17)],
                'Clear', segs=16)
    glass.lathe([(0, c - 0.165), (0.076, c - 0.165), (0.083, c - 0.115), (0.03, c - 0.07), (0, c - 0.055)], 'GlowAmber', segs=14)
    glass.lathe([(0, c + 0.012), (0.03, c + 0.024), (0.06, c + 0.055), (0.055, c + 0.062), (0, c + 0.05)], 'GlowAmber', segs=14)
    glass.cylinder((0, c - 0.03, 0), 0.004, 0.09, 'GlowAmber', segs=4)
    return [p.done(), glass.done(pivot=(0, c, 0))]


def ghost_cab():
    p = Part('ghost_cab')
    # A gravestone for whoever parks here
    p.box((0, 0.02, -0.03), (0.32, 0.04, 0.24), 'DarkGreen', bevel=0.015)
    p.extrude([(-0.12, 0), (0.12, 0), *arc(0.12, 0, 180, 8, 0, 0.2)], 0.06, 'Stone', (0, 0.03, -0.1), bevel=0.012)
    p.letters('BOO', 0.06, 0.012, 'Coal', (0, 0.22, -0.066))
    ghost = Part('ghost_cab__ghost')
    n, rows = fine(14), fine(8)
    verts, faces = [], []
    for j in range(rows + 1):
        t = j / rows
        y = 0.5 - 0.36 * t
        r = 0.105 * math.sqrt(max(0, 1 - (1 - min(1, t * 2.6)) ** 2)) * (1 + 0.45 * max(0, t - 0.35))
        for i in range(n):
            a = 2 * math.pi * i / n
            fold = 1 + 0.16 * t * t * math.sin(a * 5 + 0.6)
            verts.append((r * fold * math.cos(a), y - (0.03 * math.sin(a * 5) * t ** 3), r * fold * math.sin(a)))
    for j in range(rows):
        for i in range(n):
            k = (i + 1) % n
            faces.append([j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i][::-1])
    ghost.add(verts, faces, 'GlowWhite', angle=80)
    for s in (-1, 1):
        ghost.ball((s * 0.038, 0.41, 0.098), (0.018, 0.03, 0.014), 'Ink', segs=8, rings=6)
        ghost.limb([(s * 0.1, 0.33, 0.03), (s * 0.15, 0.36, 0.07), (s * 0.17, 0.4, 0.09)], [0.035, 0.03, 0.02], 'GlowWhite', segs=6, steps=2)
    ghost.ball((0, 0.35, 0.112), (0.018, 0.024, 0.012), 'Ink', segs=8, rings=6)
    return [p.done(), ghost.done(pivot=(0, 0.14, 0))]


def piggy_bank():
    pig = Part('piggy_bank__pig')
    with pig.at(rot=(0, 32, 0)):
        pig.fuse(lambda: (
            pig.ball((0, 0.2, 0), (0.135, 0.13, 0.175), 'Pink', segs=16, rings=10),
            pig.ball((0, 0.225, 0.14), (0.095, 0.09, 0.09), 'Pink', segs=12, rings=8),
            pig.cylinder((0, 0.21, 0.225), 0.048, 0.05, 'Pink', axis='z', segs=12),
            *[pig.limb([(s * 0.07, 0.12, z), (s * 0.075, 0.02, z)], [0.045, 0.038], 'Pink', segs=8) for s in (-1, 1) for z in (-0.09, 0.09)],
        ), 'Pink', voxel=0.013, smooth=4, tris=460)
        for s in (-1, 1):
            pig.ball((s * 0.017, 0.21, 0.25), (0.009, 0.013, 0.006), 'Rose', segs=6, rings=4)
            pig.ball((s * 0.047, 0.265, 0.21), 0.021, 'Ink', segs=8, rings=6)
            pig.ball((s * 0.047 - 0.005, 0.272, 0.228), 0.007, 'Snow', segs=6, rings=4)
            pig.extrude([(-0.04, 0), (0.04, 0), (0.005, 0.075)], 0.018, 'Rose', (s * 0.06, 0.29, 0.13), rot=(-20, 0, -s * 24), bevel=0.004)
        pig.torus((0, 0.23, -0.185), 0.022, 0.008, 'Rose', axis='z', segs=9, sides=5, a0=-40, a1=280)
        pig.box((0, 0.328, -0.01), (0.075, 0.012, 0.014), 'Ink', bevel=0)
        with pig.at((0, 0.372, -0.01)):
            pig.cylinder((0, 0, 0), 0.056, 0.01, 'OldGold', axis='z', segs=14)
            pig.torus((0, 0, 0), 0.052, 0.009, 'Gold', axis='z', segs=14, sides=4)
            pig.letters('$', 0.068, 0.018, 'Gold', bold=0.05)
    return [pig.done(pivot=(0, 0, 0))]


def jump_leads():
    p = Part('jump_leads')
    p.box((0, 0.11, 0), (0.34, 0.2, 0.2), 'Coal', bevel=0.014)
    p.box((0, 0.215, 0), (0.35, 0.035, 0.21), 'DarkGrey', bevel=0.01)
    p.box((0, 0.11, 0.102), (0.26, 0.1, 0.01), 'Yellow', bevel=0.004)
    bolt = [(0.018, 0.06), (-0.035, -0.008), (-0.005, -0.008), (-0.018, -0.06), (0.035, 0.012), (0.005, 0.012)]
    p.extrude(bolt, 0.012, 'Ink', (0, 0.11, 0.11), scale=0.75)
    p.letters('+', 0.05, 0.01, 'Red', (0.09, 0.11, 0.109))
    p.letters('-', 0.02, 0.01, 'Ink', (-0.09, 0.11, 0.109))
    for s, mat in ((1, 'Red'), (-1, 'Ink')):
        x = s * 0.115
        p.cylinder((x, 0.245, 0), 0.02, 0.03, 'Chrome', segs=8)
        with p.at((x, 0.26, 0), (18, 0, s * 12)):
            for side in (-1, 1):
                p.box((side * 0.014, 0.05, 0), (0.016, 0.11, 0.035), mat, bevel=0.005, rot=(0, 0, side * 6))
                p.box((side * 0.014, -0.005, 0), (0.014, 0.03, 0.03), 'Copper', bevel=0)
        p.limb([(x, 0.36, 0.02), (x + s * 0.05, 0.43, 0.03), (x + s * 0.1, 0.3, 0.09), (x + s * 0.07, 0.06, 0.15), (s * 0.1, 0.014, 0.19), (-s * 0.02, 0.014, 0.2)],
               0.011, mat, segs=5, steps=3)
    second = Part('jump_leads__2')
    second.box((0, 0.32, -0.03), (0.22, 0.14, 0.12), 'Navy', bevel=0.012)
    second.box((0, 0.39, -0.03), (0.23, 0.02, 0.13), 'DarkGrey', bevel=0.006)
    second.extrude(bolt, 0.014, 'GlowYellow', (0, 0.32, 0.034), scale=0.9)
    third = Part('jump_leads__3')
    third.extrude(bolt, 0.035, 'GlowYellow', (0, 0.5, -0.03), scale=1.6, bevel=0.006)
    third.cylinder((0, 0.41, -0.03), 0.02, 0.03, 'Chrome', segs=8)
    return [p.done(), second.done(), third.done()]


def coin_trail():
    p = Part('coin_trail')
    p.box((0, 0.095, 0), (0.38, 0.19, 0.24), 'Wood', bevel=0.012)
    for x in (-0.17, 0, 0.17):
        p.box((x, 0.095, 0), (0.035, 0.2, 0.25), 'Brass', bevel=0.006)
    p.box((0, 0.185, 0), (0.39, 0.018, 0.25), 'Brass', bevel=0.004)
    p.lathe([(0, 0.18), (0.1, 0.18), (0.075, 0.23), (0, 0.245)], 'OldGold', segs=10)
    heap(p, 16, 0.2, 0.235, 0.15, 1.3, deep=0.5)
    p.extrude(rounded(0.05, 0.06, 0.012), 0.02, 'Gold', (0, 0.15, 0.13), bevel=0.004)
    p.cylinder((0, 0.155, 0.142), 0.009, 0.006, 'Ink', axis='z', segs=6)
    lid = Part('coin_trail__lid')
    n = fine(7)
    outline = [(0.12 * math.cos(math.pi * i / n), 0.1 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    lid.extrude(outline, 0.38, 'Wood', (0, 0.19, 0), rot=(0, 90, 0), bevel=0.008)
    for x in (-0.17, 0, 0.17):
        lid.extrude([(q * 1.06, r * 1.07) for q, r in outline], 0.035, 'Brass', (x, 0.19, 0), rot=(0, 90, 0))
    two = Part('coin_trail__2')
    heap(two, 14, 0.24, 0.31, 0.12, 4.2, 0.05)
    three = Part('coin_trail__3')
    heap(three, 10, 0.3, 0.37, 0.08, 2.2, 0.055)
    for x, c in ((-0.1, 'GlowPink'), (0.05, 'GlowCyan'), (0.12, 'GlowGreen')):
        three.ball((x, 0.29, 0.07), (0.03, 0.024, 0.03), c, segs=6, rings=4, angle=10)
    stack(three, (0.24, 0, 0.09), 5)
    return [p.done(), lid.done(pivot=(0, 0.19, -0.12)), two.done(), three.done()]


def dashcam():
    """An old film camera, seen from its side: lens to the right, reels like two ears."""
    p = Part('dashcam')
    for i in range(3):
        a = math.radians(90 + i * 120)
        p.limb([(0, 0.2, 0), (0.15 * math.cos(a), 0.01, 0.15 * math.sin(a))], 0.011, 'DarkWood', segs=6)
    p.cylinder((0, 0.205, 0), 0.04, 0.03, 'Coal', segs=10)
    p.box((-0.02, 0.3, 0), (0.24, 0.16, 0.12), 'Coal', bevel=0.014)
    p.box((-0.04, 0.3, 0.062), (0.13, 0.09, 0.012), 'DarkGrey', bevel=0.005)
    p.cylinder((0.125, 0.31, 0), 0.045, 0.07, 'Chrome', axis='x', segs=14)
    p.cylinder((0.175, 0.31, 0), 0.06, 0.05, 'Coal', axis='x', segs=14)
    p.ball((0.198, 0.31, 0), (0.018, 0.048, 0.048), 'Azure', segs=12, rings=6)
    p.cylinder((-0.155, 0.33, 0), 0.02, 0.05, 'Coal', axis='x', segs=8)
    p.limb([(-0.05, 0.27, 0.07), (-0.05, 0.27, 0.11), (-0.05, 0.225, 0.115)], 0.007, 'Chrome', segs=5)
    parts = [p.done()]
    for name, x, y, r in (('a', -0.09, 0.45, 0.078), ('b', 0.055, 0.44, 0.064)):
        reel = Part(f'dashcam__reel_{name}')
        reel.cylinder((x, y, 0), r, 0.05, 'DarkGrey', axis='z', segs=16)
        for side in (-1, 1):
            reel.torus((x, y, side * 0.03), r, 0.008, 'Chrome', axis='z', segs=16, sides=4)
            for i in range(3):
                a = i * 2 * math.pi / 3
                reel.cylinder((x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), side * 0.026), r * 0.25, 0.01, 'Silver', axis='z', segs=8)
        parts.append(reel.done(pivot=(x, y, 0)))
    rec = Part('dashcam__rec')
    rec.ball((0.06, 0.345, 0.062), 0.017, 'GlowRed', segs=8, rings=6)
    parts.append(rec.done(pivot=(0.06, 0.345, 0.062)))
    return parts


def last_orders_bell():
    p = Part('last_orders_bell')
    p.box((0, 0.02, 0), (0.34, 0.04, 0.2), 'DarkWood', bevel=0.012)
    for s in (-1, 1):
        p.box((s * 0.14, 0.24, 0), (0.035, 0.42, 0.05), 'Wood', bevel=0.008)
    p.box((0, 0.455, 0), (0.36, 0.04, 0.06), 'Wood', bevel=0.01)
    p.extrude([(-0.13, 0.0), (0.13, 0.0), (0, 0.07)], 0.05, 'DarkWood', (0, 0.473, 0), bevel=0.006)
    bell = Part('last_orders_bell__bell')
    bell.lathe([(0, 0.42), (0.02, 0.42), (0.035, 0.4), (0.055, 0.37), (0.07, 0.28), (0.085, 0.22), (0.115, 0.175), (0.118, 0.165), (0.1, 0.165), (0.07, 0.22),
                (0.05, 0.35), (0, 0.38)], 'Gold', segs=18)
    bell.torus((0, 0.235, 0), 0.083, 0.006, 'OldGold', segs=18, sides=4)
    bell.ball((0, 0.16, 0), 0.026, 'Iron', segs=8, rings=6)
    bell.limb([(0, 0.16, 0), (0.0, 0.1, 0.01), (0.012, 0.055, 0.015)], [0.007, 0.01, 0.014], 'Red', segs=5)
    return [p.done(), bell.done(pivot=(0, 0.44, 0))]


def storm_umbrella():
    p = Part('storm_umbrella')
    p.lathe([(0, 0), (0.12, 0), (0.105, 0.04), (0.05, 0.065), (0, 0.065)],
            ['Coal', 'Red', 'Snow', 'Gold'], segs=16)
    p.cylinder((0, 0.45, 0), 0.014, 0.85, 'Wood', segs=7)
    closed = Part('storm_umbrella__closed')
    n = fine(8)
    for i in range(n):  # folds wound around the pole
        a = 2 * math.pi * i / n
        closed.limb([(0.012 * math.cos(a), 0.84, 0.012 * math.sin(a)), (0.045 * math.cos(a + 0.5), 0.5, 0.045 * math.sin(a + 0.5)),
                     (0.05 * math.cos(a + 0.9), 0.3, 0.05 * math.sin(a + 0.9))], [0.008, 0.03, 0.022], 'Red' if i % 2 else 'Snow', segs=5, steps=2)
    closed.torus((0, 0.42, 0), 0.068, 0.01, 'Gold', segs=10, sides=4)
    canopy = Part('storm_umbrella__canopy')
    panels, rings_ = 8, fine(4)
    r, top, drop = 0.54, 0.94, 0.22
    verts, faces, mats = [], [], []
    steps = 2
    for i in range(panels * steps + 1):
        a = 2 * math.pi * i / (panels * steps)
        rib = i % steps == 0
        for k in range(rings_ + 1):
            t = k / rings_
            rr = r * math.sin(t * 1.35) / math.sin(1.35) * (1.0 if rib else 0.965)
            verts.append((rr * math.cos(a), top - drop * t * t - (0 if rib else -0.02 * t), rr * math.sin(a)))
    for i in range(panels * steps):
        for k in range(rings_):
            a, b = i * (rings_ + 1) + k, (i + 1) * (rings_ + 1) + k
            faces.append([a, b, b + 1, a + 1])
            mats.append('Red' if (i // steps) % 2 else 'Snow')
    base = len(verts)
    verts += [(x * 0.99, y - 0.014, z * 0.99) for x, y, z in verts]
    faces += [[base + i for i in reversed(f)] for f in faces]
    canopy.add(verts, faces, mats + mats, angle=25, fix_normals=False)
    for i in range(panels):
        a = 2 * math.pi * i / panels
        canopy.limb([(0, top - 0.23, 0), (r * 0.55 * math.cos(a), top - 0.1, r * 0.55 * math.sin(a))], 0.007, 'Chrome', segs=4, ends=False)
        canopy.ball((r * math.cos(a), top - drop - 0.005, r * math.sin(a)), 0.014, 'Gold', segs=5, rings=4)
    canopy.cone((0, top + 0.03, 0), 0.016, 0.006, 0.08, 'Gold', segs=8)
    return [p.done(), closed.done(pivot=(0, 0.3, 0)), canopy.done(pivot=(0, 0.75, 0), reach=0.5, shade=0.4)]


def crash_dummy():
    body = Part('crash_dummy__body')
    with coarse(0.8), body.at((0, 0.06, 0), scale=0.58):
        y = 'Yellow'
        body.ball((0, 0.1, 0), (0.15, 0.11, 0.13), 'Coal', segs=12, rings=8)
        body.ball((0, 0.33, -0.02), (0.16, 0.19, 0.12), y, segs=12, rings=8)
        body.cylinder((0, 0.53, -0.01), 0.05, 0.06, 'Coal', segs=8)
        body.ball((0, 0.66, 0.0), (0.12, 0.145, 0.13), y, segs=14, rings=10)
        for s in (-1, 1):
            for a, b, r0, r1 in (((0.09, 0.08, 0.05), (0.13, 0.12, 0.3), 0.07, 0.06), ((0.13, 0.12, 0.3), (0.14, -0.1, 0.36), 0.055, 0.045),
                                 ((0.17, 0.42, 0), (0.26, 0.24, 0.04), 0.05, 0.045), ((0.26, 0.24, 0.04), (0.2, 0.17, 0.22), 0.042, 0.036)):
                body.limb([(s * a[0], *a[1:]), (s * b[0], *b[1:])], [r0, r1], y, segs=8)
            for c, r in (((0.13, 0.12, 0.3), 0.07), ((0.26, 0.24, 0.04), 0.055), ((0.17, 0.43, 0), 0.06)):
                body.ball((s * c[0], *c[1:]), r, 'Coal', segs=8, rings=6)
            body.ball((s * 0.14, -0.13, 0.42), (0.055, 0.045, 0.1), 'Coal', segs=8, rings=6)
            body.ball((s * 0.19, 0.17, 0.26), 0.045, y, segs=8, rings=6)
        # Quartered targets
        for c, r, lean in (((0, 0.37, 0.1), 0.068, -8), ((0.085, 0.69, 0.075), 0.05, 0)):
            turn = 0 if c[0] == 0 else 50
            with body.at(c, (lean, turn, 0)):
                for i in range(4):
                    wedge = [(0, 0)] + arc(r, i * 90, (i + 1) * 90, 4)
                    body.extrude(wedge, 0.012, 'Ink' if i % 2 else 'Snow', (0, 0, 0.012))
        for s in (-1, 1):
            body.ball((s * 0.045, 0.67, 0.122), (0.02, 0.024, 0.012), 'Ink', segs=7, rings=5)
        body.box((0, 0.6, 0.118), (0.07, 0.012, 0.012), 'Ink', bevel=0)
    p = Part('crash_dummy')
    p.box((0, 0.03, -0.02), (0.3, 0.06, 0.26), 'Wood', bevel=0.012)
    for i in range(5):
        p.box((-0.12 + i * 0.06, 0.03, 0.112), (0.03, 0.05, 0.012), 'Coal' if i % 2 else 'Taxi', bevel=0)
    return [p.done(), body.done(pivot=(0, 0.06, 0))]


def holiday_luggage():
    p = Part('holiday_luggage')

    def case(centre, size, mat, strap, turn):
        with p.at(centre, (0, turn, 0)):
            w, h, d = size
            p.box((0, h / 2, 0), size, mat, bevel=0.022, segs=2)
            for x in (-w * 0.27, w * 0.27):
                p.box((x, h / 2, 0), (0.028, h + 0.008, d + 0.008), strap, bevel=0.006)
                p.box((x, h * 0.62, d / 2 + 0.006), (0.038, 0.026, 0.01), 'Gold', bevel=0.003)
            p.torus((0, h * 0.62, d / 2 + 0.008), 0.035, 0.008, strap, axis='z', segs=8, sides=5, a0=180, a1=360)

    case((0, 0, 0), (0.4, 0.17, 0.27), 'Leather', 'DarkWood', 3)
    case((0.02, 0.172, -0.01), (0.33, 0.13, 0.23), 'Teal', 'Straw', -7)
    for x, y, c in ((-0.11, 0.08, 'Yellow'), (0.04, 0.05, 'Sky'), (0.14, 0.11, 'HotPink')):
        p.cylinder((x, y, 0.137), 0.026, 0.006, c, axis='z', segs=10)
    p.extrude(star(5, 0.028, 0.012), 0.008, 'Snow', (-0.01, 0.235, 0.112), rot=(0, -7, 0))
    top = Part('holiday_luggage__top')
    # Beach ball and a rubber ring
    for i in range(6):
        c = ('Red', 'Snow', 'Blue', 'Snow', 'Yellow', 'Snow')[i]
        n = fine(3)
        verts, faces = [], []
        for a_i in range(n + 1):
            for b_i in range(7):
                a, b = 2 * math.pi * (i + a_i / n) / 6, math.pi * b_i / 6
                verts.append((0.095 * math.sin(b) * math.cos(a), 0.095 * math.cos(b), 0.095 * math.sin(b) * math.sin(a)))
        for a_i in range(n):
            for b_i in range(6):
                q = a_i * 7 + b_i
                faces.append([q, q + 7, q + 8, q + 1][::-1])
        with top.at((0.06, 0.4, -0.02), (20, 0, 25)):
            top.add(verts, faces, c, angle=80, fix_normals=False)
    top.torus((-0.08, 0.345, 0.02), 0.085, 0.032, ['HotPink', 'Snow'], segs=14, sides=7)
    return [p.done(), top.done(pivot=(0, 0.31, 0))]


def wrong_way_license():
    p = Part('wrong_way_license')
    p.box((0, 0.025, 0), (0.24, 0.05, 0.2), 'Stone', bevel=0.015)
    p.cylinder((0, 0.16, -0.02), 0.014, 0.28, 'Silver', segs=7)
    sign = Part('wrong_way_license__sign')
    for turn in (0, 180):
        with sign.at((0, 0.36, 0), (0, turn, 0)):
            sign.cylinder((0, 0, 0.006), 0.185, 0.012, 'Snow', axis='z', segs=24)
            sign.cylinder((0, 0, 0.014), 0.17, 0.008, 'Red', axis='z', segs=24)
            sign.box((0, 0, 0.022), (0.25, 0.058, 0.01), 'Snow', bevel=0.004)
    sign.extrude([(-0.03, -0.09), (0.03, -0.09), (0.03, 0.02), (0.075, 0.02), (0, 0.1), (-0.075, 0.02), (-0.03, 0.02)], 0.016, 'GlowGreen', (0, 0.36, 0.036),
                 bevel=0.004)
    return [p.done(), sign.done(pivot=(0, 0.36, 0))]


def hamster_drive():
    p = Part('hamster_drive')
    p.box((0, 0.02, 0), (0.36, 0.04, 0.24), 'Taxi', bevel=0.012)
    for s in (-1, 1):
        p.limb([(s * 0.15, 0.03, -0.1), (0.0 + s * 0.02, 0.27, -0.11)], 0.012, 'RedMetal', segs=6)
    p.cylinder((0, 0.27, -0.085), 0.022, 0.05, 'Chrome', axis='z', segs=8)
    p.cylinder((0.15, 0.07, 0.07), 0.04, 0.05, 'Teal', segs=10)  # a bowl of seeds
    for i in range(5):
        p.ball((0.15 + 0.018 * math.cos(i * 1.3), 0.095, 0.07 + 0.018 * math.sin(i * 1.3)), (0.012, 0.007, 0.008), 'Straw', segs=5, rings=4)
    wheel = Part('hamster_drive__wheel')
    for z in (-0.055, 0.055):
        wheel.torus((0, 0.27, z), 0.2, 0.011, 'Chrome', axis='z', segs=24, sides=5)
    for i in range(16):
        a = i * math.pi / 8
        wheel.cylinder((0.2 * math.cos(a), 0.27 + 0.2 * math.sin(a), 0), 0.007, 0.11, 'Chrome', axis='z', segs=5)
    for i in range(3):
        a = i * math.pi / 3
        wheel.limb([(-0.2 * math.cos(a), 0.27 - 0.2 * math.sin(a), -0.055), (0.2 * math.cos(a), 0.27 + 0.2 * math.sin(a), -0.055)], 0.008, 'Chrome', segs=5,
                   ends=False)
    ham = Part('hamster_drive__hamster')
    with ham.at((0, 0.075, 0.0)):
        ham.fuse(lambda: (
            ham.ball((-0.01, 0.075, 0), (0.085, 0.06, 0.05), 'Fur', segs=12, rings=8),
            ham.ball((0.07, 0.105, 0), (0.05, 0.046, 0.045), 'Fur', segs=10, rings=8),
        ), 'Fur', voxel=0.008, smooth=3, tris=200)
        ham.ball((0.0, 0.055, 0), (0.07, 0.045, 0.045), 'Ivory', segs=10, rings=6)
        ham.ball((0.095, 0.09, 0), (0.03, 0.026, 0.034), 'Ivory', segs=8, rings=6)
        ham.ball((0.123, 0.1, 0), 0.009, 'HotPink', segs=6, rings=4)
        for s in (-1, 1):
            ham.ball((0.096, 0.122, s * 0.033), 0.0095, 'Ink', segs=6, rings=5)
            ham.ball((0.055, 0.148, s * 0.03), (0.01, 0.02, 0.018), 'Rose', segs=7, rings=5)
        ham.torus((0.065, 0.135, 0), 0.047, 0.006, 'Red', axis='x', segs=10, sides=4)  # sweatband
    feet = Part('hamster_drive__feet')
    with feet.at((0, 0.075, 0.0)):
        for x, z in ((-0.055, 0.03), (0.045, -0.03), (-0.045, -0.03), (0.055, 0.03)):
            feet.limb([(x, 0.05, z), (x + (0.03 if z > 0 else -0.03), 0.012, z)], [0.016, 0.011], 'Rose', segs=5)
    return [p.done(), wheel.done(pivot=(0, 0.27, 0)), ham.done(pivot=(0, 0.075, 0)), feet.done(pivot=(0, 0.125, 0))]


def garden_gnome():
    p = Part('garden_gnome')
    p.cylinder((0, 0.015, 0), 0.14, 0.03, 'Green', segs=14, bevel=0.01)
    for s in (-1, 1):
        p.ball((s * 0.05, 0.05, 0.03), (0.045, 0.032, 0.07), 'Coal', segs=8, rings=6)
        p.cylinder((s * 0.045, 0.1, 0), 0.04, 0.08, 'DarkGrey', segs=8)
    p.lathe([(0, 0.12), (0.1, 0.12), (0.112, 0.17), (0.095, 0.25), (0.05, 0.3), (0, 0.3)], 'Blue', segs=14)
    p.torus((0, 0.165, 0), 0.108, 0.012, 'Leather', segs=14, sides=5)
    p.box((0, 0.165, 0.118), (0.035, 0.03, 0.012), 'Gold', bevel=0.004)
    p.ball((0, 0.335, 0), (0.075, 0.07, 0.07), 'Flesh', segs=12, rings=8)
    # Beard
    p.fuse(lambda: (
        p.ball((0, 0.29, 0.045), (0.075, 0.05, 0.045), 'Snow', segs=10, rings=8),
        p.ball((0, 0.24, 0.07), (0.055, 0.06, 0.035), 'Snow', segs=10, rings=8),
        p.ball((0, 0.2, 0.085), (0.028, 0.045, 0.022), 'Snow', segs=8, rings=6),
    ), 'Snow', voxel=0.009, smooth=2, tris=150)
    p.ball((0, 0.33, 0.078), 0.03, 'Rose', segs=8, rings=6)
    for s in (-1, 1):
        p.ball((s * 0.033, 0.353, 0.062), 0.014, 'Ink', segs=5, rings=4)
        p.limb([(s * 0.006, 0.314, 0.08), (s * 0.045, 0.31, 0.066)], [0.012, 0.006], 'Snow', segs=5)
    p.torus((0, 0.378, 0), 0.089, 0.014, 'DarkRed', segs=14, sides=5)
    p.limb([(0, 0.38, 0), (-0.01, 0.445, 0), (-0.048, 0.495, 0), (-0.105, 0.51, 0)],
           [0.096, 0.072, 0.04, 0.008], 'Red', segs=12, steps=3)
    p.ball((-0.105, 0.51, 0), 0.024, 'Gold', segs=8, rings=5)
    p.limb([(-0.1, 0.24, 0), (-0.14, 0.18, 0.03), (-0.11, 0.14, 0.07)], [0.034, 0.03, 0.026], 'Blue', segs=7, steps=2)
    p.ball((-0.1, 0.13, 0.085), 0.026, 'Flesh', segs=7, rings=5)
    arm = Part('garden_gnome__arm')
    arm.limb([(0.09, 0.25, 0), (0.15, 0.27, 0.03), (0.17, 0.33, 0.05)], [0.034, 0.03, 0.026], 'Blue', segs=7, steps=2)
    arm.ball((0.172, 0.35, 0.053), 0.027, 'Flesh', segs=7, rings=5)
    with arm.at((0.172, 0.29, 0.06), (0, 0, -6)):
        spanner(arm, 0.24, 0.075, 0.016, 'Chrome')
    return [p.done(), arm.done(pivot=(0.09, 0.25, 0))]


def kopciuch_stove():
    p = Part('kopciuch_stove')
    for s in (-1, 1):
        for z in (-0.09, 0.09):
            p.limb([(s * 0.12, 0.05, z), (s * 0.15, 0.01, z * 1.15)], [0.014, 0.018], 'Coal', segs=5)
    p.box((0, 0.18, 0), (0.3, 0.26, 0.24), 'Rust', bevel=0.012)
    for row in range(3):  # tiled sides
        for col in range(3):
            for turn, w, out in ((90, 0.07, 0.15), (270, 0.07, 0.15)):
                with p.at((0, 0.095 + row * 0.082, 0), (0, turn, 0)):
                    p.box((-0.075 + col * 0.075, 0, out), (w, 0.074, 0.012), 'Rust' if (row + col) % 2 else 'Leather', bevel=0.004)
    p.box((0, 0.318, 0), (0.34, 0.026, 0.28), 'Coal', bevel=0.008)
    p.extrude(rounded(0.17, 0.15, 0.03), 0.02, 'Coal', (0, 0.16, 0.122), bevel=0.005)
    for i in range(4):
        p.box((-0.045 + i * 0.03, 0.16, 0.136), (0.01, 0.1, 0.01), 'Coal', bevel=0)
    p.cylinder((0.075, 0.16, 0.14), 0.01, 0.03, 'Brass', axis='z', segs=6)
    # Chimney with a bend, soot and a hat
    p.limb([(-0.07, 0.32, -0.05), (-0.07, 0.4, -0.05), (-0.02, 0.44, -0.05), (0.0, 0.48, -0.05), (0.0, 0.56, -0.05)], 0.036, 'GunMetal', segs=9, steps=2, ends=False)
    p.torus((0.0, 0.555, -0.05), 0.038, 0.008, 'Coal', segs=10, sides=4)
    for i in range(3):
        a = i * 2 * math.pi / 3
        p.cylinder((0.032 * math.cos(a), 0.58, -0.05 + 0.032 * math.sin(a)), 0.004, 0.04, 'Coal', segs=4)
    p.cone((0.0, 0.612, -0.05), 0.062, 0.006, 0.035, 'GunMetal', segs=10)
    # A bucket's worth of coal
    for i in range(6):
        p.ball((0.13 + 0.03 * math.cos(i * 2.1), 0.345 + 0.012 * (i % 2), 0.05 + 0.04 * math.sin(i * 2.1)), 0.026, 'Ink', segs=5, rings=4, angle=15)
    fire = Part('kopciuch_stove__fire')
    fire.box((0, 0.16, 0.13), (0.125, 0.1, 0.006), 'GlowOrange', bevel=0)
    for i, h in enumerate((0.05, 0.08, 0.06)):
        fire.extrude([(-0.02, 0), (0.02, 0), (0.0, h)], 0.004, 'GlowYellow', (-0.035 + i * 0.035, 0.112, 0.1345))
    return [p.done(), fire.done(pivot=(0, 0.16, 0.13))]


def rocket(p, foot, height, r, body, tip, lean=(0, 0, 0)):
    with p.at(foot, lean):
        p.cylinder((0, height * 0.5, 0), r * 0.16, height, 'Straw', segs=4)
        p.cylinder((0, height * 0.72, r * 1.05), r, height * 0.4, body, segs=9)
        p.cylinder((0, height * 0.66, r * 1.05), r * 1.04, height * 0.06, 'Snow', segs=9)
        p.cylinder((0, height * 0.8, r * 1.05), r * 1.04, height * 0.05, 'Snow', segs=9)
        p.cone((0, height * 0.99, r * 1.05), r * 1.25, r * 0.05, height * 0.15, tip, segs=9)


def fireworks_rack():
    p = Part('fireworks_rack')
    for z in (-0.09, 0.09):
        for y in (0.045, 0.125):
            p.box((0, y, z), (0.38, 0.06, 0.016), 'Wood', bevel=0.004)
    for s in (-1, 1):
        for y in (0.045, 0.125):
            p.box((s * 0.182, y, 0), (0.016, 0.06, 0.17), 'Wood', bevel=0.004)
    p.box((0, 0.014, 0), (0.37, 0.02, 0.18), 'DarkWood', bevel=0)
    p.extrude(rounded(0.2, 0.08, 0.01), 0.012, 'Taxi', (0, 0.085, 0.102), bevel=0.003)
    p.letters('BOOM', 0.045, 0.008, 'Ink', (0, 0.085, 0.111))
    rockets = Part('fireworks_rack__rockets')
    for i, (x, z, c, t, h, lean) in enumerate(((-0.13, 0.02, 'Red', 'Yellow', 0.5, 9), (-0.065, -0.05, 'Blue', 'Red', 0.55, 4), (0.0, 0.03, 'Purple', 'Orange', 0.5, 0),
                                               (0.07, -0.05, 'Green', 'HotPink', 0.56, -4), (0.135, 0.02, 'Orange', 'Blue', 0.48, -10))):
        rocket(rockets, (x, 0.02, z), h, 0.032, c, t, (-8 if i % 2 else 4, 0, lean))
    return [p.done(), rockets.done(pivot=(0, 0.03, 0))]


def symbol(p, kind, size):
    """Picture on a reel, facing +Z. The game stops the reels by these, 0 to 4 (src/powers/powers/gear.ts, BANDIT_PRIZES)."""
    if kind == 0:  # lemon
        with p.at(rot=(0, 0, 28)):
            p.ball((0, 0, 0), (0.44 * size, 0.31 * size, 0.1 * size), 'Yellow', segs=12, rings=6)
            for s in (-1, 1):
                p.ball((s * 0.42 * size, 0, 0), (0.1 * size, 0.08 * size, 0.06 * size), 'Yellow', segs=6, rings=4)
        p.ball((0.3 * size, 0.38 * size, 0), (0.17 * size, 0.07 * size, 0.04 * size), 'Green', segs=7, rings=4)
    elif kind == 1:  # cherries
        for x, y in ((-0.28, -0.22), (0.26, -0.3)):
            p.ball((x * size, y * size, 0), (0.24 * size, 0.24 * size, 0.1 * size), 'Red', segs=8, rings=6)
            p.limb([(x * size, (y + 0.2) * size, 0), (0.08 * size, 0.42 * size, 0)], 0.035 * size, 'DarkGreen', segs=4)
        p.ball((0.24 * size, 0.4 * size, 0), (0.18 * size, 0.08 * size, 0.04 * size), 'Green', segs=7, rings=4)
    elif kind == 2:  # clock
        p.cylinder((0, 0, 0), 0.42 * size, 0.12 * size, 'Blue', axis='z', segs=14)
        p.cylinder((0, 0, 0.03 * size), 0.33 * size, 0.12 * size, 'Snow', axis='z', segs=12)
        p.box((0, 0.1 * size, 0.1 * size), (0.07 * size, 0.24 * size, 0.04 * size), 'Ink', bevel=0)
        p.box((0.08 * size, 0, 0.1 * size), (0.2 * size, 0.07 * size, 0.04 * size), 'Ink', bevel=0)
    elif kind == 3:  # spanner
        with p.at((0.33 * size, -0.33 * size, 0), (0, 0, 45)):
            spanner(p, 0.95 * size, 0.4 * size, 0.1 * size, 'Iron')
    else:
        p.letters('7', 0.8 * size, 0.12 * size, 'Red', bold=0.1)


def one_armed_bandit():
    p = Part('one_armed_bandit')
    p.box((0, 0.09, 0), (0.34, 0.18, 0.24), 'Red', bevel=0.02)
    p.box((0, 0.2, 0.05), (0.34, 0.04, 0.2), 'Gold', bevel=0.012)
    for s in (-1, 1):
        p.box((s * 0.152, 0.33, -0.01), (0.036, 0.26, 0.2), 'Red', bevel=0.012)
    p.box((0, 0.33, -0.1), (0.3, 0.26, 0.03), 'DarkRed', bevel=0)
    p.box((0, 0.43, 0.0), (0.34, 0.05, 0.22), 'Red', bevel=0.012)
    p.box((0, 0.235, 0.01), (0.3, 0.05, 0.2), 'Red', bevel=0)
    p.box((0, 0.33, 0.112), (0.29, 0.012, 0.004), 'GlowYellow', bevel=0)
    # Lit top with bulbs all around
    p.extrude([(-0.17, 0), (0.17, 0), *arc(0.17, 0, 180, 9, 0, 0.0)][1:], 0.16, 'Gold', (0, 0.45, -0.01), scale=(1, 0.62, 1), bevel=0.012)
    p.letters('777', 0.06, 0.012, 'Red', (0, 0.495, 0.075))
    for i in range(7):
        a = math.radians(12 + i * 26)
        p.ball((0.148 * math.cos(a), 0.452 + 0.09 * math.sin(a), 0.075), 0.011, 'GlowWhite' if i % 2 else 'GlowPink', segs=6, rings=4)
    p.box((0, 0.09, 0.122), (0.22, 0.09, 0.02), 'Coal', bevel=0.01)
    heap(p, 6, 0.055, 0.075, 0.05, 2, 0.03)
    for obj in p.parts[-6:]:
        for v in obj.data.vertices:
            v.co.y -= 0.14
    p.cylinder((0.18, 0.24, 0), 0.028, 0.04, 'Chrome', axis='x', segs=10)
    lever = Part('one_armed_bandit__lever')
    lever.limb([(0.2, 0.24, 0), (0.215, 0.32, 0.0), (0.215, 0.43, 0.0)], 0.011, 'Chrome', segs=6)
    lever.ball((0.215, 0.45, 0.0), 0.033, 'Red', segs=10, rings=8)
    parts = [p.done(), lever.done(pivot=(0.2, 0.24, 0))]
    for k in range(3):
        reel = Part(f'one_armed_bandit__reel{k + 1}')
        x = -0.09 + k * 0.09
        reel.cylinder((x, 0.33, 0), 0.098, 0.08, 'Ivory', axis='x', segs=20)
        for i in range(5):  # 72 degrees from one to the next
            with coarse(0.75), reel.at((x, 0.33, 0), (-72 * i, 0, 0)):
                with reel.at((0, 0, 0.099)):
                    symbol(reel, i, 0.062)
        parts.append(reel.done(pivot=(x, 0.33, 0), samples=8))
    return parts


def disco_ball():
    p = Part('disco_ball')
    # A spinning mirror ball on a miniature turntable.
    p.lathe([(0, 0), (0.15, 0), (0.15, 0.03), (0.14, 0.042), (0.055, 0.05), (0.03, 0.11), (0, 0.11)],
            ['Coal', 'Coal', 'Teal', 'GunMetal', 'Gold', 'Gold'], segs=16)
    ball = Part('disco_ball__ball')
    r, c = 0.18, 0.26
    rows = 7
    for j in range(rows):
        t0, t1 = math.pi * j / rows, math.pi * (j + 1) / rows
        tm = (t0 + t1) / 2
        n = max(5, round(14 * math.sin(tm)))
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 0.93) / n
            t1b = lerp(t0, t1, 0.93)
            quad = [(r * math.sin(t) * math.cos(a), c + r * math.cos(t), r * math.sin(t) * math.sin(a)) for t, a in ((t0, a0), (t1b, a0), (t1b, a1), (t0, a1))]
            h = (i * 7 + j * 13) % 11
            mat = 'GlowWhite' if h == 0 else 'HotPink' if h == 5 else 'Teal' if h == 8 else 'Chrome' if h % 2 else 'Iron'
            quad = list(dict.fromkeys(quad))
            if len(quad) > 2:
                ball.add(quad, [list(range(len(quad)))[::-1]], mat, angle=1)
    ball.ball((0, c, 0), r * 0.985, 'GunMetal', segs=14, rings=8)
    return [p.done(), ball.done(pivot=(0, c, 0), samples=6)]


def ejector_seat():
    p = Part('ejector_seat')
    p.box((0, 0.02, 0), (0.36, 0.04, 0.34), 'Coal', bevel=0.01)
    for i in range(8):
        p.box((-0.157 + i * 0.045, 0.021, 0.172), (0.0225, 0.036, 0.008), 'Taxi', bevel=0)
    for s in (-1, 1):
        p.limb([(s * 0.09, 0.04, -0.13), (s * 0.09, 0.46, -0.2)], 0.014, 'Chrome', segs=6, ends=False)
    chair = Part('ejector_seat__seat')
    with chair.at((0, 0.06, 0.0), scale=0.62):
        seat(chair)
    return [p.done(), chair.done(pivot=(0, 0.06, 0))]


def tractor_beam():
    p = Part('tractor_beam')
    p.cylinder((0, 0.012, 0), 0.1, 0.024, 'Coal', segs=14)
    p.lathe([(0, 0.03), (0.06, 0.035), (0.1, 0.06), (0.12, 0.09), (0.112, 0.092), (0.08, 0.06), (0, 0.045)], 'Silver', segs=14)
    p.cylinder((0, 0.09, 0), 0.006, 0.1, 'Chrome', segs=5)
    p.ball((0, 0.15, 0), 0.018, 'GlowGreen', segs=8, rings=6)
    ufo = Part('tractor_beam__ufo')
    y = 0.36
    ufo.lathe([(0, y - 0.05), (0.07, y - 0.045), (0.09, y - 0.03), (0.21, y), (0.215, y + 0.01), (0.19, y + 0.022), (0.1, y + 0.05), (0.085, y + 0.055), (0, y + 0.055)],
              ['GlowGreen'] + ['Chrome'] * 3 + ['PurpleMetal'] * 2 + ['Chrome'] * 2, segs=22)
    for i in range(10):
        a = i * math.pi / 5
        ufo.ball((0.165 * math.cos(a), y + 0.03, 0.165 * math.sin(a)), 0.016, ('GlowPink', 'GlowYellow', 'GlowCyan')[i % 3] if i < 9 else 'GlowYellow', segs=6, rings=4)
    ufo.ball((0, y + 0.05, 0), (0.09, 0.095, 0.09), 'Clear', segs=14, rings=8, bottom=0)
    # The pilot
    ufo.ball((0, y + 0.092, 0), (0.036, 0.034, 0.034), 'Lime', segs=10, rings=8)
    ufo.ball((0, y + 0.06, 0), (0.024, 0.03, 0.022), 'Lime', segs=8, rings=6)
    for s in (-1, 1):
        ufo.ball((s * 0.015, y + 0.097, 0.029), (0.0105, 0.015, 0.008), 'Ink', segs=6, rings=5)
        ufo.limb([(s * 0.012, y + 0.12, 0), (s * 0.02, y + 0.135, 0)], 0.003, 'Lime', segs=4)
    return [p.done(), ufo.done(pivot=(0, y, 0))]


def newtons_cradle():
    p = Part('newtons_cradle')
    p.box((0, 0.02, 0), (0.4, 0.04, 0.24), 'DarkWood', bevel=0.012)
    for z in (-0.095, 0.095):
        p.limb([(-0.17, 0.03, z), (-0.17, 0.42, z), (-0.155, 0.44, z), (0.155, 0.44, z), (0.17, 0.42, z), (0.17, 0.03, z)], 0.011, 'Chrome', segs=6, ends=False)
    parts = [p.done()]
    for name, xs in (('left', (-0.112,)), ('middle', (-0.056, 0, 0.056)), ('right', (0.112,))):
        q = Part(f'newtons_cradle__{name}')
        for x in xs:
            q.ball((x, 0.13, 0), 0.0285, 'Chrome', segs=12, rings=8)
            for z in (-0.095, 0.095):
                q.limb([(x, 0.44, z), (x, 0.155, 0)], 0.0025, 'Silver', segs=3, ends=False)
        mid = sum(xs) / len(xs)
        parts.append(q.done(pivot=(mid, 0.44, 0)))
    return parts


def tesla_coil():
    p = Part('tesla_coil')
    p.box((0, 0.045, 0), (0.28, 0.09, 0.28), 'Coal', bevel=0.015)
    p.box((0, 0.045, 0.142), (0.16, 0.05, 0.01), 'Yellow', bevel=0.004)
    p.extrude([(0.15, 0.48), (-0.3, -0.06), (-0.04, -0.06), (-0.15, -0.48), (0.3, 0.1), (0.04, 0.1)], 0.01, 'Ink', (0, 0.045, 0.15), scale=(0.045, 0.045, 1))
    # Primary winding, then the tall copper one
    for i in range(3):
        p.torus((0, 0.1 + i * 0.018, 0), 0.105 - i * 0.01, 0.009, 'Copper', segs=16, sides=5)
    windings = [(0.042 + 0.012 * (i % 2), 0.1 + i * 0.0135) for i in range(25)]
    p.lathe([(0, 0.1), *windings, (0, 0.43)], 'Copper', segs=12, angle=80)
    p.torus((0, 0.47, 0), 0.095, 0.042, 'Chrome', segs=20, sides=8)
    p.cylinder((0, 0.47, 0), 0.06, 0.03, 'Chrome', segs=12)
    p.ball((0, 0.52, 0), 0.026, 'Chrome', segs=8, rings=6)
    glow = Part('tesla_coil__charge')
    glow.torus((0, 0.47, 0), 0.139, 0.008, 'GlowPurple', segs=20, sides=4)
    glow.ball((0, 0.555, 0), 0.018, 'GlowPurple', segs=8, rings=6)
    return [p.done(), glow.done(pivot=(0, 0.47, 0))]


def time_gates():
    p = Part('time_gates')
    p.box((0, 0.03, 0), (0.26, 0.06, 0.16), 'Coal', bevel=0.012)
    p.box((0, 0.03, 0.082), (0.2, 0.03, 0.006), 'GlowCyan', bevel=0)
    with p.at((0, 0.2, 0.05)):
        p.torus((0, 0, 0), 0.075, 0.012, 'Gold', axis='z', segs=18, sides=5)
        clock_face(p, 0.07, 0.0)
        p.cylinder((0, 0.095, 0), 0.012, 0.03, 'Gold', segs=6)
    parts = [p.done()]
    for name, s in (('l', -1), ('r', 1)):
        flag = Part(f'time_gates__flag_{name}')
        with flag.at((s * 0.06, 0.05, -0.02), (0, 0, -s * 22)):
            flag.cylinder((0, 0.25, 0), 0.009, 0.5, 'Wood', segs=6)
            flag.ball((0, 0.505, 0), 0.016, 'Gold', segs=6, rings=4)
            for i in range(4):
                for j in range(3):
                    z = 0.012 * math.sin(i * 1.4)
                    flag.box((s * (0.03 + i * 0.045), 0.465 - j * 0.045, z), (0.046, 0.045, 0.008), 'Ink' if (i + j) % 2 else 'Snow', bevel=0)
        parts.append(flag.done(pivot=(s * 0.06, 0.05, -0.02)))
    return parts


def mystery_crate():
    p = Part('mystery_crate')
    for y in (0.045, 0.125, 0.205):
        for turn in (0, 90, 180, 270):
            with p.at((0, y, 0), (0, turn, 0)):
                p.box((0, 0, 0.155), (0.32, 0.072, 0.018), 'Wood', bevel=0.004)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.box((sx * 0.155, 0.125, sz * 0.155), (0.045, 0.25, 0.045), 'DarkWood', bevel=0.006)
    for turn in (0, 90, 180, 270):
        with p.at((0, 0.125, 0), (0, turn, 0)):
            p.letters('?', 0.17, 0.016, 'GlowYellow', (0, 0, 0.17))
    p.box((0, 0.13, 0), (0.29, 0.22, 0.29), 'Ink', bevel=0)
    light = Part('mystery_crate__light')
    light.box((0, 0.243, 0), (0.27, 0.01, 0.27), 'GlowYellow', bevel=0)
    lid = Part('mystery_crate__lid')
    for i in range(4):
        lid.box((-0.128 + i * 0.085, 0.265, 0), (0.078, 0.02, 0.35), 'Wood', bevel=0.004)
    for z in (-0.12, 0.12):
        lid.box((0, 0.282, z), (0.35, 0.018, 0.045), 'DarkWood', bevel=0.004)
    return [p.done(), light.done(pivot=(0, 0.24, 0)), lid.done(pivot=(0, 0.255, -0.17))]


def brick_on_pedal():
    p = Part('brick_on_pedal')
    with p.at((0, 0.0, 0.05), (-28, 0, 0)):
        p.box((0, 0.05, -0.02), (0.17, 0.022, 0.34), 'GunMetal', bevel=0.008)
        for i in range(6):
            p.box((0, 0.064, -0.15 + i * 0.05), (0.15, 0.012, 0.022), 'Gum', bevel=0.003)
        with p.at((0, 0.135, 0.0), (0, 11, 0)):
            p.box((0, 0, 0), (0.33, 0.13, 0.19), 'Brick', bevel=0.012)
            for x in (-0.09, 0, 0.09):
                p.cylinder((x, 0.062, 0), 0.026, 0.012, 'DarkRed', segs=9)
            p.letters('GO', 0.075, 0.012, 'Ivory', (0, 0, 0.096))
            p.box((-0.12, 0, 0), (0.028, 0.142, 0.2), 'Straw', bevel=0.004)
            p.box((0.12, 0, 0), (0.028, 0.142, 0.2), 'Straw', bevel=0.004)
    p.box((0, 0.012, 0), (0.22, 0.024, 0.34), 'Coal', bevel=0.006)
    p.cylinder((0, 0.05, 0.17), 0.018, 0.2, 'Chrome', axis='x', segs=8)
    return [p.done()]


def ticking_bomb():
    p = Part('ticking_bomb')
    p.torus((0, 0.025, 0), 0.1, 0.025, 'Leather', segs=16, sides=6)
    bomb = Part('ticking_bomb__bomb')
    bomb.ball((0, 0.2, 0), 0.175, 'Ink', segs=18, rings=12)
    with bomb.at((0, 0.2, 0), (0, 0, -24)):
        bomb.cylinder((0, 0.175, 0), 0.055, 0.05, 'GunMetal', segs=12, bevel=0.006)
        bomb.limb([(0, 0.2, 0), (0.0, 0.26, 0.0), (0.05, 0.31, 0.01), (0.1, 0.32, 0.0)], 0.011, 'Straw', segs=5, steps=3)
    bomb.ball((-0.065, 0.29, 0.12), (0.035, 0.022, 0.012), 'Snow', segs=8, rings=5, rot=(-30, -30, 35))
    bomb.extrude(rounded(0.17, 0.075, 0.012), 0.03, 'DarkGrey', (0, 0.18, 0.17), bevel=0.005)
    bomb.letters('0:13', 0.045, 0.008, 'GlowRed', (0, 0.18, 0.189))
    for x, c in ((-0.06, 'Red'), (0.0, 'Yellow'), (0.06, 'Blue')):
        bomb.limb([(x, 0.215, 0.18), (x * 1.6, 0.27, 0.17), (x * 0.8 + 0.03, 0.34, 0.06)], 0.006, c, segs=4, steps=3)
    spark = Part('ticking_bomb__spark')
    a = math.radians(-24)
    x, y = 0.1 * math.cos(a) - 0.32 * math.sin(a), 0.2 + 0.1 * math.sin(a) + 0.32 * math.cos(a)
    with spark.at((x, y, 0)):
        for turn in (0, 60, 120):
            with spark.at(rot=(turn, turn * 0.7, turn)):
                spark.extrude(star(4, 0.05, 0.012), 0.006, 'GlowYellow')
        spark.ball((0, 0, 0), 0.02, 'GlowOrange', segs=6, rings=5)
    return [p.done(), bomb.done(pivot=(0, 0.02, 0)), spark.done(pivot=(x, y, 0))]


# -- powers with a key ---------------------------------------------------------------------------


def shockwave():
    p = Part('shockwave')
    p.box((0, 0.2, -0.02), (0.38, 0.38, 0.26), 'Coal', bevel=0.02)
    p.box((0, 0.2, 0.105), (0.35, 0.35, 0.02), 'DarkGrey', bevel=0.01)
    p.torus((0, 0.2, 0.118), 0.148, 0.014, 'Chrome', axis='z', segs=24, sides=5)
    p.torus((0, 0.2, 0.116), 0.128, 0.018, 'Gum', axis='z', segs=22, sides=6)
    for x in (-0.15, 0.15):
        for y in (0.05, 0.35):
            p.ball((x, y, 0.117), 0.011, 'Chrome', segs=6, rings=4)
    cone = Part('shockwave__cone')
    cone.lathe([(0.12, 0.112), (0.06, 0.075), (0.045, 0.082), (0, 0.1)], ['DarkGrey', 'DarkGrey', 'BlueMetal'], centre=(0, 0.2, 0), axis='z', segs=20)
    ring = Part('shockwave__ready')
    ring.torus((0, 0.2, 0.124), 0.165, 0.007, 'GlowCyan', axis='z', segs=26, sides=4)
    ring.box((0, 0.392, 0.05), (0.3, 0.008, 0.012), 'GlowCyan', bevel=0)
    return [p.done(), cone.done(pivot=(0, 0.2, 0.1)), ring.done(pivot=(0, 0.2, 0.124))]


def flux_capacitor():
    p = Part('flux_capacitor')
    p.box((0, 0.2, -0.03), (0.34, 0.4, 0.13), 'Silver', bevel=0.02)
    p.box((0, 0.2, 0.035), (0.29, 0.35, 0.02), 'Coal', bevel=0.012)
    p.box((0, 0.2, 0.046), (0.24, 0.3, 0.01), 'Ink', bevel=0.01)
    for a in (90, 210, 330):
        x, y = 0.115 * math.cos(math.radians(a)), 0.115 * math.sin(math.radians(a))
        p.box((x * 0.95, 0.205 - y * 0.98, 0.058), (0.05, 0.035, 0.03), 'Silver', bevel=0.006)
    for s in (-1, 1):
        p.limb([(s * 0.1, 0.37, 0.05), (s * 0.2, 0.36, 0.03), (s * 0.2, 0.2, 0.0), (s * 0.18, 0.06, 0.0)], 0.012, 'Red' if s > 0 else 'Yellow', segs=5, steps=3)
        p.cylinder((s * 0.12, 0.42, -0.02), 0.018, 0.05, 'GunMetal', segs=8)
    p.box((0, 0.4, 0.036), (0.2, 0.03, 0.012), 'Red', bevel=0.004)
    p.letters('88', 0.02, 0.004, 'Snow', (0, 0.4, 0.044))
    flow = Part('flux_capacitor__flow')
    centre = (0, 0.195, 0.062)
    for a in (270, 30, 150):
        r = math.radians(a)
        end = (0.108 * math.cos(r), 0.195 + 0.108 * math.sin(r), 0.062)
        flow.limb([centre, end], [0.017, 0.008], 'GlowWhite', segs=6)
        for k in range(3):
            t = 0.35 + k * 0.28
            flow.ball([lerp(centre[i], end[i], t) for i in range(3)], 0.0175 - k * 0.003, 'GlowAmber', segs=6, rings=4)
    flow.ball(centre, 0.026, 'GlowWhite', segs=8, rings=6)
    return [p.done(), flow.done(pivot=centre)]


def pocket_ramp():
    p = Part('pocket_ramp')
    p.box((0, 0.02, 0), (0.4, 0.04, 0.2), 'GunMetal', bevel=0.01)
    for s in (-1, 1):
        p.cylinder((s * 0.19, 0.06, 0), 0.02, 0.04, 'Chrome', axis='x', segs=8)
    folded = Part('pocket_ramp__folded')
    for z, lean in ((0.05, 12), (-0.01, -9), (-0.06, 8)):
        with folded.at((0, 0.04, z), (lean, 0, 0)):
            folded.box((0, 0.2, 0), (0.36, 0.38, 0.018), 'Coal', bevel=0.005)
            for i in range(4):
                for s in (-1, 1):
                    y = 0.04 + i * 0.095
                    verts = [(0, y + 0.05, 0.0105), (s * 0.165, y, 0.0105), (s * 0.165, y + 0.045, 0.0105), (0, y + 0.095, 0.0105)]
                    folded.add(verts, [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], 'Taxi')
            for s in (-1, 1):
                folded.box((s * 0.18, 0.2, 0), (0.016, 0.39, 0.03), 'RedMetal', bevel=0.004)
    folded.torus((0, 0.45, -0.005), 0.03, 0.009, 'Chrome', axis='z', segs=8, sides=5)
    return [p.done(), folded.done(pivot=(0, 0.04, 0))]


def horseshoe_magnet(p, radius, thick, leg, depth):
    """Points down: legs towards -Y."""
    n = fine(12)
    outer = [(radius * math.cos(math.pi * i / n), radius * math.sin(math.pi * i / n)) for i in range(n + 1)]
    inner = [((radius - thick) * math.cos(math.pi * i / n), (radius - thick) * math.sin(math.pi * i / n)) for i in range(n + 1)]
    p.extrude([(radius, -leg * 0.6)] + outer + [(-radius, -leg * 0.6), (-radius + thick, -leg * 0.6)] + inner[::-1] + [(radius - thick, -leg * 0.6)], depth, 'Red',
              bevel=depth * 0.12)
    for s in (-1, 1):
        x = s * (radius - thick / 2)
        p.box((x, -leg * 0.8, 0), (thick, leg * 0.42, depth), 'Chrome', bevel=depth * 0.1)


def yoink_magnet():
    p = Part('yoink_magnet')
    p.cylinder((0, 0.025, 0), 0.13, 0.05, 'Taxi', segs=16, bevel=0.01)
    p.cylinder((0, 0.075, 0), 0.07, 0.06, 'Coal', segs=12, bevel=0.008)
    p.limb([(0, 0.08, 0), (0, 0.2, 0.03), (0, 0.26, 0.0)], 0.028, 'Chrome', segs=8, steps=3, ends=False)
    magnet = Part('yoink_magnet__magnet')
    with magnet.at((0, 0.34, -0.02), (100, 0, 0)):  # the poles look ahead
        horseshoe_magnet(magnet, 0.16, 0.075, 0.16, 0.085)
    with magnet.at((0, 0.3, 0.0)):
        magnet.ball((0, -0.03, 0.02), 0.045, 'Chrome', segs=10, rings=8)
    return [p.done(), magnet.done(pivot=(0, 0.27, 0))]


def bowling_pin(p, foot, height):
    x, y, z = foot
    h = height
    profile = [(0, 0), (0.09, 0), (0.105, 0.05), (0.165, 0.28), (0.14, 0.45), (0.07, 0.66), (0.062, 0.74), (0.085, 0.87), (0.07, 0.96), (0.0, 1.0)]
    mats = ['Snow'] * 4 + ['Red'] + ['Snow'] * 4
    p.lathe([(r * h, y + a * h) for r, a in profile], mats, centre=(x, 0, z), segs=12, angle=60)


def bowling_ball():
    p = Part('bowling_ball')
    p.box((0, 0.03, 0), (0.4, 0.06, 0.24), 'Wood', bevel=0.014)
    p.torus((-0.07, 0.075, 0.0), 0.085, 0.022, 'Coal', segs=16, sides=6)
    bowling_pin(p, (0.14, 0.055, -0.05), 0.4)
    bowling_pin(p, (0.155, 0.055, 0.075), 0.36)
    ball = Part('bowling_ball__ball')
    c = (-0.07, 0.225, 0.0)
    ball.ball(c, 0.15, 'DarkPurple', segs=18, rings=12)
    with ball.at(c, (18, -20, 0)):
        for x, y in ((-0.026, 0.03), (0.026, 0.03), (0.0, -0.022)):
            ball.cylinder((x, y, 0.142), 0.016, 0.014, 'Ink', axis='z', segs=8)
        for turn in (60, 150, 240):
            with ball.at(rot=(turn * 0.4, turn, 20)):
                pts = [(0.1505 * math.sin(a), 0.1505 * math.cos(a) * math.sin(0.5 * math.sin(a * 3)), 0.1505 * math.cos(a) * math.cos(0.5 * math.sin(a * 3)))
                       for a in (lerp(-0.9, 0.9, i / 8) for i in range(9))]
                ball.limb(pts, [0.002 + 0.008 * math.sin(math.pi * i / 8) for i in range(9)], 'HotPink', segs=4)
    return [p.done(), ball.done(pivot=c)]


def snowflake(p, radius, thick, mat):
    for i in range(6):
        with p.at(rot=(0, 0, 60 * i)):
            p.box((0, radius / 2, 0), (thick, radius, thick), mat, bevel=0)
            for s in (-1, 1):
                p.box((s * radius * 0.13, radius * 0.72, 0), (thick * 0.8, radius * 0.38, thick), mat, bevel=0, rot=(0, 0, -s * 45))


def deep_freeze():
    p = Part('deep_freeze')
    p.box((0, 0.14, 0), (0.38, 0.27, 0.26), 'Snow', bevel=0.022, segs=2)
    p.box((0, 0.015, 0), (0.36, 0.03, 0.24), 'DarkGrey', bevel=0)
    with p.at((0, 0.14, 0.135)):
        snowflake(p, 0.085, 0.014, 'Blue')
    for x, h in ((-0.17, 0.09), (-0.12, 0.14), (-0.065, 0.07), (0.07, 0.08), (0.125, 0.13), (0.17, 0.07)):
        p.cone((x, 0.262 - h / 2, 0.137), 0.002, 0.018, h, 'Ice', segs=5)
    p.box((0, 0.268, 0), (0.33, 0.012, 0.21), 'Ink', bevel=0)
    for x, z in ((-0.1, 0.03), (0.02, -0.03), (0.11, 0.04), (-0.03, 0.05)):
        p.box((x, 0.28, z), (0.075, 0.06, 0.07), 'Ice', bevel=0.012, rot=(12, 40 * x * 10, 9))
    mist = Part('deep_freeze__glow')
    mist.box((0, 0.276, 0), (0.33, 0.008, 0.21), 'GlowCyan', bevel=0)
    lid = Part('deep_freeze__lid')
    lid.box((0, 0.3, 0), (0.39, 0.045, 0.27), 'Sky', bevel=0.018, segs=2)
    lid.box((0, 0.3, 0.14), (0.12, 0.022, 0.024), 'Chrome', bevel=0.006)
    return [p.done(), mist.done(pivot=(0, 0.27, 0)), lid.done(pivot=(0, 0.285, -0.13))]


def snooze_button():
    p = Part('snooze_button')
    p.extrude(rounded(0.36, 0.2, 0.05), 0.04, 'Purple', (0, 0.02, 0), rot=(90, 0, 0), bevel=0.012)
    p.letters('zZ', 0.05, 0.01, 'Ivory', (0.13, 0.045, 0.06), rot=(-90, 0, 0))
    clock = Part('snooze_button__clock')
    with clock.at((0, 0.225, 0)):
        clock.cylinder((0, 0, 0), 0.155, 0.11, 'Red', axis='z', segs=24, bevel=0.02)
        clock.torus((0, 0, 0.055), 0.14, 0.013, 'Chrome', axis='z', segs=24, sides=5)
        clock_face(clock, 0.132, 0.052, hands=False)
        for s in (-1, 1):
            with clock.at((s * 0.085, 0.165, 0), (0, 0, -s * 30)):
                clock.ball((0, 0, 0), (0.062, 0.05, 0.062), 'Chrome', segs=12, rings=6, bottom=0)
                clock.cylinder((0, -0.02, 0), 0.01, 0.05, 'Chrome', segs=6)
            clock.limb([(s * 0.09, -0.13, 0), (s * 0.12, -0.185, 0)], [0.014, 0.018], 'Chrome', segs=6)
        clock.cylinder((0, 0.17, 0), 0.02, 0.05, 'Chrome', segs=8)
        clock.box((0, 0.215, 0), (0.12, 0.04, 0.07), 'GlowAmber', bevel=0.012)
    hands = Part('snooze_button__hands')
    with hands.at((0, 0.225, 0.07)):
        hands.box((0, 0.045, 0), (0.013, 0.1, 0.008), 'Ink', bevel=0)
        hands.box((0.03, 0.0, 0), (0.07, 0.016, 0.008), 'Ink', bevel=0)
        hands.cylinder((0, 0, 0.003), 0.013, 0.014, 'Red', axis='z', segs=8)
    snores = []
    for i, height in enumerate((0.13, 0.17, 0.22)):
        z = Part(f'snooze_button__z{i + 1}')
        z.letters('Z', height, 0.03, 'GlowBlue', bold=0.06)
        snores.append(z.done())
    return [p.done(), clock.done(pivot=(0, 0.04, 0)), hands.done(pivot=(0, 0.225, 0.07)), *snores]


def wormhole():
    p = Part('wormhole')
    p.box((0, 0.025, 0), (0.3, 0.05, 0.18), 'Coal', bevel=0.014)
    for s in (-1, 1):
        p.limb([(s * 0.11, 0.04, 0), (s * 0.19, 0.12, 0), (s * 0.215, 0.25, 0)], [0.022, 0.018, 0.012], 'PurpleMetal', segs=7, steps=3)
        p.ball((s * 0.216, 0.262, 0), 0.02, 'GlowPurple', segs=8, rings=6)
    ring = Part('wormhole__ring')
    ring.torus((0, 0.28, 0), 0.175, 0.024, 'GunMetal', axis='z', segs=24, sides=7)
    for i in range(8):
        a = i * math.pi / 4
        with ring.at((0.175 * math.cos(a), 0.28 + 0.175 * math.sin(a), 0), (0, 0, math.degrees(a))):
            ring.box((0, 0, 0), (0.06, 0.03, 0.062), 'PurpleMetal' if i % 2 else 'Chrome', bevel=0.006)
            ring.box((0.033, 0, 0), (0.006, 0.018, 0.03), 'GlowCyan', bevel=0)
    swirl = Part('wormhole__swirl')
    swirl.cylinder((0, 0.28, 0), 0.155, 0.006, 'DarkPurple', axis='z', segs=20)
    for arm_ in range(3):
        for face in (-1, 1):
            pts = []
            for i in range(10):
                t = i / 9
                a = arm_ * 2 * math.pi / 3 + t * 3.6
                pts.append((0.15 * (1 - t * 0.93) * math.cos(a), 0.28 + 0.15 * (1 - t * 0.93) * math.sin(a), face * 0.006))
            swirl.limb(pts, [0.016 * (1 - i / 11) for i in range(10)], ('GlowPurple', 'GlowCyan', 'GlowPink')[arm_], segs=4)
    swirl.ball((0, 0.28, 0), (0.025, 0.025, 0.012), 'GlowWhite', segs=8, rings=6)
    return [p.done(), ring.done(pivot=(0, 0.28, 0)), swirl.done(pivot=(0, 0.28, 0))]


# -- racks ---------------------------------------------------------------------------------------


def magnetic_foot():
    """Rubber pad with a thin taxi-yellow edge, in the same local units as the toy."""
    p = Part('rack_foot')
    p.lathe([(0, -0.055), (0.155, -0.055), (0.18, -0.03), (0.18, -0.018), (0.163, 0), (0, 0)],
            ['Gum', 'Gum', 'Taxi', 'Coal', 'Gum'], segs=18)
    return [p.done()]


def rear_carrier():
    """One little step clipped to the bumper underneath each rear toy."""
    p = Part('rack_carrier')
    p.box((0, -0.02, 0), (0.31, 0.04, 0.29), 'GunMetal', bevel=0.016, segs=2)
    for s in (-1, 1):
        p.limb([(s * 0.09, -0.03, 0.08), (s * 0.09, -0.17, -0.21)], 0.014, 'Coal', segs=6)
    p.box((0, -0.02, 0.145), (0.135, 0.022, 0.006), 'Red', bevel=0.003)
    return [p.done()]


def roof_deck():
    """Low luggage rails. The two slats line up with DECK_SPOTS in shelf.ts."""
    p = Part('rack_deck')
    h = 0.4
    for s in (-1, 1):
        x = s * 0.53
        for z in (-0.35, 0.35):
            p.limb([(x, -0.04, z), (x, h - 0.01, z)], 0.012, 'GunMetal', segs=6)
            p.cylinder((x, h - 0.012, z), 0.023, 0.024, 'Taxi', segs=8)
        p.box((x, h - 0.017, 0), (0.033, 0.028, 0.72), 'Coal', bevel=0.007)
        p.box((0, h - 0.012, s * 0.24), (1.07, 0.024, 0.146), 'GunMetal', bevel=0.006)
    return [p.done()]


SHELF = [generous_meter, smooth_operator, tip_jar, local_knowledge, mechanics_discount, double_booking, coffee_thermos, time_bank, second_shift, ghost_cab,
         piggy_bank, jump_leads, coin_trail, dashcam, last_orders_bell, storm_umbrella, crash_dummy, holiday_luggage, wrong_way_license, hamster_drive,
         garden_gnome, kopciuch_stove, fireworks_rack, one_armed_bandit, disco_ball, ejector_seat, tractor_beam, newtons_cradle, tesla_coil, time_gates,
         mystery_crate, brick_on_pedal, ticking_bomb, shockwave, flux_capacitor, pocket_ramp, yoink_magnet, bowling_ball, deep_freeze, snooze_button, wormhole]
RACKS = [magnetic_foot, rear_carrier, roof_deck]
