"""ul. Okrzei: brick tenements by the old town, blocks of flats in the middle, houses in gardens in the east.

Colours, fences and paving were noted down in Street View (September 2026); outlines come from OpenStreetMap.
"""
import math
import random

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from fences import bar, pieces
from houses import awning, bay, dots, ivy, lettering, panes, patch, round_balconies, section, side_fins, side_steps, windows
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
PALISADE = 'panel=BarsSpear:1b1d20 high=1.75 post=Plain:1b1d20 step=2.4 base=Plaster:cdc6b6 low=0.5'
BLOCK_PICKETS = 'panel=PicketsArch:4a3a34 high=1.65 post=SplitStone:cfc9ba step=2.6 wide=0.42 tall=1.75 cap=aaa496 base=SplitStone:cfc9ba low=0.45'
OPENWORK = 'panel=Openwork:d5d2c8 high=1.4 post=Concrete:d8d5cb step=2.6 wide=0.3 tall=1.5 cap=c4c1b7 base=Concrete:cfccc2 low=0.2'
GREEN_BARS_STONE = 'panel=Bars:2c4a3a high=1.5 post=Plain:2c4a3a step=2.4 base=SplitStone:a39b8b low=0.4 gate=BarsOrnate:24332b'
WORN_PICKETS = 'panel=Pickets:857767 high=1.25 post=Brick:a4553f step=3.4 wide=0.45 tall=1.5 cap=7e4634 base=Concrete:aeaba2 low=0.15'
BLACK_CURLS = 'panel=Bars:1f2124 high=1.5 post=Plain:1f2124 step=2.4 base=Brick:9a6352 low=0.35 gate=BarsOrnate:1f2124'
CLARET_BOARDS = 'panel=Boards:6e3a2e high=1.45 post=Plain:5a3026 step=2.4 base=Concrete:aeaba2 low=0.25 hedge=4a6a34:1.9:0.12'
BROWN_PICKETS = 'panel=Pickets:5a4034 high=1.4 post=Plain:4a3428 step=2.5 base=Concrete:aeaba2 low=0.2'
DARK_PICKETS = 'panel=Pickets:3c4044 high=1.45 post=Plain:33373b step=2.5 base=Plaster:e4e2da low=0.35'
GREEN_STEEL = 'panel=Mesh:3f9a6b high=1.45 post=Plain:3f9a6b step=2.6 gate=Bars:2f8f66 wide=0.12'
GREY_WELDED = 'panel=Mesh:aeb2b2 high=1.25 post=Plain:9da1a1 step=2.5 base=Concrete:b0ada5 low=0.2'

SETTS, YARD = 'Setts:a9a69f', 'Pavers:a09b91'
OLD_WALLS = dict(storey=3.3, fence='none', sides='none', drive='none', path='none', lawn=YARD, plants='', chimneys=2, canopy=None, plinth=0.45, door_low=True)
BLOCK = dict(floors=4, storey=2.75, win='W', edge='6d6f6e', over=0.08, plinth=0.7, chimneys=3, chimney='Plaster:bdb9af', fence='none', sides='none', drive='none', path='none', canopy='7d8385', reach=7,
             plants='shrub*3 bush*2 fruit birch', door='steel')
COTTAGE = dict(floors=1.5, wall='Brick:9a5a48', roof='gable', pitch=42, roof_look='RoofTile:6e4238', win='W', front='wdw', side='ww', plants='fruit*3 bush*3 shrub*2')

LOOKS = {
    # The western part, near the market square
    'd7ad2031': dict(OLD_WALLS, name='Okrzei 15', floors=2, storey=3.0, wall='d9d0c5', left_wall='eae7e0', win='B', roof='skirt', roof_look='RoofTile:5a4238', skirt_height=1.5, front='wDw/www', left='.w..w.d./w.w.w.w.', right='w.w/w.w', back='ww/ww', chimneys=1,
                     extras=[awning('front', 0, 1, 'RoofTile:5a4238', 2.75, 0.6)]),
    '2007b585': dict(OLD_WALLS, name='Okrzei 17', floors=2, storey=3.0, wall='d9d0c5', win='B', roof='skirt', roof_look='RoofTile:5a4238', skirt_height=1.5, front='hD/ww', side='ww/ww', chimneys=1),
    '4d6f2636': dict(OLD_WALLS, name='Okrzei 25', floors=3, wall='Brick:a4553d', ground_floor='Concrete:e6dcc0', left_wall='e0d4a8', win='B', roof='gable', pitch=30, roof_look='RoofTile:6a4a40', arches='Brick:7e3e2e', front='adaa/aaaa/aaaa', left='', right='a.a/a.a/a.a',
                     back='aa/aa/aa', over=0.3),
    '1ca1fa0f': {**OLD_WALLS, 'name': 'Old church of St Adalbert', 'floors': 1, 'storey': 6.5, 'wall': 'eae7de', 'roof': 'gable', 'pitch': 52, 'roof_look': 'RoofTile:4e463f', 'win': 'B', 'front': 'a.a.a.a', 'back': 'a.a.a.a', 'side': 'a.a',
                 'window_width': {'a': 1.5}, 'over': 0.5, 'chimneys': 0, 'lawn': None, 'plants': 'oak*2 maple*3 ash*2 bush*4', 'fence': 'panel=SplitStone:a59d8e high=1.5 base=SplitStone:a59d8e low=0.3', 'gates': False},
    '437c9577': dict(name='Okrzei gatehouse', floors=1, storey=2.8, wall='e4d6a8', win='B', front='w', side='', edge='5a4a40', chimneys=0, plot=False),
    '8b3f90ea': dict(OLD_WALLS, name='Okrzei 29', floors=3, storey=3.2, wall='eceae7', win='A', edge='3a3c3e', over=0.12, stripes=('b4b5b6', 5.0, 21), striped=('front',), bands=[(-0.02, 0.6, 'Brick:8a5a48')], front='aaDaa/fafaf/fafaf', side='w.w.w/w.w.w/w.w.w',
                     back='wwww/wwww/wwww', arches='d2d2d0', arch_floors=(1,), rail_look='Railing:26282a', chimneys=2),
    '2cb883e1': dict(name='Okrzei 31', floors=3, storey=3.2, wall='93a2c6', win='W', edge='6f7680', over=0.1, plinth=0.6, bands=[(0.7, 2.45, 'e6e9ee'), (3.9, 5.65, 'e6e9ee'), (7.1, 8.85, 'e6e9ee')], sill='d9dce2',
                     front='WW.WWDDWW.WWW/WW.WWWWWW.WWW/WW.WWWWWW.WWW', back='WWWWWWWWWWWW/WWWWWWWWWWWW/WWWWWWWWWWWW', side='W.W/W.W/W.W', chimneys=2, fence='none', sides='none', drive='none', path='Pavers:a29d94', reach=12,
                     plants='oak*2 shrub*4 bush*2', canopy='6f7f9f', canopy_depth=1.8),
    '443211e4': dict(name='Okrzei 31 annex', floors=1.6, storey=3.4, wall='c1cbe0', win='W', edge='7f8896', over=0.1, front='W.W.d', side='W.W', back='W.W', chimneys=0, plinth=0.4,
                     extras=[dots('front', ['e8b23c', 'd8574a', '5fa86a', '4a7fc0', 'e88aa6', 'f0f0ea']), dots('right', ['e8b23c', 'd8574a', '5fa86a', '4a7fc0'])], fence='none', sides='none', drive='none', reach=7, plants='shrub*2 ball*2'),
    'aa34071a': dict(name='Okrzei flower kiosk', floors=1, storey=2.6, wall='Boards:5a3c28', roof='gable', pitch=32, roof_look='RoofTile:7c3a36', win='B', front='Hh', side='', back='', plinth=0.15, chimneys=0, plot=False, canopy=None, over=0.6,
                     extras=[lettering('front', 'KWIATY', 0.5, 2.0, 2.2)]),
    'okrzei14': dict(name='Okrzei 14a', floors=3, storey=3.5, wall='Pebble:a8a090', win='B', edge='4a4846', over=0.04, edge_height=0.18, plinth=0.3, front='', side='', back='WWW/WWW/...', chimneys=0, hatch=False, fence=PALISADE, sides='none', drive='none', path='none', reach=16,
                     plants='cone*2 ball*4 shrub*6 spruce@0.6*2', extras=[panes('WinW1', 0.85, 1.5, ((217.0, 31.6), (218.2, 31.6)), (1.3, 4.7))]),
    'okrzei14h': dict(name='Okrzei 14a hall', face=22, floors=2, storey=2.95, wall='Pebble:a8a090', win='B', edge='4a4846', over=0.04, edge_height=0.18, plinth=0.3, front='', side='', back='WWWW/WWWW', chimneys=0, hatch=False, fence=PALISADE, sides='none', drive='Pavers:a9a396', drive_to=(225.6, 36.5),
                      drive_wide=4.6, path='none', reach=16, plants='ball*3 shrub*3', patches=[('Pavers:a9a396', [(219.5, 20), (247, 28), (236, 44), (222, 38)])], extras=[panes('Shop', 1.9, 2.5, ((222.7, 37.4), (224.7, 37.8), (226.5, 37.9)), (0.1,))]),
    '6dbba05e': dict(OLD_WALLS, name='Okrzei 14', floors=3, wall='Brick:a5523c', roof='gable', pitch=32, roof_look='RoofTile:6e4438', win='W', arches='Brick:7a3a2c', corners='Concrete:d8d2c6', front='ahHahDa/aaaaaaa/aaaaaaa', left='', right='a.a/a.a/a.a', back='aadaa/aaaaa/aaaaa', over=0.35,
                     extras=[patch('left', 'Plaster:ebe6d8', 0, 1, -0.6, 5.4), windows('left', 'WinW1', [(0.5, 0.5, 0.5, 4.5), (0.86, 0.5, 0.5, 4.5), (0.7, 1.1, 0.8, 3.4)]), lettering('front', 'SKLEP', 0.36, 3.05, 2.2)]),
    '5ef04d2c': dict(OLD_WALLS, name='Okrzei 16', floors=2.6, wall='Brick:7d4034', win='B', roof='gable', pitch=36, roof_look='RoofTile:4f3f3a', arches='Brick:5a2e25', bands=[(3.15, 3.4, 'Brick:9a5a44'), (6.4, 6.65, 'Brick:9a5a44')], front='aaDhh/aaaaa', left='aaaa/aaaa', right='', right_wall='Brick:b0704c', back='aaa/aaa', over=0.35,
                     extras=[lettering('front', 'BARBER', 0.5, 3.0, 2.2), patch('right', 'Plaster:b98a74', 0.4, 1, -0.6, 1.3)]),
    'bb405fd4': {**OLD_WALLS, 'name': 'Okrzei 16 rear', 'floors': 2, 'wall': '8a4442', 'roof': 'mono', 'pitch': 9, 'roof_look': 'RoofSheet:4a4442', 'win': 'W', 'front': 'dw/ww', 'side': 'w/w', 'chimneys': 1},
    '087ee1a9': dict(OLD_WALLS, name='Okrzei 18', floors=2.6, storey=3.2, wall='Brick:7c423b', win='A', roof='gable', pitch=30, roof_look='RoofTile:5a4038', arches='Brick:5e322c', arch_floors=(0,), front='dww.ww/wwwwww', side='w.w.w/w.w.w', back='www/www', over=0.35,
                     extras=[lettering('front', 'APARATY SŁUCHOWE', 0.52, 2.85, 5.2), bay('left', 0.03, 0.45, 3.0, 6.1, 1.0, 'Brick:7c423b')]),
    '9f9254ed': dict(OLD_WALLS, name='Okrzei 20', floors=2.5, storey=3.4, wall='Brick:a5563f', plinth=2.0, plinth_look='SplitStone:c3baa8', left_wall='Brick:ab6843', win='B', roof='gable', pitch=33, roof_look='RoofTile:5e4238', arches='Brick:7e3a2a', bands=[(-0.12, 0.08, 'Concrete:b9ae9a'), (3.1, 3.3, 'Brick:8a4634')],
                     front='aaDaaa/aaaaaa', left='', right='aa.aa/aa.aa', back='aaaa/aaaa', over=0.35, door='wood',
                     extras=[patch('left', 'Concrete:a58a72', 0.35, 1, -2.2, 0), lettering('right', 'APTEKA', 0.7, 3.05, 4.6), windows('front', 'WinB1', [(0.083, 0.95, 0.95, -1.5), (0.25, 0.95, 0.95, -1.5), (0.583, 0.95, 0.95, -1.5), (0.75, 0.95, 0.95, -1.5)]),
                             windows('right', 'WinB1', [(k, 0.95, 0.8, -1.4) for k in (0.1, 0.3, 0.7, 0.9)])]),
    'a7bb2032': {**OLD_WALLS, 'name': 'Okrzei rear hall', 'floors': 1, 'storey': 4.0, 'wall': 'c9c1b0', 'front': 'S.G.S.S', 'back': 'SSSS', 'side': 'S', 'roof': 'mono', 'pitch': 5, 'roof_look': 'Felt:63615f', 'garage': '6a5a4c', 'chimneys': 0},
    'd48a7eef': {**OLD_WALLS, 'name': 'Okrzei rear house', 'floors': 1, 'storey': 3.4, 'wall': 'Brick:9c6a52', 'front': 'wdww', 'back': 'www', 'side': 'w', 'roof': 'gable', 'pitch': 28, 'roof_look': 'RoofTile:6a4236', 'chimneys': 1},
    '2edbf6f7': dict(name='Presbytery', floors=2, storey=3.2, wall='e9dfc6', roof='hip', pitch=30, roof_look='RoofTile:7a4a3c', win='W', front='wwwdwww/wwwwwww', side='w.w.w/w.w.w', back='wwwwwww/wwwwwww', trim='f0ece0', chimneys=3, over=0.5,
                     fence='panel=BarsSpear:26282a high=1.4 post=Plaster:e6dcc2 step=3 wide=0.4 tall=1.55 cap=b9ae98 base=Plaster:e6dcc2 low=0.5', plants='maple oak spruce*2 fruit*3 bush*4 roses*4', reach=16),
    '49e4c1c8': dict(OLD_WALLS, name='Wyszyńskiego 1', floors=2.6, wall='Brick:9c513c', plinth=0.8, plinth_look='Concrete:5e6270', win='W', roof='gable', pitch=34, roof_look='RoofTile:5e4238', trim='d5cbb2', heads='d5cbb2', front='aaaDa/aaaaa', side='a.a.a/a.a.a', back='aaa/aaa', over=0.35,
                     extras=[lettering('front', 'USŁUGI POGRZEBOWE', 0.32, 2.75, 5.0)]),
    '5f98def3': dict(name='Wyszyńskiego 3', floors=2, storey=3.0, wall='ebdfc4', roof='gable', pitch=36, roof_look='RoofTile:6e4838', win='W', front='wHw/www', side='ww/ww', back='wdw/www', plants='shrub*3 roses*2 thuja*2', fence='none', fence_side=BLOCK_PICKETS, sides='none', drive='none', path='none',
                     extras=[lettering('front', 'APTEKA', 0.5, 2.6, 2.8)]),
    'c2afad49': dict(name='Wyszyńskiego 5', floors=2.5, storey=3.0, wall='d6d1c6', left_wall='77747f', right_wall='77747f', back_wall='77747f', roof='gable', pitch=40, roof_look='RoofTile:5a463e', win='W', front='wwdw/wwww', side='', back='',
                     plants='shrub*3 bush*2 fruit', fence=BLOCK_PICKETS),
    'f7585063': dict(name='Wyszyńskiego 7', floors=2, wall='eeebe4', ground_floor='Brick:a5614a', roof='gable', pitch=38, roof_look='RoofTile:6a4238', win='B', front='wdw/www', side='ww/ww', plants='fruit*2 thuja*3 shrub*3', fence=BLOCK_PICKETS),
    '6a763c4b': dict(name='Wyszyńskiego 9', floors=2, wall='e3d9c2', roof='hip', pitch=28, roof_look='RoofTile:6a4238', win='W', front='wdw/www', side='ww/ww', plants='fruit*3 thuja*2 shrub*3', fence=BLOCK_PICKETS),
    'edf3db6e': dict(name='Wyszyńskiego garages', floors=1, storey=2.6, wall='c9c2b2', front='g.g.g.g', side='', back='', edge='5a4a40', plinth=0.05, chimneys=0, plot=False, canopy=None, garage='6a4a38'),
    'b2d1d002': dict(name='Okrzei 28', floors=2, storey=3.0, wall='ebe3cf', roof='hip', pitch=27, roof_look='RoofTile:7a4638', win='B', fronts=('HDh../.bb.', 'wd/ww'), side='w.w/w.w', back='www/www', rail_look='Railing:5a4634', flowers='7f9a5a', fence='none', sides='none', drive='none', path='none',
                     yard='Pavers:a39e94', yard_wide=11, door='white', plants='tall_thuja@1.3*3 roses*2 shrub*3 fruit*2 spruce', chimneys=2, extras=[section(1, 'Brick:c08a76'), lettering('front', 'KWIATY', 0.81, 1.75, 2.0)]),
    '43273f54': dict(OLD_WALLS, name='Okrzei 32', lawn=None, floors=3, storey=2.95, wall='e0e3e8', win='B', roof='gable', pitch=34, roof_look='RoofTile:5e4438', bands=[(2.95, 3.12, 'c3c8d0')], front='ww.dww/wwwwww/wwwwww', left='', right='w.w/w.w/w.w', back='wwww/wwww/wwww', door='dark',
                     trim='eef0f3', over=0.4, extras=[lettering('front', 'FRYZJER', 0.88, 2.35, 1.6)]),
    '6a65a976': dict(OLD_WALLS, name='Okrzei 33', floors=3.4, storey=3.1, wall='Plaster:857d6e', right_wall='c4b9a6', win='W', roof='gable', pitch=30, roof_look='RoofTile:544a46', front='dwhhH/wwWww/wwWww', left='w.w/w.w/w.w', right='', back='www/www/www', over=0.35, plinth=0.6,
                     door='dark', extras=[patch('front', 'Plain:46536e', 0.36, 1.0, 0, 3.0), lettering('front', 'MARKET', 0.55, 2.45, 2.2)]),
    'bd21cf1c': dict(OLD_WALLS, name='Podleska 1', floors=4, storey=3.0, wall='Brick:a0583f', win='W', edge='4a4442', over=0.25, front='.hH.w.w.w/.bb.w.w.w/.bb.w.w.w/.ww.w.w.w', left='', right='w.w/w.w/w.w/w.w', back='www/www/www/www', rail_look='Railing:26282a', flowers='8fa468', face=141,
                     extras=[patch('front', 'Plaster:e4e0d6', 0, 0.42, -0.6, 11.6)]),
    # Between Podleska and the blocks of os. Kochanowskiego
    'ef108ff4': dict(name='Okrzei 35', floors=3, storey=2.7, wall='f0eade', win='B', front='gdw/bww/bww', side='w.w/w.w/w.w', back='www/www/www', edge='4a3a30', over=0.15, rail_look='Boards:6a4632', garage='6a4636', fence=CLARET_WAVES, fence_side=CLARET_BOARDS, open=0,
                     drive='Pavers:9d988e', plants='spruce@0.7 shrub*4 bush@1.4*5'),
    'ee93e819': dict(name='Okrzei 37', push=3.0, floors=2, storey=2.85, plinth=1.7, wall='efefec', win='B', front='w.d.bw/w.z.bw', side='w.w/w.w', back='wwww/wwww', edge='4a3a30', over=0.7, soffit='5a4636', plinth_look='Plaster:d9d7d1',
                     extras=[patch('front', 'Plaster:a99f8c', 0.5, 1.0, -1.9), round_balconies(479.6, 106.9, (0, 1), 1.8, 'd9dad6')], rail_look='Plaster:b5ab99', door_low=True, fence=WORN_PICKETS, drive='Pavers:9d988e',
                     plants='spruce@0.8 fruit*2 shrub*4 bush*2', chimneys=2),
    'bdb3dfc5': dict(name='Okrzei 40', floors=1, storey=3.0, plinth=1.5, wall='e9e0d2', plinth_look='Brick:9a6352', roof='gable', pitch=20, over=0.75, roof_look='RoofTile:3f3b3a', edge='34302e', win='B', front='.d.', side='w.w', back='wwww', steps='none', canopy=None,
                     extras=[side_steps(0.5, -1), windows('front', 'WinB1', [(0.12, 0.95, 1.45, 0.95), (0.27, 0.95, 1.45, 0.95), (0.71, 0.95, 1.45, 0.95), (0.86, 0.95, 1.45, 0.95), (0.71, 0.8, 0.5, -0.95), (0.86, 0.8, 0.5, -0.95), (0.12, 0.8, 0.5, -0.95)]),
                             patch('front', 'Plaster:d6ab95', 0.155, 0.235, 0.95, 2.4), patch('front', 'Plaster:d6ab95', 0.745, 0.825, 0.95, 2.4)],
                     fence=BLACK_CURLS, drive='Pavers:a5796a', plants='bush@1.6*3 roses*2 fruit*3 shrub*3', chimneys=2),
    '08a9b41e': dict(name='Okrzei 39', floors=1.6, wall='eeebe4', win='W', front='wdw', side='ww', back='www', edge='4a4440', over=0.15, fence=DARK_PICKETS, drive='Setts:b3aea2', plants='tall_thuja@1.6 shrub*3 bush*2 fruit*2'),
    'dbabaac1': dict(name='Okrzei 39 rear', floors=2, wall='e6e2d8', win='W', front='ww/ww', side='w/w', edge='4a4440', chimneys=1, plot=False),
    'd6e3a38f': dict(name='Okrzei 39 garage', floors=1, storey=2.5, wall='d9d2c2', roof='gable', pitch=28, roof_look='RoofTile:7a4638', front='g', side='', back='', garage='6a4a38', chimneys=0, plot=False, plinth=0.05, canopy=None),
    '5421deea': dict(name='Okrzei 36', floors=1, storey=3.0, wall='Brick:a0644e', roof='mono', pitch=8, roof_look='Felt:63615f', front='gdw', side='', back='n', garage='5a3c2c', garage_boards=True, chimneys=0, plot=False, canopy=None),
    'd28c740f': {**COTTAGE, 'name': 'Okrzei 42', 'fence': 'panel=Pickets:7d7264 high=1.2 post=Concrete:a9a69d step=2.6 wide=0.12', 'open': 0},
    'd5a7a88c': {**COTTAGE, 'name': 'Okrzei 44', 'wall': 'Plaster:c9bfa8', 'roof_look': 'RoofTile:5e463c', 'fence': 'panel=Pickets:7d7264 high=1.2 post=Concrete:a9a69d step=2.6 wide=0.12'},
    '00632257': dict(name='Okrzei 46', floors=3, storey=2.75, wall='Brick:9a5a45', win='W', bands=[(7.75, 8.2, 'Brick:b0705a')], front='wd/ww/ss', side='w.w/w.w/s.s', back='ww/ww/ss', edge='5a4a40', over=0.22, fence=GREEN_MESH, plants='flowers*4 roses*3 fir shrub*3 fruit*2',
                     drive='Pavers:9d988e'),
    '7b5c1fff': {**BLOCK, 'name': 'Os. Kochanowskiego 6', 'wall': 'e9e7e0', 'front': 'wwdwwwdwwwdww/wwzwwwzwwwzww/wwzwwwzwwwzww/wwzwwwzwwwzww', 'back': 'wwwwwwwwwwww/wwwwwwwwwwww/wwwwwwwwwwww/wwwwwwwwwwww', 'left': '.w./.w./.w./.w.',
                 'right': '.b/.b/.b/.b', 'rail_look': 'Panel:58b083', 'face': 108},
    'c2210c89': {**BLOCK, 'name': 'Os. Kochanowskiego 6a', 'wall': 'e4e1d8', 'front': 'wwdwwwdwwdw/wwzwwwzwwzw/wwzwwwzwwzw/wwzwwwzwwzw', 'back': 'wwwwwwwwww/wwwwwwwwww/wwwwwwwwww/wwwwwwwwww', 'side': 'w.w/w.w/w.w/w.w', 'rail_look': 'Panel:58b083', 'face': 108},
    'b8a005b1': {**BLOCK, 'name': 'Os. Kochanowskiego 8', 'wall': 'eadfa4', 'stripes': ('d9a878', 2.6, 9), 'striped': ('front',), 'front': 'wdwwwdwwwdw/wzwwwzwwwzw/wzwwwzwwwzw/wzwwwzwwwzw', 'back': 'wwwwwwwwww/wwwwwwwwww/wwwwwwwwww/wwwwwwwwww',
                 'side': '.w./.w./.w./.w.', 'rail_look': 'Panel:58b083', 'left': 'b/b/b/b', 'face': 295},
    '03677a98': {**BLOCK, 'name': 'Os. Kochanowskiego 8a', 'wall': 'e9e4cf', 'stripes': ('d9a878', 2.6, 9), 'striped': ('front',), 'front': 'wdwwwdwwwdw/wzwwwzwwwzw/wzwwwzwwwzw/wzwwwzwwwzw', 'back': 'wwbwwbwwbww/wwbwwbwwbww/wwbwwbwwbww/wwbwwbwwbww',
                 'side': '.w./.w./.w./.w.', 'rail_look': 'Panel:58b083'},
    '05d6b358': {**BLOCK, 'name': 'Os. Kochanowskiego 14', 'wall': 'Panel:d8d6ce', 'plinth_look': 'Brick:9a5442', 'plinth': 1.0, 'front': 'wbdwbwdbw/wbzwbwzbw/wbzwbwzbw/wbzwbwzbw', 'back': 'wwbwwbww/wwbwwbww/wwbwwbww/wwbwwbww', 'side': 'w.w/w.w/w.w/w.w',
                 'rail_look': 'Panel:eceae4', 'right': '', 'face': 108},
    'ee51093b': {**BLOCK, 'name': 'Os. Kochanowskiego 14b', 'floors': 5, 'wall': 'Panel:d8d6ce', 'plinth_look': 'Brick:9a5442', 'plinth': 1.0, 'front': 'wbdwbw/wbzwbw/wbzwbw/wbzwbw/wbzwbw', 'back': 'wwbwww/wwbwww/wwbwww/wwbwww/wwbwww', 'side': 'w.w/w.w/w.w/w.w/w.w',
                 'rail_look': 'Panel:eceae4'},
    '07419e7c': {**BLOCK, 'name': 'Os. Kochanowskiego 14c', 'wall': 'Panel:d3d1c9', 'plinth_look': 'Brick:9a5442', 'plinth': 1.0, 'front': 'wbdwbw/wbzwbw/wbzwbw/wbzwbw', 'back': 'wwbwww/wwbwww/wwbwww/wwbwww', 'side': '.w/.w/.w/.w', 'rail_look': 'Panel:eceae4'},
    'ae47e0e9': {**BLOCK, 'name': 'Os. Kochanowskiego 14d', 'floors': 3, 'wall': 'Panel:d8d6ce', 'plinth_look': 'Brick:9a5442', 'plinth': 1.0, 'front': 'wbdwbw/wbzwbw/wbzwbw', 'back': 'wwbwww/wwbwww/wwbwww', 'side': 'w.w/w.w/w.w', 'rail_look': 'Panel:eceae4'},
    'c496c5a4': {**BLOCK, 'name': 'Os. Kochanowskiego 12', 'wall': 'e9e4d2', 'front': 'wbdwbwbdwbwbdwbw/wbzwbwbzwbwbzwbw/wbzwbwbzwbwbzwbw/wbzwbwbzwbwbzwbw', 'back': 'wwwwwwwwwwwwww/wwwwwwwwwwwwww/wwwwwwwwwwwwww/wwwwwwwwwwwwww', 'side': '.w./.w./.w./.w.',
                 'rail_look': 'Panel:58b083'},
    '6ab54819': {**BLOCK, 'name': 'Os. Kochanowskiego 12a', 'wall': 'e9e4d2', 'front': 'wbdwbwbdwbw/wbzwbwbzwbw/wbzwbwbzwbw/wbzwbwbzwbw', 'back': 'wwwwwwwwww/wwwwwwwwww/wwwwwwwwww/wwwwwwwwww', 'side': '.w./.w./.w./.w.', 'rail_look': 'Panel:58b083'},
    'd136d3d5': dict(name='Okrzei 48', floors=2, storey=3.0, wall='eae6da', win='B', front='wdw/www', side='w.w/w.w', back='www/www', edge='5a524a', over=0.15, canopy='3a3c3e', fence=OPENWORK, sides='none', drive='Pavers:a79a90', plants='spruce@1.1*2 shrub*3 bush*2', chimneys=2),
    '0344e520': dict(name='Okrzei 52', floors=3, storey=3.0, wall='Plaster:d8d0bc', win='B', door_low=True, plinth=0.6, front='wwdwd/wwbww/wwwww', side='w.w/w.w/w.w', back='wwwww/wwwww/wwwww', edge='5a524a', over=0.15, canopy=None, rail_look='Railing:4a4d50', fence='none', drive='none', path='none',
                     plants='shrub*2 bush*2', chimneys=3, yard='Pavers:9f9b92', yard_wide=9, extras=[ivy('front', 0.27, '6f8040', 3.6), ivy('front', 0.13, '9c5038', 5.4), patch('front', 'Plaster:e4d6a8', 0.42, 0.66, -0.6, 2.75), awning('front', 0.7, 1.0, 'RoofSheet:4a5862', 2.55, 1.9)]),
    'df5852cf': dict(name='Okrzei 48A', floors=1, storey=4.4, wall='c9c4b8', front='S.G.S', side='S.S', back='S.S', edge='6d7375', over=0.1, garage='7d8082', garage_wide=True, chimneys=0, plot=False, roof_look='Felt:6f7070', canopy=None,
                     extras=[lettering('left', 'WARSZTAT', 0.5, 3.2, 3.6)]),
    '502f420f': dict(name='Okrzei 58', floors=3, storey=2.55, wall='Brick:92594a', win='W', front='wd./w.w/s.s', side='w.w/w.w/w.w', back='www/www/www', edge='4a403a', over=0.15, fence=RUSTY_MESH, drive='Pavers:a5796a', plants='shrub*4 fruit*2 bush', chimneys=1),
    '5972a242': dict(name='Okrzei 60', floors=3, storey=2.7, wall='Plaster:a9a79b', win='W', front='w.ws/w.wn/w.wn', side='w.w/w.w/w.w', back='www/www/www', edge='5a5754', over=0.15, fence=RUSTY_MESH, drive='Pavers:a5796a', plants='shrub*4 roses*2 fruit*2', chimneys=1),
    '3874f49e': dict(name='Okrzei 62', floors=3, storey=2.7, wall='Brick:9c614e', win='W', front='wdw/w.w/w.w', side='w.w/w.w/w.w', back='www/www/www', edge='4a403a', over=0.15, fence=RUSTY_MESH, drive='Pavers:a5796a', plants='shrub*4 fruit*2 bush', chimneys=1),
    'b9ecc7b2': dict(name='Okrzei 64', floors=2, storey=2.85, plinth=1.7, plinth_look='Pebble:b7ab95', wall='Pebble:b7ab95', win='W', roof='hip', pitch=14, roof_look='RoofSheet:5a463a', soffit='6a5040', over=1.0, front='.g.w./.w.w.', left='.w.w/.w.w', right='w.w/w.w', back='www/www', garage='6a4636',
                     fence=STONE_SLATS, fence_side='hedge=3f5f33:2.5:0.05 base=Concrete:b3b1ab low=0.4', drive='Pavers:9d988e', open=0, plants='ball*3 shrub*3 fruit*2', edge='4a382e', face=0, extras=[windows('front', 'WinW2', [(0.3, 1.5, 1.45, 0.88)])]),
    '5ea61f4a': dict(name='Okrzei 47', floors=2, wall='f1f0ec', win='W', front='wdww/wbbw', side='w.w/w.w', back='wwww/wwww', edge='5a5a58', over=0.1, rail_look='RailingOrnate:eceae4', fence=GREEN_BARS_STONE + ' hedge=8c9a48:1.85', open=0, drive='Pavers:a39e94', plants='ball*4 roses*3 shrub*3 fruit*2'),
    '5c44f77c': dict(name='Okrzei 49', floors=2, wall='e6e0d0', win='B', front='wdww/wwbw', side='w.w/w.w', back='wwww/wwww', edge='4a3a30', over=0.3, fence=STONE_BOARDS, open=0, drive='Pavers:a39e94', plants='tall_thuja@1.4*2 shrub*2 bush*2'),
    # The branch to the south and the eastern part
    'bae5bf97': dict(name='Okrzei 66', floors=3, storey=2.7, wall='Brick:b98d7a', win='W', roof='gable', pitch=17, roof_look='RoofSheet:4e3a32', front='w.w/w.w/s.s', side='w.w/w.w/s.s', back='www/www/www', edge='5a4032', over=0.45, fence=GREEN_STEEL, drive='Slabs:a19d94', drive_to=(777, 205.6),
                     drive_wide=4.4, path='none', open=0, plants='fruit*3 bush*3 shrub*3', face=270),
    '36f82f58': dict(name='Okrzei 66 garage', floors=1, storey=2.5, wall='2f7f5c', front='g', side='', back='', garage='6a4a38', edge='4a3a30', face=270, plinth=0.03, chimneys=0, plot=False, canopy=None),
    '4fc27220': dict(name='Okrzei 66 garage south', floors=1, storey=2.5, wall='2f7f5c', front='g', side='', back='', garage='6a4a38', edge='4a3a30', face=270, plinth=0.03, chimneys=0, plot=False, canopy=None),
    '3b024753': dict(name='Okrzei 64A', floors=1.6, storey=2.9, wall='efe3b8', roof='gable', pitch=40, roof_look='RoofTile:5e4438', win='B', front='gd/bb', side='ww', back='wbw', roof_back='k.k', garage='7a5038', rail_look='Boards:3c2c26', edge='4a3428', soffit='7a5a44', over=0.9, fence='none',
                     yard='Pavers:8f8f8c', yard_wide=4.6, drive='none', path='none', plants='thuja@1.2*5 ball*2 shrub*2', face=90),
    '9f2829d2': dict(name='Okrzei 70', floors=2, wall='Pebble:b0a48e', win='W', trim='e6e4de', front='wdw/www', side='w.w/w.w', edge='3a302a', over=0.2, fence=GREY_WELDED, plants='bush*3 shrub*4', border=0.15, drive='Pavers:9d988e', face=270),
    '0d62defa': dict(name='Okrzei 70 annex', floors=2, wall='9aa4b0', win='W', front='w/w', side='w/w', edge='3a302a', chimneys=0, plot=False),
    '857be8fa': dict(name='Okrzei 70 porch', floors=1, storey=2.7, wall='9aa4b0', win='W', front='ww', side='', edge='3a302a', chimneys=0, plot=False),
    'e84355cc': dict(name='Okrzei 70 garage', floors=1, storey=2.5, wall='b5b1a6', front='g', side='', back='', garage='7d8082', edge='3a302a', face=270, plinth=0.03, chimneys=0, plot=False, canopy=None),
    '9fcb15f4': dict(name='Okrzei 61', floors=1, storey=2.7, wall='ead9cd', roof='gable', pitch=33, roof_look='RoofTile:3f6b4e', win='B', front='w.w.', side='w.w', back='wwww', roof_front='kkk..', edge='4a5a48', soffit='6a4a36', plinth=0.25, canopy=None, chimneys=1, chimney='Plaster:e6e3dc',
                     fence='none', sides='none', drive='none', path='none', yard=SETTS, yard_wide=9.6, plants='ball*3 flowers*3', over=1.0, gutter='3f5a46'),
    'b6e94ef3': dict(name='Okrzei 61 west wing', floors=1, storey=3.0, wall='e9decc', roof='skirt', roof_look='RoofTile:3f6b4e', skirt_height=1.1, win='B', front='ww', side='w', chimneys=0, plot=False),
    'c5200f5b': dict(name='Okrzei 61 east wing', floors=1, storey=2.0, wall='ead9cd', roof='mono', fall='front', pitch=17, roof_look='RoofTile:3f6b4e', win='B', front='', side='w', back='', edge='4a5a48', soffit='6a4a36', plinth=0.1, over=0.5, over_end=0.25, chimneys=0, plot=False, canopy=None),
    '4f4dd5e9': dict(name='Okrzei 72', floors=2, wall='Brick:84523f', win='W', front='...../.....', side='w.w/w.w', roof='gable', pitch=30, over=0.6, roof_look='RoofTile:4e3c36', edge='3a2e28', extras=[ivy('front', 0.64, '4f6e33')], fence=GREEN_LATTICE, plants='fruit*2 bush*4', drive='Pavers:9d988e', chimneys=1),
    '059e71a7': dict(name='Okrzei 72 shed', floors=1, storey=2.8, wall='Brick:8e5a46', roof='mono', pitch=8, roof_look='Felt:5f5d5a', front='d', side='n', back='', chimneys=0, plot=False, canopy=None),
    'af673d39': dict(name='Okrzei 72 garages', floors=1, storey=2.8, wall='Brick:8e5a46', front='gg', side='', back='', garage='5a4032', garage_boards=True, edge='4a3a30', chimneys=0, plot=False, canopy=None, plinth=0.05),
    '33a70f8c': dict(name='Okrzei 65', ground=[(848.6, 128), (896, 138), (886, 179), (884, 199), (842, 190), (843, 177)], floors=2, wall='f1eee4', win='B', front='wdw/wbw', side='w.w/w.w', back='www/www', edge='4a4440', over=0.12, plinth_look='Concrete:8f8f8c', fence=PINK_STONE_CURLS, drive='Pavers:a39e94', plants='ball*6 roses*3 cone*3 fruit*2'),
    'a8ba1848': dict(name='Okrzei 65 porch', floors=1, storey=2.9, wall='e9dfc6', win='B', front='W', side='w', edge='4a4440', chimneys=0, plot=False),
    'fdae0fef': dict(name='Okrzei 74', floors=2, storey=2.95, plinth=1.7, wall='97ab5c', plinth_look='Plaster:7f8f50', win='W', front='wn/wn', side='w.w/w.w', back='ww/ww', edge='e6e4c8', edge_height=0.35, over=0.1, extras=[patch('front', 'Plaster:eae8cc', 0.1, 0.4), patch('front', 'Plaster:eae8cc', 0.64, 0.86)],
                     fence='panel=Pickets:5a3c2c high=1.25 post=Brick:a4553f step=2.7 wide=0.4 tall=1.4 cap=7e4634 base=Concrete:aeaba2 low=0.3 gate=BarsOrnate:1f2226', plants='fruit*3 bush@1.3*8 roses*2 thicket*2', drive='Pavers:9d988e', canopy=None),
    '451a3c18': dict(name='Okrzei 74 annex', floors=1, storey=2.7, wall='97ab5c', win='W', front='', side='w', back='w', edge='e6e4c8', chimneys=0, plot=False),
    '199cc9a6': dict(name='Okrzei 76', floors=1, storey=3.1, plinth=1.8, wall='Pebble:a39d92', plinth_look='Pebble:9a9488', win='W', front='g.', side='w.w', back='www', edge='4a4440', over=0.1, garage='6e2f2c', extras=[windows('front', 'WinW2', [(0.52, 1.5, 1.4, 0.95), (0.75, 1.5, 1.4, 0.95)]), side_fins()],
                     fence='panel=Pickets:5a4032 high=1.3 post=Plain:4a3428 step=2.5 base=SplitStone:c9bd96 low=0.35', plants='fruit*3 roses*3 shrub*3 bush', drive='Slabs:9d988e'),
    '5c2e94d2': dict(name='Okrzei 78', floors=2, wall='dcd8cc', win='W', front='wdw/w.w', side='w.w/w.w', back='ww/ww', edge='e4e0d4', over=0.12, fence='panel=Bars:4a3a30 high=1.6 post=Plain:4a3a30 step=2.4 base=Concrete:b8b3a5 low=0.65', path='none', plants='shrub*2', border=0.1, drive='Pavers:9d988e'),
    '2a4132f6': dict(name='Okrzei 69', reach=40, floors=2, wall='cdbfa4', win='B', front='wdw/wbw', side='w.w/w.w', back='ww/ww', edge='4a3a30', over=0.2, canopy='RoofTile:7a4638', fence=PINK_STONE_CURLS + ' hedge=a5a03c:1.3', plants='ball*6 cone*3 roses*2 fruit*2', drive='Pavers:a39e94'),
    'okrzei64b': dict(name='Okrzei 64B', floors=1.4, storey=2.8, wall='f0f0ee', roof='gable', pitch=42, roof_look='RoofTile:3f4245', win='A', front='.dW.', side='ww', back='wbw', edge='3a3d40', soffit='3a3d40', over=0.8, canopy=None, fence=BLOCK_SLATS, drive='Pavers:93938f', drive_to=(735.5, 226.4),
                     plants='young*2 ball*3', row='thuja:1.0:0.7:1.1', door='dark', plinth=0.2, face=90, extras=[patch('front', 'Plain:6d7680', 0.42, 0.86, 0.55, 2.4), windows('front', 'WinA3', [(0.5, 2.6, 1.3, 3.7)])]),
    '21aba6ab': dict(name='Okrzei hall', floors=1, storey=4.6, wall='d8ccb0', plinth=0.1, edge='c4b896', over=0.1, win='A', front='S.S.S', left='s.sGss', side='S.S', back='S.S', garage='8d9294', garage_wide=True, roof_look='Felt:7a7872', chimneys=0, plot=False, canopy=None),
    '70b599da': dict(name='Okrzei 61 porch', floors=1, storey=1.5, wall='ead9cd', roof='mono', fall='front', pitch=33, roof_look='RoofTile:3f6b4e', edge='4a5a48', soffit='6a4a36', front='', side='', back='', plinth=0.1, over=0.5, over_end=0.2, chimneys=0, plot=False, canopy=None),
    '1c214cc4': dict(name='Okrzei 63', ground=[(813, 122), (848.6, 128), (843, 177), (842, 190), (817, 186), (820, 176), (815, 165), (812, 154), (804, 140)], floors=2, wall='f1f0ea', win='B', front='wdw/w.w', side='w.w/w.w', back='www/www', edge='4a4440', over=0.12, plinth_look='Concrete:8f8f8c', fence='none', sides='none', drive='Pavers:a39e94', plants='fruit*3 roses*3 ball*3 birch', border=0),
    '490c3ada': dict(name='Okrzei 52 garage', floors=1, storey=2.25, wall='Corrugated:8e9498', front='g', side='', back='', garage='878d92', edge='6d7478', plinth=0.05, chimneys=0, plot=False, canopy=None),
    'b8088ec8': dict(name='Okrzei 32 garage', floors=1, storey=2.6, wall='Brick:7a5048', front='G', side='', back='', garage='3a3432', edge='3a3230', plinth=0.05, chimneys=0, plot=False, canopy=None),
}

TOWER = [(214.4, 33.5), (215.2, 32.5), (216.3, 31.8), (217.6, 31.5), (218.8, 31.7), (219.9, 32.4), (220.7, 33.5), (221.0, 34.7), (220.0, 38.0), (221.7, 37.6), (221.0, 46.1), (219.7, 45.8), (218.2, 51.5), (210.1, 49.3), (209.2, 48.5),
         (208.6, 47.4), (208.6, 46.1), (209.0, 45.0), (209.9, 44.1), (211.1, 43.6), (212.3, 43.6), (212.9, 41.4)]
HALL = [(221.7, 37.6), (223.8, 37.2), (225.6, 38.4), (227.5, 37.4), (228.3, 37.4), (232.2, 41.8), (233.6, 40.5), (237.8, 44.5), (236.6, 49.7), (238.2, 50.1), (239.3, 50.9), (240.1, 52.1), (240.4, 53.4), (240.2, 54.8), (239.6, 56.0),
        (238.5, 56.9), (237.2, 57.4), (223.9, 54.4), (225.4, 47.2), (221.0, 46.1)]
MISSING = [
    dict(id='okrzei14', poly=TOWER, floors=3, cls='school'), dict(id='okrzei14h', poly=HALL, floors=2, cls='school'),          # the parish house, whose towers are higher than its hall
    dict(id='okrzei64b', poly=[(736.8, 217), (736.8, 226.2), (726, 226.2), (726, 217)], floors=2, cls='house'),
]


def look_of(source, poly, rng):
    """Stair towers and balcony stacks of the blocks are mapped as small buildings of their own."""
    if (source.get('floors') or 0) >= 4 and poly.area < 22:
        green = rng.random() < 0.6
        return dict(floors=4, storey=2.75, wall='6db892' if green else 'e4e0d4', win='W', front='w/w/w/w', side='', back='', edge='6d6f6e', over=0.05, plinth=0.3, chimneys=0, hatch=False, plot=False, canopy=None)
    if (source.get('floors') or 0) >= 4:
        n = max(4, round((poly.area / 12) / 2.6))
        row = ('wwzw' * 9)[:n]
        return {**BLOCK, 'wall': rng.choice(['e4e0d4', 'e9e4cf', 'dcdcd6']), 'front': '/'.join([row.replace('z', 'd')] + [row] * 3), 'back': '/'.join(['w' * n] * 4), 'side': '.w./.w./.w./.w.', 'rail_look': 'Panel:58b083'}
    return typical(source, poly, rng)


def parish_front(scene):
    """The brick wall of the parish house, which sinks from a slender tower in a curve to the height of the hall, and the white roof over its entrance."""
    m, half = scene.model('Okrzei parish sail'), 0.28
    line = LineString([(227.75, 34.9), (228.3, 37.3), (232.5, 42.0)])
    ground = min(scene.land.height(x, z) for x, z in line.coords)
    stations = [(0, 12.3), (1.3, 12.3), (1.31, 11.6), (1.7, 10.2), (2.2, 8.8), (2.9, 7.6), (3.9, 6.7), (5.6, 6.1), (line.length, 6.0)]
    m.paint('Brick', 'a8573c')
    rows = []
    for s, high in stations:
        a, b = line.interpolate(max(0, s - 0.4)), line.interpolate(min(line.length, s + 0.4))
        n, p = a.distance(b), line.interpolate(s)
        nx, nz = (b.y - a.y) / n * half, -(b.x - a.x) / n * half
        rows.append(((p.x + nx, p.y + nz), (p.x - nx, p.y - nz), ground + high))
    for (a, b, y), (c, d, z) in zip(rows, rows[1:]):
        m.quad((c[0], ground - 0.4, c[1]), (a[0], ground - 0.4, a[1]), (a[0], y, a[1]), (c[0], z, c[1]))
        m.quad((b[0], ground - 0.4, b[1]), (d[0], ground - 0.4, d[1]), (d[0], z, d[1]), (b[0], y, b[1]))
        m.towards([(a[0], y, a[1]), (c[0], z, c[1]), (d[0], z, d[1]), (b[0], y, b[1])], (0, 1, 0))
    for (a, b, y), way in ((rows[0], -1), (rows[-1], 1)):
        m.towards([(a[0], ground - 0.4, a[1]), (b[0], ground - 0.4, b[1]), (b[0], y, b[1]), (a[0], y, a[1])], (0.3 * way, 0, way))
    m.paint('Plain', '55595c')
    x, z = line.interpolate(0.65).coords[0]
    m.beam((x, ground + 12.3, z), (x, ground + 14.0, z), 0.09, 0.09)
    m.beam((x - 0.4, ground + 13.4, z + 0.1), (x + 0.4, ground + 13.4, z - 0.1), 0.09, 0.09, True)
    m.paint('Plaster', 'eceae4')
    m.place(224.3, ground, 36.2, -0.12)
    m.box(-3.2, 3.6, -1.5, 3.2, 4.6, 2.4, '')
    m.paint('Plain', '6b6e6f')
    for x in (-2.9, -0.9, 1.1, 2.9):
        m.box(x - 0.09, -0.3, -1.3, x + 0.09, 3.6, -1.12, 'du')
    m.place()


def by_the_garden(scene, quarter, west):
    """What stands in the old town between and before the houses: advertising pillar, wayside shrine, walls, gates and the car park of the clinic."""
    y = scene.land.height
    m = scene.model('Okrzei pillar and shrine')
    m.place(214.9, y(214.9, 7.6), 7.6)
    m.paint('Plain', '24433a')
    m.tube((0, -0.2, 0), (0, 0.45, 0), 0.72, 10)
    m.tube((0, 2.75, 0), (0, 3.0, 0), 0.76, 10)
    m.tube((0, 3.0, 0), (0, 3.55, 0), 0.76, 10, 0.12)
    m.paint('Plaster', 'b9b4a6')
    m.tube((0, 0.45, 0), (0, 2.75, 0), 0.65, 10)
    for k, picture in enumerate(('Poster', 'PosterB', 'Poster')):
        a = 0.3 + k * 1.25
        m.paint(picture, 'ffffff')
        c, s = math.cos(a) * 0.69, math.sin(a) * 0.69
        m.pane((s - c * 0.6, 1.1, c + s * 0.6), (s + c * 0.6, 1.1, c - s * 0.6), (s + c * 0.6, 1.9, c - s * 0.6), (s - c * 0.6, 1.9, c + s * 0.6))
    m.place(250.6, y(250.6, 17.2), 17.2, 0.38)
    m.paint('SplitStone', 'b7b0a2')
    m.box(-0.5, -0.3, -0.5, 0.5, 1.15, 0.5)
    m.paint('Plaster', 'e6e2d6')
    m.box(-0.36, 1.15, -0.36, 0.36, 2.35, 0.36)
    m.paint('Plain', '5a6f8c')
    m.quad((-0.2, 1.35, 0.37), (0.2, 1.35, 0.37), (0.2, 2.15, 0.37), (-0.2, 2.15, 0.37))
    m.paint('RoofSheet', '5b4a42')
    for x in (-1, 1):
        m.towards([(x * 0.5, 2.3, -0.5), (x * 0.5, 2.3, 0.5), (0, 2.75, 0.5), (0, 2.75, -0.5)], (x, 1, 0))
    m.place()
    for x, z, r in ((214.9, 7.6, 0.6), (250.6, 17.2, 0.45)):
        scene.fences.boxes.append((x - r, z, x + r, z, 2.5))
        scene.taken.add(Point(x, z).buffer(r + 0.2))

    m = scene.model('Okrzei walls and gates')
    scene.fence(m, LineString([(243.5, 2.5), (250, 4.6), (263, 8.7), (266.5, 17)]), 'panel=SplitStone:b9b2a2 high=1.7 base=SplitStone:b9b2a2 low=0.3')
    for line in ([(239.9, 17.3), (247.6, 9.4)], [(246.8, 21.6), (240.3, 19.0)], [(256.7, 25.7), (250.8, 23.3)]):
        scene.fence(m, LineString(line), 'hedge=41592f:0.95')
    # The yard between number 25 and the hospital: a wicket and a double gate between brick pillars.
    steel = 'gate=Boards:5f7382 gate_high=2.1 post=Brick:9c4f3c wide=0.62 tall=2.4 cap=7e4030'
    at = lambda s, off=-8.2: west.at(s, off)[:2]
    scene.fences.gate(m, at(67.7), at(69.3), steel)
    scene.fences.gate(m, at(70.0), at(74.6), steel)
    wall = 'panel=Brick:a4553d high=1.95 post=Brick:9c4f3c step=4.0 wide=0.6 tall=2.1 cap=7e4030'
    scene.fence(m, LineString([at(74.6), at(78.4)]), wall)
    scene.fences.solid(LineString([at(67.4), at(78.4)]), 2.0)
    low = 'panel=Bars:2f5a48 high=1.3 post=Plaster:c9c6bb step=4.9 wide=0.7 tall=1.5 cap=b5b2a7 base=Plaster:c9c6bb low=0.5'
    for s0, s1 in ((78.8, 101), (103.4, 118)):
        scene.fence(m, west.beside(s0, s1, -8.6), low + ' hedge=567a38:0.9 hedge_side=right')
    scene.fences.gate(m, at(101, -8.6), at(103.4, -8.6), low)
    for k in range(8):
        x, z, *_ = west.at(81 + k * 4.9, -10.3)
        scene.plant('fruit', x, z, 0.92, 0.2, tint='7fa04c', spacing=0.2)

    # The car park of the clinic: a paved island with the bay for the disabled and two oaks, cars on both sides.
    ground = scene.model('Okrzei car park', 'ground')
    island = Polygon([(374.6, 58.9), (377.2, 51.6), (386.6, 54.2), (397.5, 43.0), (407.5, 45.8), (404.5, 52.2), (392.0, 57.3), (388.2, 62.0)])
    scene.pave(ground, island, 'Pavers:a59a8c', 0.075)
    scene.pave(ground, Polygon([(392.6, 49.6), (397.8, 44.2), (406.6, 46.7), (404.0, 51.6), (393.4, 55.6)]), 'Grass:ffffff', 0.085, scene.land.turf)
    m = scene.model('Okrzei car park kerbs', 'ground', 'near')
    for a, b in zip(island.exterior.coords, island.exterior.coords[1:]):
        for piece in pieces(scene.land, LineString([a, b])):
            m.paint('Concrete', 'bdb9ae')
            bar(m, piece, -0.05, 0.12, 0.16)
    blue = [(376.4, 57.6), (378.0, 52.9), (386.2, 55.3), (384.6, 60.0)]
    scene.pave(ground, Polygon(blue), 'Pavers:3f78ad', 0.1)
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)):
        scene.pave(ground, LineString([blue[a], blue[b]]).buffer(0.09, cap_style='flat'), 'Plain:e6e6e2', 0.115)
    rng = random.Random('clinic')
    scene.put('sign_parking', 383.6, 52.9, -1.3)
    for x, z, ux, uz, kind, tint in ((390.6, 60.0, 0.96, 0.27, 'car_suv', '9ea3a6'), (396.4, 58.6, 0.96, 0.27, 'car_estate', 'eceeee'), (380.5, 47.0, 0.96, 0.27, 'car_suv', 'eceeee')):
        quarter.stand(x, z, ux, uz, rng, kind, tint)
    for k in range(7):
        quarter.stand(371.6 - k * 0.7 + 1.0, 34.6 + k * 2.75, 0.93, 0.36, rng)
    for k in range(5):
        quarter.stand(385.8 - k * 0.8, 38.6 + k * 2.75 - 1.2, 0.93, 0.36, rng)
    for k in range(9):          # conifers along the wall of number 29
        scene.plant('thuja', 368.3 - k * 0.62, 34.0 + k * 1.9, 1.25, 0.1, spacing=0.1)


def build(scene):
    west = Street('Okrzei', [(205.5, 11.7), (277.7, 41.0), (339.2, 55.1), (395.2, 69.1), (443.1, 89.2)])
    middle = Street('Okrzei middle', [(443.1, 89.2), (494.7, 128.8), (571.0, 163.7), (574.4, 165.1), (598.6, 175.0), (633.2, 181.4), (746.5, 173.4)])
    eastern = Street('Okrzei east', [(746.5, 173.4), (768.7, 173.8), (871.4, 190.9), (907.4, 202.4)])
    branch = Street('Okrzei south', [(746.5, 173.4), (746.6, 176.7), (747.6, 252.1), (748.4, 309.2)])
    streets = [west, middle, eastern, branch]
    limits = Polygon([(205, -34), (440, -34), (470, 30), (560, 60), (760, 80), (930, 120), (926, 214), (864.5, 222), (773, 226), (773, 326), (690, 330), (690, 262), (560, 236), (470, 196),
                      (430, 150), (396, 124), (352, 90), (345, 122), (300, 122), (300, 98), (205, 84)])
    area = unary_union([s.line.buffer(r) for s, r in ((west, 72), (middle, 72), (eastern, 58), (branch, 46))]).intersection(limits)

    forecourts = [
        # The gardens and forecourts of the old town. The first one that covers a spot counts.
        (Polygon([(238.8, 17.7), (247.2, 8.8), (250, 5), (263, 9), (262, 16.5), (259.6, 21.6), (257.4, 25.6)]), None), (Polygon([(229.7, 16.8), (240.4, 5.2), (243, 1.5), (250, 5), (247.2, 8.8), (238.8, 17.7), (231, 16)]), 'Pavers:a39e94'),
        (west.strip(40, 49, 6.3, 8.8), None), (Polygon([west.at(40, 8.8)[:2], west.at(49, 8.8)[:2], west.at(49, 27)[:2], (238.6, 46.5), (233.9, 40.2)]), 'Gravel:b1ab9f'), (west.strip(49, 54.4, 3, 34), 'Setts:86837d'),
        (west.strip(82.5, 91, 6.3, 36), 'Setts:c9b98a'), (Polygon([(271.5, 30.5), (274, 20), (281, 21), (279, 28), (277.5, 33)]), SETTS), (west.strip(45, 164, 3, 14), SETTS), (west.strip(164, 167.6, 6.3, 22), 'Gravel:a39d90'),
        (west.strip(6, 36, -14, -3), 'Pavers:a58d80'), (west.strip(54.5, 71, -14, -3), SETTS), (west.strip(71, 86, -8.6, -3), 'Pavers:a5796a'), (west.strip(86, 120, -8.6, -3), 'Pavers:a5796a'), (west.strip(120, 141, -14, -3), 'Pavers:a5796a'),
        (west.strip(141, 163, -14, -3), SETTS), (Polygon([(374, 31), (412, 42), (407, 53), (395, 62), (384, 63), (363, 58)]), 'Asphalt:8d8c88'), (west.strip(163, 206, -9.6, -6.3), 'Asphalt:8d8c88'),
        # Bays and drives further out
        (middle.strip(57, 69, -10.6, -5.5), 'Gravel:a89f90'), (middle.strip(197.5, 206, -9.8, -5.5), 'Slabs:aaa79e'), (middle.strip(208, 246, -9.8, -5.5), 'Slabs:a5a299'), (middle.strip(172.5, 180, 5.5, 9.5), 'Pavers:b3a598'),
        (eastern.strip(41, 61.5, -10, -4.6), SETTS), (branch.strip(50, 60.5, -10.6, -5.6), 'Slabs:a19d94'), (branch.strip(100, 113, 4.8, 14), 'Gravel:b0aca1'),
    ]
    lanes = [
        ([(397.5, 75.5), (393.5, 85), (383, 104)], 3.0, 'Asphalt:8d8c88'), ([(655.2, 184.6), (658, 208), (656, 232), (650, 268)], 3.6, 'Gravel:8f8a7e'), ([(666, 187), (670.5, 208), (671, 250)], 1.8, 'Pavers:c9bfa6'),
        ([(606.6, 175), (607.7, 172.4), (611.1, 161.6), (621.5, 146.3), (630.5, 132.2), (639.7, 118.1)], 1.8, 'Pavers:a49f95'), ([(612.6, 174.6), (617.5, 169.7), (627.0, 160.4), (630.5, 150.1)], 2.8, SETTS),
        ([(687, 174), (687.8, 164.6), (690.2, 158.3), (695.4, 143.8), (690.5, 134.2)], 1.6, 'Pavers:a49f95'),
    ]
    quarter = Quarter(scene, 'Okrzei', streets, LOOKS, area=area, lanes=lanes, forecourts=forecourts, verge=1.3, without=('e9201dea', '6cf38a2f', 'ff2e4d30'), extra=MISSING)
    quarter.raise_houses(look_of)
    quarter.lay_out(defaults=lambda h: 'none', reach=20)
    quarter.edge_strips(scene.model('Okrzei verges', 'ground'), [(middle.strip(0, 330, 0, 7), 'Pavers:a19c92')])
    quarter.kerbs()
    parish_front(scene)
    by_the_garden(scene, quarter, west)

    # Cast-iron lamps with flower baskets in the old town, plain ones further out.
    quarter.lamps('lamp_iron', west, (8, 36, 64, 92, 120, 148, 204, 232), -6.6)
    quarter.lamps('lamp_iron', west, (22, 48.4, 78, 106, 162, 190, 218, 246), 6.7)
    quarter.lamps('lamp_arm', middle, (24, 58, 92, 126, 160, 194, 228, 262, 296, 322), -6.0)
    quarter.lamps('lamp_arm', branch, (30, 64, 98), -6.0)
    quarter.lamps('lamp_arm', eastern, (34, 66, 98, 130), -4.9)
    quarter.poles(('pole_concrete', 'pole_wood'), middle, (14, 48, 82, 116, 150, 186, 220, 254, 288, 318), 6.0)
    for house, pole in (('43273f54', 0), ('ee93e819', 1), ('bdb3dfc5', 2), ('08a9b41e', 2), ('00632257', 3), ('d136d3d5', 4), ('0344e520', 5), ('502f420f', 7), ('5ea61f4a', 8), ('b9ecc7b2', 9)):
        quarter.drop(house, pole)
    quarter.poles('pole_wood', branch, (14, 48, 82, 114), 5.9)
    for house, pole in (('okrzei64b', 1), ('3b024753', 1), ('bae5bf97', 1), ('9f2829d2', 2)):
        quarter.drop(house, pole)
    quarter.poles(('pole_a', 'pole_wood'), eastern, (12, 46, 80, 114, 148), 4.95)
    for house, pole in (('4f4dd5e9', 0), ('fdae0fef', 2), ('199cc9a6', 2), ('5c2e94d2', 3), ('33a70f8c', 3)):
        quarter.drop(house, pole)

    # Rails at the corners, fences and hedges on ground that belongs to no house.
    m = scene.model('Okrzei rails and walls')
    for street, s0, s1, off in ((west, 128, 136.5, 6.55), (west, 146, 156, 6.55)):
        scene.fence(m, street.beside(s0, s1, off), 'panel=Tubes:e2b52c high=1.05 post=Plain:2a2a28 step=1.5 wide=0.07')
    wild = 'panel=Mesh:8d9088 high=1.25 post=Plain:7d8280 step=2.5 base=Concrete:a9a59a low=0.25'
    for street, s0, s1, off, style in (
            (west, 168, 196, 7.0, BLOCK_PICKETS), (west, 201, 203.5, 7.0, wild), (west, 206.4, 211.5, 7.0, wild), (west, 233.5, 250, 6.95, BRICK_ARCHED),
            (middle, 24, 34, 6.3, 'panel=Pickets:b9a878 high=1.3 post=Brick:6b4a42 step=2.6 wide=0.4 tall=1.45 cap=4e3630 base=Brick:6b4a42 low=0.45 hedge=4a6638:3.7 hedge_side=left'), (middle, 34.4, 52.3, 5.75, 'hedge=48663a:2.4 hedge_side=left'),
            (middle, 53.2, 62.5, 6.4, 'hedge=48663a:2.4 hedge_side=left'), (middle, 97, 124, -6.15, DARK_PICKETS), (middle, 122, 156, 6.4, OPENWORK), (middle, 199.5, 229, 6.4, 'panel=Mesh:4c6a52 high=1.2 post=Plain:4c6a52 step=2.5 hedge=5b7a34:1.35 hedge_side=left'),
            (branch, 83, 110, 6.4, 'hedge=5f8a42:1.9:0.1'), (branch, 70.5, 82, 6.4, BROWN_PICKETS),
    ):
        quarter.fence(m, street.beside(s0, s1, off), style)
    scene.fence(m, eastern.beside(9, 41, -5.2), 'panel=Pickets:5a4a3c high=1.3 post=Plain:4a3e34 step=2.5 hedge=77753c:2.2:0.08 hedge_side=right')          # the beech hedge before the beer garden
    scene.fence(m, LineString([eastern.at(62.4, -5.4)[:2], eastern.at(63.4, -9)[:2], eastern.at(65.6, -21)[:2]]), 'hedge=8a9a44:2.6:0.06')          # between the restaurant and number 63
    # The corner with ul. Dąbrowskiego: a wall and a clipped hedge, with a willow, an ash and a red maple behind them.
    scene.fence(m, LineString([(753.6, 236.6), (753.7, 244.0), (756.6, 247.0), (767.3, 248.2)]), 'base=Concrete:b7b2a6 low=0.45 hedge=8c9c44:2.3 hedge_side=left')

    # A slatted shelter for bins, overgrown on its side to the street.
    x, z, ux, uz = west.at(207.0, 9.6)
    m = scene.model('Okrzei slatted shelter')
    m.place(x, scene.land.height(x, z), z, -math.atan2(uz, ux))
    m.paint('Slats', '4e3a3c')
    m.box(-2.2, -0.3, -1.5, 4.0, 2.45, 1.5, 'dul')
    m.box(-4.0, -0.3, 1.38, -2.2, 2.45, 1.5, 'du')
    m.paint('Plain', '3d2e30')
    m.box(-4.15, 2.45, -1.75, 4.2, 2.68, 1.65, '')
    for q in (-4.0, -2.3):
        m.box(q, -0.3, -1.5, q + 0.12, 2.45, -1.38, 'du')
    m.paint('Plain', '1f1a1b')
    m.quad((-2.21, 0, -1.4), (-2.21, 0, 1.4), (-2.21, 2.4, 1.4), (-2.21, 2.4, -1.4))
    m.place()
    shelter = west.strip(203, 211.2, 8.1, 11.1)
    scene.taken.add(shelter)
    scene.fences.solid(west.beside(203.2, 211, 9.6), 2.6)

    # Parked cars, in bays and beside the road.
    rng = random.Random('okrzei')
    quarter.bays(middle, 197.7, 205.8, -9.7, -5.6, fill=0.3, line='8d8a82', wide=2.7, blue=(1,))
    quarter.bays(middle, 208, 246, -9.7, -5.6, fill=0.65, line='8d8a82')
    x, z, ux, uz = west.at(44.4, 10.8)
    quarter.stand(x, z, ux, uz, rng, 'car_suv', 'eceeee')
    for street, s, off, across, kind, tint in (
            (middle, 60, -8.0, 1, 'car_hatch', '7a1f22'), (middle, 63.1, -8.1, 1, 'car_suv', 'd9dbdc'),
            (middle, 66.2, -8.0, 1, 'car_saloon', '24303c'), (eastern, 47, -7.4, 1, None, None), (eastern, 53, -7.4, 1, None, None), (eastern, 61, -7.4, 1, None, None), (branch, 56, -8.2, 1, 'car_estate', '9ea3a6'), (eastern, 88, 5.6, 0, None, None),
            (west, 213.4, 13.5, 1, 'car_saloon', 'b9bcbc'), (branch, 65, 11.5, 1, 'car_suv', '2a2d30')):
        x, z, ux, uz = street.at(s, off)
        quarter.stand(x, z, *((-uz, ux) if across else (ux, uz)), rng, kind, tint)
    for s, kind, tint in ((183, 'car_hatch', '6d7377'), (188.6, 'car_estate', '27406a'), (194.4, 'car_hatch', 'd9dbdc')):          # half on the sidewalk in front of the tenement
        x, z, ux, uz = middle.at(s, 8.2)
        quarter.park(x, z, math.atan2(ux, uz), rng, kind, tint)
    quarter.park(407.8, 83.2, math.atan2(0.52, -0.85), rng, 'car_saloon', 'b9b2a2')
    for street, s, off, kind, tint in ((middle, 51.5, -4.75, 'car_hatch', '3f7ad0'), (middle, 270.5, -4.75, 'car_hatch', '2f5f66'), (eastern, 71.5, 4.4, 'car_hatch', 'e6e6e2')):          # on the verge
        x, z, ux, uz = street.at(s, off)
        quarter.park(x, z, math.atan2(ux, uz), rng, kind, tint)
    quarter.stand(236.6, 13.4, 0.68, -0.73, rng, 'car_van', '2c5fa8')
    quarter.stand(243.2, 6.6, 0.68, -0.73, rng, 'car_suv', '1f2224')

    for street, s, off, name, turn, tint in ((middle, 176, -5.6, 'sign_parking', 1.57, 'ffffff'), (west, 226, 6.5, 'sign_crossing', -1.57, 'ffffff'), (middle, 222.5, 8.6, 'clothes_bin', 3.14, 'eceae4'),
                                             (middle, 226, 8.6, 'bench', 3.14, 'ffffff')):
        x, z, *_ = street.at(s, off)
        scene.put(name, x, z, turn, 1.0, tint)
    for k in range(4):          # wheeled bins in front of the tenement
        x, z, *_ = middle.at(168 + k * 0.75, 8.9)
        scene.put('bin', x, z, 3.0, 1.0, ['4c5a44', '3f6a4c', '6a5a3a', '4a4d50'][k])
    quarter.loose_bins((413.1, 83.1, '3f6a4c'), (545.3, 157.7, '3a3e42'), (718.6, 170.1, '6a4a36'), (832.1, 188.7, '3f6a4c'))
    quarter.crossing(west, 213, 4.2)
    quarter.crossing(west, 22, 4.2, None)
    quarter.crossing(middle, 150, 3.5, None)
    paint = scene.model('Okrzei worn paving', 'paint')
    scene.pave(paint, middle.strip(232, 241, 3.55, 5.7), 'Pavers:94675a', 0.075)
    for s0, s1, near, far in ((4, 140, -5.75, -3.55), (247, 327, -5.75, -3.55), (243, 327, 3.55, 5.75)):          # only one side of the street has a sidewalk
        quarter.grass_verge(middle, s0, s1, near, far)
    scene.pave(paint, branch.strip(92, 137, -4.9, 4.9), 'Gravel:aaa69b', 0.075)          # the last stretch is a gravel track

    # The garden restaurant has a white tent on its lawn.
    m, (x, z) = scene.model('Okrzei tent'), (776.5, 163.5)
    m.place(x, scene.land.height(x, z), z, 0.12)
    m.paint('Plain', 'f2f2ee')
    for k in range(4):
        a, b = k * math.pi / 2, (k + 1) * math.pi / 2
        p, q = (2.75 * (math.cos(a) - math.sin(a)), 2.75 * (math.sin(a) + math.cos(a))), (2.75 * (math.cos(b) - math.sin(b)), 2.75 * (math.sin(b) + math.cos(b)))
        out = (p[0] + q[0], 1, p[1] + q[1])
        m.towards([(p[0], 2.3, p[1]), (q[0], 2.3, q[1]), (0, 4.9, 0)], out, None, [0.86, 0.86, 1.0])
        m.towards([(p[0], 2.0, p[1]), (q[0], 2.0, q[1]), (q[0], 2.3, q[1]), (p[0], 2.3, p[1])], out)
        m.box(p[0] - 0.05, -0.2, p[1] - 0.05, p[0] + 0.05, 2.1, p[1] + 0.05, 'du')
    m.place()
    scene.taken.add(Point(x, z).buffer(3.6))

    greenery(scene, quarter, west, middle, eastern, branch)


def greenery(scene, quarter, west, middle, eastern, branch):
    """Trees and bushes. Most of the street is greener than the gardens of its houses alone would make it."""
    quarter.trees(
        # The parish house and the garden beside number 25, the churchyard, the clinic
        ('column@2.1', 238.5, 64), ('column@2', 223, 59.5), ('column@1.9', 228, 60.5), ('column@1.8', 241.5, 70), ('tall_thuja@0.8', 234.6, 38.6), ('tall_thuja@0.8', 237.4, 42.2), ('tall_thuja@0.75', 238.6, 43.4), ('rust@0.8', 216.8, 6.8),
        ('oak@1.15', 255.5, 14), ('oak@1.15', 248.5, 13), ('oak@1.15', 261, 12.5), ('column@0.6', 254.6, 22.3), ('bush@0.8', 252.5, 20.5), ('bush@0.7', 257.2, 23.6), ('oak@1.1', 237, -8), ('ash@1.1', 246, -22), ('oak', 285, -12), ('maple@1.1', 292, -4),
        ('oak@1.05', 395.5, 47.4), ('oak@1.1', 403.2, 49.2), ('maple', 412, 38), ('birch', 416, 46), ('oak@0.9', 384, 22), ('maple', 368, 24), ('spruce@0.8', 420.6, 63.5), ('fruit', 425, 100), ('spruce@1.1', 421, 96),
        # Between Podleska and the blocks
        ('willow@0.9', 475.5, 97.7), ('spruce@0.85', 463.5, 88), ('bush@2', 456.6, 88.2), ('thicket@1.3', 459.4, 90.4), ('bush@2.1', 462, 93), ('thicket@1.2', 455.8, 85.4), ('spruce@0.75', 485.6, 117), ('fruit', 460, 125), ('fruit', 477, 136), ('birch@0.9', 500.5, 119.5), ('acacia@0.75', 495.5, 116.5),
        ('birch@0.8', 505.5, 123.5), ('oak', 548, 124), ('birch', 545, 140), ('birch', 554, 110), ('acacia@1.1', 590, 120), ('maple', 584, 148), ('acacia@1.1', 578, 157), ('birch@1.1', 586.5, 160.5), ('ash@1.15', 590.5, 183.5), ('birch', 588, 137),
        # The lawns between the blocks
        ('pine@1.1', 622, 160), ('birch@1.1', 620, 148), ('birch', 634, 167), ('birch@1.1', 672, 157), ('pine', 678, 163), ('pine', 697, 150), ('maple', 648, 118), ('birch', 634, 108), ('ash', 662, 126),
        ('maple@1.1', 700, 136), ('acacia', 720, 138), ('ash@0.9', 690.6, 163.2), ('willow@0.85', 694.6, 165.4), ('acacia@0.9', 692, 154),
        # South of the road: the lane to the allotments between dark spruces and a row of red maples
        ('spruce@0.9', 640.3, 190.4), ('spruce', 649.6, 200.5), ('spruce@1.1', 643, 203), ('fir@1.1', 646.5, 208), ('ash@0.8', 651, 212), ('birch', 649, 220), ('acacia', 650.5, 229), ('ash@0.9', 646.5, 238), ('birch@1.1', 662.5, 222), ('acacia@0.9', 663.5, 236), ('ash', 662, 248), ('fruit@1.1', 675, 216), ('birch', 680, 234), ('fruit', 700, 214),
        ('fruit@1.1', 712, 230), ('fruit', 724, 210), ('fruit', 735, 254), ('fruit@1.1', 722, 268), ('fruit', 738, 276), ('fruit@1.1', 734, 283), ('fruit', 719, 283),
        # The southern branch
        ('willow@0.8', 716, 226), ('fruit', 758, 186), ('spruce@1.1', 764, 184.5), ('birch@0.9', 757.6, 192.5), ('ash@1.2', 787, 200), ('spruce@0.8', 772, 230), ('pine@0.9', 733.6, 247.4), ('thuja@1.7', 731, 249),
        # The eastern part
        ('birch@1.1', 784, 186), ('fruit@1.2', 808, 206), ('fruit@1.1', 828, 180), ('fruit', 846, 176), ('birch', 832, 150), ('spruce', 842, 156), ('fruit', 852, 170), ('pine', 878, 172), ('pine@0.9', 740.4, 246.2), ('thuja@1.7', 738.6, 250.4), ('thuja@1.6', 737.2, 251.6), ('maple', 890, 176), ('spruce@1.2', 904, 188), ('thicket', 916, 204), ('ash@1.1', 802, 156),
        ('maple', 788, 152), ('birch', 770, 152), ('fir@1.2', 829, 203), ('thicket', 834, 200))
    # Wild corners: beside the church, behind the openwork wall, along the fences of the blocks and at the end of the southern branch.
    quarter.wood(Polygon([(367, 70.5), (391.5, 77), (391, 85), (386, 92), (376, 82), (366, 76)]), 'acacia*3 ash spruce thicket*2 willow@0.8', gap=4.4, near=2.4, brush=0.9, seed='church')
    quarter.wood(middle.strip(124, 163, 7.8, 17.5), 'spruce*4 fir*2 tall_thuja*3 birch@0.8 acacia@0.8', gap=3.2, near=2.6, brush=0, seed='openwork')
    quarter.wood(middle.strip(97, 123, -15, -7.2), 'maple@0.9*4 birch thicket*2', gap=4.6, near=2.6, brush=0.4, seed='kochanowskiego')
    quarter.wood(middle.strip(56, 77, -16, -10.8), 'acacia@0.8*2 birch@0.8 thicket@1.3*2 maple@0.7', gap=3.2, near=2.6, brush=0, seed='gravel')
    quarter.wood(west.strip(168, 197, 9.6, 21), 'maple@0.8*2 acacia@0.9*2 spruce@0.8 thicket@1.2*2', gap=3.4, near=2.4, brush=0, seed='pickets')
    quarter.wood(Polygon([(722, 262), (738, 262), (738, 284), (722, 284)]), 'birch*2 acacia maple@0.9 thicket@1.3', gap=4, near=2.4, brush=0, seed='hall')
    quarter.wood(middle.strip(303, 325, -13, -7.4), 'thicket@1.3*3 maple@0.8 spruce acacia@0.9', gap=3.6, near=2.6, brush=0, seed='49')
    quarter.wood(branch.strip(106, 137, -20, -6), 'thicket@1.3*3 acacia@0.7 birch@0.8 fruit@1.2', gap=4.2, near=2.4, brush=0.8, seed='thicket')
    quarter.wood(branch.strip(83, 99, 7.2, 16), 'thicket@1.2*2 maple@0.8*2 spruce@0.8 birch@0.8 fruit@1.2', gap=3.2, near=2.4, brush=0, seed='creeper')
    for x, z, size in ((650.2, 190.6, 1.05), (646.2, 193.4, 1.2)):          # two dry spruces hang over the lane
        scene.plant('spruce', x, z, size, 0.2, tint='c8a080', force=True)
    for k in range(8):          # red-leaved maples between the lane and the path
        scene.plant('maple', 661.4 + k * 0.72, 203 + k * 5.2, 0.55, 0.3, tint='b8584a', spacing=0.2)
    for street, stations, off, kind, size, tint in (
            (eastern, (143, 150, 157), -7.0, 'fruit', 1.45, 'f060d8'), (middle, [125.5 + k * 2.6 for k in range(15)], 10.4, 'spruce', 0.85, '8fa88a'), (middle, [127 + k * 5.2 for k in range(7)], 14.0, 'maple', 0.95, '86a070'),
            (middle, [57.5 + k * 3.1 for k in range(6)], -12.2, 'ash', 0.7, 'd0a878'), (middle, [59 + k * 3.1 for k in range(6)], -15.4, 'maple', 0.8, 'c89a70'), (west, [170 + k * 2.9 for k in range(9)], 9.0, 'thicket', 0.8, None), (west, (202.2,), 8.4, 'thicket', 0.8, None), (west, (200.6,), 9.0, 'acacia', 0.6, None), (west, (198,), 11, 'maple', 0.9, '7f9a6a'),
            (middle, [303 + k * 2.4 for k in range(9)], -7.6, 'maple', 0.75, None), (branch, [11.5 + k * 1.05 for k in range(29)], 7.0, 'thuja', 1.05, None),
            (eastern, [64 + k * 1.7 for k in range(6)] + [78 + k * 1.7 for k in range(6)], -6.1, 'reeds', 0.85, 'a9b86a'), (eastern, [64.8 + k * 3.4 for k in range(3)] + [78.8 + k * 3.4 for k in range(3)], -7.0, 'grass', 1.7, '9aa65c')):
        for s in stations:
            x, z, *_ = street.at(s, off)
            scene.plant(kind, x, z, size, 0.15, tint=tint, spacing=0.1)
    for s in (107.8, 110.8, 113.9, 117.0, 120.2):          # five clipped thujas in front of number 78
        x, z, *_ = eastern.at(s, 7.4)
        scene.plant('tall_thuja', x, z, 1.35, 0.1, tint='8fae8c', tall=0.74, force=True)
    for kind, x, z, size, tint in (('oak', 645, 166.5, 0.68, '7d9468'), ('oak', 661, 160, 0.68, '7d9468'), ('willow', 757.6, 239.0, 0.95, None), ('maple', 762.8, 242.6, 0.72, 'd07a80'), ('ash', 767.6, 241.0, 1.1, None), ('spruce', 490.6, 115.6, 0.62, None), ('tall_thuja', 425.4, 70.8, 0.9, None), ('bush', 753.9, 221, 0.95, None), ('bush', 754.2, 223, 0.8, None)):
        scene.plant(kind, x, z, size, 0.2, tint=tint, force=True)
    # Clipped golden hedge blocks in the garden of number 65.
    m = scene.model('Okrzei golden hedges')
    for s in (97, 102.4, 122, 127.4):
        scene.fence(m, eastern.beside(s, s + 2.6, -8.4), 'hedge=b5a63e:1.7')
