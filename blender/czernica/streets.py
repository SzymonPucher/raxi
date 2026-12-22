"""Streets of Czernica: driving graph, paved areas, sidewalks, kerbs and road markings.

Widths, surfaces and sidewalk sides were read off Street View; centre lines, crossings and
footpaths come from OpenStreetMap (map_data.json).
"""
import math
from collections import defaultdict

import shapely
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge, substring, unary_union

from ground import X0, X1, Z0, Z1, RoadFrame

# Streets end this far from the edge of the map.
MARGIN = 64

# street: (carriageway width in metres, surface)
STREETS = {
    'Wrocławska': (7.0, 'asphalt'), 'Wojska Polskiego': (6.4, 'asphalt'),
    'Świętego Brata Alberta Adama Chmielowskiego': (6.0, 'asphalt'), 'Kolejowa': (5.6, 'asphalt'),
    'Fabryczna': (5.4, 'asphalt'), 'Plac Jana Pawła II': (5.4, 'asphalt'), 'Odrzańska': (4.8, 'asphalt'),
    'Jana Kochanowskiego': (5.0, 'asphalt'), 'Spokojna': (4.6, 'asphalt'), 'Cicha': (4.6, 'asphalt'),
    'Polna': (4.6, 'asphalt'), 'Poprzeczna': (4.8, 'asphalt'), 'Wiosenna': (4.8, 'asphalt'),
    'Wesoła': (5.0, 'asphalt'), 'Miła': (5.0, 'asphalt'), 'Radosna': (4.8, 'pavers'),
    'Słoneczna': (5.0, 'pavers'), 'Wiśniowa': (5.4, 'asphalt'), 'Morelowa': (5.6, 'pavers'),
    'Jabłoniowa': (4.8, 'asphalt'), 'Mikołaja Reja': (4.8, 'asphalt'),
    'Ogrodowa': (4.6, 'pavers'), 'Świętego Ojca Pio': (5.0, 'asphalt'),
    # Jeszkowice
    'Jelczańska': (7.0, 'asphalt'), 'Główna': (5.8, 'asphalt'), 'Wspólna': (4.4, 'pavers'),
    'Szkolna': (4.4, 'asphalt'), 'Truskawkowa': (5.0, 'gravel'), 'Wiejska': (3.6, 'gravel'), 'Ciepła': (3.4, 'gravel'),
}
GRAVEL_WIDTH = 4.8
MAIN_ROAD = ('Wrocławska', 'Jelczańska')
# street: sidewalks missing from OpenStreetMap as (side, gap from the carriageway, width, from, to);
# side is -1 left / +1 right of the way's direction, from/to are fractions of its length.
EXTRA_SIDEWALKS = {
    'Wojska Polskiego': [(-1, 0.1, 1.9), (1, 0.1, 1.9)],
    'Świętego Brata Alberta Adama Chmielowskiego': [(1, 0.1, 1.8)],
    'Kolejowa': [(-1, 0.1, 1.7)],
    'Fabryczna': [(1, 0.1, 1.6)],
    'Morelowa': [(-1, 0.0, 1.5), (1, 0.0, 1.5)],
    'Plac Jana Pawła II': [(1, 0.1, 1.5)],
}
SPEEDS = {'secondary': 13.9, 'tertiary': 12.5, 'unclassified': 11.1, 'residential': 9.7, 'service': 7.0}
DRIVABLE = ('secondary', 'tertiary', 'unclassified', 'residential')
# Private yards and works roads that stay visible but are not part of the driving graph.
VILLAGE = box(X0 + MARGIN, Z0 + MARGIN, X1 - MARGIN, Z1 - MARGIN)


def spec(way):
    if way['name'] in STREETS:
        return STREETS[way['name']]
    if way['cls'] in DRIVABLE:
        return GRAVEL_WIDTH, 'gravel'
    if way['cls'] == 'service':
        if way['sub'] == 'parking_aisle':
            return 5.8, 'pavers'
        if way['sub'] == 'driveway':
            return 3.2, 'pavers' if hash_unit(way['pts'][0]) < 0.6 else 'gravel'
        unpaved = any(s[0] in ('unpaved', 'gravel', 'ground') for s in way['surface'])
        return 4.6, 'gravel' if unpaved else 'asphalt'
    if way['cls'] == 'track':
        return 2.9, 'dirt'
    return None


def hash_unit(point, salt=0):
    """A stable pseudo-random number in [0, 1) for a map position."""
    v = math.sin(point[0] * 12.9898 + point[1] * 78.233 + salt * 37.719) * 43758.5453
    return v - math.floor(v)


class Streets:
    def __init__(self, data, ground):
        self.ground = ground
        self.ways = [w for w in data['ways'] if w['kind'] == 'road'
                     and LineString(w['pts']).intersects(VILLAGE)]
        self.crossings = [a['pts'][0] for a in data['infra'] if a['cls'] == 'crossing']
        self._joints()
        self._areas(data)
        self._sidewalks()
        self._markings()
        self._graph()

    def line_of(self, name):
        """The centre line of a street in one piece."""
        return linemerge([LineString(w['pts']) for w in self.ways if w['name'] == name])

    # -- topology ---------------------------------------------------------------------------------

    def _joints(self):
        """Splits every way where another way joins it."""
        users = defaultdict(set)
        for i, w in enumerate(self.ways):
            for joint, _ in w['joints']:
                users[joint].add(i)
        self.pieces = []        # (way, line, joint id at start, joint id at end)
        self.joint_at = {}
        for i, w in enumerate(self.ways):
            line = LineString(w['pts'])
            cuts = [(at, j) for j, at in w['joints'] if len(users[j]) > 1 or at in (0, 1)]
            for (a, ja), (b, jb) in zip(cuts, cuts[1:]):
                part = substring(line, a, b, normalized=True)
                if part.length < 0.3:
                    continue
                self.pieces.append((w, part, ja, jb))
                self.joint_at.setdefault(ja, part.coords[0])
                self.joint_at.setdefault(jb, part.coords[-1])

    # -- paved areas ------------------------------------------------------------------------------

    def _areas(self, data):
        areas = defaultdict(list)
        widest = defaultdict(list)
        for w, line, ja, jb in self.pieces:
            s = spec(w)
            if not s:
                continue
            width, surface = s
            areas[surface].append(line.buffer(width / 2, cap_style='flat', join_style='round'))
            for joint in (ja, jb):
                widest[joint].append((width, surface))
        order = ['asphalt', 'pavers', 'gravel', 'dirt']
        for joint, found in widest.items():
            if len(found) > 1:
                # The best surface reaches across the junction.
                surface = min((f[1] for f in found), key=order.index)
                width = max(f[0] for f in found if f[1] == surface)
                areas[surface].append(Point(self.joint_at[joint]).buffer(width / 2))
        parking = [Polygon(a['pts']) for a in data['infra'] if a['cls'] == 'parking' and a['shape'] == 'poly']
        areas['pavers'] += parking
        for w, line, *_ in self.pieces:
            if w['sub'] == 'parking_aisle':
                areas['pavers'].append(line.buffer(7.6, cap_style='flat'))
        for name, pts, surface in PLAZAS:
            areas[surface].append(Polygon(pts))
        built = unary_union([Polygon(b['poly']).buffer(0) for b in data['buildings']])
        taken = Polygon()
        self.areas = {}
        for surface in order:
            joined = unary_union(areas[surface])
            if surface in ('asphalt', 'gravel'):
                joined = joined.buffer(3.2).buffer(-3.2)     # rounded junction corners
            joined = joined.difference(taken).difference(built)
            self.areas[surface] = joined.intersection(VILLAGE.buffer(60)).buffer(0)
            taken = unary_union([taken, joined])
        self.driven = unary_union([self.areas['asphalt'], self.areas['pavers'], self.areas['gravel']])
        self.built = built

    def _sidewalks(self):
        """Paver sidewalks as pieces with a direction, so the paving runs along the street."""
        strips = []
        for w, line, *_ in self.pieces:
            if w['cls'] in ('footway', 'cycleway', 'pedestrian') and w['sub'] != 'crosswalk':
                paved = any(s[0] in ('paving_stones', 'paved', 'asphalt') for s in w['surface'])
                if paved or w['sub'] == 'sidewalk':
                    strips.append((line, 1.05))
        paved_paths = unary_union([a.buffer(r, cap_style='round') for a, r in strips])
        for w, line, *_ in self.pieces:
            for side, gap, width, *span in EXTRA_SIDEWALKS.get(w['name'], []):
                if w['cls'] not in DRIVABLE or line.length < 6:
                    continue
                if span:
                    line = substring(line, *span, normalized=True)
                off = spec(w)[0] / 2 + gap + width / 2
                strip = line.offset_curve(side * -off)       # shapely: positive is left
                for part in shapely.get_parts(strip):
                    if part.length > 4 and part.intersection(paved_paths).length < part.length * 0.4:
                        strips.append((part, width / 2))
        roads = unary_union([self.areas['asphalt'], self.areas['gravel']])
        walk = unary_union([a.buffer(r, cap_style='round', join_style='mitre') for a, r in strips])
        # Close the slivers between a sidewalk and the kerb it follows.
        near = unary_union([walk, self.areas['asphalt']]).buffer(0.75).buffer(-0.75)
        walk = near.difference(roads.buffer(0.02)).intersection(walk.buffer(1.6)).difference(self.built.buffer(0.05))
        walk = unary_union([g for g in shapely.get_parts(walk) if g.area > 2.0]).buffer(0)
        self.areas['pavers'] = self.areas['pavers'].difference(walk).buffer(0)
        self.walk = walk
        self.walk_pieces = []
        rest = walk
        for line, r in strips:
            coords = list(line.simplify(0.4).coords)
            for a, b in zip(coords, coords[1:]):
                seg = LineString([a, b])
                piece = rest.intersection(seg.buffer(r + 1.7, cap_style='round'))
                if piece.is_empty:
                    continue
                self.walk_pieces.append((piece, math.atan2(b[1] - a[1], b[0] - a[0])))
                rest = rest.difference(piece)
        shapely.prepare(walk)
        edge = self.areas['asphalt'].boundary.intersection(walk.buffer(0.35))
        self.kerbs = [g for g in shapely.get_parts(linemerge(edge) if edge.geom_type != 'LineString' else edge)
                      if g.geom_type == 'LineString' and g.length > 0.8]

    # -- markings ---------------------------------------------------------------------------------

    def _markings(self):
        white, red = [], []
        frame = self.ground.frame
        main = frame.line
        # The same road goes by another name in Jeszkowice.
        west = RoadFrame(self.line_of('Jelczańska'))
        self.priority = unary_union([main, west.line])
        named = [(w, line) for w, line, *_ in self.pieces if w['cls'] in DRIVABLE]
        lines = [line for _, line in named]
        tree = shapely.STRtree(lines)
        asphalt = self.areas['asphalt']

        zebra_at = []
        for x, z in self.crossings:
            i = tree.nearest(Point(x, z))
            way, line = named[i]
            width, surface = spec(way)
            if surface != 'asphalt' or line.distance(Point(x, z)) > 2.2 or way['cls'] == 'residential' and width < 5:
                continue
            s = line.project(Point(x, z))
            p, q = line.interpolate(max(0, s - 1)), line.interpolate(min(line.length, s + 1))
            n = math.hypot(q.x - p.x, q.y - p.y)
            ux, uz = (q.x - p.x) / n, (q.y - p.y) / n
            zebra_at.append((way['name'], x, z, math.atan2(uz, ux), width))
            count = int(width // 1.0)
            for k in range(count):
                c = (k - (count - 1) / 2) * 1.0
                white.append(_bar(x - uz * c, z + ux * c, ux, uz, 4.0, 0.5))
        self.zebras = zebra_at

        # Junction mouths and crossings interrupt the centre line.
        gaps = [Point(x, z).buffer(5.0) for _, x, z, *_ in zebra_at]
        for joint, at in self.joint_at.items():
            if self.priority.distance(Point(at)) < 1 and any(
                    w['cls'] in DRIVABLE and w['name'] not in MAIN_ROAD and at in (line.coords[0], line.coords[-1])
                    for w, line, *_ in self.pieces):
                gaps.append(Point(at).buffer(6.5))
        gaps = unary_union(gaps)

        def along(start, stop, offset, width, road=frame):
            band = road.band(start, stop, offset - width / 2, offset + width / 2, step=3.0)
            white.append(band.difference(gaps))

        stop = main.project(Point(X1 - MARGIN, main.interpolate(2600).y)) + 40
        for road, name, start, end, solid in ((frame, 'Wrocławska', 1.0, stop, [(500, 900)]),
                                              (west, 'Jelczańska', west.line.project(Point(X0 + MARGIN, -612)), west.line.length - 1, [])):
            at = [road.line.project(Point(x, z)) for street, x, z, *_ in zebra_at if street == name]
            solid = solid + [(s - 22, s + 22) for s in at]
            s = start
            while s < end:
                if not any(a < s + 1.5 < b for a, b in solid):
                    along(s, s + 3.0, 0, 0.13, road)
                s += 7.5
            for a, b in solid:
                double = b - a > 100
                for off in ((-0.14, 0.14) if double else (0,)):
                    along(a, min(b, end), off, 0.13, road)
        east = main.project(Point(330, 262))
        for off in (-3.3, 3.3):
            along(east, stop, off, 0.13)
        along(560, 880, -3.3, 0.13)
        along(560, 880, 3.3, 0.13)
        for w, line in named:
            if w['name'] == 'Wojska Polskiego' and line.length > 12:
                s = 7.0
                while s < line.length - 8:
                    white.append(substring(line, s, s + 2.4).buffer(0.06, cap_style='flat').difference(gaps))
                    s += 7.2
        # Give-way teeth where side streets meet the main road.
        for w in self.ways:
            if w['cls'] not in DRIVABLE or w['name'] in MAIN_ROAD or spec(w)[1] != 'asphalt':
                continue
            line = LineString(w['pts'])
            for end in (0, 1):
                tip = Point(line.coords[-end])
                if self.priority.distance(tip) > 0.5 or line.length < 12:
                    continue
                p = line.interpolate(4.3 if end == 0 else line.length - 4.3)
                q = line.interpolate(5.3 if end == 0 else line.length - 5.3)
                ux, uz = q.x - p.x, q.y - p.y       # away from the main road
                n = math.hypot(ux, uz)
                ux, uz = ux / n, uz / n
                half = spec(w)[0] / 2 - 0.3
                # Traffic towards the main road keeps right.
                c = 0.35
                while c < half:
                    white.append(_tooth(p.x + uz * c, p.y - ux * c, ux, uz))
                    c += 0.75
        # Red and white rumble strip before the railway underpass, seen on Street View.
        for k in range(5):
            s = 566 + k * 2.2
            (red if k % 2 == 0 else white).append(frame.band(s, s + 1.1, -3.2, 3.2, step=0.6))
        self.white = unary_union([m for m in white if not m.is_empty]).intersection(asphalt)
        self.red = unary_union(red).intersection(asphalt)

    # -- driving graph ----------------------------------------------------------------------------

    def _graph(self):
        nodes, edges, seen = {}, [], {}

        def node(key, x, z):
            nodes.setdefault(key, (round(x, 2), round(z, 2)))
            return key

        for n, (w, line, ja, jb) in enumerate(self.pieces):
            loop = w['cls'] == 'service' and (w['name'] or in_service(line))
            if w['cls'] not in DRIVABLE and not loop:
                continue
            inside = line.intersection(VILLAGE)
            for part in shapely.get_parts(inside):
                if part.geom_type != 'LineString' or part.length < 1:
                    continue
                pts = list(part.simplify(0.7).coords)
                keys = []
                for k, p in enumerate(pts):
                    if k == 0 and part.distance(Point(line.coords[0])) < 0.01:
                        keys.append(node(ja, *p))
                    elif k == len(pts) - 1 and part.distance(Point(line.coords[-1])) < 0.01:
                        keys.append(node(jb, *p))
                    else:
                        keys.append(node(f'{n}.{k}', *p))
                width, surface = spec(w)
                for a, b, p, q in zip(keys, keys[1:], pts, pts[1:]):
                    if a == b or math.dist(p, q) < 0.5 or seen.get(frozenset((a, b))):
                        continue
                    seen[frozenset((a, b))] = True
                    edges.append({'from': a, 'to': b, 'name': w['name'], 'cls': w['cls'], 'width': width,
                                  'surface': surface, 'speed': SPEEDS[w['cls']]})
        # Keep the part of the network that hangs together.
        links = defaultdict(set)
        for e in edges:
            links[e['from']].add(e['to'])
            links[e['to']].add(e['from'])
        best, left = set(), set(links)
        while left:
            todo, group = [left.pop()], set()
            while todo:
                k = todo.pop()
                group.add(k)
                fresh = links[k] & left
                left -= fresh
                todo += fresh
            best = max(best, group, key=len)
        self.edges = [e for e in edges if e['from'] in best]
        order = {k: i for i, k in enumerate(k for k in nodes if k in best)}
        self.nodes = [nodes[k] for k in order]
        for e in self.edges:
            e['from'], e['to'] = order[e['from']], order[e['to']]


# Service roads that belong to the driving graph: supermarket, flats, school and station yards.
SERVICE_ZONES = [box(395, 160, 460, 245), box(325, 0, 420, 100), box(-480, -185, -340, -115), box(500, -120, 560, 20)]


def in_service(line):
    mid = line.interpolate(0.5, normalized=True)
    return line.length > 12 and any(zone.contains(mid) for zone in SERVICE_ZONES)


# Paved yards seen on satellite and Street View that OpenStreetMap does not hold.
PLAZAS = [
    ('station forecourt', [(-345, -186), (-150, -190), (-150, -180), (-300, -172), (-345, -160)], 'pavers'),
    ('church square', [(338, 172), (352, 128), (392, 128), (398, 166), (372, 176)], 'pavers'),
    ('traffic triangle', [(98, 189), (117, 187), (106, 214)], 'pavers'),
    ('mouth of Główna', [(-1391.9, -533.0), (-1391.3, -531.2), (-1390.3, -529.0), (-1389.0, -526.8), (-1387.5, -525.1), (-1385.6, -523.8), (-1382.6, -522.6), (-1380, -519), (-1394, -519), (-1396, -530)], 'asphalt'),
    ('kindergarten car park', [(-552, -62), (-512, -47), (-500, 4), (-520, 10), (-528, -28), (-556, -40)], 'pavers'),
]


def _bar(x, z, ux, uz, length, width):
    a, b = ux * length / 2, uz * length / 2
    c, d = -uz * width / 2, ux * width / 2
    return Polygon([(x - a - c, z - b - d), (x + a - c, z + b - d), (x + a + c, z + b + d), (x - a + c, z - b + d)])


def _tooth(x, z, ux, uz):
    return Polygon([(x - uz * 0.25, z + ux * 0.25), (x + uz * 0.25, z - ux * 0.25), (x + ux * 0.6, z + uz * 0.6)])


__all__ = ['Streets', 'STREETS', 'spec', 'hash_unit', 'VILLAGE', 'DRIVABLE', 'MultiLineString']
