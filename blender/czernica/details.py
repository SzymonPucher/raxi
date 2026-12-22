"""The small things that make streets look lived in: verge grass, fallen leaves, crossing gates,
graves, playgrounds, goals, the corn along Gajowa and what stands around in gardens."""
import math
import random

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, unary_union

from ground import SHORE, X0, X1, Z0, Z1
from plots import lines_in
from streets import DRIVABLE, MAIN_ROAD, spec


class Details:
    """Adds to `furniture.items`; `lines` holds pitch markings as (area, colour)."""

    def __init__(self, data, streets, plots, greenery, furniture, buildings, ground, keep_clear, bell):
        self.streets, self.plots, self.ground = streets, plots, ground
        self.put, self.furniture = furniture.put, furniture
        self.lines = []
        self.trees = shapely.STRtree([Point(t[1], t[2]) for t in greenery.trees])
        self.paved = unary_union([streets.driven, streets.walk, *[d for d, *_ in plots.drives], *[w for w, _ in plots.walks]])
        self.blocked = unary_union([self.paved.buffer(0.2), streets.built.buffer(0.3), ground.water.buffer(SHORE), ground.cut.buffer(1), *keep_clear])
        shapely.prepare(self.paved)
        shapely.prepare(self.blocked)
        self.level_crossing()
        self.village_signs()
        self.square(bell)
        self.town_hall(buildings)
        self.cemetery(data)
        self.sport(data)
        self.corn(data)
        self.gardens(buildings)
        self.verges()
        self.fallen_leaves(greenery)

    def clear(self, x, z, gap=0.0):
        if gap == 0:
            return not shapely.contains_xy(self.blocked, x, z)
        spot = Point(x, z).buffer(gap)
        return not self.blocked.intersects(spot) and len(self.trees.query(spot, 'intersects')) == 0

    def areas(self, data, cls):
        seen = box(X0 + 20, Z0 + 20, X1 - 20, Z1 - 20)
        for a in data['areas']:
            if a['cls'] == cls and a['shape'] == 'poly':
                p = Polygon(a['pts']).buffer(0)
                if p.geom_type == 'Polygon' and p.intersects(seen):
                    yield p

    # -- places --------------------------------------------------------------------------------------

    def level_crossing(self):
        """Wojska Polskiego crosses the tracks on the level, behind lifted barriers."""
        tracks = unary_union([t for t, dead in self.furniture.tracks if not dead])
        ways = [(w, line) for w, line, *_ in self.streets.pieces if w['name'] == 'Wojska Polskiego']
        for line in lines_in(linemerge([line for _, line in ways])):
            if not line.intersects(tracks):
                continue
            at = [line.project(p) for p in shapely.get_parts(line.intersection(tracks)) if p.geom_type == 'Point']
            for s, way in ((min(at) - 5.5, 1), (max(at) + 5.5, -1)):
                p, q = line.interpolate(s), line.interpolate(s + 0.5)
                n = math.hypot(q.x - p.x, q.y - p.y)
                ux, uz = (q.x - p.x) / n * way, (q.y - p.y) / n * way
                off = spec(ways[0][0])[0] / 2 + 2.6          # behind the sidewalk
                yaw = math.atan2(-ux, -uz)
                # Signals stand on both sides of the road, the barrier on the right.
                self.put('crossing_gate', p.x - uz * off, p.y + ux * off, yaw)
                self.put('crossing_signal', p.x - uz * (off + 0.2) - ux * 1.2, p.y + ux * (off + 0.2) - uz * 1.2, yaw)
                self.put('crossing_signal', p.x + uz * (off + 0.6) - ux * 0.6, p.y - ux * (off + 0.6) - uz * 0.6, yaw)

    def village_signs(self):
        """Name boards on the right of whoever drives in; the last pair is the direction into the village."""
        czernica, jeszkowice = 'sign_town', 'sign_town_jeszkowice'
        for asset, name, end, into in ((czernica, 'Wrocławska', (-1262, -502), (1, 0)), (czernica, 'Wrocławska', (1035, -52), (-1, 0)),
                                       (czernica, 'Wojska Polskiego', (585, -430), (0, 1)), (jeszkowice, 'Wrocławska', (-1279, -507), (-1, 0)),
                                       (jeszkowice, 'Jelczańska', (-1752, -620), (1, 0)), (jeszkowice, 'Główna', (-1290, -1165), (0, 1))):
            lines = [(w, l) for w, l, *_ in self.streets.pieces if w['name'] == name]
            w, line = min(lines, key=lambda wl: wl[1].distance(Point(end)))
            s = line.project(Point(end))
            p, q = line.interpolate(max(0.1, s) - 0.1), line.interpolate(s + 0.4)
            ux, uz = q.x - p.x, q.y - p.y
            n = math.copysign(math.hypot(ux, uz), ux * into[0] + uz * into[1])
            ux, uz = ux / n, uz / n
            off = spec(w)[0] / 2 + 2.2
            self.put(asset, p.x - uz * off, p.y + ux * off, math.atan2(-ux, -uz))

    def square(self, bell):
        x, z = bell
        for dx in (-3.7, 3.7):
            self.put('topiary', x + dx, z - 1.6, 0.0, scale=2.3)
        for dx, dz in ((-6.2, -3.6), (6.2, -3.6), (-2.2, -4.4), (2.2, -4.4)):
            if self.clear(x + dx, z + dz):
                self.put('planter', x + dx, z + dz, 0.4)
        for dx, dz, yaw in ((-5.4, 3.2, 2.2), (5.4, 3.2, -2.2)):
            if self.clear(x + dx, z + dz):
                self.put('bench', x + dx, z + dz, yaw)
        for dx, dz in ((-7.5, 1.0), (7.5, 1.0), (0, 6.5)):
            if self.clear(x + dx, z + dz):
                self.put('info_board', x + dx, z + dz, math.atan2(-dx, -dz) + math.pi)
                break

    def town_hall(self, buildings):
        hall = next((b for b in buildings if b.landmark == 'town_hall'), None)
        if not hall:
            return
        c = hall.poly.centroid
        road = min((l for w, l, *_ in self.streets.pieces if w['cls'] in DRIVABLE), key=lambda l: l.distance(c))
        gate = road.interpolate(road.project(c))
        edge = hall.poly.exterior.interpolate(hall.poly.exterior.project(gate))
        ux, uz = gate.x - edge.x, gate.y - edge.y
        n = math.hypot(ux, uz)
        ux, uz = ux / n, uz / n
        yaw = math.atan2(ux, uz)
        for asset, across, out in (('flagpole', 4.0, 1.6), ('flagpole', 5.4, 1.6), ('bike_rack', -6.0, 1.3), ('planter', -2.4, 1.2), ('planter', 2.4, 1.2),
                                   ('info_board', 8.0, 1.0), ('bench', -9.0, 1.0)):
            x, z = edge.x + ux * out + uz * across, edge.y + uz * out - ux * across
            if not shapely.contains_xy(self.streets.driven, x, z) and not self.streets.built.contains(Point(x, z)):
                self.put(asset, x, z, yaw)

    def cemetery(self, data):
        rng = random.Random(1740)
        for area in self.areas(data, 'cemetery'):
            inner = area.buffer(-1.6)
            frame = area.minimum_rotated_rectangle.exterior.coords
            a, b, c = frame[0], frame[1], frame[2]
            if math.dist(a, b) < math.dist(b, c):
                a, b, c = b, c, frame[3]
            long, wide = math.dist(a, b), math.dist(b, c)
            ux, uz, vx, vz = (b[0] - a[0]) / long, (b[1] - a[1]) / long, (c[0] - b[0]) / wide, (c[1] - b[1]) / wide
            yaw = math.atan2(vx, vz)
            for row in np.arange(2.6, wide, 3.4):
                for s in np.arange(1.6, long, 1.55):
                    # Paths: one down the middle, one across.
                    if abs(s - long / 2) < 1.5 or abs(row - wide / 2) < 1.2 or rng.random() < 0.16:
                        continue
                    x, z = a[0] + ux * s + vx * row, a[1] + uz * s + vz * row
                    if inner.contains(Point(x, z)) and self.clear(x, z, 0.5):
                        self.put(rng.choice(['grave', 'grave', 'grave_light']), x, z, yaw + rng.uniform(-0.03, 0.03),
                                 tint=rng.choice(['ffffff', 'd8d4cc']))

    def sport(self, data):
        for area in self.areas(data, 'playground'):
            c, rng = area.representative_point(), random.Random(round(area.area))
            for asset, gap in (('swing', 2.2), ('slide', 2.0), ('bench', 1.0), ('bench', 1.0), ('swing', 2.2)):
                x0, z0, x1, z1 = area.bounds
                for _ in range(60):
                    x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
                    if area.buffer(-1.5).contains(Point(x, z)) and self.clear(x, z, gap):
                        self.put(asset, x, z, math.atan2(c.x - x, c.y - z))
                        self.blocked = self.blocked.union(Point(x, z).buffer(gap))
                        break
        for area in self.areas(data, 'pitch'):
            if area.area < 300:
                continue
            f = list(area.minimum_rotated_rectangle.exterior.coords)
            if math.dist(f[0], f[1]) < math.dist(f[1], f[2]):
                f = f[1:4] + f[1:2]
            a, b, c, d = f[:4]
            mid = lambda p, q, t=0.5: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            ends = mid(a, d), mid(b, c)
            size = min(1.0, math.dist(a, d) / 45)
            for here, there in (ends, ends[::-1]):
                x, z = mid(here, there, 0.02)
                if size > 0.4:
                    self.put('goal', x, z, math.atan2(there[0] - here[0], there[1] - here[1]), scale=max(0.62, size))
            field = Polygon([a, b, c, d]).buffer(-1.2, join_style='mitre')
            half = LineString([mid(a, b), mid(d, c)])
            centre = Point(mid(*ends))
            marks = [field.exterior, half.intersection(field)]
            if area.area > 2000:
                marks.append(centre.buffer(9.15).exterior)
                for here, there in (ends, ends[::-1]):
                    n = math.dist(here, there)
                    along = LineString([mid(here, there, 1.2 / n), mid(here, there, 17.7 / n)])
                    marks.append(along.buffer(20, cap_style='flat').exterior.intersection(field.buffer(0.05)))
            self.lines.append((unary_union(marks).buffer(0.06, cap_style='flat').difference(self.paved), 'e6e8e2'))

    def corn(self, data):
        """Rows of maize on the field side of Gajowa, as on the pictures of the street."""
        lane = unary_union([l for w, l, *_ in self.streets.pieces if w['name'] == 'Gajowa'])
        rng = random.Random(69)
        for field in self.areas(data, 'farmland'):
            if field.distance(Point(-1000, -440)) > 40:
                continue
            strip = field.buffer(4).intersection(lane.buffer(31)).difference(unary_union([lane.buffer(5.2), self.blocked]))
            for part in shapely.get_parts(strip):
                if part.area < 60:
                    continue
                near = lane.interpolate(lane.project(part.centroid))
                q = lane.interpolate(lane.project(part.centroid) + 1)
                yaw = math.atan2(-(q.y - near.y), q.x - near.x)
                ux, uz = math.cos(yaw), -math.sin(yaw)
                inner = part.buffer(-0.7)
                shapely.prepare(inner)
                for i in range(-70, 71):
                    for j in range(-30, 31):
                        x, z = part.centroid.x + ux * i * 2.6 + -uz * j * 1.52, part.centroid.y + uz * i * 2.6 + ux * j * 1.52
                        if shapely.contains_xy(inner, x, z):
                            self.put('corn', x, z, yaw + (math.pi if rng.random() < 0.5 else 0), scale=round(rng.uniform(0.92, 1.1), 2),
                                     tint=rng.choice(['ffffff', 'f2efd8', 'e8f0d0', 'fbeecb']))

    def gardens(self, buildings):
        roads = shapely.STRtree([l for w, l, *_ in self.streets.pieces if w['cls'] in DRIVABLE])
        for b in buildings:
            r = random.Random('garden' + b.id)
            if b.landmark or not 60 < b.poly.area < 260 or r.random() > 0.42:
                continue
            c = b.poly.centroid
            line = roads.geometries[roads.nearest(c)]
            front = line.interpolate(line.project(c))
            away = math.atan2(c.y - front.y, c.x - front.x)
            asset, gap = r.choice([('trampoline', 1.8), ('garden_set', 1.7), ('garden_set', 1.7), ('woodpile', 1.5), ('swing', 1.9)])
            for _ in range(12):
                a, d = away + r.uniform(-0.9, 0.9), r.uniform(8, 14)
                x, z = c.x + math.cos(a) * d, c.y + math.sin(a) * d
                if self.clear(x, z, gap) and not shapely.contains_xy(self.plots.corridor, x, z):
                    self.put(asset, x, z, r.uniform(0, 6.28))
                    break

    # -- growth --------------------------------------------------------------------------------------

    def verges(self):
        """Tufts along the edges of streets, where they are open to grass, and at the foot of fences."""
        rng = random.Random(12)
        spots, last = [], {}

        def tuft(x, z, scale):
            key = (round(x / 0.8), round(z / 0.8))
            if key in last or not self.clear(x, z) or not (X0 + 20 < x < X1 - 20 and Z0 + 20 < z < Z1 - 20):
                return
            last[key] = True
            spots.append((x, z, scale))

        for w, line, *_ in self.streets.pieces:
            size = spec(w)
            if w['cls'] not in DRIVABLE and w['cls'] not in ('service', 'track'):
                continue
            step = 1.5 if w['name'] in MAIN_ROAD else 2.4 if w['cls'] in DRIVABLE else 3.2
            for side in (-1, 1):
                for s in np.arange(1, line.length, step):
                    p, q = line.interpolate(s), line.interpolate(min(line.length, s + 0.3))
                    n = math.hypot(q.x - p.x, q.y - p.y)
                    if n < 0.05 or rng.random() < 0.22:
                        continue
                    off = size[0] / 2 + rng.choice([rng.uniform(0.45, 0.8), rng.uniform(0.5, 1.9)])
                    tuft(p.x - (q.y - p.y) / n * side * off, p.y + (q.x - p.x) / n * side * off, rng.uniform(0.55, 1.0))
        for style, _, pts, _ in self.plots.fences:
            if style in ('security', 'stone_wall'):
                continue
            line = LineString(pts)
            for s in np.arange(rng.uniform(0, 3), line.length, 3.4):
                p = line.interpolate(s)
                a = rng.uniform(0, 6.28)
                tuft(p.x + math.cos(a) * 0.35, p.y + math.sin(a) * 0.35, rng.uniform(0.6, 1.15))
        for x, z, scale in spots:
            self.put('tuft', x, z, rng.uniform(0, 3.1), scale=round(scale, 2), lift=-0.02,
                     tint=rng.choice(['ffffff', 'e6efc8', 'f6ecc2', 'fff3cf', 'd6e4b4']))

    def fallen_leaves(self, greenery):
        """It is early October in most of the street pictures: maples have begun to drop leaves."""
        rng = random.Random(31)
        by_walls = self.streets.built.buffer(1.8)
        shapely.prepare(by_walls)
        for kind, x, z, scale, _ in greenery.trees:
            if kind not in ('maple', 'oak') or self.streets.driven.distance(Point(x, z)) > 7 or rng.random() < 0.35:
                continue
            for _ in range(3):
                a, d = rng.uniform(0, 6.28), rng.uniform(0.5, 4.2) * scale
                px, pz = x + math.cos(a) * d, z + math.sin(a) * d
                if self.ground.cut.distance(Point(px, pz)) > 3 and not shapely.contains_xy(by_walls, px, pz):
                    self.put('litter', px, pz, rng.uniform(0, 6.28), scale=round(rng.uniform(0.8, 1.3), 2), lift=0.02,
                             tint=rng.choice(['ffffff', 'ffe9b8', 'e9c9a0']))
