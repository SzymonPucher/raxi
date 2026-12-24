"""Earth that is heaped up above the terrain of the game, such as the railway embankment: a net of flat faces.

The game knows nothing of it but the faces listed in `surface`, on which the taxi drives. Everything else stands on it by
itself, because Land.height asks it for its height.
"""
import math

import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from pictures import PAVINGS

GRASS = 'Grass:ffffff'
STRETCH = 200          # faces in one piece of the surface


def is_paved(look):
    """Whether the taxi keeps its speed there. Ballast is gravel, but no road."""
    picture = look.split(':')[0]
    return picture in PAVINGS and picture != 'Gravel'


class Earthwork:
    def __init__(self, land, m):
        self.land, self.m, self.triangles = land, m, []
        self.surface = []          # (triangle, whether it is paved)
        self.shape = Polygon()

    def face(self, ring, look, shades=None, under=True):
        """One flat face, given by points (x, y, z). Without `under` nothing stands on it, because it belongs to a bridge."""
        self.m.paint(*look.split(':'))
        if look == GRASS and not shades:
            shades = [self.land.turf(x, z, False) for x, _, z in ring]
        self.m.towards(ring, (0, 1, 0), None, shades)
        self.drive_on(ring, not under or is_paved(look))
        if under:
            self.triangles += [(ring[0], p, q) for p, q in zip(ring[1:], ring[2:])]

    def net(self, rows, looks, under=True):
        """Joins cross-sections, lists of as many points (x, y, z) each. `looks` names what covers the gap between two neighbours,
        a pair of a look and of how bright it is at both of them; None leaves the gap open."""
        for a, b in zip(rows, rows[1:]):
            for k, cover in enumerate(looks):
                if not cover:
                    continue
                look, k0, k1 = cover
                for ring, bright in (((a[k], a[k + 1], b[k + 1]), (k0, k1, k1)), ((a[k], b[k + 1], b[k]), (k0, k1, k0))):
                    if Polygon([(x, z) for x, _, z in ring]).area < 0.004:
                        continue
                    shades = [tuple(c * v for c in self.land.turf(x, z, False)) for (x, _, z), v in zip(ring, bright)] if look == GRASS else list(bright)
                    self.face(ring, look, shades, under)

    def drive_on(self, ring, paved):
        """Something that carries the taxi or stops it, whether or not it is drawn."""
        self.surface += [((ring[0], p, q), paved) for p, q in zip(ring[1:], ring[2:])]

    def stretches(self):
        """The surface in pieces for the game: points, faces as numbers of points, and how many of the last ones are paved."""
        out = []
        for k in range(0, len(self.surface), STRETCH):
            faces, places = sorted(self.surface[k:k + STRETCH], key=lambda f: f[1]), {}
            numbers = [[places.setdefault(tuple(round(v, 2) for v in p), len(places)) for p in triangle] for triangle, _ in faces]
            kept = [(n, paved) for n, (_, paved) in zip(numbers, faces) if len(set(n)) == 3]
            out.append(dict(points=[list(p) for p in places], faces=[n for n, _ in kept], paved=sum(paved for _, paved in kept)))
        return out

    def close(self):
        """Has to follow the last face, and come before anything is put on the ground."""
        self.outlines = [Polygon([(x, z) for x, _, z in t]) for t in self.triangles]
        self.tree = shapely.STRtree(self.outlines)
        self.shape = unary_union([o.buffer(0.01) for o in self.outlines])
        self.bounds = self.shape.bounds
        shapely.prepare(self.shape)
        self.land.banks.append(self)
        return self

    def level(self, k, x, z):
        """The height of one triangle above or below a point."""
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = self.triangles[k]
        d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        u, v = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d, ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d
        return u * ay + v * by + (1 - u - v) * cy

    def rise(self, x, z):
        x0, z0, x1, z1 = self.bounds
        if not (x0 <= x <= x1 and z0 <= z <= z1) or not shapely.contains_xy(self.shape, x, z):
            return 0.0
        found = self.tree.query(Point(x, z), predicate='dwithin', distance=0.02)
        return max(0.0, max((self.level(k, x, z) for k in found), default=-math.inf) - self.land.ground.height(x, z))

    def lay(self, shape, look, lift=0.03, shade=None, turn=None, fine=1.0):
        """Paves a part of it, such as a path up the slope. `turn` and `fine` are as in Scene.pave."""
        self.m.paint(*look.split(':'))
        for k in self.tree.query(shape, predicate='intersects'):
            for part in shapely.get_parts(self.outlines[k].intersection(shape)):
                if part.geom_type != 'Polygon' or part.area < 0.01:
                    continue
                rings = [list(part.exterior.coords)[:-1]] if part.convex_hull.area - part.area < 1e-4 else \
                    [list(t.exterior.coords)[:3] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(part))]
                for ring in rings:
                    raised = [(x, self.level(k, x, z) + lift, z) for x, z in ring]
                    self.m.towards(raised, (0, 1, 0), self.m.laid(ring, turn or 0.0, fine) if turn is not None or fine != 1.0 else None, [shade] * len(ring) if shade else None)
                    self.drive_on(raised, is_paved(look))
