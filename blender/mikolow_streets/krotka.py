"""ul. Krótka and ul. Kwietna: detached houses on a slope, each behind its own kind of fence.

Colours, storeys, fences and plants were noted down in Street View (December 2026); outlines come from OpenStreetMap.
"""
import random

from shapely.geometry import LineString
from shapely.ops import unary_union

from land import Street
from quarter import Quarter

BRICK_PICKETS = 'panel=Pickets:5f3a28 high=1.25 post=Brick:b8644b step=2.6 wide=0.4 tall=1.42 cap=8d4f3c base=Brick:b8644b low=0.4'
OLD_PICKETS = 'panel=Pickets:8a7f70 high=1.2 post=Concrete:a7a49b step=2.6 wide=0.12'
OLD_PICKETS_STONE = 'panel=Pickets:7d7264 high=1.25 post=SplitStone:a39b8b step=3.0 wide=0.42 tall=1.4 cap=8c877c base=SplitStone:a39b8b low=0.42'
OLD_PICKETS_GREEN = 'panel=Pickets:877b6a high=1.25 post=Plain:3f6a4c step=2.4 base=Concrete:aaa79e low=0.25'
ANTHRACITE_MESH = 'panel=Mesh:3b4045 high=1.25 post=Plain:3b4045 step=2.5 base=Concrete:b0ada5 low=0.22 gate=Bars:33383c'
SILVER_MESH = 'panel=Mesh:9da3a4 high=1.4 post=Plain:8d9394 step=2.5 gate=Bars:8d9394'
GREEN_MESH = 'panel=Mesh:3e6b4c high=1.25 post=Plain:3e6b4c step=2.5 base=Concrete:b3b0a7 low=0.25 gate=Bars:3e6b4c'
SLATS = 'panel=Slats:3b4650 high=1.35 post=Plain:33404a step=2.4 base=Concrete:aeaba3 low=0.22'
SPEARS = 'panel=BarsSpear:1f2226 high=1.35 post=Concrete:c4c0b6 step=3 wide=0.38 tall=1.45 cap=a9a59b base=Concrete:c4c0b6 low=0.35'
ORNATE = 'panel=BarsOrnate:1f2226 high=1.3 post=Plain:1f2226 step=2.2 base=Concrete:b3b0a8 low=0.3'
ANTHRACITE_PANELS = 'panel=Slats:3b4650 high=1.7 post=Plain:33404a step=2.4 base=Concrete:b3b0a8 low=0.15'
BROWN_DIAMOND = 'panel=Diamond:6d4c38 high=1.2 post=Plain:5d4030 step=2.5 base=Concrete:b0aca2 low=0.2 gate=Mesh:5d4030'

KWIETNA = {
    'bc930ad8': dict(name='Kwietna 4', floors=2, wall='Pebble:7f7668', ground_floor='Pebble:6b6a68', win='W', front='wwd/www', side='w.w/w.w', edge='2b2a29', over=0.25,
                     chimney='Brick:8e4f3e', fence=ANTHRACITE_MESH, drive='Pavers:9c978e', plants='roses*5 shrub*4 bush*2 fruit*2'),
    '8d1c0f4e': dict(name='Kwietna 6', floors=2, wall='e8dfc8', win='B', front='wdw/wlw', side='.w/w.w', edge='4d372b', over=0.4, flowers='d8343c', rail_look='Bars:3a2c26', plinth=0.8,
                     fence='panel=Slatted:26282a high=1.2 post=SplitStone:b9a489 step=3.2 wide=0.42 tall=1.4 cap=9b8b74 gate=Slatted:26282a',
                     drive='GridPavers:a3a597', plants='cone*3 roses*3 flowers*3 shrub*2 fruit'),
    'e6c47448': dict(name='Kwietna 8', floors=2, wall='d9d7d2', win='A', front='wwd/www', side='w.w/w.w', edge='c9c6bf', over=0.05, edge_height=0.2, plinth=0.6, fence=SPEARS,
                     drive='Slabs:aaa69c', path='Slabs:b0aca2', row='thuja:1.15:0.72', plants='ball*2 roses*2 shrub*3 fruit*2'),
    '6db0b7c6': dict(name='Kwietna 10', floors=2, wall='c9b8a0', win='B', roof='mono', pitch=9, roof_look='RoofSheet:5c4032', front='dww/bww', side='w./ww', over=0.5, plinth=0.7,
                     fence=ORNATE, drive='Slabs:a5a198', plants='roses*3 bush*3 fruit*2 thuja*2'),
    '54235015': dict(name='Kwietna 12', floors=2, wall='Pebble:857d70', win='W', front='wdw/wbw', side='ww/bw', edge='54402f', over=0.35, canopy='7a5a44',
                     fence='panel=Mesh:8f8a80 high=1.25 post=Plain:5a3a2c step=2.4 wide=0.08 base=Slats:c4c1b8 low=0.3 gate=Boards:5a3a2c', drive='Pavers:948e84', yard='Gravel:d2cfc6',
                     plants='ball*4 spruce shrub*3 thuja*2'),
    'd007aebf': dict(name='Kwietna 14', floors=3, wall='Pebble:9d9382', win='W', edge='54402f', over=0.3),
    'a88a953a': dict(name='Kwietna 16', floors=2.4, wall='Brick:96503c', win='W', roof='flat', knee=1.3, bands=[(2.5, 2.8, 'Brick:6f3a2c'), (5.35, 5.65, 'Brick:6f3a2c')], heads='Brick:7a3f2f',
                     front='wdw/www/sss', side='w.w/w.w/s.s', edge='6a3a2c', over=0.45, plinth=1.0, chimneys=2, chimney='Brick:7c4030',
                     fence='panel=BarsOrnate:1b1d20 high=1.25 post=Plain:1b1d20 step=2.2 base=Concrete:a5a199 low=0.25', drive='Slabs:a3a097', plants='roses*7 bush*3 shrub*3 fruit*3'),
    'b707bc93': dict(name='Kwietna 18c', floors=1.5, wall='ece6d8', roof='gable', roof_look='RoofTile:b0603c', pitch=34, roof_front='pp', roof_back='k.k', win='B'),
    'dc0dd029': dict(name='Kwietna 20', floors=2, wall='e1dac8', roof='hip', pitch=24, roof_look='RoofTile:5a4036', front='wwd/www', side='w.w/w.w',
                     fence='panel=BarsSpear:232a35 high=1.4 post=Plain:232a35 step=2.4 base=Concrete:b0ada4 low=0.2', row='tall_thuja:2.6:1.0:1.4', plants='spruce*2 pine shrub*3'),
    '52a8601f': dict(name='Kwietna sheet garage', floors=1, storey=2.35, wall='Corrugated:c9b47c', plinth=0.02, garage='c2ad76', front='g', side='', back='', roof='mono', pitch=4, fall='back',
                     roof_look='RoofSheet:6a5a42', edge='5b4c38', over=0.12, over_end=0.1, chimneys=0, canopy=None, face=108, plot=False),
    '208d8f7e': dict(name='Kwietna 5', floors=2, wall='e9e4d6', win='B', front='www/www', side='wd/ww', edge='252423', over=0.18, plinth=0.5, fence=SLATS, row='cone:1.3:0.8:0.8', yard='Pavers:a08f86',
                     drive='Pavers:a08f86', plants='roses*2 shrub*2'),
    '50fb224c': dict(name='Kwietna 5 garage', floors=2, storey=2.6, wall='ddd6c6', win='B', front='gg/bb', side='', garage='7c6048', rail_look='Boards:7a2e26', slab='Plain:6a4030', edge='39312c',
                     plinth=0.05, chimneys=0, canopy=None, plot=False),
    '7749e212': dict(name='Kwietna 5 annex', floors=2, storey=2.5, wall='d4cdbd', win='W', front='g/ww', side='', garage='d9d8d4', edge='39312c', plinth=0.05, chimneys=0, plot=False),
    '5f9740b3': dict(name='Kwietna 7', floors=2, wall='d8dade', win='W', front='gdhw/wwww', side='w.w/ww', garage='6a4632', bands=[(-0.02, 0.5, 'Brick:b5583c')], edge='54392c', over=0.4, plinth=0.15,
                     plinth_look='Brick:b5583c', door='dark', fence='panel=Mesh:3b4045 high=1.3 post=Brick:b8583c step=3 wide=0.4 tall=1.4 cap=8a4634 base=Brick:b8583c low=0.45 gate=Bars:1f2226 slide=1',
                     drive='Pavers:9a948b', yard='Pavers:a29c92', carport='b06f3a', plants='shrub*2 roses*2 bush*2'),
    '7a0e625f': dict(name='Kwietna 9', floors=3, wall='Brick:a88468', win='W', front='wdw/www/www', side='w.w/w.w/w.w', heads='c9b08e', edge='54392c', over=0.3, chimneys=2,
                     fence='panel=Boards:3f7d55 high=1.45 post=Plain:35694a step=2.4', drive='Gravel:a9a49a', plants='bush*3 fruit*2 shrub*3'),
    '20032953': dict(name='Kwietna 13', floors=1.5, wall='Brick:8f5a44', roof='gable', roof_look='RoofTile:6a4036', win='W', front='wdw', side='ww', heads='Brick:74432f', fence=OLD_PICKETS,
                     lawn='DryGrass:a5a162', drive='Grass:7c9a4c', plants='bush*5 fruit*3 thicket*2 shrub*2'),
    'c250a00d': dict(name='Kwietna 15', floors=3, wall='e6dcc0', win='W', front='nnd/nnn/nnn', side='n.n/n.n/n.n', edge='54392c', over=0.55, plinth=0.7,
                     fence='panel=Diamond:7a6f62 high=1.2 post=Plain:7a6a5a step=2.5 base=Concrete:aaa69c low=0.25 gate=Mesh:7a5a44', plants='spruce@1 cone shrub*3 bush*2 fruit', extra='blue'),
    'c87cfd23': dict(name='Stroma 10', floors=2, wall='e4d9c0', win='B', roof='hip', pitch=26, roof_look='RoofTile:6d4034',
                     fence='panel=Diamond:7b807c high=1.3 post=Concrete:a9a69d step=2.6 wide=0.1 hedge=4a6a34:2.6'),
    '1eb5b5aa': dict(name='Stroma 8', floors=2, wall='Pebble:a99f8c', edge='4d3a2e', over=0.35),
    'b8f8dd8e': dict(name='Stroma 6', floors=2, wall='dcd3bf', roof='gable', pitch=36, roof_look='RoofTile:7a4234'),
}

KROTKA = {
    'ae3f7f42': dict(name='Katowicka 34', floors=2.5, wall='Brick:7a4438', roof='gable', pitch=46, roof_look='RoofTile:463c3a', win='W', front='www/www', side='wdw/www', trim='dfe3e6', heads='Brick:633529', plinth=0.9,
                     chimneys=2, fence='panel=Mesh:6f7672 high=1.3 post=Concrete:a9a69d step=2.6 wide=0.1', plants='spruce bush*3 thicket shrub*3'),
    '5b2b5999': dict(name='Katowicka 32', floors=3, wall='Pebble:b0a48f', win='W', edge='4d3a2e', over=0.3),
    '62fb1a74': dict(name='Plebiscytowa 2', floors=2, wall='e7e0cf', win='B', roof='hip', pitch=24, roof_look='RoofTile:6d4034',
                     fence='panel=BarsOrnate:1f2226 high=1.15 post=Plaster:e6e4dd step=3 wide=0.35 tall=1.3 cap=c7c4bb base=Plaster:e6e4dd low=0.5 hedge=6d8f42:2.5', plants='fruit*3 bush*2 roses*2'),
    'e86decbe': dict(name='Krótka 2', floors=1.5, wall='Brick:7c4a3a', roof='gable', pitch=42, roof_look='RoofTile:7a2e2c', win='W', front='wdw', side='ww', fence=OLD_PICKETS_STONE,
                     plants='thicket*4 bush*4 shrub*4 fruit*2'),
    '47fe2fd5': dict(name='Krótka 5', floors=3, storey=2.7, wall='f0f0ee', win='B', front='gw/ww/ww', side='w./w./w.', garage='8d9294', plinth=0.08, bands=[(-0.02, 0.35, '45484a')], plinth_look='Plaster:45484a',
                     edge='d6d6d3', over=0.05, fence='panel=Mesh:3b4045 high=1.3 post=Plain:3b4045 step=2.5 gate=Slatted:868c8e gate_post=Plaster:a7a59f slide=1', row='thuja:0.95:0.55',
                     drive='Pavers:9b9891', yard='Pavers:9b9891', plants='ball*2'),
    '2ba8bc48': dict(name='Krótka 7', floors=3, storey=2.7, wall='f0f0ee', win='B', front='wdw/wbw/www', side='w.w/w.w/w.w', right_wall='dcc6bd', bands=[(-0.02, 0.35, '45484a')], plinth_look='Plaster:45484a',
                     plinth=0.5, edge='d6d6d3', over=0.05, fence=BRICK_PICKETS, drive='Pavers:9b9891', plants='fir@1.2 fruit*2 roses*3 shrub*3'),
    '21f279a2': dict(name='Krótka 8', floors=3, storey=2.75, wall='Brick:85503f', win='W', front='w.dw/w.ww/w.ww', left='..../w..w/w..w', right='.w.w/.w.w/.w.w', edge='5a4c44', over=0.12, chimneys=2, chimney='Brick:7a4438',
                     fence='panel=Pickets:857a6b high=1.25 post=Concrete:aba89e step=2.6 wide=0.14 gate=Bars:9ec2a4', plants='pine*2 fruit*4 bush*3 thicket shrub*3', drive='Pavers:9a958b'),
    'f4bd9f69': dict(name='Krótka 11', floors=2.5, wall='f0ebe0', win='B', roof='flat', knee=0.9, bands=[(2.45, 2.75, 'd9c4a0'), (5.25, 5.55, 'd9c4a0')], front='wwdw/wbww', side='w.w/w.w', edge='5a3f30', over=0.35,
                     fence=BRICK_PICKETS, drive='Pavers:a19a8e', plants='bush*4 shrub*5 roses*3 fruit'),
    '1b584225': dict(name='Krótka 13', floors=2.5, wall='f0ebe0', win='B', roof='flat', knee=0.5, bands=[(2.45, 2.75, 'd9c4a0'), (5.25, 5.55, 'd9c4a0')], front='gww/www', side='w.w/w.w', garage='e3e1da', edge='5a3f30', over=0.35,
                     fence='panel=Bars:8fbf9f high=1.35 post=Plain:7fae8f step=2.4 base=Concrete:b9b6ac low=0.4', plants='thicket*2 bush*4 shrub*5'),
    '8367a78e': dict(name='Krótka 13A', floors=1.5, wall='e8e4da', roof='gable', roof_look='RoofTile:55504e', pitch=36, win='A', fence=ANTHRACITE_MESH, drive='Gravel:b0aba1', carport='8b9194'),
    'da36509d': dict(name='Krótka 15A', floors=1.5, wall='ddd3c0', roof='gable', roof_look='RoofTile:7a4234', pitch=38, win='B', fence=ANTHRACITE_MESH, drive='Gravel:b0aba1'),
    '627e0cf6': dict(name='Krótka 18', floors=2, wall='Pebble:938c7f', win='W', front='wdw/wbw', side='w.w/w.w', edge='4d3a2e', over=0.3, fence=GREEN_MESH, plants='oak@0.8 pine fir fruit*3 bush*2 shrub*2'),
    'c3427a15': dict(name='Krótka 18A', floors=2, wall='Pebble:9b9384', edge='4d3a2e', over=0.25),
    '47ce0ed0': dict(name='Krótka 17', floors=1.5, wall='efece4', win='B', roof='gable', roof_look='RoofTile:7d5644', pitch=42, front='wdw', side='w.w', roof_front='D.D', roof_back='k.k', plinth=0.7,
                     fence='panel=Mesh:3b4045 high=1.3 post=Plain:3b4045 step=2.5 base=Plaster:e6e4dc low=0.5 gate=Bars:33383c', row='thuja:1.1:0.75', drive='Gravel:aaa59b', plants='shrub*3 roses*2 fruit*2'),
    '6019eedc': dict(name='Krótka 19', floors=1.5, wall='efece4', win='B', roof='gable', roof_look='RoofTile:7a4234', pitch=40,
                     fence='panel=Boards:4f3426 high=1.4 post=Brick:7e4234 step=2.6 wide=0.38 tall=1.5 cap=5c3126 base=Brick:7e4234 low=0.35', drive='Pavers:a19a8e'),
    '53186659': dict(name='Krótka 20', floors=2, wall='Pebble:a08f82', win='W', front='wwdw/wwww', side='w.w/w.w', edge='4d3a2e', over=0.3, fence=OLD_PICKETS_GREEN, plants='fruit*5 bush*2 shrub*3 spruce'),
    '6a3d1b89': dict(name='Krótka 23', floors=2, wall='Plaster:ded6c4', win='W', front='wdw/www', side='w.w/w.w', edge='57493f', over=0.2, plinth=0.7,
                     fence='panel=Diamond:7d827d high=1.0 post=Concrete:a9a69d step=2.6 wide=0.1 hedge=6b8c40:1.05', plants='bush*3 roses*4 shrub*3 fruit*2', drive='Slabs:a5a198'),
    '61ba8f58': dict(name='Krótka 30', face=18, floors=1.5, wall='f0eee8', win='B', roof='gable', roof_look='RoofTile:4f3a30', pitch=36, front='gdw', side='ww', garage='6b442f', garage_wide=True, roof_front='D.D', door='dark',
                     fence='panel=Slats:3a4046 high=1.3 post=Plain:32383d step=2.4 base=Plaster:e4e2db low=0.3 gate=Slats:3a4046 slide=1', fence_side='hedge=5b7a34:2.2', yard='Pavers:c0b08e', drive='Pavers:c0b08e',
                     row='thuja:1.1:0.8', plants='ball*3 cone*2 shrub*2'),
    'b81b5431': dict(name='Krótka 30A', floors=1, wall='f1f0ec', win='A', roof='gable', roof_look='RoofTile:3b3e42', pitch=32, front='wdww', side='ww', roof_front='k.k.k', door='dark',
                     fence='panel=Slats:33383d high=1.35 post=Plain:2c3135 step=2.4', row='thuja:1.1:0.85', drive='Pavers:8d8c89', plants='ball*2 shrub*3 young'),
    '38d81a38': dict(name='Krótka 32', floors=3, wall='Brick:9a5b45', win='W', front='wdw/www/www', side='w.w/w.w/w.w', left_wall='e5e2da', edge='57493f', over=0.2,
                     fence='panel=Boards:3b4650 high=1.7 post=Plain:33404a step=2.4', drive='Pavers:8c8980', plants='pine spruce bush*3 shrub*2'),
    '7943c9c8': dict(name='Krótka 25', floors=2, wall='Brick:9ea2a8', win='W', front='wdw/wbw', side='w.w/w.w', right_wall='f0efec', edge='43464a', over=0.25, trim='2f5a45', plinth=0.6,
                     fence='panel=Tubes:7e8487 high=1.3 post=Brick:65686d step=2.7 wide=0.4 tall=1.42 cap=4c4f53 base=Brick:65686d low=0.45', drive='Pavers:8f8e8b', plants='thuja@1.4 thuja@1.4 bush*3 shrub*3 fruit'),
    'd7065b1f': dict(name='Krótka 27', floors=2, wall='efebe2', win='B', roof='hip', pitch=24, roof_look='RoofTile:5e4034', front='wdw/wbb', side='w.w/w.w', rail_look='Pickets:6a4632',
                     fence='panel=Pickets:7a4a34 high=1.3 post=Brick:94523e step=2.6 wide=0.4 tall=1.45 cap=74402f base=Brick:94523e low=0.45', drive='Pavers:a39c90', plants='roses*3 shrub*4 fir fruit'),
    '97b7a96e': dict(name='Krótka 32a', floors=2, wall='b9b5b8', win='W', roof='mono', pitch=8, fall='right', roof_look='RoofSheet:55504e', front='wdw/www', side='w.w/w.w', over=0.45,
                     fence='panel=Pickets:6d4632 high=1.25 post=SplitStone:a29c92 step=3 wide=0.45 tall=1.4 cap=8c8880 base=SplitStone:a29c92 low=0.45', drive='Gravel:a8a49b', plants='bush*2 shrub*3 fruit'),
    'b826320a': dict(name='Krótka 29', floors=2, wall='f1f0ec', win='B', front='wwd/wbw', side='w.w/w.w', trim='b4b3b0', plinth_look='Plaster:4b4e52', bands=[(-0.02, 0.4, '4b4e52')], edge='3f4246', over=0.25,
                     fence='panel=BarsSpear:16181a high=1.4 post=Plain:16181a step=2.4 base=Brick:8f5040 low=0.4', drive='Pavers:a39a92', plants='ball*3 cone roses*3 shrub*2'),
    '399729c8': dict(name='Krótka 31', floors=2.5, wall='Pebble:b9ab8c', win='W', roof='flat', knee=0.9, front='wwd/wbw', side='w.w/w.w', edge='54402f', over=0.35, fence=BROWN_DIAMOND, drive='Slabs:a19d93',
                     plants='bush*3 roses*2 shrub*3 fruit*2'),
    '909e8db4': dict(name='Krótka 34', floors=3, storey=2.9, wall='Brick:8f5440', win='W', front='nnwdwnn/nnwwwnn/nnwwwnn', side='n.w.n/n.w.n/n.w.n', window_width={'w': 1.2}, heads='Brick:74412f', edge='4e4038', over=0.25,
                     chimneys=3, chimney='Brick:7a4030', plinth=0.9, door='block', fence='panel=Bars:4f7a58 high=1.4 post=Plain:47704f step=2.4 hedge=5a7c36:1.3 gate=Bars:4f7a58 slide=1', drive='Asphalt:8d8b87',
                     plants='shrub*3 oak@0.8 bush*2'),
    'ad4cb902': dict(name='Krótka 33', floors=2, wall='e2dccd', roof='gable', roof_look='RoofTile:6d4034', reach=30,
                     fence='panel=Boards:6a4a36 high=1.5 post=Plaster:e6e3da step=3.4 wide=0.45 tall=1.65 cap=b9b5aa hedge=4c6b38:1.7', plants='fruit*5 thicket*3 bush*3 spruce'),
    '3ab3ffcf': dict(name='Krótka 35', floors=3, wall='Pebble:c9c2b3', win='W', front='wdw/wbw/wbw', side='w.w/w.w/w.w', rail_look='Boards:a9834e', edge='54402f', over=0.4,
                     fence='panel=Diamond:6d4c38 high=1.3 post=Plain:5d4030 step=2.5 hedge=557a36:2.5 gate=Boards:5d4030', drive='Slabs:a7a399', plants='roses*2 bush*2 fruit*2'),
    'a7c7dbd8': dict(name='Krótka 40', floors=2, wall='Brick:9a5f49', win='W', front='wdw/wbw', side='w.w/w.w', edge='4e4038', over=0.25, rail_look='Bars:4d7a56',
                     fence='panel=Bars:202327 high=1.4 post=Plain:202327 step=2.4', row='tall_thuja:1.5:0.8:1.2', drive='Gravel:a39f95', plants='bush*2 shrub*3 fruit*2'),
    'e5257e5c': dict(name='Krótka 38', floors=2, wall='Brick:9a5f49', win='W', roof='gable', roof_look='RoofTile:6a4036'),
    '614f695b': dict(name='Krótka 42', floors=2, wall='Plaster:8a7d70', win='W', front='wwdw/wwww', side='w.w/w.w', edge='5e5148', over=0.7, plinth=0.7, fence=GREEN_MESH, plants='spruce@1.15 spruce@1.05 shrub*3 fruit*3 bush',
                     drive='Slabs:a5a197', reach=30),
    '021d2f38': dict(name='Krótka 37', floors=2, wall='e6dfcc', win='B', front='wwdww/bbbbb', side='w.w/w.w', rail_look='Panel:d3d8d9', edge='4a342a', over=0.7, edge_height=0.22, plinth=0.3, reach=30,
                     fence='panel=Pickets:7a4334 high=1.15 post=SplitStone:d8d3c5 step=3.2 wide=0.55 tall=1.4 cap=bdb8aa base=SplitStone:d8d3c5 low=0.3', drive='Pavers:b0a898', carport='6a4a36', plants='spruce@1.1 fruit*4 thicket*2 bush*2 roses*2'),
    'c0170ffa': dict(name='Krótka 39', floors=2, wall='f1f0ec', win='W', roof='hip', pitch=20, roof_look='RoofTile:2f3032', front='wwd/wbw', side='w.w/w.w', roof_front='p', over=0.7,
                     fence='panel=Lattice:e6e3da high=1.2 post=Plaster:e8e6de step=2.6 wide=0.32 tall=1.35 cap=c9c6bd base=Plaster:e8e6de low=0.35 gate=BarsOrnate:c2a75a', drive='Pavers:a8a198', plants='roses*4 ball*3 shrub*3'),
    '650d0687': dict(name='Krótka 39 garage', floors=1, storey=2.7, wall='e9e2d0', front='g.g', side='', garage='d9d4c8', edge='4a4540', plinth=0.05, chimneys=0, plot=False),
    'eeddc9fc': dict(name='Krótka 41', floors=2, wall='efeadd', win='B', roof='gable', roof_look='RoofTile:4a3a34', pitch=30, front='wdw/wbw', side='ww/ww',
                     fence='panel=Slats:2f3338 high=1.3 post=Plain:282c30 step=2.4 base=Concrete:d8d6cf low=0.3', row='thuja:2.4:1.05', drive='Pavers:a39e95', plants='roses*2 shrub*3'),
    'baf1f07a': dict(name='Krótka 43 garages', floors=1, storey=2.7, wall='cbbfa8', front='g.g', side='', garage='8f735f', garage_boards=True, edge='54402f', plinth=0.05, chimneys=0, plot=False),
    '786c63ae': dict(name='Krótka 43', floors=2, wall='Pebble:b3a78f', win='B', front='wdw/wbw', side='w.w/w.w', edge='54402f', over=0.35,
                     fence='panel=BarsOrnate:7b4a3a high=1.25 post=Plain:7b4a3a step=2.2 base=Concrete:b0aca3 low=0.25', row='tall_thuja:1.5:0.95:1.2', drive='Concrete:a9a59c', plants='bush*2 shrub*2'),
    '1940ad94': dict(name='Krótka 46', floors=2, wall='e9e0cc', win='B', roof='hip', pitch=24, roof_look='RoofTile:7a4234', reach=34,
                     fence='panel=Pickets:a8694a high=1.2 post=Brick:b5502f step=3 wide=0.42 tall=1.5 cap=a9a7a2 base=Concrete:b3b0a7 low=0.25 gate=Bars:1f2226', drive='Pavers:9d988e', open=1.0,
                     plants='birch*2 thuja*4 thicket fruit*3 shrub*3'),
    'bb06d0b1': dict(name='Krótka 48', floors=2, wall='a59f90', win='W', roof='mono', pitch=6, fall='right', roof_look='RoofSheet:5c5752', front='gdw/www', side='w.w/w.w', garage='6a4632', over=0.2,
                     fence='panel=PicketsArch:4a3630 high=1.35 post=SplitStone:d6c9ab step=2.3 wide=0.4 tall=1.45 cap=b9ad90 base=SplitStone:d6c9ab low=0.4', drive='Pavers:a29c91', plants='acacia ball*2 shrub*3 roses*2'),
    '4d43b45e': dict(name='Krótka 50', floors=2, wall='3a4356', win='A', front='wdw/wbw', side='w.w/w.w', edge='2a2f3a', over=0.05, fence='panel=Mesh:5c6872 high=1.4 post=Plain:5c6872 step=2.5', drive='Gravel:b0aca3',
                     plants='young*2 shrub*3', lawn='Grass:86a35a'),
    '76881b4d': dict(name='Krótka 52', floors=2, wall='9b9da0', win='A', roof='mono', pitch=8, roof_look='RoofSheet:3e4144', front='gdw/www', side='w.w/w.w', garage='4a4d50', over=0.15,
                     fence='panel=Mesh:5c6872 high=1.4 post=Plain:5c6872 step=2.5', drive='Gravel:b0aca3', plants='young*2 shrub*2'),
}


def build(scene):
    krotka = Street('Krótka', [(247.8, -695.6), (260.8, -691.7), (452.1, -628.6), (651.7, -562.7), (709.7, -507.6)])
    kwietna = Street('Kwietna', [(452.1, -628.6), (384.3, -420.3)])
    lanes = [([(470.9, -619.5), (450.05, -559.77), (449.48, -555.38), (450.82, -551.36), (457.51, -547.54)], 3.0, 'Gravel:a8a49a'),
             ([kwietna.at(163, 3.4)[:2], kwietna.at(164, 22)[:2], kwietna.at(170, 36)[:2]], 2.8, 'Gravel:aba79c')]
    layby = [(krotka.strip(466, 498, -7.2, -3.0), 'Gravel:a5a196')]
    quarter = Quarter(scene, 'Krótka and Kwietna', [krotka, kwietna], {**KWIETNA, **KROTKA}, reach=58, lanes=lanes, forecourts=layby, without=['b771b26f'])
    quarter.raise_houses()
    quarter.lay_out(defaults=lambda h: ANTHRACITE_MESH if h.poly.distance(krotka.line) > 45 else OLD_PICKETS)

    verges = scene.model('Krótka verges', 'ground')
    north = unary_union([krotka.strip(12, 195, -9, 0), krotka.strip(215, 415, -9, 0)])
    west = krotka.strip(12, 78, 0, 9)
    quarter.edge_strips(verges, [(north, 'Pavers:9d9a92'), (west, 'Pavers:a19d94'), (kwietna.strip(70, 118, -9, 0), 'Pavers:ab9f90')])
    quarter.kerbs()
    odd_corners(scene, quarter, krotka, kwietna)

    # Wooden poles stand on the south side of Krótka; in Kwietna the street lamps hang on concrete ones.
    quarter.poles('pole_wood', krotka, [30, 66, 104, 141, 176], 4.9)
    for house, pole in (('e86decbe', 1), ('21f279a2', 2), ('2ba8bc48', 2), ('f4bd9f69', 3), ('627e0cf6', 3), ('47ce0ed0', 4)):
        quarter.drop(house, pole)
    quarter.poles(['pole_concrete', 'pole_wood'], krotka, [212, 246, 280, 316, 352, 390, 428, 466, 497], -4.2)
    for house, pole in (('6a3d1b89', 0), ('7943c9c8', 1), ('b81b5431', 1), ('d7065b1f', 2), ('b826320a', 2), ('399729c8', 3), ('909e8db4', 3), ('3ab3ffcf', 4), ('614f695b', 4), ('021d2f38', 5), ('c0170ffa', 6)):
        quarter.drop(house, pole)
    quarter.poles('pole_concrete', kwietna, [26, 62, 98, 134, 170, 204], -4.8)
    for house, pole in (('61ba8f58', 0), ('bc930ad8', 0), ('8d1c0f4e', 1), ('e6c47448', 1), ('208d8f7e', 2), ('6db0b7c6', 2), ('54235015', 3), ('7a0e625f', 3), ('a88a953a', 4), ('c250a00d', 4), ('dc0dd029', 5)):
        quarter.drop(house, pole)

    rng = random.Random('krotka')
    quarter.kerbside(krotka, (92, 99, 122, 154, 247, 262, 305, 372, 404), -4.0, rng)
    quarter.kerbside(krotka, (40, 131, 236, 322), 4.0, rng)
    quarter.kerbside(kwietna, (56, 104, 118, 150), -4.0, rng)
    quarter.kerbside(kwietna, (88, 128, 196), 4.0, rng)
    x, z, ux, uz = kwietna.at(58, 4.4)
    scene.put('sign_warning', x, z, 0.0)
    for k in range(6):          # wheeled bins of the tenement at Krótka 34
        x, z, ux, uz = krotka.at(289 + k * 0.72, 5.6)
        scene.put('bin', x, z, 0.32, 1.0, ['4c5a44', '3f6a4c', '6a5a3a', '4a4d50'][k % 4])


def odd_corners(scene, quarter, krotka, kwietna):
    """What belongs to no garden: the orchard without a house, the hedge at the end of Kwietna, the wild end of Krótka."""
    fence = scene.model('Krótka fences')
    rng = random.Random('odd corners')
    scene.fence(fence, krotka.beside(373, 407, 5.4), 'panel=Diamond:6d4c38 high=1.1 post=Plain:5d4030 step=2.5')
    for kind, s, off, size in (('oak', 378, 7.6, 0.62), ('fruit', 385, 10, 1.1), ('fruit', 393, 9, 1.0), ('fruit', 401, 11, 1.1), ('fruit', 381, 16, 1.0), ('fruit', 390, 17, 1.15), ('fruit', 399, 19, 1.0), ('spruce', 386, 26, 0.8),
                               ('fir', 395, 27, 1.1), ('thicket', 404, 15, 0.8), ('bush', 389, 7, 1.0), ('bush', 397, 6.9, 0.9), ('shrub', 383, 6.8, 1.0), ('shrub', 403, 7, 1.1)):
        x, z, *_ = krotka.at(s, off)
        scene.plant(kind, x, z, size, 0.4, spacing=0.3)
    # Opposite Kwietna 6 a tall panel fence follows the long hedge; two carports stand behind it.
    for s0, s1 in ((47.5, 59.6), (65.6, 69.6)):
        scene.fence(fence, kwietna.beside(s0, s1, -5.3), ANTHRACITE_PANELS)
    scene.fences.gate(fence, kwietna.at(59.6, -5.3)[:2], kwietna.at(65.6, -5.3)[:2], ANTHRACITE_PANELS)
    ground = scene.model('Kwietna yard', 'ground')
    yard = kwietna.strip(59.8, 65.4, -15.6, -3.6)
    scene.pave(ground, yard, 'Pavers:948f84', 0.045)
    scene.taken.add(yard)
    for s in (61.0, 64.3):
        scene.carport(LineString([kwietna.at(s, -7)[:2], kwietna.at(s, -15.6)[:2]]), 'a8784c')
    for kind, s, off, size in (('pine', 52, -9.5, 1.05), ('spruce', 55, -14, 0.8), ('bush', 49, -7, 1.0), ('bush', 57, -7.2, 0.9), ('shrub', 54, -6.6, 1.1), ('thuja', 67.4, -7, 0.9), ('thuja', 68.4, -7.1, 0.8)):
        x, z, *_ = kwietna.at(s, off)
        scene.plant(kind, x, z, size, 0.3, spacing=0.3)
    # Wild shrubs behind the lay-by and a panel fence at the very end.
    scene.fence(fence, krotka.beside(480, 503, -8.2), 'panel=Openwork:8f8c84 high=1.8 post=Concrete:88857c step=2.5 wide=0.14')
    for s in range(462, 504, 5):
        for off, kinds in ((-10.2, ('thicket', 'thicket', 'bush')), (-14.0, ('ash@0.75', 'acacia@0.8', 'birch@0.9', 'thicket'))):
            x, z, *_ = krotka.at(s + rng.uniform(-1.4, 1.4), off + rng.uniform(-1.2, 1.2))
            kind, _, size = rng.choice(kinds).partition('@')
            scene.plant(kind, x, z, float(size or 1) * rng.uniform(0.85, 1.15), 0.5, spacing=0.35)
    # The overgrown hedge at the south end of Kwietna, and walnut trees along the lane beside the sheet garage.
    line = kwietna.beside(186, 207, -5.3)
    if not scene.land.on_road.intersects(line.buffer(0.5)):
        scene.fences.hedge(fence, line, '4a6a34', 3.1, 1.3, loose=0.16)
        scene.taken.add(line.buffer(0.7))
    for kind, s, off, size in (('oak', 171, 14, 0.6), ('oak', 173, 25, 0.66), ('fruit', 158, 24, 1.1), ('thicket', 168, 30, 0.9), ('bush', 169.5, 10, 0.9)):
        x, z, *_ = kwietna.at(s, off)
        scene.plant(kind, x, z, size, 0.3, spacing=0.3)
    # The zebra crossing over ul. Katowicka, its yellow and black rail and the birches on the meadow opposite.
    katowicka = Street('Katowicka', [(222.6, -629.4), (236.7, -657.7), (247.8, -695.6), (277.5, -834.1)])
    s, _ = katowicka.locate(249.6, -704)
    quarter.crossing(katowicka, s, 4.2, ground=None)
    scene.fence(fence, katowicka.beside(s + 4, s + 20, 7.0), 'panel=Tubes:d9b12e high=1.05 post=Plain:2b2b2b step=2 wide=0.07')
    for x, z, size in ((233, -712, 1.0), (229, -704, 0.85), (236, -722, 1.1), (226, -692, 0.9)):
        scene.plant('birch', x, z, size, 0.5, spacing=0.3)
