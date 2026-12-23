"""ul. Beskidzka: the dual carriageway along the east of the town, from the interchange with Cieszyńska to ul. Krakowska.

Seen in Street View (autumn 2026): guard rails where the ground falls away, elsewhere a kerb and a strip of fallen leaves in front of
the woods; noise barriers with a green foot and a clear upper half; a row of oaks along the fields; the cemetery behind its stone
wall; a mint-green footbridge.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from houses import lettering
from land import Street
from plots import lines_in
from roadside import HALL, Roadside, plain, stairs

BARRIER = 'base=Ribs:5f9c5a low=1.1 panel=Screen:7d888c high=3.2 post=Plain:8f9aa0 step=5 wide=0.2 tall=3.3'
LOW_BARRIER = 'base=Concrete:b9b8b1 low=0.7 panel=Screen:7d888c high=2.6 post=Plain:8f9aa0 step=5 wide=0.2 tall=2.7'
LIGHT_BARRIER = ('base=Concrete:e4e2da low=0.42', 'base=Ribs:86c058 low=2.3 panel=Screen:86969e high=3.6 post=Plain:9aa5aa step=4.5 wide=0.2 tall=3.7')
PARAPET = 'base=Concrete:b7b6b0 low=0.9 panel=Bars:8f9aa0 high=1.5 post=Plain:8f9aa0 step=2.5'
STONE_WALL = 'base=SplitStone:d2c9b4 low=1.4 base_wide=0.42'
PALE_PANELS = 'panel=Panel:d9d4c4 high=1.6 post=Concrete:cfcabb step=2.1 wide=0.16 tall=1.65'
GREY_PANELS = 'panel=Panel:a5a6a2 high=1.5 post=Concrete:9b9c98 step=2.1 wide=0.16 tall=1.55'
MESH = 'panel=Mesh:4a5a50 high=1.7 post=Plain:4a5a50 step=2.5'
YELLOW_TUBES = 'panel=Tubes:e2b52e high=1.1 post=Plain:d9a928 step=2 wide=0.07'
HEDGED_PICKETS = 'panel=Pickets:5e4132 high=1.1 post=Plain:4c3529 step=2.4 hedge=3f5a33:3.3'

BLOCK = dict(floors=4, storey=2.75, wall='e3e2dc', win='W', edge='6f7274', over=0.12, plinth=0.9, plinth_look='Plaster:8d9192', front='wwzww/wwzww/wwzww/wwzww', back='wfwwfw/wfwwfw/wfwwfw/wfwwfw', side='.w./.w./.w./.w.', face=255,
             rail_look='Panel:c7cdd0', door='steel', chimneys=2, fence='none', sides='none', drive='none', path='none', plants='birch*2 shrub*3 bush*2')
GARAGES = dict(floors=1, storey=2.5, wall='cdc6b5', plinth=0.05, roof='flat', over=0.2, edge='5c4a3e', garage='6b7278', chimneys=0, hatch=False, plot=False, canopy=None, side='', back='')
HOUSE = dict(fence='none', sides='none', drive='none', path='none')
SHED = dict(floors=1, storey=2.7, wall='b8b2a5', plinth=0.1, front='S', side='', back='', roof='flat', over=0.15, edge='5b5d5c', chimneys=0, hatch=False, plot=False)

LOOKS = {
    # Behind the southbound carriageway.
    '4c01e47d': {**SHED, 'name': 'Plebiscytowa 20 garage', 'wall': 'a8a49a', 'front': 'g'},
    '81daa0cc': {**HOUSE, 'name': 'Plebiscytowa 20A', 'floors': 2, 'wall': 'Pebble:9d9a92', 'front': 'ww/ww', 'side': 'w/w', 'back': 'w/w', 'edge': '4b4a48', 'over': 0.15},
    '2d5d5bee': {**HOUSE, 'name': 'Plebiscytowa 20', 'floors': 2, 'wall': 'Pebble:a29e95', 'roof': 'gable', 'pitch': 36, 'roof_look': 'RoofTile:5a4038', 'front': 'wwdw/wwww', 'side': 'w.w/w.w', 'back': 'www/www', 'plants': 'fruit*2 bush*2'},
    '0ed09ca8': {**HOUSE, 'name': 'Plebiscytowa 18', 'floors': 2, 'wall': 'Pebble:a8a399', 'roof': 'gable', 'pitch': 36, 'roof_look': 'RoofTile:6a4438', 'front': 'wdw/www', 'side': 'w.w/w.w', 'back': 'www/www', 'plants': 'spruce fruit bush*2'},
    '3d03edbc': {**HOUSE, 'name': 'Podleska 19', 'floors': 2, 'wall': 'd9cdb2', 'roof': 'hip', 'pitch': 26, 'roof_look': 'RoofTile:5a4036', 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'plants': 'spruce*2 fruit*3 shrub*4'},
    'e1ab8268': {**HOUSE, 'name': 'Podleska 17', 'floors': 2, 'wall': 'e4dcc6', 'roof': 'gable', 'pitch': 38, 'roof_look': 'RoofTile:7a4234', 'front': 'wwdww/wwbww', 'side': 'w.w/w.w', 'plants': 'spruce*2 fruit*3 shrub*4 roses*2'},
    '5ca56f69': {**HALL, 'name': 'Podleska 17 workshop', 'storey': 4.2, 'wall': 'c9c4b4', 'front': 'G.S.G', 'side': 'S.S'},
    '6cb76bc5': {**HALL, 'name': 'Podleska 17 workshop annex', 'storey': 3.6, 'wall': 'bdb7a8', 'front': 'G.S', 'side': 'S'},
    '8aad1cc4': {**HALL, 'name': 'Podleska 14E', 'storey': 5.8, 'wall': 'e9eae7', 'front': 'HhhhhhhhS..S..S..S', 'side': 'S..S', 'back': 'G..S..S..S..G', 'face': 23, 'edge': '3d4a52', 'over': 0.5, 'bands': [(4.4, 6.0, 'Corrugated:4a5a64')],
                 'extras': [lettering('front', 'MARKET', at=0.12, up=4.55, wide=6.0)]},
    '1ce4e537': dict(name='Trolley shelter', floors=1, storey=2.4, wall='Slats:7d868a', front='', side='', back='', roof='flat', over=0.3, edge='4a5a64', plinth=0.05, chimneys=0, hatch=False, plot=False),
    'e4b8dad9': {**BLOCK, 'name': 'Kocha 11 A', 'front': 'wwzww/wwzww/wwzww/wwzww', 'back': 'wfw/wfw/wfw/wfw'}, '6ddcdff1': {**BLOCK, 'name': 'Kocha 11 B', 'front': 'wwzwwwwzww/wwzwwwwzww/wwzwwwwzww/wwzwwwwzww'},
    'aab5590c': {**BLOCK, 'name': 'Kocha 11 C', 'front': 'wwzwwwwzww/wwzwwwwzww/wwzwwwwzww/wwzwwwwzww'}, '50f9fde3': {**BLOCK, 'name': 'Kocha 11 D', 'front': 'wwzwwwwzww/wwzwwwwzww/wwzwwwwzww/wwzwwwwzww'},
    '57443ea3': {**BLOCK, 'name': 'Kocha 18 A', 'face': 295}, '4bef3254': {**BLOCK, 'name': 'Kocha 18 B', 'face': 295},
    '67d23998': {**GARAGES, 'name': 'Garages Kocha north', 'front': 'g' * 15, 'face': 139}, '9185f34a': {**GARAGES, 'name': 'Garages Kocha south', 'front': 'g' * 14, 'face': 319},
    '4e95f9f4': {**GARAGES, 'name': 'Garages Kocha west', 'front': 'gg', 'face': 105}, '4d9b8596': {**HOUSE, 'name': 'Kocha 22', 'floors': 2, 'wall': 'ddd2ba', 'roof': 'hip', 'pitch': 24, 'roof_look': 'RoofTile:6d4034', 'front': 'wdw/wbw', 'plants': 'spruce fruit*2 shrub*3'},
    # Behind the northbound carriageway.
    '4e090a3b': {**HOUSE, 'name': 'Pileckiego 22', 'floors': 2, 'wall': 'd3c39e', 'roof': 'gable', 'pitch': 36, 'roof_look': 'RoofTile:6d4034', 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'plants': 'spruce fruit*3 shrub*4'},
    'cb82': {}, '5531cc2e': {**HOUSE, 'name': 'Staropodleska villa', 'floors': 2, 'wall': 'ecebe6', 'win': 'A', 'roof': 'hip', 'pitch': 24, 'roof_look': 'RoofTile:55585b', 'front': 'wwdww/wbbw', 'side': 'w.w/w.w', 'plants': 'spruce*2 thuja*4 shrub*4'},
    '9a00c562': {**HALL, 'name': 'Insulation store', 'storey': 4.0, 'wall': 'Corrugated:8fa39a', 'front': 'G', 'side': '', 'back': ''},
    'fdc40822': {**HALL, 'name': 'Podleska 14b', 'storey': 4.2, 'wall': 'Corrugated:c3c8c6', 'front': 'S.G.S', 'side': 'S', 'edge': '3f6b52', 'extras': [lettering('front', 'BUDOWA', at=0.5, up=3.0, wide=4.4)]},
    '53b5c75f': {**HOUSE, 'name': 'Podleska 14a', 'floors': 2, 'wall': 'cdb48c', 'edge': '4b3a30', 'over': 0.35, 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'back': 'ww/ww', 'plants': 'fruit*2 shrub*3'},
    '4bd339fb': {**HALL, 'name': 'Podleska 16 shop', 'storey': 3.3, 'wall': 'd8ccb0', 'front': 'hHh', 'side': 's.s', 'back': '', 'edge': '5c4636'},
    '399b8e55': {**HALL, 'name': 'Podleska 16 passage', 'storey': 3.0, 'wall': 'd8ccb0', 'front': 'h', 'side': '', 'back': '', 'edge': '5c4636'},
    '4dd80800': {**HOUSE, 'name': 'Podleska 16', 'floors': 2, 'wall': 'c7a878', 'edge': '4b3a30', 'over': 0.35, 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'back': 'ww/ww'},
    'e829b4c0': {**HOUSE, 'name': 'Podleska 18', 'floors': 2, 'wall': 'b9966c', 'edge': '4b3a30', 'over': 0.35, 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'back': 'ww/ww', 'plants': 'thuja*3 shrub*2'},
    'f5977463': {**HOUSE, 'name': 'Podleska 20', 'floors': 2, 'wall': 'dcc9a4', 'edge': '574a40', 'over': 0.35, 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'plants': 'spruce fruit*2 shrub*3'},
    '11f8bf0a': {**HOUSE, 'name': 'Podleska 21', 'floors': 2, 'wall': 'd6cbb2', 'roof': 'gable', 'pitch': 36, 'roof_look': 'RoofTile:5a4036', 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'plants': 'spruce fruit*3 shrub*3'},
    '5231007c': {**HALL, 'name': 'Building yard hall', 'storey': 5.0, 'wall': 'Corrugated:b4b9b8', 'front': 'G.G', 'side': 'S'},
    '81eb6ca1': {**HALL, 'name': 'Plebiscytowa 22', 'storey': 4.6, 'wall': 'c9c4b6', 'front': 'G.S.S'}, 'df0e4c14': {**HALL, 'name': 'Plebiscytowa 22 hall', 'storey': 5.0, 'wall': 'Corrugated:aab4b8', 'front': 'G.S'},
    '1090105f': {**HOUSE, 'name': 'Plebiscytowa 9', 'floors': 2, 'wall': 'd9ccb0', 'roof': 'gable', 'pitch': 38, 'roof_look': 'RoofTile:7a4234', 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'plants': 'spruce fruit*2 shrub*3'},
    'bbb9dada': {**HOUSE, 'name': 'Plebiscytowa 13C', 'floors': 1, 'wall': 'e0d6c0', 'roof': 'gable', 'pitch': 30, 'roof_look': 'RoofTile:6d4034', 'front': 'dww', 'side': 'w', 'back': 'ww', 'plants': 'fruit*3 bush'},
}
LOOKS.pop('cb82')
ASPHALT, PAVERS = 'Asphalt:8c8e8f', 'Pavers:a5a19a'
LANES = [
    # Paths and drives around the junction with ul. Podleska.
    ([(853.0, -314.7), (822.5, -347.1), (819.5, -352.0)], 5.0, ASPHALT), ([(715.4, -384.8), (726.5, -391.6), (743.2, -380.1), (770.0, -368.0)], 4.4, 'Pavers:b0a89c'),
    ([(746.0, -279.0), (791.0, -261.0)], 6.2, ASPHALT), ([(736.0, -265.0), (796.0, -240.0)], 6.2, ASPHALT), ([(728.0, -254.0), (737.0, -245.0), (789.0, -224.0), (781.0, -204.0)], 5.6, ASPHALT),
    ([(728.0, -254.0), (736.0, -265.0), (746.0, -279.0), (756.0, -292.0), (786.0, -279.0), (791.0, -261.0), (796.0, -240.0), (789.0, -224.0)], 6.0, ASPHALT),
    ([(742.0, -298.0), (776.0, -324.0), (789.0, -325.5)], 2.2, PAVERS), ([(732.0, -304.0), (760.0, -334.0), (777.0, -352.5)], 2.2, PAVERS),
    # Garages of ul. Kocha and the footpath over the main road.
    ([(870.0, 66.0), (877.0, 57.0), (876.0, 49.0), (885.0, 50.0), (892.0, 52.0), (897.2, 62.0), (862.9, 95.7), (860.8, 109.7)], 5.0, 'Slabs:a19c92'), ([(870.0, 66.0), (842.0, 90.0), (817.0, 127.0)], 4.6, 'Slabs:a19c92'),
    ([(835.0, 19.0), (853.0, 5.0), (874.0, -2.0), (889.0, -1.0), (893.5, 1.5)], 1.9, PAVERS), ([(917.5, 1.0), (922.0, 12.0), (932.0, 19.0)], 2.4, PAVERS),
    ([(1052.0, 261.0), (1013.0, 263.0), (986.5, 264.0)], 3.0, 'Gravel:b3aa98'),
]


def build(scene):
    south = Street('Beskidzka south', [(154.6, -842.1), (194.3, -816.5), (254.2, -804.7), (287.9, -799.7), (344.8, -791.2), (452.3, -773.4), (490.3, -763.2), (568.7, -726.9), (612.4, -697.0), (675.8, -635.7), (706.3, -596.7), (744.1, -527.0),
                                       (762.8, -476.8), (792.6, -372.4), (795.4, -362.6), (799.3, -348.7), (810.8, -308.5), (852.5, -162.4), (904.3, 19.3), (969.4, 247.7), (988.0, 326.1), (992.9, 372.0), (988.6, 471.8), (963.0, 560.6),
                                       (932.3, 634.9), (921.3, 671.2), (915.1, 708.6), (914.8, 745.3), (927.8, 810.6)])
    north = Street('Beskidzka north', [(939.1, 802.7), (929.2, 751.5), (927.8, 695.1), (941.0, 642.4), (971.9, 567.7), (983.7, 535.8), (1000.4, 463.2), (1004.9, 387.7), (998.7, 320.4), (970.4, 211.7), (916.8, 22.2), (893.5, -60.2),
                                       (847.8, -221.8), (809.9, -355.8), (805.7, -370.0), (760.2, -516.9), (717.5, -599.6), (683.0, -644.9), (634.2, -693.4), (561.0, -743.6), (516.4, -765.7), (468.8, -781.9), (408.6, -794.2), (350.8, -802.3),
                                       (327.7, -805.6), (290.2, -810.8), (256.0, -815.6)])
    forecourts = [
        (Polygon([(722, -258), (754, -299), (795, -283), (803, -240), (792, -218), (783, -221), (740, -239), (724, -249)]), 'Asphalt:85888a'),
        (Polygon([(846, -298), (836, -276), (842, -262), (858, -272), (864, -285), (858, -302)]), 'Slabs:a5a199'),
        (Polygon([(852, 90), (860, 112), (872, 110), (904, 78), (900, 48), (884, 44), (858, 82)]), 'Slabs:a19c92'),
        (Polygon([(806, -466), (822, -482), (852, -474), (850, -438), (832, -430), (816, -448)]), 'Gravel:aca89e'),
    ]
    blocks = [box(786, -85, 842, 20), box(790, 28, 862, 100), box(702, -262, 786, -186)]
    road = Roadside(scene, 'Beskidzka', north, south, LOOKS, more=blocks, lanes=LANES, forecourts=forecourts)
    road.raise_houses(plain)
    road.lay_out(defaults=lambda h: 'none', side_styles=['none'], reach=14)
    road.middle(gaps=(480, 1010, 1520))
    crossings(road, north, south)
    barriers(road, north, south)
    fence = scene.model('Beskidzka fences')
    yards(scene, road, fence, north, south)
    cemetery(scene, road, fence)
    furniture(scene, road, north, south)
    footbridge(scene, road, north, south)
    plants(scene, road, north, south)
    leaves = [(south.strip(1338, 1612, 5, 10.2), 'Litter:8d7650'), (south.strip(1622, 1745, 5, 8.5), 'Litter:86784e'), (south.strip(1842, 1990, 5, 9.5), 'Litter:8d7650'), (north.strip(8, 262, 5, 10.5), 'Litter:91794f'),
              (north.strip(400, 482, 5, 8.2), 'Litter:8d7650')]
    dry = unary_union([north.strip(262, 400, 5, 23), north.strip(482, 812, 5, 23), north.strip(1215, 1520, 5, 23), south.strip(1222, 1338, 5, 23), north.strip(1040, 1180, 5, 13)])
    road.ground([*leaves, (dry, 'rough:23')], wide=6.0, reach=34)
    road.kerbs(area=unary_union([south.strip(1222, 2000, 3, 9), north.strip(0, 270, 3, 9), north.strip(400, 800, 3, 9), south.strip(905, 1015, 3, 9)]))


def crossings(road, north, south):
    """Zebra crossings at ul. Podleska and where the path from ul. Kocha meets ul. Staropodleska."""
    for street, x, z in ((south, 803.3, -334.5), (north, 816.0, -337.5), (south, 899.0, -0.5), (north, 912.0, 4.0)):
        s, _ = street.locate(x, z)
        road.crossing(street, s, 5.3, ground=None)
    for street, x, z in ((south, 899.0, -0.5), (north, 912.0, 4.0)):
        s, _ = street.locate(x, z)
        road.signs(('signal', street, s - 3.0, 6.6), ('sign_speed', street, s - 24, 6.9))


def barriers(road, north, south):
    road.screen(south, 138, 254, 2.6, BARRIER)
    road.screen(south, 545, 742, 2.6, BARRIER)
    road.screen(south, 742, 806, 2.6, LOW_BARRIER)
    road.screen(north, 1802, 1952, 3.4, LIGHT_BARRIER)
    road.rails(south, (0, 862), (1012, 1215))
    road.rails(north, (276, 392), (826, 1190), (1238, 2000))
    m = road.model('parapets')
    for points in ([(148.0, -843.0), (174.0, -826.0), (203.0, -809.0)], [(47.0, -944.0), (92.0, -897.0), (134.0, -855.0)]):
        line = LineString(points).difference(road.asphalt.buffer(0.8))
        for part in getattr(line, 'geoms', [line]):
            if part.length > 3:
                road.scene.fence(m, part, PARAPET)


def yards(scene, road, fence, north, south):
    """Fences and stores beside ul. Podleska and behind the dry grass north of it."""
    def edge(street, s0, s1, off):
        return LineString([street.at(s, off)[:2] for s in range(s0, s1 + 1, 12)])
    for line, style in (
            (edge(north, 1244, 1418, 13.5), PALE_PANELS), (edge(north, 1052, 1130, 11.5), MESH), (LineString([(829, -399), (848, -394), (872, -401)]), GREY_PANELS), (LineString([(817, -408), (827, -400)]), GREY_PANELS),
            (LineString([(921, 26), (917.5, 15), (925, 20), (940, 21), (958, 13)]), YELLOW_TUBES),
            (LineString([(857, 113), (905, 74), (902, 47)]), MESH)):
        cut = line.difference(road.open.union(road.asphalt.buffer(0.9)))
        for part in getattr(cut, 'geoms', [cut]):
            if part.length > 2:
                scene.fence(fence, part, style)
    # The tall hedge on the corner of ul. Podleska, behind low pickets along the sidewalk.
    corner = Polygon([(742, -314), (754.5, -316.7), (766.2, -333.9), (795.4, -362.6), (787, -374), (766, -372), (745, -335)])
    for line in lines_in(scene.land.street_area.union(road.asphalt.buffer(1.6)).buffer(0.8).boundary.intersection(corner).difference(road.lanes_area.buffer(0.5))):
        if line.length > 4:
            x, z = line.parallel_offset(1.0, 'left').interpolate(0.5, normalized=True).coords[0]
            scene.fence(fence, line if scene.land.street_area.distance(Point(x, z)) > 1 else line.reverse(), HEDGED_PICKETS)
    # Wrapped insulation in racks under a green sheet.
    m = scene.model('Insulation racks')
    for s in (1066, 1078, 1090, 1102):
        x, z, ux, uz = north.at(s, 17.5)
        shape = Point(x, z).buffer(3)
        if scene.land.on_road.intersects(shape) or any(h.poly.intersects(shape) for h in road.houses):
            continue
        y = scene.land.height(x, z)
        m.place(x, y, z, math.atan2(ux, uz))
        for layer, colour in ((0.15, 'e6eaec'), (1.35, '9fb9d4')):
            m.paint('Pebble', colour)
            m.box(-1.8, layer, -4.8, 1.8, layer + 1.1, 4.8, 'd')
        m.paint('Plain', '4a7a5a')
        m.box(-2.2, 2.75, -5.2, 2.2, 2.95, 5.2, '')
        m.paint('Plain', '8a8f8c')
        for u in (-2.05, 2.05):
            for v in (-5.0, 0.0, 5.0):
                m.box(u - 0.06, -0.2, v - 0.06, u + 0.06, 2.75, v + 0.06, 'du')
        m.place()
        scene.taken.add(LineString([(x - ux * 5, z - uz * 5), (x + ux * 5, z + uz * 5)]).buffer(2.4))
        scene.fences.boxes.append((x - ux * 5, z - uz * 5, x + ux * 5, z + uz * 5, 3.0))
    rng = random.Random('store')
    for a, b in (((739.5, -272.5), (792.0, -251.0)), ((734.5, -255.5), (791.5, -232.0))):
        aisle = Street('Store car park', [a, b])
        for near, far in ((-5.0, -0.15), (0.15, 5.0)):
            road.bays(aisle, 3, aisle.line.length - 3, near, far, 2.5, 'e4e4e0', 0.5, seed=f'{near}')
    for x, z, yaw, kind, tint in ((838, -464, 0.6, 'container', '8a5a3a'), (843, -300, 2.2, 'trailer', 'ffffff'), (826, -470, 0.2, 'pallets', 'ffffff'), (832, -472, 0.2, 'pallets', 'ffffff')):
        if not scene.land.on_road.intersects(Point(x, z).buffer(3)):
            scene.put(kind, x, z, yaw, 1.0, tint)
    for k in range(9):
        road.stand(866 + k * 3.1 + rng.uniform(-0.2, 0.2), 86 - k * 2.7, 0.66, 0.75, rng) if rng.random() < 0.35 else None


def cemetery(scene, road, fence):
    """The wall of the cemetery, its old limes and the graves next to the road."""
    rim = [(905.0, 435.0), (936.0, 454.0), (968.6, 474.6), (962.8, 514.6), (961.0, 522.0), (945.6, 546.4), (920.3, 530.9), (895.3, 516.9)]
    for part in [LineString(rim).difference(road.asphalt.buffer(1.0).union(road.lanes_area))]:
        for line in getattr(part, 'geoms', [part]):
            scene.fence(fence, line, STONE_WALL)
    ground = Polygon(rim).buffer(-1.6)
    rng = random.Random('graves')
    edge = LineString(rim)
    for s in range(6, int(edge.length) - 4, 9):
        p = edge.interpolate(s)
        q = ground.exterior.interpolate(ground.exterior.project(p))
        c = ground.centroid
        n = math.dist((c.x, c.y), (q.x, q.y)) or 1
        scene.plant(rng.choice(['maple@1.15', 'oak', 'maple@1.05', 'oak@0.95']).partition('@')[0], q.x + (c.x - q.x) / n * 1.8, q.y + (c.y - q.y) / n * 1.8, rng.uniform(0.95, 1.2), 0.4, spacing=0.5)
    ux, uz = 0.53, 0.85          # rows run along ul. Pileckiego
    for i in range(-14, 15):
        for k in range(-16, 17):
            x, z = 932 + ux * i * 2.0 - uz * k * 3.1, 493 + uz * i * 2.0 + ux * k * 3.1
            if i % 9 == 0 or rng.random() < 0.12 or not ground.contains(Point(x, z)) or not scene.taken.free(Point(x, z), 0.8):
                continue
            scene.put('grave', x, z, math.atan2(-uz, ux), rng.uniform(0.9, 1.1), rng.choice(['8f8f8c', 'b9b5ae', '5a5a5c', 'c9c4ba', '7a6a62', '3f4042']), rng.uniform(0.85, 1.2))


def furniture(scene, road, north, south):
    road.gantry(south, 1966, [('SignTown', -2.4, 4.2, 3.0), ('SignLanes', 3.2, 3.0, 2.1)])
    road.gantry(south, 760, [('SignTown', -2.6, 3.6, 2.7), ('SignSmall', 3.0, 3.2, 2.2)])
    road.gantry(north, 1330, [('SignWest', -2.6, 3.6, 2.7), ('SignSmall', 3.0, 3.2, 2.2)])
    road.signs(('sign_road', south, 372, 8.4), ('sign_road', south, 474, 7.6), ('sign_warning', south, 640, 7.0), ('sign_lanes', south, 818, 7.4), ('sign_speed', south, 1078, 7.0), ('sign_road', south, 1762, 7.6),
               ('sign_road', north, 126, 8.0), ('sign_warning', north, 930, 7.0), ('sign_lanes', north, 1086, 7.4), ('sign_speed', north, 1560, 7.0), ('sign_road', north, 1690, 8.0),
               ('billboard', south, 214, 14.5, 10), ('billboard', north, 1232, 16.0, 14), ('billboard', north, 1252, 17.5, 8), ('billboard_mast', north, 1160, 15.5, 12))
    road.outer_lamps(south, (1660, 1960))
    road.outer_lamps(north, (1190, 1240))


def footbridge(scene, road, north, south):
    """The mint-green arch between the two ends of ul. Pileckiego. Its stairs lead down beside the carriageways."""
    m, land = scene.model('Arch footbridge'), scene.land
    green = '86bd9e'
    (sa, _), (sb, _) = south.locate(919.5, 630), north.locate(950.5, 654)
    ax, az, aux, auz = south.at(sa, 8.4)
    bx, bz, bux, buz = north.at(sb, 8.4)
    n = math.dist((ax, az), (bx, bz))
    ux, uz = (bx - ax) / n, (bz - az) / n
    base = max(land.height(*south.at(sa)[:2]), land.height(*north.at(sb)[:2]))
    top = base + 5.5
    m.place(ax, top, az, math.atan2(ux, uz))          # +z runs along the deck
    count = 14
    knots = [n * k / count for k in range(count + 1)]

    def deck(t):
        return 0.55 * (1 - (2 * t / n - 1) ** 2)

    def rib(t):
        return -5.3 + (deck(n / 2) + 4.75) * (1 - abs(2 * t / n - 1) ** 3.4)
    for t0, t1 in zip(knots, knots[1:]):
        y0, y1 = deck(t0), deck(t1)
        m.paint('Concrete', '8f9290')
        m.quad((-1.5, y0, t1 * 0 + t0), (-1.5, y1, t1), (1.5, y1, t1), (1.5, y0, t0))
        m.paint('Plain', 'cfe0d6')
        m.quad((-1.5, y0 - 0.3, t0), (1.5, y0 - 0.3, t0), (1.5, y1 - 0.3, t1), (-1.5, y1 - 0.3, t1))
        for side in (-1, 1):
            m.paint('Plain', green)
            m.beam((side * 1.55, y0 - 0.16, t0), (side * 1.55, y1 - 0.16, t1), 0.14, 0.36)
            m.beam((side * 1.25, rib(t0), t0), (side * 1.25, rib(t1), t1), 0.34, 0.5)
            if y0 - rib(t0) > 0.9 and 0 < t0:
                m.beam((side * 1.25, rib(t0), t0), (side * 1.25, y0 - 0.3, t0), 0.14, 0.14)
            m.paint('Railing', green)
            m.pane((side * 1.55, y0 + 0.02, t0), (side * 1.55, y1 + 0.02, t1), (side * 1.55, y1 + 1.15, t1), (side * 1.55, y0 + 1.15, t0), (t1 - t0) / 1.2)
    m.paint('Concrete', 'b3b1aa')
    for t in (-0.2, n + 0.2):
        m.box(-1.8, -6.2, t - 0.7, 1.8, -4.9, t + 0.7)
    # Landings, from which the stairs lead along the road.
    m.paint('Concrete', '9b9d9a')
    for t in (-1.5, n):
        m.box(-1.6, -0.3, t, 1.6, 0.02, t + 1.5, '')
    m.place()
    for x, z, wx, wz, away in ((ax, az, -aux, -auz, -1), (bx, bz, bux, buz, 1)):
        px, pz = x + ux * away * 0.75, z + uz * away * 0.75
        stairs(scene, m, px + wx * 1.5, pz + wz * 1.5, wx, wz, top, 1.9, green)
        scene.fences.boxes.append((px - wx * 1.6, pz - wz * 1.6, px + wx * 1.6, pz + wz * 1.6, 6.0))


def plants(scene, road, north, south):
    # Southbound, from the interchange to ul. Krakowska.
    road.wood(south.strip(18, 138, 7.5, 28), 'maple*4 acacia*3 oak gold', 6.4, brush=0.8, seed='s1')
    road.wood(south.strip(140, 252, 11, 30), 'spruce*2 fruit*2 birch maple', 9, near=5, brush=0.3, seed='s2')
    road.wood(south.strip(254, 352, 8, 26), 'maple*4 ash*2 gold', 7, brush=0.9, seed='s3')
    road.wood(south.strip(352, 446, 7.5, 30), 'gold*3 birch*3 maple*2', 8, brush=0.5, seed='s4')
    road.wood(south.strip(446, 545, 7, 26), 'oak*4 ash*2 rust maple', 5.8, brush=1.0, seed='s5')
    road.wood(south.strip(545, 800, 9.4, 26), 'acacia*3 ash*2 maple*2 spruce fruit gold', 8, near=3.6, brush=0.0, seed='s6')
    road.row(south, 902, 1012, 11.0, 'maple acacia maple gold', 8.5, 1.0)
    road.wood(south.strip(1012, 1200, 8, 36), 'oak*4 maple*3 ash acacia gold', 7, brush=0.9, seed='s7')
    road.row(south, 1222, 1336, 10.0, 'ash@0.85 young@1.7 ash@0.9 birch@0.9', 6.5)
    road.row(south, 1226, 1336, 14.5, 'ash@0.8 young@1.7 gold@0.8', 9.0)
    road.wood(south.strip(1338, 1612, 10, 38), 'oak*3 maple*5 ash gold', 7, near=4.6, brush=0.7, seed='s8')
    road.wood(south.strip(1612, 1742, 8.5, 30), 'maple*6 gold oak', 7, brush=0.4, seed='s9')
    road.wood(south.strip(1842, 1992, 9.5, 34), 'maple*5 oak*2 acacia gold', 7, near=3.8, brush=0.6, seed='s10')
    road.wood(south.strip(1992, 2082, 9.5, 28), 'maple*3 ash*2 birch', 8, brush=0.5, seed='s11')
    # Northbound, from ul. Krakowska to the interchange.
    road.wood(north.strip(12, 128, 8.5, 26), 'maple*2 rust acacia*3 ash gold', 7, brush=0.5, seed='n1')
    road.wood(north.strip(164, 264, 8, 32), 'maple*3 gold*2 oak*2 ash', 6.8, brush=0.7, seed='n2')
    road.row(north, 270, 398, 38, 'grove', 11, 0.9)
    road.wood(north.strip(400, 482, 7.2, 24), 'oak*3 ash*3 gold*2', 6.6, near=2.2, brush=0.7, seed='n3')
    road.row(north, 482, 566, 9.5, 'gold maple ash gold@0.9', 13, 1.0, 1.0)
    road.row(north, 566, 796, 9.2, 'oak', 6.6, 0.95, 0.4)
    road.wood(north.strip(842, 1048, 8, 36), 'ash*3 acacia*3 oak*2 column gold', 6.8, brush=0.8, seed='n4')
    road.trees(('gold', 929, 32), ('gold@0.9', 938, 27), ('willow', 846, -262), ('willow@0.9', 838, -262), ('ash@1.1', 800, -420), ('birch', 836, -392), ('spruce', 846, -388))
    road.row(north, 1244, 1345, 9.3, 'ash@1.05 gold ash', 14)
    road.row(north, 1345, 1560, 9.3, 'gold ash maple gold@0.9', 7.6, 1.0)
    road.row(north, 1420, 1555, 14.5, 'maple ash gold', 9.0, 1.0)
    road.row(north, 1562, 1702, 11.5, 'gold willow@0.8 gold maple', 15, 0.95, 1.5)
    road.wood(north.strip(1700, 1802, 9, 32), 'maple*2 ash*2 gold fruit*2', 8.5, brush=0.7, seed='n5')
    road.wood(north.strip(1804, 1952, 12, 32), 'spruce*2 fruit*4 maple birch', 9.5, near=6, brush=0.0, seed='n6')
    for street, s0, s1, far, every, kinds in ((north, 264, 400, 7.0, 1.3, ('grass', 'grass', 'reeds')), (north, 484, 806, 5.5, 1.6, ('grass',)), (north, 1040, 1180, 4.5, 2.4, ('grass',)), (north, 1244, 1560, 6.0, 1.6, ('grass', 'grass', 'reeds')),
                                              (south, 1222, 1338, 6.0, 1.7, ('grass',)), (south, 900, 1012, 4.0, 3.5, ('grass',)), (south, 20, 540, 3.2, 3.6, ('grass',)), (north, 1562, 2000, 3.4, 3.4, ('grass',))):
        road.tufts(street, s0, s1, 1.4, far, every, kinds)
