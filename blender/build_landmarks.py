"""Models the Mikołów landmark buildings and exports them to src/assets/models/landmarks.glb.

    blender -b -P blender/build_landmarks.py            (Blender 5.x)
    /path/to/venv/bin/python blender/build_landmarks.py  (with `pip install bpy`)

Reads blender/landmarks.json (footprints, heights and colours, written by
blender/export_landmark_specs.ts). Each landmark is one empty named after its id, with its
geometry as children split by material. Geometry is in game units, centred on the landmark
(x, z) with the ground at y = 0 and the foundation sunk below it, so the game places each
model at the ground height under its centre.
"""

import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
SPECS = os.path.join(HERE, 'landmarks.json')
GLB = os.path.join(HERE, '..', 'src', 'assets', 'models', 'landmarks.glb')

FOUNDATION = -4.0  # walls sink this far below the ground so slopes never show a gap
ROOF_DARK = 0x565e66
PLINTH = 0x5c5750
GLASS = 0x34485a
WINDOW_SPACING = 3.2
FLOOR_HEIGHT = 3.3
# Styles whose recorded height is the top of a tower, not the height of the main block.
BODY_SHARE = {'basilica': 0.5, 'church': 0.45}


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(value):
    r, g, b = (value >> 16) & 255, (value >> 8) & 255, value & 255
    return (srgb_to_linear(r / 255), srgb_to_linear(g / 255), srgb_to_linear(b / 255), 1.0)


def material(value, name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = hex_rgba(value)
    bsdf.inputs['Roughness'].default_value = 0.82
    return mat


class Parts:
    """Collects (verts, faces) per material key, then writes one mesh object per key."""

    def __init__(self):
        self.groups = {}

    def add(self, key, verts, faces):
        """Verts are (x, height, world z); Blender is Z-up, so the z goes to -Y: the GLB keeps z."""
        vs, fs = self.groups.setdefault(key, ([], []))
        base = len(vs)
        vs.extend((x, -z, y) for x, y, z in verts)
        fs.extend([[base + i for i in f] for f in faces])

    def box(self, key, cx, cy, cz, w, h, d, yaw=0.0):
        """Axis-aligned box centred at (cx, cy, cz) in Blender space."""
        hw, hd = w / 2, d / 2
        corners = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
        c, s = math.cos(yaw), math.sin(yaw)
        ring = [(cx + x * c - y * s, cz + x * s + y * c) for x, y in corners]
        verts = [(x, cy - h / 2, y) for x, y in ring] + [(x, cy + h / 2, y) for x, y in ring]
        faces = [[0, 3, 2, 1], [4, 5, 6, 7]] + [[i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4] for i in range(4)]
        self.add(key, verts, faces)

    def prism_walls(self, key, ring, y0, y1):
        """Vertical walls around a closed ring of (x, z) points."""
        n = len(ring)
        verts = [(x, y0, z) for x, z in ring] + [(x, y1, z) for x, z in ring]
        faces = [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]
        self.add(key, verts, faces)

    def cap(self, key, ring, y):
        n = len(ring)
        self.add(key, [(x, y, z) for x, z in ring], [list(range(n))])

    def pyramid(self, key, cx, cy, cz, w, d, h):
        hw, hd = w / 2, d / 2
        base = [(cx - hw, cz - hd), (cx + hw, cz - hd), (cx + hw, cz + hd), (cx - hw, cz + hd)]
        verts = [(x, cy, z) for x, z in base] + [(cx, cy + h, cz)]
        self.add(key, verts, [[0, 3, 2, 1], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])

    def windows(self, poly, y0, y1):
        """Recessed glazing on each facade wall: bays along every edge, one row per floor."""
        n = len(poly)
        area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
        sign = 1.0 if area > 0 else -1.0
        for i in range(n):
            (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % n]
            dx, dz = x1 - x0, z1 - z0
            length = math.hypot(dx, dz)
            if length < 4:
                continue
            nx, nz = sign * dz / length, -sign * dx / length  # outward normal
            yaw = math.atan2(-nx, nz)
            count = int((length - 3) // WINDOW_SPACING)
            if count < 1:
                continue
            step = (length - 3) / count
            y = y0 + 2.0
            while y + 1.2 < y1 - 1.0:
                for k in range(count + 1):
                    t = 1.5 + k * step
                    px = x0 + dx / length * t + nx * 0.06
                    pz = z0 + dz / length * t + nz * 0.06
                    self.box(f'glass{GLASS:06x}', px, y + 0.9, pz, 1.5, 1.8, 0.14, yaw)
                y += FLOOR_HEIGHT

    def write(self, root_name, origin_parent):
        objects = []
        for key, (vs, fs) in self.groups.items():
            mesh = bpy.data.meshes.new(f'{root_name}_{key}')
            mesh.from_pydata(vs, [], fs)
            mesh.update()
            obj = bpy.data.objects.new(f'{root_name}_{key}', mesh)
            bpy.context.collection.objects.link(obj)
            obj.data.materials.append(MATERIALS[key])
            obj.parent = origin_parent
            objects.append(obj)
        return objects


MATERIALS = {}


def material_for(key, value):
    if key not in MATERIALS:
        MATERIALS[key] = material(value, f'lm_{key}')
    return key


def polygon_centre(poly):
    return sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)


def to_local(poly, ox, oz):
    """World (x, z) → coordinates centred on the landmark (x, z)."""
    return [(x - ox, z - oz) for x, z in poly]


def add_landmark(spec):
    lx0, lz0 = spec['x'], spec['z']
    root = bpy.data.objects.new(spec['id'], None)
    bpy.context.collection.objects.link(root)
    root.location = (0, 0, 0)
    parts = Parts()
    style = spec['style']
    all_x, all_z = [], []

    for part in spec['parts']:
        poly = [(x, z) for x, z in part['polygon']]
        if len(poly) < 3:
            continue
        poly = to_local(poly, lx0, lz0)
        all_x += [p[0] for p in poly]
        all_z += [p[1] for p in poly]
        wall_key = f'wall{part["color"]:06x}'
        accent_key = f'accent{part["accentColor"]:06x}'
        material_for(wall_key, part['color'])
        material_for(accent_key, part['accentColor'])
        material_for('plinth', PLINTH)
        material_for('roof', ROOF_DARK)
        material_for(f'glass{GLASS:06x}', GLASS)
        top = part['height'] * BODY_SHARE.get(style, 1.0)

        # Sunk plinth and facade walls, then roof treatment per roofStyle.
        parts.prism_walls('plinth', poly, FOUNDATION, 0.4)
        parts.cap('plinth', poly, 0.4)
        wall_top = top - 1.4 if part['roofStyle'] == 'flat_fascia' else top
        parts.prism_walls(wall_key, poly, 0.4, wall_top)
        parts.windows(poly, 0.4, wall_top)
        if part['roofStyle'] == 'flat_fascia':
            parts.prism_walls(accent_key, poly, wall_top, top + 0.5)
            parts.cap('roof', poly, top + 0.5)
        elif part['roofStyle'] == 'industrial':
            parts.prism_walls(accent_key, poly, top - 0.4, top + 0.6)
            parts.cap('roof', poly, top + 0.6)
        elif part['roofStyle'] == 'gable':
            parts.prism_walls(accent_key, poly, top, top + 1.8)
            parts.cap(accent_key, poly, top + 1.8)
        else:
            parts.prism_walls(accent_key, poly, top - 0.35, top + 0.55)
            parts.cap('roof', poly, top + 0.55)

    if all_x:
        min_x, max_x, min_z, max_z = min(all_x), max(all_x), min(all_z), max(all_z)
        span_x, span_z = max_x - min_x, max_z - min_z
        top = max(p['height'] for p in spec['parts']) * BODY_SHARE.get(style, 1.0)
        mid_x, mid_z = (min_x + max_x) / 2, (min_z + max_z) / 2
        accent = spec['parts'][0]['accentColor']
        material_for(f'accent{accent:06x}', accent)

        if style == 'townhall':
            parts.box(f'accent{accent:06x}', mid_x, top + 6, mid_z, 6, 12, 6)
            parts.pyramid('roof', mid_x, top + 12, mid_z, 7, 7, 6)
        elif style == 'basilica':
            # Twin front towers at the two ends of the long axis, and a central crossing drum.
            along_x = span_x >= span_z
            for sign in (-1, 1):
                tx = mid_x + sign * (span_x * 0.38 if along_x else 0)
                tz = mid_z + sign * (0 if along_x else span_z * 0.38)
                parts.box(f'wall{spec["parts"][0]["color"]:06x}', tx, top + 7, tz, 8, 14, 8)
                parts.pyramid('roof', tx, top + 14, tz, 8.6, 8.6, 12)
            parts.box(f'accent{accent:06x}', mid_x, top + 2.5, mid_z, 10, 5, 10)
            parts.pyramid('roof', mid_x, top + 5, mid_z, 11, 11, 7)
        elif style == 'church':
            tx = mid_x
            tz = min_z + 6 if span_z > span_x else mid_z
            parts.box(f'accent{accent:06x}', tx, top + 6, tz, 7, 12, 7)
            parts.pyramid('roof', tx, top + 12, tz, 7.6, 7.6, 14)
        elif style == 'hospital':
            parts.box(f'accent{accent:06x}', mid_x, top + 1.4, mid_z, 12, 2.2, 3.4)
            parts.box(f'accent{accent:06x}', mid_x, top + 1.4, mid_z, 3.4, 2.2, 12)
        elif style == 'stadium':
            # Long barrel-ish roof: a triangular prism along the longer axis.
            along_x = span_x >= span_z
            length = span_x if along_x else span_z
            width = span_z if along_x else span_x
            verts = []
            for t in (0, 1):
                a = -length / 2 + t * length
                if along_x:
                    verts += [(mid_x + a, top, mid_z - width / 2), (mid_x + a, top, mid_z + width / 2), (mid_x + a, top + width * 0.28, mid_z)]
                else:
                    verts += [(mid_x - width / 2, top, mid_z + a), (mid_x + width / 2, top, mid_z + a), (mid_x, top + width * 0.28, mid_z + a)]
            parts.add('roof', verts, [[0, 1, 2], [3, 5, 4], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]])
        elif style == 'police':
            parts.box(f'accent{accent:06x}', max_x - 2, top + 5, max_z - 2, 0.3, 10, 0.3)
        elif style == 'train_station':
            parts.box(f'accent{accent:06x}', mid_x, top * 0.35 + 0.5, mid_z, span_x * 1.12, 0.6, span_z * 1.12)

    if parts.groups:
        parts.write(spec['id'], root)
    return root


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    with open(SPECS, encoding='utf-8') as fh:
        data = json.load(fh)
    for spec in data['landmarks']:
        add_landmark(spec)
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.normpath(GLB),
        export_format='GLB',
        export_apply=True,
        export_yup=True,
        export_materials='EXPORT',
        export_animations=False,
        export_skins=False,
        export_morph=False,
    )
    print(f'wrote {os.path.normpath(GLB)}')


if __name__ == '__main__':
    main()
