"""The small copper car on the drive of ul. Dąbrowskiego 16/3, in full detail.

Its measures were read off Street View pictures taken from two sides. The skin consists of three nets of guide points, made smooth
by splines: the body from the sills to the windows, the bonnet, and the cabin with the roof. Windows, lamps, the black parts and the
gaps between the panels are outlines on that skin: its faces are cut along them, so that every colour ends in a clean line.
The car looks along +z, y is up and x its left. Only the left half is modelled, the right half is its mirror image.
"""
import math
from collections import defaultdict

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

from kit import kit
from mesh import cross, minus, unit

WHEEL, RIM, ARCH = 0.33, 0.235, 0.38          # radius of a wheel, of its rim and of the opening for it
AXLES = (1.13, -1.3)

# The widest outline of the left half from the middle of the nose to the middle of the tail, seen from above: (x, z)
PLAN = [(0, 1.85), (0.28, 1.838), (0.5, 1.785), (0.66, 1.685), (0.775, 1.53), (0.845, 1.34), (0.872, 1.13), (0.862, 0.86), (0.842, 0.55), (0.832, 0.1),
        (0.835, -0.4), (0.852, -0.85), (0.872, -1.25), (0.862, -1.5), (0.8, -1.69), (0.66, -1.79), (0.4, -1.835), (0, -1.85)]
# Upright sections at some of these points, from the lower edge to the windows: (height, how far it is drawn in)
SECTIONS = {
    0: [(0.195, 0.115), (0.235, 0.035), (0.34, 0.012), (0.5, 0.004), (0.655, 0.0), (0.735, 0.012), (0.79, 0.034), (0.845, 0.05)],
    2: [(0.195, 0.115), (0.235, 0.04), (0.34, 0.012), (0.5, 0.0), (0.65, 0.002), (0.74, 0.018), (0.8, 0.045), (0.865, 0.075)],
    4: [(0.2, 0.09), (0.25, 0.03), (0.38, 0.005), (0.54, 0.0), (0.68, 0.006), (0.78, 0.03), (0.86, 0.065), (0.915, 0.115)],
    6: [(0.2, 0.06), (0.28, 0.01), (0.44, 0.0), (0.6, 0.0), (0.74, 0.004), (0.85, 0.02), (0.925, 0.045), (0.975, 0.085)],
    8: [(0.21, 0.07), (0.3, 0.012), (0.44, 0.006), (0.58, 0.004), (0.73, 0.0), (0.87, 0.006), (0.96, 0.022), (1.015, 0.05)],
    10: [(0.21, 0.07), (0.3, 0.01), (0.45, 0.004), (0.6, 0.008), (0.76, 0.008), (0.91, 0.002), (1.01, 0.018), (1.07, 0.05)],
    12: [(0.21, 0.06), (0.3, 0.01), (0.46, 0.0), (0.64, 0.0), (0.82, 0.004), (0.97, 0.03), (1.07, 0.065), (1.135, 0.105)],
    14: [(0.28, 0.08), (0.34, 0.02), (0.46, 0.0), (0.6, 0.0), (0.75, 0.014), (0.89, 0.045), (0.99, 0.08), (1.055, 0.11)],
    17: [(0.29, 0.1), (0.35, 0.03), (0.46, 0.0), (0.58, 0.0), (0.71, 0.02), (0.83, 0.06), (0.93, 0.09), (1.0, 0.11)],
}
# The cabin from the middle of the windscreen to the middle of the rear window: its foot and the edge of the roof above it
CABIN = [((0, 1.045, 0.915), (0, 1.455, 0.235)), ((0.32, 1.038, 0.895), (0.26, 1.452, 0.215)), ((0.56, 1.022, 0.84), (0.43, 1.444, 0.165)), ((0.685, 1.008, 0.775), (0.525, 1.436, 0.11)),
         ((0.752, 1.0, 0.66), (0.572, 1.438, 0.03)), ((0.772, 1.004, 0.5), (0.588, 1.452, -0.08)), ((0.783, 1.03, 0.1), (0.6, 1.47, -0.25)), ((0.785, 1.062, -0.36), (0.602, 1.476, -0.45)),
         ((0.78, 1.092, -0.75), (0.597, 1.469, -0.72)), ((0.768, 1.118, -1.05), (0.587, 1.454, -0.98)), ((0.742, 1.11, -1.33), (0.568, 1.432, -1.2)), ((0.69, 1.075, -1.54), (0.535, 1.416, -1.36)),
         ((0.58, 1.03, -1.67), (0.46, 1.41, -1.455)), ((0.33, 1.0, -1.735), (0.27, 1.412, -1.5)), ((0, 0.99, -1.75), (0, 1.414, -1.515))]
SPINE = [(-1.515, 1.414), (-1.3, 1.452), (-0.9, 1.499), (-0.4, 1.514), (0.0, 1.497), (0.235, 1.455)]          # the middle of the roof: (z, height)
BONNET = [(0.9, 1.05), (1.0, 1.034), (1.2, 0.998), (1.4, 0.957), (1.6, 0.912), (1.8, 0.85)]                 # the middle of the bonnet

# The left headlight runs round the corner into a point and up over the edge of the bonnet. Points of its case, of the white line along
# its upper edge and of the reflector behind the glass, all as (x, y, z)
LAMP = {
    'case': [(0.764, 0.97, 1.183), (0.725, 0.977, 1.185), (0.674, 0.962, 1.299), (0.633, 0.943, 1.401), (0.673, 0.915, 1.477), (0.655, 0.892, 1.54), (0.604, 0.872, 1.621), (0.488, 0.855, 1.709), (0.336, 0.838, 1.768),
             (0.334, 0.834, 1.772), (0.398, 0.802, 1.77), (0.505, 0.749, 1.759), (0.636, 0.745, 1.679), (0.716, 0.744, 1.586), (0.743, 0.791, 1.518), (0.769, 0.833, 1.441), (0.794, 0.873, 1.345), (0.798, 0.927, 1.237)],
    'line': [(0.736, 0.932, 1.361), (0.701, 0.931, 1.402), (0.696, 0.91, 1.454), (0.678, 0.881, 1.525), (0.632, 0.868, 1.6), (0.545, 0.857, 1.678), (0.555, 0.84, 1.684), (0.65, 0.838, 1.61), (0.699, 0.85, 1.537), (0.722, 0.884, 1.459), (0.73, 0.904, 1.417)],
    'dash 1': [(0.531, 0.855, 1.689), (0.496, 0.851, 1.71), (0.505, 0.834, 1.715), (0.54, 0.838, 1.694)], 'dash 2': [(0.481, 0.849, 1.719), (0.444, 0.845, 1.735), (0.452, 0.829, 1.74), (0.489, 0.832, 1.724)],
    'dash 3': [(0.427, 0.844, 1.742), (0.363, 0.838, 1.764), (0.383, 0.823, 1.765), (0.436, 0.827, 1.747)], 'dash 4': [(0.786, 0.934, 1.256), (0.768, 0.932, 1.302), (0.771, 0.921, 1.319), (0.791, 0.922, 1.27)],
    'lens': [(0.741, 0.802, 1.512), (0.716, 0.841, 1.519), (0.695, 0.839, 1.553), (0.655, 0.828, 1.613), (0.565, 0.83, 1.684), (0.609, 0.778, 1.686), (0.69, 0.756, 1.617), (0.714, 0.751, 1.586)],
    'lens 2': [(0.565, 0.782, 1.713), (0.481, 0.798, 1.745), (0.508, 0.764, 1.75), (0.558, 0.757, 1.729)],
}
HANDLES = ((-0.22, 0.934), (-1.0, 1.04))          # (z, height)
COPPER, GLOSS, PLASTIC, GLASS, DARK, GAP, SILVER, WHITE = 'bf806a', '15171b', '1f2124', '3b4b5a', '0d0e10', '120f0e', 'dbe0e4', 'f4f7f8'


def value(line, at):
    """The height at one place of a line through points that are sorted by it."""
    return float(np.interp(at, [p[0] for p in line], [p[1] for p in line]))


def blend(p, q, a, b, t):
    return ((b - t) * p + (t - a) * q) / (b - a)


def spline(points, steps):
    """A smooth curve through points, `steps` pieces between every two. Where it ends in the middle of the car it meets its mirror image without a kink."""
    points = [np.array(p, float) for p in points]
    before, after = (points[k] * (-1, 1, 1) if abs(points[end][0]) < 1e-6 else 2 * points[end] - points[k] for k, end in ((1, 0), (-2, -1)))
    line, out = [before, *points, after], []
    for a, b, c, d in zip(line, line[1:], line[2:], line[3:]):
        k0, k1, k2, k3 = np.cumsum([0.0, *(max(1e-3, math.dist(p, q)) ** 0.5 for p, q in ((a, b), (b, c), (c, d)))])
        for k in range(steps):
            t = k1 + (k2 - k1) * k / steps
            p, q, r = blend(a, b, k0, k1, t), blend(b, c, k1, k2, t), blend(c, d, k2, k3, t)
            out.append(blend(blend(p, q, k0, k2, t), blend(q, r, k1, k3, t), k1, k2, t))
    return [*out, points[-1]]


def net(columns, along, up):
    """Smooths a net of guide points in both directions."""
    rows = [spline(row, along) for row in zip(*columns)]
    return [spline(column, up) for column in zip(*rows)]


def rising(a, b, x):
    """A soft step from 0 at `a` to 1 at `b`."""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def light(p, n):
    """Less light reaches the lower edge of the car and whatever looks down."""
    return (0.45 + 0.55 * rising(0.12, 0.66, p[1])) * (1 - 0.25 * max(0.0, -n[1]))


CREASE = [(-0.95, 0.94), (-0.67, 0.8), (-0.35, 0.69), (0.05, 0.6), (0.37, 0.51), (0.73, 0.4)]          # (z, height)


def fold(z, y):
    """The doors are folded along a line that falls from the rear handle to the front wheel: how far the metal stands out there."""
    away = y - value(CREASE, z)
    return 0.012 * rising(0.72, 0.4, abs(z + 0.15)) * (math.exp(-((away - 0.17) / 0.085) ** 2) - math.exp(-(away / 0.075) ** 2))


def curve(points, steps=3):
    """A soft line through points of a drawing."""
    return [(float(p[0]), float(p[1])) for p in spline([(x + 9.0, y, 0.0) for x, y in points], steps) - np.array((9.0, 0.0, 0.0))]


class Skin:
    """Triangles of the left half with their normals. Each belongs to a part and knows its place on the flat drawing of that part."""

    def __init__(self):
        self.faces = []          # (points, normals, flat, colour, part)

    def sheet(self, grid, flat, colour, part, side_of=None):
        """Adds a net of points, `flat[column][row]` being their places on the drawing. `part` is a name, or a function of column and row.
        Where the skin has a sharp edge, `side_of(corner, cell)` tells the faces on its two sides apart; everywhere else it is smooth."""
        def key(p, corner, cell):
            return (*(round(float(v), 4) + 0.0 for v in p), side_of and side_of(corner, cell))
        around, found = defaultdict(lambda: np.zeros(3)), []
        for c in range(len(grid) - 1):
            for r in range(len(grid[c]) - 1):
                corners = [(c, r), (c + 1, r), (c + 1, r + 1), (c, r + 1)]
                for three in (corners[:3], [corners[0], *corners[2:]]):
                    points = [grid[i][j] for i, j in three]
                    n = np.cross(points[1] - points[0], points[2] - points[0])
                    if np.linalg.norm(n) < 1e-7:
                        continue
                    middle = sum(points) / 3
                    if n @ (middle - (0, 0.62, np.clip(middle[2], -1.2, 1.2))) < 0:          # turned inwards
                        three, points, n = three[::-1], points[::-1], -n
                    keys = [key(p, corner, (c, r)) for p, corner in zip(points, three)]
                    found.append((points, n, [flat[i][j] for i, j in three], part if isinstance(part, str) else part(c, r), keys))
                    for k in keys:
                        around[k] += n
        for points, own, places, name, keys in found:
            normals = [around[k] * (0 if abs(p[0]) < 1e-6 else 1, 1, 1) for k, p in zip(keys, points)]          # square to the middle of the car
            normals = [n if np.linalg.norm(n) > 1e-7 else own for n in normals]
            self.faces.append((np.array(points), np.array([n / np.linalg.norm(n) for n in normals]), np.array(places, float), colour, name))

    def draw(self, shape, colour, part, view=None):
        """Paints what lies inside an outline, and cuts the faces on its edge. Without a colour it makes a hole. The outline is drawn on the
        flat drawing or, with a `view`, as seen from one side."""
        shape = Polygon(shape) if isinstance(shape, (list, tuple)) else shape
        mine = [f for f in self.faces if f[4] in part]
        self.faces = [f for f in self.faces if f[4] not in part]
        flats = [f[2] if view is None else np.array([view(p) for p in f[0]]) for f in mine]
        triangles = shapely.polygons(np.array(flats))
        shapely.prepare(shape)
        for face, flat, touched, within in zip(mine, flats, shapely.intersects(shape, triangles), shapely.covers(shape, triangles)):
            points, normals, places, old, name = face
            if not touched or within:
                if not within or colour:
                    self.faces.append((points, normals, places, colour if within else old, name))
                continue
            for new, weights in split(flat, shape):
                if new and not colour:
                    continue
                n = weights @ normals
                self.faces.append((weights @ points, n / np.linalg.norm(n, axis=1, keepdims=True), weights @ places, colour if new else old, name))

    def put(self, m, colours):
        """Draws both halves. `colours` maps a name to (picture, colour, shade as a function of point and normal)."""
        for points, normals, _, colour, _ in self.faces:
            picture, tint, shade = colours[colour]
            m.paint(picture, tint)
            shades = [shade(p, n) for p, n in zip(points.tolist(), normals.tolist())]
            m.face(points.tolist(), [(0.5, 0.5)] * 3, shades, normals.tolist())
            mirrored = (points * (-1, 1, 1))[::-1].tolist(), (normals * (-1, 1, 1))[::-1].tolist()
            m.face(mirrored[0], [(0.5, 0.5)] * 3, shades[::-1], mirrored[1])


def split(flat, shape):
    """Cuts a triangle along an outline. Gives small triangles as weights of its corners, with True for those inside."""
    whole = Polygon(flat)
    inside = whole.intersection(shape)
    if inside.area < 2e-6 or whole.area - inside.area < 2e-6:
        return [(inside.area > whole.area / 2, np.eye(3))]
    out, frame = [], np.linalg.inv(np.array([[*p, 1.0] for p in flat]))
    for new, pieces in ((True, inside), (False, whole.difference(shape))):
        for piece in shapely.get_parts(pieces):
            if piece.geom_type != 'Polygon' or piece.area < 1e-7:
                continue
            ring = list(piece.exterior.coords)[:-1]
            if len(ring) == 3:
                triangles = [ring]
            else:
                triangles = [list(t.exterior.coords)[:3] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(piece))]
            for t in triangles:
                weights = np.array([[*p, 1.0] for p in t]) @ frame
                out.append((new, weights if np.linalg.det(weights) > 0 else weights[::-1]))
    return out


# -- the skin ------------------------------------------------------------------------------------------


class Body:
    """The lower half: a band round the car. On its drawing the way along the widest outline runs to the right and the height up."""

    def __init__(self, along=3, up=2):
        ends = [(-PLAN[1][0], PLAN[1][1]), *PLAN, (-PLAN[-2][0], PLAN[-2][1])]
        columns, keys = [], sorted(SECTIONS)
        for k, (x, z) in enumerate(PLAN):
            (ax, az), (bx, bz) = ends[k], ends[k + 2]
            n = unit((az - bz, 0.0, bx - ax))
            a, b = max(q for q in keys if q <= k), min(q for q in keys if q >= k)
            t = (k - a) / max(1, b - a)
            section = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(SECTIONS[a], SECTIONS[b])]
            columns.append([(x - n[0] * i, y, z - n[2] * i) for y, i in section])
        outline = spline([(x, 0, z) for x, z in PLAN], along)
        self.way = [0.0]
        for p, q in zip(outline, outline[1:]):
            self.way.append(self.way[-1] + math.dist(p, q))
        self.outline = outline
        self.corner, self.shelf = 3 * along, 4 * up          # the column and the row in which the bumper has a sharp edge
        self.grid = [[self.shaped(p, abs(way - self.way[self.corner])) for p in column] for way, column in zip(self.way, net(columns, along, up))]
        self.flat = [[(s, p[1]) for p in column] for s, column in zip(self.way, self.grid)]

    @staticmethod
    def shaped(p, away):
        """The folds of the doors and the edges of the bumper, which stands out below the headlights. `away` is the distance from its corner."""
        x, y, z = p
        low = rising(0.7, 0.66, y)
        if z > 1.2:
            ahead, corner = 0.045 * low * math.exp(-((x - 0.5) / 0.15) ** 2), 0.014 * low * max(0.0, 1 - away / 0.12)
            return np.array((x + corner * 0.75, y, z + ahead + corner * 0.66))
        return np.array((x + (fold(z, y) if x > 0.7 else 0.0), y, z))

    def side_of(self, corner, cell):
        """Tells the two sides of the bumper's edges apart."""
        (i, j), (c, r) = corner, cell
        across = r < j if j == self.shelf and 5 < i <= self.corner else None
        return across, c < i if i == self.corner and 2 <= j <= self.shelf else None

    def front(self, x):
        """The way to a place of the nose that is x metres from the middle."""
        return float(np.interp(x, [p[0] for p in self.outline[:20]], self.way[:20]))

    def side(self, z):
        """The way to a place on the side, z metres ahead of the middle."""
        return float(np.interp(-z, [-p[2] for p in self.outline], self.way))

    def back(self, x):
        """The way to a place of the tail that is x metres from the middle."""
        return float(np.interp(-x, [-p[0] for p in self.outline[-14:]], self.way[-14:]))

    def at(self, way, y, lift=0.0):
        """The point of the skin at a place of the drawing."""
        k = min(len(self.way) - 2, max(0, int(np.searchsorted(self.way, way)) - 1))
        t = (way - self.way[k]) / (self.way[k + 1] - self.way[k])
        line = [a + (b - a) * t for a, b in zip(self.grid[k], self.grid[k + 1])]
        r = min(len(line) - 2, max(0, int(np.searchsorted([p[1] for p in line], y)) - 1))
        up, ahead = line[r + 1] - line[r], self.grid[k + 1][r] - self.grid[k][r]
        n = np.array(unit(cross(up, ahead)))
        n = n if n @ (line[r] - (0, y, np.clip(line[r][2], -1.2, 1.2))) > 0 else -n
        return tuple(line[r] + up * (y - line[r][1]) / up[1] + n * lift)


def bonnet(body):
    """The lid over the engine, from the upper edge of the body to the middle of the car, with the tops of the wings."""
    last = next(k for k, column in enumerate(body.grid) if column[-1][2] < 0.8)
    grid = []
    for k in range(last + 1):
        edge, a = body.grid[k][-1], k / last
        z = 1.8 - 0.9 * a ** 1.3
        middle = np.array((0.0, value(BONNET, z), z))
        column = []
        for t in (0, 0.05, 0.12, 0.22, 0.34, 0.46, 0.58, 0.72, 0.86, 1):
            p = edge + (middle - edge) * t
            ridge = 0.35 + 0.22 * a
            p[1] += (0.03 * (1 - (1 - t) ** 4) + 0.011 * rising(0, 0.12, t) * math.exp(-((p[0] - ridge) / 0.06) ** 2)) * min(1, 4 * a) * min(1.0, edge[0] / 0.5)
            column.append(p)
        grid.append(column)
    return grid


def cabin(along=3):
    """Windows and roof in one sheet, so that the edge between them is round."""
    foot, edge = spline([p for p, _ in CABIN], along), spline([q for _, q in CABIN], along)
    grid = []
    for p, q in zip(foot, edge):
        side = min(1.0, abs(p[0]) / 0.6)
        column = [p + (q - p) * t + np.array((0.022 * side, 0.012 * (1 - side), 0.0)) * math.sin(math.pi * t) for t in (0, 0.12, 0.3, 0.5, 0.7, 0.88, 1)]
        away = np.array(unit((p[0], 0.0, p[2] - np.clip(p[2], -1.1, 0.3))))
        column[0] = column[0] + away * 0.02 - (0, 0.012, 0)          # under the edge of the body
        z = float(np.clip(q[2], -1.38, 0.1))
        top = np.array((0.0, value(SPINE, z), z))
        for t in (0.07, 0.2, 0.42, 0.7, 1):
            r = q + (top - q) * t
            r[1] = q[1] + (top[1] - q[1]) * (1 - (1 - t) ** 2.4)
            column.append(r)
        grid.append(column)
    return grid


def seen_from_the_side(p):
    return p[2], p[1]


def seen_from_ahead(p):
    return p[0], p[1]


def seen_from_the_corner(p):
    """As seen from a spot 9 m away, ahead of the car on its left: decimetres to the right and up at the headlight."""
    x, y, z = p[0] - 7.83, p[1] - 1.81, p[2] - 4.62
    deep = -x * 0.92 - z * 0.392
    return (x * 0.392 - z * 0.92) / deep * 80, y / deep * 80


def skin():
    """The skin of the left half with everything that is drawn on it."""
    s, body = Skin(), Body()
    front, side, back = body.front, body.side, body.back
    s.sheet(body.grid, body.flat, 'copper', 'body', body.side_of)
    lid = bonnet(body)
    s.sheet(lid, [[(p[2], p[0]) for p in column] for column in lid], 'copper', 'bonnet')
    top = cabin()
    steps = (len(top) - 1) // (len(CABIN) - 1)
    s.sheet(top, [[(p[2], p[1]) for p in column] for column in top], 'gloss', lambda c, r: 'roof' if r > 5 else next(name for name, end in (('screen', 3), ('pillar', 4), ('side', 10), ('tail', 99)) if c < end * steps))

    def ways(points):
        return [(side(z), y) for z, y in points]

    def gap(points, part='body', wide=0.0035):
        s.draw(LineString(points).buffer(wide, cap_style='flat'), 'gap', part)

    # Black plastic along the sills and round the wheels, black paint behind the rear door
    s.draw([*ways([*curve([(-0.6, 0.43), (-0.76, 0.47), (-0.89, 0.56), (-0.965, 0.65), (-1.055, 0.795), (-1.11, 0.906), (-1.2, 1.03), (-1.24, 1.09)]), (-1.27, 1.13), (-1.27, 1.3)]), (body.way[-1] + 1, 1.3), (body.way[-1] + 1, 0.1), (side(-0.9), 0.1)], 'gloss', 'body')
    s.draw(ways([(0.69, 0.1), *curve([(0.695, 0.3), (0.705, 0.45), (0.73, 0.62), (0.79, 0.735), (0.94, 0.815), (1.12, 0.838), (1.26, 0.808), (1.37, 0.74), (1.47, 0.6), (1.52, 0.45), (1.55, 0.27)]), (1.55, 0.1)]), 'plastic', 'body')
    s.draw(ways([(-0.8, 0.1), *curve([(-0.86, 0.44), (-0.94, 0.58), (-1.07, 0.71), (-1.22, 0.8), (-1.35, 0.815), (-1.5, 0.755), (-1.64, 0.65), (-1.7, 0.52)]), (-1.7, 0.1)]), 'plastic', 'body')
    s.draw([(front(0), 0.1), (side(1.55), 0.1), (side(1.53), 0.262), (front(0.7), 0.268), (front(0), 0.268)], 'plastic', 'body')
    s.draw(ways([(0.86, 0.1), (0.78, 0.3), (0.3, 0.345), (-0.17, 0.39), (-0.35, 0.405), (-0.62, 0.43), (-0.95, 0.44), (-0.95, 0.1)]), 'plastic', 'body')
    for z in AXLES:
        s.draw(Point(side(z), WHEEL).buffer(ARCH, quad_segs=7), None, 'body')

    # The grille with its frame, a dent above it, and the strip between the headlights
    s.draw([(0, 0.255), (0, 0.672), (front(0.3), 0.668), (front(0.49), 0.652), (front(0.545), 0.622), (front(0.738), 0.3), (front(0.735), 0.255)], 'frame', 'body')
    s.draw([(0, 0.262), (0, 0.652), (front(0.3), 0.648), (front(0.47), 0.632), (front(0.515), 0.59), (front(0.668), 0.315), (front(0.62), 0.262)], 'dark', 'body')
    s.draw([(0, 0.742), (0, 0.8), (front(0.4), 0.806), (front(0.435), 0.748)], 'dent', 'body')
    s.draw([(0, 0.814), (0, 0.9), (front(0.36), 0.9), (front(0.4), 0.853), (front(0.4), 0.826)], 'gloss', 'body')
    s.draw([(0, 0.822), (0, 0.834), (front(0.36), 0.843), (front(0.36), 0.831)], 'grey', 'body')

    # The headlight
    flat = {name: Polygon([seen_from_the_corner(p) for p in points]) for name, points in LAMP.items()}
    rear = shapely.box(-99, -99, seen_from_the_corner((0.62, 0.875, 1.6))[0], 99)          # only here it reaches the bonnet
    for name, shape in (('gap', flat['case'].buffer(0.07, join_style='mitre')), *flat.items()):
        colour = {'gap': 'gap', 'case': 'lamp', 'lens': 'lens'}.get(name.split()[0], 'white')
        s.draw(shape, colour, 'body', seen_from_the_corner)
        s.draw(shape.intersection(rear), colour, 'bonnet', seen_from_the_corner)

    # The tail: lamps like brackets, a rougher lower edge
    end = body.way[-1] + 1
    s.draw([(side(-1.52), 0.1), (side(-1.6), 0.44), (back(0.6), 0.47), (back(0.45), 0.4), (end, 0.4), (end, 0.1)], 'plastic', 'body')
    s.draw([(side(-1.655), 0.7), (side(-1.6), 0.73), (side(-1.585), 1.07), (back(0.56), 1.05), (back(0.54), 0.985), (side(-1.68), 1.0), (side(-1.685), 0.77), (back(0.54), 0.735), (back(0.54), 0.68)], 'red', 'body')
    gap([(back(0.53), 0.66), (back(0.5), 0.55), (back(0.44), 0.51), (end, 0.51)])

    # Gaps around the doors and the bonnet, and the black panel below the windscreen
    gap(ways([(0.714, 1.02), (0.722, 0.904), (0.716, 0.8), (0.7, 0.5), (0.69, 0.3)]))
    gap(ways([(-0.355, 1.1), (-0.35, 0.7), (-0.345, 0.37)]))
    gap(curve([(1.2, 0.79), (1.14, 0.765), (1.05, 0.717), (0.98, 0.665), (0.925, 0.605), (0.9, 0.57)]), 'bonnet', 0.004)
    s.draw([(1.03, -0.1), (1.02, 0.2), (0.985, 0.43), (0.93, 0.555), (0.87, 0.63), (0.79, 0.72), (0.7, 0.8), (0.5, 0.9), (0.5, -0.1)], 'plastic', 'bonnet')

    # Windscreen and rear window, then the side windows in their black surround with the copper frame above and behind them
    s.draw([(-0.02, 1.058), (0.6, 1.036), (0.683, 1.052), (0.6, 1.24), (0.522, 1.412), (0.44, 1.43), (0.25, 1.436), (-0.02, 1.438)], 'glass', ('screen', 'pillar'), seen_from_ahead)
    s.draw([(-0.02, 1.03), (0.36, 1.035), (0.56, 1.06), (0.52, 1.24), (0.44, 1.36), (0.28, 1.375), (-0.02, 1.38)], 'glass', 'tail', seen_from_ahead)
    flank = ('body', 'side', 'pillar', 'tail')
    belt = [(0.74, 0.996), (0.64, 0.982), (0.52, 0.976), (0.22, 0.996), (-0.2, 1.047), (-0.36, 1.063), (-1.05, 1.128)]
    behind = [(-1.106, 1.152), (-1.118, 1.197), (-0.963, 1.306), (-0.768, 1.408), (-0.7, 1.427), (-0.352, 1.433), (-0.05, 1.424), (0.13, 1.45)]
    s.draw([*belt, *behind, (0.13, 1.6), (0.74, 1.6)], 'gloss', 'body', seen_from_the_side)
    s.draw([(0.13, 1.6), *behind[::-1], *belt[:2:-1], (0.22, 0.9), (-1.4, 0.9), (-1.4, 1.0), (-1.29, 1.1), (-1.3, 1.145), (-1.285, 1.18), (-1.2, 1.258), (-0.94, 1.465), (-0.88, 1.487), (-0.44, 1.496), (-0.1, 1.482)],
           'copper', ('side', 'tail'), seen_from_the_side)
    s.draw([(0.555, 0.99), (0.52, 0.988), (0.22, 1.008), (-0.2, 1.059), (-0.325, 1.072), (-0.325, 1.421), (-0.05, 1.409), (0.3, 1.26), (0.47, 1.15)], 'glass', flank, seen_from_the_side)
    s.draw([(-0.395, 1.079), (-1.044, 1.14), (-1.093, 1.16), (-1.1, 1.192), (-0.955, 1.295), (-0.762, 1.396), (-0.698, 1.415), (-0.395, 1.421)], 'glass', flank, seen_from_the_side)
    for z, y in HANDLES:          # hollows behind the handles
        s.draw(shapely.affinity.scale(Point(side(z), y - 0.006).buffer(1, quad_segs=4), 0.045, 0.04), 'hollow', 'body')
    return s, body


COLOURS = {
    'copper': ('Paint', COPPER, light), 'dent': ('Paint', COPPER, lambda p, n: 0.6 + 4.2 * max(0.0, 0.8 - p[1])), 'gloss': ('Paint', GLOSS, light), 'plastic': ('Plain', PLASTIC, light),
    'glass': ('Pane', GLASS, light), 'dark': ('Plain', DARK, light), 'gap': ('Plain', GAP, light), 'grey': ('Plain', '6a7178', light), 'lamp': ('Pane', '191e23', light), 'white': ('Plain', WHITE, lambda p, n: 1.0),
    'lens': ('Pane', '5f6f7b', light), 'hollow': ('Paint', COPPER, lambda p, n: 0.62), 'frame': ('Paint', '3a424a', light), 'red': ('Paint', '8f1a1e', light),
}


# -- what stands out of the skin -----------------------------------------------------------------------


def lump(m, rings):
    """A round body through rings of points. The first and the last ring are closed."""
    centre = np.mean([p for ring in rings for p in ring], 0)
    count, faces, around = len(rings[0]), [], defaultdict(lambda: np.zeros(3))
    for a, b in zip(rings, rings[1:]):
        faces += [[a[k], a[(k + 1) % count], b[(k + 1) % count], b[k]] for k in range(count)]
    faces += [list(rings[0]), list(rings[-1])]
    for k, face in enumerate(faces):
        n = np.cross(np.subtract(face[2], face[0]), np.subtract(face[-1], face[1]))
        if n @ (np.mean(face, 0) - centre) < 0:
            faces[k], n = face[::-1], -n
        for p in face:
            around[tuple(np.round(p, 4))] += n
    for face in faces:
        m.face([tuple(p) for p in face], None, None, [unit(around[tuple(np.round(p, 4))]) for p in face])


def wheels(m):
    """Black wheels with five silver blades, each beside a thin line that runs from the hub to the rim."""
    outer, side = 0.862, 24
    for axle in AXLES:
        for s in (-1, 1):
            def at(x, r, turn, s=s, axle=axle):
                """`turn` in degrees, clockwise from the top as seen from outside, on the left side of the car."""
                a = math.radians(turn)
                return s * x, WHEEL + math.cos(a) * r, axle - math.sin(a) * r * s

            def ring(x0, r0, x1, r1, look, shade=None):
                m.paint('Plain', look)
                slope = unit((r0 - r1, x1 - x0, 0.0)) if x1 != x0 or r1 != r0 else (1.0, 0.0, 0.0)
                for k in range(side):
                    a, b = (k * 360 / side for k in (k, k + 1))
                    normals = [(s * abs(slope[0]) if slope[0] else 0.0, math.cos(math.radians(t)) * slope[1], -math.sin(math.radians(t)) * slope[1] * s) for t in (a, b, b, a)]
                    points = [at(x0, r0, a), at(x0, r0, b), at(x1, r1, b), at(x1, r1, a)]
                    turned = cross(minus(points[1], points[0]), minus(points[2], points[0]))
                    if sum(p * q for p, q in zip(turned, normals[0])) < 0:
                        points, normals = points[::-1], normals[::-1]
                    m.face(points, None, shade and [shade[0], shade[0], shade[1], shade[1]], normals)
            ring(outer - 0.19, WHEEL, outer - 0.02, WHEEL, '1a1b1d')          # the tread, the shoulder and the wall of the tyre
            m.paint('Plain', '0c0d0e')
            m.towards([at(outer - 0.19, WHEEL, k * 360 / side) for k in range(side)], (-s, 0, 0))
            ring(outer - 0.02, WHEEL, outer, WHEEL - 0.035, '1f2022')
            ring(outer, WHEEL - 0.035, outer - 0.004, RIM + 0.004, '242628')
            ring(outer - 0.004, RIM + 0.004, outer - 0.014, RIM - 0.006, '8d949b')
            m.paint('Plain', '101113')
            m.towards([at(outer - 0.05, RIM - 0.004, k * 360 / side) for k in range(side)], (s, 0, 0))
            ring(outer - 0.05, RIM - 0.004, outer - 0.014, RIM - 0.006, '17181a')
            with m.seen('near'):
                for k in range(5):
                    base = 72 * k + 14
                    m.paint('Plain', '1d1f22')          # the black spoke under both
                    m.towards([at(outer - 0.022, r, base + t) for r, t in ((0.03, -60), (RIM - 0.008, -9), (RIM - 0.008, 30), (0.105, 34))], (s, 0, 0))
                    m.paint('Plain', SILVER)
                    m.towards([at(outer - 0.016, r, base + t) for r, t in ((0.082, 22), (0.15, 7.5), (RIM - 0.003, 9.5), (RIM - 0.003, 28))], (s, 0, 0))
                    m.towards([at(outer - 0.015, r, base + t) for r, t in ((0.04, -8), (RIM - 0.004, -1.2), (RIM - 0.004, 1.2), (0.04, 8))], (s, 0, 0))
                    for a in (26, 37.5, 49, 60.5):
                        m.towards([at(outer - 0.014, r, base + t) for r, t in ((RIM - 0.013, a), (RIM - 0.004, a), (RIM - 0.004, a + 11.5), (RIM - 0.013, a + 11.5))], (s, 0, 0))
                m.paint('Plain', '2b2e32')
                m.towards([at(outer - 0.012, 0.036, k * 45) for k in range(8)], (s, 0, 0))
                m.paint('Plain', '6c7379')
                for k in range(5):
                    x, y, z = at(outer - 0.012, 0.062, 72 * k + 46)
                    m.towards([(x, y + a, z + b) for a, b in ((-0.008, -0.008), (-0.008, 0.008), (0.008, 0.008), (0.008, -0.008))], (s, 0, 0))


def arches(m, body):
    """The dark insides of the wings."""
    for axle in AXLES:
        rim = [(axle + math.cos(t) * ARCH, WHEEL + math.sin(t) * ARCH) for t in (math.radians(k * 210 / 14 - 15) for k in range(15))]
        edge = [body.at(body.side(z), max(y, body.grid[0][0][1] + 0.02), -0.002) for z, y in rim]
        for s in (-1, 1):
            m.paint('Plain', '0b0c0d')
            m.towards([(s * 0.55, y, z) for z, y in rim], (s, 0, 0))
            for (x0, y0, z0), (x1, y1, z1) in zip(edge, edge[1:]):
                m.towards([(s * x0, y0, z0), (s * x1, y1, z1), (s * 0.55, y1, z1), (s * 0.55, y0, z0)], (0, WHEEL - (y0 + y1) / 2, axle - (z0 + z1) / 2), None, [1.5, 1.5, 0.6, 0.6])


def underside(m, body):
    """A floor, and darkness between the wheels."""
    m.paint('Plain', '0e0f10')
    rim = [column[0] for column in body.grid[::3]]
    m.towards([(x, 0.215, z) for x, _, z in rim] + [(-x, 0.215, z) for x, _, z in rim[-2:0:-1]], (0, -1, 0))
    m.box(-0.5, 0.11, -1.3, 0.5, 0.215, 1.3, 'du')


def ellipse(axis, centre, tall, deep, count=8, square=0.75):
    """A ring of points round the x or the z axis, a little squarer than an ellipse."""
    out = []
    for k in range(count):
        c, s = math.cos((k + 0.5) / count * 2 * math.pi), math.sin((k + 0.5) / count * 2 * math.pi)
        u, v = math.copysign(abs(c) ** square, c) * deep, math.copysign(abs(s) ** square, s) * tall
        out.append((centre[0], centre[1] + v, centre[2] + u) if axis == 'x' else (centre[0] + u, centre[1] + v, centre[2]))
    return out


def fittings(m, body):
    """Mirrors, handles, wipers, the aerial, the edge over the rear window, and what fills the grille."""
    front, back = body.front, body.back
    for s in (-1, 1):
        with m.seen('mid'):
            m.paint('Paint', GLOSS)
            lump(m, [ellipse('x', (s * x, y, z), tall, deep) for x, y, z, tall, deep in (
                (0.77, 1.012, 0.625, 0.016, 0.05), (0.835, 1.035, 0.605, 0.03, 0.055), (0.868, 1.086, 0.59, 0.06, 0.068), (0.97, 1.096, 0.572, 0.062, 0.064), (1.015, 1.09, 0.55, 0.04, 0.042))])
        m.paint('Pane', '56666f')
        m.towards([(s * x, y, 0.515) for x, y in ((0.88, 1.04), (0.97, 1.044), (0.995, 1.096), (0.968, 1.143), (0.88, 1.134))], (0, 0, -1))
        for z, y in HANDLES:
            m.paint('Paint', COPPER)
            points = [(body.at(body.side(z + dz), y + lean, 0.012), body.at(body.side(z + dz), y + lean, 0.04)) for dz, lean in ((0.1, -0.012), (0.08, -0.01), (-0.08, 0.01), (-0.1, 0.012))]
            lump(m, [[(s * p[0], p[1] + dy, p[2]) for p, dy in ((inner, -0.013), (outer, -0.012), (outer, 0.012), (inner, 0.013))] for inner, outer in points])
        # Honeycomb beside the number plate, and a small lamp low in the corner
        m.paint('Plain', '5b656e')
        for row in range(10):
            for column in range(3):
                x, y = 0.34 + 0.005 * row + 0.042 * column, 0.63 - 0.034 * row - 0.017 * (column % 2)
                line = [(x - 0.021, y + 0.012), (x - 0.009, y), (x + 0.009, y), (x + 0.021, y + 0.012)]
                for a, b in zip(line, line[1:]):
                    corners = [body.at(front(u), v + dv, 0.006) for (u, v), dv in ((a, 0), (b, 0), (b, 0.005), (a, 0.005))]
                    m.towards([(s * q, v, w) for q, v, w in corners], (0, 0, 1))
        m.paint('Plain', '4a525a')
        m.towards([(s * q, v, w) for q, v, w in (body.at(front(u), v, 0.012) for u, v in ((0.49, 0.272), (0.675, 0.272), (0.672, 0.284), (0.6, 0.3)))], (0, 0.3, 1))
        m.paint('Pane', 'd9e0e5')
        m.towards([(s * q, v, w) for q, v, w in (body.at(front(u), v, 0.016) for u, v in ((0.6, 0.302), (0.66, 0.298), (0.655, 0.338), (0.61, 0.342)))], (0, 0, 1))
    # The front number plate, left blank like all others, and slats below it
    m.paint('Plain', '2a3036')
    for y in (0.28, 0.31, 0.34):
        for a, b in ((-0.33, 0), (0, 0.33)):
            m.quad(*((x, v, body.at(front(abs(x)), v, 0.006)[2]) for x, v in ((a, y), (b, y), (b, y + 0.008), (a, y + 0.008))))
    for look, wide, low, high, lift in (('101214', 0.268, 0.412, 0.54, 0.012), ('e9eae6', 0.26, 0.42, 0.532, 0.016)):
        m.paint('Plain', look)
        m.quad(*((x, y, body.at(front(0.2), 0.47, lift)[2]) for x, y in ((-wide, low), (wide, low), (wide, high), (-wide, high))))
        m.towards([(x, y + 0.155, body.at(back(0.2), 0.62, lift)[2]) for x, y in ((-wide, low), (wide, low), (wide, high), (-wide, high))], (0, 0, -1))
    m.paint('Plain', '1f4a9a')
    m.quad(*((x, y, body.at(front(0.2), 0.47, 0.018)[2]) for x, y in ((-0.258, 0.422), (-0.22, 0.422), (-0.22, 0.53), (-0.258, 0.53))))
    m.paint('Plain', '0c0d0e')
    for (x0, y0, z0), (x1, y1, z1) in (((0.03, 1.062, 0.905), (-0.5, 1.098, 0.79)), ((0.5, 1.05, 0.87), (-0.07, 1.098, 0.85))):          # wipers
        m.beam((x0, y0 + 0.012, z0), (x1, y1 + 0.012, z1), 0.016, 0.014)
    m.tube((0, 1.45, -1.2), (0, 1.6, -1.4), 0.006, 4)
    with m.seen('mid'):          # the edge over the rear window
        m.paint('Paint', GLOSS)
        for a, b in zip((-0.5, -0.3, 0, 0.3), (-0.3, 0, 0.3, 0.5)):
            def at(x, y, z):
                return x, y - 0.1 * x * x, z + 0.12 * x * x
            m.quad(at(b, 1.427, -1.44), at(a, 1.427, -1.44), at(a, 1.418, -1.6), at(b, 1.418, -1.6))
            m.quad(at(b, 1.418, -1.6), at(a, 1.418, -1.6), at(a, 1.395, -1.59), at(b, 1.395, -1.59))
            m.quad(at(a, 1.4, -1.44), at(b, 1.4, -1.44), at(b, 1.395, -1.59), at(a, 1.395, -1.59))


def far(m, body):
    """A coarse copy for far away, whose shadow the car also throws close up."""
    lower = [[column[r] for r in (0, 5, 14)] for column in (body.grid[k * 3] for k in (0, 2, 4, 7, 11, 13, 15, 17))]
    upper = [[column[r] for r in (0, 6)] for column in (cabin(1)[k] for k in (0, 3, 5, 9, 11, 14))]
    with m.seen('far'):
        for grid, looks in ((lower, (PLASTIC, COPPER)), (upper, ('2c3640',))):
            for a, b in zip(grid, grid[1:]):
                for r, look in enumerate(looks):
                    m.paint('Plain', look)
                    middle = (a[r] + b[r + 1]) / 2
                    for s in (-1, 1):
                        m.towards([(s * p[0], p[1], p[2]) for p in (a[r], b[r], b[r + 1], a[r + 1])], (s * middle[0], 0.2, middle[2] - np.clip(middle[2], -1.2, 1.2)))
        m.paint('Plain', COPPER)
        edge = [column[-1] for column in lower[:4]]
        m.towards([tuple(p) for p in edge] + [(-p[0], p[1], p[2]) for p in edge[:0:-1]], (0, 1, 0))
        m.paint('Plain', GLOSS)
        edge = [column[-1] for column in upper]
        m.towards([tuple(p) for p in edge] + [(-p[0], p[1], p[2]) for p in edge[-2:0:-1]], (0, 1, 0))


@kit
def car_copper(m):
    """The copper car."""
    found, body = skin()
    with m.seen('mid'):
        found.put(m, COLOURS)
        wheels(m)
        arches(m, body)
        underside(m, body)
    with m.seen('near'):
        fittings(m, body)
    far(m, body)
