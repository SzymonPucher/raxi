"""The ground of a place that is laid out from end to end: promenades, platforms, beds, lawns, stairs and markings.

A Floor works from the top down. Whatever is laid first stays visible, and everything after it only fills what
is still bare, so the layers have to be laid in order of importance.
"""
import math
import random

import numpy as np
import shapely
from shapely.affinity import affine_transform
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

import letters
from fences import pieces, strip
from mesh import unit
from plots import lines_in

WHITE = 'Plain:e4e4e0'
TUCK = 0.3          # how far a layer reaches under the one above it, so that no gap shows between them, even from far away
STEP = 0.005          # and how much lower it lies there at least: the smallest difference that the game's file can hold


def offset_line(line, off):
    """The line `off` metres to the right of another one (negative: left), running the same way."""
    out = line.offset_curve(off, join_style='mitre', mitre_limit=2.0) if off else line          # z grows to the south, so its left is our right
    parts = lines_in(out)
    return max(parts, key=lambda g: g.length) if parts else line


class Floor:
    def __init__(self, scene, name, area):
        self.scene, self.land, self.name = scene, scene.land, name
        self.bare = area
        self.laid = []          # what has been laid so far, and how high
        self.m = scene.model(name, 'ground')
        self.marks = scene.model(f'{name} markings', 'paint')
        self.rng = random.Random(name)

    def grass(self, x, z):
        return self.land.turf(x, z, False)

    # -- surfaces -----------------------------------------------------------------------------------

    def lay(self, shape, text, lift=0.045, shade=None):
        """Paves what is still bare of a shape. Returns what was paved."""
        part = self.bare.intersection(shape)
        if part.is_empty:
            return part
        self.scene.pave(self.m, part, text, self.level(part, lift), self.grass if text == 'Grass:ffffff' and not shade else shade)
        self.bare = self.bare.difference(part.buffer(-TUCK)).buffer(0)
        return part

    def level(self, part, lift):
        """The height of a new layer: `lift`, or as much less as it takes to stay below everything it reaches under."""
        lift = min([lift] + [high - STEP for shape, high in self.laid if high - STEP < lift and shape.intersection(part).area > 0.01])
        self.laid.append((part, lift))
        return lift

    def raised(self, shape, text, high=0.13, rim=0.2, rim_look=WHITE, side='b3b0a8'):
        """A platform with a kerb around it. Its rim has a look of its own."""
        part = self.bare.intersection(shape)
        self.m.paint('Concrete', side)
        for g in shapely.get_parts(part):
            if g.geom_type != 'Polygon':
                continue
            for ring in (orient(g, -1).exterior, *orient(g, -1).interiors):
                for piece in pieces(self.land, LineString(ring.coords)):
                    strip(self.m, piece, -0.02, high, both=False, shades=[0.7, 0.7, 1, 1])
        inner = part.buffer(-rim, join_style='mitre')
        self.scene.pave(self.m, part.difference(inner), rim_look, high)
        self.scene.pave(self.m, inner, text, high)
        self.bare = self.bare.difference(part.buffer(-0.05)).buffer(0)

    def runner(self, points, wide, field=4.3, colour='cdc9c0', lift=0.087, picture='Fields'):
        """A path of pale fields in darker frames that follows a line."""
        line = LineString(points)
        long = line.length / max(1, round(line.length / field))
        pts = list(line.coords)
        dirs = [unit((bx - ax, 0.0, bz - az))[::2] for (ax, az), (bx, bz) in zip(pts, pts[1:])]
        edge = []
        for k, (x, z) in enumerate(pts):          # both ends of the line across the path at every bend
            before, after = dirs[max(0, k - 1)], dirs[min(k, len(dirs) - 1)]
            nx, nz = -(before[1] + after[1]) / 2, (before[0] + after[0]) / 2
            n = max(0.5, nx * nx + nz * nz)
            edge.append(((x + nx / n * wide / 2, z + nz / n * wide / 2), (x - nx / n * wide / 2, z - nz / n * wide / 2)))
        at, quads = 0.0, [Polygon([edge[k][0], edge[k][1], edge[k + 1][1], edge[k + 1][0]]).buffer(0) for k in range(len(dirs))]
        lift = self.level(unary_union(quads).intersection(self.bare), lift)
        self.m.paint(picture, colour)
        for k, ((ax, az), (ux, uz), quad) in enumerate(zip(pts, dirs, quads)):
            for ring in self.land.ground.drape(quad.intersection(self.bare)):
                uv = [((at + (x - ax) * ux + (z - az) * uz) / long, 0.5 + (-(x - ax) * uz + (z - az) * ux) / wide) for x, z in ring]
                self.m.towards([(x, self.land.height(x, z) + lift, z) for x, z in ring], (0, 1, 0), uv)
            at += math.dist(pts[k], pts[k + 1])
        self.bare = self.bare.difference(unary_union(quads).buffer(-TUCK)).buffer(0)

    def cushion(self, shape, colour, high=0.45, every=1.5, leaves='BirchLeaves', tufts=0.45, gentle=0.35, claim=True):
        """Low shrubs that have grown together: an uneven green cushion, with loose leaves on top of it close up."""
        m, rng = self.m, self.rng
        for part in shapely.get_parts(self.bare.intersection(shape) if claim else shape):
            if part.geom_type != 'Polygon' or part.area < 0.25:
                continue
            part = part.simplify(0.08)
            known = {}

            def add(x, z, y, shade, normal):
                known[round(x, 3), round(z, 3)] = (self.land.height(x, z) + y, shade, normal)
            part = shapely.set_precision(part, 0.001)
            if part.geom_type != 'Polygon':
                continue
            for ring in (part.exterior, *part.interiors):
                for x, z in list(LineString(ring.coords).segmentize(every).coords)[:-1]:
                    q = part.representative_point()
                    n = unit((x - q.x, 0.0, z - q.y))
                    add(x, z, 0.0, 0.5, unit((n[0], 0.7, n[2])))
            inner = part.buffer(-min(gentle, 0.24 * math.sqrt(part.area)))
            for g in shapely.get_parts(inner):
                if g.geom_type == 'Polygon' and not g.is_empty:
                    for x, z in list(LineString(g.exterior.coords).segmentize(every).coords)[:-1]:
                        add(x, z, high * rng.uniform(0.72, 0.98), rng.uniform(0.86, 1.0), unit((rng.uniform(-0.3, 0.3), 1.0, rng.uniform(-0.3, 0.3))))
            x0, z0, x1, z1 = inner.bounds if not inner.is_empty else part.bounds
            deep = inner.buffer(-0.45 * every)
            for i in range(int((x1 - x0) / every) + 2):
                for j in range(int((z1 - z0) / every) + 2):
                    x, z = x0 + (i + rng.uniform(-0.3, 0.3)) * every, z0 + (j + rng.uniform(-0.3, 0.3)) * every
                    if deep.contains(Point(x, z)):
                        add(x, z, high * rng.uniform(0.8, 1.22), rng.uniform(0.92, 1.16), unit((rng.uniform(-0.4, 0.4), 1.0, rng.uniform(-0.4, 0.4))))
            if len(known) < 3:
                continue
            m.paint('Foliage', colour)
            whole = part.buffer(0.03)
            for t in shapely.get_parts(shapely.delaunay_triangles(MultiPoint(list(known)))):
                if not whole.contains(t.representative_point()) or t.area < 0.01:
                    continue
                ring = list(orient(t, -1).exterior.coords)[:3]
                ys, shades, normals = zip(*(known[round(x, 3), round(z, 3)] for x, z in ring))
                m.face([(x, y, z) for (x, z), y in zip(ring, ys)], None, shades, normals)
            m.paint(leaves, colour)
            for (x, z), (y, shade, _) in known.items():
                if shade > 0.6 and rng.random() < tufts:
                    a, s = rng.uniform(0, 6.28), rng.uniform(0.34, 0.52)
                    lean = rng.uniform(0.25, 0.7)
                    m.card((x, y + 0.1, z), (math.cos(a) * s, 0.0, math.sin(a) * s), (-math.sin(a) * s * (1 - lean), s * lean, math.cos(a) * s * (1 - lean)), (0, 1, 0), 1.08)
        if claim:
            self.bare = self.bare.difference(shape.buffer(-0.15)).buffer(0)

    # -- lines and signs on the ground ----------------------------------------------------------------

    def line(self, points, wide=0.12, colour=WHITE, lift=0.1, dash=None):
        """A painted line; `dash` gives the length of its dashes and of the gaps between them."""
        line = LineString(points)
        if dash:
            on, off = dash
            count = max(1, round((line.length + off) / (on + off)))
            step = line.length / count
            for k in range(count):
                part = shapely.ops.substring(line, k * step, k * step + step * on / (on + off))
                self.scene.pave(self.marks, part.buffer(wide / 2, cap_style='flat'), colour, lift)
        else:
            self.scene.pave(self.marks, line.buffer(wide / 2, cap_style='flat', join_style='mitre'), colour, lift)

    def zebra(self, a, b, wide, along, colour='Plain:e2e2de', lift=0.1, bar=0.5, gap=0.5):
        """A crossing from a to b, `wide` metres broad. `along` is the direction of the traffic, which its bars follow."""
        n = math.dist(a, b)
        ux, uz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        vx, vz = unit((along[0], 0.0, along[1]))[::2]
        k = wide / 2 / max(0.3, abs(ux * -vz + uz * vx))          # slanted bars are longer than the crossing is wide
        count = max(1, round((n + gap) / (bar + gap)))
        for i in range(count):
            s = (i + 0.5) * n / count
            x, z = a[0] + ux * s, a[1] + uz * s
            ring = [(x + ux * p * bar / 2 + vx * q * k, z + uz * p * bar / 2 + vz * q * k) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            self.scene.pave(self.marks, Polygon(ring).buffer(0), colour, lift)

    def teeth(self, a, b, towards, every=1.0, colour=WHITE, lift=0.1, wide=0.55, long=0.75):
        """A row of white triangles from a to b that point at the traffic which has to give way."""
        n = math.dist(a, b)
        ux, uz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        vx, vz = unit((towards[0], 0.0, towards[1]))[::2]
        count = max(1, round(n / every))
        for k in range(count):
            s = (k + 0.5) * n / count
            x, z = a[0] + ux * s, a[1] + uz * s
            self.scene.pave(self.marks, Polygon([(x - ux * wide / 2, z - uz * wide / 2), (x + ux * wide / 2, z + uz * wide / 2), (x + vx * long, z + vz * long)]), colour, lift)

    def word(self, text, x, z, along, high, colour=WHITE, lift=0.1, pen=0.15):
        """A word painted on the ground around x, z. `along` is the direction in which it reads."""
        shape, long = letters.word(text, pen)
        ux, uz = unit((along[0], 0.0, along[1]))[::2]
        # Letters grow away from the reader, who stands on the right-hand side of the reading direction.
        upx, upz = uz, -ux
        shape = affine_transform(shape, [ux * high, upx * high, uz * high, upz * high, x - ux * long * high / 2 - upx * high / 2, z - uz * long * high / 2 - upz * high / 2])
        self.scene.pave(self.marks, shape, colour, lift)

    def arrow(self, x, z, along, ways='s', colour=WHITE, lift=0.1):
        """A lane arrow around x, z that points `along`: s straight on, l and r to the sides, or two of them."""
        ux, uz = unit((along[0], 0.0, along[1]))[::2]
        at = lambda u, v: (x + ux * u - uz * v, z + uz * u + ux * v)          # u forwards, v to the right
        parts = [Polygon([at(-2.3, -0.09), at(-2.3, 0.09), at(0.9, 0.09), at(0.9, -0.09)])]
        if 's' in ways:
            parts.append(Polygon([at(0.8, -0.32), at(0.8, 0.32), at(2.3, 0.0)]))
        for way, side in (('l', -1), ('r', 1)):
            if way in ways:
                foot = -0.6 if 's' in ways else 0.8
                parts += [Polygon([at(foot - 0.1, 0), at(foot + 0.5, side * 0.62), at(foot + 0.72, side * 0.5), at(foot + 0.12, 0)]),
                          Polygon([at(foot + 0.28, side * 0.95), at(foot + 1.0, side * 0.28), at(foot + 1.15, side * 1.1)])]
        self.scene.pave(self.marks, unary_union([g.buffer(0) for g in parts]), colour, lift)

    def lay_over(self, shape, text, lift=0.1):
        """Paves something on top of a road or an island that the game draws itself."""
        self.scene.pave(self.marks, shape, text, lift, self.grass if text == 'Grass:ffffff' else None)

    def steps(self, a, b, wide, count, colours=('c9c6bd', 'a5a299'), high=0.1):
        """Shallow stairs down a slope from a to b: treads with dark edges."""
        n = math.dist(a, b)
        ux, uz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        m, land = self.m, self.land
        shape = LineString([a, b]).buffer(wide / 2, cap_style='flat')

        def at(s, off):
            return a[0] + ux * s - uz * off, a[1] + uz * s + ux * off
        for k in range(count):
            s0, s1 = k * n / count, (k + 1) * n / count
            corners = [at(s0, -wide / 2), at(s0, wide / 2), at(s1, wide / 2), at(s1, -wide / 2)]
            y = max(land.height(*p) for p in corners) + high
            m.paint('Concrete', colours[0])
            m.towards([(x, y, z) for x, z in corners], (0, 1, 0))
            m.paint('Concrete', colours[1])
            low = min(land.height(*p) for p in corners[2:]) - 0.05
            m.towards([(*corners[3][:1], low, corners[3][1]), (corners[2][0], low, corners[2][1]), (corners[2][0], y, corners[2][1]), (corners[3][0], y, corners[3][1])], (ux, 0, uz), None, [0.6] * 4)
            edge = [at(s1 - 0.09, -wide / 2), at(s1 - 0.09, wide / 2), corners[2], corners[3]]
            m.paint('Plain', '77746d')
            m.towards([(x, y + 0.006, z) for x, z in edge], (0, 1, 0))
            for off in (-wide / 2, wide / 2):          # the sides, where the stairs stand above the ground
                p, q = at(s0, off), at(s1, off)
                m.paint('Concrete', colours[1])
                m.towards([(p[0], land.height(*p) - 0.05, p[1]), (q[0], land.height(*q) - 0.05, q[1]), (q[0], y, q[1]), (p[0], y, p[1])], (-uz * off, 0, ux * off))
        self.bare = self.bare.difference(shape.buffer(-TUCK)).buffer(0)


def polygon_at(areas, x, z, layer='land_use'):
    """The smallest mapped area that contains a point."""
    p = Point(x, z)
    found = [q for q in (Polygon(a['pts']).buffer(0) for a in areas if a['layer'] == layer and len(a['pts']) > 2) if q.distance(p) < 0.6]
    return min(found, key=lambda q: q.area, default=Polygon())


def scattered(shape, every, rng, edge=0.3):
    """Points spread loosely over a shape."""
    inner = shape.buffer(-edge)
    if inner.is_empty:
        return []
    x0, z0, x1, z1 = inner.bounds
    grid = np.array([(x0 + (i + 0.5 * (j % 2) + rng.uniform(-0.3, 0.3)) * every, z0 + (j * 0.866 + rng.uniform(-0.3, 0.3)) * every)
                     for j in range(int((z1 - z0) / every / 0.866) + 2) for i in range(int((x1 - x0) / every) + 2)])
    return grid[shapely.contains_xy(inner, grid[:, 0], grid[:, 1])].tolist()
