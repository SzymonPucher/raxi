"""What the residential streets have in common: which houses belong to a street, its verges and kerbs, poles and wires."""
import math
import random

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring, unary_union

import plots as gardens
from fences import bar, pieces
from houses import look

GROVES = ['8cc070', '7fb468', '9ac878', 'a2c26e', '86b86a', 'c2cc74', 'e6d27a', 'f0c468', 'd8a45c']
WALLS = ['e6dfcb', 'dcd6c8', 'e9e6de', 'd8cdb4', 'cfc8b8', 'e3d3b0', 'Pebble:a89c88', 'Pebble:9d968a', 'Pebble:b7ab95', 'Brick:94563f', 'Brick:8a4f3d']


def typical(source, poly, rng):
    """A plausible look for a house that could not be seen from the street."""
    area = poly.area
    kind = source.get('cls') or ''
    floors = source.get('floors')
    if kind == 'garage' or area < 46 and (floors or 1) < 2 or kind in ('service', 'shed') and area < 90:
        wall = rng.choice(['d8d2c2', 'c9c4b6', 'b8b2a6', 'Brick:9a5f48', 'cbbf9f', 'Pebble:a59c8c'])
        return dict(floors=1, storey=2.45, wall=wall, plinth=0.05, garage=rng.choice(['6a4a36', '7d8082', '55504c', '8a5a3c', '5f6b62']), chimneys=0,
                    roof='mono' if rng.random() < 0.3 else 'flat', pitch=6, over=0.2, edge=rng.choice(['4d4641', '5c4636', '6a6d6e']), hatch=False,
                    roof_look='Felt:63615f', front='g' if area < 34 else 'gg' if area < 95 else 'g.g.g', left='', right='', back='', canopy=None, plot=False)
    if kind in ('manufacture', 'industrial', 'warehouse', 'commercial', 'office', 'retail') or area > 400:
        return dict(floors=1, storey=4.5, wall=rng.choice(['Corrugated:b9bdbd', 'c9c7be', 'b9b4a6']), plinth=0.2, front='G.S.S', side='S.S', back='S.S', roof='flat', over=0.1,
                    edge='6d7375', chimneys=0, plot=False)
    if kind == 'service' or kind == '' and area < 60:
        return dict(floors=1, storey=2.6, wall=rng.choice(['c9c2b2', 'Brick:96604a', 'b5aea0', 'Boards:7d6248']), plinth=0.1, roof=rng.choice(['mono', 'gable']), pitch=14,
                    over=0.25, front='dn' if area < 60 else 'dgw', side='', back='n', chimneys=0, roof_look=rng.choice(['Felt:5f5d5a', 'RoofSheet:6d4a3c', 'RoofTile:7a4636']), plot=False)
    floors = min(3, floors or 2)
    spec = dict(floors=floors, wall=rng.choice(WALLS), win=rng.choice('WWWB'), plinth=rng.choice([0.5, 0.8, 1.0]))
    if rng.random() < 0.62:
        spec.update(roof='flat', over=rng.choice([0.15, 0.3, 0.4]), edge=rng.choice(['4b3a30', '2f2d2b', '6a6e70', '5c4636']))
    elif rng.random() < 0.7:
        spec.update(roof='gable', floors=max(1.5, floors - 0.5), pitch=rng.choice([32, 38, 42]), roof_look=rng.choice(['RoofTile:7a4234', 'RoofTile:5a4036', 'RoofTile:4a4b4e', 'RoofSheet:6a3a30']))
    else:
        spec.update(roof='hip', pitch=rng.choice([22, 28]), roof_look=rng.choice(['RoofTile:7a4234', 'RoofTile:5a4036']))
    return spec


class Quarter:
    """A residential street (or several that belong together) with everything within `reach` metres of it."""

    paving = 0.05          # how high drives and car parks lie above the terrain

    def __init__(self, scene, name, streets, looks, reach=60, verge=1.7, without=(), area=None, lanes=(), forecourts=(), extra=()):
        """`verge` is the width of the grass beside roads without a sidewalk, or a function of road and line. `forecourts` are
        areas that no garden may take: (outline, look), None standing for grass. `lanes` are paths of (points, width, look). `extra` are houses
        that the map does not show."""
        self.scene, self.land, self.name, self.streets, self.looks = scene, scene.land, name, streets, looks
        scene.street = name
        self.area = scene.claim(area or unary_union([s.line.buffer(reach) for s in streets]))
        self.forecourts = list(forecourts)
        near = self.area.buffer(80)
        self.roads = [(r, line) for r, line in self.land.roads if line.intersects(near)]
        self.asphalt = unary_union([line.buffer(r['width'] / 2, quad_segs=5) for r, line in self.roads])
        strips = []
        for r, line in self.roads:
            wide = verge if callable(verge) is False else verge(r, line)
            strips.append(line.buffer(r['width'] / 2 + max(r['left'], r['right'], 0) + (0.35 if max(r['left'], r['right']) > 0.8 else wide), quad_segs=5))
        self.lanes = [(LineString(points), width, text) for points, width, text in lanes]
        for line, width, _ in self.lanes:
            strips.append(line.buffer(width / 2 + 0.3, cap_style='flat', join_style='mitre'))
        self.corridor = unary_union(strips + [shape for shape, _ in self.forecourts])
        self.without = set(without)
        self.sources = {}
        for b in [*self.land.osm['buildings'], *extra]:
            poly = Polygon(b['poly']).buffer(0)
            if poly.area < 7 or b['id'] in self.without or b['id'] in scene.houses:
                continue
            if not self.area.contains(poly.centroid):
                if poly.intersects(self.area):          # the edge of a house that another street brings, or the game itself
                    scene.walls.add(poly)
                continue
            if poly.intersection(self.land.landmarks).area > 0.3 * poly.area:
                continue
            self.sources[b['id']] = (b, poly)
        self._keep_off_the_road()

    def _keep_off_the_road(self):
        """The game's streets are a little wider than the real ones; pushes houses back that would stand on them. A look with `push`
        moves its house that many metres further, for the sake of the garden in front of it."""
        room = self.land.street_area.buffer(0.45)
        shapely.prepare(room)
        for key, (b, poly) in list(self.sources.items()):
            push = self.looks.get(key, {}).get('push')
            if not room.intersects(poly) and not push:
                continue
            x, z = poly.centroid.x, poly.centroid.y
            _, _, away = self.land.nearest_road(x, z)
            if push:
                poly = shapely.affinity.translate(poly, away[0] * push, away[1] * push)
            def pushed(steps):
                for step in steps:          # quarters of a metre
                    moved = shapely.affinity.translate(poly, away[0] * step * 0.25, away[1] * step * 0.25)
                    if not room.intersects(moved):
                        return moved
            moved = pushed(range(0, 13))
            if moved is None:          # too far; cut off what stands on the road, unless little would be left
                moved = max(shapely.get_parts(poly.difference(room)), key=lambda g: g.area, default=None)
                if moved is None or moved.area < 0.6 * poly.area:
                    moved = pushed(range(13, 18)) if poly.area > 60 else None
                if moved is None:
                    del self.sources[key]
                    continue
            self.sources[key] = ({**b, 'poly': [list(p) for p in moved.exterior.coords[:-1]]}, moved)

    def raise_houses(self, default=typical):
        """Plans every house of the quarter. Houses without a description get a plausible one."""
        self.houses = []
        for key, (source, poly) in self.sources.items():
            rng = random.Random('look' + key)
            spec = dict(default(source, poly, rng))
            if key in self.looks:
                own = self.looks[key]
                spec = {**({} if own.get('fresh', True) else spec), **{k: v for k, v in own.items() if k != 'fresh'}}
                spec.setdefault('floors', source.get('floors') or 2)
            c = poly.centroid
            street = min(self.streets, key=lambda s: s.line.distance(c))
            d = None
            if street.line.distance(c) < 45 and 'face' not in spec:
                q = street.line.interpolate(street.line.project(c))
                n = math.dist((q.x, q.y), (c.x, c.y))
                d = ((q.x - c.x) / n, (q.y - c.y) / n)
            h = self.scene.house(source, spec, d)
            h.source = source
            self.houses.append(h)
        return self.houses

    def lay_out(self, defaults=None, side_styles=gardens.SIDES, reach=22):
        """Gardens with fences, drives and plants, and grass on whatever is left."""
        scene = self.scene
        paved = self.land.street_area.buffer(-0.3)
        for line, width, text in self.lanes:
            m = scene.model(f'{self.name} lane', 'ground')
            shape = line.buffer(width / 2, cap_style='flat', join_style='mitre').difference(paved)
            scene.pave(m, shape, text, 0.04)
            scene.taken.add(shape)
            paved = paved.union(shape)
        self.plots = gardens.divide(scene, self.houses, self.area.difference(self.land.landmarks), self.corridor, reach)
        for plot in self.plots:
            gardens.access(scene, plot, self.streets)
        gardens.furnish(scene, self.plots, self.corridor, side_styles, defaults)
        rest = self.area.difference(unary_union([self.corridor.intersection(self.area), *(p.shape for p in self.plots), *(h.poly for h in self.houses), self.land.landmarks]))
        self.rest = rest
        self.cover()
        scene.replaced.append(unary_union([self.area, *(h.poly.buffer(2.5) for h in self.houses)]))

    def cover(self):
        """Grass wherever nothing else lies."""
        m = self.scene.model(f'{self.name} grass', 'ground')
        for part in shapely.get_parts(self.rest):
            if part.area > 0.5:
                self.scene.pave(m, part, 'Grass:ffffff', 0.025, self.land.turf)

    def edge_strips(self, m, side_looks):
        """Fills the space between road and fences: verges and sidewalks. `side_looks` are (area, look) in order."""
        left = self.corridor.intersection(self.area).difference(self.land.street_area.buffer(-0.12))
        if self.lanes:
            left = left.difference(unary_union([line.buffer(w / 2, cap_style='flat', join_style='mitre') for line, w, _ in self.lanes]))
        drives = [p.drive for p in self.plots if p.drive is not None] + [p.path for p in self.plots if p.path is not None]
        if drives:
            left = left.difference(unary_union(drives))
        houses = unary_union([h.poly for h in self.houses])
        left = left.difference(houses)
        # A paved forecourt without a fence reaches up to the street.
        open_yards = [(line.buffer(2.5, cap_style='flat'), p.house.spec['yard']) for p in self.plots if p.house.spec.get('yard') and p.house.spec.get('fence', 'none') == 'none' for line in p.fronts]
        for shape, text in [*self.forecourts, *open_yards, *side_looks]:
            part = left.intersection(shape)
            if text:
                self.scene.pave(m, part, text, 0.035)
            else:
                self.scene.pave(m, part, 'Grass:ffffff', 0.025, self.land.turf)
            left = left.difference(shape)
        self.scene.pave(m, left, 'Grass:ffffff', 0.025, self.land.turf)

    def kerbs(self, colour='b3b0a8', high=0.09, area=None):
        """Low kerbs along the carriageway, where the game does not draw them itself."""
        scene = self.scene
        m = scene.model(f'{self.name} kerbs', 'ground', 'near')
        bare = unary_union([line.buffer(r['width'] / 2, quad_segs=5) for r, line in self.roads if max(r['left'], r['right']) < 0.5])
        paved = unary_union([line.buffer(r['width'] / 2 + 0.3, quad_segs=5) for r, line in self.roads if max(r['left'], r['right']) >= 0.5] or [Polygon()])
        edge = bare.boundary.intersection(area or self.area).difference(paved)
        lanes = [line.buffer(w / 2 + 0.2, cap_style='square') for line, w, _ in self.lanes] + [p.drive.buffer(0.1) for p in self.plots if p.drive is not None]
        if lanes:
            edge = edge.difference(unary_union(lanes))
        for line in gardens.lines_in(edge):          # the road lies on the left of its outline
            self.kerb(m, line, colour, high)

    def kerb(self, m, line, colour='b3b0a8', high=0.09):
        """A kerb along a line that has the road on its left."""
        for piece in pieces(self.land, line.simplify(0.05)):
            m.paint('Concrete', colour)
            bar(m, piece, -0.05, high, 0.15, shades=[0.75, 0.75, 1, 1])

    def loose_bins(self, *places):
        """Wheeled bins put out on the sidewalk, their fronts to the road: (x, z, colour). The taxi can knock them over."""
        for x, z, tint in places:
            *_, (ox, oz) = self.land.nearest_road(x, z)
            self.scene.put('loose_bin', x, z, math.atan2(-ox, -oz), 1.0, tint)
            self.scene.taken.add(Point(x, z).buffer(0.4))

    def fence(self, m, line, style, gap=0.1):
        """A fence on ground that belongs to no house, left open where a drive, a wall or a parked car is already."""
        gone = [t for t in self.scene.taken.near(line, gap) if t.area > 0.4]
        if gone:
            line = line.difference(unary_union([t.buffer(gap) for t in gone]))
        for part in gardens.lines_in(line):
            if part.length > 0.8:
                self.scene.fence(m, part, style)

    def grass_verge(self, street, s0, s1, near, far):
        """Grass instead of the sidewalk that the game draws, left open where drives, paths and lanes cross it."""
        shape = street.strip(s0, s1, near, far)
        gaps = [g for p in self.plots for g in (p.drive, p.path) if g is not None and g.intersects(shape)]
        gaps += [line.buffer(w / 2, cap_style='square') for line, w, _ in self.lanes] + [p.buffer(1.6) for p in self.land.spots if p.distance(shape) < 1]
        m = self.scene.model(f'{self.name} grass verge', 'paint')
        for p in self.plots:          # drives and paths go on across it
            for g, look_text in ((p.drive, p.house.spec.get('drive', 'Pavers:9c978e')), (p.path, p.house.spec.get('path', 'Pavers:a8a297'))):
                if g is not None and g.intersects(shape) and look_text not in ('none', ''):
                    self.scene.pave(m, shape.intersection(g), look_text, 0.075)
        shape = shape.difference(unary_union(gaps)) if gaps else shape
        self.scene.pave(m, shape, 'Grass:ffffff', 0.075, self.land.turf)

    def bays(self, street, s0, s1, near, far, wide=2.5, line='8f4a3e', fill=0.5, blue=(), seed=''):
        """Parking bays across a street: the lines between them and some cars. The paving under them is a forecourt."""
        scene, rng = self.scene, random.Random(f'bays{self.name}{s0}{near}{seed}')
        m = scene.model(f'{self.name} bay lines', 'ground')
        count = max(1, round((s1 - s0) / wide))
        step = (s1 - s0) / count
        for k in range(count + 1):
            a, b = street.at(s0 + k * step, near), street.at(s0 + k * step, far)
            scene.pave(m, LineString([a[:2], b[:2]]).buffer(0.06, cap_style='flat'), 'Plain:' + line, 0.05)
        for k in range(count):
            s = s0 + (k + 0.5) * step
            if k in blue:
                scene.pave(m, street.strip(s - step / 2 + 0.1, s + step / 2 - 0.1, near, far), 'Pavers:3f6f9e', 0.045)
            elif rng.random() < fill:
                x, z, ux, uz = street.at(s, (near + far) / 2 + rng.uniform(-0.25, 0.25))
                self.stand(x, z, -uz, ux, rng)

    def crossing(self, street, s, half, ground='b04a40', wide=4.0):
        """A zebra crossing of a road that is `half` metres wide on either side of its axis, on a red ground if wanted."""
        m = self.scene.model(f'{self.name} crossing', 'paint')
        if ground:
            self.scene.pave(m, street.strip(s - wide / 2 - 0.3, s + wide / 2 + 0.3, 0.1 - half, half - 0.1), 'Plain:' + ground, 0.07)
        count = round(half * 2) - 1
        for k in range(count):
            off = (k - (count - 1) / 2) * (2 * half / (count + 0.4))
            self.scene.pave(m, street.strip(s - wide / 2, s + wide / 2, off - 0.26, off + 0.26), 'Plain:e6e6e2', 0.08)

    def hump(self, street, s, half, long=6.4):
        """A raised crossing: a red table across the road with white teeth at both ends."""
        m = self.scene.model(f'{self.name} raised crossing', 'paint')
        self.scene.pave(m, street.strip(s - long / 2, s + long / 2, 0.1 - half, half - 0.1), 'Plain:b5483f', 0.07)
        count = round(half * 2 / 0.95)
        for end in (-1, 1):
            for k in range(count):
                off = (k - (count - 1) / 2) * 0.95
                a, b = s + end * long / 2, s + end * (long / 2 - (1.15 if k % 2 else 0.75))
                self.scene.pave(m, street.strip(min(a, b), max(a, b), off - 0.21, off + 0.21), 'Plain:e6e6e2', 0.08)

    def lamps(self, name, street, stations, off):
        """Street lamps whose arms, if they have any, reach over the road."""
        for s in stations:
            x, z, ux, uz = street.at(s, off)
            if not self.land.on_road.contains(Point(x, z)) and self.scene.taken.free(Point(x, z), 0.1):
                side = 1 if off > 0 else -1
                self.scene.put(name, x, z, math.atan2(uz * side, -ux * side))
                self.scene.taken.add(Point(x, z).buffer(0.3))

    def trees(self, *wanted):
        """Single trees at fixed places: 'birch@1.1' followed by x and z."""
        for kind, x, z in wanted:
            kind, _, size = kind.partition('@')
            self.scene.plant(kind, x, z, float(size or 1), 0.4, spacing=0.3)

    def wood(self, shape, kinds, gap=6.6, deep=30, brush=0.6, near=2.6, seed=''):
        """Fills a ground with trees: single ones along the road and at its edge, crowns grown together behind them, and brushwood.

        `kinds` is a line of words such as 'maple*3 oak*2 gold', where the number says how often a tree comes up."""
        rng = random.Random(f'wood{self.name}{seed}')
        names = [w.split('*')[0] for w in kinds.split() for _ in range(int(w.split('*')[1]) if '*' in w else 1)]
        shape = shape.intersection(self.area).buffer(0)
        if shape.is_empty:
            return
        x0, z0, x1, z1 = shape.bounds
        edge = shape.boundary
        for step in (gap, 9.5):
            grid = np.array([(x0 + (i + 0.5 * (j % 2) + rng.uniform(-0.2, 0.2)) * step, z0 + (j * 0.866 + rng.uniform(-0.2, 0.2)) * step)
                             for j in range(int((z1 - z0) / step / 0.866) + 2) for i in range(int((x1 - x0) / step) + 2)])
            grid = grid[shapely.contains_xy(shape, grid[:, 0], grid[:, 1])]
            if not len(grid):
                continue
            points = shapely.points(grid)
            for (x, z), away, inside in zip(grid.tolist(), shapely.distance(self.asphalt, points), shapely.distance(edge, points)):
                if not near <= away < deep or (step == gap) != (away < 12 or inside < 5.5):
                    continue
                if step == gap:
                    kind, _, size = rng.choice(names).partition('@')
                    self.scene.plant(kind, x, z, float(size or 1) * rng.uniform(0.8, 1.15), 0.7, spacing=0.42)
                else:
                    self.scene.plant('grove', x, z, rng.uniform(0.85, 1.15), 1.5, rng.choice(GROVES), spacing=0.1)
        if brush:
            for line in gardens.lines_in(self.asphalt.buffer(near + 0.6, quad_segs=3).boundary.intersection(shape)):
                s = rng.uniform(0, 4)
                while s < line.length:
                    p = line.interpolate(s)
                    if rng.random() < brush:
                        self.scene.plant(rng.choice(('thicket', 'thicket', 'bush')), p.x + rng.uniform(-0.6, 0.6), p.y + rng.uniform(-0.6, 0.6), rng.uniform(0.7, 1.3), 0.5, spacing=0.3)
                    s += rng.uniform(2.6, 5.5)

    def poles(self, kind, street, stations, off, lamps=(), wires=4, sag=0.5):
        """Power poles beside a street with wires hanging between them."""
        scene, tops = self.scene, []
        for k, s in enumerate(stations):
            x, z, ux, uz = street.at(s, off)
            # The arm carries the wires across; a lamp on it reaches over the road.
            yaw = math.atan2(-uz * -(1 if off > 0 else -1), ux * -(1 if off > 0 else -1))
            name = kind if isinstance(kind, str) else kind[k % len(kind)]
            if self.land.on_road.contains(Point(x, z)):
                continue
            scene.put(name, x, z, yaw)
            scene.taken.add(Point(x, z).buffer(0.3))
            y = scene.land.height(x, z) + (8.7 if name == 'pole_concrete' else 8.5)
            tops.append((x, y, z, -uz, ux))
        for (ax, ay, az, anx, anz), (bx, by, bz, bnx, bnz) in zip(tops, tops[1:]):
            length = math.dist((ax, az), (bx, bz))
            for w in range(wires):
                k = (w - (wires - 1) / 2) * 0.38
                points = []
                for i in range(7):
                    t = i / 6
                    points.append((ax + anx * k + (bx + bnx * k - ax - anx * k) * t, ay + (by - ay) * t - 4 * t * (1 - t) * sag * length / 35,
                                   az + anz * k + (bz + bnz * k - az - anz * k) * t))
                scene.wires.append((self.name, points))
        self.pole_tops = tops
        return tops

    def drop(self, house_id, pole):
        """A service wire from the pole to a house."""
        if house_id not in self.scene.houses:         # a street built on its own lacks its neighbours
            return
        h, (x, y, z, *_) = self.scene.houses[house_id], self.pole_tops[pole]
        q = min(((x0, z0) for x0, z0 in h.poly.exterior.coords), key=lambda p: math.dist(p, (x, z)))
        top = h.roof.eaves - 0.3
        self.scene.wires.append((self.name, [(x + (q[0] - x) * t, y + (top - y) * t - 1.6 * t * (1 - t), z + (q[1] - z) * t) for t in (0, 0.25, 0.5, 0.75, 1)]))

    def stand(self, x, z, ux, uz, rng, kind=None, tint=None):
        """A car parked along the street, unless something else needs the place."""
        shape = LineString([(x - ux * 2.4, z - uz * 2.4), (x + ux * 2.4, z + uz * 2.4)]).buffer(0.9, cap_style='flat')
        if self.land.keep_clear.intersects(shape) or self.scene.taken.near(shape, 0.0) and any(t.intersection(shape).area > 0.5 for t in self.scene.taken.near(shape)):
            return False
        self.park(x, z, math.atan2(ux, uz) + (math.pi if rng.random() < 0.3 else 0), rng, kind, tint)
        return True

    def on_drive(self, house, rng, kind=None, tint=None, share=0.55):
        """A car in front of a garage."""
        lane = next((p.lane for p in self.plots if p.house.id.startswith(house)), None)
        if lane is not None:
            (ax, az), (bx, bz) = lane.coords[0], lane.coords[-1]
            self.park(ax + (bx - ax) * share, az + (bz - az) * share, math.atan2(bx - ax, bz - az), rng, kind, tint)

    def kerbside(self, street, stations, off, rng):
        """Cars parked beside the carriageway. Each moves along the street until it blocks no drive."""
        for s in stations:
            for shift in (0, 1.5, -1.5, 3, -3, 4.5, -4.5, 6, -6, 8, -8):
                x, z, ux, uz = street.at(s + shift, off)
                if self.stand(x, z, ux, uz, rng):
                    break

    def park(self, x, z, yaw, rng, kind=None, tint=None):
        """A parked car, which also stops the taxi."""
        kind = kind or rng.choice(['car_hatch', 'car_hatch', 'car_saloon', 'car_estate', 'car_suv', 'car_suv', 'car_van'])
        tint = tint or rng.choice(CARS)
        self.scene.put(kind, x, z, yaw, 1.0, tint, lift=self.paving)
        length = {'car_hatch': 3.95, 'car_saloon': 4.55, 'car_estate': 4.6, 'car_suv': 4.4, 'car_van': 5.1}[kind]
        dx, dz = math.sin(yaw) * length / 2, math.cos(yaw) * length / 2
        for off in (-0.75, 0.75):
            ox, oz = math.cos(yaw) * off, -math.sin(yaw) * off
            self.scene.fences.boxes.append((x - dx + ox, z - dz + oz, x + dx + ox, z + dz + oz, 1.2))
        self.scene.taken.add(LineString([(x - dx, z - dz), (x + dx, z + dz)]).buffer(1.0))


CARS = ['d9dbdc', 'eceeee', '9ea3a6', '6d7377', '2a2d30', '1f2224', '7a1f22', '27406a', '3a5a86', 'b9bcbc', '8c1c20', '4c5a4a', 'c9c0a8', '5c4a3c', 'a8adb0', '24303c']
