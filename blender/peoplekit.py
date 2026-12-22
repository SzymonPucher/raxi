"""Modelling helpers shared by build_people.py: skeleton, body shapes, clothes, hair and skinning.

Everything is authored in the game's axes: X to the person's left, Y up (0 = ground), Z forwards.
People stand in a relaxed A-pose, arms 30 degrees out. Meshes are converted to Blender's Z-up axes
when they become objects, and the glTF exporter converts them back.

Colours of the materials Skin, Hair, Top and Bottom are only defaults: the game gives everyone their
own. All other materials keep their colour.
"""

import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from carkit import lerp, occlusion, srgb_to_linear, to_blender

ARM_OUT = math.radians(30)

BONES = {  # name: parent
    'hips': None, 'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck',
    'shoulder.L': 'chest', 'upperArm.L': 'shoulder.L', 'foreArm.L': 'upperArm.L', 'hand.L': 'foreArm.L',
    'shoulder.R': 'chest', 'upperArm.R': 'shoulder.R', 'foreArm.R': 'upperArm.R', 'hand.R': 'foreArm.R',
    'thigh.L': 'hips', 'shin.L': 'thigh.L', 'foot.L': 'shin.L', 'toe.L': 'foot.L',
    'thigh.R': 'hips', 'shin.R': 'thigh.R', 'foot.R': 'shin.R', 'toe.R': 'foot.R',
}
# How far a bone's influence reaches: about the thickness of the body around it
REACH = {'hips': 0.15, 'spine': 0.14, 'chest': 0.15, 'neck': 0.06, 'head': 0.11, 'shoulder': 0.075, 'upperArm': 0.055,
         'foreArm': 0.045, 'hand': 0.045, 'thigh': 0.085, 'shin': 0.06, 'foot': 0.05, 'toe': 0.045}
ARMS = [f'{b}.{s}' for s in 'LR' for b in ('shoulder', 'upperArm', 'foreArm', 'hand')]
LEGS = [f'{b}.{s}' for s in 'LR' for b in ('thigh', 'shin', 'foot', 'toe')]
TRUNK = ['hips', 'spine', 'chest', 'neck']


class Rig:
    """Joint positions of a body type. The game plays the same movements on both."""

    def __init__(self, name, scale, shoulder, hip):
        self.name = name
        self.scale = scale
        self.shoulder_x = shoulder
        self.hip_x = hip
        s = scale
        self.upper, self.fore, self.palm = 0.285 * s, 0.25 * s, 0.17 * s
        self.thigh, self.shin = 0.425 * s, 0.415 * s
        self.ankle_y = 0.085 * s
        self.hip_y = self.ankle_y + self.thigh + self.shin
        j = {
            'hips': (0, self.hip_y + 0.03 * s, 0), 'spine': (0, 1.07 * s, -0.005), 'chest': (0, 1.24 * s, -0.012),
            'neck': (0, 1.485 * s, -0.018), 'head': (0, 1.562 * s, 0.0), 'headTop': (0, 1.775 * s, 0.0),
        }
        for side, n in ((1, 'L'), (-1, 'R')):
            j[f'shoulder.{n}'] = (side * 0.03, 1.405 * s, -0.005)
            shoulder_joint = Vector((side * shoulder, 1.375 * s, -0.012))
            d = self.arm_dir(side)
            j[f'upperArm.{n}'] = tuple(shoulder_joint)
            j[f'foreArm.{n}'] = tuple(shoulder_joint + d * self.upper)
            j[f'hand.{n}'] = tuple(shoulder_joint + d * (self.upper + self.fore))
            j[f'handTip.{n}'] = tuple(shoulder_joint + d * (self.upper + self.fore + self.palm))
            j[f'thigh.{n}'] = (side * hip, self.hip_y, 0)
            j[f'shin.{n}'] = (side * hip, self.ankle_y + self.shin, 0)
            j[f'foot.{n}'] = (side * hip, self.ankle_y, 0)
            j[f'toe.{n}'] = (side * (hip + 0.008), 0.025 * s, 0.125 * s)
            j[f'toeTip.{n}'] = (side * (hip + 0.012), 0.02 * s, 0.2 * s)
        self.joints = {k: Vector(v) for k, v in j.items()}
        ends = {'hips': 'spine', 'spine': 'chest', 'chest': 'neck', 'neck': 'head', 'head': 'headTop',
                'shoulder': 'upperArm', 'upperArm': 'foreArm', 'foreArm': 'hand', 'hand': 'handTip',
                'thigh': 'shin', 'shin': 'foot', 'foot': 'toe', 'toe': 'toeTip'}
        self.segments = {}
        for bone in BONES:
            base, _, side = bone.partition('.')
            end = ends[base] + (f'.{side}' if side else '')
            self.segments[bone] = (self.joints[bone], self.joints[end])

    @staticmethod
    def arm_dir(side):
        return Vector((side * math.sin(ARM_OUT), -math.cos(ARM_OUT), 0))

    def hanging(self, side, p):
        """A point given beside a hanging arm (origin = wrist, Y up, X outwards) at its place in the A-pose."""
        a = ARM_OUT * side
        x, y = p[0] * side, p[1]
        wrist = self.joints['hand.L' if side > 0 else 'hand.R']
        return Vector((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), p[2])) + wrist


def material(name, hex_color=None):
    mat = bpy.data.materials.get(name)
    if mat is None:
        rgb = srgb_to_linear(hex_color if hex_color is not None else 0xFFFFFF)
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes['Principled BSDF']
        bsdf.inputs['Roughness'].default_value = 0.8
        mat.diffuse_color = (*rgb, 1)
        # Baked shade and painted details, times the colour of the material
        shade = nodes.new('ShaderNodeVertexColor')
        shade.layer_name = 'Color'
        mix = nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        mix.inputs['A'].default_value = (*rgb, 1)
        links.new(shade.outputs['Color'], mix.inputs['B'])
        links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    return mat


# -- plain shapes: (vertices, faces) ---------------------------------------------------------------

def ring(centre, u, v, ru, front, back=None, segs=16, power=2.0):
    """Closed cross-section. u and v are its axes; front/back are the radii along +v and -v."""
    back = front if back is None else back
    out = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        c, s = math.cos(a), math.sin(a)
        k = 2 / power
        x = math.copysign(abs(c) ** k, c) * ru
        z = math.copysign(abs(s) ** k, s) * (front if s >= 0 else back)
        out.append(Vector(centre) + Vector(u) * x + Vector(v) * z)
    return out


def skinned_rings(rings, cap=(True, True)):
    n = len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    for i in range(len(rings) - 1):
        for j in range(n):
            k = (j + 1) % n
            faces.append([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j])
    if cap[0]:
        faces.append(list(range(n))[::-1])
    if cap[1]:
        faces.append([(len(rings) - 1) * n + j for j in range(n)])
    return outward(verts, faces)


def outward(verts, faces):
    """Turns the faces so that they look away from the inside (by the sign of the volume)."""
    volume = 0.0
    for f in faces:
        for i in range(1, len(f) - 1):
            volume += verts[f[0]].dot(verts[f[i]].cross(verts[f[i + 1]]))
    return verts, faces if volume > 0 else [f[::-1] for f in faces]


def trunk(rows, segs=20, power=2.3):
    """Loft of upright rows (y, half width, front, back[, middle z])."""
    return skinned_rings([ring((0, r[0], r[4] if len(r) > 4 else 0), (1, 0, 0), (0, 0, 1), r[1], r[2], r[3], segs, power)
                          for r in rows])


def limb(points, radii, segs=10, power=2.0, cap=(True, True), depth=1.0):
    """Tube along a polyline. radii: one number, or (sideways, front, back) per point."""
    pts = [Vector(p) for p in points]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        forward = Vector((0, 0, 1)) if abs(d.z) < 0.8 else Vector((0, 1, 0))
        side = d.cross(forward).normalized()
        ahead = side.cross(d).normalized()
        r = radii[i]
        ru, rf, rb = r if isinstance(r, tuple) else (r, r * depth, r * depth)
        rings.append(ring(p, side, ahead, ru, rf, rb, segs, power))
    return skinned_rings(rings, cap)


def ball(centre, r, segs=12, rows=8):
    rx, ry, rz = r if isinstance(r, tuple) else (r, r, r)
    c = Vector(centre)
    verts = [c + Vector((0, -ry, 0))]
    for i in range(1, rows):
        a = math.pi * i / rows
        for j in range(segs):
            b = 2 * math.pi * j / segs
            verts.append(c + Vector((rx * math.sin(a) * math.cos(b), -ry * math.cos(a), rz * math.sin(a) * math.sin(b))))
    verts.append(c + Vector((0, ry, 0)))
    faces = []
    for j in range(segs):
        k = (j + 1) % segs
        faces.append([0, 1 + j, 1 + k])
        for i in range(rows - 2):
            faces.append([1 + i * segs + j, 1 + (i + 1) * segs + j, 1 + (i + 1) * segs + k, 1 + i * segs + k])
        faces.append([len(verts) - 1, 1 + (rows - 2) * segs + k, 1 + (rows - 2) * segs + j])
    return outward(verts, faces)


def box(centre, size, bevel=0.0, taper=(1, 1)):
    """Block with cut corners. taper scales the top."""
    hx, hy, hz = (s / 2 for s in size)
    b = bevel
    rows = [(-hy, b), (-hy + b, 0), (hy - b, 0), (hy, b)] if b else [(-hy, 0), (hy, 0)]
    rings = []
    for y, inset in rows:
        kx, kz = (lerp(1, t, (y + hy) / (2 * hy)) for t in taper)
        x, z = hx * kx - inset, hz * kz - inset
        corner = [(x - b, z), (x, z - b)] if b else [(x, z)]
        outline = corner + [(px, -pz) for px, pz in reversed(corner)]
        outline += [(-px, -pz) for px, pz in corner] + [(-px, pz) for px, pz in reversed(corner)]
        rings.append([Vector((px, y, pz)) + Vector(centre) for px, pz in outline])
    return skinned_rings(rings)


def turned(shape, degrees, axis, about=(0, 0, 0)):
    from mathutils import Matrix
    m = Matrix.Rotation(math.radians(degrees), 3, axis)
    o = Vector(about)
    return [m @ (v - o) + o for v in shape[0]], shape[1]


def flattened(shape, y):
    """Presses everything below y flat, for soles."""
    return [Vector((v.x, max(v.y, y), v.z)) for v in shape[0]], shape[1]


# -- head ------------------------------------------------------------------------------------------

class Head:
    """A face worked out as a blend of simple solids, seen from the middle of the head, so that every
    direction has exactly one skin point. Hair, brows and eyes are laid on it by direction."""

    def __init__(self, centre, size=1.0, jaw=1.0, chin=1.0, nose=1.0, brow=1.0, cheeks=1.0, width=1.0):
        self.centre = Vector(centre)
        self.size = size
        self.args = (jaw, chin, nose, brow, cheeks, width)

    def distance(self, p):
        jaw, chin, nose, brow, cheeks, width = self.args

        def ellipsoid(c, r):
            q = (p - np.array(c)) / np.array(r)
            k = np.linalg.norm(q, axis=1)
            k2 = np.linalg.norm(q / np.array(r), axis=1)
            return k * (k - 1) / np.maximum(k2, 1e-6)

        def capsule(a, b, ra, rb):
            a, b = np.array(a), np.array(b)
            t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
            return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1) - (ra + (rb - ra) * t)

        def join(a, b, k):
            h = np.maximum(k - np.abs(a - b), 0) / k
            return np.minimum(a, b) - h * h * k / 4

        d = ellipsoid((0, 0.03, -0.014), (0.076 * width, 0.09, 0.097))
        d = join(d, ellipsoid((0, -0.035, 0.018), (0.056 * jaw * width, 0.076, 0.068)), 0.05)
        d = join(d, ellipsoid((0, -0.094, 0.055), (0.024 * chin, 0.018, 0.02)), 0.045)
        for s in (1, -1):
            d = join(d, ellipsoid((0.04 * s * width, -0.02, 0.055), (0.024 * cheeks, 0.022, 0.026)), 0.03)
        d = join(d, capsule((-0.028, 0.024, 0.08), (0.028, 0.024, 0.08), 0.011 * brow, 0.011 * brow), 0.025)
        for s in (1, -1):
            d = -join(-d, np.linalg.norm(p - np.array((0.031 * s, 0.004, 0.104)), axis=1) - 0.02, 0.018)
        d = join(d, capsule((0, 0.014, 0.084), (0, -0.022, 0.084 + 0.021 * nose), 0.007, 0.011 * nose), 0.018)
        for s in (1, -1):
            d = join(d, np.linalg.norm(p - np.array((0.01 * s, -0.026, 0.094)), axis=1) - 0.007, 0.01)
        d = join(d, capsule((-0.015, -0.056, 0.081), (0.015, -0.056, 0.081), 0.008, 0.008), 0.012)
        return d

    def points(self, directions, lift=0.0):
        """Skin points in the given directions (azimuth from the front to the left, elevation), in degrees."""
        d = np.radians(np.array(directions, dtype=float))
        dirs = np.stack([np.sin(d[:, 0]) * np.cos(d[:, 1]), np.sin(d[:, 1]), np.cos(d[:, 0]) * np.cos(d[:, 1])], axis=1)
        t = np.full(len(dirs), 0.17)
        for _ in range(40):
            t -= np.clip(self.distance(dirs * t[:, None]), -0.02, 0.03) * 0.8
        out = dirs * (t[:, None] + np.asarray(lift).reshape(-1, 1)) * self.size
        return [self.centre + Vector(q) for q in out]

    def skin(self):
        segs, rows = 28, 20
        az = [180 * (i / (segs / 2) - 1) for i in range(segs)]
        az = [math.copysign(180 * (abs(a) / 180) ** 1.25, a) for a in az]  # more points in the face
        el = [lerp(-80, 82, i / rows) for i in range(rows + 1)]
        pts = self.points([(a, e) for e in el for a in az])
        rings = [pts[i * segs:(i + 1) * segs] for i in range(rows + 1)]
        return skinned_rings(rings)

    def cap_of_hair(self, hairline, thick, segs=28, rows=7, tuck=0.004):
        """Shell from the crown down to hairline(azimuth). thick(azimuth, share of the way down) is its depth."""
        az = [360 * i / segs for i in range(segs)]
        rings = []
        for r in range(rows + 1):
            t = r / rows
            dirs = [(a, lerp(86, hairline(min(a, 360 - a)), t)) for a in az]
            rings.append(self.points(dirs, [thick(a, t) for a in az]))
        rings.append(self.points([(a, hairline(min(a, 360 - a)) - 1) for a in az], [-tuck] * segs))
        return skinned_rings(rings, cap=(True, False))

    def strip(self, low, high, lift, cols=5):
        """Band on the face between two lines of (azimuth, elevation), e.g. a brow or the lips."""
        def along(line, t):
            k = t * (len(line) - 1)
            i = min(int(k), len(line) - 2)
            return tuple(lerp(line[i][c], line[i + 1][c], k - i) for c in (0, 1))
        a = self.points([along(low, i / cols) for i in range(cols + 1)], lift)
        b = self.points([along(high, i / cols) for i in range(cols + 1)], lift)
        verts = a + b
        n = cols + 1
        return verts, [[i, i + 1, n + i + 1, n + i] for i in range(cols)]


# -- a whole person --------------------------------------------------------------------------------

class Person:
    def __init__(self, name, rig):
        self.name = name
        self.rig = rig
        self.parts = []

    def add(self, shape, mat, bones, color=None, paint=None, far=True, angle=50, weights=None):
        """bones: a name for something rigid, or a list to blend between. color: hex of a fixed material.
        paint(p) returns a multiplier (r, g, b) for the colour. far: also in the simple distant model."""
        material(mat, color)
        self.parts.append({'verts': [Vector(v) for v in shape[0]], 'faces': [list(f) for f in shape[1]], 'mat': mat,
                           'bones': bones, 'paint': paint, 'far': far, 'angle': angle, 'weights': weights})
        return self.parts[-1]

    def fuse(self, shapes, mat, bones, tris, voxel=0.011, smooth=6, **kw):
        """Grows overlapping solids together into one smooth garment of about `tris` triangles."""
        verts, faces = [], []
        for v, f in shapes:
            base = len(verts)
            verts += v
            faces += [[base + i for i in face] for face in f]
        mesh = bpy.data.meshes.new('fuse')
        mesh.from_pydata([tuple(v) for v in verts], [], faces)
        obj = bpy.data.objects.new('fuse', mesh)
        bpy.context.scene.collection.objects.link(obj)
        remesh = obj.modifiers.new('remesh', 'REMESH')
        remesh.mode = 'VOXEL'
        remesh.voxel_size = voxel * self.rig.scale
        soft = obj.modifiers.new('smooth', 'SMOOTH')
        soft.factor, soft.iterations = 0.5, smooth
        dg = bpy.context.evaluated_depsgraph_get()
        count = sum(len(p.vertices) - 2 for p in obj.evaluated_get(dg).data.polygons)
        thin = obj.modifiers.new('decimate', 'DECIMATE')
        thin.ratio = min(1, tris / count)
        dg = bpy.context.evaluated_depsgraph_get()
        out = obj.evaluated_get(dg).data
        shape = ([v.co.copy() for v in out.vertices], [list(p.vertices) for p in out.polygons])
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)
        return self.add(outward(*shape), mat, bones, **kw)

    def on(self, part, rows, mat, lift=0.004, cols=2, back=False, **kw):
        """Flat piece laid on a garment, seen from the front (or back): rows of (y, x from, x to)."""
        bvh = BVHTree.FromPolygons(part['verts'], part['faces'])
        d = Vector((0, 0, 1 if back else -1))
        verts = []
        # Fine enough to follow the curve of the body
        close = 0.032 * self.rig.scale
        cols = max(cols, math.ceil(max(abs(r[2] - r[1]) for r in rows) / close))
        fine = [rows[0]]
        for a, b in zip(rows, rows[1:]):
            n = max(1, math.ceil(abs(b[0] - a[0]) / close))
            fine += [tuple(lerp(a[i], b[i], k / n) for i in range(3)) for k in range(1, n + 1)]
        rows = fine
        for y, x0, x1 in rows:
            for i in range(cols + 1):
                p = Vector((lerp(x0, x1, i / cols), y, 0)) - d * 0.6
                hit, normal, _, _ = bvh.ray_cast(p, d, 1.2)
                if hit is None:
                    hit, normal, _, _ = bvh.find_nearest(p + d * 0.45)
                verts.append(hit - d * lift + normal * lift * 0.5)
        n = cols + 1
        faces = [[r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i]
                 for r in range(len(rows) - 1) for i in range(cols)]
        a, b, c = (verts[i] for i in faces[0][:3])
        if (b - a).cross(c - a).dot(d) > 0:
            faces = [f[::-1] for f in faces]
        return self.add((verts, faces), mat, part['bones'], weights=part['weights'], **kw)

    def weigh(self, part, p):
        if part['weights']:
            return part['weights'](p)
        bones = part['bones']
        if isinstance(bones, str):
            return {bones: 1.0}
        out = {}
        for bone in bones:
            a, b = self.rig.segments[bone]
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
            d = (p - a - ab * t).length / (REACH[bone.partition('.')[0]] * self.rig.scale)
            out[bone] = (1 / max(d, 0.25)) ** 6
        best = sorted(out.items(), key=lambda kv: -kv[1])[:4]
        total = sum(w for _, w in best)
        return {b: w / total for b, w in best if w / total > 0.02}

    def finish(self, armature, far_tris=650, samples=32, shade=0.55):
        """Makes the detailed model and the simple one for far away, both with baked shade."""
        whole = BVHTree.FromPolygons(*self.joined(self.parts))
        near = self.build(self.name, self.parts, armature, whole, samples, shade)
        kept = [p for p in self.parts if p['far']]
        far = self.build(f'{self.name}_far', kept, armature, whole, 12, shade)
        count = sum(len(p.vertices) - 2 for p in far.data.polygons)
        thin = far.modifiers.new('decimate', 'DECIMATE')
        thin.ratio = min(1, far_tris / count)
        dg = bpy.context.evaluated_depsgraph_get()
        # The skeleton is in its rest pose here, so only the thinning is baked in
        mesh = bpy.data.meshes.new_from_object(far.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        far.modifiers.remove(thin)
        old, far.data = far.data, mesh
        bpy.data.meshes.remove(old)
        mesh.name = far.name
        mesh.validate()
        return near, far

    @staticmethod
    def joined(parts):
        verts, faces = [], []
        for part in parts:
            base = len(verts)
            verts += [to_blender(v) for v in part['verts']]
            faces += [[base + i for i in f] for f in part['faces']]
        return verts, faces

    def build(self, name, parts, armature, whole, samples, shade):
        verts, faces = self.joined(parts)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        names = list(dict.fromkeys(p['mat'] for p in parts))
        for n in names:
            mesh.materials.append(material(n))
        mesh.polygons.foreach_set('material_index', [names.index(p['mat']) for p in parts for _ in p['faces']])
        mesh.shade_smooth()
        # Hard edges, by the angle each part asks for
        sharp = mesh.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
        angle_of = [p['angle'] for p in parts for _ in p['faces']]
        seen = {}
        for poly in mesh.polygons:
            for key in poly.edge_keys:
                seen.setdefault(key, []).append(poly)
        for e in mesh.edges:
            pair = seen.get(e.key, ())
            if len(pair) == 2 and pair[0].normal.angle(pair[1].normal, 0) > math.radians(angle_of[pair[0].index]):
                sharp.data[e.index].value = True

        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        for bone in BONES:
            obj.vertex_groups.new(name=bone)
        layer = mesh.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
        mesh.color_attributes.active_color = layer
        i = 0
        for part in parts:
            for p in part['verts']:
                for bone, w in self.weigh(part, p).items():
                    obj.vertex_groups[bone].add([i], w, 'REPLACE')
                light = lerp(1, occlusion(whole, verts[i], mesh.vertices[i].normal, True, samples, 0.5), shade)
                rgb = part['paint'](p) if part['paint'] else (1, 1, 1)
                layer.data[i].color = (*(min(1, c * light) for c in rgb), 1)
                i += 1
        obj.parent = armature
        obj.modifiers.new('Armature', 'ARMATURE').object = armature
        return obj


def make_armature(rig):
    data = bpy.data.armatures.new(rig.name)
    obj = bpy.data.objects.new(rig.name, data)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    for bone, parent in BONES.items():
        b = data.edit_bones.new(bone)
        head, tail = rig.segments[bone]
        b.head, b.tail = to_blender(head), to_blender(tail)
        b.align_roll(to_blender((0, 0, 1)) if abs((tail - head).normalized().z) < 0.7 else to_blender((0, 1, 0)))
        if parent:
            b.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type = 'STICK'
    return obj
