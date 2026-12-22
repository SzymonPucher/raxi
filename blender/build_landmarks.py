"""Models the Mikołów landmark buildings and exports them to src/assets/models/landmarks.glb.

    blender -b -P blender/build_landmarks.py            (Blender 5.x)
    /path/to/venv/bin/python blender/build_landmarks.py  (with `pip install bpy`)

Reads blender/landmarks.json (real footprints and the terrain around them, written by
blender/export_landmark_specs.ts) and also saves blender/landmarks.blend. Facades, colours and
roofs follow photos of the real buildings; where no photo was found the comment says so. Each
landmark is one vertex-coloured mesh named after its id, with its origin at the landmark's (x, z)
on the ground.
"""

import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from buildkit import DARK, GLASS, GLASS_LIGHT, LAYER, SINK, WHITE, Frame, Model, dist, inside, lerp, offset, ring, shade  # noqa: E402

SPECS = os.path.join(HERE, 'landmarks.json')
GLB = os.path.join(HERE, '..', 'src', 'assets', 'models', 'landmarks.glb')

TILE_RED = 0xB2482E
TILE_DARK = 0x5B4742
ROOF_FELT = 0x6A6E72
METAL = 0xC3C8CB
STONE = 0xB7AFA0
BRICK = 0x98503B


def body(m, poly, base, top, color, plinth=STONE, plinth_h=0.6, lower=None):
    """Walls from below the ground up to `top`, with a plinth and optionally a second ground-floor
    colour as (height, colour). Returns the four-or-more wall planes."""
    low = min(m.ground_range(poly)[0], base) - SINK
    m.extrude(poly, low, base + plinth_h, plinth)
    y = base + plinth_h
    if lower:
        m.extrude(poly, y, base + lower[0], lower[1])
        y = base + lower[0]
    m.extrude(poly, y, top, color)
    m.solid(poly, top)
    return m.walls(poly, base)


def longest(walls):
    return max(walls, key=lambda w: w.length)


def facing(walls, x, z):
    """The wall that looks most directly towards a point and is long enough to matter."""
    def score(w):
        mx, _, mz = w.pt(w.length / 2, 0)
        d = math.hypot(x - mx, z - mz)
        return ((x - mx) * w.n[0] + (z - mz) * w.n[2]) / d * min(w.length, 25)
    return max(walls, key=score)


def rooftop_units(m, frame, spots, y, color=METAL):
    for a, b, w, d, h in spots:
        m.box(frame, a - w / 2, a + w / 2, b - d / 2, b + d / 2, y, y + h, color, shade(color, 0.85))


def chimney(m, frame, a, b, y0, y1, color=BRICK, w=0.55, d=0.8):
    if not any(inside(*frame.p(a, b), poly) for poly in m.parts):
        raise ValueError(f'{m.id}: chimney at {a}, {b} stands beside the building')
    m.box(frame, a - w / 2, a + w / 2, b - d / 2, b + d / 2, y0, y1, color, DARK)
    m.box(frame, a - w / 2 - 0.1, a + w / 2 + 0.1, b - d / 2 - 0.1, b + d / 2 + 0.1, y1 - 0.35, y1 - 0.15, shade(color, 0.8))


def clock(wall, u, v, r, face=0xF3EEDD, rim=DARK, hands=DARK):
    wall.disc(u, v, r + 0.18, 2 * LAYER, rim, 20)
    wall.disc(u, v, r, 3 * LAYER, face, 20)
    for i in range(12):
        a = math.pi * i / 6
        wall.rect(u + math.sin(a) * r * 0.82, v + math.cos(a) * r * 0.82 - r * 0.05, r * 0.1, r * 0.1, 4 * LAYER, hands)
    wall.rect(u, v, r * 0.09, r * 0.72, 4 * LAYER, hands)
    wall.shape(u, v, [(0, -r * 0.05), (r * 0.45, r * 0.2), (r * 0.42, r * 0.28), (0, r * 0.05)], 4 * LAYER, hands)


# ---------------------------------------------------------------- old town


def ratusz_rynek(m):
    """Town hall: salmon plaster over a cream ground floor, crenellated clock tower on the corner."""
    cream, salmon, trim = 0xF6EEDC, 0xE08E76, 0xF8ECD8
    base = m.ground(23, 131) + 0.1
    corner = (22.1, 133.0)
    n_dir, s_dir = Frame(corner, (-16.4, 120.6)), Frame(corner, (17.8, 156))
    tower = ring([n_dir.p(9.4, 0), n_dir.p(4.2, 0), s_dir.p(4.2, 0), s_dir.p(9.4, 0), lerp(n_dir.p(9.4, 0), (s_dir.p(9.4, 0)[0] - corner[0] + n_dir.p(9.4, 0)[0], s_dir.p(9.4, 0)[1] - corner[1] + n_dir.p(9.4, 0)[1]), 0.95)])
    tower = offset(tower, 0.12)
    top = base + 16.2
    m.solid(tower, top)
    # The body's corner is cut back to the tower's middle face
    main = []
    for p in m.parts[0]:
        if dist(p, corner) > 3:
            main.append(p)
        elif s_dir.p(4.2, 0) not in main:
            main += [n_dir.p(4.2, 0), s_dir.p(4.2, 0)]
    walls = body(m, main, base, base + 9.2, salmon, 0xC9705A, 0.7, (4.7, cream))
    m.band(main, base + 4.6, base + 4.95, 0.16, trim)
    m.band(main, base + 8.55, base + 8.8, 0.18, trim)
    m.band(main, base + 9.2, base + 9.6, 0.42, trim)
    for w in walls:
        if w.length < 4:
            continue
        north = w.n[2] < -0.8 and w.length > 20
        east = w.n[0] > 0.8 and w.length > 12
        spacing = 2.75 if north or east else 3.4
        entry = w.length * 0.4 if north else None
        skip = [(entry - 1.2, entry + 1.2)] if entry else []
        for f in (-1, 0):
            w.row(1.35 + f * 4, 1.15, 2.3, spacing, kind='round', trim=salmon, thick=0.2, sill=trim, skip=skip)
        w.row(5.8, 1.05, 2.0, spacing, trim=trim, thick=0.22, sill=trim)
        if north or east:
            for u in w.spots(spacing):
                if not m.hidden(*w.pt(u, 5.8, 0.45)):
                    w.block(u, 5.62, 1.2, 0.22, 0.38, 0x9C3B34)
                    w.block(u, 8.1, 1.5, 0.14, 0.2, trim)
        if entry:
            w.door(entry, 1.9, 3.3, 'round', 0x5F3A28, salmon, 0.3)
    m.face([(x, base + 9.6, z) for x, z in main], ROOF_FELT, (0, 1, 0))
    # Red tile roofs: the north wing sits behind a parapet, the east wing shows its eaves
    m.pitched([(-16.4, 120.9), n_dir.p(8.8, -0.3), (17.2, 145), (-19.0, 137.4)], base + 9.6, 3.6, TILE_RED, 0.1, (1, 0), TILE_RED, trim)
    slopes = m.pitched([s_dir.p(8.8, 0), (17.8, 156), (4.4, 153.6), (7.2, 139.6)], base + 9.6, 4.3, TILE_RED, 0.45, (0, 1), TILE_RED, trim)
    for s in slopes:
        for u in (s.length * 0.4, s.length * 0.6, s.length * 0.78):
            s.window(u, 2.4, 0.8, 1.2, frame=0x55504A, glass=GLASS_LIGHT, grid=(1, 1), check=False)
    for t in (0.25, 0.5, 0.75):
        chimney(m, n_dir, 38 * t + 2, -8.2, base + 11, base + 14.2)
    # Clock tower
    low = base - 3
    m.extrude(tower, low, base + 0.7, 0xC9705A)
    m.extrude(tower, base + 0.7, base + 4.9, cream)
    m.extrude(tower, base + 4.9, top, salmon, ROOF_FELT)
    m.band(tower, base + 4.7, base + 5.05, 0.2, trim)
    m.band(tower, base + 10.3, base + 10.6, 0.16, trim)
    m.band(tower, base + 14.6, base + 14.85, 0.16, trim)
    m.band(tower, base + 15.8, base + 16.2, 0.4, trim)
    for i, w in enumerate(m.walls(tower, base)):
        mid = w.length / 2
        front = w.n[0] > -0.4 and w.n[2] < 0.5
        wide = w.length > 5.4
        for k in range(int(w.length // 1.5)):  # battlements
            w.block((k + 0.5) * w.length / int(w.length // 1.5), 16.2, 0.8, 0.95, 0.3, salmon, -0.25)
            w.block((k + 0.5) * w.length / int(w.length // 1.5), 17.1, 0.95, 0.16, 0.38, trim, -0.32)
        for k in range(int(w.length // 0.7)):  # arcade under the cornice
            w.shape((k + 0.5) * w.length / int(w.length // 0.7), 15.0, [(-0.2, 0), (0.2, 0), (0.2, 0.35), (0, 0.55), (-0.2, 0.35)], LAYER, trim)
        if front:
            clock(w, mid, 12.6, 1.05 if wide else 0.85)
            for u in (0.55, w.length - 0.55):
                w.rect(u, 5.1, 0.28, 9.5, LAYER, trim)
            w.window(mid, 6.1, 1.7 if wide else 1.3, 3.2, 'round', trim, 0.28, sill=trim, check=False)
            w.window(mid, 1.3, 1.5, 2.5, 'round', salmon, 0.22, sill=trim, check=False)
            if wide:  # balcony with flower boxes over the corner
                w.block(mid, 5.05, 3.9, 0.25, 1.25, trim)
                for u in (-1.5, 1.5):
                    w.block(mid + u, 4.35, 0.3, 0.7, 0.8, trim)
                w.block(mid, 6.15, 3.9, 0.12, 1.25, DARK, 1.15)
                for k in range(14):
                    w.block(mid - 1.85 + k * 0.285, 5.3, 0.06, 0.9, 1.22, DARK, 1.17)
                w.block(mid, 6.2, 3.7, 0.28, 1.4, 0xA8343A, 1.1)
                w.rect(mid - 0.35, 1.6, 0.7, 3.3, 0.55, 0x2F6FB0)
                w.rect(mid + 0.35, 1.6, 0.7, 3.3, 0.55, 0xC23A34)
        else:
            w.window(mid, 11.4, 1.2, 2.2, 'round', trim, 0.22, check=False)
    axis = Frame(corner, s_dir.p(9, 0))
    for p in tower:  # corner turrets
        f = Frame(p, (p[0] + axis.d[0], p[1] + axis.d[1]))
        t = f.ngon(0, 0, 0.52, 8)
        m.extrude(t, base + 4.9, top + 1.7, salmon)
        m.band(t, top + 1.45, top + 1.85, 0.16, trim)
        m.band(t, top - 0.6, top - 0.3, 0.12, trim)
        m.face([(x, top + 1.85, z) for x, z in t], trim, (0, 1, 0))
    # Courtyard wings
    for poly, quad in ((m.parts[1], [(3.2, 160), (-19.1, 155.9), (-17.9, 149.4), (4.4, 153.6)]), (m.parts[2], [(4.4, 153.6), (-22.9, 148.5), (-21.9, 143.1), (5.4, 148.2)])):
        b = m.ground_range(poly)[1]
        for w in body(m, poly, b, b + 7, 0xE6DCC6, 0x9C9484):
            for f in (-1, 0, 1):
                w.row(1.0 + 3.3 * f, 1.0, 1.6, 3.0, trim=trim, sill=trim)
        m.pitched(quad, b + 7, 2.9, TILE_RED, 0.35, (0, 0), 0xE6DCC6)


def bazylika_wojciecha(m):
    """St Adalbert's basilica: white plaster, twin west towers with green copper spires."""
    white, trim, stone, copper = 0xFBF9F2, 0xE6DBC2, 0xCDB386, 0x7DBBA6
    f = Frame((334.5, 137.8), (334.5 + 46.2, 137.8 + 27.9))
    front = m.ground(*f.p(-2, 0)) + 0.75
    nave = m.parts[0]
    towers = [f.rect(0, 8.3, 5.0, 13.6), f.rect(0, 8.3, -13.6, -5.0)]
    eave, top = front + 16.6, front + 31.0
    low = min(m.ground_range(nave)[0], front) - SINK
    m.solid(nave, eave)
    for porch in m.parts[3:]:
        m.solid(porch, front + 4.6)
    hall = f.rect(0.35, 53.6, -13.4, 13.4)
    m.extrude(hall, low, front + 1.3, stone)
    m.extrude(hall, front + 1.3, eave, white)
    m.band(hall, eave - 0.9, eave - 0.6, 0.12, trim)
    m.band(hall, eave - 0.35, eave + 0.1, 0.4, trim)
    m.band(hall, front + 5.1, front + 5.35, 0.1, trim)
    m.pitched(f.rect(8.2, 53.6, -13.4, 13.4), eave + 0.1, 6.6, 0x7E9C93, 0.35, (0, 0), white, trim)
    # Side aisles: tall round-headed windows over small pairs
    for w in m.walls(hall, front):
        if w.length < 40:
            continue
        west_first = w.r[0] * f.d[0] + w.r[2] * f.d[1] > 0
        for i in range(7):
            u = 11.5 + 6.25 * i
            along = u if west_first else w.length - u
            w.arch(along, 7.0, 2.1, 7.2, 'round', 0.42, 0.18, trim)
            w.window(along, 7.0, 2.1, 7.2, 'round', None, frame=0x8F948F, glass=0x2E3F47, grid=(2, 5), sill=trim, check=False)
            for s in (-0.75, 0.75):
                w.window(along + s, 2.6, 0.9, 1.8, 'round', trim, 0.2, glass=0x2E3F47, grid=(1, 2), sill=trim)
        for i in range(8):
            u = 8.4 + 6.25 * i
            w.block(u if west_first else w.length - u, 1.3, 0.75, 14.3, 0.22, white)
    # Apse with a low copper half-cone
    apse = [f.p(53.4 + 5.6 * math.sin(math.pi * i / 10), -6.6 * math.cos(math.pi * i / 10)) for i in range(11)]
    apse = ring(apse)
    m.extrude(apse, low, front + 1.3, stone)
    m.extrude(apse, front + 1.3, front + 12.4, white)
    m.band(apse, front + 12.0, front + 12.45, 0.3, trim)
    tip = f.p(53.5, 0)
    for a, b in zip(apse, apse[1:]):
        m.face([(a[0], front + 12.4, a[1]), (b[0], front + 12.4, b[1]), (tip[0], front + 15.6, tip[1])], copper, (0, 1, 0))
    for w in m.walls(apse, front)[1::2]:
        if w.length < 4:
            w.window(w.length / 2, 5.5, 1.1, 4.6, 'round', trim, 0.25, glass=0x2E3F47, grid=(1, 4), check=False)
    # West front between the towers
    west = m.wall(f.p(0.35, -5), f.p(0.35, 5), front)
    if west.n[0] * f.d[0] + west.n[2] * f.d[1] > 0:
        west = m.wall(f.p(0.35, 5), f.p(0.35, -5), front)
    c = west.length / 2
    gable = [(-5, 16.5), (5, 16.5), (5, 20.6), (0, 24.0), (-5, 20.6)]
    west.shape(c, 0, gable, 0, white)
    m.pitched(f.rect(0.35, 9, -5, 5), front + 20.5, 3.4, 0x7E9C93, 0.2, (0, 0), white, trim)
    m.extrude(f.rect(0.4, 9, -5, 5), eave, front + 20.5, white)
    for side in (-1, 1):  # raking cornice
        west.shape(c, 0, [(side * 5, 20.5), (side * 5, 21.0), (0, 24.45), (0, 23.95)][::side], 0.3, trim)
    west.block(c, 16.6, 10, 0.5, 0.45, trim)
    west.block(c, 15.6, 10, 0.25, 0.2, trim)
    for s in (-1.7, 0, 1.7):
        west.window(c + s, 17.6, 1.15, 2.3, 'round', trim, 0.24, frame=0xE4DDCB, glass=0xCFC7B4, grid=(1, 1), sill=trim, check=False)
    west.disc(c, 21.7, 1.05, LAYER, trim, 24)
    west.disc(c, 21.7, 0.72, 2 * LAYER, 0x3E3530, 24)
    m.cross(f, 0.6, 0, front + 24.3, 2.0)
    # Portal: figures in an arched niche above brown double doors
    west.arch(c, 0, 5.9, 14.4, 'round', 0.8, 0.45, trim, 16)
    west.shape(c, 0, [(-2.95, 0), (2.95, 0), (2.95, 7.6), (-2.95, 7.6)], LAYER, white)
    west.arch(c, 7.9, 4.0, 5.2, 'round', 0.3, 0.25, trim, 14)
    west.shape(c, 7.9, [(-2, 0), (2, 0), (2, 3.2), (-2, 3.2)], LAYER, 0xB9A98A)
    for s in (-0.98, 0.98):
        west.window(c + s, 8.1, 1.5, 3.6, 'round', trim, 0.12, frame=0x8C7A5C, glass=0x8C7A5C, grid=(1, 1), check=False)
        west.block(c + s, 8.3, 0.62, 2.0, 0.42, 0xE9E3D3)
        west.block(c + s, 10.3, 0.36, 0.42, 0.36, 0xE9E3D3)
    west.disc(c, 12.0, 0.5, 2 * LAYER, 0x8C7A5C)
    west.block(c, 7.5, 5.9, 0.4, 0.5, trim)
    west.arch(c, 0, 2.7, 5.4, 'round', 0.6, 0.38, trim, 14)
    west.door(c, 2.7, 5.4, 'round', 0x5E3423, None, steps_color=0xB9B2A2)
    # Towers
    for poly in towers:
        m.extrude(poly, low, front + 1.6, stone)
        m.extrude(poly, front + 1.6, top, white, white)
        m.solid(poly, top)
        m.band(poly, front + 1.45, front + 1.65, 0.1, shade(stone, 0.9))
        m.band(poly, front + 5.1, front + 5.4, 0.16, trim)
        m.band(poly, front + 15.6, front + 15.85, 0.14, trim)
        m.band(poly, front + 16.6, front + 17.2, 0.5, trim)
        m.band(poly, front + 23.7, front + 24.0, 0.22, trim)
        m.band(poly, top - 1.3, top - 1.05, 0.2, trim)
        m.band(poly, top - 0.45, top + 0.1, 0.6, trim)
        for w in m.walls(poly, front):
            mid = w.length / 2
            inner = abs(w.n[0] * f.d[1] - w.n[2] * f.d[0]) > 0.9 and m.hidden(*w.pt(mid, 10, 1.0))
            east = w.n[0] * f.d[0] + w.n[2] * f.d[1] > 0.5
            if not inner and not east:
                for k in range(1, 7):  # rusticated base
                    w.rect(mid, 1.6 + k * 0.56, w.length, 0.06, LAYER, shade(white, 0.82))
                for v in (6.8, 11.2):
                    w.window(mid, v, 1.1, 2.3, 'round', trim, 0.36, glass=0x2E3338, grid=(1, 2), sill=trim, check=False)
            w.window(mid, 18.1, 0.95, 1.9, 'round', trim, 0.3, glass=0x2E3338, grid=(1, 2), sill=trim, check=False)
            clock(w, mid, 21.9, 1.05, 0x23272B, trim, 0xD9B65A)
            for v, h in ((24.5, 2.3), (27.3, 2.2)):
                for s in (-1.45, 0, 1.45):
                    w.window(mid + s, v, 0.95, h, 'round', trim, 0.24, frame=0x4A4E50, glass=0x24282C, grid=(1, 1), check=False)
                w.block(mid, v - 0.2, 4.9, 0.2, 0.25, trim)
        spire = offset(poly, -1.7)
        m.spire(spire, top + 0.1, top + 14.6, copper)
        ctr = f.p(4.15, 9.3 if poly is towers[0] else -9.3)
        m.cross(Frame(ctr, (ctr[0] + f.d[0], ctr[1] + f.d[1])), 0, 0, top + 14.0, 2.0)
    # Side porches and ridge turret
    for poly in m.parts[3:]:
        body(m, poly, front, front + 4.4, white, stone, 1.2)
        m.band(poly, front + 4.1, front + 4.5, 0.25, trim)
        m.pitched(poly, front + 4.5, 1.5, copper, 0.2, (0, 0), white, trim)
        w = max(m.walls(poly, front), key=lambda w: abs(w.n[0] * f.d[1] - w.n[2] * f.d[0]) + (0 if m.hidden(*w.pt(w.length / 2, 2, 1.2)) else 2))
        w.door(w.length / 2, 1.8, 3.3, 'round', 0x5E3423, trim, 0.3)
    turret = f.ngon(38, 0, 0.95, 8)
    m.extrude(turret, front + 21, front + 26.2, copper)
    m.band(turret, front + 26.0, front + 26.3, 0.25, copper)
    m.spire(offset(turret, 0.25), front + 26.3, front + 31.5, copper)
    for w in m.walls(turret, front):
        w.rect(w.length / 2, 24.2, 0.4, 1.5, LAYER, 0x33413D)
    m.cross(f, 38, 0, front + 31.2, 1.3)


def kosciol_ewangelicki(m):
    """St John's Lutheran church: cream plaster, octagonal tower with a gabled copper spire."""
    cream, trim, roof, copper = 0xEADCB6, 0xF6F1E2, 0x7F3E38, 0x7DB7A2
    f = Frame((-34.2, -235.35), (-34.2 - 0.231 * 28, -235.35 - 0.973 * 28))
    base = m.ground(*f.p(-5, 0)) + 0.8
    eave = base + 10.6
    nave = f.rect(0, 28.5, -7.5, 7.5)
    low = min(m.ground_range(nave)[0], base) - SINK
    tower = f.ngon(-0.4, 0, 2.95, 8)
    m.solid(tower, base + 24)
    m.extrude(nave, low, base + 1.0, 0x8E9296)
    m.extrude(nave, base + 1.0, eave, cream)
    m.solid(nave, eave)
    m.band(nave, eave - 0.35, eave, 0.25, trim)
    m.pitched(nave, eave, 7.8, roof, 0.3, (0, 0), cream, trim)
    chancel = ring([f.p(28.3, -4), f.p(31, -4), f.p(33.4, -1.8), f.p(33.4, 1.8), f.p(31, 4), f.p(28.3, 4)])
    m.extrude(chancel, low, base + 1.0, 0x8E9296)
    m.extrude(chancel, base + 1.0, base + 9, cream)
    m.band(chancel, base + 8.7, base + 9, 0.25, trim)
    tip = f.p(28.4, 0)
    for a, b in zip(chancel, chancel[1:] + chancel[:1]):
        if dist(a, b) < 7:
            m.face([(a[0], base + 9, a[1]), (b[0], base + 9, b[1]), (tip[0], base + 13, tip[1])], roof, (0, 1, 0))
    for w in m.walls(chancel, base):
        if 2 < w.length < 4:
            w.window(w.length / 2, 3.2, 1.0, 4.6, 'pointed', trim, 0.22, grid=(2, 3), check=False)
    for w in m.walls(nave, base):
        if w.length > 20:
            for i in range(5):
                w.window(3.4 + 5.45 * i, 2.8, 1.5, 6.4, 'pointed', trim, 0.28, grid=(2, 5), glass=0x3A4C55, sill=trim, check=False)
            for i in range(1, 5):  # buttresses
                u = 0.65 + 5.45 * i
                w.block(u, -2, 0.75, 9.4, 0.85, cream)
                w.block(u, 7.4, 0.95, 0.3, 1.0, roof)
        else:
            south = w.n[0] * f.d[0] + w.n[2] * f.d[1] < 0
            mid = w.length / 2
            for side in (-1, 1):  # blind arcade climbing the gable
                for i in range(7):
                    x = 6.9 - i * 0.85
                    y = 10.6 + (7.5 - x) * 7.8 / 7.8 - 1.7
                    w.shape(mid + side * x, y, [(-0.27, 0), (0.27, 0), (0.27, 0.7), (0, 1.05), (-0.27, 0.7)], LAYER, trim)
            if south:
                for side in (-1, 1):
                    w.window(mid + side * 5.2, 3.6, 1.1, 5.0, 'pointed', trim, 0.24, grid=(2, 4), check=False)
    pins = [(0, -7.5), (0, 7.5), (28.5, -7.5), (28.5, 7.5)]
    for a, b in pins:  # corner buttresses with brown pinnacles
        p = f.rect(a - 0.7, a + 0.7, b - 0.7, b + 0.7)
        m.extrude(p, low, base + 1.0, 0x8E9296)
        m.extrude(p, base + 1.0, eave + 1.9, cream)
        m.band(p, eave - 1.9, eave - 1.6, 0.14, roof)
        for w in m.walls(p, base):
            w.shape(w.length / 2, 9.4, [(-0.2, 0), (0.2, 0), (0.2, 2.1), (0, 2.45), (-0.2, 2.1)], LAYER, trim)
        m.band(p, eave + 1.75, eave + 1.95, 0.12, trim)
        m.spire(p, eave + 1.95, eave + 5.4, roof)
        m.box(f, a - 0.13, a + 0.13, b - 0.13, b + 0.13, eave + 5.0, eave + 5.5, roof)
    # Tower
    m.extrude(tower, low, base + 1.0, 0x8E9296)
    m.extrude(tower, base + 1.0, base + 21.5, cream)
    m.band(tower, base + 21.3, base + 21.8, 0.28, roof)
    belfry = f.ngon(-0.4, 0, 2.65, 8)
    m.extrude(belfry, base + 21.8, base + 28.2, cream)
    for i, w in enumerate(m.walls(tower, base)):
        mid = w.length / 2
        for v in (10.2, 14.6):
            if i % 2 == 0:
                w.window(mid, v, 0.55, 1.9, 'pointed', trim, 0.14, glass=0x4A4038, grid=(1, 1), frame=trim)
        if i % 2 == 0:
            w.disc(mid, 19.2, 0.85, LAYER, shade(cream, 0.8))
            w.disc(mid, 19.2, 0.68, 2 * LAYER, WHITE)
        else:
            w.window(mid, 18.4, 0.45, 1.6, 'pointed', trim, 0.12, glass=WHITE, grid=(1, 1), check=False)
    top = base + 28.2
    apex = f.p(-0.4, 0)
    for i, w in enumerate(m.walls(belfry, base)):
        mid = w.length / 2
        w.window(mid, 22.7, 1.0, 5.4, 'pointed', trim, 0.2, frame=0x6B6257 if i % 2 else trim, glass=0x4A4038 if i % 2 else WHITE, grid=(1, 8 if i % 2 else 1), check=False)
        w.shape(mid, 28.2, [(-mid, 0), (mid, 0), (0, 2.5)], 0, cream)
        for side in (-1, 1):
            w.shape(mid, 28.2, [(side * mid, 0), (side * (mid - 0.02), 0.35), (0, 2.85), (0, 2.5)][::side], 0.14, copper)
        l, r, g = w.pt(0, 28.2), w.pt(w.length, 28.2), w.pt(mid, 30.7)
        tip = (apex[0], base + 42.5, apex[1])
        m.face([l, g, tip], copper, (l[0] - apex[0], 0.5, l[2] - apex[1]))
        m.face([g, r, tip], copper, (r[0] - apex[0], 0.5, r[2] - apex[1]))
    ball = f.ngon(-0.4, 0, 0.32, 8)
    m.extrude(ball, base + 42, base + 42.6, 0x5D7F75, 0x5D7F75, 0x5D7F75)
    m.cross(f, -0.4, 0, base + 42.5, 2.3)
    # Porch
    porch = f.rect(-4.6, -1, -2.5, 2.5)
    m.extrude(porch, low, base + 0.9, 0x8E9296)
    m.extrude(porch, base + 0.9, base + 6.3, cream)
    m.pitched(porch, base + 6.3, 2.6, roof, 0.12, (0, 0), cream, trim)
    w = m.wall(f.p(-4.6, -2.5), f.p(-4.6, 2.5), base)
    if w.n[0] * f.d[0] + w.n[2] * f.d[1] > 0:
        w = m.wall(f.p(-4.6, 2.5), f.p(-4.6, -2.5), base)
    mid = w.length / 2
    w.shape(mid, 6.0, [(-1.9, 0), (1.9, 0), (0, 4.3)], 0.16, cream)
    for side in (-1, 1):
        w.shape(mid, 6.0, [(side * 2.2, 0), (side * 2.2, 0.5), (0, 5.0), (0, 4.3)][::side], 0.24, roof)
    w.disc(mid, 7.4, 0.62, 5 * LAYER, trim)
    w.disc(mid, 7.4, 0.42, 6 * LAYER, 0xB9A98A)
    w.arch(mid, 0, 2.2, 5.0, 'pointed', 0.5, 0.3, trim)
    w.door(mid, 2.2, 5.0, 'pointed', 0xA9672F, None)
    for b in (-2.5, 2.5):
        p = f.rect(-5.0, -4.2, b - 0.4, b + 0.4)
        m.extrude(p, low, base + 7.6, cream)
        m.band(p, base + 5.9, base + 6.2, 0.1, roof)
        m.band(p, base + 7.4, base + 7.6, 0.1, trim)
        m.spire(p, base + 7.6, base + 10.4, roof)


def mdk_mikolow(m):
    """Culture centre at Rynek 19 as it stood until the 2026 rebuilding: cream townhouse, tiled roof."""
    cream, brown = 0xECE6D6, 0x3F2B22
    house, rear = m.parts
    street = longest(m.walls(house, 0))
    base = m.ground(*street.pt(street.length / 2, 0, 1.0)[::2]) + 0.15
    walls = body(m, house, base, base + 7.7, cream, 0xC9A85F, 0.55)
    m.band(house, base + 7.35, base + 7.75, 0.3, 0xF5F0E4)
    slopes = m.pitched([(44.7, 76.4), (36.8, 92.8), (28.5, 88.9), (36.4, 72.5)], base + 7.7, 5.6, 0xA8492C, 0.35, (0, 0), cream)
    for s in slopes:
        for i in range(4):
            s.window(s.length * (i + 0.5) / 4, 2.3, 0.85, 1.2, frame=0x4B4038, glass=0xA9C4D4, grid=(1, 1), check=False)
    for w in walls:
        if w.length < 4:
            continue
        if w.length > 15:
            mid = w.length / 2
            for i in range(6):
                w.window(w.length * (i + 0.5) / 6, 4.75, 1.15, 1.8, trim=0xF7F3E8, thick=0.14, frame=brown, grid=(2, 2), sill=0xF7F3E8, check=False)
            w.door(mid, 2.4, 3.3, 'round', 0x4A2A1C, 0xF7F3E8, 0.18)
            for i, u in enumerate((-7.4, -5.7, -4.0, -2.3, 2.3, 4.0, 5.7, 7.4)):
                if i in (0, 2, 5, 7):  # notice boards between the windows
                    w.block(mid + u, 1.05, 1.35, 1.7, 0.14, 0x5B2A20)
                    w.rect(mid + u, 1.17, 1.12, 1.46, 0.14 + LAYER, (0xDDE6E4, 0xE9D9A6, 0xC9DBE8, 0xF0E8D8)[i % 4])
                else:
                    w.window(mid + u, 1.1, 1.1, 1.6, frame=brown, grid=(2, 2), check=False)
            w.sign(mid, 3.75, 0.5, 'MIEJSKI DOM KULTURY', 0xF1E9D2, 0x33241D, 0.12)
            for u in (-4.6, 4.6):
                w.block(mid + u, 3.8, 0.22, 0.4, 0.3, DARK)
        else:
            for f in (0, 1):
                w.row(1.1 + 3.65 * f, 1.05, 1.7, 3.0, frame=brown, trim=0xF7F3E8, thick=0.14)
    f = Frame((44.7, 76.4), (36.8, 92.8))
    chimney(m, f, 4, 5.4, base + 10, base + 14.2)
    chimney(m, f, 14, 5.4, base + 10, base + 14.2)
    b = m.ground_range(rear)[1]
    for w in body(m, rear, b, b + 6.8, 0xDFCFAE, 0x9C8F78):
        if w.length > 5:
            for fl in (-1, 0, 1):
                w.row(1.0 + 3.2 * fl, 1.3, 1.6, 2.9, trim=0xF1E8D2, sill=0xF1E8D2)
    m.pitched([(-9.2, 72), (27.2, 87.3), (23.8, 95), (-12.0, 79.6)], b + 6.8, 3.0, TILE_RED, 0.35, (0, 0), 0xDFCFAE)


def dworzec_pkp(m):
    """Railway station: low tan brick hall with a sloping red fascia and two cut-off brick towers."""
    tan, red, dark = 0xD0B98E, 0xA85445, 0x4C4640
    poly = m.parts[0]
    f = Frame((-314.3, -217.7), (-328.9, -198))  # along the forecourt side
    base = m.ground(*f.p(10, 3)) + 0.2
    top = base + 4.6
    walls = body(m, poly, base, top, tan, 0x7C7468, 0.5)
    outer = offset(poly, 0.55)
    inner = offset(poly, -0.75)
    n = len(poly)
    for i in range(n):  # sloping fascia of red tin tiles
        j = (i + 1) % n
        a, b, c, d = outer[i], outer[j], inner[j], inner[i]
        m.face([(a[0], top - 0.5, a[1]), (b[0], top - 0.5, b[1]), (c[0], top + 1.2, c[1]), (d[0], top + 1.2, d[1])], red)
        p, q = poly[i], poly[j]
        m.face([(q[0], top - 0.5, q[1]), (p[0], top - 0.5, p[1]), (a[0], top - 0.5, a[1]), (b[0], top - 0.5, b[1])], dark, (0, -1, 0))
    m.face([(x, top + 1.2, z) for x, z in inner], ROOF_FELT, (0, 1, 0))
    for w in walls:
        out = w.n[0] * 0.8 + w.n[2] * 0.6
        if w.length > 12 and out > 0.7:  # glazed booking hall towards the forecourt
            mid = w.length / 2
            bays = round((w.length - 1.5) / 1.45)
            step = (w.length - 1.5) / bays
            w.rect(mid, 0.35, w.length - 1.3, 3.5, LAYER, dark)
            for i in range(bays):
                u = 0.75 + step * (i + 0.5)
                w.rect(u, 0.5, step - 0.16, 2.0, 2 * LAYER, 0x7F9FAE)
                w.rect(u, 2.65, step - 0.16, 1.05, 2 * LAYER, 0x9DB8C2)
            w.block(mid - 2, 2.7, 4.2, 0.3, 1.7, dark)
            w.rect(mid - 2, 0.05, 2.6, 2.6, 3 * LAYER, 0x2E3336)
            for s in (-0.62, 0.62):
                w.rect(mid - 2 + s, 0.12, 1.1, 2.4, 4 * LAYER, 0xA9C4CC)
            w.steps(mid - 2, 4, 0, 0xA9A59B)
        elif w.length > 5:
            w.row(1.3, 1.2, 1.7, 2.6, frame=0xE8E2D4, trim=0x8B7449, thick=0.12)
    front = longest([w for w in walls if w.n[0] * 0.8 + w.n[2] * 0.6 > 0.7])
    front.block(front.length / 2, 4.55, 10.4, 1.25, 0.75, 0x5A4A40)
    front.text(front.length / 2, 4.82, 0.72, 'DWORZEC PKP', 0xF2EFE6, 0.75 + LAYER)
    # Two brick towers with sloping tops, one carrying the station name
    for a, b, w2, h, tilt in ((4.6, 9.2, 1.9, 9.0, -1.2), (12.4, 9.2, 2.9, 8.8, 1.2)):
        q = f.rect(a - w2, a + w2, b - 1.7, b + 1.7)
        fa = [((x - f.o[0]) * f.d[0] + (z - f.o[1]) * f.d[1] - a) / w2 for x, z in q]
        tops = [(x, base + h + k * tilt, z) for (x, z), k in zip(q, fa)]
        for i in range(4):
            j = (i + 1) % 4
            m.face([(q[i][0], top + 0.5, q[i][1]), (q[j][0], top + 0.5, q[j][1]), tops[j], tops[i]], 0xC4A878)
        m.face(tops, red, (0, 1, 0))
        for w in m.walls(q, base):
            if w.length > 5:
                w.rect(w.length / 2, 6.0, w.length * 0.7, 0.18, LAYER, 0x8A6C3C)
                w.sign(w.length / 2, 6.35, 0.52, 'MIKOŁÓW', WHITE, 0x2A62A8, 0.14)
    end = max(walls, key=lambda w: (w.length if w.n[2] > 0.3 and w.n[0] < 0.75 else 0))
    end.sign(end.length / 2, 3.2, 0.42, 'MIKOŁÓW', WHITE, 0x2A62A8, 0.12)
    chimney(m, f, 17, 8, top + 1, top + 4.6, 0xC4A878, 1.0, 1.0)


# ---------------------------------------------------------------- public buildings


def szpital_sw_jozefa(m):
    """St Joseph's hospital: brick convent wing, white three-storey hospital and a brick office."""
    white, pale = 0xEDE8DA, 0xE4D3B0
    ward, back, convent, office = m.parts
    # Convent on Okrzei street
    street = max(m.walls(convent, 0), key=lambda w: w.length if w.n[2] > 0.5 else 0)
    base = m.ground(*street.pt(street.length / 2, 0, 1.0)[::2]) + 0.3
    top = base + 12.6
    m.solid(ward, m.ground_range(ward)[1] + 12)
    walls = body(m, convent, base, top, 0x9B503B, 0xA79C88, 1.0)
    m.band(convent, base + 4.2, base + 4.45, 0.12, pale)
    m.band(convent, base + 8.2, base + 8.45, 0.12, pale)
    m.band(convent, top - 0.45, top, 0.35, pale)
    m.face([(x, top, z) for x, z in convent], ROOF_FELT, (0, 1, 0))
    m.pitched([(279.2, 28.4), (320.5, 37.3), (323.4, 23.2), (282.6, 13.6)], top, 5.0, 0x4A4543, 0.4, (1, 1), eave=pale)
    for w in walls:
        if w.length < 4:
            continue
        if w.length > 35:
            bays = (w.length * 0.2, w.length * 0.8)
            bay = w.moved(0.55)
            for u in bays:  # cream gabled bays topped by crosses
                w.block(u, -1, 5.6, 14.6, 0.55, pale)
                w.shape(u, 13.6, [(-3.1, 0), (3.1, 0), (0, 3.4)], 0.6, pale)
                w.shape(u, 13.6, [(-3.1, 0), (3.1, 0), (0, 3.4)][::-1], -1.2, pale)
                for side in (-1, 1):
                    l, r = (w.pt(u + side * 3.2, 13.6, 0.75), w.pt(u, 17.1, 0.75))
                    l2, r2 = (w.pt(u + side * 3.2, 13.6, -4.5), w.pt(u, 17.1, -4.5))
                    m.face([l, r, r2, l2], 0x4A4543, (0, 1, 0))
                for v, h in ((1.4, 2.1), (5.4, 2.2), (9.4, 2.4)):
                    for s in (-1.3, 1.3):
                        bay.window(u + s, v, 1.2, h, 'round', 0x9B503B, 0.16, grid=(2, 3), sill=WHITE)
                w.disc(u, 14.6, 0.55, 0.6 + LAYER, 0x9B503B)
                cross = Frame((w.pt(u, 0, 0.3)[0], w.pt(u, 0, 0.3)[2]), (w.pt(u, 0, 1.3)[0], w.pt(u, 0, 1.3)[2]))
                m.cross(cross, 0, 0, base + 17, 1.6)
            skip = [(u - 2.8, u + 2.8) for u in bays] + [(w.length / 2 - 1.3, w.length / 2 + 1.3)]
            w.door(w.length / 2, 1.9, 3.3, 'round', 0x4A2E20, 0xD8D0BE, 0.45)
        else:
            skip = []
        for i, v in enumerate((-2.6, 1.4, 5.4, 9.4)):
            w.row(v, 1.1, 2.1, 2.55, kind='round', trim=pale, thick=0.16, grid=(2, 3), sill=pale, skip=skip if i < 2 else skip[:2])
    # Hospital: white plaster, flat roofs, large windows
    for poly in (ward, back):
        g = m.ground_range(poly)
        b = g[1] + 0.2
        t = b + 13.2
        for w in body(m, poly, b, t, white, 0x8B8579, 0.9):
            if w.length < 4:
                continue
            for fl in range(-3, 3):
                w.row(1.2 + 4.1 * fl, 1.9, 2.3, 3.1, trim=0xD9D2C0, thick=0.12, grid=(3, 2), sill=0xCFC8B6)
        m.band(poly, t - 0.1, t + 0.25, 0.3, 0xD9D2C0)
        m.band(poly, b + 4.4, b + 4.6, 0.08, 0xD9D2C0)
        m.flat_roof(poly, t + 0.1, ROOF_FELT, white, 0.8)
    f = Frame((331.5, 43), (343, -34))
    t = m.ground_range(ward)[1] + 13.5
    rooftop_units(m, f, [(14, 0.5, 5, 4, 2.6), (30, 2, 3, 3, 1.6), (52, -4, 5, 4, 2.4), (64, -4, 2.5, 2.5, 1.4)], t)
    # Office wing: brick with yellow bands above a pale ground floor
    south = max(m.walls(office, 0), key=lambda w: w.length if w.n[2] > 0.5 else 0)
    b = m.ground(*south.pt(south.length / 2, 0, 1.0)[::2]) + 0.25
    walls = body(m, office, b, b + 10.8, BRICK, 0x8B8579, 0.7, (3.9, 0xE6DCC4))
    for y in (3.9, 7.2, 10.3):
        m.band(office, b + y, b + y + 0.3, 0.12, 0xDDB868)
    m.face([(x, b + 10.8, z) for x, z in office], ROOF_FELT, (0, 1, 0))
    m.pitched([(330.6, 46.8), (346.5, 50.4), (349.8, 38.3), (333.4, 33.3)], b + 10.8, 4.2, 0x47423E, 0.35, (1, 1), eave=0xE6DCC4)
    for w in walls:
        if w.length < 4:
            continue
        mid = w.length / 2
        entry = w.length > 14 and w.n[2] > 0.5
        for i, v in enumerate((1.1, 4.9, 8.0)):
            w.row(v, 1.1, 1.8, 2.5, trim=0xE6DCC4, thick=0.15, sill=0xE6DCC4, skip=[(mid - 1.8, mid + 1.8)] if entry and i == 0 else ())
        if entry:
            w.door(mid, 2.2, 2.7, color=0x4E6A7A, glazed=True)
            w.block(mid, 3.0, 4.6, 0.22, 1.9, 0x5E676C)
            w.sign(mid, 6.75, 0.55, 'SZPITAL ŚW. JÓZEFA', WHITE, 0x2C5F9E, 0.18)


def lo_karola_miarki(m):
    """Karol Miarka secondary school: white modernist block with five tall stairwell windows."""
    white, grey = 0xEBEAE4, 0x777C80
    poly = m.parts[0]
    front = m.wall((-684.9, 264.4), (-687.1, 280.4), 0)
    if front.n[0] < 0:
        front = m.wall((-687.1, 280.4), (-684.9, 264.4), 0)
    base = m.ground(*front.pt(front.length / 2, 0, 2.0)[::2]) + 0.6
    top = base + 11.2
    hall = ring([(-684.4, 263.2), (-686.9, 281.6), (-699, 280), (-696.6, 261.6)])
    m.solid(hall, top + 1.6)
    walls = body(m, poly, base, top, white, 0x8D8F8C, 0.9)
    m.band(poly, top - 0.3, top, 0.3, 0xD6D5CE)
    m.face([(x, top, z) for x, z in poly], ROOF_FELT, (0, 1, 0))
    m.pitched([(-718.3, 226.7), (-683.8, 231.6), (-685.4, 243.8), (-720.1, 239.5)], top, 3.4, grey, 0.45)
    m.pitched([(-684.4, 236), (-692.4, 291), (-705.6, 290), (-698.0, 236)], top, 3.4, grey, 0.45)
    m.pitched([(-744.4, 304.8), (-695.4, 311.7), (-693.6, 299), (-742.9, 293.7)], top, 3.4, grey, 0.45)
    for w in walls:
        if w.length < 3.5:
            continue
        for fl in range(-2, 3):
            w.row(1.3 + 3.55 * fl, 1.75, 1.95, 2.65, frame=WHITE, trim=0xD6D5CE, thick=0.1, grid=(3, 2), sill=0xC9C8C0)
    # Projecting entrance block
    m.extrude(hall, base - 3, base + 0.9, 0x8D8F8C)
    m.extrude(hall, base + 0.9, top + 1.4, white)
    m.band(hall, top + 1.1, top + 1.5, 0.3, 0xD6D5CE)
    m.pitched(hall, top + 1.5, 2.6, grey, 0.4)
    w = max(m.walls(hall, base), key=lambda w: w.n[0] * w.length)
    mid = w.length / 2
    for i in range(5):
        u = mid + (i - 2) * 2.7
        w.arch(u, 4.7, 1.5, 6.4, 'rect', 0.16, 0.14, 0xD6D5CE)
        w.window(u, 4.7, 1.5, 6.4, frame=WHITE, glass=0x3F5668, grid=(2, 6), check=False)
    w.block(mid, 3.55, 9.2, 0.45, 3.0, 0xD6D5CE)
    for u in (-4.1, -1.7, 1.7, 4.1):
        w.block(mid + u, -1.5, 0.42, 5.05, 2.8, white, 2.35)
    w.door(mid, 3.2, 2.9, color=0x5A3A28, glazed=True)
    w.text(mid, 3.62, 0.3, 'I LICEUM OGÓLNOKSZTAŁCĄCE', 0x3C4146, 3.0 + LAYER)
    x, _, z = w.pt(w.length - 1.2, 0, 3.6)
    pole = Frame((x, z), (x + 1, z))
    m.box(pole, -0.06, 0.06, -0.06, 0.06, base - 2, base + 8.5, 0xD0D3D4)
    for k, c in enumerate((0xD22B3A, WHITE)):
        m.box(pole, 0.06, 1.8, -0.02, 0.02, base + 7.2 + 0.55 * k, base + 7.75 + 0.55 * k, c)


def starostwo_powiatowe(m):
    """County office: long three-storey slab. Seen only from above, so the facade is a plain office front."""
    cream, band = 0xE5DAC4, 0x9C5A44
    for k, poly in enumerate(m.parts):
        base = m.ground_range(poly)[1] + 0.3
        top = base + 10.8
        for w in body(m, poly, base, top, cream, 0x86796A, 0.8):
            if w.length < 4:
                continue
            mid = w.length / 2
            entry = k == 0 and w.length > 40 and w.n[0] > 0
            for fl in range(-2, 3):
                v = 1.15 + 3.4 * fl
                if w.length > 20 and base + v > m.ground(*w.pt(mid, 0, 0.5)[::2]):
                    w.rect(mid, v - 0.25, w.length - 1.4, 2.2, LAYER / 2, 0xF1EADB)
                w.row(v, 1.7, 1.7, 2.45, grid=(2, 1), sill=band, trim=0xF1EADB, thick=0.05, skip=[(mid - 2.4, mid + 2.4)] if entry and fl == 0 else ())
            if entry:
                w.door(mid, 3.0, 2.7, color=0x3E5566, glazed=True)
                w.block(mid, 3.05, 6.4, 0.3, 2.4, band)
                for u in (-2.8, 2.8):
                    w.block(mid + u, -1, 0.3, 4.05, 2.3, 0xCFC6B2, 2.0)
                w.sign(mid, 7.1, 0.5, 'STAROSTWO POWIATOWE', WHITE, band, 0.14)
        m.band(poly, top - 0.15, top + 0.5, 0.25, band)
        m.flat_roof(poly, top + 0.05, ROOF_FELT, 0xCFC6B2, 0.6)
        q = ring(poly)
        a, b = max(zip(q, q[1:] + q[:1]), key=lambda e: dist(*e))
        f = Frame(a, b)
        side = 6.5 if m.hidden(*[f.p(20, 6)[0], top - 1, f.p(20, 6)[1]]) else -6.5
        rooftop_units(m, f, [(10, side, 4, 4, 2.4), (24, side, 2, 2, 1.2), (36, side, 3.5, 3, 1.8)], top + 0.05)


def policja_mikolow(m):
    """Police headquarters: cream five-storey slab with small windows, aerials and a blue sign."""
    cream, blue = 0xEBE5D5, 0x1F4F93
    poly = m.parts[0]
    entry = max(m.walls(poly, 0), key=lambda w: w.n[0] * w.length)
    base = m.ground(*entry.pt(entry.length / 2, 0, 1.5)[::2]) + 0.4
    top = base + 15.6
    for w in body(m, poly, base, top, cream, 0x7E8288, 0.8):
        front = w.length > 30 and w.n[0] > 0
        mid = w.length * 0.5
        for fl in range(-1, 5):
            w.row(1.15 + 3.05 * fl, 1.35, 1.45, 2.35, sill=0xC9C2B0, trim=0xD8D1BF, thick=0.08, skip=[(mid - 2.4, mid + 2.4)] if front and fl == 0 else ())
        if w.length > 30:
            w.rect(mid, 3.35, w.length, 0.4, LAYER / 2, blue)
        if front:
            w.door(mid, 2.4, 2.6, color=0x4A6275, glazed=True)
            w.block(mid, 2.95, 5.6, 0.28, 2.3, blue)
            w.sign(mid, 3.5, 0.75, 'POLICJA', WHITE, blue, 0.2, 0.3)
    m.band(poly, top - 0.1, top + 0.3, 0.3, 0xD0CAB9)
    m.flat_roof(poly, top + 0.1, ROOF_FELT, cream, 0.8)
    f = Frame((-663, -288.5), (-650.4, -254.4))
    rooftop_units(m, f, [(10, 0, 5, 4, 2.6), (24, 1, 3, 3, 1.6)], top + 0.1)
    for a, h in ((8, 9), (11.5, 6)):
        m.box(f, a - 0.08, a + 0.08, -0.08, 0.08, top + 2, top + 2 + h, 0xB9402F)
        for k in range(3):
            m.box(f, a - 0.9, a + 0.9, -0.04, 0.04, top + h - k * 0.9, top + h + 0.08 - k * 0.9, 0xD8DADB)


def mosir_hala(m):
    """Sports hall: white walls, red roof with a long skylight, glazed pink-red entrance tower."""
    white, red, pink = 0xEEECE7, 0xA94338, 0xC4594F
    poly = m.parts[0]
    base = m.ground(-240, 545) + 0.3
    top = base + 9.6
    tower = ring([(-242.4, 532.9), (-245.5, 537.6), (-236.8, 543.1), (-233.2, 537.5)])
    m.solid(tower, base + 12)
    drum = ring([(-233.2, 537.5), (-221.4, 545), (-218.4, 540.6), (-216.7, 536.0), (-217.3, 533.6), (-219.8, 531.7)])
    m.solid(drum, base + 7.2)
    hall_poly = ring([(-237, 482.5), (-260.7, 520.6), (-242.4, 532.9), (-233.2, 537.5), (-219.8, 531.7), (-202.9, 503.9)])
    for w in body(m, hall_poly, base, top, white, 0x9A9C9B, 0.9):
        if w.length < 8:
            continue
        for v in (1.4, 5.6):
            w.row(v, 1.5, 1.5, 3.3, frame=0xBFC4C6, grid=(2, 2), sill=0xCFCDC6)
        w.rect(w.length / 2, 8.2, w.length, 0.45, LAYER, red)
    m.face([(x, top, z) for x, z in hall_poly], 0xD8D6CF, (0, 1, 0))
    m.pitched([(-237, 482.5), (-260.7, 520.6), (-223.5, 537), (-202.9, 503.9)], top, 4.6, red, 0.5, (0.35, 0.35), white, 0xD8D6CF)
    f = Frame((-221.4, 492.2), (-245.1, 530.4))
    m.vault(f, 6, 39, 2.6, top + 4.0, 1.9, 0xBFD6E0, 0x8FA8B4, 8)
    for k in range(9):
        a = 6 + k * 33 / 8
        m.vault(f, a - 0.12, a + 0.12, 2.66, top + 4.0, 1.97, 0xE4E7E8, 0xE4E7E8, 8)
    # Entrance tower
    low = m.ground_range(poly)[0] - SINK
    m.extrude(tower, low, base + 12, pink, 0x8E3A33)
    m.band(tower, base + 11.6, base + 12.1, 0.2, white)
    for w in m.walls(tower, base):
        mid = w.length / 2
        if m.hidden(*w.pt(mid, 5, 0.6)):
            w.row(10, 1.4, 1.2, 2.2, frame=white)
            continue
        w.rect(mid, 3.6, w.length * 0.6, 7.2, LAYER, white)
        for i in range(3):
            for j in range(5):
                w.rect(mid + (i - 1) * w.length * 0.19, 3.75 + j * 1.4, w.length * 0.17, 1.25, 2 * LAYER, 0x6E93A6)
        if w.length > 9:
            w.door(mid, 3.4, 2.7, color=0x3F5866, glazed=True)
            w.block(mid, 2.95, 5.4, 0.3, 2.2, white)
            w.text(mid, 10.85, 0.6, 'MOSIR MIKOŁÓW', WHITE, 2 * LAYER)
    m.extrude(drum, low, base + 0.7, 0x9A9C9B)
    m.extrude(drum, base + 0.7, base + 7.2, pink, 0x8E3A33)
    m.band(drum, base + 6.9, base + 7.35, 0.25, white)
    for w in m.walls(drum, base):
        if w.length > 2 and not m.hidden(*w.pt(w.length / 2, 3, 0.6)):
            w.rect(w.length / 2, 3.0, w.length, 1.7, LAYER, 0x4E6C7D)


# ---------------------------------------------------------------- shops and industry


def panels(wall, top, every=3.0, color=0x9AA0A4, start=0.0):
    """Vertical joints of cladding panels."""
    for i in range(1, max(1, int(wall.length / every))):
        wall.rect(i * wall.length / int(wall.length / every), start + 0.4, 0.08, top - start - 0.4, LAYER / 2, color)


def shopfront(wall, u, w, h, color=DARK, glass=0x7C98A6):
    """Aluminium-framed display windows."""
    wall.rect(u, 0.05, w, h, LAYER, color)
    n = max(1, round(w / 1.7))
    for i in range(n):
        x = u - w / 2 + w * (i + 0.5) / n
        wall.rect(x, 0.35, w / n - 0.12, h * 0.68, 2 * LAYER, glass)
        wall.rect(x, 0.45 + h * 0.68, w / n - 0.12, h * 0.32 - 0.6, 2 * LAYER, shade(glass, 0.85))


def big_box(m, poly, height, wall, fascia, base=None, joints=3.0, roof=ROOF_FELT, fascia_h=1.0):
    base = m.ground_range(poly)[1] + 0.1 if base is None else base
    top = base + height
    walls = body(m, poly, base, top, wall, 0x7F8386, 0.4)
    m.band(poly, top - fascia_h, top + 0.05, 0.18, fascia)
    m.flat_roof(poly, top - 0.6, roof, fascia, 0.65)
    if joints:
        for w in walls:
            if w.length > joints * 2:
                panels(w, height - fascia_h, joints, shade(wall, 0.86))
    return base, top, walls


def kaufland_mikolow(m):
    """Kaufland and the DL Shopping row beside its car park."""
    hall, row = m.parts
    front = max(m.walls(hall, 0), key=lambda w: w.length * w.n[0])
    base = m.ground(*front.pt(front.length / 2, 0, 3)[::2]) + 0.15
    entry = 24.0
    e = front.moved(0, base)
    base, top, walls = big_box(m, hall, 9.2, 0xE4E3DE, 0xB9BDBF, base)
    e.block(entry, -1, 17, 11.6, 2.6, 0x3A3F44, -1)
    door = e.moved(2.6)
    shopfront(door, entry, 13, 3.6)
    door.block(entry, 3.7, 15, 0.3, 2.4, 0x9DA3A7)
    door.sign(entry, 5.6, 1.7, 'Kaufland', WHITE, 0xD2232A, 0.6, 0.35)
    for i in range(6):
        u = 40 + i * 7.4
        if u < e.length - 3:
            e.block(u, 2.0, 5.2, 3.6, 0.16, 0xD2D4D3)
            e.rect(u, 2.2, 4.8, 3.2, 0.16 + LAYER, (0xD2232A, 0xE9C64A, 0x7FA85A)[i % 3])
            e.rect(u, 2.6, 3.6, 1.6, 0.16 + 2 * LAYER, 0xF3F0E6)
    for w in walls:
        if w.length > 30 and w.n[0] < -0.5:  # loading side
            for i in range(4):
                w.rect(12 + i * 6, 0.1, 3.6, 3.8, LAYER, 0x8E9499)
                w.block(12 + i * 6, 3.9, 4.2, 0.3, 0.9, DARK)
    f = Frame((-697.5, -130), (-751, -138))
    rooftop_units(m, f, [(14, -25, 5, 3, 1.8), (14, 10, 5, 3, 1.8), (30, -10, 8, 3, 1.6), (40, 22, 4, 4, 2.0), (28, 30, 5, 3, 1.4)], top - 0.6)
    for a in range(10, 50, 9):
        for b in (-32, -18, -4, 18):
            m.box(f, a, a + 2.4, b, b + 1.6, top - 0.6, top - 0.1, 0xC9DAE2, 0xC9DAE2)
    walls_row = m.walls(row, 0)
    park = max(walls_row, key=lambda w: w.length * -w.n[0])
    b2 = m.ground(*park.pt(park.length / 2, 0, 3)[::2]) + 0.15
    b2, t2, walls_row = big_box(m, row, 8.0, 0xDEDCD4, 0x2D5B88, b2)
    names = ('DL SHOPPING', 'BUTY', 'DOM', 'MODA', 'ZOO', 'SPORT', 'RTV')
    colors = (0x2D5B88, 0xC23A34, 0x4D8B4A, 0x3B3F46, 0xE0A32E, 0x2F7FB5, 0x9A3D7C)
    for w in walls_row:
        if w.length > 25 and w.n[0] < 0.2 or (w.length > 25 and w.n[2] < -0.8):
            n = int(w.length // 9.5)
            for i in range(n):
                u = w.length * (i + 0.5) / n
                shopfront(w, u, 7.2, 3.3)
                w.sign(u, 4.4, 0.85, names[i % 7], WHITE, colors[i % 7], 0.3)
            w.block(w.length / 2, 3.6, w.length - 1, 0.22, 1.6, 0x9DA3A7)
    f = Frame((-606.6, -170.7), (-572.8, -165.7))
    rooftop_units(m, f, [(10, 5, 4, 3, 1.6), (22, -12, 4, 3, 1.6), (20, 30, 4, 3, 1.6)], t2 - 0.6)


def auchan_mikolow(m):
    """Auchan centre: terracotta walls with white pilasters and white gabled entrances."""
    terracotta, frame_white, steel = 0xC96F45, 0xE9E9E4, 0x8C9296
    mall = m.parts[0]
    west = max(m.walls(mall, 0), key=lambda w: w.length)
    base = m.ground(*west.pt(west.length / 2, 0, 4)[::2]) + 0.15
    base, top, walls = big_box(m, mall, 9.6, terracotta, steel, base, joints=0, fascia_h=1.3, roof=0x5D6166)
    for w in walls:
        if w.length < 12:
            continue
        n = max(1, round(w.length / 8.5))
        for i in range(n + 1):
            w.block(min(max(i * w.length / n, 0.5), w.length - 0.5), -1, 0.7, 9.3, 0.3, frame_white)
        for i in range(n):
            u = w.length * (i + 0.5) / n
            w.rect(u, 6.4, w.length / n - 0.7, 0.12, LAYER / 2, shade(terracotta, 0.8))
            if i % 3 == 1 and w is longest(walls):
                w.rect(u, 3.2, 4.2, 3.0, LAYER, 0xE8B93A)
                w.rect(u, 3.7, 3.0, 1.6, 2 * LAYER, 0xF6EDCF)
    # White gabled entrances facing the car park, and the dark hypermarket corner
    w = longest(walls)
    for part, name in ((m.parts[2], 'WEJŚCIE'), (m.parts[3], 'WEJŚCIE')):
        cx, cz = (sum(p[i] for p in part) / 4 for i in (0, 1))
        u = (cx - w.o[0]) * w.r[0] + (cz - w.o[2]) * w.r[2]
        m.extrude(part, base - 3, base + 8.6, frame_white)
        m.pitched(part, base + 8.6, 3.4, 0xDDE0E2, 0.4, (0, 0), 0xB9D2DD, frame_white)
        ends = m.walls(part, base)
        g = max(ends, key=lambda e: e.n[0] * w.n[0] + e.n[2] * w.n[2])
        shopfront(g, g.length / 2, g.length * 0.74, 6.6, 0xC9CED1, 0x8FB3C4)
        g.rect(g.length / 2, 0.05, 4.2, 2.7, 3 * LAYER, DARK)
        for s in (-1, 1):
            g.rect(g.length / 2 + s, 0.12, 1.8, 2.5, 4 * LAYER, 0xA9C8D6)
        g.sign(g.length / 2, 7.0, 0.9, name, 0xC8232C, WHITE, 0.25)
    corner = m.parts[1]
    m.extrude(corner, base - 3, base + 11.4, 0x454C54, 0x3A4046)
    m.band(corner, base + 11.0, base + 11.5, 0.2, 0x9AA0A4)
    for g in m.walls(corner, base):
        if g.n[0] * w.n[0] + g.n[2] * w.n[2] > 0.3 or g.n[2] < -0.5:
            shopfront(g, g.length / 2, g.length * 0.6, 4.0)
            g.sign(g.length / 2, 6.4, 2.4, 'AUCHAN', 0xD3202C, WHITE, 0.6, 0.35)
    f = Frame((-1300, -945), (-1155, -893))
    rooftop_units(m, f, [(a, b, 6, 3.4, 1.9) for a, b in ((25, -30), (25, 25), (60, -45), (60, 5), (60, 45), (95, -35), (95, 20), (118, -10))], top - 0.6)
    for a in (40, 76, 108):
        m.vault(f, a, a + 14, 3.2, top - 0.6, 2.0, 0xBFD8E3, 0x9AB4C0, 8, b=-14)
    # Retail park units around it: no photos found, so they share one plain retail look
    looks = {
        4: (0xE6E8EA, 0xC8232C, 'MEBLE'), 5: (0xF1F3F4, 0x8C9296, None), 6: (0xEBEDEF, 0x2F7D4A, 'OGRÓD'),
        7: (0xC25B3E, 0x3A3F44, None), 8: (0x4A5056, 0xE0A32E, None), 9: (0xD4D8DC, 0x2D5B88, 'AUTO'),
        10: (0x4B5157, 0x9AA0A4, 'MARKET'), 11: (0xE6E8EA, 0xC8232C, None), 12: (0xD9DCDE, 0xD81E27, 'PALIWA'),
    }
    heights = (0, 0, 0, 0, 9.2, 11.4, 8, 9.8, 7.5, 6.2, 6.8, 4.8, 5.5)
    for i, (wall, fascia, name) in looks.items():
        poly = m.parts[i]
        if i == 5:
            b = m.ground_range(m.parts[4])[1] + 0.1
        elif i == 7:
            b = m.ground_range(m.parts[6])[1] + 0.1
        else:
            b = None
        b, t, walls = big_box(m, poly, heights[i], wall, fascia, b)
        g = longest(walls) if i != 4 else facing(walls, -1300, -1180)
        shopfront(g, g.length / 2, min(g.length * 0.7, 26), min(3.6, heights[i] * 0.55))
        if name:
            g.sign(g.length / 2, heights[i] * 0.62, min(1.6, heights[i] * 0.16), name, WHITE, fascia, 0.35, 0.3)


def galeria_pik(m):
    """Galeria PIK: grey mall under a barrel-vaulted arcade, four-storey hotel and big-box shops."""
    mall, netto, hotel, empik, media = m.parts
    grey = 0xCDD0D1
    base = m.ground(20, 330) + 0.15
    m.solid(hotel, base + 13)
    f = Frame((22.6, 326.5), (-5.8, 397))
    base, top, walls = big_box(m, mall, 8.6, grey, 0x5E666C, base)
    m.vault(f, 1.5, 74, 4.2, top - 0.5, 3.6, 0xA9C7D5, 0x7F9FAF, 12)
    for k in range(20):
        a = 1.5 + k * 72.5 / 19
        m.vault(f, a - 0.12, a + 0.12, 4.27, top - 0.5, 3.68, 0xE3E6E7, 0xE3E6E7, 12)
    east = max(walls, key=lambda w: w.length if w.n[0] > 0.5 else 0)
    n = 9
    for i in range(n):
        shopfront(east, east.length * (i + 0.5) / n, east.length / n - 1.4, 3.6)
        if i != 4:
            east.block(east.length * (i + 0.5) / n, 4.3, 5.2, 1.1, 0.2, (0x3B3F46, 0xC23A34, 0x2F7FB5, 0x4D8B4A, 0xE0A32E)[i % 5])
    east.block(east.length / 2, 3.9, 9, 0.3, 2.4, 0x5E666C)
    east.sign(east.length / 2, 5.2, 1.5, 'GALERIA PIK', WHITE, 0x3C6E9E, 0.4, 0.35)
    for w in walls:
        if w is not east and 15 < w.length < 32:
            shopfront(w, w.length / 2, w.length * 0.6, 3.8)
            w.sign(w.length / 2, 5.4, 1.1, 'GALERIA PIK', WHITE, 0x3C6E9E, 0.3)
    # Hotel
    street = facing(m.walls(hotel, 0), -10, 290)
    b = m.ground(*street.pt(street.length / 2, 0, 2)[::2]) + 0.2
    t = b + 13.4
    for w in body(m, hotel, b, t, 0xE4D9C2, 0x6B6259, 0.7, (3.5, 0xB98C62)):
        if w.length < 4:
            continue
        first = w.length > 15 and not m.hidden(*w.pt(w.length / 2, 2, 1.5))
        if first:
            shopfront(w, w.length / 2, w.length * 0.8, 3.1)
        for fl in range(1, 4):
            w.row(0.95 + 3.3 * fl, 1.3, 1.75, 2.5, trim=0xF3ECDC, thick=0.14, sill=0xF3ECDC)
        if first:
            w.sign(w.length / 2, 12.3, 0.8, 'HOTEL', WHITE, 0x8F422C, 0.12)
    m.band(hotel, b + 3.4, b + 3.7, 0.16, 0xF3ECDC)
    m.band(hotel, t - 0.1, t + 0.4, 0.4, 0x8F422C)
    m.flat_roof(hotel, t + 0.1, ROOF_FELT, 0xE4D9C2, 0.7)
    h = Frame((-15, 325), (4, 333))
    rooftop_units(m, h, [(3, 2, 4, 3, 2.2), (13, 1, 3, 2.5, 1.6)], t + 0.1)
    # Shops west and south of the mall
    for poly, height, wall, fascia, name, ink, look in (
        (netto, 6.8, 0xE9E5D6, 0xF2C31B, 'NETTO', 0x2A2A2A, (-60, 362)),
        (empik, 7.2, 0xD5D7D8, 0x2C3036, 'EMPIK', WHITE, (-50, 405)),
        (media, 8.2, 0xD0D3D4, 0x2C3036, 'MEDIA EXPERT', 0xF4D21F, (40, 440)),
    ):
        w0 = facing(m.walls(poly, 0), *look)
        bb = m.ground(*w0.pt(w0.length / 2, 0, 2)[::2]) + 0.15
        bb, tt, ws = big_box(m, poly, height, wall, fascia, bb)
        w = facing(ws, *look)
        shopfront(w, w.length / 2, w.length * 0.6, 3.1)
        size = min(1.2, w.length * 0.9 / (len(name) * 0.95 + 1))
        w.sign(w.length / 2, 4.2, size, name, ink, fascia, 0.3, 0.3)
        c = [sum(p[i] for p in poly) / len(poly) for i in (0, 1)]
        rooftop_units(m, Frame(c, (c[0] + 1, c[1] + 0.4)), [(-3, 1, 4, 3, 1.6), (5, -3, 3, 3, 1.4)], tt - 0.6)


def zaklady_yazaki_industrial(m):
    """Industrial hall with rows of roof lights. Hedges hide the walls, so the cladding is a guess."""
    poly = m.parts[0]
    base = m.ground(-797, -284) + 0.2
    base, top, walls = big_box(m, poly, 10.4, 0xC6CBCF, 0x3B5F86, base, 3.6, 0x7B8085, 1.4)
    f = Frame((-811.5, -288), (-810, -443))
    for i in range(6):
        for j in range(5):
            a, b = 12 + i * 25.5, -27 + j * 13.5
            m.vault(f, a, a + 9, 1.3, top - 0.6, 0.9, 0xD5E4EB, 0xAFC2CC, 6, b=b)
    for w in walls:
        if w.length > 60 and abs(w.n[2]) > 0.8:
            south = w.n[2] > 0
            if south:  # offices and entrance
                w.block(17, -1, 26, 8.6, 5.5, 0xDADDDD, -0.2)
                o = w.moved(5.5)
                for v in (0.9, 4.4):
                    o.rect(17, v, 24.6, 2.1, LAYER, 0x3B5F86)
                    for k in range(13):
                        if v > 1 or not 5 <= k <= 7:
                            o.rect(5.6 + k * 1.9, v + 0.12, 1.65, 1.86, 2 * LAYER, 0x7C98A6)
                o.door(17, 3.4, 2.7, color=0x3F5866, glazed=True)
                o.block(17, 2.95, 6, 0.3, 1.8, 0x3B5F86)
            for k in range(5):  # loading docks
                u = (38 if south else 10) + k * 6.4
                if u < w.length - 3:
                    w.rect(u, 0.9, 3.4, 3.8, LAYER, 0xE9ECEC)
                    w.rect(u, 0.9, 3.0, 3.5, 2 * LAYER, 0x9AA3A9)
                    for s in (-1.75, 1.75):
                        w.block(u + s, 0.6, 0.35, 4.3, 0.55, DARK)
                    w.block(u, 4.7, 3.9, 0.45, 0.7, DARK)
        elif w.length > 60:
            w.rect(w.length / 2, 6.4, w.length - 4, 1.2, LAYER, 0xE6EBED)
            for k in range(int(w.length // 4)):
                w.rect(3.5 + k * 4, 6.5, 3.4, 1.0, 2 * LAYER, 0x8FAAB8)


# ---------------------------------------------------------------- housing estates


def balconies(wall, v, w, depth, slab, panel, floor_h, floors_n, spots):
    """Stacks of balconies with solid parapets."""
    for u in spots:
        for fl in range(floors_n):
            y = v + fl * floor_h
            wall.block(u, y - 0.18, w, 0.18, depth, slab)
            wall.block(u, y, w, 0.95, depth, panel, depth - 0.08)
            for s in (-1, 1):
                wall.block(u + s * (w / 2 - 0.04), y, 0.08, 0.95, depth, panel)


def osiedle_mickiewicza(m):
    """Mickiewicza estate: three-storey pale blocks, orange hipped roofs, green balconies."""
    wall, tile = 0xDDDED8, 0xBE5430
    for i, poly in enumerate(m.parts):
        base = m.ground_range(poly)[1] + 0.5
        top = base + 9.0
        walls = body(m, poly, base, top, wall if i % 2 else 0xE6E0CF, 0x8B8F90, 0.9)
        m.band(poly, top - 0.3, top, 0.2, WHITE)
        slopes = m.pitched(poly, top, 4.4, tile, 0.55, (1, 1))
        long_walls = sorted(walls, key=lambda w: -w.length)[:2]
        for k, w in enumerate(long_walls):
            stairs = max(2, round(w.length / 16))
            centres = [w.length * (s + 0.5) / stairs for s in range(stairs)]
            for fl in range(-1, 3):
                w.row(1.0 + 2.9 * fl, 1.35, 1.45, 2.75, sill=0xC4C6C2, trim=WHITE, thick=0.07, skip=[(c - 1.1, c + 1.1) for c in centres])
            for c in centres:
                if k == 0:  # stairwells
                    w.door(c, 1.5, 2.2, color=0x5B6E5A, glazed=True)
                    w.block(c, 2.4, 2.4, 0.18, 1.2, 0x9DA3A7)
                    w.window(c, 3.3, 1.2, 1.5, grid=(2, 2), check=False)
                    w.window(c, 6.2, 1.2, 1.5, grid=(2, 2), check=False)
                else:
                    for fl in range(3):
                        w.window(c, 0.35 + 2.9 * fl, 1.9, 2.1, grid=(2, 1))
            if k == 1:
                balconies(w, 3.1, 2.9, 1.25, 0xBFC2BE, 0x4F8A5B, 2.9, 2, centres)
        for w in sorted(walls, key=lambda w: -w.length)[2:]:
            for fl in range(-1, 3):
                w.row(1.0 + 2.9 * fl, 1.2, 1.4, 4.2, sill=0xC4C6C2, trim=WHITE, thick=0.07)
        q = ring(poly)
        a, b = max(zip(q, q[1:] + q[:1]), key=lambda e: dist(*e))
        f = Frame(a, b)
        side = 1 if any(((p[0] - a[0]) * -f.d[1] + (p[1] - a[1]) * f.d[0]) > 3 for p in q) else -1
        for t in (0.25, 0.5, 0.75):
            chimney(m, f, dist(a, b) * t, side * 5.2, top + 2, top + 5.2)
        for s in slopes:
            for t in (0.3, 0.7):
                s.window(s.length * t, 2.4, 0.8, 1.1, frame=0x55504A, glass=GLASS_LIGHT, grid=(1, 1), check=False)


def osiedle_grunwaldzkie(m):
    """Grunwaldzkie estate: cream flat-roofed blocks with stacked balcony towers."""
    creams = (0xE9DFC6, 0xE2D2B2, 0xEDE6D4)
    heights = [12.4, 12.4, 12.4, 15.3, 12.4, 15.3, 12.4, 12.4, 15.3, 12.4, 12.4]
    bases = [m.ground_range(p)[1] + 0.5 for p in m.parts]
    for poly, h, b in zip(m.parts, heights, bases):
        m.solid(poly, b + h)
    for i, poly in enumerate(m.parts):
        base, n = bases[i], (4 if heights[i] < 14 else 5)
        fh = 2.85
        top = base + n * fh + 0.8
        color = creams[i % 3]
        walls = body(m, poly, base, top, color, 0x8A7F70, 0.9)
        m.band(poly, top - 0.1, top + 0.3, 0.22, 0x9B8567)
        m.flat_roof(poly, top, ROOF_FELT, 0xD9CFB9, 0.6)
        open_walls = [w for w in walls if w.length > 14 and not m.hidden(*w.pt(w.length / 2, 5, 1.5))]
        for w in walls:
            sunny = w in open_walls and w.n[2] > 0
            if w in open_walls:
                c1, c2 = w.length * 0.27, w.length * 0.73
                skip = [(c1 - 1.5, c1 + 1.5), (c2 - 1.5, c2 + 1.5)] if sunny else [(w.length / 2 - 1.2, w.length / 2 + 1.2)]
                for fl in range(-2, n):
                    w.row(1.0 + fh * fl, 1.45, 1.5, 2.7, sill=0xC9BFA8, trim=WHITE, thick=0.07, skip=skip)
                if sunny:
                    for c in (c1, c2):
                        for fl in range(n):
                            w.window(c, 0.4 + fh * fl, 2.2, 2.1, grid=(3, 1))
                        for s in (-1.62, 1.62):
                            w.block(c + s, -1.5, 0.28, n * fh + 2.0, 1.5, shade(color, 0.9))
                    balconies(w, 0.35 + fh, 3.0, 1.45, 0xBFB6A2, 0xB98D5E if i % 2 else 0x7E9A8A, fh, n - 1, (c1, c2))
                else:
                    mid = w.length / 2
                    w.rect(mid, 2.6, 2.0, n * fh - 2.4, LAYER / 2, shade(color, 0.86))
                    w.door(mid, 1.5, 2.2, color=0x5A4638, glazed=True)
                    w.block(mid, 2.4, 2.6, 0.2, 1.3, 0x9B8567)
                    for fl in range(1, n):
                        w.window(mid, fh * fl + 0.2, 1.3, 1.3, grid=(2, 1), check=False)
            elif w.length > 5:
                for fl in range(-1, n):
                    w.row(1.0 + fh * fl, 1.2, 1.45, 3.6, sill=0xC9BFA8, trim=WHITE, thick=0.07)
        c = [sum(p[k] for p in poly) / 4 for k in (0, 1)]
        f = Frame(c, lerp(poly[0], poly[1], 0.5))
        rooftop_units(m, f, [(0, 0, 3, 3.4, 1.9), (3.4, 2.5, 0.9, 1.6, 1.3)], top, 0xD9CFB9)


BUILDERS = (
    ratusz_rynek, bazylika_wojciecha, kosciol_ewangelicki, mdk_mikolow, dworzec_pkp, szpital_sw_jozefa,
    mosir_hala, galeria_pik, starostwo_powiatowe, lo_karola_miarki, kaufland_mikolow, policja_mikolow,
    osiedle_mickiewicza, osiedle_grunwaldzkie, auchan_mikolow, zaklady_yazaki_industrial,
)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with open(SPECS, encoding='utf-8') as fh:
        specs = {spec['id']: spec for spec in json.load(fh)['landmarks']}
    mat = bpy.data.materials.new('Landmark')
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    attr = nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'Color'
    links.new(attr.outputs['Color'], nodes['Principled BSDF'].inputs['Base Color'])
    nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.85
    total = 0
    for build in BUILDERS:
        spec = specs.pop(build.__name__)
        model = Model(spec)
        build(model)
        obj = model.to_object(mat)
        obj.location = (spec['x'], -spec['z'], 0)
        triangles = sum(len(f) - 2 for f in model.faces)
        total += triangles
        print(f'{model.id}: {triangles} triangles, {len(model.verts)} vertices')
    if specs:
        raise SystemExit(f'no model for {", ".join(specs)}')
    print(f'total {total} triangles')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'landmarks.blend'), compress=True)
    for obj in bpy.context.scene.objects:
        obj.location = (0, 0, 0)
    bpy.ops.export_scene.gltf(
        filepath=os.path.normpath(GLB),
        export_format='GLB',
        export_apply=True,
        export_yup=True,
        export_materials='EXPORT',
        export_vertex_color='ACTIVE',
        export_all_vertex_colors=False,
        export_normals=False,
        export_texcoords=False,
        export_animations=False,
        export_skins=False,
        export_morph=False,
    )
    print(f'wrote {os.path.normpath(GLB)}')


if __name__ == '__main__':
    main()
