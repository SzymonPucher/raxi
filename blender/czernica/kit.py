"""The repeatable assets of Czernica: windows, doors, fences, lamps, signs, trees.

Each function decorated with @asset models one part, with its front towards +z and its foot (or the
wall it hangs on) at the origin. Parts that take the colour of the individual house are `tinted`.
Measurements and looks follow what stands along the streets on Google Street View.
"""
import itertools
import math
import random

from meshkit import Model, cross, linear, minus, mix, unit
from textures import STREET_NAMES

ASSETS = {}
REVEAL = 0.13             # how deep windows and doors sit in the wall

# Openings cut into the walls: asset -> (width, height, height of its foot, colour behind the frame).
OPENINGS = {
    'win_double': (1.45, 1.35, 0.0, None), 'win_wide': (2.05, 1.35, 0.0, None), 'win_small': (0.75, 0.6, 0.0, None),
    'win_strip': (3.0, 1.1, 0.0, None), 'win_terrace': (2.2, 2.2, 0.0, None), 'win_tall': (0.95, 2.2, 0.0, None),
    'win_shop': (2.6, 2.3, 0.12, None), 'win_arch': (0.8, 1.2, 0.0, None),
    'door_old': (1.05, 2.15, 0.0, 'tint'), 'door_modern': (1.15, 2.25, 0.0, 'tint'), 'door_shed': (1.25, 2.0, 0.0, 'tint'),
    'garage_door': (2.55, 2.15, 0.0, 'tint'), 'gate_hall': (3.6, 3.6, 0.0, 'tint'),
}
# Length and height of one fence panel as modelled; the game stretches it to fit.
PANELS = {
    'picket_metal': (2.5, 1.35), 'picket_wood': (2.4, 1.4), 'mesh': (2.5, 1.5), 'hedge': (2.0, 1.8), 'concrete': (2.1, 1.75),
    'slats': (2.2, 1.45), 'gabion': (2.0, 1.4), 'slab_wall': (2.0, 1.5), 'sheet': (2.2, 1.8), 'security': (2.5, 2.4),
    'bars': (2.4, 1.6), 'stone_wall': (2.0, 0.9), 'rail_white': (2.0, 1.05), 'rail_blue': (2.0, 1.0), 'guardrail': (4.0, 0.75),
    'rail_safety': (2.0, 1.1),
}
STEEL, DARK, CONCRETE, WHITE = 'a7adb1', '3a3d41', 'b7b4ac', 'f2f1ed'


def asset(*names):
    """Registers a builder; with several names it is called once per name."""
    def register(build):
        for name in names or (build.__name__,):
            ASSETS[name] = (build, name)
        return build
    return register


def build(name):
    maker, key = ASSETS[name]
    m = Model(name)
    maker(m, key) if maker.__code__.co_argcount == 2 else maker(m)
    return m


# -- openings --------------------------------------------------------------------------------------


def reveal(m, w, h, y=0.0, foot=True, colour='e6e3dc'):
    """The sides of the hole in the wall."""
    x, d = w / 2, -REVEAL
    m.paint('Plaster', colour)
    m.quad((-x, y, d), (-x, y, 0), (-x, y + h, 0), (-x, y + h, d))
    m.quad((x, y, 0), (x, y, d), (x, y + h, d), (x, y + h, 0))
    m.quad((-x, y + h, 0), (x, y + h, 0), (x, y + h, d), (-x, y + h, d))
    if foot:
        m.quad((-x, y, d), (x, y, d), (x, y, 0), (-x, y, 0))


def frame(m, w, h, y=0.0, bars=(), rungs=(), thick=0.07, tint=True, colour='ffffff'):
    """Window frame with uprights at `bars` and crosspieces at `rungs` (fractions of the opening)."""
    x, back, front = w / 2, -REVEAL + 0.012, -REVEAL + 0.06
    m.paint('Plain', colour, tinted=tint)
    m.box(-x, y, back, x, y + thick, front, 'blrd')
    m.box(-x, y + h - thick, back, x, y + h, front, 'blru')
    m.box(-x, y, back, -x + thick, y + h, front, 'blud')
    m.box(x - thick, y, back, x, y + h, front, 'brud')
    for at in bars:
        c = -x + w * at
        m.box(c - thick * 0.75, y, back, c + thick * 0.75, y + h, front - 0.008, 'bud')
    for at in rungs:
        c = y + h * at
        m.box(-x, c - thick * 0.45, back, x, c + thick * 0.45, front - 0.014, 'blr')


def sill(m, w, y=0.0, colour='c9c8c3'):
    m.paint('Plain', colour)
    m.face([(-w / 2 - 0.05, y - 0.012, 0.06), (w / 2 + 0.05, y - 0.012, 0.06), (w / 2 + 0.05, y + 0.02, -REVEAL + 0.06), (-w / 2 - 0.05, y + 0.02, -REVEAL + 0.06)])
    m.quad((-w / 2 - 0.05, y - 0.045, 0.06), (w / 2 + 0.05, y - 0.045, 0.06), (w / 2 + 0.05, y - 0.012, 0.06), (-w / 2 - 0.05, y - 0.012, 0.06))


@asset('win_double', 'win_wide', 'win_small', 'win_tall', 'win_terrace')
def window(m, name):
    w, h, *_ = OPENINGS[name]
    reveal(m, w, h)
    bars = {'win_double': (0.5,), 'win_wide': (0.34, 0.67), 'win_terrace': (0.5,)}.get(name, ())
    frame(m, w, h, 0, bars, (0.36,) if name == 'win_tall' else ())
    sill(m, w)


FLAT_WINDOWS = {  # name: uprights, colour of the frame (None takes the house's)
    'win_double': ((0.5,), None), 'win_wide': ((0.34, 0.67), None), 'win_terrace': ((0.5,), None), 'win_small': ((), None), 'win_tall': ((), None),
    'win_strip': ((0.25, 0.5, 0.75), '8d9396'),
}


@asset(*[k + '_far' for k in FLAT_WINDOWS])
def flat_window(m, name):
    """A window across the street: one pane level with the wall behind a flat frame."""
    name = name[:-4]
    w, h, *_ = OPENINGS[name]
    bars, colour = FLAT_WINDOWS[name]
    x, t = w / 2, 0.08
    m.paint('Glass', '3a4650')
    m.quad((-x, 0, 0.004), (x, 0, 0.004), (x, h, 0.004), (-x, h, 0.004))
    m.paint('Plain', colour or 'ffffff', tinted=colour is None)
    strips = [(-x, 0, x, t), (-x, h - t, x, h), (-x, t, -x + t, h - t), (x - t, t, x, h - t)]
    for x0, y0, x1, y1 in strips + [(-x + w * at - 0.05, t, -x + w * at + 0.05, h - t) for at in bars]:
        m.quad((x0, y0, 0.012), (x1, y0, 0.012), (x1, y1, 0.012), (x0, y1, 0.012))


@asset()
def win_strip(m):
    reveal(m, 3.0, 1.1)
    frame(m, 3.0, 1.1, 0, (0.25, 0.5, 0.75), (), 0.06, False, '8d9396')
    sill(m, 3.0)


@asset()
def win_shop(m):
    w, h, y, _ = OPENINGS['win_shop']
    reveal(m, w, h, y)
    m.sign('shop_window', (-w / 2, y, -REVEAL + 0.006), (w / 2, y, -REVEAL + 0.006), (w / 2, y + h, -REVEAL + 0.006), (-w / 2, y + h, -REVEAL + 0.006))
    frame(m, w, h, y, (0.36,), (0.8,), 0.08)
    m.paint('Plain', 'ffffff', tinted=True)
    m.box(-w / 2 - 0.15, y + h + 0.12, 0, w / 2 + 0.15, y + h + 0.62, 0.12, 'b')


@asset()
def win_arch(m):
    """Small arched twin windows of the old barns."""
    reveal(m, 0.8, 1.2)
    frame(m, 0.8, 1.2, 0, (0.5,), (0.6,), 0.07, False, '4c3a2c')
    m.paint('Brick', 'a35a44')
    for k in range(6):
        a, b = math.pi * k / 6, math.pi * (k + 1) / 6
        r0, r1 = 0.40, 0.60
        m.face([(math.cos(a) * r1, 1.0 + math.sin(a) * r1 * 0.75, 0.02), (math.cos(b) * r1, 1.0 + math.sin(b) * r1 * 0.75, 0.02),
                (math.cos(b) * r0, 1.0 + math.sin(b) * r0 * 0.6, 0.02), (math.cos(a) * r0, 1.0 + math.sin(a) * r0 * 0.6, 0.02)])


@asset()
def door_old(m):
    w, h, *_ = OPENINGS['door_old']
    reveal(m, w, h)
    x, z = w / 2, -REVEAL + 0.05
    m.paint('Boards', 'ffffff', tinted=True)
    m.quad((-x, 0, z), (x, 0, z), (x, h, z), (-x, h, z))
    frame(m, w, h, 0, (), (0.34,), 0.09, True, 'd8d8d8')
    m.paint('Glass', '4b5964')
    m.pane((-0.27, 1.05, z + 0.012), (0.27, 1.05, z + 0.012), (0.27, 1.9, z + 0.012), (-0.27, 1.9, z + 0.012))
    m.paint('Plain', 'c9b478')
    m.box(0.33, 0.98, z, 0.44, 1.02, z + 0.06, 'b')


@asset()
def door_modern(m):
    w, h, *_ = OPENINGS['door_modern']
    reveal(m, w, h)
    x, z = w / 2, -REVEAL + 0.05
    m.paint('Plain', 'ffffff', tinted=True)
    m.quad((-x, 0, z), (x, 0, z), (x, h, z), (-x, h, z))
    m.paint('Glass', '64727c')
    m.pane((-0.36, 0.25, z + 0.01), (-0.16, 0.25, z + 0.01), (-0.16, 2.0, z + 0.01), (-0.36, 2.0, z + 0.01))
    frame(m, w, h, 0, (), (), 0.08)
    m.paint('Plain', 'c4c9cc')
    m.tube((0.36, 0.55, z + 0.05), (0.36, 1.65, z + 0.05), 0.018, 5)


@asset()
def door_shed(m):
    w, h, *_ = OPENINGS['door_shed']
    reveal(m, w, h, 0, False)
    x, z = w / 2, -REVEAL + 0.04
    m.paint('Boards', 'ffffff', tinted=True)
    m.quad((-x, 0, z), (x, 0, z), (x, h, z), (-x, h, z))
    m.paint('Boards', 'cfcfcf', tinted=True, turn=True)
    for y in (0.3, 1.6):
        m.box(-x + 0.05, y, z, x - 0.05, y + 0.12, z + 0.03, 'b')
    m.beam((-x + 0.12, 0.42, z + 0.015), (x - 0.12, 1.6, z + 0.015), 0.1, 0.03)


@asset()
def garage_door(m):
    """Sectional door: four panels with shadow gaps."""
    w, h, *_ = OPENINGS['garage_door']
    reveal(m, w, h, 0, False)
    x, z = w / 2, -REVEAL + 0.03
    for k in range(4):
        y0, y1 = h * k / 4 + 0.012, h * (k + 1) / 4 - 0.012
        m.paint('Plain', 'ffffff', tinted=True)
        m.quad((-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z))
        m.paint('Plain', '8a8a8a', tinted=True)
        m.quad((-x + 0.05, (y0 + y1) / 2 - 0.012, z + 0.004), (x - 0.05, (y0 + y1) / 2 - 0.012, z + 0.004), (x - 0.05, (y0 + y1) / 2 + 0.012, z + 0.004), (-x + 0.05, (y0 + y1) / 2 + 0.012, z + 0.004))
    m.paint('Plain', '3b3e41')
    m.box(-0.09, 0.62, z, 0.09, 0.67, z + 0.03, 'b')


@asset()
def gate_hall(m):
    w, h, *_ = OPENINGS['gate_hall']
    reveal(m, w, h, 0, False)
    x, z = w / 2, -REVEAL + 0.03
    m.paint('Corrugated', 'ffffff', tinted=True, turn=True)
    m.quad((-x, 0, z), (x, 0, z), (x, h, z), (-x, h, z))
    m.paint('Plain', '6d7276')
    for s in (-1, 1):
        m.box(s * x - 0.06, 0, -0.02, s * x + 0.06, h + 0.08, 0.05, 'bd')
    m.box(-x, h, -0.02, x, h + 0.1, 0.05, 'b')


# -- parts of houses -------------------------------------------------------------------------------


@asset()
def steps(m):
    m.paint('Slabs', 'b3aea6')
    m.box(-0.8, -0.8, 0.0, 0.8, -0.03, 0.85, 'bd')
    m.box(-0.8, -0.8, 0.85, 0.8, -0.2, 1.18, 'bd')


@asset()
def porch(m):
    """Open porch: two posts and a little pitched roof in the colour of the house roof."""
    m.paint('Boards', '7a5538')
    for x in (-0.95, 0.95):
        m.box(x - 0.06, -0.5, 1.15, x + 0.06, 2.35, 1.27, 'd')
    m.beam((-1.1, 2.4, 1.21), (1.1, 2.4, 1.21), 0.12, 0.12)
    m.paint('Plaster', 'e9e4d8')
    m.face([(-1.1, 2.45, 1.28), (1.1, 2.45, 1.28), (0, 3.2, 1.28)])
    m.paint('RoofTile', 'ffffff', tinted=True)
    for s in (-1, 1):
        a, b, c, d = (s * 1.3, 2.36, 1.5), (0, 3.28, 1.5), (0, 3.28, 0.0), (s * 1.3, 2.36, 0.0)
        m.face([a, b, c, d] if s < 0 else [d, c, b, a][::1])
    m.paint('Boards', '6b4a33')
    for s in (-1, 1):
        a, b, c, d = (s * 1.3, 2.28, 1.51), (0, 3.2, 1.51), (0, 3.32, 1.51), (s * 1.3, 2.4, 1.51)
        m.face([a, b, c, d] if s < 0 else [b, a, d, c])
    m.box(-1.3, 2.3, 0.0, 1.3, 2.34, 1.5, 'ublrf')


@asset()
def canopy(m):
    m.paint('Plain', 'ffffff', tinted=True)
    m.box(-0.85, 0.0, 0.0, 0.85, 0.09, 1.0, 'b')
    for x in (-0.6, 0.6):
        m.beam((x, -0.4, 0.02), (x, 0.0, 0.7), 0.035, 0.035)


@asset()
def balcony(m):
    m.paint('Concrete', 'd4d1c9')
    m.box(-1.25, -0.16, 0.0, 1.25, 0.0, 1.15, 'b')
    m.paint('Plain', 'ffffff', tinted=True)
    m.box(-1.25, 0.98, 1.08, 1.25, 1.04, 1.14)
    m.box(-1.25, 0.08, 1.09, 1.25, 0.12, 1.13)
    for x in (-1.22, 1.22):
        m.box(x - 0.025, 0.98, 0.0, x + 0.025, 1.04, 1.1, 'b')
        m.box(x - 0.025, 0.0, 1.08, x + 0.025, 1.0, 1.13, 'ud')
    for k in range(19):
        x = -1.125 + k * 0.125
        m.box(x - 0.01, 0.1, 1.1, x + 0.01, 0.99, 1.12, 'udlr')
    for s in (-1, 1):
        for k in range(8):
            z = 0.12 + k * 0.13
            m.box(s * 1.22 - 0.01, 0.0, z, s * 1.22 + 0.01, 0.99, z + 0.02, 'udfb')


@asset()
def balcony_block(m):
    """Loggia-like balcony of the five-storey blocks: slab, solid coloured front, flower box."""
    m.paint('Concrete', 'd8d6d0')
    m.box(-1.5, -0.18, 0.0, 1.5, 0.0, 1.25, 'b')
    m.paint('Plaster', 'ffffff', tinted=True)
    m.box(-1.5, 0.0, 1.17, 1.5, 1.0, 1.25, 'd')
    for s in (-1, 1):
        x0, x1 = sorted((s * 1.5, s * 1.43))
        m.box(x0, 0.0, 0.0, x1, 1.0, 1.17, 'bdf')
    m.paint('Plain', 'd9dcdd')
    m.box(-1.5, 1.0, 1.15, 1.5, 1.05, 1.27, 'd')


@asset()
def downpipe(m):
    m.paint('Plain', 'ffffff', tinted=True)
    m.tube((0, 0, 0.07), (0, 1, 0.07), 0.05, 6)


@asset('chimney', 'chimney_brick')
def chimney(m, name):
    if name == 'chimney':
        m.paint('Plaster', 'ffffff', tinted=True)
    else:
        m.paint('Brick', '9d5440')
    m.box(-0.42, 0, -0.28, 0.42, 1.35, 0.28, 'd')
    m.paint('Concrete', 'a9a69f')
    m.box(-0.5, 1.35, -0.36, 0.5, 1.44, 0.36)
    m.paint('Plain', 'a5573f' if name != 'chimney' else '6d7174')
    for x in (-0.2, 0.2):
        m.tube((x, 1.44, 0), (x, 1.68, 0), 0.09, 7, 0.08, cap=True)


@asset()
def skylight(m):
    m.paint('Plain', '3c4045')
    m.box(-0.42, 0, -0.62, 0.42, 0.1, 0.62, 'd')
    m.paint('Glass', '6f8390')
    m.pane((-0.33, 0.106, 0.52), (0.33, 0.106, 0.52), (0.33, 0.106, -0.52), (-0.33, 0.106, -0.52))


@asset()
def solar_row(m):
    m.paint('Plain', 'aeb4b8')
    m.box(-1.56, 0.03, -0.86, 1.56, 0.09, 0.86, 'd')
    for k in range(3):
        x0 = -1.54 + k * 1.035
        for half in (-0.84, 0.01):
            m.paint('Plain', '141c33')
            m.quad((x0, 0.095, half + 0.83), (x0 + 1.01, 0.095, half + 0.83), (x0 + 1.01, 0.095, half), (x0, 0.095, half))


@asset()
def dormer(m):
    w, front, top = 0.95, 1.15, 1.25
    m.paint('Plaster', 'ffffff', tinted=True)
    m.quad((-w, -1.4, front), (w, -1.4, front), (w, top, front), (-w, top, front))
    for s in (-1, 1):
        a, b, c, d = (s * w, -1.4, front), (s * w, -1.4, -2.2), (s * w, top, -2.2), (s * w, top, front)
        m.quad(*([a, b, c, d] if s > 0 else [b, a, d, c]))
    m.face([(-w, top, front), (w, top, front), (0, top + 0.8, front)])
    m.paint('RoofTile', '6a3f33')
    for s in (-1, 1):
        a, b, c, d = (s * (w + 0.22), top - 0.17, front + 0.25), (0, top + 0.86, front + 0.25), (0, top + 0.86, -3.0), (s * (w + 0.22), top - 0.17, -3.0)
        m.face([a, b, c, d] if s < 0 else [d, c, b, a])
    m.paint('Boards', '5a3e2c')
    for s in (-1, 1):
        a, b, c, d = (s * (w + 0.22), top - 0.29, front + 0.26), (0, top + 0.74, front + 0.26), (0, top + 0.88, front + 0.26), (s * (w + 0.22), top - 0.15, front + 0.26)
        m.face([a, b, c, d] if s < 0 else [b, a, d, c])
    m.paint('Glass', '46545f')
    for x0, x1 in ((-0.6, -0.04), (0.04, 0.6)):
        m.pane((x0, 0.05, front + 0.02), (x1, 0.05, front + 0.02), (x1, 1.15, front + 0.02), (x0, 1.15, front + 0.02))
    m.paint('Plain', WHITE)
    for x0, y0, x1, y1 in ((-0.68, -0.03, -0.6, 1.23), (0.6, -0.03, 0.68, 1.23), (-0.04, 0, 0.04, 1.2), (-0.68, 1.15, 0.68, 1.23), (-0.72, -0.05, 0.72, 0.05)):
        m.box(x0, y0, front, x1, y1, front + 0.05, 'b')


@asset()
def ac_unit(m):
    m.paint('Plain', 'e4e6e6')
    m.box(-0.42, 0, 0.08, 0.42, 0.62, 0.4)
    m.paint('Plain', '4a4e52')
    m.tube((-0.1, 0.31, 0.4), (-0.1, 0.31, 0.415), 0.24, 10, cap=True)


# -- fences ----------------------------------------------------------------------------------------


def panel(name):
    length, height = PANELS[name]
    return length / 2, height


@asset()
def picket_metal(m):
    """Steel pickets on a low concrete plinth."""
    x, h = panel('picket_metal')
    m.paint('Concrete', 'aba79f')
    m.box(-x, -0.3, -0.09, x, 0.22, 0.09, 'dlr')
    m.paint('Plain', 'ffffff', tinted=True)
    for y in (0.36, h - 0.22):
        m.box(-x, y, -0.02, x, y + 0.045, 0.02, 'lrd')
    for k in range(18):
        c = -x + (k + 0.5) * 2 * x / 18
        m.box(c - 0.032, 0.28, 0.02, c + 0.032, h, 0.032, 'ud')
    m.box(-x - 0.04, 0.2, -0.04, -x + 0.04, h + 0.05, 0.04, 'd')


@asset()
def picket_wood(m):
    x, h = panel('picket_wood')
    m.paint('Boards', 'ffffff', tinted=True)
    for k in range(17):
        c = -x + (k + 0.5) * 2 * x / 17
        top = h - 0.02 + 0.07 * math.sin(math.pi * (k + 0.5) / 17)
        m.face([(c - 0.048, 0.1, 0.045), (c + 0.048, 0.1, 0.045), (c + 0.048, top - 0.05, 0.045), (c, top, 0.045), (c - 0.048, top - 0.05, 0.045)])
        m.face([(c + 0.048, 0.1, 0.02), (c - 0.048, 0.1, 0.02), (c - 0.048, top - 0.05, 0.02), (c, top, 0.02), (c + 0.048, top - 0.05, 0.02)])
        m.quad((c + 0.048, 0.1, 0.045), (c + 0.048, 0.1, 0.02), (c + 0.048, top - 0.05, 0.02), (c + 0.048, top - 0.05, 0.045))
    m.paint('Boards', 'c8c8c8', tinted=True, turn=True)
    for y in (0.35, h - 0.4):
        m.box(-x, y, -0.03, x, y + 0.08, 0.02, 'lrf')
    m.paint('Brick', '9c5640')
    m.box(-x - 0.14, -0.3, -0.14, -x + 0.14, h - 0.05, 0.14, 'd')
    m.paint('Concrete', 'a39f97')
    m.box(-x - 0.18, h - 0.05, -0.18, -x + 0.18, h + 0.03, 0.18)


@asset()
def mesh(m):
    """Chain-link between round posts, with a concrete kerb."""
    x, h = panel('mesh')
    m.paint('ChainLink', 'ffffff', tinted=True)
    n, k = 2 * x / 0.5, h / 0.5
    m.face([(-x, 0.02, 0), (x, 0.02, 0), (x, h, 0), (-x, h, 0)], [(0, k), (n, k), (n, 0), (0, 0)])
    m.paint('Plain', 'e2e2e2', tinted=True)
    m.tube((-x, -0.2, 0), (-x, h + 0.05, 0), 0.028, 6, cap=True)
    m.box(-x, h - 0.012, -0.006, x, h + 0.006, 0.006, 'lr')
    m.paint('Concrete', 'a9a69e')
    m.box(-x, -0.3, -0.03, x, 0.08, 0.03, 'dlr')


@asset()
def mesh_far(m):
    """Beyond a street's length only the posts and the kerb are left to see."""
    x, h = panel('mesh')
    m.paint('Plain', 'e2e2e2', tinted=True)
    m.tube((-x, -0.2, 0), (-x, h + 0.05, 0), 0.035, 3)
    m.box(-x, h - 0.02, -0.012, x, h + 0.01, 0.012, 'lrbd')
    m.paint('Concrete', 'a9a69e')
    m.box(-x, -0.3, -0.03, x, 0.08, 0.03, 'dlr')


@asset()
def hedge_far(m):
    x, h = panel('hedge')
    m.paint('Foliage', '45642f', tinted=True)
    low, high = linear('334b24'), linear('5b7c3d')
    for s in (-1, 1):
        m.face([(-s * x, -0.05, s * 0.42), (s * x, -0.05, s * 0.42), (s * x, h, s * 0.36), (-s * x, h, s * 0.36)], None, [unit((0, 0.3, s))] * 4, None, [low, low, high, high])
        m.face([(s * x, -0.05, s * 0.42), (s * x, -0.05, -s * 0.42), (s * x, h, -s * 0.36), (s * x, h, s * 0.36)], None, None, None, [low, low, high, high])
    m.face([(-x, h, 0.36), (x, h, 0.36), (x, h, -0.36), (-x, h, -0.36)], None, None, None, [high] * 4)


CARS = {  # half width; lower outline and glass outline seen from the side (z forward is minus)
    'hatchback': (0.82, [(-1.86, 0.28), (1.86, 0.28), (1.88, 0.95), (-0.98, 0.95), (-1.84, 0.74)], [(-0.98, 0.95), (1.80, 0.95), (1.45, 1.52), (-0.25, 1.55)], 1.2, 0.31),
    'sedan': (0.86, [(-2.15, 0.28), (2.15, 0.28), (2.15, 0.93), (-1.05, 0.92), (-2.12, 0.72)], [(-1.05, 0.92), (1.62, 0.93), (0.85, 1.38), (-0.25, 1.40)], 1.33, 0.33),
    'van': (0.95, [(-2.46, 0.3), (2.46, 0.3), (2.46, 1.15), (-1.75, 1.15), (-2.42, 0.95)], [(-1.75, 1.15), (2.45, 1.15), (2.38, 1.98), (-1.15, 1.98)], 1.6, 0.34),
}


@asset(*[k + '_far' for k in CARS])
def distant_car(m, name):
    """Parked car down the street, and the shape that casts the shadow of the detailed one."""
    half, body, cabin, axle, wheel = CARS[name[:-4]]

    def hull(outline, wide, narrow, paint):
        count = len(outline)
        top = max(y for _, y in outline)
        low = min(y for _, y in outline)
        side = lambda y: wide + (narrow - wide) * (y - low) / (top - low)
        for s in (-1, 1):
            m.paint(*paint['side'])
            pts = [(s * side(y), y, z) for z, y in outline]
            m.face(pts if s < 0 else pts[::-1])
        for i in range(count):
            (z0, y0), (z1, y1) = outline[i], outline[(i + 1) % count]
            if y0 == y1 == low:
                continue
            m.paint(*paint['roof' if min(y0, y1) > low + 0.8 * (top - low) else 'end'])
            m.face([(-side(y0), y0, z0), (side(y0), y0, z0), (side(y1), y1, z1), (-side(y1), y1, z1)][::-1])
    colour, glass = ('Plain', 'ffffff', True), ('Glass', '262c33')
    hull(body, half, half, {'side': colour, 'end': colour, 'roof': colour})
    hull(cabin, half - 0.04, half - 0.2, {'side': glass, 'end': glass, 'roof': colour})
    for s in (-1, 1):
        for z in (-axle, axle):
            for r, c, out in ((wheel, '17181a', 0.012), (wheel * 0.62, '9a9ea2', 0.02)):
                m.paint('Plain', c)
                ring = [(s * (half + out), wheel + math.sin(a) * r, z + math.cos(a) * r) for a in [k / 7 * 2 * math.pi for k in range(7)]]
                m.face(ring if s < 0 else ring[::-1])
    front, back = min(z for z, _ in body), max(z for z, _ in body)
    for x in (-half * 0.72, half * 0.72):
        m.paint('Plain', 'e8e8e0')
        m.quad((x + 0.16, 0.56, front - 0.02), (x - 0.16, 0.56, front - 0.02), (x - 0.16, 0.7, front - 0.01), (x + 0.16, 0.7, front - 0.01))
        m.paint('Plain', '8c1a1a')
        m.quad((x - 0.14, 0.68, back + 0.02), (x + 0.14, 0.68, back + 0.02), (x + 0.14, 0.86, back + 0.02), (x - 0.14, 0.86, back + 0.02))


@asset()
def hedge(m):
    """Clipped thuja or privet, with loose twigs that break up the outline."""
    x, h = panel('hedge')
    r = random.Random(4)
    m.paint('Foliage', '3f5c2c', tinted=True)
    d, b = 0.42, 0.14
    ring = [(-d + 0.05, 0), (-d - 0.02, h * 0.5), (-d + 0.06, h - b), (-d + 0.2, h), (d - 0.2, h), (d - 0.06, h - b), (d + 0.02, h * 0.5), (d - 0.05, 0)]
    shades = ['2c4220', '3d5a2b', '4a6b33', '56793c', '56793c', '4a6b33', '3d5a2b', '2c4220']
    for (z0, y0), (z1, y1), c0, c1 in zip(ring, ring[1:], shades, shades[1:]):
        n = unit((0, z1 - z0 + 1e-9, -(y1 - y0)))
        k = [linear(c0), linear(c0), linear(c1), linear(c1)]
        m.face([(x, y0, z0), (-x, y0, z0), (-x, y1, z1), (x, y1, z1)], None, None, None, k)
    for s in (-1, 1):
        pts = [(s * x, y, z) for z, y in ring]
        m.face(pts if s < 0 else pts[::-1])
    # A second skin with gaps breaks up the flat faces; sprigs on top break up the outline.
    m.paint('Thicket', '5c7f3f', tinted=True)
    skin = [(0.02, d - 0.01), (h * 0.5, d + 0.06), (h - b, d - 0.01), (h + 0.02, d - 0.13)]
    for side in (-1, 1):
        n = unit((0, 0.35, side))
        for (y0, z0), (y1, z1) in zip(skin, skin[1:]):
            v0, v1 = (h - y0) / 1.1, (h - y1) / 1.1
            m.face([(-side * x, y0, side * z0), (side * x, y0, side * z0), (side * x, y1, side * z1), (-side * x, y1, side * z1)],
                   [(0, v0), (2 * x / 1.1, v0), (2 * x / 1.1, v1), (0, v1)], [n] * 4)
            # The ends, seen where a hedge stops
            e = side * (x + 0.02)
            m.face([(e, y0, side * z0), (e, y0, -side * z0), (e, y1, -side * z1), (e, y1, side * z1)],
                   [(0, v0), (2 * z0 / 1.1, v0), (2 * z1 / 1.1, v1), (0, v1)], [unit((side, 0.35, 0))] * 4)
    m.face([(-x, h + 0.03, d - 0.05), (x, h + 0.03, d - 0.05), (x, h + 0.03, -d + 0.05), (-x, h + 0.03, -d + 0.05)],
           [(0, 0.7), (2 * x / 1.1, 0.7), (2 * x / 1.1, 0), (0, 0)], [(0, 1, 0)] * 4)
    m.paint('Thuja', '66893f', tinted=True)
    for k in range(9):
        c = (-x + (k + r.uniform(0.2, 0.8)) / 9 * 2 * x, h + r.uniform(-0.02, 0.05), r.uniform(-0.3, 0.3))
        a, s = r.uniform(0, math.pi), r.uniform(0.17, 0.25)
        m.card(c, (math.cos(a) * s, 0, math.sin(a) * s), (0, s * 0.8, 0), (0, 1, 0))


@asset()
def concrete(m):
    """Precast panels with a stone relief slotted between posts."""
    x, h = panel('concrete')
    m.paint('FencePanel', 'ffffff', tinted=True)
    m.box(-x, -0.2, -0.025, x, h - 0.06, 0.025, 'dlr')
    m.paint('Concrete', 'e8e8e8', tinted=True)
    m.box(-x - 0.07, -0.3, -0.07, -x + 0.07, h, 0.07, 'd')
    m.box(-x, h - 0.06, -0.035, x, h - 0.01, 0.035, 'dlr')


@asset()
def slats(m):
    x, h = panel('slats')
    m.paint('Concrete', 'b4b1aa')
    m.box(-x, -0.3, -0.1, x, 0.14, 0.1, 'dlr')
    m.paint('Plain', 'ffffff', tinted=True)
    count = 9
    for k in range(count):
        y = 0.2 + k * (h - 0.2) / count
        m.box(-x, y, -0.012, x, y + (h - 0.2) / count - 0.03, 0.012, 'lrd')
    m.box(-x - 0.05, 0, -0.05, -x + 0.05, h + 0.04, 0.05, 'd')


@asset()
def gabion(m):
    x, h = panel('gabion')
    m.paint('Gabion', 'ffffff', tinted=True)
    m.box(-x, -0.2, -0.18, x, h, 0.18, 'd')


@asset()
def slab_wall(m):
    x, h = panel('slab_wall')
    m.paint('SplitStone', 'ffffff', tinted=True)
    m.box(-x, -0.3, -0.12, x, h - 0.06, 0.12, 'dlr')
    m.paint('Concrete', '6a6c6d')
    m.box(-x, h - 0.06, -0.17, x, h, 0.17)


@asset()
def sheet(m):
    """Red corrugated sheet with white posts and diamonds, as on Plac Jana Pawła II."""
    x, h = panel('sheet')
    m.paint('Corrugated', 'ffffff', tinted=True)
    m.box(-x, 0.05, -0.02, x, h, 0.02, 'lrd')
    m.paint('Plain', WHITE)
    m.box(-x - 0.05, -0.2, -0.05, -x + 0.05, h + 0.05, 0.05, 'd')
    for c in (-x / 2, x / 2):
        m.face([(c - 0.28, h / 2, 0.03), (c, h / 2 - 0.42, 0.03), (c + 0.28, h / 2, 0.03), (c, h / 2 + 0.42, 0.03)])


@asset()
def security(m):
    """Works fence: welded mesh, Y-shaped posts and three strands of barbed wire."""
    x, h = panel('security')
    m.paint('WeldedMesh', 'ffffff', tinted=True)
    top = h - 0.45
    m.face([(-x, 0.1, 0), (x, 0.1, 0), (x, top, 0), (-x, top, 0)], [(0, top), (2 * x, top), (2 * x, 0), (0, 0)])
    m.paint('Concrete', 'a5a29a')
    m.box(-x, -0.3, -0.06, x, 0.12, 0.06, 'dlr')
    m.paint('Plain', 'd0d0d0', tinted=True)
    m.box(-x - 0.03, 0, -0.03, -x + 0.03, top, 0.03, 'd')
    for s in (-1, 1):
        m.beam((-x, top, 0), (-x, h, s * 0.28), 0.035, 0.035)
        for t in (0.35, 0.7, 1.0):
            m.box(-x, top + 0.45 * t - 0.008, s * 0.28 * t - 0.008, x, top + 0.45 * t + 0.008, s * 0.28 * t + 0.008, 'lrd')


@asset()
def bars(m):
    x, h = panel('bars')
    m.paint('Plain', 'ffffff', tinted=True)
    for y in (0.25, h - 0.18):
        m.box(-x, y, -0.02, x, y + 0.04, 0.02, 'lrd')
    for k in range(17):
        c = -x + (k + 0.5) * 2 * x / 17
        m.box(c - 0.011, 0.1, -0.011, c + 0.011, h, 0.011, 'ud')
    m.paint('Brick', '9a5742')
    m.box(-x - 0.17, -0.3, -0.17, -x + 0.17, h - 0.02, 0.17, 'd')
    m.paint('Concrete', '9f9b93')
    m.box(-x - 0.21, h - 0.02, -0.21, -x + 0.21, h + 0.06, 0.21)


@asset()
def stone_wall(m):
    x, h = panel('stone_wall')
    m.paint('WhiteStone', 'e9e6dd')
    m.box(-x, -0.3, -0.17, x, h - 0.1, 0.17, 'd')
    m.paint('Brick', 'a4533d', turn=True)
    m.box(-x, h - 0.1, -0.21, x, h, 0.21)


@asset('rail_white', 'rail_blue')
def railing(m, name):
    x, h = panel(name)
    m.paint('Plain', 'ffffff', tinted=True)
    for y in (h * 0.5, h):
        m.tube((-x, y, 0), (x, y, 0), 0.028, 6)
    m.tube((-x, -0.2, 0), (-x, h, 0), 0.028, 6)


@asset()
def rail_safety(m):
    """White and red tube frame that keeps people on the sidewalk off the road or out of a ditch."""
    x, h = panel('rail_safety')
    for y in (0.6, h):
        for k in range(4):
            m.paint('Plain', 'c4202a' if k % 2 else 'f1f1ee')
            m.tube((-x + k * x / 2, y, 0), (-x + (k + 1) * x / 2, y, 0), 0.03, 6)
    for c in (-x, x):
        for y0, y1, colour in ((-0.2, 0.35, 'f1f1ee'), (0.35, 0.75, 'c4202a'), (0.75, h, 'f1f1ee')):
            m.paint('Plain', colour)
            m.tube((c * 0.97, y0, 0), (c * 0.97, y1, 0), 0.03, 6)


@asset()
def guardrail(m):
    x, h = panel('guardrail')
    m.paint('Plain', STEEL)
    shape = [(0.0, h - 0.31), (0.05, h - 0.26), (0.0, h - 0.18), (0.0, h - 0.13), (0.05, h - 0.05), (0.0, h)]
    for (z0, y0), (z1, y1) in zip(shape, shape[1:]):
        m.quad((-x, y0, z0), (x, y0, z0), (x, y1, z1), (-x, y1, z1))
        m.quad((x, y0, z0), (-x, y0, z0), (-x, y1, z1), (x, y1, z1))
    for c in (-x, 0):
        m.box(c - 0.05, -0.3, -0.12, c + 0.05, h - 0.03, -0.02, 'd')


def pillar(m, x, h, stone=False):
    m.paint('SplitStone' if stone else 'Brick', '8d8c88' if stone else '9a5742')
    m.box(x - 0.2, -0.3, -0.2, x + 0.2, h, 0.2, 'd')
    m.paint('Concrete', '9d9a93')
    m.box(x - 0.25, h, -0.25, x + 0.25, h + 0.08, 0.25)


def leaf(m, w, h, style, far=False):
    """One wing of a gate, hinged at x = 0 and closing towards +x. From afar only its two broad sides show."""
    thin = 'lrud' if far else ''
    m.paint('Plain', 'ffffff', tinted=True)
    m.box(0, 0.12, -0.025, 0.05, h, 0.025, 'd' + thin)
    m.box(w - 0.05, 0.12, -0.025, w, h, 0.025, 'd' + thin)
    m.box(0, 0.12, -0.025, w, 0.17, 0.025, 'lr' + thin)
    m.box(0, h - 0.05, -0.025, w, h, 0.025, 'lr' + thin)
    if style == 'slats':
        for k in range(8):
            y = 0.2 + k * (h - 0.25) / 8
            m.box(0.05, y, -0.01, w - 0.05, y + (h - 0.25) / 8 - 0.03, 0.01, 'lrd' + thin)
    else:
        for k in range(int(w / 0.12)):
            x = 0.1 + k * 0.12
            m.box(x - 0.011, 0.15, -0.011, x + 0.011, h + 0.08 * math.sin(math.pi * x / w), 0.011, 'ud' + thin)


GATES = ('gate_bars', 'gate_slats', 'gate_bars_open', 'gate_slats_open', 'wicket')


@asset(*GATES, *[k + '_far' for k in GATES])
def gate(m, name):
    far, name = name.endswith('_far'), name.removesuffix('_far')
    h, style = 1.45, 'slats' if 'slats' in name else 'bars'
    half = 0.55 if name == 'wicket' else 1.8
    if name != 'wicket':
        for s in (-1, 1):
            pillar(m, s * (half + 0.12), h + 0.12, style == 'slats')
    wings = [(-half, 0.0, half * 2)] if name == 'wicket' else [(-half, 0.0, half - 0.02), (half, math.pi, half - 0.02)]
    for x, yaw, w in wings:
        turn = (-1.45 if yaw == 0 else 1.45) if name.endswith('open') else 0
        m.place(x, 0, 0, yaw - turn)
        leaf(m, w, h, style, far)
    m.place()


# -- street furniture ------------------------------------------------------------------------------


@asset()
def lamp_street(m):
    """Spun concrete column with a steel arm and a sodium lamp."""
    m.paint('Concrete', 'b2afa8')
    m.tube((0, -0.3, 0), (0, 7.4, 0), 0.13, 8, 0.075)
    m.paint('Plain', '8e9497')
    m.tube((0, 7.3, 0), (0, 8.1, 0.12), 0.04, 6)
    m.tube((0, 8.1, 0.12), (0, 8.35, 1.5), 0.035, 6)
    m.paint('Plain', 'b8bdbf')
    m.box(-0.13, 8.27, 1.35, 0.13, 8.43, 2.05)
    m.paint('Plain', 'f4e9c4')
    m.quad((-0.1, 8.265, 1.45), (0.1, 8.265, 1.45), (0.1, 8.265, 1.95), (-0.1, 8.265, 1.95))


@asset()
def lamp_modern(m):
    m.paint('Plain', '7f868a')
    m.tube((0, -0.3, 0), (0, 6.2, 0), 0.075, 8, 0.045)
    m.box(-0.13, 0, -0.13, 0.13, 0.04, 0.13)
    m.tube((0, 6.2, 0), (0, 6.35, 0.7), 0.035, 6)
    m.paint('Plain', '3b3f43')
    m.box(-0.13, 6.32, 0.6, 0.13, 6.4, 1.2)
    m.paint('Plain', 'f2f4f4')
    m.quad((-0.1, 6.315, 0.7), (0.1, 6.315, 0.7), (0.1, 6.315, 1.12), (-0.1, 6.315, 1.12))


def ladder_pole(m, h):
    """The Polish ŻN post: two concrete flanges joined by rungs."""
    m.paint('Concrete', 'b0ada5')
    for s in (-1, 1):
        a, b = 0.17, 0.09
        m.face([(s * a - 0.045, -0.3, 0.07), (s * a + 0.045, -0.3, 0.07), (s * b + 0.045, h, 0.05), (s * b - 0.045, h, 0.05)])
        m.face([(s * a + 0.045, -0.3, -0.07), (s * a - 0.045, -0.3, -0.07), (s * b - 0.045, h, -0.05), (s * b + 0.045, h, -0.05)])
        m.quad((s * a + 0.045, -0.3, 0.07), (s * a + 0.045, -0.3, -0.07), (s * b + 0.045, h, -0.05), (s * b + 0.045, h, 0.05))
        m.quad((s * a - 0.045, -0.3, -0.07), (s * a - 0.045, -0.3, 0.07), (s * b - 0.045, h, 0.05), (s * b - 0.045, h, -0.05))
    for k in range(int(h / 0.85)):
        y = 0.7 + k * 0.85
        w = 0.17 - 0.08 * y / h
        m.box(-w, y, -0.04, w, y + 0.24, 0.04, 'lr')


@asset()
def pole_power(m):
    ladder_pole(m, 9.2)
    m.paint('Plain', '7d7a72')
    m.beam((-0.95, 8.75, 0), (0.95, 8.75, 0), 0.09, 0.09)
    for x in (-0.75, 0.0, 0.75):
        m.paint('Plain', '5a4636')
        m.tube((x, 8.8, 0), (x, 9.02, 0), 0.06, 6, 0.04, cap=True)


@asset()
def pole_low(m):
    ladder_pole(m, 8.5)
    for k in range(4):
        y = 8.1 - k * 0.3
        m.paint('Plain', '6b6e70')
        m.beam((0, y - 0.06, 0), (0, y - 0.06, 0.16), 0.03, 0.03)
        m.paint('Plain', 'd8d5cc')
        m.tube((0, y - 0.06, 0.14), (0, y + 0.03, 0.14), 0.04, 6, cap=True)


@asset()
def pole_lamp(m):
    """The same pole with a street lamp on an arm towards +x."""
    pole_low(m)
    m.paint('Plain', '8e9497')
    m.tube((0.0, 7.55, 0), (0.95, 7.9, 0), 0.03, 6)
    m.paint('Plain', 'c3c7c6')
    m.beam((0.85, 7.9, 0), (1.6, 8.12, 0), 0.24, 0.12)
    m.paint('Plain', 'f4e9c4')
    m.beam((0.95, 7.86, 0), (1.5, 8.02, 0), 0.18, 0.03)


@asset()
def pylon(m):
    """Lattice tower of the 110 kV line; its arms reach out along x."""
    m.paint('Plain', '8f979a')
    levels = [(0.0, 2.1), (4.2, 1.72), (8.0, 1.38), (11.4, 1.08), (14.4, 0.82), (17.0, 0.62), (19.0, 0.58), (20.9, 0.52), (22.7, 0.46), (24.4, 0.4), (27.6, 0.06)]
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for i, ((y0, r0), (y1, r1)) in enumerate(zip(levels, levels[1:])):
        for k, (a, b) in enumerate(corners):
            c, d = corners[(k + 1) % 4]
            m.beam((a * r0, y0 - (0.4 if i == 0 else 0), b * r0), (a * r1, y1, b * r1), 0.13, 0.13)
            if i < len(levels) - 2:
                m.beam((a * r0, y0, b * r0), (c * r1, y1, d * r1), 0.06, 0.06)
                m.beam((c * r0, y0, d * r0), (a * r1, y1, b * r1), 0.06, 0.06)
                m.beam((a * r1, y1, b * r1), (c * r1, y1, d * r1), 0.06, 0.06)
    for y, reach, r in ((18.4, 3.1, 0.6), (21.8, 4.1, 0.49), (25.2, 2.7, 0.33)):
        for s in (-1, 1):
            tip = (s * reach, y, 0)
            for z in (-r, r):
                m.beam((s * r, y, z), tip, 0.08, 0.08)
                m.beam((s * r, y + 1.1, z * 0.8), tip, 0.07, 0.07)
            m.beam((s * (reach + r) / 2, y, -r / 2), (s * (reach + r) / 2, y, r / 2), 0.06, 0.06)
            m.paint('Plain', '6b4a3c')
            m.tube(tip, (s * reach, y - 1.2, 0), 0.07, 6)
            m.paint('Plain', '8f979a')


def post(m, h=2.9):
    m.paint('Plain', STEEL)
    m.tube((0, -0.3, 0), (0, h, 0), 0.03, 6, cap=True)


def plate(m, name, y, w, h, round_=False, back='9aa0a3', z=0.045):
    """A sign on the post: picture in front, grey metal behind. Round ones are cut as a polygon."""
    from textures import SIGN_RECTS
    if not round_:
        m.sign(name, (-w / 2, y, z), (w / 2, y, z), (w / 2, y + h, z), (-w / 2, y + h, z))
        m.paint('Plain', back)
        m.quad((w / 2, y, z - 0.01), (-w / 2, y, z - 0.01), (-w / 2, y + h, z - 0.01), (w / 2, y + h, z - 0.01))
        return
    u0, v0, u1, v1 = SIGN_RECTS[name]
    pts, uv = [], []
    for k in range(16):
        c, s = math.cos(k / 16 * 2 * math.pi), math.sin(k / 16 * 2 * math.pi)
        pts.append((c * w / 2, y + h / 2 + s * h / 2, z))
        uv.append((u0 + (u1 - u0) * (0.5 + 0.485 * c), v0 + (v1 - v0) * (0.5 - 0.485 * s)))
    m.paint('Signs')
    m.face(pts, uv)
    m.paint('Plain', back)
    m.face([(-x, yy, zz - 0.01) for x, yy, zz in pts])


@asset()
def sign_crossing(m):
    post(m, 2.95)
    m.paint('Plain', 'd6e62c')
    m.quad((-0.42, 2.02, 0.04), (0.42, 2.02, 0.04), (0.42, 2.98, 0.04), (-0.42, 2.98, 0.04))
    plate(m, 'crossing', 2.12, 0.76, 0.76)


@asset()
def sign_crossing_plain(m):
    """The usual blue plate, without the bright board behind it."""
    post(m, 3.1)
    plate(m, 'crossing_plain', 2.32, 0.6, 0.75)


@asset()
def sign_yield(m):
    post(m, 2.75)
    for colour, k, z in (('c4161c', 0.52, 0.045), ('f3cf2a', 0.37, 0.05)):
        m.paint('Plain', colour)
        cy = 2.35 + 0.03
        m.face([(0, cy - k * 1.15, z), (k, cy + k * 0.58, z), (-k, cy + k * 0.58, z)])
    m.paint('Plain', '9aa0a3')
    m.face([(0, 2.38 - 0.6, 0.035), (-0.52, 2.68, 0.035), (0.52, 2.68, 0.035)])


@asset()
def sign_priority(m):
    post(m, 2.75)
    for colour, k, z in (('f3f3f0', 0.45, 0.045), ('f2c21f', 0.31, 0.05)):
        m.paint('Plain', colour)
        m.face([(0, 2.3 - k, z), (k, 2.3, z), (0, 2.3 + k, z), (-k, 2.3, z)])
    m.paint('Plain', '9aa0a3')
    m.face([(0, 1.85, 0.035), (-0.45, 2.3, 0.035), (0, 2.75, 0.035), (0.45, 2.3, 0.035)])


@asset()
def sign_50(m):
    post(m, 2.8)
    plate(m, 'limit50', 2.05, 0.72, 0.72, True)


@asset()
def sign_clearance(m):
    post(m, 2.8)
    plate(m, 'clearance', 2.05, 0.72, 0.72, True)


@asset()
def sign_bus(m):
    post(m, 2.95)
    plate(m, 'bus', 2.3, 0.6, 0.6)
    plate(m, 'timetable', 1.2, 0.42, 0.56)


@asset()
def sign_street(m):
    post(m, 2.72)


@asset(*[f'plate_{i}' for i in range(len(STREET_NAMES))])
def street_plate(m, name):
    """Street name plate, readable from both sides."""
    sign = 'street:' + STREET_NAMES[int(name.split('_')[1])]
    m.sign(sign, (0.04, 2.45, 0.012), (0.99, 2.45, 0.012), (0.99, 2.65, 0.012), (0.04, 2.65, 0.012))
    m.sign(sign, (0.99, 2.45, -0.012), (0.04, 2.45, -0.012), (0.04, 2.65, -0.012), (0.99, 2.65, -0.012))


@asset('sign_town', 'sign_town_jeszkowice')
def sign_town(m, name):
    """The sign where a village begins."""
    m.paint('Plain', STEEL)
    for x in (-0.7, 0.7):
        m.tube((x, -0.3, 0), (x, 2.3, 0), 0.03, 6)
    m.sign('town_name' if name == 'sign_town' else 'town_jeszkowice', (-0.95, 1.65, 0.04), (0.95, 1.65, 0.04), (0.95, 2.2, 0.04), (-0.95, 2.2, 0.04))
    m.paint('Plain', '9aa0a3')
    m.quad((0.95, 1.65, 0.03), (-0.95, 1.65, 0.03), (-0.95, 2.2, 0.03), (0.95, 2.2, 0.03))


@asset()
def shelter_glass(m):
    m.paint('Plain', '5c6468')
    for x in (-1.9, 0, 1.9):
        m.box(x - 0.035, -0.2, -0.75, x + 0.035, 2.4, -0.68, 'd')
    for x in (-1.9, 1.9):
        m.box(x - 0.035, -0.2, 0.55, x + 0.035, 2.4, 0.62, 'd')
    m.box(-2.1, 2.4, -0.9, 2.1, 2.5, 0.9)
    m.paint('Glass', '9fb2b8')
    for x in (-1.9, 0):
        m.quad((x + 0.05, 0.25, -0.7), (x + 1.85, 0.25, -0.7), (x + 1.85, 2.2, -0.7), (x + 0.05, 2.2, -0.7))
        m.quad((x + 1.85, 0.25, -0.72), (x + 0.05, 0.25, -0.72), (x + 0.05, 2.2, -0.72), (x + 1.85, 2.2, -0.72))
    m.paint('Boards', '8a6440', turn=True)
    m.box(-1.5, 0.42, -0.6, 0.9, 0.48, -0.25)
    m.paint('Plain', '4a4f52')
    for x in (-1.3, 0.7):
        m.box(x - 0.03, 0, -0.5, x + 0.03, 0.42, -0.35, 'ud')
    m.sign('timetable', (1.15, 0.9, -0.66), (1.65, 0.9, -0.66), (1.65, 1.6, -0.66), (1.15, 1.6, -0.66))


def stone_shelter(m, width, bays):
    """White rubble-stone bus shelter with a dark sheet-metal roof edge."""
    half, d = width / 2, 1.05
    m.paint('WhiteStone', 'ece9e0')
    m.box(-half, -0.3, -d, half, 2.35, -d + 0.3, 'd')
    for k in range(bays + 1):
        x = -half + k * (width - 0.35) / bays
        m.box(x, -0.3, -d + 0.3, x + 0.35, 2.35, d - 0.25, 'd')
    m.paint('Corrugated', '4a3228')
    m.box(-half - 0.25, 2.35, -d - 0.2, half + 0.25, 2.78, d + 0.25, 'd')
    m.paint('Boards', '8d8478', turn=True)
    m.quad((-half - 0.25, 2.35, -d - 0.2), (half + 0.25, 2.35, -d - 0.2), (half + 0.25, 2.35, d + 0.25), (-half - 0.25, 2.35, d + 0.25))
    m.paint('Boards', '7a5638', turn=True)
    for k in range(bays):
        x = -half + 0.45 + k * (width - 0.35) / bays
        w = (width - 0.35) / bays - 0.55
        m.box(x, 0.4, -d + 0.35, x + w, 0.46, -d + 0.75)
        m.box(x + 0.1, 0, -d + 0.4, x + 0.18, 0.4, -d + 0.7, 'ud')
        m.box(x + w - 0.18, 0, -d + 0.4, x + w - 0.1, 0.4, -d + 0.7, 'ud')
        m.sign('timetable', (x + 0.3, 1.1, -d + 0.31), (x + 0.75, 1.1, -d + 0.31), (x + 0.75, 1.7, -d + 0.31), (x + 0.3, 1.7, -d + 0.31))


@asset()
def shelter_stone(m):
    stone_shelter(m, 3.6, 1)


@asset()
def bin_street(m):
    m.paint('Plain', '3e5a44')
    m.tube((0, 0.12, 0), (0, 0.85, 0), 0.2, 10, 0.23, cap=False)
    m.tube((0, -0.2, -0.24), (0, 1.05, -0.24), 0.025, 6)
    m.paint('Plain', '17191a')
    m.face([(math.cos(a) * 0.22, 0.8, -math.sin(a) * 0.22) for a in [k / 10 * 2 * math.pi for k in range(10)]])


@asset()
def bin_wheelie(m):
    m.paint('Plain', 'ffffff', tinted=True)
    m.face([(-0.24, 0.08, 0.24), (0.24, 0.08, 0.24), (0.29, 0.95, 0.31), (-0.29, 0.95, 0.31)])
    m.face([(0.24, 0.08, -0.2), (-0.24, 0.08, -0.2), (-0.29, 0.95, -0.3), (0.29, 0.95, -0.3)])
    m.face([(0.24, 0.08, 0.24), (0.24, 0.08, -0.2), (0.29, 0.95, -0.3), (0.29, 0.95, 0.31)])
    m.face([(-0.24, 0.08, -0.2), (-0.24, 0.08, 0.24), (-0.29, 0.95, 0.31), (-0.29, 0.95, -0.3)])
    m.box(-0.31, 0.95, -0.33, 0.31, 1.02, 0.35, 'd')
    m.paint('Plain', '1b1c1d')
    for x in (-0.27, 0.22):
        m.tube((x, 0.1, -0.24), (x + 0.05, 0.1, -0.24), 0.1, 8, cap=True)


@asset()
def bench(m):
    m.paint('Plain', '3a3d40')
    for x in (-0.7, 0.7):
        m.box(x - 0.03, -0.1, -0.2, x + 0.03, 0.42, 0.22, 'd')
        m.beam((x, 0.42, -0.2), (x, 0.88, -0.32), 0.05, 0.04)
    m.paint('Boards', '8c6340', turn=True)
    for z in (-0.17, -0.03, 0.11):
        m.box(-0.9, 0.42, z, 0.9, 0.46, z + 0.11)
    for y in (0.56, 0.74):
        m.beam((-0.9, y, -0.26), (0.9, y, -0.26), 0.03, 0.12)


@asset()
def hydrant_blue(m):
    """Marker post of an underground hydrant."""
    m.paint('Plain', '2c5fa8')
    m.tube((0, -0.2, 0), (0, 0.95, 0), 0.075, 8, 0.07, cap=True)
    m.tube((-0.15, 0.7, 0), (0.15, 0.7, 0), 0.05, 7)
    m.paint('Plain', 'c9ced0')
    m.tube((0, 0.95, 0), (0, 1.03, 0), 0.09, 8, 0.05, cap=True)


@asset()
def transformer_box(m):
    m.paint('Plaster', 'd9d4c4')
    m.box(-1.3, -0.3, -1.1, 1.3, 2.2, 1.1, 'd')
    m.paint('Felt', '5b5f5c')
    m.box(-1.45, 2.2, -1.25, 1.45, 2.36, 1.25)
    m.paint('Corrugated', '6d7f70', turn=True)
    m.box(-1.05, 0, 1.1, -0.1, 1.95, 1.13, 'b')
    m.box(0.1, 0, 1.1, 1.05, 1.95, 1.13, 'b')


@asset()
def radio_mast(m):
    m.paint('Plain', 'b3b8ba')
    h, a, b = 38.0, 1.3, 0.3
    legs = [(math.cos(t), math.sin(t)) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
    for lx, lz in legs:
        m.beam((lx * a, -0.3, lz * a), (lx * b, h, lz * b), 0.12, 0.12)
    for k in range(15):
        y0, y1 = k * h / 15, (k + 1) * h / 15
        r0, r1 = a + (b - a) * k / 15, a + (b - a) * (k + 1) / 15
        for (ax, az), (bx, bz) in zip(legs, legs[1:] + legs[:1]):
            m.beam((ax * r0, y0, az * r0), (bx * r1, y1, bz * r1), 0.05, 0.05)
    m.paint('Plain', 'e6e8e8')
    for k in range(6):
        t = k / 6 * 2 * math.pi
        m.tube((math.cos(t) * 0.7, h - 3.2, math.sin(t) * 0.7), (math.cos(t) * 0.7, h - 1.2, math.sin(t) * 0.7), 0.13, 6, cap=True)


@asset()
def rail_mast(m):
    """Overhead line mast; the arm reaches over the track in front of it."""
    m.paint('Plain', '7b8386')
    m.box(-0.13, -0.3, -0.13, 0.13, 7.6, -0.08, 'd')
    m.box(-0.13, -0.3, 0.08, 0.13, 7.6, 0.13, 'd')
    for k in range(9):
        s = 1 if k % 2 else -1
        m.beam((0, 0.4 + k * 0.8, -0.1 * s), (0, 1.2 + k * 0.8, 0.1 * s), 0.05, 0.03)
    m.paint('Concrete', 'a9a69f')
    m.box(-0.35, -0.3, -0.35, 0.35, 0.25, 0.35, 'd')
    m.paint('Plain', '6d7578')
    m.beam((0, 5.6, 0.1), (0, 6.7, 3.0), 0.06, 0.06)
    m.beam((0, 6.9, 0.1), (0, 6.75, 3.0), 0.05, 0.05)
    m.beam((0, 5.7, 0.4), (0, 5.55, 3.0), 0.04, 0.04)
    m.paint('Plain', '7a4632')
    m.tube((0, 5.6, 0.12), (0, 5.72, 0.45), 0.07, 6)
    m.tube((0, 6.9, 0.12), (0, 6.88, 0.5), 0.07, 6)


@asset()
def crossing_gate(m):
    """Lifted barrier of the level crossing with its lamps."""
    m.paint('Plain', 'c9cdce')
    m.box(-0.28, -0.2, -0.28, 0.28, 1.15, 0.28, 'd')
    m.sign('level_crossing', (-0.05, 1.0, 0.3), (0.12, 1.0, 0.3), (0.12, 6.4, 0.3), (-0.05, 6.4, 0.3))
    m.sign('level_crossing', (0.12, 1.0, 0.27), (-0.05, 1.0, 0.27), (-0.05, 6.4, 0.27), (0.12, 6.4, 0.27))
    m.paint('Plain', '50565a')
    m.box(-0.35, 0.65, 0.2, 0.42, 1.15, 0.42)


@asset()
def crossing_signal(m):
    post(m, 3.2)
    m.paint('Plain', '17191b')
    m.box(-0.45, 1.95, 0.04, 0.45, 2.35, 0.12)
    m.paint('Plain', '8a1014')
    for x in (-0.22, 0.22):
        m.tube((x, 2.15, 0.12), (x, 2.15, 0.16), 0.12, 10, cap=True)
    for s in (-1, 1):
        m.paint('Plain', 'f3f3f0')
        m.beam((-0.55, 2.8 - s * 0.28, 0.06 + s * 0.005), (0.55, 2.8 + s * 0.28, 0.06 + s * 0.005), 0.02, 0.15)
        m.paint('Plain', 'c4161c')
        m.beam((-0.55, 2.8 - s * 0.28, 0.062 + s * 0.005), (-0.36, 2.8 - s * 0.183, 0.062 + s * 0.005), 0.022, 0.152)
        m.beam((0.36, 2.8 + s * 0.183, 0.062 + s * 0.005), (0.55, 2.8 + s * 0.28, 0.062 + s * 0.005), 0.022, 0.152)


@asset()
def bike_rack(m):
    m.paint('Plain', STEEL)
    for x in (-1.0, -0.5, 0, 0.5, 1.0):
        m.tube((x, 0, -0.3), (x, 0.75, -0.2), 0.02, 5)
        m.tube((x, 0.75, -0.2), (x, 0.75, 0.2), 0.02, 5)
        m.tube((x, 0.75, 0.2), (x, 0, 0.3), 0.02, 5)


@asset()
def planter(m):
    """Stone tub with flowers, as in front of the council office and on the square."""
    m.paint('SplitStone', 'b9b3a6')
    m.tube((0, -0.1, 0), (0, 0.5, 0), 0.55, 10, 0.65)
    m.paint('Foliage', '4d6b2f')
    m.tube((0, 0.5, 0), (0, 0.78, 0), 0.62, 10, 0.25, cap=True)
    r = random.Random(9)
    for k in range(26):
        a, d = r.uniform(0, 6.28), r.uniform(0.1, 0.55)
        x, y, z = math.cos(a) * d, 0.62 + (0.55 - d) * 0.45, math.sin(a) * d
        m.paint('Plain', r.choice(['d8324a', 'f2c33a', 'f4eef2', 'c43a8c', 'e8642e']))
        m.face([(x + math.cos(t) * 0.055, y + 0.05, z - math.sin(t) * 0.055) for t in (0, 1.26, 2.51, 3.77, 5.03)])


@asset()
def topiary(m):
    """Clipped ball of box on the traffic triangle."""
    ball(m, (0, 0.62, 0), 0.62, 1.0, 'Foliage', '3f5a2a', '5c7c3a', 2)


@asset()
def bollard(m):
    m.paint('Plain', 'f0c419')
    m.tube((0, -0.1, 0), (0, 0.75, 0), 0.06, 8)
    m.paint('Plain', '1f5aa8')
    m.tube((0, 0.75, 0), (0, 0.95, 0), 0.062, 8, cap=True)


@asset()
def flagpole(m):
    m.paint('Plain', 'dfe2e3')
    m.tube((0, -0.2, 0), (0, 7.5, 0), 0.05, 7, 0.03, cap=True)
    for y0, y1, c in ((6.3, 6.85, 'c8102e'), (6.85, 7.4, 'f4f4f2')):
        m.paint('Plain', c)
        for (x0, z0), (x1, z1) in (((0.03, 0), (0.6, 0.12)), ((0.6, 0.12), (1.2, -0.04)), ((1.2, -0.04), (1.75, 0.08))):
            m.quad((x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0))
            m.quad((x1, y0, z1), (x0, y0, z0), (x0, y1, z0), (x1, y1, z1))


@asset()
def info_board(m):
    m.paint('Boards', '6d4a30')
    for x in (-0.95, 0.95):
        m.box(x - 0.05, -0.2, -0.05, x + 0.05, 2.2, 0.05, 'd')
    m.box(-1.15, 2.2, -0.25, 1.15, 2.28, 0.25)
    m.sign('info_board', (-0.9, 0.9, 0.03), (0.9, 0.9, 0.03), (0.9, 2.1, 0.03), (-0.9, 2.1, 0.03))
    m.sign('notices', (0.9, 0.9, -0.03), (-0.9, 0.9, -0.03), (-0.9, 2.1, -0.03), (0.9, 2.1, -0.03))


@asset()
def grave(m):
    m.paint('Plain', '4a4b4e')
    m.box(-0.45, -0.1, -0.95, 0.45, 0.28, 0.95, 'd')
    m.paint('Plain', '3a3b3e')
    m.box(-0.42, 0.28, -0.95, 0.42, 1.05, -0.8, 'd')
    m.paint('Plain', 'd9b45a')
    m.quad((-0.2, 0.62, -0.795), (0.2, 0.62, -0.795), (0.2, 0.72, -0.795), (-0.2, 0.72, -0.795))
    m.paint('Plain', 'c8384a')
    m.tube((0.2, 0.28, 0.2), (0.2, 0.42, 0.2), 0.1, 6, 0.05, cap=True)
    m.paint('Plain', 'e9e2c8')
    m.tube((-0.2, 0.28, 0.3), (-0.2, 0.45, 0.3), 0.06, 6, cap=True)


@asset()
def grave_light(m):
    m.paint('Plain', 'a9a6a0')
    m.box(-0.42, -0.1, -0.9, 0.42, 0.22, 0.9, 'd')
    m.paint('Plain', 'c2beb6')
    m.box(-0.09, 0.22, -0.9, 0.09, 1.25, -0.78, 'd')
    m.box(-0.32, 0.8, -0.9, 0.32, 0.96, -0.78)
    m.paint('Foliage', '4f7034')
    m.box(-0.25, 0.22, -0.4, 0.25, 0.36, 0.5, 'd')


@asset()
def trampoline(m):
    m.paint('Plain', '2a62a8')
    pts = [(math.cos(k / 12 * 2 * math.pi) * 1.5, math.sin(k / 12 * 2 * math.pi) * 1.5) for k in range(12)]
    for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
        m.quad((ax, 0.72, -az), (bx, 0.72, -bz), (bx * 0.85, 0.75, -bz * 0.85), (ax * 0.85, 0.75, -az * 0.85))
    m.paint('Plain', '1a1c1e')
    m.face([(x * 0.86, 0.73, -z * 0.86) for x, z in pts])
    m.paint('Plain', '5a6064')
    for x, z in pts[::2]:
        m.tube((x, 0, -z), (x, 2.3, -z), 0.02, 5)
    m.paint('WeldedMesh', '2c2f31')
    for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
        m.face([(ax, 0.75, -az), (bx, 0.75, -bz), (bx, 2.2, -bz), (ax, 2.2, -az)], [(0, 6), (3, 6), (3, 0), (0, 0)])


@asset()
def woodpile(m):
    m.paint('Boards', '7a5a3c', turn=True)
    m.box(-1.2, 0, -0.4, 1.2, 1.2, 0.4, 'd')
    r = random.Random(3)
    for row in range(6):
        for k in range(12):
            m.paint('Plain', r.choice(['c79a63', 'b98850', 'd4ab74', 'a97a48']))
            x, y = -1.1 + k * 0.2 + (row % 2) * 0.05, 0.1 + row * 0.2
            m.face([(x + math.cos(t) * 0.085, y + math.sin(t) * 0.085, 0.405) for t in [j / 6 * 6.283 for j in range(6)]])
    m.paint('Corrugated', '8d4a38')
    m.box(-1.35, 1.25, -0.55, 1.35, 1.29, 0.6)


@asset()
def garden_set(m):
    """Table and benches under a parasol."""
    m.paint('Boards', '94704a', turn=True)
    m.box(-0.8, 0.7, -0.4, 0.8, 0.75, 0.4)
    for z in (-0.85, 0.6):
        m.box(-0.8, 0.4, z, 0.8, 0.45, z + 0.25)
        for x in (-0.65, 0.6):
            m.box(x, 0, z + 0.05, x + 0.05, 0.4, z + 0.2, 'ud')
    for x in (-0.6, 0.55):
        m.box(x, 0, -0.2, x + 0.06, 0.7, 0.2, 'ud')
    m.paint('Plain', 'd8d8d4')
    m.tube((0, 0.7, 0), (0, 2.45, 0), 0.025, 5)
    for k in range(8):
        m.paint('Plain', 'c65a3a' if k % 2 else 'efe6d2')
        a, b = k / 8 * 2 * math.pi, (k + 1) / 8 * 2 * math.pi
        m.face([(math.cos(a) * 1.35, 2.1, -math.sin(a) * 1.35), (math.cos(b) * 1.35, 2.1, -math.sin(b) * 1.35), (0, 2.5, 0)])
        m.face([(math.cos(b) * 1.35, 2.09, -math.sin(b) * 1.35), (math.cos(a) * 1.35, 2.09, -math.sin(a) * 1.35), (0, 2.49, 0)])


@asset()
def goal(m):
    m.paint('Plain', WHITE)
    for x in (-3.66, 3.66):
        m.tube((x, -0.1, 0), (x, 2.44, 0), 0.06, 7)
        m.tube((x, 2.44, 0), (x, 0, -1.6), 0.03, 5)
    m.tube((-3.66, 2.44, 0), (3.66, 2.44, 0), 0.06, 7)
    m.paint('ChainLink', 'e8e8e4')
    m.face([(-3.66, 0, -1.6), (3.66, 0, -1.6), (3.66, 2.44, 0), (-3.66, 2.44, 0)], [(0, 7), (18, 7), (18, 0), (0, 0)])


@asset()
def swing(m):
    m.paint('Plain', 'c23a2a')
    for x in (-1.6, 1.6):
        for z in (-0.9, 0.9):
            m.tube((x, -0.1, z), (x, 2.3, 0), 0.04, 6)
    m.paint('Plain', '2f6fb4')
    m.tube((-1.7, 2.3, 0), (1.7, 2.3, 0), 0.05, 6)
    m.paint('Plain', '3a3d40')
    for x in (-0.7, 0.7):
        for dx in (-0.22, 0.22):
            m.tube((x + dx, 0.5, 0), (x + dx, 2.3, 0), 0.008, 4)
        m.box(x - 0.25, 0.46, -0.1, x + 0.25, 0.5, 0.1)


@asset()
def slide(m):
    m.paint('Boards', 'a8763f')
    for x in (-0.5, 0.5):
        for z in (-1.4, -0.4):
            m.box(x - 0.05, -0.1, z - 0.05, x + 0.05, 2.7, z + 0.05, 'd')
    m.box(-0.55, 1.4, -1.45, 0.55, 1.46, -0.35)
    m.paint('Plain', 'd23b2e')
    for s in (-1, 1):
        m.quad(*[(s * 0.75, 2.6, -1.55), (0, 3.2, -1.55), (0, 3.2, -0.25), (s * 0.75, 2.6, -0.25)][::s])
        m.quad(*[(s * 0.75, 2.59, -1.55), (0, 3.19, -1.55), (0, 3.19, -0.25), (s * 0.75, 2.59, -0.25)][::-s])
    m.paint('Plain', 'f0b81c')
    m.quad((-0.28, 0.2, 1.7), (0.28, 0.2, 1.7), (0.28, 1.45, -0.35), (-0.28, 1.45, -0.35))
    for s in (-1, 1):
        m.quad((s * 0.3, 0.2, 1.7), (s * 0.3, 1.45, -0.35), (s * 0.3, 1.65, -0.35), (s * 0.3, 0.4, 1.7))
        m.quad((s * 0.29, 1.45, -0.35), (s * 0.29, 0.2, 1.7), (s * 0.29, 0.4, 1.7), (s * 0.29, 1.65, -0.35))


# -- plants ----------------------------------------------------------------------------------------


def ball(m, centre, radius, squash, surface, low, high, detail=1, bump=0.0, seed=0, start=-1.0):
    """A leafy lump: rounded, darker underneath, optionally dented."""
    r = random.Random(seed)
    rings, around = (4, 7) if detail == 1 else (6, 10)
    lo, hi = linear(low), linear(high)
    m.paint(surface, high, tinted=True)
    grid = []
    for i in range(rings + 1):
        t = start + (1 - start) * i / rings
        a = math.acos(max(-1, min(1, -t)))
        row = []
        for k in range(around):
            b = (k + 0.5 * (i % 2)) / around * 2 * math.pi
            q = 1 + (r.uniform(-bump, bump) if 0 < i < rings else 0)
            n = (math.sin(a) * math.cos(b), -math.cos(a), math.sin(a) * math.sin(b))
            row.append((tuple(centre[j] + n[j] * radius * q * (squash if j == 1 else 1) for j in range(3)), unit((n[0], n[1] + 0.25, n[2]))))
        grid.append(row)
    for i in range(rings):
        for k in range(around):
            j = (k + 1) % around
            a, b, c, d = grid[i][k], grid[i][j], grid[i + 1][j], grid[i + 1][k]
            quad = [b, a, d, c]
            f = [(p[1][1] + 1) / 2 for p in quad]
            col = [[lo[q] + (hi[q] - lo[q]) * v ** 1.3 for q in range(3)] for v in f]
            u0, v0 = k / around * 2 * math.pi * radius / m.tile, i / rings * 3 * radius / m.tile
            du, dv = 2 * math.pi * radius / around / m.tile, 3 * radius / rings / m.tile
            m.face([p[0] for p in quad], [(u0 + du, v0), (u0, v0), (u0, v0 + dv), (u0 + du, v0 + dv)], [p[1] for p in quad], None, col)


BROADLEAF = {
    # height, crown radius, crown height, leaf picture, low colour, high colour, bark, clumps of leaves
    'maple': (9.0, 3.2, 6.6, 'OakLeaves', '43612c', '86a04a', '6b5a48', 7),
    'oak': (10.5, 3.8, 7.6, 'OakLeaves', '3a5828', '728f42', '5b4a3a', 8),
    'birch': (10.0, 2.3, 7.8, 'BirchLeaves', '557634', '98b058', 'dcd8cf', 7),
    'fruit': (4.6, 2.2, 3.3, 'FruitLeaves', '48682e', '84a04c', '62503f', 5),
    'willow': (8.4, 3.5, 6.8, 'WillowLeaves', '526f34', '95ab5e', '64543f', 7),
    'shrub': (1.9, 1.25, 1.8, 'FruitLeaves', '43622c', '7c994a', '5a4a3a', 4),
}
DROOP = {'willow': 1.5, 'birch': 1.35}


def clumps(name, r):
    """Where the lumps of a crown sit: one in the middle, the rest around it on a spiral."""
    h, radius, crown, *_, count = BROADLEAF[name]
    middle = h - crown * 0.5
    out = [((0, middle + crown * 0.12, 0), radius * 0.62)]
    for k in range(count - 1):
        t = (k + 0.5) / (count - 1)
        y = middle + crown * (0.30 - 0.58 * t)
        a = k * 2.39996 + r.uniform(-0.3, 0.3)
        wide = math.sqrt(max(0.05, 1 - ((y - middle) / (crown * 0.56)) ** 2))
        reach = radius * 0.56 * wide * r.uniform(0.9, 1.1)
        out.append(((math.cos(a) * reach, y, math.sin(a) * reach), radius * r.uniform(0.42, 0.52)))
    return out


def leaf_card(m, r, centre, normal, size, droop, colour, picture, far=False):
    """One leaf picture, roughly facing outwards, lit as part of the round crown."""
    out = unit(tuple(normal[i] + r.uniform(-0.45, 0.45) for i in range(3)))
    right = unit((out[2], 0.0, -out[0]))
    up = cross(out, right)
    up = unit(up if up[1] > 0 else tuple(-v for v in up))
    turn = r.uniform(-0.6, 0.6) if droop == 1 else r.uniform(-0.15, 0.15)
    c, s = math.cos(turn), math.sin(turn)
    a = tuple((right[i] * c + up[i] * s) * size for i in range(3))
    b = tuple((up[i] * c - right[i] * s) * size * droop for i in range(3))
    m.paint(picture, colour, tinted=True)
    # Eight corners up close: those of a square would be empty, and drawing nothing costs time too.
    t = 0.414
    corners = [(1, -1), (1, 1), (-1, 1), (-1, -1)] if far else [(1, -t), (1, t), (t, 1), (-t, 1), (-1, t), (-1, -t), (-t, -1), (t, -1)]
    m.face([tuple(centre[i] + a[i] * x + b[i] * y for i in range(3)) for x, y in corners], [(0.5 + 0.49 * x, 0.5 - 0.49 * y) for x, y in corners],
           [unit((normal[0], normal[1] * 0.75 + 0.55, normal[2]))] * len(corners))


TWENTY = []             # the corners of an icosahedron, then its faces
for _s in (-1, 1):
    for _t in (-1.618, 1.618):
        TWENTY += [(0, _s, _t), (_s, _t, 0), (_t, 0, _s)]
TWENTY = [unit(p) for p in TWENTY]
TWENTY_FACES = [f for f in itertools.combinations(range(12), 3) if all(math.dist(TWENTY[a], TWENTY[b]) < 1.06 for a, b in itertools.combinations(f, 2))]
TWENTY_FACES = [(a, b, c) if sum(p * q for p, q in zip(cross(minus(TWENTY[b], TWENTY[a]), minus(TWENTY[c], TWENTY[a])), TWENTY[a])) > 0 else (a, c, b) for a, b, c in TWENTY_FACES]


def bunch(m, r, centre, reach, dent, look, squash=1.0):
    """An opaque lump of leaves in the middle of a clump. It hides whatever is behind it, which saves drawing that.

    `look` gives the normal and the colour for a point and its direction from the centre."""
    points = []
    for n in TWENTY:
        d = reach * (1 + r.uniform(-dent, dent))
        at = (centre[0] + n[0] * d, centre[1] + n[1] * d * squash, centre[2] + n[2] * d)
        points.append((at, *look(at, n)))
    m.paint('Foliage', 'ffffff', tinted=True)
    for face in TWENTY_FACES:
        p, normals, colours = zip(*(points[i] for i in face))
        m.face(list(p), None, list(normals), None, list(colours))


def trunk(m, r, name):
    h, radius, crown, _, _, _, bark, _ = BROADLEAF[name]
    foot = h - crown
    m.paint('Bark', bark)
    t = 0.017 * h
    m.tube((0, -0.3, 0), (0.08, foot + crown * 0.25, 0.05), t * 1.3, 7, t * 0.8)
    m.tube((0.08, foot + crown * 0.25, 0.05), (0, h - crown * 0.3, 0), t * 0.8, 6, t * 0.25)
    for k in range(5):
        a = k / 5 * 2 * math.pi + r.uniform(-0.3, 0.3)
        y0 = foot + crown * r.uniform(0.02, 0.25)
        m.tube((0.05, y0, 0.03), (math.cos(a) * radius * 0.6, y0 + crown * 0.3, math.sin(a) * radius * 0.6), t * 0.45, 5, t * 0.15)


def crown_look(name):
    """How a point of a crown is lit: brighter at the top and where its clump faces the sky."""
    h, radius, crown, _, low, high, _, _ = BROADLEAF[name]
    lo, hi = linear(low), linear(high)

    def look(at, n, shift=0.0):
        whole = unit((at[0] / radius, (at[1] - h + crown * 0.5) / (crown * 0.5), at[2] / radius))
        light = max(0.0, min(1.0, 0.41 + 0.34 * n[1] + 0.36 * whole[1] + shift))
        return unit(tuple(n[i] * 0.45 + whole[i] for i in range(3))), [lo[i] + (hi[i] - lo[i]) * light for i in range(3)]
    return look


@asset(*BROADLEAF)
def broadleaf(m, name):
    """A trunk, and clumps of leaves: each an opaque lump in a coat of leaf pictures."""
    leaves, r, look = BROADLEAF[name][3], random.Random(name), crown_look(name)
    if name != 'shrub':
        trunk(m, r, name)
    crown = clumps(name, r)
    squash = DROOP.get(name, 1.0) ** 0.6

    def inner(at, n):
        normal, colour = look(at, n, -0.28)
        return unit((normal[0], normal[1] * 0.75 + 0.55, normal[2])), colour
    for centre, size in crown:
        bunch(m, r, centre, size * 0.66, 0.12, inner, squash)
    for j, ((cx, cy, cz), size) in enumerate(crown):
        for k in range(7):
            y = 1 - 2 * (k + 0.5) / 7
            a = k * 2.39996 + r.uniform(-0.4, 0.4)
            s = math.sqrt(1 - y * y)
            n = (math.cos(a) * s, y, math.sin(a) * s)
            at = (cx + n[0] * size * 0.68, cy + n[1] * size * 0.7 * squash, cz + n[2] * size * 0.68)
            shift, wide = r.uniform(-0.14, 0.14), size * r.uniform(0.84, 1.04)
            if any(i != j and math.dist(at, c) < q * 0.6 for i, (c, q) in enumerate(crown)):
                continue
            normal, colour = look(at, n, shift)
            leaf_card(m, r, at, normal, wide, DROOP.get(name, 1.0), colour, leaves)


@asset(*[k + '_shade' for k in (*BROADLEAF, 'pine', 'spruce')])
def tree_shade(m, name):
    """What casts the shadow of a tree: solid lumps are quick to draw, and nobody sees the leaves in it."""
    name = name[:-6]
    plain = lambda at, n: (n, linear('808080'))
    if name == 'spruce':
        for _, _, reach, top, bottom, _ in boughs(False):
            m.paint('Foliage', '808080')
            m.tube((0, bottom, 0), (0, top, 0), reach * 0.92, 7, reach * 0.12)
        return
    r = random.Random(12 if name == 'pine' else name)
    if name == 'pine':
        pine_wood(m)
        for x, y, z, size in pine_clouds(r):
            bunch(m, r, (x, y, z), size * 0.92, 0.2, plain, 0.5)
        return
    h, _, crown, *_ = BROADLEAF[name]
    if name != 'shrub':
        m.paint('Foliage', '808080')
        m.tube((0, -0.3, 0), (0, h - crown * 0.6, 0), 0.02 * h, 4, 0.012 * h)
    for centre, size in clumps(name, r):
        bunch(m, r, centre, size * 1.02, 0.2, plain, DROOP.get(name, 1.0) ** 0.6)


@asset(*[k + '_far' for k in BROADLEAF])
def broadleaf_far(m, name):
    name = name[:-4]
    h, radius, crown, leaves, low, high, bark, _ = BROADLEAF[name]
    r = random.Random(name)
    middle = h - crown * 0.5
    if name != 'shrub':
        m.paint('Bark', bark)
        m.tube((0, -0.3, 0), (0, middle, 0), 0.022 * h, 4, 0.012 * h)
    lump(m, (0, middle, 0), radius * 0.66, crown * 0.4, mix(low, '1c2a10', 0.3), mix(low, high, 0.45), name)
    lo, hi = linear(low), linear(high)
    for (cx, cy, cz), size in clumps(name, r):
        for k in range(2):
            whole = unit((cx / radius + r.uniform(-0.3, 0.3), (cy - middle) / (crown * 0.5) + 0.15, cz / radius + r.uniform(-0.3, 0.3)))
            light = max(0.0, min(1.0, 0.5 + 0.4 * whole[1] + r.uniform(-0.12, 0.12)))
            flat = (math.cos(k * 1.57 + cx), 0.15, math.sin(k * 1.57 + cx))
            leaf_card(m, r, (cx, cy, cz), unit(flat), size * 1.25, DROOP.get(name, 1.0), [lo[i] + (hi[i] - lo[i]) * light for i in range(3)], leaves, True)


def lump(m, centre, radius, tall, low, high, seed):
    """Twenty facets, darker below: the inside of a crown, or all that is left of a tree a few hundred metres away."""
    lo, hi = linear(low), linear(high)

    def look(at, n):
        light = 0.5 + 0.5 * n[1]
        return unit((n[0], n[1] * 0.8 + 0.35, n[2])), [lo[q] + (hi[q] - lo[q]) * light for q in range(3)]
    bunch(m, random.Random(seed), centre, radius, 0.14, look, tall / radius)


@asset(*[k + '_blob' for k in BROADLEAF])
def broadleaf_blob(m, name):
    name = name[:-5]
    h, radius, crown, _, low, high, bark, _ = BROADLEAF[name]
    if name != 'shrub':
        m.paint('Bark', bark)
        m.tube((0, -0.3, 0), (0, h - crown * 0.6, 0), 0.022 * h, 3, 0.014 * h)
    lump(m, (0, h - crown * 0.48, 0), radius * 0.95, crown * 0.46, mix(low, '1c2a10', 0.25), mix(low, high, 0.6), name)


@asset('spruce_blob', 'pine_blob', 'thuja_blob', 'thuja_big_blob')
def needle_blob(m, name):
    if name == 'pine_blob':
        m.paint('Bark', '94694a')
        m.tube((0, -0.3, 0), (0, 8, 0), 0.19, 3, 0.1)
        for at, size in (((0.3, 9.3, 0.1), 1.6), ((-0.5, 7.2, -0.2), 1.75)):
            lump(m, at, size, 0.75, '2c4426', '5c7a42', str(size))
        return
    h, radius, low, high = {'spruce': (10.4, 1.9, '233a1e', '456338'), 'thuja': (2.6, 0.45, '2f4722', '5c7a3a'), 'thuja_big': (5.2, 0.84, '2f4722', '5c7a3a')}[name[:-5]]
    waist = radius * (0.6 if name == 'spruce_blob' else 0.92)
    m.paint('Foliage', mix(low, high, 0.35), tinted=True)
    m.tube((0, 0.0, 0), (0, h * 0.5, 0), radius * 0.95, 5, waist)
    m.paint('Foliage', high, tinted=True)
    m.tube((0, h * 0.5, 0), (0, h, 0), waist, 5, 0.04)


def boughs(far):
    """The whorls of a spruce from the ground up: number, share of the height, reach, top, foot, and how each bough dips."""
    h, radius, foot, r = 10.5, 2.25, 0.35, random.Random(3)
    tiers, sides = (6, 6) if far else (12, 9)
    for i in range(tiers):
        t = i / tiers
        reach = radius * (1 - t) ** 0.82 * r.uniform(0.93, 1.07) + 0.12
        top = min(foot + (h - foot) * (t + 1.75 / tiers * (1 - 0.35 * t)), h + 0.1)
        yield i, t, reach, top, foot + (h - foot) * t, [r.uniform(0.86, 1.12) for _ in range(sides)]


@asset('spruce', 'spruce_far')
def spruce(m, name):
    """Whorls of boughs like stacked skirts, narrow at the top, each over an opaque cone."""
    far = name == 'spruce_far'
    h, radius = 10.5, 2.25
    m.paint('Bark', '5c4636')
    m.tube((0, -0.3, 0), (0, h * 0.9, 0), 0.018 * h, 4 if far else 6, 0.004 * h)
    lo, hi = linear('2f4a26'), linear('64864a')
    m.paint('Foliage', '1f3018', tinted=True)
    m.tube((0, 0.9, 0), (0, h * 0.93, 0), radius * (0.62 if far else 0.36), 6, 0.03)
    whorls = list(boughs(far))
    for i, t, reach, top, bottom, wave in whorls:
        inner = 0.05 if i > len(whorls) - 3 else reach * 0.2
        light = [lo[q] + (hi[q] - lo[q]) * (0.15 + 0.75 * t) for q in range(3)]
        dark = [v * 0.72 for v in light]
        if not far:
            m.paint('Foliage', [v * 0.5 for v in light], tinted=True)
            m.tube((0, bottom + (top - bottom) * 0.3, 0), (0, top - 0.04, 0), reach * 0.64, 6, inner * 0.8)
        m.paint('Skirt', light, tinted=True)
        turn, sides = i * 0.7, len(wave)
        around = 3 if t < 0.35 else 2 if t < 0.75 else 1
        for k in range(sides):
            a, b = turn + k / sides * 2 * math.pi, turn + (k + 1) / sides * 2 * math.pi
            p, q = wave[k], wave[(k + 1) % sides]
            u0, u1 = k / sides * around, (k + 1) / sides * around
            na, nb = unit((math.cos(a), 0.75, math.sin(a))), unit((math.cos(b), 0.75, math.sin(b)))
            m.face([(math.cos(b) * reach * q, bottom - 0.12 * (q - 1) * h * 0.2, math.sin(b) * reach * q), (math.cos(a) * reach * p, bottom - 0.12 * (p - 1) * h * 0.2, math.sin(a) * reach * p),
                    (math.cos(a) * inner, top, math.sin(a) * inner), (math.cos(b) * inner, top, math.sin(b) * inner)],
                   [(u1, 0.98), (u0, 0.98), (u0, 0.02), (u1, 0.02)], [nb, na, na, nb], None, [light, light, dark, dark])


PINE = 11.0             # height


def pine_wood(m, far=False):
    m.paint('Bark', '7a5a44')
    m.tube((0, -0.3, 0), (0.12, PINE * 0.45, 0), 0.19, 5 if far else 7, 0.15)
    m.paint('Bark', 'a8714a')
    m.tube((0.12, PINE * 0.45, 0), (0, PINE * 0.93, 0.1), 0.15, 5 if far else 7, 0.05)


def pine_clouds(r):
    """Where the flat clouds of needles are, and how wide."""
    clouds = [(0, PINE * 0.93, 0, 1.15)]
    for k in range(8):
        t = (k + 0.5) / 8
        a, reach = k * 2.39996, 1.75 * math.sin(math.pi * (0.28 + 0.62 * t)) + 0.1
        clouds.append((math.cos(a) * reach, PINE * (0.5 + 0.36 * t) + r.uniform(-0.2, 0.2), math.sin(a) * reach, 1.25 - 0.2 * t))
    return clouds


@asset('pine', 'pine_far')
def pine(m, name):
    """Scots pine: a bare reddish trunk and flat clouds of needles."""
    far, r = name == 'pine_far', random.Random(12)
    pine_wood(m, far)
    lo, hi = linear('3a5630'), linear('7c9a56')

    def colour(y, up, shift):
        light = max(0, min(1, 0.35 + 0.35 * (y / PINE) + 0.3 * up + shift))
        return [lo[i] + (hi[i] - lo[i]) * light for i in range(3)]
    for cx, cy, cz, size in pine_clouds(r):
        if not far:
            bunch(m, r, (cx, cy, cz), size * 0.62, 0.14, lambda at, n: (unit((n[0], n[1] + 0.5, n[2])), colour(cy, n[1], -0.2)), 0.42)
        if not far and cy < PINE * 0.9:
            m.paint('Bark', '8f6444')
            m.tube((0.05, cy - 0.45, 0), (cx * 0.8, cy, cz * 0.8), 0.05, 4, 0.02)
        for k in range(2 if far else 5):
            a = k * 2.39996 + cx
            n = unit((math.cos(a) * 0.8, 0.5 + 0.5 * (k == 0), math.sin(a) * 0.8))
            at = (cx + math.cos(a) * size * 0.3 * (k > 0), cy + (0.18 if k == 0 else -0.05), cz + math.sin(a) * size * 0.3 * (k > 0))
            shift = r.uniform(-0.12, 0.12)
            flat = (math.cos(a), 0.75 if k else 2.5, math.sin(a))
            leaf_card(m, r, at, unit(flat), size * (1.15 if far else 0.95), 0.8, colour(cy, n[1], shift), 'PineTuft', far)


THUJA = {'thuja': (2.6, 0.46), 'thuja_big': (5.2, 0.86)}


@asset(*THUJA, *[k + '_far' for k in THUJA])
def thuja(m, name):
    """Clipped column of a thuja: a dark body in a skin of sprays."""
    far = name.endswith('_far')
    h, radius = THUJA[name[:-4] if far else name]
    simple = [(0.7, 0.0), (1.0, 0.3), (0.74, 0.7), (0.03, 1.0)]
    for (r0, y0), (r1, y1), c in zip(simple, simple[1:], ['2c4120', '415f31', '50723a']):
        m.paint('Foliage', c, tinted=True)
        m.tube((0, y0 * h, 0), (0, y1 * h, 0), radius * r0 * 0.88, 5 if far else 7, max(0.02, radius * r1 * 0.88))
    shape = simple if far else [(0.66, 0.0), (0.98, 0.16), (1.0, 0.38), (0.78, 0.66), (0.42, 0.87), (0.03, 1.0)]
    lo, hi = linear('46652f'), linear('7f9f50')
    sides = 7 if far else 10
    m.paint('Thicket', '5a7c3c', tinted=True)
    lap = 2 * math.pi * radius / 0.9
    for (r0, y0), (r1, y1) in zip(shape, shape[1:]):
        c0, c1 = ([lo[q] + (hi[q] - lo[q]) * y for q in range(3)] for y in (y0, y1))
        for k in range(sides):
            a, b = k / sides * 2 * math.pi, (k + 1) / sides * 2 * math.pi
            na, nb = unit((math.cos(a), 0.4, math.sin(a))), unit((math.cos(b), 0.4, math.sin(b)))
            at = lambda ang, rr, y: (math.cos(ang) * rr * radius, y * h, math.sin(ang) * rr * radius)
            u0, u1 = k / sides * lap, (k + 1) / sides * lap
            m.face([at(b, r0, y0), at(a, r0, y0), at(a, r1, y1 + (0.02 if r1 < 0.1 else 0)), at(b, r1, y1 + (0.02 if r1 < 0.1 else 0))],
                   [(u1, -y0 * h / 0.9), (u0, -y0 * h / 0.9), (u0, -y1 * h / 0.9), (u1, -y1 * h / 0.9)], [nb, na, na, nb], None, [c0, c0, c1, c1])


@asset()
def tuft(m):
    """Uncut grass of verges and meadows: small fans of blades that lean apart."""
    for k, (a, off, s) in enumerate(((0.3, 0.04, 1.0), (1.5, 0.2, 0.8), (2.8, 0.23, 0.92), (4.1, 0.2, 0.75), (5.3, 0.25, 0.86))):
        m.paint('GrassTuft', '789444' if k % 2 else '6b8a3c', tinted=True)
        cx, cz = math.cos(a), math.sin(a)
        rx, rz = math.cos(a + 1.1) * 0.27 * s, math.sin(a + 1.1) * 0.27 * s
        low, high = (-0.03, off), (0.46 * s, off + 0.13)
        u = 0.02 + 0.48 * (k % 2)
        m.face([(cx * d + rx * e, y, cz * d + rz * e) for (y, d), e in ((low, -1), (low, 1), (high, 1), (high, -1))],
               [(u, 0.98), (u + 0.48, 0.98), (u + 0.48, 0.02), (u, 0.02)], [(0, 1, 0)] * 4)


@asset()
def litter(m):
    """Fallen leaves, flat on the ground."""
    m.paint('Litter', 'b98a3e', tinted=True)
    m.card((0, 0.03, 0), (1.5, 0, 0), (0, 0, -1.5), (0, 1, 0))


@asset()
def corn(m):
    for z, shift in ((-0.38, 0.0), (0.38, 0.4)):
        m.paint('Corn', '8e9a50', tinted=True)
        m.face([(-1.3, -0.05, z), (1.3, -0.05, z), (1.3, 2.1, z), (-1.3, 2.1, z)], [(shift, 1), (shift + 1.1, 1), (shift + 1.1, 0.02), (shift, 0.02)], [(0, 0.8, 0.6)] * 4)


@asset(*[k + '_far' for k in ('picket_wood', 'picket_metal', 'slats', 'security')])
def front_only(m, name):
    """Fences further off keep only the faces that look at the street or away from it."""
    m.copy(build(name[:-4]), lambda n: abs(n[2]) > 0.6)


@asset('picket_wood_afar', 'picket_metal_afar')
def few_pickets(m, name):
    """At the end of a street a few broad pickets pass for the many narrow ones."""
    wood = name == 'picket_wood_afar'
    x, h = panel(name[:-5])
    foot, broad = (0.1, 0.17) if wood else (0.28, 0.115)
    m.paint('Boards' if wood else 'Plain', 'ffffff', tinted=True)
    for k in range(5):
        c = -x + (k + 0.5) * 2 * x / 5
        m.box(c - broad, foot, 0.0, c + broad, h, 0.03, 'lrud')
    m.box(-x, 0.36, -0.02, x, 0.42, 0.0, 'lrud')
    if wood:
        m.paint('Brick', '9c5640')
        m.box(-x - 0.14, -0.3, -0.14, -x + 0.14, h, 0.14, 'd')
    else:
        m.paint('Concrete', 'aba79f')
        m.box(-x, -0.3, -0.09, x, 0.22, 0.09, 'dlr')


__all__ = ['ASSETS', 'OPENINGS', 'PANELS', 'REVEAL', 'build', 'stone_shelter', 'CONCRETE', 'DARK']
