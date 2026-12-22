"""Builds everyone in the game: people on foot, taxi passengers, people on benches and onewheel riders.

    python blender/build_people.py              (with `pip install bpy`; about a minute)
    blender -b -P blender/build_people.py

Writes blender/people.blend and src/assets/models/people.glb. Running it overwrites changes made by
hand in people.blend; export_people.py exports those instead. The skeleton, body shapes and skinning
are in peoplekit.py, the movements in people_motion.py.
"""

import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from carkit import lerp  # noqa: E402
from export_people import export_glb  # noqa: E402
from people_motion import DECK, animate  # noqa: E402
from peoplekit import ARMS, LEGS, TRUNK, Head, Person, Rig, ball, box, limb, make_armature, ring, skinned_rings, trunk, turned  # noqa: E402

MAN = Rig('man', 1.0, shoulder=0.17, hip=0.092)
WOMAN = Rig('woman', 0.93, shoulder=0.148, hip=0.088)
SIDES = ((1, 'L'), (-1, 'R'))

SKIN, HAIR, TOP, BOTTOM = 'Skin', 'Hair', 'Top', 'Bottom'
LIP = (0.86, 0.56, 0.54)

# Rows of the trunk: height, half width, front, back. In metres for that body.
TRUNK_ROWS = {
    'man': [(0.90, 0.158, 0.100, 0.115), (0.98, 0.156, 0.104, 0.108), (1.08, 0.150, 0.106, 0.096), (1.20, 0.162, 0.114, 0.104),
            (1.31, 0.172, 0.120, 0.116), (1.375, 0.150, 0.106, 0.112), (1.43, 0.100, 0.078, 0.092), (1.48, 0.062, 0.056, 0.068)],
    'woman': [(0.83, 0.166, 0.094, 0.118), (0.92, 0.152, 0.092, 0.104), (1.00, 0.122, 0.086, 0.084), (1.11, 0.130, 0.092, 0.088),
              (1.21, 0.141, 0.098, 0.100), (1.275, 0.124, 0.086, 0.098), (1.33, 0.082, 0.064, 0.078), (1.375, 0.051, 0.048, 0.056)],
}


def is_woman(p):
    return p.rig is WOMAN


# -- body ------------------------------------------------------------------------------------------

def trunk_shapes(p, room=0.0, low=None, belly=None, bust=1.0, flare=0.0):
    """Solids of the trunk with `room` for the cloth, cut off at height `low`."""
    rows = TRUNK_ROWS[p.rig.name]
    low = low if low is not None else rows[0][0]
    out = []
    if low < rows[0][0]:
        y, w, f, b = rows[0]
        k = (rows[0][0] - low)
        out.append((low, w + room + k * flare, f + room + k * flare * 0.7, b + room + k * flare * 0.7))
    out += [(y, w + room, f + room, b + room) for y, w, f, b in rows if y >= low]
    shapes = [trunk(out)]
    if is_woman(p) and bust:
        for s in (1, -1):
            shapes.append(ball((0.062 * s, 1.185, 0.062), (0.062 * bust + room, 0.066 * bust + room, 0.060 * bust + room)))
    if belly:
        for centre, radii_ in zip(belly[::2], belly[1::2]):
            shapes.append(ball(centre, radii_, segs=16, rows=10))
    return shapes


def sleeve_shapes(p, end, room=0.0, wide=1.0, cuff=0.0):
    """Both sleeves, from inside the shoulders down to `end` (1 = elbow, 2 = wrist)."""
    s = p.rig.scale
    slim = 0.84 if is_woman(p) else 1.0
    shapes = []
    for side, n in SIDES:
        j = p.rig.joints
        a, b, c = j[f'upperArm.{n}'], j[f'foreArm.{n}'], j[f'hand.{n}']
        inner = Vector((side * 0.045 * s, a.y + 0.048 * s, a.z))
        keys = [(0, 0.056), (0.35, 0.053), (0.7, 0.047), (1, 0.043), (1.2, 0.044), (1.6, 0.037), (2, 0.030)]
        pts, radii = [inner, a + Vector((-side * 0.004, -0.004, 0))], [0.036 * s * slim + room, 0.052 * s * slim + room]
        for t in [k[0] for k in keys if 0 < k[0] < end] + [end]:
            pts.append(a.lerp(b, t) if t <= 1 else b.lerp(c, t - 1))
            r = next(lerp(r0, r1, (t - t0) / (t1 - t0)) for (t0, r0), (t1, r1) in zip(keys, keys[1:]) if t <= t1)
            radii.append(r * s * slim * lerp(1, wide, min(1, t)) + room)
        radii[-1] += cuff
        shapes.append(limb(pts, radii, segs=14))
    return shapes


def top(p, sleeves=2.0, room=0.012, low=None, mat=TOP, tris=760, belly=None, bust=1.0, wide=1.0, flare=0.0, cuff=0.0, **kw):
    shapes = trunk_shapes(p, room, low, belly, bust, flare) + sleeve_shapes(p, sleeves, room * 0.8, wide, cuff)
    return p.fuse(shapes, mat, TRUNK + [b for b in ARMS if 'hand' not in b], tris, **kw)


def bare_arms(p, start=0.5):
    """Skin from under the sleeve to the wrist."""
    s = p.rig.scale
    slim = 0.86 if is_woman(p) else 1.0
    for side, n in SIDES:
        a, b, c = (p.rig.joints[f'{k}.{n}'] for k in ('upperArm', 'foreArm', 'hand'))
        pts, radii = [], []
        for t, r in ((0.0, 0.05), (0.45, 0.047), (0.8, 0.041), (1.0, 0.039), (1.25, 0.042), (1.6, 0.034), (2.0, 0.025)):
            if t >= start:
                pts.append(a.lerp(b, t) if t <= 1 else b.lerp(c, t - 1))
                radii.append(r * s * slim)
        p.add(limb(pts, radii, segs=9), SKIN, [f'upperArm.{n}', f'foreArm.{n}'], angle=80)


def hands(p, grip=0.0, sleeve=2.0):
    """Palm, four fingers and a thumb, a little curled. grip (0-1) closes them, as around a handle."""
    s = p.rig.scale * (0.9 if is_woman(p) else 1.0)
    for side, n in SIDES:
        g = grip if not isinstance(grip, dict) else grip.get(n, 0.0)

        def at(x, y, z):  # beside a hanging arm: y down the fingers, z to the thumb, x away from the body
            return p.rig.hanging(side, (x * s, y * s, z * s))
        parts = [limb([at(0, 0.035, 0), at(0, 0.0, 0), at(0.001, -0.04, 0.0), at(-0.003, -0.085, -0.002)],
                      [(0.021 * s, 0.026 * s, 0.026 * s), (0.017 * s, 0.026 * s, 0.024 * s), (0.016 * s, 0.040 * s, 0.036 * s),
                       (0.013 * s, 0.040 * s, 0.038 * s)], segs=8)]
        for i, (z, length) in enumerate(((0.029, 0.070), (0.010, 0.078), (-0.010, 0.073), (-0.028, 0.058))):
            pts, y, x, a = [at(-0.002, -0.078, z)], -0.078, -0.002, 0.18 + 0.2 * g
            for k in range(3):
                x -= math.sin(a) * length / 3
                y -= math.cos(a) * length / 3
                pts.append(at(x, y, z * (1 - 0.05 * k)))
                a += 0.22 + 0.95 * g + 0.05 * i
            parts.append(limb(pts, [0.0105 * s, 0.0098 * s, 0.0088 * s, 0.006 * s], segs=4))
        parts.append(limb([at(0.0, -0.022, 0.026), at(-0.012, -0.05, 0.046), at(-0.022, -0.078, 0.052 - 0.02 * g), at(-0.03 - 0.01 * g, -0.1, 0.05 - 0.03 * g)],
                          [0.014 * s, 0.0125 * s, 0.0105 * s, 0.007 * s], segs=4))
        for i, shape in enumerate(parts):
            p.add(shape, SKIN, [f'foreArm.{n}', f'hand.{n}'] if i == 0 else f'hand.{n}', far=i == 0 or i == 2, angle=80)


def neck(p, low=0.0):
    s = p.rig.scale
    k = 0.8 if is_woman(p) else 1.0
    y0 = p.rig.joints['neck'].y
    p.add(limb([(0, y0 - 0.075 - low, -0.004), (0, y0 - 0.02, -0.014), (0, y0 + 0.05 * s, -0.008), (0, y0 + 0.13 * s, 0.004)],
               [(0.085 * k, 0.066 * k + low * 0.35, 0.062 * k), (0.060 * k, 0.056 * k, 0.060 * k), (0.054 * k, 0.054 * k, 0.056 * k),
                (0.054 * k, 0.050 * k, 0.056 * k)], segs=12), SKIN, ['chest', 'neck', 'head'], angle=80)


def head(p, eyes=0x4A3B2A, brows=1.0, lips=LIP, stubble=None, tris=620, lashes=False, big_ears=1.0, brow_lift=0, smile=2.0, **shape):
    """Skin, eyes, brows, lips and ears. Returns the Head that hair and hats are fitted to."""
    s = p.rig.scale
    size = 1.0 if not is_woman(p) else 0.965
    y = p.rig.joints['headTop'].y - 0.118 * size
    h = Head((0, y, 0.012), size, **shape)

    def flush(v):
        """Warm cheeks and nose, stubble on the jaw."""
        q = (v - h.centre) / size
        rgb = [1.0, 1.0, 1.0]
        if q.z > 0.03:
            cheek = math.exp(-((abs(q.x) - 0.042) ** 2 + (q.y + 0.022) ** 2) / 0.0005) * 0.8 + math.exp(-(q.x ** 2 + (q.y + 0.024) ** 2) / 0.0003) * 0.5
            rgb = [1.0, 1 - 0.10 * cheek, 1 - 0.12 * cheek]
        if stubble and q.y < -0.03 and q.z > -0.03:
            k = min(1, (-0.03 - q.y) / 0.02) * stubble
            rgb = [c * lerp(1, m, k) for c, m in zip(rgb, (0.66, 0.66, 0.7))]
        return rgb

    p.fuse([h.skin()], SKIN, ['neck', 'head'], tris, voxel=0.0055, smooth=1, paint=flush, angle=180)
    for side in (1, -1):
        # Eyes: white, iris, upper lid
        def patch(az, el, w, hgt, lift, mat, color, far=False, paint=None, cut=1.0):
            dirs = [(az, el)] + [(az + w * math.cos(a), el + hgt * min(cut, math.sin(a))) for a in (math.tau * i / 10 for i in range(10))]
            pts = h.points(dirs, lift)
            p.add((pts, [[0, 1 + i, 1 + (i + 1) % 10] if side > -2 else 0 for i in range(10)]), mat, 'head', color=color, far=far, angle=180, paint=paint)
        az = 19.5 * side
        patch(az, 2.0, 8.6, 4.4, 0.0016, 'EyeWhite', 0xF2EFEA)
        patch(az - 0.6 * side, 2.2, 3.9, 4.3, 0.0026, f'Iris{eyes:06X}', eyes, cut=0.9)
        patch(az - 0.6 * side, 2.2, 1.9, 2.1, 0.0032, 'Pupil', 0x0B0A0A)
        lid_low = [(az - 9.5, 4.3 if side > 0 else 1.6), (az - 4, 6.0), (az + 4, 6.0), (az + 9.5, 1.6 if side > 0 else 4.3)]
        lid_high = [(a, e + (2.0 if lashes else 1.2)) for a, e in lid_low]
        front(p, h.strip(lid_low, lid_high, 0.0036, 6), 'Lash', 'head', color=0x1D1512, far=False, angle=180)
        if brows:
            inner, outer = (az - 10 * side, 12.2 + brow_lift), (az + 11 * side, 12.6 + brow_lift)
            line = sorted([inner, ((inner[0] + outer[0]) / 2 + 2 * side, 15.2 + brow_lift), outer])
            t = 2.3 * brows
            front(p, h.strip([(a, e - t / 2) for a, e in line], [(a, e + t / 2) for a, e in line], 0.0028, 6), HAIR, 'head', far=False, angle=180,
                  paint=lambda v: (0.8, 0.8, 0.8))
        # Ears
        c = h.centre + Vector((0.0745 * side * size * shape.get('width', 1.0), 0.0, -0.012))
        k = big_ears
        ear = ball(c + Vector((0.010 * side * k, 0.004 * k, 0)), (0.0085 * k, 0.031 * k * size, 0.019 * k * size), segs=9, rows=6)
        ear = turned(turned(ear, 24 * side * min(1.6, k), 'Y', c), -8, 'X', c)
        p.add(ear, SKIN, 'head', far=k > 1.2, angle=180, paint=lambda v: (0.98, 0.88, 0.86))
    # Mouth: two lips with a dark line between them
    w = 12.5
    mouth = [(-w, -31 + smile), (-w / 2, -33), (0, -33.4), (w / 2, -33), (w, -31 + smile)]
    upper = [(-w, -30.7 + smile), (-w * 0.35, -29.6), (0, -30.3), (w * 0.35, -29.6), (w, -30.7 + smile)]
    lower = [(-w, -31.3 + smile), (-w / 2, -36.2), (0, -37.2), (w / 2, -36.2), (w, -31.3 + smile)]
    front(p, h.strip(mouth, upper, 0.0022, 8), SKIN, 'head', far=False, angle=180, paint=lambda v: lips)
    front(p, h.strip(lower, mouth, 0.0026, 8), SKIN, 'head', far=False, angle=180, paint=lambda v: tuple(c * 1.05 for c in lips))
    front(p, h.strip([(a, e - 0.5) for a, e in mouth], [(a, e + 0.5) for a, e in mouth], 0.003, 8), 'Lash', 'head', far=False, angle=180)
    return h


def front(p, shape, mat, bones, **kw):
    """Adds something thin on the face so that it looks forwards."""
    verts, faces = shape
    a, b, c = (verts[i] for i in faces[0][:3])
    if (b - a).cross(c - a).z < 0:
        faces = [f[::-1] for f in faces]
    return p.add((verts, faces), mat, bones, **kw)


# -- hair ------------------------------------------------------------------------------------------

def line(*keys):
    """Hairline: elevation by azimuth from the front (0) to the back (180)."""
    def f(a):
        for (a0, e0), (a1, e1) in zip(keys, keys[1:]):
            if a <= a1:
                k = (a - a0) / (a1 - a0)
                return lerp(e0, e1, k * k * (3 - 2 * k))
        return keys[-1][1]
    return f


SHORT = line((0, 37), (28, 40), (48, 30), (68, 12), (84, -8), (100, 6), (125, -22), (180, -36))
WOMANS = line((0, 42), (22, 38), (45, 22), (62, -4), (80, -30), (110, -44), (180, -48))
RECEDING = line((0, 60), (18, 56), (38, 58), (58, 28), (76, 4), (86, -8), (102, 6), (125, -22), (180, -36))


def short_hair(p, h, hairline=SHORT, top_=0.022, sides=0.007, quiff=0.0, messy=0.0, seed=1, mat=HAIR, segs=26, rows=6):
    rng = random.Random(seed)
    noise = {}

    def thick(a, t):
        front_ = max(0, math.cos(math.radians(a)))
        d = lerp(top_, sides, min(1, t * 1.05) ** 1.3) + quiff * front_ ** 3 * math.exp(-((t - 0.55) / 0.35) ** 2)
        if messy:
            key = (round(a / 24), round(t * 4))
            d += messy * noise.setdefault(key, rng.uniform(-1, 1)) * (1 - 0.6 * t)
        return max(0.003, d) * (0.45 if t == 1 else 1)
    p.add(h.cap_of_hair(hairline, thick, segs, rows), mat, 'head', angle=70 if messy else 180)


def long_hair(p, h, length=0.3, width=0.088, depth=0.045, wavy=0.0, thick_=0.02, forward=False, tris=420, hairline=WOMANS):
    """Cap and a curtain down the back, grown together."""
    c = h.centre
    cap = h.cap_of_hair(hairline, lambda a, t: lerp(0.022, thick_, t) * (0.6 if t == 1 else 1))
    cap = (cap[0], cap[1] + [list(range(len(cap[0]) - 26, len(cap[0])))])  # closed, to be fused
    rows = 7
    rings = []
    for i in range(rows + 1):
        t = i / rows
        y = c.y + 0.03 - t * length
        w = width * keyed_width(t) + 0.006 * wavy * math.sin(i * 2.1)
        z = c.z - 0.055 - 0.022 * math.sin(math.pi * min(1, t * 1.3)) - (0.028 * t)
        rings.append(ring((0, y, z), (1, 0, 0), (0, 0, 1), w, depth * (1 - 0.3 * t), depth * (1 - 0.35 * t), 14, 2.6))
    shapes = [cap, skinned_rings(rings)]
    if forward:
        for s in (1, -1):
            shapes.append(limb([c + Vector((0.07 * s, 0.035, 0.02)), c + Vector((0.083 * s, -0.05, 0.022)), c + Vector((0.082 * s, -0.13, 0.032)),
                                c + Vector((0.075 * s, -0.24, 0.07))], [0.02, 0.024, 0.024, 0.012], segs=8, depth=1.2))
    p.fuse(shapes, HAIR, ['chest', 'neck', 'head'], tris, voxel=0.008, smooth=3, angle=180, paint=strands(c, wavy))


def keyed_width(t):
    return lerp(0.92, 1.05, min(1, t * 2)) if t < 0.5 else lerp(1.05, 0.72, (t - 0.5) * 2)


def strands(c, wavy=0):
    def paint(v):
        a = math.atan2(v.x - c.x, v.z - c.z)
        k = 0.9 + 0.1 * math.sin(a * 23 + v.y * (20 + 40 * wavy))
        return (k, k, k)
    return paint


def tied_hair(p, h, tail=None, bun=None, hairline=WOMANS):
    """Combed back tightly, with a ponytail (length) or a bun (size)."""
    c = h.centre
    p.add(h.cap_of_hair(hairline, lambda a, t: lerp(0.013, 0.005, t)), HAIR, 'head', angle=180, paint=strands(c))
    if tail:
        at = c + Vector((0, 0.055, -0.108))
        p.add(limb([at + Vector((0, 0, 0.02)), at + Vector((0, 0.012, -0.035)), at + Vector((0, -0.05, -0.075)), at + Vector((0, -tail * 0.6, -0.07)),
                    at + Vector((0, -tail, -0.045))], [0.014, 0.025, 0.033, 0.029, 0.006], segs=9), HAIR, ['head', 'neck'], angle=180,
              weights=lambda v: {'head': 1.0} if v.y > at.y - 0.08 else {'head': 0.75, 'neck': 0.25})
        p.add(limb([at + Vector((0, 0.004, -0.004)), at + Vector((0, 0.01, -0.022))], [0.019, 0.019], segs=8), 'HairTie', 'head', color=0x222630, far=False)
    if bun:
        p.add(ball(c + Vector((0, 0.085, -0.1)), (bun, bun * 0.92, bun * 0.9), segs=11, rows=7), HAIR, 'head', angle=180, paint=strands(c))


def beard(p, h, length=0.012, moustache=True, mat=HAIR):
    """From ear to ear under the mouth."""
    az = [-88 + 176 * i / 16 for i in range(17)]
    top_line = [lerp(-39, -2, max(0, (abs(a) - 14) / 74) ** 0.75) for a in az]
    rows = []
    for k, t in enumerate((0, 0.12, 0.5, 0.85, 1)):
        rows.append(h.points([(a, lerp(e, -68 + 26 * (abs(a) / 88) ** 2, t)) for a, e in zip(az, top_line)], length * (0.1, 0.8, 1.1, 0.9, 0.0)[k]))
    n = len(az)
    verts = [v for r in rows for v in r]
    faces = [[k * n + i, (k + 1) * n + i, (k + 1) * n + i + 1, k * n + i + 1] for k in range(4) for i in range(n - 1)]
    front(p, (verts, faces), mat, 'head', angle=180)
    if moustache:
        front(p, h.strip([(-15, -33), (-6, -30), (0, -29.5), (6, -30), (15, -33)], [(-13, -28), (-6, -24.5), (0, -25.5), (6, -24.5), (13, -28)], 0.006, 8),
              mat, 'head', far=False, angle=180)


def glasses(p, h, dark=True, big=1.0, frame=0x15171B):
    c = h.centre
    for s in (1, -1):
        dirs = [(19.5 * s + 13.5 * big * math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)), 1.5 + 9.0 * big * math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)))
                for a in (math.tau * i / 12 for i in range(12))]
        pts = [Vector((q.x, q.y, max(q.z, c.z + 0.088) + 0.006)) for q in h.points(dirs, 0.004)]
        if dark:
            front(p, (pts, [list(range(12))]), 'Shades', 'head', color=0x0E1116, angle=180)
        rim = [q + (q - sum(pts, Vector()) / 12) * 0.16 for q in pts]
        front(p, (pts + rim, [[i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i] for i in range(12)]), f'Frame{frame:06X}', 'head', color=frame, far=False, angle=180)
        p.add(limb([c + Vector((0.058 * s, 0.006, 0.088)), c + Vector((0.074 * s, 0.006, 0.06)), c + Vector((0.083 * s, 0.006, 0.0))], [0.003, 0.003, 0.003], segs=4), f'Frame{frame:06X}', 'head', color=frame, far=False)
    p.add(limb([c + Vector((-0.013, 0.007, 0.112)), c + Vector((0.013, 0.007, 0.112))], [0.003, 0.003], segs=4), f'Frame{frame:06X}', 'head', color=frame, far=False)


# -- clothes ---------------------------------------------------------------------------------------

def trousers(p, mat=BOTTOM, room=0.008, end=0.055, wide=1.0, hem=None, high=None, tris=600, belly=0.0, color=None):
    """Seat and both legs, down to height `end` (in metres on a full-size person)."""
    s = p.rig.scale
    rows = TRUNK_ROWS[p.rig.name]
    y0, w, f, b = rows[0]
    high = high or (1.0 * s)
    x = p.rig.hip_x
    seat = trunk([(0.85 * s, w * 0.93 + room, f * 0.8 + room, b * 0.85 + room), (0.89 * s, w + room, f * 0.95 + room, b * 1.03 + room), (0.92 * s, w + room, f + room + belly, b + room),
                  (high, w * 0.97 + room, f + room + belly, b * 0.92 + room)])
    shapes = [seat]
    k = 1.02 if is_woman(p) else 1.0
    keys = [(0.90, 0.086), (0.80, 0.083), (0.66, 0.072), (0.52, 0.058), (0.46, 0.056), (0.34, 0.056), (0.2, 0.046), (0.05, 0.040)]
    for side in (1, -1):
        pts, radii = [], []
        for y, r in keys:
            if y > end + 0.02:
                loose = lerp(1, wide, min(1, (0.9 - y) / 0.4))
                # Wide legs stand further apart, so that they do not grow together
                apart = max(x, r * s * k * loose + room + 0.009) if y < 0.75 else x
                pts.append((side * apart, y * s, -0.004 if y < 0.4 else 0.004))
                radii.append((r * s * k * loose + room, r * s * k * loose * 1.04 + room, r * s * k * loose * (1.12 if 0.2 < y < 0.45 else 1.05) + room))
        last = hem * s if hem else radii[-1][0]
        pts.append((side * max(x, last + 0.009), end * s, -0.006))
        radii.append((last, last * 1.05, last * 1.05))
        shapes.append(limb(pts, radii, segs=14))
    bones = ['hips', *[b_ for b_ in LEGS if 'toe' not in b_ and 'foot' not in b_]]

    def weights(v):
        """The legs part in the middle, so each side only follows its own thigh."""
        n = 'L' if v.x > 0 else 'R'
        w_ = p.weigh({'weights': None, 'bones': ['hips', f'thigh.{n}', f'shin.{n}']}, v)
        near = max(0.0, 1 - abs(v.x) / (0.03 * s))
        if near and v.y > 0.7 * s:
            other = 'R' if n == 'L' else 'L'
            part = w_.get(f'thigh.{n}', 0)
            w_[f'thigh.{other}'] = part * near / 2
            w_[f'thigh.{n}'] = part * (1 - near / 2)
        return w_
    return p.fuse(shapes, mat, bones, tris, voxel=0.012, smooth=8, weights=weights, color=color)


def bare_legs(p, high=0.6, mat=SKIN, color=None):
    s = p.rig.scale
    k = 0.92 if is_woman(p) else 1.0
    for side, n in SIDES:
        x = p.rig.hip_x * side
        pts, radii = [], []
        for y, r in ((0.8, 0.082), (0.66, 0.069), (0.54, 0.054), (0.49, 0.050), (0.42, 0.049), (0.33, 0.054), (0.2, 0.040), (0.1, 0.031), (0.06, 0.033)):
            if y <= high:
                pts.append((x, y * s, -0.012 if 0.2 < y < 0.4 else 0.0))
                radii.append((r * s * k, r * s * k, r * s * k * (1.12 if 0.2 < y < 0.4 else 1)))
        p.add(limb(pts, radii, segs=10), mat, [f'thigh.{n}', f'shin.{n}'], angle=80, color=color)


def shoes(p, kind='trainer', color=0xF0F0EE, sole=0xFFFFFF, sock=None):
    s = p.rig.scale * (0.93 if is_woman(p) else 1.0)
    for side, n in SIDES:
        x = p.rig.hip_x * side
        dy = {'trainer': 0.022, 'shoe': 0.014, 'boot': 0.02, 'flat': 0.008, 'heel': 0.012}[kind]
        slim = {'trainer': 1.0, 'shoe': 0.92, 'boot': 1.0, 'flat': 0.86, 'heel': 0.82}[kind]
        high = {'trainer': 1.0, 'shoe': 0.9, 'boot': 1.02, 'flat': 0.72, 'heel': 0.75}[kind]
        bones = [f'foot.{n}', f'toe.{n}']
        # Upper: slices from heel to toe
        rows = [(-0.082, 0.022, 0.050), (-0.072, 0.033, 0.088), (-0.03, 0.038, 0.098), (0.02, 0.039, 0.092), (0.07, 0.044, 0.068), (0.115, 0.048, 0.055),
                (0.155, 0.044, 0.045), (0.185, 0.030, 0.034), (0.196, 0.014, 0.024)]
        rings = []
        for z, w, top_ in rows:
            out = []
            for i in range(10):
                a = math.tau * i / 10
                c, q = math.cos(a), math.sin(a)
                px = x + side * 0.05 * max(0, z) + w * slim * s * math.copysign(abs(c) ** 0.8, c)
                out.append(Vector((px, dy + (max(0, q) ** 0.9 * (top_ * high - 0.012) + 0.0) * s, z * s)))
            rings.append(out)
        p.add(skinned_rings(rings), f'Shoe{color:06X}', bones, color=color, angle=75)
        # Sole
        outline = [(z, w * slim * 1.06 + 0.002) for z, w, _ in rows]
        heel = 0.0
        low, up = [], []
        for z, w in outline:
            low.append((x + side * 0.05 * max(0, z), w * s, z * 1.02 * s))
            up.append(low[-1])
        loop = [(cx + w, z) for cx, w, z in low] + [(cx - w, z) for cx, w, z in reversed(low)]
        p.add(skinned_rings([[Vector((lx, heel, lz)) for lx, lz in loop], [Vector((lx, dy + 0.004, lz)) for lx, lz in loop]]), f'Sole{sole:06X}', bones, color=sole, angle=40, far=False)
        if kind == 'boot':
            p.add(limb([(x, 0.07 * s, -0.022), (x, 0.13 * s, -0.012), (x, 0.24 * s, -0.012)], [0.042 * s, 0.046 * s, 0.054 * s], segs=10), f'Shoe{color:06X}',
                  [f'foot.{n}', f'shin.{n}'], color=color)
        if sock:
            p.add(limb([(x, 0.05 * s, -0.018), (x, 0.13 * s, -0.008)], [0.037 * s, 0.038 * s], segs=9), f'Sock{sock:06X}', [f'foot.{n}', f'shin.{n}'], color=sock)
        if kind == 'trainer':
            for i in range(3):
                z = 0.03 + 0.022 * i
                p.add(box((x + side * 0.05 * z, (0.092 - i * 0.0085) * s + 0.006, z * s), (0.045 * s, 0.006, 0.009), 0.002), 'Lace', bones, color=0xFFFFFF, far=False)


def skirt(p, high, low, flare, mat=BOTTOM, folds=0.0, room=0.012, open_front=0.0, back=1.0, segs=30, rows=6, belly=0.0, color=None, slim_front=1.0):
    """Skirt, dress or the tails of a coat: a tube that follows both thighs, with a turned-in hem."""
    s = p.rig.scale
    table = [(y, w + room, f + room, b + room) for y, w, f, b in TRUNK_ROWS[p.rig.name]]
    hip_row = table[0]

    def at(y):
        if y <= hip_row[0]:
            k = hip_row[0] - y
            return hip_row[1] + k * flare, hip_row[2] * slim_front + k * flare, hip_row[3] + k * flare * back
        for a, b in zip(table, table[1:]):
            if y <= b[0]:
                k = (y - a[0]) / (b[0] - a[0])
                return tuple(lerp(a[i], b[i], k) for i in (1, 2, 3))
        return table[-1][1:]
    rings = []
    heights = [lerp(high, low, i / rows) for i in range(rows + 1)]
    for i, y in enumerate([*heights, low + 0.012, lerp(low, high, 0.45), lerp(low, high, 0.9)]):  # out, and back up inside
        w, f, b = at(y)
        inset = 0.0 if i <= rows else 0.012
        k = max(0, (high - y) / (high - low))
        pts = []
        for j in range(segs):
            a = math.tau * (j + 0.5) / segs - math.pi / 2 if not open_front else math.pi / 2 + open_front * k + (math.tau - 2 * open_front * k) * j / (segs - 1)
            r = 1 + folds * k * math.cos(a * 9) - inset / 0.15
            c, q = math.cos(a), math.sin(a)
            bump = belly * (math.exp(-((y - high) / 0.13) ** 2) if belly > 0.05 else 0.5) * max(0, q) ** 2
            pts.append(Vector((c * w * r, y, q * (f + bump if q > 0 else b) * r)))
        rings.append(pts)

    def weights(v):
        k = max(0.0, min(1.0, (p.rig.hip_y + 0.05 * s - v.y) / (0.2 * s)))
        k = k * k * (3 - 2 * k) * 0.92
        left = max(0.0, min(1.0, 0.5 + v.x / (0.2 * s)))
        left = left * left * (3 - 2 * left)
        out = {'hips': 1 - k, 'thigh.L': k * left, 'thigh.R': k * (1 - left)}
        if v.y > p.rig.hip_y + 0.05 * s:
            return p.weigh({'weights': None, 'bones': ['hips', 'spine', 'chest']}, v)
        return out
    return p.add(skinned_rings(rings, cap=(False, False)), mat, None, weights=weights, angle=70, color=color)


def collar(p, mat, room=0.012, tall=0.035, open_=0.02, color=None, wide=1.0, drop=0.02):
    """Ring around the neck, lower in front."""
    s = p.rig.scale
    k = 0.8 if is_woman(p) else 1.0
    y = p.rig.joints['neck'].y - 0.028
    rings = []
    for r, up in ((0.066, -0.012), (0.074, tall * 0.55), (0.066, tall), (0.060, tall * 0.9), (0.058, 0.0)):
        pts = []
        for i in range(20):
            a = math.tau * i / 20
            c, q = math.cos(a), math.sin(a)
            front_ = max(0, q)
            pts.append(Vector((c * (r * k * wide + room), y + up * (1 - 0.35 * front_) - drop * front_ - 0.012 * abs(c), -0.016 + q * (r * k * wide * 0.95 + room) + open_ * front_)))
        rings.append(pts)
    return p.add(skinned_rings(rings, cap=(False, False)), mat, ['chest', 'neck'], color=color, angle=60)


def buttons(p, part, ys, x=0.0, color=0xE8E4DA, size=0.007):
    for y in ys:
        p.on(part, [(y - size, x - size, x + size), (y + size, x - size, x + size)], f'Button{color:06X}', lift=0.007, cols=1, color=color, far=False)


def belt(p, y, room, color=0x2B2018, buckle=0xC9B26A, height=0.034, belly=0.0):
    rows = TRUNK_ROWS[p.rig.name]
    for a, b in zip(rows, rows[1:]):
        if a[0] <= y <= b[0]:
            k = (y - a[0]) / (b[0] - a[0])
            w, f, bk = (lerp(a[i], b[i], k) + room for i in (1, 2, 3))
    f += belly
    p.add(skinned_rings([ring((0, y + dy, 0), (1, 0, 0), (0, 0, 1), w + o, f + o, bk + o, 22, 2.3) for dy, o in
                         ((-height / 2, -0.004), (-height / 2, 0.003), (height / 2, 0.003), (height / 2, -0.004))], cap=(False, False)), f'Belt{color:06X}', ['hips', 'spine'], color=color,
          angle=50, far=False)
    if buckle:
        p.add(box((0, y, f + 0.005), (0.036, height, 0.008), 0.002), f'Buckle{buckle:06X}', ['hips', 'spine'], color=buckle, far=False)


# -- things people carry ---------------------------------------------------------------------------

def held(p, side, shape):
    """Moves something modelled beside a hanging arm (origin = wrist) to the hand."""
    return [p.rig.hanging(side, v) for v in shape[0]], shape[1]


def phone(p, side=-1):
    n = 'L' if side > 0 else 'R'
    p.add(held(p, side, box((-0.026, -0.115, 0.008), (0.009, 0.145, 0.072), 0.003)), 'Phone', f'hand.{n}', color=0x15181D, angle=30)
    p.add(held(p, side, box((-0.0312, -0.115, 0.008), (0.0012, 0.13, 0.064))), 'Screen', f'hand.{n}', color=0xBFE3FF, far=False)


def briefcase(p, side=1):
    n = 'L' if side > 0 else 'R'
    p.add(held(p, side, box((-0.01, -0.295, 0.0), (0.095, 0.29, 0.40), 0.014)), 'Leather', f'hand.{n}', color=0x5B3320, angle=40)
    p.add(held(p, side, box((-0.01, -0.225, 0.0), (0.099, 0.012, 0.404), 0.002)), 'LeatherDark', f'hand.{n}', color=0x3A2014, far=False)
    p.add(held(p, side, limb([(-0.01, -0.15, 0.07), (-0.01, -0.105, 0.05), (-0.01, -0.105, -0.05), (-0.01, -0.15, -0.07)], [0.008] * 4, segs=6)), 'LeatherDark', f'hand.{n}', far=False)
    for z in (0.12, -0.12):
        p.add(held(p, side, box((0.04, -0.2, z), (0.008, 0.03, 0.028), 0.002)), 'Brass', f'hand.{n}', color=0xD2B45A, far=False)


def shopping_bag(p, side=1, color=0x3E7A4F):
    n = 'L' if side > 0 else 'R'
    p.add(held(p, side, box((-0.005, -0.33, 0.0), (0.11, 0.28, 0.27), 0.018, taper=(0.7, 1.08))), f'Bag{color:06X}', f'hand.{n}', color=color, angle=50)
    for x in (0.022, -0.032):
        p.add(held(p, side, limb([(x, -0.2, 0.07), (-0.005, -0.105, 0.012), (-0.005, -0.105, -0.012), (x, -0.2, -0.07)], [0.005] * 4, segs=5)), f'Bag{color:06X}', f'hand.{n}', far=False)
    p.add(held(p, side, ball((0.0, -0.185, 0.06), (0.03, 0.05, 0.035), segs=8, rows=5)), 'Greens', f'hand.{n}', color=0x6FA043, far=False)
    p.add(held(p, side, limb([(0.0, -0.25, -0.05), (0.0, -0.13, -0.085)], [0.022, 0.018], segs=7)), 'Bread', f'hand.{n}', color=0xC98D4B)


def handbag(p, color=0x7A3B2E, side=1, low=0.0):
    """Hangs from the shoulder at the hip."""
    s = p.rig.scale
    x = side * (p.rig.hip_x + 0.125) * 1.0
    y = 0.93 * s - low
    p.add(box((x, y, -0.02), (0.075, 0.18, 0.25), 0.02, taper=(0.75, 0.86)), f'Bag{color:06X}', 'hips', color=color, angle=50)
    p.add(box((x + side * 0.032, y + 0.035, -0.02), (0.02, 0.1, 0.235), 0.006), f'Bag{color:06X}', 'hips', far=False, paint=lambda v: (0.85, 0.85, 0.85))
    p.add(box((x + side * 0.045, y - 0.005, -0.02), (0.006, 0.022, 0.03), 0.001), 'Brass', 'hips', color=0xD2B45A, far=False)
    shoulder = p.rig.joints['upperArm.L' if side > 0 else 'upperArm.R']
    top_ = Vector((side * 0.105 * s, shoulder.y + 0.052, -0.012))
    for z in (0.085, -0.115):
        p.add(limb([(x, y + 0.08, z), (x - side * 0.006, 1.15 * s, z * 0.9), top_ + Vector((side * 0.02, -0.012, z * 0.35)), top_], [0.006] * 4, segs=4), f'Bag{color:06X}',
              ['hips', 'spine', 'chest'], far=False)


def backpack(p, color=0x2F5D73, trim=0x1D2B33, part=None):
    s = p.rig.scale
    back = -(TRUNK_ROWS[p.rig.name][3][3] + 0.02)
    p.add(turned(box((0, 1.2 * s, back - 0.085), (0.29 * s, 0.40 * s, 0.155), 0.045, taper=(0.86, 0.82)), 4, 'X', (0, 1.2 * s, back)), f'Pack{color:06X}', ['spine', 'chest'], color=color, angle=60)
    p.add(box((0, 1.12 * s, back - 0.17), (0.22 * s, 0.17 * s, 0.05), 0.018), f'Pack{color:06X}', ['spine', 'chest'], paint=lambda v: (0.86, 0.86, 0.86), angle=60, far=False)
    p.add(box((0, 1.19 * s, back - 0.194), (0.17 * s, 0.01, 0.008)), f'Trim{trim:06X}', ['spine', 'chest'], color=trim, far=False)
    if part:
        for side in (1, -1):
            x = 0.098 * s * side
            p.on(part, [(1.44 * s, x - 0.02, x + 0.02), (1.38 * s, x - 0.021, x + 0.021), (1.3 * s, x * 1.12 - 0.021, x * 1.12 + 0.021), (1.2 * s, x * 1.25 - 0.018, x * 1.25 + 0.018),
                        (1.1 * s, x * 1.42 - 0.014, x * 1.42 + 0.014)], f'Trim{trim:06X}', lift=0.009, cols=2, color=trim)


# -- hats ------------------------------------------------------------------------------------------

def cap(p, h, color, visor=True, logo=None):
    edge = line((0, 27), (90, 20), (180, 6))
    p.add(h.cap_of_hair(edge, lambda a, t: lerp(0.022, 0.012, t), segs=24, rows=5), f'Cap{color:06X}', 'head', color=color, angle=180)
    c = h.centre
    p.add(ball(c + Vector((0, 0.139, -0.014)), (0.009, 0.005, 0.009), segs=6, rows=4), f'Cap{color:06X}', 'head', far=False)
    if visor:
        rows = []
        for t in (0, 0.5, 1):
            pts = []
            for i in range(9):
                a = math.radians(-58 + 116 * i / 8)
                r = 0.092 + t * 0.085 * math.cos(a) ** 0.6
                pts.append(c + Vector((math.sin(a) * r * 0.92, 0.052 - 0.02 * t - 0.018 * (math.sin(a) ** 2), math.cos(a) * r - 0.004)))
            rows.append(pts)
        n = 9
        top_ = [v for r in rows for v in r]
        faces = [[k * n + i, (k + 1) * n + i, (k + 1) * n + i + 1, k * n + i + 1] for k in range(2) for i in range(n - 1)]
        under = [v - Vector((0, 0.006, 0)) for v in top_]
        p.add((top_ + under, faces + [[i + 27 for i in f[::-1]] for f in faces] + [[18 + i, 45 + i, 46 + i, 19 + i] for i in range(8)]), f'Cap{color:06X}', 'head', angle=40,
              paint=lambda v: (0.88, 0.88, 0.88))
    if logo:
        front(p, h.strip([(-13, 34), (0, 33), (13, 34)], [(-10, 46), (0, 47), (10, 46)], 0.021, 4), f'Logo{logo:06X}', 'head', color=logo, far=False)


def flat_cap(p, h, color=0x5C5346):
    c = h.centre
    p.add(h.cap_of_hair(line((0, 28), (90, 20), (180, 8)), lambda a, t: lerp(0.012, 0.016, t) + 0.02 * max(0, math.cos(math.radians(a))) * math.sin(math.pi * t), segs=22, rows=5),
          f'Cap{color:06X}', 'head', color=color, angle=180)
    p.add(turned(ball(c + Vector((0, 0.052, 0.1)), (0.062, 0.008, 0.042), segs=14, rows=6), 14, 'X', c + Vector((0, 0.052, 0.08))), f'Cap{color:06X}', 'head', angle=60, paint=lambda v: (0.8, 0.8, 0.8))


def sun_hat(p, h, color=0xE9D9A8, band=0xB5473A):
    c = h.centre
    rings = []
    for r, y in ((0.02, 0.165), (0.07, 0.162), (0.094, 0.135), (0.104, 0.075), (0.108, 0.055), (0.18, 0.042), (0.205, 0.034), (0.203, 0.028), (0.108, 0.045)):
        rings.append(ring(c + Vector((0, y, -0.01)), (1, 0, 0), (0, 0, 1), r * 0.95, r * 1.06, r * 1.06, 22))
    p.add(skinned_rings(rings, cap=(True, False)), f'Hat{color:06X}', 'head', color=color, angle=60)
    p.add(skinned_rings([ring(c + Vector((0, y, -0.01)), (1, 0, 0), (0, 0, 1), 0.103, 0.115, 0.115, 22) for y in (0.058, 0.084)], cap=(False, False)), f'Band{band:06X}', 'head', color=band)


def beret(p, h, color=0x7D2C3B):
    c = h.centre
    p.add(turned(ball(c + Vector((0.012, 0.093, -0.02)), (0.112, 0.04, 0.115), segs=18, rows=8), -9, 'Z', c + Vector((0, 0.09, 0))), f'Hat{color:06X}', 'head', color=color, angle=180)
    p.add(ball(c + Vector((0.02, 0.136, -0.02)), (0.006, 0.012, 0.006), segs=6, rows=4), f'Hat{color:06X}', 'head', far=False)


# -- people on foot --------------------------------------------------------------------------------

def man_jacket(p):
    """Bomber jacket over a T-shirt, jeans, trainers."""
    trousers(p, wide=1.02)
    shoes(p, 'trainer', 0xE9E9E6)
    body = top(p, room=0.022, low=0.93, cuff=-0.008, tris=800)
    p.on(body, [(1.445, -0.034, 0.034), (1.36, -0.03, 0.03), (1.2, -0.024, 0.024), (0.945, -0.02, 0.02)], 'Tee', color=0xECEAE4, lift=0.004, cols=2)
    for s in (1, -1):
        p.on(body, [(1.45, s * 0.032, s * 0.05), (1.3, s * 0.027, s * 0.039), (0.94, s * 0.019, s * 0.03)], TOP, lift=0.009, cols=1, paint=lambda v: (0.72, 0.72, 0.72), far=False)
        p.on(body, [(1.06, s * 0.075, s * 0.125), (1.045, s * 0.075, s * 0.127)], TOP, lift=0.006, cols=2, paint=lambda v: (0.55, 0.55, 0.55), far=False)
    belt(p, 0.955, 0.027, 0x23262B, None, 0.055)
    collar(p, TOP, 0.012, 0.045, 0.012)
    neck(p, 0.01)
    hands(p)
    h = head(p, stubble=0.25)
    short_hair(p, h, quiff=0.012)


def man_hoodie(p):
    """Hood down, joggers, always on the phone."""
    trousers(p, wide=1.12, hem=0.042, room=0.012)
    shoes(p, 'trainer', 0x2A2D33, 0xF1F1EE)
    body = top(p, room=0.026, low=0.90, cuff=-0.012, tris=800)
    p.on(body, [(1.11, -0.075, 0.075), (1.04, -0.105, 0.105), (0.965, -0.115, 0.115)], TOP, lift=0.012, cols=4, paint=lambda v: (0.88, 0.88, 0.88))
    p.fuse([limb([(0.082 * s, 1.475, 0.02), (0.088 * s, 1.49, -0.05), (0.05 * s, 1.475, -0.115), (0, 1.455, -0.135)], [0.026, 0.036, 0.046, 0.05], segs=10) for s in (1, -1)]
           + [limb([(0.082 * s, 1.475, 0.02), (0.045 * s, 1.445, 0.085), (0, 1.425, 0.105)], [0.026, 0.02, 0.018], segs=8) for s in (1, -1)], TOP, ['chest', 'neck'], 240, smooth=3)
    for s in (1, -1):
        p.add(limb([(0.03 * s, 1.425, 0.123), (0.034 * s, 1.3, 0.152)], [0.0035, 0.0035], segs=4), 'Cord', ['chest'], color=0xF0F0F0, far=False)
    neck(p)
    hands(p, grip={'R': 0.45, 'L': 0.1})
    phone(p)
    h = head(p, jaw=0.96)
    short_hair(p, h, top_=0.034, sides=0.006, messy=0.009, quiff=0.012, seed=4)


def man_shirt(p):
    """Shirt with rolled sleeves, chinos, messenger bag, beard."""
    trousers(p, wide=0.98)
    shoes(p, 'shoe', 0x6B4426, 0x2A1C12)
    bare_arms(p, 1.0)
    body = top(p, sleeves=1.12, room=0.013, low=0.955, cuff=0.004, tris=760)
    belt(p, 0.965, 0.018)
    p.on(body, [(1.43, -0.011, 0.011), (1.2, -0.011, 0.011), (0.99, -0.011, 0.011)], TOP, lift=0.005, cols=1, paint=lambda v: (0.86, 0.86, 0.86), far=False)
    buttons(p, body, [1.38, 1.3, 1.22, 1.14, 1.06])
    collar(p, TOP, 0.007, 0.042, 0.014, drop=0.024)
    p.on(body, [(1.33, 0.055, 0.115), (1.255, 0.055, 0.115), (1.24, 0.07, 0.1)], TOP, lift=0.005, cols=2, paint=lambda v: (0.88, 0.88, 0.88), far=False)
    # Strap across the chest and the bag at the hip
    p.on(body, [(1.45, -0.125, -0.085), (1.36, -0.085, -0.042), (1.25, -0.03, 0.015), (1.12, 0.035, 0.08), (1.0, 0.095, 0.14)], 'Strap', lift=0.009, cols=2, color=0x3B2C20)
    p.on(body, [(1.45, -0.125, -0.085), (1.36, -0.085, -0.042), (1.25, -0.03, 0.015), (1.12, 0.035, 0.08), (1.0, 0.095, 0.14)], 'Strap', lift=0.009, cols=2, back=True)
    p.add(box((0.215, 0.9, -0.03), (0.085, 0.23, 0.3), 0.02), 'Strap', 'hips', angle=50)
    p.add(box((0.255, 0.945, -0.03), (0.016, 0.13, 0.29), 0.005), 'Strap', 'hips', paint=lambda v: (0.8, 0.8, 0.8), far=False)
    neck(p, 0.015)
    hands(p)
    h = head(p, brow=1.1)
    beard(p, h, 0.013)
    short_hair(p, h, top_=0.026, sides=0.008, quiff=0.008)


def man_summer(p):
    """Polo, shorts, backpack, curls."""
    trousers(p, end=0.50, wide=1.12, hem=0.078, tris=560)
    bare_legs(p, 0.62)
    shoes(p, 'trainer', 0x3C6E8F, 0xF4F4F0, sock=0xF4F4F0)
    bare_arms(p, 0.45)
    body = top(p, sleeves=0.62, room=0.015, low=0.90, cuff=0.006, tris=720)
    collar(p, TOP, 0.007, 0.036, 0.012, drop=0.022)
    p.on(body, [(1.44, -0.012, 0.012), (1.3, -0.012, 0.012)], TOP, lift=0.005, cols=1, paint=lambda v: (0.8, 0.8, 0.8), far=False)
    backpack(p, part=body)
    neck(p, 0.015)
    hands(p)
    h = head(p, chin=0.95)
    short_hair(p, h, top_=0.036, sides=0.018, messy=0.012, seed=8, segs=28, rows=7)


def man_old(p):
    """Flat cap, waistcoat over a shirt, moustache, bag of shopping."""
    trousers(p, wide=1.12, room=0.012, belly=0.03)
    shoes(p, 'shoe', 0x4A2F20, 0x1D140E)
    belly = ((0, 1.09, 0.06), (0.14, 0.15, 0.10))
    body = top(p, room=0.012, low=0.96, mat='OldShirt', color=0xD9DFE4, belly=belly, tris=700)
    waist = p.fuse(trunk_shapes(p, 0.024, 0.93, ((0, 1.09, 0.062), (0.15, 0.16, 0.11))), TOP, TRUNK, 460)
    p.on(waist, [(1.44, -0.05, 0.05), (1.36, -0.034, 0.034), (1.27, -0.012, 0.012)], 'OldShirt', lift=0.004, cols=2)
    buttons(p, waist, [1.22, 1.15, 1.08, 1.01], color=0x2E2620)
    collar(p, 'OldShirt', 0.006, 0.04, 0.012)
    neck(p)
    hands(p, grip={'L': 0.85, 'R': 0.1})
    shopping_bag(p, 1, 0xB8B0A0)
    h = head(p, eyes=0x5B7482, nose=1.35, brow=1.2, brows=1.4, jaw=1.03, smile=1)
    front(p, h.strip([(-17, -35), (-7, -31.5), (0, -30.5), (7, -31.5), (17, -35)], [(-13, -27), (-6, -22), (0, -23.5), (6, -22), (13, -27)], 0.009, 8), HAIR, 'head', angle=180)
    short_hair(p, h, top_=0.008, sides=0.008)
    flat_cap(p, h)


def woman_coat(p):
    """Trench coat with a tied belt, ankle boots, long hair, handbag."""
    bare_legs(p, 0.7, 'Tights', 0x2A2A30)
    shoes(p, 'boot', 0x3A2620, 0x17100D)
    body = top(p, room=0.022, low=0.86, tris=760, cuff=0.004)
    skirt(p, 0.95, 0.52, 0.17, TOP, folds=0.02, room=0.023, open_front=0.05)
    belt(p, 0.975, 0.030, 0x6B4A2F, None, 0.036)
    p.add(limb([(0.02, 0.975, 0.128), (0.04, 0.94, 0.137), (0.05, 0.86, 0.142)], [0.014, 0.012, 0.012], segs=5), 'Belt6B4A2F', ['hips'], far=False)
    for s in (1, -1):
        p.on(body, [(1.335, s * 0.012, s * 0.06), (1.27, s * 0.018, s * 0.085), (1.2, s * 0.012, s * 0.06), (1.12, s * 0.004, s * 0.014)], TOP, lift=0.011, cols=2, paint=lambda v: (0.88, 0.88, 0.88))
        buttons(p, body, [1.1, 1.03, 0.92], 0.045 * s, 0x3B2A1C, 0.009)
    p.on(body, [(1.34, -0.014, 0.014), (1.25, -0.012, 0.012), (1.16, -0.004, 0.004)], 'Blouse', color=0xF1ECE2, lift=0.007, cols=1)
    collar(p, TOP, 0.012, 0.048, 0.02, drop=0.02)
    handbag(p, 0x7A3B2E)
    neck(p)
    hands(p)
    h = head(p, eyes=0x4B6A4E, lashes=True, lips=(0.84, 0.38, 0.36), jaw=0.9, brow=0.7, nose=0.85, chin=0.85, brows=0.75)
    long_hair(p, h, 0.34, wavy=1, forward=True)


def woman_dress(p):
    """Summer dress with a white collar, bun, flat shoes."""
    bare_legs(p, 0.7)
    shoes(p, 'flat', 0xB5473A, 0x3A1512)
    bare_arms(p, 0.0)
    top(p, sleeves=0.32, room=0.008, low=0.90, tris=700, wide=1.15)
    skirt(p, 0.99, 0.50, 0.33, TOP, folds=0.07, room=0.010)
    belt(p, 0.995, 0.013, 0x4A2C22, None, 0.03)
    neck(p, 0.02)
    hands(p)
    collar(p, 'DressCollar', 0.012, 0.018, 0.014, color=0xF6F2EA, wide=1.12, drop=0.03)
    h = head(p, eyes=0x3F5F7A, lashes=True, lips=(0.86, 0.42, 0.42), jaw=0.88, brow=0.7, nose=0.82, chin=0.85, brows=0.75)
    tied_hair(p, h, bun=0.05)


def woman_jumper(p):
    """Loose jumper, slim jeans, bobbed hair, tote bag."""
    trousers(p, wide=0.88, room=0.004)
    shoes(p, 'trainer', 0xF2F0EC)
    body = top(p, room=0.024, low=0.84, cuff=-0.006, wide=1.1, tris=760, bust=0.9)
    for y in (0.853,):
        p.on(body, [(y + 0.03, -0.15, 0.15), (y, -0.15, 0.15)], TOP, lift=0.004, cols=6, paint=lambda v: (0.85, 0.85, 0.85), far=False)
    collar(p, TOP, 0.008, 0.04, 0.004, drop=0.004)
    handbag(p, 0xE4D9C0, side=-1, low=0.04)
    neck(p)
    hands(p)
    h = head(p, eyes=0x4A3324, lashes=True, lips=(0.88, 0.5, 0.48), jaw=0.92, brow=0.7, nose=0.85, chin=0.88, brows=0.8)
    long_hair(p, h, 0.17, width=0.094, depth=0.055, forward=False, tris=380, thick_=0.024, hairline=line((0, 26), (25, 24), (45, 10), (62, -24), (80, -38), (110, -44), (180, -48)))


def woman_sport(p):
    """Zipped running top, leggings, ponytail."""
    trousers(p, wide=0.84, room=0.002)
    shoes(p, 'trainer', 0xEB5E7A, 0xFFFFFF, sock=0xF4F4F0)
    body = top(p, room=0.008, low=0.88, cuff=0.0, tris=720)
    p.on(body, [(1.36, -0.005, 0.005), (1.1, -0.005, 0.005), (0.9, -0.005, 0.005)], 'Zip', color=0xE8ECEF, lift=0.006, cols=1, far=False)
    for s in (1, -1):
        p.on(body, [(1.24, s * 0.108, s * 0.128), (1.1, s * 0.1, s * 0.116), (0.98, s * 0.1, s * 0.115), (0.89, s * 0.13, s * 0.145)], 'Zip', lift=0.006, cols=1)
    collar(p, TOP, 0.006, 0.05, 0.003, drop=0.004)
    neck(p)
    hands(p, grip=0.5)
    h = head(p, eyes=0x55422E, lashes=True, jaw=0.9, brow=0.7, nose=0.85, chin=0.88, brows=0.8)
    tied_hair(p, h, tail=0.24)


def woman_old(p):
    """Coat to the knee, beret, glasses, shopping."""
    bare_legs(p, 0.7, 'ThickTights', 0x5A4A44)
    shoes(p, 'shoe', 0x3A2A26, 0x17100D)
    body = top(p, room=0.028, low=0.84, tris=720, belly=((0, 1.0, 0.03), (0.14, 0.15, 0.1)))
    skirt(p, 0.92, 0.46, 0.12, TOP, room=0.032, folds=0.012, belly=0.012)
    p.on(body, [(1.34, -0.006, 0.006), (1.1, -0.006, 0.006), (0.86, -0.006, 0.006)], TOP, lift=0.006, cols=1, paint=lambda v: (0.6, 0.6, 0.6), far=False)
    buttons(p, body, [1.28, 1.18, 1.08, 0.98, 0.88], 0.022, 0x2B2320, 0.011)
    collar(p, TOP, 0.016, 0.05, 0.018, drop=0.03, wide=1.15)
    neck(p)
    hands(p, grip={'L': 0.85, 'R': 0.1})
    shopping_bag(p, 1, 0x39694B)
    h = head(p, eyes=0x5B7482, nose=1.05, jaw=0.98, cheeks=1.1, brows=0.7, smile=2)
    glasses(p, h, dark=False, frame=0x6B3A2A)
    short_hair(p, h, hairline=line((0, 34), (45, 22), (70, -8), (95, -22), (180, -42)), top_=0.004, sides=0.024, seed=3)
    beret(p, h)


# -- taxi passengers (their clothes keep one colour, which is also on their card) -------------------

def regular(p):
    """Blue hooded jacket, jeans, rucksack."""
    trousers(p, 'Jeans', color=0x34495E)
    shoes(p, 'trainer', 0xE8E8E4)
    body = top(p, room=0.02, low=0.92, cuff=-0.006, tris=800)
    p.on(body, [(1.44, -0.02, 0.02), (1.32, -0.014, 0.014), (1.24, -0.003, 0.003)], 'Tee', color=0xECEAE4, lift=0.005, cols=2)
    p.on(body, [(1.24, -0.005, 0.005), (1.1, -0.005, 0.005), (0.935, -0.005, 0.005)], 'ZipDark', color=0x24303C, lift=0.006, cols=1, far=False)
    for s in (1, -1):
        p.on(body, [(1.08, s * 0.08, s * 0.125), (0.99, s * 0.105, s * 0.14)], TOP, lift=0.007, cols=1, paint=lambda v: (0.7, 0.7, 0.7), far=False)
    p.fuse([limb([(0.082 * s, 1.475, 0.02), (0.088 * s, 1.49, -0.05), (0.05 * s, 1.475, -0.115), (0, 1.455, -0.135)], [0.024, 0.034, 0.042, 0.046], segs=10) for s in (1, -1)]
           + [limb([(0.082 * s, 1.475, 0.02), (0.05 * s, 1.45, 0.08), (0.026 * s, 1.40, 0.115)], [0.024, 0.018, 0.012], segs=8) for s in (1, -1)], TOP, ['chest', 'neck'], 240, smooth=3)
    neck(p, 0.01)
    hands(p)
    h = head(p, stubble=0.2)
    short_hair(p, h, top_=0.028, quiff=0.014, messy=0.004)


def suit(p, white_tie=False):
    """Jacket, shirt, tie. The groom gets a bow tie, a flower and satin lapels."""
    trousers(p, 'SuitDark' if white_tie else 'SuitTrousers', color=0x17191E if white_tie else 0x2C343D, wide=0.98)
    shoes(p, 'shoe', 0x121214, 0x08080A)
    body = top(p, room=0.020, low=0.86, cuff=0.0, flare=0.12, tris=820, mat='SuitDark' if white_tie else TOP, color=0x17191E if white_tie else None)
    p.on(body, [(1.45, -0.040, 0.040), (1.38, -0.044, 0.044), (1.26, -0.03, 0.03), (1.12, -0.004, 0.004)], 'Shirt', color=0xF4F5F6, lift=0.005, cols=4)
    for s in (1, -1):
        p.on(body, [(1.462, s * 0.036, s * 0.062), (1.40, s * 0.042, s * 0.088), (1.375, s * 0.043, s * 0.102), (1.26, s * 0.028, s * 0.066), (1.12, s * 0.002, s * 0.012)],
             'Satin' if white_tie else TOP, color=0x2A2D34 if white_tie else None, lift=0.010, cols=2, paint=None if white_tie else (lambda v: (0.8, 0.8, 0.82)))
        p.on(body, [(1.04, s * 0.07, s * 0.13), (1.01, s * 0.072, s * 0.132)], 'SuitDark' if white_tie else TOP, lift=0.006, cols=2, paint=lambda v: (0.7, 0.7, 0.7), far=False)
    p.on(body, [(1.12, -0.002, 0.004), (0.98, 0.0, 0.007), (0.87, -0.012, 0.026)], 'Shadow', color=0x0B0C0E, lift=0.004, cols=1, far=False)
    buttons(p, body, [1.09, 1.02], 0.012, 0x0B0C0E, 0.008)
    collar(p, 'Shirt', 0.004, 0.042, 0.010, drop=0.02)
    if white_tie:
        for s in (1, -1):
            p.add(limb([(0.004 * s, 1.437, 0.094), (0.05 * s, 1.44, 0.09)], [(0.008, 0.012, 0.012), (0.012, 0.024, 0.024)], segs=6), 'BowTie', ['chest', 'neck'], color=0x0B0C0E)
        flower = p.on(body, [(1.35, 0.082, 0.104), (1.325, 0.082, 0.104)], 'Leaf', color=0x3F7A3C, lift=0.014, cols=1, far=False)
        p.add(ball(sum(flower['verts'], Vector()) / 4 + Vector((0, 0.006, 0.006)), (0.018, 0.018, 0.012), segs=8, rows=5), 'Rose', ['chest'], color=0xF6EFF0)
    else:
        p.on(body, [(1.435, -0.013, 0.013), (1.41, -0.010, 0.010), (1.24, -0.021, 0.021), (1.13, -0.008, 0.008)], 'Tie', color=0xA02430, lift=0.012, cols=2)
        p.on(body, [(1.345, 0.09, 0.128), (1.33, 0.09, 0.128)], 'Shirt', lift=0.012, cols=1, far=False)
    neck(p)


def businessman(p):
    suit(p)
    hands(p, grip={'L': 0.9})
    briefcase(p)
    h = head(p, eyes=0x3F5F7A, jaw=1.05, chin=1.15)
    glasses(p, h, dark=False)
    short_hair(p, h, hairline=RECEDING, top_=0.013, sides=0.007)


def late_groom(p):
    suit(p, white_tie=True)
    hands(p)
    h = head(p, brow_lift=2.2, jaw=1.0, smile=-0.5)
    short_hair(p, h, top_=0.026, sides=0.006, quiff=0.018)


def thrill_seeker(p):
    """Red mohawk, sleeveless denim over a bright T-shirt, ripped jeans, boots."""
    trousers(p, 'BlackJeans', color=0x24272E, wide=0.9)
    shoes(p, 'boot', 0x1D1D20, 0x0B0B0C)
    bare_arms(p, 0.4)
    body = top(p, sleeves=0.6, room=0.010, low=0.92, tris=800, cuff=0.004)
    vest = p.fuse(trunk_shapes(p, 0.024, 0.93), 'Denim', TRUNK, 420, color=0x4C5F78)
    p.on(vest, [(1.46, -0.055, 0.055), (1.38, -0.062, 0.062), (1.2, -0.055, 0.055), (0.935, -0.05, 0.05)], TOP, lift=0.004, cols=4)
    p.on(vest, [(1.3, -0.022, 0.022), (1.255, -0.034, 0.034), (1.21, -0.012, 0.012), (1.17, -0.03, 0.004)], 'Bolt', color=0xFFE45C, lift=0.009, cols=1)
    p.on(vest, [(1.36, -0.09, 0.09), (1.2, -0.09, 0.09)], 'Bolt', lift=0.006, cols=2, back=True, far=False)
    for s in (1, -1):
        p.on(vest, [(1.45, s * 0.052, s * 0.09), (1.37, s * 0.062, s * 0.098), (1.33, s * 0.062, s * 0.066)], 'Denim', lift=0.010, cols=1, paint=lambda v: (0.8, 0.8, 0.8))
    belt(p, 0.945, 0.03, 0x111113, 0xC8CDD2)
    for y in (0.53, 0.66):
        p.add(box((0.092, y, 0.071), (0.05, 0.012, 0.004)), SKIN, ['thigh.L', 'shin.L'], far=False)
    for side, n in SIDES:
        a, b = p.rig.joints[f'foreArm.{n}'], p.rig.joints[f'hand.{n}']
        p.add(limb([a.lerp(b, 0.8), a.lerp(b, 0.94)], [0.034, 0.033], segs=9), 'Belt111113', f'foreArm.{n}', far=False)
    neck(p, 0.02)
    hands(p)
    h = head(p, eyes=0x3F6B4A, stubble=0.45, brow=1.15)
    short_hair(p, h, top_=0.004, sides=0.003, mat='Shaved', segs=24, rows=5)
    c = h.centre
    spikes = []
    for i in range(9):
        a = math.radians(lerp(62, -48, i / 8))
        d = Vector((0, math.cos(a), math.sin(a)))
        spikes.append(limb([c + d * 0.09, c + d * 0.15 + Vector((0, 0, -0.006)), c + d * lerp(0.2, 0.185, abs(i - 3) / 5) + Vector((0, 0, -0.016))], [(0.017, 0.024, 0.024), (0.012, 0.02, 0.02), 0.003], segs=6))
    for sp in spikes:
        p.add(sp, HAIR, 'head', angle=60)
    glasses(p, h, big=1.05)


def grandma(p):
    """Knitted cardigan, long skirt, grey bun, glasses, handbag in the hand."""
    bare_legs(p, 0.55, 'Stockings', 0xA98B72)
    shoes(p, 'shoe', 0x4A3230, 0x17100D)
    skirt(p, 1.0, 0.36, 0.17, 'OldSkirt', folds=0.03, room=0.012, color=0x6A4C7A)
    body = top(p, room=0.022, low=0.84, tris=760, belly=((0, 1.0, 0.03), (0.135, 0.15, 0.1)))
    p.on(body, [(1.34, -0.032, 0.032), (1.26, -0.026, 0.026), (1.12, -0.006, 0.006)], 'Blouse', color=0xF1ECE2, lift=0.005, cols=2)
    p.on(body, [(1.12, -0.005, 0.005), (0.86, -0.005, 0.005)], TOP, lift=0.006, cols=1, paint=lambda v: (0.6, 0.6, 0.6), far=False)
    buttons(p, body, [1.08, 1.0, 0.92], 0.018, 0xF2E6C8, 0.009)
    for s in (1, -1):
        p.on(body, [(0.98, s * 0.075, s * 0.13), (0.9, s * 0.08, s * 0.135)], TOP, lift=0.009, cols=1, paint=lambda v: (0.84, 0.84, 0.84), far=False)
    collar(p, 'Blouse', 0.010, 0.03, 0.012, wide=1.08, drop=0.02)
    for i in range(11):
        a = math.radians(-70 + 14 * i)
        p.add(ball((math.sin(a) * 0.062, 1.355 - 0.03 * math.cos(a), 0.028 + 0.066 * math.cos(a)), 0.007, segs=6, rows=4), 'Pearl', ['chest', 'neck'], color=0xF7F1E3, far=False)
    neck(p)
    hands(p, grip={'L': 0.9, 'R': 0.05})
    p.add(held(p, 1, box((-0.005, -0.235, 0), (0.085, 0.17, 0.24), 0.022, taper=(0.6, 0.85))), 'Bag5A2E3A', 'hand.L', color=0x5A2E3A, angle=50)
    p.add(held(p, 1, limb([(-0.005, -0.16, 0.07), (-0.005, -0.105, 0.035), (-0.005, -0.105, -0.035), (-0.005, -0.16, -0.07)], [0.007] * 4, segs=5)), 'Bag5A2E3A', 'hand.L', far=False)
    h = head(p, eyes=0x5B7482, nose=1.05, jaw=0.98, cheeks=1.2, brows=0.7, smile=3)
    glasses(p, h, dark=False, big=1.05, frame=0x8A6A3A)
    tied_hair(p, h, bun=0.056, hairline=line((0, 38), (45, 20), (70, -6), (95, -20), (180, -42)))


def tourist(p):
    """Flowered shirt, shorts, sun hat, camera, socks in sandals."""
    trousers(p, 'Khaki', end=0.47, wide=1.15, hem=0.082, tris=560, color=0xC8AD7F, room=0.012)
    bare_legs(p, 0.6)
    shoes(p, 'flat', 0x6B4A2F, 0x2A1C12, sock=0xF4F4F0)
    bare_arms(p, 0.5)
    body = top(p, sleeves=0.72, room=0.02, low=0.88, cuff=0.008, tris=900, belly=((0, 1.07, 0.05), (0.135, 0.13, 0.095)))
    rng = random.Random(5)
    for i in range(16):
        x, y = rng.uniform(-0.12, 0.12), 0.93 + 0.032 * i
        r = rng.uniform(0.011, 0.018)
        if abs(x) > 0.02:
            p.on(body, [(y + r, x - r * 0.5, x + r * 0.5), (y + r * 0.3, x - r, x + r), (y - r * 0.4, x - r, x + r), (y - r, x - r * 0.4, x + r * 0.4)], ('Flower1', 'Flower2')[i % 2],
                 color=(0xFFF3D0, 0xFF8A65)[i % 2], lift=0.006, cols=1, back=i % 3 == 0, far=False)
    p.on(body, [(1.44, -0.03, 0.03), (1.38, -0.018, 0.018), (1.33, -0.002, 0.002)], SKIN, lift=0.004, cols=2)
    collar(p, TOP, 0.012, 0.032, 0.014, drop=0.034, wide=1.1)
    for s in (1, -1):
        p.on(body, [(1.44, s * 0.066, s * 0.076), (1.34, s * 0.05, s * 0.06), (1.22, s * 0.03, s * 0.04)], 'Strap', color=0x23262B, lift=0.012, cols=1)
    p.add(box((0, 1.19, 0.185), (0.13, 0.085, 0.055), 0.01), 'Camera', ['chest'], color=0x23262B, angle=40)
    p.add(turned(limb([(0, 1.19, 0.2), (0, 1.19, 0.262)], [0.034, 0.032], segs=12), 0, 'X'), 'Camera', ['chest'], angle=40)
    p.add(limb([(0, 1.19, 0.2625), (0, 1.19, 0.2635)], [0.025, 0.025], segs=12), 'Lens', ['chest'], color=0x5C7FA8, far=False)
    backpack(p, 0xD9822B, 0x5A3412)
    neck(p, 0.02)
    hands(p)
    h = head(p, eyes=0x3F5F7A, nose=1.15, cheeks=1.2, smile=4)
    short_hair(p, h, top_=0.008, sides=0.009)
    sun_hat(p, h)


def celebrity(p):
    """Golden dress, white fur stole, huge sunglasses, long blonde hair, heels."""
    bare_legs(p, 0.8)
    shoes(p, 'heel', 0xE8C86A, 0x8A6A2A)
    bare_arms(p, 0.0)
    body = p.fuse(trunk_shapes(p, 0.007, 0.80), TOP, TRUNK, 520, smooth=4)
    skirt(p, 0.93, 0.40, 0.03, TOP, room=0.007, folds=0.01)
    rng = random.Random(2)
    for i in range(26):
        x, y = rng.uniform(-0.11, 0.11), rng.uniform(0.84, 1.26)
        p.on(body, [(y + 0.006, x - 0.001, x + 0.001), (y, x - 0.005, x + 0.005), (y - 0.006, x - 0.001, x + 0.001)], 'Glitter', color=0xFFF7D0, lift=0.004, cols=1, far=False)
    belt(p, 0.985, 0.011, 0xB98A2E, 0xFFF1B8, 0.026)
    # Fur cape round the shoulders
    cape = [(1.365, 0.075, 0.066, 0.075), (1.335, 0.135, 0.092, 0.108), (1.285, 0.196, 0.118, 0.132), (1.225, 0.222, 0.142, 0.144), (1.165, 0.222, 0.146, 0.146), (1.14, 0.200, 0.128, 0.13)]
    fluff = []
    for y, w, f, b in cape[1:5]:
        for i in range(17):
            a = math.tau * (i + rng.random() * 0.6) / 17
            fluff.append(ball((math.cos(a) * w * 0.97, y + rng.uniform(-0.02, 0.02), math.sin(a) * (f if math.sin(a) > 0 else b) * 0.97), rng.uniform(0.022, 0.032), segs=7, rows=5))
    p.fuse([trunk(cape), *fluff], 'Fur', ['chest', 'neck', 'shoulder.L', 'shoulder.R', 'upperArm.L', 'upperArm.R'], 900, voxel=0.01, smooth=2, color=0xF7F3EC, angle=180)
    neck(p, 0.045)
    hands(p)
    h = head(p, eyes=0x3F6B8A, lashes=True, lips=(0.86, 0.20, 0.24), jaw=0.88, brow=0.65, nose=0.8, chin=0.85, brows=0.7)
    glasses(p, h, big=1.25)
    long_hair(p, h, 0.40, width=0.098, depth=0.052, wavy=2, thick_=0.026, forward=True, tris=520)
    for side in (1, -1):
        p.add(limb([h.centre + Vector((0.085 * side, -0.03, 0.0)), h.centre + Vector((0.086 * side, -0.075, 0.002))], [0.004, 0.009], segs=6), 'Brass', 'head', color=0xD2B45A, far=False)


# -- onewheel riders -------------------------------------------------------------------------------

def fat_man(p):
    """Big belly in an orange shirt, shorts, blue cap, beard and sunglasses."""
    trousers(p, 'Shorts', end=0.45, wide=1.3, hem=0.095, room=0.026, tris=620, belly=0.05, color=0x455A64)
    bare_legs(p, 0.6)
    shoes(p, 'trainer', 0xF5F5F5, 0xFF7043, sock=0xF4F4F0)
    bare_arms(p, 0.45)
    belly = ((0, 1.08, 0.07), (0.225, 0.215, 0.195), (0, 1.24, 0.03), (0.205, 0.17, 0.155))
    body = top(p, sleeves=0.75, room=0.042, low=0.92, belly=belly, wide=1.12, cuff=0.004, tris=760, mat='RiderOrange', color=0xFF7043)
    p.on(body, [(1.27, -0.075, 0.075), (1.19, -0.09, 0.09), (1.11, -0.075, 0.075)], 'PrintCream', color=0xFFF0D8, lift=0.006, cols=4)
    p.on(body, [(1.245, -0.05, 0.05), (1.19, -0.062, 0.062), (1.135, -0.05, 0.05)], 'PrintBlue', color=0x0288D1, lift=0.010, cols=4)
    neck(p)
    hands(p)
    h = head(p, jaw=1.22, width=1.07, cheeks=1.45, nose=1.2, chin=1.3)
    glasses(p, h)
    beard(p, h, 0.024)
    short_hair(p, h, top_=0.006, sides=0.011)
    cap(p, h, 0x0288D1, logo=0xFFFFFF)


def pregnant_woman(p):
    """Pink maternity dress over leggings, long brown hair."""
    trousers(p, 'Leggings', wide=0.84, room=0.002, tris=620, color=0x263238)
    shoes(p, 'trainer', 0xF5F5F5, 0xEC407A)
    bare_arms(p, 0.3)
    belly = ((0, 1.02, 0.085), (0.138, 0.175, 0.14))
    body = top(p, sleeves=0.5, room=0.010, low=0.86, belly=belly, tris=820, bust=1.12, mat='RiderPink', color=0xEC407A, wide=1.1)
    skirt(p, 0.955, 0.58, 0.26, 'RiderPink', folds=0.05, room=0.026, belly=0.108)
    p.on(body, [(1.150, -0.12, 0.12), (1.130, -0.12, 0.12)], 'RiderWhite', color=0xFFF3F7, lift=0.006, cols=6)
    neck(p, 0.02)
    hands(p)
    h = head(p, eyes=0x4B6A4E, lashes=True, lips=(0.86, 0.42, 0.42), jaw=0.92, brow=0.7, nose=0.85, chin=0.88, brows=0.75, smile=4)
    long_hair(p, h, 0.33, wavy=1, forward=False, tris=460)


def skinny_man(p):
    """All in black, very thin, very big ears."""
    trousers(p, 'RiderBlack', wide=0.72, room=0.0, color=0x15171B, tris=700)
    shoes(p, 'trainer', 0xF5F5F5, 0xFFFFFF)
    bare_arms(p, 0.45)
    s = 0.86
    rows = [(y, w * s, f * s * 0.92, b * s * 0.92) for y, w, f, b in TRUNK_ROWS['man']]
    body = p.fuse([trunk(rows)] + sleeve_shapes(p, 0.68, 0.004, 1.05), 'RiderBlack', TRUNK + [b for b in ARMS if 'hand' not in b], 850)
    p.on(body, [(1.29, -0.04, 0.04), (1.21, -0.04, 0.04)], 'PrintGreen', color=0x76FF03, lift=0.005, cols=2)
    p.on(body, [(1.275, -0.028, 0.028), (1.225, -0.028, 0.028)], 'RiderBlack', lift=0.008, cols=2)
    neck(p)
    hands(p)
    h = head(p, jaw=0.88, width=0.94, cheeks=0.85, nose=1.3, chin=1.0, big_ears=1.95, brow_lift=2.0, smile=1)
    short_hair(p, h, top_=0.018, sides=0.006, quiff=0.012, messy=0.004)


# -- the board -------------------------------------------------------------------------------------

BOARD_RADIUS = 0.16


def board():
    """A onewheel: fat tyre between two foot pads. The game turns the wheel and tints 'Accent'."""
    rig = Rig('board', 1, 0, 0)
    b = Person('Board', rig)
    y = BOARD_RADIUS
    for s in (1, -1):
        # Rails rise a little to both ends
        b.add(skinned_rings([[Vector((s * 0.125 + dx, y + 0.012 + dy + 0.10 * max(0, abs(z) - 0.27), z)) for dx, dy in ((-0.017, -0.026), (0.017, -0.026), (0.02, 0), (0.017, 0.024), (-0.017, 0.024))]
                             for z in (-0.41, -0.36, -0.27, -0.12, 0.12, 0.27, 0.36, 0.41)]), 'Rail', None, color=0x4A525C, angle=35)
        for z in (-0.33, -0.2, 0.2, 0.33):
            b.add(turned(limb([(s * 0.143, y + 0.012, z), (s * 0.149, y + 0.012, z)], [0.008, 0.008], segs=6), 0, 'X'), 'Bolts', None, color=0xC9D0D6)
    for s in (1, -1):
        pads = []
        for z, up in ((0.135, 0.0), (0.27, 0.0), (0.36, 0.012), (0.425, 0.034)):
            w = 0.118 if z < 0.4 else 0.098
            pads.append([Vector((x * w, y + 0.012 + up + dy, z * s)) for x, dy in ((-1, 0.0), (1, 0.0), (1.05, 0.03), (0.9, 0.052), (-0.9, 0.052), (-1.05, 0.03))])
        b.add(skinned_rings(pads), 'Pad', None, color=0x22262B, angle=40)
        grip = [[Vector((x * 0.102, y + 0.0655 + up, z * s)) for x in (-1, 1)] for z, up in ((0.15, 0.0), (0.27, 0.0), (0.36, 0.012), (0.405, 0.026))]
        verts = [v for r in grip for v in r]
        faces = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(3)]
        n = (verts[1] - verts[0]).cross(verts[3] - verts[0])
        b.add((verts, faces if n.y > 0 else [f[::-1] for f in faces]), 'Grip', None, color=0x3A4149)
        for x in (-0.06, 0.0, 0.06):  # chevrons on the grip
            zs = [0.2 * s, 0.225 * s]
            quad = [Vector((x - 0.02, y + 0.0665, zs[0])), Vector((x, y + 0.0665, zs[1])), Vector((x, y + 0.0665, zs[1] + 0.012 * s)), Vector((x - 0.02, y + 0.0665, zs[0] + 0.012 * s))]
            quad2 = [Vector((2 * x - v.x, v.y, v.z)) for v in quad]
            for q in (quad, quad2):
                up = (q[1] - q[0]).cross(q[2] - q[0]).y > 0
                b.add((q, [[0, 1, 2, 3] if up else [3, 2, 1, 0]]), 'Accent', None)
        b.add(box((0, y + 0.018, 0.416 * s), (0.17, 0.02, 0.03), 0.004), 'LampFront' if s > 0 else 'LampBack', None, color=0xE8FFFF if s > 0 else 0xFF2A2A)
    # Fender over the wheel
    rings = []
    for i in range(11):
        a = math.radians(lerp(28, 152, i / 10))
        c, q = math.cos(a), math.sin(a)
        rings.append([Vector((x, y + q * r, c * r)) for x, r in ((-0.112, BOARD_RADIUS + 0.012), (-0.112, BOARD_RADIUS + 0.022), (-0.08, BOARD_RADIUS + 0.03), (0.08, BOARD_RADIUS + 0.03),
                                                                 (0.112, BOARD_RADIUS + 0.022), (0.112, BOARD_RADIUS + 0.012))])
    b.add(skinned_rings(rings), 'Accent', None, angle=40)

    w = Person('BoardWheel', rig)
    profile = [(-0.088, 0.075), (-0.092, 0.118), (-0.084, 0.143), (-0.055, 0.157), (0, 0.16), (0.055, 0.157), (0.084, 0.143), (0.092, 0.118), (0.088, 0.075)]
    segs = 26
    rows = []
    for x, r in profile:
        rows.append([Vector((x, math.sin(math.tau * i / segs) * (r - (0.004 if i % 2 and r > 0.14 else 0)), math.cos(math.tau * i / segs) * (r - (0.004 if i % 2 and r > 0.14 else 0)))) for i in range(segs)])
    w.add(skinned_rings(rows), 'Tyre', None, color=0x1B1D21, angle=60)
    for s in (1, -1):
        w.add(limb([(0.07 * s, 0, 0), (0.09 * s, 0, 0), (0.097 * s, 0, 0)], [0.076, 0.074, 0.05], segs=16), 'Hub', None, color=0xB9C2CB, angle=40)
        for i in range(5):
            a = math.tau * i / 5
            w.add(turned(box((0.095 * s, 0.045, 0), (0.008, 0.05, 0.016), 0.002), math.degrees(a), 'X'), 'Accent', None)
    return b, w


def finish_plain(p, origin=(0, 0, 0)):
    """Like Person.finish for something without a skeleton."""
    for part in p.parts:
        part['weights'] = lambda v: {}
    from mathutils.bvhtree import BVHTree
    obj = p.build(p.name, p.parts, None, BVHTree.FromPolygons(*p.joined(p.parts)), 32, 0.5)
    obj.modifiers.clear()
    obj.vertex_groups.clear()
    return obj


# Default colours of what the game tints, only to look at the models in Blender
DEFAULTS = {SKIN: 0xEFC19D, HAIR: 0x4A3020, TOP: 0x3E7CB1, BOTTOM: 0x3A4657, 'Shaved': 0x6A4A3A, 'Accent': 0x00E5FF}

PEOPLE = {
    'manJacket': (MAN, man_jacket), 'manHoodie': (MAN, man_hoodie), 'manShirt': (MAN, man_shirt), 'manSummer': (MAN, man_summer), 'manOld': (MAN, man_old),
    'womanCoat': (WOMAN, woman_coat), 'womanDress': (WOMAN, woman_dress), 'womanJumper': (WOMAN, woman_jumper), 'womanSport': (WOMAN, woman_sport),
    'womanOld': (WOMAN, woman_old),
    'regular': (MAN, regular), 'businessman': (MAN, businessman), 'thrillSeeker': (MAN, thrill_seeker), 'grandma': (WOMAN, grandma), 'tourist': (MAN, tourist),
    'celebrity': (WOMAN, celebrity), 'lateGroom': (MAN, late_groom),
    'fatMan': (MAN, fat_man), 'pregnantWoman': (WOMAN, pregnant_woman), 'skinnyMan': (MAN, skinny_man),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    names = [a for a in args if a in PEOPLE] or list(PEOPLE)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from peoplekit import material
    for name, color in DEFAULTS.items():
        material(name, color)
    armatures = {}
    for rig in (MAN, WOMAN):
        armatures[rig.name] = make_armature(rig)
    total = 0
    for name in names:
        rig, build = PEOPLE[name]
        p = Person(name, rig)
        build(p)
        near, far = p.finish(armatures[rig.name])
        counts = [sum(len(f.vertices) - 2 for f in o.data.polygons) for o in (near, far)]
        total += sum(counts)
        print(f'{name}: {counts[0]} triangles, {counts[1]} from far away')
    b, w = board()
    finish_plain(b)
    finish_plain(w).location = (0, 0, BOARD_RADIUS)
    for rig in (MAN, WOMAN):
        animate(armatures[rig.name], rig)
    armatures['man']['deck'] = DECK
    print(f'{total} triangles in all')
    bpy.context.scene.render.fps = 30
    if '--no-save' not in args:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'people.blend'), compress=True)
    export_glb(next((a[6:] for a in args if a.startswith('--out=')), None))


if __name__ == '__main__':
    main()
