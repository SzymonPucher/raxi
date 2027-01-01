"""Modelling helpers shared by build_vehicles.py.

Everything is authored in the game's axes: X right, Y up (0 = road surface), Z back, so the car
drives towards -Z. Meshes are converted to Blender's Z-up axes when they become objects, and the
glTF exporter converts them back.
"""

import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# name: (sRGB hex, roughness, metallic)
PALETTE = {
    'Paint': (0xFFFFFF, 0.35, 0.0),
    'Glass': (0x1B2A36, 0.08, 0.0),
    'Roof': (0x101215, 0.15, 0.0),
    'Seal': (0x0C0D0F, 0.6, 0.0),
    'Seam': (0x08090A, 0.8, 0.0),
    'Trim': (0x1A1D21, 0.6, 0.0),
    'Cladding': (0x24282D, 0.8, 0.0),
    'Carbon': (0x202327, 0.4, 0.0),
    'Well': (0x0B0C0D, 0.9, 0.0),
    'Chrome': (0xD5DCE2, 0.15, 1.0),
    'Steel': (0x8E969E, 0.35, 0.8),
    'DarkMetal': (0x3B4148, 0.4, 0.8),
    'White': (0xF1F4F6, 0.4, 0.0),
    'Tire': (0x15171A, 0.9, 0.0),
    'Rim': (0xB4BCC4, 0.25, 0.9),
    'RimDark': (0x2B2F35, 0.4, 0.5),
    'LampHousing': (0x2A2F35, 0.3, 0.0),
    'LampClear': (0x98A3AC, 0.15, 0.4),
    'LampLens': (0xFFF6D8, 0.1, 0.0),
    'TailRed': (0xD81818, 0.2, 0.0),
    'TailDark': (0x5E0C0C, 0.2, 0.0),
    'Amber': (0xFF9A1A, 0.2, 0.0),
    'LensBlue': (0x14348F, 0.15, 0.0),
    'LensRed': (0x8A1220, 0.15, 0.0),
    'DiodeBlue': (0x5C8DFF, 0.2, 0.0),
    'DiodeRed': (0xFF5A66, 0.2, 0.0),
    'PoliceBlue': (0x1747C2, 0.35, 0.0),
    'PoliceLime': (0xC4F01C, 0.4, 0.0),
    'Display': (0x0D0F0C, 0.3, 0.0),
    'DisplayText': (0xFFC21A, 0.5, 0.0),
    # Surfaces the game lights or textures itself
    'Headlight': (0xFFF8D2, 0.1, 0.0),
    'Reverse': (0xE8F0F8, 0.1, 0.0),
    'BrakeLight': (0x770000, 0.2, 0.0),
    'BlinkerLeft': (0x553300, 0.2, 0.0),
    'BlinkerRight': (0x553300, 0.2, 0.0),
    'Checker': (0xF9C718, 0.4, 0.0),
    'Sign': (0xFFF5B8, 0.4, 0.0),
    'Plate': (0xF4F6F8, 0.4, 0.0),
    # Everything else is vertex-coloured and merged into this one
    'Details': (0xFFFFFF, 0.4, 0.0),
}
# Texture spot used by untextured faces: a blank part of the TAXI sign, so its sides stay cream
PLAIN_UV = (0.1, 0.5)
MAT_INDEX = {name: i for i, name in enumerate(PALETTE)}


def srgb_to_linear(hex_color):
    out = []
    for shift in (16, 8, 0):
        c = ((hex_color >> shift) & 255) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def get_material(name):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    hex_color, roughness, metallic = PALETTE[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes['Principled BSDF']
    rgb = srgb_to_linear(hex_color)
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    mat.diffuse_color = (*rgb, 1)
    if name == 'Details':
        attr = nodes.new('ShaderNodeVertexColor')
        attr.layer_name = 'Color'
        links.new(attr.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


def to_blender(p):
    return Vector((p[0], -p[2], p[1]))


def to_game(v):
    return Vector((v[0], v[2], -v[1]))


def lerp(a, b, t):
    return a + (b - a) * t


def curve(keys):
    """Monotone cubic through [(z, value), ...]: smooth, and never overshoots its keys."""
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0] * (n - 2) + [d[-1]]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1 = 2 * (xs[i + 1] - xs[i]) + (xs[i] - xs[i - 1])
            w2 = (xs[i + 1] - xs[i]) + 2 * (xs[i] - xs[i - 1])
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = max(j for j in range(n - 1) if xs[j] <= x)
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        t2, t3 = t * t, t * t * t
        return (
            (2 * t3 - 3 * t2 + 1) * ys[i]
            + (t3 - 2 * t2 + t) * h * m[i]
            + (-2 * t3 + 3 * t2) * ys[i + 1]
            + (t3 - t2) * h * m[i + 1]
        )

    return f


def stations(lo, hi, n, ends=0.0):
    """n+1 positions from lo to hi, packed towards both ends by `ends` (0 = even)."""
    out = []
    for i in range(n + 1):
        t = i / n
        s = 0.5 - 0.5 * math.cos(math.pi * t)
        out.append(lerp(lo, hi, lerp(t, s, ends)))
    return out


class Vehicle:
    """Collects the parts of one model, then bakes them into a single mesh object."""

    def __init__(self, name):
        self.name = name
        self.parts = []  # Blender objects
        self.surfaces = {}  # name -> BVH used to project lamps, seams and trims
        self.use_uv = False

    # -- mesh plumbing -------------------------------------------------------------------

    def add(self, verts, faces, mats, uvs=None, angle=35, fix_normals=False):
        """mats: one material name, or one per face. uvs: per-face lists of (u, v)."""
        mesh = bpy.data.meshes.new(f'{self.name}_part')
        mesh.from_pydata([to_blender(v) for v in verts], [], faces)
        for m in PALETTE:
            mesh.materials.append(get_material(m))
        if isinstance(mats, str):
            mats = [mats] * len(faces)
        mesh.polygons.foreach_set('material_index', [MAT_INDEX[m] for m in mats])
        if uvs:
            self.use_uv = True
            layer = mesh.uv_layers.new(name='UVMap')
            for poly, face_uv in zip(mesh.polygons, uvs):
                for li, uv in zip(poly.loop_indices, face_uv):
                    layer.data[li].uv = uv
        if fix_normals:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(mesh)
            bm.free()
        mesh.shade_smooth()
        mesh['angle'] = angle
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        self.parts.append(obj)
        return obj

    def add_surface(self, name, *objs):
        """Registers a snapshot of the parts as something lamps and seams can be projected onto."""
        verts, faces = [], []
        for obj in objs:
            base = len(verts)
            verts += [to_game(v.co) for v in obj.data.vertices]
            faces += [[base + i for i in p.vertices] for p in obj.data.polygons]
        self.surfaces[name] = BVHTree.FromPolygons(verts, faces)

    def cast(self, surface, p, direction):
        d = Vector(direction).normalized()
        bvh = self.surfaces[surface]
        hit, normal, _, _ = bvh.ray_cast(Vector(p) - d * 0.6, d, 3.0)
        if hit is None:
            hit, normal, _, _ = bvh.find_nearest(Vector(p))
        if normal.dot(d) > 0:
            normal = -normal
        return hit, normal

    def cut(self, obj, cutter):
        """Boolean difference; the cut faces keep the cutter's material."""
        mod = obj.modifiers.new('cut', 'BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.solver = 'EXACT'
        mod.material_mode = 'INDEX'
        mod.object = cutter
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        obj.modifiers.clear()
        mesh['angle'] = obj.data['angle']
        old, obj.data = obj.data, mesh
        bpy.data.meshes.remove(old)
        self.parts.remove(cutter)
        bpy.data.objects.remove(cutter)

    # -- shapes --------------------------------------------------------------------------

    def body(self, zs, ring, mat, angle=35, refine=1, warp=None, cap_cols=1):
        """Lofts half cross-sections ring(z) = [(x, y), ...] (bottom centre to top centre).

        mat(j, z) names the material of ring segment j; j = -1 is the front cap, -2 the rear one.
        warp(x, y, z) can bend the result, e.g. to rake a flat front; cap_cols splits the end caps
        crosswise so that they can bend too.
        """
        halves = []
        for z in zs:
            pts = ring(z)
            if refine > 1:
                pts = smooth_ring(pts, refine)
            halves.append(pts)
        n = len(halves[0])
        count = 2 * n - 2
        verts, faces, mats = [], [], []
        for z, half in zip(zs, halves):
            verts += [(x, y, z) for x, y in half]
            verts += [(-x, y, z) for x, y in reversed(half[1:-1])]
        for i in range(len(zs) - 1):
            zm = (zs[i] + zs[i + 1]) / 2
            for j in range(count):
                k = (j + 1) % count
                a, b = i * count, (i + 1) * count
                faces.append([a + j, a + k, b + k, b + j])
                seg = j if j < n - 1 else count - 1 - j
                mats.append(mat(seg // refine, zm))
        for base, tag, z in ((0, -1, zs[0]), ((len(zs) - 1) * count, -2, zs[-1])):
            rows = []
            for j in range(n):
                right, left = base + j, base + (count - j) % count
                if right == left:
                    rows.append([right] * (cap_cols + 1))
                    continue
                x, y, _ = verts[right]
                inner = range(len(verts), len(verts) + cap_cols - 1)
                verts += [(lerp(x, -x, k / cap_cols), y, z) for k in range(1, cap_cols)]
                rows.append([right, *inner, left])
            for a, b in zip(rows, rows[1:]):
                for k in range(cap_cols):
                    quad = list(dict.fromkeys([a[k], b[k], b[k + 1], a[k + 1]]))
                    if len(quad) > 2:
                        faces.append(quad)
                        mats.append(mat(tag, z))
        if warp:
            verts = [warp(*v) for v in verts]
        return self.add(verts, faces, mats, angle=angle, fix_normals=True)

    def cabin(self, points, segs, roof_mat, crown=0.05, rows=(0, 0.05, 0.35, 0.65, 0.95, 1), inset=0.014,
              recess=0.008, angle=32, roof_rings=(0.93, 0.75, 0.4), pillar='Paint', roof_from=0.95):
        """Greenhouse lofted from belt line to roof edge.

        points: half loop from windscreen centre to rear-glass centre, each
                (bottom xyz, top xyz, bulge xyz). segs[i] between points i and i+1 is a glass
                group name, None for bodywork, or '#Name' for a pillar in another material.
                Centre groups (ending in *) span both sides.
        """
        n = len(points)
        count = 2 * n - 2
        loop = list(points) + [
            tuple((-p[0], p[1], p[2]) for p in pt) for pt in reversed(points[1:-1])
        ]
        verts, faces, mats, groups = [], [], [], {}
        for t in rows:
            s = math.sin(math.pi * t)
            for b, tp, bulge in loop:
                verts.append(tuple(lerp(b[k], tp[k], t) + bulge[k] * s for k in range(3)))
        for r in range(len(rows) - 1):
            mid = (rows[r] + rows[r + 1]) / 2
            for j in range(count):
                k = (j + 1) % count
                seg = j if j < n - 1 else count - 1 - j
                group = segs[seg]
                if group and group[0] == '#':
                    mats.append(group[1:] if r < len(rows) - 2 else pillar)
                elif group and 0 < r < len(rows) - 2:
                    centre = group.endswith('*')
                    key = group if centre else f'{group}{"R" if j < n - 1 else "L"}'
                    groups.setdefault(key, []).append(len(faces))
                    mats.append('Glass')
                else:
                    mats.append(roof_mat if mid > roof_from else pillar)
                faces.append([r * count + j, r * count + k, (r + 1) * count + k, (r + 1) * count + j])
        top = [verts[(len(rows) - 1) * count + j] for j in range(count)]
        zc = (min(p[2] for p in top) + max(p[2] for p in top)) / 2
        peak = max(p[1] for p in top)
        prev = (len(rows) - 1) * count
        for s in roof_rings:
            base = len(verts)
            verts += [(p[0] * s, lerp(peak, p[1], s * s) + crown * (1 - s * s), zc + (p[2] - zc) * s) for p in top]
            for j in range(count):
                k = (j + 1) % count
                faces.append([prev + j, prev + k, base + k, base + j])
                mats.append(roof_mat)
            prev = base
        for j in range(n - 1):
            quad = list(dict.fromkeys([j, j + 1, (count - j - 1) % count, (count - j) % count]))
            faces.append([prev + q for q in quad])
            mats.append(roof_mat)

        obj = self.add(verts, faces, mats, angle=angle)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        # An open shell can come out inside-out: the roof must face up.
        bm.faces.ensure_lookup_table()
        if bm.faces[-1].normal.z < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        glass = {key: [bm.faces[i] for i in ids] for key, ids in groups.items()}
        for faces_ in glass.values():
            seal = bmesh.ops.inset_region(bm, faces=faces_, thickness=inset, depth=-recess, use_even_offset=True)
            for f in seal['faces']:
                f.material_index = MAT_INDEX['Seal']
        bm.to_mesh(obj.data)
        bm.free()
        return obj

    def patch(self, surface, corners, direction, mat, off=0.006, nu=4, nv=2, rounded=0.0, mirror=True,
              side_mat=None, uv=None, angle=35):
        """Projects a quad (given corner by corner, starting where uv is 0, 0) onto a surface.
        off is how far it stands proud of the paint."""
        bl, br, tr, tl = (Vector(c) for c in corners)
        grid = []
        for iv in range(nv + 1):
            for iu in range(nu + 1):
                u, v = 2 * iu / nu - 1, 2 * iv / nv - 1
                ru = u * math.sqrt(1 - rounded * v * v / 2)
                rv = v * math.sqrt(1 - rounded * u * u / 2)
                s, t = (ru + 1) / 2, (rv + 1) / 2
                hit, normal = self.cast(surface, bl.lerp(br, s).lerp(tl.lerp(tr, s), t), direction)
                grid.append(hit + normal * off)
        self.project(surface, grid, nu, nv, direction, mat, off, mirror, side_mat, uv, angle)

    def panel(self, surface, rows, z, direction, mat, off=0.006, nu=10, side_mat=None, angle=35):
        """Projects a symmetrical outline given as [(y, half width, bow), ...] from the bottom up.
        y is the height at the outer ends; bow is how much higher the row is in the middle."""
        grid = []
        for y, w, bow in rows:
            for iu in range(nu + 1):
                t = 2 * iu / nu - 1
                hit, normal = self.cast(surface, (w * t, y + bow * (1 - t * t), z), direction)
                grid.append(hit + normal * off)
        self.project(surface, grid, nu, len(rows) - 1, direction, mat, off, False, side_mat, None, angle)

    def blade(self, surface, low, high, direction, mat, off=0.006, nu=8, nv=2, u=(0, 1), v=(0, 1), mirror=True,
              side_mat=None, angle=35):
        """Projects the area between two smooth edge lines, e.g. a lamp that ends in a point.
        u and v pick a part of it (along and across), so that lenses can follow their housing."""
        edges = [[curve([(i / (len(line) - 1), p[k]) for i, p in enumerate(line)]) for k in range(3)]
                 for line in (low, high)]
        grid = []
        for iv in range(nv + 1):
            for iu in range(nu + 1):
                s, t = lerp(*u, iu / nu), lerp(*v, iv / nv)
                hit, normal = self.cast(surface, [lerp(lo(s), hi(s), t) for lo, hi in zip(*edges)], direction)
                grid.append(hit + normal * off)
        self.project(surface, grid, nu, nv, direction, mat, off, mirror, side_mat, None, angle)

    def project(self, surface, grid, nu, nv, direction, mat, off, mirror, side_mat, uv, angle):
        """Lifts a grid of projected points clear of the surface and turns it into faces."""
        row = nu + 1
        links = [(i, i + 1) for i in range(len(grid)) if (i + 1) % row]
        links += [(i, i + row) for i in range(len(grid) - row)]
        links += [(i, i + row + 1) for i in range(len(grid) - row) if (i + 1) % row]
        links += [(i + 1, i + row) for i in range(len(grid) - row) if (i + 1) % row]
        self.lift(surface, grid, links, direction, off)
        self.sheet(grid, nu, nv, direction, mat, off, mirror, side_mat, uv, angle)

    def sheet(self, grid, nu, nv, direction, mat, off, mirror, side_mat, uv, angle):
        """Turns a projected grid into faces, with a rim down to the paint when it stands proud.
        mat can be a (right, left) pair."""
        row = nu + 1
        right_mat, left_mat = mat if isinstance(mat, tuple) else (mat, mat)
        for side in ((1, -1) if mirror else (1,)):
            verts, faces, mats, uvs = [(q.x * side, q.y, q.z) for q in grid], [], [], []
            face_mat = right_mat if side > 0 else left_mat
            facing = Vector((direction[0] * side, direction[1], direction[2])).normalized()
            across, up = Vector(verts[nu]) - Vector(verts[0]), Vector(verts[row * nv]) - Vector(verts[0])
            flip = across.cross(up).dot(facing) > 0
            for iv in range(nv):
                for iu in range(nu):
                    a = iv * row + iu
                    f = [a, a + 1, a + row + 1, a + row]
                    fuv = [(iu / nu, iv / nv), ((iu + 1) / nu, iv / nv),
                           ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv)]
                    if uv:
                        fuv = [(lerp(uv[0], uv[2], x), lerp(uv[1], uv[3], y)) for x, y in fuv]
                    if flip:
                        f, fuv = f[::-1], fuv[::-1]
                    faces.append(f)
                    uvs.append(fuv)
                    mats.append(face_mat)
            if off > 0.007:
                rim = ([i for i in range(nu)] + [nu + row * i for i in range(nv)]
                       + [row * nv + i for i in range(nu, 0, -1)] + [row * i for i in range(nv, 0, -1)])
                base = len(verts)
                for i in rim:
                    verts.append(tuple(Vector(verts[i]) + facing * (off + 0.02)))
                for i in range(len(rim)):
                    k = (i + 1) % len(rim)
                    f = [rim[k], rim[i], base + i, base + k]
                    faces.append(f[::-1] if flip else f)
                    uvs.append([(0, 0)] * 4)
                    mats.append(side_mat or face_mat)
            self.add(verts, faces, mats, uvs=uvs if uv else None, angle=angle)

    def lift(self, surface, points, links, direction, off):
        """Pushes projected points out until the straight lines between them clear the bodywork."""
        d = Vector(direction).normalized()
        for _ in range(3):
            push = [0.0] * len(points)
            for a, b in links:
                for t in (0.25, 0.5, 0.75):
                    p = points[a].lerp(points[b], t)
                    hit = self.surfaces[surface].ray_cast(p - d * 0.4, d, 1.0)[0]
                    if hit:
                        need = (p - hit).dot(d) + off * 0.75
                        push[a] = max(push[a], min(need, 0.06))
                        push[b] = max(push[b], min(need, 0.06))
            for i, amount in enumerate(push):
                points[i] -= d * amount

    def rail(self, surface, points, direction, width, proud, mat='Chrome', step=0.05, mirror=True):
        """Raised trim strip along a polyline of (x, y, z). width and proud may be per point."""
        n = len(points)
        widths = width if isinstance(width, (list, tuple)) else [width] * n
        heights = proud if isinstance(proud, (list, tuple)) else [proud] * n
        samples = []
        for i in range(n - 1):
            a, b = Vector(points[i]), Vector(points[i + 1])
            k = max(1, round((b - a).length / step))
            for j in range(k + (i == n - 2)):
                t = j / k
                samples.append((a.lerp(b, t), lerp(widths[i], widths[i + 1], t), lerp(heights[i], heights[i + 1], t)))
        hits = [self.cast(surface, p, direction) for p, _, _ in samples]
        for side in ((1, -1) if mirror else (1,)):
            verts, faces = [], []
            for i, (hit, normal) in enumerate(hits):
                _, w, h = samples[i]
                ahead = hits[min(i + 1, len(hits) - 1)][0] - hits[max(i - 1, 0)][0]
                across = normal.cross(ahead).normalized() * (w / 2)
                for q in (hit - across - normal * 0.015, hit - across * 0.8 + normal * h,
                          hit + across * 0.8 + normal * h, hit + across - normal * 0.015):
                    verts.append((q.x * side, q.y, q.z))
            for i in range(len(hits) - 1):
                for k in range(3):
                    a = 4 * i + k
                    f = [a, a + 4, a + 5, a + 1]
                    faces.append(f if side > 0 else f[::-1])
            last = len(verts) - 4
            for f in ([0, 1, 2, 3], [last + 3, last + 2, last + 1, last]):
                faces.append(f if side > 0 else f[::-1])
            self.add(verts, faces, mat, angle=30)

    def seam(self, surface, points, direction, width=0.012, mat='Seam', off=0.005, step=0.07, mirror=True,
             closed=False):
        """Draws a panel gap: a thin ribbon projected onto the paint along a polyline."""
        pts = [Vector(p) for p in points]
        if closed:
            pts.append(pts[0])
        samples = []
        for a, b in zip(pts, pts[1:]):
            k = max(1, round((b - a).length / step))
            samples += [a.lerp(b, i / k) for i in range(k)]
        samples.append(pts[-1])
        hits = [self.cast(surface, p, direction) for p in samples]
        lifted = [hit + normal * off for hit, normal in hits]
        self.lift(surface, lifted, [(i, i + 1) for i in range(len(hits) - 1)], direction, off)
        for side in ((1, -1) if mirror else (1,)):
            verts, faces = [], []
            for i, (hit, normal) in enumerate(hits):
                ahead = hits[min(i + 1, len(hits) - 1)][0] - hits[max(i - 1, 0)][0]
                across = normal.cross(ahead).normalized() * (width / 2)
                for q in (lifted[i] - across, lifted[i] + across):
                    verts.append((q.x * side, q.y, q.z))
            for i in range(len(hits) - 1):
                f = [2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1]
                faces.append(f if side > 0 else f[::-1])
            self.add(verts, faces, mat)

    def arches(self, body, surface, wheels, radius, depth=0.36, half_width=1.0, lip=0.04, proud=0.012,
               lip_mat='Paint', segs=22, sill=0.2):
        """Cuts the wheel arches out of the body and frames each with a flared lip."""
        for zc, yc in wheels:
            for side in (1, -1):
                self.cut(body, self.cylinder((side * (half_width + 0.3 - (depth + 0.3) / 2), yc, zc), radius,
                                             depth + 0.3, 'Well', segs=segs * 2))
                a0 = math.asin(max(-0.95, min(0.95, (sill - yc) / (radius + lip))))
                verts, faces = [], []
                for i in range(segs + 1):
                    a = lerp(a0, math.pi - a0, i / segs)
                    c, s = math.cos(a), math.sin(a)
                    outer = self.cast(surface, (half_width + 0.1, yc + s * (radius + lip), zc + c * (radius + lip)),
                                      (-1, 0, 0))[0]
                    mid = self.cast(surface, (half_width + 0.1, yc + s * (radius + lip * 0.4),
                                              zc + c * (radius + lip * 0.4)), (-1, 0, 0))[0]
                    r = radius - 0.004
                    for x, rr in ((outer.x - 0.012, radius + lip), (outer.x + proud * 0.75, radius + lip * 0.86),
                                  (mid.x + proud, radius + lip * 0.35), (mid.x + proud * 0.8, r),
                                  (mid.x - 0.05, r)):
                        verts.append((x * side, yc + s * rr, zc + c * rr))
                for i in range(segs):
                    for k in range(4):
                        a = i * 5 + k
                        f = [a, a + 1, a + 6, a + 5]
                        faces.append(f if side > 0 else f[::-1])
                self.add(verts, faces, lip_mat, angle=50)

    def box(self, centre, size, mat, bevel=0.01, segs=1, taper=(1, 1), shift=(0, 0), rot=None, angle=40,
            mirror=False):
        """Bevelled box. taper/shift scale and slide the top face in x and z."""
        for side in ((1, -1) if mirror else (1,)):
            hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
            verts = [(sx * hx * (taper[0] if sy > 0 else 1) + (shift[0] if sy > 0 else 0), sy * hy,
                      sz * hz * (taper[1] if sy > 0 else 1) + (shift[1] if sy > 0 else 0))
                     for sy in (-1, 1) for sz in (-1, 1) for sx in (-1, 1)]
            verts = [rotate(v, rot) for v in verts]
            verts = [((v[0] + centre[0]) * side, v[1] + centre[1], v[2] + centre[2]) for v in verts]
            faces = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
            obj = self.add(verts, faces, mat, angle=angle, fix_normals=True)
            if bevel > 0:
                bm = bmesh.new()
                bm.from_mesh(obj.data)
                bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, affect='EDGES', profile=0.5,
                                 material=-1)
                bm.to_mesh(obj.data)
                bm.free()
        return obj

    def cylinder(self, centre, radius, length, mat, axis='x', segs=16, angle=40):
        return self.lathe([(0, -length / 2), (radius, -length / 2), (radius, length / 2), (0, length / 2)], mat,
                          centre=centre, axis=axis, segs=segs, angle=angle)

    def lathe(self, profile, mats, centre=(0, 0, 0), axis='x', segs=24, angle=35, flip=False):
        """Spins [(radius, along-axis), ...]; radius 0 closes the shape on the axis."""
        verts, rings, faces, fm = [], [], [], []
        for r, a in profile:
            if r <= 1e-6:
                rings.append([len(verts)])
                verts.append(axis_point(0, 0, a, axis, centre))
            else:
                rings.append(list(range(len(verts), len(verts) + segs)))
                for i in range(segs):
                    t = 2 * math.pi * i / segs
                    verts.append(axis_point(r * math.cos(t), r * math.sin(t), a, axis, centre))
        for s, (r0, r1) in enumerate(zip(rings, rings[1:])):
            for i in range(segs):
                k = (i + 1) % segs
                quad = [r0[i % len(r0)], r0[k % len(r0)], r1[k % len(r1)], r1[i % len(r1)]]
                quad = list(dict.fromkeys(quad))
                if len(quad) > 2:
                    faces.append(quad)
                    fm.append(mats if isinstance(mats, str) else mats[s])
        return self.add(verts, faces, fm, angle=angle, fix_normals=True)

    def plate(self, outline, y0, y1, mat, bevel=0.008, angle=35):
        """Flat panel from a plan-view half outline [(x, z), ...], mirrored across the centre line."""
        full = list(outline) + [(-x, z) for x, z in reversed(outline) if x > 1e-6]
        n = len(full)
        verts = [(x, y0, z) for x, z in full] + [(x, y1, z) for x, z in full]
        faces = [list(range(n)), list(range(n, 2 * n))]
        faces += [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        obj = self.add(verts, faces, mat, angle=angle, fix_normals=True)
        if bevel > 0:
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
            bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect='EDGES', material=-1)
            bm.to_mesh(obj.data)
            bm.free()
        return obj

    def tube(self, points, radius, mat, segs=6):
        pts = [Vector(p) for p in points]
        verts, faces = [], []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized()
            b = d.cross(a)
            for k in range(segs):
                t = 2 * math.pi * k / segs
                verts.append(tuple(p + (a * math.cos(t) + b * math.sin(t)) * radius))
        for i in range(len(pts) - 1):
            for k in range(segs):
                q = (k + 1) % segs
                faces.append([i * segs + k, i * segs + q, (i + 1) * segs + q, (i + 1) * segs + k])
        faces += [list(range(segs)), [len(verts) - segs + k for k in range(segs)]]
        self.add(verts, faces, mat, fix_normals=True)

    def text(self, surface, body, centre, height, direction, mat, off=0.004, spacing=1.0, bold=0.0):
        """Flat lettering projected onto a surface, readable when looking along `direction`."""
        font = bpy.data.curves.new('text', 'FONT')
        font.body = body
        font.align_x, font.align_y = 'CENTER', 'CENTER'
        font.size = height * 1.4
        font.space_character = spacing
        font.offset = bold
        font.resolution_u = 2
        obj = bpy.data.objects.new('text', font)
        bpy.context.scene.collection.objects.link(obj)
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        d = Vector(direction).normalized()
        right = d.cross(Vector((0, 1, 0))).normalized()
        verts = []
        for v in mesh.vertices:
            p = Vector(centre) + right * v.co.x + Vector((0, 1, 0)) * v.co.y
            hit, normal = self.cast(surface, p, d)
            verts.append(tuple(hit + normal * off))
        faces = [list(p.vertices) for p in mesh.polygons]
        a, b, c = (Vector(verts[i]) for i in faces[0][:3])
        if (b - a).cross(c - a).dot(d) > 0:
            faces = [f[::-1] for f in faces]
        self.add(verts, faces, mat)
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)

    # -- bake ----------------------------------------------------------------------------

    def bake(self, own_materials, occluders=(), ground=True, ao_strength=0.6, samples=48):
        """Joins the parts into one object with baked ambient occlusion in its vertex colours.

        Materials in own_materials stay separate; every other colour goes into 'Details'.
        """
        slots = [m for m in PALETTE if m in own_materials] + ['Details']
        verts, faces, mats, colors, uvs, sharp = [], [], [], [], [], []
        for obj in self.parts:
            mesh = obj.data
            mesh.set_sharp_from_angle(angle=math.radians(mesh['angle']))
            sharp_attr = mesh.attributes.get('sharp_edge')
            base = len(verts)
            verts += [v.co.copy() for v in mesh.vertices]
            if sharp_attr:
                for e in mesh.edges:
                    if sharp_attr.data[e.index].value:
                        sharp.append((base + e.vertices[0], base + e.vertices[1]))
            uv_layer = mesh.uv_layers.active
            for poly in mesh.polygons:
                name = mesh.materials[poly.material_index].name
                faces.append([base + i for i in poly.vertices])
                mats.append(slots.index(name if name in slots else 'Details'))
                colors.append((1, 1, 1) if name in slots else srgb_to_linear(PALETTE[name][0]))
                uvs.append([tuple(uv_layer.data[li].uv) if uv_layer else PLAIN_UV for li in poly.loop_indices])

        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(verts, [], faces)
        mesh.polygons.foreach_set('material_index', mats)
        for m in slots:
            mesh.materials.append(get_material(m))
        mesh.shade_smooth()
        attr = mesh.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
        lookup = {tuple(sorted(e.vertices)): e.index for e in mesh.edges}
        for pair in sharp:
            attr.data[lookup[tuple(sorted(pair))]].value = True
        if self.use_uv:
            layer = mesh.uv_layers.new(name='UVMap')
            for poly, face_uv in zip(mesh.polygons, uvs):
                for li, uv in zip(poly.loop_indices, face_uv):
                    layer.data[li].uv = uv

        occ_verts, occ_faces = list(verts), list(faces)
        for obj, matrices in occluders:
            for matrix in matrices:
                base = len(occ_verts)
                occ_verts += [matrix @ v.co for v in obj.data.vertices]
                occ_faces += [[base + i for i in p.vertices] for p in obj.data.polygons]
        bvh = BVHTree.FromPolygons(occ_verts, occ_faces)
        layer = mesh.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
        mesh.color_attributes.active_color = layer
        cache = {}
        normals = [n.vector.copy() for n in mesh.corner_normals]
        for poly, rgb in zip(mesh.polygons, colors):
            for li, vi in zip(poly.loop_indices, poly.vertices):
                n = normals[li]
                key = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if key not in cache:
                    cache[key] = occlusion(bvh, verts[vi], n, ground, samples)
                ao = lerp(1, cache[key], ao_strength)
                layer.data[li].color = (rgb[0] * ao, rgb[1] * ao, rgb[2] * ao, 1)

        for obj in self.parts:
            old = obj.data
            bpy.data.objects.remove(obj)
            bpy.data.meshes.remove(old)
        self.parts = []
        out = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(out)
        return out


def occlusion(bvh, p, n, ground, samples, reach=0.9):
    """Fraction of open sky above a surface point (1 = nothing nearby)."""
    t = n.orthogonal().normalized()
    b = n.cross(t)
    origin = p + n * 0.012
    total = 0.0
    for i in range(samples):
        r = math.sqrt((i + 0.5) / samples)
        a = i * 2.399963
        d = t * (r * math.cos(a)) + b * (r * math.sin(a)) + n * math.sqrt(1 - r * r)
        dist = bvh.ray_cast(origin, d, reach)[3]
        if ground and d.z < -1e-4:
            g = max(0.0, -origin.z / d.z)
            if g < reach and (dist is None or g < dist):
                dist = g
        total += 1 if dist is None else (dist / reach) ** 0.5
    return total / samples


def smooth_ring(pts, factor):
    """Catmull-Rom refinement of a cross-section, kept on the centre line at both ends."""
    ext = [(-pts[1][0], pts[1][1])] + list(pts) + [(-pts[-2][0], pts[-2][1])]
    out = []
    for i in range(1, len(pts)):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(factor):
            t = k / factor
            out.append(tuple(
                0.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t
                       + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
    out.append(tuple(pts[-1]))
    return [(max(0.0, x), y) for x, y in out]


def axis_point(u, v, a, axis, c):
    if axis == 'x':
        return (c[0] + a, c[1] + v, c[2] + u)
    if axis == 'y':
        return (c[0] + u, c[1] + a, c[2] + v)
    return (c[0] + u, c[1] + v, c[2] + a)


def rotate(v, rot):
    """rot = (degrees about x, y, z) in game axes."""
    if not rot:
        return v
    x, y, z = v
    for ang, ax in zip(rot, 'xyz'):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        if ax == 'x':
            y, z = y * c - z * s, y * s + z * c
        elif ax == 'y':
            x, z = x * c + z * s, -x * s + z * c
        else:
            x, y = x * c - y * s, x * s + y * c
    return (x, y, z)
