"""Parts that are built into the taxi, in the coordinates of the car model: y = 0 is the road, -Z the
front. What lies on the bodywork is projected onto the taxi from vehicles.blend, so rebuild the
powers after changing the shape of the car.

Wheel parts (`power__wheel`, `power__ram`, `power__spring`) belong to one wheel and sit around the
origin with the outside of the car towards +X; the game puts them on all four.
"""

import math

from mathutils import Vector

from powerkit import RAINBOW, Part, disc, fine, lerp, rounded, star

NOSE, TAIL = -2.42, 2.47
WHEEL_Z = 1.42


def side_profile(p, outline, width, mat, x=0.0, bevel=0.0, angle=35):
    """Extrudes an outline of (metres to the front, height) across the car."""
    p.extrude(outline, width, mat, (x, 0, 0), rot=(0, 90, 0), bevel=bevel, angle=angle)


# -- bonnet and nose -----------------------------------------------------------------------------


def turbocharger():
    p = Part('turbocharger')
    # A snail-shaped turbo that didn't fit under the bonnet
    y, z = 1.05, -1.62
    p.box((0, 0.95, z + 0.04), (0.46, 0.05, 0.46), 'Coal', bevel=0.02)
    n = fine(18)
    pts, radii = [], []
    for i in range(n + 1):
        t = i / n
        a = math.radians(-90 + 330 * t)
        r = 0.125
        pts.append((r * math.cos(a), y + r * math.sin(a), z))
        radii.append(lerp(0.035, 0.078, t))
    p.limb(pts, radii, 'Iron', segs=9, ends=False)
    p.cylinder((0, y, z), 0.12, 0.1, 'Iron', axis='z', segs=18)
    p.lathe([(0.075, -0.14), (0.105, -0.15), (0.115, -0.13), (0.09, -0.04), (0.07, -0.02)], 'Chrome', centre=(0, y, z), axis='z', segs=18)
    p.limb([(0.17, y + 0.02, z), (0.26, y - 0.02, z + 0.02), (0.29, y - 0.12, z + 0.05)], [0.06, 0.055, 0.055], 'Blue', segs=9, steps=3, ends=False)
    p.torus((0.185, y + 0.015, z), 0.062, 0.008, 'Chrome', axis='x', segs=12, sides=4)
    p.limb([(0, y, z + 0.05), (0, y + 0.01, z + 0.18), (0, 0.94, z + 0.26)], 0.055, 'Copper', segs=9, steps=3, ends=False)
    fan = Part('turbocharger__fan')
    for i in range(8):
        with fan.at((0, y, z - 0.1), (0, 0, i * 45)):
            fan.box((0, 0.043, 0), (0.028, 0.07, 0.03), 'Chrome', bevel=0, rot=(0, 35, 0))
    fan.cone((0, y, z - 0.115), 0.006, 0.026, 0.05, 'Gold', axis='z', segs=8)
    two = Part('turbocharger__2')  # blower behind it
    zb = -1.18
    two.box((0, 1.065, zb), (0.34, 0.15, 0.4), 'Iron', bevel=0.02)
    for i in range(7):
        two.box((0, 1.15, zb - 0.165 + i * 0.055), (0.3, 0.03, 0.022), 'Chrome', bevel=0)
    two.box((0, 1.075, zb), (0.36, 0.03, 0.42), 'Red', bevel=0.006)
    for x, r in ((-0.09, 0.05), (0.09, 0.05)):
        two.cylinder((x, 1.08, zb - 0.23), r, 0.05, 'Chrome', axis='z', segs=12)
    two.box((0, 1.13, zb - 0.232), (0.18, 0.012, 0.045), 'Gum', bevel=0)
    two.box((0, 1.03, zb - 0.232), (0.18, 0.012, 0.045), 'Gum', bevel=0)
    three = Part('turbocharger__3')  # and six trumpets on top
    three.box((0, 1.18, zb), (0.3, 0.05, 0.36), 'Coal', bevel=0.012)
    for x in (-0.08, 0.08):
        for i in range(3):
            c = (x, 1.2, zb - 0.12 + i * 0.12)
            three.lathe([(0.028, 0), (0.028, 0.09), (0.036, 0.13), (0.055, 0.155), (0.052, 0.158), (0.03, 0.13), (0.02, 0.06), (0, 0.06)],
                        ['Chrome'] * 6 + ['Ink'], centre=c, segs=12)
    return [p.done(), fan.done(pivot=(0, y, z - 0.1)), two.done(), three.done()]


def bulldozer_bumper():
    p = Part('bulldozer_bumper')
    # Curved blade, a little pointed in the middle
    cols, rows = 16, fine(6)
    grid = []
    for i in range(cols + 1):
        x = lerp(-1.06, 1.06, i / cols)
        for k in range(rows + 1):
            t = k / rows
            y = lerp(0.1, 0.74, t)
            bow = 0.17 * math.sin(math.pi * min(1, t * 1.05)) ** 1.0
            grid.append((x, y, -2.98 + bow + abs(x) * 0.16 - 0.1 * (t > 0.99)))
    for back in (0, 1):
        verts = [(x, y, z + back * 0.05) for x, y, z in grid]
        faces, mats = [], []
        for i in range(cols):
            for k in range(rows):
                a, b = i * (rows + 1) + k, (i + 1) * (rows + 1) + k
                f = [a, a + 1, b + 1, b]
                faces.append(f if back else f[::-1])
                slant = (i + (k if i < cols / 2 else -k) * 0.8) / 2
                mats.append('GunMetal' if back else ('Taxi' if int(math.floor(slant)) % 2 else 'Coal'))
        p.add(verts, faces, mats, angle=60)
    top = [grid[i * (rows + 1) + rows] for i in range(cols + 1)]
    p.limb([(x, y, z + 0.02) for x, y, z in top], 0.035, 'Iron', segs=6)
    low = [grid[i * (rows + 1)] for i in range(cols + 1)]
    p.limb([(x, y, z + 0.02) for x, y, z in low], 0.03, 'Iron', segs=6)
    for i in range(9):  # teeth
        x = -0.96 + i * 0.24
        z = -2.98 + abs(x) * 0.16
        p.extrude([(-0.075, 0.09), (0.075, 0.09), (0.045, -0.06), (-0.045, -0.06)], 0.04, 'Chrome', (x, 0.09, z - 0.015), rot=(-24, 0, 0), bevel=0.008)
    for s in (-1, 1):
        p.limb([(s * 0.55, 0.42, -2.78), (s * 0.55, 0.36, -2.3)], 0.045, 'RedMetal', segs=8)
        p.limb([(s * 0.8, 0.58, -2.75), (s * 0.72, 0.36, -2.25)], 0.028, 'Chrome', segs=6)
    return [p.done(reach=0.4)]


def blast_shield():
    """A long red pad across the nose, laced like a boxing glove."""
    p = Part('blast_shield')
    path = [(-0.96, 0.43, -1.98), (-0.94, 0.43, -2.24), (-0.78, 0.43, -2.5), (-0.42, 0.43, -2.62), (0, 0.43, -2.65), (0.42, 0.43, -2.62), (0.78, 0.43, -2.5),
            (0.94, 0.43, -2.24), (0.96, 0.43, -1.98)]
    p.limb(path, [0.13] * 9, 'Red', segs=10, steps=3)
    for a, b in ((1, 2), (3, 4), (4, 5), (6, 7)):  # seams between the cushions
        m = [(path[a][k] + path[b][k]) / 2 for k in range(3)]
        d = math.degrees(math.atan2(path[b][2] - path[a][2], path[b][0] - path[a][0]))
        with p.at(m, (0, -d, 0)):
            p.torus((0, 0, 0), 0.128, 0.012, 'DarkRed', axis='x', segs=14, sides=4)
    for i in range(6):  # laces
        x = -0.2 + i * 0.08
        p.limb([(x - 0.03, 0.5, -2.745), (x + 0.03, 0.38, -2.765)], 0.01, 'Snow', segs=4)
        p.limb([(x + 0.03, 0.5, -2.745), (x - 0.03, 0.38, -2.765)], 0.01, 'Snow', segs=4)
    for s in (-1, 1):
        for x, z in ((0.96, -2.06), (0.62, -2.56)):
            p.ball((s * (x + (0.11 if x > 0.9 else 0.03)), 0.43, z - (0 if x > 0.9 else 0.115)), 0.026, 'Gold', segs=7, rings=5)
        p.box((s * 0.45, 0.4, -2.45), (0.12, 0.1, 0.16), 'Coal', bevel=0.01)
    return [p.done()]


def bison_horns():
    p = Part('bison_horns')
    with p.both_sides():
        p.limb([(0.3, 0.87, -2.26), (0.52, 0.89, -2.32), (0.8, 0.92, -2.42), (0.98, 1.06, -2.48), (1.0, 1.26, -2.46), (0.93, 1.42, -2.42)],
               [0.09, 0.105, 0.09, 0.068, 0.042, 0.01], 'Bone', segs=9, steps=3)
        p.limb([(1.0, 1.25, -2.46), (0.965, 1.36, -2.436), (0.925, 1.435, -2.418)], [0.046, 0.026, 0.006], 'Ink', segs=8, steps=2)
        for i in range(3):
            q = 0.42 + i * 0.11
            p.torus((q, 0.88 + i * 0.012, -2.295 - i * 0.032), 0.1 - i * 0.002, 0.012, 'Straw', axis='x', segs=12, sides=4)
    # Shaggy brow
    tufts = []
    for i in range(15):
        x = -0.36 + i * 0.0515
        tufts.append((x, 0.04 * math.sin(i * 2.1)))
    p.fuse(lambda: [p.limb([(x, 0.92 + 0.02 * math.cos(i), -2.18), (x + d * 0.5, 0.93, -2.34), (x + d, 0.72 - 0.05 * (i % 3), -2.5)], [0.06, 0.065, 0.018],
                           'Leather', segs=6, steps=2) for i, (x, d) in enumerate(tufts)], 'Leather', voxel=0.018, smooth=1, tris=620, angle=45)
    p.torus((0, 0.5, -2.5), 0.12, 0.022, 'Gold', axis='z', segs=18, sides=6, a0=-200, a1=20)
    return [p.done()]


def spring_fist():
    p = Part('spring_fist')
    y = 1.02
    p.box((0, 0.93, -2.12), (0.3, 0.14, 0.24), 'Blue', bevel=0.02)
    for i in range(3):
        p.extrude(star(5, 0.032, 0.014), 0.01, 'Yellow', (-0.09 + i * 0.09, 0.93, -1.995))
    p.box((0, y + 0.0, -2.2), (0.2, 0.18, 0.06), 'GunMetal', bevel=0.01)
    # Scissor arm: one metre long at scale 1, from the origin to -Z
    arm = Part('spring_fist__arm')
    links = 5
    for i in range(links):
        z0, z1 = -i / links, -(i + 1) / links
        for s in (-1, 1):
            arm.limb([(0.014 * s, y - 0.08 * s, -2.23 + z0), (0.014 * s, y + 0.08 * s, -2.23 + z1)], 0.013, 'Chrome' if s > 0 else 'RedMetal', segs=5)
        arm.cylinder((0, y, -2.23 + (z0 + z1) / 2), 0.016, 0.06, 'Gold', axis='x', segs=6)
    glove = Part('spring_fist__glove')
    z = -2.36
    glove.fuse(lambda: (
        glove.ball((0, y + 0.01, z - 0.13), (0.165, 0.155, 0.17), 'Red', segs=16, rings=10),
        glove.ball((0, y + 0.06, z - 0.22), (0.15, 0.1, 0.12), 'Red', segs=12, rings=8),
        glove.limb([(-0.13, y + 0.02, z - 0.02), (-0.165, y + 0.05, z - 0.14), (-0.1, y + 0.07, z - 0.25)], [0.06, 0.065, 0.05], 'Red', segs=8, steps=2),
        glove.cylinder((0, y, z + 0.0), 0.11, 0.1, 'Red', axis='z', segs=12),
    ), 'Red', voxel=0.018, smooth=4, tris=420)
    glove.lathe([(0.075, z + 0.02), (0.125, z + 0.025), (0.13, z + 0.09), (0.12, z + 0.11), (0, z + 0.11)], 'Snow', centre=(0, y, 0), axis='z', segs=14)
    return [p.done(), arm.done(pivot=(0, y, -2.23)), glove.done(pivot=(0, y, -2.23))]


def loan_shark():
    p = Part('loan_shark')
    # Dorsal fin on the roof
    fin = [(-0.24, 0), (0.22, 0), (0.12, 0.1), (0.0, 0.26), (-0.14, 0.4), (-0.17, 0.41), (-0.13, 0.22), (-0.15, 0.08)]
    side_profile(p, [(x, y + 1.42) for x, y in fin], 0.07, 'Wolf', bevel=0.022)
    for obj in p.parts[-1:]:
        for v in obj.data.vertices:
            v.co.y -= 0.84
    # Two rows of teeth around the grille
    for k in range(13):
        t = k / 12
        x = lerp(-0.66, 0.66, t)
        bow = (1 - (2 * t - 1) ** 2)
        big = 0.085 + 0.055 * bow
        for up in (1, -1):
            y = 0.5 + up * (0.05 + 0.17 * bow ** 0.6)
            z = -2.44 - 0.07 * bow
            p.extrude([(-0.052, 0), (0.052, 0), (0.006, -up * big)][::up], 0.035, 'Snow', (x, y, z), bevel=0.008)
    gum = [(lerp(-0.72, 0.72, i / 14), 0.5 + 0.235 * (1 - (2 * i / 14 - 1) ** 2) ** 0.6, -2.42 - 0.07 * (1 - (2 * i / 14 - 1) ** 2)) for i in range(15)]
    p.limb(gum, 0.032, 'DarkRed', segs=6)
    p.limb([(x, 1.0 - y, z) for x, y, z in gum], 0.032, 'DarkRed', segs=6)
    with p.both_sides():  # greedy little eyes on the bonnet
        p.ball((0.4, 0.93, -2.05), (0.1, 0.085, 0.1), 'Snow', segs=10, rings=8)
        p.ball((0.385, 0.945, -2.13), (0.05, 0.05, 0.035), 'Ink', segs=8, rings=6)
        with p.at((0.41, 1.0, -2.08), (-18, 0, -20)):
            p.ball((0, 0, 0), (0.125, 0.03, 0.09), 'Wolf', segs=10, rings=5)
    return [p.done()]


def fake_mustache():
    p = Part('fake_mustache')

    def disguise(eye_x, eye_y, r, mouth_y):
        """Glasses, nose and moustache that read from +Z."""
        with p.both_sides():
            p.torus((eye_x, eye_y, 0), r, 0.026, 'Ink', axis='z', segs=20, sides=6)
            p.limb([(0.07, eye_y + 0.05, 0.05), (eye_x - r, eye_y + 0.04, 0.01)], 0.022, 'Ink', segs=6, steps=1)
            p.limb([(eye_x - r * 0.8, eye_y + r + 0.05, 0.02), (eye_x, eye_y + r + 0.11, 0.03), (eye_x + r * 0.9, eye_y + r + 0.03, 0)], [0.028, 0.045, 0.02], 'Coal',
                   segs=7, steps=3)
            p.limb([(0.0, mouth_y + 0.02, 0.08), (0.14, mouth_y + 0.06, 0.08), (0.34, mouth_y - 0.02, 0.06), (0.52, mouth_y + 0.05, 0.02), (0.6, mouth_y + 0.15, 0.0)],
                   [0.055, 0.088, 0.075, 0.04, 0.008], 'Coal', segs=8, steps=3)
        p.fuse(lambda: (p.ball((0, mouth_y + 0.2, 0.1), (0.1, 0.11, 0.12), 'Flesh', segs=12, rings=8),
                        p.limb([(0, eye_y + 0.06, 0.02), (0, mouth_y + 0.22, 0.09)], [0.05, 0.075], 'Flesh', segs=8),
                        p.ball((0.075, mouth_y + 0.165, 0.07), 0.055, 'Flesh', segs=8, rings=6),
                        p.ball((-0.075, mouth_y + 0.165, 0.07), 0.055, 'Flesh', segs=8, rings=6)), 'Flesh', voxel=0.018, smooth=3, tris=220)

    with p.at((0, 0, NOSE - 0.06), (0, 180, 0)):
        disguise(0.6, 0.66, 0.2, 0.36)
    with p.at((0, 0, TAIL + 0.05)):
        disguise(0.66, 0.85, 0.2, 0.52)
    return [p.done()]


def celebrity_chauffeur():
    p = Part('celebrity_chauffeur')
    with p.both_sides():
        p.cylinder((0.78, 1.12, -1.92), 0.011, 0.46, 'Gold', segs=6)
        p.ball((0.78, 1.36, -1.92), 0.024, 'Gold', segs=7, rings=5)
    p.extrude(star(5, 0.13, 0.055), 0.04, 'Gold', (0, 0.99, -2.24), bevel=0.01)  # bonnet star
    p.cylinder((0, 0.88, -2.24), 0.016, 0.1, 'Gold', segs=6)
    p.extrude(star(5, 0.15, 0.063), 0.03, 'Gold', (0.42, 0.93, 2.485), bevel=0.01)
    parts = [p.done()]
    for name, s in (('l', -1), ('r', 1)):
        flag = Part(f'celebrity_chauffeur__flag_{name}')
        n = 5
        verts, faces = [], []
        for i in range(n + 1):
            for k in range(2):
                verts.append((s * 0.78 + 0.018 * math.sin(i * 1.5), 1.15 + k * 0.2, -1.91 + i * 0.062))
        for i in range(n):
            q = [2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1]
            faces += [q, q[::-1]]
        flag.add(verts, faces[::2], 'Red', angle=60)
        flag.add(verts, faces[1::2], 'Red', angle=60)
        for side in (90, -90):
            flag.extrude(star(5, 0.058, 0.025), 0.008, 'Gold', (s * 0.78 + (0.02 if side > 0 else -0.02), 1.25, -1.76), rot=(0, side, 0))
        parts.append(flag.done(pivot=(s * 0.78, 1.25, -1.92)))
    return parts


# -- sides ---------------------------------------------------------------------------------------


def show_off():
    p = Part('show_off')
    with p.both_sides():
        p.limb([(0.87, 0.185, -0.95), (0.88, 0.185, 0.95)], 0.024, 'GlowPink', segs=6)
        p.limb([(0.84, 0.2, -0.95), (0.85, 0.2, 0.95)], 0.032, 'Coal', segs=5)
    two = Part('show_off__2')
    two.limb([(-0.72, 0.2, NOSE + 0.02), (0.72, 0.2, NOSE + 0.02)], 0.024, 'GlowCyan', segs=6)
    two.limb([(-0.52, 0.24, TAIL - 0.02), (0.52, 0.24, TAIL - 0.02)], 0.024, 'GlowCyan', segs=6)
    three = Part('show_off__3')
    with three.both_sides():
        for z in (-WHEEL_Z, WHEEL_Z):
            pts = [(0.93, 0.36 + 0.43 * math.sin(a), z + 0.43 * math.cos(a)) for a in (math.radians(lerp(-8, 188, i / 14)) for i in range(15))]
            three.limb(pts, 0.017, 'GlowPurple', segs=5)
        three.limb([(0.625, 1.415, -0.02), (0.63, 1.44, 0.6), (0.62, 1.42, 1.38)], 0.014, 'GlowPink', segs=5, steps=3)
    return [p.done(), two.done(), three.done()]


def tree_outline(w, h):
    """Cardboard fir tree hanging from its tip."""
    right = [(0.05, 0), (0.05, -0.1), (0.3, -0.36), (0.16, -0.36), (0.42, -0.62), (0.22, -0.62), (0.5, -0.88), (0.09, -0.88), (0.09, -1)]
    return [(x * w, y * h) for x, y in right] + [(-x * w, y * h) for x, y in reversed(right)]


def air_freshener():
    parts = []
    for name, s, mat, trim in (('air_freshener__tree', -1, 'Green', 'Lime'), ('air_freshener__2__tree', 1, 'HotPink', 'Pink')):
        p = Part(name)
        x, y, z = s * 1.03, 1.0, -0.42
        p.limb([(x, y, z), (x, y - 0.1, z)], 0.005, 'Snow', segs=4)
        p.extrude(tree_outline(0.32, 0.36), 0.02, mat, (x, y - 0.09, z), bevel=0.004)
        for side in (1, -1):
            p.extrude(tree_outline(0.22, 0.26), 0.008, trim, (x, y - 0.13, z + side * 0.012))
        parts.append(p.done(pivot=(x, y, z)))
    return parts


def glove_hand(p, pose):
    """White cartoon glove; wrist at the origin, fingers towards +Y, thumb towards -X, back to +Z."""
    p.fuse(lambda: (
        p.ball((0, 0.09, 0), (0.085, 0.09, 0.05), 'Snow', segs=12, rings=8),
        *[p.limb([(x * 0.7, 0.12, 0), (x, 0.2 + b, 0.0)] if up else [(x * 0.7, 0.13, 0.01), (x, 0.17, 0.045), (x, 0.13, 0.065)], 0.028, 'Snow', segs=7, steps=2)
          for x, b, up in pose],
        p.limb([(-0.05, 0.06, 0.01), (-0.115, 0.1, 0.02), (-0.125, 0.15, 0.02)], [0.035, 0.03, 0.026], 'Snow', segs=7, steps=2),
    ), 'Snow', voxel=0.011, smooth=2, tris=300)
    p.torus((0, 0.005, 0), 0.05, 0.02, 'Snow', segs=12, sides=6)
    for x in (-0.03, 0, 0.03):
        p.limb([(x, 0.06, 0.05), (x, 0.11, 0.055)], 0.006, 'Ink', segs=4)


def quick_hands():
    parts = []
    for name, s in (('l', -1), ('r', 1)):
        p = Part(f'quick_hands__{name}')
        base = (s * 0.88, 0.86, 0.86)
        with p.at(base, (0, 0, -s * 58)):
            p.cylinder((0, 0.01, 0), 0.055, 0.03, 'Chrome', segs=12)
            p.spring((0, 0.02, 0), (0, 0.26, 0), 0.032, 0.0085, 5, 'Chrome', per_turn=8, segs=4)
            with p.at((0, 0.28, 0), (0, 0 if s > 0 else 180, 0)):
                glove_hand(p, [(-0.055, 0.02, True), (0.0, 0.035, True), (0.055, 0.02, True)])
        parts.append(p.done(pivot=base))
    return parts


def chain_link(p, centre, direction, turn, radius=0.042, tube=0.013, mat='Gold'):
    d = Vector(direction).normalized()
    pitch = math.degrees(math.asin(max(-1, min(1, d.y))))
    with p.at(centre, (0, 0, pitch)):
        with p.at(rot=(turn, 0, 0), scale=(1.4, 1, 1)):
            p.torus((0, 0, 0), radius, tube, mat, axis='z', segs=8, sides=5)


def chain_reaction():
    pts = [(lerp(-0.7, 0.7, i / 17), 1.04 - 0.3 * (1 - (2 * i / 17 - 1) ** 2), 2.5 + 0.03 * (1 - (2 * i / 17 - 1) ** 2)) for i in range(18)]
    parts = []
    for name, mat, tube in (('chain_reaction', 'Gold', 0.014), ('chain_reaction__glow', 'GlowAmber', 0.017)):
        p = Part(name)
        for i in range(17):
            a, b = pts[i], pts[i + 1]
            chain_link(p, [(a[k] + b[k]) / 2 for k in range(3)], [b[k] - a[k] for k in range(3)], 0 if i % 2 else 90, tube=tube, mat=mat)
        parts.append(p)
    p = parts[0]
    for s in (-1, 1):
        p.ball((s * 0.72, 1.05, 2.48), 0.035, 'Gold', segs=8, rings=6)
    p.cylinder((0, 0.6, 2.545), 0.115, 0.03, 'Gold', axis='z', segs=20, bevel=0.006)
    p.torus((0, 0.6, 2.56), 0.1, 0.012, 'OldGold', axis='z', segs=20, sides=5)
    p.letters('x2', 0.095, 0.016, 'Red', (0, 0.6, 2.565))
    return [parts[0].done(), parts[1].done(pivot=(0, 0.9, 2.5))]


def frequent_flyer():
    parts = []
    for name, s, lamp in (('l', -1, 'GlowRed'), ('r', 1, 'GlowGreen')):
        p = Part(f'frequent_flyer__wing_{name}')
        root = (s * 0.88, 0.42, 0.25)
        outline = [(0, -0.42), (0.8, 0.06), (0.84, 0.24), (0, 0.36)]
        n = len(outline)
        verts = [(s * (0.86 + x), 0.45 + x * 0.12 - 0.014 * (x > 0.1), 0.2 + z) for x, z in outline] + \
                [(s * (0.86 + x), 0.39 + x * 0.12 + 0.014 * (x > 0.1), 0.2 + z) for x, z in outline]
        faces = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        p.add(verts, faces, 'Snow', angle=30, fix_normals=True)
        p.extrude([(-0.17, 0), (0.15, 0), (0.0, 0.25), (-0.17, 0.28)], 0.022, 'Red', (s * 1.7, 0.51, 0.34), rot=(0, 90, 0), bevel=0.004)
        p.ball((s * 1.71, 0.52, 0.2), 0.03, lamp, segs=7, rings=5)
        # A jet under each wing
        p.lathe([(0.0, -0.27), (0.075, -0.27), (0.105, -0.25), (0.11, -0.15), (0.1, 0.08), (0.06, 0.2), (0.04, 0.2), (0, 0.16)],
                ['Ink', 'Chrome', 'Chrome', 'Snow', 'Snow', 'Iron', 'Ink'], centre=(s * 1.26, 0.335, 0.12), axis='z', segs=16)
        p.box((s * 1.26, 0.43, 0.16), (0.024, 0.06, 0.22), 'Silver', bevel=0)
        p.cone((s * 1.26, 0.335, -0.13), 0.004, 0.03, 0.09, 'Snow', axis='z', segs=8)
        parts.append(p.done(pivot=root))
    return parts


def drift_king():
    p = Part('drift_king')

    def arch(y):
        """How far back the lip of the front wheel arch reaches at this height."""
        return -WHEEL_Z + math.sqrt(max(0.0, 0.43 ** 2 - (y - 0.34) ** 2))

    # Hot-rod flames that pour out of the front wheel arches: (height at the arch, height of the tip, length, bend)
    tongues = [(0.29, 0.235, 0.75, 0.02), (0.41, 0.345, 1.3, -0.05), (0.53, 0.53, 1.85, 0.05), (0.645, 0.665, 1.25, -0.045),
               (0.745, 0.83, 1.8, 0.035)]
    layers = [('DarkRed', 1.0, 1.0, 0.01), ('Red', 0.8, 0.9, 0.013), ('Orange', 0.52, 0.68, 0.016), ('Ivory', 0.25, 0.44, 0.019)]
    with p.both_sides():
        for mat, broad, reach, off in layers:
            for y0, y1, length, bend in tongues:
                low, high = [], []
                for t, width in ((0.0, 1.0), (0.12, 0.93), (0.3, 0.62), (0.6, 0.34), (1.0, 0.03)):
                    # The tongues run into each other at the arch and part further back
                    half = 0.074 * width * (broad if t > 0 else lerp(1.0, broad, 0.45))
                    along = t * reach  # so that the inner layers follow the same line
                    y = lerp(y0, y1, along) + bend * math.sin(along * math.pi * 1.6)
                    for edge, s in ((low, -1), (high, 1)):
                        yy = y + s * half
                        edge.append((1.1, yy, lerp(arch(yy), arch(y0) + length * reach, t)))
                p.blade('taxi', low, high, (-1, 0, 0), mat, off=off, nu=12, nv=1, mirror=False)
    return [p.done(shade=0.0)]


def duct_tape():
    first = Part('duct_tape')
    second = Part('duct_tape__2')

    def cross(p, centre, direction, along, size, width=0.085):
        """Two strips stuck across each other."""
        c, d = Vector(centre), Vector(direction)
        u = Vector(along).normalized()
        v = d.cross(u).normalized()
        for a in (1, -1):
            e = (u + v * a).normalized() * size
            p.strip(c - e, c + e, width, direction, 'Silver', off=0.012 if a > 0 else 0.018)

    cross(first, (-1.1, 0.72, 1.98), (1, 0, 0), (0, 0, 1), 0.2)
    first.strip((-0.62, 1.0, 2.9), (-0.2, 0.86, 2.9), 0.09, (0, 0, -1), 'Silver', off=0.014)
    cross(first, (0.45, 1.5, 2.2), (0, -1, 0), (1, 0, 0), 0.17)
    first.strip((1.1, 0.9, -0.2), (1.1, 0.45, 0.12), 0.09, (-1, 0, 0), 'Silver', off=0.014)
    cross(second, (1.1, 0.66, 1.95), (-1, 0, 0), (0, 0, 1), 0.2)
    cross(second, (0.3, 1.6, -1.6), (0, -1, 0), (1, 0, 0), 0.24)
    second.strip((0.15, 0.6, 2.9), (0.62, 0.42, 2.9), 0.09, (0, 0, -1), 'Silver', off=0.014)
    second.strip((-1.1, 0.85, 0.1), (-1.1, 0.5, 0.45), 0.09, (1, 0, 0), 'Silver', off=0.014)
    second.strip((-0.4, 1.9, 1.2), (0.05, 1.9, 0.95), 0.09, (0, -1, 0), 'Silver', off=0.014)
    return [p.done(shade=0.2) for p in (first, second)]


def bubble_wrap():
    p = Part('bubble_wrap__film')
    step = 0.285
    spots = []

    def scan(us, vs, origin, direction):
        for i, u in enumerate(us):
            for v in vs:
                hit, normal = p.cast('taxi', origin(u, v + (step / 2 if i % 2 else 0)), direction)
                spots.append((hit, normal))

    def span(a, b):
        n = max(1, round((b - a) / step))
        return [lerp(a, b, k / n) for k in range(n + 1)]

    for s in (-1, 1):
        scan(span(0.3, 0.86), span(-2.1, 2.1), lambda y, z, s=s: (s * 1.2, y, z), (-s, 0, 0))
    scan(span(-0.62, 0.62), span(-2.2, -1.05), lambda x, z: (x, 1.6, z), (0, -1, 0))
    scan(span(-0.55, 0.55), span(0.75, 1.3), lambda x, z: (x, 2.0, z), (0, -1, 0))
    scan(span(-0.62, 0.62), span(1.98, 2.25), lambda x, z: (x, 1.7, z), (0, -1, 0))
    scan(span(0.35, 0.98), span(-0.62, 0.55), lambda y, x: (x, y, 3.0), (0, 0, -1))
    for hit, n in spots:
        if any(abs(hit.z - z) < 0.44 and hit.y < 0.86 and abs(hit.x) > 0.7 for z in (-WHEEL_Z, WHEEL_Z)):
            continue  # not across the wheels
        pitch = math.degrees(math.acos(max(-1, min(1, n.y))))
        yaw = math.degrees(math.atan2(n.x, n.z))
        with p.at(tuple(hit)):
            with p.at(rot=(0, yaw, 0)):
                with p.at(rot=(pitch, 0, 0)):
                    verts = [(r * math.cos(k * math.pi / 3 + turn), h, r * math.sin(k * math.pi / 3 + turn))
                             for r, h, turn in ((0.122, 0.0, 0), (0.09, 0.04, 0)) for k in range(6)] + [(0, 0.056, 0)]
                    faces = [[k, k + 6, (k + 1) % 6 + 6, (k + 1) % 6] for k in range(6)] + [[k + 6, 12, (k + 1) % 6 + 6] for k in range(6)]
                    p.add(verts, faces, 'Clear', angle=80)
    return [p.done()]


def barrel_roll():
    p = Part('barrel_roll')
    with p.both_sides():
        with p.at((0.96, 0.27, -0.62)):
            p.box((0.0, 0.03, 0), (0.12, 0.17, 0.42), 'Coal', bevel=0.03, segs=2)
            for i in range(4):
                p.box((0.062, 0.06, -0.135 + i * 0.09), (0.006, 0.07, 0.045), 'Orange', bevel=0)
            for z in (-0.1, 0.1):  # nozzles look down and out
                with p.at((0.06, -0.05, z), (0, 0, 35)):
                    p.lathe([(0.03, 0.03), (0.04, -0.02), (0.062, -0.08), (0.05, -0.08), (0.02, 0.0), (0, 0.0)], ['Chrome', 'Chrome', 'Chrome', 'Ink', 'Ink'], segs=12)
        # Nobody looks under a taxi, unless it rolls over
        p.limb([(0.24, 0.165, 1.0), (0.3, 0.165, 1.35), (0.62, 0.2, 1.95), (0.65, 0.26, 2.3)], 0.034, 'Iron', segs=6, steps=2)
        for z in (-1.42, 1.42):
            p.limb([(0.06, 0.27, z), (0.72, 0.36, z)], 0.035, 'GunMetal', segs=6)
    p.box((0, 0.178, 0), (1.5, 0.024, 2.0), 'Coal', bevel=0.01)
    for z in (-1.62, 1.62):
        p.box((0, 0.178, z), (0.98, 0.024, 1.16), 'Coal', bevel=0.01)
        p.ball((0, 0.21, 1.42 if z > 0 else -1.42), (0.13, 0.1, 0.13), 'GunMetal', segs=10, rings=6)
    p.box((0, 0.15, 0.86), (0.72, 0.07, 0.26), 'Iron', bevel=0.03, segs=2)
    p.limb([(0, 0.16, -1.42), (0, 0.16, -0.62)], 0.032, 'Iron', segs=6)
    for i, word in enumerate(('THIS', 'SIDE', 'DOWN')):
        p.letters(word, 0.3, 0.012, 'Yellow', (0, 0.162, -0.4 + i * 0.4), rot=(90, 180, 0), bold=0.05)
    return [p.done()]


def flint_tires():
    p = Part('flint_tires')
    with p.both_sides():
        for z in (-0.93, 1.9):
            p.box((0.84, 0.3, z), (0.05, 0.2, 0.04), 'GunMetal', bevel=0.008)
            p.ball((0.86, 0.19, z - 0.015), (0.075, 0.06, 0.055), 'Coal', segs=6, rings=4, angle=12, rot=(20, 30, 15))
            p.ball((0.885, 0.235, z - 0.02), (0.045, 0.035, 0.04), 'Stone', segs=5, rings=4, angle=12, rot=(0, 50, 25))
    wheel = Part('flint_tires__wheel')
    wheel.torus((0.128, 0, 0), 0.3, 0.02, 'GlowOrange', axis='x', segs=24, sides=5)
    for i in range(9):
        a = i * 2 * math.pi / 9
        with wheel.at((0.13, 0.3 * math.sin(a), 0.3 * math.cos(a)), (math.degrees(-a), 0, 0)):
            wheel.extrude([(-0.035, 0), (0.035, 0), (0.02, 0.09)], 0.012, 'GlowYellow' if i % 2 else 'GlowOrange', rot=(0, 90, 0))
    return [p.done(), wheel.done()]


def pinball_bumpers():
    p, lit = Part('pinball_bumpers'), Part('pinball_bumpers__lit')
    for q in (p, lit):
        with q.both_sides():
            for x, z in ((0.92, -2.2), (0.93, 2.3)):
                with q.at((x, 0.4, z)):
                    if q is p:
                        p.cylinder((0, 0.0, 0), 0.1, 0.13, 'Snow', segs=14)
                        p.torus((0, -0.03, 0), 0.115, 0.03, 'Gum', segs=16, sides=6)
                        p.lathe([(0, 0.13), (0.1, 0.12), (0.155, 0.085), (0.16, 0.065), (0.09, 0.06)], ['Red', 'Red', 'Snow', 'Snow'], segs=18)
                        p.extrude(star(5, 0.07, 0.03), 0.012, 'Yellow', (0, 0.13, 0), rot=(-90, 0, 0))
                    else:
                        lit.torus((0, 0.045, 0), 0.125, 0.018, 'GlowYellow', segs=16, sides=5)
                        lit.torus((0, 0.09, 0), 0.158, 0.012, 'GlowRed', segs=16, sides=4)
    return [p.done(), lit.done(pivot=(0, 0.44, 0))]


def wind_up_key():
    p = Part('wind_up_key__key')
    y, z = 0.92, TAIL
    p.cylinder((0, y, z + 0.13), 0.03, 0.3, 'Brass', axis='z', segs=10)
    p.torus((0, y, z + 0.02), 0.05, 0.016, 'Gold', axis='z', segs=14, sides=6)
    p.torus((0, y, z + 0.2), 0.042, 0.014, 'Gold', axis='z', segs=12, sides=5)
    for s in (-1, 1):  # butterfly
        with p.at((s * 0.115, y, z + 0.32), scale=(1.0, 1.15, 1)):
            p.torus((0, 0, 0), 0.085, 0.034, 'Gold', axis='z', segs=16, sides=7, squash=0.8)
    p.cylinder((0, y, z + 0.32), 0.05, 0.07, 'Gold', axis='z', segs=12)
    return [p.done(pivot=(0, y, z))]


# -- roof ----------------------------------------------------------------------------------------


def loud_horn():
    p = Part('loud_horn__horns')
    for x, y, length, r in ((-0.6, 1.535, 0.72, 0.105), (-0.6, 1.72, 0.56, 0.085)):
        z = 0.52
        p.lathe([(0, 0.0), (0.03, 0.0), (0.024, -0.05), (0.028, -length * 0.55), (0.045, -length * 0.8), (r * 0.75, -length * 0.95), (r, -length),
                 (r * 0.97, -length + 0.006), (r * 0.6, -length * 0.93), (0.02, -length * 0.75), (0, -length * 0.75)],
                ['Chrome'] * 7 + ['Coal'] * 3, centre=(x, y, z), axis='z', segs=16)
        p.ball((x, y, z + 0.03), (0.045, 0.045, 0.06), 'Red', segs=10, rings=8)
    for z in (0.35, 0.05):
        p.limb([(-0.57, 1.4, z), (-0.6, 1.5, z), (-0.6, 1.69, z)], 0.014, 'Iron', segs=5)
    return [p.done(pivot=(-0.6, 1.5, 0.3))]


def glass_cannon():
    p = Part('glass_cannon')
    x = 0.58
    side = [(-0.2, 0.0), (0.17, 0.0), (0.12, 0.1), (-0.02, 0.13), (-0.2, 0.06)]
    for dx in (-0.09, 0.09):
        with p.at((0, 1.42, 0.4)):
            side_profile(p, side, 0.022, 'Wood', x=x + dx, bevel=0.004)
        p.cylinder((x + dx * 1.35, 1.5, 0.42), 0.08, 0.025, 'DarkWood', axis='x', segs=14)
        p.cylinder((x + dx * 1.5, 1.5, 0.42), 0.02, 0.03, 'Gold', axis='x', segs=8)
    barrel = Part('glass_cannon__barrel')
    y, z = 1.58, 0.42
    barrel.lathe([(0, 0.24), (0.06, 0.22), (0.09, 0.14), (0.095, 0.05), (0.075, -0.35), (0.085, -0.38), (0.095, -0.42), (0.085, -0.45), (0.05, -0.45), (0.05, -0.1), (0, -0.1)],
                 'Redglass', centre=(x, y, z), axis='z', segs=18)
    barrel.lathe([(0, 0.18), (0.05, 0.14), (0.055, 0.0), (0.02, -0.12), (0, -0.14)], 'GlowPink', centre=(x, y, z), axis='z', segs=12)
    for zz in (0.12, -0.12, -0.34):
        barrel.torus((x, y, z + zz), 0.088 if zz > -0.3 else 0.082, 0.009, 'Gold', axis='z', segs=16, sides=5)
    barrel.ball((x, y, z + 0.27), 0.035, 'Gold', segs=8, rings=6)
    barrel.box((x - 0.045, y + 0.075, z - 0.02), (0.012, 0.012, 0.13), 'Snow', bevel=0, rot=(0, 12, 0))  # a crack
    barrel.box((x - 0.02, y + 0.083, z - 0.1), (0.012, 0.01, 0.1), 'Snow', bevel=0, rot=(0, -35, 0))
    return [p.done(), barrel.done(pivot=(x, y, z))]


def daredevil_license():
    p = Part('daredevil_license')
    with p.both_sides():
        p.limb([(0.42, 1.38, 0.0), (0.52, 1.5, -0.01), (0.55, 1.62, -0.04), (0.47, 1.76, -0.1)], [0.085, 0.07, 0.048, 0.008], 'Red', segs=9, steps=3)
        for i in range(2):
            p.torus((0.48 + i * 0.05, 1.45 + i * 0.075, -0.004), 0.079 - i * 0.012, 0.008, 'DarkRed', segs=12, sides=4)
    tail = Part('daredevil_license__tail')
    tail.limb([(0.3, 1.0, 2.44), (0.42, 0.98, 2.68), (0.66, 1.08, 2.86), (0.72, 1.32, 2.88), (0.58, 1.5, 2.86)], [0.045, 0.04, 0.034, 0.03, 0.026], 'Red', segs=7,
              steps=4)
    tail.extrude([(-0.13, 0), (-0.03, 0.02), (0.03, 0.02), (0.13, 0), (0.0, 0.22)], 0.05, 'Red', (0.545, 1.53, 2.86), rot=(0, 0, 32), bevel=0.012)
    return [p.done(), tail.done(pivot=(0.3, 1.0, 2.44))]


def lone_wolf():
    p = Part('lone_wolf')
    with p.both_sides():
        for mat, grow, dz in (('Wolf', 1.0, 0.0), ('Pink', 0.6, 0.022)):
            outline = [(-0.13 * grow, 0), (0.13 * grow, 0), (0.05 * grow, 0.3 * grow), (0.0, 0.33 * grow)]
            p.extrude(outline, 0.05, mat, (0.4, 1.41 + (0.02 if dz else 0), 0.2 + dz), rot=(-8, -12, -12), bevel=0.014)
    tail = Part('lone_wolf__tail')
    path = [(-0.3, 0.95, 2.44), (-0.33, 0.97, 2.63), (-0.4, 1.1, 2.82), (-0.45, 1.32, 2.91), (-0.43, 1.55, 2.87), (-0.36, 1.76, 2.77)]
    pts, widths = Part.smooth_path([Vector(q) for q in path], [0.045, 0.08, 0.13, 0.15, 0.115, 0.012], 5)
    last = len(pts) - 1

    def tufts(first, end, turns, length, back=False):
        """Pointed locks that stand off the tail all around; `back` lays them towards its root."""
        for i in range(turns):
            k = round(lerp(first, end, i / max(1, turns - 1)))
            along = (pts[min(k + 1, last)] - pts[max(k - 1, 0)]).normalized()
            across = along.cross(Vector((1, 0, 0))).normalized()
            angle = i * 2.4 if not back else i * 2 * math.pi / turns
            out = across * math.cos(angle) + along.cross(across) * math.sin(angle)
            root = pts[k] + out * widths[k] * (0.55 if not back else 0.8)
            tip = root + (along * (-1 if back else 1) + out * (0.75 if not back else 0.06)) * length
            tail.limb([tuple(root), tuple(tip)], [widths[k] * 0.5, 0.008], 'Snow' if back else 'Wolf', segs=6)

    split = round(last * 0.68)
    tail.fuse(lambda: (
        tail.limb([tuple(q) for q in pts[:split + 2]], widths[:split + 2], 'Wolf', segs=10),
        tufts(6, split - 2, 11, 0.13),
    ), 'Wolf', voxel=0.022, smooth=3, tris=620)
    grown = [w * 1.09 + 0.004 for w in widths]
    tail.limb([tuple(q) for q in pts[split:]], grown[split:], 'Snow', segs=10)
    tufts(split, split, 8, 0.13, back=True)
    return [p.done(), tail.done(pivot=(-0.3, 0.95, 2.44))]


def barn_door(p, y, z, width, depth, lean):
    """A real barn door, braces and hinges included, flying as a wing."""
    planks = 5
    with p.at((0, y, z), (lean, 0, 0)):
        for i in range(planks):
            t = -depth / 2 + depth * (i + 0.5) / planks
            p.box((0, 0, t), (width, 0.035, depth / planks - 0.008), 'Red' if i % 2 else 'DarkRed', bevel=0.005)
        for side in (1, -1):
            yy = side * 0.026
            for zz in (-depth / 2 + 0.03, depth / 2 - 0.03):
                p.box((0, yy, zz), (width, 0.018, 0.05), 'Snow', bevel=0.003)
            for s in (-1, 1):
                p.box((s * (width / 2 - 0.03), yy, 0), (0.055, 0.018, depth), 'Snow', bevel=0.003)
                length = math.hypot(width / 2 - 0.05, depth - 0.1)
                angle = math.degrees(math.atan2(depth - 0.1, width / 2 - 0.05))
                p.box((s * width / 4, yy, 0), (length, 0.018, 0.045), 'Snow', bevel=0.003, rot=(0, s * angle, 0))
            p.box((0, yy, 0), (0.05, 0.018, depth), 'Snow', bevel=0.003)
        for s in (-1, 1):  # hinges
            p.box((s * width * 0.36, 0.04, -depth / 2 + 0.08), (0.05, 0.012, 0.16), 'Coal', bevel=0.003)
            p.cylinder((s * width * 0.36, 0.04, -depth / 2 - 0.005), 0.018, 0.07, 'Coal', axis='x', segs=8)


def barn_door_spoiler():
    p = Part('barn_door_spoiler')
    barn_door(p, 1.7, 2.32, 1.72, 0.5, 14)
    with p.both_sides():
        side = [(-2.3, 1.09), (-2.12, 1.09), (-2.2, 1.4), (-2.24, 1.7), (-2.4, 1.66), (-2.33, 1.4)]
        side_profile(p, side, 0.035, 'Coal', x=0.66, bevel=0.006)
    two = Part('barn_door_spoiler__2')
    barn_door(two, 2.05, 2.4, 1.6, 0.46, 20)
    with two.both_sides():
        two.box((0.66, 1.88, 2.34), (0.035, 0.36, 0.14), 'Coal', bevel=0.006, rot=(12, 0, 0))
    three = Part('barn_door_spoiler__3')
    barn_door(three, 2.38, 2.5, 1.46, 0.42, 26)
    with three.both_sides():
        three.box((0.62, 2.22, 2.44), (0.035, 0.34, 0.13), 'Coal', bevel=0.006, rot=(14, 0, 0))
    # Weather vane
    three.cylinder((0, 2.58, 2.46), 0.011, 0.36, 'Coal', segs=6)
    three.limb([(0, 2.6, 2.26), (0, 2.6, 2.66)], 0.009, 'Coal', segs=5)
    rooster = [(-0.17, 0.14), (-0.13, 0.04), (-0.05, 0.0), (0.05, 0.0), (0.1, 0.06), (0.11, 0.13), (0.15, 0.15), (0.115, 0.175), (0.09, 0.22), (0.06, 0.2),
               (0.05, 0.12), (-0.03, 0.1), (-0.08, 0.17), (-0.13, 0.22)]
    three.extrude(rooster, 0.02, 'Gold', (0, 2.72, 2.46), rot=(0, 90, 0), bevel=0.004)
    return [p.done(), two.done(), three.done()]


def roll_cage():
    p = Part('roll_cage')
    r = 0.03
    with p.both_sides():
        p.limb([(0.8, 0.98, -0.98), (0.755, 1.2, -0.52), (0.69, 1.47, -0.1), (0.68, 1.5, 0.5), (0.69, 1.47, 1.35), (0.74, 1.3, 1.72), (0.76, 1.1, 2.2)], r, 'Chrome', segs=7,
               steps=2)
        p.limb([(0.69, 1.485, 0.68), (0.8, 1.2, 0.7), (0.93, 0.92, 0.72)], r * 0.9, 'Chrome', segs=6, steps=2)
        p.limb([(0.7, 1.485, -0.02), (0.7, 1.5, 0.56)], r * 1.75, 'Orange', segs=8)
        p.limb([(0.7, 1.5, 0.8), (0.7, 1.48, 1.3)], r * 1.75, 'Orange', segs=8)
        for y, z in ((0.98, -0.98), (1.1, 2.2)):
            p.cylinder((0.785, y - 0.01, z), 0.06, 0.02, 'GunMetal', segs=10)
    p.limb([(-0.69, 1.475, -0.08), (0, 1.54, -0.1), (0.69, 1.475, -0.08)], r, 'Chrome', segs=7, steps=3)
    p.limb([(-0.69, 1.475, 1.33), (0, 1.53, 1.36), (0.69, 1.475, 1.33)], r, 'Chrome', segs=7, steps=3)
    p.limb([(-0.69, 1.46, 1.36), (0.75, 1.16, 2.1)], r * 0.8, 'Chrome', segs=6)
    p.limb([(0.69, 1.46, 1.36), (-0.75, 1.16, 2.1)], r * 0.8, 'Chrome', segs=6)
    return [p.done()]


def midas_meter():
    p = Part('midas_meter__crown')
    y, r = 1.655, 0.17
    n = fine(8) * 2
    verts, faces = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        spike = i % 2 == 0
        for rr, yy in ((r, 0.0), (r * 1.02, 0.07), (r * (1.22 if spike else 1.08), 0.2 if spike else 0.1)):
            verts.append((rr * math.cos(a), y + yy, rr * math.sin(a)))
    for i in range(n):
        j = (i + 1) % n
        for k in range(2):
            faces.append([i * 3 + k, i * 3 + k + 1, j * 3 + k + 1, j * 3 + k])
    base = len(verts)
    verts += [(x * 0.93, yy, z * 0.93) for x, yy, z in verts]
    outer = list(faces)
    faces += [[base + i for i in reversed(f)] for f in outer]
    p.add(verts, faces, 'Gold', angle=30, fix_normals=False)
    p.torus((0, y + 0.015, 0), r, 0.02, 'Gold', segs=20, sides=6)
    p.ball((0, y + 0.05, 0), (r * 0.9, 0.09, r * 0.9), 'DarkRed', segs=12, rings=6, bottom=0)
    for i in range(0, n, 2):
        a = 2 * math.pi * i / n
        p.ball((r * 1.22 * math.cos(a), y + 0.215, r * 1.22 * math.sin(a)), 0.022, 'Gold', segs=6, rings=5)
        p.ball((r * 1.03 * math.cos(a), y + 0.055, r * 1.03 * math.sin(a)), 0.02, ('GlowRed', 'GlowCyan', 'GlowGreen')[(i // 2) % 3], segs=6, rings=4, angle=15)
    return [p.done(pivot=(0, y, 0))]


def stunt_show():
    p = Part('stunt_show')
    with p.both_sides():
        line = [(0.66, 1.47, -0.12), (0.7, 1.4, 0.28), (0.69, 1.46, 0.66), (0.7, 1.39, 1.04), (0.68, 1.45, 1.42), (0.74, 1.27, 1.8), (0.76, 1.14, 2.25)]
        pts, _ = Part.smooth_path([Vector(q) for q in line], [0] * len(line), 3)
        p.limb([tuple(q) for q in pts], 0.008, 'Snow', segs=4)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            m = (a + b) / 2
            verts = [tuple(a.lerp(b, 0.08)), tuple(a.lerp(b, 0.92)), (m.x + 0.05, m.y - 0.15, m.z)]
            p.add(verts + verts, [[0, 1, 2], [5, 4, 3]], RAINBOW[i % 6], angle=5)
    return [p.done(shade=0.3)]


def roof_billboard():
    p = Part('roof_billboard')
    y, z = 1.98, 0.42
    with p.both_sides():
        p.limb([(0.52, 1.42, z - 0.16), (0.63, 1.72, z), (0.65, y, z)], 0.02, 'GunMetal', segs=6)
        p.limb([(0.52, 1.42, z + 0.16), (0.63, 1.72, z)], 0.018, 'GunMetal', segs=6)
        p.cylinder((0.65, y, z), 0.05, 0.05, 'Coal', axis='x', segs=12)
    prism = Part('roof_billboard__prism')
    side, half = 0.5, 0.58
    out = side / (2 * math.sqrt(3))
    ads = (('KEBAB 24H', 'Red', 'Yellow'), ('SKUP AUT', 'Navy', 'Snow'), ('OPONY', 'Taxi', 'Ink'))
    for i, (text, back, ink) in enumerate(ads):
        with prism.at((0, y, z), (-120 * i, 0, 0)):
            prism.box((0, 0, out - 0.012), (2 * half, side - 0.04, 0.024), back, bevel=0)
            prism.box((0, 0, out + 0.002), (2 * half - 0.05, side - 0.09, 0.004), ink, bevel=0)
            prism.box((0, 0, out + 0.005), (2 * half - 0.075, side - 0.115, 0.006), back, bevel=0)
            if i == 0:
                prism.letters(text, 0.13, 0.012, ink, (0.12, 0.02, out + 0.012), bold=0.05)
                prism.cylinder((-0.42, 0.03, out + 0.014), 0.05, 0.02, 'Leather', axis='z', segs=10)
                prism.cone((-0.42, 0.0, out + 0.012), 0.03, 0.07, 0.2, 'Fur', segs=8)
                prism.cylinder((-0.42, 0.0, out + 0.02), 0.008, 0.3, 'Chrome', segs=5)
            elif i == 1:
                prism.letters(text, 0.15, 0.012, ink, (0, 0.05, out + 0.012), bold=0.05)
                prism.letters('GOTOWKA', 0.065, 0.012, 'Yellow', (0, -0.11, out + 0.012), bold=0.04)
            else:
                prism.letters(text, 0.16, 0.012, ink, (0.14, 0.0, out + 0.012), bold=0.06)
                prism.torus((-0.38, 0, out + 0.012), 0.095, 0.035, 'Gum', axis='z', segs=16, sides=6, squash=0.5)
                prism.cylinder((-0.38, 0, out + 0.01), 0.06, 0.012, 'Silver', axis='z', segs=12)
    for s in (-1, 1):
        tri = [(side / math.sqrt(3) * math.sin(math.radians(120 * k + 60)), side / math.sqrt(3) * math.cos(math.radians(120 * k + 60))) for k in range(3)]
        prism.extrude([(a, b) for a, b in tri], 0.03, 'Coal', (s * half, y, z), rot=(0, 90, 0), bevel=0.004)
    two = Part('roof_billboard__2')
    for x in (-0.4, 0.0, 0.4):
        two.limb([(x, y - 0.32, z + 0.02), (x, y - 0.36, z + 0.3), (x, y - 0.28, z + 0.42)], 0.01, 'Chrome', segs=5, steps=2)
        with two.at((x, y - 0.25, z + 0.42), (-40, 0, 0)):
            two.lathe([(0, 0.05), (0.03, 0.045), (0.055, -0.01), (0.045, -0.01), (0, 0.01)], ['Coal', 'Coal', 'Coal', 'GlowYellow'], axis='z', segs=10)
    two.limb([(-0.62, y - 0.32, z), (0.62, y - 0.32, z)], 0.014, 'Chrome', segs=5)
    three = Part('roof_billboard__3')
    with three.both_sides():
        three.limb([(0.66, y - 0.3, z + 0.0), (0.7, y, z), (0.66, y + 0.36, z), (0.55, y + 0.42, z)], 0.018, 'GlowPink', segs=6, steps=3)
        three.extrude(star(5, 0.12, 0.05), 0.03, 'GlowYellow', (0.66, y + 0.47, z), bevel=0.006)
    three.limb([(-0.55, y + 0.42, z), (0.55, y + 0.42, z)], 0.018, 'GlowCyan', segs=6)
    return [p.done(), prism.done(pivot=(0, y, z)), two.done(), three.done()]


def foam_finger():
    parts = []
    for name, s, mat in (('foam_finger__hand', 1, 'Blue'), ('foam_finger__2__hand', -1, 'Red')):
        p = Part(name)
        base = (s * 0.66, 1.16, 1.5)
        with p.at(base, (8, 0, -s * 12)):
            p.fuse(lambda: (
                p.box((0, 0.22, 0), (0.24, 0.24, 0.09), mat, bevel=0.03, segs=2),
                p.box((0, 0.05, 0), (0.17, 0.16, 0.08), mat, bevel=0.02),
                p.limb([(-s * 0.06, 0.3, 0), (-s * 0.06, 0.62, 0)], 0.052, mat, segs=10),
                p.limb([(s * 0.03, 0.3, 0.02), (s * 0.03, 0.345, 0.02)], 0.05, mat, segs=8),
                p.limb([(s * 0.095, 0.28, 0.02), (s * 0.095, 0.315, 0.02)], 0.045, mat, segs=8),
                p.limb([(-s * 0.1, 0.17, 0), (-s * 0.19, 0.27, 0), (-s * 0.19, 0.33, 0)], [0.05, 0.047, 0.04], mat, segs=8, steps=2),
            ), mat, voxel=0.018, smooth=2, tris=360)
            for turn in (0, 180):
                with p.at((0, 0.2, 0), (0, turn, 0)):
                    p.letters('#1', 0.13, 0.012, 'Snow', (0, 0, 0.05), bold=0.05)
        parts.append(p.done(pivot=base))
    return parts


def cb_radio():
    parts = []
    for name, base, height, mat in (('cb_radio__whip', (0.74, 1.02, 1.95), 1.35, 'Orange'), ('cb_radio__2__whip', (0.84, 0.97, -0.98), 1.1, 'Lime')):
        p = Part(name)
        x, y, z = base
        p.cylinder((x, y + 0.01, z), 0.045, 0.05, 'Coal', segs=10, bevel=0.01)
        p.spring((x, y + 0.03, z), (x, y + 0.14, z), 0.018, 0.006, 6, 'Chrome', per_turn=7, segs=4)
        p.cylinder((x, y + 0.23, z), 0.021, 0.16, 'Ink', segs=8, bevel=0.004)
        p.limb([(x, y + 0.14, z), (x, y + height, z)], [0.008, 0.005], 'Chrome', segs=5)
        p.ball((x, y + height, z), 0.055, mat, segs=10, rings=8)
        for s in (-1, 1):
            p.ball((x + s * 0.02, y + height + 0.012, z + 0.048), 0.009, 'Ink', segs=5, rings=4)
        parts.append(p.done(pivot=base))
    return parts


def lucky_charm():
    base = (-0.74, 1.02, 1.95)
    x, y, z = base
    p = Part('lucky_charm__clover')
    p.cylinder((x, y + 0.01, z), 0.04, 0.04, 'Gold', segs=10, bevel=0.008)
    p.limb([(x, y + 0.02, z), (x + 0.02, y + 0.3, z + 0.01), (x, y + 0.6, z)], [0.011, 0.01, 0.009], 'DarkGreen', segs=6, steps=3)
    for i in range(4):
        with p.at((x, y + 0.66, z), (0, 0, 45 + i * 90)):
            for s in (-1, 1):
                p.ball((s * 0.034, 0.105, 0), (0.05, 0.052, 0.018), 'Green', segs=9, rings=6)
            p.extrude([(-0.078, 0.088), (0.078, 0.088), (0, 0.0)], 0.03, 'Green', bevel=0.006)
            p.limb([(0, 0.02, 0.017), (0, 0.105, 0.019)], 0.005, 'Lime', segs=4)
    p.ball((x, y + 0.66, z), 0.022, 'Gold', segs=7, rings=5)
    # Horseshoe on the stem
    p.torus((x, y + 0.36, z + 0.02), 0.075, 0.017, 'Gold', axis='z', segs=16, sides=5, a0=-240, a1=60, squash=0.7)
    return [p.done(pivot=base)]


def windsock():
    p = Part('windsock')
    x, z = -0.55, 1.42
    p.limb([(x, 1.38, z), (x, 2.08, z)], 0.015, 'Snow', segs=6)
    p.ball((x, 2.1, z), 0.026, 'Gold', segs=7, rings=5)
    sock = Part('windsock__sock')
    y = 1.99
    n, rings_ = fine(10), 10
    verts, faces, mats = [], [], []
    for i in range(rings_ + 1):
        t = i / rings_
        r = lerp(0.115, 0.05, t)
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append((x + r * math.cos(a), y + r * math.sin(a) - 0.05 * t * t, z + 0.04 + 0.78 * t))
    for i in range(rings_):
        for k in range(n):
            j = (k + 1) % n
            faces.append([i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k])
            mats.append('Snow' if (i // 2) % 2 else 'Orange')
    base = len(verts)
    verts += [(x + (vx - x) * 0.94, y + (vy - y) * 0.94, vz) for vx, vy, vz in verts]
    faces += [[base + q for q in reversed(f)] for f in faces]
    sock.add(verts, faces, mats + mats, angle=60, fix_normals=False)
    sock.torus((x, y, z + 0.04), 0.115, 0.01, 'Chrome', axis='z', segs=14, sides=4)
    return [p.done(), sock.done(pivot=(x, y, z))]


def vampire_cab():
    parts = []
    for name, s in (('l', -1), ('r', 1)):
        p = Part(f'vampire_cab__wing_{name}')
        root = Vector((s * 0.62, 1.34, 0.8))
        tips = [(0.95, 0.42), (1.02, 0.08), (0.82, -0.2), (0.5, -0.3)]  # ends of the finger bones, seen from behind
        wrist = (0.42, 0.42)
        outline = [(0, 0.05), wrist]
        for i, tip in enumerate(tips):
            outline.append(tip)
            if i < len(tips) - 1:
                n = tips[i + 1]
                outline.append((lerp(tip[0], n[0], 0.5) * 0.86, lerp(tip[1], n[1], 0.5) + 0.03))
        outline += [(0.24, -0.16), (0, -0.12)]

        def place(u, v, w=0.0):
            return (root.x + s * u, root.y + v, root.z + w + 0.18 * u)

        front = [place(u, v) for u, v in outline]
        # A fan of triangles from the wrist keeps the hollow edge tidy
        c = place(0.3, 0.2)
        verts = [c] + front
        faces = [[0, i + 1, (i + 1) % len(front) + 1] for i in range(len(front))]
        for back in (0, 1):
            p.add([(x, y, z + back * 0.012) for x, y, z in verts], [f if (s > 0) != bool(back) else f[::-1] for f in faces], 'DarkPurple', angle=20)
        for tip in tips:
            p.limb([place(*wrist), place((wrist[0] + tip[0]) / 2 + 0.03, (wrist[1] + tip[1]) / 2 + 0.05), place(*tip)], [0.024, 0.018, 0.006], 'Ink', segs=5, steps=2)
        p.limb([place(0, 0.03), place(0.2, 0.2), place(*wrist)], [0.035, 0.03, 0.028], 'Ink', segs=6, steps=2)
        p.cone(place(wrist[0] - 0.01, wrist[1] + 0.05), 0.02, 0.003, 0.09, 'Bone', segs=6)
        parts.append(p.done(pivot=tuple(root)))
    return parts


def borrowed_siren():
    p = Part('borrowed_siren')
    x, y, z = -0.46, 1.44, 0.42
    p.cylinder((x, y + 0.015, z), 0.1, 0.05, 'Coal', segs=14, bevel=0.01)
    p.torus((x, y + 0.045, z), 0.085, 0.01, 'Chrome', segs=14, sides=5)
    p.ball((x, y + 0.045, z), (0.082, 0.13, 0.082), 'Azure', segs=14, rings=8, bottom=0)
    p.limb([(x + 0.08, y, z + 0.05), (x + 0.1, y - 0.03, z + 0.2), (x - 0.05, y - 0.06, z + 0.3)], 0.008, 'Ink', segs=4, steps=3)
    lamp = Part('borrowed_siren__lamp')
    lamp.cylinder((x, y + 0.1, z), 0.03, 0.09, 'GlowBlue', segs=8)
    lamp.extrude(disc(0.045, 12), 0.012, 'GlowWhite', (x, y + 0.1, z + 0.032))
    return [p.done(), lamp.done(pivot=(x, y + 0.1, z))]


# -- tail ----------------------------------------------------------------------------------------


def on_rear_glass(p, x, along):
    """Lies flat on the rear window; along = 0 at its upper edge, 1 at the lower one."""
    y, z = lerp(1.4, 1.09, along), lerp(1.41, 2.07, along)
    return p.at((x, y + 0.014, z + 0.007), (-64.8, 0, 0))


def duck_squad():
    p = Part('duck_squad')
    with on_rear_glass(p, 0.36, 0.5):
        with p.at(rot=(0, 0, 45)):
            p.extrude(rounded(0.27, 0.27, 0.03), 0.016, 'Ink', bevel=0.003)
            p.extrude(rounded(0.24, 0.24, 0.024), 0.014, 'Yellow', (0, 0, 0.006))
        p.letters('DUCKS', 0.05, 0.008, 'Ink', (0, 0.07, 0.018), bold=0.04)
        p.letters('ON BOARD', 0.026, 0.008, 'Ink', (0, 0.025, 0.018), bold=0.04)
        body = [(0.1, 0.05), (0.03, 0.03), (-0.05, 0.035), (-0.09, 0.07), (-0.07, 0.0), (0.0, -0.03), (0.06, -0.015), (0.08, 0.02)]
        p.extrude([(x * 0.7, y * 0.7) for x, y in body], 0.008, 'Orange', (0, -0.075, 0.018))
    return [p.done()]


def golden_ticket():
    p = Part('golden_ticket')
    with on_rear_glass(p, -0.36, 0.45), p.at(rot=(0, 0, 10)):
        w, h, r = 0.34, 0.19, 0.03
        outline = [(w / 2, -h / 2), (w / 2, -r), *[(w / 2 - r * math.sin(math.radians(a)), -r * math.cos(math.radians(a))) for a in (45, 90, 135)], (w / 2, r), (w / 2, h / 2),
                   (-w / 2, h / 2), (-w / 2, r), *[(-w / 2 + r * math.sin(math.radians(a)), r * math.cos(math.radians(a))) for a in (45, 90, 135)], (-w / 2, -r), (-w / 2, -h / 2)]
        p.extrude(outline, 0.018, 'Gold', bevel=0.004)
        p.extrude([(x * 0.84, y * 0.78) for x, y in rounded(w, h, 0.02)], 0.01, 'OldGold', (0, 0, 0.008))
        p.extrude(star(5, 0.05, 0.021), 0.012, 'GlowYellow', (-0.075, 0.0, 0.016))
        p.letters('VIP', 0.066, 0.01, 'Red', (0.055, 0, 0.016), bold=0.05)
    return [p.done()]


def mini_raxi():
    p = Part('mini_raxi__sign')
    with on_rear_glass(p, 0, 0.72):
        p.extrude(rounded(0.3, 0.15, 0.03), 0.016, 'Snow', bevel=0.004)
        p.extrude(rounded(0.275, 0.125, 0.024), 0.012, 'Taxi', (0, 0, 0.006))
        p.letters('RAXI JR.', 0.045, 0.008, 'Ink', (0, 0.022, 0.016), bold=0.04)
        for i in range(12):
            for k in range(2):
                if (i + k) % 2:
                    p.box((-0.11 + i * 0.02, -0.03 - k * 0.018, 0.014), (0.02, 0.018, 0.006), 'Ink', bevel=0)
    return [p.done(pivot=(0, 1.17, 1.88))]


def five_star_rating():
    p = Part('five_star_rating')
    y, z = 1.54, 1.44
    p.box((0, 1.45, z), (0.98, 0.035, 0.06), 'Coal', bevel=0.01)
    for s in (-1, 1):
        p.cylinder((s * 0.4, 1.42, z), 0.016, 0.06, 'Chrome', segs=6)
    parts = []
    for i in range(5):
        x = -0.38 + i * 0.19
        p.extrude(star(5, 0.088, 0.04), 0.035, 'DarkGrey', (x, y, z), bevel=0.006)
        lit = Part(f'five_star_rating__star{i + 1}')
        lit.extrude(star(5, 0.092, 0.042), 0.05, 'GlowYellow', (x, y, z), bevel=0.01)
        parts.append(lit.done(pivot=(x, y, z)))
    return [p.done(), *parts]


def fuzzy_dice():
    parts = []
    pips = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)], 5: [(-1, -1), (1, 1), (-1, 1), (1, -1), (0, 0)],
            6: [(-1, -1), (1, 1), (-1, 1), (1, -1), (-1, 0), (1, 0)]}
    for name, x, drop, mat, turn in (('l', -0.13, 0.24, 'HotPink', 18), ('r', 0.13, 0.17, 'Snow', -24)):
        p = Part(f'fuzzy_dice__{name}')
        top = (x * 0.5, 0.5, 2.6)
        p.limb([top, (x, 0.5 - drop + 0.08, 2.6)], 0.006, 'Snow', segs=4)
        with p.at((x, 0.5 - drop, 2.6), (12, turn, 14)):
            size = 0.082
            p.fuse(lambda: p.box((0, 0, 0), (size * 2, size * 2, size * 2), mat, bevel=0.024, segs=2), mat, voxel=0.013, smooth=3, tris=220)
            for number, rot in ((5, (0, 0, 0)), (2, (0, 180, 0)), (3, (0, 90, 0)), (4, (0, 270, 0)), (6, (-90, 0, 0)), (1, (90, 0, 0))):
                with p.at(rot=rot):
                    for u, v in pips[number]:
                        p.ball((u * 0.038, v * 0.038, size * 0.97), (0.0165, 0.0165, 0.008), 'Ink' if mat == 'Snow' else 'Snow', segs=7, rings=4)
        parts.append(p.done(pivot=top))
    return parts


def nitro_tank():
    p = Part('nitro_tank')
    y, z = 0.57, 2.64
    for s in (-1, 1):
        with p.at((s * 0.29, y, z), (0, 0, -s * 90)):
            p.lathe([(0, -0.25), (0.05, -0.245), (0.088, -0.2), (0.09, 0.13), (0.075, 0.19), (0.035, 0.22), (0.03, 0.24), (0, 0.24)],
                    ['BlueMetal'] * 5 + ['Brass'] * 2, segs=16)
            for t in (-0.12, 0.06):
                p.torus((0, t, 0), 0.092, 0.01, 'Chrome', segs=16, sides=5)
        p.limb([(s * 0.03, y, z), (s * 0.05, y, z)], 0.03, 'Brass', segs=8, ends=False)
    p.letters('N2O', 0.085, 0.01, 'Snow', (-0.27, y, z + 0.091), bold=0.05)
    p.letters('N2O', 0.085, 0.01, 'Snow', (0.31, y, z + 0.091), bold=0.05)
    p.cylinder((0, y, z), 0.035, 0.08, 'Brass', axis='z', segs=8)
    p.cylinder((0, y, z + 0.055), 0.05, 0.02, 'Red', axis='z', segs=12)
    for s in (-1, 1):
        p.limb([(0, y - 0.03, z), (s * 0.2, y - 0.15, z - 0.02), (s * 0.55, 0.36, z - 0.12)], 0.013, 'Chrome', segs=5, steps=4)
        p.box((s * 0.42, y - 0.05, z - 0.12), (0.05, 0.05, 0.16), 'GunMetal', bevel=0.006)
        p.box((s * 0.15, y - 0.05, z - 0.12), (0.05, 0.05, 0.16), 'GunMetal', bevel=0.006)
    return [p.done()]


def drag_chute():
    p = Part('drag_chute')
    c = (-0.4, 0.36, 2.62)
    p.cylinder(c, 0.092, 0.22, 'Green', axis='z', segs=14, bevel=0.02)
    p.torus((c[0], c[1], c[2] + 0.06), 0.093, 0.01, 'Straw', axis='z', segs=14, sides=4)
    p.torus((c[0], c[1], c[2] - 0.05), 0.093, 0.01, 'Straw', axis='z', segs=14, sides=4)
    p.torus((c[0], c[1] - 0.05, c[2] + 0.13), 0.03, 0.008, 'Red', axis='x', segs=10, sides=4)
    canopy = Part('drag_chute__canopy')
    # Opens towards the car: mouth at +1.3 m, crown at +1.9 m behind the hitch
    n, rings_, r = 16, fine(4), 0.62
    y0, z0 = 0.5, TAIL + 0.15
    verts, faces, mats = [], [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        belly = 1.0 if i % 2 else 1.06
        for k in range(rings_ + 1):
            t = math.pi / 2 * (0.12 + 0.88 * k / rings_)
            verts.append((r * math.sin(t) * math.cos(a) * belly, y0 + 0.14 + r * math.sin(t) * math.sin(a) * belly, z0 + 1.3 + 0.55 * math.cos(t)))
    for i in range(n):
        j = (i + 1) % n
        for k in range(rings_):
            a, b = i * (rings_ + 1) + k, j * (rings_ + 1) + k
            faces.append([a, b, b + 1, a + 1])
            mats.append('Taxi' if (i // 2) % 2 else 'Ink')
    base = len(verts)
    verts += [(x * 0.98, y0 + 0.14 + (y - y0 - 0.14) * 0.98, z - 0.012) for x, y, z in verts]
    faces += [[base + q for q in reversed(f)] for f in faces]
    canopy.add(verts, faces, mats + mats, angle=30, fix_normals=False)
    for i in range(0, n, 2):
        a = 2 * math.pi * i / n
        canopy.limb([(0, y0, z0), (r * math.cos(a), y0 + 0.14 + r * math.sin(a), z0 + 1.3)], 0.006, 'Paper', segs=3, ends=False)
    return [p.done(), canopy.done(pivot=(0, y0, z0), reach=0.5, shade=0.4)]


def rocket_booster():
    p = Part('rocket_booster')
    y = 1.36
    p.lathe([(0, 1.62), (0.06, 1.66), (0.13, 1.76), (0.185, 1.92), (0.2, 2.05), (0.2, 2.66), (0.17, 2.76), (0, 2.76)],
            ['Red', 'Red', 'Red', 'Red', 'Snow', 'Snow', 'GunMetal'], centre=(0, y, 0), axis='z', segs=20)
    for z, mat in ((2.12, 'Red'), (2.55, 'Red'), (2.6, 'Red')):
        p.torus((0, y, z), 0.2, 0.012, mat, axis='z', segs=20, sides=5)
    for k in range(10):  # chequered band
        a0 = 2 * math.pi * k / 10
        for row in range(2):
            if (k + row) % 2:
                a = a0 + math.pi / 10
                with p.at((0, y, 2.29 + row * 0.07), (0, 0, math.degrees(a))):
                    p.box((0.201, 0, 0), (0.012, 0.126, 0.07), 'Ink', bevel=0)
    p.lathe([(0.1, 2.76), (0.12, 2.8), (0.17, 2.98), (0.16, 2.98), (0.09, 2.82), (0, 2.8)], ['Chrome', 'Chrome', 'Chrome', 'Ink', 'GlowOrange'], centre=(0, y, 0), axis='z',
            segs=18)
    for turn in (35, 145, 270):
        with p.at((0, y, 0), (0, 0, turn)):
            verts = [(0.19, 0.012, 2.35), (0.19, 0.012, 2.72), (0.42, 0.012, 2.9), (0.42, 0.012, 2.72)]
            verts += [(x, -yy, z) for x, yy, z in verts]
            if turn != 270:
                p.add(verts, [[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], 'Red', angle=20, fix_normals=True)
    p.ball((0, y + 0.17, 1.97), (0.06, 0.05, 0.07), 'Azure', segs=10, rings=6)
    for z in (2.02, 2.34):
        for s in (-1, 1):
            p.limb([(s * 0.16, 1.1, z), (s * 0.13, y - 0.13, z)], 0.024, 'GunMetal', segs=6)
        p.torus((0, y, z), 0.205, 0.014, 'Coal', axis='z', segs=18, sides=4)
    return [p.done()]


def monster_raxi():
    p = Part('monster_raxi')
    with p.both_sides():
        p.limb([(0.83, 0.92, 1.72), (0.86, 1.2, 1.72), (0.86, 1.78, 1.74)], 0.052, 'Chrome', segs=10, steps=2, ends=False)
        p.limb([(0.86, 1.75, 1.74), (0.87, 1.86, 1.79)], [0.05, 0.06], 'Chrome', segs=10, ends=False)
        p.cylinder((0.86, 1.4, 1.73), 0.068, 0.36, 'Iron', segs=12)
        for i in range(5):
            p.box((0.86, 1.27 + i * 0.065, 1.795), (0.05, 0.025, 0.02), 'Ink', bevel=0)
        for y in (1.1, 1.66):
            p.torus((0.86, y, 1.73), 0.056, 0.012, 'Red', segs=12, sides=5)
        p.box((0.92, 0.16, 0.02), (0.14, 0.03, 1.6), 'Chrome', bevel=0.01)  # step to climb in
        for z in (-0.65, 0.68):
            p.limb([(0.92, 0.16, z), (0.86, 0.3, z)], 0.018, 'Chrome', segs=6)
    wheel = Part('monster_raxi__wheel')
    r, half = 0.72, 0.3
    wheel.lathe([(0.36, -half + 0.05), (0.42, -half), (0.62, -half), (0.68, -half + 0.05), (0.7, -half * 0.5), (0.7, half * 0.5), (0.68, half - 0.05), (0.62, half),
                 (0.42, half), (0.36, half - 0.05), (0.33, half - 0.12)], 'Gum', axis='x', segs=26)
    for i in range(16):  # lugs
        for s in (-1, 1):
            with wheel.at(rot=(i * 22.5 + (11 if s > 0 else 0), 0, 0)):
                wheel.box((s * half * 0.5, r + 0.015, 0), (half * 0.95, 0.09, 0.11), 'Coal', bevel=0.012, rot=(0, s * 24, 0))
    wheel.lathe([(0, half - 0.03), (0.09, half - 0.03), (0.1, half - 0.08), (0.27, half - 0.14), (0.33, half - 0.06), (0.355, half - 0.05), (0.355, -half + 0.06), (0, -half + 0.06)],
                ['Chrome', 'Chrome', 'RedMetal', 'RedMetal', 'Chrome', 'Chrome', 'GunMetal'], axis='x', segs=24)
    for i in range(8):
        a = i * math.pi / 4
        wheel.ball((half - 0.1, 0.19 * math.cos(a), 0.19 * math.sin(a)), 0.026, 'Chrome', segs=6, rings=4)
        with wheel.at(rot=(i * 45 + 22, 0, 0)):
            wheel.box((half - 0.11, 0.2, 0), (0.03, 0.15, 0.045), 'Chrome', bevel=0.006)
    return [p.done(), wheel.done(reach=0.25)]


# -- wheels --------------------------------------------------------------------------------------


def sticky_tires():
    """Fits over the tyre (radius 0.36, 0.235 wide); the game widens it with every copy."""
    wheel = Part('sticky_tires__wheel')
    h = 0.15
    wheel.lathe([(0.28, -h + 0.02), (0.34, -h), (0.366, -h + 0.03), (0.368, h - 0.03), (0.34, h), (0.285, h - 0.008), (0.28, h - 0.02)], 'Gum', axis='x', segs=24)
    for i in range(12):  # chewing gum instead of tread
        for s in (-1, 1):
            with wheel.at(rot=(i * 30 + (15 if s > 0 else 0), 0, 0)):
                wheel.ball((s * h * 0.45, 0.366, 0), (h * 0.5, 0.026, 0.055), 'HotPink', segs=7, rings=5)
    wheel.torus((h - 0.004, 0, 0), 0.315, 0.013, 'HotPink', axis='x', segs=24, sides=5)
    return [wheel.done()]


def rainbow_tires():
    wheel = Part('rainbow_tires__wheel')
    colours = ('GlowRed', 'GlowOrange', 'GlowYellow', 'GlowGreen', 'GlowCyan', 'GlowPurple')
    n = fine(4)
    for i, mat in enumerate(colours):
        a0, a1 = i * 60, (i + 1) * 60
        for r0, r1, x in ((0.285, 0.345, 0.125), (0.345, 0.371, 0.115)):
            verts, faces = [], []
            for k in range(n + 1):
                a = math.radians(lerp(a0, a1, k / n))
                verts += [(x, r0 * math.cos(a), r0 * math.sin(a)), (x - (0.02 if r1 > 0.35 else 0), r1 * math.cos(a), r1 * math.sin(a))]
            for k in range(n):
                faces.append([2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2])
            wheel.add(verts, faces, mat, angle=5)
        verts, faces = [], []
        for k in range(n + 1):  # tread
            a = math.radians(lerp(a0, a1, k / n))
            verts += [(-0.1, 0.371 * math.cos(a), 0.371 * math.sin(a)), (0.095, 0.371 * math.cos(a), 0.371 * math.sin(a))]
        for k in range(n):
            faces.append([2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1])
        wheel.add(verts, faces, mat, angle=5)
    return [wheel.done()]


def hydraulics():
    p = Part('hydraulics')
    with p.both_sides():
        for z, y in ((-WHEEL_Z, 0.9), (WHEEL_Z, 0.98)):
            hit, _ = p.cast('taxi', (0.7, 1.6, z), (0, -1, 0))
            y = hit.y
            p.cylinder((0.7, y + 0.005, z), 0.095, 0.03, 'GunMetal', segs=14, bevel=0.006)
            p.cylinder((0.7, y + 0.05, z), 0.062, 0.09, 'Chrome', segs=14, bevel=0.01)
            p.cylinder((0.7, y + 0.105, z), 0.03, 0.05, 'Gold', segs=10)
            p.limb([(0.7, y + 0.06, z + 0.06), (0.66, y + 0.09, z + 0.16), (0.6, y + 0.0, z + 0.26)], 0.013, 'Red', segs=5, steps=3)
    # One metre of ram: from the wheel at the origin up into the body
    ram = Part('hydraulics__ram')
    ram.cylinder((-0.17, 0.5, 0), 0.034, 1.0, 'Chrome', segs=10)
    ram.cylinder((-0.17, 0.72, 0), 0.055, 0.56, 'RedMetal', segs=10)
    ram.torus((-0.17, 0.45, 0), 0.052, 0.012, 'Gold', segs=12, sides=5)
    return [p.done(), ram.done()]


def moon_springs():
    """One metre of coil spring, from the wheel at the origin up into the body."""
    p = Part('moon_springs__spring')
    p.spring((-0.17, 0.0, 0), (-0.17, 1.0, 0), 0.115, 0.021, 5, 'PurpleMetal', per_turn=10, segs=6)
    p.cylinder((-0.17, 0.0, 0), 0.14, 0.02, 'Chrome', segs=12)
    return [p.done()]


def rush_hour_hero():
    """Only the clasps: the cape itself is cloth that the game moves."""
    p = Part('rush_hour_hero')
    with p.both_sides():
        p.ball((0.5, 1.43, 1.37), (0.06, 0.035, 0.06), 'Gold', segs=12, rings=6)
        p.extrude(star(5, 0.045, 0.019), 0.014, 'Red', (0.5, 1.467, 1.37), rot=(-90, 0, 0))
    p.limb([(-0.5, 1.44, 1.38), (0, 1.47, 1.4), (0.5, 1.44, 1.38)], 0.014, 'Gold', segs=5, steps=4)
    return [p.done()]


BODY = [turbocharger, bulldozer_bumper, blast_shield, bison_horns, spring_fist, loan_shark, fake_mustache, celebrity_chauffeur, show_off, air_freshener, quick_hands,
        chain_reaction, frequent_flyer, drift_king, duct_tape, bubble_wrap, barrel_roll, flint_tires, pinball_bumpers, wind_up_key, loud_horn, glass_cannon,
        daredevil_license, lone_wolf, barn_door_spoiler, roll_cage, midas_meter, stunt_show, roof_billboard, foam_finger, cb_radio, lucky_charm, windsock, vampire_cab,
        borrowed_siren, duck_squad, golden_ticket, mini_raxi, five_star_rating, fuzzy_dice, nitro_tank, drag_chute, rocket_booster, monster_raxi, sticky_tires,
        rainbow_tires, hydraulics, moon_springs, rush_hour_hero]
