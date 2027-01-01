"""Parts of the powers for a taxi that the police are after.

STANDING ones follow the rules of powers_shelf.py: on the origin, facing +Z, within 0.42 m each way.
FITTED ones follow the rules of powers_body.py: in the coordinates of the car, -Z to the front.

The box of doughnuts also ends up on the road (src/powers/world/Doughnuts.ts), where its lid falls shut.
"""

import math

from carkit import rotate
from powerkit import Part, coarse, rounded, star
from powers_combos import banknote
from powers_shelf import cup, stack


def police_scanner():
    """Listens in on the patrols. The second one adds a small radar."""
    p = Part('police_scanner')
    tilt = ((0, 0.125, 0), (-7, 0, 0))
    with p.at(*tilt):
        p.box((0, 0, 0), (0.42, 0.2, 0.17), 'Grey', bevel=0.018, segs=2)
        p.box((0, 0, 0.083), (0.39, 0.17, 0.014), 'Coal', bevel=0.008)
        p.box((0.065, 0.035, 0.091), (0.216, 0.08, 0.008), 'Chrome', bevel=0.004)
        p.box((0.065, 0.035, 0.094), (0.198, 0.064, 0.008), 'GlowGreen', bevel=0)
        p.letters('997', 0.046, 0.004, 'DarkGreen', (0.03, 0.035, 0.1), spacing=1.1)
        # How strong the signal is
        for i in range(4):
            high = 0.012 + i * 0.009
            p.box((0.115 + i * 0.013, 0.014 + high / 2, 0.099), (0.008, high, 0.004), 'DarkGreen', bevel=0)
        # Loudspeaker
        p.cylinder((-0.122, 0.0, 0.088), 0.062, 0.014, 'Chrome', axis='z', segs=20, bevel=0.004)
        p.cylinder((-0.122, 0.0, 0.092), 0.053, 0.012, 'Ink', axis='z', segs=20)
        for y in (-0.03, -0.01, 0.01, 0.03):
            p.box((-0.122, y, 0.099), (2 * math.sqrt(0.053 ** 2 - y * y), 0.006, 0.005), 'Grey', bevel=0)
        for x, c in ((-0.01, 'Blue'), (0.03, 'Snow'), (0.07, 'Red')):
            p.box((x, -0.045, 0.093), (0.03, 0.022, 0.012), c, bevel=0.004)
        p.cylinder((0.14, -0.042, 0.1), 0.028, 0.028, 'Chrome', axis='z', segs=14, bevel=0.005)
        p.box((0.14, -0.026, 0.115), (0.005, 0.02, 0.003), 'Red', bevel=0)
        # A blue light of its own, and the foot of the aerial
        p.cylinder((-0.1, 0.106, 0), 0.042, 0.016, 'Chrome', segs=16, bevel=0.004)
        p.ball((-0.1, 0.112, 0), (0.035, 0.05, 0.035), 'Azure', segs=14, rings=8, bottom=0)
        p.cylinder((0.155, 0.106, -0.03), 0.018, 0.02, 'Coal', segs=10)
    for s in (-1, 1):
        for z in (-0.05, 0.06):
            p.cylinder((s * 0.16, 0.012, z), 0.02, 0.026, 'Gum', segs=8)

    def turned(x, y, z):
        q = rotate((x, y, z), tilt[1])
        return (q[0], q[1] + tilt[0][1], q[2])

    led = Part('police_scanner__led')
    with led.at(*tilt):
        led.ball((-0.1, 0.114, 0), (0.024, 0.036, 0.024), 'GlowBlue', segs=10, rings=6, bottom=0)
    whip = Part('police_scanner__whip')
    foot = turned(0.155, 0.115, -0.03)
    with whip.at(foot):
        for i, r in enumerate((0.0085, 0.0062, 0.0042)):
            whip.cylinder((0, 0.055 + i * 0.11, 0), r, 0.115, 'Chrome', segs=7)
        whip.ball((0, 0.335, 0), 0.014, 'Red', segs=8, rings=6)

    mast, top = Part('police_scanner__2'), (0.03, 0.34, -0.03)
    mast.limb([turned(0.03, 0.098, -0.02), top], 0.011, 'GunMetal', segs=7)
    mast.cylinder((top[0], top[1] + 0.006, top[2]), 0.02, 0.022, 'Yellow', segs=10)
    dish = Part('police_scanner__2__dish')
    with dish.at((top[0], top[1] + 0.065, top[2])):
        with dish.at(rot=(-14, 0, 0), scale=(1.45, 1, 1)):
            dish.lathe([(0, -0.012), (0.045, 0.0), (0.072, 0.024), (0.068, 0.027), (0.042, 0.007), (0, -0.003)], 'Snow', axis='z', segs=18)
        dish.limb([(0, 0, 0), (0, 0.012, 0.05)], 0.004, 'GunMetal', segs=5)
        dish.ball((0, 0.013, 0.055), 0.011, 'Red', segs=8, rings=5)
        dish.limb([(0, -0.055, 0), (0, 0, -0.012)], 0.009, 'GunMetal', segs=6)
    return [p.done(), led.done(pivot=turned(-0.1, 0.114, 0)), whip.done(pivot=foot), mast.done(),
            dish.done(pivot=(top[0], top[1] + 0.02, top[2]))]


def uncle_in_uniform():
    """The head bobs on its spring. His stop paddle comes with the second card."""
    p = Part('uncle_in_uniform')
    p.lathe([(0, 0), (0.165, 0), (0.165, 0.022), (0.15, 0.034), (0, 0.034)], 'DarkWood', segs=22)
    p.box((0, 0.018, 0.158), (0.13, 0.024, 0.014), 'Gold', bevel=0.003)
    # Shoulders, shirt and tie
    p.fuse(lambda: (
        p.ball((0, 0.06, 0), (0.15, 0.15, 0.105), 'Navy', segs=14, rings=8, bottom=-0.15),
        p.ball((-0.125, 0.105, 0), (0.055, 0.065, 0.06), 'Navy', segs=10, rings=7),
        p.ball((0.125, 0.105, 0), (0.055, 0.065, 0.06), 'Navy', segs=10, rings=7),
    ), 'Navy', voxel=0.011, smooth=3, tris=260)
    for s in (-1, 1):
        p.extrude([(0, 0), (0.052, 0.012), (0.03, 0.062), (0.0, 0.03)] if s > 0 else [(0, 0), (0, 0.03), (-0.03, 0.062), (-0.052, 0.012)],
                  0.014, 'Sky', (0, 0.152, 0.083), rot=(-32, 0, 0), bevel=0.003)
        with p.at((s * 0.118, 0.168, 0), (0, 0, -s * 24)):
            p.box((0, 0, 0), (0.07, 0.012, 0.05), 'Ink', bevel=0.003)
            for k in range(2):
                p.extrude(star(4, 0.012, 0.005), 0.006, 'Silver', (s * (-0.016 + k * 0.03), 0.008, 0), rot=(-90, 0, 0))
    p.extrude([(-0.014, 0), (0.014, 0), (0.022, -0.075), (0, -0.1), (-0.022, -0.075)], 0.012, 'Ink', (0, 0.155, 0.098), rot=(-12, 0, 0), bevel=0.003)
    p.extrude(star(5, 0.026, 0.012), 0.012, 'Gold', (0.07, 0.115, 0.088), rot=(-14, 24, 0), bevel=0.002)
    p.box((-0.07, 0.115, 0.09), (0.052, 0.018, 0.008), 'Silver', bevel=0.002, rot=(-14, -24, 0))
    p.spring((0, 0.19, 0), (0, 0.235, 0), 0.026, 0.006, 2, 'Chrome', per_turn=8, segs=4)

    head = Part('uncle_in_uniform__head')
    head.ball((0, 0.315, 0.005), (0.103, 0.1, 0.095), 'Flesh', segs=16, rings=10)
    for s in (-1, 1):
        head.ball((s * 0.102, 0.31, -0.005), (0.018, 0.028, 0.02), 'Flesh', segs=7, rings=5)
        head.ball((s * 0.056, 0.297, 0.076), (0.024, 0.02, 0.014), 'Pink', segs=8, rings=5)
        head.ball((s * 0.036, 0.336, 0.088), (0.0135, 0.017, 0.01), 'Snow', segs=8, rings=5)
        head.ball((s * 0.034, 0.335, 0.0965), (0.0065, 0.009, 0.004), 'Ink', segs=6, rings=4)
        # Eyebrows and the moustache that he is proud of
        head.limb([(s * 0.016, 0.36, 0.096), (s * 0.042, 0.368, 0.09), (s * 0.064, 0.357, 0.076)], [0.008, 0.01, 0.005], 'Silver', segs=6, steps=2)
        head.limb([(s * 0.004, 0.285, 0.108), (s * 0.04, 0.282, 0.108), (s * 0.08, 0.262, 0.085), (s * 0.108, 0.275, 0.062)],
                  [0.02, 0.026, 0.018, 0.007], 'Silver', segs=7, steps=2)
    head.ball((0, 0.31, 0.108), (0.026, 0.024, 0.024), 'Rose', segs=9, rings=6)
    # The white cap of the traffic police
    head.cylinder((0, 0.392, 0), 0.098, 0.04, 'Navy', segs=20)
    for i in range(11):
        a = math.radians(-75 + i * 15)
        for row in range(2):
            if (i + row) % 2:
                continue
            head.box((0.0985 * math.sin(a), 0.387 + row * 0.011, 0.0985 * math.cos(a)), (0.024, 0.011, 0.004), 'Snow', bevel=0, rot=(0, -75 + i * 15, 0))
    with head.at((0, 0.41, 0), (-9, 0, 0)):
        head.lathe([(0.097, 0), (0.15, 0.03), (0.152, 0.042), (0.13, 0.053), (0.05, 0.062), (0, 0.062)], 'Snow', segs=20)
        head.torus((0, 0.036, 0), 0.151, 0.006, 'Navy', segs=20, sides=3)
    head.ball((0, 0.374, 0.07), (0.088, 0.014, 0.074), 'Ink', segs=14, rings=5, rot=(20, 0, 0))
    with head.at((0, 0.44, 0.152), (-6, 0, 0)):
        head.extrude(star(8, 0.034, 0.022), 0.014, 'Chrome', bevel=0.003)
        head.ball((0, 0, 0.008), (0.013, 0.013, 0.007), 'Gold', segs=8, rings=5)

    paddle = Part('uncle_in_uniform__2__paddle')
    grip = (0.215, 0.1, 0.055)
    paddle.limb([(0.14, 0.12, 0.01), (0.19, 0.085, 0.03), (0.212, 0.1, 0.05)], [0.036, 0.032, 0.026], 'Navy', segs=8, steps=2)
    paddle.ball(grip, 0.026, 'Flesh', segs=9, rings=7)
    with paddle.at(grip, (0, 0, -7)):
        paddle.cylinder((0, 0.075, 0), 0.011, 0.24, 'Snow', segs=8)
        paddle.cylinder((0, 0.19, 0), 0.014, 0.02, 'Red', segs=8)
        paddle.cylinder((0, 0.27, 0), 0.085, 0.018, 'Red', axis='z', segs=22, bevel=0.005)
        for s in (-1, 1):
            paddle.cylinder((0, 0.27, s * 0.0085), 0.064, 0.006, 'Snow', axis='z', segs=20)
            paddle.cylinder((0, 0.27, s * 0.0125), 0.024, 0.006, 'GlowRed', axis='z', segs=10)
    return [p.done(), head.done(pivot=(0, 0.215, 0)), paddle.done(pivot=(0.14, 0.12, 0.01))]


def fake_plates():
    """Three number plates on a roller, mounted over the one that belongs there."""
    y, z = 0.85, 2.548
    frame = Part('fake_plates')
    for s in (-1, 1):
        frame.extrude(rounded(0.105, 0.16, 0.03, steps=2), 0.02, 'Coal', (s * 0.237, y, z - 0.03), rot=(0, 90, 0), bevel=0.004)
        frame.cylinder((s * 0.25, y, z), 0.021, 0.014, 'Chrome', axis='x', segs=12, bevel=0.003)
    for s in (-1, 1):
        frame.box((0, y + s * 0.074, z - 0.056), (0.48, 0.014, 0.05), 'Coal', bevel=0.004)
        # Two lamps, so that everybody can read it
        frame.ball((s * 0.13, y + 0.084, z - 0.03), (0.026, 0.012, 0.014), 'Chrome', segs=10, rings=5)
        frame.ball((s * 0.13, y + 0.078, z - 0.026), (0.02, 0.009, 0.01), 'GlowWhite', segs=8, rings=5)
    plate = Part('fake_plates__plate')
    high = 0.108
    reach = high / (2 * math.sqrt(3))
    for i, text in enumerate(('NOT ME', 'WHO ME', 'HA HA')):
        with plate.at((0, y, z), (-120 * i, 0, 0)):
            plate.box((0, 0, reach), (0.43, high + 0.004, 0.006), 'Snow', bevel=0.002)
            plate.extrude(rounded(0.42, high - 0.008, 0.012, steps=2), 0.002, 'Ink', (0, 0, reach + 0.0032))
            plate.extrude(rounded(0.414, high - 0.014, 0.01, steps=2), 0.002, 'Snow', (0, 0, reach + 0.0044))
            plate.box((-0.188, 0, reach + 0.005), (0.038, high - 0.014, 0.003), 'Blue', bevel=0)
            for k in range(8):
                a = math.pi * k / 4
                plate.box((-0.188 + 0.01 * math.cos(a), 0.016 + 0.01 * math.sin(a), reach + 0.007), (0.004, 0.004, 0.002), 'Yellow', bevel=0)
            plate.letters(text, 0.058, 0.004, 'Ink', (0.02, 0, reach + 0.007), bold=0.025, spacing=1.12)
    plate.cylinder((0, y, z), 0.016, 0.47, 'GunMetal', axis='x', segs=8)
    return [frame.done(), plate.done(pivot=(0, y, z))]


def smoke_screen():
    """Three smoke cans in a crate. Their tops fly off when the button is pressed."""
    p = Part('smoke_screen')
    p.box((0, 0.014, 0), (0.44, 0.028, 0.18), 'DarkWood', bevel=0.005)
    for s in (-1, 1):
        p.box((s * 0.212, 0.06, 0), (0.02, 0.1, 0.18), 'Wood', bevel=0.004)
        for y in (0.045, 0.09):
            p.box((0, y, s * 0.085), (0.44, 0.036, 0.014), 'Wood', bevel=0.003)
    tops = Part('smoke_screen__tops')
    smoke = Part('smoke_screen__smoke')
    for i, x in enumerate((-0.137, 0, 0.137)):
        with coarse(0.75), p.at((x, 0.028, 0)):
            p.lathe([(0, 0), (0.054, 0), (0.06, 0.008), (0.06, 0.16), (0.0615, 0.163), (0.0615, 0.196), (0.06, 0.199), (0.06, 0.24), (0.05, 0.256), (0, 0.26)],
                    ['DarkGreen'] * 4 + ['Yellow'] + ['DarkGreen'] * 4, segs=18)
            p.torus((0, 0.008, 0), 0.058, 0.006, 'GunMetal', segs=18, sides=4)
            p.torus((0, 0.243, 0), 0.056, 0.006, 'GunMetal', segs=18, sides=4)
            for k in range(5):
                a = math.radians(k * 72 + 30)
                p.cylinder((0.036 * math.cos(a), 0.254, 0.036 * math.sin(a)), 0.007, 0.012, 'Ink', segs=6)
        with coarse(0.75), tops.at((x, 0.285, 0), (0, (-16, 8, 20)[i], 0)):
            tops.cylinder((0, 0.012, 0), 0.024, 0.032, 'Silver', segs=12, bevel=0.004)
            tops.limb([(0, 0.026, 0), (0, 0.032, 0.03), (0, 0.006, 0.066), (0, -0.07, 0.07)], [0.009, 0.01, 0.009, 0.008], 'Silver', segs=6, steps=2)
            tops.torus((0.034, 0.018, 0.0), 0.02, 0.0038, 'Chrome', axis='z', segs=14, sides=4)
    puffs = [((i - 1) * 0.137 + dx, y + 0.014 * (i % 2), z, r) for i in range(3)
             for dx, y, z, r in ((0, 0.335, 0, 0.022), (0.006, 0.37, 0.0, 0.04), (0.034, 0.42, 0.02, 0.052), (-0.03, 0.45, -0.01, 0.056), (0.02, 0.5, 0.0, 0.06))]
    smoke.fuse(lambda: [smoke.ball((x, y, z), r, 'Snow', segs=12, rings=8) for x, y, z, r in puffs], 'Snow', voxel=0.011, smooth=2, tris=440)
    with p.at((0, 0.07, 0.096)):
        p.extrude(rounded(0.25, 0.066, 0.01, steps=2), 0.008, 'Yellow', bevel=0.002)
        p.letters('SMOKE', 0.04, 0.005, 'Ink', (0, 0, 0.006), bold=0.05, spacing=1.08)
    return [p.done(), tops.done(pivot=(0, 0.285, 0)), smoke.done(pivot=(0, 0.3, 0))]


def drop(size, steps=7):
    """Outline of a drop with its tip up."""
    out = []
    for i in range(steps * 2 + 1):
        a = math.radians(-225 + 270 * i / (steps * 2))
        out.append((size * 0.5 * math.cos(a), size * 0.5 * math.sin(a)))
    return out + [(0, size * 1.05)]


def oil_slick():
    """An oil drum that tips over the edge."""
    p = Part('oil_slick')
    for s in (-1, 1):
        p.box((s * 0.1, 0.018, 0), (0.05, 0.036, 0.34), 'DarkWood', bevel=0.006)
    for z in (-0.12, 0.12):
        p.box((0, 0.04, z), (0.32, 0.012, 0.05), 'Wood', bevel=0.003)
    drum = Part('oil_slick__drum')
    r = 0.16
    with drum.at((0, 0.046, 0)):
        rib = [(r, 0.118), (r + 0.011, 0.128), (r, 0.138), (r, 0.262), (r + 0.011, 0.272), (r, 0.282)]
        profile = [(0, 0), (r + 0.006, 0), (r + 0.006, 0.012), (r, 0.016), *rib, (r, 0.388), (r + 0.006, 0.392), (r + 0.006, 0.404), (r - 0.012, 0.404), (r - 0.014, 0.39),
                   (0, 0.39)]
        mats = ['Navy'] * 6 + ['Yellow'] + ['Navy'] * 8
        drum.lathe(profile, mats, segs=26)
        drum.extrude(drop(0.082), 0.03, 'Ink', (0, 0.192, r - 0.01), bevel=0.003)
        drum.ball((0.014, 0.182, r + 0.006), (0.008, 0.014, 0.004), 'Snow', segs=6, rings=5, rot=(0, 0, 25))
        drum.cylinder((0.07, 0.397, -0.04), 0.034, 0.018, 'Chrome', segs=14, bevel=0.004)
        # It has been used before
        drum.fuse(lambda: (
            drum.ball((-0.02, 0.392, 0.1), (0.1, 0.012, 0.075), 'Ink', segs=14, rings=6),
            drum.limb([(-0.06, 0.4, 0.13), (-0.062, 0.398, 0.163), (-0.062, 0.33, 0.166)], [0.02, 0.02, 0.017], 'Ink', segs=7),
            drum.limb([(0.0, 0.4, 0.14), (0.0, 0.4, 0.17), (0.0, 0.302, 0.168)], [0.02, 0.022, 0.02], 'Ink', segs=7),
            drum.limb([(0.05, 0.4, 0.13), (0.052, 0.398, 0.162), (0.052, 0.35, 0.164)], [0.018, 0.018, 0.014], 'Ink', segs=7),
        ), 'Ink', voxel=0.0085, smooth=3, tris=420)
    return [p.done(), drum.done(pivot=(0, 0.046, r))]


def doughnut_box():
    """Six of them, glazed. The lid stands open and turns on the back edge of the box."""
    w, d, h = 0.5, 0.34, 0.1
    p = Part('doughnut_box')
    p.box((0, 0.008, 0), (w, 0.016, d), 'HotPink', bevel=0.003)
    for s in (-1, 1):
        p.box((s * (w / 2 - 0.005), h / 2, 0), (0.01, h, d), 'HotPink', bevel=0.003)
        p.box((0, h / 2, s * (d / 2 - 0.005)), (w, h, 0.01), 'HotPink', bevel=0.003)
    p.box((0, 0.02, 0), (w - 0.025, 0.006, d - 0.025), 'Paper', bevel=0)
    p.box((0, h * 0.5, d / 2), (w + 0.002, 0.03, 0.003), 'Snow', bevel=0)
    for i, (icing, dots) in enumerate((('Coffee', ('Snow', 'Yellow')), ('Pink', ('Red', 'Snow')), ('Snow', ('HotPink', 'Sky')),
                                       ('Pink', ('Snow', 'Sky')), ('Yellow', ('Red', 'Blue')), ('Coffee', ('HotPink', 'Ivory')))):
        x, z = (i % 3 - 1) * 0.155, (i // 3 - 0.5) * 0.155
        with p.at((x, 0.062, z), (8 if i < 3 else -3, i * 50, 4 * (-1) ** i)):
            p.torus((0, 0, 0), 0.045, 0.031, 'Fur', segs=14, sides=6)
            p.torus((0, 0.009, 0), 0.045, 0.0285, icing, segs=14, sides=6)
            for k in range(7):
                a = k * 2.4
                r = 0.045 + 0.014 * math.sin(k * 1.9)
                p.box((r * math.cos(a), 0.0375, r * math.sin(a)), (0.014, 0.004, 0.005), dots[k % 2], bevel=0, rot=(0, k * 77, 0))
    hinge = (0, h + 0.003, -d / 2)
    lid = Part('doughnut_box__lid')
    with lid.at(hinge, (-105, 0, 0)):
        lid.box((0, 0.005, d / 2), (w + 0.012, 0.01, d + 0.008), 'HotPink', bevel=0.003)
        lid.box((0, -0.018, d + 0.001), (w + 0.01, 0.036, 0.008), 'HotPink', bevel=0.003)
        for s in (-1, 1):
            lid.box((s * (w / 2 + 0.003), -0.014, d / 2), (0.006, 0.03, d), 'HotPink', bevel=0.002)
        # Inside, where it can be read while the lid is open, and on top of it
        lid.box((0, -0.001, d / 2), (w - 0.03, 0.004, d - 0.04), 'Ivory', bevel=0)
        lid.letters('DONUTS', 0.07, 0.005, 'HotPink', (0, -0.004, d * 0.68), rot=(90, 0, 0), bold=0.05, spacing=1.04)
        for s in (-1, 0, 1):
            lid.torus((s * 0.12, -0.004, d * 0.28), 0.026, 0.014, 'Fur' if s else 'Coffee', segs=12, sides=4, squash=0.4)
        lid.torus((0, 0.011, d / 2), 0.07, 0.034, 'Snow', segs=16, sides=4, squash=0.15)
    # In the game it takes the place of a box that has been thrown
    coffee = Part('doughnut_box__coffee')
    beside = (0.325, 0, 0.09)
    cup(coffee, beside, 0.14, 'HotPink')
    return [p.done(), lid.done(pivot=hinge), coffee.done(pivot=beside)]


def getaway_driver():
    """The loot has put its own mask on."""
    p = Part('getaway_driver')
    stack(p, (0.255, 0, 0.1), 4, 0.05)
    stack(p, (0.19, 0, 0.19), 2, 0.05)
    stack(p, (-0.24, 0, 0.14), 3, 0.05)
    banknote(p, (-0.12, 0.006, 0.235), (0, 24, 0), (0.17, 0.085))
    bag = Part('getaway_driver__bag')
    bag.fuse(lambda: (
        bag.ball((0, 0.14, 0), (0.185, 0.14, 0.155), 'Straw', segs=16, rings=10),
        bag.ball((0.01, 0.075, 0.01), (0.2, 0.078, 0.165), 'Straw', segs=16, rings=8),
        bag.cone((0, 0.285, 0), 0.11, 0.045, 0.09, 'Straw', segs=14),
    ), 'Straw', voxel=0.014, smooth=4, tris=460)
    ruffle = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        ruffle.append((a, 0.085 + 0.018 * (i % 2)))
    verts = [(0.042 * math.cos(a), 0.322, 0.042 * math.sin(a)) for a, _ in ruffle]
    verts += [(r * math.cos(a), 0.395 + 0.012 * math.sin(a * 3), r * math.sin(a)) for a, r in ruffle]
    verts += [(0.03 * math.cos(a), 0.335, 0.03 * math.sin(a)) for a, _ in ruffle]
    n = len(ruffle)
    faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i] for i in range(n)]
    bag.add(verts, faces, 'Straw', angle=70, fix_normals=False)
    bag.torus((0, 0.322, 0), 0.05, 0.013, 'Leather', segs=14, sides=6)
    bag.limb([(0.02, 0.322, 0.05), (0.04, 0.29, 0.085), (0.035, 0.255, 0.115)], [0.009, 0.008, 0.006], 'Leather', segs=6, steps=2)
    bag.limb([(0.0, 0.322, 0.052), (-0.012, 0.295, 0.085), (-0.03, 0.27, 0.108)], [0.009, 0.008, 0.006], 'Leather', segs=6, steps=2)
    bag.letters('$', 0.108, 0.034, 'DarkGreen', (0, 0.1, 0.158), rot=(-5, 0, 0), bold=0.06)
    # The mask, wrapped round the sack
    for dy, high, mat, out in ((0, 0.072, 'Ink', 0.006),):
        rim = []
        for i in range(17):
            a = math.radians(-64 + 8 * i)
            swell_ = high * (0.62 + 0.38 * abs(math.sin(a * 2.2)))
            rx, rz = 0.162 + out, 0.142 + out
            rim.append([(rx * math.sin(a), 0.205 + dy + k * swell_ / 2, rz * math.cos(a) - k * 0.016) for k in (-1, 1)])
        v = [q for pair in rim for q in pair]
        bag.add(v, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(rim) - 1)], mat, angle=70, fix_normals=False)
    for s in (-1, 1):
        a = math.radians(s * 23)
        with bag.at((0.168 * math.sin(a), 0.205, 0.149 * math.cos(a)), (-7, s * 23, 0)):
            bag.ball((0, 0, 0), (0.03, 0.025, 0.01), 'Snow', segs=12, rings=6)
            bag.ball((0.004, -0.003, 0.008), (0.0125, 0.0155, 0.005), 'Ink', segs=8, rings=5)
    notes = Part('getaway_driver__notes')
    for x, z, lean, turn in ((-0.028, 0.0, 16, 10), (0.03, 0.012, -20, -24), (0.0, -0.024, 2, 40)):
        with notes.at((x, 0.345, z), (0, turn, lean)):
            notes.box((0, 0.06, 0), (0.07, 0.15, 0.005), 'Green', bevel=0)
            notes.cylinder((0, 0.085, 0), 0.022, 0.008, 'Paper', axis='z', segs=10)
    return [p.done(), bag.done(), notes.done(pivot=(0, 0.345, 0))]


POSTER = ((0, 0.315, -0.02), (-7, 0, 0))


def on_poster(x, y, z):
    q = rotate((x, y, z), POSTER[1])
    return tuple(a + b for a, b in zip(q, POSTER[0]))


def wanted_poster():
    """The star on it lights up as soon as the police are after the taxi."""
    p = Part('wanted_poster')
    p.box((0, 0.018, -0.03), (0.34, 0.036, 0.2), 'DarkWood', bevel=0.006)
    for s in (-1, 1):
        p.limb([(s * 0.14, 0.02, -0.1), (s * 0.14, 0.36, -0.06)], 0.014, 'DarkWood', segs=6)
    with p.at(*POSTER):
        for i in range(4):
            p.box((-0.156 + i * 0.104, 0, 0), (0.101, 0.55 + 0.012 * (i % 2), 0.02), 'Wood', bevel=0.004)
        for s in (-1, 1):
            p.box((0, s * 0.2, -0.014), (0.4, 0.045, 0.014), 'DarkWood', bevel=0.003)
        torn = [(-0.182, -0.245), (-0.15, -0.238), (-0.11, -0.249), (-0.06, -0.24), (-0.01, -0.25), (0.05, -0.241), (0.1, -0.25), (0.15, -0.24), (0.18, -0.247),
                (0.184, -0.12), (0.178, 0.02), (0.185, 0.14), (0.18, 0.246), (0.1, 0.24), (0.02, 0.247), (-0.08, 0.241), (-0.181, 0.246), (-0.186, 0.1), (-0.179, -0.06)]
        p.extrude(torn, 0.006, 'Paper', (0, 0, 0.014))
        p.letters('WANTED', 0.054, 0.006, 'Coffee', (0, 0.19, 0.019), bold=0.055, spacing=1.04)
        p.box((0, 0.148, 0.018), (0.3, 0.005, 0.003), 'Coffee', bevel=0)
        # The suspect, seen from the front
        p.box((0, 0.045, 0.018), (0.25, 0.17, 0.004), 'Bone', bevel=0)
        with p.at((0, 0.03, 0.022), scale=0.9):
            for s in (-1, 1):
                p.box((s * 0.078, -0.043, 0), (0.03, 0.04, 0.008), 'Ink', bevel=0.002)
            p.extrude([(-0.098, -0.034), (0.098, -0.034), (0.1, 0.01), (0.088, 0.024), (-0.088, 0.024), (-0.1, 0.01)], 0.014, 'Taxi', bevel=0.003)
            p.extrude([(-0.078, 0.022), (0.078, 0.022), (0.058, 0.072), (-0.058, 0.072)], 0.012, 'Taxi', bevel=0.003)
            p.extrude([(-0.064, 0.026), (0.064, 0.026), (0.05, 0.062), (-0.05, 0.062)], 0.005, 'Ink', (0, 0, 0.007))
            p.box((0, 0.084, 0), (0.05, 0.02, 0.01), 'Ivory', bevel=0.002)
            p.box((0, -0.01, 0.008), (0.09, 0.016, 0.004), 'Ink', bevel=0)
            for s in (-1, 1):
                p.ball((s * 0.072, -0.004, 0.007), (0.016, 0.013, 0.005), 'Snow', segs=10, rings=5)
        p.extrude(star(5, 0.046, 0.0205), 0.004, 'Straw', (0, -0.1, 0.018))
        for s in (-1, 1):
            for y, w in ((-0.092, 0.085), (-0.104, 0.055)):
                p.box((s * (0.066 + w / 2), y, 0.018), (w, 0.004, 0.003), 'Coffee', bevel=0)
        p.letters('$500', 0.07, 0.006, 'DarkGreen', (0, -0.188, 0.019), bold=0.055)
        for x, y in ((-0.16, 0.222), (0.16, 0.222), (-0.16, -0.222), (0.16, -0.222)):
            p.ball((x, y, 0.019), (0.009, 0.009, 0.006), 'Iron', segs=7, rings=4)
    lit = Part('wanted_poster__star')
    with lit.at(*POSTER):
        lit.extrude(star(5, 0.052, 0.0235), 0.016, 'GlowAmber', (0, -0.1, 0.025), bevel=0.004)
    return [p.done(), lit.done(pivot=on_poster(0, -0.1, 0.025))]


def breaking_news():
    """Live pictures from above, as soon as there is something to film."""
    pad = Part('breaking_news')
    pad.cylinder((0, 0.018, 0), 0.25, 0.036, 'DarkGrey', segs=28, bevel=0.006)
    pad.torus((0, 0.0365, 0), 0.2, 0.01, 'Yellow', segs=28, sides=4, squash=0.3)
    pad.letters('H', 0.17, 0.005, 'Snow', (0, 0.037, 0), rot=(-90, 0, 0), bold=0.03)
    for i in range(4):
        a = math.radians(45 + i * 90)
        pad.ball((0.232 * math.cos(a), 0.036, 0.232 * math.sin(a)), (0.013, 0.012, 0.013), 'GlowAmber', segs=7, rings=5)

    heli = Part('breaking_news__heli')
    with heli.at((0, 0.036, 0.02)):
        heli.fuse(lambda: (
            heli.ball((0, 0.125, -0.04), (0.076, 0.078, 0.125), 'Blue', segs=14, rings=10),
            heli.ball((0, 0.15, 0.03), (0.055, 0.05, 0.09), 'Blue', segs=12, rings=8),
            heli.limb([(0, 0.15, 0.06), (0, 0.172, 0.29)], [0.034, 0.014], 'Blue', segs=8),
        ), 'Blue', voxel=0.0085, smooth=3, tris=460)
        heli.ball((0, 0.136, -0.072), (0.07, 0.066, 0.098), 'Ink', segs=16, rings=10)  # the canopy
        heli.limb([(0, 0.206, -0.06), (0, 0.19, -0.115), (0, 0.145, -0.166), (0, 0.1, -0.16)], 0.007, 'Blue', segs=5, steps=3)
        for s in (-1, 1):
            heli.box((s * 0.0715, 0.108, -0.02), (0.012, 0.018, 0.17), 'Snow', bevel=0.003)
            heli.letters('TV', 0.058, 0.024, 'Snow', (s * 0.07, 0.152, 0.032), rot=(0, s * 90, 0), bold=0.07)
            heli.limb([(s * 0.082, 0.016, -0.16), (s * 0.082, 0.007, -0.13), (s * 0.082, 0.007, 0.1)], 0.0075, 'Silver', segs=6)
            for z in (-0.085, 0.045):
                heli.limb([(s * 0.05, 0.065, z), (s * 0.082, 0.009, z)], 0.0055, 'Silver', segs=5)
            heli.ball((s * 0.064, 0.125, 0.085), 0.007, 'GlowRed' if s < 0 else 'GlowGreen', segs=6, rings=4)
        # Tail, with its own small rotor
        heli.extrude([(0, -0.012), (0.045, 0.085), (0.075, 0.085), (0.062, -0.012)], 0.01, 'Snow', (0, 0.178, 0.246), rot=(0, -90, 0), bevel=0.002)
        heli.box((0, 0.172, 0.235), (0.11, 0.008, 0.034), 'Snow', bevel=0.002)
        heli.cylinder((0.014, 0.205, 0.288), 0.046, 0.003, 'Clear', axis='x', segs=16)
        for turn in (20, 110):
            heli.box((0.015, 0.205, 0.288), (0.005, 0.09, 0.011), 'Coal', bevel=0, rot=(turn, 0, 0))
        # Engine and mast
        heli.box((0, 0.206, 0.0), (0.06, 0.03, 0.1), 'Silver', bevel=0.01)
        heli.cylinder((0, 0.236, -0.015), 0.011, 0.05, 'GunMetal', segs=8)
        # The camera in its ball
        heli.cylinder((0, 0.05, -0.12), 0.014, 0.022, 'GunMetal', segs=8)
        heli.ball((0, 0.032, -0.12), 0.027, 'Coal', segs=12, rings=8)
        heli.cylinder((0, 0.026, -0.144), 0.013, 0.012, 'GlowRed', axis='z', segs=10)
    rotor = Part('breaking_news__rotor')
    top = (0, 0.036 + 0.262, 0.005)
    rotor.cylinder(top, 0.019, 0.016, 'Chrome', segs=10, bevel=0.004)
    for turn in (25, 115):
        with rotor.at(top, (0, turn, 0)):
            rotor.box((0, 0.003, 0), (0.58, 0.006, 0.03), 'Coal', bevel=0.002)
            for s in (-1, 1):
                rotor.box((s * 0.265, 0.003, 0), (0.035, 0.0072, 0.031), 'Yellow', bevel=0.002)
    return [pad.done(), heli.done(pivot=(0, 0.036, 0)), rotor.done(pivot=top)]


STANDING = [police_scanner, uncle_in_uniform, smoke_screen, oil_slick, doughnut_box, getaway_driver, wanted_poster, breaking_news]
FITTED = [fake_plates]
