"""Terrain of the Czernica map: a gently sloped base, the river and the road cut under the railway.

The base is linear on a 48 m triangle grid, so everywhere except the river banks and the road cut the
4 m height map used by the game lies exactly on the big triangles, and two triangles per 48 m tile
are enough to draw and to collide with.
"""
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import linemerge, unary_union

HALF, COARSE, FINE = 1200, 48, 4
COARSE_N, FINE_N = 2 * HALF // COARSE, 2 * HALF // FINE
DATUM = 126.0
WATER_LEVEL = -6.6
BANK = -5.5
RIVER_BED = -7.4

# Wrocławska dips under the railway. Distances run along the road from its western end; offsets are
# metres to the right (south) of the centre line, read from the retaining walls in OpenStreetMap.
CUT_FROM, CUT_TO, CUT_FLOOR = 592.0, 812.0, (700.0, 740.0)      # it ends just before Radosna joins
CUT_DEPTH = 4.7
CUT_LEFT, CUT_RIGHT = -5.0, 6.1
PATH_LEFT, PATH_FROM, PATH_TO, PATH_FLOOR, PATH_DEPTH = -12.3, 650.0, 800.0, (712.0, 740.0), 2.75


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _dip(s, start, stop, floor, depth):
    return depth * smoothstep((s - start) / (floor[0] - start)) * smoothstep((stop - s) / (stop - floor[1]))


class RoadFrame:
    """Distance along / offset from the main road, for whole arrays of points."""

    def __init__(self, line):
        self.line = line

    def locate(self, x, z):
        points = shapely.points(np.ravel(x), np.ravel(z))
        s = shapely.line_locate_point(self.line, points)
        near = shapely.line_interpolate_point(self.line, s)
        ahead = shapely.line_interpolate_point(self.line, np.minimum(s + 0.5, self.line.length))
        back = shapely.line_interpolate_point(self.line, np.maximum(s - 0.5, 0))
        dx, dz = shapely.get_x(ahead) - shapely.get_x(back), shapely.get_y(ahead) - shapely.get_y(back)
        n = np.hypot(dx, dz)
        rx, rz = np.ravel(x) - shapely.get_x(near), np.ravel(z) - shapely.get_y(near)
        d = (dx * rz - dz * rx) / n
        far = np.hypot(rx, rz)
        return s.reshape(np.shape(x)), np.where(np.abs(d) < far * 0.7, np.copysign(far, d), d).reshape(np.shape(x))

    def band(self, start, stop, left, right, step=4.0):
        s = np.linspace(start, stop, max(2, int((stop - start) / step)))
        return Polygon(self.offset(s, left) + self.offset(s[::-1], right))

    def offset(self, s, d):
        s = np.atleast_1d(s)
        ahead = shapely.line_interpolate_point(self.line, s + 0.5)
        back = shapely.line_interpolate_point(self.line, s - 0.5)
        mid = shapely.line_interpolate_point(self.line, s)
        dx, dz = shapely.get_x(ahead) - shapely.get_x(back), shapely.get_y(ahead) - shapely.get_y(back)
        n = np.hypot(dx, dz)
        return list(zip(shapely.get_x(mid) - dz / n * d, shapely.get_y(mid) + dx / n * d))


def _triangle_sample(grid, step, x, z):
    """Height on the grid's triangles, split along the same diagonal as THREE.PlaneGeometry."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    n = grid.shape[0] - 1
    fx, fz = np.clip((x + HALF) / step, 0, n - 1e-9), np.clip((z + HALF) / step, 0, n - 1e-9)
    ix, iz = fx.astype(int), fz.astype(int)
    fx, fz = fx - ix, fz - iz
    a, b, c, d = grid[iz, ix], grid[iz + 1, ix], grid[iz + 1, ix + 1], grid[iz, ix + 1]
    return np.where(fx + fz <= 1, a + (d - a) * fx + (b - a) * fz, c + (b - c) * (1 - fx) + (d - c) * (1 - fz))


class Ground:
    def __init__(self, data):
        main = linemerge([LineString(w['pts']) for w in data['ways']
                          if w['name'] == 'Wrocławska' and w['cls'] == 'secondary'])
        self.frame = RoadFrame(main)
        self.water = unary_union([Polygon(a['pts'], a.get('holes')).buffer(0) for a in data['areas']
                                  if a['layer'] == 'water' and a['shape'] == 'poly']).buffer(0)
        self.water = unary_union([g for g in shapely.get_parts(self.water) if g.area > 700])

        ticks = np.arange(-HALF, HALF + 1, COARSE)
        cx, cz = np.meshgrid(ticks, ticks)
        base = np.array(data['heights']['rows']) - DATUM
        shapely.prepare(self.water)
        to_water = shapely.distance(self.water, shapely.points(cx, cz))
        self.coarse = np.round(BANK + (base - BANK) * smoothstep((to_water - 40) / 120), 2)

        ticks = np.arange(-HALF, HALF + 1, FINE)
        fx, fz = np.meshgrid(ticks, ticks)
        self.fine = self.natural(fx, fz)
        inner = self.water.buffer(-1.5)
        shapely.prepare(inner)
        self.fine[shapely.contains_xy(inner, fx, fz)] = RIVER_BED

        around = shapely.contains_xy(self.frame.band(CUT_FROM, CUT_TO, -40, 40), fx, fz)
        s, d = self.frame.locate(fx[around], fz[around])
        reach = FINE * 1.45
        lowered = (d > CUT_LEFT - reach) & (d < CUT_RIGHT + reach)
        drop = np.where(lowered, _dip(s, CUT_FROM, CUT_TO, CUT_FLOOR, CUT_DEPTH), 0)
        # The footpath beside it lies higher than the road; keep the coarse grid well below its floor.
        beside = (d > PATH_LEFT - reach) & (d <= CUT_LEFT - reach)
        near = np.max([_dip(s + shift, PATH_FROM, PATH_TO, PATH_FLOOR, PATH_DEPTH) for shift in (-1.5 * FINE, 0, 1.5 * FINE)], axis=0)
        drop = np.where(beside & (near > 0.005), near + 0.3, drop)
        self.fine[around] -= drop
        self.fine = np.round(self.fine, 2)
        self.cut = self.frame.band(CUT_FROM, CUT_TO, CUT_LEFT, CUT_RIGHT)
        self.path_cut = self.frame.band(PATH_FROM, PATH_TO, PATH_LEFT, CUT_LEFT)

        # Cells whose ground was lowered but which lie outside the walls get a deck at the old height.
        touched = np.zeros_like(self.fine, bool)
        touched[around] = drop > 0.02
        cells = touched[:-1, :-1] | touched[1:, :-1] | touched[:-1, 1:] | touched[1:, 1:]
        iz, ix = np.nonzero(cells)
        self.deck = unary_union(shapely.box(ix * FINE - HALF, iz * FINE - HALF, (ix + 1) * FINE - HALF,
                                            (iz + 1) * FINE - HALF)).difference(self.cut)
        self.fine_tiles = np.zeros((COARSE_N, COARSE_N), bool)
        k = COARSE // FINE
        self.fine_tiles[iz // k, ix // k] = True

    def natural(self, x, z):
        return _triangle_sample(self.coarse, COARSE, x, z)

    def ground(self, x, z):
        return _triangle_sample(self.fine, FINE, x, z)

    def top(self, x, z):
        """Height of whatever a person outside the road cut stands on."""
        x, z = np.asarray(x, float), np.asarray(z, float)
        y = np.array(self.natural(x, z), float)
        inside = shapely.contains_xy(self.path_cut, x, z)
        if np.any(inside):
            s, _ = self.frame.locate(x[inside], z[inside])
            y[inside] -= _dip(s, PATH_FROM, PATH_TO, PATH_FLOOR, PATH_DEPTH)
        return y

    def path_floor(self, x, z):
        """The lowered footpath beside the road cut, also exactly on its edges."""
        s, _ = self.frame.locate(x, z)
        return self.natural(x, z) - _dip(s, PATH_FROM, PATH_TO, PATH_FLOOR, PATH_DEPTH)

    def surface(self, x, z):
        """Height of the drivable surface: inside the cut its floor, elsewhere the top."""
        x, z = np.asarray(x, float), np.asarray(z, float)
        return np.where(shapely.contains_xy(self.cut, x, z), self.ground(x, z), self.top(x, z))

    def _triangles(self, area, fine):
        """Grid triangles touching `area`, as an array of polygons."""
        step = FINE if fine else COARSE
        x0, z0, x1, z1 = area.bounds
        ix = np.arange(max(0, int((x0 + HALF) // step)), min(2 * HALF // step, int((x1 + HALF) // step) + 1))
        iz = np.arange(max(0, int((z0 + HALF) // step)), min(2 * HALF // step, int((z1 + HALF) // step) + 1))
        ix, iz = (g.ravel() for g in np.meshgrid(ix, iz))
        k = COARSE // step
        keep = self.fine_tiles[iz // k, ix // k] == fine
        x, z = ix[keep] * step - HALF, iz[keep] * step - HALF
        if len(x) == 0:
            return np.array([], object)
        a, b, c, d = (np.stack(p, -1).astype(float) for p in
                      ((x, z), (x, z + step), (x + step, z + step), (x + step, z)))
        return np.concatenate([shapely.polygons(np.stack([a, b, d, a], 1)),
                               shapely.polygons(np.stack([b, c, d, b], 1))])

    def drape(self, area, lift, height=None):
        """Cuts `area` along the terrain triangles and returns (vertices, triangles) lying on it."""
        height = height or self.top
        parts = [p for p in shapely.get_parts(area) if p.geom_type == 'Polygon' and p.area > 1e-3]
        points, triangles, count = [], [], 0
        for part in parts:
            for fine in (False, True):
                grid = self._triangles(part, fine)
                if len(grid) == 0:
                    continue
                shapely.prepare(part)
                grid = grid[shapely.intersects(part, grid)]
                inside = shapely.contains_properly(part, grid)
                pieces = np.concatenate([grid[inside], shapely.intersection(grid[~inside], part)])
                pieces = shapely.get_parts(pieces)
                pieces = pieces[(shapely.get_type_id(pieces) == 3) & (shapely.area(pieces) > 1e-4)]
                tris = shapely.get_parts(shapely.constrained_delaunay_triangles(pieces))
                tris = tris[shapely.area(tris) > 1e-5]
                if len(tris) == 0:
                    continue
                corners = shapely.get_coordinates(tris).reshape(-1, 4, 2)[:, :3]
                points.append(corners.reshape(-1, 2))
                triangles.append(np.arange(len(corners) * 3).reshape(-1, 3) + count)
                count += len(corners) * 3
        if not points:
            return np.zeros((0, 3)), np.zeros((0, 3), int)
        xz = np.concatenate(points)
        tri = np.concatenate(triangles)
        key, back = np.unique(np.round(xz, 3), axis=0, return_inverse=True)
        tri = back.ravel()[tri]
        y = np.asarray(height(key[:, 0], key[:, 1])) + lift
        verts = np.column_stack([key[:, 0], y, key[:, 1]])
        # Facing up: x right, z towards the viewer, so the winding must be counter-clockwise from above.
        a, b, c = (key[tri[:, i]] for i in range(3))
        turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        tri[turn > 0] = tri[turn > 0][:, ::-1]
        return verts, tri[turn != 0]


def point_height(ground, x, z):
    return float(ground.top(np.array([x]), np.array([z]))[0])


__all__ = ['Ground', 'RoadFrame', 'Point', 'point_height', 'smoothstep']
