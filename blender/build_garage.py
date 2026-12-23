"""Builds the Raxi garage and the signs that float over garages, passengers and destinations.

    python -m venv venv && venv/bin/pip install bpy
    venv/bin/python blender/build_garage.py

Writes blender/garage.blend and src/assets/models/garage.glb. To change something by hand, edit
garage.blend and run export_garage.py; running this script again replaces the .blend.

Axes are the game's: X right, Y up, metres. The garage's front looks towards +Z, and cars can drive
in and out at both ends. Its objects:

  Garage        walls, roof and everything outside. The material Paint gets a colour per garage
  GarageInside  the workshop, which the game shows lit by its lamps
  GarageGlow    lamps and lettering that shine by themselves
  NameGarage    the name over both entrances. NameTaniArmani replaces it when a player turns that
                on in the restricted settings
  GarageFloor   concrete, laid on the terrain by the game; GarageLines is the paint on it

The signs Pickup1..3 (one to three dots: short, medium or long trip), Dropoff and Repair stand with
their tip at the origin. The material Tint gets the marker's colour.
"""

import math
import os
import sys

import bpy
import bmesh  # exists only once bpy is loaded

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import carkit  # noqa: E402
from carkit import Vehicle  # noqa: E402
from export_garage import BLEND, export_glb  # noqa: E402

COLOURS = {
    'Plinth': (0x3A4048, 0.9, 0.0),
    'Coping': (0xF6BE12, 0.6, 0.0),
    'Yellow': (0xFFC21A, 0.6, 0.0),
    'Black': (0x16191D, 0.7, 0.0),
    'Board': (0x14181E, 0.5, 0.0),
    'RoofSheet': (0x59626B, 0.6, 0.2),
    'RoofRib': (0x6F7982, 0.6, 0.2),
    'RoofFelt': (0x4A4E53, 0.95, 0.0),
    'Frame': (0xEDEFEF, 0.6, 0.0),
    'Pane': (0x35536B, 0.1, 0.0),
    'PaneLight': (0x6E95AE, 0.1, 0.0),
    'Skylight': (0x9CC6DB, 0.1, 0.0),
    'Shutter': (0xB9C0C6, 0.5, 0.4),
    'ShutterDark': (0x8D959C, 0.5, 0.4),
    'DoorRed': (0xB3322B, 0.6, 0.0),
    'WallIn': (0xE6E0D2, 0.9, 0.0),
    'WallInLow': (0x4F7F8C, 0.8, 0.0),
    'Ceiling': (0xA9ADA9, 0.9, 0.0),
    'Beam': (0x6B747C, 0.6, 0.3),
    'ToolRed': (0xD03A2E, 0.5, 0.0),
    'ToolBlue': (0x2F6FAE, 0.5, 0.0),
    'Bench': (0xA87648, 0.8, 0.0),
    'Peg': (0x7A5636, 0.9, 0.0),
    'Metal': (0xC3CAD0, 0.3, 0.8),
    'Rubber': (0x24272B, 0.9, 0.0),
    'Hub': (0xAEB6BD, 0.3, 0.8),
    'DrumBlue': (0x2B62A8, 0.6, 0.0),
    'DrumGreen': (0x3B8053, 0.6, 0.0),
    'Concrete1': (0xA6A49D, 0.95, 0.0),
    'Concrete2': (0x9E9C95, 0.95, 0.0),
    'Concrete3': (0xADABA4, 0.95, 0.0),
    'Epoxy1': (0x7E8A90, 0.7, 0.0),
    'Epoxy2': (0x78848A, 0.7, 0.0),
    'LineWhite': (0xF2F2EC, 0.8, 0.0),
    'Glow': (0xFFF3CF, 0.3, 0.0),
    'GlowYellow': (0xFFD21F, 0.3, 0.0),
    'Tint': (0xFFFFFF, 0.4, 0.0),
    'Face': (0xFFFFFF, 0.4, 0.0),
    'Ink': (0x1A222B, 0.5, 0.0),
    'DotOff': (0x47525E, 0.5, 0.0),
}
carkit.PALETTE.update(COLOURS)
carkit.MAT_INDEX.update({name: i for i, name in enumerate(carkit.PALETTE)})

W, D = 7.5, 6.0  # half width and half depth of the whole building
BAY = 5.1  # half width of the drive-through bay, wall to wall
WING_TOP, LINTEL, EAVES = 4.35, 4.7, 5.5
SUNK = 2.2  # walls go this far into the ground, for garages on a slope


# -- helpers -------------------------------------------------------------------------------------


def fine(obj, limit=1.3):
    """Splits long edges, so that baked shade stays close to the corners it belongs to."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for _ in range(6):
        long = [e for e in bm.edges if e.calc_length() > limit]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def block(v, x0, x1, y0, y1, z0, z1, mat, bevel=0.0, split=False):
    obj = v.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), mat, bevel=bevel)
    return fine(obj) if split else obj


class Side:
    """One face of the building seen from outside: u runs to the viewer's right, v up, w outwards."""

    def __init__(self, v, facing, out):
        self.v, self.out = v, out
        self.n = {'front': (0, 1), 'back': (0, -1), 'right': (1, 0), 'left': (-1, 0)}[facing]
        self.r = (self.n[1], -self.n[0])

    def p(self, u, y, w=0.0):
        d = self.out + w
        return (self.r[0] * u + self.n[0] * d, y, self.r[1] * u + self.n[1] * d)

    def block(self, u0, u1, y0, y1, w0, w1, mat, bevel=0.0, split=False):
        a, b = self.p(u0, y0, w0), self.p(u1, y1, w1)
        return block(self.v, min(a[0], b[0]), max(a[0], b[0]), y0, y1, min(a[2], b[2]), max(a[2], b[2]), mat, bevel, split)

    def outline(self, pts, w0, w1, mat, angle=30):
        """Extrudes an outline of (u, y), anticlockwise as the viewer sees it, from w0 out to w1."""
        n = len(pts)
        verts = [self.p(u, y, w1) for u, y in pts] + [self.p(u, y, w0) for u, y in pts]
        faces = [list(range(n)), list(range(2 * n - 1, n - 1, -1))]
        faces += [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
        return self.v.add(verts, faces, mat, angle=angle, fix_normals=True)

    def window(self, u, y, w, h, cols=2, rows=2, sill=True):
        f, t = 0.09, 0.05
        self.block(u - w / 2, u + w / 2, y, y + h, -0.02, 0.05, 'Frame')
        pw, ph = (w - f * 2 - t * (cols - 1)) / cols, (h - f * 2 - t * (rows - 1)) / rows
        for i in range(cols):
            for j in range(rows):
                u0, y0 = u - w / 2 + f + i * (pw + t), y + f + j * (ph + t)
                self.block(u0, u0 + pw, y0, y0 + ph, 0, 0.065, 'Pane')
                # A strip of sky across the glass
                k = min(pw, ph) * 0.42
                self.outline([(u0 + pw * 0.1, y0 + ph * 0.35), (u0 + pw * 0.1 + k * 0.6, y0 + ph * 0.35),
                              (u0 + pw * 0.45 + k * 0.6, y0 + ph * 0.92), (u0 + pw * 0.45, y0 + ph * 0.92)], 0, 0.072, 'PaneLight')
        if sill:
            self.block(u - w / 2 - 0.1, u + w / 2 + 0.1, y - 0.12, y, -0.02, 0.16, 'Plinth')

    def text(self, u, y, size, string, mat, w=0.0, depth=0.08, bold=0.0, spacing=1.0):
        """Raised lettering centred on u, standing on y; size is the height of the capitals."""
        curve = bpy.data.curves.new('text', 'FONT')
        curve.body, curve.resolution_u, curve.space_character = string, 3, spacing
        curve.offset, curve.extrude = bold, 0.5
        obj = bpy.data.objects.new('text', curve)
        bpy.context.scene.collection.objects.link(obj)
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        xs, ys = [c.co.x for c in mesh.vertices], [c.co.y for c in mesh.vertices]
        k = size / (max(ys) - min(ys))
        mid, low = (min(xs) + max(xs)) / 2, min(ys)
        verts = [self.p(u + (c.co.x - mid) * k, y + (c.co.y - low) * k, w + (c.co.z + 0.5) * depth) for c in mesh.vertices]
        faces = [list(f.vertices) for f in mesh.polygons]
        width = (max(xs) - min(xs)) * k
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(curve)
        self.v.add(verts, faces, mat, angle=30)
        return width


def hazard(side, u0, u1, y0, y1, w, step=0.42):
    """Slanting yellow and black stripes on a rectangle."""
    side.block(u0, u1, y0, y1, -0.05, w, 'Black')
    rise = u1 - u0
    y = y0 - rise
    while y < y1:
        pts = [(u0, y), (u1, y + rise), (u1, y + rise + step), (u0, y + step)]
        pts = clip(clip(pts, y0, 1), y1, -1)
        if len(pts) > 2:
            side.outline(pts, 0, w + 0.012, 'Yellow')
        y += step * 2


def clip(pts, level, keep):
    """Cuts a polygon at a height; keep is 1 for the part above and -1 for the part below."""
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        ina, inb = (a[1] - level) * keep >= 0, (b[1] - level) * keep >= 0
        if ina:
            out.append(a)
        if ina != inb:
            t = (level - a[1]) / (b[1] - a[1])
            out.append((a[0] + (b[0] - a[0]) * t, level))
    return [p for i, p in enumerate(out) if math.dist(p, out[i - 1]) > 1e-4]


def checker(side, u0, u1, y0, size, w, rows=2):
    side.block(u0, u1, y0, y0 + size * rows, -0.05, w, 'Black')
    n = round((u1 - u0) / size)
    s = (u1 - u0) / n
    for i in range(n):
        for j in range(rows):
            if (i + j) % 2 == 0:
                side.block(u0 + i * s, u0 + (i + 1) * s, y0 + j * size, y0 + (j + 1) * size, 0, w + 0.012, 'White')


def tyre(v, centre, axis='y', r=0.34, width=0.22, segs=20):
    h = width / 2
    v.lathe([(r * 0.62, -h * 0.8), (r * 0.9, -h), (r, -h * 0.6), (r, h * 0.6), (r * 0.9, h), (r * 0.62, h * 0.8)], 'Rubber',
            centre=centre, axis=axis, segs=segs, angle=50)
    v.lathe([(0, -h * 0.35), (r * 0.63, -h * 0.7), (r * 0.63, h * 0.7), (0, h * 0.35)], 'Hub', centre=centre, axis=axis, segs=segs)


def drum(v, x, z, mat, y=0.0):
    r = 0.29
    v.lathe([(0, 0), (r, 0), (r, 0.28), (r + 0.02, 0.3), (r, 0.32), (r, 0.56), (r + 0.02, 0.58), (r, 0.6), (r, 0.88), (r - 0.03, 0.88),
             (r - 0.03, 0.86), (0, 0.86)], mat, centre=(x, y, z), axis='y', segs=18)


def arch(half, spring, rise, steps=16):
    """Points of a shallow arch from the right end to the left."""
    radius = (half * half + rise * rise) / (2 * rise)
    a0 = math.asin(half / radius)
    return [(radius * math.sin(a), spring + rise - radius + radius * math.cos(a)) for a in
            (a0 - 2 * a0 * i / steps for i in range(steps + 1))]


# -- the garage ----------------------------------------------------------------------------------


def outside():
    v = Vehicle('Garage')
    for s in (1, -1):
        # Wings on both sides of the bay: an office and a store
        block(v, s * BAY, s * W, -SUNK, WING_TOP, -D, D, 'Paint', split=True)
        block(v, s * (BAY + 0.02), s * (W + 0.07), -SUNK, 0.62, -D - 0.07, D + 0.07, 'Plinth', split=True)
        block(v, s * (BAY - 0.0), s * (W + 0.14), WING_TOP, WING_TOP + 0.26, -D - 0.14, D + 0.14, 'Coping', bevel=0.03)
        block(v, s * (BAY + 0.0), s * (W - 0.22), WING_TOP + 0.2, WING_TOP + 0.28, -D + 0.22, D - 0.22, 'RoofFelt')
        # Wall between the wing's roof and the eaves
        block(v, s * (BAY + 0.004), s * (BAY + 0.25), WING_TOP, EAVES + 0.1, -D + 0.1, D - 0.1, 'Paint', split=True)
        block(v, s * (BAY + 0.002), s * (BAY + 0.4), EAVES + 0.02, EAVES + 0.16, -D, D, 'Coping', bevel=0.02)
    barrel(v)
    for facing in ('front', 'back'):
        gable(v, Side(v, facing, D), facing == 'front')
    wing_fronts(v)
    long_sides(v)
    roof_things(v)
    # Tyres to pick from beside the door
    for i in range(4):
        tyre(v, (6.75, 0.12 + i * 0.23, D + 0.5), r=0.36 - 0.01 * (i % 2))
    for i in range(3):
        tyre(v, (5.95, 0.12 + i * 0.23, D + 0.52), r=0.35)
    tyre(v, (6.35, 0.86, D + 0.5), r=0.35)
    return v.bake(own_materials=('Paint',), ao_strength=0.6, samples=40)


def barrel(v):
    """Corrugated barrel roof over the bay, with skylights."""
    pts = arch(BAY + 0.1, EAVES + 0.1, 1.45, 20)
    zs = [-D + 0.15 + (2 * D - 0.3) * i / 12 for i in range(13)]
    verts = [(x, y, z) for z in zs for x, y in pts]
    n = len(pts)
    faces, mats = [], []
    for i in range(12):
        for j in range(n - 1):
            faces.append([i * n + j + 1, i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1])
            glazed = j in (5, 6, 13, 14) and i % 3 != 0
            mats.append('Skylight' if glazed else 'RoofSheet')
    roof = v.add(verts, faces, mats, angle=40)
    if roof.data.polygons[n // 2].normal.z < 0:
        roof.data.flip_normals()
    for i in range(25):
        z = -D + 0.3 + (2 * D - 0.6) * i / 24
        rib = [(x * 1.004, y + 0.045) for x, y in pts]
        ring = [(x, y, z + dz) for dz in (-0.05, 0.05) for x, y in rib] + [(x, y - 0.045, z + dz) for dz in (-0.09, 0.09) for x, y in pts]
        f = []
        for j in range(n - 1):
            f += [[j + 1, j, n + j, n + j + 1], [2 * n + j + 1, 2 * n + j, j, j + 1], [n + j + 1, n + j, 3 * n + j, 3 * n + j + 1]]
        v.add(ring, f, 'RoofRib', angle=60)


def gable(v, side, front):
    """The end wall over the opening, its top a stepped arch, with the big sign."""
    top = arch(BAY - 0.55, EAVES + 1.25, 1.0, 18)
    shape = [(-BAY - 0.1, LINTEL), (BAY + 0.1, LINTEL), (BAY + 0.1, EAVES + 0.75), (BAY - 0.55, EAVES + 0.75)]
    shape += top + [(-BAY + 0.55, EAVES + 0.75), (-BAY - 0.1, EAVES + 0.75)]
    side.outline(shape, -0.34, 0.1, 'Paint')
    # Yellow coping along the top edge
    edge = shape[2:]
    for a, b in zip(edge, edge[1:]):
        flat = abs(a[1] - b[1]) < abs(a[0] - b[0])
        lift = 0.2 if flat else 0.0
        if not flat:
            continue
        side.outline([b, a, (a[0], a[1] + lift), (b[0], b[1] + lift)], -0.44, 0.22, 'Coping', angle=50)
    for s in (1, -1):
        side.block(s * (BAY - 0.55), s * (BAY - 0.37), EAVES + 0.75, EAVES + 1.25, -0.4, 0.16, 'Coping')
        # Posts at both sides of the opening, striped where bumpers reach
        side.block(s * (BAY - 0.3), s * (BAY + 0.32), -SUNK, LINTEL + 0.1, -0.5, 0.18, 'Paint', split=True)
        u = sorted((s * (BAY - 0.31), s * (BAY + 0.33)))
        side.block(u[0], u[1], -SUNK, 0.1, -0.52, 0.2, 'Plinth')
        hazard(side, u[0], u[1], 0.1, 1.5, 0.2)
        # Inner face of the post, seen when driving in
        side.block(s * (BAY - 0.32), s * (BAY - 0.2), 0.1, 1.5, -0.5, 0.19, 'Yellow')
        side.block(s * (BAY - 0.34), s * (BAY - 0.2), 0.55, 1.05, -0.5, 0.19, 'Black')
    checker(side, -BAY + 0.32, BAY - 0.32, LINTEL + 0.02, 0.21, 0.13)
    # Rolled-up shutter under the lintel
    side.block(-BAY + 0.3, BAY - 0.3, LINTEL - 0.12, LINTEL + 0.02, -0.5, 0.13, 'Coping')
    v.cylinder((0, LINTEL - 0.2, side.n[1] * (D - 0.55)), 0.3, 2 * BAY - 0.7, 'Shutter', axis='x', segs=16)
    for i in range(3):
        side.block(-BAY + 0.34, BAY - 0.34, LINTEL - 0.23 - i * 0.13, LINTEL - 0.12 - i * 0.13, -0.3, -0.25 + 0.02 * (i % 2),
                   'Shutter' if i % 2 else 'ShutterDark')
    side.block(-BAY + 0.34, BAY - 0.34, LINTEL - 0.6, LINTEL - 0.49, -0.34, -0.22, 'Yellow')
    # The sign board; its letters are in the glow object
    side.block(-4.5, 4.5, EAVES - 0.22, EAVES + 1.18, 0, 0.2, 'Coping', bevel=0.03)
    side.block(-4.38, 4.38, EAVES - 0.1, EAVES + 1.06, 0.1, 0.24, 'Board')
    # Round badge in the arch: a tyre with a spanner
    centre = side.p(0, EAVES + 1.75, 0.16)
    v.lathe([(0.3, -0.06), (0.42, -0.1), (0.46, 0), (0.42, 0.1), (0.3, 0.06)], 'Rubber', centre=centre, axis='z', segs=28, angle=60)
    v.cylinder(centre, 0.32, 0.08, 'Yellow', axis='z', segs=24)
    spanner(side, 0, EAVES + 1.75, 0.5, 'Black', 0.18, 0.23)
    # Lamps on arms over the board
    for u in (-3, -1, 1, 3):
        v.tube([side.p(u, EAVES + 1.12, 0.1), side.p(u, EAVES + 1.42, 0.3), side.p(u, EAVES + 1.4, 0.62)], 0.025, 'Black')
        v.lathe([(0.03, 0.08), (0.06, 0.06), (0.16, -0.05), (0.14, -0.05), (0, 0.02)], 'Black', centre=side.p(u, EAVES + 1.34, 0.64),
                axis='y', segs=12)


def spanner(side, u, y, size, mat, w0, w1, turn=math.radians(45)):
    """Open-ended spanner of the given length, at a slant."""
    def end(sign):
        jaw = []
        for i in range(13):
            a = math.radians(52 + (360 - 104) * i / 12)
            jaw.append((0.2 * math.cos(a), 0.2 * math.sin(a)))
        notch = [(-0.02, -0.1), (-0.02, 0.1)]
        return [((0.38 + x) * sign, yy * sign) for x, yy in jaw + notch]

    def place(pts):
        c, s = math.cos(turn), math.sin(turn)
        return [(u + (x * c - yy * s) * size, y + (x * s + yy * c) * size) for x, yy in pts]

    side.outline(place([(-0.3, -0.075), (0.3, -0.075), (0.3, 0.075), (-0.3, 0.075)]), w0, w1, mat)
    for sign in (1, -1):
        side.outline(place(end(sign)), w0, w1 + 0.004, mat)


def wing_fronts(v):
    front, back = Side(v, 'front', D), Side(v, 'back', D)
    mid = (BAY + 0.33 + W) / 2
    # Office: door and a window beside it
    front.block(-mid - 0.98, -mid + 0.02, 0.05, 2.3, -0.02, 0.07, 'Frame')
    front.block(-mid - 0.9, -mid - 0.06, 0.05, 2.22, 0, 0.1, 'DoorRed')
    front.block(-mid - 0.78, -mid - 0.18, 1.15, 2.05, 0, 0.115, 'Pane')
    front.block(-mid - 0.2, -mid - 0.13, 0.95, 1.12, 0, 0.17, 'Metal')
    front.block(-mid - 1.06, -mid + 0.1, -SUNK, 0.06, 0, 0.6, 'Concrete2')
    front.window(-mid + 0.55, 1.05, 0.8, 1.25, cols=1)
    canopy(v, front, -mid)
    # Store: one wide window
    front.window(mid, 1.05, 1.75, 1.35, cols=2)
    canopy(v, front, mid)
    for s in (1, -1):
        back.window(s * mid, 1.3, 1.5, 1.1)
    for s, word in ((-1, 'BIURO'), (1, 'OPONY')):
        front.block(s * mid - 0.95, s * mid + 0.95, 3.2, 3.85, 0, 0.09, 'Board', bevel=0.02)


def canopy(v, side, u):
    a, b = u - 1.02, u + 1.02
    n = 8
    for i in range(n):
        u0, u1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        mat = 'Yellow' if i % 2 else 'Black'
        side_pts = [(2.98, 0.0), (2.62, 0.75), (2.46, 0.75), (2.46, 0.72), (2.56, 0.7), (2.9, 0.0)]
        verts = [side.p(uu, y, w) for uu in (u0, u1) for y, w in side_pts]
        k = len(side_pts)
        faces = [[j, (j + 1) % k, (j + 1) % k + k, j + k] for j in range(k)] + [list(range(k)), list(range(2 * k - 1, k - 1, -1))]
        v.add(verts, faces, mat, angle=20, fix_normals=True)


def long_sides(v):
    for facing in ('left', 'right'):
        side = Side(v, facing, W)
        for u in (-4.1, -1.4, 1.4, 4.1):
            side.window(u, 1.15, 1.5, 1.25)
        # Taxi band under the coping, between two yellow lines
        side.block(-D, D, 3.92, 4.0, -0.02, 0.03, 'Yellow')
        checker(side, -D + 0.02, D - 0.02, 3.42, 0.24, 0.02)
        side.block(-D, D, 3.32, 3.4, -0.02, 0.03, 'Yellow')
        for u in (-D + 0.35, D - 0.35):
            v.tube([side.p(u, WING_TOP, 0.12), side.p(u, 0.1, 0.12)], 0.06, 'Shutter', segs=8)
        # Pilasters between the windows
        for u in (-2.75, 0, 2.75):
            side.block(u - 0.16, u + 0.16, -SUNK, 3.32, -0.02, 0.08, 'Paint', split=True)
            side.block(u - 0.17, u + 0.17, -SUNK, 0.64, 0, 0.11, 'Plinth')


def roof_things(v):
    y = WING_TOP + 0.27
    # Air conditioner, vents and a chimney
    block(v, -7.0, -5.9, y, y + 0.75, 1.4, 2.8, 'Metal', bevel=0.03)
    v.cylinder((-6.45, y + 0.77, 2.1), 0.42, 0.06, 'Black', axis='y', segs=18)
    v.cylinder((-6.45, y + 0.8, 2.1), 0.1, 0.05, 'Metal', axis='y', segs=10)
    block(v, 5.9, 6.7, y, y + 2.0, -3.6, -2.9, 'Plinth', bevel=0.02)
    block(v, 5.82, 6.78, y + 2.0, y + 2.14, -3.68, -2.82, 'Coping', bevel=0.02)
    for x, z in ((6.4, 1.2), (6.4, 3.0), (-6.5, -2.4)):
        v.cylinder((x, y + 0.2, z), 0.11, 0.45, 'Shutter', axis='y', segs=10)
        v.lathe([(0, 0.24), (0.13, 0.2), (0.22, 0.08), (0.22, 0), (0, 0)], 'Shutter', centre=(x, y + 0.42, z), axis='y', segs=12)


def inside():
    v = Vehicle('GarageInside')
    face = BAY - 0.025
    for s in (1, -1):
        x = s * face
        for y0, y1, mat in ((-SUNK, 1.3, 'WallInLow'), (1.3, 1.42, 'Yellow'), (1.42, EAVES + 0.12, 'WallIn')):
            fine(sheet(v, [(x, y0, -D + 0.3), (x, y0, D - 0.3), (x, y1, D - 0.3), (x, y1, -D + 0.3)], (-s, 0, 0), mat), 0.8)
    # Underside of the roof, with arched ribs
    pts = arch(BAY - 0.02, EAVES + 0.08, 1.38, 16)
    n = len(pts)
    zs = [-D + 0.32, -3, 0, 3, D - 0.32]
    verts = [(x, y, z) for z in zs for x, y in pts]
    faces = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(zs) - 1) for j in range(n - 1)]
    mats = ['Skylight' if j in (4, 11) else 'Ceiling' for _ in range(len(zs) - 1) for j in range(n - 1)]
    under = v.add(verts, faces, mats, angle=50)
    if under.data.polygons[n // 2].normal.z > 0:
        under.data.flip_normals()
    for z in (-3, 0, 3):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            v.tube([(x0, y0 - 0.09, z), (x1, y1 - 0.09, z)], 0.07, 'Beam', segs=5)
        block(v, -BAY, BAY, EAVES - 0.06, EAVES + 0.08, z - 0.07, z + 0.07, 'Beam')
        for x in (-2.5, 0, 2.5):
            top = min(pts, key=lambda p: abs(p[0] - x))[1]
            block(v, x - 0.04, x + 0.04, EAVES, top - 0.08, z - 0.04, z + 0.04, 'Beam')
    # Inner face of the gables above the opening
    for s in (1, -1):
        half = arch(BAY - 0.05, EAVES + 0.05, 1.38, 14)
        z = s * (D - 0.345)
        sheet(v, [(-BAY, LINTEL, z), (BAY, LINTEL, z)] + [(x, y, z) for x, y in half], (0, 0, -s), 'WallIn')
    workshop(v)
    return v.bake(own_materials=(), ao_strength=0.75, samples=48)


def sheet(v, pts, towards, mat):
    a, b, c = pts[0], pts[1], pts[2]
    e, f = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    n = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0])
    if sum(p * q for p, q in zip(n, towards)) < 0:
        pts = pts[::-1]
    return v.add(pts, [list(range(len(pts)))], mat)


def workshop(v):
    left, right = -BAY, BAY
    # Left: workbench with a vice, tool board and a red tool trolley
    block(v, left, left + 0.6, 0.82, 0.92, -4.2, -0.4, 'Bench', bevel=0.015)
    for z in (-4.1, -2.95, -1.7, -0.5):
        block(v, left + 0.04, left + 0.52, -0.6, 0.82, z - 0.05, z + 0.05, 'Beam')
    block(v, left + 0.04, left + 0.5, 0.2, 0.26, -4.1, -0.5, 'Beam')
    for z, mat in ((-3.6, 'ToolBlue'), (-2.4, 'Yellow'), (-1.1, 'DrumGreen')):
        block(v, left + 0.08, left + 0.46, 0.26, 0.56, z - 0.24, z + 0.24, mat, bevel=0.02)
    block(v, left + 0.28, left + 0.5, 0.92, 1.12, -1.0, -0.72, 'ToolBlue', bevel=0.02)
    block(v, left + 0.2, left + 0.58, 1.02, 1.1, -0.9, -0.82, 'Metal')
    block(v, left, left + 0.05, 1.55, 3.0, -4.2, -0.4, 'Peg')
    board = Side(v, 'right', left + 0.05)
    for i, (u, y, size) in enumerate(((3.8, 2.3, 0.9), (3.3, 2.3, 0.75), (2.85, 2.3, 0.62), (2.45, 2.3, 0.5))):
        spanner(board, u, y, size, 'Metal', 0, 0.03, turn=math.radians(90))
    for u in (2.05, 1.8, 1.55):  # screwdrivers
        board.block(u - 0.05, u + 0.05, 2.3, 2.62, 0, 0.07, 'ToolRed' if u > 1.7 else 'Yellow')
        board.block(u - 0.015, u + 0.015, 1.9, 2.3, 0, 0.03, 'Metal')
    board.block(0.7, 1.2, 2.5, 2.66, 0, 0.09, 'Black')  # hammer
    board.block(0.9, 0.98, 1.8, 2.5, 0, 0.05, 'Bench')
    trolley = 1.0
    block(v, left + 0.06, left + 0.62, 0.14, 1.12, trolley, trolley + 0.95, 'ToolRed', bevel=0.025)
    for i in range(5):
        block(v, left + 0.6, left + 0.635, 0.24 + i * 0.17, 0.37 + i * 0.17, trolley + 0.06, trolley + 0.89, 'DoorRed')
        block(v, left + 0.63, left + 0.66, 0.325 + i * 0.17, 0.35 + i * 0.17, trolley + 0.2, trolley + 0.75, 'Metal')
    drum(v, left + 0.36, 2.7, 'DrumBlue')
    drum(v, left + 0.36, 3.36, 'DrumGreen')
    drum(v, left + 0.36, 4.02, 'DrumBlue')
    # Right: racks with tyres, a compressor
    for z in (-4.4, -1.6, 1.2):
        block(v, right - 0.62, right - 0.56, -0.6, 3.0, z - 0.03, z + 0.03, 'ToolBlue')
        block(v, right - 0.06, right, -0.6, 3.0, z - 0.03, z + 0.03, 'ToolBlue')
    for y in (0.35, 1.3, 2.25):
        for x in (right - 0.52, right - 0.16):
            block(v, x - 0.03, x + 0.03, y - 0.05, y, -4.4, 1.2, 'Beam')
        for i in range(17):
            if (i * 7 + int(y * 10)) % 11 in (3, 8):
                continue
            tyre(v, (right - 0.34, y + 0.33, -4.12 + i * 0.315), axis='z', r=0.345, width=0.24, segs=14)
    v.lathe([(0, -0.55), (0.2, -0.52), (0.26, -0.42), (0.26, 0.42), (0.2, 0.52), (0, 0.55)], 'ToolRed', centre=(right - 0.34, 0.5, 2.6),
            axis='z', segs=16)
    block(v, right - 0.5, right - 0.18, 0.74, 1.05, 2.3, 2.75, 'Black', bevel=0.03)
    block(v, right - 0.5, right - 0.18, -0.4, 0.28, 2.2, 2.3, 'Black')
    block(v, right - 0.5, right - 0.18, -0.4, 0.28, 2.9, 3.0, 'Black')
    # Fire extinguisher and posters
    v.cylinder((right - 0.12, 1.1, 3.6), 0.09, 0.5, 'ToolRed', axis='y', segs=12)
    v.cylinder((right - 0.12, 1.4, 3.6), 0.04, 0.12, 'Black', axis='y', segs=8)
    wall = Side(v, 'left', -right)
    wall.block(3.0, 4.0, 1.75, 3.05, 0, 0.03, 'ToolBlue')
    wall.block(3.08, 3.92, 1.83, 2.97, 0, 0.04, 'Yellow')
    spanner(wall, 3.5, 2.5, 0.72, 'Black', 0, 0.05)
    wall.block(3.2, 3.8, 1.92, 2.0, 0, 0.05, 'Black')
    # Oil and tool cans on the bench
    for i, mat in enumerate(('ToolRed', 'Yellow', 'DrumGreen', 'Metal', 'ToolBlue')):
        v.cylinder((left + 0.2, 1.05, -3.9 + i * 0.27), 0.09, 0.26, mat, axis='y', segs=10)


def glow():
    v = Vehicle('GarageGlow')
    for facing in ('front', 'back'):
        side = Side(v, facing, D)
        for u in (-3, -1, 1, 3):
            v.lathe([(0, -0.05), (0.08, -0.03), (0.09, 0.02), (0, 0.03)], 'Glow', centre=side.p(u, EAVES + 1.31, 0.64), axis='y', segs=10)
    front = Side(v, 'front', D)
    mid = (BAY + 0.33 + W) / 2
    front.text(-mid, 3.38, 0.3, 'BIURO', 'Glow', w=0.085, depth=0.03, bold=0.015)
    front.text(mid, 3.38, 0.3, 'OPONY', 'Glow', w=0.085, depth=0.03, bold=0.015)
    # Tube lamps under the roof beams
    for z in (-3, 0, 3):
        for x in (-2.4, 2.4):
            block(v, x - 1.1, x + 1.1, EAVES - 0.2, EAVES - 0.08, z - 0.09, z + 0.09, 'Glow', bevel=0.02)
    return v.bake(own_materials=(), ao_strength=0.0, samples=1)


def name_sign(part, words, spacing):
    v = Vehicle(part)
    for facing in ('front', 'back'):
        Side(v, facing, D).text(0, EAVES + 0.11, 0.74, words, 'GlowYellow', w=0.23, depth=0.07, bold=0.022, spacing=spacing)
    return v.bake(own_materials=(), ao_strength=0.0, samples=1)


FRONT_EDGE, BACK_EDGE = 10.5, -8.5


def floor():
    v = Vehicle('GarageFloor')
    verts, faces, mats = [], [], []
    xs = [-7.9, -BAY, -3.4, -1.7, 0, 1.7, 3.4, BAY, 7.9]
    zs = [BACK_EDGE, -7.25, -6, -4.5, -3, -1.5, 0, 1.5, 3, 4.5, 6, 7.5, 9, FRONT_EDGE]
    for i, (x0, x1) in enumerate(zip(xs, xs[1:])):
        for j, (z0, z1) in enumerate(zip(zs, zs[1:])):
            inner = abs(x0 + x1) / 2 < BAY and abs(z0 + z1) / 2 < D
            base = len(verts)
            verts += [(x0, 0, z1), (x1, 0, z1), (x1, 0, z0), (x0, 0, z0)]
            faces.append([base, base + 1, base + 2, base + 3])
            mats.append(('Epoxy1', 'Epoxy2')[(i + j) % 2] if inner else ('Concrete1', 'Concrete2', 'Concrete3')[(i * 5 + j * 3) % 7 % 3])
    v.add(verts, faces, mats)
    return v.bake(own_materials=(), ground=False, ao_strength=0.0, samples=1)


def lines():
    """Paint on the floor, in pieces short enough to follow a slope."""
    v = Vehicle('GarageLines')

    def strip(pts, mat):
        n = len(pts)
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        pts = pts if area < 0 else pts[::-1]
        v.add([(x, 0, z) for x, z in pts], [list(range(n))], mat)

    # Striped edges along both walls and at both thresholds
    for s in (1, -1):
        x0, x1 = s * 4.0, s * 4.32
        step = 0.4
        z, i = -D + 0.4, 0
        while z < D - 0.5:
            strip([(x0, z), (x1, z + 0.32), (x1, z + 0.32 + step), (x0, z + step)], 'Yellow' if i % 2 == 0 else 'Black')
            z, i = z + step, i + 1
        x, i = -BAY + 0.4, 0
        while x < BAY - 0.8:
            strip([(x, s * (D - 0.02)), (x + step, s * (D - 0.02)), (x + step + 0.32, s * (D + 0.3)), (x + 0.32, s * (D + 0.3))],
                  'Yellow' if i % 2 == 0 else 'Black')
            x, i = x + step, i + 1
    # Arrows that lead in from the street
    for z in (7.3, 8.5, 9.7):
        for s in (1, -1):
            strip([(0, z - 0.55), (s * 1.15, z + 0.2), (s * 1.15, z + 0.62), (0, z - 0.13)], 'LineWhite')
    for s in (1, -1):
        for z in (6.6, 7.6, 8.6, 9.6):
            strip([(s * 3.0, z), (s * 3.14, z), (s * 3.14, z + 0.7), (s * 3.0, z + 0.7)], 'LineWhite')
    return v.bake(own_materials=(), ground=False, ao_strength=0.0, samples=1)


# -- floating signs ------------------------------------------------------------------------------

HEAD = 2.05  # height of the middle of a sign's head over its tip


def disc(r, n=40, cx=0.0, cy=0.0, turn=0.0):
    return [(cx + r * math.cos(turn + 2 * math.pi * i / n), cy + r * math.sin(turn + 2 * math.pi * i / n)) for i in range(n)]


def pin_outline(r, hexagon=False):
    """A drop shape: round or six-sided, running down to a point."""
    if hexagon:
        k = r / math.cos(math.pi / 6)
        return [(0, 0), (r, HEAD - k / 2), (r, HEAD + k / 2), (0, HEAD + k), (-r, HEAD + k / 2), (-r, HEAD - k / 2)]
    a = math.asin(r / HEAD)
    start, end = -a, math.pi + a
    return [(0, 0)] + [(r * math.cos(t), HEAD + r * math.sin(t)) for t in (start + (end - start) * i / 32 for i in range(33))]


def solid(v, pts, half, mat, bevel=0.1):
    """Outline in the X-Y plane with rounded rims, `half` thick to each side."""
    side = Side(v, 'front', 0)
    obj = side.outline(pts, -half, half, mat, angle=50)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    rim = [e for e in bm.edges if len({round(p.co.y, 4) for p in e.verts}) == 1]
    bmesh.ops.bevel(bm, geom=rim, offset=bevel, segments=2, affect='EDGES', profile=0.6, material=-1)
    bm.to_mesh(obj.data)
    bm.free()


def both(v, draw):
    """Draws an icon on the two faces of a sign."""
    for facing in ('front', 'back'):
        draw(Side(v, facing, 0))


def limb(side, a, b, r0, r1, w0, w1, mat):
    """Flat bar with round ends."""
    t = math.atan2(b[1] - a[1], b[0] - a[0])
    pts = [(b[0] + r1 * math.cos(t - math.pi / 2 + math.pi * i / 8), b[1] + r1 * math.sin(t - math.pi / 2 + math.pi * i / 8)) for i in range(9)]
    pts += [(a[0] + r0 * math.cos(t + math.pi / 2 + math.pi * i / 8), a[1] + r0 * math.sin(t + math.pi / 2 + math.pi * i / 8)) for i in range(9)]
    side.outline(pts, w0, w1, mat)


def pin(name, hexagon, icon, r=1.15, dots=None):
    v = Vehicle(name)
    solid(v, pin_outline(r + 0.13, hexagon), 0.2, 'Ink', 0.05)
    solid(v, pin_outline(r, hexagon), 0.29, 'Tint', 0.08)
    both(v, lambda s: s.outline(disc(r * 0.8, 40, 0, HEAD), 0.2, 0.31, 'Face'))
    both(v, icon)
    if dots:
        for i in range(3):
            a = math.radians(90 + (1 - i) * 27)
            c = (1.72 * math.cos(a), HEAD + 1.72 * math.sin(a))
            solid(v, disc(0.29, 20, *c), 0.2, 'Ink', 0.05)
            solid(v, disc(0.21, 20, *c), 0.27, 'Tint' if i < dots else 'DotOff', 0.05)
    return v.bake(own_materials=('Tint',), ground=False, ao_strength=0.35, samples=24)


def hailing(side):
    """Somebody with an arm up for a taxi."""
    w0, w1, y = 0.28, 0.36, HEAD
    side.outline(disc(0.165, 20, -0.06, y + 0.42), w0, w1, 'Ink')
    limb(side, (-0.06, y + 0.06), (-0.06, y - 0.16), 0.2, 0.16, w0, w1, 'Ink')
    limb(side, (0.06, y + 0.12), (0.34, y + 0.3), 0.085, 0.075, w0, w1, 'Ink')
    limb(side, (0.34, y + 0.3), (0.44, y + 0.62), 0.075, 0.07, w0, w1, 'Ink')
    limb(side, (-0.2, y + 0.1), (-0.36, y - 0.2), 0.08, 0.07, w0, w1, 'Ink')
    limb(side, (-0.14, y - 0.2), (-0.18, y - 0.66), 0.095, 0.08, w0, w1, 'Ink')
    limb(side, (0.03, y - 0.2), (0.09, y - 0.66), 0.095, 0.08, w0, w1, 'Ink')


def finish_flag(side):
    """Chequered face, like a finish flag."""
    r, n = 0.92, 6
    s = 2 * r / n
    for i in range(n):
        for j in range(n):
            if (i + j) % 2:
                continue
            x0, y0 = -r + i * s, HEAD - r + j * s
            pts = [(x0, y0), (x0 + s, y0), (x0 + s, y0 + s), (x0, y0 + s)]
            # Trim to the round face
            for k in range(28):
                a = 2 * math.pi * k / 28
                nx, ny = math.cos(a), math.sin(a)
                out = []
                for p, q in zip(pts, pts[1:] + pts[:1]):
                    dp, dq = p[0] * nx + (p[1] - HEAD) * ny - r, q[0] * nx + (q[1] - HEAD) * ny - r
                    if dp <= 0:
                        out.append(p)
                    if dp * dq < 0:
                        t = dp / (dp - dq)
                        out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
                pts = out
                if not pts:
                    break
            pts = [p for i2, p in enumerate(pts) if math.dist(p, pts[i2 - 1]) > 1e-3]
            if len(pts) > 2:
                side.outline(pts, 0.28, 0.33, 'Ink')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    outside(), inside(), glow(), floor(), lines()
    name_sign('NameGarage', 'GARAGE', 1.3)
    name_sign('NameTaniArmani', 'TANI ARMANI', 1.06).hide_set(True)
    signs = [pin(f'Pickup{n}', False, hailing, dots=n) for n in (1, 2, 3)]
    signs.append(pin('Dropoff', False, finish_flag))
    signs.append(pin('Repair', True, lambda s: spanner(s, 0, HEAD, 1.5, 'Ink', 0.28, 0.36)))
    for i, sign in enumerate(signs):  # beside the garage in the .blend; the game ignores positions
        sign.location = (12 + i * 3.4, 0, 0)
    for mesh in list(bpy.data.meshes):
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    for obj in bpy.context.scene.objects:
        obj.data.calc_loop_triangles()
        print(f'{obj.name:14}{len(obj.data.loop_triangles):7} triangles')
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    export_glb()


if __name__ == '__main__':
    main()
