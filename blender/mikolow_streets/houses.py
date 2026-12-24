"""Builds a house from its outline on the map and a short description of how it looks.

A description is a dictionary; everything has a default. The most telling part are the facades. Each is
written floor by floor from the ground up, one letter per opening, spread evenly over the wall:

    front='dgw/bww'      ground floor: door, garage, window; upper floor: balcony, two windows

    w window   n narrow window   s small window   t three-part window   W wide window   r low, wide window
    a tall old window   b balcony door with balcony   f balcony door with railing   l loggia
    d door   D wide door   g garage   G double garage   h shop window   H shop door   z stair window
    S strip of workshop windows   . nothing

Pictures and colours are written together: 'Brick:8f5440'.
"""
import math
import random

import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from mesh import Model, linear, mix, scale, unit
from pictures import WORDS

STOREY = 2.8
OPENINGS = {          # width, height, height of the sill above the floor
    'w': (1.5, 1.45, 0.88), 'n': (0.9, 1.45, 0.88), 's': (0.7, 0.8, 1.5), 't': (2.2, 1.45, 0.88), 'W': (2.7, 1.5, 0.85), 'r': (2.0, 0.72, 1.5),
    'a': (1.05, 1.75, 0.8), 'b': (2.1, 2.25, 0.06), 'f': (1.5, 2.25, 0.06), 'l': (2.1, 2.25, 0.06), 'd': (1.0, 2.1, 0.0),
    'D': (1.6, 2.2, 0.0), 'g': (2.5, 2.1, 0.0), 'G': (4.6, 2.15, 0.0), 'h': (2.4, 2.1, 0.35), 'H': (1.3, 2.3, 0.0),
    'z': (0.8, 2.0, 0.5), 'S': (3.4, 1.3, 1.5),
}
PICTURES = {          # window family: pictures for one, two and three wings and for the balcony door
    'W': (('WinW1',), ('WinW2', 'WinW2', 'WinW2b'), ('WinW3',), 'WinWd', ('WinT',)),
    'B': (('WinB1',), ('WinB2', 'WinB2b', 'WinB2'), ('WinB3',), 'WinBd', ('WinTb',)),
    'A': (('WinA2',), ('WinA2', 'WinA2', 'WinA3'), ('WinA3',), 'WinAd', ('WinA2',)),
}
DOORS = {'wood': 'DoorWood', 'white': 'DoorWhite', 'dark': 'DoorDark', 'block': 'DoorBlock', 'steel': 'Steel'}


def look(text):
    """'Brick:8f5440' -> picture and colour; a colour on its own means plaster."""
    picture, _, colour = text.rpartition(':')
    return picture or 'Plaster', colour


class Wall:
    """An outer wall seen from outside: s runs from left to right, y is the height."""

    def __init__(self, a, b):
        n = math.dist(a, b)
        self.a, self.b, self.length = b, a, n         # outlines run from right to left when seen from outside
        self.rx, self.rz = (a[0] - b[0]) / n, (a[1] - b[1]) / n
        self.nx, self.nz = (b[1] - a[1]) / n, -(b[0] - a[0]) / n

    def at(self, s, y, out=0.0):
        return self.a[0] + self.rx * s + self.nx * out, y, self.a[1] + self.rz * s + self.nz * out

    def pane(self, m, s0, y0, s1, y1, out, repeat=1.0):
        m.pane(self.at(s0, y0, out), self.at(s1, y0, out), self.at(s1, y1, out), self.at(s0, y1, out), repeat)

    def plate(self, m, s0, y0, s1, y1, out, shades=None):
        m.quad(self.at(s0, y0, out), self.at(s1, y0, out), self.at(s1, y1, out), self.at(s0, y1, out), None, shades)

    def block(self, m, s0, y0, s1, y1, out0, out1, skip=''):
        """A block on the wall between two distances from it; `skip` as in Model.box, b being the wall side."""
        p = self.at
        if 'f' not in skip:
            m.quad(p(s0, y0, out1), p(s1, y0, out1), p(s1, y1, out1), p(s0, y1, out1))
        if 'l' not in skip:
            m.quad(p(s0, y0, out0), p(s0, y0, out1), p(s0, y1, out1), p(s0, y1, out0))
        if 'r' not in skip:
            m.quad(p(s1, y0, out1), p(s1, y0, out0), p(s1, y1, out0), p(s1, y1, out1))
        if 'u' not in skip:
            m.quad(p(s0, y1, out1), p(s1, y1, out1), p(s1, y1, out0), p(s0, y1, out0))
        if 'd' not in skip:
            m.quad(p(s0, y0, out0), p(s1, y0, out0), p(s1, y0, out1), p(s0, y0, out1))


class Frame:
    """The building's own axes: u along the ridge, v across it."""

    def __init__(self, poly, across=False):
        box = poly.minimum_rotated_rectangle
        ring = list(box.exterior.coords)
        e0, e1 = (ring[1][0] - ring[0][0], ring[1][1] - ring[0][1]), (ring[2][0] - ring[1][0], ring[2][1] - ring[1][1])
        e = e0 if (math.hypot(*e0) >= math.hypot(*e1)) != across else e1
        n = math.hypot(*e)
        self.cx, self.cz = box.centroid.x, box.centroid.y
        self.ux, self.uz = e[0] / n, e[1] / n

    def local(self, x, z):
        dx, dz = x - self.cx, z - self.cz
        return dx * self.ux + dz * self.uz, -dx * self.uz + dz * self.ux

    def world(self, u, v):
        return self.cx + u * self.ux - v * self.uz, self.cz + u * self.uz + v * self.ux

    def polygon(self, poly):
        return Polygon([self.local(x, z) for x, z in poly.exterior.coords])


class Roof:
    """Roof planes over the main body of a house, as a height above every point of the plan."""

    def __init__(self, kind, frame, rect, eaves, pitch, fall):
        self.kind, self.frame, self.rect, self.eaves, self.tan = kind, frame, rect, eaves, math.tan(math.radians(pitch))
        u0, v0, u1, v1 = rect
        self.mid, self.half, self.fall = (v0 + v1) / 2, (v1 - v0) / 2, fall

    def top(self, x, z):
        """Height at which a wall at this point meets the roof."""
        if self.kind in ('gable', 'mono'):
            u, v = self.frame.local(x, z)
            u0, v0, u1, v1 = self.rect
            if not (u0 - 0.6 <= u <= u1 + 0.6 and v0 - 0.6 <= v <= v1 + 0.6):
                return self.eaves
            if self.kind == 'gable':
                return self.eaves + max(0.0, self.half - abs(v - self.mid)) * self.tan
            return self.eaves + max(0.0, min(v1 - v0, (v - v0) if self.fall < 0 else (v1 - v))) * self.tan
        return self.eaves

    @property
    def peak(self):
        if self.kind == 'gable' or self.kind == 'hip':
            return self.eaves + self.half * self.tan
        if self.kind == 'mono':
            return self.eaves + 2 * self.half * self.tan
        return self.eaves


class House:
    """One building with everything that is fixed to it."""

    def __init__(self, source, spec, land, street_dir=None):
        self.id, self.spec, self.land = source['id'], spec, land
        poly = shapely.geometry.polygon.orient(Polygon(source['poly']).buffer(0).simplify(0.22))
        self.poly = poly if poly.geom_type == 'Polygon' else max(shapely.get_parts(poly), key=lambda p: p.area)
        self.rng = random.Random('house' + self.id)
        self.name = spec.get('name', self.id)
        c = self.poly.centroid
        self.x, self.z = c.x, c.y
        self.floors = spec.get('floors') or source.get('floors') or 2
        self.storey = spec.get('storey', STOREY)
        self.walls, self.rows = [], {}
        self.holes = []          # windows and doors: (wall, from, to, sill, top)
        ring = list(self.poly.exterior.coords)
        for a, b in zip(ring, ring[1:]):
            if math.dist(a, b) > 0.15:
                self.walls.append(Wall(a, b))
        self._sides(street_dir)
        self._levels()

    # -- layout -------------------------------------------------------------------------------------

    def _sides(self, street_dir):
        """Finds out which walls look at the street. `face` in the description overrules it (0 north, 90 east)."""
        if 'face' in self.spec:
            a = math.radians(self.spec['face'])
            d = (math.sin(a), -math.cos(a))
        elif street_dir:
            d = street_dir
        else:
            _, _, away = self.land.nearest_road(self.x, self.z)
            d = (-away[0], -away[1])
        total = {}
        for w in self.walls:          # the direction that most of the walls on that side share
            k = w.nx * d[0] + w.nz * d[1]
            if k > 0.6:
                key = (round(w.nx, 1), round(w.nz, 1))
                total[key] = total.get(key, 0) + w.length * k ** 4
        if total:
            key = max(total, key=total.get)
            best = max((w for w in self.walls if (round(w.nx, 1), round(w.nz, 1)) == key), key=lambda w: w.length)
            d = (best.nx, best.nz)
        self.facing = d
        for w in self.walls:
            along, aside = w.nx * d[0] + w.nz * d[1], w.nx * -d[1] + w.nz * d[0]
            w.side = 'front' if along > 0.7 else 'back' if along < -0.7 else 'left' if aside < 0 else 'right'
        for side in ('front', 'back', 'left', 'right'):
            mine = [w for w in self.walls if w.side == side]
            for w in mine:
                w.main = w.length == max(v.length for v in mine)
        # A stepped front: its walls from the one that stands furthest forward to the one furthest back.
        self.steps = []
        if 'fronts' in self.spec:
            self.steps = sorted((w for w in self.walls if w.side == 'front' and w.length > 1.6), key=lambda w: -(w.a[0] * d[0] + w.a[1] * d[1]))
            for w in self.steps:
                w.main = True

    def _levels(self):
        spec, ground = self.spec, self.land.height
        edge = [ground(x, z) for x, z in self.poly.segmentize(4.0).exterior.coords]
        front = [w for w in self.walls if w.side == 'front'] or self.walls
        w = max(front, key=lambda q: q.length)
        self.low, high = min(edge), max(edge)
        door = ground(*w.at(w.length / 2, 0, 0.5)[::2])
        self.rise = spec.get('plinth', 0.5)
        self.level = spec.get('level') or max(door + self.rise, high - 0.7 if high - self.low < 2.5 else door + self.rise)          # `level` fixes it to a height of the world
        whole = math.floor(self.floors + 0.01)
        self.whole = whole
        eaves = self.level + whole * self.storey + spec.get('knee', 0.9 if self.floors - whole > 0.2 else 0.12)
        kind = spec.get('roof', 'flat')
        shape = 'gable' if kind == 'gable' else 'hip' if kind == 'hip' else 'mono' if kind == 'mono' else 'flat'
        frame = Frame(self.poly, spec.get('axis') == 'across')
        local = frame.polygon(self.poly)
        self.rest = None
        rect = local.bounds
        if shape != 'flat' and local.area / ((rect[2] - rect[0]) * (rect[3] - rect[1])) < 0.86:
            rect = largest_rectangle(local)
            left = local.difference(shapely.box(*rect).buffer(0.1)).buffer(-0.2).buffer(0.2, join_style='mitre')
            self.rest = left if left.area > 1.5 else None
        fall = 1
        if shape == 'mono':
            want = {'front': 1, 'back': -1}.get(spec.get('fall', 'back'))
            d = self.facing
            if want is None:
                d = (-d[1], d[0]) if spec['fall'] == 'right' else (d[1], -d[0])
                want = 1
            # The slope runs down along v; turn the frame until v points the wanted way.
            across = abs(-frame.uz * d[0] + frame.ux * d[1])
            if across < 0.7:
                frame = Frame(self.poly, spec.get('axis') != 'across')
                local = frame.polygon(self.poly)
                rect = local.bounds
                self.rest = None
            fall = 1 if (-frame.uz * d[0] + frame.ux * d[1]) * want > 0 else -1
        pitch = spec.get('pitch', {'gable': 38, 'hip': 28, 'mono': 7}.get(shape, 0))
        self.roof = Roof(shape, frame, rect, eaves, pitch, fall)
        self.top = self.roof.peak

    # -- drawing ------------------------------------------------------------------------------------

    def build(self, others):
        """`others(x, z)` gives the roof height of a neighbouring building that covers a point, or None."""
        self.m = m = Model(self.name)
        self.others = others
        spec = self.spec
        self.wall_look = look(spec.get('wall', 'e4ded0'))
        self._walls()
        for w in self.walls:
            self._facade(w)
        getattr(self, '_roof_' + self.roof.kind)()
        self._chimneys()
        for extra in spec.get('extras', []):
            extra(self)
        return m

    def paint(self, text, turn=False):
        self.m.paint(*look(text), turn=turn)

    def _walls(self):
        """Walls from below the ground up to the roof, in bands: plinth, ground floor, the rest."""
        m, spec, y0 = self.m, self.spec, self.level
        plinth = spec.get('plinth_look', 'Concrete:' + mix(self.wall_look[1], '77736c', 0.75))
        main = f'{self.wall_look[0]}:{self.wall_look[1]}'
        bands = [(y0 - 0.02, plinth)]
        if 'ground_floor' in spec:
            bands.append((y0 + self.storey - 0.1, spec['ground_floor']))
        for low, high, text in spec.get('bands', []):
            if y0 + low > bands[-1][0] + 0.01:
                bands.append((y0 + low, main))
            bands.append((y0 + high, text))
        bands.append((1e6, main))
        for w in self.walls:
            if w.side in spec.get('skip_walls', ()):
                continue
            tops = [(0.0, self.roof.top(*w.at(0, 0, -0.05)[::2])), (w.length, self.roof.top(*w.at(w.length, 0, -0.05)[::2]))]
            if self.roof.kind == 'gable':
                v0, v1 = (self.roof.frame.local(*w.at(s, 0)[::2])[1] - self.roof.mid for s in (0, w.length))
                if v0 * v1 < 0:
                    s = w.length * v0 / (v0 - v1)
                    tops.insert(1, (s, self.roof.top(*w.at(s, 0, -0.05)[::2])))
            foot = min(self.land.height(*w.at(s, 0)[::2]) for s in (0, w.length / 2, w.length)) - 0.35
            side = spec.get(w.side + '_wall')
            last = foot
            for top, text in bands:
                if side and top > 1e5:
                    text = side
                m.paint(*look(text))
                if top <= last + 0.01:
                    continue
                if top < 1e5 and top < min(t for _, t in tops):
                    dark = 0.80 if last == foot else 0.93
                    w.plate(m, 0, last, w.length, top, 0, [dark, dark, 1, 1])
                    last = top
                else:
                    shape = [w.at(0, last), w.at(w.length, last)] + [w.at(s, y) for s, y in reversed(tops)]
                    m.face(shape, None, [0.88, 0.88] + [0.98] * len(tops))
                    break
        self._corner_strips()
        self._stripes()

    def _stripes(self):
        """Sections of another colour over the whole height: stripes=('5b5e63', 3.2, 6.4) gives look, width and distance."""
        if 'stripes' not in self.spec:
            return
        text, wide, every = self.spec['stripes']
        self.paint(text)
        for w in self.walls:
            if w.length < every * 0.7 or w.side not in self.spec.get('striped', ('front', 'back', 'left', 'right')):
                continue
            count = max(1, round(w.length / every))
            top = min(self.roof.top(*w.at(s, 0, -0.05)[::2]) for s in (0, w.length)) - 0.02
            for k in range(count):
                s = (k + 0.5) * w.length / count
                w.plate(self.m, max(0, s - wide / 2), self.level, min(w.length, s + wide / 2), top, 0.02)

    def _corner_strips(self):
        """Pale quoins, pilasters or downpipes at the corners of the main walls."""
        text = self.spec.get('corners')
        if text:
            self.paint(text)
            for w in self.walls:
                if w.length > 3:
                    top = min(self.roof.top(*w.at(s, 0, -0.05)[::2]) for s in (0, w.length)) - 0.05
                    for s in (0.0, w.length - 0.45):
                        w.plate(self.m, s, self.level, s + 0.45, top, 0.025)

    def pattern(self, w):
        """The openings of a wall, floor by floor. Asked for twice, by the garden and by the wall, so it is remembered."""
        if id(w) not in self.rows:
            self.rows[id(w)] = self._pattern(w)
        return self.rows[id(w)]

    def _pattern(self, w):
        spec, rng = self.spec, self.rng
        if w in self.steps:
            k = self.steps.index(w)
            return spec['fronts'][k].split('/') if k < len(spec['fronts']) else []
        rows = spec['openings'](w) if 'openings' in spec else None          # a function that knows better than one line per side
        if rows is not None:
            return rows.split('/')
        given = spec.get(w.side, spec.get('side') if w.side in ('left', 'right') else None)
        if given is not None and w.main:
            return given.split('/')
        small = self.poly.area < 45 or self.floors < 1.2 and self.poly.area < 60
        n = max(0, round((w.length - 0.6) / (3.0 if w.side in ('front', 'back') else 3.7)))
        if n == 0 or small and w.side != 'front':
            return []
        rows = []
        for f in range(self.whole):
            row = ['w' if rng.random() < (0.95 if w.side in ('front', 'back') else 0.68) else rng.choice('.n') for _ in range(n)]
            if f == 0 and w.side == 'front' and w.main and n > 1:
                row[rng.randrange(n)] = 'd'
            if f == 0 and w.side == 'back' and w.main and n > 1 and self.floors <= 2:
                row[rng.randrange(n)] = 'b'
            rows.append(''.join(row))
        return rows

    def _facade(self, w):
        rows = self.pattern(w)
        if self.roof.kind == 'gable' and w.length > 4 and w.side in ('left', 'right', 'front', 'back') and len(rows) == self.whole:
            peak = max(self.roof.top(*w.at(s, 0, -0.05)[::2]) for s in (w.length / 2, 0.1, w.length - 0.1))
            room = peak - self.level - self.whole * self.storey
            if room > 2.7:
                rows = rows + ['ww' if room > 4.2 and w.length > 8 else 'w']
        for f, row in enumerate(rows):
            if not row:
                continue
            cell = w.length / len(row)
            i = 0
            while i < len(row):
                kind, span = row[i], 1
                while kind in 'bl' and i + span < len(row) and row[i + span] == kind:
                    span += 1
                middle = (i + span / 2) * cell
                if kind != '.':
                    self._opening(w, f, kind, middle, cell, span, len(rows))
                i += span

    def _opening(self, w, floor, kind, s, cell, span, rows):
        m, spec = self.m, self.spec
        width, height, sill = OPENINGS[kind]
        width = min(spec.get('window_width', {}).get(kind, width), cell - 0.25)
        if width < 0.45:
            return
        base = self.level + floor * self.storey
        if kind in 'gGDdH' and floor == 0:
            ground = self.land.height(*w.at(s, 0, 0.3)[::2])
            if kind in 'gG' or spec.get('door_low'):
                base = ground + 0.03
        y0, y1 = base + sill, base + sill + height
        roof = min(self.roof.top(*w.at(q, 0, -0.05)[::2]) for q in (s - width / 2, s + width / 2))
        if y1 > roof - 0.08:
            if floor and y0 + 0.9 < roof - 0.1 and kind in 'wnst':
                y1 = roof - 0.12
            else:
                return
        x, _, z = w.at(s, 0, 0.9)
        cover = self.others(x, z)
        if cover is not None and cover > y0 + 0.4:
            return
        s0, s1 = s - width / 2, s + width / 2
        family = PICTURES[spec.get('win', 'W')]
        trim, out = spec.get('trim'), 0.035
        if kind in 'gG':
            self._garage(w, kind, s0, s1, y0, y1)
            return
        arch = spec.get('arches') if kind in 'wnahHdD' and floor in spec.get('arch_floors', range(9)) else None
        if arch and y1 + 0.5 < roof:
            y1 = self._arch(w, s, width, y1, arch)
        self.holes.append((w, s0, s1, y0, y1))
        if kind in 'dDH':
            self._door(w, kind, s, width, y0, y1 - y0, floor)
            return
        if kind in 'bfl':
            self._balcony(w, kind, s, width, y0, y1, cell, span, floor, family)
            return
        if trim:
            m.paint('Plain', trim)
            w.plate(m, s0 - 0.13, y0 - 0.13, s1 + 0.13, y1 + 0.15, 0.02)
        if kind == 'h':
            picture = 'Shop'
        elif kind == 'S':
            picture = 'Strip'
        elif kind == 'a':
            picture = family[4][0]
        elif kind in 'nsz':
            picture = family[0][0]
        elif kind in 'tWr':
            picture = family[2][0]
        else:
            picture = self.rng.choice(family[1])
        shade = 1.0
        m.paint(picture, scale('ffffff', shade))
        if kind == 'z' and spec.get('win', 'W') == 'W':
            m.paint('WinA2', 'ffffff')
        w.pane(m, s0, y0, s1, y1, out)
        if kind in 'wntaWr' and spec.get('sill', True):
            with m.seen('near'):
                m.paint('Plain', spec.get('sill', 'c9c7c1'))
                w.block(m, s0 - 0.08, y0 - 0.06, s1 + 0.08, y0, 0.0, 0.14, 'dblr')
        head = spec.get('heads')
        if head and kind in 'wna':
            self.paint(head)
            w.plate(m, s0 - 0.16, y1 + 0.01, s1 + 0.16, y1 + 0.24, 0.03)

    def _arch(self, w, s, width, top, text):
        """A curved lintel of bricks. It hides the upper corners of the opening, which has to reach up to the height returned."""
        half, rise = width / 2 + 0.12, min(0.36, 0.12 + width * 0.1)
        with self.m.seen('mid'):
            self.paint(text)
            rim = [(s + half * t, top - 0.1 + rise * (1 - t * t)) for t in (-1, -0.62, -0.22, 0.22, 0.62, 1)]
            for (a, y), (b, z) in zip(rim, rim[1:]):
                self.m.quad(w.at(a, y, 0.05), w.at(b, z, 0.05), w.at(b, z + 0.32, 0.05), w.at(a, y + 0.32, 0.05))
        return top + rise - 0.1

    def _garage(self, w, kind, s0, s1, y0, y1):
        spec, m = self.spec, self.m
        m.paint('GarageBoards' if spec.get('garage_boards') else 'Garage', self._doubled(spec.get('garage', '8a8d8f')))
        doors = 2 if kind == 'G' and not spec.get('garage_wide') else 1
        for k in range(doors):
            a, b = s0 + (s1 - s0) * k / doors, s0 + (s1 - s0) * (k + 1) / doors
            w.pane(m, a + (0.12 if doors > 1 else 0), y0, b - (0.12 if doors > 1 else 0), y1, 0.03)

    @staticmethod
    def _doubled(colour):
        """Pictures that are shown once are not brightened by the game, so a pale grey one needs a lighter colour."""
        return tuple(min(1.0, c * 1.9) for c in linear(colour))

    def _door(self, w, kind, s, width, y0, height, floor):
        spec, m = self.spec, self.m
        picture = 'ShopDoor' if kind == 'H' else DOORS[spec.get('door', 'block' if kind == 'D' else 'wood')]
        if spec.get('trim'):
            m.paint('Plain', spec['trim'])
            w.plate(m, s - width / 2 - 0.13, y0, s + width / 2 + 0.13, y0 + height + 0.13, 0.02)
        m.paint(picture, 'ffffff')
        w.pane(m, s - width / 2, y0, s + width / 2, y0 + height, 0.035)
        if floor:
            return
        x, _, z = w.at(s, 0, 1.2)
        ground = self.land.height(x, z)
        climb = y0 - ground
        if climb > 0.1 and spec.get('steps') != 'none':
            self._steps(w, s, width + 0.7, y0, climb)
        roof = spec.get('canopy', '8b8d8e')
        if roof:
            self.paint(roof if ':' in roof else 'Plain:' + roof)
            wide, deep, y = width / 2 + 0.55, spec.get('canopy_depth', 1.1), y0 + height + 0.3
            if y + 0.3 < self.roof.top(*w.at(s, 0, -0.05)[::2]):
                w.block(m, s - wide, y, s + wide, y + 0.12, 0, deep)
                if deep > 1.6:
                    m.paint('Plain', spec.get('posts', 'e8e6e0'))
                    for q in (s - wide + 0.12, s + wide - 0.12):
                        m.tube(w.at(q, ground - 0.1, deep - 0.12), w.at(q, y, deep - 0.12), 0.06, 4)

    def _steps(self, w, s, width, top, climb):
        m = self.m
        count = max(1, math.ceil(climb / 0.17))
        m.paint('Concrete', self.spec.get('steps', 'a9a69f'))
        landing = 1.0
        w.block(m, s - width / 2, top - climb - 0.3, s + width / 2, top - 0.02, 0, landing, 'b')
        if count > 1:
            with m.seen('near'):
                for k in range(1, count):
                    y, out = top - 0.02 - k * climb / count, landing + (k - 1) * 0.29
                    w.block(m, s - width / 2, top - climb - 0.3, s + width / 2, y, out, out + 0.29, 'bd')
                if count > 4:
                    m.paint('Railing', self.spec.get('rail', '4a4d50'))
                    for q in (s - width / 2 + 0.05, s + width / 2 - 0.05):
                        m.pane(w.at(q, top, 0.05), w.at(q, top, landing), w.at(q, top + 0.95, landing), w.at(q, top + 0.95, 0.05), 0.8)

    def _balcony(self, w, kind, s, width, y0, y1, cell, span, floor, family):
        spec, m = self.spec, self.m
        rail, colour = look(spec.get('rail_look', 'Railing:4b4e52'))
        y = y0 - 0.06
        doors = span if span > 1 else 1
        if kind == 'l':          # a recess: dark back wall with the door in it, closed off by the railing
            wide = min(cell * span - 0.3, 3.4 * span)
            m.paint('Plaster', scale(self.wall_look[1], 0.5))
            w.plate(m, s - wide / 2, y, s + wide / 2, y + 2.55, 0.03)
        for k in range(doors):
            q = s + (k - (doors - 1) / 2) * cell
            m.paint(family[3], 'ffffff')
            w.pane(m, q - width / 2, y0, q + width / 2, y1, 0.045)
        if kind == 'f':
            m.paint(rail, colour)
            w.pane(m, s - width / 2 - 0.1, y, s + width / 2 + 0.1, y + 1.0, 0.12, (width + 0.2) / 1.2)
            return
        ground = self.land.height(*w.at(s, 0, 0.6)[::2])
        wide = min(cell * span - 0.2, max(2.7, 3.2 * span)) if kind == 'b' else wide
        if span > 1:
            wide = max(wide, cell * (span - 1) + 2.6)
            wide = min(wide, cell * span + 0.4)
        s0, s1 = max(0.02, s - wide / 2), min(w.length - 0.02, s + wide / 2)
        deep = spec.get('balcony_depth', 1.2) if kind == 'b' else 0.06
        if kind == 'b':
            self.paint(spec.get('slab', 'Concrete:' + mix(self.wall_look[1], 'b5b2ab', 0.6)))
            if y - ground < 1.0:          # a terrace on the ground
                w.block(m, s0, ground - 0.3, s1, y, 0, deep, 'b')
            else:
                w.block(m, s0, y - 0.16, s1, y, 0, deep, 'b')
        if y - ground < 0.5:
            return
        solid = rail not in ('Railing', 'RailingOrnate', 'Slatted', 'Lattice', 'Bars', 'Tubes')
        m.paint(rail, colour)
        high = 1.0
        if solid:
            w.block(m, s0, y + 0.06, s1, y + high, deep - 0.06, deep, 'd')
            if kind == 'b':
                for q in (s0, s1 - 0.06):
                    w.block(m, q, y + 0.06, q + 0.06, y + high, 0, deep, 'dfb')
        else:
            tile = 1.2 if rail.startswith('Railing') else 1.0
            w.pane(m, s0, y, s1, y + high, deep - 0.03, round((s1 - s0) / tile) or 1)
            if kind == 'b':
                for q in (s0 + 0.03, s1 - 0.03):
                    m.pane(w.at(q, y, 0), w.at(q, y, deep - 0.03), w.at(q, y + high, deep - 0.03), w.at(q, y + high, 0), deep / tile)
        if spec.get('flowers') and kind in 'bl':
            m.paint('Blossoms', spec['flowers'])
            w.pane(m, s0 + 0.1, y + high - 0.12, s1 - 0.1, y + high + 0.28, deep + 0.05, (s1 - s0) * 1.4)

    # -- roofs --------------------------------------------------------------------------------------

    def _roof_flat(self):
        """A thin sheet-metal edge, an overhanging slab or a parapet, by `over` and `edge_height`."""
        m, spec, y = self.m, self.spec, self.roof.eaves
        over, deep = spec.get('over', 0.12), spec.get('edge_height', 0.28)
        edge, deck = spec.get('edge', '55504a'), look(spec.get('roof_look', 'Felt:6a6967'))
        rim = self.poly.buffer(over, join_style='mitre', mitre_limit=2.5)
        if spec.get('roof') == 'skirt':          # tiles hung around the edge like the eaves of a pitched roof
            self._skirt(rim, y)
            return
        m.paint('Plain' if ':' not in edge else look(edge)[0], look(edge)[1])
        m.sides(rim, y - 0.04, y + deep)
        if over > 0.15:
            m.paint('Boards' if over > 0.35 else 'Plain', spec.get('soffit', scale(look(edge)[1], 0.8)))
            m.flat(rim.difference(self.poly.buffer(-0.05)), y - 0.04, up=False)
        m.paint(*deck)
        if spec.get('low_slope'):          # a flat roof that falls a little towards the back
            d, reach = self.facing, max(abs((x - self.x) * self.facing[0] + (z - self.z) * self.facing[1]) for x, z in rim.exterior.coords)
            m.flat(rim, lambda x, z: y + deep + 0.02 + spec['low_slope'] * (((x - self.x) * d[0] + (z - self.z) * d[1]) / reach + 1) / 2)
        else:
            m.flat(rim, y + deep)
        if spec.get('raised') and self.steps:
            self._raised(self.steps[0], y, y + spec['raised'], over, deep, edge, deck)
        if self.poly.area > 60 and spec.get('hatch', True):
            c = self.poly.representative_point()
            m.paint('Plain', 'b3b5b5')
            m.place(c.x, y + deep, c.y, math.atan2(self.facing[0], self.facing[1]))
            m.box(-1.6, 0, -1.4, -0.9, 0.35, -0.7)
            m.place()

    def _raised(self, w, y, top, over, deep, edge, deck):
        """The part of the house behind one of its front walls stands a little taller than the rest."""
        m = self.m
        back = [w.at(s, 0, -40)[::2] for s in (w.length, 0)]
        part = self.poly.intersection(Polygon([w.at(0, 0, 1)[::2], w.at(w.length, 0, 1)[::2], *back]))
        part = max(shapely.get_parts(part), key=lambda g: g.area)
        m.paint(*self.wall_look)
        m.sides(part, y - 0.05, top)
        rim = part.buffer(over, join_style='mitre', mitre_limit=2.5)
        m.paint('Plain', look(edge)[1])
        m.sides(rim, top - 0.04, top + deep)
        m.paint(*deck)
        m.flat(rim, top + deep)

    def _skirt(self, rim, y):
        m, spec = self.m, self.spec
        tall = spec.get('skirt_height', 1.0)
        outer = self.poly.buffer(0.55, join_style='mitre', mitre_limit=2.5)
        inner = self.poly.buffer(0.04, join_style='mitre', mitre_limit=2.5)
        for side in spec.get('flush', ()):          # not over the wall of the house next door
            w = main_wall(self, side)
            off = lambda x, z: max(0.0, (x - w.a[0]) * w.nx + (z - w.a[1]) * w.nz - 0.02)
            outer = Polygon([(x - w.nx * off(x, z), z - w.nz * off(x, z)) for x, z in outer.exterior.coords])
        a, b = (list(shapely.geometry.polygon.orient(p).exterior.coords) for p in (outer, inner))
        m.paint(*look(spec.get('roof_look', 'RoofTile:4a3a34')))
        if len(a) == len(b):
            for (p, q), (r, s) in zip(zip(a, a[1:]), zip(b, b[1:])):
                m.quad((q[0], y - tall + 0.2, q[1]), (p[0], y - tall + 0.2, p[1]), (r[0], y + 0.2, r[1]), (s[0], y + 0.2, s[1]))
        m.paint('Boards', spec.get('soffit', '5a463a'))
        m.sides(outer, y - tall + 0.06, y - tall + 0.2)
        m.flat(outer.difference(self.poly.buffer(-0.03)), y - tall + 0.06, up=False)
        m.paint('Felt', '615f5d')
        m.flat(inner, y + 0.2)

    def _tiles(self):
        return look(self.spec.get('roof_look', 'RoofTile:7a4234'))

    def _slope(self, corners, thick, out, edges):
        """One roof plane with its underside. `edges` lists the corner pairs that show their thickness and where they look."""
        m = self.m
        m.paint(*self._tiles())
        lift = [(x, y + thick, z) for x, y, z in corners]
        m.towards(lift, (out[0], 1.0, out[1]))
        m.paint('Boards', self.spec.get('soffit', '6d5342'))
        m.towards(corners, (-out[0], -1.0, -out[1]))
        m.paint('Plain', self.spec.get('edge', '5b4a40'))
        for i, j, d in edges:
            m.towards([corners[i], corners[j], lift[j], lift[i]], (d[0], 0, d[1]))

    def _roof_gable(self):
        r, spec, f = self.roof, self.spec, self.roof.frame
        u0, v0, u1, v1 = r.rect
        over, end, thick = spec.get('over', 0.55), spec.get('over_end', 0.4), 0.16
        a0, a1, low, ridge = u0 - end, u1 + end, r.eaves - over * r.tan, r.peak

        def at(u, v, y):
            x, z = f.world(u, v)
            return x, y, z
        for side, eave in ((-1, v0 - over), (1, v1 + over)):
            out = (-f.uz * side, f.ux * side)
            along = (f.ux, f.uz)
            self._slope([at(a0, eave, low), at(a1, eave, low), at(a1, r.mid, ridge), at(a0, r.mid, ridge)], thick, out,
                        [(0, 1, out), (1, 2, along), (3, 0, (-along[0], -along[1]))])
            self._gutter(at(a0, eave, low + thick * 0.5), at(a1, eave, low + thick * 0.5), out)
        self._ridge(at(a0, r.mid, ridge + thick), at(a1, r.mid, ridge + thick))
        self._rest_roof()
        self._on_slope()

    def _roof_hip(self):
        r, spec, f = self.roof, self.spec, self.roof.frame
        u0, v0, u1, v1 = r.rect
        over, thick = spec.get('over', 0.6), 0.16
        low, ridge = r.eaves - over * r.tan, r.peak
        a0, a1, b0, b1 = u0 - over, u1 + over, v0 - over, v1 + over
        r0, r1 = u0 + r.half, u1 - r.half
        if r1 <= r0:
            r0 = r1 = (u0 + u1) / 2
            r1 += 0.01

        def at(u, v, y):
            x, z = f.world(u, v)
            return x, y, z
        along = (f.ux, f.uz)
        for side, eave in ((-1, b0), (1, b1)):
            out = (-f.uz * side, f.ux * side)
            self._slope([at(a0, eave, low), at(a1, eave, low), at(r1, r.mid, ridge), at(r0, r.mid, ridge)], thick, out, [(0, 1, out)])
            self._gutter(at(a0, eave, low + thick * 0.5), at(a1, eave, low + thick * 0.5), out)
        for a, top, k in ((a0, r0, -1), (a1, r1, 1)):
            out = (along[0] * k, along[1] * k)
            self._slope([at(a, b0, low), at(a, b1, low), at(top, r.mid, ridge)], thick, out, [(0, 1, out)])
        self._ridge(at(r0, r.mid, ridge + thick), at(r1, r.mid, ridge + thick))
        for a, top in ((a0, r0), (a1, r1)):
            for b in (b0, b1):
                self._ridge(at(a, b, low + thick), at(top, r.mid, ridge + thick))
        self._rest_roof()
        self._on_slope()

    def _roof_mono(self):
        r, spec, f = self.roof, self.spec, self.roof.frame
        u0, v0, u1, v1 = r.rect
        over, end, thick = spec.get('over', 0.6), spec.get('over_end', 0.4), 0.2
        a0, a1, b0, b1 = u0 - end, u1 + end, v0 - over, v1 + over
        low, high = r.eaves - over * r.tan, r.peak + over * r.tan
        y0, y1 = (low, high) if r.fall < 0 else (high, low)

        def at(u, v, y):
            x, z = f.world(u, v)
            return x, y, z
        down = (f.uz * -r.fall, f.ux * r.fall)
        along = (f.ux, f.uz)
        back, front = (f.uz, -f.ux), (-f.uz, f.ux)
        self._slope([at(a0, b0, y0), at(a1, b0, y0), at(a1, b1, y1), at(a0, b1, y1)], thick, (down[0] * 0.1, down[1] * 0.1),
                    [(0, 1, back), (1, 2, along), (2, 3, front), (3, 0, (-along[0], -along[1]))])
        eave = b1 if r.fall > 0 else b0
        self._gutter(at(a0, eave, low + thick * 0.5), at(a1, eave, low + thick * 0.5), down)
        self._rest_roof()

    def _rest_roof(self):
        """Bays and porches that stick out of the main body get a low lid of their own."""
        if self.rest is None:
            return
        self._close_ends()
        m, f, y = self.m, self.roof.frame, self.roof.eaves
        for part in shapely.get_parts(self.rest):
            if part.geom_type != 'Polygon' or part.area < 1.5:
                continue
            world = Polygon([f.world(u, v) for u, v in part.exterior.coords]).buffer(0.2, join_style='mitre')
            m.paint('Plain', self.spec.get('edge', '5b4a40'))
            m.sides(world, y - 0.12, y + 0.1)
            m.paint(*self._tiles())
            m.flat(world, y + 0.1)
            m.paint('Boards', self.spec.get('soffit', '6d5342'))
            m.flat(world, y - 0.12, up=False)

    def _close_ends(self):
        """Closes the main roof above the lid of a wing, where the house has no outer wall."""
        m, r, f = self.m, self.roof, self.roof.frame
        if r.kind not in ('gable', 'mono'):
            return
        u0, v0, u1, v1 = r.rect
        m.paint(*self.wall_look)

        def at(u, v, y):
            x, z = f.world(u, v)
            return x, y, z
        top = r.mid if r.kind == 'gable' else v0 if r.fall > 0 else v1
        for u, k in ((u0 + 0.04, -1), (u1 - 0.04, 1)):
            m.towards([at(u, v0, r.eaves), at(u, v1, r.eaves), at(u, top, r.peak)], (f.ux * k, 0, f.uz * k))
        if r.kind == 'mono':
            v, k = (v0 + 0.04, -1) if r.fall > 0 else (v1 - 0.04, 1)
            m.towards([at(u0, v, r.eaves), at(u1, v, r.eaves), at(u1, v, r.peak), at(u0, v, r.peak)], (-f.uz * k, 0, f.ux * k))

    def _ridge(self, p, q):
        m = self.m
        with m.seen('near'):
            picture, colour = self._tiles()
            m.paint('Plain', scale(colour, 0.85))
            m.tube((p[0], p[1] - 0.03, p[2]), (q[0], q[1] - 0.03, q[2]), 0.11, 5)

    def _gutter(self, p, q, out):
        """A gutter along the eaves and a downpipe at one end."""
        m = self.m
        with m.seen('near'):
            m.paint('Plain', self.spec.get('gutter', '6b5a50'))
            p, q = ((e[0] + out[0] * 0.05, e[1], e[2] + out[1] * 0.05) for e in (p, q))
            m.tube(p, q, 0.065, 4)

    # -- things on the roof -------------------------------------------------------------------------

    def _chimneys(self):
        spec, m, rng, r = self.spec, self.m, self.rng, self.roof
        count = spec.get('chimneys', 0 if self.poly.area < 45 else 1 if self.poly.area < 200 else 2)
        picture, colour = look(spec.get('chimney', rng.choice(['Brick:8e4f3e', 'Plaster:b9b3a8', 'Brick:7a4438'])))
        u0, v0, u1, v1 = r.rect
        for k in range(count):
            u = u0 + (u1 - u0) * ((k + 0.5) / count + rng.uniform(-0.14, 0.14))
            v = r.mid + rng.choice([-1, 1]) * (r.half * 0.35 if r.kind == 'flat' else 0.7)
            x, z = r.frame.world(u, v)
            if not self.poly.contains(Point(x, z)):
                c = self.poly.representative_point()
                x, z = c.x, c.y
            base = self._height(x, z) - 0.7
            top = max(base + 1.5, (r.peak if r.kind in ('gable', 'hip') else self._height(x, z)) + rng.uniform(0.7, 1.1))
            m.place(x, 0, z, -math.atan2(r.frame.uz, r.frame.ux))
            m.paint(picture, colour)
            wide = rng.uniform(0.35, 0.6)
            m.box(-wide, base, -0.24, wide, top, 0.24)
            with m.seen('near'):
                m.paint('Concrete', '9b9a95')
                m.box(-wide - 0.06, top, -0.3, wide + 0.06, top + 0.09, 0.3)
            m.place()

    def _height(self, x, z):
        """Top of the roof above a point."""
        r = self.roof
        u, v = r.frame.local(x, z)
        if r.kind == 'gable':
            return r.eaves + (r.half - abs(v - r.mid)) * r.tan + 0.16
        if r.kind == 'hip':
            return r.eaves + max(0.0, min(r.half - abs(v - r.mid), u - r.rect[0], r.rect[2] - u)) * r.tan + 0.16
        if r.kind == 'mono':
            return r.top(x, z) + 0.2
        return r.eaves + self.spec.get('edge_height', 0.28)

    def _on_slope(self):
        """Dormers, roof windows and solar panels, written like a facade: roof_front='D.k' (D dormer, k window, p panels)."""
        r = self.roof
        for side in ('front', 'back'):
            row = self.spec.get('roof_' + side)
            if not row:
                continue
            f, d = r.frame, self.facing
            k = -f.uz * d[0] + f.ux * d[1]
            if abs(k) < 0.6:
                continue
            sign = (1 if k > 0 else -1) * (1 if side == 'front' else -1)
            u0, v0, u1, v1 = r.rect
            cell = (u1 - u0) / len(row)
            for i, kind in enumerate(row):
                if kind == '.':
                    continue
                q = i if sign > 0 else len(row) - 1 - i
                self._dormer(u0 + (q + 0.5) * cell, sign, kind, cell)

    def _dormer(self, u, sign, kind, cell):
        r, m, spec = self.roof, self.m, self.spec
        f = r.frame

        def at(du, t, y):          # t runs from the eaves (0) to the ridge (1)
            x, z = f.world(u + du, r.mid + sign * r.half * (1 - t))
            return x, y, z

        def slope(t, lift=0.0):
            return r.eaves + t * r.half * r.tan + 0.16 + lift
        out = (-f.uz * sign, f.ux * sign)
        if kind in 'kp':
            half, t0, t1 = (0.4, 0.42, 0.42 + 1.2 / (r.half / math.cos(math.atan(r.tan)))) if kind == 'k' else (cell / 2 - 0.2, 0.2, 0.86)
            m.paint('WinA2' if kind == 'k' else 'Plain', 'ffffff' if kind == 'k' else '1d2733')
            pts = [at(-half, t0, slope(t0, 0.07)), at(half, t0, slope(t0, 0.07)), at(half, t1, slope(t1, 0.07)), at(-half, t1, slope(t1, 0.07))]
            m.towards(pts, (out[0], 1, out[1]), [(0, 1), (1, 1), (1, 0), (0, 0)])
            return
        half = min(1.0 if kind == 'D' else cell / 2 - 0.3, 2.6)
        face, tall = 0.16, 1.55
        back = min(0.97, face + (tall + 0.12) / (r.half * r.tan) if kind == 'E' else face + tall / (r.half * r.tan))
        y0, y1 = slope(face) - 0.1, slope(face) + tall
        m.paint(*self.wall_look)
        m.towards([at(-half, face, y0), at(half, face, y0), at(half, face, y1), at(-half, face, y1)], (out[0], 0, out[1]))
        for s in (-1, 1):
            m.towards([at(s * half, face, y0), at(s * half, face, y1), at(s * half, back, y1)], (f.ux * s, 0, f.uz * s))
        m.paint(PICTURES[spec.get('win', 'W')][1][0], 'ffffff')
        wide = min(half - 0.15, 1.1) if half < 1.9 else 0.75
        for middle in (0,) if half < 1.9 else (-half * 0.48, half * 0.48):
            pts = [at(middle - wide, face, y0 + 0.25), at(middle + wide, face, y0 + 0.25), at(middle + wide, face, y1 - 0.2), at(middle - wide, face, y1 - 0.2)]
            pts = [(x + out[0] * 0.04, y, z + out[1] * 0.04) for x, y, z in pts]
            m.towards(pts, (out[0], 0, out[1]), [(0, 1), (1, 1), (1, 0), (0, 0)])
        m.paint(*self._tiles())
        reach = 0.3 / r.half
        if kind == 'D':          # a small gable of its own
            top = y1 + half * 0.6
            end = min(0.99, (top - r.eaves - 0.16) / (r.half * r.tan))
            for s in (-1, 1):
                m.towards([at(s * (half + 0.2), face - reach, y1 - 0.1), at(0, face - reach, top + 0.05), at(0, end, top + 0.05), at(s * (half + 0.2), back, y1 - 0.1)], (f.ux * s, 1, f.uz * s))
            m.paint(*self.wall_look)
            m.towards([at(-half, face, y1), at(half, face, y1), at(0, face, top)], (out[0], 0, out[1]))
        else:                    # a wide one under a flat lid
            m.towards([at(-half - 0.2, face - reach, y1), at(half + 0.2, face - reach, y1), at(half + 0.2, back, y1 + 0.12), at(-half - 0.2, back, y1 + 0.12)], (0, 1, 0))
            m.paint('Plain', spec.get('edge', '5b4a40'))
            m.towards([at(-half - 0.2, face - reach, y1 - 0.14), at(half + 0.2, face - reach, y1 - 0.14), at(half + 0.2, face - reach, y1), at(-half - 0.2, face - reach, y1)], (out[0], 0, out[1]))

    # -- collisions ---------------------------------------------------------------------------------

    def outline(self):
        return [[round(x, 2), round(z, 2)] for x, z in list(self.poly.exterior.coords)[:-1]], round(self.low - 0.5, 2), round(max(self.roof.eaves, self.low + 2.2), 2)


def main_wall(h, side):
    return max((w for w in h.walls if w.side == side), key=lambda q: q.length, default=None)


def patch(side, text, start, end, low=0.0, high=None):
    """Part of a wall in another colour, from `start` to `end` as shares of its length; from 0 to 1 it covers all walls of that side."""
    def build(h):
        w = main_wall(h, side)
        for w in [q for q in h.walls if q.side == side] if (start, end) == (0, 1) else [w] if w else []:
            h.paint(text)
            top = min(h.roof.top(*w.at(w.length * q, 0, -0.05)[::2]) for q in (start, end)) - 0.02
            w.plate(h.m, w.length * start, h.level + low, w.length * end, min(top, h.level + high) if high else top, 0.018)
    return build


def lettering(side, word, at=0.5, up=2.75, wide=3.2):
    """A shop sign above the ground floor."""
    def build(h):
        w = main_wall(h, side)
        name, row, count = next((n, k, len(words)) for n, words in WORDS.items() for k, (text, *_) in enumerate(words) if text == word)
        s, y = w.length * at, h.level + up
        h.m.paint(name, 'ffffff')
        h.m.face([w.at(s - wide / 2, y, 0.09), w.at(s + wide / 2, y, 0.09), w.at(s + wide / 2, y + wide / 4, 0.09), w.at(s - wide / 2, y + wide / 4, 0.09)],
                 [(0, (row + 1) / count), (1, (row + 1) / count), (1, row / count), (0, row / count)])
    return build


def dots(side, colours, size=0.55):
    """A mural of coloured discs."""
    def build(h):
        w, rng = main_wall(h, side), random.Random(h.id)
        for k in range(round(w.length * 1.3)):
            r, s, y = size * rng.uniform(0.5, 1.2), rng.uniform(0.8, w.length - 0.8), h.level + rng.uniform(0.5, h.roof.eaves - h.level - 0.9)
            h.m.paint('Plain', rng.choice(colours))
            h.m.face([w.at(s + math.cos(a) * r, y + math.sin(a) * r, 0.02 + k * 0.002) for a in (j * math.pi / 4 for j in range(8))])
    return build


def vents(h):
    """The row of small round holes that airs the flat roof of a terrace house."""
    with h.m.seen('near'):
        h.m.paint('Plain', '4a4744')
        for w in h.steps:
            y = h.roof.eaves - 0.42
            for k in range(round(w.length / 1.3)):
                s = (k + 0.5) * w.length / round(w.length / 1.3)
                w.plate(h.m, s - 0.06, y - 0.06, s + 0.06, y + 0.06, 0.02)


def garage_frame(text):
    """A surround of bricks or tiles around the garage door."""
    def build(h):
        for w in h.steps:
            row = (h.pattern(w) or [''])[0]
            if 'g' in row:
                s, high = (row.index('g') + 0.5) * w.length / len(row), h.level + 2.2
                h.paint(text)
                w.plate(h.m, max(0.02, s - 1.55), h.level - 0.35, min(w.length - 0.02, s + 1.55), high, 0.02)
    return build


def awning(side, start, end, text, up=2.45, deep=1.1):
    """A tiled lean-to roof above the ground floor, from `start` to `end` as shares of the wall."""
    def build(h):
        w, m = main_wall(h, side), h.m
        a, b, y, p = w.length * start, w.length * end, h.level + up, w.at
        h.paint(text)
        m.towards([p(a, y, deep), p(b, y, deep), p(b, y + 0.45, 0.02), p(a, y + 0.45, 0.02)], (w.nx, 1, w.nz))
        m.paint('Plain', '4d3c33')
        w.block(m, a, y - 0.12, b, y, 0.0, deep, 'ub')
    return build


def front_gable(at=0.5, half=1.8, out=0.7, rise=0.9, balcony=None, frame='5a3d2c'):
    """A gabled bay in the middle of a front, with a round-headed window; or, with the colour of its railing given,
    a balcony on posts under the gable."""
    def build(h):
        w, m, r, p = main_wall(h, 'front'), h.m, h.roof, main_wall(h, 'front').at
        s, eaves = w.length * at, r.eaves
        top, ridge = eaves + rise, eaves + rise + half * 0.8
        inner = lambda y: -(y - eaves) / r.tan          # where the roof of the house reaches this height
        face = 0.02 if balcony else out
        foot = eaves - 0.4 if balcony else h.low - 0.3
        h.paint(':'.join(h.wall_look))
        m.towards([p(s - half, foot, face), p(s + half, foot, face), p(s + half, top, face), p(s, ridge, face), p(s - half, top, face)], (w.nx, 0, w.nz))
        for k in (-1, 1):
            q = s + k * half
            m.towards([p(q, foot, face), p(q, eaves, face), p(q, eaves, 0), p(q, foot, 0)], (w.rx * k, 0, w.rz * k))
            m.towards([p(q, eaves, face), p(q, top, face), p(q, top, inner(top)), p(q, eaves, 0)], (w.rx * k, 0, w.rz * k))
        reach, low = max(out, face) + 0.35, top - 0.28
        for k in (-1, 1):
            q = s + k * (half + 0.35)
            m.paint(*h._tiles())
            m.towards([p(q, low, reach), p(s, ridge + 0.06, reach), p(s, ridge + 0.06, inner(ridge)), p(q, low, inner(low))], (w.rx * k, 1, w.rz * k))
            m.paint('Boards', h.spec.get('soffit', '6d5342'))
            m.towards([p(q, low - 0.12, reach), p(s, ridge - 0.06, reach), p(s, ridge - 0.06, 0), p(q, low - 0.12, 0)], (-w.rx * k, -1, -w.rz * k))
            m.paint('Plain', h.spec.get('edge', '5b4a40'))
            m.towards([p(q, low - 0.16, reach), p(s, ridge - 0.1, reach), p(s, ridge + 0.06, reach), p(q, low, reach)], (w.nx, 0, w.nz))
        round_head = lambda size: [p(s + math.cos(a) * size, eaves - 0.1 + max(0.0, math.sin(a)) * size, face) for a in (j * math.pi / 8 for j in range(9))]
        for size, colour, lift in ((half * 0.62, frame, 0.03), (half * 0.55, '2b3138', 0.045)):
            m.paint('Plain', colour)
            m.face([(x + w.nx * lift, y, z + w.nz * lift) for x, y, z in round_head(size)])
        if balcony:
            y = h.level + h.storey
            m.paint('Concrete', 'b9b2a6')
            w.block(m, s - half, y - 0.18, s + half, y, 0, 1.5, 'b')
            m.paint(PICTURES[h.spec.get('win', 'W')][3], 'ffffff')
            w.pane(m, s - 0.95, y + 0.02, s + 0.95, y + 2.1, 0.04)
            m.paint('RailingOrnate', balcony)
            m.pane(p(s - half, y, 1.46), p(s + half, y, 1.46), p(s + half, y + 1.0, 1.46), p(s - half, y + 1.0, 1.46), 3.0)
            for k in (-1, 1):
                m.pane(p(s + k * half, y, 0.05), p(s + k * half, y, 1.46), p(s + k * half, y + 1.0, 1.46), p(s + k * half, y + 1.0, 0.05), 1.2)
                m.paint('Plaster', 'dcd4c4')
                m.tube(p(s + k * (half - 0.2), h.low - 0.2, 1.3), p(s + k * (half - 0.2), y - 0.15, 1.3), 0.13, 6)
                m.paint('RailingOrnate', balcony)
    return build


def section(k, text):
    """One wall of a stepped front in another colour; `k` counts from the wall that stands furthest forward."""
    def build(h):
        w = h.steps[k]
        h.paint(text)
        w.plate(h.m, 0.0, h.low - 0.3, w.length, min(h.roof.top(*w.at(s, 0, -0.05)[::2]) for s in (0, w.length)) - 0.02, 0.018)
    return build


def nearest_wall(h, x, z):
    return min(h.walls, key=lambda w: LineString([w.a, w.b]).distance(Point(x, z)))


def panes(picture, wide, tall, places, sills):
    """Windows in the short walls of a round building: one above the other at every place (x, z), `sills` metres above the ground floor."""
    def build(h):
        h.m.paint(picture, 'ffffff')
        for x, z in places:
            w = nearest_wall(h, x, z)
            for sill in sills:
                w.pane(h.m, w.length / 2 - wide / 2, h.level + sill, w.length / 2 + wide / 2, h.level + sill + tall, 0.035)
    return build


def bay(side, start, end, low, high, out, text, picture='WinB2', count=2):
    """A box that juts out of an upper floor, with windows in its face."""
    def build(h):
        w, m = main_wall(h, side), h.m
        a, b, y0, y1 = w.length * start, w.length * end, h.level + low, h.level + high
        h.paint(text)
        w.block(m, a, y0, b, y1, 0, out, 'b')
        m.paint(picture, 'ffffff')
        for k in range(count):
            s = a + (k + 0.5) * (b - a) / count
            w.pane(m, s - 0.75, y0 + 0.95, s + 0.75, y0 + 2.35, out + 0.03)
    return build


def side_steps(at=0.5, to=1, deep=0.95, rail='1f2124', side='front'):
    """A door high above the ground, reached by steps along the wall: `to` is 1 when they lead down to the right."""
    def build(h):
        w, m = main_wall(h, side), h.m
        s, y = w.length * at, h.level
        ground = h.land.height(*w.at(s, 0, 0.6)[::2])
        count = max(2, math.ceil((y - ground) / 0.18))
        m.paint('Concrete', 'a9a69f')
        w.block(m, s - 0.7, ground - 0.3, s + 0.7, y - 0.02, 0, deep, 'b')
        for k in range(1, count):
            a, b = sorted(s + to * (0.7 + (k - q) * 0.28) for q in (0, 1))
            w.block(m, a, ground - 0.3, b, y - 0.02 - k * (y - ground) / count, 0, deep, 'b' + ('l' if to > 0 else 'r'))
        foot = s + to * (0.7 + (count - 1) * 0.28)
        m.paint('Railing', rail)
        for a, b, ya, yb in ((s - to * 0.7, s + to * 0.7, y, y), (s + to * 0.7, foot, y, ground)):
            p, q, r, t = w.at(a, ya, deep), w.at(b, yb, deep), w.at(b, yb + 0.95, deep), w.at(a, ya + 0.95, deep)
            m.pane(*((p, q, r, t) if to > 0 else (q, p, t, r)), round(abs(b - a) / 1.2) or 1)
    return build


def round_balconies(x, z, floors, radius=1.7, colour='eeeeea'):
    """Half-round balconies with solid parapets, one above the other on the wall nearest to a point."""
    def build(h):
        w, m = nearest_wall(h, x, z), h.m
        s = LineString([w.a, w.b]).project(Point(x, z))
        rim = [(s - math.cos(a) * radius, math.sin(a) * radius) for a in (k * math.pi / 7 for k in range(8))]
        lip = [(s - math.cos(a) * (radius + 0.06), math.sin(a) * (radius + 0.06)) for a in (k * math.pi / 7 for k in range(8))]
        h.paint(colour)
        for f in floors:
            y = h.level + f * h.storey
            m.towards([w.at(a, y, b) for a, b in rim], (0, 1, 0))
            m.towards([w.at(a, y - 0.18, b) for a, b in rim], (0, -1, 0))
            for (a, b), (c, d) in zip(rim, rim[1:]):
                m.quad(w.at(a, y - 0.18, b), w.at(c, y - 0.18, d), w.at(c, y + 0.95, d), w.at(a, y + 0.95, b))
                m.quad(w.at(c, y, d), w.at(a, y, b), w.at(a, y + 0.95, b), w.at(c, y + 0.95, d))
            m.paint('Plain', scale(colour, 0.62))          # the coping
            for (a, b), (c, d), (e, f_), (g, i) in zip(rim, rim[1:], lip, lip[1:]):
                m.quad(w.at(e, y + 0.9, f_), w.at(g, y + 0.9, i), w.at(g, y + 1.0, i), w.at(e, y + 1.0, f_))
                m.quad(w.at(e, y + 1.0, f_), w.at(g, y + 1.0, i), w.at(c, y + 1.0, d), w.at(a, y + 1.0, b))
            m.paint(PICTURES[h.spec.get('win', 'W')][3], 'ffffff')
            w.pane(m, s - 0.75, y + 0.03, s + 0.75, y + 2.15, 0.04)
            h.paint(colour)
    return build


def side_fins(rise=0.55, out=0.45, wide=0.32):
    """The side walls of a flat-roofed house run on above the roof and in front of the facade."""
    def build(h):
        m = h.m
        h.paint(':'.join(h.wall_look))
        w = main_wall(h, 'front')
        top, foot = h.roof.eaves + rise, h.low - 0.3
        depth = max(q.length for q in h.walls if q.side in ('left', 'right'))
        for a in (0.0, w.length - wide):
            w.block(m, a - 0.01, foot, a + wide + 0.01, top, 0, out, 'b')
            w.block(m, a - 0.01, h.roof.eaves - 0.1, a + wide + 0.01, top, -depth, 0, 'fb')
    return build


def windows(side, picture, places):
    """Single windows that follow no floor: (share of the wall, width, height, height of the sill above the ground floor)."""
    def build(h):
        w = main_wall(h, side)
        for share, wide, tall, sill in places:
            s, y = w.length * share, h.level + sill
            h.m.paint('Plain', '3a3230')
            w.plate(h.m, s - wide / 2 - 0.08, y - 0.08, s + wide / 2 + 0.08, y + tall + 0.08, 0.02)
            h.m.paint(picture, 'ffffff')
            w.pane(h.m, s - wide / 2, y, s + wide / 2, y + tall, 0.035)
    return build


def ivy(side, share, tint='5a7a34', low=0.3):
    """Ivy that has climbed the left part of a wall, from `low` metres above the ground floor on. It thins out to the right, leaves
    the windows free, and ends in uneven tufts of leaves."""
    def build(h):
        w, m, rng = main_wall(h, side), h.m, random.Random(f'ivy{h.id}{share}{low}')
        wide, high = w.length * share, h.roof.eaves - 0.15 - h.level
        count = max(2, round(wide / 0.95))
        step, rim = wide / count, []
        for k in range(count):
            t = (k + 0.5) / count
            top = high * (1 - 0.7 * max(0.0, (t - 0.45) / 0.55) ** 1.7) * rng.uniform(0.9, 1.0)
            foot = -0.4 if low < 1 else low + (top - low) * (0.75 * t ** 1.5 + rng.uniform(0, 0.15))
            rim.append((foot, max(top, foot + 0.5)))

        def tuft(s, y, size=1.0):
            m.paint(rng.choice(('FruitLeaves', 'OakLeaves')), mix(tint, 'c8c070', rng.uniform(0, 0.14)))
            m.tuft(w.at(s, h.level + y, rng.uniform(0.11, 0.17)), (w.rx, w.rz), size * rng.uniform(1.05, 1.45), rng.uniform(0, 6.28), rng.uniform(0.9, 1.05))
        for k, (foot, top) in enumerate(rim):
            a, b = k * step + (0.01 if not k else 0.0), (k + 1) * step
            free, low_end = [], foot          # what the windows leave of this column
            for y0, y1 in sorted((y0 - h.level - 0.14, y1 - h.level + 0.14) for q, s0, s1, y0, y1 in h.holes if q is w and s0 + 0.08 < b and s1 - 0.08 > a):
                free.append((low_end, min(y0, top)))
                low_end = max(low_end, y1)
            free.append((low_end, top))
            for y0, y1 in free:
                if y1 - y0 < 0.35:
                    continue
                m.paint('Foliage', tint)
                w.plate(m, a, h.level + y0, b, h.level + y1, 0.09, [0.8, 0.8, 1.04, 1.04])
                for y in (y0, y1):
                    if y > 0.2:
                        tuft((a + b) / 2 + rng.uniform(-0.2, 0.2), y + (0.1 if y == y1 else -0.05), 0.9 if y == y0 else 1.0)
            y, beside = foot + rng.uniform(0.3, 0.6), rim[k + 1] if k + 1 < count else (99, -99)
            while y < top:          # the right edge
                if not beside[0] < y < beside[1] and any(y0 < y < y1 for y0, y1 in free):
                    tuft(b + rng.uniform(-0.05, 0.2), y)
                y += rng.uniform(0.6, 0.85)
    return build


def ribbon_sections(colours=('e9e7e1', '5d6065'), side='front'):
    """A modern block: every step of its front is a section of another colour, with one long opening on each floor,
    half window and half loggia."""
    def build(h):
        d = h.facing
        found = sorted((w for w in h.walls if w.side == side and w.length > 4), key=lambda w: -w.a[0] * d[1] + w.a[1] * d[0])
        for k, w in enumerate(found):
            m, colour, p = h.m, colours[k % len(colours)], w.at
            m.paint('Plaster', colour)
            top = h.roof.eaves + 0.3
            m.face([p(0, h.level - 0.3, 0.02), p(w.length, h.level - 0.3, 0.02), p(w.length, top, 0.02), p(0, top, 0.02)])
            a, middle, b = 0.75, w.length * 0.5, w.length - 0.3
            for f in range(h.whole):
                y = h.level + f * h.storey
                m.paint('Plain', '24272a')
                w.plate(m, a - 0.08, y + 0.92, b, y + 2.42, 0.03)
                m.paint('WinW3', 'ffffff')
                w.pane(m, a, y + 1.0, middle, y + 2.34, 0.045)
                m.paint('Plaster', scale(colour, 1.05))
                w.block(m, middle + 0.12, y + 0.08, b, y + 1.12, 0.0, 0.32, 'b')
    return build


def outer_stairs(side='left', colour='e9e7e1', roof='5a4a40', at=0.5, level=1, flights=(-1, 1), rail='e9e7e1'):
    """Steps along a wall up to doors on the first floor, with a landing, solid balustrades and a small roof on posts."""
    def build(h):
        w = main_wall(h, side)
        if w is None or w.length < 6:
            return
        m, middle, half, deep = h.m, w.length * at, 1.35, 1.35
        y, ground = h.level + level * h.storey, h.land.height(*w.at(w.length * at, 0, 1.0)[::2])
        run = min((y - ground) * 1.45, (w.length - 2 * half) / 2 - 0.1)
        p = w.at
        for q in (middle - 0.62, middle + 0.62):
            m.paint('DoorWhite', 'ffffff')
            w.pane(m, q - 0.5, y, q + 0.5, y + 2.1, 0.05)
        m.paint('Concrete', colour)
        w.block(m, middle - half, y - 0.18, middle + half, y, 0, deep)
        w.block(m, middle - half + 0.1, ground - 0.3, middle + half - 0.1, y - 0.18, deep - 0.25, deep - 0.1, 'udb')
        m.paint('Plaster', rail)
        w.block(m, middle - half, y, middle + half, y + 0.95, deep - 0.1, deep, 'd')
        for d in flights:
            a, b = middle + d * half, middle + d * (half + run)
            foot = h.land.height(*p(b, 0, deep / 2)[::2])
            m.paint('Concrete', mix(colour, '8f8c86', 0.4))
            m.towards([p(a, y, 0), p(b, foot, 0), p(b, foot, deep), p(a, y, deep)], (0, 1, 0))
            m.towards([p(a, y - 0.35, 0), p(b, foot - 0.35, 0), p(b, foot - 0.35, deep), p(a, y - 0.35, deep)], (0, -1, 0))
            m.paint('Plaster', rail)
            for out, turn in ((deep, 1), (deep - 0.1, -1)):
                m.towards([p(a, y - 0.35, out), p(b, foot - 0.35, out), p(b, foot + 0.95, out), p(a, y + 0.95, out)], (w.nx * turn, 0, w.nz * turn))
        m.paint('Plain', roof)
        if y + 2.6 < h.roof.top(*p(middle, 0, -0.05)[::2]):
            w.block(m, middle - half - 0.25, y + 2.45, middle + half + 0.25, y + 2.57, 0, deep + 0.25)
            m.paint('Plain', colour)
            for q in (middle - half + 0.08, middle + half - 0.08):
                m.tube(p(q, y + 0.95, deep - 0.06), p(q, y + 2.45, deep - 0.06), 0.05, 4)
    return build


def largest_rectangle(local):
    """The largest upright rectangle inside an outline that is given in the building's own axes."""
    def steps(values):
        out = []
        for v in sorted(values):
            if not out or v - out[-1] > 0.6:
                out.append(v)
        return out
    ring = list(local.exterior.coords)
    us, vs = steps(p[0] for p in ring), steps(p[1] for p in ring)
    best, found = 0, local.bounds
    whole = local.buffer(0.35)
    for i, u0 in enumerate(us):
        for u1 in us[i + 1:]:
            for j, v0 in enumerate(vs):
                for v1 in vs[j + 1:]:
                    area = (u1 - u0) * (v1 - v0)
                    if area > best and whole.contains(shapely.box(u0, v0, u1, v1)):
                        best, found = area, (u0, v0, u1, v1)
    return found
