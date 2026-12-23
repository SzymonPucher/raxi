"""The house at Wrocławska 96 in Czernica: grey render under a wine-red roof, with its glazed porch,
the brick annexe, the concrete fence with balusters, the gates and the garden, and next to it the
front of no. 92 with its tall thujas.

Read off nine Street View pictures with one common fit (a few centimetres), and off the state's
aerial photo for what stands behind the house. The walls and the garden behind the house cannot be
seen from the street, so their windows and doors are a guess.
"""
import math
import random

import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from kit import REVEAL
from kit_garden import lathe
from kit_street import baluster_post, baluster_slabs, upright_boards, uprights
from meshkit import mix, towards
from placekit import DOWN, Place, Slope, blob, face_of, place, roof, verge, window
from shells import ridge_cap

DIGITS = {'9': [(0.075, 0.13), (0.055, 0.175), (0.02, 0.175), (0.0, 0.135), (0.02, 0.095), (0.055, 0.095), (0.075, 0.13), (0.07, 0.05), (0.045, 0.0)],
          '6': [(0.06, 0.175), (0.02, 0.12), (0.0, 0.055), (0.02, 0.005), (0.055, 0.005), (0.075, 0.05), (0.055, 0.09), (0.015, 0.085)]}


def rough(shape, seed, by=0.05, step=0.16):
    """The same outline, torn: as far as a trowel went, or where paint has come off."""
    r = random.Random(seed)
    out = []
    for part in shapely.get_parts(shape):
        ring = part.exterior
        n = max(6, int(ring.length / step))
        points = []
        for k in range(n):
            p, q = ring.interpolate(k / n, normalized=True), ring.interpolate((k + 0.5) / n, normalized=True)
            nx, ny = q.y - p.y, p.x - q.x
            d, w = math.hypot(nx, ny) or 1, r.uniform(-by, by)
            points.append((p.x + nx / d * w, p.y + ny / d * w))
        out.append(Polygon(points).buffer(0))
    return unary_union(out)


def spot(r, seed, x, y, wide, tall):
    """An irregular stain of a given size."""
    shape = shapely.affinity.scale(rough(Point(0, 0).buffer(1.0, 4), seed, 0.22, 0.55), wide, tall, origin=(0, 0))
    return shapely.affinity.translate(shapely.affinity.rotate(shape, r.uniform(-20, 20), origin=(0, 0)), x, y)


def rod(m, p, q, r, sides=6):
    """A round bar closed at both ends."""
    middle = tuple((a + b) / 2 for a, b in zip(p, q))
    m.tube(middle, p, r, sides, cap=True)
    m.tube(middle, q, r, sides, cap=True)


class Tinted:
    """Lends a mesh to the builder of a kit asset: its `tinted` greys are drawn in one fixed colour."""

    def __init__(self, m, colour):
        self.m, self.colour = m, colour

    def __getattr__(self, name):
        return getattr(self.m, name)

    def paint(self, surface, colour='ffffff', tinted=False, turn=False):
        if tinted:
            colour = ''.join(f'{round(int(colour[i:i + 2], 16) * int(self.colour[i:i + 2], 16) / 255):02x}' for i in (0, 2, 4))
        return self.m.paint(surface, colour, False, turn)


@place
class Wroclawska96(Place):
    """u runs along the street, to the right seen from it (west); v from the ridge towards the street."""

    name = 'wroclawska_96'
    ids = ('770d8fc9', '1382a333')                # the second one is no building, but the neighbour's thujas
    centre, angle = (-5.7, 168.63), math.atan2(-0.28270, -0.95921)
    bare_edges = True
    area = Polygon([(-29.0, 141.2), (-14.9, 148.4), (7.8, 158.1), (24.4, 163.4), (41.6, 167.6), (39.2, 173.8), (35.4, 187.3), (31.8, 197.0), (28.4, 208.0),
                    (-28.6, 210.6), (-28.6, 199.0), (-25.2, 179.0), (-27.6, 174.9), (-24.0, 164.8), (-24.6, 163.0), (-33.6, 159.4), (-31.4, 153.0), (-29.2, 147.4)])

    WALL, OLD, TILE, BOARD, IRON = 'd6ccb8', 'bdb4a2', 'b5858a', '4c2a23', '40352f'
    BRICK, RED, SILL, GATE, FENCE = 'b05a44', '9c2f38', '94503e', '5e332c', '9a9384'
    # Main block: half length, half depth, height and slope of the roof, its eaves.
    EDGE, HALF, RIDGE, TAN, EAVES = 7.364, 4.816, 8.717, 0.872, 5.256
    # Its ends are hipped at the top: where the ridge stops, where the hip ends, half its width there.
    EAST, WEST = (-5.70, -7.532, 2.06), (5.62, 7.671, 1.94)
    # Cross gable: middle, half width, front wall, ridge, slope, half width and front of its roof.
    MID, WIDE, FRONT, PEAK, STEEP, COVER, NOSE = 0.035, 2.126, 5.161, 8.32, 0.8627, 2.601, 5.46
    STOREY = 3.2              # a joint in the render runs around the house at this height

    # Bends of the fence along the street, (u, v), from the far east end to the bins.
    LINE = LineString([(-42.6, 10.33), (-38.0, 10.18), (-18.0, 9.68), (-13.6, 9.36), (-9.0, 8.85), (-6.0, 8.62), (-1.71, 8.95), (5.79, 9.62)])
    # Pillars of the neighbour's fence, from east to west.
    PILLARS = [(-15.25, 155.75), (-17.43, 154.42), (-20.35, 152.43), (-23.18, 150.52), (-24.48, 149.64), (-25.9, 148.68)]

    def build(self):
        self.main_walls()
        self.main_roof()
        self.chimneys()
        self.cross_gable()
        self.porch()
        self.annexe()
        self.fittings()
        self.street_fence()
        self.gates()
        self.neighbour()
        self.street_side()
        self.grounds()
        self.garden()
        self.plants()

    def over(self, v):
        """Height of the tiles of the main roof."""
        return self.RIDGE - self.TAN * abs(v)

    def ground_at(self, u, v):
        """Height of the ground, measured from the floor of the house."""
        return self.level(*self.world(u, v)) - self.floor

    # -- walls -------------------------------------------------------------------------------------

    def aged(self, wall, outline, seed, patches=14):
        """Draws a rendered wall: mended patches, newer render around the windows, the joint between the storeys."""
        m, r = self.m, random.Random(seed)
        holes = unary_union([h.buffer(0.004, join_style='mitre') for h in wall.holes]) if wall.holes else Polygon()
        margins = [rough(box(*h.bounds).buffer(r.uniform(0.17, 0.27), join_style='mitre'), seed + k, 0.07, 0.2) for k, h in enumerate(wall.holes)]
        wall.draw(m, outline, [(0.46, 'Brick', self.BRICK), (99, 'Plaster', self.WALL)])
        inside = Polygon(outline).intersection(box(0, 0.48, wall.length, 20)).buffer(-0.03)
        x0, y0, x1, y1 = inside.bounds
        joint = LineString([(0, self.STOREY), (wall.length, self.STOREY)]).buffer(0.013, cap_style='flat')
        layers = [(rough(joint, seed + 60, 0.006, 0.3), 'b5ab98'), *[(shape, mix(self.WALL, 'ebe5d8', 0.35)) for shape in margins]]
        for k in range(patches):
            shape = spot(r, seed + 100 + k, r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(0.3, 1.3), r.uniform(0.2, 0.75))
            layers.append((shape, mix(self.WALL, r.choice([self.OLD, self.OLD, 'e6dfd0', 'cdbfa4']), r.uniform(0.2, 0.5))))
        # The upper storey is a shade darker than the lower one.
        layers.append((box(x0, self.STOREY, x1, y1), mix(self.WALL, self.OLD, 0.22)))
        used = holes
        for shape, colour in layers:
            m.paint('Plaster', colour)
            for part in shapely.get_parts(shape.intersection(inside).difference(used)):
                if part.geom_type == 'Polygon' and part.area > 0.004:
                    m.flat(part, lambda s, y: wall.at(s, y, 0.008), 1)
            used = used.union(shape)

    def main_walls(self):
        m, e, h = self.m, self.EDGE, self.HALF
        rect = (-e, -h, e, h)
        eaves = self.over(h) - 0.1
        a, b = self.MID - self.WIDE, self.MID + self.WIDE
        # Towards the street: on both sides of the cross gable a narrow sash and a wide one, lace behind.
        for s0, s1, u, y, seed in ((0, a + e, -3.885, 1.38, 1), (b + e, 2 * e, 3.9, 1.36, 2)):
            front = face_of(*rect, 's')
            window(m, front, u + e, y, 1.655, 1.36, (0.33,), (), glass='1f2825', thick=0.085, sill=None,
                   curtain=[(0.05, 0.05, 0.3, 0.95, '3f4a45'), (0.38, 0.05, 0.95, 0.95, '66726c')])
            self.lace(front, u + e - 0.18, y + 0.08, 0.92, 1.2, 'a9b3ad')
            self.sill(front, u + e, y, 1.655)
            self.aged(front, [(s0, -DOWN), (s1, -DOWN), (s1, eaves), (s0, eaves)], seed, 9)
        # East gable, seen by everyone who comes from the square; s runs from the garden to the street.
        east = face_of(*rect, 'w')
        for v, y, w, tall, bars, glass in ((0.005, 4.22, 1.35, 1.41, (0.36,), '3b4854'), (-2.585, 4.2, 0.51, 0.7, (), '46535c'),
                                           (2.635, 4.24, 0.55, 0.71, (), '7d8a92'), (-1.825, 1.49, 1.63, 1.26, (0.35,), '3a4540')):
            window(m, east, v + h, y, w, tall, bars, (), glass=glass, thick=0.08 if w > 1 else 0.07, sill=None,
                   curtain=[(0.4, 0.05, 0.95, 0.95, '7b8781')] if y < 2 else None)
            self.sill(east, v + h, y, w)
        self.aged(east, self.gable(self.EAST, -1), 3, 20)
        # West gable above the annexe; s runs from the street to the garden.
        west = face_of(*rect, 'e')
        for v, y, w, tall, bars in ((2.395, 4.18, 0.45, 0.83, ()), (-0.005, 4.21, 1.07, 1.47, (0.4,)), (-2.9, 4.2, 0.5, 0.72, ())):
            window(m, west, h - v, y, w, tall, bars, (), glass='3f4b54', thick=0.08 if w > 1 else 0.07, sill=None)
            self.sill(west, h - v, y, w)
        self.aged(west, self.gable(self.WEST, 1), 4, 16)
        # Towards the garden: a door with steps, three windows.
        north = face_of(*rect, 'n')
        for u, w in ((5.4, 1.5), (3.0, 1.1), (-3.6, 1.65)):
            window(m, north, e - u, 1.4, w, 1.3, (0.35,) if w > 1.2 else (0.5,), (), glass='35403c', thick=0.08, sill=None, curtain=[(0.05, 0.05, 0.95, 0.95, '75807a')])
            self.sill(north, e - u, 1.4, w)
        north.open(e - 0.7, 0.42, 1.0, 2.1, '3b2822')
        self.aged(north, [(0, -DOWN), (2 * e, -DOWN), (2 * e, eaves), (0, eaves)], 5)
        m.place(*north.at(e - 0.7, 0.42), north.yaw)
        m.paint('Boards', '5a3a2e')
        m.quad((-0.5, 0, -0.08), (0.5, 0, -0.08), (0.5, 2.1, -0.08), (-0.5, 2.1, -0.08))
        m.paint('Glass', '4b5964')
        m.pane((-0.25, 1.15, -0.07), (0.25, 1.15, -0.07), (0.25, 1.85, -0.07), (-0.25, 1.85, -0.07))
        m.paint('Concrete', 'a8a499')
        for k in range(3):
            m.box(-0.75, -1.2, 0.0, 0.75, -0.14 * k - 0.02, 0.45 + 0.3 * k, 'bd')
        m.place()
        self.solid(-e, -h, e, h, 7.2)

    def gable(self, end, out):
        """Outline of an end wall under its small hip, in (s, y)."""
        ridge, tip, wide = end
        top = self.over(0) - 0.1 - (self.over(0) - self.over(wide)) * (self.EDGE - out * ridge) / (out * (tip - ridge))
        h, eaves, cut = self.HALF, self.over(self.HALF) - 0.1, (self.over(0) - 0.1 - top) / self.TAN
        return [(0, -DOWN), (2 * h, -DOWN), (2 * h, eaves), (h + cut, top), (h - cut, top), (0, eaves)]

    def sill(self, wall, s, y, w):
        """Red-brown sill, a hand wide on both sides."""
        m = self.m
        m.place(*wall.at(s, y), wall.yaw)
        m.paint('Plain', self.SILL)
        m.box(-w / 2 - 0.12, -0.085, -0.02, w / 2 + 0.12, -0.005, 0.085, 'b')
        m.place()

    def lace(self, wall, s, y, w, h, colour):
        """A net curtain behind the pane, plain along its hem."""
        m, hem, d = self.m, h * 0.17, -REVEAL + 0.0115
        u, up, v = wall.at(s + w / 2, y + hem, d)
        self.put('net_curtain', u, up, v, wall.yaw, (w, h - hem, 1), colour)
        m.paint('Plain', mix(colour, '2b3336', 0.45))
        m.quad(*[wall.at(p, q, d) for p, q in ((s, y), (s + w, y), (s + w, y + hem), (s, y + hem))])

    # -- roof --------------------------------------------------------------------------------------

    def main_roof(self):
        m, h, y = self.m, self.EAVES, self.over
        c, w = self.MID, self.WIDE
        (r0, a, p), (r1, b, q) = self.EAST, self.WEST
        valley = lambda u: (self.RIDGE - self.PEAK + self.STEEP * abs(u - c)) / self.TAN
        at = lambda u, v: (u, y(v), v)
        front = roof(m, [at(a, h), at(c - w, h), at(c - w, valley(c - w)), at(c, valley(c)), at(c + w, valley(c + w)), at(c + w, h), at(b, h), at(b, q),
                         at(r1, 0), at(r0, 0), at(a, p)], self.TILE, under='4a3a30')
        back = roof(m, [at(b, -h), at(a, -h), at(a, -p), at(r0, 0), at(r1, 0), at(b, -q)], self.TILE, under='4a3a30')
        roof(m, [at(b, q), at(b, -q), at(r1, 0)], self.TILE, under='4a3a30')
        roof(m, [at(a, -p), at(a, p), at(r0, 0)], self.TILE, under='4a3a30')
        m.paint('RoofSheet', mix(self.TILE, 'e6cfcb', 0.45))
        ridge_cap(m, at(r0, 0), at(r1, 0), 0.17, 0.075)
        for u, v, r in ((a, p, r0), (a, -p, r0), (b, q, r1), (b, -q, r1)):
            ridge_cap(m, at(u, v), at(r, 0), 0.13, 0.07)
        for u, tip, out in ((b, q, 1), (a, p, -1)):
            for s in (-1, 1):
                verge(m, (u + out * 0.012, y(h), s * h), (u + out * 0.012, y(tip), s * tip), (out, 0, 0), self.BOARD, 0.22, 0.05)
            # Board and gutter along the foot of the small hip.
            m.paint('Boards', self.BOARD)
            towards(m, [(u, y(tip) - 0.2, -tip - 0.05), (u, y(tip) - 0.2, tip + 0.05), (u, y(tip) - 0.01, tip + 0.02), (u, y(tip) - 0.01, -tip - 0.02)], (out, 0, 0))
            m.paint('Plain', self.IRON)
            rod(m, (u + out * 0.05, y(tip) - 0.04, -tip - 0.08), (u + out * 0.05, y(tip) - 0.04, tip + 0.08), 0.045)
        # Sheet of a brighter red where the tiles meet the cheeks of the cross gable.
        for s in (-1, 1):
            u, v0, v1 = c + s * w, valley(c + w), h
            m.paint('Seam', self.RED)
            towards(m, [(u, y(v0) + 0.035, v0), (u, y(v1) + 0.035, v1), (u + s * 0.17, y(v1) + 0.03, v1), (u + s * 0.17, y(v0) + 0.03, v0)], (0, 1, 0.8))
            towards(m, [(u + s * 0.012, y(v0) + 0.02, v0), (u + s * 0.012, y(self.HALF) + 0.02, self.HALF), (u + s * 0.012, y(self.HALF) + 0.17, self.HALF),
                        (u + s * 0.012, y(v0) + 0.17, v0)], (s, 0, 0))
        # Skylights: one east of the cross gable, two side by side west of it, four towards the garden.
        for u0, u1, v0, v1, pane in ((-5.6, -4.7, 4.4, 3.37, 'a7b2b6'), (3.49, 4.42, 4.31, 3.41, 'b9c2c4'), (4.52, 5.45, 4.31, 3.41, 'b9c2c4'),
                                     (4.4, 5.2, -4.4, -3.4, '7f8c93'), (1.2, 2.0, -4.4, -3.4, '7f8c93'), (-1.95, -1.1, -4.4, -3.4, '7f8c93'), (-3.0, -2.15, -4.4, -3.4, '7f8c93')):
            slope = front if v0 > 0 else back
            (s0, t0), (s1, t1) = slope.flat(at(u0, v0)), slope.flat(at(u1, v1))
            s0, s1 = min(s0, s1), max(s0, s1)
            m.paint('Plain', '474b45')
            slope.frame(m, s0, t0, s1, t1, 0.12, 0.085)
            m.paint('Glass', pane)
            m.pane(*[slope.at(s, t, 0.1) for s, t in ((s0 + 0.07, t0 + 0.07), (s1 - 0.07, t0 + 0.07), (s1 - 0.07, t1 - 0.07), (s0 + 0.07, t1 - 0.07))])
            m.paint('Plain', '3c403b')
            for t in (t0 - 0.12, t1):
                m.quad(slope.at(s0 - 0.03, t, 0.045), slope.at(s1 + 0.03, t, 0.045), slope.at(s1 + 0.03, t + 0.12, 0.05), slope.at(s0 - 0.03, t + 0.12, 0.05))
        # Hatch of the chimney sweep, and what its rust left on the tiles below.
        s, t = back.flat(at(-0.3, -0.72))
        m.paint('Plain', '4b4e4a')
        back.frame(m, s - 0.28, t - 0.25, s + 0.28, t + 0.2, 0.08, 0.06)
        m.paint('Glass', '6d7a80')
        m.pane(*[back.at(s + i, t + j, 0.07) for i, j in ((-0.24, -0.21), (0.24, -0.21), (0.24, 0.16), (-0.24, 0.16))])
        m.paint('Plain', '8a3a33')
        for off, wide, long in ((-0.12, 0.07, 1.0), (0.1, 0.05, 0.6)):
            m.quad(*[back.at(s + off + i * wide, t - 0.27 - j * long, 0.028) for i, j in ((-1, 1), (1, 1), (1, 0), (-1, 0))])
        # Gutters with a board behind them, downpipes at all four corners.
        g = y(h) - 0.05
        for u0, u1, s in ((a, c - w - 0.03, 1), (c + w + 0.03, b, 1), (a, b, -1)):
            m.paint('Boards', self.BOARD)
            towards(m, [(u0, y(h) - 0.2, s * h), (u1, y(h) - 0.2, s * h), (u1, y(h) - 0.005, s * h), (u0, y(h) - 0.005, s * h)], (0, 0, s))
            m.paint('Plain', self.IRON)
            rod(m, (u0, g, s * (h + 0.06)), (u1, g, s * (h + 0.06)), 0.062)
        for u in (-self.EDGE + 0.13, self.EDGE - 0.13):
            for s in (1, -1):
                bends = [(u, g - 0.04, s * (h + 0.06)), (u, g - 0.2, s * (h + 0.05)), (u, g - 0.5, s * (self.HALF + 0.08)), (u, 0.05, s * (self.HALF + 0.08))]
                for i, j in zip(bends, bends[1:]):
                    m.tube(i, j, 0.05, 7)
                for q0 in (0.9, 2.3, 3.4):
                    m.tube((u, q0, s * (self.HALF + 0.08)), (u, q0 + 0.035, s * (self.HALF + 0.08)), 0.06, 7)

    def chimneys(self):
        m = self.m
        for u0, u1, v0, v1, top in ((1.82, 2.29, 0.05, 0.59, 8.97), (-2.81, -2.23, 0.11, 0.86, 8.92)):
            m.paint('Brick', 'b3553f')
            m.box(u0, 7.6, v0, u1, top - 0.24, v1, 'du')
            for y0, y1, out, colour in ((top - 0.24, top - 0.16, 0.035, 'a94f3b'), (top - 0.16, top - 0.07, 0.07, 'b65a43'), (top - 0.07, top, 0.03, '9c4a38')):
                m.paint('Brick', colour)
                m.box(u0 - out, y0, v0 - out, u1 + out, y1, v1 + out)
            m.paint('Plain', '241f1c')
            for k in range(2):
                q = v0 + (v1 - v0) * (0.12 + 0.44 * k)
                m.box(u0 + 0.13, top, q, u1 - 0.13, top + 0.006, q + (v1 - v0) * 0.32, 'd')
            # Red sheet around the foot.
            m.paint('Seam', self.RED)
            for v, s in ((v1, 1), (v0, -1)):
                m.box(u0 - 0.05, self.over(v) - 0.1, min(v, v + s * 0.03), u1 + 0.05, self.over(v) + 0.16, max(v, v + s * 0.03), 'd')
            for u, s in ((u0, -1), (u1, 1)):
                towards(m, [(u + s * 0.03, self.over(v0) - 0.05, v0), (u + s * 0.03, self.over(v1) - 0.05, v1), (u + s * 0.03, self.over(v1) + 0.15, v1),
                            (u + s * 0.03, self.over(v0) + 0.15, v0)], (s, 0, 0))

    def cross_gable(self):
        m, c, w, f = self.m, self.MID, self.WIDE, self.FRONT
        reach, nose = self.COVER, self.NOSE
        y = lambda a: self.PEAK - self.STEEP * a
        meet = lambda a: (self.RIDGE - self.PEAK + self.STEEP * a) / self.TAN
        top = y(w) - 0.1
        wall = face_of(c - w, self.HALF, c + w, f, 's')
        window(m, wall, w - 0.02, 4.25, 1.39, 1.42, (0.34,), (), glass='2c3338', thick=0.085, sill=None, curtain=[(0.4, 0.05, 0.62, 0.95, '4d575c')])
        self.sill(wall, w - 0.02, 4.25, 1.39)
        window(m, wall, w + 0.025, 6.78, 0.56, 0.72, (), (), glass='8b979d', thick=0.08, sill=None)
        self.sill(wall, w + 0.025, 6.78, 0.56)
        self.aged(wall, [(0, -DOWN), (2 * w, -DOWN), (2 * w, top), (w, self.PEAK - 0.1), (0, top)], 8, 12)
        low = self.over(self.HALF) - 0.12
        for s in (-1, 1):
            u = c + s * w
            for foot, high, surface, colour in ((-DOWN, 0.46, 'Brick', self.BRICK), (0.46, top, 'Plaster', mix(self.WALL, self.OLD, 0.15))):
                m.paint(surface, colour)
                towards(m, [(u, foot, self.HALF), (u, foot, f), (u, high, f), (u, high, self.HALF)], (s, 0, 0))
            towards(m, [(u, low, self.HALF), (u, top, self.HALF), (u, top, meet(w))], (s, 0, 0))
        roof(m, [(c - reach, y(reach), meet(reach)), (c - reach, y(reach), nose), (c, y(0), nose), (c, y(0), meet(0))], self.TILE, under='4a3a30')
        roof(m, [(c + reach, y(reach), nose), (c + reach, y(reach), meet(reach)), (c, y(0), meet(0)), (c, y(0), nose)], self.TILE, under='4a3a30')
        for s in (-1, 1):
            # Wide dark boards under a red edge.
            foot, ridge = (c + s * reach, y(reach), nose), (c, y(0), nose)
            verge(m, (*foot[:2], nose + 0.012), (c, y(0) + 0.02, nose + 0.012), (0, 0, 1), self.BOARD, 0.27, 0.0)
            m.paint('Plain', '8e3a3c')
            rim = lambda p, up, out: (p[0], p[1] + up, p[2] + out)
            towards(m, [rim(foot, -0.055, 0.03), rim(ridge, -0.045, 0.03), rim(ridge, 0.075, 0.03), rim(foot, 0.065, 0.03)], (0, 0, 1))
            towards(m, [rim(foot, 0.065, 0.03), rim(ridge, 0.075, 0.03), rim(ridge, 0.075, -0.09), rim(foot, 0.065, -0.09)], (0, 1, 0))
            m.paint('Boards', self.BOARD)
            towards(m, [(foot[0], foot[1] - 0.17, meet(reach) + 0.05), (foot[0], foot[1] - 0.17, nose), foot, (foot[0], foot[1], meet(reach) + 0.05)], (s, 0, 0))
            m.paint('Plain', self.IRON)
            rod(m, (foot[0] + s * 0.05, foot[1] - 0.05, meet(reach) + 0.1), (foot[0] + s * 0.05, foot[1] - 0.05, nose - 0.05), 0.055)
            m.paint('Boards', mix(self.BOARD, '000000', 0.2))
            for a in (w * 0.35, w * 0.98):          # ends of the purlins under the boards
                m.box(c + s * a - 0.06, y(a) - 0.29, f, c + s * a + 0.06, y(a) - 0.13, nose, 'b')
            m.paint('Plain', self.RED)              # valley
            p, q = (c + s * reach, y(reach) + 0.03, meet(reach)), (c, y(0) + 0.03, meet(0))
            towards(m, [p, q, (q[0], q[1] + 0.015, q[2] - 0.14), (p[0] + s * 0.14, p[1] + 0.015, p[2])], (s * 0.3, 1, 0.5))
        m.paint('RoofSheet', mix(self.TILE, 'e6cfcb', 0.45))
        ridge_cap(m, (c, y(0), meet(0) - 0.1), (c, y(0), nose + 0.02), 0.15, 0.075)
        self.solid(c - w, self.HALF, c + w, f, 6.5)

    # -- the glazed porch --------------------------------------------------------------------------

    WHITE, DARK, PANE = 'dddcd6', '54443a', '1b2123'

    def sash(self, wall, a, b, low, high, rung, bar=None, pane=PANE):
        """One old glazed frame, standing in the wall from `a` to `b`, its paint coming off.

        `rung` is the height of its transom, `bar` the place of the upright below that."""
        m, r, thick = self.m, random.Random(a * 31 + b), 0.05
        m.place(*wall.at((a + b) / 2, 0), wall.yaw)
        w = (b - a) / 2
        m.paint('Glass', pane)
        m.pane((-w, low, -0.045), (w, low, -0.045), (w, high, -0.045), (-w, high, -0.045))
        m.paint('Plain', self.WHITE)
        for y0, y1 in ((low, low + thick), (high - thick, high), (rung - 0.02, rung + 0.02)):
            m.box(-w, y0, -0.04, w, y1, 0.012, 'blr')
        for x in (-w, w - thick):
            m.box(x, low, -0.04, x + thick, high, 0.012, 'bud')
        if bar:
            m.box(bar - 0.022, low, -0.04, bar + 0.022, rung, 0.006, 'bud')
        for _ in range(int((high - low) * 7)):
            m.paint('Plain', r.choice(['8d8172', 'a79f92', '75685b']))
            x, y, tall, wide = r.choice([-w, w - thick]), r.uniform(low, high - 0.15), r.uniform(0.04, 0.16), thick * r.uniform(0.4, 0.9)
            m.quad((x + 0.004, y, 0.0145), (x + wide, y, 0.0145), (x + wide, y + tall, 0.0145), (x + 0.004, y + tall, 0.0145))
        m.place()

    def porch(self):
        """Old timber porch: white sashes in dark, flaking posts, boards below, a rusty sheet roof."""
        m, r = self.m, random.Random(5)
        u0, u1, v0, v1 = -1.14, 1.21, self.FRONT, 6.80
        foot, sill, bar, top = 0.32, 1.42, 2.40, 2.78
        south, west, east = (face_of(u0, v0, u1, v1, side) for side in 'sew')
        door = (v1 - 6.24, v1 - 5.41)             # in the west side, next to the house
        # Parapet: brick below, boards with what is left of pale blue paint above.
        m.paint('Brick', '8f6555')
        m.box(u0 + 0.02, -DOWN, v0, u1 - 0.02, foot, v1 - 0.02, 'bdu')
        m.paint('Plain', '3a2f29')
        m.box(u0 + 0.03, foot, v0, u1 - 0.03, sill - 0.05, v1 - 0.03, 'bdu')
        for wall in (south, west, east):
            n = round(wall.length / 0.115)
            for k in range(n):
                a, b = wall.length * k / n, wall.length * (k + 1) / n
                if wall is west and door[0] < (a + b) / 2 < door[1]:
                    continue
                m.paint('Boards', mix('b9c2c4', '6b5a4c', r.choice([0.0, 0.05, 0.15, 0.3, 0.45])))
                m.quad(wall.at(a + 0.004, foot), wall.at(b - 0.004, foot), wall.at(b - 0.004, sill - 0.09), wall.at(a + 0.004, sill - 0.09))
        m.paint('Boards', 'a8a59b', turn=True)
        m.box(u0 - 0.05, sill - 0.09, v0, u1 + 0.05, sill - 0.04, v1 + 0.06, 'b')
        # Front: two wide frames, only their lower panes are halved. East side, towards the square:
        # two sashes. West side: a narrow one, then the door.
        for a, b, mid in ((u0 + 0.1, 0.0, -0.525), (0.09, u1 - 0.09, 0.615)):
            self.sash(south, a - u0, b - u0, sill, top, bar, mid - (a + b) / 2)
        for a, b in ((0.12, 0.82), (0.86, v1 - v0 - 0.1)):
            self.sash(east, a, b, sill, top, bar)
        self.sash(west, 0.08, 0.42, sill, top, bar, pane='232b2e')
        m.paint('Boards', self.DARK)
        for u, v in ((u0 + 0.045, v1 - 0.045), (u1 - 0.045, v1 - 0.045), (0.045, v1 - 0.03), (u0 + 0.045, v0 + 0.05), (u1 - 0.045, v0 + 0.05), (u1 - 0.045, 6.32)):
            m.box(u - 0.055, foot, v - 0.055, u + 0.055, top, v + 0.055, 'ud')
        for u, v in ((0.045, v1 + 0.028), (u1 - 0.045, v1 + 0.013), (u0 + 0.045, v1 + 0.013)):
            for _ in range(9):             # flakes of older paint on the dark posts
                m.paint('Plain', r.choice(['b9c4c8', '9fb0b8', 'cfcfc8', '8b7f72']))
                x, y, wide, tall = u + r.uniform(-0.045, 0.015), r.uniform(sill, top - 0.16), r.uniform(0.015, 0.03), r.uniform(0.04, 0.15)
                m.quad((x, y, v), (x + wide, y, v), (x + wide * 0.8, y + tall, v), (x, y + tall * 0.8, v))
        # The door: white in a dark frame, a pane above it, a step before it.
        m.place(*west.at(sum(door) / 2, 0), west.yaw)
        m.paint('Boards', self.DARK)
        for x in (-0.44, 0.375):
            m.box(x, 0.2, -0.05, x + 0.065, top, 0.02, 'ud')
        m.box(-0.44, 2.22, -0.05, 0.44, 2.3, 0.02, 'lr')
        m.paint('Glass', self.PANE)
        m.pane((-0.375, 2.3, -0.03), (0.375, 2.3, -0.03), (0.375, top, -0.03), (-0.375, top, -0.03))
        m.paint('Plain', 'e4e4df')
        m.quad((-0.375, 0.22, -0.02), (0.375, 0.22, -0.02), (0.375, 2.22, -0.02), (-0.375, 2.22, -0.02))
        m.paint('Plain', 'c9c9c3')
        for y0, y1 in ((0.34, 1.05), (1.18, 2.08)):
            for a, b, c, d in ((-0.27, y0, 0.27, y0 + 0.02), (-0.27, y1 - 0.02, 0.27, y1), (-0.27, y0, -0.25, y1), (0.25, y0, 0.27, y1)):
                m.quad((a, b, -0.012), (c, b, -0.012), (c, d, -0.012), (a, d, -0.012))
        m.paint('Plain', '8d9193')
        m.box(-0.33, 1.06, -0.02, -0.29, 1.2, 0.0, 'b')
        m.box(-0.33, 1.15, 0.0, -0.2, 1.17, 0.03)
        m.paint('Concrete', 'a5a196')
        m.box(-0.62, -0.6, 0.0, 0.62, 0.2, 0.42, 'bd')
        m.box(-0.62, -0.6, 0.42, 0.62, 0.04, 0.75, 'bd')
        m.place()
        # Gable of dark boards with the number painted on it.
        apex, low, reach = 3.40, 2.94, 7.09
        m.paint('Boards', '35251f')
        m.flat([(-1.2, top - 0.02), (1.27, top - 0.02), (1.27, low + 0.06), (0.03, apex - 0.05), (-1.2, low + 0.06)], lambda u, y: (u, y, v1 + 0.03), 1)
        m.paint('Boards', '8b8a84', turn=True)
        m.box(-1.2, top - 0.02, v1, 1.27, top + 0.035, v1 + 0.05, 'b')
        m.paint('Plain', 'b5b0a3')
        for x, digit in ((-0.005, '9'), (0.065, '6')):
            m.flat(LineString([(x + a * 0.65, 2.95 + b * 0.65) for a, b in DIGITS[digit]]).buffer(0.007, quad_segs=2), lambda u, y: (u, y, v1 + 0.038), 1)
        # Roof: two sheets with standing seams, gone rusty; the white paint of their edge peels.
        for s, edge in ((-1, -1.44), (1, 1.50)):
            p, q = (edge, low, v0 + 0.02), (edge, low, reach + 0.06)
            a, b = (0.03, apex, v0 + 0.02), (0.03, apex, reach)
            sheet = [p, q, b, a] if s < 0 else [q, p, a, b]
            slope = Slope(*sheet[:3])
            rust = '8b8078'
            m.paint('Seam', rust)
            m.face(sheet)
            m.paint('Boards', '3a2b24')
            m.face([(x, y - 0.05, z) for x, y, z in sheet[::-1]])
            shape = Polygon([slope.flat(x) for x in sheet])
            x0, y0, x1, y1 = shape.bounds
            used = Polygon()
            for k in range(26):
                stain = spot(r, k, r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(0.04, 0.12), r.uniform(0.08, 0.4)).intersection(shape)
                m.paint('Plain', mix(rust, r.choice(['8d5b41', '7a4a36', 'b3aca4', '5f5a55', 'c4bfb7', '96684c']), r.uniform(0.25, 0.6)))
                m.flat(stain.difference(used), lambda i, j: slope.at(i, j, 0.008), 1)
                used = used.union(stain)
            point = lambda t, up, out=0.0: (0.03 + (edge - 0.03) * t, apex + (low - apex) * t + up, reach + 0.01 + 0.06 * t + out)
            m.paint('Boards', '3b2720')
            towards(m, [point(1, -0.13), point(0, -0.13), point(0, 0.012), point(1, 0.012)], (0, 0, 1))
            towards(m, [(edge, low - 0.1, v0), (edge, low - 0.1, reach + 0.07), (edge, low + 0.01, reach + 0.07), (edge, low + 0.01, v0)], (s, 0, 0))
            for k in range(11):
                t = r.uniform(0.0, 0.62) if s > 0 else r.uniform(0.55, 0.92)
                u = t + r.uniform(0.04, 0.12)
                m.paint('Plain', r.choice(['cfccc4', 'dedbd3', 'a8a198', 'b9b3a8']))
                towards(m, [point(t, -0.024, 0.006), point(u, -0.024, 0.006), point(u, 0.004, 0.006), point(t, 0.004, 0.006)], (0, 0, 1))
            m.paint('Boards', '3a2b24')
            for v in (v0 + 0.25, v1 - 0.1):
                m.box(min(edge * 0.98, s * 1.1), low - 0.16, v, max(edge * 0.98, s * 1.1), low - 0.05, v + 0.08)
        self.solid(u0, v0, u1, v1, 3.0)

    # -- the annexe --------------------------------------------------------------------------------

    def annexe(self):
        """Stable or garage of grey sand-lime brick, longer than the house is deep, under roofing felt."""
        m, r = self.m, random.Random(9)
        u0, u1, v0, v1 = self.EDGE, 11.15, -10.2, 0.11
        high, low = 4.15, 3.83           # its roof falls away from the house
        y = lambda u: high + (low - high) * (u - u0) / (u1 - u0)
        brick, fresh, course = 'b3a78f', 'cfc7b2', 0.075
        front = face_of(u0, v0, u1, v1, 's')
        n, door = front.length, (8.44 - u0, 10.75 - u0)
        front.open(sum(door) / 2, -0.05, door[1] - door[0], 2.03, '2a1512')
        front.draw(m, [(0, -DOWN), (n, -DOWN), (n, y(u1)), (0, y(u0))], [(99, 'LimeBrick', brick)])

        def newer(shape, colour):
            """Bricks of another batch, flush with the wall."""
            m.paint('LimeBrick', colour)
            m.flat(shape, lambda s, q: front.at(s, q, 0.006), 1)
        # The doorway next to the house has been bricked up; brighter bricks above the big door.
        newer(box(0.05, 0.0, 0.92, 1.95), mix(brick, fresh, 0.8))
        rows = [(1.3 + 0.12 * k + r.uniform(0, 0.12), 30 + k, 1.35 - 0.17 * k) for k in range(7)] + [(2.95, 28, 0.35), (2.98, 29, 0.25)]
        newer(unary_union([box(s, q * course, s + w, (q + 1) * course + 0.001) for s, q, w in rows]), fresh)
        m.paint('Plain', '6e675a')
        for a, b, c, d in ((0.03, 0.0, 0.055, 1.98), (0.92, 0.0, 0.95, 1.98), (0.03, 1.95, 1.05, 1.99)):
            m.quad(*[front.at(s, q, 0.009) for s, q in ((a, b), (c, b), (c, d), (a, d))])
        # A crack climbs the joints from the door to the corner of the house.
        m.paint('Plain', '7d7565')
        for s, q in ((1.52, 2.325), (1.4, 2.475), (1.27, 2.625), (1.02, 2.775), (0.9, 2.925), (1.9, 2.55), (2.05, 2.7)):
            for a, b, c, d in ((s, q, s + 0.16, q + 0.013), (s, q, s + 0.013, q + 0.15)):
                m.quad(*[front.at(i, j, 0.01) for i, j in ((a, b), (c, b), (c, d), (a, d))])
        m.paint('Concrete', '8a857a')            # lintel
        m.box(u0 + door[0] - 0.2, 1.98, v1 - 0.1, u0 + door[1] + 0.12, 2.12, v1 + 0.012, 'b')
        # Double doors of dark red-brown boards.
        w = (door[1] - door[0]) / 4 - 0.01
        for k in (1, 3):
            m.place(*front.at(door[0] + (door[1] - door[0]) * k / 4, 0), front.yaw)
            m.paint('Boards', '56302a')
            m.quad((-w, -0.05, -0.05), (w, -0.05, -0.05), (w, 1.98, -0.05), (-w, 1.98, -0.05))
            m.paint('Boards', '452621')
            for x0, y0, x1, y1 in ((-w, 1.86, w, 1.98), (-w, 0.0, w, 0.12), (-w, 0.12, -w + 0.09, 1.86), (w - 0.09, 0.12, w, 1.86)):
                m.box(x0, y0, -0.05, x1, y1, -0.02, 'b')
        m.place()
        # Long west wall with small windows, rear wall, and what sticks out behind the house.
        west, back, east = face_of(u0, v0, u1, v1, 'e'), face_of(u0, v0, u1, v1, 'n'), face_of(u0, v0, u1, -self.HALF, 'w')
        for wall, s, wide, tall in ((west, 2.6, 0.8, 0.55), (west, 5.4, 0.8, 0.55), (west, 8.2, 0.8, 0.55), (east, 1.3, 0.9, 0.8)):
            window(m, wall, s, 1.75 if wall is west else 1.3, wide, tall, (0.5,), (), colour='6b5a4a', glass='2b3336', thick=0.05, sill='8a857a')
        east.open(3.2, 0.0, 0.95, 2.0, '3b241e')
        west.draw(m, [(0, -DOWN), (west.length, -DOWN), (west.length, low), (0, low)], [(99, 'LimeBrick', brick)])
        back.draw(m, [(0, -DOWN), (n, -DOWN), (n, high), (0, low)], [(99, 'LimeBrick', mix(brick, '6f6758', 0.2))])
        east.draw(m, [(0, -DOWN), (east.length, -DOWN), (east.length, high), (0, high)], [(99, 'Plaster', 'c9c4b6')])
        m.paint('Boards', '4b2a22')
        m.quad(*[east.at(s, q, -0.06) for s, q in ((2.73, 0), (3.67, 0), (3.67, 2.0), (2.73, 2.0))])
        # Felt roof with a dark edge; its strips run along it.
        a, b, f, d = u0 + 0.01, u1 + 0.16, v1 + 0.1, v0 - 0.12
        top = lambda u: y(u) + 0.09
        m.paint('Felt', '55575a', turn=True)
        m.face([(a, top(a), f), (b, top(b), f), (b, top(b), d), (a, top(a), d)])
        m.paint('Plain', '2b2928')
        for (ua, va), (ub, vb), way in (((a, f), (b, f), (0, 0, 1)), ((b, f), (b, d), (1, 0, 0)), ((a, d), (b, d), (0, 0, -1)), ((a, -self.EAVES), (a, d), (-1, 0, 0))):
            towards(m, [(ua, top(ua) - 0.09, va), (ub, top(ub) - 0.09, vb), (ub, top(ub) + 0.012, vb), (ua, top(ua) + 0.012, va)], way)
        m.face([(a, top(a) - 0.09, d), (b, top(b) - 0.09, d), (b, top(b) - 0.09, f), (a, top(a) - 0.09, f)])
        m.paint('Plain', '3d3e40')
        for x in (8.6, 9.8):
            m.quad((x - 0.03, top(x) + 0.008, f), (x + 0.03, top(x) + 0.006, f), (x + 0.03, top(x) + 0.006, d), (x - 0.03, top(x) + 0.008, d))
        for x0, x1, z0, z1, peak in ((10.72, 11.17, -0.42, 0.13, 4.07), (10.5, 10.92, -5.55, -5.1, 4.5)):       # short chimneys
            m.paint('LimeBrick', mix(brick, '6d6557', 0.25))
            m.box(x0, low - 0.3, z0, x1, peak - 0.07, z1, 'd')
            m.paint('Concrete', '4f4b44')
            m.box(x0 - 0.05, peak - 0.07, z0 - 0.05, x1 + 0.05, peak, z1 + 0.05)
        m.paint('Plain', '2a2b2c')
        rod(m, (b + 0.05, low, 0.1), (b + 0.05, low, v0), 0.055)
        for p, q in (((b + 0.05, low, -0.3), (u1 + 0.07, low - 0.35, -0.3)), ((u1 + 0.07, low - 0.35, -0.3), (u1 + 0.07, 0.0, -0.3))):
            m.tube(p, q, 0.045, 6)
        self.solid(u0, v0, u1, v1, 3.9)

    # -- what hangs on the walls -------------------------------------------------------------------

    def fittings(self):
        m, e = self.m, self.EDGE
        # Yellow gas cabinet beside the west corner, a meter window in its door.
        m.place(6.7, 0.0, self.HALF)
        m.paint('Plain', 'd9b545')
        m.box(-0.3, 0.55, 0.0, 0.3, 1.19, 0.25, 'b')
        m.tube((-0.1, 0.0, 0.12), (-0.1, 0.55, 0.12), 0.03, 6)
        for colour, x0, y0, x1, y1 in (('c09a34', -0.29, 0.56, -0.265, 1.18), ('c09a34', 0.265, 0.56, 0.29, 1.18), ('c09a34', -0.265, 1.155, 0.265, 1.18), ('c09a34', -0.265, 0.56, 0.265, 0.585),
                                       ('1e2022', 0.03, 0.9, 0.13, 1.01), ('cfd4d2', 0.02, 0.68, 0.14, 0.86)):
            m.paint('Plain', colour)
            m.quad((x0, y0, 0.254), (x1, y0, 0.254), (x1, y1, 0.254), (x0, y1, 0.254))
        m.place()
        # Plank on brackets along the east gable, where a vine used to climb.
        m.paint('Boards', '3f342c', turn=True)
        m.box(-e - 0.16, 1.79, -0.83, -e, 1.84, 4.75, 'r')
        for v in (-0.6, 0.7, 2.0, 3.3, 4.5):
            m.box(-e - 0.13, 1.66, v, -e, 1.79, v + 0.05, 'r')
        # Lamp in the corner towards the garden.
        m.paint('Plain', '2e2c2a')
        m.box(-e - 0.05, 3.05, -4.12, -e, 3.2, -4.02, 'r')
        m.beam((-e - 0.04, 3.16, -4.07), (-e - 0.3, 3.22, -4.07), 0.025, 0.025)
        m.tube((-e - 0.3, 3.1, -4.07), (-e - 0.3, 3.24, -4.07), 0.075, 7, 0.03, cap=True)
        # Bracket of the power line on the west gable: two bars, a tie, insulators, loops of cable.
        v = 1.29
        m.paint('Plain', '2f2b29')
        for y in (6.08, 5.58):
            m.box(e, y - 0.02, v - 0.02, e + 0.66, y + 0.02, v + 0.02, 'l')
            m.box(e - 0.01, y - 0.09, v - 0.05, e + 0.02, y + 0.09, v + 0.05, 'l')
        m.box(e + 0.05, 5.58, v - 0.015, e + 0.08, 6.08, v + 0.015, 'ud')
        for x in (0.22, 0.42, 0.6):
            for y, colour in ((5.6, '3b2a24'), (6.1, 'd5d3cb')):
                m.paint('Plain', colour)
                m.tube((e + x, y, v), (e + x, y + 0.09, v), 0.028, 6, 0.02, cap=True)
        m.paint('Plain', '26282a')
        for x, dip in ((0.22, 0.3), (0.42, 0.22), (0.6, 0.26)):
            loop = [(e + x - x * 0.4 * t, 6.12 - 0.45 * t - dip * math.sin(math.pi * t), v + 0.03) for t in (0, 0.25, 0.5, 0.75, 1)]
            for p, q in zip(loop, loop[1:]):
                m.tube(p, q, 0.009, 4)
        m.tube((e + 0.03, 5.6, v + 0.08), (e + 0.03, 4.05, v + 0.08), 0.02, 5)
        m.paint('Plain', 'b03a33')                 # a small red plate below it
        m.box(e, 1.2, 1.3, e + 0.04, 1.35, 1.7, 'l')
        x, z = self.world(e + 0.42, v)
        self.hooks.append((x, self.floor + 6.18, z))

    # -- towards the street ------------------------------------------------------------------------

    def along(self, u):
        """The point of the fence line that lies at `u`."""
        return u, self.LINE.intersection(LineString([(u, 0), (u, 20)])).y

    def street_fence(self):
        m = self.m
        for posts in ([1.68, 3.71, 5.79], [0.45 - 2.15 * k for k in range(20, -1, -1)]):
            self.fence('concrete_baluster', self.FENCE, [self.world(*self.along(u)) for u in posts], 1.4)
        # Around the bins, and beside the double gate, which stands further back.
        side, corner, inner, gate, far, west = (7.02, 9.64), (8.17, 9.69), (6.38, 7.46), (8.46, 7.42), (12.5, 7.42), (12.47, 9.4)
        for a, b in ((corner, gate), (inner, gate), (self.along(5.79), inner), (far, west)):
            self.fence('concrete_baluster', self.FENCE, [self.world(*a), self.world(*b)], 1.4)
        # The short panel beside the second wicket was cut to fit.
        wide = self.between(self.world(*side), self.world(*corner))
        baluster_slabs(Tinted(m, self.FENCE), -wide / 2 + 0.05, wide / 2 - 0.05)
        m.place()
        self.block(*self.world((side[0] + corner[0]) / 2, 9.66), wide, 0.12, 1.4, -self.angle)
        for (u, v), tall in ((self.along(5.79), 1.55), (self.along(1.68), 1.5), (self.along(0.45), 1.5), (side, 1.46), (corner, 1.5), (inner, 1.56), (gate, 1.58), (far, 1.58), (west, 1.52)):
            m.place(u, self.ground_at(u, v), v)
            baluster_post(m, 0, 0, tall, self.FENCE, (u, v) != side)
        # Black letterbox with a pitched lid, on the fence beside the first wicket.
        u, v = self.along(1.98)
        m.place(u, self.ground_at(u, v), v + 0.12, -0.09)
        m.paint('Plain', '1d1e20')
        m.box(-0.18, 1.0, -0.06, 0.18, 1.32, 0.1)
        for s in (-1, 1):
            towards(m, [(0, 1.5, 0.13), (0, 1.5, -0.08), (s * 0.23, 1.31, -0.08), (s * 0.23, 1.31, 0.13)], (s, 1, 0))
        m.face([(-0.18, 1.32, 0.1), (0.18, 1.32, 0.1), (0, 1.48, 0.1)])
        m.paint('Plain', '6d6a5e')
        for a, b, c, d in ((-0.12, 1.26, 0.12, 1.275), (-0.14, 1.03, 0.14, 1.04), (-0.05, 1.1, 0.05, 1.19)):
            m.quad((a, b, 0.104), (c, b, 0.104), (c, d, 0.104), (a, d, 0.104))
        # Red hydrant, and the plate on the fence that tells where it is.
        x, z = self.world(-16.2, 10.04)
        self.stand('hydrant_red', x, z, -self.angle, 0.85)
        self.block(x, z, 0.24, 0.24, 0.9)
        u, v = self.along(-16.35)
        m.place(u, self.ground_at(u, v), v + 0.05, 0.06)
        for y0, y1, tint in ((0.98, 1.14, 'eceae4'), (1.14, 1.36, 'c23a33')):
            m.paint('Plain', tint)
            m.box(-0.1, y0, 0.0, 0.1, y1, 0.012, 'b')
        m.place()

    def leaf(self, left, right, high, fields, foot=None):
        """A wing of a gate between two points (u, v): boards laid aslant in each of its fields.

        `fields` lists the way the boards climb, +1 to the right; `foot` adds a band of short upright ones."""
        m, r, low, stile = self.m, random.Random(left[0] * 7), 0.32, 0.1
        w = math.dist(left, right) / 2
        u, v = (left[0] + right[0]) / 2, (left[1] + right[1]) / 2
        m.place(u, self.ground_at(u, v), v, math.atan2(left[1] - right[1], right[0] - left[0]))
        shade = lambda: mix(self.GATE, r.choice(['74433a', '4a2825', '6b5c3e', '5e332c', '665c42']), r.uniform(0.2, 0.7))

        def rail(x0, y0, x1, y1, skip=''):
            m.paint('Plain', mix(self.GATE, '000000', r.uniform(0.0, 0.12)))
            m.box(x0, y0, -0.03, x1, y1, 0.03, skip)
        base = low if foot is None else foot
        rail(-w, base, -w + stile, high + 0.05)
        rail(w - stile, base, w, high + 0.05)
        for y in (high - 0.09, low):
            rail(-w + stile, y, w - stile, y + 0.09, 'lr')
        x0, x1 = -w + stile, w - stile
        for k, climb in enumerate(fields):
            a, b = x0 + (x1 - x0) * k / len(fields), x0 + (x1 - x0) * (k + 1) / len(fields)
            if k:
                rail(a - 0.045, low + 0.09, a + 0.045, high - 0.09, 'ud')
            opening = box(a, low + 0.09, b, high - 0.09)
            tall, step = high - low, 0.215
            for j in range(int((b - a + tall) / step) + 1):
                s = (a if climb > 0 else b) + climb * (j * step - tall)
                board = orient(Polygon([(s, low), (s + climb * 0.125, low), (s + climb * (0.125 + tall), high), (s + climb * tall, high)])).intersection(opening)
                if board.geom_type != 'Polygon' or board.area < 0.004:
                    continue
                m.paint('Plain', shade())
                m.flat(board, lambda x, y: (x, y, 0.012), 1)
                m.flat(board, lambda x, y: (x, y, -0.012), -1)
                ring = list(orient(board).exterior.coords)
                for (p, q), (c, d) in zip(ring, ring[1:]):
                    if abs(c - p) > 0.05 and abs(d - q) > 0.05:         # the long edges
                        towards(m, [(p, q, 0.012), (c, d, 0.012), (c, d, -0.012), (p, q, -0.012)], (d - q, p - c, 0))
        if foot is not None:
            count = int((x1 - x0) / 0.125)
            for k in range(count):
                x = x0 + (k + 0.5) / count * (x1 - x0)
                m.paint('Plain', shade())
                m.box(x - 0.042, foot, -0.012, x + 0.042, low, 0.012, 'u')
        m.place()

    def gates(self):
        """Brown gates of slanting boards: a wicket to the porch, one to the bins, two wings for the yard."""
        m = self.m
        porch = self.along(0.45), self.along(1.68)
        self.leaf((porch[0][0] + 0.09, porch[0][1]), (porch[1][0] - 0.09, porch[1][1]), 1.36, (1,))
        self.leaf((5.89, 9.63), (6.93, 9.64), 1.36, (1,))
        self.leaf((8.57, 7.42), (10.49, 7.42), 1.4, (-1, 1), 0.1)
        self.leaf((10.55, 7.42), (12.4, 7.42), 1.4, (-1, 1), 0.1)
        m.place(10.52, self.ground_at(10.52, 7.42), 7.42)
        m.paint('Plain', mix(self.GATE, '000000', 0.1))
        m.box(-0.045, 0.05, 0.0, 0.045, 1.5, 0.055, 'd')
        m.place()
        for (u0, v0), (u1, v1) in (porch, ((5.79, 9.62), (7.02, 9.64)), ((8.46, 7.42), (12.5, 7.42))):
            self.block(*self.world((u0 + u1) / 2, (v0 + v1) / 2), math.dist((u0, v0), (u1, v1)), 0.12, 1.4, -self.angle + math.atan2(v0 - v1, u1 - u0))

    def neighbour(self):
        """Front of no. 92: dark boards between white pillars, tall thujas, a blue spruce and a green one."""
        m, posts, dark = self.m, self.PILLARS, '59564c'
        for k, (x, z) in enumerate(posts):
            self.pen(x, z, math.pi - 0.6)
            m.paint('Plaster', 'e2e1dc')
            m.box(-0.18, -0.4, -0.18, 0.18, 1.24, 0.18, 'ud')
            m.paint('Plain', '4a332b')
            m.box(-0.19, 1.24, -0.19, 0.19, 1.3, 0.19, 'ud')
            m.paint('Plain', '3b3c3f')
            m.box(-0.22, 1.3, -0.22, 0.22, 1.35, 0.22, 'u')
            rim = [(-0.22, 1.35, 0.22), (0.22, 1.35, 0.22), (0.22, 1.35, -0.22), (-0.22, 1.35, -0.22)]
            for p, q in zip(rim, rim[1:] + rim[:1]):
                m.face([p, q, (0, 1.42, 0)])
            if k in (0, 3, 4):                     # small lamps by the wicket and at the corner
                m.paint('Plain', '232527')
                m.box(-0.05, 1.02, 0.18, 0.05, 1.12, 0.24, 'b')
                m.paint('Plain', 'c9cbc2')
                m.box(-0.045, 0.97, 0.18, 0.045, 1.02, 0.23, 'b')
            self.block(x, z, 0.36, 0.36, 1.4, math.pi - 0.6)
        self.fence('slats_upright', dark, posts[:4], 1.3)
        # A short stretch cut to fit; before it a wicket, with the letterbox and the bell beside it.
        wide = self.between(posts[4], posts[5])
        upright_boards(Tinted(m, dark), -wide / 2 + 0.18, wide / 2 - 0.18)
        m.paint('Plain', '3f5148')
        m.box(-0.46, 0.62, 0.05, -0.1, 1.0, 0.24, 'b')
        m.paint('Plain', 'c9ccca')
        m.box(-0.36, 1.02, 0.05, -0.2, 1.2, 0.12, 'b')
        self.block((posts[4][0] + posts[5][0]) / 2, (posts[4][1] + posts[5][1]) / 2, wide, 0.12, 1.3, math.atan2(posts[4][1] - posts[5][1], posts[5][0] - posts[4][0]))
        wide = self.between(posts[3], posts[4])
        uprights(Tinted(m, dark), -wide / 2 + 0.2, wide / 2 - 0.2, 0.06, 1.28)
        m.paint('Plain', mix(dark, '000000', 0.2))
        for y in (0.4, 0.98):
            m.box(-wide / 2 + 0.2, y, -0.04, wide / 2 - 0.2, y + 0.06, -0.01, 'f')
        self.block((posts[3][0] + posts[4][0]) / 2, (posts[3][1] + posts[4][1]) / 2, wide, 0.1, 1.3, math.atan2(posts[3][1] - posts[4][1], posts[4][0] - posts[3][0]))
        # Plastered wall that turns in towards the neighbour's drive.
        for a, b in ((posts[5], (-27.6, 147.5)), ((-27.6, 147.5), (-28.5, 149.3))):
            wide = self.between(a, b)
            m.paint('Plaster', 'dddcd6')
            m.box(-wide / 2, -0.4, -0.12, wide / 2, 1.22, 0.12, 'ud')
            m.paint('Plain', '3c2a24')
            m.box(-wide / 2 - 0.12, 1.22, -0.18, wide / 2 + 0.12, 1.29, 0.18)
            self.block((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, wide, 0.3, 1.3, math.atan2(a[1] - b[1], b[0] - a[0]))
        m.place()
        # The hedge along the boundary: thujas as tall as the eaves, planted a metre apart.
        r = random.Random(31)
        greens = ['a4ab90', '99a388', 'b0b698']
        line = LineString([(-17.0, 158.9), (-19.7, 166.0), (-22.6, 174.4), (-24.1, 178.6), (-26.0, 188.0), (-27.4, 197.8)])
        n = int(line.length / 0.98)
        for k in range(n + 1):
            p = line.interpolate(k / n, normalized=True)
            tall, wide = r.uniform(1.14, 1.34) if k > 5 else r.uniform(1.0, 1.2), r.uniform(0.78, 0.95)
            self.stand('thuja_big', p.x + r.uniform(-0.12, 0.12), p.y + r.uniform(-0.12, 0.12), r.uniform(0, 6), (wide, tall, wide), r.choice(greens))
        (x0, z0), (x1, z1) = line.coords[0], line.coords[2]
        self.block((x0 + x1) / 2, (z0 + z1) / 2, math.dist((x0, z0), (x1, z1)), 0.7, 3.0, math.atan2(z0 - z1, x1 - x0))
        # Behind the boards: thujas in groups and the two spruces.
        for x, z, tall, wide in ((-25.4, 150.7, 1.25, 1.0), (-25.5, 151.7, 1.2, 0.95), (-26.2, 152.9, 1.1, 0.95), (-22.7, 152.2, 1.3, 1.0), (-21.2, 152.9, 1.36, 1.05), (-22.8, 152.9, 1.2, 1.0),
                                 (-23.5, 153.7, 1.12, 0.95), (-20.5, 153.8, 1.42, 1.05), (-18.3, 154.9, 1.05, 0.9), (-17.7, 155.8, 1.0, 0.9), (-17.6, 156.7, 1.12, 0.92), (-18.2, 157.9, 1.18, 0.95),
                                 (-16.9, 157.5, 1.0, 0.85), (-19.3, 154.6, 1.15, 0.95), (-29.3, 150.6, 0.8, 0.8), (-28.4, 151.1, 0.75, 0.75), (-27.6, 151.6, 0.78, 0.8), (-26.9, 152.3, 0.85, 0.8)):
            self.stand('thuja_big', x, z, x * 3, (wide, tall, wide), r.choice(greens))
        for x, z, scale, tint in ((-20.5, 157.6, (1.1, 1.16, 1.1), 'a9c6cf'), (-20.6, 162.0, (1.35, 0.98, 1.35), 'aab69a')):
            self.stand('spruce', x, z, x, scale, tint)
            self.block(x, z, 0.5, 0.5, 3)

    def street_side(self):
        """Verge between the fence and the sidewalk: lamps, the post with the hundreds of metres, long grass."""
        r = random.Random(12)
        face = -self.angle
        for x, z in (self.world(-13.0, 9.98), (-16.3, 152.6), (38.6, 169.6)):
            self.stand('lamp_bent', x, z, face)
            self.block(x, z, 0.2, 0.2, 4)
        self.stand('road_post', -18.6, 152.1, face + 0.2)
        # The strip is never mown short: rows of tufts, lower towards the sidewalk.
        line = [self.world(*self.along(u)) for u in (-42.4, -38, -28, -18, -13.6, -9, -6, -1.7, 5.79)]
        line += [self.world(u, v) for u, v in ((8.17, 9.75), (8.5, 7.5), (12.4, 7.5), (12.55, 9.5))] + self.PILLARS[:5]
        path = LineString(line)
        self.lawns.append((path.buffer(2.6, cap_style='flat'), '6f7643'))
        for out, gap, low, high in ((0.16, 0.36, 0.8, 1.2), (0.5, 0.44, 0.65, 1.0), (0.95, 0.52, 0.5, 0.8), (1.4, 0.56, 0.36, 0.62), (1.85, 0.62, 0.28, 0.5)):
            for k in range(int(path.length / gap)):
                s = (k + r.random()) * gap
                p, q = path.interpolate(s), path.interpolate(s + 0.3)
                d = math.dist((p.x, p.y), (q.x, q.y)) or 1
                off, size = out + r.uniform(-0.12, 0.2), r.uniform(low, high)
                self.stand('tuft', p.x - (q.y - p.y) / d * off, p.y + (q.x - p.x) / d * off, r.uniform(0, 3), (size * 1.3 + 0.15, size, size * 1.3 + 0.15), r.choice(['b4cdaa', 'a3c096', 'c2d3a8', 'adc79c']))
        for u, v in ((9.6, 8.7), (10.6, 9.1), (11.7, 8.5), (11.9, 10.1), (9.0, 10.2), (3.4, 10.3), (-2.2, 9.9), (-7.6, 9.9), (-12.4, 10.5), (-20.0, 10.6), (-27.0, 10.9), (13.6, 10.7), (16.8, 11.6), (19.9, 12.7)):
            self.stand('dandelions', *self.world(u + r.uniform(-0.4, 0.4), v + r.uniform(-0.2, 0.2)), r.uniform(0, 6), r.uniform(0.9, 1.3))

    # -- the plot ----------------------------------------------------------------------------------

    def grounds(self):
        turn, e, h = self.angle, self.EDGE, self.HALF
        # Slabs from the wicket to the porch.
        path = LineString([(1.06, 9.1), (1.12, 7.9), (2.35, 7.2), (2.4, 5.8), (1.4, 5.75)])
        for k in range(int(path.length / 0.52)):
            p = path.interpolate(0.3 + k * 0.52)
            self.pave(self.patch(box(p.x - 0.36, p.y - 0.23, p.x + 0.36, p.y + 0.23).exterior.coords), ('Concrete', 'aaa69b' if k % 2 else 'b4b0a5'), 0.035, turn)
        # A narrow apron around the walls.
        for u0, v0, u1, v1 in ((-e - 0.5, -h - 0.5, e, -h), (-e - 0.5, -h, -e, h), (-e - 0.5, h, -1.3, h + 0.5)):
            self.pave(self.patch(box(u0, v0, u1, v1).exterior.coords), ('Concrete', '9b978c'), 0.03, turn)
        # Trodden places behind the house and between the piles.
        for x, z, a, b, seed in ((-6.6, 174.9, 1.6, 1.0, 1), (-20.5, 185.0, 1.6, 4.4, 2), (-13.6, 184.2, 1.5, 3.0, 3), (4.6, 177.4, 2.2, 1.3, 5), (9.2, 170.4, 2.6, 2.1, 9)):
            self.pave(blob(x, z, a, b, seed, 0.2), ('Soil', '7c7748'), 0.02)

    def heap(self, x, z, across, along, tall, colours, seed, count, brick=(0.25, 0.065, 0.12), turn=0.3):
        """A low mound with bricks (or boards) lying on it every which way."""
        m, r = self.m, random.Random(seed)
        self.pen(x, z, turn)
        m.paint('Soil', mix(colours[0], '5a5040', 0.5))
        ring = [(math.cos(k / 9 * 2 * math.pi) * across, math.sin(k / 9 * 2 * math.pi) * along) for k in range(9)]
        for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
            towards(m, [(a, -0.1, b), (c, -0.1, d), (c * 0.45, tall * 0.8, d * 0.45), (a * 0.45, tall * 0.8, b * 0.45)], (a + c, across, b + d))
        m.face([(a * 0.45, tall * 0.8, b * 0.45) for a, b in ring[::-1]])
        for _ in range(count):
            a, q = r.uniform(0, 6.28), math.sqrt(r.random())
            px, pz = math.cos(a) * q * across, math.sin(a) * q * along
            y = tall * min(0.8, 1.45 * (1 - q)) + r.uniform(0.0, 0.05) + brick[1] / 2
            way, lean, half = r.uniform(0, 6.28), r.uniform(-0.35, 0.35), brick[0] * r.uniform(0.35, 0.5)
            dx, dz = math.cos(way) * half, math.sin(way) * half
            m.paint('Plain', r.choice(colours))
            m.beam((px - dx, y - lean * half, pz - dz), (px + dx, y + lean * half, pz + dz), brick[2], brick[1])
        m.place()
        self.block(x, z, across * 1.5, along * 1.5, 0.6)

    def garden(self):
        m, r = self.m, random.Random(3)
        red = ['a5503c', '94452f', 'b8634b', '8a4030', 'c07a62']
        grey = ['8f887a', 'a39b8b', '7a7365', 'b3ab9b', '6d675b']
        # Bricks and boards left from building: along the hedge and in the grass.
        self.heap(-21.0, 182.6, 1.0, 2.0, 0.75, red, 1, 95)
        self.heap(-21.6, 187.6, 0.85, 1.7, 0.6, red, 2, 70)
        self.heap(-12.2, 181.9, 1.1, 1.4, 0.7, grey, 5, 34, (1.9, 0.05, 0.14), 0.2)
        self.heap(-13.6, 186.3, 0.9, 1.5, 0.55, grey, 6, 28, (1.9, 0.05, 0.14), 0.2)
        for x, z, turn in ((-20.4, 185.2, 0.3), (-22.2, 190.4, 1.7)):
            self.stand('pallet_bricks', x, z, turn)
            self.block(x, z, 1.2, 0.8, 0.8, turn)
        for x, z, turn in ((-16.0, 190.9, 0.2), (-13.7, 191.0, 1.4)):         # empty pallets
            self.pen(x, z, turn)
            for level in range(4):
                y = 0.02 + level * 0.145
                m.paint('Boards', r.choice(grey), turn=True)
                m.box(-0.6, y, -0.4, 0.6, y + 0.025, 0.4, 'd')
                for q in (-0.38, 0.0, 0.32):
                    m.box(-0.6, y + 0.025, q, 0.6, y + 0.145, q + 0.08, 'du')
            self.block(x, z, 1.2, 0.8, 0.6, turn)
        # Two small beds framed with boards, further back.
        for x, z, turn, tint in ((-12.2, 200.0, 0.2, '6e5540'), (-9.1, 201.6, 0.3, '7a624a')):
            self.pen(x, z, turn)
            m.paint('Boards', '8a7a62', turn=True)
            for a, b, c, d in ((-1.0, -0.8, 1.0, -0.75), (-1.0, 0.75, 1.0, 0.8), (-1.0, -0.75, -0.95, 0.75), (0.95, -0.75, 1.0, 0.75)):
                m.box(a, -0.1, b, c, 0.26, d, 'd')
            m.paint('Soil', tint)
            m.quad((-0.95, 0.19, 0.75), (0.95, 0.19, 0.75), (0.95, 0.19, -0.75), (-0.95, 0.19, -0.75))
            for k in range(8):
                self.stand('pot_perennial', x + r.uniform(-0.7, 0.7), z + r.uniform(-0.5, 0.5), r.uniform(0, 6), r.uniform(0.6, 0.9), r.choice(['c8d68a', 'b6cc7e', 'e0c878']), 0.02)
        # Behind the house: a ring of concrete with flowers, a white one, a bench, a barrel under the pipe.
        for u, v, radius, tall, colour, plant in ((-2.3, -6.0, 0.5, 0.42, 'a9a69c', 'f0b8c0'), (-0.7, -7.9, 0.36, 0.34, 'e9e9e4', 'e8d070')):
            self.tub(*self.world(u, v), radius, radius, tall, colour)
            x, z = self.world(u, v)
            for k in range(5):
                self.stand('pot_perennial', x + math.cos(k * 1.3) * radius * 0.45, z + math.sin(k * 1.3) * radius * 0.45, k, 0.8, plant, tall - 0.24)
        self.stand('bench', *self.world(4.2, -5.7), -self.angle + math.pi, (0.9, 1, 1))
        m.place(6.7, self.ground_at(6.7, -5.6), -5.6)
        lathe(m, [(0.27, 0.0, '2f5f8a'), (0.3, 0.3, '35689a'), (0.3, 0.62, '2f5f8a'), (0.27, 0.9, '35689a'), (0.24, 0.9, '1c2c38'), (0.01, 0.86, '1c2c38')], sides=12)
        # Where the east wall meets the garden: red flowers, white tubs, a white table with chairs.
        for k, (x, z, tint, size) in enumerate(((2.9, 175.2, 'd8605a', 0.9), (3.6, 175.8, 'e0837a', 0.8), (4.4, 175.6, 'd8605a', 0.85), (5.2, 176.3, 'f0ece6', 0.8), (3.2, 176.7, 'd8605a', 0.75),
                                                (4.5, 176.9, 'e6a4a8', 0.85), (5.7, 175.4, 'e0837a', 0.8))):
            self.stand('pot_perennial', x, z, k, size, tint)
        for x, z in ((2.3, 176.0), (6.2, 176.2)):
            self.tub(x, z, 0.2, 0.28, 0.42, 'f0f0ec')
            self.stand('pot_perennial', x, z, 1.0, 0.8, 'd8605a', 0.16)
        self.chairs(7.4, 178.6)
        self.fence('mesh', '7d8a7f', [self.world(-42.6, 10.33), (38.6, 173.8), (35.0, 187.3), (31.4, 196.8), (28.2, 207.2)], 1.3)
        self.fence('mesh', '8c918d', [(-27.4, 198.6), (-28.2, 210.2)], 1.3)

    def tub(self, x, z, foot, top, tall, colour):
        """A round tub filled with soil."""
        self.pen(x, z)
        lathe(self.m, [(foot, -0.1, colour), (top, tall, mix(colour, 'ffffff', 0.2)), (top * 0.84, tall, mix(colour, '000000', 0.15)), (top * 0.84, tall - 0.07, '6b543e'), (0.01, tall - 0.05, '6b543e')], sides=12)
        self.m.place()

    def chairs(self, x, z):
        """White plastic table and two stacking chairs."""
        m = self.m
        self.pen(x, z, 0.4)
        m.paint('Plain', 'efefeb')
        ring = [(math.cos(k / 12 * 2 * math.pi) * 0.5, math.sin(k / 12 * 2 * math.pi) * 0.5) for k in range(12)]
        m.plan(Polygon(ring), 0.68, 0.71)
        m.face([(a, 0.68, b) for a, b in ring])
        for s in (-1, 1):
            for t in (-1, 1):
                m.beam((s * 0.24, 0.69, t * 0.24), (s * 0.34, 0.0, t * 0.34), 0.045, 0.045)
        for a in (0.4, 2.7):
            self.pen(x + math.sin(a) * 0.95, z + math.cos(a) * 0.95, a)
            m.paint('Plain', 'f2f2ee')
            m.box(-0.23, 0.4, -0.23, 0.23, 0.43, 0.22)
            back = [(-0.23, 0.43, 0.2), (0.23, 0.43, 0.2), (0.21, 0.86, 0.3), (-0.21, 0.86, 0.3)]
            m.face(back[::-1])
            m.face([(p, q, d + 0.012) for p, q, d in back])
            for s in (-1, 1):
                m.box(s * 0.24 - 0.02, 0.6, -0.2, s * 0.24 + 0.02, 0.63, 0.24)
                for t in (-0.2, 0.2):
                    m.beam((s * 0.21, 0.4, t), (s * 0.25, 0.0, t * 1.15), 0.035, 0.035)
        m.place()

    def plants(self):
        r = random.Random(8)
        for kind, x, z, wide, tall, tint in (('fruit', 15.2, 177.9, 1.15, 1.2, 'eef4d6'), ('fruit', 30.0, 175.2, 1.1, 1.15, 'f4f4de'), ('oak', 28.8, 182.3, 0.98, 0.86, 'e2ecc6'),
                                             ('maple', 33.6, 191.7, 0.95, 0.85, 'e8f0cc'), ('birch', 36.0, 201.3, 1.1, 0.95, 'f0f4da'), ('fruit', -4.2, 183.0, 1.3, 1.25, 'f6f6e6'),
                                             ('fruit', -6.5, 191.2, 1.1, 1.15, 'e6eecb'), ('fruit', 1.7, 193.1, 1.3, 1.15, 'eef6cc'), ('fruit', 9.1, 194.3, 1.0, 1.05, 'f4f6e6'),
                                             ('shrub', -15.9, 171.9, 0.9, 1.3, 'd6caa6'), ('shrub', -16.7, 174.0, 1.0, 1.5, 'd2c49c'), ('shrub', 40.0, 171.6, 1.2, 1.2, 'e4eccb')):
            self.stand(kind, x, z, x + z, (wide, tall, wide), tint)
            if kind != 'shrub':
                self.block(x, z, 0.36, 0.36, 3)
        # Taller grass under the trees, along the walls and around the piles.
        spots = [(x + r.gauss(0, s), z + r.gauss(0, s)) for x, z, s, n in ((15, 178, 1.6, 26), (29, 181, 2.6, 44), (-4, 183, 1.6, 26), (1.6, 193, 1.8, 26), (-20.4, 184, 1.8, 40),
                                                                         (-13, 184, 2.0, 40), (-15.5, 190, 1.6, 24), (-11, 200.6, 1.8, 24), (34, 192, 2.4, 30)) for _ in range(n)]
        for n, u0, u1, v0, v1 in ((26, 11.4, 11.8, -10, 0), (34, 7.7, 11.6, 0.4, 7.0), (12, 8.3, 10.9, 0.2, 0.6), (18, -8.5, -8.1, -4.6, 4.8), (14, -7, -1.4, 5.5, 5.9), (12, 2.6, 7.2, 5.1, 5.5)):
            spots += [self.world(r.uniform(u0, u1), r.uniform(v0, v1)) for _ in range(n)]
        for x, z in spots:
            size = r.uniform(0.6, 1.1)
            self.stand('tuft', x, z, r.uniform(0, 3), (size, size * r.uniform(0.9, 1.3), size), r.choice(['f2f6dc', 'e4eccb', 'f6f0c8', 'e6d9a8']))
