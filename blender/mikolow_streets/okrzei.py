"""ul. Okrzei: brick tenements by the old town, blocks of flats in the middle, houses in gardens in the east.

Colours, fences and paving were noted down in Street View (September 2026); outlines come from OpenStreetMap.
"""
import random

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring, unary_union

from houses import dots, lettering, patch
from land import Street
from quarter import Quarter, typical

BRICK_ARCHED = 'panel=PicketsArch:3f2e27 high=1.35 post=Brick:c0573d step=2.6 wide=0.4 tall=1.5 cap=c8784f base=Brick:c0573d low=0.4'
VIOLET_BRICK = 'panel=Pickets:5a4034 high=1.3 post=Brick:6b4a42 step=2.6 wide=0.4 tall=1.45 cap=4e3630 base=Brick:6b4a42 low=0.45'
CLARET_WAVES = 'panel=PicketsArch:7a3b2e high=1.3 post=Plain:5e3026 step=2.4 base=Concrete:aeaba2 low=0.2'
DARK_BARS_BRICK = 'panel=Bars:2a2c2e high=1.35 post=Brick:a4553f step=2.7 wide=0.4 tall=1.48 cap=7e4634 base=Brick:a4553f low=0.4'
GREEN_ORNATE = 'panel=BarsOrnate:2c4a3a high=1.45 post=Plain:263f32 step=2.4 base=Concrete:b3b0a7 low=0.25 hedge=6e5a3a:1.5'
CONCRETE_PICKETS = 'panel=Pickets:4a352a high=1.3 post=Concrete:b5b2a9 step=2.6 wide=0.13 base=Concrete:b5b2a9 low=0.2'
GREEN_MESH = 'panel=Mesh:3e6b4c high=1.35 post=Plain:8d9394 step=2.5 base=Concrete:b3b0a7 low=0.2'
STONE_CURLS = 'panel=BarsOrnate:24272a high=1.35 post=SplitStone:a39b8b step=3.0 wide=0.42 tall=1.45 cap=8c877c base=SplitStone:a39b8b low=0.45'
PINK_STONE_CURLS = 'panel=BarsOrnate:1f2226 high=1.4 post=SplitStone:b8a49a step=2.8 wide=0.42 tall=1.5 cap=9a8a80 base=SplitStone:b8a49a low=0.4'
STONE_BOARDS = 'panel=Boards:6b4634 high=1.6 post=Plain:553628 step=2.4 base=SplitStone:a59c8c low=0.5'
STONE_SLATS = 'panel=Slats:3b4046 high=1.4 post=SplitStone:6f7274 step=2.7 wide=0.44 tall=1.5 cap=55585a base=SplitStone:6f7274 low=0.35'
BLOCK_SLATS = 'panel=Slats:33383d high=1.5 post=SplitStone:9b9d9c step=2.8 wide=0.46 tall=1.6 cap=7d807f base=Concrete:b0aea7 low=0.25'
GREEN_PICKETS = 'panel=Pickets:2f8f66 high=1.3 post=Plain:e6e6e0 step=2.4 green=5b7a34 base=Concrete:b3b0a7 low=0.2'
GREEN_LATTICE = 'panel=Lattice:3f8f5a high=1.35 post=Plain:377d4f step=2.2 base=Concrete:aeaba2 low=0.2'
WAVY_BARS = 'panel=BarsOrnate:5e4030 high=1.4 post=Plain:4e3426 step=2.4 base=Concrete:a7a49b low=0.5'
RUSTY_MESH = 'panel=Mesh:7a5a44 high=1.3 post=Plain:6a4a38 step=2.5'
PALISADE = 'panel=BarsSpear:1b1d20 high=1.35 post=Plain:1b1d20 step=2.4 base=Plaster:cdc6b6 low=0.4'
BLOCK_PICKETS = 'panel=PicketsArch:4a3a34 high=1.65 post=SplitStone:cfc9ba step=2.6 wide=0.42 tall=1.75 cap=aaa496 base=SplitStone:cfc9ba low=0.45'
OPENWORK = 'panel=Openwork:d5d2c8 high=1.4 post=Concrete:d8d5cb step=2.6 wide=0.3 tall=1.5 cap=c4c1b7 base=Concrete:cfccc2 low=0.2'
GREY_WELDED = 'panel=Mesh:aeb2b2 high=1.25 post=Plain:9da1a1 step=2.5 base=Concrete:b0ada5 low=0.2'

SETTS, YARD = 'Setts:a9a69f', 'Pavers:a09b91'
OLD_WALLS = dict(storey=3.3, fence='none', sides='none', drive='none', path='none', lawn=YARD, plants='', chimneys=2, canopy=None, plinth=0.45)
BLOCK = dict(floors=4, storey=2.75, win='W', edge='6d6f6e', over=0.08, plinth=0.7, chimneys=3, chimney='Plaster:bdb9af', fence='none', sides='none', drive='none', path='none', canopy='7d8385', reach=7,
             plants='shrub*3 bush*2 fruit birch', door='steel')
COTTAGE = dict(floors=1.5, wall='Brick:9a5a48', roof='gable', pitch=42, roof_look='RoofTile:6e4238', win='W', front='wdw', side='ww', plants='fruit*3 bush*3 shrub*2')

LOOKS = {
    # The western part, near the market square
    'd7ad2031': {**OLD_WALLS, 'name': 'Okrzei 15', 'floors': 2, 'storey': 3.1, 'wall': 'e9e1dc', 'ground_floor': 'Brick:e6e2da', 'win': 'B', 'roof': 'skirt', 'roof_look': 'RoofTile:4a3730', 'skirt_height': 1.7, 'front': 'wdw/wWw',
                 'side': 'w.w/w.w', 'chimneys': 1},
    '2007b585': {**OLD_WALLS, 'name': 'Okrzei 17', 'floors': 2, 'storey': 3.1, 'wall': 'e9e1dc', 'ground_floor': 'Brick:e6e2da', 'win': 'B', 'roof': 'skirt', 'roof_look': 'RoofTile:4a3730', 'skirt_height': 1.7, 'front': 'hDh/www',
                 'side': 'ww/ww', 'chimneys': 1},
    '6cf38a2f': {**OLD_WALLS, 'name': 'Okrzei 21', 'floors': 1.5, 'storey': 2.9, 'wall': 'eceae2', 'roof': 'gable', 'pitch': 44, 'roof_look': 'RoofTile:4a423e', 'win': 'W', 'front': 'wdw', 'side': 'ww', 'chimneys': 1, 'lawn': None,
                 'plants': 'bush*2 shrub*3 fruit', 'fence': 'hedge=54703a:1.2'},
    'ff2e4d30': {**OLD_WALLS, 'name': 'Okrzei 23', 'floors': 1.5, 'storey': 2.9, 'wall': 'e9e6dc', 'roof': 'gable', 'pitch': 44, 'roof_look': 'RoofTile:4a423e', 'win': 'W', 'front': 'wdw', 'side': 'ww', 'chimneys': 1, 'lawn': None,
                 'plants': 'thuja@1.5*2 shrub*3', 'fence': 'hedge=54703a:1.2'},
    '4d6f2636': {**OLD_WALLS, 'name': 'Okrzei 25', 'floors': 3, 'wall': 'Brick:a4553d', 'ground_floor': 'Concrete:e6dcc0', 'win': 'B', 'roof': 'gable', 'pitch': 30, 'roof_look': 'RoofTile:6a4a40', 'heads': 'Brick:7e3e2e',
                 'front': 'adaa/aaaa/aaaa', 'side': 'a.a/a.a/a.a', 'back': 'aa/aa/aa', 'over': 0.3},
    '1ca1fa0f': {**OLD_WALLS, 'name': 'Old church of St Adalbert', 'floors': 1, 'storey': 6.5, 'wall': 'eae7de', 'roof': 'gable', 'pitch': 52, 'roof_look': 'RoofTile:4e463f', 'win': 'B', 'front': 'a.a.a.a', 'back': 'a.a.a.a', 'side': 'a.a',
                 'window_width': {'a': 1.5}, 'over': 0.5, 'chimneys': 0, 'lawn': None, 'plants': 'oak*2 maple*3 ash*2 bush*4', 'fence': 'panel=SplitStone:a59d8e high=1.5 base=SplitStone:a59d8e low=0.3', 'gates': False},
    '437c9577': dict(name='Okrzei gatehouse', floors=1, storey=2.8, wall='e4d6a8', win='B', front='w', side='', edge='5a4a40', chimneys=0, plot=False),
    '8b3f90ea': {**OLD_WALLS, 'name': 'Okrzei 29', 'floors': 3, 'storey': 3.2, 'wall': 'eceae7', 'win': 'A', 'edge': '3a3c3e', 'over': 0.12, 'stripes': ('9a9da0', 5.0, 21), 'striped': ('front',), 'bands': [(-0.02, 0.9, 'Brick:8a5a48')],
                 'front': 'hHhDh/fafaf/fafaf', 'side': 'w.w.w/w.w.w/w.w.w', 'back': 'wwww/wwww/wwww', 'rail_look': 'Railing:26282a', 'chimneys': 2, 'row': 'thuja:1.2:0.9'},
    '2cb883e1': dict(name='Okrzei 31', floors=3, storey=3.2, wall='93a2c6', win='W', edge='6f7680', over=0.1, plinth=0.6, bands=[(0.7, 2.45, 'e6e9ee'), (3.9, 5.65, 'e6e9ee'), (7.1, 8.85, 'e6e9ee')], sill='d9dce2',
                     front='WW.WWDDWW.WWW/WW.WWWWWW.WWW/WW.WWWWWW.WWW', back='WWWWWWWWWWWW/WWWWWWWWWWWW/WWWWWWWWWWWW', side='W.W/W.W/W.W', chimneys=2, fence='none', sides='none', drive='none', path='Pavers:a29d94', reach=12,
                     plants='oak*2 shrub*4 bush*2', canopy='6f7f9f', canopy_depth=1.8),
    '443211e4': dict(name='Okrzei 31 annex', floors=1.6, storey=3.4, wall='c1cbe0', win='W', edge='7f8896', over=0.1, front='W.W.d', side='W.W', back='W.W', chimneys=0, plinth=0.4,
                     extras=[dots('front', ['e8b23c', 'd8574a', '5fa86a', '4a7fc0', 'e88aa6', 'f0f0ea']), dots('right', ['e8b23c', 'd8574a', '5fa86a', '4a7fc0'])], fence='none', sides='none', drive='none', reach=7, plants='shrub*2 ball*2'),
    'aa34071a': dict(name='Okrzei flower kiosk', floors=1, storey=2.6, wall='Boards:5a3c28', roof='gable', pitch=32, roof_look='RoofTile:7c3a36', win='B', front='Hh', side='', back='', plinth=0.15, chimneys=0, plot=False, canopy=None, over=0.6,
                     extras=[lettering('front', 'KWIATY', 0.5, 2.0, 2.2)]),
    'e9201dea': dict(name='Okrzei 14a', floors=2, storey=3.2, wall='Pebble:a8a294', win='A', edge='4a4846', over=0.1, plinth=0.5, front='W.WDW.W/W.WWW.W', side='W.W.W/W.W.W', back='WWWWW/WWWWW', chimneys=1, fence=PALISADE, sides='none', drive='none',
                     path='Pavers:a39e94', reach=16, plants='cone*3 ball*4 shrub*5 spruce birch'),
    '6dbba05e': {**OLD_WALLS, 'name': 'Okrzei 14', 'floors': 3, 'wall': 'Brick:a5523c', 'ground_floor': 'e9e2d2', 'roof': 'gable', 'pitch': 32, 'roof_look': 'RoofTile:6e4438', 'win': 'W', 'heads': 'Brick:7a3a2c',
                 'front': 'hHhdh/aaaaa/aaaaa', 'side': 'a.a/a.a/a.a', 'back': 'aadaa/aaaaa/aaaaa', 'over': 0.35, 'extras': [lettering('front', 'SKLEP', 0.3, 2.75, 2.8)]},
    '5ef04d2c': {**OLD_WALLS, 'name': 'Okrzei 16', 'floors': 2.6, 'wall': 'Brick:8e4836', 'bands': [(3.0, 3.3, 'Brick:cfa464'), (6.3, 6.6, 'Brick:cfa464')], 'win': 'B', 'roof': 'gable', 'pitch': 36, 'roof_look': 'RoofTile:4f3f3a',
                 'heads': 'Brick:cfa464', 'front': 'aadaa/aaaaa', 'side': 'aaaa/aaaa', 'back': 'aaa/aaa', 'over': 0.35},
    'bb405fd4': {**OLD_WALLS, 'name': 'Okrzei 16 rear', 'floors': 2, 'wall': '8a4442', 'roof': 'mono', 'pitch': 9, 'roof_look': 'RoofSheet:4a4442', 'win': 'W', 'front': 'dw/ww', 'side': 'w/w', 'chimneys': 1},
    '087ee1a9': {**OLD_WALLS, 'name': 'Okrzei 18', 'floors': 2.6, 'wall': 'Brick:8e4838', 'ground_floor': 'Concrete:ddd3bc', 'win': 'W', 'roof': 'gable', 'pitch': 34, 'roof_look': 'RoofTile:5a4038', 'heads': 'e0d6c0', 'front': 'hHhHh/aaaaa',
                 'side': 'a.a/a.a', 'back': 'aaa/aaa', 'over': 0.35, 'extras': [lettering('front', 'BARBER', 0.3, 2.75, 2.8), lettering('front', 'TATTOO', 0.72, 2.75, 2.8)]},
    '9f9254ed': {**OLD_WALLS, 'name': 'Okrzei 20', 'floors': 2.5, 'storey': 3.7, 'wall': 'Brick:a9573f', 'win': 'B', 'roof': 'gable', 'pitch': 33, 'roof_look': 'RoofTile:5e4238', 'corners': 'Concrete:d9cfb8', 'heads': 'd9cfb8',
                 'front': 'aHaaDa/aaaaaa', 'side': 'a.a/a.a', 'back': 'aaaa/aaaa', 'over': 0.35, 'extras': [lettering('front', 'APTEKA', 0.25, 3.15, 3.4)]},
    'a7bb2032': {**OLD_WALLS, 'name': 'Okrzei rear hall', 'floors': 1, 'storey': 4.0, 'wall': 'c9c1b0', 'front': 'S.G.S.S', 'back': 'SSSS', 'side': 'S', 'roof': 'mono', 'pitch': 5, 'roof_look': 'Felt:63615f', 'garage': '6a5a4c', 'chimneys': 0},
    'd48a7eef': {**OLD_WALLS, 'name': 'Okrzei rear house', 'floors': 1, 'storey': 3.4, 'wall': 'Brick:9c6a52', 'front': 'wdww', 'back': 'www', 'side': 'w', 'roof': 'gable', 'pitch': 28, 'roof_look': 'RoofTile:6a4236', 'chimneys': 1},
    '2edbf6f7': dict(name='Presbytery', floors=2, storey=3.2, wall='e9dfc6', roof='hip', pitch=30, roof_look='RoofTile:7a4a3c', win='W', front='wwwdwww/wwwwwww', side='w.w.w/w.w.w', back='wwwwwww/wwwwwww', trim='f0ece0', chimneys=3, over=0.5,
                     fence='panel=BarsSpear:26282a high=1.4 post=Plaster:e6dcc2 step=3 wide=0.4 tall=1.55 cap=b9ae98 base=Plaster:e6dcc2 low=0.5', plants='maple oak spruce*2 fruit*3 bush*4 roses*4', reach=16),
    '49e4c1c8': {**OLD_WALLS, 'name': 'Wyszyńskiego 1', 'floors': 2.6, 'wall': 'Brick:9c513c', 'plinth': 0.8, 'plinth_look': 'Concrete:5a5c5e', 'win': 'W', 'roof': 'gable', 'pitch': 34, 'roof_look': 'RoofTile:5e4238', 'heads': 'd9cfb8',
                 'front': 'aaDaa/aaaaa', 'side': 'a.a.a/a.a.a', 'back': 'aaa/aaa', 'over': 0.35},
    '5f98def3': dict(name='Wyszyńskiego 3', floors=2, storey=3.0, wall='ebdfc4', roof='gable', pitch=36, roof_look='RoofTile:6e4838', win='W', front='wHw/www', side='ww/ww', back='wdw/www', plants='shrub*3 roses*2 thuja*2', fence='none', sides='none',
                     extras=[lettering('front', 'APTEKA', 0.5, 2.6, 2.8)]),
    'c2afad49': dict(name='Wyszyńskiego 5', floors=2.5, storey=3.0, wall='d6d1c6', left_wall='77747f', right_wall='77747f', back_wall='77747f', roof='gable', pitch=40, roof_look='RoofTile:5a463e', win='W', front='wwdw/wwww', side='', back='',
                     plants='shrub*3 bush*2 fruit', fence=BLOCK_PICKETS),
    'f7585063': dict(name='Wyszyńskiego 7', floors=2, wall='eeebe4', ground_floor='Brick:a5614a', roof='gable', pitch=38, roof_look='RoofTile:6a4238', win='B', front='wdw/www', side='ww/ww', plants='fruit*2 thuja*3 shrub*3', fence=BLOCK_PICKETS),
    '6a763c4b': dict(name='Wyszyńskiego 9', floors=2, wall='e3d9c2', roof='hip', pitch=28, roof_look='RoofTile:6a4238', win='W', front='wdw/www', side='ww/ww', plants='fruit*3 thuja*2 shrub*3', fence=BLOCK_PICKETS),
    'edf3db6e': dict(name='Wyszyńskiego garages', floors=1, storey=2.6, wall='c9c2b2', front='g.g.g.g', side='', back='', edge='5a4a40', plinth=0.05, chimneys=0, plot=False, canopy=None, garage='6a4a38'),
    'b2d1d002': dict(name='Okrzei 28', floors=2, wall='ece5d4', roof='hip', pitch=27, roof_look='RoofTile:7a4638', win='W', front='wdw/wbw', side='w.w/w.w', back='www/www', fence=BRICK_ARCHED, plants='tall_thuja@1.3*4 roses*3 shrub*4 fruit*2 spruce',
                     drive='Pavers:a39e94', chimneys=2),
    '43273f54': dict(name='Okrzei 32', floors=3, storey=2.9, wall='eeebe4', roof='gable', pitch=34, roof_look='RoofTile:5e4438', win='W', front='wwdww/wbwbw/wwwww', side='.w./.w./.w.', back='wwww/wwww/wwww', fence=VIOLET_BRICK, drive='Pavers:a5796a',
                     path='Pavers:a29d94', plants='shrub*4 bush*2 fruit*2 thuja*2', chimneys=2),
    '6a65a976': {**OLD_WALLS, 'name': 'Okrzei 33', 'floors': 3.4, 'storey': 3.2, 'wall': 'Plaster:8d8576', 'ground_floor': '3d4657', 'win': 'W', 'roof': 'gable', 'pitch': 30, 'roof_look': 'RoofTile:544a46', 'trim': 'e9e7e1', 'front': 'hHhd/wwww/wwww',
                 'side': 'w.w/w.w/w.w', 'back': 'www/www/www', 'over': 0.35, 'extras': [lettering('front', 'MARKET', 0.35, 2.7, 3.0)]},
    'bd21cf1c': {**OLD_WALLS, 'name': 'Podleska 1', 'floors': 3, 'storey': 3.2, 'wall': 'Brick:a0583f', 'win': 'W', 'edge': '4a4442', 'over': 0.25, 'front': 'hHhdh/wbwbw/wbwbw', 'side': 'w.w/w.w/w.w', 'back': 'www/www/www',
                 'rail_look': 'Railing:26282a', 'heads': 'Brick:7e4634'},
    # Between Podleska and the blocks of os. Kochanowskiego
    'ef108ff4': dict(name='Okrzei 35', floors=3, storey=2.7, wall='f0eade', win='B', front='gdw/bww/bww', side='w.w/w.w/w.w', back='www/www/www', edge='4a3a30', over=0.15, rail_look='Boards:6a4632', garage='6a4636', fence=CLARET_WAVES,
                     drive='Pavers:9d988e', plants='willow@0.7 spruce@1.1 shrub*4 bush*2'),
    'ee93e819': dict(name='Okrzei 37', floors=2.5, wall='f0f0ee', win='B', front='wdwwdw/wwbbww', side='w.w/w.w', back='wwww/wwww', edge='4a3a30', over=0.7, soffit='5a4636', extras=[patch('front', 'Plaster:a99f8c', 0.5, 1.0), patch('left', 'Plaster:a99f8c', 0, 1)],
                     rail_look='Boards:6a4632', fence=DARK_BARS_BRICK, drive='Pavers:9d988e', plants='spruce@1.2 fruit*2 shrub*4 bush*2', chimneys=2),
    'bdb3dfc5': dict(name='Okrzei 40', floors=2, wall='eeebe4', roof='gable', pitch=34, roof_look='RoofTile:44403e', win='W', front='wdwbw/wwwww', side='w.w/w.w', back='wwww/wwww', fence=GREEN_ORNATE, drive='Pavers:a5796a', plants='bush@1.8*2 roses*3 fruit*3 shrub*3',
                     chimneys=2),
    '08a9b41e': dict(name='Okrzei 39', floors=1.6, wall='eeebe4', win='W', front='wdw', side='ww', back='www', edge='4a4440', over=0.15, fence=CONCRETE_PICKETS, drive='Setts:b3aea2', plants='tall_thuja@1.9 shrub*3 bush*2 fruit*2'),
    'dbabaac1': dict(name='Okrzei 39 rear', floors=2, wall='e6e2d8', win='W', front='ww/ww', side='w/w', edge='4a4440', chimneys=1, plot=False),
    'd6e3a38f': dict(name='Okrzei 39 garage', floors=1, storey=2.5, wall='d9d2c2', roof='gable', pitch=28, roof_look='RoofTile:7a4638', front='g', side='', back='', garage='6a4a38', chimneys=0, plot=False, plinth=0.05, canopy=None),
    '5421deea': dict(name='Okrzei 36', floors=1, storey=3.0, wall='Brick:a0644e', roof='mono', pitch=8, roof_look='Felt:63615f', front='gdw', side='', back='n', garage='5a3c2c', garage_boards=True, chimneys=0, plot=False, canopy=None),
    'd28c740f': {**COTTAGE, 'name': 'Okrzei 42', 'fence': 'panel=Pickets:7d7264 high=1.2 post=Concrete:a9a69d step=2.6 wide=0.12'},
    'd5a7a88c': {**COTTAGE, 'name': 'Okrzei 44', 'wall': 'Plaster:c9bfa8', 'roof_look': 'RoofTile:5e463c', 'fence': 'panel=Pickets:7d7264 high=1.2 post=Concrete:a9a69d step=2.6 wide=0.12'},
    '00632257': dict(name='Okrzei 46', floors=2, wall='Brick:9a5a45', win='W', front='wdw/www', side='w.w/w.w', back='ww/ww', edge='5a4a40', over=0.2, fence=GREEN_MESH, plants='flowers*5 roses*3 fir spruce shrub*3 fruit*2', drive='Pavers:9d988e'),
    '7b5c1fff': {**BLOCK, 'name': 'Os. Kochanowskiego 6', 'wall': 'e9e7e0', 'front': 'wwdwwwdwwwdww/wwzwwwzwwwzww/wwzwwwzwwwzww/wwzwwwzwwwzww', 'back': 'wwwwwwwwwwww/wwwwwwwwwwww/wwwwwwwwwwww/wwwwwwwwwwww', 'left': 'b.b/b.b/b.b/b.b',
                 'right': 'b.b/b.b/b.b/b.b', 'rail_look': 'Panel:58b083'},
    'c2210c89': {**BLOCK, 'name': 'Os. Kochanowskiego 6a', 'wall': 'e4e1d8', 'front': 'wwdwwwdwwdw/wwzwwwzwwzw/wwzwwwzwwzw/wwzwwwzwwzw', 'back': 'wwwwwwwwww/wwwwwwwwww/wwwwwwwwww/wwwwwwwwww', 'side': 'w.w/w.w/w.w/w.w', 'rail_look': 'Panel:58b083'},
    'b8a005b1': {**BLOCK, 'name': 'Os. Kochanowskiego 8', 'wall': 'eadfa4', 'stripes': ('d9a878', 2.6, 9), 'striped': ('front',), 'front': 'wdwwwdwwwdw/wzwwwzwwwzw/wzwwwzwwwzw/wzwwwzwwwzw', 'back': 'wwbwwbwwbww/wwbwwbwwbww/wwbwwbwwbww/wwbwwbwwbww',
                 'side': '.w./.w./.w./.w.', 'rail_look': 'Panel:58b083'},
    '03677a98': {**BLOCK, 'name': 'Os. Kochanowskiego 8a', 'wall': 'e9e4cf', 'stripes': ('d9a878', 2.6, 9), 'striped': ('front',), 'front': 'wdwwwdwwwdw/wzwwwzwwwzw/wzwwwzwwwzw/wzwwwzwwwzw', 'back': 'wwbwwbwwbww/wwbwwbwwbww/wwbwwbwwbww/wwbwwbwwbww',
                 'side': '.w./.w./.w./.w.', 'rail_look': 'Panel:58b083'},
    '05d6b358': {**BLOCK, 'name': 'Os. Kochanowskiego 14', 'wall': 'Panel:d8d6ce', 'plinth_look': 'Brick:9a5442', 'plinth': 1.0, 'front': 'wbdwbwdbw/wbzwbwzbw/wbzwbwzbw/wbzwbwzbw', 'back': 'wwbwwbww/wwbwwbww/wwbwwbww/wwbwwbww', 'side': 'w.w/w.w/w.w/w.w',
                 'rail_look': 'Panel:eceae4'},
    'ee51093b': {**BLOCK, 'name': 'Os. Kochanowskiego 14b', 'floors': 5, 'wall': 'Panel:d8d6ce', 'plinth_look': 'Brick:9a5442', 'plinth': 1.0, 'front': 'wbdwbw/wbzwbw/wbzwbw/wbzwbw/wbzwbw', 'back': 'wwbwww/wwbwww/wwbwww/wwbwww/wwbwww', 'side': 'w.w/w.w/w.w/w.w/w.w',
                 'rail_look': 'Panel:eceae4'},
    '07419e7c': {**BLOCK, 'name': 'Os. Kochanowskiego 14c', 'wall': 'Panel:d3d1c9', 'plinth_look': 'Brick:9a5442', 'plinth': 1.0, 'front': 'wbdwbw/wbzwbw/wbzwbw/wbzwbw', 'back': 'wwbwww/wwbwww/wwbwww/wwbwww', 'side': '.w/.w/.w/.w', 'rail_look': 'Panel:eceae4'},
    'ae47e0e9': {**BLOCK, 'name': 'Os. Kochanowskiego 14d', 'floors': 3, 'wall': 'Panel:d8d6ce', 'plinth_look': 'Brick:9a5442', 'plinth': 1.0, 'front': 'wbdwbw/wbzwbw/wbzwbw', 'back': 'wwbwww/wwbwww/wwbwww', 'side': 'w.w/w.w/w.w', 'rail_look': 'Panel:eceae4'},
    'c496c5a4': {**BLOCK, 'name': 'Os. Kochanowskiego 12', 'wall': 'e9e4d2', 'front': 'wbdwbwbdwbwbdwbw/wbzwbwbzwbwbzwbw/wbzwbwbzwbwbzwbw/wbzwbwbzwbwbzwbw', 'back': 'wwwwwwwwwwwwww/wwwwwwwwwwwwww/wwwwwwwwwwwwww/wwwwwwwwwwwwww', 'side': '.w./.w./.w./.w.',
                 'rail_look': 'Panel:58b083'},
    '6ab54819': {**BLOCK, 'name': 'Os. Kochanowskiego 12a', 'wall': 'e9e4d2', 'front': 'wbdwbwbdwbw/wbzwbwbzwbw/wbzwbwbzwbw/wbzwbwbzwbw', 'back': 'wwwwwwwwww/wwwwwwwwww/wwwwwwwwww/wwwwwwwwww', 'side': '.w./.w./.w./.w.', 'rail_look': 'Panel:58b083'},
    'd136d3d5': dict(name='Okrzei 48', floors=3, wall='Plaster:cbc6ba', win='B', front='wdw/wbw/www', side='w.w/w.w/w.w', back='www/www/www', edge='5a524a', over=0.15, canopy='3a3c3e', rail_look='Railing:4a4d50', fence=OPENWORK, sides='none', drive='Pavers:a79a90',
                     plants='spruce@1.3*3 pine@1.1*2 tall_thuja@1.6*2 shrub*3 bush*2', chimneys=2),
    '0344e520': dict(name='Okrzei 52', floors=3, storey=3.0, wall='Plaster:cbc6ba', win='B', front='wwdww/wwbww/wwwww', side='w.w/w.w/w.w', back='wwwww/wwwww/wwwww', edge='5a524a', over=0.15, canopy='3a3c3e', canopy_depth=1.7, posts='3a3c3e', rail_look='Railing:4a4d50',
                     fence='none', drive='none', plants='shrub*2 bush*2', chimneys=3, yard='Pavers:b3a598'),
    'df5852cf': dict(name='Okrzei 48A', floors=1, storey=4.4, wall='c9c4b8', front='S.G.S', side='S.S', back='S.S', edge='6d7375', over=0.1, garage='7d8082', garage_wide=True, chimneys=0, plot=False, roof_look='Felt:6f7070', canopy=None,
                     extras=[lettering('left', 'WARSZTAT', 0.5, 3.2, 3.6)]),
    '502f420f': dict(name='Okrzei 58', floors=3, storey=2.7, wall='Brick:92594a', win='W', front='wdw/wbw/www', side='w.w/w.w/w.w', back='www/www/www', edge='4a403a', over=0.15, fence=RUSTY_MESH, drive='Pavers:a5796a', plants='shrub*4 fruit*2 bush', chimneys=1),
    '5972a242': dict(name='Okrzei 60', floors=3, storey=2.7, wall='Plaster:a9a79b', win='W', front='wdw/wbw/www', side='w.w/w.w/w.w', back='www/www/www', edge='5a5754', over=0.15, fence=RUSTY_MESH, drive='Pavers:a5796a', plants='shrub*4 roses*2 fruit*2', chimneys=1),
    '3874f49e': dict(name='Okrzei 62', floors=3, storey=2.7, wall='Brick:9c614e', win='W', front='wdw/wbw/www', side='w.w/w.w/w.w', back='www/www/www', edge='4a403a', over=0.15, fence=RUSTY_MESH, drive='Pavers:a5796a', plants='shrub*4 fruit*2 bush', chimneys=1),
    'b9ecc7b2': dict(name='Okrzei 64', floors=2, wall='Pebble:b7ab95', win='W', roof='hip', pitch=14, roof_look='RoofSheet:5a463a', soffit='6a5040', over=1.0, front='gdw/wbw', side='w.w/w.w', back='www/www', garage='6a4636', fence=STONE_SLATS, drive='Pavers:9d988e',
                     plants='ball*3 shrub*3 spruce fruit*2', edge='4a382e'),
    '5ea61f4a': dict(name='Okrzei 47', floors=2, wall='f1f0ec', win='W', front='wdww/wbbw', side='w.w/w.w', back='wwww/wwww', edge='5a5a58', over=0.1, rail_look='RailingOrnate:eceae4', fence=STONE_CURLS + ' hedge=a5a03c:1.2', drive='Pavers:a39e94', plants='ball*4 roses*3 shrub*3 fruit*2'),
    '5c44f77c': dict(name='Okrzei 49', floors=2, wall='e6e0d0', win='B', front='wdww/wwbw', side='w.w/w.w', back='wwww/wwww', edge='4a3a30', over=0.3, fence=STONE_BOARDS, drive='Pavers:a39e94', plants='tall_thuja@1.6*4 pine*3 shrub*2 bush*2'),
    # The branch to the south and the eastern part
    'bae5bf97': dict(name='Okrzei 66', floors=2, wall='Brick:b98d7a', win='W', front='wdw/wbw', side='w.w/w.w', back='www/www', edge='5a4032', over=0.3, fence=GREEN_PICKETS, drive='Pavers:9d988e', plants='willow fruit*3 bush*3 shrub*3', face=270),
    '36f82f58': dict(name='Okrzei 66 garage', floors=1, storey=2.5, wall='2f7f5c', front='g', side='', back='', garage='6a4a38', edge='4a3a30', face=270, plinth=0.03, chimneys=0, plot=False, canopy=None),
    '4fc27220': dict(name='Okrzei 66 garage south', floors=1, storey=2.5, wall='2f7f5c', front='g', side='', back='', garage='6a4a38', edge='4a3a30', face=270, plinth=0.03, chimneys=0, plot=False, canopy=None),
    '3b024753': dict(name='Okrzei 64A', floors=1.6, wall='f0f0ee', roof='gable', pitch=38, roof_look='RoofTile:3f4245', win='A', front='wdwg', side='ww', back='wbw', roof_back='k.k', garage='44484c', edge='3a3d40', soffit='e2e2de', fence=BLOCK_SLATS, drive='Pavers:93938f',
                     plants='young*2 ball*3 thuja*4', door='dark', face=90),
    '21ab': {},
    '9f2829d2': dict(name='Okrzei 70', floors=2, wall='Pebble:9d9b93', win='W', trim='e6e4de', front='wdw/www', side='w.w/w.w', edge='3a302a', over=0.2, fence=GREY_WELDED, plants='bush*4 shrub*6 fruit*2', drive='Pavers:9d988e', face=270),
    '0d62defa': dict(name='Okrzei 70 annex', floors=2, wall='9aa4b0', win='W', front='w/w', side='w/w', edge='3a302a', chimneys=0, plot=False),
    '857be8fa': dict(name='Okrzei 70 porch', floors=1, storey=2.7, wall='9aa4b0', win='W', front='ww', side='', edge='3a302a', chimneys=0, plot=False),
    'e84355cc': dict(name='Okrzei 70 garage', floors=1, storey=2.5, wall='b5b1a6', front='g', side='', back='', garage='7d8082', edge='3a302a', face=270, plinth=0.03, chimneys=0, plot=False, canopy=None),
    '9fcb15f4': dict(name='Okrzei 61', floors=1, storey=3.3, wall='efe4d2', roof='gable', pitch=26, roof_look='RoofTile:3f6b4e', win='B', front='wDwww', side='w.w', back='wwww', roof_front='kk.kk', edge='4a5a48', soffit='6a4a36', plinth=0.25, canopy='RoofTile:3f6b4e',
                     canopy_depth=2.4, posts='6a4632', chimneys=1, fence='none', sides='none', drive='none', yard=SETTS, plants='ball*4 flowers*4', over=0.7, gutter='3f5a46'),
    'b6e94ef3': dict(name='Okrzei 61 west wing', floors=1, storey=3.0, wall='e9decc', roof='skirt', roof_look='RoofTile:3f6b4e', skirt_height=1.1, win='B', front='ww', side='w', chimneys=0, plot=False),
    'c5200f5b': dict(name='Okrzei 61 east wing', floors=1, storey=2.8, wall='e9decc', win='B', front='w', side='', edge='3f6b4e', chimneys=0, plot=False),
    '4f4dd5e9': dict(name='Okrzei 72', floors=2, wall='Brick:84523f', win='W', front='wwdw/wwww', side='w.w/w.w', roof='hip', pitch=24, roof_look='RoofTile:5e4238', fence=GREEN_LATTICE, plants='birch spruce maple fruit*2 bush*4', drive='Pavers:9d988e', chimneys=2),
    '059e71a7': dict(name='Okrzei 72 shed', floors=1, storey=2.8, wall='Brick:8e5a46', roof='mono', pitch=8, roof_look='Felt:5f5d5a', front='d', side='n', back='', chimneys=0, plot=False, canopy=None),
    'af673d39': dict(name='Okrzei 72 garages', floors=1, storey=2.8, wall='Brick:8e5a46', front='gg', side='', back='', garage='5a4032', garage_boards=True, edge='4a3a30', chimneys=0, plot=False, canopy=None, plinth=0.05),
    '1c21': {},
    '33a70f8c': dict(name='Okrzei 65', floors=2, wall='f1eee4', win='B', front='wdw/wbw', side='w.w/w.w', back='www/www', edge='4a4440', over=0.12, plinth_look='Concrete:8f8f8c', fence=PINK_STONE_CURLS, drive='Pavers:a39e94', plants='ball*3 roses*3 cone*2 fruit*3'),
    'a8ba1848': dict(name='Okrzei 65 porch', floors=1, storey=2.9, wall='e9dfc6', win='B', front='W', side='w', edge='4a4440', chimneys=0, plot=False),
    'fdae0fef': dict(name='Okrzei 74', floors=1.6, wall='Pebble:aaa292', win='W', front='wdw', side='ww', back='ww', edge='4a4440', over=0.2, fence='panel=Pickets:5a3c2c high=1.25 post=Brick:a4553f step=2.7 wide=0.4 tall=1.4 cap=7e4634 base=Concrete:aeaba2 low=0.3 gate=BarsOrnate:1f2226',
                     plants='fruit*3 bush*3 roses*2', drive='Pavers:9d988e'),
    '451a3c18': dict(name='Okrzei 74 annex', floors=1, storey=2.7, wall='Pebble:aaa292', win='W', front='', side='w', back='w', edge='4a4440', chimneys=0, plot=False),
    '199cc9a6': dict(name='Okrzei 76', floors=2, wall='a4ae6e', trim='eee8c4', win='W', front='wwdw/wwbw', side='w.w/w.w', back='www/www', edge='eee8c4', over=0.15, rail_look='Panel:eee8c4', fence='panel=Pickets:6a4a36 high=1.25 post=Concrete:b5b2a9 step=2.6 wide=0.13 base=Concrete:b0ada5 low=0.25',
                     plants='fruit*3 roses*4 shrub*3 spruce', drive='Pavers:9d988e'),
    '5c2e94d2': dict(name='Okrzei 78', floors=2, wall='e8dcbc', win='B', front='wdw/wbw', side='w.w/w.w', back='ww/ww', edge='4a3a30', over=0.15, fence=WAVY_BARS, plants='tall_thuja@1.7*3 spruce shrub*3 roses*2', drive='Pavers:9d988e'),
    '2a4132f6': dict(name='Okrzei 69', floors=2, wall='cdbfa4', win='B', front='wdw/wbw', side='w.w/w.w', back='ww/ww', edge='4a3a30', over=0.2, canopy='RoofTile:7a4638', fence=PINK_STONE_CURLS + ' hedge=a5a03c:1.3', plants='ball*6 cone*3 roses*2 fruit*2', drive='Pavers:a39e94'),
}
LOOKS = {key: look for key, look in LOOKS.items() if look}


def look_of(source, poly, rng):
    """Stair towers and balcony stacks of the blocks are mapped as small buildings of their own."""
    if (source.get('floors') or 0) >= 4 and poly.area < 22:
        green = rng.random() < 0.6
        return dict(floors=4, storey=2.75, wall='6db892' if green else 'e4e0d4', win='W', front='w/w/w/w', side='', back='', edge='6d6f6e', over=0.05, plinth=0.3, chimneys=0, hatch=False, plot=False, canopy=None)
    if (source.get('floors') or 0) >= 4:
        n = max(4, round((poly.area / 12) / 2.6))
        row = ('wwzw' * 9)[:n]
        return {**BLOCK, 'wall': rng.choice(['e4e0d4', 'e9e4cf', 'dcdcd6']), 'front': '/'.join([row.replace('z', 'd')] + [row] * 3), 'back': '/'.join(['w' * n] * 4), 'side': '.w./.w./.w./.w.', 'rail_look': 'Panel:58b083'}
    if source['id'].startswith('21ab'):
        return dict(name='Okrzei 64C', floors=2, storey=3.0, wall='eceae6', win='A', front='wwDww/fwfwf', side='wwww/wfwf', back='wwwww/wwwww', edge='3a3d40', over=0.1, plinth=0.3, rail_look='Railing:2a2c2e', chimneys=2, fence=BLOCK_SLATS, plants='young*4 thuja*6 ball*3',
                    drive='Pavers:93938f', door='dark')
    if source['id'].startswith('1c21'):
        return dict(name='Okrzei 63', floors=2, wall='f1f0ea', win='B', front='wdw/wbw', side='w.w/w.w', back='www/www', edge='4a4440', over=0.12, plinth_look='Concrete:8f8f8c', fence=PINK_STONE_CURLS, plants='fruit*4 roses*3 ball*3 birch', drive='Pavers:a39e94')
    return typical(source, poly, rng)


def build(scene):
    west = Street('Okrzei', [(205.5, 11.7), (277.7, 41.0), (339.2, 55.1), (395.2, 69.1), (443.1, 89.2)])
    middle = Street('Okrzei middle', [(443.1, 89.2), (494.7, 128.8), (571.0, 163.7), (574.4, 165.1), (598.6, 175.0), (633.2, 181.4), (746.5, 173.4)])
    eastern = Street('Okrzei east', [(746.5, 173.4), (768.7, 173.8), (871.4, 190.9), (907.4, 202.4)])
    branch = Street('Okrzei south', [(746.5, 173.4), (746.6, 176.7), (747.6, 252.1), (748.4, 309.2)])
    streets = [west, middle, eastern, branch]
    limits = Polygon([(205, -34), (440, -34), (470, 30), (560, 60), (760, 80), (930, 120), (926, 214), (899, 206), (868.5, 197), (864.5, 222), (752.5, 226), (752.5, 279), (772, 279), (772, 326), (690, 330), (690, 262), (560, 236), (470, 196),
                      (430, 150), (396, 124), (352, 90), (345, 122), (300, 122), (300, 98), (205, 84)])
    area = unary_union([s.line.buffer(r) for s, r in ((west, 72), (middle, 72), (eastern, 58), (branch, 46))]).intersection(limits)

    forecourts = [
        (west.strip(163, 219, -9.6, -6.3), 'Asphalt:8d8c88'), (Polygon([(374, 32), (391, 40), (384, 63), (366, 59)]), 'Pavers:a29d94'), (substring(west.line, 0, 172).buffer(14, cap_style='flat'), SETTS),
        (middle.strip(178, 204, -9.8, -5.5), 'Slabs:aaa79e'), (middle.strip(208, 246, -9.8, -5.5), 'Slabs:a5a299'), (middle.strip(156, 172, 5.5, 8.5), 'Pavers:b3a598'),
        (eastern.strip(42, 68, -10, -4.6), SETTS), (branch.strip(50, 60, -10, -5.6), 'Pavers:a5796a'), (branch.strip(119, 137, -9, 9), 'Gravel:aba79d'),
    ]
    lanes = [
        ([(664, 180), (672.5, 208), (671, 232), (664, 251), (650, 268)], 3.4, 'Gravel:b0aca1'), ([(660.5, 181), (668, 208)], 1.8, 'Pavers:c9bfa6'), ([(636, 178), (640, 166), (628, 152), (639, 118)], 1.8, 'Pavers:a49f95'),
        ([(691, 173), (693, 158), (664, 151), (648, 168)], 1.8, 'Pavers:a49f95'), ([(398, 74), (383, 104)], 1.8, 'Pavers:a49f95'),
    ]
    quarter = Quarter(scene, 'Okrzei', streets, LOOKS, area=area, lanes=lanes, forecourts=forecourts, verge=1.3)
    quarter.raise_houses(look_of)
    quarter.lay_out(defaults=lambda h: 'none', reach=20)
    quarter.edge_strips(scene.model('Okrzei verges', 'ground'), [(middle.strip(0, 330, 0, 7), 'Pavers:a19c92')])
    quarter.kerbs()

    # Cast-iron lamps with flower baskets in the old town, plain ones further out.
    quarter.lamps('lamp_iron', west, (8, 36, 64, 92, 120, 148, 176, 204, 232), -6.6)
    quarter.lamps('lamp_iron', west, (22, 50, 78, 106, 162, 190, 218, 246), 6.6)
    quarter.lamps('lamp_arm', middle, (24, 58, 92, 126, 160, 194, 228, 262, 296, 322), -6.0)
    quarter.lamps('lamp_arm', branch, (30, 64, 98), -6.0)
    quarter.lamps('lamp_arm', eastern, (34, 66, 98, 130), -4.9)
    quarter.poles(('pole_concrete', 'pole_wood'), middle, (14, 48, 82, 116, 150, 186, 220, 254, 288, 318), 6.0)
    for house, pole in (('43273f54', 0), ('ee93e819', 1), ('bdb3dfc5', 2), ('08a9b41e', 2), ('00632257', 3), ('d136d3d5', 4), ('0344e520', 5), ('502f420f', 7), ('5ea61f4a', 8), ('b9ecc7b2', 9)):
        quarter.drop(house, pole)
    quarter.poles('pole_wood', branch, (14, 48, 82, 114), 5.9)
    for house, pole in (('3b024753', 1), ('bae5bf97', 1), ('9f2829d2', 2)):
        quarter.drop(house, pole)
    quarter.poles(('pole_a', 'pole_wood'), eastern, (12, 46, 80, 114, 148), 4.95)
    for house, pole in (('4f4dd5e9', 0), ('fdae0fef', 2), ('199cc9a6', 2), ('5c2e94d2', 3), ('33a70f8c', 3)):
        quarter.drop(house, pole)

    # Rails at the corners, the openwork wall, the slab bays in front of the blocks and what stands beside the street.
    m = scene.model('Okrzei rails and walls')
    for street, s0, s1, off in ((west, 128, 136.5, 6.55), (west, 146, 156, 6.55), (west, 236, 247, -6.55), (middle, 3, 13, -5.9)):
        scene.fence(m, street.beside(s0, s1, off), 'panel=Tubes:e2b52c high=1.05 post=Plain:2a2a28 step=1.5 wide=0.07')
    for street, s0, s1, off, style in ((middle, 122, 131, 6.4, OPENWORK), (middle, 14, 44, 6.2, BRICK_ARCHED), (middle, 188, 206, 6.4, 'panel=Mesh:4c6a52 high=1.2 post=Plain:4c6a52 step=2.5 hedge=5b7a34:1.35'),
                                       (branch, 84, 114, 6.4, 'panel=Mesh:3e6b4c high=1.4 post=Plain:3e6b4c step=2.5 green=4f7034'), (branch, 100, 118, -6.4, 'panel=Mesh:3e6b4c high=1.4 post=Plain:3e6b4c step=2.5'),
                                       (middle, 122, 138, -6.6, 'panel=Panel:b5b3ab high=1.6 post=Concrete:a9a79f step=2.2 wide=0.14'), (eastern, 24, 38, -5.2, 'panel=Mesh:4c6a52 high=1.2 post=Plain:4c6a52 step=2.5 hedge=6e7a3a:1.8')):
        line = street.beside(s0, s1, off)
        if scene.taken.free(line, 0.1):
            scene.fence(m, line, style)
    quarter.bays(west, 163, 219, -9.5, -6.4, wide=5.4, fill=0.0, line='dcdcd8')
    rng = random.Random('okrzei')
    for s in (167, 172.5, 184, 189, 201, 212):
        x, z, ux, uz = west.at(s, -7.9)
        quarter.stand(x, z, ux, uz, rng)
    quarter.bays(middle, 178, 204, -9.7, -5.6, fill=0.6, line='8d8a82')
    quarter.bays(middle, 208, 246, -9.7, -5.6, fill=0.55, line='8d8a82')
    for street, s, off, across in ((middle, 160, 7.2, 0), (middle, 166, 7.2, 0), (middle, 171.5, 7.2, 0), (middle, 60, -5.2, 0), (middle, 66, -5.2, 0), (eastern, 47, -7.4, 1), (eastern, 53, -7.4, 1), (eastern, 61, -7.4, 1), (branch, 56, -7.8, 1), (eastern, 88, 5.6, 0)):
        x, z, ux, uz = street.at(s, off)
        quarter.stand(x, z, *((-uz, ux) if across else (ux, uz)), rng)
    for x, z in ((371, 50), (375, 41), (381, 55), (385, 46)):
        quarter.stand(x, z, 0.94, 0.34, rng)
    for street, s, off, name, turn, tint in ((middle, 176, -5.6, 'sign_parking', 1.57, 'ffffff'), (west, 160, -6.4, 'sign_parking', -1.57, 'ffffff'), (west, 226, 6.5, 'sign_crossing', -1.57, 'ffffff'), (middle, 222, 6.9, 'clothes_bin', 3.14, 'eceae4'),
                                             (middle, 214, 6.9, 'bench', 3.14, 'ffffff'), (west, 141, -8.2, 'bench', 0, 'ffffff'), (west, 58, -9.0, 'bench', 0.3, 'ffffff')):
        x, z, *_ = street.at(s, off)
        scene.put(name, x, z, turn, 1.0, tint)

    quarter.crossing(west, 213, 4.2)
    quarter.crossing(west, 22, 4.2, None)
    quarter.crossing(middle, 150, 3.5, None)
    # Trees: the churchyard, the car park of the clinic, the lawns between the blocks, the allotments in the south.
    quarter.trees(('oak', 237, -8), ('maple@1.1', 246, 4), ('ash', 272, 2), ('maple', 283, -6), ('oak@0.9', 240, 28), ('thuja@1.8', 241, 14), ('thuja@1.8', 262, 14), ('column@1.4', 284, 42), ('column@1.4', 306, 46), ('ball', 300, 43), ('ball', 312, 45), ('ball', 324, 48),
                  ('oak@1.1', 379, 66), ('oak', 397, 62), ('oak@0.9', 384, 22), ('maple', 368, 24), ('birch', 397, 50), ('spruce', 430, 62), ('thuja@1.6', 372, 78), ('thuja@1.6', 378, 80), ('thuja@1.7', 384, 82), ('thuja@1.6', 390, 85), ('fruit', 425, 100), ('spruce@1.1', 421, 96),
                  ('pine', 560, 160), ('willow@0.9', 520, 150), ('spruce@0.9', 470, 120), ('fruit', 460, 125), ('fruit', 477, 136), ('birch', 545, 140),
                  ('pine@1.1', 622, 160), ('pine', 631, 162), ('birch@1.1', 620, 148), ('birch', 646, 162), ('pine@1.1', 655, 158), ('birch@1.1', 668, 157), ('pine', 676, 162), ('birch', 686, 164), ('pine', 697, 150), ('maple', 648, 118), ('birch', 634, 108), ('ash', 662, 126),
                  ('maple@1.1', 700, 136), ('acacia', 720, 138), ('birch', 588, 148), ('maple', 584, 158), ('acacia@1.1', 590, 120), ('birch', 554, 110), ('oak', 548, 124), ('fruit', 700, 214), ('fruit@1.1', 712, 230), ('fruit', 724, 218), ('fruit', 735, 254), ('fruit@1.1', 722, 268),
                  ('fruit', 738, 276), ('fruit@1.1', 734, 290), ('fruit', 719, 283), ('birch', 757, 298), ('thicket@1.3', 758, 306), ('thicket@1.2', 740, 304), ('ash@1.1', 744, 317), ('willow', 755, 240), ('fruit', 758, 186), ('spruce@1.1', 766, 184), ('birch@1.1', 784, 186), ('ash@1.2', 787, 200),
                  ('fruit', 808, 206), ('fruit@1.1', 828, 184), ('fruit', 846, 192), ('birch', 832, 150), ('spruce', 842, 156), ('fruit', 852, 170), ('pine', 878, 172), ('maple', 890, 176), ('fruit', 896, 186), ('spruce@1.2', 904, 192), ('fruit', 912, 194), ('thicket', 916, 204))
    for k in range(6):          # red-leaved maples along the path to the allotments
        x, z = 657.5 + k * 1.35, 186 + k * 4.6
        scene.plant('maple', x, z, 0.55, 0.3, tint='b8584a', spacing=0.2)
    for k in range(4):          # wheeled bins in front of the tenement
        x, z, *_ = middle.at(168 + k * 0.75, 8.9)
        scene.put('bin', x, z, 3.0, 1.0, ['4c5a44', '3f6a4c', '6a5a3a', '4a4d50'][k])
