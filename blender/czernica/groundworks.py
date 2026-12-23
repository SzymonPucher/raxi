"""Meshes of everything flat or linear: road surfaces, kerbs, markings, railway, underpass, water."""
import math
import random

import numpy as np
import shapely
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import substring, unary_union

from ground import SHORE, WATER_LEVEL, X0, X1, Z0, Z1
from meshkit import mix
from shells import towards
from streets import DRIVABLE, MAIN_ROAD, spec

LOOK = {'asphalt': ('Asphalt', '84817b'), 'pavers': ('Pavers', 'a39a94'), 'gravel': ('Gravel', 'aaa190'), 'dirt': ('Soil', '94805a')}
MAIN_ASPHALT = '6f6e6c'       # the main road: younger, darker tarmac than the side streets
LIFT = {'shoulder': 0.018, 'dirt': 0.022, 'gravel': 0.032, 'asphalt': 0.04, 'pavers': 0.045, 'drive': 0.052, 'walk': 0.085, 'mark': 0.05}
DRIVES = ['a39a94', '9b8f86', 'b0a79c', '8f8681', 'a88f80']


class Groundworks:
    """`town.cell(x, z)` hands out the Model for the ground there, `house` the one for what stands on it, `decal` the one for road paint."""

    def __init__(self, town, streets, plots, furniture, ground, buildings):
        self.town, self.streets, self.ground = town, streets, ground
        self.plots, self.furniture = plots, furniture
        self.live = [t for t, dead in furniture.tracks if not dead]
        self.rail_area = unary_union([t.buffer(2.6) for t in self.live])
        roads = [line.buffer(spec(w)[0] / 2 + 1.0) for w, line, *_ in streets.pieces if w['cls'] in DRIVABLE and w['name'] not in MAIN_ROAD]
        self.level_roads = shapely.STRtree(roads)
        self.level_road_parts = roads
        self.surfaces()
        self.markings()
        self.kerbs()
        self.railway()
        self.underpass()

    # -- helpers -------------------------------------------------------------------------------------

    def lay(self, area, look, lift, height=None, angle=0.0, decal=False, normal=None):
        """Drapes an area over the ground, square by square, with the paving turned by `angle`."""
        surface, colour = look
        c, s = math.cos(angle), math.sin(angle)
        for key, part in self.town.split(area):
            pts, tris = self.ground.drape(part, lift, height or self.ground.surface)
            if len(tris) == 0:
                continue
            m = (self.town.decals if decal else self.town.cells)[key]
            m.paint(surface, colour)
            x, z = pts[:, 0], pts[:, 2]
            u, v = (x * c + z * s) / m.tile, (-x * s + z * c) / m.tile
            u, v = u - math.floor(u.min()), v - math.floor(v.min())
            m.sheet(pts, tris, np.column_stack([u, v]))

    def heights(self, pts, fn):
        a = np.array(pts, float)
        return np.asarray(fn(a[:, 0], a[:, 1]), float)

    def ribbon(self, line, profile, look, height, step=12.0, rise=None, closed_uv=None):
        """Sweeps a cross-section [(offset to the right, height), ...] along a line.

        `rise(x, z)` may return a factor that flattens the profile, e.g. at level crossings."""
        n = max(1, int(math.ceil(line.length / step)))
        ticks = sorted({0.0, line.length, *[line.length * i / n for i in range(n + 1)], *[line.project(Point(p)) for p in line.coords]})
        ticks = [t for i, t in enumerate(ticks) if i == 0 or t - ticks[i - 1] > 0.05]
        pts = [line.interpolate(t) for t in ticks]
        xz = np.array([(p.x, p.y) for p in pts])
        d = np.gradient(xz, axis=0) if len(xz) > 1 else np.array([[1.0, 0.0]])
        d /= np.hypot(d[:, 0], d[:, 1])[:, None]
        y = self.heights(xz, height)
        k = np.ones(len(xz)) if rise is None else np.array([rise(p) for p in pts])
        rows = [[(xz[i, 0] - d[i, 1] * off, y[i] + (h if isinstance(h, float) else h(k[i])), xz[i, 1] + d[i, 0] * off) for off, h in profile] for i in range(len(xz))]
        surface, colour = look
        for i in range(len(rows) - 1):
            m = self.town.cell(*xz[i])
            m.paint(surface, colour)
            for j in range(len(profile) - 1):
                a, b, c, e = rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]
                uv = None
                if closed_uv:
                    v0, v1 = ticks[i] / m.tile, ticks[i + 1] / m.tile
                    v1, v0 = v1 - math.floor(v0), v0 - math.floor(v0)
                    uv = [(j / (len(profile) - 1), v0), ((j + 1) / (len(profile) - 1), v0), ((j + 1) / (len(profile) - 1), v1), (j / (len(profile) - 1), v1)]
                m.face([a, b, c, e], uv)

    # -- roads ---------------------------------------------------------------------------------------

    def surfaces(self):
        s = self.streets
        rng = random.Random(5)
        hard = unary_union([s.areas['asphalt'], s.areas['pavers'], s.areas['gravel']])
        paved = unary_union([hard, s.walk])
        shoulder = self.worn_edges(rng).difference(unary_union([paved, s.built.buffer(0.02), self.ground.cut.buffer(0.7)]))
        self.lay(shoulder, ('Soil', '8f8670'), LIFT['shoulder'])
        main = unary_union([line.buffer(spec(w)[0] / 2 + 0.05, cap_style='flat') for w, line, *_ in s.pieces if w['name'] in MAIN_ROAD])
        for name in ('dirt', 'gravel', 'asphalt', 'pavers'):
            area = s.areas[name].difference(self.rail_area) if name == 'dirt' else s.areas[name]
            if name == 'asphalt':
                self.lay(area.intersection(main), ('Asphalt', MAIN_ASPHALT), LIFT[name])
                area = area.difference(main)
            self.lay(area, LOOK[name], LIFT[name])
        # Repairs: darker and lighter strips cut into the old asphalt.
        patches = []
        for w, line, *_ in s.pieces:
            if w['cls'] in DRIVABLE and spec(w)[1] == 'asphalt' and line.length > 14:
                half = spec(w)[0] / 2
                for _ in range(int(line.length / (16 if w['name'] in MAIN_ROAD else 30))):
                    a, n = rng.uniform(2, line.length - 8), rng.uniform(1.2, 12)
                    off, width = rng.uniform(-half + 0.8, half - 0.8), rng.uniform(0.5, 2.2)
                    seg = substring(line, a, min(line.length - 1, a + n))
                    if seg.length < 0.8:
                        continue
                    strip = seg.offset_curve(off).buffer(width / 2, cap_style='flat')
                    patches.append((strip.intersection(s.areas['asphalt'].buffer(-0.12)), rng.choice(['5f5e5d', '6a6967', '585756', '8a8781'])))
        done = Polygon()
        for area, colour in patches:
            area = area.difference(done)
            if not area.is_empty and area.area > 0.4 and not area.intersects(self.ground.cut):
                done = unary_union([done, area.buffer(0.1)]) if done.area < 400 else area.buffer(0.1)
                self.lay(area, ('Asphalt', colour), LIFT['asphalt'] + 0.004, decal=True)
        for x, z in self.manholes(rng):
            m = self.town.decal(x, z)
            m.paint('Plain', '54534f')
            y = float(self.ground.surface(np.array([x]), np.array([z]))[0]) + LIFT['mark']
            m.face([(x + math.cos(a) * 0.33, y, z - math.sin(a) * 0.33) for a in [k / 10 * 2 * math.pi for k in range(10)]])
        taken = unary_union([paved, s.built])
        shapely.prepare(taken)
        for drive, along, b in self.plots.drives:
            r = random.Random('drive' + b.id)
            self.lay(drive.difference(taken), ('Pavers' if r.random() < 0.72 else 'Gravel', r.choice(DRIVES)), LIFT['drive'], angle=along)
        for walk, along in self.plots.walks:
            self.lay(walk.difference(taken), ('Slabs', 'b1aca3'), LIFT['drive'] - 0.004, angle=along)
        for piece, angle in s.walk_pieces:
            jeszkowice = piece.centroid.x < -1200          # its sidewalks are laid with sand-coloured pavers
            self.lay(piece, ('Pavers', 'b9ac9b' if jeszkowice else 'aaa6a1'), LIFT['walk'], angle=angle, height=self.ground.surface)
        # The outer rim of the sidewalks, so that they do not float.
        for part in shapely.get_parts(s.walk):
            for ring in [part.exterior, *part.interiors]:
                self.skirt(ring, LIFT['walk'], 'Concrete', '9b9891')

    def worn_edges(self, rng):
        """Bare soil beside the tarmac: a strip whose width wanders, as wheels and rain leave it."""
        strips = []
        for w, line, *_ in self.streets.pieces:
            if spec(w) is None or spec(w)[1] != 'asphalt' or line.length < 3:
                continue
            half, n = spec(w)[0] / 2, max(2, round(line.length / 4))
            ticks = [line.interpolate(k / n, normalized=True) for k in range(n + 1)]
            sides = [[], []]
            for k, p in enumerate(ticks):
                a, b = ticks[max(0, k - 1)], ticks[min(n, k + 1)]
                d = math.hypot(b.x - a.x, b.y - a.y) or 1
                nx, nz = -(b.y - a.y) / d, (b.x - a.x) / d
                for i, sgn in enumerate((1, -1)):
                    off = (half + rng.choice([0.12, 0.3, 0.45, 0.7, 1.0]) * rng.uniform(0.7, 1.2)) * sgn
                    sides[i].append((p.x + nx * off, p.y + nz * off))
            strips.append(Polygon(sides[0] + sides[1][::-1]).buffer(0))
        return unary_union(strips)

    def skirt(self, ring, lift, surface, colour):
        pts = list(ring.segmentize(12).coords)
        y = self.heights(pts, self.ground.surface)
        inside = shapely.is_ccw(ring)
        for i in range(len(pts) - 1):
            (ax, az), (bx, bz) = pts[i], pts[i + 1]
            if math.dist(pts[i], pts[i + 1]) < 0.03:
                continue
            m = self.town.cell(ax, az)
            m.paint(surface, colour)
            quad = [(bx, y[i + 1] - 0.05, bz), (ax, y[i] - 0.05, az), (ax, y[i] + lift, az), (bx, y[i + 1] + lift, bz)]
            m.face(quad if inside else quad[::-1])

    def manholes(self, rng):
        for w, line, *_ in self.streets.pieces:
            if w['cls'] in DRIVABLE and spec(w)[1] == 'asphalt':
                for s in np.arange(rng.uniform(5, 30), line.length - 3, 42):
                    p = line.offset_curve(rng.choice([-0.9, 0.9])).interpolate(s)
                    if not self.ground.cut.contains(p):
                        yield p.x, p.y

    def markings(self):
        self.lay(self.streets.white, ('Plain', 'e4e4df'), LIFT['mark'] + 0.004, decal=True)
        self.lay(self.streets.red, ('Plain', 'b23a30'), LIFT['mark'] + 0.004, decal=True)

    def kerbs(self):
        surface = self.ground.surface
        areas = self.streets.walk
        for line in self.streets.kerbs:
            line = line.simplify(0.03)
            if line.length < 0.5:
                continue
            p, q = line.interpolate(line.length / 2), line.interpolate(line.length / 2 + 0.05)
            side = 1.0 if areas.contains(Point(p.x - (q.y - p.y) * 5, p.y + (q.x - p.x) * 5)) else -1.0
            top = LIFT['walk'] + 0.018
            if side > 0:
                profile = [(0.0, 0.0), (0.0, top), (0.14, top), (0.14, 0.0)]
            else:
                profile = [(-0.14, 0.0), (-0.14, top), (0.0, top), (0.0, 0.0)]
            self.ribbon(line, profile, ('Concrete', 'b5b2ab'), surface, step=16)

    # -- railway -------------------------------------------------------------------------------------

    def rise(self, p):
        """1 on open track, 0 where a road crosses on the level."""
        near = self.level_roads.query(p.buffer(16))
        d = min((self.level_road_parts[i].distance(p) for i in near), default=99)
        return min(1.0, max(0.0, d - 1.0) / 13.0)

    def railway(self):
        top = 0.34
        natural = self.ground.natural
        for line, dead in self.furniture.tracks:
            if not dead:
                self.ribbon(line, [(-2.5, -0.05), (-1.55, lambda k: top * k + 0.008), (1.55, lambda k: top * k + 0.008), (2.5, -0.05)],
                            ('Ballast', '8b7c6c'), natural, step=9, rise=self.rise)
                self.ribbon(line, [(-1.3, lambda k: top * k + 0.022 * k + 0.004), (1.3, lambda k: top * k + 0.022 * k + 0.004)], ('Sleepers', '857464'), natural, step=9,
                            rise=self.rise, closed_uv=True)
            low = 0.0 if dead else top
            for off in (-0.7175, 0.7175):
                lift = lambda k, low=low: low * k + 0.045 + 0.13 * (k if not dead else 0.6)
                self.ribbon(line, [(off - 0.036, lambda k, low=low: low * k), (off - 0.036, lift)], ('Plain', '5d4434'), natural, step=9, rise=self.rise)
                self.ribbon(line, [(off - 0.036, lift), (off + 0.036, lift)], ('Plain', '6e5342' if dead else 'b4b7ba'), natural, step=9, rise=self.rise)
                self.ribbon(line, [(off + 0.036, lift), (off + 0.036, lambda k, low=low: low * k)], ('Plain', '5d4434'), natural, step=9, rise=self.rise)
        # Contact wires over the running lines.
        self.wires = []
        for line in self.live:
            if line.length < 60:
                continue
            for a in np.arange(0, line.length - 1, 58.0):
                b = min(line.length, a + 58.0)
                p, q = line.interpolate(a), line.interpolate(b)
                y0, y1 = (self.heights([(p.x, p.y), (q.x, q.y)], natural)).tolist()
                self.wires.append([(p.x, y0 + 5.75, p.y), (q.x, y1 + 5.75, q.y)])
                self.wires.append([(p.x + (q.x - p.x) * t, (y0 + (y1 - y0) * t) + 7.0 - 3.2 * t * (1 - t), p.y + (q.y - p.y) * t) for t in np.linspace(0, 1, 7)])

    def platform(self, polygon, height=0.55):
        """Station platform: slabs with a pale edge."""
        y = float(self.ground.natural(np.array([polygon.centroid.x]), np.array([polygon.centroid.y]))[0])
        for _, part in self.town.split(polygon):
            m = self.town.house(part.centroid.x, part.centroid.y)
            m.paint('Slabs', 'aba79e')
            m.plan(part, y - 0.4, y + height)
        rim = polygon.difference(polygon.buffer(-0.45))
        for _, part in self.town.split(rim):
            m = self.town.house(part.centroid.x, part.centroid.y)
            m.paint('Concrete', 'e2dfd6')
            m.flat(part, lambda x, z: (x, y + height + 0.012, z), -1)

    # -- the dip under the railway -------------------------------------------------------------------

    def underpass(self):
        g = self.ground
        from ground import CUT_FROM, CUT_LEFT, CUT_RIGHT, CUT_TO, PATH_FROM, PATH_LEFT, PATH_TO
        self.lay(g.path_cut, ('Pavers', 'a5a19b'), 0.03, height=g.path_floor)
        self.caps = [g.drape(part, 0.0, g.natural) for _, part in self.town.split(g.deck.difference(g.path_cut))]
        self.path_floor = g.drape(g.path_cut, 0.0, g.path_floor)
        self.wall_boxes = []

        def wall(d, start, stop, low, high, facing, coping=0.22):
            s = np.linspace(start, stop, max(2, int((stop - start) / 4)))
            pts = g.frame.offset(s, d)
            y0, y1 = self.heights(pts, low), self.heights(pts, high)
            n = g.frame.offset(s, d + facing)
            for i in range(len(s) - 1):
                (ax, az), (bx, bz) = pts[i], pts[i + 1]
                if max(y1[i] - y0[i], y1[i + 1] - y0[i + 1]) < 0.06:
                    continue
                m = self.town.house(ax, az)
                away = (n[i][0] - ax, 0, n[i][1] - az)
                m.paint('Concrete', 'bcb9b2' if i % 3 else 'b3b0a9')
                towards(m, [(ax, y0[i] - 0.3, az), (bx, y0[i + 1] - 0.3, bz), (bx, y1[i + 1] + coping, bz), (ax, y1[i] + coping, az)], away)
                back = 0.3
                ox, oz, px, pz = ax - away[0] * back, az - away[2] * back, bx - (n[i + 1][0] - bx) * back, bz - (n[i + 1][1] - bz) * back
                m.paint('Concrete', 'cac7c0')
                towards(m, [(ax, y1[i] + coping, az), (bx, y1[i + 1] + coping, bz), (px, y1[i + 1] + coping, pz), (ox, y1[i] + coping, oz)], (0, 1, 0))
                towards(m, [(ox, y1[i] - 0.2, oz), (px, y1[i + 1] - 0.2, pz), (px, y1[i + 1] + coping, pz), (ox, y1[i] + coping, oz)], (-away[0], 0, -away[2]))
                self.wall_boxes.append(((ax + ox + bx + px) / 4, (az + oz + bz + pz) / 4, math.dist(pts[i], pts[i + 1]) / 2 + 0.05, 0.16,
                                        math.atan2(-(bz - az), bx - ax), min(y0[i], y0[i + 1]) - 0.3, max(y1[i], y1[i + 1]) + coping + 0.75))
        wall(CUT_RIGHT, CUT_FROM, CUT_TO, g.ground, g.natural, -1)
        in_path = lambda x, z: g.path_floor(x, z)
        wall(CUT_LEFT, CUT_FROM, PATH_FROM, g.ground, g.natural, 1)
        wall(CUT_LEFT, PATH_FROM, PATH_TO, g.ground, in_path, 1)
        wall(CUT_LEFT, PATH_TO, CUT_TO, g.ground, g.natural, 1)
        wall(PATH_LEFT, PATH_FROM, PATH_TO, in_path, g.natural, 1)
        # Bridge slab under the tracks, on piers between road and footpath.
        gap = unary_union([g.cut, g.path_cut])
        slab = unary_union([t.buffer(4.2, cap_style='flat') for t in self.live]).buffer(1.5).buffer(-1.5).intersection(gap.buffer(0.5))
        for part in shapely.get_parts(slab):
            c = part.centroid
            deep = float(g.natural(np.array([c.x]), np.array([c.y]))[0] - g.ground(np.array([c.x]), np.array([c.y]))[0])
            # Where the siding meets the road at the top of the ramp, it crosses on the level.
            if part.area < 20 or deep < 3:
                continue
            y = float(g.natural(np.array([c.x]), np.array([c.y]))[0])
            m = self.town.house(c.x, c.y)
            m.paint('Concrete', 'b3b0a8')
            m.plan(part, y - 0.78, y + 0.02)
            m.paint('Concrete', '8f8c85')
            m.flat(part, lambda x, z: (x, y - 0.78, z), 1)
            edge = part.exterior.intersection(gap.buffer(-0.4))
            for line in shapely.get_parts(edge):
                if line.geom_type == 'LineString' and line.length > 3:
                    self.plots.bridge_rails.append(('rail_white', '8d9396', list(line.simplify(0.25).coords), 1.1))
        self.bridge = slab

    def water(self):
        """The Odra backwater as one flat sheet; the game gives it its shine."""
        from meshkit import Model
        m = Model('water')
        m.paint('Plain', '4b5f55')
        area = self.ground.water.intersection(box(X0 - 30, Z0 - 30, X1 + 30, Z1 + 30)).buffer(SHORE)
        for part in shapely.get_parts(area):
            m.flat(part.simplify(0.4), lambda x, z: (x, WATER_LEVEL, z), -1)
        return m


__all__ = ['Groundworks', 'LOOK', 'mix', 'MultiPoint']
