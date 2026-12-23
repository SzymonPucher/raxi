"""ul. Dąbrowskiego: terraces of flat-roofed houses, each painted in a colour of its own, and older houses in gardens.

Colours, fences and hedges were noted down in Street View (September 2026); outlines come from OpenStreetMap.
"""
import random

from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from land import Street
from quarter import Quarter

BRICK_ARCHED = 'panel=PicketsArch:3f2e27 high=1.35 post=Brick:b5533c step=2.6 wide=0.4 tall=1.5 cap=b8674a base=Brick:b5533c low=0.4'
BRICK_IRON = 'panel=Bars:1f2226 high=1.35 post=Brick:c4623c step=2.6 wide=0.4 tall=1.45 cap=a8553a base=Brick:c4623c low=0.45'
BRICK_DARK_PICKETS = 'panel=Pickets:46332a high=1.35 post=Brick:bd5a3a step=2.6 wide=0.4 tall=1.48 cap=b8674a base=Brick:bd5a3a low=0.35'
STONE_PICKETS = 'panel=Pickets:a4552f high=1.3 post=SplitStone:a09a90 step=2.8 wide=0.42 tall=1.42 cap=8d8a82 base=SplitStone:a09a90 low=0.35'
WHITE_BRICK_PICKETS = 'panel=Pickets:5f4232 high=1.35 post=Brick:d9d4c8 step=2.6 wide=0.4 tall=1.5 cap=8a5a48 base=Brick:d9d4c8 low=0.4'
SAND_BOARDS = 'panel=Slats:4e372b high=1.4 post=SplitStone:c9a56b step=2.6 wide=0.42 tall=1.5 cap=b08c58 base=SplitStone:c9a56b low=0.4'
GREY_SLATS = 'panel=Slats:b9bcbc high=1.4 post=Brick:b8623f step=2.6 wide=0.4 tall=1.5 cap=8f4b35 base=Brick:b8623f low=0.35'
ANTHRACITE_SLATS = 'panel=Slats:3b4046 high=1.4 post=Plain:33383d step=2.4 base=Concrete:b3b0a8 low=0.25'
YELLOW_BRICK = 'panel=Pickets:5a3f30 high=1.35 post=Brick:c08a4a step=2.6 wide=0.4 tall=1.48 cap=8f6438 base=Brick:c08a4a low=0.5'
BROWN_BOARDS = 'panel=Boards:5c4030 high=1.45 post=Plain:4a3226 step=2.4'
GREEN_MESH = 'panel=Mesh:3e6b4c high=1.25 post=Plain:3e6b4c step=2.5'
# What the gardens behind the terraces show to the lane south of them.
WILD_HEDGE = 'hedge=4a6a34:2.7'
RED_BOARDS = 'panel=Boards:7a3229 high=1.55 post=Plain:5e2a24 step=2.4 green=4c6b38'
BRICK_BOARDS = 'panel=Slats:b5543f high=1.6 post=Plain:7e3e30 step=2.4'
WHITE_PICKETS = 'panel=Pickets:e6e3da high=1.0 post=Plain:dcd9d0 step=2.4'
WOVEN = 'panel=Mesh:3b4045 high=1.4 post=Plain:33383d step=2.5 base=Plaster:e2e0d8 low=0.35 green=7d8078'

SETTS, RED_PAVERS, GREY_PAVERS = 'Setts:a8a192', 'Pavers:a5796a', 'Pavers:a29d94'


def unit(number, wall, fence, behind=WILD_HEDGE, tiled=None, **more):
    """One house of a terrace: the garage stands forward and a little taller, the door is in the half that stands back."""
    spec = dict(name=f'Dąbrowskiego {number}', floors=2, storey=2.75, wall=wall, win='B', roof='flat', raised=0.45, fronts=('g/W', 'dn/ws'), back='bw/ww', side='.n/w.', edge='2f2b29', over=0.13, plinth=0.3,
                chimneys=1, garage='8a8d8f', face=0, fence=fence, fence_side=behind, drive=GREY_PAVERS, path=GREY_PAVERS, reach=26, sides=GREEN_MESH, plants='shrub*3 roses ball bush*2 fruit', canopy='6a5a50', open=0.35)
    if tiled:          # tiles hung around the edge of the roof
        spec.update(roof='skirt', roof_look='RoofTile:' + tiled, raised=None, soffit='4a3a30', skirt_height=0.95)
    return {**spec, **more}


LOOKS = {
    # Terrace 12
    '72817536': unit('12/1', 'e2c67c', BRICK_ARCHED, drive=RED_PAVERS, garage='6a4a36'),
    'df78e715': unit('12/2', '9b9ca9', BRICK_ARCHED, drive=RED_PAVERS, garage='c9cacc', win='W', behind=RED_BOARDS),
    'fd454de0': unit('12/3', 'e0b26c', BRICK_ARCHED, drive=RED_PAVERS, garage='7a5236', row='ball:1.4:0.9'),
    '07ac73ed': unit('12/4', 'dcd6c8', BRICK_ARCHED, garage='5a4a42', behind=RED_BOARDS, plants='thuja@1.6 shrub*3 fruit*2 bush'),
    '006762b9': unit('12/5', 'a5a5b2', 'none', win='W', garage='d6d7d6', yard=GREY_PAVERS, plants='ball*2 fruit bush'),
    'f3b5f819': unit('12/6', 'dcdce2', 'panel=Bars:1f2226 high=1.5 post=Brick:c29a5c step=2.8 wide=0.42 tall=1.6 cap=8f6438 hedge=48683a:3.0', win='A', fronts=('g/W', '.d.w/.w.w'), side='w.w/w.w', garage='3a3d40',
                     plants='fruit*3 bush*2 spruce'),
    # Terrace 14
    '1bf1ac59': unit('14/1', 'c3c8dc', 'none', win='W', garage='eceeee', yard=SETTS, drive=SETTS, path=SETTS, side='w.n/w.w', plants='tall_thuja@1.4 ball*2 fruit*2 bush'),
    'e129a69a': unit('14/2', 'e6cf96', 'hedge=4a7034:1.05', bands=[(2.55, 2.95, 'c58f86')], garage='c58f86', drive=RED_PAVERS),
    '6f9a4ea6': unit('14/3', '9b8478', 'hedge=54763a:1.0', garage='5a4a40', drive=GREY_PAVERS, plants='cone@1.2 shrub*3 fruit bush*2'),
    'edb3e939': unit('14/4', '9fd584', 'hedge=4a7034:1.1', garage='e6e8e4', win='W', drive=RED_PAVERS),
    'f3b50ed4': unit('14/5', 'c25c5c', BRICK_ARCHED, bands=[(2.55, 2.95, 'b9b6b2')], garage='8f9294', row='thuja:0.9:0.55'),
    '23432f55': unit('14/6', 'd9d4c6', BROWN_BOARDS, garage='6a4a36', drive=SETTS, plants='roses*2 shrub*3 fruit bush'),
    # Terrace 16
    '1ab70fbe': unit('16/1', 'Pebble:a29d92', WHITE_BRICK_PICKETS, win='W', garage='7a7d7f', plants='tall_thuja@1.3 fir shrub*2 bush'),
    '69a6ca09': unit('16/2', 'e9e8e4', WHITE_BRICK_PICKETS, garage='5a4034', row='bush:2.6:0.8'),
    '7e59d04d': unit('16/3', 'd98b78', WHITE_BRICK_PICKETS, tiled='4e382e', garage='6a4636'),
    '4814cf0c': unit('16/4', 'eceae6', BROWN_BOARDS, garage='c4c6c6', win='W', plants='thuja@1.6 shrub*3 fruit bush'),
    # Terrace 18
    'f6750bfb': unit('18/1', 'a9aaa6', STONE_PICKETS, win='W', garage='8a8d8f'),
    'cd121176': unit('18/2', 'c8a898', STONE_PICKETS, tiled='4a3830', garage='6a4636'),
    '5383adaf': unit('18/3', 'aba394', BROWN_BOARDS, garage='5c4a3e', row='thuja:0.95:0.6'),
    '41bbf129': unit('18/4', '8a3f38', STONE_PICKETS, garage='4a3832', win='W'),
    '1024a1b2': unit('18/5', 'eceff2', BRICK_IRON, tiled='3f3734', garage='d9dada', plants='ball*3 shrub*2 fruit bush'),
    '5f525bcf': unit('18/6', 'd3a550', BRICK_IRON, side='w.w/w.w', fronts=('g/W', '.d.w/.w.w'), garage='6a4a36', plants='spruce shrub*3 fruit*2 bush*2 roses'),
    # Terrace 20
    '1e94503b': unit('20/1', 'e3c08a', BRICK_DARK_PICKETS, tiled='45342c', garage='6a4636', side='w.n/w.w'),
    'ff53b98d': unit('20/2', 'Pebble:9f9b90', BRICK_DARK_PICKETS, tiled='45342c', garage='7a4a38', win='W', canopy='RoofTile:7a4636'),
    '3c17bcda': unit('20/3', 'eceae4', BRICK_DARK_PICKETS, tiled='45342c', garage='8a8d8f'),
    'f6506907': unit('20/4', 'd4c6a8', BRICK_DARK_PICKETS, tiled='45342c', garage='6a4a36', win='W'),
    # Terrace 9
    '42b9a707': unit('9/1', 'd9d2c2', SAND_BOARDS, floors=1, storey=2.9, raised=None, fronts=('g', 'g'), back='nn', side='', garage='6a4636', canopy=None, chimneys=0, back_wall='c9c2b2'),
    '1b0dd59a': unit('9/2', 'e6e8ea', SAND_BOARDS, garage='c9cacc', win='A', behind=BRICK_BOARDS),
    'f63b04da': unit('9/3', 'bfa99c', SAND_BOARDS, garage='6a4636', canopy='RoofTile:7a4636', behind=BRICK_BOARDS),
    '86dc0322': unit('9/4', 'c5c8cd', SAND_BOARDS, tiled='6e3436', garage='8a8d8f', win='W', behind=WHITE_PICKETS),
    '671047ef': dict(name='Dąbrowskiego annex', floors=1, storey=2.9, wall='d3cdc0', win='W', front='', side='w', back='bw', edge='3a332e', over=0.15, chimneys=0, plot=False),
    '69f48543': dict(name='Dąbrowskiego annex east', floors=1, storey=2.9, wall='d9d4c8', win='W', front='', side='w', back='wb', edge='3a332e', over=0.15, chimneys=0, plot=False),
    # Terrace 11
    'c0e9c082': unit('11/1', 'cfd1d2', GREY_SLATS, tiled='6e3436', garage='e2e3e2', win='W', behind=WHITE_PICKETS),
    '931816ce': unit('11/2', 'c9ccce', GREY_SLATS, tiled='6e3436', garage='b9bcbd', win='W', behind=WOVEN),
    '3d692b9f': unit('11/3', 'e4dfd2', ANTHRACITE_SLATS, garage='3f4347', win='A', behind=WOVEN),
    '0094a621': unit('11/4', 'b99f85', YELLOW_BRICK, tiled='54382e', garage='6a4a36', behind=WOVEN, plants='tall_thuja@1.4*2 fir shrub*2 fruit'),
    'e9e6ae86': unit('11/5', 'c99b7a', YELLOW_BRICK, front='wdwg/wwbw', fronts=(), raised=None, back='wbww/wwww', side='w.w.w/w.w.w', garage='6a4a36', plinth_look='Plaster:6e2a2c', plants='tall_thuja@1.5*3 fir@1.1*2 shrub*4 fruit*2 bush*2'),
    # Houses in gardens
    'c6a2e28c': dict(name='Dąbrowskiego 8', floors=1.5, wall='ebe2ca', roof='gable', pitch=40, roof_look='RoofTile:7c4038', win='W', front='wdwbw', side='ww', back='wwbw', roof_front='D.D', trim='dfe6dc', edge='8a9a80', chimneys=2,
                     fence='panel=Mesh:3e6b4c high=1.2 post=Plain:3e6b4c step=2.5 hedge=7d9a44:1.3', plants='fruit*4 roses*3 shrub*4 bush*3 birch', drive=RED_PAVERS),
    '8ab7a348': dict(name='Dąbrowskiego 8a', floors=2.5, wall='ead0b8', roof='gable', pitch=30, roof_look='RoofTile:4a4c50', win='B', front='wd/bb', side='w.w.w/w.w.w', back='ww/ww', roof_front='E', rail_look='RailingOrnate:5a4032', edge='4a3a30',
                     fence=ANTHRACITE_SLATS, plants='spruce@1.3 ball*3 shrub*3', drive=GREY_PAVERS, plinth=0.6),
    'e736d55f': dict(name='Dąbrowskiego 6', floors=2.5, wall='ead0b8', roof='gable', pitch=30, roof_look='RoofTile:4a4c50', win='B', front='gdw/wbw', side='w.w/w.w', back='wbw/www', roof_front='E', rail_look='RailingOrnate:5a4032', garage='6a4636', edge='4a3a30',
                     fence='panel=Slats:3b4046 high=1.4 post=Plain:33383d step=2.4 base=Concrete:b3b0a8 low=0.25 slide=1', plants='roses*2 shrub*4 fruit*2 cone*2', drive=GREY_PAVERS, plinth=0.3),
    '4973bd6e': dict(name='Dąbrowskiego 4', floors=2, wall='eeece6', win='W', front='dlw/wlw', side='w.w/w.w', back='www/www', edge='232222', over=0.12, canopy='RoofTile:6a4032', rail_look='Railing:3a3c3e', plinth=0.7,
                     fence='panel=Diamond:26282a high=1.25 post=Plain:1f2224 step=2.4 base=Concrete:a9a69e low=0.3', plants='roses*5 flowers*4 shrub*4 fruit*2 bush'),
    'a59d97a0': dict(name='Dąbrowskiego 2', floors=2, wall='eceae4', left_wall='d9c98a', right_wall='d9c98a', win='B', front='wdww/wwbw', side='w.w/w.w', back='wwbw/wwww', edge='3a332e', over=0.25, plinth=0.6, face=90,
                     fence='panel=Diamond:26282a high=1.2 post=Plain:1f2224 step=2.4 base=Concrete:a9a69e low=0.3', plants='fruit*3 shrub*4 roses*3 spruce bush*2', drive=GREY_PAVERS),
    'a9ff2e14': dict(name='Dąbrowskiego 1', floors=2, wall='Plaster:b5b2aa', win='W', roof='mono', pitch=8, roof_look='RoofSheet:3f3a37', front='wdw/wbw', side='w.w/w.w', edge='2f2b29', plinth=0.7,
                     fence='panel=Bars:1f2226 high=1.3 post=Plain:1b1d20 step=2.3 base=Concrete:a7a49b low=0.4 hedge=5f7d38:1.5', plants='fruit*3 bush*3 shrub*3 spruce', drive=GREY_PAVERS),
    'b349e226': dict(name='Dąbrowskiego 3', floors=2, wall='eeebe4', win='B', roof='gable', pitch=12, roof_look='RoofSheet:3c3532', front='wbdw/wbbw', side='w.w.w/w.w.w', rail_look='Boards:6a4632', edge='2f2b29', over=0.6, plinth=0.7,
                     fence='panel=Bars:4a3428 high=1.3 post=Plain:3f2c22 step=2.3 base=Concrete:a7a49b low=0.35', plants='ball*3 roses*3 shrub*4 fruit*3 pine', drive=SETTS),
    '9cd3cd1e': dict(name='Dąbrowskiego 5', floors=2, wall='Pebble:b3a58c', win='B', front='dlw/wlw', side='w.w/w.w', back='www/www', flowers='d8445a', edge='3a332e', over=0.2, plinth=0.7,
                     fence='panel=Bars:4a3428 high=1.3 post=Plain:3f2c22 step=2.3 base=Concrete:a7a49b low=0.3 hedge=48683a:1.9', plants='fruit*3 shrub*3 roses*2 bush*2', drive='Pavers:a79c7c'),
    '7790861e': dict(name='Dąbrowskiego 7', floors=2, wall='d9cdb4', win='W', front='wdww/wwbw', side='w.w/w.w', back='www/www', edge='4d3a2e', over=0.3, plinth=0.6,
                     fence='hedge=4e6c36:2.3 base=Concrete:aeaba2 low=0.4', fence_side='panel=Slats:7a4634 high=1.6 post=Plain:5c3428 step=2.4 green=4c6b38', plants='spruce@1.1 pine fruit*3 bush*3 shrub*3', drive=GREY_PAVERS),
}


def build(scene):
    upper = Street('Dąbrowskiego', [(747.6, 252.1), (851.6, 265.9), (860.4, 275.9), (888.6, 288.3), (919.9, 290.6), (931.7, 285.1), (941.9, 288.0)])
    east = Street('Dąbrowskiego east', [(941.9, 288.0), (946.4, 329.2), (947.4, 365.0), (896.3, 365.0)])
    lower = Street('Dąbrowskiego lower lane', [(793.3, 298.8), (824.1, 305.0), (866.2, 322.8), (946.4, 329.2)])
    link = Street('Dąbrowskiego to Okrzei', [(871.4, 190.9), (862.7, 248.7), (851.6, 265.9)])
    streets = [upper, east, lower, link]
    area = Polygon([(752.5, 224), (838, 224), (838, 216), (864.5, 216), (868.5, 197), (899, 206), (926, 216), (931, 268), (957, 280), (961, 386), (880, 396), (838, 382), (786, 344), (766, 300), (766, 279), (752.5, 279)])
    forecourts = [
        (east.strip(0, 76, -7.4, -4.4), 'GridPavers:9ba58a'), (lower.strip(-1, 5, -4.2, 4.2), 'Setts:a39f96'),
        (link.strip(20, 58, 4.4, 6.4), 'Gravel:a8a59b'),
    ]
    lanes = [([(851.0, 268.0), (849.0, 285.0), (848.4, 315.0)], 1.8, 'Pavers:a39d93')]
    quarter = Quarter(scene, 'Dąbrowskiego', streets, LOOKS, area=area, lanes=lanes, forecourts=forecourts, verge=1.2)
    quarter.raise_houses()
    quarter.lay_out(defaults=lambda h: 'none', reach=20)
    quarter.edge_strips(scene.model('Dąbrowskiego verges', 'ground'), [])
    quarter.kerbs()

    # Wooden poles with four wires along the lanes; a lamp hangs on every other one.
    quarter.poles('pole_wood', upper, (14, 46, 78, 104, 134, 164, 196), -4.55)
    for house, pole in (('c6a2e28c', 1), ('e736d55f', 2), ('4973bd6e', 2), ('df78e715', 1), ('07ac73ed', 2), ('7790861e', 4), ('f63b04da', 4), ('931816ce', 5)):
        quarter.drop(house, pole)
    quarter.poles(('pole_a', 'pole_wood'), lower, (4, 38, 72, 104, 138), 4.55)
    for house, pole in (('1bf1ac59', 0), ('edb3e939', 1), ('23432f55', 1), ('69a6ca09', 2), ('4814cf0c', 3), ('5383adaf', 4)):
        quarter.drop(house, pole)
    quarter.poles('pole_wood', link, (8, 40, 66), 4.55)
    for house, pole in (('a59d97a0', 1), ('b349e226', 1)):
        quarter.drop(house, pole)
    quarter.lamps('lamp_arm', upper, (30, 92, 150, 182), 4.6)
    quarter.lamps('lamp_arm', lower, (20, 88, 122), -4.6)
    quarter.lamps('lamp_arm', east, (20, 58, 96), -4.7)
    quarter.lamps('lamp_arm', link, (24, 56), -4.6)

    # Hedges and board fences on the garden side of the lanes, where no house stands behind them.
    m = scene.model('Dąbrowskiego hedges')
    for street, s0, s1, off, style in ((upper, 140, 172, -4.9, 'hedge=4c6a36:2.6 base=Concrete:aeaba2 low=0.4'), (upper, 172, 186, -4.9, 'panel=Slats:7a4634 high=1.6 post=Plain:5c3428 step=2.4'),
                                       (lower, 1, 27, -4.9, 'hedge=54723a:2.4'), (lower, 27, 34, -4.9, BRICK_BOARDS)):
        line = street.beside(s0, s1, off)
        if scene.taken.free(line.buffer(0.4), 0):
            scene.fence(m, line, style)

    rng = random.Random('dabrowskiego')
    for street, s, off in ((upper, 73, 6.4), (upper, 68.5, 6.3), (lower, 9, 5.9), (east, 34, -5.9), (east, 52, -5.9), (link, 34, 5.5), (lower, 66, 6.2)):
        x, z, ux, uz = street.at(s, off)
        quarter.stand(x, z, *((ux, uz) if street in (east, link) else (-uz, ux)), rng)
    for x, z, tint in ((799.5, 266.2, '6a4a36'), (826.5, 270.0, '3f6b4c'), (870.5, 327.6, '6a4a36'), (909.0, 335.2, '3f6b4c'), (928.2, 296.0, '6a4a36')):
        scene.put('bin', x, z, 3.14, 1.0, tint)

    # The edge of the wood in the east and along the railway, old trees in the gardens.
    quarter.trees(('acacia@1.4', 757.5, 246), ('spruce@1.3', 791, 251), ('oak@0.9', 777, 288), ('birch', 783, 291), ('fruit@1.1', 803, 292), ('fruit', 812, 294), ('fruit@1.1', 829, 299), ('spruce@1.2', 921, 319), ('pine', 929, 321),
                  ('pine@0.9', 934, 318), ('spruce', 899, 318), ('spruce@1.1', 905, 279), ('pine', 915, 280), ('birch', 926, 277), ('ash@1.1', 938, 279), ('oak', 947, 283), ('ash', 953, 292), ('thicket@1.4', 951.8, 299),
                  ('oak@1.1', 956, 304), ('thicket@1.3', 953, 311), ('birch@1.1', 955, 317), ('maple', 957, 326), ('thicket@1.4', 953.5, 333), ('ash@1.1', 956, 341), ('birch', 954, 349), ('thicket@1.3', 955, 357), ('oak', 957, 366),
                  ('birch@1.1', 951, 374), ('thicket@1.4', 944, 372), ('ash', 938, 388), ('oak@1.1', 922, 390), ('thicket@1.3', 910, 389), ('birch', 897, 388), ('maple', 886, 384), ('thicket@1.4', 880, 372), ('ash', 874, 364),
                  ('oak', 862, 361), ('thicket@1.3', 850, 356), ('birch@1.1', 838, 350), ('ash', 824, 344), ('thicket@1.4', 812, 337), ('oak@0.9', 800, 334), ('birch', 790, 328), ('thicket@1.3', 784, 318), ('maple', 779, 306),
                  ('thicket@1.2', 770, 296), ('birch', 773, 283), ('pine', 868, 214), ('fruit', 877, 219), ('birch', 895, 214), ('maple@0.9', 903, 240), ('ash', 911, 252), ('oak@0.9', 916, 233), ('thicket@1.3', 908, 262),
                  ('thicket@1.2', 919, 264), ('fruit', 899, 252), ('fruit@1.1', 893, 222))
