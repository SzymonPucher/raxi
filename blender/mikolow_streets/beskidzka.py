"""ul. Beskidzka: the dual carriageway along the east of the town, from the interchange with Cieszyńska to ul. Krakowska.

Seen in Street View (autumn 2026): guard rails where the ground falls away, elsewhere a kerb and a strip of fallen leaves in front of
the woods; noise barriers with a green foot and a clear upper half; a row of oaks along the fields; the cemetery behind its stone
wall; a mint-green footbridge.
"""
import math
import random

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from houses import lettering
from land import Street
from plots import lines_in
from roadside import GREENS, HALL, HEM, Roadside, plain, stairs

BARRIER = 'base=Ribs:34805c low=2.0 panel=Screen:eef2f3 high=4.0 post=Plain:b9c1c5 step=5 wide=0.24 tall=4.1'
LOW_BARRIER = BARRIER.replace('low=2.0', 'low=1.8').replace('high=4.0', 'high=3.5').replace('tall=4.1', 'tall=3.6')
LIGHT_BARRIER = ('base=Concrete:ebe9e0 low=0.8 base_wide=0.34', 'base=Ribs:9ccc72 low=3.1 panel=Screen:eef2f3 high=4.7 post=Plain:b9c1c5 step=5 wide=0.24 tall=4.8')
PARAPET = 'base=Concrete:c6c4bc low=0.55 base_wide=0.3 panel=Tubes:dcdeda high=1.45 post=Plain:d5d7d2 step=2 wide=0.09 tall=1.45'
STONE_WALL = 'base=SplitStone:d2c9b4 low=1.4 base_wide=0.42'
PALE_PANELS = 'panel=Panel:d9d4c4 high=1.6 post=Concrete:cfcabb step=2.1 wide=0.16 tall=1.65'
GREY_PANELS = 'panel=Panel:a5a6a2 high=1.5 post=Concrete:9b9c98 step=2.1 wide=0.16 tall=1.55'
MESH = 'panel=Mesh:4a5a50 high=1.7 post=Plain:4a5a50 step=2.5'
YELLOW_TUBES = 'panel=Tubes:e2b52e high=1.1 post=Plain:d9a928 step=2 wide=0.07'
HEDGED_PICKETS = 'panel=Pickets:5e4132 high=1.1 post=Plain:4c3529 step=2.4 hedge=3f5a33:3.3'

# Leaves: shaded walls of trees, the yellow-green edge of a wood, maples in the sun.
DARK = ['6ea05a', '629650', '78a862', '5a8c4c', '84b068']
OLIVE = ['ccdc8c', 'b8d080', 'dce09c', 'a4c474', 'e4dc90']
WARM = [*OLIVE, *GREENS[:6]]
LEAVES, SUNNY_LEAVES = 'Litter:8c7c60', 'Litter:d8b88a'          # what lies beside the asphalt in the shade and in the sun
LAWN, STRAW = 'Grass:86ac4a', 'e2d294'

BLOCK = dict(floors=4, storey=2.75, wall='e3e2dc', win='W', edge='6f7274', over=0.12, plinth=0.9, plinth_look='Plaster:8d9192', front='wwzww/wwzww/wwzww/wwzww', back='wfwwfw/wfwwfw/wfwwfw/wfwwfw', side='.w./.w./.w./.w.', face=255,
             rail_look='Panel:c7cdd0', door='steel', chimneys=2, fence='none', sides='none', drive='none', path='none', plants='birch*2 shrub*3 bush*2')
GARAGES = dict(floors=1, storey=2.5, wall='cdc6b5', plinth=0.05, roof='flat', over=0.2, edge='5c4a3e', garage='6b7278', chimneys=0, hatch=False, plot=False, canopy=None, side='', back='')
HOUSE = dict(fence='none', sides='none', drive='none', path='none')
SHED = dict(floors=1, storey=2.7, wall='b8b2a5', plinth=0.1, front='S', side='', back='', roof='flat', over=0.15, edge='5b5d5c', chimneys=0, hatch=False, plot=False)

LOOKS = {
    # Behind the southbound carriageway.
    '4c01e47d': {**SHED, 'push': 4, 'name': 'Plebiscytowa 20 garage', 'wall': 'a8a49a', 'front': 'g'},
    '81daa0cc': {**HOUSE, 'push': 4, 'name': 'Plebiscytowa 20A', 'floors': 2, 'wall': 'Pebble:9d9a92', 'front': 'ww/ww', 'side': 'w/w', 'back': 'w/w', 'edge': '4b4a48', 'over': 0.15},
    '2d5d5bee': {**HOUSE, 'push': 4, 'name': 'Plebiscytowa 20', 'floors': 2, 'wall': 'Pebble:a29e95', 'roof': 'gable', 'pitch': 36, 'roof_look': 'RoofTile:5a4038', 'front': 'wwdw/wwww', 'side': 'w.w/w.w', 'back': 'www/www', 'plants': 'fruit*2 bush*2'},
    '0ed09ca8': {**HOUSE, 'push': 2, 'name': 'Plebiscytowa 18', 'floors': 2, 'wall': 'Pebble:a8a399', 'roof': 'gable', 'pitch': 36, 'roof_look': 'RoofTile:6a4438', 'front': 'wdw/www', 'side': 'w.w/w.w', 'back': 'www/www', 'plants': 'spruce fruit bush*2'},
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
        (north.strip(1094, 1138, 14.8, 34), 'Slabs:a5a199'),
        (Polygon([(852, 90), (860, 112), (872, 110), (904, 78), (900, 48), (884, 44), (858, 82)]), 'Slabs:a19c92'),
        (Polygon([(806, -466), (822, -482), (852, -474), (850, -438), (832, -430), (816, -448)]), 'Gravel:aca89e'),
    ]
    blocks = [box(786, -85, 842, 20), box(790, 28, 862, 100), box(702, -262, 786, -186)]
    road = Roadside(scene, 'Beskidzka', north, south, LOOKS, more=blocks, lanes=LANES, forecourts=forecourts)
    road.raise_houses(plain)
    banks(road, north, south)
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
    leaves = [(south.strip(1302, 1598, 5, 10), LEAVES), (south.strip(1842, 1990, 5, 10), LEAVES), (south.strip(440, 548, 6.6, 12), 'Litter:a08a58'), (north.strip(398, 484, 5, 8.4), 'Litter:b4a27c')]
    lawns = [(south.strip(1700, 1842, 5, 34), LAWN), (south.strip(866, 1012, 5, 26), LAWN)]
    dry = [(unary_union([north.strip(262, 398, 5, 46), north.strip(990, 1100, 5, 42)]), f'rough:52:{STRAW}'), (unary_union([north.strip(484, 566, 5, 23), north.strip(1100, 1180, 5, 14), north.strip(1215, 1600, 5, 23)]), f'rough:28:{STRAW}'),
           (unary_union([north.strip(566, 812, 5, 23), south.strip(1212, 1302, 5, 23)]), 'rough:23'), (south.strip(806, 866, 5, 46), 'rough:60:ccc484')]
    road.ground([*leaves, *lawns, *dry], wide=6.0, reach=46)
    road.kerbs(area=unary_union([south.strip(1302, 1600, 3, 9), south.strip(1702, 2030, 3, 9), north.strip(0, 800, 3, 9), south.strip(905, 1008, 3, 9)]))


def banks(road, north, south):
    """The wooded slopes beside the road, a dry one under the light noise barrier."""
    ivy, soil = 'Foliage:8c9a58', 'Litter:86784e'
    road.bank(south, 302, 448, (7.4, 10.6, 14, 19), 1.4, ivy)
    road.bank(south, 1838, 1896, (7.6, 11, 15, 20), 1.0, LEAVES, soil)
    road.bank(south, 1920, 2086, (7.0, 10.6, 15, 20), 1.7, LEAVES, soil)
    road.bank(north, 2, 148, (6.8, 11.4, 14, 18.4), 1.8, SUNNY_LEAVES, soil)
    road.bank(north, 172, 262, (6.8, 11.4, 14, 19), 1.7, SUNNY_LEAVES, soil)
    road.bank(north, 564, 802, (6.6, 8.6, 10.5, 14), 0.8, 'Litter:a8946a', 'DryGrass:c8b87c')
    road.bank(north, 1696, 1852, (7.4, 11.0, 15, 19), 1.9, 'DryGrass:d0b884', 'DryGrass:b4ac70')
    road.bank(north, 1872, 1984, (7.0, 8.4, 11, 13.2), 0.7, 'DryGrass:c4b47c', 'DryGrass:b4ac70', taper=6)


def crossings(road, north, south):
    """Zebra crossings at ul. Podleska and where the path from ul. Kocha meets ul. Staropodleska."""
    for street, x, z in ((south, 803.3, -334.5), (north, 816.0, -337.5), (south, 899.0, -0.5), (north, 912.0, 4.0)):
        s, _ = street.locate(x, z)
        road.crossing(street, s, 5.3, ground=None)
    for street, x, z in ((south, 899.0, -0.5), (north, 912.0, 4.0)):
        s, _ = street.locate(x, z)
        road.signs(('signal', street, s - 3.0, 6.6), ('sign_speed', street, s - 24, 6.9))


def barriers(road, north, south):
    """Noise barriers behind the rails, the parapet of the bridge, and rails wherever something lies below or close to the road."""
    road.screen(south, 18, 114, 2.4, BARRIER)
    road.screen(south, 202, 247, 2.4, BARRIER)
    road.screen(south, 548, 735, 2.4, BARRIER)
    road.screen(south, 735, 802, 2.4, LOW_BARRIER)
    # Beside the northern carriageway it stands on the bank, in front of the house it comes down to the road.
    m, light = road.model('barrier'), Street('barrier', [north.at(s, off)[:2] for s, off in ((1797, 11.6), (1840, 11.2), (1856, 7.1), (1870, 7.1), (1882, 8.9), (1968, 8.9))])
    for part in lines_in(light.line.difference(road.asphalt.buffer(0.9))):
        for style in LIGHT_BARRIER:
            road.scene.fence(m, part, style)
    m = road.model('parapets')
    for line in road.beside(south, 132, 200, 2.2):
        road.scene.fence(m, line, PARAPET)
    road.rails(south, (0, 862), (1012, 1302), (1600, 1702))
    road.rails(north, (876, 972), (1286, 1989))
    road.markers(south, (870, 1000), (1310, 1600), (1710, 1840))
    road.markers(north, (268, 560), (990, 1100))


def yards(scene, road, fence, north, south):
    """Fences and stores beside ul. Podleska and behind the dry grass north of it."""
    def edge(street, s0, s1, off):
        return LineString([street.at(s, off)[:2] for s in range(s0, s1 + 1, 12)])
    for line, style in (
            (edge(north, 1244, 1418, 13.5), PALE_PANELS), (edge(north, 1064, 1108, 9.2), MESH), (LineString([(829, -399), (848, -394), (872, -401)]), GREY_PANELS), (LineString([(817, -408), (827, -400)]), GREY_PANELS),
            (LineString([(921, 26), (917.5, 15), (925, 20), (940, 21), (958, 13)]), YELLOW_TUBES), (LineString([(918.6, -5), (922.4, 6.0), (926.6, 10.0), (934.5, 9.6)]), YELLOW_TUBES + ' hedge=46633a:0.6'),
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
    # Wrapped insulation in racks under a green sheet, with the marks of its makers.
    m, rng = scene.model('Insulation racks'), random.Random('racks')
    for s in (1080, 1091.5, 1103, 1114.5, 1126):
        x, z, ux, uz = north.at(s, 12.6)
        shape = LineString([(x - ux * 5, z - uz * 5), (x + ux * 5, z + uz * 5)]).buffer(2)
        if scene.land.on_road.intersects(shape) or any(h.poly.intersects(shape) for h in road.houses):
            continue
        y = scene.land.height(x, z)
        m.place(x, y, z, math.atan2(ux, uz))          # +x faces the road
        for layer in (0.15, 1.4):
            m.paint('Pebble', 'f4f6f8')
            m.box(-1.8, layer, -5.2, 1.8, layer + 1.15, 5.2, 'd')
            for k in range(4):
                v, wide, colour = -4.0 + k * 2.6, rng.uniform(0.5, 1.2), rng.choice(['3c5c9c', 'b8323a', '3f8a5a', '2c3440', '5a88c0'])
                m.paint('Plain', colour)
                m.towards([(1.82, layer + 0.35, v - wide / 2), (1.82, layer + 0.35, v + wide / 2), (1.82, layer + 0.8, v + wide / 2), (1.82, layer + 0.8, v - wide / 2)], (1, 0, 0))
        m.paint('Plain', '3f9a78')
        m.box(-2.1, 2.55, -5.7, 2.05, 2.95, 5.7, '')
        m.paint('Plain', '7b8583')
        for u in (-2.0, 1.95):
            for v in (-5.2, -1.7, 1.7, 5.2):
                m.box(u - 0.06, -0.2, v - 0.06, u + 0.06, 2.6, v + 0.06, 'du')
        m.place()
        scene.taken.add(shape.buffer(0.4))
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
    road.gantry(north, 1086, [('SignWest', -2.8, 4.0, 2.9), ('SignTown', 2.4, 4.0, 2.7)])
    road.gantry(north, 1932, [('SignWest', -2.6, 3.8, 2.8), ('SignTrade', 2.0, 3.4, 2.1)], far=8.2)
    road.signs(('sign_road', south, 372, 8.4), ('sign_road', south, 474, 7.6), ('sign_warning', south, 640, 6.9), ('sign_lanes', south, 734, 7.0), ('sign_speed', south, 1078, 7.0), ('sign_town@1.35', south, 1822.5, 9.2), ('sign_speed', south, 1852, 7.2),
               ('sign_town@1.35', north, 124, 10.4), ('sign_warning', north, 930, 7.0), ('sign_west@1.15', north, 1042, 9.9), ('sign_lanes', north, 1127, 7.8), ('sign_crossing@1.25', north, 828, 8.2), ('sign_speed', north, 1560, 7.0), ('sign_road@1.3', north, 1760, 9.4),
               ('billboard', north, 1236, 24.0, 14), ('billboard', north, 1262, 26.0, 8), ('billboard_mast', north, 1160, 15.5, 12))
    road.outer_lamps(north, (1190, 1240))
    # The mast on the island in the mouth of ul. Podleska, whose arm reaches over the lanes.
    x, z, ux, uz = north.at(1221, 7.4)
    scene.put('signal', x, z, math.atan2(uz, -ux), 1.05)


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
    def single(street, *wanted):
        """Trees at a distance along the road and off its axis, whose crowns may touch: (kind, metres, metres, tint)."""
        for kind, s, off, *tint in wanted:
            kind, _, size = kind.partition('@')
            scene.plant(kind, *street.at(s, off)[:2], float(size or 1), 0.4, *tint, crowded=True)
    # Southbound, from the interchange to ul. Krakowska.
    road.edge_of_wood(south, 14, 122, 10.0, size=1.15, low=0, tints=DARK)
    road.edge_of_wood(south, 126, 204, 13.5, size=0.95, low=0.3, tints=DARK, bare=0.3)
    road.edge_of_wood(south, 200, 262, 10.0, size=1.1, low=0, tints=DARK, among='acacia maple', share=0.25)
    single(south, ('clump@1.05', 231, 13.5, '6ea05a'), ('clump@1.1', 237, 14, '629650'), ('clump', 243, 13, '78a862'))
    road.edge_of_wood(south, 234, 304, 9.3, every=4.0, size=0.95, low=0.2, tints=DARK, among='acacia birch@1.2', share=0.2, back=0)
    road.edge_of_wood(south, 248, 300, 7.7, every=3.6, size=0.5, low=0.9, tints=DARK, back=0)
    road.row(south, 250, 300, 9.0, 'birch@1.1 acacia', 11, 1.0, 1.5)
    road.edge_of_wood(south, 300, 430, 9.4, every=4.4, low=1.0, tints=GREENS, among='birch@1.3 birch@1.15 birch acacia', share=0.45, back=2)
    road.edge_of_wood(south, 430, 548, 8.2, every=4.4, size=1.05, low=0.7, tints=OLIVE, among='gold@1.1 pale@1.1 ash', share=0.4, back=2)
    single(south, ('pale@1.35', 540, 9.4, 'f8d890'), ('pale@1.25', 527, 11, 'dcf0a0'), ('gold@1.1', 446, 9.6, 'e4ffb0'))
    road.row(south, 554, 700, 12.5, 'ash@1.1 thicket@1.2 maple@0.9 thicket gold', 8.5, 1.0, 2.0, tint=[*DARK, *OLIVE])
    road.row(south, 560, 730, 20, 'grove', 13, 0.8, 2.0)
    road.edge_of_wood(south, 700, 806, 10.4, size=1.05, low=0, tints=[*DARK, *OLIVE[:2]], among='acacia ash', share=0.3)
    single(south, ('fruit@1.35', 826.5, 24, 'c8e890'), ('bush@1.2', 838, 24), ('thicket', 852, 29, '9cc074'), ('thicket@1.1', 858, 34, '88b068'), ('clump@0.9', 822, 46), ('clump', 836, 48), ('clump@0.8', 848, 47))
    single(south, ('maple@1.2', 945, 9.6, 'b8dca0'), ('clump@0.6', 947, 10.6, '8cbc6c'), ('maple@0.72', 936.5, 12.4, 'c0e8a0'), ('thicket@0.7', 940, 13.4), ('clump@0.62', 929, 14, 'b4c878'), ('thicket', 926.5, 16, '8cb068'), ('clump@0.55', 962, 11, 'e0d468'), ('clump@0.6', 970, 10.5, 'd0a860'), ('maple@0.9', 984, 10), ('clump@0.8', 996, 11))
    road.row(south, 902, 924, 19, 'thicket@1.1 bush@1.4 thicket@0.8 clump@0.5', 3.0, 1.0, 1.8, tint=[*DARK, *OLIVE], gap=0.4)
    road.row(south, 1012, 1104, 9.8, 'column@1.55 column@1.7 column@1.4', 2.8, tint=['8cbc70', '7cac60', '9cc478'], gap=0.4)
    road.edge_of_wood(south, 1012, 1104, 12.5, every=5, size=1.1, low=0, tints=DARK, among='ash@1.2 acacia', share=0.4)
    road.row(south, 1010, 1104, 8.2, 'thicket@0.7 bush thicket@0.8', 4.5, 1.0, 0.5, tint=[*DARK, *HEM])
    road.edge_of_wood(south, 1104, 1226, 8.6, every=4.2, size=1.2, low=0.9, tints=DARK, among='acacia@1.2 maple@1.2', share=0.25, back=2)
    road.row(south, 1230, 1310, 10.5, 'column@1.6 column@1.5 ash@1.1', 4.2, tint=['a4c878', '94bc68', 'c0cc78'])
    road.row(south, 1236, 1310, 15, 'maple@1.05 ash gold@0.9 young@1.8', 7.0, 1.0, 1.0)
    road.edge_of_wood(south, 1306, 1602, 10.0, every=4.3, size=1.08, low=0.95, tints=[*GREENS, *DARK], among='acacia@1.25 birch@1.3 ash@1.15 maple@1.1 acacia@1.1 pale', share=0.5, back=2)
    road.edge_of_wood(south, 1602, 1706, 8.6, every=4.2, size=1.15, low=0.9, tints=DARK, back=2)
    single(south, ('birch@1.6', 1730.5, 9.2, 'e4f4cc'), ('birch@1.35', 1732.5, 10.4, 'd8e8c0'), ('thicket@0.8', 1728.6, 8.4), ('thicket@0.9', 1732, 8.6), ('thicket@0.75', 1735.5, 9.4), ('clump@0.6', 1740, 10.6), ('clump@0.7', 1747, 11), ('clump@0.8', 1753, 10), ('fruit@1.4', 1759, 9.6), ('clump@0.65', 1764, 11))
    road.edge_of_wood(south, 1690, 1762, 36, every=5, size=1.05, low=0, tints=DARK, back=0)
    road.edge_of_wood(south, 1829, 1896, 10.4, every=4.2, size=1.2, low=0.8, tints=DARK, among='acacia@1.2 gold', share=0.2)
    road.edge_of_wood(south, 1898, 1920, 11.4, every=4.2, size=1.0, low=0.8, tints=GREENS)
    road.row(south, 1922, 1950, 9.4, 'thicket@1.1 clump@0.6 thicket', 3.2, 1.0, 0.5, tint=[*GREENS, *HEM], gap=0.3)
    road.edge_of_wood(south, 1920, 2086, 10.8, every=4.4, size=1.1, low=0.9, tints=[*GREENS, *DARK], among='acacia@1.2 ash@1.2 maple@1.1', share=0.35)
    # Northbound, from ul. Krakowska to the interchange.
    road.edge_of_wood(north, 4, 148, 11.0, every=4.3, size=0.92, low=1.0, tints=WARM, among='gold@0.9 maple@1.2 pale@0.8 maple', share=0.3)
    road.edge_of_wood(north, 172, 232, 10.8, every=4.4, size=1.1, low=0.9, tints=[*DARK, *GREENS[:4]], among='maple@1.1', share=0.15)
    single(north, ('pale@1.3', 236, 10.6, 'f8e0a0'), ('pale@1.1', 241, 11.6, 'ffffff'), ('clump@0.7', 239, 10.4, 'dce09c'), ('gold', 247, 12.5, 'e4ffb0'), ('thicket', 251, 10.5, 'c4dc70'))
    road.edge_of_wood(north, 262, 402, 38, every=4.2, size=0.95, low=0, tints=WARM, among='gold pale@0.9 maple', share=0.3, back=1)
    road.edge_of_wood(north, 402, 486, 7.8, every=4.3, size=1.1, low=0.6, tints=[*DARK, *DARK, *OLIVE], among='pale@1.15 pale@1.05 gold@1.05 ash@1.1', share=0.42, back=1)
    single(north, ('pale@1.5', 526.5, 10.2, 'fce8a8'), ('pale@1.35', 520.5, 13.5, 'e8f0a8'), ('clump@0.85', 514, 11.5, 'dce09c'), ('clump@0.7', 523, 11.2, 'ccdc8c'), ('pale@0.95', 540, 10, 'f4d0b0'), ('pale@0.7', 548, 9.6, 'f8d898'), ('maple@0.75', 555, 11.4, 'c8e8a0'), ('pale@0.75', 561, 9.8, 'f0c888'), ('thicket@0.8', 532, 11.5), ('bush', 536, 9.6), ('thicket@0.7', 544, 11.4), ('clump@0.55', 551, 12), ('bush@1.3', 558, 10.4))
    road.edge_of_wood(north, 486, 566, 24, every=6, size=0.8, low=0.6, tints=WARM, among='pale@0.9', share=0.3, bare=0.25)
    road.row(north, 567, 800, 9.4, 'oak oak@1.08 oak@0.95', 6.4, 1.0, 0.4, tint=['c8e4b0', 'b8d8a0', 'd8ecc0'])
    road.row(north, 570, 800, 10.2, 'young@1.2 fruit thicket@0.8 young@1.4', 6.4, 1.0, 1.2, tint=['f0dc70', 'd8d468', 'c4dc70', 'e8c458'], gap=0.4)
    road.edge_of_wood(north, 572, 690, 13.2, every=6.4, size=0.8, low=0.5, tints=[*OLIVE, *GREENS[:4]], among='pale young@1.6', share=0.4, bare=0.4, back=0)
    road.edge_of_wood(north, 690, 800, 12.6, every=4.8, size=0.95, low=0.6, tints=GREENS, among='pale@1.1 ash@1.1 maple', share=0.45, bare=0.1)
    road.edge_of_wood(north, 836, 878, 11.0, every=4.0, size=1.1, low=0.9, tints=WARM, among='gold@1.1 pale@1.1 birch@1.3', share=0.55)
    single(north, ('gold@1.15', 829, 15.6, 'fff0c0'), ('gold@1.0', 833, 12.8, 'e4ffb0'), ('pale@1.1', 826, 20.5, 'fce8a8'), ('birch@1.55', 830, 21, 'ecf0c0'), ('maple@1.2', 822, 24, 'd4f4a8'), ('maple@1.25', 819.5, 30, 'c8f0a0'), ('clump', 826, 27, 'ccdc8c'), ('clump@0.9', 831, 26, 'b8d080'), ('thicket', 828, 13.4, 'd8a470'), ('thicket@0.8', 824.5, 17.5, 'd0b070'), ('maple@1.1', 818, 38, 'c0e090'), ('clump@1.1', 823, 35, 'a8cc78'), ('clump', 820, 44))
    road.edge_of_wood(north, 878, 988, 8.6, every=4.3, size=1.08, low=0.8, tints=[*GREENS, *OLIVE[:3]], among='acacia@1.2 ash@1.1 pale@1.1', share=0.38, back=2)
    single(north, ('pale@1.25', 1052, 11.8, 'f0e090'), ('clump@0.6', 1049, 11.4, 'e8e08c'), ('young@1.6', 1084, 10.5), ('bush', 1090, 11), ('clump@0.8', 1098, 26), ('fruit@1.3', 1030, 30))
    single(north, ('fir@1.45', 1137.5, 8.6, 'c0c890'), ('clump@0.62', 1133.5, 8.4, '94bc60'), ('thicket@1.15', 1131.4, 9.4, 'a0c468'), ('thicket@1.05', 1135, 10.8, '84ac58'), ('clump@0.6', 1141, 8.8, '84b068'), ('fir@1.2', 1142.5, 11, 'b0b880'), ('willow@0.9', 1062, 17))
    single(north, ('pale@1.5', 1321, 9.8, 'd4f084'), ('clump@0.8', 1320.5, 9.4, 'e4ec94'), ('clump@0.62', 1323.5, 10.6, 'ccdc7c'), ('ash@1.1', 1362, 10), ('pale', 1374, 9.8), ('ash', 1384, 10.4), ('pale@1.1', 1393, 9.8))
    road.edge_of_wood(north, 1396, 1600, 24, every=5, size=0.95, low=0, tints=[*DARK, *OLIVE], back=0)
    road.edge_of_wood(north, 1396, 1484, 9.2, every=4.0, size=1.0, low=1.0, tints=OLIVE, among='pale@1.35 pale@1.2 gold@1.2 ash@1.2', share=0.55, back=2)
    road.row(north, 1490, 1600, 12.6, 'willow@1.6 willow@1.45 ash@1.4 pale@1.2', 7.5, 1.0, 1.0, tint=['d8e4a8', 'e4e8b0', 'e8e4a0'], gap=0.4)
    road.row(north, 1484, 1600, 9.2, 'thicket@1.15 thicket@1.05 bush@1.8', 2.4, 1.0, 0.4, tint=['d0ec88', 'c0e07c', 'dcf094', 'b0d470'], gap=0.4)
    road.row(north, 1486, 1600, 11.8, 'thicket@1.25 bush@2', 3.0, 1.0, 0.6, tint=['c0e07c', 'b0d470'], gap=0.4)
    road.row(north, 1490, 1600, 22, 'grove', 10, 0.9, 2.0)
    road.row(north, 1602, 1694, 11.5, 'gold willow@0.8 gold maple', 13, 1.0, 1.5, tint=['ffffff', 'e4ffb0', 'd8f0b0'])
    road.row(north, 1604, 1694, 20, 'grove clump@1.1', 11, 0.9, 2.0)
    single(north, ('maple@1.7', 1723, 11.0, 'c4f094'), ('maple@1.55', 1712.5, 9.6, 'b4e088'), ('clump@1.05', 1731, 10.8, '9cd070'), ('clump@0.85', 1736, 11.8, '84b45c'), ('clump@0.9', 1742, 11, '94c868'), ('clump@1.1', 1750, 12, '7cac58'), ('maple@1.2', 1762, 13), ('clump@1.15', 1770, 11.6, '84b45c'), ('clump', 1777, 12), ('ash@1.1', 1786, 13.4))
    for k in range(9):          # branches that somebody has cut and heaped up
        scene.put('bush', *north.at(1715.5 + k * 1.5, 11.2 + math.sin(k * 2.1) * 0.6)[:2], k * 1.3, 0.9 + 0.2 * math.sin(k * 1.7), ('f0b888', 'e0a870', 'd09868')[k % 3], 0.75)
    road.row(north, 1800, 1850, 18.5, 'spruce@1.1 fruit maple@0.8 spruce', 8.0, 1.0, 1.5)
    road.row(north, 1872, 1986, 13.5, 'spruce@1.1 clump@0.8 spruce@1.25 spruce@0.9 clump@0.9', 6.0, 1.0, 1.0)
    road.row(north, 1880, 1986, 21, 'grove spruce', 9.5, 0.9, 2.0)
    single(north, ('bush@0.9', 1928, 7.7, 'a8d078'), ('thicket@0.55', 1926, 7.9, 'b4d880'), ('bush@0.7', 1924, 7.6, '9cc870'), ('bush@0.75', 1917, 7.7, 'd4ec8c'))
    road.trees(('willow', 846, -262), ('willow@0.9', 838, -262), ('ash@1.1', 800, -420), ('birch', 836, -392), ('spruce', 846, -388))
    for s in np.arange(918, 975, 1.6):          # dry reeds in the ditch behind the lawn
        scene.put('reeds', *south.at(s, 14.6 + math.sin(s * 1.9) * 0.8)[:2], s * 1.7, 0.72, ('c8a878', 'b8986c', 'c4b47c')[int(s) % 3], 0.8)
    for off in (7.6, 8.8, 10.2, 11.8, 13.4):          # and beside the lane to ul. Podleska
        for s in np.arange(809, 864, 1.7):
            scene.put('reeds', *south.at(s + off, off + math.sin(s * 2.3) * 0.6)[:2], s * 1.7, 1.0, ('d8c08a', 'ccb47c', 'b8b878', 'a8b070')[int(s) % 4], 1.0)
    for street, s0, s1, near, far, every, kinds, tints in (
            (north, 262, 398, 1.0, 12, 0.8, ('grass',), None), (north, 484, 800, 1.2, 5.5, 1.8, ('grass',), None), (north, 990, 1130, 1.0, 9, 0.9, ('grass',), None), (north, 1238, 1330, 1.6, 9, 0.9, ('grass', 'grass', 'reeds'), None),
            (north, 1330, 1600, 1.4, 4, 1.4, ('grass',), None), (north, 1600, 1984, 1.4, 6, 1.5, ('grass',), None), (south, 1204, 1306, 1.4, 6, 1.4, ('grass',), None), (south, 900, 1012, 1.0, 5, 1.8, ('grass',), ('9cc05c', 'a8c868', 'b8b870')),
            (south, 20, 540, 1.4, 3.2, 3.0, ('grass',), ('9cc05c', 'a8c868', 'b9b068')), (south, 1600, 1842, 1.0, 4, 2.4, ('grass',), ('8cb850', '9cc05c', 'a8c868'))):
        road.tufts(street, s0, s1, near, far, every, kinds, tints or ('cdb878', 'b9b068', 'd8c48c', 'c8b47c'))
