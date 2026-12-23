"""The buildings everybody in Czernica knows, modelled one by one after Street View.

Each is drawn in its footprint's own axes (x along the long side, y = 0 at its floor). Windows and
doors are kit assets, returned as parts in the same axes.
"""
import math

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from houses import Building, Frame, rectangles, walls_of
from kit import OPENINGS, stone_shelter
from meshkit import Model
from shells import GLASS, Wall, flat_roof, pitched_roof, towards

DOWN = 1.6            # walls reach this far below the floor


class Landmark:
    def __init__(self, name, polygon, floor):
        self.name, self.floor = name, floor
        self.frame = Frame(polygon)
        self.shape = self.frame.local(polygon).buffer(0)
        self.polygon = polygon
        self.m = Model('lm_' + name)
        self.parts = []
        self.solids = []          # collision boxes (x0, z0, x1, z1, height)
        MODELS[name](self)
        if not self.solids:
            self.solids = [(*r, 6.0) for r in rectangles(self.shape)]

    def put(self, asset, x, y, z, yaw, scale=(1, 1, 1), tint='ffffff', pitch=0.0):
        self.parts.append((asset, x, y, z, yaw, pitch, *scale, tint))

    def world_parts(self):
        out = []
        for asset, x, y, z, yaw, pitch, sx, sy, sz, tint in self.parts:
            wx, wz = self.frame.world(x, z)
            out.append((asset, wx, y + self.floor, wz, yaw - self.frame.angle, pitch, sx, sy, sz, tint))
        return out

    # -- building blocks -----------------------------------------------------------------------------

    def walls(self, shape, top, bands, openings=(), base=-DOWN):
        """Raises a footprint; `openings` is a function that may cut holes into each wall."""
        for w in walls_of(shape):
            wall = Wall(*w[:4])
            if openings:
                openings(wall)
            wall.draw(self.m, [(0, base), (wall.length, base), (wall.length, top), (0, top)], bands)

    def window(self, wall, s, y, asset='win_double', tint='ffffff', sx=1.0, glass=0):
        w, h, foot, back = OPENINGS[asset]
        if s - w * sx / 2 < 0.08 or s + w * sx / 2 > wall.length - 0.08:
            return
        wall.open(s, y + foot, w * sx, h, tint if back else GLASS[glass % len(GLASS)])
        x, _, z = wall.at(s, y)
        self.put(asset, x, y, z, wall.yaw, (sx, 1, 1), tint)

    def row(self, wall, y, pitch=3.0, asset='win_double', tint='ffffff', skip=(), sx=1.0, surround=None):
        count = int((wall.length - 0.8) // pitch)
        for k in range(count):
            if k in skip:
                continue
            s = wall.length / 2 + (k - (count - 1) / 2) * pitch
            self.window(wall, s, y, asset, tint, sx, k)
            if surround:
                w, h, *_ = OPENINGS[asset]
                edge(self.m, wall, s, y, w * sx, h, surround)

    def gable(self, rect, along, eaves, slope, look, boards='6b4a33', gutter='7a5138', walls=('Plaster', 'efe9dc'), hip=False, overhang=0.5):
        """A pitched roof with its gable triangles over an upright rectangle."""
        b = Building(box(*rect), {'id': self.name + '-----'})
        b.frame = Straight()
        b.floor, b.slope, b.kind = 0.0, math.radians(slope), 'landmark'
        b.roofs = [dict(rect=rect, along=along, hip=hip, overhang=overhang, eaves=eaves)]
        import random
        pitched_roof(self.m, b, b.roofs[0], look, boards, gutter, *walls, random.Random(1))


class Straight:
    @staticmethod
    def world(u, v):
        return u, v


def edge(m, wall, s, y, w, h, colour, thick=0.16):
    """Flat painted band around an opening."""
    x0, x1 = s - w / 2, s + w / 2
    ring = box(x0 - thick, y - thick, x1 + thick, y + h + thick).difference(box(x0, y, x1, y + h))
    m.paint('Plaster', colour)
    m.flat(ring, lambda a, b: wall.at(a, b, 0.025), 1)


def upright(m, x0, z0, x1, z1, y0, y1, skip=''):
    m.box(x0, y0, z0, x1, y1, z1, skip)


MODELS = {}


def model(build):
    MODELS[build.__name__] = build
    return build


@model
def church(k):
    """Podwyższenia Krzyża Świętego: a steep dark-green metal tent roof on red brick, white porch."""
    m = k.m
    brick = [(0.5, 'SplitStone', '8f8b84'), (99, 'Brick', 'a5523c')]

    def small(wall):
        if wall.length > 4:
            k.row(wall, 0.9, 2.6, 'win_tall', '3d4246')
    k.walls(k.shape, 3.1, brick, small)
    m.paint('Felt', '55595a')
    m.flat(k.shape, lambda x, z: (x, 3.1, z), -1)
    green, white = ('Seam', '2f5a52'), 'f1f0ec'
    # Main tent along x, its front gable towards the street (+x).
    x0, x1, half, top = -12.6, 9.6, 10.6, 15.2
    for s in (-1, 1):
        m.paint(*green)
        towards(m, [(x0 - 0.5, 2.7, s * (half + 0.5)), (x1 + 1.6, 2.7, s * (half + 0.5)), (x1 + 2.6, top, 0), (x0 + 1.5, top, 0)], (0, 0.5, s))
        m.paint('Boards', 'cdbb9d')
        towards(m, [(x1 - 0.2, 2.45, s * (half + 0.4)), (x1 + 1.6, 2.45, s * (half + 0.4)), (x1 + 2.6, top - 0.3, 0), (x1 - 0.2, top - 0.3, 0)], (0, -0.5, -s))
        m.paint('Plain', white)
        towards(m, [(x1 + 1.62, 2.35, s * (half + 0.5)), (x1 + 2.62, top - 0.45, 0), (x1 + 2.62, top + 0.12, 0), (x1 + 1.62, 2.95, s * (half + 0.5))], (1, 0, 0))
    m.paint(*green)
    towards(m, [(x0 - 0.5, 2.7, -half - 0.5), (x0 - 0.5, 2.7, half + 0.5), (x0 + 1.5, top, 0)], (-1, 0.3, 0))
    # Front wall: brick, with a tall stained-glass slot split by a white cross.
    front = Wall(x1 + 0.3, half - 0.4, x1 + 0.3, -half + 0.4)
    if front.nx < 0:
        front = Wall(x1 + 0.3, -half + 0.4, x1 + 0.3, half - 0.4)
    c = front.length / 2
    front.draw(m, Polygon([(-0.7, 2.6), (2 * c + 0.7, 2.6), (c, top - 0.15)]).difference(box(c - 1.5, 3.4, c + 1.5, 11.2)), [(99, 'Brick', 'a5523c')])
    for j in range(4):
        for i in range(3):
            m.paint('Glass', ['3f6f96', '9c4a3a', 'c9a24a', '4d7a58', '5a5f92'][(i * 2 + j) % 5])
            m.pane(front.at(c - 1.5 + i, 3.4 + j * 1.95, -0.2), front.at(c - 0.5 + i, 3.4 + j * 1.95, -0.2), front.at(c - 0.5 + i, 5.35 + j * 1.95, -0.2), front.at(c - 1.5 + i, 5.35 + j * 1.95, -0.2))
    m.paint('Plaster', white)
    for a in ((-0.18, 3.0, 0.18, 12.6), (-1.6, 8.5, 1.6, 8.9)):
        m.box(x1 + 0.25, a[1], a[0], x1 + 0.6, a[3], a[2], 'l')
    # Angular white porch over the entrance.
    for s in (-1, 1):
        towards(m, [(x1 + 0.3, 3.6, s * 3.6), (x1 + 4.6, 3.1, s * 2.7), (x1 + 4.6, 4.5, 0), (x1 + 0.3, 5.0, 0)], (0.1, 1, s * 0.3))
        towards(m, [(x1 + 0.3, 3.35, s * 3.6), (x1 + 4.6, 2.85, s * 2.7), (x1 + 4.6, 4.2, 0), (x1 + 0.3, 4.7, 0)], (0, -1, 0))
        towards(m, [(x1 + 4.6, 2.85, s * 2.7), (x1 + 4.6, 3.1, s * 2.7), (x1 + 4.6, 4.5, 0), (x1 + 4.6, 4.2, 0)], (1, 0, 0))
        towards(m, [(x1 + 0.3, 3.35, s * 3.6), (x1 + 4.6, 2.85, s * 2.7), (x1 + 4.6, 3.1, s * 2.7), (x1 + 0.3, 3.6, s * 3.6)], (0, 0, s))
        m.box(x1 + 4.0, -DOWN, s * 2.45 - 0.2, x1 + 4.4, 3.0, s * 2.45 + 0.2, 'd')
    m.paint('Boards', '6b4226')
    m.box(x1 + 1.6, -0.2, -1.3, x1 + 2.9, 2.6, 1.3, 'd')
    m.paint('Slabs', 'b9b5ac')
    for j in range(4):
        m.box(x1 + 1.2, -0.25 - j * 0.17, -4.2, x1 + 5.2 + j * 0.4, -0.08 - j * 0.17, 4.2, 'd')
    m.paint('Plain', '2b2e30')
    m.box(x1 + 1.9, top - 0.3, -0.05, x1 + 2.02, top + 2.4, 0.05)
    m.box(x1 + 1.9, top + 1.35, -0.6, x1 + 2.02, top + 1.47, 0.6)
    k.solids = [(-12, -10.6, 10.5, 10.6, 8.0)]


@model
def town_hall(k):
    """Urząd Gminy: long two-storey blocks, cream with ochre plinth and window bands, graphite portal."""
    ochre, top = 'd2a552', 7.3
    bands = [(0.75, 'Plaster', ochre), (99, 'Plaster', 'ece5d2')]

    def windows(wall):
        if wall.length < 3:
            return
        for y in (1.25, 4.45):
            k.row(wall, y, 3.05, 'win_double', '4a3a2e', surround=ochre)
    k.walls(k.shape, top, bands, windows)
    flat_roof(k.m, k.shape, top, '6a5a48', '8b8d8e')
    m = k.m
    x, z = -25.8, -0.4
    # Graphite entrance tower between the two street wings.
    m.paint('Slabs', '3c3f43')
    m.box(x - 2.2, -DOWN, z - 3.1, x + 1.2, 9.4, z - 1.8, 'd')
    m.box(x - 2.2, -DOWN, z + 1.8, x + 1.2, 9.4, z + 3.1, 'd')
    m.box(x - 2.2, 3.1, z - 1.8, x + 1.2, 9.4, z + 1.8)
    m.paint('Glass', '53626c')
    m.quad((x - 1.2, -0.2, z - 1.8), (x - 1.2, -0.2, z + 1.8), (x - 1.2, 3.1, z + 1.8), (x - 1.2, 3.1, z - 1.8))
    m.paint('Plain', 'c4c9cc')
    for d in (-1.75, -0.03, 1.69):
        m.box(x - 1.27, -0.2, z + d, x - 1.2, 3.1, z + d + 0.06, 'r')
    q = x - 2.23
    m.sign('town_hall', (q, 3.35, z - 2.9), (q, 3.35, z + 2.9), (q, 4.32, z + 2.9), (q, 4.32, z - 2.9))
    m.sign('arms', (q, 5.4, z - 1.05), (q, 5.4, z + 1.05), (q, 7.8, z + 1.05), (q, 7.8, z - 1.05))
    m.paint('Slabs', 'b8b3a9')
    m.box(x - 4.4, -DOWN, z - 3.4, x - 1.1, -0.2, z + 3.4, 'd')
    m.box(x - 4.9, -DOWN, z - 3.7, x - 4.4, -0.38, z + 3.7, 'd')
    k.solids = [(-25.7, -18, 25.7, -1.0, 7.5), (-25.7, 0.6, -12.6, 18.2, 7.5), (x - 2.2, z - 3.1, x + 1.2, z + 3.1, 9)]


@model
def station(k):
    """Czernica Wrocławska: cream old station with a steep cross gable, tall windows, dark tiles."""
    m = k.m
    cream, tiles = 'ddd3bd', ('RoofTile', '6f4436')
    bands = [(0.45, 'Plaster', '9d9484'), (99, 'Plaster', cream)]
    low = box(-10.3, -0.8, 10.3, 5.0)
    tower = box(-7.4, -5.0, 1.0, 5.0)
    wing = box(-10.3, -5.0, 4.1, -0.8)

    def tall(wall):
        k.row(wall, 0.75, 2.5, 'win_tall', '5b4433', sx=1.05)
    k.walls(low, 4.3, bands, tall)
    k.walls(wing, 3.7, bands, tall)

    def two(wall):
        for y in (0.75, 4.2):
            k.row(wall, y, 2.4, 'win_tall' if y < 1 else 'win_double', '5b4433')
    k.walls(tower.buffer(0.03, join_style='mitre'), 6.4, bands, two)
    k.gable((-10.3, -0.8, 10.3, 5.0), True, 4.3, 36, tiles, walls=('Plaster', cream), overhang=0.55)
    k.gable((-7.4, -5.0, 1.0, 5.0), False, 6.4, 47, tiles, walls=('Boards', '7b5a42'), overhang=0.7)
    m.paint('RoofSheet', '6f4436')
    towards(m, [(-10.7, 3.4, -5.6), (4.5, 3.4, -5.6), (4.5, 4.7, -0.8), (-10.7, 4.7, -0.8)], (0, 1, -0.3))
    m.sign('station', (-0.6, 5.35, -5.06), (-5.8, 5.35, -5.06), (-5.8, 6.15, -5.06), (-0.6, 6.15, -5.06))
    m.sign('station', (-5.8, 3.35, 5.09), (-0.6, 3.35, 5.09), (-0.6, 4.05, 5.09), (-5.8, 4.05, 5.09))
    for x in (-8.6, 6.4):
        k.put('chimney_brick', x, 5.6, 2.1, 0, (1.1, 1.4, 1.1))
    k.put('door_old', -3.2, 0, -5.03, math.pi, tint='6b4630')
    k.put('steps', -3.2, 0, -5.03, math.pi)
    k.solids = [(-10.3, -5.0, 4.1, 5.0, 6), (4.1, -0.8, 10.3, 5.0, 5)]


@model
def signal_box(k):
    """Brick base, white glazed upper floor, dark hipped roof with deep eaves."""
    m = k.m
    k.walls(k.shape, 3.0, [(99, 'Brick', '9a553f')], lambda w: k.row(w, 1.0, 3.0, 'win_small', '4b4f52'))
    upper = k.shape.buffer(0.25, join_style='mitre')
    k.walls(upper, 6.1, [(3.5, 'Plaster', 'efede6'), (99, 'Plaster', 'e6e3da')], lambda w: k.row(w, 4.0, 2.15, 'win_wide', 'f3f3ef', sx=0.95), base=3.0)
    m.paint('Boards', 'd8d2c4')
    m.flat(upper, lambda x, z: (x, 3.0, z), 1)
    x0, z0, x1, z1 = upper.bounds
    k.gable((x0, z0, x1, z1), True, 6.1, 27, ('RoofSheet', '3b3634'), '4b4038', '3a3d40', hip=True, overhang=0.9)
    m.sign('station', (-1.5, 3.12, z1 + 0.03), (1.5, 3.12, z1 + 0.03), (1.5, 3.62, z1 + 0.03), (-1.5, 3.62, z1 + 0.03))
    m.paint('Plain', '5a5f63')
    m.beam((-4.4, 0, -3.4), (-0.6, 3.0, -3.4), 0.9, 0.14)
    m.beam((-4.4, 1.0, -3.8), (-0.6, 4.0, -3.8), 0.05, 0.05)
    k.solids = [(-4.7, -2.4, 4.7, 2.4, 6)]


@model
def dino(k):
    """Supermarket: low white hall with a brown-red edge, glass entrance and a red sign."""
    m = k.m
    bands = [(0.3, 'Concrete', '7d7b77'), (99, 'Seam', 'eceeed')]

    def openings(wall):
        if wall.nz > 0.9:           # towards the car park
            for j in range(4):
                k.window(wall, wall.length - 6.5 - j * 3.0, 0.0, 'win_shop', '7a2a26')
            k.window(wall, 6.0, 0, 'door_modern', '55585b')
        elif abs(wall.nx) > 0.9:
            k.row(wall, 2.6, 4.2, 'win_strip', 'ffffff')
    k.walls(k.shape, 5.1, bands, openings)
    flat_roof(m, k.shape, 5.1, '7c2f2a', 'b9bcbc')
    m.paint('Plain', '7c2f2a')
    m.plan(k.shape.buffer(0.09, join_style='mitre'), 4.35, 5.15, top=False)
    z = k.shape.bounds[3]
    m.paint('Plain', 'a3181e')
    m.box(6.0, 3.0, z, 17.0, 6.3, z + 0.7, 'b')
    m.sign('dino', (7.2, 3.6, z + 0.72), (15.8, 3.6, z + 0.72), (15.8, 5.7, z + 0.72), (7.2, 5.7, z + 0.72))
    m.paint('Plain', 'd9dbda')
    m.box(5.0, 2.75, z, 18.2, 2.95, z + 2.6)
    for x in (5.3, 11.6, 17.9):
        m.tube((x, -0.8, z + 2.4), (x, 2.75, z + 2.4), 0.07, 8)
    for i in range(10):
        for j in range(3):
            k.put('solar_row', -16.5 + i * 3.35, 5.0, -5.2 + j * 3.6, 0, pitch=0.2)
    m.paint('Plain', 'c4c8ca')          # trolley bay
    m.box(1.4, -0.9, z + 0.3, 1.5, 1.0, z + 2.4, 'd')
    m.box(4.0, -0.9, z + 0.3, 4.1, 1.0, z + 2.4, 'd')
    k.solids = [(-19.6, -7.8, 19.6, 7.8, 5.2)]


@model
def bus_shelter_centre(k):
    k.m.place(0, -0.62, 0)
    stone_shelter(k.m, 8.9, 2)
    k.m.place()
    k.solids = [(-4.5, -1.7, 4.5, -1.1, 3)]


@model
def brick_barn(k):
    """Old brick barn, gable to the street: patches of plaster, an arched twin window, a brown tile roof."""
    m, top = k.m, 3.3
    x0, z0, x1, z1 = k.shape.bounds
    for w in walls_of(k.shape):
        wall = Wall(*w[:4])
        c = wall.length / 2
        outline = [(0, -DOWN), (wall.length, -DOWN), (wall.length, top), (0, top)]
        if abs(wall.nx) > 0.9:
            k.window(wall, c, top + 0.45, 'win_arch')
            outline.insert(3, (c, top + c))
        else:
            east = k.frame.cos * wall.nx - k.frame.sin * wall.nz > 0
            k.row(wall, 1.5, 3.4, 'win_small', '4c3a2c', skip=(4,) if east else (2,))
            if not east:
                k.window(wall, c, -0.1, 'garage_door', '5b4634')
        holes = unary_union(wall.holes).buffer(0.12)
        wall.draw(m, outline, [(99, 'Brick', '9d5a43')])
        # What is left of the plaster: ragged islands, more of them low on the wall.
        noise = np.random.default_rng(int(wall.length * 10) + int(wall.nx * 3 + wall.nz * 5) + 20)
        cell, cols, rows = 0.2, int(wall.length / 0.2), int((top + 2.4 * (abs(wall.nx) > 0.9)) / 0.2)
        field = gaussian_filter(noise.random((rows, cols)), 3.2) + 0.35 * gaussian_filter(noise.random((rows, cols)), 1.0)
        field = (field - field.mean()) / field.std() - np.linspace(-0.35, 0.75, rows)[:, None]
        left = [box(i * cell, j * cell - 0.3, (i + 1) * cell + 0.01, (j + 1) * cell - 0.29) for j, i in zip(*np.nonzero(field > 0.5))]
        island = unary_union(left).buffer(0.13).buffer(-0.2).buffer(0.07).simplify(0.04).difference(holes)
        inside = shapely.Polygon(outline).buffer(-0.06)
        for inset, colour, out in ((0.0, '9b8872', 0.02), (0.07, 'aa9a85', 0.032)):
            m.paint('Plaster', colour)
            for part in shapely.get_parts(island.buffer(-inset).intersection(inside)):
                if part.geom_type == 'Polygon' and part.area > 0.05:
                    m.flat(part, lambda a, b, wall=wall, out=out: wall.at(a, b, out), 1)
        # A course of bricks stands out at the height of the loft floor.
        m.place(*wall.at(c, 2.5), wall.yaw)
        m.paint('Brick', '7d4635')
        m.box(-c, 0.0, 0.0, c, 0.15, 0.045, 'b')
        if abs(wall.nz) > 0.9 and east:           # the opening next to the street is boarded up
            m.paint('Boards', 'cfd1ce', turn=True)
            m.box(c - 4.6, -1.5, 0.03, c - 1.8, -0.2, 0.07, 'b')
            m.paint('Boards', '7a5648', turn=True)
            m.box(c - 4.6, -2.6, 0.03, c - 1.8, -1.5, 0.06, 'b')
        m.place()
    k.gable((x0, z0, x1, z1), True, top, 45, ('RoofTile', '84594a'), '4c3a30', walls=('Brick', '9d5a43'), overhang=0.25)
    k.solids = [(x0, z0, x1, z1, 5)]


@model
def stihl(k):
    """Graphite sales box with an orange sign band over the shop windows."""
    m = k.m

    def openings(wall):
        if wall.nz < -0.9 or wall.nx < -0.9:
            count = int(wall.length // 3.0)
            for j in range(count):
                k.window(wall, wall.length / 2 + (j - (count - 1) / 2) * 2.95, 0, 'win_shop' if j != count // 2 else 'win_terrace', '2f3234')
    k.walls(k.shape, 6.6, [(99, 'Seam', '4a4d51')], openings)
    flat_roof(m, k.shape, 6.6, '3a3c40', '606366')
    x0, z0, x1, z1 = k.shape.bounds
    m.paint('Plain', 'e0651c')
    m.box(-4.4, 3.5, z0 - 0.15, 4.4, 4.5, z0, 'f')
    m.box(x0 - 0.15, 3.5, -3.4, x0, 4.5, 3.4, 'r')
    m.paint('Plain', 'f5f5f2')
    for a in (-2.6, 1.0):
        m.box(a, 3.8, z0 - 0.17, a + 1.7, 4.2, z0 - 0.15, 'f')
        m.box(x0 - 0.17, 3.8, a * 0.8, x0 - 0.15, 4.2, a * 0.8 + 1.4, 'r')
    k.solids = [(x0, z0, x1, z1, 7)]


@model
def round_hall(k):
    """Works canteen hall: a drum with ribs and a shallow cone of light panels."""
    m = k.m
    cx, cz, r = 9.4, 2.95, 15.2
    drum = shapely.Point(cx, cz).buffer(r, quad_segs=6)
    rest = k.shape.difference(drum)
    k.walls(drum, 5.6, [(1.0, 'Concrete', '8d8c88'), (99, 'Plaster', 'dcdad2')], lambda w: k.window(w, w.length / 2, 1.6, 'win_strip', sx=1.1))
    n = 24
    for i in range(n):
        a, b = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
        for r0, r1, y0, y1, look in ((r + 0.5, 5.0, 5.6, 8.0, ('Felt', '8d9090') if i % 3 else ('Glass', '9fb3bd')), (5.0, 0.0, 8.0, 9.0, ('Seam', '7f8587'))):
            m.paint(*look)
            p = [(cx + math.cos(t) * q, y, cz + math.sin(t) * q) for t, q, y in ((a, r0, y0), (b, r0, y0), (b, r1, y1), (a, r1, y1))]
            towards(m, p if r1 else p[:3], (0, 1, 0))
        m.paint('Plain', '6d7174')
        towards(m, [(cx + math.cos(a) * (r + 0.5), 5.2, cz + math.sin(a) * (r + 0.5)), (cx + math.cos(b) * (r + 0.5), 5.2, cz + math.sin(b) * (r + 0.5)),
                    (cx + math.cos(b) * (r + 0.5), 5.65, cz + math.sin(b) * (r + 0.5)), (cx + math.cos(a) * (r + 0.5), 5.65, cz + math.sin(a) * (r + 0.5))], (math.cos(a), 0, math.sin(a)))
    for part in shapely.get_parts(rest):
        if part.geom_type == 'Polygon' and part.area > 12:
            k.walls(part, 4.4, [(99, 'Plaster', 'd9d6cd')], lambda w: k.row(w, 1.2, 3.2, 'win_double'))
            flat_roof(m, part, 4.4, '7b7f81', '8d8f90')
    k.solids = [(cx - r * 0.72, cz - r * 0.72, cx + r * 0.72, cz + r * 0.72, 6), (cx - r, cz - r * 0.4, cx + r, cz + r * 0.4, 6),
                (cx - r * 0.4, cz - r, cx + r * 0.4, cz + r, 6), (-25, 5, -6, 18, 5)]


@model
def boiler_house(k):
    """White works building with two tall brick chimneys, seen from all over the village."""
    m = k.m
    bands = [(0.5, 'Concrete', '8b8983'), (99, 'Plaster', 'e3e1da')]
    tall = k.shape.intersection(box(-19, -16, -7.7, 16))
    low = k.shape.difference(box(-19, -16, -7.7, 16))

    def three(wall):
        for y in (1.1, 4.6, 8.0):
            k.row(wall, y, 3.3, 'win_wide', 'c9ccca')
    k.walls(tall, 11.6, bands, three)
    flat_roof(m, tall, 11.6, '888d8f', '8f9191')
    for part in shapely.get_parts(low):
        if part.area > 8:
            k.walls(part, 6.4, bands, lambda w: k.row(w, 1.6, 3.6, 'win_strip', sx=0.95))
            flat_roof(m, part, 6.4, '888d8f', '8f9191')
    for x in (9.0, 14.5):
        for j in range(6):
            r0, r1 = 1.25 - j * 0.07, 1.25 - (j + 1) * 0.07
            m.paint('Brick', '9c5640')
            m.tube((x, -1 + j * 4.7, -5.2), (x, 3.7 + j * 4.7, -5.2), r0, 14, r1)
            m.paint('Plain', '5b5f62')
            m.tube((x, 3.5 + j * 4.7, -5.2), (x, 3.65 + j * 4.7, -5.2), r1 + 0.06, 14)
        m.paint('Brick', '7e4433')
        m.tube((x, 27.2, -5.2), (x, 28.0, -5.2), 0.95, 14, 1.05, cap=True)
    k.solids = [(-18.2, -15.9, -7.7, 15.9, 12), (-8, -8.8, 18.2, 1.9, 7)]


@model
def transformer_tower(k):
    """Brick outbuilding with the old transformer tower at its end."""
    m = k.m
    k.walls(k.shape, 2.9, [(99, 'Brick', '9f5b45')], lambda w: k.row(w, 0.9, 3.2, 'win_small', '5b4a3a'))
    k.gable(tuple(k.shape.bounds), True, 2.9, 24, ('RoofTile', '7a4636'), walls=('Brick', '9f5b45'), overhang=0.3)
    tower = box(4.6, -2.3, 9.0, 2.3).buffer(0.05, join_style='mitre')
    k.walls(tower, 9.2, [(7.6, 'Brick', '9c553f'), (8.0, 'Plaster', 'd8d2c4'), (99, 'Brick', '9c553f')], lambda w: k.window(w, w.length / 2, 6.0, 'win_arch'))
    k.gable(tuple(tower.bounds), True, 9.2, 38, ('RoofTile', '7a4636'), hip=True, overhang=0.35)
    m.paint('Plain', '7b6a58')
    for z in (-1.2, 0, 1.2):
        m.tube((9.1, 8.3, z), (9.5, 8.4, z), 0.06, 6, cap=True)
    k.solids = [(-9.1, -2.5, 9.1, 2.5, 5)]


def bell_tower():
    """The little bell tower on the green: stone foot, white walls with brown framing, tiled hat."""
    m = Model('lm_bell_tower')
    m.paint('SplitStone', 'a8a296')
    m.box(-1.6, -0.6, -1.6, 1.6, 2.7, 1.6, 'd')
    m.paint('Boards', '4f3626')
    m.box(-1.45, 0.0, 1.6, -0.65 + 1.3, 0.0, 1.62, 'b')
    m.box(-0.5, 0, 1.55, 0.5, 2.0, 1.64, 'b')
    m.paint('Plaster', 'f0ece1')
    half, y0, y1 = 1.42, 2.7, 6.6
    for yaw in range(4):
        m.place(yaw=yaw * math.pi / 2)
        m.paint('Plaster', 'f0ece1')
        opening = box(-0.42, 4.5, 0.42, 5.5).union(shapely.Point(0, 5.5).buffer(0.42, quad_segs=4))
        m.flat(box(-half, y0, half, y1).difference(opening), lambda x, y: (x, y, half), 1)
        m.paint('Plain', '2a211b')
        m.quad((-0.5, 4.4, half - 0.3), (0.5, 4.4, half - 0.3), (0.5, 6.0, half - 0.3), (-0.5, 6.0, half - 0.3))
        m.paint('Boards', '5b3b29')
        for a, b in (((-half + 0.08, y0), (-half + 0.08, y1)), ((half - 0.08, y0), (half - 0.08, y1)), ((-0.62, y0), (-0.62, y1)), ((0.62, y0), (0.62, y1)),
                     ((-half, y0 + 0.1), (half, y0 + 0.1)), ((-half, 4.3), (half, 4.3)), ((-half, y1 - 0.1), (half, y1 - 0.1)),
                     ((-half + 0.1, 4.3), (-0.65, y0 + 0.15)), ((half - 0.1, 4.3), (0.65, y0 + 0.15)), ((-half + 0.1, 4.35), (-0.65, y1 - 0.2)), ((half - 0.1, 4.35), (0.65, y1 - 0.2))):
            m.beam((*a, half + 0.01), (*b, half + 0.01), 0.06, 0.15) if a[0] != b[0] else m.box(a[0] - 0.08, a[1], half, a[0] + 0.08, b[1], half + 0.045, 'b')
        m.paint('Plain', 'f3efe5')
        m.box(-1.75, y1, half - 0.2, 1.75, y1 + 0.18, 1.75, 'b')
        m.paint('RoofTile', '7d3f31')
        towards(m, [(-1.95, y1 + 0.12, 1.95), (1.95, y1 + 0.12, 1.95), (0.9, y1 + 1.15, 0.9), (-0.9, y1 + 1.15, 0.9)], (0, 0.5, 1))
        towards(m, [(-0.9, y1 + 1.15, 0.9), (0.9, y1 + 1.15, 0.9), (0, y1 + 2.7, 0)], (0, 0.5, 1))
    m.place()
    m.paint('Plain', '8a7a3a')
    m.tube((0, 5.0, 0), (0, 5.6, 0), 0.36, 10, 0.16, cap=True)
    m.paint('Plain', '2b2e30')
    m.box(-0.03, y1 + 2.6, -0.03, 0.03, y1 + 3.6, 0.03)
    m.box(-0.28, y1 + 3.15, -0.03, 0.28, y1 + 3.21, 0.03)
    return m


__all__ = ['Landmark', 'MODELS', 'bell_tower']
