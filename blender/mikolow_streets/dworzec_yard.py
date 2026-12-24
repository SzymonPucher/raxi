"""The ground around the station building of Mikołów: the lane and the beds in front of it, the slope down to the roundabout with its
white wall, and the lawn between the rear of the building and platform 1.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from dworzec_hall import X, YAW, Z
from dworzec_wall import WALL, retaining_wall
from floor import WHITE, offset_line
from kit_station import tone
from mesh import unit

PALE, LANE, SAND, WORN = 'Pavers:c6c2b9', 'Asphalt:66686a', 'DryGrass:cdc3a4', 'Pavers:b9ab98'
MEADOW, PATH = 'Grass:8ba455', 'Pavers:c3bdb1'
CYCLE_WAY = [(-390, -192), (-382.5, -185), (-372.5, -180), (-360, -174), (-348.7, -173.4), (-342.5, -174.4)]
APRON = [(-344.6, -171.9), (-344.6, -176.5), (-343.4, -179.2), (-340.2, -183.1), (-336.9, -185.6), (-333.2, -186.4), (-329.0, -182.2), (-331.6, -179.4), (-335.4, -175.9), (-340.6, -171.2)]
STATION_LAWN = box(-336, -200.5, -304, -170)          # the part of the lawn on the map that is mown
REAR_PATH = [(-335.4, -208.5), (-355.8, -223.4)]          # from the rear door to platform 1
FOOTWAY = [(-312.6, -216.4), (-316.0, -211.0), (-319.4, -205.8), (-322.8, -200.9), (-326.0, -196.6), (-328.4, -193.0), (-331.2, -189.4), (-333.6, -186.6)]


def at(u, n):
    """From the axes of the building (see dworzec_hall.py) to the map."""
    return X + u * math.cos(YAW) + n * math.sin(YAW), Z - u * math.sin(YAW) + n * math.cos(YAW)


def outline(*points):
    return Polygon([at(u, n) for u, n in points]).buffer(0)


# -- the ground ----------------------------------------------------------------------------------------

def lay_station(q):
    """Everything around the building, before the lawns and beds of the square."""
    f = q.floor
    way = lambda points, wide: LineString(points).buffer(wide / 2, cap_style='flat', join_style='mitre', mitre_limit=2)
    f.lay(outline((16.6, 1.3), (24.4, 1.3), (25.6, 3.4), (25.4, 8.0), (18.0, 6.0), (16.6, 4.2)), PALE, 0.081)          # before the entrance
    f.lay(outline((-3.3, 4.6), (-3.3, -1.7), (-0.8, -1.7), (-0.8, 4.6)), PALE, 0.081)          # to the door in the yard of the wing
    f.runner(FOOTWAY, 1.7, 1.7, 'cbc7be', 0.081)
    f.lay(Polygon(APRON), LANE, 0.074)
    f.lay(way(CYCLE_WAY, 2.5), LANE, 0.067)
    f.lay(Polygon([(-358, -172.6), (-344.6, -172.4), (-344.8, -168.4), (-346.6, -167.4), (-358, -166)]), PALE, 0.06)          # where it comes down to the pavement of ul. Prusa. The taxi needs this gap to reach the station
    f.lay(way([at(-13.2, -3.0), at(-12.2, 2.6), at(-12.6, 6.4)], 1.5), PALE, 0.074)          # to the door below the canopies
    # Beds along the front. The shrubs hide where the building stands in the slope.
    beds = (((9.8, 1.05), (16.4, 1.05), (16.4, 3.4), (9.8, 3.4), '8f9a52', 0.45), ((5.4, 1.5), (9.3, 1.5), (9.3, 3.2), (5.4, 3.2), '62793c', 0.7), ((0.1, 0.25), (3.4, 0.25), (3.4, 2.2), (0.1, 2.2), '6f8840', 0.75),
            ((-10.8, 0.45), (-4.2, 0.45), (-4.2, 2.5), (-10.8, 2.5), '5d773a', 0.95))
    for *ring, colour, high in beds:
        f.cushion(outline(*ring), colour, high, 1.0)
    f.lay(outline((-13.6, -3.3), (-13.6, 5), (28, 5), (28, -3.4), (24.5, -3.4), (24.5, 0)), 'Litter:8f8166', 0.076)
    # The green cover at the foot of the wall, the ivy at its upper end, and the lawn beside it.
    f.cushion(offset_line(LineString(WALL), 1.35).buffer(1.15, cap_style='flat'), '7f9440', 0.26, 1.0, tufts=0.35)
    f.cushion(LineString([(-327.6, -181.6), (-323.4, -183.4), (-319.6, -184.8)]).buffer(1.5), '6b8a3a', 1.25, 1.1, 'OakLeaves', 0.8)
    f.lay(q.bed(-309.6, -203.6).intersection(STATION_LAWN).difference(q.mouth), MEADOW, 0.053)
    # The worn ground where cars park beside the wing.
    f.lay(Polygon([(-387, -193.5), (-374, -191.6), (-357.6, -193.8), (-345.6, -192.4), (-341.2, -187.6), (-338.4, -184.9), (-342.6, -180.6), (-347.4, -177.0), (-356.8, -176.6), (-371.4, -183.6), (-381.6, -188.0)]), SAND, 0.0445)
    f.lay(q.bed(-363.3, -197.3), MEADOW, 0.0385)
    # Behind the station: a paved yard, and the way from its door to the platform.
    yard = Polygon([(-333.4, -232.4), (-327.4, -231.0), (-322.4, -234.4), (-317.6, -231.2), (-316.0, -228.4), (-319.9, -226.4), at(27.4, -11.4), at(9.6, -11.4), at(9.6, -13.4), (-337.0, -216.4), (-339.2, -222.4), (-337.6, -226.0), (-334.8, -229.0)]).buffer(0)
    f.lay(yard, WORN, 0.06)
    q.rail.earth.lay(yard.intersection(q.rail.banks.buffer(-0.3)), WORN, 0.04)
    f.lay(way(REAR_PATH, 2.7), PATH, 0.06)
    q.rail.earth.lay(way(REAR_PATH, 2.7), PATH, 0.05)


def bicycle(f, x, z, along, size=1.0):
    """A bicycle painted on the ground, which stands upright for somebody who rides `along`."""
    ux, uz = unit((along[0], 0.0, along[1]))[::2]
    p = lambda u, v: (x + (-uz * u + ux * v) * size, z + (ux * u + uz * v) * size)          # u to the right, v forwards
    ring = lambda u: Point(p(u, 0.0)).buffer(0.34 * size, quad_segs=3)
    lines = [LineString([p(*a), p(*b)]) for a, b in (((-0.5, 0), (-0.22, 0.5)), ((-0.22, 0.5), (0.36, 0.5)), ((0.5, 0), (0.3, 0.72)), ((-0.5, 0), (0.04, 0.0)), ((0.04, 0.0), (0.36, 0.5)), ((0.04, 0.0), (-0.28, 0.66)), ((-0.42, 0.66), (-0.14, 0.66)), ((0.3, 0.72), (0.52, 0.72)))]
    f.scene.pave(f.marks, unary_union([ring(u).difference(ring(u).buffer(-0.07 * size)) for u in (-0.5, 0.5)] + [line.buffer(0.04 * size, cap_style='square') for line in lines]), WHITE, 0.1)


# -- plants, cars and lamps -----------------------------------------------------------------------------

def furnish_station(q):
    retaining_wall(q)
    f, scene, put, rng = q.floor, q.scene, q.scene.put, random.Random('station yard')
    plant = lambda kind, x, z, size=1.0, tint=None, tall=1.0: scene.plant(kind, x, z, size, 0.1, tint=tint, tall=tall, spacing=0.05, crowded=True)
    # Two golden cones before the hall, a very old thuja before the wing, clipped shrubs between them.
    for x, z, size in ((-317.3, -206.25, 1.7), (-319.25, -203.4, 1.85)):
        plant('golden_thuja', x, z, size, 'e6d8b0')
    plant('cone', -328.3, -192.2, 2.1, 'aebf96', 1.35)
    for x, z, kind, size in ((-321.3, -200.6, 'ball', 1.1), (-327.9, -196.9, 'ball', 1.2), (-326.6, -193.7, 'ball', 0.95), (-331.0, -190.9, 'bush', 0.7), (-324.3, -199.9, 'shrub', 1.2), (-315.0, -209.4, 'cone', 1.0)):
        plant(kind, x, z, size)
    for u, n, kind, size in ((2.0, 3.2, 'cone', 1.1), (7.6, 2.6, 'ball', 0.8), (12.2, 2.6, 'grass', 1.3), (14.4, 2.9, 'grass', 1.4), (10.8, 3.0, 'grass', 1.2), (15.6, 2.4, 'bush', 0.6), (23.6, 3.6, 'cone', 1.25), (-6.4, 3.2, 'shrub', 1.3)):
        plant(kind, *at(u, n), size)
    for x, z in ((-311.9, -191.9), (-314.4, -187.5), (-321.6, -192.6)):          # on the lawn beyond the lane
        plant('barberry', x, z, 1.2)
    # Behind the building: clipped shrubs, golden ones among them, and old trees.
    for x, z, size, tint in ((-345.9, -222.1, 1.3, None), (-341.1, -223.1, 1.1, None), (-347.8, -214.75, 1.1, None), (-348.25, -211.75, 1.0, None), (-350.8, -208.9, 1.15, None), (-347.0, -204.25, 0.6, None), (-344.7, -206.3, 0.55, None), (-330.6, -234.9, 1.6, None)):
        plant('ball', x, z, size, tint)
    for x, z in ((-339.4, -219.25), (-339.4, -214.9), (-319.7, -231.1)):
        plant('golden_thuja', x, z, 0.7, 'e6d8b0')
    gold, lime, green = (tone(c) for c in ('c49a48', 'a3ae4e', '839c48'))
    for kind, x, z, size, tint in (('park_ash', -323.4, -231.0, 0.95, gold), ('park_ash', -350.0, -234.25, 1.15, green), ('park_maple', -329.4, -224.4, 0.8, lime), ('park_maple', -363.6, -213.2, 1.1, gold), ('park_ash', -371.2, -207.4, 0.85, lime)):
        q.tree(kind, x, z, size, tint, 0)
    # Cars on the worn ground beside the wing.
    for x, z, kind, tint, turn in ((-349.6, -187.4, 'car_hatch', 'd9dbdc', 0), (-346.6, -186.4, 'car_estate', '9aa4ab', math.pi), (-343.7, -185.0, 'car_suv', 'c9cdd0', 0), (-341.2, -183.2, 'car_van', 'e6e7e6', math.pi)):
        q.park(x, z, 0.55 + turn, rng, kind, tint)
    # The bend is marked with red and white boards.
    for x in (-322.6, -318.4):
        put('chevrons', x, -181.6, 0.0)
        q.solid(x, -181.6, 0.0, 1.2, 1.5)
    put('lamp_curved', -327.3, -178.9, math.atan2(0.4, 0.9))
    put('lamp_curved', -352.4, -176.6, math.atan2(-0.2, 1.0))
    for x, z, dx, dz in ((-314.6, -204.2, -0.55, 0.83), (-321.0, -194.6, -0.6, 0.8), (-337.4, -178.4, -0.65, 0.76), (-354.0, -173.6, -1, 0.05), (-368.6, -178.4, -0.9, -0.43)):
        bicycle(f, x, z, (dx, dz), 1.1)
