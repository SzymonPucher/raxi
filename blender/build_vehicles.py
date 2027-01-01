"""Models every car in the game and writes vehicles.blend plus the GLB the game loads.

    blender -b -P blender/build_vehicles.py            (Blender 5.x)
    python blender/build_vehicles.py                   (or with `pip install bpy`)

Pass names to build only some of them while iterating: `... -- taxi sedan --no-save`.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from carkit import Vehicle, curve, lerp, rotate, stations, to_blender  # noqa: E402
from export_vehicles import export_glb  # noqa: E402


def standard_ring(c, floor_inset=0.1):
    """Car body cross-section from named curves of z (see the taxi for what each one shapes)."""

    def ring(z):
        yb, ws, wm, ym = c['floor'](z), c['sill_w'](z), c['side_w'](z), c['side_y'](z)
        wsh, ysh = c['shoulder_w'](z), c['shoulder_y'](z)
        return [
            (0, yb),
            (ws - floor_inset, yb),
            (ws, yb + 0.05),
            (lerp(ws, wm, 0.62), lerp(yb + 0.05, ym, 0.5)),
            (wm, ym),
            (lerp(wm, wsh, 0.42), lerp(ym, ysh, 0.6)),
            (wsh, ysh),
            (c['crest_w'](z), c['crest_y'](z)),
            (c['inner_w'](z), c['inner_y'](z)),
            (c['inner_w'](z) * 0.5, lerp(c['inner_y'](z), c['centre_y'](z), 0.7)),
            (0, c['centre_y'](z)),
        ]

    return ring


# -- wheels ------------------------------------------------------------------------------------


def build_wheel(name, radius, width, rim_radius, spokes, segs, spoke_mat='Rim', twin=False, dish=0.05,
                spoke_width=0.075, disc=True):
    """Wheel on the X axis, outer face towards +X. Steel dish instead of spokes when spokes == 0."""
    v = Vehicle(name)
    h = width / 2
    v.lathe(
        [(rim_radius, -h + 0.015), (radius - 0.03, -h), (radius, -h + 0.03), (radius, h - 0.03), (radius - 0.03, h),
         (rim_radius + 0.012, h - 0.008), (rim_radius, h - 0.012), (rim_radius - 0.022, h - 0.014),
         (rim_radius - 0.034, h - 0.05), (rim_radius - 0.05, -h + 0.04)],
        ['Tire'] * 5 + ['Tire', spoke_mat, spoke_mat, 'RimDark'], segs=segs)
    if spokes:
        v.lathe([(0, -h + 0.05), (rim_radius - 0.03, -h + 0.05)], 'Well', segs=segs)
        if disc:
            v.lathe([(rim_radius * 0.35, h - 0.12), (rim_radius * 0.8, h - 0.12)], 'Steel', segs=segs)
        r0, r1 = rim_radius * 0.14, rim_radius - 0.026
        x0, x1 = h - dish, h - 0.02
        for i in range(spokes):
            ang = 360 * i / spokes
            for offset in ((-1, 1) if twin else (0,)):
                w0, w1 = spoke_width * (0.55 if twin else 1), spoke_width * (0.5 if twin else 0.72)
                c0, c1 = offset * w0 * 0.55, offset * spoke_width * 0.95
                pts = []
                for r, x, w, c, t in ((r0, x0, w0, c0, 0.05), (r1, x1, w1, c1, 0.03)):
                    pts += [(x - t, r, c - w / 2), (x - t, r, c + w / 2), (x, r, c + w * 0.36), (x, r, c - w * 0.36)]
                pts = [rotate(p, (ang, 0, 0)) for p in pts]
                v.add(pts, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], spoke_mat, fix_normals=False)
        v.lathe([(rim_radius * 0.24, x0 - 0.04), (rim_radius * 0.22, x0 + 0.004), (rim_radius * 0.12, x0 + 0.012),
                 (0, x0 + 0.012)], [spoke_mat, spoke_mat, 'Trim'], segs=max(10, segs // 2))
    else:
        v.lathe(
            [(rim_radius - 0.05, h - 0.09), (rim_radius * 0.72, h - 0.03), (rim_radius * 0.5, h - 0.035),
             (rim_radius * 0.36, h - 0.0), (rim_radius * 0.3, h + 0.012), (0, h + 0.016)],
            [spoke_mat, spoke_mat, spoke_mat, 'Steel', 'Steel'], segs=segs)
        for i in range(8):
            p = rotate((h - 0.045, rim_radius * 0.8, 0), (45 * i, 0, 0))
            v.cylinder(p, rim_radius * 0.085, 0.02, 'Well', segs=6)
    return v.bake(own_materials=(), ground=False, ao_strength=0.7, samples=32)


def finish(v, wheel, axles, track, own_materials, samples=48):
    """Bakes a vehicle and parents its wheels, which the game replaces with spinning ones."""
    spots = []
    for tag, z, y in axles:
        for side, letter in ((1, 'r'), (-1, 'l')):
            m = Matrix.Translation(to_blender((side * track, y, z)))
            if side < 0:
                m = m @ Matrix.Rotation(3.141592653589793, 4, 'Z')
            spots.append((f'{v.name}_wheel_{tag}{letter}', m))
    obj = v.bake(own_materials, occluders=[(wheel, [m for _, m in spots])], samples=samples)
    for name, m in spots:
        w = bpy.data.objects.new(name, wheel.data)
        w.matrix_world = m
        w.parent = obj
        bpy.context.scene.collection.objects.link(w)
    return obj


# -- taxi --------------------------------------------------------------------------------------

TAXI_MATERIALS = ('Paint', 'Glass', 'Roof', 'Headlight', 'Reverse', 'BrakeLight', 'BlinkerLeft', 'BlinkerRight',
                  'Checker', 'Sign', 'Plate')


def ramp(a, b, x):
    """Smooth 0..1 step from a to b."""
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def build_taxi():
    """Taxi in the shape of a 2020 Mazda 6 saloon.

    Real car: 4870 x 1840 x 1450 mm, wheelbase 2830 mm. Here the wheels sit where the physics has them
    (z +-1.42, radius 0.36, see vehicle.ts) and the overhangs are evened out so the car is centred.
    Lamp, grille and boot outlines were measured from photos of the real car.
    """
    wheel = build_wheel('taxi_wheel', 0.36, 0.235, 0.27, 5, 32, dish=0.035, spoke_width=0.066, twin=True)
    v = Vehicle('taxi')
    c = {
        'floor': curve([(-2.4, 0.22), (-2.1, 0.19), (1.9, 0.19), (2.47, 0.27)]),
        'sill_w': curve([(-2.4, 0.5), (-2.34, 0.62), (-2.2, 0.74), (-1.95, 0.83), (-1.42, 0.875), (1.42, 0.88),
                         (2.0, 0.85), (2.25, 0.79), (2.39, 0.715), (2.45, 0.645), (2.47, 0.57)]),
        'side_w': curve([(-2.4, 0.53), (-2.34, 0.67), (-2.2, 0.795), (-1.95, 0.885), (-1.7, 0.92), (-1.42, 0.935),
                         (-0.9, 0.918), (-0.2, 0.905), (0.5, 0.908), (1.0, 0.922), (1.42, 0.938), (1.9, 0.92),
                         (2.15, 0.88), (2.3, 0.83), (2.4, 0.765), (2.45, 0.695), (2.47, 0.62)]),
        'side_y': curve([(-2.4, 0.5), (-1.42, 0.58), (0, 0.56), (1.42, 0.62), (2.47, 0.56)]),
        'shoulder_w': curve([(-2.4, 0.51), (-2.34, 0.635), (-2.2, 0.755), (-1.95, 0.845), (-1.42, 0.905), (-0.2, 0.882),
                             (0.6, 0.878), (1.42, 0.86), (1.9, 0.835), (2.15, 0.81), (2.3, 0.775), (2.4, 0.72), (2.45, 0.655), (2.47, 0.585)]),
        'shoulder_y': curve([(-2.4, 0.7), (-2.2, 0.765), (-1.9, 0.83), (-1.42, 0.885), (-0.9, 0.9), (-0.2, 0.9),
                             (0.6, 0.92), (1.4, 0.955), (1.9, 0.98), (2.3, 0.985), (2.47, 0.95)]),
        'crest_w': curve([(-2.4, 0.45), (-2.2, 0.68), (-1.9, 0.775), (-1.42, 0.825), (-0.6, 0.84), (0.6, 0.84),
                          (1.4, 0.8), (1.9, 0.765), (2.25, 0.725), (2.4, 0.67), (2.45, 0.61), (2.47, 0.54)]),
        'crest_y': curve([(-2.4, 0.76), (-2.2, 0.825), (-1.9, 0.892), (-1.42, 0.945), (-0.9, 0.958), (-0.2, 0.955),
                          (0.6, 0.98), (1.4, 1.035), (1.9, 1.062), (2.3, 1.06), (2.47, 1.02)]),
        'inner_w': curve([(-2.4, 0.33), (-1.9, 0.52), (-1.42, 0.58), (-0.6, 0.66), (1.5, 0.65), (2.3, 0.6), (2.45, 0.52), (2.47, 0.45)]),
        'inner_y': curve([(-2.4, 0.785), (-2.2, 0.84), (-1.9, 0.892), (-1.42, 0.938), (-0.9, 0.97), (0.6, 0.99),
                          (1.4, 1.05), (1.9, 1.095), (2.3, 1.1), (2.42, 1.093), (2.47, 1.045)]),
        'centre_y': curve([(-2.4, 0.797), (-2.2, 0.855), (-1.9, 0.91), (-1.42, 0.96), (-0.9, 0.995), (0.6, 0.995),
                           (1.4, 1.055), (1.9, 1.105), (2.3, 1.113), (2.42, 1.105), (2.47, 1.055)]),
    }
    # Pressed character lines: (height along z, depth along z)
    creases = [
        (curve([(-2.1, 0.77), (-1.42, 0.85), (-0.8, 0.8), (0, 0.7), (0.9, 0.58)]),
         curve([(-2.1, 0), (-1.5, 0.008), (-0.8, 0.02), (0.1, 0.016), (0.95, 0)])),
        (curve([(0.2, 0.74), (0.8, 0.83), (1.42, 0.9), (2.2, 0.925)]),
         curve([(0.2, 0), (0.9, 0.013), (1.5, 0.02), (2.25, 0.004)])),
        (curve([(-1.0, 0.33), (0, 0.345), (0.8, 0.4), (1.1, 0.46)]),
         curve([(-1.0, 0), (-0.4, 0.012), (0.6, 0.014), (1.1, 0)])),
    ]

    def sculpt(x, y, z):
        side = ramp(0.6, 0.85, abs(x))
        if side > 0:
            dx = 0.0
            for line, depth in creases:
                d = y - line(z)
                dx += depth(z) * (2.718 ** -((d / 0.045) ** 2) - 0.7 * 2.718 ** -(((d + 0.12) / 0.075) ** 2))
            x += dx * side * (1 if x > 0 else -1)
        # Bonnet: a raised fold on each side, running from the grille corners to the windscreen pillars
        fold = ramp(-2.35, -1.9, z) * (1 - ramp(-1.1, -0.8, z))
        if fold > 0 and y > 0.8:
            d = abs(x) - lerp(0.5, 0.66, (z + 2.35) / 1.55)
            y += fold * 0.014 * 2.718 ** -((d / 0.07) ** 2)
        # Nose: bowed in plan, leaning back from the bumper to the bonnet edge, tucked in at the chin
        f = 1 - ramp(-2.4, -1.75, z)
        lean = 0.1 * max(0.0, (y - 0.44) / 0.32) ** 1.5 + 0.07 * max(0.0, (0.36 - y) / 0.14)
        z += f * (0.09 * (x / 0.55) ** 2 * (abs(x) < 0.55 or 0) + 0.09 * (abs(x) >= 0.55) + lean)
        # Tail: boot lid set in above the bumper, with only a slight lip above it
        r = ramp(1.95, 2.47, z)
        z -= r * (0.075 * ramp(0.6, 0.8, y) * (1 - 0.15 * ramp(0.96, 1.07, y)) + 0.07 * max(0.0, (0.38 - y) / 0.12)
                  + 0.09 * min(1.0, (x / 0.72) ** 2))
        return (x, y, z)

    zs = sorted(stations(-2.4, 2.47, 40, ends=0.5) + [-2.385, 2.41, 2.437, 2.453, 2.463])
    body = v.body(zs, standard_ring(c), lambda j, z: 'Cladding' if j in (0, 1) else 'Paint', refine=3, angle=40,
                  warp=sculpt, cap_cols=8)
    v.add_surface('body', body)

    pillars = [
        ((0, 0.955, -0.9), (0, 1.42, -0.04), (0, 0.02, -0.02)),
        ((0.42, 0.955, -0.84), (0.35, 1.417, -0.01), (0, 0.02, -0.02)),
        ((0.735, 0.94, -0.64), (0.555, 1.4, 0.11), (0.01, 0.02, -0.01)),
        ((0.812, 0.935, -0.51), (0.612, 1.385, 0.2), (0.02, 0.01, 0)),
        ((0.825, 0.935, 0.27), (0.632, 1.4, 0.33), (0.028, 0, 0)),
        ((0.825, 0.935, 0.36), (0.632, 1.4, 0.41), (0.028, 0, 0)),
        ((0.812, 0.945, 1.06), (0.614, 1.387, 0.93), (0.025, 0, 0)),
        ((0.81, 0.947, 1.09), (0.613, 1.386, 0.955), (0.025, 0, 0)),
        ((0.752, 1.04, 1.56), (0.595, 1.376, 1.12), (0.018, 0.005, 0)),
        ((0.655, 1.06, 1.93), (0.545, 1.375, 1.35), (0.01, 0.015, 0.01)),
        ((0.36, 1.075, 2.05), (0.3, 1.39, 1.4), (0, 0.015, 0.01)),
        ((0, 1.08, 2.08), (0, 1.395, 1.41), (0, 0.015, 0.01)),
    ]
    cabin = v.cabin(
        pillars,
        ['ws*', 'ws*', None, 'front', '#Roof', 'rear', '#Roof', 'quarter', None, 'rw*', 'rw*'],
        'Paint', crown=0.032, rows=(0, 0.1, 0.32, 0.55, 0.76, 0.94, 1), roof_rings=(0.95, 0.82, 0.6, 0.3), recess=0.006)
    v.add_surface('cabin', cabin)
    v.add_surface('all', body, cabin)
    v.arches(body, 'body', [(-1.42, 0.36), (1.42, 0.36)], 0.4, half_width=0.95, lip=0.03, proud=0.008, sill=0.21, segs=26,
             depth=0.36)

    front, back, inward = (0, 0, 1), (0, 0, -1), (-1, 0, 0)

    # Shield grille with a studded mesh, cradled by the chrome wing that runs out under the headlights
    grille = [(0.479, 0.25, -0.03), (0.515, 0.35, -0.02), (0.56, 0.415, -0.01), (0.62, 0.455, 0.004),
              (0.675, 0.475, 0.024), (0.712, 0.475, 0.044)]
    v.panel('body', grille, -2.6, front, 'Well', off=0.004, nu=14)
    v.add_surface('grille', v.parts[-1])
    outline = [(w * t / 8, y + bow * (1 - (t / 8) ** 2)) for (y, w, bow), ts in
               ((grille[0], range(-8, 9)), (grille[-1], range(8, -9, -1))) for t in ts]
    outline[17:17] = [(w, y) for y, w, _ in grille[1:-1]]
    outline += [(-w, y) for y, w, _ in grille[-2:0:-1]]
    studs, faces = [], []
    for row in range(13):
        y = 0.462 + row * 0.0235
        for k in range(-13, 14):
            x = (k + 0.5 * (row % 2)) * 0.038
            if not all(inside(outline, x + dx, y + dy) for dx, dy in ((0.02, 0), (-0.02, 0), (0, 0.012), (0, -0.012))):
                continue
            base = len(studs)
            for dx, dy in ((-0.0145, 0.004), (0, -0.006), (0.0145, 0.004), (0, 0.0015)):
                hit, normal = v.cast('grille', (x + dx, y + dy, -2.6), front)
                studs.append(tuple(hit + normal * 0.006))
            faces.append([base + 3, base + 2, base + 1, base])
    v.add(studs, faces, 'Steel')
    v.rail('body', [(0.66, 0.672, -2.2), (0.57, 0.682, -2.3), (0.512, 0.66, -2.4), (0.478, 0.6, -2.5), (0.432, 0.538, -2.6),
                    (0.355, 0.484, -2.6), (0.25, 0.457, -2.6), (0.12, 0.439, -2.6), (0, 0.434, -2.6)], (-0.12, 0, 1),
           width=[0.012, 0.03, 0.058, 0.05, 0.042, 0.036, 0.032, 0.03, 0.03],
           proud=[0.008, 0.014, 0.02, 0.022, 0.024, 0.024, 0.024, 0.024, 0.024])
    emblem(v, 'grille', (0, 0.65, -2.6), front, 0.08, off=0.014)

    # Swept-back headlights that start as a point at the chrome wing: twin projectors in a clear reflector,
    # running light along the bottom, indicator along the top
    lamp_dir = (-0.5, -0.12, 1)
    lamp_low = [(0.55, 0.696, -2.25), (0.66, 0.672, -2.2), (0.776, 0.668, -2.09), (0.865, 0.7, -1.93), (0.892, 0.79, -1.8)]
    lamp_high = [(0.552, 0.71, -2.25), (0.65, 0.76, -2.15), (0.753, 0.794, -2.03), (0.83, 0.81, -1.9), (0.893, 0.815, -1.79)]
    v.blade('body', lamp_low, lamp_high, lamp_dir, 'LampHousing', off=0.006, nu=12, nv=3)
    v.add_surface('lamp', v.parts[-2])
    v.blade('lamp', lamp_low, lamp_high, lamp_dir, 'LampClear', off=0.003, nu=10, nv=2, u=(0.14, 0.93), v=(0.14, 0.7))
    for x, y, z in ((0.688, 0.716, -2.15), (0.785, 0.728, -2.05)):
        disc(v, 'lamp', (x, y, z), lamp_dir, 0.037, 'Trim', off=0.006)
        disc(v, 'lamp', (x, y, z), lamp_dir, 0.027, 'Headlight', off=0.009)
    v.blade('lamp', lamp_low, lamp_high, lamp_dir, 'Headlight', off=0.007, nu=12, nv=1, u=(0.05, 0.9), v=(0.06, 0.17))
    v.blade('lamp', lamp_low, lamp_high, lamp_dir, ('BlinkerRight', 'BlinkerLeft'), off=0.006, nu=10, nv=1, u=(0.2, 0.95),
            v=(0.78, 0.92))

    # Bumper: separate lower intake carrying the plate, chrome blades at its outer ends
    v.panel('body', [(0.298, 0.5, -0.008), (0.33, 0.51, -0.008), (0.372, 0.49, -0.01), (0.4, 0.455, -0.012)], -2.6, front,
            'Well', off=0.005, nu=14)
    for y in (0.325, 0.357):
        v.rail('body', [(0.47, y, -2.6), (0, y - 0.008, -2.6)], front, 0.008, 0.01, mat='DarkMetal')
    v.blade('body', [(0.515, 0.318, -2.4), (0.7, 0.318, -2.25), (0.86, 0.325, -2.05)],
            [(0.5, 0.365, -2.4), (0.7, 0.342, -2.25), (0.868, 0.338, -2.05)], (-0.5, 0, 1), 'Well', off=0.005, nu=7, nv=1)
    v.rail('body', [(0.49, 0.312, -2.4), (0.7, 0.312, -2.25), (0.868, 0.322, -2.05)], (-0.5, 0, 1),
           width=[0.022, 0.018, 0.012], proud=[0.014, 0.014, 0.008])
    z = min(v.cast('body', (0, y, -2.7), front)[0].z for y in (0.29, 0.35, 0.41)) - 0.028
    v.box((0, 0.35, z + 0.012), (0.45, 0.13, 0.02), 'Trim', bevel=0.004)
    v.add([(0.21, 0.292, z - 0.002), (-0.21, 0.292, z - 0.002), (-0.21, 0.408, z - 0.002), (0.21, 0.408, z - 0.002)],
          [[0, 1, 2, 3]], 'Plate', uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])

    # Bonnet and glass
    v.seam('body', [(0.755, 1.3, -0.7), (0.765, 1.3, -1.3), (0.755, 1.3, -1.68), (0.72, 1.3, -1.9), (0.64, 1.3, -2.06),
                    (0.5, 1.3, -2.155), (0.3, 1.3, -2.205), (0, 1.3, -2.22)], (0, -1, 0))
    v.tube([(0.06, 0.995, -0.93), (0.1, 1.015, -0.85), (0.62, 1.03, -0.64)], 0.009, 'Trim', segs=5)
    v.tube([(-0.58, 0.985, -0.82), (-0.52, 1.015, -0.76), (-0.02, 1.03, -0.81)], 0.009, 'Trim', segs=5)
    v.patch('body', [(-0.66, 1.3, -0.84), (0.66, 1.3, -0.84), (0.6, 1.3, -0.95), (-0.6, 1.3, -0.95)], (0, -1, 0), 'Trim',
            off=0.004, nu=8, nv=1, mirror=False)

    # Sides: doors, handles, bright window line, checker band, mirrors
    v.seam('all', [(1.2, 0.95, -0.58), (1.2, 0.8, -0.7), (1.2, 0.4, -0.74), (1.2, 0.28, -0.68), (1.2, 0.25, 0.2),
                   (1.2, 0.26, 0.78), (1.2, 0.42, 0.93), (1.2, 0.66, 1.0), (1.2, 0.82, 1.16), (1.2, 0.965, 1.27)], inward)
    v.seam('body', [(1.2, 0.92, 2.16), (1.2, 0.76, 1.98), (1.2, 0.64, 1.76)], inward)
    v.seam('cabin', [(0.5, 1.7, 1.26), (0.515, 1.7, 0.7), (0.5, 1.7, 0.16)], (0, -1, 0), step=0.05)
    v.seam('all', [(1.2, 0.95, 0.315), (1.2, 0.6, 0.31), (1.2, 0.25, 0.28)], inward)
    def window_line(i, t, dz=0.0):
        bottom, top, bulge = pillars[i]
        x, y, z = (lerp(b, a, t) + c * math.sin(math.pi * t) for b, a, c in zip(bottom, top, bulge))
        return (1.2, y, z + dz)

    loop = [window_line(i, 0.07) for i in (3, 4, 6)]
    loop += [window_line(8, t, 0.016) for t in (0.07, 0.35, 0.65, 0.92)]
    loop += [window_line(i, 0.97) for i in (7, 4)] + [window_line(3, t, -0.012) for t in (0.95, 0.7, 0.4, 0.07)]
    v.rail('all', loop, inward, proud=0.007, step=0.08,
           width=[0.02, 0.02, 0.024, 0.03, 0.026, 0.022, 0.018, 0.014, 0.013, 0.013, 0.013, 0.013, 0.014])
    for z in (0.17, 1.0):
        v.patch('body', [(1.2, 0.808, z + 0.095), (1.2, 0.808, z - 0.095), (1.2, 0.836, z - 0.095), (1.2, 0.836, z + 0.095)],
                inward, 'Paint', off=0.024, nu=4, nv=1, rounded=0.3)
    v.patch('body', [(1.2, 0.6, 0.88), (1.2, 0.6, -0.86), (1.2, 0.71, -0.86), (1.2, 0.71, 0.93)], inward, 'Checker',
            off=0.004, nu=14, nv=3, uv=(0, 0, 3.6, 1))
    v.box((0.962, 1.045, -0.43), (0.21, 0.125, 0.12), 'Paint', bevel=0.032, segs=2, taper=(0.9, 0.75), mirror=True)
    v.box((0.962, 1.045, -0.366), (0.17, 0.09, 0.012), 'Glass', bevel=0.003, mirror=True)
    v.box((0.85, 0.99, -0.43), (0.14, 0.03, 0.07), 'Roof', bevel=0.008, rot=(0, 0, 12), mirror=True)
    for side, name in ((1, 'BlinkerRight'), (-1, 'BlinkerLeft')):
        v.box((0.992 * side, 1.045, -0.494), (0.12, 0.014, 0.01), name, bevel=0)

    # Tail: big lamps that wrap round to a point on the wings, with a slimmer part on the boot lid under the chrome bar
    tail_dir = (-0.35, 0, -1)
    outer_low = [(0.618, 0.862, 2.36), (0.7, 0.862, 2.32), (0.782, 0.874, 2.27), (0.83, 0.925, 2.2), (0.85, 1.0, 2.07)]
    outer_high = [(0.618, 1.002, 2.36), (0.69, 1.014, 2.31), (0.755, 1.02, 2.25), (0.81, 1.022, 2.16), (0.853, 1.016, 2.06)]
    inner_low = [(0.606, 0.862, 2.36), (0.52, 0.87, 2.37), (0.42, 0.915, 2.38), (0.345, 0.95, 2.38)]
    inner_high = [(0.606, 1.0, 2.36), (0.52, 0.985, 2.37), (0.43, 0.972, 2.38), (0.345, 0.966, 2.38)]
    v.blade('body', outer_low, outer_high, tail_dir, 'LampHousing', off=0.006, nu=12, nv=4)
    v.add_surface('tail', v.parts[-2])
    v.blade('tail', outer_low, outer_high, tail_dir, 'BrakeLight', off=0.005, nu=12, nv=2, u=(0.04, 0.9), v=(0.07, 0.56))
    v.blade('tail', outer_low, outer_high, tail_dir, ('BlinkerRight', 'BlinkerLeft'), off=0.005, nu=12, nv=1, u=(0.04, 0.95),
            v=(0.62, 0.84))
    disc(v, 'tail', (0.7, 0.915, 2.31), tail_dir, 0.036, 'TailDark', off=0.009, segs=18)
    disc(v, 'tail', (0.7, 0.915, 2.31), tail_dir, 0.024, 'BrakeLight', off=0.012, segs=18)
    v.blade('body', inner_low, inner_high, tail_dir, 'LampHousing', off=0.006, nu=8, nv=4)
    v.add_surface('tail', v.parts[-2])
    v.blade('tail', inner_low, inner_high, tail_dir, 'BrakeLight', off=0.005, nu=8, nv=1, u=(0.03, 0.74), v=(0.08, 0.5))
    v.blade('tail', inner_low, inner_high, tail_dir, 'Reverse', off=0.008, nu=4, nv=1, u=(0.16, 0.56), v=(0.2, 0.36))
    v.rail('all', [(0.612, 0.944, 2.6), (0.5, 0.95, 2.6), (0.38, 0.955, 2.6), (0.2, 0.96, 2.6), (0, 0.962, 2.6)], back,
           width=[0.008, 0.02, 0.031, 0.036, 0.037], proud=[0.016, 0.022, 0.026, 0.026, 0.026])
    emblem(v, 'body', (0, 1.032, 2.4), (0, -0.4, -1), 0.056, off=0.012)
    v.text('body', 'RAXI', (-0.49, 0.79, 2.7), 0.036, back, 'White', off=0.006, spacing=1.15, bold=0.002)

    # Boot lid: shut line from the rear glass down between the lamp halves and round under the plate
    v.seam('body', [(0.6, 1.4, 1.86), (0.625, 1.4, 2.1), (0.622, 1.4, 2.27)], (0, -1, 0))
    v.seam('body', [(0.612, 1.0, 2.7), (0.61, 0.86, 2.7), (0.585, 0.785, 2.7), (0.54, 0.725, 2.7), (0.46, 0.695, 2.7),
                    (0.3, 0.68, 2.7), (0, 0.676, 2.7)], back, step=0.04)
    z = max(v.cast('body', (0, y, 2.7), back)[0].z for y in (0.79, 0.85, 0.91)) + 0.018
    v.box((0, 0.85, z - 0.012), (0.45, 0.135, 0.024), 'Trim', bevel=0.004)
    v.add([(-0.21, 0.79, z + 0.002), (0.21, 0.79, z + 0.002), (0.21, 0.91, z + 0.002), (-0.21, 0.91, z + 0.002)],
          [[0, 1, 2, 3]], 'Plate', uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])

    # Bumper: reflectors in slits, dark lower edge, round exhausts in cut-outs
    v.blade('body', [(0.535, 0.462, 2.5), (0.66, 0.448, 2.45), (0.775, 0.452, 2.35)],
            [(0.545, 0.485, 2.5), (0.66, 0.49, 2.45), (0.77, 0.488, 2.35)], tail_dir, 'Well', off=0.004, nu=6, nv=1)
    v.add_surface('slit', v.parts[-2])
    v.blade('slit', [(0.56, 0.462, 2.5), (0.66, 0.454, 2.45), (0.755, 0.456, 2.35)],
            [(0.56, 0.48, 2.5), (0.66, 0.483, 2.45), (0.755, 0.482, 2.35)], tail_dir, 'TailRed', off=0.005, nu=5, nv=1)
    v.panel('body', [(0.27, 0.6, 0), (0.31, 0.58, 0), (0.342, 0.54, 0.006)], 2.7, back, 'Trim', off=0.006, nu=12)
    disc(v, 'body', (0.65, 0.325, 2.7), back, 0.074, 'Well', off=0.006, segs=20)
    for s in (1, -1):
        v.lathe([(0.04, 0.03), (0.046, 0.07), (0.054, 0.07), (0.054, -0.14)], ['Well', 'Chrome', 'Chrome'],
                centre=(0.65 * s, 0.322, 2.318), axis='z', segs=20)
        v.lathe([(0, 0.02), (0.05, 0.02)], 'Well', centre=(0.65 * s, 0.322, 2.318), axis='z', segs=20)
    v.patch('cabin', [(-0.15, 1.346, 2.2), (0.15, 1.346, 2.2), (0.15, 1.36, 2.2), (-0.15, 1.36, 2.2)], back, 'BrakeLight',
            off=0.006, nu=4, nv=1, mirror=False)
    v.box((0, 1.475, 1.12), (0.045, 0.06, 0.17), 'Roof', bevel=0.012, taper=(0.35, 0.45), shift=(0, 0.035))

    # Roof sign: a light box on a black foot, lettered front and back
    v.box((0, 1.474, 0.42), (0.68, 0.04, 0.25), 'Trim', bevel=0.012, taper=(0.94, 0.85))
    v.box((0, 1.574, 0.42), (0.6, 0.17, 0.17), 'Sign', bevel=0.022, segs=2, taper=(0.93, 0.62))
    for s in (1, -1):
        def face(y):
            return 0.42 - s * (0.0865 - (y - 1.489) / 0.17 * 0.0325)

        v.add([(0.27 * s, 1.511, face(1.511)), (-0.27 * s, 1.511, face(1.511)), (-0.255 * s, 1.637, face(1.637)),
               (0.255 * s, 1.637, face(1.637))], [[0, 1, 2, 3]], 'Sign', uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])

    return finish(v, wheel, [('f', -1.42, 0.36), ('r', 1.42, 0.36)], 0.8, TAXI_MATERIALS, samples=64)


def disc(v, surface, centre, direction, radius, mat, off=0.006, segs=14, squash=1.0):
    """Round lens or badge projected onto a surface (right-hand side, mirrored to the left)."""
    d = Vector(direction).normalized()
    right = d.cross(Vector((0, 1, 0))).normalized()
    up = right.cross(d)
    mirror = abs(centre[0]) > 1e-6
    ring = [(0, 0)] + [(math.cos(2 * math.pi * i / segs), math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    pts = []
    for a, b in ring:
        hit, normal = v.cast(surface, Vector(centre) + right * (a * radius) + up * (b * radius * squash), d)
        pts.append(hit + normal * off)
    for side in ((1, -1) if mirror else (1,)):
        faces = [[0, 1 + i, 1 + (i + 1) % segs] for i in range(segs)]
        v.add([(p.x * side, p.y, p.z) for p in pts], faces if side > 0 else [f[::-1] for f in faces], mat)


def emblem(v, surface, centre, direction, radius, off):
    """Oval badge with the game's own R, where the maker's emblem would be."""
    d = Vector(direction).normalized()
    face = v.cast(surface, centre, d)[0] - d * off
    for r, squash, lift, mat in ((radius, 0.8, 0, 'Chrome'), (radius * 0.84, 0.78, 0.003, 'Trim')):
        ring = [Vector((math.cos(2 * math.pi * i / 24) * r, math.sin(2 * math.pi * i / 24) * r * squash, 0)) for i in range(24)]
        top = [face + p - d * lift for p in ring]
        obj = v.add([tuple(p) for p in top] + [tuple(p + d * (off + 0.05)) for p in top],
                    [list(range(24))] + [[i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i] for i in range(24)], mat)
        if obj.data.polygons[0].normal.dot(to_blender(d)) > 0:
            obj.data.flip_normals()
    v.add_surface('badge', v.parts[-1])
    v.text('badge', 'R', centre, radius * 0.95, direction, 'Chrome', off=0.003, bold=0.003)


def inside(outline, x, y):
    """Whether a point lies within a closed outline (even-odd rule)."""
    hit = False
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
            hit = not hit
    return hit


# -- traffic cars ------------------------------------------------------------------------------


def lamp(v, surface, corners, direction, lens, nu=4, nv=2, off=0.012, rounded=0.35, frame=0.018):
    """Lens in a dark housing that is `frame` larger all round."""
    centre = sum((Vector(c) for c in corners), Vector()) / 4
    grown = [tuple(Vector(c) + (Vector(c) - centre).normalized() * frame * 1.4) for c in corners]
    v.patch(surface, grown, direction, 'LampHousing', off=0.005, nu=nu, nv=nv, rounded=rounded)
    v.patch(surface, corners, direction, lens, off=off, nu=nu, nv=nv, rounded=rounded)


def number_plate(v, z, y, facing, surface='body'):
    v.patch(surface, [(-0.26, y - 0.055, z), (0.26, y - 0.055, z), (0.26, y + 0.055, z), (-0.26, y + 0.055, z)],
            (0, 0, facing), 'White', off=0.014, nu=4, nv=1, mirror=False)


def mirrors(v, x, y, z, mat='Paint', size=(0.19, 0.12, 0.1)):
    v.box((x, y, z), size, mat, bevel=0.025, taper=(0.9, 0.8), mirror=True)
    v.box((x, y, z + size[2] / 2), (size[0] * 0.8, size[1] * 0.68, 0.012), 'Glass', bevel=0, mirror=True)
    v.box((x - size[0] / 2 - 0.02, y - size[1] * 0.35, z), (0.1, 0.03, 0.05), 'Trim', bevel=0, mirror=True)


def handle(v, z, y, x=1.1, surface='body', mat='Trim'):
    v.patch(surface, [(x, y - 0.014, z + 0.085), (x, y - 0.014, z - 0.085), (x, y + 0.014, z - 0.085),
                      (x, y + 0.014, z + 0.085)], (-1, 0, 0), mat, off=0.018, nu=2, nv=1)


def build_saloon():
    """Mid-size three-box saloon, 4.35 m."""
    wheel = build_wheel('sedan_wheel', 0.33, 0.215, 0.235, 5, 18, dish=0.04, spoke_width=0.1)
    v = Vehicle('sedan')
    c = {
        'floor': curve([(-2.17, 0.25), (-1.9, 0.19), (1.8, 0.19), (2.17, 0.29)]),
        'sill_w': curve([(-2.17, 0.62), (-2.0, 0.78), (-1.33, 0.87), (1.33, 0.875), (1.95, 0.82), (2.17, 0.68)]),
        'side_w': curve([(-2.17, 0.66), (-2.1, 0.77), (-1.85, 0.87), (-1.33, 0.925), (0, 0.92), (1.33, 0.93),
                         (1.85, 0.89), (2.1, 0.8), (2.17, 0.72)]),
        'side_y': curve([(-2.17, 0.42), (-1.33, 0.55), (0, 0.52), (1.33, 0.58), (2.17, 0.56)]),
        'shoulder_w': curve([(-2.17, 0.62), (-2.05, 0.745), (-1.8, 0.83), (-1.33, 0.885), (0, 0.885), (1.33, 0.89),
                             (1.85, 0.845), (2.17, 0.67)]),
        'shoulder_y': curve([(-2.17, 0.52), (-2.05, 0.62), (-1.7, 0.72), (-1.2, 0.785), (-0.6, 0.825), (0.6, 0.855),
                             (1.5, 0.89), (2.0, 0.89), (2.17, 0.83)]),
        'crest_w': curve([(-2.17, 0.55), (-1.9, 0.72), (-1.33, 0.79), (-0.6, 0.82), (0.6, 0.82), (1.5, 0.79),
                          (2.17, 0.6)]),
        'crest_y': curve([(-2.17, 0.565), (-2.05, 0.67), (-1.7, 0.77), (-1.2, 0.835), (-0.6, 0.865), (0.6, 0.89),
                          (1.5, 0.935), (2.05, 0.94), (2.17, 0.87)]),
        'inner_w': curve([(-2.17, 0.4), (-1.33, 0.56), (1.5, 0.6), (2.17, 0.45)]),
        'inner_y': curve([(-2.17, 0.58), (-2.05, 0.69), (-1.7, 0.785), (-1.2, 0.85), (-0.6, 0.89), (0.6, 0.9),
                          (1.5, 0.945), (2.05, 0.955), (2.17, 0.88)]),
        'centre_y': curve([(-2.17, 0.59), (-2.05, 0.705), (-1.7, 0.81), (-1.2, 0.88), (-0.6, 0.91), (0.6, 0.91),
                           (1.5, 0.955), (2.05, 0.97), (2.17, 0.89)]),
    }
    body = v.body(stations(-2.17, 2.17, 24, ends=0.5), standard_ring(c),
                  lambda j, z: 'Cladding' if j in (0, 1) else 'Paint', angle=40)
    v.add_surface('body', body)
    cabin = v.cabin(
        [
            ((0, 0.85, -1.04), (0, 1.395, -0.24), (0, 0.02, -0.02)),
            ((0.42, 0.85, -0.99), (0.36, 1.39, -0.21), (0, 0.02, -0.02)),
            ((0.71, 0.83, -0.82), (0.55, 1.37, -0.1), (0.01, 0.02, -0.01)),
            ((0.79, 0.83, -0.67), (0.605, 1.345, 0.0), (0.02, 0.01, 0)),
            ((0.805, 0.83, 0.15), (0.62, 1.355, 0.19), (0.03, 0, 0)),
            ((0.805, 0.83, 0.23), (0.62, 1.355, 0.26), (0.03, 0, 0)),
            ((0.79, 0.85, 1.14), (0.6, 1.345, 0.86), (0.02, 0.01, 0)),
            ((0.66, 0.89, 1.52), (0.5, 1.365, 1.0), (0.01, 0.02, 0.01)),
            ((0.34, 0.9, 1.62), (0.28, 1.385, 1.04), (0, 0.02, 0.01)),
            ((0, 0.9, 1.64), (0, 1.39, 1.05), (0, 0.02, 0.01)),
        ],
        ['ws*', 'ws*', None, 'front', None, 'rear', None, 'rw*', 'rw*'],
        'Paint', crown=0.035, rows=(0, 0.09, 0.5, 0.94, 1), roof_rings=(0.9, 0.5))
    v.add_surface('all', body, cabin)
    v.arches(body, 'body', [(-1.33, 0.33), (1.33, 0.33)], 0.375, half_width=0.94, lip=0.03, proud=0.01, segs=14,
             sill=0.21)

    # Front
    lamp(v, 'body', [(0.45, 0.545, -2.3), (0.8, 0.575, -2.02), (0.8, 0.68, -1.9), (0.46, 0.625, -2.2)], (-0.4, -0.3, 1),
         'LampLens', nu=5)
    v.patch('body', [(-0.4, 0.5, -2.3), (0.4, 0.5, -2.3), (0.42, 0.6, -2.3), (-0.42, 0.6, -2.3)], (0, 0, 1), 'Well',
            off=0.005, nu=6, nv=2, rounded=0.25, mirror=False)
    v.patch('body', [(-0.4, 0.545, -2.3), (0.4, 0.545, -2.3), (0.4, 0.558, -2.3), (-0.4, 0.558, -2.3)], (0, 0, 1),
            'Chrome', off=0.013, nu=6, nv=1, mirror=False)
    v.patch('body', [(-0.62, 0.275, -2.3), (0.62, 0.275, -2.3), (0.56, 0.385, -2.3), (-0.56, 0.385, -2.3)], (0, 0, 1),
            'Trim', off=0.006, nu=8, nv=1, rounded=0.2, mirror=False)
    v.patch('body', [(0.67, 0.3, -2.25), (0.79, 0.3, -2.1), (0.79, 0.37, -2.1), (0.67, 0.37, -2.25)], (-0.5, 0, 1),
            'LampLens', off=0.01, nu=2, nv=1, rounded=0.6)
    number_plate(v, -2.3, 0.44, 1)
    v.seam('body', [(0.72, 1.1, -0.9), (0.68, 1.1, -1.5), (0.6, 1.1, -1.95), (0.3, 1.1, -2.03), (0, 1.1, -2.05)],
           (0, -1, 0), step=0.12)
    v.tube([(0.05, 0.915, -1.02), (0.55, 0.955, -0.86)], 0.009, 'Trim', segs=4)
    v.tube([(-0.55, 0.92, -0.93), (-0.08, 0.955, -0.96)], 0.009, 'Trim', segs=4)

    # Sides
    v.seam('all', [(1.1, 0.86, -0.72), (1.1, 0.7, -0.78), (1.1, 0.35, -0.78), (1.1, 0.27, -0.72), (1.1, 0.25, 0.75),
                   (1.1, 0.42, 0.88), (1.1, 0.68, 1.0), (1.1, 0.88, 1.12)], (-1, 0, 0), step=0.14)
    v.seam('all', [(1.1, 0.86, 0.19), (1.1, 0.26, 0.17)], (-1, 0, 0), step=0.12)
    handle(v, 0.0, 0.745, mat='Paint')
    handle(v, 0.86, 0.765, mat='Paint')
    v.patch('body', [(1.1, 0.27, 0.93), (1.1, 0.27, -0.93), (1.1, 0.335, -0.93), (1.1, 0.335, 0.93)], (-1, 0, 0),
            'Cladding', off=0.01, nu=8, nv=1)
    mirrors(v, 0.96, 0.95, -0.6, mat='Paint')

    # Rear
    lamp(v, 'body', [(0.42, 0.7, 2.3), (0.84, 0.69, 2.0), (0.82, 0.82, 1.98), (0.42, 0.825, 2.3)], (-0.4, 0, -1), 'TailRed',
         nu=5)
    v.patch('body', [(0.44, 0.715, 2.3), (0.56, 0.715, 2.25), (0.56, 0.75, 2.25), (0.44, 0.75, 2.3)], (-0.2, 0, -1),
            'White', off=0.018, nu=2, nv=1)
    v.patch('body', [(-0.62, 0.32, 2.3), (0.62, 0.32, 2.3), (0.6, 0.45, 2.3), (-0.6, 0.45, 2.3)], (0, 0, -1), 'Trim',
            off=0.006, nu=8, nv=1, rounded=0.2, mirror=False)
    number_plate(v, 2.3, 0.6, -1)
    v.seam('body', [(0.66, 1.2, 1.72), (0.62, 1.2, 2.08), (0, 1.2, 2.12)], (0, -1, 0), step=0.12)
    v.cylinder((0.5, 0.285, 2.08), 0.03, 0.12, 'Steel', axis='z', segs=8)

    return finish(v, wheel, [('f', -1.33, 0.33), ('r', 1.33, 0.33)], 0.815, ('Paint',))


def star(v, surface, centre, direction, radius, mat, off=0.006, points=8, inner=0.62):
    """Flat star projected onto a surface, like the badge of the Polish police."""
    d = Vector(direction).normalized()
    a = d.cross(Vector((0, 1, 0))).normalized()
    b = a.cross(d)
    ring = []
    for i in range(points * 2):
        r, t = radius * (inner if i % 2 else 1), math.pi * i / points
        hit, normal = v.cast(surface, Vector(centre) + (a * math.sin(t) + b * math.cos(t)) * r, d)
        ring.append(tuple(hit + normal * off))
    hit, normal = v.cast(surface, centre, d)
    ring.append(tuple(hit + normal * off))
    hub = len(ring) - 1
    faces = [[hub, i, (i + 1) % hub] for i in range(hub)]
    p, q, r = (Vector(ring[i]) for i in faces[0])
    if (q - p).cross(r - p).dot(d) > 0:
        faces = [f[::-1] for f in faces]
    v.add(ring, faces, mat)


def build_police():
    """Patrol car of the Polish police: a 4.56 m liftback in the shape of a Skoda Superb, in the livery they
    have had since 2021. Silver, with a blue band that says POLICJA along the sides and on the bonnet, and
    fluorescent lime on the wings, along the roof and on the sills. Drawn after photos of the real cars.
    """
    wheel = build_wheel('police_wheel', 0.335, 0.225, 0.252, 5, 22, dish=0.035, spoke_width=0.07, twin=True)
    v = Vehicle('police')
    nose, tail = -2.27, 2.27
    c = {
        'floor': curve([(nose, 0.23), (-2.0, 0.19), (1.8, 0.19), (tail, 0.28)]),
        'sill_w': curve([(nose, 0.57), (-2.2, 0.69), (-2.05, 0.785), (-1.8, 0.85), (-1.38, 0.885), (1.38, 0.89),
                         (1.85, 0.86), (2.1, 0.8), (2.21, 0.73), (tail, 0.62)]),
        'side_w': curve([(nose, 0.61), (-2.2, 0.735), (-2.05, 0.835), (-1.8, 0.9), (-1.38, 0.935), (-0.8, 0.92),
                         (0, 0.912), (0.8, 0.92), (1.38, 0.938), (1.8, 0.92), (2.05, 0.875), (2.2, 0.8), (tail, 0.7)]),
        'side_y': curve([(nose, 0.53), (-1.8, 0.6), (-1.38, 0.63), (0, 0.63), (1.38, 0.67), (tail, 0.62)]),
        'shoulder_w': curve([(nose, 0.59), (-2.2, 0.71), (-2.05, 0.805), (-1.8, 0.87), (-1.38, 0.91), (0, 0.892),
                             (1.38, 0.895), (1.8, 0.865), (2.1, 0.805), (2.21, 0.735), (tail, 0.64)]),
        'shoulder_y': curve([(nose, 0.72), (-2.1, 0.785), (-1.8, 0.84), (-1.38, 0.875), (-0.8, 0.89), (0, 0.895),
                             (0.8, 0.915), (1.5, 0.95), (2.0, 0.965), (tail, 0.93)]),
        'crest_w': curve([(nose, 0.53), (-2.1, 0.725), (-1.8, 0.795), (-1.38, 0.835), (-0.6, 0.845), (0.8, 0.84),
                          (1.5, 0.8), (2.0, 0.755), (2.2, 0.69), (tail, 0.58)]),
        'crest_y': curve([(nose, 0.775), (-2.1, 0.835), (-1.8, 0.895), (-1.38, 0.938), (-0.8, 0.952), (0, 0.95),
                          (0.8, 0.975), (1.5, 1.025), (2.0, 1.045), (tail, 1.0)]),
        'inner_w': curve([(nose, 0.34), (-2.1, 0.4), (-1.8, 0.5), (-1.38, 0.6), (-0.9, 0.71), (-0.6, 0.74), (1.5, 0.62),
                          (2.1, 0.58), (tail, 0.46)]),
        'inner_y': curve([(nose, 0.792), (-2.1, 0.855), (-1.8, 0.915), (-1.38, 0.957), (-0.8, 0.967), (0.8, 0.985),
                          (1.5, 1.04), (2.0, 1.07), (tail, 1.02)]),
        'centre_y': curve([(nose, 0.8), (-2.1, 0.866), (-1.8, 0.93), (-1.38, 0.976), (-0.8, 0.99), (0.8, 0.992),
                           (1.5, 1.048), (2.0, 1.08), (tail, 1.03)]),
    }
    fold = curve([(-1.9, 0.82), (-0.8, 0.875), (0.6, 0.89), (1.9, 0.93)])

    def sculpt(x, y, z):
        # One sharp line along the sides
        if abs(x) > 0.7:
            d = y - fold(z)
            depth = 0.011 * ramp(-1.95, -1.5, z) * (1 - ramp(1.7, 2.1, z))
            x += depth * (2.718 ** -((d / 0.06) ** 2) - 0.9 * 2.718 ** -(((d + 0.22) / 0.1) ** 2)) * (1 if x > 0 else -1)
        # Nose: bowed in plan, upright around the grille, tucked in at the chin
        f = 1 - ramp(nose, -1.7, z)
        z += f * (0.13 * min(1.0, (x / 0.72) ** 2) + 0.07 * max(0.0, (y - 0.6) / 0.2) ** 1.6 + 0.06 * max(0.0, (0.36 - y) / 0.14))
        # Tail: the lid leans in above the bumper and ends in a lip
        r = ramp(1.85, tail, z)
        z -= r * (0.1 * ramp(0.6, 0.82, y) * (1 - 0.5 * ramp(0.95, 1.05, y)) + 0.07 * max(0.0, (0.4 - y) / 0.12)
                  + 0.1 * min(1.0, (x / 0.74) ** 2))
        return (x, y, z)

    def coat(j, z):
        if j in (0, 1):
            return 'Cladding'
        if j in (4, 5) and -1.98 < z < 2.08:
            return 'PoliceBlue'
        if z < -0.72 and j in (8, 9):
            return 'PoliceBlue'
        if z < -0.72 and j == 7:
            return 'PoliceLime'
        return 'Paint'

    zs = sorted(stations(nose, tail, 34, ends=0.5) + [nose + 0.012, tail - 0.03, tail - 0.01])
    body = v.body(zs, standard_ring(c), coat, refine=2, angle=38, warp=sculpt, cap_cols=6)
    v.add_surface('body', body)
    cabin = v.cabin(
        [
            ((0, 0.955, -0.88), (0, 1.425, -0.05), (0, 0.02, -0.02)),
            ((0.42, 0.955, -0.82), (0.35, 1.422, -0.02), (0, 0.02, -0.02)),
            ((0.735, 0.94, -0.62), (0.56, 1.405, 0.09), (0.01, 0.02, -0.01)),
            ((0.812, 0.93, -0.5), (0.615, 1.39, 0.17), (0.02, 0.01, 0)),
            ((0.825, 0.93, 0.2), (0.635, 1.405, 0.26), (0.028, 0, 0)),
            ((0.825, 0.93, 0.28), (0.635, 1.405, 0.33), (0.028, 0, 0)),
            ((0.812, 0.94, 0.95), (0.617, 1.395, 0.87), (0.025, 0, 0)),
            ((0.81, 0.942, 0.98), (0.616, 1.394, 0.895), (0.025, 0, 0)),
            ((0.755, 1.02, 1.42), (0.598, 1.38, 1.1), (0.018, 0.005, 0)),
            ((0.64, 1.05, 1.84), (0.545, 1.37, 1.32), (0.01, 0.015, 0.01)),
            ((0.36, 1.065, 1.96), (0.3, 1.385, 1.37), (0, 0.015, 0.01)),
            ((0, 1.07, 1.99), (0, 1.39, 1.38), (0, 0.015, 0.01)),
        ],
        ['ws*', 'ws*', None, 'front', '#Roof', 'rear', '#Roof', 'quarter', None, 'rw*', 'rw*'],
        'Paint', crown=0.03, pillar='PoliceLime', rows=(0, 0.1, 0.5, 0.93, 1), roof_rings=(0.93, 0.6), recess=0.006)
    v.add_surface('cabin', cabin)
    v.add_surface('all', body, cabin)
    v.arches(body, 'body', [(-1.38, 0.335), (1.38, 0.335)], 0.38, half_width=0.95, lip=0.03, proud=0.008, segs=18, sill=0.21)

    front, back, inward = (0, 0, 1), (0, 0, -1), (-1, 0, 0)

    # -- livery ------------------------------------------------------------------------------------
    # Dashes along both edges of the band
    for edge, inset in (('side_y', 0.014), ('shoulder_y', -0.014)):
        dashes, faces = [], []
        for i in range(46):
            z = -1.9 + i * 0.088
            y = c[edge](z) + inset
            if math.hypot(z + 1.38, y - 0.335) < 0.43 or math.hypot(z - 1.38, y - 0.335) < 0.43:
                continue
            base = len(dashes)
            for dz, dy in ((0.023, -0.009), (-0.023, -0.009), (-0.023, 0.009), (0.023, 0.009)):
                hit, normal = v.cast('body', (1.2, y + dy, z + dz), inward)
                dashes.append(tuple(hit + normal * 0.004))
            faces.append([base, base + 1, base + 2, base + 3])
        v.add(dashes, faces, 'White')
        v.add([(-x, y, z) for x, y, z in dashes], [f[::-1] for f in faces], 'White')
    # Lime on the sills, cut off at an angle
    v.patch('body', [(1.2, 0.3, 0.84), (1.2, 0.3, -0.9), (1.2, 0.475, -0.76), (1.2, 0.475, 0.7)], inward, 'PoliceLime',
            off=0.004, nu=12, nv=3)
    # ... and on the corners of both bumpers
    v.patch('body', [(0.66, 0.36, -2.4), (0.9, 0.3, -1.95), (0.9, 0.46, -1.9), (0.7, 0.47, -2.3)], (-0.5, 0, 1), 'PoliceLime',
            off=0.004, nu=5, nv=2)
    v.patch('body', [(0.9, 0.34, 1.96), (0.5, 0.34, 2.6), (0.62, 0.5, 2.5), (0.9, 0.5, 1.94)], (-0.5, 0, -1), 'PoliceLime',
            off=0.004, nu=5, nv=2)
    for s in (1, -1):
        v.text('body', 'POLICJA', (1.2 * s, 0.755, -0.16), 0.125, (-s, 0, 0), 'White', off=0.009, spacing=1.08, bold=0.006)
        star(v, 'body', (1.2 * s, 0.78, 0.62), (-s, 0, 0), 0.07, 'White')
        star(v, 'body', (1.2 * s, 0.78, 0.62), (-s, 0, 0), 0.036, 'PoliceBlue', off=0.009, points=6, inner=0.9)
        v.text('body', '112', (1.2 * s, 0.84, 1.86), 0.075, (-s, 0, 0), 'White', off=0.006, spacing=1.05, bold=0.003)
    down = (0, -0.62, 0.78)
    v.text('body', 'POLICJA', (0, 0.96, -1.62), 0.125, down, 'White', off=0.006, spacing=1.14, bold=0.007)
    star(v, 'body', (0, 0.985, -1.24), down, 0.075, 'White')
    star(v, 'body', (0, 0.985, -1.24), down, 0.04, 'PoliceBlue', off=0.009, points=6, inner=0.9)
    v.text('cabin', 'K 997', (0, 1.47, 0.86), 0.16, (0, -0.8, -0.6), 'PoliceBlue', off=0.006, spacing=1.05, bold=0.008)

    # -- front -------------------------------------------------------------------------------------
    grille = [(0.52, 0.4, 0), (0.56, 0.47, 0), (0.64, 0.5, 0.005), (0.7, 0.475, 0.02)]
    v.panel('body', grille, -2.7, front, 'Well', off=0.004, nu=12)
    v.add_surface('grille', v.parts[-1])
    for i in range(-9, 10):
        x = i * 0.047
        low = 0.53 + 0.05 * max(0, abs(x) - 0.34) / 0.1
        top = 0.68 + 0.018 * (1 - (x / 0.475) ** 2)
        v.rail('grille', [(x, low, -2.7), (x, top, -2.7)], front, 0.014, 0.014, mat='Steel', step=0.2, mirror=False)
    frame = [(0, 0.727, -2.7), (0.25, 0.72, -2.7), (0.48, 0.7, -2.7), (0.51, 0.64, -2.7), (0.475, 0.555, -2.7),
             (0.4, 0.512, -2.7), (0, 0.508, -2.7)]
    v.rail('body', frame, front, 0.02, 0.016, mat='Chrome', step=0.12)
    for s in (1, -1):
        hit, _ = v.cast('grille', (0.33 * s, 0.655, -2.7), front)
        v.box((0.33 * s, 0.655, hit.z - 0.02), (0.11, 0.022, 0.03), 'LensBlue', bevel=0.004)
    lamp_dir = (-0.45, -0.1, 1)
    low = [(0.53, 0.655, -2.3), (0.66, 0.655, -2.2), (0.79, 0.668, -2.08), (0.89, 0.715, -1.9)]
    high = [(0.535, 0.715, -2.3), (0.66, 0.74, -2.18), (0.79, 0.768, -2.04), (0.895, 0.785, -1.86)]
    v.blade('body', low, high, lamp_dir, 'LampHousing', off=0.006, nu=9, nv=2)
    v.add_surface('lamp', v.parts[-2])
    v.blade('lamp', low, high, lamp_dir, 'LampClear', off=0.003, nu=8, nv=1, u=(0.06, 0.94), v=(0.3, 0.9))
    v.blade('lamp', low, high, lamp_dir, 'LampLens', off=0.007, nu=9, nv=1, u=(0.04, 0.95), v=(0.07, 0.24))
    for x, y, z in ((0.65, 0.703, -2.2), (0.76, 0.718, -2.1)):
        disc(v, 'lamp', (x, y, z), lamp_dir, 0.029, 'LampLens', off=0.009, segs=10)
    v.panel('body', [(0.27, 0.5, 0), (0.31, 0.56, 0), (0.385, 0.53, 0)], -2.7, front, 'Trim', off=0.006, nu=10)
    v.patch('body', [(0.6, 0.295, -2.5), (0.83, 0.3, -2.15), (0.83, 0.322, -2.15), (0.6, 0.322, -2.5)], (-0.5, 0, 1), 'LampLens',
            off=0.012, nu=4, nv=1)
    for y in (0.3, 0.345):
        v.rail('body', [(0.5, y, -2.7), (0, y, -2.7)], front, 0.008, 0.012, mat='DarkMetal', step=0.25)
    plate(v, 0.447, 1)
    v.seam('body', [(0.79, 1.3, -0.72), (0.775, 1.3, -1.3), (0.74, 1.3, -1.72), (0.62, 1.3, -1.98), (0.4, 1.3, -2.06),
                    (0, 1.3, -2.08)], (0, -1, 0), step=0.14)
    v.patch('body', [(-0.68, 1.3, -0.8), (0.68, 1.3, -0.8), (0.62, 1.3, -0.91), (-0.62, 1.3, -0.91)], (0, -1, 0), 'Trim',
            off=0.004, nu=8, nv=1, mirror=False)
    v.tube([(0.06, 0.995, -0.91), (0.1, 1.015, -0.83), (0.6, 1.03, -0.62)], 0.009, 'Trim', segs=4)
    v.tube([(-0.58, 0.985, -0.8), (-0.52, 1.015, -0.74), (-0.02, 1.03, -0.79)], 0.009, 'Trim', segs=4)

    # -- sides -------------------------------------------------------------------------------------
    v.seam('all', [(1.2, 0.93, -0.57), (1.2, 0.8, -0.7), (1.2, 0.42, -0.73), (1.2, 0.28, -0.67), (1.2, 0.25, 0.2),
                   (1.2, 0.26, 0.76), (1.2, 0.42, 0.9), (1.2, 0.68, 0.96), (1.2, 0.84, 1.08), (1.2, 0.95, 1.16)], inward, step=0.12)
    v.seam('all', [(1.2, 0.93, 0.24), (1.2, 0.6, 0.235), (1.2, 0.25, 0.21)], inward, step=0.12)
    for z in (0.1, 0.9):
        v.patch('body', [(1.2, 0.845, z + 0.09), (1.2, 0.845, z - 0.09), (1.2, 0.87, z - 0.09), (1.2, 0.87, z + 0.09)], inward,
                'Paint', off=0.024, nu=3, nv=1, rounded=0.3)
    v.box((0.965, 1.03, -0.43), (0.21, 0.125, 0.12), 'Paint', bevel=0.032, taper=(0.9, 0.75), mirror=True)
    v.box((0.965, 1.03, -0.366), (0.17, 0.09, 0.012), 'Glass', bevel=0.003, mirror=True)
    v.box((0.85, 0.975, -0.43), (0.14, 0.03, 0.07), 'Trim', bevel=0, rot=(0, 0, 12), mirror=True)
    v.box((0.972, 1.045, -0.494), (0.12, 0.014, 0.01), 'LensBlue', bevel=0, mirror=True)

    # -- tail --------------------------------------------------------------------------------------
    tail_dir = (-0.35, 0, -1)
    v.panel('body', [(0.735, 0.52, 0), (0.83, 0.55, 0), (0.93, 0.53, 0)], 2.8, back, 'PoliceBlue', off=0.0045, nu=12)
    v.add_surface('lid', v.parts[-1])
    v.text('lid', 'POLICJA', (0, 0.833, 2.8), 0.12, back, 'White', off=0.006, spacing=1.12, bold=0.006)
    low = [(0.5, 0.79, 2.5), (0.64, 0.79, 2.4), (0.76, 0.8, 2.3), (0.84, 0.85, 2.1)]
    high = [(0.5, 0.93, 2.5), (0.64, 0.945, 2.38), (0.76, 0.95, 2.25), (0.85, 0.945, 2.06)]
    v.blade('body', low, high, tail_dir, 'LampHousing', off=0.008, nu=8, nv=2)
    v.add_surface('rear', v.parts[-2])
    for a, b in ((0.06, 0.28), (0.72, 0.94)):
        v.blade('rear', low, high, tail_dir, 'TailRed', off=0.006, nu=8, nv=1, u=(0.04, 0.95), v=(a, b))
    v.blade('rear', low, high, tail_dir, 'TailRed', off=0.006, nu=2, nv=1, u=(0.8, 0.95), v=(0.28, 0.72))
    v.blade('rear', low, high, tail_dir, 'Amber', off=0.005, nu=5, nv=1, u=(0.1, 0.45), v=(0.38, 0.62))
    v.blade('rear', low, high, tail_dir, 'White', off=0.005, nu=4, nv=1, u=(0.5, 0.74), v=(0.38, 0.62))
    v.seam('body', [(0.61, 1.4, 1.84), (0.62, 1.4, 1.95), (0.61, 1.4, 2.03)], (0, -1, 0), step=0.1)
    v.seam('body', [(0.56, 0.76, 2.8), (0.53, 0.66, 2.8), (0.3, 0.64, 2.8), (0, 0.637, 2.8)], back, step=0.1)
    plate(v, 0.55, -1)
    v.panel('body', [(0.3, 0.6, 0), (0.35, 0.6, 0), (0.41, 0.57, 0)], 2.8, back, 'Trim', off=0.006, nu=10)
    for s in (1, -1):
        hit, _ = v.cast('body', (0.46 * s, 0.33, 2.8), back)
        v.box((0.46 * s, 0.33, hit.z - 0.05), (0.17, 0.045, 0.16), 'Chrome', bevel=0.012)
    v.patch('cabin', [(-0.16, 1.345, 2.2), (0.16, 1.345, 2.2), (0.16, 1.36, 2.2), (-0.16, 1.36, 2.2)], back, 'TailRed',
            off=0.006, nu=4, nv=1, mirror=False)
    v.box((0, 1.455, 1.2), (0.045, 0.055, 0.15), 'Trim', bevel=0.01, taper=(0.35, 0.45), shift=(0, 0.03))
    v.tube([(0.32, 1.44, 1.05), (0.34, 1.72, 1.16)], 0.006, 'Trim', segs=4)

    # -- light bar: blue, a lit sign, red and blue again ----------------------------------------------
    z = 0.2
    v.box((0, 1.475, z), (1.16, 0.035, 0.24), 'Trim', bevel=0.01)
    for s in (1, -1):
        v.box((0.5 * s, 1.45, z), (0.05, 0.05, 0.16), 'Trim', bevel=0)
    for x, w, mat in ((0.415, 0.33, 'LensBlue'), (-0.335, 0.17, 'LensRed'), (-0.505, 0.15, 'LensBlue')):
        v.box((x, 1.535, z), (w, 0.09, 0.24), mat, bevel=0.016, taper=(0.97, 0.84))
        for s in (1, -1):
            # The diodes behind the lens
            for k in range(round(w / 0.05)):
                v.box((x - w / 2 + 0.028 + k * 0.05, 1.53, z + 0.117 * s), (0.03, 0.04, 0.008),
                      'DiodeRed' if mat == 'LensRed' else 'DiodeBlue', bevel=0)
    v.box((0, 1.533, z), (0.49, 0.086, 0.21), 'White', bevel=0.008, taper=(0.99, 0.88))
    v.add_surface('sign', v.parts[-1])
    for s in (1, -1):
        v.text('sign', 'POLICJA', (0, 1.531, z - s * 0.4), 0.062, (0, 0, s), 'PoliceBlue', off=0.003, spacing=1.05, bold=0.003)
    return finish(v, wheel, [('f', -1.38, 0.335), ('r', 1.38, 0.335)], 0.815, ('Paint',))


def plate(v, y, facing):
    """Polish number plate of a police car, which begins with HP."""
    far = -2.8 * facing
    z = max(v.cast('body', (x, y + dy, far), (0, 0, facing))[0].z * -facing for x in (-0.2, 0, 0.2) for dy in (-0.05, 0.05))
    z = -facing * (z + 0.014)
    v.box((0, y, z + facing * 0.008), (0.5, 0.118, 0.022), 'Trim', bevel=0)
    v.box((0, y, z), (0.47, 0.1, 0.014), 'White', bevel=0)
    v.add_surface('plate', v.parts[-1])
    v.box((0.213 * (-1 if facing < 0 else 1), y, z - facing * 0.002), (0.045, 0.1, 0.014), 'PoliceBlue', bevel=0)
    v.text('plate', 'HP 997K', (-0.02 * facing, y, far), 0.068, (0, 0, facing), 'Trim', off=0.002, spacing=1.02, bold=0.002)


def build_hatchback():
    """Short city car, 3.75 m, with an upright tail and roof spoiler."""
    wheel = build_wheel('hatchback_wheel', 0.31, 0.2, 0.215, 7, 18, dish=0.035, spoke_width=0.062)
    v = Vehicle('hatchback')
    c = {
        'floor': curve([(-1.87, 0.26), (-1.6, 0.19), (1.5, 0.19), (1.87, 0.3)]),
        'sill_w': curve([(-1.87, 0.58), (-1.7, 0.74), (-1.2, 0.82), (1.2, 0.83), (1.65, 0.79), (1.87, 0.67)]),
        'side_w': curve([(-1.87, 0.62), (-1.8, 0.73), (-1.6, 0.82), (-1.2, 0.875), (0, 0.865), (1.2, 0.885),
                         (1.6, 0.86), (1.8, 0.79), (1.87, 0.72)]),
        'side_y': curve([(-1.87, 0.42), (-1.2, 0.55), (0, 0.5), (1.2, 0.6), (1.87, 0.58)]),
        'shoulder_w': curve([(-1.87, 0.58), (-1.75, 0.71), (-1.5, 0.79), (-1.2, 0.83), (0, 0.835), (1.2, 0.85),
                             (1.6, 0.82), (1.87, 0.69)]),
        'shoulder_y': curve([(-1.87, 0.54), (-1.75, 0.65), (-1.45, 0.75), (-1.0, 0.81), (-0.4, 0.84), (0.6, 0.88),
                             (1.3, 0.93), (1.87, 0.92)]),
        'crest_w': curve([(-1.87, 0.5), (-1.6, 0.67), (-1.2, 0.74), (-0.5, 0.775), (0.6, 0.78), (1.3, 0.77),
                          (1.87, 0.64)]),
        'crest_y': curve([(-1.87, 0.59), (-1.75, 0.705), (-1.45, 0.805), (-1.0, 0.86), (-0.4, 0.88), (0.6, 0.915),
                          (1.3, 0.965), (1.87, 0.95)]),
        'inner_w': curve([(-1.87, 0.36), (-1.2, 0.52), (1.3, 0.6), (1.87, 0.48)]),
        'inner_y': curve([(-1.87, 0.605), (-1.75, 0.725), (-1.45, 0.825), (-1.0, 0.885), (-0.4, 0.9), (0.6, 0.92),
                          (1.3, 0.97), (1.87, 0.955)]),
        'centre_y': curve([(-1.87, 0.615), (-1.75, 0.74), (-1.45, 0.85), (-1.0, 0.91), (-0.4, 0.91), (0.6, 0.92),
                           (1.3, 0.97), (1.87, 0.96)]),
    }
    body = v.body(stations(-1.87, 1.87, 22, ends=0.5), standard_ring(c),
                  lambda j, z: 'Cladding' if j in (0, 1) else 'Paint', angle=40)
    v.add_surface('body', body)
    cabin = v.cabin(
        [
            ((0, 0.86, -1.0), (0, 1.42, -0.3), (0, 0.02, -0.02)),
            ((0.4, 0.86, -0.95), (0.35, 1.415, -0.27), (0, 0.02, -0.02)),
            ((0.67, 0.84, -0.78), (0.53, 1.395, -0.16), (0.01, 0.02, -0.01)),
            ((0.75, 0.84, -0.63), (0.59, 1.365, -0.05), (0.02, 0.01, 0)),
            ((0.765, 0.84, 0.22), (0.605, 1.375, 0.24), (0.03, 0, 0)),
            ((0.765, 0.84, 0.3), (0.605, 1.375, 0.31), (0.03, 0, 0)),
            ((0.755, 0.88, 1.22), (0.595, 1.365, 1.08), (0.025, 0, 0)),
            ((0.67, 0.91, 1.72), (0.54, 1.37, 1.42), (0.01, 0.01, 0.02)),
            ((0.34, 0.92, 1.79), (0.3, 1.395, 1.48), (0, 0.01, 0.02)),
            ((0, 0.92, 1.8), (0, 1.4, 1.49), (0, 0.01, 0.02)),
        ],
        ['ws*', 'ws*', None, 'front', None, 'rear', None, 'rw*', 'rw*'],
        'Paint', crown=0.035, rows=(0, 0.12, 0.5, 0.92, 1), roof_rings=(0.9, 0.5))
    v.add_surface('all', body, cabin)
    v.arches(body, 'body', [(-1.2, 0.31), (1.2, 0.31)], 0.352, half_width=0.9, lip=0.045, proud=0.016, segs=14,
             sill=0.21, lip_mat='Cladding')

    lamp(v, 'body', [(0.42, 0.58, -2.0), (0.76, 0.63, -1.72), (0.74, 0.775, -1.55), (0.44, 0.7, -1.85)], (-0.4, -0.35, 1),
         'LampLens', nu=4, nv=3, rounded=0.6)
    v.patch('body', [(-0.38, 0.565, -2), (0.38, 0.565, -2), (0.38, 0.605, -2), (-0.38, 0.605, -2)], (0, 0, 1), 'Well',
            off=0.006, nu=6, nv=1, mirror=False)
    v.patch('body', [(-0.5, 0.285, -2), (0.5, 0.285, -2), (0.44, 0.43, -2), (-0.44, 0.43, -2)], (0, 0, 1), 'Trim',
            off=0.006, nu=6, nv=2, rounded=0.3, mirror=False)
    v.patch('body', [(0.6, 0.32, -1.95), (0.72, 0.32, -1.8), (0.72, 0.39, -1.8), (0.6, 0.39, -1.95)], (-0.5, 0, 1),
            'LampLens', off=0.01, nu=2, nv=1, rounded=0.7)
    number_plate(v, -2.0, 0.495, 1)
    v.seam('body', [(0.68, 1.1, -0.86), (0.62, 1.1, -1.35), (0.52, 1.1, -1.66), (0, 1.1, -1.75)], (0, -1, 0), step=0.12)
    v.tube([(0.05, 0.925, -0.98), (0.5, 0.965, -0.83)], 0.009, 'Trim', segs=4)
    v.tube([(-0.5, 0.93, -0.9), (-0.08, 0.965, -0.92)], 0.009, 'Trim', segs=4)

    v.seam('all', [(1.1, 0.87, -0.67), (1.1, 0.7, -0.74), (1.1, 0.35, -0.74), (1.1, 0.27, -0.68), (1.1, 0.25, 0.62),
                   (1.1, 0.42, 0.76), (1.1, 0.68, 0.9), (1.1, 0.9, 1.18)], (-1, 0, 0), step=0.14)
    v.seam('all', [(1.1, 0.88, 0.26), (1.1, 0.26, 0.24)], (-1, 0, 0), step=0.12)
    handle(v, 0.07, 0.765, mat='Paint')
    handle(v, 0.82, 0.8, mat='Paint')
    v.patch('body', [(1.1, 0.27, 0.8), (1.1, 0.27, -0.8), (1.1, 0.36, -0.8), (1.1, 0.36, 0.8)], (-1, 0, 0), 'Cladding',
            off=0.012, nu=8, nv=1)
    mirrors(v, 0.92, 0.97, -0.55, mat='Paint')

    lamp(v, 'body', [(0.58, 0.68, 2.0), (0.86, 0.68, 1.65), (0.82, 0.9, 1.65), (0.58, 0.9, 2.0)], (-0.5, 0, -1), 'TailRed',
         nu=4, nv=3, rounded=0.5)
    v.patch('body', [(-0.6, 0.31, 2), (0.6, 0.31, 2), (0.58, 0.46, 2), (-0.58, 0.46, 2)], (0, 0, -1), 'Trim', off=0.006,
            nu=6, nv=1, rounded=0.2, mirror=False)
    number_plate(v, 2.0, 0.66, -1)
    v.seam('body', [(0.54, 0.92, 2), (0.53, 0.55, 2), (0.45, 0.5, 2), (0, 0.5, 2)], (0, 0, -1), step=0.14)
    v.box((0, 1.41, 1.5), (1.06, 0.035, 0.2), 'Paint', bevel=0.012, taper=(0.96, 0.9), rot=(8, 0, 0))
    v.box((0, 1.395, 1.595), (0.3, 0.02, 0.02), 'TailRed', bevel=0)
    v.tube([(0, 1.44, 1.2), (0, 1.58, 1.4)], 0.006, 'Trim', segs=4)
    return finish(v, wheel, [('f', -1.2, 0.31), ('r', 1.2, 0.31)], 0.775, ('Paint',))


def tall_ring(c):
    """Cross-section for vans, buses and cabs: upright sides rolling into the roof."""

    def ring(z):
        yb, w, top = c['floor'](z), c['width'](z), c['top'](z)
        lean = c['lean'](z)
        belt = min(c['belt'](z), top - 0.16)
        edge = lerp(belt, top, 0.8)
        return [
            (0, yb),
            (w - 0.14, yb),
            (w - 0.03, yb + 0.06),
            (w, lerp(yb, belt, 0.5)),
            (w - 0.004, belt),
            (w - lean * 0.45, lerp(belt, edge, 0.55)),
            (w - lean, edge),
            (w - lean - 0.035, lerp(edge, top, 0.72)),
            (w - lean - 0.13, top - 0.008),
            ((w - lean) * 0.45, top + c['crown'](z) * 0.8),
            (0, top + c['crown'](z)),
        ]

    return ring


def pane(v, surface, corners, direction, nu=4, nv=3, rounded=0.12, mirror=True, frame=0.02):
    """Window: glass on a slightly larger black rubber seal."""
    centre = sum((Vector(c) for c in corners), Vector()) / 4
    grown = [tuple(Vector(c) + (Vector(c) - centre).normalized() * frame * 1.4) for c in corners]
    v.patch(surface, grown, direction, 'Seal', off=0.0035, nu=nu, nv=nv, rounded=rounded, mirror=mirror)
    v.add_surface('seal', *v.parts[-2 if mirror else -1:])
    v.patch('seal', corners, direction, 'Glass', off=0.0045, nu=nu, nv=nv, rounded=rounded, mirror=mirror)


def side_quad(z0, z1, y0, y1, x=1.6, slant=0.0):
    """Rectangle on the side of a vehicle; slant pulls the front top corner back."""
    return [(x, y0, z1), (x, y0, z0), (x, y1, z0 + slant), (x, y1, z1)]


def front_quad(w, y0, y1, z, w1=None):
    w1 = w if w1 is None else w1
    return [(-w, y0, z), (w, y0, z), (w1, y1, z), (-w1, y1, z)]


def build_van():
    """Panel van, 4.95 m: short bonnet, big raked windscreen, sliding door, twin rear doors."""
    wheel = build_wheel('van_wheel', 0.34, 0.225, 0.23, 0, 18, spoke_mat='Steel')
    v = Vehicle('van')
    c = {
        'floor': curve([(-2.47, 0.3), (-2.2, 0.23), (2.2, 0.24), (2.47, 0.32)]),
        'width': curve([(-2.47, 0.72), (-2.38, 0.85), (-2.1, 0.95), (-1.5, 1.0), (2.2, 1.0), (2.42, 0.97), (2.47, 0.94)]),
        'top': curve([(-2.47, 0.78), (-2.38, 0.92), (-2.15, 1.03), (-1.86, 1.12), (-1.5, 1.45), (-1.1, 1.8),
                      (-0.8, 1.925), (-0.3, 1.96), (2.2, 1.95), (2.42, 1.92), (2.47, 1.88)]),
        'belt': curve([(-2.47, 0.62), (-1.9, 0.92), (-1.0, 1.05), (2.47, 1.05)]),
        'lean': curve([(-2.47, 0.06), (-1.9, 0.1), (-1.2, 0.17), (-0.6, 0.13), (2.47, 0.11)]),
        'crown': curve([(-2.47, 0.01), (-1.5, 0.035), (2.47, 0.025)]),
    }
    zs = sorted(stations(-2.47, 2.47, 22, ends=0.45) + [-1.95, -1.6, -1.2, -0.95])
    body = v.body(zs, tall_ring(c), lambda j, z: 'Cladding' if j in (0, 1) else 'Paint', angle=40)
    v.add_surface('body', body)
    v.arches(body, 'body', [(-1.6, 0.34), (1.6, 0.34)], 0.385, half_width=1.02, lip=0.05, proud=0.014, segs=14,
             sill=0.25, lip_mat='Cladding')

    pane(v, 'body', [(-0.79, 1.13, -2.0), (0.79, 1.13, -2.0), (0.68, 1.77, -1.2), (-0.68, 1.77, -1.2)], (0, -0.75, 1),
         nu=8, nv=4, mirror=False)
    pane(v, 'body', side_quad(-1.52, -0.62, 1.12, 1.66, slant=0.42), (-1, 0, 0), nu=5, nv=3)
    pane(v, 'body', side_quad(-0.42, 0.62, 1.14, 1.64), (-1, 0, 0), nu=4, nv=3)
    pane(v, 'body', [(0.82, 1.14, 2.7), (0.06, 1.14, 2.7), (0.06, 1.66, 2.7), (0.78, 1.66, 2.7)], (0, 0, -1), nu=3, nv=2)

    lamp(v, 'body', [(0.5, 0.7, -2.6), (0.86, 0.74, -2.25), (0.84, 0.92, -2.15), (0.54, 0.86, -2.5)], (-0.45, -0.2, 1),
         'LampLens', nu=4, nv=3, rounded=0.4)
    v.patch('body', front_quad(0.46, 0.64, 0.8, -2.7), (0, 0, 1), 'Well', off=0.006, nu=6, nv=2, rounded=0.2, mirror=False)
    for y in (0.69, 0.745):
        v.patch('body', front_quad(0.42, y - 0.008, y + 0.008, -2.7), (0, 0, 1), 'Chrome', off=0.014, nu=6, nv=1,
                mirror=False)
    v.patch('body', front_quad(0.68, 0.33, 0.57, -2.7, 0.66), (0, 0, 1), 'Cladding', off=0.02, nu=8, nv=2, rounded=0.15,
            mirror=False)
    v.patch('body', [(0.6, 0.38, -2.7), (0.7, 0.38, -2.6), (0.7, 0.46, -2.6), (0.6, 0.46, -2.7)], (-0.3, 0, 1), 'LampLens',
            off=0.03, nu=2, nv=1, rounded=0.6)
    number_plate(v, -2.7, 0.44, 1)
    v.seam('body', [(0.76, 1.4, -1.98), (0.7, 1.4, -2.2), (0.5, 1.4, -2.36), (0, 1.4, -2.4)], (0, -1, 0), step=0.12)
    v.tube([(0.06, 1.15, -1.94), (0.62, 1.2, -1.78)], 0.011, 'Trim', segs=4)
    v.tube([(-0.62, 1.16, -1.83), (-0.06, 1.2, -1.86)], 0.011, 'Trim', segs=4)

    v.seam('body', [(1.6, 1.12, -1.56), (1.6, 0.7, -1.18), (1.6, 0.35, -1.12), (1.6, 0.3, -0.6), (1.6, 1.76, -0.52)],
           (-1, 0, 0), step=0.16)
    v.seam('body', [(1.6, 1.76, -0.48), (1.6, 0.3, -0.46), (1.6, 0.3, 0.98), (1.6, 1.0, 1.0), (1.6, 1.76, 0.98)],
           (-1, 0, 0), step=0.18)
    v.seam('body', [(1.6, 1.0, 1.02), (1.6, 1.0, 2.3)], (-1, 0, 0), width=0.022, step=0.3)
    handle(v, -0.72, 0.98, x=1.6)
    handle(v, -0.3, 0.98, x=1.6)
    v.patch('body', side_quad(-1.1, 1.08, 0.42, 0.52), (-1, 0, 0), 'Cladding', off=0.018, nu=10, nv=1)
    mirrors(v, 1.1, 1.2, -1.38, mat='Cladding', size=(0.2, 0.24, 0.1))

    lamp(v, 'body', [(0.8, 0.8, 2.7), (0.93, 0.8, 2.7), (0.9, 1.12, 2.7), (0.8, 1.12, 2.7)], (0, 0, -1), 'TailRed', nu=2,
         nv=3, rounded=0.2)
    v.patch('body', [(0.81, 0.92, 2.7), (0.915, 0.92, 2.7), (0.91, 0.99, 2.7), (0.81, 0.99, 2.7)], (0, 0, -1), 'Amber',
            off=0.018, nu=2, nv=1)
    v.seam('body', [(0, 1.84, 2.7), (0, 0.5, 2.7)], (0, 0, -1), mirror=False, step=0.2)
    v.patch('body', front_quad(0.86, 0.35, 0.48, 2.7), (0, 0, -1), 'Cladding', off=0.04, nu=8, nv=1, mirror=False)
    number_plate(v, 2.7, 0.62, -1)
    v.box((0.14, 0.95, 2.48), (0.03, 0.16, 0.03), 'Trim', bevel=0)
    for x in (-0.55, 0.55):
        v.box((x, 1.985, 0.6), (0.035, 0.03, 2.6), 'Trim', bevel=0.008)
    for z in (-0.4, 0.6, 1.6):
        v.box((0, 2.005, z), (1.2, 0.025, 0.05), 'Trim', bevel=0.006)
    return finish(v, wheel, [('f', -1.6, 0.34), ('r', 1.6, 0.34)], 0.885, ('Paint',))


def build_bus(name, destination):
    """Low-floor city bus, 8.6 m. Doors on the right-hand kerb side, driver on the left."""
    wheel = build_wheel(name + '_wheel', 0.46, 0.27, 0.3, 0, 20, spoke_mat='Steel')
    v = Vehicle(name)
    c = {
        'floor': curve([(-4.3, 0.34), (-4.0, 0.28), (4.0, 0.28), (4.3, 0.36)]),
        'width': curve([(-4.3, 1.02), (-4.2, 1.12), (-3.9, 1.19), (-3.5, 1.205), (3.9, 1.205), (4.2, 1.17), (4.3, 1.1)]),
        'top': curve([(-4.3, 2.52), (-4.2, 2.66), (-3.95, 2.74), (-3.4, 2.76), (3.9, 2.76), (4.2, 2.72), (4.3, 2.62)]),
        'belt': curve([(-4.3, 1.2), (4.3, 1.2)]),
        'lean': curve([(-4.3, 0.06), (4.3, 0.06)]),
        'crown': curve([(-4.3, 0.02), (4.3, 0.04)]),
    }

    def rake(x, y, z):
        front = max(0.0, min(1.0, (-3.3 - z) / 1.0))
        return (x, y, z + front * (max(0.0, y - 1.0) * 0.13 + (abs(x) / 1.2) ** 2 * 0.05))

    body = v.body(stations(-4.3, 4.3, 22, ends=0.6), tall_ring(c), lambda j, z: 'Cladding' if j in (0, 1) else 'Paint',
                  angle=40, warp=rake)
    v.add_surface('body', body)
    axles = [(-2.0, 0.46), (2.25, 0.46)]
    v.arches(body, 'body', axles, 0.52, half_width=1.22, lip=0.04, proud=0.012, segs=16, sill=0.3, lip_mat='Cladding')

    # Glazing: one dark band per side split into panes, doors on the right only
    front, back = (0, 0, 1), (0, 0, -1)
    v.patch('body', side_quad(-3.98, 4.08, 1.14, 2.28), (-1, 0, 0), 'Seal', off=0.004, nu=20, nv=3)
    v.add_surface('band', body, *v.parts[-2:])
    spans = [(-1.5, -0.32), (-0.26, 0.92), (0.98, 2.16), (2.22, 3.1), (3.16, 4.02)]
    for a, b in spans:
        if a != -0.26:
            v.patch('band', side_quad(a, b, 1.19, 2.23), (-1, 0, 0), 'Glass', off=0.006, nu=3, nv=3, rounded=0.08)
    left = [(-3.92, -2.92), (-2.86, -1.56), (-0.26, 0.92)]
    for a, b in left:
        v.patch('band', [(-p[0], p[1], p[2]) for p in side_quad(a, b, 1.19, 2.23)], (1, 0, 0), 'Glass', off=0.006, nu=3,
                nv=3, rounded=0.08, mirror=False)
    v.patch('band', side_quad(-2.64, -1.56, 1.19, 2.23), (-1, 0, 0), 'Glass', off=0.006, nu=3, nv=3, rounded=0.08,
            mirror=False)
    for a, b in ((-3.86, -2.72), (-0.24, 0.9)):
        v.patch('band', side_quad(a, b, 0.34, 2.3), (-1, 0, 0), 'Trim', off=0.008, nu=4, nv=6, mirror=False)
        v.add_surface('door', v.parts[-1])
        mid = (a + b) / 2
        for p, q in ((a + 0.05, mid - 0.03), (mid + 0.03, b - 0.05)):
            v.patch('door', side_quad(p, q, 0.46, 2.22), (-1, 0, 0), 'Glass', off=0.006, nu=2, nv=6, rounded=0.06,
                    mirror=False)
        for s in (-1, 1):
            v.tube([(1.235, 0.85, mid + s * 0.07), (1.225, 1.6, mid + s * 0.07)], 0.014, 'DisplayText', segs=5)

    pane(v, 'body', front_quad(0.96, 1.05, 2.2, -4.6, 0.94), front, nu=8, nv=4, rounded=0.1, mirror=False, frame=0.03)
    v.patch('body', front_quad(0.92, 2.27, 2.52, -4.6, 0.88), front, 'Display', off=0.014, nu=6, nv=2, rounded=0.08,
            mirror=False)
    v.add_surface('display', v.parts[-1])
    v.text('display', destination, (0, 2.395, -4.6), 0.14, front, 'DisplayText', off=0.014, spacing=1.05, bold=0.004)
    v.patch('body', side_quad(-1.42, -0.42, 2.05, 2.21), (-1, 0, 0), 'Display', off=0.02, nu=2, nv=1, mirror=False)
    v.add_surface('side_display', v.parts[-1])
    v.text('side_display', destination, (1.6, 2.13, -0.92), 0.095, (-1, 0, 0), 'DisplayText')
    for s in (-1, 1):
        v.tube([(s * 0.05, 1.03, -4.36), (s * 0.55, 1.12, -4.35), (s * 0.5, 1.75, -4.27)], 0.012, 'Trim', segs=4)

    # Front end
    lamp(v, 'body', [(0.66, 0.56, -4.6), (0.98, 0.58, -4.5), (0.98, 0.74, -4.5), (0.66, 0.72, -4.6)], (-0.25, 0, 1),
         'LampLens', nu=4, nv=2, rounded=0.5, frame=0.03)
    v.patch('body', [(0.68, 0.76, -4.6), (0.97, 0.78, -4.5), (0.97, 0.81, -4.5), (0.68, 0.79, -4.6)], (-0.25, 0, 1),
            'Amber', off=0.012, nu=3, nv=1)
    v.patch('body', front_quad(0.5, 0.62, 0.86, -4.6), front, 'Trim', off=0.008, nu=6, nv=2, rounded=0.15, mirror=False)
    v.patch('body', front_quad(0.98, 0.36, 0.48, -4.6), front, 'Cladding', off=0.03, nu=8, nv=1, mirror=False)
    number_plate(v, -4.6, 0.55, 1)
    for s, z in ((1, -4.46), (-1, -4.46)):
        v.tube([(s * 1.0, 2.5, -4.1), (s * 1.2, 2.52, -4.42), (s * 1.24, 2.4, z)], 0.022, 'Trim', segs=5)
        v.box((s * 1.24, 2.17, z), (0.2, 0.42, 0.1), 'Trim', bevel=0.03)
        v.box((s * 1.24, 2.17, z + 0.052), (0.15, 0.36, 0.01), 'Glass', bevel=0)

    # White skirt band under the windows
    for a, b in ((-3.95, 4.05),):
        v.patch('body', [(-p[0], p[1], p[2]) for p in side_quad(a, b, 0.98, 1.09)], (1, 0, 0), 'White', off=0.005, nu=16,
                nv=1, mirror=False)
    for a, b in ((-2.68, -0.28), (0.94, 4.05)):
        v.patch('body', side_quad(a, b, 0.98, 1.09), (-1, 0, 0), 'White', off=0.005, nu=8, nv=1, mirror=False)

    # Rear: window, engine grille, stacked lights
    pane(v, 'body', front_quad(0.88, 1.54, 2.26, 4.6, 0.86), back, nu=6, nv=2, mirror=False, frame=0.03)
    v.patch('body', front_quad(0.62, 0.74, 1.34, 4.6), back, 'Trim', off=0.01, nu=6, nv=2, rounded=0.08, mirror=False)
    for i in range(5):
        v.patch('body', front_quad(0.56, 0.82 + i * 0.1, 0.86 + i * 0.1, 4.6), back, 'DarkMetal', off=0.02, nu=4, nv=1,
                mirror=False)
    for y, m in ((0.72, 'TailRed'), (0.92, 'Amber'), (1.12, 'TailRed')):
        v.patch('body', [(0.8, y, 4.6), (0.98, y, 4.6), (0.98, y + 0.16, 4.6), (0.8, y + 0.16, 4.6)], back, m, off=0.016,
                nu=2, nv=2, rounded=0.7)
    v.patch('body', front_quad(0.98, 0.38, 0.52, 4.6), back, 'Cladding', off=0.03, nu=8, nv=1, mirror=False)
    number_plate(v, 4.6, 0.62, -1)

    # Roof: air conditioning, battery pod, hatch
    v.box((0, 2.86, -1.5), (1.6, 0.2, 1.9), 'White', bevel=0.05, taper=(0.92, 0.94))
    v.box((0, 2.865, 1.9), (1.7, 0.18, 2.5), 'White', bevel=0.05, taper=(0.92, 0.95))
    for x in (-0.38, 0.38):
        v.cylinder((x, 2.965, -1.5), 0.25, 0.03, 'Trim', axis='y', segs=14)
    v.box((0, 2.81, 0.1), (0.7, 0.06, 0.7), 'Cladding', bevel=0.02)
    return finish(v, wheel, [('f', -2.0, 0.46), ('r', 2.25, 0.46)], 1.045, ('Paint',))


def build_truck():
    """Cab-over box truck, 7.4 m."""
    wheel = build_wheel('truck_wheel', 0.46, 0.29, 0.3, 0, 20, spoke_mat='Steel')
    v = Vehicle('truck')
    c = {
        'floor': curve([(-3.7, 0.42), (-3.4, 0.38), (-1.75, 0.5)]),
        'width': curve([(-3.7, 0.94), (-3.6, 1.05), (-3.35, 1.12), (-1.85, 1.13), (-1.75, 1.1)]),
        'top': curve([(-3.7, 2.02), (-3.6, 2.22), (-3.35, 2.36), (-2.8, 2.44), (-1.85, 2.46), (-1.75, 2.42)]),
        'belt': curve([(-3.7, 1.22), (-1.75, 1.3)]),
        'lean': curve([(-3.7, 0.1), (-1.75, 0.1)]),
        'crown': curve([(-3.7, 0.02), (-1.75, 0.04)]),
    }

    def rake(x, y, z):
        front = max(0.0, min(1.0, (-2.6 - z) / 1.0))
        return (x, y, z + front * (max(0.0, y - 1.2) * 0.2 + (abs(x) / 1.1) ** 2 * 0.06))

    cab = v.body(stations(-3.7, -1.75, 12, ends=0.6), tall_ring(c), lambda j, z: 'Cladding' if j in (0, 1) else 'Paint',
                 angle=40, warp=rake)
    v.add_surface('body', cab)
    v.arches(cab, 'body', [(-2.6, 0.46)], 0.54, half_width=1.15, lip=0.06, proud=0.02, segs=16, sill=0.42,
             lip_mat='Cladding', depth=0.42)

    front = (0, 0, 1)
    pane(v, 'body', front_quad(0.91, 1.34, 2.02, -4.0, 0.82), front, nu=8, nv=4, mirror=False, frame=0.03)
    v.box((0, 2.2, -3.62), (1.7, 0.05, 0.26), 'Trim', bevel=0.015, rot=(-18, 0, 0))
    pane(v, 'body', side_quad(-3.28, -2.28, 1.36, 2.0, slant=0.16), (-1, 0, 0), nu=4, nv=3)
    v.seam('body', [(1.6, 2.12, -3.2), (1.6, 1.3, -3.4), (1.6, 0.95, -3.36)], (-1, 0, 0), step=0.16)
    v.seam('body', [(1.6, 2.12, -2.18), (1.6, 0.8, -2.12)], (-1, 0, 0), step=0.16)
    handle(v, -2.34, 1.2, x=1.6)
    v.patch('body', front_quad(0.78, 0.84, 1.2, -4.0, 0.8), front, 'Trim', off=0.006, nu=8, nv=2, rounded=0.15,
            mirror=False)
    for i in range(4):
        v.patch('body', front_quad(0.72, 0.87 + i * 0.085, 0.9 + i * 0.085, -4.0), front, 'Chrome', off=0.016, nu=6, nv=1,
                mirror=False)
    v.box((0, 0.56, -3.68), (2.16, 0.3, 0.22), 'Cladding', bevel=0.05, taper=(0.98, 0.8))
    for s in (1, -1):
        v.box((0.82 * s, 0.6, -3.795), (0.36, 0.15, 0.03), 'LampLens', bevel=0.02)
        v.box((0.57 * s, 0.6, -3.79), (0.1, 0.11, 0.03), 'Amber', bevel=0.015)
        v.box((0.7 * s, 0.46, -3.795), (0.2, 0.05, 0.02), 'LampLens', bevel=0.008)
        v.tube([(1.02 * s, 2.14, -3.2), (1.22 * s, 2.12, -3.42), (1.24 * s, 1.5, -3.42)], 0.018, 'Trim', segs=5)
        v.box((1.24 * s, 1.82, -3.42), (0.22, 0.46, 0.1), 'Trim', bevel=0.03)
        v.box((1.24 * s, 1.82, -3.366), (0.17, 0.4, 0.01), 'Glass', bevel=0)
        v.box((1.06 * s, 0.52, -2.02), (0.12, 0.05, 0.3), 'DarkMetal', bevel=0.01)
    v.box((0, 0.6, -3.795), (0.52, 0.11, 0.015), 'White', bevel=0)
    for x in (-0.7, -0.35, 0, 0.35, 0.7):
        v.box((x, 2.47, -3.05), (0.12, 0.05, 0.06), 'Amber', bevel=0.012)
    # Wind deflector up to the box
    v.box((0, 2.56, -2.25), (1.9, 0.26, 0.95), 'Paint', bevel=0.05, taper=(0.9, 0.45), shift=(0, 0.2))

    # Cargo box with a coloured lower rail, corner posts and roller door
    v.box((0, 1.77, 1.05), (2.34, 1.94, 5.2), 'White', bevel=0.03)
    v.box((0, 0.86, 1.05), (2.38, 0.14, 5.24), 'Paint', bevel=0.02)
    v.box((0, 2.7, 1.05), (2.37, 0.09, 5.24), 'DarkMetal', bevel=0.02)
    for s in (1, -1):
        for z in (-1.55, 3.64):
            v.box((1.155 * s, 1.77, z), (0.07, 1.9, 0.06), 'DarkMetal', bevel=0.015)
        v.add([(1.176 * s, 1.15, 3.2), (1.176 * s, 1.15, -1.3), (1.176 * s, 1.42, -1.3), (1.176 * s, 1.78, 3.2)],
              [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], 'Paint')
        v.add([(1.176 * s, 1.86, 3.2), (1.176 * s, 1.47, -1.3), (1.176 * s, 1.52, -1.3), (1.176 * s, 1.95, 3.2)],
              [[0, 1, 2, 3] if s > 0 else [3, 2, 1, 0]], 'Paint')
    for i in range(7):
        v.box((0, 1.06 + i * 0.235, 3.652), (2.1, 0.215, 0.03), 'White', bevel=0.012)
    v.box((0, 1.0, 3.675), (0.3, 0.05, 0.03), 'DarkMetal', bevel=0.008)

    # Chassis, tank, side guards, mudguards, tail lights
    for s in (1, -1):
        v.box((0.42 * s, 0.66, 0.9), (0.1, 0.22, 5.5), 'Trim', bevel=0)
        v.box((1.1 * s, 0.62, -0.1), (0.04, 0.09, 2.3), 'Steel', bevel=0.01)
        v.box((1.1 * s, 0.42, -0.1), (0.04, 0.09, 2.3), 'Steel', bevel=0.01)
        v.box((1.1 * s, 0.6, 3.2), (0.04, 0.09, 0.6), 'Steel', bevel=0.01)
        v.box((0.94 * s, 0.5, 2.72), (0.34, 0.34, 0.02), 'Trim', bevel=0)
        v.box((0.94 * s, 0.6, 3.66), (0.42, 0.14, 0.05), 'TailRed', bevel=0.012)
        v.box((0.7 * s, 0.6, 3.665), (0.1, 0.12, 0.05), 'Amber', bevel=0.012)
    v.cylinder((0.78, 0.6, -0.55), 0.24, 0.9, 'Steel', axis='z', segs=14)
    v.box((-0.78, 0.6, -0.5), (0.4, 0.4, 0.7), 'Trim', bevel=0.03)
    v.box((0, 0.44, 3.62), (2.2, 0.1, 0.08), 'DarkMetal', bevel=0.012)
    v.box((0, 0.6, 3.665), (0.5, 0.11, 0.015), 'White', bevel=0)
    v.box((0, 0.72, 2.1), (1.5, 0.12, 0.3), 'Trim', bevel=0)
    v.cylinder((0, 0.46, 2.1), 0.09, 1.7, 'Trim', segs=8)
    v.cylinder((0, 0.46, -2.6), 0.08, 1.7, 'Trim', segs=8)
    return finish(v, wheel, [('f', -2.6, 0.46), ('r', 2.1, 0.46)], 0.99, ('Paint',))


BUILDERS = {
    'taxi': build_taxi,
    'sedan': build_saloon,
    'police': build_police,
    'hatchback': build_hatchback,
    'van': build_van,
    'bus': lambda: build_bus('bus', '29  MIKO\u0141\u00d3W'),
    'bus_czernica': lambda: build_bus('bus_czernica', '920 WROC\u0141AW'),
    'truck': build_truck,
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    names = [a for a in args if a in BUILDERS] or list(BUILDERS)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    x = 0.0
    for name in names:
        obj = BUILDERS[name]()
        # Line the finished cars up side by side; the game ignores where they are parked.
        obj.location = Vector((x, 0, 0))
        x += 3.5
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        wheel = obj.children[0].data
        print(f'{name}: {tris} tris, wheel {sum(len(p.vertices) - 2 for p in wheel.polygons)} tris')
    for obj in list(bpy.data.objects):
        if obj.parent is None and not obj.children:
            bpy.data.objects.remove(obj)  # the loose wheels the parented copies were made from
    if '--no-save' not in args:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'vehicles.blend'), compress=True)
    out = next((a[6:] for a in args if a.startswith('--out=')), None)
    export_glb(out)


main()
