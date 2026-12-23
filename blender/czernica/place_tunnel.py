"""The plot behind Jana Pawła II 3 with its white tunnel greenhouse, and the track that leads there.

The track runs from the street along the north side of the house. Neither is in the map data. Sizes
and positions come from a satellite picture fitted to the state's aerial photo by the roofs around
it, good to about a metre. What a picture from above cannot show is a guess: the inside of the
tunnel, the height of the fences, and what exactly the stacks beside it are.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring, unary_union

from kit_farm import tunnel
from meshkit import mix, towards
from placekit import Place, blob, place, smooth

# Trodden earth and sand: the texture of old asphalt has the right specks and cracks.
EARTH = 'Asphalt'
DRY = ['e0d6a2', 'd3c790', 'c7c48a', 'b9c083', 'd9cc98']          # tall grass at the edge of the plot
SAND, GRIT = 'b3a07a', 'b4ab96'


@place
class TunnelPlot(Place):
    """u runs along the tunnel, away from its open end; v from the tunnel towards the track."""

    name = 'dzialka_z_tunelem'
    ids = ('8e559779',)                           # the shed on the lawn south of the track
    centre, angle = (55.8, 37.3), math.radians(16.4)
    LENGTH, HALF, HEIGHT, BAYS = 31.0, 3.75, 3.6, 15
    # Fences: north of the plot, east of it, and along the track up to the gate.
    NORTH = [(42.9, 24.15), (82.3, 36.63), (100.4, 42.4)]
    CORNER, GATE_NORTH, GATE_SOUTH = (73.6, 67.2), (144.6, 89.7), (143.45, 93.9)
    LAWN = [(25.0, 57.4), (35.0, 60.5), (55.0, 66.8), (70.0, 71.6), (79.0, 74.2), (87.0, 76.9)]      # where the grass south of the track begins
    # The track ends at the corner of the tunnel; a branch leads to the place where cars turn.
    TRACK = [(148.6, 92.6), (144.0, 91.75), (134.8, 88.95), (119.4, 84.05), (107.2, 80.15), (96.0, 76.6), (84.0, 72.85), (77.5, 70.9), (72.0, 69.3), (68.8, 65.2),
             (67.0, 60.0), (66.4, 54.0), (66.6, 50.0), (67.0, 46.8)]
    BRANCH = [(67.2, 60.6), (65.4, 55.8), (61.0, 52.6), (54.0, 53.0), (47.6, 54.4), (42.6, 54.6)]
    RING = (39.0, 49.6)
    area = unary_union([
        Polygon([(43.0, 23.0), (83.6, 35.8), (75.6, 65.6), (145.8, 87.6), (149.0, 88.4), (148.2, 94.4), (143.4, 94.2), (134.0, 91.4), (116.0, 86.6), (96.0, 80.0), (87.0, 77.0), (25.0, 58.0), (24.0, 57.0), (33.0, 40.0)]),
        Polygon([(25.0, 57.4), (87.0, 76.9), (96.0, 79.6), (91.8, 93.4), (89.0, 103.2), (60.0, 94.6), (39.0, 88.0), (32.0, 85.4), (22.6, 82.0)])])

    def build(self):
        self.grounds()
        self.track()
        self.fences_and_gate()
        self.greenhouse()
        self.low_tunnel()
        self.stacks()
        self.lawn()
        self.plants()

    # -- ground ------------------------------------------------------------------------------------

    def grounds(self):
        # Rough dry grass, trodden bare in places; the lawn next door is mown and green.
        plot = Polygon([(43.0, 24.3), (82.2, 36.7), (73.7, 67.0), (74.4, 71.6), (70.0, 71.4), (55.0, 66.6), (35.0, 60.3), (26.0, 57.4), (31.0, 45.6), (28.6, 41.4), (26.4, 36.0),
                        (26.8, 30.4), (30.2, 27.4), (36.0, 28.4), (40.4, 27.0)])
        self.pave(plot, ('Grass', 'aba46a'), 0.006, self.angle)
        lawn = Polygon([*self.LAWN, (96.0, 79.6), (91.8, 93.4), (89.0, 103.0), (60.0, 94.2), (39.0, 87.6), (32.0, 85.0), (23.0, 81.6)])
        self.pave(lawn, ('Grass', '6c8f40'), 0.006, 1.2)
        r = random.Random(5)
        spots = [((3.4, 21.6), 7.4, 5.6, 'b8a67e'), ((-3.0, 25.2), 5.0, 3.0, 'b0a077'), ((9.5, 26.4), 4.6, 3.0, 'b3a27a'), ((-9.0, 9.2), 5.2, 2.6, 'a99c70'), ((12.2, 13.5), 2.6, 6.0, 'a89c78'),
                 ((20.0, 8.6), 4.2, 7.6, 'a39a80'), ((19.6, 16.4), 4.0, 3.2, '9b9079'), ((3.0, 11.6), 5.4, 2.4, '9fa068'), ((-19.6, 0.2), 4.2, 4.4, 'c0b08c'), ((18.0, 0.8), 2.2, 3.4, 'aa9f82')]
        for k, ((u, v), across, along, colour) in enumerate(spots):
            self.pave(blob(*self.world(u, v), across, along, 40 + k, self.angle, 0.42), (EARTH, colour), 0.012 + 0.001 * k, self.angle)
            for _ in range(3):               # frayed edges
                a = r.uniform(0, 6.28)
                x, z = self.world(u + math.cos(a) * across * 1.05, v + math.sin(a) * along * 1.05)
                self.pave(blob(x, z, r.uniform(0.5, 1.4), r.uniform(0.4, 1.0), r.randint(0, 999), r.uniform(0, 3), 0.5), (EARTH, colour), 0.011, self.angle)

    def trail(self, line, half, seed, wander=0.25, step=1.6):
        """A strip along a line whose edges wander, as wheels leave them."""
        r = random.Random(seed)
        n = max(2, round(line.length / step))
        sides = [[], []]
        for k in range(n + 1):
            p, q = line.interpolate(k / n, normalized=True), line.interpolate(min(1.0, k / n + 0.001), normalized=True)
            o = line.interpolate(max(0.0, k / n - 0.001), normalized=True)
            d = math.hypot(q.x - o.x, q.y - o.y) or 1
            nx, nz = -(q.y - o.y) / d, (q.x - o.x) / d
            for i, s in enumerate((1, -1)):
                off = s * half * (1 + r.uniform(-wander, wander))
                sides[i].append((p.x + nx * off, p.y + nz * off))
        soft = half * 0.4
        return Polygon(sides[0] + sides[1][::-1]).buffer(-soft / 2).buffer(soft).buffer(-soft / 2)

    @staticmethod
    def curve(points, rounds=2):
        """Cuts the corners of a path until it bends softly."""
        for _ in range(rounds):
            out = [points[0]]
            for (ax, az), (bx, bz) in zip(points, points[1:]):
                out += [(ax * 0.75 + bx * 0.25, az * 0.75 + bz * 0.25), (ax * 0.25 + bx * 0.75, az * 0.25 + bz * 0.75)]
            points = [*out, points[-1]]
        return LineString(points)

    def track(self):
        way, branch = self.curve(self.TRACK), self.curve(self.BRANCH)
        cut = way.project(Point(94.0, 76.0))                  # grit beside the house, sand further on
        near, far = substring(way, 0, cut + 1.5), substring(way, cut, way.length)
        light = mix(SAND, 'efe2c2', 0.45)
        self.pave(self.trail(near, 1.6, 1, 0.14, 2.4), ('Gravel', GRIT), 0.026, 0.3)
        self.pave(self.trail(far, 1.5, 2, 0.22, 2.4), (EARTH, SAND), 0.024, 0.3)
        self.pave(self.trail(branch, 1.35, 3, 0.3, 2.4), (EARTH, mix(SAND, '9c9a62', 0.35)), 0.022, 0.3)
        self.pave(self.trail(substring(way, 9, cut), 0.27, 4, 0.55, 1.3), ('Grass', '9c9a62'), 0.036, 0.3)
        self.pave(self.trail(substring(way, cut, way.length - 3), 0.36, 5, 0.5, 1.3), ('Grass', 'a29c60'), 0.034, 0.3)
        self.pave(self.trail(branch, 0.42, 6, 0.5, 1.3), ('Grass', 'a8a266'), 0.034, 0.3)
        for off in (-0.78, 0.78):
            for part, look, colour in ((substring(way, 3, cut), 'Gravel', mix(GRIT, 'f0ebdd', 0.4)), (substring(way, cut, way.length), EARTH, light), (branch, EARTH, light)):
                self.pave(self.trail(part.offset_curve(off), 0.24, 7 + off, 0.2, 2.6), (look, colour), 0.038, 0.3)
        # The mouth: grit washed out as far as the sidewalk.
        self.pave(smooth([(148.9, 88.7), (147.7, 95.4), (143.9, 94.3), (142.6, 92.6), (143.6, 89.6), (145.6, 89.4)], 0.6), ('Gravel', GRIT), 0.03, 0.3)
        # Beside the end of the house a strip of grit leads round to the garden.
        self.pave(smooth([(112.2, 82.2), (117.6, 84.0), (115.6, 92.6), (111.4, 91.4)], 0.6), ('Gravel', 'aaa28e'), 0.022, 0.3)
        # Rings of wheel marks where the cars turn on the plot, and a spur to the open end of the tunnel.
        x, z = self.RING
        for radius, wide, seed, colour in ((6.3, 0.26, 1, 'b3a27a'), (5.5, 0.3, 2, 'bcac86'), (4.6, 0.26, 3, 'b3a27a'), (3.9, 0.32, 4, 'bcac86'), (2.9, 0.26, 5, 'a69672')):
            ring = [(x + math.cos(a) * radius * 1.08, z + math.sin(a) * radius) for a in [k / 40 * 2 * math.pi for k in range(41)]]
            self.pave(self.trail(LineString(ring), wide, seed, 0.35), (EARTH, colour), 0.026, 0.8)
        self.pave(blob(x + 0.4, z + 0.3, 1.7, 1.5, 9), (EARTH, '7f6d50'), 0.024)
        spur = self.curve([(45.2, 45.6), (39.6, 43.0), (33.6, 40.6), (29.4, 36.8), (28.6, 32.4), (31.2, 29.9), (35.6, 31.2), (41.6, 33.0)])
        for off in (-0.75, 0.75):
            self.pave(self.trail(spur.offset_curve(off), 0.24, 20 + off, 0.3), (EARTH, 'bcac86'), 0.03, 0.3)

    # -- fences ------------------------------------------------------------------------------------

    def fences_and_gate(self):
        graphite, m = '43474c', self.m
        self.fence('panel_mesh', graphite, [self.CORNER, self.GATE_NORTH], 1.4)
        self.fence('panel_mesh', graphite, [self.GATE_SOUTH, (143.2, 94.9)], 1.4)
        self.fence('mesh', '6d7470', self.NORTH, 1.35)
        self.fence('mesh', '6d7470', [self.CORNER, (82.3, 36.63)], 1.35)
        self.fence('mesh', '7c8078', self.LAWN[:5], 1.05)
        # Gate of two leaves, both swung inwards: one along the fence, one along the house.
        north, south = self.GATE_NORTH, self.GATE_SOUTH
        for x, z in (north, south):
            self.pen(x, z, 0.3)
            m.paint('Plain', graphite)
            m.box(-0.06, -0.3, -0.06, 0.06, 1.66, 0.06, 'd')
            m.paint('Plain', mix(graphite, 'ffffff', 0.2))
            m.box(-0.07, 1.66, -0.07, 0.07, 1.69, 0.07, 'd')
        for (x, z), (tx, tz) in ((north, (142.6, 88.75)), (south, (141.45, 93.0))):
            reach = math.dist((x, z), (tx, tz))
            wide = self.between((x, z), (tx, tz)) if x < tx else self.between((tx, tz), (x, z))
            w, h = wide / 2 - 0.05, 1.5
            m.paint('Plain', graphite)
            for y in (0.12, h - 0.05):
                m.box(-w, y, -0.02, w, y + 0.05, 0.02, 'lr')
            for u in (-w, w - 0.05):
                m.box(u, 0.12, -0.022, u + 0.05, h, 0.022)
            m.beam((-w, 0.16, 0.0), (w, h - 0.06, 0.0), 0.025, 0.035)
            m.paint('WeldedMesh', graphite)
            m.face([(-w, 0.15, 0.004), (w, 0.15, 0.004), (w, h - 0.03, 0.004), (-w, h - 0.03, 0.004)], [(0, h), (2 * w, h), (2 * w, 0), (0, 0)])
            m.place()
            self.block((x + tx) / 2, (z + tz) / 2, reach, 0.1, 1.4, math.atan2(z - tz, tx - x))
        for x, z in (north, south):
            self.block(x, z, 0.16, 0.16, 1.6)

    # -- the greenhouse ----------------------------------------------------------------------------

    def greenhouse(self):
        m, end, half = self.m, self.LENGTH / 2, self.HALF
        tunnel(m, self.LENGTH, half, self.HEIGHT, self.BAYS)
        # Soil heaped against the foot of the cloth.
        r = random.Random(4)
        for s in (-1, 1):
            n = 22
            ridge = [(-end + self.LENGTH * k / n, r.uniform(0.12, 0.24), r.uniform(0.42, 0.68)) for k in range(n + 1)]
            for (u0, y0, w0), (u1, y1, w1) in zip(ridge, ridge[1:]):
                m.paint(EARTH, '94805e')
                towards(m, [(u0, y0, s * (half - 0.03)), (u1, y1, s * (half - 0.03)), (u1, -0.12, s * (half + w1)), (u0, -0.12, s * (half + w0))], (0, 1, s))
        # Inside: a trodden path down the middle, a bed with a board along it on both sides.
        self.pave(self.patch([(-end + 0.05, -1.7), (end - 0.05, -1.7), (end - 0.05, 1.7), (-end + 0.05, 1.7)]), (EARTH, 'b5a27a'), 0.03, self.angle)
        for s in (-1, 1):
            a, b = 1.72 * s, 3.4 * s
            m.paint('Soil', '6f5639')
            towards(m, [(-end + 0.9, 0.17, a), (end - 0.5, 0.17, a), (end - 0.5, 0.17, b), (-end + 0.9, 0.17, b)], (0, 1, 0))
            m.paint('Boards', 'a78b64', turn=True)
            m.box(-end + 0.9, -0.2, min(a, a - 0.04 * s), end - 0.5, 0.21, max(a, a - 0.04 * s), 'd')
            towards(m, [(-end + 0.9, -0.2, a), (-end + 0.9, -0.2, b), (-end + 0.9, 0.17, b), (-end + 0.9, 0.17, a)], (-1, 0, 0))
            for k in range(14):
                for v in (2.05, 2.85):
                    self.put('crop_row', -end + 2.1 + k * 2.02, 0.16, v * s, 0.0 if (k + s) % 2 else math.pi, (1, r.uniform(0.86, 1.06), 1))
            self.solid(-end, s * half - 0.08, end, s * half + 0.08, 2.0)
            self.solid(-end - 0.08, min(1.88 * s, s * half), -end + 0.08, max(1.88 * s, s * half), 2.6)
            # The roof stops nobody, but it keeps the camera inside when a car drives in.
            for v0, v1, low, high in ((1.9, 3.0, 2.75, 3.4), (3.0, 3.7, 2.1, 2.9)):
                self.solid(-end, v0 * s, end, v1 * s, high, low)
        self.solid(-end, -1.9, end, 1.9, self.HEIGHT + 0.1, self.HEIGHT - 0.22)
        self.solid(-end - 0.08, -1.88, -end + 0.08, 1.88, self.HEIGHT, 2.55)
        self.solid(end - 0.08, -half, end + 0.08, half, 3.3)
        self.put('wheelbarrow', -end + 2.6, 0.02, 1.42, 1.45)

    def low_tunnel(self):
        """A bed under white fleece on wire hoops, between the greenhouse and the fence."""
        m, r = self.m, random.Random(8)
        u0, u1, v0, n = -5.8, 14.4, -5.75, 26
        rows = []
        for k in range(n + 1):
            u = u0 + (u1 - u0) * k / n
            sag = 0.86 if k % 2 else 1.0
            closed = 0.25 if k in (0, n) else 1.0
            half, tall = 0.46 * (1 + r.uniform(-0.08, 0.08)), 0.56 * sag * closed * (1 + r.uniform(-0.05, 0.05))
            shift = 0.05 * math.sin(k * 0.7)
            rows.append([(u, max(0.0, math.sin(a)) ** 0.8 * tall - 0.03, v0 + shift - math.cos(a) * half) for a in [math.pi * i / 7 for i in range(8)]])
        y = self.level(*self.world(4, v0)) - self.floor
        m.place(0, y, 0)
        for k, (a, b) in enumerate(zip(rows, rows[1:])):
            for i in range(7):
                m.paint('Cloth', 'f3f4ef' if k % 2 else 'e6e8e2')
                towards(m, [a[i], b[i], b[i + 1], a[i + 1]], (0, 0.4, (i - 3) * 0.3))
        m.place()
        self.pave(self.patch([(u0 - 0.4, v0 - 0.8), (u1 + 0.5, v0 - 0.8), (u1 + 0.5, v0 + 0.8), (u0 - 0.4, v0 + 0.8)]).buffer(0.2), (EARTH, '8a7656'), 0.02, self.angle)

    # -- what stands around ------------------------------------------------------------------------

    def set_down(self, asset, u, v, turn=0.0, scale=1.0, tint='ffffff', solid=None, lift=0.0):
        """A kit asset on the plot, in the tunnel's axes; `solid` gives its half width, half depth and height."""
        x, z = self.world(u, v)
        self.stand(asset, x, z, turn - self.angle, scale, tint, lift)
        if solid:
            self.block(x, z, solid[0] * 2, solid[1] * 2, solid[2], turn - self.angle)

    def stacks(self):
        m, r = self.m, random.Random(12)
        for u, v, turn in ((18.1, 0.5, 0.2), (21.9, 2.0, 0.12)):
            self.set_down('trailer_box', u, v, turn, 1.0, solid=(0.95, 1.4, 1.4))
        self.set_down('ibc_tank', -13.6, -4.7, 0.1, solid=(0.6, 0.5, 1.1))
        self.set_down('ibc_tank', 18.6, -3.4, 1.5, solid=(0.6, 0.5, 1.1))
        # Rusty trailer, loaded with the white tubes that were left over from the tunnel.
        self.set_down('trailer_farm', 17.0, 10.9, math.pi, solid=(1.15, 3.0, 1.0))
        x, z = self.world(17.3, 8.7)
        self.pen(x, z, -self.angle, 0.94)
        for layer, count in ((0, 9), (1, 8), (2, 6)):
            for k in range(count):
                off = (k - (count - 1) / 2) * 0.1 + r.uniform(-0.01, 0.01)
                slide = r.uniform(-0.18, 0.18)
                m.paint('Plain', r.choice(['f0f1ed', 'e4e6e2', 'f7f7f4', 'd7dad6']))
                m.tube((off, 0.05 + layer * 0.088, -5.3 + slide), (off * 0.9, 0.05 + layer * 0.088, 5.0 + slide), 0.046, 5, cap=True)
        m.paint('Boards', '7d6a50')
        m.box(-0.6, -1.1, -4.85, 0.6, 0.0, -4.7, 'd')
        m.place()
        self.block(*self.world(17.5, 4.6), 0.9, 2.4, 1.1, -self.angle)
        # Pallets with bricks and blocks near the way in, a stack of pale boards, a barrel.
        for asset, u, v, turn in (('pallet_blocks', 12.2, 20.6, 0.2), ('pallet_blocks', 13.6, 20.9, 0.15), ('pallet_bricks', 12.5, 22.0, 0.3), ('pallet_bricks', 15.0, 20.4, -0.2), ('pallet_bricks', 13.0, 24.7, 0.7)):
            self.set_down(asset, u, v, turn, 1.0, solid=(0.6, 0.42, 0.85))
        self.set_down('woodpile', 20.9, 12.2, math.pi / 2, solid=(1.2, 0.4, 1.1))
        x, z = self.world(-5.9, 15.4)
        self.pen(x, z, -self.angle - 0.32)
        for k in range(5):
            m.paint('Boards', r.choice(['d8c9a6', 'cdbc97', 'e0d3b3']), turn=True)
            w = 0.62 + r.uniform(-0.04, 0.04)
            m.box(-1.75 + r.uniform(-0.12, 0.12), 0.1 + k * 0.075, -w, 1.75 + r.uniform(-0.12, 0.12), 0.165 + k * 0.075, w, 'd')
        m.paint('Boards', '7d6a50')
        for u in (-1.2, 0.0, 1.2):
            m.box(u - 0.05, 0.0, -0.6, u + 0.05, 0.1, 0.6, 'd')
        m.place()
        self.block(x, z, 3.4, 1.2, 0.5, -self.angle - 0.32)
        x, z = self.world(-6.1, 9.7)
        self.pen(x, z)
        for radius, y0, y1, colour in ((0.3, 0.0, 0.9, '2f5f9a'), (0.31, 0.28, 0.32, '27507f'), (0.31, 0.58, 0.62, '27507f')):
            m.paint('Plain', colour)
            m.tube((0, y0, 0), (0, y1, 0), radius, 12, cap=True)
        m.place()
        self.block(x, z, 0.55, 0.55, 1.0)
        for k, (u, v) in enumerate(((19.0, 16.9), (19.7, 16.5), (20.4, 14.6), (21.1, 15.0), (22.9, 14.3), (23.2, 15.1), (22.3, 16.0))):
            self.set_down('tyre', u, v, k * 1.3, r.uniform(0.92, 1.1), lift=0.19 if k == 6 else 0.0)
        self.set_down('tyre', 19.35, 16.7, 0.4, 1.0, lift=0.2)
        for u, v, turn, tint in ((4.6, 7.4, 0.3, 'f1f1ec'), (5.6, 7.7, 1.0, 'e6e8e4')):
            self.set_down('big_bag', u, v, turn, 0.95, tint, solid=(0.5, 0.5, 0.9))

    # -- the lawn between the track and the lane -----------------------------------------------------

    def lawn(self):
        m = self.m
        # A shed of sheet metal on bare soil.
        self.pave(blob(58.2, 86.6, 6.4, 6.6, 3, 0.3, 0.3), (EARTH, '8f7654'), 0.018)
        x, z = 60.4, 83.6
        self.pen(x, z, -0.24)
        w, d, front, back = 2.35, 2.75, 2.5, 2.15
        for a, b, y0, y1 in (((-w, d), (w, d), front, front), ((w, d), (w, -d), front, back), ((w, -d), (-w, -d), back, back), ((-w, -d), (-w, d), back, front)):
            m.paint('Corrugated', 'c9ccc6')
            m.quad((a[0], -0.3, a[1]), (b[0], -0.3, b[1]), (b[0], y1, b[1]), (a[0], y0, a[1]))
        m.paint('Corrugated', 'dfe1dc', turn=False)
        top = [(-w - 0.2, front + 0.06, d + 0.25), (w + 0.2, front + 0.06, d + 0.25), (w + 0.2, back + 0.03, -d - 0.2), (-w - 0.2, back + 0.03, -d - 0.2)]
        m.face(top)
        m.face([(a, b - 0.04, c) for a, b, c in top[::-1]])
        m.paint('Plain', '8f9592')
        m.quad((-1.0, 0.0, d + 0.012), (1.0, 0.0, d + 0.012), (1.0, 2.05, d + 0.012), (-1.0, 2.05, d + 0.012))
        m.paint('Plain', '5f6562')
        m.quad((-0.012, 0.0, d + 0.018), (0.012, 0.0, d + 0.018), (0.012, 2.05, d + 0.018), (-0.012, 2.05, d + 0.018))
        m.place()
        self.block(x, z, 2 * w, 2 * d, 2.4, -0.24)
        # White site cabin.
        x, z = 75.2, 91.4
        self.pen(x, z, -0.28)
        m.paint('Corrugated', 'eef0ec')
        m.box(-2.1, 0.12, -1.25, 2.1, 2.55, 1.25, 'd')
        m.paint('Plain', 'c5c9c6')
        for y in (0.06, 2.55):
            m.box(-2.14, y, -1.29, 2.14, y + 0.09, 1.29)
        m.paint('Plain', '8c9396')
        m.quad((-1.55, 0.16, 1.262), (-0.7, 0.16, 1.262), (-0.7, 2.15, 1.262), (-1.55, 2.15, 1.262))
        m.paint('Glass', '3a464d')
        m.pane((0.1, 1.0, 1.262), (1.3, 1.0, 1.262), (1.3, 1.95, 1.262), (0.1, 1.95, 1.262))
        m.place()
        self.block(x, z, 4.2, 2.5, 2.6, -0.28)
        across = math.atan2(0.302, -0.953)            # nose towards the track
        for x, z, yaw, body, colour in ((80.9, 79.6, across, 'van', 'f1f2f0'), (83.8, 80.4, across, 'van', 'e9ebea'), (78.2, 98.2, 1.27, 'hatchback', 'f4f4f2'),
                                        (87.6, 88.2, across + 0.2, 'sedan', '33363b'), (90.2, 89.9, across + 3.3, 'hatchback', 'eceeed')):
            self.cars.append((x, z, yaw, body, colour))
        self.stand('trailer_box', 86.6, 82.6, 0.5)
        self.block(86.6, 82.6, 1.9, 2.8, 1.4, 0.5)
        self.stand('woodpile', 66.0, 87.6, 0.5)
        self.block(66.0, 87.6, 2.4, 0.8, 1.0, 0.5)

    # -- plants ------------------------------------------------------------------------------------

    def plants(self):
        r = random.Random(77)

        def weeds(points, step, spread, size, colours=DRY):
            line = LineString(points)
            for k in range(int(line.length / step)):
                p = line.interpolate((k + r.random()) * step)
                s = r.uniform(*size)
                self.stand('tuft', p.x + r.uniform(-spread, spread), p.y + r.uniform(-spread, spread), r.uniform(0, 3), (s * 1.1, s * r.uniform(0.9, 1.5), s * 1.1), r.choice(colours))
        weeds([(42.6, 21.6), (40.4, 25.4), (36.0, 27.2)], 0.45, 0.5, (0.9, 1.5))          # the ditch towards the field
        weeds([(30.6, 45.4), (26.0, 54.4), (24.6, 57.4)], 0.42, 0.6, (0.9, 1.6))
        weeds(self.NORTH[:2], 0.9, 0.35, (0.7, 1.25))
        weeds([self.CORNER, (82.3, 36.63)], 0.8, 0.35, (0.7, 1.2))
        weeds([(self.CORNER[0] + 1.5, self.CORNER[1] + 0.2), (143.6, 89.2)], 1.25, 0.18, (0.45, 0.8), ['ffffff', 'e6efc8', 'f0e8bc'])
        weeds(self.LAWN[:5], 1.0, 0.3, (0.6, 1.05), ['e6efc8', 'd9d29c', 'c9cf90'])
        end, half = self.LENGTH / 2, self.HALF
        for s in (-1, 1):
            weeds([self.world(-end + 1, s * (half + 0.85)), self.world(end, s * (half + 0.85))], 1.3, 0.22, (0.5, 0.95), ['e6efc8', 'cfd69a', 'd9cc98'])
        for u, v, across, along, count in ((20.4, 13.0, 4.0, 6.0, 26), (13.4, 22.6, 2.6, 3.0, 12), (-6.0, 14.6, 2.8, 2.4, 9), (19.6, 1.0, 3.6, 3.4, 12), (3.0, 12.0, 6.0, 2.5, 12), (-1.0, 27.0, 9.0, 2.6, 14)):
            for _ in range(count):
                x, z = self.world(u + r.uniform(-across, across), v + r.uniform(-along, along))
                self.stand('tuft', x, z, r.uniform(0, 3), r.uniform(0.6, 1.25), r.choice(DRY))
        # Bushes on the ditch and along the lawn, trees on the lawn side of the track.
        for x, z, wide, tall, tint in ((41.6, 21.0, 1.1, 1.0, 'dfe6b8'), (28.2, 49.8, 0.8, 0.7, 'e6e2b0'), (24.8, 55.4, 1.0, 0.9, 'd8e0b0'), (76.6, 74.2, 0.75, 0.7, 'c9d69a'), (79.4, 75.4, 0.9, 0.8, 'b9cc90'),
                                       (82.6, 76.2, 0.7, 0.65, 'cfd8a0'), (96.4, 80.2, 0.9, 0.85, 'dfe8c0'), (111.2, 85.2, 0.95, 1.05, 'e6efc8'), (109.6, 82.9, 0.7, 0.7, 'dfe8b8')):
            self.stand('shrub', x, z, x * 3, (wide, tall, wide), tint)
        for kind, x, z, s, tint in (('maple', 89.6, 80.0, 0.86, 'e4ecc4'), ('birch', 93.6, 81.9, 0.9, 'f0f2dc'), ('maple', 104.6, 84.0, 0.74, 'dbe6bc'), ('fruit', 73.2, 82.2, 1.05, 'f6d9dd'),
                                    ('fruit', 93.4, 62.6, 0.85, 'f2edcf'), ('fruit', 96.0, 63.6, 0.75, 'e9ecc6'), ('spruce', 119.4, 71.6, 0.72, 'f2f0dc'), ('shrub', 145.2, 85.2, 0.95, 'fff1a0')):
            self.stand(kind, x, z, x + z, s, tint)
            if kind != 'shrub':
                self.block(x, z, 0.4, 0.4, 3)
