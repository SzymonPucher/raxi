"""A main road with two carriageways: verges, guard rails, the median with its lamps, noise barriers, gantries and woods.

Everything is placed by carriageway and distance: `out` and `back` are the two carriageways, each a Street in its own
direction of travel, so the open side of the road is always on their right.
"""
import math
import random

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from land import SUNLIT
from mesh import linear
from plots import lines_in
from quarter import Quarter, typical

W_BEAM = 'panel=Guardrail:bcc1c4 foot=0.46 high=0.78 post=Plain:8d9396 step=4 wide=0.08 tall=0.72'
FAST = ('avenue', 'highway')          # the kinds of road that have rails and gravel instead of kerbs
SHOULDER = 'Gravel:b5a88e'
ROAD = 'Asphalt:6c7278'
HALL = dict(floors=1, storey=6.0, wall='Corrugated:b9bdbd', plinth=0.3, front='G.S.S', side='S..S', back='S..S', roof='flat', over=0.1, edge='6d7375', chimneys=0, plot=False)


def plain(source, poly, rng):
    """What can be seen of a building behind the trees of the main road: a hall, a garage or a house without a fence."""
    if poly.area > 330 and source.get('cls') not in ('residential', 'house'):
        return {**HALL, 'wall': rng.choice(['Corrugated:b9bdbd', 'Corrugated:a9b0b3', 'c9c7be', 'b9b4a6'])}
    return {'fence': 'none', 'sides': 'none', 'drive': 'none', 'path': 'none', **typical(source, poly, rng)}


class Roadside(Quarter):
    def __init__(self, scene, name, out, back, looks, reach=62, more=(), less=(), **options):
        """`more` are grounds that belong to the road as well, such as the yard of a hall; `less` are left alone."""
        area = unary_union([*(s.line.buffer(reach) for s in (out, back)), *more]).difference(unary_union(list(less)))

        def verge(road, _):
            return 7.0 if road['type'] in FAST and not max(road['left'], road['right']) else 1.6
        super().__init__(scene, name, [out, back], looks, verge=verge, area=area, **options)
        self.out, self.back = out, back
        self.main = unary_union([s.line.buffer(5.3, quad_segs=5) for s in (out, back)])
        self.asphalt = unary_union([line.buffer(r['width'] / 2, quad_segs=5) for r, line in self.roads])
        fast = [line.buffer(r['width'] / 2 + 0.85, quad_segs=5) for r, line in self.roads if r['type'] in FAST and not max(r['left'], r['right'])]
        self.shoulder = unary_union(fast).difference(self.asphalt)
        near = self.area.buffer(20)
        # Between the carriageways the game leaves out the sidewalks that the map data asks for.
        self.median = Polygon([*out.line.coords, *back.line.coords]).buffer(0)
        self.walks = self.land.street_area.intersection(near).difference(self.asphalt).difference(self.median)
        spots = [p.buffer(9) for p in self.land.spots if near.contains(p)]          # somebody waits here: no rail in the way
        self.open = unary_union([self.walks.buffer(0.3), self.land.keep_clear.intersection(near), *spots, *(line.buffer(width / 2 + 0.6) for line, width, _ in self.lanes)])
        self.lanes_area = unary_union([line.buffer(width / 2) for line, width, _ in self.lanes])
        self.edges = {}
        self.rng = random.Random('roadside' + name)

    def model(self, name, tier='solid'):
        return self.scene.model(f'{self.name} {name}', tier)

    def cover(self):
        """The ground follows later (`ground`), because it depends on what stands beside the road."""

    # -- along the road -----------------------------------------------------------------------------

    def beside(self, street, s0, s1, gap):
        """The lines `gap` metres from the asphalt on the outer side of a carriageway; they follow the mouths of side roads."""
        if gap not in self.edges:
            self.edges[gap] = self.asphalt.buffer(gap, quad_segs=4).boundary
        return [g.simplify(0.12) for g in lines_in(self.edges[gap].intersection(street.strip(s0, s1, 2.5, 11.5 + gap))) if g.length > 3]

    def rails(self, street, *ranges, gap=0.95, style=W_BEAM):
        """Guard rails on the outer side, open where somebody has to get through."""
        m = self.model('rails')
        for s0, s1 in ranges:
            for line in self.beside(street, s0, s1, gap):
                for part in lines_in(line.difference(self.open)):
                    if part.length > 9:
                        self.scene.fence(m, part, style)

    def screen(self, street, s0, s1, gap, style, creeper=(), share=0.5):
        """A noise barrier; two styles stand one above the other. `creeper` are the colours of the leaves that cover `share` of it."""
        m = self.model('barrier')
        for line in self.beside(street, s0, s1, gap):
            for part in lines_in(line.difference(self.open)):
                if part.length < 6:
                    continue
                for text in (style,) if isinstance(style, str) else style:
                    self.scene.fence(m, part, text)
                (ax, az), (bx, bz) = part.coords[0], part.coords[1]
                right = Point(ax - (bz - az), az + (bx - ax)).distance(self.asphalt) < Point(ax + (bz - az), az - (bx - ax)).distance(self.asphalt)
                at = self.rng.uniform(0, 6)
                while creeper and at < part.length - 3:
                    n = min(self.rng.uniform(3, 13), part.length - at)
                    self.scene.fences.climb(m, shapely.ops.substring(part, at, at + n), self.rng.choice(creeper), self.rng.uniform(2.2, 4.1), self.rng, (0.14 if right else -0.14,))
                    at += n * self.rng.uniform(0.8, 1.0) + self.rng.uniform(0, 14) * (1 - share) * 1.6

    def middle(self, gaps=(), every=36, single=1.55):
        """Rails and lamps between the carriageways. At `gaps` (metres along the outbound one) the median is paved and open."""
        rails, ground = self.model('median rails'), self.model('median openings', 'ground')
        between = self.median.difference(self.asphalt)
        for s in gaps:
            self.scene.pave(ground, self.out.strip(s - 7, s + 7, -14, 0).intersection(between.buffer(0.1)), ROAD, 0.045)
        runs = {'near': [], 'far': [], 'one': []}
        lines, since = [], every / 2
        self.lit = []          # where the lamps of the median light the road

        def end(*names):
            for name in names:
                if len(runs[name]) > 2:
                    lines.append(LineString(runs[name]))
                runs[name] = []
        for s in np.arange(1.0, self.out.line.length, 4.0):
            x, z, *_ = self.out.at(s)
            other = self.back.line.interpolate(self.back.line.project(Point(x, z)))
            cut = max(shapely.get_parts(LineString([(x, z), (other.x, other.y)]).intersection(between)), key=lambda g: g.length, default=None)
            wide = cut.length if cut is not None else 0
            since += 4
            if wide < 0.6:
                end('near', 'far', 'one')
                continue
            (ax, az), (bx, bz) = cut.coords[0], cut.coords[-1]
            dx, dz = (bx - ax) / wide, (bz - az) / wide
            mid = ((ax + bx) / 2, (az + bz) / 2)
            closed = not any(abs(s - g) < 9 for g in gaps) and not self.open.intersects(Point(mid))
            if closed and since >= every:
                self.scene.put('lamp_double', *mid, math.atan2(dx, dz))
                self.lit.append(s)
                since = 0
            if not closed:
                end('near', 'far', 'one')
            elif wide < single:
                end('near', 'far')
                runs['one'].append(mid)
            else:
                end('one')
                runs['near'].append((ax + dx * 0.5, az + dz * 0.5))
                runs['far'].append((bx - dx * 0.5, bz - dz * 0.5))
        end('near', 'far', 'one')
        for line in lines:
            self.scene.fence(rails, line.simplify(0.1), W_BEAM)
        self.scene.taken.add(between)

    def outer_lamps(self, street, *ranges, every=38, off=7.4, name='lamp_arm'):
        """Lamps beside a carriageway, where the median has no room for them."""
        for s0, s1 in ranges:
            for s in np.arange(s0 + every / 2, s1, every):
                x, z, ux, uz = street.at(s, off)
                if not self.land.on_road.contains(Point(x, z)) and not self.open.contains(Point(x, z)):
                    self.scene.put(name, x, z, math.atan2(uz, -ux), 1.0, tall=1.15)

    # -- ground and plants --------------------------------------------------------------------------

    def rough(self, limit):
        """Colours for uncut grass in autumn: straw beside the road, green again `limit` metres from its axis."""
        axis = unary_union([self.out.line, self.back.line])

        def colour(x, z):
            t = 0.52 + 0.5 * math.sin(x * 0.071 + z * 0.043) * math.cos(z * 0.059 - x * 0.027) + 0.2 * math.sin(x * 0.31 - z * 0.23)
            t = min(1.0, max(0.1, t)) * min(1.0, max(0.0, (limit - axis.distance(Point(x, z))) / 3.0))
            return tuple(a * (1 - t) + b / SUNLIT * t for a, b in zip(self.land.turf(x, z), linear('c0ab6c')))
        return colour

    def gaps(self):
        """Where roads meet or run side by side, the game cuts its road surfaces back a little too far. This is the ground to fill there."""
        arms = {}
        for r, line in self.roads:
            for node, way in ((r['from'], line), (r['to'], line.reverse())):
                arms.setdefault(node, []).append((r['width'] / 2, way))
        found = []
        for ends in arms.values():
            if len(ends) < 2 or not any(self.main.intersects(line) for _, line in ends):
                continue
            node, widest = Point(ends[0][1].coords[0]), max(half for half, _ in ends)
            found.append(node.buffer(widest * 1.6 + 4 if len(ends) > 2 else widest + 1.5, quad_segs=2).intersection(unary_union([line.buffer(half) for half, line in ends])))
            # Of two roads that part at a small angle, each only keeps its side of the line halfway between them.
            for half, line in ends:
                (ax, az), (bx, bz) = line.coords[0], line.coords[-1]
                ux, uz = (bx - ax) / line.length, (bz - az) / line.length
                for _, other in ends:
                    if other is line:
                        continue
                    vx, vz = ((other.coords[-1][i] - other.coords[0][i]) / other.length for i in (0, 1))
                    turn = math.atan2(ux * vz - uz * vx, ux * vx + uz * vz)
                    if 0.04 < abs(turn) < 1.15:
                        reach, off = min(line.length, half / math.tan(abs(turn) / 2)), math.copysign(half, turn)
                        found.append(Polygon([(ax, az), (ax - uz * off, az + ux * off), (ax + ux * reach - uz * off, az + uz * reach + ux * off)]))
        both = [s.line.buffer(5.4, quad_segs=3) for s in (self.out, self.back)]
        return unary_union([*found, both[0].intersection(both[1])]).intersection(self.asphalt).intersection(self.area)

    def ground(self, looks=(), wide=6.5, reach=30):
        """Paves everything within `reach` metres of the road: gravel shoulder, `looks` as (area, look), rough verge, grass.

        The look 'rough:20' is uncut grass that turns green 20 metres from the axis of the road."""
        taken = [self.asphalt.buffer(-0.12), self.walks.buffer(-0.12), self.land.landmarks, *(h.poly for h in self.houses), *(p.shape for p in self.plots)]
        taken += [line.buffer(w / 2, cap_style='flat', join_style='mitre') for line, w, _ in self.lanes]
        left = self.area.intersection(self.main.buffer(reach)).difference(unary_union(taken))
        m = self.model('verges', 'ground')
        self.scene.pave(m, self.gaps(), ROAD, 0.02)
        verge = (self.main.buffer(wide), f'rough:{wide + 5.3}')
        for shape, text in [*self.forecourts, (self.shoulder, SHOULDER), (self.median, SHOULDER), *looks, verge, (left, 'Grass:ffffff')]:
            part = left.intersection(shape)
            if text.startswith('rough'):
                self.scene.pave(m, part, 'DryGrass:ffffff', 0.03, self.rough(float(text.partition(':')[2])))
            else:
                self.scene.pave(m, part, text, 0.03, self.land.turf if text == 'Grass:ffffff' else None)
            left = left.difference(shape)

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
            for line in lines_in(self.asphalt.buffer(near + 0.6, quad_segs=3).boundary.intersection(shape)):
                s = rng.uniform(0, 4)
                while s < line.length:
                    p = line.interpolate(s)
                    if rng.random() < brush:
                        self.scene.plant(rng.choice(('thicket', 'thicket', 'bush')), p.x + rng.uniform(-0.6, 0.6), p.y + rng.uniform(-0.6, 0.6), rng.uniform(0.7, 1.3), 0.5, spacing=0.3)
                    s += rng.uniform(2.6, 5.5)

    def row(self, street, s0, s1, off, kinds, every, size=1.0, sway=0.5, tint=None, gap=0.6):
        """Trees in a row at a fixed distance from the axis of a carriageway."""
        names, s = kinds.split(), s0 + every / 2
        while s < s1:
            x, z, *_ = street.at(s + self.rng.uniform(-sway, sway), off + self.rng.uniform(-sway, sway) * 0.6)
            kind, _, own = self.rng.choice(names).partition('@')
            self.scene.plant(kind, x, z, size * float(own or 1) * self.rng.uniform(0.88, 1.12), gap, tint, spacing=0.3)
            s += every * self.rng.uniform(0.94, 1.06)

    def tufts(self, street, s0, s1, near=1.6, far=6.0, every=2.4, kinds=('grass',), tints=('cdb878', 'b9b068', '9aa85a', 'd8c48c')):
        """Uncut grass that stands up beside the road; only drawn close by."""
        s = s0
        while s < s1:
            x, z, *_ = street.at(s, 5.3 + self.rng.uniform(near, far))
            p = Point(x, z)
            if self.area.contains(p) and self.asphalt.distance(p) > near * 0.8 and not self.open.contains(p) and self.scene.taken.free(p, 0.3):
                self.scene.put(self.rng.choice(kinds), x, z, self.rng.uniform(0, 6.28), self.rng.uniform(0.7, 1.35), self.rng.choice(tints), self.rng.uniform(0.7, 1.2))
            s += every * self.rng.uniform(0.5, 1.5)

    # -- what stands beside or above the road ---------------------------------------------------------

    def signs(self, *wanted):
        """Signs and billboards that face the traffic: (kind, carriageway, metres along it, metres off its axis, turn in degrees)."""
        for kind, street, s, off, *turn in wanted:
            room = 3.0 if kind.startswith('billboard') else 0.7
            for shift in (0, -6, 6, -12, 12, -18, 18, -24, 24):          # another road may be in the way
                x, z, ux, uz = street.at(s + shift, off)
                if self.asphalt.distance(Point(x, z)) > room:
                    break
            self.scene.put(kind, x, z, math.atan2(-ux, -uz) + math.radians(turn[0] if turn else 0))
            self.scene.taken.add(Point(x, z).buffer(0.5))

    def gantry(self, street, s, boards, near=-5.9, far=6.9):
        """A steel gantry over one carriageway with boards: (picture, metres off the axis, width, height).

        Where the median has no room for a post, the gantry only stands on its outer one."""
        m = self.model('gantry')
        x, z, ux, uz = street.at(s)
        y = self.land.height(x, z)
        m.place(x, y, z, math.atan2(-ux, -uz))
        m.paint('Plain', 'a3a9ac')
        posts = [off for off in (near, far) if self.asphalt.distance(Point(street.at(s, off)[:2])) > 0.35]
        for off in posts:
            foot = self.land.height(*street.at(s, off)[:2]) - y
            m.box(off - 0.16, foot - 0.3, -0.16, off + 0.16, 7.5, 0.16)
        for height in (6.45, 7.45):
            for dz in (-0.35, 0.35):
                m.beam((near, height, dz), (far, height, dz), 0.1, 0.1)
        m.paint('Truss', 'b9bec0')
        for dz in (-0.35, 0.35):
            m.pane((near, 6.45, dz), (far, 6.45, dz), (far, 7.45, dz), (near, 7.45, dz), (far - near) / 1.6)
        for picture, off, wide, high in boards:
            m.paint(picture)
            y0 = 6.95 - high / 2
            m.pane((off - wide / 2, y0, 0.5), (off + wide / 2, y0, 0.5), (off + wide / 2, y0 + high, 0.5), (off - wide / 2, y0 + high, 0.5))
            m.paint('Plain', '868c8f')
            m.box(off - wide / 2, y0, 0.42, off + wide / 2, y0 + high, 0.49, 'f')
        for off in posts:
            px, pz, *_ = street.at(s, off)
            self.scene.fences.boxes.append((px - 0.2, pz, px + 0.2, pz, 7.0))


# Tints for the crowns of a wood, from green over olive to straw and rust.
GROVES = ['8cc070', '7fb468', '9ac878', 'a2c26e', '86b86a', 'c2cc74', 'e6d27a', 'f0c468', 'd8a45c']


def canopy(m, land, outline, high, fascia, stripe, pillars):
    """The roof over the pumps of a petrol station."""
    c = outline.centroid
    y = land.height(c.x, c.y) + high
    m.paint('Plain', fascia)
    m.sides(outline, y, y + 0.55)
    m.paint('Plain', stripe)
    m.sides(outline, y + 0.55, y + 0.85)
    m.paint('Felt', '7b7a77')
    m.flat(outline, y + 0.8)
    m.paint('Plain', 'e9ebea')
    m.flat(outline, y, up=False)
    for x, z in pillars:
        m.place(x, land.height(x, z), z)
        m.paint('Plain', 'd5d9da')
        m.box(-0.2, -0.3, -0.2, 0.2, high, 0.2)
        m.paint('Plain', stripe)
        m.box(-0.45, 0.0, 0.5, 0.45, 1.65, 1.1)
        m.box(-0.45, 0.0, -1.1, 0.45, 1.65, -0.5)
        m.place()


def stairs(scene, m, x, z, ux, uz, top, wide=2.6, rail='9fb0ba'):
    """A flight of stairs that begins at x, z at the height `top` and leads down to the ground in the direction ux, uz."""
    land, long = scene.land, 1.0
    for _ in range(4):
        foot = land.height(x + ux * long, z + uz * long)
        long = (top - foot) * 1.75
    count = max(3, round(long / 0.7))
    m.place(x, foot, z, math.atan2(ux, uz))          # +z leads down
    rise, half = top - foot, wide / 2
    for k in range(count):
        m.paint('Concrete', 'b5b3ac' if k % 2 else 'a9a7a0')
        m.box(-half, -0.5, long * k / count, half, rise * (1 - k / count), long * (k + 1) / count, 'db')
    m.paint('Railing', rail)
    for off in (-half, half):
        m.pane((off, rise + 0.05, 0), (off, 0.05, long), (off, 1.15, long), (off, rise + 1.15, 0), long / 1.2)
    m.place()
    for off in (-half, half):
        scene.fences.boxes.append((x - uz * off, z + ux * off, x - uz * off + ux * long, z + ux * off + uz * long, 3.0))
    ex, ez = x + ux * long * 0.8, z + uz * long * 0.8
    scene.fences.boxes.append((ex - uz * half, ez + ux * half, ex + uz * half, ez - ux * half, 2.0))
    scene.taken.add(LineString([(x, z), (x + ux * long, z + uz * long)]).buffer(half + 0.5))


def fits(scene, shape, gap=0.0):
    """Whether something may still be put on a piece of ground."""
    return scene.taken.free(shape, gap) and not scene.land.on_road.intersects(shape) and not scene.land.keep_clear.intersects(shape)
