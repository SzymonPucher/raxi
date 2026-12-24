"""The ground, the roads and the map data around the modelled streets.

Heights come from the game itself (game_map.json, see export_game_map.ts), so everything stands exactly
on the ground the taxi drives on. Buildings, addresses and paths come from OpenStreetMap (map_data.json).
"""
import colorsys
import json
import math
import os

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))


SUNLIT = 1.3          # the game brightens the streets by this much, see streetMaterials.ts
ZONES = {'park': '4ea64b', 'forest': '2f6838', 'cemetery': '407c4b', 'lawn': '6ab354', 'meadow': '6da44b'}


def load(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as file:
        return json.load(file)


class Ground:
    """The terrain mesh of the game: square cells, each split into two triangles."""

    def __init__(self, data):
        self.x0, self.z0, self.cell = data['x0'], data['z0'], data['cell']
        self.grid = np.array(data['heights'], float) * data['unit']

    def height(self, x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        rows, columns = self.grid.shape
        fx, fz = np.clip((x - self.x0) / self.cell, 0, columns - 1 - 1e-9), np.clip((z - self.z0) / self.cell, 0, rows - 1 - 1e-9)
        ix, iz = fx.astype(int), fz.astype(int)
        fx, fz = fx - ix, fz - iz
        a, b, c, d = self.grid[iz, ix], self.grid[iz + 1, ix], self.grid[iz + 1, ix + 1], self.grid[iz, ix + 1]
        y = np.where(fx + fz <= 1, a + (d - a) * fx + (b - a) * fz, c + (b - c) * (1 - fx) + (d - c) * (1 - fz))
        return float(y) if y.ndim == 0 else y

    def along(self, points, longest=60.0):
        """Adds the points where a line crosses an edge of the terrain, so that it can lie on the ground."""
        out = []
        for (ax, az), (bx, bz) in zip(points, points[1:]):
            stops = {0.0, 1.0}
            for a, b in (((ax - self.x0) / self.cell, (bx - self.x0) / self.cell), ((az - self.z0) / self.cell, (bz - self.z0) / self.cell),
                         ((ax - self.x0 + az - self.z0) / self.cell, (bx - self.x0 + bz - self.z0) / self.cell)):
                if abs(b - a) > 1e-9:
                    for k in range(math.ceil(min(a, b)), math.floor(max(a, b)) + 1):
                        t = (k - a) / (b - a)
                        if 0.002 < t < 0.998:
                            stops.add(round(t, 5))
            length = math.dist((ax, az), (bx, bz))
            stops = sorted(stops)
            for s, t in zip(stops, stops[1:]):
                parts = max(1, math.ceil((t - s) * length / longest))
                for k in range(parts):
                    u = s + (t - s) * k / parts
                    out.append((ax + (bx - ax) * u, az + (bz - az) * u))
        out.append(tuple(points[-1]))
        return out

    def drape(self, shape):
        """Cuts a shape along the terrain's edges. Returns convex pieces that are flat on the ground, as lists of (x, z)."""
        pieces = []
        for part in shapely.get_parts(shape):
            if part.geom_type != 'Polygon' or part.area < 0.02:
                continue
            x0, z0, x1, z1 = part.bounds
            c = self.cell
            ix = np.arange(math.floor((x0 - self.x0) / c), math.ceil((x1 - self.x0) / c))
            iz = np.arange(math.floor((z0 - self.z0) / c), math.ceil((z1 - self.z0) / c))
            gx, gz = np.meshgrid(self.x0 + ix * c, self.z0 + iz * c)
            gx, gz = gx.ravel(), gz.ravel()
            a, b, d, e = (np.stack(p, 1) for p in ((gx, gz), (gx, gz + c), (gx + c, gz), (gx + c, gz + c)))
            tris = shapely.polygons(np.concatenate([np.stack([a, b, d, a], 1), np.stack([b, e, d, b], 1)]))
            shapely.prepare(part)
            tris = tris[shapely.intersects(part, tris)]
            inside = shapely.contains_properly(part, tris) if len(tris) else []
            for t, whole in zip(tris, inside):
                cut = t if whole else shapely.set_precision(t.intersection(part), 0.001)          # corners closer than that would fall together
                for g in shapely.get_parts(cut):
                    if g.geom_type != 'Polygon' or g.area < 0.01:
                        continue
                    ring = list(g.exterior.coords)[:-1]
                    if not g.interiors and g.convex_hull.area - g.area < 1e-4 and len(ring) <= 8:
                        pieces.append(ring)
                    else:
                        pieces += [list(q.exterior.coords)[:3] for q in shapely.get_parts(shapely.constrained_delaunay_triangles(g)) if q.area > 1e-3]
        return pieces


class Street:
    """One modelled street: a centre line with a distance along it and an offset to its right."""

    def __init__(self, name, line):
        self.name, self.line = name, LineString(line)

    def locate(self, x, z):
        p = Point(x, z)
        s = self.line.project(p)
        a, b = self.line.interpolate(max(0, s - 0.5)), self.line.interpolate(min(self.line.length, s + 0.5))
        ux, uz = (b.x - a.x) / max(1e-6, a.distance(b)), (b.y - a.y) / max(1e-6, a.distance(b))
        q = self.line.interpolate(s)
        return s, (x - q.x) * -uz + (z - q.y) * ux

    def at(self, s, off=0.0):
        """Point `s` metres along the street, `off` metres to the right, and the direction of travel there.
        Before the start and past the end the street goes on straight."""
        t = min(max(s, 0.0), self.line.length)
        a, b = self.line.interpolate(max(0, t - 0.5)), self.line.interpolate(min(self.line.length, t + 0.5))
        n = max(1e-6, a.distance(b))
        ux, uz = (b.x - a.x) / n, (b.y - a.y) / n
        q = self.line.interpolate(t)
        return q.x + ux * (s - t) - uz * off, q.y + uz * (s - t) + ux * off, ux, uz

    def beside(self, s0, s1, off):
        """The line that runs beside the street at a fixed distance to its right (negative: left)."""
        count = max(1, round((s1 - s0) / 4))
        return LineString([self.at(s0 + (s1 - s0) * k / count, off)[:2] for k in range(count + 1)]).simplify(0.05)

    def strip(self, s0, s1, near, far):
        """The ground between two distances to the right (negative: left) of the street, from `s0` to `s1` metres along it."""
        count = max(1, round((s1 - s0) / 4))
        steps = [s0 + (s1 - s0) * k / count for k in range(count + 1)]
        a, b = [self.at(s, near)[:2] for s in steps], [self.at(s, far)[:2] for s in steps]
        return Polygon(a + b[::-1]).buffer(0)


def roundabout(centre, parts):
    """The lawn of a roundabout and everything inside the outer edge of its road, as VectorRoads.ts draws them: the road runs
    at a distance from the centre that changes evenly from one junction to the next."""
    cx, cz = centre
    half = max(7.0, sum(r['width'] for r in parts) / len(parts)) / 2
    corners = sorted({(math.atan2(z - cz, x - cx), math.dist((x, z), centre)) for r in parts for x, z in (r['a'], r['b'])})
    angles, radii = [], []
    for (a0, r0), (a1, r1) in zip(corners, corners[1:] + [(corners[0][0] + math.tau, corners[0][1])]):
        angles += np.linspace(a0, a1, 12, endpoint=False).tolist()
        radii += np.linspace(r0, r1, 12, endpoint=False).tolist()
    return [Polygon([(cx + math.cos(a) * (r + off), cz + math.sin(a) * (r + off)) for a, r in zip(angles, radii)]) for off in (-half, half)]


class Bank:
    """Earth heaped up beside a street, which the terrain of the game does not have. It climbs from `foot` to `top` metres beside
    the axis, stays level as far as `brow` and has come down again at `back`. At both ends it runs out over `taper` metres, and
    it falls to the level of any road or sidewalk (`paved`) that cuts through it."""

    def __init__(self, street, s0, s1, foot, top, brow, back, high, taper=12.0, paved=Polygon()):
        self.street, self.s0, self.s1, self.taper, self.high = street, s0, s1, taper, high
        self.offs = (foot, top, brow, back)
        self.shape = street.strip(s0, s1, foot, back)
        self.bounds = self.shape.bounds
        self.paved = paved.intersection(self.shape.buffer(2 * high))

    def rise(self, x, z):
        x0, z0, x1, z1 = self.bounds
        if not (x0 <= x <= x1 and z0 <= z <= z1):
            return 0.0
        s, off = self.street.locate(x, z)
        ends = max(0.0, min(1.0, (s - self.s0) / self.taper, (self.s1 - s) / self.taper))
        if ends and not self.paved.is_empty:
            ends *= min(1.0, self.paved.distance(Point(x, z)) / (2 * self.high))
        return self.high * ends * float(np.interp(off, self.offs, (0, 1, 1, 0)))


class Land:
    """Everything that is given: ground, roads, places that must stay free, buildings, addresses."""

    def __init__(self):
        self.game, self.osm = load('game_map.json'), load('map_data.json')
        self.ground, self.banks = Ground(self.game['ground']), []
        carriageways, walks, rings = [], [], {}
        self.roads = []
        for r in self.game['roads']:
            line = LineString([r['a'], r['b']])
            self.roads.append((r, line))
            if 'ring' in r:
                rings.setdefault(tuple(r['ring']), []).append(r)
                continue
            carriageways.append(line.buffer(r['width'] / 2, quad_segs=6))
            if r['left'] or r['right']:
                (ax, az), (bx, bz) = r['a'], r['b']
                n = max(1e-6, line.length)
                ox, oz = -(bz - az) / n, (bx - ax) / n        # to the right
                for side, width in ((1, r['right']), (-1, r['left'])):
                    if width:
                        k0, k1 = side * r['width'] / 2, side * (r['width'] / 2 + width)
                        walks.append(Polygon([(ax + ox * k0, az + oz * k0), (bx + ox * k0, bz + oz * k0),
                                              (bx + ox * k1, bz + oz * k1), (ax + ox * k1, az + oz * k1)]))
                        walks.append(Point(ax, az).buffer(r['width'] / 2 + width, quad_segs=6))
                        walks.append(Point(bx, bz).buffer(r['width'] / 2 + width, quad_segs=6))
        self.lawns = []          # in the middle of roundabouts
        for centre, parts in rings.items():
            lawn, ring = roundabout(centre, parts)
            self.lawns.append(lawn)
            carriageways.append(ring.difference(lawn))
            walks.append(ring.buffer(max(max(r['left'], r['right']) for r in parts)))
        self.carriageway = unary_union(carriageways)
        self.street_area = unary_union([self.carriageway, *walks])
        self.road_tree = shapely.STRtree([line for _, line in self.roads])
        self.spots = [Point(p) for p in self.game['spots']]
        self.zones = [(g['kind'], Polygon(g['polygon'])) for g in self.game['greenZones']]
        self.zone_bounds = [outline.bounds for _, outline in self.zones]
        for _, outline in self.zones:
            shapely.prepare(outline)
        self.on_road = self.carriageway.buffer(0.2)
        shapely.prepare(self.on_road)
        self.landmarks = unary_union([Polygon(p).buffer(0) for m in self.game['landmarks'] for p in [*m['outlines'], *m['lots']] if len(p) > 2])
        self.keep_clear = unary_union([*(p.buffer(1.7) for p in self.spots), *(LineString(r).buffer(3.2) for r in self.game['railLines']),
                                       *(Point(g['x'], g['z']).buffer(17) for g in self.game['garages']),
                                       *(Point(r['x'], r['z']).buffer(max(r['length'], r['width'])) for r in self.game['ramps'])])

    def height(self, x, z):
        """The height of the ground, with the banks that the streets have added to it."""
        return self.ground.height(x, z) + max((bank.rise(x, z) for bank in self.banks), default=0.0)

    def turf(self, x, z, paved=True):
        """The colour the game gives its own grass at a point, for lawns that have to blend with it. Follows Terrain.ts.
        Without `paved` it stays green in the few places where the game's bare ground is grey."""
        organic = math.sin(x * 0.032 + z * 0.017) * math.cos(z * 0.029 - x * 0.013) * 0.028
        kind = next((k for (k, outline), (x0, z0, x1, z1) in zip(self.zones, self.zone_bounds)
                     if x0 <= x <= x1 and z0 <= z <= z1 and shapely.contains_xy(outline, x, z)), None)
        away = math.dist((x, z), self.game['townCentre'])
        if kind in ZONES:
            base, share, turn = ZONES[kind], {'forest': 0.85, 'cemetery': 0.6, 'lawn': 0.7, 'meadow': 1.1}.get(kind, 1.0), (0.01, -0.02) if kind == 'meadow' else (0, 0)
        elif away <= 190:
            base, share, turn = 'b8ad9c' if away <= 68 else '9e988e', 0.4, (0, 0)
        elif paved and any(abs(x - px) < w and abs(z - pz) < d for px, pz, w, d in self.game['paved']):
            base, share, turn = '8e8d88', 0.4, (0, 0)
        elif away <= 680:
            base, share, turn = '78a958', 0.9, (0, 0)
        else:
            base, share, turn = '6ba04b', 1.1, (0.008, -0.02)
        # three.js turns hue, saturation and lightness of the linear colour
        hue, light, full = colorsys.rgb_to_hls(*(((c / 255 + 0.055) / 1.055) ** 2.4 for c in bytes.fromhex(base)))
        return tuple(c / SUNLIT for c in colorsys.hls_to_rgb(hue + turn[0], light + organic * share, full + turn[1]))

    def nearest_road(self, x, z):
        """The closest road: its record, the distance to its axis and the direction from it to the point."""
        k = self.road_tree.nearest(Point(x, z))
        r, line = self.roads[k]
        q = line.interpolate(line.project(Point(x, z)))
        d = math.dist((q.x, q.y), (x, z))
        return r, d, ((x - q.x) / max(d, 1e-6), (z - q.y) / max(d, 1e-6))
