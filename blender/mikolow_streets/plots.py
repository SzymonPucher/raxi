"""Gardens: divides the land beside a street among its houses, and gives each its fence, drive and plants.

The map knows the houses but not the plots, so every spot goes to the closest house. What stands in the
description of a house decides the rest:

    fence     style of the front fence (see fences.py), or 'none' for an open forecourt
    sides     style of the fences to the neighbours
    drive     look of the drive, 'Pavers:9a958c'; path the same for the path to the door
    carport   colour of the posts of a carport over the drive
    yard      look of the ground in front of the house if it is not a lawn
    row       plants in a row behind the front fence: 'thuja:1.1:0.9' (kind, metres apart, size)
    border    how densely shrubs and flowers grow along the fences, 0 to 1
    drive_to  where the drive ends, for a drive that leads past the house
    ground    outline of the garden, for a house far back from the street whose ground would go to the neighbours opposite
    patches   parts of the garden that are paved: [('Pavers:a9a396', outline), ...]
    plants    'spruce@1.2 fruit*3 bush*4': what else grows in the garden, with size and number
"""
import math
import random

import numpy as np
import shapely
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import linemerge, nearest_points, substring, unary_union

def lines_in(geometry):
    if geometry.is_empty:
        return []
    parts = [g for g in shapely.get_parts(geometry) if g.geom_type == 'LineString']
    if not parts:
        return []
    merged = linemerge(parts) if len(parts) > 1 else parts[0]
    return [g for g in shapely.get_parts(merged) if g.length > 0.05]


def corners_cut(line, turn=40, least=4.0):
    """Cuts a line where it turns a street corner, so that each street gets its own front."""
    points, out, start = list(line.coords), [], 0
    for k in range(1, len(points) - 1):
        (ax, az), (bx, bz), (cx, cz) = points[k - 1:k + 2]
        a, b = math.atan2(bz - az, bx - ax), math.atan2(cz - bz, cx - bx)
        bend = abs((b - a + math.pi) % (2 * math.pi) - math.pi)
        if bend > math.radians(turn) and LineString(points[start:k + 1]).length > least and LineString(points[k:]).length > least:
            out.append(LineString(points[start:k + 1]))
            start = k
    return [*out, LineString(points[start:])]


def outward(line, house):
    """The direction square to a line that leads away from a house."""
    (ax, az), (bx, bz) = line.coords[0], line.coords[-1]
    n = max(1e-6, math.dist((ax, az), (bx, bz)))
    nx, nz = -(bz - az) / n, (bx - ax) / n
    middle = line.interpolate(0.5, normalized=True)
    return (nx, nz) if (middle.x - house.x) * nx + (middle.y - house.z) * nz > 0 else (-nx, -nz)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def outline_owner(owners):
    """Divides the plane among shapes: the area that is closer to one of them than to any other."""
    points, who = {}, []
    for k, shape in enumerate(owners):
        ring = shape.exterior
        for s in np.arange(0, ring.length, 1.25):
            p = ring.interpolate(s)
            points.setdefault((round(p.x, 2), round(p.y, 2)), k)
    who = list(points.values())
    cells = shapely.get_parts(shapely.voronoi_polygons(MultiPoint(list(points))))
    tree = shapely.STRtree([Point(p) for p in points])
    mine = [[] for _ in owners]
    for cell in cells:
        hit = tree.query(cell, predicate='contains')
        if len(hit):
            mine[who[hit[0]]].append(cell)
    return [unary_union(c).buffer(0.01) if c else Polygon() for c in mine]


class Plot:
    def __init__(self, house, shape):
        self.house, self.shape = house, shape
        self.fronts, self.sides, self.gates = [], [], []
        self.drive = self.path = self.front = None
        self.lane = None          # the middle of the drive, from the gate to the garage
        self.fenced = False
        self.outbuildings = []


def divide(scene, houses, area, corridor, reach=22.0):
    """Plots for all houses. `corridor` is the street between the front fences, `area` limits how far gardens reach."""
    homes = [h for h in houses if h.spec.get('plot', h.poly.area > 58 and h.floors >= 1.3 or 'fence' in h.spec)]
    others = [h for h in houses if h not in homes]
    # Terraces are divided along their party walls, whichever half of a house stands forward.
    cells = outline_owner([h.poly.minimum_rotated_rectangle.buffer(-0.2) if h.steps else h.poly for h in homes])
    edge = corridor.boundary
    shapely.prepare(edge)
    plots = []
    known = {h.id: Polygon(h.spec['ground']).buffer(0) for h in homes if 'ground' in h.spec}
    for h, cell in zip(homes, cells):
        shape = known.get(h.id) or cell.intersection(h.poly.buffer(h.spec.get('reach', reach), join_style='mitre')).difference(unary_union(list(known.values())))
        shape = shape.intersection(area).difference(corridor)
        shape = max((g for g in shapely.get_parts(shape) if g.geom_type == 'Polygon'), key=lambda g: g.intersection(h.poly).area + g.area * 1e-3, default=None)
        if shape is None or shape.area < h.poly.area + 20:
            continue
        shape = shape.simplify(0.5).buffer(0)
        if shape.geom_type != 'Polygon':
            continue
        plot = Plot(h, shape)
        strip = edge.intersection(shape.buffer(1)).buffer(0.7)
        ring = shape.exterior
        plot.fronts = [part for g in lines_in(ring.intersection(strip)) if g.length > 1.5 for part in corners_cut(g.simplify(0.35))]
        plot.sides = [g.simplify(0.4) for g in lines_in(ring.difference(strip)) if g.length > 1.5]
        plots.append(plot)
    tree = shapely.STRtree([p.shape for p in plots]) if plots else None
    for h in others:
        if tree is not None:
            hits = tree.query(h.poly.centroid, predicate='intersects')
            if len(hits):
                plots[hits[0]].outbuildings.append(h)
    return plots


def access(scene, plot, streets):
    """Finds where the drive and the garden path cross the front line."""
    h, land = plot.house, scene.land
    rng = random.Random('access' + h.id)
    if not plot.fronts:
        return
    # The front line is the one towards the street the house looks at.
    d = h.facing
    front = max(plot.fronts, key=lambda g: min(g.length, 14) * (0.35 + max(0, dot(outward(g, h), d))))
    plot.front = front
    want = facing = None
    garages = [w for w in h.walls if w.main and any(c in 'gG' for c in ''.join(h.pattern(w)[:1]))]
    if 'drive_to' in h.spec:
        want, width = h.spec['drive_to'], h.spec.get('drive_wide', 3.0)
    elif garages:
        w = garages[0]
        row = h.pattern(w)[0]
        i = next(k for k, c in enumerate(row) if c in 'gG')
        s = (i + 0.5) * w.length / len(row)
        x, _, z = w.at(s, 0, 0.2)
        want, facing = (x, z), (w.nx, w.nz)
        width = 3.0 if row[i] == 'g' else 5.2
    elif h.steps:          # a garage that became a room still has its drive
        w = h.steps[0]
        x, _, z = w.at(w.length / 2, 0, 0.2)
        want, facing, width = (x, z), (w.nx, w.nz), 3.0
    else:
        sheds = [o for o in plot.outbuildings if o.poly.area > 14]
        if sheds:
            o = min(sheds, key=lambda q: q.poly.distance(front))
            q = nearest_points(o.poly, front)[0]
            want, facing, width = (q.x, q.y), None, 3.0
    if h.spec.get('drive') != 'none' and (want or h.spec.get('drive')):
        if want is None:          # beside the house, on the side with more room
            best = None
            for s in np.arange(2.0, max(2.1, front.length - 2.0), 1.0):
                p = front.interpolate(s)
                gap = h.poly.distance(LineString([(p.x, p.y), (p.x - d[0] * 9, p.y - d[1] * 9)]))
                score = min(gap, 3.0) - 0.02 * abs(s - front.length / 2)
                if best is None or score > best[0]:
                    best = (score, p)
            if best is None:
                return
            p = best[1]
            want, facing, width = (p.x - d[0] * 8.5, p.y - d[1] * 8.5), None, 3.0
        out = facing or d
        cast = LineString([want, (want[0] + out[0] * 40, want[1] + out[1] * 40)])
        hit = cast.intersection(front)
        p = nearest_points(hit, Point(want))[0] if not hit.is_empty else front.interpolate(front.project(Point(want)))
        s = min(max(front.project(p), width / 2 + 0.3), front.length - width / 2 - 0.3) if front.length > width + 0.8 else front.length / 2
        p = front.interpolate(s)
        road, _, away = land.nearest_road(p.x, p.y)
        inner = LineString([(p.x, p.y), want])
        plot.drive = LineString([(p.x - away[0] * 7, p.y - away[1] * 7), (p.x, p.y), want]).buffer(width / 2, cap_style='flat', join_style='mitre', mitre_limit=2)
        plot.lane = inner
        plot.gates.append((s - width / 2, s + width / 2, 'drive'))
    doors = [w for w in h.walls if w.main and any(c in 'dD' for c in ''.join(h.pattern(w)[:1]))]
    if doors and h.spec.get('path') != 'none':
        w = doors[0]
        row = h.pattern(w)[0]
        i = next(k for k, c in enumerate(row) if c in 'dD')
        x, _, z = w.at((i + 0.5) * w.length / len(row), 0, 1.6)
        door = Point(x, z)
        s = front.project(door)
        q = front.interpolate(s)
        if q.distance(door) < 26 and not LineString([(q.x, q.y), (x, z)]).crosses(h.poly.buffer(-0.3)):
            taken = plot.gates[0] if plot.gates else (-9, -9, '')
            if taken[0] - 0.9 < s < taken[1] + 0.9:
                plot.path = LineString([door, front.interpolate(min(max((taken[0] + taken[1]) / 2, 0), front.length))]).buffer(0.6, cap_style='flat')
            else:
                s = min(max(s, 0.8), front.length - 0.8)
                q = front.interpolate(s)
                _, _, away = land.nearest_road(q.x, q.y)
                plot.path = LineString([(x, z), (q.x, q.y), (q.x - away[0] * 6, q.y - away[1] * 6)]).buffer(0.6, cap_style='flat', join_style='mitre', mitre_limit=2)
                plot.gates.append((s - 0.6, s + 0.6, 'path'))
    plot.gates.sort()


SIDES = ['panel=Mesh:4c6a52 high=1.2 post=Plain:4c6a52 step=2.5', 'panel=Diamond:7d8480 high=1.25 post=Concrete:a8a59c step=2.6 wide=0.1',
         'panel=Mesh:4a4f53 high=1.2 post=Plain:4a4f53 step=2.5']


def furnish(scene, plots, corridor, side_styles=SIDES, defaults=None):
    """Fences, paving and plants of all plots."""
    done = []          # side fences that already stand, so that neighbours share one
    paved = []
    for plot in plots:
        h, spec, rng = plot.house, plot.house.spec, random.Random('plot' + plot.house.id)
        ground = scene.model(f'{h.name} garden', 'ground')
        built = scene.taken.near(plot.shape)
        solid = unary_union([o.poly.buffer(0.02) for o in [h, *plot.outbuildings]])
        lawn = plot.shape.difference(solid)
        inside = plot.shape.union(corridor.intersection(plot.shape.buffer(9)))
        for shape, text in ((plot.drive, spec.get('drive', 'Pavers:9c978e')), (plot.path, spec.get('path', 'Pavers:a8a297'))):
            if shape is None or text in ('none', ''):
                continue
            shape = shape.intersection(inside).difference(solid).difference(scene.land.street_area.buffer(-0.35))
            shape = shape.difference(unary_union(paved)) if paved else shape
            if not shape.is_empty:
                scene.pave(ground, shape, text, 0.045)
                paved.append(shape)
                scene.taken.add(shape)
                lawn = lawn.difference(shape)
        for text, outline in spec.get('patches', ()):
            part = lawn.intersection(Polygon(outline))
            scene.pave(ground, part, text, 0.04)
            scene.taken.add(part)
            lawn = lawn.difference(part)
        yard = spec.get('yard')
        if yard:
            part = lawn.intersection(before(h, spec.get('yard_wide', 40)))
            scene.pave(ground, part, yard, 0.04)
            scene.taken.add(part)
            lawn = lawn.difference(part)
        if spec.get('lawn'):
            scene.pave(ground, lawn, spec['lawn'], 0.03)
        else:          # every garden has its own green, close to that of the ground around it
            tone = rng.uniform(0.95, 1.07), 1.0, rng.uniform(0.94, 1.02)
            scene.pave(ground, lawn, 'Grass:ffffff', 0.03, lambda x, z, tone=tone: tuple(c * t for c, t in zip(scene.land.turf(x, z), tone)))
        fences = scene.model(f'{h.name} fence')
        style = spec.get('fence', (defaults or (lambda _: 'none'))(h))
        aside = spec.get('fence_side', style)
        plot.fenced = bool(style) and style != 'none'
        if plot.front is not None and style and style != 'none':
            front(scene, plot, fences, style, rng)
        for line in plot.sides:
            strip = line.buffer(0.7, cap_style='flat')
            free = line.difference(unary_union([s for s in done if s.intersects(line)] + [o.buffer(0.3) for o in built]))
            if not plot.fenced and h.steps:          # an open forecourt has no fence towards the neighbours either
                free = free.difference(before(h, 40, 2.0))
            for g in lines_in(free):
                if g.length > 2.0:
                    text = spec.get('sides') or side_styles[rng.randrange(len(side_styles))]
                    if text != 'none':
                        scene.fence(fences, g, text, h.id)
                    done.append(strip)
        for line in plot.fronts:
            if line is not plot.front and aside and aside != 'none':
                for part in lines_in(line.difference(h.poly.buffer(spec['fence_clear'])) if 'fence_clear' in spec else line):
                    if part.length > 1.5:
                        scene.fence(fences, part, hedge_inside(aside, part, plot.shape), h.id)
        if spec.get('carport') and plot.lane is not None and plot.lane.length > 5.4:
            scene.carport(plot.lane, spec['carport'])
    for plot in plots:
        plant(scene, plot)
    for plot in plots:
        border(scene, plot)


def before(h, wide, start=0.0):
    """The ground in front of a house, from `start` metres before its middle, `wide` metres to either side."""
    d = h.facing
    return Polygon([(h.x + d[0] * a - d[1] * b, h.z + d[1] * a + d[0] * b) for a, b in ((start, -wide), (60, -wide), (60, wide), (start, wide))])


def garden_left(line, shape):
    """Whether the garden lies on the left of its fence, as shapely counts it (south of a line that runs east)."""
    p, q = line.interpolate(0.48, normalized=True), line.interpolate(0.52, normalized=True)
    n = max(1e-6, p.distance(q))
    return shape.contains(Point(p.x - (q.y - p.y) / n * 0.8, p.y + (q.x - p.x) / n * 0.8))


def hedge_inside(style, line, shape):
    """A hedge grows behind the fence, on the side of the garden."""
    if 'hedge=' not in style or 'hedge_side=' in style:
        return style
    return style + (' hedge_side=left' if garden_left(line, shape) else ' hedge_side=right')


def front(scene, plot, fences, style, rng):
    """The front fence with its gates."""
    line, at = plot.front, 0.0
    style = hedge_inside(style, line, plot.shape)
    inwards = 78 if garden_left(line, plot.shape) else -78
    for a, b, kind in [*plot.gates, (line.length, line.length, 'end')]:
        a = max(a, at)
        if a - at > 0.4:
            scene.fence(fences, substring(line, at, a), style, plot.house.id)
        if kind != 'end' and b > a + 0.4:
            p, q = line.interpolate(a), line.interpolate(min(b, line.length))
            opened = inwards if kind == 'drive' and rng.random() < plot.house.spec.get('open', 0.3) else 0
            if plot.house.spec.get('gates', True) and scene.walls.free(Point((p.x + q.x) / 2, (p.y + q.y) / 2)):
                scene.fences.gate(fences, (p.x, p.y), (q.x, q.y), style, None, opened)
        at = max(at, b)


def plant(scene, plot):
    """Rows behind the fence, then the garden plants, front garden first."""
    h, spec = plot.house, plot.house.spec
    rng = random.Random('plants' + h.id)
    line = plot.front
    centre = plot.shape.centroid
    if line is not None and spec.get('row'):
        for text in spec['row'].split():
            kind, step, size, *rest = text.split(':')
            step, size = float(step), float(size)
            off = float(rest[0]) if rest else 0.9
            s = step / 2
            while s < line.length:
                p, q = line.interpolate(max(0, s - 0.3)), line.interpolate(min(line.length, s + 0.3))
                n = max(1e-6, p.distance(q))
                nx, nz = -(q.y - p.y) / n, (q.x - p.x) / n
                if (centre.x - p.x) * nx + (centre.y - p.y) * nz < 0:
                    nx, nz = -nx, -nz
                scene.plant(kind, (p.x + q.x) / 2 + nx * off, (p.y + q.y) / 2 + nz * off, size, 0.15, spacing=0.1, tall=spec.get('row_tall', 1.0))
                s += step * rng.uniform(0.92, 1.08)
    wanted = []
    for text in spec.get('plants', default_garden(rng, plot)).split():
        kind, _, count = text.partition('*')
        wanted += [kind] * int(count or 1)
    x0, z0, x1, z1 = plot.shape.bounds
    inner = plot.shape.buffer(-0.7)
    shapely.prepare(inner)
    d = h.facing
    for k, kind in enumerate(wanted):
        kind, _, size = kind.partition('@')
        size = float(size or 1)
        in_front = kind in ('roses', 'flowers', 'ball', 'cone', 'shrub', 'thuja', 'spruce', 'fir', 'column', 'bush') and k % 5 != 4
        for _ in range(26):
            x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
            if not inner.contains(Point(x, z)):
                continue
            ahead = (x - h.x) * d[0] + (z - h.z) * d[1]
            if in_front != (ahead > 1) and rng.random() < 0.8:
                continue
            tint = None
            if kind in ('roses', 'flowers'):
                tint = rng.choice(BLOOMS[:7])
            if scene.plant(kind, x, z, size * rng.uniform(0.8, 1.2), {'spruce': 2.2, 'maple': 3.0, 'fruit': 1.6}.get(kind, 0.7), tint):
                break


FRONT_BORDER = ['shrub'] * 4 + ['roses'] * 3 + ['bush'] * 2 + ['flowers', 'ball', 'cone']
SIDE_BORDER = ['shrub'] * 3 + ['bush'] * 4 + ['thuja'] * 2 + ['thicket', 'roses']
BLOOMS = ['e06a86', 'f0c8d2', 'e8e4da', 'd24a4a', 'e8b23c', 'b884c8', 'f2a0b4', 'd8d4ec']


def border(scene, plot):
    """Shrubs, flowers and small conifers along the inside of the fences."""
    spec = plot.house.spec
    share = spec.get('border', (0.3 if spec.get('row') or spec.get('yard') else 0.7) if plot.fenced else 0)
    rng = random.Random('border' + plot.house.id)
    inner = plot.shape.buffer(-0.6)
    if not share or inner.is_empty:
        return
    shapely.prepare(inner)
    for lines, kinds, chance in ((plot.fronts, FRONT_BORDER, share), (plot.sides, SIDE_BORDER, share * 0.35)):
        for line in lines:
            s = rng.uniform(0.6, 2.0)
            while s < line.length:
                p, q = line.interpolate(max(0, s - 0.3)), line.interpolate(min(line.length, s + 0.3))
                n = max(1e-6, p.distance(q))
                off = rng.uniform(0.8, 1.5)
                x, z = (p.x + q.x) / 2 - (q.y - p.y) / n * off, (p.y + q.y) / 2 + (q.x - p.x) / n * off
                if not inner.contains(Point(x, z)):
                    x, z = (p.x + q.x) - x, (p.y + q.y) - z
                kind = rng.choice(kinds)
                if rng.random() < chance and inner.contains(Point(x, z)):
                    scene.plant(kind, x, z, rng.uniform(0.75, 1.2), 0.25, rng.choice(BLOOMS) if kind in ('roses', 'flowers') else None, spacing=0.5)
                s += rng.uniform(1.0, 2.4)


def default_garden(rng, plot):
    room = plot.shape.area - plot.house.poly.area
    out = [f'fruit*{min(5, int(room / 170))}', f'bush*{rng.randint(1, 3)}', f'roses*{rng.randint(1, 3)}', f'shrub*{rng.randint(1, 3)}']
    if rng.random() < 0.5:
        out.append(f'thuja*{rng.randint(1, 4)}')
    if room > 350 and rng.random() < 0.45:
        out.append(rng.choice(['spruce', 'fir', 'birch']))
    return ' '.join(w for w in out if not w.endswith('*0'))
