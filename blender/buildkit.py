"""Modelling helpers for build_landmarks.py.

Everything is authored in the game's map axes: world x and z in metres, y up, with y = 0 at the
ground under the landmark's centre. Faces are wound anticlockwise when seen from outside. A
landmark becomes one vertex-coloured mesh without normals: the game shades it flat.
"""

import math

import bpy

WHITE = 0xF4F3EE
GLASS = 0x33475A
GLASS_LIGHT = 0x6F8CA3
DARK = 0x2B2F35
SINK = 1.5  # walls continue this far below the lowest ground around the footprint
LAYER = 0.04  # gap between flat layers on a wall, wide enough not to flicker from afar


def srgb_to_linear(color):
    out = []
    for shift in (16, 8, 0):
        c = ((color >> shift) & 255) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def shade(color, factor):
    return sum(min(255, int(((color >> s) & 255) * factor)) << s for s in (16, 8, 0))


def lerp(p, q, t):
    return tuple(a + (b - a) * t for a, b in zip(p, q))


def dist(p, q):
    return math.hypot(q[0] - p[0], q[1] - p[1])


def ring(poly):
    """The footprint ordered so that each edge runs left to right for somebody facing it outside."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    pts = [tuple(p) for p in poly]
    return pts if area < 0 else pts[::-1]


def offset(poly, d):
    """Moves every edge of a ring outwards by d (inwards if negative), with mitred corners."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n]
        l1, l2 = dist(a, b) or 1, dist(b, c) or 1
        n1 = (-(b[1] - a[1]) / l1, (b[0] - a[0]) / l1)
        n2 = (-(c[1] - b[1]) / l2, (c[0] - b[0]) / l2)
        k = max(0.35, 1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((b[0] + (n1[0] + n2[0]) * d / k, b[1] + (n1[1] + n2[1]) * d / k))
    return out


def inside(x, z, poly):
    hit = False
    for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
        if (az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax:
            hit = not hit
    return hit


class Frame:
    """Local plan axes: a runs along the building from `origin`, b to its left-hand side."""

    def __init__(self, origin, towards):
        length = dist(origin, towards)
        self.o = origin
        self.d = ((towards[0] - origin[0]) / length, (towards[1] - origin[1]) / length)

    def p(self, a, b):
        return (self.o[0] + self.d[0] * a - self.d[1] * b, self.o[1] + self.d[1] * a + self.d[0] * b)

    def rect(self, a0, a1, b0, b1):
        return ring([self.p(a0, b0), self.p(a1, b0), self.p(a1, b1), self.p(a0, b1)])

    def ngon(self, a, b, r, n, turn=0.5):
        """Regular polygon with inradius r; with turn 0.5 one side faces along the axis."""
        rr = r / math.cos(math.pi / n)
        angles = [2 * math.pi * (i + turn) / n for i in range(n)]
        return ring([self.p(a + rr * math.cos(t), b + rr * math.sin(t)) for t in angles])


def outline(w, h, kind, steps=8):
    """Opening outline around (0, 0) at the middle of its sill: rect, round or pointed head."""
    hw = w / 2
    if kind == 'rect':
        return [(-hw, 0), (hw, 0), (hw, h), (-hw, h)]
    pts = [(-hw, 0), (hw, 0)]
    if kind == 'round':
        spring = h - hw
        pts += [(hw * math.cos(math.pi * i / steps), spring + hw * math.sin(math.pi * i / steps)) for i in range(steps + 1)]
    else:  # pointed: two arcs struck from the opposite springing points
        spring = h - w * math.sqrt(3) / 2
        half = steps // 2
        pts += [(-hw + w * math.cos(math.pi / 3 * i / half), spring + w * math.sin(math.pi / 3 * i / half)) for i in range(half + 1)]
        pts += [(hw - w * math.cos(math.pi / 3 * i / half), spring + w * math.sin(math.pi / 3 * i / half)) for i in range(half - 1, -1, -1)]
    return pts


class Model:
    def __init__(self, spec):
        self.id = spec['id']
        self.cx, self.cz = spec['x'], spec['z']
        self.grid = spec['ground']
        self.parts = [ring(p['polygon']) for p in spec['parts']]
        self.index = {}
        self.verts, self.colors, self.faces = [], [], []
        self.solids = []

    def ground(self, x, z):
        g = self.grid
        fx = min(max((x - g['x0']) / g['step'], 0), g['nx'] - 1.001)
        fz = min(max((z - g['z0']) / g['step'], 0), g['nz'] - 1.001)
        i, j = int(fx), int(fz)
        u, v = fx - i, fz - j
        h, n = g['heights'], g['nx']
        top = h[j * n + i] * (1 - u) + h[j * n + i + 1] * u
        low = h[(j + 1) * n + i] * (1 - u) + h[(j + 1) * n + i + 1] * u
        return top * (1 - v) + low * v

    def ground_range(self, poly):
        levels = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            for t in (0, 0.25, 0.5, 0.75):
                levels.append(self.ground(*lerp(a, b, t)))
        return min(levels), sum(levels) / len(levels), max(levels)

    def face(self, pts, color, towards=None):
        """Adds a face from (x, y, z) points; `towards` flips it to look that way if needed."""
        if towards:
            nx = ny = nz = 0
            for (ax, ay, az), (bx, by, bz) in zip(pts, pts[1:] + pts[:1]):
                nx += (ay - by) * (az + bz)
                ny += (az - bz) * (ax + bx)
                nz += (ax - bx) * (ay + by)
            if nx * towards[0] + ny * towards[1] + nz * towards[2] < 0:
                pts = pts[::-1]
        idx = []
        for x, y, z in pts:
            key = (round(x, 3), round(y, 3), round(z, 3), color)
            if key not in self.index:
                self.index[key] = len(self.verts)
                self.verts.append((x - self.cx, -(z - self.cz), y))
                self.colors.append(color)
            if not idx or idx[-1] != self.index[key]:
                idx.append(self.index[key])
        if len(set(idx)) == len(idx) >= 3:
            self.faces.append(idx)

    def solid(self, poly, top):
        """Marks a volume so that windows hidden behind it are left out."""
        self.solids.append((poly, top))

    def hidden(self, x, y, z):
        return y < self.ground(x, z) or any(y < top and inside(x, z, poly) for poly, top in self.solids)

    def wall(self, a, b, base):
        length = dist(a, b)
        right = ((b[0] - a[0]) / length, 0, (b[1] - a[1]) / length)
        return Plane(self, (a[0], base, a[1]), right, (0, 1, 0), length)

    def walls(self, poly, base):
        return [self.wall(a, b, base) for a, b in zip(poly, poly[1:] + poly[:1])]

    def extrude(self, poly, y0, y1, color, top=None, bottom=None):
        for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
            self.face([(ax, y0, az), (bx, y0, bz), (bx, y1, bz), (ax, y1, az)], color)
        if top is not None:
            self.face([(x, y1, z) for x, z in poly], top, (0, 1, 0))
        if bottom is not None:
            self.face([(x, y0, z) for x, z in poly], bottom, (0, -1, 0))

    def band(self, poly, y0, y1, out, color):
        """A cornice or string course: a ring standing proud of the walls by `out`."""
        outer = offset(poly, out)
        self.extrude(outer, y0, y1, color)
        n = len(poly)
        for y, up in ((y1, 1), (y0, -1)):
            for i in range(n):
                j = (i + 1) % n
                a, b, c, d = poly[i], poly[j], outer[j], outer[i]
                self.face([(p[0], y, p[1]) for p in (a, b, c, d)], color, (0, up, 0))

    def flat_roof(self, poly, y, color, coping, parapet=0.7, thick=0.35):
        """Roof slab behind a parapet whose top is at `y` + `parapet`."""
        inner = offset(poly, -thick)
        self.face([(x, y, z) for x, z in inner], color, (0, 1, 0))
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            a, b = inner[i], inner[j]
            self.face([(b[0], y, b[1]), (a[0], y, a[1]), (a[0], y + parapet, a[1]), (b[0], y + parapet, b[1])], coping)
            o1, o2 = poly[i], poly[j]
            self.face([(p[0], y + parapet, p[1]) for p in (o1, o2, b, a)], coping, (0, 1, 0))

    def box(self, frame, a0, a1, b0, b1, y0, y1, color, top=None):
        self.extrude(frame.rect(a0, a1, b0, b1), y0, y1, color, color if top is None else top, color)

    def spire(self, poly, y0, y1, color):
        cx = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
            self.face([(ax, y0, az), (bx, y0, bz), (cx, y1, cz)], color)

    def cross(self, frame, a, b, y, size, color=0x3A3D40):
        t = size * 0.06
        self.box(frame, a - t, a + t, b - t, b + t, y, y + size, color)
        self.box(frame, a - t, a + t, b - size * 0.3, b + size * 0.3, y + size * 0.6, y + size * 0.72, color)

    def pitched(self, quad, y, h, color, over=0.4, hips=(1, 1), gable=None, eave=WHITE):
        """Gable or hipped roof on four corners. `hips` gives each end's hip run as a share of half
        the width (0 is a gable wall). Returns the two long slopes for skylights and dormers."""
        q = ring(quad)
        if dist(q[0], q[1]) < dist(q[1], q[2]):
            q = q[1:] + q[:1]
        o = offset(q, over)
        half = (dist(q[1], q[2]) + dist(q[3], q[0])) / 4
        length = (dist(q[0], q[1]) + dist(q[2], q[3])) / 2
        # The end next to q[1]/q[2] is hips[1], the end next to q[3]/q[0] is hips[0]
        m0, m1 = lerp(o[3], o[0], 0.5), lerp(o[1], o[2], 0.5)
        total = dist(m0, m1)
        r0 = lerp(m0, m1, min(0.5, hips[0] * (half + over) / total))
        r1 = lerp(m1, m0, min(0.5, hips[1] * (half + over) / total))
        slab = 0.22
        self.extrude(o, y, y + slab, eave, None, eave)
        top = y + slab
        p = [(x, top, z) for x, z in o]
        a, b = (r0[0], top + h, r0[1]), (r1[0], top + h, r1[1])
        up = (0, 1, 0)
        self.face([p[0], p[1], b, a], color, up)
        self.face([p[2], p[3], a, b], color, up)
        for corner1, corner2, apex, hip in ((p[1], p[2], b, hips[1]), (p[3], p[0], a, hips[0])):
            self.face([corner1, corner2, apex], color if hip else (gable or eave), None)
        return [Plane.slope(self, p[0], p[1], a, b, length), Plane.slope(self, p[2], p[3], b, a, length)]

    def vault(self, frame, a0, a1, half, y, h, color, ends, steps=10, b=0.0):
        """Barrel vault along the frame's axis."""
        arc = [(b - half * math.cos(math.pi * i / steps), y + h * math.sin(math.pi * i / steps)) for i in range(steps + 1)]
        for (b0, y0), (b1, y1) in zip(arc, arc[1:]):
            pts = [(a0, b0, y0), (a1, b0, y0), (a1, b1, y1), (a0, b1, y1)]
            self.face([(frame.p(a, bb)[0], yy, frame.p(a, bb)[1]) for a, bb, yy in pts], color, (0, 1, 0))
        for a, sign in ((a0, -1), (a1, 1)):
            pts = [(frame.p(a, bb)[0], yy, frame.p(a, bb)[1]) for bb, yy in arc]
            self.face(pts, ends, (frame.d[0] * sign, 0, frame.d[1] * sign))

    def to_object(self, material):
        mesh = bpy.data.meshes.new(self.id)
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
        cache = {}
        for i, color in enumerate(self.colors):
            if color not in cache:
                cache[color] = (*srgb_to_linear(color), 1)
            layer.data[i].color = cache[color]
        mesh.color_attributes.active_color = layer
        mesh.color_attributes.render_color_index = 0
        mesh.materials.append(material)
        obj = bpy.data.objects.new(self.id, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


class Plane:
    """A wall or roof slope. u runs to the viewer's right, v up the surface, out towards the viewer."""

    def __init__(self, model, origin, right, up, length):
        self.m, self.o, self.r, self.up, self.length = model, origin, right, up, length
        self.n = (
            right[1] * up[2] - right[2] * up[1],
            right[2] * up[0] - right[0] * up[2],
            right[0] * up[1] - right[1] * up[0],
        )

    @staticmethod
    def slope(model, left, right, top_left, top_right, length):
        r = tuple((b - a) / math.dist(left, right) for a, b in zip(left, right))
        mid, top = lerp(left, right, 0.5), lerp(top_left, top_right, 0.5)
        rise = tuple(b - a for a, b in zip(mid, top))
        along = sum(a * b for a, b in zip(rise, r))
        rise = tuple(a - along * b for a, b in zip(rise, r))
        size = math.hypot(*rise)
        plane = Plane(model, left, r, tuple(c / size for c in rise), math.dist(left, right))
        plane.height = size
        return plane

    def moved(self, out, base=None):
        """The same wall further out, for details on a projecting bay."""
        x, y, z = self.pt(0, 0, out)
        return Plane(self.m, (x, y if base is None else base, z), self.r, self.up, self.length)

    def pt(self, u, v, out=0.0):
        return tuple(self.o[i] + self.r[i] * u + self.up[i] * v + self.n[i] * out for i in range(3))

    def shape(self, u, v, pts, out, color):
        self.m.face([self.pt(u + du, v + dv, out) for du, dv in pts], color)

    def rect(self, u, v, w, h, out, color):
        """Flat panel centred on u, standing on v."""
        self.shape(u, v, outline(w, h, 'rect'), out, color)

    def disc(self, u, v, r, out, color, steps=16):
        self.shape(u, v, [(r * math.cos(2 * math.pi * i / steps), r * math.sin(2 * math.pi * i / steps)) for i in range(steps)], out, color)

    def block(self, u, v, w, h, out, color, back=0.0):
        """Solid box on the wall, reaching from `back` to `out`."""
        a, b, c, d = [(u + du, v + dv) for du, dv in outline(w, h, 'rect')]
        f = [self.pt(x, y, out) for x, y in (a, b, c, d)]
        k = [self.pt(x, y, back) for x, y in (a, b, c, d)]
        self.m.face(f, color)
        for i in range(4):
            j = (i + 1) % 4
            self.m.face([f[j], f[i], k[i], k[j]], color)

    def arch(self, u, v, w, h, kind, thick, out, color, steps=10):
        """Raised surround that follows the head and jambs of an opening."""
        inner, outer = outline(w, h, kind, steps)[1:], outline(w + 2 * thick, h + thick, kind, steps)[1:]
        inner, outer = inner + [(-w / 2, 0)], outer + [(-w / 2 - thick, 0)]
        for (i0, i1), (o0, o1) in zip(zip(inner, inner[1:]), zip(outer, outer[1:])):
            front = [self.pt(u + x, v + y, out) for x, y in (i0, o0, o1, i1)]
            self.m.face(front, color)
            self.m.face([self.pt(u + o0[0], v + o0[1], out), self.pt(u + o0[0], v + o0[1]), self.pt(u + o1[0], v + o1[1]), self.pt(u + o1[0], v + o1[1], out)], color)
            self.m.face([self.pt(u + i1[0], v + i1[1], out), self.pt(u + i1[0], v + i1[1]), self.pt(u + i0[0], v + i0[1]), self.pt(u + i0[0], v + i0[1], out)], color)

    def window(self, u, v, w, h, kind='rect', trim=None, thick=0.18, frame=WHITE, glass=GLASS, grid=(2, 2), sill=None, bar=0.09, check=True):
        """Framed window: optional coloured surround, frame, panes and sill."""
        if check:
            x, y, z = self.pt(u, v + 0.15, 0.45)
            if self.m.hidden(x, y, z):
                return False
        if trim is not None:
            self.shape(u, v - thick * 0.6, outline(w + 2 * thick, h + thick * 1.6, kind), LAYER, trim)
        self.shape(u, v, outline(w, h, kind), 2 * LAYER, frame)
        cols, rows = grid
        rect_h = h if kind == 'rect' else h - w * (0.5 if kind == 'round' else math.sqrt(3) / 2)
        pw = (w - bar * (cols + 1)) / cols
        ph = (rect_h - bar * (rows + (1 if kind == 'rect' else 0))) / rows
        for i in range(cols):
            for j in range(rows):
                self.rect(u - w / 2 + bar + pw / 2 + i * (pw + bar), v + bar + j * (ph + bar), pw, ph, 3 * LAYER, glass)
        if kind != 'rect':
            head = [p for p in outline(w - 2 * bar, h - bar, kind)[2:]]
            base = rect_h + bar * 0.5
            head = [(p[0], max(p[1], base)) for p in head]
            self.shape(u, v, head, 3 * LAYER, glass)
        if sill is not None:
            self.block(u, v - 0.14, w + 0.35, 0.12, 0.22, sill)
        return True

    def spots(self, spacing, margin=1.0, count=None):
        room = self.length - 2 * margin
        n = count or max(1, round(room / spacing))
        if room < spacing * 0.6:
            return []
        return [margin + room * (i + 0.5) / n for i in range(n)]

    def row(self, v, w, h, spacing, margin=1.0, count=None, skip=(), **style):
        """A row of evenly spaced windows, leaving out the (u0, u1) spans in `skip`."""
        for u in self.spots(spacing, margin, count):
            if not any(a - w / 2 < u < b + w / 2 for a, b in skip):
                self.window(u, v, w, h, **style)

    def door(self, u, w, h, kind='rect', color=0x5A3826, trim=None, thick=0.25, glazed=False, steps_color=0xA9A59B, v=0.0):
        """Double door with steps down to the ground in front of it."""
        if trim is not None:
            self.arch(u, v, w, h, kind, thick, 0.16, trim)
        self.shape(u, v, outline(w, h, kind), 2 * LAYER, shade(color, 0.7))
        leaf_h = h - 0.25 if kind == 'rect' else h - w * (0.5 if kind == 'round' else 0.87)
        for side in (-1, 1):
            self.rect(u + side * w / 4, v + 0.06, w / 2 - 0.12, leaf_h - 0.1, 3 * LAYER, GLASS_LIGHT if glazed else color)
            if not glazed:
                self.rect(u + side * w / 4, v + leaf_h * 0.55, w / 2 - 0.45, leaf_h * 0.32, 4 * LAYER, shade(color, 0.8))
        self.steps(u, w + 1.0, v, steps_color)

    def steps(self, u, w, v, color):
        x, _, z = self.pt(u, 0, 1.0)
        drop = self.o[1] + v - self.m.ground(x, z)
        count = min(12, max(1, math.ceil(drop / 0.18)))
        for i in range(count):
            top = v - i * drop / count if drop > 0 else v
            self.block(u, top - 0.6 - max(drop, 0) / count, w + i * 0.3, 0.6 + max(drop, 0) / count, 0.9 + i * 0.32, color)

    def text(self, u, v, size, string, color, out=0.12):
        """Lettering centred on u with its baseline at v; size is the capital height in metres."""
        verts, faces, width, cap = glyphs(string)
        k = size / cap
        for f in faces:
            self.m.face([self.pt(u + (verts[i][0] - width / 2) * k, v + verts[i][1] * k, out) for i in f], color)
        return width * k

    def sign(self, u, v, size, string, color, panel, pad=0.35, out=0.18):
        """Lettering on a raised panel."""
        _, _, width, cap = glyphs(string)
        w = width * size / cap + 2 * pad + size * 0.4
        self.block(u, v, w, size + 2 * pad, out, panel)
        self.text(u, v + pad, size, string, color, out + LAYER)


_glyphs = {}


def glyphs(string):
    if string not in _glyphs:
        curve = bpy.data.curves.new('text', 'FONT')
        curve.body = string
        curve.resolution_u = 2
        obj = bpy.data.objects.new('text', curve)
        bpy.context.scene.collection.objects.link(obj)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        mesh = obj.evaluated_get(depsgraph).to_mesh()
        verts = [(v.co.x, v.co.y) for v in mesh.vertices]
        left = min(x for x, _ in verts)
        faces = []
        for p in mesh.polygons:
            idx = list(p.vertices)
            area = sum(verts[a][0] * verts[b][1] - verts[b][0] * verts[a][1] for a, b in zip(idx, idx[1:] + idx[:1]))
            faces.append(idx if area > 0 else idx[::-1])
        verts = [(x - left, y) for x, y in verts]
        _glyphs[string] = (verts, faces, max(x for x, _ in verts), 0.7)
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(curve)
    return _glyphs[string]
