"""A small modelling language for the Mikołów streets.

A Model is a list of flat faces in the game's axes: x east, y up, z south, in metres. Every face shows
one picture from pictures.py, multiplied by a colour. Models become Blender objects (to_blender), and
export.py reads those objects back, so whatever is changed by hand in Blender reaches the game as well.

The name of a face's material says how the game draws it:

    Brick           always drawn
    Brick.near      only close to the camera: sills, gutters, steps
    Brick.mid       everywhere but far away: fences, shrubs, the full shape of a tree
    Foliage.far     only far away: the simple shape that stands in for a tree there
    Foliage.tint    takes the colour of the placed copy (kit parts only)
    Pickets         a cut-out; those are only drawn close to the camera
"""
import math
from contextlib import contextmanager

import numpy as np
import shapely
from shapely.geometry import Polygon

from pictures import CUTOUTS, GLOSSY, SURFACES

MIDDLE = 0.5          # the pictures average to half brightness, so colours are doubled when drawn


def linear(colour):
    """'rrggbb' (sRGB) -> linear floats."""
    out = []
    for i in (0, 2, 4):
        c = int(colour[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def mix(a, b, t):
    """Blends two 'rrggbb' colours."""
    return ''.join(f'{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}' for i in (0, 2, 4))


def scale(colour, k):
    """Makes an 'rrggbb' colour darker or lighter."""
    return ''.join(f'{min(255, max(0, round(int(colour[i:i + 2], 16) * k))):02x}' for i in (0, 2, 4))


def unit(v):
    n = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return v[0] / n, v[1] / n, v[2] / n


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def minus(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def add(a, b, k=1.0):
    return a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k


def normal_of(points):
    n = (0.0, 0.0, 0.0)
    for i in range(1, len(points) - 1):
        n = add(n, cross(minus(points[i], points[0]), minus(points[i + 1], points[0])))
    return unit(n) if n != (0.0, 0.0, 0.0) else (0.0, 1.0, 0.0)


class Model:
    def __init__(self, name, tier='solid', reach=''):
        """`tier` is 'solid', 'ground' (lies on the terrain and throws no shadow) or 'paint' (on the road), `reach` see `seen`."""
        self.name, self.tier, self.reach = name, tier, reach
        self.faces = []          # (points, uv, colours, material, normals)
        self.place()
        self.paint('Plain', 'ffffff')

    # -- state --------------------------------------------------------------------------------------

    def paint(self, picture, colour='ffffff', tint=False, turn=False):
        """Sets the look of the faces that follow; `turn` runs the texture the other way."""
        self.picture, self.tint, self.turn = picture, tint, turn
        self.tile = SURFACES.get(picture) or CUTOUTS.get(picture) or 1.0
        self.colour = linear(colour) if isinstance(colour, str) else colour
        return self

    @contextmanager
    def seen(self, reach):
        """The faces inside this block are only drawn 'near', up to a 'mid' distance, or only 'far' away; '' is always."""
        before, self.reach = self.reach, reach
        yield
        self.reach = before

    def place(self, x=0.0, y=0.0, z=0.0, yaw=0.0):
        """Everything that follows is turned about the vertical and moved. With yaw 0 the front looks south (+z)."""
        self.origin, self.cos, self.sin = (x, y, z), math.cos(yaw), math.sin(yaw)
        return self

    def _point(self, p):
        return (self.origin[0] + p[0] * self.cos + p[2] * self.sin, self.origin[1] + p[1],
                self.origin[2] - p[0] * self.sin + p[2] * self.cos)

    def _turned(self, n):
        return n[0] * self.cos + n[2] * self.sin, n[1], -n[0] * self.sin + n[2] * self.cos

    @property
    def material(self):
        return self.picture + (f'.{self.reach}' if self.reach else '') + ('.tint' if self.tint else '')

    # -- faces --------------------------------------------------------------------------------------

    def face(self, points, uv=None, shades=None, normals=None):
        """A flat face, anticlockwise from outside. `shades` darkens single corners or multiplies them by a colour,
        `uv` runs downwards."""
        n = normal_of(points)
        if uv is None:
            uv = self.project(points, n)
        if shades:
            shades = [k if isinstance(k, tuple) else (k, k, k) for k in shades]
            colours = [tuple(c * f for c, f in zip(self.colour, k)) for k in shades]
        else:
            colours = [self.colour] * len(points)
        self.faces.append(([self._point(p) for p in points], uv, colours, self.material,
                           [self._turned(m) for m in normals] if normals else None))

    def tuft(self, centre, right, size, turn, shade=1.0):
        """A bunch of leaves with an uneven outline on something upright. `right` is where its right side is as seen from the front,
        `turn` the angle by which the picture is rolled."""
        (x, y, z), (ux, uz), r = centre, right, size * 0.7071
        ring = [(x + ux * math.cos(turn + k * math.pi / 2) * r, y + math.sin(turn + k * math.pi / 2) * r, z + uz * math.cos(turn + k * math.pi / 2) * r) for k in range(4)]
        self.face(ring, [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)], [shade * (1.06 if p[1] > y else 0.86) for p in ring])

    def project(self, points, n):
        """Lays the picture on a face at its real size, upright on walls and along the slope on roofs."""
        if abs(n[1]) > 0.999:
            u, v = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        else:
            u = unit((n[2], 0.0, -n[0]))
            v = cross(u, n)
            v = (-v[0], -v[1], -v[2]) if v[1] > 0 else v
        out = [((p[0] * u[0] + p[1] * u[1] + p[2] * u[2]) / self.tile, (p[0] * v[0] + p[1] * v[1] + p[2] * v[2]) / self.tile)
               for p in points]
        if self.turn:
            out = [(b, a) for a, b in out]
        du, dv = math.floor(min(p[0] for p in out)), math.floor(min(p[1] for p in out))
        return [(a - du, b - dv) for a, b in out]

    def laid(self, ring, turn=0.0, fine=1.0):
        """The picture on flat ground, for corners (x, z): turned by `turn` radians, its pattern `fine` times smaller."""
        c, s = math.cos(turn) * fine / self.tile, math.sin(turn) * fine / self.tile
        uv = [(x * c + z * s, z * c - x * s) for x, z in ring]
        u, v = math.floor(min(a for a, _ in uv)), math.floor(min(b for _, b in uv))
        return [(a - u, b - v) for a, b in uv]

    def quad(self, a, b, c, d, uv=None, shades=None):
        self.face([a, b, c, d], uv, shades)

    def towards(self, points, direction, uv=None, shades=None, lit=None):
        """A face turned so that it looks in `direction`. It is lit as if it looked in the direction `lit`, if one is given."""
        n = normal_of(points)
        if n[0] * direction[0] + n[1] * direction[1] + n[2] * direction[2] < 0:
            points = points[::-1]
            uv = uv[::-1] if uv else None
            shades = shades[::-1] if shades else None
        self.face(points, uv, shades, [lit] * len(points) if lit else None)

    def pane(self, a, b, c, d, repeat=1.0, shades=None):
        """A quad that shows the whole picture; a is its bottom left corner, then anticlockwise."""
        self.face([a, b, c, d], [(0.0, 1.0), (repeat, 1.0), (repeat, 0.0), (0.0, 0.0)], shades)

    def box(self, x0, y0, z0, x1, y1, z1, skip='d', shades=None):
        """An upright block. `skip` leaves out faces: l r (left/right), d u (down/up), b f (back/front)."""
        side = [shades[0], shades[0], shades[1], shades[1]] if shades else None
        if 'f' not in skip:
            self.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), None, side)
        if 'b' not in skip:
            self.quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), None, side)
        if 'r' not in skip:
            self.quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), None, side)
        if 'l' not in skip:
            self.quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), None, side)
        if 'u' not in skip:
            self.quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0))
        if 'd' not in skip:
            self.quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))

    def tube(self, p, q, r, sides=5, r2=None, smooth=True, cap=False):
        """A round bar from p to q."""
        r2 = r if r2 is None else r2
        axis = unit(minus(q, p))
        side = unit(cross(axis, (0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (1.0, 0.0, 0.0)))
        up = cross(axis, side)
        ring = [tuple(side[i] * math.cos(k / sides * 2 * math.pi) + up[i] * math.sin(k / sides * 2 * math.pi) for i in range(3))
                for k in range(sides + 1)]
        v, around = math.dist(p, q) / self.tile, 2 * math.pi * max(r, r2) / self.tile
        for k in range(sides):
            m, n = ring[k], ring[k + 1]
            self.face([add(p, m, r), add(p, n, r), add(q, n, r2), add(q, m, r2)],
                      [(k / sides * around, v), ((k + 1) / sides * around, v), ((k + 1) / sides * around, 0.0), (k / sides * around, 0.0)],
                      None, [m, n, n, m] if smooth else None)
        if cap:
            self.face([add(q, ring[k], r2) for k in range(sides)])

    def beam(self, p, q, width, height, ends=False):
        """A square bar from p to q, `width` across and `height` tall, centred on the line."""
        axis = unit(minus(q, p))
        side = unit(cross((0.0, 1.0, 0.0), axis)) if abs(axis[1]) < 0.99 else (1.0, 0.0, 0.0)
        up = cross(axis, side)

        def at(o, s, t):
            return tuple(o[i] + side[i] * s * width / 2 + up[i] * t * height / 2 for i in range(3))
        ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
            self.face([at(p, a, b), at(p, c, d), at(q, c, d), at(q, a, b)])
        if ends:
            self.face([at(p, a, b) for a, b in ring][::-1])
            self.face([at(q, a, b) for a, b in ring])

    def flat(self, polygon, height, up=True):
        """A plane shape in x/z at `height`, a number or a function of x and z."""
        for part in shapely.get_parts(polygon):
            if part.geom_type != 'Polygon' or part.area < 1e-3:
                continue
            ring = list(shapely.geometry.polygon.orient(part).exterior.coords)[:-1]
            if not part.interiors and len(ring) == 4 and part.convex_hull.area - part.area < 1e-6:
                shapes = [ring]
            else:
                shapes = [list(t.exterior.coords)[:3] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(part))]
            for shape in shapes:
                self.towards([(x, height(x, z) if callable(height) else height, z) for x, z in shape], (0, 1 if up else -1, 0))

    def sides(self, polygon, y0, y1, shades=None):
        """The upright faces between two heights along the outline of a footprint."""
        for part in shapely.get_parts(polygon):
            part = shapely.geometry.polygon.orient(part)
            for ring in [part.exterior, *part.interiors]:
                pts = list(ring.coords)
                for (ax, az), (bx, bz) in zip(pts, pts[1:]):
                    if math.dist((ax, az), (bx, bz)) > 0.01:
                        self.quad((bx, y0, bz), (ax, y0, az), (ax, y1, az), (bx, y1, bz), None, shades)

    def card(self, centre, right, up, normal=None, shade=1.0):
        """A cut-out picture spanned by two half vectors; both sides show in the game."""
        c, r, u = centre, right, up
        pts = [tuple(c[i] - r[i] - u[i] for i in range(3)), tuple(c[i] + r[i] - u[i] for i in range(3)),
               tuple(c[i] + r[i] + u[i] for i in range(3)), tuple(c[i] - r[i] + u[i] for i in range(3))]
        self.face(pts, [(0.02, 0.98), (0.98, 0.98), (0.98, 0.02), (0.02, 0.02)], [shade * 0.88] * 2 + [shade] * 2, [normal] * 4 if normal else None)

    def triangles(self):
        return sum(len(f[0]) - 2 for f in self.faces)

    # -- Blender -------------------------------------------------------------------------------------

    def to_blender(self, collection):
        """Turns the model into a Blender object around its own middle, with one material per picture."""
        import bpy
        points = [p for f in self.faces for p in f[0]]
        a = np.array(points)
        middle = (a.min(0) + a.max(0)) / 2 if self.tier != 'kit' else np.zeros(3)
        middle[1] = a[:, 1].min() if self.tier != 'kit' else 0.0
        a = np.round(a - middle, 4)
        keys, back = np.unique(a, axis=0, return_inverse=True)
        back = back.ravel()
        faces, polygons, at = [], [], 0
        for f in self.faces:
            ring = back[at:at + len(f[0])].tolist()
            at += len(f[0])
            once = [i for i, p in enumerate(ring) if p != ring[i - 1]]          # corners that fall together count as one
            if len(once) < len(ring):
                ring = [ring[i] for i in once]
                f = (*([values[i] for i in once] for values in f[:3]), f[3], f[4] and [f[4][i] for i in once])
            # A face that folds onto itself would be dropped by Blender and shift all others; leave it out here.
            if len(ring) > 2 and len(set(ring)) == len(ring):
                faces.append(f)
                polygons.append(ring)
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([(x, -z, y) for x, y, z in keys.tolist()], [], polygons)
        slots = {}
        for f in faces:
            if f[3] not in slots:
                slots[f[3]] = len(slots)
                mesh.materials.append(material(f[3]))
        mesh.polygons.foreach_set('material_index', [slots[f[3]] for f in faces])
        uv = mesh.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', np.array([(u, 1 - v) for f in faces for u, v in f[1]], np.float32).ravel())
        colour = mesh.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
        colour.data.foreach_set('color', np.array([(*c, 1.0) for f in faces for c in f[2]], np.float32).clip(0, 1).ravel())
        mesh.color_attributes.active_color = colour
        if any(f[4] for f in faces):
            normals = []
            for f in faces:
                normals += [(n[0], -n[2], n[1]) for n in (f[4] or [normal_of(f[0])] * len(f[0]))]
            mesh.normals_split_custom_set(normals)
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = (middle[0], -middle[2], middle[1])
        obj['tier'] = self.tier
        collection.objects.link(obj)
        return obj


def material(name):
    """A Blender material that shows the picture multiplied with the painted colour."""
    import os

    import bpy

    from pictures import CUTOUT_LAYER, LAYER, OUT
    found = bpy.data.materials.get(name)
    if found:
        return found
    picture = name.split('.')[0]
    cut = picture in CUTOUTS
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.15 if picture in GLOSSY else 0.9
    sheet = 'cutouts' if cut else 'surfaces'
    image = bpy.data.images.get(sheet + '.webp')
    if not image:
        image = bpy.data.images.load(os.path.join(OUT, sheet + '.webp'))
        image['cells'] = [image.size[0] / 256, image.size[1] / 256]
        image.filepath = f'//../../src/assets/mikolow/{sheet}.webp'
    columns, rows = image['cells']
    paint = nodes.new('ShaderNodeVertexColor')
    paint.layer_name = 'Color'
    coords, wrap = nodes.new('ShaderNodeUVMap'), nodes.new('ShaderNodeVectorMath')
    wrap.operation = 'FRACTION'
    links.new(coords.outputs['UV'], wrap.inputs[0])

    def show(cell):
        fit, shown = nodes.new('ShaderNodeMapping'), nodes.new('ShaderNodeTexImage')
        fit.inputs['Scale'].default_value = (1 / columns, 1 / rows, 1)
        fit.inputs['Location'].default_value = (cell % columns / columns, 1 - (cell // columns + 1) / rows, 0)
        shown.image = image
        links.new(wrap.outputs['Vector'], fit.inputs['Vector'])
        links.new(fit.outputs['Vector'], shown.inputs['Vector'])
        return shown.outputs['Color']
    blend, double = nodes.new('ShaderNodeVectorMath'), nodes.new('ShaderNodeVectorMath')
    blend.operation, double.operation = 'MULTIPLY', 'SCALE'
    double.inputs['Scale'].default_value = 1.0 if SURFACES.get(picture, 1) == 0 else 1 / MIDDLE
    links.new(show(2 * CUTOUT_LAYER[picture] if cut else LAYER['Plain' if picture in GLOSSY else picture]), blend.inputs[0])
    links.new(paint.outputs['Color'], blend.inputs[1])
    links.new(blend.outputs['Vector'], double.inputs[0])
    links.new(double.outputs['Vector'], bsdf.inputs['Base Color'])
    if cut:
        links.new(show(2 * CUTOUT_LAYER[picture] + 1), bsdf.inputs['Alpha'])
    return mat


def rectangle(cx, cz, along, across, yaw):
    """A rectangle in x/z; `yaw` turns its long side from the x axis towards +z."""
    c, s = math.cos(yaw), math.sin(yaw)
    return Polygon([(cx + u * c - v * s, cz + u * s + v * c)
                    for u, v in ((-along / 2, -across / 2), (along / 2, -across / 2), (along / 2, across / 2), (-along / 2, across / 2))])
