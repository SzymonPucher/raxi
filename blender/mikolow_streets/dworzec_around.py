"""What lies a little further from the square of dworzec.py: the car park of the city buses at the end of ul. Kolejowa and the
front gardens of ul. Prusa beside the railway.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from floor import offset_line
from land import Street
from plots import lines_in

BAY, WALK, BUS_PAVERS, CYCLE_ASPHALT = 'Pavers:a9746a', 'Pavers:c6b387', 'Pavers:b9b5aa', 'Asphalt:a3a29d'
# Buses at rest: x, z, and the direction in which they look.
BUSES = ((-173.1, -466.2, 0.94, -0.34), (-179.4, -452.8, 0.93, -0.37), (-183.8, -444.4, 0.93, -0.37), (-186.3, -438.8, 0.93, -0.37), (-193.6, -424.6, 0.93, -0.36), (-197.0, -416.6, 0.92, -0.38), (-156.5, -463.1, -0.35, 0.94), (-162.2, -448.5, 0.39, -0.92))


ROW = [(-222.7, -411.1), (-195.1, -472.7), (-199.6, -474.7), (-227.3, -413.1)]          # the parking spaces along the street, 27 of them
SPACES = 27
CYCLE_PATH = LineString([(-220.3, -396.6), (-213.6, -403.9), (-208.2, -407.4), (-194.5, -412.4), (-172.4, -421.0), (-167.6, -427.6), (-165.2, -432.8), (-128.0, -511.6)])
WEST = Street('Prusa west', [(-386.7, -169.5), (-368.2, -160.1), (-331.8, -153.0)])          # from the railway to the first roundabout, on the side of the gardens
DOOR = (-355.0, -142.5)          # of Prusa 27
# The two carriageways of ul. Prusa below the railway, and the roundabout in which they end.
UNDERPASS = [(-333.0, -163.2), (-354.1, -164.1), (-383.8, -177.5), (-418.9, -209.6), (-429.3, -223.8)], [(-331.8, -153.0), (-368.2, -160.1), (-386.7, -169.5), (-439.8, -216.0)]


def space(t, across):
    """A point of the row of parking spaces: `t` from 0 to 1 along it, `across` from 0 at the street to 1 at the back."""
    (ax, az), (bx, bz), (cx, cz), (dx, dz) = ROW
    x0, z0, x1, z1 = ax + (bx - ax) * t, az + (bz - az) * t, dx + (cx - dx) * t, dz + (cz - dz) * t
    return x0 + (x1 - x0) * across, z0 + (z1 - z0) * across


def lay_around(q):
    """The ground, before grass covers what is left of it."""
    f, scene = q.floor, q.scene
    parks = [Polygon(a['pts']).buffer(0) for a in q.land.osm['infra'] if a['cls'] == 'parking' and len(a['pts']) > 3]
    park = min(parks, key=lambda g: g.distance(Point(-175, -450)))
    row = Polygon(ROW)
    f.lay(row.buffer(0.1), BAY, 0.081)
    for k in range(SPACES + 1):
        f.line([space(k / SPACES, 0), space(k / SPACES, 1)], 0.1, 'Plain:cfcac0', 0.095)
    f.lay(park, BUS_PAVERS, 0.074)
    f.lay(CYCLE_PATH.buffer(1.2, cap_style='flat', join_style='mitre'), CYCLE_ASPHALT, 0.067)
    f.lay(unary_union([park.buffer(1.7, join_style='mitre'), row.buffer(1.7, join_style='mitre'), LineString([(-221.6, -399.0), (-216.2, -406.4), (-209.8, -411.4)]).buffer(1.4)]), WALK, 0.046)
    f.cushion(offset_line(CYCLE_PATH, -1.75).buffer(0.4, cap_style='flat').intersection(box(-206, -512, -126, -410)), '7f9440', 0.55, 0.75)
    for line in lines_in(park.boundary.difference(q.asphalt.buffer(1.0)).difference(box(-213, -424, -206, -408))):
        q.kerb(scene.model('dworzec kerbs', 'ground', 'near'), line, 'c4c1b9', 0.11)
    # In front of Prusa 27 and 29: a strip of pale paving, a path to the door and a low hedge on either side of it.
    a, b, s = WEST.locate(-372, -158)[0], WEST.locate(-338.5, -150)[0], WEST.locate(*DOOR)[0]
    f.runner(WEST.beside(a, b, 8.15).coords, 3.3, 4.2, lift=0.088)
    way = LineString([WEST.at(s, 9.4)[:2], DOOR]).buffer(0.7, cap_style='flat')
    f.lay(way, 'Setts:9d988d', 0.074)
    for s0, s1, colour, high in ((s + 0.8, s + 5.2, '56763a', 0.55), (s - 19, s - 6.6, '4d6e36', 0.75)):
        f.cushion(WEST.beside(s0, s1, 10.25).buffer(0.45, cap_style='flat').difference(way.buffer(0.3)), colour, high, 0.5)
    # Setts in the narrow gap between the two carriageways that pass below the railway.
    north, south = (LineString(points) for points in UNDERPASS)
    gap = Polygon([*north.coords, *reversed(south.coords)]).difference(unary_union([north.buffer(4.15), south.buffer(4.15), Point(-442.2, -228.9).buffer(17.9)]))
    f.lay_over(gap.intersection(box(-440, -230, -345, -155)), 'Setts:a9a59b', 0.075)


def furnish_around(q):
    """Buses at rest, cars, lamps and trees around their car park, and what grows in the front gardens."""
    scene, plant, rng = q.scene, q.scene.plant, random.Random('bus park')
    for x, z, dx, dz in BUSES:
        yaw = math.atan2(dx, dz)
        scene.put('city_bus', x, z, yaw, tint=rng.choice(('e9b61c', 'e6b422', 'ebe9e2', 'e9b61c')))
        scene.fences.boxes.append((x - dx * 5.6, z - dz * 5.6, x + dx * 5.6, z + dz * 5.6, 3.0))
    turn = math.atan2(ROW[3][0] - ROW[0][0], ROW[3][1] - ROW[0][1])
    for k in range(SPACES):
        if rng.random() < 0.34:
            q.park(*space((k + 0.5) / SPACES, 0.56), turn + (math.pi if rng.random() < 0.5 else 0), rng)
    for x, z, dx, dz in ((-205.6, -412.4, 0.3, -0.95), (-174.4, -424.0, -0.6, -0.8), (-159.6, -451.6, -0.9, -0.4), (-145.6, -482.4, -0.9, -0.4), (-229.6, -416.0, 0.9, 0.42), (-215.8, -446.8, 0.9, 0.42), (-202.2, -477.0, 0.9, 0.42)):
        scene.put('lamp_curved', x, z, math.atan2(dx, dz))
    for x, z in ((-214.4, -397.6), (-208.0, -402.4), (-204.2, -394.0), (-210.0, -391.6), (-163.0, -424.6), (-157.2, -438.0), (-150.2, -453.4), (-143.0, -469.2)):
        plant('lime', x, z, 0.75, 0.2, spacing=0.3, crowded=True)
    q.wood(Polygon([(-166.0, -420.6), (-190.0, -409.6), (-199.4, -392.4), (-189.5, -398.6), (-178, -398.2), (-150, -412), (-132, -421), (-127, -470), (-127, -500), (-160.4, -430.0)]), 'maple*2 oak ash birch', gap=9.0, deep=60, brush=0.12, near=3.4, seed='bus park')
    # The front gardens of Prusa 27 and 29.
    s = WEST.locate(*DOOR)[0]
    for t in (1.6, 2.7, 3.9, 5.0, -7.4, -8.7, -10.2, -11.6, -13.0, -14.6, -16.2, -17.4):
        plant(('roses', 'flowers', 'shrub')[int(abs(t) * 2) % 3], *WEST.at(s + t, 11.3 + rng.uniform(-0.3, 0.5))[:2], rng.uniform(0.75, 1.05), 0.2, spacing=0.1, crowded=True)
    plant('ball', -357.4, -144.8, 1.0, 0.2, spacing=0.1, crowded=True)
    plant('thuja', *WEST.at(s - 5.6, 11.4)[:2], 0.55, 0.2, spacing=0.1, crowded=True)
    scene.put('cabinet', *WEST.at(s + 1.6, 9.9)[:2], math.atan2(0.19, -0.98), tint='e8eaea')
    scene.put('lamp_curved', *WEST.at(s - 12.2, 9.8)[:2], math.atan2(0.19, -0.98))
