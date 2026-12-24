"""ul. Okrzei 35: a house of the 1970s with a flat roof, two balconies over its garage and an old garden at the corner of ul. Podleska.

Measured in Street View (September 2026) and in the state aerial photo. Its side to the north-east cannot be seen from any
street, so the openings there and the side entrance are a guess.

Places are given as (e, f): metres to the right of the corner where both parts of the front meet, as one sees them from the
street, and metres in front of the right part. Heights count from the ground floor, which lies one storey above the garage.
"""
import math
import random


from garden import Axes
from houses import look, nearest_wall
from mesh import mix
from openings import CURTAIN_LEFT, CURTAIN_RIGHT, DARK, DEEP, NET, Pierced

TURN = math.radians(50.96)
AXES = Axes((470.8, 93.4), (math.cos(TURN), math.sin(TURN)), (-math.sin(TURN), math.cos(TURN)))
world, area = AXES.world, AXES.area
LEVEL = 41.30
FRONT, BACK = 0.0, -9.5          # the right part of the front, and the rear
LEFT, RIGHT, RECESS = -4.65, 4.62, -1.2

WHITE, BROWN, RED, PLINTH = 'Plain:f5efec', 'Plaster:b99479', 'Plaster:cf7a63', 'Plaster:cb9080'
FRAME, SASH, SILL, JAMB = 'dfe2e2', 'f3f4f3', '4b3a34', 'Plain:a8705c'
SHEET, CAP = '5a463f', '66463c'          # the dark metal at the edge of the roof, and on top of the front
BLINDS = 'd3dade'


def side(h, e, f):
    """The wall of a house that is closest to a place."""
    return nearest_wall(h, *world(e, f))


def stand(h):
    """Everything that follows is given as (e, height, f)."""
    x, z = world(0, 0)
    return h.m.place(x, LEVEL, z, AXES.facing)


# -- walls ------------------------------------------------------------------------------------------------

def front(h):
    """The right part of the front: white, with red-brown reveals and foot."""
    m, w, y, low = h.m, side(h, 2.3, FRONT), LEVEL, h.low - 0.3
    wall = Pierced(m, w, WHITE, 0.16, FRAME, SILL, SASH, JAMB)
    wall.window(0.61, y + 3.82, 2.78, y + 5.16, [(0.64, NET), (1.0, CURTAIN_RIGHT)])
    wall.window(0.61, y + 1.03, 2.78, y + 2.33, [(0.64, DARK), (1.0, CURTAIN_RIGHT)], blinds=[(0, 0.52, BLINDS), (1, 0.3, BLINDS)])
    wall.build(y, y + 6.22, dark=0.97)
    m.paint(*look(PLINTH))
    w.plate(m, 0, low, w.length, y, 0, [0.8, 0.8, 1, 1])
    m.paint('Plain', '6b4a42')
    w.block(m, 0, y - 0.03, w.length, y + 0.008, 0, 0.03, 'bl')


def fin(h):
    """The slab between both parts of the front, taller and further forward than either of them."""
    m, low = stand(h), h.low - 0.3 - LEVEL
    m.paint(*look(WHITE))
    m.box(-0.41, low, RECESS, 0.0, 6.24, 1.04, 'dublr', [0.92, 1.0])
    m.paint(*look(RED))
    m.box(-0.41, low, RECESS, 0.0, 6.24, 1.04, 'dubfr', [0.84, 1.0])
    m.box(-0.41, low, FRONT, 0.0, 6.24, 1.04, 'dubfl', [0.84, 1.0])
    m.paint('Plain', CAP)
    m.box(-0.45, 6.24, RECESS - 0.42, 0.04, 6.30, 1.08, '')
    m.place()


def rooms(h):
    """The left part stands back behind the balconies: hardly any wall, but doors, wide panes and white panels. Below it is the garage."""
    m, w, y, low = h.m, side(h, -2.3, RECESS), LEVEL, h.low - 0.3
    s = lambda e: e - LEFT
    end = s(-0.41)
    wall = Pierced(m, w, WHITE, 0.12, FRAME, None, SASH, JAMB)
    upper, lower, garage = (s(-3.84), y + 2.98, s(-0.48), y + 5.2), (s(-2.86), y, s(-0.48), y + 2.3), (s(-3.69), low, s(-0.87), y - 0.45)
    wall.build(y + 2.98, y + 6.22, end=end, skip=[upper])
    for text, y0, y1, hole in (('Plaster:c0977f', y - 0.1, y + 2.4, lower), (RED, y + 2.4, y + 2.98, None), (RED, low, y - 0.1, garage)):
        part = Pierced(m, w, text, 0.12)
        part.build(y0, y1, end=end, skip=[hole] if hole else [], dark=0.92)
    # The glazing stands 10 cm back. (from e, to e, foot, top, wide pane, what is behind it, how much of it a shutter covers)
    deep = -0.1
    m.paint(*look(JAMB))
    for (s0, y0, s1, y1) in (upper, lower):
        wall.reveal(s0, y0, s1, y1, -deep, False)
    for e0, e1, y0, y1, behind, shut in ((-3.76, -2.80, 3.0, 5.1, DEEP, 0.55), (-2.66, -0.99, 3.76, 5.1, ((0.12, 'a9b3b6'), (0.9, '8fa0a9'), (1.0, 'a9b3b6')), 0),
                                         (-2.8, -2.33, 0.05, 2.18, DARK, 0), (-2.22, -1.0, 0.86, 2.18, ((0.5, '39444b'), (0.72, '8a9498'), (1.0, '4a565d')), 0)):
        wall.ring(s(e0), y + y0, s(e1), y + y1, 0.075, deep, 0.05, SASH)
        wall.glass(s(e0) + 0.075, y + y0 + 0.075, s(e1) - 0.075, y + y1 - 0.075, deep - 0.05, behind)
        if shut:
            m.paint('Plain', '8d8780')
            w.plate(m, s(e0) + 0.05, y + y1 - shut, s(e1) - 0.05, y + y1, deep + 0.02, [0.8, 0.8, 1, 1])
            with m.seen('near'):
                m.paint('Plain', '6d6862')
                for k in range(1, round(shut / 0.055)):
                    w.plate(m, s(e0) + 0.05, y + y1 - k * 0.055 - 0.006, s(e1) - 0.05, y + y1 - k * 0.055 + 0.006, deep + 0.023)
    m.paint('Plain', 'eef0ef')          # white panels below and beside the panes
    for e0, e1, y0, y1 in ((-2.66, -0.99, 2.98, 3.76), (-0.99, -0.48, 2.98, 5.2), (-2.33, -1.0, 0.0, 0.86), (-1.0, -0.48, 0.0, 2.3), (-2.33, -2.22, 0.86, 2.3), (-2.66, -0.99, 5.1, 5.2), (-2.86, -1.0, 2.18, 2.3)):
        w.plate(m, s(e0), y + y0, s(e1), y + y1, deep - 0.004, [0.93, 0.93, 1, 1])
    m.paint('Plain', 'a0705c')
    for e0, e1, y0, y1 in ((-3.84, -3.76, 2.98, 5.2), (-2.80, -2.66, 2.98, 5.2), (-2.86, -2.8, 0.0, 2.3)):
        w.block(m, s(e0), y + y0, s(e1), y + y1, deep - 0.01, 0.0, 'bdu')
    for e0, e1, y0, y1, colour in ((-3.84, -0.41, 5.16, 5.34, 'a4a9aa'), (-3.84, -0.41, 5.12, 5.16, '3b3634'), (-2.95, -0.41, 2.28, 2.47, '5b646b'), (-2.95, -0.41, 2.24, 2.28, '2f2c2c')):          # boxes of the roller shutters
        m.paint('Plain', colour)
        w.block(m, s(e0), y + y0, s(e1), y + y1, -0.1, 0.09, 'b')
    s0, _, s1, top = garage
    m.paint(*look(RED))
    wall.reveal(s0, y - 2.6, s1, top, 0.14, False)
    m.paint('Plain', '4a3833')
    w.plate(m, s0, y - 2.6, s1, top, -0.14, [1.15, 1.15, 0.8, 0.8])
    with m.seen('near'):
        m.paint('Plain', '2f2320')
        for k in range(1, 25):
            w.plate(m, s0, top - k * 0.085 - 0.009, s1, top - k * 0.085 + 0.009, -0.137)


def north_west(h):
    """The side to ul. Podleska: plain brown, streaked by the rain, with one window to a storey."""
    m, w, y, rng = h.m, side(h, LEFT, -5), LEVEL, random.Random('streaks')
    wall = Pierced(m, w, BROWN, 0.15, FRAME, SILL, SASH, 'Plaster:94705c')
    wall.window(1.45, y + 3.87, 3.6, y + 5.23, [(0.32, NET), (1.0, NET)], blinds=[(0, 1.0, BLINDS), (1, 1.0, BLINDS)])
    wall.window(1.45, y + 1.0, 3.6, y + 2.35, [(0.32, DARK), (1.0, DEEP)])
    wall.build(h.low - 0.3, y + 6.0)
    with m.seen('mid'):
        for k in range(90):
            s, top, long = rng.uniform(3.7, w.length - 0.06), y + rng.uniform(2.6, 5.7), rng.uniform(0.7, 2.8)
            wide = rng.uniform(0.012, 0.045)
            m.paint('Plaster', mix('b99479', '8c6b57', rng.uniform(0.08, 0.34)))
            w.plate(m, s, max(y - 1.0, top - long), s + wide, top, 0.004)
        m.paint('Plain', '2f2a29')
        cable = [(3.2, 3.2), (4.2, 2.72), (5.0, 2.36), (5.22, 2.29), (6.4, 2.22), (7.7, 2.17), (8.25, 2.3)]
        for (s0, y0), (s1, y1) in zip(cable, cable[1:]):
            m.tube(w.at(s0, y + y0, 0.02), w.at(s1, y + y1, 0.02), 0.008, 3)
        m.tube(w.at(5.02, y + 2.36, 0.02), w.at(5.3, y + 2.29, 0.02), 0.022, 4)
        w.block(m, 0.02, y + 4.72, 0.1, y + 4.78, 0.0, 0.55, 'b')          # the bracket of the power line
        for out in (0.2, 0.36, 0.52):
            m.tube(w.at(0.06, y + 4.78, out), w.at(0.06, y + 4.9, out), 0.025, 5, cap=True)
        m.paint('Plain', SHEET)
        m.tube(w.at(0.42, y + 5.7, 0.09), w.at(0.42, h.low - 0.2, 0.09), 0.05, 6)


def south_east(h):
    """The side to number 37, with the entrance at its far end."""
    m, w, y, low = h.m, side(h, RIGHT, -5), LEVEL, h.low - 0.3
    wall = Pierced(m, w, BROWN, 0.17, FRAME, SILL, SASH, 'Plaster:8f6b57')
    for low_, high, behind in ((3.9, 5.13, DEEP), (1.2, 2.4, NET)):
        wall.window(3.42, y + low_, 4.62, y + high, [(1.0, behind)], blinds=[(0, 0.6, '8f9698')])
    for foot, sill, top in ((3.88, 4.5, 5.13), (1.2, 1.75, 2.43)):          # two narrow windows in one shallow recess
        wall.hole(5.7, y + foot, 6.85, y + top, 0.09)
    door = (7.6, low, 8.6, y - 0.1)
    wall.build(low, y + 6.0, skip=[door])
    for foot, sill, top in ((3.88, 4.5, 5.13), (1.2, 1.75, 2.43)):
        back = Pierced(m, w, 'Plaster:9b7a65', 0.12, FRAME, SILL, SASH)
        panes = [(5.75, 6.17), (6.36, 6.80)]
        for s0, s1 in panes:
            back.hole(s0, y + sill, s1, y + top - 0.03, 0.2, False)
        plates = [(5.7, foot, 6.85, sill), (6.17, sill, 6.36, top), (5.7, sill, 5.75, top), (6.8, sill, 6.85, top), (5.75, top - 0.03, 6.8, top)]
        m.paint(*look('Plaster:9b7a65'))
        for s0, y0, s1, y1 in plates:
            w.plate(m, s0, y + y0, s1, y + y1, -0.09)
        for s0, s1 in panes:
            back.reveal(s0, y + sill, s1, y + top - 0.03, 0.2, False, -0.09)
            back.ring(s0, y + sill, s1, y + top - 0.03, 0.055, -0.2, 0.04, SASH)
            back.glass(s0 + 0.055, y + sill + 0.055, s1 - 0.055, y + top - 0.085, -0.24, DARK)
            m.paint('Plain', SILL)
            w.block(m, s0 - 0.05, y + sill - 0.04, s1 + 0.05, y + sill, -0.2, 0.0, 'b')
    s0, _, s1, top = door
    m.paint(*look(JAMB))
    wall.reveal(s0, y - 2.3, s1, top, 0.2, True)
    m.paint('Boards', '5a3d31')
    w.plate(m, s0, y - 2.3, s1, top, -0.2, [0.9, 0.9, 1, 1])
    m.paint('Pane', '3a454c')
    w.plate(m, s0 + 0.32, y - 1.3, s1 - 0.32, y - 0.35, -0.19)
    m.paint('Plain', SHEET)
    w.block(m, s0 - 0.35, y + 0.02, s1 + 0.35, y + 0.14, 0, 0.95, 'b')
    m.paint('Plain', 'a5634a')          # the downpipe beside the front
    m.tube(w.at(0.25, y + 5.62, 0.08), w.at(0.25, low, 0.08), 0.05, 6)
    m.tube(w.at(0.25, y + 5.82, 0.2), w.at(0.25, y + 5.6, 0.08), 0.05, 6)
    with m.seen('near'):
        for up in (4.4, 2.2, 0.2):
            m.tube(w.at(0.25, y + up, 0.08), w.at(0.25, y + up + 0.04, 0.08), 0.062, 6)


def rear(h):
    m, w, y = h.m, side(h, 0, BACK), LEVEL
    wall = Pierced(m, w, BROWN, 0.15, FRAME, SILL, SASH, 'Plaster:8f6b57')
    wall.window(1.3, y + 3.87, 3.3, y + 5.2, [(0.5, NET), (1.0, CURTAIN_RIGHT)])
    wall.window(6.2, y + 3.87, 8.2, y + 5.2, [(0.5, CURTAIN_LEFT), (1.0, NET)])
    wall.window(6.9, y + 1.15, 8.5, y + 2.35, [(0.5, DARK), (1.0, DARK)])
    wall.build(h.low - 0.3, y + 6.22)


# -- balconies --------------------------------------------------------------------------------------------

def railing(m, heights, e0, e1, f, left):
    """Four boards across, on thin posts behind them, with a wire on top. At their left end they turn back to the wall."""
    rng = random.Random(f'railing{f}')
    top = heights[-1][1]
    for y0, y1 in heights:
        m.paint('Plain', mix('b09a88', '8a7565', rng.random()))
        lean = rng.uniform(-0.012, 0.012)
        m.box(e0, y0, f - 0.018, e1, y1, f + 0.018, '', [0.86, 1.06])
        m.box(left - 0.018, y0 + lean, RECESS, left + 0.018, y1 + lean, f, 'bf', [0.86, 1.06])
    with m.seen('mid'):
        m.paint('Plain', '5d5854')
        for k in range(4):
            e = e0 + 0.05 + (e1 - e0 - 0.1) * k / 3
            m.tube((e, heights[0][0] - 0.16, f - 0.04), (e, top + 0.1, f - 0.04), 0.02, 4)
        m.tube((left, heights[0][0] - 0.16, RECESS + 0.08), (left, top + 0.1, RECESS + 0.08), 0.02, 4)
        for p, q in (((e0, f - 0.04), (e1, f - 0.04)), ((left, f - 0.04), (left, RECESS))):
            m.tube((p[0], top + 0.08, p[1]), (q[0], top + 0.08, q[1]), 0.009, 3)


def balconies(h):
    m = stand(h)
    # The upper one: a white edge with a strip of dark metal on it, red-brown underneath.
    m.paint(*look(WHITE))
    m.box(LEFT, 2.80, RECESS, -0.41, 2.98, -0.29, 'dbru')
    m.paint('Plain', '3a302d')
    m.box(LEFT - 0.01, 2.98, RECESS, -0.41, 3.02, -0.27, 'dbr')
    m.paint(*look(RED))
    m.towards([(LEFT, 2.80, RECESS), (-0.41, 2.80, RECESS), (-0.41, 2.80, -0.29), (LEFT, 2.80, -0.29)], (0, -1, 0), None, [0.62, 0.62, 0.85, 0.85], (*AXES.out[:1], 0, AXES.out[1]))
    railing(m, ((3.11, 3.25), (3.33, 3.50), (3.59, 3.74), (3.85, 4.00)), LEFT - 0.02, -0.47, -0.42, LEFT)
    # The lower one reaches further out and past the corner of the house. Its edge is laid with red-brown slabs.
    wide = -5.3
    m.paint('Slabs', 'b9b1aa')
    m.towards([(wide, 0.02, RECESS), (-0.41, 0.02, RECESS), (-0.41, 0.02, 1.0), (wide, 0.02, 1.0)], (0, 1, 0))
    m.paint('Plain', '6a4e46')
    m.towards([(wide, -0.25, RECESS), (-0.41, -0.25, RECESS), (-0.41, -0.25, 1.0), (wide, -0.25, 1.0)], (0, -1, 0), None, [0.6, 0.6, 0.9, 0.9])
    m.paint('Plain', 'd8c8bc')
    m.box(wide, -0.25, RECESS, -0.41, 0.02, 1.0, 'dur')
    m.paint('Plaster', 'b98573')
    blocks = 8
    for k in range(blocks):
        e0, e1 = wide + (-0.41 - wide) * k / blocks, wide + (-0.41 - wide) * (k + 1) / blocks
        m.box(e0 + 0.012, -0.235, 0.9, e1 - 0.012, 0.0, 1.012, 'dblru')
    for k in range(3):
        f0, f1 = RECESS + 2.2 * k / 3, RECESS + 2.2 * (k + 1) / 3
        m.towards([(wide - 0.012, -0.235, f0 + 0.012), (wide - 0.012, -0.235, f1 - 0.012), (wide - 0.012, 0.0, f1 - 0.012), (wide - 0.012, 0.0, f0 + 0.012)], (-1, 0, 0))
    railing(m, ((0.11, 0.24), (0.36, 0.49), (0.61, 0.76), (0.86, 0.98)), wide, -0.47, 0.9, wide + 0.05)
    with m.seen('near'):
        m.paint('Plain', 'e9ecec')          # a small lamp over the garage
        m.box(-1.68, -0.21, 1.0, -1.54, -0.07, 1.07, 'b')
        for e in (-1.95, -1.32):          # two fans of orange wood lean against the pane
            for k in range(6):
                t = k / 5 - 0.5
                m.paint('Plain', mix('c8683a', 'a9522e', (k % 3) / 2))
                m.beam((e + t * 0.34, 0.04, RECESS + 0.2), (e + t * 0.62, 1.62 + 0.05 * math.sin(k * 2.1), RECESS + 0.12), 0.04, 0.012)
            m.paint('Plain', '9c4c2b')
            for y, half in ((0.5, 0.2), (0.95, 0.25), (1.4, 0.3)):
                m.beam((e - half, y, RECESS + 0.17), (e + half, y, RECESS + 0.17), 0.012, 0.035)
    piers(m, h)
    m.place()


def piers(m, h):
    """Two piers carry the lower balcony; their courses are pale and red-brown by turns."""
    low, k = -0.25, 0
    foot = h.low - 0.3 - LEVEL
    for e0, e1 in ((-0.86, -0.34), (-5.25, -4.75)):
        y, k = low, 0
        while y > foot:
            out = 0.0 if k % 2 else 0.018
            m.paint('Plaster', 'a9725f' if k % 2 else 'd9c6b6')
            m.box(e0 - out, max(foot, y - 0.2), 0.46 - out, e1 + out, y, 0.96 + out, 'du' if k % 2 else '', [0.9, 1.0])
            y, k = y - 0.2, k + 1


# -- roof -------------------------------------------------------------------------------------------------

def roof(h):
    """Low walls along the front and the rear, dark metal along both sides, and what stands on the felt."""
    m = stand(h)
    for e0, e1, f0, f1 in ((0.0, RIGHT, FRONT - 0.38, FRONT), (LEFT, -0.41, RECESS - 0.38, RECESS), (LEFT, RIGHT, BACK, BACK + 0.38)):
        m.paint('Plain', SHEET)
        m.box(e0, 5.9, f0, e1, 6.22, f1, 'duf' if f1 > -5 else 'dub')
        m.paint('Plain', CAP)
        m.box(e0 - 0.02, 6.22, f0 - 0.03, e1 + 0.02, 6.265, f1 + 0.03, '')
    for e, out, f1 in ((LEFT, -1, RECESS), (RIGHT, 1, FRONT)):          # the edge, and the gutter under it
        a, b = sorted((e, e + out * 0.18))
        m.paint('Plain', SHEET)
        m.box(a, 5.77, BACK, b, 6.02, f1, '', [0.9, 1.05])
        m.paint('Plain', '4d3c36')
        m.tube((e + out * 0.11, 5.74, BACK + 0.02), (e + out * 0.11, 5.74, f1 - 0.02), 0.06, 6)
    with m.seen('mid'):
        for e, f, wide, deep, high, cap in ((-0.6, -5.6, 0.22, 0.22, 6.95, None), (1.4, -5.5, 0.36, 0.26, 7.84, 'c9c6bd')):
            m.paint('Brick', 'b0705c')
            m.box(e - wide, 5.95, f - deep, e + wide, high, f + deep, 'd')
            if cap:
                m.paint('Concrete', cap)
                m.box(e - wide - 0.05, high, f - deep - 0.05, e + wide + 0.05, high + 0.08, f + deep + 0.05, '')
                m.paint('Plain', 'c9cdcf')
                m.tube((e, high, f), (e, high + 0.42, f), 0.075, 8)
                m.tube((e, high + 0.42, f), (e, high + 0.5, f), 0.12, 8, 0.05, cap=True)
            else:
                m.paint('Plain', '2a2322')
                m.face([(e + math.cos(a) * 0.11, high + 0.004, f - math.sin(a) * 0.11) for a in (k * math.pi / 4 for k in range(8))])
        # The dish looks south.
        c, r, n = (2.24, 7.12, -4.9), 0.44, (AXES.along[1] * 0.92, 0.38, AXES.out[1] * 0.92)
        n = tuple(v / math.sqrt(sum(q * q for q in n)) for v in n)
        u = (n[2] / math.hypot(n[0], n[2]), 0.0, -n[0] / math.hypot(n[0], n[2]))
        v = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0])
        m.paint('Plain', 'e6e8e8')
        rim = [tuple(c[i] + (u[i] * math.cos(a) + v[i] * math.sin(a)) * r for i in range(3)) for a in (k * math.pi / 6 for k in range(12))]
        bowl = tuple(c[i] - n[i] * 0.09 for i in range(3))
        for p, q in zip(rim, rim[1:] + rim[:1]):
            m.towards([p, q, bowl], n, None, [1.0, 1.0, 0.88])
            m.towards([p, q, bowl], tuple(-k for k in n), None, [0.75, 0.75, 0.7])
        m.paint('Plain', '6f7577')
        m.tube((2.24, 5.98, -5.06), (2.24, 7.1, -5.04), 0.03, 5)
        m.tube(bowl, tuple(c[i] + n[i] * 0.4 - v[i] * 0.12 for i in range(3)), 0.012, 3)
        # A curved lid of dark metal over a flue.
        m.paint('Plain', '2e2d2f')
        arch = [(2.2 + 0.76 * k / 6, 7.02 + 0.17 * math.sin(math.pi * k / 6)) for k in range(7)]
        for (e0, y0), (e1, y1) in zip(arch, arch[1:]):
            m.towards([(e0, y0, -5.75), (e1, y1, -5.75), (e1, y1, -5.2), (e0, y0, -5.2)], (0, 1, 0))
            m.towards([(e0, y0 - 0.02, -5.75), (e1, y1 - 0.02, -5.75), (e1, y1 - 0.02, -5.2), (e0, y0 - 0.02, -5.2)], (0, -1, 0))
        m.paint('Brick', 'a56a56')
        m.box(2.32, 5.95, -5.7, 2.84, 6.8, -5.25, 'd')
        m.paint('Plain', '3c3a3b')
        for e, f in ((2.34, -5.68), (2.82, -5.68), (2.34, -5.27), (2.82, -5.27)):
            m.tube((e, 6.8, f), (e, 7.06, f), 0.014, 3)
        # The mast with its two aerials
        m.paint('Plain', 'b9bdbe')
        m.tube((-0.86, 5.98, -5.6), (-0.86, 9.2, -5.6), 0.02, 5)
        for y, long, count, half in ((8.35, 1.3, 9, 0.2), (7.75, 0.8, 4, 0.36)):
            m.tube((-0.86 - long * 0.25, y, -5.6), (-0.86 + long * 0.75, y, -5.6), 0.011, 3)
            for k in range(count):
                e, q = -0.86 + long * (k / (count - 1) - 0.25), half * (1.15 - 0.4 * k / count)
                m.tube((e, y, -5.6 - q), (e, y, -5.6 + q), 0.006, 3)
    m.place()


HOUSE = dict(name='Okrzei 35', level=LEVEL, floors=2, storey=2.73, knee=0.54, wall=WHITE, openings=lambda w: '', skip_walls=('front', 'back', 'left', 'right'), edge=SHEET, edge_height=0.0, over=0.0, roof_look='Felt:7f909b', hatch=False,
             chimneys=0, fence='none', sides='none', drive='none', path='none', border=0, plants='', canopy=None, extras=[front, fin, rooms, north_west, south_east, rear, balconies, roof])


# -- the annex behind the house ---------------------------------------------------------------------------

ANNEX_LEFT, ANNEX_RIGHT, ANNEX_END = -2.0, 2.8, -12.3


def annex(h):
    """Its flat roof ends in a low wall at the far end; beside it a sheet of white corrugated plastic covers a store."""
    m = stand(h)
    m.paint('Plaster', 'b5614a')
    m.box(ANNEX_LEFT, 2.9, ANNEX_END, ANNEX_RIGHT, 3.24, ANNEX_END + 0.36, 'du')
    m.paint('Plain', SHEET)
    m.box(ANNEX_LEFT - 0.04, 3.24, ANNEX_END - 0.04, ANNEX_RIGHT + 0.04, 3.3, ANNEX_END + 0.4, '')
    m.tube((ANNEX_LEFT - 0.1, 2.86, BACK - 0.05), (ANNEX_LEFT - 0.1, 2.86, ANNEX_END + 0.4), 0.055, 6)
    m.tube((ANNEX_LEFT - 0.08, 2.85, ANNEX_END + 0.6), (ANNEX_LEFT - 0.08, h.low - 0.2 - LEVEL, ANNEX_END + 0.6), 0.045, 6)
    low = h.low - 0.3 - LEVEL
    m.paint('Boards', '5b5450')
    m.box(-4.55, low, ANNEX_END + 0.05, ANNEX_LEFT, 0.62, BACK - 0.25, 'dur')
    m.paint('Corrugated', 'e3e6e4')
    m.towards([(-4.72, 0.68, ANNEX_END - 0.1), (ANNEX_LEFT, 0.84, ANNEX_END - 0.1), (ANNEX_LEFT, 0.84, BACK - 0.05), (-4.72, 0.68, BACK - 0.05)], (0, 1, 0))
    m.paint('Plain', 'c4c8c6')
    m.box(-4.72, 0.6, ANNEX_END - 0.1, -4.69, 0.68, BACK - 0.05, 'ur')
    m.place()


ANNEX = dict(name='Okrzei 35 annex', level=LEVEL, floors=1, storey=2.8, knee=0.1, wall='Plaster:b5614a', plinth_look='Plaster:a85a46', front='', side='', back='', edge=SHEET, edge_height=0.1, over=0.08, roof_look='Felt:5f6163', hatch=False,
             chimneys=0, plot=False, canopy=None, extras=[annex])

HOUSES = [
    dict(id='okrzei-35', floors=2, cls='house', poly=[world(*p) for p in ((RIGHT, FRONT), (0, FRONT), (0, RECESS), (LEFT, RECESS), (LEFT, BACK), (RIGHT, BACK))]),
    dict(id='okrzei-35-annex', floors=1, cls='house', poly=[world(*p) for p in ((ANNEX_LEFT, BACK - 0.02), (ANNEX_RIGHT, BACK - 0.02), (ANNEX_RIGHT, ANNEX_END), (ANNEX_LEFT, ANNEX_END))]),
]
