"""The house at Plac Jana Pawła II 3 in Czernica, with its garden, gate, lane and the lorry in front."""
import math
import random

import shapely
from shapely.geometry import LineString, Polygon

from kit import REVEAL, reveal
from kit_garden import lathe
from meshkit import cross, mix, towards, unit
from placekit import DOWN, Place, Slope, blob, disc, drops, face_of, place, roof, smooth, strip, twigs, verge, window
from shells import ridge_cap


@place
class House(Place):
    """White one-and-a-half-storey house under a carmine roof, its gable to the street: cross gable
    and roof terrace on the garden side, a low hipped wing behind, graphite gate and panel fence."""

    name = 'plac_jana_pawla_3'
    ids = ('47612ed0', '7ac159ac', '5c69f01e')
    centre, angle = (133.57, 97.34), math.atan2(0.306, 0.952)      # u runs towards the street, v to the garden
    area = Polygon([(150.4, 79.0), (147.2, 92.6), (145.2, 100.6), (144.2, 105.6), (143.4, 110.6), (142.8, 115.4), (138.0, 114.4), (134.6, 114.4),
                    (120.4, 112.4), (112.0, 109.8), (97.4, 105.6), (88.8, 102.6), (91.8, 93.4), (95.6, 79.0)]).union(
        Polygon([(97.0, 105.4), (112.0, 109.6), (120.4, 112.2), (138.0, 114.2), (138.4, 118.2), (120.0, 116.4), (97.0, 109.2)])).union(
        Polygon([(118.6, 118.4), (131.6, 122.7), (132.6, 128.2), (117.4, 125.6)]))

    WALL, PLINTH, TILE, BOARD, GUTTER, FRAME = 'eeefee', '7d8794', 'b0686c', '4e2a26', '4a3630', 'f4f4f1'
    EDGE, HALF, TAN, RIDGE = 7.885, 4.08, 0.974, 8.03              # half length, half width, slope and height of the main block
    CROSS, CROSS_HALF, CROSS_TOP, CROSS_TAN = 0.7, 2.0, 7.28, 0.966
    GRAPHITE = '3f434a'

    def build(self):
        self.main_walls()
        self.main_roof()
        self.chimneys()
        self.cross_gable()
        self.terrace()
        self.porch()
        self.wing()
        self.garage()
        self.gate()
        self.street_side()
        self.garden()
        self.yard()
        self.pole()

    def under(self, v):
        """Height of the underside of the main roof."""
        return self.RIDGE - self.TAN * abs(v)

    def over(self, v):
        return self.under(v) + 0.1

    # -- main block --------------------------------------------------------------------------------

    def main_walls(self):
        m, e, h = self.m, self.EDGE, self.HALF
        bands = [(0.54, 'Plaster', self.PLINTH), (99, 'Plaster', self.WALL)]
        rect = (-e, -h, e, h)
        eaves = self.under(h)
        net, dim = 'dfe4e4', '9aa6ab'
        # The gable towards the street; s runs from the garden side to the north.
        gable = face_of(*rect, 'e')
        window(m, gable, h - 0.02, 3.93, 1.64, 1.22, (0.6,), (), glass='2d373e',
               curtain=[(0.05, 0.5, 0.58, 0.95, net), (0.05, 0.05, 0.58, 0.5, dim), (0.63, 0.05, 0.95, 0.95, dim)])
        window(m, gable, h + 2.42, 1.29, 0.70, 1.15, (), (), muntins=(2, 4, 'b08d43'), curtain=[(0.08, 0.05, 0.92, 0.3, 'c9b878')])
        gable.draw(m, [(0, -DOWN), (2 * h, -DOWN), (2 * h, eaves), (h, self.RIDGE), (0, eaves)], bands)
        for r, colour, out in ((0.12, 'd2d3d1', 0.012), (0.085, 'a9acab', 0.018), (0.06, '6f7475', 0.02)):
            disc(m, gable, h - 0.06, 6.62, r, colour, out)
        # The garden side carries the wall of the cross gable, flush with it.
        south = face_of(*rect, 's')
        window(m, south, e + 0.97, 3.1, 0.66, 2.0, (), (), glass='222a30', thick=0.06, sill=None)
        window(m, south, e - 1.6, 0.05, 1.7, 2.15, (0.5,), (), glass='262f35', sill=None)
        window(m, south, e + 5.7, 0.95, 1.3, 1.25, (0.5,), (), glass='2a343b')
        window(m, south, e - 5.6, 0.95, 1.4, 1.3, (0.5,), (), glass='2a343b')
        south.open(e + 3.7, 0.05, 1.05, 2.1, '3f2a20')
        c, w, top = self.CROSS, self.CROSS_HALF, self.CROSS_TOP
        south.draw(m, [(0, -DOWN), (2 * e, -DOWN), (2 * e, eaves), (e + c + w, eaves), (e + c + w, top - w * self.CROSS_TAN), (e + c, top),
                       (e + c - w, top - w * self.CROSS_TAN), (e + c - w, eaves), (0, eaves)], bands)
        north = face_of(*rect, 'n')
        for u in (-4.8, 0.4, 5.2):
            window(m, north, e - u, 1.15, 1.2, 1.2, (0.5,), (), glass='2a343b')
        north.draw(m, [(0, -DOWN), (2 * e, -DOWN), (2 * e, eaves), (0, eaves)], bands)
        west = face_of(*rect, 'w')
        west.draw(m, [(0, -DOWN), (2 * h, -DOWN), (2 * h, eaves), (h, self.RIDGE), (0, eaves)], bands)
        self.solid(-e, -h, e, h, 7.5)

    def main_roof(self):
        m, h = self.m, 4.3
        a, b = -self.EDGE - 0.2, self.EDGE + 0.2
        c, w = self.CROSS, self.CROSS_HALF
        valley = lambda u: (self.RIDGE - self.CROSS_TOP + self.CROSS_TAN * abs(u - c)) / self.TAN      # where both roofs meet
        at = lambda u, v: (u, self.over(v), v)
        south = roof(m, [at(a, h), at(c - w, h), at(c - w, valley(c - w)), at(c, valley(c)), at(c + w, valley(c + w)), at(c + w, h), at(b, h), at(b, 0), at(a, 0)],
                     self.TILE, under='6a4a3c')
        north = roof(m, [at(b, -h), at(a, -h), at(a, 0), at(b, 0)], self.TILE, under='6a4a3c')
        for u, out in ((b, 1), (a, -1)):
            for v in (h, -h):
                verge(m, (u + out * 0.012, self.over(v), v), (u + out * 0.012, self.over(0) + 0.03, 0), (out, 0, 0), self.BOARD)
        m.paint('RoofSheet', mix(self.TILE, '3a1512', 0.12))
        ridge_cap(m, (a, self.over(0), 0), (b, self.over(0), 0), 0.17, 0.07)
        # Skylights with dark frames, one in each slope.
        for slope, u, v0, v1 in ((south, 4.83, 3.39, 2.58), (north, 3.1, -3.0, -2.2)):
            s, t0 = slope.flat(at(u, v0))
            t1 = slope.flat(at(u, v1))[1]
            m.paint('Plain', '35383c')
            slope.frame(m, s - 0.38, t0, s + 0.38, t1, 0.11, 0.07)
            m.paint('Glass', '55646e')
            m.pane(*[slope.at(p, q, 0.095) for p, q in ((s - 0.32, t0 + 0.06), (s + 0.32, t0 + 0.06), (s + 0.32, t1 - 0.06), (s - 0.32, t1 - 0.06))])
        # Gutters end in downpipes at the corners towards the street.
        m.paint('Plain', self.GUTTER)
        y = self.over(h) - 0.05
        for u0, u1, v in ((a, c - w, h + 0.05), (c + w, b, h + 0.05), (a, b, -h - 0.05)):
            m.tube((u0, y, v), (u1, y, v), 0.06, 6)
        for v in (-1, 1):
            m.tube((self.EDGE - 0.12, y, v * (h + 0.05)), (self.EDGE - 0.12, y - 0.3, v * (self.HALF + 0.07)), 0.045, 6)
            m.tube((self.EDGE - 0.12, y - 0.3, v * (self.HALF + 0.07)), (self.EDGE - 0.12, 0.0, v * (self.HALF + 0.07)), 0.045, 6)
        # Icicle lights stay up all year along these eaves.
        drops(m, [(c + w + 0.1, y - 0.04, h + 0.02), (b, y - 0.04, h + 0.02)], 3)

    def chimneys(self):
        m = self.m

        def stack(u0, u1, v0, v1, foot, top, cap, soot):
            m.paint('Plaster', 'e6e5e1')
            m.box(u0, foot, v0, u1, top, v1, 'd')
            # Smoke stains: the taller, the nearer the corners.
            r = random.Random(u0)
            for wall in (face_of(u0, v0, u1, v1, side) for side in 'sewn'):
                for k in range(soot):
                    s, w, deep = r.uniform(0.1, wall.length - 0.1), r.uniform(0.08, 0.26), r.uniform(0.15, 0.6)
                    m.paint('Plain', r.choice(['4a4744', '35322f', '6f6a64', '8c8780']))
                    a, b = max(0.01, s - w / 2), min(wall.length - 0.01, s + w / 2)
                    m.face([wall.at(a, top - deep * 0.7, 0.006), wall.at((a + b) / 2, top - deep, 0.006), wall.at(b, top - deep * 0.6, 0.006), wall.at(b, top, 0.006), wall.at(a, top, 0.006)])
            m.paint('Concrete', cap)
            m.box(u0 - 0.06, top, v0 - 0.06, u1 + 0.06, top + 0.09, v1 + 0.06)
            m.paint('Plain', '2a2624')
            m.box(u0 + 0.12, top + 0.09, v0 + 0.1, u1 - 0.12, top + 0.1, v1 - 0.1, 'd')
        stack(-3.3, -2.3, -0.12, 0.46, 7.3, 8.66, '4d4a47', 9)
        stack(1.85, 2.4, -0.3, 0.55, 7.3, 8.62, '9c9a95', 3)
        m.paint('Seam', self.TILE)          # red flashing at the foot of the slender one
        for v0, v1 in ((-0.36, -0.28), (0.53, 0.61)):
            y = self.over(v1 if v1 > 0 else v0)
            m.box(1.8, y - 0.1, v0, 2.45, y + 0.16, v1, 'd')
        stack(-8.95, -8.4, -4.85, -4.3, 2.8, 4.35, '9c9a95', 2)

    def cross_gable(self):
        m, c, w, top = self.m, self.CROSS, self.CROSS_HALF, self.CROSS_TOP
        k, eave, front = self.CROSS_TAN, w + 0.2, self.HALF + 0.36
        y = lambda a: top + 0.1 - k * a
        meet = lambda a: (self.RIDGE - top + k * a) / self.TAN
        # Cheeks above the main roof, then the two slopes that run back into it.
        for s in (-1, 1):
            u = c + s * w
            m.paint('Plaster', self.WALL)
            low = self.under(self.HALF)
            towards(m, [(u, low - 0.05, self.HALF), (u, top - k * w, self.HALF), (u, top - k * w, meet(w))], (s, 0, 0))
        roof(m, [(c - eave, y(eave), meet(eave)), (c - eave, y(eave), front), (c, y(0), front), (c, y(0), meet(0))], self.TILE, under='6a4a3c')
        roof(m, [(c + eave, y(eave), front), (c + eave, y(eave), meet(eave)), (c, y(0), meet(0)), (c, y(0), front)], self.TILE, under='6a4a3c')
        for s in (-1, 1):
            verge(m, (c + s * eave, y(eave), front + 0.012), (c, y(0) + 0.03, front + 0.012), (0, 0, 1), self.BOARD)
            m.paint('Plain', mix(self.TILE, '3a1512', 0.25))      # valley gutter
            p, q = (c + s * eave, y(eave) + 0.03, meet(eave)), (c, y(0) + 0.03, meet(0))
            towards(m, [p, q, (q[0], q[1] + 0.015, q[2] - 0.14), (p[0] + s * 0.14, p[1] + 0.015, p[2])], (s * 0.3, 1, 0.5))
        m.paint('RoofSheet', mix(self.TILE, '3a1512', 0.12))
        ridge_cap(m, (c, y(0), meet(0) - 0.1), (c, y(0), front), 0.15, 0.07)
        # Ledge below the pediment; the pattern cut into it: a round hole, leaves and thin tendrils.
        wall = face_of(-self.EDGE, -self.HALF, self.EDGE, self.HALF, 's')
        m.paint('Plaster', 'dcdcda')
        m.box(c - w - 0.05, 5.37, self.HALF, c + w + 0.05, 5.45, self.HALF + 0.09, 'b')
        e = self.EDGE
        for r, colour, out in ((0.155, 'c3a27c', 0.012), (0.115, '3b3430', 0.018)):
            disc(m, wall, e + 0.76, 6.5, r, colour, out)
        for u, y0, turn in ((0.77, 6.15, 1.9), (1.12, 6.28, 1.2), (1.13, 5.97, 1.4), (0.79, 5.75, 1.8)):
            disc(m, wall, e + u, y0, 0.095, '4a403a', 0.014, 8, 0.055, turn)
        disc(m, wall, e + 0.94, 6.17, 0.07, 'a89d92', 0.014, 8)
        disc(m, wall, e + 0.94, 6.17, 0.04, 'eeefee', 0.018, 8)
        for points in (((0.34, 5.99), (0.6, 5.97), (0.8, 5.92), (0.94, 5.94)), ((0.5, 5.88), (0.7, 5.95)), ((1.2, 6.33), (1.29, 6.1), (1.25, 5.85), (1.08, 5.66)), ((0.93, 5.62), (0.98, 5.82), (0.95, 6.08))):
            strip(m, wall, [(e + u, y0) for u, y0 in points], 0.022, '948c85')
        # Satellite dish on the corner, turned to the south-south-east.
        centre, aim = (c - w + 0.2, 5.27, self.HALF + 0.42), unit((0.25, 0.42, 0.87))
        side = unit(cross((0, 1, 0), aim))
        up = cross(aim, side)
        ring = lambda r, out: [tuple(centre[i] + side[i] * math.cos(a) * r + up[i] * math.sin(a) * r + aim[i] * out for i in range(3)) for a in [j / 14 * 2 * math.pi for j in range(14)]]
        inner, outer = ring(0.24, -0.075), ring(0.42, 0.0)
        for j in range(14):
            i = (j + 1) % 14
            m.paint('Plain', 'a9adb0')
            m.quad(outer[j], outer[i], inner[i], inner[j])
            m.paint('Plain', '83888b')
            m.quad(outer[i], outer[j], inner[j], inner[i])
        m.paint('Plain', 'b3b7b9')
        m.face(inner)
        m.paint('Plain', '6d7275')
        m.face(inner[::-1])
        m.tube(tuple(centre[i] - aim[i] * 0.08 for i in range(3)), (c - w, 5.2, self.HALF), 0.022, 5)
        m.tube(outer[10], tuple(centre[i] + aim[i] * 0.42 for i in range(3)), 0.012, 4)
        m.box(centre[0] + aim[0] * 0.42 - 0.04, centre[1] + aim[1] * 0.42 - 0.04, centre[2] + aim[2] * 0.42 - 0.05, centre[0] + aim[0] * 0.42 + 0.04, centre[1] + aim[1] * 0.42 + 0.04, centre[2] + aim[2] * 0.42 + 0.05)

    # -- terrace and porch -------------------------------------------------------------------------

    def terrace(self):
        m = self.m
        u0, u1, v0, v1 = -3.2, 2.5, self.HALF, 6.95
        m.paint('Slabs', 'a9a49b')
        m.box(u0, 3.02, v0, u1, 3.08, v1, 'bd')
        m.paint('Plain', '3a3c3e')
        m.box(u0 - 0.03, 3.0, v0, u1 + 0.03, 3.05, v1 + 0.03, 'bud')
        m.paint('Plaster', 'b9bcbc')
        m.box(u0 + 0.02, 2.59, v0, u1 - 0.02, 3.0, v1 - 0.02, 'bu')
        # Light pillar under the corner next to the porch, timber for the rest.
        m.paint('Plaster', 'd7d8d5')
        m.box(1.92, -DOWN, 6.36, 2.46, 2.59, 6.9, 'du')
        m.paint('Boards', self.BOARD)
        m.box(u0 - 0.5, 2.36, v1 - 0.16, 1.92, 2.56, v1 - 0.02)
        for u in (-3.6, -1.7, 0.1):
            m.box(u, -DOWN, v1 - 0.17, u + 0.14, 2.36, v1 - 0.03, 'du')
        for u in (-3.6, -1.7):              # braces
            m.beam((u + 0.12, 1.85, v1 - 0.1), (u + 0.62, 2.38, v1 - 0.1), 0.08, 0.1)
        for u in (-3.4, -2.2, -1.0, 0.2, 1.4):
            m.box(u, 2.44, v0, u + 0.09, 2.59, v1 + 0.35, 'b')
        # Low paved floor below, with a doorstep.
        m.paint('Slabs', '9d9890')
        m.box(u0 - 0.4, -0.3, v0, 6.9, 0.05, v1 + 0.1, 'bd')
        m.paint('Plain', 'b7bcbd')          # steel flue of a stove
        m.tube((-2.05, 3.08, 4.75), (-2.05, 5.2, 4.75), 0.15, 12)
        m.tube((-2.05, 5.2, 4.75), (-2.05, 5.32, 4.75), 0.2, 12, 0.2, cap=True)
        m.paint('Plain', '8f9596')
        for y in (3.7, 4.45):
            m.tube((-2.05, y, 4.75), (-2.05, y + 0.05, 4.75), 0.157, 12)
        # A tall blue-grey vase, flower boxes, a white garden bench.
        lathe(m, [(0.13, 0.0, '66737f'), (0.17, 0.12, '6d7a87'), (0.26, 0.42, '74818e'), (0.22, 0.6, '6d7a87'), (0.1, 0.74, '5f6c78'), (0.14, 0.86, '74818e'), (0.17, 0.92, '3a4249'), (0.02, 0.88, '3a4249')], (1.93, 3.08, 6.55), 12)
        for s in (-1, 1):
            m.paint('Plain', '66737f')
            m.tube((1.93 + s * 0.11, 3.86, 6.55), (1.93 + s * 0.24, 3.74, 6.55), 0.018, 5)
            m.tube((1.93 + s * 0.24, 3.74, 6.55), (1.93 + s * 0.24, 3.56, 6.55), 0.018, 5)
        self.put('flower_box', 0.97, 3.08, 6.62, 0.0, (0.95, 1.2, 1), 'd98a86')
        self.put('flower_box', -1.35, 3.08, 6.62, 0.0, (1.0, 1.2, 1), 'd9a0a4')
        self.put('flower_box', -2.55, 3.08, 6.62, 0.0, (0.95, 1.35, 1), 'f1ece9')
        self.put('pot_shrub', -2.95, 3.08, 5.7, 0.4, (0.8, 0.75, 0.8), '9db36a')
        self.bench(-0.35, 3.08, 5.95, 0.15)
        self.bench(-0.75, 3.08, 5.0, 2.9)
        self.put('pot_perennial', 1.93, 3.78, 6.55, 0.3, (0.9, 0.75, 0.9), 'e8707a')
        # Vines climb the posts and hang from the beam.
        twigs(m, [(-3.6, 6.95), (1.9, 6.95)], 1.6, 3.0, 0.22, ['6f5640', '66703e', '7a6248', '59683a'], 11, 6)
        for u in (-3.5, -1.6, 0.2):
            twigs(m, [(u - 0.25, 6.95), (u + 0.3, 6.95)], 0.0, 2.5, 0.25, ['6f5640', '63703c', '7a6248'], int(u * 10), 16)
        self.solid(1.9, 6.35, 2.5, 6.95, 3.0)

    def bench(self, u, y, v, yaw):
        """White cast garden chair, wide enough for two."""
        m = self.m
        m.place(u, y, v, yaw)
        m.paint('Plain', 'eeeeea')
        for k in range(4):
            m.box(-0.42, 0.42, -0.2 + k * 0.11, 0.42, 0.445, -0.12 + k * 0.11)
        for x in (-0.42, 0.42):
            for z in (-0.2, 0.22):
                m.box(x - 0.016, 0, z - 0.016, x + 0.016, 0.43, z + 0.016, 'ud')
            m.box(x - 0.016, 0.43, -0.22, x + 0.016, 0.9, -0.19, 'd')
            m.box(x - 0.016, 0.62, -0.2, x + 0.016, 0.645, 0.22)
        m.box(-0.42, 0.88, -0.225, 0.42, 0.92, -0.185)
        for k in range(8):
            x = -0.36 + k * 0.103
            m.box(x - 0.009, 0.44, -0.212, x + 0.009, 0.88, -0.198, 'ud')
        m.place()

    def porch(self):
        """Lean-to of red trapezoidal sheet between the terrace and the street, on brown posts."""
        m = self.m
        red, shade = 'b3262b', '7c1c1f'
        a, b, c, d = (2.5, 3.03, 4.08), (6.9, 3.03, 4.08), (6.9, 2.4, 5.36), (3.0, 2.4, 5.36)
        corner = (2.5, 2.98, 6.9)
        for points, ribs in (([d, c, b, a], 21), ([corner, d, a], 0)):
            slope = Slope(points[0], points[1], points[-1])
            m.paint('Corrugated', red)
            m.face(points)
            m.paint('Plain', shade)
            m.face([(x, y - 0.03, z) for x, y, z in points[::-1]])
            shape = Polygon([slope.flat(p) for p in points])
            s0, t0, s1, t1 = shape.bounds
            for k in range(ribs):          # raised ribs of the sheet
                s = s0 + (k + 0.5) / ribs * (s1 - s0)
                run = shape.intersection(LineString([(s, t0 - 1), (s, t1 + 1)]))
                if run.length > 0.1:
                    (sa, ta), (_, tb) = run.coords[0], run.coords[-1]
                    ta, tb = min(ta, tb), max(ta, tb)
                    m.paint('Plain', mix(red, 'ffffff', 0.08))
                    m.quad(slope.at(sa - 0.03, ta, 0.028), slope.at(sa + 0.03, ta, 0.028), slope.at(sa + 0.03, tb, 0.028), slope.at(sa - 0.03, tb, 0.028))
                    m.paint('Plain', shade)
                    for q in (-1, 1):
                        towards(m, [slope.at(sa + q * 0.03, ta, 0.028), slope.at(sa + q * 0.03, tb, 0.028), slope.at(sa + q * 0.055, tb, 0.0), slope.at(sa + q * 0.055, ta, 0.0)], tuple(q * v for v in slope.along))
        brown = '4a2f26'
        m.paint('Boards', brown)
        m.box(2.9, 2.2, 5.18, 6.95, 2.36, 5.3)
        for u in (3.05, 4.9, 6.78):
            m.box(u, -DOWN, 5.14, u + 0.14, 2.24, 5.28, 'du')
        m.box(6.78, -DOWN, 4.62, 6.92, 2.6, 4.76, 'du')
        for u in (4.9, 6.78):
            m.beam((u - 0.5, 2.2, 5.21), (u, 1.75, 5.21), 0.08, 0.1)
        for u in (3.2, 4.4, 5.6, 6.8):
            m.beam((u, 2.93, 4.1), (u, 2.33, 5.33), 0.08, 0.1)
        for y in (0.25, 0.55, 0.85):          # low trellis at the street end
            m.box(6.8, y, 4.16, 6.9, y + 0.08, 5.14)
        twigs(m, [(5.1, 5.4), (7.1, 5.4)], 0.0, 1.7, 0.3, ['6b5a3a', '59683a', '6f5640'], 5, 12)
        self.solid(6.75, 4.6, 6.95, 5.3, 2.4)

    # -- low wing and garage -----------------------------------------------------------------------

    def wing(self):
        m, a, b = self.m, -16.5, -self.EDGE
        v0, v1 = -5.2, 4.15
        bands = [(0.4, 'Plaster', self.PLINTH), (99, 'Plaster', self.WALL)]
        south, west, north = (face_of(a, v0, b, v1, side) for side in 'swn')
        for u, w in ((-9.0, 0.5), (-13.6, 0.8)):
            window(m, south, u - a, 1.75, w, 0.62, (), (), glass='2a343b')
        window(m, west, 6.4, 1.1, 1.4, 1.2, (0.5,), (), glass='2a343b')
        west.open(2.6, 0.05, 1.0, 2.05, '5a3a2a')
        for u in (-15.0, -12.2, -9.8):
            window(m, north, b - u, 1.45, 0.9, 0.75, (), (), glass='2a343b')
        for wall in (south, west, north):
            wall.draw(m, [(0, -DOWN), (wall.length, -DOWN), (wall.length, 2.8), (0, 2.8)], bands)
        y, top, ridge = 2.84, 4.88, -0.6
        o0, n0, s0, apex = a - 0.35, v0 - 0.32, v1 + 0.32, (-12.8, top, ridge)
        end = (b, top, ridge)
        roof(m, [(o0, y, s0), (b, y, s0), end, apex], self.TILE, under='6a4a3c')
        roof(m, [(b, y, n0), (o0, y, n0), apex, end], self.TILE, under='6a4a3c')
        roof(m, [(o0, y, n0), (o0, y, s0), apex], self.TILE, under='6a4a3c')
        m.paint('RoofSheet', mix(self.TILE, '3a1512', 0.12))
        ridge_cap(m, apex, end, 0.15, 0.06)
        for v in (n0, s0):
            ridge_cap(m, (o0, y, v), apex, 0.12, 0.06)
        m.paint('Boards', self.BOARD)
        towards(m, [(o0, y - 0.17, s0), (b, y - 0.17, s0), (b, y, s0), (o0, y, s0)], (0, 0, 1))
        towards(m, [(o0, y - 0.17, n0), (b, y - 0.17, n0), (b, y, n0), (o0, y, n0)], (0, 0, -1))
        towards(m, [(o0, y - 0.17, n0), (o0, y - 0.17, s0), (o0, y, s0), (o0, y, n0)], (-1, 0, 0))
        m.paint('Plain', self.GUTTER)
        for v, d in ((s0, 1), (n0, -1)):
            m.tube((o0, y - 0.04, v + d * 0.05), (b, y - 0.04, v + d * 0.05), 0.055, 6)
        m.tube((o0 - 0.05, y - 0.04, n0), (o0 - 0.05, y - 0.04, s0), 0.055, 6)
        m.tube((b - 0.15, y - 0.05, s0 + 0.05), (b - 0.15, 0, v1 + 0.07), 0.04, 6)
        self.solid(a, v0, b, v1, 3.6)

    def garage(self):
        """White garage at the far end of the garden, under the same tiles."""
        m = self.m
        u0, u1, v0, v1 = -39.6, -31.15, 11.97, 17.02
        ground = self.level(*self.world(-35.4, 14.5)) - self.floor
        mid, half, eaves, tan = (v0 + v1) / 2, (v1 - v0) / 2, ground + 2.35, 0.5
        top = eaves + half * tan
        bands = [(ground + 0.3, 'Plaster', '8d9298'), (99, 'Plaster', self.WALL)]
        for side in 'nesw':
            wall = face_of(u0, v0, u1, v1, side)
            low, n = ground - DOWN, wall.length
            outline = [(0, low), (n, low), (n, eaves), (0, eaves)] if side in 'ns' else [(0, low), (n, low), (n, eaves), (half, top), (0, eaves)]
            if side == 'e':
                self.door_at(wall, half - 0.35, ground, 2.6, 2.05)
                window(m, wall, half + 1.65, ground + 1.1, 0.7, 0.7, (), (), glass='2a343b')
            if side == 's':
                window(m, wall, 5.6, ground + 1.2, 1.1, 0.8, (0.5,), (), glass='2a343b')
            wall.draw(m, outline, bands)
        a, b, y, h = u0 - 0.3, u1 + 0.35, eaves + 0.08 - 0.3 * tan, half + 0.3
        roof(m, [(a, y, mid + h), (b, y, mid + h), (b, top + 0.08, mid), (a, top + 0.08, mid)], self.TILE, under='6a4a3c')
        roof(m, [(b, y, mid - h), (a, y, mid - h), (a, top + 0.08, mid), (b, top + 0.08, mid)], self.TILE, under='6a4a3c')
        for u, out in ((a, -1), (b, 1)):
            for s in (-1, 1):
                verge(m, (u, y, mid + s * h), (u, top + 0.1, mid), (out, 0, 0), self.BOARD, 0.18)
        m.paint('RoofSheet', mix(self.TILE, '3a1512', 0.12))
        ridge_cap(m, (a, top + 0.08, mid), (b, top + 0.08, mid), 0.15, 0.06)
        self.solid(u0, v0, u1, v1, ground + 3.2)

    def door_at(self, wall, s, y, w, h):
        """Brown sectional garage door."""
        m = self.m
        wall.open(s, y, w, h, '4b3529')
        m.place(*wall.at(s, y), wall.yaw)
        reveal(m, w, h, 0, False)
        for k in range(4):
            m.paint('Boards', '6a4836', turn=True)
            m.quad((-w / 2, h * k / 4 + 0.01, -REVEAL + 0.03), (w / 2, h * k / 4 + 0.01, -REVEAL + 0.03), (w / 2, h * (k + 1) / 4 - 0.01, -REVEAL + 0.03), (-w / 2, h * (k + 1) / 4 - 0.01, -REVEAL + 0.03))
        m.place()

    # -- towards the street ------------------------------------------------------------------------

    def gate(self):
        """Driveway gate in two bays of graphite slats, wicket with a letterbox beside it."""
        m, colour = self.m, self.GRAPHITE
        south, latch, north = (140.4, 108.8), (140.55, 107.85), (141.15, 104.6)

        def slats(width, post_left, post_right):
            m.paint('Plain', colour)
            for k in range(10):
                y = 0.09 + k * 0.124
                m.box(-width / 2, y, -0.018, width / 2, y + 0.1, 0.018, 'lr')
            for x, wide in ((-width / 2, post_left), (width / 2, post_right)):
                m.box(x - wide / 2, -0.2, -wide / 2, x + wide / 2, 1.38, wide / 2, 'd')
        width = self.between(latch, north)
        slats(width, 0.1, 0.1)
        m.paint('Plain', colour)
        m.box(-0.05, 0.05, -0.03, 0.05, 1.34, 0.035, 'd')
        m.paint('Plain', '2b2e33')
        for x in (-0.14, 0.14):
            m.box(x - 0.012, 0.6, 0.018, x + 0.012, 0.78, 0.05, 'b')
        width = self.between(south, latch)
        slats(width, 0.09, 0.02)
        m.paint('Plain', '565b62')
        m.box(width / 2 - 0.42, 0.92, 0.02, width / 2 - 0.08, 1.24, 0.13, 'b')
        m.paint('Plain', '2b2e33')
        m.quad((width / 2 - 0.38, 1.14, 0.133), (width / 2 - 0.12, 1.14, 0.133), (width / 2 - 0.12, 1.17, 0.133), (width / 2 - 0.38, 1.17, 0.133))
        m.place()
        (x0, z0), (x1, z1) = south, north
        self.block((x0 + x1) / 2, (z0 + z1) / 2, math.dist(south, north), 0.16, 1.4, math.atan2(z0 - z1, x1 - x0))

    def street_side(self):
        green = 'dfe6cf'
        self.fence('panel_mesh', '4b4f55', [(143.2, 94.9), (141.18, 104.5)], 1.34)
        # Pairs of small thujas and low cushions between the panels and the wall.
        for v, height, wide in ((1.14, 1.85, 0.62), (0.86, 1.48, 0.7), (-0.73, 1.66, 0.6), (-1.11, 1.45, 0.72)):
            x, z = self.world(8.5 if height > 1.6 else 8.62, v)
            self.stand('thuja', x, z, v * 5, (wide, height / 2.6, wide), green)
        for v, size, tint in ((2.96, 0.26, 'a8bf86'), (2.27, 0.27, '9fb57c'), (1.67, 0.21, 'd3e08c'), (-0.03, 0.22, 'c6d686'), (-2.5, 0.36, '8fa878'), (3.7, 0.24, 'd8b48c'), (-3.0, 0.3, '9fb57c')):
            x, z = self.world(8.62, v)
            self.stand('shrub', x, z, v * 3, (size, size * 1.05, size), tint)
        soil = [self.world(u, v) for u, v in ((7.95, 4.6), (9.3, 4.55), (8.45, -5.0), (7.95, -5.0))]
        self.pave(soil, ('Soil', '7d6248'), 0.03)
        for v, tint in ((-4.0, '3b3e42'), (-4.62, '43474b')):
            x, z = self.world(8.35, v)
            self.stand('bin_wheelie', x, z, 1.3, 1.15, tint)
        # A screen of evergreens grows on along the sidewalk; a shrub with many stems leans over it.
        line = LineString([(143.9, 94.4), (146.7, 87.4), (148.8, 80.4)])
        r = random.Random(14)
        s = 0.0
        while s < line.length:
            p = line.interpolate(s)
            for side in (-0.9, 0.45):
                size = r.uniform(1.0, 1.25)
                self.stand('shrub', p.x + side, p.y + r.uniform(-0.3, 0.3), r.uniform(0, 6), (size, size * r.uniform(1.08, 1.3), size), r.choice(['6c8a5c', '78956a', '64815a']))
            s += 1.25
        self.stand('fruit', 142.2, 90.2, 1.0, (1.15, 1.12, 1.15), 'e9e2b8')
        self.stand('shrub', 149.6, 78.6, 2.0, (1.1, 1.3, 1.1), 'fff1a0')
        # Paving: tan pavers along the street, dark ones in front of the gate and where the gravel lane begins.
        tan, dark, turn = ('Pavers', 'bfab98'), ('Pavers', '857b72'), 0.26
        near, far = (141.32, 104.5), (140.35, 108.9)
        self.pave([(142.85, 117.0), (143.75, 111.5), (145.6, 105.9), (144.4, 106.1), (145.4, 100.8), (147.1, 94.6), (149.1, 87.0), (152.4, 86.9), (150.35, 94.7), (147.45, 105.6), (144.35, 117.3), (143.7, 117.25)], tan, 0.087, turn)
        self.pave([near, (144.6, 106.3), (145.2, 105.7), (144.5, 105.5), (141.5, 103.9)], tan, 0.0865, turn)
        self.pave([near, far, (143.75, 111.5), (145.6, 112.7), (147.4, 105.8), (145.4, 105.6), (144.6, 106.1)], dark, 0.089, turn)
        self.pave([(138.2, 119.6), (138.95, 116.25), (142.85, 117.0), (143.7, 117.25), (144.5, 116.8), (143.4, 120.9)], dark, 0.089, turn)
        self.pave([(138.05, 119.72), (138.2, 119.55), (143.4, 120.8), (143.35, 121.05)], ('Concrete', 'c4b9a8'), 0.091)
        # Worn grass: sand by the driveway, two bare spots further on.
        sand = 'a99a80'
        self.pave(blob(144.0, 101.8, 2.3, 4.6, 1, turn), ('Soil', '848652'), 0.024)
        self.pave(smooth([(144.2, 105.8), (142.4, 105.2), (141.9, 104.3), (142.3, 102.9), (143.3, 101.4), (144.4, 101.9), (144.9, 101.9), (144.9, 103.4), (144.6, 104.8)]), ('Soil', mix(sand, '848652', 0.45)), 0.028)
        self.pave(smooth([(144.1, 105.2), (142.7, 104.7), (142.4, 104.0), (142.8, 102.9), (143.6, 102.1), (144.5, 102.5), (144.6, 103.4), (144.4, 104.5)]), ('Soil', sand), 0.032)
        for x, z, across, along, seed, colour in ((144.8, 100.3, 0.35, 0.9, 5, sand), (143.7, 98.0, 0.7, 1.1, 6, mix(sand, '848652', 0.4)), (141.2, 114.9, 1.3, 1.0, 7, '848652'), (142.6, 113.2, 0.9, 1.6, 8, '848652')):
            self.pave(blob(x, z, across, along, seed, turn), ('Soil', colour), 0.03)
        self.pave([(145.6, 97.2), (146.1, 96.3), (147.0, 96.5), (146.5, 97.4)], ('Concrete', '8f8c86'), 0.05)

    def pole(self):
        """Concrete pole with a lamp over the grass where the lorry parks; four wires along the street and two to the house."""
        m = self.m
        x, z, yaw = 139.5, 109.3, -0.55
        self.stand('pole_lamp', x, z, yaw, (1, 0.93, 1))
        self.block(x, z, 0.34, 0.3, 4)
        ends = ((149.0, 66.5), (128.4, 152.0))
        for y in (7.55, 7.27, 6.99, 6.71):
            for x1, z1 in ends:
                self.hang_wire((x, y, z + 0.1), (x1, y + 0.1, z1), 0.5)
        for x1, z1 in ends:
            self.stand('pole_lamp', x1, z1, yaw, (1, 0.93, 1))
            self.block(x1, z1, 0.34, 0.3, 4)
        hook_x, hook_z = self.world(2.0, 3.9)
        for d in (0.0, 0.25):
            self.hang_wire((x, 7.1 - d, z), (hook_x + d, 5.25, hook_z), 0.25)
        # Loops of cable between the insulators.
        u, v = self.local(x, z)
        y0 = self.level(x, z) - self.floor
        m.paint('Plain', '33363a')
        for side, top, low, wide in ((-0.16, 7.5, 5.75, 0.34), (-0.2, 7.0, 6.35, 0.22)):
            loop = [(u + side - wide * math.sin(math.pi * k / 8), y0 + top - (top - low) * math.sin(math.pi * k / 16) ** 0.6, v + 0.1) for k in range(9)]
            for p, q in zip(loop, loop[1:]):
                m.tube(p, q, 0.016, 4)
        self.stand('truck_sleeper', 140.7, 112.5, -0.306)
        self.block(140.7, 112.5, 2.2, 7.1, 3.2, -0.306)

    # -- garden ------------------------------------------------------------------------------------

    def garden(self):
        m = self.m
        # Along the lane: rust-red posts, wire, a kerb, white gravel outside and a wall of thujas inside.
        line = [(120.7, 110.75), (126.9, 112.75), (134.6, 112.95)]
        self.fence('mesh', '8c918d', line, 1.6)
        rust = '7a3327'
        path = LineString(line)
        m.paint('Plain', rust)
        for k in range(6):
            p = path.interpolate(k / 5, normalized=True)
            u, v = self.local(p.x, p.y)
            y = self.level(p.x, p.y) - self.floor
            m.box(u - 0.035, y - 0.2, v - 0.035, u + 0.035, y + 2.02, v + 0.035, 'd')
        # Two rows of thujas, clipped flat: a dense green wall.
        r = random.Random(7)
        for inward, count, wide in ((0.5, 27, 1.05), (0.95, 22, 1.2)):
            row = path.offset_curve(-inward)
            for k in range(count):
                p = row.interpolate(k / (count - 1), normalized=True)
                self.stand('thuja', p.x, p.y, r.uniform(0, 6), (wide, r.uniform(0.76, 0.81), wide), r.choice(['fff2ae', 'f6eaa4', 'fff8bc']))
        # The lane opens into a gravel yard, white along the kerb and sandy in the middle.
        lane = LineString([(145.3, 124.9), (141.5, 123.7), (96.0, 108.7)])
        yard = Polygon([(97.0, 105.4), (112.2, 109.3), (120.5, 111.6), (126.7, 113.25), (133.6, 113.4), (136.3, 115.1), (138.95, 116.25), (138.2, 119.6), (143.9, 121.0), (143.4, 124.0), (96.0, 108.7)])
        self.pave(yard.difference(lane.buffer(1.55)), ('Gravel', 'd2c2b0'), 0.027)
        self.pave(path.offset_curve(0.72).buffer(0.6, cap_style='flat'), ('Gravel', 'efece4'), 0.034)
        for x, z, across, along, seed, colour in ((131.2, 117.9, 3.4, 0.75, 8, 'a88c62'), (122.6, 115.1, 4.2, 0.6, 9, '9a8a5c'), (113.6, 112.1, 3.6, 0.5, 10, '848652'), (134.8, 119.2, 1.6, 0.5, 11, 'a88c62'), (136.6, 115.6, 1.5, 0.5, 12, 'a88c62')):
            self.pave(blob(x, z, across, along, seed, 0.31), ('Soil', colour), 0.036)
        self.pave([(134.0, 117.9), (134.3, 117.1), (135.3, 117.4), (135.0, 118.2)], ('Concrete', '7f776c'), 0.06)
        m.paint('Plain', '4c6b50')
        posts = [self.local(*p) for p in ((131.2, 117.4), (128.9, 116.7), (126.6, 116.0))]
        y = self.level(129, 116.7) - self.floor
        for u, v in posts:
            m.tube((u, y - 0.2, v), (u, y + 1.15, v), 0.03, 5)
        for height in (0.45, 1.05):
            m.tube((posts[0][0], y + height, posts[0][1]), (posts[2][0], y + height, posts[2][1]), 0.018, 4)
        m.tube((posts[0][0], y + 1.0, posts[0][1]), (posts[0][0] - 0.75, y, posts[0][1] - 0.1), 0.022, 4)
        for x, z, s, tall in ((126.4, 123.4, 1.25, 1.3), (120.9, 121.9, 1.05, 1.1), (130.6, 126.4, 0.95, 1.0)):
            self.stand('spruce', x, z, x, (s, tall, s), 'e8f0dc')
            self.block(x, z, 0.5, 0.5, 3)
        # The corner: dry climbers on the wire, a green tarpaulin, a feathery shrub.
        corner = [(134.6, 112.95), (138.0, 110.35), (139.6, 109.2), (140.4, 108.8)]
        self.fence('mesh', '6e736f', corner[:3], 1.6)
        self.fence('net_green', '2f6f60', [(135.5, 112.32), (137.75, 110.6)], 1.05)
        base = self.level(136, 111.5) - self.floor
        rusty = ['7f5f48', '86684f', '6f5240', '6d7044', '66703e', '5d6a3a']
        twigs(m, [self.local(*p) for p in ((132.8, 113.0), (134.7, 113.0), (136.3, 111.75))], base, base + 1.75, 0.28, rusty, 21, 46)
        twigs(m, [self.local(*p) for p in ((138.2, 110.2), (139.6, 109.15), (140.3, 108.85))], base, base + 1.6, 0.22, ['6b5a3a', '59683a', '6f5640'], 22, 26)
        for x, z, s, t in ((136.9, 110.6, 1.05, 0.98), (138.3, 109.5, 0.9, 0.86)):
            self.stand('tamarisk', x, z, x, (s, t, s))
        # Trees: a maple with two tops, a walnut, a dark plum, the ones behind the house.
        for x, z, wide, tall, tint in ((130.9, 110.3, 0.62, 0.9, 'e6f0c4'), (132.1, 109.9, 0.56, 0.86, 'ecf2cc'), (131.5, 110.6, 0.7, 0.62, 'e2ecbe')):
            self.stand('maple', x, z, x * 3, (wide, tall, wide), tint)
        self.block(131.5, 110.2, 0.4, 0.4, 3)
        for kind, x, z, s, tint in (('maple', 110.8, 92.1, 1.0, 'e2ecc6'), ('oak', 107.5, 83.9, 0.6, '8d4a58'), ('maple', 130.2, 84.3, 0.72, 'eef2d0'), ('fruit', 135.9, 86.0, 1.35, 'f0f4da'),
                                    ('fruit', 125.0, 82.6, 1.0, 'ffffff'), ('shrub', 104.2, 87.4, 0.8, 'fff0a0'), ('shrub', 106.4, 88.8, 0.7, 'fff0a0'), ('fruit', 113.6, 85.4, 0.9, 'e8efcf'),
                                    ('birch', 119.5, 81.6, 0.75, 'ffffff'), ('shrub', 92.4, 95.6, 1.0, 'e2ecc6'), ('shrub', 91.6, 91.8, 1.2, 'd8e6bc'), ('spruce', 138.6, 80.8, 0.62, 'ffffff')):
            self.stand(kind, x, z, x + z, s, tint)
        self.stand('thuja_big', 140.35, 104.65, 0.6, (0.56, 0.86, 0.56), 'e3ebd2')
        # Path from the gate to the porch, flower bed, round table with chairs under the maple.
        self.pave([(140.6, 105.3), (140.9, 104.3), (136.2, 102.75), (131.5, 101.3), (131.2, 102.6), (134.6, 103.6)], ('Pavers', 'b9b1a5'), 0.05, 0.3)
        self.pave([(141.1, 105.2), (140.5, 108.6), (137.0, 107.7), (137.4, 104.4)], ('Pavers', '9b948b'), 0.047, 0.3)
        bed = [(133.3, 108.0), (137.4, 109.3), (136.0, 112.0), (132.8, 112.0)]
        self.pave(bed, ('Soil', '6e5540'), 0.04)
        inner = Polygon(bed).buffer(-0.35)
        x0, z0, x1, z1 = inner.bounds
        for k in range(34):
            x, z = r.uniform(x0, x1), r.uniform(z0, z1)
            if inner.contains(shapely.Point(x, z)):
                self.stand('tuft', x, z, r.uniform(0, 3), r.uniform(0.7, 1.2), r.choice(['c9b890', 'ffffff', 'e0c0a0']))
        self.table(130.2, 107.0)
        for (ax, az), (bx, bz), step in (((120.9, 110.4), (134.2, 112.6), 1.1), ((143.3, 95.0), (141.3, 104.3), 0.7), ((142.5, 113.9), (142.1, 107.6), 0.8)):
            n = int(math.dist((ax, az), (bx, bz)) / step)
            for k in range(n):
                t = (k + r.random()) / n
                self.stand('tuft', ax + (bx - ax) * t + r.uniform(-0.25, 0.35), az + (bz - az) * t + r.uniform(-0.25, 0.25), r.uniform(0, 3), r.uniform(0.45, 0.85), r.choice(['ffffff', 'e6efc8', 'f6ecc2']))

    def table(self, x, z):
        m = self.m
        u, v = self.local(x, z)
        y = self.level(x, z) - self.floor
        wood = 'a5583a'
        m.place(u, y, v)
        m.paint('Boards', wood)
        ring = [(math.cos(k / 14 * 2 * math.pi) * 0.72, math.sin(k / 14 * 2 * math.pi) * 0.72) for k in range(14)]
        m.plan(Polygon(ring), 0.71, 0.75)
        m.paint('Boards', mix(wood, '3a2018', 0.4))
        m.box(-0.07, 0, -0.07, 0.07, 0.71, 0.07, 'ud')
        m.box(-0.4, 0, -0.05, 0.4, 0.06, 0.05, 'd')
        m.box(-0.05, 0, -0.4, 0.05, 0.06, 0.4, 'd')
        for k in range(5):
            a = k / 5 * 2 * math.pi + 0.3
            m.place(u + math.sin(a) * 1.12, y, v + math.cos(a) * 1.12, a)
            m.paint('Boards', wood)
            m.box(-0.23, 0.42, -0.22, 0.23, 0.46, 0.22)
            m.box(-0.23, 0.5, 0.2, 0.23, 0.92, 0.24)
            for i in (-0.21, 0.17):
                for j in (-0.2, 0.18):
                    m.box(i, 0, j, i + 0.04, 0.44, j + 0.04, 'ud')
        m.place()

    def yard(self):
        """Fenced sandy yard behind the garden, with an open shed under clear sheets; an old shed further back."""
        m = self.m
        self.pave([(112.9, 99.6), (122.2, 104.1), (120.4, 110.6), (112.6, 108.2)], ('Soil', 'a59476'), 0.03)
        self.fence('concrete', 'e6e3da', [(111.0, 97.75), (121.4, 102.3), (128.7, 105.5)], 1.15)
        r = random.Random(3)
        for k in range(17):
            t = k / 16
            self.stand('thuja', 111.4 + 17.0 * t, 96.95 + 7.6 * t, r.uniform(0, 6), (0.8, r.uniform(0.55, 0.72), 0.8), 'e6efcf')
        self.fence('picket_wood', '8a4f35', [(122.2, 104.6), (120.4, 110.5)], 1.2)
        self.fence('mesh', '8c918d', [(120.3, 110.75), (112.4, 108.4), (112.7, 99.4)], 1.5)
        # Open shed: four posts, clear corrugated sheets.
        def shed(x, z, wide, deep, front, back, cover, sides, yaw=0.0):
            u, v = self.local(x, z)
            m.place(u, self.level(x, z) - self.floor, v, yaw)
            w, d = wide / 2, deep / 2
            m.paint('Boards', '6d5038')
            for i in (-w, w - 0.1):
                for j, tall in ((d - 0.1, front), (-d, back)):
                    m.box(i, -0.2, j, i + 0.1, tall, j + 0.1, 'du')
            if sides:
                m.paint('Boards', sides)
                m.quad((w, -0.2, d - 0.02), (w, -0.2, -d), (w, back, -d), (w, front, d - 0.02))
                m.quad((-w, -0.2, -d), (-w, -0.2, d - 0.02), (-w, front, d - 0.02), (-w, back, -d))
                m.quad((w, -0.2, -d), (-w, -0.2, -d), (-w, back, -d), (w, back, -d))
                m.quad((-w, -0.2, d - 0.02), (w, -0.2, d - 0.02), (w, front, d - 0.02), (-w, front, d - 0.02))
                m.paint('Boards', mix(sides, '2a1c14', 0.4))
                m.quad((-0.55, 0.0, d), (0.55, 0.0, d), (0.55, 1.85, d), (-0.55, 1.85, d))
            m.paint(*cover)
            top = [(-w - 0.2, front + 0.06, d + 0.25), (w + 0.2, front + 0.06, d + 0.25), (w + 0.2, back + 0.02, -d - 0.2), (-w - 0.2, back + 0.02, -d - 0.2)]
            m.face(top)
            m.face([(a, b - 0.03, c) for a, b, c in top[::-1]])
            m.place()
            self.block(x, z, wide, deep, 2.0, yaw - self.angle)
        shed(118.2, 108.3, 4.2, 2.8, 2.1, 1.8, ('Corrugated', 'c3ccd2'), None)
        shed(99.7, 83.1, 7.0, 3.3, 2.5, 2.05, ('RoofSheet', '9c4f3f'), '7b5b42')
        # Sandpit and the ruts to the garage.
        self.pave([(100.7, 102.3), (102.7, 102.6), (102.5, 104.4), (100.5, 104.1)], ('Soil', 'd2c3a0'), 0.05)
        for track in (((101.0, 100.2), (105.6, 101.0), (108.2, 104.8), (110.0, 109.4)), ((101.2, 101.6), (104.6, 102.6), (106.6, 105.4), (108.2, 109.0))):
            self.pave(LineString(track).buffer(0.28, cap_style='round'), ('Soil', '9c8b6c'), 0.032)
        self.fence('picket_wood', '3b2f28', [(98.9, 104.2), (103.8, 105.8)], 1.5)
        self.fence('mesh', '6d7470', [(103.8, 105.8), (112.4, 108.4)], 1.4)
