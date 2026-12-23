"""ul. Cieszyńska: the dual carriageway through the north of the town, from the interchange with Beskidzka to the forest in the west.

Seen in Street View (autumn 2026): galvanised rails on both sides and along the median, lamps with two arms, uncut straw-coloured
verges, a charcoal noise barrier under red creeper, columnar maples beside ul. Dzieńdziela, halls and a petrol station.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from houses import lettering, patch
from land import Street
from mesh import Model
from roadside import HALL, Roadside, canopy, plain

CUSHIONS = 'panel=Cushions:3a4644 high=4.0 post=Plain:4f9a6a step=5 wide=0.18 tall=4.12 base=Concrete:8d8f8c low=0.3'
CREEPER = ('a8402c', 'c2583a', '8f3a2c', '6d7a3a', '7c8a40')
CONCRETE_PANELS = 'panel=Panel:b8ab96 high=2.0 post=Concrete:b3a896 step=2.1 wide=0.16 tall=2.05'
OLD_PANELS = 'panel=Panel:746b60 high=2.2 post=Concrete:6d655b step=2.1 wide=0.16 tall=2.25'
WHITE_PANELS = 'panel=Panel:d3d0c8 high=2.2 post=Concrete:c2beb4 step=2.1 wide=0.16 tall=2.25'
DARK_BOARDS = 'panel=Boards:4e3e34 high=2.0 post=Plain:3f3129 step=2.4'
MESH = 'panel=Mesh:4a4f53 high=1.7 post=Plain:4a4f53 step=2.5'
STEEL_BARS = 'panel=Bars:a4aeb3 high=1.1 post=Plain:9aa4a9 step=2 base=Concrete:b3b1aa low=0.25'
TUBE_RAIL = 'panel=Tubes:c8c4b8 high=1.1 post=Plain:bdb9ad step=1.5 wide=0.07 base=Concrete:b3b1aa low=0.2'

GREY_WORKSHOP = dict(floors=1, storey=5.0, wall='c6cac9', plinth=0.3, front='G.G.S', side='S.S', back='S.S', roof='flat', over=0.12, edge='4d5356', garage='4a5054', garage_wide=True, chimneys=0, plot=False,
                     bands=[(3.9, 5.2, 'Corrugated:596064')])
CONTAINER = dict(floors=1, storey=2.7, wall='Corrugated:d8dcdc', plinth=0.1, front='dw.w', side='w', back='w.w', roof='flat', over=0.05, edge='3f6fa0', bands=[(2.45, 2.75, 'Plain:3f6fa0')], chimneys=0, hatch=False, plot=False, canopy=None)
HOUSE = dict(fence='none', sides='none', drive='none', path='none')

LOOKS = {
    # North side, from the interchange to the west.
    'f895bbdb': {**GREY_WORKSHOP, 'name': 'Dzieńdziela 9'},
    '54474a89': dict(name='Dzieńdziela 7', floors=1, storey=5.2, wall='bdb3a2', plinth=0.3, front='G.G.G', side='S.S', back='S.S.S', roof='flat', over=0.15, edge='6b655c', garage='43474a', garage_wide=True, chimneys=0, plot=False),
    '37001dd7': dict(name='Dzieńdziela 7 annex', floors=1, storey=3.4, wall='bdb3a2', plinth=0.2, front='S', side='S.S', back='', roof='flat', over=0.1, edge='6b655c', chimneys=0, plot=False),
    'c5522aa6': {**HOUSE, 'name': 'Dzieńdziela 5', 'floors': 2, 'wall': 'e6e2d6', 'win': 'W', 'front': 'wwdww/wwbww', 'side': 'w.w/w.w', 'edge': '574a40', 'over': 0.3, 'plants': 'thuja@1.5*4 shrub*3 fruit*2'},
    'a7759970': {**HOUSE, 'name': 'Konopnickiej 1', 'floors': 2, 'wall': 'dccfae', 'roof': 'gable', 'pitch': 36, 'roof_look': 'RoofTile:7a4234', 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'plants': 'spruce fruit*2 shrub*3'},
    '71426be2': {**HOUSE, 'name': 'Przyjaźni 2B', 'floors': 2, 'wall': 'efece4', 'win': 'A', 'front': 'wdw/wbw', 'side': 'w.w/w.w', 'edge': '3f4246', 'over': 0.1},
    '4d71b552': dict(name='Dzieńdziela 8', floors=1, storey=3.0, wall='c9c2b2', roof='gable', pitch=22, roof_look='RoofSheet:5b4a40', front='dw', side='w', back='w', chimneys=0, plot=False),
    '48ad3e3f': dict(name='Trolley shelter', floors=1, storey=2.5, wall='Slats:7d868a', front='', side='', back='', roof='flat', over=0.25, edge='c03a34', plinth=0.05, chimneys=0, hatch=False, plot=False),
    'fb995160': dict(name='Narcyzów 6 hall', floors=1, storey=4.6, wall='Corrugated:b5b9bb', roof='gable', pitch=9, roof_look='RoofSheet:6f8294', front='S.G', side='S.S', back='S.S', plinth=0.2, garage='6f8294', garage_wide=True, over=0.3, edge='5d7082', chimneys=0, plot=False),
    '87e4dfe8': dict(name='Narcyzów 6', floors=1, storey=4.6, wall='Corrugated:b5b9bb', roof='gable', pitch=9, roof_look='RoofSheet:6f8294', front='S.S.S', side='S.G', back='S.S', plinth=0.2, garage='6f8294', garage_wide=True, over=0.3, edge='5d7082', chimneys=0,
                     plot=False, extras=[lettering('front', 'WARSZTAT', at=0.5, up=3.2, wide=4.4)]),
    '237a2688': {**HALL, 'name': 'Narcyzów 6A', 'storey': 5.4, 'wall': 'Corrugated:5a5f66', 'front': 'G.S.G', 'edge': '3d4247', 'garage': '8b9195', 'garage_wide': True},
    '2caec8d0': {**HALL, 'name': 'Narcyzów 6A annex', 'storey': 3.4, 'wall': 'Corrugated:5a5f66', 'front': 'S', 'side': 'S', 'back': '', 'edge': '3d4247'},
    '2285fa0e': {**HALL, 'name': 'Narcyzów 6A shed', 'storey': 3.2, 'wall': 'c9c7be', 'front': 'g', 'side': '', 'back': ''},
    '8a644f06': {**HOUSE, 'name': 'Narcyzów 8', 'floors': 1.5, 'wall': 'e9e2cf', 'roof': 'gable', 'pitch': 40, 'roof_look': 'RoofTile:6d4034', 'front': 'wdw', 'side': 'w.w', 'plants': 'spruce fruit*3 bush*2 roses'},
    '7f936014': {**HOUSE, 'name': 'Narcyzów 8 annex', 'floors': 1, 'wall': 'Brick:96604a', 'roof': 'gable', 'pitch': 30, 'roof_look': 'RoofTile:7a4636', 'front': 'dw', 'side': 'w', 'back': 'n.n', 'plot': False},
    'fdff9ed0': {**HOUSE, 'name': 'Narcyzów 10', 'floors': 1.5, 'wall': 'd9d2c2', 'roof': 'gable', 'pitch': 42, 'roof_look': 'RoofTile:4b4a4c', 'front': 'wdw', 'side': 'w.w', 'plants': 'thuja*3 fruit*2 shrub*3'},
    # South side, from the west to the interchange.
    '1b7b35e3': {**HALL, 'name': 'Salwatorska 4', 'storey': 6.5, 'wall': 'Corrugated:c6ccce', 'front': 'S.S.G', 'edge': '3f6fa0'},
    '0556ea3c': {**CONTAINER, 'name': 'Salwatorska 2 office', 'floors': 2, 'front': 'wdw/www', 'side': 'w.w/w.w', 'back': 'w.w/w.w', 'bands': [(5.1, 5.45, 'Plain:3f6fa0')]},
    'a9b8a0e9': {**HALL, 'name': 'Salwatorska 2 store', 'storey': 5.0, 'wall': 'Corrugated:b9c2c6', 'front': 'G', 'side': 'S.S.S', 'back': ''},
    'a8171be9': {**CONTAINER, 'name': 'Salwatorska 2 containers', 'front': 'w.dw.w', 'side': 'w'},
    '6403101d': {**HALL, 'name': 'Salwatorska 2 hall', 'storey': 5.6, 'wall': 'Corrugated:c9cdce', 'front': 'G.S.G.S', 'side': 'S', 'edge': '7b2f2c'},
    '15f11553': {**CONTAINER, 'name': 'Salwatorska 4 sheds', 'front': 'g.g.g', 'side': ''},
    '6fae036a': {**HALL, 'name': 'Grey hall', 'storey': 4.4, 'wall': 'Corrugated:cfd2d1', 'front': 'G.G.G', 'side': 'S.S', 'back': 'G.G.G', 'garage': '3f4447', 'garage_wide': True, 'edge': '54595c'},
    'e1b3d1bd': {**CONTAINER, 'name': 'Office containers'},
    'a87ac6cd': {**CONTAINER, 'name': 'Office containers behind', 'wall': 'Corrugated:9db0bb'},
    'efca4b28': {**CONTAINER, 'name': 'Containers', 'wall': 'Corrugated:5a7fa6', 'front': '', 'back': '', 'side': ''},
    '3c697213': {**HALL, 'name': 'Warehouse', 'storey': 7.0, 'wall': 'Corrugated:c2c6c6', 'roof': 'gable', 'pitch': 7, 'roof_look': 'RoofSheet:8a8f92', 'over': 0.3},
    'ec37a19f': {**HALL, 'name': 'White-columned hall', 'storey': 6.4, 'wall': 'd9d6cc', 'front': 'S.S.G.S', 'edge': '8d5a44'},
    '6bf4e54a': {**HALL, 'name': 'Low store', 'storey': 3.4, 'wall': 'b9b4a6', 'front': 'g.g.g.g', 'side': '', 'back': 's.s.s'},
    '6b3cc235': {**HALL, 'name': 'Wholesale hall', 'storey': 9.5, 'wall': 'Corrugated:e3e5e4', 'front': 'S..S..S..S..S..G..G..S..S..S', 'side': 'S..S..S', 'back': '', 'bands': [(8.0, 9.7, 'Corrugated:b3312f')], 'edge': '8f2826',
                     'extras': [lettering('front', 'HURTOWNIA', at=0.3, up=5.6, wide=9.0)]},
    '2c5e967e': dict(name='Cieszyńska 19', floors=1, storey=4.4, wall='53585a', plinth=0.2, front='SdS', side='S.S.S', back='S.n', roof='flat', over=0.1, edge='2f3335', edge_height=0.5, chimneys=0, door='dark', plot=False,
                     bands=[(3.3, 4.6, 'Boards:8a6a48')], extras=[patch('front', 'Plain:c9a23a', 0.62, 0.86, 3.5, 3.75)]),
    '76e6f23c': dict(name='Cieszyńska 17', floors=1, storey=4.3, wall='eceeec', plinth=0.2, front='ShHS', side='S.S', back='S.d.S', roof='flat', over=0.15, edge='1f7a4a', edge_height=0.6, chimneys=0, door='steel', plot=False,
                     extras=[lettering('front', 'PALIWA', at=0.5, up=3.15, wide=4.2)]),
    '448fa0a5': dict(name='Jasna 9 restaurant', floors=1.5, storey=2.9, wall='f0ede4', roof='gable', pitch=42, roof_look='RoofTile:3f3a38', front='wwdDww', side='w.w/.w.', back='wwwww', roof_front='D.D.D', stripes=('4e3a2c', 1.3, 0.16), striped=('front', 'left', 'right'),
                     over=0.7, plinth=0.4, soffit='4e3a2c', edge='3f2f26', door='wood', chimneys=2, fence='none', sides='none', drive='none', yard='Setts:a59f93', plants='ball*4 cone*2 roses*4'),
    'd36c8629': dict(name='Jasna 9 hotel', floors=2, storey=2.9, wall='f0ede4', roof='gable', pitch=38, roof_look='RoofTile:3f3a38', front='wdw/wbw', side='w.w/w.w', stripes=('4e3a2c', 1.5, 0.16), over=0.6, soffit='4e3a2c', edge='3f2f26', chimneys=1, fence='none',
                     sides='none', drive='none', plants='ball*2 thuja*2'),
    '885c7f2d': {**HALL, 'name': 'Jasna 9 banquet hall', 'storey': 3.6, 'wall': 'e9e5d9', 'front': 'WWdWW', 'side': 'W', 'back': 'n.n', 'edge': '4a3a30', 'over': 0.4},
    '0d73cfe9': {**HALL, 'name': 'Long hall', 'storey': 5.4, 'wall': 'Panel:a7a79f', 'front': 'S.S.S.G.S.S.S.G.S.S', 'back': 'S.S.S.S.S.S.S.S', 'side': 'G', 'edge': '66696a'},
    '891bb493': {**HALL, 'name': 'Long hall store', 'storey': 4.6, 'wall': 'c9c4b4', 'front': 'S.h.S', 'side': 'S.G.S', 'edge': '66696a'},
    '4420efb7': dict(name='Pale house', floors=1, storey=2.8, wall='e3ddcb', roof='gable', pitch=30, roof_look='RoofTile:5a4036', front='w', side='dw', back='w', plot=False, chimneys=1),
    'bfcdabe1': {**HALL, 'name': 'Waryńskiego 35', 'storey': 4.2, 'wall': 'e2dccd', 'front': 'h.H.h', 'side': 'S.S', 'edge': '6a4a36'},
}
DZIENDZIELA = [(-782.1, -972.9), (-657.5, -988.7), (-550.4, -1003.2), (-462.4, -1017.8), (-427.2, -1022.1), (-351.7, -1027.1), (-317.2, -1027.8), (-232.5, -1022.5), (-177.9, -1019.6), (-168.8, -1023.3), (-162.9, -1028.5), (-158.7, -1040.3), (-150.0, -1118.0)]
ASPHALT, PAVERS = 'Asphalt:8c8e8f', 'Pavers:a5a19a'
LANES = [
    (DZIENDZIELA, 5.6, ASPHALT), ([(-550.4, -1003.2), (-551.6, -1062.0)], 5.2, ASPHALT), ([(-427.2, -1022.1), (-423.0, -1078.0)], 5.2, ASPHALT), ([(-317.2, -1027.8), (-313.4, -1094.0)], 4.6, 'Pavers:a39a94'),
    ([(-232.5, -1022.5), (-237.3, -1053.5), (-237.4, -1086.0)], 4.6, 'Pavers:a39a94'), ([(-657.5, -988.7), (-654.6, -1032.0)], 5.2, ASPHALT),
    ([(-541.2, -1012.3), (-433.3, -1026.3), (-420.5, -1027.8), (-320.8, -1032.6), (-238.8, -1028.0), (-185.7, -1024.6), (-172.0, -1030.0)], 1.8, PAVERS), ([(-653.0, -995.4), (-558.4, -1008.7)], 1.8, PAVERS),
    ([(-153.6, -1037.4), (-129.6, -1032.0), (-93.0, -1010.1), (-82.2, -1002.7), (-75.3, -1002.2), (-40.8, -1003.7), (-27.7, -1009.7), (0.5, -1032.1), (24.5, -1039.0), (36.0, -1046.0)], 2.0, 'Asphalt:9a9b9a'),
    ([(-1450.7, -700.0), (-1457.8, -700.6), (-1594.7, -671.6)], 4.6, ASPHALT), ([(-1463.0, -704.0), (-1590.0, -677.0)], 1.7, 'Pavers:9e9a94'),
    ([(-1213.4, -780.6), (-1284.8, -755.7), (-1331.3, -742.5), (-1351.1, -738.2), (-1363.6, -736.5), (-1406.7, -741.8), (-1417.0, -740.0)], 5.6, ASPHALT),
    ([(-1213.4, -780.6), (-1209.2, -772.7), (-1163.7, -789.1), (-1146.0, -794.0)], 2.2, 'Pavers:b0a79c'), ([(-1092.0, -820.0), (-1011.6, -847.5), (-974.0, -856.0)], 2.2, 'Pavers:b0a79c'),
    ([(-749.0, -888.0), (-732.6, -886.9), (-711.7, -880.4), (-701.6, -873.9), (-641.7, -874.2), (-638.7, -914.0), (-634.5, -924.0)], 6.4, ASPHALT),
    ([(-729.2, -878.2), (-741.1, -883.1), (-839.9, -852.8), (-837.5, -841.5), (-865.1, -834.4)], 2.0, 'Pavers:b0a79c'), ([(-212.6, -986.0), (-226.1, -898.6)], 3.2, 'Gravel:b3aa98'),
]


def build(scene):
    west = Street('Cieszyńska west', [(307.9, -981.6), (277.9, -969.6), (220.0, -953.6), (159.6, -949.4), (120.2, -952.8), (-265.2, -1006.3), (-332.7, -1010.7), (-408.6, -1004.7), (-469.4, -991.0), (-559.2, -964.3), (-586.8, -956.0),
                                      (-877.3, -869.5), (-930.7, -853.1), (-941.8, -849.7), (-953.0, -846.5), (-1056.2, -815.4), (-1117.1, -792.3), (-1138.8, -784.0), (-1289.3, -729.8), (-1372.6, -709.7), (-1471.6, -689.1), (-1649.6, -649.9)])
    east = Street('Cieszyńska east', [(-1651.7, -638.7), (-1361.6, -700.8), (-1322.8, -710.0), (-1249.8, -731.3), (-1134.4, -774.7), (-1108.0, -784.1), (-981.1, -826.5), (-963.1, -832.3), (-929.5, -839.5), (-918.7, -842.8), (-876.9, -855.5),
                                      (-831.7, -869.4), (-750.4, -894.3), (-632.5, -930.4), (-554.8, -954.1), (-494.7, -972.5), (-435.8, -988.2), (-381.9, -996.9), (-313.5, -999.3), (-266.6, -995.7), (-65.9, -967.8), (50.7, -951.6), (118.8, -942.2),
                                      (159.4, -939.0), (228.9, -944.3), (276.2, -956.7), (306.6, -969.1), (362.7, -999.6), (393.1, -1024.0), (413.1, -1040.1)])
    yards = [box(-1505, -652, -1345, -575), box(-1130, -745, -975, -630), box(-775, -925, -628, -796)]
    forecourts = [
        (Polygon([(-384, -1032), (-325, -1031), (-325, -1044), (-344, -1049), (-346, -1090), (-384, -1088)]), 'Pavers:a39d93'), (Polygon([(-286, -1029), (-246, -1027), (-245, -1062), (-286, -1066)]), 'Pavers:a39d93'),
        (Polygon([(-1490, -648), (-1352, -640), (-1352, -580), (-1500, -576)]), 'Gravel:b0aca2'), (Polygon([(-1296, -716), (-1206, -718), (-1200, -640), (-1300, -640)]), 'Gravel:aaa69c'),
        (Polygon([(-1126, -742), (-985, -742), (-985, -724), (-1126, -724)]), 'Asphalt:8a8b8b'), (Polygon([(-748, -884), (-712, -876), (-636, -870), (-636, -838), (-694, -826), (-702, -806), (-752, -804)]), 'Asphalt:8a8b8b'),
        (Polygon([(-606, -924), (-556, -926), (-556, -888), (-608, -886)]), 'Setts:a59f93'), (Polygon([(-1545, -699), (-1497, -709), (-1494, -688), (-1540, -678)]), 'Pavers:9b978f'),
    ]
    road = Roadside(scene, 'Cieszyńska', west, east, LOOKS, more=yards, lanes=LANES, forecourts=forecourts, without=('0bc8e559',))
    road.raise_houses(plain)
    road.lay_out(defaults=lambda h: 'none', side_styles=['none'], reach=14)

    road.middle(gaps=(330, 760, 1130, 1530, 1850))
    fence = scene.model('Cieszyńska fences')
    barrier(road, west)
    buildings(scene, road, fence)
    furniture(scene, road, west, east)
    footbridge(scene, road)
    plants(scene, road, west, east)
    dry = unary_union([west.strip(545, 905, 5, 23), east.strip(1180, 1530, 5, 24), west.strip(1880, 2018, 5, 26), west.strip(290, 440, 5, 26), east.strip(0, 90, 5, 14)])
    road.ground([(LineString([(-1577, -640), (-1430, -672)]).buffer(16), 'Litter:86704c'), (east.strip(215, 300, 6, 14), 'Litter:8d7650'), (dry, 'rough')], wide=6.2)


def barrier(road, west):
    """Rails along the road and the noise barrier with its creeper."""
    road.screen(west, 902, 1246, 2.7, CUSHIONS, CREEPER, 0.62)
    road.rails(west, (0, 440), (520, 1500), (1700, 1745), (1860, 2018))
    road.rails(road.back, (0, 330), (430, 520), (560, 1180), (1290, 1360), (1540, 2120))


def buildings(scene, road, fence):
    """Yards, walls and what the petrol station and the hotel are known by."""
    for points, style in (
            ([(-1597, -677.5), (-1545, -688.5), (-1497, -699.0)], CONCRETE_PANELS), ([(-1450, -712), (-1424, -717), (-1423, -734)], DARK_BOARDS),
            ([(-435, -974), (-407, -976), (-380, -977.5), (-342, -979)], OLD_PANELS), ([(-342, -979), (-318, -981), (-294, -984)], WHITE_PANELS), ([(-294, -984), (-258, -980), (-231, -976.5)], OLD_PANELS),
            ([(-1500, -649), (-1470, -650), (-1352, -640)], MESH), ([(-1298, -717), (-1240, -720), (-1206, -722)], MESH), ([(-409, -1031.4), (-384, -1033)], MESH), ([(-321, -1032.4), (-288, -1030)], MESH), ([(-606, -885), (-608, -924)], MESH),
            ([(-1152, -793.5), (-1163, -790.8), (-1207, -775)], STEEL_BARS), ([(-1100, -812), (-1087, -818.6), (-1060, -828)], STEEL_BARS)):
        line = LineString(points).difference(road.open.union(road.asphalt.buffer(1.0)))
        for part in getattr(line, 'geoms', [line]):
            if part.length > 2:
                scene.fence(fence, part, style)
    m = scene.model('Petrol station')
    c, s = math.cos(math.radians(-58)), math.sin(math.radians(-58))
    roof = Polygon([(-685 + u * c - v * s, -854 + u * s + v * c) for u, v in ((-13.5, -4.6), (13.5, -4.6), (13.5, 4.6), (-13.5, 4.6))])
    canopy(m, scene.land, roof, 5.0, 'f2f4f2', '1f7a4a', [(-685 + u * c, -854 + u * s) for u in (-8.5, 0, 8.5)])
    scene.taken.add(roof)
    # The price sign of the station, the pole sign of the restaurant and the tower of the hotel.
    for x, z, picture, wide, y0, y1, pole in ((-742, -889.5, 'Pylon', 2.2, 1.2, 8.2, 'd5dad8'), (-560.5, -936.5, 'Tower', 1.7, 0.4, 14.0, '2a4d3e')):
        m.place(x, scene.land.height(x, z), z, 0.35)
        for turn in (0, 1):
            m.place(x, scene.land.height(x, z), z, -1.2 + turn * math.pi)
            m.paint(picture)
            m.pane((-wide / 2, y0, 0.26), (wide / 2, y0, 0.26), (wide / 2, y1, 0.26), (-wide / 2, y1, 0.26))
        m.paint('Plain', pole)
        m.box(-wide / 2, 0.0 if picture == 'Tower' else y0, -0.25, wide / 2, y1, 0.25, 'dfb')
        m.box(-0.35, -0.3, -0.12, 0.35, y0, 0.12, 'du')
        scene.fences.boxes.append((x - 0.9, z, x + 0.9, z, 6.0))
    x, z = -752, -873
    m.place(x, scene.land.height(x, z), z, -1.2)
    m.paint('Plain', '6f777b')
    m.tube((0, -0.3, 0), (0, 13.5, 0), 0.3, 7, 0.2)
    m.paint('Plain', '53585a')
    m.box(-2.1, 12.6, -0.25, 2.1, 16.0, 0.25, '')
    m.paint('Plain', 'd8a93a')
    for side in (0.27, -0.27):
        m.towards([(-1.2, 13.3, side), (1.2, 13.3, side), (0, 15.3, side)], (0, 0, side))
    m.place()


def furniture(scene, road, west, east):
    road.gantry(west, 967, [('SignWest', -2.9, 3.6, 2.7), ('SignTrade', 3.3, 3.4, 2.2)])
    road.gantry(west, 1384, [('SignWest', -2.6, 3.6, 2.7), ('SignTrade', 3.2, 3.2, 2.1)])
    road.gantry(east, 640, [('SignEast', -2.6, 3.6, 2.7), ('SignSmall', 3.0, 3.2, 2.2)])
    road.gantry(east, 1020, [('SignEast', -2.6, 3.6, 2.7), ('SignTown', 3.0, 3.4, 2.6)])
    road.signs(('sign_road', west, 372, 7.6), ('sign_lanes', west, 1010, 7.4), ('sign_warning', west, 1880, 7.0), ('sign_road', west, 862, 7.6), ('sign_lanes', west, 1990, 7.6), ('sign_road', west, 1700, 8.2), ('sign_lanes', west, 1196, 7.0),
               ('sign_speed', east, 322, 7.2), ('sign_road', east, 345, 8.4), ('sign_road', east, 1400, 7.8), ('sign_lanes', east, 560, 7.8), ('sign_warning', east, 1225, 7.0), ('sign_speed', east, 1880, 7.2),
               ('billboard', west, 1392, 14.5, 12), ('billboard_mast', west, 1782, 17, 10), ('billboard', east, 428, 12.5, -14), ('billboard', east, 446, 12.8, -10), ('billboard_mast', east, 842, 15, -8), ('billboard', east, 772, 14, -12),
               ('billboard', east, 905, 13, -14), ('billboard_mast', east, 1046, 15, -10), ('billboard', east, 690, 24, -20))
    road.outer_lamps(west, (200, 545), (1290, 1500))
    road.outer_lamps(east, (430, 740), (1590, 1900))
    rng = random.Random('cieszynska')
    for x, z, yaw, kind, tint in ((-1405, -632, 1.5, 'trailer', 'ffffff'), (-1462, -600, 0.2, 'container', '3f6fa0'), (-1455, -600, 0.2, 'container', '8a3a32'), (-1390, -590, 1.6, 'container', '3f6fa0'), (-1366, -626, 1.5, 'trailer', 'ffffff'),
                                  (-1228, -710, 1.8, 'container', '2f5f8f'), (-1217, -706, 1.8, 'container', '2f5f8f'), (-1290, -688, 0.1, 'trailer', 'ffffff'), (-1040, -737, 1.4, 'trailer', 'ffffff'), (-1064, -733, 1.4, 'trailer', 'ffffff'),
                                  (-1020, -882, 0.7, 'trailer', 'ffffff'), (-1027, -876, 0.7, 'trailer', 'ffffff'), (-655, -832, 1.5, 'trailer', 'ffffff'), (-668, -885, 1.4, 'container', 'c8722f')):
        shape = Point(x, z).buffer(3)
        if not scene.land.on_road.intersects(shape) and not scene.land.keep_clear.intersects(shape):
            scene.put(kind, x, z, yaw, 1.0, tint)
            scene.taken.add(shape)
    for spots, ux, uz in (([(-735, -850 - k * 2.8) for k in range(8)], 1, 0.1), ([(-724, -851 - k * 2.8) for k in range(7)], 1, 0.1), ([(-656 + k * 2.8, -866) for k in range(5)], 0.05, 1), ([(-372 + k * 3.0, -1036.5) for k in range(6)], 0, 1),
                          ([(-278 + k * 3.1, -1033) for k in range(5)], 0, 1), ([(-600 + k * 3.0, -927) for k in range(8)], 0.1, 1), ([(-1530 + k * 3.0, -690 - k * 0.6) for k in range(6)], 0.2, 1), ([(-1284 + k * 3.0, -711 - k * 0.1) for k in range(6)], 0, 1)):
        for x, z in spots:
            if rng.random() < 0.6:
                road.stand(x, z, ux, uz, rng)
    scene.put('shelter', -349.0, -1021.6, math.pi)


def footbridge(scene, road):
    """The footbridge from ul. Skrajna to the meadows: a light deck on splayed concrete legs, with stairs at both ends."""
    m, land = scene.model('Footbridge'), scene.land
    a, b = (-75.8, -996.5), (-83.2, -952.5)
    n = math.dist(a, b)
    ux, uz = (b[0] - a[0]) / n, (b[1] - a[1]) / n
    yaw = math.atan2(ux, uz)
    top = max(land.height(*road.out.at(390)[:2]), land.height(*road.back.at(1630)[:2])) + 5.6
    m.place(a[0], top, a[1], yaw)          # +z runs along the deck
    m.paint('Plain', '8b2f36')
    m.box(-1.55, -0.34, 0, 1.55, 0.06, n, '')
    m.paint('Concrete', 'a9aaa6')
    m.box(-1.2, -0.85, 0, 1.2, -0.34, n, 'u')
    m.box(-1.42, 0.06, 0, 1.42, 0.08, n, 'dlrbf')
    m.paint('Railing', '9fb0ba')
    for x in (-1.5, 1.5):
        m.pane((x, 0.06, n), (x, 0.06, 0), (x, 1.16, 0), (x, 1.16, n), n / 1.2)
    # Legs where they stand clear of the asphalt.
    legs = []
    for t in (5.5, n - 5.0):
        x, z = a[0] + ux * t, a[1] + uz * t
        foot = land.height(x, z) - top
        m.paint('Concrete', '8b939b')
        for s in (-1, 1):
            m.beam((s * 0.35, foot - 0.4, t), (s * 1.25, -0.85, t), 0.45, 0.6)
        m.paint('Concrete', '3f5a4c')
        m.box(-0.75, foot - 0.3, t - 0.5, 0.75, foot + 0.55, t + 0.5)
        legs.append((x - 0.7, z, x + 0.7, z, 6.0))
    # A flight of stairs with a landing at either end, turned beside the bridge.
    for t, away in ((0, -1), (n, 1)):
        x, z = a[0] + ux * t, a[1] + uz * t
        foot = land.height(x, z) - top
        count = 9
        for k in range(count):
            y0, y1 = foot * (k + 1) / count, foot * k / count
            z0, z1 = t + away * (k * 1.05), t + away * ((k + 1) * 1.05)
            m.paint('Concrete', 'b3b1aa')
            m.box(-1.3, foot - 0.4, min(z0, z1), 1.3, y0 + 0.25, max(z0, z1))
        m.paint('Railing', '9fb0ba')
        for x0 in (-1.3, 1.3):
            low = t + away * count * 1.05
            m.pane((x0, 0.1, t), (x0, foot + 0.3, low), (x0, foot + 1.4, low), (x0, 1.2, t), 8)
        cx, cz = x + ux * away * 4.7, z + uz * away * 4.7
        legs.append((cx - uz * 1.3 - ux * 4.7, cz + ux * 1.3 - uz * 4.7, cx - uz * 1.3 + ux * 4.7, cz + ux * 1.3 + uz * 4.7, 4.0))
        legs.append((cx + uz * 1.3 - ux * 4.7, cz - ux * 1.3 - uz * 4.7, cx + uz * 1.3 + ux * 4.7, cz - ux * 1.3 + uz * 4.7, 4.0))
        scene.taken.add(LineString([(x, z), (x + ux * away * 9.5, z + uz * away * 9.5)]).buffer(1.8))
    m.place()
    scene.fences.boxes += legs


def plants(scene, road, west, east):
    woods = unary_union([Polygon(a['pts']).buffer(0) for a in scene.land.osm['areas'] if a['shape'] == 'poly' and a['cls'] in ('forest', 'wood', 'scrub') and len(a['pts']) > 2])
    mixed = 'oak*4 maple*4 ash*3 birch*2 gold*2 rust acacia*2'
    # Columnar maples between the road and ul. Dzieńdziela.
    road.row(west, 556, 836, 9.7, 'column', 8.0, 1.0, 0.25, gap=0.5)
    road.wood(woods, mixed, seed='woods')
    road.wood(west.strip(425, 525, 7.5, 30), 'oak*3 birch*3 maple*3 gold', seed='n1')
    road.wood(west.strip(300, 385, 13, 34), 'willow*2 birch*3 ash', 9, brush=0.3, seed='n2')
    road.wood(west.strip(905, 1240, 10.5, 34), 'ash*3 maple*3 oak*2 gold birch', 7.5, near=4.2, brush=0.0, seed='n3')
    road.wood(west.strip(1318, 1452, 13, 34), 'oak*2 ash*2 gold birch*2', 12, brush=0.15, seed='n4')
    road.wood(west.strip(1905, 2018, 8.5, 30), 'birch*2 maple*2 gold willow', 9, brush=1.0, seed='n5')
    road.wood(east.strip(0, 95, 8.5, 26), 'birch*3 gold*2 maple', 8, brush=0.8, seed='s1')
    road.wood(east.strip(330, 520, 8.5, 26), 'maple*3 ash*2 gold birch acacia', 8.5, brush=0.8, seed='s2')
    road.wood(east.strip(545, 735, 10, 40), 'maple*2 ash*2 gold*2 willow rust', 9, brush=0.6, seed='s3')
    road.wood(east.strip(1195, 1345, 8.5, 22), 'acacia*4 ash gold fruit*2', 8.5, brush=0.7, seed='s4')
    road.wood(east.strip(1550, 1740, 8.0, 26), 'maple*3 birch*2 ash*2 gold', 8, brush=0.7, seed='s5')
    road.row(east, 205, 330, 9.0, 'ash maple ash gold', 7.5, 0.9)
    # Single trees and shrubs on the lawns.
    road.row(west, 1520, 1745, 9.5, 'birch birch birch gold', 13, 0.95, 2.0)
    road.row(west, 1512, 1750, 12.5, 'cone shrub cone rust@0.4 shrub', 9, 1.1, 2.5)
    road.row(east, 1036, 1124, 10.5, 'birch ball shrub', 9, 1.0, 1.5)
    road.row(east, 1136, 1180, 9.5, 'ball bush cone', 5, 1.1, 1.0)
    road.trees(('willow@1.15', -545, -981), ('willow@0.9', -462, -1006), ('birch', -455, -1008), ('birch@1.1', -500, -996), ('willow', -20, -988), ('birch', -34, -992), ('willow@0.8', 4, -984),
               *((f'thuja@{1.7 + 0.1 * (k % 3)}', -340 + k * 1.3, -1036.5) for k in range(8)), ('spruce', -300, -1040), ('fruit', -305, -1046), ('birch', -215, -1034), ('fruit', -200, -1040), ('fruit@1.2', -190, -1046),
               ('maple', -600, -905), ('gold', -612, -915), ('birch@1.1', -648, -912), ('birch', -655, -905), ('spruce', -690, -892), ('ball', -748, -893), ('shrub', -745, -896), ('ball', -738, -895), ('ash', -770, -872), ('maple', -782, -862))
    for s0, s1, street in ((545, 905, west), (290, 440, west), (1880, 2018, west), (0, 220, east), (1180, 1530, east), (600, 730, east), (860, 1000, east)):
        road.tufts(street, s0, s1, 1.4, 6.5, 1.5, ('grass', 'grass', 'reeds'))
    for s0, s1, street in ((0, 290, west), (1290, 1500, west), (330, 560, east), (1540, 2110, east)):
        road.tufts(street, s0, s1, 1.4, 4.0, 3.2)
