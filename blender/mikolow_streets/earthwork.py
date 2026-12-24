"""Earth that is heaped up above the terrain of the game, such as the railway embankment: a net of flat faces.

The physics of the game know nothing of it, so walls have to keep the taxi away. Everything else stands on it by itself,
because Land.height asks it for its height.
"""
import math

import shapely
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

GRASS = 'Grass:ffffff'


class Earthwork:
    def __init__(self, land, m):
        self.land, self.m, self.triangles = land, m, []
        self.shape = Polygon()

    def face(self, ring, look, shades=None, under=True):
        """One flat face, given by points (x, y, z). Without `under` nothing stands on it."""
        self.m.paint(*look.split(':'))
        if look == GRASS and not shades:
            shades = [self.land.turf(x, z, False) for x, _, z in ring]
        self.m.towards(ring, (0, 1, 0), None, shades)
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

    def lay(self, shape, look, lift=0.03, shade=None):
        """Paves a part of it, such as a path up the slope."""
        self.m.paint(*look.split(':'))
        for k in self.tree.query(shape, predicate='intersects'):
            for part in shapely.get_parts(self.outlines[k].intersection(shape)):
                if part.geom_type != 'Polygon' or part.area < 0.01:
                    continue
                rings = [list(part.exterior.coords)[:-1]] if part.convex_hull.area - part.area < 1e-4 else \
                    [list(t.exterior.coords)[:3] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(part))]
                for ring in rings:
                    self.m.towards([(x, self.level(k, x, z) + lift, z) for x, z in ring], (0, 1, 0), None, [shade] * len(ring) if shade else None)
