"""What the powers put on the road: coins, gates, ducks, a ramp, a bowling ball and so on.

The game places each of these itself; the names start with road_. Fronts look towards -Z.
"""

import math

from powerkit import Part, arc, coarse, fine, lerp


def coin():
    p = Part('road_coin')
    p.lathe([(0, -0.045), (0.36, -0.045), (0.36, -0.075), (0.44, -0.075), (0.47, -0.045), (0.47, 0.045), (0.44, 0.075), (0.36, 0.075),
             (0.36, 0.045), (0, 0.045)], ['OldGold'] + ['Gold'] * 7 + ['OldGold'], axis='z', segs=16)
    for turn in (0, 180):
        with p.at(rot=(0, turn, 0)):
            for x, y, w, h in ((0, 0.13, 0.27, 0.06), (0, 0, 0.27, 0.06), (0, -0.13, 0.27, 0.06), (-0.105, 0.065, 0.06, 0.07),
                               (0.105, -0.065, 0.06, 0.07), (0, 0, 0.055, 0.42)):  # a square $
                p.box((x, y, 0.058), (w, h, 0.034), 'Gold', bevel=0)
    return [p.done(samples=12)]


def gate_post():
    p = Part('road_gate_post')
    p.cylinder((0, 0.06, 0), 0.42, 0.12, 'Coal', segs=16, bevel=0.03)
    for i in range(8):
        y0 = 0.12 + i * 0.52
        p.cylinder((0, y0 + 0.26, 0), 0.15, 0.52, 'Taxi' if i % 2 else 'Coal', segs=10)
    p.cylinder((0, 2.2, 0), 0.172, 0.1, 'GlowCyan', segs=12)
    p.cylinder((0, 1.15, 0), 0.172, 0.1, 'GlowCyan', segs=12)
    p.cylinder((0, 3.25, 0), 0.172, 0.1, 'GlowCyan', segs=12)
    p.ball((0, 4.42, 0), 0.24, 'GlowYellow', segs=12, rings=8)
    p.cylinder((0, 4.25, 0), 0.19, 0.08, 'Chrome', segs=12)
    return [p.done(reach=0.6, samples=16)]


def gate_banner():
    """One unit to either side; the game stretches it to the width of the street."""
    p = Part('road_gate_banner')
    p.box((0, 3.95, 0), (2, 0.78, 0.12), 'Coal', bevel=0)
    n = 26
    for row in range(2):
        for i in range(n):
            if (i + row) % 2:
                continue
            x0 = -1 + 2 * i / n
            for z in (-0.068, 0.068):
                p.box((x0 + 1 / n, 4.17 - row * 0.15, z), (2 / n, 0.15, 0.012), 'Snow', bevel=0)
    for z in (-0.075, 0.075):
        p.box((0, 3.7, z), (1.94, 0.13, 0.015), 'GlowCyan', bevel=0)
    return [p.done(samples=8)]


def clock_face(p, radius, z, ink='Ink', face='Snow', hands=True, ticks=12):
    """Dial that reads from +Z."""
    p.cylinder((0, 0, z), radius, 0.012, face, axis='z', segs=24)
    for i in range(ticks):
        a = 2 * math.pi * i / ticks
        long = i % 3 == 0
        r = radius * (0.8 if long else 0.86)
        with p.at((r * math.sin(a), r * math.cos(a), z + 0.008), (0, 0, -math.degrees(a))):
            p.box((0, 0, 0), (radius * (0.09 if long else 0.05), radius * (0.24 if long else 0.13), 0.01), ink, bevel=0)
    if hands:
        for turn, length, width in ((-52, 0.52, 0.11), (28, 0.72, 0.08)):
            with p.at((0, 0, z + 0.02), (0, 0, turn)):
                p.box((0, radius * length / 2, 0), (radius * width, radius * length, 0.012), 'Red' if width < 0.1 else ink, bevel=0)
        p.cylinder((0, 0, z + 0.026), radius * 0.1, 0.02, ink, axis='z', segs=10)


def gate_clock():
    p = Part('road_gate_clock')
    with p.at((0, 5.05, 0)):
        p.torus((0, 0, 0), 0.62, 0.1, 'Gold', axis='z', segs=28, sides=8)
        p.cylinder((0, 0, 0), 0.6, 0.2, 'Taxi', axis='z', segs=28)
        for turn in (0, 180):
            with p.at(rot=(0, turn, 0)):
                clock_face(p, 0.55, 0.104)
        p.cylinder((0, 0.76, 0), 0.09, 0.16, 'Gold', segs=10)
        p.ball((0, 0.88, 0), (0.15, 0.09, 0.15), 'Red', segs=12, rings=6)
        for s in (-1, 1):
            with p.at((s * 0.5, 0.6, 0), (0, 0, -s * 38)):
                p.cylinder((0, 0.03, 0), 0.05, 0.12, 'Gold', segs=8)
                p.ball((0, 0.13, 0), (0.17, 0.12, 0.17), 'Gold', segs=12, rings=6)
    return [p.done(pivot=(0, 0, 0), samples=16)]


def mini_raxi():
    """The taxi's child: everything a bit too round, eyes instead of headlights."""
    p = Part('road_mini_raxi')
    # Body: a rounded loaf with wheel arches hinted at by the wheels standing out
    p.fuse(lambda: (
        p.box((0, 0.27, 0), (0.66, 0.24, 1.22), 'Taxi', bevel=0.08, segs=2),
        p.box((0, 0.3, -0.34), (0.62, 0.22, 0.5), 'Taxi', bevel=0.09, segs=2),
        p.ball((0, 0.4, 0.06), (0.31, 0.3, 0.42), 'Taxi', segs=16, rings=10),
    ), 'Taxi', voxel=0.028, smooth=5, tris=520)
    # Windows
    p.ball((0, 0.45, -0.02), (0.285, 0.24, 0.41), 'Coal', segs=16, rings=10, top=0.72, bottom=0.05)
    p.box((0, 0.665, 0.07), (0.4, 0.05, 0.5), 'Taxi', bevel=0.022)
    for x in (-0.3, 0.3):
        p.box((x, 0.53, 0.08), (0.04, 0.24, 0.06), 'Taxi', bevel=0.01)
    # Chequered belt
    for s in (-1, 1):
        for i in range(12):
            for row in range(2):
                p.box((s * 0.335, 0.275 + row * 0.045, -0.3 + i * 0.05), (0.012, 0.045, 0.05), 'Ink' if (i + row) % 2 else 'Snow', bevel=0)
    # Sign
    p.box((0, 0.755, 0.05), (0.32, 0.12, 0.11), 'GlowYellow', bevel=0.02)
    p.box((0, 0.694, 0.05), (0.26, 0.03, 0.08), 'Ink', bevel=0)
    for turn in (0, 180):
        with p.at((0, 0.757, 0.05), (0, turn, 0)):
            p.letters('TAXI', 0.075, 0.01, 'Ink', (0, 0, 0.058))
    # Big eyes, looking ahead
    for s in (-1, 1):
        p.ball((s * 0.18, 0.345, -0.575), (0.095, 0.1, 0.06), 'Snow', segs=12, rings=8)
        p.ball((s * 0.17, 0.352, -0.625), (0.052, 0.058, 0.025), 'Ink', segs=10, rings=6)
        p.ball((s * 0.155, 0.375, -0.646), 0.017, 'GlowWhite', segs=6, rings=4)
        p.box((s * 0.21, 0.31, 0.615), (0.11, 0.07, 0.03), 'GlowRed', bevel=0.012)
    # Smile
    p.torus((0, 0.3, -0.6), 0.09, 0.014, 'DarkRed', axis='z', segs=10, sides=5, a0=200, a1=340)
    p.box((0, 0.185, -0.6), (0.56, 0.06, 0.07), 'Coal', bevel=0.02)
    p.box((0, 0.185, 0.6), (0.56, 0.06, 0.07), 'Coal', bevel=0.02)
    for z in (-0.38, 0.4):
        for s in (-1, 1):
            with p.at((s * 0.31, 0.15, z)):
                p.cylinder((0, 0, 0), 0.15, 0.12, 'Gum', axis='x', segs=16, bevel=0.025)
                p.cylinder((s * 0.055, 0, 0), 0.085, 0.03, 'Chrome', axis='x', segs=12)
    # Hook the string is tied to
    p.torus((0, 0.22, -0.66), 0.035, 0.01, 'Chrome', axis='y', segs=10, sides=5)
    return [p.done(reach=0.35, samples=18)]


def duck():
    p = Part('road_duck')
    p.fuse(lambda: (
        p.ball((0, 0.2, 0.02), (0.2, 0.17, 0.25), 'Yellow', segs=16, rings=10),
        p.ball((0, 0.26, 0.2), (0.09, 0.07, 0.13), 'Yellow', rot=(-35, 0, 0), segs=12, rings=8),
        p.ball((0, 0.31, -0.13), (0.09, 0.12, 0.09), 'Yellow', segs=12, rings=8),
        p.ball((0, 0.44, -0.15), (0.125, 0.12, 0.13), 'Yellow', segs=14, rings=10),
        p.ball((0.18, 0.22, 0.05), (0.05, 0.09, 0.15), 'Yellow', rot=(-12, 0, 0), segs=10, rings=8),
        p.ball((-0.18, 0.22, 0.05), (0.05, 0.09, 0.15), 'Yellow', rot=(-12, 0, 0), segs=10, rings=8),
    ), 'Yellow', voxel=0.016, smooth=5, tris=330)
    with coarse(0.7):  # eight of them swim behind the taxi
        p.ball((0, 0.425, -0.285), (0.068, 0.02, 0.07), 'Orange', segs=10, rings=6)
        p.ball((0, 0.402, -0.27), (0.052, 0.014, 0.05), 'Rust', segs=10, rings=6)
        for s in (-1, 1):
            p.ball((s * 0.062, 0.478, -0.245), 0.025, 'Ink', segs=8, rings=6)
            p.ball((s * 0.058, 0.488, -0.267), 0.009, 'GlowWhite', segs=5, rings=4)
            p.box((s * 0.09, 0.02, -0.02), (0.1, 0.03, 0.15), 'Orange', bevel=0.012)
        # A little chauffeur's cap
        p.cylinder((0, 0.555, -0.14), 0.095, 0.05, 'Navy', segs=12, bevel=0.012)
        p.ball((0, 0.575, -0.14), (0.108, 0.035, 0.108), 'Navy', segs=12, rings=6)
        p.box((0, 0.535, -0.235), (0.13, 0.014, 0.08), 'Ink', bevel=0.005)
        p.ball((0, 0.562, -0.236), 0.016, 'Gold', segs=6, rings=4)
    return [p.done(samples=18)]


def bowling_ball():
    p = Part('road_bowling_ball')
    r = 1.15
    p.ball((0, 0, 0), r, 'DarkPurple', segs=28, rings=18)
    # Marbled swirls that lie on the ball
    for turn, tilt in ((0, 20), (75, -35), (150, 50), (215, -10), (290, 35)):
        with p.at(rot=(tilt, turn, tilt * 0.7)):
            pts = [(r * math.sin(a) * 0.999, r * 0.999 * math.cos(a) * math.sin(b), r * 0.999 * math.cos(a) * math.cos(b))
                   for a, b in ((lerp(-1.1, 1.1, i / 10), 0.35 * math.sin(i * 0.9)) for i in range(11))]
            widths = [0.02 + 0.05 * math.sin(math.pi * i / 10) for i in range(11)]
            p.limb(pts, widths, 'HotPink' if turn % 2 else 'Purple', segs=6)
    for x, y in ((-0.16, 0.2), (0.16, 0.2), (0.0, -0.14)):
        z = math.sqrt(r * r - x * x - y * y)
        p.cylinder((x, y, z - 0.03), 0.1, 0.075, 'Ink', axis='z', segs=12)
    with p.at(rot=(0, 180, 0)):
        p.letters('16', 0.42, 0.06, 'Gold', (0, 0.05, r - 0.01))
        p.torus((0, 0.05, r - 0.03), 0.4, 0.025, 'Gold', axis='z', segs=22, sides=5)
    return [p.done(samples=10, reach=0.2)]


def ramp():
    """Foot at the origin, rises 1.5 m over 6.5 m towards -Z, 3.8 m wide."""
    p = Part('road_ramp')
    length, rise, half = 6.5, 1.5, 1.9
    n = 13

    def deck(z):
        return rise * -z / length

    # Boards in hazard stripes: chevrons that point up the ramp
    for i in range(n):
        z0, z1 = -length * i / n, -length * (i + 1) / n
        for s in (-1, 1):
            y0, y1 = deck(z0), deck(z1)
            bend = 0.32
            verts = [(0, deck(z0 - bend) + 0.02, z0 - bend), (s * half, y0 + 0.02, z0), (s * half, y1 + 0.02, z1),
                     (0, deck(max(-length, z1 - bend)) + 0.02, max(-length, z1 - bend))]
            p.add(verts, [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], 'Taxi' if i % 2 else 'Coal')
    p.add([(-half, 0.02, 0), (half, 0.02, 0), (0, deck(-0.32) + 0.02, -0.32)], [[0, 1, 2]], 'Coal')
    # Frame below
    for s in (-1, 1):
        with p.at((s * (half + 0.03), 0, 0)):
            verts = [(0.05, 0.0, 0.05), (0.05, 0.05, 0.05), (0.05, rise + 0.06, -length), (0.05, rise - 0.2, -length),
                     (-0.05, 0.0, 0.05), (-0.05, 0.05, 0.05), (-0.05, rise + 0.06, -length), (-0.05, rise - 0.2, -length)]
            p.add(verts, [[0, 1, 2, 3], [7, 6, 5, 4], [1, 5, 6, 2], [0, 3, 7, 4], [3, 2, 6, 7], [0, 4, 5, 1]], 'RedMetal', fix_normals=True)
        for z in (-length + 0.12, -length * 0.62):
            p.limb([(s * (half - 0.25), 0.03, z), (s * (half - 0.25), deck(z) - 0.02, z)], 0.055, 'Iron', segs=8, ends=False)
        p.limb([(s * (half - 0.25), 0.05, -length + 0.12), (s * (half - 0.25), deck(-length * 0.62) - 0.1, -length * 0.62)], 0.035, 'Iron', segs=6,
               ends=False)
        # Arrow lamps along the edges
        for i in range(6):
            z = -0.7 - i * 1.02
            p.ball((s * (half - 0.1), deck(z) + 0.05, z), (0.075, 0.05, 0.075), 'GlowAmber', segs=8, rings=4)
    p.box((0, rise - 0.06, -length + 0.06), (2 * half, 0.12, 0.1), 'RedMetal', bevel=0.02)
    # Folding hinge in the middle
    p.cylinder((0, deck(-length / 2) - 0.07, -length / 2), 0.07, 2 * half - 0.1, 'Chrome', axis='x', segs=8)
    # The back is a lattice, so the open side reads as a ramp and not as a wall
    for i in range(4):
        x = -half + 0.25 + i * (2 * half - 0.5) / 4
        w = (2 * half - 0.5) / 4
        p.limb([(x, 0.05, -length + 0.12), (x + w, rise - 0.12, -length + 0.12)], 0.03, 'Iron', segs=5, ends=False)
        p.limb([(x + w, 0.05, -length + 0.12), (x, rise - 0.12, -length + 0.12)], 0.03, 'Iron', segs=5, ends=False)
    return [p.done(reach=0.8, samples=14)]


def sitting_person(p, coat, trousers, hair, arms_up):
    """A small passenger in cartoon proportions, seat at the origin, facing +Z."""
    p.fuse(lambda: (
        p.ball((0, 0.13, 0), (0.17, 0.13, 0.15), coat, segs=12, rings=8),
        p.ball((0, 0.33, -0.02), (0.175, 0.2, 0.125), coat, segs=12, rings=8),
        p.ball((0, 0.5, -0.01), (0.08, 0.07, 0.07), coat, segs=10, rings=6),
    ), coat, voxel=0.02, smooth=4, tris=220)
    for s in (-1, 1):
        p.limb([(s * 0.09, 0.09, 0.02), (s * 0.12, 0.11, 0.3), (s * 0.12, -0.16, 0.36)], [0.085, 0.075, 0.06], trousers, segs=8, steps=3)
        p.ball((s * 0.12, -0.2, 0.41), (0.055, 0.045, 0.1), 'Coal', segs=8, rings=6)
        if arms_up:
            p.limb([(s * 0.17, 0.45, 0), (s * 0.32, 0.6, 0.03), (s * 0.3, 0.83, 0.03)], [0.06, 0.052, 0.045], coat, segs=7, steps=3)
            p.ball((s * 0.3, 0.89, 0.03), 0.055, 'Flesh', segs=8, rings=6)
        else:
            p.limb([(s * 0.17, 0.43, 0), (s * 0.24, 0.24, 0.06), (s * 0.13, 0.2, 0.22)], [0.06, 0.052, 0.045], coat, segs=7, steps=3)
            p.ball((s * 0.12, 0.2, 0.26), 0.05, 'Flesh', segs=8, rings=6)
    head = (0, 0.69, 0.01)
    p.ball(head, (0.125, 0.145, 0.13), 'Flesh', segs=14, rings=10)
    p.ball((0, head[1] + 0.035, -0.02), (0.138, 0.135, 0.14), hair, segs=14, rings=8, top=1, bottom=0.05, rot=(-22, 0, 0))
    for s in (-1, 1):
        p.ball((s * 0.048, head[1] + 0.01, 0.128), (0.024, 0.032, 0.014), 'Snow', segs=8, rings=5)
        p.ball((s * 0.048, head[1] + 0.012, 0.139), (0.012, 0.016, 0.008), 'Ink', segs=6, rings=4)
    p.ball((0, head[1] - 0.025, 0.138), (0.017, 0.02, 0.018), 'Flesh', segs=6, rings=4)


def ejected_passenger():
    p = Part('road_ejected_passenger')
    seat(p)
    with p.at((0, 0.13, 0.03)):
        sitting_person(p, 'Teal', 'Navy', 'Coffee', True)
        p.ball((0, 0.66, 0.155), (0.05, 0.045, 0.02), 'DarkRed', segs=8, rings=6)  # a scream
    return [p.done(pivot=(0, 0.3, 0), samples=14)]


def seat(p):
    """Racing seat with a rocket on either side; it faces +Z."""
    p.box((0, 0.07, 0.05), (0.42, 0.12, 0.42), 'Coal', bevel=0.04, segs=2)
    with p.at((0, 0.38, -0.17), (-10, 0, 0)):
        p.extrude([(-0.2, -0.32), (0.2, -0.32), (0.23, 0.05), (0.17, 0.3), (0.1, 0.42), (-0.1, 0.42), (-0.17, 0.3), (-0.23, 0.05)], 0.11, 'Red',
                  bevel=0.03)
        p.box((0, -0.02, 0.045), (0.22, 0.46, 0.05), 'Coal', bevel=0.02)
    for s in (-1, 1):
        p.box((s * 0.22, 0.13, 0.04), (0.07, 0.13, 0.4), 'Red', bevel=0.03)
        for i in range(4):  # the handles you should not pull
            p.torus((s * 0.12, 0.17, 0.25), 0.055, 0.014, 'Taxi' if i % 2 else 'Ink', axis='z', segs=3, sides=5, a0=i * 90, a1=(i + 1) * 90)
        p.cylinder((s * 0.27, 0.27, -0.18), 0.055, 0.5, 'Chrome', segs=10)
        p.ball((s * 0.27, 0.52, -0.18), (0.055, 0.09, 0.055), 'Red', segs=10, rings=6, bottom=0)
        p.cone((s * 0.27, -0.01, -0.18), 0.075, 0.04, 0.09, 'GunMetal', segs=10)


def parachute():
    p = Part('road_parachute')
    n, rings_ = fine(12), fine(4)
    r, y0, h = 1.45, 1.75, 0.78
    verts, faces, mats = [], [], []
    for i in range(n * 2 + 1):
        a = math.pi * i / n
        belly = 1.0 if i % 2 == 0 else 1.045  # each panel bulges
        for k in range(rings_ + 1):
            t = math.pi / 2 * k / rings_
            verts.append((r * math.cos(t) * math.cos(a) * belly, y0 + h * math.sin(t) * (1.0 if i % 2 else 0.97), r * math.cos(t) * math.sin(a) * belly))
    for i in range(n * 2):
        for k in range(rings_):
            a, b = i * (rings_ + 1) + k, (i + 1) * (rings_ + 1) + k
            faces.append([a, b, b + 1, a + 1][::-1])
            mats.append(('Taxi', 'Snow', 'Red')[(i // 2) % 3])
    base = len(verts)
    verts += [(x * 0.985, y - 0.02, z * 0.985) for x, y, z in verts]
    faces += [[base + i for i in reversed(f)] for f in faces]
    p.add(verts, faces, mats + mats, angle=25)
    for i in range(6):
        a = math.pi * i / 3 + 0.2
        p.limb([(r * math.cos(a) * 0.99, y0 + 0.01, r * math.sin(a) * 0.99), (0.16 * math.cos(a), 0.62, 0.16 * math.sin(a) - 0.1)], 0.012, 'Paper',
               segs=3, ends=False)
    return [p.done(samples=8, reach=0.6, shade=0.4)]


def beamed_passenger():
    p = Part('road_beamed_passenger')
    with p.at((0, -0.2, 0)):
        sitting_person(p, 'HotPink', 'Navy', 'Straw', True)
    # The suitcase floats along
    with p.at((0.5, 0.05, 0.1), (10, 20, 25)):
        p.box((0, 0, 0), (0.3, 0.22, 0.1), 'Leather', bevel=0.02)
        p.torus((0, 0.12, 0), 0.045, 0.012, 'Coal', axis='z', segs=8, sides=5, a0=0, a1=180)
    return [p.done(samples=12)]


def ice_block():
    """One metre each way with its foot at the origin; the game stretches it over a car."""
    p = Part('road_ice_block')
    # An uneven crystal: a box with its corners broken off at different depths
    cut = {(-1, -1, -1): 0.1, (1, -1, -1): 0.14, (-1, -1, 1): 0.12, (1, -1, 1): 0.09,
           (-1, 1, -1): 0.24, (1, 1, -1): 0.16, (-1, 1, 1): 0.18, (1, 1, 1): 0.27}
    import bmesh
    import bpy
    from mathutils import Vector
    pts = []
    for (sx, sy, sz), c in cut.items():
        for axis in range(3):
            v = [sx * 0.5, sy * 0.5, sz * 0.5]
            v[axis] -= (sx, sy, sz)[axis] * c * (1.3 if axis == 2 else 1)
            pts.append(v)
    bm = bmesh.new()
    for v in pts:
        bm.verts.new(Vector(v))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts, edges=bm.edges)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    verts = [tuple(v.co) for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    p.add([(x, y + 0.5, z) for x, y, z in verts], faces, 'Ice', angle=5, fix_normals=True)
    # Icicles that hang over the edge
    for x, z, h in ((-0.42, 0.51, 0.3), (-0.15, 0.52, 0.42), (0.2, 0.52, 0.26), (0.4, -0.51, 0.36), (-0.1, -0.52, 0.3), (0.51, 0.1, 0.34), (-0.51, -0.15, 0.4)):
        p.cone((x, 0.86 - h / 2, z), 0.008, 0.055, h, 'Snow', segs=5)
    return [p.done(samples=8, shade=0.3)]


ROAD = [coin, gate_post, gate_banner, gate_clock, mini_raxi, duck, bowling_ball, ramp, ejected_passenger, parachute, beamed_passenger, ice_block]
