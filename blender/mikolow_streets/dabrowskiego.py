"""ul. Dąbrowskiego: terraces of flat-roofed houses, each painted in a colour of its own, and older houses in gardens.

Colours, fences and hedges were noted down in Street View (September 2026); outlines come from OpenStreetMap.
"""
import random

import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import dabrowskiego_16_3 as white_house
from houses import awning, front_gable, garage_frame, ivy, outer_stairs, vents, windows
from land import Street
from quarter import Quarter

BRICK_ARCHED = 'panel=PicketsArch:3f2e27 high=1.35 post=Brick:b5533c step=2.6 wide=0.4 tall=1.5 cap=b8674a base=Brick:b5533c low=0.4'
BRICK_IRON = 'panel=Bars:1f2226 high=1.35 post=Brick:b0583c step=2.6 wide=0.4 tall=1.45 cap=a8553a base=Brick:b0583c low=0.45'
DARK_BRICK_IRON = 'panel=Bars:1f2226 high=1.2 post=Brick:8a4a3a step=2.8 wide=0.42 tall=1.4 cap=7a4436 base=Brick:8a4a3a low=0.3'
BRICK_DARK_PICKETS = 'panel=Pickets:3a2f2a high=1.0 post=Brick:bd5a3a step=2.6 wide=0.45 tall=1.3 cap=c8785a'
STONE_PICKETS = 'panel=Pickets:b0562f high=1.35 post=SplitStone:a09a90 step=2.8 wide=0.42 tall=1.42 cap=8d8a82 base=SplitStone:a09a90 low=0.15'
WHITE_BRICK_PICKETS = 'panel=Pickets:5f4232 high=1.2 post=Brick:d9d4c8 step=2.6 wide=0.4 tall=1.4 cap=b8b2a6 base=Brick:d9d4c8 low=0.4'
SAND_BOARDS = 'panel=Slats:4e372b high=1.4 post=SplitStone:c9a56b step=2.6 wide=0.42 tall=1.5 cap=b08c58 base=SplitStone:c9a56b low=0.4'
BLUE_PICKETS = 'panel=Pickets:5a6470 high=1.05 post=Plain:4c5560 step=2.4'
GREY_SLATS = 'panel=Slats:b9bcbc high=1.4 post=Brick:b8623f step=2.6 wide=0.4 tall=1.5 cap=8f4b35 base=Brick:b8623f low=0.35'
DARK_SLATS = 'panel=Slats:4d5a5e high=1.2 post=Plain:3f4a4e step=2.4'
BLUE_SLATS = 'panel=Slats:566270 high=1.35 post=Plain:4c5660 step=2.4'
BROWN_SLATS = 'panel=Slats:4a3a32 high=1.4 post=Plain:3a2e28 step=2.4'
BLACK_BARS = 'panel=Bars:1f2226 high=1.2 post=Plain:1b1d20 step=2.4 base=Plaster:dcdad4 low=0.35'
IRON_ARCHES = 'panel=BarsOrnate:3a4a42 high=1.25 post=Plain:2f3a34 step=2.6 base=Concrete:b3b0a8 low=0.15'
YELLOW_BRICK = 'panel=Pickets:5a3f30 high=1.35 post=Brick:c08a4a step=2.6 wide=0.4 tall=1.48 cap=8f6438 base=Brick:c08a4a low=0.5'
LOW_HEDGE = 'hedge=48683a:0.95'
CLIPPED = 'hedge=48683a:1.2'
PICKETS_AND_THUJAS = 'panel=Pickets:3f332c high=1.2 post=Plain:332822 step=2.4 hedge=6b8a3c:2.7:0.2'
GREEN_MESH = 'panel=Mesh:3e6b4c high=1.25 post=Plain:3e6b4c step=2.5'
# What the gardens behind the terraces show to the lane south of them.
WILD_HEDGE = 'hedge=5f7d38:3.6:0.16'
RED_BOARDS = 'panel=Boards:7a3229 high=1.55 post=Plain:5e2a24 step=2.4 green=4c6b38'
BRICK_BOARDS = 'panel=Slats:b5654f high=1.75 post=Plain:8a4636 step=2.4 green=6f8a42'
WHITE_PICKETS = 'panel=Pickets:e6e3da high=1.0 post=Plain:dcd9d0 step=2.4 hedge=6b8a4a:1.5:0.15'
BROWN_BOARDS = 'panel=Boards:5a4a3e high=1.5 post=Plain:4a3c32 step=2.4 base=Plaster:dcd8ce low=0.25 green=5d7a3a'

SETTS, RED_PAVERS, GREY_PAVERS, DARK_PAVERS = 'Setts:b0a78c', 'Pavers:a5705f', 'Pavers:a29d94', 'Pavers:868079'


def unit(number, wall, fence, behind=WILD_HEDGE, tiled=None, extras=(), **more):
    """One house of a terrace: the garage stands forward and a little taller, the door is in the half that stands back,
    beside a low window. Where the garage has become a room, it has a large window instead of the door."""
    spec = dict(name=f'Dąbrowskiego {number}', floors=2, storey=2.75, wall=wall, win='B', roof='flat', raised=0.45, fronts=('g/W', 'rd/rn'), back='bw/ww', side='.n/w.', edge='2f2b29', over=0.13, plinth=0.3,
                chimneys=1, garage='4a3f3c', face=0, fence=fence, fence_side=behind, drive=GREY_PAVERS, path=GREY_PAVERS, reach=26, sides=GREEN_MESH, plants='shrub*3 roses ball bush*2 fruit', canopy='6a5a50', open=0.35, extras=[vents])
    if tiled:          # tiles hung around the edge of the roof
        spec.update(roof='skirt', roof_look='RoofTile:' + tiled, raised=None, knee=0.45, soffit='4a3a30', skirt_height=0.9, extras=[])
    spec['extras'] = [*spec['extras'], *extras]
    return {**spec, **more}


ROOM = ('W/W', 'rd/rn')          # no garage any more
TILED_DOOR = dict(canopy='RoofTile:7a4636', canopy_depth=1.3)

LOOKS = {
    # Terrace 12
    '72817536': unit('12/1', 'e0cc92', BRICK_ARCHED, drive=RED_PAVERS, garage='6a4a36', plants='thicket@0.7*2 shrub*3 fruit bush'),
    'df78e715': unit('12/2', '9b9ca9', BRICK_IRON, garage='3d3f45', behind=RED_BOARDS),
    'fd454de0': unit('12/3', 'e0b26c', 'none', yard=GREY_PAVERS, garage='6a3f34', plants='shrub*3 bush fruit*2'),
    '07ac73ed': unit('12/4', 'e4e4e0', 'none', yard='Pavers:93867e', garage='6b4a42', behind=RED_BOARDS, plants='shrub*2 fruit*2 bush'),
    '006762b9': unit('12/5', '8f95a3', 'none', fronts=ROOM, yard=GREY_PAVERS, plants='ball*2 fruit bush'),
    'f3b5f819': unit('12/6', 'dcdce2', 'panel=Bars:1f2226 high=1.5 post=Brick:c29a5c step=2.8 wide=0.42 tall=1.6 cap=8f6438', win='A', fronts=('W/W', 'gdr/Wnr'), side='w.w/w.w', garage='6a4a42',
                     drive='Asphalt:7d7c78', gates=False, border=0, plants='fruit*3 bush*2 spruce'),
    # Terrace 14, and the house between it and terrace 16
    '1bf1ac59': unit('14/1', '9fa6ba', 'none', garage='eceeee', yard=SETTS, yard_wide=9.5, drive=SETTS, path=SETTS, side='w.n/w.w', border=0, plants='fruit*2 bush'),
    'f2d6f5cb': dict(name='Dąbrowskiego 14/1 garage', floors=1, storey=2.6, wall='9fa6ba', front='g', side='', back='', garage='eceeee', edge='4a4c55', over=0.1, chimneys=0, plot=False, face=0),
    'e129a69a': unit('14/2', 'Pebble:aaa79e', 'hedge=3f5a2c:1.6', garage='b06a34', garage_boards=True, drive='Slabs:9d9a8c', gates=False, plants='bush*2 shrub*2 fruit'),
    '6f9a4ea6': unit('14/3', 'e3b878', 'hedge=4a7034:1.1', fronts=ROOM, bands=[(4.75, 9.0, 'd49a90')], gates=False, plants='cone@1.2 shrub*3 fruit bush*2', **TILED_DOOR),
    'edb3e939': unit('14/4', '8ed488', 'hedge=3f5a2c:1.2', garage='5a2a26', drive=DARK_PAVERS, gates=False),
    'f3b50ed4': unit('14/5', 'a28d83', 'panel=Slats:3a3433 high=1.1 post=Brick:9a6248 step=5 wide=0.5 tall=1.4 cap=8a5642', garage='4a3a36', drive=DARK_PAVERS, open=1.0),
    '23432f55': unit('14/6', 'c95a56', 'none', fronts=ROOM, win='W', bands=[(4.75, 9.0, 'ccd0d4')], yard='Pavers:9aa0a8', plants='fruit*2 bush'),
    '026280e0': dict(name='Dąbrowskiego 14/6 garage', floors=2, storey=2.75, wall='c95a56', win='W', front='Dg/ww', side='', back='ww/ww', garage='eceeee', door='dark', canopy=None, edge='3a3536', over=0.13, plinth=0.2, chimneys=0, face=0, plot=True,
                     fence='none', sides='none', yard=GREY_PAVERS, reach=26, border=0, plants='fruit bush'),
    # Terrace 16
    '1ab70fbe': unit('16/1', 'e9eaec', BLACK_BARS, win='A', tiled='3f3b3c', skirt_height=0.6, plants='ball*2 shrub*2 bush'),
    '69a6ca09': unit('16/2', 'd08a78', WHITE_BRICK_PICKETS + ' green=8a4a34', tiled='4e382e', win='W', garage='5a4a44', plants='shrub*2 bush', flush=('right',)),
    'dabrowskiego-16-3': white_house.description(unit),
    '4814cf0c': unit('16/4', 'Pebble:c8c4b6', 'none', garage='4a3a32', garage_boards=True, drive='none', path='none', canopy=None, plants='shrub*2 fruit bush', raised=None, knee=0.5, edge_height=0.14),
    # Terrace 18
    'f6750bfb': unit('18/1', 'cfa88f', DARK_BRICK_IRON, behind='hedge=8aa04a:1.4', tiled='4a3830', garage='6a4636', carport='8a5a3a'),
    'cd121176': unit('18/2', 'b5a988', STONE_PICKETS, behind=PICKETS_AND_THUJAS, door='white', plants='ball@2.2 shrub*3 fruit bush'),
    '5383adaf': unit('18/3', 'a0403a', BROWN_SLATS, behind=PICKETS_AND_THUJAS, win='W', garage='5a3a2e', plants='ball@2.0 cone*2 shrub*2 bush'),
    '41bbf129': unit('18/4', 'eceff2', IRON_ARCHES, behind=CLIPPED, tiled='3a3735', skirt_height=0.7, win='A', garage='4a5058'),
    '1024a1b2': unit('18/5', 'd8a440', 'panel=Tubes:8a8d8f high=0.3', behind=CLIPPED, gates=False, garage='5a4a40', plants='shrub*6 roses*2 bush*2 fruit'),
    '5f525bcf': unit('18/6', 'd9a75c', BRICK_IRON, behind=CLIPPED, fence_clear=4, side='.../...', fronts=('f/W', '.r.d/.r.r'), extras=[outer_stairs('front', 'c8c4ba', '4a4038', at=0.84, flights=(-1,), rail='c8c4ba')], plants='shrub*3 fruit*2 bush*2 roses'),
    # Terrace 20; the map leaves out its last house
    '1e94503b': unit('20/1', 'e6e4dc', 'none', tiled='45302c', garage='7a4f34', garage_boards=True, side='w.n/w.w'),
    'ff53b98d': unit('20/2', 'Pebble:b0aca2', BRICK_DARK_PICKETS, tiled='45302c', garage='a8705a', extras=[garage_frame('Brick:b0583c')], **TILED_DOOR),
    '3c17bcda': unit('20/3', 'd9a868', LOW_HEDGE, tiled='45302c', gates=False, plinth_look='Brick:3f3634', plants='column@0.5 shrub*2 fruit bush*2', **TILED_DOOR),
    'f6506907': unit('20/4', 'eceae4', LOW_HEDGE, tiled='45302c', garage='4a342a', garage_boards=True, gates=False, flowers='d8445a'),
    'terrace-20-5': unit('20/5', 'eceae4', LOW_HEDGE, tiled='45302c', fronts=ROOM, side='', drive='none', gates=False, plants='shrub*4 ball*2 fruit bush'),
    '4ed1fc74': dict(name='Dąbrowskiego transformer', floors=1, storey=2.7, wall='e0ba84', front='dD', side='', back='', door='steel', canopy=None, edge='9a9da0', over=0.35, chimneys=0, plot=False, face=0),
    '3a33dfd2': dict(name='Dąbrowskiego garages', floors=1, storey=2.5, wall='8f8f88', front='gg', side='', back='', garage='2f4a3c', edge='b5b8b8', over=0.3, chimneys=0, plot=False, face=90),
    # Terrace 9
    '42b9a707': unit('9/1', 'b59f8c', SAND_BOARDS, garage='6a4636'),
    '1b0dd59a': unit('9/2', 'd3d0bd', BLUE_PICKETS, win='A', garage='6a6a68', behind=BRICK_BOARDS, plants='shrub*5 roses ball fruit bush'),
    'f63b04da': unit('9/3', 'd8d3b8', 'none', fronts=('W/W', '.d/.n'), win='W', yard=RED_PAVERS, extras=[ivy('front', 0.42)], behind=BRICK_BOARDS, **TILED_DOOR),
    '86dc0322': unit('9/4', '8f9db2', DARK_SLATS, tiled='6e3436', behind=WHITE_PICKETS),
    '671047ef': dict(name='Dąbrowskiego annex', floors=1, storey=2.9, wall='d3cdc0', win='W', front='', side='w', back='bw', edge='3a332e', over=0.15, chimneys=0, plot=False),
    '69f48543': dict(name='Dąbrowskiego annex east', floors=1, storey=2.9, wall='d9d4c8', win='W', front='', side='w', back='wb', edge='3a332e', over=0.15, chimneys=0, plot=False),
    # Terrace 11
    'c0e9c082': unit('11/1', 'b3bcc8', GREY_SLATS, tiled='6e3436', ground_floor='929ca8', fronts=ROOM, drive='none', win='W', behind=WHITE_PICKETS),
    '931816ce': unit('11/2', 'a83c3c', BLUE_SLATS, tiled='6e3436', win='W', behind=BROWN_BOARDS),
    '3d692b9f': unit('11/3', 'd6c09a', 'none', tiled='4a4044', path='Slabs:9d9a90', behind=BROWN_BOARDS, plants='thicket@0.8 shrub*3 fruit bush*2'),
    '0094a621': unit('11/4', 'd0b888', 'none', tiled='4a4044', behind=BROWN_BOARDS, plants='thicket@0.8 shrub*2 fir fruit'),
    'e9e6ae86': unit('11/5', 'd2a58c', YELLOW_BRICK, front='rdrg/rrWr', fronts=(), raised=None, back='wbww/wwww', side='.../...', fence_clear=4, garage='6a4a36', plinth=0.5, plinth_look='Plaster:7a3a30', extras=[windows('right', 'WinB3', [(0.28, 2.3, 1.2, 2.0), (0.52, 1.6, 1.0, 2.1), (0.68, 0.8, 0.8, 2.2)])], plants='tall_thuja@1.2*2 spruce@0.9 shrub*4 fruit*2 bush*2', behind=BROWN_BOARDS),
    # Houses in gardens
    'c6a2e28c': dict(name='Dąbrowskiego 8', floors=1.5, wall='f0ede2', roof='hip', pitch=36, roof_look='RoofTile:a8523c', win='B', front='wwd.ww', side='ww', back='wwbw', roof_front='....pp', canopy=None, edge='6a3a2c', soffit='6a4a3a', chimneys=2,
                     extras=[front_gable(0.42, 1.9, 1.3, 1.5, '4a342a')], fence=GREEN_MESH + ' base=Concrete:b0ada4 low=0.2', plants='fruit@1.1*4 ball@1.3*3 roses*2 shrub*2 bush*2', drive=GREY_PAVERS),
    '8ab7a348': dict(name='Dąbrowskiego 8a', floors=1, storey=3.0, knee=0.2, wall='bfd2c6', roof='hip', pitch=30, roof_look='RoofTile:a8523c', win='B', front='wwg', side='w.w', back='bw', garage='7fae8a', edge='6a3a2c', soffit='6a4a3a', chimneys=1,
                     extras=[front_gable(0.4, 1.7, 0.5, 1.1)], fence='panel=Boards:7a5844 high=1.3 post=Brick:a8483c step=2.8 wide=0.42 tall=1.45 cap=8f4438 base=Brick:a8483c low=0.3', plants='ball*2 shrub*3 bush*2', drive=RED_PAVERS, plinth=0.3),
    'e736d55f': dict(name='Dąbrowskiego 6', floors=2.5, wall='f0dfc4', left_wall='f3ecdc', bands=[(0.0, 4.6, 'dc9f8a')], roof='gable', pitch=28, roof_look='RoofTile:4a4c50', win='B', front='g.w/b.w', side='s.s/w.w', back='wbw/www', roof_front='.E.', rail_look='RailingOrnate:5a4032', garage='4a3a34', edge='3f3d40',
                     over=0.7, fence='panel=Slats:777d80 high=1.4 post=Plain:4a4f52 step=2.4', plants='column@0.8*2 shrub*4 fruit*2 cone*2', drive='Asphalt:8d8b86', plinth=0.3),
    '4973bd6e': dict(name='Dąbrowskiego 4', floors=2, wall='eeece6', win='B', front='WWd/lW', side='w.w/w.w', back='www/www', edge='232222', over=0.12, canopy=None, rail_look='Plaster:eeece6', plinth=0.7, extras=[awning('front', 0.02, 0.62, 'RoofTile:5e4236')],
                     fence='panel=Diamond:26282a high=1.25 post=Plain:1f2224 step=2.4 base=Concrete:a9a69e low=0.3', plants='roses*5 flowers*4 shrub*6 bush*3 fruit*2'),
    'a59d97a0': dict(name='Dąbrowskiego 2', floors=2, wall='eceae4', left_wall='d9c98a', right_wall='d9c98a', win='B', front='wdww/wwbw', side='w.w/w.w', back='wwbw/wwww', edge='3a332e', over=0.25, plinth=0.6, face=90,
                     fence='panel=Diamond:26282a high=1.2 post=Plain:1f2224 step=2.4 base=Concrete:a9a69e low=0.3', plants='fruit*3 shrub*4 roses*3 spruce bush*2', drive=GREY_PAVERS),
    'a9ff2e14': dict(name='Dąbrowskiego 1', floors=2, wall='Plaster:b5b2aa', win='W', roof='mono', pitch=8, roof_look='RoofSheet:3f3a37', front='wdw/wbw', side='w.w/w.w', edge='2f2b29', plinth=0.7,
                     fence='panel=Bars:1f2226 high=1.3 post=Plain:1b1d20 step=2.3 base=Concrete:a7a49b low=0.4 hedge=5f7d38:1.5', plants='fruit*3 bush*3 shrub*3 spruce', drive=GREY_PAVERS),
    'b349e226': dict(name='Dąbrowskiego 3', floors=2, wall='eeebe4', win='B', roof='gable', pitch=12, roof_look='RoofSheet:3c3532', front='wbdw/wbbw', side='w.w.w/w.w.w', rail_look='Boards:6a4632', edge='2f2b29', over=0.6, plinth=0.7,
                     fence='panel=Bars:4a3428 high=1.3 post=Plain:3f2c22 step=2.3 base=Concrete:a7a49b low=0.35', plants='ball*3 roses*3 shrub*4 fruit*3 pine', drive=SETTS),
    '9cd3cd1e': dict(name='Dąbrowskiego 5', floors=2, wall='Pebble:b3a58c', win='B', front='dlw/wlw', side='w.w/w.w', back='www/www', flowers='d8445a', edge='3a332e', over=0.2, plinth=0.7,
                     fence='panel=Bars:4a3428 high=1.3 post=Plain:3f2c22 step=2.3 base=Concrete:a7a49b low=0.3 hedge=48683a:1.9', plants='fruit*3 shrub*3 roses*2 bush*2', drive='Pavers:a79c7c'),
    '7790861e': dict(name='Dąbrowskiego 7', floors=2, wall='d9cdb4', win='W', front='wdww/wwbw', side='w.w/w.w', back='www/www', edge='4d3a2e', over=0.3, plinth=0.6,
                     fence='none', plants='spruce@1.1 pine fruit*3 bush*3 shrub*3', drive='none', path='none', border=0),
}


def build(scene):
    upper = Street('Dąbrowskiego', [(747.6, 252.1), (851.6, 265.9), (860.4, 275.9), (888.6, 288.3), (919.9, 290.6), (931.7, 285.1), (941.9, 288.0)])
    east = Street('Dąbrowskiego east', [(941.9, 288.0), (946.4, 329.2), (947.4, 365.0), (896.3, 365.0)])
    lower = Street('Dąbrowskiego lower lane', [(793.3, 298.8), (824.1, 305.0), (866.2, 322.8), (946.4, 329.2)])
    link = Street('Dąbrowskiego to Okrzei', [(871.4, 190.9), (862.7, 248.7), (851.6, 265.9)])
    streets = [upper, east, lower, link]
    area = Polygon([(767.5, 224), (838, 224), (838, 216), (864.5, 216), (868, 194.5), (906, 204.5), (926, 214), (931, 268), (957, 280), (961, 386), (880, 396), (838, 382), (786, 344), (773, 300), (773, 258), (767.5, 258)])
    forecourts = [
        (east.strip(0, 76, -7.4, -4.4), 'GridPavers:9ba58a'), (Polygon([(893.0, 366.0), (900.2, 366.0), (900.2, 372.2), (893.0, 372.2)]), 'Asphalt:8b8a88'),
        (link.strip(20, 58, 4.4, 6.4), 'Gravel:a8a59b'),
    ]
    lanes = [([(851.0, 268.0), (849.0, 285.0), (848.4, 315.0)], 1.8, 'Pavers:a39d93')]
    last = next(b for b in scene.land.osm['buildings'] if b['id'] == 'f6506907')
    missing = {**last, 'id': 'terrace-20-5', 'poly': [[x + 8.75, z + 0.62] for x, z in last['poly']]}
    white = next(b for b in scene.land.osm['buildings'] if b['id'] == '7e59d04d')
    white = {**white, 'id': 'dabrowskiego-16-3', 'poly': [list(p) for p in white_house.OUTLINE]}
    quarter = Quarter(scene, 'Dąbrowskiego', streets, LOOKS, area=area, lanes=lanes, forecourts=forecourts, verge=1.2, extra=[missing, white], without={'7e59d04d'})
    quarter.raise_houses()
    white_house.reserve(scene)
    quarter.lay_out(defaults=lambda h: 'none', reach=20)
    quarter.edge_strips(scene.model('Dąbrowskiego verges', 'ground'), [])
    white_house.garden(scene, quarter)
    quarter.kerbs()

    # Wooden poles with four wires along the lanes; a lamp hangs on every other one.
    quarter.poles('pole_wood', upper, (14, 46, 78, 104, 134, 164, 196), -4.55)
    for house, pole in (('c6a2e28c', 1), ('e736d55f', 2), ('4973bd6e', 2), ('df78e715', 1), ('07ac73ed', 2), ('7790861e', 4), ('f63b04da', 4), ('931816ce', 5)):
        quarter.drop(house, pole)
    quarter.poles(('pole_a', 'pole_wood'), lower, (0.5, 38, 72, 104, 138), 4.55)
    for house, pole in (('1bf1ac59', 0), ('edb3e939', 1), ('23432f55', 1), ('69a6ca09', 2), ('4814cf0c', 3), ('5383adaf', 4)):
        quarter.drop(house, pole)
    quarter.poles('pole_wood', link, (8, 40, 66), 4.55)
    for house, pole in (('a59d97a0', 1), ('b349e226', 1)):
        quarter.drop(house, pole)
    quarter.lamps('lamp_arm', upper, (30, 92, 150, 182), 4.6)
    quarter.lamps('lamp_arm', lower, (20, 88, 122), -4.6)
    quarter.lamps('lamp_arm', east, (20, 58, 96), -4.7)
    quarter.lamps('lamp_arm', link, (24, 56), -4.6)

    m = scene.model('Dąbrowskiego hedges')
    # Number 12/6, in the bend: a roof over the gate, tall conifers on one side of it and a hedge on the other.
    plot = next(p for p in quarter.plots if p.house.id == 'f3b5f819')
    scene.gate_house(plot.lane, 'Brick:c29a5c', 'Boards:3d302a')
    inner, gate = plot.shape.buffer(-1.0).exterior, plot.lane.coords[0]
    for west, tint, high, wide, loose in ((True, '48663a', 3.9, 1.6, 0.05), (False, '4f7038', 1.8, 0.9, 0.0)):
        x0, x1 = (0, gate[0] - 2.9) if west else (gate[0] + 2.9, 1e4)
        part = inner.intersection(plot.front.buffer(1.4)).intersection(box(x0, 0, x1, 1e4))
        for line in shapely.get_parts(shapely.line_merge(part)):
            if line.length > 1.5:
                scene.fences.hedge(m, line, tint, high, wide, loose=loose)
                scene.taken.add(line.buffer(0.9))

    # Hedges and board fences on the garden side of the lanes, where no house stands behind them.
    for street, s0, s1, off, style in ((upper, 130, 177, -5.3, 'hedge=7c9640:3.8 base=Concrete:aeaba2 low=0.3'), (upper, 177, 188, -5.3, BRICK_BOARDS), (upper, 119.5, 126, -4.9, 'panel=Slats:7a4634 high=1.1 post=Plain:5c3428 step=2.2'),
                                       (lower, 1, 27, -5.4, WILD_HEDGE), (lower, 27, 34, -5.0, BRICK_BOARDS)):
        line = street.beside(s0, s1, off)
        scene.fence(m, line, style)
        scene.taken.add(line.buffer(0.7))
    scene.fence(m, LineString([(892.4, 372.4), (892.4, 367.4)]), 'panel=Boards:5a4038 high=1.7 post=Plain:46322a step=2.5')
    # Round shrubs and thujas along the forecourt of number 14/1, wild trees behind them.
    for kind, x, z, size in (('ball', 791.0, 304.6, 1.7), ('ball', 791.0, 307.0, 1.5), ('ball', 790.8, 309.2, 1.6), ('tall_thuja', 789.4, 311.6, 1.2), ('tall_thuja', 789.8, 314.4, 1.05), ('tall_thuja', 789.2, 317.2, 1.15), ('spruce', 787.0, 307.0, 0.9),
                             ('thicket', 785.2, 302.6, 1.4), ('ash', 783.0, 311.0, 0.9), ('tall_thuja', 800.6, 309.6, 0.62)):
        scene.plant(kind, x, z, size, 0.2, spacing=0.1)

    rng = random.Random('dabrowskiego')
    quarter.on_drive('fd454de0', rng, 'car_van', 'e6e8e8', 0.66)
    for house, kind, tint in (('07ac73ed', 'car_hatch', '2f5fa8'), ('006762b9', 'car_hatch', '26282b'), ('df78e715', 'car_suv', 'e2e4e4'), ('42b9a707', 'car_estate', '1f2226'), ('edb3e939', 'car_hatch', '24262a'),
                              ('1024a1b2', 'car_suv', 'dfe1e1'), ('026280e0', 'car_saloon', '4a1f22'), ('5f525bcf', 'car_hatch', '2a1f1c'), ('e736d55f', 'car_estate', '8f9497')):
        quarter.on_drive(house, rng, kind, tint)
    for street, s, off in ((east, 34, -5.9), (east, 52, -5.9), (link, 34, 5.5)):
        x, z, ux, uz = street.at(s, off)
        quarter.stand(x, z, ux, uz, rng)
    for x, z, tint in ((799.5, 266.2, '6a4a36'), (870.6, 285.6, '3f6b4c'), (928.2, 296.0, '3f6b4c')):
        scene.put('bin', x, z, 3.14, 1.0, tint)
    quarter.loose_bins((821.4, 265.2, '3f6b4c'), (909.6, 293.2, '5a3a30'), (910.5, 293.4, '3f6b4c'), (836.0, 315.2, '3f6b4c'), (836.9, 315.6, '3a3e42'), (924.0, 332.9, '3f6b4c'), (928.0, 369.4, '3f6b4c'), (895.5, 368.6, '6a4a36'))

    # The edge of the wood in the east and along the railway, old trees in the gardens.
    quarter.trees(('spruce@1.35', 783.6, 250.4), ('ball@2.0', 861.8, 270.6), ('spruce@0.95', 866.5, 268.5), ('oak@0.9', 777, 288), ('birch', 783, 291), ('fruit@1.1', 803, 292), ('fruit', 812, 294), ('fruit@1.1', 829, 299), ('spruce@0.8', 921, 317), ('fir@0.9', 929, 318),
                  ('fir@0.8', 934, 317), ('spruce@0.9', 897, 316), ('spruce@0.75', 905.5, 315), ('spruce@1.1', 905, 279), ('pine', 915, 280), ('birch', 926, 277), ('ash@1.1', 938, 279), ('oak', 947, 283), ('ash', 953, 292), ('thicket@1.4', 951.8, 299),
                  ('oak@1.1', 956, 304), ('thicket@1.3', 953, 311), ('birch@1.1', 955, 317), ('maple', 957, 326), ('thicket@1.4', 953.5, 333), ('ash@1.1', 956, 341), ('birch', 954, 349), ('thicket@1.3', 955, 357), ('oak', 957, 366),
                  ('birch@1.1', 951, 374), ('thicket@1.4', 944, 372), ('ash', 938, 388), ('oak@1.1', 922, 390), ('thicket@1.3', 910, 389), ('birch', 897, 388), ('maple', 886, 384), ('thicket@1.4', 880, 372), ('ash', 874, 364),
                  ('oak', 862, 361), ('thicket@1.3', 850, 356), ('birch@1.1', 838, 350), ('ash', 824, 344), ('thicket@1.4', 812, 337), ('oak@0.9', 800, 334), ('birch', 790, 328), ('thicket@1.3', 784, 318), ('maple', 779, 306),
                  ('thicket@1.2', 770, 296), ('birch', 773, 283), ('pine', 868, 214), ('fruit', 877, 219), ('birch', 895, 214), ('maple@0.9', 903, 240), ('ash', 911, 252), ('oak@0.9', 916, 233), ('thicket@1.3', 908, 262),
                  ('thicket@1.2', 919, 264), ('fruit', 899, 252), ('fruit@1.1', 893, 222))
