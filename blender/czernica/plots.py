"""Plots, fences, gates, driveways, trees and street furniture for the Czernica map."""
import math
import random

import numpy as np
import shapely
from shapely.geometry import LineString, MultiLineString, MultiPoint, Point, Polygon, box
from shapely.ops import linemerge, substring, unary_union

from ground import SHORE, X0, X1, Z0, Z1, RoadFrame
from streets import DRIVABLE, MAIN_ROAD, VILLAGE, spec
from textures import STREET_NAMES

# Fence styles seen on each street in Street View, as (style, tint, weight).
DEFAULT_FENCES = [('picket_metal', '3a3d41', 5), ('mesh', '4f6b52', 4), ('picket_wood', '6d4a31', 3), ('hedge', '', 3),
                  ('concrete', 'b9b6ae', 2), ('slats', '3f4348', 2)]
NEW_FENCES = [('slats', '3f4348', 6), ('mesh', '55595c', 5), ('hedge', '', 4), ('picket_metal', '3a3d41', 3),
              ('gabion', 'a9a59c', 1), ('', '', 3)]
STREET_FENCES = {
    'Wrocławska': [('picket_wood', '5a3a28', 5), ('hedge', '', 5), ('picket_metal', '3a3d41', 4), ('mesh', '6d7470', 3),
                   ('concrete', 'bab7af', 2), ('picket_wood', '7d2f28', 2)],
    'Jana Kochanowskiego': [('picket_metal', '8a3226', 3), ('picket_wood', '4a372b', 4), ('mesh', '4f6b52', 3), ('hedge', '', 4)],
    'Odrzańska': [('picket_metal', '8b8f92', 4), ('mesh', '47684c', 5), ('hedge', '', 3), ('concrete', 'b9b6ae', 2)],
    'Morelowa': [('slab_wall', '8a8b89', 4), ('picket_wood', '5b4030', 4), ('slats', '3f4348', 4), ('hedge', '', 3)],
    'Wiśniowa': [('slats', '44484d', 5), ('concrete', 'cfccc3', 4), ('picket_metal', '5a3a2a', 3), ('hedge', '', 3)],
    'Gajowa': [('gabion', 'a9a59c', 4), ('hedge', '', 6), ('slats', '3f4348', 4), ('', '', 3)],
    'Poziomkowa': [('', '', 6), ('mesh', '55595c', 5), ('slats', '3f4348', 3)],
    'Mikołaja Reja': [('slats', 'e9e8e3', 4), ('mesh', '6d7470', 3), ('picket_metal', '3a3d41', 3), ('hedge', '', 2)],
    'Miła': [('picket_metal', '3a3d41', 4), ('hedge', '', 4), ('slats', '3f4348', 3)],
    'Wesoła': [('picket_metal', '6b4a36', 4), ('mesh', '4f6b52', 3), ('hedge', '', 4)],
    'Cicha': [('hedge', '', 7), ('picket_wood', '6d4a31', 3), ('mesh', '4f6b52', 2)],
    'Spokojna': [('picket_metal', '7a4032', 4), ('mesh', '4f6b52', 3), ('hedge', '', 2)],
    'Polna': [('mesh', '6d7470', 6), ('picket_metal', '3a3d41', 2), ('hedge', '', 2)],
    'Plac Jana Pawła II': [('picket_metal', '3a3d41', 4), ('concrete', 'b9b6ae', 3), ('sheet', '8c2f27', 2), ('hedge', '', 2)],
    'Jelczańska': [('picket_metal', '3a3d41', 4), ('hedge', '', 4), ('mesh', '6d7470', 3), ('concrete', 'e4e2db', 3), ('picket_wood', '5a3a28', 2)],
    'Główna': [('mesh', '55595c', 5), ('slats', '8f9396', 3), ('picket_wood', '5a3a28', 3), ('picket_metal', '3a3d41', 3), ('hedge', '', 2), ('concrete', 'c9c6bd', 2)],
    'Szkolna': [('picket_metal', '3a3d41', 4), ('mesh', '6d7470', 4), ('hedge', '', 4)],
    'Truskawkowa': [('mesh', '4f6b52', 5), ('picket_metal', '3a3d41', 4), ('hedge', '', 4), ('picket_wood', '9a958c', 2)],
    'Wiejska': [('mesh', '6d7470', 4), ('hedge', '', 3), ('picket_wood', '8a8378', 2)],
    'Ciepła': [('hedge', '', 6), ('mesh', '4f6b52', 3)],
}
# Front fences of single houses, by the beginning of the building's id.
HOUSE_FENCES = {'ddda43f3': ('mesh', '7c8078'), 'b6c87e14': ('slats', '3d3936')}
HEIGHTS = {'picket_metal': 1.35, 'picket_wood': 1.4, 'mesh': 1.5, 'hedge': 1.8, 'concrete': 1.75, 'slats': 1.45,
           'gabion': 1.4, 'slab_wall': 1.5, 'sheet': 1.8, 'security': 2.4, 'bars': 1.6, 'rail_safety': 1.1}
NEW = {'Gajowa', 'Klonowa', 'Dębowa', 'Promienna', 'Spacerowa', 'Poziomkowa', 'Jagodowa', 'Malinowa', 'Jeżynowa',
       'Kwiatowa', 'Diamentowa', 'Jabłoniowa', 'Tęczowa', 'Słoneczna', 'Radosna', 'Pogodna', 'Wspólna', 'Sezamkowa', 'Cukierkowa',
       'Orzechowa', None}
PLATES = {'Plac Jana Pawła II': 'pl. Jana Pawła II', 'Jana Kochanowskiego': 'ul. Kochanowskiego', 'Mikołaja Reja': 'ul. Reja',
          'Świętego Brata Alberta Adama Chmielowskiego': 'ul. św. Brata Alberta',
          **{name[4:]: name for name in STREET_NAMES if name.startswith('ul. ')}}


def choose(rng, table):
    at = rng.random() * sum(t[2] for t in table)
    for style, tint, weight in table:
        at -= weight
        if at <= 0:
            return style, tint
    return table[-1][:2]


def lines_in(geometry):
    """The line strings of any geometry, joined end to end where they touch."""
    lines = [g for g in shapely.get_parts(geometry) if g.geom_type == 'LineString' and g.length > 0.05]
    if len(lines) < 2:
        return lines
    return list(shapely.get_parts(linemerge(MultiLineString(lines))))


def tiles(geometry, size=60):
    """Cuts a map-wide area into squares so that local work only touches what is near."""
    x0, z0, x1, z1 = geometry.bounds
    xs, zs = np.meshgrid(np.arange(x0, x1, size), np.arange(z0, z1, size))
    shapely.prepare(geometry)
    squares = shapely.box(xs.ravel(), zs.ravel(), xs.ravel() + size, zs.ravel() + size)
    cut = shapely.intersection(squares[shapely.intersects(geometry, squares)], geometry)
    return [g for g in cut if g.area > 0]


class Nearby:
    def __init__(self, parts):
        self.parts = np.array(parts, object)
        self.tree = shapely.STRtree(self.parts)

    def around(self, geometry, reach):
        x0, z0, x1, z1 = geometry.bounds
        return unary_union(self.parts[self.tree.query(box(x0 - reach, z0 - reach, x1 + reach, z1 + reach))])


class Plots:
    def __init__(self, data, streets, buildings, ground, keep_clear, bare):
        self.streets, self.ground = streets, ground
        self.bare = bare.buffer(0.6)          # no side fences along this area
        self.fences = []          # (style, tint, [points], height)
        self.gates = []           # (style, x, z, yaw, width, tint, open)
        self.drives = []          # paved strips from the street to the houses
        self.walks = []
        self._corridors()
        self._plots(buildings, keep_clear)
        self.bridge_rails = []      # like `fences`, but standing on the bridge instead of the ground
        self._fixed(data, keep_clear)

    def _corridors(self):
        """Everything between the front fences: carriageway, verge and sidewalk."""
        s = self.streets
        verges = [line.buffer(spec(w)[0] / 2 + 1.7, cap_style='round') for w, line, *_ in s.pieces
                  if w['cls'] in DRIVABLE]
        lanes = [line.buffer(spec(w)[0] / 2 + 0.5) for w, line, *_ in s.pieces
                 if w['cls'] in ('service', 'track') and spec(w)]
        self.corridor = unary_union([*verges, *lanes, s.walk.buffer(0.45), s.areas['gravel'].buffer(0.3),
                                     s.areas['pavers'].buffer(0.3), s.areas['asphalt'].buffer(0.6),
                                     self.ground.cut.buffer(9), self.ground.path_cut.buffer(1)]).simplify(0.15)

    def _plots(self, buildings, keep_clear):
        homes = [b for b in buildings if b.kind == 'house' and b.poly.area > 58 and not b.landmark]
        points, owner = [], []
        for i, b in enumerate(homes):
            ring = b.poly.exterior
            for s in np.arange(0, ring.length, 3.0):
                p = ring.interpolate(s)
                points.append((round(p.x, 3), round(p.y, 3)))
                owner.append(i)
        seen = {}
        for p, o in zip(points, owner):
            seen.setdefault(p, o)
        cells = shapely.get_parts(shapely.voronoi_polygons(MultiPoint(list(seen))))
        spots = shapely.STRtree([Point(p) for p in seen])
        owners = list(seen.values())
        of_home = [[] for _ in homes]
        for cell in cells:
            hit = spots.query(cell, predicate='contains')
            if len(hit):
                of_home[owners[hit[0]]].append(cell)
        others = Nearby([b.poly.buffer(0.35) for b in buildings])
        no_go = unary_union([self.corridor, self.ground.water.buffer(6), *keep_clear])
        no_go, front_zone = Nearby(tiles(no_go)), Nearby(tiles(self.corridor.buffer(0.35)))
        roads = [(w, line) for w, line, *_ in self.streets.pieces if w['cls'] in DRIVABLE or w['cls'] == 'service']
        road_tree = shapely.STRtree([line for _, line in roads])
        sides = []
        self.plots = []
        for b, mine in zip(homes, of_home):
            if not mine:
                continue
            rng = random.Random('plot' + b.id)
            reach = 15 if b.road_distance < 30 else 11
            cell = unary_union(mine).buffer(0.01)
            plot = cell.intersection(b.poly.buffer(reach, join_style='mitre')).difference(no_go.around(b.poly, 25))
            plot = max((g for g in shapely.get_parts(plot) if g.geom_type == 'Polygon'), key=lambda g: g.intersection(b.poly).area + g.area * 1e-3, default=None)
            if plot is None or plot.area < 160:
                continue
            plot = plot.simplify(0.8)
            if plot.geom_type != 'Polygon':
                continue
            self.plots.append((b, plot))
            table = STREET_FENCES.get(b.street, NEW_FENCES if b.street in NEW else DEFAULT_FENCES)
            style, tint = choose(rng, table)
            style, tint = HOUSE_FENCES.get(b.id[:8], (style, tint))
            edge = plot.exterior
            street = front_zone.around(edge, 1)
            front = [g for g in lines_in(edge.intersection(street)) if g.length > 3]
            self._front(b, front, style, tint, rng, roads, road_tree)
            rest = edge.difference(street.buffer(0.05)).difference(self.bare)
            back = rng.choices(['mesh', 'hedge', 'concrete', 'mesh'], [5, 3, 1.5, 2])[0]
            if style:
                sides += [(g, back) for g in lines_in(rest)]
        # Neighbours share their side fence: keep each stretch once, the longer run first.
        sides.sort(key=lambda s: -s[0].length)
        strips = [line.buffer(0.9, cap_style='flat') for line, _ in sides]
        tree = shapely.STRtree(strips)
        for i, (line, style) in enumerate(sides):
            earlier = [strips[k] for k in tree.query(line) if k < i]
            free = line.difference(unary_union([*earlier, others.around(line, 1)]))
            for g in lines_in(free):
                if g.length > 2.2:
                    self.fence(style, {'mesh': '5c6e5f', 'concrete': 'b4b1a9'}.get(style, ''), g, HEIGHTS[style] - 0.1)

    def fence(self, style, tint, line, height=None):
        pts = [tuple(p) for p in line.simplify(0.25).coords]
        self.fences.append((style, tint, pts, height or HEIGHTS[style]))

    def _front(self, b, front, style, tint, rng, roads, road_tree):
        if not front:
            return
        line = max(front, key=lambda g: g.length - 1.5 * g.distance(b.poly.centroid))
        # The gate sits where a straight drive can pass the house, or in front of its garage.
        want = getattr(b, 'garage_at', None)
        best = None
        for s in np.arange(2.8, max(2.9, line.length - 2.8), 1.0):
            p = line.interpolate(s)
            if want:
                score = -math.hypot(p.x - want[0], p.y - want[1])
            else:
                side = b.poly.centroid
                score = min(abs(Point(p.x, p.y).distance(b.poly) - 6), 6) * -0.5 + abs(s - line.length / 2) * 0.12 + rng.random() * 0.6
                score -= 0.02 * p.distance(side)
            if best is None or score > best[0]:
                best = (score, s, p)
        if best is None:
            for g in front:
                if style:
                    self.fence(style, tint, g)
            return
        _, s, p = best
        a, c = line.interpolate(max(0, s - 1)), line.interpolate(min(line.length, s + 1))
        along = math.atan2(c.y - a.y, c.x - a.x)
        way, road = roads[road_tree.nearest(p)]
        kerb = road.interpolate(road.project(p))
        out = math.atan2(kerb.x - p.x, kerb.y - p.y)
        width = 3.6
        opened = rng.random() < 0.45
        inward = (-math.sin(out), -math.cos(out))
        target = want[:2] if want else None
        if target is None:
            depth = 3.0
            while depth < 13 and not Point(p.x + inward[0] * depth, p.y + inward[1] * depth).buffer(1.3).intersects(b.poly):
                depth += 1
            target = (p.x + inward[0] * depth, p.y + inward[1] * depth)
        drive = LineString([(kerb.x, kerb.y), (p.x, p.y), target]).buffer(1.55, cap_style='flat', join_style='mitre')
        self.drives.append((drive, along, b))
        door = getattr(b, 'door', None)
        if door:
            q = line.interpolate(line.project(Point(door[:2])))
            if q.distance(p) > 3.2 and LineString([(q.x, q.y), door[:2]]).length < 22:
                self.walks.append((LineString([(q.x, q.y), door[:2]]).buffer(0.6, cap_style='flat'), along))
                wicket = line.project(Point(door[:2]))
            else:
                wicket = None
        else:
            wicket = None
        if not style:
            return
        gaps = [(s - width / 2, s + width / 2)]
        if wicket is not None and 1 < wicket < line.length - 1:
            gaps.append((wicket - 0.55, wicket + 0.55))
        yaw = math.atan2(-(c.y - a.y), c.x - a.x)
        gate_style = 'slats' if style in ('slats', 'gabion', 'slab_wall') else 'bars'
        gate_tint = tint if style in ('slats', 'picket_metal', 'picket_wood', 'sheet') and tint else '3d4044'
        self.gates.append((gate_style, p.x, p.y, yaw, width, gate_tint, opened))
        if len(gaps) > 1:
            q = line.interpolate(wicket)
            self.gates.append(('wicket', q.x, q.y, yaw, 1.1, gate_tint, False))
        at = 0.0
        for g0, g1 in sorted(gaps):
            if g0 - at > 0.5:
                self.fence(style, tint, substring(line, at, g0))
            at = max(at, g1)
        if line.length - at > 0.5:
            self.fence(style, tint, substring(line, at, line.length))
        for g in front:
            if g is not line and g.length > 1.5:
                self.fence(style, tint, g)

    # -- fences that are known exactly -------------------------------------------------------------

    def _fixed(self, data, keep_clear):
        frame = self.ground.frame
        built = self.streets.built.buffer(0.4)
        open_road = unary_union([self.streets.driven.buffer(0.3), *keep_clear])

        def add(style, tint, pts, height=None):
            for g in lines_in(LineString(pts).difference(built).difference(open_road)):
                if g.length > 1:
                    self.fence(style, tint, g, height)

        for a in data['infra']:
            if a['shape'] != 'line' or a['cls'] not in ('fence', 'hedge', 'wall'):
                continue
            x, z = a['pts'][0]
            if not VILLAGE.contains(Point(x, z).buffer(36)) or (a['cls'] == 'fence' and x < -560 and z > -260 and z < -80):
                continue
            if a['cls'] == 'hedge':
                add('hedge', '', a['pts'], 2.0)
            elif len(a['pts']) > 20:        # the works perimeter
                add('security', '34383d', a['pts'])
            else:
                add('mesh', '6d7470', a['pts'])
        # Works fence along Fabryczna and Wojska Polskiego, with its razor wire.
        add('security', '34383d', [(118, -38), (176, 24), (238, 40), (262, 46)])
        add('security', '34383d', [(268, 45), (300, 50)])
        add('security', '34383d', [(336, 18), (352, -8), (372, -44), (393, -86), (404, -112)])
        # Church and cemetery boundary: low white stone wall with brick coping; bars by the cemetery.
        add('stone_wall', 'e4e1d8', [(322, 178), (345, 174.5)], 0.9)
        add('stone_wall', 'e4e1d8', [(352, 173), (398, 164.5)], 0.9)
        add('bars', '2e3134', [(311, 104), (322, 84), (333, 76), (361, 96)])
        add('bars', '2e3134', [(361, 96), (338, 126), (311, 104)])
        # School field and stadium.
        add('mesh', '4d7d57', [(414, 67), (448, 66), (450, 116), (415, 116), (414, 67)], 3.0)
        add('mesh', '6d7470', [(556, -46), (560, -172)], 1.6)
        # Railings of the underpass: white tubes along both walls.
        for d, a, b in ((-5.2, 594, 712), (-5.2, 733, 811), (6.35, 634, 706), (6.35, 722, 808)):
            self.fence('rail_white', 'f2f2ee', LineString(frame.offset(np.linspace(a, b, int((b - a) / 4)), d)), 1.05)
        for a, b in ((652, 704), (742, 796)):
            self.fence('rail_white', 'f2f2ee', LineString(frame.offset(np.linspace(a, b, 14), -12.6)), 1.05)
        for a, b in ((545, 592), (848, 885)):
            add('rail_white', 'f2f2ee', frame.offset(np.linspace(a, b, 12), 5.8 if a > 800 else -5.0), 1.05)
        # White and red railings between the sidewalk and the ditch of Główna, and at its corner with Jelczańska.
        street = RoadFrame(self.streets.line_of('Główna'))
        for d, a, b in ((5.3, 84, 108), (5.3, 121, 152), (5.3, 180, 206), (5.3, 243, 263), (5.3, 305, 333), (-3.7, 16, 43)):
            add('rail_safety', '', street.offset(np.linspace(a, b, 8), d))
        # Light blue railings on the culverts of Spokojna.
        for z in (60, 120, 180):
            for w, line, *_ in self.streets.pieces:
                if w['name'] == 'Spokojna' and line.bounds[1] < z < line.bounds[3]:
                    s = line.project(Point(line.centroid.x, z))
                    piece = substring(line, max(0, s - 2.4), min(line.length, s + 2.4)).offset_curve(3.1)
                    if piece.length > 3:
                        self.fence('rail_blue', '8fb7d6', piece, 1.0)


# ------------------------------------------------------------------------------------------------


ROOM = {'thuja': 0.5, 'thuja_big': 0.92, 'shrub': 1.0, 'spruce': 0.8}      # metres to the nearest fence, times the scale


class Greenery:
    """Trees where the satellite survey saw them, plus the woods and hedgerows of the map data."""

    def __init__(self, data, survey, streets, plots, buildings, ground, keep_clear):
        rng = random.Random(55010)
        blocked = unary_union([streets.driven.buffer(0.7), streets.walk.buffer(0.35), streets.built.buffer(0.9),
                               ground.water.buffer(SHORE), ground.cut.buffer(0.5), *[d.buffer(0.4) for d, *_ in plots.drives],
                               *keep_clear])
        shapely.prepare(blocked)
        self.trees = []       # (kind, x, z, scale, yaw)
        taken = {}
        fences = [LineString(pts) for style, _, pts, _ in plots.fences if style != 'hedge']
        near_fence = shapely.STRtree(fences)

        def off_the_fence(kind, x, z, scale):
            """Whatever is leafy down to the ground stands beside a fence, not in it; of the others only the trunk has to."""
            p, room = Point(x, z), ROOM.get(kind, 0.3) * scale
            i = near_fence.nearest(p)
            d = fences[i].distance(p)
            if not 0.01 < d < room:
                return x, z
            q = fences[i].interpolate(fences[i].project(p))
            return q.x + (x - q.x) * room / d, q.y + (z - q.y) * room / d

        def free(x, z, gap):
            cx, cz = int(x // 4), int(z // 4)
            return all(math.hypot(x - a, z - b) > gap for i in (-1, 0, 1) for j in (-1, 0, 1)
                       for a, b in taken.get((cx + i, cz + j), ()))

        def plant(kind, x, z, scale, gap=1.4):
            if not (X0 + 25 < x < X1 - 25 and Z0 + 25 < z < Z1 - 25) or not free(x, z, gap):
                return
            taken.setdefault((int(x // 4), int(z // 4)), []).append((x, z))
            x, z = off_the_fence(kind, x, z, scale)
            self.trees.append((kind, round(x, 2), round(z, 2), round(scale, 2), round(rng.random() * 6.283, 2)))

        spots = survey['trees']
        keep = ~shapely.contains_xy(blocked, [t[0] for t in spots], [t[1] for t in spots])
        for (x, z, r, lum), ok in zip(spots, keep):
            if not ok:
                continue
            if r < 1.9:
                plant('thuja' if lum < 50 and rng.random() < 0.55 else 'shrub', x, z, 0.5 + r * 0.4)
            elif lum < 44:
                plant(rng.choice(['spruce', 'spruce', 'pine', 'thuja_big']), x, z, 0.55 + r * 0.17)
            else:
                kind = rng.choices(['maple', 'oak', 'birch', 'fruit', 'willow'], [5, 3, 3, 4 if r < 2.6 else 0, 1])[0]
                plant(kind, x, z, 0.5 + r * 0.19)
        seen = box(-1200, -640, 1200, 420).union(box(X0, Z0, -1100, -215))
        roads = unary_union([line for w, line, *_ in streets.pieces if w['cls'] in DRIVABLE])
        shapely.prepare(roads)
        surveyed = shapely.STRtree([Point(t[0], t[1]) for t in spots])
        for a in data['areas']:
            if a['layer'] != 'land' or a['shape'] != 'poly' or a['cls'] not in ('forest', 'wood', 'scrub'):
                continue
            area = Polygon(a['pts'], a.get('holes')).buffer(0).intersection(box(X0 + 30, Z0 + 30, X1 - 30, Z1 - 30)).difference(blocked)
            if area.is_empty:
                continue
            step = 8.0 if a['cls'] != 'scrub' else 6.5
            x0, z0, x1, z1 = area.bounds
            shapely.prepare(area)
            for gx in np.arange(x0, x1, step):
                for gz in np.arange(z0, z1, step):
                    x, z = gx + rng.uniform(-3, 3), gz + rng.uniform(-3, 3)
                    # Deep inside woods nobody sees the trunks: thin them out.
                    away = shapely.distance(roads, Point(x, z))
                    if not shapely.contains_xy(area, x, z) or rng.random() < 0.15 + away / 330:
                        continue
                    if seen.contains(Point(x, z)) and len(surveyed.query(Point(x, z).buffer(9))):
                        continue
                    if a['cls'] == 'scrub':
                        plant(rng.choice(['shrub', 'shrub', 'willow', 'birch']), x, z, rng.uniform(0.7, 1.1), 2)
                    else:
                        plant(rng.choice(['oak', 'maple', 'birch', 'willow', 'oak']), x, z, rng.uniform(0.9, 1.35), 4)
        for a in data['areas']:
            if a['cls'] == 'tree_row' and a['shape'] == 'line':
                line = LineString(a['pts'])
                for s in np.arange(2, line.length, 7.5):
                    p = line.interpolate(s)
                    if not shapely.contains_xy(blocked, p.x, p.y):
                        plant('maple', p.x, p.y, rng.uniform(0.85, 1.15), 4)
            elif a['cls'] == 'tree' and a['shape'] == 'at':
                x, z = a['pts'][0]
                if not shapely.contains_xy(blocked, x, z):
                    plant('oak' if math.hypot(x - 112, z - 200) < 30 else 'maple', x, z, 1.15, 2.5)


# ------------------------------------------------------------------------------------------------


class Furniture:
    """Lamps, poles and wires, signs, shelters, bins, benches and parked cars."""

    LIT = {  # street: (side of the way, spacing, model)
        'Wrocławska': (1, 38, 'lamp_street'), 'Wojska Polskiego': (-1, 36, 'lamp_street'),
        'Świętego Brata Alberta Adama Chmielowskiego': (1, 34, 'lamp_street'), 'Kolejowa': (1, 34, 'lamp_street'),
        'Fabryczna': (1, 38, 'lamp_street'), 'Plac Jana Pawła II': (1, 34, 'lamp_street'), 'Odrzańska': (1, 42, 'lamp_street'),
        'Jana Kochanowskiego': (-1, 40, 'lamp_street'), 'Morelowa': (-1, 34, 'lamp_modern'), 'Wiśniowa': (1, 38, 'lamp_modern'),
        'Cicha': (1, 36, 'lamp_modern'), 'Spokojna': (1, 42, 'lamp_modern'), 'Wesoła': (1, 40, 'lamp_modern'),
        'Miła': (-1, 40, 'lamp_modern'), 'Radosna': (1, 40, 'lamp_modern'), 'Słoneczna': (1, 40, 'lamp_modern'),
        'Polna': (1, 44, 'lamp_street'), 'Poprzeczna': (1, 44, 'lamp_street'), 'Wiosenna': (1, 40, 'lamp_modern'),
        'Mikołaja Reja': (1, 42, 'lamp_street'), 'Ogrodowa': (1, 42, 'lamp_modern'), 'Jabłoniowa': (1, 40, 'lamp_modern'),
        'Wspólna': (1, 40, 'lamp_modern'),
    }
    OVERHEAD = [  # street, metres to the right of its centre line, first and last pole along it, model
        ('Wrocławska', 6.6, 150, 1640, 'pole_low'), ('Jelczańska', 6.6, 172, 670, 'pole_lamp'), ('Główna', -4.4, 48, 780, 'pole_lamp'),
        ('Szkolna', 3.3, 14, 340, 'pole_lamp'),
    ]

    def __init__(self, data, streets, plots, ground):
        self.items = []       # (asset, x, y, z, yaw, scale, tint)
        self.wires = []       # polylines of (x, y, z)
        self.parked = []      # (x, y, z, yaw, model, colour)
        self.streets, self.ground = streets, ground
        self.road = streets.driven
        rng = random.Random(455)
        shapely.prepare(self.road)
        self.asphalt = streets.areas['asphalt'].buffer(-0.4)
        shapely.prepare(self.asphalt)
        self._lamps()
        self._power(data)
        self._signs(data, rng)
        self._parked(rng)
        self._yards(plots, rng)
        self._railway(data)

    def top(self, x, z):
        return float(self.ground.top(np.array([x]), np.array([z]))[0])

    def put(self, asset, x, z, yaw, scale=1.0, tint='ffffff', lift=0.0):
        self.items.append((asset, round(x, 2), round(self.top(x, z) + lift, 2), round(z, 2), round(yaw, 3), scale, tint))

    def leave(self, area):
        """Takes away what stands or parks inside `area`."""
        shapely.prepare(area)
        self.items = [i for i in self.items if not shapely.contains_xy(area, i[1], i[3])]
        self.parked = [p for p in self.parked if not shapely.contains_xy(area, p[0], p[2])]

    def _lamps(self):
        self.lamps = []
        in_cut = unary_union([self.ground.cut.buffer(1), self.ground.path_cut])
        for w, line, *_ in self.streets.pieces:
            if w['cls'] not in DRIVABLE or w['name'] not in self.LIT:
                continue
            side, gap, model = self.LIT[w['name']]
            off = spec(w)[0] / 2 + 0.7
            s = gap * 0.35
            while s < line.length - 4:
                p, q = line.interpolate(s), line.interpolate(s + 0.5)
                ux, uz = (q.x - p.x) * 2, (q.y - p.y) * 2
                x, z = p.x - uz * side * off, p.y + ux * side * off
                near = any(math.hypot(x - a, z - b) < gap * 0.6 for a, b in self.lamps)
                if not near and not shapely.contains_xy(in_cut, x, z) and not shapely.contains_xy(self.road, x, z):
                    self.lamps.append((x, z))
                    self.put(model, x, z, math.atan2(p.x - x, p.y - z))
                s += gap

    def _power(self, data):
        poles = [a['pts'][0] for a in data['infra'] if a['cls'] == 'power_pole']
        towers = [a['pts'][0] for a in data['infra'] if a['cls'] == 'power_tower']
        for a in data['infra']:
            if a['cls'] != 'minor_line' or a['shape'] != 'line':
                continue
            pts = [p for p in a['pts'] if X0 + 5 < p[0] < X1 - 5 and Z0 + 5 < p[1] < Z1 - 5]
            for i, (x, z) in enumerate(pts):
                if min((math.dist((x, z), p) for p in poles), default=9) > 1:
                    continue
                n, m = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
                self.put('pole_power', x, z, math.atan2(m[0] - n[0], m[1] - n[1]))
            for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
                n = math.dist((x0, z0), (x1, z1))
                if n < 4 or n > 140:
                    continue
                y0, y1 = self.top(x0, z0) + 9.0, self.top(x1, z1) + 9.0
                nx, nz = -(z1 - z0) / n, (x1 - x0) / n
                for off in (-0.75, 0.0, 0.75):
                    sag = 0.35 + n * 0.012
                    self.wires.append([(round(x0 + (x1 - x0) * t + nx * off, 2), round(y0 + (y1 - y0) * t - sag * 4 * t * (1 - t), 2),
                                        round(z0 + (z1 - z0) * t + nz * off, 2)) for t in np.linspace(0, 1, 7)])
        self._pylons(towers)
        self.poles = []           # feet of the poles along the streets
        for street, off, start, stop, pole in self.OVERHEAD:
            self._overhead(street, off, start, stop, pole)

    def connect(self, hook):
        """A wire from the nearest pole to a bracket on a house at (x, height, z)."""
        x, y, z = min(self.poles, key=lambda p: math.hypot(p[0] - hook[0], p[2] - hook[2]))
        self.wires.append([(round(x + (hook[0] - x) * t, 2), round(y + 7.4 + (hook[1] - y - 7.4) * t - 2.4 * t * (1 - t), 2), round(z + (hook[2] - z) * t, 2))
                           for t in np.linspace(0, 1, 7)])

    def _overhead(self, street, off, start, stop, pole):
        """Low-voltage line along a street: concrete poles with four wires."""
        frame = self.ground.frame if street == 'Wrocławska' else RoadFrame(self.streets.line_of(street))
        spots = [(s, off) for s in np.arange(start, min(stop, frame.line.length - 1), 41.0)]
        if street == 'Wrocławska':
            # By the railway it runs underground, opposite number 96 on the other side of the street.
            spots = [(s + 16.5, -8.4) if 1370 < s < 1520 else (s, off) for s, off in spots if not 600 < s < 850]
        last, before = None, 0.0
        for s, off in spots:
            if s - before > 60:
                last = None
            before, side = s, math.copysign(1, off)
            for d in (off, off + side * 0.8, off + side * 1.6, side * 0.2 - off):
                x, z = frame.offset(s, d)[0]
                if not shapely.contains_xy(self.road, x, z) and Point(x, z).distance(self.streets.built) > 0.8:
                    break
            if not VILLAGE.buffer(-4).contains(Point(x, z)):
                last = None
                continue
            x2, z2 = frame.offset(s + 1, d)[0]
            # The lamp reaches out over the street.
            self.put(pole, x, z, math.atan2(x2 - x, z2 - z) + (math.pi if d < 0 else 0))
            here = (x, self.top(x, z), z)
            self.poles.append(here)
            if last:
                for h in (8.1, 7.8, 7.5, 7.2):
                    self.wires.append([(round(last[0] + (here[0] - last[0]) * t, 2),
                                        round(last[1] + (here[1] - last[1]) * t + h - 2.4 * t * (1 - t), 2),
                                        round(last[2] + (here[2] - last[2]) * t + 0.12, 2)) for t in np.linspace(0, 1, 6)])
            last = here

    def _pylons(self, towers):
        """The 110 kV line that crosses Jeszkowice from north to south."""
        towers = sorted(towers, key=lambda p: p[1])
        for i, (x, z) in enumerate(towers):
            (ax, az), (bx, bz) = towers[max(0, i - 1)], towers[min(len(towers) - 1, i + 1)]
            if X0 + 5 < x < X1 - 5 and Z0 + 5 < z < Z1 - 5:
                self.put('pylon', x, z, math.atan2(bx - ax, bz - az))
        for (x0, z0), (x1, z1) in zip(towers, towers[1:]):
            n = math.dist((x0, z0), (x1, z1))
            y0, y1 = self.top(x0, z0), self.top(x1, z1)
            nx, nz = -(z1 - z0) / n, (x1 - x0) / n
            for off, h in ((-3.1, 17.2), (3.1, 17.2), (-4.1, 20.6), (4.1, 20.6), (-2.7, 24.0), (2.7, 24.0), (0, 27.6)):
                sag = 5.2 if off else 3.6
                points = [(x0 + (x1 - x0) * t + nx * off, y0 + (y1 - y0) * t + h - sag * 4 * t * (1 - t), z0 + (z1 - z0) * t + nz * off)
                          for t in np.linspace(0, 1, 11)]
                self.wires.append([tuple(round(v, 2) for v in p) for p in points if X0 < p[0] < X1 and Z0 < p[2] < Z1])

    def _signs(self, data, rng):
        street_lines = [(w, LineString(w['pts'])) for w in self.streets.ways if w['cls'] in DRIVABLE]
        for name, x, z, yaw_dir, width in self.streets.zebras:
            ux, uz = math.cos(yaw_dir), math.sin(yaw_dir)
            for way in (1, -1):
                sx, sz = x - uz * way * (width / 2 + 0.9) - ux * way * 2.6, z + ux * way * (width / 2 + 0.9) - uz * way * 2.6
                self.put('sign_crossing', sx, sz, math.atan2(-ux * way, -uz * way))
        main = self.streets.priority
        for w, line in street_lines:
            if w['name'] in MAIN_ROAD or line.length < 15:
                continue
            for end in (0, 1):
                tip = Point(line.coords[-end])
                if main.distance(tip) > 0.5:
                    continue
                s = 6.6 if end == 0 else line.length - 6.6
                p, q = line.interpolate(s), line.interpolate(s + (1 if end == 0 else -1))
                ux, uz = q.x - p.x, q.y - p.y       # away from the main road
                off = spec(w)[0] / 2 + 0.7
                # Drivers coming towards the main road see the sign on their right.
                self.put('sign_yield', p.x + uz * off, p.y - ux * off, math.atan2(ux, uz))
                plate = PLATES.get(w['name'])
                if plate:
                    self.put('sign_street:' + plate, p.x - uz * off, p.y + ux * off, math.atan2(-uz, ux))
        for s, d, asset in ((470, 5.6, 'sign_50'), (1720, -5.2, 'sign_50'), (900, 6.0, 'sign_priority'), (560, -5.6, 'sign_clearance'),
                            (878, 6.4, 'sign_clearance')):
            x, z = self.ground.frame.offset(s, d)[0]
            x2, z2 = self.ground.frame.offset(s + 1, d)[0]
            turn = math.pi if d > 0 else 0
            self.put(asset, x, z, math.atan2(x2 - x, z2 - z) + turn)
        for a in data['infra']:
            if a['shape'] != 'at' or not VILLAGE.contains(Point(a['pts'][0]).buffer(6)):
                continue
            x, z = a['pts'][0]
            if a['cls'] == 'fire_hydrant' and not shapely.contains_xy(self.road, x, z):
                self.put('hydrant_blue', x, z, 0)
            elif a['cls'] == 'bench':
                self.put('bench', x, z, 2.8)
            elif a['cls'] == 'transformer':
                self.put('transformer_box', x, z, 0.4)
            elif a['cls'] == 'communication_tower':
                self.put('radio_mast', x, z, 0)
            elif a['cls'] == 'bus_stop':
                line = min((l for _, l in street_lines), key=lambda l: l.distance(Point(x, z)))
                p = line.interpolate(line.project(Point(x, z)))
                yaw = math.atan2(p.x - x, p.y - z)
                n = math.hypot(p.x - x, p.y - z)
                ux, uz = (x - p.x) / n, (z - p.y) / n
                half = 5.0 if n < 5 else n
                self.put('sign_bus', p.x + ux * half + uz * 3.4, p.y + uz * half - ux * 3.4, yaw)
                if math.hypot(x - 122, z - 171) > 12:
                    model = 'shelter_stone' if x < -1300 or (x <= 350 and z >= -100) else 'shelter_glass'
                    self.put(model, p.x + ux * (half + 1.6), p.y + uz * (half + 1.6), yaw)
                self.put('bin_street', p.x + ux * (half + 0.6) - uz * 3.0, p.y + uz * (half + 0.6) + ux * 3.0, yaw)

    COLOURS = ['c9ccd0', 'c9ccd0', '2a2c30', '2a2c30', '6f7479', '8d9297', 'f0f0ee', 'f0f0ee', '8f1f22', '1f3f78', '3c5a46', '6b4b35']

    def _parked(self, rng):
        def row(line, side, off, step, across, chance):
            s = 3.0
            while s < line.length - 3:
                p, q = line.interpolate(s), line.interpolate(s + 0.5)
                ux, uz = (q.x - p.x) * 2, (q.y - p.y) * 2
                x, z = p.x - uz * side * off, p.y + ux * side * off
                if rng.random() < chance:
                    yaw = math.atan2(ux, uz) + (math.pi / 2 if across else 0) + (math.pi if rng.random() < 0.5 else 0)
                    self.park(x, z, yaw + rng.uniform(-0.03, 0.03), rng)
                s += step

        self.bays = []
        for w, line, *_ in self.streets.pieces:
            mid = line.interpolate(0.5, normalized=True)
            if w['name'] == 'Wojska Polskiego' and -45 < mid.y < 60:
                side = 1 if self._west_is_right(line) else -1
                row(line, side, 6.4 / 2 + 2.6, 2.7, True, 0.8)
                self.bays.append(line.buffer(0.01).union(line.offset_curve(-side * 5.8).buffer(2.7, cap_style='flat')))
            elif w['name'] and w['name'].startswith('Święt') and 330 < mid.x < 640 and mid.y > 0:
                self.bays.append(line.offset_curve(-1 * 4.3).buffer(1.25, cap_style='flat'))
                row(line, 1 if line.coords[-1][0] > line.coords[0][0] else -1, 4.3, 6.3, False, 0.55)
            elif w['sub'] == 'parking_aisle' and line.length > 10:
                for side in (1, -1):
                    row(line, side, 2.9 + 2.4, 2.6, True, 0.6)
        for x in np.arange(-262, -160, 2.7):
            if rng.random() < 0.75:
                self.park(x, -183.5, rng.choice([0, math.pi]), rng)
        for x0, z0, x1, z1 in ((68, -28, 100, -18), (94, -64, 112, -36), (486, 8, 486, 30)):
            n = max(1, int(math.hypot(x1 - x0, z1 - z0) / 2.7))
            for k in range(n):
                if rng.random() < 0.7:
                    t = k / n
                    self.park(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, math.atan2(z1 - z0, x1 - x0) * -1, rng)

    @staticmethod
    def _west_is_right(line):
        dz = line.coords[-1][1] - line.coords[0][1]
        return dz > 0

    def park(self, x, z, yaw, rng):
        body = LineString([(x - math.sin(yaw) * 2.1, z - math.cos(yaw) * 2.1), (x + math.sin(yaw) * 2.1, z + math.cos(yaw) * 2.1)]).buffer(0.95, cap_style='flat')
        if body.intersects(self.streets.built) or any(math.hypot(x - p[0], z - p[2]) < 2.3 for p in self.parked):
            return
        if body.intersects(self.asphalt):
            return
        self.parked.append((round(x, 2), round(self.top(x, z), 2), round(z, 2), round(yaw, 3),
                            rng.choices(['hatchback', 'sedan', 'van'], [5, 4, 1])[0], rng.choice(self.COLOURS)))

    def _yards(self, plots, rng):
        corridor, carriageway = plots.corridor, self.road.buffer(0.3)
        shapely.prepare(corridor)
        shapely.prepare(carriageway)
        for drive, along, b in plots.drives:
            r = random.Random('yard' + b.id)
            inner = b.poly.centroid
            tip = min(drive.exterior.coords, key=lambda p: math.dist(p, (inner.x, inner.y)))
            if r.random() < 0.3:
                far = max(drive.exterior.coords, key=lambda p: math.dist(p, (inner.x, inner.y)))
                x, z = tip[0] * 0.72 + far[0] * 0.28, tip[1] * 0.72 + far[1] * 0.28
                c = drive.centroid
                x, z = x * 0.4 + c.x * 0.6, z * 0.4 + c.y * 0.6
                if not shapely.contains_xy(self.road, x, z):
                    self.park(x, z, math.atan2(far[0] - tip[0], far[1] - tip[1]) + (math.pi if r.random() < 0.5 else 0), r)
        for style, x, z, yaw, width, tint, opened in plots.gates:
            r = random.Random(f'bin{x:.1f}{z:.1f}')
            if style != 'wicket' and r.random() < 0.28:
                out = yaw + math.pi / 2
                for k, tint in enumerate(r.sample(['2f3033', 'd9b832', '2f6b3b', '2f5c9c', '6b4a2f'], r.choice([1, 2, 3]))):
                    dx = 2.4 + k * 0.7
                    bx, bz = x + math.cos(yaw) * dx, z - math.sin(yaw) * dx
                    for sgn in (1, -1):
                        px, pz = bx + math.sin(out - math.pi / 2) * 0.6 * sgn, bz + math.cos(out - math.pi / 2) * 0.6 * sgn
                        if shapely.contains_xy(corridor, px, pz) and not shapely.contains_xy(carriageway, px, pz):
                            self.put('bin_wheelie', px, pz, yaw + (0 if sgn > 0 else math.pi), tint=tint)
                            break

    def _railway(self, data):
        self.tracks = []
        for w in data['ways']:
            if w['kind'] == 'road' or not LineString(w['pts']).intersects(box(X0 + 10, Z0 + 10, X1 - 10, Z1 - 10)):
                continue
            dead = any(f[0][0] in ('is_abandoned', 'is_disused') for f in w['flags'])
            line = LineString(w['pts']).intersection(box(X0 + 5, Z0 + 5, X1 - 5, Z1 - 5))
            for g in lines_in(line):
                if g.length > 8:
                    self.tracks.append((g.simplify(0.08), dead))
        live = [t for t, dead in self.tracks if not dead]
        rails = unary_union(live)
        main = max(live, key=lambda g: g.length)
        for x in np.arange(X0 + 50, X1 - 49, 58.0):
            cut = LineString([(x, -700), (x + 0.01, 1190)]).intersection(rails)
            zs = sorted(p.y for p in shapely.get_parts(cut) if p.geom_type == 'Point')
            groups = []
            for z in zs:
                if groups and z - groups[-1][-1] < 9:
                    groups[-1].append(z)
                else:
                    groups.append([z])
            for g in groups:
                for z, yaw in ((g[0] - 3.0, 0.0), (g[-1] + 3.0, math.pi)):
                    if not shapely.contains_xy(self.road, x, z) and not self.ground.cut.buffer(3).contains(Point(x, z)):
                        self.put('rail_mast', x, z, yaw)
        self.main_track = main


__all__ = ['Plots', 'Greenery', 'Furniture', 'Polygon']
