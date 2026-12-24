"""The square between the two stations of Mikołów, where every shift starts: Plac 800-lecia with its six bus stands, the old park,
ul. Kolejowa with its car parks and the first houses of ul. Prusa.

Seen in Street View (September 2026) and on the state aerial photo, from which the paths, platforms and beds were traced.
Lawns, parking spaces and houses come from the map.
"""
import math
import random

import shapely
from shapely.affinity import translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from dworzec_around import furnish_around, lay_around, mark_underpass
from dworzec_hall import station
from dworzec_houses import LOOKS, WITHOUT, yard_building
from dworzec_rail import build_railway, furnish_railway, lay_railway
from dworzec_yard import furnish_station, lay_station
from floor import WHITE, Floor, offset_line, polygon_at, scattered
from kit_station import tone
from land import Street
from plots import lines_in
from quarter import Quarter

AREA = Polygon([(-262, -440), (-240, -448), (-206, -500), (-172, -512), (-126, -513), (-126, -470), (-134, -420), (-176, -396), (-186, -392), (-150, -350), (-150, -290), (-160, -262), (-140, -215), (-128, -196), (-142, -150), (-146, -112), (-200, -98), (-262, -84),
                (-300, -96), (-352, -100), (-392, -128), (-418, -146), (-432, -196), (-419.3, -240.3), (-343.9, -327.2), (-307.7, -380.1), (-292, -416), (-282, -434)])

# -- the bus station -------------------------------------------------------------------------------
ISLAND = [(-297.1, -194.6), (-295.5, -196.6), (-289.1, -202.8), (-282.2, -210.1), (-280.6, -211.6), (-278.75, -213.1), (-276.25, -214.7), (-274.7, -215.25), (-273.4, -215.2), (-272.9, -214.5), (-273.1, -213.6), (-274.4, -211.9),
          (-280, -206.4), (-287.2, -200.3), (-291.25, -195.3), (-292.8, -193.75), (-294.4, -193), (-295.9, -192.9), (-297, -193.4)]
ISLANDS = (0.0, 11.0, 22.1, 33.4)          # four islands of the same shape, so many metres further east
STAND_5 = [(-287.3, -184.4), (-262.3, -184.4), (-262.3, -179), (-276.6, -179), (-276.6, -181.9), (-287.3, -181.9)]
STAND_6 = [(-251.5, -190.4), (-236.5, -205.6), (-233.6, -202.8), (-234.7, -201.2), (-245.1, -189.3), (-247.3, -187)]
BUSES = Polygon([(-302.2, -181.9), (-310, -187.5), (-303.75, -197.5), (-297.2, -205.1), (-280, -222.8), (-278.75, -223.25), (-260.6, -222.8), (-256.9, -223.6), (-253.9, -226.25), (-251.1, -229.4), (-249.8, -233.75), (-250.4, -236.9),
                 (-251.4, -238.1), (-250.5, -241), (-236, -227), (-221, -213), (-210, -204), (-207, -190), (-214.4, -190), (-213.1, -193.75), (-213.75, -198.75), (-216.25, -203.1), (-220, -206.9), (-225, -208.5), (-231.25, -208.1),
                 (-234.4, -207.2), (-238.1, -204.1), (-247.2, -195), (-253.75, -188.1), (-256.25, -186.6), (-260, -185), (-262.5, -184.5), (-300, -184.5)])
ALONG = (0.7124, -0.7018)          # the direction of the islands, towards ul. Kolejowa
ACROSS = (-0.7018, -0.7124)        # towards the side where people get on

# -- paths: points, width, length of a field -------------------------------------------------------
PROMENADES = [
    ([(-272, -235), (-262, -231), (-254, -228.5)], 2.3, 4.3), ([(-281, -224.4), (-298.5, -206.4)], 2.4, 4.3),
    ([(-302.2, -251), (-296.9, -242.4), (-291.9, -237.4), (-290, -234.9), (-289.4, -230.5), (-289.3, -228), (-291, -224.5), (-294.5, -219.5), (-297.2, -215.8)], 1.9, 4.3), ([(-277, -241), (-271, -253)], 2.2, 4.3),
    ([(-302.2, -182), (-291.9, -175.1), (-285, -172), (-276.2, -173.2), (-266.2, -174.8), (-256.9, -176.7), (-247.5, -177.9), (-241.2, -178.9), (-235.6, -181.4), (-230, -185.1), (-225, -188.1), (-218.75, -193.1), (-215.4, -196.25),
      (-215.2, -200), (-217, -204), (-221, -207.2)], 1.8, 4.0),
]
CYCLEWAYS = [
    ([(-302, -246.5), (-296.5, -238.5), (-292.8, -232.5), (-291.2, -228), (-292.5, -223), (-296, -215), (-299.5, -207.5), (-304, -199.5), (-308.5, -190), (-309.5, -186)], 2.0),
    ([(-303.5, -180.5), (-291.5, -173.2), (-286, -171.4), (-276, -171.2), (-256.5, -174.4), (-245, -176), (-238, -177.6), (-229.4, -183.4), (-223.1, -187.8), (-217.5, -189.7)], 2.2),
]
# Beyond the outer edge of the bend of ul. Kolejowa, which the game rounds off.
BEND = [(-282.8, -275.5), (-282.7, -274.25), (-282.65, -272.75), (-282.35, -271.25), (-281.75, -269.85), (-280.9, -268.6), (-279.2, -266.9), (-283, -265), (-287, -276)]
# The way from the bend of ul. Kolejowa past the bike shelter to the station.
ACCESS = [(-280, -281), (-283.9, -277.5), (-285.6, -273.6), (-287.5, -271.1), (-294.4, -265.5), (-298.1, -262.7), (-298.1, -267.4), (-293.75, -274.25), (-291.0, -279.5), (-298.6, -280.5), (-301.6, -274.6), (-311.9, -254.3), (-317.6, -244.0),
          (-312.4, -236.5), (-309.2, -231.0), (-307.6, -220.4), (-304.6, -221.0), (-303.6, -240.0), (-302.4, -252.6), (-296.5, -256.0), (-290.9, -259.7), (-285.6, -264.6), (-279.5, -266.5)]
STATION_LANE = [(-310.1, -220.4), (-311, -213.6), (-313, -208.2), (-330.7, -183.6), (-339, -173.6), (-340.9, -171.6)]

# -- colours ---------------------------------------------------------------------------------------
PALE, SETTS, DARK_PAVERS = 'Pavers:c6c2b9', 'Setts:b3ada0', 'Pavers:85827d'
BUS_ASPHALT, CYCLE_ASPHALT, LANE_ASPHALT = 'Asphalt:989894', 'Asphalt:8f8e8a', 'Asphalt:66686a'
BAY, AISLE, WALK, YARD = 'Pavers:a9746a', 'Pavers:aeaba3', 'Pavers:c6b387', 'Asphalt:97948d'
GREY_BAY, BLUE, RED = 'Pavers:918f8a', 'Pavers:2f62b0', 'Plain:a8574c'
GRASS = 'Grass:ffffff'
# How high the layers of the ground lie, from the top down. Each reaches a little under the ones above it.
PATH, PARKING, ROAD, TRACK, BED, LAWN, PAVEMENT, GROUND, BASE = (0.088 - 0.007 * k for k in range(9))


def on(points, dx=0.0, dz=0.0):
    return points if isinstance(points, Polygon) else Polygon([(x + dx, z + dz) for x, z in points]).buffer(0)


def path(points, wide):
    return LineString(points).buffer(wide / 2, cap_style='flat', join_style='mitre', mitre_limit=2)


def facing(dx, dz):
    """The turn that makes a kit part look in a direction."""
    return math.atan2(dx, dz)


class Station(Quarter):
    """The square has no gardens; all of its ground is laid out by hand."""

    def lay_out(self):
        scene, land = self.scene, self.land
        self.plots = []
        self.kolejowa = Street('Kolejowa', [(-198.1, -197.4), (-217.8, -214.2), (-233.6, -229.2), (-279.7, -272.1), (-276.9, -285.5), (-177.4, -497.9)])
        self.north = Street('Prusa north', [(-303.6, -163.9), (-268.8, -165.8), (-224.4, -175.4), (-210, -184.2)])
        self.south = Street('Prusa south', [(-306.1, -150.6), (-231.3, -163), (-221.2, -166.2), (-206.1, -172.2)])
        self.miarki = Street('Miarki', [(-311.5, -146.2), (-285.7, -99.7)])
        rings = [Polygon(lawn.exterior).buffer(8.0) for lawn in land.lawns if lawn.intersects(self.area)]
        lanes = unary_union([line.buffer(r['width'] / 2 + 0.2) for r, line in self.roads if '800' in r['name']])
        self.asphalt = unary_union([line.buffer(r['width'] / 2, quad_segs=6) for r, line in self.roads if '800' not in r['name'] and 'ring' not in r] + rings).difference(Polygon(BEND))
        # The game keeps its roads. Its sidewalks stay, too, except along ul. Kolejowa, south of ul. Prusa and across the mouths of the bus station.
        self.own = unary_union([lanes, path([(-306.5, -184.3), (-313.5, -173.5)], 9.4), self.kolejowa.strip(9, 420, 0, 6.6), self.kolejowa.strip(30, 420, 0, -6.6), Street('', [(-217.8, -214.2), (-206.7, -192.1)]).strip(-2, 17, 0, 6.6),
                                self.south.strip(13, 92, 0, 6.6), self.miarki.strip(6, 60, 0, -6.8), Polygon([(-292, -286), (-276, -286), (-272, -262), (-282, -257), (-296, -266)])])
        self.walks = walks = land.street_area.intersection(self.area).difference(self.asphalt).difference(self.own)
        self.built = unary_union([h.poly for h in self.houses] + [land.landmarks.intersection(self.area)])
        ground = self.area.difference(unary_union([self.asphalt, walks]).buffer(-0.1)).difference(self.built).buffer(0)
        scene.paved.append(ground)
        self.floor = Floor(scene, 'dworzec ground', ground)
        self.areas = land.osm['areas']
        self.bays = [Polygon(p['pts']).buffer(0) for p in land.osm['infra'] if p['cls'] == 'parking_space' and len(p['pts']) > 3 and self.area.contains(Point(p['pts'][0]))]
        self.rng = random.Random('dworzec')
        scene.replaced.append(unary_union([self.area, *(h.poly.buffer(2.5) for h in self.houses)]))

    def s(self, x, z):
        """How far along ul. Kolejowa a point lies."""
        return self.kolejowa.locate(x, z)[0]

    def bed(self, x, z):
        """The lawn or flower bed on the map that contains a point."""
        return polygon_at(self.areas, x, z)

    def infra(self, kind, x, z):
        """The outline of something mapped, such as a car park, that contains a point or lies nearest to it."""
        found = [Polygon(a['pts']).buffer(0) for a in self.land.osm['infra'] if a['cls'] == kind and len(a['pts']) > 3]
        return min(found, key=lambda g: (g.distance(Point(x, z)), g.area))

    def solid(self, x, z, yaw, half, high, off=0.0):
        """Something with a wall that stops the taxi: `half` its length along the part's own x axis, `off` metres towards its front."""
        ux, uz = math.cos(yaw), -math.sin(yaw)
        cx, cz = x + math.sin(yaw) * off, z + math.cos(yaw) * off
        self.scene.fences.boxes.append((cx - ux * half, cz - uz * half, cx + ux * half, cz + uz * half, high))

    def tree(self, kind, x, z, size=1.0, tint=None, girth=0.3):
        """An old tree whose trunk stops the taxi."""
        if self.scene.plant(kind, x, z, size, tint=tint, force=True) and girth:
            self.scene.fences.boxes.append((x - girth, z, x + girth, z, 3.0))


def build(scene):
    prusa = Street('Prusa north', [(-210, -184.2), (-224.4, -175.4), (-268.8, -165.8), (-303.6, -163.9)])
    kolejowa = Street('Kolejowa', [(-217.8, -214.2), (-279.7, -272.1), (-276.9, -285.5), (-203.0, -442.0)])
    q = Station(scene, 'dworzec', [kolejowa, prusa], LOOKS, area=AREA, without=WITHOUT)
    build_railway(q)
    q.raise_houses(yard_building)
    station(q)
    q.lay_out()
    lay_railway(q)
    lay_station(q)
    platforms(q)
    paths(q)
    median(q)
    car_parks(q)
    greens(q)
    lay_around(q)
    rest(q)
    roundabouts(q)
    kerbs(q)
    markings(q)
    road_markings(q)
    mark_underpass(q)
    bus_furniture(q)
    park_furniture(q)
    street_furniture(q)
    signs(q)
    trees(q)
    cars(q)
    yards(q)
    phone_mast(q)
    furnish_around(q)
    furnish_railway(q)
    furnish_station(q)


# -- the ground, from the top down -------------------------------------------------------------------

def platforms(q):
    """The islands and platforms where the buses stop, with a pale kerb and a yellow line for the blind."""
    f = q.floor
    for dx in ISLANDS:
        f.raised(on(ISLAND, dx), DARK_PAVERS, side='c9c6bd')
        boarding(f, (-295.2 + dx, -196.3), (-279.4 + dx, -211.9), (0.7018, 0.7124))
    f.raised(on(STAND_5), DARK_PAVERS, side='c9c6bd')
    boarding(f, (-286.6, -184.4), (-263, -184.4), (0, 1))
    f.raised(on(STAND_6), DARK_PAVERS, side='c9c6bd')
    boarding(f, (-250.9, -190.2), (-237.2, -204.2), (0.7146, 0.6995))


def boarding(f, a, b, inward):
    """The edge where people get on: a pale strip and a yellow line that can be felt underfoot, ending in a T."""
    def shifted(near, far, s0=0.0, s1=1.0):
        p, q = [(a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s) for s in (s0, s1)]
        return Polygon([(x + inward[0] * d, z + inward[1] * d) for (x, z), d in ((p, near), (q, near), (q, far), (p, far))])
    high = 0.142
    f.scene.pave(f.marks, shifted(0.24, 0.72), 'Plain:c9c6bd', high)
    f.scene.pave(f.marks, shifted(0.98, 1.24), 'Plain:cdb24a', high)
    n = math.dist(a, b)
    f.scene.pave(f.marks, shifted(1.24, 2.2, 0.0, 0.3 / n), 'Plain:cdb24a', high)


def paths(q):
    """Stairs, the ramp, and the promenades with their pale fields."""
    f, street = q.floor, q.kolejowa
    f.steps((-257.3, -181.9), (-256.5, -177.9), 5.4, 8)
    f.steps((-281.2, -181.9), (-281.0, -174.3), 1.7, 12)
    f.runner([(-254.6, -183.7), (-249.8, -183.6), (-245.5, -182.7), (-241.2, -180.7), (-238.6, -179.8)], 1.9, 3.2, lift=PATH)
    for points, wide, field in PROMENADES:
        f.runner(points, wide, field, lift=PATH)
    whole = sum(START['bays'])
    for points, wide, field in (
        ([(-253.0, -229.9), (-251.6, -234.4), (-252.9, -238.6)], 2.2, 3.0), (street.beside(q.s(-250.8, -239.6), q.s(-272.4, -259.8), -7.0).coords, 1.9, 4.3),          # the corner of the park and the taxi rank
        ([in_start(-3.4, 6.05), in_start(whole + 3.2, 5.95)], 1.7, 2.9), ([in_start(whole + 1.3, 5.0), in_start(whole + 1.3, 0.1)], 2.2, 2.5),          # around the car park of Kolejowa 2
        (street.beside(q.s(-261.4, -255.0), q.s(-277.0, -269.6), 4.7).coords, 2.2, 4.3), (street.beside(q.s(-203.5, -201.7), q.s(-229.8, -225.2), 7.2).coords, 2.3, 4.3),
        (q.south.beside(q.south.locate(-290, -150)[0], q.south.locate(-219, -163)[0], 6.1).coords, 4.2, 4.6), (q.miarki.beside(9, 58, -6.5).coords, 3.4, 4.2),          # south of ul. Prusa and along ul. Miarki
    ):
        f.runner(points, wide, field, lift=PATH)
    f.lay(Point(-280.4, -232.9).buffer(1.3), 'Setts:8d877b', PARKING)
    f.lay(q.bed(-280.4, -232.9), SETTS, ROAD)


def median(q):
    """Between the two carriageways of ul. Prusa: setts at both ends, refuges at the crossings and a planted strip with a railing."""
    f, m = q.floor, q.scene.model('dworzec median kerbs', 'ground', 'near')
    gap = Polygon([*q.north.line.coords, *reversed(q.south.line.coords)]).difference(q.asphalt).buffer(-0.05)
    q.beds = gap.intersection(box(-275.8, -190, -224.2, -150))
    f.cushion(q.beds.intersection(box(-252, -190, -243, -150)).intersection(q.north.strip(0, 120, 3.6, 5.1)), '7d3632', 0.62, 1.0)
    f.cushion(q.beds.intersection(box(-241, -190, -226, -150)).buffer(-0.35), '7c8746', 0.2, 1.0)
    f.cushion(q.beds.intersection(box(-274.5, -190, -257, -150)).buffer(-0.35), '86854a', 0.22, 1.0)
    f.lay(q.beds, 'Litter:94644f', BED)
    f.lay(gap.intersection(unary_union([box(-291.5, -190, -275.8, -150), box(-224.2, -190, -217.6, -150)])), PALE, BED)
    f.lay(gap, 'Setts:a9a59b', BED)
    for part in shapely.get_parts(gap):
        q.kerb(m, LineString(part.exterior.coords), 'c4c1b9', 0.13)
    q.scene.fence(q.scene.model('dworzec railings'), LineString([(-225.4, -170.3), (-236.7, -167.4), (-259.4, -163.0), (-274.8, -160.7)]), 'panel=Hoops:26282b high=0.95 step=2')


def disc(x, z, r):
    return Point(x, z).buffer(r, quad_segs=6)


def roundabouts(q):
    """Shrubs in fields of green and dark red in the middle of both roundabouts, on the islands that the game draws."""
    f = q.floor
    green, dark, wine = '7f9440', '55683a', '86332f'

    def beds(cx, cz, r, fields):
        left = disc(cx, cz, r)
        for ring, colour, high, every in fields:
            shape = left if ring is None else left.intersection(Polygon([(cx + x, cz + z) for x, z in ring]).buffer(0))
            left = left.difference(shape).buffer(0)
            if colour is None:
                f.lay_over(shape, 'Gravel:cfc8b6')
            else:
                f.cushion(shape.buffer(-0.12), colour, high, every, claim=False)
    beds(-195.4, -183.5, 9.3, [
        ([(-10, -3.4), (-6.4, -2.3), (-2.5, -1.1), (0.6, -1.6), (3.7, -2.5), (10, -3.4), (10, 2.6), (6.9, 1.6), (4.4, 0.3), (1.2, 0), (-1.9, 1.2), (-5, 1.6), (-10, 2.0)], dark, 0.3, 1.1),
        ([(2.2, -2.2), (5, -8), (9, -10), (12, -6), (10, -2.8), (3.7, -2.4)], wine, 0.75, 1.3), ([(-10, 1.9), (-5, 1.5), (-1.7, 1.1), (-2.8, 4), (-5.6, 7.4), (-9.5, 10), (-12, 6)], wine, 0.75, 1.3), (None, green, 0.85, 1.6)])
    beds(-319.1, -159.4, 9.3, [
        ([(-9.8, -0.5), (-9.8, -4), (-7.8, -7), (-4, -8), (-2.4, -6), (-4.9, -1.5)], '8f8c36', 0.6, 1.3), ([(-2.9, -6.6), (2.6, -5.6), (3.3, -3), (-3.4, -0.75), (-4.9, -1.5)], wine, 0.7, 1.2),
        ([(-9, 1.0), (-3.4, 0.1), (2.9, -2.75), (9, -1.6), (9, 0.4), (3.5, -0.4), (-1.5, 2.25), (-6.4, 3.8)], dark, 0.35, 1.1), ([(1, 0.1), (3.9, 6.4), (1, 7.2), (-2.9, 3.6)], wine, 0.7, 1.2),
        ([(9.6, 0.3), (9.6, 4), (5.2, 8), (3.9, 6), (7.25, 0.6)], '8f8c36', 0.6, 1.3), (None, None, 0, 0)])
    beds(-442.3, -229.4, 8.4, [([(-6.8, 0.4), (-5, 1.2), (-2.6, 0.9), (0, -0.4), (3, -1.7), (6.6, -1.6), (6.9, 0.8), (3.6, 0.4), (0.6, 1.4), (-2.6, 2.3), (-6.6, 1.7)], dark, 0.4, 1.1), (None, None, 0, 0)])          # beyond the viaduct
    for x, z in ((-324.2, -157.4), (-322.6, -153.6), (-313.4, -163.4), (-311.9, -161.0), (-314.0, -155.6), (-321.0, -152.0), (-316.2, -166.6)):
        q.scene.put('grass', x, z, x, 1.3, 'e0d8a0', lift=0.1)


START = dict(origin=(-238.76, -238.78), along=(-0.73206, -0.68124), inward=(0.68124, -0.73206), bays=(3.6, *[2.6] * 7), deep=5.1)


def in_start(s, d):
    """A point of the car park where the shift starts: `s` metres along the street from its blue bay, `d` metres away from the street."""
    (ox, oz), (ax, az), (nx, nz) = START['origin'], START['along'], START['inward']
    return ox + ax * s + nx * d, oz + az * s + nz * d


def car_parks(q):
    """The parking bays: where the shift starts, the taxi rank, and the two long car parks for people who take the train."""
    f, street = q.floor, q.kolejowa
    whole = sum(START['bays'])
    # The car park of Kolejowa 2. The taxi starts in its fourth bay.
    f.lay(Polygon([in_start(s, d) for s, d in ((0.1, -0.1), (3.6, -0.1), (3.6, 5.1), (0.1, 5.1))]), BLUE, PARKING)
    f.lay(Polygon([in_start(s, d) for s, d in ((0, -0.15), (whole, -0.15), (whole, 5.1), (0, 5.1))]), GREY_BAY, ROAD)
    # The taxi rank on both sides of the street.
    q.rank = [(q.s(-252.4, -241.1), q.s(-271.0, -257.4), -1, 4), (q.s(-212.0, -208.5), q.s(-228.6, -224.0), 1, 3)]
    for a, b, side, _ in q.rank:
        f.lay(street.strip(a, b, side * 3.4, side * 5.95), GREY_BAY, PARKING)
    # Park and ride.
    lots = [q.infra('parking', *p) for p in ((-240.5, -333.4), (-263.7, -343.7))]
    q.stalls = [b for b in q.bays if any(lot.buffer(0.5).contains(b.centroid) for lot in lots)]
    q.blue = [b for b in q.stalls if any(b.distance(Point(p)) < 1.4 for p in ((-242.5, -319), (-243.8, -316.2), (-296.6, -283), (-316.6, -238.6), (-313.6, -236.7), (-311.6, -258.6)))]
    f.lay(unary_union(q.blue), BLUE, PARKING)
    f.lay(unary_union(q.stalls), BAY, PARKING)
    q.access = on(ACCESS).buffer(0)
    q.aisles = unary_union([*lots, path([(-240.5, -333.4), (-263.7, -343.7)], 6.0)])
    f.lay(q.access, BUS_ASPHALT, TRACK)
    f.lay(q.aisles, AISLE, TRACK)


def greens(q):
    """The bus station's asphalt, cycle paths, beds and lawns."""
    f = q.floor
    f.lay(unary_union([BUSES, path([(-306.5, -184.3), (-313.5, -173.5)], 8.4)]), BUS_ASPHALT, ROAD)
    f.lay(path([(-218, -189.7), (-213.1, -193.1)], 2.2), 'Asphalt:a85a50', TRACK)
    for points, wide in CYCLEWAYS:
        f.lay(path(points, wide), CYCLE_ASPHALT, TRACK)
    f.lay(path(STATION_LANE, 4.0), LANE_ASPHALT, TRACK)
    # The slope towards ul. Prusa.
    f.cushion(box(-284.0, -181.6, -282.2, -174.0), '7d9a3e', 0.7, 1.0)
    f.cushion(box(-280.1, -181.6, -278.6, -173.6), '7d9a3e', 0.7, 1.0)
    f.lay(q.bed(-286.8, -177.1), 'Gravel:cfc8b6', BED)
    f.cushion(q.bed(-270, -177.7).intersection(box(-276.4, -190, -262.0, -170)), '8c3f3a', 0.55)
    f.cushion(q.bed(-270, -177.7), '86a043', 0.6)
    f.cushion(q.bed(-270.5, -170.1), '8c9c44', 0.55)
    f.cushion(q.bed(-198.1, -204.1), 'a8904c', 0.4, 1.0)          # in front of Prusa 4
    large = q.bed(-231.4, -192.3)
    f.cushion(large.intersection(path([(-247.2, -185.6), (-233.2, -200.6), (-228.6, -203.6)], 4.4)), '8c3f3a', 0.6)
    f.lay(large.intersection(unary_union([Point(-229.6, -196.0).buffer(5.2), Point(-238.6, -185.6).buffer(4.4)])), GRASS, BED)
    f.lay(large, 'Litter:93816b', LAWN)
    f.cushion(q.bed(-298.8, -174.2).intersection(path([(-303.8, -179.6), (-282.8, -168.2)], 3.2)), 'a5a843', 0.9)
    # A laurel hedge above the ramp and low shrubs between the cycle path and ul. Prusa.
    f.cushion(path([(-253.6, -186.0), (-249.6, -186.1), (-244.8, -185.2), (-239.6, -183.0)], 1.7), '86a53a', 1.0, 0.9, tufts=0.9)
    f.cushion(path([(-279.4, -170.9), (-266.0, -173.1), (-256.4, -174.9)], 1.5), '8fa04a', 0.5, 1.1)
    # The park.
    for p in ((-267.8, -230.2), (-269.2, -223.7), (-285.5, -225.2), (-294.9, -211.4)):
        f.cushion(q.bed(*p), '86964a', 0.35, 1.3)
    park = unary_union([q.bed(*p) for p in ((-268.3, -241.2), (-288.2, -245.9))])
    border = park.difference(park.buffer(-1.9)).difference(path([(-277, -241), (-271, -253)], 4.4))
    f.cushion(border, '8a9648', 0.32, 1.25, tufts=0.6)
    f.lay(park, 'Litter:8d8462', BED)
    f.lay(unary_union([q.bed(*p) for p in ((-300.1, -234.4), (-309.6, -203.6))]), 'Litter:7f7d57', BED)
    for p in ((-255.3, -254.4), (-270.6, -274.9), (-261.2, -269.8), (-279, -262.7)):
        f.cushion(q.bed(*p), 'a09a52', 0.32, 1.25)
    for p in ((-220.9, -353.9), (-226.6, -377.3), (-249.6, -329.3), (-238.8, -324.3), (-243, -343.6), (-232.4, -337.9)):
        f.cushion(q.bed(*p), '9aa446', 0.5)
    for p in ((-247.7, -179.9), (-229.8, -178), (-224.1, -162.6), (-208.7, -166.8), (-219.3, -184.2), (-214.2, -194), (-219.6, -133.8), (-190.6, -137.5), (-164.4, -187.8), (-176.8, -171.7), (-156.1, -174.4),
              (-298.8, -174.2), (-251, -281.1), (-235.1, -315.7), (-218.7, -352.1), (-252.9, -392), (-196.8, -294.3), (-316.4, -263.8), (-363.3, -197.3), (-344.5, -221.2), (-334, -175.3), (-335.3, -146.1)):
        f.lay(q.bed(*p), GRASS, LAWN)


# Grounds whose edge does not follow the map: outline, look and layer.
SQUARE = [(-312, -181), (-318, -199), (-306, -214), (-303, -246), (-302, -252), (-292, -258), (-285.6, -265), (-279.4, -267.4), (-262, -256), (-232, -228), (-214, -210), (-205, -186), (-232, -170), (-270, -160), (-306, -170)]
CORNER = [(-256.5, -262.5), (-255.9, -266.4), (-238.4, -248.6), (-229.0, -242.6), (-231.6, -239.6), (-233.6, -237.6), (-236.2, -235.6), (-240.6, -237.8), (-258.6, -254.6)]          # in front of Kolejowa 2
GROUNDS = [
    (CORNER, PALE, PAVEMENT),
    ([(-222.5, -249.0), (-233.0, -239.6), (-237.0, -238.4), (-231.0, -230.6), (-226.5, -235.6), (-216.0, -247.2), (-203.0, -262.2), (-186.0, -281.5), (-190.6, -285.2), (-207.6, -266.0)], 'Asphalt:8f8d88', GROUND + 0.004),          # the lane beside Kolejowa 2
    ([(-229.6, -231.6), (-228.2, -234.6), (-226.0, -236.4), (-221.4, -231.4), (-225.0, -227.0)], PALE, GROUND + 0.004),          # the corner opposite
    ([(-226.5, -234.6), (-203.2, -213.0), (-196.5, -206.5), (-199.5, -204.0), (-229.5, -231.6)], GRASS, GROUND + 0.003),          # the strip with the notice boards
    ([(-203.4, -217.2), (-196.4, -212.6), (-177.0, -199.8), (-172.6, -198.4), (-168.0, -190.6), (-180.0, -194.6), (-190.4, -200.6), (-199.6, -204.2), (-204.4, -209.0)], PALE, GROUND + 0.004),          # in front of Prusa 4
    ([(-231.6, -237.6), (-226.5, -234.6), (-203.2, -213.0), (-199.4, -218), (-175, -221), (-150, -214), (-140, -215), (-160, -262), (-182, -274), (-200, -268), (-222.8, -249.4)], YARD, GROUND),
    ([(-222.8, -249.4), (-200, -268), (-182, -274), (-160, -262), (-150, -290), (-150, -350), (-186, -392), (-206, -380), (-232, -329), (-252, -290), (-257, -271), (-251, -266)], 'Slabs:b9b2a4', GROUND - 0.004),
    # The yards behind ul. Prusa and ul. Miarki.
    ([(-270.6, -145.5), (-256.2, -148.4), (-256.4, -140), (-251.9, -138.1), (-245, -133.7), (-238.1, -139.4), (-231.2, -136.2), (-226.2, -128.7), (-222.5, -121.2), (-212.5, -118.7), (-196.9, -120), (-196.2, -110), (-210, -110), (-220, -112.5),
      (-228.5, -114), (-237.5, -126.2), (-270, -101.2), (-265.6, -116.2), (-275, -132.5), (-268, -135)], 'Pavers:a8a198', GROUND),
    ([(-306, -146), (-298.6, -141.0), (-279, -110), (-266, -96), (-262, -86), (-282, -96), (-300, -128)], PALE, GROUND),
    ([(-352, -148), (-326.4, -141.4), (-321.4, -138.6), (-321.6, -131.4), (-329, -136.6), (-352, -140.8)], PALE, GROUND),          # in front of Prusa 25
]


def rest(q):
    """What the finer layers have left: pavements around the car parks, yards, and grass."""
    f, south = q.floor, q.south
    f.lay(on(SQUARE), PALE, PAVEMENT)
    f.lay(unary_union([q.aisles.buffer(3.2).intersection(Polygon([(-318, -238), (-330, -260), (-300, -410), (-200, -430), (-222, -330), (-248, -279), (-262, -262), (-283, -270), (-298, -262)])),
                       Polygon([(-283.4, -282), (-283.4, -270), (-298.2, -262.4), (-298.4, -267.4), (-291.0, -282)])]), WALK, PAVEMENT)
    f.lay(south.strip(12, 92, 3.5, 11.6).difference(box(-256.2, -149, -244.5, -140)), PALE, PAVEMENT)
    for outline, text, lift in GROUNDS:
        f.lay(on(outline), text, lift)
    f.lay(q.area, GRASS, BASE)
    q.scene.pave(f.m, unary_union([q.asphalt, q.walks]).intersection(q.area), 'Asphalt:6a6e70', 0.02)          # the joints between the roads of the game would let the grass shine through


def kerbs(q):
    """Kerbs wherever the game's own sidewalks are gone, open where bays and side roads begin."""
    street = q.kolejowa
    m = q.scene.model('dworzec kerbs', 'ground', 'near')
    whole = sum(START['bays'])
    gaps = [on(BUSES).buffer(-0.4), path([(-306.5, -184.3), (-313.5, -173.5)], 9.4), q.access.buffer(0.1), q.aisles.buffer(0.1),
            Polygon([in_start(s, d) for s, d in ((-0.1, -1), (whole + 0.1, -1), (whole + 0.1, 3), (-0.1, 3))]), Polygon([(-238.6, -241.4), (-228.0, -231.4), (-222, -238), (-232, -248)])]
    gaps += [street.strip(a, b, side * 3, side * 5) for a, b, side, _ in q.rank]
    for line in lines_in(q.asphalt.boundary.intersection(q.own.buffer(0.2)).difference(unary_union(gaps))):
        q.kerb(m, line, 'c4c1b9', 0.1)
    edge = unary_union([on(BUSES), path([(-306.5, -184.3), (-313.5, -173.5)], 8.4)]).boundary.difference(q.asphalt.buffer(0.3)).difference(unary_union([on(STAND_5).buffer(0.2), on(STAND_6).buffer(0.2)]))
    for line in lines_in(edge):          # around the bus station
        q.kerb(m, line, 'c4c1b9', 0.12)
    for line in lines_in(q.access.boundary.difference(unary_union([q.asphalt.buffer(0.3), q.aisles.buffer(0.3), *q.stalls, path(STATION_LANE, 5), box(-301.8, -290, -290.8, -278)]).buffer(0.1))):
        q.kerb(m, line, 'b9b6ae', 0.1)
    for a, b, side, _ in q.rank:          # around the bays of the taxi rank and the car park
        q.kerb(m, LineString([street.at(s, side * d)[:2] for s, d in ((a, 3.5), (a, 5.95), (b, 5.95), (b, 3.5))]), 'c4c1b9', 0.12)
    q.kerb(m, LineString([in_start(whole, 0), in_start(whole, 5.1), in_start(0, 5.1), in_start(0, 0)]), 'c4c1b9', 0.12)


# -- markings ----------------------------------------------------------------------------------------

def markings(q):
    f = q.floor
    f.teeth((-250.1, -238.6), (-234.6, -225.0), (0.681, -0.732), 1.75, wide=1.0, long=1.25)
    # Crossings between the islands and to the lower platform.
    for x, z, half in ((-300.2, -196.3, 4.2), (-290.0, -194.4, 2.7), (-278.8, -194.4, 2.7), (-267.4, -194.4, 2.7)):
        d = ACROSS if x < -295 else (1.0, 0.0)
        f.zebra((x - d[0] * half, z - d[1] * half), (x + d[0] * half, z + d[1] * half), 3.0, ALONG)
    f.zebra((-260.3, -193.6), (-254.4, -189.2), 3.4, ALONG)
    f.zebra((-294.2, -192.3), (-294.2, -184.9), 4.0, (1, 0))
    # The cycle crossing at the south-west corner.
    red = path([(-311.5, -188.6), (-301.6, -181.4)], 3.2)
    f.scene.pave(f.marks, red, 'Plain:a4483f', 0.09)
    for k in (-1, 1):
        f.line(offset_line(LineString([(-311.5, -188.6), (-301.6, -181.4)]), k * 1.85).coords, 0.45, dash=(0.5, 0.5))
    # The car park where the shift starts.
    s = 0.0
    for wide in (*START['bays'], 0):
        f.line([in_start(s, 0.0), in_start(s, 5.05)], 0.12)
        s += wide
    f.line([in_start(0.12, 0.1), in_start(3.5, 5.0)], 0.12)
    f.line([in_start(3.5, 0.1), in_start(0.12, 5.0)], 0.12)
    wheelchair(f, *in_start(0.95, 1.4), START['along'], 1.25)
    # The taxi rank.
    street = q.kolejowa
    for a, b, side, count in q.rank:
        f.line(street.beside(a, b, side * 3.5).coords, 0.13, dash=(1.0, 1.0))
        for k in range(count + 1):
            t = a + (b - a) * k / count
            f.line([street.at(t, side * 3.5)[:2], street.at(t, side * 5.9)[:2]], 0.12)
            if k < count:
                x, z, ux, uz = street.at(t + (b - a) / count / 2, side * 4.75)
                f.word('TAXI', x, z, (-ux * side, -uz * side), 0.75)
    lines = [LineString(b.exterior.coords) for b in q.stalls]
    f.scene.pave(f.marks, unary_union([g.buffer(0.05, cap_style='flat', join_style='mitre') for g in lines]), 'Plain:cfcac0', 0.07)


def road_markings(q):
    """What is painted on the roads of the game: crossings, lane arrows, the lay-by and the charging bays of ul. Prusa."""
    f, street = q.floor, q.kolejowa
    for road, x, z, half in ((q.north, -279.2, -165.0, 3.7), (q.south, -277.4, -155.4, 3.7), (q.north, -221.6, -177.0, 3.7), (q.south, -218.0, -167.0, 3.7), (street, -271.6, -264.6, 3.5), (street, -276.6, -287.0, 3.5), (street, -207.4, -205.3, 3.5)):
        q.crossing(road, road.locate(x, z)[0], half, None, 3.4)
    s = q.s(-271.6, -264.6)
    f.lay_over(street.strip(s - 4.4, s - 2.2, -3.4, 3.4), RED, 0.075)          # the cycle crossing beside it
    s = q.s(-252.5, -342.5)          # the raised junction of the two car parks
    f.lay_over(street.strip(s - 11.5, s + 11.5, -3.45, 3.45), 'Pavers:b4685c', 0.07)
    for end in (-1, 1):
        q.crossing(street, s + end * 9.4, 3.5, None, 3.4)
    for x, z, ways in ((-296.2, -166.0, 's'), (-296.2, -162.4, 'sl'), (-266.9, -168.2, 's'), (-266.3, -164.6, 'sl'), (-244.0, -172.8, 's'), (-243.2, -169.3, 'sl')):
        s, _ = q.north.locate(x, z)
        _, _, ux, uz = q.north.at(s)
        f.arrow(x, z, (-ux, -uz), ways)
    for x, z in ((-268.4, -157.9), (-248.6, -161.0), (-238.0, -162.8)):
        s, _ = q.south.locate(x, z)
        _, _, ux, uz = q.south.at(s)
        f.arrow(x, z, (ux, uz), 's')
    south = q.south
    f.lay_over(south.strip(south.locate(-268.6, -153)[0], south.locate(-244.4, -157)[0], 1.75, 3.6), GREY_BAY, 0.07)
    a = south.locate(-243.6, -158)[0]
    f.lay_over(south.strip(a, a + 11.6, 1.75, 3.6), 'Pavers:4f9a6c', 0.07)
    for k in range(3):
        f.line([south.at(a + 5.8 * k, off)[:2] for off in (1.75, 3.6)], 0.1, lift=0.08)
        if k < 2:
            for d0, d1 in ((1.75, 3.6), (3.6, 1.75)):
                f.line([south.at(a + 5.8 * k, d0)[:2], south.at(a + 5.8 * (k + 1), d1)[:2]], 0.09, lift=0.08)


def wheelchair(f, x, z, along, size):
    """A seated figure on wheels, reduced to a ring, a back and a leg."""
    ux, uz = along
    vx, vz = uz, -ux
    at = lambda u, v: (x + (ux * u + vx * v) * size, z + (uz * u + vz * v) * size)
    ring = Point(at(0.45, 0.35)).buffer(0.36 * size, quad_segs=3)
    f.scene.pave(f.marks, ring.difference(ring.buffer(-0.1 * size)), WHITE, 0.1)
    f.scene.pave(f.marks, unary_union([LineString([at(0.4, 1.12), at(0.42, 0.62), at(0.82, 0.6), at(0.98, 0.16), at(1.14, 0.2)]).buffer(0.055 * size, cap_style='flat'), Point(at(0.38, 1.27)).buffer(0.11 * size, quad_segs=2)]), WHITE, 0.1)


# -- things that stand around --------------------------------------------------------------------------

def bus_furniture(q):
    put = q.scene.put
    for dx in ISLANDS:
        shelter(q, -284.25 + dx, -204.3, -2.345)
        put('departures', -278.75 + dx, -211.6, -2.345, lift=0.13)
        put('planter', -276.75 + dx, -211.9, 0.4 + dx, lift=0.13)
        put('lamp_curved', -275.9 + dx, -213.1, facing(0.6, -0.8), lift=0.13)
        put('lamp_curved', -294.6 + dx, -194.9, facing(-0.75, 0.66), lift=0.13)
        put('seat', -290.6 + dx, -198.9, -2.345, lift=0.13)
    shelter(q, -270, -181.8, math.pi)
    shelter(q, -240.4, -196.1, -2.345)
    put('departures', -237.0, -203.0, -2.345, lift=0.13)
    put('departures', -263.4, -181.9, math.pi, lift=0.13)
    put('planter', -235.5, -201.4, 1.0, lift=0.13)
    put('seat', -246.3, -190.6, -2.345, lift=0.13)
    put('lamp_twin', -251.2, -187.5, 0.8)
    put('lamp_curved', -284.9, -181.25, math.pi)
    put('ticket_machine', -283.6, -181.2, math.pi, lift=0.13)
    m = q.scene.model('dworzec railings')
    for line in ([(-254.6, -184.75), (-249.8, -184.7), (-245.1, -183.8), (-240.8, -181.8), (-238.2, -180.8)], [(-254.6, -182.65), (-249.8, -182.55), (-245.9, -181.7), (-241.6, -179.7)],
                 [(-257.5, -181.6), (-256.7, -178.1)], [(-256.9, -181.7), (-256.1, -178.2)]):
        q.scene.fence(m, LineString(line), 'panel=Tubes:b9bec0 high=1.0 post=Plain:a9aeb0 step=1.6 wide=0.05')
    for x, z, dx, dz in ((-246.6, -179.3, 0.15, 0.99), (-244.4, -179.7, 0.15, 0.99), (-233.8, -184.3, 0.5, 0.87), (-232.2, -183.3, 0.5, 0.87)):          # on the lawns below
        put('seat', x, z, facing(dx, dz))
    put('slat_bin', -250.4, -179.0)


def shelter(q, x, z, yaw):
    q.scene.put('bus_shelter', x, z, yaw, lift=0.13)
    q.solid(x, z, yaw, 4.7, 2.6, -1.02)
    ux, uz = math.cos(yaw), -math.sin(yaw)
    fx, fz = math.sin(yaw), math.cos(yaw)
    q.scene.fences.boxes.append((x - ux * 4.85 - fx * 0.95, z - uz * 4.85 - fz * 0.95, x - ux * 4.85 + fx * 0.9, z - uz * 4.85 + fz * 0.9, 2.6))


def park_furniture(q):
    put, scene = q.scene.put, q.scene
    m = scene.model('dworzec monument')
    y = q.land.height(-280.4, -232.9)
    m.place(-280.4, y, -232.9, 2.4)
    m.paint('Concrete', 'a5a49e')
    m.box(-0.9, -0.1, -0.55, 0.9, 0.35, 0.55)
    m.paint('SplitStone', '8a8a86')
    m.box(-0.62, 0.35, -0.38, 0.62, 1.75, 0.3)
    m.paint('Plain', '3c3a36')
    m.quad((-0.4, 0.8, 0.31), (0.4, 0.8, 0.31), (0.4, 1.4, 0.31), (-0.4, 1.4, 0.31))
    m.place()
    q.solid(-280.4, -232.9, 2.4, 0.8, 1.8)
    for x, z, look_x, look_z in ((-268.9, -232.6, -0.35, 0.94), (-275.8, -239.2, -0.5, 0.86), (-270.3, -227.4, 0.3, -0.95), (-264.5, -227.8, 0.3, -0.95), (-264.0, -230.3, -0.3, 0.95), (-260.8, -232.2, -0.3, 0.95), (-282.3, -240.6, 0.2, 0.97),
                                 (-286.0, -238.3, 0.7, 0.7), (-295.6, -209.6, 0.7, 0.71), (-293.8, -211.7, 0.7, 0.71), (-291.9, -213.7, 0.7, 0.71), (-284.8, -222.4, 0.7, 0.71), (-282.9, -224.0, 0.7, 0.71)):
        put('seat', x, z, facing(look_x, look_z))
    for x, z in ((-274.0, -239.8), (-288.0, -236.6), (-262.5, -232.6), (-296.8, -208.2), (-252.6, -181.4), (-259.9, -183.0)):
        put('slat_bin', x, z)
    put('ivy_block', -267.6, -244.6, facing(0.68, -0.73))
    q.solid(-267.6, -244.6, facing(0.68, -0.73), 1.9, 3.0)
    for x, z, yaw in ((-290.2, -218.6, 2.65), (-288.0, -223.1, 2.65), (-301.8, -240.6, 2.24), (-291.2, -274.0, 2.1)):
        put('bike_shelter', x, z, yaw)
        q.solid(x, z, yaw, 2.2, 2.2)
    street = q.kolejowa
    for s in (3.2, 10.4, 15.8):          # beside the taxi rank
        x, z, *_ = street.at(q.s(-252.4, -241.1) + s, -8.3)
        put('seat', x, z, facing(0.68, -0.73))
    x, z, *_ = street.at(q.s(-252.4, -241.1) + 12.6, -8.3)
    put('slat_bin', x, z)
    x, z, *_ = street.at(q.s(-271.0, -257.4) + 1.6, -7.4)
    put('departures', x, z, facing(0.68, -0.73))
    put('info_pylon', -302.6, -183.0, facing(-0.3, -0.95))


def street_furniture(q):
    put, street = q.scene.put, q.kolejowa
    put('sign_no_entry', -252.6, -235.0, facing(0.75, -0.66))
    put('lamp_curved', -251.4, -237.6, facing(0.68, -0.73))
    put('lamp_curved', *in_start(-1.6, 0.6), facing(-0.68, 0.73))
    x, z, *_ = street.at(q.s(-252.4, -241.1) - 0.6, -5.8)
    put('sign_taxi', x, z, facing(0.95, -0.3))
    x, z, *_ = street.at(q.s(-271.0, -257.4) + 0.6, -5.8)
    put('sign_taxi_end', x, z, facing(-0.3, -0.95))
    put('sign_parking', *in_start(sum(START['bays']) + 0.6, 0.9), facing(-0.95, -0.3))
    put('lamp_curved', *street.at(q.s(-263.4, -256.8), 5.0)[:2], facing(-0.68, 0.73))
    # The strip in front of the yard opposite the bus station.
    x, z, *_ = street.at(q.s(-228.6, -224.0) + 0.7, 5.7)
    put('sign_taxi', x, z, facing(-0.95, 0.3))
    for p in ((-219.0, -215.2), (-203.6, -202.4)):
        put('lamp_curved', *street.at(q.s(*p), 6.2)[:2], facing(-0.66, 0.75))
    for x, z, size in ((-225.7, -232.0, 1.0), (-220.0, -226.8, 0.8), (-223.0, -229.9, 0.55)):
        put('info_board', x, z, facing(-0.68, 0.73), size)
    put('seat', -214.6, -221.2, facing(-0.68, 0.73))
    put('statue', -212.9, -219.8, facing(-0.68, 0.73), 0.62)
    # Lamps: along ul. Prusa, in both roundabouts, at the car parks and beside the station lane.
    for road, points, off in ((q.north, ((-245.6, -172), (-277.5, -166)), -6.5), (q.south, ((-262.4, -156), (-241.4, -160), (-222.0, -166)), 4.5)):
        for p in points:
            x, z, ux, uz = road.at(road.locate(*p)[0], off)
            k = 1 if off > 0 else -1
            put('lamp_curved', x, z, facing(uz * k, -ux * k))
    for x, z in ((-195.4, -183.7), (-319.6, -159.6)):
        put('lamp_twin', x, z, 0.6, 1.12)
    for x, z, dx, dz in ((-256.2, -350.6, -0.9, -0.45), (-262.6, -336.2, -0.9, -0.45), (-226.5, -377.5, 0.9, 0.45), (-271.7, -308.0, -0.9, -0.45), (-243.4, -326.4, 0.9, 0.45), (-303.4, -250.4, -0.8, -0.6), (-306.0, -231.0, -1.0, 0.0),
                         (-316.6, -209.6, -0.82, 0.57), (-326.8, -194.6, -0.82, 0.57), (-301.2, -167.2, -0.7, 0.7), (-194.1, -162.0, 0.0, -1.0), (-174.8, -192.6, -0.8, 0.6)):
        if not q.land.on_road.contains(Point(x, z)):
            put('lamp_curved', x, z, facing(dx, dz))
    put('ticket_machine', -298.2, -277.4, facing(0.74, 0.67))
    put('cabinet', -265.8, -271.2, facing(0.7, 0.7), 1.0, 'c9cdce')
    put('cabinet', -291.0, -256.4, facing(0.6, -0.8), 1.0, 'e8eaea')
    for x, z in ((-258.4, -150.9), (-238.6, -156.0)):
        put('charger', x, z, facing(0.2, -0.98))
    for x, z, yaw in ((-298.0, -264.6, 0.0), (-307.6, -271.6, 0.0)):
        for k in range(3):
            put('bike_hoop', x - 0.75 * k, z - 0.62 * k, facing(0.68, -0.73))


def signs(q):
    """Road signs, each looking at the traffic it is meant for."""
    put = q.scene.put
    for road, x, z, half in ((q.north, -279.2, -165.0, 3.7), (q.south, -277.4, -155.4, 3.7), (q.north, -221.6, -177.0, 3.7), (q.south, -218.0, -167.0, 3.7), (q.kolejowa, -271.6, -264.6, 3.5), (q.kolejowa, -276.6, -287.0, 3.5), (q.kolejowa, -252.5, -342.5, 3.5)):
        s, _ = road.locate(x, z)
        for way, off in ((1, half + 0.45), (-1, -half - 0.45)):          # on the right-hand side of either direction
            if road is q.north and way > 0 or road is q.south and way < 0:          # one-way: the sign stands on the outer side only
                continue
            px, pz, ux, uz = road.at(s - way * 2.3, off if road is q.kolejowa else off + (2.5 * way if road is q.north else 0.3 * way))
            put('sign_crossing', px, pz, facing(-ux * way, -uz * way))
    for x, z, dx, dz in ((-299.2, -265.0, 0.8, -0.6), (-243.9, -346.3, -0.5, 0.86), (-259.0, -333.6, 0.5, -0.86)):
        put('sign_parking', x, z, facing(dx, dz))
    x, z, *_ = q.kolejowa.at(q.s(-238.6, -233.8), -4.6)
    put('sign_yield', x, z, facing(-0.66, 0.75))


def trees(q):
    """The old maples and ashes of the park, younger trees around them, and the rows along the railway and behind the houses."""
    plant = q.scene.plant
    green, lime, yellow, gold, rust = (tone(c) for c in ('839c48', 'a3ae4e', 'c4b04c', 'd29c42', 'c0743a'))
    for x, z, size, kind, tint in ((-257.2, -265.5, 1.15, 'park_maple', lime), (-277.5, -253.6, 1.0, 'park_maple', green), (-268.75, -245.5, 0.92, 'park_maple', yellow), (-256.9, -240.5, 0.95, 'park_maple', lime),
                                   (-286.9, -244.25, 0.8, 'park_ash', green), (-294.4, -249.25, 0.9, 'park_maple', lime), (-255.6, -234.3, 0.85, 'park_ash', yellow), (-297.4, -254.4, 0.85, 'park_ash', gold), (-289.6, -252.6, 0.9, 'park_ash', lime),
                                   (-292.6, -245.6, 0.9, 'park_ash', green), (-281.4, -259.2, 0.9, 'park_ash', lime), (-303.75, -235.5, 1.2, 'park_maple', green), (-302.5, -218, 1.15, 'park_maple', green), (-304.4, -207.4, 1.05, 'park_maple', yellow),
                                   (-300.6, -227.4, 1.0, 'park_maple', lime), (-249.2, -286.4, 0.8, 'park_maple', yellow), (-258.75, -277.5, 0.8, 'park_ash', lime), (-283.75, -147.6, 0.95, 'park_maple', gold), (-277.6, -147.8, 0.9, 'park_maple', yellow),
                                   (-256.3, -256.6, 0.62, 'park_maple', rust), (-263.75, -238, 0.6, 'park_ash', gold), (-356.25, -214.9, 1.2, 'park_maple', green), (-338.9, -230.6, 1.25, 'park_ash', green)):
        q.tree(kind, x, z, size, tint)
    # The dense row between the car park and the railway.
    row, rng = LineString([(-259.4, -375.4), (-268.2, -354.6), (-278.4, -333.6), (-288.6, -312.4), (-297.4, -293.6), (-300.4, -285.4)]), random.Random('row')
    for k in range(20):
        p = row.interpolate((k + 0.5) / 20, normalized=True)
        x, z = p.x - rng.uniform(-0.8, 1.6), p.y - rng.uniform(-0.6, 0.6)
        kind, size = (('park_maple', 0.56), ('maple', 1.15), ('park_ash', 0.52), ('ash', 1.2))[k % 4]
        colour = (green, lime, yellow, lime, gold, green, rust)[k % 7]
        plant(kind, x, z, size * rng.uniform(0.9, 1.12), 0.2, colour if kind.startswith('park') else None, spacing=0.1, crowded=True)
        plant('thicket', x + 1.2, z + 1.8, rng.uniform(0.9, 1.3), 0.1, spacing=0.05, crowded=True)
    # Around the flats and behind the corner house.
    for x, z, size, kind, tint in ((-227.5, -157.0, 0.62, 'park_maple', lime), (-227.8, -149.6, 0.56, 'park_ash', yellow), (-223.4, -137.5, 0.62, 'park_maple', green), (-216.9, -126.2, 0.66, 'park_maple', lime), (-200.4, -164.4, 0.5, 'park_ash', yellow),
                                   (-192.5, -160.6, 0.6, 'park_maple', gold), (-184.4, -167.0, 0.55, 'park_maple', yellow), (-189.4, -141.2, 0.8, 'park_maple', green), (-198.7, -148.7, 0.5, 'park_ash', lime), (-187.5, -126.5, 0.6, 'park_ash', gold),
                                   (-255.4, -123.7, 0.72, 'park_maple', green), (-262.2, -121.6, 0.66, 'park_maple', green), (-248.7, -130.4, 0.6, 'park_ash', lime), (-225, -108, 0.7, 'park_maple', green), (-219, -103, 0.66, 'park_ash', lime),
                                   (-190, -109, 0.7, 'park_maple', lime), (-182.5, -115, 0.62, 'park_maple', gold), (-172.5, -114, 0.7, 'park_ash', green), (-171.4, -170.6, 0.5, 'park_ash', lime)):
        q.tree(kind, x, z, size, tint, 0.22)
    # Young trees in the beds of the bus station.
    for x, z, size, tint in ((-268.4, -176.9, 0.8, gold), (-265.0, -177.4, 0.72, yellow), (-261.8, -177.9, 0.76, gold), (-243.6, -187.6, 0.7, lime), (-236.4, -188.6, 0.8, lime), (-226.4, -201.6, 0.9, yellow), (-262.8, -146.8, 0.6, lime), (-259.6, -147.4, 0.62, yellow), (-256.9, -147.9, 0.55, lime),
                             (-197.6, -204.3, 0.75, gold)):
        plant('lime', x, z, size, 0.2, tint, spacing=0.2, crowded=True)
    for x, z in ((-262.6, -243.6), (-263.8, -244.7), (-265.0, -245.8), (-260.6, -236.9), (-259.4, -236.3)):
        plant('tall_thuja', x, z, 0.8, 0.2, spacing=0.2, crowded=True)
    for x, z in ((-271.6, -229.4), (-266.6, -227.4), (-262.4, -225.9), (-258.6, -225.4), (-284.6, -226.4)):
        plant('lime', x, z, 0.9, 0.2, lime if x > -265 else green, spacing=0.2, crowded=True)
    # Tall grass with pale ears, in the median and beside the ramp.
    for k in range(13):
        s = q.south.locate(-255.4, -158)[0] + k * 0.95
        x, z, *_ = q.south.at(s, -4.9 + 0.35 * (k % 2))
        q.scene.put('plume', x, z, k * 1.3, 0.8 + 0.12 * (k % 3), 'e4e2cc')
    for x, z in ((-232.4, -181.4), (-230.6, -183.0), (-233.0, -186.6), (-228.4, -190.6), (-231.2, -192.0), (-226.4, -188.2), (-240.6, -189.4)):
        q.scene.put('plume', x, z, x, 0.85, 'd8dcbc')
    q.wood(q.bed(-332.2, -89.1).union(Polygon([(-330, -112), (-306, -118), (-290, -96), (-300, -88), (-345, -88)])), 'maple*2 oak*2 willow birch gold', gap=8.0, deep=40, brush=0.3, near=3.4, seed='miarki')
    q.wood(Polygon([(-352, -122), (-342, -118), (-344, -101), (-400, -104), (-412, -120), (-390, -126)]), 'maple*2 oak ash birch', gap=8.0, deep=60, brush=0, near=3.4, seed='prusa')


def cars(q):
    rng = random.Random('cars')
    for s, kind, tint in ((4.9, 'car_hatch', '7a1f22'), (15.3, 'car_estate', '4e565c'), (17.9, 'car_suv', 'd9dbdc'), (20.5, 'car_saloon', '27406a')):
        x, z = in_start(s, 2.75)
        q.park(x, z, facing(-0.68124, 0.73206) if rng.random() < 0.6 else facing(0.68124, -0.73206), rng, kind, tint)
    for b in q.stalls:
        if rng.random() > (0.2 if any(b is c for c in q.blue) else 0.45):
            continue
        ring = list(b.minimum_rotated_rectangle.exterior.coords)
        long = max(zip(ring, ring[1:]), key=lambda e: math.dist(*e))
        dx, dz = long[1][0] - long[0][0], long[1][1] - long[0][1]
        turn = facing(dx, dz) + (math.pi if rng.random() < 0.4 else 0)
        n, (_, off) = math.hypot(dx, dz), q.kolejowa.locate(b.centroid.x, b.centroid.y)
        k = (0.7 if dx * -0.4245 + dz * -0.9054 > 0 else -0.7) if abs(off) < 9 else 0.0          # the riders on one wheel pass close to the inner rows
        cx, cz = b.centroid.x, b.centroid.y
        if k:
            ax, az, *_ = q.kolejowa.at(q.kolejowa.locate(cx, cz)[0])
            away = math.dist((cx, cz), (ax, az))
            cx, cz = cx + (cx - ax) / away * 0.7, cz + (cz - az) / away * 0.7
        shape = LineString([(cx - dx / n * 2.1, cz - dz / n * 2.1), (cx + dx / n * 2.1, cz + dz / n * 2.1)]).buffer(0.9)
        if not q.land.keep_clear.intersects(shape) and not q.land.on_road.intersects(shape):
            q.park(cx, cz, turn, rng)


def yards(q):
    """Cars in the yards east of ul. Kolejowa and behind ul. Prusa, and the fence along the strip with the notice boards."""
    rng = random.Random('yards')
    east, across = facing(0.68, -0.73), facing(0.73, 0.68)
    rows = (
        (east, ((-209.5, -253.8), (-205, -259), (-201.4, -263), (-197.6, -267))), (across, ((-206.7, -250.3), (-204.5, -252.6), (-202.3, -254.9), (-200.1, -257.1), (-197.9, -259.4), (-195.7, -261.6), (-193.4, -263.9))),
        (across, ((-213.9, -242.5), (-211.8, -244.7), (-209.6, -246.9))), (east, ((-215, -235), (-212.8, -233.2), (-210.6, -231.4), (-208.4, -229.6))),
        (east, ((-203.6, -237.6), (-201.3, -235.5), (-199.0, -233.4), (-205.9, -239.8))), (east, ((-199.8, -242.2), (-197.4, -240.0), (-195.0, -237.8), (-192.6, -235.6))),
        (east, ((-222.3, -259.4), (-220.2, -257.2), (-218.1, -255.0))), (east, ((-217.9, -274.4), (-215.8, -272.2), (-213.7, -270.0))), (0.4, ((-196.4, -300.4), (-193.6, -299.2), (-190.8, -298.0))),
        (1.75, ((-260, -145.6), (-259.4, -141.7), (-237.4, -134.6))), (2.5, ((-252.0, -136.0), (-242.5, -131.4))), (0.55, ((-228.4, -133.4), (-226.6, -130.4), (-225.0, -127.4))), (0.95, ((-268.0, -113.8), (-253.5, -117.5), (-233.1, -121.4))),
        (1.7, ((-218.8, -111.6), (-206.9, -111.8), (-199.2, -118.6))),
    )
    for yaw, places in rows:
        for x, z in places:
            shape = LineString([(x - math.sin(yaw) * 2.2, z - math.cos(yaw) * 2.2), (x + math.sin(yaw) * 2.2, z + math.cos(yaw) * 2.2)]).buffer(0.85)
            if not q.built.intersects(shape) and not q.land.keep_clear.intersects(shape) and not q.land.on_road.intersects(shape):
                q.park(x, z, yaw + (math.pi if rng.random() < 0.35 else 0), rng)
    m = q.scene.model('dworzec railings')
    q.scene.fence(m, LineString([(-227.0, -236.6), (-224.4, -238.6)]), 'panel=Mesh:9aa0a3 high=1.9 post=Plain:8f9598 step=3.4')
    q.scene.fence(m, LineString([(-223.6, -235.0), (-203.4, -217.0)]), 'panel=Mesh:9aa0a3 high=1.9 post=Plain:8f9598 step=3.4')
    q.scene.fence(m, LineString([(-300.4, -128.0), (-303.6, -136.4), (-301.0, -143.6), (-295.6, -146.6)]), 'panel=Hoops:26282b high=0.95 step=2')
    q.scene.fence(m, LineString([(-262.0, -374.6), (-271.0, -353.6), (-281.0, -332.8), (-291.4, -311.4), (-299.6, -293.4)]), 'panel=Mesh:8a8f8c high=1.1 post=Plain:7d8280 step=3.0')
    q.scene.fence(m, LineString([(-346.6, -140.4), (-349.4, -141.2)]), 'panel=Bars:23272c high=1.4 post=Plain:23272c step=2.4')


def phone_mast(q):
    """The silver lattice mast in the yard behind Prusa 4, 30 m tall, with a bunch of aerials at its top."""
    m, x, z = q.scene.model('dworzec phone mast'), -189.6, -227.2
    m.place(x, q.land.height(x, z), z, 0.4)
    m.paint('Concrete', 'a9a7a0')
    m.box(-1.3, -0.3, -1.3, 1.3, 0.25, 1.3)
    m.paint('Truss', 'b6bcbf')
    wide = lambda y: 0.95 - 0.55 * y / 30
    for y0, y1 in ((0.2, 10), (10, 20), (20, 29)):
        a, b = wide(y0), wide(y1)
        for (ux, uz) in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            rx, rz = uz, -ux
            pts = [(ux * a - rx * a, y0, uz * a - rz * a), (ux * a + rx * a, y0, uz * a + rz * a), (ux * b + rx * b, y1, uz * b + rz * b), (ux * b - rx * b, y1, uz * b - rz * b)]
            m.towards(pts, (ux, 0.0, uz), [(0, 6), (1, 6), (1, 0), (0, 0)])
    m.paint('Plain', 'e4e6e6')
    for k, y in ((0, 27.4), (1, 27.4), (2, 27.4), (0.5, 24.6), (1.5, 24.6)):
        a = k * 2.094
        m.box(math.sin(a) * 0.75 - 0.14, y, math.cos(a) * 0.75 - 0.14, math.sin(a) * 0.75 + 0.14, y + 2.1, math.cos(a) * 0.75 + 0.14, '')
    m.paint('Plain', '9aa0a3')
    m.tube((0, 28.8, 0), (0, 32.0, 0), 0.05, 4)
    m.place()
    q.solid(x, z, 0.4, 1.2, 3.0)
