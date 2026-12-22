"""Street furniture, trees and sculptures for build_main_square.py.

Every function models one thing standing on the ground at the origin, in the game's axes (X right,
Y up, Z back) and in metres, and returns a single object with baked ambient occlusion. Things that
stand in a row are long in X. Sizes and shapes follow Street View and photos of the real square.
"""

import math
import random

import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import carkit
from carkit import Vehicle, lerp, to_blender, to_game

# name: (sRGB hex, roughness, metallic), added to the palette of the shared kit
COLOURS = {
    'Iron': (0x1D2022, 0.5, 0.3),
    'IronLight': (0x2E3336, 0.5, 0.3),
    'Slat': (0x5F4535, 0.7, 0.0),
    'SlatDark': (0x4C362A, 0.7, 0.0),
    'Concrete': (0xADA79C, 0.95, 0.0),
    'ConcreteLight': (0xC4BEB2, 0.95, 0.0),
    'Soil': (0x3B2D22, 1.0, 0.0),
    'Bark': (0x6E5C4B, 0.95, 0.0),
    'BarkDark': (0x514236, 0.95, 0.0),
    'Spruce': (0x3E6358, 0.9, 0.0),
    'SpruceTip': (0x6F9186, 0.9, 0.0),
    'Juniper': (0x466B30, 0.9, 0.0),
    'JuniperTip': (0x708F45, 0.9, 0.0),
    'Canvas': (0xF3EFE6, 0.9, 0.0),
    'CanvasRed': (0xC0262B, 0.9, 0.0),
    'CanvasTeal': (0x1F8E86, 0.9, 0.0),
    'Wood': (0xA9774A, 0.8, 0.0),
    'WoodDark': (0x6E4A33, 0.8, 0.0),
    'Terracotta': (0xB5623D, 0.9, 0.0),
    'Bronze': (0x4F3D2E, 0.4, 0.7),
    'BronzeWorn': (0x86643F, 0.35, 0.7),
    'Rock': (0x6B6258, 0.95, 0.0),
    'Stone': (0xDCD8CD, 0.9, 0.0),
    'StoneShade': (0xBDB8AB, 0.9, 0.0),
    'Granite': (0x8E8B86, 0.9, 0.0),
    'Cobble1': (0x7D7A76, 0.95, 0.0),
    'Cobble2': (0x94918B, 0.95, 0.0),
    'Cobble3': (0xA5A19A, 0.95, 0.0),
    'Cobble4': (0x88827A, 0.95, 0.0),
    'GraniteDark': (0x5E5C59, 0.9, 0.0),
    'Brass': (0xA98645, 0.35, 0.8),
    'Poster1': (0x2F6EA5, 0.8, 0.0),
    'Poster2': (0xE0A92C, 0.8, 0.0),
    'Poster3': (0xB13A46, 0.8, 0.0),
    'Poster4': (0x3F8A57, 0.8, 0.0),
    'Paper': (0xEFEBE0, 0.9, 0.0),
    'ChairRed': (0xA32C2A, 0.6, 0.0),
    'ChairWhite': (0xE9E7E1, 0.6, 0.0),
    'Skin': (0xE2B391, 0.8, 0.0),
    'ClothBlue': (0x3D6A9C, 0.9, 0.0),
    'ClothWine': (0x9A3348, 0.9, 0.0),
    'ClothMustard': (0xD9A441, 0.9, 0.0),
    'ClothGreen': (0x4E7D57, 0.9, 0.0),
    'ClothGrey': (0xB9BDC2, 0.9, 0.0),
    'Jeans': (0x35507A, 0.9, 0.0),
    'Trousers': (0x34373D, 0.9, 0.0),
    'Khaki': (0x9C8A64, 0.9, 0.0),
    'HairDark': (0x33241B, 0.9, 0.0),
    'HairFair': (0xC59A58, 0.9, 0.0),
    'HairGrey': (0xC9C7C2, 0.9, 0.0),
    # Lit or textured by the game
    'Globe': (0xF7F1E3, 0.3, 0.0),
    'Leaves': (0xFFFFFF, 0.9, 0.0),
    'Water': (0xFFFFFF, 0.1, 0.0),
    'Spray': (0xFFFFFF, 0.6, 0.0),
}
carkit.PALETTE.update(COLOURS)
carkit.MAT_INDEX.update({name: i for i, name in enumerate(carkit.PALETTE)})


def finish(v, own=(), ao=0.65, samples=40, ground=True):
    return v.bake(own_materials=own, ao_strength=ao, samples=samples, ground=ground)


def ball(v, centre, radius, mat, segs=12, rings=8, squash=1.0, angle=60):
    profile = [(radius * math.sin(math.pi * i / rings), -radius * squash * math.cos(math.pi * i / rings))
               for i in range(rings + 1)]
    profile[0] = (0, profile[0][1])
    profile[-1] = (0, profile[-1][1])
    return v.lathe(profile, mat, centre=centre, axis='y', segs=segs, angle=angle)


def skin(v, nodes, edges, mat, root=0, keep=1.0, angle=70):
    """Organic body grown around a stick figure: nodes are (x, y, z, radius[, radius across])."""
    mesh = bpy.data.meshes.new('skin')
    mesh.from_pydata([to_blender(n[:3]) for n in nodes], edges, [])
    obj = bpy.data.objects.new('skin', mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.modifiers.new('skin', 'SKIN').use_smooth_shade = True
    layer = mesh.skin_vertices[0].data
    for item, n in zip(layer, nodes):
        # Smoothing rounds the square sections off, which costs about a fifth of their width
        item.radius = (n[3] * 1.22, n[-1] * 1.22)
    layer[root].use_root = True
    smooth = obj.modifiers.new('smooth', 'SUBSURF')
    smooth.levels = smooth.render_levels = 1
    if keep < 1:
        obj.modifiers.new('thin', 'DECIMATE').ratio = keep
    dg = bpy.context.evaluated_depsgraph_get()
    grown = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    part = v.add([to_game(p.co) for p in grown.vertices], [list(p.vertices) for p in grown.polygons], mat, angle=angle,
                 fix_normals=True)
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(grown)
    return part


def attach(part, points, depth=0.01):
    """Moves a chain of points so that its first one sits just inside the surface of a part."""
    bvh = BVHTree.FromPolygons([to_game(p.co) for p in part.data.vertices], [list(p.vertices) for p in part.data.polygons])
    hit, normal, _, _ = bvh.find_nearest(Vector(points[0]))
    shift = hit - normal * depth - Vector(points[0])
    return [tuple(Vector(p) + shift) for p in points]


def two_sided(v, verts, faces, mat, angle=20, back=None):
    """A sheet that shows from both sides, e.g. canvas."""
    v.add(verts, faces, mat, angle=angle)
    v.add(verts, [f[::-1] for f in faces], back or mat, angle=angle)


# -- lamps, benches, bins, planters --------------------------------------------------------------


def lamp(name='Lamp', arms=2):
    """Cast-iron lamp with white globes on scrolled arms; the arms reach across the row (Z)."""
    v = Vehicle(name)
    # Eight flat sides read as the fluting of the real casting
    v.lathe([(0.24, 0), (0.24, 0.07), (0.205, 0.1), (0.195, 0.4), (0.22, 0.43), (0.22, 0.48), (0.13, 0.66), (0.15, 0.82), (0.15, 0.87),
             (0.085, 1.0), (0.066, 1.5), (0.09, 1.53), (0.09, 1.58), (0.06, 1.62), (0.05, 2.95), (0.08, 3.0), (0.055, 3.1), (0.05, 3.42)],
            'Iron', axis='y', segs=8, angle=20)
    # Crown of leaves under the top globe
    v.lathe([(0.05, 3.42), (0.1, 3.5), (0.155, 3.62), (0, 3.6)], 'IronLight', axis='y', segs=7, angle=25)
    globes = []
    if arms == 2:
        ball(v, (0, 3.8, 0), 0.215, 'Globe', segs=10, rings=6)
        directions = [(0, 1), (0, -1)]
    else:
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        ball(v, (0, 3.68, 0), 0.07, 'Iron', segs=8, rings=5)
    for dx, dz in directions:
        def at(r, y):
            return (dx * r, y, dz * r)
        v.tube([at(0.04, 3.02), at(0.16, 2.93), at(0.31, 2.95), at(0.44, 3.06), at(0.49, 3.2)], 0.02, 'Iron', segs=4)
        v.tube([at(0.05, 3.32), at(0.17, 3.3), at(0.25, 3.2), at(0.22, 3.1), at(0.15, 3.12)], 0.014, 'Iron', segs=3)
        v.lathe([(0.02, -0.06), (0.05, -0.04), (0.1, 0.05), (0, 0.04)], 'IronLight', centre=at(0.49, 3.24), axis='y', segs=7)
        globes.append(at(0.49, 3.45))
    for centre in globes:
        ball(v, centre, 0.195, 'Globe', segs=10, rings=6)
    return finish(v, own=('Globe',))


def bench():
    """Double bench: a seat to each side of one shared backrest, on two cast-iron supports."""
    v = Vehicle('Bench')
    for i, z in enumerate((0.13, 0.27, 0.41)):
        for side in (1, -1):
            v.box((0, 0.44 + 0.006 * i, z * side), (2.0, 0.034, 0.118), 'Slat' if i % 2 else 'SlatDark', bevel=0)
    for y in (0.64, 0.83):
        v.box((0, y, 0), (2.0, 0.125, 0.036), 'Slat', bevel=0)
    for x in (0.72, -0.72):
        v.lathe([(0.09, 0.0), (0.09, 0.03), (0.04, 0.08), (0.055, 0.26), (0.03, 0.4), (0.028, 0.93), (0.045, 0.95), (0, 0.96)], 'Iron',
                centre=(x, 0, 0), axis='y', segs=6)
        ball(v, (x, 0.99, 0), 0.04, 'Iron', segs=6, rings=4)
        for side in (1, -1):
            v.tube([(x, 0.03, 0.44 * side), (x, 0.09, 0.4 * side), (x, 0.2, 0.22 * side), (x, 0.24, 0.04 * side)],
                   0.022, 'Iron', segs=3)
            v.tube([(x, 0.26, 0.03 * side), (x, 0.33, 0.2 * side), (x, 0.405, 0.46 * side)], 0.02, 'Iron', segs=3)
        v.box((x, 0.413, 0), (0.045, 0.024, 0.92), 'Iron', bevel=0)
    return finish(v)


def bin_():
    """Black litter bin hanging on a side post with a ball on top."""
    v = Vehicle('Bin')
    v.lathe([(0.085, 0), (0.085, 0.03), (0.036, 0.07), (0.028, 0.98), (0.045, 1.0), (0, 1.01)], 'Iron', centre=(-0.19, 0, 0), axis='y',
            segs=6)
    ball(v, (-0.19, 1.045, 0), 0.042, 'Iron', segs=6, rings=4)
    v.lathe([(0, 0.4), (0.15, 0.4), (0.165, 0.43), (0.165, 0.86), (0.182, 0.87), (0.182, 0.9), (0.15, 0.9), (0.14, 0.72), (0, 0.72)],
            'IronLight', centre=(0.04, 0, 0), axis='y', segs=12)
    for y in (0.5, 0.8):
        v.box((-0.15, y, 0), (0.12, 0.03, 0.03), 'Iron', bevel=0)
    return finish(v)


def pot(v, radius, height, mat='Concrete', rim='ConcreteLight', segs=16):
    v.lathe([(radius * 0.88, 0), (radius, height - 0.05), (radius, height), (radius * 0.86, height), (radius * 0.84, height - 0.09),
             (0, height - 0.06)], [mat, rim, rim, rim, 'Soil'], axis='y', segs=segs, angle=30)


def spruce(v, base, height, radius, tiers=5, segs=8, rng=None):
    """Small conifer: jagged skirts of needles, paler at the tips."""
    rng = rng or random.Random(5)
    for t in range(tiers):
        f = t / tiers
        y0 = base + height * f * 0.86
        r = radius * (1 - f) ** 0.85 + 0.03
        top = y0 + height * (0.42 - 0.12 * f)
        verts, faces, mats = [(0, min(top, base + height), 0)], [], []
        for ring, (rr, dy) in enumerate(((0.55, 0.5), (1.0, 0.0))):
            for i in range(segs * 2):
                a = math.pi * i / segs + t * 0.7
                jag = (1 if i % 2 else 0.74) * rng.uniform(0.9, 1.08) if ring else 1
                y = lerp(y0, verts[0][1], dy) - (0.05 * height * (i % 2) if ring else 0)
                verts.append((r * rr * jag * math.cos(a), y, r * rr * jag * math.sin(a)))
        n = segs * 2
        for i in range(n):
            k = (i + 1) % n
            faces += [[0, 1 + k, 1 + i], [1 + i, 1 + k, 1 + n + k, 1 + n + i]]
            mats += ['Spruce', 'SpruceTip']
        v.add(verts, faces, mats, angle=25)


def planter_spruce():
    v = Vehicle('PlanterSpruce')
    pot(v, 0.56, 0.72)
    v.lathe([(0.035, 0.6), (0.03, 0.9)], 'BarkDark', axis='y', segs=6)
    spruce(v, 0.72, 0.85, 0.34)
    return finish(v)


def tuft(v, at, tilt, turn, height, radius, mats, segs=5, rng=None):
    """Spiky clump of needles leaning over by `tilt`."""
    rng = rng or random.Random(1)
    lean = Matrix.Rotation(turn, 3, 'Y') @ Matrix.Rotation(tilt, 3, 'X')
    for t, (y0, y1, r) in enumerate(((0, 0.62, 1.0), (0.34, 1.0, 0.62))):
        verts = [(0, height * y1, 0)]
        for i in range(segs * 2):
            a = math.pi * i / segs + t * 0.4
            k = radius * r * (rng.uniform(0.95, 1.2) if i % 2 else 0.5)
            verts.append((k * math.cos(a), height * (y0 + (0.0 if i % 2 else 0.12)), k * math.sin(a)))
        faces = [[0, 1 + (i + 1) % (segs * 2), 1 + i] for i in range(segs * 2)]
        v.add([tuple(Vector(at) + lean @ Vector(p)) for p in verts], faces, mats[t], angle=20)


def planter_juniper():
    """The planters on ul. Jana Pawła II hold low junipers that hang over the rim."""
    v = Vehicle('PlanterJuniper')
    pot(v, 0.56, 0.72)
    rng = random.Random(11)
    for i in range(11):
        a = math.tau * i / 11 + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.2, 0.34)
        tuft(v, (r * math.sin(a), 0.67, r * math.cos(a)), rng.uniform(0.95, 1.35), a, rng.uniform(0.3, 0.42), 0.17,
             ('Juniper', 'JuniperTip'), rng=rng)
    for i in range(5):
        a = math.tau * i / 5 + 0.3
        r = rng.uniform(0.05, 0.18)
        tuft(v, (r * math.sin(a), 0.68, r * math.cos(a)), rng.uniform(0.3, 0.7), a, rng.uniform(0.26, 0.36), 0.17,
             ('Juniper', 'JuniperTip'), rng=rng)
    return finish(v)


def bollard():
    v = Vehicle('Bollard')
    v.lathe([(0, 0), (0.1, 0), (0.1, 0.05), (0.065, 0.09), (0.055, 0.62), (0.075, 0.65), (0.075, 0.69), (0.05, 0.72),
             (0.055, 0.8), (0.03, 0.87), (0, 0.88)], 'Iron', axis='y', segs=8, angle=25)
    return finish(v)


# -- trees ---------------------------------------------------------------------------------------


def crown(v, blobs, cards, card_size, rng, core='Leaves', detail=2):
    """Foliage: a lumpy solid core for body and shadow, dressed with leaf cards for the outline.

    blobs are (centre, radius) spheres. Core faces use the leafy left half of the texture, cards the
    cut-out right half. Vertex colours shade the underside and the inside of the crown.
    """
    import bmesh
    for centre, radius in blobs:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
        verts = []
        for vert in bm.verts:
            d = Vector(vert.co).normalized()
            lump = 1 + 0.16 * noise.noise(d * 2.3 + Vector(centre)) + 0.09 * noise.noise(d * 5.1 + Vector(centre))
            p = Vector(centre) + Vector((d.x, d.z * 0.92, d.y)) * radius * 0.77 * lump
            verts.append(tuple(p))
        faces = [[q.index for q in f.verts] for f in bm.faces]
        bm.free()
        uvs = []
        for f in faces:
            # Seen from the side it faces most, the blob spans the whole leafy half
            c = sum((Vector(verts[i]) for i in f), Vector()) / 3 - Vector(centre)
            ax = max(range(3), key=lambda k: abs(c[k]))
            u, w = [k for k in range(3) if k != ax]
            uvs.append([(0.25 + 0.2 * (verts[i][u] - centre[u]) / radius, 0.5 + 0.4 * (verts[i][w] - centre[w]) / radius)
                        for i in f])
        v.add(verts, faces, core, uvs=uvs, angle=180, fix_normals=True)
    total = sum(r * r for _, r in blobs)
    for centre, radius in blobs:
        for _ in range(round(cards * radius * radius / total)):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            if d.y < -0.75:
                continue
            p = Vector(centre) + Vector((d.x, d.y * 0.92, d.z)) * radius * rng.uniform(0.82, 1.02)
            # A card tilts between lying on the crown and standing out from it
            n = (d + Vector((rng.gauss(0, 0.5), rng.gauss(0, 0.5), rng.gauss(0, 0.5)))).normalized()
            t = n.orthogonal().normalized()
            t.rotate(Matrix.Rotation(rng.uniform(0, math.tau), 3, n))
            b = n.cross(t)
            s = card_size * rng.uniform(0.75, 1.25) / 2
            quad = [p - t * s - b * s, p + t * s - b * s, p + t * s + b * s, p - t * s + b * s]
            v.add([tuple(q) for q in quad], [[0, 1, 2, 3]], 'Leaves',
                  uvs=[[(0.53, 0.03), (0.97, 0.03), (0.97, 0.97), (0.53, 0.97)]], angle=180)


def shade_leaves(obj, centre, radius, bottom, top):
    """Rounds the leaf normals over the whole crown and darkens the shaded side of it."""
    mesh = obj.data
    leaf = [i for i, m in enumerate(mesh.materials) if m.name == 'Leaves'][0]
    layer = mesh.color_attributes['Color']
    normals = [n.vector.copy() for n in mesh.corner_normals]
    c = to_blender(centre)
    for poly in mesh.polygons:
        if poly.material_index != leaf:
            continue
        for li, vi in zip(poly.loop_indices, poly.vertices):
            p = mesh.vertices[vi].co
            out = (p - c)
            depth = min(1.0, out.length / radius)
            normals[li] = (out.normalized() + Vector((0, 0, 0.25))).normalized()
            height = min(1.0, max(0.0, (p.z - bottom) / (top - bottom)))
            wave = 0.08 * noise.noise(p * 1.3)
            light = lerp(0.5, 1.0, height ** 0.8) * lerp(0.62, 1.0, depth) + wave
            layer.data[li].color = (light * 0.97, light, light * 0.92, 1)
    mesh.normals_split_custom_set(normals)


def branch(v, points, r0, r1, mat='Bark', segs=6):
    pts = [Vector(p) for p in points]
    verts, faces = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        b = d.cross(a)
        r = lerp(r0, r1, i / (len(pts) - 1))
        for k in range(segs):
            t = math.tau * k / segs
            verts.append(tuple(p + (a * math.cos(t) + b * math.sin(t)) * r))
    for i in range(len(pts) - 1):
        for k in range(segs):
            q = (k + 1) % segs
            faces.append([i * segs + k, i * segs + q, (i + 1) * segs + q, (i + 1) * segs + k])
    v.add(verts, faces, mat, fix_normals=True, angle=60)


def tree_guard(v):
    """Black bars around the trunk that flare out at the top, standing in an iron grate."""
    for y, r in ((0.45, 0.24), (1.35, 0.27)):
        v.lathe([(r - 0.012, y), (r + 0.012, y), (r + 0.012, y + 0.035), (r - 0.012, y + 0.035), (r - 0.012, y)], 'Iron',
                axis='y', segs=10)
    for i in range(8):
        a = math.tau * i / 8
        ca, sa = math.cos(a), math.sin(a)
        v.tube([(0.24 * ca, 0, 0.24 * sa), (0.25 * ca, 0.9, 0.25 * sa), (0.27 * ca, 1.38, 0.27 * sa),
                (0.36 * ca, 1.62, 0.36 * sa)], 0.012, 'Iron', segs=3)
    v.lathe([(0.62, -0.04), (0.62, 0.012), (0.56, 0.018), (0.2, 0.018), (0.2, -0.02)], ['Iron', 'IronLight', 'Iron', 'Iron'],
            axis='y', segs=14)
    v.lathe([(0, 0.004), (0.22, 0.004)], 'Soil', axis='y', segs=10)


def tree(name='Tree', seed=3):
    """Young street tree with a round crown and a guard around its trunk."""
    v = Vehicle(name)
    rng = random.Random(seed)
    tree_guard(v)
    lean = rng.uniform(-0.05, 0.05)
    branch(v, [(0, -0.1, 0), (0.01, 0.9, lean), (0, 1.8, lean), (0.03, 2.6, 0)], 0.075, 0.05)
    blobs = [((0, 3.35, 0), 1.22)]
    for i in range(6):
        a = math.tau * i / 6 + rng.uniform(-0.3, 0.3)
        y = 2.75 if i % 2 else 3.35
        c = (0.72 * math.cos(a), y + rng.uniform(-0.15, 0.25), 0.72 * math.sin(a))
        blobs.append((c, rng.uniform(0.62, 0.8)))
        branch(v, [(0, 1.95 + 0.08 * i, 0), (c[0] * 0.4, lerp(2.1, c[1], 0.5), c[2] * 0.4), c], 0.032, 0.012, segs=4)
    blobs.append(((0.05, 4.35, 0.02), 0.78))
    crown(v, blobs, 180, 0.88, rng)
    obj = finish(v, own=('Leaves',), ao=0.5, samples=16, ground=False)
    shade_leaves(obj, (0, 3.3, 0), 1.7, 2.0, 4.9)
    return obj


def big_tree(name='TreeBig', seed=8):
    """The old limes behind St Wojciech's statue."""
    v = Vehicle(name)
    rng = random.Random(seed)
    branch(v, [(0, -0.3, 0), (0.04, 1.2, 0.02), (0, 2.6, 0.05), (0.1, 4.2, 0)], 0.26, 0.16, segs=9)
    blobs = [((0, 6.2, 0), 2.5), ((0.2, 8.3, -0.1), 1.9)]
    for i in range(7):
        a = math.tau * i / 7 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(1.6, 2.1)
        c = (r * math.cos(a), rng.uniform(4.3, 6.6), r * math.sin(a))
        blobs.append((c, rng.uniform(1.35, 1.75)))
        branch(v, [(0, 2.5 + 0.22 * i, 0), (c[0] * 0.45, lerp(3.1, c[1], 0.45), c[2] * 0.45), c], 0.1, 0.03, segs=5)
    crown(v, blobs, 330, 1.5, rng)
    obj = finish(v, own=('Leaves',), ao=0.5, samples=16, ground=False)
    shade_leaves(obj, (0, 6.0, 0), 3.7, 3.0, 9.8)
    return obj


# -- cafés ---------------------------------------------------------------------------------------


def square_umbrella():
    """Beer-garden umbrella: white canopy with a red valance over a wooden table and two benches."""
    v = Vehicle('UmbrellaSquare')
    half, edge, peak, drop = 1.65, 2.25, 2.85, 0.24
    cols = 6
    verts, faces, mats = [], [], []
    for iz in range(cols + 1):
        for ix in range(cols + 1):
            x, z = lerp(-half, half, ix / cols), lerp(-half, half, iz / cols)
            m, k = max(abs(x), abs(z)) / half, min(abs(x), abs(z)) / half
            sag = 0.1 * math.sin(math.pi * m) * (1 - k / max(m, 1e-6)) if m else 0
            verts.append((x, lerp(peak, edge, m) - sag, z))
    for iz in range(cols):
        for ix in range(cols):
            a = iz * (cols + 1) + ix
            quad = [a, a + cols + 1, a + cols + 2, a + 1]
            # Fold along the hips
            if (ix < cols / 2) == (iz < cols / 2):
                tris = [[quad[0], quad[1], quad[2]], [quad[0], quad[2], quad[3]]]
            else:
                tris = [[quad[0], quad[1], quad[3]], [quad[1], quad[2], quad[3]]]
            faces += tris
            mats += ['Canvas', 'Canvas']
    v.add(verts, faces, mats, angle=14)
    v.add([(x, y - 0.012, z) for x, y, z in verts], [f[::-1] for f in faces], 'ConcreteLight', angle=14)
    corners = [(-half, -half), (half, -half), (half, half), (-half, half)]
    for (x0, z0), (x1, z1) in zip(corners, corners[1:] + corners[:1]):
        pts = []
        for i in range(9):
            x, z = lerp(x0, x1, i / 8), lerp(z0, z1, i / 8)
            pts += [(x, edge + 0.01, z), (x, edge - drop + (0.05 if i % 2 else 0), z)]
        quads = [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(8)]
        two_sided(v, pts, quads, 'CanvasRed')
    v.lathe([(0, -0.02), (0.3, -0.02), (0.3, 0.06), (0.05, 0.09)], 'GraniteDark', axis='y', segs=12)
    v.lathe([(0.028, 0.05), (0.028, 2.84), (0, 2.95)], 'WoodDark', axis='y', segs=8)
    for x, z in corners:
        v.tube([(0, 2.42, 0), (x * 0.98, edge + 0.02, z * 0.98)], 0.014, 'WoodDark', segs=4)
    v.box((0, 0.74, 0), (2.1, 0.045, 0.7), 'Wood', bevel=0.008)
    for side in (1, -1):
        v.box((0, 0.44, 0.66 * side), (2.1, 0.04, 0.27), 'Wood', bevel=0.008)
        for x in (0.8, -0.8):
            v.box((x, 0.36, 0.3 * side), (0.07, 0.74, 0.05), 'WoodDark', bevel=0)
            v.box((x, 0.21, 0.66 * side), (0.07, 0.42, 0.2), 'WoodDark', bevel=0)
    return finish(v, samples=32)


def chair(v, x, z, facing, mat):
    """Café chair at (x, z), its back away from `facing` (radians, 0 = towards +Z)."""
    ca, sa = math.cos(facing), math.sin(facing)

    def at(lx, y, lz):
        return (x + lx * ca + lz * sa, y, z - lx * sa + lz * ca)
    deg = math.degrees(facing)
    v.box(at(0, 0.45, 0), (0.42, 0.035, 0.42), mat, bevel=0.008, rot=(0, deg, 0))
    v.box(at(0, 0.7, -0.2), (0.42, 0.34, 0.03), mat, bevel=0.01, rot=(0, deg, 0))
    for lx in (0.18, -0.18):
        for lz in (0.18, -0.18):
            v.tube([at(lx, 0, lz * 1.1), at(lx, 0.72 if lz < 0 else 0.44, lz)], 0.013, 'IronLight', segs=4)


def round_table(v, x, z, chairs, mat, turn=0.4):
    v.lathe([(0, 0), (0.22, 0), (0.22, 0.02), (0.03, 0.05), (0.025, 0.7), (0.36, 0.71), (0.36, 0.735), (0, 0.735)],
            ['Iron'] * 5 + ['ChairWhite', 'ChairWhite'], centre=(x, 0, z), axis='y', segs=12)
    for i in range(chairs):
        a = turn + math.tau * i / chairs
        chair(v, x + 0.68 * math.sin(a), z + 0.68 * math.cos(a), a + math.pi, mat)


def round_umbrella(name, radius, canvas, trim, seat, tables=3):
    """Round café umbrella with tables and chairs under it."""
    v = Vehicle(name)
    n, edge, peak = 12, 2.25, 2.95
    verts, faces, mats = [(0, peak, 0)], [], []
    for r, sag in ((0.34, 0.03), (0.68, 0.055), (1.0, 0)):
        for i in range(n):
            a = math.tau * i / n
            verts.append((radius * r * math.cos(a), lerp(peak, edge, r) - sag, radius * r * math.sin(a)))
    for i in range(n):
        k = (i + 1) % n
        faces.append([0, 1 + k, 1 + i])
        faces.append([1 + i, 1 + k, 1 + n + k, 1 + n + i])
        faces.append([1 + n + i, 1 + n + k, 1 + 2 * n + k, 1 + 2 * n + i])
        mats += [canvas, canvas, canvas]
    v.add(verts, faces, mats, angle=12)
    v.add([(x, y - 0.012, z) for x, y, z in verts], [f[::-1] for f in faces], 'ConcreteLight', angle=12)
    rim = []
    m = n * 2
    for i in range(m):
        a = math.tau * i / m
        r = radius if i % 2 == 0 else radius * math.cos(math.pi / n)
        rim += [(r * math.cos(a), edge + 0.01, r * math.sin(a)), (r * math.cos(a), edge - (0.2 if i % 2 == 0 else 0.13), r * math.sin(a))]
    quads = [[2 * i, 2 * ((i + 1) % m), 2 * ((i + 1) % m) + 1, 2 * i + 1] for i in range(m)]
    two_sided(v, rim, quads, trim)
    v.lathe([(0, -0.02), (0.34, -0.02), (0.34, 0.07), (0.05, 0.1)], 'GraniteDark', axis='y', segs=12)
    v.lathe([(0.03, 0.05), (0.03, 2.95), (0, 3.06)], 'IronLight', axis='y', segs=8)
    for i in range(0, n, 2):
        a = math.tau * i / n
        v.tube([(0, 2.45, 0), (radius * 0.97 * math.cos(a), edge + 0.02, radius * 0.97 * math.sin(a))], 0.012, 'IronLight', segs=4)
    for i in range(tables):
        a = math.tau * i / tables + 0.5
        round_table(v, radius * 0.56 * math.cos(a), radius * 0.56 * math.sin(a), 3 if tables > 2 else 4, seat, turn=a * 1.7)
    return finish(v, samples=24)


def fence_panel():
    """Two metres of beer-garden fence: a red and white banner between iron posts."""
    v = Vehicle('FencePanel')
    for x in (-1, 1):
        v.lathe([(0, -0.1), (0.03, -0.1), (0.03, 0.98), (0.045, 1.0), (0, 1.03)], 'Iron', centre=(x, 0, 0), axis='y', segs=8)
    for y in (0.12, 0.93):
        v.box((0, y, 0), (2, 0.03, 0.03), 'Iron', bevel=0)
    v.box((0, 0.68, 0), (1.94, 0.46, 0.02), 'CanvasRed', bevel=0)
    v.box((0, 0.3, 0), (1.94, 0.3, 0.02), 'Canvas', bevel=0)
    v.box((0, 0.68, 0), (1.94, 0.05, 0.026), 'Canvas', bevel=0)
    return finish(v, samples=24)


def pot_conifer():
    """Potted conifers line the outside of the beer-garden fence."""
    v = Vehicle('PotConifer')
    pot(v, 0.24, 0.36, mat='Terracotta', rim='Terracotta', segs=12)
    spruce(v, 0.36, 0.9, 0.24, tiers=4, segs=8)
    return finish(v, samples=24)


def beer_hut():
    """The brown wooden bar in the beer garden: counter to the front (-Z) under a red awning."""
    v = Vehicle('BeerHut')
    w, d, h = 4.6, 3.6, 2.5
    v.box((0, h / 2 - 0.3, 0.1), (w, h + 0.6, d - 0.2), 'WoodDark', bevel=0.02)
    for i in range(16):
        x = lerp(-w / 2 + 0.14, w / 2 - 0.14, i / 15)
        v.box((x, h / 2, d / 2 + 0.01), (0.25, h, 0.03), 'Slat' if i % 2 else 'WoodDark', bevel=0)
        for side in (1, -1):
            z = lerp(-d / 2 + 0.35, d / 2 - 0.1, i / 15)
            v.box((side * (w / 2 + 0.012), h / 2, z), (0.03, h, 0.2), 'Slat' if i % 2 else 'WoodDark', bevel=0)
    v.box((0, 0.52, -d / 2 - 0.02), (w, 1.04, 0.16), 'Slat', bevel=0.01)
    v.box((0, 1.08, -d / 2 - 0.1), (w + 0.1, 0.06, 0.5), 'Wood', bevel=0.01)
    v.box((0, 1.65, -d / 2 + 0.2), (w - 0.5, 1.05, 0.05), 'Seam', bevel=0)
    for x in (-1.4, -0.5, 0.4, 1.3):
        v.box((x, 1.5, -d / 2 + 0.15), (0.5, 0.34, 0.05), ('Poster2', 'Paper', 'Poster4', 'Poster3')[int(x + 2) % 4], bevel=0)
    for x in (-w / 2 + 0.1, w / 2 - 0.1):
        v.box((x, 1.65, -d / 2 - 0.02), (0.18, 1.2, 0.16), 'WoodDark', bevel=0.01)
    # Pitched roof with overhanging eaves
    e, ridge = 0.35, h + 0.75
    verts = [(-w / 2 - e, h - 0.02, -d / 2 - 0.75), (w / 2 + e, h - 0.02, -d / 2 - 0.75), (w / 2 + e, ridge, 0),
             (-w / 2 - e, ridge, 0), (-w / 2 - e, h - 0.02, d / 2 + e), (w / 2 + e, h - 0.02, d / 2 + e)]
    v.add(verts, [[0, 3, 2, 1], [3, 4, 5, 2]], 'WoodDark', angle=10)
    v.add([(x, y - 0.08, z) for x, y, z in verts], [[0, 1, 2, 3], [3, 2, 5, 4]], 'Slat', angle=10)
    for side in (1, -1):
        x = side * (w / 2)
        tri = [(x, h - 0.05, -d / 2), (x, ridge - 0.12, 0), (x, h - 0.05, d / 2)]
        v.add(tri, [[0, 1, 2] if side < 0 else [2, 1, 0]], 'Slat')
    stripes = 14
    for i in range(stripes):
        x0, x1 = lerp(-w / 2, w / 2, i / stripes), lerp(-w / 2, w / 2, (i + 1) / stripes)
        pts = [(x0, 2.3, -d / 2 - 0.05), (x1, 2.3, -d / 2 - 0.05), (x1, 1.98, -d / 2 - 1.0), (x0, 1.98, -d / 2 - 1.0),
               (x1, 1.82, -d / 2 - 1.0), (x0, 1.82, -d / 2 - 1.0)]
        two_sided(v, pts, [[0, 1, 2, 3], [3, 2, 4, 5]], 'CanvasRed' if i % 2 else 'Canvas')
    return finish(v, samples=24)


# -- sculptures and other single pieces ----------------------------------------------------------


def advertising_column():
    v = Vehicle('AdColumn')
    v.lathe([(0, -0.1), (0.68, -0.1), (0.68, 0.22), (0.6, 0.27), (0.6, 2.42), (0.7, 2.46), (0.7, 2.58), (0.62, 2.62),
             (0.5, 2.8), (0.25, 2.95), (0.06, 3.0), (0.05, 3.12), (0, 3.18)],
            ['GraniteDark', 'GraniteDark', 'GraniteDark', 'Paper'] + ['Poster4'] * 8, axis='y', segs=24)
    rng = random.Random(4)
    colours = ['Poster1', 'Poster2', 'Poster3', 'Paper', 'Poster4', 'Canvas']
    a = 0.0
    while a < math.tau - 0.3:
        w = rng.choice((0.62, 0.82, 0.98))
        for y0, y1 in ((0.42, 1.32), (1.4, 2.32)):
            colour = rng.choice(colours)
            for part, (b0, b1, c) in enumerate(((0, 1, colour), (0.1, 0.3, rng.choice(colours)), (0.62, 0.72, 'Paper'), (0.8, 0.86, 'Paper'))):
                r = 0.606 + 0.004 * part
                m = 0.04 + (0.08 if part else 0)
                rows = []
                for k in range(4):
                    t = lerp(a + m, a + w - m, k / 3)
                    rows += [(r * math.cos(t), lerp(y0, y1, b0), r * math.sin(t)), (r * math.cos(t), lerp(y0, y1, b1), r * math.sin(t))]
                v.add(rows, [[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2] for k in range(3)], c, angle=30)
        a += w
    return finish(v, samples=24)


def goat(v, at, turn, size, horns, seed):
    """One bronze goat, head held high, looking along its local +Z."""
    s = size
    rng = random.Random(seed)
    hx = rng.uniform(-0.07, 0.07)
    ca, sa = math.cos(turn), math.sin(turn)

    def place(p):
        x, y, z = p[0] * s, p[1] * s, p[2] * s
        return (at[0] + x * ca + z * sa, at[1] + y, at[2] - x * sa + z * ca)

    nodes = [
        (0, 0.79, -0.42, 0.15, 0.17), (0, 0.77, -0.08, 0.17, 0.19), (0, 0.79, 0.24, 0.16, 0.21),  # hips, belly, chest
        (0, 0.98, 0.35, 0.115, 0.15), (hx * 0.5, 1.2, 0.43, 0.082, 0.1), (hx, 1.38, 0.48, 0.09, 0.09),  # neck, poll
        (hx * 1.2, 1.31, 0.64, 0.062, 0.065), (hx * 1.4, 1.22, 0.77, 0.046, 0.045),  # muzzle
    ]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7)]
    for x, z, hip in ((0.12, -0.45, 0), (-0.12, -0.45, 0), (0.115, 0.26, 2), (-0.115, 0.26, 2)):
        step = rng.uniform(-0.06, 0.06)
        knee = z + (-0.06 if hip == 0 else 0.04) + step
        base = len(nodes)
        nodes += [(x, 0.6, z, 0.085, 0.1), (x, 0.37, knee, 0.047, 0.052), (x, 0.13, z + step, 0.034, 0.036),
                  (x, 0.03, z + step + 0.02, 0.05, 0.055)]
        edges += [(hip, base), (base, base + 1), (base + 1, base + 2), (base + 2, base + 3)]
    body = skin(v, [(*place(n[:3]), n[3] * s, n[4] * s) for n in nodes], edges, 'Bronze', root=1, keep=0.8 if horns else 0.6)
    for side in (1, -1):
        ear = attach(body, [place((hx + side * x, y, z)) for x, y, z in
                            ((0.08, 1.4, 0.47), (0.17, 1.42, 0.45), (0.27, 1.37, 0.46), (0.18, 1.35, 0.485), (0.08, 1.355, 0.49))], 0.02)
        two_sided(v, ear, [[0, 1, 2, 3, 4]], 'BronzeWorn')
        if horns:
            branch(v, attach(body, [place((hx + side * x, y, z)) for x, y, z in (
                (0.04, 1.46, 0.47), (0.06, 1.6, 0.41), (0.12, 1.71, 0.31), (0.2, 1.75, 0.18), (0.27, 1.71, 0.08))]),
                0.036 * s, 0.008 * s, mat='BronzeWorn', segs=6)
    branch(v, attach(body, [place((0, 0.9, -0.6)), place((0, 1.0, -0.66)), place((0, 0.97, -0.73))]), 0.032 * s, 0.012 * s,
           mat='Bronze', segs=5)
    if horns:
        branch(v, attach(body, [place((hx * 1.4, 1.17, 0.74)), place((hx * 1.4, 1.05, 0.72))]), 0.026 * s, 0.006 * s, mat='Bronze', segs=5)


def rock_slab(v, outline, height, seed=2):
    """Low natural boulder with a trodden top."""
    n = len(outline)
    rng = random.Random(seed)
    rings = []
    for r, y in ((1.0, -0.1), (1.03, height * 0.35), (0.97, height * 0.8), (0.86, height), (0.45, height * 1.04)):
        rings.append([(x * r * rng.uniform(0.96, 1.04), y + (rng.uniform(-0.03, 0.03) if y > 0 else 0), z * r * rng.uniform(0.96, 1.04))
                      for x, z in outline])
    verts = [p for ring in rings for p in ring] + [(0, height * 1.04, 0)]
    faces = []
    for i in range(len(rings) - 1):
        for k in range(n):
            q = (k + 1) % n
            faces.append([i * n + k, i * n + q, (i + 1) * n + q, (i + 1) * n + k])
    top = (len(rings) - 1) * n
    faces += [[top + k, top + (k + 1) % n, len(verts) - 1] for k in range(n)]
    v.add(verts, faces, 'Rock', angle=28, fix_normals=True)


def goats():
    """"Mikózki": two horned goats and three kids in bronze on a flat rock, by the fountain."""
    v = Vehicle('Goats')
    outline = []
    for i in range(16):
        a = math.tau * i / 16
        r = 1.32 + 0.22 * math.sin(3 * a + 0.8) + 0.12 * math.sin(5 * a)
        outline.append((r * 1.12 * math.cos(a), r * 0.82 * math.sin(a)))
    rock_slab(v, outline, 0.27)
    top = 0.27
    goat(v, (-0.18, top, -0.2), 0.12, 1.0, True, 1)
    goat(v, (0.5, top, -0.3), 0.35, 0.94, True, 2)
    goat(v, (-0.82, top, 0.12), -0.3, 0.66, False, 3)
    goat(v, (0.12, top, 0.38), 0.05, 0.68, False, 4)
    goat(v, (1.0, top, 0.05), 0.7, 0.62, False, 5)
    return finish(v, samples=24, ao=0.55)


def robed_figure(v, base, scale, mat, trim):
    """Standing bishop with mitre and crosier."""
    b, s = base, scale
    v.lathe([(0, b), (0.36 * s, b), (0.34 * s, b + 0.05 * s), (0.27 * s, b + 0.55 * s), (0.22 * s, b + 1.0 * s), (0.235 * s, b + 1.22 * s),
             (0.2 * s, b + 1.42 * s), (0.08 * s, b + 1.52 * s), (0.065 * s, b + 1.58 * s)], mat, axis='y', segs=14, angle=50)
    # Cloak folds hang from the shoulders
    for side in (1, -1):
        branch(v, [(side * 0.2 * s, b + 1.4 * s, 0.02), (side * 0.3 * s, b + 1.1 * s, 0.05 * s), (side * 0.36 * s, b + 0.5 * s, 0.02),
                   (side * 0.38 * s, b + 0.06 * s, -0.02)], 0.09 * s, 0.13 * s, mat=mat, segs=7)
    ball(v, (0, b + 1.69 * s, 0.01 * s), 0.108 * s, mat, segs=10, rings=7, squash=1.2)
    v.lathe([(0.1 * s, 0), (0.12 * s, 0.1 * s), (0.085 * s, 0.24 * s), (0, 0.36 * s)], mat, centre=(0, b + 1.76 * s, 0), axis='y', segs=8, angle=50)
    branch(v, [(-0.24 * s, b + 1.36 * s, 0.03 * s), (-0.36 * s, b + 1.12 * s, 0.14 * s), (-0.33 * s, b + 1.08 * s, 0.3 * s)], 0.075 * s, 0.045 * s, mat=mat, segs=7)
    branch(v, [(0.24 * s, b + 1.36 * s, 0.03 * s), (0.34 * s, b + 1.15 * s, 0.16 * s), (0.24 * s, b + 1.28 * s, 0.34 * s)], 0.075 * s, 0.045 * s, mat=mat, segs=7)
    hook = [(-0.33 * s, b, 0.31 * s), (-0.33 * s, b + 1.8 * s, 0.31 * s), (-0.33 * s, b + 1.98 * s, 0.34 * s), (-0.33 * s, b + 2.05 * s, 0.43 * s),
            (-0.33 * s, b + 1.97 * s, 0.5 * s), (-0.33 * s, b + 1.88 * s, 0.45 * s)]
    v.tube(hook, 0.018 * s, trim, segs=6)


def saint():
    """St Wojciech in dark bronze on his tall white pedestal."""
    v = Vehicle('Saint')
    v.box((0, 0.06, 0), (2.5, 0.42, 2.5), 'StoneShade', bevel=0.02)
    v.box((0, 0.4, 0), (1.9, 0.3, 1.9), 'Stone', bevel=0.02)
    v.box((0, 1.65, 0), (1.3, 2.3, 1.3), 'Stone', bevel=0.02, taper=(0.86, 0.86))
    v.box((0, 2.86, 0), (1.32, 0.16, 1.32), 'StoneShade', bevel=0.03)
    for z in (0.63, -0.63):
        v.box((0, 1.55, z * 0.965), (0.8, 1.0, 0.03), 'StoneShade', bevel=0.005)
    robed_figure(v, 2.93, 1.15, 'Bronze', 'BronzeWorn')
    return finish(v, samples=32, ao=0.55)


def seated(v, x, z, turn, clothes, legs, hair, skin_mat='Skin', seat=0.45, lean=0.0):
    """Someone sitting, facing local +Z. Bronze when all materials are bronze."""
    ca, sa = math.cos(turn), math.sin(turn)

    def at(lx, y, lz):
        return (x + lx * ca + lz * sa, y, z - lx * sa + lz * ca)
    h = seat
    body = [(0, h + 0.09, -0.02, 0.14, 0.11), (0, h + 0.33, -0.05 + lean * 0.4, 0.135, 0.095), (0, h + 0.49, -0.05 + lean, 0.175, 0.095),
            (0, h + 0.575, -0.045 + lean, 0.15, 0.075), (0, h + 0.625, -0.03 + lean, 0.05, 0.05), (0, h + 0.72, -0.01 + lean, 0.045, 0.045)]
    grown = [(*at(*n[:3]), n[3], n[4]) for n in body]
    skin(v, grown, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)], clothes, root=1, keep=0.45)
    for side in (1, -1):
        thigh = [(side * 0.09, h + 0.07, -0.02, 0.08, 0.075), (side * 0.11, h + 0.05, 0.4, 0.058, 0.058), (side * 0.11, 0.1, 0.42, 0.045, 0.045),
                 (side * 0.115, 0.045, 0.55, 0.04, 0.035)]
        skin(v, [(*at(*n[:3]), n[3], n[4]) for n in thigh], [(0, 1), (1, 2), (2, 3)], legs, root=0, keep=0.45)
        arm = [(side * 0.155, h + 0.53, -0.04 + lean, 0.062, 0.062), (side * 0.225, h + 0.27, 0.05 + lean * 0.5, 0.045, 0.045),
               (side * 0.12, h + 0.17, 0.28, 0.035, 0.035)]
        skin(v, [(*at(*n[:3]), n[3], n[4]) for n in arm], [(0, 1), (1, 2)], clothes, root=0, keep=0.45)
    ball(v, at(0, h + 0.07, 0.03), 0.135, legs, segs=8, rings=5, squash=0.6)
    ball(v, at(0, h + 0.79, 0.0 + lean), 0.1, skin_mat, segs=10, rings=7, squash=1.18)
    ball(v, at(0, h + 0.83, -0.02 + lean), 0.108, hair, segs=10, rings=6, squash=0.95)


# clothes, legs, hair, lean of someone resting on a bench
SITTERS = {
    'SitterA': ('ClothBlue', 'Khaki', 'HairDark', 0.0),
    'SitterB': ('ClothWine', 'Jeans', 'HairFair', 0.03),
    'SitterC': ('ClothGrey', 'Trousers', 'HairGrey', 0.05),
    'SitterD': ('ClothMustard', 'Trousers', 'HairDark', -0.01),
    'SitterE': ('ClothGreen', 'Jeans', 'HairFair', 0.02),
}


def sitter(name):
    """Someone on the seat at +Z of a bench that stands at the origin."""
    v = Vehicle(name)
    clothes, legs, hair, lean = SITTERS[name]
    seated(v, 0, 0.2, 0, clothes, legs, hair, seat=0.47, lean=lean)
    return finish(v, samples=24, ao=0.55)


def poet_bench():
    """Bronze poet sitting at one end of his own bench, in the north-east corner of the square."""
    v = Vehicle('PoetBench')
    for z in (0.05, 0.2, 0.35):
        v.box((0, 0.44, z), (1.7, 0.04, 0.12), 'Bronze', bevel=0.008)
    for y in (0.64, 0.82):
        v.box((0, y, -0.06), (1.7, 0.12, 0.035), 'Bronze', bevel=0.008)
    for x in (0.7, -0.7):
        v.box((x, 0.21, 0.18), (0.07, 0.42, 0.38), 'Bronze', bevel=0.01)
        v.box((x, 0.63, -0.09), (0.06, 0.5, 0.04), 'Bronze', bevel=0.01)
    seated(v, -0.35, 0.12, 0.12, 'Bronze', 'Bronze', 'BronzeWorn', skin_mat='BronzeWorn')
    return finish(v, samples=24, ao=0.55)


def shrub_bed():
    """Low stone-edged bed with clipped shrubs, at the north end of ul. Jana Pawła II."""
    v = Vehicle('ShrubBed')
    v.box((0, 0.17, 0), (3.2, 0.5, 1.2), 'ConcreteLight', bevel=0.02)
    v.box((0, 0.4, 0), (2.95, 0.08, 0.95), 'Soil', bevel=0)
    rng = random.Random(9)
    for i in range(7):
        x = lerp(-1.25, 1.25, i / 6)
        ball(v, (x, 0.6 + rng.uniform(-0.04, 0.04), rng.uniform(-0.1, 0.1)), rng.uniform(0.27, 0.34), 'Juniper' if i % 3 else 'JuniperTip',
             segs=9, rings=6, squash=0.85, angle=180)
    return finish(v, samples=24)


def leaf_texture(path, size=512):
    """Left half: solid foliage for the crown's core. Right half: a cut-out spray of leaves, well clear of
    the left half, which would otherwise show as a line along the cards at a distance."""
    from PIL import Image, ImageDraw
    rng = random.Random(21)
    big = size * 3
    greens = [(74, 112, 38), (92, 132, 46), (110, 150, 56), (61, 96, 34), (128, 164, 70), (84, 124, 50)]

    def leaf(draw, cx, cy, length, width, angle, shade):
        colour = [min(255, int(k * shade)) for k in rng.choice(greens)]
        side = [(t / 16 * length, width * math.sin(math.pi * (t / 16) ** 0.8) * 0.5) for t in range(17)]
        c, s = math.cos(angle), math.sin(angle)

        def turn(points):
            return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in points]
        draw.polygon(turn(side + [(x, -w) for x, w in reversed(side)]), fill=(*colour, 255))
        draw.polygon(turn(side), fill=(*[int(k * 0.84) for k in colour], 255))
        draw.line(turn([(0, 0), (length, 0)]), fill=(*[min(255, int(k * 1.2)) for k in colour], 255), width=3)

    solid = Image.new('RGBA', (big, big), (52, 82, 31, 255))
    draw = ImageDraw.Draw(solid)
    for _ in range(4200):
        leaf(draw, rng.uniform(-60, big), rng.uniform(-60, big), rng.uniform(72, 112), rng.uniform(36, 54), rng.uniform(0, math.tau),
             rng.uniform(0.6, 1.05))
    spray = Image.new('RGBA', (big, big), (84, 124, 46, 0))
    draw = ImageDraw.Draw(spray)
    for _ in range(300):
        a, r = rng.uniform(0, math.tau), rng.random() ** 0.7
        leaf(draw, big / 2 + r * big * 0.35 * math.cos(a), big / 2 + r * big * 0.35 * math.sin(a), rng.uniform(95, 140),
             rng.uniform(48, 68), a + rng.uniform(-0.9, 0.9), rng.uniform(0.75, 1.15))
    img = Image.new('RGBA', (size * 2, size))
    img.paste(solid.resize((size, size), Image.LANCZOS), (0, 0))
    img.paste(spray.resize((size, size), Image.LANCZOS), (size, 0))
    # Green continues under the transparent parts, so that no dark fringe shows at a distance
    alpha = img.getchannel('A')
    rgb = Image.new('RGB', img.size, (84, 124, 46))
    rgb.paste(img.convert('RGB'), mask=alpha)
    Image.merge('RGBA', (*rgb.split(), alpha)).save(path)
