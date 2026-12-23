"""Modelling helpers for build_powers.py: small, chunky, toy-like parts with baked shade.

Everything is authored in the game's axes: X right, Y up, Z back, metres. Colours come from COLOURS
and end up in the vertices, so a finished piece has at most four materials, which the game supplies:

  Solid  painted surfaces with ambient occlusion baked in
  Metal  chrome, gold and copper
  Glow   lamps and neon, unlit
  Glass  see-through
"""

import math
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import carkit
from carkit import Vehicle, lerp, occlusion, rotate, srgb_to_linear, to_blender, to_game

FINISHES = ('Solid', 'Metal', 'Glow', 'Glass')

COLOURS = {  # name: (sRGB, finish)
    'Taxi': (0xFFC400, 'Solid'), 'Yellow': (0xFFD43B, 'Solid'), 'Orange': (0xFF7A1A, 'Solid'),
    'Rust': (0xC5521C, 'Solid'), 'Red': (0xDB2A2F, 'Solid'), 'DarkRed': (0x8C171C, 'Solid'),
    'Pink': (0xF7A3B7, 'Solid'), 'HotPink': (0xF0508F, 'Solid'), 'Rose': (0xDF7590, 'Solid'),
    'Purple': (0x8045CC, 'Solid'), 'DarkPurple': (0x40206E, 'Solid'), 'Blue': (0x2A6FDB, 'Solid'),
    'Navy': (0x17356E, 'Solid'), 'Sky': (0x62BDF2, 'Solid'), 'Ice': (0xC9ECFA, 'Solid'),
    'Teal': (0x1FA99C, 'Solid'), 'Green': (0x41A84A, 'Solid'), 'DarkGreen': (0x1E6634, 'Solid'),
    'Lime': (0x9FD63C, 'Solid'), 'Ivory': (0xF6EFDD, 'Solid'), 'Bone': (0xE3D3B0, 'Solid'),
    'Snow': (0xF6F8F9, 'Solid'), 'Silver': (0xC2C8CE, 'Solid'), 'Grey': (0x8A9199, 'Solid'),
    'DarkGrey': (0x4B525A, 'Solid'), 'Coal': (0x24272B, 'Solid'), 'Ink': (0x121417, 'Solid'),
    'Gum': (0x1C1E21, 'Solid'), 'Wood': (0xB27B45, 'Solid'), 'DarkWood': (0x74492A, 'Solid'),
    'Leather': (0x8A4F2A, 'Solid'), 'Straw': (0xE6C67A, 'Solid'), 'Flesh': (0xF2C09A, 'Solid'),
    'Fur': (0xD9914A, 'Solid'), 'Wolf': (0x7D858E, 'Solid'), 'Brick': (0xB9492F, 'Solid'),
    'Stone': (0x868B8F, 'Solid'), 'Paper': (0xF1EBD9, 'Solid'), 'Coffee': (0x5A3119, 'Solid'),
    'Chrome': (0xF4F8FC, 'Metal'), 'Iron': (0xA9B1B9, 'Metal'), 'GunMetal': (0x646B74, 'Metal'),
    'Gold': (0xFFCB3A, 'Metal'), 'OldGold': (0xD59B22, 'Metal'), 'Brass': (0xE5B552, 'Metal'),
    'Copper': (0xEB8E58, 'Metal'), 'BlueMetal': (0x4B86F0, 'Metal'), 'RedMetal': (0xEA3B3B, 'Metal'),
    'PurpleMetal': (0xA36BFF, 'Metal'),
    'GlowWhite': (0xFFFFFF, 'Glow'), 'GlowYellow': (0xFFE45C, 'Glow'), 'GlowAmber': (0xFFB12B, 'Glow'),
    'GlowOrange': (0xFF7726, 'Glow'), 'GlowRed': (0xFF2B2B, 'Glow'), 'GlowPink': (0xFF4DB4, 'Glow'),
    'GlowPurple': (0xB565FF, 'Glow'), 'GlowBlue': (0x3F86FF, 'Glow'), 'GlowCyan': (0x45F0FF, 'Glow'),
    'GlowGreen': (0x58FF7E, 'Glow'),
    'Clear': (0xE6F5FF, 'Glass'), 'Azure': (0x6FC4FF, 'Glass'), 'Amberglass': (0xFFC45E, 'Glass'),
    'Greenglass': (0x8CF0A8, 'Glass'), 'Redglass': (0xFF6E6E, 'Glass'),
}

# How the .blend and the card pictures show the finishes: (roughness, metallic, transmission, emission)
LOOKS = {'Solid': (0.45, 0, 0, 0), 'Metal': (0.16, 1, 0, 0), 'Glow': (0.4, 0, 0, 2.2), 'Glass': (0.03, 0, 0.92, 0)}

carkit.PALETTE.update({name: (colour, *LOOKS[finish][:2]) for name, (colour, finish) in COLOURS.items()})
carkit.MAT_INDEX.update({name: i for i, name in enumerate(carkit.PALETTE)})

RAINBOW = ('Red', 'Orange', 'Yellow', 'Green', 'Blue', 'Purple')

# Multiplies the segments of everything round. The game gets 1; the card pictures are made with more.
detail = 1.0


def fine(segs):
    return max(3, round(segs * detail))


@contextmanager
def coarse(factor):
    """Fewer segments for small things that nobody sees from close by."""
    global detail
    before = detail
    detail = before * factor
    yield
    detail = before


def finish_material(name):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes['Principled BSDF']
    roughness, metallic, transmission, emission = LOOKS[name]
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Transmission Weight'].default_value = transmission
    bsdf.inputs['Emission Strength'].default_value = emission
    colour = nodes.new('ShaderNodeVertexColor')
    colour.layer_name = 'Color'
    links.new(colour.outputs['Color'], bsdf.inputs['Base Color'])
    if emission:
        links.new(colour.outputs['Color'], bsdf.inputs['Emission Color'])
    return mat


def disc(radius, segs=24, x=0.0, y=0.0, start=0.0):
    segs = fine(segs)
    return [(x + radius * math.cos(start + 2 * math.pi * i / segs), y + radius * math.sin(start + 2 * math.pi * i / segs))
            for i in range(segs)]


def star(points, outer, inner, turn=90.0):
    a0 = math.radians(turn)
    return [((outer if i % 2 == 0 else inner) * math.cos(a0 + math.pi * i / points),
             (outer if i % 2 == 0 else inner) * math.sin(a0 + math.pi * i / points)) for i in range(2 * points)]


def rounded(w, h, r, steps=4):
    """Outline of a rounded rectangle centred on the origin."""
    steps = fine(steps)
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def arc(radius, a0, a1, steps=8, x=0.0, y=0.0):
    steps = fine(steps)
    return [(x + radius * math.cos(math.radians(lerp(a0, a1, i / steps))), y + radius * math.sin(math.radians(lerp(a0, a1, i / steps))))
            for i in range(steps + 1)]


def swell(points, by):
    """Pushes the points of a shape out from its middle by a hair, so that no two shapes share a surface and flicker."""
    middle = sum(points, Vector()) / max(1, len(points))
    return [Vector([c + math.copysign(by, c - m) for c, m in zip(p, middle)]) for p in points]


class Part(Vehicle):
    """One piece of a power. Shapes are added one by one; done() bakes them into a single object."""

    # The taxi's bodywork, loaded from vehicles.blend, for everything that has to lie on it
    taxi = None

    def __init__(self, name):
        super().__init__(name)
        if Part.taxi:
            self.surfaces['taxi'] = Part.taxi

    # -- moving what has been added ----------------------------------------------------------------

    @contextmanager
    def at(self, pos=(0, 0, 0), rot=None, scale=1.0):
        """Everything added inside is scaled, turned and then moved."""
        start = len(self.parts)
        yield
        s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
        for obj in self.parts[start:]:
            for v in obj.data.vertices:
                p = to_game(v.co)
                p = rotate((p.x * s[0], p.y * s[1], p.z * s[2]), rot)
                v.co = to_blender((p[0] + pos[0], p[1] + pos[1], p[2] + pos[2]))
            if s[0] * s[1] * s[2] < 0:
                obj.data.flip_normals()

    @contextmanager
    def both_sides(self):
        """Everything added inside also appears mirrored on the other side of the car."""
        start = len(self.parts)
        yield
        for obj in self.parts[start:]:
            mesh = obj.data.copy()
            for v in mesh.vertices:
                v.co.x = -v.co.x
            mesh.flip_normals()
            copy = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(copy)
            self.parts.append(copy)

    # -- shapes ------------------------------------------------------------------------------------

    def box(self, centre, size, mat, bevel=0.01, segs=1, taper=(1, 1), shift=(0, 0), rot=None, angle=None, mirror=False):
        """Bevelled edges stay soft, so that they catch the light."""
        return super().box(centre, size, mat, bevel, segs, taper, shift, rot, angle or (50 if bevel else 30), mirror)

    def ball(self, centre, size, mat, segs=12, rings=8, rot=None, top=1.0, bottom=-1.0, angle=60):
        """Ellipsoid. top and bottom (1 to -1) cut it flat, for domes and bowls."""
        rx, ry, rz = size if isinstance(size, (tuple, list)) else (size,) * 3
        segs, rings = fine(segs), fine(rings)
        t0, t1 = math.acos(max(-1, min(1, top))), math.acos(max(-1, min(1, bottom)))
        profile = [(math.sin(lerp(t0, t1, i / rings)), math.cos(lerp(t0, t1, i / rings))) for i in range(rings + 1)]
        if top < 1:
            profile.insert(0, (0, profile[0][1]))
        if bottom > -1:
            profile.append((0, profile[-1][1]))
        with self.at(centre, rot, (rx, ry, rz)):
            obj = self.raw_lathe(profile, mat, 'y', segs, angle)
        return obj

    def raw_lathe(self, profile, mats, axis, segs, angle=35, centre=(0, 0, 0)):
        return super().lathe(profile, mats, centre=centre, axis=axis, segs=segs, angle=angle)

    def lathe(self, profile, mats, centre=(0, 0, 0), axis='y', segs=16, angle=35):
        return self.raw_lathe(profile, mats, axis, fine(segs), angle, centre)

    def cylinder(self, centre, radius, length, mat, axis='y', segs=14, angle=40, bevel=0.0):
        h = length / 2
        if bevel:
            profile = [(0, -h), (radius - bevel, -h), (radius, -h + bevel), (radius, h - bevel), (radius - bevel, h), (0, h)]
        else:
            profile = [(0, -h), (radius, -h), (radius, h), (0, h)]
        return self.raw_lathe(profile, mat, axis, fine(segs), angle, centre)

    def cone(self, centre, r0, r1, length, mat, axis='y', segs=14):
        h = length / 2
        return self.raw_lathe([(0, -h), (r0, -h), (r1, h), (0, h)], mat, axis, fine(segs), 40, centre)

    def limb(self, points, radii, mat, segs=8, steps=1, ends=True):
        """Tube through points with a radius at each one and rounded ends. steps > 1 bends it smoothly."""
        pts = [Vector(p) for p in points]
        radii = list(radii) if isinstance(radii, (tuple, list)) else [radii] * len(pts)
        if steps > 1 and len(pts) > 2:
            pts, radii = self.smooth_path(pts, radii, fine(steps))
        if ends:
            for at_start in (True, False):
                a, b = (pts[0], pts[1]) if at_start else (pts[-1], pts[-2])
                r = radii[0] if at_start else radii[-1]
                d = (a - b).normalized()
                caps = [(a + d * r * 0.7, r * 0.71), (a + d * r * 0.98, r * 0.2)]
                for p, q in caps:
                    if at_start:
                        pts.insert(0, p), radii.insert(0, q)
                    else:
                        pts.append(p), radii.append(q)
        segs = fine(segs)
        verts, faces = [], []
        # Carry one normal along the path, so that the tube never twists
        d = (pts[1] - pts[0]).normalized()
        side = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized()
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = (side - d * side.dot(d)).normalized()
            up = d.cross(side)
            for k in range(segs):
                t = 2 * math.pi * k / segs
                verts.append(tuple(p + (side * math.cos(t) + up * math.sin(t)) * radii[i]))
        for i in range(len(pts) - 1):
            for k in range(segs):
                q = (k + 1) % segs
                faces.append([i * segs + k, i * segs + q, (i + 1) * segs + q, (i + 1) * segs + k])
        faces += [list(range(segs)), [len(verts) - segs + k for k in range(segs)]]
        return self.add(verts, faces, mat, angle=50, fix_normals=True)

    @staticmethod
    def smooth_path(pts, radii, steps):
        ext = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
        out, widths = [], []
        for i in range(1, len(pts)):
            p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
            for k in range(steps):
                t = k / steps
                out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                  + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
                widths.append(lerp(radii[i - 1], radii[i], t))
        return out + [pts[-1]], widths + [radii[-1]]

    def torus(self, centre, radius, tube, mat, axis='y', segs=20, sides=8, a0=0.0, a1=360.0, squash=1.0):
        """Ring, or a bow when it doesn't go all the way round. mat can be a list that repeats round the ring."""
        segs, sides = fine(segs), fine(sides)
        whole = a1 - a0 >= 360
        verts, faces, mats = [], [], []
        count = segs if whole else segs + 1
        for i in range(count):
            a = math.radians(lerp(a0, a1, i / segs))
            for k in range(sides):
                b = 2 * math.pi * k / sides
                r = radius + tube * math.cos(b)
                verts.append(carkit.axis_point(r * math.cos(a), r * math.sin(a), tube * squash * math.sin(b), axis, centre))
        for i in range(segs):
            j = (i + 1) % count
            for k in range(sides):
                q = (k + 1) % sides
                faces.append([i * sides + k, j * sides + k, j * sides + q, i * sides + q])
                mats.append(mat if isinstance(mat, str) else mat[int(i * len(mat) / segs) % len(mat)])
        if not whole:
            for i in (0, count - 1):
                faces.append([i * sides + k for k in range(sides)])
                mats.append(mat if isinstance(mat, str) else mat[0])
        return self.add(verts, faces, mats, angle=60, fix_normals=True)

    def extrude(self, outline, depth, mat, centre=(0, 0, 0), rot=None, bevel=0.0, scale=1.0, angle=None, back=None):
        """Turns a flat outline [(x, y), ...] into a plate that faces +Z, `depth` thick, centred."""
        n = len(outline)
        h = depth / 2
        verts = [(x, y, h) for x, y in outline] + [(x, y, -h) for x, y in outline]
        faces = [list(range(n)), list(range(n, 2 * n))]
        faces += [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
        mats = [mat, back or mat] + [back or mat] * n
        with self.at(centre, rot, scale):
            obj = self.add(verts, faces, mats, angle=angle or (50 if bevel else 35), fix_normals=True)
            if bevel > 0:
                bm = bmesh.new()
                bm.from_mesh(obj.data)
                edges = [e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6]
                bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect='EDGES', material=-1)
                bm.to_mesh(obj.data)
                bm.free()
        return obj

    def letters(self, string, height, depth, mat, centre=(0, 0, 0), rot=None, bold=0.03, spacing=1.0, resolution=1, angle=30):
        """Raised lettering that reads from +Z, with capitals `height` tall, centred on `centre`.
        bold is how much thicker the strokes get, as a share of the height."""
        font = bpy.data.curves.new('text', 'FONT')
        font.body = string
        font.align_x, font.align_y = 'CENTER', 'CENTER'
        font.size = height * 1.4
        font.offset = bold * height
        font.space_character = spacing
        font.extrude = depth / 2
        font.resolution_u = max(1, round(resolution * detail))
        obj = bpy.data.objects.new('text', font)
        bpy.context.scene.collection.objects.link(obj)
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ys = [v.co.y for v in mesh.vertices]
        mid = (min(ys) + max(ys)) / 2
        with self.at(centre, rot):
            out = self.add([(v.co.x, v.co.y - mid, v.co.z) for v in mesh.vertices],
                           [list(p.vertices) for p in mesh.polygons], mat, angle=angle, fix_normals=True)
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)
        bpy.data.curves.remove(font)
        return out

    def spring(self, base, top, radius, wire, turns, mat, per_turn=9, segs=5):
        """Coil from base to top (both on the Y axis of the piece)."""
        n = fine(round(turns * per_turn))
        pts = []
        for i in range(n + 1):
            a = 2 * math.pi * turns * i / n
            pts.append((base[0] + radius * math.cos(a), lerp(base[1], top[1], i / n), base[2] + radius * math.sin(a)))
        return self.limb(pts, wire, mat, segs=segs, ends=False)

    def fuse(self, shapes, mat, voxel=0.018, smooth=8, tris=400, angle=80):
        """Melts plain shapes, added by the given function, into one soft skin."""
        start = len(self.parts)
        shapes()
        verts, faces = [], []
        for obj in self.parts[start:]:
            base = len(verts)
            verts += [v.co.copy() for v in obj.data.vertices]
            faces += [[base + i for i in p.vertices] for p in obj.data.polygons]
            old = obj.data
            bpy.data.objects.remove(obj)
            bpy.data.meshes.remove(old)
        del self.parts[start:]
        mesh = bpy.data.meshes.new('fused')
        mesh.from_pydata(verts, [], faces)
        obj = bpy.data.objects.new('fused', mesh)
        bpy.context.scene.collection.objects.link(obj)
        remesh = obj.modifiers.new('remesh', 'REMESH')
        remesh.mode, remesh.voxel_size, remesh.adaptivity = 'VOXEL', voxel, 0
        relax = obj.modifiers.new('smooth', 'SMOOTH')
        relax.factor, relax.iterations = 0.5, smooth
        thin = obj.modifiers.new('decimate', 'DECIMATE')
        full = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        full.calc_loop_triangles()
        thin.ratio = min(1.0, tris * detail * detail / max(1, len(full.loop_triangles)))
        bpy.data.meshes.remove(full)
        soft = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        out = self.add([to_game(v.co) for v in soft.vertices], [list(p.vertices) for p in soft.polygons], mat, angle=angle)
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)
        bpy.data.meshes.remove(soft)
        return out

    def strip(self, a, b, width, direction, mat, off=0.01, nu=8, nv=1):
        """Sticks a band from a to b onto the taxi, seen along `direction`."""
        a, b, d = Vector(a), Vector(b), Vector(direction).normalized()
        across = d.cross(b - a).normalized() * (width / 2)
        self.patch('taxi', [a - across, b - across, b + across, a + across], direction, mat, off=off, nu=nu, nv=nv,
                   mirror=False, angle=50)

    # -- bake --------------------------------------------------------------------------------------

    def done(self, pivot=(0, 0, 0), shade=0.62, reach=0.3, samples=20, parent=None, blocked_by=()):
        """Bakes the piece. pivot is the point it stands on or turns around; it becomes its origin."""
        verts, faces, names, sharp = [], [], [], []
        for k, obj in enumerate(self.parts):
            mesh = obj.data
            mesh.set_sharp_from_angle(angle=math.radians(mesh['angle']))
            flags = mesh.attributes.get('sharp_edge')
            base = len(verts)
            verts += swell([v.co for v in mesh.vertices], (k % 7) * 4e-5)
            if flags:
                sharp += [(base + e.vertices[0], base + e.vertices[1]) for e in mesh.edges if flags.data[e.index].value]
            for poly in mesh.polygons:
                faces.append([base + i for i in poly.vertices])
                names.append(mesh.materials[poly.material_index].name)
        used = [f for f in FINISHES if any(COLOURS[n][1] == f for n in set(names))]
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(verts, [], faces)
        mesh.polygons.foreach_set('material_index', [used.index(COLOURS[n][1]) for n in names])
        for f in used:
            mesh.materials.append(finish_material(f))
        mesh.shade_smooth()
        attr = mesh.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
        lookup = {tuple(sorted(e.vertices)): e.index for e in mesh.edges}
        for pair in sharp:
            attr.data[lookup[tuple(sorted(pair))]].value = True
        mesh = flat_faces(mesh)

        # Glass and lamps let light through, so only opaque surfaces throw shade
        solid = [f for f, n in zip(faces, names) if COLOURS[n][1] in ('Solid', 'Metal')]
        shaders = [(verts, solid)] + [([v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons]) for o in blocked_by]
        all_verts, all_faces = [], []
        for vs, fs in shaders:
            base = len(all_verts)
            all_verts += vs
            all_faces += [[base + i for i in f] for f in fs]
        bvh = BVHTree.FromPolygons(all_verts, all_faces) if all_faces else None
        layer = mesh.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
        mesh.color_attributes.active_color = layer
        normals = [n.vector.copy() for n in mesh.corner_normals]
        cache = {}
        for poly, name in zip(mesh.polygons, names):
            colour, finish = COLOURS[name]
            rgb = srgb_to_linear(colour)
            for li, vi in zip(poly.loop_indices, poly.vertices):
                ao = 1.0
                if bvh and finish in ('Solid', 'Metal'):
                    n = normals[li]
                    key = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                    if key not in cache:
                        cache[key] = occlusion(bvh, verts[vi], n, False, samples, reach)
                    ao = lerp(1, cache[key], shade)
                layer.data[li].color = (rgb[0] * ao, rgb[1] * ao, rgb[2] * ao, 1)

        for obj in self.parts:
            old = obj.data
            bpy.data.objects.remove(obj)
            bpy.data.meshes.remove(old)
        self.parts = []
        mesh.transform(Matrix.Translation(-to_blender(pivot)))
        out = bpy.data.objects.new(self.name, mesh)
        out.location = to_blender(pivot)
        bpy.context.scene.collection.objects.link(out)
        if parent:
            out.parent = parent
        return out


def flat_faces(mesh):
    """Lets large faces decide the normals at their corners: they look flat, and only bevels bend the light."""
    obj = bpy.data.objects.new('normals', mesh)
    bpy.context.scene.collection.objects.link(obj)
    weigh = obj.modifiers.new('weigh', 'WEIGHTED_NORMAL')
    weigh.mode, weigh.keep_sharp = 'FACE_AREA', True
    out = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    name = mesh.name
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    out.name = name
    return out


def load_taxi(path):
    """Reads the taxi's bodywork from vehicles.blend, so that parts can be laid onto it."""
    with bpy.data.libraries.load(path) as (source, target):
        target.objects = ['taxi']
    taxi = target.objects[0]
    verts = [to_game(v.co) for v in taxi.data.vertices]
    Part.taxi = BVHTree.FromPolygons(verts, [list(p.vertices) for p in taxi.data.polygons])
    return taxi
