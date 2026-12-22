"""Centrum Ogrodnicze at Główna 2 in Jeszkowice, on the corner of Jelczańska.

A caravan for an office, a shade roof of green net, tables and beds with potted plants, banners along
the wire fence. What stands right behind belongs to the picture and is modelled here too: the garage
under a rusty striped roof and the blue semi-detached house. The buildings are as on Street View in
September 2026; the gate is open and the stock as rich as in April 2023 and September 2024.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from meshkit import mix, towards
from placekit import DOWN, Place, blob, place, roof, smooth, twigs, verge, window
from shells import Wall, ridge_cap

GREEN, STEEL, WIRE = '1f5538', 'cdd1d3', '7fa08c'
FABRIC = ('Felt', '2e3034')

NET_TOP, NET_BELOW = ('4a7b75', '52857d', '44736c'), ('3f8a68', '4a9674', '378060')
DRY = ['e6dba4', 'd6c891', 'dfd9a6', 'c9b983', 'd9c79a']            # weeds at the end of summer
PANSIES = ['d9b245', 'c25a80', 'efeaf0', '8468a8', 'cf7743', 'b0405a', 'e8d67c']
BARROW = 1.42           # tipped on its nose, the tub towards the street

# What grows in the beds: asset, metres from pot to pot, smallest and largest size, colours.
SHRUBS = ('pot_shrub', 0.56, 0.9, 1.4, ('7f5e4a', '8f8350', '858c52', '6f8347', '6d4d44'))
GREENS = ('pot_shrub', 0.52, 0.75, 1.25, ('78924c', '8b9d55', '667f44', '98a562'))
FLOWERS = ('pot_perennial', 0.42, 1.0, 1.45, ('c4708f', 'e4dfe4', 'a8465a', 'a58ab8', 'd9bf68', 'c98048'))
GRASSES = ('pot_grass', 0.55, 0.9, 1.6, ('a2946f', '8f7f5e', '8a6f5c'))
CONIFERS = ('pot_conifer', 0.62, 0.75, 1.3, ('ffffff', 'dfe8c8', 'c9dce2'))
SAPLINGS = ('pot_sapling', 0.58, 0.85, 1.12, ('8d9a52', '8f824c', '7d9049', '81604b'))
STANDARDS = ('pot_standard', 0.85, 0.95, 1.2, ('a9bb62', '9db458', '93a854'))
HYDRANGEAS = ('hydrangea', 0.78, 0.7, 0.9, ('d9cdb4', 'c99a94', 'c4c9a0'))
BALLS = ('pot_ball', 0.85, 0.8, 1.05, ('ffffff', 'e8efcf'))


@place
class GardenCentre(Place):
    name = 'centrum_ogrodnicze'
    ids = ('3009a997', 'fb25453a', '13056b13', '703c6c51', 'c6664c28', '0381987a', '016d93fd')
    centre, angle = (-1370.0, -548.0), math.atan2(0.287, 0.958)      # v runs along Główna to the crossroads, u away from it
    PLOT = [(-1377.6, -570.2), (-1378.7, -565.4), (-1380.75, -557.1), (-1383.3, -547.0), (-1384.7, -543.6), (-1386.3, -537.4), (-1386.4, -532.2), (-1385.0, -529.5),
            (-1383.1, -526.5), (-1381.1, -524.9), (-1360.2, -519.4), (-1357.9, -520.0), (-1349.4, -556.7), (-1348.9, -560.4), (-1351.4, -562.2), (-1364.2, -566.4)]
    # The beds; between them and the wire at the corner is lawn.
    STOCK = [(-1378.2, -556.1), (-1374.5, -558.7), (-1353.1, -552.5), (-1351.6, -550.8), (-1358.2, -526.0), (-1360.0, -525.2), (-1371.5, -528.3), (-1375.6, -532.3),
             (-1376.9, -534.7), (-1379.8, -537.0), (-1381.6, -540.5), (-1381.7, -545.0)]
    area = unary_union([
        Polygon(PLOT).buffer(0.4),
        Polygon([(-1384.4, -551.9), (-1387.9, -541.0), (-1389.2, -533.6), (-1392.2, -531.4), (-1392.8, -524.6), (-1386.0, -522.6), (-1383.6, -524.0), (-1360.0, -519.2), (-1360.0, -521.0), (-1381.0, -527.0), (-1384.0, -540.0), (-1379.5, -562.0)]),
        Polygon([(-1386.6, -552.0), (-1382.2, -570.0), (-1377.9, -587.4), (-1354.0, -581.6), (-1345.4, -576.0), (-1331.6, -566.5), (-1334.6, -554.2), (-1349.0, -557.0), (-1364.0, -566.0), (-1379.0, -566.0)]),
        Polygon([(-1350.0, -561.0), (-1358.2, -520.4), (-1351.6, -519.6), (-1349.3, -527.4), (-1325.2, -522.0), (-1325.0, -543.4), (-1332.4, -544.0), (-1331.0, -562.0), (-1336.0, -560.0)])])

    def build(self):
        self.grounds()
        self.fence_and_gate()
        self.banners()
        self.caravan()
        self.shade_roof()
        self.entrance()
        self.beds()
        self.street_side()
        self.north_side()
        self.garages()
        self.blue_house()
        self.behind()

    # -- ground and fence --------------------------------------------------------------------------

    def grounds(self):
        turn = self.angle
        self.pave(Polygon(self.PLOT), ('Grass', 'a9b562'), 0.008, turn)
        # The verge between fence and sidewalk is dry by the end of summer.
        self.pave(smooth([(-1382.6, -549.6), (-1387.0, -543.2), (-1388.9, -537.4), (-1389.0, -531.6), (-1386.9, -526.4), (-1384.3, -524.0), (-1371.0, -521.0), (-1359.6, -518.7), (-1359.4, -519.6), (-1371.0, -522.6), (-1381.0, -525.3), (-1383.0, -526.8),
                          (-1384.8, -529.5), (-1386.1, -532.3), (-1386.1, -537.4), (-1384.6, -543.4), (-1382.9, -548.4)], 0.2), ('Grass', 'a9a95c'), 0.014, turn)
        r = random.Random(3)
        verge_line = LineString([(-1384.4, -546.0), (-1386.9, -540.0), (-1387.6, -532.0), (-1385.4, -526.9), (-1380.0, -524.2), (-1362.0, -519.8)])
        for k in range(26):                     # dry on the crown, green where water stays
            at = verge_line.interpolate((k + r.random()) / 26, normalized=True)
            dry = k % 3 > 0
            self.pave(blob(at.x + r.uniform(-0.3, 0.3), at.y + r.uniform(-0.3, 0.3), r.uniform(0.35, 0.65), r.uniform(0.6, 1.7), k, r.uniform(0, 3), 0.4),
                      ('Grass', r.choice(['b7a46c', 'ad9c64', 'b3a878'] if dry else ['8fae4a', '86a644', '99b352'])), 0.018 + 0.001 * (k % 5), turn)
        self.pave([(-1384.78, -526.65), (-1384.1, -526.42), (-1384.05, -525.78), (-1384.93, -526.0)], ('Concrete', 'c9c2b4'), 0.05)
        self.pave(Point(-1384.5, -526.2).buffer(0.13, 4), ('Plain', '6a6660'), 0.056)
        self.pave(Point(-1383.05, -524.32).buffer(0.34, 5), ('Concrete', 'a9a49b'), 0.1)
        self.pave(smooth(self.STOCK, 0.7), FABRIC, 0.024, turn)
        # From the gate a worn path leads past the flowers to the shade roof.
        self.pave(smooth([(-1378.4, -569.4), (-1379.0, -565.9), (-1376.4, -565.9), (-1373.0, -564.0), (-1369.4, -561.8), (-1365.0, -558.8), (-1363.8, -560.6), (-1368.6, -564.2), (-1372.6, -567.0), (-1375.6, -568.8)], 0.3), ('Soil', '7a7448'), 0.02)
        self.pave(blob(-1376.9, -567.3, 1.5, 1.35, 3, 0.4), ('Gravel', 'b3a78f'), 0.032)
        self.pave(blob(-1372.9, -565.0, 0.75, 1.9, 4, 1.05), ('Soil', '9a8b66'), 0.03)
        self.pave(self.patch([(-2.6, -17.5), (10.0, -18.0), (10.2, -10.9), (-2.4, -10.6)]), ('Soil', '80705a'), 0.022)
        # Paved lane and yard between the wall and the blue house, gravel in front of the garages.
        self.pave([(-1349.4, -557.6), (-1337.0, -554.0), (-1335.7, -543.2), (-1340.0, -542.6), (-1340.9, -538.0), (-1347.4, -539.5), (-1350.1, -528.6), (-1352.4, -519.4), (-1357.7, -520.6), (-1350.0, -556.6)], ('Pavers', 'c4bfb2'), 0.024, turn)
        self.pave(smooth([(-1373.4, -587.8), (-1354.8, -582.4), (-1346.0, -577.2), (-1347.3, -569.0), (-1349.8, -561.0), (-1352.6, -563.0), (-1361.0, -570.4), (-1371.4, -582.6)], 0.8), ('Gravel', 'b9ae98'), 0.024)

    def fence_and_gate(self):
        m = self.m
        north, south = (-1377.59, -569.46), (-1378.43, -565.59)
        self.fence('mesh_green', WIRE, [(-1378.46, -565.5), (-1380.75, -557.1), (-1383.2, -547.0), (-1384.6, -543.4), (-1386.15, -537.4), (-1386.2, -532.3), (-1384.85, -529.5), (-1383.05, -526.75), (-1381.15, -525.2), (-1371.0, -522.45), (-1358.3, -519.4)], 1.5)
        self.fence('mesh_green', WIRE, [(-1377.6, -569.6), (-1371.4, -567.75), (-1364.0, -565.75), (-1351.2, -561.9)], 1.5)
        self.fence('concrete_plain', 'f4ecdc', [(-1349.65, -560.3), (-1350.4, -556.75), (-1358.2, -520.2)], 2.45)
        for x, z in (north, south):
            self.pen(x, z, -1.86)
            m.paint('Plain', GREEN)
            m.box(-0.06, -0.3, -0.06, 0.06, 1.86, 0.06, 'd')
            m.paint('Plain', 'b9bdb9')          # clamp of the lock
            m.box(-0.09, 1.0, -0.075, 0.09, 1.12, 0.075)
        m.paint('Plain', GREEN)                 # braces beside the gate and at the corner
        for (x0, z0), (x1, z1) in ((north, (-1376.3, -570.1)), (south, (-1378.8, -564.0)), ((-1386.2, -532.3), (-1385.5, -530.8)), ((-1383.05, -526.75), (-1383.9, -528.0))):
            self.pen(x0, z0)
            a, b = self.local(x0, z0), self.local(x1, z1)
            m.place()
            y0, y1 = (self.level(x, z) - self.floor for x, z in ((x0, z0), (x1, z1)))
            m.tube((a[0], y0 + 1.35, a[1]), (b[0], y1, b[1]), 0.026, 5)
        for hinge, end, sign in ((north, (-1375.59, -569.46), None), (south, (-1376.75, -564.5), 'no_parking')):
            w = self.between(hinge, end) / 2
            m.paint('Plain', GREEN)
            for x in (-w, w - 0.05):
                m.box(x, 0.1, -0.025, x + 0.05, 1.7, 0.025, 'd')
            for y in (0.1, 0.9, 1.65):
                m.box(-w, y, -0.025, w, y + 0.05, 0.025, 'lr')
            m.paint('WeldedMesh', '3b7a55')
            m.face([(-w, 0.12, 0), (w, 0.12, 0), (w, 1.68, 0), (-w, 1.68, 0)])
            if sign:
                for s in (1, -1):
                    m.sign(sign, (-0.24 * s, 1.0, 0.03 * s), (0.24 * s, 1.0, 0.03 * s), (0.24 * s, 1.48, 0.03 * s), (-0.24 * s, 1.48, 0.03 * s))
            m.place()

    def banner(self, name, points, low, high, slack=0.05):
        """A printed sheet laced to the outside of the fence, seen with the first point on the left."""
        m = self.m
        line = LineString(points)
        n = max(3, round(line.length / 1.25))
        r = random.Random(name)
        m.place()
        edge = []
        for i in range(n + 1):
            p, q = line.interpolate(i / n, normalized=True), line.interpolate(min(line.length, line.length * i / n + 0.2))
            if i == n:
                p, q = line.interpolate(line.length - 0.2), p
            d = math.dist((p.x, p.y), (q.x, q.y))
            out = 0.07 + (r.uniform(0, slack) if 0 < i < n else 0)
            at = line.interpolate(i / n, normalized=True)
            u, v = self.local(at.x - (q.y - p.y) / d * out, at.y + (q.x - p.x) / d * out)
            y = self.level(at.x, at.y) - self.floor
            edge.append((u, v, y + low + r.uniform(-0.02, 0.05), y + high - (r.uniform(0.0, 0.05) if i % 2 else 0.0)))
        for i, (a, b) in enumerate(zip(edge, edge[1:])):
            quad = [(a[0], a[2], a[1]), (b[0], b[2], b[1]), (b[0], b[3], b[1]), (a[0], a[3], a[1])]
            m.sign(name, *quad, part=(i / n, (i + 1) / n))
            m.paint('Plain', 'cfcbb8')
            m.face(quad[::-1])

    def banners(self):
        self.banner('banner_west', [(-1384.85, -542.5), (-1386.17, -537.4), (-1386.22, -532.5)], 0.3, 1.36)
        self.banner('banner_corner', [(-1384.72, -529.3), (-1383.2, -526.98)], 0.22, 1.46, 0.02)
        self.banner('banner_flowers', [(-1382.85, -526.6), (-1381.4, -525.4)], 0.4, 1.42, 0.02)
        self.banner('banner_south', [(-1381.0, -525.16), (-1371.1, -522.48)], 0.28, 1.36)

    # -- the caravan -------------------------------------------------------------------------------

    def caravan(self):
        m = self.m
        north, south = (-1377.08, -561.91), (-1378.75, -557.5)
        length, w = self.between(north, south), 1.9          # the pen moves on: x runs from the north end to the south one, the street is at +z
        a = -length / 2
        white, shade, dirt = 'f4f5f1', 'd6d9d5', 'aeb0a2'
        outline = [(0.12, 0.2), (4.59, 0.2), (4.72, 1.14), (4.5, 2.1), (3.53, 2.24), (1.14, 2.24), (0.26, 2.09), (0.17, 1.66), (0.0, 0.85)]
        side = lambda y: next(x0 + (x1 - x0) * (y - y0) / (y1 - y0) for (x0, y0), (x1, y1) in (((0.12, 0.2), (0.0, 0.85)), ((0.0, 0.85), (0.17, 1.66)), ((0.17, 1.66), (0.26, 2.09))) if y <= y1 + 1e-6)
        rear = lambda y: 4.59 + 0.13 * (y - 0.2) / 0.94 if y < 1.14 else 4.72 - 0.22 * (y - 1.14) / 0.96

        def panel(y0, y1, z, way, look, turn=False):
            """A strip of the side between two heights."""
            m.paint(*look, turn=turn)
            q = [(a + side(y0), y0, z), (a + rear(y0), y0, z), (a + rear(y1), y1, z), (a + side(y1), y1, z)]
            m.face(q if way > 0 else q[::-1])
        for z, way in ((0.0, 1), (-w, -1)):
            for y0, y1, look, turn in ((0.2, 0.54, ('Plain', white), False), (0.58, 0.85, ('Corrugated', white), True), (0.85, 0.97, ('Corrugated', white), True), (0.97, 1.14, ('Plain', white), False),
                                       (1.14, 1.66, ('Plain', white), False), (1.66, 1.74, ('Plain', white), False), (1.74, 2.09, ('Corrugated', 'eceee9'), True)):
                panel(y0, y1, z, way, look, turn)
            panel(0.54, 0.58, z, way, ('Plain', '45505a'))
            m.paint('Corrugated', 'eceee9', turn=True)
            m.flat([(a + 0.26, 2.09), (a + 4.5, 2.09), (a + 3.53, 2.24), (a + 1.14, 2.24)], lambda x, y: (x, y, z), way)
        middle = a + 2.4
        for i, ((xa, ya), (xb, yb)) in enumerate(zip(outline, outline[1:] + outline[:1])):
            look = {0: ('Plain', '4f555a'), 3: ('Plain', 'dcdcd2'), 4: ('Plain', 'd9d8cb'), 5: ('Plain', 'cfcdbd'), 6: ('Corrugated', dirt)}.get(i, ('Plain', shade))
            m.paint(*look)
            towards(m, [(a + xa, ya, 0), (a + xb, yb, 0), (a + xb, yb, -w), (a + xa, ya, -w)], (a + (xa + xb) / 2 - middle, 2.5 * ((ya + yb) / 2 - 1.2), 0))
        m.paint('Plain', '4f555a')              # tow bar with its jockey wheel
        for z in (-0.45, -w + 0.45):
            m.beam((a + 0.4, 0.34, z), (a - 0.95, 0.42, -w / 2), 0.06, 0.09)
        m.tube((a - 0.75, 0.0, -w / 2), (a - 0.75, 0.6, -w / 2), 0.03, 6, cap=True)
        # Locker for gas bottles below the front window, with a sloping lid.
        nose = [(0.1, 0.2), (0.05, 0.98), (-0.2, 0.96), (-0.48, 0.72), (-0.42, 0.24)]
        for z, way in ((-0.4, 1), (-w + 0.4, -1)):
            m.paint('Plain', 'd3d6d2')
            m.flat([(a + x, y) for x, y in nose], lambda x, y: (x, y, z), way)
        for (xa, ya), (xb, yb) in zip(nose, nose[1:] + nose[:1]):
            m.paint('Plain', 'dcdedb' if ya + yb > 1.4 else 'c2c6c3')
            towards(m, [(a + xa, ya, -0.4), (a + xb, yb, -0.4), (a + xb, yb, -w + 0.4), (a + xa, ya, -w + 0.4)], ((xa + xb) / 2 + 0.2, (ya + yb) / 2 - 0.6, 0))
        # Wide windows at both ends, two rounded ones on each side.
        for (x0, y0), (x1, y1), way, low, high in (((0.0, 0.85), (0.17, 1.66), -1, 0.2, 0.95), ((4.72, 1.14), (4.5, 2.1), 1, 0.0, 0.7)):
            at = lambda t, z, out: (a + x0 + (x1 - x0) * t + way * out, y0 + (y1 - y0) * t, z)
            for name, colour, grow, out in (('Plain', '3a3d40', 0.045, 0.01), ('Glass', '8a8f90', 0.0, 0.02)):
                m.paint(name, colour)
                towards(m, [at(low - grow, -0.28 + grow, out), at(low - grow, -w + 0.28 - grow, out), at(high + grow, -w + 0.28 - grow, out), at(high + grow, -0.28 + grow, out)], (way, 0.2, 0))
            m.paint('Plain', 'c9ccca')
            towards(m, [at(low, -w / 2 - 0.02, 0.026), at(low, -w / 2 + 0.02, 0.026), at(high, -w / 2 + 0.02, 0.026), at(high, -w / 2 - 0.02, 0.026)], (way, 0.2, 0))

        def pane(x0, x1, y0, y1, z, way):
            c = 0.08
            for grow, name, colour, out in ((0.04, 'Plain', '2f3336', 0.01), (0.0, 'Glass', '848a8b', 0.02)):
                l, r, b, t = x0 - grow, x1 + grow, y0 - grow, y1 + grow
                m.paint(name, colour)
                m.flat([(l + c, b), (r - c, b), (r, b + c), (r, t - c), (r - c, t), (l + c, t), (l, t - c), (l, b + c)], lambda x, y: (x, y, z + way * out), way)
        for z, way in ((0.0, 1), (-w, -1)):
            pane(a + 0.38, a + 1.1, 1.12, 1.63, z, way)
            if way > 0:
                pane(a + 3.64, a + 4.37, 1.14, 1.63, z, way)
            m.paint('Plain', 'c79a3c')          # marker lamps
            for x in (a + 1.13, a + 3.3):
                m.box(x, 1.73, min(z, z + way * 0.035), x + 0.16, 1.78, max(z, z + way * 0.035))
            m.paint('Plain', '1d1e20')          # wheel arch and wheel
            m.flat([(a + 2.05, 0.2), (a + 2.79, 0.2), (a + 2.68, 0.38), (a + 2.16, 0.38)], lambda x, y: (x, y, z + way * 0.008), way)
            m.tube((a + 2.42, 0.2, z - way * 0.2), (a + 2.42, 0.2, z - way * 0.02), 0.25, 12, cap=True)
            m.paint('Plain', 'c3c6c4')
            m.tube((a + 2.42, 0.2, z - way * 0.03), (a + 2.42, 0.2, z + way * 0.01), 0.12, 10, cap=True)
        # Open door on the garden side, a step below it.
        m.paint('Plain', '3a322e')
        m.quad((a + 2.05, 0.3, -w - 0.014), (a + 1.5, 0.3, -w - 0.014), (a + 1.5, 2.0, -w - 0.014), (a + 2.05, 2.0, -w - 0.014))
        m.paint('Corrugated', white, turn=True)
        for s in (1, -1):
            q = [(a + 2.07, 0.3, -w - 0.03), (a + 2.6, 0.3, -w - 0.16), (a + 2.6, 2.0, -w - 0.16), (a + 2.07, 2.0, -w - 0.03)]
            m.face(q if s > 0 else q[::-1])
        m.paint('Boards', '8a6f52')
        m.box(a + 1.45, 0.0, -w - 0.5, a + 2.1, 0.2, -w - 0.1, 'd')
        # Rain has left dark streaks above the front window; one roof hatch stands open, another lies under a board.
        r = random.Random(2)
        for _ in range(40):
            z, deep = -r.uniform(0.04, w - 0.04), r.uniform(0.25, 1.0)
            m.paint('Plain', r.choice(['7e8274', '8f9384', '6f7367', 'b9bbad']))
            top, foot = (0.26, 2.09), (0.26 - 0.09 * deep, 2.09 - 0.43 * deep)
            towards(m, [(a + top[0] - 0.012, top[1], z), (a + top[0] - 0.012, top[1], z - r.uniform(0.02, 0.05)), (a + foot[0] - 0.012, foot[1], z - 0.012), (a + foot[0] - 0.012, foot[1], z)], (-1, 0.2, 0))
        m.paint('Plain', 'd5d7d2')
        for lift, y in ((0.0, 2.3), (0.02, 2.27)):
            m.beam((a + 1.0, y + 0.02 - lift, -1.25), (a + 1.55, y + 0.17 - lift * 8, -1.25), 0.5, 0.05)
        m.box(a + 2.35, 2.24, -1.35, a + 2.9, 2.34, -0.85, 'd')
        m.paint('Boards', 'b9b1a2')
        m.box(a + 2.3, 2.34, -1.3, a + 3.0, 2.37, -1.05, 'd')
        m.place()
        self.block(*self.mid(north, south, w / 2), length, w, 2.2, math.atan2(north[1] - south[1], south[0] - north[0]))

    # -- the shade roof ----------------------------------------------------------------------------

    def shade_roof(self):
        """Six frames of white tube under green net, which sags between them and hangs over the south side."""
        m = self.m
        m.place()
        nw, ne, sw, se = (self.local(*p) for p in ((-1367.3, -565.0), (-1357.3, -562.55), (-1368.8, -559.3), (-1358.7, -556.6)))
        bays, eave, top = 5, 2.05, 2.92

        def at(t, s, y):
            """t from the west end to the east one, s from -1 at the north eaves over the ridge to 1."""
            n, q = [tuple(p[i] + (r[i] - p[i]) * t for i in (0, 1)) for p, r in ((nw, ne), (sw, se))]
            return n[0] + (q[0] - n[0]) * (s + 1) / 2, y, n[1] + (q[1] - n[1]) * (s + 1) / 2
        height = lambda t, s: top + 0.16 * t - (top - eave) * abs(s)
        net = lambda t, s: at(t, s, height(t, s) + 0.03 - 0.11 * abs(math.sin(math.pi * bays * t)) * (0.35 + abs(s) * 0.65) - 0.04 * math.sin(math.pi * 3 * abs(s)) ** 2)
        steps = [k / (bays * 4) for k in range(bays * 4 + 1)]
        rows = [k / 6 for k in range(7)]
        for side in (-1, 1):
            for i, (t0, t1) in enumerate(zip(steps, steps[1:])):
                for j, (s0, s1) in enumerate(zip(rows, rows[1:])):
                    quad = [net(t0, side * s0), net(t1, side * s0), net(t1, side * s1), net(t0, side * s1)]
                    m.paint('Plain', NET_TOP[(i + 2 * j) % 3])
                    towards(m, quad, (0, 1, 0))
                    m.paint('Plain', NET_BELOW[(i // 2 + j) % 3])
                    towards(m, quad, (0, -1, 0))
        # The net ends in a loose hem along the south; a darker sheet closes the east end behind the tables.
        hem = lambda t: (net(t, 1), at(t, 1.02, net(t, 1)[1] - 0.18 - 0.14 * abs(math.sin(math.pi * bays * t))))
        for i, (t0, t1) in enumerate(zip(steps, steps[1:])):
            (a, b), (c, d) = hem(t0), hem(t1)
            for way in (1, -1):
                m.paint('Plain', NET_TOP[i % 3])
                towards(m, [b, d, c, a], (0, 0, way))
        cuts = [-1 + k / 6 for k in range(13)]
        sheet = lambda q, y: at(0.985 + 0.004 * math.sin(q * 23), q, y - 0.05 * abs(math.sin(q * 9)))
        for i, (q0, q1) in enumerate(zip(cuts, cuts[1:])):
            for way in (1, -1):
                m.paint('Plain', ('2c6b50', '2f7356')[i % 2] if way < 0 else '3a7d60')
                towards(m, [sheet(q0, 0.15), sheet(q1, 0.15), sheet(q1, 1.72), sheet(q0, 1.72)], (way, 0, 0))
        m.paint('Plain', STEEL)
        for k in range(bays + 1):
            t = k / bays
            for s in (-1, 1):
                m.tube(at(t, s, -0.1), at(t, s, height(t, 1)), 0.02, 5)
                m.tube(at(t, s, height(t, 1)), at(t, 0, height(t, 0)), 0.018, 5)
        for s in (-1, 0, 1):
            m.tube(at(0, s, height(0, s)), at(1, s, height(1, s)), 0.016, 4)
        # Tables with flowers in front, dark shrubs that like the shade behind them.
        yaw = math.atan2(-(ne[1] - nw[1]), ne[0] - nw[0]) - self.angle
        r = random.Random(8)
        for s, spots in ((-0.5, (0.2, 0.47)), (0.45, (0.16, 0.43, 0.7))):
            for t in spots:
                u, _, v = at(t, s, 0)
                self.table(*self.world(u, v), yaw, [r.choice(PANSIES) for _ in range(4)], r)
        for k in range(26):
            u, _, v = at(0.63 + 0.32 * r.random() if k % 13 < 9 else 0.9, r.uniform(-0.85, -0.1) if k < 16 else r.uniform(-0.1, 0.8), 0)
            size = r.uniform(1.0, 1.6)
            self.stand('pot_shrub', *self.world(u, v), r.uniform(0, 6), (size, size * r.uniform(1.0, 1.3), size), r.choice(['5c7f4a', '4f7343', '6b8c50', '7d9a5a']))

    def table(self, x, z, yaw, colours, r, heather=False):
        """A mesh table with trays of flowers, one colour for each quarter of its length."""
        self.stand('nursery_table', x, z, yaw)
        c, s = math.cos(yaw), math.sin(yaw)
        for i, colour in enumerate(colours):
            for across in (-0.38, 0.0, 0.38):
                along = -0.9 + i * 0.6
                if r.random() < 0.94:
                    self.stand('tray_heather' if heather else 'tray_flowers', x + along * c + across * s, z - along * s + across * c, yaw + (math.pi if r.random() < 0.5 else 0),
                               (0.98, r.uniform(1.0, 1.25), 0.95), colour, 0.72)
        self.block(x, z, 2.3, 1.1, 0.8, yaw)

    # -- between the gate and the shade roof -------------------------------------------------------

    def entrance(self):
        m = self.m
        r = random.Random(5)
        # Hydrangeas on both sides of the path: pink ones behind dark fountain grass, cream ones opposite.
        for x, z, size, tint in ((-1373.0, -566.2, 1.15, 'f0c4c6'), (-1373.6, -566.8, 1.05, 'f3e2da'), (-1372.2, -565.7, 1.2, 'eec0c4'), (-1372.5, -566.7, 1.15, 'f6ece2'), (-1371.7, -566.2, 1.1, 'f0c9ca'), (-1373.1, -567.3, 1.0, 'f8f3e6'),
                                 (-1375.65, -565.2, 1.32, 'fbf7e6'), (-1375.75, -564.4, 1.22, 'eef2d2'), (-1374.7, -565.1, 1.38, 'f8efe4'), (-1375.0, -564.0, 1.36, 'fbf9ee'), (-1373.8, -564.4, 1.3, 'f6e0dc'), (-1374.3, -563.6, 1.2, 'f4f5de'),
                                 (-1373.0, -563.7, 1.15, 'f8eee8')):
            self.stand('hydrangea', x, z, r.uniform(0, 6), (size, size * r.uniform(0.98, 1.1), size), tint)
        for x, z, size in ((-1374.55, -567.35, 0.86), (-1373.95, -566.9, 0.95), (-1373.8, -567.6, 0.9), (-1374.4, -567.9, 0.8)):
            self.stand('fountain_grass', x, z, r.uniform(0, 6), (size, size * 0.95, size), '4f2f37')
        self.stand('pot_grass', -1374.55, -568.1, 0.4, (1.35, 1.05, 1.35), 'a3b56a')
        # A table of heather faces whoever comes in, yellow on the left and red on the right.
        self.table(-1368.0, -563.3, 1.01, ['a83f5e', 'bf5570', 'd3dc8a', 'c3d274'], r, True)
        # Long beds with white boards south of the shade roof.
        along = -self.angle
        for u, colours in ((-1.3, ['d8c65a', 'efeaf0', '7d5aa8']), (1.8, ['b0466a', 'd98aa6', 'b0466a']), (4.9, ['d9a640', 'b8583c', 'f0ece4']), (8.0, ['9c3a52', 'e6dfe6', '8066a5'])):
            x, z = self.world(u, -9.9)
            self.stand('raised_bed', x, z, along)
            self.block(x, z, 3.0, 1.24, 0.5, along)
            for i in range(5):
                for j in (-0.27, 0.27):
                    px, pz = self.world(u - 1.16 + i * 0.58, -9.9 + j)
                    self.stand('tray_flowers', px, pz, along, (0.98, 1.2, 1.25), colours[i * 3 // 5], 0.27)
        # Fruit trees with paper labels stand in rows beside the caravan, below a black frame.
        for k in range(33):
            u, v = -9.1 + (k % 11) * 0.46 + r.uniform(-0.08, 0.08), -13.3 + (k // 11) * 0.55 + r.uniform(-0.08, 0.08)
            self.stand('pot_sapling', *self.world(u, v), r.uniform(0, 6), (0.85, r.uniform(0.78, 1.02), 0.85), r.choice(SAPLINGS[4]))
        w = self.between((-1376.55, -563.75), (-1373.1, -562.75)) / 2
        m.paint('Plain', '34363a')
        m.beam((-w, 1.95, 0), (w, 1.95, 0), 0.06, 0.06)
        for x in (-w, w):
            for z in (-0.75, 0.75):
                m.beam((x, 1.95, 0), (x * 1.04, -0.05, z), 0.05, 0.05)
        # Clipped trees and conifers along the northern fence, a heap of soil bags and a barrow by the gate.
        for k, (asset, size) in enumerate((('pot_topiary', 1.0), ('pot_ball', 1.2), ('pot_conifer', 1.35), ('pot_topiary', 0.85), ('pot_conifer', 1.1), ('pot_ball', 1.05), ('pot_conifer', 1.4), ('pot_topiary', 0.95))):
            t = k / 7
            self.stand(asset, -1371.5 + 6.4 * t, -566.9 + 1.75 * t, k, size, 'dfe8c4' if k % 2 else 'f2f2e0')
        self.stand('bag_pile', -1374.6, -568.75, -0.3, (1.05, 1.25, 1.0))
        self.stand('bag_pile', -1372.4, -567.95, 1.1, (0.9, 0.95, 0.9))
        for x, z, tint in ((-1363.6, -565.0, '6f97b5'), (-1362.1, -564.6, 'b9574a'), (-1360.6, -564.2, '6f9a4c')):
            self.stand('soil_bags', x, z, -0.25, 1.0, tint)
        u, v = self.local(-1375.05, -568.75)
        self.put('wheelbarrow', u, self.level(-1375.05, -568.75) - self.floor + 0.9, v, -1.75 + self.angle, (1.0, 1.0, 1.0), 'ffffff', BARROW)
        self.block(-1373.5, -568.4, 3.4, 1.0, 1.0, -0.26)
        m.place()
        # Hops have overgrown the middle of the northern fence.
        ivy = [self.local(*p) for p in ((-1373.4, -568.35), (-1371.4, -567.75), (-1364.0, -565.75), (-1357.4, -563.8))]
        twigs(m, ivy, 0.1, 1.8, 0.3, ['8a9a48', '74893c', '9fa552', '647d36'], 31, 12)

    # -- beds --------------------------------------------------------------------------------------

    def beds(self):
        """Seven beds along Główna, each four pots across, with paths of black fabric between them."""
        r = random.Random(41)
        beds = Polygon(self.STOCK).buffer(-0.2)
        stock = [SHRUBS, GREENS, GRASSES, GREENS, FLOWERS, SHRUBS, CONIFERS, GREENS, HYDRANGEAS, BALLS]
        tall = [SAPLINGS, STANDARDS, SHRUBS, SAPLINGS, GRASSES]
        ends = (12.4, 14.4, 17.6, 19.6, 20.4, 20.4, 19.6)
        for k, end in enumerate(ends):
            middle, v = -8.3 + 3.75 * k, -5.0 if k == 0 else -7.8
            self.block(*self.world(middle, (v + end) / 2), 2.0, end - v, 0.55, -self.angle)
            while v < end - 0.5:
                asset, gap, small, large, tints = r.choice(tall if k > 4 or (v > 12 and k > 1) else stock)
                stop = min(end, v + r.uniform(1.6, 3.8))
                colours = r.sample(tints, 2)
                across = max(2, round(2.1 / gap))
                while v < stop:
                    for i in range(across):
                        if r.random() < (0.55 if k == 0 else 0.7 if k == 1 else 0.84):         # thinly stocked near the street
                            x, z = self.world(middle + (i - (across - 1) / 2) * gap + r.uniform(-0.09, 0.09), v + r.uniform(-0.09, 0.09))
                            size, turn, height, colour = r.uniform(small, large), r.uniform(0, 6.28), r.uniform(0.85, 1.2), colours[r.random() < 0.4]
                            if beds.contains(Point(x, z)):
                                self.stand(asset, x, z, turn, (size, size * height, size), colour)
                    v += gap
                v += 0.35
        # Labels on sticks at the edges of the beds, weeds between the pots and along the wire.
        m = self.m
        for _ in range(46):
            u, v = -8.3 + 3.75 * r.randrange(7) + r.choice([-1.15, 1.15]), r.uniform(-7, 18)
            x, z = self.world(u, v)
            if not beds.contains(Point(x, z)):
                continue
            self.pen(x, z, r.uniform(-0.5, 0.5) - 1.6)
            m.paint('Plain', 'f1f0ea')
            y = r.uniform(0.55, 0.95)
            m.box(-0.006, 0, -0.006, 0.006, y, 0.006, 'ud')
            for s in (1, -1):
                q = [(-0.07, y - 0.02, 0.008 * s), (0.07, y - 0.02, 0.008 * s), (0.07, y + 0.09, 0.008 * s), (-0.07, y + 0.09, 0.008 * s)]
                m.face(q if s > 0 else q[::-1])
        m.place()
        for _ in range(110):
            x, z = self.world(-8.3 + 3.75 * r.randrange(7) + r.choice([-1.3, 1.3]) * r.uniform(0.6, 1.0), r.uniform(-7, 19))
            if beds.contains(Point(x, z)):
                self.stand('tuft', x, z, r.uniform(0, 3), (r.uniform(0.7, 1.2), r.uniform(0.7, 1.5), r.uniform(0.7, 1.2)), r.choice(DRY))
        wire = LineString([(-1378.6, -564.8), (-1380.75, -557.1), (-1383.2, -547.0), (-1386.15, -537.4), (-1386.2, -532.3), (-1383.05, -526.75), (-1381.15, -525.2), (-1358.6, -519.5)])
        for s in range(int(wire.length / 0.75)):
            p = wire.interpolate(s * 0.75 + r.uniform(0, 0.5))
            self.stand('tuft', p.x + r.uniform(-0.9, 1.1), p.y + r.uniform(-0.5, 0.5), r.uniform(0, 3), (r.uniform(0.7, 1.3), r.uniform(0.35, 0.9), r.uniform(0.7, 1.3)), r.choice(DRY + ['ffffff']))

    # -- the street side ---------------------------------------------------------------------------

    def street_side(self):
        """Parking bay of openwork pavers, red pavers at the gate, and what stands on the corner."""
        m = self.m
        kerb = LineString([(-1392.3, -540.5), (-1383.5, -575.8), (-1379.5, -590.2)])
        kerb = max((kerb.offset_curve(d) for d in (-2.92, 2.92)), key=lambda g: g.centroid.x)
        kerb = [p for p in kerb.coords if p[1] < -553] or list(kerb.coords)
        start = (-1386.55, -552.4)
        self.pave([start, *sorted(kerb, key=lambda p: -p[1]), (-1376.4, -588.6), (-1375.75, -587.0), (-1377.55, -576.3), (-1383.75, -551.95)], ('GridPavers', 'b5a996'), 0.05, -self.angle)
        self.pave([(-1377.45, -570.0), (-1378.5, -565.2), (-1380.35, -565.65), (-1379.2, -570.45)], ('Pavers', 'b0766a'), 0.09, self.angle)
        self.stand('utility_cabinet', -1385.75, -529.95, -0.75, (0.72, 0.78, 0.9))
        self.stand('marker_post', -1384.98, -530.0, -0.7, (0.6, 1.25, 0.6))
        self.stand('hydrant_red', -1385.2, -548.7, 1.2)
        self.stand('sign_crossing_plain', -1387.35, -530.8, -0.75)
        for x, z, y, lean, colour in ((-1386.28, -531.25, 0.5, 0.0, 'd3cebf'), (-1385.5, -528.9, 0.86, 0.09, 'dcd7c8')):
            self.pen(x, z, -0.7)                # old stone markers with rounded tops, one of them leaning
            m.paint('Concrete', colour)
            for y0, y1, w0, w1 in ((-0.2, y - 0.1, 0.27, 0.25), (y - 0.1, y - 0.03, 0.25, 0.19), (y - 0.03, y, 0.19, 0.08)):
                l0, l1 = lean * y0 / y, lean * y1 / y
                ring = lambda l, w, h: [(l - w / 2, h, 0.09), (l + w / 2, h, 0.09), (l + w / 2, h, -0.09), (l - w / 2, h, -0.09)]
                low, top = ring(l0, w0, y0), ring(l1, w1, y1)
                for k in range(4):
                    m.quad(low[k], low[(k + 1) % 4], top[(k + 1) % 4], top[k])
            m.face(top)
        self.pen(-1386.28, -531.25, -0.7)
        m.paint('Plain', 'b9793f')
        m.quad((-0.07, 0.14, 0.094), (0.07, 0.14, 0.094), (0.07, 0.36, 0.094), (-0.07, 0.36, 0.094))
        self.pen(-1384.9, -529.2, -0.7)         # yellow plate on a thin post, a water main runs below
        m.paint('Plain', 'c9ccc9')
        m.tube((0, -0.2, 0), (0, 1.0, 0), 0.02, 5)
        m.paint('Plain', 'e3b23c')
        m.box(-0.07, 0.92, 0.02, 0.07, 1.14, 0.035)
        self.stand('sign_priority', -1368.4, -521.3, 1.4)
        # White notice on a post beside the hydrant; the back of a road board on two posts.
        self.pen(-1385.3, -545.8, -1.15)
        m.paint('Plain', '5f5148')
        m.tube((0, -0.2, 0), (0, 1.9, 0), 0.035, 6)
        for k in (1, -1):
            m.paint('Plain', 'f2f2ee' if k > 0 else 'a6abac')
            q = [(-0.38 * k, 1.08, 0.04 * k), (0.38 * k, 1.08, 0.04 * k), (0.38 * k, 1.98, 0.04 * k), (-0.38 * k, 1.98, 0.04 * k)]
            m.face(q)
        m.paint('Plain', '5a6670')
        for k in range(7):
            m.quad((-0.3, 1.18 + k * 0.1, 0.045), (0.05 + 0.04 * (k * 7 % 6), 1.18 + k * 0.1, 0.045), (0.05 + 0.04 * (k * 7 % 6), 1.21 + k * 0.1, 0.045), (-0.3, 1.21 + k * 0.1, 0.045))
        w = self.between((-1387.0, -534.4), (-1386.3, -534.6)) / 2
        for x in (-w, w):
            m.paint('Plain', 'b4b9ba')
            m.tube((x, -0.3, 0), (x, 3.25, 0), 0.04, 6, cap=True)
        m.paint('Plain', '9fa5a7')
        m.box(-w - 0.3, 2.52, 0.04, w + 0.3, 3.22, 0.07)
        m.paint('Plain', 'f2f2ee')
        m.quad((-w - 0.27, 2.55, 0.074), (w + 0.27, 2.55, 0.074), (w + 0.27, 3.19, 0.074), (-w - 0.27, 3.19, 0.074))
        m.paint('Plain', '2f5fa0')
        m.quad((-w - 0.2, 2.62, 0.078), (-w + 0.12, 2.62, 0.078), (-w + 0.12, 2.84, 0.078), (-w - 0.2, 2.84, 0.078))
        m.place()
        r = random.Random(77)
        verge_strip = LineString([(-1382.9, -549.0), (-1385.8, -543.5), (-1387.5, -537.0), (-1387.4, -531.6), (-1385.4, -527.2), (-1382.0, -524.6), (-1370.0, -521.4), (-1360.0, -518.9)])
        for k in range(int(verge_strip.length / 0.55)):
            p = verge_strip.interpolate(k * 0.55 + r.uniform(0, 0.4))
            self.stand('tuft', p.x + r.uniform(-0.5, 0.5), p.y + r.uniform(-0.45, 0.45), r.uniform(0, 3), (r.uniform(0.6, 1.2), r.uniform(0.22, 0.62), r.uniform(0.6, 1.2)), r.choice(DRY + ['ffffff', 'eef2cc']))
        for x, z, body, colour in ((-1384.75, -554.6, 'sedan', '24272b'), (-1379.7, -575.6, 'van', '3f7a4a'), (-1378.4, -581.6, 'hatchback', 'c3c7cb')):
            self.cars.append((x, z, 0.29 + (math.pi if body == 'sedan' else 0), body, colour))

    def north_side(self):
        """Parcel lockers beside the gate, the technical cabin of a car wash, thujas along the sidewalk, the yard."""
        m = self.m
        self.stand('parcel_lockers', -1374.75, -572.75, -1.86, (1.0, 1.1, 1.0))
        self.block(-1374.75, -572.75, 4.7, 0.8, 2.5, -1.86)
        self.fence('mesh_green', WIRE, [(-1375.25, -575.4), (-1373.1, -586.8)], 1.4)
        r = random.Random(12)
        for k in range(12):
            t = k / 11
            size = r.uniform(1.05, 1.25)
            self.stand('thuja', -1374.6 + 2.1 * t + r.uniform(-0.05, 0.05), -576.1 - 10.2 * t, r.uniform(0, 6), (size, r.uniform(0.78, 0.95), size), r.choice(['f2f2bc', 'e9efc0', 'fbf6c8']))
        for x, z, size in ((-1377.5, -570.5, 0.5), (-1377.0, -570.9, 0.58), (-1376.3, -570.5, 0.48)):          # goldenrod by the gate post
            self.stand('shrub', x, z, x, (size * 0.62, size * 1.1, size * 0.62), 'dfe08a')
        # Cabin of grey panels: machines for coins on its street side, a small window towards the plants.
        north, corner, east = (-1367.3, -571.59), (-1368.65, -568.0), (-1363.74, -566.16)
        wide, deep, tall = self.between(north, corner), math.dist(corner, east), 3.12
        half = wide / 2
        m.paint('Plain', 'd5d8d5')
        m.box(-half, -0.1, -deep, half, tall - 0.12, 0.0, 'd')
        m.paint('Plain', 'b9bfc0')
        m.box(-half - 0.04, tall - 0.12, -deep - 0.04, half + 0.04, tall, 0.04)
        m.paint('Plain', 'aeb3b2')
        for y in (1.0, 2.0):
            m.quad((-half, y, 0.004), (half, y, 0.004), (half, y + 0.015, 0.004), (-half, y + 0.015, 0.004))
            m.quad((half + 0.004, y, 0.0), (half + 0.004, y, -deep), (half + 0.004, y + 0.015, -deep), (half + 0.004, y + 0.015, 0.0))
        for x0, y0, x1, y1, out, colour in ((-1.5, 2.5, -1.27, 2.82, 0.14, 'e9ebea'), (0.95, 2.5, 1.14, 2.8, 0.1, 'a8683f'), (1.0, 2.28, 1.12, 2.42, 0.03, '8c9294'),
                                            (-1.62, 1.55, -0.85, 1.82, 0.03, 'f4f4f1'), (-1.5, 0.95, -0.95, 1.42, 0.12, '3f4a52'), (-0.55, 0.95, 0.0, 1.42, 0.12, '3f4a52')):
            m.paint('Plain', colour)
            m.box(x0, y0, 0.0, x1, y1, out, 'b')
        for x0, y0, x1, y1, z, colour in ((-1.55, 1.7, -0.92, 1.77, 0.034, 'b8322c'), (-1.45, 1.6, -1.02, 1.67, 0.034, 'b8322c'), (-1.5, 1.44, -0.95, 1.53, 0.02, 'c0392f'), (-0.55, 1.44, 0.0, 1.53, 0.02, 'c0392f'),
                                          (-1.42, 1.15, -1.14, 1.35, 0.124, '9fc3d6'), (-0.47, 1.15, -0.19, 1.35, 0.124, '9fc3d6')):
            m.paint('Plain', colour)
            m.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))
        for grow, name, colour, out in ((0.05, 'Plain', 'f1f1ee', 0.012), (0.0, 'Glass', '5a666d', 0.02)):
            m.paint(name, colour)
            m.quad((half + out, 2.32 - grow, -1.0 + grow), (half + out, 2.32 - grow, -1.32 - grow), (half + out, 2.62 + grow, -1.32 - grow), (half + out, 2.62 + grow, -1.0 + grow))
        m.place()
        self.block(*self.mid(north, corner, deep / 2), wide, deep, tall, math.atan2(north[1] - corner[1], corner[0] - north[0]))
        for x, z, yaw, body, colour in ((-1359.6, -575.6, 0.5, 'sedan', '3b4046'), (-1356.3, -574.4, 0.45, 'hatchback', 'e9e9e6'), (-1366.2, -583.4, 1.9, 'van', 'f0f0ee')):
            self.cars.append((x, z, yaw, body, colour))
        self.fence('sheet', '3c6b47', [(-1346.6, -569.2), (-1345.4, -575.6)], 1.9)
        # A round concrete pole; one wire crosses the street, one feeds the blue house, one the workshops.
        x, z, tall = -1350.17, -560.05, 8.2
        self.pen(x, z)
        m.paint('Concrete', 'd0cabb')
        m.tube((0, -0.3, 0), (0, tall, 0), 0.125, 8, 0.085, cap=True)
        m.paint('Plain', '6b7072')
        for y in (tall - 0.18, tall - 0.55):
            m.beam((-0.26, y, 0.0), (0.26, y, 0.0), 0.05, 0.05)
        m.paint('Plain', 'e8e8e2')
        for y in (tall - 0.18, tall - 0.55):
            for q in (-0.23, 0.23):
                m.tube((q, y + 0.02, 0), (q, y + 0.14, 0), 0.035, 6, 0.025, cap=True)
        m.place()
        self.block(x, z, 0.3, 0.3, 4)
        self.hang_wire((x - 0.2, tall - 0.06, z), (-1392.4, tall, -574.4), 1.1)
        self.hang_wire((x - 0.2, tall - 0.4, z), (-1392.4, tall - 0.3, -574.4), 1.2)
        self.hang_wire((x + 0.2, tall - 0.06, z), (-1341.4, 5.2, -543.2), 0.3)
        self.hang_wire((x, tall - 0.4, z), (-1346.5, 4.4, -579.0), 0.5)

    # -- behind the plot ---------------------------------------------------------------------------

    def garages(self):
        """Three open garages under a roof of old corrugated sheets, streaked with rust."""
        m = self.m
        north, south = (-1346.87, -568.72), (-1349.03, -560.63)
        half = self.between(north, south) / 2           # x from north to south, the openings look at +z
        deep, front, top, out = 6.6, 3.36, 4.85, 0.75
        plaster, dirty = 'e6e2d6', 'c3bdae'
        piers = [(-half, -half + 0.55), (-half + 2.45, -half + 3.0), (-half + 4.91, -half + 5.45), (half - 0.75, half)]
        m.paint('Plaster', plaster)
        for x0, x1 in piers:
            m.box(x0, -DOWN, -0.4, x1, 2.84, 0.0, 'du')
        m.paint('Plaster', dirty)
        for x0, x1 in piers:
            m.quad((x0, -0.1, 0.006), (x1, -0.1, 0.006), (x1, 0.34, 0.006), (x0, 0.42, 0.006))
        for (_, x0), (x1, _) in zip(piers, piers[1:]):
            m.paint('Boards', '4a4c4a')
            m.quad((x0, -0.1, -0.35), (x1, -0.1, -0.35), (x1, 2.84, -0.35), (x0, 2.84, -0.35))
            m.paint('Plain', '2c2e2e')
            c = (x0 + x1) / 2
            m.box(c - 0.012, 0, -0.35, c + 0.012, 2.8, -0.335, 'bud')
            for y in (0.5, 2.2):
                m.box(x0 + 0.05, y, -0.35, x1 - 0.05, y + 0.1, -0.325, 'b')
        m.paint('Boards', '564e47')
        m.box(-half, 2.84, -0.42, half, front, 0.03)
        slope = (top - front) / (deep / 2)
        for s in (-1, 1):
            x = s * half
            m.paint('Plaster', plaster)
            towards(m, [(x, -DOWN, 0), (x, -DOWN, -deep), (x, front, -deep), (x, top, -deep / 2), (x, front, 0)], (s, 0, 0))
            m.paint('Plaster', dirty)
            towards(m, [(x + s * 0.01, -0.1, -0.02), (x + s * 0.01, -0.1, -deep + 0.02), (x + s * 0.01, 0.45, -deep + 0.02), (x + s * 0.01, 0.6, -deep / 2), (x + s * 0.01, 0.38, -0.02)], (s, 0, 0))
        m.paint('Plaster', plaster)
        m.quad((half, -DOWN, -deep), (-half, -DOWN, -deep), (-half, front, -deep), (half, front, -deep))
        # White sheets in two courses; the rust runs down from the seams, most of all along the edges.
        r = random.Random(19)
        rise = lambda z: front + 0.05 + slope * (deep / 2 - abs(z + deep / 2))
        left, right = -half - 0.65, half + 0.15
        rust = ('a5583f', 'b0694c', '94503d', 'b97a5e', 'a8644a')

        def lay(x0, x1, z0, z1, lift):
            towards(m, [(x0, rise(z0) + lift, z0), (x1, rise(z0) + lift, z0), (x1, rise(z1) + lift, z1), (x0, rise(z1) + lift, z1)], (0, 1, 0))
        count = 11
        for ridge_side in (1, -1):
            edge, crest = (out, -deep / 2) if ridge_side > 0 else (-deep - 0.35, -deep / 2)
            for k in range(count):
                x0, x1 = left + (right - left) * k / count, left + (right - left) * (k + 1) / count
                for low, high in ((0.0, 0.52), (0.5, 1.0)):
                    m.paint('Corrugated', r.choice(['e6e8e6', 'dadedd', 'eceeea', 'd3d7d6']))
                    lay(x0, x1, edge + (crest - edge) * low, edge + (crest - edge) * high, 0.004 * (k % 2) + (0.006 if low == 0 else 0))
            for k in range(58 if ridge_side > 0 else 26):
                seam = r.random() < 0.6             # along the edge of a sheet, or anywhere
                x0 = left + (right - left) * (r.randrange(count) / count if seam else r.random()) + r.uniform(-0.06, 0.06)
                x0, wide = max(left, x0), r.choice([0.09, 0.09, 0.18, 0.18, 0.27, 0.36])
                x1 = min(right, x0 + wide)
                start = r.choice([0.0, 0.0, 0.0, 0.5, 0.5, r.random() * 0.6])
                stop = min(1.0, start + r.choice([0.2, 0.32, 0.5, 0.5, 0.5, 1.0]) * r.uniform(0.8, 1.1))
                m.paint('Corrugated', r.choice(rust))
                lay(x0, x1, edge + (crest - edge) * start, edge + (crest - edge) * stop, 0.014 + 0.001 * (k % 5))
        m.paint('Boards', '5c5148')
        towards(m, [(left, rise(out) - 0.05, out), (right, rise(out) - 0.05, out), (right, front, 0.0), (left, front, 0.0)], (0, -1, 0))
        m.paint('Plain', '3a3633')
        m.box(left, rise(out) - 0.1, out - 0.03, right, rise(out) - 0.01, out)
        m.paint('Corrugated', 'd9dcda')
        ridge_cap(m, (left, top + 0.06, -deep / 2), (right, top + 0.06, -deep / 2), 0.2, 0.06)
        m.paint('Brick', '8a5a4a')
        m.box(-1.75, top - 0.3, -deep / 2 - 0.8, -1.35, top + 0.4, -deep / 2 - 0.4, 'd')
        m.paint('Plain', '7a4a3a')
        m.tube((3.4, top - 0.3, -2.7), (3.4, top + 0.42, -2.7), 0.07, 6, cap=True)
        # A lower shed leans on the back.
        m.paint('Plaster', dirty)
        m.box(-half + 0.2, -DOWN, -deep - 6.2, half - 0.3, 2.62, -deep, 'dbu')
        m.quad((half - 0.3, -DOWN, -deep - 6.2), (-half + 0.2, -DOWN, -deep - 6.2), (-half + 0.2, 2.62, -deep - 6.2), (half - 0.3, 2.62, -deep - 6.2))
        m.paint('Corrugated', 'b9c2c6', turn=True)
        m.quad((-half, 2.92, -deep), (half - 0.1, 2.92, -deep), (half - 0.1, 2.62, -deep - 6.5), (-half, 2.62, -deep - 6.5))
        m.place()
        self.block(*self.mid(north, south, (deep + 6.2) / 2), 2 * half, deep + 6.2, 3.0, math.atan2(north[1] - south[1], south[0] - north[0]))

    @staticmethod
    def mid(left, right, back):
        """The point `back` metres behind the middle of a front."""
        n = math.dist(left, right)
        dx, dz = (right[0] - left[0]) / n, (right[1] - left[1]) / n
        return (left[0] + right[0]) / 2 + dz * back, (left[1] + right[1]) / 2 - dx * back

    def blue_house(self):
        """Two homes under one steep brown roof: timber truss in the western gable, a balcony between it and the lean-to."""
        m = self.m
        m.place()
        (ox, oz), yaw = self.local(-1347.65, -539.55), 0.218 - self.angle
        c, k = math.cos(yaw), math.sin(yaw)
        blue, plinth, brown, russet, wood = '9ab8ea', 'a3aebd', '5b5552', '6a5750', '4f4640'
        width, length, middle = 10.6, 19.8, 9.9         # across the ridge, along it, and to where the homes meet
        peak, crest, tan = 5.3, 10.22, 0.872
        at = lambda t, y, s: (ox + t * c - s * k, y, oz + t * k + s * c)          # t eastwards, s southwards from the north-western corner

        def wall(t0, s0, t1, s1):
            """From its left end to its right end, as seen from outside."""
            (a, _, b), (p, _, q) = at(t0, 0, s0), at(t1, 0, s1)
            return Wall(p, q, a, b)

        def stack(t, s, w, d, foot, top, colour):
            """A chimney with a slab on top."""
            shaft = Polygon([at(t + i * w / 2, 0, s + j * d / 2)[::2] for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            m.paint('Plaster', colour)
            m.plan(shaft, foot, top)
            m.paint('Concrete', mix(colour, '9a968f', 0.5))
            m.plan(shaft.buffer(0.05, join_style='mitre'), top, top + 0.07)
        over = lambda s: crest - tan * abs(s - peak)
        under = lambda s: over(s) - 0.12
        bands = [(0.45, 'Plaster', plinth), (99, 'Plaster', blue)]
        net = 'e3e7ea'
        gable = wall(0, 0, 0, width)
        for s, y, w in ((3.33, 5.2, 1.38), (7.2, 5.2, 1.36), (2.68, 2.3, 1.42), (7.95, 2.3, 1.36)):
            window(m, gable, s, y, w, 1.36, (0.5,), (), glass='39444b', curtain=[(0.05, 0.3, 0.95, 0.95, net)] if y > 4 else [(0.05, 0.05, 0.4, 0.95, 'c9b7a6'), (0.6, 0.05, 0.95, 0.95, net)], sill='e6e7e6')
        gable.draw(m, [(0, -DOWN), (width, -DOWN), (width, under(width)), (peak, under(peak)), (0, under(0))], bands)
        yard = wall(0, width, length, width)
        for t in (2.0, 6.2, 12.6, 16.8):
            window(m, yard, t, 2.2, 1.3, 1.4, (0.5,), (), glass='39444b', sill='e6e7e6')
        for t in (4.1, 14.7):
            window(m, yard, t, 0.9, 1.7, 2.3, (0.5,), (), glass='323c42', sill=None)
        yard.draw(m, [(0, -DOWN), (length, -DOWN), (length, under(width)), (0, under(width))], [bands[0], (3.6, 'Plaster', 'e9ebea'), bands[1]])
        far = wall(length, width, length, 0)
        for s in (3.4, 7.3):
            window(m, far, s, 5.2, 1.36, 1.36, (0.5,), (), glass='39444b', sill='e6e7e6')
        far.draw(m, [(0, -DOWN), (width, -DOWN), (width, under(0)), (width - peak, under(peak)), (0, under(width))], bands)
        lane = wall(length, 0, 0, 0)
        window(m, lane, length - 4.9, 2.6, 0.8, 1.07, (0.5,), (), glass='39444b')
        window(m, lane, length - 17.0, 2.4, 1.1, 1.2, (0.5,), (), glass='39444b')
        lane.draw(m, [(0, -DOWN), (length, -DOWN), (length, under(0)), (0, under(0))], bands)
        # The roof, half of it a little redder; a seam runs over it where the homes meet.
        a, b, low, high = -0.75, length + 0.5, -0.72, width + 0.72
        front = roof(m, [at(a, over(high), high), at(middle, over(high), high), at(middle, crest, peak), at(a, crest, peak)], brown, wood, 'RoofTile')
        other = roof(m, [at(middle, over(high), high), at(b, over(high), high), at(b, crest, peak), at(middle, crest, peak)], russet, wood, 'RoofTile')
        roof(m, [at(middle, over(low), low), at(a, over(low), low), at(a, crest, peak), at(middle, crest, peak)], brown, wood, 'RoofTile')
        roof(m, [at(b, over(0.2), 0.2), at(middle, over(0.2), 0.2), at(middle, crest, peak), at(b, crest, peak)], russet, wood, 'RoofTile')
        for t0, t1, colour in ((a, middle, brown), (middle, b, russet)):
            m.paint('RoofTile', mix(colour, '241c18', 0.3))
            ridge_cap(m, at(t0, crest, peak), at(t1, crest, peak), 0.18, 0.08)
        out = tuple(p - q for p, q in zip(at(-1, 0, 0), at(0, 0, 0)))
        for s in (low, high):
            verge(m, at(a - 0.012, over(s), s), at(a - 0.012, crest + 0.03, peak), out, wood, 0.24)
        for s in (0.2, high):
            verge(m, at(b + 0.012, over(s), s), at(b + 0.012, crest + 0.03, peak), tuple(-q for q in out), wood, 0.24)
        m.paint('Plain', '7a4a3c')
        for s0 in (2.0, high - 0.05):
            m.beam(at(middle, over(s0) + 0.05, s0), at(middle, crest + 0.05, peak), 0.13, 0.12)
        # The corners under the eaves are boarded up.
        for edge, inner, way in ((low + 0.05, 0.42, -1), (high - 0.05, width - 0.42, 1)):
            m.paint('Boards', wood)
            foot, plane = 4.6, a + 0.06
            towards(m, [at(plane, foot, edge), at(plane, foot, inner), at(plane, over(inner) - 0.2, inner), at(plane, over(edge) - 0.2, edge)], out)
            towards(m, [at(plane, foot, inner), at(0, foot, inner), at(0, over(inner) - 0.2, inner), at(plane, over(inner) - 0.2, inner)], tuple(p - q for p, q in zip(at(0, 0, -way), at(0, 0, 0))))
            towards(m, [at(plane, foot, edge), at(plane, foot, inner), at(0, foot, inner), at(0, foot, edge)], (0, -1, 0))
        stack(7.2, 4.9, 0.45, 0.5, 9.4, 10.62, '4a4441')
        stack(9.35, 4.8, 0.5, 0.42, 9.4, 10.42, '4a4441')
        stack(11.9, 6.1, 0.55, 0.9, 9.0, 10.85, '57504b')
        m.paint('Plain', '3b3836')
        for t, s in ((8.1, 5.75), (8.5, 5.85)):
            m.tube(at(t, over(s) - 0.1, s), at(t, over(s) + 0.45, s), 0.06, 6, cap=True)
        # Solar panels on the farther home, one roof window in each half of the southern slope.
        for column in range(4):
            for row in range(4):
                s0, t0 = 2.75 + column * 1.74, 3.0 + row * 1.05
                m.paint('Plain', 'b7bcc0')
                m.face([other.at(p, q, 0.09) for p, q in ((s0, t0), (s0 + 1.72, t0), (s0 + 1.72, t0 + 1.03), (s0, t0 + 1.03))])
                m.paint('Glass', '27406e')
                m.face([other.at(p, q, 0.1) for p, q in ((s0 + 0.03, t0 + 0.03), (s0 + 1.69, t0 + 0.03), (s0 + 1.69, t0 + 1.0), (s0 + 0.03, t0 + 1.0))])
        for slope, s, t in ((front, 8.28, 1.42), (other, 2.4, 1.3), (other, 6.5, 1.3)):
            m.paint('Plain', '4b4e50')
            slope.frame(m, s, t, s + 0.95, t + 1.2, 0.1, 0.07)
            m.paint('Glass', '8fa3b0')
            m.face([slope.at(p, q, 0.085) for p, q in ((s + 0.06, t + 0.06), (s + 0.89, t + 0.06), (s + 0.89, t + 1.14), (s + 0.06, t + 1.14))])
        m.paint('Plain', 'c9cccd')              # flue of a stove, round the eaves
        for p, q in ((at(9.3, 3.7, width), at(9.6, 4.75, high + 0.22)), (at(9.6, 4.75, high + 0.22), at(9.6, 6.5, high + 0.22))):
            m.tube(p, q, 0.09, 8, cap=True)
        # Timber truss in front of the gable.
        m.paint('Boards', '6a5b4e')
        plane = a + 0.12
        m.beam(at(plane, 6.85, 1.6), at(plane, 6.85, width - 1.6), 0.16, 0.24)
        m.beam(at(plane, 6.85, peak), at(plane, 9.95, peak), 0.18, 0.18)
        for way in (-1, 1):
            m.beam(at(plane, 7.0, peak + way * 0.1), at(plane, 8.55, peak + way * 1.55), 0.14, 0.16)
        for s in (1.6, width - 1.6):
            m.beam(at(plane, 6.85, s), at(0, 6.85, s), 0.14, 0.18)
        # Each home has a lean-to on the north side under a long shallow roof, the farther one a little higher.
        shed = lambda s: 5.2 + 0.305 * (s + 5.2)
        side = wall(6.9, -3.5, 6.9, 0)
        window(m, side, 2.95, 4.2, 0.82, 1.9, (), (), glass='2c363c', sill=None)
        window(m, side, 1.55, 1.35, 0.85, 2.27, (), (0.55,), colour='e9e3da', glass='6a4a38', sill=None)
        window(m, side, 2.95, 1.35, 0.8, 1.97, (), (), glass='2b2220', sill=None)
        side.draw(m, [(0, -DOWN), (3.5, -DOWN), (3.5, shed(0) - 0.14), (0, shed(-3.5) - 0.14)], bands)
        for t0, t1, s, lift in ((6.9, middle, -3.5, 0.0), (middle, 13.1, -3.9, 0.3)):
            face = wall(t1, s, t0, s)
            if lift:
                window(m, face, 1.6, 2.2, 1.2, 1.3, (0.5,), (), glass='39444b')
            face.draw(m, [(0, -DOWN), (t1 - t0, -DOWN), (t1 - t0, shed(s) + lift - 0.14), (0, shed(s) + lift - 0.14)], bands)
        wall(middle, -3.9, middle, -3.5).draw(m, [(0, -DOWN), (0.4, -DOWN), (0.4, shed(-3.5) + 0.16), (0, shed(-3.9) + 0.16)], bands)
        end = wall(13.1, 0, 13.1, -3.9)
        end.draw(m, [(0, -DOWN), (3.9, -DOWN), (3.9, shed(-3.9) + 0.16), (0, shed(0) + 0.16)], bands)
        for t0, t1, foot, top, lift, colour, trim in ((6.75, middle, -5.2, 2.1, 0.0, brown, wood), (middle + 0.02, 13.25, -4.7, 2.55, 0.3, '6d6c6b', 'b9b79f')):
            roof(m, [at(t1, shed(foot) + lift, foot), at(t0, shed(foot) + lift, foot), at(t0, shed(top) + lift, top), at(t1, shed(top) + lift, top)], colour, trim, 'RoofTile')
            for t, way in ((t0, 1), (t1, -1)):
                verge(m, at(t - 0.012 * way, shed(foot) + lift, foot), at(t - 0.012 * way, shed(top) + lift, top), tuple(q * way for q in out), trim, 0.24)
        stack(8.15, -3.05, 0.42, 0.42, 5.6, 6.85, '8d8a80')
        # The balcony fills the corner between lean-to and house.
        t0, t1, s0, s1 = 4.4, 6.9, -4.15, -0.03
        floor = Polygon([at(t, 0, s)[::2] for t, s in ((t0, s0), (t1, s0), (t1, s1), (t0, s1))])
        m.paint('Boards', '453a34')
        m.plan(floor, 3.87, 4.09)
        m.flat(floor, lambda x, z: (x, 3.87, z), 1)
        m.paint('Boards', '3c3029')
        for posts in (((t1, s0), (5.65, s0), (t0, s0)), ((t0, s0), (t0, -3.6), (t0, -1.86), (t0, s1 - 0.1))):
            for t, s in posts:
                m.beam(at(t, 4.05, s), at(t, 5.16, s), 0.09, 0.09)
            for (t, s), (q, w) in zip(posts, posts[1:]):
                m.beam(at(t, 4.28, s), at(q, 5.02, w), 0.05, 0.07)
                m.beam(at(t, 5.02, s), at(q, 4.28, w), 0.05, 0.07)
                m.beam(at(t, 5.1, s), at(q, 5.1, w), 0.1, 0.07)
                m.beam(at(t, 4.24, s), at(q, 4.24, w), 0.07, 0.06)
        # Gutters and downpipes.
        m.paint('Plain', '3a3431')
        for p, q, s, y in ((a, 6.75, low - 0.06, over(low)), (a, b, high + 0.06, over(high)), (middle, b, 0.14, over(0.2)), (6.75, middle, -5.26, shed(-5.2)), (middle, 13.25, -4.76, shed(-4.7) + 0.3)):
            m.tube(at(p, y - 0.06, s), at(q, y - 0.06, s), 0.065, 6)
        for t, s, y, over_t, over_s in ((0.12, -0.07, 4.5, 0.5, low), (0.12, width + 0.07, 4.5, 0.5, high), (9.7, -3.57, 4.6, 9.7, -5.2), (t1 - 0.1, s0 - 0.05, 3.9, t1 - 0.1, s0 - 0.05)):
            m.tube(at(over_t, y + 0.4, over_s), at(t, y, s), 0.045, 6)
            m.tube(at(t, y, s), at(t, 0, s), 0.045, 6)
        for t, s, across, along, tall in ((length / 2, width / 2, length, width, 6.5), (8.4, -1.75, 3.0, 3.5, 5.0), (11.5, -1.95, 3.2, 3.9, 5.0)):
            u, _, v = at(t, 0, s)
            self.block(*self.world(u, v), across, along, tall, -0.218)

    def behind(self):
        """Walnut trees and a dark hedge beyond the paved yard, a grey shed by the garages, conifers around the blue house."""
        for asset, x, z, size, tall, tint in (
                ('maple', -1331.4, -559.7, 1.15, 1.1, 'e2ebc8'), ('maple', -1333.6, -552.4, 0.72, 1.0, 'dce8c0'),
                ('thuja_big', -1334.5, -547.4, 1.75, 1.2, 'a9b88f'), ('thuja_big', -1334.4, -549.4, 1.3, 1.05, '9fae88'), ('thuja_big', -1334.4, -545.6, 1.2, 1.08, '94a37e'),
                ('thuja_big', -1334.6, -544.3, 1.15, 1.02, '9aa984'), ('thuja_big', -1335.3, -543.2, 1.2, 1.1, '8f9e7a'), ('thuja_big', -1326.8, -540.2, 1.7, 0.75, 'c3cfa4'),
                ('spruce', -1345.6, -523.4, 1.1, 1.02, 'cfdcc6'), ('thuja_big', -1343.0, -526.6, 1.2, 0.95, 'a3b288'), ('thuja_big', -1341.0, -526.0, 1.3, 1.0, '9cab83'), ('pine', -1337.5, -519.5, 0.95, 0.9, 'd6dfc6')):
            self.stand(asset, x, z, x * 1.7, (size, tall, size), tint)
        m = self.m
        m.place()
        corners = [self.local(*p) for p in ((-1343.8, -556.2), (-1336.8, -554.2), (-1336.2, -557.0), (-1343.4, -559.0))]
        shed = Polygon(corners)
        m.paint('Boards', '8a8378')
        m.plan(shed.buffer(-0.25, join_style='mitre'), -DOWN, 2.5)
        m.paint('Corrugated', '6c6e70')
        m.plan(shed, 2.45, 2.62)
        self.block(-1340.05, -556.6, 7.0, 2.5, 2.6, -0.27)
        self.cars.append((-1341.0, -551.1, 0.3 - math.pi / 2, 'van', 'eef0ef'))
