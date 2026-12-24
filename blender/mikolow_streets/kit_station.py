"""What stands around the railway and the bus station of Mikołów, modelled like the parts in kit.py.

Shapes and colours were noted down in Street View and on the aerial photographs of geoportal.gov.pl
(December 2026). Everything looks south (+z); a shelter's open side is its front.
"""
import math
import random

import letters
from kit import ROUND, SQUARE, YIELD, back, body, hull, kit, plate, pole, sign_post, small, trunk, twigs
from mesh import linear, scale, unit

STEEL = '3b4149'          # the dark grey of everything the city put up around the bus station
SILVER = 'a9afb2'
WOOD = '94603f'
LEAVES = 'e6cc66'          # as light as any autumn leaf, so that `tone` can turn it into every other colour
SOUTH, EAST, UP = (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)


def bent(m, points, r, sides=5):
    """A round bar along a bent line."""
    for p, q in zip(points, points[1:]):
        m.tube(p, q, r, sides)


def both_sides(m, x0, y0, x1, y1, z, picture, rear=None):
    """The same picture on the front and the back of an upright board."""
    m.paint(picture)
    m.pane((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))
    m.paint(rear or picture)
    m.pane((x1, y0, -z), (x0, y0, -z), (x0, y1, -z), (x1, y1, -z))


# -- lamps -----------------------------------------------------------------------------------------

@kit
@pole(8.5, 0.09, 'Plain', STEEL)
def lamp_curved(m):
    """The lamps of the bus station: the pole bends over at the top and ends in a flat head (+z)."""
    m.paint('Plain', STEEL)
    m.tube((0, -0.2, 0), (0, 1.3, 0), 0.105, 6)
    m.tube((0, 1.3, 0), (0, 7.75, 0), 0.075, 6, 0.055)
    bent(m, [(0, 7.75, 0), (0, 8.2, 0.12), (0, 8.5, 0.42), (0, 8.62, 0.85), (0, 8.63, 1.45)], 0.05, 4)
    m.box(-0.15, 8.57, 1.4, 0.15, 8.67, 2.15, '')


@kit
@pole(8.3, 0.1, 'Plain', STEEL)
def lamp_twin(m):
    """The lamps along ul. Prusa, with a short arm to either side (+-z)."""
    m.paint('Plain', STEEL)
    m.tube((0, -0.2, 0), (0, 1.6, 0), 0.12, 6)
    m.tube((0, 1.6, 0), (0, 8.4, 0), 0.085, 6, 0.06)
    for s in (-1, 1):
        bent(m, [(0, 7.85, 0), (0, 8.2, 0.22 * s), (0, 8.36, 0.62 * s), (0, 8.42, 1.1 * s)], 0.045, 4)
        m.box(-0.14, 8.37, min(1.05 * s, 1.75 * s), 0.14, 8.47, max(1.05 * s, 1.75 * s), '')


# -- the bus station -------------------------------------------------------------------------------

@kit
def bus_shelter(m):
    """A shelter of the bus station, 9.8 m long. The flat roof with its solar panels bends down into a closed wall at the left end;
    the plate of the bus stop stands on the roof at the right end."""
    left, right, half, top = -4.9, 4.9, 1.1, 2.8
    outside = [(right, top), (left + 0.5, top), (left + 0.23, top - 0.08), (left + 0.07, top - 0.24), (left, top - 0.5), (left, -0.1)]
    inside = [(right, top - 0.24), (left + 0.55, top - 0.24), (left + 0.36, top - 0.33), (left + 0.27, top - 0.5), (left + 0.27, top - 0.55), (left + 0.27, -0.1)]
    m.paint('Plain', STEEL)
    for (ax, ay), (bx, by) in zip(outside, outside[1:]):
        m.towards([(ax, ay, half), (bx, by, half), (bx, by, -half), (ax, ay, -half)], (ax + bx if ay + by < 2 * top else 0, 1, 0))
    with m.seen('mid'):
        for (ax, ay), (bx, by) in zip(inside, inside[1:]):
            if (ax, ay) != (bx, by):
                m.towards([(ax, ay, half), (bx, by, half), (bx, by, -half), (ax, ay, -half)], (1, -1, 0), None, [0.75] * 4)
    for z in (half, -half):
        for a, b, c, d in zip(outside, outside[1:], inside[1:], inside):
            m.towards([(a[0], a[1], z), (b[0], b[1], z), (c[0], c[1], z), (d[0], d[1], z)], (0, 0, z))
    m.quad((right, top - 0.24, half), (right, top - 0.24, -half), (right, top, -half), (right, top, half))
    with m.seen('mid'):
        for x, z in ((-1.7, 1.02), (1.6, 1.02), (right - 0.06, 1.02), (right - 0.06, -1.02), (2.9, -1.02), (0.95, -1.02), (-2.85, -1.02)):
            m.box(x - 0.045, 0, z - 0.045, x + 0.045, top - 0.24, z + 0.045, 'ud')
        # Two rows of solar panels, a little raised.
        m.paint('Solar', '3a4a66')
        m.face([(left + 0.75, top + 0.07, 0.95), (right - 0.15, top + 0.07, 0.95), (right - 0.15, top + 0.07, -0.95), (left + 0.75, top + 0.07, -0.95)], [(0, 0), (0, 5), (1, 5), (1, 0)])
        m.paint('Plain', '8b9196')
        m.box(left + 0.75, top, -0.95, right - 0.15, top + 0.065, 0.95, 'du')
        # The back wall: clear glass, a white panel, a grey one.
        for x0, x1, colour in ((-0.95, 0.9, 'e6e9ea'), (-2.8, -1.0, 'aeb5ba')):
            m.paint('Plain', colour)
            m.box(x0, 0.12, -1.05, x1, top - 0.3, -0.99, '')
        for x0, x1 in ((-4.6, -2.9), (1.0, 2.85), (2.95, 4.8)):
            m.paint('Screen', 'd4dde0')
            m.pane((x0, 0.2, -1.02), (x1, 0.2, -1.02), (x1, top - 0.28, -1.02), (x0, top - 0.28, -1.02))
        m.paint('Screen', 'd4dde0')
        m.pane((right - 0.06, 0.2, 0.98), (right - 0.06, 0.2, -0.98), (right - 0.06, top - 0.28, -0.98), (right - 0.06, top - 0.28, 0.98))
        # The plate of the stop, seen from the road on both sides.
        m.paint('Plain', STEEL)
        m.box(4.0, top, -0.03, 4.6, top + 0.1, 0.03)
        for s in (-1, 1):
            for x0, y0, x1, y1, out, colour in ((3.98, 0.1, 4.62, 0.95, 0.035, 'f0f2f2'), (4.02, 0.68, 4.58, 0.91, 0.04, '1f55a5'), (4.12, 0.2, 4.48, 0.58, 0.04, '1f55a5'), (4.17, 0.36, 4.43, 0.53, 0.045, 'f0f2f2')):
                m.paint('Plain', colour)
                m.towards([(x0, top + y0, out * s), (x1, top + y0, out * s), (x1, top + y1, out * s), (x0, top + y1, out * s)], (0, 0, s))
    m.paint('CityLight')
    m.pane((left - 0.015, 0.45, -0.62), (left - 0.015, 0.45, 0.62), (left - 0.015, 2.2, 0.62), (left - 0.015, 2.2, -0.62))
    with m.seen('near'):
        m.paint('Timetable')
        m.pane((-0.55, 0.85, -0.98), (0.5, 0.85, -0.98), (0.5, 2.05, -0.98), (-0.55, 2.05, -0.98))
        for x0, x1 in ((-4.45, -3.0), (1.3, 4.5)):
            m.paint('Boards', WOOD)
            m.box(x0, 0.43, -0.85, x1, 0.49, -0.42)
            m.quad((x0, 0.62, -0.9), (x1, 0.62, -0.9), (x1, 0.95, -0.94), (x0, 0.95, -0.94))
            m.quad((x1, 0.62, -0.92), (x0, 0.62, -0.92), (x0, 0.95, -0.96), (x1, 0.95, -0.96))
            m.paint('Plain', STEEL)
            for x in (x0 + 0.2, x1 - 0.2):
                m.box(x - 0.03, 0, -0.82, x + 0.03, 0.43, -0.45, 'ud')


@kit
def departures(m):
    """A departure board on two posts with a poster case under it."""
    m.paint('Plain', STEEL)
    m.box(-0.72, -0.1, -0.07, -0.58, 3.42, 0.07, 'd')
    m.box(0.58, -0.1, -0.07, 0.72, 2.6, 0.07, 'd')
    m.box(-0.6, 2.4, -0.1, 0.78, 3.4, 0.1, '')
    m.box(-0.58, 0.4, -0.05, 0.58, 2.2, 0.05, '')
    both_sides(m, -0.56, 2.44, 0.74, 3.36, 0.105, 'Departures')
    with m.seen('mid'):
        both_sides(m, -0.5, 0.48, 0.5, 2.12, 0.056, 'Timetable', 'CityLight')


@kit
def ticket_machine(m):
    """A ticket machine under a small blue roof."""
    m.paint('Plain', 'e9edef')
    m.box(-0.45, 0, -0.35, 0.45, 1.95, 0.3, 'd', [0.85, 1])
    m.paint('Plain', '2468b0')
    m.box(-0.5, 0, -0.4, -0.42, 2.45, 0.34)
    m.box(0.42, 0, -0.4, 0.5, 2.45, 0.34)
    m.quad((-0.75, 2.4, 0.95), (0.75, 2.4, 0.95), (0.75, 2.62, -0.5), (-0.75, 2.62, -0.5))
    m.box(-0.75, 2.28, 0.93, 0.75, 2.42, 0.97, '')
    m.paint('Plain', 'dfe5e8')
    m.quad((-0.75, 2.52, -0.5), (0.75, 2.52, -0.5), (0.75, 2.3, 0.95), (-0.75, 2.3, 0.95), None, [0.8] * 4)
    with m.seen('near'):
        m.paint('Plain', '1d2a38')
        m.quad((-0.28, 1.2, 0.31), (0.28, 1.2, 0.31), (0.28, 1.6, 0.31), (-0.28, 1.6, 0.31))
        m.paint('Plain', '2468b0')
        m.quad((-0.36, 0.25, 0.31), (0.36, 0.25, 0.31), (0.36, 0.95, 0.31), (-0.36, 0.95, 0.31))
        m.paint('Plain', 'f0c62e')
        m.quad((-0.28, 1.7, 0.31), (0.28, 1.7, 0.31), (0.28, 1.82, 0.31), (-0.28, 1.82, 0.31))


@kit
def info_pylon(m):
    """A tall dark display with an arm for a camera."""
    m.paint('Plain', STEEL)
    m.box(-0.16, -0.1, -0.1, 0.16, 3.3, 0.1, 'd')
    m.box(-0.62, 2.45, 0.1, 0.62, 3.75, 0.26, '')
    m.tube((0.1, 3.2, 0), (1.05, 3.3, 0), 0.045, 4)
    m.paint('Departures')
    m.pane((-0.56, 2.52, 0.265), (0.56, 2.52, 0.265), (0.56, 3.68, 0.265), (-0.56, 3.68, 0.265))
    m.paint('Plain', 'e6e9ea')
    m.box(1.0, 3.2, -0.07, 1.3, 3.34, 0.07, '')


@kit
def planter(m):
    """A tall pot with grasses and flowers, narrow at its foot."""
    m.paint('Plain', '41464d')
    m.tube((0, 0, 0), (0, 1.1, 0), 0.27, 8, 0.43)
    m.tube((0, 1.1, 0), (0, 1.17, 0), 0.47, 8, 0.47, cap=True)
    with m.seen('mid'):
        hull(m, (0, 1.35, 0), (0.5, 0.42, 0.5), '7f9a3c', 81, 7, 3, 0.2, 0.55, 1.1)
        r = random.Random('planter')
        m.paint('GrassTuft', '9ab050')
        for k in range(3):
            a = k * 1.05 + 0.3
            c, s = math.cos(a) * 0.55, math.sin(a) * 0.55
            m.face([(-c * 0.7, 1.15, -s * 0.7), (c * 0.7, 1.15, s * 0.7), (c * 1.2, 2.2, s * 1.2), (-c * 1.2, 2.2, -s * 1.2)], [(0, 1), (1, 1), (1, 0), (0, 0)], [0.65, 0.65, 1.1, 1.1], [UP] * 4)
        for k in range(9):
            a = k * 2.4 + r.uniform(-0.3, 0.3)
            y = 0.95 + 0.62 * (k / 9)
            m.paint('Blossoms' if k % 3 else 'FruitLeaves', ('f6f4ea', 'f0c848', 'f4eef0')[k % 3] if k % 3 else 'b8cc50')
            p, n = (math.sin(a) * 0.52, y, math.cos(a) * 0.52), unit((math.sin(a), 0.3, math.cos(a)))
            m.card(p, (math.cos(a) * 0.3, 0, -math.sin(a) * 0.3), (0, 0.28, 0), n)


@kit
@small
def slat_bin(m):
    """A litter bin clad in upright brown slats."""
    m.paint('Slats', '7a5140', turn=True)
    m.box(-0.21, 0.05, -0.21, 0.21, 0.95, 0.21, 'ud')
    m.paint('Plain', '33302e')
    m.box(-0.23, 0.95, -0.23, 0.23, 1.0, 0.23, 'd')


@kit
@small
def seat(m):
    """A backless bench of dark wood between two steel frames."""
    m.paint('Boards', '6b4a3a')
    m.box(-0.95, 0.4, -0.22, 0.95, 0.47, 0.22)
    m.paint('Plain', STEEL)
    for x in (-0.95, 0.95):
        m.box(x - 0.035, 0, -0.24, x + 0.035, 0.475, 0.24)


@kit
def bike_shelter(m):
    """A small roof on five posts with glass around it and hoops to lock bicycles to. The open side is the front."""
    m.paint('Plain', STEEL)
    m.quad((-2.3, 2.42, 1.05), (2.3, 2.42, 1.05), (2.3, 2.2, -1.0), (-2.3, 2.2, -1.0))
    m.quad((-2.3, 2.08, -1.0), (2.3, 2.08, -1.0), (2.3, 2.3, 1.05), (-2.3, 2.3, 1.05), None, [0.7] * 4)
    m.box(-2.3, 2.3, 1.03, 2.3, 2.42, 1.07, 'ud')
    with m.seen('mid'):
        for x, z, top in ((-2.15, 0.9, 2.3), (2.15, 0.9, 2.3), (0, -0.85, 2.1), (-2.15, -0.85, 2.1), (2.15, -0.85, 2.1)):
            m.box(x - 0.04, 0, z - 0.04, x + 0.04, top, z + 0.04, 'ud')
        for s in (-1, 1):
            m.towards([(s * 2.3, 2.2, -1.0), (s * 2.3, 2.42, 1.05), (s * 2.3, 2.3, 1.05), (s * 2.3, 2.08, -1.0)], (s, 0, 0))
        m.paint('Screen', 'c8d8da')
        for x0, x1 in ((-2.1, -0.04), (0.04, 2.1)):
            m.pane((x0, 0.25, -0.85), (x1, 0.25, -0.85), (x1, 1.95, -0.85), (x0, 1.95, -0.85))
        for x in (-2.15, 2.15):
            m.pane((x, 0.25, -0.8), (x, 0.25, 0.85), (x, 2.05, 0.85), (x, 2.05, -0.8))
    with m.seen('near'):
        m.paint('Plain', '2a2d31')
        for x in (-1.4, -0.45, 0.5, 1.45):
            bent(m, [(x, 0, -0.45), (x, 0.72, -0.45), (x, 0.8, -0.35), (x, 0.8, 0.25), (x, 0.72, 0.35), (x, 0, 0.35)], 0.028, 4)


@kit
@small
def bike_hoop(m):
    with m.seen('near'):
        m.paint('Plain', '2a2d31')
        bent(m, [(-0.4, 0, 0), (-0.4, 0.75, 0), (-0.3, 0.83, 0), (0.3, 0.83, 0), (0.4, 0.75, 0), (0.4, 0, 0)], 0.03, 4)


@kit
@small
def hoop_barrier(m):
    """The black hoops that close off a parking bay."""
    m.paint('Plain', '232629')
    bent(m, [(-1.0, 0, 0), (-1.0, 0.85, 0), (-0.85, 1.02, 0), (0.85, 1.02, 0), (1.0, 0.85, 0), (1.0, 0, 0)], 0.04, 5)
    m.tube((-1.0, 0.45, 0), (1.0, 0.45, 0), 0.028, 4)


@kit
def info_board(m):
    """A large white board with notices, on two posts."""
    m.paint('Plain', '8f969a')
    for x in (-1.05, 1.05):
        m.box(x - 0.05, -0.1, -0.05, x + 0.05, 2.45, 0.05, 'd')
    m.paint('Plain', 'eceeee')
    m.box(-1.2, 0.8, -0.03, 1.2, 2.35, 0.03, '')
    with m.seen('near'):
        m.paint('Plain', '2a62a8')
        m.quad((-1.1, 2.08, 0.035), (1.1, 2.08, 0.035), (1.1, 2.27, 0.035), (-1.1, 2.27, 0.035))
        m.paint('Timetable')
        m.pane((-1.1, 0.9, 0.035), (0.2, 0.9, 0.035), (0.2, 2.0, 0.035), (-1.1, 2.0, 0.035))
        m.paint('Plain', 'c9d4c0')
        m.quad((0.3, 0.9, 0.035), (1.1, 0.9, 0.035), (1.1, 2.0, 0.035), (0.3, 2.0, 0.035))


@kit
@small
def cabinet(m):
    """A grey switch cabinet; the tint is its colour."""
    m.paint('Plain', 'ffffff', tint=True)
    m.box(-0.45, 0, -0.2, 0.45, 1.25, 0.2, 'd', [0.85, 1])
    m.box(-0.5, 1.25, -0.25, 0.5, 1.33, 0.25, 'd')
    with m.seen('near'):
        m.paint('Plain', '7d8488')
        m.quad((-0.008, 0.08, 0.205), (0.008, 0.08, 0.205), (0.008, 1.2, 0.205), (-0.008, 1.2, 0.205))


@kit
@small
def charger(m):
    """A charging post for two electric cars."""
    m.paint('Plain', 'eef0f0')
    m.box(-0.3, 0, -0.25, 0.3, 1.85, 0.25, 'd', [0.85, 1])
    m.paint('Plain', '3f9a55')
    m.box(-0.31, 1.45, -0.26, 0.31, 1.62, 0.26, 'du')
    m.paint('Plain', '20262b')
    for s in (-1, 1):
        m.towards([(-0.18, 1.05, 0.255 * s), (0.18, 1.05, 0.255 * s), (0.18, 1.38, 0.255 * s), (-0.18, 1.38, 0.255 * s)], (0, 0, s))
    for s in (-1, 1):
        bent(m, [(s * 0.31, 1.1, 0), (s * 0.42, 0.55, 0.05), (s * 0.34, 0.75, 0.1)], 0.025, 3)


@kit
def statue(m):
    """The steel figure beside the station lane: a standing woman with a raised arm on a low plinth."""
    m.paint('Concrete', 'aeaca5')
    m.box(-0.5, -0.1, -0.5, 0.5, 0.35, 0.5)
    m.paint('Plain', '8f979b')
    m.tube((0, 0.35, 0), (0, 1.25, 0), 0.34, 7, 0.17)
    m.tube((0, 1.25, 0), (0, 1.8, 0), 0.17, 7, 0.22)
    m.tube((0, 1.8, 0), (0, 1.92, 0), 0.22, 7, 0.07)
    m.tube((0, 1.92, 0), (0, 2.2, 0), 0.11, 6, 0.09, cap=True)
    m.tube((0.2, 1.76, 0), (0.55, 2.35, 0.1), 0.055, 5, 0.04)
    m.tube((-0.2, 1.76, 0), (-0.34, 1.2, 0.12), 0.055, 5, 0.04)


# -- signs -----------------------------------------------------------------------------------------

def taxi_plate(m, crossed):
    sign_post(m, 2.75)
    m.paint('Plain', 'eef0f0')
    m.box(-0.5, 2.36, -0.03, 0.5, 2.76, 0.03, '')
    for s in (-1, 1):
        m.paint('Plain', '2557a6')
        m.towards([(-0.475, 2.385, 0.034 * s), (0.475, 2.385, 0.034 * s), (0.475, 2.735, 0.034 * s), (-0.475, 2.735, 0.034 * s)], (0, 0, s))
        with m.seen('near'):
            m.paint('Plain', 'f4f5f5')
            letters.put(m, 'TAXI', 0.23, (0, 2.445, 0.038 * s), (s, 0, 0), UP, middle=True)
            if crossed:
                m.paint('Plain', 'c8342e')
                m.towards([(-0.46, 2.4, 0.042 * s), (-0.38, 2.4, 0.042 * s), (0.46, 2.72, 0.042 * s), (0.38, 2.72, 0.042 * s)], (0, 0, s))


@kit
@small
def sign_taxi(m):
    taxi_plate(m, False)


@kit
@small
def sign_taxi_end(m):
    taxi_plate(m, True)


@kit
@small
def sign_rondo(m):
    """Give way, and a roundabout: a yellow triangle above a blue disc with three arrows that chase each other."""
    sign_post(m, 3.2)
    back(m, 2.9, YIELD)
    plate(m, 2.9, YIELD, 'c22a2e')
    plate(m, 2.91, YIELD, 'f0c62e', 0.05, 0.72)
    back(m, 2.16, ROUND)
    plate(m, 2.16, ROUND, 'eef0ee')
    plate(m, 2.16, ROUND, '1f5fae', 0.05, 0.93)
    with m.seen('near'):
        m.paint('Plain', 'f4f4f0')
        at = lambda a, r: (math.cos(a) * r, 2.16 + math.sin(a) * r, 0.055)
        for k in range(3):
            a = [k * 2.0944 + 0.52 * j for j in range(4)]
            for a0, a1 in zip(a, a[1:3]):
                m.quad(at(a0, 0.13), at(a0, 0.2), at(a1, 0.2), at(a1, 0.13))
            m.face([at(a[2], 0.075), at(a[2], 0.255), at(a[3], 0.17)])


@kit
@small
def sign_no_entry(m):
    sign_post(m, 2.8)
    back(m, 2.42, ROUND)
    plate(m, 2.42, ROUND, 'c8242a')
    m.paint('Plain', 'f4f4f0')
    m.quad((-0.22, 2.36, 0.05), (0.22, 2.36, 0.05), (0.22, 2.48, 0.05), (-0.22, 2.48, 0.05))


@kit
@small
def sign_park_ride(m):
    """Park and ride: a wide blue plate."""
    sign_post(m, 3.0)
    m.paint('Plain', 'eef0ee')
    m.box(-0.52, 2.2, -0.03, 0.52, 3.0, 0.03, '')
    m.paint('Plain', '1f5fae')
    m.quad((-0.49, 2.23, 0.035), (0.49, 2.23, 0.035), (0.49, 2.97, 0.035), (-0.49, 2.97, 0.035))
    with m.seen('near'):
        m.paint('Plain', 'f4f4f0')
        letters.put(m, 'P+R', 0.4, (0, 2.42, 0.04), EAST, UP, middle=True)


@kit
@small
def chevrons(m):
    """A red and white board that points out a sharp bend."""
    m.paint('Plain', '9b9fa0')
    for x in (-0.95, 0.95):
        m.tube((x, -0.2, -0.03), (x, 1.5, -0.03), 0.035, 4)
    m.paint('Plain', 'eceeec')
    m.box(-1.2, 0.85, -0.02, 1.2, 1.45, 0.02, '')
    m.paint('Plain', 'c8342e')
    for k in range(4):
        x = -1.1 + k * 0.6
        m.face([(x, 0.87, 0.026), (x + 0.3, 0.87, 0.026), (x + 0.5, 1.15, 0.026), (x + 0.2, 1.15, 0.026)])
        m.face([(x + 0.2, 1.15, 0.026), (x + 0.5, 1.15, 0.026), (x + 0.3, 1.43, 0.026), (x, 1.43, 0.026)])


# -- the railway -----------------------------------------------------------------------------------

@kit
def platform_shelter(m):
    """A white shelter on a platform, 6 m long, closed on three sides under a sloping roof."""
    m.paint('Ribs', 'e4e6e4')
    m.box(-3.0, 0, -1.1, 3.0, 2.25, -1.02, 'du')
    for x in (-3.0, 2.93):
        m.box(x, 0, -1.02, x + 0.07, 2.25, 0.85, 'dub')
    m.paint('RoofSheet', 'd9dcdb')
    m.quad((-3.3, 2.72, 1.5), (3.3, 2.72, 1.5), (3.3, 2.28, -1.35), (-3.3, 2.28, -1.35))
    m.paint('Plain', 'b9bdbd')
    m.quad((-3.3, 2.18, -1.35), (3.3, 2.18, -1.35), (3.3, 2.62, 1.5), (-3.3, 2.62, 1.5), None, [0.8] * 4)
    m.box(-3.3, 2.6, 1.48, 3.3, 2.73, 1.53, '')
    for x in (-2.95, 2.95):
        m.tube((x, 0, 1.2), (x, 2.6, 1.2), 0.05, 4)
    with m.seen('near'):
        m.paint('Boards', '5a7f9e')
        m.box(-2.4, 0.42, -0.95, 2.4, 0.48, -0.5)
        m.paint('Plain', '6d7478')
        for x in (-2.0, 0, 2.0):
            m.box(x - 0.03, 0, -0.9, x + 0.03, 0.42, -0.55, 'ud')


@kit
@pole(6.2, 0.07, 'Plain', 'c6caca')
def platform_lamp(m):
    """A pale lamp on a platform, with one short arm (+z)."""
    m.paint('Plain', 'c6caca')
    m.tube((0, -0.2, 0), (0, 6.0, 0), 0.075, 5, 0.05)
    m.tube((0, 5.95, 0), (0, 6.25, 0.75), 0.035, 4)
    m.box(-0.12, 6.2, 0.65, 0.12, 6.3, 1.25, '')


@kit
def station_name(m):
    """The name of the station on a blue board."""
    m.paint('Plain', '9aa0a3')
    for x in (-1.25, 1.25):
        m.tube((x, 0, 0), (x, 2.9, 0), 0.04, 4)
    m.paint('Plain', 'f0f2f2')
    m.box(-1.5, 2.1, -0.04, 1.5, 2.85, 0.04, '')
    for s in (-1, 1):
        m.paint('Plain', '1d3f7c')
        m.towards([(-1.45, 2.15, 0.045 * s), (1.45, 2.15, 0.045 * s), (1.45, 2.8, 0.045 * s), (-1.45, 2.8, 0.045 * s)], (0, 0, s))
        with m.seen('mid'):
            m.paint('Plain', 'f4f5f5')
            letters.put(m, 'MIKOŁÓW', 0.34, (0, 2.27, 0.05 * s), (s, 0, 0), UP, 0.15, middle=True)


# -- plants ----------------------------------------------------------------------------------------

def tone(colour, base=LEAVES):
    """The tint that gives leaves painted in `base` this colour."""
    curve = lambda v: 12.92 * v if v < 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    return ''.join(f'{round(255 * curve(min(1.0, a / b))):02x}' for a, b in zip(linear(colour), linear(base)))


def old_tree(m, high, foot, wide, picture, colour, seed, masses, thick=0.34, lean=0.4, twig=1.7, each=11, bark='4d4238'):
    """A tall park tree of which trunk and boughs can be seen between separate masses of leaves.

    `masses` are (angle in degrees, share of `wide` from the trunk, share of the crown's height, size)."""
    r = random.Random(f'old{seed}')
    crown = high - foot
    fork = foot + crown * 0.08
    top = (lean, fork + crown * 0.45, lean * 0.4)
    m.paint('Bark', bark)
    with m.seen('mid'):
        m.tube((0, -0.3, 0), (lean * 0.12, 0.9, 0), thick * 1.35, 7, thick)
        m.tube((lean * 0.12, 0.9, 0), (lean * 0.6, fork, lean * 0.2), thick, 7, thick * 0.72)
        m.tube((lean * 0.6, fork, lean * 0.2), top, thick * 0.7, 5, thick * 0.3)
    with m.seen('far'):
        m.tube((0, -0.3, 0), (lean * 0.6, fork + crown * 0.2, 0), thick, 3, thick * 0.6)
    for k, (angle, out, up, size) in enumerate(masses):
        a = math.radians(angle)
        c = (lean + math.sin(a) * wide * out, foot + crown * up, math.cos(a) * wide * out)
        q = (size, size * r.uniform(0.62, 0.78), size * r.uniform(0.88, 1.05))
        if out > 0.2:          # the bough that carries it
            m.paint('Bark', bark)
            start = fork + crown * r.uniform(0.0, 0.16)
            with m.seen('mid'):
                m.tube((lean * 0.6, start, lean * 0.2), (c[0] * 0.55, start + (c[1] - start) * 0.62, c[2] * 0.55), thick * 0.42, 4, thick * 0.26)
                m.tube((c[0] * 0.55, start + (c[1] - start) * 0.62, c[2] * 0.55), (c[0] * 0.95, c[1], c[2] * 0.95), thick * 0.26, 3, thick * 0.1)
        body(m, c, (q[0] * 0.8, q[1] * 0.84, q[2] * 0.8), colour, seed * 10 + k, 7, 4, 0.24, 0.32, 1.12, far=(5, 3) if size > wide * 0.36 else (4, 3))
        twigs(m, picture, colour, c, q, round(each * (size / (wide * 0.45)) ** 1.2), twig * r.uniform(0.9, 1.1), seed * 10 + k, low=-0.85, out=0.97, droop=0.12)
        for i in range(5):          # leaves hanging below, because the driver looks up into these crowns
            b, s = i * 1.257 + r.uniform(-0.4, 0.4), twig * r.uniform(0.75, 1.05)
            u = r.uniform(0.35, 0.75)
            p = (c[0] + math.sin(b) * q[0] * u, c[1] - q[1] * r.uniform(0.72, 0.86), c[2] + math.cos(b) * q[2] * u)
            m.card(p, (math.cos(b) * s, 0.0, -math.sin(b) * s), (math.sin(b) * s * 0.8, s * r.uniform(-0.6, 0.1), math.cos(b) * s * 0.8), (math.sin(b) * 0.4, -0.5, math.cos(b) * 0.4), r.uniform(0.5, 0.66))


@kit
def park_maple(m):
    """One of the old maples in the park between the station and ul. Kolejowa, 16 m tall. Its colour comes mostly from the tint."""
    old_tree(m, 16.0, 4.6, 5.0, 'OakLeaves', LEAVES, 31,
             ((20, 0.62, 0.30, 2.5), (150, 0.66, 0.26, 2.4), (265, 0.60, 0.38, 2.6), (85, 0.55, 0.58, 2.4), (210, 0.42, 0.68, 2.5), (330, 0.40, 0.72, 2.3), (0, 0.05, 0.86, 2.2)))


@kit
def park_ash(m):
    """A slimmer old tree with a high, open crown, 17 m tall."""
    old_tree(m, 17.5, 6.2, 4.0, 'FruitLeaves', LEAVES, 32,
             ((60, 0.62, 0.22, 2.0), (200, 0.62, 0.32, 2.1), (310, 0.55, 0.48, 2.1), (120, 0.45, 0.62, 2.0), (20, 0.25, 0.80, 2.1), (240, 0.3, 0.88, 1.7)), thick=0.27, lean=-0.5, twig=1.55, bark='5b5146')


@kit
def lime(m):
    """A young street tree with an egg-shaped crown on a clean trunk, 6.5 m tall. Its colour comes mostly from the tint."""
    trunk(m, 3.2, 0.075, '6a5a4a')
    body(m, (0, 4.2, 0), (1.35, 2.25, 1.35), LEAVES, 33, 7, 4, 0.16, taper=0.35)
    twigs(m, 'OakLeaves', LEAVES, (0, 4.2, 0), (1.4, 2.3, 1.4), 22, 0.85, 33, low=-0.9, taper=0.35)


@kit
def golden_thuja(m):
    """A clipped golden cone, 2.6 m tall."""
    body(m, (0, 1.25, 0), (0.78, 1.36, 0.78), 'b7a23a', 34, 7, 4, 0.05, 0.55, 1.15, 0.62, far=(5, 2), foot=-0.1)
    twigs(m, 'Thuja', 'cdb545', (0, 1.25, 0), (0.75, 1.34, 0.75), 12, 0.44, 34, low=-0.8, taper=0.6)


@kit
def barberry(m):
    """A low shrub with dark red leaves."""
    body(m, (0, 0.36, 0), (0.72, 0.5, 0.68), '8a3a34', 35, 6, 3, 0.18, 0.5, 1.12, far=None, foot=-0.1)
    twigs(m, 'BirchLeaves', 'a04840', (0, 0.4, 0), (0.7, 0.5, 0.66), 7, 0.45, 35, low=-0.2)


@kit
def plume(m):
    """A tuft of tall ornamental grass with pale ears, 1.5 m tall."""
    m.paint('GrassTuft', 'bcbc92', tint=True)
    for k in range(4):
        a = k * 0.79 + 0.2
        c, s = math.cos(a) * 0.62, math.sin(a) * 0.62
        m.face([(-c * 0.7, -0.05, -s * 0.7), (c * 0.7, -0.05, s * 0.7), (c * 1.25, 1.5, s * 1.25), (-c * 1.25, 1.5, -s * 1.25)], [(0, 1), (1, 1), (1, 0), (0, 0)], [0.6, 0.6, 1.15, 1.15], [UP] * 4)


@kit
def ivy_block(m):
    """What ivy has made of an old kiosk beside the taxi rank: a green block with rounded corners, 4 m wide and 3.2 m tall."""
    r = random.Random('ivy block')
    dark = '4c6a30'
    m.paint('Foliage', dark)
    rim = [(-0.86, -1), (0.86, -1), (1, -0.8), (1, 0.8), (0.86, 1), (-0.86, 1), (-1, 0.8), (-1, -0.8)]
    levels = [(-0.1, 0.97, 0.45), (1.5, 1.04, 0.85), (2.75, 1.0, 1.05), (3.15, 0.8, 1.2)]
    for (y0, k0, d0), (y1, k1, d1) in zip(levels, levels[1:]):
        for (ax, az), (bx, bz) in zip(rim, rim[1:] + rim[:1]):
            pts = [(ax * 2.0 * k0, y0, az * 1.6 * k0), (bx * 2.0 * k0, y0, bz * 1.6 * k0), (bx * 2.0 * k1, y1, bz * 1.6 * k1), (ax * 2.0 * k1, y1, az * 1.6 * k1)]
            m.towards(pts, (ax + bx, 0.3, az + bz), None, [d0, d0, d1, d1])
    m.towards([(x * 1.6, 3.15, z * 1.28) for x, z in rim], (0, 1, 0), None, [1.2] * 8)
    with m.seen('mid'):
        for k in range(84):
            side, y = r.randrange(5), r.uniform(0.15, 3.0)
            u = r.uniform(-1, 1)
            m.paint(r.choice(('OakLeaves', 'FruitLeaves')), r.choice(('6b8a3c', '5d7d36', '7c9a44')))
            size, shade = r.uniform(1.0, 1.45), 0.62 + 0.17 * y
            if side == 4:
                m.card((u * 1.6, 3.22, r.uniform(-1.2, 1.2)), (size * 0.5, 0.05, 0), (0, 0.12, -size * 0.5), UP, 1.12)
            elif side < 2:
                s = 1 if side else -1
                m.tuft((u * 1.85, y, s * 1.7), (s, 0), size, r.uniform(0, 6.28), shade)
            else:
                s = 1 if side == 2 else -1
                m.tuft((s * 2.12, y, u * 1.45), (0, -s), size, r.uniform(0, 6.28), shade)


# -- vehicles --------------------------------------------------------------------------------------

@kit
def city_bus(m):
    """A 12 m city bus standing still; the tint is the colour of its body. Its doors are on the right side (-x)."""
    w, h = 1.25, 6.0
    m.paint('Plain', 'ffffff', tint=True)
    outline = [(h, 0.32), (h + 0.04, 1.0), (h - 0.16, 2.72), (h - 0.42, 2.98), (-h + 0.2, 2.98), (-h, 2.8), (-h, 0.32)]          # from the side: front, roof, rear
    for (z0, y0), (z1, y1) in zip(outline, outline[1:]):
        m.towards([(-w, y0, z0), (w, y0, z0), (w, y1, z1), (-w, y1, z1)], (0, 1 if y0 > 2.7 and y1 > 2.7 else 0.1, 0 if y0 > 2.9 and y1 > 2.9 else z0 + z1))
    for s in (-1, 1):
        m.towards([(s * w, y, z) for z, y in outline], (s, 0, 0), None, [0.8, 1, 1, 1, 1, 1, 0.8])
    glass = '20262c'
    m.paint('Plain', glass)
    m.towards([(-w + 0.08, 1.05, h + 0.045), (w - 0.08, 1.05, h + 0.045), (w - 0.1, 2.42, h - 0.10), (-w + 0.1, 2.42, h - 0.10)], (0, 0, 1))
    m.quad((w - 0.2, 1.55, -h - 0.01), (-w + 0.2, 1.55, -h - 0.01), (-w + 0.2, 2.5, -h - 0.01), (w - 0.2, 2.5, -h - 0.01))
    for s in (-1, 1):
        m.towards([(s * (w + 0.008), 1.12, -h + 0.35), (s * (w + 0.008), 1.12, h - 0.25), (s * (w + 0.008), 2.45, h - 0.35), (s * (w + 0.008), 2.45, -h + 0.35)], (s, 0, 0))
    with m.seen('mid'):
        m.paint('Plain', '15181b')
        m.towards([(-w + 0.12, 2.47, h - 0.095), (w - 0.12, 2.47, h - 0.095), (w - 0.14, 2.7, h - 0.125), (-w + 0.14, 2.7, h - 0.125)], (0, 0, 1))
        m.paint('Plain', 'f09028')
        m.towards([(-0.75, 2.52, h - 0.09), (0.6, 2.52, h - 0.09), (0.6, 2.66, h - 0.11), (-0.75, 2.66, h - 0.11)], (0, 0, 1))
        for z in (4.75, 0.7, -3.3):          # doors
            m.paint('Plain', glass)
            m.towards([(-w - 0.014, 0.42, z - 0.62), (-w - 0.014, 0.42, z + 0.62), (-w - 0.014, 2.45, z + 0.62), (-w - 0.014, 2.45, z - 0.62)], (-1, 0, 0))
            m.paint('Plain', '6d747a')
            for q in (z - 0.62, z, z + 0.62):
                m.towards([(-w - 0.02, 0.42, q - 0.025), (-w - 0.02, 0.42, q + 0.025), (-w - 0.02, 2.45, q + 0.025), (-w - 0.02, 2.45, q - 0.025)], (-1, 0, 0))
        m.paint('Plain', '3a4148')          # posts between the windows
        for s in (-1, 1):
            for z in (-4.4, -2.2, -0.3, 1.8, 3.7) if s < 0 else (-4.2, -2.4, -0.6, 1.2, 3.0, 4.6):
                m.towards([(s * (w + 0.013), 1.12, z - 0.04), (s * (w + 0.013), 1.12, z + 0.04), (s * (w + 0.013), 2.45, z + 0.04), (s * (w + 0.013), 2.45, z - 0.04)], (s, 0, 0))
        for s in (-1, 1):
            m.paint('Plain', 'f0f0e8')
            m.towards([(s * 0.75, 0.62, h + 0.03), (s * 1.12, 0.62, h + 0.03), (s * 1.12, 0.84, h + 0.045), (s * 0.75, 0.84, h + 0.045)], (0, 0, 1))
            m.paint('Plain', 'a82024')
            m.towards([(s * 0.95, 0.8, -h - 0.012), (s * 1.16, 0.8, -h - 0.012), (s * 1.16, 1.3, -h - 0.012), (s * 0.95, 1.3, -h - 0.012)], (0, 0, -1))
            m.paint('Plain', '23272b')
            m.box(min(s * w, s * (w + 0.26)), 2.05, h + 0.02, max(s * w, s * (w + 0.26)), 2.45, h + 0.14, '')
    m.paint('Plain', 'e9ebea')
    m.box(-0.85, 2.98, -4.6, 0.85, 3.16, 3.2, 'd')
    for z in (3.3, -2.75):
        for s in (-1, 1):
            m.paint('Plain', '101112')
            m.towards([(s * (w + 0.01), 0.5 + math.sin(a) * 0.58, z + math.cos(a) * 0.58) for a in (0, 0.63, 1.26, 1.88, 2.51, math.pi)] , (s, 0, 0))
            ring = [(s * (w + 0.018), 0.48 + math.sin(k * math.pi / 4) * 0.48, z + math.cos(k * math.pi / 4) * 0.48) for k in range(8)]
            m.paint('Plain', '1f2022')
            m.towards(ring, (s, 0, 0))
            with m.seen('near'):
                m.paint('Plain', 'b0b4b6')
                m.towards([(s * (w + 0.026), 0.48 + (y - 0.48) * 0.55, z + (q - z) * 0.55) for _, y, q in ring], (s, 0, 0))
    m.paint('Plain', '17181a')
    m.quad((-w + 0.1, 0.1, h - 0.3), (w - 0.1, 0.1, h - 0.3), (w - 0.1, 0.33, h - 0.05), (-w + 0.1, 0.33, h - 0.05))
    m.quad((w - 0.1, 0.1, -h + 0.3), (-w + 0.1, 0.1, -h + 0.3), (-w + 0.1, 0.33, -h + 0.05), (w - 0.1, 0.33, -h + 0.05))
