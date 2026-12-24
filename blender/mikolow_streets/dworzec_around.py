"""What lies a little further from the square of dworzec.py: the car park of the city buses at the end of ul. Kolejowa, and ul. Prusa
between the station and the viaduct with its front gardens, a car showroom and everything that is painted on the road.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from floor import offset_line
from land import Street
from plots import lines_in

BAY, WALK, BUS_PAVERS, CYCLE_ASPHALT = 'Pavers:a9746a', 'Pavers:c6b387', 'Pavers:b9b5aa', 'Asphalt:a3a29d'
CYCLE_RED = 'Plain:a8574c'
# Buses at rest: x, z, and the direction in which they look.
BUSES = ((-173.1, -466.2, 0.94, -0.34), (-179.4, -452.8, 0.93, -0.37), (-183.8, -444.4, 0.93, -0.37), (-186.3, -438.8, 0.93, -0.37), (-193.6, -424.6, 0.93, -0.36), (-197.0, -416.6, 0.92, -0.38), (-156.5, -463.1, -0.35, 0.94), (-162.2, -448.5, 0.39, -0.92))


ROW = [(-222.7, -411.1), (-195.1, -472.7), (-199.6, -474.7), (-227.3, -413.1)]          # the parking spaces along the street, 27 of them
SPACES = 27
CYCLE_PATH = LineString([(-220.3, -396.6), (-213.6, -403.9), (-208.2, -407.4), (-194.5, -412.4), (-172.4, -421.0), (-167.6, -427.6), (-165.2, -432.8), (-128.0, -511.6)])
WEST = Street('Prusa west', [(-386.7, -169.5), (-368.2, -160.1), (-331.8, -153.0)])          # from the railway to the first roundabout, on the side of the gardens
DOOR = (-355.0, -142.5)          # of Prusa 27
# The two carriageways of ul. Prusa below the railway, and the roundabout in which they end.
UNDERPASS = [(-333.0, -163.2), (-354.1, -164.1), (-383.8, -177.5), (-418.9, -209.6), (-429.3, -223.8)], [(-331.8, -153.0), (-368.2, -160.1), (-386.7, -169.5), (-439.8, -216.0)]
OUTBOUND, INBOUND = Street('Prusa outbound', UNDERPASS[0]), Street('Prusa inbound', UNDERPASS[1])
# The car showroom beside the railway: its yard, the way in from the road, and the low wall between both.
SHOW_YARD = [(-402.6, -170.6), (-398.3, -168.8), (-392.9, -165.6), (-388.0, -161.6), (-387.6, -159.0), (-389.0, -155.4), (-390.8, -150.8), (-393.3, -145.4), (-394.6, -141.4), (-400.0, -139.5), (-406.0, -146.0), (-400.0, -156.0)]
WAY_IN = [(-388.4, -162.2), (-379.6, -158.4), (-382.3, -152.0), (-386.4, -141.6), (-391.0, -138.6), (-394.8, -141.0), (-391.4, -150.0), (-388.2, -157.4)]
SHOW_WALL = [(-383.6, -158.0), (-387.7, -159.0), (-389.0, -155.4), (-390.8, -150.8), (-393.3, -145.4), (-394.2, -142.6)]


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
    f.lay(Polygon(SHOW_YARD), 'Pavers:b7b0a3', 0.06)
    f.lay(Polygon(WAY_IN), 'Pavers:a89f92', 0.053)
    # Setts in the narrow gap between the two carriageways that pass below the railway.
    north, south = (LineString(points) for points in UNDERPASS)
    gap = Polygon([*north.coords, *reversed(south.coords)]).difference(unary_union([north.buffer(4.15), south.buffer(4.15), Point(-442.2, -228.9).buffer(17.9)]))
    f.lay_over(gap.intersection(box(-440, -230, -345, -155)), 'Setts:a9a59b', 0.075)


def mark_underpass(q):
    """Lanes, arrows and crossings on both carriageways of ul. Prusa between the two roundabouts."""
    f = q.floor
    # The game draws a loose piece of pavement where the median ends. Asphalt covers it, and the edge line goes on over that.
    f.lay_over(Polygon([(-385.1, -174.0), (-383.7, -175.3), (-382.4, -174.5), (-383.3, -172.7), (-384.2, -172.8)]), 'Asphalt:6a6d73', 0.06)
    f.line([(-384.9, -173.9), (-383.1, -172.85)], 0.13)
    for road, x, z, way in ((OUTBOUND, -364.7, -168.9, 0), (INBOUND, -367.3, -159.9, 0), (OUTBOUND, -420.4, -211.6, 1), (INBOUND, -427.6, -205.3, 1)):
        s = road.locate(x, z)[0]
        q.crossing(road, s, 3.8, None, 3.2)
        if way:          # cyclists cross beside it, on the side of the roundabout
            f.lay_over(road.strip(s + 2.0, s + 4.0, -3.7, 3.7), CYCLE_RED, 0.075)
    for road, ends in ((OUTBOUND, ((20, 28), (38, 92))), (INBOUND, ((18, 33), (41, 117)))):
        for a, b in ends:
            f.line(road.beside(a, b, 0.0).coords, 0.13, dash=(2.0, 3.0))
    for road, x, z, way, left, right in ((OUTBOUND, -389.6, -182.8, 1, 'sl', 'sr'), (OUTBOUND, -409.0, -200.5, 1, 'sl', 'sr'), (INBOUND, -376.0, -164.0, -1, 'sl', 'sr'), (INBOUND, -398.0, -179.4, -1, 'sl', 'sr')):
        s = road.locate(x, z)[0]
        _, _, ux, uz = road.at(s)
        for off, ways in ((-1.9, left), (1.9, right)):          # as the driver sees them
            f.arrow(*road.at(s, off * way)[:2], (ux * way, uz * way), ways)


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
    # The car showroom: a yellow wall with a railing around its yard, and cars before the glass and below the wall.
    scene.fence(scene.model('dworzec railings'), LineString(SHOW_WALL), 'panel=Hoops:a9adad base=Plaster:d3bb74 low=0.45 high=1.3 step=2')
    scene.fence(scene.model('dworzec railings'), LineString([(-402.0, -170.2), (-398.3, -168.4), (-392.9, -165.2), (-388.6, -161.6)]), 'panel=Hoops:a9adad high=0.95 step=2')
    for x, z, turn, kind, tint in ((-391.4, -160.4, 0.3, 'car_hatch', 'e2e4e4'), (-392.2, -155.2, 0.2, 'car_estate', '2b3444'), (-394.7, -164.4, 0.1, 'car_suv', '3a4046'), (-385.9, -155.9, 1.95, 'car_hatch', '4a6d94'), (-386.9, -153.4, 1.95, 'car_saloon', 'b0303a'),
                                   (-391.0, -145.6, 1.95, 'car_estate', 'dfe1e1'), (-398.4, -146.6, 0.93, 'car_saloon', '6f7a80')):
        q.park(x, z, turn, rng, kind, tint)
    x, z, ux, uz = OUTBOUND.at(OUTBOUND.locate(-373.0, -172.6)[0], 7.0)
    scene.put('sign_west', x, z, math.atan2(-ux, -uz), 0.8)          # for the drivers who leave the station
    for k in range(12):          # in front of the old concrete wall beside the last roundabout
        t = k / 11
        plant('thicket', -440.4 + 20.4 * t, -206.4 + 17.4 * t, rng.uniform(1.0, 1.35), 0.1, spacing=0.05, crowded=True)
    # The front gardens of Prusa 27 and 29.
    s = WEST.locate(*DOOR)[0]
    for t in (1.6, 2.7, 3.9, 5.0, -7.4, -8.7, -10.2, -11.6, -13.0, -14.6, -16.2, -17.4):
        plant(('roses', 'flowers', 'shrub')[int(abs(t) * 2) % 3], *WEST.at(s + t, 11.3 + rng.uniform(-0.3, 0.5))[:2], rng.uniform(0.75, 1.05), 0.2, spacing=0.1, crowded=True)
    plant('ball', -357.4, -144.8, 1.0, 0.2, spacing=0.1, crowded=True)
    plant('thuja', *WEST.at(s - 5.6, 11.4)[:2], 0.55, 0.2, spacing=0.1, crowded=True)
    scene.put('cabinet', *WEST.at(s + 1.6, 9.9)[:2], math.atan2(0.19, -0.98), tint='e8eaea')
    scene.put('lamp_curved', *WEST.at(s - 12.2, 9.8)[:2], math.atan2(0.19, -0.98))
