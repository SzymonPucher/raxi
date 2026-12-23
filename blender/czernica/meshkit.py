"""A small modelling language for the Czernica assets.

A Model is a list of faces in the game's axes: x right, y up, z towards the viewer, so the front of
an asset looks along +z. Every face has a colour, a surface from textures.py and, if the game may
recolour it per copy, the `tinted` flag. Models become Blender objects (kit.blend) or go straight
into the town file.
"""
import math

import numpy as np
import shapely

from textures import CUTOUTS, SIGN_RECTS, SURFACES

MATERIALS = [*SURFACES, *CUTOUTS, 'Signs']
MATERIAL_INDEX = {name: i for i, name in enumerate(MATERIALS)}


def linear(colour):
    """'rrggbb' (sRGB) -> linear floats."""
    out = []
    for i in (0, 2, 4):
        c = int(colour[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def mix(a, b, t):
    """Blends two 'rrggbb' colours."""
    return ''.join(f'{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}' for i in (0, 2, 4))


def unit(v):
    n = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
    return v[0] / n, v[1] / n, v[2] / n


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def minus(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def towards(m, points, direction):
    """Adds a face, turned so that it looks in `direction`."""
    n = cross(minus(points[1], points[0]), minus(points[2], points[0]))
    m.face(points if sum(a * b for a, b in zip(n, direction)) > 0 else points[::-1])


class Model:
    def __init__(self, name=''):
        self.name = name
        self.pos, self.nrm, self.uv, self.rgb = [], [], [], []
        self.tris, self.tri_mat, self.tri_tint = [], [], []
        self.bulk = []            # ready-made arrays, for surfaces with thousands of triangles
        self.place()
        self.paint('Plain', 'ffffff')

    # -- state --------------------------------------------------------------------------------------

    def paint(self, surface, colour='ffffff', tinted=False, turn=False):
        """Sets the look of the faces that follow; `turn` runs the texture the other way."""
        self.surface = MATERIAL_INDEX[surface]
        self.tile = SURFACES.get(surface) or CUTOUTS.get(surface) or 1.0
        self.colour = linear(colour) if isinstance(colour, str) else colour
        self.tinted, self.turn = tinted, turn
        return self

    def place(self, x=0.0, y=0.0, z=0.0, yaw=0.0, scale=1.0):
        """Everything that follows is moved (and turned about the vertical) by this much."""
        self.origin = (x, y, z)
        self.yaw, self.cos, self.sin, self.scale = yaw, math.cos(yaw), math.sin(yaw), scale
        return self

    def _point(self, p):
        x, y, z = p[0] * self.scale, p[1] * self.scale, p[2] * self.scale
        return (self.origin[0] + x * self.cos + z * self.sin, self.origin[1] + y, self.origin[2] - x * self.sin + z * self.cos)

    def _direction(self, n):
        return n[0] * self.cos + n[2] * self.sin, n[1], -n[0] * self.sin + n[2] * self.cos

    # -- faces --------------------------------------------------------------------------------------

    def face(self, points, uv=None, normals=None, triangles=None, colours=None):
        """A flat face, anticlockwise from outside. Texture coordinates are in repeats, v downwards."""
        if normals is None:
            n = (0.0, 0.0, 0.0)
            for i in range(1, len(points) - 1):
                c = cross(minus(points[i], points[0]), minus(points[i + 1], points[0]))
                n = (n[0] + c[0], n[1] + c[1], n[2] + c[2])
            if n == (0.0, 0.0, 0.0):
                return
            n = unit(n)
            normals = [n] * len(points)
        else:
            n = unit(tuple(sum(m[i] for m in normals) for i in range(3)))
        if uv is None:
            uv = self.project(points, n)
        base = len(self.pos)
        self.pos += [self._point(p) for p in points]
        self.nrm += [self._direction(m) for m in normals]
        self.uv += uv
        self.rgb += colours or [self.colour] * len(points)
        for t in triangles if triangles is not None else [(0, i, i + 1) for i in range(1, len(points) - 1)]:
            self.tris.append((base + t[0], base + t[1], base + t[2]))
            self.tri_mat.append(self.surface)
            self.tri_tint.append(self.tinted)

    def project(self, points, n):
        """Lays the texture on a face at its real size, upright on walls and along the slope on roofs."""
        if abs(n[1]) > 0.999:
            u, v = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        else:
            u = unit((n[2], 0.0, -n[0]))
            v = cross(u, n)          # downhill
            v = (-v[0], -v[1], -v[2]) if v[1] > 0 else v
        out = [((p[0] * u[0] + p[1] * u[1] + p[2] * u[2]) / self.tile, (p[0] * v[0] + p[1] * v[1] + p[2] * v[2]) / self.tile)
               for p in points]
        if self.turn:
            out = [(b, a) for a, b in out]
        du, dv = math.floor(min(p[0] for p in out)), math.floor(min(p[1] for p in out))
        return [(a - du, b - dv) for a, b in out]

    def quad(self, a, b, c, d, uv=None):
        self.face([a, b, c, d], uv)

    def pane(self, a, b, c, d):
        """A quad that shows the whole texture once; a is bottom left, then anticlockwise."""
        self.face([a, b, c, d], [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)])

    def sign(self, name, a, b, c, d, part=(0.0, 1.0)):
        """A picture from the sign sheet; a is its bottom left corner, then anticlockwise.

        `part` takes an upright slice of it, from left to right."""
        keep = self.surface, self.tile, self.colour, self.tinted
        self.paint('Signs')
        u0, v0, u1, v1 = SIGN_RECTS[name]
        u0, u1 = u0 + (u1 - u0) * part[0], u0 + (u1 - u0) * part[1]
        self.face([a, b, c, d], [(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
        self.surface, self.tile, self.colour, self.tinted = keep

    def box(self, x0, y0, z0, x1, y1, z1, skip=''):
        """An upright block. `skip` leaves out faces: l r (left/right), d u (down/up), b f (back/front)."""
        if 'f' not in skip:
            self.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
        if 'b' not in skip:
            self.quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0))
        if 'r' not in skip:
            self.quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1))
        if 'l' not in skip:
            self.quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))
        if 'u' not in skip:
            self.quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0))
        if 'd' not in skip:
            self.quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))

    def tube(self, p, q, r, sides=6, r2=None, cap=False, smooth=True):
        """A round bar from p to q."""
        r2 = r if r2 is None else r2
        axis = unit(minus(q, p))
        side = unit(cross(axis, (0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (1.0, 0.0, 0.0)))
        up = cross(axis, side)
        ring = []
        for k in range(sides + 1):
            a = k / sides * 2 * math.pi
            ring.append(tuple(side[i] * math.cos(a) + up[i] * math.sin(a) for i in range(3)))
        length = math.dist(p, q)
        around = 2 * math.pi * max(r, r2)
        for k in range(sides):
            m, n = ring[k], ring[k + 1]
            pts = [tuple(p[i] + m[i] * r for i in range(3)), tuple(p[i] + n[i] * r for i in range(3)),
                   tuple(q[i] + n[i] * r2 for i in range(3)), tuple(q[i] + m[i] * r2 for i in range(3))]
            u0, u1 = k / sides * around / self.tile, (k + 1) / sides * around / self.tile
            v = length / self.tile
            self.face(pts, [(u0, v), (u1, v), (u1, 0.0), (u0, 0.0)], [m, n, n, m] if smooth else None)
        if cap:
            self.face([tuple(q[i] + ring[k][i] * r2 for i in range(3)) for k in range(sides)])

    def beam(self, p, q, width, height):
        """A square bar from p to q, `width` across and `height` tall, centred on the line."""
        axis = unit(minus(q, p))
        side = unit(cross((0.0, 1.0, 0.0), axis)) if abs(axis[1]) < 0.99 else (1.0, 0.0, 0.0)
        up = cross(axis, side)

        def at(o, s, t):
            return tuple(o[i] + side[i] * s * width / 2 + up[i] * t * height / 2 for i in range(3))
        ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
            self.face([at(p, a, b), at(p, c, d), at(q, c, d), at(q, a, b)])
        self.face([at(p, a, b) for a, b in ring][::-1])
        self.face([at(q, a, b) for a, b in ring])

    def extrude(self, outline, z0, z1, caps=True):
        """A shape drawn in x/y (anticlockwise from the front), pulled from z0 to z1."""
        n = len(outline)
        for i in range(n):
            (ax, ay), (bx, by) = outline[i], outline[(i + 1) % n]
            self.quad((bx, by, z1), (ax, ay, z1), (ax, ay, z0), (bx, by, z0))
        if caps:
            self.flat(outline, lambda x, y: (x, y, z1), 1)
            self.flat(outline, lambda x, y: (x, y, z0), -1)

    def flat(self, shape, to3d, facing=1, height=None):
        """Any plane shape (outline or shapely polygon) lifted into space; `facing` flips its front."""
        polygon = shapely.Polygon(shape) if isinstance(shape, (list, tuple)) else shape
        for part in shapely.get_parts(polygon):
            if part.geom_type != 'Polygon' or part.area < 1e-4:
                continue
            tris = shapely.get_parts(shapely.constrained_delaunay_triangles(part))
            coords = shapely.get_coordinates(tris).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
            keys, back = np.unique(np.round(coords, 4), axis=0, return_inverse=True)
            index = back.ravel().reshape(-1, 3)
            a, b, c = keys[index[:, 0]], keys[index[:, 1]], keys[index[:, 2]]
            turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
            index = np.where((turn * facing > 0)[:, None], index, index[:, ::-1])
            points = [to3d(float(x), float(y)) for x, y in keys]
            t = max(range(len(index)), key=lambda k: abs(turn[k]))
            n = unit(cross(minus(points[index[t][1]], points[index[t][0]]), minus(points[index[t][2]], points[index[t][0]])))
            self.face(points, None, [n] * len(points), [tuple(int(v) for v in t) for t in index if len(set(t)) == 3])

    def plan(self, polygon, y0, y1, top=True, walls=True):
        """A footprint (x/z) raised from y0 to y1."""
        for part in shapely.get_parts(polygon):
            part = shapely.geometry.polygon.orient(part, 1.0)
            for ring in [part.exterior, *part.interiors] if walls else []:
                pts = list(ring.coords)
                for (ax, az), (bx, bz) in zip(pts, pts[1:]):
                    if math.dist((ax, az), (bx, bz)) > 1e-3:
                        self.quad((bx, y0, bz), (ax, y0, az), (ax, y1, az), (bx, y1, bz))
            if top:
                self.flat(part, lambda x, z: (x, y1, z), -1)

    def copy(self, other, keep):
        """Takes over the faces of another model for whose normal `keep` holds."""
        used = {}
        for t, surface, tinted in zip(other.tris, other.tri_mat, other.tri_tint):
            if not keep(unit(tuple(sum(other.nrm[i][q] for i in t) for q in range(3)))):
                continue
            for i in t:
                if i not in used:
                    used[i] = len(self.pos)
                    for name in ('pos', 'nrm', 'uv', 'rgb'):
                        getattr(self, name).append(getattr(other, name)[i])
            self.tris.append(tuple(used[i] for i in t))
            self.tri_mat.append(surface)
            self.tri_tint.append(tinted)

    def from_afar(self, narrow):
        """The same model without its faces narrower than this many metres, for where those are less than a pixel."""
        a = self.arrays()
        corners = a['pos'][a['tris']]
        longest = np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2).max(1)
        doubled = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
        wide = doubled >= narrow * longest
        used, tris = np.unique(a['tris'][wide], return_inverse=True)
        far = Model(self.name + '_far')
        far.bulk.append(dict(tris=tris.reshape(-1, 3), mat=a['mat'][wide], tint=a['tint'][wide], **{k: a[k][used] for k in ('pos', 'nrm', 'uv', 'rgb')}))
        return far

    def card(self, centre, right, up, normal=None, whole=True):
        """A cut-out picture spanned by two half vectors; both sides show in the game."""
        c, r, u = centre, right, up
        pts = [tuple(c[i] - r[i] - u[i] for i in range(3)), tuple(c[i] + r[i] - u[i] for i in range(3)),
               tuple(c[i] + r[i] + u[i] for i in range(3)), tuple(c[i] - r[i] + u[i] for i in range(3))]
        uv = [(0.02, 0.98), (0.98, 0.98), (0.98, 0.02), (0.02, 0.02)] if whole else None
        self.face(pts, uv, [normal] * 4 if normal else None)

    # -- results -------------------------------------------------------------------------------------

    def sheet(self, points, triangles, uv, normals=None):
        """Adds a large surface from arrays, painted with the current look."""
        if len(triangles) == 0:
            return
        n, t = len(points), len(triangles)
        if normals is None:
            normals = np.tile([0.0, 1.0, 0.0], (n, 1))
        self.bulk.append(dict(pos=np.asarray(points, float), nrm=normals, uv=np.asarray(uv, float), rgb=np.tile(self.colour, (n, 1)),
                              tris=np.asarray(triangles, np.int64), mat=np.full(t, self.surface), tint=np.full(t, self.tinted)))

    def arrays(self):
        own = dict(pos=np.array(self.pos, np.float64).reshape(-1, 3), nrm=np.array(self.nrm, np.float64).reshape(-1, 3),
                   uv=np.array(self.uv, np.float64).reshape(-1, 2), rgb=np.array(self.rgb, np.float64).reshape(-1, 3),
                   tris=np.array(self.tris, np.int64).reshape(-1, 3), mat=np.array(self.tri_mat, np.int64),
                   tint=np.array(self.tri_tint, bool))
        base = len(own['pos'])
        parts = [own]
        for sheet in self.bulk:
            parts.append({**sheet, 'tris': sheet['tris'] + base})
            base += len(sheet['pos'])
        return {key: np.concatenate([p[key] for p in parts]) for key in own}

    def to_blender(self, collection=None):
        """Turns the model into a Blender mesh object with one material per surface."""
        import bpy
        a = self.arrays()
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([(x, -z, y) for x, y, z in a['pos']], [], a['tris'].tolist())
        slots = {}
        for m, t in zip(a['mat'].tolist(), a['tint'].tolist()):
            if (m, t) not in slots:
                slots[(m, t)] = len(slots)
                mesh.materials.append(material(MATERIALS[m] + ('.tint' if t else '')))
        mesh.polygons.foreach_set('material_index', [slots[(m, t)] for m, t in zip(a['mat'].tolist(), a['tint'].tolist())])
        corner = a['tris'].ravel()
        uv = mesh.uv_layers.new(name='UVMap')
        flipped = np.column_stack([a['uv'][corner, 0], 1 - a['uv'][corner, 1]])
        uv.data.foreach_set('uv', flipped.ravel().astype(np.float32))
        colour = mesh.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
        rgba = np.column_stack([a['rgb'][corner], np.ones(len(corner))])
        colour.data.foreach_set('color', rgba.ravel().astype(np.float32))
        mesh.color_attributes.active_color = colour
        n = a['nrm'][corner]
        mesh.normals_split_custom_set(np.column_stack([n[:, 0], -n[:, 2], n[:, 1]]).tolist())
        obj = bpy.data.objects.new(self.name, mesh)
        (collection or bpy.context.scene.collection).objects.link(obj)
        return obj


def material(name):
    """A Blender material that shows the surface picture multiplied with the painted colour."""
    import os

    import bpy
    found = bpy.data.materials.get(name)
    if found:
        return found
    from textures import OUT
    surface = name.split('.')[0]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.9
    sheet = 'signs' if surface == 'Signs' else 'cutouts' if surface in CUTOUTS else 'surfaces'
    image = bpy.data.images.get(sheet + '.webp') or bpy.data.images.load(os.path.join(OUT, sheet + '.webp'))
    image.filepath = f'//../../src/assets/czernica/{sheet}.webp'
    paint = nodes.new('ShaderNodeVertexColor')
    paint.layer_name = 'Color'
    # The look is set up for people opening the file; the game reads only names, colours and UVs.
    picture = nodes.new('ShaderNodeTexImage')
    picture.image = image
    picture.extension = 'EXTEND' if surface == 'Signs' else 'REPEAT'
    if surface != 'Signs':
        table = list(CUTOUTS if surface in CUTOUTS else SURFACES)
        coords, wrap = nodes.new('ShaderNodeUVMap'), nodes.new('ShaderNodeVectorMath')
        wrap.operation = 'FRACTION'
        fit = nodes.new('ShaderNodeMapping')
        width = 0.5 if surface in CUTOUTS else 1.0
        fit.inputs['Scale'].default_value = (width, 1 / len(table), 1)
        fit.inputs['Location'].default_value = (0, 1 - (table.index(surface) + 1) / len(table), 0)
        links.new(coords.outputs['UV'], wrap.inputs[0])
        links.new(wrap.outputs['Vector'], fit.inputs['Vector'])
        links.new(fit.outputs['Vector'], picture.inputs['Vector'])
    blend = nodes.new('ShaderNodeVectorMath')
    blend.operation = 'MULTIPLY'
    double = nodes.new('ShaderNodeVectorMath')
    double.operation = 'SCALE'
    double.inputs['Scale'].default_value = 1.0 if surface == 'Signs' else 2.0
    links.new(picture.outputs['Color'], blend.inputs[0])
    links.new(paint.outputs['Color'], blend.inputs[1])
    links.new(blend.outputs['Vector'], double.inputs[0])
    links.new(double.outputs['Vector'], bsdf.inputs['Base Color'])
    return mat
