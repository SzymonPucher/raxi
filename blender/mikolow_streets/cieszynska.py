"""ul. Cieszyńska: the dual carriageway through the north of the town, from the interchange with Beskidzka to the forest in the west.

Seen in Street View (autumn 2026): closed woods, galvanised rails where the ground falls away, elsewhere grass right up to the asphalt,
the railway on its embankment, a charcoal noise barrier under red creeper, columnar maples beside ul. Dzieńdziela, halls and a petrol station.
"""
import math
import random

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from fences import pieces, strip
from houses import lettering, patch
from land import Street
from mesh import Model
from roadside import HALL, HEM, ROAD, W_BEAM, Roadside, canopy, plain, stairs

CUSHIONS = 'panel=Cushions:5a5f56 high=4.0 post=Plain:84c09a step=5 wide=0.2 tall=4.25 base=Concrete:cbc7ba low=0.5'
RED_CREEPER, MIXED_CREEPER = ('9c2e2c', 'ac3c32', '84262a', 'a4502f'), ('98382a', 'a87a36', '7c843c', 'a84a30', '6c7a38', '8a8a40')
CONCRETE_PANELS = 'panel=Panel:b8ab96 high=2.0 post=Concrete:b3a896 step=2.1 wide=0.16 tall=2.05'
OLD_PANELS = 'panel=Panel:746b60 high=2.2 post=Concrete:6d655b step=2.1 wide=0.16 tall=2.25'
WHITE_PANELS = 'panel=Panel:d3d0c8 high=2.2 post=Concrete:c2beb4 step=2.1 wide=0.16 tall=2.25'
CREAM_PANELS = 'panel=Panel:dfd6be high=1.9 post=Concrete:d6cdb6 step=2.1 wide=0.16 tall=1.95'
DARK_GATE = 'panel=Bars:3a3e42 high=1.7 post=Plain:33373a step=2.2 wide=0.12'
WOODEN_POSTS = 'high=1.2 post=Bark:9a8a72 step=3.4 wide=0.12 tall=1.25'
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
    'c5522aa6': {**HOUSE, 'name': 'Dzieńdziela 5', 'floors': 1.5, 'storey': 3.0, 'wall': 'f1eee6', 'win': 'B', 'roof': 'gable', 'pitch': 38, 'roof_look': 'RoofTile:8a4634', 'front': 'wwdww', 'side': 'w.w/wbw', 'back': 'wwwww', 'roof_front': 'D.pp.D', 'roof_back': 'D.pp.D', 'over': 0.7, 'soffit': '6a3f2c', 'chimneys': 2, 'plants': 'thuja@1.5*4 shrub*3 fruit*2'},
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
    '8a644f06': {**HOUSE, 'name': 'Narcyzów 8', 'floors': 1.5, 'wall': 'ecdfba', 'roof': 'gable', 'pitch': 42, 'roof_look': 'RoofTile:5e3c32', 'front': 'wdw', 'side': 'w.w', 'over': 0.6, 'plants': 'fruit*2 bush*2 roses', 'yard': 'Pavers:9b978f'},
    '7f936014': {**HALL, 'name': 'Narcyzów 8 annex', 'storey': 4.0, 'wall': 'd3d5d3', 'front': 'S.S', 'side': 'S', 'back': '', 'edge': '2f3336', 'bands': [(3.0, 4.15, 'Corrugated:3a3e41')]},
    'fdff9ed0': {**HOUSE, 'name': 'Narcyzów 10', 'floors': 1.5, 'wall': 'd9d2c2', 'roof': 'gable', 'pitch': 42, 'roof_look': 'RoofTile:4b4a4c', 'front': 'wdw', 'side': 'w.w', 'plants': 'thuja*3 fruit*2 shrub*3'},
    'f86b20dd': {**HALL, 'name': 'Narcyzów 2', 'storey': 3.6, 'wall': 'dcdad2', 'front': 'S.G.S', 'edge': '54595c'},
    # South side, from the west to the interchange.
    '1b7b35e3': {**HALL, 'name': 'Salwatorska 4', 'storey': 6.5, 'wall': 'Corrugated:c6ccce', 'front': 'S.S.G', 'edge': '3f6fa0'},
    '0556ea3c': {**CONTAINER, 'name': 'Salwatorska 2 office', 'floors': 2, 'front': 'wdw/www', 'side': 'w.w/w.w', 'back': 'w.w/w.w', 'bands': [(5.1, 5.45, 'Plain:3f6fa0')]},
    'a9b8a0e9': {**HALL, 'name': 'Salwatorska 2 store', 'storey': 5.0, 'wall': 'Corrugated:b9c2c6', 'front': 'G', 'side': 'S.S.S', 'back': ''},
    'a8171be9': {**CONTAINER, 'name': 'Salwatorska 2 containers', 'front': 'w.dw.w', 'side': 'w'},
    '6403101d': {**HALL, 'name': 'Salwatorska 2 hall', 'storey': 5.6, 'wall': 'Corrugated:c9cdce', 'front': 'G.S.G.S', 'side': 'S', 'edge': '7b2f2c'},
    '15f11553': {**CONTAINER, 'name': 'Salwatorska 4 sheds', 'front': 'g.g.g', 'side': ''},
    '6fae036a': {**HALL, 'name': 'Grey hall', 'storey': 4.4, 'wall': 'Corrugated:cfd2d1', 'front': 'G.G.G', 'side': 'S.S', 'back': 'G.G.G', 'garage': '3f4447', 'garage_wide': True, 'edge': '2f4fb0', 'edge_height': 0.7},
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
    '448fa0a5': {**HALL, 'name': 'Jasna 2 machine rental', 'storey': 4.4, 'wall': 'Corrugated:e9edee', 'front': 'S.G.S', 'side': 'G', 'back': 'S.S.S', 'garage': 'b9c4cc', 'edge': '3c4246', 'edge_height': 0.5, 'bands': [(3.3, 4.1, 'Corrugated:5c666c')]},
    'd36c8629': {**CONTAINER, 'name': 'Jasna 2 office', 'floors': 2, 'storey': 2.8, 'wall': 'Corrugated:e3e6e7', 'front': 'wdw/www', 'side': 'w.w/w.w', 'back': 'w.w/w.w', 'edge': 'd8582c', 'edge_height': 0.4, 'bands': []},
    '885c7f2d': {**HALL, 'name': 'Machine store', 'storey': 3.7, 'wall': 'Corrugated:eef1f3', 'front': 'g.S.g', 'side': 'g', 'back': 'n.n', 'garage': '4a7ab0', 'edge': '8a9094'},
    '0d73cfe9': dict(name='Jasna hotel', floors=1, storey=3.3, wall='f1efe9', roof='skirt', roof_look='RoofSheet:aab1a6', skirt_height=1.9, soffit='3a2c26', win='B', front='f.f.f.f.D.f.f.f.f.f', back='w.w.w.w.w.w', side='w.w', stripes=('3a2c26', 0.2, 3.4), striped=('front', 'left'), chimneys=0, plot=False),
    'c0cf71f6': {**HALL, 'name': 'Shopping hall', 'storey': 6.6, 'wall': 'Slats:a8603c', 'front': 'S..S..h..S..S..h..S..S..h..S..S', 'side': 'S..S..S', 'back': '', 'edge': '26292b', 'edge_height': 0.4, 'bands': [(4.1, 6.8, 'Corrugated:33373a')]},
    '891bb493': {**HALL, 'name': 'Long hall store', 'storey': 4.6, 'wall': 'c9c4b4', 'front': 'S.h.S', 'side': 'S.G.S', 'edge': '66696a'},
    '4420efb7': dict(name='Pale house', floors=1, storey=2.8, wall='e3ddcb', roof='gable', pitch=30, roof_look='RoofTile:5a4036', front='w', side='dw', back='w', plot=False, chimneys=1),
    'bfcdabe1': {**HALL, 'name': 'Waryńskiego 35', 'storey': 4.2, 'wall': 'e2dccd', 'front': 'h.H.h', 'side': 'S.S', 'edge': '6a4a36'},
}
DZIENDZIELA = [(-782.1, -972.9), (-657.5, -988.7), (-550.4, -1003.2), (-462.4, -1017.8), (-427.2, -1022.1), (-351.7, -1027.1), (-317.2, -1027.8), (-232.5, -1022.5), (-177.9, -1019.6), (-168.8, -1023.3), (-162.9, -1028.5), (-158.7, -1040.3), (-150.0, -1118.0)]
ASPHALT, PAVERS = 'Asphalt:8c8e8f', 'Pavers:a5a19a'
LANES = [          # paths and service roads that the game does not know
    (DZIENDZIELA, 5.6, ASPHALT), ([(-550.4, -1003.2), (-551.6, -1062.0)], 5.2, ASPHALT), ([(-427.2, -1022.1), (-423.0, -1078.0)], 5.2, ASPHALT), ([(-317.2, -1027.8), (-313.4, -1094.0)], 4.6, 'Pavers:a39a94'),
    ([(-232.5, -1022.5), (-237.3, -1053.5), (-237.4, -1086.0)], 4.6, 'Pavers:a39a94'), ([(-657.5, -988.7), (-654.6, -1032.0)], 5.2, ASPHALT),
    ([(-541.2, -1012.3), (-433.3, -1026.3), (-420.5, -1027.8), (-320.8, -1032.6), (-238.8, -1028.0), (-185.7, -1024.6), (-172.0, -1030.0)], 1.8, PAVERS), ([(-653.0, -995.4), (-558.4, -1008.7)], 1.8, PAVERS),
    ([(-153.6, -1037.4), (-129.6, -1032.0), (-108.0, -1018.0)], 2.0, 'Asphalt:9a9b9a'),
    ([(-84.0, -1003.8), (-75.3, -1002.2), (-40.8, -1003.7), (-27.7, -1009.7), (0.5, -1032.1), (24.5, -1039.0), (36.0, -1046.0)], 2.0, 'Asphalt:9a9b9a'),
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
    railway = LineString([(x, z) for x, _, z in scene.land.game['raisedRails'][0]])
    yards = [box(-1505, -652, -1345, -575), box(-1130, -745, -975, -630), box(-775, -925, -628, -796), railway.buffer(17), box(-1480, -760, -1440, -715), box(-1428, -816, -1268, -744)]
    forecourts = [
        (Polygon([(-384, -1032), (-325, -1031), (-325, -1044), (-344, -1049), (-346, -1090), (-384, -1088)]), 'Pavers:a39d93'), (Polygon([(-286, -1029), (-246, -1027), (-245, -1062), (-286, -1066)]), 'Pavers:a39d93'),
        (Polygon([(-1490, -648), (-1352, -640), (-1352, -580), (-1500, -576)]), 'Gravel:b0aca2'), (Polygon([*east.beside(362, 452, 16).coords, (-1200, -640), (-1300, -640)]), 'Gravel:aaa69c'),
        (Polygon([(-1126, -742), (-985, -742), (-985, -724), (-1126, -724)]), 'Asphalt:8a8b8b'), (Polygon([(-748, -884), (-712, -876), (-636, -870), (-636, -838), (-694, -826), (-702, -806), (-752, -804)]), 'Asphalt:8a8b8b'),
        (Polygon([(-606, -924), (-556, -926), (-556, -888), (-608, -886)]), 'Setts:a59f93'), (Polygon([(-1545, -699), (-1497, -709), (-1494, -688), (-1540, -678)]), 'Pavers:9b978f'),
        (east.strip(1474, 1503, 5.2, 16), 'Gravel:98928a'), (east.strip(1700, 1742, 17, 31), 'Asphalt:8a8b8b'), (east.strip(779, 806, 5.2, 14), 'Pavers:b5a488'),
    ]
    # 5ce99f33 is the open roof in front of Mikołów Park, which the game brings along as a landmark.
    road = Roadside(scene, 'Cieszyńska', west, east, LOOKS, more=yards, lanes=LANES, forecourts=forecourts, without=('0bc8e559', '5ce99f33'))
    road.raise_houses(plain)
    road.lay_out(defaults=lambda h: 'none', side_styles=['none'], reach=14)

    road.middle(gaps=(330, 760, 1130, 1530, 1850), dark=[(1290, 1800)])
    fence = scene.model('Cieszyńska fences')
    railway_bridge(scene, road)
    barriers(road, west, east)
    buildings(scene, road, fence, east)
    furniture(scene, road, west, east)
    markings(road, west, east)
    footbridge(scene, road)
    plants(scene, road, west, east)
    dry = unary_union([west.strip(205, 440, 5, 23), west.strip(505, 905, 5, 23), east.strip(480, 700, 5, 45), east.strip(1375, 1475, 7.5, 23), east.strip(1660, 1760, 5, 17)])
    lawn = [(street.strip(s0, s1, 5, 24), 'Grass:7f9449') for street, s0, s1 in ((east, 0, 480), (east, 780, 1375), (east, 1840, 2146), (west, 0, 205), (west, 1300, 2018))]
    road.ground([*lawn, (dry, 'rough:23')], wide=6.2)
    road.kerbs(area=unary_union([west.strip(1500, 2018, 3, 9), east.strip(780, 860, 3, 9), east.strip(960, 1280, 3, 9)]))


def barriers(road, west, east):
    """Rails where the ground falls away or another road runs beside, and the noise barrier with its creeper."""
    for s0, s1, colours, share in ((902, 1006, RED_CREEPER, 0.34), (1006, 1112, MIXED_CREEPER, 0.62), (1112, 1196, RED_CREEPER, 0.05), (1196, 1246, RED_CREEPER, 0.3)):
        road.screen(west, s0, s1, 2.7, CUSHIONS, colours, share, 4.1)
    turn = LineString([(-898.4, -878.2), (-922.0, -881.2), (-939.0, -887.2), (-951.0, -891.6)])          # beside the lane to ul. Gliwicka
    m = road.model('barrier')
    road.scene.fence(m, turn, CUSHIONS)
    road.scene.fences.hang(m, turn, RED_CREEPER, 4.1, road.rng, -0.16, 0.45)
    road.rails(west, (0, 1246), (1302, 1395))
    road.rails(east, (572, 772), (862, 972), (1562, 1762), (1845, 2146))
    road.rails(east, (1562, 1700), gap=1.0, style=W_BEAM.replace('foot=0.46 high=0.78', 'foot=0.86 high=1.18').replace('tall=0.72', 'tall=1.12'))
    road.markers(east, (0, 560), (1290, 1480))
    road.markers(west, (560, 890), (1500, 1720), off=7.2)


def railway_bridge(scene, road):
    """The embankment of the railway and its concrete bridge over both carriageways. The game itself lays the rails on top."""
    land, stretch = scene.land, scene.land.game['raisedRails'][0]
    line = Street('Railway', [(x, z) for x, _, z in stretch])
    marks = [line.locate(x, z)[0] for x, _, z in stretch]
    over = line.line.intersection(road.asphalt.union(road.median).buffer(0.3))
    near, far = (f(line.locate(*p)[0] for part in getattr(over, 'geoms', [over]) for p in part.coords) for f in (min, max))
    half = 3.3          # of the top; the banks fall 2 metres in 3

    def top(s):
        return float(np.interp(s, marks, [y for _, y, _ in stretch]))

    def foot(s, side):
        off, y = half, top(s)
        for _ in range(8):
            off = half + 1.5 * max(0.0, y - land.height(*line.at(s, side * off)[:2]))
        return off

    def point(s, off, y=None):
        x, z, *_ = line.at(s, off)
        return x, land.height(x, z) if y is None else y, z
    bank, ivy = scene.model('Railway embankment'), 'Foliage:7f8a4a'
    walls = []
    for s0, s1, way in ((marks[0], near - 8.2, 1), (line.line.length, far + 11.0, -1)):
        count = max(2, round(abs(s1 - s0) / 9))
        steps = [s0 + (s1 - s0) * k / count for k in range(count + 1)]
        for a, b in zip(steps, steps[1:]):
            for side in (-1, 1):
                fa, fb = foot(a, side), foot(b, side)
                bank.paint(*(ivy if abs(b - s1) < 26 else 'DryGrass:a6a468').split(':'))
                bank.towards([point(a, side * fa), point(b, side * fb), point(b, side * half, top(b)), point(a, side * half, top(a))], (0, 1, 0), None, [0.85, 0.85, 1.05, 1.05])
                if top(b) - land.height(*line.at(b)[:2]) > 1.0:
                    (ax, az), (bx, bz) = (line.at(s, side * (f - 1.2))[:2] for s, f in ((a, fa), (b, fb)))
                    walls.append((ax, az, bx, bz, 3.0))
            bank.paint('Gravel', '9d968a')
            bank.towards([point(a, -half, top(a)), point(b, -half, top(b)), point(b, half, top(b)), point(a, half, top(a))], (0, 1, 0))
        # The bank ends in two quarter cones beside the abutment.
        bank.paint(*ivy.split(':'))
        for side in (-1, 1):
            wide, ring = foot(s1, side) - half, []
            for k in range(5):
                a = k / 4 * math.pi / 2
                ring.append((s1 + way * 6.6 * math.sin(a), side * (half + wide * math.cos(a))))
            for p, q in zip(ring, ring[1:]):
                bank.towards([point(*p), point(*q), point(s1, side * half, top(s1))], (0, 1, 0), None, [0.8, 0.8, 1.05])
            (ax, az), (bx, bz) = line.at(s1, side * (half + wide - 1.2))[:2], line.at(s1 + way * 5.4, side * half)[:2]
            walls.append((ax, az, bx, bz, 3.0))
    # The deck lies on two abutments and a pier beside the northern carriageway. +z runs along it.
    m, level = scene.model('Railway bridge'), top(near)
    start, long = near - 8.8, far + 11.6 - near + 8.8
    x, z, ux, uz = line.at(start)
    m.place(x, level, z, math.atan2(ux, uz))
    m.paint('Concrete', 'c3bcaa')
    m.box(-3.5, -1.2, 0, 3.5, 0.0, long, 'd')
    for side in (-1, 1):
        m.box(side * 3.56 - 0.12, -0.45, 0, side * 3.56 + 0.12, 0.4, long, 'd')
    m.paint('Plain', '6e6b64')
    m.quad((-3.5, -1.2, 0), (3.5, -1.2, 0), (3.5, -1.2, long), (-3.5, -1.2, long))
    for off in (-2.2, 0.0, 2.2):
        m.box(off - 0.3, -1.62, 0, off + 0.3, -1.2, long, 'ufb')
    m.paint('Railing', '5b666b')
    for off in (-3.56, 3.56):
        m.pane((off, 0.4, 0), (off, 0.4, long), (off, 1.45, long), (off, 1.45, 0), long / 1.2)
    ground = land.height(*line.at(near)[:2]) - level - 0.6
    ends = {'south': (5.2, 7.4), 'north': (long - 7.6, long - 5.2)}
    pier = (far + 2.3 - start, far + 3.7 - start)
    m.paint('Concrete', 'bfb9aa')
    for z0, z1 in ends.values():
        m.box(-3.5, ground, z0, 3.5, -1.2, z1, 'du')
    m.paint('Plaster', 'dedbd2')
    m.box(-2.9, ground, pier[0], 2.9, -1.2, pier[1], 'du')
    # What has been sprayed on the pier.
    for u0, u1, y0, y1, colour in ((-2.6, 1.2, 0.9, 2.3, 'f4d0dc'), (0.9, 2.7, 1.3, 2.4, 'c4ccf4')):
        m.paint('Graffiti', colour)
        m.towards([(u0, ground + 0.6 + y0, pier[0] - 0.03), (u1, ground + 0.6 + y0, pier[0] - 0.03), (u1, ground + 0.6 + y1, pier[0] - 0.03), (u0, ground + 0.6 + y1, pier[0] - 0.03)], (0, 0, -1), [(1, 1), (0, 1), (0, 0), (1, 0)])
    m.place()
    for z0, z1 in (ends['south'], ends['north'], pier):
        (ax, az), (bx, bz) = line.at(start + (z0 + z1) / 2, -3.2)[:2], line.at(start + (z0 + z1) / 2, 3.2)[:2]
        walls.append((ax, az, bx, bz, 6.0))
    # The footpath from ul. Dzieńdziela goes through the embankment in a tunnel.
    for (x, z), (tx, tz) in (((-108.0, -1018.0), (-84.0, -1003.8)), ((-84.0, -1003.8), (-108.0, -1018.0))):
        n = math.dist((x, z), (tx, tz))
        m.place(x, land.height(x, z), z, math.atan2((x - tx) / n, (z - tz) / n))
        m.paint('Concrete', 'b9b5a9')
        m.box(-1.9, -0.4, -7, 1.9, 2.9, 0, 'dbf')
        m.box(-1.9, -0.4, 0, -1.3, 2.9, 0.02, 'dblr')
        m.box(1.3, -0.4, 0, 1.9, 2.9, 0.02, 'dblr')
        m.box(-1.3, 2.4, 0, 1.3, 2.9, 0.02, 'dblr')
        m.paint('Plain', '232425')
        m.quad((-1.3, 0, 0.0), (1.3, 0, 0.0), (1.3, 2.4, 0.0), (-1.3, 2.4, 0.0))
    m.place()
    scene.fences.boxes += walls
    scene.taken.add(LineString([line.at(s)[:2] for s in (start, start + long)]).buffer(4.5))
    # Birches and brushwood on the banks beside the bridge.
    rng = random.Random('embankment')
    for end, way in ((near - 9.5, -1), (far + 12.5, 1)):
        for k in range(9):
            side = 1 if k % 2 else -1
            s, down = end + way * (k // 2) * 5.0 + rng.uniform(-1, 1), rng.uniform(0.15, 0.6)
            off = side * (half + (foot(s, side) - half) * down)
            x, y, z = point(s, off, top(s) - (foot(s, side) - half) / 1.5 * down - 0.3)
            kind = ('birch', 'birch', 'willow', 'thicket', 'acacia', 'thicket', 'clump', 'thicket', 'clump')[k]
            scene.put(kind, x, z, rng.uniform(0, 6.28), rng.uniform(0.7, 0.95), rng.choice(['b4cc84', '9cc074', 'c4cc80']), rng.uniform(0.9, 1.1), y=y)


def buildings(scene, road, fence, east):
    """Yards, walls and what the petrol station and the hotel are known by."""
    exit_wall = Street('exit', [(50.7, -951.6), (76.0, -936.2), (91.6, -921.2), (140.0, -855.0)]).beside(14, 78, 7.4)
    for points, style in (
            (exit_wall.coords, 'panel=Mesh:8f979b high=2.7 post=Plain:7f888c step=2.6 wide=0.08 base=Concrete:b3b0a6 low=1.05'), ([(-1447, -711.5), (-1465, -707.2), (-1499, -699.4)], CONCRETE_PANELS), ([(-1567, -684), (-1554, -686.7)], DARK_GATE), ([(-1597, -677.5), (-1567, -684)], CREAM_PANELS), ([(-1450, -712), (-1424, -717), (-1423, -734)], DARK_BOARDS),
            ([(-435, -974), (-407, -976), (-380, -977.5), (-342, -979)], OLD_PANELS), ([(-342, -979), (-318, -981), (-294, -984)], WHITE_PANELS), ([(-294, -984), (-258, -980), (-231, -976.5)], OLD_PANELS + ' green=8a5a40'),
            ([(-1500, -649), (-1470, -650), (-1352, -640)], MESH), (east.beside(370, 470, 15.5).coords, MESH), (east.beside(1072, 1128, 9.6).coords, WOODEN_POSTS), ([(-409, -1031.4), (-384, -1033)], MESH), ([(-321, -1032.4), (-288, -1030)], MESH),
            ([(-606, -885), (-608, -924)], MESH), ([(-545.5, -921.0), (-541.0, -915.5)], DARK_BOARDS), (east.beside(1469, 1499, 17.2).coords, 'panel=Panel:7d6f62 high=2.4 post=Concrete:6d655b step=2.6 wide=0.16 tall=2.45 green=a04a38'), (east.beside(1166, 1236, 26).coords, 'hedge=3f5a34:2.5')):
        line = LineString(points).difference(road.open.union(road.asphalt.buffer(1.0)))
        for part in getattr(line, 'geoms', [line]):
            if part.length > 2:
                scene.fence(fence, part, style)
    m = scene.model('Graffiti')
    for s0, s1, colour in ((4, 9.5, 'ffffff'), (11, 15, 'e8c8f0'), (18, 24, 'ffffff'), (30, 34, 'd8f0d0')):
        (ax, az), (bx, bz) = (exit_wall.interpolate(s).coords[0] for s in (s0, s1))
        n = math.dist((ax, az), (bx, bz))
        ox, oz = (bz - az) / n * 0.12, -(bx - ax) / n * 0.12          # on the side of the road
        ya, yb = scene.land.height(ax, az), scene.land.height(bx, bz)
        m.paint('Graffiti', colour)
        m.towards([(ax + ox, ya + 0.02, az + oz), (bx + ox, yb + 0.02, bz + oz), (bx + ox, yb + 1.05, bz + oz), (ax + ox, ya + 1.05, az + oz)], (ox, 0, oz), [(0, 1), (1, 1), (1, 0), (0, 0)])
    # Printed sheets on the fence of the yards and on the lawn of the petrol station: metres along the road, off its axis, size, foot, colours.
    m = scene.model('Banners')
    for s, off, wide, high, foot, sheet, band, turn in (
            (383, 15.2, 5.2, 1.3, 0.35, 'f1f2f0', '1f2a6b', 90), (390.5, 15.2, 5.6, 1.5, 0.3, 'e9efe6', '3f8f4c', 90), (398, 15.2, 4.6, 1.3, 0.35, 'f0f0ee', '8a8f93', 90), (406, 15.2, 4.8, 1.3, 0.35, 'eceff2', 'b23a34', 90),
            (998, 11.5, 4.2, 1.7, 0.6, 'f2f3f0', '2f7d4a', 30), (988, 25, 4.6, 1.6, 0.6, 'eef0ec', '2f7d4a', 25), (983, 27, 4.6, 1.6, 0.6, 'f2f2f2', '7a4a3a', 25)):
        x, z, ux, uz = east.at(s, off)
        m.place(x, scene.land.height(x, z) + foot, z, math.atan2(-ux, -uz) + math.radians(turn))
        for side in (1, -1):
            m.paint('Plain', sheet)
            m.towards([(-wide / 2, 0, 0.03 * side), (wide / 2, 0, 0.03 * side), (wide / 2, high, 0.03 * side), (-wide / 2, high, 0.03 * side)], (0, 0, side))
            m.paint('Plain', band)
            m.towards([(-wide * 0.42, high * 0.3, 0.05 * side), (wide * 0.12, high * 0.3, 0.05 * side), (wide * 0.12, high * 0.62, 0.05 * side), (-wide * 0.42, high * 0.62, 0.05 * side)], (0, 0, side))
            m.towards([(wide * 0.2, high * 0.12, 0.05 * side), (wide * 0.44, high * 0.12, 0.05 * side), (wide * 0.44, high * 0.88, 0.05 * side), (wide * 0.2, high * 0.88, 0.05 * side)], (0, 0, side))
        m.paint('Plain', '8f9496')
        for u in (-wide / 2, wide / 2):
            m.box(u - 0.04, -foot - 0.2, -0.03, u + 0.04, high, 0.03, 'du')
    m.place()
    m = scene.model('Petrol station')
    c, s = math.cos(math.radians(-58)), math.sin(math.radians(-58))
    roof = Polygon([(-685 + u * c - v * s, -854 + u * s + v * c) for u, v in ((-13.5, -4.6), (13.5, -4.6), (13.5, 4.6), (-13.5, 4.6))])
    canopy(m, scene.land, roof, 5.0, 'f2f4f2', '1f7a4a', [(-685 + u * c, -854 + u * s) for u in (-8.5, 0, 8.5)])
    scene.taken.add(roof)
    # The price sign of the station, the pole sign of the restaurant and the tower of the hotel.
    for x, z, picture, wide, y0, y1, pole in ((*east.at(993, 17)[:2], 'Pylon', 2.0, 0.3, 12.0, 'd5dad8'), (-533.2, -921.7, 'Tower', 2.0, 3.0, 18.0, '322824')):
        m.place(x, scene.land.height(x, z), z, 0.35)
        for turn in (0, 1):
            m.place(x, scene.land.height(x, z), z, -1.2 + turn * math.pi)
            m.paint(picture)
            m.pane((-wide / 2, y0, 0.26), (wide / 2, y0, 0.26), (wide / 2, y1, 0.26), (-wide / 2, y1, 0.26))
        m.paint('Plain', pole)
        m.box(-wide / 2, 0.0 if picture == 'Tower' else y0, -0.25, wide / 2, y1, 0.25, 'dfb')
        m.box(-0.35, -0.3, -0.12, 0.35, y0, 0.12, 'du')
        if scene.walls.free(Point(x, z)):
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
    road.gantry(east, 904, [('SignEast', 1.4, 3.6, 2.7)], near=-0.6, far=7.4, arm=True)
    road.gantry(east, 1106, [('SignTown', 1.6, 3.6, 2.6)], near=-0.4, far=7.6, arm=True)
    road.signs(('sign_town', west, 884, 9.0), ('sign_lanes', west, 1010, 7.4), ('sign_warning', west, 1556, 7.6), ('sign_lanes', west, 1562, 8.4), ('sign_lanes', west, 1990, 7.6), ('sign_yield', west, 1852, 7.0),
               ('sign_east@1.4', east, 392, 9.8), ('sign_warning', east, 532, 8.0), ('sign_lanes', east, 538, 8.6), ('sign_lanes', east, 916, 9.4), ('sign_road', east, 1504, 10.5), ('sign_speed', east, 1880, 7.2),
               ('billboard', west, 1392, 14.5, 12), ('billboard_mast', west, 1782, 17, 10), ('billboard', east, 930, 17, -14), ('billboard', east, 1494, 19, -14))
    road.outer_lamps(west, (1290, 1800))
    road.outer_lamps(east, (330, 760))
    rng = random.Random('cieszynska')
    for x, z, yaw, kind, tint in ((*east.at(1084, 30)[:2], 0.12, 'container', 'cc4a2c'), (*east.at(1076, 34)[:2], 1.75, 'container', 'd8622c'), (*east.at(1090, 27)[:2], 0.6, 'digger', 'e0672c'), (*east.at(1096, 25)[:2], 2.4, 'digger', 'd8582a'), (*east.at(1108, 27)[:2], 1.2, 'digger', 'e0672c'), (*east.at(1101, 24.5)[:2], 0.3, 'lift', 'd8582a'),
                                  (*east.at(1080, 25)[:2], 1.7, 'digger', 'e0672c'), (-1458, -722, 0.3, 'container', '2f58b0'), (-1405, -632, 1.5, 'trailer', 'ffffff'), (-1462, -600, 0.2, 'container', '3f6fa0'), (-1455, -600, 0.2, 'container', '8a3a32'), (-1366, -626, 1.5, 'trailer', 'ffffff'),
                                  (-1228, -710, 1.8, 'container', '2f5f8f'), (-1217, -706, 1.8, 'container', '2f5f8f'), (-1290, -688, 0.1, 'trailer', 'ffffff'), (-1040, -737, 1.4, 'trailer', 'ffffff'), (-1064, -733, 1.4, 'trailer', 'ffffff'),
                                  (-1020, -882, 0.7, 'trailer', 'ffffff'), (-1027, -876, 0.7, 'trailer', 'ffffff'), (-655, -832, 1.5, 'trailer', 'ffffff'), (-668, -885, 1.4, 'container', 'c8722f')):
        shape = Point(x, z).buffer(3)
        if not scene.land.on_road.intersects(shape) and not scene.land.keep_clear.intersects(shape):
            scene.put(kind, x, z, yaw, 1.0, tint)
            scene.taken.add(shape)
    for spots, ux, uz in (([(-735, -850 - k * 2.8) for k in range(8)], 1, 0.1), ([(-724, -851 - k * 2.8) for k in range(7)], 1, 0.1), ([(-656 + k * 2.8, -866) for k in range(5)], 0.05, 1), ([(-372 + k * 3.0, -1036.5) for k in range(6)], 0, 1),
                          ([(-278 + k * 3.1, -1033) for k in range(5)], 0, 1), ([east.at(1481 + k * 5.5, 10.5)[:2] for k in range(3)], 0.75, 0.6), ([east.at(1703 + k * 3.0, 21)[:2] for k in range(12)], 0.1, 1), ([west.at(632 + k * 3.0, 22.4)[:2] for k in range(16)], 0.1, 1), ([(-600 + k * 3.0, -927) for k in range(8)], 0.1, 1), ([(-1530 + k * 3.0, -690 - k * 0.6) for k in range(6)], 0.2, 1), ([east.at(372 + k * 3.2, 22)[:2] for k in range(6)], 0.2, 1)):
        for x, z in spots:
            if rng.random() < 0.6:
                road.stand(x, z, ux, uz, rng)
    for x, z in ((-567.7, -933.3), (-569.8, -933.0), (-571.9, -932.6)):          # at the gate of the machine rental
        scene.put('flag', x, z, 0.3, 1.0, 'e0622c')
    scene.put('shelter', -349.0, -1021.6, math.pi)


def markings(road, west, east):
    """Arrows and hatched ground where lanes leave the main road."""
    road.arrows(west, 2.2, (1022, 'r'), (1318, 'r'), (1350, 'r'), (1628, 'r'), (1690, 's'))
    road.arrows(west, -2.2, (1022, 's'), (1318, 's'), (1628, 's'), (1690, 's'))
    road.hatch(Polygon([west.at(s, off)[:2] for s, off in ((1818, 5.6), (1845, 5.6), (1845, 8.6))]), west.at(1818, 5.6)[:2], west.at(1845, 7.1)[:2])
    for street, s0, s1, side_road, wide in ((west, 1402, 1440, ((-1057.0, -809.7), (-1082.0, -816.0)), 2.4), (east, 1755, 1794, ((50.7, -951.6), (76.0, -936.2), (91.6, -921.2)), 2.6)):
        # Between the main road and the lane that leaves it, up to where grass begins.
        lane = LineString(side_road)
        gore = street.strip(s0, s1, 4.7, 16).difference(lane.buffer(wide)).difference(Polygon([*side_road, *[street.at(s, 30)[:2] for s in (s1 + 30, s0 - 30)]]).buffer(0))
        gore = max(shapely.get_parts(gore), key=lambda g: g.area)
        road.scene.pave(road.model('islands', 'ground'), gore.difference(road.asphalt.buffer(-0.1)), ROAD, 0.05)
        end = gore.intersection(street.strip(s1 - 2, s1 + 1, 4, 20)).centroid
        tip = max(gore.exterior.coords, key=lambda p: math.dist(p, (end.x, end.y)))
        road.hatch(gore, tip, (end.x, end.y))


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
    # The stairs at the south end leave the deck sideways, because ul. Skrajna ends right behind it.
    for x, z0, x1, z1 in ((-1.5, 0, -1.5, n - 2.9), (1.5, 0, 1.5, n), (-1.5, n, 1.5, n)):
        m.pane((x, 0.06, z0), (x1, 0.06, z1), (x1, 1.16, z1), (x, 1.16, z0), max(abs(x1 - x), z1 - z0) / 1.2)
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
    m.place()
    scene.fences.boxes += legs
    stairs(scene, m, *a, -ux, -uz, top)
    _, _, ex, ez = road.back.at(road.back.locate(*b)[0])
    stairs(scene, m, b[0] - ux * 1.45 - ex * 1.5, b[1] - uz * 1.45 - ez * 1.5, -ex, -ez, top)


def plants(scene, road, west, east):
    woods = unary_union([Polygon(a['pts']).buffer(0) for a in scene.land.osm['areas'] if a['shape'] == 'poly' and a['cls'] in ('forest', 'wood', 'scrub') and len(a['pts']) > 2])
    silver, autumn = ['b8cc9c', 'a8c088', 'c4d0a0', '94b870'], ['94c06c', 'b8c868', 'd8c468', '80b060', 'e0b858', 'a4c870']
    # Westbound, on the north side.
    road.edge_of_wood(west, 0, 205, 7.8, back=2)
    road.row(west, 205, 300, 12, 'birch oak@0.75 oak@0.8 birch@1.1', 10, 1.0, 1.5)
    road.row(west, 208, 300, 19, 'oak maple birch', 9, 1.0, 1.5)
    road.edge_of_wood(west, 296, 398, 9.5, size=0.95, tints=silver + silver + autumn, low=0.95)
    road.edge_of_wood(west, 446, 508, 10, size=0.85, low=0.9)
    road.row(west, 524, 712, 9.0, 'column', 7.2, 1.12, 0.3, gap=0.5)          # between the road and ul. Dzieńdziela
    road.trees(*((f'clump@{size}', *west.at(s, off)[:2]) for s, off, size in ((727, 9.6, 0.72), (731, 11.4, 0.66), (724, 12.6, 0.6), (764, 12.5, 0.42))), *((kind, *west.at(s, off)[:2]) for kind, s, off in (('young@1.1', 752, 11), ('fruit', 772, 12), ('birch@0.8', 785, 12), ('fruit@0.8', 800, 13))))
    for s in (828, 846, 871, 893):
        road.trees(('bush@1.3', *west.at(s, 12 + s % 5)[:2]))
    road.edge_of_wood(west, 905, 1008, 11.2, size=1.0, low=0)
    road.trees(*((kind, *west.at(s, off)[:2]) for kind, s, off in (('ash@0.9', 1034, 13), ('birch@0.9', 1046, 14), ('maple@0.8', 1062, 13), ('maple@0.7', 1090, 15), ('young', 1130, 13), ('young', 1158, 14))))
    road.trees(('willow@0.95', *west.at(1378, 13)[:2]), ('birch@1.1', *west.at(1450, 22)[:2]), ('gold@0.8', *west.at(1496, 24)[:2]))
    for s in np.arange(1511, 1606, 1.45):          # junipers in front of the hall
        road.trees((f'ball@{1.1 + (s * 7 % 5) * 0.08:.2f}', *west.at(s, (16.2 if s < 1562 else 12.2) + s * 3 % 2 * 0.4)[:2]))
    road.row(west, 1535, 1612, 15.5, 'rust@0.6 rust@0.5 young', 11, 1.0, 1.0)
    road.trees(*((kind, *west.at(s, off)[:2]) for kind, s, off in (('birch@1.1', 1622.5, 12.6), ('birch@1.2', 1615.5, 11.6), ('birch@1.25', 1605, 11.4), ('rust@0.5', 1642, 13), ('gold@0.35', 1613, 15), ('rust@0.45', 1657, 12), ('rust@0.4', 1682, 11))))
    road.trees(*((kind, *west.at(s, off)[:2]) for kind, s, off in (('gold@0.85', 1724, 14.6), ('birch@1.15', 1718.5, 12.4), ('birch@1.25', 1714, 11.2), ('birch@1.2', 1709, 13), ('birch@1.15', 1704, 11), ('rust@0.6', 1733, 13), ('fir@0.8', 1770, 11), ('fir@0.7', 1777, 9.5), ('fir@0.9', 1786, 12), ('cone', 1794, 9.5))))
    road.edge_of_wood(west, 1996, 2030, 9.5, back=2, low=1.0)
    # Eastbound, on the south side: a field of maize, then the forest.
    corn = scene.model('Maize')
    for k in range(11):
        corn.paint('Corn', ('7f9c4a', '6f8e42', '90a856')[k % 3])
        for piece in pieces(scene.land, LineString([east.at(s, 9.6 + k * 1.7)[:2] for s in (-10 + k * 0.7, 20, 50 + k * 0.4)])):
            strip(corn, piece, -0.05, 2.35 + 0.12 * math.sin(k * 2.1), shades=[0.6, 0.6, 1.1, 1.1])
    road.trees(('ash@1.1', *east.at(6, 13)[:2]), ('gold@0.8', *east.at(52, 20)[:2]))
    road.edge_of_wood(east, 58, 278, 8.8, size=1.12, back=2, low=0.85)
    road.trees(*((kind, *east.at(s, off)[:2]) for kind, s, off in (('ash@1.15', 283, 14), ('gold@0.45', 296, 12), ('birch@1.1', 309, 13), ('young', 303, 14), ('bush', 291, 11.5), ('young@0.8', 318, 13), ('gold@0.4', 326, 12), ('clump@0.8', 345, 15), ('clump@0.7', 351, 16))))
    road.edge_of_wood(east, 494, 575, 11.6, every=4.0, size=0.85, tints=autumn, low=1.0)
    road.row(east, 590, 690, 46, 'grove', 10, 0.8)
    road.edge_of_wood(east, 700, 778, 25, size=0.85, tints=silver + autumn, low=0.6)
    road.row(east, 800, 960, 52, 'grove clump', 12, 0.8)
    for s in np.arange(1006, 1052, 1.5):          # the hedge of the petrol station
        road.trees((f'thuja@{0.62 + (s * 3 % 4) * 0.03:.2f}', *east.at(s, 21)[:2]))
    road.row(east, 1050, 1078, 27, 'birch@1.2 birch@1.1 acacia', 5.5, 1.0, 1.4)
    road.trees(('birch@1.15', -556.5, -929.0), ('birch@1.2', -553.8, -926.0), ('birch', -558.0, -924.6), ('birch@1.1', -573.5, -917.0), ('birch', -590.0, -900.5), ('birch@1.1', -584.0, -899.5), ('willow@0.9', -574.0, -896.5))
    road.row(east, 1158, 1258, 12.8, 'maple@1.2 ash@1.2 maple@1.1', 9.5, 1.0, 1.2)
    road.row(east, 1160, 1262, 19.5, 'maple@1.1 ash@1.15 oak', 8.5, 1.0, 1.2)
    road.row(east, 1164, 1250, 16.5, 'ball shrub ball@1.2 bush', 5, 1.0, 1.0)
    road.edge_of_wood(east, 1262, 1376, 9.4, every=2.9, size=0.5, low=1.0, back=0, hem=HEM + ['8cb458', '7ca84c'])
    road.edge_of_wood(east, 1264, 1376, 13.4, every=3.4, size=0.6, low=0, back=0)
    for off in (9.8, 11.4, 13.0, 14.6):
        for s in np.arange(1379 + off * 0.2, 1464, 1.7):
            scene.put('reeds', *east.at(s, off + math.sin(s * 2.3) * 0.7)[:2], s * 1.7, 1.2, ('d8c08a', 'ccb47c', 'e0cc98')[int(s) % 3], 1.15)
    road.edge_of_wood(east, 1386, 1474, 19, every=4.0, size=0.55, low=0.3, back=0)
    road.trees(*((kind, *east.at(s, off)[:2]) for kind, s, off in (('clump@1.15', 1512, 11.4), ('spruce@0.95', 1517, 15), ('clump@1.1', 1508, 17.5), ('clump@0.9', 1520, 9.8), ('fir@1.3', 1504, 21), ('clump@1.15', 1525, 12.5), ('clump@1.1', 1500, 24.5), ('clump@0.95', 1532, 12),
                                                                          ('maple@0.9', 1536, 16), ('clump@0.8', 1539, 10.5), ('fir@1.1', 1546, 14), ('clump@0.9', 1546, 10.5), ('clump@0.9', 1553, 11))))
    road.trees(*((kind, *east.at(s, off)[:2]) for kind, s, off in (('ash@1.45', 1684, 10.6), ('maple@1.45', 1673.5, 13.4), ('ash@1.2', 1700, 12), ('maple@1.1', 1722, 11), ('clump@0.8', 1737, 10.5), ('clump@0.9', 1744, 12))))
    road.trees(('gold@1.1', *east.at(1795, 9.5)[:2]), ('maple', *east.at(1803, 9.5)[:2]), ('clump@0.8', *east.at(1810, 10)[:2]))
    road.edge_of_wood(east, 1846, 1966, 9.0, size=1.1, back=2, low=0.8)
    road.edge_of_wood(east, 1966, 2068, 8.6, every=3.0, size=0.62, tints=['6ea45c', '7cb464', '80b46a', '78aa60'], low=0.9, back=0)
    road.edge_of_wood(east, 1970, 2066, 12.4, every=3.8, size=0.75, tints=['6ea45c', '7cb464', '80b46a', '78aa60'], low=0, back=0)
    road.row(east, 1985, 2060, 19, 'maple ash maple@1.1', 9.5, 1.05)
    road.trees(*(('birch@1.2', x, z) for x, z in ((367.5, -983.0), (371.0, -987.0), (374.0, -991.0), (377.0, -995.2), (382.5, -983.0), (386.0, -988.5), (389.5, -994.0), (384.5, -979.5), (391.0, -986.5), (394.0, -991.0))))
    road.row(east, 2090, 2140, 16.5, 'birch@1.15', 4.2, 1.0, 1.4)
    # The game's road ends here, the real one goes on through the forest.
    for x in np.arange(-1740, -1664, 7.5):
        for z in np.arange(-712, -586, 8.0):
            scene.plant('grove', x + math.sin(z) * 2.5, z + math.sin(x * 1.7) * 2.5, 1.05, 1.0, None, 1.15, spacing=0.3)
    road.wood(woods, 'oak*4 maple*4 ash*3 birch*2 gold acacia*2', brush=0, near=9, seed='woods')
    # What stands on the lawns around ul. Dzieńdziela, the station and the hotel.
    road.trees(('willow@1.15', -545, -981), *((f'thuja@{1.7 + 0.1 * (k % 3)}', -340 + k * 1.3, -1036.5) for k in range(8)), ('spruce', -300, -1040), ('fruit', -305, -1046), ('birch', -215, -1034), ('fruit', -200, -1040), ('fruit@1.2', -190, -1046),
               ('maple', -600, -905), ('ball', -748, -893), ('shrub', -745, -896), ('ball', -738, -895), ('ash', -770, -872), ('maple', -782, -862))
    for s0, s1, street, near, far, every, tints in ((500, 905, west, 1.4, 7.5, 1.3, None), (205, 440, west, 1.4, 6.5, 1.6, None), (585, 700, east, 1.8, 22, 0.55, None), (486, 585, east, 2.0, 6.5, 1.5, None), (1662, 1760, east, 1.8, 9.0, 0.9, None),
                                                    (0, 480, east, 0.9, 3.6, 2.6, ('9cc05c', '8cb850', 'a8c868')), (1070, 1140, east, 1.2, 4.6, 1.2, ('8cb850', '9cc05c', 'b4b868')), (1284, 1480, east, 0.9, 4.4, 2.2, ('9cc05c', 'a8c868', 'b8b870')),
                                                    (0, 205, west, 1.3, 2.4, 3.0, None), (1846, 2140, east, 1.2, 3.2, 3.0, ('9cc05c', 'a8c868'))):
        road.tufts(street, s0, s1, near, far, every, ('grass', 'grass', 'reeds') if far > 5 and not tints else ('grass',), tints or ('cdb878', 'b9b068', '9aa85a', 'd8c48c'))
