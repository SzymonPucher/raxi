"""Models every car in the game and writes vehicles.blend plus the GLB the game loads.

    blender -b -P blender/build_vehicles.py            (Blender 5.x)
    python blender/build_vehicles.py                   (or with `pip install bpy`)

Pass names to build only some of them while iterating: `... -- taxi sedan --no-save`.
"""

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


def build_taxi():
    """Low wide-body coupe: 4.4 m long, wheels at z +-1.42 / x +-0.86, radius 0.36 (vehicle.ts)."""
    wheel = build_wheel('taxi_wheel', 0.36, 0.3, 0.27, 5, 32, spoke_mat='Rim', twin=True, dish=0.055,
                        spoke_width=0.062)
    v = Vehicle('taxi')
    c = {
        'floor': curve([(-2.2, 0.2), (-1.9, 0.15), (1.8, 0.15), (2.2, 0.27)]),
        'sill_w': curve([(-2.2, 0.66), (-2.05, 0.8), (-1.42, 0.92), (-0.6, 0.88), (0.6, 0.9), (1.42, 0.95), (2.0, 0.9),
                         (2.2, 0.78)]),
        'side_w': curve([(-2.2, 0.7), (-2.12, 0.8), (-1.9, 0.91), (-1.42, 0.985), (-0.75, 0.93), (-0.1, 0.9),
                         (0.6, 0.945), (1.42, 1.01), (1.9, 0.985), (2.12, 0.92), (2.2, 0.85)]),
        'side_y': curve([(-2.2, 0.34), (-1.42, 0.5), (0, 0.46), (1.42, 0.56), (2.2, 0.56)]),
        'shoulder_w': curve([(-2.2, 0.66), (-2.05, 0.8), (-1.42, 0.925), (-0.75, 0.87), (0, 0.845), (0.6, 0.875),
                             (1.42, 0.95), (1.9, 0.92), (2.2, 0.8)]),
        'shoulder_y': curve([(-2.2, 0.43), (-2.0, 0.58), (-1.7, 0.75), (-1.38, 0.81), (-0.8, 0.77), (-0.1, 0.74),
                             (0.6, 0.79), (1.35, 0.9), (1.8, 0.89), (2.2, 0.83)]),
        'crest_w': curve([(-2.2, 0.56), (-1.42, 0.78), (-0.5, 0.79), (0.3, 0.78), (1.42, 0.83), (2.2, 0.72)]),
        'crest_y': curve([(-2.2, 0.465), (-2.0, 0.62), (-1.7, 0.8), (-1.38, 0.865), (-0.8, 0.83), (-0.1, 0.79),
                          (0.6, 0.83), (1.35, 0.945), (1.8, 0.935), (2.12, 0.9), (2.2, 0.86)]),
        'inner_w': curve([(-2.2, 0.4), (-1.42, 0.5), (-0.5, 0.6), (1.42, 0.62), (2.2, 0.55)]),
        'inner_y': curve([(-2.2, 0.47), (-2.0, 0.585), (-1.5, 0.7), (-0.8, 0.79), (0, 0.8), (1.3, 0.88), (1.8, 0.9),
                          (2.1, 0.93), (2.2, 0.88)]),
        'centre_y': curve([(-2.2, 0.475), (-2.0, 0.6), (-1.5, 0.725), (-0.8, 0.82), (0, 0.82), (1.3, 0.88),
                           (1.8, 0.91), (2.1, 0.945), (2.2, 0.89)]),
    }
    zs = sorted(set(stations(-2.2, 2.2, 34, ends=0.45)))
    body = v.body(zs, standard_ring(c), lambda j, z: 'Cladding' if j in (0, 1) else 'Paint', refine=2, angle=38)
    v.add_surface('body', body)

    cabin = v.cabin(
        [
            ((0, 0.78, -0.86), (0, 1.175, -0.02), (0, 0.02, -0.02)),
            ((0.36, 0.78, -0.82), (0.29, 1.172, 0.0), (0, 0.02, -0.02)),
            ((0.67, 0.77, -0.66), (0.5, 1.155, 0.07), (0.01, 0.02, -0.01)),
            ((0.755, 0.77, -0.52), (0.555, 1.14, 0.14), (0.02, 0.01, 0)),
            ((0.77, 0.77, 0.3), (0.575, 1.145, 0.38), (0.025, 0, 0)),
            ((0.77, 0.77, 0.38), (0.575, 1.145, 0.44), (0.025, 0, 0)),
            ((0.745, 0.8, 1.02), (0.55, 1.135, 0.72), (0.02, 0.01, 0)),
            ((0.62, 0.82, 1.66), (0.46, 1.15, 0.86), (0.01, 0.045, 0)),
            ((0.3, 0.84, 1.76), (0.24, 1.165, 0.89), (0, 0.05, 0)),
            ((0, 0.84, 1.78), (0, 1.168, 0.9), (0, 0.05, 0)),
        ],
        ['ws*', 'ws*', None, 'door', None, 'quarter', None, 'rw*', 'rw*'],
        'Roof', crown=0.045, pillar='Roof', rows=(0, 0.07, 0.28, 0.5, 0.72, 0.94, 1), recess=0.006)
    v.add_surface('cabin', cabin)
    v.add_surface('all', body, cabin)

    wheels = [(-1.42, 0.36), (1.42, 0.36)]
    v.arches(body, 'body', wheels, 0.405, half_width=1.02, lip=0.05, proud=0.022, sill=0.17, segs=26, depth=0.4)

    # Nose: slim raked headlights with a running light, wide lower intake, splitter, plate
    down_back = (0, -0.75, 1)
    v.patch('body', [(0.4, 0.5, -2.2), (0.83, 0.55, -2.0), (0.83, 0.67, -1.86), (0.42, 0.58, -2.06)], (-0.25, -0.75, 1),
            'LampHousing', off=0.006, nu=6, nv=2, rounded=0.35)
    v.patch('body', [(0.44, 0.525, -2.17), (0.6, 0.545, -2.1), (0.61, 0.6, -2.03), (0.455, 0.57, -2.09)],
            (-0.2, -0.75, 1), 'Headlight', off=0.014, nu=3, nv=2, rounded=0.6)
    v.patch('body', [(0.63, 0.55, -2.09), (0.77, 0.575, -1.99), (0.77, 0.635, -1.91), (0.635, 0.605, -2.02)],
            (-0.25, -0.75, 1), 'Headlight', off=0.014, nu=3, nv=2, rounded=0.6)
    v.patch('body', [(-0.56, 0.235, -2.3), (0.56, 0.235, -2.3), (0.6, 0.385, -2.3), (-0.6, 0.385, -2.3)], (0, 0, 1),
            'Well', off=0.004, nu=10, nv=2, rounded=0.3, mirror=False)
    for y in (0.275, 0.315, 0.355):
        v.patch('body', [(-0.55, y - 0.007, -2.3), (0.55, y - 0.007, -2.3), (0.55, y + 0.007, -2.3),
                         (-0.55, y + 0.007, -2.3)], (0, 0, 1), 'DarkMetal', off=0.012, nu=10, nv=1, mirror=False)
    v.patch('body', [(0.68, 0.25, -2.3), (0.86, 0.25, -2.1), (0.86, 0.39, -2.1), (0.7, 0.39, -2.3)], (-0.45, 0, 1),
            'Well', off=0.009, nu=6, nv=3, rounded=0.5)
    for side, name in ((1, 'BlinkerRight'), (-1, 'BlinkerLeft')):
        q = [(0.7, 0.415, -2.3), (0.86, 0.43, -2.1), (0.86, 0.465, -2.1), (0.7, 0.45, -2.3)]
        if side < 0:
            q = [(-q[i][0], q[i][1], q[i][2]) for i in (1, 0, 3, 2)]
        v.patch('body', q, (-0.45 * side, 0, 1), name, off=0.012, nu=5, nv=1, mirror=False)
    v.box((0, 0.315, -2.222), (0.46, 0.14, 0.02), 'Trim', bevel=0.005)
    v.add([(0.21, 0.255, -2.2345), (-0.21, 0.255, -2.2345), (-0.21, 0.375, -2.2345), (0.21, 0.375, -2.2345)],
          [[0, 1, 2, 3]], 'Plate', uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    v.plate([(0, -2.33), (0.45, -2.31), (0.72, -2.25), (0.88, -2.12), (0.96, -1.93), (0.93, -1.86), (0, -1.86)],
            0.125, 0.155, 'Carbon')
    v.box((0.955, 0.18, -2.0), (0.02, 0.1, 0.22), 'Carbon', bevel=0.005, mirror=True)

    # Bonnet: shut line, twin vents, wipers
    v.seam('body', [(0.62, 1, -0.86), (0.6, 1, -1.35), (0.5, 1, -1.86), (0.3, 1, -1.96), (0, 1, -1.98)], (0, -1, 0))
    for i in range(3):
        z = -1.42 + i * 0.1
        v.patch('body', [(0.2, 1, z), (0.44, 1, z + 0.045), (0.44, 1, z - 0.005), (0.2, 1, z - 0.05)], (0, -1, 0.0),
                'Well', off=0.005, nu=2, nv=1)
    v.tube([(0.1, 0.845, -0.88), (0.12, 0.865, -0.8), (0.5, 0.885, -0.65)], 0.009, 'Trim', segs=5)
    v.tube([(-0.5, 0.835, -0.8), (-0.45, 0.865, -0.74), (-0.08, 0.89, -0.75)], 0.009, 'Trim', segs=5)

    # Sides: door, intake ahead of the rear wheel, checker band, skirts, mirrors
    v.seam('all', [(1.1, 0.79, -0.62), (1.1, 0.68, -0.68), (1.1, 0.4, -0.68), (1.1, 0.26, -0.6), (1.1, 0.24, 0.3),
                   (1.1, 0.36, 0.5), (1.1, 0.62, 0.52), (1.1, 0.8, 0.38)], (-1, 0, 0))
    v.patch('body', [(1.1, 0.66, 0.36), (1.1, 0.66, 0.2), (1.1, 0.69, 0.2), (1.1, 0.69, 0.36)], (-1, 0, 0), 'Trim',
            off=0.008, nu=2, nv=1)
    v.patch('body', [(1.1, 0.33, 0.94), (1.1, 0.3, 0.6), (1.1, 0.62, 0.72), (1.1, 0.68, 0.98)], (-1, 0, 0), 'Well',
            off=0.004, nu=3, nv=3, rounded=0.3)
    v.patch('body', [(1.1, 0.27, 0.66), (1.1, 0.27, 0.6), (1.1, 0.64, 0.72), (1.1, 0.66, 0.79)], (-1, 0, 0), 'Carbon',
            off=0.04, nu=1, nv=4)
    v.patch('body', [(1.1, 0.5, 0.54), (1.1, 0.5, -0.9), (1.1, 0.62, -0.9), (1.1, 0.62, 0.57)], (-1, 0, 0), 'Checker',
            off=0.005, nu=10, nv=2, uv=(0, 0, 3, 1))
    v.box((0.93, 0.165, 0), (0.12, 0.07, 1.84), 'Carbon', bevel=0.012, taper=(0.7, 0.98), mirror=True)
    v.box((0.985, 0.2, 0.84), (0.02, 0.12, 0.16), 'Carbon', bevel=0.004, taper=(1, 0.5), shift=(0, 0.03), mirror=True)
    v.box((0.965, 0.905, -0.47), (0.2, 0.1, 0.11), 'Paint', bevel=0.028, segs=2, taper=(0.92, 0.8), mirror=True)
    v.box((0.965, 0.905, -0.412), (0.165, 0.07, 0.01), 'Glass', bevel=0.003, mirror=True)
    v.box((0.83, 0.862, -0.47), (0.16, 0.022, 0.05), 'Roof', bevel=0.005, rot=(0, 0, 14), mirror=True)
    v.seam('body', [(1.1, 0.8 + 0.055 * y, 1.16 + 0.055 * z) for y, z in
                    ((1, 0), (0.7, 0.7), (0, 1), (-0.7, 0.7), (-1, 0), (-0.7, -0.7), (0, -1), (0.7, -0.7))],
           (-1, -0.3, 0), closed=True, step=0.2, mirror=False)

    # Tail: full-width light bar, reverse lights, plate, mesh, diffuser, four pipes
    v.patch('body', [(0.86, 0.66, 2.3), (-0.86, 0.66, 2.3), (-0.8, 0.8, 2.3), (0.8, 0.8, 2.3)], (0, 0, -1), 'LampHousing',
            off=0.006, nu=12, nv=2, rounded=0.25, mirror=False)
    v.patch('body', [(0.83, 0.685, 2.3), (0.4, 0.685, 2.3), (0.4, 0.78, 2.3), (0.79, 0.78, 2.3)], (0, 0, -1), 'BrakeLight',
            off=0.02, nu=4, nv=2, rounded=0.3)
    v.patch('body', [(0.4, 0.72, 2.3), (-0.4, 0.72, 2.3), (-0.4, 0.745, 2.3), (0.4, 0.745, 2.3)], (0, 0, -1),
            'BrakeLight', off=0.016, nu=4, nv=1, mirror=False)
    v.patch('body', [(0.6, 0.6, 2.3), (0.42, 0.6, 2.3), (0.42, 0.635, 2.3), (0.6, 0.635, 2.3)], (0, 0, -1), 'Reverse',
            off=0.012, nu=2, nv=1)
    for side, name in ((1, 'BlinkerRight'), (-1, 'BlinkerLeft')):
        q = [(0.8, 0.6, 2.3), (0.63, 0.6, 2.3), (0.63, 0.635, 2.3), (0.8, 0.635, 2.3)]
        if side < 0:
            q = [(-q[i][0], q[i][1], q[i][2]) for i in (1, 0, 3, 2)]
        v.patch('body', q, (0, 0, -1), name, off=0.012, nu=2, nv=1, mirror=False)
    v.patch('body', [(0.74, 0.33, 2.3), (-0.74, 0.33, 2.3), (-0.7, 0.56, 2.3), (0.7, 0.56, 2.3)], (0, 0, -1), 'Trim',
            off=0.008, nu=8, nv=2, rounded=0.25, mirror=False)
    v.box((0, 0.485, 2.222), (0.46, 0.15, 0.02), 'Trim', bevel=0.005)
    v.add([(-0.21, 0.425, 2.2345), (0.21, 0.425, 2.2345), (0.21, 0.545, 2.2345), (-0.21, 0.545, 2.2345)],
          [[0, 1, 2, 3]], 'Plate', uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])
    v.box((0, 0.215, 2.08), (1.56, 0.06, 0.4), 'Carbon', bevel=0.012, rot=(-14, 0, 0))
    for x in (0.12, 0.42, 0.68):
        v.box((x, 0.215, 2.12), (0.018, 0.11, 0.34), 'Carbon', bevel=0.004, taper=(1, 0.75), shift=(0, -0.03), mirror=True)
    for x in (0.24, 0.36):
        for s in (1, -1):
            v.lathe([(0.03, 0.06), (0.04, 0.09), (0.052, 0.09), (0.052, -0.12)], ['Well', 'Chrome', 'Chrome'],
                    centre=(x * s, 0.315, 2.19), axis='z', segs=16)
            v.lathe([(0, 0.055), (0.04, 0.055)], 'Well', centre=(x * s, 0.315, 2.19), axis='z', segs=16)

    # Swan-neck rear wing: cambered blade, end plates, two supports
    chord = [(-0.17, 0.0), (-0.1, 0.022), (0.02, 0.03), (0.17, 0.05), (0.17, 0.042), (0.02, 0.008), (-0.1, -0.006)]
    spans = [(-0.9, 0.0), (-0.5, 0.012), (0, 0.018), (0.5, 0.012), (0.9, 0.0)]
    verts = [(x, 1.12 + rise + y, 1.97 + z) for x, rise in spans for z, y in chord]
    m = len(chord)
    faces = [[i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k]
             for i in range(len(spans) - 1) for k in range(m)]
    v.add(verts, faces + [list(range(m)), list(range(len(verts) - m, len(verts)))], 'Carbon', fix_normals=True)
    v.box((0.905, 1.1, 1.98), (0.016, 0.17, 0.4), 'Carbon', bevel=0.004, taper=(1, 0.85), shift=(0, 0.02), mirror=True)
    for s in (1, -1):
        v.box((0.48 * s, 1.015, 1.96), (0.022, 0.23, 0.13), 'Carbon', bevel=0.004, taper=(1, 0.8), shift=(0, 0.02))

    # Roof sign: a light box on a black foot, lettered front and back
    v.box((0, 1.225, 0.34), (0.68, 0.04, 0.25), 'Trim', bevel=0.012, taper=(0.94, 0.85))
    v.box((0, 1.325, 0.34), (0.6, 0.17, 0.17), 'Sign', bevel=0.022, segs=2, taper=(0.93, 0.62))
    for s in (1, -1):
        z = lambda y: 0.34 - s * (0.0865 - (y - 1.24) / 0.17 * 0.0325)  # noqa: E731
        f = [(0.27 * s, 1.262, z(1.262)), (-0.27 * s, 1.262, z(1.262)), (-0.255 * s, 1.388, z(1.388)),
             (0.255 * s, 1.388, z(1.388))]
        v.add(f, [[0, 1, 2, 3]], 'Sign', uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]])

    return finish(v, wheel, [('f', -1.42, 0.36), ('r', 1.42, 0.36)], 0.86, TAXI_MATERIALS, samples=64)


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


def build_saloon(name, police=False):
    """Mid-size three-box saloon, 4.35 m. The police car adds its livery, light bar and push bar."""
    wheel = build_wheel(f'{name}_wheel', 0.33, 0.215, 0.235, 0 if police else 5, 18, dish=0.04, spoke_width=0.1,
                        spoke_mat='DarkMetal' if police else 'Rim')
    v = Vehicle(name)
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
    roof = 'White' if police else 'Paint'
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
        roof, crown=0.035, pillar=roof, rows=(0, 0.09, 0.5, 0.94, 1), roof_rings=(0.9, 0.5))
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
    handle(v, 0.0, 0.745, mat='Trim' if police else 'Paint')
    handle(v, 0.86, 0.765, mat='Trim' if police else 'Paint')
    v.patch('body', [(1.1, 0.27, 0.93), (1.1, 0.27, -0.93), (1.1, 0.335, -0.93), (1.1, 0.335, 0.93)], (-1, 0, 0),
            'Cladding', off=0.01, nu=8, nv=1)
    mirrors(v, 0.96, 0.95, -0.6, mat='Trim' if police else 'Paint')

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

    if police:
        # White doors with lettering, light bar, push bar
        for a, b in ((-0.755, 0.16), (0.2, 0.86)):
            rear = 0.86 + 0.15 if b > 0.5 else b
            v.patch('body', [(1.1, 0.345, b), (1.1, 0.345, a), (1.1, 0.85, a), (1.1, 0.85, rear)], (-1, 0, 0), 'White',
                    off=0.0035, nu=4, nv=4)
        v.add_surface('doors', *v.parts[-4:])
        for s in (1, -1):
            v.text('doors', 'POLICJA', (1.1 * s, 0.62, 0.12), 0.15, (-s, 0, 0), 'BeaconBlue', spacing=1.05, bold=0.004)
        v.box((0, 1.44, 0.2), (1.02, 0.035, 0.24), 'Trim', bevel=0.01)
        v.box((0.33, 1.5, 0.2), (0.36, 0.1, 0.22), 'BeaconBlue', bevel=0.02, taper=(0.95, 0.75))
        v.box((-0.33, 1.5, 0.2), (0.36, 0.1, 0.22), 'BeaconRed', bevel=0.02, taper=(0.95, 0.75))
        v.box((0, 1.49, 0.2), (0.28, 0.08, 0.2), 'White', bevel=0.012, taper=(0.98, 0.8))
        for y in (0.36, 0.6):
            v.tube([(-0.42, y, -2.28), (0.42, y, -2.28)], 0.022, 'Trim', segs=6)
        for s in (1, -1):
            v.box((0.3 * s, 0.46, -2.26), (0.045, 0.36, 0.09), 'Trim', bevel=0.01)
        v.tube([(0.35, 0.96, 1.75), (0.35, 1.5, 1.86)], 0.006, 'Trim', segs=4)
    return finish(v, wheel, [('f', -1.33, 0.33), ('r', 1.33, 0.33)], 0.815, ('Paint',))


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


def build_bus():
    """Low-floor city bus, 8.6 m. Doors on the right-hand kerb side, driver on the left."""
    wheel = build_wheel('bus_wheel', 0.46, 0.27, 0.3, 0, 20, spoke_mat='Steel')
    v = Vehicle('bus')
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
    v.text('display', '29  MIKO\u0141\u00d3W', (0, 2.395, -4.6), 0.15, front, 'DisplayText', spacing=1.05, bold=0.004)
    v.patch('body', side_quad(-1.42, -0.42, 2.05, 2.21), (-1, 0, 0), 'Display', off=0.02, nu=2, nv=1, mirror=False)
    v.add_surface('side_display', v.parts[-1])
    v.text('side_display', '29  MIKO\u0141\u00d3W', (1.6, 2.13, -0.92), 0.095, (-1, 0, 0), 'DisplayText')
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
    'sedan': lambda: build_saloon('sedan'),
    'police': lambda: build_saloon('police', police=True),
    'hatchback': build_hatchback,
    'van': build_van,
    'bus': build_bus,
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
